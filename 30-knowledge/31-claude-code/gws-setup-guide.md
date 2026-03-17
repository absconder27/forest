# gws (Google Workspace CLI) 설정 가이드

> Google 공식 팀이 만든 AI 에이전트 + 인간 겸용 Workspace CLI

---

## 설치 완료 상태 (2026-03-14)

- **gws 버전**: v0.16.0
- **Node.js**: v22.14.0 (`~/local/bin/`)
- **인증 계정**: forest@grandeclipfnb.com
- **설정 경로**: `~/.config/gws/`
- **MCP 연동**: `.mcp.json`에 등록됨

---

## 활성화된 Scope

| 서비스 | Scope |
|--------|-------|
| Drive | `drive` |
| Sheets | `spreadsheets` |
| Gmail | `gmail.modify` |
| Calendar | `calendar` |
| Docs | `documents` |
| Slides | `presentations` |
| Tasks | `tasks` |
| Cloud Pub/Sub | `pubsub` |
| Cloud Platform | `cloud-platform` |

---

## 자주 쓰는 명령어

### 명령어 구조

- **API 직접 호출**: `gws <서비스> <리소스> <메서드> --params '...' --json '...'`
- **헬퍼 커맨드**: `gws <서비스> +<헬퍼이름> --옵션`

### Gmail

```bash
gws gmail +triage                    # 미읽은 메일 요약
gws gmail +send --to X --subject "제목" --body "내용"  # 메일 보내기
gws gmail +reply --message-id ID --body "답장"         # 답장
gws gmail +forward --message-id ID --to X              # 전달
gws gmail +watch                     # 새 메일 실시간 감지
```

### Calendar

```bash
gws calendar +agenda                 # 오늘 일정
gws calendar +insert --summary "미팅" --start "2026-03-15T14:00:00"  # 일정 추가
```

### Drive

```bash
gws drive files list --params '{"pageSize": 10}'       # 파일 목록
gws drive +upload ./file.pdf --name "파일명"            # 업로드
```

### Sheets

```bash
gws sheets +read --spreadsheet ID --range 'Sheet1!A1:C10'   # 읽기
gws sheets +append --spreadsheet ID --values "Alice,95"      # 행 추가
```

### Tasks

```bash
gws tasks tasklists list             # 할 일 목록
```

### Workflow (크로스 서비스)

```bash
gws workflow +standup-report         # 오늘 일정 + 미완료 할 일 요약
gws workflow +meeting-prep           # 다음 미팅 준비
gws workflow +email-to-task          # 메일 → Tasks 변환
gws workflow +weekly-digest          # 주간 요약
```

---

## MCP 연동

`.mcp.json`에 등록되어 Claude Code에서 직접 Google Workspace 도구 사용 가능:

```json
{
  "mcpServers": {
    "gws": {
      "command": "/Users/forestkim/local/bin/gws",
      "args": ["mcp", "-s", "gmail,calendar,drive,sheets,docs,tasks"]
    }
  }
}
```

---

## 스키마 조회

파라미터가 뭔지 모를 때:

```bash
gws schema drive.files.list
gws schema gmail.users.messages.list
gws schema calendar.events.list
```

---

## 재인증이 필요할 때

```bash
gws auth login
```

---

## 참고

- GitHub: https://github.com/googleworkspace/cli
- npm: https://www.npmjs.com/package/@googleworkspace/cli
