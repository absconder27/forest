#!/usr/bin/env python3
"""도쿄바나나 역대 GWP 벤치마크 — 월간 뉴믹스 스타일 (16:9 다크/그리드)"""

import sys, os, tempfile, urllib.request, hashlib
from typing import Optional, List, Dict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE
from googleapiclient.http import MediaFileUpload
from PIL import Image
from gws_auth import get_service

EXISTING_FILE_ID = "113VHsVTDyx1lCnmso0--TURn9SsA5Yiy1YFx0jfryV0"

# ── 컬러 ──
BG = RGBColor(0x00, 0x00, 0x00)
FG = RGBColor(0xFF, 0xFF, 0xFF)
SUB = RGBColor(0xA8, 0xA8, 0xA8)
DIM = RGBColor(0x6A, 0x6A, 0x6A)
ACCENT = RGBColor(0xF4, 0xB2, 0x2D)

# ── 16:9 ──
SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

# 헤더 텍스트
HEADER_LEFT = "tokyo banana research"
HEADER_DATE = "2026.4.13"
HEADER_BRAND = "newmix"
HEADER_RIGHT = "Brand Benchmark"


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
        print(f"  [WARN] download fail: {url} → {e}")
        return None


# ── 공통: 배경/헤더 ──
def set_bg(slide):
    f = slide.background.fill
    f.solid()
    f.fore_color.rgb = BG


def add_header(slide):
    """상단 4컬럼 헤더"""
    cols = [
        (Inches(0.5), Inches(2.5), HEADER_LEFT, PP_ALIGN.LEFT),
        (Inches(3.2), Inches(2.5), HEADER_DATE, PP_ALIGN.LEFT),
        (Inches(7.0), Inches(2.5), HEADER_BRAND, PP_ALIGN.LEFT),
        (Inches(11.0), Inches(1.83), HEADER_RIGHT, PP_ALIGN.RIGHT),
    ]
    for left, w, text, align in cols:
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
    """이미지를 박스 안에 비율 유지하며 cover(채움). 박스를 넘는 부분은 자르듯이 width/height 모두 채움."""
    try:
        with Image.open(img_path) as im:
            iw, ih = im.size
        img_ratio = iw / ih
        box_ratio = box_w / box_h
        # contain (전부 보이게)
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
        print(f"  [WARN] embed fail: {e}")


def add_grid(slide, images: List[str], img_dir: str,
             grid_l, grid_t, grid_w, grid_h, cols: int, rows: int, gap=Emu(45000)):
    """이미지 그리드 배치. 셀은 contain 방식."""
    cell_w = (grid_w - gap * (cols - 1)) // cols
    cell_h = (grid_h - gap * (rows - 1)) // rows
    for idx, url in enumerate(images[: cols * rows]):
        r = idx // cols
        c = idx % cols
        cl = grid_l + c * (cell_w + gap)
        ct = grid_t + r * (cell_h + gap)
        # 셀 배경 (어둡게)
        bg_rect = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, cl, ct, cell_w, cell_h)
        bg_rect.fill.solid()
        bg_rect.fill.fore_color.rgb = RGBColor(0x12, 0x12, 0x12)
        bg_rect.line.fill.background()
        # 이미지
        path = download(url, img_dir)
        if path:
            fit_image(slide, path, cl, ct, cell_w, cell_h)


def add_left_text(slide, title: str, body: str,
                  left=Inches(0.5), top=Inches(1.0), width=Inches(4.5)):
    """좌측 타이틀 + 본문 영역"""
    # 타이틀
    tb = slide.shapes.add_textbox(left, top, width, Inches(2.0))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = 0
    for i, line in enumerate(title.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = line
        run = p.runs[0]
        run.font.size = Pt(28)
        run.font.bold = True
        run.font.color.rgb = FG
        p.space_after = Pt(0)

    # 본문
    body_top = top + Inches(2.2)
    tb2 = slide.shapes.add_textbox(left, body_top, width, Inches(5.0))
    tf2 = tb2.text_frame
    tf2.word_wrap = True
    tf2.margin_left = tf2.margin_right = 0
    for i, line in enumerate(body.split("\n")):
        p = tf2.paragraphs[0] if i == 0 else tf2.add_paragraph()
        p.text = line
        if not p.runs:
            continue
        run = p.runs[0]
        run.font.size = Pt(11)
        # 분기: ■ 헤더, • 불릿, > 서브불릿, 일반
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
def build_title_slide(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    add_header(slide)

    # "월간 뉴믹스" 류의 작은 캡션
    cap = slide.shapes.add_textbox(Inches(0), Inches(1.7), SLIDE_W, Inches(0.4))
    p = cap.text_frame.paragraphs[0]
    p.text = "Tokyo Banana — Gift With Purchase Archive"
    p.alignment = PP_ALIGN.CENTER
    run = p.runs[0]
    run.font.size = Pt(14)
    run.font.color.rgb = SUB

    # 거대 워드마크
    wm = slide.shapes.add_textbox(Inches(0), Inches(2.4), SLIDE_W, Inches(3.5))
    tf = wm.text_frame
    tf.margin_left = tf.margin_right = 0
    p = tf.paragraphs[0]
    p.text = "tokyo banana"
    p.alignment = PP_ALIGN.CENTER
    run = p.runs[0]
    run.font.size = Pt(120)
    run.font.bold = True
    run.font.color.rgb = FG

    # 부제
    sub = slide.shapes.add_textbox(Inches(0), Inches(6.0), SLIDE_W, Inches(0.5))
    p = sub.text_frame.paragraphs[0]
    p.text = "역대 GWP / 콜라보 캠페인 벤치마크 리포트"
    p.alignment = PP_ALIGN.CENTER
    run = p.runs[0]
    run.font.size = Pt(16)
    run.font.color.rgb = ACCENT
    run.font.bold = True


def build_text_slide(prs, title: str, body: str):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    add_header(slide)
    # 본문 폭 넓게
    add_left_text(slide, title, body, left=Inches(0.5), top=Inches(1.0), width=Inches(12.3))


def build_grid_slide(prs, title: str, body: str, images: List[str],
                     img_dir: str, cols: int, rows: int):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    add_header(slide)
    add_left_text(slide, title, body, left=Inches(0.5), top=Inches(1.0), width=Inches(4.3))
    # 그리드 영역 (오른쪽)
    grid_l = Inches(5.2)
    grid_t = Inches(1.0)
    grid_w = SLIDE_W - grid_l - Inches(0.5)
    grid_h = Inches(6.0)
    add_grid(slide, images, img_dir, grid_l, grid_t, grid_w, grid_h, cols, rows)


# ── 슬라이드 데이터 ──
SLIDES = [
    {"type": "title"},

    {"type": "text",
     "title": "왜 도쿄바나나인가",
     "body": (
         "1991년 론칭, 누적 판매 20억 개 돌파\n"
         "バナナカスタードスポンジ 카테고리 세계 1위\n"
         "역대 187종+ 시즈널·콜라보 상품\n"
         "\n"
         "■ GWP 운용의 3대 특징\n"
         "• 수량 × 기간 × 매장의 3중 한정 → FOMO 극대화\n"
         "• 자체 기념일(8/7)을 연중 고정 GWP 앵커로 활용\n"
         "• 캐릭터 IP = 상설 라인 + 주년 라인 2트랙"
     )},

    {"type": "text",
     "title": "역대 주요 GWP / 콜라보 연표",
     "body": (
         "■ 2018  도쿄바나나의 날 제정 (8/7, 매년 GWP 앵커)\n"
         "■ 2020  유니클로 감사제 콜라보 (6월·11월)\n"
         "■ 2021  30주년 / 포켓몬 상시 라인 (피카츄·이브이)\n"
         "■ 2022  유니클로 감사제 재진행 (5월)\n"
         "■ 2024.09  닥터옐로우 에코백 1,000개 → 6일 완판\n"
         "■ 2024.10  포켓몬 3탄 포챠마 (북국 버터밀크맛)\n"
         "■ 2025.07  피카츄 도쿄바나나 JR도쿄역 한정샵\n"
         "■ 2025.08  8/7 GWP — 3,000엔↑ 구매 시 킨차쿠 (7,000개)\n"
         "■ 2026.03  35주년 콜라보 이어 1탄: 모치치 키체인"
     )},

    {"type": "grid", "cols": 2, "rows": 2,
     "title": "CASE 1.\n도쿄바나나의 날 (8/7)",
     "body": (
         "자체 제정 기념일을\n연중 고정 GWP 앵커로.\n"
         "\n"
         "■ 2025년 조건\n"
         "• 구매 조건: 3,000엔(세포) 이상\n"
         "• 증정: 오리지널 킨차쿠\n"
         "• 수량: 전 매장 합계 7,000개\n"
         "• 대상: JR도쿄역, 하네다, 온라인몰\n"
         "\n"
         "→ 도쿄바나나 1개 딱 맞는 사이즈\n"
         "   = 제품과 GWP의 물리적 연동"
     ),
     "images": [
         "https://prcdn.freetls.fastly.net/release_image/25606/1685/25606-1685-d708ec98ceefe521d521f260a80e3d16-1300x900.jpg",
         "https://prcdn.freetls.fastly.net/release_image/25606/1685/25606-1685-f2e06bd0545395a69ab839fd16f5813d-1300x900.jpg",
         "https://prcdn.freetls.fastly.net/release_image/25606/1685/25606-1685-588072598244151c3ff6c5c9dfd73cfb-1300x900.jpg",
         "https://prcdn.freetls.fastly.net/release_image/25606/1685/25606-1685-edcbaf83ea4c613d7d9e799026326263-1300x900.jpg",
     ]},

    {"type": "grid", "cols": 2, "rows": 2,
     "title": "CASE 1-b.\n8/7 굿즈 라인업",
     "body": (
         "증정(GWP) + 판매(MD)\n2트랙 병행 운영.\n"
         "\n"
         "■ 판매 굿즈\n"
         "• 숄더백 + 도쿄바나나 세트\n"
         "• 마스코트 / 미니타올\n"
         "• 배스타올\n"
         "• 스페셜 세트 (온라인 전용)\n"
         "\n"
         "→ GWP는 \"증정용 간소 버전\"\n"
         "   판매는 \"풀 사이즈 고급 버전\"\n"
         "   = 그레이드 분리로 수집 유도"
     ),
     "images": [
         "https://prcdn.freetls.fastly.net/release_image/25606/1685/25606-1685-653ce04a659aea37631b1d6e513735a4-1300x900.jpg",
         "https://prcdn.freetls.fastly.net/release_image/25606/1685/25606-1685-3aafb0646f8d5175e2d430d7dc484f12-1306x1306.jpg",
         "https://prcdn.freetls.fastly.net/release_image/25606/1685/25606-1685-bdf45a4dc0c0b5ffb8c49f165ac5b7c1-1300x900.jpg",
         "https://prcdn.freetls.fastly.net/release_image/25606/1685/25606-1685-3096b59af282903fce57acece377b3fe-1300x900.jpg",
     ]},

    {"type": "grid", "cols": 2, "rows": 2,
     "title": "CASE 2.\n35주년 모치치 (2026)",
     "body": (
         "주년 프로모션을\n\"1년짜리 콜라보 이어\"로 확장.\n"
         "\n"
         "■ 2026.03.17 온라인 / 03.19 매장\n"
         "• 키체인: 2,300엔\n"
         "• 키체인 세트: 3,300엔\n"
         "\n"
         "■ 판매처 단 2곳 (JR도쿄역)\n"
         "• 도쿄바나나s\n"
         "• 긴노부도 SWEETS GATE TOKYO\n"
         "\n"
         "→ 1인 1점 한정 = 극한 스카시티"
     ),
     "images": [
         "https://prcdn.freetls.fastly.net/release_image/25606/1925/25606-1925-d241dc3ecbb37a88508808cf3ae85551-1000x692.jpg",
         "https://prcdn.freetls.fastly.net/release_image/25606/1925/25606-1925-28ed28707a299565e953370232023456-1000x692.jpg",
         "https://prcdn.freetls.fastly.net/release_image/25606/1925/25606-1925-4184f94014d9187f007624717575ed4b-1000x692.jpg",
         "https://prcdn.freetls.fastly.net/release_image/25606/1925/25606-1925-ee1df62f1779846d2c920615b0b67ad4-1000x692.jpg",
     ]},

    {"type": "grid", "cols": 2, "rows": 2,
     "title": "CASE 3.\n유니클로 감사제 (2020~2022)",
     "body": (
         "타 브랜드 리테일 트래픽을 빌려\n도달 확장한 이례적 사례.\n"
         "\n"
         "■ 진행 이력\n"
         "• 2020.06 (4일) / 11 (4일)\n"
         "• 2022.05 재진행\n"
         "\n"
         "■ 조건\n"
         "• 도내 유니클로 매장 내점객\n"
         "• 구매 조건 없음, 선착순\n"
         "• 한정 디자인 패키지\n"
         "\n"
         "→ 한국 적용:\n"
         "   무신사 / 올리브영 / GS25 팝업"
     ),
     "images": [
         "https://prtimes.jp/i/25606/322/resize/d25606-322-475580-0.jpg",
         "https://prtimes.jp/i/25606/322/resize/d25606-322-362059-1.jpg",
         "https://prtimes.jp/i/25606/322/resize/d25606-322-266523-2.jpg",
         "https://prtimes.jp/i/25606/322/resize/d25606-322-618678-3.jpg",
     ]},

    {"type": "grid", "cols": 3, "rows": 2,
     "title": "CASE 4.\n닥터옐로우 (2024.09)",
     "body": (
         "\"수량 한정 완판 → 후속\"의 정석.\n"
         "\n"
         "■ 1차\n"
         "• 09.26 EX 旅先予約 전용\n"
         "• 1,000개 / 1인 1개 / 1,000엔\n"
         "• 6일 만에 완판\n"
         "\n"
         "■ 후속\n"
         "• 1,000개 긴급 추가 제작\n"
         "• 키홀더 키토트백 신규\n"
         "• 7~8개 매장 판매 확대\n"
         "\n"
         "→ 희소성 → 반응 → 확장\n"
         "   3단계 플레이북"
     ),
     "images": [
         "https://prcdn.freetls.fastly.net/release_image/25606/1368/25606-1368-c8f4b2dd395db829c7ae50031fabfd2a-3900x2600.jpg",
         "https://prcdn.freetls.fastly.net/release_image/25606/1368/25606-1368-cef04970f76a67211266c3cd425965d0-3877x2585.jpg",
         "https://prcdn.freetls.fastly.net/release_image/25606/1368/25606-1368-4d66f7ba2c4a015c2cd3e6f66478cb1d-3900x2600.jpg",
         "https://prcdn.freetls.fastly.net/release_image/25606/1368/25606-1368-ee12c69d73674507b39ed9cfb74ec938-3900x3900.jpg",
         "https://prcdn.freetls.fastly.net/release_image/25606/1368/25606-1368-72147ad93c254d23cf7766a8d15d2ab2-3900x3900.jpg",
         "https://prcdn.freetls.fastly.net/release_image/25606/1368/25606-1368-ff409e64dbdb6dc50618530206698349-2958x2155.jpg",
     ]},

    {"type": "grid", "cols": 2, "rows": 2,
     "title": "CASE 5.\n포켓몬 상시 라인",
     "body": (
         "\"見ぃつけたっ\" 시리즈\n= 상설 IP 포트폴리오.\n"
         "\n"
         "■ 라인업\n"
         "• 피카츄 도쿄바나나 (2021~)\n"
         "• 이브이 도쿄바나나\n"
         "• 포챠마 (3탄, 2024.10)\n"
         "  북국 버터밀크맛\n"
         "\n"
         "■ 운영\n"
         "• JR도쿄역 한정샵 시즌별 오픈\n"
         "• 타카라토미 스퀴즈 마스코트 등\n"
         "  크로스 굿즈화\n"
         "\n"
         "→ 단발 X, 시즌 1·2·3 시리즈 IP"
     ),
     "images": [
         "https://www.tokyobanana.jp/assets/img/banana_pokemon/top_products_pokemon.png",
         "https://www.tokyobanana.jp/assets/img/banana_pokemon/pikachu1.png",
         "https://www.tokyobanana.jp/assets/img/banana_pokemon/eevee_all_1.png",
         "https://www.tokyobanana.jp/assets/img/banana_pokemon/shop_photo.jpg",
     ]},

    {"type": "grid", "cols": 2, "rows": 2,
     "title": "CASE 6.\n디즈니 SWEETS COLLECTION",
     "body": (
         "JR도쿄역 전용 상설 콜라보 매장.\n"
         "\n"
         "■ 라인업\n"
         "• 푸우 / 銀座のハニーケーキ\n"
         "  (머그세트 별매)\n"
         "• 미키·미니 / 銀座のキャラメルケーキ\n"
         "\n"
         "■ 공통 패턴\n"
         "• 굿즈가 아닌 본품 디자인 변형\n"
         "• 전용 매장/샵인샵 = 브랜드 경험 집중\n"
         "• 시즌별 신제품으로 재방문 유도\n"
         "\n"
         "→ \"콜라보 매장 자체\"가 GWP의 무대"
     ),
     "images": [
         "https://prcdn.freetls.fastly.net/release_image/25606/1250/25606-1250-9d221f92f67bae52dc0924f8e3175b9c-1000x692.jpg",
         "https://prcdn.freetls.fastly.net/release_image/25606/1250/25606-1250-d1623c7f6168245d06a6b015558c3a61-1000x692.jpg",
         "https://prcdn.freetls.fastly.net/release_image/25606/1250/25606-1250-3aeb7db65c0f335c796821abe212006a-1000x692.jpg",
         "https://prcdn.freetls.fastly.net/release_image/25606/1250/25606-1250-49d534b48248d9692be90e5b49ce177a-1000x692.jpg",
     ]},

    {"type": "text",
     "title": "벤치마크 ① 기획 원칙",
     "body": (
         "■ 1. 자체 기념일을 제정하라\n"
         "• \"브랜드 생일\"(8/7)이 매년 GWP 재생산의 발판\n"
         "• 매번 새로 기획하지 않아도 되는 연중 고정 이벤트 확보\n"
         "\n"
         "■ 2. 제품과 물리적으로 맞는 GWP를 설계하라\n"
         "• 킨차쿠 = 도쿄바나나 1개 사이즈\n"
         "• 사용 맥락이 제품 경험을 연장\n"
         "• 뉴믹스 적용: 드립백 파우치 / 텀블러 슬리브 / 원두 보관통\n"
         "\n"
         "■ 3. 3중 한정(수량 × 기간 × 매장)을 겹쳐라\n"
         "• 7,000개 / 3일 / 2개 매장 식으로 조건이 겹칠수록 FOMO 강화"
     )},

    {"type": "text",
     "title": "벤치마크 ② 운영 원칙",
     "body": (
         "■ 4. 캐릭터 IP는 \"상시 + 주년\" 2트랙으로\n"
         "• 상시: 포켓몬·디즈니 → 매출 안정 라인\n"
         "• 주년: 모치치·유니클로 → 화제성 스파이크\n"
         "\n"
         "■ 5. 외부 리테일 트래픽을 빌려라\n"
         "• 유니클로 감사제 모델 — 자사 매장 밖 잠재 고객에 사은품으로 도달\n"
         "• 한국: 무신사 / 올리브영 / GS25 팝업, 면세점 입점 브랜드 크로스\n"
         "\n"
         "■ 6. 굿즈 자체를 상품으로 만들어라\n"
         "• 스티커·엽서 X → 키체인·에코백·머그 O\n"
         "• 굿즈가 별도 라인으로도 팔릴 퀄리티일 때 수집 행동 발생"
     )},

    {"type": "text",
     "title": "뉴믹스 적용 제언",
     "body": (
         "■ 단기 — 한남점 오픈 GWP\n"
         "• 3만원 이상 구매 시 한정 파우치\n"
         "• 1,000개 / 오픈 첫 3일 / 한남점 단독\n"
         "• 해시태그: #NewmixHannam #KoreanSouvenir\n"
         "\n"
         "■ 중기 — 연간 앵커 구축\n"
         "• 뉴믹스 브랜드 생일 제정 (예: 1호점 성수 오픈일)\n"
         "• 매년 해당일 GWP 고정 → 고객 기대감 형성\n"
         "\n"
         "■ 장기 — IP 파트너십\n"
         "• 상시 라인: 한국 문화 기호(자판기·한옥·포장마차) 자체 IP화\n"
         "• 주년 라인: 일본/대만 인지도 캐릭터 콜라보\n"
         "  (산리오 / 치이카와 / 딕쿠 — 외국인 관광객 적합)"
     )},

    {"type": "text",
     "title": "References",
     "body": (
         "■ 공식 자료\n"
         "• tokyobanana.jp (도쿄바나나 공식)\n"
         "• PR TIMES — 그레이프스톤 프레스릴리스\n"
         "  > 모치치 35주년 (25606-1925)\n"
         "  > 도쿄바나나의 날 (25606-1685)\n"
         "  > 유니클로 감사제 (25606-322)\n"
         "  > 닥터옐로우 (25606-1368)\n"
         "  > 디즈니 푸우 (25606-1250)\n"
         "\n"
         "■ 기사 / 미디어\n"
         "• Impress Watch / Fashion Press / entabe.jp / WTFwasabi\n"
         "• 공식 인스타 @tokyobanana_jp / X @tokyobanana1991\n"
         "\n"
         "조사일: 2026-04-13"
     )},
]


def main():
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    img_dir = tempfile.mkdtemp(prefix="tb_img_")
    print(f"img dir: {img_dir}")

    for i, sd in enumerate(SLIDES, 1):
        t = sd["type"]
        title_short = sd.get("title", "(title slide)").split("\n")[0][:30]
        print(f"  slide {i}/{len(SLIDES)} [{t}] {title_short}")
        if t == "title":
            build_title_slide(prs)
        elif t == "text":
            build_text_slide(prs, sd["title"], sd["body"])
        elif t == "grid":
            build_grid_slide(prs, sd["title"], sd["body"], sd["images"],
                             img_dir, sd["cols"], sd["rows"])

    out = os.path.join(tempfile.gettempdir(), "tokyobanana_gwp_v2.pptx")
    prs.save(out)
    print(f"PPTX: {out}")

    drive = get_service("drive")
    media = MediaFileUpload(
        out,
        mimetype="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        resumable=True,
    )
    try:
        f = drive.files().update(
            fileId=EXISTING_FILE_ID, media_body=media, fields="id,webViewLink"
        ).execute()
        print("덮어쓰기 완료")
    except Exception as e:
        print(f"update 실패 ({e}), create로 폴백")
        meta = {
            "name": "도쿄바나나 역대 GWP 벤치마크 | NEWMIX Brand Report",
            "mimeType": "application/vnd.google-apps.presentation",
        }
        f = drive.files().create(body=meta, media_body=media, fields="id,webViewLink").execute()
    print(f"URL: {f['webViewLink']}")
    os.remove(out)
    return f["webViewLink"]


if __name__ == "__main__":
    main()
