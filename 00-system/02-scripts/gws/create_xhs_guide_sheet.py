#!/usr/bin/env python3
"""중국(샤오홍슈) 마케팅 에이전시 월간 가이드 시트를 신규 생성한다.

4개 탭(월간 가이드 / 브랜드 기본정보 / 키워드 뱅크 / 사진 가이드)을 만들고
헤더 + 샘플 행 + 서식(헤더 강조, 틀고정, 줄바꿈) + 방문지점 드롭다운을 적용한 뒤
생성된 스프레드시트 URL을 출력한다.

신규 생성 파일이므로 공유 파일 직접 수정 금지 규칙과 무관하다.

사용법:
    ./venv/bin/python3 create_xhs_guide_sheet.py
"""

import sys
from pathlib import Path

GWS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(GWS_DIR))
from gws_auth import get_service  # noqa: E402

SPREADSHEET_TITLE = "[뉴믹스] 샤오홍슈 월간 콘텐츠 가이드"

STORES = ["聖水店 (성수점)", "安国店 (안국점)", "漢南店 (한남점)"]

# (탭 제목, 헤더, 샘플 행들)
TABS = {
    "월간 가이드": {
        "headers": [
            "월", "캠페인/주제", "방문지점", "소구포인트", "필수 내용",
            "필수 사진 가이드", "필수 키워드", "금지사항(NG)", "톤앤매너",
            "산출물 수량", "비고",
        ],
        "rows": [
            [
                "2026-07", "여름 시그니처 음료", "聖水店 (성수점)",
                "・여름 한정 음료의 청량감\n・성수동 감성 카페 공간\n・한국 여행 필수 코스",
                "・여름 신메뉴 이름·맛 직접 언급\n・매장 위치(성수동) 명시\n・음료 첫 모금 리액션 포함",
                "외관 1컷 / 시그니처 음료 클로즈업 2컷 / 공간 1컷 / 인물+음료 1컷",
                "#新美 #首尔咖啡 #圣水洞 #韩国旅行 (뉴믹스/서울커피/성수동/한국여행)",
                "・가격 강조 금지\n・과장된 효능 표현 금지\n・경쟁 브랜드 비교 금지",
                "밝고 트렌디, 친구에게 추천하듯 자연스럽게",
                "노트 5개 / KOL 3명",
                "7월 1주차 전달",
            ],
        ],
    },
    "브랜드 기본정보": {
        "headers": ["항목", "내용(한국어)", "내용(中文/병기)", "비고"],
        "rows": [
            ["브랜드명", "뉴믹스", "新美 (Newmix)", ""],
            ["슬로건", "(슬로건 입력)", "", "공식 슬로건 확정 후 기입"],
            ["점포 - 성수점", "서울 성동구 연무장3길 3 / 매일 11:00~19:00", "聖水店 · 城东区 延武场3ギル 3", "연중무휴"],
            ["점포 - 안국점", "서울 종로구 창덕궁1길 40 / 매일 10:00~18:00", "安国店 · 钟路区 昌德宫1ギル 40", "구 북촌점, 연중무휴"],
            ["점포 - 한남점", "서울 용산구 이태원로54길 16-1 / 매일 11:00~20:00", "漢南店 · 龙山区 梨泰院路54ギル 16-1", "2026-04 오픈, 연중무휴"],
            ["시그니처 메뉴", "(대표 메뉴 입력)", "", "사진 가이드 기준 메뉴"],
            ["브랜드 톤", "미니멀, 감성적, 트렌디", "", ""],
            ["공통 금지표현", "가격 강조 / 과장 효능 / 경쟁사 비교 / 할인 어필", "", "전 콘텐츠 공통"],
        ],
    },
    "키워드 뱅크": {
        "headers": ["카테고리", "키워드(中文)", "한국어 의미", "우선순위"],
        "rows": [
            ["브랜드", "#新美", "뉴믹스", "필수"],
            ["브랜드", "#Newmix", "뉴믹스(영문)", "권장"],
            ["지역", "#首尔咖啡", "서울 커피", "필수"],
            ["지역", "#圣水洞", "성수동", "권장"],
            ["지역", "#汉南洞", "한남동", "권장"],
            ["메뉴", "#特调咖啡", "시그니처 커피", "권장"],
            ["메뉴", "#夏季限定", "여름 한정", "시즌"],
            ["감성·라이프", "#韩国旅行", "한국 여행", "필수"],
            ["감성·라이프", "#咖啡店打卡", "카페 인증샷", "권장"],
            ["시즌", "#夏日饮品", "여름 음료", "시즌"],
        ],
    },
    "사진 가이드": {
        "headers": ["컷 종류", "설명", "필수 여부", "좋은 예 / 피할 것"],
        "rows": [
            ["매장 외관", "간판·입구가 보이는 전경", "필수", "좋은 예: 자연광 / 피할 것: 흐린 야간 어두운 컷"],
            ["시그니처 음료 클로즈업", "음료 1잔을 정면·45도로 선명하게", "필수", "좋은 예: 로고 노출 / 피할 것: 흔들림·잔 절반만"],
            ["공간·인테리어", "매장 분위기가 드러나는 컷", "권장", "좋은 예: 좌석·창가 / 피할 것: 빈 테이블만"],
            ["패키지 디테일", "컵·로고·포장 디테일", "권장", "좋은 예: 로고 클로즈업 / 피할 것: 구겨진 포장"],
            ["인물+제품", "음료를 든 자연스러운 인물 컷", "권장", "좋은 예: 손·표정 자연스럽게 / 피할 것: 과한 연출"],
        ],
    },
}

HEADER_BG = {"red": 0.2, "green": 0.2, "blue": 0.2}
HEADER_FG = {"red": 1.0, "green": 1.0, "blue": 1.0}


def main() -> None:
    service = get_service("sheets")

    tab_names = list(TABS.keys())
    body = {
        "properties": {"title": SPREADSHEET_TITLE},
        "sheets": [{"properties": {"title": name}} for name in tab_names],
    }
    created = service.spreadsheets().create(
        body=body, fields="spreadsheetId,sheets(properties(sheetId,title))"
    ).execute()
    sid = created["spreadsheetId"]
    sheet_ids = {s["properties"]["title"]: s["properties"]["sheetId"] for s in created["sheets"]}

    # 1) 값 입력 (헤더 + 샘플)
    value_data = []
    for name, spec in TABS.items():
        values = [spec["headers"]] + spec["rows"]
        value_data.append({"range": f"'{name}'!A1", "values": values})
    service.spreadsheets().values().batchUpdate(
        spreadsheetId=sid,
        body={"valueInputOption": "USER_ENTERED", "data": value_data},
    ).execute()

    # 2) 서식 + 틀고정 + 드롭다운
    requests = []
    for name, spec in TABS.items():
        gid = sheet_ids[name]
        col_count = len(spec["headers"])

        # 헤더 서식
        requests.append({
            "repeatCell": {
                "range": {"sheetId": gid, "startRowIndex": 0, "endRowIndex": 1,
                          "startColumnIndex": 0, "endColumnIndex": col_count},
                "cell": {"userEnteredFormat": {
                    "backgroundColor": HEADER_BG,
                    "textFormat": {"foregroundColor": HEADER_FG, "bold": True},
                    "verticalAlignment": "MIDDLE",
                }},
                "fields": "userEnteredFormat(backgroundColor,textFormat,verticalAlignment)",
            }
        })
        # 틀고정 1행
        requests.append({
            "updateSheetProperties": {
                "properties": {"sheetId": gid, "gridProperties": {"frozenRowCount": 1}},
                "fields": "gridProperties.frozenRowCount",
            }
        })
        # 본문 줄바꿈(wrap) + 상단정렬
        requests.append({
            "repeatCell": {
                "range": {"sheetId": gid, "startRowIndex": 1,
                          "startColumnIndex": 0, "endColumnIndex": col_count},
                "cell": {"userEnteredFormat": {"wrapStrategy": "WRAP", "verticalAlignment": "TOP"}},
                "fields": "userEnteredFormat(wrapStrategy,verticalAlignment)",
            }
        })
        # 컬럼 폭 자동
        requests.append({
            "autoResizeDimensions": {
                "dimensions": {"sheetId": gid, "dimension": "COLUMNS",
                               "startIndex": 0, "endIndex": col_count}
            }
        })

    # 월간 가이드 탭의 "방문지점"(C열, index 2) 드롭다운
    guide_gid = sheet_ids["월간 가이드"]
    requests.append({
        "setDataValidation": {
            "range": {"sheetId": guide_gid, "startRowIndex": 1,
                      "startColumnIndex": 2, "endColumnIndex": 3},
            "rule": {
                "condition": {"type": "ONE_OF_LIST",
                              "values": [{"userEnteredValue": s} for s in STORES]},
                "showCustomUi": True, "strict": False,
            },
        }
    })

    service.spreadsheets().batchUpdate(spreadsheetId=sid, body={"requests": requests}).execute()

    url = f"https://docs.google.com/spreadsheets/d/{sid}/edit"
    print("생성 완료")
    print(f"제목: {SPREADSHEET_TITLE}")
    print(f"탭: {', '.join(tab_names)}")
    print(f"URL: {url}")


if __name__ == "__main__":
    main()
