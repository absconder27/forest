# xhs-analyzer — 샤오홍슈 마케팅 효과 분석

샤오홍슈(小红书/RED) 계정·콘텐츠의 효과와 댓글 반응을 한국어로 분석해 구글 시트에 누적한다.
중국어를 못 읽어도 매달 올라가는 10~100개 콘텐츠의 성과를 비교할 수 있다.

## 구성
```
xhs-analyzer/
├── SKILL.md              # 워크플로 정의 (Claude 자동 실행)
├── README.md
└── scripts/
    ├── fetch_xhs.py      # Apify 데이터 수집 (URL → JSON)
    ├── write_sheet.py    # 구글 시트 누적
    ├── requirements.txt
    └── sheet_config.json # (자동 생성) 추적 스프레드시트 ID
```

## 데이터 흐름
```
URL → fetch_xhs.py(Apify) → JSON → Claude 번역·감성분석 → write_sheet.py → 구글 시트
```

## 설정
1. Apify 무료 가입 → Settings → API tokens → 토큰 복사
2. 워크스페이스 `.env`에 추가:
   ```
   APIFY_TOKEN=apify_api_xxxxxxxx
   ```
3. GWS 인증은 기존 설정 사용 (`get_service('sheets')`)

## 직접 실행 예시
```bash
cd /Users/forest/do-better-workspace

# 계정 분석
python .claude/skills/xhs-analyzer/scripts/fetch_xhs.py \
  "https://www.xiaohongshu.com/user/profile/xxxx" --out /tmp/acc.json

# 노트 댓글 분석
python .claude/skills/xhs-analyzer/scripts/fetch_xhs.py \
  "https://www.xiaohongshu.com/explore/xxxx" --max 50 --out /tmp/note.json

# 시트 준비/URL 확인
python .claude/skills/xhs-analyzer/scripts/write_sheet.py --ensure
```

## 비용
- Apify 종량제 약 $5 / 1,000건, 무료 크레딧 월 $5
- 월 100개 콘텐츠 기준 몇 달러 수준

## 사용 (자연어)
- "이 샤오홍슈 계정 분석해줘 <URL>"
- "레드북 이 노트 댓글 반응 어때 <URL>"
- "小红书 분석 <URL>"
