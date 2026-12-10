#!/bin/bash
# SPDX-FileCopyrightText: 2026 Solarity AI LLC <https://solarityai.com>
# SPDX-License-Identifier: LicenseRef-Solarity-AI-Use
# install.sh: run on the Linux machine that does the copying (the free Google Cloud VM, or any always-on Linux box).
# Installs rclone if missing, copies the copier to ~/mirror, checks Hugging Face and Drive, then starts the hourly timer.
# Needs an rclone remote named "gdrive" first (setup/deploy-gcp.* copies yours; or run setup/connect-drive.sh here).
set -euo pipefail
cd "$(dirname "$0")"
ok()   { printf '\n  \033[32m✅ %s\033[0m\n' "$1"; }
warn() { printf '\n  \033[33m⚠ %s\033[0m\n' "$1"; }
bad()  { printf '\n  \033[31m❌ %s\033[0m\n\n' "$1"; exit 1; }
DEST="${HERMES_DEST:-gdrive:HF Model Archive}"

printf '\n  \033[36mHermes: install\033[0m\n'

command -v python3 >/dev/null || { sudo apt-get update -y -q && sudo apt-get install -y -q python3; }
command -v curl >/dev/null || { sudo apt-get update -y -q && sudo apt-get install -y -q curl unzip; }
command -v unzip >/dev/null || sudo apt-get install -y -q unzip
command -v rclone >/dev/null || curl -fsSL https://rclone.org/install.sh | sudo bash >/dev/null
ok "rclone $(rclone version | head -1 | awk '{print $2}') and python3 ready"

# Small VMs (e2-micro has 1 GB) need swap for rclone's upload buffers.
# /proc/swaps, not swapon: swapon lives in /sbin, which isn't on a normal user's PATH on Debian.
if [ "$(awk '/MemTotal/ {print $2}' /proc/meminfo)" -lt 2000000 ] && [ "$(wc -l < /proc/swaps)" -le 1 ] && [ ! -e /swapfile ]; then
  sudo fallocate -l 2G /swapfile
  sudo chmod 600 /swapfile
  sudo /sbin/mkswap /swapfile >/dev/null
  sudo /sbin/swapon /swapfile
  grep -q '^/swapfile ' /etc/fstab || echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
  ok "Added 2 GB swap"
fi

rclone listremotes | grep -qx 'gdrive:' || bad "No rclone remote named gdrive. See README step 3 (connect Drive)."
chmod 600 "$(rclone config file | tail -1)"
rclone mkdir "$DEST" || bad "Can't write to $DEST. Reconnect Drive (README step 3)."
rclone about gdrive: 2>/dev/null | grep -E 'Total|Free' | sed 's/^/  /'
ok "Drive connected; models go to $DEST"

mkdir -p ~/mirror/logs
cp mirror.py ~/mirror/
if [ -f ~/mirror/queue.json ] && ! cmp -s queue.json ~/mirror/queue.json; then
  cp ~/mirror/queue.json ~/mirror/queue.json.bak && warn "Replaced ~/mirror/queue.json (old copy: queue.json.bak)"
fi
cp queue.json ~/mirror/

python3 ~/mirror/mirror.py --dry-run | tail -n 3 || bad "Dry run failed: Hugging Face unreachable?"
ok "Dry run passed: every model in the queue resolves on Hugging Face"

# Earlier versions installed the same copier as "charon-hf-to-drive": retire it so 2 timers never copy at once.
if [ -f /etc/systemd/system/charon-hf-to-drive.timer ]; then
  sudo systemctl disable --now charon-hf-to-drive.timer >/dev/null 2>&1 || true
  sudo systemctl stop charon-hf-to-drive.service >/dev/null 2>&1 || true
  sudo rm -f /etc/systemd/system/charon-hf-to-drive.service /etc/systemd/system/charon-hf-to-drive.timer
  warn "Retired the old charon-hf-to-drive timer (same copier, old name); copying resumes under Hermes"
fi

sed "s#__USER__#$(whoami)#g; s#__HOME__#$HOME#g" systemd/hermes-hf-to-drive.service \
  | sudo tee /etc/systemd/system/hermes-hf-to-drive.service >/dev/null
sudo cp systemd/hermes-hf-to-drive.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now hermes-hf-to-drive.timer >/dev/null 2>&1
sudo systemctl start --no-block hermes-hf-to-drive.service
ok "Copying started. It runs every hour until every model is copied and verified."
printf '\n  Progress: rclone cat "%s/STATUS.md"\n  Logs:     tail -f ~/mirror/logs/$(date +%%Y-%%m-%%d).log\n\n' "$DEST"
