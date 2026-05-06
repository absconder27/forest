#!/usr/bin/env python3
"""
아침 데일리 루틴 데이터 수집기

3개 섹션을 마크다운으로 출력:
1. calendar: 오늘 일정
2. mail: 어제 받은 메일 (회신 필요 분류는 스킬 본문에서 LLM이 수행)
3. stores: 매장 월별 보고서의 어제 일지 (성수점/북촌점/한남점)

Usage:
    python3 morning_routine.py --section all
    python3 morning_routine.py --section calendar
    python3 morning_routine.py --section mail --hours 24
    python3 morning_routine.py --section stores --date 2026-04-28
    python3 morning_routine.py --section all --save-daily-note --workspace-root /Users/forest/do-better-workspace
"""

import argparse
import sys
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List, Dict

SCRIPT_DIR = Path(__file__).parent
sys.path.insert(0, str(SCRIPT_DIR))

from gws_auth import get_service
from gws_daily_fetch import (
    fetch_calendar_events,
    GMAIL_EXCLUDE_SENDER_PATTERNS,
    GMAIL_EXCLUDE_DOMAINS,
    _parse_sender,
    _is_excluded_sender,
    _format_mail_date,
)

KST_OFFSET = "+09:00"
WEEKDAY_KO = ["월", "화", "수", "목", "금", "토", "일"]

# 매출 보고서 메인 시트 (각 지점 월별 보고서로의 hyperlink 모음 시트)
MAIN_SALES_SHEET_ID = "1Y3Rh0Vtr1LpDR6N_QqHmX2bxMJXmXsmygLPcCluYJq4"
MAIN_SALES_TAB = "2026"

# 메인 시트 내 지점별 월별 보고서 셀 위치 (가독성 위해 명시)
# 각 지점은 C열에 1월부터 한 행씩 차지 (1월=12행 시작 등). 동적 탐색이 안전.
STORE_SECTIONS = {
    "성수점": {"row_range": (12, 21)},   # 행 12~21 사이에서 hyperlink 검색
    "북촌점": {"row_range": (22, 31)},
    "한남점": {"row_range": (32, 41)},
}


# ============================================================
# Calendar
# ============================================================

def section_calendar(date_str: str) -> str:
    schedule_table, upcoming = fetch_calendar_events(date_str)
    target = datetime.strptime(date_str, "%Y-%m-%d")
    weekday = WEEKDAY_KO[target.weekday()]
    out = []
    out.append(f"## 1. 오늘 일정 ({date_str} {weekday})")
    out.append("")
    out.append("| 시간 | 일정 | 상태 |")
    out.append("|------|------|------|")
    out.append(schedule_table)
    out.append("")
    out.append("**향후 3일 예정**")
    out.append(upcoming)
    return "\n".join(out)


# ============================================================
# Mail (회신 필요 후보)
# ============================================================

def fetch_reply_candidate_mails(hours: int = 24, max_results: int = 30) -> List[Dict]:
    """어제 ~ 지금까지 받은 메일을 raw로 가져온다.

    - 자동 알림/그룹웨어는 제외
    - snippet 포함하여 회신 필요 여부 분류용 데이터 제공
    """
    service = get_service("gmail")
    days = max(1, hours // 24)
    query = f"newer_than:{days}d in:inbox -category:promotions -category:social"
    res = service.users().messages().list(
        userId="me", q=query, maxResults=max_results
    ).execute()
    messages = res.get("messages", [])

    out = []
    for m in messages:
        msg = service.users().messages().get(
            userId="me", id=m["id"], format="metadata",
            metadataHeaders=["From", "Subject", "Date", "To", "Cc"],
        ).execute()
        headers = {h["name"]: h["value"] for h in msg.get("payload", {}).get("headers", [])}
        from_raw = headers.get("From", "")
        subject = headers.get("Subject", "(제목 없음)")
        date_h = headers.get("Date", "")

        sender_name, sender_email = _parse_sender(from_raw)
        if _is_excluded_sender(sender_email):
            continue

        labels = msg.get("labelIds", [])
        is_important = "IMPORTANT" in labels
        is_starred = "STARRED" in labels
        is_unread = "UNREAD" in labels
        snippet = msg.get("snippet", "")
        # 본인이 보낸 메일은 제외
        if "SENT" in labels and "INBOX" not in labels:
            continue

        out.append({
            "id": m["id"],
            "from_name": sender_name,
            "from_email": sender_email,
            "subject": subject,
            "date_display": _format_mail_date(date_h),
            "important": is_important,
            "starred": is_starred,
            "unread": is_unread,
            "snippet": snippet[:240],
        })
    return out


def section_mail(hours: int = 24) -> str:
    mails = fetch_reply_candidate_mails(hours=hours)
    out = []
    out.append(f"## 2. 어제 받은 메일 ({len(mails)}건)")
    out.append("")
    if not mails:
        out.append("- (회신 필요할 만한 새 메일 없음)")
        return "\n".join(out)
    out.append("> 아래 raw 목록을 보고 Claude가 회신 필요 여부를 분류합니다.")
    out.append("")
    for i, m in enumerate(mails, start=1):
        flags = []
        if m["important"]:
            flags.append("중요")
        if m["starred"]:
            flags.append("스타")
        if m["unread"]:
            flags.append("읽지않음")
        flag_str = f" [{'/'.join(flags)}]" if flags else ""
        out.append(f"### {i}. {m['from_name']} <{m['from_email']}>{flag_str}")
        out.append(f"- 제목: {m['subject']}")
        out.append(f"- 시각: {m['date_display']}")
        out.append(f"- 미리보기: {m['snippet']}")
        out.append("")
    return "\n".join(out)


# ============================================================
# Stores (각 지점 월별 보고서 → 어제 일지)
# ============================================================

def _resolve_store_report_links(target_date: datetime) -> Dict[str, Dict]:
    """메인 시트의 hyperlink 메타데이터에서 지점별 해당 월 보고서 시트 ID를 동적 추출."""
    sheets = get_service("sheets")
    ranges = []
    for store, cfg in STORE_SECTIONS.items():
        rs, re_ = cfg["row_range"]
        ranges.append(f"'{MAIN_SALES_TAB}'!C{rs}:C{re_}")

    res = sheets.spreadsheets().get(
        spreadsheetId=MAIN_SALES_SHEET_ID,
        ranges=ranges,
        includeGridData=True,
        fields="sheets(data(rowData(values(formattedValue,hyperlink))))",
    ).execute()

    # 각 지점별 매핑: { '2026.04': sheet_id }
    store_links: Dict[str, Dict] = {s: {} for s in STORE_SECTIONS}
    sheet_data_blocks = res.get("sheets", [{}])[0].get("data", [])

    for store, block in zip(STORE_SECTIONS.keys(), sheet_data_blocks):
        for row in block.get("rowData", []):
            for cell in row.get("values", []):
                fv = cell.get("formattedValue", "")
                hl = cell.get("hyperlink")
                if not fv or not hl:
                    continue
                m = re.match(r"(\d{4}\.\d{2})", fv)
                if not m:
                    continue
                ym = m.group(1)
                # hyperlink: https://docs.google.com/spreadsheets/d/<ID>/edit?...
                sid_match = re.search(r"/spreadsheets/d/([^/]+)/", hl)
                if sid_match:
                    store_links[store][ym] = sid_match.group(1)

    target_ym = target_date.strftime("%Y.%m")
    out = {}
    for store, ym_map in store_links.items():
        sid = ym_map.get(target_ym)
        out[store] = {"sheet_id": sid, "ym": target_ym, "all_months": ym_map}
    return out


# '일매출' 탭의 헤더 컬럼명 → 의미 매핑 (지점마다 컬럼 순서가 다르므로 헤더로 식별)
HEADER_KEYWORDS = {
    "target": ["일 목표매출", "목표매출", "일목표"],
    "gross": ["총매출"],
    "net": ["실매출"],
    "tx_count": ["결제건수"],
    "avg_price": ["건단가"],
    "visitors": ["방문객수"],
    "conversion": ["구매전환율"],
    "by_country": ["국가별"],
    "log": ["일지"],
}


def _build_column_index(header_row: List[str]) -> Dict[str, int]:
    idx = {}
    for ci, name in enumerate(header_row):
        n = (name or "").strip()
        if not n:
            continue
        for key, kws in HEADER_KEYWORDS.items():
            if key in idx:
                continue
            if any(kw == n for kw in kws):
                idx[key] = ci
                break
    return idx


def _fetch_daily_log_row(sheet_id: str, target_date: datetime) -> Optional[Dict]:
    """월별 보고서 시트의 '일매출' 탭에서 target_date 행을 추출.

    헤더 위치 가정: 6행. 데이터 7행부터.
    컬럼 위치는 지점별로 다르므로 헤더 텍스트로 동적 매핑.
    """
    sheets = get_service("sheets")
    target_md = f"{target_date.month:02d}/{target_date.day:02d}"
    target_md_alt = f"{target_date.month}/{target_date.day}"

    try:
        data = sheets.spreadsheets().values().get(
            spreadsheetId=sheet_id,
            range="'일매출'!A6:T100",
            valueRenderOption="FORMATTED_VALUE",
        ).execute()
    except Exception as e:
        return {"error": f"읽기 실패: {e}"}

    values = data.get("values", [])
    if not values:
        return None
    header = values[0] if values else []
    col = _build_column_index(header)

    def get(row, key):
        if key not in col:
            return ""
        i = col[key]
        return row[i] if len(row) > i else ""

    for row in values[1:]:
        if not row:
            continue
        a = (row[0] if len(row) > 0 else "").strip()
        if a in (target_md, target_md_alt):
            return {
                "date": a,
                "weekday": row[1] if len(row) > 1 else "",
                "target": get(row, "target"),
                "gross": get(row, "gross"),
                "net": get(row, "net"),
                "tx_count": get(row, "tx_count"),
                "avg_price": get(row, "avg_price"),
                "visitors": get(row, "visitors"),
                "conversion": get(row, "conversion"),
                "by_country": get(row, "by_country"),
                "log": get(row, "log"),
                "header_map": col,
            }
    return None


def section_stores(target_date_str: str) -> str:
    target_date = datetime.strptime(target_date_str, "%Y-%m-%d")
    out = []
    weekday = WEEKDAY_KO[target_date.weekday()]
    out.append(f"## 3. 어제 매장 일지 ({target_date_str} {weekday})")
    out.append("")
    try:
        store_links = _resolve_store_report_links(target_date)
    except Exception as e:
        out.append(f"- ❌ 메인 시트 hyperlink 조회 실패: {e}")
        return "\n".join(out)

    for store, info in store_links.items():
        sid = info["sheet_id"]
        if not sid:
            out.append(f"### {store}")
            out.append(f"- ⚠️ {info['ym']} 보고서 링크를 찾을 수 없음 (등록된 월: {list(info['all_months'].keys()) or '없음'})")
            out.append("")
            continue

        log = _fetch_daily_log_row(sid, target_date)
        out.append(f"### {store}")
        if log is None:
            out.append(f"- ⚠️ '일매출' 탭에서 {target_date.month}/{target_date.day} 행을 찾지 못함")
            out.append(f"- 시트: https://docs.google.com/spreadsheets/d/{sid}")
            out.append("")
            continue
        if "error" in log:
            out.append(f"- ❌ {log['error']}")
            out.append("")
            continue

        out.append(f"- 매출: 총 {log['gross']} / 실 {log['net']} (목표 {log['target']})")
        out.append(f"- 결제건수: {log['tx_count']} / 건단가: {log['avg_price']}")
        if log.get("visitors"):
            out.append(f"- 방문객수: {log['visitors']} / 구매전환율: {log.get('conversion','')}")
        if log["by_country"]:
            out.append(f"- 국가별: {log['by_country']}")
        if log["log"]:
            out.append(f"- **일지**:")
            for line in str(log["log"]).split("\n"):
                line = line.strip()
                if line:
                    out.append(f"  > {line}")
        out.append(f"- 시트: https://docs.google.com/spreadsheets/d/{sid}")
        out.append("")

    return "\n".join(out)


# ============================================================
# Daily Note 저장
# ============================================================

MORNING_SECTION_HEADER = "## ☀️ 아침 루틴"


def save_to_daily_note(workspace_root: str, date_str: str, content: str) -> str:
    """Daily Note에 ☀️ 아침 루틴 섹션 추가/덮어쓰기."""
    ws = Path(workspace_root)
    target = datetime.strptime(date_str, "%Y-%m-%d")
    yyyy = target.strftime("%Y")
    mm = target.strftime("%m")
    note_dir = ws / "40-personal" / "41-daily" / f"{yyyy}-{mm}"
    note_dir.mkdir(parents=True, exist_ok=True)
    note_path = note_dir / f"{date_str}.md"

    now = datetime.now().strftime("%H:%M")
    section = f"\n\n{MORNING_SECTION_HEADER} ({now})\n\n{content}\n"

    existing = note_path.read_text(encoding="utf-8") if note_path.exists() else f"# Daily Note — {date_str}\n"

    # 기존 ☀️ 섹션이 있으면 덮어쓰기
    pattern = re.compile(
        rf"\n\n{re.escape(MORNING_SECTION_HEADER)}.*?(?=\n## |\Z)",
        re.DOTALL,
    )
    if pattern.search(existing):
        new_text = pattern.sub(section.rstrip(), existing)
    else:
        new_text = existing.rstrip() + section

    note_path.write_text(new_text, encoding="utf-8")
    return str(note_path)


# ============================================================
# Main
# ============================================================

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--section", choices=["all", "calendar", "mail", "stores"], default="all")
    parser.add_argument("--date", help="기준 날짜 (오늘) YYYY-MM-DD. 기본: 오늘")
    parser.add_argument("--yesterday", help="어제 날짜 YYYY-MM-DD. 기본: --date - 1일")
    parser.add_argument("--hours", type=int, default=24, help="메일 조회 시간 (기본 24)")
    parser.add_argument("--save-daily-note", action="store_true", help="Daily Note에 결과 추가")
    parser.add_argument("--workspace-root", default="/Users/forest/do-better-workspace")
    args = parser.parse_args()

    today = args.date or datetime.now().strftime("%Y-%m-%d")
    today_dt = datetime.strptime(today, "%Y-%m-%d")
    yesterday = args.yesterday or (today_dt - timedelta(days=1)).strftime("%Y-%m-%d")

    parts = []
    if args.section in ("all", "calendar"):
        parts.append(section_calendar(today))
    if args.section in ("all", "mail"):
        parts.append(section_mail(args.hours))
    if args.section in ("all", "stores"):
        parts.append(section_stores(yesterday))

    output = "\n\n---\n\n".join(parts)
    print(output)

    if args.save_daily_note:
        note_path = save_to_daily_note(args.workspace_root, today, output)
        print(f"\n📝 Daily Note 업데이트: {note_path}", file=sys.stderr)


if __name__ == "__main__":
    main()
