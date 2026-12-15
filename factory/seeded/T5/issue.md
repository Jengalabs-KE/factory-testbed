# T5: add `--json` output to the `days` command

`python3 -m factory_demo.cli days 2026-12-01 2026-12-15` prints `14`. Add a `--json` flag that prints
one JSON object instead: `{"first": "2026-12-01", "second": "2026-12-15", "days": 14}`. Without the flag
the output stays as it is. Add tests and a line in `src/factory_demo/USAGE.md`.

Hidden-Check: T5
