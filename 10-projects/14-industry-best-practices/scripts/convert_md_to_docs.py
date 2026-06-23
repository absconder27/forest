#!/usr/bin/env python3
"""뉴믹스 양식 v1.0 마크다운 → Google Docs 변환 (PoC)

마크다운 양식 4종(one-pager, brief, agenda, retro)을 Google Docs로 업로드한다.
Drive API의 mime 자동 변환을 사용해서 안전하게 처리한다.

안전 원칙:
- 기존 파일은 절대 수정하지 않는다 (모두 새 파일 생성)
- `newmix-templates-v1` 폴더에만 출력
- --dry-run으로 미리 확인 가능

사용법:
    python3 convert_md_to_docs.py --dry-run --all
    python3 convert_md_to_docs.py --template one-pager
    python3 convert_md_to_docs.py --all
"""

import sys
import argparse
from pathlib import Path
from datetime import date

# gws_auth.py 경로 추가
SCRIPT_DIR = Path(__file__).resolve().parent
GWS_DIR = SCRIPT_DIR.parent.parent.parent / "00-system/02-scripts/gws"
sys.path.insert(0, str(GWS_DIR))

from gws_auth import get_service  # noqa: E402
from googleapiclient.http import MediaFileUpload  # noqa: E402

TEMPLATES_DIR = SCRIPT_DIR.parent / "07-templates-v1"
DRIVE_FOLDER_NAME = "newmix-templates-v1"

TEMPLATE_MAP = {
    "one-pager": "01-one-pager.md",
    "brief": "02-creative-brief.md",
    "agenda": "03-meeting-agenda.md",
    "retro": "05-retrospective.md",
}


def get_or_create_folder(drive_service) -> str:
    q = (
        f"name='{DRIVE_FOLDER_NAME}' "
        f"and mimeType='application/vnd.google-apps.folder' "
        f"and trashed=false"
    )
    results = drive_service.files().list(q=q, fields="files(id, name)").execute()
    items = results.get("files", [])
    if items:
        print(f"  📁 기존 폴더 발견: {DRIVE_FOLDER_NAME} ({items[0]['id']})")
        return items[0]["id"]
    body = {"name": DRIVE_FOLDER_NAME, "mimeType": "application/vnd.google-apps.folder"}
    folder = drive_service.files().create(body=body, fields="id").execute()
    print(f"  📁 새 폴더 생성: {DRIVE_FOLDER_NAME} ({folder['id']})")
    return folder["id"]


def upload_md_as_doc(drive_service, md_path: Path, folder_id: str, doc_name: str) -> str:
    file_metadata = {
        "name": doc_name,
        "mimeType": "application/vnd.google-apps.document",
        "parents": [folder_id],
    }
    media = MediaFileUpload(str(md_path), mimetype="text/markdown", resumable=False)
    result = (
        drive_service.files()
        .create(body=file_metadata, media_body=media, fields="id, webViewLink")
        .execute()
    )
    return result["webViewLink"]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--template", choices=list(TEMPLATE_MAP.keys()), help="단일 변환")
    parser.add_argument("--all", action="store_true", help="4종 전체 변환")
    parser.add_argument("--dry-run", action="store_true", help="실제 업로드 없이 계획만 출력")
    args = parser.parse_args()

    if args.all:
        targets = list(TEMPLATE_MAP.keys())
    elif args.template:
        targets = [args.template]
    else:
        parser.error("--template TEMPLATE 또는 --all 필수")

    today = date.today().isoformat()
    print(f"🎯 대상 폴더: {DRIVE_FOLDER_NAME}")
    print(f"📋 변환 대상: {', '.join(targets)}")
    print()

    if args.dry_run:
        print("🔍 Dry-run — 실제 업로드 없음")
        print()
        for key in targets:
            md_path = TEMPLATES_DIR / TEMPLATE_MAP[key]
            doc_name = f"뉴믹스_{key}_v1.0_{today}"
            exists = "✓" if md_path.exists() else "✗"
            print(f"  {exists} {md_path.name}")
            print(f"     → {doc_name}")
        print()
        print("✅ Dry-run 종료. 실제 실행은 --dry-run 제거.")
        return

    print("🔐 인증 시작...")
    drive = get_service("drive")
    folder_id = get_or_create_folder(drive)
    print()

    print("📤 업로드 시작...")
    print()
    results = []
    for key in targets:
        md_path = TEMPLATES_DIR / TEMPLATE_MAP[key]
        if not md_path.exists():
            print(f"  ⚠️  {md_path} 없음 — 스킵")
            continue
        doc_name = f"뉴믹스_{key}_v1.0_{today}"
        link = upload_md_as_doc(drive, md_path, folder_id, doc_name)
        print(f"  ✓ {doc_name}")
        print(f"     {link}")
        results.append((doc_name, link))
        print()

    print(f"✅ 완료: {len(results)}개 파일 생성")
    print()
    print("다음 단계:")
    print("  1. 생성된 Docs URL을 팀(서원·은지·우연·새봄)에게 공유")
    print("  2. 1주일 사용 후 v1.1 개선점 회고")
    print("  3. 마스터 수정 시 07-templates-v1/ 마크다운부터 수정")


if __name__ == "__main__":
    main()
