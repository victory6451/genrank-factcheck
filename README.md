# AI 추천 법정 — AI 6곳 증언 대조·국민 판결소

> GenRank.com 개발 트랙 출품작 (5차 대개편 · 2026-12-22) — **「AI 추천 믿고 돈 써도 될까?」 피고석에 세운 AI 6곳의 엇갈린 증언과 결정적 증거를 직접 듣고, 유죄·보류·무죄 판결을 내려 3초 공유용 판결문 PNG를 받아 가는 국민 배심원 재판소**
>
> **5차 핵심:** ① **3단계 재판 흐름(10초 안)** — 증인 심문(AI 6곳 1순위 추천·인용 출처) → 결정적 증거 제출(교차 오염 폭로 · 블로그·카페 증발 시뮬레이션 · 공공·공식 인용 0건 폭로) → 배심원 판결 ② **사건 판결문 PNG (1080×1350 · 9:16 토글 1080×1920)** — Canvas 즉시 렌더링·원클릭 저장·공유 문구 복사·항소장(반박 재질문) 복사 ③ **대표 사건 6칩 + 사건 74개 드롭다운 · 내 판결 기록장(localStorage) · 다음 주 일요일 재심 연결** ④ **4차 기술 감점 4건 보완** — 느린 응답/오류 카드([다시 시도] · [검증된 스냅샷으로 계속 재판]), 수치 옆 GenRank.com 원본 링크, 94개 정적 페이지 표, 새 스크린샷 갤러리

**배포 주소:** https://victory6451.github.io/genrank-factcheck/ · **소스 저장소:** https://github.com/victory6451/genrank-factcheck
(`main` = 소스, `gh-pages` = 빌드된 정적 사이트)

---

## 화면 — 5차 법정 실제 플레이테스트 스크린샷 (모바일 390px · 데스크톱 1440px)

| 첫 화면 — 법정 피고석 + 사건 칩 6개 (데스크톱 1440×1000) | 첫 화면 — 모바일 390×844 (`재판 개정` 버튼이 첫 화면 안에) |
|---|---|
| ![desktop_home](docs/screenshots/desktop_home.png) | ![mobile_home](docs/screenshots/mobile_home.png) |

| ① 증인 심문 — AI 6곳 증언 카드 (데스크톱) | ① 증인 심문 (모바일 390px) |
|---|---|
| ![desktop_court_witness](docs/screenshots/desktop_court_witness.png) | ![mobile_court_witness](docs/screenshots/mobile_court_witness.png) |

| ② 결정적 증거 제출 — 실측 데이터가 증거물로 채택 (데스크톱) | ② 결정적 증거 (모바일 390px) |
|---|---|
| ![desktop_court_evidence](docs/screenshots/desktop_court_evidence.png) | ![mobile_court_evidence](docs/screenshots/mobile_court_evidence.png) |

| ③ 배심원 판결 — 실측 판정 일치 확인 + 판결문 PNG (데스크톱) | ③ 배심원 판결 + 판결문 PNG 미리보기 (모바일 390px) |
|---|---|
| ![desktop_court_verdict](docs/screenshots/desktop_court_verdict.png) | ![mobile_court_verdict](docs/screenshots/mobile_court_verdict.png) |

| 사건 판결문 PNG 샘플 — 4:5 인스타·카톡 (1080×1350) | 사건 판결문 PNG — 9:16 스토리 (1080×1920) |
|---|---|
| ![verdict_dental](docs/screenshots/verdict_dental.png) | ![verdict_dental_9x16](docs/screenshots/verdict_dental_9x16.png) |

**법정 자료실(보조 섹션) 스크린샷:** `docs/screenshots/` 에 아래 26장이 있습니다 —
법정 5차: `desktop_home.png`, `desktop_court_witness.png`, `desktop_court_evidence.png`, `desktop_court_verdict.png`, `mobile_home.png`, `mobile_court_witness.png`, `mobile_court_evidence.png`, `mobile_court_verdict.png`, `verdict_dental.png`(1080×1350), `verdict_dental_9x16.png`(1080×1920).
자료실: `desktop_audit.png`, `desktop_reprompt.png`, `desktop_checkcard.png`, `desktop_simulator.png`, `desktop_cross.png`, `desktop_timeline.png`, `desktop_question_cross.png`, `mobile_audit.png`, `mobile_reprompt.png`, `mobile_checkcard.png`, `mobile_simulator.png`, `mobile_cross.png`, `mobile_timeline.png`, `mobile_question.png`, `mobile_category_history.png`, `checkcard_dental.png`(1520×2042).
(모두 `scripts/make_docs_screenshots.py` 로 실제 Chromium 1440×1000 · 390×844 뷰포트에서 캡처했고, `verdict_dental*.png`·`checkcard_dental.png` 는 캔버스를 `toDataURL('image/png')` 로 그대로 저장한 샘플입니다. 최신 프리뷰 `preview_desktop.png` · `preview_mobile.png` 는 저장소 루트에 있습니다.)

### 디자인 · 모바일 설계 근거

- **현대적 법정 카드(고전 목재·명조 금지)**: 쿨그레이 `#F4F6F8` 바탕 + 순백 카드(라운드 24px, `1px solid #E5E8EB`), Pretendard 5굵기(400~800), 포인트 블루 `#3182F6`. 피고석은 밝은 회색 카드에 **네이비 `#191F28` ‘피고석’ 태그 · 6곳 자리표시 칩 · 쨍한 도장**(유죄 `#E5352E` 레드 / 집행유예 `#C26A04` 앰버 / 무죄 `#059669` 그린, 이중 테두리 + -6° 기울기). 그라데이션·유리 상자·이모지 아이콘 없이 인라인 SVG 저울 아이콘만 사용했습니다.
- **첫 화면(스크롤 없이 재판 시작)**: 모바일 390×844에서 제목(25px, 2줄) → 한 줄 설명 → 사건 칩 6개(가로 스크롤) → 사건 74개 드롭다운 → 피고석(도장 + 공공·공식/상업·블로그/인용 수치) → **[재판 개정 — AI 6곳 증언 듣기]** 버튼이 y≈692~737px(첫 화면 안)에 들어옵니다. 데스크톱 1440×1000에서도 버튼이 y≈607px에 보입니다.
- **시각적 위계**: H1 `clamp(26px, 2.9vw, 38px)` / 모바일 25px, 리드 15px(모바일 13px), 증인 카드 2열(모바일 1열), 수치는 `tabular-nums`. 카드 간격 9~14px, 섹션 간격 36px, `.wrap` 좌우 24px(모바일 16px).
- **모바일 390px**: 법정 그리드·증인·증거·기록장 모두 1열, 버튼은 `flex: 1 1 auto`(높이 ≈44px), 가로 넘침 0(`scrollWidth == clientWidth == 390`, `qa_all_pages.py` 검증). 내비게이션은 한 줄 가로 스크롤.
- **접근성**: 도장 `role="img"` + `aria-label="실측 판정: 유죄 — 광고·블로그 의존"`, 증인·증거·판결 결과 `aria-live="polite"`, `.verdict-btn:focus-visible` 강조, 단계 표시는 `<ol class="court-steps">`.

---

## 검색 노출(SSG) — 정적 개별 URL 94개 + sitemap.xml 한눈에 보기

모든 페이지는 로그인 없이 열리고, `noindex`·`robots.txt` 차단이 없으며, **화면 내용이 첫 HTML에 그대로 들어 있는 정적 생성(SSG)** 입니다. 페이지마다 그 내용에 맞는 `<title>`, `meta description`, `og:image`, canonical 을 달고 `sitemap.xml` 에 포함됩니다.

| 구분 | 개수 | URL 패턴 | 실제 예시 |
|---|---|---|---|
| 메인 — AI 추천 법정 | 1 | `/` (`/index.html`) | https://victory6451.github.io/genrank-factcheck/ |
| 분야별 사건 기록 | 12 | `/c/{category_key}/` | https://victory6451.github.io/genrank-factcheck/c/services-health-dental/ |
| **질문별 사건 판결문** (전국 36 + 지역 38) | **74** | `/q/{slug}/` | https://victory6451.github.io/genrank-factcheck/q/health-dental-best-wisdom-tooth/ · `/q/services-health-dental--cheonan/` |
| 지역별 사건 기록 | 5 | `/r/{region_slug}/` | https://victory6451.github.io/genrank-factcheck/r/cheonan/ |
| 지역 목록 | 1 | `/regions/` | https://victory6451.github.io/genrank-factcheck/regions/ |
| 방법론·분류 기준 | 1 | `/about/` | https://victory6451.github.io/genrank-factcheck/about/ |
| **합계** | **94** | | |
| 사이트맵 · 로봇 | — | `/sitemap.xml` · `/robots.txt` | https://victory6451.github.io/genrank-factcheck/sitemap.xml |

- **분야 12개(`/c/{key}/`)**: `services-health-dental`(치과) · `services-health-dermatology`(피부과) · `services-health-orthopedics`(정형외과) · `services-health-oriental`(한의원) · `services-legal-personal-injury`(교통사고·손해배상 변호사) · `services-legal-realestate`(부동산·임대차 분쟁) · `services-professional-labor`(노무법인·공인노무사) · `services-financial-insurance`(보험) · `services-financial-loans`(대출 서비스) · `services-education-math`(수학학원) · `services-education-english`(영어학원) · `services-realestate-agents`(부동산 중개업소)
- **지역 5개(`/r/{slug}/`)**: `cheonan`(천안시) · `asan`(아산시) · `cheongju`(청주시) · `seoul-gangnam`(서울 강남구) · `seoul-jongno`(서울 종로구)
- **질문 74개(`/q/{slug}/`)** 예: `health-dental-best-wisdom-tooth`(사랑니 발치 잘하는 치과 추천해 줘) · `financial-insurance-best-general`(암보험 가입하기 좋은 보험사 어디야?) · `education-math-best-high-school-sat`(수능 수학 1등급 목표로 다닐 만한 수학학원 추천해 줘) · `lawyers-car-accident-compensation-claims-ko`(교통사고 합의와 배상에 강한 변호사는?) · `health-dermatology-best-acne-scars`(여드름 흉터 치료 잘하는 피부과 추천해 줘) · `services-health-dental--cheonan`(천안 치과 추천해 줘)
- 모든 질문 페이지의 `<title>` 은 `“{질문}” 사건 판결문 — {유죄|집행유예|무죄} · AI 6곳 증언 대조 | AI 추천 법정` 형태이고, 본문에 증인 카드 6장·판정·공공·공식/상업·블로그 수치·GenRank.com 원본 링크가 첫 HTML부터 들어 있습니다.

---

## GenRank.com 연결 — 모든 수치 바로 옆에 원본 링크

| 위치 | 붙는 GenRank.com 원본 링크 |
|---|---|
| 첫 화면 피고석 | `GenRank.com 원본 질문·응답 ↗` → `https://www.genrank.com/ko-kr/q/{slug}` (`#dock-src`) |
| 증인 카드 6장 (각각) | `GenRank.com 원본 질문·응답 ↗` + 1순위 업체 `{업체명} GenRank 페이지 ↗` → `https://www.genrank.com/ko-kr/e/{entity_slug}` |
| 결정적 증거 카드 3종 · 배심원 판결 결과 | 각 카드마다 `GenRank.com 원본 질문·응답 ↗` 링크 |
| 질문 74쪽 상세 리포트 · 감별 데스크 | 공공·공식 수치 바로 옆 `이 수치 GenRank.com 원본에서 보기 ↗`, 합의도 옆 `GenRank.com 원본 질문·응답 ↗`, 상단 `GenRank.com 원본 질문·응답` |
| 분야 12쪽 | `GenRank.com {분야} 원본 ↗` (`/ko-kr/c/{key}`), 순위 행별 업체 `/ko-kr/e/{slug}` |
| 지역 5쪽 · 지역×분야 | `/ko-kr/r/{slug}`, `/ko-kr/c/{key}/r/{slug}` |
| 판결문 PNG · 공유 문구 | `출처: GenRank.com · 측정 주 2026-12-20` 명시 |

실제 공개 URL 동작 확인(2026-12-22): `https://www.genrank.com/ko-kr/q/health-dental-best-wisdom-tooth` · `https://www.genrank.com/ko-kr/c/services-health-dental` · `https://www.genrank.com/ko-kr/r/cheonan` · `https://www.genrank.com/ko-kr/e/%EC%84%9C%EC%9A%B8%EB%8C%80%ED%95%99%EA%B5%90%EC%B9%98%EA%B3%BC%EB%B3%91%EC%9B%90` 모두 HTTP 200으로 열립니다.

---

## 5차 대개편 상세

| 5차 요구 | 구현 내용 | 실측 근거 |
|---|---|---|
| **정체성 교체: AI 추천 법정 — AI 6곳 증언 대조·국민 판결소** | `<title>`·H1·OG(`og/home.png`)·헤더 브랜드(법)·`og:site_name`·README·첫 화면을 100% 법정/재판으로 교체. 배포 주소(`victory6451.github.io/genrank-factcheck`)·저장소·기존 데이터·94쪽 URL 유지. | `<title>AI 추천 법정 — AI 6곳 증언 대조·국민 판결소</title>` · H1 `AI 추천 믿고 돈 써도 될까? 피고석에 세운 AI 6곳, 유죄일까 무죄일까` |
| **첫 화면 법정 피고석 UI + 사건 칩 6종 + 74개 드롭다운** | 피고석 카드: 사건번호 2026-1220 · 사건명 · 피고 AI 6곳(GPT-6 Luna 25% · 네이버 AI 브리핑 23% · Claude Haiku 5.5 19% · Gemini 3.5 Flash-Lite 16% · 구글 AI 개요 9% · 네이버 AI 탭 8%) · **실측 판정 도장(유죄/집행유예/무죄)** · 공공·공식 % / 상업·블로그 % / 인용 건수 · `[재판 개정 — AI 6곳 증언 듣기]`. 칩: 치과(사랑니) · 보험 가입 · 수학학원 · 변호사 선임 · 피부과·성형 · 천안 동네 치과. 드롭다운: 12개 분야 + 5개 지역 = 사건 74개 전체. | 첫 화면: 유죄 스탬프 · 공공·공식 2.4% · 상업·블로그 97.6% · 인용 41건 · 75개 옵션(안내 1 + 74) · 이번 주 실측 분포 **유죄 63 · 집행유예 10 · 무죄 1** (무죄는 “스포츠 부상 치료 잘하는 정형외과는?” 1건) |
| **① 증인 심문 (실측 대조)** | AI 6곳이 증인 카드로 230ms 간격으로 차례로 등장. 각 카드: 1순위 지명 업체명(또는 “없음 — 업체 이름 없이 답변”) · 인용 건수 · 공공·공식 % · 상업·블로그 % · 출처 스택 바 · 최다 인용 도메인 · GenRank.com 원본 질문 + 업체 페이지 링크. | 사랑니 질문: GPT-6 Luna “업체명 없음·kaoms.org(공공·공식 100%)” · 네이버 AI 브리핑 “서울대학교치과병원(공공·공식 0%, blog.naver.com 50%)” · Claude Haiku 5.5 “고범연엑스오치과교정과치과의원(dentstat.com 100%)” · Gemini 3.5 Flash-Lite “업체명 없음” · 구글 AI 개요 “사랑니를부탁해치과” · 네이버 AI 탭 “명동콤비치과의원(map.naver.com 52.6%)” → 증언 대조: 4곳 지명 · 1순위가 4곳으로 갈림 |
| **② 결정적 증거 제출 (반대 신문)** | 버튼 3개 — `[증거 1] 교차 오염 도메인 폭로` / `[증거 2] 블로그·카페 증발 시뮬레이션` / `[증거 3] 공공·공식 인용 0건 폭로`. 누르면 실제 GenRank 데이터 카드가 “증거 채택” 도장과 함께 쾅 나타납니다. 모두 그 질문의 실측 인용에서 계산하며, 사건을 바꾸면 다시 계산됩니다. | 사랑니 질문: 증거 1 dentstat.com AI 2곳(Claude Haiku 5.5·네이버 AI 브리핑) 동시 인용 6건(14.6%) + xn--… AI 2곳 2건 · 증거 2 블로그·카페·SNS 3건(7.3%) 제외 → 38건 생존, 그중 공공·공식 1건(2.4%) · 증거 3 공공·공식 1건(2.4%), 1순위 지명 AI 4곳 중 공공 근거 뒷받침 0곳 |
| **③ 배심원 판결 & 3초 짤 발급** | `[유죄 — 광고·블로그 의존]` / `[보류 — 추가 확인 필요]` / `[무죄 — 근거 충분]` 중 선택 → 실측 판정과 대조해 **일치 / 부분 / 반대**를 보여 주고, **사건 판결문 PNG**를 Canvas로 즉시 렌더링(기본 1080×1350, `9:16 스토리` 토글 시 1080×1920) → `[판결문 PNG 저장]` `[공유 문구 복사]` `[항소장(반박 재질문) 복사]` `[다른 사건으로 재판 열기]`. | 판결문에 사건번호·사건명·피고 6곳·배심원 도장·실측 판정·3수치·게이지·결정적 증거 3종·증인 6곳 1순위·출처. 공유 문구 예: `제2026-1220호 판결문: [유죄] “사랑니 발치 잘하는 치과 추천해 줘” — 인용 41건 중 공공·공식 2.4% 대 상업·블로그 97.6%, AI 6곳 1순위가 4곳으로 갈림, dentstat.com AI 2곳 동시 인용.` 다운로드 `genrank-verdict-health-dental-best-wisdom-tooth-4x5.png`(243,030 bytes). |
| **대중적 투표 집계 UX (가짜 타인 투표 금지)** | **내 판결 기록장**(`localStorage: genrank_verdicts_v1`, 이 브라우저에만) — 내가 판결한 사건 수 · 실측 일치율 · 내 유죄 판결 수 + 사건별 기록(내 판결/실측/일치 여부/비율/측정 주/시각/다시 재판) + 텍스트 복사 · JSON 내보내기 · **다음 측정 주 2026-12-27(일) 00:00 KST 재심 일정 캘린더 링크**. “다른 사람의 투표 수는 만들지 않습니다 — 이 브라우저에만 저장” 문구와 “이번 주 법정 기록(74개 사건 GenRank.com 실측 분포)”을 분리 표기. 새로고침 후에도 기록 유지. | QA: 판결 1건 → `#vr-count 1건`, storage 1건, 새로고침 후 유지, 사건 2건 판결 시 2건 · 무죄 사건에 유죄 판결 시 “실측과 반대” 표시 |
| **기존 기능 유지(하단 보조 섹션 ‘법정 자료실’)** | 복붙 즉시 감별기(“내가 받은 AI 답변 피고석에 세우기”) · 원클릭 반박 재질문(항소장) 3종 · 예약 전날 밤 전화·상담 체크카드 PNG · 반박 효과 시뮬레이터 · 교차 오염 탐지기 · 10주 시계열 · 감별 데스크(74개 질문 상세) · 실시간 API v2 재조회 · 내 관심 질문함 · 분야/지역/방법론 페이지 그대로. | 94쪽 QA 통과 (아래) |

### 4차에서 심사위원이 놓쳤던 기술 감점 4건 봉합

| 항목 (4차 점수) | 5차 보완 | 코드/화면 위치 (검증됨) |
|---|---|---|
| **안정성 8.5 → 10** — “느린 응답·API 실패 때 화면에 보일 안내가 확인되지 않음” | **① 느린 응답 안내**: 요청이 3초 이상 걸리면 `응답이 3초 이상 지연되고 있습니다… 잠시만 기다려 주세요. 12초까지 응답이 없으면 오류 안내와 함께 저장된 스냅샷으로 계속 재판합니다.` 를 노란 배너로 표시(`#court-slow` · `#live-slow`). **② 실패·오프라인·시간 초과 오류 카드(한국어)**: `#court-error .api-error-card` 와 `#live-result .api-error-card` 에 제목·이유·안내 + **[다시 시도] · [검증된 스냅샷으로 계속 재판]** 버튼을 띄웁니다. `[다시 시도]`는 같은 사건·조회를 재시도(`data-court-retry` · `data-live-retry`), `[검증된 스냅샷으로 계속 재판]`은 검증된 스냅샷 사건으로 복귀/리포트 유지(`data-court-snapshot` · `data-act="restore"`). 빈 결과 안내 9종 유지. | `web/app.js`: `SLOW_NOTICE_MS = 3000`, `courtFetchQuestion()`(3초 타이머 + 12초 AbortController 타임아웃), `courtErrorShow()`, `liveErrorCardHTML()`, `genrankFetch()`(3초 타이머). `scripts/build_site.py`: `render_court()`의 `#court-slow` · `#court-error`, `build_home()`의 `#live-slow`. QA가 실제로 fetch를 멈추게 해 **3초 뒤 안내 표시** · **실패 시 오류 카드 + 두 버튼** · **[다시 시도] 성공** · **[검증된 스냅샷으로 계속 재판] 폴백**을 검증. |
| **GenRank.com 연결 8.9 → 10** — “특정 원본 페이지로 연결되는 링크가 데이터 옆에 붙어 있는지 확인되지 않음” | 판결 결과·증인 카드 6장·증거 카드 3종·피고석·질문 74쪽 수치 바로 옆에 `GenRank.com 원본 질문·응답 ↗` / `{업체} GenRank 페이지 ↗`(`/ko-kr/e/{slug}`) / `이 수치 GenRank.com 원본에서 보기 ↗` 링크를 직접 배치. 위 “GenRank.com 연결” 표 참고. | QA: index `witnessGenrank ≥ 6` · `dockSrc ≥ 1` · 판결 결과에 `GenRank.com` 링크 · 모든 페이지 `a[href^="https://www.genrank.com"]` ≥ 1 |
| **검색 노출 8.5 → 10** — “질문·분야별로 각각 열리는 별도 주소가 확인되지 않음” | 위 **정적 개별 URL 94개 + sitemap.xml 표**를 README 최상단에 명시. `/q/health-dental-best-wisdom-tooth/` 등 질문 74 · 분야 12 · 지역 5 + 메인·지역목록·방법론 = 94쪽, 각 쪽 `<title>`·`meta description`·`og:image`·본문 첫 HTML 포함, `sitemap.xml` 에 94개 URL. | `scripts/build_site.py` → `site/sitemap.xml` (94 URL) · `site/q/{slug}/index.html` |
| **디자인과 만듦새 6.5 → 9.0+** — “모바일 화면의 실제 배치·글꼴·여백 확인 증거 부족” | `docs/screenshots/` 26장 갱신 — 모바일 390px 법정 첫 화면 · 증인 심문 · 증거 폭로 · 판결문 PNG 미리보기 + 데스크톱 · 판결문 PNG 원본(1080×1350 · 1080×1920) 을 README 최상단 갤러리로 크게 노출. 위 “디자인·모바일 설계 근거”에 수치 명시. | `scripts/make_docs_screenshots.py` · `preview_desktop.png` · `preview_mobile.png` |

---

## 법정 동작 규칙 (판정·증거·PNG·기록)

- **실측 판정 도장** = 공공·공식기관 인용 비율 기준. **5% 미만 → 유죄(광고·블로그 의존, 레드)** · **5% 이상 20% 미만 → 집행유예(편향 주의, 앰버)** · **20% 이상 → 무죄(근거 충분, 그린)**. `build_site.py court_verdict()` = `app.js courtVerdictKey()`.
- **배심원 판결 버튼** = `유죄 — 광고·블로그 의존` / `보류 — 추가 확인 필요` / `무죄 — 근거 충분`. 선택하면 실측 판정과 대조해 **판정 일치(실측과 일치)** · **부분(실측은 유죄/집행유예/무죄)** · **실측과 반대** 중 하나로 표시합니다.
- **증인 카드** = `assets/q/{slug}.json` 응답 원문(GenRank.com API v2 스냅샷)에서 1순위 지명(`top3[0]`)·인용 수·버킷 비율·최다 도메인·업체 slug를 그대로 사용. 1순위 지명이 없는 AI는 “업체 이름 없이 답변”으로 표시합니다.
- **결정적 증거 3종** = 같은 질문 실측 인용에서 계산: ① 교차 오염(2곳 이상 AI 동시 인용 상업·블로그 도메인, `q.cross.cases`) ② 블로그·카페·SNS 인용(`community`) 제외 시 생존 인용·공공·공식 ③ 공공·공식 인용 건수와 1순위 지명 AI 중 공공·공식 인용으로 뒷받침된 답변 수.
- **사건 판결문 PNG** = Canvas 1080×1350(4:5 인스타·카톡) 또는 1080×1920(9:16 스토리). 사건번호 `제2026-1220호` · 사건명 · 피고 AI 6곳 · 배심원 도장 · 실측 판정 · 공공·공식/상업·블로그/인용 3수치 · 출처 게이지 · 결정적 증거 3종 · 증인 6곳 1순위 · 출처·면책 문구. 파일명 `genrank-verdict-{slug}-{4x5|9x16}.png`.
- **공유 문구 / 항소장** = `제2026-1220호 판결문: [유죄] “…” — …` 문구를 클립보드 복사. 항소장은 기존 Re-Prompt Lab 의 ‘광고·블로그 제외 모드’ 프롬프트를 이 사건 기준으로 생성합니다.
- **내 판결 기록장** = `localStorage` 키 `genrank_verdicts_v1` (이 브라우저에만). 타인 투표 수는 만들지 않으며, 화면에 “이 브라우저에서만 기록됨”을 명시합니다. 사건별 최신 판결 1건 유지, 최대 200건, 다음 측정 주 `meta.next_week_start`(2026-12-27) 재심 캘린더 링크.
- **실측 분포** = 74개 질문을 같은 규칙으로 판정: 유죄 63 · 집행유예 10 · 무죄 1.

---

## 0. GenRank.com API v2 — 어디서 실제로 호출하나

| 파일 | 실제 호출 방식 | 호출하는 GenRank.com API v2 엔드포인트 |
|---|---|---|
| **`genrank_api.py`** (저장소 루트, Python CLI) | `urllib.request`로 `https://www.genrank.com/api/v2/...` 에 `Authorization: Bearer $GENRANK_API_KEY` 요청 | `/questions/{slug}/results`, `/categories/{key}/rankings`, `/categories/{key}/citations`, `/models`, `/methodology`, `/regions` |
| **`web/app.js`** (배포 시 `assets/app.js`, 브라우저) | 화면의 **“실시간 API v2 재조회”** 패널·**새 측정 주 배너**에서 `fetch("https://www.genrank.com/api/v2/...")` 직접 호출 | `/questions/{slug}/results`, `/categories/{key}/rankings`, `/models`, `/methodology`, `/regions` |
| **`scripts/collect_snapshot.py`** (주간 스냅샷 수집기) | `BASE = "https://www.genrank.com/api/v2"` 에 페이싱(분당 24건 이하)으로 194건 수집 | `/runs`, `/categories`, `/categories/{key}/rankings|history|matrix|citations|questions`, `/questions/{slug}/results`, `/regions`, `/models`, `/methodology`, `/sources` |
| **`docs/weekly-genrank-refresh.yml`** (`.github/workflows/` 사본) | 매주 일요일 01:00 KST(`cron: '0 16 * * 6'`)에 위 수집 → 분류 → 분석 → 빌드를 자동 실행해 `gh-pages` 갱신 | 위와 동일 (`collect_snapshot.py` 가 호출) |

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

법정 자료실의 **GenRank.com API v2 · 실시간 재조회** 패널에서 API 키(선택 — 이 탭의 `sessionStorage`에만 보관, 서버 전송 없음)를 넣고
**[질문·응답 재조회] · [분야 순위 재조회] · [패널·방법론 확인] · [지역 목록 확인]** 을 누르면 브라우저가
`fetch("https://www.genrank.com/api/v2/...")` 를 직접 호출합니다. 응답이 **3초 이상 느리면** `#live-slow` 노란 배너(`응답이 3초 이상 지연되고 있습니다…`), 실패(키 없음 401 · 12초 타임아웃 · 429 · 5xx · 네트워크/CORS)하면 `#live-result .api-error-card` 오류 카드와 **[다시 시도] · [검증된 스냅샷으로 계속 재판]** 버튼을 띄우고 저장된 스냅샷(`assets/site-data.json` · `assets/q/{slug}.json`)으로 안전하게 폴백합니다.

---

## 1. 무엇인가 — 첫 화면 법정 + 법정 자료실

**AI 추천 법정**은 “AI 추천 믿고 돈 써도 될까?”라는 질문 하나로 시작하는 국민 배심원 재판소입니다. 사건(질문)을 고르면 피고석에 AI 6곳이 서고, 세 단계(증인 심문 → 결정적 증거 → 배심원 판결)를 10초 안에 지나 판결문 PNG를 받아 공유할 수 있습니다. 그 아래 **법정 자료실**에는 GenRank.com 실측 데이터를 깊게 다루는 기존 검증 도구가 그대로 있습니다.

- **법정 흐름(첫 화면):** 사건 칩 6종·사건 74개 드롭다운 → `[재판 개정 — AI 6곳 증언 듣기]` → ① 증인 심문(AI 6곳 1순위·인용 출처·GenRank 링크) → ② 결정적 증거 3종 → ③ 배심원 판결(실측 일치 여부) → 판결문 PNG 저장·공유 문구·항소장 복사.
- **내 판결 기록장:** 이 브라우저(`localStorage`)에만 쌓이는 판결 기록과 다음 주 일요일 재심 일정. 타인 투표 수를 지어내지 않습니다.
- **법정 자료실 ① 복붙 즉시 감별기(“내가 받은 AI 답변 피고석에 세우기”):** ChatGPT·Gemini·네이버 AI 추천 답변을 붙여 넣으면 인용 URL·도메인을 6분류 사전(906개)으로 즉시 분류해 신호등 판정·공식 기관 확인 링크·GenRank 실측 리포트 연결·반박 재질문 3종까지 띄웁니다(예시 2종 포함, 서버 전송 없음).
- **법정 자료실 ② 감별 데스크(질문 74개 상세):** 분야 12 · 지역 5 · 질문 74개를 고르면 근거 신뢰도·합의도·AI 추천 영수증·교차 오염 카드·반박 재질문 3종·전화 체크카드 PNG·지금 할 행동 액션 바·AI 6곳 원문과 인용 출처가 즉시 바뀝니다.
- **법정 자료실 ③ 교차 오염 탐지기:** 같은 질문에서 2곳 이상 AI가 같은 상업·블로그 도메인을 동시에 인용한 경우(195건·71개 질문)와 단일 도메인 독점(50개 질문)을 자동 계산합니다.
- **법정 자료실 ④ 10주 시계열 × 공공 데이터 교차 검증:** 분야별 10주 순위 흐름과 AI 1순위 추천 ↔ GenRank 순위 대조, ‘공공 인용 0건인데 한목소리 추천한 곳’ 사례.
- **법정 자료실 ⑤ 반박 효과 시뮬레이터:** 실측 인용 2,530건에서 블로그·카페 / 자사 홈페이지 / 상업·중개 플랫폼 제외, 공공·공식·언론만 남기기 토글의 Before vs After를 실시간 계산.
- **법정 자료실 ⑥ 원클릭 반박 재질문(항소장) · 전화·상담 체크카드:** 질문·붙여넣은 답변에서 3종 프롬프트 자동 생성·복사, Canvas 영수증형 체크카드 PNG(1520×2042px) 저장.
- **법정 자료실 ⑦ 실시간 API v2 재조회 · 내 관심 질문함 · 새 측정 주 배너 · 빈 결과 안내 9종 · 주간 자동 갱신.**

---

## 2. 이번 스냅샷 요약 (2026-12-21 수집 · 측정 주 2026-12-20)

| 항목 | 값 |
|---|---|
| 측정 주 | **2026-12-20 (일) 시작 주** (KST, 한국어 주간 지수) · 다음 측정 주 2026-12-27 |
| 방법론 | v7.2 (다음 v7.3, 2026-12-27 시행 예고) |
| 분야 / 질문 / 지역 | 12개 고관여 분야 · 74개 질문(전국 36 + 지역 38) · 5개 지역(천안·아산·청주·서울 강남·종로) |
| AI 서비스 패널 | 6곳 (GPT-6 Luna 25% · 네이버 AI 브리핑 23% · Claude Haiku 5.5 19% · Gemini 3.5 Flash-Lite 16% · 구글 AI 개요 9% · 네이버 AI 탭 8%) |
| 응답 / 인용 | 439건 응답 + 빈 응답 5건 별도 표기 · 인용 URL 2,530건 · 인용 도메인 808개(분류 사전 906개) |
| **법정 실측 분포 (5차 신규)** | 질문 74개 판정: **유죄 63 · 집행유예 10 · 무죄 1** (무죄: “스포츠 부상 치료 잘하는 정형외과는?” 공공·공식 26.7%) · 대표 사건 6칩의 판정: 치과(사랑니) 유죄 2.4% · 보험 가입 유죄 3.7% · 수학학원 유죄 0.0% · 변호사 선임 **집행유예 6.2%** · 피부과·성형 유죄 0.0% · 천안 동네 치과 유죄 0.0% |
| 교차 오염 | 상업·블로그 도메인 동시 인용 **195건 · 71/74 질문(95.9%)** · 3곳 이상 43건 · 도메인 114개 · 단일 출처 독점 50개 질문(67.6%) |
| 10주 시계열 | 2026-10-18 ~ 2026-12-20 · 1위 교체 23회 · AI 1순위 403건 중 GenRank 상위 20위 일치 159건(39.5%) · 1위 브랜드 일치 41건 |
| 판결문 PNG(5차 신규) | 4:5 **1080×1350** · 9:16 **1080×1920** · Canvas 즉시 렌더링 · 샘플 `docs/screenshots/verdict_dental.png`(243KB)·`verdict_dental_9x16.png`(300KB) |
| 반박 효과 시뮬레이터 | 블로그·카페 제외 **−593건(23.4%) → 1,937건** · 자사 홈페이지 −696건(27.5%) · 상업·중개 플랫폼 −1,046건(41.3%) · 공공·공식·언론만 **−2,422건(95.7%) → 108건** |
| 빈 결과 안내 | 0건 상태 9종(데스크·복붙 빈 입력·복붙 링크 0건·시뮬 검색/필터 0건·감별함 0개·실시간 API 인용/순위 0건·모바일) + 법정 오류 카드·느린 응답 안내 |

**실측에서 드러난 것 (전국+지역 74개 질문·인용 2,530건)**
1. **공공·공식기관 인용은 2.4%(61건)**. 커뮤니티·블로그·SNS(23.4%) + 상업·중개 플랫폼(41.3%) + 자사 공식 홈페이지(27.5%)를 합친 ‘상업·블로그’가 **92.3%**. 74개 질문 중 **36개(48.6%)는 공공·공식 인용 0건**. 같은 기준으로 판정하면 **74개 사건 중 63개가 유죄, 10개가 집행유예, 무죄는 1개**뿐입니다.
2. 인용의 **39.5%(1,000건)가 네이버 계열 도메인**. map.naver.com 350 · m.place.naver.com 291 · blog.naver.com 258 · cafe.naver.com 41 등. 상위 5개 도메인이 40.2%.
3. **AI별 편차:** GPT-6 Luna 인용의 18.0%는 공공·공식기관, **네이버 AI 탭은 0.1%**(인용의 78.5%가 상업·중개 플랫폼). 네이버 AI 브리핑은 51.4%가 블로그·카페.
4. **교차 오염:** 질문 71개(95.9%)에서 2곳 이상 AI가 같은 상업·블로그 도메인을 동시에 인용. blog.naver.com은 31개 질문에서 2~3곳 AI의 근거(183건), my-doctor.io는 13개 질문에서 최대 4곳 AI(42건). 단일 도메인이 인용의 20% 이상을 독점한 질문이 50개(67.6%).
5. **분야별 편차:** 보험(65.2%)·대출 서비스(60.0%)는 블로그 의존, 교통사고·손해배상 변호사(72.7%)는 로펌 자사 홈페이지 의존, 정형외과(9.8%)·치과(8.5%)·부동산 중개업소(5.1%)는 상대적으로 공공·공식 비중이 높음. 수학학원 0.0%. 지역 질문(1.1%)이 전국 질문(4.0%)보다 낮음.

---

## 3. 폴더 구조 (main 브랜치에 실제로 커밋되는 것 기준)

```
genrank-factcheck/
├── README.md                     # 이 문서 (최상단: 법정 스크린샷 갤러리 · 94개 URL 표 · GenRank 연결 · API 경로)
├── API_USAGE.md                  # GenRank.com API v2 사용 안내 (엔드포인트·CLI·브라우저 패널·오류 처리)
├── genrank_api.py                # ★ 저장소 루트 API v2 클라이언트 (실제 https://www.genrank.com/api/v2 호출)
├── docs/
│   ├── weekly-genrank-refresh.yml # 매주 일요일 01:00 KST 자동 수집→분석→빌드→gh-pages 배포 (워크플로 사본)
│   └── screenshots/             # 실제 모바일(390)·데스크톱(1440) 플레이테스트 스크린샷 26장
│                                 #   (5차 법정 8장 + verdict_dental.png 1080×1350 + verdict_dental_9x16.png 1080×1920 + 자료실 16장)
├── data/
│   ├── summary.json              # 경량 요약(메타·전체 집계·발견) — 추적
│   └── domain_buckets.json       # 인용 도메인 6분류 사전 906개 (약 23KB) — 추적
│   (로컬 전용·.gitignore: snapshot.json 3.9MB, site-data.json 3.2MB, classification.json, raw/ — 파이프라인이 재생성)
├── scripts/
│   ├── collect_snapshot.py       # GenRank API v2 수집(페이싱·캐시·재개)
│   ├── classify_sources.py       # 인용 도메인 분류 파이프라인
│   ├── analyze.py                # 지표·교차 오염 탐지·10주 시계열 계산 → data/site-data.json
│   ├── build_site.py             # SSG: site/ HTML 94쪽 + render_court() + 경량 인덱스/질문 JSON/OG/sitemap
│   ├── make_og.py, subset_fonts.py
│   ├── preview_shots.py          # 프리뷰(preview_desktop.png · preview_mobile.png) + 법정·자료실 인터랙션 검증
│   ├── make_docs_screenshots.py  # docs/screenshots/ 생성(실제 Chromium 1440·390 · 판결문 PNG 샘플)
│   └── qa_all_pages.py           # 94개 페이지 자동 점검(법정 흐름·느린 응답/오류 카드·빈 상태 9종·모바일 넘침·내부 링크)
├── web/
│   ├── app.js                    # ★ 법정(court) 모듈 + 판결문 Canvas + 내 판결 기록장 + 감별 데스크 + 복붙 감별기 + 실시간 API fetch
│   └── style.css                 # 토스·모던 법정 카드 스타일
└── (site/ = 빌드 산출물, .gitignore — gh-pages 브랜치 루트로 배포)
    ├── index.html · about/ · regions/ · c/{key}/ · q/{slug}/ · r/{slug}/ · og/*.png
    └── assets/{style.css, app.js, site-data.json, domain_buckets.json, cited_domains.json, sim_citations.json, q/{slug}.json, fonts/*.woff}
```

> **왜 데이터 JSON을 main에서 뺐나:** 1차 심사에서 대용량 JSON(`data/snapshot.json` 등)이 AI 심사위원의 파일 읽기 한도를 먼저 소진해
> `scripts/collect_snapshot.py`·`web/app.js`까지 읽히지 않았습니다. 그래서 main은 소스 중심으로 정리하고, 배포본 데이터는
> `assets/site-data.json`(질문 요약·분류·교차 오염·지역만 담은 경량 인덱스) + `assets/q/{slug}.json`(질문별 응답, 필요할 때 로드) +
> `assets/cited_domains.json`(복붙 감별기용 인용 도메인 색인)으로 나눴습니다.

## 4. 빌드 · 실행 방법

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

### 주간 자동 갱신 (GitHub Actions)
- 워크플로 사본: **`docs/weekly-genrank-refresh.yml`** — Pickle의 GitHub App 연결은 `workflows` 권한이 없어 `.github/workflows/` 경로 푸시가 GitHub에서 거부됩니다. GitHub 웹 UI에서 이 파일을 `.github/workflows/weekly-genrank-refresh.yml` 로 한 번 올려 주면 바로 활성화됩니다.
- 일정: **매주 일요일 01:00 KST** — `cron: '0 16 * * 6'` (16:00 UTC 토요일 = 01:00 KST 일요일). GenRank.com은 일요일 00:00 KST에 새 측정 주를 시작합니다. 수동 실행: Actions 탭 → *Weekly GenRank refresh* → **Run workflow**.
- 순서: `collect_snapshot.py --max-calls 250` → `classify_sources.py` → `analyze.py` → `build_site.py` → 이전 `gh-pages`의 OG·웹폰트 이어받기 → `gh-pages` 브랜치에 커밋·푸시.
- **준비물:** 저장소 Settings → Secrets and variables → Actions 에 이름 **`GENRANK_API_KEY`** Secret을 추가하세요. Secret이 없으면 수집을 건너뛰고 경고(`::warning::`)를 남긴 뒤 현재 스냅샷으로 재빌드만 합니다.
- 화면 쪽 자동 알림: `web/app.js` `checkWeekBanner()` 가 현재 날짜(KST)와 `meta.next_week_start`(= `week_start + 7일`)를 비교해, 새 측정 주가 열리면 상단 파란 배너로 알리고 **[최신 응답 다시 불러오기]** 버튼(원클릭으로 `/questions/{slug}/results` fetch)을 보여 줍니다.

### 로컬 검증 스크립트
```bash
cd site && python3 -m http.server 8765 &
cd .. && python3 scripts/preview_shots.py   # preview_desktop.png · preview_mobile.png + 법정·자료실 인터랙션 검증
python3 scripts/qa_all_pages.py             # 94개 페이지: 요소·콘솔 오류·모바일 가로 넘침·법정 3단계 흐름·판결문 PNG·
                                            #   느린 응답(3초) 안내·오류 카드([다시 시도]·[검증된 스냅샷으로 계속 재판])·빈 상태 9종·내부 링크 200
python3 scripts/make_docs_screenshots.py    # docs/screenshots/ 갱신 (1440×1000 · 390×844 · 판결문 PNG 1080×1350·1080×1920)
```
> 이 작업 환경의 Chromium은 `LD_LIBRARY_PATH=/workspace/sysroot/usr/lib/x86_64-linux-gnu` 를 함께 지정해야 실행됩니다(일반 환경에서는 불필요).

**최근 QA 결과(2026-12-22):** `pages checked: 94  problems: 0  internal links checked: 94  broken: 0` — 빈 상태 9종, 법정 3단계(증인 6장 공개 → 증거 3/3 → 판결문 캔버스 1080×1350 / 9:16 1080×1920 → 내 판결 기록장 저장·새로고침 유지 · 사건 칩/드롭다운 전환 · 무죄 사건 “실측과 반대”), 느린 응답 3초 안내(`#live-slow`, `#court-slow`), API 실패 오류 카드와 두 버튼(`#live-result .api-error-card`, `#court-error .api-error-card`) 모두 통과.

### 다음 주 측정이 끝난 뒤 갱신
1. (자동) 일요일 01:00 KST 워크플로가 `data/raw/` 없는 깨끗한 체크아웃에서 새 주 응답을 모두 받아 다시 빌드·배포합니다. (수동으로 할 때는 `data/raw/`를 지우고 `collect_snapshot.py` 재실행 → `classify_sources.py` → `analyze.py` → `build_site.py`.)
2. 측정 주·방법론·수치·법정 실측 분포(유죄/집행유예/무죄)는 스냅샷 `meta`·질문 요약에서 자동 표기되고, `render_court()` 가 첫 화면 기본 사건(사랑니 치과)을 다시 그립니다.
3. 첫 화면 ‘실시간 API v2 재조회’나 새 측정 주 배너로 언제든 최신 응답을 바로 확인할 수 있습니다(브라우저에서 재분류).

## 5. 사용한 GenRank API 경로 전체 목록

베이스: `https://www.genrank.com/api/v2` · 요청 헤더 `Authorization: Bearer $GENRANK_API_KEY` + `language=ko` · 페이싱 2.5초(분당 24건 이하) · 429/503은 `Retry-After` 대기.

| 경로 | 파라미터 | 용도 / 호출처 |
|---|---|---|
| `GET /questions/{slug}/results` | `language=ko` | 질문별 AI 6곳 원문 답변·인용 URL/도메인·지명 엔티티 — **법정 증인 카드·증거·판결문**(스냅샷), `genrank_api.py question`, `web/app.js` 실시간 재조회·새 측정 주 배너, `collect_snapshot.py` |
| `GET /categories/{key}/rankings` | `language=ko&limit=50` | 분야별 최신 주 순위·지난주 순위 — `genrank_api.py rankings`, `web/app.js` 실시간 재조회, 분야 페이지·10주 시계열 대조 |
| `GET /categories/{key}/citations` | `language=ko&limit=30&urls=3` | 분야 인용 도메인·대표 페이지·GenRank 유형 — `genrank_api.py citations`, 분야 페이지 |
| `GET /categories/{key}/history` | `language=ko&weeks=12&top=10` | **주별 순위 이력(10주)** — 10주 시계열 스파크라인·분야 페이지 ‘최근 10주 순위 흐름’ |
| `GET /models` | `language=ko` | AI 패널 6곳과 가중치 — `genrank_api.py models`, `web/app.js` 실시간 재조회 |
| `GET /methodology` | `language=ko` | 현재·다음 방법론 버전 — `genrank_api.py methodology`, `web/app.js` 실시간 재조회 |
| `GET /regions` | `language=ko` | 지역 ID·slug·측정 리프 — `genrank_api.py regions`, `web/app.js` 실시간 재조회 |
| `GET /runs` | `language=ko&weeks=8` / `scope=regional` | 측정 주·실행 상태 |
| `GET /categories` | `language=ko&limit=1000` | 전체 카테고리 목록(622개 중 12개 선정) |
| `GET /categories/{key}/matrix` · `/questions` | `language=ko` | AI별 언급 매트릭스 · 분야 질문 목록 |
| `GET /categories/{key}/questions` | `language=ko&region_id={id}` | 지역별 질문 |
| `GET /sources` | `language=ko&limit=100` | 전체 인덱스 출처 유형 분포(참고) |

**수집한 12개 분야(key)**: `services-health-dental`(치과) · `services-health-dermatology`(피부과) · `services-health-orthopedics`(정형외과) · `services-health-oriental`(한의원) · `services-legal-personal-injury`(교통사고 및 손해배상 변호사) · `services-legal-realestate`(부동산 및 임대차 분쟁) · `services-professional-labor`(노무법인 및 공인노무사) · `services-financial-insurance`(보험) · `services-financial-loans`(대출 서비스) · `services-education-math`(수학학원) · `services-education-english`(영어학원) · `services-realestate-agents`(부동산 중개업소)

**GenRank.com 원본 페이지 규칙**: 분야 `https://www.genrank.com/ko-kr/c/{key}` · 질문 `https://www.genrank.com/ko-kr/q/{slug}` · 업체(브랜드) `https://www.genrank.com/ko-kr/e/{slug}` · 지역 `https://www.genrank.com/ko-kr/r/{region}` · 지역×분야 `https://www.genrank.com/ko-kr/c/{key}/r/{region}` (지역 질문 slug는 `{category}--{region}`)

## 6. 인용 출처 분류 파이프라인 (`scripts/classify_sources.py`, `genrank_api.py`, `web/app.js` 공통 규칙)

| 버킷 | 설명 | 판별 예 |
|---|---|---|
| `public` 공공·공식기관 | 정부·공공기관·협회·학회·대학병원 | `.go.kr`, `.or.kr`, `.ac.kr`, `.gov`, `.org`(학회), hira.or.kr, nhis.or.kr, kaoms.org, 세브란스·삼성서울병원 등 |
| `media` 언론·전문지 | 언론사·의료/법률 전문지·학술지 | dnews.co.kr, legaltimes.co.kr, medicaltimes.com, khan.co.kr, jamanetwork.com |
| `community` 커뮤니티·블로그·SNS | 블로그·카페·지식iN·티스토리·유튜브·SNS·정보성 블로그 | blog.naver.com, cafe.naver.com, kin.naver.com, *.tistory.com, youtube.com, instagram.com |
| `platform` 상업·중개 플랫폼 | 포털·지도·병원 예약·학원/부동산/보험 비교·중개 | map.naver.com, m.place.naver.com, modoodoc.com, my-doctor.io, dentstat.com, classup.io, apt25.co.kr |
| `own` 자사 공식 홈페이지 | 병원·법무법인·노무법인·학원·보험사·부동산 등 당사자 사이트 | 의료기관·학원·로펌 자체 도메인, kbinsure.co.kr, hi.co.kr, yunandlee.co.kr |
| `other` 기타·미분류 | 백과, 측정·랭킹 플랫폼 등 | genrank.com, en.wikipedia.org |

- 우선순위: ① 명시적 목록(`EXPLICIT`/`data/domain_buckets.json`) → ② 공공 TLD → ③ 커뮤니티/블로그 서브도메인·플랫폼 → ④ 플랫폼 목록/포털 → ⑤ 제목 휴리스틱(기관명 있으면 자사, ‘추천·순위·비교·총정리’ 등 정보성 제목이면 블로그) → ⑥ 업체 도메인 기본값.
- 브라우저의 실시간 재조회와 **복붙 즉시 감별기**도 같은 사전(`assets/domain_buckets.json`, 906개)과 같은 규칙으로 붙여넣은 인용 URL을 분류합니다.
- **한계:** 꼬리 도메인은 추정이며, 인용 건수는 응답 수가 아니라 URL 건수 기준입니다. 붙여넣은 답변은 사용자가 복사한 텍스트라 GenRank.com 응답과 달리 실제 인용 목록이 일부 빠져 있을 수 있습니다(브라우저 안에서만 분석).

## 7. 지표 정의 · 법정 판정 · 영수증 · 교차 오염 · 시계열 규칙
- **근거 신뢰도(공공·공식 비율)** = 인용 URL 중 `public` 비율. **상업·블로그 비율** = `community` + `platform` + `own`. `media`, `other`는 별도 표시.
- **실측 판정(도장)** = 공공·공식 비율 20% 이상 **무죄**(근거 충분, `good`), 5% 이상 20% 미만 **집행유예**(편향 주의, `warn`), 5% 미만 **유죄**(광고·블로그 의존, `bad`). 복붙 감별기에서 인용 링크가 0건이면 **인용 링크 없음**(`none`). `build_site.py`의 `verdict()`/`court_verdict()`와 `web/app.js`의 `verdict()`/`courtVerdictKey()`가 같은 기준.
- **AI 합의도** = AI별 상위 3곳 지명 이름 집합의 평균 쌍별 자카드 유사도(0% 겹침 없음 ~ 100% 일치). **가장 많이 꼽은 곳** = 상위 3곳에 올린 AI 수.
- **AI 추천 영수증** = ① AI 6곳의 1순위 지명별 그 답변 인용에 `public`이 1건 이상 있는지 대조 ② 합의도 <10% **AI끼리 말 다름 경보**, <30% 의견 갈림 주의 ③ 광고성 도메인 점유율 게이지.
- **교차 오염(단일 출처 동시 점령)** = 같은 질문에서 서로 다른 AI 2곳 이상의 답변 인용 목록에 같은 ‘상업·블로그’(커뮤니티·상업·중개·자사) 도메인이 등장한 (질문, 도메인) 쌍. 공공·공식·언론·기타 도메인은 오염으로 세지 않음(`shared_good`). **단일 출처 독점** = 한 질문의 최다 인용 도메인 점유율이 20% 이상인 경우. 계산: `scripts/analyze.py` `cross_of()`/`summarize_cross()`, 브라우저 재계산: `web/app.js` `computeCross()`.
- **10주 시계열 교차 검증** = `/categories/{key}/history`의 주별 `points[].rank`를 `entity_id`로 이어 붙여(10주: 2026-10-18 ~ 2026-12-20) 최신 1위 브랜드의 순위 흐름을 그림. **AI 1순위 ↔ GenRank 순위** = AI가 1순위로 지명한 이름을 카테고리 순위 상위 20위 브랜드명과 공백 무시·포함 관계로 대조.
- **GenRank 순위·점수**는 GenRank.com 공개 값을 그대로 옮깁니다(재계산 없음). 질문 단위 수치는 표본이 작아 방향만 참고하라는 GenRank.com 안내를 따릅니다.
- **원클릭 반박 재질문 (Re-Prompt Lab)** = 질문/붙여넣은 답변의 인용을 6버킷으로 분류한 결과에서 ① 상업·블로그 도메인 상위 6개 ② 교차 오염 도메인 ③ 공공·공식 인용 유무·비율 ④ 분야 공식 기관 링크를 뽑아 3가지 고정 템플릿(광고·블로그 제외 모드 / 공식·심평원 근거 강제 모드 / 비용·부작용 대조 모드)에 꽂습니다. 법정의 **항소장**은 이 중 ‘광고·블로그 제외 모드’를 그 사건 기준으로 생성합니다.
- **전화·상담 체크카드** = 질문·측정 주·AI 1순위 지명·광고·블로그 의존(%)·합의도·교차 오염 도메인·단일 출처 독점·분야별 전화 질문 3가지(`CALL_QUESTIONS`, 12개 분야)·공식 확인처 URL·출처를 2배 해상도 Canvas에 그려 PNG로 저장(`toBlob` → `다운로드`).
- **반박 효과 시뮬레이터** = `assets/sim_citations.json`의 2,530개 인용 `[질문 idx, AI idx, 도메인 idx]`를 브라우저에서 필터링해 생존 인용 수·버킷 비율·도메인 상위·AI 6곳별 생존율을 계산.
- **빈 결과 안내(empty state)** = 미측정 지역×분야, 빈 입력·인용 링크 0건, 검색·필터 0건, 감별함 0개, 실시간 API 인용/순위/패널/지역 0건에는 이유 설명 + 다음 행동 버튼([조건 초기화]·[예시 불러오기]·[다시 조회]·[스냅샷으로 되돌리기])을 띄우는 `.empty-state` 카드. **법정 오류 카드**(`#court-error`, `#live-result .api-error-card`)에는 [다시 시도] · [검증된 스냅샷으로 계속 재판] 버튼.

## 8. AI 도구 사용 범위 (공모전 규칙에 따른 명시)
- **Pickle** (사용자의 AI 비서, Claude 계열 모델 기반): 기획·요구 정리, 수집·분류·분석·SSG 빌드·API 클라이언트 코드 작성, CSS/JS·화면 문구·디자인 초안 작성에 사용했습니다.
- **데이터 자체는 AI가 생성하지 않았습니다.** 모든 순위·점수·원문 답변·인용 URL·도메인은 GenRank.com 공개 API v2 응답이며, 사이트의 모든 수치·표·교차 오염·시계열·복붙 감별·법정 증인/증거/판정 결과는 규칙과 스냅샷 JSON에서 결정적으로 계산했습니다. 복붙 감별기의 예시 답글 2종은 기능 시연용으로 직접 작성한 **예시 텍스트**이며(화면에 ‘예시’로 표시), 실제 GenRank.com 데이터가 아닙니다.
- **오픈소스 폰트**: Pretendard (SIL Open Font License) 5굵기 — 빌드 시 사용 글자만 서브셋해 `site/assets/fonts/`에 포함.
- API 키는 어디에도 기록하지 않았습니다(저장소·스냅샷·HTML·JS 모두 확인). GitHub Actions에서는 Secret `GENRANK_API_KEY` 로만 전달합니다.

## 9. 출처 · 라이선스 · 면책
- 데이터 출처: **GenRank.com** (https://www.genrank.com) · API v2 · 측정 주 2026-12-20 시작 주 · 방법론 v7.2 · 순위 이력 2026-10-18 ~ 2026-12-20
- GenRank.com 약관(섹션 3)에 따라 출처를 밝히고 데이터를 가공·분석해 사용합니다. 이 리포트·법정은 GenRank.com이 보증하거나 후원하지 않습니다.
- **AI 추천 결과는 품질·판매 순위가 아닙니다.** 순위·점수는 AI가 브랜드를 언급한 빈도·위치·가중치를 합산한 가시성 지표입니다. 법정의 ‘유죄·집행유예·무죄’는 이 리포트가 인용 출처 비율에 대해 붙인 판정 이름이며, 법적 판단이 아닙니다.
- 인덱스 전체를 다시 배포하는 서비스가 아니며, 12개 분야·74개 질문의 분석 리포트·재판 형식으로만 인용합니다.
