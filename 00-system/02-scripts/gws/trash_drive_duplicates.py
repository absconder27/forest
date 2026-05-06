#!/usr/bin/env python3
"""
Google Drive 폴더에서 md5 기준 중복 이미지를 휴지통으로 이동.

각 중복 그룹에서 가장 먼저 생성된 파일 1개만 남기고 나머지는 휴지통으로.
30일 이내 복구 가능.
"""

import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from gws_auth import get_service

FOLDER_ID = "18hxxiYOscADgSsJqLx4-4mlBjW97rjHL"


def list_images_recursive(service, folder_id: str) -> list[dict]:
    all_files = []
    stack = [folder_id]
    visited = set()

    while stack:
        current = stack.pop()
        if current in visited:
            continue
        visited.add(current)

        page_token = None
        while True:
            resp = service.files().list(
                q=f"'{current}' in parents and trashed=false",
                fields="nextPageToken, files(id, name, mimeType, "
                       "md5Checksum, size, createdTime)",
                pageSize=1000,
                pageToken=page_token,
                supportsAllDrives=True,
                includeItemsFromAllDrives=True,
            ).execute()

            for f in resp.get("files", []):
                if f["mimeType"] == "application/vnd.google-apps.folder":
                    stack.append(f["id"])
                elif f.get("mimeType", "").startswith("image/"):
                    all_files.append(f)

            page_token = resp.get("nextPageToken")
            if not page_token:
                break

    return all_files


def main():
    service = get_service("drive")

    print(f"폴더 스캔: {FOLDER_ID}")
    images = list_images_recursive(service, FOLDER_ID)
    print(f"  이미지: {len(images)}개")

    groups: dict[str, list[dict]] = defaultdict(list)
    for f in images:
        h = f.get("md5Checksum")
        if h:
            groups[h].append(f)

    dupes = {h: g for h, g in groups.items() if len(g) > 1}
    targets = []
    for g in dupes.values():
        sorted_g = sorted(g, key=lambda x: x.get("createdTime", ""))
        targets.extend(sorted_g[1:])

    print(f"  중복 그룹: {len(dupes)}개, 삭제 대상: {len(targets)}개\n")

    if not targets:
        print("삭제할 파일이 없습니다.")
        return

    print("휴지통으로 이동 시작 (30일 내 복구 가능)...")
    ok, fail = 0, 0
    failures = []
    for i, f in enumerate(targets, 1):
        try:
            service.files().update(
                fileId=f["id"],
                body={"trashed": True},
                supportsAllDrives=True,
            ).execute()
            ok += 1
            if i % 25 == 0 or i == len(targets):
                print(f"  진행: {i}/{len(targets)}")
        except Exception as e:
            fail += 1
            failures.append((f["name"], str(e)))

    print(f"\n완료: 성공 {ok}개 / 실패 {fail}개")
    if failures:
        print("\n실패 목록 (최대 10개):")
        for name, err in failures[:10]:
            print(f"  - {name}: {err}")


if __name__ == "__main__":
    main()
