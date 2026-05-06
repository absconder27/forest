#!/usr/bin/env python3
"""
Google Slides 프레젠테이션 생성 스크립트

Google Docs 문서 내용을 기반으로 Google Slides 프레젠테이션을 생성합니다.
Slides API가 비활성화되어 있으므로, python-pptx로 PPTX를 생성한 후
Drive API를 통해 Google Slides로 변환 업로드합니다.
"""

import sys
import os
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from googleapiclient.http import MediaFileUpload
from gws_auth import get_service


# ── 슬라이드 데이터 정의 ──

SLIDES_DATA = [
    {
        "layout": "title",
        "title": "한국다움을 재정의하다.\n외국인을 사로잡는 K-마케팅",
        "subtitle": "NEWMIX COFFEE\n매장 매니저 교육 자료 | 2026년 4월",
    },
    {
        "layout": "content",
        "title": "우리의 성과",
        "body": (
            "외국인 매출 비중 변화\n3% → 97%+\n\n"
            "• 성수점: 외국인 매출 99% (3월 4주차 기준)\n"
            "• 북촌점: 외국인 매출 95% (3월 4주차 기준)\n"
            "• 월 매출 2.5억원+ 달성"
        ),
    },
    {
        "layout": "content",
        "title": "최신 매출 현황 (2026년 3월)",
        "body": (
            "구분        1주차      2주차      3주차      4주차\n"
            "전체 매출   181.1백만   268.7백만   301.1백만   253.6백만\n"
            "오프라인    135.8백만   219.5백만   241백만     200.7백만\n"
            "온라인      12.4백만    20.3백만    15.1백만    11.2백만\n"
            "달성률      111%       143%       117%       118%"
        ),
    },
    {
        "layout": "content",
        "title": "외국인 국적별 매출 분석",
        "body": (
            "■ 성수점 (3월 4주차)\n"
            "• 일본: 49% (전주비 -7%p)\n"
            "• 대만: 26% (전주비 +4%p)\n"
            "• 기타: 25%\n\n"
            "■ 북촌점 (3월 4주차)\n"
            "• 일본: 44% (전주비 -15%p)\n"
            "• 대만: 29% (전주비 +5%p)\n"
            "• 기타: 27%\n\n"
            "→ 트렌드: 일본 비중 하락, 대만 비중 상승 추세"
        ),
    },
    {
        "layout": "content",
        "title": "매장별 핵심 지표",
        "body": (
            "■ 성수점\n"
            "• 일평균 결제: 349건\n"
            "• 일평균 건단가: 50,359원\n"
            "• 위치: 성동구 연무장3길 3\n"
            "• 영업시간: 11:00-19:00\n\n"
            "■ 북촌점\n"
            "• 일평균 결제: 224건\n"
            "• 일평균 건단가: 49,735원\n"
            "• 위치: 종로구 창덕궁1길 40\n"
            "• 영업시간: 10:00-18:00"
        ),
    },
    {
        "layout": "content",
        "title": "NEW — 한남점 오픈",
        "body": (
            "2026년 4월 3일 오픈 예정\n"
            "뉴믹스의 세 번째 매장\n\n"
            "한남동 — 이태원과 인접한 외국인 밀집 지역\n"
            "새로운 관광객 동선 확보"
        ),
    },
    {
        "layout": "content",
        "title": "브랜드 컨셉",
        "body": (
            '"가장 한국다운 음료는 무엇일까?"\n\n'
            "국내 최초 믹스커피 카페\n"
            "한국적인 아이템 + 한국적인 스타일 = 뉴믹스\n\n"
            "한국인에게 믹스커피란?\n"
            "점심 식사 후, 자판기 앞에 모여 한 잔.\n"
            "그 일상 속 작은 행복을 세련되게 재해석한 것이 뉴믹스입니다."
        ),
    },
    {
        "layout": "content",
        "title": "메시지 리포지셔닝",
        "body": (
            'Before: "한국인의 소울이 담긴 믹스커피의 재탄생"\n\n'
            '→ After: "코리안 디저트 커피, 뉴믹스커피"\n\n'
            "핵심: 내국인 감성 → 외국인이 이해할 수 있는 직관적 메시지로 전환"
        ),
    },
    {
        "layout": "content",
        "title": "해시태그 전략",
        "body": (
            "Before:\n"
            "#성수동카페 #믹스커피 #카페추천\n\n"
            "→ After:\n"
            "#한국기념품 #KoreanSouvenir\n"
            "#韓国土産 #韩国纪念品 #韓國紀念品\n\n"
            '포인트: 카페가 아닌 "기념품/경험" 카테고리로 포지셔닝'
        ),
    },
    {
        "layout": "content",
        "title": "타겟 전환",
        "body": (
            '"누구에게 이야기할 것인가"\n\n'
            "Before: 한국 MZ세대, 카페 탐방 좋아하는 내국인\n\n"
            "→ After: 한국 여행 중인 외국인 관광객\n"
            "(특히 일본, 대만 — 전체 매출의 70-80%)"
        ),
    },
    {
        "layout": "content",
        "title": "고객 여정 이해",
        "body": (
            '"우리 고객은 어디에서 뭘 하고 있을까?"\n\n'
            "#동대문쇼핑 #한국여행 #성수쇼핑 #북촌한옥마을\n\n"
            "→ 여행의 즐거움 속에서 뉴믹스를 만나게 하기\n"
            '"여행을 더 즐겁게"'
        ),
    },
    {
        "layout": "content",
        "title": "매니저 필수 — 고객 응대",
        "body": (
            "1. 주요 고객은 일본/대만 관광객 (전체의 70-80%)\n"
            "2. 기본 인사: いらっしゃいませ / 歡迎光臨\n"
            "3. 메뉴 추천: 시각적으로 매력적인 시그니처 메뉴 안내\n"
            "4. 포장 문화: 기념품으로 구매하는 경우가 많음\n"
            "   → 포장 퀄리티 중요\n"
            "5. 사진 촬영: SNS 공유가 핵심 마케팅\n"
            "   → 포토존 안내, 촬영 도움"
        ),
    },
    {
        "layout": "content",
        "title": "매니저 필수 — 운영 포인트",
        "body": (
            "1. 피크타임: 점심 이후 13:00-16:00 (관광객 동선 기준)\n"
            "2. 건단가 5만원 유지 전략: 세트메뉴/기념품 추가 구매 유도\n"
            "3. 리뷰 관리: Google Maps, TripAdvisor, 小紅書 리뷰 중요\n"
            "4. 재고 관리: 주말/공휴일 관광 시즌 대비 기념품 재고 확보\n"
            "5. 외국인 결제: 해외 카드 결제 원활한지 항상 확인"
        ),
    },
    {
        "layout": "content",
        "title": "매니저 필수 — 브랜드 가치",
        "body": (
            '우리가 파는 것은 커피가 아니라 "한국 경험"입니다.\n\n'
            "• 공간: 한국적인 인테리어와 분위기\n"
            "• 제품: 한국 고유의 믹스커피 문화\n"
            "• 기념품: 한국 여행의 추억을 담아가는 아이템\n"
            "• 서비스: 따뜻한 한국식 환대"
        ),
    },
    {
        "layout": "content",
        "title": "핵심 KPI",
        "body": (
            "매니저가 관리해야 할 핵심 지표:\n\n"
            "1. 일평균 결제건수\n"
            "   목표: 성수 350건+, 북촌 220건+\n"
            "2. 건단가\n"
            "   목표: 5만원 이상\n"
            "3. 외국인 비중\n"
            "   현재 95%+ 유지\n"
            "4. Google Maps 평점\n"
            "   4.5+ 목표\n"
            "5. 일 매출 목표 달성률"
        ),
    },
    {
        "layout": "content",
        "title": "핵심 KPI — 3월 트렌드",
        "body": (
            "■ 3월 성수점 추이\n"
            "결제건수: 293 → 396 → 394 → 349건/일\n"
            "건단가: 46,724 → 49,552 → 54,520 → 50,359원\n\n"
            "■ 3월 북촌점 추이\n"
            "결제건수: 189 → 253 → 251 → 224건/일\n"
            "건단가: 46,256 → 46,502 → 51,731 → 49,735원\n\n"
            "3주차가 3월 최고 성과, 4주차 소폭 조정"
        ),
    },
    {
        "layout": "title",
        "title": "감사합니다",
        "subtitle": "NEWMIX COFFEE\n\"여행을 더 즐겁게\"",
    },
]

# ── 색상 정의 ──
BG_COLOR = RGBColor(0x1A, 0x1A, 0x2E)       # 짙은 네이비
TITLE_COLOR = RGBColor(0xFF, 0xFF, 0xFF)     # 흰색
BODY_COLOR = RGBColor(0xE0, 0xE0, 0xE0)     # 연한 회색
ACCENT_COLOR = RGBColor(0xFF, 0xB8, 0x47)    # 뉴믹스 골드
SUBTITLE_COLOR = RGBColor(0xBB, 0xBB, 0xBB) # 밝은 회색


def set_slide_bg(slide, color: RGBColor):
    """슬라이드 배경색 설정"""
    background = slide.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_title_slide(prs: Presentation, data: dict):
    """타이틀 슬라이드 추가"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # Blank layout
    set_slide_bg(slide, BG_COLOR)

    # 타이틀
    left = Inches(0.8)
    top = Inches(2.0)
    width = Inches(8.4)
    height = Inches(2.5)
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = data["title"]
    p.font.size = Pt(36)
    p.font.bold = True
    p.font.color.rgb = TITLE_COLOR
    p.alignment = PP_ALIGN.CENTER

    # 서브타이틀
    if data.get("subtitle"):
        top2 = Inches(4.8)
        height2 = Inches(1.5)
        txBox2 = slide.shapes.add_textbox(left, top2, width, height2)
        tf2 = txBox2.text_frame
        tf2.word_wrap = True
        p2 = tf2.paragraphs[0]
        p2.text = data["subtitle"]
        p2.font.size = Pt(18)
        p2.font.color.rgb = SUBTITLE_COLOR
        p2.alignment = PP_ALIGN.CENTER

    # 상단 악센트 라인
    from pptx.util import Emu
    line_shape = slide.shapes.add_shape(
        1,  # Rectangle
        Inches(3.5), Inches(1.7), Inches(3.0), Emu(36000)
    )
    line_shape.fill.solid()
    line_shape.fill.fore_color.rgb = ACCENT_COLOR
    line_shape.line.fill.background()


def add_content_slide(prs: Presentation, data: dict):
    """내용 슬라이드 추가"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # Blank layout
    set_slide_bg(slide, BG_COLOR)

    # 타이틀
    left = Inches(0.8)
    top = Inches(0.4)
    width = Inches(8.4)
    height = Inches(0.9)
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = data["title"]
    p.font.size = Pt(28)
    p.font.bold = True
    p.font.color.rgb = ACCENT_COLOR
    p.alignment = PP_ALIGN.LEFT

    # 타이틀 아래 악센트 라인
    line_shape = slide.shapes.add_shape(
        1,  # Rectangle
        Inches(0.8), Inches(1.35), Inches(1.5), Emu(27000)
    )
    line_shape.fill.solid()
    line_shape.fill.fore_color.rgb = ACCENT_COLOR
    line_shape.line.fill.background()

    # 본문
    if data.get("body"):
        top2 = Inches(1.6)
        height2 = Inches(5.2)
        txBox2 = slide.shapes.add_textbox(left, top2, width, height2)
        tf2 = txBox2.text_frame
        tf2.word_wrap = True

        lines = data["body"].split("\n")
        for i, line in enumerate(lines):
            if i == 0:
                p = tf2.paragraphs[0]
            else:
                p = tf2.add_paragraph()
            p.text = line
            p.font.size = Pt(16)
            p.font.color.rgb = BODY_COLOR
            p.space_after = Pt(4)

            # 강조 처리: ■ 로 시작하는 줄이나 → 로 시작하는 줄
            if line.startswith("■") or line.startswith("→"):
                p.font.bold = True
                p.font.color.rgb = TITLE_COLOR


def create_presentation() -> str:
    """PPTX 파일 생성 후 Google Drive에 업로드, 프레젠테이션 URL 반환"""

    # 1. PPTX 생성
    prs = Presentation()
    prs.slide_width = Inches(10)
    prs.slide_height = Inches(7.5)

    for slide_data in SLIDES_DATA:
        if slide_data["layout"] == "title":
            add_title_slide(prs, slide_data)
        else:
            add_content_slide(prs, slide_data)

    # 임시 파일로 저장
    tmp_path = os.path.join(tempfile.gettempdir(), "newmix_kmarketing_presentation.pptx")
    prs.save(tmp_path)
    print(f"PPTX 생성 완료: {tmp_path}")

    # 2. Drive API로 Google Slides로 변환 업로드
    drive = get_service("drive")

    file_metadata = {
        "name": "외국인을 사로잡는 K-마케팅 | NEWMIX COFFEE 매니저 교육",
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

    # 임시 파일 삭제
    os.remove(tmp_path)

    return web_link


if __name__ == "__main__":
    url = create_presentation()
    print(f"\n최종 URL: {url}")
