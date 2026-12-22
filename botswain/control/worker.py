"""The robot worker: one background thread that owns the driver.

The GUI and every input only put commands in the queue. Each tick (default 8 ms) the worker reads the
newest state, handles STOP first, runs queued commands through the SafetyGate, calls the driver, runs the
hold-jog watchdog and publishes state at most `publish_hz`. Qt-free on purpose: the app wraps the callbacks
in Qt signals, which queue them onto the GUI thread.

Slow controller calls (Connect, Enable: over 5 s on the lab CR5, Recover, the Doctor...) run on a job thread, one
at a time, so the loop keeps ticking meanwhile: state is published, the hold-jog watchdog runs and STOP is
handled at once. Commands queued behind a job wait for it, in order (hold-jog ticks and releases do not wait).
A STOP during a job goes out on its own thread: the controller link takes one command at a time, so it is sent
the moment the job's current command has its reply.
"""

from __future__ import annotations

import logging
import queue
import threading
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, replace

from botswain.control.latency import LatencyLog
from botswain.control.safety import Rejected, SafetyGate
from botswain.core.clock import now_ns
from botswain.core.log import LEVELS
from botswain.core.types import (
    Capabilities,
    ClearError,
    Command,
    Connect,
    Diagnose,
    Disable,
    Disconnect,
    Drag,
    Enable,
    Gripper,
    GripperOpening,
    JogHold,
    JogRelease,
    JogStep,
    JogTick,
    Mode,
    MoveTo,
    Pose,
    Recover,
    RequestControl,
    RobotState,
    SetGripperForce,
    SetSpeed,
    Stop,
    StreamTarget,
)
from botswain.drivers.base import Check, Driver, DriverError
from botswain.tools.base import Tool

log = logging.getLogger(__name__)

HOLD_TIMEOUT_NS = 150_000_000  # no "still held" tick for this long -> release the hold-jog
RULE_LOG_PERIOD_NS = 1_000_000_000  # at most one log line per second per gate rule
STOP_LOOKAHEAD_S = 0.06  # release a hold-jog this long before it would reach a limit (stop latency)
HOLD_IDLE_NS = 300_000_000  # robot idle this long into a hold-jog: the controller ended the jog by itself
TRACK_AFTER_NS = 2_000_000_000  # keep logging the measured TCP this long after a stream: the arm still catches up
# Run on the job thread: they can block for seconds and none of them starts motion.
SLOW = (Connect, Disconnect, Enable, Disable, ClearError, Recover, Diagnose, RequestControl, SetGripperForce)


@dataclass(frozen=True)
class CommandRecord:
    """What came in (raw), what went to the driver after the gate (sent, None if rejected) and which rule acted."""

    t_ns: int
    raw: Command
    sent: Command | None
    rule: str | None


@dataclass(frozen=True)
class Commanded:
    """The last pose target we sent (after the gate), what came in before the gate, and the gripper command.

    The recorder logs this next to the measured state, so a dataset holds commanded AND measured actions.
    """

    t_ns: int = 0
    raw: Pose | None = None
    sent: Pose | None = None
    gripper: float | None = None  # commanded opening, 0 = closed .. 1 = open (open/close send 1 or 0)
    scale: float = 0.0  # the streaming input's motion scale for that target (0 = not a stream / not given)
    t_input_ns: int = 0  # when the input sample behind `sent` arrived (teleop); t_ns - t_input_ns = queue time
    send_ms: float = 0.0  # how long the driver call for `sent` took (Dobot: until the controller replied)
    source: str = ""  # who produced the pose target: "gui" (moves, points, home), "phone", "gamepad", "vr"


class RobotWorker:
    def __init__(self, driver: Driver, gate: SafetyGate, tick_s: float = 0.008, publish_hz: float = 30.0,
                 tool: Tool | None = None, latency: LatencyLog | None = None) -> None:
        self.driver = driver
        self.latency = latency or LatencyLog()  # stage timings of every streamed target (control/latency.py)
        self.tool = tool  # the end effector (its own driver), reached through driver.tool_port(); None = none
        self.gate = gate
        self.tick_s = tick_s
        self.publish_period_ns = int(1e9 / publish_hz)
        self.on_state: Callable[[RobotState], None] | None = None
        self.on_log: Callable[[str, str], None] | None = None
        # source -> "re-anchor your mapping" (called when the gate refuses that source's jump as a teleport)
        self.teleport_handlers: dict[str, Callable[[], None]] = {}
        self._stream_owner: str | None = None  # the input that is moving the arm; others wait until it lets go
        self.last_command: CommandRecord | None = None
        self.commanded = Commanded()  # replaced as a whole, so readers on other threads see a consistent one

        self._queue: queue.SimpleQueue[Command] = queue.SimpleQueue()
        self._backlog: deque[Command] = deque()  # taken off the queue, waiting for a running job to finish
        self._job: threading.Thread | None = None  # the slow call running right now, if any
        self._job_name = ""
        self._stop_requested = threading.Event()
        self._quit = threading.Event()
        self._thread = threading.Thread(target=self._run, name="botswain-worker", daemon=True)
        self._state = RobotState.disconnected(driver.capabilities.dof)
        self._state_lock = threading.Lock()
        self._connected = False
        self._hold_tick_ns: int | None = None  # last "still held" time while a hold-jog runs, else None
        self._hold_cmd: JogHold | None = None
        self._hold_start_ns = 0
        self._hold_idle_logged = False
        self._prev_tcp: tuple[float, float, float, int] | None = None  # for the TCP speed estimate
        self.stream_period_ns = int(gate.period_s * 1e9)
        self._stream_latest: StreamTarget | None = None  # newest teleop target, replaced by every new sample
        self._stream_input_ns = 0  # arrival time of the newest sample
        self._streaming = False
        self._last_stream_ns = 0
        self._stream_latched = False  # after STOP: no streaming until the operator releases hold-to-move
        self._next_publish_ns = 0
        self._last_rule_log_ns: dict[str, int] = {}

    # ---- thread-safe API (any thread) ----

    def start(self) -> None:
        self._thread.start()

    def submit(self, cmd: Command) -> None:
        if isinstance(cmd, Stop):
            self.request_stop()
        else:
            self._queue.put(cmd)

    def stream(self, cmd: StreamTarget) -> None:
        """Teleop input (any thread). Not queued: only the newest target matters, one goes out per period.

        One input at a time: while one source streams, another source's targets are dropped, so a phone and a
        headset held at once can't pull the arm back and forth.
        """
        owner = self._stream_owner
        if owner is not None and cmd.source != owner:
            if cmd.hold:
                self._log_rule("stream_owner", "warn", f"{cmd.source} ignored: {owner} is moving the arm")
            return
        self._stream_input_ns = cmd.t_ns
        self._stream_latest = cmd

    def request_stop(self) -> None:
        """STOP lane: jumps the queue, clears it, ends any jog or stream, calls driver.stop()."""
        self._stop_requested.set()

    def shutdown(self, timeout_s: float = 2.0) -> None:
        """Stop, disconnect, join. Safe to call twice or before start()."""
        if not self._thread.is_alive():
            return
        self._quit.set()
        self._thread.join(timeout_s)
        if self._thread.is_alive():
            log.error("worker did not stop within %.1f s", timeout_s)

    def latest_state(self) -> RobotState:
        with self._state_lock:
            return self._state

    @property
    def pending(self) -> int:
        return self._queue.qsize() + len(self._backlog)

    @property
    def busy(self) -> str:
        """The slow controller call running right now ("Enable", "Diagnose"...), or ""."""
        job = self._job
        return self._job_name if job is not None and job.is_alive() else ""

    def active_source(self, state: RobotState) -> str:
        """Which input is driving the arm right now (for recordings): the streaming input, "drag" while the
        operator pushes the arm by hand, "gui" during a GUI move or jog (points, home, Blocks too), else ""."""
        if self._streaming and self._stream_owner:
            return self._stream_owner
        if state.mode is Mode.DRAG:
            return "drag"
        if state.mode in (Mode.MOVING, Mode.JOGGING):
            return "gui"
        return ""

    @property
    def stream_latched(self) -> bool:
        """True after STOP (or a refused stream command) until the input releases hold-to-move."""
        return self._stream_latched

    @property
    def stream_owner(self) -> str | None:
        """The teleop input moving the arm right now ("phone", "gamepad", "vr"), or None."""
        return self._stream_owner

    @property
    def capabilities(self) -> Capabilities:
        """The arm's card plus what the end effector adds. The GUI reads this, not driver.capabilities."""
        caps = self.driver.capabilities
        if self.tool is None:
            return caps
        return replace(caps, gripper=self.tool.caps.open_close, gripper_force=self.tool.caps.force)

    @property
    def running(self) -> bool:
        return self._thread.is_alive()

    # ---- the loop (worker thread only) ----

    def _run(self) -> None:
        next_tick = time.perf_counter()
        try:
            while not self._quit.is_set():
                try:
                    self._tick()
                except Exception:  # a bug in a tick must not kill the robot's only owner
                    log.exception("worker tick crashed")
                    self._log_rule("tick", "error", "worker tick crashed, see log file")
                next_tick += self.tick_s
                delay = next_tick - time.perf_counter()
                if delay > 0:
                    # time.sleep is high resolution on Windows since Python 3.11; Event.wait is not.
                    time.sleep(delay)
                else:
                    next_tick = time.perf_counter()  # fell behind (slow driver call): don't try to catch up
        finally:
            job = self._job
            if job is not None:
                job.join(timeout=25.0)  # longer than any controller timeout (EnableRobot: 20 s)
            self._close_driver()

    def _tick(self) -> None:
        state = self._read_state()
        if self._streaming or now_ns() - self._last_stream_ns < TRACK_AFTER_NS:
            self.latency.state(state.t_ns, state.tcp.xyz)  # the arm's path, for the tracking lag
        if self._job is not None and not self._job.is_alive():
            self._job = None
        while True:
            try:
                self._backlog.append(self._queue.get_nowait())
            except queue.Empty:
                break
        while self._backlog or self._stop_requested.is_set():
            if self._stop_requested.is_set():
                self._handle_stop()
                state = self._read_state()
                break
            if self._job is not None:
                self._handle_cheap(state)  # the rest waits for the job
                break
            cmd = self._backlog.popleft()
            self._handle(cmd, state)
            state = self._read_state()  # the next command must see what this one changed
        self._watchdog(state)
        self._stream_tick(state)
        self._publish(state)

    def _handle_cheap(self, state: RobotState) -> None:
        """While a job runs: hold-jog ticks and releases can't wait (the watchdog would fire), the rest does."""
        keep: deque[Command] = deque()
        for cmd in self._backlog:
            if isinstance(cmd, JogTick | JogRelease):
                self._handle(cmd, state)
            else:
                keep.append(cmd)
        self._backlog = keep

    def _handle_stop(self) -> None:
        self._stop_requested.clear()
        dropped = len(self._backlog)
        self._backlog.clear()
        while True:
            try:
                self._queue.get_nowait()
                dropped += 1
            except queue.Empty:
                break
        self._hold_tick_ns = None
        if self._streaming or self._stream_latest is not None:
            self._stream_latched = True  # the phone keeps sending hold=true; don't restart on the next sample
        self._end_stream()
        busy = self.busy
        if busy:
            # Never freeze the loop behind the job: STOP waits for the link on its own thread.
            threading.Thread(target=self._call, args=("stop", self.driver.stop), name="botswain-stop",
                             daemon=True).start()
            self._log("warn", f"STOP ({dropped} queued command(s) dropped). The controller is busy with {busy}: "
                              "STOP goes out as soon as it answers. If the arm is moving, use the e-stop.")
            return
        self._call("stop", self.driver.stop)
        self._log("warn", f"STOP ({dropped} queued command(s) dropped)")

    def _handle(self, cmd: Command, state: RobotState) -> None:
        now = now_ns()
        if isinstance(cmd, JogTick):
            if self._hold_tick_ns is not None:
                self._hold_tick_ns = now
            return
        verdict = self.gate.check(cmd, state)
        name = type(cmd).__name__
        if isinstance(verdict, Rejected):
            self._log_rule(verdict.rule, "warn", f"{name} rejected ({verdict.rule}): {verdict.reason}")
            self.last_command = CommandRecord(now, cmd, None, verdict.rule)  # after the log: readers see both
            return
        rules = ",".join(verdict.clamped) or None
        self.last_command = CommandRecord(now, cmd, verdict.cmd, rules)
        if rules:
            self._log_rule(rules, "info", f"{name} clamped by {rules}")
        if isinstance(verdict.cmd, SLOW):
            self._start_job(verdict.cmd)
            return
        if isinstance(cmd, MoveTo) and isinstance(cmd.target, Pose):
            self.commanded = replace(self.commanded, t_ns=now, raw=cmd.target, sent=verdict.cmd.target, source="gui")
        elif isinstance(cmd, Gripper):
            self.commanded = replace(self.commanded, gripper=float(cmd.open))
        elif isinstance(cmd, GripperOpening):
            self.commanded = replace(self.commanded, gripper=cmd.opening)
        self._execute(verdict.cmd)

    def _start_job(self, cmd: Command) -> None:
        """Worker-side bookkeeping first (only this thread touches the stream and the hold-jog), then the slow
        driver call on its own thread."""
        if isinstance(cmd, Disconnect | Recover):
            self._hold_tick_ns = None
            self._end_stream()
        self._job_name = type(cmd).__name__
        self._job = threading.Thread(target=self._execute, args=(cmd,), name=f"botswain-{self._job_name}",
                                     daemon=True)
        self._job.start()

    def _execute(self, cmd: Command) -> None:
        d = self.driver
        match cmd:
            case Connect():
                if self._call("connect", d.connect):
                    self._connected = True
                    self._log("info", f"connected: {d.capabilities.name}")
                    self._connect_tool()
            case Disconnect():
                self._disconnect_tool()
                self._call("stop", d.stop)
                self._call("disconnect", d.disconnect)
                self._connected = False
                self._log("info", "disconnected")
            case Enable():
                self._call("enable", d.enable)
            case Disable():
                self._call("disable", d.disable)
            case ClearError():
                self._call("clear_error", d.clear_error)
            case Recover():
                steps: list[str] = []
                if self._call("recover", lambda: steps.extend(d.recover())):
                    self._log("info", "recover: " + "; ".join(steps) + ". Press Enable when the cell is clear.")
            case SetSpeed(pct=pct):
                self._call("set_speed", d.set_speed, pct)
            case JogStep(axis=axis, delta=delta, frame=frame):
                self._call("jog_step", d.jog_step, axis, delta, frame)
            case JogHold(axis=axis, direction=direction, frame=frame):
                if self._call("jog_hold", d.jog_hold, axis, direction, frame):
                    self._hold_tick_ns = self._hold_start_ns = now_ns()
                    self._hold_cmd = cmd
                    self._hold_idle_logged = False
            case JogRelease():
                # Always sent, even if we think no hold is active: a release that does nothing is harmless.
                self._hold_tick_ns = None
                if d.capabilities.hold_jog:
                    self._call("jog_release", d.jog_release)
            case MoveTo(target=target, kind=kind):
                self._call("move_to", d.move_to, target, kind)
            case StreamTarget():
                self._log("error", "StreamTarget must go through worker.stream(), not the queue")
            case Gripper(open=is_open):
                if self.tool is None:
                    self._log("error", "no end effector selected (Settings)")
                else:
                    self._call("gripper", self.tool.set_open, is_open)
            case GripperOpening(opening=opening):
                if self.tool is None:
                    self._log("error", "no end effector selected (Settings)")
                else:
                    self._call("gripper", self.tool.set_opening, opening)
            case Drag(on=on):
                if self._call("drag", d.drag, on):
                    self._log("info", "drag mode ON: guide the arm by hand" if on else "drag mode off")
            case SetGripperForce(pct=pct):
                if self.tool is not None and self._call("gripper_force", self.tool.set_force, pct):
                    self._log("info", f"gripper closing force {pct} %")
            case RequestControl():
                if self._call("request_control", d.request_control):
                    self._log("info", "controller control taken (RequestControl)")
            case Diagnose(reply=reply):
                try:
                    checks = d.diagnose() + (self.tool.diagnose() if self.tool is not None else [])
                except Exception as e:
                    log.exception("diagnose crashed")
                    checks = [Check("Driver checks", "fail", f"{type(e).__name__}: {e}")]
                reply(checks)
            case _:
                self._log("error", f"worker has no handler for {cmd!r}")

    def _watchdog(self, state: RobotState) -> None:
        """Release a hold-jog when the GUI stops ticking (frozen, crashed) or the arm reaches a limit."""
        if self._hold_tick_ns is None:
            self._prev_tcp = None
            return
        if now_ns() - self._hold_tick_ns > HOLD_TIMEOUT_NS:
            self._hold_tick_ns = None
            self._log("warn", "hold-jog released by watchdog: no 'still held' tick for 150 ms")
            self._call("jog_release", self.driver.jog_release)
            return
        if (state.mode is Mode.IDLE and not self._hold_idle_logged
                and now_ns() - self._hold_start_ns > HOLD_IDLE_NS):
            # Diagnosis only: nothing is re-sent. Tells "the controller stopped the jog" apart from a release.
            self._hold_idle_logged = True
            self._log("warn", "the robot stopped the hold-jog by itself (idle while the key is still held)")
        # Predictive: margin = 1 mm + distance covered during the stop latency, from the measured TCP speed.
        x, y, z = state.tcp.xyz
        speed = 0.0
        if self._prev_tcp is not None and state.t_ns > self._prev_tcp[3]:
            px, py, pz, pt = self._prev_tcp
            speed = ((x - px) ** 2 + (y - py) ** 2 + (z - pz) ** 2) ** 0.5 / ((state.t_ns - pt) / 1e9)
        self._prev_tcp = (x, y, z, state.t_ns)
        margin = 1.0 + speed * STOP_LOOKAHEAD_S
        why = (self.gate.hold_violation(self._hold_cmd, state, margin_mm=margin)
               if self._hold_cmd is not None else None)
        if why is not None:
            self._hold_tick_ns = None
            self.gate.counts[why[0]] = self.gate.counts.get(why[0], 0) + 1
            self._log("warn", f"hold-jog released ({why[0]}): {why[1]}")
            self._call("jog_release", self.driver.jog_release)

    def _stream_tick(self, state: RobotState) -> None:
        now = now_ns()
        if self._job is not None:  # a slow call holds the controller link: no teleop meanwhile
            self._stream_latest = None
            if self._streaming:
                self._log("warn", f"teleop stopped: the controller is busy with {self._job_name}")
                self._stop_stream()
            return
        cmd = self._stream_latest
        if cmd is None:
            if self._streaming and now - self._stream_input_ns > self.gate.limits.stale_ms * 1e6:
                self._log("warn", "teleop input went silent, stream stopped")
                self._stop_stream()
            return
        if now - self._last_stream_ns < self.stream_period_ns:
            return
        self._stream_latest = None
        if self._stream_latched:
            if not cmd.hold:
                self._stream_latched = False
                self._log("info", "hold-to-move released after STOP, teleop can start again")
            return
        if not self._streaming:
            if not cmd.hold:
                return  # idle phone, nothing to do
            self.gate.reset_stream(state.tcp)  # seeded from the measured pose: the first target can't jump
        verdict = self.gate.check(cmd, state)
        if isinstance(verdict, Rejected):
            self.last_command = CommandRecord(now, cmd, None, verdict.rule)
            if verdict.rule in ("hold", "stale", "ready"):
                if self._streaming:
                    self._stop_stream()
            elif verdict.rule == "teleport" and cmd.source in self.teleport_handlers:
                self.teleport_handlers[cmd.source]()
            if verdict.rule != "hold":
                self._log_rule(verdict.rule, "warn", f"stream rejected ({verdict.rule}): {verdict.reason}")
            return
        rules = ",".join(verdict.clamped) or None
        self.last_command = CommandRecord(now, cmd, verdict.cmd, rules)
        if rules:
            self._log_rule(f"stream:{rules}", "info", f"stream clamped by {rules}")
        t_out = now_ns()
        sent = self._call("stream_target", self.driver.stream_target, verdict.cmd.pose)
        t_ack = now_ns()
        self.commanded = replace(self.commanded, t_ns=t_out, raw=cmd.pose, sent=verdict.cmd.pose, source=cmd.source,
                                 scale=cmd.scale, t_input_ns=cmd.t_ns, send_ms=(t_ack - t_out) / 1e6)
        if sent:
            self.latency.target(cmd.source, cmd.t_ns, t_out, t_ack, verdict.cmd.pose.xyz)
            self._streaming = True
            self._stream_owner = cmd.source  # only once a target really went out; cleared when the stream ends
            self._last_stream_ns = now
        else:
            # Do not hammer the controller 33 times a second with a refused command: stop the stream and
            # wait for the operator to release hold-to-move before trying again.
            self._stream_latched = True
            self._stop_stream()
            self._log("error", "teleop stream stopped after a refused command; release hold to try again")

    def _stop_stream(self) -> None:
        self._end_stream()
        self._call("stop", self.driver.stop)

    def _end_stream(self) -> None:
        self._streaming = False
        self._stream_owner = None
        self._stream_latest = None
        self.gate.reset_stream(None)

    def _read_state(self) -> RobotState:
        try:
            state = self.driver.read_state()
        except Exception as e:  # noqa: BLE001 -- keep the last state, mark the link dead so motion is refused
            self._log_rule("read_state", "error", f"read_state failed: {e}")
            state = replace(self.latest_state(), link_ok=False, feedback_hz=0.0)
        if self.tool is not None and self._connected:
            t = self.tool.status()
            state = replace(state, gripper=t.commanded, gripper_pos=t.opening, gripper_status=t.text)
        with self._state_lock:
            self._state = state
        return state

    def _publish(self, state: RobotState) -> None:
        now = now_ns()
        if now < self._next_publish_ns:
            return
        # Fixed grid, so 8 ms ticks still average the full publish rate instead of rounding down.
        self._next_publish_ns += self.publish_period_ns
        if self._next_publish_ns <= now:
            self._next_publish_ns = now + self.publish_period_ns
        if self.on_state is not None:
            try:
                self.on_state(state)
            except Exception:
                log.exception("on_state callback crashed")

    def _connect_tool(self) -> None:
        if self.tool is None:
            return
        port = self.driver.tool_port()
        if port is None or port.kind != self.tool.port_kind:
            self._log("error", f"the end effector needs an {self.tool.port_kind} tool port; this robot offers "
                               f"{port.kind if port else 'none'}")
            return
        if self._call("tool connect", self.tool.connect, port):
            self._log("info", "end effector connected")

    def _disconnect_tool(self) -> None:
        if self.tool is not None:
            self._call("tool disconnect", self.tool.disconnect)

    def _close_driver(self) -> None:
        summary = self.latency.close()
        if summary.get("targets", 0) >= 2:
            log.info("teleop latency this session: %s", {k: round(v, 1) if isinstance(v, float) else v
                                                          for k, v in summary.items()})
        if not self._connected:
            return
        self._disconnect_tool()
        self._call("stop", self.driver.stop)
        self._call("disconnect", self.driver.disconnect)
        self._connected = False

    # ---- helpers ----

    def _call(self, name: str, fn: Callable[..., None], *args: object) -> bool:
        """Run one driver call. Errors are logged with their hint and the loop goes on."""
        try:
            fn(*args)
            return True
        except DriverError as e:
            hint = f". {e.hint}" if e.hint else ""
            self._log("error", f"{name} failed: {e.message} (code {e.code}){hint}")
        except Exception as e:  # a driver bug: full traceback to the file, short line to the GUI
            log.exception("driver.%s crashed", name)
            self._emit("error", f"{name} crashed: {type(e).__name__}: {e}")
        return False

    def _log(self, level: str, text: str) -> None:
        log.log(LEVELS[level], text)
        self._emit(level, text)

    def _emit(self, level: str, text: str) -> None:
        if self.on_log is not None:
            try:
                self.on_log(level, text)
            except Exception:
                log.exception("on_log callback crashed")

    def _log_rule(self, key: str, level: str, text: str) -> None:
        now = now_ns()
        if now - self._last_rule_log_ns.get(key, -RULE_LOG_PERIOD_NS) >= RULE_LOG_PERIOD_NS:
            self._last_rule_log_ns[key] = now
            self._log(level, text)
