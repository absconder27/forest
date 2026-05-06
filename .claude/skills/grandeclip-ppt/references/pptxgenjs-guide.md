# PptxGenJS Technical Guide for GrandeClip Template

This guide contains the technical patterns for generating GrandeClip-branded PPTs using PptxGenJS.

## Setup

```bash
# Install if not already available
npm install pptxgenjs
```

```javascript
const pptxgen = require("pptxgenjs");

const pres = new pptxgen();
// IMPORTANT: Use LAYOUT_WIDE (13.333" × 7.5") to match the grandeclip Google Slides template.
// Do NOT use LAYOUT_16x9 (10" × 5.625") — the template's exact coordinates assume LAYOUT_WIDE.
pres.layout = "LAYOUT_WIDE";
pres.author = "[Author Name]";
pres.title = "[Presentation Title]";
```

### Slide Dimensions Reference

| Value | Inches |
|------|--------|
| Slide width | 13.333 |
| Slide height | 7.5 |
| Left margin (content) | ~1.07 |
| Right margin (content) | ~0.67 |
| Content width | ~11.6 |

## Brand Constants

Always define these at the top of your generation script. **Values below are from the official template's theme XML — use these exact values.**

```javascript
// Primary theme colors (no # prefix!)
const BLUE = "1D46F3";       // Primary brand blue (theme accent 1) — pills, CTAs, hero moments
const BLUE_ALT = "4B62E6";   // Softer blue documented for in-content emphasis
const PURPLE = "A905B7";
const RED = "FE5757";
const PINK_HOT = "FE0061";   // Vivid pink (theme accent 3)
const PINK = "FF4E81";       // Softer pink documented for in-content emphasis
const PURPLE_DARK = "7030BD";
const BLUE_DARK = "3C4EBC";

// Neutrals
const DARK_TEXT = "222222";
const GRAY = "666666";
const GRAY_LIGHT = "BFBFBF";
const LIGHT_BG = "F0F0F0";
const WHITE = "FFFFFF";

// Fonts — MANDATORY threshold rule from template's own guide slide
const TITLE_FONT = "Montserrat";   // 36pt and above, Korean and English
const BODY_FONT = "Open Sans";     // below 36pt, Korean and English
const MIN_FONT_SIZE = 12;          // never render text smaller than 12pt
```

**Critical:** When choosing a font face for any text, check the size:
- `size >= 36` → `fontFace: TITLE_FONT` (Montserrat)
- `size < 36` → `fontFace: BODY_FONT` (Open Sans)
- Never use a font size below 12pt.

## Common Slide Patterns

### Content Slide Header (use on every content slide)

```javascript
const path = require("path");
const fs = require("fs");

// Resolve logo path relative to this skill's assets folder.
// Adjust LOGO_PATH to match where you run the script from.
const LOGO_PATH = path.join(__dirname, "assets", "logo.png");
const HAS_LOGO = fs.existsSync(LOGO_PATH);

function addContentHeader(slide, sectionLabel, slideTitle, pageNum) {
  slide.background = { color: WHITE };

  // Tiny section label top-left (template: 8pt bold, x: ~0.4, y: ~0.21)
  if (sectionLabel) {
    slide.addText(sectionLabel, {
      x: 0.4, y: 0.2, w: 3.5, h: 0.35,
      fontFace: BODY_FONT, fontSize: 8, color: DARK_TEXT, bold: true,
      valign: "middle"
    });
  }

  // Logo top-right (MANDATORY)
  addHeaderLogo(slide);

  // Slide main title (36pt+ uses Montserrat, <36pt uses Open Sans)
  if (slideTitle) {
    slide.addText(slideTitle, {
      x: 1.115, y: 0.8, w: 10.5, h: 1.1,
      fontFace: TITLE_FONT, fontSize: 36, color: DARK_TEXT, bold: true
    });
  }

  // Page number (MANDATORY)
  addPageNumber(slide, pageNum);
}
```

### Page Number Helper (MANDATORY on every content slide)

```javascript
// Renders the page number in the bottom-right corner of a content slide.
// Coordinates match the EXACT page-number placeholder position in the template masters.
function addPageNumber(slide, pageNum) {
  slide.addText(String(pageNum), {
    x: 12.394, y: 7.051, w: 0.800, h: 0.574,
    fontFace: BODY_FONT, fontSize: 8, color: DARK_TEXT,
    align: "center", valign: "middle", margin: 0.1, wrap: false
  });
}
```

**Rules:**
- Call `addPageNumber(slide, N)` at the END of every content slide (after all content is added).
- Do NOT call it on the cover slide or closing slide.
- The page number is 1-indexed starting from slide 1 (cover = 1), so slide 2 (first content slide) shows "2".

### Header Logo Helper (MANDATORY on every content slide)

```javascript
// Renders the grandeclip logo in the top-right corner of a slide.
// If assets/logo.png exists, use the image; otherwise render a pill-shaped
// text fallback (grande + clip) so the slide is still brand-recognizable.
// Coordinates are EXACT values from the grandeclip Google Slides template.
function addHeaderLogo(slide) {
  const LOGO_X = 12.382;  // inches from left (template master exact)
  const LOGO_Y = 0.234;   // inches from top (template master exact)
  const LOGO_W = 0.692;   // inches (template master exact)
  const LOGO_H = 0.249;   // inches (template master exact)

  if (HAS_LOGO) {
    slide.addImage({
      path: LOGO_PATH,
      x: LOGO_X, y: LOGO_Y, w: LOGO_W, h: LOGO_H
    });
    return;
  }

  // --- Text fallback (used only when logo.png is missing) ---
  // Pill-shaped rounded rectangle border
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x: LOGO_X, y: LOGO_Y, w: LOGO_W, h: LOGO_H,
    fill: { color: "FFFFFF" },
    line: { color: DARK_TEXT, width: 0.75 },
    rectRadius: 0.12
  });
  // "grande" bold serif + "clip" regular serif
  slide.addText(
    [
      { text: "grande", options: { fontFace: "Georgia", bold: true, color: DARK_TEXT } },
      { text: "clip",   options: { fontFace: "Georgia", bold: false, color: DARK_TEXT } }
    ],
    {
      x: LOGO_X, y: LOGO_Y, w: LOGO_W, h: LOGO_H,
      fontSize: 8, align: "center", valign: "middle", margin: 0, wrap: false
    }
  );
}
```

**Rules:**
- Call `addHeaderLogo(slide)` automatically inside `addContentHeader()` — you never call it manually per slide.
- Do NOT call it on the cover slide or closing slide.
- If `assets/logo.png` is missing, the text fallback renders — warn the user in the final response that `assets/logo.png` should be added for brand-accurate output.

### Cover Slide (photo-driven — MATCHES template slide 1)

The official cover uses a hero image + white card overlay, NOT a flat dark background. See `cover-layout.md` for full anatomy.

```javascript
const HERO_PATH = path.join(__dirname, "assets", "cover-hero.jpg");

function createCoverSlide(pres, opts = {}) {
  const {
    heroImage = HERO_PATH,
    pillText = "그란데클립 디자인 2023.08",     // version/date tag
    title = "사내 프레젠테이션 문서 양식 가이드",
    subtitleBold = "프레젠테이션의 가독성과 경쟁력을 높이고, 제작 양식에 관한 고민을 덜어드리기 위해",
    subtitleRegular = "그란데클립 전용 구글 프레젠테이션 문서 양식을 공유합니다.",
    pageNum = 1,
  } = opts;

  const slide = pres.addSlide();

  // 1. Hero image (full-bleed top, 4.4" tall)
  // Source image MUST be pre-cropped to 3.030:1 aspect (e.g. 2048x676).
  // Do NOT rely on sizing: "cover" — renderers stretch unreliably.
  slide.addImage({
    path: heroImage,
    x: 0, y: 0, w: 13.333, h: 4.400
  });

  // 2. White card (overlaps hero bottom)
  slide.addShape(pres.shapes.RECTANGLE, {
    x: 1.115, y: 3.750, w: 11.101, h: 3.379,
    fill: { color: WHITE }, line: { type: "none" }
  });

  // 3. Pill badge (blue, 80% alpha, full-pill radius)
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x: 5.283, y: 4.400, w: 2.767, h: 0.358,
    fill: { color: BLUE, transparency: 20 },
    line: { type: "none" },
    rectRadius: 0.179
  });
  slide.addText(pillText, {
    x: 5.283, y: 4.400, w: 2.767, h: 0.358,
    fontFace: BODY_FONT, fontSize: 12, color: WHITE,
    align: "center", valign: "middle", margin: 0, wrap: false
  });

  // 4. Main title (Open Sans 24pt bold)
  slide.addText(title, {
    x: 1.115, y: 4.85, w: 11.101, h: 0.8,
    fontFace: BODY_FONT, fontSize: 24, bold: true, color: DARK_TEXT,
    align: "center", valign: "middle"
  });

  // 5. Subtitle (12pt: line 1 bold, line 2 regular)
  slide.addText([
    { text: subtitleBold,   options: { bold: true,  breakLine: true } },
    { text: subtitleRegular, options: { bold: false } }
  ], {
    x: 1.115, y: 5.75, w: 11.101, h: 0.9,
    fontFace: BODY_FONT, fontSize: 12, color: DARK_TEXT,
    align: "center", valign: "top", lineSpacingMultiple: 1.4
  });

  // 6. Page number (cover does NOT carry the grandeclip logo —
  //    the logo appears only on content slides, top-right, via addHeaderLogo())
  addPageNumber(slide, pageNum);

  return slide;
}
```

### Closing Slide

The template does NOT have a separate closing master. Use one of these patterns:

**Option A — reuse the cover layout** (recommended for formal decks): call `createCoverSlide()` with a closing message. This matches the brand's visual consistency.

**Option B — minimalist content slide** with a large centered message:

```javascript
function createClosingSlide(pres, opts = {}) {
  const { message = "감사합니다", tagline = "", pageNum } = opts;
  const slide = pres.addSlide();
  slide.background = { color: WHITE };

  if (HAS_LOGO) {
    slide.addImage({
      path: LOGO_PATH,
      x: 12.382, y: 0.234, w: 0.692, h: 0.249
    });
  }

  slide.addText(message, {
    x: 1.115, y: 2.8, w: 11.101, h: 1.4,
    fontFace: TITLE_FONT, fontSize: 48, color: DARK_TEXT, bold: true,
    align: "center", valign: "middle"
  });

  if (tagline) {
    slide.addText(tagline, {
      x: 1.115, y: 4.3, w: 11.101, h: 0.6,
      fontFace: BODY_FONT, fontSize: 14, color: GRAY,
      align: "center"
    });
  }

  if (pageNum !== undefined) addPageNumber(slide, pageNum);

  return slide;
}
```

### Cards Layout (3 columns)

```javascript
function addCards3Col(slide, cards, startY) {
  // cards = [{ title, stat, desc, color }]
  cards.forEach((card, i) => {
    const x = 0.6 + i * 3.15;
    const y = startY || 1.7;
    
    // Card bg
    slide.addShape(pres.shapes.RECTANGLE, {
      x, y, w: 2.8, h: 3.2, fill: { color: LIGHT_BG },
      shadow: { type: "outer", blur: 4, offset: 2, angle: 135, color: "000000", opacity: 0.08 }
    });
    // Top accent
    slide.addShape(pres.shapes.RECTANGLE, {
      x, y, w: 2.8, h: 0.06, fill: { color: card.color || BLUE }
    });
    // Stat
    if (card.stat) {
      slide.addText(card.stat, {
        x: x + 0.3, y: y + 0.3, w: 2.2, h: 0.5,
        fontFace: BODY_FONT, fontSize: 13, color: card.color || BLUE, bold: true
      });
    }
    // Title
    slide.addText(card.title, {
      x: x + 0.3, y: y + (card.stat ? 0.8 : 0.3), w: 2.2, h: 0.5,
      fontFace: BODY_FONT, fontSize: 18, color: DARK_TEXT, bold: true
    });
    // Description
    slide.addText(card.desc, {
      x: x + 0.3, y: y + (card.stat ? 1.4 : 0.9), w: 2.2, h: 1.5,
      fontFace: BODY_FONT, fontSize: 12, color: GRAY, lineSpacingMultiple: 1.4
    });
  });
}
```

### Cards Layout (4 columns)

```javascript
function addCards4Col(slide, cards, startY) {
  cards.forEach((card, i) => {
    const x = 0.5 + i * 2.4;
    const y = startY || 1.7;
    
    slide.addShape(pres.shapes.RECTANGLE, {
      x, y, w: 2.1, h: 2.8, fill: { color: LIGHT_BG }
    });
    slide.addText(card.stat, {
      x, y: y + 0.2, w: 2.1, h: 0.9,
      fontFace: TITLE_FONT, fontSize: 44, color: card.color || BLUE,
      bold: true, align: "center"
    });
    slide.addText(card.label, {
      x, y: y + 1.1, w: 2.1, h: 0.5,
      fontFace: BODY_FONT, fontSize: 14, color: DARK_TEXT,
      bold: true, align: "center"
    });
    slide.addText(card.desc, {
      x: x + 0.15, y: y + 1.6, w: 1.8, h: 0.8,
      fontFace: BODY_FONT, fontSize: 11, color: GRAY, align: "center"
    });
  });
}
```

## Critical PptxGenJS Rules

1. **NEVER use "#" in hex colors** - causes file corruption
2. **NEVER encode opacity in hex strings** (e.g., "00000020") - use `opacity` property
3. **NEVER reuse option objects** - PptxGenJS mutates them. Use factory functions
4. **Use `breakLine: true`** between text array items
5. **Use `bullet: true`** not unicode "•"
6. **Set `margin: 0`** when aligning text precisely with shapes
7. **Each script needs a fresh `pptxgen()` instance**

## Saving the File

```javascript
const outputPath = "/sessions/practical-youthful-franklin/mnt/outputs/presentation.pptx";
pres.writeFile({ fileName: outputPath }).then(() => {
  console.log("Saved: " + outputPath);
});
```

## QA Checklist

After generating, always:
1. Convert to images for visual inspection
2. Check for overlapping elements
3. Verify consistent spacing
4. Confirm all brand colors are correct
5. Ensure Korean text renders properly
6. Check minimum font sizes (12pt+)
