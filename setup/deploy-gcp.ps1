# SPDX-FileCopyrightText: 2026 Solarity AI LLC <https://solarityai.com>
# SPDX-License-Identifier: LicenseRef-Solarity-AI-Use
# deploy-gcp.ps1 (Windows): creates the free Google Cloud VM (e2-micro, us-central1) if it doesn't exist,
# copies this repo and your rclone "gdrive" remote to it, then runs install.sh there to start hourly copying.
# Needs: Google Cloud CLI (signed in), rclone with the "gdrive" remote from setup\connect-drive.ps1.
# Usage: powershell -ExecutionPolicy Bypass -File setup\deploy-gcp.ps1 -Project <PROJECT_ID> [-Zone us-central1-a] [-Vm charon-hf-to-drive]
param([Parameter(Mandatory = $true)][string]$Project, [string]$Zone = 'us-central1-a', [string]$Vm = 'charon-hf-to-drive')
$ErrorActionPreference = 'Continue'   # gcloud writes progress to stderr; failures are checked by exit code
function Ok($t)  { Write-Host ""; Write-Host "  ✅ $t" -ForegroundColor Green }
function Bad($t) { Write-Host ""; Write-Host "  ❌ $t" -ForegroundColor Red; Write-Host ""; exit 1 }
function G { & gcloud @args --project $Project --quiet; if ($LASTEXITCODE -ne 0) { Bad "gcloud $($args[0..2] -join ' ') failed (exit $LASTEXITCODE)" } }
$repo = Split-Path $PSScriptRoot -Parent

if (-not (Get-Command gcloud -ErrorAction SilentlyContinue)) { Bad "Google Cloud CLI is not installed (README step 1)." }
$R = (Get-Command rclone -ErrorAction SilentlyContinue).Source
if (-not $R) { $R = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\Rclone.Rclone*\*\rclone.exe" -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName }
if (-not $R) { Bad "rclone is not installed (README step 1)." }
$conf = & $R config show gdrive 2>$null
if (-not ($conf | Select-String '^token')) { Bad "Drive isn't connected yet: run setup\connect-drive.ps1 first." }

Write-Host ""
Write-Host "  charon-hf-to-drive: deploy to Google Cloud project $Project" -ForegroundColor Cyan
G services enable compute.googleapis.com | Out-Null
& gcloud compute instances describe $Vm --zone $Zone --project $Project --format="value(status)" 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) {
    # Free tier: 1 e2-micro in us-west1, us-central1 or us-east1 with a 30 GB standard disk.
    G compute instances create $Vm --zone $Zone --machine-type e2-micro --image-family debian-12 --image-project debian-cloud --boot-disk-size 30GB --boot-disk-type pd-standard | Out-Null
    Ok "Created VM $Vm in $Zone"
} else { Ok "VM $Vm already exists" }

foreach ($i in 1..20) { & gcloud compute ssh $Vm --zone $Zone --project $Project --quiet --command true 2>$null | Out-Null; if ($LASTEXITCODE -eq 0) { break }; Start-Sleep 10 }
G compute ssh $Vm --zone $Zone --command "mkdir -p ~/charon/systemd ~/.config/rclone" | Out-Null

$tmp = Join-Path $env:TEMP "charon-rclone.conf"
[IO.File]::WriteAllText($tmp, (($conf | Where-Object { $_ -ne '' }) -join "`n") + "`n")
try {
    G compute scp "$repo\mirror.py" "$repo\queue.json" "$repo\install.sh" "${Vm}:charon/" --zone $Zone | Out-Null
    G compute scp "$repo\systemd\charon-hf-to-drive.service" "$repo\systemd\charon-hf-to-drive.timer" "${Vm}:charon/systemd/" --zone $Zone | Out-Null
    G compute scp $tmp "${Vm}:.config/rclone/rclone.conf" --zone $Zone | Out-Null
} finally { Remove-Item $tmp -Force -ErrorAction SilentlyContinue }
Ok "Copied the copier and your Drive key to the VM"

# install.sh came from Windows: strip CR line endings before running it.
G compute ssh $Vm --zone $Zone --command "sed -i 's/\r$//' ~/charon/install.sh ~/charon/systemd/*; bash ~/charon/install.sh"
