#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Solarity AI LLC <https://solarityai.com>
# SPDX-License-Identifier: LicenseRef-Solarity-AI-Use
"""build-models.py: refresh docs/models.json and docs/models.js (the landing page's model data) from queue.json and the Hugging Face API.

For each repo in queue.json it reads https://huggingface.co/api/models/<repo>?blobs=true and records the size
(sum of all files), likes, downloads (last 30 days), license, task and creation date.
Usage: python3 scripts/build-models.py        (run from anywhere; stdlib only)
"""
import json
import pathlib
import sys
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
UA = {"User-Agent": "hermes-huggingface-to-google-drive/1.0 (+https://github.com/Solarity-AI/hermes-huggingface-to-google-drive)"}


def get(url, tries=6):
    last = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # Hugging Face resets connections now and then; back off and retry
            last = e
            time.sleep(2 ** i)
    raise RuntimeError(f"GET {url} failed: {last}")


def main():
    queue = json.loads((ROOT / "queue.json").read_text(encoding="utf-8"))
    out = []
    for e in queue:
        d = get(f"https://huggingface.co/api/models/{e['repo']}?blobs=true")
        size = sum((s.get("size") or 0) for s in d.get("siblings", []))
        out.append({
            "repo": e["repo"],
            "group": e.get("group", "other"),
            "gb": round(size / 1e9, 1),
            "likes": d.get("likes", 0),
            "downloads": d.get("downloads", 0),
            "license": (d.get("cardData") or {}).get("license") or "unknown",
            "task": d.get("pipeline_tag") or "",
            "created": (d.get("createdAt") or "")[:10],
            "url": f"https://huggingface.co/{e['repo']}",
        })
        print(f"{out[-1]['gb']:8.1f} GB  {e['repo']}")
    doc = {"updated": time.strftime("%Y-%m-%d"), "drive_gb_per_day": 730, "models": out}
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "models.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    # models.js: the same data for the page; a <script> tag also works from file:// where fetch() does not.
    (ROOT / "docs" / "models.js").write_text("window.HERMES_MODELS = " + json.dumps(doc, indent=1) + ";\n", encoding="utf-8")
    print(f"wrote docs/models.json: {len(out)} models, {sum(m['gb'] for m in out):,.1f} GB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
