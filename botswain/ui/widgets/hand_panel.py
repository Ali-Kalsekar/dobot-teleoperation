"""Webcam hand teleop on the Teleop page: camera on/off, Arm, the live picture with the tracked hand, and the
mapping (reach, rotation, gestures, axis directions). The control loop runs on its own thread (teleop/hand.py)."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QCheckBox, QGridLayout, QHBoxLayout, QLabel, QPushButton, QSpinBox, QWidget

from botswain.control.worker import RobotWorker
from botswain.teleop.hand import HandTeleop
from botswain.teleop.hand_tracker import CONNECTIONS, HandSnapshot, HandTracker, available
from botswain.ui.theme import mono_font, set_role
from botswain.ui.widgets.panel import Panel

HAND_KEYS = [("Arm / Disarm", "move the arm (Disarm, or losing the hand = stop)"),
             ("Index fingertip", "left / right = robot Y, up / down = robot Z"),
             ("Hand toward the camera", "robot X (the palm's size is the depth)"),
             ("Wrist turn / pitch / tilt", "Rx / Ry / Rz, when rotation following is on"),
             ("Fist / open palm", "close / open the gripper (at most once a second)"),
             ("Hand lost or at the edge", "the arm holds; it re-centres when the hand is back"),
             ("Space / Esc", "STOP (as everywhere); press Arm again to move")]
PREVIEW_W, PREVIEW_H = 400, 300


def _button(text: str, role: str) -> QPushButton:
    b = set_role(QPushButton(text), role)
    b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    return b


class HandPanel(Panel):
    def __init__(self, worker: RobotWorker, log: Callable[[str, str], None], cameras: Callable[[], list] = list,
                 tracker: HandTracker | None = None, parent: QWidget | None = None) -> None:
        super().__init__("Webcam hand", "MediaPipe · index finger + wrist", parent)
        self._log = log
        self.tracker = tracker or HandTracker(shared_cameras=cameras)
        self.teleop = HandTeleop(worker, self.tracker.snapshot)

        row = QHBoxLayout()
        row.addWidget(set_role(QLabel("Camera"), "lab"))
        self.camera_spin = QSpinBox()
        self.camera_spin.setRange(0, 9)
        self.camera_spin.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.camera_spin.setToolTip("Webcam index (0 = the first one). If the Cameras page runs it, its picture is shared.")
        row.addWidget(self.camera_spin)
        self.camera_btn = _button("Start camera", "btn")
        self.camera_btn.clicked.connect(self.toggle_camera)
        row.addWidget(self.camera_btn)
        self.arm_btn = _button("Arm hand control", "primary")
        self.arm_btn.clicked.connect(self.toggle_arm)
        row.addWidget(self.arm_btn)
        row.addStretch(1)
        self.body_layout.addLayout(row)
        self.status_label = set_role(QLabel(""), "lab")
        self.status_label.setWordWrap(True)
        self.body_layout.addWidget(self.status_label)
        self.preview = set_role(QLabel("Camera is off"), "placeholder")
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setFixedSize(PREVIEW_W, PREVIEW_H)
        self.body_layout.addWidget(self.preview)
        self.live = QLabel("")
        self.live.setFont(mono_font(12))
        self.body_layout.addWidget(self.live)

        self._timer = QTimer(self)
        self._timer.setInterval(66)  # ~15 Hz picture; the control loop itself runs at 60 Hz
        self._timer.timeout.connect(self.refresh)
        self._timer.start()
        self.refresh()

    # ---- actions ----

    def toggle_camera(self) -> None:
        if self.tracker.status in ("running", "starting"):
            self.teleop.stop()
            self.tracker.stop()
            self._log("info", "hand camera off")
            return
        why = available()
        if why:
            self._log("error", f"hand tracking: {why}")
            return
        self.tracker.start(self.camera_spin.value())
        self.teleop.start()
        self._log("info", f"hand camera {self.camera_spin.value()} starting (MediaPipe takes a few seconds)")

    def toggle_arm(self) -> None:
        if self.teleop.armed:
            self.teleop.disarm()
            self._log("info", "hand control disarmed")
            return
        why = self.teleop.arm()
        if why:
            self._log("warn", f"hand control not armed: {why}")
        else:
            self._log("info", "hand control armed: the arm follows your index finger")

    def shutdown(self) -> None:
        self.teleop.stop()
        self.tracker.stop()

    # ---- display ----

    def refresh(self) -> None:
        status = self.tracker.status
        on = status in ("running", "starting")
        self.camera_btn.setText("Stop camera" if on else "Start camera")
        self.camera_spin.setEnabled(not on)
        self.arm_btn.setText("Disarm" if self.teleop.armed else "Arm hand control")
        self.arm_btn.setEnabled(self.teleop.armed or status == "running")
        if self.teleop.disarm_reason and not self.teleop.armed:
            self._log("warn", f"hand control {self.teleop.disarm_reason}")
            self.teleop.disarm_reason = ""
        res = self.teleop.last
        if status == "error":
            text = f"Camera: {self.tracker.error}"
        elif not on:
            text = available() or "Start the camera, hold your hand up with the index finger out, then Arm."
        elif status == "starting":
            text = "Starting the camera and the hand model..."
        elif self.teleop.armed:
            text = res.reason
        else:
            shared = " (shared with the Cameras page)" if self.tracker.source == "shared" else ""
            text = f"Camera running{shared}. Gesture: {res.gesture}. Press Arm hand control to move."
        self.status_label.setText(text)
        snap = self.tracker.snapshot()
        self.live.setText(f"{snap.fps:4.1f} fps · {'hand' if snap.tracked else 'no hand'} · "
                          f"{'ENGAGED' if res.engaged else 'holding still'}" if status == "running" else "")
        self._paint(snap)

    def _paint(self, snap: HandSnapshot) -> None:
        if self.tracker.status != "running" or snap.frame is None:
            self.preview.setPixmap(QPixmap())
            self.preview.setText("Camera is off" if self.tracker.status == "off" else f"Camera: {self.tracker.status}")
            return
        h, w = snap.frame.shape[:2]
        pm = QPixmap.fromImage(QImage(snap.frame.data, w, h, 3 * w, QImage.Format.Format_RGB888).copy())
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if snap.tracked and snap.landmarks:
            p.setPen(QPen(QColor("#4cd08a"), 2))
            for a, b in CONNECTIONS:
                p.drawLine(QPointF(snap.landmarks[a][0] * w, snap.landmarks[a][1] * h),
                           QPointF(snap.landmarks[b][0] * w, snap.landmarks[b][1] * h))
            p.setPen(QPen(QColor("#ff5252"), 3))
            p.setBrush(QColor("#ff5252"))
            p.drawEllipse(QPointF(snap.center[0] * w, snap.center[1] * h), 7, 7)
        neutral = self.teleop.mapper._neutral if self.teleop.armed else None
        if neutral:  # where the clutch anchored: the finger here = the robot where it was
            p.setPen(QPen(QColor("#e0a040"), 2))
            x, y = neutral[0] * w, neutral[1] * h
            p.drawLine(QPointF(x - 14, y), QPointF(x + 14, y))
            p.drawLine(QPointF(x, y - 14), QPointF(x, y + 14))
        p.end()
        self.preview.setPixmap(pm.scaled(self.preview.size(), Qt.AspectRatioMode.KeepAspectRatio,
                                         Qt.TransformationMode.SmoothTransformation))


class HandMapping(QWidget):
    """Reach per axis, rotation following, gestures and axis directions. Every change re-centres the clutch."""

    def __init__(self, teleop: HandTeleop, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.teleop = teleop
        s = teleop.settings
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(10)
        grid.addWidget(set_role(QLabel("Reach (mm across the box)"), "lab"), 0, 0, 1, 4)
        self.reach: dict[str, QSpinBox] = {}
        self.invert: dict[str, QCheckBox] = {}
        for col, axis in enumerate(("x", "y", "z")):
            spin = QSpinBox()
            spin.setRange(20, 400)
            spin.setSingleStep(10)
            spin.setSuffix(" mm")
            spin.setPrefix(f"{axis.upper()} ")
            spin.setValue(int(s["travel_mm"][axis]))
            spin.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
            spin.valueChanged.connect(self._changed)
            grid.addWidget(spin, 1, col)
            self.reach[axis] = spin
            box = QCheckBox(f"Invert {axis.upper()}")
            box.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            box.setChecked(bool(s["invert"].get(axis)))
            box.toggled.connect(self._changed)
            grid.addWidget(box, 2, col)
            self.invert[axis] = box
        self.rotation_box = QCheckBox("Follow wrist rotation (off for first runs)")
        self.rotation_box.setChecked(bool(s["rotation"]))
        self.gesture_box = QCheckBox("Fist / open palm drives the gripper")
        self.gesture_box.setChecked(bool(s["gripper_gestures"]))
        for i, box in enumerate((self.rotation_box, self.gesture_box)):
            box.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            box.toggled.connect(self._changed)
            grid.addWidget(box, 3 + i, 0, 1, 4)
        grid.setColumnStretch(3, 1)

    def _changed(self) -> None:
        s = self.teleop.settings
        for axis in ("x", "y", "z"):
            s["travel_mm"][axis] = float(self.reach[axis].value())
            s["invert"][axis] = self.invert[axis].isChecked()
        s["rotation"] = self.rotation_box.isChecked()
        s["gripper_gestures"] = self.gesture_box.isChecked()
        self.teleop.mapper.reanchor()  # never let a settings change make the target jump
