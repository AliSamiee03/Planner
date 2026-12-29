"""Tests for task validation and the immutable Task model."""

from __future__ import annotations

import unittest
from dataclasses import FrozenInstanceError
from datetime import date

from planner.models import (
    MAX_TITLE_LENGTH,
    PRIORITY_LABELS,
    STATUS_DONE,
    STATUS_MISSED,
    STATUS_PENDING,
    Task,
    ValidationError,
    format_minutes,
    normalize_date,
    normalize_time,
    parse_time,
)


class TimeAndDateHelpersTest(unittest.TestCase):
    def test_normalize_time_zero_pads(self) -> None:
        self.assertEqual(normalize_time("9:05"), "09:05")
        self.assertEqual(normalize_time(" 00:00 "), "00:00")
        self.assertEqual(normalize_time("23:59"), "23:59")

    def test_normalize_time_rejects_bad_values(self) -> None:
        for value in ("24:00", "12:60", "1:2", "noon", "", "123:00", "-1:00"):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                normalize_time(value)
        with self.assertRaises(ValidationError):
            normalize_time(900)  # type: ignore[arg-type]

    def test_parse_time(self) -> None:
        self.assertEqual(parse_time("00:00"), 0)
        self.assertEqual(parse_time("9:30"), 570)
        self.assertEqual(parse_time("23:59"), 1439)

    def test_normalize_time_accepts_persian_and_arabic_digits(self) -> None:
        self.assertEqual(normalize_time("۰۹:۳۰"), "09:30")
        self.assertEqual(normalize_time(" ۸:۰۵ "), "08:05")
        self.assertEqual(normalize_time("۲۳:۵۹"), "23:59")
        self.assertEqual(normalize_time("٠٩:٣٠"), "09:30")
        self.assertEqual(parse_time("۱۴:۴۵"), 885)
        for value in ("۲۴:۰۰", "۱۲:۶۰", "۱:۲", "۲۵:۰۰"):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                normalize_time(value)


    def test_format_minutes(self) -> None:
        self.assertEqual(format_minutes(0), "00:00")
        self.assertEqual(format_minutes(570), "09:30")
        self.assertEqual(format_minutes(1439), "23:59")
        self.assertEqual(format_minutes(1440), "24:00")
        for value in (-1, 1441, True, "60"):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                format_minutes(value)  # type: ignore[arg-type]

    def test_normalize_date(self) -> None:
        self.assertEqual(normalize_date("2026-12-27"), "2026-12-27")
        self.assertEqual(normalize_date(" 2026-01-05 "), "2026-01-05")
        for value in ("2026-02-30", "27-12-2026", "20261227", "", None):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                normalize_date(value)  # type: ignore[arg-type]


class TaskModelTest(unittest.TestCase):
    def make_task(self, **overrides: object) -> Task:
        data: dict[str, object] = {
            "title": "Write the quarterly plan",
            "date": "2026-12-27",
            "start_minutes": 9 * 60 + 30,
            "end_minutes": 11 * 60,
            "priority": 1,
        }
        data.update(overrides)
        return Task.create(**data)  # type: ignore[arg-type]

    def test_create_populates_fields_and_properties(self) -> None:
        task = self.make_task(title="  Write   the\nplan  ", date="2026-12-27")
        self.assertEqual(task.title, "Write the plan")
        self.assertEqual(task.date, "2026-12-27")
        self.assertEqual(task.start, "09:30")
        self.assertEqual(task.end, "11:00")
        self.assertEqual(task.duration_minutes, 90)
        self.assertEqual(task.time_range, "09:30 – 11:00")
        self.assertEqual(task.priority, 1)
        self.assertEqual(task.priority_label, "زیاد")
        self.assertFalse(task.completed)
        self.assertIsNone(task.completed_at)
        self.assertTrue(task.id)
        self.assertTrue(task.created_at)
        self.assertEqual(task.start_minutes, 570)
        self.assertEqual(task.end_minutes, 660)

    def test_task_is_frozen(self) -> None:
        task = self.make_task()
        with self.assertRaises(FrozenInstanceError):
            task.title = "Changed"  # type: ignore[misc]

    def test_priority_labels(self) -> None:
        self.assertEqual(PRIORITY_LABELS, {1: "زیاد", 2: "متوسط", 3: "کم"})

    def test_validation_errors_are_in_persian(self) -> None:
        checks = []
        try:
            normalize_time("bad")
        except ValidationError as exc:
            checks.append(str(exc))
        for kwargs in (
            {"title": ""},
            {"priority": 9},
            {"end_minutes": 300, "start_minutes": 600},
        ):
            try:
                self.make_task(**kwargs)
            except ValidationError as exc:
                checks.append(str(exc))
        self.assertEqual(len(checks), 4)
        for msg in checks:
            self.assertTrue(any("\u0600" <= ch <= "\u06ff" for ch in msg), msg)

    def test_create_validates_title(self) -> None:
        for title in ("", "   ", "\n\t"):
            with self.subTest(title=title), self.assertRaises(ValidationError):
                self.make_task(title=title)
        with self.assertRaises(ValidationError):
            self.make_task(title="x" * (MAX_TITLE_LENGTH + 1))
        self.assertEqual(len(self.make_task(title="x" * MAX_TITLE_LENGTH).title), MAX_TITLE_LENGTH)
        with self.assertRaises(ValidationError):
            self.make_task(title=42)

    def test_create_validates_date(self) -> None:
        with self.assertRaises(ValidationError):
            self.make_task(date="2026-13-01")

    def test_create_validates_time_range(self) -> None:
        with self.assertRaises(ValidationError):
            self.make_task(start_minutes=600, end_minutes=600)
        with self.assertRaises(ValidationError):
            self.make_task(start_minutes=700, end_minutes=600)
        with self.assertRaises(ValidationError):
            self.make_task(start_minutes=-1, end_minutes=60)
        with self.assertRaises(ValidationError):
            self.make_task(start_minutes=0, end_minutes=1440)
        with self.assertRaises(ValidationError):
            self.make_task(start_minutes=True, end_minutes=60)

    def test_task_normalizes_persian_time_fields(self) -> None:
        task = Task(
            id="t1",
            title="مطالعه",
            date="2026-12-28",
            start="۰۷:۰۰",
            end="۰۸:۳۰",
            priority=1,
        )
        self.assertEqual(task.start, "07:00")
        self.assertEqual(task.end, "08:30")
        self.assertEqual(task.duration_minutes, 90)
        self.assertEqual(task.priority_label, "زیاد")

    def test_create_accepts_day_boundaries(self) -> None:
        task = self.make_task(start_minutes=0, end_minutes=1439)
        self.assertEqual(task.time_range, "00:00 – 23:59")

    def test_create_validates_priority(self) -> None:
        for priority in (0, 4, -1, "1", True):
            with self.subTest(priority=priority), self.assertRaises(ValidationError):
                self.make_task(priority=priority)

    def test_roundtrip_dict(self) -> None:
        task = self.make_task()
        restored = Task.from_dict(task.to_dict())
        self.assertEqual(restored, task)

    def test_from_dict_requires_fields(self) -> None:
        raw = self.make_task().to_dict()
        for key in ("title", "date", "start", "end"):
            broken = dict(raw)
            broken.pop(key)
            with self.subTest(key=key), self.assertRaises(ValidationError):
                Task.from_dict(broken)
        with self.assertRaises(ValidationError):
            Task.from_dict("not a dict")  # type: ignore[arg-type]

    def test_from_dict_fills_defaults(self) -> None:
        task = Task.from_dict(
            {
                "title": "Legacy task",
                "date": "2026-01-01",
                "start": "08:00",
                "end": "08:30",
            }
        )
        self.assertEqual(task.priority, 2)
        self.assertFalse(task.completed)
        self.assertTrue(task.id)
        self.assertTrue(task.created_at)

    def test_with_completed_toggles_timestamp(self) -> None:
        task = self.make_task()
        completed = task.with_completed(True)
        self.assertTrue(completed.completed)
        self.assertIsNotNone(completed.completed_at)
        self.assertEqual(completed.id, task.id)
        self.assertEqual(completed.title, task.title)
        reopened = completed.with_completed(False)
        self.assertFalse(reopened.completed)
        self.assertIsNone(reopened.completed_at)
        self.assertIs(task.with_completed(False), task)
        self.assertIs(completed.with_completed(True), completed)

    def test_from_dict_keeps_existing_completed_at(self) -> None:
        raw = self.make_task().to_dict()
        raw.update({"completed": True, "completed_at": "2026-12-27T10:00:00+00:00"})
        self.assertEqual(Task.from_dict(raw).completed_at, "2026-12-27T10:00:00+00:00")


class TaskStatusTest(unittest.TestCase):
    def make_task(self, **overrides: object) -> Task:
        data: dict[str, object] = {
            "title": "Daily plan",
            "date": "2026-12-27",
            "start_minutes": 540,
            "end_minutes": 600,
        }
        data.update(overrides)
        return Task.create(**data)  # type: ignore[arg-type]

    def test_new_task_is_pending(self) -> None:
        task = self.make_task()
        self.assertEqual(task.status, STATUS_PENDING)
        self.assertFalse(task.is_done)
        self.assertFalse(task.is_missed)
        self.assertFalse(task.completed)
        self.assertEqual(task.status_label, "در انتظار")

    def test_with_status_done_and_missed(self) -> None:
        task = self.make_task()
        done = task.with_status(STATUS_DONE)
        self.assertTrue(done.is_done)
        self.assertTrue(done.completed)
        self.assertIsNotNone(done.completed_at)
        self.assertEqual(done.status_label, "انجام‌شده")

        missed = done.with_status(STATUS_MISSED)
        self.assertTrue(missed.is_missed)
        self.assertFalse(missed.completed)
        self.assertIsNone(missed.completed_at)
        self.assertEqual(missed.status_label, "انجام‌نشده")

        reopened = missed.with_status(STATUS_PENDING)
        self.assertFalse(reopened.is_missed)
        self.assertFalse(reopened.completed)
        self.assertIs(reopened.with_status(STATUS_PENDING), reopened)

    def test_with_status_rejects_unknown(self) -> None:
        task = self.make_task()
        with self.assertRaises(ValidationError):
            task.with_status("unknown")

    def test_with_completed_still_toggles_done_and_pending(self) -> None:
        task = self.make_task()
        done = task.with_completed(True)
        self.assertEqual(done.status, STATUS_DONE)
        reopened = done.with_completed(False)
        self.assertEqual(reopened.status, STATUS_PENDING)
        self.assertIsNone(reopened.completed_at)

    def test_from_dict_migrates_old_completed_flag(self) -> None:
        raw = self.make_task().to_dict()
        raw.pop("status", None)
        raw.update({"completed": True, "completed_at": "2026-12-27T10:00:00+00:00"})
        restored = Task.from_dict(raw)
        self.assertEqual(restored.status, STATUS_DONE)
        self.assertTrue(restored.completed)

        raw.update({"completed": False, "completed_at": None})
        self.assertEqual(Task.from_dict(raw).status, STATUS_PENDING)

    def test_to_dict_roundtrip_keeps_status(self) -> None:
        for status in (STATUS_PENDING, STATUS_DONE, STATUS_MISSED):
            with self.subTest(status=status):
                task = self.make_task().with_status(status)
                self.assertEqual(Task.from_dict(task.to_dict()), task)

    def test_invalid_status_falls_back_to_completed_flag(self) -> None:
        raw = self.make_task().to_dict()
        raw["status"] = "bogus"
        raw["completed"] = True
        self.assertEqual(Task.from_dict(raw).status, STATUS_DONE)


if __name__ == "__main__":
    unittest.main()
