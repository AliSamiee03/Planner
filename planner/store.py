"""Local JSON persistence for Planner.

Data lives in a single human-readable file under the user's data directory.
Writes are atomic so a crash or power loss cannot leave a half-written file.
No network access is ever used.
"""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from typing import Optional

from .models import Task, ValidationError, format_minutes, normalize_date, utc_now_iso

SCHEMA_VERSION = 2
DATA_FILE_NAME = "tasks.json"


class StoreError(RuntimeError):
    """Raised when tasks cannot be read or written."""


def default_data_dir() -> Path:
    """Resolve the data directory from ``PLANNER_DATA_DIR`` or XDG paths."""
    override = os.environ.get("PLANNER_DATA_DIR")
    if override:
        return Path(override).expanduser()
    xdg = os.environ.get("XDG_DATA_HOME")
    base = Path(xdg).expanduser() if xdg else Path.home() / ".local" / "share"
    return base / "planner"


class Store:
    """Task repository backed by an atomically-written JSON file."""

    def __init__(self, data_dir: Optional[os.PathLike[str] | str] = None) -> None:
        self.data_dir = Path(data_dir).expanduser() if data_dir else default_data_dir()
        self.path = self.data_dir / DATA_FILE_NAME
        self.tasks: list[Task] = []
        self.load_warning: Optional[str] = None
        self.load()

    # ------------------------------------------------------------------ load
    def load(self) -> None:
        self.tasks = []
        self.load_warning = None
        if not self.path.exists():
            return
        try:
            raw_text = self.path.read_text(encoding="utf-8")
            raw = json.loads(raw_text)
            if not isinstance(raw, dict) or not isinstance(raw.get("tasks"), list):
                raise ValueError("ساختار پروندهٔ برنامه قابل شناسایی نیست.")
            tasks = [Task.from_dict(item) for item in raw["tasks"]]
            # Guard against duplicate IDs in a hand-edited file.
            seen: set[str] = set()
            unique: list[Task] = []
            for task in tasks:
                if task.id in seen:
                    task = replace(task, id=f"{task.id}-{len(unique)}")
                seen.add(task.id)
                unique.append(task)
            self.tasks = unique
        except (OSError, UnicodeDecodeError, ValueError, ValidationError) as exc:
            backup = self._backup_corrupt_file()
            where = f" نسخهٔ پشتیبان در {backup} ذخیره شد." if backup else ""
            self.load_warning = (
                "پروندهٔ برنامهٔ ذخیره‌شده خوانده نشد؛ برای همین برنامه‌ریز با فهرست خالی شروع شد."
                f"{where} ({exc})"
            )

    def _backup_corrupt_file(self) -> Optional[Path]:
        if not self.path.exists():
            return None
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        candidate = self.data_dir / f"tasks.corrupt-{stamp}.json"
        counter = 1
        while candidate.exists():
            candidate = self.data_dir / f"tasks.corrupt-{stamp}-{counter}.json"
            counter += 1
        try:
            self.path.replace(candidate)
            return candidate
        except OSError:
            return None

    # ------------------------------------------------------------------ save
    def _write(self, tasks: list[Task]) -> None:
        payload = {
            "app": "Planner",
            "version": SCHEMA_VERSION,
            "updated_at": utc_now_iso(),
            "tasks": [task.to_dict() for task in tasks],
        }
        tmp_path: Optional[Path] = None
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
            fd, tmp_name = tempfile.mkstemp(
                prefix=".tasks-", suffix=".tmp", dir=str(self.data_dir)
            )
            tmp_path = Path(tmp_name)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, indent=2, ensure_ascii=False)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.chmod(tmp_path, 0o600)
            os.replace(tmp_path, self.path)
            tmp_path = None
        except OSError as exc:
            raise StoreError(f"ذخیرهٔ برنامه در {self.path} ممکن نشد: {exc}") from exc
        finally:
            if tmp_path is not None:
                try:
                    tmp_path.unlink()
                except OSError:
                    pass

    def _commit(self, new_tasks: list[Task]) -> None:
        # Write first; only update memory if the file was safely replaced.
        sorted_tasks = sorted(
            new_tasks, key=lambda t: (t.date, t.start_minutes, t.end_minutes, t.created_at)
        )
        self._write(sorted_tasks)
        self.tasks = sorted_tasks

    # ------------------------------------------------------------ operations
    def get(self, task_id: str) -> Optional[Task]:
        for task in self.tasks:
            if task.id == task_id:
                return task
        return None

    def tasks_for_date(self, day: str) -> list[Task]:
        wanted = normalize_date(day)
        return sorted(
            (task for task in self.tasks if task.date == wanted),
            key=lambda t: (t.start_minutes, t.end_minutes, t.created_at, t.id),
        )

    def add_task(
        self,
        title: str,
        date: str,
        start_minutes: int,
        end_minutes: int,
        priority: int = 2,
    ) -> Task:
        task = Task.create(title, date, start_minutes, end_minutes, priority)
        self._commit(self.tasks + [task])
        return task

    def update_task(
        self,
        task_id: str,
        *,
        title: Optional[str] = None,
        date: Optional[str] = None,
        start_minutes: Optional[int] = None,
        end_minutes: Optional[int] = None,
        priority: Optional[int] = None,
    ) -> Task:
        existing = self.get(task_id)
        if existing is None:
            raise StoreError("این کار دیگر وجود ندارد.")
        data = existing.to_dict()
        if title is not None:
            data["title"] = title
        if date is not None:
            data["date"] = date
        if start_minutes is not None:
            data["start"] = format_minutes(start_minutes)
        if end_minutes is not None:
            data["end"] = format_minutes(end_minutes)
        if priority is not None:
            data["priority"] = priority
        updated = Task.from_dict(data)
        self._commit([updated if task.id == task_id else task for task in self.tasks])
        return updated

    def set_completed(self, task_id: str, completed: bool) -> Task:
        existing = self.get(task_id)
        if existing is None:
            raise StoreError("این کار دیگر وجود ندارد.")
        updated = existing.with_completed(bool(completed))
        self._commit([updated if task.id == task_id else task for task in self.tasks])
        return updated

    def set_status(self, task_id: str, status: str) -> Task:
        existing = self.get(task_id)
        if existing is None:
            raise StoreError("این کار دیگر وجود ندارد.")
        updated = existing.with_status(status)
        self._commit([updated if task.id == task_id else task for task in self.tasks])
        return updated

    def delete_task(self, task_id: str) -> Task:
        existing = self.get(task_id)
        if existing is None:
            raise StoreError("این کار دیگر وجود ندارد.")
        self._commit([task for task in self.tasks if task.id != task_id])
        return existing

    def restore_task(self, task: Task) -> None:
        """Re-insert a deleted task (used by Undo). No-op if it already exists."""
        if self.get(task.id) is None:
            self._commit(self.tasks + [task])
