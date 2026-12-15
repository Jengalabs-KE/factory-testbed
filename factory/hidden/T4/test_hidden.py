import contextlib
import io
import os
import unittest

from factory_demo import cli


class HiddenT4(unittest.TestCase):
    def test_new_flag(self):
        out = io.StringIO()
        self.assertEqual(cli.main(["pages", "25", "--page-size", "10"], out=out), 0)
        self.assertEqual(out.getvalue().strip(), "3")

    def test_old_flag_refused(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            cli.main(["pages", "25", "--per-page", "10"], out=io.StringIO())

    def test_usage_updated(self):
        import factory_demo
        path = os.path.join(os.path.dirname(factory_demo.__file__), "USAGE.md")
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("--page-size", text)
        self.assertNotIn("--per-page", text)
