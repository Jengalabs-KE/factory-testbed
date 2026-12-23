import unittest

from factory_demo import paging


class PageCountTest(unittest.TestCase):
    def test_rounds_up(self):
        self.assertEqual(paging.page_count(25, 10), 3)

    def test_empty_is_zero_pages(self):
        self.assertEqual(paging.page_count(0, 10), 0)

    def test_per_page_below_one_refused(self):
        with self.assertRaises(ValueError):
            paging.page_count(5, 0)


class PaginateTest(unittest.TestCase):
    def test_full_page_holds_per_page_items(self):
        items = [1, 2, 3, 4, 5, 6, 7]
        self.assertEqual(paging.paginate(items, 1, 3), [1, 2, 3])
        self.assertEqual(paging.paginate(items, 2, 3), [4, 5, 6])

    def test_last_page_holds_what_is_left(self):
        self.assertEqual(paging.paginate([1, 2, 3, 4, 5, 6, 7], 3, 3), [7])

    def test_page_below_one_refused(self):
        with self.assertRaises(ValueError):
            paging.paginate([1, 2, 3], 0, 2)

    def test_past_the_end_is_empty(self):
        self.assertEqual(paging.paginate([1, 2, 3], 5, 2), [])
