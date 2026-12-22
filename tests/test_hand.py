"""Webcam hand teleop: the pure mapping (ported checks from the earlier vision app), the session on the fake
robot through the real worker and safety gate, and the Teleop page's hand panel."""

import math

import numpy as np
import pytest
from helpers import ROBOTS, dh_tool, wait_for

from botswain.control.safety import SafetyGate
from botswain.control.worker import RobotWorker
from botswain.core.config import load_robot_config
from botswain.core.types import Connect, Enable, Mode, Pose
from botswain.drivers.fake import FakeDriver
from botswain.teleop import hand_tracker
from botswain.teleop.hand import SOURCE, HandTeleop
from botswain.teleop.hand_mapping import HandMapper, default_settings
from botswain.teleop.hand_tracker import HandSnapshot, features_from_landmarks, palm_rotation

POSE = Pose(-467.0, -30.0, 495.0, 180.0, 0.0, 0.0)


def rpy_matrix(r, p, y):
    cr, sr, cp, sp, cy, sy = math.cos(r), math.sin(r), math.cos(p), math.sin(p), math.cos(y), math.sin(y)
    return np.array([[cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr],
                     [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr],
                     [-sp, cp * sr, cp * cr]])


class Hand:
    """Makes HandSnapshots on a fake clock (33 ms per frame), with optional camera noise."""

    def __init__(self, seed=3, real_clock=False):
        self.rng = np.random.default_rng(seed)
        self.fid = 0
        self.t = 1000.0
        self.real_clock = real_clock

    def __call__(self, cx=0.5, cy=0.5, scale=0.15, roll=0.0, rot=(0, 0, 0), ext=4, noisy=False, tracked=True):
        import time
        self.fid += 1
        self.t += 0.033
        t = time.perf_counter() if self.real_clock else self.t
        if not tracked:
            return HandSnapshot(t=t, frame_id=self.fid, tracked=False)
        n = (lambda sd: float(self.rng.normal(0, sd))) if noisy else (lambda sd: 0.0)
        sp = 0.05 if (noisy and self.rng.random() < 0.01) else 0.0
        r = (rot[0] + n(1.5), rot[1] + n(1.5), 0.0)
        x = cx + n(0.003) + sp
        return HandSnapshot(t=t, frame_id=self.fid, tracked=True, conf=0.95, center=(x, cy + n(0.003)),
                            mcp=(x, cy + 0.12), scale=scale + n(0.0004), roll=roll + n(1.5), ext=ext, stable=10,
                            palm_R=tuple(rpy_matrix(*np.radians(r)).ravel()))


def settings(rotation=True):
    s = default_settings()
    s["rotation"] = rotation
    return s


def run(m, hand, n=120, **kw):
    r = None
    for _ in range(n):
        r = m.update(hand(**kw), POSE, now=hand.t)
    return r


# ---------------------------------------------------------------- pure mapping

def test_not_armed_gives_no_goal():
    h = Hand()
    r = HandMapper(settings()).update(h(), POSE, now=h.t)
    assert r.goal is None and not r.engaged


def test_arming_starts_on_the_robot_pose_then_follows_the_finger():
    h, m = Hand(), HandMapper(settings())
    m.arm()
    r = run(m, h, 6)
    assert r.engaged and r.goal[0] == pytest.approx(POSE.as_list()[:3], abs=0.01)
    r = run(m, h, cx=0.6)  # 20 % of the box to the right: 40 mm less the 1 mm dead zone
    assert r.goal[0][1] == pytest.approx(POSE.y + 39, abs=1.0)
    r = run(m, h, cx=0.5, cy=0.4)  # up 1/6 of the box: 25 mm less the dead zone
    assert r.goal[0][2] == pytest.approx(POSE.z + 0.1 / 0.6 * 150 - 1, abs=1.5)
    r = run(m, h, scale=0.17)  # closer by 20 % of the depth range
    assert r.goal[0][0] == pytest.approx(POSE.x + 39, abs=1.5)


def test_wrist_axes():
    h, m = Hand(), HandMapper(settings())
    m.arm()
    r = run(m, h, rot=(0, 20, 0))
    assert abs(r.goal[1][0] - 180) > 10 and abs(r.goal[1][1]) < 1 and abs(r.goal[1][2]) < 1
    r = run(m, h, rot=(20, 0, 0))
    assert abs(r.goal[1][1]) > 10
    r = run(m, h, roll=20)
    assert abs(r.goal[1][2]) > 10


def test_rotation_off_keeps_the_tool_orientation():
    h, m = Hand(), HandMapper(settings(rotation=False))
    m.arm()
    r = run(m, h, rot=(20, 20, 0), roll=20)
    assert [(a - b + 180) % 360 - 180 for a, b in zip(r.goal[1], POSE.rpy)] == pytest.approx([0, 0, 0], abs=1e-6)


def test_invert():
    s = settings()
    s["invert"]["y"] = True
    h, m = Hand(), HandMapper(s)
    m.arm()
    run(m, h, 6)
    r = run(m, h, cx=0.6)
    assert r.goal[0][1] == pytest.approx(POSE.y - 39, abs=1.0)


def test_lost_hand_holds_and_reanchors_without_a_jump():
    h, m = Hand(), HandMapper(settings())
    m.arm()
    run(m, h, 6)
    run(m, h, cx=0.6)
    r = m.update(h(tracked=False), POSE, now=h.t)
    assert not r.engaged and r.goal is None and "No hand" in r.reason
    r = run(m, h, 10, cx=0.7)
    assert r.engaged and r.goal[0] == pytest.approx(POSE.as_list()[:3], abs=1.5)


def test_no_robot_pose_means_no_goal():
    h, m = Hand(), HandMapper(settings())
    m.arm()
    r = m.update(h(), None, now=h.t)
    assert r.goal is None and "Connect" in r.reason


def test_gestures_send_once_and_never_by_surprise():
    h, m = Hand(), HandMapper(settings())
    reqs = [m.update(h(ext=4), POSE, now=h.t).gripper for _ in range(40)]
    reqs += [m.update(h(ext=0), POSE, now=h.t).gripper for _ in range(40)]
    assert reqs[:40] == [None] * 40 and reqs[40:].count(True) == 1 and False not in reqs
    reqs += [m.update(h(ext=4), POSE, now=h.t).gripper for _ in range(40)]
    assert reqs.count(True) == 1 and reqs.count(False) == 1


def test_noisy_hand_at_rest_gives_a_still_target():
    h, m = Hand(), HandMapper(settings())
    m.arm()
    goals = []
    for i in range(300):
        r = m.update(h(noisy=True), POSE, now=h.t)
        if r.goal and i > 20:
            rx = r.goal[1][0] - 180 if r.goal[1][0] > 0 else r.goal[1][0] + 180
            goals.append(list(r.goal[0]) + [rx, r.goal[1][1], r.goal[1][2]])
    g = np.array(goals)
    ptp = g.max(0) - g.min(0)
    assert ptp[:3].max() < 0.5 and ptp[3:].max() < 1.0


def test_features_and_palm():
    lms = [(0.5, 0.8)] + [(0.5, 0.8 - 0.02 * i) for i in range(1, 21)]
    tip, mcp, scale, roll, _ext = features_from_landmarks(lms, 640, 480)
    assert tip == lms[8] and mcp == lms[5] and scale > 0 and abs(roll) < 1e-6
    r = palm_rotation([(x, y, 0.0) for x, y in lms[:17]] + [(0.6, 0.5, 0.0)] * 4, 640, 480)
    assert r @ r.T == pytest.approx(np.eye(3), abs=1e-6)


# ---------------------------------------------------------------- session on the fake robot

@pytest.fixture
def worker():
    cfg = load_robot_config(ROBOTS / "fake.yaml")
    w = RobotWorker(FakeDriver(cfg), SafetyGate(cfg.limits, cfg.stream.period_s), tool=dh_tool())
    w.start()
    w.submit(Connect())
    w.submit(Enable())
    assert wait_for(lambda: w.latest_state().mode is Mode.IDLE)
    yield w
    w.shutdown()


def test_arm_refused_until_the_robot_is_ready():
    cfg = load_robot_config(ROBOTS / "fake.yaml")
    w = RobotWorker(FakeDriver(cfg), SafetyGate(cfg.limits, cfg.stream.period_s), tool=dh_tool())
    w.start()
    try:
        t = HandTeleop(w, HandSnapshot)
        assert "enable" in t.arm() and not t.armed
    finally:
        w.shutdown()


def test_hand_moves_the_fake_robot_and_release_stops(worker):
    h = Hand(real_clock=True)
    pos = {"cx": 0.5}
    t = HandTeleop(worker, lambda: h(**pos), settings(rotation=False))
    assert t.arm() == ""
    start = worker.latest_state().tcp
    t.start()
    try:
        assert wait_for(lambda: worker.stream_owner == SOURCE, timeout=2.0)
        pos["cx"] = 0.6  # finger right: robot +Y about 39 mm
        assert wait_for(lambda: worker.latest_state().tcp.y - start.y > 30, timeout=5.0)
        assert abs(worker.latest_state().tcp.x - start.x) < 3
        t.disarm()
        assert wait_for(lambda: worker.stream_owner is None and worker.latest_state().mode is Mode.IDLE, 2.0)
    finally:
        t.stop()


def test_stop_disarms_the_hand(worker):
    h = Hand(real_clock=True)
    t = HandTeleop(worker, h, settings())
    assert t.arm() == ""
    t.start()
    try:
        assert wait_for(lambda: worker.stream_owner == SOURCE, timeout=2.0)
        worker.request_stop()
        assert wait_for(lambda: not t.armed, timeout=2.0)
        assert "stopped" in t.disarm_reason
    finally:
        t.stop()


def test_another_input_owning_the_arm_blocks_arming(worker, monkeypatch):
    monkeypatch.setattr(type(worker), "stream_owner", property(lambda self: "phone"))
    t = HandTeleop(worker, HandSnapshot)
    assert "phone" in t.arm()


# ---------------------------------------------------------------- tracker + panel

def test_tracker_reuses_a_running_camera():
    frame = np.zeros((48, 64, 3), np.uint8)

    class Cam:
        index = 2

        def latest(self):
            return frame, 5_000_000_000

    shared = hand_tracker._SharedCamera(Cam())
    fid, t, f = shared.latest()
    assert fid == 1 and t == 5.0 and f is frame
    assert shared.latest()[0] == 1  # same frame, same id


def test_hand_panel_on_the_teleop_page(qtbot, worker):
    from botswain.ui.widgets.hand_panel import HandMapping, HandPanel
    logs = []
    panel = HandPanel(worker, lambda level, text: logs.append((level, text)))
    qtbot.addWidget(panel)
    assert panel.camera_btn.text() == "Start camera" and not panel.arm_btn.isEnabled()
    mapping = HandMapping(panel.teleop)
    qtbot.addWidget(mapping)
    mapping.reach["x"].setValue(100)
    mapping.invert["z"].setChecked(True)
    mapping.rotation_box.setChecked(True)
    s = panel.teleop.settings
    assert s["travel_mm"]["x"] == 100 and s["invert"]["z"] and s["rotation"]
    panel.shutdown()
