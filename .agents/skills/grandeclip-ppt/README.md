# GrandeClip PPT — v1.0 Spec

**Version:** 1.0.0
**Released:** 2026-04-17
**Owner:** Brand Team (TBD)
**Status:** Production — validated on Glowbeast US Market Briefing 2026 (30 slides)

---

## 개요

`grandeclip-ppt`는 Claude가 그란데클립 브랜드 톤·레이아웃·타이포그래피에 맞춰 PPT(.pptx) 파일을 자동 생성할 수 있게 해주는 Claude 스킬이다. 사용자가 "PPT 만들어줘", "사내 발표 자료 만들어줘", "프레젠테이션 슬라이드" 같은 자연어 요청을 하면, Claude가 이 스킬을 자동으로 읽고 30개 레이아웃 중에서 콘텐츠에 맞는 것을 골라 브랜드 일관성이 유지된 덱을 만든다.

모든 레이아웃 좌표는 공식 그란데클립 구글 프레젠테이션 템플릿(`assets/reference-template.pptx`)의 XML을 python-pptx로 파싱해서 추출한 실측값이며, "대충 이쯤" 같은 눈대중 근사치는 포함되어 있지 않다.

## v1.0 범위 (What's In)

### 1) 레이아웃 카탈로그 (30종 전체 커버)

| 그룹 | 레이아웃 수 | 헬퍼 함수 |
|------|-----------|---------|
| Cover / Closing | 3 | `createCoverSlide`, `createClosingPhotoSlide`, `createClosingSimpleSlide` |
| Brand reference | 1 | `createBrandGuideSlide` |
| Agenda / Section divider | 4 | `createAgendaTimeline`, `createAgendaAltSlide`, `createSectionDivider`, `createSectionIntro` (variant 7–11) |
| Content workhorses | 6 | `createTwoColBulletsSlide`, `createBulletsImageSlide`, `createImageBulletsSlide`, `createGrid6Slide`, `createHierarchicalBulletsSlide`, `createTableSlide` |
| Diagrams | 3 | `createVennSlide`, `createPieQuadrantSlide`, `createNestedCirclesSlide` |
| Stat / KPI | 2 | `createStatCirclesSlide`, `createStaircaseCardsSlide` |
| Data viz | 6 | `createDonutCardsSlide`, `createDonutRowSlide`, `createBarBlocksSlide`, `createPieListSlide`, `createTwoPanelSlide`, `createLineChartSlide`, `createPictogramSlide` |

총 26개 헬퍼 함수 / 30개 레이아웃 슬롯 (같은 레이아웃의 variant 포함).

### 2) 브랜드 규칙 (MANDATORY — 변경 금지)

- **폰트 임계값**: 36pt 이상 → Montserrat Bold / 36pt 미만 → Open Sans. 한글·영문 공통. 최소 12pt.
- **슬라이드 사이즈**: `LAYOUT_WIDE` 13.333" × 7.5" 고정.
- **로고**: `assets/logo.png` 128×46 PNG. 모든 본문 슬라이드 우상단 `x:12.382 y:0.234 w:0.692 h:0.249`. 커버 슬라이드에는 로고 없음.
- **페이지 번호**: 모든 본문 슬라이드 우하단 `x:12.394 y:7.051`. Open Sans 8pt #222222.
- **상단 Chrome 라벨**: 좌상단 `sectionLabel`(`x:0.22 y:0.21`), 우상단 `presentationLabel`(`x:8.95 y:0.21`). 8pt Open Sans Bold #222222.
- **Primary Blue**: `#1D46F3`. Alt Blue: `#4B62E6`. Purple: `#A905B7`. Red: `#FE5757`. Pink Hot: `#FE0061`. Pink Soft: `#FF4E81`.
- **커버 슬라이드**: photo-driven. 상단 4.4" 풀블리드 히어로 이미지 + 하단 흰색 카드 + 블루 필 뱃지. 플랫 다크 배경 금지.
- **엣지 액센트 바 금지**: 브랜드 아이덴티티는 로고 + 콘텐츠 내 컬러 + 타이포그래피로만 표현.

### 3) 자산 파이프라인

- 이미지 자동 크롭: 웹·업로드·AI 생성 이미지를 어떤 박스에 넣어도 타겟 종횡비에 맞춰 중앙 크롭 (PIL 기반, 해시 캐시). `assets/crop-image.py`.
- 폴백: PIL 미설치 환경에서는 원본 유지 + 경고 출력.

### 4) 레퍼런스 문서

- `SKILL.md` — Claude 진입점, 워크플로우 + 브랜드 규칙 요약.
- `references/layouts.md` — 30슬라이드 카탈로그 + 글로벌 크롬 스펙.
- `references/brand-tokens.md` — 컬러·폰트·스페이싱 상세.
- `references/cover-layout.md` — 커버 슬라이드 해부도.
- `references/pptxgenjs-guide.md` — PptxGenJS 코드 패턴.

### 5) 자산

- `assets/layout-helpers.js` (2,098 lines) — 실행 엔진.
- `assets/reference-template.pptx` — 원본 30슬라이드 템플릿 (디자인 변경 시 진실 원본).
- `assets/logo.png` — 브랜드 로고 (템플릿에서 직접 추출).
- `assets/cover-hero.jpg` — 디폴트 커버 히어로 (3.030:1 프리크롭).

## 사용법 (Claude 쪽)

사용자가 자연어로 요청:
```
"그란데클립 스타일로 Q2 리뷰 PPT 만들어줘"
"사내 발표용 10장짜리 슬라이드 필요해"
```
Claude가 자동으로 `grandeclip-ppt` 스킬을 읽어들이고, 콘텐츠 브리핑 → 아우트라인 확인 → 레이아웃 매핑 → PPTX 생성 → QA 순서로 진행.

직접 코드를 쓰는 경우:
```js
const PptxGenJS = require("pptxgenjs");
const { makeHelpers } = require("./grandeclip-ppt/assets/layout-helpers");

const pres = new PptxGenJS();
pres.defineLayout({ name: "LAYOUT_WIDE_CUSTOM", width: 13.333, height: 7.5 });
pres.layout = "LAYOUT_WIDE_CUSTOM";

const h = makeHelpers(pres, {
  logoPath: "./grandeclip-ppt/assets/logo.png",
  heroPath: "./grandeclip-ppt/assets/cover-hero.jpg",
});

h.createCoverSlide({ title: "...", subtitleBold: "...", pillText: "Q2 2026" });
h.createTwoColBulletsSlide({ sectionLabel: "01. 시장", presentationLabel: "Q2 Review", title: "...", left: {...}, right: {...}, pageNum: 2 });
// ...
pres.writeFile({ fileName: "output.pptx" });
```

## 검증된 레퍼런스 덱

- **Glowbeast US Market Briefing 2026** — 30슬라이드 내부 브리핑. 15종 레이아웃 혼용, 커스텀 브랜드 그라디언트 히어로 패널 8장, 한글/영문 혼합. 렌더 사이즈 1.89MB. 모든 차트·다이어그램·테이블 정상 출력 확인.

## 알려진 한계 (v1.0 Out-of-Scope)

다음은 v1.0에 **의도적으로 포함되지 않은** 항목이다. 필요하다면 향후 버전에서 확장 가능.

1. **슬라이드 마스터 레벨 테마 교체 불가** — 커버 색상 스키마 등 전역 테마 변경은 지원 안 함. 슬라이드별 컬러 오버라이드만 가능.
2. **애니메이션·슬라이드 전환 효과 지원 없음** — 정적 PPTX만 생성. 발표 시 수동으로 추가해야 함.
3. **외부 이미지 CDN 접근 제약** — Cowork 샌드박스에서 Unsplash·Pexels 등 외부 CDN이 차단되어 있음. 이 경우 내장 브랜드 그라디언트 패널을 자동 생성하거나 사용자가 업로드한 이미지를 사용해야 함.
4. **PowerPoint 한글 폰트 자동 임베딩 없음** — 파일 자체에는 "Open Sans"/"Montserrat" 폰트명만 기록됨. 한글 렌더링은 사용자 OS의 East Asian 폰트 폴백(Windows "맑은 고딕", macOS "Apple SD Gothic Neo")에 의존. 사내 표준 PC에서는 정상 작동.
5. **테이블 최대 3행** — `createTableSlide`는 3행까지만 안정적. 더 많은 행이 필요하면 `createTwoColBulletsSlide` 또는 2개 슬라이드로 분할.
6. **차트는 네이티브 PPTX 차트** — PowerPoint에서 편집 가능. 단, 복잡한 커스텀 축·범례는 원본 템플릿과 100% 일치하지 않을 수 있음.
7. **새 레이아웃 추가는 오너만** — 임의로 헬퍼 함수를 늘리지 않음. 요청 프로세스는 아래 "기여" 섹션 참조.

## 파일 구조

```
grandeclip-ppt/
├── SKILL.md                          # Claude 진입점 (191 lines)
├── README.md                         # 이 문서
├── assets/
│   ├── README.md                     # 자산 관리 노트
│   ├── layout-helpers.js             # 2,098 lines — 26 helper 함수
│   ├── crop-image.py                 # 이미지 자동 크롭
│   ├── logo.png                      # 그란데클립 로고 (128×46)
│   ├── cover-hero.jpg                # 기본 커버 히어로 (2048×676)
│   └── reference-template.pptx       # 원본 30슬라이드 (진실 원본)
└── references/
    ├── layouts.md                    # 30레이아웃 카탈로그
    ├── brand-tokens.md               # 컬러·폰트·스페이싱
    ├── cover-layout.md               # 커버 해부도
    └── pptxgenjs-guide.md            # 코드 패턴
```

## 변경 관리

### 버전 체계

`grandeclip-ppt`는 [Semantic Versioning](https://semver.org/) 따름. `MAJOR.MINOR.PATCH`.

- **MAJOR** — 기존 덱이 깨지는 breaking change. 브랜드 규칙 변경, 헬퍼 함수 시그니처 변경 등.
- **MINOR** — 기존 호환되는 기능 추가. 새 레이아웃 헬퍼, 새 variant, 새 브랜드 컬러 추가 등.
- **PATCH** — 버그 수정, 좌표 미세 조정, 문서 보강 등. 동작 호환 유지.

### 기여 / 업데이트 프로세스

1. **요청 접수** — 사내 `#grandeclip-templates` 슬랙 채널 (또는 Notion 페이지)에 사용 케이스 + 스크린샷/예시로 요청.
2. **오너 검토** — 오너(브랜드팀)가 (a) 기존 레이아웃 조합으로 해결 가능한지, (b) 새 레이아웃이 필요한지 판단.
3. **구현** — Claude한테 요청해서 helper 추가 + 문서 업데이트. 브랜드 규칙 섹션을 위반하지 않는 한 Claude가 코드 변경까지 처리 가능.
4. **테스트** — 새 헬퍼로 최소 1개 샘플 슬라이드 렌더링 확인. 원본 템플릿과 시각 비교.
5. **릴리즈** — 버전 bump (CHANGELOG 업데이트) + 플러그인 repo에 푸시 → 팀 자동 업데이트.

### 브랜드 규칙 변경 시

`MANDATORY Brand Rules` 섹션의 항목 (폰트 임계값, 로고 위치, 페이지 번호, Primary Blue 등)을 바꾸는 것은 MAJOR 버전 업그레이드다. 브랜드 리더 승인 필요. CHANGELOG에 "breaking" 마크 필수.

## Changelog

### v1.0.0 (2026-04-17)
**Initial release.**
- 30개 공식 레이아웃 전체 구현 (26개 헬퍼 함수).
- 원본 템플릿에서 python-pptx로 실측 좌표 추출.
- 이미지 자동 크롭 파이프라인 (PIL 기반, 해시 캐시).
- 브랜드 규칙 문서화 (폰트·컬러·크롬).
- Glowbeast US Market Briefing 2026 (30슬라이드) 실사용 검증 완료.

## 오너십

- **Template Owner**: _(지정 필요 — 브랜드팀 1인 권장)_
- **Engineering Maintainer**: _(지정 필요 — PptxGenJS 코드베이스 관리)_
- **Escalation**: 브랜드 규칙 변경은 브랜드 리더 승인 필수.

## 라이선스

내부 사용 한정. 그란데클립 브랜드 자산(로고·템플릿)은 사외 공유 금지.
