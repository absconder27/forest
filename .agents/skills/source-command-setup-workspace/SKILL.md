---
name: "source-command-setup-workspace"
description: "Migrated source command `setup-workspace`"
---

# source-command-setup-workspace

Use this skill when the user asks to run the migrated source command `setup-workspace`.

## Command Template

# Setup Workspace - 초기 설정 마법사

Do Better Workspace를 처음 사용할 때 실행하는 대화형 설정 도구입니다.
**AGENTS.md를 자동으로 생성**하여 Codex가 프로젝트 맥락을 이해할 수 있게 합니다.

---

## 실행 흐름

### Step 1: 환영 및 안내

다음 메시지로 시작:

```
안녕하세요! Do Better Workspace 초기 설정을 시작합니다.

몇 가지 질문을 통해 AGENTS.md 파일을 자동 생성해드릴게요.
이 파일은 Codex가 당신의 프로젝트 맥락을 이해하는 핵심 파일입니다.

준비되셨으면 진행할게요!
```

---

### Step 2: 사용자 정보 수집 (대화형)

**순서대로 하나씩 질문하세요:**

#### Q1. 이름
```
이름이 어떻게 되세요?
```

#### Q2. 역할/직업
```
어떤 일을 하고 계세요? (예: 마케터, 사업 운영자, 프리랜서, 학생 등)
```

#### Q3. 주요 관심사
```
주로 어떤 분야에 관심이 있으세요? (예: 마케팅, 프로젝트 관리, 글쓰기, 자동화 등)
```

#### Q4. 워크스페이스 용도
```
이 워크스페이스를 어떤 용도로 사용하실 건가요?
(예: 개인 업무 관리, 프로젝트 문서화, 학습 기록, 아이디어 정리 등)
```

---

### Step 3: AGENTS.md 자동 생성

수집한 정보로 워크스페이스 루트의 `AGENTS.md` 파일을 생성합니다.

**생성할 AGENTS.md 템플릿:**

```markdown
# AGENTS.md

## 사용자 프로필

**이름**: {이름}
**역할**: {역할/직업}
**주요 관심사**: {주요 관심사}

## 워크스페이스 목적

{워크스페이스 용도}

## 폴더 구조 (Johnny Decimal)

```
00-inbox/       - 빠른 캡처 (임시 보관)
00-system/      - 시스템 설정, 템플릿, 가이드
10-projects/    - 활성 프로젝트 (시한부)
20-operations/  - 지속적 운영 업무
30-knowledge/   - 지식 아카이브
40-personal/    - Daily Note, Todos
50-resources/   - 참고 자료
90-archive/     - 완료된 프로젝트
```

## 주요 커맨드

| 커맨드 | 용도 |
|--------|------|
| `/daily-note` | 오늘 Daily Note 생성 |
| `/thinking-partner` | 생각 정리 파트너 |
| `/todo`, `/todos` | 할 일 관리 |

## 작업 규칙

- 파일 수정 시 기존 파일 편집 우선 (새 파일 생성 최소화)
- 커밋은 요청 시에만
- Johnny Decimal 네이밍: `[숫자]-[설명적-이름]`

## 현재 진행 중인 프로젝트

(프로젝트가 생기면 여기에 추가)

---

*AGENTS.md는 Codex가 프로젝트 맥락을 이해하는 핵심 파일입니다.*
*자세한 가이드: `00-system/03-guides/Codex-MD-BEST-PRACTICES.md`*
```

**중요**:
- 파일 경로는 실제 워크스페이스 루트에 생성
- 기존 AGENTS.md가 있으면 덮어쓸지 확인

---

### Step 4: 필수 폴더/파일 생성

1. **첫 Daily Note 생성**
   - 경로: `40-personal/41-daily/{YYYY-MM}/{YYYY-MM-DD}.md`
   - 템플릿: `00-system/01-templates/daily-note-template.md` 사용

2. **할 일 파일 확인**
   - 경로: `40-personal/46-todos/active-todos.md`
   - 없으면 빈 파일 생성

---

### Step 5: 완료 안내

```
설정이 완료되었습니다! 🎉

생성된 파일:
- AGENTS.md (프로젝트 컨텍스트)
- 40-personal/41-daily/{오늘날짜}.md (첫 Daily Note)

다음 단계:
1. `/daily-note` - 매일 Daily Note 작성
2. `/thinking-partner` - 생각 정리가 필요할 때
3. README.md - 폴더 구조 자세히 알아보기

궁금한 점이 있으면 언제든 물어보세요!
```

---

## 주의사항

- **하나씩 질문**: 한 번에 여러 질문하지 않기
- **간단하게**: 복잡한 설명 없이 핵심만
- **덮어쓰기 확인**: 기존 파일이 있으면 반드시 확인
- **경로 정확히**: AGENTS.md는 워크스페이스 루트에 생성

---

## 재실행

언제든 `/setup-workspace`로 다시 실행 가능합니다.
기존 AGENTS.md가 있으면 덮어쓸지 물어봅니다.
