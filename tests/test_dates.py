import unittest

from factory_demo import dates


class ParseDateTest(unittest.TestCase):
    def test_reads_parts(self):
        self.assertEqual(dates.parse_date("2026-12-15"), (2026, 12, 15))

    def test_wrong_shape_refused(self):
        with self.assertRaises(ValueError):
            dates.parse_date("15/12/2026")


class DaysBetweenTest(unittest.TestCase):
    def test_counts_days(self):
        self.assertEqual(dates.days_between("2026-12-01", "2026-12-15"), 14)

    def test_negative_when_reversed(self):
        self.assertEqual(dates.days_between("2026-12-15", "2026-12-01"), -14)
