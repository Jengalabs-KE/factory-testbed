# T4: rename the `--per-page` flag to `--page-size`

The `pages` command of `factory_demo.cli` takes `--per-page`. Rename the flag to `--page-size` (same
meaning, same default of 10); the old name should no longer be accepted. Update
`src/factory_demo/USAGE.md` and the tests to match.

Hidden-Check: T4
