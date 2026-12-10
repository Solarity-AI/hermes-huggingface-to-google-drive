#!/bin/bash
# SPDX-FileCopyrightText: 2026 Solarity AI LLC <https://solarityai.com>
# SPDX-License-Identifier: LicenseRef-Solarity-AI-Use
# connect-drive.sh (macOS / Linux): connects rclone to your Google Drive through your own free sign-in app
# (a "Desktop app" OAuth client, README step 2). Your own client avoids rclone's shared one, which Google
# rate-limits ("Error 403: rate_limit_exceeded"). Creates the rclone remote "gdrive" with the drive.file scope,
# so rclone only ever sees the files it creates.
# Usage: bash setup/connect-drive.sh [path/to/client_secret_*.json]
#   On a machine without a browser (a VM), rclone prints an "rclone authorize ..." line: run it on a PC with rclone
#   and a browser, then paste the result back here.
set -euo pipefail
ok()  { printf '\n  \033[32m✅ %s\033[0m\n' "$1"; }
bad() { printf '\n  \033[31m❌ %s\033[0m\n\n' "$1"; exit 1; }
printf '\n  \033[36mcharon-hf-to-drive: connect Google Drive\033[0m\n'

command -v rclone >/dev/null || bad "rclone is not installed. macOS: brew install rclone · Linux: curl https://rclone.org/install.sh | sudo bash"
command -v python3 >/dev/null || bad "python3 is not installed."

JSON="${1:-}"
if [ -z "$JSON" ]; then
  JSON=$(ls -t "$HOME"/Downloads/client_secret_*.json 2>/dev/null | while read -r f; do
    python3 -c 'import json,sys; sys.exit(0 if "installed" in json.load(open(sys.argv[1])) else 1)' "$f" && { echo "$f"; break; }
  done || true)
fi
[ -n "$JSON" ] && [ -f "$JSON" ] || bad "No Desktop app client file found. Do README step 2 (Download JSON), or pass its path."
read -r ID SECRET < <(python3 -c 'import json,sys; c=json.load(open(sys.argv[1])).get("installed") or {}; print(c.get("client_id",""), c.get("client_secret",""))' "$JSON")
[[ "$ID" == *.apps.googleusercontent.com ]] || bad "$JSON is not a Desktop app client (Application type = Desktop app)."
ok "Using $(basename "$JSON")"

rclone config delete gdrive 2>/dev/null || true
printf '\n  \033[36m⏳ Pick the Google account whose Drive gets the models, click Continue, then Allow.\033[0m\n'
if [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ] || [ "$(uname)" = Darwin ]; then
  rclone config create gdrive drive scope=drive.file client_id="$ID" client_secret="$SECRET" >/dev/null
else
  rclone config create gdrive drive scope=drive.file client_id="$ID" client_secret="$SECRET" config_is_local=false
fi
rclone config show gdrive | grep -q '^token' || bad "No Drive key saved. Run this script again."
ok "Drive connected"
rclone about gdrive: 2>/dev/null | grep -E 'Total|Free' | sed 's/^/  /'
echo
