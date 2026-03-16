#!/usr/bin/env python3
"""Telegram 3봇 동기화 — 다던져봇(DUMP), 오늘의할일봇(TODAY), 영감창고봇(INSPIRE).

각 봇은 별도 토큰을 사용하며, DM으로 직접 소통.

Usage:
    python3 telegram_sync.py fetch              # DUMP + INSPIRE 메시지 가져오기
    python3 telegram_sync.py fetch dump          # DUMP만 fetch
    python3 telegram_sync.py fetch inspire       # INSPIRE만 fetch
    python3 telegram_sync.py send <channel> "메시지"  # 채널에 메시지 발송
    python3 telegram_sync.py send today "메시지"      # 오늘의할일봇으로 발송
    python3 telegram_sync.py status             # 마지막 동기화 시각, 미처리 건수
    python3 telegram_sync.py whoami             # 3개 봇 chat_id 모두 표시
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
INSPIRATION_DIR = WORKSPACE_DIR / "40-personal" / "45-ideas" / "inspiration"
INSPIRATION_FILE = INSPIRATION_DIR / "inspiration-inbox.md"
INSPIRATION_IMAGES_DIR = INSPIRATION_DIR / "images"
LAST_SYNC_FILE = SKILL_DIR / ".last_sync"

# 봇별 offset 파일
LAST_OFFSET_FILES = {
    "dump": SKILL_DIR / ".last_offset_dump",
    "inspire": SKILL_DIR / ".last_offset_inspire",
}

API_BASE = "https://api.telegram.org/bot{token}"

CHANNELS = ("dump", "today", "inspire")


def get_bot_env(channel):
    """특정 봇의 토큰과 chat_id 읽기. 하위호환: DUMP는 기존 환경변수 fallback."""
    token = os.environ.get(f"TELEGRAM_BOT_TOKEN_{channel.upper()}")
    chat_id = os.environ.get(f"TELEGRAM_CHAT_ID_{channel.upper()}")

    # 하위호환: DUMP 봇은 기존 TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID fallback
    if channel == "dump":
        if not token:
            token = os.environ.get("TELEGRAM_BOT_TOKEN")
        if not chat_id:
            chat_id = os.environ.get("TELEGRAM_CHAT_ID")

    return token, chat_id


def get_all_env():
    """3개 봇의 환경변수를 모두 읽기. Returns dict[channel -> (token, chat_id)]."""
    bots = {}
    for ch in CHANNELS:
        token, chat_id = get_bot_env(ch)
        bots[ch] = {"token": token, "chat_id": chat_id}
    return bots


def api_call(token, method, params=None):
    """Telegram Bot API 호출."""
    url = f"{API_BASE.format(token=token)}/{method}"
    resp = requests.get(url, params=params, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    if not data.get("ok"):
        raise RuntimeError(f"Telegram API error: {data}")
    return data["result"]


def read_last_offset(channel):
    """봇별 마지막 처리된 update_id 읽기."""
    offset_file = LAST_OFFSET_FILES.get(channel)
    if offset_file and offset_file.exists():
        return int(offset_file.read_text().strip())
    return 0


def save_last_offset(channel, offset):
    """봇별 마지막 처리된 update_id 저장."""
    offset_file = LAST_OFFSET_FILES.get(channel)
    if offset_file:
        offset_file.write_text(str(offset))


def save_last_sync(count):
    """마지막 동기화 시각 및 건수 저장."""
    LAST_SYNC_FILE.write_text(json.dumps({
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "synced": count
    }))


# ── 우선순위 ──

def parse_priority(text):
    """메시지에서 우선순위 감지 및 제거. Returns: (cleaned_text, priority)"""
    priority = "normal"

    if re.search(r'\[urgent\]|\[긴급\]', text, re.IGNORECASE):
        text = re.sub(r'\s*\[(urgent|긴급)\]\s*', ' ', text, flags=re.IGNORECASE)
        priority = "urgent"
    elif text.startswith("!!") or " !!" in text:
        text = text.replace("!!", "", 1)
        priority = "urgent"
    elif re.search(r'\[중요\]|\[high\]', text, re.IGNORECASE):
        text = re.sub(r'\s*\[(중요|high)\]\s*', ' ', text, flags=re.IGNORECASE)
        priority = "high"
    elif text.startswith("!") or " !" in text:
        text = re.sub(r'(?<!\!)!(?!\!)', '', text, count=1)
        priority = "high"
    elif re.search(r'\[나중에\]|\[low\]', text, re.IGNORECASE):
        text = re.sub(r'\s*\[(나중에|low)\]\s*', ' ', text, flags=re.IGNORECASE)
        priority = "low"

    return text.strip(), priority


# ── Todo 포맷 & 저장 ──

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
    if "## 🔥 Today" in content:
        return content.replace("## 🔥 Today", "## 📥 Inbox\n\n\n## 🔥 Today")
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

    insert_idx = next_section_idx if next_section_idx else len(lines)
    todo_block = "\n".join(todos) + "\n"
    lines.insert(insert_idx, todo_block)

    TODOS_FILE.write_text("\n".join(lines))


# ── 영감 저장 ──

def download_photo(token, file_id):
    """Telegram getFile API로 이미지 다운로드. 저장 경로 반환."""
    file_info = api_call(token, "getFile", {"file_id": file_id})
    file_path = file_info["file_path"]
    download_url = f"https://api.telegram.org/file/bot{token}/{file_path}"

    INSPIRATION_IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M")
    ext = Path(file_path).suffix or ".jpg"
    local_path = INSPIRATION_IMAGES_DIR / f"{timestamp}{ext}"

    resp = requests.get(download_url, timeout=30)
    resp.raise_for_status()
    local_path.write_bytes(resp.content)

    return local_path


def ocr_image(image_path):
    """Gemini API로 이미지 OCR. 실패 시 빈 문자열 반환."""
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return ""

    import base64
    image_data = base64.b64encode(Path(image_path).read_bytes()).decode()
    ext = Path(image_path).suffix.lstrip(".").lower()
    mime_map = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp"}
    mime_type = mime_map.get(ext, "image/jpeg")

    try:
        resp = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}",
            json={
                "contents": [{
                    "parts": [
                        {"inline_data": {"mime_type": mime_type, "data": image_data}},
                        {"text": "이 이미지의 텍스트를 모두 추출해주세요. 텍스트가 없으면 이미지 내용을 간단히 설명해주세요."}
                    ]
                }]
            },
            timeout=30
        )
        resp.raise_for_status()
        data = resp.json()
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception:
        return ""


def save_inspiration(text=None, caption=None, image_path=None, ocr_text=None, timestamp=None):
    """영감을 inspiration-inbox.md에 저장."""
    INSPIRATION_DIR.mkdir(parents=True, exist_ok=True)

    if not timestamp:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    date_str = timestamp[:10]
    time_str = timestamp[11:]

    # 기존 파일 읽기 또는 새로 생성
    if INSPIRATION_FILE.exists():
        content = INSPIRATION_FILE.read_text()
    else:
        content = "# Inspiration Inbox\n\n텔레그램 영감창고봇에서 캡처한 영감 로그.\n"

    # 오늘 날짜 섹션 확인/추가
    date_header = f"## {date_str}"
    if date_header not in content:
        content += f"\n{date_header}\n"

    # 항목 추가
    if image_path:
        rel_path = Path(image_path).relative_to(WORKSPACE_DIR)
        entry = f"- [이미지] "
        if caption:
            entry += f"{caption} "
        entry += f"({time_str})\n"
        entry += f"  - 파일: {rel_path}\n"
        if ocr_text:
            # OCR 텍스트 첫 줄만 간략히
            ocr_preview = ocr_text[:200].replace("\n", " ")
            entry += f"  - OCR: {ocr_preview}\n"
    elif text:
        entry = f"- {text} ({time_str})\n"
    else:
        return

    # 날짜 섹션 바로 다음에 삽입
    lines = content.split("\n")
    insert_idx = None
    for i, line in enumerate(lines):
        if line.strip() == date_header:
            insert_idx = i + 1
            break

    if insert_idx is not None:
        lines.insert(insert_idx, entry.rstrip())
        content = "\n".join(lines)
    else:
        content += entry

    INSPIRATION_FILE.write_text(content)
    return str(INSPIRATION_FILE)


# ── fetch (봇별 독립 호출) ──

def fetch_dump():
    """다던져봇에서 메시지 가져와서 todo로 저장."""
    token, chat_id = get_bot_env("dump")
    if not token:
        return {"error": "TELEGRAM_BOT_TOKEN_DUMP 환경변수가 설정되지 않았습니다.", "todos": [], "skipped": 0}

    last_offset = read_last_offset("dump")
    params = {"timeout": 0, "allowed_updates": json.dumps(["message"])}
    if last_offset > 0:
        params["offset"] = last_offset + 1

    updates = api_call(token, "getUpdates", params)
    if not updates:
        return {"todos": [], "skipped": 0}

    todo_items = []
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
        todo_text, priority = parse_priority(text)
        if not todo_text:
            skipped += 1
            continue

        todo_items.append(format_todo(todo_text, priority, timestamp))
        todo_texts.append({"text": todo_text, "priority": priority})

    if todo_items:
        add_todos_to_file(todo_items)

    save_last_offset("dump", max_offset)
    return {"todos": todo_texts, "skipped": skipped}


def fetch_inspire():
    """영감창고봇에서 메시지 가져와서 영감으로 저장."""
    token, chat_id = get_bot_env("inspire")
    if not token:
        return {"error": "TELEGRAM_BOT_TOKEN_INSPIRE 환경변수가 설정되지 않았습니다.", "inspirations": [], "skipped": 0}

    last_offset = read_last_offset("inspire")
    params = {"timeout": 0, "allowed_updates": json.dumps(["message"])}
    if last_offset > 0:
        params["offset"] = last_offset + 1

    updates = api_call(token, "getUpdates", params)
    if not updates:
        return {"inspirations": [], "skipped": 0}

    inspiration_items = []
    skipped = 0
    max_offset = last_offset

    for update in updates:
        update_id = update["update_id"]
        max_offset = max(max_offset, update_id)

        msg = update.get("message", {})
        text = msg.get("text", "").strip()
        caption = msg.get("caption", "").strip()
        timestamp = datetime.fromtimestamp(msg["date"]).strftime("%Y-%m-%d %H:%M")

        # 이미지 처리
        photos = msg.get("photo", [])
        if photos:
            best_photo = max(photos, key=lambda p: p.get("file_size", 0))
            image_path = download_photo(token, best_photo["file_id"])
            ocr_text = ocr_image(image_path)
            save_inspiration(
                caption=caption or None,
                image_path=image_path,
                ocr_text=ocr_text,
                timestamp=timestamp,
            )
            inspiration_items.append({
                "type": "image",
                "caption": caption,
                "ocr": ocr_text[:100] if ocr_text else "",
                "file": str(image_path),
            })
        elif text:
            # "영감" 입력 시 → 최근 영감 조회 (여기서는 skip, Claude에서 처리)
            if text in ("영감", "/inspire"):
                skipped += 1
                continue
            save_inspiration(text=text, timestamp=timestamp)
            inspiration_items.append({"type": "text", "text": text})
        else:
            skipped += 1
            continue

    save_last_offset("inspire", max_offset)
    return {"inspirations": inspiration_items, "skipped": skipped}


def cmd_fetch(target=None):
    """새 메시지를 가져와서 봇별로 저장.

    target: None(둘 다), "dump"(DUMP만), "inspire"(INSPIRE만)
    """
    result = {"synced": 0, "todos": [], "inspirations": [], "skipped": 0}

    if target in (None, "dump"):
        dump_result = fetch_dump()
        if "error" in dump_result:
            result["dump_error"] = dump_result["error"]
        result["todos"] = dump_result.get("todos", [])
        result["skipped"] += dump_result.get("skipped", 0)

    if target in (None, "inspire"):
        inspire_result = fetch_inspire()
        if "error" in inspire_result:
            result["inspire_error"] = inspire_result["error"]
        result["inspirations"] = inspire_result.get("inspirations", [])
        result["skipped"] += inspire_result.get("skipped", 0)

    result["synced"] = len(result["todos"]) + len(result["inspirations"])

    if result["synced"] == 0 and not result.get("dump_error") and not result.get("inspire_error"):
        result["message"] = "동기화할 새 메시지가 없습니다"

    save_last_sync(result["synced"])
    print(json.dumps(result, ensure_ascii=False))


# ── send (봇별 토큰 사용) ──

def cmd_send(channel, message):
    """지정된 채널의 봇으로 메시지 발송."""
    token, chat_id = get_bot_env(channel)

    if not token:
        print(json.dumps({
            "error": f"TELEGRAM_BOT_TOKEN_{channel.upper()} 환경변수가 설정되지 않았습니다.",
            "setup": f"~/.zshenv에 export TELEGRAM_BOT_TOKEN_{channel.upper()}=\"봇토큰\" 추가"
        }))
        sys.exit(1)

    if not chat_id:
        print(json.dumps({
            "error": f"TELEGRAM_CHAT_ID_{channel.upper()} 환경변수가 설정되지 않았습니다.",
            "setup": f"~/.zshenv에 export TELEGRAM_CHAT_ID_{channel.upper()}=\"챗ID\" 추가\n"
                     f"chat_id 모르면: python3 telegram_sync.py whoami"
        }))
        sys.exit(1)

    result = api_call(token, "sendMessage", {
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "Markdown",
    })

    print(json.dumps({
        "sent": True,
        "channel": channel,
        "message_id": result.get("message_id"),
        "chat_id": chat_id,
    }, ensure_ascii=False))


# ── status ──

def cmd_status():
    """마지막 동기화 상태 확인."""
    sync_info = {}
    if LAST_SYNC_FILE.exists():
        sync_info = json.loads(LAST_SYNC_FILE.read_text())

    pending = {}
    for ch in ("dump", "inspire"):
        token, _ = get_bot_env(ch)
        if not token:
            pending[ch] = "토큰 미설정"
            continue
        try:
            last_offset = read_last_offset(ch)
            params = {"timeout": 0, "allowed_updates": json.dumps(["message"])}
            if last_offset > 0:
                params["offset"] = last_offset + 1
            updates = api_call(token, "getUpdates", params)
            pending[ch] = len(updates)
        except Exception as e:
            pending[ch] = f"에러: {e}"

    print(json.dumps({
        "last_sync": sync_info.get("timestamp", "없음"),
        "last_synced_count": sync_info.get("synced", 0),
        "pending": pending,
    }, ensure_ascii=False))


# ── whoami ──

def cmd_whoami():
    """3개 봇 각각의 chat_id 확인."""
    results = {}

    for ch in CHANNELS:
        token, configured_chat_id = get_bot_env(ch)
        bot_info = {"configured_chat_id": configured_chat_id}

        if not token:
            bot_info["status"] = "토큰 미설정"
            bot_info["setup"] = f"export TELEGRAM_BOT_TOKEN_{ch.upper()}=\"봇토큰\""
            results[ch] = bot_info
            continue

        try:
            # 봇 이름 가져오기
            me = api_call(token, "getMe")
            bot_info["bot_name"] = me.get("first_name", "")
            bot_info["bot_username"] = me.get("username", "")

            # 최근 메시지에서 chat_id 수집
            updates = api_call(token, "getUpdates", {"timeout": 0})
            chats = {}
            for update in updates:
                msg = update.get("message", {})
                chat = msg.get("chat", {})
                cid = chat.get("id")
                if cid and cid not in chats:
                    chats[cid] = {
                        "chat_id": cid,
                        "type": chat.get("type", ""),
                        "first_name": chat.get("first_name", ""),
                        "username": chat.get("username", ""),
                    }

            bot_info["found_chats"] = list(chats.values())
            bot_info["status"] = "OK" if chats else "메시지 없음 — 봇에 DM을 보낸 후 다시 실행"

        except Exception as e:
            bot_info["status"] = f"에러: {e}"

        results[ch] = bot_info

    print(json.dumps({
        "bots": results,
        "hint": "각 봇에 DM을 보낸 후 whoami를 실행하면 chat_id를 확인할 수 있습니다.\n"
                "환경변수 설정:\n"
                "  export TELEGRAM_BOT_TOKEN_DUMP=\"다던져봇 토큰\"\n"
                "  export TELEGRAM_CHAT_ID_DUMP=\"chat_id\"\n"
                "  export TELEGRAM_BOT_TOKEN_TODAY=\"오늘의할일봇 토큰\"\n"
                "  export TELEGRAM_CHAT_ID_TODAY=\"chat_id\"\n"
                "  export TELEGRAM_BOT_TOKEN_INSPIRE=\"영감창고봇 토큰\"\n"
                "  export TELEGRAM_CHAT_ID_INSPIRE=\"chat_id\""
    }, ensure_ascii=False))


# ── CLI ──

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} <fetch|send|status|whoami>")
        sys.exit(1)

    cmd = sys.argv[1]
    if cmd == "fetch":
        target = None
        if len(sys.argv) >= 3:
            target = sys.argv[2]
            if target not in ("dump", "inspire"):
                print(json.dumps({"error": f"알 수 없는 대상: {target}. dump/inspire 중 선택"}))
                sys.exit(1)
        cmd_fetch(target)
    elif cmd == "send":
        if len(sys.argv) < 4:
            # 하위호환: send "메시지" → dump 채널로 발송
            if len(sys.argv) == 3:
                cmd_send("dump", sys.argv[2])
            else:
                print(json.dumps({"error": "Usage: send <channel> \"메시지\" 또는 send \"메시지\""}))
                sys.exit(1)
        else:
            channel = sys.argv[2]
            message = sys.argv[3]
            if channel not in CHANNELS:
                print(json.dumps({"error": f"알 수 없는 채널: {channel}. dump/today/inspire 중 선택"}))
                sys.exit(1)
            cmd_send(channel, message)
    elif cmd == "status":
        cmd_status()
    elif cmd == "whoami":
        cmd_whoami()
    else:
        print(f"Unknown command: {cmd}")
        sys.exit(1)
