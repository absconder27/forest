# GrandeClip Layout Catalog (30 slides)

This is the **full catalog** of layouts in the official grandeclip template (`assets/reference-template.pptx`). When generating new decks, **select a layout from this catalog** for each content slide. Do NOT invent new layouts.

**All 30 layouts ship as PptxGenJS helper functions** (`assets/layout-helpers.js`). Every helper is built with exact coordinates extracted from the official template via python-pptx. Use the helpers — do not re-derive coordinates.

## Layout Index

| # | Slide | ID | Use when… | Helper |
|---|-------|-----|-----------|--------|
| 1 | Cover | `cover` | Opening slide | ✅ `createCoverSlide()` |
| 2 | Brand guide | `brand-guide` | Internal reference only (fonts + palette) | ✅ `createBrandGuideSlide()` |
| 3 | Closing photo | `closing-photo` | Back cover with hero photo | ✅ `createClosingPhotoSlide()` |
| — | Closing (simple) | `closing-simple` | Minimal "감사합니다." end slide | ✅ `createClosingSimpleSlide()` |
| 4 | Agenda timeline | `agenda-timeline-3col` | Agenda with time columns (3–4 items) | ✅ `createAgendaTimeline()` |
| 5 | Agenda alt | `agenda-timeline-alt` | Agenda cards without big title | ✅ `createAgendaAltSlide()` |
| 6 | Section divider (numbers) | `section-divider` | Starts a new section with numbered outline, current section highlighted blue | ✅ `createSectionDivider()` |
| 7–11 | Section dividers + imagery | `section-divider-*` | Section starts with photos/quote | ✅ `createSectionIntro({ variant: 7\|8\|9\|10\|11 })` |
| 12 | Title + 2-col bullets | `title-two-col-bullets` | **Most common content slide.** Two parallel bullet lists | ✅ `createTwoColBulletsSlide()` |
| 13 | Title + bullets left, image right | `title-bullets-image` | Content with supporting visual | ✅ `createBulletsImageSlide()` |
| 14 | Title + image left, bullets right | `title-image-bullets` | Content with visual, image-first reading | ✅ `createImageBulletsSlide()` |
| 15 | Title + 6-grid boxes | `title-grid-6` | Company overview with 6 labeled sections | ✅ `createGrid6Slide()` |
| 16 | Title + hierarchical bullets | `title-hierarchical-bullets` | Long outline with sub-bullets | ✅ `createHierarchicalBulletsSlide()` |
| 17 | Title + table | `title-table` | Data table with blue header row | ✅ `createTableSlide()` |
| 18 | Big title + 3 stat circles | `big-title-stat-circles` | ROI/impact stats with dominant title | ✅ `createStatCirclesSlide()` |
| 19 | (variant of 18) | same | Same layout, different photo | ✅ `createStatCirclesSlide({ photoPath })` |
| 20 | Big title + Venn diagram | `big-title-venn` | Intersection / overlap concept (4 circles) | ✅ `createVennSlide()` |
| 21 | Big title + pie-quadrant | `big-title-pie-quadrant` | 4-way breakdown, one emphasized | ✅ `createPieQuadrantSlide()` |
| 22 | Big title + nested circles | `big-title-nested-circles` | Hierarchy / containment (concentric rings) | ✅ `createNestedCirclesSlide()` |
| 23 | Title + 4 donut cards (colored) | `title-donut-cards` | 4 metrics, each a colored donut card | ✅ `createDonutCardsSlide()` |
| 24 | Title + 4 blue donuts | `title-donut-row` | 4 KPIs in a single row | ✅ `createDonutRowSlide()` |
| 25 | Graph title + bar blocks | `graph-bar-blocks` | Ranked values | ✅ `createBarBlocksSlide()` |
| 26 | Graph title + staircase stat cards | `graph-stat-cards` | Progression with one emphasized tier | ✅ `createStaircaseCardsSlide()` |
| 27 | Title + pie + side list | `title-pie-list` | Monthly report pie + deltas (native pptx pie) | ✅ `createPieListSlide()` |
| 28 | Title + 2 panels | `title-two-panel` | Two data panels side-by-side | ✅ `createTwoPanelSlide()` |
| 29 | Graph title + line chart | `graph-line` | Trend over time (native pptx line chart) | ✅ `createLineChartSlide()` |
| 30 | Title + pictogram rows | `title-pictogram` | Population / share visualization | ✅ `createPictogramSlide()` |

## Global Chrome (every content slide)

All content slides share this chrome (extracted from slide masters):

```
Top-left:      section label (opt.)       x:0.22  y:0.21  (8pt Open Sans bold, #222222)
Top-right:     presentation label (opt.)  x:8.95  y:0.21  w:3.26 h:0.25 (right-aligned, 8pt Open Sans bold, #222222)
Top-right:     grandeclip logo            x:12.382 y:0.234 w:0.692 h:0.249
Main title:    slide title                x:0.40  y:0.61  w:9.72 h:0.59  (~28pt bold, Montserrat)
Bottom-right:  page number                x:12.394 y:7.051 w:0.800 h:0.574 (Open Sans 8pt regular)
```

NOTE on chrome: The cover slide (#1), the minimal closing, and Section Intro variant 11 (dark hero) have NO logo / section label. Content slides render:
- `addHeaderLogo(slide)` — always
- `addPageNumber(slide, n)` — always
- `addSectionLabel(slide, "01. 섹션")` — when `sectionLabel` param is provided
- `addPresentationLabel(slide, "Deck Title")` — when `presentationLabel` param is provided

The section label is the current-section status (e.g. `"03. 비즈니스 & 시장"`); the presentation label is the deck title (e.g. `"Claude 최근 동향 2026"`). Both are 8pt Open Sans bold in `#222222` and sit in the chrome band above the content area. Pass them through every helper so each slide displays full context.

Use the helpers `addHeaderLogo(slide)`, `addPageNumber(slide, n)`, `addSlideTitle(slide, "제목")`, `addSectionLabel(slide, label)`, `addPresentationLabel(slide, label)` for manual chrome rendering — though the layout helpers handle all of this automatically.

## Key Layouts — detailed anatomy

The layouts below are the workhorses. All other helpers follow the same coordinate-extraction pattern — inspect `assets/layout-helpers.js` for their exact geometry.

### 1. Cover — `createCoverSlide()`
See `cover-layout.md`. Photo-driven, white card + pill.

### 4. Agenda Timeline — `createAgendaTimeline()`

```
                                                                 [logo]
Agenda Timeline   ← 28pt Montserrat bold
═══════════════════════════════════════════════════════════════════  ← blue line y=2.68
  09:00am    |   09:30am    |   09:40am       ← time headers y=2.83 (14pt bold)
┌───────────┐ ┌───────────┐ ┌───────────┐
│ Welcome   │ │ About us  │ │ Section   │    ← Column titles y=3.64 (14pt bold)
│ 1. …      │ │ 1. …      │ │ 1. …      │    ← 11pt regular body
│ 2. …      │ │ 2. …      │ │           │
└───────────┘ └───────────┘ └───────────┘
                                              [n]
```

Coordinates (from slide 4 XML):
- Title block: `x:1.11 y:1.03 w:10.01 h:1.37`
- Blue divider line: `x:2.22 y:2.68 w:10.00 h:0.02` (thin rectangle, fill=BLUE)
- Time labels: `y:2.83 h:0.32, w:2.38` at `x: 1.38, 4.23, 7.10, (9.96)`
- Columns: `y:3.64 h:3.22 w:2.86` at `x: 1.11, 3.97, 6.82, (9.68)` (title 14pt bold + body bullets)
- Supports 3 or 4 columns.

### 6. Section Divider — `createSectionDivider()`

```
                                                                 [logo]

                                       01.  현재 섹션 제목          ← BLUE (current)
                                       02.  다음 섹션 제목          ← light gray
                                       03.  …                      ← light gray
                                       04.  …                      ← light gray

                                              [n]
```

Coordinates (from slide 6 XML):
- Number-list block: `x:6.67 y:1.45 w:5.55 h:4.35`
- Each row: ~1.0" tall. Numbers in Montserrat 20pt bold.
- Current number row: BLUE (`#1D46F3`), others: gray (`#BBBBBB`)

### 12. Two-Column Bullets — `createTwoColBulletsSlide()` ⭐

**The most common content slide.**

```
                                                                 [logo]
Title here   ← 28pt Montserrat bold

  Col Title 1              Col Title 2
  ● bullet 1 …             ● bullet 1 …
  ● **bullet 2 (BLUE)**    ● bullet 2 …
  ● bullet 3 …             ● bullet 3 …

                                              [n]
```

Coordinates (from slide 12 XML):
- Title: `x:0.40 y:0.61 w:9.72 h:0.59`
- Left column: `x:1.11 y:2.06 w:5.17 h:3.63` (col title 14pt bold, bullets 11pt)
- Right column: `x:7.05 y:2.06 w:5.17 h:3.63`
- Bullets use filled circle markers. **Zero or one** bullet per slide may be emphasized in BLUE bold (not more — it's for drawing the eye).

### 13. Bullets + Image Right — `createBulletsImageSlide()`

Same chrome + title as #12. Left column is bullets; right column is replaced by a full-height image at approximately `x:7.05 y:2.06 w:5.17 h:3.63` (cropped to fit).

### 14. Image Left + Bullets Right — `createImageBulletsSlide()`

- Image (full-bleed left): `x:0 y:2.06 w:6.28 h:4.50`
- Bullets (right): `x:7.05 y:2.06 w:5.17 h:3.36` (col title 12pt bold, bullets 11pt)

### 17. Table — `createTableSlide()`

```
                                                                 [logo]
Table caption line here   ← 28pt Montserrat bold (may wrap)
─────────────────────── blue line above table ─────────────────────
 | 시장구분 | 정의        | 시장규모 | 특징                             |
 | B2C     | …           | …       | …                               |
 | B2B     | …           | …       | …                               |
 | B2G     | …           | …       | …                               |
                                              [n]
```

Coordinates (from slide 17 XML):
- Blue header line: `x:2.22 y:2.68 w:10.00 h:0.02`
- Header row: `y:2.21 h:0.40` (12pt bold)
- Body rows: `y:2.71, 4.03, 5.36` each `h:1.32`
- Column widths (sample — adjust to content): `0.85, 2.98, 1.74, 5.55` (total ~11.12")
- Column starts: `x: 1.13, 1.94, 4.92, 6.66`
- Header row: light-blue fill (`#E8EEFE`). First column: bold cells.

### 18. Big Title + 3 Stat Circles — `createStatCirclesSlide()`

```
Title                                          ╭─ 2.10 BLUE ─╮
here   ← 48pt Montserrat bold                  │    Title    │
                                               │    $2300    │
                                               ╰─────────────╯
                                                    ╭─1.61 DARK─╮
                                                    │   Title   │
                                                    │   $1450   │
                                                    ╰───────────╯
  The Once-Only Principle
  Faucibus sed pretium. Ridiculus…    ╭─1.61 CORAL─╮
                                      │   Title    │
                                      │   $2169    │
                                      ╰────────────╯
                                              [n]
```

Coordinates (from slide 18 XML):
- Title "Title here": `x:1.12 y:1.03 w:10.01 h:1.02` (48pt Montserrat bold, 2-line wrap)
- Description block: `x:1.11 y:3.77 w:5.57 h:2.05` (13pt bold heading + 11pt body)
- Big circle (BLUE `#1D46F3`): `x:10.12 y:1.71 w:2.10 h:2.10`
- Mid circle (DARK `#2D2D2D`): `x:8.89 y:3.48 w:1.61 h:1.61`
- Bottom circle (CORAL `#FE5757`): `x:10.37 y:4.72 w:1.61 h:1.61`
- Each circle has a small "Title" label (white, 10pt) above a large value (white, 24pt bold)

## Layout Selection Rules

When generating content slides, **match the content shape to the layout**:

| Content shape | Use layout |
|---------------|-----------|
| Agenda / table of contents | #4 `createAgendaTimeline` or #5 `createAgendaAltSlide` |
| New section start | #6 `createSectionDivider` or #7–#11 `createSectionIntro` |
| Two-sided comparison (e.g. 현재 vs 이상) | #12 `createTwoColBulletsSlide` |
| 3 pillars / 3 features | #12 (extended to 3 cols) or #13 if visual-heavy |
| Single topic with visual | #13 `createBulletsImageSlide` or #14 `createImageBulletsSlide` |
| Company / product overview (6 facets) | #15 `createGrid6Slide` |
| Long structured outline | #16 `createHierarchicalBulletsSlide` |
| Structured comparison (categories × attributes) | #17 `createTableSlide` |
| Key metrics / ROI stats (3 circles) | #18 `createStatCirclesSlide` |
| Intersection / overlap concept | #20 `createVennSlide` |
| 4-way breakdown, one emphasized | #21 `createPieQuadrantSlide` |
| Hierarchy / containment | #22 `createNestedCirclesSlide` |
| 4 KPIs with context | #23 `createDonutCardsSlide` |
| 4 KPIs compact | #24 `createDonutRowSlide` |
| Ranked values | #25 `createBarBlocksSlide` |
| Tier progression (one emphasized) | #26 `createStaircaseCardsSlide` |
| Pie breakdown with deltas | #27 `createPieListSlide` |
| Two parallel data panels | #28 `createTwoPanelSlide` |
| Trend over time | #29 `createLineChartSlide` |
| Population / share visualization | #30 `createPictogramSlide` |
| Closing | `createClosingPhotoSlide` (photo) or `createClosingSimpleSlide` (minimal) |

**DO NOT invent:** no custom "3 colored circles with numbers", no big CTA boxes, no novel shapes. Stick to the catalog above. If a content need doesn't fit any layout, use #12 (two-col bullets) — it's the workhorse.
