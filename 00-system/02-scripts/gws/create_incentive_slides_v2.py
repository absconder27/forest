#!/usr/bin/env python3
"""
매장별 매출 기반 인센티브 재설계안 — v2 (차트 포함, 흰 배경 템플릿)

- 템플릿 디자인 참고: 16ijpWajc9vUOE6BhL0-25x9eU9HvfLh9mIkShE3Y9ow
  (16:9 / 흰 배경 / 검은 텍스트 / 한국어 산세리프 / 미니멀)
- 차트: matplotlib로 PNG 생성 후 슬라이드 임베드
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


# ── 폰트 설정 (macOS 기본 한국어 산세리프) ──
KOR_FONT_PATH = "/System/Library/Fonts/AppleSDGothicNeo.ttc"
if os.path.exists(KOR_FONT_PATH):
    fm.fontManager.addfont(KOR_FONT_PATH)
    plt.rcParams["font.family"] = "Apple SD Gothic Neo"
plt.rcParams["axes.unicode_minus"] = False


# ── 색상 팔레트 ──
STORE_COLORS = {
    "성수": "#2E5BFF",
    "북촌": "#00B4A8",
    "한남": "#FFA726",
}
AXIS_GRAY = "#BBBBBB"
TEXT_BLACK = "#000000"
MUTED_GRAY = "#666666"

# PPT 색상
BG_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
TEXT_DARK = RGBColor(0x11, 0x11, 0x11)
TEXT_MUTED = RGBColor(0x55, 0x55, 0x55)
ACCENT_BLUE = RGBColor(0x2E, 0x5B, 0xFF)


# ── 데이터 (3월 실적 + 4월 MTD 기반) ──
SALES_MAR = {"성수": 331.0, "북촌": 29.2, "한남": 0.0}  # 북촌 검증 필요, 한남 미오픈
SALES_APR_MTD = {"성수": 229.4, "북촌": 116.4, "한남": 45.7}
SALES_APR_EST = {"성수": 474.0, "북촌": 240.0, "한남": 125.0}  # 월말 선형추정
TARGET_APR = {"성수": 410.0, "북촌": 270.0, "한남": 150.0}

# 시나리오 A: 고정 1.7%
RATE_A = 0.017
POOLS_A = {s: SALES_APR_EST[s] * RATE_A for s in SALES_APR_EST}

# 시나리오 B: 달성률 연동
def rate_by_ach(ach: float) -> float:
    if ach >= 1.00:
        return 0.019
    if ach >= 0.90:
        return 0.017
    if ach >= 0.80:
        return 0.015
    return 0.013

ACH_APR = {s: SALES_APR_EST[s] / TARGET_APR[s] for s in SALES_APR_EST}
RATES_B = {s: rate_by_ach(ACH_APR[s]) for s in SALES_APR_EST}
POOLS_B = {s: SALES_APR_EST[s] * RATES_B[s] for s in SALES_APR_EST}

# 배분: 점장 40 / 책임 각 22.5 / 선임 각 7.5
SHARE = {"점장": 0.40, "책임(1인)": 0.225, "선임(1인)": 0.075}


# ── 차트 생성 함수 ──

def _save_chart(fig, name: str) -> str:
    path = os.path.join(tempfile.gettempdir(), f"incv2_{name}.png")
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor="white", transparent=False)
    plt.close(fig)
    return path


def _style_ax(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(AXIS_GRAY)
    ax.spines["bottom"].set_color(AXIS_GRAY)
    ax.tick_params(colors=TEXT_BLACK, labelsize=11)
    ax.yaxis.label.set_color(TEXT_BLACK)
    ax.xaxis.label.set_color(TEXT_BLACK)
    ax.grid(axis="y", color=AXIS_GRAY, alpha=0.3, linewidth=0.5)
    ax.set_axisbelow(True)


def chart_c1_sales() -> str:
    """매장별 3월 실적 + 4월 월말추정 비교"""
    stores = ["성수", "북촌", "한남"]
    mar = [SALES_MAR[s] for s in stores]
    apr = [SALES_APR_EST[s] for s in stores]

    fig, ax = plt.subplots(figsize=(9, 4.5))
    x = range(len(stores))
    w = 0.35
    b1 = ax.bar([i - w / 2 for i in x], mar, w, label="3월 실적", color="#B0BEC5")
    b2 = ax.bar([i + w / 2 for i in x], apr, w, label="4월 월말추정",
                color=[STORE_COLORS[s] for s in stores])

    for b, v in zip(b1, mar):
        label = f"{v:.0f}" if v > 0 else "미오픈"
        if s_name := (stores[b1.index(b)] if hasattr(b1, "index") else None):
            pass
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 8, label,
                ha="center", fontsize=10, color=MUTED_GRAY)
    for b, v in zip(b2, apr):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 8, f"{v:.0f}",
                ha="center", fontsize=10, color=TEXT_BLACK, weight="bold")

    ax.set_xticks(list(x))
    ax.set_xticklabels(stores, fontsize=12)
    ax.set_ylabel("매출 (백만원)", fontsize=11)
    ax.set_ylim(0, max(apr) * 1.2)
    ax.legend(loc="upper right", frameon=False, fontsize=10)
    _style_ax(ax)
    ax.set_title("매장별 매출 비교", fontsize=14, color=TEXT_BLACK,
                 loc="left", pad=15, weight="bold")
    return _save_chart(fig, "c1_sales")


def chart_c2_pools() -> str:
    """시나리오 A vs B 매장별 풀 크기 비교 (4월 추정)"""
    stores = ["성수", "북촌", "한남"]
    pool_a = [POOLS_A[s] for s in stores]
    pool_b = [POOLS_B[s] for s in stores]

    fig, ax = plt.subplots(figsize=(9, 4.5))
    x = range(len(stores))
    w = 0.35
    b1 = ax.bar([i - w / 2 for i in x], pool_a, w, label="A안 (고정 1.7%)",
                color="#90A4AE")
    b2 = ax.bar([i + w / 2 for i in x], pool_b, w, label="B안 (달성률 연동)",
                color=[STORE_COLORS[s] for s in stores])

    for bs, vals in [(b1, pool_a), (b2, pool_b)]:
        for b, v in zip(bs, vals):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.1,
                    f"{v:.2f}", ha="center", fontsize=10, color=TEXT_BLACK)

    ax.set_xticks(list(x))
    ax.set_xticklabels(stores, fontsize=12)
    ax.set_ylabel("매장 풀 (백만원)", fontsize=11)
    ax.set_ylim(0, max(pool_b + pool_a) * 1.25)
    ax.legend(loc="upper right", frameon=False, fontsize=10)
    _style_ax(ax)
    ax.set_title("시나리오 A vs B — 매장별 인센티브 풀 (4월 추정)", fontsize=14,
                 color=TEXT_BLACK, loc="left", pad=15, weight="bold")
    return _save_chart(fig, "c2_pools")


def chart_c3_rate_curve() -> str:
    """달성률 × 요율 계단 함수"""
    fig, ax = plt.subplots(figsize=(9, 4.0))
    # 계단: 0-80: 1.3, 80-90: 1.5, 90-100: 1.7, 100+: 1.9
    xs = [60, 80, 80, 90, 90, 100, 100, 130]
    ys = [1.3, 1.3, 1.5, 1.5, 1.7, 1.7, 1.9, 1.9]
    ax.plot(xs, ys, color=ACCENT_BLUE.__str__() if False else "#2E5BFF",
            linewidth=2.5)

    # 구간 레이블
    segments = [(70, 1.3, "1.3%"), (85, 1.5, "1.5%"), (95, 1.7, "1.7%"), (115, 1.9, "1.9%")]
    for x, y, lbl in segments:
        ax.text(x, y + 0.05, lbl, ha="center", fontsize=11, weight="bold",
                color=TEXT_BLACK)

    # 매장별 현재 위치 표시
    for s in ["성수", "북촌", "한남"]:
        ach_pct = ACH_APR[s] * 100
        r = RATES_B[s] * 100
        ax.scatter([ach_pct], [r], s=120, color=STORE_COLORS[s], zorder=5,
                   edgecolors="white", linewidths=2)
        ax.annotate(f"{s} {ach_pct:.0f}%",
                    xy=(ach_pct, r), xytext=(ach_pct, r - 0.15),
                    ha="center", fontsize=10, color=STORE_COLORS[s], weight="bold")

    ax.set_xlim(60, 130)
    ax.set_ylim(1.1, 2.05)
    ax.set_xlabel("목표 달성률 (%)", fontsize=11)
    ax.set_ylabel("적용 요율 (%)", fontsize=11)
    _style_ax(ax)
    ax.set_title("시나리오 B — 달성률 연동 요율", fontsize=14,
                 color=TEXT_BLACK, loc="left", pad=15, weight="bold")
    return _save_chart(fig, "c3_rate")


def chart_c4_per_person(scenario: str) -> str:
    """매장×직급 개인 월 수령액"""
    stores = ["성수", "북촌", "한남"]
    roles = ["점장", "책임(1인)", "선임(1인)"]
    pools = POOLS_A if scenario == "A" else POOLS_B

    fig, ax = plt.subplots(figsize=(9, 4.5))
    x = range(len(roles))
    w = 0.25

    for i, s in enumerate(stores):
        vals = [pools[s] * SHARE[r] * 1000 for r in roles]  # 천원
        offset = (i - 1) * w
        bars = ax.bar([xi + offset for xi in x], vals, w, label=s,
                      color=STORE_COLORS[s])
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 40,
                    f"{v:,.0f}", ha="center", fontsize=9, color=TEXT_BLACK)

    ax.set_xticks(list(x))
    ax.set_xticklabels(roles, fontsize=12)
    ax.set_ylabel("월 수령액 (천원)", fontsize=11)
    max_val = max(pools[s] * SHARE["점장"] * 1000 for s in stores)
    ax.set_ylim(0, max_val * 1.25)
    ax.legend(loc="upper right", frameon=False, fontsize=10, title="매장")
    _style_ax(ax)
    title = f"시나리오 {scenario} — 직급별 월 수령액 (4월 추정)"
    ax.set_title(title, fontsize=14, color=TEXT_BLACK, loc="left", pad=15, weight="bold")
    return _save_chart(fig, f"c4_{scenario}")


# ── 슬라이드 빌더 ──

def set_white_bg(slide):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = BG_WHITE


def add_title_bar(slide, text: str):
    """슬라이드 상단 제목 바"""
    tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.35), Inches(12.0), Inches(0.7))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = TEXT_DARK
    p.alignment = PP_ALIGN.LEFT
    # 얇은 악센트 라인
    line = slide.shapes.add_shape(1, Inches(0.6), Inches(1.1), Inches(0.8), Emu(18000))
    line.fill.solid()
    line.fill.fore_color.rgb = ACCENT_BLUE
    line.line.fill.background()


def add_footer(slide, text: str = "NEWMIX · 2026.04 · 김규림"):
    tb = slide.shapes.add_textbox(Inches(0.6), Inches(6.85), Inches(12.0), Inches(0.3))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(9)
    p.font.color.rgb = TEXT_MUTED
    p.alignment = PP_ALIGN.LEFT


def add_body_text(slide, text: str, left=0.6, top=1.4, width=12.0, height=5.3,
                  size=14, line_spacing=1.35):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = line
        p.font.size = Pt(size)
        p.font.color.rgb = TEXT_DARK
        p.line_spacing = line_spacing
        if line.startswith("■"):
            p.font.bold = True
            p.font.color.rgb = ACCENT_BLUE
        elif line.startswith("→"):
            p.font.bold = True
            p.font.color.rgb = TEXT_DARK


def add_image(slide, path: str, left: float, top: float, width: float = None):
    if width:
        slide.shapes.add_picture(path, Inches(left), Inches(top), width=Inches(width))
    else:
        slide.shapes.add_picture(path, Inches(left), Inches(top))


# ── 슬라이드 구성 ──

def build_slide_cover(prs, charts):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_white_bg(slide)

    # 상단 얇은 라인
    line = slide.shapes.add_shape(1, Inches(0.6), Inches(0.6), Inches(1.5), Emu(36000))
    line.fill.solid()
    line.fill.fore_color.rgb = ACCENT_BLUE
    line.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.6), Inches(2.6), Inches(12.0), Inches(2.0))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "매장별 매출 기반"
    p.font.size = Pt(40)
    p.font.bold = True
    p.font.color.rgb = TEXT_DARK
    p2 = tf.add_paragraph()
    p2.text = "인센티브 재설계(안)"
    p2.font.size = Pt(40)
    p2.font.bold = True
    p2.font.color.rgb = TEXT_DARK

    sub = slide.shapes.add_textbox(Inches(0.6), Inches(5.3), Inches(12.0), Inches(0.8))
    ptf = sub.text_frame
    pp = ptf.paragraphs[0]
    pp.text = "NEWMIX COFFEE · 2026년 4월 · 브랜드 디렉터 김규림"
    pp.font.size = Pt(14)
    pp.font.color.rgb = TEXT_MUTED


def build_slide_bg(prs, charts):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_white_bg(slide)
    add_title_bar(slide, "배경과 문제의식")

    left_text = (
        "■ 현재 구조\n"
        "전사 매출 풀(1.5~1.9%)을 직급별로 배분\n"
        "점장 40% / 책임 22.5%×2 / 선임 7.5%×2\n"
        "Cap: 월급여 100% 초과 불가\n\n"
        "■ 문제\n"
        "매장 간 매출 격차가 개인 성과에 반영 안됨\n"
        "고성과 매장 팀의 동기부여 약화\n"
        "저성과 매장도 전사 풀 혜택 → 책임 분산\n\n"
        "→ 매장별로 자기가 만든 매출을\n   자기가 가져가는 구조로 재설계"
    )
    add_body_text(slide, left_text, left=0.6, top=1.5, width=5.5, height=5.2, size=13)
    add_image(slide, charts["c1"], left=6.4, top=1.5, width=6.6)
    add_footer(slide)


def build_slide_principles(prs, charts):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_white_bg(slide)
    add_title_bar(slide, "재설계 원칙")

    body = (
        "■ 1. 매장별 분리 풀\n"
        "매장 매출 × 요율 = 매장 인센티브 풀\n\n"
        "■ 2. 직급별 배분은 기존 유지\n"
        "점장 40% / 책임 각 22.5% / 선임 각 7.5%\n"
        "각 매장: 점장1 + 책임2 + 선임2 = 5명\n\n"
        "■ 3. Cap(월급 100%) 매장 단위로 적용\n"
        "고성과 매장에서 점장 cap 도달 가능성 선제 검토\n\n"
        "■ 4. 매출 인센티브는 기존 트랙 유지\n"
        "정성 포상제는 별도 트랙으로 병행 설계"
    )
    add_body_text(slide, body, size=15, line_spacing=1.4)
    add_footer(slide)


def build_slide_scenario_a(prs, charts):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_white_bg(slide)
    add_title_bar(slide, "시나리오 A — 고정 요율 1.7%")

    body = (
        "■ 계산식\n"
        "매장 매출 × 1.7% = 매장 풀\n\n"
        "■ 4월 월말추정 기준\n"
        "성수: 474백만 → 풀 8,058천원\n"
        "북촌: 240백만 → 풀 4,080천원\n"
        "한남: 125백만 → 풀 2,125천원\n\n"
        "■ 특징\n"
        "단순·예측가능\n"
        "목표 달성 여부는 미반영"
    )
    add_body_text(slide, body, left=0.6, top=1.5, width=5.2, height=5.2, size=13)
    add_image(slide, charts["c4_A"], left=5.9, top=1.5, width=7.1)
    add_footer(slide)


def build_slide_scenario_b(prs, charts):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_white_bg(slide)
    add_title_bar(slide, "시나리오 B — 달성률 연동 요율")

    # 상단 좌: 요율 곡선 / 상단 우: 텍스트 / 하단: 수령액 차트
    add_image(slide, charts["c3"], left=0.6, top=1.4, width=7.5)

    body = (
        "■ 4월 적용\n"
        "성수 116% → 1.9%\n"
        "북촌 89% → 1.5%\n"
        "한남 83% → 1.5%\n\n"
        "■ 풀 규모\n"
        "성수 9,006천\n"
        "북촌 3,600천\n"
        "한남 1,875천"
    )
    add_body_text(slide, body, left=8.4, top=1.5, width=4.6, height=3.0, size=12)
    add_image(slide, charts["c4_B"], left=0.6, top=4.5, width=12.0)
    add_footer(slide)


def build_slide_compare(prs, charts):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_white_bg(slide)
    add_title_bar(slide, "시나리오 비교")

    add_image(slide, charts["c2"], left=0.6, top=1.4, width=8.0)

    body = (
        "■ A안 — 고정 요율\n"
        "단순·예측가능\n"
        "목표 달성 무관\n\n"
        "■ B안 — 연동 요율\n"
        "목표 인센티브 강화\n"
        "성과 차등 뚜렷\n"
        "목표 공정성이 변수\n\n"
        "■ 총 재원(4월)\n"
        "A안 14.26백만\n"
        "B안 14.48백만\n\n"
        "→ 재원 유사, 배분 로직 차이"
    )
    add_body_text(slide, body, left=8.8, top=1.5, width=4.2, height=5.2, size=11)
    add_footer(slide)


def build_slide_discuss(prs, charts):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_white_bg(slide)
    add_title_bar(slide, "남은 논의 포인트")

    body = (
        "■ 1. 요율 구조 선택\n"
        "A안(고정) vs B안(연동)\n\n"
        "■ 2. 한남점 오픈 초기 보정\n"
        "오픈 1~3개월: 달성률 ±15%p 완충?\n"
        "또는 초기 최소 풀 보장?\n\n"
        "■ 3. Cap(월급 100%) 매장별 적용 유지 여부\n"
        "성수점 고성과 시 점장 cap 도달 가능성\n\n"
        "■ 4. 매출 데이터 신뢰성 확보\n"
        "북촌 3월 수치(29.2백만) 검증 필요\n"
        "오프라인 탭 vs 메인 탭 정합성\n\n"
        "■ 5. 시행 시점\n"
        "2026년 5월 or 6월?"
    )
    add_body_text(slide, body, size=13, line_spacing=1.35)
    add_footer(slide)


def build_slide_recommend(prs, charts):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_white_bg(slide)
    add_title_bar(slide, "권장안 — 규림 제안")

    body = (
        "■ 추천: 시나리오 B(달성률 연동) + 한남점 초기 보정\n\n"
        "이유\n"
        "매출 크기만이 아니라 '목표 달성'을 보상\n"
        "성수점 고성과를 보상하면서, 북촌/한남에도 개선 동기 부여\n"
        "뉴믹스 철학(스스로 판단·성장)과 부합\n\n"
        "■ 초기 리스크\n"
        "한남 오픈 직후 낮은 달성률 → 동기 저하 우려\n"
        "→ 오픈 후 90일간 달성률 +15%p 가산 or 최소 풀 1.5백만 보장\n\n"
        "북촌 매출 데이터 정합성 → 시행 전 1주일 검증 완료 필요\n\n"
        "점장 cap 도달 시 잉여분 처리 방식 사전 합의\n"
        "(책임/선임 추가 배분? 다음달 이월? 소각?)\n\n"
        "■ 다음 단계\n"
        "1) 데이터 검증 (이번 주)\n"
        "2) 대표님 미팅에서 A/B 결정 + 보정안 합의\n"
        "3) 2026년 5월 매출분부터 시범 적용"
    )
    add_body_text(slide, body, size=12, line_spacing=1.3)
    add_footer(slide)


def build_slide_end(prs, charts):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_white_bg(slide)

    line = slide.shapes.add_shape(1, Inches(0.6), Inches(0.6), Inches(1.5), Emu(36000))
    line.fill.solid()
    line.fill.fore_color.rgb = ACCENT_BLUE
    line.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.6), Inches(3.0), Inches(12.0), Inches(1.2))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    p.text = "논의 부탁드립니다."
    p.font.size = Pt(36)
    p.font.bold = True
    p.font.color.rgb = TEXT_DARK

    sub = slide.shapes.add_textbox(Inches(0.6), Inches(4.2), Inches(12.0), Inches(0.8))
    pp = sub.text_frame.paragraphs[0]
    pp.text = "NEWMIX · 2026.04.14 · 김규림"
    pp.font.size = Pt(13)
    pp.font.color.rgb = TEXT_MUTED


def create_presentation() -> str:
    print("차트 생성 중...")
    charts = {
        "c1": chart_c1_sales(),
        "c2": chart_c2_pools(),
        "c3": chart_c3_rate_curve(),
        "c4_A": chart_c4_per_person("A"),
        "c4_B": chart_c4_per_person("B"),
    }
    for k, v in charts.items():
        print(f"  - {k}: {v}")

    print("\n슬라이드 빌드 중...")
    prs = Presentation()
    prs.slide_width = Inches(13.333)   # 16:9
    prs.slide_height = Inches(7.5)

    build_slide_cover(prs, charts)
    build_slide_bg(prs, charts)
    build_slide_principles(prs, charts)
    build_slide_scenario_a(prs, charts)
    build_slide_scenario_b(prs, charts)
    build_slide_compare(prs, charts)
    build_slide_discuss(prs, charts)
    build_slide_recommend(prs, charts)
    build_slide_end(prs, charts)

    tmp_path = os.path.join(tempfile.gettempdir(), "newmix_incentive_v2.pptx")
    prs.save(tmp_path)
    print(f"PPTX 저장: {tmp_path}")

    print("\nDrive 업로드 중...")
    drive = get_service("drive")
    file_metadata = {
        "name": "[초안v2] 매장별 매출 기반 인센티브 재설계안 — 2026.04",
        "mimeType": "application/vnd.google-apps.presentation",
    }
    media = MediaFileUpload(
        tmp_path,
        mimetype="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        resumable=True,
    )
    file = drive.files().create(
        body=file_metadata, media_body=media, fields="id, webViewLink"
    ).execute()

    url = file.get("webViewLink")
    print(f"\n생성 완료: {url}")

    # 정리
    os.remove(tmp_path)
    for p in charts.values():
        try:
            os.remove(p)
        except Exception:
            pass

    return url


if __name__ == "__main__":
    url = create_presentation()
    print(f"\n최종 URL: {url}")
