#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Solarity AI LLC <https://solarityai.com>
# SPDX-License-Identifier: LicenseRef-Solarity-AI-Use
"""make-demo.py: render docs/demo.gif (and docs/demo.mp4 when a full ffmpeg with libx264 is on PATH or given) — a terminal replay of the
deploy script's real output followed by STATUS.md from a real run on 2026-12-10.

Needs Pillow. Usage: python3 scripts/make-demo.py [--ffmpeg <path>]
"""
import argparse
import os
import pathlib
import shutil
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
W = 1200
TOP, LINE, ROWS = 72, 38, 9  # first text row, row height, rows on screen
H = TOP + (ROWS - 1) * LINE + 41  # 417: the 9th row of text plus at most 24 px under its letters, so the panel is never part empty
# Solarity AI blue palette: Deep navy, Midnight, Cloud, Haze, Azure, Sky, Sunlight (the 1 warm accent: the prompt).
BG, BAR, INK, MUTED, OK, HEAD, PROMPT = "#0D1120", "#161B3D", "#F3F7FC", "#94A8C4", "#48CAE4", "#90E0EF", "#FFD166"
DOTS = ["#2A2F6B", "#2A2F6B", "#2A2F6B"]  # window dots in Navy line


def font(names, size):
    dirs = ["C:/Windows/Fonts", "/usr/share/fonts/truetype/dejavu", "/System/Library/Fonts", "/Library/Fonts"]
    for n in names:
        for d in dirs:
            p = os.path.join(d, n)
            if os.path.exists(p):
                return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)


MONO = font(["consola.ttf", "DejaVuSansMono.ttf", "Menlo.ttc"], 22)
MONO_B = font(["consolab.ttf", "DejaVuSansMono-Bold.ttf", "Menlo.ttc"], 22)
SYM = font(["seguisym.ttf", "DejaVuSans.ttf", "Apple Symbols.ttf"], 22)

# (kind, text, hold_ms). Kinds: cmd (typed), head, ok, info, table; clear splits the 2 scenes (deploy, then status).
# The terminal scrolls: it always shows the last ROWS lines, and the replay starts and ends on the full deploy output.
SCRIPT = [
    ("cmd", 'powershell -File setup\\deploy-gcp.ps1 -Project my-archive', 500),
    ("head", "Hermes: deploy to Google Cloud project my-archive", 500),
    ("ok", "Created VM hermes-hf-to-drive in us-central1-a", 700),
    ("ok", "Copied the copier and your Drive key to the VM", 600),
    ("head", "Hermes: install", 300),
    ("ok", "rclone v1.76.1 and python3 ready", 450),
    ("ok", "Drive connected; models go to gdrive:HF Model Archive", 600),
    ("ok", "Dry run passed: every model in the queue resolves on Hugging Face", 700),
    ("ok", "Copying started. It runs every hour until every model is copied and verified.", 1600),
    ("clear", "", 0),
    ("cmd", 'rclone cat "gdrive:HF Model Archive/STATUS.md"   # 50 min later', 400),
    ("head", "# HF Model Archive status", 150),
    ("info", "Uploaded in the last 24 h: 80 GB", 150),
    ("info", "Copying baidu/ERNIE-5.5-Flash-Preview now.", 200),
    ("table", "| 1 | baidu/ERNIE-5.5-Flash-Preview        | copying · 80 of 166 GB   |", 120),
    ("table", "| 2 | deepseek-ai/DeepSeek-V4.1-Flash-1017 | queued · 0 of 510 GB     |", 120),
    ("table", "| 3 | moonshotai/Kimi-K3.1-Pro             | queued · 0 of 1,561 GB   |", 120),
    ("table", "| … | 17 more                              | queued                   |", 3500),
]


def frame(lines, cursor=None):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 44], fill=BAR)
    for i, c in enumerate(DOTS):
        d.ellipse([20 + i * 26, 15, 34 + i * 26, 29], fill=c)
    d.text((W // 2, 22), "Hermes · deploy (replay of real output)", font=MONO, fill=MUTED, anchor="mm")
    y = TOP
    for kind, text in lines[-ROWS:]:
        x = 32
        if kind == "cmd":
            d.text((x, y), "PS>", font=MONO_B, fill=PROMPT)
            d.text((x + 52, y), text, font=MONO, fill=INK)
        elif kind == "head":
            d.text((x, y), text, font=MONO_B, fill=HEAD)
        elif kind == "ok":
            d.text((x + 8, y - 1), "✔", font=SYM, fill=OK)
            d.text((x + 40, y), text, font=MONO, fill=INK)
        elif kind in ("info", "table"):
            d.text((x, y), text, font=MONO, fill=INK if kind == "table" else MUTED)
        y += LINE
    if cursor:
        d.rectangle([cursor[0], cursor[1] + 2, cursor[0] + 11, cursor[1] + 24], fill=INK)
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ffmpeg", default=shutil.which("ffmpeg"))
    a = ap.parse_args()
    cut = [k for k, _, _ in SCRIPT].index("clear")
    deploy, status = SCRIPT[:cut], SCRIPT[cut + 1:]
    # Frame 0 is what still previews (a paused GIF, link cards, reduced motion) show: the full deploy output. The status
    # scene then scrolls in under it, and the deploy scene scrolls in again, so every frame is a full terminal.
    buf = [(k, t) for k, t, _ in deploy]
    frames, durs = [frame(buf)], [2500]
    for scene in (status, deploy):
        for kind, text, hold in scene:
            if kind == "cmd":
                for n in range(0, len(text) + 1, 3):
                    view = (buf + [("cmd", text[:n])])[-ROWS:]
                    cur = (32 + 52 + MONO.getlength(text[:n]), TOP + (len(view) - 1) * LINE)
                    frames.append(frame(view, cur))
                    durs.append(40)
            buf.append((kind, text))
            frames.append(frame(buf))
            durs.append(hold)
    # The last frame equals frame 0 (the full deploy output), so drop it: the loop lands on frame 0's hold.
    frames.pop()
    durs.pop()
    out = ROOT / "docs"
    out.mkdir(exist_ok=True)
    pal = [f.convert("P", palette=Image.ADAPTIVE, colors=32) for f in frames]
    pal[0].save(out / "demo.gif", save_all=True, append_images=pal[1:], duration=durs, loop=0, optimize=True)
    print(f"docs/demo.gif: {len(frames)} frames, {sum(durs)/1000:.1f} s, {(out/'demo.gif').stat().st_size/1e6:.2f} MB")
    if a.ffmpeg:
        with tempfile.TemporaryDirectory() as t:
            lst = pathlib.Path(t) / "list.txt"
            rows = []
            for i, (f, ms) in enumerate(zip(frames, durs)):
                p = pathlib.Path(t) / f"{i:04d}.png"
                f.save(p)
                rows.append(f"file '{p.as_posix()}'\nduration {ms/1000:.3f}")
            rows.append(f"file '{(pathlib.Path(t) / f'{len(frames)-1:04d}.png').as_posix()}'")
            lst.write_text("\n".join(rows) + "\n")
            subprocess.run([a.ffmpeg, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                            "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-movflags", "+faststart",
                            str(out / "demo.mp4")], check=True)
        print(f"docs/demo.mp4: {(out/'demo.mp4').stat().st_size/1e6:.2f} MB")


if __name__ == "__main__":
    main()
