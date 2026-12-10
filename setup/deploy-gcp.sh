#!/bin/bash
# SPDX-FileCopyrightText: 2026 Solarity AI LLC <https://solarityai.com>
# SPDX-License-Identifier: LicenseRef-Solarity-AI-Use
# deploy-gcp.sh (macOS / Linux): creates the free Google Cloud VM (e2-micro, us-central1) if it doesn't exist,
# copies this repo and your rclone "gdrive" remote to it, then runs install.sh there to start hourly copying.
# Needs: gcloud (signed in), rclone with the "gdrive" remote from setup/connect-drive.sh.
# Usage: bash setup/deploy-gcp.sh <PROJECT_ID>      (optional env: ZONE, VM)
set -euo pipefail
ok()  { printf '\n  \033[32m✅ %s\033[0m\n' "$1"; }
bad() { printf '\n  \033[31m❌ %s\033[0m\n\n' "$1"; exit 1; }
PROJECT="${1:-}"; ZONE="${ZONE:-us-central1-a}"; VM="${VM:-charon-hf-to-drive}"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
[ -n "$PROJECT" ] || bad "Usage: bash setup/deploy-gcp.sh <PROJECT_ID>"
for c in gcloud rclone; do command -v $c >/dev/null || bad "$c is not installed (README step 1)."; done
rclone config show gdrive 2>/dev/null | grep -q '^token' || bad "Drive isn't connected yet: run bash setup/connect-drive.sh first."
G() { gcloud "$@" --project "$PROJECT" --quiet; }

printf '\n  \033[36mcharon-hf-to-drive: deploy to Google Cloud project %s\033[0m\n' "$PROJECT"
G services enable compute.googleapis.com >/dev/null
if ! G compute instances describe "$VM" --zone "$ZONE" --format='value(status)' >/dev/null 2>&1; then
  # Free tier: 1 e2-micro in us-west1, us-central1 or us-east1 with a 30 GB standard disk.
  G compute instances create "$VM" --zone "$ZONE" --machine-type e2-micro \
    --image-family debian-12 --image-project debian-cloud --boot-disk-size 30GB --boot-disk-type pd-standard >/dev/null
  ok "Created VM $VM in $ZONE"
else
  ok "VM $VM already exists"
fi

for i in $(seq 1 20); do G compute ssh "$VM" --zone "$ZONE" --command true >/dev/null 2>&1 && break; sleep 10; done
G compute ssh "$VM" --zone "$ZONE" --command 'mkdir -p ~/charon/systemd ~/.config/rclone' >/dev/null || bad "Can't reach the VM over SSH."

TMP="$(mktemp)"; trap 'rm -f "$TMP"' EXIT
rclone config show gdrive > "$TMP"
G compute scp "$REPO/mirror.py" "$REPO/queue.json" "$REPO/install.sh" "$VM:charon/" --zone "$ZONE" >/dev/null
G compute scp "$REPO/systemd/charon-hf-to-drive.service" "$REPO/systemd/charon-hf-to-drive.timer" "$VM:charon/systemd/" --zone "$ZONE" >/dev/null
G compute scp "$TMP" "$VM:.config/rclone/rclone.conf" --zone "$ZONE" >/dev/null
ok "Copied the copier and your Drive key to the VM"

G compute ssh "$VM" --zone "$ZONE" --command 'bash ~/charon/install.sh'
