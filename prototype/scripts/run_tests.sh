#!/usr/bin/env bash
# Run the whole automated test suite. Usage: bash scripts/run_tests.sh
set -euo pipefail
cd "$(dirname "$0")/.."
PY="${PYTHON:-python3}"
if [ -x .venv/bin/python ]; then PY=.venv/bin/python; fi
"$PY" -m unittest discover -s tests -v
