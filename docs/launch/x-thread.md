# X thread (day 1, 10:00 Dallas time)

Attach `docs/og.png` to post 1 and `docs/demo.gif` to post 3.

**1/5 (≤ 280 chars)**
I copy 9.5 TB of open AI models into my Google Drive.

Free. Nothing on my PC. Every file checked by SHA-256.

Open-sourced it today: Hermes 🧵

https://hermes.solarityai.com

**2/5**
How: a free Google Cloud VM streams each file from Hugging Face straight to Drive with rclone.

No disk in between. It runs every hour and stays under Drive's 750 GB/day limit, so it never gets locked out.

**3/5**
Setup is 4 steps, about 20 min:

1. Install rclone + gcloud
2. Make your own Google sign-in app (3 min)
3. Connect Drive
4. Deploy

Then it copies on its own for days.

**4/5**
Pick your models on the page: it shows the TB, the days, and the Drive plan you need, then gives you the queue file.

Default: 10 frontier releases + 10 uncensored fine-tunes (opt-in).

**5/5**
MIT licensed, by Solarity AI.

Code: https://github.com/Solarity-AI/hermes-huggingface-to-google-drive

Stars and PRs welcome.
