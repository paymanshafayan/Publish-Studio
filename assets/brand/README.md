# Brand assets

## `bazino-logo.png`
The official BAZINO logo mark (2026 revision) supplied by the account owner on
2026-12-04: a neon "B" glyph with a cyan → blue → magenta gradient, a glowing
outline, and a small rounded left rail. 1024×1024, transparent background.

**This file is the single source of truth for the brand mark.** The carousel
lockup (`carousel-template-v2/bazino-lockup-top.png`) is generated from it by
`carousel-template-v2/tools/rebuild_templates.py`.

## Rebuilding every template image

Run from the repository root:

```bash
python carousel-template-v2/tools/rebuild_templates.py
```

That rewrites, in place:

| File | What changes |
| --- | --- |
| `carousel-template-v2/bazino-lockup-top.png` | canonical lockup, 424×116 |
| `ig-carousel/bazino-lockup-top.png` | same file, used by the ig-carousel renderer |
| `carousel-template-v2/BAZINO-carousel-template-sheet-v2.jpg` | five sample panels + typography panel |
| `carousel-template-v2/chosen-cover-preview.jpg` | cover preview lockup |
| `carousel-df4/slides/*.jpg` | 9 slides re-rendered from `render_codes.py` |
| `ig-carousel/slide-*.png` | 7 slides re-rendered from `tools/generate_carousel_v2.py` |
| `carousel-df4/preview-contact-sheet.jpg` | contact sheet rebuilt from the fresh slides |

Requirements: Python 3 with Pillow and numpy.
