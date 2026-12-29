"""Jalali (Solar Hijri) calendar helpers and Persian text formatting.

The application stores dates as ISO Gregorian strings (``YYYY-MM-DD``) so
existing data stays portable, while every date shown in the interface is
converted to the Persian Jalali calendar.  The conversion uses the standard
Borkowski / jalaali algorithm and covers the years 560–3796 Jalali.
"""

from __future__ import annotations

from datetime import date
from typing import Union

JALALI_MONTHS = (
    "فروردین",
    "اردیبهشت",
    "خرداد",
    "تیر",
    "مرداد",
    "شهریور",
    "مهر",
    "آبان",
    "آذر",
    "دی",
    "بهمن",
    "اسفند",
)

# Saturday first — the week in Iran begins on Saturday.
WEEKDAY_NAMES = (
    "شنبه",
    "یکشنبه",
    "دوشنبه",
    "سه‌شنبه",
    "چهارشنبه",
    "پنجشنبه",
    "جمعه",
)
WEEKDAY_INITIALS = ("ش", "ی", "د", "س", "چ", "پ", "ج")

_PERSIAN_TRANS = str.maketrans("0123456789%", "۰۱۲۳۴۵۶۷۸۹٪")
_ARABIC_TO_ASCII = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")

# Gregorian ordinal (0001-01-01 == 1) to Julian Day Number offset.
_JDN_OFFSET = 1721425
_BREAKS = (
    -61, 9, 38, 199, 426, 686, 756, 818, 1111, 1181, 1210,
    1635, 2060, 2097, 2192, 2262, 2324, 2394, 2456, 3178,
)


def fa_digits(value: object) -> str:
    """Convert ASCII digits (and ``%``) in *value* to Persian forms."""
    return str(value).translate(_PERSIAN_TRANS)


def fa_num(value: int) -> str:
    return fa_digits(int(value))


def fa_percent(value: int) -> str:
    return fa_num(value) + "٪"


def to_ascii_digits(text: str) -> str:
    """Convert Persian or Arabic-Indic digits to ASCII digits (for parsing)."""
    return str(text).translate(_ARABIC_TO_ASCII)


def _g2d(gy: int, gm: int, gd: int) -> int:
    return date(gy, gm, gd).toordinal() + _JDN_OFFSET


def _d2g(jdn: int) -> date:
    return date.fromordinal(jdn - _JDN_OFFSET)


def _jal_cal(jy: int) -> tuple[int, int, int]:
    """Return ``(leap, gregorian_year, march_day)`` for a Jalali year."""
    gy = jy + 621
    leap_j = -14
    jp = _BREAKS[0]
    if jy < jp or jy >= _BREAKS[-1]:
        raise ValueError(f"Jalali year out of supported range: {jy}")
    jump = 0
    for jm in _BREAKS[1:]:
        jump = jm - jp
        if jy < jm:
            break
        leap_j += (jump // 33) * 8 + ((jump % 33) // 4)
        jp = jm
    n = jy - jp
    leap_j += (n // 33) * 8 + ((n % 33) + 3) // 4
    if (jump % 33) == 4 and (jump - n) == 4:
        leap_j += 1
    leap_g = (gy // 4) - (((gy // 100) + 1) * 3 // 4) - 150
    march = 20 + leap_j - leap_g
    if jump - n < 6:
        n = n - jump + ((jump + 4) // 33) * 33
    leap = ((n + 1) % 33 - 1) % 4
    if leap == -1:
        leap = 4
    return leap, gy, march


def is_jalali_leap(jy: int) -> bool:
    return _jal_cal(jy)[0] == 0


def jalali_month_length(jy: int, jm: int) -> int:
    if not 1 <= jm <= 12:
        raise ValueError("Jalali month must be between 1 and 12.")
    if jm <= 6:
        return 31
    if jm <= 11:
        return 30
    return 30 if is_jalali_leap(jy) else 29


def _j2d(jy: int, jm: int, jd: int) -> int:
    _, gy, march = _jal_cal(jy)
    return _g2d(gy, 3, march) + (jm - 1) * 31 - (jm // 7) * (jm - 7) + jd - 1


def _d2j(jdn: int) -> tuple[int, int, int]:
    gy = _d2g(jdn).year
    jy = gy - 621
    leap, _, march = _jal_cal(jy)
    jdn1f = _g2d(gy, 3, march)
    k = jdn - jdn1f
    if k >= 0:
        if k <= 185:
            jm = 1 + k // 31
            jd = k % 31 + 1
            return jy, jm, jd
        k -= 186
    else:
        jy -= 1
        k += 179
        if leap == 1:
            k += 1
    jm = 7 + k // 30
    jd = k % 30 + 1
    return jy, jm, jd


def to_jalali(day: date) -> tuple[int, int, int]:
    """Convert a Gregorian ``date`` to ``(year, month 1-12, day)`` Jalali."""
    return _d2j(_g2d(day.year, day.month, day.day))


def to_gregorian(jy: int, jm: int, jd: int) -> date:
    """Convert a Jalali date to a Gregorian ``date``."""
    if not 1 <= jm <= 12:
        raise ValueError("Jalali month must be between 1 and 12.")
    if not 1 <= jd <= jalali_month_length(jy, jm):
        raise ValueError("Jalali day is out of range for that month.")
    return _d2g(_j2d(jy, jm, jd))


def jalali_weekday(day: date) -> int:
    """Weekday index with Saturday as 0 and Friday as 6."""
    return (day.weekday() + 2) % 7


def jalali_weekday_name(day: date) -> str:
    return WEEKDAY_NAMES[jalali_weekday(day)]


def jalali_week_number(day: date) -> int:
    """Week of the Jalali year, counting weeks from Saturday."""
    jy, _, _ = to_jalali(day)
    first = _d2g(_j2d(jy, 1, 1))
    offset = (day - first).days
    return (offset + jalali_weekday(first)) // 7 + 1


def format_jalali(day: date) -> str:
    """Format as ``۶ دی ۱۴۰۵``."""
    jy, jm, jd = to_jalali(day)
    return f"{fa_num(jd)} {JALALI_MONTHS[jm - 1]} {fa_num(jy)}"


def format_jalali_day_month(day: date) -> str:
    """Format as ``۶ دی``."""
    jy, jm, jd = to_jalali(day)
    return f"{fa_num(jd)} {JALALI_MONTHS[jm - 1]}"


def format_jalali_long(day: date) -> str:
    """Format as ``یکشنبه، ۶ دی ۱۴۰۵``."""
    return f"{jalali_weekday_name(day)}، {format_jalali(day)}"


def format_jalali_month_year(jy: int, jm: int) -> str:
    return f"{JALALI_MONTHS[jm - 1]} {fa_num(jy)}"


def format_jalali_range(start: date, end: date) -> str:
    """Format a Saturday–Friday week range in the Jalali calendar."""
    sy, sm, sd = to_jalali(start)
    ey, em, ed = to_jalali(end)
    if sy == ey and sm == em:
        return f"{fa_num(sd)} تا {fa_num(ed)} {JALALI_MONTHS[sm - 1]} {fa_num(sy)}"
    if sy == ey:
        return (
            f"{fa_num(sd)} {JALALI_MONTHS[sm - 1]} تا "
            f"{fa_num(ed)} {JALALI_MONTHS[em - 1]} {fa_num(sy)}"
        )
    return (
        f"{fa_num(sd)} {JALALI_MONTHS[sm - 1]} {fa_num(sy)} تا "
        f"{fa_num(ed)} {JALALI_MONTHS[em - 1]} {fa_num(ey)}"
    )


def is_valid_jalali(jy: int, jm: int, jd: int) -> bool:
    try:
        to_gregorian(jy, jm, jd)
    except (ValueError, OverflowError):
        return False
    return True


DateLike = Union[date]
