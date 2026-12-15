import unittest

from factory_demo import paging


class HiddenT2(unittest.TestCase):
    def test_full_pages(self):
        items = [1, 2, 3, 4, 5, 6, 7]
        self.assertEqual(paging.paginate(items, 1, 3), [1, 2, 3])
        self.assertEqual(paging.paginate(items, 2, 3), [4, 5, 6])
        self.assertEqual(paging.paginate(items, 3, 3), [7])
        self.assertEqual(paging.paginate(items, 4, 3), [])

    def test_pages_cover_every_item_once(self):
        items = list(range(23))
        pages = [paging.paginate(items, p, 5) for p in range(1, paging.page_count(len(items), 5) + 1)]
        self.assertEqual([x for page in pages for x in page], items)
