import unittest

from factory_demo import textutil


class HiddenT1(unittest.TestCase):
    def test_initials(self):
        self.assertTrue(hasattr(textutil, "initials"), "textutil.initials is missing")
        self.assertEqual(textutil.initials("Ada Lovelace"), "AL")
        self.assertEqual(textutil.initials("  grace   brewster hopper "), "GBH")
        self.assertEqual(textutil.initials(""), "")
        self.assertEqual(textutil.initials("x"), "X")
