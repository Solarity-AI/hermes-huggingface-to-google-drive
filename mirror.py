#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Solarity AI LLC <https://solarityai.com>
# SPDX-License-Identifier: LicenseRef-Solarity-AI-Use
"""Hermes (hermes-huggingface-to-google-drive): stream Hugging Face model repos into Google Drive with rclone.

No model data touches local disk: rclone streams each file from Hugging Face to Drive.
Keeps uploads under a rolling 24 h budget (Drive allows 750 GB per user per day),
pins every repo to one commit, and verifies every LFS file by SHA-256.
Runs hourly from a systemd timer; each run does what the budget allows and exits.
"""
import argparse
import json
import os
import pathlib
import subprocess
import sys
import time
import urllib.request

HOME = pathlib.Path.home() / "mirror"
QUEUE = HOME / "queue.json"
STATE = HOME / "state.json"
LISTS = HOME / "lists"
LOGS = HOME / "logs"
ROOT = os.environ.get("HERMES_DEST", "gdrive:HF Model Archive")  # rclone remote:folder
GB = 10**9
_tok_file = HOME / "hf-token.txt"
HF_TOKEN = os.environ.get("HF_TOKEN") or (_tok_file.read_text().strip() if _tok_file.exists() else "")
UA = {"User-Agent": "hermes-hf-to-drive/1.0"}
if HF_TOKEN:  # only needed for gated repos (accept their terms on the model page first)
    UA["Authorization"] = f"Bearer {HF_TOKEN}"


def log(msg):
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    print(f"{stamp} {msg}", flush=True)


def http_json(url, tries=6):
    last = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # network resets happen; back off and retry
            last = e
            time.sleep(2 ** (i + 1))
    raise RuntimeError(f"GET {url} failed: {last}")


def rclone(args, check=False, capture=True):
    p = subprocess.run(["rclone"] + args, capture_output=capture, text=True)
    if check and p.returncode != 0:
        raise RuntimeError(f"rclone {' '.join(args[:2])} failed ({p.returncode}): {p.stderr[-500:]}")
    return p


def load(path, default):
    return json.loads(path.read_text()) if path.exists() else default


def save_state(state):
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=1))
    tmp.replace(STATE)


def drive_bytes(dest):
    p = rclone(["size", "--json", dest])
    if p.returncode != 0:
        return 0
    return json.loads(p.stdout).get("bytes", 0)


def used_last_24h(state):
    cutoff = time.time() - 24 * 3600
    return sum(b for t, b in state["ledger"] if t >= cutoff)


def manifest(entry, state):
    repo = entry["repo"]
    m = state["models"].setdefault(repo, {"status": "queued", "sha": None})
    rev = m["sha"] or "main"
    info = http_json(f"https://huggingface.co/api/models/{repo}/revision/{rev}?blobs=true")
    m["sha"] = info["sha"]
    excl = tuple(entry.get("exclude_prefixes") or ())
    files = []
    for s in info.get("siblings", []):
        name = s["rfilename"]
        if excl and name.startswith(excl):
            continue
        files.append({"path": name, "size": s.get("size") or 0,
                      "sha256": (s.get("lfs") or {}).get("sha256")})
    lic = (info.get("cardData") or {}).get("license")
    return m, files, lic


def verify(dest, files):
    """Return list of LFS files whose Drive SHA-256 does not match Hugging Face's."""
    p = rclone(["hashsum", "sha256", dest])
    if p.returncode != 0 or not p.stdout.strip():
        p = rclone(["hashsum", "sha256", "--download", dest])
    got = {}
    for line in p.stdout.splitlines():
        parts = line.split(None, 1)
        if len(parts) == 2:
            got[parts[1].strip()] = parts[0].strip().lower()
    return [f["path"] for f in files if f["sha256"] and got.get(f["path"]) != f["sha256"]]


def copy_repo(entry, m, files, budget_left, method, pilot):
    repo, sha = entry["repo"], m["sha"]
    slug = repo.replace("/", "__")
    dest = f"{ROOT}/{slug}"
    if pilot:
        small = [f for f in files if not f["sha256"]]
        big = [f for f in files if f["sha256"]][:1]
        files = small + big
    LISTS.mkdir(parents=True, exist_ok=True)
    lst = LISTS / f"{slug}.txt"
    lst.write_text("\n".join(f["path"] for f in files) + "\n")
    base = f"https://huggingface.co/{repo}/resolve/{sha}/"
    logfile = LOGS / f"{time.strftime('%Y-%m-%d')}.log"
    cap = max(1, int(budget_left / GB))
    if method == "http":
        # --no-traverse: HF serves no directory listing, so without it rclone fails with "directory not found" (exit 3).
        args = ["copy", ":http:", dest, "--http-url", base, "--files-from", str(lst), "--no-traverse",
                "--size-only", "--transfers", "4", "--checkers", "4", "--drive-chunk-size", "64M",
                "--max-transfer", f"{cap}G", "--cutoff-mode", "soft", "--drive-stop-on-upload-limit",
                "--retries", "5", "--low-level-retries", "20", "--stats", "10m", "--stats-one-line",
                "--log-level", "INFO", "--log-file", str(logfile)]
        if HF_TOKEN:
            args += ["--http-headers", f"Authorization,Bearer {HF_TOKEN}"]
        return rclone(args).returncode, dest, files
    # copyurl fallback: one file at a time, skip files already at full size
    present = {}
    p = rclone(["lsjson", "-R", "--files-only", dest])
    if p.returncode == 0:
        present = {o["Path"]: o["Size"] for o in json.loads(p.stdout or "[]")}
    sent = 0
    for f in files:
        if present.get(f["path"]) == f["size"]:
            continue
        if sent >= budget_left:
            return 8, dest, files
        rc = rclone(["copyurl", base + f["path"], f"{dest}/{f['path']}", "--drive-chunk-size", "64M",
                     "--drive-stop-on-upload-limit", "--retries", "5", "--low-level-retries", "20",
                     "--log-level", "INFO", "--log-file", str(logfile)]
                    + (["--header", f"Authorization: Bearer {HF_TOKEN}"] if HF_TOKEN else [])).returncode
        if rc != 0:
            return rc, dest, files
        sent += f["size"]
    return 0, dest, files


def payload_report(dest, files):
    """Read Drive metadata only. Keep reporting independent of copy and repair decisions."""
    expected = {f["path"]: f for f in files}
    report = {"expected": sum(f["size"] for f in files), "result": "unavailable"}
    if len(expected) != len(files) or not files or "_source.json" in expected:
        return report
    try:
        p = rclone(["lsjson", "-R", "--files-only", "--hash", "--hash-type", "sha256", dest])
        if p.returncode:
            return report
        listing = json.loads(p.stdout)
        if not isinstance(listing, list):
            return report
        items = [o for o in listing if o["Path"] != "_source.json"]
        actual = {o["Path"]: o for o in items}
        if len(items) != len(actual) or any(type(o["Size"]) is not int or o["Size"] < 0 for o in items):
            return report
        report["actual"] = sum(o["Size"] for o in items)
        report["observed_at"] = time.time()
        if set(actual) != set(expected) or any(actual[k]["Size"] != f["size"] for k, f in expected.items()):
            report["result"] = "check paths or sizes"
            return report
        count = 0
        for k, f in expected.items():
            if f["sha256"]:
                values = actual[k].get("Hashes") or {}
                digest = values.get("sha256") or values.get("SHA-256")
                if not digest:
                    report["result"] = "checksum unavailable"
                    return report
                if digest.lower() != f["sha256"].lower():
                    report["result"] = "check checksum"
                    return report
                count += 1
        report["result"] = f"matched ({count} SHA-256)" if count else "sizes only"
        if count:
            report["checked_at"] = report["observed_at"]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        # A failed listing must never turn into a zero-byte reading or trigger a re-copy.
        return report
    return report


def refresh_report(m, dest, files):
    report = payload_report(dest, files)
    report["sha"] = m["sha"]
    old = m.get("report", {})
    if old.get("sha") == m["sha"] and old.get("checked_at") and "checked_at" not in report:
        report["checked_at"] = old["checked_at"]
    m["report"] = report


def status_time(value):
    return time.strftime("%Y-%m-%d %H:%M %Z", time.localtime(value)) if value is not None else "unknown"


def write_status(queue, state, note):
    rows = ["| # | Model | Copier | Plan (GB) | Pinned bytes | Drive bytes | Comparison | Observed | Last transfer observed | Last SHA-256 match |",
            "|---|---|---|---:|---:|---:|---|---|---|---|"]
    for i, e in enumerate(queue, 1):
        m = state["models"].get(e["repo"], {})
        st = m.get("status", "queued")
        r = m.get("report", {})
        if r.get("sha") != m.get("sha"):
            r = {}
        rows.append(f"| {i} | {e['repo']} | {st} | {e.get('gb', 'unknown')} | "
                    f"{r.get('expected', 'unknown')} | {r.get('actual', 'unknown')} | "
                    f"{r.get('result', 'unchecked')} | {status_time(r.get('observed_at'))} | "
                    f"{status_time(m.get('transferred_at'))} | {status_time(r.get('checked_at'))} |")
    body = (f"# HF Model Archive status\n\nUpdated {status_time(time.time())}\n\n"
            f"Uploaded in the last 24 h: {used_last_24h(state)/GB:,.0f} GB\n\n{note}\n\n"
            "Plan is an estimate. Pinned and Drive bytes exclude the generated _source.json. "
            "Copier records the last transfer state. Comparison checks paths, sizes and available source hashes. "
            "Unknown means no measurement was recorded.\n\n" + "\n".join(rows) + "\n")
    subprocess.run(["rclone", "rcat", f"{ROOT}/STATUS.md"], input=body, text=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget-gb", type=float, default=730)
    ap.add_argument("--hold-after-gb", type=float, default=0, help="pause for good after this lifetime total (0 = off)")
    ap.add_argument("--group", help="copy only queue entries with this group (e.g. frontier, uncensored)")
    ap.add_argument("--method", choices=["http", "copyurl"], default="http")
    ap.add_argument("--pilot", help="repo: copy small files + first LFS file only")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    LOGS.mkdir(parents=True, exist_ok=True)
    queue = load(QUEUE, [])
    if a.group:
        queue = [e for e in queue if e.get("group") == a.group]
    state = load(STATE, {"models": {}, "ledger": [], "blocked_until": 0, "lifetime_bytes": 0})
    state["ledger"] = [x for x in state["ledger"] if x[0] >= time.time() - 48 * 3600]

    if a.pilot:
        queue = [e for e in load(QUEUE, []) if e["repo"] == a.pilot] or [{"repo": a.pilot}]
        budget = 30 * GB
    else:
        if time.time() < state.get("blocked_until", 0):
            log("Drive upload limit hit recently; waiting for the next hourly run")
            return 0
        if a.hold_after_gb and state.get("lifetime_bytes", 0) >= a.hold_after_gb * GB:
            log("holding: lifetime total reached --hold-after-gb")
            write_status(queue, state, "⏸ Paused: --hold-after-gb reached.")
            return 0
        budget = a.budget_gb * GB - used_last_24h(state)
        if budget < 5 * GB:
            log(f"24 h budget used ({used_last_24h(state)/GB:.0f} GB); next hourly run will continue")
            write_status(queue, state, "⏸ Daily Drive limit reached; resumes automatically.")
            save_state(state)
            return 0

    note = "⏳ Copying."
    for entry in queue:
        m, files, lic = manifest(entry, state)
        slug = entry["repo"].replace("/", "__")
        dest = f"{ROOT}/{slug}"
        if m["status"] == "verified" and not a.pilot:
            # Populate old state on first run, then reuse the dated reading for up to a day.
            report = m.get("report", {})
            if not a.dry_run and (report.get("sha") != m["sha"]
                                  or time.time() - report.get("observed_at", 0) >= 86400):
                refresh_report(m, dest, files)
            continue
        src = {"repo": entry["repo"], "commit": m["sha"], "license": lic,
               "captured": time.strftime("%Y-%m-%d %H:%M"), "files": files}
        if a.dry_run:
            log(f"would copy {entry['repo']}@{m['sha'][:10]} ({len(files)} files) to {dest}")
            continue
        subprocess.run(["rclone", "rcat", f"{dest}/_source.json"], input=json.dumps(src, indent=1), text=True)
        m["status"] = "in_progress"
        before = drive_bytes(dest)
        if not a.pilot:  # show the current model while a long copy runs (a run can last most of a day)
            m["bytes_done"] = before
            refresh_report(m, dest, files)
            write_status(queue, state, f"⏳ Copying {entry['repo']} now.")
        log(f"copying {entry['repo']}@{m['sha'][:10]}, budget {budget/GB:.0f} GB, method {a.method}")
        rc, dest, sent_files = copy_repo(entry, m, files, budget, a.method, bool(a.pilot))
        after = drive_bytes(dest)
        delta = max(0, after - before)
        state["ledger"].append([time.time(), delta])
        state["lifetime_bytes"] = state.get("lifetime_bytes", 0) + delta
        m["bytes_done"] = after
        if not a.pilot:
            previous = m["report"].get("actual")
            refresh_report(m, dest, files)
            current = m["report"].get("actual")
            if previous is not None and current is not None and current > previous:
                m["transferred_at"] = time.time()
        budget -= delta
        log(f"{entry['repo']}: rclone exit {rc}, +{delta/GB:.1f} GB, {after/GB:.1f} GB on Drive")
        save_state(state)

        if rc == 0:
            bad = verify(dest, sent_files)
            want = sum(f["size"] for f in sent_files)
            tolerance = min(10**6, want // 100)
            if not bad and after >= want - tolerance:
                if not a.pilot:
                    m["status"] = "verified"
                    # The copier may have verified hashes via its existing fallback.
                    count = sum(1 for f in sent_files if f["sha256"])
                    if count and m["report"]["result"] == "checksum unavailable":
                        m["report"]["checked_at"] = time.time()
                        m["report"]["result"] = f"matched ({count} SHA-256)"
                log(f"{entry['repo']}: SHA-256 OK for {sum(1 for f in sent_files if f['sha256'])} files")
            elif bad:
                log(f"{entry['repo']}: SHA-256 mismatch {bad[:5]}; deleting those for re-copy")
                for path in bad:
                    rclone(["deletefile", f"{dest}/{path}"])
                m["status"] = "in_progress"
                if not a.pilot:
                    refresh_report(m, dest, files)
                note = f"❌ SHA-256 mismatch on {entry['repo']} ({len(bad)} file(s) deleted for re-copy)."
                save_state(state)
                if not a.pilot:
                    write_status(queue, state, note)
                return 2
            save_state(state)
            if a.pilot:
                return 0
            continue
        if rc == 8:
            note = "⏸ Daily budget reached; resumes automatically."
            break
        logfile = LOGS / f"{time.strftime('%Y-%m-%d')}.log"
        logtxt = logfile.read_text(errors="ignore")[-20000:] if logfile.exists() else ""
        if rc == 7 and ("uploadLimitExceeded" in logtxt or "userRateLimitExceeded" in logtxt
                        or "upload limit" in logtxt.lower()):
            state["blocked_until"] = time.time() + 3600
            note = "⏸ Drive's daily upload limit reached; retrying hourly."
            break
        note = f"❌ rclone exit {rc} on {entry['repo']}; retrying next hour."
        save_state(state)
        write_status(queue, state, note)
        return 1
    else:
        if all(state["models"].get(e["repo"], {}).get("status") == "verified" for e in queue):
            note = "Copier finished. See each model’s dated comparison for archive checks."
    if a.dry_run:  # never write state: a dry run may overlap a real run (install.sh runs one)
        return 0
    save_state(state)
    if not a.pilot:
        write_status(queue, state, note)
    return 0


if __name__ == "__main__":
    sys.exit(main())
