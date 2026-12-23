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
        self.assertEqual(run("pages", "25", "--per-page", "10"), (0, "3"))

    def test_days(self):
        self.assertEqual(run("days", "2026-12-01", "2026-12-15"), (0, "14"))

    def test_days_json(self):
        self.assertEqual(
            run("days", "2026-12-01", "2026-12-15", "--json"),
            (0, '{"first": "2026-12-01", "second": "2026-12-15", "days": 14}'),
        )

    def test_days_json_backwards(self):
        self.assertEqual(
            run("days", "--json", "2026-12-15", "2026-12-01"),
            (0, '{"first": "2026-12-15", "second": "2026-12-01", "days": -14}'),
        )
