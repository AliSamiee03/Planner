"""Tests for pure planning statistics and layout helpers."""

from __future__ import annotations

import unittest
from datetime import date

from planner.models import Task
from planner.stats import (
    DAY_MINUTES,
    completed_count,
    day_summary,
    format_day_range,
    format_duration,
    free_intervals,
    free_minutes,
    group_by_date,
    layout_timeline,
    merge_intervals,
    occupied_minutes,
    success_percent,
    success_phrase,
    task_by_id,
    timeline_scroll_minute,
    total_planned_minutes,
    week_days,
    week_start,
)


def make_task(
    title: str,
    start: int,
    end: int,
    *,
    day: str = "2026-12-27",
    completed: bool = False,
    priority: int = 2,
) -> Task:
    task = Task.create(title, day, start, end, priority)
    return task.with_completed(completed) if completed else task


class ProgressTest(unittest.TestCase):
    def test_success_percent_rounds_half_up(self) -> None:
        cases = [
            (0, 0, 0),
            (2, 2, 100),
            (0, 2, 0),
            (1, 2, 50),
            (1, 3, 33),
            (2, 3, 67),
            (1, 8, 13),
            (7, 8, 88),
            (1, 6, 17),
        ]
        for done, total, expected in cases:
            with self.subTest(done=done, total=total):
                tasks = [make_task(f"done {i}", 0, 1, completed=True) for i in range(done)]
                tasks += [make_task(f"open {i}", 0, 1) for i in range(total - done)]
                self.assertEqual(success_percent(tasks), expected)
                self.assertEqual(completed_count(tasks), done)

    def test_success_phrase(self) -> None:
        self.assertEqual(success_phrase([]), "شروعی تازه")
        cases = [
            (0, 3, "آماده برای شروع"),
            (1, 3, "در حال پیشروی"),
            (1, 2, "نزدیک به پایان"),
            (3, 3, "همه‌چیز انجام شد"),
        ]
        for done, total, phrase in cases:
            with self.subTest(done=done, total=total):
                tasks = [make_task("x", 0, 1, completed=True) for _ in range(done)]
                tasks += [make_task("y", 0, 1) for _ in range(total - done)]
                self.assertEqual(success_phrase(tasks), phrase)

    def test_total_planned_minutes_counts_overlaps_twice(self) -> None:
        tasks = [make_task("a", 600, 660), make_task("b", 630, 690)]
        self.assertEqual(total_planned_minutes(tasks), 120)


class TimeMathTest(unittest.TestCase):
    def test_merge_intervals(self) -> None:
        self.assertEqual(merge_intervals([]), [])
        self.assertEqual(merge_intervals([(60, 60), (30, 20)]), [])
        self.assertEqual(
            merge_intervals([(540, 600), (600, 660), (700, 720)]),
            [(540, 660), (700, 720)],
        )
        self.assertEqual(
            merge_intervals([(660, 720), (540, 600), (570, 630)]),
            [(540, 630), (660, 720)],
        )
        self.assertEqual(
            merge_intervals([(540, 600), (600, 660), (630, 720)]),
            [(540, 720)],
        )

    def test_free_intervals_and_minutes(self) -> None:
        self.assertEqual(free_intervals([]), [(0, DAY_MINUTES)])
        tasks = [make_task("a", 540, 600), make_task("b", 570, 660), make_task("c", 900, 960)]
        self.assertEqual(free_intervals(tasks), [(0, 540), (660, 900), (960, 1440)])
        self.assertEqual(occupied_minutes(tasks), 120 + 60)
        self.assertEqual(free_minutes(tasks), 1440 - 180)

    def test_full_day_occupied(self) -> None:
        # Tasks end at 23:59 at the latest, so the last minute stays free.
        tasks = [make_task("a", 0, 720), make_task("b", 720, 1439)]
        self.assertEqual(free_intervals(tasks), [(1439, 1440)])
        self.assertEqual(free_minutes(tasks), 1)
        self.assertEqual(occupied_minutes(tasks), 1439)

    def test_format_duration(self) -> None:
        self.assertEqual(format_duration(0), "۰ دقیقه")
        self.assertEqual(format_duration(45), "۴۵ دقیقه")
        self.assertEqual(format_duration(60), "۱ ساعت")
        self.assertEqual(format_duration(90), "۱ ساعت و ۳۰ دقیقه")
        self.assertEqual(format_duration(24 * 60), "۲۴ ساعت")
        self.assertEqual(format_duration(-5), "۰ دقیقه")


class TimelineLayoutTest(unittest.TestCase):
    def test_non_overlapping_tasks_use_one_lane(self) -> None:
        tasks = [make_task("b", 600, 660), make_task("a", 540, 600)]
        placements = layout_timeline(tasks)
        self.assertEqual([p.task.title for p in placements], ["a", "b"])
        self.assertTrue(all(p.lanes == 1 and p.lane == 0 for p in placements))

    def test_touching_tasks_are_separate_clusters(self) -> None:
        tasks = [make_task("a", 540, 600), make_task("b", 600, 660)]
        placements = layout_timeline(tasks)
        self.assertEqual([p.lane for p in placements], [0, 0])
        self.assertEqual([p.lanes for p in placements], [1, 1])

    def test_overlapping_cluster_assigns_distinct_lanes(self) -> None:
        tasks = [make_task("a", 540, 660), make_task("b", 570, 630), make_task("c", 600, 690)]
        placements = layout_timeline(tasks)
        by_title = {p.task.title: p for p in placements}
        self.assertEqual((by_title["a"].lane, by_title["a"].lanes), (0, 3))
        self.assertEqual((by_title["b"].lane, by_title["b"].lanes), (1, 3))
        self.assertEqual((by_title["c"].lane, by_title["c"].lanes), (2, 3))

    def test_lane_is_reused_when_it_frees_up(self) -> None:
        tasks = [make_task("long", 540, 720), make_task("short", 570, 600), make_task("later", 630, 660)]
        by_title = {p.task.title: p for p in layout_timeline(tasks)}
        self.assertEqual((by_title["long"].lane, by_title["long"].lanes), (0, 2))
        self.assertEqual((by_title["short"].lane, by_title["short"].lanes), (1, 2))
        self.assertEqual((by_title["later"].lane, by_title["later"].lanes), (1, 2))

    def test_two_overlap_clusters_are_independent(self) -> None:
        tasks = [
            make_task("a", 540, 660),
            make_task("b", 570, 630),
            make_task("c", 900, 960),
            make_task("d", 930, 990),
        ]
        placements = {p.task.title: p for p in layout_timeline(tasks)}
        self.assertEqual((placements["a"].lane, placements["a"].lanes), (0, 2))
        self.assertEqual((placements["b"].lane, placements["b"].lanes), (1, 2))
        self.assertEqual((placements["c"].lane, placements["c"].lanes), (0, 2))
        self.assertEqual((placements["d"].lane, placements["d"].lanes), (1, 2))

    def test_empty_layout(self) -> None:
        self.assertEqual(layout_timeline([]), [])


class WeekHelpersTest(unittest.TestCase):
    def test_week_start_and_days(self) -> None:
        # 2026-12-27 is a Sunday; Jalali week starts on Saturday.
        sunday = date(2026, 12, 27)
        self.assertEqual(week_start(sunday), date(2026, 12, 26))
        self.assertEqual(week_start(date(2026, 12, 26)), date(2026, 12, 26))  # Saturday
        days = week_days(sunday)
        self.assertEqual(len(days), 7)
        self.assertEqual(days[0], date(2026, 12, 26))  # Saturday
        self.assertEqual(days[-1], date(2027, 1, 1))   # Friday
        # Saturday weekday() in Python is 5, so sequence is Sat,Sun,Mon,Tue,Wed,Thu,Fri
        self.assertEqual([d.weekday() for d in days], [5, 6, 0, 1, 2, 3, 4])

    def test_format_day_range(self) -> None:
        # Same Jalali month
        self.assertEqual(
            format_day_range(date(2026, 12, 26), date(2027, 1, 1)),
            "۵ تا ۱۱ دی ۱۴۰۵",
        )
        # Spans Jalali months, same year
        self.assertEqual(
            format_day_range(date(2026, 12, 19), date(2026, 12, 25)),
            "۲۸ آذر تا ۴ دی ۱۴۰۵",
        )
        # Spans Jalali years
        self.assertEqual(
            format_day_range(date(2027, 3, 20), date(2027, 3, 26)),
            "۲۹ اسفند ۱۴۰۵ تا ۶ فروردین ۱۴۰۶",
        )


class ScrollHelpersTest(unittest.TestCase):
    def test_empty_day_starts_in_the_morning(self) -> None:
        self.assertEqual(
            timeline_scroll_minute([], date(2026, 12, 27), date(2026, 12, 27), 600),
            7 * 60 + 30,
        )

    def test_non_today_uses_earliest_task_with_margin(self) -> None:
        tasks = [make_task("a", 600, 660), make_task("b", 540, 570)]
        self.assertEqual(
            timeline_scroll_minute(tasks, date(2026, 12, 28), date(2026, 12, 27), 600),
            480,
        )
        early = [make_task("a", 30, 90)]
        self.assertEqual(
            timeline_scroll_minute(early, date(2026, 12, 28), date(2026, 12, 27), 600),
            0,
        )

    def test_today_uses_now_window_for_current_task(self) -> None:
        tasks = [make_task("a", 540, 660)]
        # Mid-task at 10:30 (630): show a three-hour window before now.
        self.assertEqual(
            timeline_scroll_minute(tasks, date(2026, 12, 27), date(2026, 12, 27), 630),
            450,
        )

    def test_today_upcoming_task_within_five_hours_uses_now_window(self) -> None:
        tasks = [make_task("a", 720, 780)]
        self.assertEqual(
            timeline_scroll_minute(tasks, date(2026, 12, 27), date(2026, 12, 27), 420),
            240,
        )

    def test_today_far_future_task_uses_task_margin(self) -> None:
        tasks = [make_task("a", 1200, 1260)]
        self.assertEqual(
            timeline_scroll_minute(tasks, date(2026, 12, 27), date(2026, 12, 27), 600),
            1140,
        )

    def test_today_all_past_uses_plan_start(self) -> None:
        tasks = [make_task("a", 240, 300), make_task("b", 540, 600)]
        self.assertEqual(
            timeline_scroll_minute(tasks, date(2026, 12, 27), date(2026, 12, 27), 1300),
            180,
        )


class GroupingTest(unittest.TestCase):
    def test_group_by_date_sorts_by_time(self) -> None:
        tasks = [
            make_task("late", 900, 960, day="2026-12-27"),
            make_task("early", 540, 600, day="2026-12-27"),
            make_task("next", 600, 660, day="2026-12-28"),
        ]
        grouped = group_by_date(tasks)
        self.assertEqual([t.title for t in grouped["2026-12-27"]], ["early", "late"])
        self.assertEqual([t.title for t in grouped["2026-12-28"]], ["next"])

    def test_task_by_id(self) -> None:
        a = make_task("a", 540, 600)
        b = make_task("b", 600, 660)
        self.assertIs(task_by_id([a, b], b.id), b)
        self.assertIsNone(task_by_id([a, b], "missing"))

    def test_day_summary(self) -> None:
        day = date(2026, 12, 27)
        tasks = [
            make_task("a", 540, 600, completed=True),
            make_task("b", 600, 720),
        ]
        self.assertEqual(
            day_summary(tasks, day),
            {
                "date": "2026-12-27",
                "total": 2,
                "completed": 1,
                "success": 50,
                "planned_minutes": 180,
                "free_minutes": 1440 - 180,
            },
        )


if __name__ == "__main__":
    unittest.main()
