#!/usr/bin/env python3
"""
인센티브 재설계안 v6 — 업계 최고 타겟 프레임 (2026-04-14)

v5 대비 변경:
- 피어 그룹 상향: 커피 직영 평균 → 블루보틀·스타벅스·GFFG·하이디라오
- 3트랙 구조: 매출 풀 (요율↑) + 분기 이익 공유 + 장기 근속 인센
- Cap 완화: 월급여 100% → 150% (점장 무상한 옵션)
- 단계적 도입 로드맵 포함 (재무 리스크 관리)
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
from pptx.util import Inches, Pt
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


# ── 데이터 ──
SALES_APR_EST = {"성수": 474.0, "북촌": 240.0, "한남": 125.0}
TARGET_APR = {"성수": 410.0, "북촌": 270.0, "한남": 150.0}
ACH_APR = {s: SALES_APR_EST[s] / TARGET_APR[s] for s in SALES_APR_EST}
TOTAL_SALES = sum(SALES_APR_EST.values())

# v5 (서원 최종안)
V5_SV_HIT, V5_SV_MISS = 0.004, 0.002
V5_STAFF_RATE = 0.015
V5_SV = sum(
    SALES_APR_EST[s] * (V5_SV_HIT if ACH_APR[s] >= 1 else V5_SV_MISS)
    for s in SALES_APR_EST
)
V5_STAFF = {s: SALES_APR_EST[s] * V5_STAFF_RATE for s in SALES_APR_EST}
V5_TOTAL = V5_SV + sum(V5_STAFF.values())

# v6 (업계 최고 타겟)
V6_SV_HIT, V6_SV_MISS = 0.005, 0.0025
V6_STAFF_RATE = 0.020
SHARE = {"점장": 0.40, "책임(1인)": 0.225, "선임(1인)": 0.075}

V6_SV = sum(
    SALES_APR_EST[s] * (V6_SV_HIT if ACH_APR[s] >= 1 else V6_SV_MISS)
    for s in SALES_APR_EST
)
V6_STAFF_POOL = {s: SALES_APR_EST[s] * V6_STAFF_RATE for s in SALES_APR_EST}

# 분기 이익공유 (매장별, 월 환산)
V6_PROFIT_Q = {"성수": 3.0, "북촌": 2.0, "한남": 1.5}  # 분기
V6_PROFIT_M = {s: v / 3 for s, v in V6_PROFIT_Q.items()}

# 장기 근속 인센 (월 환산 추정, 점장 1명 + 책임 2명 × 3점포 평균)
V6_TENURE_M = 0.5  # 월 50만원 수준 상시 적립 예상

V6_TOTAL = V6_SV + sum(V6_STAFF_POOL.values()) + sum(V6_PROFIT_M.values()) + V6_TENURE_M
V6_RATIO = V6_TOTAL / TOTAL_SALES
V5_RATIO = V5_TOTAL / TOTAL_SALES


# ── 차트 ──

def _save(fig, name):
    path = os.path.join(tempfile.gettempdir(), f"incv6_{name}.png")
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


def chart_peer_comparison():
    """피어 그룹별 점장 연 보상 밴드 (추정)"""
    peers = ["카페 직영\n평균", "뉴믹스 v5\n(서원안)", "GFFG\n점장급", "폴바셋\n점장", "스타벅스\n점장", "블루보틀\n매니저"]
    low = [3.6, 4.2, 5.0, 4.8, 5.0, 5.5]
    high = [4.2, 5.3, 7.0, 6.0, 7.0, 7.5]
    mid = [(l + h) / 2 for l, h in zip(low, high)]
    err = [[m - l for m, l in zip(mid, low)], [h - m for h, m in zip(high, mid)]]

    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    colors = ["#555555", "#888888", "#FFFFFF", "#FFFFFF", "#FFFFFF", "#FFFFFF"]
    ax.bar(peers, mid, 0.55, color=colors, yerr=err, capsize=4, ecolor="#AAAAAA")
    for i, (m, l, h) in enumerate(zip(mid, low, high)):
        ax.text(i, h + 0.2, f"{l:.1f}~{h:.1f}", ha="center", fontsize=9, color="#FFFFFF")
    ax.set_ylabel("점장 연 보상 (천만원)", fontsize=10)
    ax.set_ylim(0, 9)
    ax.axhline(5.3, color="#888888", linestyle="--", linewidth=0.6)
    ax.text(5.5, 5.4, "v5 점장 상단 5.3", fontsize=8, color=MUTED_GRAY, ha="right")
    _style_ax(ax)
    return _save(fig, "peer")


def chart_v5_vs_v6():
    """v5 vs v6 월 인센 총액 비교 (누적)"""
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    labels = ["v5 서원안", "v6 업계 최고"]

    v5_sv = V5_SV
    v5_staff = sum(V5_STAFF.values())

    v6_sv = V6_SV
    v6_staff = sum(V6_STAFF_POOL.values())
    v6_profit = sum(V6_PROFIT_M.values())
    v6_tenure = V6_TENURE_M

    x = range(2)
    ax.bar(x, [v5_sv, v6_sv], 0.45, color="#FFFFFF", label="SV 매출 인센")
    ax.bar(x, [v5_staff, v6_staff], 0.45, bottom=[v5_sv, v6_sv],
           color="#AAAAAA", label="직원 매출 풀")
    ax.bar(x, [0, v6_profit], 0.45, bottom=[v5_sv + v5_staff, v6_sv + v6_staff],
           color="#777777", label="분기 이익공유")
    ax.bar(x, [0, v6_tenure], 0.45,
           bottom=[v5_sv + v5_staff, v6_sv + v6_staff + v6_profit],
           color="#444444", label="장기 근속")

    v5_total = v5_sv + v5_staff
    v6_total = v6_sv + v6_staff + v6_profit + v6_tenure

    ax.text(0, v5_total + 0.6, f"{v5_total:.2f}백만\n({V5_RATIO*100:.2f}%)",
            ha="center", fontsize=10, weight="bold")
    ax.text(1, v6_total + 0.6, f"{v6_total:.2f}백만\n({V6_RATIO*100:.2f}%)",
            ha="center", fontsize=10, weight="bold")

    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontsize=11)
    ax.set_ylabel("월 인센 총액 (백만원)", fontsize=10)
    ax.set_ylim(0, v6_total * 1.35)
    ax.legend(loc="upper left", frameon=False, fontsize=8)
    _style_ax(ax)
    return _save(fig, "v5_vs_v6")


def chart_staff_per_person_v6():
    """v6 개인 월 수령액 (매출 풀 기준, Cap 미적용 나이브)"""
    stores = ["성수", "북촌", "한남"]
    roles = ["점장", "책임(1인)", "선임(1인)"]
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    x = range(len(roles))
    w = 0.25
    tones = ["#FFFFFF", "#AAAAAA", "#555555"]
    for i, s in enumerate(stores):
        vals = [V6_STAFF_POOL[s] * SHARE[r] * 1000 for r in roles]
        offset = (i - 1) * w
        bars = ax.bar([xi + offset for xi in x], vals, w, label=s, color=tones[i])
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width()/2, b.get_height() + 40,
                    f"{v:,.0f}", ha="center", fontsize=8)
    ax.set_xticks(list(x))
    ax.set_xticklabels(roles, fontsize=11)
    ax.set_ylabel("월 수령액 (천원, Cap 전)", fontsize=10)
    max_v = max(V6_STAFF_POOL[s] * SHARE["점장"] * 1000 for s in stores)
    ax.set_ylim(0, max_v * 1.3)
    ax.legend(loc="upper right", frameon=False, fontsize=9)
    _style_ax(ax)
    return _save(fig, "staff_v6")


def chart_roadmap():
    """단계적 도입 로드맵 (2026 Q2~Q4, 2027)"""
    phases = ["2026 Q2\n(4~6월)", "2026 Q3\n(7~9월)", "2026 Q4\n(10~12월)", "2027 Q1~"]
    t1 = [1.5, 2.0, 2.0, 2.0]
    t2 = [0, 0, 1.0, 1.0]
    t3 = [0, 0.5, 0.5, 1.0]
    fig, ax = plt.subplots(figsize=(8.0, 4.0))
    x = range(len(phases))
    ax.bar(x, t1, 0.55, color="#FFFFFF", label="T1 매출 풀 요율 (%)")
    ax.bar(x, t2, 0.55, bottom=t1, color="#AAAAAA", label="T2 이익 공유 (상대값)")
    ax.bar(x, t3, 0.55, bottom=[a + b for a, b in zip(t1, t2)],
           color="#555555", label="T3 근속 인센 (상대값)")
    for i, (a, b, c) in enumerate(zip(t1, t2, t3)):
        total = a + b + c
        ax.text(i, total + 0.15, f"{total:.1f}", ha="center", fontsize=9, weight="bold")
    ax.set_xticks(list(x))
    ax.set_xticklabels(phases, fontsize=10)
    ax.set_ylabel("트랙 강도 (상대값)", fontsize=10)
    ax.set_ylim(0, 5.5)
    ax.legend(loc="upper left", frameon=False, fontsize=9)
    _style_ax(ax)
    return _save(fig, "roadmap")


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


def add_big_title(slide, title, left=0.8, top=1.1, size=34):
    _txt(slide, title, left, top, 11.8, 0.9, size, bold=True)


def add_bullets(slide, items, left=0.8, top=2.2, width=11.0, size=15):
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
        p.line_spacing = 1.4
        p.space_after = Pt(4)


# ── 슬라이드 ──

def slide_cover(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6]); set_black_bg(s); add_header(s)
    _txt(s, "매장 인센티브 체계 v6", 0.8, 2.4, 12.0, 0.9, 40, bold=True)
    _txt(s, "— 업계 최고 타겟으로 프레임 전환", 0.8, 3.3, 12.0, 0.9, 28, bold=False, color=TEXT_MUTED)
    _txt(s, "피어: 블루보틀 · 스타벅스 · GFFG · 하이디라오",
         0.8, 4.1, 12.0, 0.4, 16, color=TEXT_MUTED)
    _txt(s, "브랜드 디렉터 김규림", 0.8, 5.6, 12.0, 0.4, 14, color=TEXT_MUTED)


def slide_why_shift(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6]); set_black_bg(s); add_header(s)
    add_big_title(s, "왜 피어 그룹을 올려야 하는가")
    items = [
        (0, "기존 검토는 '카페 직영 평균' 밴드에 기반"),
        (1, "하진형 재무 검토의 4.2천 밴드 = 커피 직영 평균"),
        (1, "이 밴드에 맞추면 '평균 잘 하는 브랜드'에 멈춤"),
        (0, "뉴믹스의 목표는 '업계 최고 브랜드'"),
        (1, "매장 경험·팀 수준·브랜드 자산 모두 최상위 목표"),
        (1, "사람이 핵심 — 최고 인재가 오고, 오래 남는 구조 필요"),
        (0, "최고를 목표하면 피어도 최고로"),
        (1, "블루보틀 — 글로벌 스페셜티 커리어 패스의 원형"),
        (1, "스타벅스 — 점장 연 5~7천, 복지·교육 레퍼런스"),
        (1, "GFFG — 국내 F&B 그룹 직영, 점장 6천+ 가능"),
        (1, "하이디라오 — 매장이 '경영자'로 이익 공유하는 철학"),
        (0, "결론"),
        (1, "재무가 제시한 4.2천 밴드가 아니라, 5.5~7천 밴드가 출발점"),
    ]
    add_bullets(s, items, size=13)


def slide_peer_chart(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6]); set_black_bg(s); add_header(s)
    add_big_title(s, "피어 그룹 점장 연 보상 밴드")
    items = [
        (0, "업계 평균 vs 업계 최고 (추정)"),
        (1, "카페 직영 평균: 3.6~4.2천 (재무 레퍼런스)"),
        (1, "뉴믹스 v5 서원안: 4.2~5.3천"),
        (1, "GFFG 점장급: 5.0~7.0천"),
        (1, "폴바셋: 4.8~6.0천"),
        (1, "스타벅스: 5.0~7.0천"),
        (1, "블루보틀 매니저: 5.5~7.5천"),
        (0, "뉴믹스 v6 목표 밴드"),
        (1, "점장 연 5.5~7.5천 (월 평균 480~630 + 인센)"),
        (1, "현재 v5 성수 점장 ≈ 5.3천 → 업계 최고 밴드 하단"),
    ]
    add_bullets(s, items, left=0.8, top=2.0, width=4.8, size=13)
    s.shapes.add_picture(charts["peer"], Inches(5.8), Inches(2.0), width=Inches(7.2))


def slide_v6_structure(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6]); set_black_bg(s); add_header(s)
    add_big_title(s, "v6 구조 — 3트랙 설계")
    items = [
        (0, "T1. 매출 풀 (기본, v5 요율 상향)"),
        (1, "SV: 점포 100% 달성 0.5% / 미달 0.25% (v5: 0.4/0.2)"),
        (1, "직원 풀: 지점 매출 × 2.0% (v5: 1.5%)"),
        (1, "배분 유지: 점장 40 / 책임 각 22.5 / 선임 각 7.5"),
        (0, "T2. 분기 이익공유 (신설, 하이디라오식)"),
        (1, "분기 영업이익 목표 달성 시 매장별 특별 풀"),
        (1, "성수 300 / 북촌 200 / 한남 150만 (분기)"),
        (1, "점장 재량 배분 — 팀 평가·고객감동 기여 반영"),
        (0, "T3. 장기 근속 인센 (신설, 블루보틀·스벅식)"),
        (1, "점장 1년 200만 / 2년 400만 / 3년+ 600만"),
        (1, "책임 1년 100만 / 2년 200만"),
        (1, "리텐션 = 업계 최고의 핵심 증거"),
        (0, "공통 — Cap 완화"),
        (1, "월 인센 ≤ 월급여 100% → 월급여 150% (슈퍼스타 매장만)"),
    ]
    add_bullets(s, items, size=12)


def slide_sim_compare(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6]); set_black_bg(s); add_header(s)
    add_big_title(s, "시뮬레이션 — v5 vs v6")
    items = [
        (0, "매출 가정 (4월 추정, 동일)"),
        (1, f"성수 {SALES_APR_EST['성수']:.0f} / 북촌 {SALES_APR_EST['북촌']:.0f} / 한남 {SALES_APR_EST['한남']:.0f}"),
        (1, f"합계 {TOTAL_SALES:.0f}백만원 / 월"),
        (0, "v5 (서원안)"),
        (1, f"SV {V5_SV:.2f} + 직원 풀 {sum(V5_STAFF.values()):.2f} = {V5_TOTAL:.2f}백만"),
        (1, f"매출비 {V5_RATIO*100:.2f}%"),
        (0, "v6 (업계 최고)"),
        (1, f"SV {V6_SV:.2f} + 직원 풀 {sum(V6_STAFF_POOL.values()):.2f}"),
        (1, f"+ 이익공유 {sum(V6_PROFIT_M.values()):.2f} + 근속 {V6_TENURE_M:.2f}"),
        (1, f"= {V6_TOTAL:.2f}백만, 매출비 {V6_RATIO*100:.2f}%"),
        (0, "증분"),
        (1, f"+{V6_TOTAL - V5_TOTAL:.2f}백만/월, +{(V6_RATIO - V5_RATIO)*100:.2f}%p"),
    ]
    add_bullets(s, items, left=0.8, top=2.0, width=6.5, size=13)
    s.shapes.add_picture(charts["v5_vs_v6"], Inches(7.8), Inches(2.2), width=Inches(5.2))


def slide_staff_v6(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6]); set_black_bg(s); add_header(s)
    add_big_title(s, "v6 직원 매출 풀 — 직급별 월 수령")
    staff_naive = lambda s_, r: V6_STAFF_POOL[s_] * SHARE[r] * 1000
    items = [
        (0, "Cap 전 나이브 (지점 매출 × 2.0% × 배분)"),
        (1, f"성수 점장 {staff_naive('성수','점장'):,.0f} / 책임 {staff_naive('성수','책임(1인)'):,.0f} / 선임 {staff_naive('성수','선임(1인)'):,.0f}"),
        (1, f"북촌 점장 {staff_naive('북촌','점장'):,.0f} / 책임 {staff_naive('북촌','책임(1인)'):,.0f} / 선임 {staff_naive('북촌','선임(1인)'):,.0f}"),
        (1, f"한남 점장 {staff_naive('한남','점장'):,.0f} / 책임 {staff_naive('한남','책임(1인)'):,.0f} / 선임 {staff_naive('한남','선임(1인)'):,.0f}"),
        (0, "Cap 적용 후 예상 (월급여 150%)"),
        (1, "성수 점장: 월 인센 약 3,800 (월급 400 × 150% 기준 시 Cap 600 추가 여지)"),
        (1, "북촌·한남 점장: Cap 미도달 (자연스러운 자기조정)"),
        (0, "+ 이익공유 · 근속 인센은 별도 적립"),
    ]
    add_bullets(s, items, left=0.8, top=2.0, width=6.8, size=12)
    s.shapes.add_picture(charts["staff_v6"], Inches(7.8), Inches(2.2), width=Inches(5.2))


def slide_risk(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6]); set_black_bg(s); add_header(s)
    add_big_title(s, "재무 리스크 대응 — 하진형님 우려 재답변")
    items = [
        (0, "우려 1: 외형성장 시 투자여력 제약"),
        (1, "T2(이익공유)는 이익 목표 달성 시에만 발동"),
        (1, "미달 시 T1(매출 풀)만 작동 → 매출비 2.0%로 자연 감소"),
        (1, "즉, '이익이 남아야 풀이 커지는' 구조 — 철학적으로 답"),
        (0, "우려 2: 피어 대비 과도 보상"),
        (1, "피어를 카페 평균이 아닌 업계 최고로 재정의"),
        (1, "블루보틀·스벅·GFFG 대비 v6은 중간~하단"),
        (0, "우려 3: 개인 수익이 매출에 좌우 → 목표 이의"),
        (1, "T3(근속)으로 '오래 남으면 보상' 트랙 분리"),
        (1, "T2는 팀 기반·질적 기여 반영 — 개별 매출 집착 완화"),
        (0, "우려 4: Cap 150% 완화 → 총액 무제한 증가"),
        (1, "Cap 150%는 슈퍼스타 매장에만 적용 (성수급)"),
        (1, "평균 매장은 Cap 100% 유지 — 북촌·한남은 영향 없음"),
    ]
    add_bullets(s, items, size=12)


def slide_roadmap(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6]); set_black_bg(s); add_header(s)
    add_big_title(s, "단계적 도입 로드맵")
    items = [
        (0, "2026 Q2 (4~6월) — 기반 단계"),
        (1, "T1 요율 1.5% 유지 (v5 서원안 그대로 선체결)"),
        (1, "4월 데이터 검증, 5월부터 2.0% 전환 검토"),
        (0, "2026 Q3 (7~9월) — T3 도입"),
        (1, "T1 2.0%로 상향"),
        (1, "장기 근속 인센 공지 (1년 달성자부터 소급 적립)"),
        (0, "2026 Q4 (10~12월) — T2 도입"),
        (1, "분기 이익공유 시범 (3분기 이익 실적 기준 Q4 지급)"),
        (1, "정성 포상(고객감동 아이디어)을 T2 내로 통합"),
        (0, "2027 Q1 — 완전 체계"),
        (1, "3트랙 완전 가동"),
        (1, "매출비 2.5~2.7% 안착 목표"),
    ]
    add_bullets(s, items, left=0.8, top=2.0, width=5.8, size=13)
    s.shapes.add_picture(charts["roadmap"], Inches(6.8), Inches(2.2), width=Inches(6.2))


def slide_today(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6]); set_black_bg(s); add_header(s)
    add_big_title(s, "오늘 확정할 것 (PM 2시)")
    items = [
        (0, "프레임 합의 — 가장 중요"),
        (1, "뉴믹스가 목표하는 피어 그룹: 카페 평균 vs 업계 최고"),
        (1, "이게 먼저 합의되어야 아래 숫자가 의미 있음"),
        (0, "T1 매출 풀 요율"),
        (1, "v5 1.5% 유지 vs v6 2.0%"),
        (1, "혹은 Q2는 1.5%, Q3부터 2.0% 단계적"),
        (0, "T2 이익공유 도입 여부"),
        (1, "도입한다면 시점 (Q4 시범 vs 2027 Q1)"),
        (1, "분기 풀 규모 (성수 300 / 북촌 200 / 한남 150 기준)"),
        (0, "T3 근속 인센 도입 여부"),
        (1, "점장 1/2/3년 테이블 (200/400/600만)"),
        (0, "Cap 정책"),
        (1, "월급여 100% 유지 vs 150% 완화 (슈퍼스타 매장)"),
        (0, "시행 시점 — 서원안 유지"),
        (1, "4월 기존계약 선체결 → 확정 후 재체결, 4월분 소급"),
    ]
    add_bullets(s, items, size=12)


def slide_propose(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6]); set_black_bg(s); add_header(s)
    add_big_title(s, "규림 제안")
    items = [
        (0, "핵심 제안: 프레임 전환 + 단계 도입"),
        (1, "피어 = 블루보틀·스타벅스·GFFG·하이디라오 (업계 최고)"),
        (1, "3트랙 구조로 리스크 분산하며 단계 도입"),
        (0, "단기 (Q2)"),
        (1, "서원 v5안으로 선체결 — 실무 혼란 최소화"),
        (1, "4월 데이터 검증 후 5월분부터 v6 T1 2.0% 전환"),
        (0, "중기 (Q3~Q4)"),
        (1, "T3 근속 인센 먼저 도입 — '오래 남는 구조' 시그널"),
        (1, "T2 이익공유는 Q4 이익 실적 기준 시범"),
        (0, "장기 (2027~)"),
        (1, "3트랙 완전 가동, 매출비 2.5~2.7% 안착"),
        (1, "점장 연 보상 6~7천 도달 = 업계 최고 밴드 중단 진입"),
        (0, "오늘 미팅에서 여쭐 것"),
        (1, "'업계 최고를 목표한다면 이 방향이 맞는가' — 프레임 확인"),
    ]
    add_bullets(s, items, size=12)


def slide_end(prs, charts):
    s = prs.slides.add_slide(prs.slide_layouts[6]); set_black_bg(s); add_header(s)
    _txt(s, "논의 부탁드립니다.", 0.8, 2.8, 11.0, 1.0, 36, bold=True)
    _txt(s, "업계 최고를 목표한다면, 피어도 최고로.",
         0.8, 3.8, 11.0, 0.9, 22, bold=False, color=TEXT_MUTED)
    _txt(s, "2026.04.14  ·  김규림", 0.8, 5.6, 11.0, 0.4, 13, color=TEXT_MUTED)


# ── 메인 ──

def create() -> str:
    print("차트 생성...")
    charts = {
        "peer": chart_peer_comparison(),
        "v5_vs_v6": chart_v5_vs_v6(),
        "staff_v6": chart_staff_per_person_v6(),
        "roadmap": chart_roadmap(),
    }

    print("슬라이드 빌드...")
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    slide_cover(prs, charts)
    slide_why_shift(prs, charts)
    slide_peer_chart(prs, charts)
    slide_v6_structure(prs, charts)
    slide_sim_compare(prs, charts)
    slide_staff_v6(prs, charts)
    slide_risk(prs, charts)
    slide_roadmap(prs, charts)
    slide_today(prs, charts)
    slide_propose(prs, charts)
    slide_end(prs, charts)

    tmp = os.path.join(tempfile.gettempdir(), "newmix_incentive_v6.pptx")
    prs.save(tmp)

    print("Drive 업로드...")
    drive = get_service("drive")
    file = drive.files().create(
        body={
            "name": "[초안v6] 매장 인센티브 체계 — 업계 최고 타겟 (2026.04.14 미팅)",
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
