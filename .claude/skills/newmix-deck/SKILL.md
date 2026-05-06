---
name: newmix-deck
description: "뉴믹스 월간 미팅 스타일(16:9 다크 그리드)의 Google Slides 발표자료 생성. 사용자가 주제만 던지면 웹 리서치 + 이미지 수집 + 슬라이드 구성 + 업로드까지 원스톱으로 처리. '뉴믹스 스타일로 발표자료 만들어', '월간 뉴믹스 스타일', '뉴믹스 덱', 'newmix 프레젠테이션', '벤치마크 리포트 슬라이드', '다크 그리드 덱' 등이 언급되거나, 김규림(뉴믹스 브랜드 디렉터)이 경쟁사/벤치마크/기획/트렌드 주제를 슬라이드로 정리하라고 하면 반드시 이 스킬을 발동할 것."
---

# newmix-deck

뉴믹스(Newmix) "월간 뉴믹스" 스타일 — 검은 배경 + 흰 타이포 + 상단 4컬럼 헤더 + 좌측 텍스트 / 우측 이미지 그리드 — 의 Google Slides 발표자료를 생성한다.

## 핵심 원칙

**원스톱**: 사용자가 주제만 주면 리서치 → 이미지 수집 → 슬라이드 구성 → 업로드 → URL 반환까지 한 번에 끝낸다. 사용자가 URL 리스트를 직접 주면 수집 단계를 건너뛴다.

**스크립트 재사용**: 매번 새로 스크립트를 짜지 말고, `scripts/create_deck.py`에 JSON 스펙을 넘겨 실행한다. 스크립트가 PPTX 생성·이미지 다운로드·비율 유지·Drive 업로드를 모두 처리한다.

**기존 덱 덮어쓰기**: 이미 만든 덱을 수정할 때는 새 파일을 만들지 말고 같은 Drive 파일 ID에 덮어쓴다(`--update-id`). 중복 생성 금지.

## 워크플로우

1. **주제 캡처**: 사용자의 요청에서 주제·대상·목적을 파악. 애매하면 한 줄로 물어본다 (예: "벤치마크 대상 구체적으로 어디인가요?").

2. **리서치**: 주제에 대해 WebSearch + WebFetch로 팩트·수치·사례를 수집. 2~3개 독립 출처 교차 확인. 한국어·영어·(관련 시) 일본어로 병행 검색.

3. **이미지 수집**: 공식 사이트, 프레스릴리스(PR TIMES 등), 기사 페이지에서 이미지 URL을 수집.
   - PR TIMES의 경우 보통 `https://prcdn.freetls.fastly.net/release_image/...` 또는 `https://prtimes.jp/i/...` 형식.
   - WebFetch로 페이지를 열어 "이 페이지의 모든 이미지 URL을 절대 URL로 추출해줘"로 뽑는다.
   - 한 슬라이드당 2~6장이 그리드에 잘 맞는다. 더 많으면 2슬라이드로 쪼갠다.

4. **슬라이드 스펙 작성**: `references/slide_schema.md`를 참고해 JSON 스펙을 작성. 구조는 아래 "JSON 스펙" 섹션 참조.

5. **실행**:
   ```bash
   python3 /Users/forest/do-better-workspace/.claude/skills/newmix-deck/scripts/create_deck.py \
     --json /tmp/deck_spec.json
   ```
   기존 덱 수정이면 `--update-id <FILE_ID>` 추가. 스크립트가 최종 URL을 stdout에 출력한다.

6. **검증**: Slides API로 첫·중간·마지막 슬라이드 썸네일을 받아 시각 확인. 찌그러짐·깨짐·오타를 눈으로 체크한다. 문제 있으면 JSON 수정 후 재실행.

## JSON 스펙

`scripts/create_deck.py`가 받는 입력:

```json
{
  "title": "Drive 파일 이름",
  "drive_file_id": null,
  "header": {
    "left": "research context",
    "date": "2026.4.13",
    "brand": "newmix",
    "right": "Brand Benchmark"
  },
  "slides": [
    { "type": "title",
      "wordmark": "tokyo banana",
      "top_caption": "Tokyo Banana — GWP Archive",
      "bottom_caption": "역대 GWP 벤치마크 리포트" },

    { "type": "text",
      "title": "왜 도쿄바나나인가",
      "body": "1991년 론칭...\n\n■ 섹션 헤더\n• 본문\n> 서브\n→ 결론" },

    { "type": "grid",
      "title": "CASE 1.\n도쿄바나나의 날",
      "body": "좌측 본문 텍스트",
      "images": ["https://...", "https://..."],
      "cols": 2, "rows": 2 }
  ]
}
```

## 불릿 위계 (본문 `body` 내)

본문에서 줄 시작 문자로 스타일이 자동 분기된다:

- `■` → 옐로우 헤더 (섹션 제목)
- `•` → 흰색 본문 (메인 불릿)
- `>` → 회색 서브불릿 (작은 텍스트)
- `→` → 옐로우 결론 (콜투액션, 인사이트)
- 그 외 → 흰색 일반 텍스트

빈 줄은 공백을 만든다.

## 스타일 가이드

상세 디자인 스펙은 `references/style_guide.md` 참조. 요약:

- **포맷**: 16:9 (13.333" × 7.5")
- **배경**: 검정 `#000000`
- **텍스트**: 흰색 기본, 옐로우 `#F4B22D` 악센트, 회색 `#A8A8A8` 서브
- **헤더 4컬럼**: 좌측 컨텍스트 · 날짜 · newmix · 우측 태그 (상단 고정)
- **레이아웃**: title / text / grid 3종
  - grid는 좌 35% 텍스트 + 우 65% 이미지 그리드
- **이미지**: contain-fit (원본 비율 유지, 셀 중앙 정렬, 셀 배경 `#121212`)

## 슬라이드 개수 가이드

- 표지 1장 + 개요/연표 1~2장 + 본편(케이스별 grid) 4~8장 + 제언/요약 1~2장 + 출처 1장 = **10~15장**이 일반적으로 적절.
- 15장 넘어가면 본편을 카테고리로 묶거나, 별도 덱으로 나누자.

## 함정 (이미 겪은 이슈들)

아래는 실제로 터진 이슈. 스크립트에 이미 반영됐지만, 수정할 일이 생기면 잊지 말 것.

1. **Python 3.9 환경**: `str | None` 문법 안 된다 → `Optional[str]` 사용.
2. **이미지 찌그러짐**: `add_picture(width=W, height=H)`로 둘 다 강제하면 비율 깨진다 → PIL로 원본 비율 읽고 contain-fit으로 한쪽만 지정.
3. **Slides API 403**: 프로젝트에 Slides API가 비활성화면 썸네일 검증이 안 된다. 403이 뜨면 활성화 링크(`https://console.developers.google.com/apis/api/slides.googleapis.com/overview?project=554901784872`)를 사용자에게 안내.
4. **대용량 참조 파일**: 100MB 넘는 Google Slides는 `export_media(PPTX)`로 못 받는다. 참조 스타일 분석이 필요하면 Slides API로 슬라이드별 썸네일만 받는다.
5. **중복 파일 생성**: 수정 요청 시 `drive.files().create()` 말고 `drive.files().update(fileId=...)` 사용.

## 인증

GWS 인증은 `/Users/forest/do-better-workspace/00-system/02-scripts/gws/gws_auth.py`의 `get_service('drive')`, `get_service('slides')`를 사용. 스크립트가 알아서 호출한다.

## 검증 단계 (덱 생성 후)

덱을 만들고 나면 **항상** 썸네일로 시각 확인을 한 번 돌린다:

```python
from googleapiclient.discovery import build
# Slides API로 page.getThumbnail(LARGE) 호출
# 1번, 중간, 마지막 슬라이드만이라도 받아 Read 툴로 이미지 확인
```

찌그러짐·빈 자리·텍스트 오버플로우가 없는지 눈으로 보고, 문제가 있으면 JSON을 고쳐 재실행. 사용자에게 "확인해주세요"만 던지고 끝내지 말 것.
