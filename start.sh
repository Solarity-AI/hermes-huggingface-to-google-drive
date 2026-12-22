#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Solarity AI LLC <https://solarityai.com>
# SPDX-License-Identifier: LicenseRef-Solarity-AI-Use
# 1-command start: tests the copier with made-up files, checks the model list and opens the planner on this computer.
# Needs only Python 3.9 or later. No Google account, nothing is copied.
# ./start.sh          test, then serve the planner (stop with Ctrl+C)
# ./start.sh --check  test, load the planner once and stop
set -euo pipefail
cd "$(dirname "$0")"
python="$(command -v python3 || command -v python)" || { echo "Install Python first: https://www.python.org/downloads/" >&2; exit 1; }
"$python" -m unittest discover -s tests
"$python" scripts/build-models.py --check
if [ "${1:-}" = "--check" ]; then
  "$python" - <<'PY'
import functools, http.server, threading, urllib.request
handler = functools.partial(type("Quiet", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None}), directory="docs")
server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
files = ["index.html", "style.css", "planner.js", "models.js"]
for name in files:
    with urllib.request.urlopen(f"http://127.0.0.1:{server.server_port}/{name}") as answer:
        assert answer.status == 200 and answer.read()
print(f"OK: the copier passed its tests and the planner's {len(files)} files answered")
PY
else
  echo "Open http://127.0.0.1:8000/ (stop with Ctrl+C)"
  exec "$python" -m http.server 8000 --bind 127.0.0.1 --directory docs
fi
