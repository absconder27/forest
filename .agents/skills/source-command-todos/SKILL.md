---
name: "source-command-todos"
description: "Migrated source command `todos`"
---

# source-command-todos

Use this skill when the user asks to run the migrated source command `todos`.

## Command Template

# /todos - Todo List Viewer & Manager

저장된 모든 Todo를 다양한 방식으로 조회하고 관리하는 커맨드입니다.
실행할 때마다 텔레그램 메시지와 이메일에서 할 일을 자동으로 수집합니다.

## 사용법

```
/todos              # 전체 Todo 보기
/todos today        # 오늘 할 일만
/todos project      # 프로젝트별 그룹화
/todos overdue      # 1주일 이상 된 것들
/todos stats        # Todo 통계
```

## 실행 흐름 (매번 자동 실행)

### Step 0: 자동 수집 (텔레그램 + 이메일)

**0-1. 텔레그램 비서봇 메시지 수집**
1. `./00-system/02-scripts/gws/venv/bin/python3 ./00-system/02-scripts/telegram/telegram_api.py fetch` 실행
2. JSON 배열 파싱 (각 메시지에 text, date, category 포함)
3. 새 메시지가 있으면 `pkm/40-personal/43-todos/active-todos.md`의 "📥 Inbox" 섹션에 추가:
   - category가 `["todo", "내용"]` → `- [ ] 내용`
   - category가 `["link", "URL"]` → `- [ ] [링크] 텍스트`
   - category가 `["note", "메모"]` → `- [ ] 메모: 내용`
   - 메타데이터: `added: YYYY-MM-DD HH:MM`, `source: telegram`
4. 수집 결과 간략히 표시: "텔레그램: N건 수집"

**0-2. 최근 1주일 이메일에서 할 일 추출**
1. GWS Gmail API로 최근 7일 메일 조회:
   ```python
   import sys
   sys.path.insert(0, '00-system/02-scripts/gws')
   from gws_auth import get_service

   service = get_service('gmail')
   from datetime import datetime, timedelta
   after_date = (datetime.now() - timedelta(days=7)).strftime('%Y/%m/%d')
   results = service.users().messages().list(
       userId='me',
       q=f'after:{after_date} is:unread -category:promotions -category:social',
       maxResults=30
   ).execute()
   ```
2. 각 메일의 제목, 발신자, 날짜를 확인
3. 다음 기준으로 "처리 필요한 할 일"을 판단:
   - 요청/승인/결재/확인이 필요한 메일 (제목에 "요청", "승인", "확인", "회신", "검토", "결재" 등)
   - 팀원이나 외부 파트너가 보낸 업무 관련 메일
   - 제외: 자동 알림, 뉴스레터, 마케팅 메일, 서원이 처리할 것들
4. 할 일로 판단된 메일을 별도 섹션으로 표시 (active-todos.md에는 저장하지 않고 출력만):
   ```
   📧 이메일 기반 할 일 (최근 7일)
   - [ ] [발신자] 제목 (날짜)
   - [ ] [발신자] 제목 (날짜)
   ```
5. 이메일 할 일은 매번 새로 조회하므로 파일에 중복 저장하지 않음
6. 메일 조회 실패 시 무시하고 나머지 Todo만 표시

### Step 1: 인자 파싱 (`today`, `project`, `overdue`, `stats`)
### Step 2: `active-todos.md` 파일 읽기
### Step 3: 인자에 따라 필터링/그룹화
### Step 4: 보기 좋게 포맷팅
### Step 5: 추가 제안 생성
### Step 6: 출력

## 출력 형식

### `/todos` (기본 - 전체 보기)

```markdown
# 📋 전체 Todo 목록

## 📧 이메일 기반 할 일 (최근 7일) - N건
- [ ] [고은지] 한남점 인테리어 시안 검토 요청 (03-15)
- [ ] [류새봄] 굿즈 디자인 최종 확인 (03-14)

## 📱 텔레그램 신규 수집 - N건
- [ ] 버터떡 구매 (telegram, 03-15)

---

## 📥 Inbox (처리 안 한 것들) - N개
- [ ] 항목...

## 🎯 Today (오늘 할 일) - N개
...

## ⚠️ Overdue (1주일 이상) - N개
...

---
💡 Tip: /todos today 로 오늘 할 일만 볼 수 있습니다.
```

### `/todos today` (오늘 할 일)

**로직:**
1. active-todos.md 읽기
2. "🎯 Today" 섹션 추출
3. 우선순위별로 정렬 (high → normal → low)
4. 이메일 할 일도 함께 표시

### `/todos project` (프로젝트별)

**로직:**
1. active-todos.md의 모든 Todo 읽기
2. `project:` 필드로 그룹화
3. 프로젝트별로 표시

### `/todos overdue` (오래된 것들)

**로직:**
1. 모든 Todo의 `added:` 필드 체크
2. 현재 시간 - 추가 시간 > 7일인 것 필터링
3. 오래된 순으로 정렬

### `/todos stats` (통계)

**로직:**
1. 전체 Todo 개수 집계
2. 우선순위별, 프로젝트별, 상태별 통계

## 추가 기능

### Auto-cleanup (자동 정리)
- 완료된 Todo (`[x]`)를 자동 감지
- `completed-todos.md`로 이동
- 월별로 아카이빙

### Smart Suggestions (똑똑한 제안)
```
💡 제안:
- "제안서 마감" - 2일 지남, 오늘 처리하시겠어요?
- "marketing" 관련 Todo 3개 - 한 번에 처리하면 효율적일 것 같아요
```

**파일 경로:**
- 읽기: `pkm/40-personal/43-todos/active-todos.md`
- 아카이브: `pkm/40-personal/43-todos/completed-todos.md`
