# 의사결정 기록 양식 (Decision Record Patterns)

## 한 줄 정의
팀이 중요한 결정을 내릴 때 "왜 이 결정을 했는가"를 짧은 문서로 남기는 관행. 소프트웨어 개발의 ADR(Architecture Decision Record)에서 시작해 비즈니스/크리에이티브 팀으로 확산 중.

## 실제 구조/항목 (목록)

### Michael Nygard의 ADR 원형 템플릿 (2011, 가장 많이 인용됨)

```
# ADR-[번호]: [결정 제목]

## 상태 (Status)
proposed | accepted | deprecated | superseded by ADR-[번호]

## 배경 (Context)
이 결정이 필요하게 된 상황. 현재 상태, 제약, 요구사항.

## 결정 (Decision)
우리가 내린 결정. 능동태 현재형으로 서술.
예: "우리는 X를 선택한다."

## 결과 (Consequences)
이 결정으로 생기는 결과들. 긍정/부정/중립 모두 포함.
- 긍정: ...
- 부정: ...
- 중립: ...
```

- 원본 블로그: https://www.cognitect.com/blog/2011/11/15/documenting-architecture-decisions
- GitHub 공식 저장소: https://adr.github.io/

### 확장 템플릿 (MADR — Markdown Architectural Decision Records)

ADR보다 구조화된 버전. Options와 Pros/Cons 포함:

```
## 고려한 옵션들 (Considered Options)
1. 옵션 A
2. 옵션 B
3. 옵션 C

## 결정 결과
선택: 옵션 [X]
이유: [한 문장으로 핵심 근거]

## 각 옵션의 장단점
### 옵션 A
- 좋음: ...
- 나쁨: ...
### 옵션 B
...
```

- 출처: https://adr.github.io/adr-templates/

### 상태(Status) 값의 의미

| 상태 | 의미 |
|------|------|
| proposed | 아직 합의되지 않음. 검토 중. |
| accepted | 팀이 합의. 현재 유효. |
| deprecated | 더 이상 권장하지 않지만 기록은 유지. |
| superseded | 새 결정(ADR-N)으로 대체됨. 링크 포함. |

### 비즈니스 팀을 위한 Decision Log (BDR — Business Decision Record) [추정]

ADR의 구조를 디자인/마케팅/운영 팀에 맞게 조정한 버전. 표준화된 명칭은 없으나 유사한 관행이 스타트업 블로그에 다수 등장.

```
## 결정 제목: [주제]
## 날짜: YYYY-MM-DD
## 결정자: [이름]
## 상태: 확정 / 검토 중 / 폐기

## 상황
어떤 상황에서 이 결정이 필요했나.

## 선택지
1. [A안]
2. [B안]
3. [C안]

## 결정
[X안]을 선택한다.

## 근거
- 근거 1
- 근거 2

## 트레이드오프 (포기한 것)
- B안의 [이 장점]을 포기했다.

## 재검토 시점
[날짜 또는 조건]: 이 결정을 다시 검토한다.
```

## 각 항목 작성 원칙

- **결정은 능동태 현재형**: "우리는 A를 선택한다" (과거형 "선택했다" 지양 — 나중에 읽을 때 헷갈림)
- **배경은 당시 제약 포함**: "그 당시" 알고 있던 것만 쓴다. 나중에 알게 된 정보를 소급해 추가하지 않는다.
- **결과에 부정적인 것도 명시**: "이 결정으로 생기는 단점"을 솔직하게. 나중에 문제가 생겼을 때 "알고 있었다"가 기록에 남아야 함.
- **짧게 유지**: A4 1장 이내가 이상적. 길면 읽지 않는다.
- **번호 붙이기**: ADR-001, ADR-002... 시간순 번호가 가장 좋음. 제목만으로 검색 가능하게.

## 우수 사례 (스크린샷 묘사 + URL)

- Michael Nygard 원본 블로그: "문서화를 꺼리는 팀도 ADR은 쓴다. 짧고 구조화돼 있기 때문." https://www.cognitect.com/blog/2011/11/15/documenting-architecture-decisions
- adr.github.io 공식 템플릿 모음: 5가지 이상의 변형 템플릿 정리. 팀 상황에 따라 선택. https://adr.github.io/adr-templates/
- arc42 실제 적용 예시: ADR을 프로젝트 아키텍처 문서에 통합하는 방법. https://docs.arc42.org/examples/decision-use-adrs/

## Nancy Duarte Resonate의 의사결정 구조 (보너스)

Duarte의 Sparkline은 발표 구조이지만, 의사결정 설득에도 그대로 적용된다:

```
What Is (현재 상황) ↔ What Could Be (이상적 미래) 반복
→ New Bliss (결론 = 우리가 선택해야 할 결정)
```

- "What Is"와 "What Could Be"를 번갈아 보여주며 긴장감을 만들고, 청중이 변화(결정)를 받아들이도록 유도.
- 마틴 루터 킹 "I Have a Dream", 스티브 잡스 아이폰 키노트가 원형 사례.
- 출처: https://www.duarte.com/blog/creating-moments-of-impact-using-sparklines-for-strategic-conversations/

## 함정 / 한계

- ADR은 소프트웨어 팀에서 발전한 개념. 크리에이티브 팀에 그대로 쓰면 "너무 딱딱하다"는 반응이 많음. 포맷을 간소화하고 이름을 "결정 메모"로 바꾸는 것이 진입 장벽을 낮춤.
- 결정이 바뀌어도 원본 ADR을 삭제하지 말 것. 수정 히스토리 자체가 자산.
- 일상적 결정까지 ADR로 쓰면 오버헤드가 커진다. "되돌리기 어렵거나 팀 전체에 영향을 미치는 결정"에만 적용하는 기준이 필요.

## 뉴믹스 양식 v1.0에 가져갈 요소 (3~5개)

1. **결정 메모 템플릿 표준화**: ADR 원형에서 "상황 / 선택지 / 결정 / 근거 / 트레이드오프 / 재검토 시점" 6항목을 뉴믹스 버전으로 경량화.
2. **케이스 아카이브에 의사결정 섹션 추가**: 프로젝트 아카이브 페이지에 "핵심 결정 3가지"를 고정 섹션으로. "왜 이 방향을 택했는가"를 기록.
3. **재검토 시점 명시 의무화**: 결정마다 "6개월 후 재검토" 또는 "다음 시즌 기획 때 재검토" 조건을 명시. 결정이 영원하지 않음을 공식화.
4. **Sparkline 구조로 결정 설득**: 팀에게 새로운 방향을 설득할 때 "지금 상황(What Is) → 바람직한 미래(What Could Be)" 왕복 3회 후 결론. 슬라이드 템플릿으로 고정.
5. **상태값 관리**: 확정 / 검토 중 / 폐기 3가지 상태값을 모든 결정 메모에 표기. Notion 데이터베이스 속성으로 관리.

## Sources
| # | 소스 | 유형 | 날짜 |
|---|------|------|------|
| 1 | https://www.cognitect.com/blog/2011/11/15/documenting-architecture-decisions | 원저자 블로그 | 2011-11 |
| 2 | https://adr.github.io/adr-templates/ | 공식 ADR 프로젝트 | 현재 |
| 3 | https://docs.arc42.org/examples/decision-use-adrs/ | 전문 아키텍처 문서 | 현재 |
| 4 | https://www.duarte.com/blog/creating-moments-of-impact-using-sparklines-for-strategic-conversations/ | Duarte 공식 블로그 | 미상 |
| 5 | https://newsletter.techworld-with-milan.com/p/the-art-and-science-of-architectural | 테크 뉴스레터 | 미상 |
