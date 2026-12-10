# Show HN (day 2, 08:00 Dallas time)

**Title (≤ 80 chars):**

Show HN: Hermes – stream Hugging Face models into Google Drive, no local disk

**URL:** https://github.com/Solarity-AI/hermes-huggingface-to-google-drive

**First comment (post right after submitting):**

Hi HN, I built this because I wanted a private copy of big open-weight models (some are 1.5 TB) and had neither the disk nor the bandwidth at home.

Hermes is about 271 lines of stdlib Python around rclone. A free-tier e2-micro VM runs it hourly:

- `rclone copy :http: --files-from --no-traverse` streams files from `huggingface.co/<repo>/resolve/<commit>/` to Drive in 64 MB chunks; nothing touches the VM disk.
- Each repo is pinned to the commit seen first, so an upstream update can't mix versions.
- A rolling 24 h ledger keeps uploads under Drive's 750 GB/day cap, so the account never hits the lockout; `--drive-stop-on-upload-limit` is the backstop.
- After each repo, Drive's stored SHA-256 for every LFS file is compared with Hugging Face's `lfs.sha256`.
- Drive auth uses your own OAuth Desktop client with the `drive.file` scope. rclone's shared client hits Google's sign-in rate limit (`Error 403: rate_limit_exceeded`) a lot now.

Costs: the e2-micro and its disk are free tier, ingress is free and traffic to Google services is free. The one cost is the external IPv4 at $0.005/h, which the Free Trial credit covers.

The landing page has a small planner that turns a model selection into TB, days and the Drive plan needed: https://hermes.solarityai.com

Things I'd like feedback on: better verification for non-LFS files, and whether a Colab or Cloud Shell variant would be worth it.
