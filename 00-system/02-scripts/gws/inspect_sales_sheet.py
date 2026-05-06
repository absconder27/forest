#!/usr/bin/env python3
"""
신규 매출 보고서 시트 구조 탐색기

사용법:
    python3 inspect_sales_sheet.py           # 모든 탭 이름 + gid 매핑
    python3 inspect_sales_sheet.py --tab "탭이름"  # 특정 탭의 첫 30행 출력
    python3 inspect_sales_sheet.py --gid 1271205018  # gid로 탭 찾아서 미리보기

목적: morning_routine.py 의 fetch_yesterday_store_logs() 구현 전,
      각 지점 월별 보고서 탭의 정확한 이름과 일지 행 구조 파악.
"""

import sys
import argparse
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).parent))
from gws_auth import get_service

SHEET_ID = "1Y3Rh0Vtr1LpDR6N_QqHmX2bxMJXmXsmygLPcCluYJq4"


def list_all_tabs():
    sheets = get_service("sheets")
    meta = sheets.spreadsheets().get(spreadsheetId=SHEET_ID).execute()

    print(f"📊 스프레드시트: {meta.get('properties', {}).get('title', '(unknown)')}")
    print(f"   ID: {SHEET_ID}")
    print(f"   탭 수: {len(meta.get('sheets', []))}")
    print()
    print(f"{'gid':<12} {'탭 이름':<40} {'행x열':<12} {'숨김':<6}")
    print("-" * 75)

    for s in meta.get("sheets", []):
        props = s.get("properties", {})
        gid = props.get("sheetId")
        title = props.get("title", "")
        grid = props.get("gridProperties", {})
        rows = grid.get("rowCount", 0)
        cols = grid.get("columnCount", 0)
        hidden = "YES" if props.get("hidden") else ""
        print(f"{gid!s:<12} {title:<40} {rows}x{cols:<8} {hidden}")


def preview_tab(tab_name: str, rows: int = 30):
    sheets = get_service("sheets")
    range_str = f"'{tab_name}'!A1:Z{rows}"
    try:
        data = sheets.spreadsheets().values().get(
            spreadsheetId=SHEET_ID,
            range=range_str,
            valueRenderOption="FORMATTED_VALUE",
        ).execute()
    except Exception as e:
        print(f"❌ 읽기 실패: {e}")
        return

    values = data.get("values", [])
    print(f"📋 탭 미리보기: {tab_name}")
    print(f"   범위: {range_str}")
    print(f"   읽은 행 수: {len(values)}")
    print()

    for idx, row in enumerate(values, start=1):
        cells = [str(c)[:25] for c in row[:15]]
        line = " | ".join(cells) if cells else "(빈 행)"
        print(f"  [{idx:>3}] {line}")


def find_tab_by_gid(target_gid: int) -> Optional[str]:
    sheets = get_service("sheets")
    meta = sheets.spreadsheets().get(spreadsheetId=SHEET_ID).execute()
    for s in meta.get("sheets", []):
        props = s.get("properties", {})
        if props.get("sheetId") == target_gid:
            return props.get("title")
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tab", help="탭 이름으로 미리보기")
    parser.add_argument("--gid", type=int, help="gid로 탭 찾아서 미리보기")
    parser.add_argument("--rows", type=int, default=30, help="미리보기 행 수")
    args = parser.parse_args()

    if args.gid is not None:
        tab = find_tab_by_gid(args.gid)
        if tab is None:
            print(f"❌ gid={args.gid} 인 탭을 찾을 수 없습니다.")
            sys.exit(1)
        print(f"🔍 gid={args.gid} → 탭 이름: '{tab}'")
        print()
        preview_tab(tab, args.rows)
    elif args.tab:
        preview_tab(args.tab, args.rows)
    else:
        list_all_tabs()


if __name__ == "__main__":
    main()
