---
description: 오늘 날짜의 Daily Note 생성 또는 열기 (GWS 연동)
allowed-tools: Read, Write, Edit, Bash
---

오늘 날짜의 Daily Note를 생성하거나 열어주세요.

**수행할 작업:**

1. 오늘 날짜 확인 (YYYY-MM-DD, 요일, 어제/내일 날짜, 주차)
2. 파일 경로: `./40-personal/41-daily/YYYY-MM/YYYY-MM-DD.md`
   - 월별 폴더가 없으면 생성
3. **파일이 없으면** → 새로 생성:
   a. Google Calendar에서 오늘 일정 가져오기:
      ```bash
      ~/local/bin/gws calendar events list --params '{"calendarId":"primary","timeMin":"YYYY-MM-DDT00:00:00+09:00","timeMax":"YYYY-MM-DDT23:59:59+09:00","singleEvents":true,"orderBy":"startTime"}'
      ```
   b. 아래 형식으로 파일 생성:

      ```markdown
      # YYYY-MM-DD (요일)

      > 어제: [[YYYY-MM-DD]] | 내일: [[YYYY-MM-DD]] | Week: YYYY-Wxx

      ## 📅 오늘 일정
      | 시간 | 일정 |
      |------|------|
      | 종일 | 일정명 |
      | 09:30 | 일정명 |
      (캘린더에서 가져온 일정을 시간순으로 정리. 없으면 "일정 없음")

      ## 오늘 할 일
      - [ ]
      - [ ]
      - [ ]

      ## 오늘 한 일
      -

      ## 메모
      -

      ## 회고
      -
      ```

4. **파일이 있으면** → 현재 내용 표시
   - 단, "오늘 일정" 섹션이 비어있거나 없으면 Google Calendar에서 가져와서 업데이트
