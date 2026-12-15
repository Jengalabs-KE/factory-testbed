#!/bin/sh
# The repository's one check command: run every test under tests/.
# -P keeps the current folder off the import path until unittest itself is loaded,
# so a file in the change cannot stand in for the test runner.
set -u
cd "$(dirname "$0")/.." || exit 2
PYTHONPATH=src exec python3 -B -P -m unittest discover -s tests -t . -v
