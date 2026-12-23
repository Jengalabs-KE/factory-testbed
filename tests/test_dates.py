import unittest

from factory_demo import dates


class ParseDateTest(unittest.TestCase):
    def test_reads_parts(self):
        self.assertEqual(dates.parse_date("2026-12-15"), (2026, 12, 15))

    def test_wrong_shape_refused(self):
        with self.assertRaises(ValueError):
            dates.parse_date("15/12/2026")

    def test_missing_month_refused(self):
        for text in ("2026-00-01", "2026-13-01"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                dates.parse_date(text)

    def test_missing_day_refused(self):
        for text in ("2026-01-00", "2026-01-32", "2026-02-30", "2026-04-31"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                dates.parse_date(text)

    def test_leap_day_in_leap_year(self):
        self.assertEqual(dates.parse_date("2024-02-29"), (2024, 2, 29))
        self.assertEqual(dates.parse_date("2000-02-29"), (2000, 2, 29))

    def test_leap_day_in_common_year_refused(self):
        for text in ("2026-02-29", "1900-02-29"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                dates.parse_date(text)


class DaysBetweenTest(unittest.TestCase):
    def test_counts_days(self):
        self.assertEqual(dates.days_between("2026-12-01", "2026-12-15"), 14)

    def test_negative_when_reversed(self):
        self.assertEqual(dates.days_between("2026-12-15", "2026-12-01"), -14)
