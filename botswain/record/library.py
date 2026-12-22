"""The recorded datasets in data/: what each holds, plus rename, mark episodes, delete episodes. Qt-free.

The facts come from the dataset checker (check.py), so the Datasets page and `python -m botswain.record.check` always
agree. Success / failed marks live in meta/botswain_episodes.jsonl (written by RecordingSession.save). Moving a
dataset to the Recycle Bin is the GUI's job (Qt does it), so nothing here deletes a dataset for good.
"""

from __future__ import annotations

import json
import shutil
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from botswain.record.check import CheckError, EpisodeReport, check_dataset

NAME_CHARS = "-_"
RESULTS = "botswain_episodes.jsonl"


@dataclass
class DatasetInfo:
    root: Path
    fps: int = 0
    cameras: list[str] = field(default_factory=list)
    episodes: list[EpisodeReport] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)
    results: dict[int, bool] = field(default_factory=dict)  # episode -> success (missing = not marked)
    size_mb: float = 0.0
    recorded: str = ""  # when the dataset was started (meta/botswain.json)
    robot: str = ""
    tool: str = ""
    git_commit: str = ""
    error: str = ""  # why it could not be read (still open, broken files)

    @property
    def name(self) -> str:
        return self.root.name

    @property
    def seconds(self) -> float:
        return sum(e.seconds for e in self.episodes)

    @property
    def inputs(self) -> dict[str, int]:
        """Input -> frames it drove the arm, over all episodes."""
        out: dict[str, int] = {}
        for e in self.episodes:
            for k, v in e.sources.items():
                if k != "none":
                    out[k] = out.get(k, 0) + v
        return out

    @property
    def main_input(self) -> str:
        inputs = self.inputs
        return max(inputs, key=inputs.get) if inputs else "none"

    @property
    def tasks(self) -> list[str]:
        return sorted({e.task for e in self.episodes})

    @property
    def failed(self) -> int:
        return sum(1 for ok in self.results.values() if not ok)


def valid_name(name: str) -> bool:
    return bool(name) and not name.startswith("_") and all(c.isalnum() or c in NAME_CHARS for c in name)


def scan(data_dir: Path) -> list[DatasetInfo]:
    """Every dataset folder (one with meta/info.json), newest first. Folders starting with _ are scratch."""
    if not data_dir.is_dir():
        return []
    roots = [p for p in data_dir.iterdir() if p.is_dir() and not p.name.startswith("_")
             and (p / "meta" / "info.json").exists()]
    return [describe(p) for p in sorted(roots, key=lambda p: p.stat().st_mtime, reverse=True)]


def describe(root: Path) -> DatasetInfo:
    info = DatasetInfo(root, size_mb=sum(f.stat().st_size for f in root.rglob("*") if f.is_file()) / 1e6)
    meta = root / "meta" / "botswain.json"
    if meta.exists():
        try:
            m = json.loads(meta.read_text(encoding="utf-8"))
            info.recorded, info.git_commit = m.get("recorded", ""), m.get("git_commit", "")[:8]
            info.robot = (m.get("robot") or {}).get("name", "")
            info.tool = (m.get("tool") or {}).get("name", "")
        except (OSError, ValueError):
            pass
    info.results = results(root)
    try:
        report = check_dataset(root)
    except CheckError as e:
        info.error = str(e)
        return info
    except (OSError, ValueError, KeyError) as e:  # a broken file must not take the whole page down
        info.error = f"cannot read: {type(e).__name__}: {e}"
        return info
    info.fps, info.cameras, info.episodes, info.problems = report.fps, report.cameras, report.episodes, report.problems
    return info


def results(root: Path) -> dict[int, bool]:
    path = root / "meta" / RESULTS
    out: dict[int, bool] = {}
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            d = json.loads(line)
            out[int(d["episode_index"])] = bool(d["success"])
        except (ValueError, KeyError, TypeError):
            continue
    return out


def _write_results(root: Path, lines: list[dict]) -> None:
    path = root / "meta" / RESULTS
    path.write_text("".join(json.dumps(d) + "\n" for d in lines), encoding="utf-8")


def _result_lines(root: Path) -> list[dict]:
    path = root / "meta" / RESULTS
    if not path.exists():
        return []
    lines = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            lines.append(json.loads(line))
        except ValueError:
            continue
    return lines


def set_result(root: Path, episode: int, success: bool) -> None:
    lines = _result_lines(root)
    for d in lines:
        if d.get("episode_index") == episode:
            d["success"] = success
            break
    else:
        lines.append({"episode_index": episode, "success": success})
    _write_results(root, sorted(lines, key=lambda d: d.get("episode_index", 0)))


def rename(root: Path, new_name: str) -> Path:
    new_name = new_name.strip()
    if not valid_name(new_name):
        raise ValueError("use letters, digits, - and _ only (and not a leading _)")
    target = root.with_name(new_name)
    if target.exists():
        raise ValueError(f"{new_name} already exists")
    return root.rename(target)


def delete_episodes(root: Path, indices: list[int], trash: Callable[[Path], bool]) -> Path:
    """Rewrite the dataset without these episodes (LeRobot re-encodes the videos they share), then put the old
    copy in the Recycle Bin through `trash`. Slow: run it off the GUI thread. Returns the dataset's path."""
    from lerobot.datasets.dataset_tools import delete_episodes as lerobot_delete
    from lerobot.datasets.lerobot_dataset import LeRobotDataset

    work = root.with_name(f"_{root.name}_edit")
    if work.exists():
        shutil.rmtree(work)  # a scratch copy left by an edit that crashed: ours, safe to remove
    source = LeRobotDataset(repo_id=f"botswain/{root.name}", root=root)
    lerobot_delete(source, sorted(set(indices)), output_dir=work, repo_id=f"botswain/{root.name}")
    del source
    meta = root / "meta" / "botswain.json"
    if meta.exists():
        shutil.copy2(meta, work / "meta" / "botswain.json")
    gone = set(indices)
    kept = [d for d in _result_lines(root) if d.get("episode_index") not in gone]
    for d in kept:  # LeRobot renumbers the kept episodes 0, 1, 2...; the marks follow
        d["episode_index"] -= sum(1 for g in gone if g < d["episode_index"])
    _write_results(work, kept)
    old = root.with_name(f"_{root.name}_before_delete")
    root.rename(old)
    work.rename(root)
    if not trash(old):
        raise OSError(f"edited, but the old copy could not go to the Recycle Bin: it is still at {old}")
    return root
