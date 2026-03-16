# /telegram-sync - Telegram Todo 동기화

텔레그램 봇에 보낸 메시지를 active-todos.md로 동기화합니다.

## 실행

### Step 1: 동기화 실행

```bash
python3 .claude/skills/telegram-sync/scripts/telegram_sync.py fetch
```

### Step 2: 결과 파싱 및 보고

JSON 결과를 파싱하여 사용자에게 보고:

- `synced > 0`: "N개 할일이 📥 Inbox에 추가되었습니다" + 각 항목 나열
- `synced == 0`: "동기화할 새 메시지가 없습니다"
- `error`: 에러 메시지 표시 및 셋업 가이드 안내

### Step 3: 우선순위 기반 제안

urgent/high 우선순위 항목이 있으면:
- "urgent 항목이 있습니다. 🔥 Today로 이동할까요?" 제안
- 사용자 동의 시 active-todos.md에서 해당 항목을 Today 섹션으로 이동

## 환경변수 미설정 시

다음을 안내:
1. `~/.zshenv`에 환경변수 추가:
   ```bash
   export TELEGRAM_BOT_TOKEN="봇토큰"
   export TELEGRAM_CHAT_ID="챗ID"
   ```
2. chat_id 모르면: `python3 .claude/skills/telegram-sync/scripts/telegram_sync.py whoami`
3. `pip3 install requests`
