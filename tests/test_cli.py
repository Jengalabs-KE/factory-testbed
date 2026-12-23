import contextlib
import io
import unittest

from factory_demo import cli


def run(*argv):
    out = io.StringIO()
    code = cli.main(list(argv), out=out)
    return code, out.getvalue().strip()


class CliTest(unittest.TestCase):
    def test_slug(self):
        self.assertEqual(run("slug", "Hello, World"), (0, "hello-world"))

    def test_pages(self):
        self.assertEqual(run("pages", "25", "--page-size", "10"), (0, "3"))
        self.assertEqual(run("pages", "25", "--page-size", "5"), (0, "5"))

    def test_pages_default_size_is_ten(self):
        self.assertEqual(run("pages", "10"), (0, "1"))
        self.assertEqual(run("pages", "11"), (0, "2"))

    def test_pages_old_flag_name_refused(self):
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors), self.assertRaises(SystemExit) as caught:
            run("pages", "25", "--per-page", "10")
        self.assertEqual(caught.exception.code, 2)
        self.assertIn("unrecognized arguments: --per-page", errors.getvalue())

    def test_days(self):
        self.assertEqual(run("days", "2026-12-01", "2026-12-15"), (0, "14"))
