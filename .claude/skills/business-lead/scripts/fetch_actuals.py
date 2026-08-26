#!/usr/bin/env python3
"""
business-lead 스킬용 실적 조회 — 읽기 전용.

일간 시트(월별 탭)에서 월 누계 매출/목표/달성률을,
주간 시트('주간자료')에서 최근 주차 건단가·결제건수·성수 국적비율을 읽는다.

사용법:
    python3 fetch_actuals.py                # 이번 달
    python3 fetch_actuals.py --month 2026-07
    python3 fetch_actuals.py --no-weekly    # 일간만

설계 원칙 (weekly-report/config.py 와 동일):
    행·열을 하드코딩하지 않는다. 라벨로 탐색한다.
    시트에 행/열이 수시로 삽입되므로 고정 앵커는 반드시 깨진다.
"""

import argparse
import sys
from datetime import date
from pathlib import Path

GWS_DIR = Path(__file__).resolve().parents[4] / "00-system" / "02-scripts" / "gws"
sys.path.insert(0, str(GWS_DIR))

from gws_auth import get_service  # noqa: E402

DAILY_SHEET_ID = "1fIKnGyo2RwdcEdQVK-HDpev0UKpPjFShmcMLf6waNj0"
WEEKLY_SHEET_ID = "1CyFb9bI5HSdh76kNgHNEDYbi0ThrASU8gDSvWE9Y1P0"
WEEKLY_TAB = "주간자료"

# 일간 시트: C열 라벨 → 표시명. 월별 탭마다 행 번호가 달라 라벨로 찾는다.
DAILY_ROWS = [
    ("성수점 매출", "성수"),
    ("안국점 매출", "안국"),
    ("북촌점 매출", "안국"),
    ("한남점 매출", "한남"),
    ("네이버 매출", "네이버"),
    ("쿠팡 매출", "쿠팡"),
    ("컬리 매출", "컬리"),
    ("아마존 매출", "아마존"),  # 26년 8월 탭부터 추가된 행 — 이전 달엔 없다
    ("기타 매출", "기타"),
    ("월 누계 매출", "월 누계"),
]
# 월별 탭에 없을 수 있는 채널 — 없다고 경고하지 않는다
OPTIONAL = {"아마존"}

DAILY_TARGET_ROWS = [
    ("성수점 매출목표", "성수"),
    ("안국점 매출목표", "안국"),
    ("북촌점 매출목표", "안국"),
    ("한남점 매출목표", "한남"),
    ("네이버 매출목표", "네이버"),
    ("쿠팡 매출목표", "쿠팡"),
    ("컬리 매출목표", "컬리"),
    ("기타 매출목표", "기타"),
    ("월 누계 매출목표", "월 누계"),
]

# 주간 시트 블록: 122행 제목 셀로 블록 시작 열을 찾는다.
BLOCK_TITLES = {
    "성수": "성수 건단가/결제건수 지표",
    "안국": "북촌 건단가/결제건수 지표",
    "한남": "한남 건단가/결제건수 지표",
}
BLOCK_TITLE_ROW = 122
NAT_TITLE_ROW = 179


def month_tab(d: date) -> str:
    return f"{d.year % 100}년 {d.month}월"


def get_values(svc, sheet_id, rng):
    return (
        svc.spreadsheets()
        .values()
        .get(spreadsheetId=sheet_id, range=rng, valueRenderOption="FORMATTED_VALUE")
        .execute()
        .get("values", [])
    )


def cell(row, idx):
    return row[idx].strip() if idx < len(row) and row[idx] else ""


def fetch_daily(svc, target: date):
    tab = month_tab(target)
    rows = get_values(svc, DAILY_SHEET_ID, f"'{tab}'!A1:C60")

    # C열 라벨 → (달성률 A, 월누계 B)
    by_label = {}
    for row in rows:
        label = cell(row, 2)
        if label:
            by_label[label] = (cell(row, 0), cell(row, 1))

    print(f"\n{'='*60}")
    print(f"  일간 시트 — {tab} (단위: 백만원, VAT 제외)")
    print(f"{'='*60}")
    print(f"  {'채널':<10} {'누계실적':>10} {'월목표':>10} {'달성률':>10}")
    print(f"  {'-'*44}")
    # 달성률은 시트 A열 값을 그대로 인용한다 (누계실적/월목표 나눗셈이 아님 — 진도율 반영)

    targets = {}
    for label, name in DAILY_TARGET_ROWS:
        if label in by_label and name not in targets:
            targets[name] = by_label[label][1]

    seen = set()
    missing = []
    for label, name in DAILY_ROWS:
        if name in seen:
            continue
        if label not in by_label:
            if name not in OPTIONAL and name not in [n for _, n in DAILY_ROWS if _ in by_label]:
                missing.append(label)
            continue
        seen.add(name)
        rate, actual = by_label[label]
        if "%" not in rate:  # A열엔 '면세 & 팝업' 같은 메모가 섞여 있다
            rate = ""
        print(f"  {name:<10} {actual:>10} {targets.get(name, '-'):>10} {rate or '-':>10}")

    if missing:
        print(f"\n  [주의] 라벨을 못 찾음: {', '.join(missing)}")
        print("         시트 구조가 바뀌었을 수 있습니다.")

    # 진도율 (2·3행 상단)
    if len(rows) >= 3:
        prog = cell(rows[1], 1)
        label = cell(rows[2], 2)
        if prog:
            print(f"\n  {label or '진도율'}: {prog}")

    print("\n  [주의] '기타'에는 면세·팝업 GMV가 섞여 있다.")
    print("         '월 누계'를 보고용 확정 매출로 그대로 쓰지 말 것.")
    print("         직영 3개점 합계는 보고치와 일치하나, 총계는 채널 정의에 따라 달라진다.")


def find_block_col(header_row, title):
    for i, v in enumerate(header_row):
        if v and v.strip() == title:
            return i
    return None


def latest_week_col(header_row, start, end):
    """블록 [start, end) 안에서 주차 헤더가 채워진 마지막 열 = 최근 주차.

    라벨 열이 아니라 반드시 '날짜 헤더 행'으로 찾는다.
    데이터 행으로 찾으면 옆 블록의 라벨 열을 집는다.
    """
    last = None
    for i in range(start, min(end, len(header_row))):
        if header_row[i] and header_row[i].strip():
            last = i
    return last


def block_bounds(title_row, suffix):
    """제목 행에서 '{매장} {suffix}' 를 찾아 블록별 [시작, 끝) 을 만든다."""
    starts = {}
    for name in BLOCK_TITLES:
        label = "북촌" if name == "안국" else name
        c = find_block_col(title_row, f"{label} {suffix}")
        if c is not None:
            starts[name] = c
    if not starts:
        return {}
    order = sorted(starts.items(), key=lambda kv: kv[1])
    out = {}
    for i, (name, c) in enumerate(order):
        nxt = order[i + 1][1] if i + 1 < len(order) else len(title_row) + 400
        out[name] = (c, c + 1, nxt)  # (라벨열, 데이터시작, 다음블록)
    return out


def fetch_weekly(svc):
    rows = get_values(svc, WEEKLY_SHEET_ID, f"{WEEKLY_TAB}!A1:JZ201")

    def r(n):
        return rows[n - 1] if len(rows) >= n else []

    unit_blocks = block_bounds(r(BLOCK_TITLE_ROW), "건단가/결제건수 지표")
    if not unit_blocks:
        print("\n  [주의] 주간 시트 블록 제목을 찾지 못했습니다. 시트 구조 변경 가능성.")
        return

    print(f"\n{'='*60}")
    print("  주간 시트 — 최근 주차 건단가 / 결제건수")
    print(f"{'='*60}")

    for name, (c0, s0, e0) in unit_blocks.items():
        col = latest_week_col(r(BLOCK_TITLE_ROW), s0, e0)
        if col is None:
            print(f"  {name:<6} 데이터 없음")
            continue
        week = cell(r(BLOCK_TITLE_ROW + 1), col) or cell(r(BLOCK_TITLE_ROW), col)
        unit = cell(r(BLOCK_TITLE_ROW + 2), col)
        cnt = cell(r(BLOCK_TITLE_ROW + 3), col)
        print(f"  {name:<6} {week:<10} 건단가 {unit:>9}   일평균 결제수 {cnt:>6}")

    nat_blocks = block_bounds(r(NAT_TITLE_ROW), "국적별 지표")
    for name, (c0, s0, e0) in nat_blocks.items():
        col = latest_week_col(r(NAT_TITLE_ROW), s0, e0)
        if col is None:
            continue
        week = cell(r(NAT_TITLE_ROW + 1), col) or cell(r(NAT_TITLE_ROW), col)
        print(f"\n  {name} 국적별 비중 ({week})")
        for n in range(190, 196):
            label = cell(r(n), c0)
            val = cell(r(n), col)
            if label and val:
                print(f"    {label:<8} {val:>8}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--month", help="YYYY-MM (기본: 이번 달)")
    p.add_argument("--no-weekly", action="store_true", help="주간 시트 건너뛰기")
    args = p.parse_args()

    if args.month:
        y, m = args.month.split("-")
        target = date(int(y), int(m), 1)
    else:
        target = date.today()

    svc = get_service("sheets")
    fetch_daily(svc, target)
    if not args.no_weekly:
        fetch_weekly(svc)
    print()


if __name__ == "__main__":
    main()
