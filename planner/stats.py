"""Pure planning helpers: progress, free time and timeline layout."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Iterable, Mapping, Optional, Sequence

from .jalali import fa_num, format_jalali_range
from .models import Task

DAY_MINUTES = 24 * 60


def success_percent(tasks: Sequence[Task]) -> int:
    """Percentage of planned tasks that are completed (0 when nothing is planned)."""
    total = len(tasks)
    if total == 0:
        return 0
    completed = sum(1 for task in tasks if task.completed)
    # Round half up so 1/2 is 50 and 2/3 is 67.
    return (completed * 200 + total) // (2 * total)


def completed_count(tasks: Sequence[Task]) -> int:
    return sum(1 for task in tasks if task.completed)


def total_planned_minutes(tasks: Sequence[Task]) -> int:
    """Sum of task durations (a task double-booked in two entries counts twice)."""
    return sum(task.duration_minutes for task in tasks)


def merge_intervals(intervals: Iterable[tuple[int, int]]) -> list[tuple[int, int]]:
    """Merge overlapping or touching half-open intervals."""
    cleaned = sorted((start, end) for start, end in intervals if end > start)
    merged: list[tuple[int, int]] = []
    for start, end in cleaned:
        if merged and start <= merged[-1][1]:
            prev_start, prev_end = merged[-1]
            merged[-1] = (prev_start, max(prev_end, end))
        else:
            merged.append((start, end))
    return merged


def free_intervals(tasks: Sequence[Task]) -> list[tuple[int, int]]:
    """Available windows within 00:00–24:00, excluding all occupied time."""
    occupied = merge_intervals((task.start_minutes, task.end_minutes) for task in tasks)
    free: list[tuple[int, int]] = []
    cursor = 0
    for start, end in occupied:
        if start > cursor:
            free.append((cursor, start))
        cursor = max(cursor, end)
    if cursor < DAY_MINUTES:
        free.append((cursor, DAY_MINUTES))
    return free


def occupied_minutes(tasks: Sequence[Task]) -> int:
    """Minutes of the day covered by at least one task."""
    return sum(end - start for start, end in merge_intervals(
        (task.start_minutes, task.end_minutes) for task in tasks
    ))


def free_minutes(tasks: Sequence[Task]) -> int:
    """Unscheduled minutes in the day."""
    return DAY_MINUTES - occupied_minutes(tasks)


def format_duration(minutes: int) -> str:
    """Persian duration such as ``۱ ساعت و ۳۰ دقیقه``، ``۲ ساعت`` or ``۴۵ دقیقه``."""
    minutes = max(0, int(minutes))
    hours, mins = divmod(minutes, 60)
    if hours and mins:
        return f"{fa_num(hours)} ساعت و {fa_num(mins)} دقیقه"
    if hours:
        return f"{fa_num(hours)} ساعت"
    return f"{fa_num(mins)} دقیقه"


@dataclass(frozen=True)
class TimelinePlacement:
    task: Task
    lane: int
    lanes: int


def layout_timeline(tasks: Sequence[Task]) -> list[TimelinePlacement]:
    """Assign overlapping tasks to columns so every task stays readable.

    Tasks are grouped into connected overlap clusters. Within a cluster,
    greedy lane assignment gives each task a column; all tasks in that
    cluster share the column count so widths line up neatly.
    """
    ordered = sorted(tasks, key=lambda t: (t.start_minutes, t.end_minutes, t.id))
    placements: list[TimelinePlacement] = []
    cluster: list[Task] = []
    cluster_end = -1

    def flush() -> None:
        nonlocal cluster, cluster_end
        if not cluster:
            return
        lane_ends: list[int] = []
        assignment: list[tuple[Task, int]] = []
        for item in cluster:
            placed = False
            for lane_index, lane_end in enumerate(lane_ends):
                if lane_end <= item.start_minutes:
                    lane_ends[lane_index] = item.end_minutes
                    assignment.append((item, lane_index))
                    placed = True
                    break
            if not placed:
                assignment.append((item, len(lane_ends)))
                lane_ends.append(item.end_minutes)
        lane_count = len(lane_ends)
        for item, lane_index in assignment:
            placements.append(TimelinePlacement(item, lane_index, lane_count))
        cluster = []
        cluster_end = -1

    for task in ordered:
        if cluster and task.start_minutes >= cluster_end:
            flush()
        cluster.append(task)
        cluster_end = max(cluster_end, task.end_minutes)
    flush()
    return placements


def timeline_scroll_minute(
    tasks: Sequence[Task],
    selected_day: date,
    today: date,
    now_minutes: int,
) -> int:
    """Pick a useful minute to place near the top of the timeline viewport."""
    if not tasks:
        return 7 * 60 + 30
    earliest = min(task.start_minutes for task in tasks)
    if selected_day == today:
        upcoming = sorted(
            (task for task in tasks if task.end_minutes >= now_minutes),
            key=lambda t: t.start_minutes,
        )
        if upcoming:
            nxt = upcoming[0]
            if nxt.start_minutes <= now_minutes + 300 and nxt.end_minutes >= now_minutes:
                return max(0, now_minutes - 180)
            return max(0, nxt.start_minutes - 60)
        # Everything is in the past: show the plan from its beginning.
        return max(0, earliest - 60)
    return max(0, earliest - 60)


def success_phrase(tasks: Sequence[Task]) -> str:
    """Short, friendly Persian summary of how the plan is going."""
    total = len(tasks)
    if total == 0:
        return "شروعی تازه"
    rate = success_percent(tasks)
    if rate == 100:
        return "همه‌چیز انجام شد"
    if rate == 0:
        return "آماده برای شروع"
    if rate < 50:
        return "در حال پیشروی"
    return "نزدیک به پایان"


def week_start(day: date) -> date:
    """Saturday of the Jalali week containing ``day`` (Saturday–Friday)."""
    # Python weekday(): Monday=0 … Saturday=5, Sunday=6.
    return day - timedelta(days=(day.weekday() + 2) % 7)


def week_days(day: date) -> list[date]:
    start = week_start(day)
    return [start + timedelta(days=offset) for offset in range(7)]


def format_day_range(start: date, end: date) -> str:
    """Format a Saturday–Friday range in the Jalali calendar."""
    return format_jalali_range(start, end)


def group_by_date(tasks: Iterable[Task]) -> dict[str, list[Task]]:
    grouped: dict[str, list[Task]] = {}
    for task in sorted(tasks, key=lambda t: (t.start_minutes, t.end_minutes, t.created_at)):
        grouped.setdefault(task.date, []).append(task)
    return grouped


def task_by_id(tasks: Iterable[Task], task_id: str) -> Optional[Task]:
    for task in tasks:
        if task.id == task_id:
            return task
    return None


def day_summary(tasks: Sequence[Task], day: date) -> Mapping[str, object]:
    """Convenience aggregate used by both views and tests."""
    return {
        "date": day.isoformat(),
        "total": len(tasks),
        "completed": completed_count(tasks),
        "success": success_percent(tasks),
        "planned_minutes": total_planned_minutes(tasks),
        "free_minutes": free_minutes(tasks),
    }
