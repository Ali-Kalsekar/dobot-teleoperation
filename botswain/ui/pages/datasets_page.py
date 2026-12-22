"""Datasets page: every recorded dataset in data/, its episodes, and replay of one episode on the arm.

Datasets: name, episodes, length, the input that drove them most, cameras, size, state. Rename, Recycle Bin, open
the folder. Episodes: task, length, driven by, success / failed, checker problems. Mark success or failed, delete
episodes (LeRobot rewrites the dataset; the old copy goes to the Recycle Bin). The dataset being recorded right now
can't be renamed or edited. Replay: hold the button and the arm plays the episode's actions through the gate.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QFile, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QMessageBox,
    QPushButton,
    QSlider,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from botswain.control.worker import RobotWorker
from botswain.record import library
from botswain.record.library import DatasetInfo
from botswain.record.replay import Replayer, load_episode
from botswain.ui.pages.record_bar import DATA_DIR
from botswain.ui.theme import mono_font, set_role
from botswain.ui.widgets.panel import Panel

TICK_MS = 50
DATASET_COLUMNS = ("Name", "Episodes", "Length", "Driven by", "Cameras", "Size", "State")
EPISODE_COLUMNS = ("#", "Task", "Length", "Driven by", "Result", "Checker")


def trash(path: Path) -> bool:
    """Recycle Bin, so a delete can be undone from Windows."""
    result = QFile.moveToTrash(str(path))
    return bool(result[0] if isinstance(result, tuple) else result)


def _minutes(seconds: float) -> str:
    return f"{int(seconds // 60)}:{int(seconds % 60):02d}"


def _table(columns: tuple[str, ...]) -> QTableWidget:
    t = QTableWidget(0, len(columns))
    t.setObjectName("dataTable")
    t.setHorizontalHeaderLabels(columns)
    t.setFont(mono_font(12))
    t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    t.verticalHeader().setVisible(False)
    header = t.horizontalHeader()
    header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
    header.setStretchLastSection(True)
    return t


def _cell(text: str, right: bool = False) -> QTableWidgetItem:
    item = QTableWidgetItem(text)
    item.setToolTip(text)
    if right:
        item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    return item


class DatasetsPage(QWidget):
    _scanned = Signal(list)  # list[DatasetInfo], from the scan thread
    _edited = Signal(str, str)  # level, message from a background episode delete

    def __init__(self, worker: RobotWorker, log: Callable[[str, str], None],
                 open_root: Callable[[], Path | None] = lambda: None, data_dir: Path = DATA_DIR,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.worker = worker
        self._log = log
        self._open_root = open_root  # the dataset the Episodes tab is recording into, if any
        self.data_dir = data_dir
        self.datasets: list[DatasetInfo] = []
        self.replayer: Replayer | None = None
        self._busy = False
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)

        top = Panel("Datasets", str(data_dir))
        self.datasets_table = _table(DATASET_COLUMNS)
        self.datasets_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.datasets_table.itemSelectionChanged.connect(self._dataset_selected)
        self.datasets_table.setMinimumHeight(120)
        self.datasets_table.setMaximumHeight(170)  # leaves the Replay button on screen next to the docks
        top.body_layout.addWidget(self.datasets_table, 1)
        self.details = set_role(QLabel(""), "lab")
        self.details.setWordWrap(True)
        self.details.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        top.body_layout.addWidget(self.details)
        row = QHBoxLayout()
        self.refresh_btn = self._button("Refresh", "btn", self.refresh)
        self.rename_btn = self._button("Rename", "btn", self.rename_selected)
        self.trash_btn = self._button("Move to Recycle Bin", "btn", self.trash_selected)
        self.folder_btn = self._button("Open folder", "btn", self.open_folder)
        for b in (self.refresh_btn, self.rename_btn, self.trash_btn, self.folder_btn):
            row.addWidget(b)
        row.addStretch(1)
        top.body_layout.addLayout(row)
        lay.addWidget(top)

        bottom = QHBoxLayout()
        eps = Panel("Episodes", "select one to replay it")
        self.episodes_table = _table(EPISODE_COLUMNS)
        self.episodes_table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.episodes_table.itemSelectionChanged.connect(self._episode_selected)
        eps.body_layout.addWidget(self.episodes_table, 1)
        row = QHBoxLayout()
        self.success_btn = self._button("Mark success", "btn", lambda: self.mark(True))
        self.fail_btn = self._button("Mark failed", "btn", lambda: self.mark(False))
        self.delete_btn = self._button("Delete episodes", "btn", self.delete_selected_episodes)
        for b in (self.success_btn, self.fail_btn, self.delete_btn):
            row.addWidget(b)
        row.addStretch(1)
        eps.body_layout.addLayout(row)
        bottom.addWidget(eps, 3)

        rep = Panel("Replay", "through the safety gate")
        self.replay_title = set_role(QLabel("No episode selected"), "axis")
        self.replay_title.setWordWrap(True)
        self.seek = QSlider(Qt.Orientation.Horizontal)
        self.seek.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.seek.valueChanged.connect(self._seeked)
        self.progress = set_role(QLabel(""), "lab")
        self.progress.setFont(mono_font(11))
        row = QHBoxLayout()
        self.rewind_btn = self._button("Back to start", "btn", lambda: self.seek.setValue(0))
        self.move_btn = self._button("Move to frame", "btn", self.move_to_frame)
        row.addWidget(self.rewind_btn)
        row.addWidget(self.move_btn)
        row.addStretch(1)
        self.hold_btn = set_role(QPushButton("Hold to replay"), "primary")
        self.hold_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.hold_btn.setMinimumHeight(44)
        self.replay_note = set_role(QLabel(
            "Move to frame first: a joint move to where the arm was at that frame. Then hold the button: the arm "
            "follows the recorded actions at recorded speed, through the safety gate. Let go to pause, Space or Esc "
            "to STOP."), "lab")
        self.replay_note.setWordWrap(True)
        self.replay_status = set_role(QLabel(""), "lab")
        self.replay_status.setWordWrap(True)
        rep.body_layout.addWidget(self.replay_title)
        rep.body_layout.addWidget(self.hold_btn)  # high up: it must stay on screen with the docks open
        rep.body_layout.addWidget(self.replay_status)
        for w in (self.seek, self.progress):
            rep.body_layout.addWidget(w)
        rep.body_layout.addLayout(row)
        rep.body_layout.addWidget(self.replay_note)
        rep.body_layout.addStretch(1)
        rep.setMinimumWidth(320)
        bottom.addWidget(rep, 2)
        lay.addLayout(bottom, 1)

        self._timer = QTimer(self)
        self._timer.setInterval(TICK_MS)
        self._timer.timeout.connect(self._tick)
        self._timer.start()
        self._scanned.connect(self._fill)
        self._edited.connect(self._edit_done)
        self._update_buttons()

    @staticmethod
    def _button(text: str, role: str, slot) -> QPushButton:
        b = set_role(QPushButton(text), role)
        b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        b.clicked.connect(lambda: slot())
        return b

    # ---- dialogs (tests replace these) ----

    def confirm(self, title: str, text: str) -> bool:
        answer = QMessageBox.question(self, title, text)
        return answer == QMessageBox.StandardButton.Yes

    def ask_name(self, current: str) -> str | None:
        text, ok = QInputDialog.getText(self, "Rename dataset", "New name (letters, digits, - and _):", text=current)
        return text if ok else None

    # ---- datasets ----

    def refresh(self, wait: bool = False) -> None:
        """Reads every dataset on a thread (the checker reads all parquet files), then fills the tables."""
        if self._busy:
            return
        self._busy = True
        self.refresh_btn.setEnabled(False)
        self.details.setText("reading datasets…")
        job = threading.Thread(target=lambda: self._scanned.emit(library.scan(self.data_dir)), name="datasets-scan",
                               daemon=True)
        job.start()
        if wait:  # tests
            job.join()

    def _fill(self, datasets: list[DatasetInfo]) -> None:
        self._busy = False
        self.refresh_btn.setEnabled(True)
        keep = self.selected_dataset().root if self.selected_dataset() else None
        self.datasets = datasets
        t = self.datasets_table
        t.blockSignals(True)
        t.setRowCount(len(datasets))
        for r, d in enumerate(datasets):
            if self._is_open(d):
                state = "open, recording"
            elif d.error or not d.episodes:  # unreadable, or nothing in it: say why in short
                state = (d.error or (d.problems[0] if d.problems else "empty")).split(":")[0]
            else:
                state = f"{len(d.problems)} problem(s)" if d.problems else "ok"
            cells = [_cell(d.name), _cell(str(len(d.episodes)), True), _cell(_minutes(d.seconds), True),
                     _cell(d.main_input), _cell(", ".join(d.cameras) or "none"), _cell(f"{d.size_mb:.1f} MB", True),
                     _cell(state)]
            for c, item in enumerate(cells):
                t.setItem(r, c, item)
        t.blockSignals(False)
        rows = [r for r, d in enumerate(datasets) if d.root == keep]
        if rows:
            t.selectRow(rows[0])
        self._dataset_selected()
        if not datasets:
            self.details.setText(f"No datasets yet. Record one in the Episodes tab; it lands in {self.data_dir}.")

    def selected_dataset(self) -> DatasetInfo | None:
        rows = {i.row() for i in self.datasets_table.selectedIndexes()}
        return self.datasets[min(rows)] if rows and min(rows) < len(self.datasets) else None

    def select_dataset(self, name: str) -> None:
        for r, d in enumerate(self.datasets):
            if d.name == name:
                self.datasets_table.selectRow(r)

    def _is_open(self, d: DatasetInfo) -> bool:
        root = self._open_root()
        return root is not None and Path(root).resolve() == d.root.resolve()

    def _dataset_selected(self) -> None:
        d = self.selected_dataset()
        self._close_replay()
        t = self.episodes_table
        t.blockSignals(True)
        t.setRowCount(0 if d is None else len(d.episodes))
        if d is not None:
            for r, e in enumerate(d.episodes):
                by = ", ".join(f"{k} {100 * v / max(e.frames, 1):.0f}%" for k, v in
                               sorted(e.sources.items(), key=lambda kv: -kv[1]))
                result = {True: "success", False: "failed"}.get(d.results.get(e.index), "not marked")
                issues = [p.split(": ", 1)[1] for p in d.problems if p.startswith(f"episode {e.index} (")]
                cells = [_cell(str(e.index), True), _cell(e.task), _cell(f"{e.seconds:.1f} s", True), _cell(by),
                         _cell(result), _cell("; ".join(issues) or "ok")]
                for c, item in enumerate(cells):
                    t.setItem(r, c, item)
        t.blockSignals(False)
        if d is not None:
            self.details.setText(self._details(d))
        self._episode_selected()  # no episode selected in the new table: clears the replay panel

    @staticmethod
    def _details(d: DatasetInfo) -> str:
        if d.error or not d.episodes:
            return d.error or "; ".join(d.problems) or "no episodes"
        inputs = d.inputs
        total = sum(inputs.values()) or 1
        driven = ", ".join(f"{k} {100 * v / total:.0f}%" for k, v in sorted(inputs.items(), key=lambda kv: -kv[1]))
        parts = [f"{len(d.episodes)} episode(s), {_minutes(d.seconds)} at {d.fps} fps",
                 f"driven by {driven or 'nothing'}", f"cameras: {', '.join(d.cameras) or 'none'}",
                 f"{d.failed} marked failed" if d.results else "no success / failed marks",
                 f"tasks: {' | '.join(d.tasks) or '-'}"]
        if d.robot:
            parts.append(f"robot {d.robot}" + (f" + {d.tool}" if d.tool else ""))
        if d.recorded:
            parts.append(f"started {d.recorded}")
        if d.git_commit:
            parts.append(f"code {d.git_commit}")
        return " · ".join(parts)

    def rename_selected(self) -> None:
        d = self.selected_dataset()
        if d is None or self._refuse_open(d):
            return
        name = self.ask_name(d.name)
        if not name or name == d.name:
            return
        try:
            new = library.rename(d.root, name)
        except (ValueError, OSError) as e:
            self._log("error", f"Rename: {e}")
            return
        self._log("info", f"dataset renamed: {d.name} -> {new.name}")
        d.root = new
        self.refresh()

    def trash_selected(self) -> None:
        d = self.selected_dataset()
        if d is None or self._refuse_open(d):
            return
        if not self.confirm("Move dataset to the Recycle Bin",
                            f"Move {d.name} ({len(d.episodes)} episodes, {d.size_mb:.1f} MB) to the Recycle Bin?\n\n"
                            "It can be restored from there."):
            return
        self._close_replay()
        if trash(d.root):
            self._log("warn", f"dataset {d.name} moved to the Recycle Bin")
        else:
            self._log("error", f"could not move {d.root} to the Recycle Bin (open in another program?)")
        self.refresh()

    def open_folder(self) -> None:
        d = self.selected_dataset()
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(d.root if d else self.data_dir)))

    def _refuse_open(self, d: DatasetInfo) -> bool:
        if self._is_open(d):
            self._log("warn", f"{d.name} is being recorded: press Close dataset in the Episodes tab first")
            return True
        return False

    # ---- episodes ----

    def selected_episodes(self) -> list[int]:
        d = self.selected_dataset()
        rows = sorted({i.row() for i in self.episodes_table.selectedIndexes()})
        return [d.episodes[r].index for r in rows if d is not None and r < len(d.episodes)]

    def mark(self, success: bool) -> None:
        d, eps = self.selected_dataset(), self.selected_episodes()
        if d is None or not eps or self._refuse_open(d):
            return
        for ep in eps:
            library.set_result(d.root, ep, success)
            d.results[ep] = success
        keep = eps
        self._dataset_selected()
        for r, e in enumerate(d.episodes):
            if e.index in keep:
                self.episodes_table.selectRow(r)
        self._log("info", f"{d.name}: episode(s) {', '.join(map(str, eps))} marked {'success' if success else 'failed'}")

    def delete_selected_episodes(self, wait: bool = False) -> None:
        d, eps = self.selected_dataset(), self.selected_episodes()
        if d is None or not eps or self._busy or self._refuse_open(d):
            return
        if len(eps) >= len(d.episodes):
            self._log("warn", "can't delete every episode: move the whole dataset to the Recycle Bin instead")
            return
        if not self.confirm("Delete episodes", f"Delete episode(s) {', '.join(map(str, eps))} from {d.name}?\n\n"
                            "The dataset is rewritten without them (videos are re-encoded, this can take a while) and "
                            "the old copy goes to the Recycle Bin. Later episodes are renumbered."):
            return
        self._close_replay()
        self._busy = True
        self._update_buttons()
        self.details.setText(f"rewriting {d.name} without episode(s) {', '.join(map(str, eps))}…")

        def run() -> None:
            try:
                library.delete_episodes(d.root, eps, trash)
                self._edited.emit("info", f"{d.name}: deleted episode(s) {', '.join(map(str, eps))}; "
                                          "the old copy is in the Recycle Bin")
            except Exception as e:  # noqa: BLE001 -- shown to the operator, the original stays untouched
                self._edited.emit("error", f"Delete episodes: {type(e).__name__}: {e}")

        job = threading.Thread(target=run, name="datasets-edit", daemon=True)
        job.start()
        if wait:  # tests
            job.join()

    def _edit_done(self, level: str, message: str) -> None:
        self._busy = False
        self._log(level, message)
        self.refresh()

    # ---- replay ----

    def _episode_selected(self) -> None:
        self._close_replay()
        d, eps = self.selected_dataset(), self.selected_episodes()
        if d is not None and len(eps) == 1 and not d.error:
            try:
                self.replayer = Replayer(self.worker, load_episode(d.root, eps[0]))
            except (OSError, ValueError, KeyError) as e:
                self._log("error", f"Replay: cannot load episode {eps[0]}: {e}")
        r = self.replayer
        if r is not None:
            n = len(r.episode)
            self.replay_title.setText(f"{d.name} · episode {r.episode.index} · {n} frames · {n / r.episode.fps:.1f} s")
            self.seek.blockSignals(True)
            self.seek.setRange(0, n - 1)
            self.seek.setValue(0)
            self.seek.blockSignals(False)
        else:
            self.replay_title.setText("Select one episode to replay it")
        self._update_buttons()

    def _seeked(self, value: int) -> None:
        if self.replayer is not None:
            self.replayer.seek(value)

    def move_to_frame(self) -> None:
        if self.replayer is not None:
            self.replayer.move_to_frame()
            self._log("info", f"replay: joint move to frame {self.replayer.index}")

    def stop_replay(self) -> None:
        """STOP pressed anywhere: the replay lets go at once (the worker latches the stream too)."""
        if self.replayer is not None:
            self.replayer.release()

    def _close_replay(self) -> None:
        if self.replayer is not None:
            self.replayer.close()
            self.replayer = None

    def _tick(self) -> None:
        r = self.replayer
        if r is None:
            self.progress.setText("")
            self.replay_status.setText("")
            return
        if self.hold_btn.isDown():  # not pressed/released signals: isDown also goes false when the mouse slides off
            r.hold_tick()
        else:
            r.release()
        n, fps = len(r.episode), r.episode.fps
        self.progress.setText(f"frame {min(r.index, n - 1)} / {n - 1}  ·  {r.index / fps:5.1f} s  ·  "
                              f"arm {r.gap_mm():.0f} mm from it")
        if r.running and self.seek.value() != r.index:
            self.seek.blockSignals(True)
            self.seek.setValue(min(r.index, n - 1))
            self.seek.blockSignals(False)
        self.seek.setEnabled(not r.running)
        self.replay_status.setText(r.error or ("playing" if r.running else "episode done: Back to start to play again"
                                               if r.done else "paused"))

    def _update_buttons(self) -> None:
        d, eps = self.selected_dataset(), self.selected_episodes()
        editable = d is not None and not d.error and not self._busy
        self.rename_btn.setEnabled(editable)
        self.trash_btn.setEnabled(d is not None and not self._busy)
        for b in (self.success_btn, self.fail_btn):
            b.setEnabled(editable and bool(eps))
        self.delete_btn.setEnabled(editable and bool(eps) and _lerobot())
        self.delete_btn.setToolTip("" if _lerobot() else "needs LeRobot: pip install -e .[record]")
        has = self.replayer is not None
        for w in (self.seek, self.rewind_btn, self.move_btn, self.hold_btn):
            w.setEnabled(has)

    def shutdown(self) -> None:
        self._timer.stop()
        self._close_replay()


def _lerobot() -> bool:
    from botswain.record.session import lerobot_available

    return lerobot_available()

