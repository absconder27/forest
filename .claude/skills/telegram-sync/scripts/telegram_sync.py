#!/usr/bin/env python3
"""Telegram → Todo 동기화 스크립트.

Usage:
    python3 telegram_sync.py fetch    # 새 메시지 → active-todos.md
    python3 telegram_sync.py status   # 마지막 동기화 시각, 미처리 건수
    python3 telegram_sync.py whoami   # chat_id 확인 (초기 셋업)
"""

import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

import requests

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
WORKSPACE_DIR = SKILL_DIR.parent.parent.parent  # .claude/skills/telegram-sync -> workspace root
TODOS_FILE = WORKSPACE_DIR / "40-personal" / "46-todos" / "active-todos.md"
LAST_OFFSET_FILE = SKILL_DIR / ".last_offset"
LAST_SYNC_FILE = SKILL_DIR / ".last_sync"

API_BASE = "https://api.telegram.org/bot{token}"


def get_env():
    """환경변수에서 봇 토큰과 채팅 ID 읽기."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    if not token:
        print(json.dumps({
            "error": "TELEGRAM_BOT_TOKEN 환경변수가 설정되지 않았습니다.",
            "setup": "~/.zshenv에 export TELEGRAM_BOT_TOKEN=\"봇토큰\" 추가"
        }))
        sys.exit(1)
    return token, chat_id


def api_call(token, method, params=None):
    """Telegram Bot API 호출."""
    url = f"{API_BASE.format(token=token)}/{method}"
    resp = requests.get(url, params=params, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    if not data.get("ok"):
        raise RuntimeError(f"Telegram API error: {data}")
    return data["result"]


def read_last_offset():
    """마지막 처리된 update_id 읽기."""
    if LAST_OFFSET_FILE.exists():
        return int(LAST_OFFSET_FILE.read_text().strip())
    return 0


def save_last_offset(offset):
    """마지막 처리된 update_id 저장."""
    LAST_OFFSET_FILE.write_text(str(offset))


def save_last_sync(count):
    """마지막 동기화 시각 및 건수 저장."""
    LAST_SYNC_FILE.write_text(json.dumps({
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "synced": count
    }))


def parse_priority(text):
    """메시지에서 우선순위 감지 및 제거.

    Returns: (cleaned_text, priority)
    """
    priority = "normal"

    # urgent: [urgent], [긴급], !!
    if re.search(r'\[urgent\]|\[긴급\]', text, re.IGNORECASE):
        text = re.sub(r'\s*\[(urgent|긴급)\]\s*', ' ', text, flags=re.IGNORECASE)
        priority = "urgent"
    elif text.startswith("!!") or " !!" in text:
        text = text.replace("!!", "", 1)
        priority = "urgent"
    # high: [중요], [high], single !
    elif re.search(r'\[중요\]|\[high\]', text, re.IGNORECASE):
        text = re.sub(r'\s*\[(중요|high)\]\s*', ' ', text, flags=re.IGNORECASE)
        priority = "high"
    elif text.startswith("!") or " !" in text:
        # single ! but not !! (already handled)
        text = re.sub(r'(?<!\!)!(?!\!)', '', text, count=1)
        priority = "high"
    # low: [나중에], [low]
    elif re.search(r'\[나중에\]|\[low\]', text, re.IGNORECASE):
        text = re.sub(r'\s*\[(나중에|low)\]\s*', ' ', text, flags=re.IGNORECASE)
        priority = "low"

    return text.strip(), priority


def parse_message(text):
    """메시지 텍스트를 할일 내용으로 파싱.

    Returns: (todo_text, priority)
    """
    # 접두사 제거: 할일, todo
    text = re.sub(r'^(할일|todo)\s*[:：]?\s*', '', text, flags=re.IGNORECASE).strip()

    # 우선순위 감지
    text, priority = parse_priority(text)

    return text, priority


def format_todo(text, priority, timestamp):
    """할일을 마크다운 포맷으로 변환."""
    lines = [
        f"- [ ] {text}",
        f"  - added: {timestamp}",
        f"  - context: telegram",
        f"  - priority: {priority}",
    ]
    return "\n".join(lines)


def ensure_inbox_section(content):
    """active-todos.md에 📥 Inbox 섹션이 없으면 추가."""
    if "## 📥 Inbox" in content:
        return content

    # 🔥 Today 위에 삽입
    if "## 🔥 Today" in content:
        return content.replace(
            "## 🔥 Today",
            "## 📥 Inbox\n\n\n## 🔥 Today"
        )

    # Today 섹션도 없으면 맨 위 헤더 다음에 추가
    lines = content.split("\n")
    insert_idx = 0
    for i, line in enumerate(lines):
        if line.startswith("# ") or line.startswith("> "):
            insert_idx = i + 1
        else:
            if insert_idx > 0:
                break
    lines.insert(insert_idx, "\n## 📥 Inbox\n")
    return "\n".join(lines)


def add_todos_to_file(todos):
    """active-todos.md의 Inbox 섹션에 할일 추가."""
    content = TODOS_FILE.read_text()
    content = ensure_inbox_section(content)

    # Inbox 섹션 끝 찾기 (다음 ## 전까지)
    lines = content.split("\n")
    inbox_idx = None
    next_section_idx = None

    for i, line in enumerate(lines):
        if line.strip() == "## 📥 Inbox":
            inbox_idx = i
        elif inbox_idx is not None and line.startswith("## ") and i > inbox_idx:
            next_section_idx = i
            break

    if inbox_idx is None:
        print(json.dumps({"error": "📥 Inbox 섹션을 찾을 수 없습니다"}))
        sys.exit(1)

    # 삽입 위치: 다음 섹션 바로 전 (빈 줄 포함)
    insert_idx = next_section_idx if next_section_idx else len(lines)

    # 삽입할 내용
    todo_block = "\n".join(todos) + "\n"
    lines.insert(insert_idx, todo_block)

    TODOS_FILE.write_text("\n".join(lines))


def cmd_fetch():
    """새 메시지를 가져와서 active-todos.md에 추가."""
    token, chat_id = get_env()

    last_offset = read_last_offset()
    params = {"timeout": 0, "allowed_updates": json.dumps(["message"])}
    if last_offset > 0:
        params["offset"] = last_offset + 1

    updates = api_call(token, "getUpdates", params)

    if not updates:
        print(json.dumps({"synced": 0, "message": "동기화할 새 메시지가 없습니다"}))
        return

    # chat_id 필터 (설정된 경우)
    if chat_id:
        chat_id_int = int(chat_id)
        updates = [u for u in updates if u.get("message", {}).get("chat", {}).get("id") == chat_id_int]

    todos = []
    todo_texts = []
    skipped = 0
    max_offset = last_offset

    for update in updates:
        update_id = update["update_id"]
        max_offset = max(max_offset, update_id)

        msg = update.get("message", {})
        text = msg.get("text", "").strip()

        if not text:
            skipped += 1
            continue

        timestamp = datetime.fromtimestamp(msg["date"]).strftime("%Y-%m-%d %H:%M")
        todo_text, priority = parse_message(text)

        if not todo_text:
            skipped += 1
            continue

        todos.append(format_todo(todo_text, priority, timestamp))
        todo_texts.append({"text": todo_text, "priority": priority})

    if todos:
        add_todos_to_file(todos)

    save_last_offset(max_offset)
    save_last_sync(len(todos))

    print(json.dumps({
        "synced": len(todos),
        "todos": todo_texts,
        "skipped": skipped,
    }, ensure_ascii=False))


def cmd_status():
    """마지막 동기화 상태 확인."""
    token, _ = get_env()

    # 마지막 동기화 시각
    sync_info = {}
    if LAST_SYNC_FILE.exists():
        sync_info = json.loads(LAST_SYNC_FILE.read_text())

    # 미처리 건수 확인
    last_offset = read_last_offset()
    params = {"timeout": 0, "allowed_updates": json.dumps(["message"])}
    if last_offset > 0:
        params["offset"] = last_offset + 1

    updates = api_call(token, "getUpdates", params)
    pending = len(updates)

    print(json.dumps({
        "last_sync": sync_info.get("timestamp", "없음"),
        "last_synced_count": sync_info.get("synced", 0),
        "pending": pending,
    }, ensure_ascii=False))


def cmd_whoami():
    """chat_id 확인용. 봇에 메시지를 보낸 후 실행."""
    token, _ = get_env()

    updates = api_call(token, "getUpdates", {"timeout": 0})

    if not updates:
        print(json.dumps({
            "message": "메시지가 없습니다. 봇에 아무 메시지를 보낸 후 다시 실행하세요."
        }, ensure_ascii=False))
        return

    chats = {}
    for update in updates:
        msg = update.get("message", {})
        chat = msg.get("chat", {})
        chat_id = chat.get("id")
        if chat_id and chat_id not in chats:
            chats[chat_id] = {
                "chat_id": chat_id,
                "first_name": chat.get("first_name", ""),
                "username": chat.get("username", ""),
            }

    print(json.dumps({
        "chats": list(chats.values()),
        "hint": "TELEGRAM_CHAT_ID 환경변수에 본인의 chat_id를 설정하세요"
    }, ensure_ascii=False))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} <fetch|status|whoami>")
        sys.exit(1)

    cmd = sys.argv[1]
    if cmd == "fetch":
        cmd_fetch()
    elif cmd == "status":
        cmd_status()
    elif cmd == "whoami":
        cmd_whoami()
    else:
        print(f"Unknown command: {cmd}")
        sys.exit(1)
