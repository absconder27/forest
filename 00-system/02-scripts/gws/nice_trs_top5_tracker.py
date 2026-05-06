"""
NICE TRS 국적별 TOP 5 일간 트래커

매일 어제 날짜로 북촌/성수/한남 매장의 외국인 택스리펀드 국적 TOP 5를
Google 시트에 누적 수집하고, 대시보드/매장별/국적별 추이 탭을 자동 렌더링한다.

사용법:
    python3 nice_trs_top5_tracker.py --init          # 최초 1회: 시트 생성
    python3 nice_trs_top5_tracker.py                 # 어제 기준 수집 + 뷰 갱신 (cron)
    python3 nice_trs_top5_tracker.py --date 2026-04-18  # 특정 날짜 재수집
    python3 nice_trs_top5_tracker.py --rebuild       # master는 놔두고 뷰만 재생성

환경변수 (.env):
    NICE_TRS_ID, NICE_TRS_PW, NICE_TRS_SHEET_ID
"""

import argparse
import os
import sys
import re
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from gws_auth import get_service

LOGIN_URL = "https://storetrs.nicevan.co.kr/index.do"
STATS_URL = "https://storetrs.nicevan.co.kr/sales/statisticsByNation.do"

SHOPS = [
    ("18830", "북촌"),
    ("18831", "성수"),
    ("20080", "한남"),
]
STORE_NAMES = [s[1] for s in SHOPS]

SHEET_TITLE = "뉴믹스 택스리펀드 국적 TOP5 트래커"
VIEW_TABS = ["대시보드", "북촌", "성수", "한남", "국적별 추이"]
MASTER_HEADER = [
    "date", "store", "rank", "nation_code", "nation_name",
    "docs", "sales", "unit_price", "customers", "multi_buy", "pct",
]


# ─── 유틸 ────────────────────────────────────────────────────────────────

def log(msg: str):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)


def load_env():
    env_path = Path(__file__).resolve().parents[3] / ".env"
    env = {}
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip()
    return env


def parse_nation_cell(cell: str):
    m = re.match(r"^([A-Z]{3})\s*\((.+)\)\s*$", cell.strip())
    if m:
        return m.group(1), m.group(2)
    return cell.strip(), ""


# ─── 스크래핑 ────────────────────────────────────────────────────────────

def scrape_top5(user_id: str, password: str, target_date: str):
    from playwright.sync_api import sync_playwright

    date_slash = target_date.replace("-", "/")
    results = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()
        page.on("dialog", lambda d: d.accept())

        try:
            page.goto(LOGIN_URL, timeout=30000)
            page.wait_for_load_state("networkidle", timeout=15000)
            page.fill("#u_id", user_id)
            page.fill("#u_password", password)
            page.evaluate("login()")
            page.wait_for_url("**/mainDash.do", timeout=15000)
            log("login OK")

            page.goto(STATS_URL, timeout=30000)
            page.wait_for_load_state("networkidle", timeout=15000)

            for shop_no, shop_name in SHOPS:
                log(f"querying {shop_name} ({shop_no}) for {target_date}")
                page.evaluate(f"""() => {{
                    document.getElementById('fromLd').value = '{date_slash}';
                    document.getElementById('toLd').value = '{date_slash}';
                    document.getElementById('shopNo').value = '{shop_no}';
                }}""")
                page.get_by_text("조회", exact=True).first.click()
                page.wait_for_timeout(2500)
                try:
                    page.wait_for_load_state("networkidle", timeout=10000)
                except Exception:
                    pass

                tables = page.evaluate("""() => {
                    const out = [];
                    document.querySelectorAll('table').forEach(t => {
                        const rows = [];
                        t.querySelectorAll('tr').forEach(tr => {
                            const cells = Array.from(tr.querySelectorAll('th,td')).map(c => c.innerText.trim());
                            if (cells.length) rows.push(cells);
                        });
                        if (rows.length > 1) out.push(rows);
                    });
                    return out;
                }""")

                detail = None
                for tbl in tables:
                    if tbl and tbl[0] and tbl[0][0] == "순번":
                        detail = tbl
                        break

                if not detail or len(detail) < 2:
                    log(f"  WARN: no detail table for {shop_name}")
                    results[shop_name] = []
                    continue

                rows = []
                for row in detail[1:6]:
                    if row[0] == "합계" or not row[0].isdigit():
                        break
                    rank = int(row[0])
                    nation_code, nation_name = parse_nation_cell(row[1])
                    docs = int(row[2].replace(",", "")) if row[2] else 0
                    sales = int(row[3].replace(",", "")) if row[3] else 0
                    unit_price = int(row[4].replace(",", "")) if row[4] else 0
                    customers = int(row[5].replace(",", "")) if row[5] else 0
                    multi_buy = int(row[6].replace(",", "")) if row[6] else 0
                    pct = row[8].replace("%", "").strip() if len(row) > 8 else ""
                    pct_val = int(pct) if pct.isdigit() else 0
                    rows.append([
                        target_date, shop_name, rank, nation_code, nation_name,
                        docs, sales, unit_price, customers, multi_buy, pct_val,
                    ])

                log(f"  got {len(rows)} rows")
                results[shop_name] = rows
        finally:
            browser.close()

    return results


# ─── 시트 조작 ────────────────────────────────────────────────────────────

def ensure_tabs(sheets, sheet_id):
    """필요한 탭 생성, 구버전(latest/trend) 삭제"""
    meta = sheets.spreadsheets().get(spreadsheetId=sheet_id).execute()
    existing = {s["properties"]["title"]: s["properties"]["sheetId"] for s in meta["sheets"]}

    requests = []
    for old in ["latest", "trend"]:
        if old in existing:
            requests.append({"deleteSheet": {"sheetId": existing[old]}})

    for name in ["master"] + VIEW_TABS:
        if name not in existing:
            requests.append({"addSheet": {"properties": {"title": name}}})

    if requests:
        sheets.spreadsheets().batchUpdate(
            spreadsheetId=sheet_id, body={"requests": requests}
        ).execute()

    # 재조회 → id 맵 반환
    meta = sheets.spreadsheets().get(spreadsheetId=sheet_id).execute()
    return {s["properties"]["title"]: s["properties"]["sheetId"] for s in meta["sheets"]}


def fetch_master_rows(sheets, sheet_id):
    vals = sheets.spreadsheets().values().get(
        spreadsheetId=sheet_id, range="master!A:K"
    ).execute().get("values", [])
    if not vals or len(vals) < 2:
        return []
    rows = []
    for r in vals[1:]:
        r = r + [""] * (11 - len(r))
        try:
            rows.append({
                "date": r[0],
                "store": r[1],
                "rank": int(r[2]) if r[2] else 0,
                "nation_code": r[3],
                "nation_name": r[4],
                "docs": int(r[5]) if r[5] else 0,
                "sales": int(r[6]) if r[6] else 0,
                "unit_price": int(r[7]) if r[7] else 0,
                "customers": int(r[8]) if r[8] else 0,
                "multi_buy": int(r[9]) if r[9] else 0,
                "pct": int(r[10]) if r[10] else 0,
            })
        except (ValueError, IndexError):
            continue
    return rows


def append_master(sheets, sheet_id, new_rows):
    existing = sheets.spreadsheets().values().get(
        spreadsheetId=sheet_id, range="master!A:B"
    ).execute().get("values", [])
    already = {(r[0], r[1]) for r in existing[1:] if len(r) >= 2}

    to_append = [r for r in new_rows if (r[0], r[1]) not in already]
    if not to_append:
        log("no new rows (all present)")
        return 0

    sheets.spreadsheets().values().append(
        spreadsheetId=sheet_id,
        range="master!A:K",
        valueInputOption="USER_ENTERED",
        insertDataOption="INSERT_ROWS",
        body={"values": to_append},
    ).execute()
    log(f"appended {len(to_append)} rows to master")
    return len(to_append)


# ─── 뷰 렌더링 ────────────────────────────────────────────────────────────

def render_dashboard(rows):
    max_date = max(r["date"] for r in rows)
    max_dt = datetime.strptime(max_date, "%Y-%m-%d")
    prev_date = (max_dt - timedelta(days=1)).strftime("%Y-%m-%d")

    values = [
        [f"뉴믹스 택스리펀드 국적 TOP 5 대시보드"],
        [f"최근 데이터: {max_date}  |  자동 갱신: 매일 07:00"],
        [],
        ["📍 매장별 일매출 요약"],
        ["매장", "일매출 (원)", "발급건수", "객단가", "1위", "2위", "3위"],
    ]

    today_total = 0
    today_docs = 0
    for store in STORE_NAMES:
        today_rows = sorted(
            [r for r in rows if r["store"] == store and r["date"] == max_date],
            key=lambda x: x["rank"]
        )
        if not today_rows:
            values.append([store, 0, 0, 0, "-", "-", "-"])
            continue
        sales = sum(r["sales"] for r in today_rows)
        docs = sum(r["docs"] for r in today_rows)
        avg = sales // docs if docs else 0
        top3 = [f"{r['nation_name']} {r['sales']:,}" for r in today_rows[:3]]
        while len(top3) < 3:
            top3.append("-")
        values.append([store, sales, docs, avg, *top3])
        today_total += sales
        today_docs += docs
    values.append([
        "합계", today_total, today_docs,
        today_total // today_docs if today_docs else 0,
        "", "", "",
    ])

    values.append([])
    values.append(["🌏 국적별 최근 7일 매출 합계 (3매장 합산)"])
    values.append(["국적", "북촌", "성수", "한남", "합계", "매출 비중"])

    cutoff = (max_dt - timedelta(days=6)).strftime("%Y-%m-%d")
    recent = [r for r in rows if r["date"] >= cutoff]
    nation_store = {}
    for r in recent:
        n = r["nation_name"]
        if n not in nation_store:
            nation_store[n] = {s: 0 for s in STORE_NAMES}
        nation_store[n][r["store"]] += r["sales"]

    ranked = sorted(
        nation_store.items(), key=lambda x: -sum(x[1].values())
    )
    grand_total = sum(sum(v.values()) for _, v in ranked)
    for n, v in ranked[:10]:
        total = sum(v.values())
        pct = f"{total / grand_total * 100:.1f}%" if grand_total else "-"
        values.append([n, v["북촌"], v["성수"], v["한남"], total, pct])

    return values


def render_store(rows, store):
    store_rows = [r for r in rows if r["store"] == store]
    by_date = {}
    for r in store_rows:
        by_date.setdefault(r["date"], []).append(r)
    dates = sorted(by_date.keys(), reverse=True)

    values = [
        [f"📍 뉴믹스커피 {store}"],
        ["날짜별 국적 TOP 5 (최신 → 과거)"],
        [],
        ["날짜", "요일", "일매출 (원)", "1위", "2위", "3위", "4위", "5위"],
    ]
    weekday_kr = ["월", "화", "수", "목", "금", "토", "일"]

    for d in dates:
        day_rows = sorted(by_date[d], key=lambda x: x["rank"])
        day_sales = sum(r["sales"] for r in day_rows)
        wd = weekday_kr[datetime.strptime(d, "%Y-%m-%d").weekday()]
        top5 = []
        for r in day_rows[:5]:
            top5.append(f"{r['nation_name']}\n{r['sales']:,}")
        while len(top5) < 5:
            top5.append("-")
        values.append([d, wd, day_sales, *top5])

    return values


def render_nation_trend(rows):
    max_date = max(r["date"] for r in rows)
    max_dt = datetime.strptime(max_date, "%Y-%m-%d")
    cutoff = (max_dt - timedelta(days=13)).strftime("%Y-%m-%d")
    recent = [r for r in rows if r["date"] >= cutoff]

    data = {}
    nation_total = {}
    for r in recent:
        d, n = r["date"], r["nation_name"]
        data.setdefault(d, {}).setdefault(n, 0)
        data[d][n] += r["sales"]
        nation_total[n] = nation_total.get(n, 0) + r["sales"]

    top_nations = [n for n, _ in sorted(nation_total.items(), key=lambda x: -x[1])[:8]]
    dates = sorted(data.keys(), reverse=True)

    values = [
        ["🌏 국적별 매출 추이"],
        [f"최근 14일 · 상위 {len(top_nations)}개국 · 3매장 합계"],
        [],
        ["날짜", "요일", *top_nations, "기타", "합계"],
    ]
    weekday_kr = ["월", "화", "수", "목", "금", "토", "일"]

    for d in dates:
        wd = weekday_kr[datetime.strptime(d, "%Y-%m-%d").weekday()]
        row = [d, wd]
        daily_top = 0
        for n in top_nations:
            v = data[d].get(n, 0)
            row.append(v)
            daily_top += v
        full_total = sum(data[d].values())
        others = full_total - daily_top
        row.append(others)
        row.append(full_total)
        values.append(row)

    return values


def write_tab(sheets, sheet_id, tab, values):
    # 클리어 후 쓰기
    sheets.spreadsheets().values().clear(
        spreadsheetId=sheet_id, range=f"{tab}!A:Z"
    ).execute()
    if values:
        sheets.spreadsheets().values().update(
            spreadsheetId=sheet_id,
            range=f"{tab}!A1",
            valueInputOption="USER_ENTERED",
            body={"values": values},
        ).execute()


def apply_formats(sheets, sheet_id, tab_ids, dashboard_len, store_lens, nation_len):
    """각 탭에 포맷 일괄 적용"""
    GRAY = {"red": 0.92, "green": 0.92, "blue": 0.94}
    BLUE = {"red": 0.85, "green": 0.90, "blue": 0.98}
    YELLOW = {"red": 1.0, "green": 0.96, "blue": 0.80}

    requests = []

    # 공통: 모든 탭 A열 숨기기 (여백) — skip, 대신 row1 굵게
    def title_fmt(sid):
        return {"repeatCell": {
            "range": {"sheetId": sid, "startRowIndex": 0, "endRowIndex": 1},
            "cell": {"userEnteredFormat": {
                "textFormat": {"bold": True, "fontSize": 14},
            }},
            "fields": "userEnteredFormat.textFormat",
        }}

    def subtitle_fmt(sid):
        return {"repeatCell": {
            "range": {"sheetId": sid, "startRowIndex": 1, "endRowIndex": 2},
            "cell": {"userEnteredFormat": {
                "textFormat": {"italic": True, "foregroundColor": {"red": 0.4, "green": 0.4, "blue": 0.4}},
            }},
            "fields": "userEnteredFormat.textFormat",
        }}

    def header_fmt(sid, row, cols=10):
        return {"repeatCell": {
            "range": {
                "sheetId": sid,
                "startRowIndex": row, "endRowIndex": row + 1,
                "startColumnIndex": 0, "endColumnIndex": cols,
            },
            "cell": {"userEnteredFormat": {
                "textFormat": {"bold": True},
                "backgroundColor": GRAY,
                "horizontalAlignment": "CENTER",
                "verticalAlignment": "MIDDLE",
            }},
            "fields": "userEnteredFormat(textFormat,backgroundColor,horizontalAlignment,verticalAlignment)",
        }}

    def section_header_fmt(sid, row, cols=10):
        return {"repeatCell": {
            "range": {
                "sheetId": sid,
                "startRowIndex": row, "endRowIndex": row + 1,
                "startColumnIndex": 0, "endColumnIndex": cols,
            },
            "cell": {"userEnteredFormat": {
                "textFormat": {"bold": True, "fontSize": 11},
                "backgroundColor": BLUE,
            }},
            "fields": "userEnteredFormat(textFormat,backgroundColor)",
        }}

    def number_fmt(sid, row, end_row, start_col, end_col, pattern="#,##0"):
        return {"repeatCell": {
            "range": {
                "sheetId": sid,
                "startRowIndex": row, "endRowIndex": end_row,
                "startColumnIndex": start_col, "endColumnIndex": end_col,
            },
            "cell": {"userEnteredFormat": {"numberFormat": {"type": "NUMBER", "pattern": pattern}}},
            "fields": "userEnteredFormat.numberFormat",
        }}

    def wrap_fmt(sid, row, end_row, start_col, end_col):
        return {"repeatCell": {
            "range": {
                "sheetId": sid,
                "startRowIndex": row, "endRowIndex": end_row,
                "startColumnIndex": start_col, "endColumnIndex": end_col,
            },
            "cell": {"userEnteredFormat": {
                "wrapStrategy": "WRAP",
                "horizontalAlignment": "CENTER",
                "verticalAlignment": "MIDDLE",
            }},
            "fields": "userEnteredFormat(wrapStrategy,horizontalAlignment,verticalAlignment)",
        }}

    def autosize(sid, start, end):
        return {"autoResizeDimensions": {
            "dimensions": {"sheetId": sid, "dimension": "COLUMNS", "startIndex": start, "endIndex": end}
        }}

    def col_width(sid, start, end, width):
        return {"updateDimensionProperties": {
            "range": {"sheetId": sid, "dimension": "COLUMNS", "startIndex": start, "endIndex": end},
            "properties": {"pixelSize": width},
            "fields": "pixelSize",
        }}

    def row_height(sid, start, end, height):
        return {"updateDimensionProperties": {
            "range": {"sheetId": sid, "dimension": "ROWS", "startIndex": start, "endIndex": end},
            "properties": {"pixelSize": height},
            "fields": "pixelSize",
        }}

    def freeze_row(sid, count):
        return {"updateSheetProperties": {
            "properties": {"sheetId": sid, "gridProperties": {"frozenRowCount": count}},
            "fields": "gridProperties.frozenRowCount",
        }}

    # ── 대시보드
    d = tab_ids["대시보드"]
    requests += [
        title_fmt(d), subtitle_fmt(d),
        section_header_fmt(d, 3, cols=7),
        header_fmt(d, 4, cols=7),
        # 매장 요약 숫자 (B~D열, rows 5-8)
        number_fmt(d, 5, 9, 1, 4),
        # 합계 행 강조
        {"repeatCell": {
            "range": {"sheetId": d, "startRowIndex": 8, "endRowIndex": 9, "startColumnIndex": 0, "endColumnIndex": 7},
            "cell": {"userEnteredFormat": {
                "textFormat": {"bold": True},
                "backgroundColor": YELLOW,
            }},
            "fields": "userEnteredFormat(textFormat,backgroundColor)",
        }},
        section_header_fmt(d, 10, cols=6),
        header_fmt(d, 11, cols=6),
        number_fmt(d, 12, dashboard_len, 1, 5),
        autosize(d, 0, 7),
    ]

    # ── 매장별 탭
    for i, store in enumerate(STORE_NAMES):
        sid = tab_ids[store]
        ln = store_lens[i]
        requests += [
            title_fmt(sid), subtitle_fmt(sid),
            header_fmt(sid, 3, cols=8),
            freeze_row(sid, 4),
            # 일매출 (C열, row 4부터)
            number_fmt(sid, 4, ln, 2, 3),
            # TOP 5 셀 wrap (D~H열)
            wrap_fmt(sid, 4, ln, 3, 8),
            col_width(sid, 0, 1, 100),    # 날짜
            col_width(sid, 1, 2, 50),     # 요일
            col_width(sid, 2, 3, 100),    # 일매출
            col_width(sid, 3, 8, 110),    # TOP 1-5
            row_height(sid, 4, ln, 38),
        ]

    # ── 국적별 추이
    n = tab_ids["국적별 추이"]
    requests += [
        title_fmt(n), subtitle_fmt(n),
        header_fmt(n, 3, cols=12),
        freeze_row(n, 4),
        number_fmt(n, 4, nation_len, 2, 12),
        col_width(n, 0, 1, 100),
        col_width(n, 1, 2, 50),
        col_width(n, 2, 12, 85),
    ]

    if requests:
        sheets.spreadsheets().batchUpdate(
            spreadsheetId=sheet_id, body={"requests": requests}
        ).execute()


def rebuild_views(sheet_id):
    sheets = get_service("sheets")
    tab_ids = ensure_tabs(sheets, sheet_id)

    # master 탭에 헤더 없으면 주입
    master_vals = sheets.spreadsheets().values().get(
        spreadsheetId=sheet_id, range="master!A1:K1"
    ).execute().get("values", [])
    if not master_vals or master_vals[0] != MASTER_HEADER:
        sheets.spreadsheets().values().update(
            spreadsheetId=sheet_id, range="master!A1",
            valueInputOption="USER_ENTERED",
            body={"values": [MASTER_HEADER]},
        ).execute()

    rows = fetch_master_rows(sheets, sheet_id)
    if not rows:
        log("no data in master, skip view rebuild")
        return

    dashboard = render_dashboard(rows)
    store_views = {s: render_store(rows, s) for s in STORE_NAMES}
    nation = render_nation_trend(rows)

    write_tab(sheets, sheet_id, "대시보드", dashboard)
    for s in STORE_NAMES:
        write_tab(sheets, sheet_id, s, store_views[s])
    write_tab(sheets, sheet_id, "국적별 추이", nation)

    apply_formats(
        sheets, sheet_id, tab_ids,
        dashboard_len=len(dashboard),
        store_lens=[len(store_views[s]) for s in STORE_NAMES],
        nation_len=len(nation),
    )

    log("rebuilt views: 대시보드, 북촌, 성수, 한남, 국적별 추이")


def init_sheet():
    sheets = get_service("sheets")
    ss = sheets.spreadsheets().create(body={
        "properties": {"title": SHEET_TITLE},
        "sheets": [{"properties": {"title": "master"}}] +
                  [{"properties": {"title": t}} for t in VIEW_TABS],
    }).execute()
    sid = ss["spreadsheetId"]
    url = ss["spreadsheetUrl"]

    sheets.spreadsheets().values().update(
        spreadsheetId=sid, range="master!A1",
        valueInputOption="USER_ENTERED",
        body={"values": [MASTER_HEADER]},
    ).execute()

    log(f"created: {url}")
    log("")
    log("=== .env에 추가하세요 ===")
    log(f"NICE_TRS_SHEET_ID={sid}")
    log("========================")
    return sid


# ─── 메인 ─────────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--init", action="store_true", help="create new sheet")
    ap.add_argument("--rebuild", action="store_true", help="rebuild view tabs only")
    ap.add_argument("--date", help="target date YYYY-MM-DD (default: yesterday)")
    args = ap.parse_args()

    env = load_env()

    if args.init:
        init_sheet()
        return

    sheet_id = env.get("NICE_TRS_SHEET_ID") or os.environ.get("NICE_TRS_SHEET_ID")
    if not sheet_id:
        log("ERROR: NICE_TRS_SHEET_ID missing. Run --init first.")
        sys.exit(1)

    if args.rebuild:
        rebuild_views(sheet_id)
        return

    user_id = env.get("NICE_TRS_ID") or os.environ.get("NICE_TRS_ID")
    password = env.get("NICE_TRS_PW") or os.environ.get("NICE_TRS_PW")
    if not user_id or not password:
        log("ERROR: NICE_TRS_ID / NICE_TRS_PW missing in .env")
        sys.exit(1)

    target = args.date or (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    log(f"target date: {target}")

    try:
        results = scrape_top5(user_id, password, target)
    except Exception as e:
        log(f"ERROR: scrape failed: {e}")
        sys.exit(1)

    all_rows = []
    for shop_name in STORE_NAMES:
        all_rows.extend(results.get(shop_name, []))

    if not all_rows:
        log("WARN: no rows to append")
        sys.exit(1)

    sheets = get_service("sheets")
    try:
        append_master(sheets, sheet_id, all_rows)
    except Exception as e:
        log(f"ERROR: append failed: {e}")
        sys.exit(1)

    try:
        rebuild_views(sheet_id)
    except Exception as e:
        log(f"ERROR: rebuild failed: {e}")
        sys.exit(1)

    log("done.")


if __name__ == "__main__":
    main()
