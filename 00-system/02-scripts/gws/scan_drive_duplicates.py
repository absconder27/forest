#!/usr/bin/env python3
"""
Google Drive 폴더 내 중복 사진 스캔 (읽기 전용)

md5Checksum 기준으로 완전 동일한 파일을 그룹화하여 리포트만 생성합니다.
실제 삭제는 별도 스크립트에서 사용자 확인 후 진행합니다.
"""

import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from gws_auth import get_service

FOLDER_ID = "18hxxiYOscADgSsJqLx4-4mlBjW97rjHL"
IMAGE_MIMES = {
    "image/jpeg", "image/png", "image/heic", "image/heif",
    "image/webp", "image/gif", "image/tiff", "image/bmp",
}


def list_files_recursive(service, folder_id: str) -> list[dict]:
    """폴더(하위 포함)의 모든 파일을 수집."""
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
                fields="nextPageToken, files(id, name, mimeType, md5Checksum, "
                       "size, createdTime, modifiedTime, parents, owners, "
                       "webViewLink, trashed)",
                pageSize=1000,
                pageToken=page_token,
                supportsAllDrives=True,
                includeItemsFromAllDrives=True,
            ).execute()

            for f in resp.get("files", []):
                if f["mimeType"] == "application/vnd.google-apps.folder":
                    stack.append(f["id"])
                else:
                    all_files.append(f)

            page_token = resp.get("nextPageToken")
            if not page_token:
                break

    return all_files


def main():
    service = get_service("drive")

    print(f"폴더 스캔 중: {FOLDER_ID}")
    files = list_files_recursive(service, FOLDER_ID)
    print(f"  총 파일: {len(files)}개")

    images = [f for f in files if f.get("mimeType", "").startswith("image/")]
    print(f"  이미지: {len(images)}개")

    no_hash = [f for f in images if not f.get("md5Checksum")]
    if no_hash:
        print(f"  ⚠️  해시 없음: {len(no_hash)}개 (구글 포맷 등)")

    groups: dict[str, list[dict]] = defaultdict(list)
    for f in images:
        h = f.get("md5Checksum")
        if h:
            groups[h].append(f)

    dupes = {h: g for h, g in groups.items() if len(g) > 1}

    print(f"\n중복 그룹: {len(dupes)}개")
    total_dup_files = sum(len(g) for g in dupes.values())
    removable = total_dup_files - len(dupes)
    print(f"중복 파일 총 {total_dup_files}개 → 정리하면 {removable}개 삭제 가능")

    saved_bytes = 0
    for h, group in dupes.items():
        sorted_g = sorted(group, key=lambda x: x.get("createdTime", ""))
        for f in sorted_g[1:]:
            try:
                saved_bytes += int(f.get("size", 0))
            except ValueError:
                pass
    print(f"확보 가능 용량: {saved_bytes / 1024 / 1024:.1f} MB")

    out_path = Path(__file__).parent / "drive_duplicates_report.txt"
    with out_path.open("w", encoding="utf-8") as fp:
        fp.write(f"Google Drive 중복 사진 리포트\n")
        fp.write(f"폴더: https://drive.google.com/drive/folders/{FOLDER_ID}\n")
        fp.write(f"총 이미지: {len(images)}개, 중복 그룹: {len(dupes)}개, "
                 f"삭제 가능: {removable}개, 확보 용량: {saved_bytes / 1024 / 1024:.1f} MB\n")
        fp.write("=" * 80 + "\n\n")

        for i, (h, group) in enumerate(sorted(dupes.items(),
                                              key=lambda x: -len(x[1])), 1):
            sorted_g = sorted(group, key=lambda x: x.get("createdTime", ""))
            fp.write(f"[그룹 {i}] md5={h} | {len(group)}개\n")
            for j, f in enumerate(sorted_g):
                tag = "KEEP  " if j == 0 else "DELETE"
                size_mb = int(f.get("size", 0)) / 1024 / 1024
                fp.write(f"  {tag}  {f['name']}\n")
                fp.write(f"         id={f['id']}  {size_mb:.2f}MB  "
                         f"created={f.get('createdTime', '')}\n")
                fp.write(f"         {f.get('webViewLink', '')}\n")
            fp.write("\n")

    print(f"\n리포트 저장: {out_path}")


if __name__ == "__main__":
    main()
