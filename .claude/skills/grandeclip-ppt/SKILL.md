---
name: grandeclip-ppt
description: "Create professional presentations following the GrandeClip (그란데클립) brand template. Trigger whenever the user wants to make a PPT, presentation, slide deck, pitch deck, or any .pptx file for internal use. Also trigger when the user mentions '그란데클립', '사내 발표', '프레젠테이션', '슬라이드', or wants a company-branded presentation. This skill handles the entire PPT creation workflow: understanding the user's content needs, selecting appropriate layouts, and generating a brand-accurate .pptx file automatically."
---

# GrandeClip PPT Generator

Create presentations that follow GrandeClip's official brand guidelines. **All brand values in this skill are extracted directly from the official GrandeClip Google Slides template** (`assets/reference-template.pptx`) — not approximations.

## When to Use

- User wants to create any PPT, slides, or presentation
- User mentions 사내 발표, 프레젠테이션, 슬라이드, 피치덱
- User wants a branded company presentation
- User asks to make a deck for a meeting, review, or proposal

## Workflow

### Step 1: Understand the Request

Ask the user for:
- **Topic/purpose**: What is this presentation about?
- **Audience**: Who will see this? (internal team, leadership, external partners, investors)
- **Slide count preference**: How many slides? (default: 8–12)
- **Key content points**: What sections or points to cover?
- **Cover customization** (optional): hero image swap? custom pill text (e.g. version/date)?

If the user provides enough context upfront, skip the questions and proceed.

### Step 2: Plan the Slide Structure

Based on the content, plan each slide with:
- Slide type (cover / agenda / content / stat / chart / closing — see `references/layouts.md`)
- Title and key content for each slide
- Which visual treatment to use

Present the outline to the user for confirmation before generating.

### Step 3: Generate the PPT

**Read these references before writing generation code:**

1. `references/layouts.md` — **MANDATORY READ.** The 30-slide layout catalog. Every content slide MUST use one of these layouts.
2. `references/brand-tokens.md` — complete color/font/spacing spec (exact values from template)
3. `references/cover-layout.md` — cover slide anatomy
4. `references/pptxgenjs-guide.md` — PptxGenJS helpers and implementation patterns

**Use the pre-built layout helpers in `assets/layout-helpers.js`** — all 30 template layouts are implemented:

```js
const { makeHelpers } = require("./path/to/grandeclip-ppt/assets/layout-helpers");
const h = makeHelpers(pres, { logoPath, heroPath });

// --- Covers & chrome ---
h.createCoverSlide({ ... });                     // #1  Cover (hero + card + pill)
h.createBrandGuideSlide({ ... });                // #2  Brand guide (fonts + palette)
h.createClosingPhotoSlide({ ... });              // #3  Back-cover w/ hero photo
h.createClosingSimpleSlide({ ... });             //     Minimal "감사합니다." closing

// --- Agenda / section dividers ---
h.createAgendaTimeline({ ... });                 // #4  Agenda with time columns
h.createAgendaAltSlide({ ... });                 // #5  3 agenda cards (no big title)
h.createSectionDivider({ ... });                 // #6  Numbered section divider
h.createSectionIntro({ variant: 7|8|9|10|11 });  // #7–#11 Section + imagery (5 variants)

// --- Content workhorses ---
h.createTwoColBulletsSlide({ ... });             // #12 ⭐ most common — 2-col bullets
h.createBulletsImageSlide({ ... });              // #13 Bullets | Image
h.createImageBulletsSlide({ ... });              // #14 Image | Bullets
h.createGrid6Slide({ ... });                     // #15 6-box overview grid
h.createHierarchicalBulletsSlide({ ... });       // #16 Long outline w/ sub-bullets
h.createTableSlide({ ... });                     // #17 Data table (blue header row)
h.createStatCirclesSlide({ ... });               // #18/#19 Stat circles (photoPath opt.)

// --- Diagrams (#20-#22) ---
h.createVennSlide({ ... });                      // #20 4-circle Venn diagram
h.createPieQuadrantSlide({ ... });               // #21 Pie-quadrant, one emphasized
h.createNestedCirclesSlide({ ... });             // #22 Nested concentric circles

// --- Data visualization (#23-#30) ---
h.createDonutCardsSlide({ ... });                // #23 4 colored donut cards (KPIs)
h.createDonutRowSlide({ ... });                  // #24 4 blue donuts in a row
h.createBarBlocksSlide({ ... });                 // #25 Ranked bar blocks
h.createStaircaseCardsSlide({ ... });            // #26 Ascending stat cards, one emphasized
h.createPieListSlide({ ... });                   // #27 Pie chart + side list of deltas
h.createTwoPanelSlide({ ... });                  // #28 Two data panels side-by-side
h.createLineChartSlide({ ... });                 // #29 Line chart (native pptx chart)
h.createPictogramSlide({ ... });                 // #30 Pictogram rows (population share)
```

All helpers implement layouts from the template with exact coordinates extracted via python-pptx. **Do not re-derive coordinates or invent new layouts** — use the helpers. If you need something truly novel, port it from the template XML following the same coordinate pattern, and add it as a new helper.

Write a Node.js script that:
1. `const pres = new pptxgen(); pres.layout = "LAYOUT_WIDE";` — MANDATORY
2. `const h = makeHelpers(pres, { logoPath, heroPath });`
3. For each slide, call the appropriate helper with content parameters
4. `pres.writeFile({ fileName: "..." })`

### Step 4: QA and Deliver

Follow the pptx skill's QA process:
1. Convert to images and visually inspect
2. Fix spacing, overlap, or alignment issues
3. Present the final file to the user

## MANDATORY Brand Rules

These are non-negotiable rules extracted from the official template:

1. **Font threshold rule** (from the template's own guide slide):
   - **36pt and above → Montserrat**, bold, Korean and English
   - **Below 36pt → Open Sans**, Korean and English
   - **Minimum size: 12pt** (never smaller for presentation use)

2. **Slide dimensions**: `LAYOUT_WIDE` (13.333" × 7.5"). Never use `LAYOUT_16x9`.

3. **Logo on every content slide**:
   - Position: `x: 12.382, y: 0.234, w: 0.692, h: 0.249` (TOP-RIGHT)
   - Asset: `assets/logo.png`
   - Not shown on the cover (cover has its own treatment)

   **Top chrome labels (optional, per-slide):**
   - `sectionLabel` (top-left, `x: 0.22, y: 0.21`, 8pt Open Sans bold, `#222222`) — current section status, e.g. `"01. 모델 라인업"`
   - `presentationLabel` (top-right, `x: 8.95, y: 0.21`, right-aligned, 8pt Open Sans bold, `#222222`) — deck title, e.g. `"Claude 최근 동향 2026"`
   - Pass these to every content helper. They render via `addSectionLabel` / `addPresentationLabel` and leave appropriate spacing from the logo.
   - Not shown on cover (#1), simple closing, or Section Intro variant 11 (dark hero would obscure the left label).

4. **Page number on every content slide**:
   - Position: `x: 12.394, y: 7.051, w: 0.800, h: 0.574` (bottom-right)
   - Font: Open Sans 8pt regular, color `#222222`

5. **No accent bars** on slide edges. The template is clean-edged — brand identity comes from logo, color in content, and typography.

6. **Primary blue is `#1D46F3`** (theme accent 1). Use this for pills, CTAs, primary highlights. `#4B62E6` is a documented softer alternate for in-content emphasis.

## Brand Quick Reference

| Element | Specification |
|---------|--------------|
| Primary Blue | `#1D46F3` |
| Alt Blue (emphasis) | `#4B62E6` |
| Purple | `#A905B7` |
| Red | `#FE5757` |
| Pink (Hot) | `#FE0061` |
| Pink (Soft) | `#FF4E81` |
| Title Font | Montserrat (36pt+, Bold) |
| Body Font | Open Sans (<36pt) |
| Min Font Size | 12pt |
| Slide Layout | `LAYOUT_WIDE` (13.333" × 7.5") |
| Header Logo | `assets/logo.png`, top-right `x:12.382, y:0.234, w:0.692, h:0.249` |
| Page Number | Open Sans 8pt regular, bottom-right `x:12.394, y:7.051` |

## Cover Slide (CRITICAL — photo-driven, not flat dark)

The official cover is NOT a flat dark slide. It's a hero-photo layout with a white card overlay. See `references/cover-layout.md` for exact anatomy:

- Full-bleed hero image (top 4.4"). **Pre-crop source to 3.030:1 aspect (e.g. 2048×676)** — do not rely on `sizing: cover`
- White card overlapping the hero bottom by 0.65"
- Blue pill badge at the top edge of the white card (version/date tag)
- Main title (Open Sans 24pt bold) + 2-line subtitle (12pt bold + 12pt regular)
- **No logo on the cover.** Page number bottom-right. The logo appears only on content slides (top-right)

## Assets

- `assets/logo.png` — the grandeclip wordmark (128×46 PNG, extracted from the official template)
- `assets/cover-hero.jpg` — the default grande architectural photo for the cover (swap-in per deck)
- `assets/layout-helpers.js` — REQUIRED. All slides must be built via the helpers in this module.
- `assets/crop-image.py` — center-crop helper invoked automatically by layout-helpers.js.
- `assets/reference-template.pptx` — the full source template (30 slides) for reference lookups. Use the pptx skill's unpack/thumbnail tools on this if the brand docs don't answer a question.

## Image pipeline (automatic aspect fit)

When you source images for a deck — from web research, user uploads, image generation, screenshots, anywhere — **just pass the local file path to the helper**. The helpers auto-crop every image to match the target box aspect ratio via `crop-image.py` (PIL center crop), so images never appear stretched.

Examples:
- `createCoverSlide()` crops hero image to 13.333 × 4.400 (3.030:1)
- `createBulletsImageSlide({ imagePath })` crops to 5.17 × 3.63 (~1.424:1)
- `createImageBulletsSlide({ imagePath })` crops to 6.28 × 4.50 (~1.396:1)

What you need to do:
1. Save the image to disk first (if fetched from the web, download it to a local file)
2. Pass the local path to the helper — no manual resizing needed
3. The helper caches cropped images by content hash in the OS temp dir, so the same input image is cropped at most once per run

If PIL is unavailable on the host, the helper falls back to using the original image and prints a warning; in that rare case pre-crop the image yourself.

For complete specifications, read:
- `references/brand-tokens.md` — colors, fonts, spacing, structural rules
- `references/cover-layout.md` — cover slide anatomy with exact coordinates
- `references/layouts.md` — content slide layout options
- `references/pptxgenjs-guide.md` — PptxGenJS helpers and code patterns
