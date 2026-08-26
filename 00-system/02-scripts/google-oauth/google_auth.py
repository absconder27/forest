"""
google-oauth 호환 shim (macOS).

weekly-report/run.py 는 원래 윈도우 환경의 `google-oauth/google_auth.py` 를 임포트한다.
이 워크스페이스의 인증은 `gws/gws_auth.py` 에 이미 구성돼 있으므로, run.py 를
고치지 않고 그대로 쓰기 위해 같은 이름의 함수만 얇게 감싼다.

토큰/자격증명 실체: 00-system/02-scripts/gws/{credentials.json, token.json}
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "gws"))

from gws_auth import authenticate, get_service  # noqa: E402


def get_sheets_service():
    return get_service("sheets")


def get_drive_service():
    return get_service("drive")


__all__ = ["authenticate", "get_service", "get_sheets_service", "get_drive_service"]
