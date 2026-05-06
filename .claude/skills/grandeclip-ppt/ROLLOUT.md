# Option A — Plugin 배포 가이드

`grandeclip-ppt` 스킬을 Claude 플러그인으로 패키징해서 사내 마켓플레이스로 배포하는 절차. 한 번 세팅하면 이후 업데이트는 `git push` 한 번으로 팀 전체에 전파된다.

**소요 시간:** 초기 세팅 2–3시간. 이후 업데이트 10분 이내.
**필요 도구:** 사내 Private Git 서버 (GitHub / GitLab / Gitea 등), 설치 권한 있는 팀원 계정.

---

## 왜 플러그인 방식인가

Cowork / Claude Code는 다른 사내 플러그인(`product-management`, `design`, `engineering`, `productivity`, `brand-voice`)과 동일한 구조로 우리 스킬을 패키징하면 된다. 팀원은 Claude 설정에서 마켓플레이스 URL 한 줄 추가만 하면 자동으로 최신 버전을 받게 된다. 업데이트는 `git push` → 팀원 재시작 시 자동 pull → 별도 공지 없이도 최신판 사용.

## 전체 플로우

```
[로컬 grandeclip-ppt/]
         ↓ 플러그인 구조로 재패키징
[Git repo: grandeclip-plugins]
         ↓ 마켓플레이스 등록
[Claude 설정에 URL 추가]
         ↓ 자동 인스톨
[팀원 Claude에서 사용 가능]
```

---

## Step 1 — 플러그인 폴더 구조로 재패키징

현재 우리가 만든 파일은 **스킬 폴더 하나**다. 플러그인이 되려면 이걸 바깥에 한 겹 더 감싸야 한다. 최종 구조:

```
grandeclip-plugins/                       # ← Git repo 루트
├── .claude-plugin/
│   ├── plugin.json                       # 플러그인 메타데이터
│   └── marketplace.json                  # (선택) 마켓플레이스 메타데이터
├── README.md                             # 팀원용 설치 가이드
├── LICENSE
└── skills/
    └── grandeclip-ppt/                   # ← 지금 우리가 만든 내용 전체
        ├── SKILL.md
        ├── README.md                     # v1.0 스펙
        ├── assets/
        └── references/
```

### `.claude-plugin/plugin.json` 예시

```json
{
  "name": "grandeclip-ppt",
  "version": "1.0.0",
  "description": "그란데클립 브랜드 가이드에 따른 프레젠테이션 자동 생성 스킬. 30개 공식 레이아웃, 원본 좌표 기반, 한글/영문 혼합 지원.",
  "author": {
    "name": "GrandeClip Brand Team"
  },
  "keywords": ["ppt", "presentation", "그란데클립", "slides", "brand-template"]
}
```

### `.claude-plugin/marketplace.json` 예시 (마켓플레이스 첫 구성 시만)

```json
{
  "name": "grandeclip-internal",
  "owner": { "name": "GrandeClip" },
  "metadata": {
    "description": "그란데클립 사내 전용 Claude 플러그인 마켓플레이스",
    "version": "1.0.0",
    "pluginRoot": "."
  },
  "plugins": [
    {
      "name": "grandeclip-ppt",
      "source": ".",
      "description": "프레젠테이션 자동 생성 스킬",
      "version": "1.0.0",
      "keywords": ["ppt", "presentation", "그란데클립"]
    }
  ]
}
```

---

## Step 2 — 사내 Private Git Repo 세팅

```bash
# 1) 로컬에서 준비
mkdir grandeclip-plugins
cd grandeclip-plugins
mkdir -p .claude-plugin skills

# 2) 현재 스킬 폴더 전체를 skills/ 아래로 복사
cp -r /path/to/grandeclip-ppt skills/

# 3) plugin.json, marketplace.json 작성 (위 Step 1 참조)

# 4) README.md 작성 (Step 4 참조)

# 5) Git init + 최초 커밋
git init
git add .
git commit -m "Initial release: grandeclip-ppt v1.0.0"

# 6) 사내 GitHub / GitLab에 private repo 생성 후 push
git remote add origin git@github.com:grandeclip/plugins.git
git branch -M main
git push -u origin main

# 7) 버전 태그 추가
git tag v1.0.0
git push origin v1.0.0
```

**권장 리포지토리 세팅:**
- Visibility: Private
- Branch protection on `main` (최소 1 reviewer)
- Team members: Read 권한 (설치에 필요)
- Owner: Write 권한 (업데이트 푸시 가능)

---

## Step 3 — 마켓플레이스 등록 & 팀 배포

### 팀원에게 공유할 설치 가이드 (한 번만)

Claude 설정 파일(`~/.claude/settings.json` 또는 Cowork 설정 UI)에 마켓플레이스를 등록:

```json
{
  "marketplaces": [
    {
      "name": "grandeclip-internal",
      "source": {
        "type": "git",
        "url": "git@github.com:grandeclip/plugins.git",
        "branch": "main"
      }
    }
  ]
}
```

또는 UI를 통한다면: `Settings → Plugins → Add Marketplace → Git URL 입력`.

등록 후 `grandeclip-ppt` 플러그인이 목록에 뜨고, "Install" 클릭 한 번으로 끝.

### 버전 업데이트 시

오너 쪽:
```bash
# 1) 수정 작업
cd grandeclip-plugins/skills/grandeclip-ppt
# ... Claude한테 부탁하거나 직접 수정 ...

# 2) plugin.json 버전 bump (예: 1.0.0 → 1.1.0)
# 3) skills/grandeclip-ppt/README.md 의 Changelog 섹션 업데이트

# 4) 커밋 + 태그
git add -A
git commit -m "v1.1.0: add vertical timeline layout (#31)"
git tag v1.1.0
git push origin main --tags
```

팀원 쪽: 별다른 조치 필요 없음. Claude를 다음에 재시작할 때 자동으로 최신판을 pull.

---

## Step 4 — 팀원용 README.md (플러그인 repo 루트)

아래 내용을 `grandeclip-plugins/README.md`로 추가하면 팀원이 알아서 설치 가능:

```markdown
# GrandeClip Claude Plugins

그란데클립 팀 전용 Claude 플러그인 모음.

## 현재 포함된 플러그인

| 이름 | 버전 | 설명 |
|------|------|------|
| `grandeclip-ppt` | 1.0.0 | 브랜드 가이드 기반 PPT 자동 생성 |

## 설치 (팀원용 — 1회만)

### Cowork 앱 사용자
1. Cowork 앱 `Settings → Plugins → Marketplaces` 이동
2. "Add Marketplace" 클릭
3. URL 입력: `git@github.com:grandeclip/plugins.git`
4. 목록에서 `grandeclip-ppt` 선택 후 Install

### Claude Code CLI 사용자
```bash
/plugin marketplace add git@github.com:grandeclip/plugins.git
/plugin install grandeclip-ppt
```

## 사용법

설치 후 Claude에게 자연어로:
- "그란데클립 스타일로 Q2 리뷰 PPT 만들어줘"
- "사내 발표용 슬라이드 15장 만들어줘"
- "이 리서치 결과로 프레젠테이션 만들어줘"

Claude가 자동으로 스킬을 발동해서 브랜드 톤에 맞는 덱을 생성.

## 업데이트 요청

사용하면서 새 레이아웃이 필요하거나 버그를 발견했다면:
- Slack `#grandeclip-templates` 채널에 요청
- 또는 Git repo에 Issue로 등록

## Owner

Brand Team — @owner-handle
```

---

## Step 5 — 런칭 이벤트 (선택, 권장)

플러그인을 올려놓는 것만으로는 팀원이 쓰지 않는다. 런칭을 "행사"로 만들자.

### 20분 시연 세션
- **Slot 1 (5분)** — "왜 이게 있는가": 지금까지 PPT 만들 때의 고통 (폰트 불일치, 로고 위치 매번 다름, 컬러 코드 찾기 등) → 스킬이 해결하는 것.
- **Slot 2 (10분)** — 라이브 데모: Claude에게 "Q2 실적 리뷰 PPT 12장 만들어줘"라고 말하고 30초 만에 덱이 나오는 걸 보여주기. Glowbeast 덱도 보여주면 설득력 ↑.
- **Slot 3 (5분)** — Q&A + 설치 가이드 공유.

### 런칭 후 첫 2주 — 온보딩 지원
- `#grandeclip-templates` 슬랙 채널 개설.
- "이번 주 만든 덱" 공유 문화 유도 (3-4명이 먼저 시작하면 자연 확산).
- 오너가 첫 2주는 매일 채널 체크, 막히는 포인트 피드백 모아서 다음 릴리즈(v1.1)에 반영.

---

## 체크리스트

### 초기 세팅 (한 번만)

- [ ] 사내 Git 서버에 `grandeclip-plugins` private repo 생성
- [ ] 로컬에 위 구조대로 폴더 구성
- [ ] `.claude-plugin/plugin.json` 작성 + `marketplace.json` 작성
- [ ] `grandeclip-ppt/` 스킬 폴더를 `skills/` 아래로 이동
- [ ] README.md (팀원용 설치 가이드) 작성
- [ ] `v1.0.0` 태그 푸시
- [ ] 2–3명 파일럿 유저에게 설치 테스트 요청
- [ ] 피드백 반영 후 전사 런칭 공지

### 업데이트마다 (10분)

- [ ] 코드/문서 수정
- [ ] `plugin.json` 버전 bump
- [ ] `skills/grandeclip-ppt/README.md` Changelog 섹션 업데이트
- [ ] 로컬에서 샘플 덱 생성 & 육안 확인
- [ ] `git commit` + `git tag vX.Y.Z` + `git push origin main --tags`
- [ ] `#grandeclip-templates` 채널에 릴리즈 노트 공유

### Breaking Change 시 (MAJOR bump)

- [ ] 브랜드 리더 승인
- [ ] 기존 덱 영향도 분석 — 누가 어떤 기능을 쓰고 있는지 확인
- [ ] 마이그레이션 가이드 작성
- [ ] 최소 2주 전 공지 + 시연
- [ ] 롤백 플랜 준비 (`v1.x.x` 태그를 통해 이전 버전 고정 가능)

---

## FAQ

**Q. 팀원이 GitHub 계정이 없으면?**
A. Public 마켓플레이스가 아니라 Private이라 Git 접근 권한이 필요하다. Brand Team 쪽에서 GitHub 계정 추가 + `Read` 권한 부여. 혹은 GitLab/사내 Gitea를 쓴다면 더 간단.

**Q. 업데이트 자동 알림 줄 수 있나?**
A. Claude 쪽은 재시작 시 자동 pull까지만 지원. 별도 공지는 `#grandeclip-templates` 채널에 수동으로. 원하면 GitHub Actions로 slack bot 연동해서 새 태그 푸시 시 자동 공지 세팅 가능.

**Q. 플러그인을 어디서 관리하는가 — 스킬 자체 README vs 플러그인 루트 README?**
A. 두 개 분리. 플러그인 루트 README (이 문서에서 Step 4)는 **설치·배포 관점**. 스킬 내 README (v1.0 스펙)는 **스킬 자체의 기능 스펙**. 수명주기가 다르기 때문.

**Q. 다른 팀도 같은 repo에 플러그인 추가하고 싶다면?**
A. `skills/` 아래에 새 스킬 폴더를 추가하고 `marketplace.json`의 `plugins` 배열에 엔트리를 추가하면 된다. 예: `skills/grandeclip-email/`, `skills/grandeclip-meeting-notes/` 등. 이미 `knowledge-work-plugins` 마켓플레이스가 `product-management`, `design`, `engineering`, `productivity`, `brand-voice`를 한 리포에 담고 있는 구조와 동일.

---

## 다음 액션 (2주 타임라인 제안)

**Week 1 (준비)**
- Day 1-2: 사내 Git repo 생성, 플러그인 재패키징
- Day 3-4: 파일럿 3명 설치 테스트, 이슈 수정
- Day 5: 런칭 자료 준비 (20분 데모 스크립트, 치트시트)

**Week 2 (런칭)**
- Day 1: 전사 공지 + 20분 시연 세션
- Day 2-5: 온보딩 지원, `#grandeclip-templates` 채널 운영
- Day 7: 첫 주 피드백 리뷰 → v1.1 로드맵 결정

이후부터는 격주 (또는 월 1회) 릴리즈 사이클로 안정화.
