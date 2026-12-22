"""Tool-tip safety box, joint moves in the box, the lead limit, and what a dataset must always hold."""

import json
import time

import numpy as np
import pytest
from helpers import ROBOTS, make_state, wait_for

from botswain.control.safety import Allowed, SafetyGate
from botswain.control.worker import RobotWorker
from botswain.core.clock import now_ns
from botswain.core.config import load_robot_config
from botswain.core.types import Connect, Enable, JogStep, Joints, Mode, MoveTo, Pose, StreamTarget
from botswain.drivers.fake import FakeDriver
from botswain.record.check import EpisodeReport, _problems
from botswain.record.recorder import Recorder, build_features
from botswain.record.session import RecordingSession, provenance


def cfg():  # loaded inside each test: conftest keeps the lab overlay (another box) out only while a test runs
    return load_robot_config(ROBOTS / "dobot_cr5.yaml")  # box x [-632, -332], y [-286, 14], z [334, 634]


MID = Pose(-482, -136, 484, 180, 0, 0)  # box centre, tool pointing down (flange +Z = base -Z)


def gate(offset=None):
    c = cfg()
    g = SafetyGate(c.limits, c.stream.period_s, tool_offset_mm=offset, urdf=c.model_urdf)
    g.box_enabled = True
    return g


def at(pose=MID, joints=(0, 0, 90, 0, -90, 0)):
    return make_state(Mode.IDLE, tcp=pose, joints=joints)


# ---- the box holds the tool tip ----


def test_step_stops_when_the_tip_reaches_the_floor():
    # Flange 150 mm above the floor (z 334), tip 100 mm below the flange: only 50 mm of room, not 150.
    v = gate((0, 0, 100)).check(JogStep("Z", -80.0), at())
    assert v.clamped == ("box",) and v.cmd.delta == pytest.approx(-50.0)
    assert gate().check(JogStep("Z", -80.0), at()) == Allowed(JogStep("Z", -80.0))  # no offset: the flange, as before


def test_pose_move_is_refused_when_the_tip_would_leave_the_box():
    low = MID.with_axis("Z", 400.0)  # flange inside, tip at 300: under the floor
    assert gate((0, 0, 100)).check(MoveTo(low, "linear"), at()).rule == "box"
    assert isinstance(gate().check(MoveTo(low, "linear"), at()), Allowed)


def test_stream_target_is_clamped_by_the_tip():
    g = gate((0, 0, 100))
    start = MID.with_axis("Z", 436.0)  # tip 2 mm above the floor
    g.reset_stream(start)
    v = g.check(StreamTarget(start.with_axis("Z", 432.0), now_ns(), "test", True), at(start))
    assert "box" in v.clamped and v.cmd.pose.z == pytest.approx(434.0)


def test_rotation_step_must_fit_the_tip_swing():
    g = gate((0, 0, 100))
    assert isinstance(g.check(JogStep("Rx", 10.0), at()), Allowed)  # swings 17 mm, 50 mm of room
    near = MID.with_axis("Z", 444.0)  # tip 10 mm above the floor
    assert g.check(JogStep("Rx", 10.0), at(near)).rule == "box"
    assert isinstance(gate().check(JogStep("Rx", 10.0), at(near)), Allowed)  # no offset: nothing swings


# ---- joint moves ----


def test_joint_move_is_checked_at_its_end_pose():
    g, CFG = gate(), cfg()
    from botswain.core.kinematics import Kinematics, matrix_to_pose

    home = matrix_to_pose(Kinematics(CFG.model_urdf).fk(CFG.home_joints_deg))
    inside = all(lo <= v <= hi for v, (lo, hi) in zip(home.xyz, CFG.limits.box_mm, strict=True))
    verdict = g.check(MoveTo(Joints(CFG.home_joints_deg), "joint"), at())
    assert isinstance(verdict, Allowed) == inside
    far = Joints((90, 0, 90, 0, -90, 0))  # the same reach turned a quarter turn: outside this box
    assert g.check(MoveTo(far, "joint"), at()).rule == "box"
    g.box_enabled = False
    assert isinstance(g.check(MoveTo(far, "joint"), at()), Allowed)


# ---- lead limit ----


def test_stream_target_waits_for_an_arm_that_does_not_follow():
    g = gate()
    g.box_enabled = False
    g.reset_stream(MID)
    goal, xs = MID.with_axis("X", MID.x + 400), []
    for _ in range(40):  # 40 ticks * 4.5 mm = 180 mm asked for; the arm never moves
        xs.append(g.check(StreamTarget(goal, now_ns(), "test", True), make_state(Mode.STREAMING, tcp=MID)).cmd.pose.x)
    assert max(xs) - MID.x == pytest.approx(cfg().limits.max_lead_mm)
    assert g.counts["lead"] > 0


# ---- dataset ----


class Writer:
    def __init__(self, *args):
        self.frames = []

    def add(self, frame):
        self.frames.append(frame)

    def save(self):
        pass

    def discard(self):
        pass

    def finalize(self):
        pass


class FrozenCam:
    def __init__(self):
        self.frame = (np.zeros((48, 64, 3), dtype=np.uint8), now_ns())

    def latest(self):
        return self.frame


@pytest.fixture
def worker():
    cfg = load_robot_config(ROBOTS / "fake.yaml")
    w = RobotWorker(FakeDriver(cfg), SafetyGate(cfg.limits, cfg.stream.period_s))  # no gripper at all
    w.start()
    w.submit(Connect())
    w.submit(Enable())
    assert wait_for(lambda: w.latest_state().mode is Mode.IDLE)
    yield w
    w.shutdown()


def test_no_nan_without_a_gripper_or_a_gripper_command(worker):
    frame = Recorder(worker, {}, 30, Writer()).sample()
    for key in build_features(6, {}):
        assert np.all(np.isfinite(frame[key])), key
    assert frame["observation.joints_target"].shape == (6,)
    assert frame["observation.input_scale"][0] == 0.0  # nothing streams


def test_a_frozen_camera_ends_the_episode(worker):
    rec = Recorder(worker, {"front": FrozenCam()}, 30, Writer())
    rec.start_episode("pick")
    assert wait_for(lambda: rec.error is not None, timeout=3.0)
    assert "front" in rec.error and "stopped delivering" in rec.error
    rec.discard_episode()


def test_session_writes_provenance_and_episode_outcomes(worker, tmp_path):
    cfg = load_robot_config(ROBOTS / "fake.yaml")
    session = RecordingSession(worker, Writer, provenance(cfg))
    for success in (True, False):
        session.start(tmp_path / "ds", "x/ds", "pick", 30, {})
        time.sleep(0.15)
        assert session.save(success) > 0
    info = json.loads((tmp_path / "ds" / "meta" / "botswain.json").read_text(encoding="utf-8"))
    assert info["robot"]["name"] == cfg.name and info["robot"]["limits"]["max_lead_mm"] == 100.0
    lines = [json.loads(x) for x in (tmp_path / "ds" / "meta" / "botswain_episodes.jsonl").read_text().splitlines()]
    assert [(x["episode_index"], x["success"]) for x in lines] == [(0, True), (1, False)]


def test_checker_flags_a_camera_stall_and_any_nan():
    e = EpisodeReport(0, "pick", 90, 3.0, 30.0, 0, {"vr": 90}, "vr", 100.0, 5.0, bad_values=1, real_seconds=2.97,
                      camera_stall_s=1.2)
    text = " | ".join(_problems(e, 30, {0: "none", 4: "vr"}))
    assert "NaN" in text and "no new picture for 1.2 s" in text
