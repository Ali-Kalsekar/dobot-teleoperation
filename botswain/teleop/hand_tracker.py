"""Webcam + MediaPipe hand tracking -> HandSnapshot (index fingertip, palm size = depth, palm orientation, fingers).

Ported from the earlier dobot_teleop/hand_tracker.py vision app. Needs the `hand` extra (mediapipe) and the model
assets/hand/hand_landmarker.task. If the Cameras page already runs the same webcam (for recording), the tracker
reads that camera's newest frame instead of opening the device a second time (Windows allows only one opener).
Times are time.perf_counter() seconds, the same clock as botswain.core.clock.now_ns.
"""

from __future__ import annotations

import logging
import math
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np

MODEL_PATH = Path(__file__).resolve().parents[2] / "assets" / "hand" / "hand_landmarker.task"

log = logging.getLogger(__name__)

CONNECTIONS = ((0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8), (5, 9), (9, 10), (10, 11), (11, 12),
               (9, 13), (13, 14), (14, 15), (15, 16), (13, 17), (17, 18), (18, 19), (19, 20), (0, 17))
FINGERS = ((8, 5), (12, 9), (16, 13), (20, 17))         # (tip, knuckle)


@dataclass
class HandSnapshot:
    t: float = 0.0                 # monotonic capture time of the frame this came from
    frame_id: int = 0
    tracked: bool = False
    conf: float = 0.0
    center: tuple = (0.5, 0.5)     # INDEX FINGERTIP, 0..1 of the (mirrored) image
    mcp: tuple = (0.5, 0.5)        # index knuckle (landmark 5): steady while the fingers curl
    scale: float = 0.0             # palm length / image height (grows as the hand nears the camera) = depth
    roll: float = 0.0              # deg; + = wrist tilted clockwise on screen
    ext: int = 0                   # extended fingers, 0..4
    stable: int = 0                # consecutive tracked frames
    palm_R: tuple = None           # 3x3 palm orientation (9 floats, row-major) in camera axes: x right, y up, z toward camera
    landmarks: list = None         # [(x, y)] * 21, normalised
    frame: object = None           # RGB uint8 image (mirrored) for the preview
    fps: float = 0.0


# =================================================================== features from landmarks
def features_from_landmarks(lms, w, h):
    """center = index fingertip; mcp = index knuckle; scale = palm length / height; roll; extended-finger count."""
    pts = np.array(lms, dtype=float) * np.array([w, h], dtype=float)
    wrist, mid = pts[0], pts[9]
    d = mid - wrist
    scale = float(np.hypot(*d)) / h
    roll = math.degrees(math.atan2(d[0], -d[1]))
    ext = sum(np.hypot(*(pts[t] - wrist)) > 1.35 * np.hypot(*(pts[k] - wrist)) for t, k in FINGERS)
    tip = (float(lms[8][0]), float(lms[8][1]))
    mcp = (float(lms[5][0]), float(lms[5][1]))
    return tip, mcp, scale, roll, int(ext)


def palm_rotation(l3, w, h):
    """Palm orientation as a rotation matrix in camera axes (x right, y up, z toward the camera).
    Columns are the palm's side (index -> pinky), fingers (wrist -> middle knuckle) and normal directions.
    Only the CHANGE from the neutral pose is used, so the (arbitrary) normal sign and handedness don't matter."""
    P = np.array([[x * w, -y * h, -z * w] for x, y, z in l3], dtype=float)   # MediaPipe z shares the x scale
    fwd = P[9] - P[0]
    fwd /= (np.linalg.norm(fwd) + 1e-9)
    side = P[17] - P[5]
    side -= fwd * float(np.dot(side, fwd))
    side /= (np.linalg.norm(side) + 1e-9)
    normal = np.cross(fwd, side)
    normal /= (np.linalg.norm(normal) + 1e-9)
    return np.column_stack((side, fwd, normal))


# =================================================================== camera + detection
class _Capture(threading.Thread):
    """Always holds the newest frame (so detection never works on a backlog) with its capture time."""

    def __init__(self, index):
        super().__init__(name="camera", daemon=True)
        self.index = index
        self._lock = threading.Lock()
        self._frame, self._t, self._id = None, 0.0, 0
        self._stop = threading.Event()
        self.error = ""
        self.opened = threading.Event()

    def run(self):
        import cv2
        cap = None
        # Media Foundation first: on the dev PC it delivered 25 fps vs 14 fps with DirectShow.
        for backend, name in ((cv2.CAP_MSMF, "MSMF"), (cv2.CAP_DSHOW, "DSHOW")):
            c = cv2.VideoCapture(self.index, backend)
            if c.isOpened():
                cap = c
                log.info("camera %d opened with %s", self.index, name)
                break
            c.release()
        if cap is None:
            self.error = f"Camera {self.index} could not be opened (in use by another app, or wrong index)"
            self.opened.set()
            return
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FPS, 30)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        log.info("camera %d opened: %dx%d", self.index, cap.get(cv2.CAP_PROP_FRAME_WIDTH), cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.opened.set()
        fails = 0
        while not self._stop.is_set():
            ok, frame = cap.read()
            if not ok or frame is None:
                fails += 1
                if fails == 60:
                    self.error = "Camera stopped delivering frames"
                    log.error(self.error)
                time.sleep(0.02)
                continue
            fails = 0
            with self._lock:
                self._frame, self._t, self._id = frame, time.perf_counter(), self._id + 1
        cap.release()
        log.info("camera released")

    def latest(self):
        with self._lock:
            return self._id, self._t, self._frame

    def stop(self):
        self._stop.set()


def prewarm():
    """Import OpenCV + MediaPipe in the background at app start (mediapipe alone takes ~10 s to import)."""
    def _go():
        t = time.perf_counter()
        try:
            import cv2  # noqa: F401
            import mediapipe  # noqa: F401
            from mediapipe.tasks import python  # noqa: F401
            from mediapipe.tasks.python import vision  # noqa: F401
            log.info("vision libraries preloaded in %.1f s", time.perf_counter() - t)
        except Exception as e:  # noqa: BLE001
            log.warning("vision libraries not available: %s", e)
    threading.Thread(target=_go, name="vision-prewarm", daemon=True).start()


def available() -> str:
    """"" if hand tracking can run, else why not (shown on the Teleop page)."""
    try:
        import mediapipe  # noqa: F401
    except ImportError:
        return "mediapipe is not installed: pip install -e .[hand]"
    if not MODEL_PATH.exists():
        return f"hand model missing: {MODEL_PATH}"
    return ""


class _SharedCamera:
    """Reads frames from a camera the Cameras page already runs (botswain.sensors.cameras.CameraThread)."""

    def __init__(self, camera) -> None:
        self.camera = camera
        self.error = ""
        self.opened = threading.Event()
        self.opened.set()
        self._last_t = None
        self._id = 0

    def start(self) -> None:
        pass

    def latest(self):
        got = self.camera.latest()
        if got is None:
            return self._id, 0.0, None
        frame, t_ns = got
        if t_ns != self._last_t:
            self._last_t, self._id = t_ns, self._id + 1
        return self._id, t_ns / 1e9, frame

    def stop(self) -> None:
        pass  # the Cameras page owns the device


class HandTracker:
    def __init__(self, camera_index: int = 0, model_path: Path = MODEL_PATH,
                 shared_cameras: Callable[[], list] = list) -> None:
        """shared_cameras: the Cameras page's running CameraThreads; one with the same index is reused."""
        self.camera_index = camera_index
        self.model_path = Path(model_path)
        self._shared_cameras = shared_cameras
        self.source = ""  # "own" or "shared" while running
        self.status = "off"            # off | starting | running | error
        self.error = ""
        self._snap = HandSnapshot()
        self._lock = threading.Lock()
        self._thread = None
        self._cap = None
        self._stop = threading.Event()
        self._injected = None

    def snapshot(self):
        if self._injected is not None:         # tests
            return self._injected
        with self._lock:
            return self._snap

    def inject(self, snap):
        self._injected = snap

    def start(self, camera_index: int | None = None) -> None:
        if self._thread and self._thread.is_alive():
            return
        if camera_index is not None:
            self.camera_index = camera_index
        self._stop.clear()
        self.status, self.error = "starting", ""
        self._thread = threading.Thread(target=self._run, args=(self.camera_index,), name="hand-tracker", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._cap:
            self._cap.stop()
        if self._thread:
            self._thread.join(3.0)
        self.status = "off"
        with self._lock:
            self._snap = HandSnapshot()
        log.info("hand tracker stopped")

    def _run(self, index):
        try:
            import cv2
            import mediapipe as mp
            from mediapipe.tasks import python as mp_tasks
            from mediapipe.tasks.python import vision as mp_vision
            path = str(self.model_path)
            if not self.model_path.exists():
                raise FileNotFoundError(f"hand model not found: {path}")
            shared = next((c for c in self._shared_cameras() if getattr(c, "index", None) == index), None)
            self._cap = cap = _SharedCamera(shared) if shared is not None else _Capture(index)
            self.source = "shared" if shared is not None else "own"
            cap.start()
            cap.opened.wait(8.0)
            if cap.error:
                raise RuntimeError(cap.error)
            lm = mp_vision.HandLandmarker.create_from_options(mp_vision.HandLandmarkerOptions(
                base_options=mp_tasks.BaseOptions(model_asset_path=path),
                running_mode=mp_vision.RunningMode.VIDEO, num_hands=1,
                min_hand_detection_confidence=0.6, min_tracking_confidence=0.6))
            log.info("hand model loaded: %s", path)
        except Exception as e:
            log.exception("hand tracker failed to start")
            self.status, self.error = "error", str(e)
            return
        self.status = "running"
        last_id, last_ts, stable, fps = 0, 0, 0, 0.0
        t_prev = time.perf_counter()
        try:
            while not self._stop.is_set():
                fid, t, frame = cap.latest()
                if cap.error:
                    raise RuntimeError(cap.error)
                if fid == last_id or frame is None:
                    time.sleep(0.004)
                    continue
                last_id = fid
                frame = cv2.flip(frame, 1)                 # mirror: moving right looks like moving right
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                h, w = rgb.shape[:2]
                last_ts = max(last_ts + 1, int(time.perf_counter() * 1000))
                res = lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), last_ts)
                now = time.perf_counter()
                fps = 0.9 * fps + 0.1 / max(1e-4, now - t_prev) if fps else 1.0 / max(1e-4, now - t_prev)
                t_prev = now
                if res.hand_landmarks:
                    pts = [(p.x, p.y) for p in res.hand_landmarks[0]]
                    tip, mcp, scale, roll, ext = features_from_landmarks(pts, w, h)
                    palm = tuple(float(v) for v in palm_rotation([(p.x, p.y, p.z) for p in res.hand_landmarks[0]], w, h).ravel())
                    conf = float(res.handedness[0][0].score) if res.handedness else 0.0
                    stable += 1
                    snap = HandSnapshot(t=t, frame_id=fid, tracked=True, conf=conf, center=tip, mcp=mcp, scale=scale,
                                        roll=roll, ext=ext, stable=stable, palm_R=palm, landmarks=pts, frame=rgb, fps=fps)
                else:
                    stable = 0
                    snap = HandSnapshot(t=t, frame_id=fid, tracked=False, stable=0, frame=rgb, fps=fps)
                with self._lock:
                    self._snap = snap
        except Exception as e:
            log.exception("hand tracker loop failed")
            self.status, self.error = "error", str(e)
        finally:
            try:
                lm.close()
            except Exception:
                log.debug("hand model close failed", exc_info=True)
            cap.stop()
            if self.status == "running":
                self.status = "off"

