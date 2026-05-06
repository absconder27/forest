#!/usr/bin/env python3
"""전체 JSON 응답 덤프 - 첫 슬라이드만"""
import json
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from pathlib import Path

PRESENTATION_ID = "16ijpWajc9vUOE6BhL0-25x9eU9HvfLh9mIkShE3Y9ow"
token_file = Path(__file__).parent / "token.json"

creds = Credentials.from_authorized_user_file(str(token_file))
slides_service = build("slides", "v1", credentials=creds)
presentation = slides_service.presentations().get(presentationId=PRESENTATION_ID).execute()

# 첫 슬라이드 JSON 덤프
if 'slides' in presentation and len(presentation['slides']) > 0:
    slide1 = presentation['slides'][0]
    print(json.dumps(slide1, indent=2, ensure_ascii=False)[:3000])
