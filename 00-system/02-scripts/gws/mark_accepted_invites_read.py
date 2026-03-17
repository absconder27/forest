#!/usr/bin/env python3
"""
캘린더 초대 수락 메일 자동 읽음 처리

내가 보낸 캘린더 초대를 참여자가 수락해서 오는 알림 메일 중
2일이 지난 것을 읽음 처리합니다.

사용법:
    python3 mark_accepted_invites_read.py          # 실행
    python3 mark_accepted_invites_read.py --dry-run # 실제 처리 없이 대상만 확인
"""

import sys
import argparse
from pathlib import Path
from datetime import datetime, timedelta, timezone

sys.path.insert(0, str(Path(__file__).parent))
from gws_auth import get_service


def get_old_accepted_invites(service, dry_run: bool = False):
    """2일 이상 된 미읽음 초대 수락 메일을 찾아 읽음 처리합니다."""

    # 2일 전 날짜 계산
    two_days_ago = datetime.now(timezone.utc) - timedelta(days=2)
    before_date = two_days_ago.strftime("%Y/%m/%d")

    # Gmail 검색 쿼리: 초대 수락 알림, 읽지 않은 것, 2일 이상 된 것
    query = (
        f"from:calendar-notification@google.com "
        f"(subject:accepted OR subject:수락) "
        f"is:unread "
        f"before:{before_date}"
    )

    print(f"검색 조건: {before_date} 이전의 미읽음 초대 수락 메일")

    messages = []
    page_token = None

    while True:
        results = service.users().messages().list(
            userId="me",
            q=query,
            pageToken=page_token,
            maxResults=100,
        ).execute()

        batch = results.get("messages", [])
        messages.extend(batch)

        page_token = results.get("nextPageToken")
        if not page_token:
            break

    if not messages:
        print("처리할 메일이 없습니다.")
        return 0

    print(f"대상 메일: {len(messages)}건")

    # 각 메일 정보 출력 및 읽음 처리
    for msg in messages:
        msg_detail = service.users().messages().get(
            userId="me",
            id=msg["id"],
            format="metadata",
            metadataHeaders=["Subject", "Date"],
        ).execute()

        headers = {h["name"]: h["value"] for h in msg_detail.get("payload", {}).get("headers", [])}
        subject = headers.get("Subject", "(제목 없음)")
        date = headers.get("Date", "(날짜 없음)")

        if dry_run:
            print(f"  [대상] {date} | {subject}")
        else:
            # UNREAD 라벨 제거 = 읽음 처리
            service.users().messages().modify(
                userId="me",
                id=msg["id"],
                body={"removeLabelIds": ["UNREAD"]},
            ).execute()
            print(f"  [읽음] {date} | {subject}")

    return len(messages)


def main():
    parser = argparse.ArgumentParser(description="초대 수락 메일 자동 읽음 처리")
    parser.add_argument("--dry-run", action="store_true", help="실제 처리 없이 대상만 확인")
    args = parser.parse_args()

    service = get_service("gmail")
    count = get_old_accepted_invites(service, dry_run=args.dry_run)

    if args.dry_run and count > 0:
        print(f"\n--dry-run 모드: {count}건이 대상이지만 실제 처리하지 않았습니다.")
    elif count > 0:
        print(f"\n완료: {count}건 읽음 처리됨")


if __name__ == "__main__":
    main()
