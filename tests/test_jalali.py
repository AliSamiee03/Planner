"""Tests for the Jalali (Solar Hijri) calendar and Persian digit helpers."""

from __future__ import annotations

import unittest
from datetime import date, timedelta

from planner.jalali import (
    JALALI_MONTHS,
    WEEKDAY_INITIALS,
    WEEKDAY_NAMES,
    fa_digits,
    fa_num,
    fa_percent,
    format_jalali,
    format_jalali_day_month,
    format_jalali_long,
    format_jalali_month_year,
    format_jalali_range,
    is_jalali_leap,
    is_valid_jalali,
    jalali_month_length,
    jalali_week_number,
    jalali_weekday,
    jalali_weekday_name,
    to_ascii_digits,
    to_gregorian,
    to_jalali,
)


class KnownDatesTest(unittest.TestCase):
    def test_nawruz_and_sample_dates(self) -> None:
        cases = [
            (date(2024, 3, 20), (1403, 1, 1), "چهارشنبه"),
            (date(2025, 3, 21), (1404, 1, 1), "جمعه"),
            (date(2026, 3, 21), (1405, 1, 1), "شنبه"),
            (date(2026, 12, 26), (1405, 10, 5), "شنبه"),
            (date(2026, 12, 28), (1405, 10, 7), "دوشنبه"),
            (date(2027, 1, 1), (1405, 10, 11), "جمعه"),
            (date(2027, 3, 20), (1405, 12, 29), "شنبه"),
            (date(2027, 3, 21), (1406, 1, 1), "یکشنبه"),
        ]
        for greg, jal, weekday_name in cases:
            with self.subTest(greg=greg):
                self.assertEqual(to_jalali(greg), jal)
                self.assertEqual(to_gregorian(*jal), greg)
                self.assertEqual(jalali_weekday_name(greg), weekday_name)

    def test_known_formatting_strings(self) -> None:
        today = date(2026, 12, 28)
        self.assertEqual(format_jalali(today), "۷ دی ۱۴۰۵")
        self.assertEqual(format_jalali_day_month(today), "۷ دی")
        self.assertEqual(format_jalali_long(today), "دوشنبه، ۷ دی ۱۴۰۵")
        self.assertEqual(format_jalali_month_year(1405, 10), "دی ۱۴۰۵")

    def test_constants_shapes(self) -> None:
        self.assertEqual(len(JALALI_MONTHS), 12)
        self.assertEqual(JALALI_MONTHS[0], "فروردین")
        self.assertEqual(JALALI_MONTHS[-1], "اسفند")
        self.assertEqual(WEEKDAY_NAMES[0], "شنبه")
        self.assertEqual(WEEKDAY_NAMES[-1], "جمعه")
        self.assertEqual(len(WEEKDAY_INITIALS), 7)
        self.assertEqual(WEEKDAY_INITIALS[0], "ش")
        self.assertEqual(WEEKDAY_INITIALS[-1], "ج")


class LeapAndLengthTest(unittest.TestCase):
    def test_leap_years(self) -> None:
        for jy in (1399, 1403, 1408):
            with self.subTest(jy=jy):
                self.assertTrue(is_jalali_leap(jy))
                self.assertEqual(jalali_month_length(jy, 12), 30)
        for jy in (1400, 1401, 1402, 1404, 1405, 1406, 1407):
            with self.subTest(jy=jy):
                self.assertFalse(is_jalali_leap(jy))
                self.assertEqual(jalali_month_length(jy, 12), 29)

    def test_month_lengths(self) -> None:
        for jm in range(1, 7):
            self.assertEqual(jalali_month_length(1405, jm), 31)
        for jm in range(7, 12):
            self.assertEqual(jalali_month_length(1405, jm), 30)
        for bad_month in (0, 13, -1):
            with self.assertRaises(ValueError):
                jalali_month_length(1405, bad_month)

    def test_invalid_jalali_dates_rejected(self) -> None:
        for jy, jm, jd in (
            (1405, 13, 1),
            (1405, 0, 1),
            (1405, 2, 32),
            (1405, 7, 31),
            (1405, 12, 30),  # 1405 is not a leap year
            (1405, 1, 0),
            (99999, 1, 1),
        ):
            with self.subTest(jy=jy, jm=jm, jd=jd):
                self.assertFalse(is_valid_jalali(jy, jm, jd))
                with self.assertRaises(ValueError):
                    to_gregorian(jy, jm, jd)
        self.assertTrue(is_valid_jalali(1403, 12, 30))  # 1403 is a leap year
        self.assertTrue(is_valid_jalali(1405, 2, 31))  # Months 1-6 all have 31 days
        self.assertEqual(to_gregorian(1403, 12, 30), date(2025, 3, 20))


class RoundtripAndWeekTest(unittest.TestCase):
    def test_roundtrip_1970_to_2100(self) -> None:
        day = date(1970, 1, 1)
        end = date(2100, 12, 31)
        step = timedelta(days=1)
        while day <= end:
            jy, jm, jd = to_jalali(day)
            self.assertTrue(1 <= jm <= 12)
            self.assertTrue(1 <= jd <= jalali_month_length(jy, jm))
            self.assertEqual(to_gregorian(jy, jm, jd), day)
            # Also check month boundaries every time a month starts.
            if jd == 1:
                self.assertEqual(to_jalali(to_gregorian(jy, jm, 1)), (jy, jm, 1))
            day += step

    def test_jalali_to_gregorian_to_jalali(self) -> None:
        for jy in (1358, 1399, 1403, 1405, 1410, 1500):
            for jm in range(1, 13):
                for jd in (1, 15, jalali_month_length(jy, jm)):
                    self.assertEqual(to_jalali(to_gregorian(jy, jm, jd)), (jy, jm, jd))

    def test_weekday_index_saturday_zero_friday_six(self) -> None:
        # 2026-12-26 is a Saturday.
        saturday = date(2026, 12, 26)
        for offset, expected_name in enumerate(WEEKDAY_NAMES):
            day = saturday + timedelta(days=offset)
            with self.subTest(day=day):
                self.assertEqual(jalali_weekday(day), offset)
                self.assertEqual(jalali_weekday_name(day), expected_name)

    def test_week_number_counts_saturday_weeks(self) -> None:
        # Farvardin 1, 1405 is Saturday 2026-03-21: week 1, day 7 is also week 1.
        self.assertEqual(jalali_week_number(date(2026, 3, 21)), 1)
        self.assertEqual(jalali_week_number(date(2026, 3, 27)), 1)  # Friday
        self.assertEqual(jalali_week_number(date(2026, 3, 28)), 2)  # Saturday
        # Day's week number is non-decreasing through the year and stays in 1..53.
        first = to_gregorian(1405, 1, 1)
        last = to_gregorian(1405, 12, jalali_month_length(1405, 12))
        numbers = []
        day = first
        while day <= last:
            wn = jalali_week_number(day)
            self.assertTrue(1 <= wn <= 53)
            numbers.append(wn)
            day += timedelta(days=1)
        self.assertEqual(numbers, sorted(numbers))
        # Every Saturday starts a new week number.
        for day_offset in range((last - first).days + 1):
            day = first + timedelta(days=day_offset)
            if jalali_weekday(day) == 0 and day > first:
                prev = day - timedelta(days=1)
                self.assertEqual(jalali_week_number(day), jalali_week_number(prev) + 1)

    def test_format_jalali_range_variants(self) -> None:
        # 5–11 Dey 1405 (Saturday–Friday)
        self.assertEqual(
            format_jalali_range(date(2026, 12, 26), date(2027, 1, 1)),
            "۵ تا ۱۱ دی ۱۴۰۵",
        )
        # Cross-month, same year
        self.assertEqual(
            format_jalali_range(date(2026, 12, 19), date(2026, 12, 25)),
            "۲۸ آذر تا ۴ دی ۱۴۰۵",
        )
        # Cross-year
        self.assertEqual(
            format_jalali_range(date(2027, 3, 20), date(2027, 3, 26)),
            "۲۹ اسفند ۱۴۰۵ تا ۶ فروردین ۱۴۰۶",
        )


class DigitHelpersTest(unittest.TestCase):
    def test_fa_digits_and_percent(self) -> None:
        self.assertEqual(fa_digits("0123456789"), "۰۱۲۳۴۵۶۷۸۹")
        self.assertEqual(fa_digits("07:00 – 13:00"), "۰۷:۰۰ – ۱۳:۰۰")
        self.assertEqual(fa_digits("100%"), "۱۰۰٪")
        self.assertEqual(fa_num(67), "۶۷")
        self.assertEqual(fa_percent(67), "۶۷٪")
        self.assertEqual(fa_percent(0), "۰٪")

    def test_to_ascii_digits_persian_and_arabic(self) -> None:
        self.assertEqual(to_ascii_digits("۰۱۲۳۴۵۶۷۸۹"), "0123456789")
        self.assertEqual(to_ascii_digits("٠١٢٣٤٥٦٧٨٩"), "0123456789")
        self.assertEqual(to_ascii_digits("۰۷:۳۰"), "07:30")
        self.assertEqual(to_ascii_digits("already 123"), "already 123")
        for sample in ("0", "42", "19:45", "1405"):
            self.assertEqual(to_ascii_digits(fa_digits(sample)), sample)


if __name__ == "__main__":
    unittest.main()
