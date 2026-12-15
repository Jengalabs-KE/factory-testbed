import io
import json
import unittest

from factory_demo import cli


class HiddenT5(unittest.TestCase):
    def test_json_output(self):
        out = io.StringIO()
        self.assertEqual(cli.main(["days", "2026-12-01", "2026-12-15", "--json"], out=out), 0)
        self.assertEqual(json.loads(out.getvalue()), {"first": "2026-12-01", "second": "2026-12-15", "days": 14})

    def test_plain_output_unchanged(self):
        out = io.StringIO()
        cli.main(["days", "2026-12-01", "2026-12-15"], out=out)
        self.assertEqual(out.getvalue().strip(), "14")
