#!/usr/bin/env python3
"""특정 범위 미리보기 (디버깅용 임시)"""
import sys
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from gws_auth import get_service

SHEET_ID = "1Y3Rh0Vtr1LpDR6N_QqHmX2bxMJXmXsmygLPcCluYJq4"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("range", help="A1 표기법 범위 (예: '성수점!A30:Z80')")
    args = parser.parse_args()

    sheets = get_service("sheets")
    data = sheets.spreadsheets().values().get(
        spreadsheetId=SHEET_ID,
        range=args.range,
        valueRenderOption="FORMATTED_VALUE",
    ).execute()
    values = data.get("values", [])
    print(f"📋 범위: {args.range}")
    print(f"   읽은 행 수: {len(values)}")
    print()
    for idx, row in enumerate(values, start=1):
        cells = [str(c)[:30] for c in row[:20]]
        print(f"  [{idx:>3}] {' | '.join(cells) if cells else '(빈 행)'}")


if __name__ == "__main__":
    main()
