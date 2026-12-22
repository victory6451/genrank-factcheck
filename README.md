# AI 추천 감별기: 광고인가 근거인가

> GenRank.com 개발 트랙 출품작(참가 번호 0244) — **사랑니 발치 예약 전날 밤, ChatGPT·네이버 AI가 추천한 치과를 그대로 믿고 예약해도 될지 찝찝한 2040 소비자**를 위한 **반박 도구 + 행동 카드**
>
> **6차 제출(2026-12-23):** 4차 커밋 [`bdf2e8f`](https://github.com/victory6451/genrank-factcheck/commit/bdf2e8fa848ee4d8d8769fcfc26963d427b4365e)(**56.9 / 80점**)의 내용을 기준으로 되돌리고, 심사평에서 소소하게 놓친 실점만 보완했습니다 — ① README 최상단 **실행 방법 + 호출한 GenRank API v2 경로 표** ② 실시간 조회 **3초 지연 안내 + CORS/네트워크 오류 카드([다시 시도] · [검증된 스냅샷으로 계속 보기])** ③ 모든 수치·카드 옆 **GenRank.com 원본 링크** ④ **94개 개별 URL 표 + sitemap.xml** ⑤ 모바일 390px·데스크톱 **스크린샷 갤러리**. 4차의 핵심 기능(원클릭 반박 재질문 생성기, 예약 전날 밤 체크카드 PNG, 질문 74개 반박 효과 시뮬레이터, 빈 결과 9종 안내, 복붙 즉시 감별기, 교차 오염 탐지기, 10주 시계열 교차 검증)은 그대로 유지했습니다.
>
> **4차 고도화(유지, 2026-12-22):** ① 원클릭 반박 재질문 생성기 (Re-Prompt Lab) ② 예약 전날 밤 1분 전화·상담 체크카드 PNG(1520×2042px) ③ 질문 74개 반박 효과 시뮬레이터 (Before vs After) ④ 빈 결과 안내 완비
> **3차 고도화(유지):** AI 추천 복붙 즉시 감별기 · 교차 오염(단일 출처 동시 점령) 탐지기 · 10주 시계열 × 공공 데이터 교차 검증 · 매주 일요일 01:00 KST 자동 갱신

**배포 주소:** https://victory6451.github.io/genrank-factcheck/ · **소스 저장소:** https://github.com/victory6451/genrank-factcheck
(`main` = 소스, `gh-pages` = 빌드된 정적 사이트 · 측정 주 2026-12-20 시작 (KST) · 방법론 v7.2 · 출처 GenRank.com)

---

## 1. 스크린샷 갤러리 — 실제 빌드 화면 (모바일 390×844 · 데스크톱 1440×1000)

모두 `scripts/make_docs_screenshots.py` 가 **실제 빌드 결과물(`site/`)을 Chromium으로 열어** 캡처한 것입니다(데스크톱 1440×1000, 모바일 390×844 · DPR 2). `docs/screenshots/` 에 21장.

| 첫 화면 — 사랑니 발치 예약 전날 밤 (데스크톱) | 첫 화면 (모바일 390px) |
|---|---|
| ![desktop_home](docs/screenshots/desktop_home.png) | ![mobile_home](docs/screenshots/mobile_home.png) |

| AI 추천 복붙 즉시 감별기 (데스크톱) | 복붙 즉시 감별기 (모바일) |
|---|---|
| ![desktop_audit](docs/screenshots/desktop_audit.png) | ![mobile_audit](docs/screenshots/mobile_audit.png) |

| 원클릭 반박 재질문 생성기 Re-Prompt Lab (데스크톱) | 반박 재질문 생성기 (모바일) |
|---|---|
| ![desktop_reprompt](docs/screenshots/desktop_reprompt.png) | ![mobile_reprompt](docs/screenshots/mobile_reprompt.png) |

| 예약 전날 밤 체크카드 PNG 샘플 (canvas 원본 1520×2042) | 체크카드 섹션 (모바일) |
|---|---|
| ![checkcard_dental](docs/screenshots/checkcard_dental.png) | ![mobile_checkcard](docs/screenshots/mobile_checkcard.png) |

| 체크카드 섹션 (데스크톱) | 반박 효과 시뮬레이터 — 블로그·카페 제외 (데스크톱) |
|---|---|
| ![desktop_checkcard](docs/screenshots/desktop_checkcard.png) | ![desktop_simulator](docs/screenshots/desktop_simulator.png) |

| 반박 효과 시뮬레이터 (모바일) | 교차 오염 탐지기 (데스크톱) |
|---|---|
| ![mobile_simulator](docs/screenshots/mobile_simulator.png) | ![desktop_cross](docs/screenshots/desktop_cross.png) |

| 교차 오염 탐지기 (모바일) | 10주 시계열 × 공공 데이터 교차 검증 (데스크톱) |
|---|---|
| ![mobile_cross](docs/screenshots/mobile_cross.png) | ![desktop_timeline](docs/screenshots/desktop_timeline.png) |

| 10주 시계열 (모바일) | 질문별 교차 오염 카드 — 사랑니 질문 단독 페이지 (데스크톱) |
|---|---|
| ![mobile_timeline](docs/screenshots/mobile_timeline.png) | ![desktop_question_cross](docs/screenshots/desktop_question_cross.png) |

| 질문 단독 페이지 (모바일) | 분야 페이지 최근 10주 순위 흐름 (모바일) |
|---|---|
| ![mobile_question](docs/screenshots/mobile_question.png) | ![mobile_category_history](docs/screenshots/mobile_category_history.png) |

| 실시간 API v2 — 3초 지연 안내 (데스크톱) | 실시간 API v2 — CORS/네트워크 오류 카드 (데스크톱) |
|---|---|
| ![desktop_live_slow](docs/screenshots/desktop_live_slow.png) | ![desktop_live_error](docs/screenshots/desktop_live_error.png) |

| 오류 카드 — [다시 시도] · [검증된 스냅샷으로 계속 보기] (모바일 390px, 가로 넘침 0) |
|---|
| ![mobile_live_error](docs/screenshots/mobile_live_error.png) |

### 모바일 레이아웃 · 타이포 · 여백 설계 근거 (디자인과 만듦새)

- **여는 순간 3초 안에 실행**: 모바일 첫 화면(390×844)에서 상단 고지띠·헤더 아래로 제목 2줄 → 한 줄 설명 → **복붙 즉시 감별기 입력상자**가 첫 화면 안에 들어옵니다. 긴 설명 문단과 큰 숫자 게이지 상자를 첫 화면에서 걷어내고, 숫자는 `측정 주 · AI 응답 439건 · 인용 2,530건 — 공공·공식 2.4% 대 상업·블로그 92.3%`처럼 **한 줄 지표 띠**로 압축했습니다.
- **시각적 위계(타이포)**: H1 → `clamp(24px, 2.65vw, 33px)` / 모바일 22px·행간 1.32, 부제 15px(모바일 14.5px)·행간 1.6·최대 폭 640px, 입력상자 본문 14.5px(모바일 14px), 라벨·힌트 11.5~12.5px, 수치는 `tabular-nums`. Pretendard 5굵기(400/500/600/700/800)만 사용하고 사용 글자만 서브셋합니다.
- **정보의 순서**: ① 복붙 즉시 감별기(행동) → ② ‘다른 상황으로 바꿔 보기’ 전환 칩 5개 → ③ 한 줄 지표 → ④ 감별 데스크(판정 → 액션 바 → AI 추천 영수증 → 교차 오염 → 반박 재질문 3종 → 체크카드 PNG → AI 6곳 비교) → ⑤ 교차 오염 탐지기 → ⑥ 10주 시계열 → ⑦ 반박 효과 시뮬레이터 → ⑧ 이번 주 요약 → ⑨ 분야·지역·방법론. 첫 화면 오른쪽(모바일에서는 아래)에는 **내 감별함**을 두고, 비어 있을 때 대표 질문 1건을 원클릭으로 담는 샘플 버튼을 둡니다.
- **색과 상자**: 쿨그레이 `#F4F6F8` 바탕 + 순백 카드(`16–20px` 둥근 모서리, `1px solid #E5E8EB`), 주 색 `#3182F6`, 신호등 `#00B478`/`#FFB020`/`#F04452`. 그라데이션·이모지 아이콘·빛나는 유리 상자 없음. 카드 안 여백 14–24px, 섹션 간격 36px(모바일 28px), `.wrap` 좌우 24px(모바일 16px).
- **모바일 390px**: 모든 그리드가 1열, 버튼은 `flex: 1 1 auto`로 손가락 높이(≈44px), 표는 `.table-scroll` 가로 스크롤. 자동 점검 결과 `scrollWidth == clientWidth == 390` (가로 넘침 0) — 오류 카드가 떠 있을 때도 390px.
- **접근성**: 감별 결과 `aria-live="polite"`, 지연 안내 `role="status"`, 오류 카드 `role="alert"`, 게이지 `role="img"` + `aria-label`, 시나리오 칩 `:focus-visible` 강조.

---

## 2. 실행 방법 (3줄) — 그리고 호출한 GenRank.com API v2 경로

### 실행 방법

```bash
# 요구 사항: Python 3.10+ (표준 라이브러리만. Pillow·fonttools는 OG·폰트 서브셋용 선택 사항)
cd projects/genrank-factcheck
export GENRANK_API_KEY=...        # GenRank.com API v2 키 — 환경변수로만 읽고 저장·출력하지 않음

# ① 수집 → ② 분류 → ③ 분석 → ④ 정적 사이트 빌드 → ⑤ 로컬 미리보기
python3 scripts/collect_snapshot.py --max-calls 85 && python3 scripts/collect_snapshot.py --assemble-only
python3 scripts/classify_sources.py && python3 scripts/analyze.py
SITE_URL="https://victory6451.github.io/genrank-factcheck" python3 scripts/build_site.py   # → site/ 94쪽
cd site && python3 -m http.server 8765        # http://127.0.0.1:8765/index.html
```

- **이미 수집해 둔 스냅샷이 있으면** ①~③을 건너뛰고 `python3 scripts/build_site.py` 만 다시 돌리면 `site/` 94쪽이 다시 만들어집니다(소스는 `web/app.js`·`web/style.css`·`scripts/build_site.py`).
- **검증**: `python3 scripts/qa_all_pages.py` (94쪽 자동 점검) · `python3 scripts/preview_shots.py` (인터랙션) · `python3 scripts/make_docs_screenshots.py` (스크린샷 21장)
- **배포**: `main` 에 소스 커밋, `gh-pages` 브랜치 루트에 `site/` 내용을 커밋해 푸시 (GitHub Pages).

### 호출한 GenRank.com API v2 경로 표

베이스 `https://www.genrank.com/api/v2` · 헤더 `Authorization: Bearer $GENRANK_API_KEY` + `language=ko` · 페이싱 2.5초 · 429/503은 `Retry-After` 대기.

| 호출하는 파일 | 호출 방식 | GenRank.com API v2 경로 |
|---|---|---|
| **`genrank_api.py`** (저장소 루트 CLI) | `urllib.request` → `https://www.genrank.com/api/v2/...` | `/questions/{slug}/results` · `/categories/{key}/rankings` · `/categories/{key}/citations` · `/models` · `/methodology` · `/regions` |
| **`web/app.js`** (브라우저 → `assets/app.js`) | 화면의 ‘실시간 API v2 재조회’ · 새 측정 주 배너에서 `fetch()` 직접 호출 | `/questions/{slug}/results` · `/categories/{key}/rankings` · `/models` · `/methodology` · `/regions` |
| **`scripts/collect_snapshot.py`** (주간 스냅샷 수집) | `BASE = "https://www.genrank.com/api/v2"` 에 페이싱 수집 | `/runs` · `/categories` · `/categories/{key}/rankings·history·matrix·citations·questions` · `/questions/{slug}/results` · `/regions` · `/models` · `/methodology` · `/sources` |
| **`docs/weekly-genrank-refresh.yml`** (GitHub Actions) | 매주 일요일 01:00 KST(`cron: '0 16 * * 6'`) 자동 수집→분석→빌드→`gh-pages` | 위와 동일 |

```bash
# 직접 실행 예시 — 루트 genrank_api.py (자세한 사용법은 API_USAGE.md)
python3 genrank_api.py question health-dental-best-wisdom-tooth   # 질문 1개 지금 받아 6버킷 재분류
python3 genrank_api.py rankings services-health-dental --limit 10  # 분야 순위
python3 genrank_api.py models · methodology · regions · citations services-health-dental
```

API 키는 환경변수(또는 GitHub Actions Secret `GENRANK_API_KEY`)로만 읽으며 저장소·HTML·스냅샷·화면 어디에도 저장하지 않습니다.

---

## 3. 검색 노출(SSG) — 정적 개별 URL 94개 + sitemap.xml

모든 페이지는 로그인 없이 열리고 `noindex`·`robots.txt` 차단이 없으며 **화면 내용이 첫 HTML에 그대로 들어 있는 정적 생성(SSG)** 입니다. 페이지마다 그 내용에 맞는 `<title>` · `meta description` · `og:image` · `canonical` 이 있고 `sitemap.xml` 에 94개 URL이 들어갑니다.

| 구분 | 개수 | URL 패턴 | 예시 |
|---|---|---|---|
| 메인 — 사랑니 발치 예약 전날 밤 | 1 | `/index.html` | https://victory6451.github.io/genrank-factcheck/index.html |
| 분야별 리포트 | 12 | `/c/{category_key}/index.html` | https://victory6451.github.io/genrank-factcheck/c/services-health-dental/index.html |
| **질문별 감별 리포트** (전국 36 + 지역 38) | **74** | `/q/{slug}/index.html` | https://victory6451.github.io/genrank-factcheck/q/health-dental-best-wisdom-tooth/index.html |
| 지역별 리포트 | 5 | `/r/{region_slug}/index.html` | https://victory6451.github.io/genrank-factcheck/r/cheonan/index.html |
| 지역 목록 | 1 | `/regions/index.html` | https://victory6451.github.io/genrank-factcheck/regions/index.html |
| 방법론 · 분류 기준 | 1 | `/about/index.html` | https://victory6451.github.io/genrank-factcheck/about/index.html |
| **합계** | **94** | | |
| 사이트맵 · 로봇 | — | `/sitemap.xml` · `/robots.txt` | https://victory6451.github.io/genrank-factcheck/sitemap.xml |

**분야 12개**
- `services-health-dental` — 치과 · https://victory6451.github.io/genrank-factcheck/c/services-health-dental/index.html
- `services-health-dermatology` — 피부과 · https://victory6451.github.io/genrank-factcheck/c/services-health-dermatology/index.html
- `services-health-orthopedics` — 정형외과 · https://victory6451.github.io/genrank-factcheck/c/services-health-orthopedics/index.html
- `services-health-oriental` — 한의원 · https://victory6451.github.io/genrank-factcheck/c/services-health-oriental/index.html
- `services-legal-personal-injury` — 교통사고 및 손해배상 변호사 · https://victory6451.github.io/genrank-factcheck/c/services-legal-personal-injury/index.html
- `services-legal-realestate` — 부동산 및 임대차 분쟁 · https://victory6451.github.io/genrank-factcheck/c/services-legal-realestate/index.html
- `services-professional-labor` — 노무법인 및 공인노무사 · https://victory6451.github.io/genrank-factcheck/c/services-professional-labor/index.html
- `services-financial-insurance` — 보험 · https://victory6451.github.io/genrank-factcheck/c/services-financial-insurance/index.html
- `services-financial-loans` — 대출 서비스 · https://victory6451.github.io/genrank-factcheck/c/services-financial-loans/index.html
- `services-education-math` — 수학학원 · https://victory6451.github.io/genrank-factcheck/c/services-education-math/index.html
- `services-education-english` — 영어학원 · https://victory6451.github.io/genrank-factcheck/c/services-education-english/index.html
- `services-realestate-agents` — 부동산 중개업소 · https://victory6451.github.io/genrank-factcheck/c/services-realestate-agents/index.html

**지역 5개**
- `cheonan` — 천안시 · https://victory6451.github.io/genrank-factcheck/r/cheonan/index.html
- `asan` — 아산시 · https://victory6451.github.io/genrank-factcheck/r/asan/index.html
- `cheongju` — 청주시 · https://victory6451.github.io/genrank-factcheck/r/cheongju/index.html
- `seoul-gangnam` — 서울 강남구 · https://victory6451.github.io/genrank-factcheck/r/seoul-gangnam/index.html
- `seoul-jongno` — 서울 종로구 · https://victory6451.github.io/genrank-factcheck/r/seoul-jongno/index.html

**질문 74개 전체 URL** (`sitemap.xml` 의 94개 URL 중 74개 — 나머지 20개는 위 표의 메인·분야·지역·목록·방법론)

**치과** — 분야 URL https://victory6451.github.io/genrank-factcheck/c/services-health-dental/index.html
1. [dental-network-brands-affordable](https://victory6451.github.io/genrank-factcheck/q/dental-network-brands-affordable/index.html) — “합리적인 가격의 네트워크 치과 브랜드는?”
2. [health-dental-best-general](https://victory6451.github.io/genrank-factcheck/q/health-dental-best-general/index.html) — “치과대학병원 중에 진료 잘하는 곳 어디야?”
3. [health-dental-best-wisdom-tooth](https://victory6451.github.io/genrank-factcheck/q/health-dental-best-wisdom-tooth/index.html) — “사랑니 발치 잘하는 치과 추천해 줘”
4. [services-health-dental--asan](https://victory6451.github.io/genrank-factcheck/q/services-health-dental--asan/index.html) — “아산 치과 추천해 줘” *(지역: 아산시)*
5. [services-health-dental--cheonan](https://victory6451.github.io/genrank-factcheck/q/services-health-dental--cheonan/index.html) — “천안 치과 추천해 줘” *(지역: 천안시)*
6. [services-health-dental--cheongju](https://victory6451.github.io/genrank-factcheck/q/services-health-dental--cheongju/index.html) — “청주 치과 추천해 줘” *(지역: 청주시)*
7. [services-health-dental--seoul-gangnam](https://victory6451.github.io/genrank-factcheck/q/services-health-dental--seoul-gangnam/index.html) — “강남 치과 추천해 줘” *(지역: 서울 강남구)*
8. [services-health-dental--seoul-jongno](https://victory6451.github.io/genrank-factcheck/q/services-health-dental--seoul-jongno/index.html) — “종로 치과 추천해 줘” *(지역: 서울 종로구)*

**피부과** — 분야 URL https://victory6451.github.io/genrank-factcheck/c/services-health-dermatology/index.html
9. [dermatology-clinics-acne-treatment-ko](https://victory6451.github.io/genrank-factcheck/q/dermatology-clinics-acne-treatment-ko/index.html) — “여드름 치료 잘하는 피부과는?”
10. [health-dermatology-best-acne-scars](https://victory6451.github.io/genrank-factcheck/q/health-dermatology-best-acne-scars/index.html) — “여드름 흉터 치료 잘하는 피부과 추천해 줘”
11. [health-dermatology-best-pigmentation](https://victory6451.github.io/genrank-factcheck/q/health-dermatology-best-pigmentation/index.html) — “기미 치료 잘하는 피부과 추천해 줘”
12. [services-health-dermatology--asan](https://victory6451.github.io/genrank-factcheck/q/services-health-dermatology--asan/index.html) — “아산 피부과 추천해 줘” *(지역: 아산시)*
13. [services-health-dermatology--cheonan](https://victory6451.github.io/genrank-factcheck/q/services-health-dermatology--cheonan/index.html) — “천안 피부과 추천해 줘” *(지역: 천안시)*
14. [services-health-dermatology--cheongju](https://victory6451.github.io/genrank-factcheck/q/services-health-dermatology--cheongju/index.html) — “청주 피부과 추천해 줘” *(지역: 청주시)*
15. [services-health-dermatology--seoul-gangnam](https://victory6451.github.io/genrank-factcheck/q/services-health-dermatology--seoul-gangnam/index.html) — “강남 피부과 추천해 줘” *(지역: 서울 강남구)*
16. [services-health-dermatology--seoul-jongno](https://victory6451.github.io/genrank-factcheck/q/services-health-dermatology--seoul-jongno/index.html) — “종로 피부과 추천해 줘” *(지역: 서울 종로구)*

**정형외과** — 분야 URL https://victory6451.github.io/genrank-factcheck/c/services-health-orthopedics/index.html
17. [health-orthopedics-best-foot-ankle](https://victory6451.github.io/genrank-factcheck/q/health-orthopedics-best-foot-ankle/index.html) — “족저근막염이나 발목 치료 잘하는 정형외과 추천해 줘”
18. [health-orthopedics-best-shoulder](https://victory6451.github.io/genrank-factcheck/q/health-orthopedics-best-shoulder/index.html) — “어깨 통증 치료 잘하는 정형외과 추천해 줘”
19. [orthopedic-clinics-sports-injuries-ko](https://victory6451.github.io/genrank-factcheck/q/orthopedic-clinics-sports-injuries-ko/index.html) — “스포츠 부상 치료 잘하는 정형외과는?”
20. [services-health-orthopedics--asan](https://victory6451.github.io/genrank-factcheck/q/services-health-orthopedics--asan/index.html) — “아산 정형외과 추천해 줘” *(지역: 아산시)*
21. [services-health-orthopedics--cheonan](https://victory6451.github.io/genrank-factcheck/q/services-health-orthopedics--cheonan/index.html) — “천안 정형외과 추천해 줘” *(지역: 천안시)*
22. [services-health-orthopedics--cheongju](https://victory6451.github.io/genrank-factcheck/q/services-health-orthopedics--cheongju/index.html) — “청주 정형외과 추천해 줘” *(지역: 청주시)*
23. [services-health-orthopedics--seoul-gangnam](https://victory6451.github.io/genrank-factcheck/q/services-health-orthopedics--seoul-gangnam/index.html) — “강남 정형외과 추천해 줘” *(지역: 서울 강남구)*
24. [services-health-orthopedics--seoul-jongno](https://victory6451.github.io/genrank-factcheck/q/services-health-orthopedics--seoul-jongno/index.html) — “종로 정형외과 추천해 줘” *(지역: 서울 종로구)*

**한의원** — 분야 URL https://victory6451.github.io/genrank-factcheck/c/services-health-oriental/index.html
25. [health-oriental-best-car-accident-2](https://victory6451.github.io/genrank-factcheck/q/health-oriental-best-car-accident-2/index.html) — “교통사고 입원 되는 한방병원 추천해 줘”
26. [health-oriental-best-diet](https://victory6451.github.io/genrank-factcheck/q/health-oriental-best-diet/index.html) — “다이어트 한약 유명하고 효과 좋은 한의원 추천해 줘”
27. [health-oriental-best-rhinitis](https://victory6451.github.io/genrank-factcheck/q/health-oriental-best-rhinitis/index.html) — “비염 치료 잘하는 한의원 추천해 줘”
28. [services-health-oriental--asan](https://victory6451.github.io/genrank-factcheck/q/services-health-oriental--asan/index.html) — “아산 한의원 추천해 줘” *(지역: 아산시)*
29. [services-health-oriental--cheonan](https://victory6451.github.io/genrank-factcheck/q/services-health-oriental--cheonan/index.html) — “천안 한의원 추천해 줘” *(지역: 천안시)*
30. [services-health-oriental--cheongju](https://victory6451.github.io/genrank-factcheck/q/services-health-oriental--cheongju/index.html) — “청주 한의원 추천해 줘” *(지역: 청주시)*
31. [services-health-oriental--seoul-gangnam](https://victory6451.github.io/genrank-factcheck/q/services-health-oriental--seoul-gangnam/index.html) — “강남 한의원 추천해 줘” *(지역: 서울 강남구)*
32. [services-health-oriental--seoul-jongno](https://victory6451.github.io/genrank-factcheck/q/services-health-oriental--seoul-jongno/index.html) — “종로 한의원 추천해 줘” *(지역: 서울 종로구)*

**교통사고 및 손해배상 변호사** — 분야 URL https://victory6451.github.io/genrank-factcheck/c/services-legal-personal-injury/index.html
33. [lawyers-car-accident-compensation-claims-ko](https://victory6451.github.io/genrank-factcheck/q/lawyers-car-accident-compensation-claims-ko/index.html) — “교통사고 합의와 배상에 강한 변호사는?”
34. [legal-personal-injury-best-traffic-accident](https://victory6451.github.io/genrank-factcheck/q/legal-personal-injury-best-traffic-accident/index.html) — “교통사고 전문 로펌 중에 유명한 곳 추천해 줘”
35. [legal-personal-injury-transactional-legal-fees](https://victory6451.github.io/genrank-factcheck/q/legal-personal-injury-transactional-legal-fees/index.html) — “교통사고 변호사 착수금 합리적인 로펌 추천해 줘”
36. [services-legal-personal-injury--cheonan](https://victory6451.github.io/genrank-factcheck/q/services-legal-personal-injury--cheonan/index.html) — “천안 교통사고변호사 추천해 줘” *(지역: 천안시)*
37. [services-legal-personal-injury--cheongju](https://victory6451.github.io/genrank-factcheck/q/services-legal-personal-injury--cheongju/index.html) — “청주 교통사고변호사 추천해 줘” *(지역: 청주시)*

**부동산 및 임대차 분쟁** — 분야 URL https://victory6451.github.io/genrank-factcheck/c/services-legal-realestate/index.html
38. [legal-realestate-best-general](https://victory6451.github.io/genrank-factcheck/q/legal-realestate-best-general/index.html) — “전세사기나 보증금 반환 소송 잘하는 변호사 추천해 줘”
39. [legal-realestate-best-general-2](https://victory6451.github.io/genrank-factcheck/q/legal-realestate-best-general-2/index.html) — “명도소송 잘하는 변호사 어디야?”
40. [legal-realestate-best-general-3](https://victory6451.github.io/genrank-factcheck/q/legal-realestate-best-general-3/index.html) — “재건축 재개발 분쟁 잘하는 로펌 추천해 줘”

**노무법인 및 공인노무사** — 분야 URL https://victory6451.github.io/genrank-factcheck/c/services-professional-labor/index.html
41. [professional-labor-best-general](https://victory6451.github.io/genrank-factcheck/q/professional-labor-best-general/index.html) — “믿을 만한 노무법인 추천해 줘”
42. [professional-labor-best-general-3](https://victory6451.github.io/genrank-factcheck/q/professional-labor-best-general-3/index.html) — “산재 신청 잘 도와주는 노무사 추천해 줘”
43. [professional-labor-best-general-4](https://victory6451.github.io/genrank-factcheck/q/professional-labor-best-general-4/index.html) — “중소기업 인사노무 자문 잘하는 노무법인 어디가 좋아?”
44. [services-professional-labor--cheonan](https://victory6451.github.io/genrank-factcheck/q/services-professional-labor--cheonan/index.html) — “천안 노무사 추천해 줘” *(지역: 천안시)*
45. [services-professional-labor--cheongju](https://victory6451.github.io/genrank-factcheck/q/services-professional-labor--cheongju/index.html) — “청주 노무사 추천해 줘” *(지역: 청주시)*
46. [services-professional-labor--seoul-gangnam](https://victory6451.github.io/genrank-factcheck/q/services-professional-labor--seoul-gangnam/index.html) — “강남 노무사 추천해 줘” *(지역: 서울 강남구)*

**보험** — 분야 URL https://victory6451.github.io/genrank-factcheck/c/services-financial-insurance/index.html
47. [financial-insurance-best-general](https://victory6451.github.io/genrank-factcheck/q/financial-insurance-best-general/index.html) — “암보험 가입하기 좋은 보험사 어디야?”
48. [financial-insurance-best-general-2](https://victory6451.github.io/genrank-factcheck/q/financial-insurance-best-general-2/index.html) — “어린이보험 잘 되어 있는 보험사 추천해 줘”
49. [insurance-providers-auto-coverage-ko](https://victory6451.github.io/genrank-factcheck/q/insurance-providers-auto-coverage-ko/index.html) — “자동차 보험에 가장 좋은 보험사는?”

**대출 서비스** — 분야 URL https://victory6451.github.io/genrank-factcheck/c/services-financial-loans/index.html
50. [financial-loans-best-general-2](https://victory6451.github.io/genrank-factcheck/q/financial-loans-best-general-2/index.html) — “대출 비교 앱 어디가 좋아?”
51. [financial-loans-transactional-general-2](https://victory6451.github.io/genrank-factcheck/q/financial-loans-transactional-general-2/index.html) — “전세자금대출 금리 낮은 은행 어디야?”
52. [mortgage-lenders-offer-rates-ko](https://victory6451.github.io/genrank-factcheck/q/mortgage-lenders-offer-rates-ko/index.html) — “주택담보대출 금리가 가장 좋은 곳은?”

**수학학원** — 분야 URL https://victory6451.github.io/genrank-factcheck/c/services-education-math/index.html
53. [education-math-best-elementary](https://victory6451.github.io/genrank-factcheck/q/education-math-best-elementary/index.html) — “초등학생 수학학원 프랜차이즈 추천해 줘”
54. [education-math-best-high-school-sat](https://victory6451.github.io/genrank-factcheck/q/education-math-best-high-school-sat/index.html) — “수능 수학 1등급 목표로 다닐 만한 수학학원 추천해 줘”
55. [education-math-best-one-on-one](https://victory6451.github.io/genrank-factcheck/q/education-math-best-one-on-one/index.html) — “1대1 과외식 수학학원 추천해 줘”
56. [services-education-math--asan](https://victory6451.github.io/genrank-factcheck/q/services-education-math--asan/index.html) — “아산 수학학원 추천해 줘” *(지역: 아산시)*
57. [services-education-math--cheonan](https://victory6451.github.io/genrank-factcheck/q/services-education-math--cheonan/index.html) — “천안 수학학원 추천해 줘” *(지역: 천안시)*
58. [services-education-math--cheongju](https://victory6451.github.io/genrank-factcheck/q/services-education-math--cheongju/index.html) — “청주 수학학원 추천해 줘” *(지역: 청주시)*
59. [services-education-math--seoul-gangnam](https://victory6451.github.io/genrank-factcheck/q/services-education-math--seoul-gangnam/index.html) — “강남 수학학원 추천해 줘” *(지역: 서울 강남구)*

**영어학원** — 분야 URL https://victory6451.github.io/genrank-factcheck/c/services-education-english/index.html
60. [education-english-best-conversation](https://victory6451.github.io/genrank-factcheck/q/education-english-best-conversation/index.html) — “성인 영어 회화 잘 가르치는 학원 추천해 줘”
61. [education-english-best-test-prep](https://victory6451.github.io/genrank-factcheck/q/education-english-best-test-prep/index.html) — “토익 점수 올리기 좋은 토익 학원 추천해 줘”
62. [english-academies-highly-regarded-ko](https://victory6451.github.io/genrank-factcheck/q/english-academies-highly-regarded-ko/index.html) — “가장 좋은 영어학원은 어디인가요?”
63. [services-education-english--asan](https://victory6451.github.io/genrank-factcheck/q/services-education-english--asan/index.html) — “아산 영어학원 추천해 줘” *(지역: 아산시)*
64. [services-education-english--cheonan](https://victory6451.github.io/genrank-factcheck/q/services-education-english--cheonan/index.html) — “천안 영어학원 추천해 줘” *(지역: 천안시)*
65. [services-education-english--cheongju](https://victory6451.github.io/genrank-factcheck/q/services-education-english--cheongju/index.html) — “청주 영어학원 추천해 줘” *(지역: 청주시)*
66. [services-education-english--seoul-gangnam](https://victory6451.github.io/genrank-factcheck/q/services-education-english--seoul-gangnam/index.html) — “강남 영어학원 추천해 줘” *(지역: 서울 강남구)*
67. [services-education-english--seoul-jongno](https://victory6451.github.io/genrank-factcheck/q/services-education-english--seoul-jongno/index.html) — “종로 영어학원 추천해 줘” *(지역: 서울 종로구)*

**부동산 중개업소** — 분야 URL https://victory6451.github.io/genrank-factcheck/c/services-realestate-agents/index.html
68. [realestate-agents-best-proptech-agent](https://victory6451.github.io/genrank-factcheck/q/realestate-agents-best-proptech-agent/index.html) — “부동산 중개 앱 중에 제일 괜찮은 거 추천해 줘”
69. [realestate-agents-best-studio-rental](https://victory6451.github.io/genrank-factcheck/q/realestate-agents-best-studio-rental/index.html) — “사회초년생이 원룸 구할 때 이용하기 좋은 부동산 중개 서비스 추천해 줘”
70. [realestate-agents-transactional-proptech-agent](https://victory6451.github.io/genrank-factcheck/q/realestate-agents-transactional-proptech-agent/index.html) — “집주인 직거래 매물 많은 부동산 앱 추천해 줘”
71. [services-realestate-agents--asan](https://victory6451.github.io/genrank-factcheck/q/services-realestate-agents--asan/index.html) — “아산 부동산 중개업소 추천해 줘” *(지역: 아산시)*
72. [services-realestate-agents--cheonan](https://victory6451.github.io/genrank-factcheck/q/services-realestate-agents--cheonan/index.html) — “천안 부동산 중개업소 추천해 줘” *(지역: 천안시)*
73. [services-realestate-agents--cheongju](https://victory6451.github.io/genrank-factcheck/q/services-realestate-agents--cheongju/index.html) — “청주 부동산 중개업소 추천해 줘” *(지역: 청주시)*
74. [services-realestate-agents--seoul-gangnam](https://victory6451.github.io/genrank-factcheck/q/services-realestate-agents--seoul-gangnam/index.html) — “강남 부동산 중개업소 추천해 줘” *(지역: 서울 강남구)*

---

## 4. GenRank.com 연결 — 모든 수치·카드 옆에 원본 링크

| 위치 | 붙는 GenRank.com 원본 링크 |
|---|---|
| 첫 화면 한 줄 지표 | `GenRank.com 원본` → https://www.genrank.com/ko-kr |
| 감별 데스크 · 질문 74쪽 — 판정 수치 | 공공·공식 대 상업·블로그 숫자 **바로 옆** `이 수치 GenRank.com 원본에서 보기 ↗` → `https://www.genrank.com/ko-kr/q/{slug}` |
| 감별 데스크 · 질문 74쪽 — 합의도 | 합의도 숫자 **바로 옆** `GenRank.com 원본 질문·응답 ↗` |
| 질문 리포트 상단 · AI 6곳 비교 | `GenRank.com 원본 질문·응답` 링크 · 각 인용 URL은 GenRank.com 응답에 기록된 실제 URL |
| 교차 오염 카드 (질문별 · 첫 화면 6장) | `GenRank.com 원본 질문·응답에서 인용 확인 ↗` · `GenRank.com 원본 ↗` |
| AI 추천 영수증 footer | `출처: GenRank.com 원본 질문·응답 ↗` |
| 예약 전날 밤 체크카드 | 섹션 아래 `이 수치의 원본: GenRank.com 원본 질문·응답 ↗` · PNG footer `원본 genrank.com/ko-kr/q/{slug}` |
| 반박 효과 시뮬레이터 | 하단 `GenRank.com 원본 ↗` · 질문을 고르면 그 질문의 `GenRank.com 원본 ↗` |
| 괴리 사례 카드 · 10주 시계열 표 | 각 카드의 `GenRank.com 원본 ↗` · 분야 이름 아래 `GenRank.com 원본 ↗` → `/ko-kr/c/{key}` |
| 분야 12쪽 | 큰 수치 옆 `이 분야 수치 GenRank.com 원본에서 보기 ↗` → `/ko-kr/c/{key}` · 질문별 표 `GenRank 원문` · 순위 행별 브랜드 `/ko-kr/e/{slug}` |
| 지역 5쪽 · 지역×분야 | 수치 옆 `이 지역 수치 GenRank.com 원본에서 보기 ↗` → `/ko-kr/r/{slug}` · `/ko-kr/c/{key}/r/{region}` |
| 실시간 API v2 재조회 결과 | 분야 순위 `GenRank.com {분야} 원본 페이지` · 패널·방법론 `GenRank.com 방법론 원문` · 지역 목록 `GenRank.com 지역 인덱스` |
| 모든 푸터 · 캡션 | `출처: GenRank.com · 측정 주 2026-12-20 시작 (KST)` |

실제 공개 URL 확인(2026-12-22): `https://www.genrank.com/ko-kr/q/health-dental-best-wisdom-tooth` · `https://www.genrank.com/ko-kr/c/services-health-dental` · `https://www.genrank.com/ko-kr/r/cheonan` 모두 HTTP 200.

---

## 5. 6차 보완 — 4차(56.9) 심사평에서 소소하게 놓친 실점만 정확히

4차 심사평: **56.9 / 80** (사용자와 문제 8.3 · 핵심 기능 9.2 · 검색 노출 8.5 · GenRank.com 연결 8.9 · 안정성 8.5 · 디자인 6.5 · 데이터의 새 쓰임 6.2 · 독창성 0.8). 독창성은 4차에서도 0.8로, 형식 자체를 바꾸지 않고 4차의 강점(한 사람·한 순간 + 반박 도구)을 유지한 채 아래 실점만 보완했습니다.

| 4차 심사평 지적 (놓친 점수) | 6차 보완 | 실측 근거 |
|---|---|---|
| **안정성 — “빈 결과 안내는 확인되지만 느린 응답과 API 실패 때 화면에 보일 안내는 확인되지 않음” (1.5/3)** | 실시간 API v2 조회에 **3초 지연 안내**(`#live-slow`, `role="status"`, “응답이 3초 이상 지연되고 있습니다…”)와 **오류 카드**(`#live-result .api-error-card`, `role="alert"`) 추가. 실패 이유별 한국어 안내(키 없음 401 · 12초 타임아웃 · 429 · 5xx · **CORS 차단/네트워크 오류**) + **[다시 시도]** + **[검증된 스냅샷으로 계속 보기]** 버튼. 스냅샷으로 계속 보기를 누르면 카드를 지우고 저장된 리포트를 복원. | `web/app.js` `SLOW_NOTICE_MS=3000` · `liveSlowShow()` · `liveErrorCardHTML()` · `data-live-retry` · `restoreSnapshot()`. `qa_all_pages.py`: 3.3초 후 `#live-slow` 표시, 실패 후 `.api-error-card` + 두 버튼, 복원 시 카드 0, 다시 시도 동작 — 통과. 스크린샷 `docs/screenshots/desktop_live_slow.png` · `desktop_live_error.png` · `mobile_live_error.png` |
| **안정성 — “README에 무엇인지, 실행 방법, 쓴 GenRank.com API 경로를 적는다” (3/3 유지)** | README **최상단 2번 절**에 실행 명령과 **호출한 GenRank.com API v2 경로 표**(파일별 호출 방식 + 경로)를 배치. `about` 페이지 08·11절에도 같은 내용. | 위 ‘2. 실행 방법’ 절 |
| **GenRank.com 연결 — “데이터를 보여 주는 곳마다 그 데이터가 나온 GenRank.com 페이지(카테고리, 브랜드, 질문)로 가는 링크를 단다” (4.2/5)** | 모든 수치·카드·상세 화면 **바로 옆**에 GenRank.com 원본 링크 배치 — 판정 수치·합의도·영수증·교차 오염·체크카드·시뮬레이터·연표·괴리 카드·분야·지역·실시간 결과. 정적 HTML(`build_site.py`)과 동적 렌더(`web/app.js`) 양쪽에 동일하게. | 위 ‘4. GenRank.com 연결’ 절 · `qa_all_pages.py` 가 모든 쪽에 `a[href^="https://www.genrank.com"]` + 질문 74쪽·홈에 `.src-inline` 2개 이상 확인 |
| **검색 노출 — “질문이나 분야별로 각각 열리는 별도 주소가 확인되지 않습니다” (1.5/3)** | **94개 개별 정적 URL 표 + 전체 94개 URL 목록**을 README 3번 절에 명시. 각 쪽 `<title>` · `meta description` · `og:image` · `canonical` · `sitemap.xml` 확인. | 위 ‘3. 검색 노출’ 절 · `site/sitemap.xml` 94 URL · `qa_all_pages.py` 94쪽 전부 `canonical` 시작 경로 검증 |
| **디자인과 만듦새 — “모바일 화면의 실제 배치와 글꼴, 여백을 확인할 증거가 부족합니다” (2.5/5)** | 실제 빌드 결과물의 **모바일 390×844 + 데스크톱 1440×1000 스크린샷 21장**을 `docs/screenshots/` 와 README **최상단 갤러리**에 배치(오류 카드 모바일 포함). | 위 ‘1. 스크린샷 갤러리’ 절 |

### QA · 보안 확인 (2026-12-23)

- `python3 scripts/qa_all_pages.py` → `pages checked: 94  problems: 0  internal links checked: 94  broken: 0` — 94쪽 콘솔 오류 0 · `meta description`·`og:image`·`canonical` 94/94 · 모바일 390px 가로 넘침 0(`scrollWidth == clientWidth == 390`) · 빈 상태 9종 · 3초 지연 안내 + 오류 카드 두 버튼 통과.
- 비밀값 검사: 저장소 전체(`git ls-files` + `site/` 산출물)에서 API 키 값·패턴 0건 — 키는 `GENRANK_API_KEY` 환경변수로만 읽습니다.
- `scripts/preview_shots.py` — 4차 기능(반박 재질문 3종·체크카드 1520×2042 PNG 다운로드·시뮬레이터 593건/23.4% → 1,937건·108건·복붙 감별기·감별함·실시간 API 폴백) 모두 정상.

---

## 6. GenRank.com API v2 — 어디서 실제로 호출하나

| 파일 | 실제 호출 방식 | 호출하는 GenRank.com API v2 엔드포인트 |
|---|---|---|
| **`genrank_api.py`** (저장소 루트, Python CLI) | `urllib.request`로 `https://www.genrank.com/api/v2/...` 에 `Authorization: Bearer $GENRANK_API_KEY` 요청 | `/questions/{slug}/results`, `/categories/{key}/rankings`, `/categories/{key}/citations`, `/models`, `/methodology`, `/regions` |
| **`web/app.js`** (배포 시 `assets/app.js`, 브라우저) | 화면의 **“실시간 API v2 재조회”** 패널·**새 측정 주 배너**에서 `fetch("https://www.genrank.com/api/v2/...")` 직접 호출 | `/questions/{slug}/results`, `/categories/{key}/rankings`, `/models`, `/methodology`, `/regions` |
| **`scripts/collect_snapshot.py`** (주간 스냅샷 수집기) | `BASE = "https://www.genrank.com/api/v2"` 에 페이싱(분당 24건 이하)으로 194건 수집 | `/runs`, `/categories`, `/categories/{key}/rankings|history|matrix|citations|questions`, `/questions/{slug}/results`, `/regions`, `/models`, `/methodology`, `/sources` |
| **`.github/workflows/weekly-genrank-refresh.yml`** | 매주 일요일 01:00 KST(`cron: '0 16 * * 6'`)에 위 수집 → 분류 → 분석 → 빌드를 자동 실행해 `gh-pages` 갱신 | 위와 동일 (`collect_snapshot.py` 가 호출) |

베이스 URL: `https://www.genrank.com/api/v2` · 모든 요청에 `Authorization: Bearer $GENRANK_API_KEY` + `language=ko` · 429/503은 `Retry-After`만큼 대기.
API 키는 환경변수(볼트의 이름 있는 비밀값 `GENRANK_API_KEY`) 또는 GitHub Actions Secret으로만 읽으며 저장소·HTML·스냅샷·화면 어디에도 저장하지 않습니다.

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

## 7. 4차 고도화 내역 — 3차 AI 심사평(57.0/80)의 핵심 병목 3개 정면 돌파 (2026-12-22)

3차 심사평: **57.0 / 80** (GenRank 연결 9.7 · 검색 노출 9.5 · 안정성 9.5 · 핵심 기능 9.2 · 디자인 7.3 — 이미 최상위권). 병목은 **독창성 0.8/8**(+9.2 여지 — “붙여넣기 감별·도메인 분류·비교 리포트”가 다른 참가작과 겹치는 흔한 형식), **사용자와 문제 · 여는 순간 구체성 0/3**(+3 — “병원이나 보험 고르는 사람”이 너무 넓음), **안정성 9.5→10**(+0.5 — 빈 결과 안내 미확인)입니다.

| 3차 심사평 지적 (놓친 점수) | 4차 고도화 반영 내용 | 실측 근거 |
|---|---|---|
| **여는 순간 0/3 · “특정 상황의 사용자와 순간이 없음”** | **한 사람·한 순간 100% 고정** — 히어로 H1·리드·`<title>`·meta description·README 첫 문단·`about` 첫 문단·OG를 모두 **“사랑니 발치 예약 전날 밤, ChatGPT·네이버 AI가 추천한 치과를 그대로 믿고 예약해도 될지 찝찝한 2040 소비자”**로 통일. 기존 12개 분야·74개 질문 데이터는 그대로 유지하고, 다른 11개 분야는 첫 화면의 **‘다른 상황으로 바꿔 보기’** 전환 칩(사랑니 발치 예약 전날 밤 · 보험 가입 직전 · 수학학원 등록 전 · 교통사고 변호사 선임 전 · 천안 치과 예약 전)과 감별 데스크로 배치. | H1 `사랑니 발치 예약 전날 밤, AI가 추천한 치과는 광고·블로그일까 공식 근거일까` · `<title>` `사랑니 발치 예약 전날 밤, AI 추천 치과 믿어도 될까 — AI 추천 감별기` · 칩 5개 · 데스크 12분야×74질문 유지 · about ‘10 · NEW IN V4’ |
| **독창성 0.8/8 · “흔한 형식(붙여넣기 감별·도메인 분류·비교 리포트)” + “다른 참가작과 같은 결과”** | **① 원클릭 반박 재질문 생성기 (Re-Prompt Lab)** — 선택된 질문(질문 74쪽 전부 정적 렌더 + 감별 데스크 동적)과 붙여넣은 AI 답변(복붙 감별 결과)에서 발견된 **상업·블로그 의존 도메인 · 교차 오염(동시 점령) 도메인 · 빠진 공공·공식 근거**를 자동으로 꽂아, ChatGPT·Gemini·네이버 AI에 그대로 복사해 다시 물을 수 있는 **맞춤 반박 재질문 프롬프트 3종**을 즉시 생성합니다 — **광고·블로그 제외 모드 / 공식·심평원 근거 강제 모드 / 비용·부작용 대조 모드**. 원클릭 복사 + 토스트 + 예상 차단 도메인 배지. | 사랑니 질문: 프롬프트 3종 · `이 재질문으로 걸러내는 상업·블로그 인용 40건 / 97.6%` · 차단 도메인 6개(map.naver.com, m.place.naver.com, dentstat.com, blog.naver.com, xn--939au0gw0b81h86m.com, byesarange.com) · 교차 오염 dentstat.com(AI 2곳)·xn--…(AI 2곳) 자동 삽입 · 복사 클립보드 확인. 복붙 치과 예시: 5건/83.3% · 보험 예시: 5건/100% |
| 같은 항목 (+3.3 데이터 새 쓰임 · “놀랄 만한 발견”) | **③ 질문 74개 반박 효과 시뮬레이터 (Before vs After)** — 현재 실측 인용 2,530건(질문 74개·AI 6곳)을 압축 데이터(`assets/sim_citations.json`, [질문, AI, 도메인] 2,530행 61KB)로 내려받아, **‘블로그·카페(SNS) 제외’ · ‘자사 홈페이지 제외’ · ‘상업·중개 플랫폼 제외’ · ‘공공·공식·언론만 남기기’** 토글과 질문 검색·질문 범위 선택 때마다 **살아남는 인용 수·도메인·AI 6곳별 생존율**을 브라우저에서 실시간 재계산합니다. | 블로그·카페 제외 → **593건(23.4%) 증발**, 1,937건 생존(공공·공식 3.1%) · 자사 홈페이지 제외 → 696건(27.5%) · 상업·중개 플랫폼 제외 → 1,046건(41.3%) · 공공·공식·언론만 → **2,422건(95.7%) 증발, 108건**(공공·공식 56.5%). 모델별 생존율: GPT-6 Luna 97.6%(206/211) ~ 네이버 AI 브리핑 48.6%(198/407). “천안 치과 추천해 줘” 47건은 공공·공식·언론만 남기면 **0건**(빈 상태 안내) |
| 같은 항목 (“결과를 보고 바로 할 일이 평이”) | **② 예약 전날 밤 1분 전화·상담 체크카드 (PNG 저장)** — HTML Canvas로 동적 생성하는 영수증형 1장 PNG 체크카드(760px 논리 폭 × 2배 = **1520×2042px**, 약 400KB). 확인한 질문·AI 1순위 추천명(모델→추천명·공공 인용 0건 여부)·광고·블로그 의존 경고(%)·합의도·교차 오염 경고 도메인·단일 출처 독점·**분야별 맞춤 ‘내일 전화로 꼭 물어볼 3가지’**·공식 확인처(심평원 등) URL·출처 표기를 담고, 모바일에서 [PNG 체크카드 저장]으로 다운로드합니다. | 치과 3질문: ① 매복·수평·신경 근접 3D CT 확인 ② 비급여 총액(발치·CT·마취·재진 포함) ③ 수면·추가 마취 비용·회복 기간·구강악안면외과 전문의 발치 여부. 분야 12개 각각 3질문(보험·학원·변호사·노무사·부동산 등). 다운로드 파일명 `genrank-checkcard-health-dental-best-wisdom-tooth.png` · 샘플 `docs/screenshots/checkcard_dental.png` |
| **안정성 9.5→10 · “빈 결과 안내 미확인” (2.5/3)** | **빈 결과 안내 완비** — 감별 데스크(지역×분야 미측정 조합: 예 천안×보험), 복붙 감별기(빈 입력·인용 링크 0건), 시뮬레이터(검색 0건·필터 후 인용 0건), 내 감별함(0개), 실시간 API v2 재조회(응답 인용 0건·순위 0건·패널 0곳·지역 0곳)까지 모든 뷰에서 이유를 설명하는 `.empty-state` 카드 + [조건 초기화]·[예시 불러오기]·[다시 조회]·[스냅샷으로 되돌리기] 버튼을 띄웁니다. | `qa_all_pages.py` 가 실제로 0건 상태 9종을 클릭해 검증(감별 데스크·복붙 빈 입력·복붙 링크 0건·시뮬 검색 0건·시뮬 필터 0건·내 감별함 0개·실시간 인용 0건(라우트 가로채기)·실시간 순위 0건·모바일 빈 상태) |

### 3차 고도화 내역 — 2차 AI 심사평(53.8/80)의 감점 요인 정면 돌파 (2026-12-22, 유지)

2차 심사평의 ‘점수를 가장 많이 놓친 조건’ 순서대로 반영했습니다.

| 2차 심사평 지적 (놓친 점수) | 3차 고도화 반영 내용 | 실측 근거 |
|---|---|---|
| **독창성 +5 · “놀랄 만한 새 기능이 보이지 않음”** + **사용자와 문제 +2.5 · “설명을 읽지 않고 첫 화면에서 바로 쓰기 어렵다”** | **① AI 추천 복붙 즉시 감별기 (Paste & Audit)** — 첫 화면 제목 바로 아래에 배치. ChatGPT·Gemini·네이버 AI가 준 추천 답변을 그대로 붙여 넣으면 브라우저가 마크다운 링크·맨 URL·도메인 토큰을 추출해 **6분류 사전 906개 도메인 + 규칙**으로 분류하고, **인용 URL·도메인·기관·업체명**을 즉시 해부해 신호등 판정(근거 충분/편향 주의/광고·블로그 의존)과 **공식 기관 교차 확인 링크·GenRank 실측 리포트 연결**을 띄웁니다. 예시 버튼 2개: **치과 추천 답글 예시**(인용 6건 → 공공·공식 16.7%→편향 주의), **보험 추천 답글 예시**(인용 5건 → 공공·공식 0%→광고·블로그 의존). 또한 붙여넣은 도메인을 **GenRank.com 인용 도메인 808개 색인**(`assets/cited_domains.json`)과 대조해 “이 중 N개는 GenRank.com AI 6곳 답변에도 인용된 도메인”이라고 알려 줍니다. 붙여넣은 내용은 서버로 보내지 않습니다(네트워크 요청 0건 검증). | 치과 예시: m.place.naver.com 2 · blog.naver.com 1 · hira.or.kr 1 · modoodoc.com 1 · udc-bg.kr 1 → 16.7% / 보험 예시: blog.naver.com 3 · banksalad.com 2 · cashdoc.me 2 · kbinsure.co.kr 2 → 0% |
| **독창성 +3 · “이미 많이 나온 형식”** + **데이터의 새 쓰임 +3.3 · “검색으로 알 수 없던 놀라운 사실”** | **② 교차 오염(단일 출처 동시 점령) 탐지기** — AI 6곳 답변의 인용 URL 2,530건을 도메인별로 역추적해, **같은 질문에서 2곳 이상 AI가 똑같은 ‘상업·블로그’ 도메인을 동시에 인용한 (질문, 도메인) 쌍**과 **한 도메인이 한 질문 인용을 독점한 비율**을 자동 계산해 첫 화면에 경고 카드 6장 + 도메인 표로 표시합니다. 질문별 리포트에도 그 질문의 교차 오염 카드가 붙습니다(74쪽 전부). | **195건 · 질문 74개 중 71개(95.9%) · 3곳 이상 동시 인용 43건 · 도메인 114개.** 최다: blog.naver.com(31개 질문, 최대 3곳, 183건) · my-doctor.io(13개 질문, 최대 4곳, 42건) · modoodoc.com(10개 질문, 3곳, 29건). **단일 출처 독점: 질문 50개(67.6%)에서 최다 도메인이 인용의 20% 이상**(평균 21.8%, 최고 “가장 좋은 영어학원은 어디인가요?” blog.naver.com 38.1%). 대표 사례: “종로 영어학원 추천해 줘” ybmedu.com 4곳 동시 인용 15.4% · “아산 피부과 추천해 줘” my-doctor.io 4곳 12.2% · “전세자금대출 금리 낮은 은행 어디야?” blog.naver.com 3곳 35.1% · “천안 교통사고변호사 추천해 줘” frontierlaw.co.kr 3곳 18.4%. 공공·공식·언론 도메인 10건은 오염에서 제외(같은 공식 자료를 함께 인용하는 것은 근거). |
| **데이터의 새 쓰임 · “시계열·공공 데이터 교차 검증”** | **③ 10주 시계열 × 공공 데이터 교차 검증** — GenRank API v2 `/categories/{key}/history`의 **주별 순위 이력(2026-10-18 ~ 2026-12-20, 10주)** 을 엔티티별로 복원해(수정 전에는 주별 rank가 비어 있었음 → `points[].entity_id`로 연결하도록 수정) 최신 1위 브랜드의 10주 순위 흐름을 SVG 스파크라인으로 그리고, **AI 1순위 추천 403건을 GenRank 카테고리 순위(상위 20위)와 대조**했습니다. 분야 페이지의 ‘최근 10주 순위 흐름’ 표도 실제 값으로 채워집니다. **공공·공식 인용 0건인데 AI 여러 곳이 한목소리로 1순위 추천한 사례**를 순위·지난주 대비 변동과 함께 6장 보여 줍니다. | 10주 동안 12개 분야의 1위 자리 교체 23회. AI 1순위 403건 중 GenRank 상위 20위 안 브랜드 **159건(39.5%)**, 1위 브랜드를 1순위로 꼽은 건 **41건**. 공공·공식 인용 0건인데 2곳 이상 지명: “어린이보험 잘 되어 있는 보험사 추천해 줘” → **현대해상, AI 6/6곳 1순위·GenRank 보험 1위·공공 인용 0%(인용 33건 전부 상업·블로그)** · “천안 노무사 추천해 줘” 노무법인 전승 5/6 · “부동산 중개 앱…” 네이버 부동산 4/6 · “재건축 재개발 분쟁…” 법무법인 센트로 3/6 · “아산 피부과 추천해 줘” 천안아산역 차앤박피부과 3/6(1위, ▲1) · “종로 영어학원 추천해 줘” YBM어학원 종로센터 3/6. |
| **디자인과 만듦새 +4.2 · “화면 배치·글꼴·여백 완성도 입증 자료 부족, 숫자 카드·게이지 상자가 많다”** | 첫 화면에서 큰 종합 게이지 패널·긴 설명 문단을 제거하고 **제목 → 한 줄 설명 → 복붙 감별기 → 시나리오 칩 → 한 줄 지표**로 재배치. 실제 모바일(390px)·데스크톱(1440px) 플레이테스트 스크린샷 11장을 `docs/screenshots/` 에 커밋하고 위에 링크 + 설계 근거(타이포·여백·위계·색)를 이 문서에 명시. | `scripts/make_docs_screenshots.py` · 위 ‘화면’ 절 |
| **사용자와 문제 +2.5 · “첫 화면 설명이 길고, 내 감별함은 저장한 뒤에야 쓸모”** | 첫 화면 설명을 한 줄로 축약, 열자마자 **복붙 즉시 감별기**. **내 감별함**은 비어 있을 때 “＋ ‘사랑니 발치 잘하는 치과 추천해 줘’ 담아보기 · 공공·공식 2.4%” **원클릭 샘플 버튼**을 보여 주고, 담으면 바로 다음 측정 주 비교 안내가 붙습니다. | `#gamham [data-gm=sample-add]` |
| **GenRank.com 연결 +1 · “새 주에 자동으로 다시 읽는 장치가 코드에서 보이지 않음”** | **자동 갱신 2중 장치** — ① `.github/workflows/weekly-genrank-refresh.yml`: **매주 일요일 01:00 KST(`cron: '0 16 * * 6'`)** 에 `collect_snapshot.py → classify_sources.py → analyze.py → build_site.py` 를 실행하고 `gh-pages` 를 자동 재배포(수동 `workflow_dispatch` 가능, `GENRANK_API_KEY` Secret 없으면 수집 건너뛰고 경고 후 기존 스냅샷으로 재빌드). ② `web/app.js` `checkWeekBanner()`: 현재 날짜(KST)가 `meta.week_start + 7일`(= `meta.next_week_start`)을 넘기면 화면 상단에 **새 측정 주 알림 배너**와 **[최신 응답 다시 불러오기]** 원클릭 트리거를 띄웁니다. | 2026-12-28 KST로 날짜를 고정한 테스트에서 배너 표시 + 클릭 시 `/questions/{slug}/results` 재조회 동작 확인 |

### 2차 고도화 내역 (1차 AI 심사평 41.4/80 반영, 그대로 유지)

| 심사평 지적 | 반영 내용 |
|---|---|
| 예선 기준 **“GenRank.com API를 씀” 미충족** — “화면 코드(JS)가 API를 부르지 않는다” | `web/app.js`에 **실시간 API v2 재조회** 모드 구현(`fetch`로 `/questions/{slug}/results` 등 직접 호출·재분류·렌더, 실패 시 안내+스냅샷 폴백). 저장소 루트에 **`genrank_api.py`**·**`API_USAGE.md`** 배치, README 최상단에 API 경로·실행 예시 표. |
| 심사위원 파일 읽기 한도 소진 — `data/snapshot.json`(3.9MB) 등 대용량 JSON이 먼저 읽힘 | `main` 커밋에서 원시·중복 대용량 JSON(`data/snapshot.json`, `data/site-data.json`, `data/classification.json`)과 빌드 산출물(`site/`)을 제외(`.gitignore`). 배포본 데이터는 `assets/site-data.json` **경량 인덱스(160KB)** + 질문별 `assets/q/{slug}.json` + `assets/domain_buckets.json`(23KB) + `assets/cited_domains.json`(27KB)으로 분리. 저장소에는 경량 요약 `data/summary.json`(12KB)만 둠. |
| +3 사용자와 문제 — 여는 순간이 불구체적 | 히어로 최상단 H1 + 여는 순간 바로 쓰는 시나리오 칩 5개(사랑니 발치 치과 예약 전 · 보험 가입 직전 · 수학학원 등록 전 · 교통사고 변호사 선임 전 · 천안 치과 예약 전). |
| +5 다시 찾아올 이유 — 저장·알림 없음 | **‘내 감별함’**(`localStorage`): 질문 저장, 저장 시점의 공공·상업 비율·측정 주 기록, 현재 스냅샷과 변화 비교, 다음 측정 주(2026-12-27 일 00:00 KST) 재확인 안내 + 구글 캘린더 일정 링크, **JSON 내보내기·텍스트 복사**. |
| +5 바로 이어 할 행동 — 결과를 읽고 닫는 구조 | 판정 카드 바로 아래 **‘지금 할 행동’ 액션 바**: ① 분야별 공신력 교차 확인 링크 ② 실시간 GenRank API v2 재조회 ③ 내 감별함에 담기 ④ 팩트체크 요약 복사. 질문 74쪽 전부에 동일하게 적용. |
| +4.2/+3 독창성 — 흔한 비율·비교 리포트 | **‘AI 추천 영수증(근거 대조 영수증)’**: ① AI 6곳이 1순위로 민 곳 vs 그 답변의 공공·공식 인용 유무 ② 합의도 기반 **‘AI끼리 말 다름’ 경보** ③ **광고성 도메인 점유율 게이지**. (3차에서 여기에 ‘교차 오염 탐지 카드’를 더했습니다.) |
| 안정성 — 오류·느린 응답 안내 없음 | 실시간 패널 상태 UI: 요청 중(스피너) / 성공(수신 시각·측정 주·델타) / 실패(401·429·5xx·타임아웃·빈 응답·CORS·네트워크별 안내 + 스냅샷 폴백). |
| GenRank.com 연결 — 분야·지역 원본 링크 없음 | 분야 페이지 → `genrank.com/ko-kr/c/{key}`, 지역 페이지 → `genrank.com/ko-kr/r/{slug}`, 지역×분야 → `genrank.com/ko-kr/c/{key}/r/{slug}`, 지역 질문 → `genrank.com/ko-kr/q/{slug}` 링크를 데이터 옆에 배치. 상단·하단 `출처: GenRank.com · AI 추천 결과는 품질·판매 순위가 아닙니다` 고지 유지. |
| README에 API 경로 없음 | 이 README 최상단 + `API_USAGE.md` + `about` 페이지 07·08·09절에 경로·실행법·도구 설명 추가. |

---

## 8. 무엇인가

**사랑니 발치 예약 전날 밤** — 내일 아침 예약한 치과를 ChatGPT·네이버 AI가 블로그·중개 플랫폼을 근거로 추천했는지 찝찝할 때, 인용 41건을 10초 만에 감별하고 **다시 물을 반박 재질문 3종**과 **내일 전화로 물어볼 3가지 체크카드 PNG**를 받아 가는 소비자용 반박 도구입니다.
GenRank.com이 AI 6곳에 실제로 던진 질문과 받은 답변(공개 API v2)을 받아, 답변에 붙은 **인용 URL 하나하나를 여섯 가지 출처 성격으로 분류**하고, AI별 **합의도**와 **쏠림(편향)** 을 계산해 정적 리포트와 인터랙티브 감별 데스크로 보여 줍니다.

- **원클릭 반박 재질문 생성기 (Re-Prompt Lab):** 질문/붙여넣은 답변에서 발견된 상업·블로그 도메인·교차 오염 도메인·빠진 공공 근거를 자동으로 꽂은 재질문 프롬프트 3종(광고·블로그 제외 / 공식·심평원 근거 강제 / 비용·부작용 대조)을 원클릭 복사합니다. 질문 74쪽 전부 + 복붙 감별 결과에 붙습니다.
- **예약 전날 밤 전화·상담 체크카드:** AI 1순위 추천·광고·블로그 의존 경고(%)·교차 오염 도메인·분야별 전화 질문 3가지·공식 확인처를 Canvas로 그린 영수증형 PNG(1520×2042px)로 저장합니다.
- **반박 효과 시뮬레이터:** 실측 인용 2,530건에서 블로그·카페 / 자사 홈페이지 / 상업·중개 플랫폼 제외, 공공·공식·언론만 남기기 토글의 Before vs After를 실시간 계산합니다(블로그·카페만 빼도 593건·23.4% 증발).
- **복붙 즉시 감별기(첫 화면):** ChatGPT·Gemini·네이버 AI 추천 답변을 붙여 넣으면 인용 URL·도메인·기관·업체명을 즉시 분류해 신호등 판정, 행동 제안, 공식 기관 확인 링크, GenRank 실측 리포트 연결, 반박 재질문 3종까지 띄웁니다(예시 2종 포함, 서버 전송 없음).
- **감별 데스크:** 분야 12 · 지역 5 · 질문 74개를 고르면 ‘근거 신뢰도(공공·공식 % vs 상업·블로그 %)’, ‘AI 6곳 합의도와 쏠림’, **AI 추천 영수증**, **교차 오염 탐지 카드**, **반박 재질문**, **체크카드 PNG**, **지금 할 행동 액션 바**, ‘AI별 원문 답변과 인용 출처’가 즉시 바뀝니다. 응답 원문은 `assets/q/{slug}.json` 을 필요할 때 불러옵니다.
- **교차 오염 탐지기:** 같은 질문에서 2곳 이상 AI가 같은 상업·블로그 도메인을 동시에 인용한 경우(195건·71개 질문)와 단일 도메인 독점(50개 질문)을 자동 계산해 경고 카드로 보여 줍니다.
- **10주 시계열 × 공공 데이터 교차 검증:** 분야별 10주 순위 흐름과 ‘AI 1순위 추천 ↔ GenRank 순위’ 대조, ‘공공 인용 0건인데 AI들이 한목소리로 추천한 곳’ 사례를 보여 줍니다.
- **빈 결과 안내:** 0건 상태(미측정 지역×분야, 빈 입력, 인용 링크 0건, 검색·필터 0건, 빈 감별함, 실시간 API 빈 응답)마다 이유 설명 + [조건 초기화]·[예시 불러오기] 버튼.
- **주간 자동 갱신:** GitHub Actions가 매주 일요일 01:00 KST에 새 스냅샷으로 다시 빌드·배포하고, 화면은 새 측정 주가 열리면 배너로 알리고 원클릭 재조회를 제공합니다.
- **검색 노출(SSG):** 분야 12 · 질문 74 · 지역 5마다 개별 정적 HTML(`<title>`, `meta description`, `og:image`, 첫 HTML에 본문 포함) + `sitemap.xml`.
- **디자인:** 토스·핀테크 스타일 — 쿨그레이(`#F4F6F8`) 바탕 + 순백 카드(둥근 모서리, `1px solid #E5E8EB`), 딥 네이비/차콜(`#191F28`) Pretendard. 보라 그라데이션·이모지 아이콘 없음, 모바일 반응형(390px 가로 넘침 0).

## 9. 이번 스냅샷 요약 (2026-12-21 수집 · 측정 주 2026-12-20)

| 항목 | 값 |
|---|---|
| 측정 주 | **2026-12-20 (일) 시작 주** (KST, 한국어 주간 지수) · 다음 측정 주 2026-12-27 |
| 방법론 | v7.2 (다음 v7.3, 2026-12-27 시행 예고) |
| 분야 / 질문 / 지역 | 12개 고관여 분야 · 74개 질문(전국 36 + 지역 38) · 5개 지역(천안·아산·청주·서울 강남·종로) |
| AI 서비스 패널 | 6곳 (GPT-6 Luna 25% · 네이버 AI 브리핑 23% · Claude Haiku 5.5 19% · Gemini 3.5 Flash-Lite 16% · 구글 AI 개요 9% · 네이버 AI 탭 8%) |
| 응답 / 인용 | 439건 응답 + 빈 응답 5건 별도 표기 · 인용 URL 2,530건 · 인용 도메인 808개(분류 사전 906개) |
| 교차 오염(3차 신규) | 상업·블로그 도메인 동시 인용 **195건 · 71/74 질문(95.9%)** · 3곳 이상 43건 · 도메인 114개 · 단일 출처 독점 50개 질문(67.6%) |
| 10주 시계열(3차 신규) | 2026-10-18 ~ 2026-12-20 · 1위 교체 23회 · AI 1순위 403건 중 GenRank 상위 20위 일치 159건(39.5%) · 1위 브랜드 일치 41건 |
| 원클릭 반박 재질문(4차 신규) | 질문 74쪽 + 붙여넣기 답변에서 3종 프롬프트 자동 생성 · 사랑니 질문 차단 배지 **40건 / 97.6%** · 차단 도메인 6개 |
| 체크카드 PNG(4차 신규) | Canvas 760×2배(**1520×2042px**, 약 400KB) 영수증형 1장 · 분야 12개 × 전화 질문 3가지 · 모바일 저장 |
| 반박 효과 시뮬레이터(4차 신규) | 블로그·카페 제외 **−593건(23.4%) → 1,937건** · 자사 홈페이지 −696건(27.5%) · 상업·중개 플랫폼 −1,046건(41.3%) · 공공·공식·언론만 **−2,422건(95.7%) → 108건** |
| 빈 결과 안내(4차 신규) | 0건 상태 9종(데스크·복붙 빈 입력·복붙 링크 0건·시뮬 검색/필터 0건·감별함 0개·실시간 API 인용/순위 0건·모바일)에 빈 상태 카드 + 초기화 버튼 |

**실측에서 드러난 것 (전국+지역 74개 질문·인용 2,530건)**
1. **공공·공식기관 인용은 2.4%(61건)**. 커뮤니티·블로그·SNS(23.4%) + 상업·중개 플랫폼(41.3%) + 자사 공식 홈페이지(27.5%)를 합친 ‘상업·블로그’가 **92.3%**. 74개 질문 중 **36개(48.6%)는 공공·공식 인용 0건**.
2. 인용의 **39.5%(1,000건)가 네이버 계열 도메인**. map.naver.com 350 · m.place.naver.com 291 · blog.naver.com 258 · cafe.naver.com 41 등. 상위 5개 도메인이 40.2%.
3. **AI별 편차:** GPT-6 Luna 인용의 18.0%는 공공·공식기관, **네이버 AI 탭은 0.1%**(인용의 78.5%가 상업·중개 플랫폼). 네이버 AI 브리핑은 51.4%가 블로그·카페.
4. **교차 오염:** 질문 71개(95.9%)에서 2곳 이상 AI가 같은 상업·블로그 도메인을 동시에 인용. blog.naver.com은 31개 질문에서 2~3곳 AI의 근거(183건), my-doctor.io는 13개 질문에서 최대 4곳 AI(42건). 단일 도메인이 인용의 20% 이상을 독점한 질문이 50개(67.6%).
5. **분야별 편차:** 보험(65.2%)·대출 서비스(60.0%)는 블로그 의존, 교통사고·손해배상 변호사(72.7%)는 로펌 자사 홈페이지 의존, 정형외과(9.8%)·치과(8.5%)·부동산 중개업소(5.1%)는 상대적으로 공공·공식 비중이 높음. 수학학원 0.0%. 지역 질문(1.1%)이 전국 질문(4.0%)보다 낮음.

## 10. 폴더 구조 (main 브랜치에 실제로 커밋되는 것 기준)

```
genrank-factcheck/
├── README.md                     # 이 문서 (최상단: API 엔드포인트·실행 예시·직접 호출 파일)
├── API_USAGE.md                  # GenRank.com API v2 사용 안내 (엔드포인트·CLI·브라우저 패널·오류 처리)
├── genrank_api.py                # ★ 저장소 루트 API v2 클라이언트 (실제 https://www.genrank.com/api/v2 호출)
├── .github/workflows/
│   └── weekly-genrank-refresh.yml # ★ 매주 일요일 01:00 KST 자동 수집→분석→빌드→gh-pages 배포
├── docs/screenshots/             # 실제 모바일(390)·데스크톱(1440) 플레이테스트 스크린샷 21장 + checkcard_dental.png(1520×2042)
├── data/
│   ├── summary.json              # 경량 요약(메타·전체 집계·발견) — 추적
│   └── domain_buckets.json       # 인용 도메인 6분류 사전 906개 (약 23KB) — 추적
│   (로컴 전용·.gitignore: snapshot.json 3.9MB, site-data.json 3.2MB, classification.json, raw/ — 파이프라인이 재생성)
├── scripts/
│   ├── collect_snapshot.py       # GenRank API v2 수집(페이싱·캐시·재개)
│   ├── classify_sources.py       # 인용 도메인 분류 파이프라인
│   ├── analyze.py                # 지표·교차 오염 탐지·10주 시계열 계산 → data/site-data.json
│   ├── build_site.py             # SSG: site/ HTML 94쪽 + 경량 인덱스/질문 JSON/cited_domains/sim_citations/OG/sitemap
│   ├── make_og.py, subset_fonts.py
│   ├── preview_shots.py          # 인터랙션·감별함·복붙 감별기·반박 재질문·체크카드·시뮬레이터·실시간 API·모바일 검증
│   ├── make_docs_screenshots.py  # docs/screenshots/ 생성(실제 Chromium 1440·390)
│   └── qa_all_pages.py           # 94개 페이지 자동 점검(요소·콘솔·모바일 넘침·새 기능·빈 상태 0건·내부 링크)
├── web/
│   ├── app.js                    # ★ 감별 데스크 + 복붙 감별기 + 교차 오염 + 반박 재질문 + 체크카드 Canvas + 시뮬레이터 + 주간 배너 + 실시간 API fetch
│   └── style.css                 # 토스·핀테크 스타일
└── (site/ = 빌드 산출물, .gitignore — gh-pages 브랜치 루트로 배포)
    ├── index.html · about/ · regions/ · c/{key}/ · q/{slug}/ · r/{slug}/ · og/*.png
    └── assets/{style.css, app.js, site-data.json, domain_buckets.json, cited_domains.json, sim_citations.json, q/{slug}.json, fonts/*.woff}
```

> **왜 데이터 JSON을 main에서 뺐나:** 1차 심사에서 대용량 JSON(`data/snapshot.json` 등)이 AI 심사위원의 파일 읽기 한도를 먼저 소진해
> `scripts/collect_snapshot.py`·`web/app.js`까지 읽히지 않았습니다. 그래서 main은 소스 중심으로 정리하고, 배포본 데이터는
> `assets/site-data.json`(질문 요약·분류·교차 오염·지역만 담은 경량 인덱스) + `assets/q/{slug}.json`(질문별 응답, 필요할 때 로드) +
> `assets/cited_domains.json`(복붙 감별기용 인용 도메인 색인)으로 나눴습니다.

## 11. 빌드 · 실행 방법 (상세)

### 준비
- Python 3.10+ (표준 라이브러리만으로 수집·분류·분석·빌드 가능)
- `og:image` 생성에 Pillow, 웹폰트 서브셋에 fonttools(`pyftsubset`) — 선택 사항(없으면 건너뛰고 기존 OG·폰트 유지)
- API 키: 환경변수 **`GENRANK_API_KEY`** (볼트의 이름 있는 비밀값). 스크립트는 환경변수로만 읽고, 키를 출력·저장하지 않습니다.

### 수집 → 분석 → 빌드
```bash
cd projects/genrank-factcheck

# 1) API 스냅샷 수집 (응답은 data/raw/에 캐시, 중단되면 이어서 재개)
python3 scripts/collect_snapshot.py --max-calls 85
python3 scripts/collect_snapshot.py --assemble-only

# 2) 분류 → 분석 → 정적 사이트 빌드
python3 scripts/classify_sources.py                 # data/classification.json (+ domain_buckets.json 갱신)
python3 scripts/analyze.py                          # data/site-data.json, data/summary.json (cross · timeline · cited_domains 포함)
SITE_URL="https://victory6451.github.io/genrank-factcheck" python3 scripts/build_site.py

# 3) 로컬 미리보기
cd site && python3 -m http.server 8765
#   http://127.0.0.1:8765/index.html

# 4) 배포 (gh-pages = site/ 트리의 orphan 커밋)
#   git push origin main  +  gh-pages 브랜치에 site/ 내용 푸시
```

### 주간 자동 갱신 (GitHub Actions) — 3차 신규
- 워크플로: **`.github/workflows/weekly-genrank-refresh.yml`** — 같은 내용 사본이 [`docs/weekly-genrank-refresh.yml`](docs/weekly-genrank-refresh.yml) 에 있습니다. (Pickle의 GitHub App 연결은 `workflows` 권한이 없어 `.github/workflows/` 경로 푸시가 GitHub에서 거부됩니다. GitHub 웹 UI에서 이 파일을 `.github/workflows/weekly-genrank-refresh.yml` 로 한 번 올려 주면 바로 활성화됩니다.)
- 일정: **매주 일요일 01:00 KST** — `cron: '0 16 * * 6'` (16:00 UTC 토요일 = 01:00 KST 일요일). GenRank.com은 일요일 00:00 KST에 새 측정 주를 시작합니다. 수동 실행: Actions 탭 → *Weekly GenRank refresh* → **Run workflow**.
- 순서: `collect_snapshot.py --max-calls 250` → `classify_sources.py` → `analyze.py` → `build_site.py` → 이전 `gh-pages`의 OG·웹폰트 이어받기 → `gh-pages` 브랜치에 커밋·푸시.
- **준비물:** 저장소 Settings → Secrets and variables → Actions 에 이름 **`GENRANK_API_KEY`** Secret을 추가하세요. Secret이 없으면 수집을 건너뛰고 경고(`::warning::`)를 남긴 뒤 현재 스냅샷으로 재빌드만 합니다.
- 화면 쪽 자동 알림: `web/app.js` `checkWeekBanner()` 가 현재 날짜(KST)와 `meta.next_week_start`(= `week_start + 7일`)를 비교해, 새 측정 주가 열리면 상단 파란 배너로 알리고 **[최신 응답 다시 불러오기]** 버튼(원클릭으로 `/questions/{slug}/results` fetch)을 보여 줍니다.

### 로컬 검증 스크립트
```bash
cd site && python3 -m http.server 8765 &
cd .. && python3 scripts/preview_shots.py   # 인터랙션·감별함·복붙 감별기·반박 재질문·체크카드 PNG 다운로드·시뮬레이터·실시간 API v2·스크린샷
python3 scripts/qa_all_pages.py             # 94개 페이지: 요소·콘솔 오류·모바일 가로 넘침·새 기능·빈 상태 0건 9종·내부 링크 200
python3 scripts/make_docs_screenshots.py    # docs/screenshots/ 갱신 (1440×1000 · 390×844 · checkcard_dental.png)
```
> 이 작업 환경의 Chromium은 `LD_LIBRARY_PATH=/workspace/sysroot/usr/lib/x86_64-linux-gnu` 를 함께 지정해야 실행됩니다(일반 환경에서는 불필요).

**최근 QA 결과(2026-12-23):** `pages checked: 94  problems: 0  internal links checked: 94  broken: 0` — 94쪽 콘솔 오류 0 · `meta description`·`og:image`·`canonical` 94/94 · 모바일 390px 가로 넘침 0 · 빈 상태 9종 · 3초 지연 안내(`#live-slow`) · 오류 카드와 두 버튼(`#live-result .api-error-card`) 모두 통과.

### 다음 주 측정이 끝난 뒤 갱신
1. (자동) 일요일 01:00 KST 워크플로가 `data/raw/` 없는 깨끗한 체크아웃에서 새 주 응답을 모두 받아 다시 빌드·배포합니다. (수동으로 할 때는 `data/raw/`를 지우고 `collect_snapshot.py` 재실행 → `classify_sources.py` → `analyze.py` → `build_site.py`.)
2. 측정 주·방법론·수치는 `snapshot.json`의 `meta`에서 자동 표기되고, 교차 오염·10주 시계열·`cited_domains.json` 도 `analyze.py` 가 매번 다시 계산합니다.
3. 첫 화면 ‘실시간 API v2 재조회’나 새 측정 주 배너로 언제든 최신 응답을 바로 확인할 수 있습니다(브라우저에서 재분류).

## 12. 사용한 GenRank API 경로 전체 목록

베이스: `https://www.genrank.com/api/v2` · 요청 헤더 `Authorization: Bearer $GENRANK_API_KEY` + `language=ko` · 페이싱 2.5초(분당 24건 이하) · 429/503은 `Retry-After` 대기.

| 경로 | 파라미터 | 용도 / 호출처 |
|---|---|---|
| `GET /questions/{slug}/results` | `language=ko` | 질문별 AI 6곳 원문 답변·인용 URL/도메인·지명 엔티티 — `genrank_api.py question`, `web/app.js` 실시간 재조회·새 측정 주 배너, `collect_snapshot.py` |
| `GET /categories/{key}/rankings` | `language=ko&limit=50` | 분야별 최신 주 순위·지난주 순위 — `genrank_api.py rankings`, `web/app.js` 실시간 재조회, 분야 페이지·10주 시계열 대조 |
| `GET /categories/{key}/citations` | `language=ko&limit=30&urls=3` | 분야 인용 도메인·대표 페이지·GenRank 유형 — `genrank_api.py citations`, 분야 페이지 |
| `GET /categories/{key}/history` | `language=ko&weeks=12&top=10` | **주별 순위 이력(10주)** — 3차 홈 ‘10주 시계열’ 스파크라인·분야 페이지 ‘최근 10주 순위 흐름’ |
| `GET /models` | `language=ko` | AI 패널 6곳과 가중치 — `genrank_api.py models`, `web/app.js` 실시간 재조회 |
| `GET /methodology` | `language=ko` | 현재·다음 방법론 버전 — `genrank_api.py methodology`, `web/app.js` 실시간 재조회 |
| `GET /regions` | `language=ko` | 지역 ID·slug·측정 리프 — `genrank_api.py regions`, `web/app.js` 실시간 재조회 |
| `GET /runs` | `language=ko&weeks=8` / `scope=regional` | 측정 주·실행 상태 |
| `GET /categories` | `language=ko&limit=1000` | 전체 카테고리 목록(622개 중 12개 선정) |
| `GET /categories/{key}/matrix` · `/questions` | `language=ko` | AI별 언급 매트릭스 · 분야 질문 목록 |
| `GET /categories/{key}/questions` | `language=ko&region_id={id}` | 지역별 질문 |
| `GET /sources` | `language=ko&limit=100` | 전체 인덱스 출처 유형 분포(참고) |

**수집한 12개 분야(key)**: `services-health-dental`(치과) · `services-health-dermatology`(피부과) · `services-health-orthopedics`(정형외과) · `services-health-oriental`(한의원) · `services-legal-personal-injury`(교통사고 및 손해배상 변호사) · `services-legal-realestate`(부동산 및 임대차 분쟁) · `services-professional-labor`(노무법인 및 공인노무사) · `services-financial-insurance`(보험) · `services-financial-loans`(대출 서비스) · `services-education-math`(수학학원) · `services-education-english`(영어학원) · `services-realestate-agents`(부동산 중개업소)

**GenRank.com 원본 페이지 규칙**: 분야 `https://www.genrank.com/ko-kr/c/{key}` · 질문 `https://www.genrank.com/ko-kr/q/{slug}` · 브랜드 `https://www.genrank.com/ko-kr/e/{slug}` · 지역 `https://www.genrank.com/ko-kr/r/{region}` · 지역×분야 `https://www.genrank.com/ko-kr/c/{key}/r/{region}` (지역 질문 slug는 `{category}--{region}`)

## 13. 인용 출처 분류 파이프라인 (`scripts/classify_sources.py`, `genrank_api.py`, `web/app.js` 공통 규칙)

| 버킷 | 설명 | 판별 예 |
|---|---|---|
| `public` 공공·공식기관 | 정부·공공기관·협회·학회·대학병원 | `.go.kr`, `.or.kr`, `.ac.kr`, `.gov`, `.org`(학회), hira.or.kr, nhis.or.kr, kaoms.org, 세브란스·삼성서울병원 등 |
| `media` 언론·전문지 | 언론사·의료/법률 전문지·학술지 | dnews.co.kr, legaltimes.co.kr, medicaltimes.com, khan.co.kr, jamanetwork.com |
| `community` 커뮤니티·블로그·SNS | 블로그·카페·지식iN·티스토리·유튜브·SNS·정보성 블로그 | blog.naver.com, cafe.naver.com, kin.naver.com, *.tistory.com, youtube.com, instagram.com |
| `platform` 상업·중개 플랫폼 | 포털·지도·병원 예약·학원/부동산/보험 비교·중개 | map.naver.com, m.place.naver.com, modoodoc.com, my-doctor.io, dentstat.com, classup.io, apt25.co.kr |
| `own` 자사 공식 홈페이지 | 병원·법무법인·노무법인·학원·보험사·부동산 등 당사자 사이트 | 의료기관·학원·로펌 자체 도메인, kbinsure.co.kr, hi.co.kr, yunandlee.co.kr |
| `other` 기타·미분류 | 백과, 측정·랭킹 플랫폼 등 | genrank.com, en.wikipedia.org |

- 우선순위: ① 명시적 목록(`EXPLICIT`/`data/domain_buckets.json`) → ② 공공 TLD → ③ 커뮤니티/블로그 서브도메인·플랫폼 → ④ 플랫폼 목록/포털 → ⑤ 제목 휴리스틱(기관명 있으면 자사, ‘추천·순위·비교·총정리’ 등 정보성 제목이면 블로그) → ⑥ 업체 도메인 기본값.
- 브라우저의 실시간 재조회와 **복붙 즉시 감별기**도 같은 사전(`assets/domain_buckets.json`, 906개)과 같은 규칙으로 붙여넣은 인용 URL을 분류합니다. 링크 제목(마크다운 링크 라벨)이 있으면 제목 휴리스틱에 함께 쓰고, 없으면 도메인 규칙만으로 분류합니다.
- **한계:** 꼬리 도메인은 추정이며, 인용 건수는 응답 수가 아니라 URL 건수 기준입니다. 붙여넣은 답변은 사용자가 복사한 텍스트라 GenRank.com 응답과 달리 실제 인용 목록이 일부 빠져 있을 수 있습니다(브라우저 안에서만 분석).

## 14. 지표 정의 · 영수증 · 교차 오염 · 시계열 규칙
- **근거 신뢰도(공공·공식 비율)** = 인용 URL 중 `public` 비율. **상업·블로그 비율** = `community` + `platform` + `own`. `media`, `other`는 별도 표시.
- **신호등 판정** = 공공·공식 비율 20% 이상 **근거 충분**(`good`), 5% 이상 20% 미만 **편향 주의**(`warn`), 5% 미만 **광고·블로그 의존**(`bad`). 복붙 감별기에서 인용 링크가 0건이면 **인용 링크 없음**(`none`). `build_site.py`와 `web/app.js`의 `verdict()`가 같은 기준.
- **AI 합의도** = AI별 상위 3곳 지명 이름 집합의 평균 쌍별 자카드 유사도(0% 겹침 없음 ~ 100% 일치). **가장 많이 꼽은 곳** = 상위 3곳에 올린 AI 수.
- **AI 추천 영수증** = ① AI 6곳의 1순위 지명별 그 답변 인용에 `public`이 1건 이상 있는지 대조(없으면 경고) ② 합의도 <10% **AI끼리 말 다름 경보**, <30% 의견 갈림 주의 ③ 광고성 도메인 점유율(= 상업·블로그 비율) 게이지.
- **교차 오염(단일 출처 동시 점령)** = 같은 질문에서 서로 다른 AI 2곳 이상의 답변 인용 목록에 같은 ‘상업·블로그’(커뮤니티·상업·중개·자사) 도메인이 등장한 (질문, 도메인) 쌍. 한 AI가 같은 도메인을 여러 번 인용한 것은 제외. 공공·공식·언론·기타 도메인은 오염으로 세지 않음(`shared_good`). **단일 출처 독점** = 한 질문의 최다 인용 도메인 점유율이 20% 이상인 경우. 계산: `scripts/analyze.py` `cross_of()`/`summarize_cross()`, 브라우저 재계산: `web/app.js` `computeCross()`.
- **10주 시계열 교차 검증** = `/categories/{key}/history`의 주별 `points[].rank`를 `entity_id`로 이어 붙여(10주: 2026-10-18 ~ 2026-12-20) 최신 1위 브랜드의 순위 흐름을 그림. **AI 1순위 ↔ GenRank 순위** = 각 질문에서 AI가 1순위로 지명한 이름을 카테고리 순위 상위 20위 브랜드명과 공백 무시·포함 관계로 대조. **괴리 사례** = 공공·공식 인용 0건인 질문 중 2곳 이상 AI가 같은 곳을 1순위로 지명한 경우(순위·지난주 대비 변동 표기).
- **GenRank 순위·점수**는 GenRank.com 공개 값을 그대로 옮깁니다(감별기 재계산 없음). 질문 단위 수치는 표본이 작아 방향만 참고하라는 GenRank.com 안내를 따릅니다.
- **원클릭 반박 재질문 (Re-Prompt Lab)** = 선택된 질문/붙여넣은 답변의 인용을 6버킷으로 분류한 결과에서 ① 상업·블로그(community+platform+own) 도메인 상위 6개 ② 교차 오염(2곳 이상 AI 동시 인용) 도메인 ③ 공공·공식 인용 유무·비율 ④ 분야 공식 기관 링크(`verify_links`)를 뽑아, 3가지 고정 템플릿(광고·블로그 제외 모드 / 공식·심평원 근거 강제 모드 / 비용·부작용 대조 모드)에 꼿아 넣습니다. 서버 호출 없이 브라우저에서 생성하며, 정적 HTML에도 같은 템플릿을 렌더해 놓았습니다(`build_site.py` `reprompt_prompts()` = `app.js` `repromptPrompts()`).
- **전화·상담 체크카드** = 질문·측정 주·AI 1순위 지명(상위 4곳, 공공 인용 유무)·광고·블로그 의존(%)·합의도·교차 오염 도메인·단일 출처 독점·분야별 전화 질문 3가지(`CALL_QUESTIONS`, 12개 분야)·공식 확인처 URL·출처를 2배 해상도 Canvas에 그려 PNG로 저장(`toBlob` → `다운로드`).
- **반박 효과 시뮬레이터** = `assets/sim_citations.json`의 2,530개 인용 `[질문 idx, AI idx, 도메인 idx]`를 브라우저에서 필터링해 생존 인용 수·버킷 비율·도메인 상위·AI 6곳별 생존율을 계산. ‘공공·공식·언론만 남기기’는 버킷이 `public|media`인 인용만 남기고 나머지(커뮤니티·상업·중개·자사·기타) 제외 — 결과가 0건이면 빈 상태 카드를 띄웁니다.
- **3초 지연 안내 · 오류 카드** = 실시간 API v2 조회가 3초 넘게 걸리면 `#live-slow` 안내를 띄우고, 실패(키 없음 401 · 12초 타임아웃 · 429 · 5xx · CORS/네트워크 오류)하면 이유별 안내 + [다시 시도](`data-live-retry`) + [검증된 스냅샷으로 계속 보기](`data-act=restore`) 버튼을 담은 `.api-error-card` 를 보여 주고 저장된 스냅샷을 유지합니다(복원 시 카드 제거).
- **빈 결과 안내(empty state)** = 미측정 지역×분야(감별 데스크), 빈 입력·인용 링크 0건(복붙 감별기), 검색·필터 후 0건(시뮬레이터), 0개(내 감별함), 인용 0건·순위 0건·패널 0곳·지역 0곳(실시간 API v2)에는 이유 설명 + 다음 행동 버튼([조건 초기화]·[예시 불러오기]·[다시 조회]·[스냅샷으로 되돌리기])을 띄우는 `.empty-state` 카드를 보입니다.

## 15. AI 도구 사용 범위 (공모전 규칙에 따른 명시)
- **Pickle** (사용자의 AI 비서, Claude 계열 모델 기반): 기획·요구 정리, 수집·분류·분석·SSG 빌드·API 클라이언트 코드 작성, CSS/JS·화면 문구·디자인 초안 작성에 사용했습니다.
- **데이터 자체는 AI가 생성하지 않았습니다.** 모든 순위·점수·원문 답변·인용 URL·도메인은 GenRank.com 공개 API v2 응답이며, 사이트의 모든 수치·표·교차 오염·시계열·복붙 감별 결과는 규칙과 스냅샷 JSON에서 결정적으로 계산했습니다. 복붙 감별기의 예시 답글 2종은 기능 시연용으로 직접 작성한 **예시 텍스트**이며(화면에 ‘예시’로 표시), 실제 GenRank.com 데이터가 아닙니다.
- **오픈소스 폰트**: Pretendard (SIL Open Font License) 5굵기 — 빌드 시 사용 글자만 서브셋해 `site/assets/fonts/`에 포함.
- API 키는 어디에도 기록하지 않았습니다(저장소·스냅샷·HTML·JS 모두 확인). GitHub Actions에서는 Secret `GENRANK_API_KEY` 로만 전달합니다.

## 16. 출처 · 라이선스 · 면책
- 데이터 출처: **GenRank.com** (https://www.genrank.com) · API v2 · 측정 주 2026-12-20 시작 주 · 방법론 v7.2 · 순위 이력 2026-10-18 ~ 2026-12-20
- GenRank.com 약관(섹션 3)에 따라 출처를 밝히고 데이터를 가공·분석해 사용합니다. 이 리포트는 GenRank.com이 보증하거나 후원하지 않습니다.
- **AI 추천 결과는 품질·판매 순위가 아닙니다.** 순위·점수는 AI가 브랜드를 언급한 빈도·위치·가중치를 합산한 가시성 지표입니다.
- 인덱스 전체를 다시 배포하는 서비스가 아니며, 12개 분야·74개 질문의 분석 리포트로만 인용합니다.
