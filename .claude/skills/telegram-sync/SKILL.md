---
name: telegram-sync
description: 텔레그램 3봇 시스템 — 다던져봇(할일 캡처), 오늘의할일봇(발송), 영감창고봇(영감 캡처+조회). "텔레그램 동기화", "텔레그램 할일", "telegram sync", "영감", "다던져봇", "영감창고봇" 등 언급 시 자동 실행. ※ Daily Briefing/Inbox/단순 전송은 telegram-handler 사용.
triggers:
  - "텔레그램 동기화"
  - "텔레그램 할일"
  - "telegram sync"
  - "영감"
  - "영감 저장"
  - "영감 보여줘"
  - "다던져봇"
  - "영감창고봇"
  - "오늘의할일봇"
allowed-tools: Bash, Read, Edit
---

# Telegram 3봇 Sync Skill

3개 텔레그램 봇을 용도별로 운용하는 DM 시스템.

## 아키텍처

```
┌─────────────┐  ┌─────────────┐  ┌─────────────┐
│  다던져봇    │  │ 오늘의할일봇 │  │  영감창고봇  │
│  (DUMP)     │  │  (TODAY)    │  │ (INSPIRE)   │
│ User→Bot    │  │ Bot→User    │  │ User↔Bot    │
│ 별도 토큰    │  │ 별도 토큰    │  │ 별도 토큰    │
└──────┬──────┘  └──────┬──────┘  └──────┬──────┘
       │                │                │
       ▼                ▼                ▼
   active-todos.md   send only     inspiration-inbox.md
   📥 Inbox                        + images/
```

**봇 3개** (각각 다른 토큰) + **DM 3개** (각각 다른 chat_id)

## Prerequisites

- 봇 3개의 토큰 (BotFather에서 각각 발급):
  - `TELEGRAM_BOT_TOKEN_DUMP` — 다던져봇
  - `TELEGRAM_BOT_TOKEN_TODAY` — 오늘의할일봇
  - `TELEGRAM_BOT_TOKEN_INSPIRE` — 영감창고봇
- 봇 3개의 DM chat_id:
  - `TELEGRAM_CHAT_ID_DUMP` — 다던져봇 DM
  - `TELEGRAM_CHAT_ID_TODAY` — 오늘의할일봇 DM
  - `TELEGRAM_CHAT_ID_INSPIRE` — 영감창고봇 DM
- 하위호환: `TELEGRAM_BOT_TOKEN` → DUMP fallback, `TELEGRAM_CHAT_ID` → DUMP fallback
- `GEMINI_API_KEY` — 영감창고 이미지 OCR용 (선택)
- `requests` 파이썬 패키지

## 채널별 동작

### 1. 다던져봇 (DUMP) — 할일 캡처

- **방향**: User → Bot (DM)
- 모든 메시지 = todo (접두사 불필요)
- 저장: `active-todos.md` 📥 Inbox
- 우선순위 감지: `!!`/`[긴급]` → urgent, `!`/`[중요]` → high, `[나중에]` → low

### 2. 오늘의할일봇 (TODAY) — 정리된 할일 발송

- **방향**: Bot → User (DM, 발송 전용)
- `/teletodo` 명령으로 실행
- Today 할일 + urgent Inbox + Google Calendar 집계

### 3. 영감창고봇 (INSPIRE) — 영감 캡처 + 조회

- **방향**: User ↔ Bot (DM)
- 텍스트/링크 → `inspiration-inbox.md`에 날짜별 저장
- 이미지 → 다운로드 + Gemini OCR → 이미지+텍스트 함께 저장
- `영감` 입력 → Claude에서 최근 영감 목록 표시

## Workflow

### fetch — 새 메시지 가져오기

```bash
# DUMP + INSPIRE 둘 다 fetch
python3 .claude/skills/telegram-sync/scripts/telegram_sync.py fetch

# DUMP만 fetch
python3 .claude/skills/telegram-sync/scripts/telegram_sync.py fetch dump

# INSPIRE만 fetch
python3 .claude/skills/telegram-sync/scripts/telegram_sync.py fetch inspire
```

JSON 출력:
```json
{"synced": 5, "todos": [...], "inspirations": [...], "skipped": 0}
```

### send — 봇별 메시지 발송

```bash
python3 .claude/skills/telegram-sync/scripts/telegram_sync.py send today "메시지"
python3 .claude/skills/telegram-sync/scripts/telegram_sync.py send dump "메시지"
python3 .claude/skills/telegram-sync/scripts/telegram_sync.py send inspire "메시지"
python3 .claude/skills/telegram-sync/scripts/telegram_sync.py send "메시지"  # dump fallback
```

### status — 상태 확인

```bash
python3 .claude/skills/telegram-sync/scripts/telegram_sync.py status
```

### whoami — Chat ID 확인 (초기 셋업)

```bash
python3 .claude/skills/telegram-sync/scripts/telegram_sync.py whoami
```

3개 봇 각각의 이름, chat_id, 설정 상태를 표시.

## 저장 위치

| 채널 | 저장 위치 |
|------|-----------|
| 다던져봇 | `40-personal/46-todos/active-todos.md` 📥 Inbox |
| 오늘의할일봇 | 발송 전용 (저장 없음) |
| 영감창고봇 텍스트 | `40-personal/45-ideas/inspiration/inspiration-inbox.md` |
| 영감창고봇 이미지 | `40-personal/45-ideas/inspiration/images/` |

## 결과 리포트

동기화 완료 후 사용자에게 보고:
- 추가된 할일 수 + 각 항목
- 캡처된 영감 수 + 각 항목
- urgent/high 할일이 있으면 Today 이동 제안

## 에러 처리

- 환경변수 미설정: 셋업 가이드 안내
- 네트워크 에러: 에러 메시지 출력
- 새 메시지 없음: "동기화할 새 메시지가 없습니다" 출력
