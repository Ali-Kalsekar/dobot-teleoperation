"""Benchmark dialog (Tools > Benchmark): pick the test motion, hold to run it, read the numbers, saved to logs/."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from botswain.control.benchmark import ROWS, SOURCE, Motion, make_episode, save_report
from botswain.control.worker import RobotWorker
from botswain.core.clock import now_ns
from botswain.core.types import Mode
from botswain.record.replay import Replayer
from botswain.ui.theme import mono_font, set_role

FPS = 30
SETTLE_MS = 2000  # after the motion: wait this long so the measured path covers the arm catching up


class BenchmarkDialog(QDialog):
    def __init__(self, worker: RobotWorker, robot: str, folder: Path, log: Callable[[str, str], None],
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.worker = worker
        self.robot = robot
        self.folder = folder
        self._log = log
        self.replayer: Replayer | None = None
        self._t0 = 0
        self._done_ms = 0
        self.result: dict | None = None
        self.setWindowTitle(f"Benchmark · {robot}")
        self.resize(640, 560)
        lay = QVBoxLayout(self)
        intro = set_role(QLabel(
            "Streams a fixed test motion from where the arm is now, through the safety gate like teleop, and "
            "measures the whole teleop path. Same motion on every robot, so the numbers compare. Clear the space "
            "around the arm first. Hold the button for the whole run; let go to stop, Space / Esc to STOP."), "lab")
        intro.setWordWrap(True)
        lay.addWidget(intro)
        row = QHBoxLayout()
        self.axis = QComboBox()
        self.axis.addItems(["X", "Y", "Z"])
        self.amplitude = self._spin(QDoubleSpinBox(), 5, 100, 30, " mm")
        self.period = self._spin(QDoubleSpinBox(), 1, 10, 4, " s")
        self.cycles = self._spin(QSpinBox(), 1, 10, 3, " x")
        for label, w in (("Axis", self.axis), ("Out", self.amplitude), ("Period", self.period), ("Cycles", self.cycles)):
            row.addWidget(set_role(QLabel(label), "lab"))
            row.addWidget(w)
        row.addStretch(1)
        lay.addLayout(row)
        self.motion_text = set_role(QLabel(""), "lab")
        lay.addWidget(self.motion_text)
        self.hold_btn = set_role(QPushButton("Hold to run"), "primary")
        self.hold_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.hold_btn.setMinimumHeight(44)
        self.hold_btn.pressed.connect(self._prepare)
        lay.addWidget(self.hold_btn)
        self.status = set_role(QLabel("ready"), "lab")
        self.status.setWordWrap(True)
        lay.addWidget(self.status)
        self.table = QTableWidget(len(ROWS), 2)
        self.table.setHorizontalHeaderLabels(["Measure", "Value"])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setFont(mono_font(12))
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        for r, (_, label, _unit) in enumerate(ROWS):
            self.table.setItem(r, 0, QTableWidgetItem(label))
            self.table.setItem(r, 1, QTableWidgetItem("–"))
        lay.addWidget(self.table, 1)
        for w in (self.axis, self.amplitude, self.period, self.cycles):
            (w.currentTextChanged if isinstance(w, QComboBox) else w.valueChanged).connect(self._describe)
        self._describe()
        self._timer = QTimer(self)
        self._timer.setInterval(50)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    @staticmethod
    def _spin(w, lo, hi, value, suffix):
        w.setRange(lo, hi)
        w.setValue(value)
        w.setSuffix(suffix)
        w.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        return w

    def motion(self) -> Motion:
        return Motion(self.axis.currentText(), self.amplitude.value(), self.period.value(), self.cycles.value())

    def _describe(self) -> None:
        self.motion_text.setText(self.motion().describe())

    def _prepare(self) -> None:
        """Button down: build the motion from where the arm is right now (the first frame is the arm itself)."""
        if self.replayer is not None and not self.replayer.done:
            return  # resuming a paused run
        state = self.worker.latest_state()
        if not state.link_ok or state.mode not in (Mode.IDLE, Mode.STREAMING):
            self.status.setText(f"the arm must be connected, enabled and idle (now: {state.mode.value})")
            return
        self.close_run()
        self.result = None
        self._done_ms = 0
        self._t0 = now_ns()
        self.replayer = Replayer(self.worker, make_episode(state.tcp, state.joints, self.motion(), FPS), SOURCE)

    def _tick(self) -> None:
        r = self.replayer
        if r is None:
            return
        if self.hold_btn.isDown():
            r.hold_tick()
        else:
            r.release()
        n = len(r.episode)
        if not r.done:
            self.status.setText(r.error or f"{'running' if r.running else 'paused'}: frame {r.index} / {n}")
            return
        if self._done_ms == 0:
            self._done_ms = now_ns() // 1_000_000
            self.status.setText("done, measuring the arm catching up…")
        elif self.result is None and now_ns() // 1_000_000 - self._done_ms >= SETTLE_MS:
            self._finish()

    def _finish(self) -> None:
        self.result = self.worker.latency.summary(since_ns=self._t0)
        for r, (key, _label, unit) in enumerate(ROWS):
            v = self.result.get(key)
            self.table.item(r, 1).setText("–" if v is None else f"{v:.1f} {unit}")
        if self.result.get("targets", 0) < 2:
            self.status.setText("no targets went out: was the arm enabled? see the log")
            return
        path = save_report(self.folder, self.robot, self.motion(), self.result)
        note = "" if "lag_ms" in self.result else " (tracking lag not found: too little motion?)"
        self.status.setText(f"saved {path}{note}")
        self._log("info", f"benchmark: {self.result.get('rate_hz', 0):.0f} Hz, lag {self.result.get('lag_ms', 0):.0f} ms,"
                          f" error {self.result.get('track_rms_mm', 0):.1f} mm RMS -> {path.name}")

    def stop(self) -> None:
        if self.replayer is not None:
            self.replayer.release()

    def close_run(self) -> None:
        if self.replayer is not None:
            self.replayer.close()
            self.replayer = None

    def closeEvent(self, event) -> None:
        self._timer.stop()
        self.close_run()
        super().closeEvent(event)
