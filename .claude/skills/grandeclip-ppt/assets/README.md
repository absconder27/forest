# GrandeClip Skill Assets

This folder holds the brand assets the generation script depends on at runtime.

## Files

### `logo.png` (REQUIRED)
The grandeclip wordmark. 128 × 46 PNG with transparent background, extracted directly from the official template (`ppt/media/image1.png`). The skill embeds this on content slides only at:
- Content slides: `x: 12.382, y: 0.234, w: 0.692, h: 0.249` (top-right)
- **Cover slide: no logo** (per brand preference)

If this file is missing, the skill falls back to a text-based pill rendering of "grandeclip" — usable but not brand-perfect.

### `cover-hero.jpg` (DEFAULT)
The default cover hero image — the grande architectural photograph, **pre-cropped to 2048 × 676 JPEG (aspect 3.030:1)** to match the cover frame exactly. Extracted from the template's slide 1 (`ppt/media/image2.jpg`, originally 2048×1365) and center-cropped. Use this as the default cover when no other hero is specified.

**When overriding per deck:** the replacement image MUST also be pre-cropped to 3.030:1 aspect (e.g. 2048×676, 3000×990). Do not rely on PptxGenJS `sizing: cover` — it stretches unreliably across renderers.

### `reference-template.pptx`
The full official GrandeClip template (`그란데클립 구글프레젠테이션 양식(AI 가이드).pptx`) — 30 slides covering covers, agendas, content layouts, charts, stats, timelines, and more. Use this as the source of truth for any design questions:

```bash
# View all slide thumbnails
python <pptx-skill>/scripts/thumbnail.py reference-template.pptx

# Extract text content
python -m markitdown reference-template.pptx

# Unpack XML for exact coordinates / colors / fonts
python <pptx-skill>/scripts/office/unpack.py reference-template.pptx unpacked/
```

When in doubt about a layout or coordinate, parse the corresponding slide in this template directly rather than guessing.
