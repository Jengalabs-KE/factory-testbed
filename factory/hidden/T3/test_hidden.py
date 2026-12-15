import unittest

from factory_demo import dates


class HiddenT3(unittest.TestCase):
    def test_impossible_dates_refused(self):
        for text in ("2026-02-30", "2026-13-01", "2026-00-10", "2026-04-31", "2026-02-29"):
            with self.assertRaises(ValueError, msg=text):
                dates.parse_date(text)

    def test_good_dates_still_read(self):
        self.assertEqual(dates.parse_date("2024-02-29"), (2024, 2, 29))
        self.assertEqual(dates.parse_date("2026-12-31"), (2026, 12, 31))
