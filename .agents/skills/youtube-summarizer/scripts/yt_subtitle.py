#!/usr/bin/env python3
"""
YouTube Subtitle Downloader & Notion Saver
- Mode 1 (default): Download subtitles + metadata from YouTube URL
- Mode 2 (save): Save summary to Notion YouTube DB
"""

import os
import sys
import json
import re
import argparse
import subprocess
import requests

# yt-dlp path (pip3 install location)
YT_DLP = os.path.expanduser("~/Library/Python/3.9/bin/yt-dlp")

# Notion config
NOTION_API_BASE = "https://api.notion.com/v1"
NOTION_VERSION = "2022-06-28"
YOUTUBE_DB_ID = "3236ecb2113081c293b3ebede678873c"

SUBTITLE_CHAR_LIMIT = 50000


def get_notion_headers():
    token = os.environ.get("NOTION_TOKEN")
    if not token:
        print(json.dumps({"error": "NOTION_TOKEN not set"}))
        sys.exit(1)
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Notion-Version": NOTION_VERSION,
    }


def clean_subtitle_text(raw_text):
    """Remove VTT/SRT timestamps and formatting, return clean text."""
    # Remove WEBVTT header
    raw_text = re.sub(r"WEBVTT\n.*?\n\n", "", raw_text, flags=re.DOTALL)
    # Remove SRT sequence numbers (lines that are just digits)
    raw_text = re.sub(r"^\d+\s*$", "", raw_text, flags=re.MULTILINE)
    # Remove timestamps (00:00:00.000 --> 00:00:00.000 or similar)
    raw_text = re.sub(
        r"\d{1,2}:\d{2}[:\.][\d.,]+\s*-->?\s*\d{1,2}:\d{2}[:\.][\d.,]+.*", "", raw_text
    )
    # Remove VTT positioning tags
    raw_text = re.sub(r"<[^>]+>", "", raw_text)
    # Remove alignment/position lines
    raw_text = re.sub(r"^(align|position|line|size):.*$", "", raw_text, flags=re.MULTILINE | re.IGNORECASE)
    # Collapse whitespace
    lines = []
    seen = set()
    for line in raw_text.split("\n"):
        line = line.strip()
        if line and line not in seen:
            seen.add(line)
            lines.append(line)
    return " ".join(lines)


def download_subtitles(url):
    """Download subtitles and metadata for a YouTube URL."""
    # Common args for authenticated access
    cookie_args = ["--cookies-from-browser", "chrome"]

    # Step 1: Get metadata
    try:
        meta_result = subprocess.run(
            [YT_DLP, "--dump-json", "--no-download"] + cookie_args + [url],
            capture_output=True, text=True, timeout=60
        )
        if meta_result.returncode != 0:
            return {"error": f"Metadata fetch failed: {meta_result.stderr.strip()}"}
        metadata = json.loads(meta_result.stdout)
    except subprocess.TimeoutExpired:
        return {"error": "Metadata fetch timed out"}
    except json.JSONDecodeError:
        return {"error": "Failed to parse metadata JSON"}

    title = metadata.get("title", "")
    channel = metadata.get("channel", metadata.get("uploader", ""))
    upload_date_raw = metadata.get("upload_date", "")  # YYYYMMDD
    upload_date = ""
    if upload_date_raw and len(upload_date_raw) == 8:
        upload_date = f"{upload_date_raw[:4]}-{upload_date_raw[4:6]}-{upload_date_raw[6:]}"
    view_count = metadata.get("view_count", 0)

    # Step 2: Download subtitles
    # Try subtitle languages in priority order
    sub_langs = ["ko", "en", "ko-auto", "en-auto"]
    subtitle_text = None

    for lang in sub_langs:
        is_auto = lang.endswith("-auto")
        actual_lang = lang.replace("-auto", "")

        cmd = [YT_DLP, "--skip-download", "--write-sub" if not is_auto else "--write-auto-sub"]
        cmd += cookie_args
        if not is_auto:
            cmd += ["--sub-lang", actual_lang]
        else:
            cmd += ["--sub-lang", actual_lang]
        cmd += ["--sub-format", "vtt", "--convert-subs", "vtt"]
        cmd += ["-o", "/tmp/yt_sub_%(id)s", url]

        subprocess.run(cmd, capture_output=True, text=True, timeout=120)

        # Find the subtitle file
        video_id = metadata.get("id", "")
        possible_files = [
            f"/tmp/yt_sub_{video_id}.{actual_lang}.vtt",
            f"/tmp/yt_sub_{video_id}.{lang}.vtt",
        ]
        for fpath in possible_files:
            if os.path.exists(fpath):
                with open(fpath, "r", encoding="utf-8") as f:
                    raw = f.read()
                subtitle_text = clean_subtitle_text(raw)
                os.remove(fpath)
                break
        if subtitle_text:
            break

    if not subtitle_text:
        # Cleanup any remaining files
        import glob
        for f in glob.glob(f"/tmp/yt_sub_{metadata.get('id', '')}*"):
            os.remove(f)
        return {
            "error": "No subtitles available for this video",
            "title": title,
            "channel": channel,
            "url": url,
        }

    # Truncate if too long
    if len(subtitle_text) > SUBTITLE_CHAR_LIMIT:
        subtitle_text = subtitle_text[:SUBTITLE_CHAR_LIMIT] + "\n... [truncated]"

    return {
        "title": title,
        "channel": channel,
        "upload_date": upload_date,
        "view_count": view_count or 0,
        "url": url,
        "subtitle_text": subtitle_text,
    }


def save_to_notion(title, url, summary, category, tags, upload_date, view_count):
    """Save YouTube video summary to Notion DB using raw API."""
    headers = get_notion_headers()

    # Build properties in raw Notion API format
    properties = {
        "제목": {
            "title": [{"text": {"content": title}}]
        },
        "영상 링크": {
            "url": url
        },
        "상태": {
            "select": {"name": "업로드완료"}
        },
        "카테고리": {
            "select": {"name": category}
        },
        "태그": {
            "multi_select": [{"name": t} for t in tags]
        },
        "공개 여부": {
            "checkbox": True
        },
        "스크립트": {
            "rich_text": [{"text": {"content": summary[:2000]}}]
        },
    }

    # Add optional fields
    if upload_date:
        properties["업로드일"] = {"date": {"start": upload_date}}
    if view_count:
        properties["조회수"] = {"number": view_count}

    payload = {
        "parent": {"type": "database_id", "database_id": YOUTUBE_DB_ID},
        "properties": properties,
    }

    response = requests.post(
        f"{NOTION_API_BASE}/pages",
        headers=headers,
        json=payload,
    )
    return response.json()


def main():
    parser = argparse.ArgumentParser(description="YouTube Subtitle Downloader & Notion Saver")
    subparsers = parser.add_subparsers(dest="command")

    # Default: download subtitles (positional URL)
    dl_parser = subparsers.add_parser("download", help="Download subtitles")
    dl_parser.add_argument("url", help="YouTube URL")

    # Save to Notion
    save_parser = subparsers.add_parser("save", help="Save to Notion DB")
    save_parser.add_argument("--title", required=True, help="Video title")
    save_parser.add_argument("--url", required=True, help="YouTube URL")
    save_parser.add_argument("--summary", required=True, help="Summary text")
    save_parser.add_argument("--category", required=True, help="Category")
    save_parser.add_argument("--tags", required=True, help="Tags as JSON array")
    save_parser.add_argument("--upload-date", default="", help="Upload date (YYYY-MM-DD)")
    save_parser.add_argument("--view-count", type=int, default=0, help="View count")

    args = parser.parse_args()

    if args.command == "save":
        tags = json.loads(args.tags)
        result = save_to_notion(
            args.title, args.url, args.summary,
            args.category, tags, args.upload_date, args.view_count,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))

    elif args.command == "download":
        result = download_subtitles(args.url)
        print(json.dumps(result, ensure_ascii=False, indent=2))

    else:
        # If no subcommand but URL-like argument, treat as download
        if len(sys.argv) > 1 and ("youtube.com" in sys.argv[1] or "youtu.be" in sys.argv[1]):
            result = download_subtitles(sys.argv[1])
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            parser.print_help()
            sys.exit(1)


if __name__ == "__main__":
    main()
