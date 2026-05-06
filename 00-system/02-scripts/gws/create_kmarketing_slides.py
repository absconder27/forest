#!/usr/bin/env python3
"""
K-마케팅 전략 매니저 교육 프레젠테이션 생성 스크립트
Approach 1: Google Slides API
Approach 2 (fallback): Google Docs API
"""

import sys
sys.path.insert(0, '00-system/02-scripts/gws')
from gws_auth import authenticate
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError


def create_with_slides(creds):
    """Google Slides API로 프레젠테이션 생성"""
    service = build("slides", "v1", credentials=creds)

    # 프레젠테이션 생성
    presentation = service.presentations().create(
        body={"title": "외국인을 사로잡는 K-마케팅 | NEWMIX COFFEE 매니저 교육"}
    ).execute()
    pres_id = presentation["presentationId"]
    print(f"프레젠테이션 생성됨: {pres_id}")

    # 첫 번째 슬라이드(자동 생성된 타이틀 슬라이드) ID
    first_slide_id = presentation["slides"][0]["objectId"]

    # 모든 슬라이드 데이터 정의
    slides_data = get_slides_content()

    requests = []

    # 첫 번째 슬라이드(자동 생성)에 내용 삽입
    first_slide = slides_data[0]
    # 타이틀 placeholder 찾기
    for element in presentation["slides"][0]["pageElements"]:
        shape = element.get("shape", {})
        ph = shape.get("placeholder", {})
        if ph.get("type") == "CENTER_TITLE" or ph.get("type") == "TITLE":
            requests.append({
                "insertText": {
                    "objectId": element["objectId"],
                    "text": first_slide["title"]
                }
            })
            # 타이틀 폰트 크기 설정
            requests.append({
                "updateTextStyle": {
                    "objectId": element["objectId"],
                    "style": {
                        "fontSize": {"magnitude": 36, "unit": "PT"},
                        "bold": True
                    },
                    "textRange": {"type": "ALL"},
                    "fields": "fontSize,bold"
                }
            })
        elif ph.get("type") == "SUBTITLE":
            requests.append({
                "insertText": {
                    "objectId": element["objectId"],
                    "text": first_slide["body"]
                }
            })

    # 나머지 슬라이드 생성 (2번째~17번째)
    for i, slide in enumerate(slides_data[1:], start=1):
        slide_id = f"slide_{i}"
        title_id = f"title_{i}"
        body_id = f"body_{i}"

        # 슬라이드 추가
        requests.append({
            "createSlide": {
                "objectId": slide_id,
                "insertionIndex": i,
                "slideLayoutReference": {"predefinedLayout": "TITLE_AND_BODY"}
            }
        })

    # 먼저 슬라이드 생성 실행
    if requests:
        service.presentations().batchUpdate(
            presentationId=pres_id,
            body={"requests": requests}
        ).execute()

    # 생성된 슬라이드 정보 다시 가져오기
    presentation = service.presentations().get(presentationId=pres_id).execute()

    requests2 = []
    for i, slide_obj in enumerate(presentation["slides"]):
        if i == 0:
            continue  # 첫 슬라이드는 이미 처리
        if i >= len(slides_data):
            break

        slide = slides_data[i]
        for element in slide_obj["pageElements"]:
            shape = element.get("shape", {})
            ph = shape.get("placeholder", {})
            ph_type = ph.get("type", "")
            if ph_type == "TITLE":
                requests2.append({
                    "insertText": {
                        "objectId": element["objectId"],
                        "text": slide["title"]
                    }
                })
                requests2.append({
                    "updateTextStyle": {
                        "objectId": element["objectId"],
                        "style": {
                            "fontSize": {"magnitude": 24, "unit": "PT"},
                            "bold": True
                        },
                        "textRange": {"type": "ALL"},
                        "fields": "fontSize,bold"
                    }
                })
            elif ph_type == "BODY":
                requests2.append({
                    "insertText": {
                        "objectId": element["objectId"],
                        "text": slide["body"]
                    }
                })
                requests2.append({
                    "updateTextStyle": {
                        "objectId": element["objectId"],
                        "style": {
                            "fontSize": {"magnitude": 12, "unit": "PT"},
                        },
                        "textRange": {"type": "ALL"},
                        "fields": "fontSize"
                    }
                })

    if requests2:
        service.presentations().batchUpdate(
            presentationId=pres_id,
            body={"requests": requests2}
        ).execute()

    url = f"https://docs.google.com/presentation/d/{pres_id}/edit"
    print(f"\nSlides API로 프레젠테이션 생성 완료!")
    print(f"URL: {url}")
    return url


def create_with_docs(creds):
    """Google Docs API로 문서 생성 (fallback)"""
    service = build("docs", "v1", credentials=creds)

    doc = service.documents().create(
        body={"title": "[프레젠테이션] 외국인을 사로잡는 K-마케팅 | NEWMIX COFFEE 매니저 교육"}
    ).execute()
    doc_id = doc["documentId"]
    print(f"문서 생성됨: {doc_id}")

    slides_data = get_slides_content()

    # 전체 텍스트 먼저 구성
    full_text = ""
    style_requests = []

    for i, slide in enumerate(slides_data):
        if i > 0:
            full_text += "\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"

        slide_header = f"[Slide {i+1}] {slide['title']}"
        full_text += slide_header + "\n\n"
        full_text += slide["body"] + "\n"

    # 텍스트 삽입
    requests = [
        {
            "insertText": {
                "location": {"index": 1},
                "text": full_text
            }
        }
    ]

    # 각 슬라이드 제목을 HEADING_1로 스타일링
    current_idx = 1
    for i, slide in enumerate(slides_data):
        if i > 0:
            separator = "\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            current_idx += len(separator)

        slide_header = f"[Slide {i+1}] {slide['title']}"
        header_start = current_idx
        header_end = current_idx + len(slide_header)

        style_requests.append({
            "updateParagraphStyle": {
                "range": {"startIndex": header_start, "endIndex": header_end + 1},
                "paragraphStyle": {"namedStyleType": "HEADING_1"},
                "fields": "namedStyleType"
            }
        })

        current_idx += len(slide_header) + 2  # +2 for \n\n
        current_idx += len(slide["body"]) + 1  # +1 for \n

    all_requests = requests + style_requests

    service.documents().batchUpdate(
        documentId=doc_id,
        body={"requests": all_requests}
    ).execute()

    url = f"https://docs.google.com/document/d/{doc_id}/edit"
    print(f"\nDocs API로 문서 생성 완료!")
    print(f"URL: {url}")
    return url


def get_slides_content():
    """슬라이드 콘텐츠 데이터"""
    return [
        {
            "title": "한국다움을 재정의하다.\n외국인을 사로잡는 K-마케팅",
            "body": "NEWMIX COFFEE\n매장 매니저 교육 자료 | 2026년 4월"
        },
        {
            "title": "우리의 성과",
            "body": (
                "외국인 매출 비중 변화\n"
                "3% → 97%+\n\n"
                "- 성수점: 외국인 매출 99% (3월 4주차 기준)\n"
                "- 북촌점: 외국인 매출 95% (3월 4주차 기준)\n"
                "- 월 매출 2.5억원+ 달성"
            )
        },
        {
            "title": "최신 매출 현황 (2026년 3월)",
            "body": (
                "구분        | 1주차      | 2주차      | 3주차      | 4주차\n"
                "전체 매출  | 181.1백만 | 268.7백만 | 301.1백만 | 253.6백만\n"
                "오프라인   | 135.8백만 | 219.5백만 | 241백만   | 200.7백만\n"
                "온라인     | 12.4백만   | 20.3백만   | 15.1백만   | 11.2백만\n"
                "달성률     | 111%       | 143%       | 117%       | 118%"
            )
        },
        {
            "title": "외국인 국적별 매출 분석",
            "body": (
                "성수점 (3월 4주차):\n"
                "- 일본: 49% (전주비 -7%p)\n"
                "- 대만: 26% (전주비 +4%p)\n"
                "- 기타: 25%\n\n"
                "북촌점 (3월 4주차):\n"
                "- 일본: 44% (전주비 -15%p)\n"
                "- 대만: 29% (전주비 +5%p)\n"
                "- 기타: 27%\n\n"
                "트렌드: 일본 비중 하락, 대만 비중 상승 추세"
            )
        },
        {
            "title": "매장별 핵심 지표",
            "body": (
                "성수점:\n"
                "- 일평균 결제: 349건\n"
                "- 일평균 건단가: 50,359원\n"
                "- 위치: 성동구 연무장3길 3\n"
                "- 영업시간: 11:00-19:00\n\n"
                "북촌점:\n"
                "- 일평균 결제: 224건\n"
                "- 일평균 건단가: 49,735원\n"
                "- 위치: 종로구 창덕궁1길 40\n"
                "- 영업시간: 10:00-18:00"
            )
        },
        {
            "title": "NEW - 한남점 오픈",
            "body": (
                "2026년 4월 3일 오픈 예정\n\n"
                "뉴믹스 커피의 세 번째 매장\n"
                "한남동에서 새로운 고객을 만납니다"
            )
        },
        {
            "title": "브랜드 컨셉",
            "body": (
                "\"가장 한국다운 음료는 무엇일까?\"\n\n"
                "국내 최초 믹스커피 카페\n"
                "한국적인 아이템 + 한국적인 스타일 = 뉴믹스"
            )
        },
        {
            "title": "메시지 리포지셔닝",
            "body": (
                "Before: \"한국인의 소울이 담긴 믹스커피의 재탄생\"\n"
                "→ After: \"코리안 디저트 커피, 뉴믹스커피\"\n\n"
                "핵심: 내국인 감성 → 외국인이 이해할 수 있는 직관적 메시지로 전환"
            )
        },
        {
            "title": "브랜드 스토리",
            "body": (
                "한국인에게 믹스커피란?\n\n"
                "점심 식사 후, 자판기 앞에 모여 한 잔.\n"
                "그 일상 속 작은 행복을 세련되게 재해석한 것이 뉴믹스입니다."
            )
        },
        {
            "title": "해시태그 전략",
            "body": (
                "Before: #성수동카페 #믹스커피 #카페추천\n"
                "→ After: #한국기념품 #KoreanSouvenir #韓国土産 #韩国纪念品 #韓國紀念品\n\n"
                "포인트: 카페가 아닌 \"기념품/경험\" 카테고리로 포지셔닝"
            )
        },
        {
            "title": "타겟 전환",
            "body": (
                "\"누구에게 이야기할 것인가\"\n\n"
                "Before: 한국 MZ세대, 카페 탐방 좋아하는 내국인\n"
                "→ After: 한국 여행 중인 외국인 관광객 (특히 일본, 대만)"
            )
        },
        {
            "title": "고객 여정 이해",
            "body": (
                "\"우리 고객은 어디에서 뭘 하고 있을까?\"\n\n"
                "#동대문쇼핑 #한국여행 #성수쇼핑 #북촌한옥마을\n"
                "→ 여행의 즐거움 속에서 뉴믹스를 만나게 하기"
            )
        },
        {
            "title": "매니저가 알아야 할 것 - 고객 응대",
            "body": (
                "1. 주요 고객은 일본/대만 관광객 (전체의 70-80%)\n"
                "2. 기본 인사: いらっしゃいませ / 歡迎光臨\n"
                "3. 메뉴 추천: 시각적으로 매력적인 시그니처 메뉴 안내\n"
                "4. 포장 문화: 기념품으로 구매하는 경우가 많음 → 포장 퀄리티 중요\n"
                "5. 사진 촬영: SNS 공유가 핵심 마케팅 → 포토존 안내, 촬영 도움"
            )
        },
        {
            "title": "매니저가 알아야 할 것 - 운영 포인트",
            "body": (
                "1. 피크타임: 점심 이후 13:00-16:00 (관광객 동선 기준)\n"
                "2. 건단가 5만원 유지 전략: 세트메뉴/기념품 추가 구매 유도\n"
                "3. 리뷰 관리: Google Maps, TripAdvisor, 小紅書(샤오홍슈) 리뷰 중요\n"
                "4. 재고 관리: 주말/공휴일 관광 시즌 대비 기념품 재고 확보\n"
                "5. 외국인 결제: 해외 카드 결제 원활한지 항상 확인"
            )
        },
        {
            "title": "매니저가 알아야 할 것 - 브랜드 가치",
            "body": (
                "우리가 파는 것은 커피가 아니라 \"한국 경험\"입니다.\n\n"
                "- 공간: 한국적인 인테리어와 분위기\n"
                "- 제품: 한국 고유의 믹스커피 문화\n"
                "- 기념품: 한국 여행의 추억을 담아가는 아이템\n"
                "- 서비스: 따뜻한 한국식 환대"
            )
        },
        {
            "title": "핵심 KPI",
            "body": (
                "매니저가 관리해야 할 핵심 지표:\n\n"
                "1. 일평균 결제건수 (목표: 성수 350건+, 북촌 220건+)\n"
                "2. 건단가 (목표: 5만원 이상)\n"
                "3. 외국인 비중 (현재 95%+ 유지)\n"
                "4. Google Maps 평점 유지 (4.5+ 목표)\n"
                "5. 일 매출 목표 달성률"
            )
        },
        {
            "title": "감사합니다",
            "body": (
                "NEWMIX COFFEE\n\n"
                "\"여행을 더 즐겁게\""
            )
        },
    ]


def main():
    creds = authenticate()

    # Approach 1: Slides API
    print("=== Approach 1: Google Slides API 시도 ===")
    try:
        url = create_with_slides(creds)
        return
    except HttpError as e:
        print(f"Slides API 실패: {e}")
        print(f"\n=== Approach 2: Google Docs API로 대체 ===")
    except Exception as e:
        print(f"Slides API 실패 (예상치 못한 오류): {e}")
        print(f"\n=== Approach 2: Google Docs API로 대체 ===")

    # Approach 2: Docs API (fallback)
    try:
        url = create_with_docs(creds)
    except Exception as e:
        print(f"Docs API도 실패: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
