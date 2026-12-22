"""Addverb Syncro driver against the fake bridge (same protocol as bridge.py, CR5 kinematics as a stand-in)."""

import base64
import math
import time
from dataclasses import replace

import numpy as np
import pytest
from helpers import ROBOTS, TOOLS, wait_for

from botswain.control.safety import SafetyGate
from botswain.control.worker import RobotWorker
from botswain.core.clock import now_ns
from botswain.core.config import load_robot_config, load_tool_config
from botswain.core.types import (
    Connect,
    Disable,
    Drag,
    Enable,
    Gripper,
    JogHold,
    JogRelease,
    JogStep,
    JogTick,
    Joints,
    Mode,
    MoveTo,
    Recover,
    SetSpeed,
    StreamTarget,
)
from botswain.drivers.addverb.fake_bridge import FakeBridge
from botswain.drivers.addverb.model import localize
from botswain.drivers.registry import make_driver, make_tool


@pytest.fixture
def bridge():
    b = FakeBridge()
    yield b
    b.close()


def cfg_for(bridge):
    cfg = load_robot_config(ROBOTS / "addverb_syncro5_fake_bridge.yaml")
    return replace(cfg, connection=cfg.connection.with_ports(bridge=bridge.port))


@pytest.fixture
def rig(bridge):
    cfg = cfg_for(bridge)
    tool = make_tool(load_tool_config(TOOLS / "addverb_gripper.yaml"), cfg)
    logs = []
    w = RobotWorker(make_driver(cfg), SafetyGate(cfg.limits, cfg.stream.period_s), tool=tool)
    w.on_log = lambda level, text: logs.append((level, text))
    w.start()
    w.submit(Connect())
    assert wait_for(lambda: w.latest_state().mode is Mode.DISABLED, timeout=3)
    w.submit(Enable())
    assert wait_for(lambda: w.latest_state().mode is Mode.IDLE, timeout=3)
    w.submit(SetSpeed(100))
    yield w, bridge, logs
    w.shutdown()


def test_configs_load_and_the_real_one_explains_the_missing_model():
    from botswain.core.config import ConfigError

    cfg = load_robot_config(ROBOTS / "addverb_syncro5_fake_bridge.yaml")
    assert cfg.protocol == "addverb_syncro" and cfg.tool_port == "addverb"
    tool = load_tool_config(TOOLS / "addverb_gripper.yaml")
    assert dict(tool.extra) == {"open_position": 1.0, "close_position": 0.0, "grasp_force": 100.0}
    try:
        load_robot_config(ROBOTS / "addverb_syncro5.yaml")
    except ConfigError as e:
        assert e.field == "urdf"  # until the model is fetched from the bridge


def test_state_modes_enable_drag_disable(rig):
    w, _, _ = rig
    assert wait_for(lambda: w.latest_state().feedback_hz > 50, timeout=2.5)  # the rate is counted per second
    s = w.latest_state()
    assert s.link_ok and s.joints.values[2] == pytest.approx(90.0, abs=0.1)
    w.submit(Drag(True))
    assert wait_for(lambda: w.latest_state().mode is Mode.DRAG, timeout=3)
    w.submit(Drag(False))
    assert wait_for(lambda: w.latest_state().mode is Mode.IDLE, timeout=3)
    w.submit(Disable())
    assert wait_for(lambda: w.latest_state().mode is Mode.DISABLED, timeout=3)


def test_joint_move_arrives_smoothly(rig):
    w, bridge, _ = rig
    target = (10.0, -5.0, 85.0, 0.0, -90.0, 15.0)
    w.submit(MoveTo(Joints(target), "joint"))
    assert wait_for(lambda: w.latest_state().mode is Mode.MOVING, timeout=2)
    assert wait_for(lambda: w.latest_state().mode is Mode.IDLE, timeout=8)
    assert np.allclose(w.latest_state().joints.values, target, atol=0.3)
    assert wait_for(lambda: not bridge.qd.any(), timeout=0.5)  # ramps to zero (QDD_MAX), nothing keeps moving


def test_linear_step_moves_the_tcp_along_x_only(rig):
    w, _, _ = rig
    start = w.latest_state().tcp
    w.submit(JogStep("X", 20.0))
    assert wait_for(lambda: w.latest_state().mode is Mode.MOVING, timeout=2)
    assert wait_for(lambda: w.latest_state().mode is Mode.IDLE, timeout=6)
    end = w.latest_state().tcp
    assert end.x - start.x == pytest.approx(20.0, abs=1.0)
    assert abs(end.y - start.y) < 1.0 and abs(end.z - start.z) < 1.0


def test_hold_jog_runs_while_ticked_and_stops_on_release(rig):
    w, bridge, _ = rig
    q0 = w.latest_state().joints.values[0]
    w.submit(JogHold("J1", 1))
    for _ in range(25):
        w.submit(JogTick())
        time.sleep(0.02)
    w.submit(JogRelease())
    assert w.latest_state().joints.values[0] > q0 + 3.0
    assert wait_for(lambda: not bridge.qd.any(), timeout=3)


def test_teleop_stream_follows_and_logs_latency(rig):
    w, _, _ = rig
    start = w.latest_state().tcp
    goal = start.with_axis("Z", start.z + 30)
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < 2.5:
        w.stream(StreamTarget(goal, now_ns(), "test", True))
        time.sleep(0.02)
    assert abs(w.latest_state().tcp.z - goal.z) < 2.0
    w.stream(StreamTarget(goal, now_ns(), "test", False))
    assert wait_for(lambda: w.latest_state().mode is Mode.IDLE, timeout=2)
    assert w.latency.summary()["targets"] > 30


def test_stop_and_a_dead_laptop_both_stop_the_arm(rig):
    w, bridge, _ = rig
    w.submit(JogHold("J2", 1))
    for _ in range(10):
        w.submit(JogTick())
        time.sleep(0.02)
    assert bridge.qd.any()
    w.request_stop()
    assert wait_for(lambda: not bridge.qd.any(), timeout=1)
    w.submit(JogHold("J2", 1))
    time.sleep(0.1)
    w.shutdown()  # the laptop goes away mid-jog
    assert wait_for(lambda: not bridge.qd.any(), timeout=1)


def test_gripper_goes_through_the_service_with_the_configured_positions(rig):
    w, bridge, _ = rig
    w.submit(Gripper(False))
    assert wait_for(lambda: bridge.gripper_calls == [(0.0, 100.0)], timeout=2)
    w.submit(Gripper(True))
    assert wait_for(lambda: bridge.gripper_calls[-1] == (1.0, 0.0), timeout=2)
    assert wait_for(lambda: w.latest_state().gripper_status == "open", timeout=2)


def test_recover_and_error_mode(rig):
    w, bridge, _ = rig
    bridge.robot_state = 3
    assert wait_for(lambda: w.latest_state().mode is Mode.ERROR, timeout=2)
    assert "Recover" in w.latest_state().fault
    w.submit(Recover())
    assert wait_for(lambda: w.latest_state().mode is Mode.IDLE, timeout=3)


def test_joint_limits_never_get_a_velocity_pushing_past_them(rig):
    w, bridge, _ = rig
    lo = w.driver._lo.copy()
    with bridge._lock:
        bridge.q[0] = lo[0] + math.radians(1.0)  # inside the margin
    w.submit(JogHold("J1", -1))
    for _ in range(10):
        w.submit(JogTick())
        time.sleep(0.02)
    assert bridge.qd[0] == 0.0
    w.submit(JogRelease())


def test_model_fetch_localizes_meshes_and_freezes_non_arm_joints(tmp_path):
    urdf = """<robot name="r"><link name="a"><visual><geometry><mesh filename="package://x/m/a.STL"/></geometry></visual>
    </link><link name="b"/><link name="c"/>
    <joint name="Joint_1" type="revolute"><parent link="a"/><child link="b"/><axis xyz="0 0 1"/>
    <limit lower="-3" upper="3" effort="1" velocity="1"/></joint>
    <joint name="gripper_finger_joint" type="revolute"><parent link="b"/><child link="c"/><axis xyz="0 0 1"/>
    <limit lower="0" upper="1" effort="1" velocity="1"/></joint></robot>"""
    path = localize(urdf, {"package://x/m/a.STL": base64.b64encode(b"solid").decode()}, tmp_path)
    text = path.read_text()
    assert 'filename="meshes/a.STL"' in text and (tmp_path / "meshes" / "a.STL").read_bytes() == b"solid"
    assert 'name="gripper_finger_joint" type="fixed"' in text and 'name="Joint_1" type="revolute"' in text
