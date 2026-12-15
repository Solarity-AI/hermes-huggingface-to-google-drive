#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Solarity AI LLC <https://solarityai.com>
# SPDX-License-Identifier: LicenseRef-Solarity-AI-Use
"""build-models.py: refresh docs/models.json and docs/models.js (the landing page's model data) from queue.json and the Hugging Face API.

For each repo in queue.json it reads https://huggingface.co/api/models/<repo>?blobs=true and records the size
(sum of all files), likes, downloads (last 30 days), license, task and creation date.
Usage:
  python3 scripts/build-models.py          # fetch from Hugging Face and write docs/models.json + docs/models.js
  python3 scripts/build-models.py --check  # validate docs/models.json and docs/models.js against queue.json
"""
import argparse
import json
import pathlib
import re
import sys
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
UA = {"User-Agent": "hermes-huggingface-to-google-drive/1.0 (+https://github.com/Solarity-AI/hermes-huggingface-to-google-drive)"}
JS_PREFIX = "window.HERMES_MODELS = "
JS_SUFFIX = ";\n"


def utc_today():
    return time.strftime("%Y-%m-%d", time.gmtime())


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


def validate_outputs(root=ROOT):
    """Return a list of validation problems for docs/models.json and docs/models.js against queue.json."""
    problems = []
    queue_path = root / "queue.json"
    json_path = root / "docs" / "models.json"
    js_path = root / "docs" / "models.js"

    try:
        queue = json.loads(queue_path.read_text(encoding="utf-8"))
    except Exception as e:
        return [f"could not read queue.json: {e}"]

    try:
        doc = json.loads(json_path.read_text(encoding="utf-8"))
    except Exception as e:
        return [f"could not read docs/models.json: {e}"]

    updated = doc.get("updated")
    if not isinstance(updated, str) or not re.match(r"^\d{4}-\d{2}-\d{2}$", updated):
        problems.append(f"docs/models.json updated date is invalid: {updated!r}")

    models = doc.get("models")
    if not isinstance(models, list):
        problems.append("docs/models.json models field is not a list")
        return problems

    if len(models) != len(queue):
        problems.append(f"{len(models)} models in models.json, {len(queue)} in queue.json")
    else:
        want_repos = [e["repo"] for e in queue]
        got_repos = [m.get("repo") for m in models]
        if got_repos != want_repos:
            problems.append("docs/models.json repos do not match queue.json order")

    for m in models:
        gb = m.get("gb")
        if not isinstance(gb, (int, float)) or isinstance(gb, bool) or not gb > 0:
            problems.append(f"{m.get('repo')}: size {gb} GB")

    if not js_path.exists():
        problems.append("docs/models.js is missing")
    else:
        raw_js = js_path.read_text(encoding="utf-8")
        if not (raw_js.startswith(JS_PREFIX) and raw_js.endswith(JS_SUFFIX)):
            problems.append("docs/models.js wrapper does not match window.HERMES_MODELS = ...;")
        else:
            try:
                js_doc = json.loads(raw_js[len(JS_PREFIX):-len(JS_SUFFIX)])
            except Exception as e:
                problems.append(f"docs/models.js JSON is invalid: {e}")
            else:
                if js_doc != doc:
                    problems.append("docs/models.js does not match docs/models.json")

    return problems


def main(argv=None):
    ap = argparse.ArgumentParser(description="Refresh or validate Hermes model data files.")
    ap.add_argument("--check", action="store_true", help="validate docs/models.json and docs/models.js without fetching")
    args = ap.parse_args(argv)

    if args.check:
        problems = validate_outputs(ROOT)
        if problems:
            print("::error::Model data looks wrong, nothing published: " + "; ".join(problems))
            return 1
        doc = json.loads((ROOT / "docs" / "models.json").read_text(encoding="utf-8"))
        models = doc["models"]
        print(f"OK: {len(models)} models, {sum(m['gb'] for m in models):,.1f} GB, updated {doc['updated']}")
        return 0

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
    doc = {"updated": utc_today(), "drive_gb_per_day": 730, "models": out}
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "models.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    # models.js: the same data for the page; a <script> tag also works from file:// where fetch() does not.
    (ROOT / "docs" / "models.js").write_text(JS_PREFIX + json.dumps(doc, indent=1) + JS_SUFFIX, encoding="utf-8")
    print(f"wrote docs/models.json: {len(out)} models, {sum(m['gb'] for m in out):,.1f} GB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
