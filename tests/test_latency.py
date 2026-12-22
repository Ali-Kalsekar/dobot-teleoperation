"""Latency log: stage timings per streamed target, tracking lag, CSV + summary, dataset features, benchmark."""

import json
import time

import numpy as np
import pytest
from helpers import ROBOTS, wait_for

from botswain.control.latency import LatencyLog, tracking_lag
from botswain.control.safety import SafetyGate
from botswain.control.worker import RobotWorker
from botswain.core.clock import now_ns
from botswain.core.config import load_robot_config
from botswain.core.types import Connect, Enable, Mode, StreamTarget


def test_tracking_lag_finds_a_known_delay():
    t = np.arange(0, 4.0, 1 / 30)
    path = lambda s: np.stack([30 * np.sin(2 * np.pi * s / 2), np.zeros_like(s), np.zeros_like(s)], axis=1)
    targets = np.column_stack([t * 1e9, path(t)])
    ts = np.arange(0, 5.0, 1 / 125)
    states = np.column_stack([ts * 1e9, path(ts - 0.2)])  # the arm is 200 ms behind
    lag, rms, _, raw = tracking_lag(targets, states)
    assert lag == pytest.approx(200, abs=5) and rms < 1.0 and raw > 10 * rms


def test_no_lag_claimed_without_motion():
    t = np.arange(0, 2.0, 1 / 30) * 1e9
    still = np.column_stack([t, np.zeros((len(t), 3))])
    assert tracking_lag(still, still) is None


@pytest.fixture
def worker(tmp_path):
    from botswain.drivers.fake import FakeDriver

    cfg = load_robot_config(ROBOTS / "fake.yaml")
    w = RobotWorker(FakeDriver(cfg, lin_speed_mm_s=200.0), SafetyGate(cfg.limits, cfg.stream.period_s),
                    latency=LatencyLog(tmp_path, cfg.name))
    w.start()
    w.submit(Connect())
    w.submit(Enable())
    assert wait_for(lambda: w.latest_state().mode is Mode.IDLE)
    yield w
    w.shutdown()


def test_streamed_targets_are_timed_logged_and_summarised(worker, tmp_path):
    start = worker.latest_state().tcp
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < 1.5:
        s = time.perf_counter() - t0
        worker.stream(StreamTarget(start.with_axis("X", start.x + 25 * np.sin(2 * np.pi * s / 1.5)), now_ns(), "test",
                                   True))
        time.sleep(0.01)
    worker.stream(StreamTarget(start, now_ns(), "test", False))
    time.sleep(1.0)
    s = worker.latency.summary()
    assert s["targets"] > 30 and 20 < s["rate_hz"] < 40 and s["sources"] == ["test"]
    assert 0 <= s["queue_ms"] < 40 and s["send_ms"] >= 0
    assert worker.commanded.t_input_ns > 0
    worker.shutdown()
    csv = next(tmp_path.glob("latency_*.csv"))
    rows = csv.read_text(encoding="utf-8").splitlines()
    assert rows[0].startswith("source,t_in_ns") and len(rows) == s["targets"] + 1
    assert json.loads(csv.with_suffix(".json").read_text())["targets"] == s["targets"]


def test_benchmark_runs_and_reports(qtbot, worker, tmp_path, monkeypatch):
    from botswain.ui import benchmark_dialog
    from botswain.ui.benchmark_dialog import BenchmarkDialog

    monkeypatch.setattr(benchmark_dialog, "SETTLE_MS", 800)
    logs = []
    d = BenchmarkDialog(worker, "Fake CR5", tmp_path, lambda level, text: logs.append(text))
    qtbot.addWidget(d)
    d.amplitude.setValue(20)
    d.period.setValue(1.0)
    d.cycles.setValue(2)
    d._prepare()
    assert d.replayer is not None
    d.hold_btn.setDown(True)  # the operator holds the button; the dialog's timer turns that into hold ticks
    qtbot.waitUntil(lambda: d.replayer.done, timeout=6000)
    d.hold_btn.setDown(False)
    qtbot.waitUntil(lambda: d.result is not None, timeout=3000)
    assert d.result is not None and d.result["sources"] == ["benchmark"]
    assert 25 < d.result["rate_hz"] < 40 and "lag_ms" in d.result and d.result["track_rms_mm"] < 10
    report = json.loads(next(tmp_path.glob("benchmark_*.json")).read_text())
    assert report["motion"]["axis"] == "X" and report["result"]["targets"] == d.result["targets"]
    d.close()
