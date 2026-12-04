#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Offline tests for the multi-reference support (no server, no GPU needed).

    python rtx5090-api/server/test_reference_support.py

Covers the capability matrix, the alias parsing, and the exact WanGP settings
each request shape must produce.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import reference_support as refs  # noqa: E402

FAILS = []


def check(name, cond, detail=""):
    if cond:
        print(f"  ok   {name}")
    else:
        print(f"  FAIL {name} {detail}")
        FAILS.append(name)


def expect_error(name, fn):
    try:
        fn()
    except refs.RefError:
        print(f"  ok   {name} (rejected as expected)")
        return
    print(f"  FAIL {name} (should have been rejected)")
    FAILS.append(name)


print("1. capability table")
caps = {row["model"]: row for row in refs.describe()}
check("ltx-2.5 single-image ceiling", caps["ltx-2.5"]["max_images"] == 1)
check("ltx-2.5 MSR ceiling is 4", caps["ltx-2.5"]["multi_ref_max_images"] == 4)
check("ltx-2.5 cannot mix images+video", caps["ltx-2.5"]["images_and_video_together"] is False)
check("minimax-h3 takes 4 images", caps["minimax-h3"]["max_images"] == 4)
check("minimax-h3 takes 3 videos", caps["minimax-h3"]["max_videos"] == 3)
check("minimax-h3 mixes images+video", caps["minimax-h3"]["images_and_video_together"] is True)

print("\n2. job field normalization")
images, videos = refs.normalize({"image": "a.jpg", "images": ["a.jpg", "b.jpg"], "videos": ["v1.mp4"]})
check("legacy image folded into list without duplicate", images == ["a.jpg", "b.jpg"], images)
check("videos list parsed", videos == ["v1.mp4"], videos)
images2, _ = refs.normalize({"image_refs": ["x.png", "y.png", "x.png"]})
check("image_refs alias de-duplicated in order", images2 == ["x.png", "y.png"], images2)

print("\n3. ltx-2.5 paths")
plan1 = refs.validate("ltx-2.5", "i2v", ["1.jpg"], [])
check("one image -> distilled start frame", plan1["variant"] == "distilled-single")
s = refs.apply({}, plan1, "i2v")
check("start image written", s.get("image_start") == "1.jpg" and s.get("image_prompt_type") == "S", s)

plan4 = refs.validate("ltx-2.5", "i2v", ["1.jpg", "2.jpg", "3.jpg", "4.jpg"], [])
check("four images -> MSR checkpoint", plan4["checkpoint"] == "ltx2_25_22B_msr", plan4)
s4 = refs.apply({}, plan4, "i2v")
check("MSR keeps all four refs", s4.get("image_refs") == ["1.jpg", "2.jpg", "3.jpg", "4.jpg"], s4)
check("MSR defaults to I (all subjects)", s4.get("video_prompt_type") == "I", s4.get("video_prompt_type"))
plan4b = refs.validate("ltx-2.5", "i2v", ["bg.jpg", "2.jpg", "3.jpg"], [], background_first=True)
s4b = refs.apply({}, plan4b, "i2v")
check("MSR honours background_first -> KI", s4b.get("video_prompt_type") == "KI", s4b.get("video_prompt_type"))
check("MSR clears start frame", "image_start" not in s4, s4)
check("MSR keeps image prompt type T", s4.get("image_prompt_type") == "T", s4.get("image_prompt_type"))

expect_error("ltx-2.5 refuses a reference video",
             lambda: refs.validate("ltx-2.5", "i2v", ["1.jpg"], ["v.mp4"]))
expect_error("ltx-2.5 refuses five images",
             lambda: refs.validate("ltx-2.5", "i2v", ["1.jpg"] * 5, []))
expect_error("ltx-2.5 v2v refuses two images",
             lambda: refs.validate("ltx-2.5", "v2v", ["1.jpg", "2.jpg"], []))

print("\n4. minimax-h3 paths")
plan_h3 = refs.validate("minimax-h3", "i2v", ["m.jpg", "f.jpg"], ["ref.mp4"])
check("h3 four-style plan is ref2va", plan_h3["variant"] == "ref2va")
sh3 = refs.apply({"model_type": "minimax_h3_ref2va_pruned"}, plan_h3, "i2v")
check("h3 keeps both images", sh3.get("image_refs") == ["m.jpg", "f.jpg"], sh3)
check("h3 uses one reference video flag V-U", sh3.get("video_prompt_type") == "V-U", sh3.get("video_prompt_type"))
check("h3 sets video_guide", sh3.get("video_guide") == "ref.mp4", sh3)

simg = refs.apply({}, refs.validate("minimax-h3", "i2v", ["a.jpg", "b.jpg", "c.jpg"], []), "i2v")
check("h3 images-only uses I flag", simg.get("video_prompt_type") == "I", simg.get("video_prompt_type"))
check("h3 images-only keeps three refs", len(simg.get("image_refs", [])) == 3)

check("h3 two videos flag", refs.validate("minimax-h3", "i2v", ["a.jpg"], ["v1", "v2"])["video_ref_mode"] == "V+-U")
check("h3 three videos flag", refs.validate("minimax-h3", "i2v", ["a.jpg"], ["v1", "v2", "v3"])["video_ref_mode"] == "V+*-U")

expect_error("h3 refuses five images", lambda: refs.validate("minimax-h3", "i2v", ["a.jpg"] * 5, []))
expect_error("h3 refuses four videos",
             lambda: refs.validate("minimax-h3", "i2v", ["a.jpg"], ["v"] * 4))
expect_error("h3 refuses an empty reference set",
             lambda: refs.validate("minimax-h3", "i2v", [], []))

print("\n5. prompt block never describes appearance")
block = refs.references_prompt_block(["a.jpg", "b.jpg"], ["v.mp4"])
for banned in ("hair", "eyes", "dress", "wearing", "beard", "tall", "young"):
    check(f"no appearance word '{banned}'", banned not in block.lower(), block)
check("labels references by index", "<Picture 1>" in block and "<Picture 2>" in block, block)
check("labels the video", "<Video 1>" in block, block)

print("\n6. idempotency")
s_a = refs.apply({}, refs.validate("ltx-2.5", "i2v", ["1.jpg", "2.jpg"], []), "i2v")
s_b = refs.apply(dict(s_a), refs.validate("ltx-2.5", "i2v", ["1.jpg", "2.jpg"], []), "i2v")
check("applying the same plan twice is stable", s_a == s_b)

print()
if FAILS:
    print(f"FAILED ({len(FAILS)}): {', '.join(FAILS)}")
    sys.exit(1)
print("all checks passed")
