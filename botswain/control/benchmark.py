"""Benchmark: the same small test motion on any robot, measured the same way (cross-vendor numbers for papers).

The motion starts and ends at the arm's current pose: out and back along one base axis, `cycles` times, with a
smooth (1 - cos) profile so it starts and stops without a jump, then a short hold so the arm can catch up. It is
streamed like teleop (Replayer, hold to run, through the gate), so it measures exactly the teleop path: stream
rate and jitter, queue and send time, tracking lag and tracking error (control/latency.py).
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from botswain.core.types import Joints, Pose
from botswain.record.replay import Episode

SOURCE = "benchmark"
HOLD_END_S = 1.5  # the last pose is held this long: the arm finishes the motion inside the measurement


@dataclass(frozen=True)
class Motion:
    axis: str = "X"  # base axis: X, Y or Z
    amplitude_mm: float = 30.0
    period_s: float = 4.0
    cycles: int = 3

    def describe(self) -> str:
        return (f"{self.cycles} x out {self.amplitude_mm:g} mm along base {self.axis} and back, {self.period_s:g} s "
                f"each (peak {np.pi * self.amplitude_mm / self.period_s:.0f} mm/s)")


def make_episode(start: Pose, joints: Joints, motion: Motion, fps: int) -> Episode:
    t = np.arange(0.0, motion.cycles * motion.period_s + HOLD_END_S, 1.0 / fps)
    phase = np.minimum(t, motion.cycles * motion.period_s)
    offset = motion.amplitude_mm * (1.0 - np.cos(2.0 * np.pi * phase / motion.period_s)) / 2.0
    poses = np.tile(np.array(start.as_list(), dtype=float), (len(t), 1))
    poses[:, "XYZ".index(motion.axis)] += offset
    return Episode(index=0, fps=fps, poses=poses, gripper=np.full(len(t), np.nan),
                   joints=np.tile(np.array(joints.values, dtype=float), (len(t), 1)))


def save_report(folder: Path, robot: str, motion: Motion, summary: dict) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    name = "".join(c if c.isalnum() else "_" for c in robot.lower())
    path = folder / f"benchmark_{time.strftime('%Y%m%d_%H%M%S')}_{name}.json"
    path.write_text(json.dumps({"robot": robot, "motion": motion.__dict__, "result": summary}, indent=1),
                    encoding="utf-8")
    return path


ROWS = (  # (summary key, label, unit) in the order the dialog shows them
    ("rate_hz", "Stream rate", "Hz"), ("jitter_ms", "Stream jitter (std of gaps)", "ms"),
    ("gap_max_ms", "Longest gap between targets", "ms"), ("queue_ms", "Queue: input -> command out (median)", "ms"),
    ("queue_ms_p95", "Queue p95", "ms"), ("send_ms", "Send: command out -> controller ack (median)", "ms"),
    ("send_ms_p95", "Send p95", "ms"), ("lag_ms", "Tracking lag: command -> arm there", "ms"),
    ("track_rms_mm", "Tracking error after the lag (RMS)", "mm"), ("track_p95_mm", "Tracking error p95", "mm"),
    ("track_raw_rms_mm", "Tracking error without lag shift (RMS)", "mm"),
    ("total_ms", "Total: input on laptop -> arm there", "ms"),
)
