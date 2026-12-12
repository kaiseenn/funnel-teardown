import argparse
import json
import os
import subprocess
import textwrap

from PIL import Image, ImageDraw, ImageFont, ImageOps

DATA = ".funnel-teardown"
RUNS = os.path.join(DATA, "runs")
TILE_W, TILE_H, CAPTION_H, PAD, COLS, ROWS = 760, 428, 96, 16, 2, 3
FONT = ImageFont.load_default(size=22)
BOLD = ImageFont.load_default(size=26)


def thumb(img):
    return ImageOps.grayscale(img).resize((64, 36)).tobytes()


def same(a, b):
    return a is not None and b is not None and sum(abs(x - y) for x, y in zip(a, b)) / len(a) < 3


def ad_frame(run_dir):
    for name in ("ad.jpg", "ad.png"):
        path = os.path.join(run_dir, name)
        if os.path.exists(path):
            return Image.open(path).convert("RGB")
    video = os.path.join(run_dir, "ad.mp4")
    if os.path.exists(video):
        frame = os.path.join(run_dir, "ad_frame.jpg")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", "1", "-i", video, "-frames:v", "1", frame])
        if os.path.exists(frame):
            return Image.open(frame).convert("RGB")
    return None


def tiles(run_dir, run):
    w = run.get("winner") or {}
    out = []
    ad = ad_frame(run_dir)
    if ad is not None:
        copy = " | ".join(x for x in [w.get("headline"), (w.get("text") or "")[:160]] if x)
        out.append(("AD", ad, copy or "The ad"))
    last = None
    for i, step in enumerate(run.get("steps") or []):
        path = os.path.join(run_dir, "steps", f"{i:03d}.jpg")
        if not os.path.exists(path):
            continue
        img = Image.open(path).convert("RGB")
        sig = thumb(img)
        if same(sig, last):
            out[-1] = (out[-1][0], img, step.get("action") or out[-1][2])
            continue
        last = sig
        out.append((None, img, step.get("action") or ""))
    numbered, n = [], 0
    for label, img, caption in out:
        if label is None:
            n += 1
            label = str(n)
        numbered.append((label, img, caption))
    return numbered


def draw_tile(sheet, x, y, label, img, caption):
    framed = ImageOps.pad(img, (TILE_W, TILE_H), color=(17, 17, 17))
    sheet.paste(framed, (x, y))
    d = ImageDraw.Draw(sheet)
    d.rectangle([x, y, x + 64, y + 40], fill=(17, 17, 17))
    d.text((x + 10, y + 6), label, font=BOLD, fill=(255, 255, 255))
    lines = textwrap.wrap(caption.replace("—", "-"), width=62)[:3]
    for k, line in enumerate(lines):
        d.text((x + 4, y + TILE_H + 8 + k * 28), line, font=FONT, fill=(20, 20, 20))


def build(run_id):
    run_dir = os.path.join(RUNS, run_id)
    run = json.load(open(os.path.join(run_dir, "run.json")))
    items = tiles(run_dir, run)
    per = COLS * ROWS
    sheet_w = COLS * TILE_W + (COLS + 1) * PAD
    sheet_h = ROWS * (TILE_H + CAPTION_H) + (ROWS + 1) * PAD + 50
    out_dir = os.path.join(run_dir, "storyboard")
    os.makedirs(out_dir, exist_ok=True)
    for old in os.listdir(out_dir):
        os.remove(os.path.join(out_dir, old))
    brand = (run.get("winner") or {}).get("brand") or run_id
    pages = (len(items) + per - 1) // per
    paths = []
    for p in range(pages):
        sheet = Image.new("RGB", (sheet_w, sheet_h), (255, 255, 255))
        ImageDraw.Draw(sheet).text((PAD, 12), f"{brand} ({run_id}), sheet {p + 1} of {pages}", font=BOLD, fill=(0, 0, 0))
        for k, (label, img, caption) in enumerate(items[p * per:(p + 1) * per]):
            col, row = k % COLS, k // COLS
            draw_tile(sheet, PAD + col * (TILE_W + PAD), 50 + PAD + row * (TILE_H + CAPTION_H + PAD), label, img, caption)
        path = os.path.join(out_dir, f"{p + 1:02d}.jpg")
        sheet.save(path, quality=82)
        paths.append(path)
    print(f"{run_id}: {len(items)} tiles on {len(paths)} sheets in {out_dir}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--only", action="append", default=[])
    a = p.parse_args()
    ids = a.only or sorted(d for d in os.listdir(RUNS) if os.path.exists(os.path.join(RUNS, d, "run.json")))
    for run_id in ids:
        build(run_id)


if __name__ == "__main__":
    main()
