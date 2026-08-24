---
name: xhs-analyzer
description: 샤오홍슈(小红书/RED/레드북) 마케팅 효과 분석. 계정 프로필 또는 노트 URL을 넣으면 Apify로 데이터를 수집하고, 중국어를 한국어로 번역해 계정/KOL 성과와 댓글 여론·감성을 분석한 뒤 구글 시트에 누적한다. "샤오홍슈 분석", "小红书 분석", "레드북 분석", "RED 분석", "xiaohongshu", "샤오홍슈 효과", "레드북 댓글 반응" 등을 언급하거나 xiaohongshu.com URL을 제공하면 자동 실행.
---

# 샤오홍슈(小红书) 마케팅 효과 분석

중국어를 못 읽어도 샤오홍슈 계정/콘텐츠의 효과와 댓글 반응을 한국어로 파악하고,
매달 10~100개 콘텐츠를 구글 시트에 누적해 시간에 따라 비교한다.

## 사전 조건
- `.env`에 `APIFY_TOKEN` 필요 (Apify 무료 가입 → Settings → API tokens)
- GWS 인증 완료 (`00-system/02-scripts/gws`, `get_service('sheets')`)

## 워크플로

### 1) 데이터 수집 (Apify)
```bash
cd /Users/forest/do-better-workspace
python .claude/skills/xhs-analyzer/scripts/fetch_xhs.py "<URL>" --max 50 \
  --out .claude/skills/xhs-analyzer/scripts/_last.json
```
- URL 타입 자동 감지: `/user/profile/` → 계정, `/explore/` 또는 `/discovery/item/` → 노트
- 계정 URL: 프로필 통계 + 최근 노트 목록(지표)
- 노트 URL: 댓글 목록
- 키워드 검색이 필요하면: `--mode search "<키워드>"`

### 2) 번역 + 분석 (Claude가 직접 수행)
`_last.json`을 읽어 다음을 한국어로 정리한다. **별도 번역 API 불필요.**

- **계정/KOL 성과** (계정 URL인 경우)
  - 계정명, 팔로워, 노트수
  - 평균 좋아요/저장/댓글, 참여율
  - 대표 노트 Top3 (제목 한국어 번역 + 지표)
- **댓글 여론·감성** (노트 URL인 경우)
  - 댓글 한국어 번역 (원문 뉘앙스 유지)
  - 감성 분류: 긍정 / 부정 / 중립 비율(%)
  - 주요 반응 키워드 (자주 나온 호평/불만/질문)
  - 뉴믹스(Newmix) 브랜드 언급 여부 및 맥락
  - ⚠️ 부정/불만 댓글은 요약하지 말고 대표 원문 1~3개를 번역해 그대로 보여줄 것

감성 분류 기준:
- 긍정: 호평, 구매의사, 추천, 칭찬
- 부정: 불만, 실망, 비판, 가격/맛/서비스 지적
- 중립: 질문, 정보, 단순 태그/이모지

### 3) 구글 시트 누적
분석 결과를 행으로 만들어 JSON 파일로 저장한 뒤 write_sheet.py 호출.

계정 탭(account) 행 순서:
`[수집일, URL, 계정명, 팔로워, 노트수, 평균좋아요, 평균저장, 평균댓글, 대표노트Top3(한국어), 비고]`

노트 탭(note) 행 순서:
`[수집일, URL, 노트제목(중문), 노트제목(한국어), 좋아요, 저장, 댓글수, 조회수, 참여율, 긍정%, 부정%, 중립%, 주요반응키워드, 뉴믹스언급, 한줄요약]`

```bash
# rows.json 예: {"tab": "note", "rows": [[...], ...]}
python .claude/skills/xhs-analyzer/scripts/write_sheet.py \
  --in .claude/skills/xhs-analyzer/scripts/_rows.json
```
최초 실행 시 추적 스프레드시트를 자동 생성하고 URL을 출력한다.

### 4) 사용자에게 한국어 리포트 출력
- 핵심 지표 요약
- 감성 분포(긍/부/중)
- 주목할 댓글 원문(번역) 1~3개
- 구글 시트 링크

## 출력 포맷 가이드
- 이모지 미사용, 간결한 한국어
- 부정 댓글/매니저 멘트 등 원문은 요약하지 말고 그대로 번역 표시
- 숫자는 천단위 구분, 참여율은 소수점 1자리

## 주의
- Apify 종량제(~$5/1000건). `--max`로 수집량 조절
- 일부 actor는 댓글 수집에 세션 쿠키가 필요할 수 있음 — 댓글이 비면 actor/쿠키 점검
- 추적 스프레드시트는 신규 생성 파일이므로 공유 파일 수정 규칙과 무관
