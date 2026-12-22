"""A recording session: one dataset, many episodes. Glue between the GUI and Recorder + LeRobotWriter.

The dataset's features (cameras, image sizes, fps) are fixed when its first episode starts, because LeRobot
fixes them at create(). Changing cameras or fps needs a new dataset (Close dataset, new name).

Two Botswain files sit next to LeRobot's own in <dataset>/meta/:
- botswain.json            what recorded it: robot and tool config, limits, stream settings, code version
- botswain_episodes.jsonl  one line per saved episode: success or failed, frames, the input that drove it
"""

from __future__ import annotations

import dataclasses
import json
import logging
import subprocess
import time
from collections.abc import Callable
from pathlib import Path

from botswain.control.worker import RobotWorker
from botswain.record.recorder import FrameSource, Recorder, Writer, build_features

log = logging.getLogger(__name__)

WriterFactory = Callable[[Path, str, int, dict], Writer]


def lerobot_available() -> bool:
    from importlib.util import find_spec

    return find_spec("lerobot") is not None


def lerobot_writer_factory(robot_type: str) -> WriterFactory:
    def make(root: Path, repo_id: str, fps: int, features: dict) -> Writer:
        from botswain.record.lerobot_writer import LeRobotWriter  # torch loads here, not at app start

        return LeRobotWriter(root, repo_id, fps, features, robot_type)

    return make


def provenance(robot_cfg, tool_cfg=None) -> dict:
    """What a dataset needs to be reproduced or compared later: the configs as loaded (lab overlays included)
    and the code version."""
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=Path(__file__).parent, capture_output=True, check=False,
                                text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        commit = ""
    return {"recorded": time.strftime("%Y-%m-%d %H:%M:%S"), "git_commit": commit,
            "robot": dataclasses.asdict(robot_cfg), "tool": dataclasses.asdict(tool_cfg) if tool_cfg else None}


class RecordingSession:
    def __init__(self, worker: RobotWorker, writer_factory: WriterFactory, info: dict | None = None) -> None:
        self.info = info  # written to meta/botswain.json of every dataset this session creates (provenance())
        self.worker = worker
        self.writer_factory = writer_factory
        self.recorder: Recorder | None = None
        self.root: Path | None = None
        self.episodes_saved = 0
        self.dataset_source: str | None = None  # the input of the first saved episode that moved the arm
        self._key: tuple | None = None

    @property
    def recording(self) -> bool:
        return self.recorder is not None and self.recorder.recording

    @property
    def frames(self) -> int:
        return self.recorder.frames if self.recorder else 0

    def start(self, root: Path, repo_id: str, task: str, fps: int, cameras: dict[str, FrameSource]) -> None:
        if self.recording:
            raise RuntimeError("already recording an episode")
        if not task.strip():
            raise ValueError("type a task description first (it is stored with every frame)")
        if not self.worker.latest_state().link_ok:
            raise ValueError("robot not connected: there is no state to record")
        shapes = {}
        for name, cam in cameras.items():
            latest = cam.latest()
            if latest is None:
                raise ValueError(f"camera {name} has no picture yet")
            shapes[name] = tuple(latest[0].shape[:2])
        key = (root.resolve(), fps, tuple(sorted(shapes.items())))
        if self.recorder is None:
            if root.exists() and any(root.iterdir()):
                raise ValueError(f"{root} already holds data: pick a new dataset name")
            features = build_features(self.worker.driver.capabilities.dof, shapes)
            writer = self.writer_factory(root, repo_id, fps, features)
            self.recorder = Recorder(self.worker, cameras, fps, writer)
            self.root, self._key = root, key
            if self.info is not None:
                self._meta("botswain.json").write_text(json.dumps(self.info, indent=1, default=str),
                                                       encoding="utf-8")
        elif key != self._key:
            raise ValueError("cameras, image size or fps changed: Close dataset first, then start a new one")
        self.recorder.cameras = cameras
        self.recorder.start_episode(task.strip())

    def mismatch(self) -> str | None:
        """Why the running episode does not belong in this dataset, or None. One dataset per input: training
        normalises with the dataset's own stats, so a gamepad episode in a phone dataset mixes the conditions."""
        source = self.recorder.main_source if self.recorder else None
        if source is None or self.dataset_source is None or source == self.dataset_source:
            return None
        return f"this episode was driven by {source}, but this dataset holds {self.dataset_source} episodes"

    def _meta(self, name: str) -> Path:
        folder = self.root / "meta"
        folder.mkdir(parents=True, exist_ok=True)
        return folder / name

    def save(self, success: bool = True) -> int:
        """Ends the episode and writes it (encodes video: takes a few seconds). Returns the frame count.
        success=False keeps a failed attempt in the dataset, marked as failed in botswain_episodes.jsonl."""
        if self.recorder is None:
            return 0
        source = self.recorder.main_source
        n = self.recorder.save_episode()
        if n:
            line = {"episode_index": self.episodes_saved, "success": success, "frames": n, "task": self.recorder.task,
                    "input": source, "late_frames": self.recorder.late_frames}
            with self._meta("botswain_episodes.jsonl").open("a", encoding="utf-8") as f:
                f.write(json.dumps(line) + "\n")
            self.episodes_saved += 1
            if self.dataset_source is None:
                self.dataset_source = source
        return n

    def discard(self) -> None:
        if self.recorder is not None:
            self.recorder.discard_episode()

    def close(self) -> None:
        """Finalize the dataset (LeRobot needs this, or the files are unreadable)."""
        if self.recorder is not None:
            self.recorder.close()
        self.recorder, self._key = None, None
        self.dataset_source = None
