"""Slow controller calls run beside the loop: state keeps flowing and STOP is never stuck behind them."""

import threading
import time

from helpers import ROBOTS, SpyDriver, wait_for

from botswain.control.safety import SafetyGate
from botswain.control.worker import RobotWorker
from botswain.core.config import load_robot_config
from botswain.core.types import Connect, Diagnose, Enable, JogStep, Mode


class SlowDoctor(SpyDriver):
    """The Doctor takes 1 s and does not hold the link meanwhile, like a check that waits on another port."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.release = threading.Event()

    def diagnose(self):
        self.release.wait(1.0)
        return []


def rig():
    cfg = load_robot_config(ROBOTS / "fake.yaml")
    driver = SlowDoctor(cfg)
    worker = RobotWorker(driver, SafetyGate(cfg.limits, cfg.stream.period_s))
    states = []
    worker.on_state = states.append
    worker.start()
    worker.submit(Connect())
    worker.submit(Enable())
    assert wait_for(lambda: worker.latest_state().mode is Mode.IDLE)
    return driver, worker, states


def test_state_keeps_publishing_and_stop_goes_out_during_a_slow_call():
    driver, worker, states = rig()
    replies = []
    try:
        worker.submit(Diagnose(replies.append))
        assert wait_for(lambda: worker.busy == "Diagnose")
        before = len(states)
        time.sleep(0.3)
        assert len(states) - before >= 5  # ~30 Hz while the Doctor runs
        t0 = time.perf_counter()
        worker.request_stop()
        assert wait_for(lambda: "stop" in driver.names(), timeout=0.3)
        assert time.perf_counter() - t0 < 0.3 and not replies  # long before the Doctor is done
    finally:
        driver.release.set()
        worker.shutdown()


def test_commands_behind_a_slow_call_wait_their_turn():
    driver, worker, _ = rig()
    try:
        replies = []
        worker.submit(Diagnose(replies.append))
        worker.submit(JogStep("X", 1.0))
        time.sleep(0.2)
        assert "jog_step" not in driver.names()  # queued behind the Doctor, not refused and not reordered
        driver.release.set()
        assert wait_for(lambda: "jog_step" in driver.names())
        assert replies == [[]]
    finally:
        worker.shutdown()
