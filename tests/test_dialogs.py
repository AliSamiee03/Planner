"""Tests for the time-field parsing helpers used by the task dialog."""

from __future__ import annotations

import unittest

from planner.dialogs import TimeField


class TimeFieldParseTest(unittest.TestCase):
    def test_accepted_formats(self) -> None:
        cases = {
            "09:30": 570,
            "9:30": 570,
            "۰۹:۳۰": 570,
            "١٤:٤٥": 885,
            "930": 570,
            "9": 540,
            "00:00": 0,
            "23:59": 1439,
            " 14:30 ": 870,
            "۱۴ː۳۰": 870,
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(TimeField.parse_text(text), expected)

    def test_rejected_formats(self) -> None:
        for text in ("", " ", "24:00", "12:60", "abc", "1:2:3", "2400", "12345"):
            with self.subTest(text=text):
                self.assertIsNone(TimeField.parse_text(text))


if __name__ == "__main__":
    unittest.main()
