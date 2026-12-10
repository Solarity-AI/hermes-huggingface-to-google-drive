# SPDX-FileCopyrightText: 2026 Solarity AI LLC <https://solarityai.com>
# SPDX-License-Identifier: LicenseRef-Solarity-AI-Use
# connect-drive.ps1 (Windows): connects rclone to your Google Drive through your own free sign-in app
# (a "Desktop app" OAuth client, README step 2). Your own client avoids rclone's shared one, which Google
# rate-limits ("Error 403: rate_limit_exceeded"). Creates the rclone remote "gdrive" with the drive.file scope,
# so rclone only ever sees the files it creates.
# Usage: powershell -ExecutionPolicy Bypass -File setup\connect-drive.ps1 [-ClientJson <path to client_secret_*.json>]
param([string]$ClientJson)
$ErrorActionPreference = 'Stop'
function Ok($t)  { Write-Host ""; Write-Host "  ✅ $t" -ForegroundColor Green }
function Bad($t) { Write-Host ""; Write-Host "  ❌ $t" -ForegroundColor Red; Write-Host ""; exit 1 }

Write-Host ""
Write-Host "  charon-hf-to-drive: connect Google Drive" -ForegroundColor Cyan

$R = (Get-Command rclone -ErrorAction SilentlyContinue).Source
if (-not $R) { $R = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\Rclone.Rclone*\*\rclone.exe" -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName }
if (-not $R) { Bad "rclone is not installed. Run: winget install Rclone.Rclone   then open a new PowerShell." }

if (-not $ClientJson) {
    # Newest Desktop app client file in Downloads ("installed" = Desktop app; "web" clients don't work here).
    $ClientJson = Get-ChildItem "$HOME\Downloads\client_secret_*.json" -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending |
        Where-Object { (Get-Content $_.FullName -Raw | ConvertFrom-Json).installed } | Select-Object -First 1 -ExpandProperty FullName
}
if (-not $ClientJson -or -not (Test-Path $ClientJson)) { Bad "No Desktop app client file found. Do README step 2 (Download JSON), or pass -ClientJson <path>." }
$c = (Get-Content $ClientJson -Raw | ConvertFrom-Json).installed
if (-not $c -or $c.client_id -notmatch '\.apps\.googleusercontent\.com$') { Bad "$ClientJson is not a Desktop app client (README step 2: Application type = Desktop app)." }
Ok "Using $(Split-Path $ClientJson -Leaf) (project $($c.project_id))"

& $R config delete gdrive 2>$null
Write-Host ""
Write-Host "  ⏳ Your browser opens: pick the Google account whose Drive gets the models, click Continue, then Allow." -ForegroundColor Cyan
& $R config create gdrive drive scope=drive.file client_id=$($c.client_id) client_secret=$($c.client_secret) | Out-Null

if (& $R config show gdrive | Select-String '^token') {
    Ok "Drive connected"
    & $R about gdrive: 2>&1 | Select-String 'Total|Free'
} else { Bad "No Drive key saved. Run this script again." }
Write-Host ""
