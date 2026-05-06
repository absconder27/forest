#!/usr/bin/env python3
"""
매장별 매출 기반 인센티브 재설계안 프레젠테이션 생성
"""

import sys
import os
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from googleapiclient.http import MediaFileUpload
from gws_auth import get_service


SLIDES_DATA = [
    {
        "layout": "title",
        "title": "매장별 매출 기반\n인센티브 재설계(안)",
        "subtitle": "NEWMIX COFFEE | 2026년 4월\n브랜드 디렉터 김규림",
    },
    {
        "layout": "content",
        "title": "배경과 문제의식",
        "body": (
            "■ 현재 구조\n"
            "• 전사 매출 풀(1.5~1.9%)을 직급별로 배분\n"
            "• 점장 40% / 책임 22.5%×2 / 선임 7.5%×2\n"
            "• Cap: 월급여 100% 초과 불가\n\n"
            "■ 문제\n"
            "• 매장 간 매출 격차가 개인 성과에 반영되지 않음\n"
            "• 고성과 매장 팀의 동기부여 약화\n"
            "• 저성과 매장도 전사 풀 혜택 → 책임 분산\n\n"
            "→ 매장별로 자기가 만든 매출을 자기가 가져가는 구조로 재설계"
        ),
    },
    {
        "layout": "content",
        "title": "재설계 원칙",
        "body": (
            "1. 매장별 분리 풀\n"
            "   매장 매출 × 요율 = 매장 인센티브 풀\n\n"
            "2. 직급별 배분은 기존 유지\n"
            "   점장 40% / 책임 각 22.5% / 선임 각 7.5%\n"
            "   (각 매장: 점장1 + 책임2 + 선임2 = 5명)\n\n"
            "3. Cap(월급 100%) 매장 단위로 적용\n\n"
            "4. 매출 인센티브는 기존 트랙 유지\n"
            "   → 정성 포상제는 별도 트랙으로 병행 설계"
        ),
    },
    {
        "layout": "content",
        "title": "시나리오 A — 고정 요율 1.7%",
        "body": (
            "매출 × 1.7% = 매장 풀\n\n"
            "■ 3월 실적 기반 (단위: 천원)\n"
            "매장        매출         풀        점장     책임     선임\n"
            "성수      331백만    5,627    2,251    1,266    422\n"
            "북촌*      29백만      497      199      112     37\n"
            "한남      미오픈         —        —        —      —\n"
            "* 북촌 3월 수치 검증 필요\n\n"
            "■ 4월 MTD 기준 월말 선형추정\n"
            "매장        추정매출    풀        점장     책임     선임\n"
            "성수      474백만    8,058    3,223    1,813    604\n"
            "북촌      240백만    4,080    1,632      918    306\n"
            "한남      125백만    2,120      848      477    159"
        ),
    },
    {
        "layout": "content",
        "title": "시나리오 B — 달성률 연동 요율",
        "body": (
            "■ 구간별 요율\n"
            "• 목표 100%+    → 1.9%\n"
            "• 목표 90~99%  → 1.7%\n"
            "• 목표 80~89%  → 1.5%\n"
            "• 목표 80% 미만 → 1.3%\n\n"
            "■ 4월 추정 적용 (단위: 천원)\n"
            "매장    달성률    요율     풀        점장     책임     선임\n"
            "성수    116%     1.9%   9,010    3,604    2,027    676\n"
            "북촌     89%     1.5%   3,600    1,440      810    270\n"
            "한남     83%     1.5%   1,870      748      421    140\n\n"
            "→ 목표 달성 매장에 집중 보상, 미달성 매장에 개선 동기 부여"
        ),
    },
    {
        "layout": "content",
        "title": "시나리오 비교",
        "body": (
            "■ A안 — 고정 요율 1.7%\n"
            "• 장점: 단순하고 예측 가능\n"
            "• 단점: 목표 달성 여부와 무관하게 매출만 반영\n\n"
            "■ B안 — 달성률 연동 요율\n"
            "• 장점: 목표 달성 인센티브 강화, 성과 차등 뚜렷\n"
            "• 단점: 목표 설정의 공정성이 핵심 변수\n"
            "        (신설점/리뉴얼점 보정 필요)\n\n"
            "■ 총 재원 비교 (4월 추정 기준)\n"
            "• A안: 약 14.3백만원\n"
            "• B안: 약 14.5백만원\n"
            "→ 재원 규모는 비슷, 배분 로직에서 차이"
        ),
    },
    {
        "layout": "content",
        "title": "남은 논의 포인트",
        "body": (
            "1. 요율 구조: A(고정) vs B(연동) 선택\n\n"
            "2. 한남점 오픈 초기 보정\n"
            "   • 오픈 1~3개월: 목표 달성률 ±15%p 완충?\n"
            "   • 또는 초기 최소 풀 보장?\n\n"
            "3. Cap(월급 100%) 매장별 적용 유지 여부\n"
            "   • 성수점 고성과 시 cap 도달 가능성\n\n"
            "4. 매출 데이터 신뢰성 확보\n"
            "   • 북촌 3월 수치 검증 필요\n"
            "   • 오프라인 탭 vs 메인 탭 정합성\n\n"
            "5. 시행 시점: 2026년 5월 or 6월부터?"
        ),
    },
    {
        "layout": "title",
        "title": "논의 부탁드립니다",
        "subtitle": "작성: 김규림 | 2026.04.14",
    },
]


BG_COLOR = RGBColor(0x1A, 0x1A, 0x2E)
TITLE_COLOR = RGBColor(0xFF, 0xFF, 0xFF)
BODY_COLOR = RGBColor(0xE0, 0xE0, 0xE0)
ACCENT_COLOR = RGBColor(0xFF, 0xB8, 0x47)
SUBTITLE_COLOR = RGBColor(0xBB, 0xBB, 0xBB)


def set_slide_bg(slide, color: RGBColor):
    background = slide.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_title_slide(prs: Presentation, data: dict):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, BG_COLOR)

    txBox = slide.shapes.add_textbox(Inches(0.8), Inches(2.0), Inches(8.4), Inches(2.5))
    tf = txBox.text_frame
    tf.word_wrap = True
    for i, line in enumerate(data["title"].split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = line
        p.font.size = Pt(36)
        p.font.bold = True
        p.font.color.rgb = TITLE_COLOR
        p.alignment = PP_ALIGN.CENTER

    if data.get("subtitle"):
        txBox2 = slide.shapes.add_textbox(Inches(0.8), Inches(4.8), Inches(8.4), Inches(1.5))
        tf2 = txBox2.text_frame
        tf2.word_wrap = True
        for i, line in enumerate(data["subtitle"].split("\n")):
            p2 = tf2.paragraphs[0] if i == 0 else tf2.add_paragraph()
            p2.text = line
            p2.font.size = Pt(18)
            p2.font.color.rgb = SUBTITLE_COLOR
            p2.alignment = PP_ALIGN.CENTER

    line_shape = slide.shapes.add_shape(1, Inches(3.5), Inches(1.7), Inches(3.0), Emu(36000))
    line_shape.fill.solid()
    line_shape.fill.fore_color.rgb = ACCENT_COLOR
    line_shape.line.fill.background()


def add_content_slide(prs: Presentation, data: dict):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, BG_COLOR)

    txBox = slide.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(8.4), Inches(0.9))
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = data["title"]
    p.font.size = Pt(28)
    p.font.bold = True
    p.font.color.rgb = ACCENT_COLOR
    p.alignment = PP_ALIGN.LEFT

    line_shape = slide.shapes.add_shape(1, Inches(0.8), Inches(1.35), Inches(1.5), Emu(27000))
    line_shape.fill.solid()
    line_shape.fill.fore_color.rgb = ACCENT_COLOR
    line_shape.line.fill.background()

    if data.get("body"):
        txBox2 = slide.shapes.add_textbox(Inches(0.8), Inches(1.6), Inches(8.4), Inches(5.6))
        tf2 = txBox2.text_frame
        tf2.word_wrap = True

        lines = data["body"].split("\n")
        for i, line in enumerate(lines):
            p = tf2.paragraphs[0] if i == 0 else tf2.add_paragraph()
            p.text = line
            p.font.size = Pt(14)
            p.font.color.rgb = BODY_COLOR
            p.space_after = Pt(3)

            if line.startswith("■") or line.startswith("→"):
                p.font.bold = True
                p.font.color.rgb = TITLE_COLOR


def create_presentation() -> str:
    prs = Presentation()
    prs.slide_width = Inches(10)
    prs.slide_height = Inches(7.5)

    for slide_data in SLIDES_DATA:
        if slide_data["layout"] == "title":
            add_title_slide(prs, slide_data)
        else:
            add_content_slide(prs, slide_data)

    tmp_path = os.path.join(tempfile.gettempdir(), "newmix_incentive_redesign.pptx")
    prs.save(tmp_path)
    print(f"PPTX 생성 완료: {tmp_path}")

    drive = get_service("drive")

    file_metadata = {
        "name": "[초안] 매장별 매출 기반 인센티브 재설계안 — 2026.04",
        "mimeType": "application/vnd.google-apps.presentation",
    }

    media = MediaFileUpload(
        tmp_path,
        mimetype="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        resumable=True,
    )

    file = drive.files().create(
        body=file_metadata,
        media_body=media,
        fields="id, webViewLink",
    ).execute()

    file_id = file.get("id")
    web_link = file.get("webViewLink")

    print(f"\nGoogle Slides 프레젠테이션 생성 완료!")
    print(f"File ID: {file_id}")
    print(f"URL: {web_link}")

    os.remove(tmp_path)

    return web_link


if __name__ == "__main__":
    url = create_presentation()
    print(f"\n최종 URL: {url}")
