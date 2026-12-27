#!/usr/bin/env bash
# Regenerate assets/font.otf (subset of Noto Sans CJK) from source text.
set -euo pipefail
cd "$(dirname "$0")/.."
PY="${PYTHON:-python3}"
if [ -x .venv/bin/python ]; then PY=.venv/bin/python; fi
"$PY" - <<'PY'
import pathlib
chars = set()
for p in [pathlib.Path("main.py"), *pathlib.Path("core").glob("*.py")]:
    chars.update(p.read_text())
chars.update("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz%+-/()[]:.,!? ")
pathlib.Path("/tmp/font-chars.txt").write_text("".join(sorted(chars)))
print(f"{len(chars)} chars")
PY
"$PY" -m fontTools.subset /usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc \
  --font-number=0 --text-file=/tmp/font-chars.txt --output-file=assets/font.otf
ls -la assets/font.otf
