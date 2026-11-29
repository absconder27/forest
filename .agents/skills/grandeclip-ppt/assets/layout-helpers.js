/**
 * GrandeClip Layout Helpers
 *
 * Pre-built PptxGenJS functions that implement the 8 core layouts from the
 * official grandeclip template. Require this module and call helpers to
 * add slides with correct coordinates, fonts, and colors.
 *
 * Usage:
 *   const { makeHelpers } = require("./layout-helpers");
 *   const h = makeHelpers(pres, { logoPath, heroPath });
 *   h.createCoverSlide({ title: "...", subtitleBold: "...", subtitleRegular: "...", pillText: "..." });
 *   h.createTwoColBulletsSlide({ sectionLabel, presentationLabel, title, left: {...}, right: {...}, pageNum: 2 });
 *   ...
 *
 * All layouts follow the official template anatomy in references/layouts.md.
 */

const BRAND = {
  BLUE: "1D46F3",
  BLUE_ALT: "4B62E6",
  BLUE_LIGHT: "E8EEFE",
  PURPLE: "A905B7",
  RED: "FE5757",
  PINK_HOT: "FE0061",
  PINK: "FF4E81",
  WHITE: "FFFFFF",
  LIGHT_BG: "F0F0F0",
  GRAY: "666666",
  GRAY_LIGHT: "BBBBBB",
  DARK_TEXT: "222222",
  TITLE_FONT: "Montserrat",
  BODY_FONT: "Open Sans",
};

function makeHelpers(pres, opts = {}) {
  const { logoPath, heroPath } = opts;
  const fs = require("fs");
  const path = require("path");
  const os = require("os");
  const crypto = require("crypto");
  const { execFileSync } = require("child_process");
  const HAS_LOGO = logoPath && fs.existsSync(logoPath);
  const HAS_HERO = heroPath && fs.existsSync(heroPath);

  // ===== Image auto-crop =====
  // Any image passed to a layout helper is automatically center-cropped to
  // match the target box aspect ratio. This eliminates the "stretched image"
  // problem for images sourced from web research, user uploads, or anywhere.
  // The crop is done via assets/crop-image.py (PIL), cached by content hash.

  const CROP_SCRIPT = path.join(__dirname, "crop-image.py");

  function ensureAspect(imagePath, targetW, targetH) {
    if (!imagePath || !fs.existsSync(imagePath)) return null;
    const targetAspect = targetW / targetH;
    const stat = fs.statSync(imagePath);
    const key = `${imagePath}|${stat.size}|${stat.mtimeMs}|${targetAspect.toFixed(4)}`;
    const hash = crypto.createHash("md5").update(key).digest("hex").slice(0, 10);
    const ext = path.extname(imagePath).toLowerCase() || ".jpg";
    const safeExt = [".jpg", ".jpeg", ".png"].includes(ext) ? ext : ".jpg";
    const outPath = path.join(os.tmpdir(), `gc-cropped-${hash}${safeExt}`);
    if (fs.existsSync(outPath) && fs.statSync(outPath).size > 0) return outPath;
    try {
      execFileSync("python3", [CROP_SCRIPT, imagePath, outPath, String(targetAspect)], {
        stdio: ["ignore", "ignore", "pipe"],
      });
      return fs.existsSync(outPath) ? outPath : imagePath;
    } catch (err) {
      // Fallback: use original if PIL is unavailable. Will stretch but won't crash.
      console.warn(`[layout-helpers] auto-crop failed, using original: ${err.message}`);
      return imagePath;
    }
  }

  function addImageAutoCrop(slide, imagePath, box) {
    const cropped = ensureAspect(imagePath, box.w, box.h);
    if (cropped) {
      slide.addImage({ path: cropped, x: box.x, y: box.y, w: box.w, h: box.h });
      return true;
    }
    return false;
  }

  // ===== Chrome helpers =====

  function addPageNumber(slide, n) {
    // Position per brand spec: x=12.54, y=6.93 (top-left of number box).
    slide.addText(String(n), {
      x: 12.54, y: 6.93, w: 0.793, h: 0.570,
      fontFace: BRAND.BODY_FONT, fontSize: 8, color: BRAND.DARK_TEXT,
      align: "center", valign: "middle", margin: 0.1, wrap: false,
    });
  }

  function addHeaderLogo(slide) {
    if (HAS_LOGO) {
      slide.addImage({
        path: logoPath,
        x: 12.382, y: 0.234, w: 0.692, h: 0.249,
      });
    } else {
      slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
        x: 12.382, y: 0.234, w: 0.692, h: 0.249,
        fill: { color: BRAND.WHITE }, line: { color: BRAND.DARK_TEXT, width: 0.75 },
        rectRadius: 0.12,
      });
      slide.addText(
        [
          { text: "grande", options: { fontFace: "Georgia", bold: true, color: BRAND.DARK_TEXT } },
          { text: "clip",   options: { fontFace: "Georgia", bold: false, color: BRAND.DARK_TEXT } },
        ],
        {
          x: 12.382, y: 0.234, w: 0.692, h: 0.249,
          fontSize: 8, align: "center", valign: "middle", margin: 0, wrap: false,
        }
      );
    }
  }

  function addSectionLabel(slide, text) {
    if (!text) return;
    // Matches template page 10: black bold, 8pt, top-left.
    slide.addText(text, {
      x: 0.22, y: 0.21, w: 2.93, h: 0.34,
      fontFace: BRAND.BODY_FONT, fontSize: 8, bold: true, color: BRAND.DARK_TEXT,
      valign: "middle", margin: 0,
    });
  }

  function addPresentationLabel(slide, text) {
    if (!text) return;
    // Right-aligned label, sits to the LEFT of the logo (logo at x=12.382).
    // x=8.95 keeps a comfortable ~0.17" gap between the text's right edge and the logo.
    slide.addText(text, {
      x: 8.95, y: 0.21, w: 3.26, h: 0.34,
      fontFace: BRAND.BODY_FONT, fontSize: 8, bold: true, color: BRAND.DARK_TEXT,
      align: "right", valign: "middle", margin: 0,
    });
  }

  function addSlideTitle(slide, title) {
    // Title X per brand spec: x=0.4 (Google Slides reference).
    slide.addText(title, {
      x: 0.4, y: 0.61, w: 9.72, h: 0.59,
      fontFace: BRAND.TITLE_FONT, fontSize: 28, bold: true, color: BRAND.DARK_TEXT,
      valign: "middle", margin: 0,
    });
  }

  function addContentChrome(slide, { sectionLabel, presentationLabel, title, pageNum }) {
    // Top chrome: section status (left) + presentation title (right, next to logo) + logo.
    addHeaderLogo(slide);
    addSectionLabel(slide, sectionLabel);
    addPresentationLabel(slide, presentationLabel);
    if (title) addSlideTitle(slide, title);
    addPageNumber(slide, pageNum);
  }

  // ===== Layout 1: Cover =====

  function createCoverSlide({ title, subtitleBold, subtitleRegular, pillText } = {}) {
    const slide = pres.addSlide();
    slide.background = { color: BRAND.WHITE };

    if (HAS_HERO) {
      // Auto-crop to cover frame aspect (no stretching even if source has wrong aspect).
      addImageAutoCrop(slide, heroPath, { x: 0, y: 0, w: 13.333, h: 4.400 });
    } else {
      slide.addShape(pres.shapes.RECTANGLE, {
        x: 0, y: 0, w: 13.333, h: 4.400,
        fill: { color: "222222" }, line: { type: "none" },
      });
    }

    slide.addShape(pres.shapes.RECTANGLE, {
      x: 1.115, y: 3.750, w: 11.101, h: 3.379,
      fill: { color: BRAND.WHITE }, line: { type: "none" },
    });

    if (pillText) {
      slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
        x: 5.283, y: 4.400, w: 2.767, h: 0.358,
        fill: { color: BRAND.BLUE, transparency: 20 },
        line: { type: "none" }, rectRadius: 0.179,
      });
      slide.addText(pillText, {
        x: 5.283, y: 4.400, w: 2.767, h: 0.358,
        fontFace: BRAND.BODY_FONT, fontSize: 12, color: BRAND.WHITE,
        align: "center", valign: "middle", margin: 0, wrap: false,
      });
    }

    slide.addText(title || "", {
      x: 1.115, y: 4.85, w: 11.101, h: 0.8,
      fontFace: BRAND.BODY_FONT, fontSize: 24, bold: true, color: BRAND.DARK_TEXT,
      align: "center", valign: "middle",
    });

    if (subtitleBold || subtitleRegular) {
      const parts = [];
      if (subtitleBold) parts.push({ text: subtitleBold, options: { bold: true, breakLine: !!subtitleRegular } });
      if (subtitleRegular) parts.push({ text: subtitleRegular, options: { bold: false } });
      slide.addText(parts, {
        x: 1.115, y: 5.75, w: 11.101, h: 0.9,
        fontFace: BRAND.BODY_FONT, fontSize: 12, color: BRAND.DARK_TEXT,
        align: "center", valign: "top", lineSpacingMultiple: 1.4,
      });
    }

    addPageNumber(slide, 1);
    return slide;
  }

  // ===== Layout 4: Agenda Timeline =====

  function createAgendaTimeline({ sectionLabel, presentationLabel, title = "Agenda", items = [], pageNum }) {
    const slide = pres.addSlide();
    slide.background = { color: BRAND.WHITE };
    addHeaderLogo(slide);
    addSectionLabel(slide, sectionLabel);
    addPresentationLabel(slide, presentationLabel);

    // Big title
    slide.addText(title, {
      x: 1.11, y: 1.03, w: 10.01, h: 1.37,
      fontFace: BRAND.TITLE_FONT, fontSize: 36, bold: true, color: BRAND.DARK_TEXT,
      valign: "middle",
    });

    // Blue horizontal divider line
    slide.addShape(pres.shapes.RECTANGLE, {
      x: 1.11, y: 2.68, w: 11.11, h: 0.03,
      fill: { color: BRAND.BLUE }, line: { type: "none" },
    });

    // Columns (3 or 4 supported)
    const colCount = Math.min(items.length, 4);
    const colXs = colCount === 3 ? [1.11, 4.81, 8.51] : [1.11, 3.97, 6.82, 9.68];
    const colW = colCount === 3 ? 3.60 : 2.86;

    items.slice(0, colCount).forEach((item, i) => {
      const x = colXs[i];
      // Time label
      if (item.time) {
        slide.addText(item.time, {
          x: x + 0.27, y: 2.83, w: colW - 0.48, h: 0.32,
          fontFace: BRAND.BODY_FONT, fontSize: 14, bold: true, color: BRAND.DARK_TEXT,
          valign: "middle",
        });
      }
      // Column card (border only)
      slide.addShape(pres.shapes.RECTANGLE, {
        x: x, y: 3.64, w: colW, h: 3.22,
        fill: { type: "none" }, line: { color: BRAND.GRAY_LIGHT, width: 0.5 },
      });
      // Column title
      slide.addText(item.title || "", {
        x: x + 0.27, y: 3.80, w: colW - 0.48, h: 0.45,
        fontFace: BRAND.BODY_FONT, fontSize: 14, bold: true, color: BRAND.DARK_TEXT,
      });
      // Bullets (plain numbered text, matching template)
      if (item.bullets && item.bullets.length) {
        const body = item.bullets.map((b, bi) => `${bi + 1}. ${b}`).join("\n");
        slide.addText(body, {
          x: x + 0.27, y: 4.30, w: colW - 0.48, h: 2.40,
          fontFace: BRAND.BODY_FONT, fontSize: 11, color: BRAND.DARK_TEXT,
          lineSpacingMultiple: 1.5, valign: "top",
        });
      }
    });

    addPageNumber(slide, pageNum);
    return slide;
  }

  // ===== Layout 6: Section Divider =====

  function createSectionDivider({ sectionLabel, presentationLabel, items = [], currentIndex = 0, pageNum }) {
    const slide = pres.addSlide();
    slide.background = { color: BRAND.WHITE };
    addHeaderLogo(slide);
    addSectionLabel(slide, sectionLabel);
    addPresentationLabel(slide, presentationLabel);

    const blockX = 6.67, blockY = 1.45, blockW = 5.55, blockH = 4.35;
    const rowH = blockH / Math.max(items.length, 1);

    items.forEach((item, i) => {
      const y = blockY + i * rowH;
      const isCurrent = i === currentIndex;
      const color = isCurrent ? BRAND.BLUE : BRAND.GRAY_LIGHT;
      const numStr = String(i + 1).padStart(2, "0") + ".";
      slide.addText(numStr, {
        x: blockX, y: y, w: 0.90, h: rowH,
        fontFace: BRAND.TITLE_FONT, fontSize: 24, bold: true, color,
        valign: "middle",
      });
      slide.addText(item, {
        x: blockX + 0.95, y: y, w: blockW - 0.95, h: rowH,
        fontFace: BRAND.BODY_FONT, fontSize: 16, color,
        valign: "middle",
      });
    });

    addPageNumber(slide, pageNum);
    return slide;
  }

  // ===== Layout 12: Two-Column Bullets =====

  function createTwoColBulletsSlide({ sectionLabel, presentationLabel, title, left, right, pageNum }) {
    const slide = pres.addSlide();
    slide.background = { color: BRAND.WHITE };
    addContentChrome(slide, { sectionLabel, presentationLabel, title, pageNum });

    [left, right].forEach((col, idx) => {
      if (!col) return;
      const x = idx === 0 ? 1.11 : 7.05;
      slide.addText(col.title || "", {
        x: x, y: 2.06, w: 5.17, h: 0.45,
        fontFace: BRAND.BODY_FONT, fontSize: 14, bold: true, color: BRAND.DARK_TEXT,
      });
      if (col.bullets && col.bullets.length) {
        const parts = col.bullets.flatMap((b, bi) => {
          const bulletText = typeof b === "string" ? b : b.text;
          const emphasize = typeof b === "object" && b.emphasize;
          const runs = [{
            text: bulletText,
            options: {
              bold: emphasize,
              color: emphasize ? BRAND.BLUE : BRAND.DARK_TEXT,
              bullet: { code: "25CF" },
            },
          }];
          if (bi < col.bullets.length - 1) runs[0].options.breakLine = true;
          return runs;
        });
        slide.addText(parts, {
          x: x + 0.15, y: 2.60, w: 5.02, h: 3.09,
          fontFace: BRAND.BODY_FONT, fontSize: 11, color: BRAND.DARK_TEXT,
          lineSpacingMultiple: 1.5, valign: "top", paraSpaceAfter: 8,
        });
      }
    });

    return slide;
  }

  // ===== Layout 13: Bullets Left + Image Right =====

  function createBulletsImageSlide({ sectionLabel, presentationLabel, title, bulletsTitle, bullets, imagePath, pageNum }) {
    const slide = pres.addSlide();
    slide.background = { color: BRAND.WHITE };
    addContentChrome(slide, { sectionLabel, presentationLabel, title, pageNum });

    slide.addText(bulletsTitle || "", {
      x: 1.11, y: 2.06, w: 5.17, h: 0.45,
      fontFace: BRAND.BODY_FONT, fontSize: 14, bold: true, color: BRAND.DARK_TEXT,
    });
    if (bullets && bullets.length) {
      const parts = bullets.flatMap((b, bi) => {
        const bulletText = typeof b === "string" ? b : b.text;
        const emphasize = typeof b === "object" && b.emphasize;
        const runs = [{
          text: bulletText,
          options: {
            bold: emphasize,
            color: emphasize ? BRAND.BLUE : BRAND.DARK_TEXT,
            bullet: { code: "25CF" },
            breakLine: bi < bullets.length - 1,
          },
        }];
        return runs;
      });
      slide.addText(parts, {
        x: 1.26, y: 2.60, w: 5.02, h: 3.09,
        fontFace: BRAND.BODY_FONT, fontSize: 11, color: BRAND.DARK_TEXT,
        lineSpacingMultiple: 1.5, valign: "top", paraSpaceAfter: 8,
      });
    }

    if (imagePath && fs.existsSync(imagePath)) {
      addImageAutoCrop(slide, imagePath, { x: 7.05, y: 2.06, w: 5.17, h: 3.63 });
    } else {
      slide.addShape(pres.shapes.RECTANGLE, {
        x: 7.05, y: 2.06, w: 5.17, h: 3.63,
        fill: { color: BRAND.LIGHT_BG }, line: { type: "none" },
      });
    }

    return slide;
  }

  // ===== Layout 14: Image Left + Bullets Right =====

  function createImageBulletsSlide({ sectionLabel, presentationLabel, title, imagePath, bulletsTitle, bullets, pageNum }) {
    const slide = pres.addSlide();
    slide.background = { color: BRAND.WHITE };
    addContentChrome(slide, { sectionLabel, presentationLabel, title, pageNum });

    if (imagePath && fs.existsSync(imagePath)) {
      addImageAutoCrop(slide, imagePath, { x: 0, y: 2.06, w: 6.28, h: 4.50 });
    } else {
      slide.addShape(pres.shapes.RECTANGLE, {
        x: 0, y: 2.06, w: 6.28, h: 4.50,
        fill: { color: BRAND.LIGHT_BG }, line: { type: "none" },
      });
    }

    slide.addText(bulletsTitle || "", {
      x: 7.05, y: 2.06, w: 5.17, h: 0.40,
      fontFace: BRAND.BODY_FONT, fontSize: 12, bold: true, color: BRAND.DARK_TEXT,
    });
    if (bullets && bullets.length) {
      const parts = bullets.flatMap((b, bi) => {
        const bulletText = typeof b === "string" ? b : b.text;
        const emphasize = typeof b === "object" && b.emphasize;
        return [{
          text: bulletText,
          options: {
            bold: emphasize,
            color: emphasize ? BRAND.BLUE : BRAND.DARK_TEXT,
            bullet: { code: "25CF" },
            breakLine: bi < bullets.length - 1,
          },
        }];
      });
      slide.addText(parts, {
        x: 7.20, y: 2.55, w: 5.02, h: 2.85,
        fontFace: BRAND.BODY_FONT, fontSize: 11, color: BRAND.DARK_TEXT,
        lineSpacingMultiple: 1.5, valign: "top", paraSpaceAfter: 8,
      });
    }

    return slide;
  }

  // ===== Layout 17: Table =====

  function createTableSlide({ sectionLabel, presentationLabel, title, headers = [], rows = [], colWidths, pageNum }) {
    const slide = pres.addSlide();
    slide.background = { color: BRAND.WHITE };
    addContentChrome(slide, { sectionLabel, presentationLabel, title, pageNum });

    // Blue line above header
    slide.addShape(pres.shapes.RECTANGLE, {
      x: 1.11, y: 2.00, w: 11.11, h: 0.03,
      fill: { color: BRAND.BLUE }, line: { type: "none" },
    });

    // Calculate widths
    const totalW = 11.11;
    const widths = colWidths && colWidths.length === headers.length
      ? colWidths
      : headers.map(() => totalW / headers.length);
    const xs = [];
    let acc = 1.11;
    widths.forEach(w => { xs.push(acc); acc += w; });

    // Header row
    const headerY = 2.10, headerH = 0.50;
    headers.forEach((h, i) => {
      slide.addShape(pres.shapes.RECTANGLE, {
        x: xs[i], y: headerY, w: widths[i], h: headerH,
        fill: { color: BRAND.BLUE_LIGHT }, line: { type: "none" },
      });
      slide.addText(h, {
        x: xs[i] + 0.10, y: headerY, w: widths[i] - 0.20, h: headerH,
        fontFace: BRAND.BODY_FONT, fontSize: 12, bold: true, color: BRAND.DARK_TEXT,
        valign: "middle",
      });
    });

    // Body rows
    const maxRows = 3;
    const rowH = 1.32;
    rows.slice(0, maxRows).forEach((row, rIdx) => {
      const y = headerY + headerH + rIdx * rowH;
      row.forEach((cell, cIdx) => {
        // Border lines
        slide.addShape(pres.shapes.RECTANGLE, {
          x: xs[cIdx], y: y, w: widths[cIdx], h: rowH,
          fill: { type: "none" }, line: { color: BRAND.GRAY_LIGHT, width: 0.5 },
        });
        slide.addText(cell || "", {
          x: xs[cIdx] + 0.10, y: y, w: widths[cIdx] - 0.20, h: rowH,
          fontFace: BRAND.BODY_FONT, fontSize: 11, bold: cIdx === 0,
          color: BRAND.DARK_TEXT, valign: "middle",
        });
      });
    });

    return slide;
  }

  // ===== Layout 18: Big Title + Stat Circles =====

  function createStatCirclesSlide({ sectionLabel, presentationLabel, bigTitle, descTitle, descBody, stats = [], photoPath, pageNum }) {
    const slide = pres.addSlide();
    slide.background = { color: BRAND.WHITE };
    addHeaderLogo(slide);
    addSectionLabel(slide, sectionLabel);
    addPresentationLabel(slide, presentationLabel);

    // Optional hero photo (right side, square; reference slides 18/19 both use one).
    // Rendered BEFORE the circles so circles appear on top.
    if (photoPath) {
      slide.addImage({
        path: photoPath,
        x: 6.684, y: 1.39, w: 4.722, h: 4.72,
        sizing: { type: "cover", w: 4.722, h: 4.72 },
      });
    }

    // Big title (48pt, 2-line wrap)
    slide.addText(bigTitle || "", {
      x: 1.12, y: 1.03, w: 6.5, h: 2.20,
      fontFace: BRAND.TITLE_FONT, fontSize: 48, bold: true, color: BRAND.DARK_TEXT,
      valign: "top",
    });

    // Description below
    if (descTitle) {
      slide.addText(descTitle, {
        x: 1.11, y: 3.77, w: 5.57, h: 0.45,
        fontFace: BRAND.BODY_FONT, fontSize: 13, bold: true, color: BRAND.DARK_TEXT,
      });
    }
    if (descBody) {
      slide.addText(descBody, {
        x: 1.11, y: 4.22, w: 5.57, h: 2.00,
        fontFace: BRAND.BODY_FONT, fontSize: 11, color: BRAND.DARK_TEXT,
        lineSpacingMultiple: 1.5, valign: "top",
      });
    }

    // 3 circles at predefined positions & colors
    const circlePositions = [
      { x: 10.12, y: 1.71, w: 2.10, h: 2.10, color: BRAND.BLUE,    valueSize: 24, labelSize: 10 },
      { x: 8.89,  y: 3.48, w: 1.61, h: 1.61, color: "2D2D2D",      valueSize: 20, labelSize: 9 },
      { x: 10.37, y: 4.72, w: 1.61, h: 1.61, color: BRAND.RED,     valueSize: 20, labelSize: 9 },
    ];
    circlePositions.forEach((pos, i) => {
      const stat = stats[i];
      if (!stat) return;
      slide.addShape(pres.shapes.OVAL, {
        x: pos.x, y: pos.y, w: pos.w, h: pos.h,
        fill: { color: pos.color }, line: { type: "none" },
      });
      if (stat.label) {
        slide.addText(stat.label, {
          x: pos.x, y: pos.y + pos.h * 0.28, w: pos.w, h: 0.35,
          fontFace: BRAND.BODY_FONT, fontSize: pos.labelSize, color: BRAND.WHITE,
          align: "center", valign: "middle", margin: 0,
        });
      }
      slide.addText(stat.value || "", {
        x: pos.x, y: pos.y + pos.h * 0.42, w: pos.w, h: pos.h * 0.45,
        fontFace: BRAND.TITLE_FONT, fontSize: pos.valueSize, bold: true, color: BRAND.WHITE,
        align: "center", valign: "middle", margin: 0,
      });
    });

    addPageNumber(slide, pageNum);
    return slide;
  }

  // ===== Layout 2: Brand Guide =====
  // A reference slide showing fonts + accent palette (internal doc style).

  function createBrandGuideSlide({ pageNum, accents } = {}) {
    const slide = pres.addSlide();
    slide.background = { color: BRAND.WHITE };
    addHeaderLogo(slide);
    addSlideTitle(slide, "Brand Guide — 서체 및 색상");

    // Left column: fonts
    slide.addText("사용 서체", {
      x: 1.115, y: 1.75, w: 4.528, h: 0.40,
      fontFace: BRAND.BODY_FONT, fontSize: 14, bold: true, color: BRAND.BLUE,
      valign: "middle",
    });
    slide.addText("Montserrat", {
      x: 1.115, y: 2.25, w: 5.00, h: 0.80,
      fontFace: BRAND.TITLE_FONT, fontSize: 36, bold: true, color: BRAND.DARK_TEXT,
      valign: "middle",
    });
    slide.addText("36pt 이상 · 제목용 (영문/한글)", {
      x: 1.115, y: 3.05, w: 5.00, h: 0.35,
      fontFace: BRAND.BODY_FONT, fontSize: 11, color: BRAND.GRAY,
      valign: "middle",
    });
    slide.addText("Open Sans", {
      x: 1.115, y: 3.55, w: 5.00, h: 0.60,
      fontFace: BRAND.BODY_FONT, fontSize: 24, color: BRAND.DARK_TEXT,
      valign: "middle",
    });
    slide.addText("36pt 미만 · 본문용 (영문/한글)", {
      x: 1.115, y: 4.15, w: 5.00, h: 0.35,
      fontFace: BRAND.BODY_FONT, fontSize: 11, color: BRAND.GRAY,
      valign: "middle",
    });

    // Right column: font size guidance
    slide.addText("폰트 사이즈", {
      x: 7.325, y: 1.75, w: 4.528, h: 0.40,
      fontFace: BRAND.BODY_FONT, fontSize: 14, bold: true, color: BRAND.BLUE,
      valign: "middle",
    });
    slide.addText("발표 자료는 최소 12pt 유지", {
      x: 7.325, y: 2.25, w: 5.00, h: 0.35,
      fontFace: BRAND.BODY_FONT, fontSize: 12, color: BRAND.DARK_TEXT,
      valign: "middle",
    });
    slide.addText("PDF 출력 시", {
      x: 7.325, y: 2.90, w: 4.528, h: 0.35,
      fontFace: BRAND.BODY_FONT, fontSize: 12, bold: true, color: BRAND.DARK_TEXT,
      valign: "middle",
    });
    slide.addText("자료에 사용된 서체를 기기에 다운로드 및 적용해두셔야\n폰트가 깨지지 않습니다.", {
      x: 7.325, y: 3.30, w: 5.00, h: 0.80,
      fontFace: BRAND.BODY_FONT, fontSize: 11, color: BRAND.GRAY,
      lineSpacingMultiple: 1.4, valign: "top",
    });

    // Bottom row: accent colors
    slide.addText("강조 색상", {
      x: 1.115, y: 4.90, w: 4.528, h: 0.40,
      fontFace: BRAND.BODY_FONT, fontSize: 14, bold: true, color: BRAND.BLUE,
      valign: "middle",
    });

    const palette = accents || [
      { color: BRAND.BLUE,   hex: "#1D46F3" },
      { color: BRAND.RED,    hex: "#FE5757" },
      { color: BRAND.PURPLE, hex: "#A905B7" },
      { color: BRAND.PINK,   hex: "#FF4E81" },
    ];
    palette.slice(0, 4).forEach((p, i) => {
      const x = 1.222 + i * 1.454;
      slide.addShape(pres.shapes.OVAL, {
        x, y: 5.45, w: 1.192, h: 1.192,
        fill: { color: p.color }, line: { type: "none" },
      });
      slide.addText(p.hex, {
        x, y: 6.70, w: 1.192, h: 0.32,
        fontFace: BRAND.BODY_FONT, fontSize: 10, color: BRAND.DARK_TEXT,
        align: "center", valign: "middle",
      });
    });

    addPageNumber(slide, pageNum);
    return slide;
  }

  // ===== Layout 3: Closing Photo =====
  // Back-cover slide. Same structure as cover but WITH the logo on top-right.

  function createClosingPhotoSlide({ title, subtitleBold, subtitleRegular, pillText, heroPath, pageNum } = {}) {
    const slide = pres.addSlide();
    slide.background = { color: BRAND.WHITE };

    const hero = heroPath || opts.heroPath;
    if (hero && fs.existsSync(hero)) {
      addImageAutoCrop(slide, hero, { x: 0, y: 0, w: 13.333, h: 4.492 });
    } else {
      slide.addShape(pres.shapes.RECTANGLE, {
        x: 0, y: 0, w: 13.333, h: 4.492,
        fill: { color: "222222" }, line: { type: "none" },
      });
    }

    slide.addShape(pres.shapes.RECTANGLE, {
      x: 1.115, y: 3.750, w: 11.101, h: 3.379,
      fill: { color: BRAND.WHITE }, line: { type: "none" },
    });

    if (pillText) {
      slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
        x: 5.478, y: 4.400, w: 2.377, h: 0.358,
        fill: { color: BRAND.BLUE }, line: { type: "none" }, rectRadius: 0.179,
      });
      slide.addText(pillText, {
        x: 5.478, y: 4.400, w: 2.377, h: 0.358,
        fontFace: BRAND.BODY_FONT, fontSize: 12, color: BRAND.WHITE,
        align: "center", valign: "middle", margin: 0, wrap: false,
      });
    }

    slide.addText(title || "", {
      x: 1.115, y: 4.85, w: 11.101, h: 0.8,
      fontFace: BRAND.BODY_FONT, fontSize: 24, bold: true, color: BRAND.DARK_TEXT,
      align: "center", valign: "middle",
    });
    if (subtitleBold || subtitleRegular) {
      const parts = [];
      if (subtitleBold)    parts.push({ text: subtitleBold,    options: { bold: true,  breakLine: !!subtitleRegular } });
      if (subtitleRegular) parts.push({ text: subtitleRegular, options: { bold: false } });
      slide.addText(parts, {
        x: 1.115, y: 5.75, w: 11.101, h: 0.9,
        fontFace: BRAND.BODY_FONT, fontSize: 12, color: BRAND.DARK_TEXT,
        align: "center", valign: "top", lineSpacingMultiple: 1.4,
      });
    }

    // Closing slide keeps the logo (unlike the cover).
    addHeaderLogo(slide);
    addPageNumber(slide, pageNum);
    return slide;
  }

  // ===== Layout 5: Agenda Alt =====
  // Agenda without the big title — 3 photo/color cards with time-labels above.

  function createAgendaAltSlide({ items = [], pageNum } = {}) {
    const slide = pres.addSlide();
    slide.background = { color: BRAND.WHITE };
    addHeaderLogo(slide);

    // Thin horizontal blue line
    slide.addShape(pres.shapes.RECTANGLE, {
      x: 0.22, y: 2.69, w: 12.9, h: 0.03,
      fill: { color: BRAND.BLUE }, line: { type: "none" },
    });

    // Card geometry (3 cards at right-ish two-thirds of slide)
    const cardY = 3.642, cardW = 2.859, cardH = 3.219;
    const cardXs = [3.647, 6.503, 9.36];

    items.slice(0, 3).forEach((item, i) => {
      const x = cardXs[i];

      // Time label above card
      if (item.time) {
        slide.addText(item.time, {
          x, y: 2.83, w: cardW, h: 0.32,
          fontFace: BRAND.BODY_FONT, fontSize: 14, bold: true, color: BRAND.DARK_TEXT,
          align: "left", valign: "middle",
        });
      }

      // Card: image if provided, else brand-colored block
      if (item.imagePath && fs.existsSync(item.imagePath)) {
        addImageAutoCrop(slide, item.imagePath, { x, y: cardY, w: cardW, h: cardH });
      } else {
        slide.addShape(pres.shapes.RECTANGLE, {
          x, y: cardY, w: cardW, h: cardH,
          fill: { color: item.color || BRAND.BLUE_LIGHT }, line: { type: "none" },
        });
      }

      // Overlay: title + body on a semi-transparent bottom strip
      slide.addShape(pres.shapes.RECTANGLE, {
        x, y: cardY + cardH - 1.20, w: cardW, h: 1.20,
        fill: { color: "000000", transparency: 35 }, line: { type: "none" },
      });
      if (item.title) {
        slide.addText(item.title, {
          x: x + 0.18, y: cardY + cardH - 1.20, w: cardW - 0.36, h: 0.40,
          fontFace: BRAND.BODY_FONT, fontSize: 13, bold: true, color: BRAND.WHITE,
          valign: "middle",
        });
      }
      if (item.body) {
        slide.addText(item.body, {
          x: x + 0.18, y: cardY + cardH - 0.82, w: cardW - 0.36, h: 0.78,
          fontFace: BRAND.BODY_FONT, fontSize: 10, color: BRAND.WHITE,
          lineSpacingMultiple: 1.3, valign: "top",
        });
      }
    });

    addPageNumber(slide, pageNum);
    return slide;
  }

  // ===== Layout 7–11: Section Intro (photo-driven) =====
  // Left: big title + body. Right: one or more photos + blue accent bar.
  // `variant` selects one of 5 canonical photo compositions from the template.

  function createSectionIntro({ sectionLabel, presentationLabel, title, titleHighlight, body, variant = 8, photos = [], pageNum } = {}) {
    const slide = pres.addSlide();
    slide.background = { color: BRAND.WHITE };
    addHeaderLogo(slide);
    // Variant 11 has a full-bleed dark hero on the left that would obscure the section
    // label — skip it for that variant. Right-side presentation label stays.
    if (variant !== 11) addSectionLabel(slide, sectionLabel);
    addPresentationLabel(slide, presentationLabel);

    const safePhotos = photos.filter((p) => p && p.path && fs.existsSync(p.path));
    let photoBoxes = [];
    let accentBar = null;

    // Variant photo compositions derived from slides 7–11 in the template.
    switch (variant) {
      case 7:
        photoBoxes = [
          { x: 8.876, y: 0.601, w: 3.343, h: 4.365 },
          { x: 5.533, y: 3.75,  w: 3.343, h: 3.753 },
        ];
        accentBar = { x: 8.33, y: 3.113, w: 1.121, h: 2.496 };
        break;
      case 8:
        photoBoxes = [{ x: 7.424, y: 1.231, w: 4.795, h: 6.260 }];
        accentBar = { x: 6.674, y: 0.601, w: 1.121, h: 2.496 };
        break;
      case 9:
        photoBoxes = [
          { x: 5.244, y: 0.601, w: 5.367, h: 2.561 },
          { x: 5.893, y: 3.75,  w: 6.326, h: 3.75  },
        ];
        accentBar = { x: 10.064, y: 2.055, w: 1.121, h: 2.496 };
        break;
      case 10:
        photoBoxes = [{ x: 5.774, y: 2.055, w: 7.559, h: 5.445 }];
        accentBar = { x: 11.098, y: 1.231, w: 1.121, h: 2.496 };
        break;
      case 11: {
        // Hero-left: full-bleed left photo + blue title block on top-left + right text.
        if (safePhotos[0]) {
          addImageAutoCrop(slide, safePhotos[0].path, { x: 0, y: 0, w: 5.555, h: 7.5 });
        } else {
          slide.addShape(pres.shapes.RECTANGLE, {
            x: 0, y: 0, w: 5.555, h: 7.5,
            fill: { color: BRAND.LIGHT_BG }, line: { type: "none" },
          });
        }
        // Blue title block overlapping bottom of photo
        slide.addShape(pres.shapes.RECTANGLE, {
          x: 0.411, y: 1.231, w: 4.447, h: 1.252,
          fill: { color: BRAND.BLUE }, line: { type: "none" },
        });
        slide.addText(title || "", {
          x: 0.611, y: 1.231, w: 4.047, h: 1.252,
          fontFace: BRAND.TITLE_FONT, fontSize: 28, bold: true, color: BRAND.WHITE,
          valign: "middle",
        });
        // Right side: two stacked text blocks
        const blocks = Array.isArray(body) ? body : [{ title: titleHighlight || "", text: body || "" }];
        blocks.slice(0, 2).forEach((blk, i) => {
          const y = i === 0 ? 1.158 : 4.275;
          const h = i === 0 ? 2.594 : 2.763;
          if (blk.title) {
            slide.addText(blk.title, {
              x: 6.667, y, w: 5.544, h: 0.50,
              fontFace: BRAND.BODY_FONT, fontSize: 14, bold: true, color: BRAND.DARK_TEXT,
              valign: "top",
            });
          }
          slide.addText(blk.text || "", {
            x: 6.667, y: y + 0.60, w: 5.544, h: h - 0.60,
            fontFace: BRAND.BODY_FONT, fontSize: 11, color: BRAND.DARK_TEXT,
            lineSpacingMultiple: 1.5, valign: "top",
          });
        });
        addPageNumber(slide, pageNum);
        return slide;
      }
      default:
        photoBoxes = [{ x: 7.424, y: 1.231, w: 4.795, h: 6.260 }];
        accentBar = { x: 6.674, y: 0.601, w: 1.121, h: 2.496 };
    }

    // Variants 7-10: left title + body, right photos
    // Big section title on the left
    slide.addText([
      { text: (title || ""),          options: { color: BRAND.DARK_TEXT, breakLine: !!titleHighlight } },
      { text: (titleHighlight || ""), options: { color: BRAND.BLUE } },
    ], {
      x: 1.115, y: 1.035, w: 5.559, h: 1.367,
      fontFace: BRAND.TITLE_FONT, fontSize: 32, bold: true,
      valign: "middle",
    });

    // Body description
    if (body) {
      const bodyText = typeof body === "string" ? body : (body.text || "");
      slide.addText(bodyText, {
        x: 1.115, y: 3.001, w: 3.983, h: 3.382,
        fontFace: BRAND.BODY_FONT, fontSize: 12, color: BRAND.DARK_TEXT,
        lineSpacingMultiple: 1.5, valign: "top",
      });
    }

    // Photos
    photoBoxes.forEach((box, i) => {
      const p = safePhotos[i];
      if (p) {
        addImageAutoCrop(slide, p.path, box);
      } else {
        slide.addShape(pres.shapes.RECTANGLE, {
          x: box.x, y: box.y, w: box.w, h: box.h,
          fill: { color: BRAND.LIGHT_BG }, line: { type: "none" },
        });
      }
    });

    // (Accent bar decoration removed per user request — was visually distracting)

    addPageNumber(slide, pageNum);
    return slide;
  }

  // ===== Layout 15: 6-Grid Boxes =====
  // 4 equal cards on top row + 2 wider cards on bottom row (company/deal-memo style).

  function createGrid6Slide({ sectionLabel, presentationLabel, title, pageMarker, cards = [], pageNum } = {}) {
    const slide = pres.addSlide();
    slide.background = { color: BRAND.WHITE };
    addHeaderLogo(slide);
    addSectionLabel(slide, sectionLabel);
    addPresentationLabel(slide, presentationLabel);

    // Title (may include a (1/2)-style marker on the right)
    if (title) {
      slide.addText(title, {
        x: 0.4, y: 0.61, w: 9.72, h: 0.59,
        fontFace: BRAND.TITLE_FONT, fontSize: 28, bold: true, color: BRAND.DARK_TEXT,
        valign: "middle",
      });
    }
    if (pageMarker) {
      slide.addText(pageMarker, {
        x: 10.20, y: 0.61, w: 2.00, h: 0.59,
        fontFace: BRAND.BODY_FONT, fontSize: 14, color: BRAND.GRAY,
        align: "right", valign: "middle",
      });
    }

    // 4 cards on top row
    const topY = 1.40, topW = 2.99, topH = 3.35;
    const topXs = [0.319, 3.547, 6.778, 10.009];
    // 2 cards on bottom row
    const botY = 5.00, botW = 6.229, botH = 2.10;
    const botXs = [0.322, 6.777];

    const drawCard = (c, x, y, w, h) => {
      // Card background
      slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
        x, y, w, h,
        fill: { color: BRAND.WHITE },
        line: { color: BRAND.GRAY_LIGHT, width: 0.5 },
        rectRadius: 0.08,
      });
      // Blue top accent line
      slide.addShape(pres.shapes.RECTANGLE, {
        x, y: y + 0.001, w, h: 0.04,
        fill: { color: BRAND.BLUE }, line: { type: "none" },
      });
      if (c.title) {
        slide.addText(c.title, {
          x: x + 0.15, y: y + 0.15, w: w - 0.3, h: 0.55,
          fontFace: BRAND.BODY_FONT, fontSize: 12, bold: true, color: BRAND.DARK_TEXT,
          valign: "top",
        });
      }
      if (c.body) {
        slide.addText(c.body, {
          x: x + 0.15, y: y + 0.75, w: w - 0.3, h: h - 0.85,
          fontFace: BRAND.BODY_FONT, fontSize: 9, color: BRAND.DARK_TEXT,
          lineSpacingMultiple: 1.4, valign: "top",
        });
      }
    };

    cards.slice(0, 4).forEach((c, i) => drawCard(c, topXs[i], topY, topW, topH));
    cards.slice(4, 6).forEach((c, i) => drawCard(c, botXs[i], botY, botW, botH));

    addPageNumber(slide, pageNum);
    return slide;
  }

  // ===== Layout 16: Hierarchical Bullets =====
  // One large body block with multi-level outline.
  // items: [{ level: 0|1|2, text: "...", emphasize?: bool }]

  function createHierarchicalBulletsSlide({ sectionLabel, presentationLabel, title, pageMarker, items = [], pageNum } = {}) {
    const slide = pres.addSlide();
    slide.background = { color: BRAND.WHITE };
    addHeaderLogo(slide);
    addSectionLabel(slide, sectionLabel);
    addPresentationLabel(slide, presentationLabel);

    if (title) {
      slide.addText(title, {
        x: 0.4, y: 0.61, w: 9.72, h: 0.59,
        fontFace: BRAND.TITLE_FONT, fontSize: 28, bold: true, color: BRAND.DARK_TEXT,
        valign: "middle",
      });
    }
    if (pageMarker) {
      slide.addText(pageMarker, {
        x: 10.20, y: 0.61, w: 2.00, h: 0.59,
        fontFace: BRAND.BODY_FONT, fontSize: 14, color: BRAND.GRAY,
        align: "right", valign: "middle",
      });
    }

    // Outline body
    const runs = items.map((it, i) => {
      const lvl = it.level || 0;
      const emphasize = it.emphasize;
      const size = lvl === 0 ? 14 : lvl === 1 ? 12 : 11;
      const bold = lvl === 0 || emphasize;
      const color = emphasize ? BRAND.BLUE : (lvl === 0 ? BRAND.DARK_TEXT : BRAND.GRAY);
      return {
        text: it.text,
        options: {
          fontSize: size, bold, color,
          bullet: { code: lvl === 0 ? "25A0" : "25CF", indent: lvl * 18 },
          breakLine: i < items.length - 1,
          paraSpaceBefore: lvl === 0 && i > 0 ? 6 : 0,
        },
      };
    });
    slide.addText(runs, {
      x: 1.115, y: 2.055, w: 11.104, h: 4.106,
      fontFace: BRAND.BODY_FONT, color: BRAND.DARK_TEXT,
      lineSpacingMultiple: 1.5, valign: "top",
    });

    addPageNumber(slide, pageNum);
    return slide;
  }

  // ===== Simple Closing =====
  // Minimal closing slide — a single centered bold line (e.g., "감사합니다.")
  // Matches the template anatomy: text only, 36pt bold, centered, no chrome.

  function createClosingSimpleSlide({ text = "감사합니다.", pageNum } = {}) {
    const slide = pres.addSlide();
    slide.background = { color: BRAND.WHITE };
    slide.addText(text, {
      x: 0, y: 3.346, w: 13.333, h: 0.808,
      fontFace: BRAND.TITLE_FONT, fontSize: 36, bold: true,
      color: BRAND.DARK_TEXT, align: "center", valign: "middle",
    });
    // Intentionally no logo / no page number — keep it clean.
    return slide;
  }

  // ===== Shared helper: Big wrap-line title (36pt "Title / here" style) =====
  // Used by slides 20-30 that have a two-line wrapping title at (1.115, 1.035).
  function addBigWrapTitle(slide, title) {
    if (!title) return;
    slide.addText(title, {
      x: 1.115, y: 1.035, w: 4.448, h: 1.367,
      fontFace: BRAND.TITLE_FONT, fontSize: 36, bold: true, color: BRAND.DARK_TEXT,
      valign: "top",
    });
  }

  // Right-side intro paragraph used on slides 23/24/25/26/28 (under chrome).
  function addRightIntroParagraph(slide, bold, regular, opts = {}) {
    if (!bold && !regular) return;
    const parts = [];
    if (bold) parts.push({ text: bold, options: { bold: true } });
    if (regular) parts.push({ text: (bold ? " " : "") + regular, options: { bold: false } });
    slide.addText(parts, {
      x: opts.x || 6.667, y: opts.y || 1.167, w: opts.w || 5.552, h: opts.h || 1.154,
      fontFace: BRAND.BODY_FONT, fontSize: 12, color: BRAND.DARK_TEXT,
      lineSpacingMultiple: 1.4, valign: "top",
    });
  }

  // Left-side body block used on slides 20/22/29 (bold-title + multi-paragraph body).
  function addLeftBodyBlock(slide, { title, body } = {}, opts = {}) {
    const x = opts.x != null ? opts.x : 1.115;
    const y = opts.y != null ? opts.y : 3.768;
    const w = opts.w != null ? opts.w : 5.57;
    const h = opts.h != null ? opts.h : 2.047;
    const runs = [];
    if (title) {
      runs.push({ text: title, options: { bold: true, fontSize: 13, breakLine: true } });
    }
    const paragraphs = Array.isArray(body) ? body : (body ? [body] : []);
    paragraphs.forEach((p, i) => {
      const isLast = i === paragraphs.length - 1;
      if (typeof p === "string") {
        runs.push({ text: p, options: { fontSize: 12, breakLine: !isLast } });
      } else if (p && typeof p === "object") {
        // { bold, text } or { parts: [...] }
        if (p.parts && Array.isArray(p.parts)) {
          p.parts.forEach((seg, si) => {
            runs.push({
              text: seg.text || "",
              options: {
                bold: !!seg.bold, fontSize: 12,
                breakLine: !isLast && si === p.parts.length - 1,
              },
            });
          });
        } else {
          runs.push({
            text: p.text || "",
            options: { bold: !!p.bold, fontSize: 12, breakLine: !isLast },
          });
        }
      }
    });
    slide.addText(runs, {
      x, y, w, h,
      fontFace: BRAND.BODY_FONT, color: BRAND.DARK_TEXT,
      lineSpacingMultiple: 1.4, valign: "top", paraSpaceAfter: 6,
    });
  }

  // ===== Layout 20: Venn Slide =====
  // 4-circle overlapping Venn (Marketing / CreativeDesign / Photography / MotionDesign).
  // `circles` can override the 4 labels + colors but keeps the reference geometry.
  function createVennSlide({ sectionLabel, presentationLabel, title, bodyTitle, body, circles, pageNum } = {}) {
    const slide = pres.addSlide();
    slide.background = { color: BRAND.WHITE };
    addHeaderLogo(slide);
    addSectionLabel(slide, sectionLabel);
    addPresentationLabel(slide, presentationLabel);

    addBigWrapTitle(slide, title);
    addLeftBodyBlock(slide, { title: bodyTitle, body });

    // Group offset per reference: group at (7.076, 1.281), so absolute positions = group + offset.
    const gx = 7.076, gy = 1.281;
    const defaults = [
      // top (Marketing - pink)
      { label: "Marketing",               color: BRAND.PINK_HOT, x: 2.473, y: 0.05,  w: 2.624, h: 2.624, textX: 2.775, textY: 0.404, textW: 2.018, textH: 0.833 },
      // right (Creative Design - red)
      { label: "Creative\nDesign",        color: BRAND.RED,      x: 3.633, y: 1.211, w: 2.624, h: 2.624, textX: 5.046, textY: 1.514, textW: 1.009, textH: 2.018 },
      // bottom (Photography - purple)
      { label: "Photography",             color: BRAND.PURPLE,   x: 2.473, y: 2.372, w: 2.624, h: 2.624, textX: 2.775, textY: 3.81,  textW: 2.018, textH: 0.833 },
      // left (Motion Design - blue)
      { label: "Motion\nDesign",          color: BRAND.BLUE,     x: 1.312, y: 1.211, w: 2.624, h: 2.624, textX: 1.514, textY: 1.514, textW: 1.009, textH: 2.018 },
    ];
    const spec = circles && circles.length >= 4
      ? defaults.map((d, i) => Object.assign({}, d, circles[i] || {}))
      : defaults;

    spec.forEach((c) => {
      slide.addShape(pres.shapes.OVAL, {
        x: gx + c.x, y: gy + c.y, w: c.w, h: c.h,
        fill: { color: c.color, transparency: 30 }, line: { type: "none" },
      });
    });
    // Labels rendered after all circles so they sit on top.
    spec.forEach((c) => {
      slide.addText(c.label, {
        x: gx + c.textX, y: gy + c.textY, w: c.textW, h: c.textH,
        fontFace: BRAND.BODY_FONT, fontSize: 14, bold: true, color: BRAND.WHITE,
        align: "center", valign: "middle", margin: 0,
      });
    });

    addPageNumber(slide, pageNum);
    return slide;
  }

  // ===== Layout 21: Pie Quadrant Slide =====
  // 4 quadrant pie (Marketing / WebDesign / UIUX / Social Media). One quadrant colored blue.
  // `emphasizeIndex`: 0=topLeft, 1=topRight, 2=bottomRight, 3=bottomLeft (default 1 = Web Design).
  function createPieQuadrantSlide({ sectionLabel, presentationLabel, title, bodyTitle, body, quadrants, emphasizeIndex = 1, pageNum } = {}) {
    const slide = pres.addSlide();
    slide.background = { color: BRAND.WHITE };
    addHeaderLogo(slide);
    addSectionLabel(slide, sectionLabel);
    addPresentationLabel(slide, presentationLabel);

    addBigWrapTitle(slide, title);
    addLeftBodyBlock(slide, { title: bodyTitle, body });

    // Group base position
    const gx = 6.847, gy = 1.366;

    // Full background circle (light border, white fill)
    slide.addShape(pres.shapes.OVAL, {
      x: gx + 0.424, y: gy + 0.579, w: 4.978, h: 4.978,
      fill: { color: BRAND.WHITE }, line: { color: "D9D9D9", width: 0.75 },
    });

    // Labels: positions derived from reference group coordinates
    const labelDefs = [
      { text: "Marketing",     x: gx + 0.987, y: gy + 1.497, w: 1.837, h: 1.482 },  // top-left
      { text: "Web Design",    x: gx + 3.179, y: gy + 1.29,  w: 1.837, h: 1.482 },  // top-right
      { text: "UI/UX\nDesign", x: gx + 3.033, y: gy + 3.197, w: 1.837, h: 1.482 },  // bottom-right
      { text: "Social\nMedia", x: gx + 0.987, y: gy + 3.197, w: 1.837, h: 1.482 },  // bottom-left
    ];

    // Emphasized quadrant: blue pie slice. Approximated using a BLUE rectangle clipped by
    // the circle border is complex; instead we draw a colored right-angled pie piece using
    // OVAL + overlay rectangles. The reference uses PPT "PIE" autoshape at 90°; we emulate
    // by drawing a blue circle and masking 3/4 with white rectangles.
    // Simpler approach: use pres.shapes.PIE via explicit angle when available in pptxgenjs.
    // Fallback: use a full blue semi-transparent circle quartered with rectangles.
    const cx = gx + 0.424 + 4.978 / 2;
    const cy = gy + 0.579 + 4.978 / 2;
    const r = 4.978 / 2;

    // Draw blue quadrant as a clipped shape using a circle + 3 white masking rectangles.
    // First, draw the blue full circle BEHIND the white base.
    // Actually simpler: draw the blue disk, then cover 3 of its 4 quadrants with white
    // shapes, then redraw the dividing gridlines.

    // Blue full circle (will be partially masked)
    slide.addShape(pres.shapes.OVAL, {
      x: gx + 0.424, y: gy + 0.579, w: 4.978, h: 4.978,
      fill: { color: BRAND.BLUE }, line: { type: "none" },
    });
    // Mask 3 quadrants with white rectangles (keep one quadrant blue).
    // Quadrant layout: TL, TR, BR, BL. Mask all except emphasizeIndex.
    const quadRects = [
      { x: cx - r, y: cy - r, w: r, h: r },  // TL
      { x: cx,     y: cy - r, w: r, h: r },  // TR
      { x: cx,     y: cy,     w: r, h: r },  // BR
      { x: cx - r, y: cy,     w: r, h: r },  // BL
    ];
    quadRects.forEach((q, i) => {
      if (i === emphasizeIndex) return;
      slide.addShape(pres.shapes.RECTANGLE, {
        x: q.x, y: q.y, w: q.w, h: q.h,
        fill: { color: BRAND.WHITE }, line: { type: "none" },
      });
    });

    // Redraw the outer circle outline so edges are crisp
    slide.addShape(pres.shapes.OVAL, {
      x: gx + 0.424, y: gy + 0.579, w: 4.978, h: 4.978,
      fill: { type: "none" }, line: { color: "D9D9D9", width: 0.75 },
    });
    // Horizontal + vertical divider lines (stay within circle area, so thin rectangles)
    slide.addShape(pres.shapes.LINE, {
      x: cx - r, y: cy, w: 2 * r, h: 0,
      line: { color: "D9D9D9", width: 0.75 },
    });
    slide.addShape(pres.shapes.LINE, {
      x: cx, y: cy - r, w: 0, h: 2 * r,
      line: { color: "D9D9D9", width: 0.75 },
    });

    // Labels - emphasized quadrant gets white text
    const labels = quadrants && quadrants.length === 4
      ? quadrants.map((q, i) => Object.assign({}, labelDefs[i], { text: q.text || labelDefs[i].text }))
      : labelDefs;
    labels.forEach((l, i) => {
      slide.addText(l.text, {
        x: l.x, y: l.y, w: l.w, h: l.h,
        fontFace: BRAND.BODY_FONT, fontSize: 14, bold: true,
        color: i === emphasizeIndex ? BRAND.WHITE : BRAND.DARK_TEXT,
        align: "center", valign: "middle", margin: 0,
      });
    });

    addPageNumber(slide, pageNum);
    return slide;
  }

  // ===== Layout 22: Nested Circles Slide =====
  // 4 concentric (stacked) circles, innermost is BLUE-filled.
  function createNestedCirclesSlide({ sectionLabel, presentationLabel, title, bodyTitle, body, rings, pageNum } = {}) {
    const slide = pres.addSlide();
    slide.background = { color: BRAND.WHITE };
    addHeaderLogo(slide);
    addSectionLabel(slide, sectionLabel);
    addPresentationLabel(slide, presentationLabel);

    addBigWrapTitle(slide, title);
    addLeftBodyBlock(slide, { title: bodyTitle, body });

    // Group base
    const gx = 6.667, gy = 1.231;

    // Ring defs (absolute coords = gx + x, gy + y); labels inside each ring at the top.
    const defs = [
      { label: "Maintenance",       x: 0,     y: 0,     w: 5.482, h: 5.482, fill: null,         labelX: 1.975, labelY: 0.274, labelW: 1.533, labelH: 0.822, textColor: BRAND.DARK_TEXT },
      { label: "Web design",        x: 0.571, y: 1.096, w: 4.385, h: 4.385, fill: null,         labelX: 1.998, labelY: 1.36,  labelW: 1.533, labelH: 0.789, textColor: BRAND.DARK_TEXT },
      { label: "UI/UX",             x: 1.12,  y: 2.193, w: 3.289, h: 3.289, fill: null,         labelX: 1.998, labelY: 2.44,  labelW: 1.533, labelH: 0.74,  textColor: BRAND.DARK_TEXT },
      { label: "Marketing\nServices", x: 1.668, y: 3.289, w: 2.193, h: 2.193, fill: BRAND.BLUE, labelX: 1.989, labelY: 3.837, labelW: 1.551, labelH: 1.096, textColor: BRAND.WHITE },
    ];
    const spec = rings && rings.length === 4
      ? defs.map((d, i) => Object.assign({}, d, rings[i] || {}))
      : defs;

    spec.forEach((r) => {
      slide.addShape(pres.shapes.OVAL, {
        x: gx + r.x, y: gy + r.y, w: r.w, h: r.h,
        fill: r.fill ? { color: r.fill } : { color: BRAND.WHITE },
        line: r.fill ? { type: "none" } : { color: "D9D9D9", width: 0.75 },
      });
    });
    spec.forEach((r) => {
      slide.addText(r.label, {
        x: gx + r.labelX, y: gy + r.labelY, w: r.labelW, h: r.labelH,
        fontFace: BRAND.BODY_FONT, fontSize: 14, bold: true, color: r.textColor,
        align: "center", valign: "middle", margin: 0,
      });
    });

    addPageNumber(slide, pageNum);
    return slide;
  }

  // ===== Layout 23: Donut Cards Slide =====
  // 4 cards in a row; each card has a % donut at top and a label block below.
  // `cards`: [{ percent, color, title, body, footer }] where color defaults to BLUE_ALT/RED/PINK_HOT/PURPLE.
  function createDonutCardsSlide({ sectionLabel, presentationLabel, title, introBold, introRegular, cards = [], pageNum } = {}) {
    const slide = pres.addSlide();
    slide.background = { color: BRAND.WHITE };
    addHeaderLogo(slide);
    addSectionLabel(slide, sectionLabel);
    addPresentationLabel(slide, presentationLabel);

    addBigWrapTitle(slide, title);
    addRightIntroParagraph(slide, introBold, introRegular, { y: 1.167, h: 0.544 });

    // Card frames, donut centers, text positions (absolute coords from reference).
    const cardDefs = [
      { cardX: 2.219, donutX: 2.572, pctX: 2.578, percentY: 3.392, titleY: 2.698 + 2.9, // Repeat (blue)
        defaultColor: BRAND.BLUE_ALT },
      { cardX: 4.752, donutX: 5.039, pctX: 5.046, percentY: 3.395, titleY: 2.698 + 2.9,
        defaultColor: BRAND.RED },
      { cardX: 7.285, donutX: 7.572, pctX: 7.579, percentY: 3.392, titleY: 2.698 + 2.9,
        defaultColor: BRAND.PINK_HOT },
      { cardX: 9.818, donutX: 10.105, pctX: 10.112, percentY: 3.392, titleY: 2.698 + 2.9,
        defaultColor: BRAND.PURPLE },
    ];

    cards.slice(0, 4).forEach((c, i) => {
      const def = cardDefs[i];
      const color = c.color || def.defaultColor;

      // Card background (rounded rectangle border)
      slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
        x: def.cardX, y: 2.698, w: 2.401, h: 4.17,
        fill: { color: BRAND.WHITE }, line: { color: "D9D9D9", width: 0.5 },
        rectRadius: 0.05,
      });

      // Gray base donut ring
      slide.addShape(pres.shapes.DONUT, {
        x: def.donutX, y: 3.395, w: 1.816, h: 1.816,
        fill: { color: "F3F3F3" }, line: { type: "none" },
      });
      // Colored arc overlay (we approximate a block_arc by a partial DONUT with colored ring).
      // Since pptxgenjs doesn't expose BLOCK_ARC with angle, we draw a colored donut and cover
      // the unused arc with a white pie-like rectangle. For simplicity we just show a full colored
      // donut with the gray one behind showing none — percent is indicated by the number.
      // Use a thinner outline ring: a colored arc via an oval stroke
      slide.addShape(pres.shapes.OVAL, {
        x: def.donutX + 0.09, y: 3.395 + 0.09, w: 1.816 - 0.18, h: 1.816 - 0.18,
        fill: { color: BRAND.WHITE }, line: { color: color, width: 8 },
      });

      // Percent number in center
      const pct = (c.percent != null ? String(c.percent) : "0") + "%";
      slide.addText(pct, {
        x: def.donutX, y: 3.395, w: 1.816, h: 1.816,
        fontFace: BRAND.BODY_FONT, fontSize: 36, bold: true, color: BRAND.DARK_TEXT,
        align: "center", valign: "middle", margin: 0,
      });

      // Card title (18pt bold)
      slide.addText(c.title || "", {
        x: def.cardX + 0.2, y: 5.50, w: 2.00, h: 0.45,
        fontFace: BRAND.BODY_FONT, fontSize: 18, bold: true, color: BRAND.DARK_TEXT,
        valign: "middle",
      });
      // Card body (slogan)
      slide.addText(c.body || "", {
        x: def.cardX + 0.2, y: 5.92, w: 2.00, h: 0.30,
        fontFace: BRAND.BODY_FONT, fontSize: 10, color: BRAND.DARK_TEXT,
        valign: "middle",
      });
      // Footer dot + label
      slide.addShape(pres.shapes.OVAL, {
        x: def.cardX + 0.2, y: 6.40, w: 0.12, h: 0.12,
        fill: { color: color }, line: { type: "none" },
      });
      slide.addText(c.footer || "", {
        x: def.cardX + 0.38, y: 6.32, w: 1.90, h: 0.26,
        fontFace: BRAND.BODY_FONT, fontSize: 10, color: BRAND.DARK_TEXT,
        valign: "middle",
      });
    });

    addPageNumber(slide, pageNum);
    return slide;
  }

  // ===== Layout 24: Donut Row Slide =====
  // 4 blue donuts, each with a big % label and a caption + description below.
  // `items`: [{ percent, title, bodyBold, bodyRegular }]
  function createDonutRowSlide({ sectionLabel, presentationLabel, title, introBold, introRegular, items = [], pageNum } = {}) {
    const slide = pres.addSlide();
    slide.background = { color: BRAND.WHITE };
    addHeaderLogo(slide);
    addSectionLabel(slide, sectionLabel);
    addPresentationLabel(slide, presentationLabel);

    addBigWrapTitle(slide, title);
    addRightIntroParagraph(slide, introBold, introRegular, { y: 1.167, h: 0.544 });

    // Donut positions (absolute from reference)
    const positions = [
      { donutX: 1.482, textX: 1.485 },
      { donutX: 4.226, textX: 4.226 },
      { donutX: 6.970, textX: 6.967 },
      { donutX: 9.714, textX: 9.708 },
    ];

    items.slice(0, 4).forEach((it, i) => {
      const p = positions[i];
      // Gray background donut (F3F3F3)
      slide.addShape(pres.shapes.OVAL, {
        x: p.donutX, y: 2.404, w: 2.016, h: 2.016,
        fill: { color: BRAND.WHITE }, line: { color: "F3F3F3", width: 10 },
      });
      // Blue arc overlay (using full ring; % is indicated by text)
      slide.addShape(pres.shapes.OVAL, {
        x: p.donutX, y: 2.404, w: 2.016, h: 2.016,
        fill: { type: "none" }, line: { color: BRAND.BLUE_ALT, width: 10 },
      });
      // Percent label
      const pct = (it.percent != null ? String(it.percent) : "0") + "%";
      slide.addText(pct, {
        x: p.textX, y: 3.051, w: 2.016, h: 0.724,
        fontFace: BRAND.BODY_FONT, fontSize: 31, bold: true, color: BRAND.DARK_TEXT,
        align: "center", valign: "middle", margin: 0,
      });
      // Caption title
      slide.addText(it.title || "Data title here", {
        x: p.textX, y: 4.749, w: 2.37, h: 0.42,
        fontFace: BRAND.BODY_FONT, fontSize: 16, bold: true, color: BRAND.DARK_TEXT,
      });
      // Body: bold + regular parts
      const parts = [];
      if (it.bodyBold) parts.push({ text: it.bodyBold, options: { bold: true } });
      if (it.bodyRegular) parts.push({ text: (it.bodyBold ? " " : "") + it.bodyRegular, options: { bold: false } });
      if (parts.length) {
        slide.addText(parts, {
          x: p.textX, y: 5.15, w: 2.37, h: 1.00,
          fontFace: BRAND.BODY_FONT, fontSize: 10, color: BRAND.DARK_TEXT,
          lineSpacingMultiple: 1.4, valign: "top",
        });
      }
    });

    addPageNumber(slide, pageNum);
    return slide;
  }

  // ===== Layout 25: Bar Blocks Slide =====
  // 5 vertical bar blocks. Each has a gray "ceiling" and a blue value block anchored at bottom.
  // `bars`: [{ value, percent }]  — all rendered in BRAND.BLUE with white labels.
  function createBarBlocksSlide({ sectionLabel, presentationLabel, title, introBold, introRegular, introExtra, bars = [], pageNum } = {}) {
    const slide = pres.addSlide();
    slide.background = { color: BRAND.WHITE };
    addHeaderLogo(slide);
    addSectionLabel(slide, sectionLabel);
    addPresentationLabel(slide, presentationLabel);

    addBigWrapTitle(slide, title);

    // Right intro — may have 3 lines, so use taller height
    const parts = [];
    if (introBold) parts.push({ text: introBold, options: { bold: true, breakLine: !!(introRegular || introExtra) } });
    if (introRegular) parts.push({ text: introRegular, options: { bold: false, breakLine: !!introExtra } });
    if (introExtra) parts.push({ text: introExtra, options: { bold: false } });
    if (parts.length) {
      slide.addText(parts, {
        x: 6.667, y: 1.167, w: 5.552, h: 1.154,
        fontFace: BRAND.BODY_FONT, fontSize: 12, color: BRAND.DARK_TEXT,
        lineSpacingMultiple: 1.4, valign: "top",
      });
    }

    // Bar base/footprint positions (5 slots)
    const baseXs = [1.115, 3.354, 5.593, 7.832, 10.072];
    const barW = 2.147, ceilY = 3.151, ceilH = 3.71;
    const floorBottom = ceilY + ceilH; // y where bars end: 6.861

    // Reference values for default heights to match the template
    const defaultHeights = [2.080, 2.903, 1.453, 3.256, 1.835];

    bars.slice(0, 5).forEach((b, i) => {
      const x = baseXs[i];
      // Gray "ceiling" block (always same height/position per reference)
      slide.addShape(pres.shapes.RECTANGLE, {
        x, y: ceilY, w: barW, h: ceilH,
        fill: { color: "F3F3F3" }, line: { type: "none" },
      });

      // Blue bar height — allow override via `height` (inches); else default
      const barH = b.height != null ? b.height : defaultHeights[i];
      const barY = floorBottom - barH;
      slide.addShape(pres.shapes.RECTANGLE, {
        x, y: barY, w: barW, h: barH,
        fill: { color: BRAND.BLUE }, line: { type: "none" },
      });

      // Value label (big, bold) + percent (small) stacked inside blue block
      if (b.value) {
        slide.addText(b.value, {
          x: x + 0.10, y: barY + 0.18, w: barW - 0.20, h: 0.65,
          fontFace: BRAND.TITLE_FONT, fontSize: 36, bold: true, color: BRAND.WHITE,
          valign: "top", margin: 0,
        });
      }
      if (b.percent) {
        slide.addText(b.percent, {
          x: x + 0.12, y: barY + 0.90, w: barW - 0.20, h: 0.32,
          fontFace: BRAND.BODY_FONT, fontSize: 14, color: BRAND.WHITE,
          valign: "top", margin: 0,
        });
      }
    });

    addPageNumber(slide, pageNum);
    return slide;
  }

  // ===== Layout 26: Staircase Cards Slide =====
  // 4 stat cards ascending left-to-right; one card emphasized (solid BLUE background + white text).
  // `cards`: [{ percent, title, body, footer }]  — order matters (ascending heights).
  function createStaircaseCardsSlide({ sectionLabel, presentationLabel, title, introBold, introRegular, cards = [], emphasizeIndex = 2, pageNum } = {}) {
    const slide = pres.addSlide();
    slide.background = { color: BRAND.WHITE };
    addHeaderLogo(slide);
    addSectionLabel(slide, sectionLabel);
    addPresentationLabel(slide, presentationLabel);

    addBigWrapTitle(slide, title);
    addRightIntroParagraph(slide, introBold, introRegular, { y: 1.167, h: 0.544 });

    // Card positions/sizes from reference (absolute coords)
    const defs = [
      { x: 2.217, y: 4.541, w: 2.438, h: 2.314 }, // shortest (left)
      { x: 4.747, y: 3.062, w: 2.438, h: 3.799 }, // taller
      { x: 7.270, y: 3.742, w: 2.438, h: 3.113 }, // emphasized default
      { x: 9.781, y: 2.114, w: 2.438, h: 4.747 }, // tallest (right)
    ];

    cards.slice(0, 4).forEach((c, i) => {
      const d = defs[i];
      const isEmph = i === emphasizeIndex;
      const bg = isEmph ? BRAND.BLUE : "F3F3F3";
      const percentColor = isEmph ? BRAND.WHITE : BRAND.BLUE;
      const textColor = isEmph ? BRAND.WHITE : BRAND.DARK_TEXT;

      slide.addShape(pres.shapes.RECTANGLE, {
        x: d.x, y: d.y, w: d.w, h: d.h,
        fill: { color: bg }, line: { type: "none" },
      });

      // Percent (40pt bold)
      slide.addText((c.percent != null ? String(c.percent) : "") + "%", {
        x: d.x + 0.18, y: d.y + 0.28, w: d.w - 0.36, h: 0.75,
        fontFace: BRAND.BODY_FONT, fontSize: 40, bold: true, color: percentColor,
        valign: "top",
      });
      // Title
      slide.addText(c.title || "", {
        x: d.x + 0.18, y: d.y + 1.10, w: d.w - 0.36, h: 0.35,
        fontFace: BRAND.BODY_FONT, fontSize: 12, bold: true, color: textColor,
        valign: "top",
      });
      // Body
      slide.addText(c.body || "", {
        x: d.x + 0.18, y: d.y + 1.48, w: d.w - 0.36, h: d.h - 1.95,
        fontFace: BRAND.BODY_FONT, fontSize: 10, color: textColor,
        lineSpacingMultiple: 1.4, valign: "top",
      });
      // Footer (only on emphasized card per reference)
      if (c.footer) {
        slide.addText(c.footer, {
          x: d.x + 0.18, y: d.y + d.h - 0.45, w: d.w - 0.36, h: 0.30,
          fontFace: BRAND.BODY_FONT, fontSize: 12, bold: true, color: textColor,
          valign: "middle",
        });
      }
    });

    addPageNumber(slide, pageNum);
    return slide;
  }

  // ===== Layout 27: Pie + List Slide =====
  // Left: a "Monthly Report" framed card with a pie + Earned/Spent legend.
  // Right: list of 3 rows each with an icon + label/sublabel + right-aligned amount.
  // `pie`: { earned: {label, value}, spent: {label, value}, earnedPct, spentPct }
  // `rows`: [{ direction: "up"|"down", title, subtitle, amount }]
  function createPieListSlide({ sectionLabel, presentationLabel, title, pie = {}, rows = [], footerBullets = [], pageNum } = {}) {
    const slide = pres.addSlide();
    slide.background = { color: BRAND.WHITE };
    addHeaderLogo(slide);
    addSectionLabel(slide, sectionLabel);
    addPresentationLabel(slide, presentationLabel);

    // Small title (20pt) per reference
    slide.addText(title || "", {
      x: 0.219, y: 0.614, w: 9.721, h: 0.59,
      fontFace: BRAND.BODY_FONT, fontSize: 20, bold: true, color: BRAND.DARK_TEXT,
      valign: "middle",
    });

    // --- LEFT CARD: Monthly Report ---
    const cardX = 1.115, cardY = 2.055, cardW = 5.355, cardH = 3.429;
    slide.addShape(pres.shapes.RECTANGLE, {
      x: cardX, y: cardY, w: cardW, h: cardH,
      fill: { color: BRAND.WHITE }, line: { color: "D9D9D9", width: 0.5 },
    });
    // Blue top accent line
    slide.addShape(pres.shapes.RECTANGLE, {
      x: cardX, y: cardY, w: cardW, h: 0.04,
      fill: { color: BRAND.BLUE }, line: { type: "none" },
    });
    slide.addText("Monthly Report:", {
      x: cardX + 0.30, y: cardY + 0.20, w: 3.0, h: 0.40,
      fontFace: BRAND.BODY_FONT, fontSize: 14, bold: true, color: BRAND.DARK_TEXT,
      valign: "middle",
    });

    // Pie chart — use native pptxgenjs pie chart for accuracy
    const earnedPct = pie.earnedPct != null ? pie.earnedPct : 60;
    const spentPct = pie.spentPct != null ? pie.spentPct : 40;
    try {
      slide.addChart(pres.ChartType.pie, [
        {
          name: "Monthly",
          labels: ["Earned", "Spent"],
          values: [earnedPct, spentPct],
        },
      ], {
        x: 1.294, y: 2.804, w: 2.432, h: 2.623,
        chartColors: [BRAND.BLUE.replace("#", ""), "E6E6E6"],
        showLegend: false, showTitle: false,
        showValue: false, showPercent: true,
        dataLabelColor: "222222",
        dataLabelFontFace: BRAND.BODY_FONT, dataLabelFontSize: 9,
        dataLabelFontBold: true,
      });
    } catch (e) {
      // Fallback: just draw two circles
      slide.addShape(pres.shapes.OVAL, {
        x: 1.294, y: 2.804, w: 2.432, h: 2.623,
        fill: { color: BRAND.BLUE }, line: { type: "none" },
      });
    }

    // Legend/text (right of pie inside card)
    slide.addShape(pres.shapes.OVAL, {
      x: 3.985, y: 3.566, w: 0.11, h: 0.11,
      fill: { color: BRAND.BLUE }, line: { type: "none" },
    });
    slide.addText("Earned", {
      x: 4.189, y: 3.454, w: 0.938, h: 0.248,
      fontFace: BRAND.BODY_FONT, fontSize: 10, bold: true, color: BRAND.DARK_TEXT,
      valign: "middle",
    });
    slide.addText((pie.earned && pie.earned.value) || "$0.00", {
      x: 3.987, y: 3.708, w: 1.484, h: 0.34,
      fontFace: BRAND.BODY_FONT, fontSize: 17, bold: true, color: BRAND.DARK_TEXT,
      valign: "middle",
    });

    slide.addShape(pres.shapes.OVAL, {
      x: 3.989, y: 4.244, w: 0.11, h: 0.11,
      fill: { color: "C7C7C7" }, line: { type: "none" },
    });
    slide.addText("Spent", {
      x: 4.189, y: 4.152, w: 0.938, h: 0.248,
      fontFace: BRAND.BODY_FONT, fontSize: 10, bold: true, color: BRAND.DARK_TEXT,
      valign: "middle",
    });
    slide.addText((pie.spent && pie.spent.value) || "$0.00", {
      x: 3.989, y: 4.39, w: 1.484, h: 0.34,
      fontFace: BRAND.BODY_FONT, fontSize: 17, bold: true, color: BRAND.DARK_TEXT,
      valign: "middle",
    });

    // --- RIGHT: 3 rows stacked ---
    const rowDefs = [
      { y: 2.055, color: BRAND.BLUE }, // up-arrow, blue accent
      { y: 2.804, color: "C7C7C7" },   // down-arrow
      { y: 3.552, color: "C7C7C7" },   // down-arrow
    ];
    rows.slice(0, 3).forEach((r, i) => {
      const d = rowDefs[i];
      // Row background card
      slide.addShape(pres.shapes.RECTANGLE, {
        x: 6.833, y: d.y, w: 5.385, h: 0.646,
        fill: { color: BRAND.WHITE }, line: { color: "F3F3F3", width: 0.5 },
      });
      // Top accent line
      slide.addShape(pres.shapes.RECTANGLE, {
        x: 6.833, y: d.y, w: 5.385, h: 0.03,
        fill: { color: d.color }, line: { type: "none" },
      });
      // Icon circle with arrow glyph
      const iconX = 6.998, iconY = d.y + 0.162;
      slide.addShape(pres.shapes.OVAL, {
        x: iconX, y: iconY, w: 0.398, h: 0.398,
        fill: { color: d.color }, line: { type: "none" },
      });
      slide.addText(r.direction === "down" ? "↓" : "↑", {
        x: iconX, y: iconY, w: 0.398, h: 0.398,
        fontFace: BRAND.BODY_FONT, fontSize: 14, bold: true, color: BRAND.WHITE,
        align: "center", valign: "middle", margin: 0,
      });
      // Title + subtitle
      slide.addText(r.title || "Expenses of Sales", {
        x: 7.60, y: d.y + 0.10, w: 3.40, h: 0.26,
        fontFace: BRAND.BODY_FONT, fontSize: 10, bold: true, color: BRAND.DARK_TEXT,
        valign: "middle",
      });
      slide.addText(r.subtitle || "Net Sales", {
        x: 7.60, y: d.y + 0.36, w: 3.40, h: 0.22,
        fontFace: BRAND.BODY_FONT, fontSize: 8, color: BRAND.DARK_TEXT,
        valign: "middle",
      });
      // Amount (right-aligned)
      slide.addText(r.amount || "$0.00", {
        x: 11.10, y: d.y + 0.16, w: 1.05, h: 0.30,
        fontFace: BRAND.BODY_FONT, fontSize: 14, bold: true, color: BRAND.DARK_TEXT,
        align: "right", valign: "middle",
      });
    });

    // Footer bullets
    if (footerBullets && footerBullets.length) {
      const parts = footerBullets.map((b, i) => ({
        text: b,
        options: {
          bullet: { code: "25CF" }, breakLine: i < footerBullets.length - 1,
        },
      }));
      slide.addText(parts, {
        x: 1.115, y: 5.732, w: 10.728, h: 1.0,
        fontFace: BRAND.BODY_FONT, fontSize: 12, color: BRAND.DARK_TEXT,
        lineSpacingMultiple: 1.4, valign: "top",
      });
    }

    addPageNumber(slide, pageNum);
    return slide;
  }

  // ===== Layout 28: Two-Panel Slide =====
  // Left panel: Monthly Report (same as slide 27 left). Right panel: Total Balance + Statistic pie.
  function createTwoPanelSlide({ sectionLabel, presentationLabel, title, left = {}, right = {}, leftFooter = [], rightFooter = [], pageNum } = {}) {
    const slide = pres.addSlide();
    slide.background = { color: BRAND.WHITE };
    addHeaderLogo(slide);
    addSectionLabel(slide, sectionLabel);
    addPresentationLabel(slide, presentationLabel);

    // Small title (20pt)
    slide.addText(title || "", {
      x: 0.219, y: 0.614, w: 9.721, h: 0.59,
      fontFace: BRAND.BODY_FONT, fontSize: 20, bold: true, color: BRAND.DARK_TEXT,
      valign: "middle",
    });

    // === LEFT: Monthly Report card ===
    const lX = 1.115, lY = 2.055, lW = 5.355, lH = 3.429;
    slide.addShape(pres.shapes.RECTANGLE, {
      x: lX, y: lY, w: lW, h: lH,
      fill: { color: BRAND.WHITE }, line: { color: "D9D9D9", width: 0.5 },
    });
    slide.addShape(pres.shapes.RECTANGLE, {
      x: lX, y: lY, w: lW, h: 0.04,
      fill: { color: BRAND.BLUE }, line: { type: "none" },
    });
    slide.addText(left.title || "Monthly Report:", {
      x: lX + 0.30, y: lY + 0.20, w: 3.0, h: 0.40,
      fontFace: BRAND.BODY_FONT, fontSize: 14, bold: true, color: BRAND.DARK_TEXT,
      valign: "middle",
    });

    const earnedPct = (left.pie && left.pie.earnedPct != null) ? left.pie.earnedPct : 60;
    const spentPct = (left.pie && left.pie.spentPct != null) ? left.pie.spentPct : 40;
    try {
      slide.addChart(pres.ChartType.pie, [
        { name: "Monthly", labels: ["Earned", "Spent"], values: [earnedPct, spentPct] },
      ], {
        x: 1.294, y: 2.961, w: 2.432, h: 2.239,
        chartColors: [BRAND.BLUE.replace("#", ""), "E6E6E6"],
        showLegend: false, showTitle: false,
        showPercent: true,
        dataLabelColor: "222222",
        dataLabelFontFace: BRAND.BODY_FONT, dataLabelFontSize: 9,
        dataLabelFontBold: true,
      });
    } catch (e) { /* ignore */ }

    slide.addShape(pres.shapes.OVAL, {
      x: 3.985, y: 3.566, w: 0.11, h: 0.11,
      fill: { color: BRAND.BLUE }, line: { type: "none" },
    });
    slide.addText("Earned", {
      x: 4.189, y: 3.454, w: 0.938, h: 0.248,
      fontFace: BRAND.BODY_FONT, fontSize: 10, bold: true, color: BRAND.DARK_TEXT,
      valign: "middle",
    });
    slide.addText((left.pie && left.pie.earnedValue) || "$0.00", {
      x: 3.987, y: 3.708, w: 1.484, h: 0.34,
      fontFace: BRAND.BODY_FONT, fontSize: 17, bold: true, color: BRAND.DARK_TEXT,
      valign: "middle",
    });
    slide.addShape(pres.shapes.OVAL, {
      x: 3.989, y: 4.244, w: 0.11, h: 0.11,
      fill: { color: "C7C7C7" }, line: { type: "none" },
    });
    slide.addText("Spent", {
      x: 4.189, y: 4.152, w: 0.938, h: 0.248,
      fontFace: BRAND.BODY_FONT, fontSize: 10, bold: true, color: BRAND.DARK_TEXT,
      valign: "middle",
    });
    slide.addText((left.pie && left.pie.spentValue) || "$0.00", {
      x: 3.989, y: 4.39, w: 1.484, h: 0.34,
      fontFace: BRAND.BODY_FONT, fontSize: 17, bold: true, color: BRAND.DARK_TEXT,
      valign: "middle",
    });

    // Footer bullets left
    if (leftFooter && leftFooter.length) {
      const parts = leftFooter.map((b, i) => ({
        text: b,
        options: { bullet: { code: "25CF" }, breakLine: i < leftFooter.length - 1 },
      }));
      slide.addText(parts, {
        x: 1.115, y: 5.732, w: 5.355, h: 1.20,
        fontFace: BRAND.BODY_FONT, fontSize: 12, color: BRAND.DARK_TEXT,
        lineSpacingMultiple: 1.4, valign: "top",
      });
    }

    // === RIGHT: Total Balance + Statistic pie ===
    // Blue balance block
    slide.addShape(pres.shapes.RECTANGLE, {
      x: 6.864, y: 2.057, w: 2.432, h: 3.449,
      fill: { color: BRAND.BLUE }, line: { type: "none" },
    });
    slide.addText((right.balanceTitle) || "Total Balance", {
      x: 7.064, y: 2.20, w: 2.04, h: 0.35,
      fontFace: BRAND.BODY_FONT, fontSize: 14, bold: true, color: BRAND.WHITE,
      valign: "top",
    });
    slide.addText((right.balanceValue) || "$ 0.00", {
      x: 7.064, y: 2.60, w: 2.04, h: 0.50,
      fontFace: BRAND.BODY_FONT, fontSize: 24, bold: true, color: BRAND.WHITE,
      valign: "top",
    });
    const subItems = right.subItems || [];
    const subYs = [3.503, 4.167, 4.832];
    subItems.slice(0, 3).forEach((it, i) => {
      const parts = [
        { text: it.title || "", options: { bold: true, breakLine: true } },
        { text: it.body || "", options: { bold: false } },
      ];
      slide.addText(parts, {
        x: 7.069, y: subYs[i], w: 2.04, h: 0.60,
        fontFace: BRAND.BODY_FONT, fontSize: 8, color: BRAND.WHITE,
        lineSpacingMultiple: 1.3, valign: "top",
      });
    });

    // Statistic card
    const sX = 9.233, sY = 2.055, sW = 2.985, sH = 3.449;
    slide.addShape(pres.shapes.RECTANGLE, {
      x: sX, y: sY, w: sW, h: sH,
      fill: { color: BRAND.WHITE }, line: { color: "D9D9D9", width: 0.5 },
    });
    slide.addShape(pres.shapes.RECTANGLE, {
      x: sX, y: sY, w: sW, h: 0.04,
      fill: { color: BRAND.BLUE }, line: { type: "none" },
    });
    slide.addText(right.statisticTitle || "Statistic", {
      x: sX + 0.15, y: sY + 0.14, w: sW - 0.30, h: 0.34,
      fontFace: BRAND.BODY_FONT, fontSize: 14, bold: true, color: BRAND.DARK_TEXT,
      align: "center", valign: "middle",
    });

    // Multi-slice pie (default 4 slices)
    const stats = right.statisticSlices || [
      { label: "Alpha", value: 38 },
      { label: "Beta", value: 24 },
      { label: "Gamma", value: 36 },
      { label: "Delta", value: 12 },
    ];
    try {
      slide.addChart(pres.ChartType.pie, [
        {
          name: "Statistic",
          labels: stats.map((s) => s.label),
          values: stats.map((s) => s.value),
        },
      ], {
        x: 9.493, y: 2.793, w: 2.509, h: 2.321,
        chartColors: [BRAND.BLUE_ALT, BRAND.PURPLE, BRAND.RED, BRAND.PINK_HOT],
        showLegend: false, showTitle: false,
        showPercent: true,
        dataLabelColor: "FFFFFF",
        dataLabelFontFace: BRAND.BODY_FONT, dataLabelFontSize: 8,
        dataLabelFontBold: true,
      });
    } catch (e) { /* ignore */ }

    // Footer bullets right
    if (rightFooter && rightFooter.length) {
      const parts = rightFooter.map((b, i) => ({
        text: b,
        options: { bullet: { code: "25CF" }, breakLine: i < rightFooter.length - 1 },
      }));
      slide.addText(parts, {
        x: 6.864, y: 5.732, w: 5.355, h: 1.20,
        fontFace: BRAND.BODY_FONT, fontSize: 12, color: BRAND.DARK_TEXT,
        lineSpacingMultiple: 1.4, valign: "top",
      });
    }

    addPageNumber(slide, pageNum);
    return slide;
  }

  // ===== Layout 29: Line Chart Slide =====
  // Big title + body on left, native pptxgenjs line chart on the right.
  // `chart`: { labels: [...], series: [{ name, values, color }] }
  function createLineChartSlide({ sectionLabel, presentationLabel, title, bodyTitle, body, chart = {}, pageNum } = {}) {
    const slide = pres.addSlide();
    slide.background = { color: BRAND.WHITE };
    addHeaderLogo(slide);
    addSectionLabel(slide, sectionLabel);
    addPresentationLabel(slide, presentationLabel);

    addBigWrapTitle(slide, title);
    addLeftBodyBlock(slide, { title: bodyTitle, body });

    const labels = chart.labels || ["Team 1", "Team 2", "Team 3", "Team 4"];
    const series = chart.series && chart.series.length
      ? chart.series
      : [
          { name: "Dribbble", values: [24, 36, 12, 38], color: BRAND.BLUE },
          { name: "Balance", values: [89, 24, 37, 63], color: BRAND.RED },
        ];

    const chartData = series.map((s) => ({
      name: s.name, labels: labels, values: s.values,
    }));

    try {
      slide.addChart(pres.ChartType.line, chartData, {
        x: 6.649, y: 1.481, w: 5.57, h: 4.098,
        chartColors: series.map((s) => (s.color || BRAND.BLUE).replace("#", "")),
        lineDataSymbol: "circle",
        lineDataSymbolSize: 10,
        lineSize: 2,
        showLegend: false, showTitle: true,
        title: "Points scored", titleFontSize: 10, titleFontFace: BRAND.BODY_FONT,
        titleColor: BRAND.DARK_TEXT, titleAlign: "left",
        catAxisLabelFontFace: BRAND.BODY_FONT, catAxisLabelFontSize: 9,
        valAxisLabelFontFace: BRAND.BODY_FONT, valAxisLabelFontSize: 9,
      });
    } catch (e) {
      // Fallback grey box
      slide.addShape(pres.shapes.RECTANGLE, {
        x: 6.649, y: 1.481, w: 5.57, h: 4.098,
        fill: { color: BRAND.LIGHT_BG }, line: { type: "none" },
      });
    }

    // Legend dots + labels (two series default)
    const legendDefs = [
      { x: 9.925, y: 5.895, textX: 10.051 },
      { x: 11.008, y: 5.895, textX: 11.134 },
    ];
    series.slice(0, 2).forEach((s, i) => {
      const d = legendDefs[i];
      slide.addShape(pres.shapes.OVAL, {
        x: d.x, y: d.y, w: 0.084, h: 0.089,
        fill: { color: s.color || BRAND.BLUE }, line: { type: "none" },
      });
      slide.addText(s.name || "", {
        x: d.textX, y: 5.755, w: 1.027, h: 0.37,
        fontFace: BRAND.BODY_FONT, fontSize: 10, bold: true, color: BRAND.DARK_TEXT,
        valign: "middle",
      });
    });

    addPageNumber(slide, pageNum);
    return slide;
  }

  // ===== Layout 30: Pictogram Slide =====
  // Rows of tiny person icons (rectangles as a simplified silhouette) — filled to show a proportion.
  // `rows`: [{ label, sublabel, color, filled, total }] — `filled` is icons shown colored; rest are faded.
  function createPictogramSlide({ sectionLabel, presentationLabel, title, rows = [], pageNum } = {}) {
    const slide = pres.addSlide();
    slide.background = { color: BRAND.WHITE };
    addHeaderLogo(slide);
    addSectionLabel(slide, sectionLabel);
    addPresentationLabel(slide, presentationLabel);

    addBigWrapTitle(slide, title);

    // Default color set matches the reference (Blue, Red, Pink Hot, Purple, Violet-Purple 7030BD)
    const defaultColors = [BRAND.BLUE, BRAND.RED, BRAND.PINK_HOT, BRAND.PURPLE, "7030BD"];

    // Row Y positions per reference: rows at 2.965, 3.839, 4.705, 5.514, 6.32
    const rowYs = [2.965, 3.839, 4.705, 5.514, 6.32];
    // Icon grid params: 25 columns, spacing 0.293" per column, starting at x=5.279 per row 1.
    // Rows are slightly offset (row 1 starts at 5.279, row 2 at 5.301, etc.). We'll use 5.28 for all.
    const iconStartX = 5.28;
    const iconSpacing = 0.293;
    const iconW = 0.188;
    const iconH = 0.464;
    const totalIcons = 25;

    // Simple person-silhouette built from 2 rectangles (head + body).
    function addPersonIcon(x, y, color, transparency = 0) {
      const headW = iconW * 0.45;
      const headH = iconH * 0.28;
      // Head: small oval
      slide.addShape(pres.shapes.OVAL, {
        x: x + (iconW - headW) / 2, y: y, w: headW, h: headH,
        fill: { color, transparency }, line: { type: "none" },
      });
      // Body: rounded rectangle
      slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
        x: x, y: y + headH + 0.02, w: iconW, h: iconH - headH - 0.02,
        fill: { color, transparency }, line: { type: "none" }, rectRadius: 0.04,
      });
    }

    rows.slice(0, 5).forEach((r, i) => {
      const y = rowYs[i];
      const iconY = y - 0.148; // icons centered on label baseline

      const color = r.color || defaultColors[i % defaultColors.length];
      const filled = r.filled != null ? r.filled : Math.max(1, Math.round(totalIcons * 0.6));

      // Label text (left side)
      slide.addText(r.label || "", {
        x: 1.116, y: y + 0.245, w: 2.686, h: 0.315,
        fontFace: BRAND.BODY_FONT, fontSize: 14, bold: true, color,
        valign: "middle", margin: 0,
      });
      slide.addText(r.sublabel || "", {
        x: 1.116, y: y + 0.538, w: 2.686, h: 0.248,
        fontFace: BRAND.BODY_FONT, fontSize: 10, color: BRAND.DARK_TEXT,
        valign: "middle", margin: 0,
      });

      // Icon row
      for (let c = 0; c < totalIcons; c++) {
        const x = iconStartX + c * iconSpacing;
        const transparency = c < filled ? 0 : 75;
        addPersonIcon(x, iconY, color, transparency);
      }
    });

    addPageNumber(slide, pageNum);
    return slide;
  }

  return {
    BRAND,
    // Chrome
    addPageNumber, addHeaderLogo, addSectionLabel, addPresentationLabel, addSlideTitle, addContentChrome,
    // Layouts — core 8
    createCoverSlide,
    createAgendaTimeline,
    createSectionDivider,
    createTwoColBulletsSlide,
    createBulletsImageSlide,
    createImageBulletsSlide,
    createTableSlide,
    createStatCirclesSlide,
    // Layouts — extended
    createBrandGuideSlide,
    createClosingPhotoSlide,
    createClosingSimpleSlide,
    createAgendaAltSlide,
    createSectionIntro,
    createGrid6Slide,
    createHierarchicalBulletsSlide,
    // Layouts 20-30
    createVennSlide,
    createPieQuadrantSlide,
    createNestedCirclesSlide,
    createDonutCardsSlide,
    createDonutRowSlide,
    createBarBlocksSlide,
    createStaircaseCardsSlide,
    createPieListSlide,
    createTwoPanelSlide,
    createLineChartSlide,
    createPictogramSlide,
  };
}

module.exports = { makeHelpers, BRAND };
