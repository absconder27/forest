#!/usr/bin/env python3
"""
인센티브 재설계안 v4 — Monthly Meeting 템플릿 (블랙 톤)

레이아웃:
- 상단 헤더: [Korean Dessert Coffee] [2026. 04. 14] [newmix] [Monthly Meeting]
- 좌: 큰 제목 + ●/○ 계층 불릿
- 우: 차트 or 이미지
- 배경 검정, 흰 글자, 악센트 없음
"""

import sys
import os
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from googleapiclient.http import MediaFileUpload
from gws_auth import get_service


# ── 폰트 ──
KOR_FONT_PATH = "/System/Library/Fonts/AppleSDGothicNeo.ttc"
if os.path.exists(KOR_FONT_PATH):
    fm.fontManager.addfont(KOR_FONT_PATH)
    plt.rcParams["font.family"] = "Apple SD Gothic Neo"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["text.color"] = "#FFFFFF"
plt.rcParams["axes.labelcolor"] = "#FFFFFF"
plt.rcParams["xtick.color"] = "#FFFFFF"
plt.rcParams["ytick.color"] = "#FFFFFF"
plt.rcParams["legend.labelcolor"] = "#FFFFFF"


# ── 색상 (블랙 배경 / 화이트 텍스트) ──
STORE_COLORS = {"성수": "#FFFFFF", "북촌": "#AAAAAA", "한남": "#666666"}
AXIS_GRAY = "#555555"
TEXT_BLACK = "#FFFFFF"  # 차트 텍스트 색 (실제로는 흰색)
MUTED_GRAY = "#888888"
BG_BLACK_HEX = "#000000"

BG_WHITE = RGBColor(0x00, 0x00, 0x00)  # 슬라이드 배경 (이름 유지, 의미는 검정)
TEXT_DARK = RGBColor(0xFF, 0xFF, 0xFF)  # 텍스트 (실제 흰색)
TEXT_MUTED = RGBColor(0x99, 0x99, 0x99)


# ── 데이터 ──
SALES_MAR = {"성수": 331.0, "북촌": 29.2, "한남": 0.0}
SALES_APR_EST = {"성수": 474.0, "북촌": 240.0, "한남": 125.0}
TARGET_APR = {"성수": 410.0, "북촌": 270.0, "한남": 150.0}

RATE_A = 0.017
POOLS_A = {s: SALES_APR_EST[s] * RATE_A for s in SALES_APR_EST}

def rate_by_ach(ach):
    if ach >= 1.00: return 0.019
    if ach >= 0.90: return 0.017
    if ach >= 0.80: return 0.015
    return 0.013

ACH_APR = {s: SALES_APR_EST[s] / TARGET_APR[s] for s in SALES_APR_EST}
RATES_B = {s: rate_by_ach(ACH_APR[s]) for s in SALES_APR_EST}
POOLS_B = {s: SALES_APR_EST[s] * RATES_B[s] for s in SALES_APR_EST}

SHARE = {"점장": 0.40, "책임(1인)": 0.225, "선임(1인)": 0.075}


# ── 차트 ──

def _save(fig, name):
    path = os.path.join(tempfile.gettempdir(), f"incv4_{name}.png")
    fig.patch.set_facecolor(BG_BLACK_HEX)
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor=BG_BLACK_HEX, transparent=False)
    plt.close(fig)
    return path


def _style_ax(ax):
    ax.set_facecolor(BG_BLACK_HEX)
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)
    for side in ["left", "bottom"]:
        ax.spines[side].set_color(AXIS_GRAY)
        ax.spines[side].set_linewidth(0.5)
    ax.tick_params(colors="#FFFFFF", labelsize=10)
    ax.xaxis.label.set_color("#FFFFFF")
    ax.yaxis.label.set_color("#FFFFFF")
    ax.grid(axis="y", color=AXIS_GRAY, alpha=0.3, linewidth=0.4)
    ax.set_axisbelow(True)


def chart_sales():
    stores = ["성수", "북촌", "한남"]
    mar = [SALES_MAR[s] for s in stores]
    apr = [SALES_APR_EST[s] for s in stores]
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    x = range(len(stores))
    w = 0.35
    ax.bar([i - w/2 for i in x], mar, w, label="3월 실적", color="#555555")
    ax.bar([i + w/2 for i in x], apr, w, label="4월 추정", color="#FFFFFF")
    for i, v in enumerate(mar):
        lbl = f"{v:.0f}" if v > 0 else "미오픈"
        ax.text(i - w/2, v + 8 if v > 0 else 8, lbl, ha="center", fontsize=9, color=MUTED_GRAY)
    for i, v in enumerate(apr):
        ax.text(i + w/2, v + 8, f"{v:.0f}", ha="center", fontsize=9, color=TEXT_BLACK, weight="bold")
    ax.set_xticks(list(x))
    ax.set_xticklabels(stores, fontsize=11)
    ax.set_ylabel("매출 (백만원)", fontsize=10)
    ax.set_ylim(0, max(apr) * 1.2)
    ax.legend(loc="upper right", frameon=False, fontsize=9)
    _style_ax(ax)
    return _save(fig, "sales")


def chart_pools():
    stores = ["성수", "북촌", "한남"]
    pa = [POOLS_A[s] for s in stores]
    pb = [POOLS_B[s] for s in stores]
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    x = range(len(stores))
    w = 0.35
    ax.bar([i - w/2 for i in x], pa, w, label="A (고정 1.7%)", color="#666666")
    ax.bar([i + w/2 for i in x], pb, w, label="B (연동)", color="#FFFFFF")
    for i, v in enumerate(pa):
        ax.text(i - w/2, v + 0.1, f"{v:.2f}", ha="center", fontsize=9, color=MUTED_GRAY)
    for i, v in enumerate(pb):
        ax.text(i + w/2, v + 0.1, f"{v:.2f}", ha="center", fontsize=9, color=TEXT_BLACK, weight="bold")
    ax.set_xticks(list(x))
    ax.set_xticklabels(stores, fontsize=11)
    ax.set_ylabel("매장 풀 (백만원)", fontsize=10)
    ax.set_ylim(0, max(pa + pb) * 1.25)
    ax.legend(loc="upper right", frameon=False, fontsize=9)
    _style_ax(ax)
    return _save(fig, "pools")


def chart_rate():
    fig, ax = plt.subplots(figsize=(6.5, 4.0))
    xs = [60, 80, 80, 90, 90, 100, 100, 130]
    ys = [1.3, 1.3, 1.5, 1.5, 1.7, 1.7, 1.9, 1.9]
    ax.plot(xs, ys, color="#FFFFFF", linewidth=2)
    for x, y, lbl in [(70, 1.3, "1.3%"), (85, 1.5, "1.5%"), (95, 1.7, "1.7%"), (115, 1.9, "1.9%")]:
        ax.text(x, y + 0.05, lbl, ha="center", fontsize=10, weight="bold", color=TEXT_BLACK)
    for s in ["성수", "북촌", "한남"]:
        ap = ACH_APR[s] * 100
        r = RATES_B[s] * 100
        ax.scatter([ap], [r], s=80, color="#FFFFFF", zorder=5)
        ax.annotate(f"{s} {ap:.0f}%", xy=(ap, r), xytext=(ap, r - 0.12),
                    ha="center", fontsize=9, color=TEXT_BLACK)
    ax.set_xlim(60, 130)
    ax.set_ylim(1.1, 2.05)
    ax.set_xlabel("달성률 (%)", fontsize=10)
    ax.set_ylabel("요율 (%)", fontsize=10)
    _style_ax(ax)
    return _save(fig, "rate")


def chart_per_person(scenario):
    stores = ["성수", "북촌", "한남"]
    roles = ["점장", "책임(1인)", "선임(1인)"]
    pools = POOLS_A if scenario == "A" else POOLS_B
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    x = range(len(roles))
    w = 0.25
    tones = ["#FFFFFF", "#999999", "#555555"]
    for i, s in enumerate(stores):
        vals = [pools[s] * SHARE[r] * 1000 for r in roles]
        offset = (i - 1) * w
        bars = ax.bar([xi + offset for xi in x], vals, w, label=s, color=tones[i])
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width()/2, b.get_height() + 40,
                    f"{v:,.0f}", ha="center", fontsize=8, color=TEXT_BLACK)
    ax.set_xticks(list(x))
    ax.set_xticklabels(roles, fontsize=11)
    ax.set_ylabel("월 수령액 (천원)", fontsize=10)
    max_v = max(pools[s] * SHARE["점장"] * 1000 for s in stores)
    ax.set_ylim(0, max_v * 1.25)
    ax.legend(loc="upper right", frameon=False, fontsize=9)
    _style_ax(ax)
    return _save(fig, f"pp_{scenario}")


# ── 슬라이드 빌더 ──

def _txt(slide, text, left, top, width, height, size, bold=False, color=TEXT_DARK,
         align=PP_ALIGN.LEFT, line_spacing=1.3):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = line
        p.font.size = Pt(size)
        p.font.bold = bold
        p.font.color.rgb = color
        p.alignment = align
        p.line_spacing = line_spacing
    return tb


def set_white_bg(slide):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = BG_WHITE


def add_header(slide, date_str="2026. 04. 14"):
    """상단 4칸 헤더: Korean Dessert Coffee | 날짜 | newmix | Monthly Meeting"""
    y = 0.3
    h = 0.3
    sz = 10
    _txt(slide, "Korean Dessert Coffee", 0.5, y, 3.0, h, sz, color=TEXT_DARK)
    _txt(slide, date_str, 3.7, y, 2.0, h, sz, color=TEXT_DARK)
    _txt(slide, "newmix", 8.3, y, 2.0, h, sz, color=TEXT_DARK)
    _txt(slide, "Monthly Meeting", 11.2, y, 2.0, h, sz, color=TEXT_DARK)


def add_bullets(slide, items, left=0.8, top=2.2, width=7.5, size=16):
    """
    items: [(level, text), ...] level 0 = ●, level 1 = ○
    """
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(5.0))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, (lvl, text) in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        if lvl == 0:
            p.text = f"●  {text}"
            p.font.size = Pt(size)
            p.font.bold = True
        else:
            p.text = f"        ○  {text}"
            p.font.size = Pt(size - 2)
            p.font.bold = False
        p.font.color.rgb = TEXT_DARK
        p.line_spacing = 1.5
        p.space_after = Pt(4)


def add_big_title(slide, title, left=0.8, top=1.1, width=11.0, size=36):
    _txt(slide, title, left, top, width, 0.9, size, bold=True, color=TEXT_DARK)


# ── 슬라이드 ──

def slide_cover(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_white_bg(s)
    add_header(s)
    _txt(s, "매장별 매출 기반", 0.8, 2.8, 11.0, 0.9, 40, bold=True)
    _txt(s, "인센티브 재설계 (안)", 0.8, 3.7, 11.0, 0.9, 40, bold=True)
    _txt(s, "브랜드 디렉터 김규림", 0.8, 5.2, 11.0, 0.4, 14, color=TEXT_MUTED)


def slide_background(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_white_bg(s)
    add_header(s)
    add_big_title(s, "배경과 문제의식")
    items = [
        (0, "현재 구조"),
        (1, "전사 매출 풀(1.5~1.9%)을 직급별 배분"),
        (1, "점장 40% / 책임 22.5%×2 / 선임 7.5%×2"),
        (1, "Cap: 월급여 100% 초과 불가"),
        (0, "문제"),
        (1, "매장 간 매출 격차가 개인 성과에 반영 안됨"),
        (1, "고성과 매장 팀 동기부여 약화"),
        (1, "저성과 매장도 전사 풀 혜택 → 책임 분산"),
        (0, "방향"),
        (1, "매장별로 자기가 만든 매출을 자기가 가져가는 구조"),
    ]
    add_bullets(s, items, left=0.8, top=2.0, width=7.2, size=15)
    s.shapes.add_picture(charts["sales"], Inches(8.2), Inches(2.3), width=Inches(4.7))


def slide_principles(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_white_bg(s)
    add_header(s)
    add_big_title(s, "재설계 원칙")
    items = [
        (0, "매장별 분리 풀"),
        (1, "매장 매출 × 요율 = 매장 인센티브 풀"),
        (0, "직급별 배분은 기존 유지"),
        (1, "점장 40% / 책임 각 22.5% / 선임 각 7.5%"),
        (1, "각 매장: 점장 1 + 책임 2 + 선임 2 = 5명"),
        (0, "Cap 매장 단위로 적용"),
        (1, "고성과 매장 점장 cap 도달 가능성 선제 검토"),
        (0, "매출 인센티브 외 정성 포상제는 별도 트랙"),
        (1, "이번 안은 매출 인센티브 재설계만 다룸"),
    ]
    add_bullets(s, items, left=0.8, top=2.0, width=11.0, size=16)


def slide_scenario_a(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_white_bg(s)
    add_header(s)
    add_big_title(s, "시나리오 A — 고정 요율 1.7%")
    items = [
        (0, "계산식"),
        (1, "매장 매출 × 1.7% = 매장 풀"),
        (0, "4월 월말추정 기준"),
        (1, "성수 474 → 풀 8,058천원"),
        (1, "북촌 240 → 풀 4,080천원"),
        (1, "한남 125 → 풀 2,125천원"),
        (0, "특징"),
        (1, "단순하고 예측 가능"),
        (1, "목표 달성 여부는 미반영"),
    ]
    add_bullets(s, items, left=0.8, top=2.0, width=7.0, size=15)
    s.shapes.add_picture(charts["pp_A"], Inches(8.0), Inches(2.2), width=Inches(5.0))


def slide_scenario_b(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_white_bg(s)
    add_header(s)
    add_big_title(s, "시나리오 B — 달성률 연동 요율")
    items = [
        (0, "구간 요율"),
        (1, "100%↑ → 1.9% / 90~99% → 1.7%"),
        (1, "80~89% → 1.5% / 80%↓ → 1.3%"),
        (0, "4월 적용"),
        (1, "성수 116% → 1.9% → 풀 9,006천원"),
        (1, "북촌 89% → 1.5% → 풀 3,600천원"),
        (1, "한남 83% → 1.5% → 풀 1,875천원"),
        (0, "특징"),
        (1, "목표 인센티브 강화, 성과 차등 뚜렷"),
        (1, "목표 설정의 공정성이 핵심 변수"),
    ]
    add_bullets(s, items, left=0.8, top=2.0, width=6.8, size=14)
    s.shapes.add_picture(charts["rate"], Inches(7.8), Inches(2.0), width=Inches(5.2))
    s.shapes.add_picture(charts["pp_B"], Inches(7.8), Inches(4.6), width=Inches(5.2))


def slide_compare(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_white_bg(s)
    add_header(s)
    add_big_title(s, "시나리오 비교")
    items = [
        (0, "A안 — 고정 요율"),
        (1, "단순·예측가능, 단 목표 달성 무관"),
        (0, "B안 — 연동 요율"),
        (1, "목표 인센티브 강화, 성과 차등 뚜렷"),
        (1, "목표 공정성이 변수"),
        (0, "총 재원 (4월 추정)"),
        (1, "A안 14.26백만 / B안 14.48백만"),
        (1, "재원 유사, 배분 로직에서 차이"),
    ]
    add_bullets(s, items, left=0.8, top=2.0, width=6.8, size=15)
    s.shapes.add_picture(charts["pools"], Inches(7.8), Inches(2.2), width=Inches(5.2))


def slide_discuss(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_white_bg(s)
    add_header(s)
    add_big_title(s, "남은 논의 포인트")
    items = [
        (0, "요율 구조 선택"),
        (1, "A안(고정) vs B안(연동)"),
        (0, "한남점 오픈 초기 보정"),
        (1, "오픈 1~3개월: 달성률 +15%p 완충?"),
        (1, "또는 초기 최소 풀 보장?"),
        (0, "Cap(월급 100%) 매장별 적용 유지 여부"),
        (1, "성수 고성과 시 점장 cap 도달 가능성"),
        (0, "매출 데이터 신뢰성 확보"),
        (1, "북촌 3월 수치(29.2백만) 검증 필요"),
        (0, "시행 시점"),
        (1, "2026년 5월 or 6월?"),
    ]
    add_bullets(s, items, left=0.8, top=2.0, width=11.0, size=15)


def slide_recommend(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_white_bg(s)
    add_header(s)
    add_big_title(s, "권장안 — 규림 제안")
    items = [
        (0, "추천: B안(달성률 연동) + 한남 초기 보정"),
        (1, "매출 크기만이 아니라 목표 달성을 보상"),
        (1, "뉴믹스 철학(스스로 판단·성장)과 부합"),
        (0, "초기 리스크"),
        (1, "한남 낮은 달성률 → 동기 저하 우려"),
        (1, "→ 오픈 후 90일간 달성률 +15%p 가산 or 최소 풀 1.5백만 보장"),
        (1, "북촌 매출 데이터 정합성 검증 필요 (시행 전 1주)"),
        (1, "점장 cap 잉여분 처리 방식 사전 합의"),
        (0, "다음 단계"),
        (1, "데이터 검증 → 대표 미팅에서 A/B 결정"),
        (1, "2026년 5월 매출분부터 시범 적용"),
    ]
    add_bullets(s, items, left=0.8, top=2.0, width=11.0, size=14)


def slide_end(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_white_bg(s)
    add_header(s)
    _txt(s, "논의 부탁드립니다.", 0.8, 3.0, 11.0, 1.0, 36, bold=True)
    _txt(s, "2026.04.14  ·  김규림", 0.8, 4.2, 11.0, 0.4, 13, color=TEXT_MUTED)


def create() -> str:
    print("차트 생성...")
    charts = {
        "sales": chart_sales(),
        "pools": chart_pools(),
        "rate": chart_rate(),
        "pp_A": chart_per_person("A"),
        "pp_B": chart_per_person("B"),
    }

    print("슬라이드 빌드...")
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    slide_cover(prs, charts)
    slide_background(prs, charts)
    slide_principles(prs, charts)
    slide_scenario_a(prs, charts)
    slide_scenario_b(prs, charts)
    slide_compare(prs, charts)
    slide_discuss(prs, charts)
    slide_recommend(prs, charts)
    slide_end(prs, charts)

    tmp = os.path.join(tempfile.gettempdir(), "newmix_incentive_v4.pptx")
    prs.save(tmp)

    print("Drive 업로드...")
    drive = get_service("drive")
    file = drive.files().create(
        body={
            "name": "[초안v4] 매장별 매출 기반 인센티브 재설계안 — 2026.04",
            "mimeType": "application/vnd.google-apps.presentation",
        },
        media_body=MediaFileUpload(
            tmp,
            mimetype="application/vnd.openxmlformats-officedocument.presentationml.presentation",
            resumable=True,
        ),
        fields="id, webViewLink",
    ).execute()

    url = file.get("webViewLink")
    print(f"\n완료: {url}")

    os.remove(tmp)
    for p in charts.values():
        try: os.remove(p)
        except: pass

    return url


if __name__ == "__main__":
    print(create())
