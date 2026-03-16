# 22-schedule-management (스케줄 관리)

> Google Calendar 기반 스케줄 분석 & 관리
> gws CLI + Claude Code 자동화

---

## 운영 개요

- **데이터 소스**: Google Calendar (forest@grandeclipfnb.com)
- **도구**: gws CLI v0.16.0 (Google Workspace CLI)
- **분석 저장**: Notion "claude code" 페이지 하위
- **관리 주기**: 월 1회 or 분기 1회 분석

---

## 현재 분석 결과 (2026 Q1)

### 시간 투자 비율 (총 250건)

| 카테고리 | 비율 | 건수 | 설명 |
|----------|------|------|------|
| 🏢 정기 내부 회의 | 33.6% | 84건 | 일간보고, 미래계획본부, 주간 업데이트, 기획타임, 1:1 등 |
| 🏃 개인 | 20.0% | 50건 | 필라테스, 목글, 목공, 지푸라기, 개인 약속 |
| 🤝 외부 미팅 | 18.4% | 46건 | 파트너/유통/노무/틱톡/롯백 등 |
| 🏪 매장/오프라인 | 9.6% | 24건 | 한남/북촌/성수 매장 운영 |
| 👥 HR/면담 | 5.2% | 13건 | 1차 면담, 목표세팅, 채용 인터뷰 |
| 📚 문화/학습 | 5.2% | 13건 | 뉴믹스터디, 북클럽, 독서타임 |
| 🌏 아마존/해외 | 4.0% | 10건 | 아마존 입점, Phase 2, KOTRA HK |
| 🎨 브랜딩/콘텐츠 | 4.0% | 10건 | 큰그림 연구소, 미디어, 캠페인 |

### 업무 vs 개인

- **업무 80%** (200건) | **개인 20%** (50건)

### 정기 루틴

| 주기 | 일정 |
|------|------|
| 매일 | 일간보고 (09:30) |
| 매주 월 | 뉴믹스 디자인 요청, 주간 업데이트, 미래계획본부 |
| 매주 화 | 보미님 북촌, 이것저것 기획타임 |
| 매주 수 | 뉴믹스터디 (격주), 목글 |
| 매주 토 | 목공 (14:00) |
| 격주 | 봉진<>규림 1:1, 자금집행 결재 |
| 월 1회 | 전 구성원 정기회의, 월간뉴믹스, 오프라인 정기미팅, 뉴마센, 북클럽 |
| 주 1~2회 | 필라테스 |

---

## 자주 쓰는 명령어

### 스케줄 조회

```bash
# 오늘 일정
gws calendar +agenda

# 특정 기간 일정 조회
gws calendar events list --params '{
  "calendarId": "primary",
  "timeMin": "2026-04-01T00:00:00+09:00",
  "timeMax": "2026-07-01T00:00:00+09:00",
  "singleEvents": true,
  "orderBy": "startTime",
  "maxResults": 250
}'

# 일정 추가
gws calendar +insert --summary "미팅" --start "2026-03-15T14:00:00"
```

### 이메일 관리

```bash
# 미읽은 메일 요약
gws gmail +triage

# 메일 보내기
gws gmail +send --to recipient@gmail.com --subject "제목" --body "내용"

# 최근 메일 조회
gws gmail users messages list --params '{"userId": "me", "maxResults": 5}'
```

### 크로스 서비스

```bash
# 오늘 일정 + 미완료 할 일
gws workflow +standup-report

# 주간 요약
gws workflow +weekly-digest
```

---

## Notion 연동

### 생성된 페이지

| 페이지 | 내용 | 날짜 |
|--------|------|------|
| [📧 이메일 정리](https://www.notion.so/2026-03-14-3236ecb2113081798bbcd748580d6ca5) | 최근 메일 5개 요약 + 액션 아이템 | 2026-03-14 |
| [📅 스케줄 Q1 분석](https://www.notion.so/2026-Q1-3236ecb2113081b6b7b9f9d38491071f) | 1-3월 캘린더 카테고리 분석 + 퍼센티지 | 2026-03-14 |

### Notion 부모 페이지

- ID: `3236ecb2113080329a46ebef74fe4d4a`
- 이름: "claude code"
- 용도: Claude Code 자동화 결과 저장

---

## 운영 프로세스

### 월간 스케줄 리뷰

1. `gws calendar events list`로 해당 월 일정 추출
2. 카테고리별 분류 & 시간 투자 비율 계산
3. Notion에 분석 페이지 생성
4. 전월 대비 변화 추적

### 일간 이메일 정리

1. `gws gmail +triage`로 미읽은 메일 확인
2. 액션 필요한 메일 추출
3. 필요 시 Notion에 정리 페이지 생성

---

## 환경 설정

- **gws CLI**: `~/local/bin/gws` (v0.16.0)
- **Node.js**: `~/local/bin/node` (v22.14.0)
- **PATH**: `~/.zshrc`에 `$HOME/local/bin` 등록됨
- **인증**: `~/.config/gws/credentials.enc` (AES-256-GCM)
- **MCP**: `.mcp.json`에 gws 서버 등록 (gmail,calendar,drive,sheets,docs,tasks)
