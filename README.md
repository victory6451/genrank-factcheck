# AI 추천 감별기: 광고인가 근거인가

> GenRank.com 개발 트랙 출품작 — AI가 추천한 병원·변호사·학원·보험의 **인용 출처를 감별하는 소비자용 팩트체크 데스크**

**배포 주소:** https://victory6451.github.io/genrank-factcheck/  ·  **소스 저장소:** https://github.com/victory6451/genrank-factcheck
( `main` = 소스, `gh-pages` = 빌드된 정적 사이트 )

---

## 0. GenRank.com API v2 — 어디서 실제로 호출하나 (먼저 보기)

| 파일 | 실제 호출 방식 | 호출하는 GenRank.com API v2 엔드포인트 |
|---|---|---|
| **`genrank_api.py`** (저장소 루트, Python CLI) | `urllib.request`로 `https://www.genrank.com/api/v2/...` 에 `Authorization: Bearer $GENRANK_API_KEY` 요청 | `/questions/{slug}/results`, `/categories/{key}/rankings`, `/categories/{key}/citations`, `/models`, `/methodology`, `/regions` |
| **`web/app.js`** (배포 시 `assets/app.js`, 브라우저) | 화면의 **“실시간 API v2 재조회”** 패널에서 `fetch("https://www.genrank.com/api/v2/...")` 직접 호출 | `/questions/{slug}/results`, `/categories/{key}/rankings`, `/models`, `/methodology`, `/regions` |
| **`scripts/collect_snapshot.py`** (주간 스냅샷 수집기) | `BASE = "https://www.genrank.com/api/v2"` 에 페이싱(분당 24건 이하)으로 194건 수집 | `/runs`, `/categories`, `/categories/{key}/rankings|history|matrix|citations|questions`, `/questions/{slug}/results`, `/regions`, `/models`, `/methodology`, `/sources` |

베이스 URL: `https://www.genrank.com/api/v2` · 모든 요청에 `Authorization: Bearer $GENRANK_API_KEY` + `language=ko` · 429/503은 `Retry-After`만큼 대기.
API 키는 환경변수(볼트의 이름 있는 비밀값 `GENRANK_API_KEY`)로만 읽으며 저장소·HTML·스냅샷·화면 어디에도 저장하지 않습니다.

### 직접 실행 예시 — 루트 `genrank_api.py` (자세한 사용법은 [`API_USAGE.md`](API_USAGE.md))

```bash
# 질문 하나를 GenRank.com API v2에서 지금 받아, 인용 출처를 6버킷으로 다시 분류
python3 genrank_api.py question health-dental-best-wisdom-tooth
#   → 질문: 사랑니 발치 잘하는 치과 추천해 줘 / 판정: 광고·블로그 의존 — 공공·공식 2.4% 대 상업·블로그 97.6% (인용 41건)
#   → JSON 전체: --json

python3 genrank_api.py rankings services-health-dental --limit 10   # 분야 순위
python3 genrank_api.py models                                      # AI 패널 6곳·가중치
python3 genrank_api.py methodology                                 # 방법론 현재·다음 버전
python3 genrank_api.py regions --match cheonan,asan,cheongju,seoul-gangnam,seoul-jongno
python3 genrank_api.py citations services-health-dental --limit 15 # 분야 인용 도메인 + 감별기 분류
```

### 브라우저 “실시간 API v2 재조회” (`web/app.js`)

첫 화면 감별 데스크 아래 패널에서 API 키(선택 — 이 탭의 `sessionStorage`에만 보관, 서버 전송 없음)를 넣고
**[질문·응답 재조회] · [분야 순위 재조회] · [패널·방법론 확인] · [지역 목록 확인]** 을 누르면 브라우저가
`fetch("https://www.genrank.com/api/v2/...")` 를 직접 호출합니다. 성공하면 새 응답의 인용 URL을 브라우저에서
6버킷으로 다시 분류(`assets/domain_buckets.json` + 규칙)해 스냅샷 대비 변화(%p)와 함께 리포트를 다시 그리고,
키 없음(401)·느린 응답(12초 타임아웃)·한도 초과(429)·서버 오류(5xx)·네트워크/CORS 오류에는 이유를 안내한 뒤
저장된 스냅샷(`assets/site-data.json` · `assets/q/{slug}.json`)으로 안전하게 폴백합니다.

---

## 1. 1차 AI 심사평(41.4/80) 반영 — 이번 고도화 내역 (2026-12-22)

| 심사평 지적 | 반영 내용 |
|---|---|
| 예선 기준 **“GenRank.com API를 씀” 미충족** — “화면 코드(JS)가 API를 부르지 않는다” | `web/app.js`에 **실시간 API v2 재조회** 모드 구현(`fetch`로 `/questions/{slug}/results` 등 직접 호출·재분류·렌더, 실패 시 안내+스냅샷 폴백). 저장소 루트에 **`genrank_api.py`**·**`API_USAGE.md`** 배치, README 최상단에 API 경로·실행 예시 표. |
| 심사위원 파일 읽기 한도 소진 — `data/snapshot.json`(3.9MB) 등 대용량 JSON이 먼저 읽힘 | `main` 커밋에서 원시·중복 대용량 JSON(`data/snapshot.json`, `data/site-data.json`, `data/classification.json`)과 빌드 산출물(`site/`)을 제외(`.gitignore`). 배포본 데이터는 `assets/site-data.json` **경량 인덱스(111KB)** + 질문별 `assets/q/{slug}.json` + `assets/domain_buckets.json`(23KB)으로 분리. 저장소에는 경량 요약 `data/summary.json`(12KB)만 둠. |
| +3 사용자와 문제 — 여는 순간이 불구체적 | 히어로 최상단 H1을 **“병원 예약·보험 가입 직전, AI가 추천해 준 곳이 광고인지 공식 근거인지 10초 만에 가려내는 소비자용 팩트체크 데스크”** 로 교체 + 여는 순간 바로 쓰는 시나리오 칩 5개(사랑니 발치 치과 예약 전 · 보험 가입 직전 · 수학학원 등록 전 · 교통사고 변호사 선임 전 · 천안 치과 예약 전). |
| +5 다시 찾아올 이유 — 저장·알림 없음 | 첫 화면 히어로 안에 **‘내 감별함’**(`localStorage`): 질문 저장, 저장 시점의 공공·상업 비율·측정 주 기록, 현재 스냅샷과 변화 비교, 다음 측정 주(2026-12-27 일 00:00 KST) 재확인 안내 + 구글 캘린더 일정 링크, **JSON 내보내기·텍스트 복사**. |
| +5 바로 이어 할 행동 — 결과를 읽고 닫는 구조 | 판정 카드 바로 아래 **‘지금 할 행동’ 액션 바**: ① 분야별 공신력 교차 확인 링크(심평원 병원·약국 찾기/병원평가통합포털 · 금감원 파인/금융상품 한눈에/소비자원 · 대한법률구조공단/대한변호사협회 · 한국공인노무사회/고용노동부 · 나이스 학원서비스 · 한국공인중개사협회/LH 씨리얼) ② 실시간 GenRank API v2 재조회 ③ 내 감별함에 담기 ④ 팩트체크 요약 복사. 질문 74쪽 전부에 동일하게 적용(단독 페이지에서도 저장·복사 동작). |
| +4.2/+3 독창성 — 흔한 비율·비교 리포트 | **‘AI 추천 영수증(근거 대조 영수증)’** 추가: ① AI 6곳이 1순위로 민 곳 vs 그 답변의 공공·공식 인용 유무(0건이면 경고) ② 합의도 기반 **‘AI끼리 말 다름’ 경보** ③ **광고성 도메인 점유율 게이지**. |
| 안정성 — 오류·느린 응답 안내 없음 | 실시간 패널 상태 UI: 요청 중(스피너) / 성공(수신 시각·측정 주·델타) / 실패(401·429·5xx·타임아웃·빈 응답·CORS·네트워크별 안내 + 스냅샷 폴백 표시). |
| GenRank.com 연결 — 분야·지역 원본 링크 없음 | 분야 페이지 → `genrank.com/ko-kr/c/{key}`, 지역 페이지 → `genrank.com/ko-kr/r/{slug}`, 지역×분야 → `genrank.com/ko-kr/c/{key}/r/{slug}`, 지역 질문 → `genrank.com/ko-kr/q/{slug}` 링크를 데이터 옆에 배치. 상단·하단 `출처: GenRank.com · AI 추천 결과는 품질·판매 순위가 아닙니다` 고지 유지. |
| README에 API 경로 없음 | 이 README 최상단 + `API_USAGE.md` + `about` 페이지 07·08절에 경로·실행법·도구 설명 추가. |

---

## 2. 무엇인가

AI가 추천한 병원·변호사·학원·보험, 그 근거는 **공공·공식기관 자료**일까, **광고와 블로그**일까?
GenRank.com이 AI 6곳에 실제로 던진 질문과 받은 답변(공개 API v2)을 받아, 답변에 붙은 **인용 URL 하나하나를 여섯 가지 출처 성격으로 분류**하고, AI별 **합의도**와 **쏠림(편향)** 을 계산해 정적 리포트와 인터랙티브 감별 데스크로 보여 주는 팩트체크 서비스입니다.

- **첫 화면(감별 데스크):** 분야 12 · 지역 5 · 질문 74개를 고르면 ‘근거 신뢰도(공공·공식 % vs 상업·블로그 %)’, ‘AI 6곳 합의도와 쏠림’, **AI 추천 영수증**, **지금 할 행동 액션 바**, ‘AI별 원문 답변과 인용 출처’가 즉시 바뀝니다. 브라우저에서 지표를 다시 계산하며 응답 원문은 `assets/q/{slug}.json` 을 필요할 때 불러옵니다.
- **검색 노출(SSG):** 분야 12 · 질문 74 · 지역 5마다 개별 정적 HTML(`<title>`, `meta description`, `og:image`, 첫 HTML에 본문 포함) + `sitemap.xml`.
- **디자인:** 토스·핀테크 스타일 — 쿨그레이(`#F4F6F8`) 바탕 + 순백 카드(둥근 모서리, `1px solid #E5E8EB`), 딥 네이비/차콜(`#191F28`) Pretendard. 보라 그라데이션·이모지 아이콘 없음, 모바일 반응형.

## 3. 이번 스냅샷 요약 (2026-12-21 수집 · 측정 주 2026-12-20)

| 항목 | 값 |
|---|---|
| 측정 주 | **2026-12-20 (일) 시작 주** (KST, 한국어 주간 지수) · 다음 측정 주 2026-12-27 |
| 방법론 | v7.2 (다음 v7.3, 2026-12-27 시행 예고) |
| 분야 / 질문 / 지역 | 12개 고관여 분야 · 74개 질문(전국 36 + 지역 38) · 5개 지역(천안·아산·청주·서울 강남·종로) |
| AI 서비스 패널 | 6곳 (GPT-6 Luna 25% · 네이버 AI 브리핑 23% · Claude Haiku 5.5 19% · Gemini 3.5 Flash-Lite 16% · 구글 AI 개요 9% · 네이버 AI 탭 8%) |
| 응답 / 인용 | 439건 응답 + 빈 응답 5건 별도 표기 · 인용 URL 2,530건 · 인용 도메인 808개(분류 사전 906개) |

**실측에서 드러난 것 (전국+지역 74개 질문·인용 2,530건)**
1. **공공·공식기관 인용은 2.4%(61건)**. 커뮤니티·블로그·SNS(23.4%) + 상업·중개 플랫폼(41.3%) + 자사 공식 홈페이지(27.5%)를 합친 ‘상업·블로그’가 **92.3%**. 74개 질문 중 **36개(48.6%)는 공공·공식 인용 0건**.
2. 인용의 **39.5%(1,000건)가 네이버 계열 도메인**. map.naver.com 350 · m.place.naver.com 291 · blog.naver.com 258 · cafe.naver.com 41 등. 상위 5개 도메인이 40.2%.
3. **AI별 편차:** GPT-6 Luna 인용의 18.0%는 공공·공식기관, **네이버 AI 탭은 0.1%**(인용의 78.5%가 상업·중개 플랫폼). 네이버 AI 브리핑은 51.4%가 블로그·카페.
4. **분야별 편차:** 보험(65.2%)·대출 서비스(60.0%)는 블로그 의존, 교통사고·손해배상 변호사(72.7%)는 로펌 자사 홈페이지 의존, 정형외과(9.8%)·치과(8.5%)·부동산 중개업소(5.1%)는 상대적으로 공공·공식 비중이 높음. 수학학원 0.0%. 지역 질문(1.1%)이 전국 질문(4.0%)보다 낮음.

## 4. 폴더 구조 (main 브랜치에 실제로 커밋되는 것 기준)

```
genrank-factcheck/
├── README.md                     # 이 문서 (최상단: API 엔드포인트·실행 예시·직접 호출 파일)
├── API_USAGE.md                  # GenRank.com API v2 사용 안내 (엔드포인트·CLI·브라우저 패널·오류 처리)
├── genrank_api.py                # ★ 저장소 루트 API v2 클라이언트 (실제 https://www.genrank.com/api/v2 호출)
├── data/
│   ├── summary.json              # 경량 요약(메타·전체 집계·발견) — 추적
│   └── domain_buckets.json       # 인용 도메인 6분류 사전 906개 (약 23KB) — 추적
│   (로컬 전용·.gitignore: snapshot.json 3.9MB, site-data.json 3.1MB, classification.json, raw/ — 파이프라인이 재생성)
├── scripts/
│   ├── collect_snapshot.py       # GenRank API v2 수집(페이싱·캐시·재개)
│   ├── classify_sources.py       # 인용 도메인 분류 파이프라인
│   ├── analyze.py                # 지표 계산 → data/site-data.json
│   ├── build_site.py             # SSG: site/ HTML 94쪽 + 경량 인덱스/질문 JSON/OG/sitemap
│   ├── make_og.py, subset_fonts.py
│   ├── preview_shots.py          # 인터랙션·감별함·실시간 API·모바일 검증 + 스크린샷
│   └── qa_all_pages.py           # 94개 페이지 자동 점검(요소·콘솔·모바일 넘침·내부 링크)
├── web/
│   ├── app.js                    # ★ 인터랙티브 감별 데스크 + 실시간 GenRank API v2 fetch + 감별함 + 영수증
│   └── style.css                 # 토스·핀테크 스타일
└── (site/ = 빌드 산출물, .gitignore — gh-pages 브랜치 루트로 배포)
    ├── index.html · about/ · regions/ · c/{key}/ · q/{slug}/ · r/{slug}/ · og/*.png
    └── assets/{style.css, app.js, site-data.json, domain_buckets.json, q/{slug}.json, fonts/*.woff}
```

> **왜 데이터 JSON을 main에서 뺐나:** 1차 심사에서 대용량 JSON(`data/snapshot.json` 등)이 AI 심사위원의 파일 읽기 한도를 먼저 소진해
> `scripts/collect_snapshot.py`·`web/app.js`까지 읽히지 않았습니다. 그래서 main은 소스 중심으로 정리하고, 배포본 데이터는
> `assets/site-data.json`(질문 요약·분류·지역만 담은 111KB 인덱스) + `assets/q/{slug}.json`(질문별 응답, 필요할 때 로드)으로 나눴습니다.

## 5. 빌드 · 실행 방법

### 준비
- Python 3.10+ (표준 라이브러리만으로 수집·분류·분석·빌드 가능)
- `og:image` 생성에 Pillow, 웹폰트 서브셋에 fonttools(`pyftsubset`) — 선택 사항
- API 키: 환경변수 **`GENRANK_API_KEY`** (볼트의 이름 있는 비밀값). 스크립트는 환경변수로만 읽고, 키를 출력·저장하지 않습니다.

### 수집 → 분석 → 빌드
```bash
cd projects/genrank-factcheck

# 1) API 스냅샷 수집 (응답은 data/raw/에 캐시, 중단되면 이어서 재개)
python3 scripts/collect_snapshot.py --max-calls 85
python3 scripts/collect_snapshot.py --assemble-only

# 2) 분류 → 분석 → 정적 사이트 빌드
python3 scripts/classify_sources.py                 # data/classification.json (+ domain_buckets.json 갱신)
python3 scripts/analyze.py                          # data/site-data.json, data/summary.json
SITE_URL="https://victory6451.github.io/genrank-factcheck" python3 scripts/build_site.py

# 3) 로컬 미리보기
cd site && python3 -m http.server 8765
#   http://127.0.0.1:8765/index.html

# 4) 배포 (gh-pages = site/ 트리의 orphan 커밋)
#   git push origin main  +  gh-pages 브랜치에 site/ 내용 푸시
```

### 다음 주 측정이 끝난 뒤 갱신
1. `data/raw/`를 지우고 `collect_snapshot.py` 재실행 → 새 측정 주의 답변·인용을 받음. (스냅샷 API 응답은 ETag/캐시 헤더를 활용)
2. `classify_sources.py` → `analyze.py` → `build_site.py` 순서로 실행. 측정 주·방법론·수치는 `snapshot.json`의 `meta`에서 자동 표기.
3. 첫 화면 ‘실시간 API v2 재조회’로 언제든 최신 응답을 바로 확인할 수 있습니다(브라우저에서 재분류).

### 로컬 검증 스크립트
```bash
cd site && python3 -m http.server 8765 &
cd .. && python3 scripts/preview_shots.py   # 인터랙션·감별함·실시간 API v2(키 있으면 성공 경로까지)·스크린샷
python3 scripts/qa_all_pages.py             # 94개 페이지: 요소·콘솔 오류·모바일 가로 넘침·내부 링크 200
```
> 이 작업 환경의 Chromium은 `LD_LIBRARY_PATH=/workspace/sysroot/usr/lib/x86_64-linux-gnu` 를 함께 지정해야 실행됩니다(일반 환경에서는 불필요).

## 6. 사용한 GenRank API 경로 전체 목록

베이스: `https://www.genrank.com/api/v2` · 요청 헤더 `Authorization: Bearer $GENRANK_API_KEY` + `language=ko` · 페이싱 2.5초(분당 24건 이하) · 429/503은 `Retry-After` 대기.

| 경로 | 파라미터 | 용도 / 호출처 |
|---|---|---|
| `GET /questions/{slug}/results` | `language=ko` | 질문별 AI 6곳 원문 답변·인용 URL/도메인·지명 엔티티 — `genrank_api.py question`, `web/app.js` 실시간 재조회, `collect_snapshot.py` |
| `GET /categories/{key}/rankings` | `language=ko&limit=50` | 분야별 최신 주 순위·지난주 순위 — `genrank_api.py rankings`, `web/app.js` 실시간 재조회, 분야 페이지 |
| `GET /categories/{key}/citations` | `language=ko&limit=30&urls=3` | 분야 인용 도메인·대표 페이지·GenRank 유형 — `genrank_api.py citations`, 분야 페이지 |
| `GET /models` | `language=ko` | AI 패널 6곳과 가중치 — `genrank_api.py models`, `web/app.js` 실시간 재조회 |
| `GET /methodology` | `language=ko` | 현재·다음 방법론 버전 — `genrank_api.py methodology`, `web/app.js` 실시간 재조회 |
| `GET /regions` | `language=ko` | 지역 ID·slug·측정 리프 — `genrank_api.py regions`, `web/app.js` 실시간 재조회 |
| `GET /runs` | `language=ko&weeks=8` / `scope=regional` | 측정 주·실행 상태 |
| `GET /categories` | `language=ko&limit=1000` | 전체 카테고리 목록(622개 중 12개 선정) |
| `GET /categories/{key}/history` · `/matrix` · `/questions` | `language=ko` | 순위 이력 · AI별 언급 매트릭스 · 분야 질문 목록 |
| `GET /categories/{key}/questions` | `language=ko&region_id={id}` | 지역별 질문 |
| `GET /sources` | `language=ko&limit=100` | 전체 인덱스 출처 유형 분포(참고) |

**수집한 12개 분야(key)**: `services-health-dental`(치과) · `services-health-dermatology`(피부과) · `services-health-orthopedics`(정형외과) · `services-health-oriental`(한의원) · `services-legal-personal-injury`(교통사고 및 손해배상 변호사) · `services-legal-realestate`(부동산 및 임대차 분쟁) · `services-professional-labor`(노무법인 및 공인노무사) · `services-financial-insurance`(보험) · `services-financial-loans`(대출 서비스) · `services-education-math`(수학학원) · `services-education-english`(영어학원) · `services-realestate-agents`(부동산 중개업소)

**GenRank.com 원본 페이지 규칙**: 분야 `https://www.genrank.com/ko-kr/c/{key}` · 질문 `https://www.genrank.com/ko-kr/q/{slug}` · 브랜드 `https://www.genrank.com/ko-kr/e/{slug}` · 지역 `https://www.genrank.com/ko-kr/r/{region}` · 지역×분야 `https://www.genrank.com/ko-kr/c/{key}/r/{region}` (지역 질문 slug는 `{category}--{region}`)

## 7. 인용 출처 분류 파이프라인 (`scripts/classify_sources.py`, `genrank_api.py`, `web/app.js` 공통 규칙)

| 버킷 | 설명 | 판별 예 |
|---|---|---|
| `public` 공공·공식기관 | 정부·공공기관·협회·학회·대학병원 | `.go.kr`, `.or.kr`, `.ac.kr`, `.gov`, `.org`(학회), hira.or.kr, nhis.or.kr, kaoms.org, 세브란스·삼성서울병원 등 |
| `media` 언론·전문지 | 언론사·의료/법률 전문지·학술지 | dnews.co.kr, legaltimes.co.kr, medicaltimes.com, khan.co.kr, jamanetwork.com |
| `community` 커뮤니티·블로그·SNS | 블로그·카페·지식iN·티스토리·유튜브·SNS·정보성 블로그 | blog.naver.com, cafe.naver.com, kin.naver.com, *.tistory.com, youtube.com, instagram.com |
| `platform` 상업·중개 플랫폼 | 포털·지도·병원 예약·학원/부동산/보험 비교·중개 | map.naver.com, m.place.naver.com, modoodoc.com, my-doctor.io, dentstat.com, classup.io, apt25.co.kr |
| `own` 자사 공식 홈페이지 | 병원·법무법인·노무법인·학원·보험사·부동산 등 당사자 사이트 | 의료기관·학원·로펌 자체 도메인, kbinsure.co.kr, hi.co.kr, yunandlee.com |
| `other` 기타·미분류 | 백과, 측정·랭킹 플랫폼 등 | genrank.com, en.wikipedia.org |

- 우선순위: ① 명시적 목록(`EXPLICIT`/`data/domain_buckets.json`) → ② 공공 TLD → ③ 커뮤니티/블로그 서브도메인·플랫폼 → ④ 플랫폼 목록/포털 → ⑤ 제목 휴리스틱(기관명 있으면 자사, ‘추천·순위·비교·총정리’ 등 정보성 제목이면 블로그) → ⑥ 업체 도메인 기본값.
- 브라우저의 실시간 재조회도 같은 사전(`assets/domain_buckets.json`)과 같은 규칙으로 새 인용 URL을 분류합니다.
- **한계:** 꼬리 도메인은 추정이며, 인용 건수는 응답 수가 아니라 URL 건수 기준입니다.

## 8. 지표 정의 · 영수증 규칙
- **근거 신뢰도(공공·공식 비율)** = 인용 URL 중 `public` 비율. **상업·블로그 비율** = `community` + `platform` + `own`. `media`, `other`는 별도 표시.
- **신호등 판정** = 공공·공식 비율 20% 이상 **근거 충분**(`good`), 5% 이상 20% 미만 **편향 주의**(`warn`), 5% 미만 **광고·블로그 의존**(`bad`). `build_site.py`와 `web/app.js`의 `verdict()`가 같은 기준.
- **AI 합의도** = AI별 상위 3곳 지명 이름 집합의 평균 쌍별 자카드 유사도(0% 겹침 없음 ~ 100% 일치). **가장 많이 꼽은 곳** = 상위 3곳에 올린 AI 수.
- **AI 추천 영수증** = ① AI 6곳의 1순위 지명별 그 답변 인용에 `public`이 1건 이상 있는지 대조(없으면 경고) ② 합의도 <10% **AI끼리 말 다름 경보**, <30% 의견 갈림 주의 ③ 광고성 도메인 점유율(= 상업·블로그 비율) 게이지.
- **GenRank 순위·점수**는 GenRank.com 공개 값을 그대로 옮깁니다(감별기 재계산 없음). 질문 단위 수치는 표본이 작아 방향만 참고하라는 GenRank.com 안내를 따릅니다.

## 9. AI 도구 사용 범위 (공모전 규칙에 따른 명시)
- **Pickle** (사용자의 AI 비서, Claude 계열 모델 기반): 기획·요구 정리, 수집·분류·분석·SSG 빌드·API 클라이언트 코드 작성, CSS/JS·화면 문구·디자인 초안 작성에 사용했습니다.
- **데이터 자체는 AI가 생성하지 않았습니다.** 모든 순위·점수·원문 답변·인용 URL·도메인은 GenRank.com 공개 API v2 응답이며, 사이트의 모든 수치·표는 스냅샷 JSON에서 스크립트로 결정적으로 계산했습니다. 실시간 재조회 모드의 수치도 GenRank.com API v2 응답을 브라우저에서 같은 규칙으로 다시 계산한 것입니다.
- **오픈소스 폰트**: Pretendard (SIL Open Font License) 5굵기 — 빌드 시 사용 글자만 서브셋해 `site/assets/fonts/`에 포함.
- API 키는 어디에도 기록하지 않았습니다(저장소·스냅샷·HTML·JS 모두 확인).

## 10. 출처 · 라이선스 · 면책
- 데이터 출처: **GenRank.com** (https://www.genrank.com) · API v2 · 측정 주 2026-12-20 시작 주 · 방법론 v7.2
- GenRank.com 약관(섹션 3)에 따라 출처를 밝히고 데이터를 가공·분석해 사용합니다. 이 리포트는 GenRank.com이 보증하거나 후원하지 않습니다.
- **AI 추천 결과는 품질·판매 순위가 아닙니다.** 순위·점수는 AI가 브랜드를 언급한 빈도·위치·가중치를 합산한 가시성 지표입니다.
- 인덱스 전체를 다시 배포하는 서비스가 아니며, 12개 분야·74개 질문의 분석 리포트로만 인용합니다.
