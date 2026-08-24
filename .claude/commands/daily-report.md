---
description: 일간 매출 보고서 생성 및 내 메일로 발송
allowed-tools: Read, Write, Edit, Bash
---

일간 매출 보고서를 생성하고 내 메일(forest@grandeclipfnb.com)로 발송합니다.
규림님이 메일에서 그래프 삽입/수정 후 경영진에게 직접 전달합니다.

**인자**: $ARGUMENTS (선택)
- 비어있으면: 어제 날짜 기준
- 날짜 (예: 2026-03-15): 해당 날짜 기준

**수행할 작업:**

1. 먼저 `--send-email` 없이 실행해서 내용을 확인:
   ```
   ./00-system/02-scripts/gws/venv/bin/python3 ./00-system/02-scripts/gws/daily_sales_report.py --date {날짜}
   ```
   - 인자가 비어있으면 `--date` 생략 (어제 자동)

2. **매출이 0원이면 발송하지 말 것.** 0원은 코드 문제가 아니라 소스 시트에 그날 실적이 아직 입력 안 된 것.
   - 이 경우 데이터가 있는 가장 최근 날짜를 찾아(보통 하루 전) 사용자에게 알리고 어느 날짜로 보낼지 확인.
   - 소스 시트에서 매장 매출 행(성수점/안국점/한남점 매출)의 최신 입력 날짜를 직접 확인하면 빠름.

3. 내용이 정상이면 `--send-email`을 붙여 발송:
   ```
   ./00-system/02-scripts/gws/venv/bin/python3 ./00-system/02-scripts/gws/daily_sales_report.py --date {날짜} --send-email
   ```

4. 결과 표시:
   - 생성된 리포트 텍스트 + 발송 완료(Message ID)
   - "(그래프)" 표시된 곳에 스크린샷을 넣으라고 안내

---

## 데이터 소스 (스크립트 내 상수)

- **일간 매출** `DAILY_REPORT_ID` = `1fIKnGyo2RwdcEdQVK-HDpev0UKpPjFShmcMLf6waNj0`
  (`[뉴믹스] 일간 보고 지표 템플릿 _ 2026`) — 온라인·오프라인·면세·ROAS 전부 여기서 읽음
- **주간 외국인 비중** `WEEKLY_REPORT_SHEET_ID` = `1CyFb9bI5HSdh76kNgHNEDYbi0ThrASU8gDSvWE9Y1P0`
  (`[뉴믹스] 주간 보고 지표 템플릿 _ 2026`, `주간자료` 탭) — 현재 리포트 본문엔 미표시(성수만 있어 제외함)

소스 시트가 또 바뀌면 위 두 상수만 교체하면 됨. 두 시트는 서로 다른 파일.

## 형식 규칙

- 매장 블록은 `매출 / 건단가 / 결제건수 / (그래프) / (그래프)` 순, 그 외 줄 추가하지 않음.
- 외국인 매출 비중 줄은 **표시하지 않음** (2026-07 사용자 결정). 데이터 읽는 코드는 남아있어 필요 시 복구 가능.
- 값이 없는 항목은 "(수동 입력)"으로 표기됨 — 시트에 값 들어오면 자동 반영.
