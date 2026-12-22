"""Glue: webcam hand -> HandMapper -> worker.stream(), on its own thread (60 Hz), like the game controller.

Arm / Disarm is the hold-to-move: armed and engaged = hold, anything else = release, so the safety gate's teleop
rules (stale input, teleport guard, step clamp, box, STOP latch) apply exactly as for the phone and the pad.
The arm disarms itself when the robot stops streaming for the hand (STOP, an alarm, another input took over), so
moving again always needs a deliberate Arm.
"""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable

from botswain.control.worker import RobotWorker
from botswain.core.clock import now_ns
from botswain.core.types import Gripper, Mode, Pose, StreamTarget
from botswain.teleop.hand_mapping import HandMapper, HandResult, default_settings
from botswain.teleop.hand_tracker import HandSnapshot

log = logging.getLogger(__name__)

SOURCE = "hand"
READY_MODES = (Mode.IDLE, Mode.STREAMING)


class HandTeleop:
    def __init__(self, worker: RobotWorker, snapshot: Callable[[], HandSnapshot], settings: dict | None = None,
                 rate_hz: float = 60.0) -> None:
        self.worker = worker
        self.snapshot = snapshot
        self.settings = settings or default_settings()
        self.mapper = HandMapper(self.settings)
        self.period = 1.0 / rate_hz
        self.last = HandResult()
        self.streaming = False  # a hold=True target went to the worker since the last release
        self.disarm_reason = ""  # why the hand disarmed itself (shown once on the page)
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        worker.teleport_handlers[SOURCE] = self.mapper.reanchor

    @property
    def armed(self) -> bool:
        return self.mapper.armed

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self) -> None:
        if self.running:
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="hand-teleop", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self.disarm()
        self._stop.set()
        if self._thread is not None:
            self._thread.join(1.0)

    def arm(self) -> str:
        """"" when armed, else why not."""
        state = self.worker.latest_state()
        if state.mode not in READY_MODES or not state.link_ok:
            return f"robot is {state.mode.value}: connect and enable it first"
        owner = self.worker.stream_owner
        if owner not in (None, SOURCE):
            return f"{owner} is moving the arm"
        self.disarm_reason = ""
        self.mapper.arm()
        return ""

    def disarm(self, reason: str = "") -> None:
        self.mapper.disarm()
        self.disarm_reason = reason
        if self.streaming:
            self._release()

    def _run(self) -> None:
        while not self._stop.is_set():
            t0 = time.perf_counter()
            self.step(t0)
            time.sleep(max(0.0, self.period - (time.perf_counter() - t0)))

    def step(self, now: float | None = None) -> StreamTarget | None:
        """One control tick. Returns the target it streamed (tests), or None."""
        state = self.worker.latest_state()
        owner = self.worker.stream_owner
        usable = state.link_ok and state.mode in READY_MODES
        if self.mapper.armed:
            if self.streaming and self.worker.stream_latched:
                self.disarm("stopped (STOP or a refused command): press Arm to move again")
            elif not usable:
                self.disarm(f"stopped: the robot is {state.mode.value}")
            elif owner is not None and owner != SOURCE:
                self.disarm(f"{owner} took over the arm")
        res = self.mapper.update(self.snapshot(), state.tcp if usable else None, now)
        self.last = res
        if res.gripper is not None and usable:
            self.worker.submit(Gripper(open=not res.gripper))
        if res.engaged and res.goal is not None:
            (x, y, z), (rx, ry, rz) = res.goal
            cmd = StreamTarget(Pose(x, y, z, rx, ry, rz), now_ns(), SOURCE, True, 1.0)
            self.worker.stream(cmd)
            self.streaming = True
            return cmd
        if self.streaming:
            return self._release()
        return None

    def _release(self) -> StreamTarget:
        self.streaming = False
        cmd = StreamTarget(self.worker.latest_state().tcp, now_ns(), SOURCE, False)
        self.worker.stream(cmd)
        return cmd
