# What is proven

Each claim about Hermes, with its proof. The tests are in [`tests/test_resume.py`](https://github.com/Solarity-AI/hermes-huggingface-to-google-drive/blob/main/tests/test_resume.py), and `./start.sh --check` runs them on a fresh clone. They use made-up files and a pretend Drive, not a real Google account.

| Claim | Proof | State |
| --- | --- | --- |
| A stopped copy continues without copying a finished file again | `test_interrupted_3_part_transfer_resumes_without_repeating_verified_parts` | proven |
| A file whose SHA-256 is wrong is deleted and the model is not marked as verified | `test_mismatched_digest_hard_fails_and_deletes_corrupt_file` | proven |
| The planner shows 20 models with their sizes from Hugging Face | `python3 scripts/build-models.py --check`; a [weekly workflow](https://github.com/Solarity-AI/hermes-huggingface-to-google-drive/actions/workflows/refresh-models.yml) reads the sizes again | proven |
| Google Drive accepts 750 GB of uploads per account per day | [Google's upload limit page](https://support.google.com/a/answer/172541) | proven |
| The small VM and its 30 GB disk are in Google's free tier | [Google's free tier page](https://cloud.google.com/free/docs/free-cloud-features) | proven |
| It plans for 730 GB in 24 hours | `mirror.py`: `--budget-gb`, default 730, minus what the last 24 hours used (`used_last_24h`); with less than 5 GB left, the hourly run copies nothing | proven |
| All 20 models need about 14 days at 730 GB a day | arithmetic: 9,505 GB ÷ 730 GB, rounded up | proven |

## Not proven yet

| Claim | What is missing | State |
| --- | --- | --- |
| A day never passes 730 GB | Files that are already on their way are finished, and rclone reads the limit of a run in GiB, so a run can pass it. The README and the site call 730 GB a budget | not proven |
| A real copy reaches 730 GB in a day | The replay in the README shows the first 50 minutes of a real copy; no full day is published | not proven |
| All 20 models arrive complete on a real Drive | No finished `STATUS.md` with 20 verified models is published | not proven |
| A whole copy costs $0 | The prices come from Google's pages; no Google Cloud bill is published | not proven |
| How long the setup takes | Not measured, so the README and the site no longer name a time | not proven |
