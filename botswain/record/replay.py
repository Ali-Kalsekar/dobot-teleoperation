"""Replay a recorded episode on the arm: its `action` poses go back out as a teleop stream, through the gate.

Hold to run, like the phone's hold-to-move: the GUI calls hold_tick() every ~50 ms while the button is down, and the
replay pauses the moment ticks stop (button released, GUI frozen). STOP latches it like any other stream until the
button is let go. A replay starts (or resumes) only when the arm is near the frame it would go to next: "Move to
frame" brings it there with a joint move to that frame's recorded joints (checked by the gate like any move).

Angles are stored unwrapped (they can leave -180..180, see recorder.py); they are wrapped back here.
"""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from botswain.control.worker import RobotWorker
from botswain.core.clock import now_ns
from botswain.core.types import Gripper, GripperOpening, Joints, Mode, MoveTo, Pose, StreamTarget

log = logging.getLogger(__name__)

SOURCE = "replay"
HOLD_TIMEOUT_NS = 200_000_000  # no hold tick for this long: the button was let go (or the GUI froze)
START_TOLERANCE_MM = 30.0  # the arm must be this close to the next frame's target to start
GRIP_STEP = 0.05  # gripper changes smaller than this are not re-sent
GRIP_PERIOD_NS = 100_000_000  # at most 10 gripper commands a second
FOLLOW_FRAMES = 10  # frames sent without the worker taking the stream: the arm is not following, pause


@dataclass(frozen=True)
class Episode:
    index: int
    fps: int
    poses: np.ndarray  # (N, 6) action X Y Z Rx Ry Rz, angles unwrapped as recorded
    gripper: np.ndarray  # (N,) commanded opening 0..1
    joints: np.ndarray  # (N, dof) measured joints at each frame (for Move to frame)

    def __len__(self) -> int:
        return len(self.poses)


def load_episode(root: Path | str, index: int) -> Episode:
    import json

    import pandas as pd

    root = Path(root)
    fps = int(json.loads((root / "meta" / "info.json").read_text(encoding="utf-8"))["fps"])
    files = sorted((root / "data").glob("chunk-*/file-*.parquet"))
    cols = ["frame_index", "action", "observation.state"]
    parts = [pd.read_parquet(f, columns=cols, filters=[("episode_index", "==", index)]) for f in files]
    d = pd.concat(parts, ignore_index=True).sort_values("frame_index") if parts else pd.DataFrame()
    if d.empty:
        raise ValueError(f"episode {index} not found in {root}")
    action = np.stack(d["action"].to_numpy()).astype(float)
    state = np.stack(d["observation.state"].to_numpy()).astype(float)
    dof = state.shape[1] - 7  # state = joints, X Y Z Rx Ry Rz, gripper
    return Episode(index, fps, action[:, :6], action[:, 6], state[:, :dof])


def wrap_deg(a: np.ndarray) -> np.ndarray:
    return (a + 180.0) % 360.0 - 180.0


class Replayer:
    def __init__(self, worker: RobotWorker, episode: Episode, source: str = SOURCE) -> None:
        self.worker = worker
        self.source = source  # recorded as the input that drives the arm (replay, benchmark)
        self.episode = episode
        self.index = 0  # the next frame to send
        self.error: str | None = None  # why the last hold did not start, for the GUI
        self.running = False  # frames are going out right now
        self._held_ns: int | None = None
        self._need_release = False  # refused or paused by itself: ignore the hold until the button is let go
        self._owned = 0  # last frame sent while the worker had the replay as its stream owner
        self._grip_sent: float | None = None
        self._grip_ns = 0
        self._quit = threading.Event()
        self._thread = threading.Thread(target=self._loop, name="replay", daemon=True)
        self._thread.start()

    @property
    def done(self) -> bool:
        return self.index >= len(self.episode)

    def pose(self, i: int) -> Pose:
        p = self.episode.poses[min(i, len(self.episode) - 1)].copy()
        p[3:] = wrap_deg(p[3:])
        return Pose(*(float(v) for v in p))

    def hold_tick(self) -> None:
        if not self._need_release:
            self._held_ns = now_ns()

    def release(self) -> None:
        self._held_ns = None
        self._need_release = False

    def _refuse(self, why: str) -> None:
        """Stop and stay stopped until the button is let go and pressed again (like STOP)."""
        self.error = why
        self._held_ns = None
        self._need_release = True

    def seek(self, index: int) -> None:
        """Jump to a frame (only while paused)."""
        if not self.running:
            self.index = max(0, min(int(index), len(self.episode) - 1))

    def move_to_frame(self) -> None:
        """Joint move to the recorded joints of the next frame, so a replay can start there."""
        joints = self.episode.joints[min(self.index, len(self.episode) - 1)]
        self.worker.submit(MoveTo(Joints(joints), "joint"))

    def gap_mm(self) -> float:
        tcp = self.worker.latest_state().tcp
        return float(np.linalg.norm(np.array(tcp.xyz) - np.array(self.pose(self.index).xyz)))

    def close(self) -> None:
        self._quit.set()
        self._thread.join(1.0)

    def _held(self) -> bool:
        held = self._held_ns
        return held is not None and now_ns() - held < HOLD_TIMEOUT_NS

    def _loop(self) -> None:
        period = 1.0 / self.episode.fps
        next_t = time.perf_counter()
        while not self._quit.is_set():
            next_t += period
            held = self._held()
            if held and not self.running and not self.done:
                gap = self.gap_mm()
                if self.worker.latest_state().mode is Mode.MOVING:
                    self._refuse("the arm is still moving (Move to frame?): let go and hold again when it stops")
                elif gap > START_TOLERANCE_MM:
                    self._refuse(f"the arm is {gap:.0f} mm from frame {self.index}: press Move to frame first "
                                 f"(replay starts within {START_TOLERANCE_MM:g} mm)")
                else:
                    self.error = None
                    self.running = True
                    self._owned = self.index
            if self.running and (not held or self.done):
                self.running = False  # let go, or the episode ended: a hold=False sample stops the stream
                self.worker.stream(StreamTarget(self.worker.latest_state().tcp, now_ns(), self.source, False))
            if self.running:
                if self.worker.stream_owner == self.source:
                    self._owned = self.index
                elif self.index - self._owned > FOLLOW_FRAMES:
                    # Not enabled, STOP latched it, or another input moves the arm: don't run ahead of the arm.
                    self.index, self.running = self._owned, False
                    self._refuse(f"paused at frame {self.index}: the arm is not following (enabled? STOP?)")
                    self.worker.stream(StreamTarget(self.worker.latest_state().tcp, now_ns(), self.source, False))
                    continue
            if self.running:
                self.worker.stream(StreamTarget(self.pose(self.index), now_ns(), self.source, True))
                self._gripper(float(self.episode.gripper[self.index]))
                self.index += 1
            delay = next_t - time.perf_counter()
            if delay > 0:
                time.sleep(delay)
            else:
                next_t = time.perf_counter()
        if self.running:
            self.worker.stream(StreamTarget(self.worker.latest_state().tcp, now_ns(), self.source, False))

    def _gripper(self, opening: float) -> None:
        tool = self.worker.tool
        if tool is None or not np.isfinite(opening):
            return
        opening = min(max(opening, 0.0), 1.0)
        now, last = now_ns(), self._grip_sent
        if tool.caps.proportional:
            if last is not None and (abs(opening - last) < GRIP_STEP or now - self._grip_ns < GRIP_PERIOD_NS):
                return
            self.worker.submit(GripperOpening(round(opening, 3)))
        else:
            is_open = opening >= 0.5
            if last is not None and (last >= 0.5) == is_open:
                return
            self.worker.submit(Gripper(is_open))
        self._grip_sent, self._grip_ns = opening, now
