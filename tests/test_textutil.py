import unittest

from factory_demo import textutil


class SlugifyTest(unittest.TestCase):
    def test_words_joined_by_dashes(self):
        self.assertEqual(textutil.slugify("Hello, World"), "hello-world")

    def test_digits_kept(self):
        self.assertEqual(textutil.slugify("Route 66 now"), "route-66-now")

    def test_accents_removed(self):
        self.assertEqual(textutil.slugify("Caf\u00e9 cr\u00e8me"), "cafe-creme")


class TruncateTest(unittest.TestCase):
    def test_short_text_unchanged(self):
        self.assertEqual(textutil.truncate("abc", 10), "abc")

    def test_long_text_cut_with_marker(self):
        self.assertEqual(textutil.truncate("abcdefghij", 6), "abc...")
        self.assertEqual(len(textutil.truncate("abcdefghij", 6)), 6)

    def test_width_below_marker_refused(self):
        with self.assertRaises(ValueError):
            textutil.truncate("abcdef", 2)


class WordCountTest(unittest.TestCase):
    def test_counts_words(self):
        self.assertEqual(textutil.word_count("one two  three"), 3)
