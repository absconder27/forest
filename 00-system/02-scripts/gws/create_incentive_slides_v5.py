#!/usr/bin/env python3
"""
인센티브 재설계안 v5 — 서원님 최종안(Mar 20) 기반 + 규림 시뮬레이션

반영 자료:
- 2026.03.15 서원: 초안 (매출 대비 2% CAP, SV 신설, 달성구간 100/110 단순화)
- 2026.03.19 하진형: 재무 관점 우려 (이익 pool 고려, peer 대비 과도보상)
- 2026.03.19 봉진: 매출 기준 유지, Cap은 월급여 100%, 하이디라오식 고객감동 포상 병행
- 2026.03.20 서원 최종안:
  · 슈퍼바이저: 담당 점포 100% 달성 점포 0.4% / 미달 점포 0.2%
  · 점장/책임/선임(지점연동): 매장 매출 × 1.5% → 40/22.5x2/7.5x2
  · 공통: 인센 < 월급여
- 2026.03.23 서원: 4월엔 기존 계약으로 선체결, 시스템 확정 후 재체결 (SV는 4월 달성시 절대금액 지급)
- 2026.04.14 오늘: 봉진/보미/서원/규림 미팅에서 확정 예정

템플릿: Monthly Meeting (검정 배경, 흰 글자)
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


# ── 색상 ──
AXIS_GRAY = "#555555"
MUTED_GRAY = "#888888"
BG_BLACK_HEX = "#000000"

BG_BLACK = RGBColor(0x00, 0x00, 0x00)
TEXT_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
TEXT_MUTED = RGBColor(0x99, 0x99, 0x99)


# ── 데이터 (4월 MTD 15일 → 월말 선형추정) ──
SALES_APR_EST = {"성수": 474.0, "북촌": 240.0, "한남": 125.0}
TARGET_APR = {"성수": 410.0, "북촌": 270.0, "한남": 150.0}
ACH_APR = {s: SALES_APR_EST[s] / TARGET_APR[s] for s in SALES_APR_EST}

# 서원 최종안 (Mar 20)
SV_RATE_HIT = 0.004   # 목표 달성 점포
SV_RATE_MISS = 0.002  # 미달 점포
STAFF_RATE = 0.015    # 점장/책임/선임 풀 요율
SHARE = {"점장": 0.40, "책임(1인)": 0.225, "선임(1인)": 0.075}

# 슈퍼바이저 인센 (3개 점포 담당, 1명)
SV_INCENTIVE = sum(
    SALES_APR_EST[s] * (SV_RATE_HIT if ACH_APR[s] >= 1.0 else SV_RATE_MISS)
    for s in SALES_APR_EST
)

# 지점별 직원 풀
STAFF_POOL = {s: SALES_APR_EST[s] * STAFF_RATE for s in SALES_APR_EST}

# 총 인센 & 매출비
TOTAL_INCENTIVE = SV_INCENTIVE + sum(STAFF_POOL.values())
TOTAL_SALES = sum(SALES_APR_EST.values())
TOTAL_RATIO = TOTAL_INCENTIVE / TOTAL_SALES


# ── 차트 ──

def _save(fig, name):
    path = os.path.join(tempfile.gettempdir(), f"incv5_{name}.png")
    fig.patch.set_facecolor(BG_BLACK_HEX)
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor=BG_BLACK_HEX)
    plt.close(fig)
    return path


def _style_ax(ax):
    ax.set_facecolor(BG_BLACK_HEX)
    for s in ["top", "right"]: ax.spines[s].set_visible(False)
    for s in ["left", "bottom"]:
        ax.spines[s].set_color(AXIS_GRAY)
        ax.spines[s].set_linewidth(0.5)
    ax.tick_params(colors="#FFFFFF", labelsize=10)
    ax.grid(axis="y", color=AXIS_GRAY, alpha=0.3, linewidth=0.4)
    ax.set_axisbelow(True)


def chart_sales_vs_target():
    """매장별 4월 매출 추정 vs 목표, 달성률 표기"""
    stores = ["성수", "북촌", "한남"]
    target = [TARGET_APR[s] for s in stores]
    actual = [SALES_APR_EST[s] for s in stores]
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    x = range(len(stores))
    w = 0.35
    ax.bar([i - w/2 for i in x], target, w, label="4월 목표", color="#555555")
    ax.bar([i + w/2 for i in x], actual, w, label="4월 추정",
           color=["#FFFFFF" if ACH_APR[s] >= 1 else "#AAAAAA" for s in stores])
    for i, (t, a, s) in enumerate(zip(target, actual, stores)):
        ax.text(i - w/2, t + 8, f"{t:.0f}", ha="center", fontsize=9, color=MUTED_GRAY)
        ax.text(i + w/2, a + 8, f"{a:.0f}", ha="center", fontsize=9, weight="bold")
        ax.text(i, -38, f"달성률 {ACH_APR[s]*100:.0f}%", ha="center", fontsize=10,
                weight="bold", color="#FFFFFF")
    ax.set_xticks(list(x))
    ax.set_xticklabels(stores, fontsize=11)
    ax.set_ylabel("매출 (백만원)", fontsize=10)
    ax.set_ylim(0, max(actual + target) * 1.25)
    ax.legend(loc="upper right", frameon=False, fontsize=9)
    _style_ax(ax)
    return _save(fig, "sales_target")


def chart_sv_incentive():
    """SV 인센: 점포별 0.4%/0.2% 차등"""
    stores = ["성수", "북촌", "한남"]
    amounts = [
        SALES_APR_EST[s] * (SV_RATE_HIT if ACH_APR[s] >= 1 else SV_RATE_MISS) * 1000
        for s in stores
    ]
    rates = [
        f"{(SV_RATE_HIT if ACH_APR[s] >= 1 else SV_RATE_MISS)*100:.1f}%"
        for s in stores
    ]
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    x = range(len(stores))
    colors = ["#FFFFFF" if ACH_APR[s] >= 1 else "#888888" for s in stores]
    bars = ax.bar(x, amounts, 0.55, color=colors)
    for i, (b, v, r, s) in enumerate(zip(bars, amounts, rates, stores)):
        ax.text(b.get_x() + b.get_width()/2, b.get_height() + 40,
                f"{v:,.0f}천원", ha="center", fontsize=10, weight="bold")
        ax.text(i, -180, f"{r} (달성 {ACH_APR[s]*100:.0f}%)",
                ha="center", fontsize=9, color=MUTED_GRAY)
    ax.set_xticks(list(x))
    ax.set_xticklabels(stores, fontsize=11)
    ax.set_ylabel("월 인센 (천원)", fontsize=10)
    ax.set_ylim(0, max(amounts) * 1.3)
    ax.set_title(f"총합 {SV_INCENTIVE*1000:,.0f}천원 / 월",
                 fontsize=11, color="#FFFFFF", loc="left", pad=10)
    _style_ax(ax)
    return _save(fig, "sv_incentive")


def chart_staff_per_person():
    """지점×직급 개인 월 수령액"""
    stores = ["성수", "북촌", "한남"]
    roles = ["점장", "책임(1인)", "선임(1인)"]
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    x = range(len(roles))
    w = 0.25
    tones = ["#FFFFFF", "#999999", "#555555"]
    for i, s in enumerate(stores):
        vals = [STAFF_POOL[s] * SHARE[r] * 1000 for r in roles]
        offset = (i - 1) * w
        bars = ax.bar([xi + offset for xi in x], vals, w, label=s, color=tones[i])
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width()/2, b.get_height() + 30,
                    f"{v:,.0f}", ha="center", fontsize=8)
    ax.set_xticks(list(x))
    ax.set_xticklabels(roles, fontsize=11)
    ax.set_ylabel("월 수령액 (천원)", fontsize=10)
    max_v = max(STAFF_POOL[s] * SHARE["점장"] * 1000 for s in stores)
    ax.set_ylim(0, max_v * 1.3)
    ax.legend(loc="upper right", frameon=False, fontsize=9)
    _style_ax(ax)
    return _save(fig, "staff_per_person")


def chart_total_breakdown():
    """총 인센 구조 (SV + 지점연동) 세로 누적 막대 (단일)"""
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    sv = SV_INCENTIVE
    staff = sum(STAFF_POOL.values())
    ax.bar(["월 인센 총액"], [sv], 0.4, color="#FFFFFF", label=f"슈퍼바이저 ({sv:.2f}백만)")
    ax.bar(["월 인센 총액"], [staff], 0.4, bottom=[sv],
           color="#888888", label=f"지점 연동 ({staff:.2f}백만)")
    ax.text(0, sv + staff + 0.5, f"총 {sv+staff:.2f}백만 / 월",
            ha="center", fontsize=12, weight="bold")
    ax.text(0, sv + staff + 0.1, f"매출비 {TOTAL_RATIO*100:.2f}%",
            ha="center", fontsize=10, color=MUTED_GRAY)
    ax.set_ylabel("금액 (백만원)", fontsize=10)
    ax.set_ylim(0, (sv + staff) * 1.3)
    ax.legend(loc="upper right", frameon=False, fontsize=9)
    _style_ax(ax)
    return _save(fig, "total")


# ── 슬라이드 빌더 ──

def _txt(slide, text, left, top, width, height, size, bold=False, color=TEXT_WHITE,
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


def set_black_bg(slide):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = BG_BLACK


def add_header(slide, context="Monthly Meeting"):
    y, h, sz = 0.3, 0.3, 10
    _txt(slide, "Korean Dessert Coffee", 0.5, y, 3.0, h, sz)
    _txt(slide, "2026. 04. 14", 3.7, y, 2.0, h, sz)
    _txt(slide, "newmix", 8.3, y, 2.0, h, sz)
    _txt(slide, context, 11.2, y, 2.0, h, sz)


def add_big_title(slide, title, left=0.8, top=1.1, size=36):
    _txt(slide, title, left, top, 11.5, 0.9, size, bold=True)


def add_bullets(slide, items, left=0.8, top=2.2, width=11.0, size=16):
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
        p.font.color.rgb = TEXT_WHITE
        p.line_spacing = 1.45
        p.space_after = Pt(4)


# ── 슬라이드 ──

def slide_cover(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6]); set_black_bg(s); add_header(s)
    _txt(s, "매장 인센티브 체계", 0.8, 2.6, 12.0, 0.9, 40, bold=True)
    _txt(s, "— 논의 정리 및 시뮬레이션", 0.8, 3.5, 12.0, 0.9, 32, bold=False, color=TEXT_MUTED)
    _txt(s, "브랜드 디렉터 김규림", 0.8, 5.2, 12.0, 0.4, 14, color=TEXT_MUTED)


def slide_timeline(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6]); set_black_bg(s); add_header(s)
    add_big_title(s, "지금까지의 논의 경과")
    items = [
        (0, "3/15 서원 초안"),
        (1, "매출 대비 2% CAP / SV 신설 / 달성 100%·110% 구간 단순화"),
        (0, "3/19 하진형 재무 검토"),
        (1, "매출 기준은 topline 무한성장 시 투자여력 제한 우려"),
        (1, "이익 pool 기반 or SV만 매출연동 이원화 제안"),
        (0, "3/19 봉진님 방향"),
        (1, "매출 기준 유지 (이익 공유는 현실적 제약)"),
        (1, "Cap은 월급여 100% 이내"),
        (1, "고객감동 아이디어 포상도 별도 병행 (하이디라오식)"),
        (0, "3/20 서원 최종안"),
        (1, "SV: 점포 100% 달성 0.4% / 미달 0.2%"),
        (1, "점장·책임·선임: 지점 매출 × 1.5% 풀"),
        (1, "인센 < 월급여, 매출비 1.9% 내 관리"),
        (0, "3/23 서원 결정"),
        (1, "4월은 기존 계약 선체결 → 확정 후 재체결 (SV는 4월 달성시 즉시 지급)"),
    ]
    add_bullets(s, items, size=13)


def slide_structure(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6]); set_black_bg(s); add_header(s)
    add_big_title(s, "서원 최종안 — 구조")
    items = [
        (0, "슈퍼바이저 (1명, 3개 점포 담당)"),
        (1, "담당 점포 중 목표 100% 이상 달성 점포: 0.4%"),
        (1, "100% 미달 점포: 0.2%"),
        (1, "잘되는 지점 편중 방지 장치"),
        (0, "점장·책임매니저·선임매니저 (지점 연동)"),
        (1, "지점 매출 × 1.5% = 지점 인센 풀"),
        (1, "직급별 배분: 점장 40% / 책임 각 22.5% / 선임 각 7.5%"),
        (1, "매장당 TO: 점장 1 + 책임 2 + 선임 2 = 5명"),
        (0, "공통"),
        (1, "월 인센티브 금액은 월급여 초과 불가"),
        (1, "목표 초과 달성 시 자연 증가, but cap에서 차단"),
    ]
    add_bullets(s, items, size=15)


def slide_sales(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6]); set_black_bg(s); add_header(s)
    add_big_title(s, "4월 매장별 매출 현황 (추정)")
    items = [
        (0, "추정 근거"),
        (1, "4월 MTD 15일 실적 → 월말 선형추정"),
        (1, "한남 11일 데이터 → 30일 환산"),
        (0, "결과 요약"),
        (1, "성수 474백만 / 목표 410 → 달성률 116%"),
        (1, "북촌 240백만 / 목표 270 → 달성률 89%"),
        (1, "한남 125백만 / 목표 150 → 달성률 83%"),
        (0, "시사점"),
        (1, "성수만 목표 초과, 북촌·한남 미달"),
        (1, "SV 인센 차등(0.4%/0.2%)이 실제 작동하는 분포"),
    ]
    add_bullets(s, items, left=0.8, top=2.0, width=6.8, size=14)
    s.shapes.add_picture(charts["sales_target"], Inches(7.8), Inches(2.2), width=Inches(5.2))


def slide_sv(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6]); set_black_bg(s); add_header(s)
    add_big_title(s, "슈퍼바이저 인센 시뮬레이션")
    items = [
        (0, "계산 (4월 추정)"),
        (1, "성수 116% → 474 × 0.4% = 1,896천"),
        (1, "북촌 89% → 240 × 0.2% = 480천"),
        (1, "한남 83% → 125 × 0.2% = 250천"),
        (0, f"총 {SV_INCENTIVE*1000:,.0f}천원 / 월 (연 {SV_INCENTIVE*12:,.1f}백만)"),
        (0, "특징"),
        (1, "전 점포 달성 시 상한: 3점포 × 0.4%"),
        (1, "전 점포 미달 시 하한: 3점포 × 0.2%"),
        (1, "SV는 여러 점포 관장 역할 → 매출 연동 유지"),
    ]
    add_bullets(s, items, left=0.8, top=2.0, width=6.8, size=14)
    s.shapes.add_picture(charts["sv_incentive"], Inches(7.8), Inches(2.2), width=Inches(5.2))


def slide_staff(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6]); set_black_bg(s); add_header(s)
    add_big_title(s, "지점 연동 — 직급별 월 수령액")
    items = [
        (0, "4월 추정 개인 수령액 (천원)"),
        (1, "성수 점장 2,844 / 책임 1,600 / 선임 533"),
        (1, "북촌 점장 1,440 / 책임 810 / 선임 270"),
        (1, "한남 점장 750 / 책임 422 / 선임 141"),
        (0, "격차"),
        (1, "성수 점장 vs 한남 점장 약 3.8배"),
        (1, "점장 vs 선임 5.3배 (배분 비율대로)"),
        (0, "Cap 적용 여지"),
        (1, "성수 점장 월급여 대비 수령액 비중 사전 시뮬 필요"),
    ]
    add_bullets(s, items, left=0.8, top=2.0, width=6.8, size=13)
    s.shapes.add_picture(charts["staff_per_person"], Inches(7.8), Inches(2.2), width=Inches(5.2))


def slide_total(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6]); set_black_bg(s); add_header(s)
    add_big_title(s, "총 인센티브 규모")
    items = [
        (0, "4월 추정 총액"),
        (1, f"슈퍼바이저: {SV_INCENTIVE:.2f}백만"),
        (1, f"지점 연동: {sum(STAFF_POOL.values()):.2f}백만"),
        (1, f"총 {TOTAL_INCENTIVE:.2f}백만 / 월"),
        (0, "매출 대비 비중"),
        (1, f"{TOTAL_RATIO*100:.2f}% (서원 제시 1.9% 내 관리)"),
        (0, "연간 환산 (12개월)"),
        (1, f"약 {TOTAL_INCENTIVE*12:.0f}백만원"),
        (1, "한남점 기여분은 오픈 효과로 하반기 증가 예상"),
    ]
    add_bullets(s, items, left=0.8, top=2.0, width=7.0, size=14)
    s.shapes.add_picture(charts["total"], Inches(8.2), Inches(2.2), width=Inches(4.7))


def slide_concerns(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6]); set_black_bg(s); add_header(s)
    add_big_title(s, "검토 관점 & 우려")
    items = [
        (0, "하진형 재무 관점"),
        (1, "매출 기준 인센은 외형성장에 따라 무한 증가 → 투자여력 제약 우려"),
        (1, "peer 대비 과도 보상 리스크 (점장 5.3천 vs 업계 밴드 상위 4.2천)"),
        (1, "개인 수익이 월 매출에 좌우 → 목표 설정 이의 증가 우려"),
        (0, "봉진님 방향"),
        (1, "그럼에도 매출 기준 유지 — 이익 공유는 현실적 제약"),
        (1, "Cap(월급 100%)으로 무한증가 차단"),
        (1, "고객감동 아이디어 포상(하이디라오식)으로 철학 보완"),
        (0, "규림 관찰"),
        (1, "서원안 + 월급 100% Cap이면 재무 리스크 실무상 방어됨"),
        (1, "정성 포상(아이디어)은 별도 트랙으로 병행 설계 필요"),
    ]
    add_bullets(s, items, size=13)


def slide_today(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6]); set_black_bg(s); add_header(s)
    add_big_title(s, "오늘 확정할 것 (PM 2시)")
    items = [
        (0, "SV 인센 구조 확정"),
        (1, "0.4% / 0.2% 차등 유지 vs 100% 달성 시에만 지급(Mar 21 대안)"),
        (0, "직원 인센 풀 요율 확정"),
        (1, "매출 × 1.5% (서원안) 유지 vs 달성률 연동으로 조정"),
        (0, "Cap 적용 방식"),
        (1, "월급여 100% 기준 유지 / 매장별 적용 / 잉여분 처리"),
        (0, "한남점 오픈 초기 보정"),
        (1, "오픈 90일 달성률 가산 or 최소 풀 보장 여부"),
        (0, "시행 시점 & 계약 처리"),
        (1, "서원안: 4월 기존계약 선체결 → 확정 후 재체결, SV는 4월 즉시 지급"),
        (0, "별도 트랙"),
        (1, "정성 포상제(이달의 질문/고객감동 아이디어) — 다음 라운드"),
    ]
    add_bullets(s, items, size=13)


def slide_propose(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6]); set_black_bg(s); add_header(s)
    add_big_title(s, "규림 제안")
    items = [
        (0, "서원 최종안 원안 채택 (SV 0.4/0.2 + 직원 1.5% 풀)"),
        (1, "재무 리스크는 월급 100% Cap으로 방어"),
        (1, "peer 대비 과도 보상 우려는 Cap 자체가 답"),
        (0, "한남점 초기 보정 도입"),
        (1, "오픈 후 90일간 달성률 +15%p 가산 or 최소 풀 1.5백만 보장"),
        (1, "신설점 불이익 완화, 기존 구조 훼손 없음"),
        (0, "정성 포상 별도 트랙 병행 설계"),
        (1, "매출 인센(정량) + 이달의 질문/고객감동 아이디어(정성)"),
        (1, "봉진님 방향 — '뉴믹스 철학' 반영"),
        (0, "실무 시행"),
        (1, "서원 제안대로 4월 기존계약 선체결, 5월 매출분부터 신안 적용"),
        (1, "4월 데이터 1주일 검증 후 체결"),
    ]
    add_bullets(s, items, size=13)


def slide_end(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6]); set_black_bg(s); add_header(s)
    _txt(s, "논의 부탁드립니다.", 0.8, 3.0, 11.0, 1.0, 36, bold=True)
    _txt(s, "2026.04.14  ·  김규림", 0.8, 4.2, 11.0, 0.4, 13, color=TEXT_MUTED)


# ── 메인 ──

def create() -> str:
    print("차트 생성...")
    charts = {
        "sales_target": chart_sales_vs_target(),
        "sv_incentive": chart_sv_incentive(),
        "staff_per_person": chart_staff_per_person(),
        "total": chart_total_breakdown(),
    }

    print("슬라이드 빌드...")
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    slide_cover(prs, charts)
    slide_timeline(prs, charts)
    slide_structure(prs, charts)
    slide_sales(prs, charts)
    slide_sv(prs, charts)
    slide_staff(prs, charts)
    slide_total(prs, charts)
    slide_concerns(prs, charts)
    slide_today(prs, charts)
    slide_propose(prs, charts)
    slide_end(prs, charts)

    tmp = os.path.join(tempfile.gettempdir(), "newmix_incentive_v5.pptx")
    prs.save(tmp)

    print("Drive 업로드...")
    drive = get_service("drive")
    file = drive.files().create(
        body={
            "name": "[초안v5] 매장 인센티브 체계 — 서원안 반영 시뮬 (2026.04.14 미팅)",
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
