#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Multi-reference and reference-video support for the WanGP family.

This module is the single place that decides *how* a list of reference images
and an optional reference video is mapped onto a given WanGP model definition.
The queue (:mod:`wangp_queue`) and the bridge (:mod:`repo_bridge`) both talk to
it so that the two stay in step.

Model capability matrix (read from the WanGP model handlers, 2026-12)
--------------------------------------------------------------------
``ltx2_25_22B_distilled`` (our ``ltx-2.5``)
    ``one_image_ref_only = True`` -> exactly **one** image, used either as a
    start frame (``image_prompt_type = S``) or as an Ingredients / IC-LoRA
    reference (``video_prompt_type`` containing ``I``). It cannot take 4 images.

``ltx2_25_22B_msr`` (LTX-2.5 Multiple Subject Reference)
    ``image_ref_choices`` offers ``I`` ("Up to 4 Subjects / Objects") and
    ``KI`` ("Background + Up to 4 Subjects"). This is the LTX-2.5 family model
    that genuinely accepts 1-4 (or 5 with a background) reference images.
    It has **no** control/reference video choices, so it is image-only.

``minimax_h3_ref2va_pruned`` (our ``minimax-h3``)
    ``image_ref_choices`` with ``I`` / ``KI`` / ``FI``, validated at
    ``at most 9 reference images``, plus up to **three** reference videos
    (``V-U`` / ``V+-U`` / ``V+*-U``) and up to three audio references.
    This is the model that takes images *and* a video together.

The consequence, stated plainly: "up to 4 images **plus** a video" is only
physically supported by MiniMax H3 Ref2VA. LTX-2.5 supports 4 images through
the MSR checkpoint, but not together with a video; the plain LTX-2.5 distilled
checkpoint supports one image only.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

MAX_IMAGE_REFS = 4
MAX_REF_VIDEOS = 3

# model key -> capability record
CAPS: Dict[str, Dict[str, Any]] = {
    "ltx-2.5": {
        "model_type": "ltx2_25_22B_distilled",
        "max_images": 1,
        "max_videos": 0,
        "multi_ref_model_type": "ltx2_25_22B_msr",
        "multi_ref_max_images": 4,
        "multi_ref_with_video": False,
        "notes": "one image reference; use the MSR checkpoint for up to 4 images",
    },
    "minimax-h3": {
        "model_type": "minimax_h3_ref2va_pruned",
        "max_images": MAX_IMAGE_REFS,
        "max_videos": MAX_REF_VIDEOS,
        "multi_ref_model_type": None,
        "multi_ref_max_images": MAX_IMAGE_REFS,
        "multi_ref_with_video": True,
        "notes": "up to 9 images by model limit; the API caps at 4 by product rule",
    },
}


class RefError(ValueError):
    """Raised when a request asks for a reference combination the model cannot do."""


def capabilities(model: str) -> Dict[str, Any]:
    key = (model or "").lower()
    if key not in CAPS:
        raise RefError(f"Unsupported model: {model}. Use 'ltx-2.5' or 'minimax-h3'.")
    return CAPS[key]


def normalize(job: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    """Return ``(images, videos)`` from any of the accepted job spellings.

    Accepted keys
    -------------
    ``image``        str  — one reference (legacy, still the common case)
    ``images``       list — up to 4 references, ordered
    ``image_refs``   list — WanGP's own name, accepted as an alias
    ``video``        str  — one reference video (legacy)
    ``videos``       list — up to 3 reference videos
    ``video_guides`` list — alias
    """
    images: List[str] = []
    for key in ("image", "image_ref", "image_start"):
        val = job.get(key)
        if isinstance(val, str) and val.strip():
            images.append(val.strip())
            break
    for key in ("images", "image_refs"):
        val = job.get(key)
        if isinstance(val, list):
            images.extend(str(v).strip() for v in val if str(v).strip())
            break

    videos: List[str] = []
    for key in ("video", "video_guide"):
        val = job.get(key)
        if isinstance(val, str) and val.strip():
            videos.append(val.strip())
            break
    for key in ("videos", "video_guides", "reference_videos"):
        val = job.get(key)
        if isinstance(val, list):
            videos.extend(str(v).strip() for v in val if str(v).strip())
            break

    # de-duplicate while keeping order
    images = list(dict.fromkeys(images))
    videos = list(dict.fromkeys(videos))
    return images, videos


def validate(
    model: str,
    mode: str,
    images: List[str],
    videos: List[str],
    background_first: bool = False,
) -> Dict[str, Any]:
    """Check the request against the model and return the resolved plan.

    ``background_first`` only matters for LTX-2.5 MSR: when it is true the first
    image is announced to the model as the background (``KI``), which is the
    WanGP default; otherwise every image is a subject (``I``). Rows of character
    sheets want ``I`` so that picture 1 is not mistaken for scenery.
    """
    cap = capabilities(model)
    key = model.lower()
    msr_image_ref_mode = "KI" if background_first else "I"

    if len(images) > MAX_IMAGE_REFS:
        raise RefError(
            f"At most {MAX_IMAGE_REFS} reference images are allowed (got {len(images)})."
        )
    if len(videos) > MAX_REF_VIDEOS:
        raise RefError(
            f"At most {MAX_REF_VIDEOS} reference videos are allowed (got {len(videos)})."
        )

    if key == "ltx-2.5":
        if videos:
            raise RefError(
                "ltx-2.5 takes no reference video through this API. Use minimax-h3 "
                "for images + video, or send the video as 'video' with mode=v2v and "
                "model=minimax-h3."
            )
        if mode == "i2v":
            if not images:
                raise RefError("i2v requires at least one image.")
            if len(images) == 1:
                return {"checkpoint": cap["model_type"], "variant": "distilled-single",
                        "images": images, "videos": []}
            if len(images) > cap["multi_ref_max_images"]:
                raise RefError(
                    f"ltx-2.5 MSR accepts at most {cap['multi_ref_max_images']} images."
                )
            return {"checkpoint": cap["multi_ref_model_type"], "variant": "msr-multi",
                    "images": images, "videos": [],
                    "image_ref_mode": msr_image_ref_mode,}
        # v2v on ltx-2.5: the source video is the guide, the image is an extra ref
        if not images:
            raise RefError("ltx-2.5 v2v needs one reference image alongside the source video.")
        if len(images) > 1:
            raise RefError(
                "ltx-2.5 v2v accepts only one reference image next to the source video."
            )
        return {"checkpoint": cap["model_type"], "variant": "v2v",
                "images": images, "videos": []}

    # minimax-h3
    if not images and not videos:
        raise RefError("minimax-h3 needs at least one image or reference video.")
    if mode == "i2v" and len(images) > cap["max_images"]:
        raise RefError(f"minimax-h3 accepts at most {cap['max_images']} images here.")
    return {
        "checkpoint": cap["model_type"],
        "variant": "ref2va",
        "images": images,
        "videos": videos,
        "image_ref_mode": "KI" if images else "",
        "video_ref_mode": {0: "", 1: "V-U", 2: "V+-U", 3: "V+*-U"}[len(videos)],
    }


def references_prompt_block(images: List[str], videos: List[str]) -> str:
    """A neutral, model-facing preamble that names the references.

    The project rule (``PROJECT_GUIDE.md``) forbids describing a character's
    appearance in the prompt; this block only *labels* the references so the
    model knows which one is which. It never restates hair, eyes, clothing…
    """
    lines = []
    if images:
        if len(images) == 1:
            lines.append("<Picture 1> is the first reference image.")
        else:
            joined = ", ".join(f"<Picture {i + 1}>" for i in range(len(images)))
            lines.append(
                f"Reference images are {joined}, in the order supplied; "
                "keep each one's identity consistent with its own reference."
            )
    if videos:
        if len(videos) == 1:
            lines.append("<Video 1> is the motion and framing reference.")
        else:
            joined = ", ".join(f"<Video {i + 1}>" for i in range(len(videos)))
            lines.append(f"Reference videos are {joined}, in the order supplied.")
    return " ".join(lines)


def apply(settings: Dict[str, Any], plan: Dict[str, Any], mode: str) -> Dict[str, Any]:
    """Write a resolved plan into a WanGP ``settings`` dict (idempotent)."""
    images: List[str] = plan["images"]
    videos: List[str] = plan["videos"]
    variant = plan["variant"]

    if plan["checkpoint"]:
        settings["model_type"] = plan["checkpoint"]

    if variant == "distilled-single":
        settings["image_start"] = images[0]
        settings["image_prompt_type"] = "S"
        return settings

    if variant == "msr-multi":
        # LTX-2.5 MSR: reference images only, no start frame, no control video.
        #
        # The MSR chooser means (ltx2_handler.py, 2026-12):
        #   "I"  -> "Up to 4 Subjects / Objects"      every picture is a subject
        #   "KI" -> "Background + Up to 4 Subjects"   picture 1 is the background,
        #                                             pictures 2..5 are subjects
        # Sending a row of character sheets as "KI" makes the model treat sheet 1
        # as the scenery. Default is "KI" only when the caller says picture 1 is a
        # background; otherwise every reference is a subject ("I").
        settings.pop("image_start", None)
        settings.pop("image_prompt_type", None)
        settings["image_refs"] = images
        settings["video_prompt_type"] = plan.get("image_ref_mode") or "I"
        # "T" = text-driven clip (no start frame). The "E" in WanGP's "TE"
        # is the end-image checkbox, and MSR has no end frame: sending "TE"
        # fails at generation with "You must provide an End Image".
        settings["image_prompt_type"] = "T"
        settings["remove_background_images_ref"] = 1
        return settings

    if variant == "ref2va":
        if images:
            settings["image_refs"] = images
            settings["video_prompt_type"] = plan["video_ref_mode"] or ""
            if plan["video_ref_mode"]:
                # reference videos (not control videos) are marked with '-'
                settings["video_prompt_type"] = plan["video_ref_mode"]
        if videos:
            settings["video_guide"] = videos[0]
            if len(videos) >= 2:
                settings["video_guide2"] = videos[1]
            if len(videos) >= 3:
                settings["video_guide3"] = videos[2]
        if images and not videos:
            settings["video_prompt_type"] = "I"
        return settings

    if variant == "v2v":
        settings["image_refs"] = images[:1]
        return settings

    raise RefError(f"Unknown plan variant: {variant}")


def describe() -> List[Dict[str, Any]]:
    """Human-readable capability table, used by /wangp/capabilities and docs."""
    rows = []
    for key, cap in CAPS.items():
        rows.append({
            "model": key,
            "checkpoint": cap["model_type"],
            "max_images": cap["max_images"],
            "max_videos": cap["max_videos"],
            "multi_ref_checkpoint": cap["multi_ref_model_type"],
            "multi_ref_max_images": cap["multi_ref_max_images"],
            "images_and_video_together": cap["multi_ref_with_video"],
            "notes": cap["notes"],
        })
    return rows
