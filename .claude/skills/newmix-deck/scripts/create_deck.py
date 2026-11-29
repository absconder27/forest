#!/usr/bin/env python3
"""newmix-deck — JSON 스펙 → Google Slides (월간 뉴믹스 다크 그리드 스타일).

Usage:
    python3 create_deck.py --json /path/to/spec.json
    python3 create_deck.py --json-stdin
    python3 create_deck.py --json spec.json --update-id <FILE_ID>
    python3 create_deck.py --json spec.json --name "Deck Title"

JSON schema: references/slide_schema.md 참조.
Output: 최종 Google Slides URL을 stdout에 출력.
"""

import argparse
import hashlib
import json
import os
import sys
import tempfile
import urllib.request
from typing import List, Optional

GWS_PATH = "/Users/forest/forest-at-newmix/00-system/02-scripts/gws"
sys.path.insert(0, GWS_PATH)

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(SKILL_DIR, "assets")

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from googleapiclient.http import MediaFileUpload
from PIL import Image
from gws_auth import get_service


# ── 스타일 상수 ──
BG = RGBColor(0x00, 0x00, 0x00)
FG = RGBColor(0xFF, 0xFF, 0xFF)
SUB = RGBColor(0xA8, 0xA8, 0xA8)
DIM = RGBColor(0x6A, 0x6A, 0x6A)
ACCENT = RGBColor(0xF4, 0xB2, 0x2D)
CELL_BG = RGBColor(0x12, 0x12, 0x12)

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)


# ── 이미지 다운로드 ──
def download(url: str, dest_dir: str) -> Optional[str]:
    try:
        fname = url.rsplit("/", 1)[-1].split("?")[0]
        if not fname or "." not in fname:
            fname = hashlib.md5(url.encode()).hexdigest() + ".jpg"
        dest = os.path.join(dest_dir, fname)
        if os.path.exists(dest):
            return dest
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as r, open(dest, "wb") as f:
            f.write(r.read())
        return dest
    except Exception as e:
        print(f"  [WARN] download fail: {url} → {e}", file=sys.stderr)
        return None


# ── 공통 유틸 ──
def set_bg(slide):
    f = slide.background.fill
    f.solid()
    f.fore_color.rgb = BG


def add_header(slide, header: dict):
    """상단 4컬럼 헤더."""
    cols = [
        (Inches(0.5), Inches(2.5), header.get("left", ""), PP_ALIGN.LEFT),
        (Inches(3.2), Inches(2.5), header.get("date", ""), PP_ALIGN.LEFT),
        (Inches(7.0), Inches(2.5), header.get("brand", "newmix"), PP_ALIGN.LEFT),
        (Inches(11.0), Inches(1.83), header.get("right", ""), PP_ALIGN.RIGHT),
    ]
    for left, w, text, align in cols:
        if not text:
            continue
        tb = slide.shapes.add_textbox(left, Inches(0.25), w, Inches(0.35))
        tf = tb.text_frame
        tf.margin_left = tf.margin_right = 0
        tf.margin_top = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.text = text
        p.alignment = align
        run = p.runs[0]
        run.font.size = Pt(10)
        run.font.bold = True
        run.font.color.rgb = FG


def fit_image(slide, img_path: str, box_l, box_t, box_w, box_h):
    """박스 안에 비율 유지 contain-fit."""
    try:
        with Image.open(img_path) as im:
            iw, ih = im.size
        img_ratio = iw / ih
        box_ratio = box_w / box_h
        if img_ratio > box_ratio:
            w = box_w
            h = int(box_w / img_ratio)
        else:
            h = box_h
            w = int(box_h * img_ratio)
        left = box_l + (box_w - w) // 2
        top = box_t + (box_h - h) // 2
        slide.shapes.add_picture(img_path, left, top, width=w, height=h)
    except Exception as e:
        print(f"  [WARN] embed fail: {img_path} → {e}", file=sys.stderr)


def add_grid(slide, images: List[str], img_dir: str,
             grid_l, grid_t, grid_w, grid_h, cols: int, rows: int,
             gap=Emu(45000)):
    """N×M 이미지 그리드 (각 셀 contain-fit + 어두운 배경)."""
    cell_w = (grid_w - gap * (cols - 1)) // cols
    cell_h = (grid_h - gap * (rows - 1)) // rows
    for idx, url in enumerate(images[: cols * rows]):
        r = idx // cols
        c = idx % cols
        cl = grid_l + c * (cell_w + gap)
        ct = grid_t + r * (cell_h + gap)
        bg_rect = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, cl, ct, cell_w, cell_h)
        bg_rect.fill.solid()
        bg_rect.fill.fore_color.rgb = CELL_BG
        bg_rect.line.fill.background()
        path = download(url, img_dir)
        if path:
            fit_image(slide, path, cl, ct, cell_w, cell_h)


def add_left_text(slide, title: str, body: str,
                  left=Inches(0.5), top=Inches(1.0), width=Inches(4.3)):
    """좌측 타이틀 + 위계 불릿 본문."""
    # 타이틀
    tb = slide.shapes.add_textbox(left, top, width, Inches(2.0))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = 0
    for i, line in enumerate(title.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = line
        if p.runs:
            run = p.runs[0]
            run.font.size = Pt(28)
            run.font.bold = True
            run.font.color.rgb = FG
        p.space_after = Pt(0)

    # 본문
    tb2 = slide.shapes.add_textbox(left, top + Inches(2.2), width, Inches(5.0))
    tf2 = tb2.text_frame
    tf2.word_wrap = True
    tf2.margin_left = tf2.margin_right = 0
    for i, line in enumerate(body.split("\n")):
        p = tf2.paragraphs[0] if i == 0 else tf2.add_paragraph()
        p.text = line
        if not p.runs:
            p.space_after = Pt(2)
            continue
        run = p.runs[0]
        run.font.size = Pt(11)
        if line.startswith("■"):
            run.font.size = Pt(13)
            run.font.bold = True
            run.font.color.rgb = ACCENT
            p.space_before = Pt(8)
        elif line.startswith("•"):
            run.font.color.rgb = FG
        elif line.startswith(">"):
            run.font.color.rgb = SUB
            run.font.size = Pt(10)
        elif line.startswith("→"):
            run.font.bold = True
            run.font.color.rgb = ACCENT
        else:
            run.font.color.rgb = FG
        p.space_after = Pt(2)


# ── 슬라이드 빌더 ──
def build_title(prs, sd: dict, header: dict):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    add_header(slide, header)

    top_cap = sd.get("top_caption", "")
    if top_cap:
        cap = slide.shapes.add_textbox(Inches(0), Inches(1.7), SLIDE_W, Inches(0.4))
        p = cap.text_frame.paragraphs[0]
        p.text = top_cap
        p.alignment = PP_ALIGN.CENTER
        run = p.runs[0]
        run.font.size = Pt(14)
        run.font.color.rgb = SUB

    wm = slide.shapes.add_textbox(Inches(0), Inches(2.4), SLIDE_W, Inches(3.5))
    tf = wm.text_frame
    tf.margin_left = tf.margin_right = 0
    p = tf.paragraphs[0]
    p.text = sd.get("wordmark", "")
    p.alignment = PP_ALIGN.CENTER
    run = p.runs[0]
    run.font.size = Pt(sd.get("wordmark_size", 120))
    run.font.bold = True
    run.font.color.rgb = FG

    bot_cap = sd.get("bottom_caption", "")
    if bot_cap:
        sub = slide.shapes.add_textbox(Inches(0), Inches(6.0), SLIDE_W, Inches(0.5))
        p = sub.text_frame.paragraphs[0]
        p.text = bot_cap
        p.alignment = PP_ALIGN.CENTER
        run = p.runs[0]
        run.font.size = Pt(16)
        run.font.bold = True
        run.font.color.rgb = ACCENT


def build_cover_image(prs, sd: dict, header: dict):
    """배경 이미지(월간 뉴믹스 커버)를 16:9로 crop 후 꽉 채우고 제목 텍스트 얹기."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)

    img_rel = sd.get("image", "cover_newmix.png")
    img_path = img_rel if os.path.isabs(img_rel) else os.path.join(ASSETS_DIR, img_rel)
    if os.path.exists(img_path):
        # 슬라이드 비율에 맞게 cover-crop 후 임시 파일로 저장
        box_ratio = float(SLIDE_W) / float(SLIDE_H)  # 1.778
        with Image.open(img_path) as im:
            iw, ih = im.size
            img_ratio = iw / ih
            if img_ratio < box_ratio:
                new_h = int(iw / box_ratio)
                y0 = (ih - new_h) // 2
                cropped = im.crop((0, y0, iw, y0 + new_h))
            elif img_ratio > box_ratio:
                new_w = int(ih * box_ratio)
                x0 = (iw - new_w) // 2
                cropped = im.crop((x0, 0, x0 + new_w, ih))
            else:
                cropped = im.copy()
            tmp_cover = os.path.join(tempfile.gettempdir(),
                                     f"nmdeck_cover_{os.getpid()}.png")
            cropped.save(tmp_cover)
        slide.shapes.add_picture(tmp_cover, 0, 0, width=SLIDE_W, height=SLIDE_H)
    else:
        print(f"  [WARN] cover image not found: {img_path}", file=sys.stderr)

    # "월간 뉴믹스" 자리(슬라이드 Top ≈ 3.08") 검정 박스로 원본 텍스트 가리고 제목 얹기
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,
                                 Inches(3.5), Inches(3.05),
                                 Inches(6.333), Inches(0.55))
    bg.fill.solid()
    bg.fill.fore_color.rgb = BG
    bg.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0), Inches(3.08), SLIDE_W, Inches(0.6))
    p = tb.text_frame.paragraphs[0]
    p.text = sd.get("title", "")
    p.alignment = PP_ALIGN.CENTER
    if p.runs:
        run = p.runs[0]
        run.font.size = Pt(sd.get("title_size", 24))
        run.font.bold = True
        run.font.color.rgb = FG


def build_text(prs, sd: dict, header: dict):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    add_header(slide, header)
    add_left_text(slide, sd["title"], sd.get("body", ""),
                  left=Inches(0.5), top=Inches(1.0), width=Inches(12.3))


def _set_cell_border(cell, color="888888", width_emu=12700):
    """셀 4변 테두리 (스키마 순서대로 추가)."""
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
        existing = tcPr.find(qn(tag))
        if existing is not None:
            tcPr.remove(existing)
        ln = tcPr.makeelement(qn(tag),
                              {"w": str(width_emu), "cap": "flat",
                               "cmpd": "sng", "algn": "ctr"})
        fill = ln.makeelement(qn("a:solidFill"), {})
        clr = fill.makeelement(qn("a:srgbClr"), {"val": color})
        fill.append(clr)
        ln.append(fill)
        tcPr.append(ln)


def _style_cell(cell, text, bg=BG, fg=FG, size=12, bold=False,
                align=PP_ALIGN.CENTER):
    cell.fill.solid()
    cell.fill.fore_color.rgb = bg
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.margin_left = cell.margin_right = Inches(0.05)
    cell.margin_top = cell.margin_bottom = Inches(0.03)
    tf = cell.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.alignment = align
    if p.runs:
        run = p.runs[0]
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = fg
    _set_cell_border(cell)


def build_timeline(prs, sd: dict, header: dict):
    """월별 타임라인 표 (다크 그리드). 병합(colspan) 지원."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    add_header(slide, header)

    # 큰 제목
    tb = slide.shapes.add_textbox(Inches(0.5), Inches(1.1), Inches(12.3), Inches(1.3))
    p = tb.text_frame.paragraphs[0]
    p.text = sd.get("title", "")
    if p.runs:
        run = p.runs[0]
        run.font.size = Pt(sd.get("title_size", 40))
        run.font.bold = True
        run.font.color.rgb = FG

    columns = sd["columns"]
    rows_data = sd.get("rows", [])
    ncols = len(columns)
    nrows = 1 + len(rows_data)

    tbl_l = Inches(0.5)
    tbl_t = Inches(sd.get("table_top", 3.3))
    tbl_w = SLIDE_W - Inches(1.0)
    tbl_h = Inches(sd.get("table_height", 2.4))

    gtbl = slide.shapes.add_table(nrows, ncols, tbl_l, tbl_t, tbl_w, tbl_h).table
    gtbl.first_row = False
    gtbl.horz_banding = False

    # 컬럼 폭: 첫 칸(라벨) 좁게, 나머지 균등
    label_w = Inches(sd.get("label_width", 0.85))
    gtbl.columns[0].width = label_w
    if ncols > 1:
        rest = int((tbl_w - label_w) // (ncols - 1))
        for c in range(1, ncols):
            gtbl.columns[c].width = rest

    # 헤더행
    for c, head in enumerate(columns):
        _style_cell(gtbl.cell(0, c), head, bg=BG, fg=FG, size=14, bold=True)

    # 데이터행: 먼저 전체 빈 셀 스타일, 그다음 병합+텍스트
    for r in range(len(rows_data)):
        for c in range(ncols):
            _style_cell(gtbl.cell(r + 1, c), "", bg=BG, fg=FG, size=11)

    for r, cells in enumerate(rows_data):
        tr = r + 1
        for spec in cells:
            c0 = spec["col"]
            span = spec.get("colspan", 1)
            cell = gtbl.cell(tr, c0)
            if span > 1:
                cell.merge(gtbl.cell(tr, c0 + span - 1))
            _style_cell(cell, spec.get("text", ""), bg=BG, fg=FG,
                        size=spec.get("size", 11), bold=spec.get("bold", False))


def build_grid(prs, sd: dict, header: dict, img_dir: str):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    add_header(slide, header)
    add_left_text(slide, sd["title"], sd.get("body", ""),
                  left=Inches(0.5), top=Inches(1.0), width=Inches(4.3))
    grid_l = Inches(5.2)
    grid_t = Inches(1.0)
    grid_w = SLIDE_W - grid_l - Inches(0.5)
    grid_h = Inches(6.0)
    add_grid(slide, sd.get("images", []), img_dir,
             grid_l, grid_t, grid_w, grid_h,
             sd.get("cols", 2), sd.get("rows", 2))


# ── 메인 ──
def build_deck(spec: dict, update_id: Optional[str] = None,
               name_override: Optional[str] = None) -> str:
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    header = spec.get("header", {})
    slides = spec.get("slides", [])

    img_dir = tempfile.mkdtemp(prefix="nmdeck_")
    print(f"[info] image dir: {img_dir}", file=sys.stderr)

    for i, sd in enumerate(slides, 1):
        t = sd.get("type", "text")
        title = sd.get("title", "") or sd.get("wordmark", "(title)")
        print(f"  [{i}/{len(slides)}] {t}: {title.splitlines()[0][:40]}", file=sys.stderr)
        if t == "title":
            build_title(prs, sd, header)
        elif t == "cover_image":
            build_cover_image(prs, sd, header)
        elif t == "text":
            build_text(prs, sd, header)
        elif t == "grid":
            build_grid(prs, sd, header, img_dir)
        elif t == "timeline":
            build_timeline(prs, sd, header)
        else:
            print(f"  [WARN] unknown slide type: {t}", file=sys.stderr)

    tmp = os.path.join(tempfile.gettempdir(), f"newmix_deck_{os.getpid()}.pptx")
    prs.save(tmp)

    drive = get_service("drive")
    media = MediaFileUpload(
        tmp,
        mimetype="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        resumable=True,
    )
    target_id = update_id or spec.get("drive_file_id")
    file = None
    if target_id:
        try:
            file = drive.files().update(
                fileId=target_id, media_body=media, fields="id,webViewLink"
            ).execute()
            print(f"[info] updated existing: {target_id}", file=sys.stderr)
        except Exception as e:
            print(f"[warn] update failed ({e}), creating new", file=sys.stderr)
    if file is None:
        meta = {
            "name": name_override or spec.get("title", "Newmix Deck"),
            "mimeType": "application/vnd.google-apps.presentation",
        }
        file = drive.files().create(
            body=meta, media_body=media, fields="id,webViewLink"
        ).execute()
        print(f"[info] created new: {file['id']}", file=sys.stderr)

    os.remove(tmp)
    return file["webViewLink"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", help="JSON spec file path")
    ap.add_argument("--json-stdin", action="store_true", help="Read spec from stdin")
    ap.add_argument("--update-id", help="Existing Drive file ID to overwrite")
    ap.add_argument("--name", help="Override title (file name on Drive)")
    args = ap.parse_args()

    if args.json_stdin:
        spec = json.load(sys.stdin)
    elif args.json:
        with open(args.json, encoding="utf-8") as f:
            spec = json.load(f)
    else:
        ap.error("provide --json or --json-stdin")

    url = build_deck(spec, update_id=args.update_id, name_override=args.name)
    print(url)


if __name__ == "__main__":
    main()
