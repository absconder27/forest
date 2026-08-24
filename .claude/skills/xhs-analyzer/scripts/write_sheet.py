#!/usr/bin/env python3
"""샤오홍슈 분석 결과를 구글 시트에 누적한다.

최초 1회 추적 스프레드시트를 생성(탭: 계정성과 / 노트·댓글)하고
이후에는 행을 append 한다. 스프레드시트 ID는 sheet_config.json에 저장.

사용법:
    # 행 추가 (JSON 파일 입력)
    python write_sheet.py --in rows.json
    # rows.json 형식: {"tab": "account"|"note", "rows": [[...], [...]]}

    # 시트 URL만 확인/생성
    python write_sheet.py --ensure

탭/헤더 정의는 아래 SHEETS 참고.
"""

import argparse
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
GWS_DIR = SCRIPT_DIR.parents[3] / "00-system" / "02-scripts" / "gws"
CONFIG_FILE = SCRIPT_DIR / "sheet_config.json"

sys.path.insert(0, str(GWS_DIR))
from gws_auth import get_service  # noqa: E402

SPREADSHEET_TITLE = "샤오홍슈 마케팅 분석 추적"

SHEETS = {
    "account": {
        "title": "계정성과",
        "headers": [
            "수집일", "URL", "계정명", "팔로워", "노트수",
            "평균 좋아요", "평균 저장", "평균 댓글", "대표노트 Top3(한국어)", "비고",
        ],
    },
    "note": {
        "title": "노트·댓글",
        "headers": [
            "수집일", "URL", "노트제목(중문)", "노트제목(한국어)",
            "좋아요", "저장", "댓글수", "조회수", "참여율",
            "긍정%", "부정%", "중립%", "주요 반응 키워드", "뉴믹스 언급", "한줄 요약",
        ],
    },
}


def load_config() -> dict:
    if CONFIG_FILE.exists():
        return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    return {}


def save_config(cfg: dict) -> None:
    CONFIG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")


def ensure_spreadsheet(service) -> str:
    """추적 스프레드시트를 생성하거나 기존 ID를 반환한다."""
    cfg = load_config()
    if cfg.get("spreadsheet_id"):
        return cfg["spreadsheet_id"]

    body = {
        "properties": {"title": SPREADSHEET_TITLE},
        "sheets": [
            {"properties": {"title": SHEETS["account"]["title"]}},
            {"properties": {"title": SHEETS["note"]["title"]}},
        ],
    }
    created = service.spreadsheets().create(body=body, fields="spreadsheetId").execute()
    sid = created["spreadsheetId"]

    # 헤더 입력
    data = []
    for key in ("account", "note"):
        tab = SHEETS[key]
        data.append({"range": f"{tab['title']}!A1", "values": [tab["headers"]]})
    service.spreadsheets().values().batchUpdate(
        spreadsheetId=sid,
        body={"valueInputOption": "RAW", "data": data},
    ).execute()

    cfg["spreadsheet_id"] = sid
    cfg["url"] = f"https://docs.google.com/spreadsheets/d/{sid}/edit"
    save_config(cfg)
    return sid


def append_rows(service, sid: str, tab_key: str, rows: list) -> None:
    tab = SHEETS[tab_key]["title"]
    service.spreadsheets().values().append(
        spreadsheetId=sid,
        range=f"{tab}!A1",
        valueInputOption="USER_ENTERED",
        insertDataOption="INSERT_ROWS",
        body={"values": rows},
    ).execute()


def main() -> None:
    parser = argparse.ArgumentParser(description="샤오홍슈 분석 결과 → 구글 시트")
    parser.add_argument("--in", dest="infile", help="행 JSON 파일 {tab, rows}")
    parser.add_argument("--ensure", action="store_true", help="스프레드시트 생성/URL 확인만")
    args = parser.parse_args()

    service = get_service("sheets")
    sid = ensure_spreadsheet(service)
    url = load_config().get("url")

    if args.ensure or not args.infile:
        print(f"스프레드시트 준비됨: {url}")
        return

    payload = json.loads(Path(args.infile).read_text(encoding="utf-8"))
    tab_key = payload["tab"]
    rows = payload["rows"]
    if tab_key not in SHEETS:
        sys.exit(f"알 수 없는 tab: {tab_key} (account/note 중 하나)")

    append_rows(service, sid, tab_key, rows)
    print(f"{len(rows)}행 추가 완료 → {SHEETS[tab_key]['title']} 탭")
    print(f"시트: {url}")


if __name__ == "__main__":
    main()
