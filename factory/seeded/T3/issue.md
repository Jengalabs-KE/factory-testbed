# T3: `parse_date` accepts dates that do not exist

`factory_demo.dates.parse_date` only checks the shape `YYYY-MM-DD`, so `2026-02-30` and `2026-13-01` are
accepted. It should raise `ValueError` for a month or day that does not exist (leap years included:
`2024-02-29` is fine, `2026-02-29` is not). Keep returning `(year, month, day)` for good dates. Add tests.

Hidden-Check: T3
