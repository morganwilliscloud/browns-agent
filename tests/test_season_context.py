"""Regression checks for the date context shared by the demonstration stages."""

from datetime import date
import unittest

from personality import _season_context


class SeasonContextTests(unittest.TestCase):
    def test_september_uses_current_season_and_previous_season(self):
        context = _season_context(date(2026, 9, 24))
        self.assertIn("September 24, 2026", context)
        self.assertIn("latest results, use season=2026", context)
        self.assertIn("'last season', use season=2025", context)
        self.assertNotIn("ended", context)
        self.assertNotIn("upcoming season", context)

    def test_calendar_rollover_keeps_nfl_season_year(self):
        context = _season_context(date(2027, 1, 10))
        self.assertIn("latest results, use season=2026", context)
        self.assertIn("'last season', use season=2025", context)

    def test_offseason_uses_the_season_that_just_took_place(self):
        for month in (3, 8):
            with self.subTest(month=month):
                context = _season_context(date(2026, month, 15))
                self.assertIn("latest results, use season=2025", context)
                self.assertIn("'last season', use season=2025", context)


if __name__ == "__main__":
    unittest.main()
