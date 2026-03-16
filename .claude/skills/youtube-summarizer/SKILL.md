---
name: youtube-summarizer
description: YouTube 영상 자막 다운로드 및 마케팅 인사이트 요약. "유튜브 요약", "YouTube", "영상 정리", "youtube.com", "youtu.be" 등 언급 시 자동 실행.
allowed-tools: Bash, Read, Write
---

# YouTube Summarizer Skill

YouTube URL을 받아 자막을 다운로드하고, 마케팅/브랜딩 관점의 인사이트 요약을 생성하여 노션 DB에 저장합니다.

## Prerequisites

- `yt-dlp` (pip3로 설치됨: `~/Library/Python/3.9/bin/yt-dlp`)
- `NOTION_TOKEN` 환경변수

## Workflow

사용자가 YouTube URL을 제공하면 다음 순서로 처리합니다:

### Step 1: 자막 + 메타데이터 다운로드

```bash
python3 ~/.claude/skills/youtube-summarizer/scripts/yt_subtitle.py download "YOUTUBE_URL"
```

JSON 출력:
```json
{"title": "...", "channel": "...", "upload_date": "2026-01-15",
 "view_count": 12345, "url": "...", "subtitle_text": "..."}
```

- 자막 우선순위: ko → en → ko-auto → en-auto
- 자막 텍스트는 50,000자로 제한
- 에러 시 `error` 필드 포함

### Step 2: 요약 생성 (Claude가 직접 수행)

자막 텍스트를 읽고 다음을 생성:

1. **불렛포인트 3개 요약** — 마케팅/브랜딩 인사이트 관점, 실행 가능한 takeaway 포함
   - 형식: `- 핵심 포인트 1` / `- 핵심 포인트 2` / `- 핵심 포인트 3`
   - 각 불렛은 1~2문장, 간결하고 액션 지향적으로
2. **카테고리** 자동 판단 (튜토리얼, 인터뷰, 트렌드분석, 케이스스터디, 뉴스, 기타 중)
3. **태그** 자동 판단 (1~3개, 콘텐츠 주제 기반)

### Step 3: 노션 DB 저장

```bash
python3 ~/.claude/skills/youtube-summarizer/scripts/yt_subtitle.py save \
  --title "영상 제목" \
  --url "YOUTUBE_URL" \
  --summary "3줄 요약문" \
  --category "튜토리얼" \
  --tags '["마케팅", "브랜딩"]' \
  --upload-date "2026-01-15" \
  --view-count 12345
```

**노션 DB**: 유튜브 콘텐츠 DB (ID: `3236ecb2113081c293b3ebede678873c`)

**저장 필드**:
| 필드 | 타입 | 값 |
|------|------|-----|
| 제목 | title | 영상 제목 |
| 영상 링크 | url | YouTube URL |
| 상태 | select | "업로드완료" (고정) |
| 카테고리 | select | Claude가 판단 |
| 태그 | multi_select | Claude가 판단 (1~3개) |
| 업로드일 | date | 메타데이터 |
| 조회수 | number | 메타데이터 |
| 공개 여부 | checkbox | true |
| 스크립트 | rich_text | 3줄 요약문 |

### Step 4: 결과 리포트

저장 완료 후 사용자에게 보고:
- 영상 제목 + 채널
- 요약 내용
- 카테고리 + 태그
- 노션 페이지 링크

## 여러 URL 처리

여러 YouTube URL이 제공된 경우 각각 순서대로 처리합니다.

## 에러 처리

- 자막 없는 영상: 메타데이터만 표시하고 사용자에게 알림
- 잘못된 URL: 에러 메시지 출력
- 노션 저장 실패: API 응답 표시
