"""
주간 매출 대시보드 자동 입력 — 메인 엔트리포인트

사용:
  python run.py --week 2026-08-10 --dry-run   # 계산값 + 기록될 셀 미리보기 (쓰지 않음)
  python run.py --week 2026-08-10 --compare   # 대상 열의 기존값과 비교 (쓰기 전 필수)
  python run.py --week 2026-08-10 --write     # 실제 쓰기

주차: 월요일 00:00 ~ 일요일 23:59.
주차 라벨('Aug  w2')은 그 주 '목요일'이 속한 달의 몇 번째 목요일인지로 산정한다.

대상 열은 하드코딩하지 않는다. 매 실행마다 시트 헤더에서 지난주 라벨을 찾아
그 오른쪽 열을 대상으로 잡는다(설계원칙 A). 자세한 배경은 config.py 상단 참고.
"""

import argparse
import os
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

SCRIPT_DIR = Path(__file__).parent
sys.path.insert(0, str(SCRIPT_DIR.parent / "google-oauth"))
from google_auth import get_sheets_service  # noqa: E402

from config import (  # noqa: E402
    WEEKLY_SHEET_ID,
    WEEKLY_TAB,
    WEEKLY_TAB_GID,
    WEEKLY_MAX_COL,
    DATA_SHEET_ID,
    PAYHERE_DOWNLOAD_DIR,
    PAYHERE_FILENAME_TEMPLATE,
    PAYHERE_STORE_NAME_MAP,
    STORES,
    PAYHERE_HEADER_ROW,
    VALUE_UNIT,
    BLOCK_TITLE_ROW,
    BLOCK_TITLE_TEXT,
    UNIFIED_DATE_ROW,
    WEEK_ANCHOR_MONDAY,
    ANCHOR_COL_FALLBACK,
    HEADER_ROWS_UNIFIED,
    HEADER_ROWS_STORE,
    CLONE_ROW_RANGES_UNIFIED,
    CLONE_ROW_RANGES_STORE,
    WEEKLY_LAYOUT,
    FORMULA_CELLS_UNIFIED,
    STORE_BLOCKS,
    STORE_NAT_SALES_ROWS,
    RATIO_FORMAT_ROW_GROUPS,
    RATIO_NUMBER_FORMAT,
    WEEKLY_ROLLUP_ROWS,
    DAILY_DATE_HEADER_ROW,
    DAILY_LABELS,
    GREETING_TO_NATIONALITY,
    NAT_CODE_TO_LABEL,
    DEFAULT_UNTAGGED,
)

sys.stdout.reconfigure(encoding="utf-8")
import warnings  # noqa: E402
warnings.filterwarnings("ignore")

EXCEL_EPOCH = datetime(1899, 12, 30)


# =============================================================
# 공통 유틸
# =============================================================

def col_letter(idx: int) -> str:
    """0-indexed column number → 엑셀 문자 (0=A, 26=AA, 27=AB)"""
    s = ""
    idx += 1
    while idx:
        idx, r = divmod(idx - 1, 26)
        s = chr(65 + r) + s
    return s


def parse_week(week_start_str: str):
    """'2026-08-10' → (월요일 date, 일요일 date, '08/10-08/16' 라벨)"""
    mon = datetime.strptime(week_start_str, "%Y-%m-%d").date()
    if mon.weekday() != 0:
        raise ValueError(f"--week는 월요일이어야 함. {mon}은 {mon.strftime('%A')}")
    return mon, mon + timedelta(days=6), week_date_label(mon)


def week_date_label(mon) -> str:
    """'08/10-08/16' — 주간자료 헤더 날짜행 라벨."""
    sun = mon + timedelta(days=6)
    return f"{mon.month:02d}/{mon.day:02d}-{sun.month:02d}/{sun.day:02d}"


def norm_label(s) -> str:
    """헤더 라벨 비교용 정규화.
    시트에 '7/28-8/3'처럼 0 패딩 없이 수기 입력된 열이 섞여 있어서
    공백 제거 + 각 숫자의 앞 0을 떼고 비교한다."""
    t = re.sub(r"\s+", "", str(s))
    return re.sub(r"0*(\d+)", r"\1", t)


def week_number(mon):
    """주차 규칙: 해당 주간(월~일)의 '목요일'이 속한 달을 '월'로, 그 목요일이
    그 달의 몇 번째 목요일인지를 '주차'로 산정. (월, 주차, 목요일 date) 반환.

    예) 5/18~5/24 → 목 5/21 = 5월 3번째 목 → (5, 3)
        8/10~8/16 → 목 8/13 = 8월 2번째 목 → (8, 2)
    목요일이 5번 있는 달은 5주차까지 생길 수 있음.
    """
    thu = mon + timedelta(days=3)          # 월요일 + 3일 = 그 주 목요일
    week_n = (thu.day - 1) // 7 + 1         # 그 달의 몇 번째 목요일
    return thu.month, week_n, thu


def week_sublabel(mon) -> str:
    """주차 라벨 'Mon  wN' (목요일 기준). 공백 2개 = 시트 양식."""
    _month, week_n, thu = week_number(mon)
    return f"{thu.strftime('%b')}  w{week_n}"


def week_kor_label(mon) -> str:
    """'8월 2주차' (목요일 기준)."""
    month, week_n, _thu = week_number(mon)
    return f"{month}월 {week_n}주차"


# =============================================================
# [설계원칙 A] 대상 열 자동 탐색
# =============================================================

def detect_columns(svc, mon) -> dict:
    """헤더 라벨을 읽어 이번 주 대상 열(0-indexed)을 블록별로 찾는다.

    반환: {"통합":c, "성수":c, "북촌":c, "한남":c,
           "_prev": {블록: 지난주열}, "_new": {블록: 새 열인지}, "_notes": [...]}

    탐색 규칙 (블록마다 독립 수행):
      1) 이번 주 라벨이 이미 있으면 그 열 (재실행 시 같은 자리에 덮어씀)
      2) 없으면 지난주 라벨을 찾아 그 +1 열
      3) 둘 다 없으면 폴백 앵커 + 주차오프셋 (경고)
    """
    this_l = norm_label(week_date_label(mon))
    prev_l = norm_label(week_date_label(mon - timedelta(days=7)))
    grid = svc.spreadsheets().get(
        spreadsheetId=WEEKLY_SHEET_ID,
        fields="sheets(properties(title,gridProperties.columnCount))",
    ).execute()
    max_col = next((sh["properties"]["gridProperties"]["columnCount"]
                    for sh in grid["sheets"]
                    if sh["properties"]["title"] == WEEKLY_TAB), WEEKLY_MAX_COL)
    end = col_letter(max_col - 1)

    res = svc.spreadsheets().values().batchGet(
        spreadsheetId=WEEKLY_SHEET_ID,
        ranges=[f"'{WEEKLY_TAB}'!A{UNIFIED_DATE_ROW}:{end}{UNIFIED_DATE_ROW}",
                f"'{WEEKLY_TAB}'!A{BLOCK_TITLE_ROW}:{end}{BLOCK_TITLE_ROW}"],
        valueRenderOption="FORMATTED_VALUE",
    ).execute()
    unified_row = (res["valueRanges"][0].get("values") or [[]])[0]
    store_row = (res["valueRanges"][1].get("values") or [[]])[0]

    # 매장 블록 경계: 122행의 제목 셀 위치
    starts = {}
    for store, title in BLOCK_TITLE_TEXT.items():
        for j, c in enumerate(store_row):
            if str(c).strip() == title:
                starts[store] = j
                break
    ordered = sorted(starts.items(), key=lambda kv: kv[1])
    bounds = {}
    for i, (store, s) in enumerate(ordered):
        e = ordered[i + 1][1] if i + 1 < len(ordered) else max_col
        bounds[store] = (s, e)

    notes = []
    week_off = (mon - WEEK_ANCHOR_MONDAY).days // 7

    def find(row_vals, lo, hi, block):
        """구간 [lo,hi) 에서 이번주/지난주 라벨을 오른쪽부터 찾는다."""
        hit_this = hit_prev = None
        for j in range(min(hi, len(row_vals)) - 1, lo - 1, -1):
            n = norm_label(row_vals[j])
            if hit_this is None and n == this_l:
                hit_this = j
            if hit_prev is None and n == prev_l:
                hit_prev = j
            if hit_this is not None and hit_prev is not None:
                break
        if hit_this is not None:
            return hit_this, hit_this - 1, False
        if hit_prev is not None:
            return hit_prev + 1, hit_prev, True
        fb = ANCHOR_COL_FALLBACK[block] + week_off
        notes.append(f"[경고] {block}: 헤더에서 '{week_date_label(mon)}'/"
                     f"'{week_date_label(mon - timedelta(days=7))}' 를 못 찾음 → "
                     f"폴백 앵커 {col_letter(fb)} 사용. 시트 구조 확인 필요!")
        return fb, fb - 1, True

    cols, prevs, is_new = {}, {}, {}
    # 통합 블록 = 성수 블록과 같은 열 그리드 (37행 기준으로 탐색)
    s_lo, s_hi = bounds.get("성수", (0, max_col))
    c, p, n = find(unified_row, s_lo, s_hi, "통합")
    cols["통합"], prevs["통합"], is_new["통합"] = c, p, n
    for store in STORES:
        lo, hi = bounds.get(store, (0, max_col))
        c, p, n = find(store_row, lo, hi, store)
        cols[store], prevs[store], is_new[store] = c, p, n

    # 정합성: 성수 블록은 통합과 같은 열이어야 한다
    if cols["성수"] != cols["통합"]:
        notes.append(f"[경고] 통합({col_letter(cols['통합'])})과 "
                     f"성수({col_letter(cols['성수'])}) 열이 다름 — 시트 구조 확인 필요")
    # 정합성: 블록 내 상대 위치(offset)는 세 매장이 같아야 한다
    offsets = {s: cols[s] - bounds[s][0] for s in STORES if s in bounds}
    if len(set(offsets.values())) > 1:
        notes.append(f"[경고] 매장별 블록 내 오프셋 불일치: "
                     + ", ".join(f"{s}={o}" for s, o in offsets.items()))
    # 블록 잔여 공간
    for store in STORES:
        if store in bounds:
            left = bounds[store][1] - cols[store] - 1
            if left <= 3:
                notes.append(f"[주의] {store} 블록 남은 열 {left}개 — "
                             f"곧 열을 추가해야 함(추가하면 오른쪽 블록이 밀림)")

    cols["_prev"], cols["_new"], cols["_notes"] = prevs, is_new, notes
    cols["_bounds"] = bounds
    return cols


# =============================================================
# PayHere 엑셀 파싱 — "결제 내역 조회(상세)" 양식
# =============================================================

def _nationality_from_greeting(s) -> str:
    """'상품' 컬럼 인사말 태그 → 국적 코드 (부분일치)."""
    if not isinstance(s, str):
        return DEFAULT_UNTAGGED
    for key, code in GREETING_TO_NATIONALITY.items():
        if key in s:
            return code
    return DEFAULT_UNTAGGED


def parse_payhere_file(filepath: str) -> pd.DataFrame:
    """
    결제건 단위 DataFrame 반환.

    구조: 결제 헤더행(구분=="결제")에 매출/영업일/국적태그가 모두 있고,
          그 아래 상품상세 행(구분=NaN)은 개별 품목. 헤더행만 취한다.
      · 국적: '상품' 컬럼의 언어별 인사말 태그
      · 매출: '총 판매' (= 일매출 정의: 실매출 + 환급)
    반환 컬럼: 영업일, 매출, 국적  (+ attrs['total_payment_count'])
    """
    # 주가 월 경계를 걸치면 PayHere가 월별 탭으로 쪼개서 내보내므로 전부 병합.
    xl = pd.ExcelFile(filepath)
    frames = []
    for sh in xl.sheet_names:
        d = pd.read_excel(xl, sheet_name=sh, header=PAYHERE_HEADER_ROW)
        if "구분" in d.columns and "총 판매" in d.columns:
            frames.append(d)
    df = pd.concat(frames, ignore_index=True) if frames else pd.read_excel(
        filepath, header=PAYHERE_HEADER_ROW)

    pay = df[df["구분"] == "결제"].copy()
    pay["국적"] = pay["상품"].map(_nationality_from_greeting)
    pay["매출"] = pd.to_numeric(pay["총 판매"], errors="coerce")
    pay = pay.dropna(subset=["매출"])

    result = pay[["영업일", "매출", "국적"]].copy()
    result.attrs["total_payment_count"] = len(pay)
    return result


def payhere_filepath(store: str, mon, sun) -> str:
    fn = PAYHERE_FILENAME_TEMPLATE.format(
        store=PAYHERE_STORE_NAME_MAP.get(store, store),
        week_start=mon.strftime("%Y-%m-%d"),
        week_end=sun.strftime("%Y-%m-%d"),
    )
    return os.path.join(PAYHERE_DOWNLOAD_DIR, fn)


def aggregate_store(df: pd.DataFrame, store_actual_sales: float = None,
                    total_payment_count: int = None) -> dict:
    """매장별 건수/매출/건단가 + 국적별 매출·건수.

    건단가 = (일간 시트 확정 매출) / (PayHere 결제건수).
    분자를 시트 값으로 쓰는 이유: 시트 매출이 대외 확정치라 다른 지표와 어긋나면 안 됨.
    """
    count = total_payment_count or len(df)
    payhere_sales = df["매출"].sum()
    active_days = df["영업일"].nunique() or 1

    base_for_ticket = store_actual_sales if store_actual_sales else payhere_sales
    by_nat = df.groupby("국적")["매출"].agg(["sum", "count"]).reset_index()

    return {
        "건수": count,
        "매출": payhere_sales,
        "건단가": base_for_ticket / count if count else 0,
        "일평균결제수": count / active_days,
        "영업일수": active_days,
        "국적별_매출": {r["국적"]: r["sum"] for _, r in by_nat.iterrows()},
        "국적별_건수": {r["국적"]: r["count"] for _, r in by_nat.iterrows()},
    }


# =============================================================
# 일간 시트 읽기
# =============================================================

def _month_tabs_for(mon, sun):
    """주간이 걸친 월 탭 목록 (일요일이 속한 달 우선)."""
    months = []
    d = mon
    while d <= sun:
        mk = (d.year, d.month)
        if mk not in months:
            months.append(mk)
        d += timedelta(days=1)
    sm = (sun.year, sun.month)
    if sm in months:
        months = [sm] + [m for m in months if m != sm]
    return months


def _date_columns(header_row, year) -> dict:
    """일간 시트 6행(일자 헤더) → {date: col_index}"""
    out = {}
    for j, cell in enumerate(header_row):
        if isinstance(cell, (int, float)) and cell > 40000:
            try:
                out[(EXCEL_EPOCH + timedelta(days=int(cell))).date()] = j
                continue
            except (ValueError, OverflowError):
                pass
        m = re.match(r"(\d{1,2})/(\d{1,2})", str(cell))
        if m:
            try:
                out[datetime(year, int(m.group(1)), int(m.group(2))).date()] = j
            except ValueError:
                pass
    return out


def read_weekly_rollup(svc, mon, sun) -> dict:
    """[설계원칙 C] 일간 시트 월별 탭 상단의 주간 롤업에서 총매출 실적/목표를 읽는다.

    롤업은 '그 주 일요일 열'에 세로로 들어있다 (2=날짜범위 / 3=주차 / 4=목표 / 5=실적).
    주가 월 경계를 걸쳐도 롤업은 일요일이 속한 달 탭에 있다 (예: 7/27-8/2 → 8월 탭 J열).
    """
    for (yy, mm) in _month_tabs_for(mon, sun):
        tab = f"{yy % 100}년 {mm}월"
        try:
            res = svc.spreadsheets().values().get(
                spreadsheetId=DATA_SHEET_ID,
                range=f"'{tab}'!A{WEEKLY_ROLLUP_ROWS['range']}:AN{DAILY_DATE_HEADER_ROW}",
                valueRenderOption="UNFORMATTED_VALUE",
            ).execute()
        except Exception as e:
            print(f"  [주의] 주간 롤업 탭 '{tab}' 접근 불가 → 스킵 ({str(e)[:60]})")
            continue
        vals = res.get("values", [])
        base = WEEKLY_ROLLUP_ROWS["range"]           # vals[0] == 시트 2행
        hdr_i = DAILY_DATE_HEADER_ROW - base         # 6행 인덱스
        if len(vals) <= hdr_i:
            continue
        dcols = _date_columns(vals[hdr_i], yy)
        if sun not in dcols:
            continue
        j = dcols[sun]

        def pick(row_no):
            r = vals[row_no - base] if len(vals) > row_no - base else []
            if j < len(r):
                try:
                    return float(str(r[j]).replace(",", ""))
                except (ValueError, AttributeError):
                    return None
            return None

        rng_r = vals[WEEKLY_ROLLUP_ROWS["range"] - base]
        wk_r = vals[WEEKLY_ROLLUP_ROWS["week"] - base]
        return {
            "탭": tab,
            "열": col_letter(j),
            "날짜범위": rng_r[j] if j < len(rng_r) else "",
            "주차": wk_r[j] if j < len(wk_r) else "",
            "실적": pick(WEEKLY_ROLLUP_ROWS["실적"]),
            "목표": pick(WEEKLY_ROLLUP_ROWS["목표"]),
        }
    return {"탭": None, "열": None, "날짜범위": "", "주차": "", "실적": None, "목표": None}


def read_daily_source(svc, mon, sun) -> dict:
    """일별 매출/목표(라벨 기반 행 탐색) + 온라인 주간합."""
    result = {
        "매출": {"성수": 0.0, "북촌": 0.0, "한남": 0.0, "네이버_일별": 0.0,
                "쿠팡_일별": 0.0, "컬리_일별": 0.0, "아마존": 0.0, "기타": 0.0},
        "목표": {"성수": 0.0, "북촌": 0.0, "한남": 0.0, "네이버": 0.0,
                "쿠팡": 0.0, "컬리": 0.0, "기타": 0.0},
        "온라인_주간합": {"네이버": None, "쿠팡": None, "컬리": None},
    }
    processed_dates = set()

    for (yy, mm) in _month_tabs_for(mon, sun):
        tab = f"{yy % 100}년 {mm}월"
        try:
            res = svc.spreadsheets().values().get(
                spreadsheetId=DATA_SHEET_ID,
                range=f"'{tab}'!A{DAILY_DATE_HEADER_ROW}:AN30",
                valueRenderOption="UNFORMATTED_VALUE",
            ).execute()
        except Exception as e:
            print(f"  [주의] 일매출 소스 탭 '{tab}' 없음/접근불가 → 스킵 ({str(e)[:60]})")
            continue
        vals = res.get("values", [])
        if not vals:
            print(f"  [주의] 일매출 소스 탭 '{tab}' 비어있음 → 스킵")
            continue

        date_to_col = _date_columns(vals[0], yy)
        candidates = [mon + timedelta(days=i) for i in range(7)]
        target_dates = [d for d in candidates
                        if d in date_to_col and d not in processed_dates]
        processed_dates.update(target_dates)

        # 행 위치는 하드코딩하지 않고 C열 라벨로 찾는다 (월별 탭마다 행 구성이 다름).
        label_to_idx = {}
        for i, r in enumerate(vals):
            lbl = str(r[2]).strip() if len(r) > 2 else ""
            if lbl and lbl not in label_to_idx:
                label_to_idx[lbl] = i

        def row_by_labels(*labels):
            for lb in labels:
                if lb in label_to_idx:
                    return label_to_idx[lb]
            return None

        def accum(bucket, key, idx, dates):
            if idx is None:
                return
            row_vals = vals[idx]
            for d in dates:
                j = date_to_col[d]
                if j < len(row_vals):
                    try:
                        bucket[key] += float(str(row_vals[j]).replace(",", ""))
                    except (ValueError, AttributeError):
                        pass

        for key, labels in DAILY_LABELS["실매출"].items():
            accum(result["매출"], key, row_by_labels(*labels), target_dates)
        for key, labels in DAILY_LABELS["목표"].items():
            accum(result["목표"], key, row_by_labels(*labels), target_dates)

        # 온라인 주간합은 주 마지막날(일) 열에 한 셀로 들어있다.
        if sun in date_to_col and (sun.year, sun.month) == (yy, mm):
            j_sun = date_to_col[sun]
            for key, labels in DAILY_LABELS["온라인_주간합"].items():
                idx = row_by_labels(*labels)
                if idx is None:
                    continue
                row_vals = vals[idx]
                if j_sun < len(row_vals):
                    try:
                        result["온라인_주간합"][key] = float(
                            str(row_vals[j_sun]).replace(",", ""))
                    except (ValueError, AttributeError):
                        pass

        missing = [k for k, lb in DAILY_LABELS["실매출"].items()
                   if k not in ("한남", "아마존") and row_by_labels(*lb) is None]
        if missing:
            print(f"  [주의] '{tab}' 탭에서 실매출 라벨 못 찾음: {missing}")

    return result


# =============================================================
# 계산값 조립
# =============================================================

def _map_to_store_label(nat_code: str, available_labels: list) -> str:
    target = NAT_CODE_TO_LABEL.get(nat_code, "기타")
    return target if target in available_labels else "기타"


def _round_ratios(ratios: dict, nd: int = 3) -> dict:
    """국적별 비율을 소수 nd자리로 반올림하되 합이 정확히 1이 되게 보정한다.

    시트에서 국적별 '매출'(181~186행)이 '=매장매출 * 비율'로 계산되므로,
    반올림 잔차를 그냥 두면 국적별 매출 합이 매장 매출과 미세하게 어긋난다.
    잔차는 가장 큰 항목에 몰아준다(최대잔여법).
    """
    if not ratios or sum(ratios.values()) <= 0:
        return ratios
    out = {k: round(v, nd) for k, v in ratios.items()}
    residual = round(1.0 - sum(out.values()), nd)
    if abs(residual) >= 10 ** (-nd) / 2:
        biggest = max(out, key=lambda k: out[k])
        out[biggest] = round(out[biggest] + residual, nd)
    return out


def compute_weekly_values(svc, mon, sun) -> dict:
    daily = read_daily_source(svc, mon, sun)
    rollup = read_weekly_rollup(svc, mon, sun)

    store_actual_sales = {s: daily["매출"][s] * VALUE_UNIT for s in STORES}
    store_data = {}
    warnings_ = []
    for store in STORES:
        fp = payhere_filepath(store, mon, sun)
        if not os.path.exists(fp):
            warnings_.append(f"{store} PayHere 파일 없음: {os.path.basename(fp)}")
            store_data[store] = None
            continue
        df = parse_payhere_file(fp)
        store_data[store] = aggregate_store(
            df, store_actual_sales.get(store),
            total_payment_count=df.attrs.get("total_payment_count"))
        # 교차검증: PayHere '총 판매' 합 vs 일간 시트 확정 매출
        ph = store_data[store]["매출"] / VALUE_UNIT
        sheet_v = daily["매출"][store]
        if sheet_v > 0 and abs(ph - sheet_v) / sheet_v > 0.02:
            warnings_.append(
                f"{store}: PayHere {ph:.1f}M vs 일간시트 {sheet_v:.1f}M "
                f"({(ph/sheet_v-1)*100:+.1f}%) — 다운로드 기간/매장 확인")

    # ── 블록1 총매출: 일간 시트 주간 롤업 인용 (설계원칙 C) ─────────
    calc_total = sum(daily["매출"][k] for k in
                     ["성수", "북촌", "한남", "네이버_일별", "쿠팡_일별",
                      "컬리_일별", "아마존", "기타"])
    block1 = {"실매출": rollup["실적"], "목표": rollup["목표"]}
    if rollup["실적"] is None:
        warnings_.append("주간 롤업(일간시트 5행)에서 총매출 실적을 못 읽음 "
                         "→ 일별 합계로 대체")
        block1["실매출"] = calc_total
    elif abs(rollup["실적"] - calc_total) > 1.0:
        warnings_.append(f"총매출 롤업 {rollup['실적']:.1f} vs 일별합계 "
                         f"{calc_total:.1f} (차 {rollup['실적']-calc_total:+.1f}) "
                         f"— 일간시트 내부 불일치")

    offline_sum = daily["매출"]["성수"] + daily["매출"]["북촌"] + daily["매출"]["한남"]
    block2 = {
        "성수": daily["매출"]["성수"],
        "북촌": daily["매출"]["북촌"],
        "한남": daily["매출"]["한남"],
        "합계": offline_sum,
        "목표": daily["목표"]["성수"] + daily["목표"]["북촌"] + daily["목표"]["한남"],
    }

    store_blocks = {}
    for store in STORES:
        s = store_data.get(store)
        if s is None:
            store_blocks[store] = None
            continue
        raw_sales = dict(s["국적별_매출"])
        base = sum(raw_sales.values())
        ratio_labels = list(STORE_BLOCKS[store]["블록4_국적비율"]["rows"].keys())
        ratios = {lbl: 0.0 for lbl in ratio_labels}
        if base > 0:
            for code, amt in raw_sales.items():
                ratios[_map_to_store_label(code, ratio_labels)] += amt / base
        ratios = _round_ratios(ratios)
        store_blocks[store] = {
            "블록3_건단가": {"건단가": round(s["건단가"]),
                          "일평균결제수": round(s["일평균결제수"])},
            "블록4_국적비율": ratios,
        }

    def _online(weekly_sum, daily_sum):
        return weekly_sum if weekly_sum is not None else daily_sum
    block5 = {
        "네이버": _online(daily["온라인_주간합"]["네이버"], daily["매출"]["네이버_일별"]),
        "쿠팡": _online(daily["온라인_주간합"]["쿠팡"], daily["매출"]["쿠팡_일별"]),
        "컬리": _online(daily["온라인_주간합"]["컬리"], daily["매출"]["컬리_일별"]),
        "목표": daily["목표"]["네이버"] + daily["목표"]["쿠팡"] + daily["목표"]["컬리"],
    }

    return {
        "블록1_총매출": block1,
        "블록2_오프라인": block2,
        "블록5_온라인": block5,
        "_stores": store_blocks,
        "_meta": {"store_data": store_data, "daily": daily,
                  "rollup": rollup, "calc_total": calc_total,
                  "warnings": warnings_},
    }


# =============================================================
# 기록 셀 조립
# =============================================================

def _round_for_sheet(value, label):
    """시트 기록값 반올림 — 기본 소수 1자리.
    국적비율(0~1)은 %로 표기했을 때 소수 1자리가 되도록 소수 3자리.
      예) 0.4567 → 0.457 → 45.7%. 1자리로 자르면 0.5=50%가 되어 값이 깨진다."""
    v = float(value)
    if "국적비율" in label:
        return round(v, 3)
    return round(v, 1)


def build_updates(computed, cols, mon, label) -> list:
    """기록할 셀 목록 [{range, values, label, kind}].

    kind: 'header'(라벨) / 'value'(실측값) / 'formula'(복원 수식)
    ⚠️ 수식으로 계산되는 행(41·42·83·85·126·127·181~186·188·197·200·201·275·276)은
       여기에 절대 넣지 않는다. 지난주 열 복사로 자동 승계된다.
    """
    updates = []
    sub = week_sublabel(mon)

    def add(col_idx, row, value, lb, kind):
        updates.append({
            "range": f"'{WEEKLY_TAB}'!{col_letter(col_idx)}{row}",
            "values": [[value]], "label": lb, "kind": kind,
        })

    # ── 헤더 라벨 ──
    ucol = cols["통합"]
    for r in HEADER_ROWS_UNIFIED["date"]:
        add(ucol, r, label, f"헤더.날짜", "header")
    for r in HEADER_ROWS_UNIFIED["sub"]:
        add(ucol, r, sub, f"헤더.주차", "header")
    for store in STORES:
        if computed["_stores"].get(store) is None:
            continue
        c = cols[store]
        if c == ucol:   # 성수 = 통합 열: 통합 쪽에서 이미 쓴 행은 제외
            pass
        for r in HEADER_ROWS_STORE["date"]:
            add(c, r, label, f"{store}.헤더.날짜", "header")
        for r in HEADER_ROWS_STORE["sub"]:
            add(c, r, sub, f"{store}.헤더.주차", "header")

    # ── 통합 블록 값 ──
    for block_name, rows in WEEKLY_LAYOUT.items():
        bd = computed.get(block_name)
        if bd is None:
            continue
        for k, rn in rows.items():
            v = bd.get(k)
            if v is None:
                continue
            lb = f"{block_name}.{k}"
            add(ucol, rn, _round_for_sheet(v, lb), lb, "value")

    # ── 통합 블록 수식 복원 ──
    for rn, tmpl in FORMULA_CELLS_UNIFIED.items():
        add(ucol, rn, tmpl.format(col=col_letter(ucol)), f"수식.{rn}행", "formula")

    # ── 매장 블록 값 ──
    for store in STORES:
        sb = computed["_stores"].get(store)
        if sb is None:
            continue
        c = cols[store]
        for sub_name in ["블록3_건단가", "블록4_국적비율"]:
            for k, rn in STORE_BLOCKS[store][sub_name]["rows"].items():
                v = sb[sub_name].get(k)
                if v is None:
                    continue
                lb = f"{store}.{sub_name}.{k}"
                add(c, rn, _round_for_sheet(v, lb), lb, "value")
    return updates


def build_clone_requests(cols) -> list:
    """[설계원칙 B] 새 열 = 지난주 열 통째 복사(PASTE_NORMAL).
    수식의 상대참조가 한 칸씩 밀려 자동으로 맞는다."""
    reqs = []

    def cp(src, dst, r0, r1):
        reqs.append({"copyPaste": {
            "source": {"sheetId": WEEKLY_TAB_GID,
                       "startRowIndex": r0 - 1, "endRowIndex": r1,
                       "startColumnIndex": src, "endColumnIndex": src + 1},
            "destination": {"sheetId": WEEKLY_TAB_GID,
                            "startRowIndex": r0 - 1, "endRowIndex": r1,
                            "startColumnIndex": dst, "endColumnIndex": dst + 1},
            "pasteType": "PASTE_NORMAL"}})

    ranges_by_col = {}   # 대상열 → set of (r0,r1)
    if cols["_new"]["통합"]:
        ranges_by_col.setdefault(cols["통합"], []).extend(CLONE_ROW_RANGES_UNIFIED)
    for store in STORES:
        if cols["_new"][store]:
            ranges_by_col.setdefault(cols[store], []).extend(CLONE_ROW_RANGES_STORE)

    for dst, rngs in ranges_by_col.items():
        # 같은 열에 통합+성수가 겹칠 수 있으니 중복 제거
        for (r0, r1) in sorted(set(rngs)):
            src = dst - 1
            cp(src, dst, r0, r1)
    return reqs


def build_ratio_format_requests(cols) -> list:
    """비율 행 표시형식을 0.0% 로 강제 (대상 열만).

    복사로 승계되지만, 누가 손대거나 새 블록을 만들면 다시 0%/0.00% 로 어긋난다.
    안국 44.2%가 '44%'로 보이면 소수 1자리 기록이 무의미해지므로 매주 다시 박는다.
    """
    reqs = []
    for store in STORES:
        c = cols[store]
        for (r0, r1) in RATIO_FORMAT_ROW_GROUPS:
            reqs.append({"repeatCell": {
                "range": {"sheetId": WEEKLY_TAB_GID,
                          "startRowIndex": r0 - 1, "endRowIndex": r1,
                          "startColumnIndex": c, "endColumnIndex": c + 1},
                "cell": {"userEnteredFormat": {"numberFormat": RATIO_NUMBER_FORMAT}},
                "fields": "userEnteredFormat.numberFormat"}})
    return reqs


# =============================================================
# 검증
# =============================================================

def validate_before_write(computed, cols, tolerance=0.005):
    errors = []
    for store in STORES:
        sb = computed.get("_stores", {}).get(store)
        if sb is None:
            errors.append(f"{store}: 데이터 없음 (PayHere 엑셀 확인 필요)")
            continue
        # 시트에 들어갈 '반올림 후' 값 기준으로 검사한다.
        # (국적별 매출 = 매장매출 × 비율 수식이라 합이 1이 아니면 매출이 안 맞는다)
        rs = round(sum(sb["블록4_국적비율"].values()), 6)
        if abs(rs - 1.0) > 1e-6:
            errors.append(f"{store} 국적별 비율 합 {rs*100:.3f}% (반올림 후 100% 아님)")
        if sb["블록3_건단가"]["건단가"] <= 0 or sb["블록3_건단가"]["일평균결제수"] <= 0:
            errors.append(f"{store} 건단가/결제건수 값 이상")

    b1 = computed.get("블록1_총매출", {})
    if not (b1.get("실매출") or 0) > 0:
        errors.append(f"블록1 실매출 값 이상 ({b1.get('실매출')})")
    if not (b1.get("목표") or 0) > 0:
        errors.append(f"블록1 목표 값 이상 ({b1.get('목표')}) — 일간시트 4행 확인")
    b2 = computed.get("블록2_오프라인", {})
    off = b2.get("성수", 0) + b2.get("북촌", 0) + b2.get("한남", 0)
    if abs(off - b2.get("합계", 0)) > 0.5:
        errors.append(f"블록2 합계 불일치: {off:.1f} vs {b2.get('합계'):.1f}")

    for n in cols.get("_notes", []):
        if n.startswith("[경고]"):
            errors.append(n)
    return errors


# =============================================================
# 출력
# =============================================================

def _print_columns(cols, mon):
    print("=== 대상 열 (헤더 라벨 자동 탐색) ===")
    for k in ["통합", "성수", "북촌", "한남"]:
        tag = "신규" if cols["_new"][k] else "기존(덮어씀)"
        name = {"북촌": "북촌(안국)"}.get(k, k)
        print(f"  {name:10s} → {col_letter(cols[k]):>4s}열 "
              f"(지난주 {col_letter(cols['_prev'][k])}) [{tag}]")
    for n in cols["_notes"]:
        print(f"  {n}")
    print()


def _print_computed(computed):
    meta = computed["_meta"]
    ru = meta["rollup"]
    print("[블록1_총매출]  ← 일간시트 주간 롤업 인용")
    if ru["탭"]:
        print(f"  출처: '{ru['탭']}' {ru['열']}열 "
              f"(2행 '{ru['날짜범위']}' / 3행 '{ru['주차']}')")
    print(f"  실매출(39행) : {computed['블록1_총매출']['실매출']}")
    print(f"  목표  (40행) : {computed['블록1_총매출']['목표']}")
    print(f"  (참고) 일별 합계 재계산 : {meta['calc_total']:.1f}\n")

    for bn in ["블록2_오프라인", "블록5_온라인"]:
        print(f"[{bn}]")
        for k, v in computed[bn].items():
            print(f"  {k:10s}: {v:,.2f}" if isinstance(v, float) else f"  {k:10s}: {v}")
        print()

    for store in STORES:
        sb = computed["_stores"].get(store)
        if sb is None:
            print(f"[{store}] (데이터 누락)\n")
            continue
        b3 = sb["블록3_건단가"]
        print(f"[{store} 건단가] 건단가 {b3['건단가']:,}원 · "
              f"일평균 결제수 {b3['일평균결제수']}건")
        print(f"[{store} 국적별 비율]")
        for k, v in sb["블록4_국적비율"].items():
            print(f"  {k:8s}: {v*100:5.2f}%")
        sd = meta["store_data"].get(store)
        if sd:
            print(f"  raw: " + " · ".join(
                f"{c}:{sd['국적별_건수'].get(c,0)}건" for c in
                ["JPN", "TWN", "CHN", "KOR", "SGP", "ETC", "UNKNOWN"]))
            print(f"  영업일 {sd['영업일수']}일 · 총건수 {sd['건수']}건 · "
                  f"PayHere 총판매 {sd['매출']/VALUE_UNIT:.1f}M")
        print()

    if meta["warnings"]:
        print("--- 교차검증 알림 ---")
        for w in meta["warnings"]:
            print(f"  ⚠ {w}")
        print()


def _print_plan(computed, cols, updates):
    print("=== 기록 계획 ===")
    clone_targets = [k for k in ["통합"] + STORES if cols["_new"][k]]
    if clone_targets:
        seen = set()
        for k in clone_targets:
            if cols[k] in seen:
                continue
            seen.add(cols[k])
            print(f"  [1] {col_letter(cols[k]-1)}열 → {col_letter(cols[k])}열 "
                  f"통째 복사(수식/서식 승계)")
    print(f"  [2] 값/헤더 {len(updates)}셀 덮어쓰기")
    print("  [3] 비율 행(190~195·197·200·201) 표시형식 0.0% 강제")
    print("  [4] 수식 셀(달성율·신장율·국적별매출·188·197행)은 복사본 그대로 둠\n")
    for u in updates:
        cell = u["range"].split("!")[1]
        v = u["values"][0][0]
        vs = f"{v:>12,.4f}" if isinstance(v, (int, float)) else f"{str(v):>12s}"
        print(f"  {cell:7s} = {vs}   ({u['label']}) [{u['kind']}]")


# =============================================================
# 모드
# =============================================================

def _prepare(mon, sun):
    svc = get_sheets_service()
    computed = compute_weekly_values(svc, mon, sun)
    cols = detect_columns(svc, mon)
    updates = build_updates(computed, cols, mon, week_date_label(mon))
    return svc, computed, cols, updates


def dry_run_mode(mon, sun, label):
    print(f"=== {label}  ({week_kor_label(mon)} · {week_sublabel(mon)}) "
          f"(월 {mon} ~ 일 {sun}) ===\n")
    svc, computed, cols, updates = _prepare(mon, sun)
    _print_columns(cols, mon)
    _print_computed(computed)
    _print_plan(computed, cols, updates)

    errs = validate_before_write(computed, cols)
    print("\n--- 검증 ---")
    if errs:
        for e in errs:
            print(f"  ❌ {e}")
    else:
        print("  ✓ 통과 (비율합 100% · 오프라인 합계 정합 · 총매출 롤업 확보)")
    print("\n(실제 쓰기: --write)")
    return svc, computed, cols, updates, errs


def compare_mode(mon, sun, label):
    svc, computed, cols, updates = _prepare(mon, sun)
    _print_columns(cols, mon)
    print(f"=== {label} 대상 열 기존값 비교 ===")
    print("  (신규 주차라면 '현재=' 가 전부 비어 있어야 정상)\n")
    got = svc.spreadsheets().values().batchGet(
        spreadsheetId=WEEKLY_SHEET_ID,
        ranges=[u["range"] for u in updates],
        valueRenderOption="FORMATTED_VALUE",
    ).execute()["valueRanges"]
    for u, g in zip(updates, got):
        cell = u["range"].split("!")[1]
        v = u["values"][0][0]
        vs = f"{v:>12,.4f}" if isinstance(v, (int, float)) else f"{str(v):>12s}"
        cur = (g.get("values") or [[""]])[0]
        curval = cur[0] if cur else "(빈칸)"
        print(f"  {cell:7s} {u['label']:26s} 계산={vs}  현재={curval}")


def write_mode(mon, sun, label):
    svc, computed, cols, updates, errs = dry_run_mode(mon, sun, label)
    if errs:
        print("\n❌ 검증 실패 — 쓰기 중단")
        return

    # [1] 새 열이면 지난주 열 통째 복사 (수식/서식 승계)
    clone = build_clone_requests(cols)
    if clone:
        svc.spreadsheets().batchUpdate(
            spreadsheetId=WEEKLY_SHEET_ID, body={"requests": clone}).execute()
        print(f"\n✓ [1] 지난주 열 복사 {len(clone)}구간 (수식/서식 승계)")
    else:
        print("\n· [1] 기존 열 재기록 — 복사 생략")

    # [2] 값/헤더/수식 덮어쓰기
    res = svc.spreadsheets().values().batchUpdate(
        spreadsheetId=WEEKLY_SHEET_ID,
        body={"valueInputOption": "USER_ENTERED",
              "data": [{"range": u["range"], "values": u["values"]} for u in updates]},
    ).execute()
    print(f"✓ [2] {res.get('totalUpdatedCells', 0)}셀 기록 "
          f"(통합/성수 {col_letter(cols['통합'])} · 안국 {col_letter(cols['북촌'])} "
          f"· 한남 {col_letter(cols['한남'])})")

    # [3] 비율 행 표시형식 0.0% 강제
    fmt = build_ratio_format_requests(cols)
    svc.spreadsheets().batchUpdate(
        spreadsheetId=WEEKLY_SHEET_ID, body={"requests": fmt}).execute()
    print(f"✓ [3] 비율 행 표시형식 0.0% 적용 ({len(fmt)}구간)")

    # [4] 사후 검증 — 수식 셀이 살아있는지 확인
    verify_written(svc, cols)


def verify_written(svc, cols):
    """쓰기 후 수식 셀이 살아있는지 실제로 읽어서 확인 (인수인계 안전장치)."""
    checks = []
    u = col_letter(cols["통합"])
    for r in [41, 42, 83, 85, 274, 275, 276]:
        checks.append((f"'{WEEKLY_TAB}'!{u}{r}", f"통합 {r}행"))
    for store in STORES:
        c = col_letter(cols[store])
        for r in [126, 127, 181, 184, 188, 197]:
            checks.append((f"'{WEEKLY_TAB}'!{c}{r}", f"{store} {r}행"))
    got = svc.spreadsheets().values().batchGet(
        spreadsheetId=WEEKLY_SHEET_ID,
        ranges=[c[0] for c in checks], valueRenderOption="FORMULA",
    ).execute()["valueRanges"]
    bad = []
    for (rng, name), g in zip(checks, got):
        v = (g.get("values") or [[""]])
        v = v[0][0] if v and v[0] else ""
        if not str(v).startswith("="):
            bad.append(f"{name} ({rng.split('!')[1]}) = {v!r}")
    print("✓ [4] 수식 셀 검증", end=" ")
    if bad:
        print(f"— ⚠ 수식 아님 {len(bad)}건:")
        for b in bad:
            print(f"     {b}")
    else:
        print(f"— 전부 정상 ({len(checks)}셀)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--week", required=True, help="주 시작 월요일 (YYYY-MM-DD)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--compare", action="store_true")
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()

    mon, sun, label = parse_week(args.week)
    if args.compare:
        compare_mode(mon, sun, label)
    elif args.write:
        write_mode(mon, sun, label)
    else:
        dry_run_mode(mon, sun, label)


if __name__ == "__main__":
    main()
