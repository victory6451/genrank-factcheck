# GenRank.com API v2 사용 안내 — AI 추천 감별기

이 저장소는 **GenRank.com 공개 API v2**(`https://www.genrank.com/api/v2`)를 실제로 호출해
AI 추천 답변의 인용 출처를 분류·감별합니다. API 호출 코드는 세 곳에 있습니다.

| 위치 | 역할 |
|---|---|
| **`genrank_api.py`** (저장소 루트) | CLI/Python API 클라이언트. 질문별 AI 6곳 원문 답변·인용을 받아 즉시 6버킷으로 분류하고 합의도·쏠림을 계산합니다. |
| **`web/app.js`** (배포 시 `assets/app.js`) | 브라우저 화면의 **“실시간 API v2 재조회”** 패널. 사용자가 버튼을 누르면 브라우저에서 `fetch("https://www.genrank.com/api/v2/...")`를 직접 호출해 최신 응답을 다시 분류·렌더합니다. |
| **`scripts/collect_snapshot.py`** | 주간 스냅샷 수집기. 같은 베이스(`https://www.genrank.com/api/v2`)에서 194건을 페이싱(분당 24건 이하)으로 받아 `data/snapshot.json`을 만듭니다. |

## 1. 인증

- 모든 요청에 `Authorization: Bearer $GENRANK_API_KEY` 헤더가 필요합니다.
- 이 저장소는 키를 코드·HTML·스냅샷 어디에도 저장하지 않습니다. 스크립트는 환경변수 `GENRANK_API_KEY`로만 읽습니다.
- 키가 없으면 API는 `401`을 돌려주고, 클라이언트는 “API 키가 없거나 올바르지 않습니다”라고 안내합니다.

```bash
# 셸에서 키 이름을 읽게 하면 값이 환경변수로 들어옵니다 (화면에 출력하지 마세요)
python3 genrank_api.py question health-dental-best-wisdom-tooth
```

## 2. 호출하는 엔드포인트 (베이스 `https://www.genrank.com/api/v2`)

| 메서드 · 경로 | 파라미터 | 화면에서 쓰는 곳 |
|---|---|---|
| `GET /questions/{slug}/results` | `language=ko` | **실시간 API v2 재조회(질문)** · 스냅샷 수집 · CLI `question` |
| `GET /categories/{key}/rankings` | `language=ko&limit=50` | **실시간 재조회(분야 순위)** · 분야 페이지 순위표 · CLI `rankings` |
| `GET /categories/{key}/citations` | `language=ko&limit=30` | 분야 페이지 인용 도메인 표 · CLI `citations` |
| `GET /models` | `language=ko` | **실시간 재조회(패널)** · 방법론 페이지 · CLI `models` |
| `GET /methodology` | `language=ko` | **실시간 재조회(방법론)** · 방법론 페이지 · CLI `methodology` |
| `GET /regions` | `language=ko` | **실시간 재조회(지역)** · 지역 리포트 · CLI `regions` |
| `GET /runs` | `language=ko&weeks=8` | 스냅샷 수집(측정 주) |
| `GET /categories` | `language=ko&limit=1000` | 스냅샷 수집(분야 목록) |
| `GET /categories/{key}/history` · `/matrix` · `/questions` | `language=ko` | 분야 페이지 순위 이력·AI별 언급 매트릭스·질문 목록 |
| `GET /sources` | `language=ko&limit=100` | 참고(전체 출처 유형 분포) |

응답 헤더 `X-RateLimit-Limit: 30`(분당) · `X-Quota-Limit: 1000`(하루) · `X-Quota-Month-Limit: 10000`(월).
`429`/`503`이면 `Retry-After`만큼 기다렸다가 다시 시도합니다.

## 3. 실행 예시 — 루트 `genrank_api.py`

```bash
# 질문 하나: AI 6곳 응답·인용을 지금 GenRank.com에서 받아 다시 분류
python3 genrank_api.py question health-dental-best-wisdom-tooth

# 같은 결과를 JSON으로 (summary · 모델별 분류 · HTTP/한도 헤더)
python3 genrank_api.py question health-dental-best-wisdom-tooth --json

# 분야 순위 상위 10
python3 genrank_api.py rankings services-health-dental --limit 10

# AI 패널 6곳과 가중치
python3 genrank_api.py models

# 방법론 현재·다음 버전
python3 genrank_api.py methodology

# 지역 목록(스냅샷이 쓰는 5개 지역만)
python3 genrank_api.py regions --match cheonan,asan,cheongju,seoul-gangnam,seoul-jongno

# 분야별 인용 도메인과 감별기 6버킷 분류
python3 genrank_api.py citations services-health-dental --limit 15
```

출력 예 (2026-12-21 실측):

```
질문: 사랑니 발치 잘하는 치과 추천해 줘  (health-dental-best-wisdom-tooth)
측정 주: 2026-12-20 · 방법론 v7.2 · 언어 ko
판정: 광고·블로그 의존 — 공공·공식 2.4% 대 상업·블로그 97.6% (인용 41건)
AI 합의도: 0% · 1순위가 서로 다른 수: 4곳 · 최다 인용: map.naver.com 24.4% · 네이버 계열 53.7%
버킷: 공공·공식기관 1건 · 언론·전문지 0건 · 커뮤니티·블로그·SNS 3건 · 상업·중개 플랫폼 25건 · 자사 공식 홈페이지 12건 · 기타·미분류 0건
...
```

## 4. 브라우저 “실시간 API v2 재조회” 패널 (`web/app.js`)

- 첫 화면 감별 데스크 아래의 **실시간 API v2 재조회** 패널에서 GenRank API 키(선택)를 입력하고
  **[질문·응답 재조회] · [분야 순위 재조회] · [패널·방법론 확인] · [지역 목록 확인]**을 누르면
  브라우저가 `fetch("https://www.genrank.com/api/v2/...")`를 **직접** 호출합니다.
- 키는 브라우저 탭의 `sessionStorage`에만 머물며 이 사이트 서버로 전송되지 않습니다. 탭을 닫으면 사라집니다.
- 성공하면 새 응답의 인용 URL을 브라우저에서 6버킷으로 다시 분류하고(내장 도메인 사전 `assets/domain_buckets.json` + 규칙),
  스냅샷 대비 변화(%p)를 표시한 뒤 리포트를 다시 그립니다.
- API 키 미입력(401), 응답 지연(12초 타임아웃), 요청 한도(429), 서버 오류(5xx), 네트워크/CORS 오류처럼
  실패하면 이유를 화면에 알리고 **저장된 스냅샷(`assets/site-data.json` · `assets/q/{slug}.json`)으로 안전하게 폴백**합니다.
  (GenRank.com API가 브라우저 교차 출처 요청에 `Access-Control-Allow-Origin` 헤더를 주지 않으면
  브라우저 직접 호출은 CORS로 막힐 수 있습니다. 그 경우에도 패널은 원인을 안내하고 스냅샷으로 계속 감별하며,
  같은 조회는 `genrank_api.py`로 터미널에서 할 수 있습니다.)

## 5. 스냅샷 수집 (`scripts/collect_snapshot.py`)와 주간 자동 갱신

```bash
python3 scripts/collect_snapshot.py --max-calls 85   # 이어서 재개 가능
python3 scripts/collect_snapshot.py --assemble-only  # 캐시에서 data/snapshot.json 재조립
python3 scripts/classify_sources.py                  # 인용 도메인 6분류 → data/classification.json
python3 scripts/analyze.py                           # → data/site-data.json(교차 오염·10주 시계열·cited_domains 포함), data/summary.json
SITE_URL="https://victory6451.github.io/genrank-factcheck" python3 scripts/build_site.py
```

**자동 갱신:** `.github/workflows/weekly-genrank-refresh.yml` 이 매주 일요일 01:00 KST(`cron: '0 16 * * 6'`)에
위 네 스크립트를 차례로 실행하고 `gh-pages` 브랜치를 다시 배포합니다. 저장소 Secret 에 `GENRANK_API_KEY` 를
추가하면 새 측정 주의 응답 194건을 자동으로 받아 옵니다(없으면 수집을 건너뛰고 기존 스냅샷으로 재빌드).

**브라우저 쪽:** `web/app.js` `checkWeekBanner()` 는 현재 날짜(KST)가 `meta.next_week_start`(=`week_start` + 7일)를
넘기면 상단에 ‘새 측정 주가 시작되었습니다’ 배너를 띄우고, **[최신 응답 다시 불러오기]** 버튼으로
`GET /questions/{slug}/results` 를 바로 다시 호출합니다. 첫 화면의 **복붙 즉시 감별기**는
`assets/domain_buckets.json`(906 도메인)과 `assets/cited_domains.json`(GenRank 인용 도메인 808개 색인,
`analyze.py` 가 매번 다시 생성)을 내려받아 붙여넣은 답변의 출처를 브라우저 안에서만 분류·대조합니다.

**4차 고도화 브라우저 기능(서버 호출 없음):**
- **원클릭 반박 재질문 생성기** — 질문/붙여넣은 답변의 상업·블로그 도메인·교차 오염 도메인·누락된 공공 근거를 프롬프트에 자동 삽입해 3종(광고·블로그 제외 / 공식·심평원 근거 강제 / 비용·부작용 대조)을 만들고 `navigator.clipboard` 로 복사합니다.
- **예약 전날 밤 체크카드** — `assets/site-data.json` 의 `meta.call_questions`(분야 12개 × 전화 질문 3개)·`meta.verify_links` 와 질문 응답(`assets/q/{slug}.json`)으로 Canvas를 그려 PNG로 저장합니다.
- **반박 효과 시뮬레이터** — `assets/sim_citations.json`(질문 74 × 인용 2,530건의 `[질문, AI, 도메인]` 압축 배열, 빌드 때 생성)으로 토글·질문 범위별 생존 인용·도메인·AI 6곳 생존율을 계산합니다.
- **빈 결과 안내** — 실시간 재조회가 빈 응답(인용 0건·순위 0건·패널 0곳·지역 0곳)을 돌려줄 때도 이유를 설명하고 스냅샷으로 되돌아갈 버튼을 띄웁니다.

## 6. 규칙 · 한계

- API 키는 출력·저장하지 않으며, 오류 메시지에서도 키 값과 `Bearer …` 토큰을 `[REDACTED]`로 가립니다.
- 질문 단위 수치는 AI별 응답 표본이 작아 방향만 참고하고, 판단은 분야 순위로 하라는 것이 GenRank.com의 안내입니다.
- 이 서비스는 GenRank.com이 보증하거나 후원하지 않습니다. 출처: GenRank.com · AI 추천 결과는 품질·판매 순위가 아닙니다.
