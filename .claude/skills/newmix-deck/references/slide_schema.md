# slide_schema — create_deck.py 입력 JSON 스펙

`scripts/create_deck.py`는 이 구조의 JSON 파일을 받는다.

## 최상위

```json
{
  "title": "Drive에 저장될 파일명",
  "drive_file_id": null,
  "header": { ... },
  "slides": [ ... ]
}
```

| 필드 | 타입 | 필수 | 설명 |
|------|------|------|------|
| `title` | string | △ | Drive 파일명. `--name` 옵션이 우선. |
| `drive_file_id` | string \| null | ✕ | 기존 덱을 덮어쓸 때. `--update-id` 옵션이 우선. |
| `header` | object | ✕ | 모든 슬라이드 상단에 반복 렌더. 없으면 생략. |
| `slides` | array | ✓ | 슬라이드 배열. |

## header

```json
"header": {
  "left": "tokyo banana research",
  "date": "2026.4.13",
  "brand": "newmix",
  "right": "Brand Benchmark"
}
```

4컬럼 중 빈 값은 렌더 생략. `brand`는 기본값 `"newmix"`.

## slides[] — 3종

### (1) title

표지용. 거대 워드마크 중앙 배치.

```json
{
  "type": "title",
  "wordmark": "tokyo banana",
  "wordmark_size": 120,
  "top_caption": "Tokyo Banana — GWP Archive",
  "bottom_caption": "역대 GWP / 콜라보 벤치마크 리포트"
}
```

- `wordmark`: 화면 가운데 배치될 큰 글자
- `wordmark_size`: pt. 글자 수 많으면 80~100으로 줄일 것
- 캡션은 옵션

### (2) text

텍스트 전용 (이미지 없음). 타이틀 + 본문.

```json
{
  "type": "text",
  "title": "벤치마크 원칙",
  "body": "서론 문장.\n\n■ 섹션 헤더\n• 불릿 1\n• 불릿 2\n> 서브 코멘트\n\n→ 결론"
}
```

### (3) grid

좌측 35% 텍스트 + 우측 65% 이미지 그리드.

```json
{
  "type": "grid",
  "title": "CASE 1.\n도쿄바나나의 날",
  "body": "좌측 본문\n\n■ 조건\n• 3,000엔 이상\n\n→ 제품 × GWP 연동",
  "images": [
    "https://prcdn.freetls.fastly.net/release_image/.../image1.jpg",
    "https://prcdn.freetls.fastly.net/release_image/.../image2.jpg",
    "https://prcdn.freetls.fastly.net/release_image/.../image3.jpg",
    "https://prcdn.freetls.fastly.net/release_image/.../image4.jpg"
  ],
  "cols": 2,
  "rows": 2
}
```

- `images`: URL 배열. `cols × rows`보다 많으면 앞에서부터 잘림.
- `cols × rows` 권장: 1×1, 2×1, 2×2, 3×2, 3×3. 그 외도 동작하지만 비율이 어색해질 수 있음.
- 타이틀에서 `\n`을 쓰면 2줄로 개행됨 (권장: "CASE N.\n주제").

## 본문 위계 (body 내)

줄 시작 문자로 자동 스타일링:

| 시작 | 스타일 | 용도 |
|------|--------|------|
| `■` | 13pt Bold 옐로우 | 섹션 헤더 |
| `•` | 11pt 흰색 | 메인 불릿 |
| `>` | 10pt 회색 | 서브불릿 |
| `→` | 11pt Bold 옐로우 | 결론/인사이트 |
| (그 외) | 11pt 흰색 | 일반 |
| (빈 줄) | 공백 | 섹션 구분 |

## 완전한 예시

```json
{
  "title": "도쿄바나나 GWP 벤치마크",
  "header": {
    "left": "tokyo banana research",
    "date": "2026.4.13",
    "brand": "newmix",
    "right": "Brand Benchmark"
  },
  "slides": [
    {
      "type": "title",
      "wordmark": "tokyo banana",
      "top_caption": "GWP Archive",
      "bottom_caption": "역대 벤치마크 리포트"
    },
    {
      "type": "text",
      "title": "왜 도쿄바나나인가",
      "body": "1991년 론칭, 20억 개 판매.\n\n■ 3대 특징\n• 수량·기간·매장 3중 한정\n• 8/7 기념일 고정 앵커\n• 상시 + 주년 2트랙"
    },
    {
      "type": "grid",
      "title": "CASE 1.\n도쿄바나나의 날",
      "body": "자체 기념일 GWP.\n\n■ 조건\n• 3,000엔 이상\n• 킨차쿠 증정\n\n→ 제품×GWP 물리 연동",
      "images": ["https://.../1.jpg", "https://.../2.jpg", "https://.../3.jpg", "https://.../4.jpg"],
      "cols": 2,
      "rows": 2
    }
  ]
}
```
