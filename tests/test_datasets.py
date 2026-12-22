"""Datasets page, the dataset library (rename, marks, delete episodes) and episode replay on the fake arm.

One real LeRobot dataset (3 episodes: gamepad, phone, VR) is recorded once for the module and copied per test.
"""

import shutil
import time
from importlib.util import find_spec

import numpy as np
import pytest
from helpers import ROBOTS, wait_for
from test_record_inputs import record_three_inputs

from botswain.control.safety import SafetyGate
from botswain.control.worker import RobotWorker
from botswain.core.config import load_robot_config
from botswain.core.types import Connect, Disable, Enable, Mode, Pose, SetSpeed
from botswain.drivers.fake import FakeDriver
from botswain.record import library
from botswain.record.replay import Replayer, load_episode

pytestmark = pytest.mark.skipif(find_spec("lerobot") is None, reason="LeRobot not installed")


@pytest.fixture(scope="module")
def recorded(tmp_path_factory):
    root = tmp_path_factory.mktemp("rec") / "three_inputs"
    record_three_inputs(root)
    return root


@pytest.fixture
def data(recorded, tmp_path):
    folder = tmp_path / "data"
    shutil.copytree(recorded, folder / recorded.name)
    (folder / recorded.name / "meta" / library.RESULTS).unlink(missing_ok=True)  # start without marks
    return folder


@pytest.fixture
def worker():
    cfg = load_robot_config(ROBOTS / "fake.yaml")
    w = RobotWorker(FakeDriver(cfg), SafetyGate(cfg.limits, cfg.stream.period_s))
    w.start()
    w.submit(Connect())
    w.submit(Enable())
    assert wait_for(lambda: w.latest_state().mode is Mode.IDLE)
    yield w
    w.shutdown()


def hold_for(replayer, seconds):
    end = time.perf_counter() + seconds
    while time.perf_counter() < end:
        replayer.hold_tick()
        time.sleep(0.05)
    replayer.release()


# ---- library ----


def test_scan_describes_each_dataset(data):
    (data / "_edits").mkdir()  # scratch folders are not datasets
    [d] = library.scan(data)
    assert d.name == "three_inputs" and len(d.episodes) == 3 and d.fps == 30 and not d.error
    assert set(d.inputs) == {"gamepad", "phone", "vr"} and d.seconds > 3


def test_rename_and_marks(data):
    root = data / "three_inputs"
    with pytest.raises(ValueError):
        library.rename(root, "bad name!")
    root = library.rename(root, "pick_cube_vr")
    library.set_result(root, 2, False)
    library.set_result(root, 0, True)
    library.set_result(root, 2, True)
    assert library.results(root) == {0: True, 2: True}


def test_delete_episode_renumbers_the_rest_and_keeps_the_old_copy_via_trash(data):
    root = data / "three_inputs"
    library.set_result(root, 0, True)
    library.set_result(root, 2, False)
    trashed = []
    library.delete_episodes(root, [1], lambda p: trashed.append(p.name) or shutil.rmtree(p) is None)
    d = library.describe(root)
    assert [e.task for e in d.episodes] == ["gamepad: push forward", "vr: hand 4 cm forward"]
    assert library.results(root) == {0: True, 1: False}  # episode 2 is now 1, its mark followed
    assert trashed == ["_three_inputs_before_delete"] and not (data / "_three_inputs_edit").exists()


# ---- replay ----


def test_replay_plays_the_recorded_actions(data, worker):
    ep = load_episode(data / "three_inputs", 1)  # phone: 4 cm
    r = Replayer(worker, ep)
    try:
        hold_for(r, len(ep) / ep.fps + 0.5)
        assert r.done and r.error is None
        end = np.array(worker.latest_state().tcp.xyz)
        assert np.linalg.norm(end - ep.poses[-1, :3]) < 5.0
    finally:
        r.close()


def test_replay_refuses_to_start_far_away_until_moved_to_the_frame(data, worker):
    ep = load_episode(data / "three_inputs", 0)
    worker.driver.place_at(Pose(-400, -100, 450, 180, 0, 0))
    worker.submit(SetSpeed(100))  # Connect starts at 10 %: the move back would take seconds
    r = Replayer(worker, ep)
    try:
        hold_for(r, 0.3)
        assert r.index == 0 and "Move to frame" in r.error
        r.move_to_frame()
        assert wait_for(lambda: r.gap_mm() < 5.0, timeout=10.0)
        assert wait_for(lambda: worker.latest_state().mode is Mode.IDLE, timeout=2.0)
        hold_for(r, 0.5)
        assert r.index > 5 and r.error is None
    finally:
        r.close()


def test_letting_go_pauses_and_a_disabled_arm_does_not_let_it_run_ahead(data, worker):
    ep = load_episode(data / "three_inputs", 2)
    r = Replayer(worker, ep)
    try:
        hold_for(r, 0.4)
        paused_at = r.index
        time.sleep(0.3)
        assert 0 < paused_at == r.index and not r.running
        worker.submit(Disable())
        assert wait_for(lambda: worker.latest_state().mode is Mode.DISABLED)
        hold_for(r, 1.0)
        assert "not following" in r.error and r.index <= paused_at + 1
    finally:
        r.close()


# ---- page ----


def test_page_lists_marks_renames_and_trashes(qtbot, data, worker, monkeypatch):
    from botswain.ui.pages import datasets_page
    from botswain.ui.pages.datasets_page import DatasetsPage

    logs = []
    page = DatasetsPage(worker, lambda level, text: logs.append(text), data_dir=data)
    qtbot.addWidget(page)
    page.refresh()
    qtbot.waitUntil(lambda: len(page.datasets) == 1, timeout=5000)
    page.select_dataset("three_inputs")
    assert page.episodes_table.rowCount() == 3
    assert "3 episode(s)" in page.details.text() and "cameras: none" in page.details.text()
    page.episodes_table.selectRow(2)
    assert page.replayer is not None and page.hold_btn.isEnabled()
    page.mark(False)
    assert library.results(data / "three_inputs") == {2: False}
    assert page.episodes_table.item(2, 4).text() == "failed"

    page.ask_name = lambda current: "renamed_set"
    page.rename_selected()
    qtbot.waitUntil(lambda: page.datasets and page.datasets[0].name == "renamed_set", timeout=5000)

    trashed = []
    monkeypatch.setattr(datasets_page, "trash", lambda p: trashed.append(p) or True)
    page.select_dataset("renamed_set")
    page.confirm = lambda *a: False
    page.trash_selected()
    assert not trashed
    page.confirm = lambda *a: True
    page.trash_selected()
    assert trashed == [data / "renamed_set"]
    page.shutdown()


def test_page_leaves_the_dataset_being_recorded_alone(qtbot, data, worker):
    from botswain.ui.pages.datasets_page import DatasetsPage

    logs = []
    page = DatasetsPage(worker, lambda level, text: logs.append(text), open_root=lambda: data / "three_inputs",
                        data_dir=data)
    qtbot.addWidget(page)
    page.refresh()
    qtbot.waitUntil(lambda: len(page.datasets) == 1, timeout=5000)
    page.select_dataset("three_inputs")
    assert page.datasets_table.item(0, 6).text() == "open, recording"
    page.ask_name = lambda current: "nope"
    page.rename_selected()
    assert (data / "three_inputs").exists() and any("being recorded" in t for t in logs)
    page.shutdown()
