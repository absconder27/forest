# research_playbook — 한·영·일 리서치 패턴

newmix-study의 리서치 단계에서 사용하는 검색어 패턴·출처 우선순위·이미지 URL 패턴 모음.

## 언어별 검색 우선순위

| 주제 영역 | 1순위 | 2순위 | 3순위 |
|----------|-------|-------|-------|
| 일본 브랜드 (도쿄바나나, 미스터도넛 등) | 일본어 | 영어 | 한국어 |
| 미국·글로벌 브랜드 | 영어 | 일본어 (일본 진출 시) | 한국어 |
| 한국 브랜드 | 한국어 | 영어 (수출 시) | 일본어 |
| 카테고리/트렌드 (예: GWP·콜라보 전반) | 한국어 + 영어 병행 | 일본어 | - |

## 검색어 패턴

### 한국어
- "[브랜드] 콜라보"
- "[브랜드] 한정 굿즈"
- "[브랜드] 사은품"
- "[브랜드] 일본 GWP" / "[브랜드] 콜라보 사례"
- "[브랜드] 25주년 / 30주년 / 한정"

### 영어
- "[brand] collaboration archive"
- "[brand] limited edition history"
- "[brand] GWP"  ※ "gift with purchase" 검색이 더 정확할 때 많음
- "[brand] anniversary edition"
- "[brand] novelty"  ※ 일본 진출 브랜드에 효과적

### 일본어 (도쿄바나나·미츠야·돈키 등 일본 케이스는 필수)
- 「[ブランド] コラボ」
- 「[ブランド] 限定」
- 「[ブランド] ノベルティ」
- 「[ブランド] 周年」 / 「[ブランド] アニバーサリー」
- 「[ブランド] 数量限定」
- 「[ブランド] プレゼント キャンペーン」

## 출처 우선순위

| 순위 | 출처 | 특징 |
|------|------|------|
| 1 | **공식 사이트** (`[brand].jp`, `[brand].com`) | 가장 정확. 단 과거 캠페인은 페이지 사라진 경우 많음. |
| 2 | **PR TIMES** (`prtimes.jp`) | 일본 프레스 통합. 이미지 URL 패턴 명확. 일본 캠페인 시 80%는 여기서 해결. |
| 3 | **공식 매체** | 일본: モデルプレス, FASHIONSNAP, WWD JAPAN. 한국: 패션비즈, 어패럴뉴스. 글로벌: WWD, Hypebeast. |
| 4 | **기사·블로그** | 보조용. 단일 출처일 땐 본문 인용 금지. |
| 5 (피할것) | 개인 인스타·핀터레스트·티스토리 | 저작권/신뢰성 문제. 이미지 출처로 절대 쓰지 않음. |

## 출처별 이미지 URL 패턴

### PR TIMES
```
https://prcdn.freetls.fastly.net/release_image/<company_id>/<release_id>/<release_id>-<n>-<hash>.jpg
https://prtimes.jp/i/<company_id>/<release_id>/resize/<file>
```
- 가장 깨끗한 절대 URL. 다운로드 안정적.
- WebFetch로 PR TIMES 페이지 열면 본문 이미지 4~8장 추출 가능.

### 공식 사이트
```
https://www.[brand].jp/assets/img/...
https://www.[brand].com/static/images/...
```
- 상대경로(`/assets/img/...`)로 나오는 경우 많음 → 도메인 붙여서 절대화.
- robots.txt나 hotlink 차단 있으면 다운로드 실패 → 다른 출처로 폴백.

### 한국 매체
- 패션비즈/어패럴뉴스: `*.fashionbiz.co.kr/UPLOADS/...`
- 어센더(어센드): 이미지 hotlink 차단 자주 → 다운로드 시 `User-Agent: Mozilla/5.0` 필요 (newmix-deck 스크립트가 처리)

### 일본 매체
- モデルプレス: `image.news.livedoor.com/...`
- FASHIONSNAP: `www.fashionsnap.com/wp-content/uploads/...`

## WebFetch 프롬프트 (이미지 추출)

표준 프롬프트:
```
이 페이지의 모든 이미지 URL을 절대 URL로 추출해줘.
광고/네비/아이콘/로고/SNS 공유 버튼은 제외하고, 본문 콘텐츠 이미지만.
캡션이나 alt 텍스트가 있으면 함께 알려줘.
```

## 신뢰도 체크리스트

각 케이스마다 적어도 다음을 확인:

- [ ] 연도가 최소 2개 출처에서 일치하는가?
- [ ] 수량/조건이 명시되어 있는가? (없으면 본문에서 빼기)
- [ ] 이미지가 공식·프레스 출처에서 왔는가? (개인 블로그 NG)
- [ ] 단일 출처 수치를 본문에 박지 않았는가?

## 안 되는 경우의 폴백

리서치가 막힐 때:

1. **케이스 자체가 안 보임** → 검색어를 더 좁게 (예: 연도 + 콜라보 파트너 추가)
2. **이미지를 못 구함** → 같은 케이스의 영문/일본어 페이지 시도
3. **수치가 단일 출처** → 본문에서 빼고 → 인사이트 위주로 작성
4. **공식 사이트 다운** → 웹 아카이브(`web.archive.org/web/*/[url]`) 시도

## 일본 브랜드 리서치 단골 URL

자주 쓰는 디렉토리·태그 페이지:

- 도쿄바나나: `www.tokyobanana.jp` (메뉴: News, Collaboration)
- PR TIMES 도쿄바나나 검색: `prtimes.jp/topics/keywords/東京ばな奈`
- ファッションプレス: `www.fashion-press.net` (검색 쿼리에 브랜드명)

## 한국 브랜드 리서치 단골

- 패션비즈 검색: `www.fashionbiz.co.kr` (검색)
- 더피알 / 비욘드뉴스: 콜라보·캠페인 보도 풍부
- Hypebeast Korea: 글로벌 → 한국 진출 케이스
