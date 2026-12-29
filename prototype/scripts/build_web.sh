#!/usr/bin/env bash
# Build the browser version with pygbag into build/web/.
set -euo pipefail
cd "$(dirname "$0")/.."
PY="${PYTHON:-python3}"
if [ -x .venv/bin/python ]; then PY=.venv/bin/python; fi
rm -rf build_app build
mkdir -p build_app
cp main.py build_app/
cp -r core assets build_app/
find build_app -name __pycache__ -type d -exec rm -rf {} + 2>/dev/null || true
"$PY" -m pygbag --build --width 1024 --height 640 build_app/main.py
mkdir -p build/web
cp -r build_app/build/web/* build/web/ 2>/dev/null || cp -r build_app/build/* build/web/
echo "Built: build/web/index.html"
