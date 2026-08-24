#!/usr/bin/env python3
"""
인사발령공고 구글 문서 생성 스크립트

표준 인사발령공고 양식을 그대로 재현한 Google Docs 문서를 새로 만든다.
기존 문서는 절대 수정하지 않고 항상 새 문서를 생성한다.

사용법:
    python3 create_hr_notice_doc.py                     # 빈 양식(템플릿) 생성
    python3 create_hr_notice_doc.py --config data.json  # 값 채워서 생성

data.json 예시:
    {
      "notice_no": "2026-01",
      "title": "보직(변경) 인사발령",
      "order_date": "2026년 09월 01일",
      "order_type": "승진",
      "orderer": "김수민",
      "rows": [["주임 ▶ 책임", "마케팅팀", "김수민"]],
      "issue_date": "2026년 08월 25일",
      "company": "그란데클립 에프앤비 코리아 유한책임회사"
    }
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Optional, Tuple

sys.path.insert(0, str(Path(__file__).parent))
from gws_auth import get_service  # noqa: E402

FONT = "Noto Sans KR"

DEFAULT = {
    "notice_no": "○○○",
    "title": "보직(변경) 인사발령",
    "order_date": "20○○년 ○○월 ○○일",
    "order_type": "보직(변경)",
    "orderer": "김철수",
    "rows": [["대리 ▶ 과장", "총무팀", "김철수"]],
    "issue_date": "20○○년 ○○월 ○○일",
    "company": "(주)○○기업",
    "header": ["보직변경사항", "부서명", "성    명"],
    "col_widths": [220, 130, 110],
    "logo": "LOGO",
}


def build_parts(cfg: dict) -> Tuple[str, str]:
    """표 앞부분과 뒷부분 텍스트를 만든다."""
    lines_before = [
        f"공고번호 : {cfg['notice_no']}",
        "",
        "",
        cfg["logo"],
        "인사발령공고",
        "",
        "",
        f"제 목 : {cfg['title']}",
        "",
        "",
        "",
        "아래와 같이 인사발령 되었음을 통보합니다.",
        "",
        "",
        "",
        f"– 발령일자 : {cfg['order_date']}",
        f"– 발령내용 : {cfg['order_type']}",
        f"– 발 령 자 : {cfg['orderer']}",
        "",
    ]
    # 표가 길어지면 하단 여백을 줄여 1페이지를 유지한다 (표 1행 기준 빈 줄 7개)
    gap = max(1, 7 - 2 * (len(cfg["rows"]) - 1))
    lines_after = [""] * gap + [cfg["issue_date"], "", "", cfg["company"]]
    return "\n".join(lines_before) + "\n", "\n".join(lines_after) + "\n"


def find_range(doc: dict, needle: str, last: bool = False) -> Optional[Tuple[int, int]]:
    """본문에서 문자열의 (시작, 끝) 인덱스를 찾는다. 표 내부는 제외."""
    hit = None
    for el in doc["body"]["content"]:
        para = el.get("paragraph")
        if not para:
            continue
        for run in para.get("elements", []):
            tr = run.get("textRun")
            if not tr:
                continue
            pos = tr["content"].find(needle)
            if pos != -1:
                start = run["startIndex"] + pos
                hit = (start, start + len(needle))
                if not last:
                    return hit
    return hit


def para_range(doc: dict, needle: str, last: bool = False) -> Optional[Tuple[int, int]]:
    """문자열이 포함된 문단 전체의 (시작, 끝) 인덱스를 찾는다.

    발령일자와 하단 작성일이 같은 문자열일 수 있으므로 last=True로 마지막 문단을 고른다.
    """
    hit = None
    for el in doc["body"]["content"]:
        para = el.get("paragraph")
        if not para:
            continue
        text = "".join(
            r["textRun"]["content"] for r in para.get("elements", []) if "textRun" in r
        )
        if needle in text:
            hit = (el["startIndex"], el["endIndex"])
            if not last:
                return hit
    return hit


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", help="값을 채운 JSON 파일 경로")
    ap.add_argument("--name", help="문서 제목 (기본: 인사발령공고)")
    args = ap.parse_args()

    cfg = dict(DEFAULT)
    if args.config:
        cfg.update(json.loads(Path(args.config).read_text(encoding="utf-8")))

    docs = get_service("docs")
    drive = get_service("drive")

    doc_title = args.name or "인사발령공고"
    doc_id = docs.documents().create(body={"title": doc_title}).execute()["documentId"]
    print(f"문서 생성: {doc_id}")

    before, after = build_parts(cfg)

    # 1. 본문 텍스트 삽입
    docs.documents().batchUpdate(
        documentId=doc_id,
        body={"requests": [{"insertText": {"location": {"index": 1}, "text": before + after}}]},
    ).execute()

    # 2. 표 삽입 (표 앞부분 텍스트 바로 뒤)
    n_rows = len(cfg["rows"]) + 1
    n_cols = len(cfg["header"])
    docs.documents().batchUpdate(
        documentId=doc_id,
        body={
            "requests": [
                {
                    "insertTable": {
                        "location": {"index": 1 + len(before)},
                        "rows": n_rows,
                        "columns": n_cols,
                    }
                }
            ]
        },
    ).execute()

    # 3. 표 셀 채우기 (인덱스 밀림 방지를 위해 역순 삽입)
    doc = docs.documents().get(documentId=doc_id).execute()
    table = next(el["table"] for el in doc["body"]["content"] if "table" in el)
    cell_values = [cfg["header"]] + cfg["rows"]

    reqs = []
    for r in range(n_rows - 1, -1, -1):
        for c in range(n_cols - 1, -1, -1):
            idx = table["tableRows"][r]["tableCells"][c]["content"][0]["startIndex"]
            reqs.append({"insertText": {"location": {"index": idx}, "text": cell_values[r][c]}})
    docs.documents().batchUpdate(documentId=doc_id, body={"requests": reqs}).execute()

    # 4. 서식 적용
    doc = docs.documents().get(documentId=doc_id).execute()
    reqs = []

    def style_text(needle, _last=False, **fields):
        rng = find_range(doc, needle, last=_last)
        if not rng:
            return
        reqs.append(
            {
                "updateTextStyle": {
                    "range": {"startIndex": rng[0], "endIndex": rng[1]},
                    "textStyle": fields,
                    "fields": ",".join(fields),
                }
            }
        )

    def align(needle, alignment, last=False):
        rng = para_range(doc, needle, last=last)
        if not rng:
            return
        reqs.append(
            {
                "updateParagraphStyle": {
                    "range": {"startIndex": rng[0], "endIndex": rng[1]},
                    "paragraphStyle": {"alignment": alignment},
                    "fields": "alignment",
                }
            }
        )

    # 전체 줄 간격 100%
    body_end = doc["body"]["content"][-1]["endIndex"] - 1
    reqs.append(
        {
            "updateParagraphStyle": {
                "range": {"startIndex": 1, "endIndex": body_end},
                "paragraphStyle": {"lineSpacing": 100, "spaceAbove": {"magnitude": 0, "unit": "PT"},
                                   "spaceBelow": {"magnitude": 0, "unit": "PT"}},
                "fields": "lineSpacing,spaceAbove,spaceBelow",
            }
        }
    )

    # 전체 폰트
    reqs.append(
        {
            "updateTextStyle": {
                "range": {"startIndex": 1, "endIndex": doc["body"]["content"][-1]["endIndex"] - 1},
                "textStyle": {
                    "weightedFontFamily": {"fontFamily": FONT},
                    "fontSize": {"magnitude": 10, "unit": "PT"},
                },
                "fields": "weightedFontFamily,fontSize",
            }
        }
    )

    style_text(f"공고번호 : {cfg['notice_no']}", fontSize={"magnitude": 10, "unit": "PT"})
    align(f"공고번호 : {cfg['notice_no']}", "END")

    style_text(
        cfg["logo"],
        fontSize={"magnitude": 14, "unit": "PT"},
        foregroundColor={"color": {"rgbColor": {"red": 0.4, "green": 0.4, "blue": 0.4}}},
    )
    style_text("인사발령공고", bold=True, fontSize={"magnitude": 22, "unit": "PT"})
    style_text("제 목 :", bold=True, fontSize={"magnitude": 11, "unit": "PT"})
    style_text(cfg["title"], bold=True, fontSize={"magnitude": 11, "unit": "PT"})

    align("아래와 같이 인사발령 되었음을 통보합니다.", "CENTER")
    align(cfg["issue_date"], "CENTER", last=True)
    align(cfg["company"], "CENTER", last=True)
    style_text(cfg["company"], _last=True, bold=True, fontSize={"magnitude": 11, "unit": "PT"})

    # 표: 전체 가운데 정렬 + 헤더 굵게
    table = next(el["table"] for el in doc["body"]["content"] if "table" in el)
    for r, row in enumerate(table["tableRows"]):
        for cell in row["tableCells"]:
            s, e = cell["content"][0]["startIndex"], cell["content"][0]["endIndex"]
            reqs.append(
                {
                    "updateParagraphStyle": {
                        "range": {"startIndex": s, "endIndex": e},
                        "paragraphStyle": {"alignment": "CENTER"},
                        "fields": "alignment",
                    }
                }
            )
            if r == 0:
                reqs.append(
                    {
                        "updateTextStyle": {
                            "range": {"startIndex": s, "endIndex": e},
                            "textStyle": {"bold": True},
                            "fields": "bold",
                        }
                    }
                )

    # 표 열 너비
    t_start = next(el["startIndex"] for el in doc["body"]["content"] if "table" in el)
    widths = cfg.get("col_widths") or [460 / n_cols] * n_cols
    for col, width in enumerate(widths):
        reqs.append(
            {
                "updateTableColumnProperties": {
                    "tableStartLocation": {"index": t_start},
                    "columnIndices": [col],
                    "tableColumnProperties": {
                        "widthType": "FIXED_WIDTH",
                        "width": {"magnitude": width, "unit": "PT"},
                    },
                    "fields": "widthType,width",
                }
            }
        )

    docs.documents().batchUpdate(documentId=doc_id, body={"requests": reqs}).execute()

    meta = drive.files().get(fileId=doc_id, fields="webViewLink").execute()
    print(f"완료: {meta['webViewLink']}")


if __name__ == "__main__":
    main()
