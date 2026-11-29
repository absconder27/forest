---
name: "source-command-teletodo"
description: "Migrated source command `teletodo`"
---

# source-command-teletodo

Use this skill when the user asks to run the migrated source command `teletodo`.

## Command Template

# /teletodo - 오늘의 할일 텔레그램 발송

오늘 할일을 집계하여 "오늘의할일봇"으로 DM 발송합니다.

## 실행

### Step 1: 할일 수집

`40-personal/46-todos/active-todos.md` 파일을 읽어서:
- 🔥 Today 섹션의 모든 할일
- 📥 Inbox 중 urgent/high 우선순위 항목

### Step 2: 오늘 일정 조회

```bash
~/local/bin/gws calendar events list --from today --to today
```

### Step 3: Markdown 메시지 포맷팅

아래 형식으로 구성:

```
📋 *오늘의 할일* (YYYY-MM-DD)

🔥 *Today*
- [ ] 할일1
- [ ] 할일2

⚡ *긴급 Inbox*
- [ ] urgent 항목

📅 *오늘 일정*
- 10:00 미팅명
- 14:00 일정명
```

### Step 4: 텔레그램 발송

```bash
python3 .Codex/skills/telegram-sync/scripts/telegram_sync.py send today "포맷된 메시지"
```

### Step 5: 결과 보고

- 발송 성공: "오늘의 할일이 텔레그램에 발송되었습니다" + 요약
- 발송 실패: 에러 메시지 + 환경변수 확인 안내
- 할일 없음: "오늘 할일이 없습니다" 안내
