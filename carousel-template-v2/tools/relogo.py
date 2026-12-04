#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Swap the legacy BAZINO lockup on rendered carousel images for the new 2026 logo.

Pipeline per image
------------------
1. Locate the legacy lockup: a bright region in the top band of the canvas
   (rows 0..LOCATE_BAND). The old lockup is the only bright thing up there.
2. Erase it by re-painting the band from the untouched background sample
   taken just below the logo plate (same x-range), then feather the seam.
3. Paste the new lockup centred on the erasure, preserving the legacy centre
   and the legacy visual height, so layout/rhythm of the slide is unchanged.

Usage
-----
    python relogo.py <new-lockup.png> <image> [<image> ...]

The new lockup is auto-cropped to its alpha bounds and, if it carries the
yellow rule, kept as-is (the rule is part of the brand asset).
"""
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

LOCATE_BAND = 190          # legacy lockup always lives above this row
BRIGHT_SUM = 300           # RGB sum above this counts as "bright ink"
BG_MATCH = 14              # tolerance when rebuilding the background
FEATHER = 6                # px of vertical feather on the patch seam


def _rgb(a):
    return a[..., :3].astype(np.int16)


def find_legacy(arr):
    """Return (x0, y0, x1, y1) of the legacy lockup, or None."""
    band = arr[:LOCATE_BAND, :, :3]
    bright = band.astype(np.int16).sum(axis=2) > BRIGHT_SUM
    cols = np.where(bright.any(axis=0))[0]
    rows = np.where(bright.any(axis=1))[0]
    if len(cols) == 0 or len(rows) == 0:
        return None
    # Ignore stray antialiased specks: keep columns with a real ink column count.
    col_counts = bright.sum(axis=0)
    strong = np.where(col_counts >= 3)[0]
    if len(strong) == 0:
        return None
    x0, x1 = int(strong.min()), int(strong.max()) + 1
    # rows limited to the strong columns for an accurate vertical extent
    sub = bright[:, x0:x1]
    rws = np.where(sub.sum(axis=1) >= 2)[0]
    y0, y1 = int(rws.min()), int(rws.max()) + 1
    return x0, y0, x1, y1


def clean_band(arr, box, pad=16):
    """Erase the legacy lockup in-pixel: rebuild each covered row from the
    background pixels immediately left and right of the erased span."""
    x0, y0, x1, y1 = box
    x0 = max(0, x0 - pad)
    x1 = min(arr.shape[1], x1 + pad)
    y0 = max(0, y0 - pad)
    y1 = min(arr.shape[0], y1 + pad)
    h, w = y1 - y0, x1 - x0

    left = arr[y0:y1, max(0, x0 - 6):x0].astype(np.float32)
    right = arr[y0:y1, x1:min(arr.shape[1], x1 + 6)].astype(np.float32)
    if left.shape[1] == 0 and right.shape[1] == 0:
        return arr
    if left.shape[1] == 0:
        lcol = rcol = right.mean(axis=1)
    elif right.shape[1] == 0:
        lcol = rcol = left.mean(axis=1)
    else:
        lcol, rcol = left.mean(axis=1), right.mean(axis=1)

    # Linear ramp from the left neighbour colour to the right neighbour colour,
    # matching the horizontal gradient/vignette that runs under the lockup.
    t = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :, None]
    patch = lcol[:, None, :] * (1.0 - t) + rcol[:, None, :] * t

    # Vertical feather so the rebuilt strip melts into the surrounding rows.
    ramp = np.ones(h, dtype=np.float32)
    fe = min(FEATHER, h // 2)
    if fe > 0:
        ramp[:fe] = np.linspace(0.0, 1.0, fe)
        ramp[-fe:] = np.linspace(1.0, 0.0, fe)
    ramp = ramp[:, None, None]
    dst = arr[y0:y1, x0:x1].astype(np.float32)
    arr[y0:y1, x0:x1] = (patch * ramp + dst * (1.0 - ramp)).astype(arr.dtype)
    return arr


def load_lockup(path):
    lk = Image.open(path).convert("RGBA")
    bb = lk.getbbox()
    if bb:
        lk = lk.crop(bb)
    return lk


def relogo(image_path, lockup_path, out_path=None, width_ratio=0.30,
           dry_run=False):
    """Returns dict with the geometry that was applied."""
    src = Image.open(image_path).convert("RGBA")
    arr = np.array(src)
    box = find_legacy(arr)
    if box is None:
        return {"image": image_path, "changed": False, "reason": "no legacy lockup"}

    x0, y0, x1, y1 = box
    legacy_w, legacy_h = x1 - x0, y1 - y0
    cx = (x0 + x1) / 2.0

    arr = clean_band(arr, box)
    cleaned = Image.fromarray(arr, "RGBA")

    lk = load_lockup(lockup_path)
    target_h = max(56, int(round(legacy_h * 1.0)))
    scale = target_h / lk.height
    new_w = max(1, int(round(lk.width * scale)))
    lk = lk.resize((new_w, target_h), Image.LANCZOS)
    # The legacy plate sat centred on cx; keep that centre.
    px = int(round(cx - new_w / 2.0))
    py = int(round(y0 + (legacy_h - target_h) / 2.0))
    px = max(0, min(cleaned.width - new_w, px))
    cleaned.alpha_composite(lk, (px, py))

    if not dry_run:
        out_path = out_path or image_path
        if out_path.lower().endswith((".jpg", ".jpeg")):
            cleaned.convert("RGB").save(out_path, "JPEG", quality=95,
                                        subsampling=0, optimize=True)
        else:
            cleaned.save(out_path)

    return {
        "image": os.path.basename(image_path),
        "changed": True,
        "legacy_box": [x0, y0, x1, y1],
        "legacy_size": [legacy_w, legacy_h],
        "new_lockup": [new_w, target_h],
        "placed_at": [px, py],
        "out": out_path or image_path,
    }


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    lockup = argv[1]
    for p in argv[2:]:
        r = relogo(p, lockup)
        print(r)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
