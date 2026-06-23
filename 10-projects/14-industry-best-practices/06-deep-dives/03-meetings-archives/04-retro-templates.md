# 회고(Retrospective) 템플릿 모음

## 한 줄 정의
프로젝트 또는 스프린트 종료 후 팀이 함께 "무엇이 잘됐고, 무엇이 안 됐고, 다음에는 어떻게 할 것인가"를 구조화된 방식으로 점검하는 미팅 포맷.

## 실제 구조/항목 (목록)

### Format 1: Start / Stop / Continue (가장 범용)

| 컬럼 | 질문 | 내용 |
|------|------|------|
| Start | 앞으로 시작할 것 | 지금까지 안 했지만 해야 할 것 |
| Stop | 당장 멈출 것 | 효과 없거나 팀을 소모시키는 것 |
| Continue | 계속할 것 | 잘 작동하고 있어 유지해야 할 것 |

- 진행: 컬럼별 10분씩, 총 30~40분
- 도구: 포스트잇 + 화이트보드, 또는 Miro/FigJam
- 장점: 가장 단순, 처음 회고하는 팀에 적합
- 출처: https://www.retroflow.org/blog/post/start-stop-continue-retrospective

### Format 2: 4Ls (Atlassian 공식 템플릿)

| 항목 | 의미 | 한국어 |
|------|------|--------|
| Liked | 좋았던 것 | 이 프로젝트에서 마음에 든 것 |
| Learned | 배운 것 | 새롭게 알게 된 것, 인사이트 |
| Lacked | 부족했던 것 | 없어서 아쉬웠던 자원/정보/지원 |
| Longed for | 있었으면 했던 것 | 있었다면 더 잘됐을 것 |

- 진행: 항목별 15분, 총 60분 권장
- 장점: Start/Stop/Continue보다 깊은 성찰 유도. 비판보다 학습에 초점.
- 단점: 처음에는 Lacked와 Longed for를 혼동하는 팀이 많음. 예시 필요.
- 출처: https://www.atlassian.com/software/confluence/templates/4-ls-retrospective

### Format 3: 항해 은유 (Sailboat / 스피드보트)

```
바람 (Wind) = 우리를 앞으로 밀어준 것
앵커 (Anchor) = 우리를 붙잡았던 것
암초 (Rocks) = 앞으로 피해야 할 위험
섬 (Island) = 우리가 목표로 하는 곳
```

- 시각적이어서 팀 에너지가 높아짐
- 60~90분 워크숍에 적합
- 출처: https://www.nngroup.com/articles/ux-retrospectives/ (UX 팀 회고 사례 포함)

### Format 4: Mad / Sad / Glad (감정 중심)

- Mad: 화나거나 좌절스러웠던 것
- Sad: 아쉬웠던 것, 놓쳐서 슬픈 것
- Glad: 기뻤던 것, 감사한 것

- 감정 처리가 우선인 팀, 격한 프로젝트 후 사용
- 시간이 짧을 때(30분 이내)도 가능

### IDEO에서 실제로 사용하는 회고 도구 (확인됨)
- **Postfacto**: 레트로스펙티브 전용 앱. IDEO 팀이 스프린트 회고에 사용.
- **Pre-mortem**: 프로젝트 시작 전에 "이 프로젝트가 실패한다면 왜일까"를 미리 검토. 회고의 선제적 버전.
- 출처: https://www.linkedin.com/pulse/retrospectives-design-teams-matt-cooper-wright (IDEO 출신 저자)

## 각 항목 작성 원칙

**진행 원칙 (공통)**
1. 퍼실리테이터는 팀 외부인이거나 로테이션. 매니저가 직접 하면 발언이 편향됨.
2. 모든 아이디어는 포스트잇에 먼저 쓰고(개인 시간), 그다음 공유. 선발언자가 영향을 주는 현상 방지.
3. 논의가 길어지면 즉시 다음 아이템. 해결책 토론은 회고 후 별도 미팅.
4. **액션 아이템 의무화**: 각 항목에 담당자 + 기한을 지정. 없으면 회고가 위로로 끝남.
5. 회고 자체도 회고: 분기마다 "우리 회고 방식이 효과적인가"를 점검.

## 우수 사례 (스크린샷 묘사 + URL)

- Atlassian 4Ls 공식 템플릿: Confluence에서 바로 쓸 수 있는 캔버스. 4개 컬럼, 색깔 카드. https://www.atlassian.com/software/confluence/templates/4-ls-retrospective
- Atlassian 회고 9가지 기법: "팀이 지루해하지 않는 회고" 시리즈. 타임라인, 린커피, 스타피시 등. https://www.atlassian.com/blog/teamwork/revitalize-retrospectives-fresh-techniques
- Miro 회고 템플릿: 원격 팀용, 실시간 협업. https://miro.com/templates/retrospective/

## 함정 / 한계

- 회고를 "불평 시간"으로 인식하는 팀에서는 Liked/Glad 항목이 형식적으로 작성됨. 긍정적 항목에도 구체성을 요구해야 함.
- 매번 같은 포맷을 쓰면 창의성이 떨어짐. 3개월마다 포맷 교체 권장.
- 회고에서 도출된 액션 아이템을 다음 회고에서 점검하지 않으면 무의미. "지난 회고 액션 체크"를 첫 아젠다로.
- 한국 팀에서는 "Stop" 항목이 잘 채워지지 않는다. 비판이 인신공격으로 들릴 수 있다는 우려 때문. 익명 포스트잇이나 사전 설문으로 보완.

## 뉴믹스 양식 v1.0에 가져갈 요소 (3~5개)

1. **기본 포맷: 4Ls 채택**: "좋았다/배웠다/부족했다/원했다" 구조가 비판 최소화 + 학습 최대화. 뉴믹스 팀 첫 회고 포맷으로 권장.
2. **포스트잇 선(先) 작성**: 발언 전 개인 기록 5분 → 공유 순서. 위계 편향 차단.
3. **액션 아이템 카드화**: 회고 마지막 15분은 반드시 "담당자 + 기한" 지정 시간. Notion 카드나 구글시트 할일에 즉시 등록.
4. **Pre-mortem 도입**: 신규 프로젝트 킥오프 때 "이 프로젝트가 6개월 후 실패한다면 왜?"를 10분간 진행. 리스크를 선제적으로 시각화.
5. **분기별 포맷 교체**: 4Ls → 스피드보트 → Mad/Sad/Glad 순환. 동일 포맷 반복 금지.

## Sources
| # | 소스 | 유형 | 날짜 |
|---|------|------|------|
| 1 | https://www.atlassian.com/software/confluence/templates/4-ls-retrospective | Atlassian 공식 | 현재 |
| 2 | https://www.atlassian.com/blog/teamwork/revitalize-retrospectives-fresh-techniques | Atlassian 공식 블로그 | 미상 |
| 3 | https://www.retroflow.org/blog/post/start-stop-continue-retrospective | 전문 플랫폼 | 미상 |
| 4 | https://www.nngroup.com/articles/ux-retrospectives/ | NN/g (전문 기관) | 미상 |
| 5 | https://www.linkedin.com/pulse/retrospectives-design-teams-matt-cooper-wright | IDEO 출신 저자 | 미상 |
| 6 | https://miro.com/templates/retrospective/ | 협업 툴 공식 | 현재 |
