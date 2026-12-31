<p align="center"><a href="https://solarityai.com"><img src="docs/assets/solarity-ai-logo.png" alt="Solarity AI" height="44"></a></p>

# Hermes: Hugging Face → Google Drive

**Live demo:** https://hermes.solarityai.com

<!-- solarity-loc:start -->
![~2,000 lines of code](.github/badges/lines-of-code.svg)
<!-- solarity-loc:end -->

Copy big open-weight AI models from Hugging Face straight into your own Google Drive. Nothing is saved on your PC, and it runs on a free Google Cloud VM.

By [Solarity AI](https://solarityai.com). Free to use under the [Solarity AI Use License](#license).

**Plan your archive (pick models, see TB, days and the Drive plan you need): https://hermes.solarityai.com**

![Replay of the deploy script's real output, then STATUS.md 50 minutes later](docs/demo.gif)

## Try it with 1 command

```bash
./start.sh
```

On a fresh clone it tests the copier with made-up files, checks the model list and opens the planner at http://127.0.0.1:8000/. It needs only Python 3.9 or later: no Google account, and nothing is copied. For the real copy, follow [Setup](#setup).

[What is proven, and what is not](docs/what-is-proven.md): each claim with its test or source.

## In 1 minute

```mermaid
flowchart LR
  HF[Hugging Face<br/>model files] -- stream, no disk --> VM[Free Google Cloud VM<br/>e2-micro + rclone<br/>runs every hour]
  VM -- budget of 730 GB per day --> GD[Your Google Drive<br/>HF Model Archive/]
  PC[Your PC] -. one-time setup .-> VM
```

| What | Answer |
|---|---|
| What it copies | The 20 models in [queue.json](queue.json) (9.5 TB), or any repos you list |
| Where it goes | `HF Model Archive/` in your Google Drive |
| Your PC's disk used | 0 GB: files stream from Hugging Face to Drive |
| Speed | Drive's limit: 750 GB per Google account per day |
| Cost | $0 expected on the Google Cloud Free Trial, from Google's prices (see [Cost](#cost)); no bill is published yet |
| Your time | A one-time setup, then it runs on its own |

## How it works

1. **Queue:** [queue.json](queue.json) lists the Hugging Face repos to copy, each tagged `frontier` or `uncensored`.

2. **Pinning:** on first sight, each repo is pinned to its current commit, so a later model update can't mix files from 2 versions.

3. **Streaming copy:** `rclone` reads each file over HTTPS from `huggingface.co/<repo>/resolve/<commit>/` and uploads it to Drive in 64 MB chunks. Nothing is written to the VM's disk.

4. **Daily limit:** Google Drive accepts 750 GB of uploads per account per day. The copier counts what it uploaded in the last 24 hours and plans for 730 GB: an hourly run starts nothing new once that is used up. If Drive's own limit comes first, the copy stops and a later run continues.

5. **Verification:** after a repo finishes, every large file's SHA-256 on Drive is checked against the hash Hugging Face publishes. A mismatched file is deleted and copied again on the next run.

6. **Records:** each model folder gets `_source.json` (repo, commit, license, file list and hashes). The archive root gets `STATUS.md`, a progress table updated every run. The plan in GB is a queue estimate. Pinned bytes come from the exact revision and Drive bytes exclude the generated manifest. For completed models, Hermes checks paths, sizes and source SHA-256 values using Drive metadata once per day. A report refresh does not advance the last successful checksum time. Older state shows `unknown` until an observation exists. The transfer time records a measured increase in payload size. Reporting discrepancies do not trigger a re-copy.

| Piece | Runs on | Job |
|---|---|---|
| [mirror.py](mirror.py) | The VM | Queue, budget, copy, verify, status |
| [install.sh](install.sh) | The VM | Installs rclone and the hourly systemd timer |
| [setup/connect-drive.ps1](setup/connect-drive.ps1) / [.sh](setup/connect-drive.sh) | Your PC | Signs rclone in to your Drive |
| [setup/deploy-gcp.ps1](setup/deploy-gcp.ps1) / [.sh](setup/deploy-gcp.sh) | Your PC | Creates the VM, sends the files, starts copying |

## The models

Sizes were measured on Hugging Face on 2026-12-10. The `uncensored` group holds community fine-tunes with their refusal behavior removed ("abliterated" or "heretic"). Use them responsibly and follow each model's license.

| # | Hugging Face repo | Group | GB |
|---|---|---|---|
| 1 | [baidu/ERNIE-5.5-Flash-Preview](https://huggingface.co/baidu/ERNIE-5.5-Flash-Preview) | frontier | 165.9 |
| 2 | [deepseek-ai/DeepSeek-V4.1-Flash-1017](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017) | frontier | 510.3 |
| 3 | [moonshotai/Kimi-K3.1-Pro](https://huggingface.co/moonshotai/Kimi-K3.1-Pro) | frontier | 1,561.4 |
| 4 | [stepfun-ai/Step-5-Preview](https://huggingface.co/stepfun-ai/Step-5-Preview) | frontier | 650.3 |
| 5 | [Amazon-FMR/Ergo](https://huggingface.co/Amazon-FMR/Ergo) | frontier | 626.1 |
| 6 | [tencent/Hy4](https://huggingface.co/tencent/Hy4) | frontier | 1,548.9 |
| 7 | [inclusionAI/Ling-3.2-flash](https://huggingface.co/inclusionAI/Ling-3.2-flash) | frontier | 574.7 |
| 8 | [zai-org/GLM-5.3](https://huggingface.co/zai-org/GLM-5.3) | frontier | 755.7 |
| 9 | [thinkingmachines/Inkling-2-Small](https://huggingface.co/thinkingmachines/Inkling-2-Small) | frontier | 393.5 |
| 10 | [XiaomiMiMo/MiMo-V2.6-Pro-RL](https://huggingface.co/XiaomiMiMo/MiMo-V2.6-Pro-RL) | frontier | 573.5 |
| 11 | [OpenUncensored/Qwen4-35B-A3B-Uncensored](https://huggingface.co/OpenUncensored/Qwen4-35B-A3B-Uncensored) | uncensored | 113.7 |
| 12 | [HauhauCS/Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive](https://huggingface.co/HauhauCS/Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive) | uncensored | 247.4 |
| 13 | [huihui-ai/Huihui-Qwen3.8-27B-abliterated](https://huggingface.co/huihui-ai/Huihui-Qwen3.8-27B-abliterated) | uncensored | 55.6 |
| 14 | [dealignai/DeepSeek-V4.1-Flash-1017-UNCENSORED-FP8](https://huggingface.co/dealignai/DeepSeek-V4.1-Flash-1017-UNCENSORED-FP8) | uncensored | 510.3 |
| 15 | [OpenUncensored/Ergo-Uncensored](https://huggingface.co/OpenUncensored/Ergo-Uncensored) | uncensored | 626.1 |
| 16 | [Infatoshi/GLM-5.3-UNCENSORED-EXL3-3.0bpw](https://huggingface.co/Infatoshi/GLM-5.3-UNCENSORED-EXL3-3.0bpw) | uncensored | 292.8 |
| 17 | [OpenUncensored/Inkling-2-Mini-Uncensored](https://huggingface.co/OpenUncensored/Inkling-2-Mini-Uncensored) | uncensored | 20.2 |
| 18 | [HauhauCS/Gemma4-26B-A4B-QAT-Uncensored-HauhauCS-Balanced-MTP](https://huggingface.co/HauhauCS/Gemma4-26B-A4B-QAT-Uncensored-HauhauCS-Balanced-MTP) | uncensored | 18.2 |
| 19 | [chatrlabs/Qwen-Image-2.1-Uncensored-Omni-Quantized](https://huggingface.co/chatrlabs/Qwen-Image-2.1-Uncensored-Omni-Quantized) | uncensored | 93.2 |
| 20 | [ChrisColeTech/LTX-2.5-uncensored-v1.1-FP8](https://huggingface.co/ChrisColeTech/LTX-2.5-uncensored-v1.1-FP8) | uncensored | 166.9 |

Frontier: 7,360 GB, 11 days. Uncensored: 2,144 GB, 3 days. Together: 9,505 GB, 14 days (at 730 GB a day, rounded up).

**Check your free Drive space first.** All 20 need about 9.5 TB, which takes a 10 TB or larger Google One plan. With less space, delete lines from `queue.json` before step 4.

## Setup

You need a Google account with enough Drive space, and a Windows, macOS or Linux PC for the one-time setup.

### 1. Install 2 tools on your PC

| PC | Command |
|---|---|
| Windows | `winget install Rclone.Rclone` and `winget install Google.CloudSDK`, then open a new PowerShell |
| macOS | `brew install rclone google-cloud-sdk` |
| Linux | `curl https://rclone.org/install.sh \| sudo bash`, then the [Google Cloud CLI](https://cloud.google.com/sdk/docs/install) |

Then sign in and clone this repo:

```bash
gcloud auth login
git clone https://github.com/Solarity-AI/hermes-huggingface-to-google-drive.git
cd hermes-huggingface-to-google-drive
```

### 2. Create a Google Cloud project and your own sign-in app

rclone's built-in sign-in app is shared by every rclone user, and Google often blocks it with `Error 403: rate_limit_exceeded`. Your own app is free.

1. Create a project at https://console.cloud.google.com/projectcreate. Name it `hermes-hf-to-drive` and note its **Project ID**.

2. Start the free trial at https://console.cloud.google.com/freetrial. It needs a card but never charges it unless you click **Activate** to upgrade.

3. Open `https://console.cloud.google.com/auth/overview?project=<PROJECT_ID>` and click **Get Started**:
   - App name: `Hermes HF to Drive`
   - User support email: your Gmail
   - Audience: **External** (the only choice for personal Gmail)
   - Contact email: your Gmail
   - Tick **I agree to the Google API Services: User Data Policy**, then **Continue** and **Create**

4. Open `https://console.cloud.google.com/auth/audience?project=<PROJECT_ID>`. Under **Test users**, click **Add users**, add your Gmail and click **Save**.

5. Open `https://console.cloud.google.com/auth/clients/create?project=<PROJECT_ID>`. Set Application type to **Desktop app** and Name to `Hermes rclone`, click **Create**, then **Download JSON**. The file lands in Downloads as `client_secret_….json`.

6. Turn on the Drive API at `https://console.cloud.google.com/apis/library/drive.googleapis.com?project=<PROJECT_ID>` by clicking **Enable**.

> In **Testing** mode, Google ends the Drive sign-in after 7 days. Rerun steps 3 and 4 below once a week, or click **Publish app** on the Audience page if your account allows it.

### 3. Connect your Drive

The script finds the newest Desktop client file in Downloads. A browser opens: pick the Google account that should receive the models, click **Continue** on the "Google hasn't verified this app" page (it's your own app), then **Allow**.

```powershell
# Windows
powershell -ExecutionPolicy Bypass -File setup\connect-drive.ps1
```

```bash
# macOS / Linux
bash setup/connect-drive.sh
```

It prints `✅ Drive connected` and your Drive's total and free space.

### 4. Deploy and start copying

```powershell
# Windows
powershell -ExecutionPolicy Bypass -File setup\deploy-gcp.ps1 -Project <PROJECT_ID>
```

```bash
# macOS / Linux
bash setup/deploy-gcp.sh <PROJECT_ID>
```

This creates the free VM `hermes-hf-to-drive` (e2-micro, us-central1-a), copies the files and your Drive key to it, runs a dry run, and starts the hourly timer. It ends with `✅ Copying started`.

### Check progress

```bash
rclone cat "gdrive:HF Model Archive/STATUS.md"
```

## Cost

| Item | Price |
|---|---|
| e2-micro VM + 30 GB standard disk in us-west1, us-central1 or us-east1 | Free tier: $0 |
| Download from Hugging Face (ingress) | $0 |
| Upload from the VM to Google Drive | $0 (traffic to Google services) |
| The VM's external IPv4 address | $0.005 per hour (about $3.60 a month), paid by the Free Trial credit |

The Free Trial lasts 90 days with $300 of credit and ends on its own; nothing is charged unless you click **Activate**. At 730 GB a day, all 20 models would take about 14 days.

Prefer your own hardware? Run step 3 with `connect-drive.sh` on any always-on Linux machine, then run `bash install.sh` there. Your home upload speed then sets the pace instead of Drive's daily limit.

## Choose your own models

Edit [queue.json](queue.json). Each entry is `{"repo": "<owner>/<name>", "gb": <size>, "group": "<label>"}`; `gb` only feeds the progress table. Then rerun step 4 (it's safe to rerun).

- **Only 1 group:** add `--group frontier` (or `uncensored`) after `mirror.py` in the `ExecStart` line of [systemd/hermes-hf-to-drive.service](systemd/hermes-hf-to-drive.service).
- **Gated models** (e.g. Llama): accept the terms on the model's Hugging Face page, then put a [read token](https://huggingface.co/settings/tokens) in `~/mirror/hf-token.txt` on the VM.
- **Another Drive folder:** set `HERMES_DEST=gdrive:<folder>` in the service file.

## Troubleshooting

| Message | Fix |
|---|---|
| `Error 403: rate_limit_exceeded` while signing in | You used rclone's shared app: do setup step 2, then step 3 again |
| `access_denied` while signing in | Add your Gmail as a test user (step 2, item 4) |
| `No code returned by remote server` | You clicked **Back to safety**: run step 3 again and click **Continue** |
| `STATUS.md` says "Daily Drive limit reached" | Normal: it resumes on its own within 24 h |
| Copying stopped after about 7 days | The Testing-mode sign-in expired: rerun steps 3 and 4 |

## Reference for contributors and AI agents

**Files on the VM:** `~/mirror/mirror.py`, `~/mirror/queue.json`, `~/mirror/state.json` (pinned commits, per-model status, the 48 h upload ledger), `~/mirror/lists/<owner>__<repo>.txt` (rclone `--files-from` lists), `~/mirror/logs/YYYY-MM-DD.log`, optional `~/mirror/hf-token.txt`.

**Timer:** `hermes-hf-to-drive.timer` runs `hermes-hf-to-drive.service` hourly (`Persistent=true`). The service is a oneshot wrapped in `flock -n /tmp/hermes-hf-to-drive.lock`, so runs never overlap.

**mirror.py flags:**

| Flag | Default | Meaning |
|---|---|---|
| `--budget-gb` | 730 | Rolling 24 h upload budget |
| `--method` | `http` | `http` = `rclone copy :http: --files-from --no-traverse` (4 parallel); `copyurl` = 1 file at a time |
| `--group` | none | Copy only queue entries with this group |
| `--pilot <repo>` | none | Copy the small files + first large file of 1 repo, verify, exit |
| `--dry-run` | off | Resolve and pin every repo, print the plan, copy nothing |
| `--hold-after-gb` | 0 (off) | Pause for good after this lifetime total |

**Exit handling:** rclone exit 8 (`--max-transfer` hit) means the day's budget is used. Exit 7 with Drive's upload-limit error blocks runs for 1 h. Any other non-zero exit is logged in `STATUS.md` and retried next hour.

**Hugging Face API used:** `GET https://huggingface.co/api/models/<repo>/revision/<rev>?blobs=true` (`sha`, `siblings[].rfilename`, `.size`, `.lfs.sha256`, `cardData.license`).

**Verification:** `rclone hashsum sha256 <dest>` (Drive stores SHA-256; falls back to `--download`) compared with `lfs.sha256`; a repo is `verified` when every LFS hash matches and the bytes on Drive cover the manifest.

**Checks before a PR:** `python3 -m py_compile mirror.py`, `bash -n install.sh setup/*.sh`, and a PowerShell parse of `setup/*.ps1`.

**Website (`docs/`, served by GitHub Pages at https://hermes.solarityai.com):** `index.html` + `style.css` + `planner.js` (vanilla JS), model data in `models.js` / `models.json` from `python3 scripts/build-models.py`, refreshed every Monday by the [Refresh model data](.github/workflows/refresh-models.yml) workflow (it opens and merges a pull request; rerun it from the Actions tab after editing `queue.json`), share image `og.png` rendered from `design/og.html`, demo clip from `python3 scripts/make-demo.py`, ready-to-post launch texts in `docs/launch/`. Design tokens and rules: [DESIGN.md](DESIGN.md). Every planner state opens with `?state=typical|empty|sparse|dense|loading|error|long|success`.

## License

Free to download and use, personally or inside your organization, under the [Solarity AI Use License](LICENSE). Selling, redistributing or publishing modified versions needs written permission from Solarity AI LLC.

The models it copies are not part of this repository: each keeps its own license, set by its owner on Hugging Face.

---
Made by [Solarity AI](https://solarityai.com) · Always Better.
© 2026 Solarity AI LLC. Solarity AI™ and the Solarity AI logo are trademarks of Solarity AI LLC. Free to use under the [Solarity AI Use License](LICENSE); see [TRADEMARKS.md](TRADEMARKS.md).
