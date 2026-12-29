"""Tests for local JSON persistence and task operations."""

from __future__ import annotations

import json
import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from planner.models import Task, ValidationError
from planner.store import SCHEMA_VERSION, Store, StoreError, default_data_dir


class StoreTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.data_dir = Path(self._tmp.name) / "planner-data"

    def make_store(self) -> Store:
        return Store(self.data_dir)


class DefaultDataDirTest(unittest.TestCase):
    def test_override_and_xdg(self) -> None:
        with mock.patch.dict(os.environ, {"PLANNER_DATA_DIR": "/tmp/custom"}, clear=False):
            self.assertEqual(default_data_dir(), Path("/tmp/custom"))
        env = {"XDG_DATA_HOME": "/tmp/xdg-data"}
        with mock.patch.dict(os.environ, env, clear=True):
            self.assertEqual(default_data_dir(), Path("/tmp/xdg-data/planner"))
        with mock.patch.dict(os.environ, {}, clear=True):
            with mock.patch.object(Path, "home", return_value=Path("/home/tester")):
                self.assertEqual(
                    default_data_dir(), Path("/home/tester/.local/share/planner")
                )


class EmptyAndPersistenceTest(StoreTestCase):
    def test_persian_task_roundtrip_utf8(self) -> None:
        store = self.make_store()
        created = store.add_task("ناهار درست کردن و استراحت", "2026-12-28", 780, 900, 2)
        reloaded = self.make_store()
        self.assertIsNone(reloaded.load_warning)
        self.assertEqual(len(reloaded.tasks), 1)
        self.assertEqual(reloaded.tasks[0].title, "ناهار درست کردن و استراحت")
        self.assertEqual(reloaded.tasks[0].id, created.id)
        self.assertEqual(reloaded.tasks[0].priority_label, "متوسط")
        raw_text = store.path.read_text(encoding="utf-8")
        self.assertIn("ناهار درست کردن و استراحت", raw_text)
        self.assertEqual(json.loads(raw_text)["app"], "Planner")

    def test_empty_store_does_not_create_files(self) -> None:
        store = self.make_store()
        self.assertEqual(store.tasks, [])
        self.assertIsNone(store.load_warning)
        self.assertFalse(self.data_dir.exists())

    def test_add_task_persists_sorted_payload(self) -> None:
        store = self.make_store()
        late = store.add_task("Late task", "2026-12-27", 600, 660, 2)
        early = store.add_task("Early task", "2026-12-27", 540, 570, 1)
        other = store.add_task("Tomorrow", "2026-12-28", 480, 540, 3)

        self.assertEqual([t.title for t in store.tasks], ["Early task", "Late task", "Tomorrow"])
        payload = json.loads(store.path.read_text(encoding="utf-8"))
        self.assertEqual(payload["app"], "Planner")
        self.assertEqual(payload["version"], SCHEMA_VERSION)
        self.assertEqual(payload["updated_at"], payload["tasks"][0]["created_at"])
        self.assertEqual([t["id"] for t in payload["tasks"]], [early.id, late.id, other.id])
        self.assertEqual(payload["tasks"][0]["title"], "Early task")

        # File permissions and directory permissions are private.
        self.assertEqual(stat.S_IMODE(store.path.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(self.data_dir.stat().st_mode), 0o700)
        # No temporary files are left behind.
        self.assertEqual([p.name for p in self.data_dir.iterdir()], ["tasks.json"])

    def test_reload_roundtrip(self) -> None:
        store = self.make_store()
        task = store.add_task("Persisted", "2026-12-27", 540, 600, 1)
        store.set_completed(task.id, True)

        reloaded = self.make_store()
        self.assertIsNone(reloaded.load_warning)
        self.assertEqual(len(reloaded.tasks), 1)
        self.assertEqual(reloaded.tasks[0].id, task.id)
        self.assertEqual(reloaded.tasks[0].title, "Persisted")
        self.assertTrue(reloaded.tasks[0].completed)
        self.assertIsNotNone(reloaded.tasks[0].completed_at)

    def test_tasks_for_date_sorted_and_validated(self) -> None:
        store = self.make_store()
        store.add_task("B", "2026-12-27", 600, 660)
        store.add_task("A", "2026-12-27", 540, 600)
        store.add_task("Other day", "2026-12-28", 540, 600)
        self.assertEqual([t.title for t in store.tasks_for_date("2026-12-27")], ["A", "B"])
        with self.assertRaises(ValidationError):
            store.tasks_for_date("not-a-date")


class MutationTest(StoreTestCase):
    def test_update_task_changes_fields(self) -> None:
        store = self.make_store()
        task = store.add_task("Old", "2026-12-27", 540, 600, 2)
        updated = store.update_task(
            task.id,
            title="New title",
            date="2026-12-28",
            start_minutes=600,
            end_minutes=660,
            priority=1,
        )
        self.assertEqual(updated.id, task.id)
        self.assertEqual(updated.title, "New title")
        self.assertEqual(updated.date, "2026-12-28")
        self.assertEqual(updated.start, "10:00")
        self.assertEqual(updated.end, "11:00")
        self.assertEqual(updated.priority, 1)
        self.assertEqual(store.tasks, [updated])
        self.assertEqual(self.make_store().tasks, [updated])

    def test_update_validation_leaves_store_untouched(self) -> None:
        store = self.make_store()
        task = store.add_task("Old", "2026-12-27", 540, 600, 2)
        for kwargs in (
            {"title": "  "},
            {"start_minutes": 700},  # after existing end
            {"end_minutes": 500},  # before existing start
            {"start_minutes": 1440},
            {"priority": 9},
            {"date": "2026-02-30"},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValidationError):
                store.update_task(task.id, **kwargs)
            self.assertEqual(store.tasks, [task])
        self.assertEqual(store.update_task(task.id, title="  Same  ").title, "Same")

    def test_update_missing_task(self) -> None:
        store = self.make_store()
        with self.assertRaises(StoreError):
            store.update_task("missing", title="x")

    def test_set_completed(self) -> None:
        store = self.make_store()
        task = store.add_task("Task", "2026-12-27", 540, 600)
        done = store.set_completed(task.id, True)
        self.assertTrue(done.completed)
        self.assertIsNotNone(done.completed_at)
        reopened = store.set_completed(task.id, False)
        self.assertFalse(reopened.completed)
        self.assertIsNone(reopened.completed_at)
        with self.assertRaises(StoreError):
            store.set_completed("missing", True)

    def test_set_status_persists_missed(self) -> None:
        store = self.make_store()
        task = store.add_task("Task", "2026-12-27", 540, 600)
        done = store.set_status(task.id, "done")
        self.assertTrue(done.is_done)
        self.assertTrue(done.completed)
        missed = store.set_status(task.id, "missed")
        self.assertTrue(missed.is_missed)
        self.assertFalse(missed.completed)
        self.assertIsNone(missed.completed_at)
        self.assertEqual(self.make_store().tasks[0].status, "missed")
        reopened = store.set_status(task.id, "pending")
        self.assertEqual(reopened.status, "pending")
        self.assertEqual(self.make_store().tasks[0].status, "pending")
        with self.assertRaises(StoreError):
            store.set_status("missing", "missed")
        with self.assertRaises(ValidationError):
            store.set_status(task.id, "bogus")

    def test_delete_and_restore(self) -> None:
        store = self.make_store()
        a = store.add_task("A", "2026-12-27", 540, 600)
        b = store.add_task("B", "2026-12-27", 600, 660)
        removed = store.delete_task(a.id)
        self.assertEqual(removed, a)
        self.assertEqual(store.tasks, [b])
        self.assertEqual(self.make_store().tasks, [b])

        store.restore_task(removed)
        self.assertEqual([t.title for t in store.tasks], ["A", "B"])
        # Restoring again is a no-op.
        store.restore_task(removed)
        self.assertEqual(len(store.tasks), 2)

        with self.assertRaises(StoreError):
            store.delete_task("missing")

    def test_failed_write_keeps_memory_state(self) -> None:
        store = self.make_store()
        task = store.add_task("A", "2026-12-27", 540, 600)
        original_mode = stat.S_IMODE(self.data_dir.stat().st_mode)
        try:
            os.chmod(self.data_dir, 0o500)
            if os.access(self.data_dir, os.W_OK):
                self.skipTest("Running with privileges that ignore directory permissions")
            with self.assertRaises(StoreError):
                store.add_task("B", "2026-12-27", 600, 660)
            self.assertEqual(store.tasks, [task])
            with self.assertRaises(StoreError):
                store.delete_task(task.id)
            self.assertEqual(store.tasks, [task])
        finally:
            os.chmod(self.data_dir, original_mode)


class CorruptFileTest(StoreTestCase):
    def write_raw(self, content: str) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        (self.data_dir / "tasks.json").write_text(content, encoding="utf-8")

    def test_invalid_json_is_backed_up(self) -> None:
        self.write_raw('{"tasks": [')
        store = self.make_store()
        self.assertEqual(store.tasks, [])
        self.assertIsNotNone(store.load_warning)
        assert store.load_warning is not None
        self.assertIn("نسخهٔ پشتیبان", store.load_warning)
        self.assertIn("پروندهٔ برنامهٔ ذخیره‌شده", store.load_warning)
        backups = list(self.data_dir.glob("tasks.corrupt-*.json"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(encoding="utf-8"), '{"tasks": [')
        self.assertFalse((self.data_dir / "tasks.json").exists())

        # A new task can still be saved after the corrupt file was set aside.
        store.add_task("Fresh", "2026-12-27", 540, 600)
        self.assertTrue((self.data_dir / "tasks.json").exists())
        self.assertEqual(len(list(self.data_dir.glob("tasks.corrupt-*.json"))), 1)

    def test_invalid_layout_is_backed_up(self) -> None:
        for content in ('{"tasks": "nope"}', "[]", "null", '{"tasks": [{"title": "x"}]}'):
            with self.subTest(content=content):
                for leftover in self.data_dir.glob("*"):
                    leftover.unlink()
                self.write_raw(content)
                store = self.make_store()
                self.assertEqual(store.tasks, [])
                self.assertIsNotNone(store.load_warning)
                self.assertEqual(len(list(self.data_dir.glob("tasks.corrupt-*.json"))), 1)

    def test_duplicate_ids_are_made_unique(self) -> None:
        raw = {
            "tasks": [
                {"id": "dup", "title": "One", "date": "2026-12-27", "start": "09:00", "end": "10:00"},
                {"id": "dup", "title": "Two", "date": "2026-12-27", "start": "10:00", "end": "11:00"},
                {"id": "dup-1", "title": "Three", "date": "2026-12-27", "start": "11:00", "end": "12:00"},
            ]
        }
        self.write_raw(json.dumps(raw))
        store = self.make_store()
        self.assertIsNone(store.load_warning)
        ids = [t.id for t in store.tasks]
        self.assertEqual(len(ids), 3)
        self.assertEqual(len(set(ids)), 3)
        self.assertEqual([t.title for t in store.tasks], ["One", "Two", "Three"])

    def test_unreadable_file_is_backed_up(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        path = self.data_dir / "tasks.json"
        path.write_bytes(b"\xff\xfe\x00invalid")
        store = self.make_store()
        self.assertEqual(store.tasks, [])
        self.assertIsNotNone(store.load_warning)
        self.assertEqual(len(list(self.data_dir.glob("tasks.corrupt-*.json"))), 1)


if __name__ == "__main__":
    unittest.main()
