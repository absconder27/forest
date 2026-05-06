# GrandeClip Cover Layout

The official grandeclip cover is **photo-driven**, not a flat dark background. This reference specifies the exact layout extracted from the reference template (slide 1 of `그란데클립 구글프레젠테이션 양식(AI 가이드).pptx`).

## Visual Anatomy

```
┌───────────────────────────────────────────────────────────────┐
│                                                                │
│                                                                │
│                                                                │
│                  HERO IMAGE (full width)                       │  y: 0
│                  occupies top 4.4" of slide                    │
│                                                                │
│                                                                │
│         ┌─────────────────────────────────────────┐            │  ← White card starts y: 3.75
│         │                                         │            │     (overlaps hero by 0.65")
│         │             ┏━━━━━━━━━━━━━┓              │           │
│         │             ┃ pill badge   ┃             │  ← Pill at y: 4.40
│         │             ┗━━━━━━━━━━━━━┛              │           │
│         │                                          │           │
│         │         Main Title (24pt bold)           │           │
│         │                                          │           │
│         │    Subtitle line 1 (12pt bold)           │           │
│         │    Subtitle line 2 (12pt regular)        │           │
│         │                                          │           │
│         └──────────────────────────────────────────┘           │
│                                                                │
│                                                         page # │  x:12.394 y:7.051
└───────────────────────────────────────────────────────────────┘
```

## Exact Position Reference (inches, LAYOUT_WIDE 13.333 × 7.5)

### Hero Image (required)
```js
{ x: 0, y: 0, w: 13.333, h: 4.400 }
```
- Full-bleed from the slide top
- Frame aspect ratio: **3.030:1** (very wide, = 13.333 / 4.400)
- Source: `assets/cover-hero.jpg` — already pre-cropped to 2048×676 to match this frame exactly (no sizing prop needed; PptxGenJS `sizing: cover` is unreliable across renderers)
- **IMPORTANT:** When swapping in a new hero per deck, pre-crop the source image to 3.030:1 aspect ratio (e.g. 2048×676, 3000×990) before bundling. Do not rely on `sizing: cover` or PowerPoint renderers will stretch it.

### White Card (required)
```js
{ x: 1.115, y: 3.750, w: 11.101, h: 3.379, fill: { color: "FFFFFF" } }
```
- Overlaps the hero image's bottom by 0.650" (hero ends at y=4.400, card starts at y=3.750)
- No border, no shadow
- Contains all the cover text content

### Pill Badge (required)
```js
{
  shape: ROUNDED_RECTANGLE,
  x: 5.283, y: 4.400, w: 2.767, h: 0.358,
  fill: { color: "1D46F3", transparency: 20 }, // 80% alpha = 20% transparency in PptxGenJS
  line: { type: "none" },
  rectRadius: 0.179  // = h/2 for full pill shape
}
```
**Text inside pill:**
- Font: Open Sans, 12pt, regular
- Color: white (`FFFFFF`)
- Alignment: center / middle
- Example content: `"그란데클립 디자인 2023.08"` — a version tag that changes per deck iteration

### Main Title (required)
- Positioned inside the white card, below the pill
- Approximate position: `x: 1.115, y: 4.85, w: 11.101, h: 0.8`
- Font: **Open Sans 24pt bold**
- Color: `#222222`
- Alignment: center
- Example: `"사내 프레젠테이션 문서 양식 가이드"`

### Subtitle (required, 2 lines)
- Positioned below the main title
- Approximate position: `x: 1.115, y: 5.75, w: 11.101, h: 0.9`
- Line 1 font: **Open Sans 12pt bold**
- Line 2 font: **Open Sans 12pt regular**
- Color: `#222222`
- Alignment: center
- Example:
  ```
  프레젠테이션의 가독성과 경쟁력을 높이고, 제작 양식에 관한 고민을 덜어드리기 위해
  그란데클립 전용 구글 프레젠테이션 문서 양식을 공유합니다.
  ```

### Page Number (required, same as all content slides)
- Position: `x: 12.394, y: 7.051, w: 0.800, h: 0.574`
- Font: Open Sans 8pt regular, color `#222222`

## Implementation Example (PptxGenJS)

```js
function createCoverSlide(pres, opts) {
  const {
    heroImage = "assets/cover-hero.jpg",
    pillText = "그란데클립 디자인 2023.08",
    title = "사내 프레젠테이션 문서 양식 가이드",
    subtitleBold = "프레젠테이션의 가독성과 경쟁력을 높이고, 제작 양식에 관한 고민을 덜어드리기 위해",
    subtitleRegular = "그란데클립 전용 구글 프레젠테이션 문서 양식을 공유합니다.",
  } = opts;

  const slide = pres.addSlide();

  // 1. Hero image (full-bleed top)
  // Source MUST be pre-cropped to 3.030:1 aspect (e.g. 2048x676).
  // Do NOT use sizing: "cover" — renderers stretch unreliably.
  slide.addImage({
    path: heroImage,
    x: 0, y: 0, w: 13.333, h: 4.400
  });

  // 2. White card (overlaps hero bottom)
  slide.addShape(pres.shapes.RECTANGLE, {
    x: 1.115, y: 3.750, w: 11.101, h: 3.379,
    fill: { color: "FFFFFF" },
    line: { type: "none" }
  });

  // 3. Pill badge
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x: 5.283, y: 4.400, w: 2.767, h: 0.358,
    fill: { color: "1D46F3", transparency: 20 },
    line: { type: "none" },
    rectRadius: 0.179
  });
  slide.addText(pillText, {
    x: 5.283, y: 4.400, w: 2.767, h: 0.358,
    fontFace: "Open Sans", fontSize: 12, color: "FFFFFF",
    align: "center", valign: "middle", margin: 0
  });

  // 4. Main title
  slide.addText(title, {
    x: 1.115, y: 4.85, w: 11.101, h: 0.8,
    fontFace: "Open Sans", fontSize: 24, bold: true, color: "222222",
    align: "center", valign: "middle"
  });

  // 5. Subtitle (two lines with different weights)
  slide.addText([
    { text: subtitleBold, options: { bold: true, breakLine: true } },
    { text: subtitleRegular, options: { bold: false } }
  ], {
    x: 1.115, y: 5.75, w: 11.101, h: 0.9,
    fontFace: "Open Sans", fontSize: 12, color: "222222",
    align: "center", valign: "top", lineSpacingMultiple: 1.4
  });

  // 6. Page number (same helper used by content slides)
  addPageNumber(slide, 1);

  // NOTE: The cover slide does NOT carry the grandeclip logo.
  // The logo appears only on content slides (top-right) via addHeaderLogo().

  return slide;
}
```

## Per-Deck Customization Checklist

When generating a new deck, vary these per the user's request:

- [ ] **Hero image** — swap `assets/cover-hero.jpg` for a deck-appropriate photo (or let user specify)
- [ ] **Pill text** — version/date tag, e.g. "2026 Q2 전략", "제품 로드맵 2026", "브랜드 가이드 v2.1"
- [ ] **Main title** — the deck's primary subject line (24pt fits ~25–35 Korean characters per line)
- [ ] **Subtitle** — 2-line rationale/purpose statement

Keep all positioning, fonts, sizes, and the white-card treatment constant across decks.
