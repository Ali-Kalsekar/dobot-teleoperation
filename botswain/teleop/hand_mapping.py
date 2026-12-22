"""Webcam hand -> robot target. Pure logic (no camera, no robot), tested with made-up snapshots.

Ported from the earlier dobot_teleop/hand.py vision app.

  index fingertip left/right -> robot Y      fingertip up/down -> robot Z      hand toward the camera -> robot X
  wrist turn -> Rx      wrist pitch -> Ry      wrist tilt on screen -> Rz
  fist = close the gripper, open palm = open it

It is a CLUTCH: arming (or the hand coming back after it was lost) makes the finger's present spot equal the
robot's present pose, so nothing jumps. Median + EMA filters, a dead zone with hysteresis and time smoothing keep
camera noise out of the target; the safety gate's teleop rules then apply exactly as for the phone.
Times are time.perf_counter() seconds (the same clock as botswain.core.clock.now_ns).
"""

from __future__ import annotations

import copy
import math
import time
from dataclasses import dataclass

import numpy as np

from botswain.core.types import Pose

DEFAULTS = {
    "travel_mm": {"x": 200.0, "y": 200.0, "z": 150.0},  # robot travel for a hand move across the whole "box"
    "box_width": 0.5, "box_height": 0.6, "depth_range": 0.10,  # the box: fractions of the image / palm size change
    "travel_deg": {"x": 45.0, "y": 45.0, "z": 45.0},  # robot Rx / Ry / Rz for +-35 deg of wrist
    "rotation": False,  # follow the wrist too (off for first runs, like the phone)
    "gripper_gestures": True,  # fist = close, open palm = open
    "invert": {"x": False, "y": False, "z": False},
}


def default_settings() -> dict:
    return copy.deepcopy(DEFAULTS)


# wrist angle that counts as "full" (the robot then turns travel_deg)
FULL_WRIST_DEG = 35.0
DEAD_MM, ENTER_MM = 1.0, 4.0           # position: dead zone; must exceed ENTER to leave rest (hysteresis)
DEAD_DEG, ENTER_DEG = 2.5, 5.5
TAU_POS_S, TAU_ANG_S = 0.15, 0.40      # extra time smoothing of the robot offsets
EMA = 0.35                             # camera-frame smoothing (angles are filtered harder)
MARGIN = 0.04                          # fingertip this close to the image edge = lost


def wrap180(a):
    return (a + 180.0) % 360.0 - 180.0


def matrix_to_euler(r):
    """Dobot Rx, Ry, Rz (degrees) of a rotation matrix."""
    sy = -r[2, 0]
    ry = math.asin(max(-1.0, min(1.0, sy)))
    if abs(abs(sy) - 1) > 1e-6:
        rx, rz = math.atan2(r[2, 1], r[2, 2]), math.atan2(r[1, 0], r[0, 0])
    else:
        rx, rz = math.atan2(-r[1, 2], r[1, 1]), 0.0
    return [math.degrees(rx), math.degrees(ry), math.degrees(rz)]


@dataclass
class HandResult:
    engaged: bool = False
    reason: str = "Hand control is off"
    goal: tuple = None                  # ([x, y, z], (rx, ry, rz)) absolute, or None
    gripper: object = None              # True = close, False = open, None = no request
    gesture: str = "open"


class HandMapper:
    def __init__(self, vcfg):
        self.v = vcfg
        self.armed = False
        self._reset()

    def _reset(self):
        self._hist, self._recent_p, self._recent_R = [], [], []
        self._filt = None
        self._neutral = None            # (px, py, scale, roll)
        self._R0 = np.eye(3)
        self._anchor = None             # robot pose when the neutral was captured
        self._prev = dict.fromkeys(("x", "y", "z", "rx", "ry", "rz"), 0.0)
        self._t_out = None
        self._fid = None
        self._g_fid = None
        self._last_good = None
        self._open_off = (0.0, 0.12)
        self._gest, self._gest_cand, self._gest_n = "open", "open", 0
        self._grip_sent, self._rebase, self._t_toggle = "open", True, 0.0

    # ------------------------------------------------------------------ operator actions
    def arm(self):
        self.armed = True
        self._neutral = None            # captured on the next good frame
        self._anchor = None
        self._prev = dict.fromkeys(self._prev, 0.0)
        self._filt = None
        self._hist = []

    def reanchor(self):
        """The next good frame becomes the new neutral, on the robot's pose then (after a teleport refusal)."""
        self._neutral = None

    def disarm(self):
        self.armed = False
        self._neutral = None

    # ------------------------------------------------------------------ helpers
    def _point(self, snap):
        """Index fingertip; while the hand is a fist the tip is hidden, so use the knuckle + the learnt tip offset."""
        if snap.ext >= 3:
            off = (snap.center[0] - snap.mcp[0], snap.center[1] - snap.mcp[1])
            self._open_off = tuple(0.8 * a + 0.2 * b for a, b in zip(self._open_off, off))
            self._last_good = snap.center
            return snap.center
        if snap.ext <= 1:
            p = (snap.mcp[0] + self._open_off[0], snap.mcp[1] + self._open_off[1])
            self._last_good = p
            return p
        return self._last_good or snap.center

    @staticmethod
    def _palm(snap):
        return np.array(snap.palm_R, float).reshape(3, 3) if snap.palm_R is not None else np.eye(3)

    def _gesture(self, snap, good, now):
        v = self.v
        if snap.tracked and snap.frame_id != self._g_fid:
            self._g_fid = snap.frame_id
            cand = "fist" if snap.ext <= 1 else "open" if snap.ext >= 3 else self._gest_cand
            self._gest_n = self._gest_n + 1 if cand == self._gest_cand else 1
            self._gest_cand = cand
            if self._gest_n >= 6:
                self._gest = cand
        if not (v.get("gripper_gestures", True) and good):
            self._rebase = True
            return None
        if self._rebase:                      # learn the present gesture silently first: nothing actuates by surprise
            if self._gest_n >= 6:
                self._grip_sent, self._rebase = self._gest, False
            return None
        if self._gest != self._grip_sent and now - self._t_toggle >= 1.0:
            self._grip_sent, self._t_toggle = self._gest, now
            return self._gest == "fist"
        return None

    # ------------------------------------------------------------------ main entry (call at ~30-60 Hz)
    def update(self, snap, robot_pose: Pose | None, now: float | None = None) -> HandResult:
        """snap: HandSnapshot; robot_pose: the robot's measured TCP (None = not ready to move)."""
        now = time.perf_counter() if now is None else now
        v = self.v
        new_frame = snap.tracked and snap.frame_id != self._fid
        if new_frame:
            self._fid = snap.frame_id
            pt = self._point(snap)
            self._recent_p = (self._recent_p + [(pt[0], pt[1], snap.scale)])[-8:]
            if snap.palm_R is not None:
                self._recent_R = (self._recent_R + [self._palm(snap)])[-8:]
        elif not snap.tracked:
            self._recent_p, self._recent_R = [], []
        good_view = (snap.tracked and snap.stable >= 5 and snap.conf >= 0.7 and (now - snap.t) < 0.25)
        res = HandResult(gesture=self._gest)
        res.gripper = self._gesture(snap, good_view, now)        # the gripper gestures work armed or not
        res.gesture = self._gest
        if not self.armed:
            return res
        if robot_pose is None:
            res.reason = "Connect to the robot first"
            return res
        # ---- is the hand usable right now?
        pt = self._point(snap) if snap.tracked else None
        if not snap.tracked:
            reason = "No hand in view"
        elif (now - snap.t) > 0.25:
            reason = "Camera frame is old"
        elif snap.stable < 5:
            reason = "Hand just appeared - settling"
        elif snap.conf < 0.7:
            reason = "Hand not clearly detected"
        elif not (MARGIN <= pt[0] <= 1 - MARGIN and MARGIN <= pt[1] <= 1 - MARGIN):
            reason = "Fingertip at the edge of the image"
        else:
            reason = ""
        if reason:
            res.reason = reason
            self._neutral = None                      # clutch: re-anchor when the hand is back
            self._t_out = None
            return res
        if self._neutral is None:
            if len(self._recent_p) < 3:
                res.reason = "Hand just appeared - settling"
                return res
            m = np.median(np.array(self._recent_p), axis=0)         # median of recent frames: one noisy frame must not set it
            self._neutral = (float(m[0]), float(m[1]), max(1e-4, float(m[2])), snap.roll)
            if len(self._recent_R) >= 3:
                U, _s, Vt = np.linalg.svd(np.mean(self._recent_R, axis=0))
                self._R0 = U @ Vt
            else:
                self._R0 = self._palm(snap)
            self._anchor = robot_pose.as_list()
            self._filt = [self._neutral[0], self._neutral[1], self._neutral[2], snap.roll, 0.0, 0.0]
            self._hist = []
            self._prev = dict.fromkeys(self._prev, 0.0)
            self._t_out = None
        # ---- filter (new frames only): median of 3, then EMA (angles filtered harder)
        if new_frame:
            rx, ry, _rz = matrix_to_euler(self._palm(snap) @ self._R0.T) if snap.palm_R is not None else (0.0, 0.0, 0.0)
            raw = (pt[0], pt[1], snap.scale, snap.roll, rx, ry)
            if self._hist:
                raw = raw[:3] + (self._hist[-1][3] + wrap180(raw[3] - self._hist[-1][3]),) + raw[4:]   # unwrap the tilt
            self._hist = (self._hist + [raw])[-3:]
            med = [float(np.median([h[i] for h in self._hist])) for i in range(6)]
            al = [EMA, EMA, EMA, EMA * 0.5, EMA * 0.4, EMA * 0.4]
            self._filt = [a * m + (1 - a) * f for a, m, f in zip(al, med, self._filt)]
        f, n = self._filt, self._neutral
        dt = min(0.2, now - self._t_out) if self._t_out else 0.033
        self._t_out = now
        raw_off = self._offsets(f, n, v)
        goal_off = self._shape(raw_off, dt)
        a = self._anchor
        res.goal = ([a[0] + goal_off["x"], a[1] + goal_off["y"], a[2] + goal_off["z"]],
                    (wrap180(a[3] + goal_off["rx"]), wrap180(a[4] + goal_off["ry"]), wrap180(a[5] + goal_off["rz"])))
        res.engaged, res.reason = True, "Engaged - the robot follows your index finger"
        return res

    # ------------------------------------------------------------------ offsets
    def _offsets(self, f, n, v):
        tr, tdeg, inv = v["travel_mm"], v["travel_deg"], v.get("invert", {})
        horiz = (f[0] - n[0]) / v["box_width"]
        vert = (n[1] - f[1]) / v["box_height"]
        depth = (f[2] - n[2]) / v["depth_range"]
        tilt = wrap180(f[3] - n[3]) / FULL_WRIST_DEG
        pitch, turn = f[4] / FULL_WRIST_DEG, f[5] / FULL_WRIST_DEG
        clip = lambda x: max(-1.0, min(1.0, x))
        sgn = lambda ax: -1.0 if inv.get(ax) else 1.0
        out = {"x": clip(depth) * tr["x"] * sgn("x"), "y": clip(horiz) * tr["y"] * sgn("y"), "z": clip(vert) * tr["z"] * sgn("z")}
        if v.get("rotation", True):
            out.update({"rx": clip(turn) * tdeg["x"], "ry": clip(pitch) * tdeg["y"], "rz": clip(tilt) * tdeg["z"]})
        else:
            out.update({"rx": 0.0, "ry": 0.0, "rz": 0.0})
        return out

    def _shape(self, off, dt):
        """Dead zone with hysteresis, then time smoothing: a still hand gives a still arm."""
        res = {}
        for k, val in off.items():
            lin = k in ("x", "y", "z")
            dead, enter, tau = (DEAD_MM, ENTER_MM, TAU_POS_S) if lin else (DEAD_DEG, ENTER_DEG, TAU_ANG_S)
            val = 0.0 if abs(val) < dead else val - math.copysign(dead, val)
            if self._prev[k] == 0.0 and abs(val) < enter - dead:
                val = 0.0
            al = 1.0 - math.exp(-max(dt, 1e-3) / tau)
            val = self._prev[k] + al * (val - self._prev[k])
            res[k] = 0.0 if abs(val) < 0.02 else val
        self._prev = dict(res)
        return res
