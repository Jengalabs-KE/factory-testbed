import unittest

from factory_demo import textutil


class SlugifyTest(unittest.TestCase):
    def test_words_joined_by_dashes(self):
        self.assertEqual(textutil.slugify("Hello, World"), "hello-world")

    def test_digits_kept(self):
        self.assertEqual(textutil.slugify("Route 66 now"), "route-66-now")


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


class InitialsTest(unittest.TestCase):
    def test_first_letter_of_each_word(self):
        self.assertEqual(textutil.initials("Ada Lovelace"), "AL")

    def test_extra_spaces_ignored_and_letters_capitalised(self):
        self.assertEqual(textutil.initials("  grace   brewster hopper "), "GBH")

    def test_empty_name_gives_empty_string(self):
        self.assertEqual(textutil.initials(""), "")

    def test_only_spaces_gives_empty_string(self):
        self.assertEqual(textutil.initials("   "), "")
