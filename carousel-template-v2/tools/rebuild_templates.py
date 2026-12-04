#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild every BAZINO carousel-template image with the new 2026 logo.

The 2026 logo (``assets/brand/bazino-logo.png``) is the source of truth. This
script derives the canonical lockup from it and refreshes:

  * carousel-template-v2/bazino-lockup-top.png   (canonical lockup, 424x116)
  * ig-carousel/bazino-lockup-top.png            (same file, consumed by the
                                                  ig-carousel renderer)
  * carousel-df4/slides/*.jpg                    (re-rendered from render_codes.py)
  * ig-carousel/slide-*.png                      (re-rendered from tools/generate_carousel_v2.py)
  * carousel-template-v2/chosen-cover-preview.jpg (lockup swapped in place)
  * carousel-template-v2/BAZINO-carousel-template-sheet-v2.jpg
                                                 (the five panel lockups and the
                                                  typography-panel lockup)

Run from the repository root:

    python carousel-template-v2/tools/rebuild_templates.py

Requires Pillow. Idempotent: running it twice gives the same output.
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_DIR = os.path.dirname(HERE)
ROOT = os.path.dirname(TEMPLATE_DIR)
BRAND_LOGO = os.path.join(ROOT, "assets", "brand", "bazino-logo.png")
FONTS = os.path.join(ROOT, "carousel-df4", "fonts")
LOCKUP_V2 = os.path.join(TEMPLATE_DIR, "bazino-lockup-top.png")
LOCKUP_IG = os.path.join(ROOT, "ig-carousel", "bazino-lockup-top.png")
SHEET = os.path.join(TEMPLATE_DIR, "BAZINO-carousel-template-sheet-v2.jpg")
SHEET_IG = os.path.join(ROOT, "ig-carousel", "BAZINO-carousel-template-sheet-v2.jpg")
COVER = os.path.join(TEMPLATE_DIR, "chosen-cover-preview.jpg")

YELLOW = (245, 208, 0)
WHITE = (245, 248, 255)
LOCKUP_WIDTH = 424          # legacy footprint the slide layouts were tuned to


# --------------------------------------------------------------------------- #
# 1. canonical lockup
# --------------------------------------------------------------------------- #
def build_lockup():
    """New logo glyph + BAZINO wordmark on the legacy 424px footprint."""
    src = Image.open(BRAND_LOGO).convert("RGBA")
    bb = src.getbbox()
    glyph = src.crop(bb) if bb else src

    mark_h = 62
    mark = glyph.resize(
        (max(1, int(glyph.width * mark_h / glyph.height)), mark_h), Image.LANCZOS
    )

    font = ImageFont.truetype(os.path.join(FONTS, "ArchivoBlack.ttf"), 44)
    tracking = 10
    canvas = Image.new("RGBA", (1400, 160), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    x = 0
    for ch in "BAZINO":
        box = draw.textbbox((0, 0), ch, font=font)
        draw.text((x - box[0], 10 - box[1]), ch, font=font, fill=WHITE + (255,))
        x += box[2] + tracking
    wm = canvas.crop(canvas.getbbox())

    gap = 12
    total_w = mark.width + gap + wm.width
    height_out = 84
    lock = Image.new("RGBA", (total_w, height_out), (0, 0, 0, 0))
    lock.alpha_composite(mark, (0, (height_out - 8 - mark.height) // 2))
    lock.alpha_composite(wm, (mark.width + gap, (height_out - 8 - wm.height) // 2))
    ImageDraw.Draw(lock).rectangle(
        [0, height_out - 6, total_w - 1, height_out - 1], fill=YELLOW + (255,)
    )

    scale = LOCKUP_WIDTH / total_w
    lock = lock.resize(
        (LOCKUP_WIDTH, max(1, int(round(height_out * scale)))), Image.LANCZOS
    )
    lock.save(LOCKUP_V2)
    lock.save(LOCKUP_IG)
    return lock, lock.size


# --------------------------------------------------------------------------- #
# 2. heal helpers
# --------------------------------------------------------------------------- #
def _sample_colour(arr, box, side):
    """Median colour of a background strip above/below ``box``."""
    x0, y0, x1, y1 = box
    if side == "above":
        lo, hi = max(0, y0 - 34), max(0, y0 - 4)
    else:
        lo, hi = min(arr.shape[0], y1 + 6), min(arr.shape[0], y1 + 30)
    if hi - lo < 3:
        return None
    strip = arr[lo:hi, x0:x1].reshape(-1, 3)
    if len(strip) == 0:
        return None
    colour = np.median(strip, axis=0)
    # A strip that picked up a title's ink is bright; reject it.
    if colour.sum() > 210:
        return None
    return colour


def heal_flat(arr, box, feather=14, noise=2.2, seed=7):
    """Fill ``box`` with the darkest clean background strip around it."""
    x0, y0, x1, y1 = box
    x1 = min(arr.shape[1], x1)
    y1 = min(arr.shape[0], y1)
    candidates = [c for c in (_sample_colour(arr, box, "above"),
                              _sample_colour(arr, box, "below")) if c is not None]
    colour = min(candidates, key=lambda c: c.sum()) if candidates else np.array([8, 14, 32])
    h, w = y1 - y0, x1 - x0
    patch = np.tile(colour, (h, w, 1)).astype(np.float32)
    patch += np.random.default_rng(seed).normal(0, noise, patch.shape)
    ramp = np.ones(h, dtype=np.float32)
    fe = min(feather, h // 2)
    ramp[:fe] = np.linspace(0, 1, fe)
    ramp[-fe:] = np.linspace(1, 0, fe)
    ramp = ramp[:, None, None]
    dst = arr[y0:y1, x0:x1].astype(np.float32)
    arr[y0:y1, x0:x1] = np.clip(patch * ramp + dst * (1 - ramp), 0, 255).astype(np.uint8)
    return arr


def paste_lockup(im, lock, centre, target_h, min_x=0, max_x=None):
    """Composite ``lock`` scaled to ``target_h`` centred on (cx, cy)."""
    scale = target_h / lock.height
    scaled = lock.resize(
        (max(1, int(round(lock.width * scale))), target_h), Image.LANCZOS
    )
    max_x = im.width if max_x is None else max_x
    px = int(centre[0] - scaled.width / 2)
    px = max(min_x, min(max_x - scaled.width, px))
    py = int(centre[1] - target_h / 2)
    base = im.convert("RGBA")
    base.alpha_composite(scaled, (px, py))
    return base.convert("RGB"), scaled.size


def refresh_sheet(lock):
    """Swap the six legacy lockups on the template sheet."""
    im = Image.open(SHEET).convert("RGB")
    arr = np.array(im)

    # the five sample panels across the top
    panels = [
        (23, 150, 313, 235),
        (355, 150, 628, 235),
        (680, 150, 951, 235),
        (1005, 150, 1309, 235),
        (1331, 150, 1640, 235),
    ]
    for x0, y0, x1, y1 in panels:
        arr = heal_flat(arr, (max(0, x0 - 14), max(0, y0 - 14), x1 + 14, y1 + 10))
    im = Image.fromarray(arr)

    for x0, y0, x1, y1 in panels:
        im, _ = paste_lockup(im, lock, ((x0 + x1) / 2, (y0 + y1) / 2), 74)

    # typography panel lockup (bottom right)
    arr = heal_flat(np.array(im), (1352, 748, 1640, 832), feather=12, noise=1.8)
    im = Image.fromarray(arr)
    im, _ = paste_lockup(im, lock, ((1352 + 1640) / 2, (748 + 832) / 2), 76)

    im.save(SHEET, "JPEG", quality=96, subsampling=0, optimize=True)
    # ig-carousel ships a byte-identical copy of the sheet
    im.save(SHEET_IG, "JPEG", quality=96, subsampling=0, optimize=True)


def refresh_cover(lock):
    """Swap the lockup on the approved-cover preview."""
    im = Image.open(COVER).convert("RGB")
    arr = heal_flat(np.array(im), (150, 42, 1268, 304), feather=16, noise=2.0, seed=11)
    im = Image.fromarray(arr)
    im, _ = paste_lockup(im, lock, (709, 170), 140)
    im.save(COVER, "JPEG", quality=95, subsampling=0, optimize=True)


# --------------------------------------------------------------------------- #
# 3. re-render the slide sets from their generators
# --------------------------------------------------------------------------- #
def rerender_slides():
    out = []
    for script, cwd in (
        (os.path.join(ROOT, "carousel-df4", "render_codes.py"), ROOT),
        (os.path.join(ROOT, "ig-carousel", "tools", "generate_carousel_v2.py"), ROOT),
    ):
        if not os.path.isfile(script):
            out.append((script, "missing"))
            continue
        res = subprocess.run([sys.executable, script], cwd=cwd,
                             capture_output=True, text=True)
        out.append((os.path.relpath(script, ROOT),
                    "ok" if res.returncode == 0 else res.stderr.strip()[-300:]))
    return out


def refresh_contact_sheet():
    """Rebuild carousel-df4/preview-contact-sheet.jpg from the fresh slides."""
    slides_dir = os.path.join(ROOT, "carousel-df4", "slides")
    files = [("slide-01-cover.jpg", "1. COVER")]
    files += [(f"slide-{i:02d}-codes.jpg", f"{i}. CODES") for i in range(2, 9)]
    files += [("slide-09-closing.jpg", "9. CLOSING")]

    tw = 300
    th = int(1351 * tw / 1080)
    cols, pad, label_h = 5, 18, 34
    rows = (len(files) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (tw + pad) + pad,
                              rows * (th + label_h + pad) + pad), (5, 8, 20))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(os.path.join(FONTS, "Montserrat-Bold.ttf"), 20)
    for idx, (name, label) in enumerate(files):
        im = Image.open(os.path.join(slides_dir, name)).convert("RGB")
        im = im.resize((tw, th), Image.LANCZOS)
        x = pad + (idx % cols) * (tw + pad)
        y = pad + (idx // cols) * (th + label_h + pad)
        sheet.paste(im, (x, y))
        bb = draw.textbbox((0, 0), label, font=font)
        draw.text((x + (tw - (bb[2] - bb[0])) // 2, y + th + 8), label,
                  font=font, fill=YELLOW)
    sheet.save(os.path.join(ROOT, "carousel-df4", "preview-contact-sheet.jpg"),
               "JPEG", quality=92, optimize=True)


def main():
    lock, size = build_lockup()
    print(f"[1/4] lockup rebuilt from {os.path.relpath(BRAND_LOGO, ROOT)} -> {size}")
    refresh_sheet(lock)
    print("[2/4] template sheet refreshed (5 panels + typography panel)")
    refresh_cover(lock)
    print("[3/4] chosen-cover-preview refreshed")
    for name, status in rerender_slides():
        print(f"[4/4] {name}: {status}")
    refresh_contact_sheet()
    print("[4/4] carousel-df4/preview-contact-sheet.jpg refreshed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
