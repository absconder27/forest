---
name: telegram-sync
description: 텔레그램 봇 메시지를 active-todos.md로 동기화. "텔레그램 동기화", "텔레그램 할일", "telegram sync" 등 언급 시 자동 실행.
allowed-tools: Bash, Read, Edit
---

# Telegram → Todo Sync Skill

텔레그램 봇에 보낸 메시지를 `active-todos.md`의 📥 Inbox 섹션으로 동기화합니다.

## Prerequisites

- `TELEGRAM_BOT_TOKEN` 환경변수 (BotFather에서 발급)
- `TELEGRAM_CHAT_ID` 환경변수 (본인 채팅 ID)
- `requests` 파이썬 패키지 (`pip3 install requests`)

## Workflow

사용자가 텔레그램 동기화를 요청하면 다음 순서로 처리합니다:

### Step 1: 새 메시지 가져오기

```bash
python3 .claude/skills/telegram-sync/scripts/telegram_sync.py fetch
```

JSON 출력:
```json
{"synced": 3, "todos": ["할일1", "할일2", "할일3"], "skipped": 0}
```

- Telegram Bot API `getUpdates`로 새 메시지 조회
- `.last_offset` 파일로 중복 방지 (한 번 처리한 메시지는 재조회 안 됨)
- 메시지 파싱: `할일`/`todo` 접두사 제거, 우선순위 자동 감지

### Step 2: active-todos.md에 추가

가져온 메시지를 `40-personal/46-todos/active-todos.md`의 `📥 Inbox` 섹션에 추가:

```markdown
- [ ] [할일 내용]
  - added: 2026-03-16 14:32
  - context: telegram
  - priority: normal
```

**우선순위 감지**:
- `[urgent]`, `[긴급]`, `!!` → urgent
- `[중요]`, `!` → high
- `[나중에]`, `[low]` → low
- 그 외 → normal

### Step 3: 결과 리포트

동기화 완료 후 사용자에게 보고:
- 추가된 할일 수
- 각 할일 내용 + 우선순위
- 필요시 섹션 이동 제안 (urgent → Today 등)

## 기타 커맨드

### 상태 확인
```bash
python3 .claude/skills/telegram-sync/scripts/telegram_sync.py status
```

### Chat ID 확인 (초기 셋업)
```bash
python3 .claude/skills/telegram-sync/scripts/telegram_sync.py whoami
```
봇에 아무 메시지를 보낸 뒤 실행하면 chat_id를 알려줍니다.

## 에러 처리

- 환경변수 미설정: 셋업 가이드 안내
- 네트워크 에러: 에러 메시지 출력
- 새 메시지 없음: "동기화할 새 메시지가 없습니다" 출력
