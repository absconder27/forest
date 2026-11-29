# GrandeClip Brand Tokens

Complete brand specification for the GrandeClip presentation template.
**All values below are extracted directly from the official `그란데클립 구글프레젠테이션 양식(AI 가이드).pptx`** — not approximations. See `assets/reference-template.pptx` for the source.

## Colors

### Primary Theme Palette (from theme XML)

| Name | Hex (no #) | Role | Usage |
|------|-----------|------|-------|
| Blue (Primary) | `1D46F3` | Accent 1 | Main accent, pill badges, primary highlights |
| Red | `FE5757` | Accent 2 | Alerts, emphasis, data highlights |
| Pink (Hot) | `FE0061` | Accent 3 | Tertiary accent, decorative |
| Purple | `A905B7` | Accent 4 | Secondary accent, category differentiation |
| Purple (Variant) | `7030BD` | Accent 5 | Alternate purple |
| Blue (Dark) | `3C4EBC` | Accent 6 | Alternate/shadow blue |
| Hyperlink | `5352F5` | Link | Links |

### Emphasis Palette (documented on template's slide 2 — "강조 색상")

The template explicitly shows these 4 colors as the "emphasis colors" staff can pick from:

| Name | Hex (no #) | Usage |
|------|-----------|-------|
| Purple | `A905B7` | Emphasis color 1 |
| Blue (Alt) | `4B62E6` | Emphasis color 2 — softer blue variant for UI/body emphasis |
| Red | `FE5757` | Emphasis color 3 |
| Pink | `FF4E81` | Emphasis color 4 — softer pink for UI/body emphasis |

**Rule of thumb:** Use theme accent `#1D46F3` for primary brand moments (pill, CTAs, large elements). Use `#4B62E6` / `#FF4E81` for softer in-content emphasis.

### Neutral Palette

| Name | Hex (no #) | Usage |
|------|-----------|-------|
| Dark Text | `222222` | Primary body text, titles, page numbers |
| Light BG | `F0F0F0` | Alternate slide background (theme bg2) |
| White | `FEFFFF` / `FFFFFF` | Primary content slide background, cards |
| Gray Mid | `666666` | Secondary/supporting text |
| Gray Light | `BFBFBF` | Visited links, muted text |

### Color Rules

- Use **Blue `#1D46F3`** as the dominant brand color for pills, CTAs, primary circles, emphasis borders
- Purple / Red / Pink are supporting accents — use sparingly, one or two per slide
- Content slides use **white** (`#FFFFFF`) background
- Dark backgrounds are **optional** for cover/closing slides (template's cover uses hero image + white card, not a flat dark background)
- Text emphasis uses **Blue color**, not bold or underline

## Typography

### Font Families (MANDATORY rule from template's own guide slide)

| Size threshold | Font | Scope |
|----------------|------|-------|
| **36pt and above** | **Montserrat** | English AND Korean |
| **Below 36pt** | **Open Sans** | English AND Korean |

**Minimum font size for presentation use: 12pt.**

The template explicitly states: *"발표용 자료시 최소 폰트 사이즈 12pt 유지"* (keep a minimum of 12pt for presentation materials) and *"발표 자료에 사용된 서체를 기기에 다운로드 및 적용해두셔야 폰트가 깨지지 않습니다"* (both fonts must be installed on the device or PDF export is recommended to avoid font breakage).

Montserrat and Open Sans are embedded in the template's own `ppt/fonts/` folder, so they travel with any `.pptx` file. When generating via PptxGenJS, assume these fonts are available on the user's system or distribute the generated file as a PDF.

### Font Sizes (from actual template slides)

| Element | Size | Weight | Font | Color |
|---------|------|--------|------|-------|
| Cover hero title | 36pt+ | Bold | Montserrat | White / Dark |
| Cover title (Korean) | 24pt | Bold | Open Sans | Dark |
| Slide title (standard) | 36pt+ | Bold | Montserrat | Dark `222222` |
| Slide subtitle | 24pt | Bold | Open Sans | Dark |
| Section label (tiny) | 8pt | Bold | Open Sans | Dark `222222` |
| Content card title | 14pt | Bold | Open Sans | Dark `222222` |
| Body text | 10–12pt | Regular | Open Sans | Dark `222222` or Gray `666666` |
| Pill badge text | 12pt | Regular | Open Sans | White (on blue pill) |
| Page number | 8pt | Regular | Open Sans | Dark `222222` |
| Stat callouts | 40–48pt | Bold | Montserrat | Brand accent |

### Typography Rules

- Korean and English use the **same font family** (Montserrat ≥36pt, Open Sans <36pt)
- Line spacing: 1.3–1.5× for body text
- Left-align body text; center only titles, pill badges, and stat callouts
- Use bold sparingly within body text — prefer color (Blue) for emphasis

## Layout

### Slide Dimensions

- Layout: **PptxGenJS `LAYOUT_WIDE`** — 13.333" × 7.5" (confirmed: `cx=12192000`, `cy=6858000` EMU)
- DO NOT use `LAYOUT_16x9` (10" × 5.625") — coordinates will not match the template
- Slide edges: content should stay within a ~0.67" safe margin from top/bottom, ~1.1" from left

### Structural Elements (from template masters)

| Element | Specification |
|---------|--------------|
| Header logo (content slides) | grandeclip wordmark PNG, TOP-RIGHT, x: 12.382, y: 0.234, w: 0.692, h: 0.249 |
| Header logo (cover/alt layouts) | grandeclip wordmark PNG, TOP-LEFT, x: 0.345, y: 0.284, w: 0.692, h: 0.249 |
| Page number | 8pt Open Sans, bottom-right at x: 12.394, y: 7.051, w: 0.800, h: 0.574 |
| Section label (top-left) | 8pt Bold Open Sans, placed at left side ~y: 0.209, w: ~3.28 |
| "Presentation Title" header | 8pt Bold Open Sans, positioned at x: 9.107, y: 0.209 (opposite the logo) |

**No accent bars** — the template has NO full-bleed colored strips on edges. Brand identity comes from logo, color accents in content, and typography.

### Header Logo Rule (MANDATORY)

**The grandeclip logo MUST appear on every content slide.**

- **Default position:** TOP-RIGHT — `x: 12.382, y: 0.234, w: 0.692, h: 0.249` (inches)
- **Alternate position (cover/alt layouts):** TOP-LEFT — `x: 0.345, y: 0.284` (same w/h)
- **Logo asset:** `assets/logo.png` (128 × 46 PNG, extracted from the template)
- **Cover slide:** logo NOT shown in the cover header — the cover uses a hero image + white card treatment instead
- **Fallback:** if `assets/logo.png` is missing, use `addHeaderLogo()`'s text fallback — see `pptxgenjs-guide.md`

### Page Number Rule (MANDATORY on content slides)

- **Exact position:** `x: 12.394, y: 7.051, w: 0.800, h: 0.574` (inches, top-left anchor)
- **Font:** Open Sans, Regular, 8pt
- **Color:** Dark (`#222222`)
- **Alignment:** center / middle, with internal padding ~0.1"
- The template uses the `‹#›` slide number field; PptxGenJS renders this via `slideNumber: true` option on the slide.

### Spacing

| Between | Gap |
|---------|-----|
| Content blocks | 0.3–0.5" |
| Cards in a row | 0.3–0.4" |
| Sections vertically | 0.5–0.67" |
| Card internal padding | 0.3" |

### Card Styles

Cards in the template use:
- Background: white or very light gray (`#F0F0F0`)
- Optional colored top-bar inside card (NOT edge-to-edge)
- Optional shadow: outer, blur 4, offset 2, opacity 0.08
- Internal padding: 0.3" on all sides

## Cover Slide Anatomy (slide1 of reference template)

The GrandeClip cover is **not** a flat dark slide — it's a photo-driven layout:

| Element | Position (in) | Size (in) | Details |
|---------|--------------|-----------|---------|
| Hero image (full-bleed top) | x: 0, y: 0 | w: 13.333, h: 4.400 | Fills top ~59% of slide. JPG asset, editable per-deck. |
| White card (overlaps hero) | x: 1.115, y: 3.750 | w: 11.101, h: 3.379 | Fills bottom portion, overlaps hero by 0.650" |
| Pill badge (version/date) | x: 5.283, y: 4.400 | w: 2.767, h: 0.358 | Rounded rect, 50% radius (full pill), fill `#1D46F3` @ 80% alpha, no border |
| Pill text | centered in pill | | Open Sans 12pt regular, white, e.g. "그란데클립 디자인 2023.08" |
| Main title | inside white card | | Open Sans 24pt bold, dark `#222222` (e.g. "사내 프레젠테이션 문서 양식 가이드") |
| Subtitle line 1 | below title | | Open Sans 12pt **bold**, dark (intro line) |
| Subtitle line 2 | below subtitle 1 | | Open Sans 12pt regular, dark (continuation line) |
| Page number "1" | bottom-right | x: 12.394, y: 7.051 | Open Sans 8pt regular, dark `#222222` |

**Note:** The cover also has the logo in the top-left (via master) at `x: 0.345, y: 0.284`.

## Slide Structure Templates

### Content slide (standard)
```
[Section label "Presentation Title" 8pt bold, top-left]        [Logo top-right]
[Main title 36pt+ Montserrat bold OR 24pt Open Sans bold]
[Content area]
                                                              [Page number bottom-right]
```

### Cover slide
```
[HERO IMAGE - full width, top 59% of slide, pre-cropped to 3.030:1]
            [White card overlaps hero bottom]
            [   Pill badge "버전/날짜" - centered at card top edge   ]
            [   Main title (Open Sans 24pt bold)   ]
            [   Subtitle line 1 (12pt bold)        ]
            [   Subtitle line 2 (12pt regular)     ]
                                                              [Page number]
```
**Note:** cover slide does NOT include the grandeclip logo. The logo appears only on content slides (top-right).

### Closing slide
- Not present as a formal master — the template's closing can reuse the cover layout, OR use a simple content slide with a large "감사합니다" title. Keep it simple and logo-consistent with content slides.

## Color & Font Cheat Sheet

```js
// Copy-paste palette for PptxGenJS generation
const BLUE = "1D46F3";       // Primary theme accent
const BLUE_ALT = "4B62E6";   // Softer blue for in-content emphasis
const RED = "FE5757";
const PINK_HOT = "FE0061";
const PINK = "FF4E81";       // Softer pink for in-content emphasis
const PURPLE = "A905B7";
const DARK_TEXT = "222222";
const GRAY = "666666";
const LIGHT_BG = "F0F0F0";
const WHITE = "FFFFFF";

// Fonts — MANDATORY threshold rule
const TITLE_FONT = "Montserrat";  // 36pt and above
const BODY_FONT = "Open Sans";    // below 36pt
const MIN_FONT_SIZE = 12;         // never go below 12pt
```
