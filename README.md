# factory-test
Jenga OS factory rehearsal repository: practice tasks only, no client data

- Check command: `./scripts/check.sh` (standard-library `unittest`, no installs).
- Demo code: `src/factory_demo/`; tests: `tests/`.
- Every PR is inspected by `.github/workflows/check.yml` and judged by `.github/workflows/verdict.yml`, which
  posts the commit status `factory/inspect`. The rules and the policy (`.factory/policy.json`, read at the
  base commit) are described in [factory/README.md](factory/README.md).
- Seeded practice tasks: `factory/seeded/T1` to `T5`.
- Try the demo command line: `PYTHONPATH=src python3 -m factory_demo.cli days 2026-12-01 2026-12-15`.
