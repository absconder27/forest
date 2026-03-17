# Claude Code Skills & Commands 공식 가이드

> Claude Code 커스텀 스킬 제작을 위한 종합 레퍼런스
> 공식 문서 기반 정리 (2025.05 기준)

---

## 1. Skills 개요

Custom Slash Commands가 **Skills** 시스템으로 통합됨.
Skills는 YAML frontmatter가 포함된 마크다운 파일로, Claude의 기능을 확장한다.

- `.claude/commands/deploy.md` (레거시) → 여전히 작동
- `.claude/skills/deploy/SKILL.md` (신규) → 권장 방식
- `/skill-name`으로 호출하거나 Claude가 자동 로드

---

## 2. 파일 구조

### 기본 구조

```yaml
---
[YAML FRONTMATTER - 설정 필드]
---

[MARKDOWN CONTENT - Claude가 따를 지시사항]
```

### Frontmatter 필드 (모두 선택사항)

| 필드 | 타입 | 설명 | 예시 |
|------|------|------|------|
| `name` | string | 슬래시 커맨드 표시명 (최대 64자, 소문자+숫자+하이픈) | `deploy` |
| `description` | string | **권장** - 스킬 용도 설명. Claude가 자동 로드 판단에 사용 | `Deploy the app to production` |
| `argument-hint` | string | 자동완성 시 인수 힌트 | `[issue-number]` |
| `disable-model-invocation` | boolean | `true` 설정 시 Claude 자동 로드 차단, 수동 `/name`만 가능 | `true` |
| `user-invocable` | boolean | `false` 설정 시 `/` 메뉴에서 숨김, Claude만 사용 | `false` |
| `allowed-tools` | string/array | 스킬 활성 시 권한 요청 없이 사용 가능한 도구 | `Read, Grep` |
| `model` | string | 스킬 활성 시 사용할 모델 | `claude-opus` |
| `context` | string | `fork` 설정 시 격리된 서브에이전트에서 실행 | `fork` |
| `agent` | string | `context: fork` 시 서브에이전트 타입 | `Explore`, `Plan` |
| `hooks` | object | 스킬 라이프사이클에 스코프된 훅 | 아래 참조 |

### 디렉토리 구조

```
# 단순 스킬
simple-skill/
├── SKILL.md              (필수)
└── [보조 파일 선택사항]

# 복합 스킬
complex-skill/
├── SKILL.md              (메인 지시사항, 500줄 미만 권장)
├── reference.md          (상세 API 문서)
├── examples.md           (사용 예시)
├── templates/
│   └── template.md
└── scripts/
    ├── validate.sh
    └── helper.py
```

---

## 3. 스킬 저장 위치 & 스코프

| 위치 | 경로 | 범위 | 용도 |
|------|------|------|------|
| **Personal** | `~/.claude/skills/<skill-name>/SKILL.md` | 모든 프로젝트 | 개인 워크플로우 |
| **Project** | `.claude/skills/<skill-name>/SKILL.md` | 해당 프로젝트만 | 팀 공유 표준 |
| **Enterprise** | 관리형 정책 위치 | 조직 전체 | 회사 표준 |
| **Plugin** | `<plugin>/skills/<skill-name>/SKILL.md` | 플러그인 활성 시 | 배포용 확장 |

**우선순위** (높은 것이 우선): Enterprise > Personal > Project > Plugin

### 레거시 Commands 호환

`.claude/commands/` 파일도 여전히 작동하며 자동으로 스킬로 변환됨.

### 모노레포 자동 탐지

```
monorepo/
├── packages/
│   ├── frontend/
│   │   └── .claude/skills/    # frontend 작업 시 자동 로드
│   └── backend/
│       └── .claude/skills/    # backend 작업 시 자동 로드
```

---

## 4. 변수 & 문자열 치환

| 변수 | 설명 | 예시 |
|------|------|------|
| `$ARGUMENTS` | 호출 시 전달된 모든 인수 | `/fix-issue 123` → `123` |
| `$ARGUMENTS[N]` | N번째 인수 (0부터) | `$ARGUMENTS[0]` = 첫 번째 |
| `$N` | `$ARGUMENTS[N]` 축약형 | `$0` = 첫 번째, `$1` = 두 번째 |
| `${CLAUDE_SESSION_ID}` | 현재 세션 ID | 로깅/세션별 파일용 |
| `${CLAUDE_SKILL_DIR}` | SKILL.md가 위치한 디렉토리 | 번들 스크립트 참조용 |

### 동적 컨텍스트 주입 (전처리)

`` !`command` `` 구문으로 셸 명령을 **Claude에게 보내기 전** 실행:

```yaml
---
name: pr-summary
description: PR 변경사항 요약
context: fork
agent: Explore
allowed-tools: Bash(gh *)
---

## PR 컨텍스트
- PR diff: !`gh pr diff`
- PR 코멘트: !`gh pr view --comments`
- 변경된 파일: !`gh pr diff --name-only`

## 할 일
이 PR을 요약해주세요...
```

명령이 먼저 실행되고, 출력이 플레이스홀더를 대체함. Claude는 최종 렌더링된 프롬프트만 봄.

---

## 5. 호출 제어

| 설정 | 사용자 호출 | Claude 호출 | 용도 |
|------|------------|-------------|------|
| (기본값) | O | O | 일반 스킬 |
| `disable-model-invocation: true` | O | X | 배포, 커밋 등 부작용 있는 작업 |
| `user-invocable: false` | X | O | 백그라운드 지식 |

---

## 6. allowed-tools 상세

```yaml
---
name: safe-reader
description: 파일을 안전하게 읽기만 함
allowed-tools: Read, Grep, Glob
---
```

- 나열된 도구: 스킬 활성 시 권한 요청 없이 사용 가능
- 나열되지 않은 도구: 여전히 승인 필요
- MCP 도구도 지정 가능: `mcp__github__*`

---

## 7. 인수 전달

### 전체 인수

```yaml
---
name: fix-issue
description: GitHub 이슈 수정
---

GitHub 이슈 #$ARGUMENTS를 수정해주세요.
```

사용: `/fix-issue 123` → "GitHub 이슈 #123를 수정해주세요."

### 개별 인수

```yaml
---
name: migrate-component
description: 컴포넌트 마이그레이션
---

$0 컴포넌트를 $1에서 $2로 마이그레이션해주세요.
```

사용: `/migrate-component SearchBar React Vue`

---

## 8. 서브에이전트 실행 (`context: fork`)

```yaml
---
name: deep-research
description: 주제를 심층 조사
context: fork
agent: Explore
---

$ARGUMENTS에 대해 철저히 조사해주세요:
1. Glob과 Grep으로 관련 파일 찾기
2. 코드 읽고 분석
3. 구체적 파일 참조와 함께 요약
```

**특징**:
- 격리된 실행 환경
- 대화 히스토리 접근 불가
- 결과는 메인 대화에 요약됨
- 사용 가능한 에이전트: `Explore` (읽기 전용), `Plan`, `general-purpose`

---

## 9. 빌트인 스킬

| 스킬 | 용도 |
|------|------|
| `/batch <instruction>` | 코드베이스 전체 대규모 병렬 변경 |
| `/claude-api` | Claude API & Agent SDK 레퍼런스 로드 |
| `/debug [description]` | 세션 디버그 로그 분석 |
| `/loop [interval] <prompt>` | 프롬프트 반복 실행 |
| `/simplify [focus]` | 코드 품질 검토 & 수정 |

---

## 10. 스킬 작성 베스트 프랙티스

### 구조 & 명확성

1. **SKILL.md는 500줄 미만** - 상세 내용은 별도 파일로
2. **마크다운 헤더 사용** - 계층적 섹션 구성
3. **description을 구체적으로** - "앱 배포" < "프로덕션 AWS에 배포"
4. **구체적 지시** - "`npm test` 실행 후 커밋" > "변경사항 테스트"

### 네이밍

- 소문자, 숫자, 하이픈만 (최대 64자)
- 설명적으로: `/fix-github-issue`, `/deploy-to-aws`
- 피할 것: `/x`, `/do-stuff`

### Description 품질

description은 Claude가 스킬 로드 여부를 판단하는 핵심:

```
# 나쁨
description: "데이터베이스 유틸리티"

# 좋음
description: "프로덕션 PostgreSQL 데이터베이스 쿼리. 사용자 데이터 조회,
계정 상태 확인, 마이그레이션 검증 시 사용."
```

### Skill vs CLAUDE.md

- **CLAUDE.md**: 지속적 프로젝트 지시, 코딩 표준, 컨벤션
- **Skills**: 실행 가능한 워크플로우, 도구, 반복 작업

---

## 11. CLAUDE.md 베스트 프랙티스

### 위치 & 범위

| 위치 | 범위 | 공유 |
|------|------|------|
| `./CLAUDE.md` 또는 `./.claude/CLAUDE.md` | 프로젝트 | O (버전 관리) |
| `~/.claude/CLAUDE.md` | 개인 (모든 프로젝트) | X |
| 관리형 정책 위치 | 조직 | O (관리자) |

### 핵심 원칙

1. **200줄 이내** - 길수록 컨텍스트 소모 증가, 준수율 감소
2. **명확한 구조** - 헤더, 불릿, 그룹
3. **구체적이고 측정 가능**:
   - "2칸 들여쓰기 사용" ✓
   - "코드를 적절히 포맷" ✗
4. **프로젝트 아키텍처 문서화** - 디렉토리 구조, 핵심 패턴
5. **빌드/테스트 명령어 명시** - 정확한 명령어
6. **충돌하는 규칙 제거** - 두 규칙이 모순되면 Claude가 임의 선택

### 규칙 모듈화 (`.claude/rules/`)

대규모 프로젝트에서 CLAUDE.md를 분리:

```
.claude/
├── CLAUDE.md              (메인 지시사항)
└── rules/
    ├── code-style.md      (포맷, 네이밍)
    ├── testing.md         (테스트 구조, 커버리지)
    ├── security.md        (인증, 유효성 검사)
    ├── frontend/
    │   └── react.md       (React 특화 규칙)
    └── backend/
        └── api.md         (API 설계 규칙)
```

### 경로별 규칙

```yaml
---
paths:
  - "src/api/**/*.ts"
  - "src/handlers/**/*.ts"
---

# API 개발 규칙
- 모든 엔드포인트에 입력 유효성 검사 포함
- 표준 에러 응답 형식 사용
```

### Import 구문

```markdown
# 프로젝트 개요
@README.md 참조

# 아키텍처
@docs/architecture.md 참조
```

상대 경로로 해석. 최대 5단계 재귀 import.

---

## 12. Hooks 시스템

셸 명령/스크립트가 특정 라이프사이클 시점에 실행됨.

### Hook 위치

| 위치 | 범위 |
|------|------|
| `~/.claude/settings.json` | 모든 프로젝트 |
| `.claude/settings.json` | 단일 프로젝트 (공유 가능) |
| `.claude/settings.local.json` | 단일 프로젝트 (로컬만) |
| 스킬 frontmatter | 스킬 활성 시만 |

### 주요 Hook 이벤트

| 이벤트 | 시점 | Matcher | 차단 가능 |
|--------|------|---------|-----------|
| `PreToolUse` | 도구 실행 전 | 도구 이름 | O |
| `PostToolUse` | 도구 성공 후 | 도구 이름 | O |
| `SessionStart` | 세션 시작/재개 | `startup`, `resume`, `clear`, `compact` | X |
| `UserPromptSubmit` | 사용자 프롬프트 제출 | - | O |
| `Stop` | Claude 응답 완료 | - | O |
| `Notification` | 알림 발송 | 타입 | X |
| `SubagentStart/Stop` | 서브에이전트 생성/종료 | 에이전트 타입 | X |

### Hook 구조

```json
{
  "hooks": {
    "EVENT_NAME": [
      {
        "matcher": "pattern",
        "hooks": [
          {
            "type": "command",
            "command": "path/to/script.sh"
          }
        ]
      }
    ]
  }
}
```

### Hook 타입

**1. Command** (가장 일반적)
```json
{
  "type": "command",
  "command": "/path/to/script.sh",
  "timeout": 600,
  "async": false
}
```

**2. HTTP**
```json
{
  "type": "http",
  "url": "http://localhost:8080/hooks",
  "headers": {"Authorization": "Bearer $TOKEN"},
  "timeout": 30
}
```

**3. Prompt** (단일 LLM 턴, yes/no 판단)
```json
{
  "type": "prompt",
  "prompt": "이것이 안전한지 평가: $ARGUMENTS",
  "model": "claude-haiku",
  "timeout": 30
}
```

**4. Agent** (멀티턴 서브에이전트)
```json
{
  "type": "agent",
  "prompt": "테스트 통과 확인: $ARGUMENTS",
  "timeout": 60
}
```

### Exit 코드

| 코드 | 의미 |
|------|------|
| **0** | 성공; stdout에서 JSON 파싱 |
| **2** | 액션 차단; stderr를 Claude에게 피드백 |
| **기타** | 비차단 에러; verbose 모드에서 표시 |

### Hook 예시

**편집 후 자동 포맷:**
```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          {
            "type": "command",
            "command": "jq -r '.tool_input.file_path' | xargs npx prettier --write"
          }
        ]
      }
    ]
  }
}
```

**파괴적 명령 차단:**
```bash
#!/bin/bash
INPUT=$(cat)
COMMAND=$(echo "$INPUT" | jq -r '.tool_input.command')

if [[ "$COMMAND" =~ rm\ -rf ]]; then
  echo "차단: 파괴적 rm -rf 불허" >&2
  exit 2
fi
exit 0
```

### 스킬 내 Hook 정의

```yaml
---
name: secure-operations
description: 안전한 DB 작업
hooks:
  PreToolUse:
    - matcher: "Bash"
      hooks:
        - type: command
          command: "./scripts/validate-sql.sh"
---
```

### Matcher 패턴

```
"Bash"                # 정확히 일치
"Edit|Write"          # 여러 개
"mcp__.*__read"       # MCP 도구
"startup"             # SessionStart 소스
""                    # 전체 매치
```

---

## 13. MCP 통합

MCP 서버를 스킬에 스코프 가능. `.mcp.json`에서 설정 후 `allowed-tools`에서 참조:

```yaml
---
name: github-operations
description: GitHub 작업
allowed-tools: Bash, mcp__github__*
---
```

MCP 도구 네이밍: `mcp__<server>__<tool>` (예: `mcp__github__search_repositories`)

---

## 14. 완전한 예제

### 프로젝트 구조

```
my-project/
├── .claude/
│   ├── CLAUDE.md
│   ├── settings.json
│   ├── rules/
│   │   ├── code-style.md
│   │   └── testing.md
│   └── skills/
│       ├── fix-issue/
│       │   ├── SKILL.md
│       │   └── scripts/
│       │       └── validate.sh
│       └── deploy/
│           ├── SKILL.md
│           └── templates/
│               └── deploy-checklist.md
```

### 스킬 예제: GitHub 이슈 수정

```yaml
---
name: fix-issue
description: GitHub 이슈 번호로 이슈 수정. /fix-issue 123으로 사용
argument-hint: "[issue-number]"
disable-model-invocation: true
allowed-tools: Read, Write, Bash, Grep
---

GitHub 이슈 #$ARGUMENTS 수정:

1. 이슈 설명을 읽고 요구사항 파악
2. 관련 소스 파일 찾기
3. 코드 표준에 따라 수정 구현
4. 테스트 추가/업데이트
5. 실행: `npm test` && `npm run lint`
6. 커밋: `git add . && git commit -m "Fix: #$ARGUMENTS - 명확한 설명"`
```

### 스킬 예제: 배포

```yaml
---
name: deploy
description: 프로덕션에 앱 배포
disable-model-invocation: true
context: fork
agent: Plan
---

앱 배포:

1. 테스트 통과 확인: `npm test`
2. 빌드: `npm run build`
3. 배포 체크리스트 실행: @templates/deploy-checklist.md
4. 프로덕션 배포
5. 배포 성공 확인

모든 체크가 통과해야만 진행.
```

---

## 15. 트러블슈팅

### 스킬이 트리거되지 않을 때

1. `disable-model-invocation`이 `true`가 아닌지 확인
2. description에 사용자가 말할 키워드 포함 확인
3. `/skill-name`으로 직접 호출 시도

### 스킬이 너무 자주 트리거될 때

1. description을 더 구체적으로
2. 수동 호출만 원하면 `disable-model-invocation: true`

### Claude가 스킬을 못 볼 때

- 스킬이 너무 많으면 컨텍스트 예산 초과 (컨텍스트 윈도우의 2%)
- `/context`로 제외된 스킬 확인
- `SLASH_COMMAND_TOOL_CHAR_BUDGET` 환경변수로 오버라이드

### CLAUDE.md가 잘 안 따라질 때

1. `/memory`로 파일 로드 확인
2. 지시사항을 더 구체적으로
3. 여러 CLAUDE.md 간 충돌 확인
4. **200줄 이내**가 최적 준수율

---

## 16. 빠른 참조

### 스킬 생성

```bash
mkdir -p .claude/skills/my-skill
# .claude/skills/my-skill/SKILL.md 생성:
# - YAML frontmatter (name, description)
# - Markdown 지시사항
```

### 설정 확인

- `/memory` - 모든 CLAUDE.md, rules, auto memory
- `/hooks` - 설정된 훅 확인
- `/context` - 컨텍스트 사용량과 토큰 비용

### 스킬 호출

```
/skill-name                          # 인수 없이
/skill-name arg1 arg2 arg3          # 인수와 함께
/fix-issue 123                       # 예시
/migrate-component Navbar React Vue # 여러 인수
```
