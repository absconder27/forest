"""
뉴믹스 일간 매출 보고서 자동 생성

데이터 소스:
1. [뉴믹스] 일간 보고 지표 템플릿 → 채널별 매출/목표 (Sheets API, 전체 정밀도)
2. (뉴마센) 데일리 국가별 매출 → 외국인 국적별 비중

사용법:
    python3 daily_sales_report.py                    # 어제 기준 리포트 생성
    python3 daily_sales_report.py --date 2026-03-15  # 특정 날짜 리포트
    python3 daily_sales_report.py --send-email       # 생성 + 이메일 발송
    python3 daily_sales_report.py --send-slack       # 생성 + 슬랙 발송
"""

import os
import sys
import json
import argparse
import base64
import urllib.request
import urllib.error
from typing import Optional
from pathlib import Path
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

sys.path.insert(0, str(Path(__file__).parent))
from gws_auth import get_service

# sheets_fetcher에서 국가별 매출만 임포트
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "dashboard"))
from sheets_fetcher import fetch_country_sales

DAILY_REPORT_ID = "1fIKnGyo2RwdcEdQVK-HDpev0UKpPjFShmcMLf6waNj0"
WEEKDAY_KR = ["월", "화", "수", "목", "금", "토", "일"]

# 매장 목록 (리포트 표시 순서) — (매장명, 오프라인 탭/국가별 키)
# 명동점 2026-09-17 오픈
STORES = [("성수점", "성수"), ("안국점", "안국"), ("한남점", "한남"), ("명동점", "명동")]
STORE_NAMES = [name for name, _ in STORES]

# Excel serial date epoch (1899-12-30)
EXCEL_EPOCH = datetime(1899, 12, 30)


def _serial_to_date(serial: int) -> datetime:
    """Excel serial number → datetime"""
    return EXCEL_EPOCH + timedelta(days=serial)


def _safe_float(val) -> float:
    """안전하게 float 변환"""
    if val is None or val == "" or isinstance(val, str):
        return 0.0
    try:
        return float(val)
    except (ValueError, TypeError):
        return 0.0


def _has_input_value(val) -> bool:
    """빈 셀은 미입력, 숫자 0은 입력된 값으로 취급합니다."""
    return val is not None and not (isinstance(val, str) and not val.strip())


def _has_date_value(dates: list, values: list, date_str: str) -> bool:
    """날짜 행에서 지정 날짜의 셀에 실제 값(0 포함)이 있는지 확인합니다."""
    for idx, value_date in enumerate(dates):
        if value_date == date_str:
            return idx < len(values) and _has_input_value(values[idx])
    return False


def _get_tab_name(target_date: datetime) -> str:
    """월별 탭 이름 생성 (예: '26년 3월')"""
    year_short = str(target_date.year)[2:]
    return f"{year_short}년 {target_date.month}월"


def _parse_store_dates(date_row: list, year: int) -> list:
    """오프라인 탭의 날짜 행 파싱.

    지원 포맷:
    - 텍스트 '02/14(토)' → '2026-02-14'
    - Excel serial number 46168 → '2026-05-26'
    """
    import re
    dates = []
    for val in date_row:
        if val is None or val == "":
            dates.append("")
            continue
        if isinstance(val, (int, float)) and val > 40000:
            dt = _serial_to_date(int(val))
            dates.append(dt.strftime("%Y-%m-%d"))
            continue
        if not isinstance(val, str):
            dates.append("")
            continue
        m = re.match(r"(\d{1,2})/(\d{1,2})", str(val))
        if m:
            month, day = int(m.group(1)), int(m.group(2))
            dates.append(datetime(year, month, day).strftime("%Y-%m-%d"))
        else:
            dates.append("")
    return dates


def fetch_store_detail(target_date: datetime) -> dict:
    """오프라인(매장별) 탭에서 일매출/건단가/결제건수를 가져옵니다.

    Returns:
        {
            "성수점": {
                "dates": [...], "건단가": [...], "결제건수": [...],
                "sales_dates": [...], "일매출": [...],
            },
            ...
        }
    """
    sheets = get_service("sheets")
    year = target_date.year
    result = {}

    for store_name in STORE_NAMES:
        tab = f"오프라인({store_name})"
        entry = {
            "dates": [], "건단가": [], "결제건수": [],
            "sales_dates": [], "일매출": [],
            "raw_건단가": [], "raw_결제건수": [], "raw_일매출": [],
        }

        # 일매출 섹션 (Row 22: 날짜, Row 23: 일매출)
        try:
            sales_data = sheets.spreadsheets().values().get(
                spreadsheetId=DAILY_REPORT_ID,
                range=f"'{tab}'!A22:BQ23",
                valueRenderOption="UNFORMATTED_VALUE",
            ).execute()
            sales_rows = sales_data.get("values", [])
            sales_date_row = sales_rows[0] if len(sales_rows) > 0 else []
            sales_row = sales_rows[1] if len(sales_rows) > 1 else []
            entry["sales_dates"] = _parse_store_dates(sales_date_row[2:], year)
            entry["raw_일매출"] = sales_row[2:]
            entry["일매출"] = [_safe_float(v) for v in sales_row[2:]]
        except Exception as e:
            print(f"[경고] {store_name} 일매출 조회 실패: {e}", file=sys.stderr)

        # 건단가/결제건수 섹션 (Row 52: 날짜, Row 53: 건단가, Row 54: 결제건수)
        try:
            data = sheets.spreadsheets().values().get(
                spreadsheetId=DAILY_REPORT_ID,
                range=f"'{tab}'!A52:BQ55",
                valueRenderOption="UNFORMATTED_VALUE",
            ).execute()
            rows = data.get("values", [])
            date_row = rows[0] if len(rows) > 0 else []
            price_row = rows[1] if len(rows) > 1 else []
            count_row = rows[2] if len(rows) > 2 else []
            entry["dates"] = _parse_store_dates(date_row[2:], year)
            entry["raw_건단가"] = price_row[2:]
            entry["raw_결제건수"] = count_row[2:]
            entry["건단가"] = [_safe_float(v) for v in price_row[2:]]
            entry["결제건수"] = [int(_safe_float(v)) for v in count_row[2:]]
        except Exception as e:
            print(f"[경고] {store_name} 건단가 조회 실패: {e}", file=sys.stderr)

        result[store_name] = entry

    return result


def fetch_integrated_online_sales(target_date: datetime) -> dict:
    """매출통합 탭의 '온라인 매출' 행에서 자사몰 포함 통합 일매출을 가져옵니다.

    메인 탭(26년 X월)의 네이버+쿠팡+컬리 합산은 자사몰 등이 빠지므로,
    경영진 보고용 정답은 매출통합 탭의 통합값을 사용합니다.

    Returns:
        {"today": 2.37965, "last_week": 2.33813}  # 단위: 백만원
    """
    sheets = get_service("sheets")
    year = target_date.year
    target_str = target_date.strftime("%Y-%m-%d")
    last_week_str = (target_date - timedelta(days=7)).strftime("%Y-%m-%d")

    try:
        data = sheets.spreadsheets().values().get(
            spreadsheetId=DAILY_REPORT_ID,
            range="'매출통합'!A22:CZ23",
            valueRenderOption="UNFORMATTED_VALUE",
        ).execute()
        rows = data.get("values", [])
        if len(rows) < 2:
            return {"today": None, "last_week": None}

        date_row = rows[0]
        online_row = rows[1]
        dates = _parse_store_dates(date_row[2:], year)
        sales = [_safe_float(v) for v in online_row[2:]]

        today_val = None
        lw_val = None
        for i, d in enumerate(dates):
            if d == target_str and i < len(sales):
                today_val = sales[i]
            if d == last_week_str and i < len(sales):
                lw_val = sales[i]

        return {
            "today": today_val,
            "last_week": lw_val,
            "dates": dates,
            "raw_sales": online_row[2:],
        }
    except Exception as e:
        print(f"[경고] 매출통합 온라인 매출 조회 실패: {e}", file=sys.stderr)
        return {"today": None, "last_week": None, "dates": [], "raw_sales": []}


def fetch_online_detail(target_date: datetime) -> dict:
    """온라인(네이버 스마트스토어) 탭에서 ROAS/광고비를 가져옵니다.

    Returns:
        {"dates": [...], "일매출": [...], "roas": [...], "광고비": [...]}
    """
    sheets = get_service("sheets")
    year = target_date.year

    try:
        data = sheets.spreadsheets().values().get(
            spreadsheetId=DAILY_REPORT_ID,
            range="'온라인 (네이버 스마트스토어)'!A25:BQ29",
            valueRenderOption="UNFORMATTED_VALUE",
        ).execute()
        rows = data.get("values", [])

        # Row 25: 날짜, Row 26: 일매출, Row 27: ROAS, Row 28: 광고비
        date_row = rows[0] if len(rows) > 0 else []
        sales_row = rows[1] if len(rows) > 1 else []
        roas_row = rows[2] if len(rows) > 2 else []
        ad_row = rows[3] if len(rows) > 3 else []

        dates = _parse_store_dates(date_row[2:], year)
        sales = [_safe_float(v) for v in sales_row[2:]]
        roas = [_safe_float(v) for v in roas_row[2:]]
        ads = [_safe_float(v) for v in ad_row[2:]]

        return {
            "dates": dates,
            "일매출": sales,
            "roas": roas,
            "광고비": ads,
            "raw_sales": sales_row[2:],
            "raw_roas": roas_row[2:],
            "raw_ad_spend": ad_row[2:],
        }
    except Exception as e:
        print(f"[경고] 온라인 ROAS 조회 실패: {e}", file=sys.stderr)
        return {
            "dates": [], "일매출": [], "roas": [], "광고비": [],
            "raw_sales": [], "raw_roas": [], "raw_ad_spend": [],
        }


def fetch_weather(target_date: datetime) -> Optional[str]:
    """케이웨더 과거날씨 API로 서울 날씨를 가져옵니다."""
    import urllib.request
    import json as json_mod
    import ssl

    SEOUL_AREACODE = "108"

    try:
        year = target_date.strftime("%Y")
        month = target_date.strftime("%m")
        day = target_date.strftime("%d")

        url = (
            f"https://weather.kweather.co.kr/weather/"
            f"legacy_weather/get_legacy_weather_list/{year}/{month}/{SEOUL_AREACODE}"
        )

        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE

        req = urllib.request.Request(url)
        resp = urllib.request.urlopen(req, timeout=10, context=ctx)
        data = json_mod.loads(resp.read().decode("utf-8"))

        target_day = f"{month}.{day}"
        for entry in data:
            if entry.get("date") == target_day:
                weather = entry.get("weather", "")
                max_temp = entry.get("maxTemp", "")
                min_temp = entry.get("minTemp", "")
                return f"{weather} (최고 {max_temp}° / 최저 {min_temp}°)"

        return None
    except Exception as e:
        print(f"[경고] 날씨 조회 실패: {e}", file=sys.stderr)
        return None


WEEKLY_REPORT_SHEET_ID = "1CyFb9bI5HSdh76kNgHNEDYbi0ThrASU8gDSvWE9Y1P0"
WEEKLY_REPORT_TAB = "주간자료"


def _parse_pct(value) -> "int | None":
    """'14%' / '14' → 14, 빈 값/문자 → None."""
    s = str(value).strip().replace("%", "")
    try:
        return int(round(float(s)))
    except ValueError:
        return None


def fetch_weekly_foreign_breakdown() -> dict:
    """주간 보고 지표 시트(주간자료 탭)에서 성수점 외국인 매출 비중을 가져옵니다.

    소스가 구글독스 → 구글시트([뉴믹스] 주간 보고 지표 템플릿)로 변경됨.
    새 시트는 '성수 국적별 지표'만 제공한다(안국/한남 없음).
    주차가 열로 누적되므로 가장 최근 주차의 일본/대만 비중과
    직전 주차 대비 증감(전주비)을 계산한다.

    Returns:
        {"성수": {"일본_pct": 14, "일본_diff": -8, "대만_pct": 6, "대만_diff": -2}, "안국": {}}
    """
    import re

    try:
        sheets = get_service("sheets")
        resp = sheets.spreadsheets().values().get(
            spreadsheetId=WEEKLY_REPORT_SHEET_ID,
            range=f"'{WEEKLY_REPORT_TAB}'!A179:IP200",
            valueRenderOption="FORMATTED_VALUE",
        ).execute()
        grid = resp.get("values", [])
        if not grid:
            return {"성수": {}, "안국": {}}

        # 주차(날짜) 헤더 행 = "성수 국적별 지표" 라벨이 있는 행
        date_re = re.compile(r"\d{1,2}/\d{1,2}")
        header = next(
            (row for row in grid if len(row) > 1 and "성수 국적별 지표" in str(row[1])),
            grid[0],
        )
        week_cols = [i for i, c in enumerate(header) if date_re.search(str(c))]

        def latest_prev(label: str):
            """라벨이 label 이고 값이 %인 행에서 (최신주, 직전주) 비중을 반환."""
            for row in grid:
                if len(row) <= 1 or str(row[1]).strip() != label:
                    continue
                vals = [
                    _parse_pct(row[i])
                    for i in week_cols
                    if i < len(row) and "%" in str(row[i]) and _parse_pct(row[i]) is not None
                ]
                if vals:
                    return vals[-1], (vals[-2] if len(vals) >= 2 else None)
            return None, None

        jp_pct, jp_prev = latest_prev("일본")
        tw_pct, tw_prev = latest_prev("대만")

        store = {}
        if jp_pct is not None:
            store["일본_pct"] = jp_pct
            store["일본_diff"] = (jp_pct - jp_prev) if jp_prev is not None else None
        if tw_pct is not None:
            store["대만_pct"] = tw_pct
            store["대만_diff"] = (tw_pct - tw_prev) if tw_prev is not None else None

        return {"성수": store, "안국": {}}
    except Exception as e:
        print(f"[경고] 주간보고 외국인 비중 조회 실패: {e}", file=sys.stderr)
        return {"성수": {}, "안국": {}}


def fetch_monthly_data_api(target_date: datetime) -> dict:
    """Sheets API로 UNFORMATTED_VALUE 데이터를 가져옵니다 (전체 정밀도).

    Returns:
        {
            "dates": ["2026-03-01", ...],
            "targets": {"성수점": [12.0, 10.0, ...], ...},
            "actuals": {"성수점": [16.0065, 8.1471, ...], ...},
            "monthly_targets": {"성수점": 440.0, ...},
        }
    """
    sheets = get_service("sheets")
    tab_name = _get_tab_name(target_date)

    # 해당 월 탭이 없으면 이전 월 탭에서 확장 범위로 조회 (월초 데이터가 이전 시트에 있는 경우)
    try:
        data = sheets.spreadsheets().values().get(
            spreadsheetId=DAILY_REPORT_ID,
            range=f"'{tab_name}'!A1:BZ30",
            valueRenderOption="UNFORMATTED_VALUE",
        ).execute()
    except Exception:
        prev_month = target_date.replace(day=1) - timedelta(days=1)
        tab_name = _get_tab_name(prev_month)
        data = sheets.spreadsheets().values().get(
            spreadsheetId=DAILY_REPORT_ID,
            range=f"'{tab_name}'!A1:BZ30",
            valueRenderOption="UNFORMATTED_VALUE",
        ).execute()
    rows = data.get("values", [])

    year = target_date.year

    # Row 5 (index 5): 날짜 행 — Excel serial numbers
    date_row = rows[5] if len(rows) > 5 else []
    dates = []
    for i in range(3, len(date_row)):
        val = date_row[i]
        if isinstance(val, (int, float)) and val > 40000:
            dt = _serial_to_date(int(val))
            dates.append(dt.strftime("%Y-%m-%d"))
        else:
            dates.append("")

    # 채널 행은 월마다 추가/삽입되므로(명동점 26.09, 아마존 26.08) C열 라벨로 찾습니다.
    # 목표 블록은 "OO 매출목표", 실적 블록은 "OO 매출" — '월 누계'는 제외.
    channel_rows_target = {}
    channel_rows_actual = {}
    for idx, row in enumerate(rows):
        label = str(row[2]).strip() if len(row) > 2 and row[2] else ""
        if not label or "누계" in label:
            continue
        if label.endswith("매출목표"):
            channel_rows_target[idx] = label[: -len("매출목표")].strip()
        elif label.endswith("매출"):
            channel_rows_actual[idx] = label[: -len("매출")].strip()

    # 실적은 입력됐는데 날짜 헤더 셀만 비어 있는 후행 열 보정 (마지막 날짜에서 하루씩 이어붙임)
    actual_lens = [len(rows[i]) for i in channel_rows_actual if i < len(rows)]
    max_len = max([len(date_row)] + actual_lens)
    dates += [""] * max(0, max_len - 3 - len(dates))
    last_dt = None
    for i, d in enumerate(dates):
        if d:
            last_dt = datetime.strptime(d, "%Y-%m-%d")
            continue
        if last_dt is None:
            continue
        has_value = any(
            len(rows[r]) > i + 3 and _safe_float(rows[r][i + 3])
            for r in channel_rows_actual
            if r < len(rows)
        )
        if not has_value:
            break
        last_dt += timedelta(days=1)
        dates[i] = last_dt.strftime("%Y-%m-%d")

    targets = {}
    monthly_targets = {}
    for row_idx, channel in channel_rows_target.items():
        if row_idx >= len(rows):
            continue
        row = rows[row_idx]
        monthly_targets[channel] = _safe_float(row[1]) if len(row) > 1 else 0
        vals = [_safe_float(row[i + 3]) if i + 3 < len(row) else 0 for i in range(len(dates))]
        targets[channel] = vals

    actuals = {}
    actuals_raw = {}
    for row_idx, channel in channel_rows_actual.items():
        if row_idx >= len(rows):
            continue
        row = rows[row_idx]
        raw_vals = [row[i + 3] if i + 3 < len(row) else None for i in range(len(dates))]
        actuals_raw[channel] = raw_vals
        actuals[channel] = [_safe_float(v) for v in raw_vals]

    return {
        "dates": dates,
        "targets": targets,
        "actuals": actuals,
        "actuals_raw": actuals_raw,
        "monthly_targets": monthly_targets,
        "tab_name": tab_name,
    }


def compute_report(target_date: datetime) -> dict:
    """리포트에 필요한 모든 데이터를 계산합니다."""
    date_str = target_date.strftime("%Y-%m-%d")
    weekday = WEEKDAY_KR[target_date.weekday()]
    last_week = target_date - timedelta(days=7)
    last_week_str = last_week.strftime("%Y-%m-%d")

    # 1. 월별 채널 데이터 (Sheets API, 전체 정밀도)
    monthly = fetch_monthly_data_api(target_date)
    dates = monthly["dates"]

    # 날짜 인덱스 찾기
    day_idx = None
    for i, d in enumerate(dates):
        if d == date_str:
            day_idx = i
            break

    if day_idx is None:
        raise ValueError(f"{date_str} 데이터를 찾을 수 없습니다. 시트에 해당 날짜가 없습니다.")

    missing_inputs = []
    for channel, raw_values in monthly.get("actuals_raw", {}).items():
        if day_idx >= len(raw_values) or not _has_input_value(raw_values[day_idx]):
            missing_inputs.append(f"{channel} 매출")

    # 전주 같은 요일 인덱스
    last_week_idx = None
    for i, d in enumerate(dates):
        if d == last_week_str:
            last_week_idx = i
            break

    # 2. 채널별 당일 매출 & 전주비 (매장 + 시트에서 발견된 나머지 채널)
    channels = STORE_NAMES + [
        ch for ch in monthly["actuals"] if ch not in STORE_NAMES
    ]
    channel_data = {}

    for ch in channels:
        actuals_list = monthly["actuals"].get(ch, [])
        targets_list = monthly["targets"].get(ch, [])

        today_sales = actuals_list[day_idx] if day_idx < len(actuals_list) else 0
        today_target = targets_list[day_idx] if day_idx < len(targets_list) else 0

        last_week_sales = None
        if last_week_idx is not None:
            last_week_sales = actuals_list[last_week_idx] if last_week_idx < len(actuals_list) else 0

        # MTD 누적
        mtd_actual = sum(actuals_list[:day_idx + 1])
        mtd_target = sum(targets_list[:day_idx + 1])
        monthly_target = monthly["monthly_targets"].get(ch, 0)

        channel_data[ch] = {
            "sales": today_sales,
            "target": today_target,
            "last_week_sales": last_week_sales,
            "mtd_actual": mtd_actual,
            "mtd_target": mtd_target,
            "monthly_target": monthly_target,
        }

    # 3. 오프라인 탭에서 일매출/건단가/결제건수 읽기
    # 매장 매출은 26년 X월 메인 탭보다 오프라인 탭의 일매출 행이
    # 더 먼저 채워지므로 여기 값으로 덮어씁니다 (MTD 누계는 메인 탭 유지).
    store_detail = fetch_store_detail(target_date)
    for store_name in STORE_NAMES:
        detail = store_detail.get(store_name, {})
        if not _has_date_value(
            detail.get("sales_dates", []), detail.get("raw_일매출", []), date_str
        ):
            missing_inputs.append(f"{store_name} 일매출")
        if not _has_date_value(
            detail.get("dates", []), detail.get("raw_건단가", []), date_str
        ):
            missing_inputs.append(f"{store_name} 건단가")
        if not _has_date_value(
            detail.get("dates", []), detail.get("raw_결제건수", []), date_str
        ):
            missing_inputs.append(f"{store_name} 결제건수")
        detail_dates = detail.get("dates", [])
        prices = detail.get("건단가", [])
        counts = detail.get("결제건수", [])
        sales_dates = detail.get("sales_dates", [])
        sales_list = detail.get("일매출", [])

        # 오프라인 탭 일매출로 당일/전주 매출 덮어쓰기
        sales_idx = None
        for i, d in enumerate(sales_dates):
            if d == date_str:
                sales_idx = i
                break
        if sales_idx is not None and sales_idx < len(sales_list):
            channel_data[store_name]["sales"] = sales_list[sales_idx]

        lw_sales_idx = None
        for i, d in enumerate(sales_dates):
            if d == last_week_str:
                lw_sales_idx = i
                break
        if lw_sales_idx is not None and lw_sales_idx < len(sales_list):
            channel_data[store_name]["last_week_sales"] = sales_list[lw_sales_idx]

        # 해당 날짜 인덱스 찾기 (건단가/결제건수)
        detail_idx = None
        for i, d in enumerate(detail_dates):
            if d == date_str:
                detail_idx = i
                break

        lw_detail_idx = None
        for i, d in enumerate(detail_dates):
            if d == last_week_str:
                lw_detail_idx = i
                break

        if detail_idx is not None:
            channel_data[store_name]["건단가"] = round(prices[detail_idx]) if detail_idx < len(prices) else None
            channel_data[store_name]["결제건수"] = counts[detail_idx] if detail_idx < len(counts) else None
        else:
            channel_data[store_name]["건단가"] = None
            channel_data[store_name]["결제건수"] = None

        if lw_detail_idx is not None:
            channel_data[store_name]["건단가_전주"] = round(prices[lw_detail_idx]) if lw_detail_idx < len(prices) else None
            channel_data[store_name]["결제건수_전주"] = counts[lw_detail_idx] if lw_detail_idx < len(counts) else None
        else:
            channel_data[store_name]["건단가_전주"] = None
            channel_data[store_name]["결제건수_전주"] = None

    # 4. 면세점 (라벨에 '면세' 포함된 채널 행 USD 합산 + '면세 매출 총계' KRW 백만)
    duty_free_usd = None
    duty_free_krw = None
    duty_free_channels = []
    try:
        sheets_svc = get_service("sheets")
        df_data = sheets_svc.spreadsheets().values().get(
            spreadsheetId=DAILY_REPORT_ID,
            range=f"'{monthly.get('tab_name') or _get_tab_name(target_date)}'!A25:BZ45",
            valueRenderOption="UNFORMATTED_VALUE",
        ).execute()
        df_rows = df_data.get("values", [])
        duty_free_rows = []
        if day_idx is not None:
            col = day_idx + 3
            usd_sum = 0.0
            for row in df_rows:
                if len(row) <= 2 or not row[2]:
                    continue
                label = str(row[2])
                if "면세" not in label or "사입" in label:
                    continue
                duty_free_rows.append((label, row[col] if col < len(row) else None))
                val = _safe_float(row[col]) if col < len(row) and row[col] != "" else 0
                if "총계" in label:
                    if val:
                        duty_free_krw = round(val, 1)
                elif val:
                    usd_sum += val
                    name = label.replace("면세", "").replace("(", "").replace(")", "")
                    duty_free_channels.append(" ".join(name.split()))
            if usd_sum > 0:
                duty_free_usd = int(round(usd_sum))
        if not duty_free_rows:
            missing_inputs.append("면세 매출 데이터")
        else:
            for label, value in duty_free_rows:
                if not _has_input_value(value):
                    missing_inputs.append(label)
    except Exception as e:
        print(f"[경고] 면세 조회 실패: {e}", file=sys.stderr)
        missing_inputs.append("면세 매출 데이터 조회")

    # 5. 국가별 매출 비중 (서원님 주간보고 구글독스에서 직접 가져옴)
    country_data = fetch_weekly_foreign_breakdown()
    last_week_country = {}

    # 5. ROAS (온라인 탭)
    online_detail = fetch_online_detail(target_date)
    online_dates = online_detail.get("dates", [])
    roas_list = online_detail.get("roas", [])
    for label, key in [
        ("네이버 스마트스토어 일매출", "raw_sales"),
        ("네이버 스마트스토어 ROAS", "raw_roas"),
        ("네이버 스마트스토어 광고비", "raw_ad_spend"),
    ]:
        if not _has_date_value(online_dates, online_detail.get(key, []), date_str):
            missing_inputs.append(label)

    roas_idx = None
    for i, d in enumerate(online_dates):
        if d == date_str:
            roas_idx = i
            break

    roas_value = None
    if roas_idx is not None and roas_idx < len(roas_list):
        roas_value = roas_list[roas_idx]

    # 5-1. 통합 온라인 매출 (매출통합 탭, 자사몰 포함)
    integrated_online = fetch_integrated_online_sales(target_date)
    if not _has_date_value(
        integrated_online.get("dates", []), integrated_online.get("raw_sales", []), date_str
    ):
        missing_inputs.append("통합 온라인 매출")

    # 6. 날씨
    weather = fetch_weather(target_date)

    # 7. 합계 계산
    total_sales = sum(cd["sales"] for cd in channel_data.values())
    total_target = sum(cd["target"] for cd in channel_data.values())
    total_mtd_actual = sum(cd["mtd_actual"] for cd in channel_data.values())
    total_monthly_target = sum(cd["monthly_target"] for cd in channel_data.values())

    days_in_month = (target_date.replace(month=target_date.month % 12 + 1, day=1) - timedelta(days=1)).day
    day_of_month = target_date.day
    remaining_days = days_in_month - day_of_month
    remaining_target = total_monthly_target - total_mtd_actual
    daily_needed = remaining_target / remaining_days if remaining_days > 0 else 0

    progress_rate = (total_mtd_actual / total_monthly_target * 100) if total_monthly_target > 0 else 0
    expected_rate = (day_of_month / days_in_month * 100)

    return {
        "date": target_date,
        "date_str": date_str,
        "weekday": weekday,
        "channels": channel_data,
        "country": country_data,
        "last_week_country": last_week_country,
        "roas": roas_value,
        "online_total_integrated": integrated_online.get("today"),
        "online_total_integrated_lw": integrated_online.get("last_week"),
        "weather": weather,
        "duty_free_usd": duty_free_usd,
        "duty_free_krw": duty_free_krw,
        "duty_free_channels": duty_free_channels,
        "missing_inputs": missing_inputs,
        "input_complete": not missing_inputs,
        "total": {
            "sales": total_sales,
            "target": total_target,
            "mtd_actual": total_mtd_actual,
            "monthly_target": total_monthly_target,
            "progress_rate": progress_rate,
            "expected_rate": expected_rate,
            "remaining": remaining_target,
            "daily_needed": daily_needed,
            "day_of_month": day_of_month,
            "days_in_month": days_in_month,
        },
    }


def _fmt_won(val_million: float) -> str:
    """백만원 → 원 단위 포맷 (전체 정밀도, 예: 20.6968 → 20,696,800원)"""
    won = round(val_million * 1_000_000)
    return f"{won:,}원"


def _fmt_diff_pct(current: Optional[float], previous: Optional[float]) -> str:
    """전주비 증감률 포맷, 소수점 한 자리 (예: (전주비 +3.0%))"""
    if current is None or previous is None or previous == 0:
        return ""
    pct = (current - previous) / previous * 100
    sign = "+" if pct >= 0 else ""
    return f" (전주비 {sign}{pct:.1f}%)"


def _country_breakdown_from_weekly(store_data: dict) -> str:
    """서원님 주간보고 데이터로 외국인 매출 비중 텍스트 생성
    예: ㄴ 일본 62%(전주비 +11%), 대만 22%(전주비 -9%)
    """
    if not store_data:
        return ""

    parts = []
    for country in ["일본", "대만"]:
        pct_key = f"{country}_pct"
        diff_key = f"{country}_diff"
        if pct_key not in store_data:
            continue
        pct = store_data[pct_key]
        diff = store_data.get(diff_key)
        if diff is not None:
            sign = "+" if diff >= 0 else ""
            parts.append(f"{country} {pct}%(전주비 {sign}{diff}%)")
        else:
            parts.append(f"{country} {pct}%")

    if not parts:
        return ""

    return "ㄴ " + ", ".join(parts)


def _visible_stores(data: dict) -> list:
    """당일 실적이 있는 매장만 반환 — 오픈 전 매장 블록은 표시하지 않습니다."""
    visible = []
    for name, key in STORES:
        ch = data["channels"].get(name)
        if not ch:
            continue
        if not ch.get("sales") and not ch.get("건단가") and not ch.get("결제건수"):
            continue
        visible.append((name, key))
    return visible


def _store_header(stores: list) -> str:
    return f"[국내 온라인 + {' / '.join(name for name, _ in stores)} 매출]"


def format_report_text(data: dict) -> str:
    """실제 이메일 양식에 맞춘 본문 텍스트를 생성합니다."""
    d = data["date"]
    date_display = f"{d.month}/{d.day}({data['weekday']})"

    lines = []
    lines.append("안녕하세요, 김규림입니다.")
    lines.append(f"{date_display} 뉴믹스 일간 매출 공유드립니다.")
    lines.append("")
    weather = data.get("weather")
    if weather:
        lines.append(f"날씨: {weather}")
    else:
        lines.append("날씨: (수동 입력)")
    df_usd = data.get("duty_free_usd")
    df_krw = data.get("duty_free_krw")
    df_channels = data.get("duty_free_channels") or []
    if df_usd and df_krw:
        ch = f" ({', '.join(df_channels)})" if df_channels else ""
        lines.append("특이사항")
        lines.append(f"   면세{ch} 일매출 {df_usd:,}불 (한화 약 {df_krw}백만원)")
    else:
        lines.append("특이사항")
        lines.append("   (수동 입력)")
    lines.append("")

    stores = _visible_stores(data)
    lines.append(_store_header(stores))
    lines.append("")

    lines.append("(그래프)")
    lines.append("")

    for store_name, store_key in stores:
        ch = data["channels"][store_name]
        lines.append(f"[{store_name}]")
        lines.append(f"매출: {_fmt_won(ch['sales'])}{_fmt_diff_pct(ch['sales'], ch['last_week_sales'])}")

        # 건단가
        price = ch.get("건단가")
        price_lw = ch.get("건단가_전주")
        if price is not None:
            lines.append(f"건단가: {price:,}원{_fmt_diff_pct(price, price_lw)}")
        else:
            lines.append("건단가: (수동 입력)")

        # 결제건수
        count = ch.get("결제건수")
        count_lw = ch.get("결제건수_전주")
        if count is not None:
            lines.append(f"결제건수: {count:,}건{_fmt_diff_pct(count, count_lw)}")
        else:
            lines.append("결제건수: (수동 입력)")

        lines.append("")

    lines.append("")
    lines.append("감사합니다.")
    lines.append("김규림 드림")

    return "\n".join(lines)


def format_report_html(data: dict) -> str:
    """Gmail 기본 작성 양식에 맞춘 HTML을 생성합니다."""
    import html as html_mod

    S = 'style="font-size:small;color:rgb(34,34,34)"'  # Gmail default
    d = data["date"]
    date_display = f"{d.month}/{d.day}({data['weekday']})"

    parts = []
    parts.append(f'<div dir="ltr">')
    parts.append(f'<span {S}>안녕하세요, 김규림입니다.</span><br>')
    parts.append(f'<span {S}>{date_display} 뉴믹스 일간 매출 공유드립니다.</span><br>')

    # ── 날씨 + 특이사항 (불릿) ──
    weather = data.get("weather")
    weather_text = weather if weather else "(수동 입력)"

    df_usd = data.get("duty_free_usd")
    df_krw = data.get("duty_free_krw")
    df_channels = data.get("duty_free_channels") or []

    parts.append('<ul>')
    parts.append(f'<li {S}>날씨: {html_mod.escape(weather_text)}</li>')
    if df_usd and df_krw:
        ch = f" ({', '.join(df_channels)})" if df_channels else ""
        parts.append(f'<li {S}>특이사항<ul><li {S}>면세{html_mod.escape(ch)} 일매출 {df_usd:,}불 (한화 약 {df_krw}백만원)</li></ul></li>')
    else:
        parts.append(f'<li {S}>특이사항<ul><li {S}>(수동 입력)</li></ul></li>')
    parts.append('</ul>')

    # ── [국내 온라인 + 매장별 매출] ──
    stores = _visible_stores(data)
    parts.append(f'<b {S}>{html_mod.escape(_store_header(stores))}</b><br><br>')
    parts.append(f'<span {S}>(그래프)</span><br><br>')

    for store_name, store_key in stores:
        ch = data["channels"][store_name]
        parts.append(f'<b {S}>[{store_name}]</b><br>')
        parts.append('<ul>')

        # 매출
        parts.append(f'<li {S}>매출: {_fmt_won(ch["sales"])}{_fmt_diff_pct(ch["sales"], ch["last_week_sales"])}</li>')

        # 건단가
        price = ch.get("건단가")
        price_lw = ch.get("건단가_전주")
        if price is not None:
            parts.append(f'<li {S}>건단가: {price:,}원{_fmt_diff_pct(price, price_lw)}</li>')

        # 결제건수
        count = ch.get("결제건수")
        count_lw = ch.get("결제건수_전주")
        if count is not None:
            parts.append(f'<li {S}>결제건수: {count:,}건{_fmt_diff_pct(count, count_lw)}</li>')

        parts.append('</ul>')
        parts.append('<br>')

    parts.append('<br>')
    parts.append(f'<span {S}>감사합니다.</span><br>')
    parts.append(f'<span {S}>김규림 드림</span><br>')

    # ── 서명 ──
    parts.append('<br>')
    parts.append('<div style="color:rgb(102,102,102);font-size:small;border-top:1px solid rgb(221,221,221);padding-top:10px">')
    parts.append('<b>김규림</b> Forest Kim<br>')
    parts.append('Creative Director, Grandeclip FnB Korea LLC.<br>')
    parts.append('<b>+82 10 9970 5676</b><br>')
    parts.append('서울특별시 종로구 창덕궁1길 40 (우.03057)<br>')
    parts.append('Grandeclip fnb Korea LLC, 40, Changdeokgung 1-gil, Jongno-gu, Seoul, Republic of Korea, 03057')
    parts.append('</div>')
    parts.append('</div>')

    return "\n".join(parts)


def format_report_slack(data: dict) -> str:
    """슬랙 mrkdwn 포맷 리포트 (이메일 대비 압축, 그래프/서명 생략)."""
    d = data["date"]
    date_display = f"{d.month}/{d.day}({data['weekday']})"

    lines = []
    lines.append(f"*[뉴믹스 일간매출] {date_display}*")

    weather = data.get("weather")
    if weather:
        lines.append(f"• 날씨: {weather}")

    df_usd = data.get("duty_free_usd")
    df_krw = data.get("duty_free_krw")
    df_channels = data.get("duty_free_channels") or []
    if df_usd and df_krw:
        ch = f" ({', '.join(df_channels)})" if df_channels else ""
        lines.append(f"• 면세{ch}: {df_usd:,}불 (한화 약 {df_krw}백만원)")

    lines.append("")

    # 1. 국내 온라인
    if data.get("online_total_integrated") is not None:
        online_total = data["online_total_integrated"]
    else:
        online_channels = ["네이버", "쿠팡", "컬리"]
        online_total = sum(data["channels"][ch]["sales"] for ch in online_channels)
    lines.append(f"*1. 국내 온라인*  {_fmt_won(online_total)}")
    roas = data.get("roas")
    if roas is not None and roas > 0:
        lines.append(f"    ROAS {round(roas * 100)}%")

    lines.append("")

    # 2. 오프라인
    lines.append("*2. 오프라인*")
    for store_name, store_key in _visible_stores(data):
        ch = data["channels"][store_name]
        sales_line = f"  *[{store_name}]* {_fmt_won(ch['sales'])}{_fmt_diff_pct(ch['sales'], ch['last_week_sales'])}"
        lines.append(sales_line)

        price = ch.get("건단가")
        price_lw = ch.get("건단가_전주")
        if price is not None:
            lines.append(f"    건단가 {price:,}원{_fmt_diff_pct(price, price_lw)}")

        count = ch.get("결제건수")
        count_lw = ch.get("결제건수_전주")
        if count is not None:
            count_diff = _fmt_diff_pct(count, count_lw)
            lines.append(f"    결제건수 {count:,}건{count_diff}")

        country_line = _country_breakdown_from_weekly(
            data["country"].get(store_key, {})
        )
        if country_line:
            lines.append(f"    {country_line.lstrip('ㄴ ')}")

    return "\n".join(lines)


def send_to_slack(text: str, webhook_url: Optional[str] = None) -> None:
    """Slack Incoming Webhook으로 메시지를 발송합니다.

    webhook_url 미지정 시 SLACK_WEBHOOK_SALES 환경변수를 사용합니다.
    """
    url = webhook_url or os.environ.get("SLACK_WEBHOOK_SALES")
    if not url:
        raise RuntimeError(
            "SLACK_WEBHOOK_SALES 환경변수가 설정되어 있지 않습니다. "
            "`export SLACK_WEBHOOK_SALES=\"https://hooks.slack.com/services/...\"` 를 먼저 설정하세요."
        )

    payload = json.dumps({"text": text}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            body = resp.read().decode("utf-8")
            if body.strip() != "ok":
                raise RuntimeError(f"Slack 응답 비정상: {body}")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Slack 발송 실패 (HTTP {e.code}): {e.read().decode('utf-8', errors='replace')}")


def send_email(subject: str, html_body: str, to: str) -> dict:
    """Gmail API로 이메일을 발송합니다."""
    gmail = get_service("gmail")

    message = MIMEMultipart("alternative")
    message["to"] = to
    message["subject"] = subject

    import re
    text_body = re.sub(r"<[^>]+>", "", html_body)
    text_body = text_body.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    part1 = MIMEText(text_body, "plain", "utf-8")
    part2 = MIMEText(html_body, "html", "utf-8")
    message.attach(part1)
    message.attach(part2)

    raw = base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")
    result = gmail.users().messages().send(
        userId="me", body={"raw": raw}
    ).execute()
    return result


def send_complete_report_once(data: dict, to: str) -> tuple:
    """완료된 날짜의 보고서를 한 번만 발송하고 발송 이력을 기록합니다."""
    import fcntl

    repo_root = Path(__file__).resolve().parents[3]
    state_dir = repo_root / ".tmp"
    state_dir.mkdir(parents=True, exist_ok=True)
    state_path = state_dir / "daily_sales_report_sent.json"
    lock_path = state_dir / "daily_sales_report_sent.lock"

    with lock_path.open("a+") as lock_file:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
        if state_path.exists():
            try:
                state = json.loads(state_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as e:
                raise RuntimeError(f"발송 이력을 읽을 수 없어 중복 발송을 막았습니다: {e}")
        else:
            state = {}

        date_str = data["date_str"]
        if date_str in state:
            return "already_sent", state[date_str].get("message_id")

        d = data["date"]
        subject = f"[뉴믹스][일간]{d.month:02d}{d.day:02d}"
        result = send_email(subject, format_report_html(data), to)
        state[date_str] = {
            "message_id": result.get("id"),
            "to": to,
            "sent_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        }
        temp_path = state_path.with_suffix(".tmp")
        temp_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
        temp_path.replace(state_path)
        return "sent", result.get("id")


def main():
    parser = argparse.ArgumentParser(description="뉴믹스 일간 매출 보고서")
    parser.add_argument("--date", help="대상 날짜 (YYYY-MM-DD, 기본: 어제)")
    parser.add_argument("--send-email", dest="send_email", action="store_true",
                        help="이메일 발송")
    parser.add_argument("--send-if-complete", action="store_true",
                        help="전날 모든 채널 입력이 완료된 경우 본인에게 한 번만 발송")
    parser.add_argument("--check-complete", action="store_true",
                        help="전날 모든 채널 입력 완료 여부만 확인하고 발송하지 않음")
    parser.add_argument("--send-slack", dest="send_slack", action="store_true",
                        help="슬랙 발송 (SLACK_WEBHOOK_SALES 환경변수 필요)")
    parser.add_argument("--to", default="forest@grandeclipfnb.com",
                        help="수신자 이메일 (기본: 본인)")
    parser.add_argument("--json", action="store_true", help="JSON 출력")
    args = parser.parse_args()

    if sum([args.send_email, args.send_if_complete, args.check_complete]) > 1:
        parser.error("--send-email, --send-if-complete, --check-complete는 한 번에 하나만 사용할 수 있습니다.")

    if args.date:
        target_date = datetime.strptime(args.date, "%Y-%m-%d")
    else:
        target_date = datetime.now() - timedelta(days=1)

    print(f"리포트 대상: {target_date.strftime('%Y-%m-%d')} ({WEEKDAY_KR[target_date.weekday()]})")
    print("데이터 수집 중...")

    data = compute_report(target_date)

    if args.check_complete:
        if data["input_complete"]:
            print(f"입력 완료: {data['date_str']}")
        else:
            print(f"입력 대기: {data['date_str']} / 미입력 항목 {len(data['missing_inputs'])}개")
            for item in data["missing_inputs"]:
                print(f"- {item}")
        return

    if args.send_if_complete:
        if not data["input_complete"]:
            print(f"입력 대기: {data['date_str']} / 미입력 항목 {len(data['missing_inputs'])}개")
            for item in data["missing_inputs"]:
                print(f"- {item}")
            return
        status, message_id = send_complete_report_once(data, args.to)
        if status == "already_sent":
            print(f"이미 발송됨: {data['date_str']} (Message ID: {message_id or 'N/A'})")
        else:
            print(f"입력 완료 보고서 발송: {data['date_str']} → {args.to} (Message ID: {message_id or 'N/A'})")
        return

    if args.json:
        output = {
            "date": data["date_str"],
            "weekday": data["weekday"],
            "channels": data["channels"],
            "total": data["total"],
        }
        print(json.dumps(output, ensure_ascii=False, indent=2, default=str))
        return

    report_text = format_report_text(data)

    print("\n" + "=" * 50)
    print(report_text)
    print("=" * 50)

    if args.send_email:
        d = data["date"]
        subject = f"[뉴믹스][일간]{d.month:02d}{d.day:02d}"
        html_body = format_report_html(data)
        result = send_email(subject, html_body, args.to)
        print(f"\n이메일 발송 완료: {args.to} (Message ID: {result.get('id', 'N/A')})")

    if args.send_slack:
        slack_text = format_report_slack(data)
        send_to_slack(slack_text)
        print("\n슬랙 발송 완료")


if __name__ == "__main__":
    main()
