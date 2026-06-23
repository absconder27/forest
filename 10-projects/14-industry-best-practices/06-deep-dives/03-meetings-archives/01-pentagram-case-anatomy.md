# Pentagram 케이스 스터디 페이지 해부

## 한 줄 정의
Pentagram의 /work 페이지는 "파트너가 직접 쓴 짧은 에세이 + 전체 화면 비주얼" 구조로 작동한다. 클라이언트 소개가 아니라 디자인 결정의 근거를 설명하는 방식.

## 실제 구조/항목 (목록)

Pentagram.com의 각 work 페이지는 두 탭(또는 섹션)으로 구성된다.

### 1) 비주얼 레이어 (기본 뷰)
- **히어로 이미지**: 전체 화면 정방형 또는 16:9. 완성된 결과물 중 가장 강렬한 단일 컷 1장.
- **갤러리**: 스크롤 시 추가 애플리케이션 이미지(명함, 옥외 광고, 디지털 환경 등)를 블록 단위로 배치. 여백이 매우 넉넉함.
- 이미지 사이에 텍스트를 끼워넣지 않는다. 텍스트는 별도 섹션에 몰아둠.

### 2) Story 탭 (텍스트 레이어)
페이지 상단 탭 또는 "Story" 링크로 전환. 구성 순서:

| 순서 | 섹션 | 내용 |
|------|------|------|
| 1 | 클라이언트 컨텍스트 | 클라이언트가 처한 상황, 기존 문제점을 1~2문단으로. 과장 없이 서술. |
| 2 | 디자인 결정의 근거 | "왜 이 방향인가"를 핵심 인사이트 1개로 응축. 보통 1개의 선언적 문장이 앵커. |
| 3 | 솔루션 설명 | 시스템 요소(타입, 컬러, 그리드, 아이콘)를 구체적으로 나열. 추상어 최소화. |
| 4 | 적용 범위 | 어떤 접점에 어떻게 쓰이는지 간략 서술. |
| 5 | 파트너 크레딧 | 담당 파트너 이름 + 팀원 이름 목록(풀네임, 콤마 구분). |

### 파트너 크레딧 표기 방식
- 형식: `Partner: [파트너 이름]` → 아래에 팀원 명단
- 예: Slack 케이스 — `Michael Bierut` 주도, 팀원 명단 병기
- 예: performance.gov — `Paula Scher, Kirstin Rocke-Huber, Bruno Bergallo, Olivia Ray, Yansong Yang, Frank LaRocca`
- 파트너와 팀원을 같은 줄에 섞지 않고 역할별로 분리

## 각 항목 작성 원칙

- **분량**: Story 텍스트 전체 200~400단어(영문). 압축적.
- **톤**: 1인칭 복수("we") 사용. "We explored..." "The result is..."
- **금지어**: "beautiful", "innovative", "world-class" 같은 수사어. 사실 서술만.
- **핵심 인사이트 응축**: 한 문장으로 디자인 방향을 설명할 수 있어야 함.
  - Saks: "The square is subdivided into a grid of 64 smaller squares which can be shuffled and rotated to form an almost infinite number of variations." (무한 변주 가능성)
  - Slack: "Four lozenges and four teardrop shapes come together to create a logo that is simplified and more manageable." (단순화의 근거)
  - Mastercard: "The entire identity is built using the core elements found in the logo: geometry and color." (요소 절약 원칙)

## 우수 사례 (케이스별 핵심 구조)

### Mastercard (2016, 파트너: Luke Hayman 추정)
- 컨텍스트: 20년 된 로고가 디지털 환경에서 복잡하게 보임
- 인사이트: 두 원의 교차 자체가 이미 브랜드 자산 → 워드마크 제거 가능
- 솔루션: 컬러(빨강-주황-노랑) + FF Mark 서체 + 기하 패턴 시스템
- 결과: 로고에서 글자를 뺀 첫 카드사 BI
- 출처: https://www.pentagram.com/work/mastercard / https://www.dezeen.com/2019/01/10/mastercard-rebrand-pentagram-design/

### Saks Fifth Avenue (파트너: Michael Bierut)
- 컨텍스트: 럭셔리 백화점이 디지털·옥외에서 동시에 통하는 아이덴티티 필요
- 인사이트: 브랜드 히스토리의 유일한 공통점 = 필기체(커시브). 이를 64분할 그리드화
- 솔루션: 로고를 64개 정사각 조각으로 분해 → 재조합으로 무한 패턴 생성 ("DNA")
- 결과: 포장재·광고·사이니지 전체에 적용되는 패턴 시스템
- 출처: https://www.pentagram.com/work/saks-fifth-avenue / https://retaildesignblog.net/2012/11/22/saks-fifth-avenue-identity-and-packaging-by-pentagram-ocd/

### Slack (2019, 파트너: Michael Bierut)
- 컨텍스트: 기존 해시태그 로고가 11가지 컬러를 사용해 배경색에 따라 깨짐
- 인사이트: "뭔가를 엮어 더 강하게 만든다"는 메타포 → 4개 도형 조합으로 단순화
- 솔루션: 4색 팔레트(+ 보조 퍼플)로 색 정리, 두 종류 도형 조합 로고
- 결과: 첫 번째 공식 리브랜드. 플랫폼 전체 점진적 롤아웃
- 출처: https://www.pentagram.com/work/slack/story / https://www.dezeen.com/2019/01/17/slack-logo-rebrand-pentagram/

## 비주얼 패턴

- 배경색: 흰색 또는 클라이언트 브랜드컬러 단색
- 폰트: Pentagram 사이트 자체는 세리프+산세리프 병행. 케이스별 클라이언트 서체 그대로 노출.
- 이미지 비율: 정방형(1:1) 또는 3:2. 혼합하지 않음.
- 모션: 일부 케이스에 짧은 GIF 또는 인터랙티브 프로토타입 임베드 (Figma 파일 직접 삽입 가능)
- 여백: 충분히 넓게. 콘텐츠를 빽빽하게 채우지 않음.

## 함정 / 한계

- 결과 수치(매출 변화, 인지도 상승 등)를 거의 공개하지 않는다. "영향"은 정성적 서술로만 처리.
- 클라이언트 내부 요구사항, 거절된 시안, 수정 히스토리가 노출되지 않는다.
- Pentagram의 파트너 자율 운영 구조 때문에 케이스마다 글쓰기 스타일이 다소 다르다.
- 한국 브랜드 케이스는 전무 (글로벌 클라이언트 중심).

## 뉴믹스 양식 v1.0에 가져갈 요소 (3~5개)

1. **핵심 인사이트 1문장 필수**: 케이스 아카이브 페이지에서 각 프로젝트를 한 줄 앵커 문장으로 시작. "왜 이 방향이었나"를 50자 이내로.
2. **비주얼/텍스트 레이어 분리**: 발표 덱도 이미지 슬라이드와 텍스트 슬라이드를 명확히 분리. 섞지 않는다.
3. **파트너(담당자) 크레딧 명기**: 케이스 기록에 담당자 이름, 기여 팀원 명단을 공식화. 지식 소유자를 추적 가능하게.
4. **솔루션 요소 목록화**: "타입 / 컬러 / 그리드 / 어플리케이션" 4가지 카테고리로 솔루션을 구조화하는 습관.
5. **클라이언트 컨텍스트 먼저**: 우리가 한 것 전에 클라이언트의 상황을 먼저 설명. "우리가 대단하다"가 아니라 "이들에게 이런 문제가 있었다"로 시작.

## Sources
| # | 소스 | 유형 | 날짜 |
|---|------|------|------|
| 1 | https://www.pentagram.com/work/mastercard | 공식 포트폴리오 | 2016 |
| 2 | https://www.pentagram.com/work/saks-fifth-avenue | 공식 포트폴리오 | 2012 |
| 3 | https://www.pentagram.com/work/slack/story | 공식 포트폴리오 | 2019 |
| 4 | https://www.dezeen.com/2019/01/10/mastercard-rebrand-pentagram-design/ | 전문 미디어 | 2019-01 |
| 5 | https://www.dezeen.com/2019/01/17/slack-logo-rebrand-pentagram/ | 전문 미디어 | 2019-01 |
| 6 | https://pitch.com/blog/how-pentagram-uses-pitch-to-power-stronger-client-relationships | 파트너사 케이스 | 미상 |
| 7 | https://retaildesignblog.net/2012/11/22/saks-fifth-avenue-identity-and-packaging-by-pentagram-ocd/ | 전문 블로그 | 2012-11 |
