# Design brief: Hermes landing page + archive planner

Product: **Hermes** (repo `Solarity-AI/hermes-huggingface-to-google-drive`), an open-source MIT tool by Solarity AI that copies big open-weight AI models from Hugging Face straight into the user's own Google Drive, running on a free Google Cloud VM. Nothing is stored on the user's PC. Live address will be `https://hermes.solarityai.com` (static GitHub Pages, 1 page).

## User and moment

- Who: AI hobbyists, local-LLM people (r/LocalLLaMA), ML engineers and researchers who want a private copy of big open models (100 GB–1.5 TB each) before they are pulled, gated or changed. Comfortable with a terminal; not all have a Linux server.
- Moment: they tapped a link in a social post (X, LinkedIn, Reddit, Hacker News), often on a phone, and decide in about 5 seconds whether this is real and worth 20 minutes.

## Decision the page helps them make

"Can I archive the models I care about into my Drive for $0, how many TB and days will it take, and does my Drive plan fit?"

## Evidence they need

1. How it works in 1 glance: Hugging Face → free VM (rclone, hourly) → your Google Drive. No local disk.
2. Real numbers: 20 curated models, 9,504.7 GB total, Drive accepts 730 GB/day of copies → about 14 days; $0 on the Google Cloud Free Trial.
3. The model list with real sizes, likes and licenses (from `docs/models.json`, measured 2026-12-10).
4. That it's open source and inspectable (GitHub link, MIT, by Solarity AI).

## Primary action and what follows

- Primary: **Plan my archive** → tick models → see total TB, days at 730 GB/day, and the smallest Google One plan that fits (2, 5, 10, 20, 30 TB with 5% headroom) → **Download queue.json**.
- Then: **Set up in 4 steps** (install rclone + gcloud, create your own Google sign-in app, connect Drive, deploy) → GitHub repo.
- Secondary: **View on GitHub** / star.

## Hardest screen

The first screen + the archive planner (one page). It must hold 20 rows with long repo names (e.g. `HauhauCS/Gemma4-26B-A4B-QAT-Uncensored-HauhauCS-Balanced-MTP`), 2 groups (`frontier` open by default; `uncensored` collapsed and opt-in, with a 1-line note: community fine-tunes with refusals removed; follow each license), a live totals summary, search, sort (size, likes, name), a count ("8 of 20 selected"), selection kept in the address (`?m=1,2,5`).

## Page sections in order

1. Hero: promise + real numbers + "Plan my archive" + "View on GitHub".
2. How it works: HF → VM → Drive diagram with 3 short facts (streamed, verified by SHA-256, resumes hourly under Drive's 750 GB/day limit).
3. Archive planner (the showpiece).
4. Setup in 4 steps (collapsible, copyable commands).
5. Cost table: VM + disk free tier $0; Hugging Face download $0; upload to Drive $0; external IPv4 $0.005/h paid by the Free Trial credit.
6. FAQ (collapsed): Is it safe? (scope `drive.file`: it only sees files it created) · Does it use my PC's disk? (no) · What does "uncensored" mean? · What if my Drive is smaller? · Gated models? (HF token).
7. Footer: By Solarity AI · MIT · GitHub.

## Fixture states (`?state=<name>`)

- `typical` (default): the 10 frontier models selected.
- `empty`: nothing selected → totals show "Pick models to see TB, days and the Drive plan you need", download disabled.
- `sparse`: 1 small model selected (`OpenUncensored/Inkling-2-Mini-Uncensored`, 20.2 GB, uncensored group expanded).
- `dense`: all 20 selected (9,504.7 GB, 14 days, needs the 10 TB plan... 9.98 TB with headroom → 10 TB).
- `loading`: model data loading (skeleton rows with final geometry).
- `error`: model data failed to load → message + "Retry" + link to queue.json on GitHub.
- `long`: search filtered to "Uncensored-HauhauCS" to show long names wrapping.
- `success`: after download → "queue.json downloaded: 10 models, 7,360 GB. Next: setup step 1".

## Brand and constraints

- Brand: Solarity AI. No existing logo use required on this page beyond the text mark "Solarity AI". Never pink or magenta.
- Not the AI look: no purple-to-blue gradients, no sparkle/emoji icons in controls, no "Unlock/Seamless/Supercharge", no centered hero + 3 equal feature cards.
- Allowed nods: Hugging Face yellow (#FFD21E) and Google Drive blue (#1A73E8) as identity hints for the 2 ends of the flow; they are third-party brand colors, so use them only to label those ends, not as Hermes' brand.
- Hermes = the messenger god: the idea of carrying/ferrying between two places. No mascots, no Greek clichés (columns, laurels).
- Views: 360×780, 1536×960, 2560×1440. At 2560 px widen the planner (e.g. totals panel beside the list), never the prose; cards keep their own height (owner taste).
- No keyboard shortcuts. Fonts from Google Fonts are fine.
