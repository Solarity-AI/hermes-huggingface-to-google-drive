# r/LocalLLaMA post (day 1, 09:00 Dallas time)

Flair: Resources

**Title (≤ 300 chars):**

I archive the biggest open-weight models straight into Google Drive with a free Google Cloud VM, nothing on my PC. Open-sourced it: Hermes

**Body:**

Big open models (500 GB to 1.5 TB each) get gated, pulled or silently updated, and my PC has nowhere near the disk. So I built a small copier that streams model files from Hugging Face directly into Google Drive.

How it works:

- A free-tier Google Cloud VM (e2-micro) runs rclone every hour.
- Files stream from `huggingface.co/<repo>/resolve/<commit>/` to Drive; nothing is written to the VM's disk.
- Each repo is pinned to 1 commit, and every large file's SHA-256 is checked against Hugging Face's hash.
- It stays under Drive's 750 GB/day upload limit (730 GB rolling budget) and resumes on its own.
- Drive access uses the `drive.file` scope, so it only sees the files it creates.

The default queue is 20 models, 9.5 TB: 10 frontier releases (Kimi-K3.1-Pro, Hy4, GLM-5.3, DeepSeek-V4.1-Flash, ...) and 10 community uncensored/abliterated fine-tunes (opt-in). That's about 14 days to copy everything, at $0 on the Google Cloud Free Trial.

Pick your own models on the page and download your queue: https://hermes.solarityai.com

Code (MIT): https://github.com/Solarity-AI/hermes-huggingface-to-google-drive

Setup takes about 20 minutes. Happy to answer questions, and PRs welcome.
