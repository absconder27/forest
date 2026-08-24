#!/usr/bin/env python3
"""샤오홍슈(小红书) 데이터 수집 — Apify 스크래퍼 래퍼.

URL 하나를 받아 타입(계정 프로필 / 노트)을 자동 감지하고
Apify actor를 호출해 구조화된 JSON을 표준출력으로 반환한다.

사용법:
    python fetch_xhs.py <url> [--mode auto] [--max 50] [--out result.json]

modes:
    auto     URL 타입으로 자동 판단 (기본)
    profile  계정 프로필 통계
    posts    계정 최근 노트 목록 (지표 포함)
    comment  노트 댓글 목록
    search   키워드 검색 (url 대신 키워드 사용)

환경변수:
    APIFY_TOKEN  Apify API 토큰 (워크스페이스 .env)
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ACTOR_ID = "easyapi~all-in-one-rednote-xiaohongshu-scraper"
API_BASE = "https://api.apify.com/v2"

WORKSPACE_ROOT = Path(__file__).resolve().parents[4]
ENV_FILE = WORKSPACE_ROOT / ".env"


def load_token() -> str:
    """APIFY_TOKEN을 환경변수 또는 .env에서 읽는다."""
    token = os.environ.get("APIFY_TOKEN")
    if token:
        return token.strip()
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("APIFY_TOKEN="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    sys.exit("오류: APIFY_TOKEN이 없습니다. .env에 APIFY_TOKEN=... 을 추가하세요.")


def detect_url_type(url: str) -> str:
    """프로필 URL이면 'profile', 노트 URL이면 'note'."""
    if "/user/profile/" in url:
        return "profile"
    if "/explore/" in url or "/discovery/item/" in url or "/search_result/" in url:
        return "note"
    return "unknown"


def call_actor(token: str, payload: dict, timeout: int = 300) -> list:
    """Apify actor를 동기 실행하고 dataset items를 반환한다."""
    url = f"{API_BASE}/acts/{ACTOR_ID}/run-sync-get-dataset-items?token={token}"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}, method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "ignore")
        sys.exit(f"Apify HTTP {e.code} 오류: {body[:500]}")
    except urllib.error.URLError as e:
        sys.exit(f"네트워크 오류: {e.reason}")


def fetch_profile(token: str, url: str, max_items: int) -> dict:
    profile = call_actor(token, {"mode": "profile", "profileUrls": [url], "maxItems": max_items})
    posts = call_actor(token, {"mode": "userPosts", "profileUrls": [url], "maxItems": max_items})
    return {"type": "profile", "url": url, "profile": profile, "posts": posts}


def fetch_note(token: str, url: str, max_items: int) -> dict:
    comments = call_actor(token, {"mode": "comment", "postUrls": [url], "maxItems": max_items})
    return {"type": "note", "url": url, "comments": comments}


def fetch_search(token: str, keyword: str, max_items: int) -> dict:
    results = call_actor(token, {"mode": "search", "keywords": [keyword], "maxItems": max_items})
    return {"type": "search", "keyword": keyword, "results": results}


def main() -> None:
    parser = argparse.ArgumentParser(description="샤오홍슈 데이터 수집 (Apify)")
    parser.add_argument("target", help="샤오홍슈 URL 또는 검색 키워드(search 모드)")
    parser.add_argument("--mode", default="auto",
                        choices=["auto", "profile", "posts", "comment", "search"])
    parser.add_argument("--max", type=int, default=50, help="수집 최대 건수")
    parser.add_argument("--out", help="결과 저장 파일 경로(JSON)")
    args = parser.parse_args()

    token = load_token()
    mode = args.mode

    if mode == "auto":
        kind = detect_url_type(args.target)
        if kind == "profile":
            result = fetch_profile(token, args.target, args.max)
        elif kind == "note":
            result = fetch_note(token, args.target, args.max)
        else:
            sys.exit("URL 타입을 판별할 수 없습니다. --mode로 명시하세요(profile/comment/search).")
    elif mode == "profile":
        result = fetch_profile(token, args.target, args.max)
    elif mode == "posts":
        posts = call_actor(token, {"mode": "userPosts", "profileUrls": [args.target], "maxItems": args.max})
        result = {"type": "posts", "url": args.target, "posts": posts}
    elif mode == "comment":
        result = fetch_note(token, args.target, args.max)
    elif mode == "search":
        result = fetch_search(token, args.target, args.max)

    result["fetched_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    output = json.dumps(result, ensure_ascii=False, indent=2)

    if args.out:
        Path(args.out).write_text(output, encoding="utf-8")
        print(f"저장 완료: {args.out}")
    else:
        print(output)


if __name__ == "__main__":
    main()
