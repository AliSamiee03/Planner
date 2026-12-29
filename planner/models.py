"""Domain models and validation for Planner.

Everything in this module is independent of the GUI toolkit so it can be
tested (and reused) without a display server.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Any, Mapping, Optional

from .jalali import fa_num, to_ascii_digits

MAX_TITLE_LENGTH = 160
PRIORITY_LABELS = {1: "زیاد", 2: "متوسط", 3: "کم"}
PRIORITY_SHORT = {1: "P1", 2: "P2", 3: "P3"}

_TIME_RE = re.compile(r"^(\d{1,2}):(\d{2})$")


class ValidationError(ValueError):
    """Raised when task data is not valid."""


def normalize_time(value: str) -> str:
    """Validate a 24-hour ``HH:MM`` string and return it zero-padded (ASCII)."""
    if not isinstance(value, str):
        raise ValidationError("زمان باید به‌صورت متن و در قالب ساعت:دقیقه باشد.")
    match = _TIME_RE.match(to_ascii_digits(value).strip())
    if not match:
        raise ValidationError("زمان باید به قالب ۲۴ساعتهٔ ساعت:دقیقه باشد (مثلاً ۰۹:۳۰).")
    hour, minute = int(match.group(1)), int(match.group(2))
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValidationError("زمان باید بین ۰۰:۰۰ و ۲۳:۵۹ باشد.")
    return f"{hour:02d}:{minute:02d}"


def parse_time(value: str) -> int:
    """Convert ``HH:MM`` to minutes since midnight."""
    normalized = normalize_time(value)
    hour, minute = normalized.split(":")
    return int(hour) * 60 + int(minute)


def format_minutes(minutes: int) -> str:
    """Convert minutes since midnight to ``HH:MM`` (1440 becomes 24:00)."""
    if not isinstance(minutes, int) or isinstance(minutes, bool):
        raise ValidationError("مقدار دقیقه باید عدد صحیح باشد.")
    if not 0 <= minutes <= 1440:
        raise ValidationError("مقدار دقیقه باید بین ۰ و ۱۴۴۰ باشد.")
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def normalize_date(value: str) -> str:
    """Validate an ISO calendar date (``YYYY-MM-DD``)."""
    if not isinstance(value, str):
        raise ValidationError("تاریخ باید به‌صورت متن و در قالب سال-ماه-روز باشد.")
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", value.strip()):
        raise ValidationError("قالب تاریخ نامعتبر است؛ تاریخ باید به شکل سال-ماه-روز باشد.")
    try:
        parsed = date.fromisoformat(value.strip())
    except ValueError as exc:
        raise ValidationError("تاریخ واردشده معتبر نیست.") from exc
    return parsed.isoformat()


def _clean_title(value: str) -> str:
    if not isinstance(value, str):
        raise ValidationError("عنوان کار باید متن باشد.")
    title = " ".join(value.split())
    if not title:
        raise ValidationError("لطفاً عنوان کار را وارد کنید.")
    if len(title) > MAX_TITLE_LENGTH:
        raise ValidationError(
            f"عنوان کار حداکثر می‌تواند {fa_num(MAX_TITLE_LENGTH)} نویسه باشد."
        )
    return title


def _validate_minute_range(start: int, end: int) -> None:
    if isinstance(start, bool) or isinstance(end, bool):
        raise ValidationError("زمان‌ها باید بر حسب دقیقه و به‌صورت عدد باشند.")
    if not isinstance(start, int) or not isinstance(end, int):
        raise ValidationError("زمان‌ها باید بر حسب دقیقه و به‌صورت عدد باشند.")
    if not 0 <= start <= 1439 or not 0 <= end <= 1439:
        raise ValidationError("زمان‌ها باید بین ۰۰:۰۰ و ۲۳:۵۹ باشند.")
    if end <= start:
        raise ValidationError("زمان پایان باید بعد از زمان شروع باشد.")


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


STATUS_PENDING = "pending"
STATUS_DONE = "done"
STATUS_MISSED = "missed"
STATUS_VALUES = {STATUS_PENDING, STATUS_DONE, STATUS_MISSED}
STATUS_LABELS = {
    STATUS_PENDING: "در انتظار",
    STATUS_DONE: "انجام‌شده",
    STATUS_MISSED: "انجام‌نشده",
}


@dataclass(frozen=True)
class Task:
    """A single planned task with a fixed time range on a calendar day."""

    id: str
    title: str
    date: str
    start: str
    end: str
    priority: int = 2
    completed: bool = False
    status: str = STATUS_PENDING
    created_at: str = ""
    completed_at: Optional[str] = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "title", _clean_title(self.title))
        object.__setattr__(self, "date", normalize_date(self.date))
        start_min = parse_time(self.start)
        end_min = parse_time(self.end)
        _validate_minute_range(start_min, end_min)
        object.__setattr__(self, "start", format_minutes(start_min))
        object.__setattr__(self, "end", format_minutes(end_min))

        if isinstance(self.priority, bool) or not isinstance(self.priority, int):
            raise ValidationError("اولویت باید ۱، ۲ یا ۳ باشد.")
        if self.priority not in PRIORITY_LABELS:
            raise ValidationError("اولویت باید ۱ (زیاد)، ۲ (متوسط) یا ۳ (کم) باشد.")
        if not isinstance(self.completed, bool):
            raise ValidationError("وضعیت انجام باید درست یا نادرست باشد.")
        status = self.status
        if status not in STATUS_VALUES:
            # Backward compat: derive from completed bool.
            status = STATUS_DONE if self.completed else STATUS_PENDING
        # Keep completed/status consistent.
        if self.completed and status == STATUS_PENDING:
            status = STATUS_DONE
        if status == STATUS_DONE:
            completed = True
        else:
            completed = False
        object.__setattr__(self, "status", status)
        object.__setattr__(self, "completed", completed)
        if not isinstance(self.id, str) or not self.id.strip():
            object.__setattr__(self, "id", uuid.uuid4().hex)
        if status == STATUS_DONE:
            if not self.completed_at:
                object.__setattr__(self, "completed_at", utc_now_iso())
        else:
            object.__setattr__(self, "completed_at", None)
        if not self.created_at:
            object.__setattr__(self, "created_at", utc_now_iso())

    @classmethod
    def create(
        cls,
        title: str,
        date: str,
        start_minutes: int,
        end_minutes: int,
        priority: int = 2,
    ) -> "Task":
        """Create a new incomplete task from minute offsets."""
        _validate_minute_range(start_minutes, end_minutes)
        timestamp = utc_now_iso()
        return cls(
            id=uuid.uuid4().hex,
            title=title,
            date=date,
            start=format_minutes(start_minutes),
            end=format_minutes(end_minutes),
            priority=priority,
            completed=False,
            created_at=timestamp,
            completed_at=None,
        )

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any]) -> "Task":
        if not isinstance(raw, Mapping):
            raise ValidationError("هر کار ذخیره‌شده باید یک شیء باشد.")
        try:
            completed = raw.get("completed", False)
            status = raw.get("status")
            if status not in STATUS_VALUES:
                status = STATUS_DONE if completed else STATUS_PENDING
            return cls(
                id=str(raw.get("id") or uuid.uuid4().hex),
                title=raw["title"],
                date=raw["date"],
                start=raw["start"],
                end=raw["end"],
                priority=raw.get("priority", 2),
                completed=bool(completed),
                status=status,
                created_at=raw.get("created_at") or "",
                completed_at=raw.get("completed_at"),
            )
        except KeyError as exc:
            raise ValidationError(f"فیلد «{exc.args[0]}» در کار ذخیره‌شده وجود ندارد.") from exc

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "date": self.date,
            "start": self.start,
            "end": self.end,
            "priority": self.priority,
            "completed": self.completed,
            "status": self.status,
            "created_at": self.created_at,
            "completed_at": self.completed_at,
        }

    @property
    def start_minutes(self) -> int:
        return parse_time(self.start)

    @property
    def end_minutes(self) -> int:
        return parse_time(self.end)

    @property
    def duration_minutes(self) -> int:
        return self.end_minutes - self.start_minutes

    @property
    def priority_label(self) -> str:
        return PRIORITY_LABELS[self.priority]

    @property
    def time_range(self) -> str:
        return f"{self.start} – {self.end}"

    @property
    def is_done(self) -> bool:
        return self.status == STATUS_DONE

    @property
    def is_missed(self) -> bool:
        return self.status == STATUS_MISSED

    @property
    def status_label(self) -> str:
        return STATUS_LABELS[self.status]

    def with_status(self, status: str) -> "Task":
        """Return a copy with a new status, keeping timestamps consistent."""
        if status not in STATUS_VALUES:
            raise ValidationError("وضعیت کار نامعتبر است.")
        if status == self.status:
            return self
        return Task(
            id=self.id,
            title=self.title,
            date=self.date,
            start=self.start,
            end=self.end,
            priority=self.priority,
            completed=(status == STATUS_DONE),
            status=status,
            created_at=self.created_at,
            completed_at=utc_now_iso() if status == STATUS_DONE else None,
        )

    def with_completed(self, completed: bool) -> "Task":
        """Backward-compatible toggle: done <-> pending."""
        return self.with_status(STATUS_DONE if completed else STATUS_PENDING)
