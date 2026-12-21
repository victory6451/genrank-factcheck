# AI 추천 감별기: 광고인가 근거인가

> GenRank.com 개발·영상 공모전 2027 — 개발 트랙 출품작 1단계 프로토타입 (스냅샷·분석 파이프라인·정적 사이트)

AI가 추천한 병원·변호사·학원·보험·대출, 그 근거는 **공공·공식기관의 자료**일까, **광고와 블로그**일까?  
GenRank.com이 AI 6곳에 실제로 던진 질문과 받은 답변(공개 API v2)을 받아, 답변에 붙은 **인용 URL 하나하나를 여섯 가지 출처 성격으로 분류**하고, AI별 **합의도**와 **쏠림(편향)**을 계산해 정적 리포트로 보여 주는 팩트체크 서비스입니다.

- **공개 사이트(GitHub Pages):** https://victory6451.github.io/genrank-factcheck/  
- **소스 저장소:** https://github.com/victory6451/genrank-factcheck

- 첫 화면: 한 줄 문제 정의 + **분야 · 지역(천안·아산·청주·서울 강남·종로) · 질문** 선택에 따라 ‘근거 신뢰도(공공·공식 % vs 상업·블로그 %)’, ‘AI 6곳 합의도와 쏠림’, ‘AI별 원문 답변과 인용 출처 목록’이 바뀌는 인터랙티브 리포트
- 검색 노출(SSG): 분야 12개 · 질문 74개 · 지역 5개마다 개별 정적 HTML (`<title>`, `meta description`, `og:image`, 첫 HTML에 본문 포함)
- GenRank.com 연결: 모든 데이터 옆에 원본 질문·카테고리·브랜드 링크 + 측정 주 표기, 상단·하단에 `출처: GenRank.com` 및 `AI 추천 결과는 품질·판매 순위가 아닙니다` 고지
- 디자인: **토스·핀테크 스타일** — 쿨그레이(`#F4F6F8`) 바탕 + 순백 카드(`16~20px` 둥근 모서리, `1px solid #E5E8EB`, 미세한 그림자), 딥 네이비/차콜(`#191F28`) Pretendard 산세리프 타이포. 첫 화면 상단에 한 줄 문제 정의 + 신호등 판정 요약(`광고·블로그 의존 92.3%`) + 수평 스택 바 게이지(공공·공식 `#00B478` · 상업·중개 `#3182F6` · 블로그·SNS `#F04452`), 감별 데스크(분야·지역·질문 선택 시 신호등 판정·게이지·AI 6곳 비교 카드가 부드럽게 갱신). 보라/파랑 그라데이션·이모지 아이콘·유리 상자·왼쪽 색 띠 카드·똑같은 숫자 카드 격자 없음, 모바일 반응형

## 이번 스냅샷 요약 (2026-12-21 수집)

| 항목 | 값 |
|---|---|
| 측정 주 | **2026-12-20 (일) 시작 주** (KST, 한국어 주간 지수) |
| 방법론 | v7.2 |
| API 한도(응답 헤더로 확인) | 분당 30 · 하루 1,000 · 월 10,000 — 공모전 개발 트랙 참가 상향 한도가 실제로 적용됨 (`X-RateLimit-Limit: 30`, `X-Quota-Limit: 1000`, `X-Quota-Month-Limit: 10000`) |
| 이번 수집 호출 | 스냅샷 수집 194건 + 탐색·표본 호출 18건 = 총 212건 (페이싱 2.5초 간격 = 분당 24건 이하, 잔여 일 한도 788건) |
| 분야(카테고리) | 12개 고관여 분야 |
| 질문 | 74개 (전국 대표 질문 36 + 지역 질문 38) |
| 지역 | 천안시 · 아산시 · 청주시 · 서울 강남구 · 서울 종로구 |
| AI 서비스 패널 | 6곳 (GPT-6 Luna 25% · 네이버 AI 브리핑 23% · Claude Haiku 5.5 19% · Gemini 3.5 Flash-Lite 16% · 구글 AI 개요 9% · 네이버 AI 탭 8%) |
| 응답 | 439건 응답 + 빈 응답 5건 별도 표기 |
| 인용 URL | 2,530건 · 인용 도메인 808개 (분류 사전 906개 도메인) |

**실측 데이터에서 드러난 것 (측정 주 2026-12-20, 전국+지역 74개 질문·인용 2,530건 기준)**

1. **공공·공식기관 인용은 2.4%(61건)**. 커뮤니티·블로그·SNS(23.4%) + 상업·중개 플랫폼(41.3%) + 자사 공식 홈페이지(27.5%)를 합친 ‘상업·블로그’가 **92.3%**. 74개 질문 중 **36개(48.6%)는 공공·공식기관 인용이 0건**.
2. **인용의 39.5%(1,000건)가 네이버 계열 도메인**. map.naver.com 350 · m.place.naver.com 291 · blog.naver.com 258 · cafe.naver.com 41 등. 상위 5개 도메인이 전체의 40.2%.
3. **AI별 편차**: GPT-6 Luna 인용의 18.0%는 공공·공식기관인데, **네이버 AI 탭은 0.1%**이고 인용의 78.5%가 상업·중개 플랫폼(주로 네이버 지도·플레이스). 네이버 AI 브리핑은 51.4%가 블로그·카페(그리고 14.3%가 genrank.com).
4. **분야별 편차**: 보험(65.2%)·대출 서비스(60.0%)는 블로그 의존, 교통사고·손해배상 변호사(72.7%)는 로펌 자사 홈페이지 의존, 정형외과(9.8%)·치과(8.5%)·부동산 중개업소(5.1%)는 상대적으로 공공·공식 비중이 높음. 수학학원은 공공·공식 0.0%. 지역 질문(1.1%)은 전국 질문(4.0%)보다 공공·공식 비중이 더 낮음.

## 폴더 구조

```
genrank-factcheck/
├── README.md
├── preview_desktop.png         # 1440×1000 첫 화면 스크린샷 (로컬 전용, .gitignore)
├── preview_mobile.png          # 390×844 모바일 첫 화면 스크린샷 (로컬 전용, .gitignore)
├── data/
│   ├── snapshot.json           # GenRank API 스냅샷(질문별 원문 답변·인용·순위·매트릭스·이력 등)
│   ├── classification.json     # 인용 도메인 6분류 결과(도메인별 버킷·근거·신뢰도·표본 제목)
│   ├── site-data.json          # 사이트·인터랙티브 리포트용 분석 데이터
│   ├── summary.json            # 전체 집계 요약
│   └── raw/                    # API 응답 원본 캐시(재개용, .gitignore)
├── scripts/
│   ├── collect_snapshot.py     # GenRank API v2 수집(페이싱·캐시·재개·snapshot 조립)
│   ├── classify_sources.py     # 인용 도메인 분류 파이프라인
│   ├── analyze.py              # 지표 계산 → site-data.json
│   ├── build_site.py           # SSG: site/ HTML·og:image·sitemap 생성
│   ├── make_og.py              # og:image(1200×630 PNG) 생성
│   ├── subset_fonts.py         # 웹폰트 서브셋(woff)
│   ├── preview_shots.py        # 로컬 프리뷰·인터랙션 검증 + 스크린샷
│   └── qa_all_pages.py         # 94개 페이지 자동 점검(태그·오류·모바일 넘침)
├── web/
│   ├── style.css               # 토스·핀테크 스타일(화이트 카드·게이지·신호등 판정)
│   └── app.js                  # 첫 화면 인터랙티브 리포트(브라우저에서 재계산)
└── site/                       # 빌드 산출물(정적 사이트) — gh-pages 브랜치 루트에 그대로 배포
    ├── index.html              # 인터랙티브 리포트(기본 선택 정적 렌더 포함)
    ├── c/{key}/index.html      # 분야별 리포트 12개
    ├── q/{slug}/index.html     # 질문별 리포트 74개(전국 36 + 지역 38)
    ├── r/{slug}/index.html     # 지역별 리포트 5개
    ├── regions/index.html      # 지역 목록
    ├── about/index.html        # 방법론·분류 기준·한계·AI 도구 사용 범위
    ├── og/*.png                # 페이지별 og:image (94장)
    ├── assets/{style.css, app.js, site-data.json, fonts/*.woff}
    ├── sitemap.xml · robots.txt · 404.html
```

## 스냅샷 갱신 · 빌드 실행 방법

### 준비
- Python 3.10+ (표준 라이브러리만으로 수집·분류·분석·빌드 가능)
- `og:image` 생성에 Pillow, 웹폰트 서브셋에 fonttools(`pyftsubset`) — 선택 사항(둘 다 없으면 기존 og·폰트가 유지되거나 빌드에서 안내만 출력)
- API 키: 볼트의 이름 있는 비밀값 **`GENRANK_API_KEY`**. 스크립트는 `os.environ["GENRANK_API_KEY"]`로만 읽으며, 키를 출력하거나 파일·코드·저장소에 저장하지 않습니다. (셸에서 키 이름을 읽게 하면 `$GENRANK_API_KEY`가 채워집니다.)

### 수집 → 분석 → 빌드
```bash
cd projects/genrank-factcheck

# 1) API 스냅샷 수집 (응답은 data/raw/에 캐시, 중단되면 이어서 재개)
python3 scripts/collect_snapshot.py --max-calls 85        # 여러 번 나눠 실행 가능 (분당 24건 이하 페이싱)
python3 scripts/collect_snapshot.py --assemble-only       # 캐시에서 snapshot.json 재조립

# 2) 분류 → 분석 → 정적 사이트 빌드
python3 scripts/classify_sources.py                       # data/classification.json
python3 scripts/analyze.py                                # data/site-data.json, summary.json
python3 scripts/build_site.py                             # site/ (HTML 94쪽 + OG 94장 + sitemap)
#   배포 기본 주소 지정(기본값: https://victory6451.github.io/genrank-factcheck)
SITE_URL="https://<계정>.github.io/<저장소>" python3 scripts/build_site.py

# 3) 로컬 미리보기
cd site && python3 -m http.server 8765
#   http://127.0.0.1:8765/index.html
```

### 다음 주 측정이 끝난 뒤 갱신
1. `data/raw/`를 지우고 `collect_snapshot.py`를 다시 실행하면 새 측정 주(일요일 시작)의 순위·인용·원문 답변을 받아 `snapshot.json`을 새로 만듭니다. (응답 캐시가 남아 있으면 그 주의 옛 응답을 그대로 씁니다.)
2. `classify_sources.py` → `analyze.py` → `build_site.py`를 순서대로 실행합니다. 측정 주·방법론 버전·수치는 `snapshot.json`의 `meta`에서 자동으로 표기됩니다. 새 도메인이 생기면 `classification.json`에 추가되고, 규칙에 맞지 않는 도메인은 `기타·미분류`/`자사 홈페이지(낮은 신뢰도)`로 들어가므로 상위 도메인을 주기적으로 검수해 `EXPLICIT` 목록을 보완합니다.
3. `build_site.py`는 빌드 후 `subset_fonts.py`로 사용 글자 기준 웹폰트 서브셋을 자동 재생성합니다.

### 로컬 검증 스크립트
```bash
cd site && python3 -m http.server 8765 & 
cd .. && python3 scripts/preview_shots.py        # 인터랙션(분야→질문→지역 변경) 검증 + preview_*.png
python3 scripts/qa_all_pages.py                  # 94개 페이지 title/h1/description/og·JS 오류·모바일 가로 넘침 점검
```
> 이 작업 환경의 Chromium은 `LD_LIBRARY_PATH=/workspace/sysroot/usr/lib/x86_64-linux-gnu`를 함께 지정해야 실행됩니다(로컬 일반 환경에서는 불필요).

## 사용한 GenRank API 경로 전체 목록

베이스: `https://www.genrank.com/api/v2` · 모든 요청에 `Authorization: Bearer $GENRANK_API_KEY` + `language=ko` · 페이싱 2.5초(분당 24건 이하) · 429/503은 `Retry-After` 만큼 대기.

| 경로 | 파라미터 | 용도 |
|---|---|---|
| `GET /runs` | `language=ko&weeks=8` | 측정 주·실행 상태(국가 지수) |
| `GET /runs` | `language=ko&scope=regional&weeks=8` | 측정 주·실행 상태(지역 지수) |
| `GET /categories` | `language=ko&limit=1000` | 전체 카테고리 목록(622개 중 12개 선정) |
| `GET /categories/{key}/rankings` | `language=ko&limit=50` | 분야별 최신 주 순위·지난주 순위 |
| `GET /categories/{key}/history` | `language=ko&weeks=12&top=10` | 최근 12주 상위 10개 브랜드 순위 이력 |
| `GET /categories/{key}/matrix` | `language=ko&limit=15` | AI 서비스별 4주 언급/시도 매트릭스 |
| `GET /categories/{key}/citations` | `language=ko&limit=30&urls=3` | 분야 인용 도메인·대표 페이지·GenRank 자체 유형 |
| `GET /categories/{key}/questions` | `language=ko&limit=100` | 분야의 질문 목록(대표 질문 3개 선정) |
| `GET /categories/{key}/questions` | `language=ko&region_id={region_id}` | 지역별 질문(천안·아산·청주·서울 강남·종로) |
| `GET /questions/{slug}/results` | `language=ko` | 질문별 AI 6곳 원문 답변·인용 URL/도메인·지명 엔티티 |
| `GET /regions` | `language=ko` | 지역 ID·slug·측정 리프 |
| `GET /models` | `language=ko` | AI 패널 6곳과 가중치 |
| `GET /methodology` | `language=ko` | 현재·다음 방법론 버전 |
| `GET /sources` | `language=ko&limit=100` | 전체 인덱스의 출처 유형·도메인 분포(참고) |

**수집한 12개 분야(카테고리 key)**: `services-health-dental`(치과) · `services-health-dermatology`(피부과) · `services-health-orthopedics`(정형외과) · `services-health-oriental`(한의원) · `services-legal-personal-injury`(교통사고 및 손해배상 변호사) · `services-legal-realestate`(부동산 및 임대차 분쟁) · `services-professional-labor`(노무법인 및 공인노무사) · `services-financial-insurance`(보험) · `services-financial-loans`(대출 서비스) · `services-education-math`(수학학원) · `services-education-english`(영어학원) · `services-realestate-agents`(부동산 중개업소)

**지역(region slug)**: `cheonan`(천안시) · `asan`(아산시) · `cheongju`(청주시) · `seoul-gangnam`(서울 강남구) · `seoul-jongno`(서울 종로구)  
**GenRank.com 원본 페이지 규칙**: 카테고리 `https://www.genrank.com/ko-kr/c/{key}` · 질문 `https://www.genrank.com/ko-kr/q/{slug}` · 브랜드 `https://www.genrank.com/ko-kr/e/{slug}` (지역 질문 slug는 `{category}--{region}`)

## 인용 출처 분류 파이프라인 (`scripts/classify_sources.py`)

| 버킷 | 설명 | 판별 예 |
|---|---|---|
| `public` 공공·공식기관 | 정부·공공기관·협회·학회·대학병원 | `.go.kr`, `.or.kr`, `.ac.kr`, `.gov`, `.org`(학회), hira.or.kr, nhis.or.kr, kaoms.org, 세브란스·삼성서울병원 등 |
| `media` 언론·전문지 | 언론사·의료/법률 전문지·학술지 | dnews.co.kr(대한경제), legaltimes.co.kr(법률신문), medicaltimes.com, khan.co.kr, jamanetwork.com |
| `community` 커뮤니티·블로그·SNS | 블로그·카페·지식iN·티스토리·유튜브·SNS·정보성 블로그 | blog.naver.com, cafe.naver.com, kin.naver.com, *.tistory.com, youtube.com, instagram.com |
| `platform` 상업·중개 플랫폼 | 포털·지도·병원 예약·학원/부동산/보험 비교·중개 | map.naver.com, m.place.naver.com, modoodoc.com, my-doctor.io, dentstat.com, classup.io, apt25.co.kr, banksalad.com |
| `own` 자사 공식 홈페이지 | 병원·법무법인·노무법인·학원·보험사·부동산 등 당사자 사이트 | 의료기관·학원·로펌 자체 도메인, kbinsure.co.kr, hi.co.kr, yunandlee.com |
| `other` 기타·미분류 | 백과, 측정·랭킹 플랫폼 등 | genrank.com(측정·순위 인덱스), en.wikipedia.org |

- 우선순위: ① 명시적 목록(`EXPLICIT`, 상위 도메인 수동 검수) → ② 공공 TLD → ③ 커뮤니티/블로그 서브도메인·플랫폼 → ④ 플랫폼 목록/포털 → ⑤ 제목 휴리스틱(기관명 있으면 자사, ‘추천·순위·비교·총정리’ 등 정보성 제목이면 블로그, 제공자 표지면 자사) → ⑥ 업체 도메인 기본값.
- 결과는 `data/classification.json`에 도메인별 `bucket`, `reason`, `confidence`, `note`, 표본 제목과 함께 남깁니다. 신뢰도 `high`(명시 목록·TLD) / `medium`(제목 휴리스틱) / `low`(기본값)를 구분합니다. **한계**: 꼬리 도메인은 추정이며, 인용 건수는 응답 수가 아니라 URL 건수 기준입니다.

## 지표 정의
- **근거 신뢰도(공공·공식 비율)** = 인용 URL 중 `public` 비율. **상업·블로그 비율** = `community` + `platform` + `own` 합. `media`, `other`는 별도 표시.
- **신호등 판정** = 공공·공식 비율 20% 이상 **근거 충분**(`good`), 5% 이상 20% 미만 **편향 주의**(`warn`), 5% 미만 **광고·블로그 의존**(`bad`). `build_site.py`와 `web/app.js`의 `verdict()`가 같은 기준을 씁니다.
- **AI 합의도** = AI별 상위 3곳 지명 이름 집합의 평균 쌍별 자카드 유사도(0%는 겹침 없음, 100%는 완전 일치). **가장 많이 꼽은 곳** = 상위 3곳에 올린 AI 수.
- **쏠림** = 단일 도메인 점유율, 네이버 계열(`*.naver.com`) 점유율, AI별 최다 인용 도메인.
- **GenRank 순위·점수**는 GenRank.com이 공개한 값을 그대로 옮깁니다(감별기 재계산 없음). 질문 단위 수치는 표본이 작아 방향만 참고하라는 GenRank.com 안내를 따릅니다.

## AI 도구 사용 범위 (공모전 규칙에 따른 명시)
- **Pickle** (사용자의 AI 비서, Claude 계열 모델 기반): 기획·요구 정리, 수집·분류·분석·SSG 빌드 코드 작성, CSS/JS·화면 문구·디자인 초안 작성, 분류 규칙과 예외 목록 초안 작성에 사용했습니다.
- **데이터 자체는 AI가 생성하지 않았습니다.** 모든 순위·점수·원문 답변·인용 URL·도메인은 GenRank.com 공개 API v2 응답이며, 사이트의 모든 수치·표는 스냅샷 JSON에서 스크립트로 결정적으로 계산해 정적 HTML에 넣었습니다.
- **사람 검수**: 프로토타입 단계로, 최종 제출 전 문구·분류 예외·디자인 다듬기는 경태님 확인을 거칩니다.
- **오픈소스 폰트**: Pretendard (SIL Open Font License) 5굵기(400/500/600/700/800) — 빌드 시 사용 글자만 서브셋해 `site/assets/fonts/`에 포함.
- API 키는 어디에도 기록하지 않았습니다(저장소·스냅샷·HTML·JS 모두 확인).

## 출처 · 라이선스 · 면책
- 데이터 출처: **GenRank.com** (https://www.genrank.com) · API v2 · 측정 주 2026-12-20 시작 주 · 방법론 v7.2
- GenRank.com 약관(섹션 3)에 따라 출처를 밝히고 데이터를 가공·분석해 사용합니다. 이 리포트는 GenRank.com이 보증하거나 후원하지 않습니다.
- **AI 추천 결과는 품질·판매 순위가 아닙니다.** 순위·점수는 AI가 브랜드를 언급한 빈도·위치·가중치를 합산한 가시성 지표입니다.
- 인덱스 전체를 다시 배포하는 서비스가 아니며, 12개 분야·74개 질문의 분석 리포트로만 인용합니다.

## 다음 단계 (1단계 완료 후)
1. GitHub 공개 저장소 생성(@victory6451) → `site/`를 GitHub Pages로 배포(또는 Actions로 주간 스냅샷 갱신) → 공개 주소·커밋 주소 확보
2. 공모전 개발 트랙 등록·제출(배포 주소, GitHub 커밋 주소, 시연 영상 주소, 작품 이름·설명, 소개 글 최대 3개)
3. 시연 영상: 첫 화면에서 분야·지역·질문을 바꿔 가며 근거 신뢰도·합의도·원문 답변이 바뀌는 흐름 + GenRank.com 원본 링크 + `출처: GenRank.com` 노출
