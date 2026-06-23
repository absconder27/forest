# 14-industry-best-practices Scripts

양식 6종을 Google Docs / Slides / Notion으로 옮기는 자동화 스크립트.

## 안전 원칙

- **기존 파일은 절대 수정하지 않는다** (CLAUDE.md 규칙)
- 모든 출력은 **새 파일/새 폴더/새 DB**로 생성
- 모든 스크립트는 `--dry-run` 플래그 지원 — 무엇이 만들어질지 미리 확인
- 실행 결과는 콘솔에 URL/ID로 출력 (사용자가 직접 확인 후 사용)

## 스크립트 목록

| # | 스크립트 | 대상 | 상태 |
|---|---|---|---|
| 1 | `convert_md_to_docs.py` | one-pager / brief / agenda / retro → Google Docs | v1.0 PoC |
| 2 | `create_deck_master.py` | 발표 덱 마스터 → Google Slides | TODO |
| 3 | `create_decision_log_notion.py` | Decision log → Notion DB | TODO |

---

## 1. `convert_md_to_docs.py` — 양식 4종 → Google Docs

마크다운 양식 4종을 Google Docs로 업로드한다. Drive API의 mime 자동 변환 기능을 사용해서 안전하게 처리.

**대상 파일** (`07-templates-v1/`)
- `01-one-pager.md`
- `02-creative-brief.md`
- `03-meeting-agenda.md`
- `05-retrospective.md`

**저장 위치**: 사용자 Drive 루트 안에 `newmix-templates-v1` 폴더 자동 생성

**사용법**
```bash
# 무엇이 만들어질지 미리 확인
python3 convert_md_to_docs.py --dry-run --all

# 1개만 변환 (테스트)
python3 convert_md_to_docs.py --template one-pager

# 4종 전체 변환
python3 convert_md_to_docs.py --all
```

**출력 예시**
```
대상 폴더: newmix-templates-v1
폴더 ID: 1abc...
✓ 뉴믹스_one-pager_v1.0_2026-05-20
   https://docs.google.com/document/d/...
```

---

## 2. `create_deck_master.py` — 발표 덱 마스터 → Google Slides (TODO)

검정 배경 16:9 시그니처 마스터 슬라이드 + 7개 레이아웃 자동 생성. 기존 `create_incentive_slides_v4.py`의 구조를 참고 구현체로 사용 예정.

대상 레이아웃:
1. 표지 (검정 배경, 중앙 큰 제목)
2. 헤더 4칸 + 좌측 큰 제목 + ●/○ 불릿 + 우측 이미지
3. 고객 장면 Hook
4. 1슬라이드 1메시지 (텍스트)
5. Show It (이미지 풀블리드)
6. 차트 (무채색 팔레트)
7. 마무리 / Q&A

---

## 3. `create_decision_log_notion.py` — Decision log → Notion DB (TODO)

Notion API로 Decision log DB를 자동 생성. 속성과 페이지 템플릿까지.

대상 속성:
- 제목 / 카테고리 / 상태 / 결정자 / 결정일 / 재검토 시점 / 영향 범위 / 관련 프로젝트

페이지 본문 템플릿:
- 상황 / 선택지 / 결정 / 근거 / 우려사항 / 트레이드오프 / 6개월 후 목표 / 재검토 트리거

---

## 의존성

- `00-system/02-scripts/gws/gws_auth.py` — 공통 인증
- `00-system/02-scripts/gws/credentials.json` — OAuth 2.0 자격증명 (이미 설정됨)
- 환경변수 `NOTION_TOKEN` — Notion DB 스크립트용

---

## 실행 후 다음 단계 (수동)

1. 생성된 Google Docs URL을 팀(서원·은지·우연·새봄)에게 공유
2. 1주일 사용 후 v1.1 개선점 회고
3. v1.1 반영 시 마크다운 마스터 (`07-templates-v1/`)를 먼저 수정한 뒤 스크립트 재실행
