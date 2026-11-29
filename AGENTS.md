# AGENTS.md

## Google Workspace API 연동

- OAuth 2.0 인증 완료 (2026-03-14)
- 연결된 API: Calendar, Sheets, Gmail, Drive, Docs
- 계정: forest@grandeclipfnb.com
- GCP 프로젝트: My Project 20948, 클라이언트 ID: gws-cli
- 인증 스크립트: `00-system/02-scripts/gws/gws_auth.py`
- 사용법: `get_service('gmail')`, `get_service('calendar')`, `get_service('sheets')`, `get_service('drive')`, `get_service('docs')`
- **Drive/Docs 쓰기 주의사항**: 여러 명이 공유하는 파일이 많으므로 기존 파일 직접 수정 절대 금지. 반드시 새 파일(초안)을 생성하여 사용자 확인 후 처리. 실수 시 되돌릴 수 없음.

```python
# 사용 예시
import sys
sys.path.insert(0, '00-system/02-scripts/gws')
from gws_auth import authenticate, get_service

service = get_service('gmail')  # or 'calendar', 'sheets', 'drive', 'docs'
```

## Notion API 연동

- Integration: "Codex" (snow.m 워크스페이스)
- NOTION_TOKEN 환경변수 필요
- 스크립트: `.Codex/skills/notion-handler/scripts/notion_api.py`
- 연결된 페이지: "규림의 AI 실험실" (`32354606784f800296b8c087c5006d03`)

## 뉴믹스 팀 구성

### 경영진
| 이름 | 직책 | 이메일 |
|------|------|--------|
| 김봉진 | 의장 (Chairman) | hibong@grandeclip.com |
| 이동진 | 그란데클립 코리아 부대표 | - |
| 설보미 | General CEO, Grandeclip FnB | snowspring@grandeclip.com |

### 뉴믹스 사무실 팀
| 이름 | 직책 | 이메일 |
|------|------|--------|
| 김규림 | 브랜드 디렉터 | forest@grandeclipfnb.com |
| 서원 | Business Lead | one@grandeclipfnb.com |
| 고은지 | Brand Manager (책임) | ejkoh@grandeclipfnb.com |
| 류새봄 | Design Lead | spring@grandeclipfnb.com |
| 송유림 | 온라인 MD | yurim@grandeclipfnb.com |
| 정우연 | Operation Manager (책임) | w55yeon@grandeclipfnb.com |
| 김수민 | Marketer | sooo@grandeclipfnb.com |
| 윤지영 | Designer | jiji@grandeclipfnb.com |
| 박민지 | 영업지원 | phoebe@grandeclipfnb.com |
| 신소은 | 매장 슈퍼바이저 | soeunm@grandeclipfnb.com |

### 그란데클립 본사 (경영관리)
| 이름 | 역할 | 이메일 |
|------|------|--------|
| 송의령 | 경영관리팀 (인사/평가) | ursong@grandeclip.com |
| 박나경 | 경영관리팀 (재무/회계) | nagyeong.park@grandeclip.com |

## GitHub 저장소

- 저장소: https://github.com/absconder27/forest
- 리모트: `origin` → `https://github.com/absconder27/forest.git`
- 기본 브랜치: `main`
