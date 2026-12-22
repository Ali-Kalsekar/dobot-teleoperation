"""Teleop latency, stage by stage, for every streamed target (the breakdown Phone2Act's 395 ms never had).

Per target that goes to the robot:
  in     the input sample arrived on the laptop (phone / VR websocket, gamepad poll, replay frame)
  out    the worker picked it, the gate passed it and the driver call started      -> queue_ms = out - in
  ack    the driver call returned (Dobot: the controller's reply to ServoP)        -> send_ms  = ack - out
and the measured TCP, so the tracking lag (how long the arm takes to be where it was told) can be found by
matching the two paths: the time shift that brings the measured path closest to the commanded one. Its residual
is the tracking error. Not covered: the input device's own delay (sensor + Wi-Fi to the laptop).

The worker writes every sample to logs/latency_<time>_<robot>.csv; summary() gives medians / p95 for the status bar,
the benchmark and the session's .json written on close.
"""

from __future__ import annotations

import json
import logging
import threading
import time
from collections import deque
from pathlib import Path

import numpy as np

log = logging.getLogger(__name__)

LAG_MAX_MS = 1500.0  # longest tracking lag searched for
LAG_STEP_MS = 5.0
MIN_TRAVEL_MM = 20.0  # less commanded travel than this: the lag can't be told from noise
HEADER = "source,t_in_ns,t_out_ns,t_ack_ns,queue_ms,send_ms,x,y,z\n"


class LatencyLog:
    def __init__(self, folder: Path | None = None, robot: str = "robot", keep_s: float = 120.0) -> None:
        self._targets: deque[tuple[str, int, int, int, float, float, float]] = deque(maxlen=int(keep_s * 60))
        self._states: deque[tuple[int, float, float, float]] = deque(maxlen=int(keep_s * 150))
        self._lock = threading.Lock()
        self._folder = folder
        self._robot = "".join(c if c.isalnum() else "_" for c in robot.lower())
        self._file = None
        self.path: Path | None = None
        self.count = 0
        self._last_flush = 0.0

    # ---- worker thread ----

    def target(self, source: str, t_in: int, t_out: int, t_ack: int, xyz: tuple[float, float, float]) -> None:
        row = (source, t_in, t_out, t_ack, float(xyz[0]), float(xyz[1]), float(xyz[2]))
        with self._lock:
            self._targets.append(row)
        self.count += 1
        self._write(row)

    def state(self, t_ns: int, xyz: tuple[float, float, float]) -> None:
        """Measured TCP; the worker logs it while streaming and shortly after (the arm is still catching up)."""
        with self._lock:
            if not self._states or self._states[-1][0] != t_ns:
                self._states.append((t_ns, float(xyz[0]), float(xyz[1]), float(xyz[2])))

    # ---- any thread ----

    def summary(self, since_ns: int = 0, until_ns: int | None = None) -> dict:
        """Medians and p95s over the targets sent in [since, until], plus rate, jitter, tracking lag and error."""
        with self._lock:
            rows = [r for r in self._targets if r[2] >= since_ns and (until_ns is None or r[2] <= until_ns)]
            states = list(self._states)
        out: dict = {"targets": len(rows)}
        if len(rows) < 2:
            return out
        t_in, t_out, t_ack = (np.array([r[i] for r in rows], dtype=np.int64) for i in (1, 2, 3))
        gaps = np.diff(t_out) / 1e6
        out.update(sources=sorted({r[0] for r in rows}),
                   rate_hz=float(1e3 / np.mean(gaps)), jitter_ms=float(np.std(gaps)), gap_max_ms=float(gaps.max()),
                   **_stats("queue_ms", (t_out - t_in) / 1e6), **_stats("send_ms", (t_ack - t_out) / 1e6))
        lag = tracking_lag(np.array([(r[3], r[4], r[5], r[6]) for r in rows], dtype=float),
                           np.array(states, dtype=float) if states else np.empty((0, 4)))
        if lag is not None:
            out.update(lag_ms=lag[0], track_rms_mm=lag[1], track_p95_mm=lag[2], track_raw_rms_mm=lag[3])
            out["total_ms"] = out["queue_ms"] + out["send_ms"] + lag[0]  # laptop arrival -> arm there (medians)
        return out

    def close(self) -> dict:
        """Closes the CSV and writes <same name>.json with the session's summary."""
        summary = self.summary()
        if self._file is not None:
            self._file.close()
            self._file = None
            if summary.get("targets", 0) >= 2:
                self.path.with_suffix(".json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
        return summary

    def _write(self, row: tuple) -> None:
        if self._folder is None:
            return
        try:
            if self._file is None:
                self._folder.mkdir(parents=True, exist_ok=True)
                self.path = self._folder / f"latency_{time.strftime('%Y%m%d_%H%M%S')}_{self._robot}.csv"
                self._file = self.path.open("w", encoding="utf-8", newline="")
                self._file.write(HEADER)
            s, t_in, t_out, t_ack, x, y, z = row
            self._file.write(f"{s},{t_in},{t_out},{t_ack},{(t_out - t_in) / 1e6:.3f},{(t_ack - t_out) / 1e6:.3f},"
                             f"{x:.3f},{y:.3f},{z:.3f}\n")
            now = time.monotonic()
            if now - self._last_flush > 1.0:  # a crash loses at most a second of rows
                self._file.flush()
                self._last_flush = now
        except OSError as e:
            log.warning("latency log disabled: %s", e)
            self._folder = None


def _stats(name: str, v: np.ndarray) -> dict:
    return {name: float(np.median(v)), f"{name}_p95": float(np.percentile(v, 95))}


def tracking_lag(targets: np.ndarray, states: np.ndarray) -> tuple[float, float, float, float] | None:
    """(lag ms, rms mm, p95 mm, rms mm without the shift) of the measured path against the commanded one.

    targets: rows (t_ack_ns, x, y, z), states: rows (t_ns, x, y, z). For each shift L the commanded point sent at t
    is compared with the measured TCP at t + L (linear interpolation); the L with the smallest mean distance wins.
    """
    if len(targets) < 10 or len(states) < 10:
        return None
    if np.sum(np.linalg.norm(np.diff(targets[:, 1:], axis=0), axis=1)) < MIN_TRAVEL_MM:
        return None
    ts = states[:, 0]
    best, raw = None, float("nan")
    for lag_ms in np.arange(0.0, LAG_MAX_MS + LAG_STEP_MS, LAG_STEP_MS):
        t = targets[:, 0] + lag_ms * 1e6
        ok = (t >= ts[0]) & (t <= ts[-1])
        if ok.sum() < 0.8 * len(t):  # the shifted window ran past the measured data
            break
        meas = np.stack([np.interp(t[ok], ts, states[:, i]) for i in (1, 2, 3)], axis=1)
        d = np.linalg.norm(meas - targets[ok, 1:], axis=1)
        score = float(np.mean(d))
        if best is None or score < best[0]:
            best = (score, float(lag_ms), d)
        if lag_ms == 0.0:
            raw = float(np.sqrt(np.mean(d ** 2)))
    if best is None:
        return None
    _, lag, d = best
    return lag, float(np.sqrt(np.mean(d ** 2))), float(np.percentile(d, 95)), raw
