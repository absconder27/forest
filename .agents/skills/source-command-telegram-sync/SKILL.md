---
name: "source-command-telegram-sync"
description: "Migrated source command `telegram-sync`"
---

# source-command-telegram-sync

Use this skill when the user asks to run the migrated source command `telegram-sync`.

## Command Template

# /telegram-sync - Telegram 3봇 동기화

텔레그램 3개 봇(다던져봇/오늘의할일봇/영감창고봇)의 DM 메시지를 동기화합니다.

## 실행

### Step 1: 동기화 실행

```bash
python3 .Codex/skills/telegram-sync/scripts/telegram_sync.py fetch
```

### Step 2: 결과 파싱 및 보고

JSON 결과를 파싱하여 봇별로 보고:

- **todos** (다던져봇): "N개 할일이 📥 Inbox에 추가되었습니다" + 각 항목 나열
- **inspirations** (영감창고봇): "N개 영감이 캡처되었습니다" + 각 항목 나열
  - 이미지: "[이미지] 캡션 + OCR 미리보기"
  - 텍스트: 원문 표시
- `synced == 0`: "동기화할 새 메시지가 없습니다"
- `error` / `dump_error` / `inspire_error`: 에러 메시지 표시 및 셋업 가이드 안내

### Step 3: 우선순위 기반 제안

urgent/high 우선순위 할일이 있으면:
- "urgent 항목이 있습니다. 🔥 Today로 이동할까요?" 제안
- 사용자 동의 시 active-todos.md에서 해당 항목을 Today 섹션으로 이동

## 메시지 발송

Codex가 텔레그램으로 메시지를 보내야 할 때:

```bash
# 봇별 발송 (각 봇의 토큰으로 발송)
python3 .Codex/skills/telegram-sync/scripts/telegram_sync.py send today "오늘 할일 정리"
python3 .Codex/skills/telegram-sync/scripts/telegram_sync.py send dump "리마인더"
python3 .Codex/skills/telegram-sync/scripts/telegram_sync.py send inspire "영감 메모"

# 기본 발송 (dump 봇)
python3 .Codex/skills/telegram-sync/scripts/telegram_sync.py send "메시지 내용"
```

## 부분 동기화

```bash
# DUMP만 fetch
python3 .Codex/skills/telegram-sync/scripts/telegram_sync.py fetch dump

# INSPIRE만 fetch
python3 .Codex/skills/telegram-sync/scripts/telegram_sync.py fetch inspire
```

## 환경변수 미설정 시

다음을 안내:
1. `~/.zshenv`에 환경변수 추가:
   ```bash
   # 봇 3개 토큰
   export TELEGRAM_BOT_TOKEN_DUMP="다던져봇 토큰"
   export TELEGRAM_BOT_TOKEN_TODAY="오늘의할일봇 토큰"
   export TELEGRAM_BOT_TOKEN_INSPIRE="영감창고봇 토큰"

   # 봇 3개 DM chat_id
   export TELEGRAM_CHAT_ID_DUMP="다던져봇 chat_id"
   export TELEGRAM_CHAT_ID_TODAY="오늘의할일봇 chat_id"
   export TELEGRAM_CHAT_ID_INSPIRE="영감창고봇 chat_id"
   ```
2. chat_id 모르면: `python3 .Codex/skills/telegram-sync/scripts/telegram_sync.py whoami`
3. `pip3 install requests`
