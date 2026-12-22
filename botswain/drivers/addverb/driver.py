"""SyncroDriver: the driver contract on an Addverb Syncro, through the ROS 2 bridge (bridge.py).

Every motion goes through Addverb's velocity_controller (the one their own teleop uses): this driver turns the
current goal into capped joint velocities on every state packet (~100 Hz), with forward kinematics and the
Jacobian from the robot's URDF. Goals:
  joint move   smooth (1 - cos) profile in joint space, feed-forward + P correction
  linear move  the same profile along a straight line (orientation turns along with it), Cartesian P correction
  jog          a constant joint or Cartesian velocity until released (hold) or a short move (step)
  stream       teleop target pose: velocity = gain * pose error (resolved rate), capped
Velocities are capped per joint (QD_MAX x speed %), rate-limited (QDD_MAX) and zeroed toward a joint limit. The
bridge zeros any velocity older than 150 ms, so a dead laptop or link stops the arm.

Modes: no velocity_controller active = DISABLED (Enable activates it), free_drive_controller = DRAG, Addverb's
robot_state 3 = ERROR. Not verified on the real Syncro yet: see the lab checklist in the robot config.
"""

from __future__ import annotations

import math
import threading
import time
from dataclasses import dataclass, replace

import numpy as np

from botswain.core.clock import now_ns
from botswain.core.config import RobotConfig
from botswain.core.kinematics import Kinematics, axis_rotation, matrix_to_pose, pose_to_matrix, rotvec
from botswain.core.types import (
    Capabilities,
    Joints,
    Mode,
    Pose,
    RobotState,
    cart_index,
    is_joint_axis,
    joint_index,
)
from botswain.drivers.addverb.link import HINT, BridgeLink
from botswain.drivers.base import Check, Driver, DriverError

PORT = 47000
QD_MAX = 0.5  # rad/s per joint at 100 % speed (Addverb's own keyboard teleop uses 0.05)
QDD_MAX = 1.0  # rad/s^2: how fast a joint velocity may change (Addverb's teleop ramps at 0.4)
W_MAX = 0.6  # rad/s tool rotation at 100 %
KP_JOINT = 4.0  # 1/s, joint-move correction
DLS = 0.02  # damping of the Jacobian inverse near singularities
ROT_WEIGHT_MM = 200.0  # 1 rad of orientation error weighs like 200 mm (same as core.kinematics IK)
STREAM_STALE_NS = 300_000_000  # no new teleop target for this long: stop following
LIMIT_MARGIN_RAD = math.radians(2.0)
STATE_STALE_NS = 200_000_000
DONE_RAD, DONE_MM = 0.003, 0.5
SETTLE_S = 2.0  # a move that has not reached its end this long after its planned time is ended anyway
ROBOT_STATE_ERROR = 3  # Addverb RobotState::eError


@dataclass
class _Goal:
    kind: str  # "joint", "line", "jog_joint", "jog_cart", "stream"
    t0: float = 0.0
    duration: float = 0.0
    q0: np.ndarray | None = None
    q1: np.ndarray | None = None
    m0: np.ndarray | None = None  # start / end pose matrices (mm) of a line, or the stream target in m1
    m1: np.ndarray | None = None
    vel: np.ndarray | None = None  # jog: joint rad/s, or Cartesian (v mm/s, w rad/s) in the base frame
    t_set: int = 0  # stream: when the target was set


def _profile(tau: float) -> tuple[float, float]:
    """Smooth 0 -> 1: s(tau) and ds/dtau for tau in [0, 1]."""
    tau = min(max(tau, 0.0), 1.0)
    return (1.0 - math.cos(math.pi * tau)) / 2.0, math.pi * math.sin(math.pi * tau) / 2.0


class SyncroDriver(Driver):
    def __init__(self, cfg: RobotConfig) -> None:
        if cfg.connection is None:
            raise DriverError(-1, "addverb_syncro needs a connection section (the bridge's ip and port)")
        if cfg.model_urdf is None:
            raise DriverError(-1, "addverb_syncro needs the robot's URDF (forward kinematics)",
                              "python -m botswain.drivers.addverb.model <bridge ip>")
        self.cfg = cfg
        self.capabilities = Capabilities(
            name=cfg.name, dof=6, step_jog=True, hold_jog=True, streaming=True,
            stream_rate_hz=1.0 / cfg.stream.period_s, gripper=False, frames=("base", "tool"),
            max_tcp_speed_mm_s=cfg.limits.max_tcp_speed_mm_s, drag_mode=True)
        self._kin = Kinematics(cfg.model_urdf)  # control loop (link thread) only
        self._ik = Kinematics(cfg.model_urdf)  # worker thread only (IK for moves); Kinematics is not thread-safe
        self._lo = np.radians([lo for lo, _ in cfg.limits.joints_deg])
        self._hi = np.radians([hi for _, hi in cfg.limits.joints_deg])
        self._link = BridgeLink(cfg.connection.ip, cfg.connection.port("bridge", PORT), self._on_state)
        self._speed_pct = 10
        self._goal: _Goal | None = None
        self._goal_lock = threading.Lock()
        self._sent = np.zeros(6)  # last velocity command
        self._sent_t = 0.0
        self._state: dict | None = None  # newest bridge state + our FK: replaced as a whole
        self._count, self._hz, self._hz_t = 0, 0.0, time.monotonic()

    # ---- links ----

    def connect(self) -> None:
        if self._link.connected:
            return
        self._link.connect()
        try:
            self._link.call("hello")
        except DriverError:
            self._link.close()
            raise

    def disconnect(self) -> None:
        try:
            self.stop()
        except DriverError:
            pass
        self._link.close()
        self._state = None

    # ---- state (link thread) ----

    def _on_state(self, msg: dict) -> None:
        q = np.asarray(msg["q"], dtype=float)
        if q.shape != (6,) or not np.all(np.isfinite(q)):
            return
        m = self._kin.fk(np.degrees(q))
        self._state = {"t": now_ns(), "q": q, "m": m, "robot_state": msg.get("robot_state"),
                       "controllers": list(msg.get("controllers") or [])}
        self._count += 1
        t = time.monotonic()
        if t - self._hz_t >= 1.0:
            self._hz, self._count, self._hz_t = self._count / (t - self._hz_t), 0, t
        self._control(q, m)

    def read_state(self) -> RobotState:
        s, now = self._state, now_ns()
        if not self._link.connected or s is None:
            mode = Mode.UNKNOWN if self._link.connected else Mode.DISCONNECTED
            return replace(RobotState.disconnected(6, now), mode=mode, speed_pct=self._speed_pct,
                           fault="no state from the bridge yet" if self._link.connected else "")
        joints, tcp = Joints(np.degrees(s["q"])), matrix_to_pose(s["m"])
        goal = self._goal
        target_j, target_p = joints, tcp  # where the arm is going: the recorder's action for GUI moves
        if goal is not None and goal.q1 is not None:
            target_j = Joints(np.degrees(goal.q1))
        if goal is not None and goal.m1 is not None:
            target_p = matrix_to_pose(goal.m1)
        link_ok = now - s["t"] < STATE_STALE_NS
        mode = self._mode(s, goal)
        fault = ""
        if not link_ok:
            fault = f"no state from the bridge for {(now - s['t']) / 1e9:.1f} s"
        elif mode is Mode.ERROR:
            fault = "Addverb reports an error: press Recover"
        return RobotState(t_ns=s["t"], mode=mode, joints=joints, tcp=tcp, joints_target=target_j, tcp_target=target_p,
                          speed_pct=self._speed_pct, raw_mode=s["robot_state"] if s["robot_state"] is not None else -1,
                          link_ok=link_ok, feedback_hz=self._hz, fault=fault)

    def _mode(self, s: dict, goal: _Goal | None) -> Mode:
        if s["robot_state"] == ROBOT_STATE_ERROR:
            return Mode.ERROR
        if "free_drive_controller" in s["controllers"]:
            return Mode.DRAG
        if "velocity_controller" not in s["controllers"]:
            return Mode.DISABLED
        if goal is None:
            return Mode.IDLE
        return {"joint": Mode.MOVING, "line": Mode.MOVING, "stream": Mode.STREAMING}.get(goal.kind, Mode.JOGGING)

    # ---- the control loop: one velocity per state packet ----

    def _control(self, q: np.ndarray, m: np.ndarray) -> None:
        with self._goal_lock:
            goal = self._goal
            qd = self._velocity(goal, q, m) if goal is not None else None
            if qd is None:
                if goal is not None:
                    self._goal = None  # finished, or a stale stream
                if not self._sent.any():
                    return
                qd = np.zeros(6)
        now = time.monotonic()
        dt = min(max(now - self._sent_t, 0.001), 0.05)
        qd = self._sent + np.clip(qd - self._sent, -QDD_MAX * dt, QDD_MAX * dt)
        toward_limit = ((q <= self._lo + LIMIT_MARGIN_RAD) & (qd < 0)) | ((q >= self._hi - LIMIT_MARGIN_RAD) & (qd > 0))
        qd[toward_limit] = 0.0
        if goal is None and np.all(np.abs(qd) < 1e-4):
            qd = np.zeros(6)
        try:
            self._link.send("velocity", qd=[round(float(v), 5) for v in qd])
        except DriverError:
            return
        self._sent, self._sent_t = qd, now

    def _velocity(self, g: _Goal, q: np.ndarray, m: np.ndarray) -> np.ndarray | None:
        scale = self._speed_pct / 100.0
        t = time.monotonic() - g.t0
        if g.kind == "jog_joint":
            return g.vel * scale
        if g.kind == "jog_cart":
            return self._from_twist(q, g.vel[:3] * scale, g.vel[3:] * scale, QD_MAX * scale)
        if g.kind == "stream":
            if now_ns() - g.t_set > STREAM_STALE_NS:
                return None
            v, w = self._servo(m, g.m1, self.cfg.stream.gain)
            v *= min(1.0, self.cfg.limits.max_tcp_speed_mm_s / max(np.linalg.norm(v), 1e-9))
            w *= min(1.0, W_MAX / max(np.linalg.norm(w), 1e-9))
            return self._from_twist(q, v, w, QD_MAX)
        s, ds = _profile(t / g.duration)
        if g.kind == "joint":
            if t > g.duration and (np.max(np.abs(g.q1 - q)) < DONE_RAD or t > g.duration + SETTLE_S):
                return None
            q_des = g.q0 + (g.q1 - g.q0) * s
            qd = (g.q1 - g.q0) * ds / g.duration + KP_JOINT * (q_des - q)
            return _cap(qd, QD_MAX * scale)
        # line: position along the segment, orientation turned by the same fraction
        p0, p1 = g.m0[:3, 3], g.m1[:3, 3]
        rv = rotvec(g.m1[:3, :3] @ g.m0[:3, :3].T)
        if t > g.duration and (np.linalg.norm(p1 - m[:3, 3]) < DONE_MM or t > g.duration + SETTLE_S):
            return None
        m_des = np.eye(4)
        m_des[:3, 3] = p0 + (p1 - p0) * s
        angle = float(np.linalg.norm(rv))
        m_des[:3, :3] = (axis_rotation(rv / angle, angle * s) if angle > 1e-9 else np.eye(3)) @ g.m0[:3, :3]
        v_ff, w_ff = (p1 - p0) * ds / g.duration, rv * ds / g.duration
        v, w = self._servo(m, m_des, KP_JOINT)
        return self._from_twist(q, v_ff + v, w_ff + w, QD_MAX * scale)

    @staticmethod
    def _servo(m: np.ndarray, target: np.ndarray, gain: float) -> tuple[np.ndarray, np.ndarray]:
        return gain * (target[:3, 3] - m[:3, 3]), gain * rotvec(target[:3, :3] @ m[:3, :3].T)

    def _from_twist(self, q: np.ndarray, v: np.ndarray, w: np.ndarray, qd_max: float) -> np.ndarray:
        _, jac = self._kin.jacobian(np.degrees(q))
        jac[3:] *= ROT_WEIGHT_MM
        twist = np.concatenate([v, w * ROT_WEIGHT_MM])
        lam = DLS * ROT_WEIGHT_MM
        qd = jac.T @ np.linalg.solve(jac @ jac.T + lam ** 2 * np.eye(6), twist)
        return _cap(qd, qd_max)

    def _set_goal(self, goal: _Goal | None) -> None:
        with self._goal_lock:
            self._goal = goal

    # ---- commands (worker thread) ----

    def _now(self) -> dict:
        s = self._state
        if s is None or now_ns() - s["t"] > STATE_STALE_NS:
            raise DriverError(-1, "no live state from the bridge", HINT)
        return s

    def enable(self) -> None:
        self._link.call("enable", timeout_s=10.0)

    def disable(self) -> None:
        self._set_goal(None)
        self._link.call("disable", timeout_s=10.0)

    def clear_error(self) -> None:
        self._link.call("recover", timeout_s=10.0)

    def recover(self) -> list[str]:
        if not self._link.connected:
            self._link.connect()
            done = ["bridge reconnected"]
        else:
            done = []
        self.stop()
        done.append("stopped (zero velocity)")
        done.append(f"error recovery: {self._link.call('recover', timeout_s=10.0).get('message') or 'done'}")
        return done

    def stop(self) -> None:
        self._set_goal(None)
        self._sent = np.zeros(6)
        if self._link.connected:
            self._link.call("stop", timeout_s=1.0)

    def set_speed(self, pct: int) -> None:
        self._speed_pct = int(min(max(pct, 1), 100))

    def jog_step(self, axis: str, delta: float, frame: str) -> None:
        s = self._now()
        if is_joint_axis(axis):
            q1 = s["q"].copy()
            q1[joint_index(axis)] += math.radians(delta)
            self._joint_move(s["q"], q1)
            return
        d = np.zeros(6)
        d[cart_index(axis)] = delta
        m1 = s["m"].copy()
        r = s["m"][:3, :3] if frame == "tool" else np.eye(3)
        m1[:3, 3] += r @ d[:3]
        angle = np.radians(d[3:])
        if angle.any():
            turn = axis_rotation(angle / np.linalg.norm(angle), float(np.linalg.norm(angle)))
            m1[:3, :3] = s["m"][:3, :3] @ turn if frame == "tool" else turn @ s["m"][:3, :3]
        self._line(s["m"], m1)

    def move_to(self, target: Pose | Joints, kind: str) -> None:
        s = self._now()
        if kind == "linear":
            self._line(s["m"], pose_to_matrix(target))
            return
        if isinstance(target, Joints):
            self._joint_move(s["q"], np.radians(target.values))
            return
        q1 = self._ik.ik(pose_to_matrix(target), np.degrees(s["q"]))
        if q1 is None:
            raise DriverError(-1, "no joint solution for that pose", "pick a pose closer to the arm's reach")
        self._joint_move(s["q"], np.radians(q1))

    def _joint_move(self, q0: np.ndarray, q1: np.ndarray) -> None:
        if np.any(q1 < self._lo) or np.any(q1 > self._hi):
            raise DriverError(-1, "target outside the joint limits")
        span = float(np.max(np.abs(q1 - q0)))
        duration = max(math.pi / 2 * span / (QD_MAX * self._speed_pct / 100.0), 0.5)
        self._set_goal(_Goal("joint", time.monotonic(), duration, q0=q0, q1=q1, m1=self._ik.fk(np.degrees(q1))))

    def _line(self, m0: np.ndarray, m1: np.ndarray) -> None:
        scale = self._speed_pct / 100.0
        dist = float(np.linalg.norm(m1[:3, 3] - m0[:3, 3]))
        angle = float(np.linalg.norm(rotvec(m1[:3, :3] @ m0[:3, :3].T)))
        duration = max(math.pi / 2 * dist / (self.cfg.limits.max_tcp_speed_mm_s * scale),
                       math.pi / 2 * angle / (W_MAX * scale), 0.5)
        self._set_goal(_Goal("line", time.monotonic(), duration, m0=m0, m1=m1))

    def jog_hold(self, axis: str, direction: int, frame: str) -> None:
        s = self._now()
        if is_joint_axis(axis):
            vel = np.zeros(6)
            vel[joint_index(axis)] = direction * QD_MAX
            self._set_goal(_Goal("jog_joint", time.monotonic(), vel=vel))
            return
        i = cart_index(axis)
        unit = np.zeros(3)
        unit[i % 3] = direction
        if frame == "tool":
            unit = s["m"][:3, :3] @ unit
        vel = np.zeros(6)
        if i < 3:
            vel[:3] = unit * self.cfg.limits.max_tcp_speed_mm_s
        else:
            vel[3:] = unit * W_MAX
        self._set_goal(_Goal("jog_cart", time.monotonic(), vel=vel))

    def jog_release(self) -> None:
        self._set_goal(None)  # the loop ramps to zero at QDD_MAX

    def stream_target(self, pose: Pose) -> None:
        """Returns at once: the control loop follows the newest target on every state packet."""
        self._now()
        self._set_goal(_Goal("stream", m1=pose_to_matrix(pose), t_set=now_ns()))

    def drag(self, on: bool) -> None:
        self._set_goal(None)
        self._link.call("drag", timeout_s=10.0, on=on)

    def tool_port(self):
        from botswain.tools.addverb_gripper import BridgeGripperPort

        return BridgeGripperPort(self._link) if self.cfg.tool_port == "addverb" else None

    # ---- Doctor ----

    @classmethod
    def offline_checks(cls, cfg: RobotConfig) -> list[Check]:
        import socket

        c = cfg.connection
        port = c.port("bridge", PORT)
        try:
            with socket.create_connection((c.ip, port), timeout=1.0):
                pass
            return [Check("Bridge", "ok", f"{c.ip}:{port} accepts connections")]
        except OSError as e:
            return [Check("Bridge", "fail", f"{c.ip}:{port} not reachable ({type(e).__name__})", HINT)]

    def diagnose(self) -> list[Check]:
        checks = []
        try:
            hello = self._link.call("hello")
            checks.append(Check("Bridge", "ok", f"version {hello.get('version')}"))
        except DriverError as e:
            return [Check("Bridge", "fail", e.message, e.hint)]
        s = self._state
        if s is None:
            return [*checks, Check("State", "fail", "no joint states", "is cobot_control.launch.py running?")]
        status = "ok" if self._hz >= 50 else "warn"
        checks.append(Check("State rate", status, f"{self._hz:.0f} Hz", "" if status == "ok" else "expected ~100 Hz"))
        active = ", ".join(s["controllers"]) or "none"
        need = "velocity_controller" in s["controllers"]
        checks.append(Check("Controllers", "ok" if need else "warn", active,
                            "" if need else "press Enable (activates velocity_controller)"))
        rs = s["robot_state"]
        checks.append(Check("Robot state", "fail" if rs == ROBOT_STATE_ERROR else "ok" if rs is not None else "warn",
                            {0: "none", 1: "base", 2: "motion", 3: "error"}.get(rs, "not reported"),
                            "press Recover" if rs == ROBOT_STATE_ERROR else ""))
        if self._link.errors:
            checks.append(Check("Bridge errors", "warn", self._link.errors[-1], "see the bridge's console"))
        return checks


def _cap(qd: np.ndarray, qd_max: float) -> np.ndarray:
    """Scale the whole vector down so no joint exceeds qd_max: the direction of motion is kept."""
    biggest = float(np.max(np.abs(qd)))
    return qd * (qd_max / biggest) if biggest > qd_max else qd
