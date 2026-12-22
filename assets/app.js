/* AI 추천 법정 — AI 6곳 증언 대조·국민 판결소 (5차 대개편)
 *
 * - 첫 화면 법정: 사건 선택 → ① 증인 심문(AI 6곳) → ② 결정적 증거 제출 → ③ 배심원 판결 → 판결문 PNG(1080×1350 / 9:16)
 * - 법정 자료실: 복붙 즉시 감별기 · 감별 데스크 · 교차 오염 · 10주 시계열 · 시뮬레이터 · 체크카드 · 반박 재질문 · 실시간 API v2
 * - 정적 스냅샷: assets/site-data.json(경량 인덱스) + assets/q/{slug}.json(질문별 AI 응답·인용)
 * - 실시간 재조회: 브라우저에서 https://www.genrank.com/api/v2 로 직접 fetch()
 *   (/questions/{slug}/results, /categories/{key}/rankings, /models, /methodology, /regions)
 *   API 키는 선택이며 이 탭의 sessionStorage에만 머묾 · 서버 전송 없음.
 *   느린 응답(3초 이상) 안내 · 실패(키 없음 401 · 12초 타임아웃 · 429 · 5xx · 네트워크/CORS) 오류 카드
 *   + [다시 시도] · [검증된 스냅샷으로 계속 재판] 버튼을 한국어로 보여 주고 스냅샷으로 폴백.
 */
(function () {
  "use strict";

  var API_BASE = "https://www.genrank.com/api/v2";
  var DATA_VER = "20261222e";
  var STORE_GAMHAM = "genrank_gamham_v1";
  var STORE_VERDICTS = "genrank_verdicts_v1";
  var SESSION_KEY = "genrank_api_key";
  var LIVE_TIMEOUT_MS = 12000;
  var SLOW_NOTICE_MS = 3000;
  var COURT_TIMEOUT_MS = 12000;
  var BUCKET_ORDER = ["public", "media", "community", "platform", "own", "other"];
  var DEFAULT_LABELS = {
    public: "공공·공식기관", media: "언론·전문지", community: "커뮤니티·블로그·SNS",
    platform: "상업·중개 플랫폼", own: "자사 공식 홈페이지", other: "기타·미분류"
  };
  var DEFAULT_SHORT = {
    public: "공공·공식", media: "언론·전문지", community: "커뮤니티·블로그",
    platform: "상업·중개", own: "자사 홈페이지", other: "기타"
  };
  var CC_FONT = '"Pretendard KR", "Noto Sans CJK KR", "Malgun Gothic", "Noto Sans KR", sans-serif';
  var DEFAULT_CALL_QUESTIONS = [
    "총비용(부대 비용 포함)이 얼마이고, 추가로 붙는 비용은 무엇인가요?",
    "공식 기관에 등록·자격이 확인되는 곳인지 등록 번호를 알려 주세요.",
    "계약·해지·환불 조건과 위험·불이익은 어떻게 되나요?"
  ];
  var PUBLIC_ORG_HOSTS = { "kaoms.org": 1, "kperio.org": 1, "koreanmedicine.org": 1, "aafp.org": 1 };
  var COMMUNITY_HOSTS = {
    "blog.naver.com": 1, "cafe.naver.com": 1, "kin.naver.com": 1, "m.blog.naver.com": 1, "m.cafe.naver.com": 1,
    "youtube.com": 1, "m.youtube.com": 1, "instagram.com": 1, "facebook.com": 1, "threads.net": 1, "x.com": 1,
    "twitter.com": 1, "brunch.co.kr": 1, "dcinside.com": 1, "clien.net": 1, "ppomppu.co.kr": 1
  };
  var PLATFORM_HOSTS = {
    "map.naver.com": 1, "m.place.naver.com": 1, "place.naver.com": 1, "naver.me": 1, "booking.naver.com": 1,
    "map.kakao.com": 1, "place.map.kakao.com": 1, "local.kakao.com": 1, "daangn.com": 1, "karrotmarket.com": 1,
    "modoodoc.com": 1, "my-doctor.io": 1, "dentstat.com": 1, "cashdoc.me": 1, "classup.io": 1, "apt25.co.kr": 1,
    "banksalad.com": 1, "academy.prompie.com": 1, "academy.hakwonsin.co.kr": 1, "goodoc.co.kr": 1,
    "doctornow.co.kr": 1, "teamo.kr": 1, "ddocdoc.com": 1
  };
  var INFO_RE = /(순위|비교|총정리|후기|어디가|랭킹|체크리스트|모음|꿀팁|BEST\s*\d|TOP\s*\d|TOP\d|\d+곳|\d+개|가이드|정리해|선택\s*기준|고르는\s*법|추천\s*(사이트|top|TOP|best|BEST)|베스트|정보\s*공유)/;
  var PROVIDER_RE = /(의원|병원|한의원|한방병원|치과|피부과|정형외과|이비인후과|성형외과|클리닉|법무법인|법률사무소|노무법인|변호사|노무사|세무사|회계사|학원|어학원|교습소|공인중개|부동산중개|개업공인중개|학원비|진료|상품안내|원장|전문의|어학|잉글리시|잉글리쉬|수학|과외|상가|분양)/;
  var INSTITUTION_RE = /(법무법인|법률사무소|노무법인|노무사\s*사무소|한의원|한방병원|의원|병원|클리닉|학원|어학원|교습소|공인중개사\s*사무소)/;

  var scriptEl = document.currentScript;
  var ROOT = (scriptEl && scriptEl.src) ? scriptEl.src.replace(/assets\/app\.js(\?.*)?$/, "") : "";

  var DATA = null;        // assets/site-data.json 인덱스
  var Q_CACHE = {};       // slug -> responses[]
  var BUCKETS = null;     // domain -> bucket 사전 (domain_buckets.json)
  var LIVE = null;        // { slug, q, fetchedAt, endpoint, delta }
  var state = { cat: null, region: null, q: null };
  var keyMem = "";
  var toastTimer = null;
  var activeAbort = null;

  // ------------------------------------------------------------------ 유틸
  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }
  function pct(v) { return (Math.round(Number(v || 0) * 10) / 10) + "%"; }
  function safeUrl(u) { u = String(u || ""); return /^https?:\/\//i.test(u) ? u : "#"; }
  function byId(id) { return document.getElementById(id); }
  function labels() { return (DATA && DATA.meta && DATA.meta.bucket_labels) || DEFAULT_LABELS; }
  function shorts() { return (DATA && DATA.meta && DATA.meta.bucket_short) || DEFAULT_SHORT; }
  function shortLabel(b) { return shorts()[b] || b; }
  function fullLabel(b) { return labels()[b] || b; }

  function verdict(official) {
    var o = Number(official) || 0;
    if (o >= 20) return { key: "good", label: "근거 충분", chip: "chip-good" };
    if (o >= 5) return { key: "warn", label: "편향 주의", chip: "chip-warn" };
    return { key: "bad", label: "광고·블로그 의존", chip: "chip-bad" };
  }
  function signalBadge(v) {
    return '<span class="signal-badge signal-' + v.key + '"><i class="signal-dot" aria-hidden="true"></i>' + esc(v.label) + '</span>';
  }
  function gauge(buckets, total, extra) {
    if (!total) return "";
    var html = '<div class="gauge' + (extra ? " " + extra : "") + '" role="img" aria-label="인용 출처 분류 비율">';
    BUCKET_ORDER.forEach(function (b) {
      var n = buckets[b] || 0;
      if (!n) return;
      var w = (n / total * 100).toFixed(2);
      html += '<span class="seg seg-' + b + '" style="width:' + w + '%" title="' + esc(fullLabel(b)) + ' ' + n + '건 (' + (n / total * 100).toFixed(1) + '%)\"></span>';
    });
    html += "</div>";
    return html;
  }
  function legend(buckets, total) {
    var h = '<ul class="gauge-legend">';
    BUCKET_ORDER.forEach(function (b) {
      var n = buckets[b] || 0;
      var p = total ? (n / total * 100).toFixed(1) : "0.0";
      h += '<li><span class="dot seg-' + b + '"></span><span class="lg-name">' + esc(fullLabel(b)) + '</span>' +
        '<span class="lg-val num">' + p + '%</span><span class="lg-cnt num">' + n + '건</span></li>';
    });
    h += "</ul>";
    return h;
  }
  function toast(msg) {
    var el = byId("toast");
    if (!el) {
      el = document.createElement("div");
      el.id = "toast";
      el.className = "toast";
      el.setAttribute("role", "status");
      el.setAttribute("aria-live", "polite");
      document.body.appendChild(el);
    }
    el.textContent = msg;
    el.classList.add("is-show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.classList.remove("is-show"); }, 3600);
  }
  function objParticle(word) {
    var w = String(word || "").trim();
    if (!w) return "을(를)";
    var c = w.charCodeAt(w.length - 1);
    if (c < 0xAC00 || c > 0xD7A3) return "을(를)";
    return ((c - 0xAC00) % 28) ? "을" : "를";
  }
  function copyText(text, okMsg) {
    function fallback() {
      var ta = document.createElement("textarea");
      ta.value = text; ta.setAttribute("readonly", "");
      ta.style.position = "fixed"; ta.style.left = "-9999px";
      document.body.appendChild(ta); ta.select();
      var ok = false;
      try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
      document.body.removeChild(ta);
      if (okMsg) toast(ok ? okMsg : "복사하지 못했습니다. 텍스트를 직접 선택해 복사해 주세요.");
      return ok;
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text).then(function () { if (okMsg) toast(okMsg); return true; }, function () { return fallback(); });
    }
    return Promise.resolve(fallback());
  }

  // ------------------------------------------------------------------ 데이터 로드
  function ensureData() {
    if (DATA) return Promise.resolve(DATA);
    return fetch(ROOT + "assets/site-data.json?v=" + DATA_VER).then(function (r) {
      if (!r.ok) throw new Error("site-data HTTP " + r.status);
      return r.json();
    }).then(function (j) { DATA = j; return DATA; });
  }
  function withData(cb) {
    ensureData().then(function () { cb(); }).catch(function () {
      toast("데이터 파일을 불러오지 못했습니다. 잠시 후 다시 시도해 주세요.");
    });
  }
  function loadDomainBuckets() {
    if (BUCKETS) return Promise.resolve(BUCKETS);
    return fetch(ROOT + "assets/domain_buckets.json?v=" + DATA_VER).then(function (r) { return r.ok ? r.json() : {}; })
      .then(function (j) { BUCKETS = j || {}; return BUCKETS; }).catch(function () { BUCKETS = {}; return BUCKETS; });
  }
  function loadResponses(slug) {
    if (Q_CACHE[slug]) return Promise.resolve(Q_CACHE[slug]);
    return fetch(ROOT + "assets/q/" + encodeURIComponent(slug) + ".json?v=" + DATA_VER).then(function (r) {
      if (!r.ok) throw new Error("question HTTP " + r.status);
      return r.json();
    }).then(function (j) { Q_CACHE[slug] = (j && j.responses) || []; return Q_CACHE[slug]; });
  }
  function fullQuestion(slug) {
    return loadResponses(slug).then(function (resp) {
      var base = DATA.questions[slug];
      return Object.assign({}, base, { responses: resp });
    });
  }
  function currentSlug() {
    var el = document.querySelector("#report-body .report[data-slug]") || document.querySelector(".report[data-slug]");
    if (el) return el.getAttribute("data-slug");
    if (state.q) return state.q;
    return null;
  }
  function currentSummary(slug) {
    if (LIVE && LIVE.slug === slug && LIVE.q) return LIVE.q.summary;
    return DATA.questions[slug].summary;
  }

  // ------------------------------------------------------------------ AI 6곳 카드
  function aiCard(r, i) {
    var idx = (i + 1 < 10 ? "0" : "") + (i + 1);
    var isEmpty = r.status !== "ok";
    var h = '<li class="ai-card' + (isEmpty ? " is-empty" : "") + '">';
    h += '<header class="ai-head"><div class="ai-id"><span class="ai-rank">' + idx + '</span>' +
      '<div class="ai-title"><h4>' + esc(r.ko) + '</h4><p>' +
      (r.name && r.name !== r.ko ? esc(r.name) + ' · ' : '') + esc(r.provider) + ' · 가중치 ' + r.weight_pct + '%</p></div></div>';
    if (isEmpty) {
      h += '<div class="ai-chips"><span class="chip">응답 없음</span></div>';
    } else if (!r.n_citations) {
      h += '<div class="ai-chips"><span class="chip">인용 0건</span></div>';
    } else {
      var v = verdict(r.official_pct);
      h += '<div class="ai-chips"><span class="chip">인용 ' + r.n_citations + '건</span>' +
        '<span class="chip ' + v.chip + '">공공·공식 ' + pct(r.official_pct) + '</span>' +
        '<span class="chip">상업·블로그 ' + pct(r.commercial_pct) + '</span>' +
        (r.top_domain ? '<span class="chip">최다 인용 ' + esc(r.top_domain) + (r.top_domain_share != null ? " " + r.top_domain_share + "%" : "") + '</span>' : '') +
        '</div>';
    }
    h += '</header>';
    if (!isEmpty && r.n_citations) h += gauge(r.bucket_counts || {}, r.n_citations, "gauge-sm");
    if (isEmpty) {
      h += '<p class="ai-answer">이 질문에 ' + esc(r.ko) + ' 응답은 비어 있었습니다(GenRank.com 기록 상태: ' + esc(r.status) + ').</p>';
    } else {
      h += '<p class="ai-answer">' + esc(r.response_text) + '</p>';
    }
    if (r.entities && r.entities.length) {
      var ents = r.entities.slice(0, 12).map(function (e, k) { return (k + 1) + ". " + esc(e.name); }).join("  ·  ");
      h += '<p class="answer-ents"><b>답변에 나온 곳</b> (' + r.entities.length + '곳 중 상위 ' + Math.min(12, r.entities.length) + '): ' + ents + '</p>';
    }
    if (r.citations && r.citations.length) {
      h += '<ul class="cite-list">';
      r.citations.forEach(function (c) {
        var label = c.title && c.title !== c.domain ? c.title : c.domain;
        h += '<li><span class="tag tag-' + c.bucket + '">' + esc(shortLabel(c.bucket)) + '</span>' +
          '<a href="' + esc(safeUrl(c.url)) + '" target="_blank" rel="noopener nofollow">' + esc(label) + '</a>' +
          '<span class="dom">' + esc(c.domain) + '</span></li>';
      });
      h += '</ul>';
    } else if (!isEmpty) {
      h += '<p class="note">인용 출처가 기록되지 않았습니다.</p>';
    }
    h += '</li>';
    return h;
  }

  // ------------------------------------------------------------------ 지금 할 행동 액션 바
  function verifyLinksFor(catKey) {
    var map = (DATA && DATA.meta && DATA.meta.verify_links) || {};
    return map[catKey] || [{ label: "건강보험심사평가원 병원·약국 찾기", url: "https://www.hira.or.kr/ra/hosp/getHealthMap.do?WT.gnb=&pgmid=HIRAA030002010000", desc: "공공기관 공식 정보 확인" }];
  }
  function actionBarHTML(q, standalone) {
    var catName = (DATA.categories[q.category_key] && DATA.categories[q.category_key].name) || q.category_key;
    var links = verifyLinksFor(q.category_key);
    var vh = links.map(function (l) {
      return '<a class="verify-link" href="' + esc(l.url) + '" target="_blank" rel="noopener">' + esc(l.label) +
        ' <span class="ext" aria-hidden="true">↗</span></a><span class="verify-desc">' + esc(l.desc) + '</span>';
    }).join("");
    var region = q.region_slug || "national";
    var liveBtn = standalone
      ? '<a class="act-btn" href="' + ROOT + 'index.html#cat=' + encodeURIComponent(q.category_key) + '&region=' + encodeURIComponent(region) + '&q=' + encodeURIComponent(q.slug) + '&live=1" data-act="live-link">GenRank API v2에 다시 묻기</a>'
      : '<button type="button" class="act-btn" data-act="live" data-slug="' + esc(q.slug) + '">GenRank API v2에 다시 묻기</button>';
    return '<section class="action-bar" aria-label="지금 할 행동" data-action-bar>' +
      '<p class="action-kicker">판정을 읽고 나면 — 지금 할 행동</p>' +
      '<div class="action-grid">' +
      '<div class="action-cell action-verify">' +
      '<p class="action-label"><span class="act-num">1</span>공신력 교차 확인 <span class="act-sub">' + esc(catName) + ' 분야 공식 기관</span></p>' +
      '<div class="verify-links">' + vh + '</div>' +
      '</div>' +
      '<div class="action-cell">' +
      '<p class="action-label"><span class="act-num">2</span>실시간 API v2 재조회</p>' + liveBtn +
      '<p class="act-hint">지금 이 질문을 GenRank.com에 다시 물어 재분류</p>' +
      '</div>' +
      '<div class="action-cell">' +
      '<p class="action-label"><span class="act-num">3</span>다시 볼 질문</p>' +
      '<button type="button" class="act-btn" data-act="save" data-slug="' + esc(q.slug) + '">내 감별함에 담기</button>' +
      '<p class="act-hint">저장하고 일요일 새 측정 주에 변화 확인</p>' +
      '</div>' +
      '<div class="action-cell">' +
      '<p class="action-label"><span class="act-num">4</span>공유하기</p>' +
      '<button type="button" class="act-btn" data-act="copy" data-slug="' + esc(q.slug) + '">팩트체크 요약 복사</button>' +
      '<p class="act-hint">판정·비율·출처를 공유용 텍스트로 복사</p>' +
      '</div>' +
      '</div></section>';
  }

  // ------------------------------------------------------------------ AI 추천 영수증
  function receiptModel(q) {
    var s = q.summary;
    var rows = [], backed = 0, named = 0;
    (q.responses || []).forEach(function (r) {
      if (r.status !== "ok") return;
      var top3 = r.top3 || [];
      if (!top3.length) return;
      named++;
      var hasPub = ((r.bucket_counts || {}).public || 0) > 0;
      if (hasPub) backed++;
      rows.push({ model: r.ko, top1: top3[0], hasPublic: hasPub });
    });
    var jac = s.agreement_jaccard;
    var agr;
    if (jac == null) agr = { key: "none", label: "비교 불가", text: "1순위를 지명한 AI가 2곳 미만입니다." };
    else if (jac < 10) agr = { key: "bad", label: "AI끼리 말 다름 경보", text: "합의도 " + jac + "% — 1순위가 서로 다른 " + s.distinct_top1 + "가지. AI들이 서로 다른 곳을 1순위로 꼽았습니다." };
    else if (jac < 30) agr = { key: "warn", label: "의견 갈림 주의", text: "합의도 " + jac + "% — 1순위가 서로 다른 " + s.distinct_top1 + "가지. AI마다 추천이 꽤 다릅니다." };
    else agr = { key: "good", label: "대체로 일치", text: "합의도 " + jac + "% — AI들이 비슷한 곳을 꼽았습니다." };
    return { rows: rows, backed: backed, named: named, agreement: agr, jac: jac };
  }
  function receiptHTML(q, meta) {
    var s = q.summary;
    var rm = receiptModel(q);
    var rowsHtml = rm.rows.length ? rm.rows.map(function (r) {
      var flag = r.hasPublic
        ? '<span class="rt-flag ok">공공·공식 인용 있음</span>'
        : '<span class="rt-flag no">공공·공식 인용 0건</span>';
      return '<li><span class="rt-model">' + esc(r.model) + '</span><span class="rt-name">' + esc(r.top1) + '</span>' + flag + '</li>';
    }).join("") : '<li class="receipt-note">1순위 지명 없음</li>';
    var warn;
    if (rm.named && rm.backed === 0) {
      warn = '<p class="receipt-warn"><strong>경고</strong> AI ' + rm.named + '곳이 1순위로 민 ' + rm.named + '곳 모두, 그 답변의 인용 출처에 공공·공식기관이 단 1건도 없습니다.</p>';
    } else if (rm.named) {
      warn = '<p class="receipt-ok">AI ' + rm.named + '곳이 1순위로 민 곳 중 공공·공식기관 인용이 1건 이상 있는 곳은 <strong>' + rm.backed + '곳</strong>입니다.</p>';
    } else {
      warn = '<p class="receipt-note">이 질문에는 AI가 1순위로 지명한 곳이 없습니다.</p>';
    }
    var agr = rm.agreement;
    var topdom = s.top_domain ? esc(s.top_domain) + " " + s.top_domain_share + "%" : "—";
    var consensus = s.consensus_entity
      ? esc(s.consensus_entity) + ' (지명한 AI ' + s.named_models + '곳 중 ' + s.consensus_models + '곳)'
      : '없음';
    return '<section class="receipt" aria-label="AI 추천 영수증 (근거 대조 영수증)"><div class="receipt-paper">' +
      '<header class="receipt-head"><div><p class="kicker">AI 추천 영수증 · 근거 대조 영수증</p>' +
      '<h3 class="receipt-title">“' + esc(q.text) + '”</h3>' +
      '<p class="receipt-no">NO. ' + esc(q.week_start) + ' · ' + esc(q.slug) + '</p></div></header>' +
      '<div class="receipt-block"><p class="receipt-label"><span>1</span>AI가 1순위로 민 곳 vs 실제 공공·공식 인용</p>' +
      '<ul class="receipt-top1">' + rowsHtml + '</ul>' + warn + '</div>' +
      '<div class="receipt-block"><p class="receipt-label"><span>2</span>AI끼리 말 다름 경보</p>' +
      '<p class="receipt-agree"><span class="receipt-stamp stamp-' + agr.key + '">' + esc(agr.label) + '</span>' +
      '<span class="receipt-agree-text">' + esc(agr.text) + '</span></p>' +
      '<p class="receipt-note">1순위가 서로 다른 수 ' + s.distinct_top1 + '곳 · 가장 많이 꼽은 곳 ' + consensus + '</p></div>' +
      '<div class="receipt-block"><p class="receipt-label"><span>3</span>광고성 도메인 점유율 게이지</p>' +
      '<p class="receipt-big"><span class="num">' + pct(s.commercial_share) + '</span> <span class="receipt-big-sub">가 광고·블로그(커뮤니티·상업·중개·자사)</span></p>' +
      gauge(s.buckets, s.total_citations, "gauge-lg") +
      '<p class="receipt-note">커뮤니티·블로그 ' + pct(s.community_share) + ' · 상업·중개 ' + pct(s.platform_share) + ' · 자사 홈페이지 ' + pct(s.own_share) +
      ' · 네이버 계열 ' + pct(s.naver_share) + ' · 최다 도메인 ' + topdom + '</p></div>' +
      '<footer class="receipt-foot"><span>총 인용 ' + s.total_citations + '건 · 공공·공식 ' + (s.buckets.public || 0) + '건(' + pct(s.official_share) + ')</span>' +
      '<span>출처: GenRank.com · 측정 주 ' + esc(q.week_start) + ' · AI 추천 결과는 품질·판매 순위가 아닙니다</span></footer>' +
      '</div></section>';
  }

  // ------------------------------------------------------------------ 리포트 본문(스냅샷·실시간 공용)
  function reportHTML(q, meta, opts) {
    opts = opts || {};
    var s = q.summary;
    var catName = (DATA.categories[q.category_key] && DATA.categories[q.category_key].name) || q.category_key;
    var reg = q.region_slug ? DATA.regions[q.region_slug] : null;
    var scopeKicker = (q.scope === "regional" ? (reg ? reg.label_full : "지역") + " 지역" : "전국") + " · " + catName;
    var v = verdict(s.official_share);
    var jacTxt = s.agreement_jaccard == null ? "—" : pct(s.agreement_jaccard);
    var consensus = s.consensus_entity
      ? esc(s.consensus_entity) + " · 지명한 AI " + s.named_models + "곳 중 " + s.consensus_models + "곳"
      : "상위 3곳에 지명된 곳 없음";
    var h = "";
    h += '<article class="report" data-slug="' + esc(q.slug) + '">';
    if (opts.live) {
      var lv = opts.live;
      h += '<div class="live-banner" role="status"><div><strong>실시간 API v2 응답</strong> · ' + esc(lv.fetchedAt) + ' 수신 · <code>GET ' + esc(lv.endpoint) + '</code>' +
        ' · 측정 주 ' + esc(lv.weekStart || q.week_start) + ' · 방법론 v' + esc(lv.methodologyVersion || q.methodology_version) +
        '<br><span class="live-banner-sub">저장된 스냅샷(측정 주 ' + esc(meta.week_start) + ') 대비 공공·공식 ' + (lv.delta.official >= 0 ? "+" : "") + lv.delta.official + '%p · 인용 ' + (lv.delta.total >= 0 ? "+" : "") + lv.delta.total + '건. 인용 출처는 브라우저에서 6버킷으로 다시 분류했습니다.</span></div>' +
        '<button type="button" class="btn btn-ghost btn-sm" data-act="restore">스냅샷으로 되돌리기</button></div>';
    }
    h += '<header class="report-head"><p class="kicker">' + esc(scopeKicker) + ' · 측정 주 ' + esc(q.week_start) + '</p>' +
      '<h2 class="report-q">“' + esc(q.text) + '”</h2>' +
      '<p class="meta-line">측정 주 <strong>' + esc(q.week_start) + '</strong> 시작 주 (KST) · 방법론 v' + esc(q.methodology_version) +
      ' · 출처 <a href="' + esc(q.genrank_url) + '" target="_blank" rel="noopener">GenRank.com 원본 질문·응답</a>' +
      ' · <a href="q/' + esc(q.slug) + '/index.html">이 질문의 단독 리포트</a>' +
      ' · <a href="c/' + esc(q.category_key) + '/index.html">' + esc(catName) + ' 분야 리포트</a>' +
      (q.scope === "regional" && reg ? ' · <a href="r/' + esc(q.region_slug) + '/index.html">' + esc(reg.label_full) + ' 지역 리포트</a>' : '') +
      '</p></header>';

    h += '<section class="report-verdict">';
    h += '<div class="verdict-main"><div class="signal-line">' + signalBadge(v) +
      '<span class="signal-caption">AI 6곳 답변의 근거는 <strong>' + esc(v.label) + '</strong>으로 판정됐습니다</span></div>' +
      '<p class="big-figure">공공·공식 <span class="num official">' + pct(s.official_share) + '</span> <span class="vs">대</span> 상업·블로그 <span class="num commercial">' + pct(s.commercial_share) + '</span></p>' +
      gauge(s.buckets, s.total_citations, "gauge-lg") + legend(s.buckets, s.total_citations) +
      '<p class="note">AI 6곳의 응답에 실제로 붙은 인용 URL ' + s.total_citations + '건을 분류했습니다. ‘상업·블로그’는 커뮤니티·블로그·SNS + 상업·중개 플랫폼 + 자사 공식 홈페이지의 합입니다. ' +
      '언론·전문지 ' + pct(s.media_share) + ', 기타 ' + pct(s.other_share) + '.</p></div>';
    h += '<div class="verdict-side"><p class="kicker">AI 6곳 합의도와 쏠림</p>' +
      '<p class="big-figure">합의도 <span class="num">' + jacTxt + '</span></p>' +
      '<p class="note">AI별 상위 3곳 지명 목록이 서로 얼마나 겹치는지(평균 쌍별 자카드 유사도)를 계산했습니다. 0%는 겹침 없음, 100%는 완전 일치입니다.</p>' +
      '<dl class="kv-list">' +
      '<div><dt>응답</dt><dd>' + s.answered_models + '/6곳</dd></div>' +
      '<div><dt>가장 많이 꼽은 곳</dt><dd>' + consensus + '</dd></div>' +
      '<div><dt>1순위가 서로 다른 수</dt><dd>' + s.distinct_top1 + '곳</dd></div>' +
      '<div><dt>인용 상위 도메인</dt><dd>' + (s.top_domain ? esc(s.top_domain) + ' ' + s.top_domain_share + '%' : '—') + '</dd></div>' +
      '<div><dt>네이버 계열 점유</dt><dd>' + pct(s.naver_share) + '</dd></div>' +
      '</dl></div>';
    h += '</section>';

    h += actionBarHTML(q, false);
    h += receiptHTML(q, meta);
    h += crossCardHTML(q);
    h += repromptHTML(q);
    h += checkcardHTML(q);

    if (!s.total_citations) {
      h += '<div class="empty-state" role="status"><p class="empty-title">이 응답에는 인용 URL이 0건입니다</p>' +
        '<p class="empty-body">GenRank.com API v2가 돌려준 AI 응답 ' + s.answered_models + '곳에 인용 출처가 하나도 기록되지 않았습니다. 출처 없는 추천은 검증할 수 없으니 공식 기관에서 직접 확인하고, 저장된 스냅샷 리포트로 되돌아가세요.</p>' +
        '<div class="empty-actions"><button type="button" class="btn btn-primary btn-sm" data-act="restore">저장된 스냅샷으로 되돌리기</button></div></div>';
    }

    h += '<section class="answers"><h3 class="sec-title"><span class="sec-en">AI 6곳 비교</span>AI 6곳 답변과 인용 출처</h3>' +
      '<p class="note">가중치 순입니다. 인용 출처 배지(공공·공식 / 언론·전문지 / 커뮤니티·블로그 / 상업·중개 / 자사 홈페이지 / 기타)는 감별기의 규칙 기반 분류이며, 링크는 GenRank.com 응답에 기록된 실제 인용 URL입니다.</p>' +
      '<ol class="ai-list">' + (q.responses || []).map(function (r, i) { return aiCard(r, i); }).join("") + '</ol></section>';
    h += '<p class="note">출처: GenRank.com · AI 추천 결과는 품질·판매 순위가 아닙니다 · 측정 주 ' + esc(q.week_start) + ' 시작 주 (KST) · 방법론 v' + esc(q.methodology_version) + '</p>';
    h += '</article>';
    return h;
  }

  function renderReport(q, opts) {
    var body = byId("report-body");
    if (!body) return;
    body.classList.remove("is-fresh");
    body.innerHTML = reportHTML(q, DATA.meta, opts);
    void body.offsetWidth;
    body.classList.add("is-fresh");
    drawCheckCard(q);
  }

  // ------------------------------------------------------------------ 감별 데스크(홈)
  function qOptionsFor(cat, region) {
    if (region === "national") {
      var c = DATA.categories[cat];
      return c ? c.question_slugs.map(function (s) { return { slug: s, text: DATA.questions[s].text }; }) : [];
    }
    var r = DATA.regions[region];
    var m = r && r.categories[cat];
    if (m && m.available) return [{ slug: m.slug, text: DATA.questions[m.slug].text }];
    return [];
  }
  function setOptions(sel, opts, chosen) {
    sel.innerHTML = "";
    opts.forEach(function (o) {
      var el = document.createElement("option");
      el.value = o.value; el.textContent = o.label;
      if (o.value === chosen) el.selected = true;
      sel.appendChild(el);
    });
  }
  function updateHash() {
    if (!window.history || !window.history.replaceState) return;
    window.history.replaceState(null, "", "#cat=" + encodeURIComponent(state.cat) + "&region=" + encodeURIComponent(state.region) + "&q=" + encodeURIComponent(state.q));
  }
  function sync(render) {
    var body = byId("report-body");
    var selCat = byId("sel-cat"), selRegion = byId("sel-region"), selQ = byId("sel-q");
    if (!body || !selCat) return;
    var qs = qOptionsFor(state.cat, state.region);
    if (!qs.length) {
      selQ.innerHTML = '<option value="">측정 문항 없음</option>';
      body.classList.remove("is-fresh");
      var regName = (DATA.regions[state.region] && DATA.regions[state.region].label_full) || state.region;
      var catName = (DATA.categories[state.cat] && DATA.categories[state.cat].name) || state.cat;
      body.innerHTML = '<div class="panel">' + emptyStateHTML(
        "이 지역·분야 조합은 아직 측정 문항이 없습니다",
        esc(regName) + " 지역의 “" + esc(catName) + "” 질문은 GenRank.com 지역 인덱스에 아직 없습니다(0건). 전국 지수에는 " + ((DATA.categories[state.cat] && DATA.categories[state.cat].question_slugs.length) || 0) + "개 질문이 있습니다.",
        '<button type="button" class="btn btn-primary btn-sm" data-empty="reset-desk">대표 상황(사랑니 발치 예약 전날 밤)으로 초기화</button>' +
        '<a class="btn btn-ghost btn-sm" href="c/' + esc(state.cat) + '/index.html">' + esc(catName) + ' 분야 리포트 보기</a>') + '</div>';
      updateHash();
      return;
    }
    if (!qs.some(function (o) { return o.slug === state.q; })) state.q = qs[0].slug;
    setOptions(selQ, qs.map(function (o) { return { value: o.slug, label: o.text }; }), state.q);
    if (LIVE && LIVE.slug !== state.q) LIVE = null;
    if (render) {
      var slug = state.q;
      body.setAttribute("aria-busy", "true");
      fullQuestion(slug).then(function (q) {
        if (state.q !== slug) return;
        body.removeAttribute("aria-busy");
        renderReport(q, (LIVE && LIVE.slug === slug) ? { live: LIVE } : {});
        refreshGamham();
      }).catch(function () {
        body.removeAttribute("aria-busy");
        body.innerHTML = '<div class="panel">' + emptyStateHTML(
          "질문 데이터를 불러오지 못했습니다",
          "잠시 후 다시 시도하거나 이 질문의 단독 리포트 페이지를 열어 주세요.",
          '<button type="button" class="btn btn-primary btn-sm" data-empty="reset-desk">대표 질문으로 초기화</button> <a class="btn btn-ghost btn-sm" href="q/' + esc(slug) + '/index.html">단독 리포트 열기</a>') + '</div>';
      });
    }
    updateHash();
    courtFromDesk(state.q);
  }

  // ------------------------------------------------------------------ 내 감별함 (localStorage)
  function loadGamham() {
    try {
      var raw = localStorage.getItem(STORE_GAMHAM);
      var arr = raw ? JSON.parse(raw) : [];
      return Array.isArray(arr) ? arr : [];
    } catch (e) { return []; }
  }
  function saveGamham(list) {
    try { localStorage.setItem(STORE_GAMHAM, JSON.stringify(list)); } catch (e) { /* 저장 불가(시크릿 모드 등) */ }
  }
  function fmtDateTime(iso) {
    try {
      var d = new Date(iso);
      var p = function (n) { return (n < 10 ? "0" : "") + n; };
      return d.getFullYear() + "." + p(d.getMonth() + 1) + "." + p(d.getDate()) + " " + p(d.getHours()) + ":" + p(d.getMinutes());
    } catch (e) { return ""; }
  }
  function nextWeekStart() {
    var w = (DATA && DATA.meta && (DATA.meta.next_week_start || DATA.meta.week_start)) || "";
    return w;
  }
  function updateCalendarLink(list) {
    var el = byId("gamham-cal");
    if (!el || !DATA) return;
    var next = nextWeekStart();
    var dt = next.replace(/-/g, "");
    var title = "GenRank 감별 결과 재확인" + (list.length ? " (" + list.length + "개 질문)" : "");
    var lines = list.map(function (it) {
      return "· " + it.text + " — 공공·공식 " + it.official_share + "% / 상업·블로그 " + it.commercial_share + "% (측정 주 " + it.week_start + ", 인용 " + it.total_citations + "건)";
    });
    lines.push("");
    lines.push("새 측정 주(" + next + " 00:00 KST)가 시작되면 내 감별함을 다시 열어 변화를 확인하세요.");
    lines.push((DATA.meta.site_url || "") + "/");
    el.href = "https://calendar.google.com/calendar/render?action=TEMPLATE&text=" + encodeURIComponent(title) +
      "&dates=" + dt + "T000000Z/" + dt + "T003000Z&details=" + encodeURIComponent(lines.join("\n"));
  }
  function refreshGamham() {
    var listEl = byId("gamham-list");
    if (!listEl || !DATA) return;
    var list = loadGamham();
    var countEl = byId("gamham-count");
    if (countEl) countEl.textContent = list.length + "개";
    updateCalendarLink(list);
    if (!list.length) {
      var sSlug = (DATA.questions && DATA.questions["health-dental-best-wisdom-tooth"]) ? "health-dental-best-wisdom-tooth" : Object.keys(DATA.questions || {})[0];
      var sq = (DATA.questions && sSlug) ? DATA.questions[sSlug] : null;
      listEl.innerHTML = sq ? ('<li class="gamham-empty empty-state"><p class="empty-title">아직 담긴 질문이 없습니다</p><p class="empty-body">대표 질문 1건을 원클릭으로 담아 다음 측정 주와 비교해 보세요.</p>' +
        '<div class="empty-actions"><button type="button" class="btn btn-ghost btn-sm gm-sample" data-gm="sample-add" data-slug="' + esc(sSlug) + '">＋ “' + esc(sq.text) + '” 담아보기 · 공공·공식 ' + pct(sq.summary.official_share) + ' 대 상업·블로그 ' + pct(sq.summary.commercial_share) + '</button></div></li>')
        : '<li class="gamham-empty empty-state"><p class="empty-title">아직 담긴 질문이 없습니다</p><p class="empty-body">감별 결과의 <strong>‘내 감별함에 담기’</strong>를 누르면 여기에 쌓입니다.</p></li>';
      return;
    }
    listEl.innerHTML = list.map(function (it) {
      var cur = DATA.questions[it.slug] ? DATA.questions[it.slug].summary : null;
      var v = verdict(it.official_share);
      var cmpHtml = "";
      if (cur) {
        var dOff = Math.round((cur.official_share - it.official_share) * 10) / 10;
        var dCom = Math.round((cur.commercial_share - it.commercial_share) * 10) / 10;
        var cls = dOff > 0 ? "up" : dOff < 0 ? "down" : "";
        var arrow = dOff === 0 ? "—" : (dOff > 0 ? "▲ " : "▼ ");
        var weekNote = (DATA.meta.week_start && it.week_start && DATA.meta.week_start !== it.week_start)
          ? '새 측정 주 ' + esc(DATA.meta.week_start) + ' 반영됨 — '
          : '지금 스냅샷 대비 ';
        cmpHtml = '<p class="gamham-cmp ' + cls + '">' + weekNote + '공공·공식 ' + (dOff === 0 ? "변화 없음" : (arrow + Math.abs(dOff) + "%p")) +
          ' (현재 ' + pct(cur.official_share) + ' 대 상업·블로그 ' + pct(cur.commercial_share) + ', ' + (dCom > 0 ? "+" : "") + dCom + '%p)</p>';
      }
      return '<li class="gamham-item">' +
        '<div class="gamham-item-main"><a href="q/' + esc(it.slug) + '/index.html">“' + esc(it.text) + '”</a>' +
        '<span class="gamham-item-meta">측정 주 ' + esc(it.week_start) + ' · 공공·공식 ' + pct(it.official_share) + ' 대 상업·블로그 ' + pct(it.commercial_share) +
        ' · 인용 ' + it.total_citations + '건 · 담은 때 ' + esc(fmtDateTime(it.saved_at)) + '</span>' + cmpHtml + '</div>' +
        '<div class="gamham-item-side"><span class="chip ' + v.chip + '">' + esc(v.label) + '</span>' +
        '<button type="button" class="gm-btn" data-gm="refresh" data-slug="' + esc(it.slug) + '">다시 담기</button>' +
        '<button type="button" class="gm-btn" data-gm="remove" data-slug="' + esc(it.slug) + '">빼기</button></div>' +
        '</li>';
    }).join("");
  }
  function saveToGamham(slug) {
    withData(function () {
      if (!DATA.questions[slug]) { toast("질문을 찾지 못했습니다."); return; }
      var meta = DATA.questions[slug];
      var s = currentSummary(slug);
      var isLive = !!(LIVE && LIVE.slug === slug);
      var item = {
        slug: slug, text: meta.text, category_key: meta.category_key, region_slug: meta.region_slug || null, scope: meta.scope,
        week_start: isLive ? (LIVE.weekStart || meta.week_start) : meta.week_start,
        saved_at: new Date().toISOString(),
        official_share: s.official_share, commercial_share: s.commercial_share, total_citations: s.total_citations,
        agreement_jaccard: s.agreement_jaccard, top_domain: s.top_domain || null,
        verdict: verdict(s.official_share).label, source: isLive ? "live" : "snapshot"
      };
      var list = loadGamham().filter(function (x) { return x.slug !== slug; });
      list.unshift(item);
      saveGamham(list);
      refreshGamham();
      toast("‘" + meta.text + "’" + objParticle(meta.text) + " 내 감별함에 담았습니다. 다음 측정 주(" + nextWeekStart() + " 일)에 다시 열어 변화를 확인해 보세요.");
    });
  }
  function exportGamhamJson() {
    withData(function () {
      var list = loadGamham();
      var payload = {
        exported_at: new Date().toISOString(),
        service: "AI 추천 감별기 (GenRank.com 스냅샷)",
        snapshot_week_start: DATA.meta.week_start,
        next_week_start: DATA.meta.next_week_start || null,
        source_url: (DATA.meta.site_url || "") + "/",
        items: list
      };
      var blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
      var a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "genrank-gamham-" + (DATA.meta.week_start || "export") + ".json";
      document.body.appendChild(a); a.click();
      setTimeout(function () { URL.revokeObjectURL(a.href); if (a.parentNode) a.parentNode.removeChild(a); }, 600);
      toast("내 감별함 " + list.length + "건을 JSON 파일로 내보냈습니다.");
    });
  }
  function gamhamText(list) {
    var lines = ["[AI 추천 감별기] 내 감별함 — 관심 질문 " + list.length + "건 (스냅샷 측정 주 " + ((DATA && DATA.meta.week_start) || "") + ", 출처: GenRank.com)"];
    list.forEach(function (it, i) {
      lines.push((i + 1) + ". “" + it.text + "” — 판정 " + it.verdict + " · 공공·공식 " + it.official_share + "% 대 상업·블로그 " + it.commercial_share + "% (인용 " + it.total_citations + "건, 측정 주 " + it.week_start + ")");
      lines.push("   " + (DATA && DATA.meta.site_url ? DATA.meta.site_url + "/q/" + it.slug + "/index.html" : "q/" + it.slug + "/index.html"));
    });
    lines.push("다음 측정 주: " + nextWeekStart() + " (일) 00:00 KST — 새 측정이 시작되면 다시 열어 변화를 확인하세요.");
    lines.push("AI 추천 결과는 품질·판매 순위가 아닙니다.");
    return lines.join("\n");
  }
  function summaryText(slug) {
    var meta = DATA.questions[slug];
    var s = currentSummary(slug);
    var v = verdict(s.official_share);
    var base = (DATA.meta.site_url || "").replace(/\/$/, "");
    var lines = [
      "[AI 추천 감별기] “" + meta.text + "”",
      "판정: " + v.label + " · 공공·공식 " + pct(s.official_share) + " 대 상업·블로그 " + pct(s.commercial_share) + " (인용 " + s.total_citations + "건)",
      "AI 6곳 합의도 " + (s.agreement_jaccard == null ? "—" : s.agreement_jaccard + "%") + " · 1순위가 서로 다른 수 " + s.distinct_top1 + "곳" +
        (s.top_domain ? " · 최다 인용 " + s.top_domain + " " + s.top_domain_share + "%" : "") + " · 네이버 계열 " + s.naver_share + "%",
      "측정 주 " + meta.week_start + " (KST) · 출처: GenRank.com · AI 추천 결과는 품질·판매 순위가 아닙니다",
      base + "/q/" + slug + "/index.html"
    ];
    return lines.join("\n");
  }

  // ------------------------------------------------------------------ 실시간 GenRank API v2
  function apiKey() { return keyMem || ""; }
  function loadKeyFromSession() {
    try { keyMem = sessionStorage.getItem(SESSION_KEY) || ""; } catch (e) { keyMem = ""; }
  }
  function setApiKey(v) {
    keyMem = v || "";
    try { if (keyMem) sessionStorage.setItem(SESSION_KEY, keyMem); else sessionStorage.removeItem(SESSION_KEY); } catch (e) { /* 메모리에만 유지 */ }
  }
  var liveSlowTimer = null;
  function liveSlowShow(on) {
    var el = byId("live-slow");
    if (el) el.hidden = !on;
  }
  function genrankFetch(path, params) {
    var qs = { language: "ko" };
    if (params) Object.keys(params).forEach(function (k) { qs[k] = params[k]; });
    var qstr = Object.keys(qs).map(function (k) { return encodeURIComponent(k) + "=" + encodeURIComponent(qs[k]); }).join("&");
    var url = API_BASE + path + "?" + qstr;
    var headers = { "Accept": "application/json" };
    if (apiKey()) headers["Authorization"] = "Bearer " + apiKey();
    var ctrl = (typeof AbortController !== "undefined") ? new AbortController() : null;
    if (ctrl) activeAbort = ctrl;
    // 느리면 3초 뒤에 “응답이 3초 이상 지연되고 있습니다…” 안내를 띄운다(안정성)
    liveSlowShow(false);
    if (liveSlowTimer) clearTimeout(liveSlowTimer);
    liveSlowTimer = setTimeout(function () { liveSlowShow(true); }, SLOW_NOTICE_MS);
    function stopSlow() { if (liveSlowTimer) { clearTimeout(liveSlowTimer); liveSlowTimer = null; } liveSlowShow(false); }
    var timer = setTimeout(function () { if (ctrl) ctrl.abort(); }, LIVE_TIMEOUT_MS);
    return fetch(url, { method: "GET", headers: headers, mode: "cors", cache: "no-store", signal: ctrl ? ctrl.signal : undefined })
      .then(function (res) {
        clearTimeout(timer);
        return res.text().then(function (txt) {
          stopSlow();
          var json = null, parseErr = null;
          try { json = txt ? JSON.parse(txt) : null; } catch (e) { parseErr = e; }
          if (!res.ok) {
            var msg = txt.slice(0, 160);
            if (json) {
              if (typeof json.error === "string") msg = json.error;
              else if (json.error && (json.error.message || json.error.code)) msg = json.error.message || json.error.code;
              else if (json.message) msg = json.message;
            }
            var err = new Error(msg || ("HTTP " + res.status));
            err.status = res.status;
            err.retryAfter = res.headers ? res.headers.get("Retry-After") : null;
            throw err;
          }
          if (!json) { var e2 = new Error("응답 본문을 JSON으로 읽지 못했습니다."); e2.kind = "parse"; throw e2; }
          return json;
        });
      }, function (err) {
        clearTimeout(timer);
        stopSlow();
        var e = new Error((err && err.message) || "network error");
        e.kind = (err && err.name === "AbortError") ? "timeout" : "network";
        throw e;
      });
  }

  function classifyDomain(domain, title) {
    var host = String(domain || "").toLowerCase().trim().replace(/\.$/, "");
    if (!host) return "other";
    if (BUCKETS && BUCKETS[host]) return BUCKETS[host];
    var h = host.replace(/^www\./, "");
    if (BUCKETS && BUCKETS[h]) return BUCKETS[h];
    var t = title || "";
    if (/\.(go\.kr|or\.kr|ac\.kr|gov|mil\.kr|re\.kr|edu|gouv\.fr|go\.jp|lg\.jp)$/.test(h) && !/\.org$/.test(h)) return "public";
    if (PUBLIC_ORG_HOSTS[h] || (/\.org$/.test(h) && h !== "en.wikipedia.org")) return "public";
    if (COMMUNITY_HOSTS[h] || /(^|\.)(tistory\.com|blogspot\.com|velog\.io|brunch\.co\.kr)$/.test(h) || /^(blog\.|cafe\.|kin\.|m\.blog\.|m\.cafe\.|m\.kin\.)/.test(h)) return "community";
    if (h.indexOf(".blog.") >= 0) return "community";
    if (PLATFORM_HOSTS[h] || /\.(naver\.com|daum\.net|kakao\.com)$/.test(h)) return "platform";
    if (/\.(vercel\.app|netlify\.app|pages\.dev|github\.io|creatorlink\.net|oopy\.io|imweb\.me|dothome\.co\.kr)$/.test(h)) {
      return (t && PROVIDER_RE.test(t) && !INFO_RE.test(t)) ? "own" : "community";
    }
    if (t) {
      if (INFO_RE.test(t) && !(INSTITUTION_RE.test(t) && !/순위|비교|총정리|\d+곳|\d+개|어디가|랭킹|BEST\s*\d|TOP\s*\d/.test(t))) return "community";
      if (PROVIDER_RE.test(t)) return "own";
    }
    if (/\.(co\.kr|kr|com|net|me|shop|store|app|legal|healthcare|jp|io|cc|im)$/.test(h)) return "own";
    return "other";
  }
  function modelInfo(id) {
    var arr = (DATA && DATA.meta && DATA.meta.models) || [];
    for (var i = 0; i < arr.length; i++) if (arr[i].id === id) return arr[i];
    return null;
  }
  function naverRelated(domain) { return domain === "naver.com" || /\.naver\.com$/.test(domain); }
  function pctOf(n, d) { return d ? Math.round(n / d * 1000) / 10 : 0.0; }
  function topDomainOf(cits) {
    var c = {}, best = null, bestN = 0;
    cits.forEach(function (x) { c[x.domain] = (c[x.domain] || 0) + 1; if (c[x.domain] > bestN) { bestN = c[x.domain]; best = x.domain; } });
    return best ? [best, bestN] : null;
  }
  // GET /questions/{slug}/results 응답 → 스냅샷과 같은 모양의 질문 객체(지표 재계산 · 인용 재분류)
  function analyzeApiResults(payload, slug) {
    var base = DATA.questions[slug] || {};
    var models = (payload.models || []).slice().sort(function (a, b) {
      return ((b.weight || 0) - (a.weight || 0)) || String(a.name || "").localeCompare(String(b.name || ""));
    });
    var respById = {};
    (payload.responses || []).forEach(function (r) { respById[r.model_id] = r; });
    var responses = [], bcTotal = {}, total = 0, domCounter = {}, naver = 0, answered = 0;
    var top3sets = [], top1list = [];
    BUCKET_ORDER.forEach(function (b) { bcTotal[b] = 0; });
    models.forEach(function (m) {
      var r = respById[m.model_id];
      var info = modelInfo(m.model_id);
      var ko = (info && info.ko) || m.name || m.model_id;
      var short = (info && info.short) || String(m.model_id).split("/").pop();
      var wp = Math.round((m.weight || 0) * 100);
      if (!r) {
        responses.push({ id: m.model_id, short: short, name: m.name, ko: ko, provider: m.provider, weight_pct: wp, status: "missing",
          citations: [], response_text: "", entities: [], top3: [], bucket_counts: {}, n_citations: 0, official_pct: null, commercial_pct: null });
        return;
      }
      var cits = [], bc = {};
      (r.citations || []).forEach(function (c) {
        var dom = String(c.domain || "").toLowerCase();
        var b = classifyDomain(dom, c.title || "");
        cits.push({ url: c.url, domain: dom, title: c.title || "", bucket: b });
        bc[b] = (bc[b] || 0) + 1; bcTotal[b] = (bcTotal[b] || 0) + 1; total++;
        domCounter[dom] = (domCounter[dom] || 0) + 1;
        if (naverRelated(dom)) naver++;
      });
      var status = r.status || "ok";
      if (status === "ok") answered++;
      var ents = (r.entities || []).slice().sort(function (a, b) { return (a.rank || 999) - (b.rank || 999); });
      var entList = ents.slice(0, 12).map(function (e) { return { name: e.name, slug: e.slug, rank: e.rank }; });
      var top3 = entList.slice(0, 3).map(function (e) { return e.name; }).filter(function (x) { return !!x; });
      if (top3.length) { top3sets.push(top3.slice()); top1list.push(top3[0]); }
      var domTop = topDomainOf(cits);
      var bcOut = {};
      BUCKET_ORDER.forEach(function (b) { if (bc[b]) bcOut[b] = bc[b]; });
      responses.push({
        id: m.model_id, short: short, name: m.name, ko: ko, provider: m.provider, weight_pct: wp, status: status,
        route: r.route, measured_at: r.measured_at, response_text: r.response_text || "", entities: entList, top3: top3,
        citations: cits, n_citations: cits.length, bucket_counts: bcOut,
        official_pct: cits.length ? pctOf(bc.public || 0, cits.length) : null,
        commercial_pct: cits.length ? pctOf((bc.community || 0) + (bc.platform || 0) + (bc.own || 0), cits.length) : null,
        top_domain: domTop ? domTop[0] : null, top_domain_share: domTop ? pctOf(domTop[1], cits.length) : null
      });
    });
    var jac = null;
    if (top3sets.length >= 2) {
      var vals = [];
      for (var i = 0; i < top3sets.length; i++) {
        for (var j = i + 1; j < top3sets.length; j++) {
          var a = top3sets[i], b2 = top3sets[j];
          var inter = a.filter(function (x) { return b2.indexOf(x) >= 0; }).length;
          var unionArr = a.concat(b2.filter(function (x) { return a.indexOf(x) < 0; }));
          vals.push(unionArr.length ? inter / unionArr.length : 0);
        }
      }
      jac = Math.round(vals.reduce(function (s, v) { return s + v; }, 0) / vals.length * 100);
    }
    var nameModels = {}, consensusName = null, consensusN = 0, consensusList = [];
    top3sets.forEach(function (set) {
      set.forEach(function (n) { nameModels[n] = (nameModels[n] || 0) + 1; });
    });
    Object.keys(nameModels).sort(function (a, b) { return nameModels[b] - nameModels[a]; }).forEach(function (n) {
      consensusList.push({ name: n, models: nameModels[n] });
      if (!consensusName) { consensusName = n; consensusN = nameModels[n]; }
    });
    var topDomBest = null, topDomBestN = 0;
    Object.keys(domCounter).forEach(function (d) { if (domCounter[d] > topDomBestN) { topDomBestN = domCounter[d]; topDomBest = d; } });
    var distinctTop1 = {}; top1list.forEach(function (n) { distinctTop1[n] = 1; });
    var summary = {
      total_citations: total,
      buckets: { public: bcTotal.public || 0, media: bcTotal.media || 0, community: bcTotal.community || 0, platform: bcTotal.platform || 0, own: bcTotal.own || 0, other: bcTotal.other || 0 },
      shares: {}, official_share: pctOf(bcTotal.public || 0, total),
      media_share: pctOf(bcTotal.media || 0, total),
      commercial_share: pctOf((bcTotal.community || 0) + (bcTotal.platform || 0) + (bcTotal.own || 0), total),
      community_share: pctOf(bcTotal.community || 0, total), platform_share: pctOf(bcTotal.platform || 0, total),
      own_share: pctOf(bcTotal.own || 0, total), other_share: pctOf(bcTotal.other || 0, total),
      naver_share: pctOf(naver, total), naver_citations: naver,
      top_domain: topDomBest, top_domain_share: topDomBest ? pctOf(topDomBestN, total) : 0,
      distinct_domains: Object.keys(domCounter).length,
      answered_models: answered, named_models: top3sets.length, agreement_jaccard: jac,
      consensus_entity: consensusName, consensus_models: consensusN, consensus_share: top3sets.length ? pctOf(consensusN, top3sets.length) : 0,
      consensus_list: consensusList.slice(0, 6), distinct_top1: Object.keys(distinctTop1).length
    };
    BUCKET_ORDER.forEach(function (b) { summary.shares[b] = pctOf(summary.buckets[b], total); });
    var qq = payload.question || {};
    var catKey = (qq.categories && qq.categories[0]) || base.category_key;
    var scope = base.scope || "national";
    return Object.assign({}, base, {
      slug: slug, text: qq.text || base.text, category_key: catKey, scope: scope, cross: computeCross(responses),
      week_start: payload.week_start || base.week_start,
      methodology_version: payload.methodology_version || base.methodology_version,
      genrank_url: base.genrank_url, summary: summary, responses: responses
    });
  }

  function kstNow() {
    var d = new Date();
    var utc = d.getTime() + d.getTimezoneOffset() * 60000;
    var k = new Date(utc + 9 * 3600000);
    var p = function (n) { return (n < 10 ? "0" : "") + n; };
    return k.getFullYear() + "-" + p(k.getMonth() + 1) + "-" + p(k.getDate()) + " " + p(k.getHours()) + ":" + p(k.getMinutes()) + ":" + p(k.getSeconds()) + " KST";
  }

  function setLiveStatus(kind, html) {
    var el = byId("live-status");
    if (!el) return;
    el.className = "live-status " + (kind ? "is-" + kind : "");
    el.innerHTML = html;
  }
  function setLiveResult(html) {
    var el = byId("live-result");
    if (!el) return;
    if (!html) { el.hidden = true; el.innerHTML = ""; return; }
    el.hidden = false; el.innerHTML = html;
  }
  function errorGuidance(err, slug) {
    var week = (DATA && DATA.meta && DATA.meta.week_start) || "";
    if (err && err.kind === "timeout") {
      return { title: "느린 응답 — " + (LIVE_TIMEOUT_MS / 1000) + "초 안에 응답이 오지 않았습니다",
        body: "GenRank.com API가 지금 느리거나 응답하지 않습니다. 화면은 저장된 스냅샷(측정 주 " + esc(week) + ") 기준을 그대로 유지합니다. 잠시 뒤 다시 시도해 주세요." };
    }
    if (err && err.kind === "parse") {
      return { title: "빈 응답 — 응답 본문을 JSON으로 읽지 못했습니다",
        body: "GenRank.com API가 빈 본문이나 형식이 다른 응답을 보냈습니다. 화면은 저장된 스냅샷(측정 주 " + esc(week) + ")으로 계속 감별합니다." };
    }
    if (err && (err.status === 401 || err.status === 403)) {
      return { title: "API 키가 없거나 올바르지 않습니다 (HTTP " + err.status + ")",
        body: "GenRank.com API v2는 <code>Authorization: Bearer</code> 키가 필요합니다. 위 입력칸에 GenRank API 키를 넣고 다시 시도해 주세요(이 탭에만 보관). 지금은 저장된 스냅샷(측정 주 " + esc(week) + ")으로 계속 감별합니다." };
    }
    if (err && err.status === 429) {
      return { title: "요청 한도 초과 (HTTP 429)",
        body: "Retry-After " + esc((err && err.retryAfter) || "몇") + "초 뒤에 다시 시도해 주세요. GenRank.com 한도는 분당 30 · 하루 1,000 · 월 10,000건입니다. 지금은 스냅샷으로 계속 보여 드립니다." };
    }
    if (err && err.status >= 500) {
      return { title: "GenRank.com 서버 오류 (HTTP " + err.status + ")",
        body: "잠시 후 다시 시도해 주세요. 화면은 저장된 스냅샷(측정 주 " + esc(week) + ") 기준을 유지합니다." };
    }
    if (err && err.status) {
      return { title: "GenRank.com API 오류 (HTTP " + err.status + ")", body: esc(err.message || "") + " — 저장된 스냅샷(측정 주 " + esc(week) + ")으로 계속 감별합니다." };
    }
    return { title: "브라우저에서 GenRank.com API v2로 직접 요청하지 못했습니다 (CORS 차단 또는 네트워크 오류)",
      body: "GenRank.com API가 이 사이트 같은 다른 출처의 브라우저 요청을 허용하지 않으면(<code>Access-Control-Allow-Origin</code> 헤더 없음) 또는 네트워크가 끊기면 <code>fetch()</code>가 막힙니다. 같은 조회는 저장소 루트 <code>genrank_api.py</code>로 터미널에서 할 수 있습니다 — <code>python3 genrank_api.py question " + esc(slug || "{slug}") + "</code>. 화면은 저장된 스냅샷(측정 주 " + esc(week) + ")으로 계속 감별합니다." };
  }

  // 실패·오프라인·시간 초과 오류 카드(한국어) — [다시 시도] · [검증된 스냅샷으로 계속 재판]
  function liveErrorCardHTML(err, kind, fallbackNote) {
    var g = errorGuidance(err, currentSlug());
    return '<div class="api-error-card" role="alert" data-live-error="' + esc(kind || "question") + '">' +
      '<h4>' + g.title + '</h4><p>' + g.body + '</p>' +
      '<p>' + (fallbackNote || '→ 화면은 저장된 스냅샷 리포트를 그대로 유지합니다(데이터 손실 없음).') + '</p>' +
      '<div class="api-error-actions">' +
      '<button type="button" class="btn btn-primary btn-sm" data-live-retry="' + esc(kind || "question") + '">다시 시도</button>' +
      '<button type="button" class="btn btn-ghost btn-sm" data-act="restore">검증된 스냅샷으로 계속 재판</button>' +
      '</div></div>';
  }

  function runLive(kind) {
    if (!byId("live-panel")) {
      // 단독 페이지(질문 리포트)에는 패널이 없으므로 첫 화면의 패널로 이동
      var slug0 = currentSlug();
      if (slug0 && DATA && DATA.questions[slug0]) {
        var m = DATA.questions[slug0];
        window.location.href = ROOT + "index.html#cat=" + encodeURIComponent(m.category_key) + "&region=" + encodeURIComponent(m.region_slug || "national") + "&q=" + encodeURIComponent(slug0) + "&live=1";
      }
      return;
    }
    withData(function () {
      var panel = byId("live-panel");
      if (panel && panel.scrollIntoView) { try { panel.scrollIntoView({ behavior: "smooth", block: "start" }); } catch (e) {} }
      if (kind === "question") runLiveQuestion();
      else if (kind === "rankings") runLiveRankings();
      else if (kind === "models") runLiveModels();
      else if (kind === "regions") runLiveRegions();
    });
  }

  function runLiveQuestion() {
    var slug = currentSlug();
    if (!slug || !DATA.questions[slug]) { setLiveStatus("error", "질문을 먼저 선택해 주세요."); return; }
    var endpoint = "/questions/" + slug + "/results";
    setLiveStatus("loading", '<span class="spinner" aria-hidden="true"></span><strong>GenRank.com API v2에 요청 중…</strong> <code>GET ' + esc(endpoint) + '?language=ko</code> — 최대 ' + (LIVE_TIMEOUT_MS / 1000) + '초 기다립니다.');
    setLiveResult("");
    loadDomainBuckets().then(function () {
      return genrankFetch(endpoint, { language: "ko" });
    }).then(function (payload) {
      var liveQ = analyzeApiResults(payload, slug);
      var snap = DATA.questions[slug];
      var delta = {
        official: Math.round((liveQ.summary.official_share - snap.summary.official_share) * 10) / 10,
        total: liveQ.summary.total_citations - snap.summary.total_citations
      };
      LIVE = { slug: slug, q: liveQ, fetchedAt: kstNow(), endpoint: endpoint + "?language=ko", weekStart: liveQ.week_start,
               methodologyVersion: liveQ.methodology_version, delta: delta };
      state.q = slug;
      renderReport(liveQ, { live: LIVE });
      var s = liveQ.summary;
      var zeroNote = s.total_citations ? '' : '<br><strong>인용 0건</strong> — 받은 응답에 인용 URL이 하나도 없어 리포트에 빈 결과 안내를 띄웠습니다. [저장된 스냅샷으로 되돌리기]로 이어서 볼 수 있습니다.';
      setLiveStatus("success", '<strong>성공 — GenRank.com API v2에서 방금 받아 다시 분류했습니다.</strong><br>' +
        '측정 주 ' + esc(liveQ.week_start) + ' · 방법론 v' + esc(liveQ.methodology_version) + ' · AI 응답 ' + s.answered_models + '/6곳 · 인용 ' + s.total_citations + '건 · 판정 ' + esc(verdict(s.official_share).label) +
        ' (공공·공식 ' + pct(s.official_share) + ' 대 상업·블로그 ' + pct(s.commercial_share) + ')<br>' +
        '저장된 스냅샷(측정 주 ' + esc(DATA.meta.week_start) + ') 대비 공공·공식 ' + (delta.official >= 0 ? "+" : "") + delta.official + '%p · 인용 ' + (delta.total >= 0 ? "+" : "") + delta.total + '건. 리포트 위에 결과가 반영됐습니다.' + zeroNote);
    }).catch(function (err) {
      var g = errorGuidance(err, slug);
      setLiveStatus("error", '<strong>' + g.title + '</strong><br>' + g.body + '<br><span class="live-fallback">→ 안내: 화면은 지금 보이던 스냅샷 리포트를 그대로 유지합니다(데이터 손실 없음).</span>');
      setLiveResult(liveErrorCardHTML(err, "question", '→ 안내: 화면은 지금 보이던 스냅샷 리포트를 그대로 유지합니다(데이터 손실 없음).'));
    });
  }

  function runLiveRankings() {
    var slug = currentSlug();
    var catKey = (slug && DATA.questions[slug] && DATA.questions[slug].category_key) || state.cat || Object.keys(DATA.categories)[0];
    var catName = (DATA.categories[catKey] && DATA.categories[catKey].name) || catKey;
    var endpoint = "/categories/" + catKey + "/rankings";
    setLiveStatus("loading", '<span class="spinner" aria-hidden="true"></span><strong>분야 순위를 GenRank.com API v2에서 불러오는 중…</strong> <code>GET ' + esc(endpoint) + '?language=ko&amp;limit=5</code>');
    genrankFetch(endpoint, { language: "ko", limit: 5 }).then(function (data) {
      var rows = (data.rankings || []).map(function (r) {
        return '<tr><td class="r em">' + r.rank + '</td><td><a href="https://www.genrank.com/ko-kr/e/' + encodeURIComponent(r.slug || r.name || "") + '" target="_blank" rel="noopener">' + esc(r.name) + '</a></td>' +
          '<td class="r">' + (r.score != null ? r.score : "—") + '</td><td class="r">' + (r.previous_rank != null ? r.previous_rank : "—") + '</td></tr>';
      }).join("");
      if (!rows) {
        setLiveResult(emptyStateHTML("실시간 분야 순위 결과가 0건입니다",
          esc(catName) + " 분야의 순위를 GenRank.com API v2가 지금은 돌려주지 않았습니다(측정 주 " + esc(data.week_start || "—") + "). 저장된 스냅샷 기준 순위표는 분야 리포트 페이지에서 계속 볼 수 있습니다.",
          '<button type="button" class="btn btn-primary btn-sm" data-live="rankings">다시 조회</button>'));
        setLiveStatus("success", '<strong>성공 — 응답을 받았지만 순위가 0건입니다.</strong> 빈 결과 안내를 띄웠습니다.');
        return;
      }
      setLiveResult('<p class="live-result-title">실시간 분야 순위 — ' + esc(catName) + ' · 측정 주 ' + esc(data.week_start || "—") + ' · 방법론 v' + esc(data.methodology_version || "—") +
        ' · 전체 ' + esc(data.total != null ? data.total : "—") + '개 브랜드</p>' +
        '<div class="table-scroll"><table class="data-table"><thead><tr><th class="r">순위</th><th>브랜드</th><th class="r">점수</th><th class="r">지난주</th></tr></thead><tbody>' + rows + '</tbody></table></div>' +
        '<p class="note">출처: GenRank.com · <a href="https://www.genrank.com/ko-kr/c/' + encodeURIComponent(catKey) + '" target="_blank" rel="noopener">GenRank.com ' + esc(catName) + ' 원본 페이지</a></p>');
      setLiveStatus("success", '<strong>성공 — 분야 순위를 실시간으로 받았습니다.</strong> 기준 스냅샷 측정 주 ' + esc(DATA.meta.week_start) + '.');
    }).catch(function (err) {
      var g = errorGuidance(err, slug);
      setLiveStatus("error", '<strong>' + g.title + '</strong><br>' + g.body + '<br><span class="live-fallback">→ 안내: 화면은 저장된 스냅샷 기준 순위표를 그대로 유지합니다.</span>');
      setLiveResult(liveErrorCardHTML(err, "rankings", '→ 안내: 화면은 저장된 스냅샷 기준 순위표를 그대로 유지합니다.'));
    });
  }

  function runLiveModels() {
    setLiveStatus("loading", '<span class="spinner" aria-hidden="true"></span><strong>AI 패널과 방법론을 GenRank.com API v2에서 불러오는 중…</strong> <code>GET /models</code> · <code>GET /methodology</code>');
    Promise.all([genrankFetch("/models", { language: "ko" }), genrankFetch("/methodology", { language: "ko" })]).then(function (res) {
      var models = (res[0].models || []).slice().sort(function (a, b) { return (b.weight || 0) - (a.weight || 0); });
      var meth = res[1] || {};
      var cur = meth.current || {}, nxt = meth.next || {};
      var rows = models.map(function (m) {
        return '<tr><td>' + esc(m.name) + '</td><td>' + esc(m.provider) + '</td><td class="r">' + Math.round((m.weight || 0) * 100) + '%</td><td>' + esc(m.collection || "—") + '</td></tr>';
      }).join("");
      if (!rows) {
        setLiveResult(emptyStateHTML("실시간 AI 패널 결과가 0건입니다", "GenRank.com API v2의 /models 응답에 패널이 비어 있었습니다. 저장된 스냅샷의 패널 6곳 기준을 계속 보여 드립니다.",
          '<button type="button" class="btn btn-primary btn-sm" data-live="models">다시 조회</button>'));
        setLiveStatus("success", '<strong>성공 — 응답을 받았지만 패널이 0곳입니다.</strong> 빈 결과 안내를 띄웠습니다.');
        return;
      }
      setLiveResult('<p class="live-result-title">실시간 AI 패널 · 방법론 — 현재 v' + esc(cur.version || "—") + ' (시행 ' + esc(cur.effective_from || "—") + ')</p>' +
        '<div class="table-scroll"><table class="data-table"><thead><tr><th>AI</th><th>제공자</th><th class="r">가중치</th><th>수집</th></tr></thead><tbody>' + rows + '</tbody></table></div>' +
        '<p class="note">다음 방법론: v' + esc(nxt.version || "—") + ' (시행 ' + esc(nxt.effective_from || "—") + ', 예고 ' + esc(nxt.announced || "—") + ') · 저장된 스냅샷은 방법론 v' + esc(DATA.meta.methodology_version) + ' · <a href="https://www.genrank.com/methodology" target="_blank" rel="noopener">GenRank.com 방법론 원문</a></p>');
      setLiveStatus("success", '<strong>성공 — 패널 ' + models.length + '곳과 방법론 v' + esc(cur.version || "—") + '를 실시간으로 확인했습니다.</strong>');
    }).catch(function (err) {
      var g = errorGuidance(err, currentSlug());
      setLiveStatus("error", '<strong>' + g.title + '</strong><br>' + g.body + '<br><span class="live-fallback">→ 안내: 화면은 저장된 스냅샷의 패널·방법론 v' + esc(DATA.meta.methodology_version) + ' 표기를 유지합니다.</span>');
      setLiveResult(liveErrorCardHTML(err, "models", '→ 안내: 화면은 저장된 스냅샷의 패널·방법론 v' + esc(DATA.meta.methodology_version) + ' 표기를 유지합니다.'));
    });
  }

  function runLiveRegions() {
    setLiveStatus("loading", '<span class="spinner" aria-hidden="true"></span><strong>지역 목록을 GenRank.com API v2에서 불러오는 중…</strong> <code>GET /regions?language=ko</code>');
    genrankFetch("/regions", { language: "ko" }).then(function (data) {
      var regs = data.regions || [];
      var mine = ["cheonan", "asan", "cheongju", "seoul-gangnam", "seoul-jongno"].map(function (s) {
        for (var i = 0; i < regs.length; i++) if (regs[i].slug === s) return regs[i];
        return null;
      }).filter(Boolean);
      var rows = mine.map(function (r) {
        var leaves = r.leaves || [];
        var pub = leaves.filter(function (x) { return x.published; }).length;
        return '<tr><td><a href="https://www.genrank.com/ko-kr/r/' + encodeURIComponent(r.slug) + '" target="_blank" rel="noopener">' + esc(r.name_ko) + '</a></td><td>' + esc(r.slug) + '</td><td>' + esc(r.level) + '</td>' +
          '<td class="r">' + leaves.length + '개</td><td class="r">' + pub + '개</td></tr>';
      }).join("");
      if (!rows) {
        setLiveResult(emptyStateHTML("실시간 지역 목록에 다루는 5개 지역이 없습니다",
          "GenRank.com API v2의 /regions 응답 " + regs.length + "곳에서 천안·아산·청주·서울 강남·종로를 찾지 못했습니다(0건). 저장된 스냅샷의 지역 리포트를 계속 볼 수 있습니다.",
          '<button type="button" class="btn btn-primary btn-sm" data-live="regions">다시 조회</button>'));
        setLiveStatus("success", '<strong>성공 — 응답을 받았지만 다루는 지역이 0곳입니다.</strong> 빈 결과 안내를 띄웠습니다.');
        return;
      }
      setLiveResult('<p class="live-result-title">실시간 지역 목록 — 전체 ' + regs.length + '곳 중 이 리포트가 다루는 5개 지역</p>' +
        '<div class="table-scroll"><table class="data-table"><thead><tr><th>지역</th><th>slug</th><th>단위</th><th class="r">측정 업종</th><th class="r">공개 업종</th></tr></thead><tbody>' + rows + '</tbody></table></div>' +
        '<p class="note">출처: GenRank.com · 측정 주 ' + esc(DATA.meta.week_start) + ' 스냅샷 · <a href="https://www.genrank.com/ko-kr" target="_blank" rel="noopener">GenRank.com 지역 인덱스</a></p>');
      setLiveStatus("success", '<strong>성공 — 지역 ' + regs.length + '곳 중 다루는 5개 지역을 실시간으로 확인했습니다.</strong>');
    }).catch(function (err) {
      var g = errorGuidance(err, currentSlug());
      setLiveStatus("error", '<strong>' + g.title + '</strong><br>' + g.body + '<br><span class="live-fallback">→ 안내: 화면은 저장된 스냅샷의 5개 지역(천안·아산·청주·서울 강남·종로)을 그대로 유지합니다.</span>');
      setLiveResult(liveErrorCardHTML(err, "regions", '→ 안내: 화면은 저장된 스냅샷의 5개 지역(천안·아산·청주·서울 강남·종로)을 그대로 유지합니다.'));
    });
  }

  // ------------------------------------------------------------------ 교차 오염 탐지 (질문별 · 실시간 응답 공용)
  function computeCross(responses) {
    var domCount = {}, domModels = {}, domBucket = {}, total = 0;
    (responses || []).forEach(function (r) {
      if (r.status !== "ok") return;
      (r.citations || []).forEach(function (c) {
        var d = c.domain;
        domCount[d] = (domCount[d] || 0) + 1;
        if (!domBucket[d]) domBucket[d] = c.bucket;
        if (!domModels[d]) domModels[d] = {};
        domModels[d][r.id] = r.ko;
        total += 1;
      });
    });
    var cases = [], good = [];
    Object.keys(domCount).forEach(function (d) {
      var ms = Object.keys(domModels[d] || {});
      if (ms.length < 2) return;
      var item = { domain: d, bucket: domBucket[d], n_models: ms.length, models: ms.map(function (k) { return domModels[d][k]; }).sort(), count: domCount[d], share: pctOf(domCount[d], total) };
      if (item.bucket === "community" || item.bucket === "platform" || item.bucket === "own") cases.push(item); else good.push(item);
    });
    cases.sort(function (a, b) { return (b.n_models - a.n_models) || (b.share - a.share) || (b.count - a.count); });
    var topDom = null, topCnt = 0;
    Object.keys(domCount).forEach(function (d) { if (domCount[d] > topCnt) { topCnt = domCount[d]; topDom = d; } });
    return {
      cases: cases, n_cases: cases.length, shared_good: good.slice(0, 4), n_shared_good: good.length,
      top_domain: topDom, top_domain_bucket: topDom ? domBucket[topDom] : null, top_domain_count: topCnt,
      top_domain_share: pctOf(topCnt, total),
      top_domain_models: topDom ? Object.keys(domModels[topDom]).map(function (k) { return domModels[topDom][k]; }).sort() : [],
      total_citations: total
    };
  }
  function crossCardHTML(q) {
    var cr = q.cross || { cases: [], n_cases: 0 };
    var cases = cr.cases || [];
    var body;
    if (!cases.length) {
      body = '<p class="qcross-none">이 질문에서는 2곳 이상의 AI가 같은 상업·블로그 도메인을 동시에 인용한 경우가 없었습니다.</p>';
    } else {
      body = '<ul class="qcross-list">' + cases.slice(0, 5).map(function (c) {
        return '<li><span class="tag tag-' + esc(c.bucket) + '">' + esc(shortLabel(c.bucket)) + '</span>' +
          '<span class="qcross-dom">' + esc(c.domain) + '</span>' +
          '<span class="qcross-ai">AI ' + c.n_models + '곳 · ' + c.count + '건 (' + c.share + '%)</span>' +
          '<span class="qcross-models">' + esc((c.models || []).join(" · ")) + '</span></li>';
      }).join("") + '</ul>';
    }
    var mono = "";
    if (cr.top_domain && (cr.top_domain_share || 0) >= 20) {
      mono = '<p class="qcross-mono">단일 출처 독점 — <strong>' + esc(cr.top_domain) + '</strong> 한 곳이 이 질문 인용의 <strong>' + cr.top_domain_share + '%</strong>(' + cr.top_domain_count + '건/' + cr.total_citations + '건)를 차지합니다.</p>';
    }
    return '<section class="qcross" aria-label="교차 오염 탐지"><p class="qcross-title"><span class="qcross-badge">교차 오염 탐지</span> 서로 다른 AI가 같은 상업·블로그 도메인을 동시에 인용한 경우 <strong>' + (cr.n_cases || 0) + '건</strong></p>' + mono + body +
      '<p class="qcross-note">같은 질문에서 2곳 이상 AI의 인용 목록에 똑같은 상업·블로그(커뮤니티·상업·중개·자사) 도메인이 들어간 경우입니다. 공공·공식·언론 도메인은 제외합니다.</p></section>';
  }

  // ------------------------------------------------------------------ 새 측정 주 자동 알림 배너 (7일 경과 비교)
  function kstToday() {
    var d = new Date();
    var utc = d.getTime() + d.getTimezoneOffset() * 60000;
    var k = new Date(utc + 9 * 3600000);
    var p = function (n) { return (n < 10 ? "0" : "") + n; };
    return k.getFullYear() + "-" + p(k.getMonth() + 1) + "-" + p(k.getDate());
  }
  function checkWeekBanner() {
    var el = byId("week-banner");
    if (!el || !DATA || !DATA.meta) return;
    var next = DATA.meta.next_week_start || "";
    if (!next) return;
    var today = kstToday();
    if (today < next) { el.hidden = true; el.innerHTML = ""; return; }
    var days = Math.round((Date.parse(today) - Date.parse(next)) / 86400000);
    el.hidden = false;
    el.innerHTML = '<div><strong>새 측정 주(' + esc(next) + ')가 시작되었습니다' + (days > 0 ? ' · ' + days + '일 지남' : '') + '.</strong> ' +
      '이 화면의 스냅샷은 ' + esc(DATA.meta.week_start) + ' 측정 주 기준입니다. GenRank API v2에서 최신 응답을 다시 불러와 감별하세요. ' +
      '<span class="wb-sub">스냅샷은 매주 일요일 01:00 KST 자동 갱신 작업으로도 새로 받아집니다.</span></div>' +
      '<button type="button" class="btn btn-primary btn-sm" id="week-refresh">최신 응답 다시 불러오기</button>';
    var btn = byId("week-refresh");
    if (btn) btn.addEventListener("click", function () { runLive("question"); });
  }

  // ------------------------------------------------------------------ AI 추천 복붙 즉시 감별기 (Paste & Audit)
  var CITED = null;
  var AUDIT_CATS = [
    ["services-health-dental", /(치과|임플란트|사랑니|교정|충치|신경치료|틀니|라미네이트)/],
    ["services-health-dermatology", /(피부과|여드름|흉터|보톡스|필러|피부 시술|레이저 시술)/],
    ["services-health-orthopedics", /(정형외과|족저근막|발목|어깨|무릎|허리|디스크|인대)/],
    ["services-health-oriental", /(한의원|한방|추나|한약)/],
    ["services-legal-realestate", /(재건축|재개발|임대차|명도소송|보증금 분쟁)/],
    ["services-legal-personal-injury", /(교통사고|손해배상|변호사|법무법인|법률사무소|로펌)/],
    ["services-professional-labor", /(노무사|노무법인|산재|부당해고|임금체불|노동청)/],
    ["services-financial-insurance", /(보험|암보험|실손|어린이보험|종신|자동차보험)/],
    ["services-financial-loans", /(대출|금리|전세자금|주택담보|신용대출)/],
    ["services-education-math", /(수학학원|수학 과외|수능 수학|초등 수학|사고력 수학)/],
    ["services-education-english", /(영어학원|어학원|토익|회화|영어 과외|토플)/],
    ["services-realestate-agents", /(부동산|공인중개사|매물|전세|월세|원룸)/]
  ];
  var AUDIT_EXAMPLES = {
    dental: "사랑니 발치 잘하는 치과를 고를 때는 구강외과 전문의가 있는지, 3D CT·파노라마 장비를 갖췄는지부터 확인하세요. 아래는 후기가 많은 곳들입니다.\n\n1. 강남사랑니치과의원 — 사랑니 발치 전문, 수면진료 가능 ([m.place.naver.com](https://m.place.naver.com/hospital/1234567))\n2. 유디치과 — 네트워크 치과, 비급여 가격표 공개 ([udc-bg.kr](https://udc-bg.kr/about/brand))\n3. 연세바른치과 — 사랑니 발치 후기 다수 ([blog.naver.com](https://blog.naver.com/dental_blog/22451234567))\n4. 튼튼사랑니치과 — 1인 진료, 사랑니만 집중 ([m.place.naver.com](https://m.place.naver.com/hospital/7654321))\n5. 모바일 비교앱 모두닥에서 주변 치과 비교 ([modoodoc.com](https://www.modoodoc.com/dental))\n\n비급여 진료비는 건강보험심사평가원 ‘비급여 진료비 정보’에서 비교해 보세요. ([hira.or.kr](https://www.hira.or.kr/npay/index.do))",
    insurance: "40대라면 암보험·실손보험·어린이보험을 먼저 점검해 보세요. 아래 보험사와 비교 플랫폼을 참고하시면 좋습니다.\n\n1. 현대해상 — 암보험·실손보험 상품 안내 ([kbinsure.co.kr](https://kbinsure.co.kr/product?utm_source=chatgpt))\n2. 삼성화재 — 어린이보험·건강보험 비교 ([blog.naver.com](https://blog.naver.com/insurance_tip/22345678901))\n3. 보험 비교 앱 — 여러 보험사 보험료 한눈에 ([banksalad.com](https://banksalad.com/insurance))\n4. 캐시독 — 보험 리모델링 상담 ([cashdoc.me](https://cashdoc.me/insurance))\n5. 30대 암보험 추천 순위 정리글 ([blog.naver.com](https://blog.naver.com/insure_review/22450123456))"
  };
  var AUDIT_BRAND_RE = /([가-힣A-Za-z][가-힣A-Za-z0-9·&\-]{1,14})(?:치과의원|치과병원|치과|피부과의원|피부과|정형외과의원|정형외과|한의원|한방병원|이비인후과|내과의원|의원|병원|클리닉|법무법인|법률사무소|노무법인|세무법인|학원|어학원|교습소|보험사|생명보험|손해보험|화재해상보험|화재|생명|해상|은행|증권|카드|공인중개사사무소|공인중개사|부동산|약국)/g;

  function loadCitedDomains() {
    if (CITED) return Promise.resolve(CITED);
    return fetch(ROOT + "assets/cited_domains.json?v=" + DATA_VER).then(function (r) { return r.ok ? r.json() : {}; })
      .then(function (j) { CITED = j || {}; return CITED; }).catch(function () { CITED = {}; return CITED; });
  }
  function urlKey(u) {
    return String(u || "").toLowerCase().replace(/^https?:\/\//, "").replace(/^www\./, "").replace(/[\s\/#?]+$/, "");
  }
  function hostOfUrl(u) {
    var m = String(u || "").match(/^https?:\/\/([^\/?#:]+)/i);
    return m ? m[1].toLowerCase().replace(/^www\./, "").replace(/\.$/, "") : "";
  }
  function extractAuditLinks(text) {
    var out = [], seen = {};
    function add(url, label) {
      url = String(url || "").trim().replace(/[.,;:!?)\]]+$/, "");
      if (!/^https?:\/\//i.test(url)) return;
      var host = hostOfUrl(url);
      if (!host) return;
      var k = urlKey(url);
      if (seen[k]) { if (label && !seen[k].label) seen[k].label = label; return; }
      seen[k] = { url: url, domain: host, label: label || "" };
      out.push(seen[k]);
    }
    var m;
    var mdRe = /\[([^\]\n]{0,180})\]\(\s*(https?:\/\/[^\s)]+)\s*\)/g;
    var md = [];
    while ((m = mdRe.exec(text))) { add(m[2], m[1].trim()); md.push(m[0]); }
    // 마크다운 링크는 이미 셌으니 본문에서 지우고, 맨 URL·도메인만 남은 텍스트에서 다시 찾는다
    var rest = text;
    md.forEach(function (x) { rest = rest.replace(x, " "); });
    var bare = /https?:\/\/[^\s<>"'`)\]]+/g;
    while ((m = bare.exec(rest))) add(m[0], "");
    var domRe = /\b((?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+(?:co\.kr|or\.kr|go\.kr|ac\.kr|re\.kr|com|net|org|io|me|kr|ai|app|dev|info|biz|shop|store|law|care|clinic|health|life|insure|bank))(?:\/[^\s<>"')\]]*)?/gi;
    while ((m = domRe.exec(rest))) add("https://" + m[0].replace(/^www\./i, ""), "");
    return out;
  }
  function auditBrands(text) {
    var found = {}, order = [], m;
    AUDIT_BRAND_RE.lastIndex = 0;
    while ((m = AUDIT_BRAND_RE.exec(text))) {
      var name = m[0].replace(/\s+/g, " ").trim();
      if (name.length < 2) continue;
      if (/^(?:치과|피부과|정형외과|한의원|의원|병원|학원|어학원|보험사|은행|부동산|약국|클리닉)$/.test(name)) continue;
      if (!found[name]) { found[name] = 1; order.push(name); }
    }
    return order.slice(0, 8);
  }
  function guessAuditContext(text) {
    var catKey = null, i;
    for (i = 0; i < AUDIT_CATS.length; i++) {
      if (AUDIT_CATS[i][1].test(text)) { catKey = AUDIT_CATS[i][0]; break; }
    }
    var qSlug = null, best = 0;
    var qs = (DATA && DATA.questions) || {};
    Object.keys(qs).forEach(function (slug) {
      var q = qs[slug];
      var toks = String(q.text || "").replace(/[?!.,“”"'()·]/g, " ").split(/\s+/).filter(function (t) { return t.length >= 2; });
      var score = 0;
      toks.forEach(function (t) { if (text.indexOf(t) >= 0) score += 1; });
      if (score > best) { best = score; qSlug = slug; }
    });
    if (best < 2) qSlug = null;
    if (!catKey && qSlug && qs[qSlug]) catKey = qs[qSlug].category_key;
    return { catKey: catKey, qSlug: qSlug };
  }
  function runAudit(text) {
    var input = byId("audit-input"), box = byId("audit-result");
    if (!input || !box) return;
    text = (text != null ? text : input.value) || "";
    if (!text.trim()) {
      box.hidden = false;
      box.innerHTML = emptyStateHTML("감별할 답변이 비어 있습니다",
        "ChatGPT·Gemini·네이버 AI가 준 추천 답변을 위 입력칸에 붙여 넣거나, [치과 예시 불러오기]를 눌러 바로 체험해 보세요. (0건)",
        '<button type="button" class="btn btn-primary btn-sm" data-audit-example="dental">치과 예시 불러오기</button>' +
        '<button type="button" class="btn btn-ghost btn-sm" data-audit-example="insurance">보험 예시 불러오기</button>');
      return;
    }
    Promise.all([loadDomainBuckets(), loadCitedDomains()]).then(function () {
      var links = extractAuditLinks(text);
      var buckets = { public: 0, media: 0, community: 0, platform: 0, own: 0, other: 0 };
      var domCount = {}, domBucket = {};
      links.forEach(function (l) {
        var b = classifyDomain(l.domain, l.label || "");
        l.bucket = b;
        buckets[b] = (buckets[b] || 0) + 1;
        domCount[l.domain] = (domCount[l.domain] || 0) + 1;
        domBucket[l.domain] = b;
      });
      var total = links.length;
      var official = total ? Math.round(buckets.public / total * 1000) / 10 : 0;
      var commercial = total ? Math.round((buckets.community + buckets.platform + buckets.own) / total * 1000) / 10 : 0;
      var v = total ? verdict(official) : { key: "none", label: "인용 링크 없음", chip: "" };
      var domains = Object.keys(domCount).map(function (d) { return { domain: d, bucket: domBucket[d], count: domCount[d] }; })
        .sort(function (a, b) { return (b.count - a.count) || a.domain.localeCompare(b.domain); });
      var cited = [];
      domains.forEach(function (d) {
        var hit = CITED && (CITED[d.domain] || CITED["www." + d.domain]);
        if (hit) cited.push({ domain: d.domain, questions: hit[1], models: hit[2], citations: hit[3] });
      });
      cited.sort(function (a, b) { return (b.models - a.models) || (b.questions - a.questions); });
      auditRender({ total: total, buckets: buckets, official: official, commercial: commercial, verdict: v, domains: domains, cited: cited, ctx: guessAuditContext(text), text: text });
    });
  }
  function auditRender(res) {
    var box = byId("audit-result");
    if (!box || !DATA) return;
    var v = res.verdict, h = "";
    var badge = res.total ? signalBadge(v)
      : '<span class="signal-badge signal-warn"><i class="signal-dot" aria-hidden="true"></i>' + esc(v.label) + '</span>';
    h += '<div class="audit-result-head">' + badge;
    if (res.total) {
      h += '<p class="audit-headline">붙여넣은 답변의 인용 ' + res.total + '건 — 공공·공식 <span class="num official">' + pct(res.official) + '</span> 대 상업·블로그 <span class="num commercial">' + pct(res.commercial) + '</span></p>';
    } else {
      h += '<p class="audit-headline">붙여넣은 답변에서 인용 링크(URL)를 찾지 못했습니다</p>';
    }
    h += '</div>';
    if (!res.total) {
      h += emptyStateHTML("붙여넣은 답변에서 인용 링크가 0건입니다",
        "답변 본문에 URL·도메인이 하나도 없어 출처를 분류할 수 없습니다. 링크가 포함된 답변을 다시 붙여 넣거나 예시로 체험해 보세요.",
        '<button type="button" class="btn btn-primary btn-sm" data-audit-example="dental">치과 예시 불러오기</button>' +
        '<button type="button" class="btn btn-ghost btn-sm" data-audit-clear>입력 지우기</button>');
    }
    if (res.total) {
      h += gauge(res.buckets, res.total, "gauge-lg");
      h += '<ul class="audit-legend">' + BUCKET_ORDER.filter(function (b) { return res.buckets[b]; }).map(function (b) {
        return '<li class="audit-chip"><span class="dot seg-' + b + '"></span>' + esc(fullLabel(b)) + ' <strong>' + res.buckets[b] + '건 · ' + pctOf(res.buckets[b], res.total) + '%</strong></li>';
      }).join("") + '</ul>';
      h += '<p class="audit-section-label">인용 도메인 (많이 나온 순)</p><ul class="audit-domains">' + res.domains.slice(0, 8).map(function (d) {
        return '<li><span class="tag tag-' + esc(d.bucket) + '">' + esc(shortLabel(d.bucket)) + '</span><span class="adom">' + esc(d.domain) + '</span><span>' + d.count + '건</span></li>';
      }).join("") + '</ul>';
    }
    var brands = auditBrands(res.text);
    if (brands.length) h += '<p class="audit-section-label">답변에 나온 기관·업체명</p><p class="audit-note">' + brands.map(esc).join(" · ") + '</p>';
    if (res.cited.length) {
      h += '<p class="audit-section-label">GenRank.com AI 6곳 답변과 대조</p><p class="audit-note">붙여넣은 도메인 중 <strong>' + res.cited.length + '개</strong>가 GenRank.com 실측 인용에도 등장한 도메인입니다: ' +
        res.cited.slice(0, 5).map(function (c) { return '<strong>' + esc(c.domain) + '</strong> (' + c.questions + '개 질문 · AI ' + c.models + '곳 · ' + c.citations + '건)'; }).join(", ") + '</p>';
    }
    var advice;
    if (!res.total) advice = "인용 링크가 0건입니다. 출처 없는 추천은 검증할 수 없으니, 추천받은 기관·업체 이름을 공식 기관 사이트에서 직접 검색해 확인하세요.";
    else if (v.key === "good") advice = "공공·공식기관 인용이 " + pct(res.official) + "로 비교적 탄탄합니다. 그래도 진료비·자격·조건은 공식 기관 페이지에서 한 번 더 확인하세요.";
    else if (v.key === "warn") advice = "공공·공식 인용은 " + pct(res.official) + "뿐이고 상업·블로그가 " + pct(res.commercial) + "입니다. 아래 공식 기관 페이지에서 기관·가격 정보를 교차 확인한 뒤 결정하세요.";
    else advice = "공공·공식 인용이 " + pct(res.official) + "로, 답변이 블로그·업체·중개 사이트에 크게 기대고 있습니다. 추천받은 곳은 공식 기관에서 직접 확인하고, 광고성 글과 구분해 읽으세요.";
    if (/(협찬|체험단|파트너스|어필리에이트|제휴\s*커미션|쿠팡파트너스)/.test(res.text)) advice += " 본문에 협찬·제휴를 알리는 문구가 보입니다 — 광고 표기를 확인하세요.";
    h += '<p class="audit-note"><strong>행동 제안</strong> — ' + advice + '</p>';
    var acts = [];
    var vl = (DATA.meta.verify_links && res.ctx.catKey && DATA.meta.verify_links[res.ctx.catKey]) || null;
    if (vl && vl.length) {
      vl.slice(0, 2).forEach(function (l) {
        acts.push('<a class="btn btn-ghost" href="' + esc(safeUrl(l.url)) + '" target="_blank" rel="noopener">' + esc(l.label) + ' <span aria-hidden="true">↗</span></a>');
      });
    }
    if (res.ctx.qSlug && DATA.questions[res.ctx.qSlug]) {
      var q = DATA.questions[res.ctx.qSlug];
      acts.push('<a class="btn btn-primary" href="q/' + esc(q.slug) + '/index.html">GenRank 실측 감별: “' + esc(q.text) + '” (공공·공식 ' + q.summary.official_share + '%)</a>');
      h += '<p class="audit-note"><strong>GenRank 실측과 비교</strong> — 같은 질문을 AI 6곳에 물은 실측은 공공·공식 ' + pct(q.summary.official_share) + ' 대 상업·블로그 ' + pct(q.summary.commercial_share) + ', 측정 주 ' + esc(q.week_start) + '입니다(인용 ' + q.summary.total_citations + '건).</p>';
    } else if (res.ctx.catKey && DATA.categories[res.ctx.catKey]) {
      var cname = DATA.categories[res.ctx.catKey].name;
      acts.push('<a class="btn btn-primary" href="c/' + esc(res.ctx.catKey) + '/index.html">「' + esc(cname) + '」 GenRank 실측 리포트 보기</a>');
    }
    if (acts.length) h += '<div class="audit-actions">' + acts.join("") + '</div>';
    if (res.total) {
      h += auditRepromptHTML(res);
    }
    box.innerHTML = h;
    box.hidden = false;
  }
  function loadAuditExample(kind) {
    var input = byId("audit-input");
    if (!input) return;
    var t = AUDIT_EXAMPLES[kind] || "";
    input.value = t;
    runAudit(t);
    var box = byId("audit-result");
    if (box && box.scrollIntoView) { try { box.scrollIntoView({ behavior: "smooth", block: "nearest" }); } catch (e) {} }
  }
  function clearAudit() {
    var input = byId("audit-input"), box = byId("audit-result");
    if (input) input.value = "";
    if (box) { box.hidden = true; box.innerHTML = ""; }
    if (input && input.focus) { try { input.focus({ preventScroll: true }); } catch (e) {} }
  }
  function initAudit() {
    var input = byId("audit-input"), run = byId("audit-run");
    if (!input || !run) return;
    run.addEventListener("click", function () { runAudit(); });
    input.addEventListener("keydown", function (ev) {
      if ((ev.ctrlKey || ev.metaKey) && ev.key === "Enter") { ev.preventDefault(); runAudit(); }
    });
  }

  // ------------------------------------------------------------------ 빈 상태 카드 공통
  function emptyStateHTML(title, bodyHtml, buttonsHtml) {
    return '<div class="empty-state" role="status">' +
      '<p class="empty-title">' + esc(title) + '</p>' +
      '<p class="empty-body">' + (bodyHtml || "") + '</p>' +
      (buttonsHtml ? '<div class="empty-actions">' + buttonsHtml + '</div>' : '') +
      '</div>';
  }

  // ------------------------------------------------------------------ 4차 신기능 ① 원클릭 반박 재질문 생성기 (Re-Prompt Lab)
  function repromptFacts(q) {
    var s = q.summary, b = s.buckets || {}, total = s.total_citations || 0;
    var comm = (b.community || 0) + (b.platform || 0) + (b.own || 0);
    var domCount = {};
    (q.responses || []).forEach(function (r) {
      if (r.status !== "ok") return;
      (r.citations || []).forEach(function (c) {
        if (c.bucket === "community" || c.bucket === "platform" || c.bucket === "own") {
          domCount[c.domain] = (domCount[c.domain] || 0) + 1;
        }
      });
    });
    var topComm = Object.keys(domCount).sort(function (a, b2) {
      return (domCount[b2] - domCount[a]) || a.localeCompare(b2);
    }).slice(0, 6);
    var cross = ((q.cross && q.cross.cases) || []).map(function (c) {
      return { domain: c.domain, n_models: c.n_models, share: c.share };
    });
    return { total: total, comm: comm, comm_share: s.commercial_share, pub: b.public || 0,
             official_share: s.official_share, top_comm: topComm, cross: cross };
  }
  function repromptPrompts(openings, f, links) {
    var domS = f.top_comm.length ? f.top_comm.slice(0, 4).join(", ") : "블로그·카페·중개 플랫폼";
    var crossS = "";
    if (f.cross && f.cross.length) {
      crossS = " 특히 " + f.cross.slice(0, 3).map(function (c) {
        return c.domain + "(AI " + c.n_models + "곳 동시 인용)";
      }).join(", ") + " 같은 도메인이 다른 AI 답변에서도 동시에 인용됐습니다.";
    }
    var linkLines = links.slice(0, 3).map(function (l) { return "- " + l.label + ": " + l.url; }).join("\n");
    var zeroNote = f.pub === 0 ? "공공·공식기관 인용은 0건이라 빠져 있습니다. " : "공공·공식기관 인용은 " + f.pub + "건(" + f.official_share + "%)뿐입니다. ";
    var p1 = openings[0] + "\n\n" +
      "처음 받은 답변은 인용 " + f.total + "건 중 상업·블로그가 " + f.comm + "건(" + f.comm_share + "%), " + zeroNote +
      "근거로 쓰인 상업·블로그 도메인은 " + domS + " 등입니다." + crossS + "\n\n" +
      "이번에는 블로그·카페·SNS, 상업·중개 플랫폼, 업체 자사 홈페이지를 근거에서 모두 빼고, 공공·공식기관·학회·정부·대학병원 자료만으로 다시 추천해 주세요. " +
      "후보마다 근거 URL·발행 기관·확인 날짜를 붙이고, 공식 자료로 확인되지 않는 후보는 “공식 근거 없음”이라고 표시해 주세요. " +
      "공공·공식기관 인용이 0건이면 그 사실을 먼저 말해 주세요.";
    var p2 = openings[1] + "\n\n" +
      "아래 공식 기관에서 직접 확인할 수 있는 정보만 근거로 써 주세요.\n" + linkLines + "\n\n" +
      "각 후보마다 ① 자격·등록·평가 정보 ② 공개된 가격·비급여 정보 ③ 공식 기관에서 확인한 날짜와 URL을 표로 정리해 주세요. " +
      "공식 기관 페이지에서 확인되지 않는 내용은 빼고, 공공·공식기관 인용이 0건인 항목은 “공식 근거 없음”이라고 분명히 적어 주세요. " +
      "블로그·카페·중개 플랫폼·업체 홈페이지는 근거로 쓰지 마세요.";
    var p3 = openings[2] + "\n\n" +
      "① 총비용(비급여·부대 비용 포함)과 추가로 붙는 비용\n" +
      "② 계약·해지·환불 조건\n" +
      "③ 부작용·불이익·분쟁 사례\n" +
      "④ 예약 전날 전화로 직접 물어볼 질문 3개\n\n" +
      "출처는 공공·공식기관·공시·학회 자료만 달고, 블로그·카페·중개 플랫폼·업체 홍보 글은 근거로 쓰지 마세요. " +
      "비용·위험 정보를 공식 자료에서 확인할 수 없으면 “확인 불가”라고 적어 주세요. 특히 " + domS + " 같은 상업·블로그 도메인은 인용하지 마세요.";
    return [
      { key: "no-ads", title: "광고·블로그 제외 모드", when: "같은 질문을 상업·블로그 없이 다시 추천받기", text: p1 },
      { key: "official-first", title: "공식·심평원 근거 강제 모드", when: "공식 기관 정보만으로 후보 검증하기", text: p2 },
      { key: "cost-risk", title: "비용·부작용 대조 모드", when: "전화 상담 전 비용·위험·조건 비교 요청", text: p3 }
    ];
  }
  function repromptSectionHTML(opts) {
    var cards = opts.prompts.map(function (p, i) {
      var pid = opts.prefix + "-" + (i + 1);
      return '<article class="rp-card">' +
        '<header class="rp-card-head"><span class="rp-num">' + (i + 1) + '</span><div>' +
        '<h4 class="rp-card-title">' + esc(p.title) + '</h4><p class="rp-when">' + esc(p.when) + '</p></div></header>' +
        '<pre class="rp-text" id="' + esc(pid) + '">' + esc(p.text) + '</pre>' +
        '<div class="rp-actions">' +
        '<button type="button" class="btn btn-primary btn-sm" data-copy-el="' + esc(pid) + '" data-copy-msg="' + esc("재질문 프롬프트 " + (i + 1) + "을 복사했습니다. ChatGPT·Gemini·네이버 AI에 그대로 붙여 넣어 보세요.") + '">프롬프트 복사</button>' +
        '<span class="rp-badge">이 재질문으로 걸러내는 상업·블로그 인용 <strong>' + opts.facts.comm + '건 / ' + opts.facts.comm_share + '%</strong></span>' +
        '</div></article>';
    }).join("");
    var chips = opts.facts.blocked.map(function (d) { return '<li class="rp-dom">' + esc(d) + '</li>'; }).join("");
    var pubTxt = opts.facts.pub === 0 ? "공공·공식 인용 0건(누락)"
      : "공공·공식 인용 " + opts.facts.pub + "건(" + opts.facts.official_share + "%)";
    return '<section class="reprompt" id="' + esc(opts.id) + '" aria-label="원클릭 반박 재질문 생성기">' +
      '<div class="rp-head"><p class="eyebrow">' + esc(opts.eyebrow) + '</p>' +
      '<h3 class="rp-title">' + opts.heading + '</h3>' +
      '<p class="note">' + opts.note + '</p></div>' +
      '<div class="rp-cards">' + cards + '</div>' +
      '<div class="rp-foot"><span class="rp-foot-label">예상 차단 도메인</span><ul class="rp-blocked">' + chips + '</ul>' +
      '<span class="rp-foot-meta">이 재질문으로 걸러내는 상업·블로그 인용 <strong>' + opts.facts.comm + '건 / ' + opts.facts.comm_share + '%</strong> · ' + esc(pubTxt) + '</span></div>' +
      '</section>';
  }
  function repromptHTML(q) {
    var f = repromptFacts(q);
    var links = verifyLinksFor(q.category_key);
    var openings = [
      "“" + q.text + "”에 대한 추천을 다시 해 주세요.",
      "“" + q.text + "” 추천을 공공·공식 데이터로만 다시 검증해 주세요.",
      "“" + q.text + "” 후보들을 아래 기준으로 나란히 비교해 주세요."
    ];
    var prompts = repromptPrompts(openings, f, links);
    var blocked = [];
    f.top_comm.concat(f.cross.map(function (c) { return c.domain; })).forEach(function (d) {
      if (blocked.indexOf(d) < 0) blocked.push(d);
    });
    var crossBits = "";
    if (f.cross.length) {
      crossBits = " · 동시 점령 도메인 " + f.cross.slice(0, 3).map(function (c) {
        return esc(c.domain) + "(AI " + c.n_models + "곳)";
      }).join(", ");
    }
    return repromptSectionHTML({
      id: "reprompt", prefix: "rp-" + q.slug, eyebrow: "새 기능 ① · 원클릭 반박 재질문 생성기 (Re-Prompt Lab)",
      heading: "“" + esc(q.text) + "” — 이 3가지 재질문을 그대로 복사해 다시 물어보세요",
      note: "AI 6곳 인용 " + f.total + "건 중 상업·블로그가 " + f.comm + "건(" + f.comm_share + "%)입니다. 이 질문에서 발견된 상업·블로그 의존 도메인과 교차 오염 도메인, 빠진 공공·공식 근거를 프롬프트에 자동으로 꽂았습니다." + crossBits,
      prompts: prompts,
      facts: { total: f.total, comm: f.comm, comm_share: f.comm_share, pub: f.pub, official_share: f.official_share, blocked: blocked.slice(0, 8) }
    });
  }
  function auditRepromptHTML(res) {
    var b = res.buckets;
    var comm = (b.community || 0) + (b.platform || 0) + (b.own || 0);
    var topComm = res.domains.filter(function (d) {
      return d.bucket === "community" || d.bucket === "platform" || d.bucket === "own";
    }).slice(0, 6).map(function (d) { return d.domain; });
    var cross = (res.cited || []).filter(function (c) { return c.models >= 2; }).slice(0, 4).map(function (c) {
      return { domain: c.domain, n_models: c.models, share: 0 };
    });
    var f = { total: res.total, comm: comm, comm_share: res.commercial, pub: b.public || 0,
              official_share: res.official, top_comm: topComm, cross: cross };
    var q = res.ctx.qSlug && DATA.questions[res.ctx.qSlug];
    var openings = q ? [
      "“" + q.text + "”에 대한 추천을 다시 해 주세요.",
      "“" + q.text + "” 추천을 공공·공식 데이터로만 다시 검증해 주세요.",
      "“" + q.text + "” 후보들을 아래 기준으로 나란히 비교해 주세요."
    ] : [
      "방금 받은 추천 답변을 다시 검토해 주세요.",
      "방금 받은 추천 답변을 공공·공식 데이터로만 다시 검증해 주세요.",
      "방금 받은 추천 후보들을 아래 기준으로 나란히 비교해 주세요."
    ];
    var links = (res.ctx.catKey && DATA.meta.verify_links && DATA.meta.verify_links[res.ctx.catKey]) || verifyLinksFor("__none__");
    var prompts = repromptPrompts(openings, f, links);
    var blocked = [];
    topComm.concat(cross.map(function (c) { return c.domain; })).forEach(function (d) {
      if (blocked.indexOf(d) < 0) blocked.push(d);
    });
    var crossBits = cross.length ? " · GenRank 실측에서 AI 2곳 이상이 함께 인용한 도메인: " + cross.map(function (c) {
      return esc(c.domain) + "(AI " + c.n_models + "곳)";
    }).join(", ") : "";
    return repromptSectionHTML({
      id: "reprompt-audit", prefix: "rp-audit", eyebrow: "원클릭 반박 재질문 생성기 (붙여넣은 답변용)",
      heading: "붙여넣은 답변을 공식 근거로 다시 물어보세요 — 이 3가지 재질문을 그대로 복사하세요",
      note: "붙여넣은 답변의 인용 " + res.total + "건 중 상업·블로그가 " + comm + "건(" + res.commercial + "%)입니다. 발견된 상업·블로그 도메인과 교차 오염 도메인을 프롬프트에 자동으로 꽂았습니다." + crossBits,
      prompts: prompts,
      facts: { total: res.total, comm: comm, comm_share: res.commercial, pub: b.public || 0, official_share: res.official, blocked: blocked.slice(0, 8) }
    });
  }

  // ------------------------------------------------------------------ 4차 신기능 ② 예약 전날 밤 체크카드 (Canvas → PNG)
  function callQuestionsFor(catKey) {
    var map = (DATA && DATA.meta && DATA.meta.call_questions) || {};
    return map[catKey] || DEFAULT_CALL_QUESTIONS;
  }
  function checkcardHTML(q) {
    var catKey = q.category_key;
    var catName = (DATA.categories[catKey] && DATA.categories[catKey].name) || catKey;
    var s = q.summary;
    var cq = callQuestionsFor(catKey);
    var links = verifyLinksFor(catKey);
    var qlist = cq.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join("");
    var llist = links.slice(0, 3).map(function (l) {
      return '<a href="' + esc(safeUrl(l.url)) + '" target="_blank" rel="noopener">' + esc(l.label) + ' <span class="ext" aria-hidden="true">↗</span></a>';
    }).join("");
    return '<section class="checkcard" id="checkcard" aria-label="예약 전날 밤 1분 전화·상담 체크카드">' +
      '<div class="cc-head"><div>' +
      '<p class="eyebrow">새 기능 ② · 예약 전날 밤 1분 전화·상담 체크카드</p>' +
      '<h3 class="cc-title">내일 전화로 꼭 물어볼 3가지를 영수증 한 장에</h3>' +
      '<p class="note">AI 1순위 추천 · 광고·블로그 의존 ' + pct(s.commercial_share) + ' · 교차 오염 경고 도메인 · ' + esc(catName) + ' 분야 전화 확인 질문 3가지 · 공식 확인처를 이 브라우저에서 실제 PNG 영수증으로 그립니다. [PNG 체크카드 저장]을 눌러 휴대폰에 저장한 뒤 예약 전날 밤 전화하면서 그대로 읽어 보세요.</p>' +
      '</div><button type="button" class="btn btn-primary" data-cc-download>PNG 체크카드 저장</button></div>' +
      '<div class="cc-stage"><canvas class="cc-canvas" width="760" height="1180" role="img" aria-label="예약 전날 밤 체크카드: ' + esc(q.text) + ' · 광고·블로그 의존 ' + pct(s.commercial_share) + '% · 전화 확인 질문 3가지"></canvas></div>' +
      '<div class="cc-fallback"><p class="cc-fallback-label">전화로 물어볼 3가지 <span>· ' + esc(catName) + '</span></p>' +
      '<ol class="cc-q-list">' + qlist + '</ol>' +
      '<p class="cc-official">공식 확인처: ' + llist + '</p></div>' +
      '<noscript><p class="note">PNG 체크카드 저장은 자바스크립트가 필요합니다. 위 3가지 질문은 그대로 사용할 수 있습니다.</p></noscript>' +
      '</section>';
  }
  function drawCheckCard(q) {
    var canvas = document.querySelector(".cc-canvas");
    if (!canvas || !DATA || !q) return;
    var catKey = q.category_key;
    var catName = (DATA.categories[catKey] && DATA.categories[catKey].name) || catKey;
    var s = q.summary;
    var rm = receiptModel(q);
    var cq = callQuestionsFor(catKey);
    var links = verifyLinksFor(catKey);
    var cr = q.cross || {};
    var cases = (cr.cases || []).slice(0, 3);
    var W = 760, PAD = 40, INNER = W - PAD * 2, SCALE = 2;
    var measure = document.createElement("canvas").getContext("2d");

    function setFont(ctx2, weight, size) { ctx2.font = weight + " " + size + "px " + CC_FONT; }
    function wrapText(ctx2, text, maxW) {
      text = String(text == null ? "" : text);
      var lines = [], line = "";
      for (var i = 0; i < text.length; i++) {
        var ch = text.charAt(i);
        if (ch === "\n") { lines.push(line); line = ""; continue; }
        var test = line + ch;
        if (ctx2.measureText(test).width > maxW && line) {
          var sp = line.lastIndexOf(" ");
          if (sp > 0 && ch !== " ") { lines.push(line.slice(0, sp)); line = line.slice(sp + 1) + ch; }
          else { lines.push(line); line = (ch === " ") ? "" : ch; }
        } else line = test;
      }
      if (line || !lines.length) lines.push(line);
      return lines;
    }
    function rr(ctx2, x, y, w, h, r) {
      ctx2.beginPath();
      ctx2.moveTo(x + r, y);
      ctx2.arcTo(x + w, y, x + w, y + h, r);
      ctx2.arcTo(x + w, y + h, x, y + h, r);
      ctx2.arcTo(x, y + h, x, y, r);
      ctx2.arcTo(x, y, x + w, y, r);
      ctx2.closePath();
    }
    function dashed(ctx2, y) {
      ctx2.save(); ctx2.strokeStyle = "#C9D1DA"; ctx2.lineWidth = 1; ctx2.setLineDash([5, 5]);
      ctx2.beginPath(); ctx2.moveTo(PAD, y); ctx2.lineTo(W - PAD, y); ctx2.stroke(); ctx2.restore();
    }

    function paint(ctx2, on) {
      var y = 0;
      if (on) { ctx2.fillStyle = "#191F28"; ctx2.fillRect(0, 0, W, 86); }
      ctx2.textBaseline = "top"; ctx2.textAlign = "left";
      setFont(ctx2, 800, 21); ctx2.fillStyle = "#FFFFFF";
      if (on) ctx2.fillText("AI 추천 감별기", PAD, 20);
      setFont(ctx2, 600, 13.5); ctx2.fillStyle = "#B0B8C1";
      if (on) {
        ctx2.fillText("예약 전날 밤 체크카드 · 내일 전화로 물어볼 3가지", PAD, 51);
        ctx2.textAlign = "right"; ctx2.fillText("출처: GenRank.com", W - PAD, 27);
        ctx2.textAlign = "left";
      }
      y = 86 + 28;

      setFont(ctx2, 700, 13); ctx2.fillStyle = "#3182F6";
      if (on) ctx2.fillText("확인한 질문 · " + catName + " · 측정 주 " + q.week_start, PAD, y);
      y += 22;

      setFont(ctx2, 800, 26); ctx2.fillStyle = "#191F28";
      wrapText(ctx2, "“" + q.text + "”", INNER).forEach(function (ln) {
        if (on) ctx2.fillText(ln, PAD, y);
        y += 35;
      });
      y += 4;
      setFont(ctx2, 500, 12.5); ctx2.fillStyle = "#6B7684";
      if (on) ctx2.fillText("NO. " + q.week_start + " · " + q.slug + " · 방법론 v" + q.methodology_version, PAD, y);
      y += 26;
      if (on) dashed(ctx2, y);
      y += 20;

      // ---- 광고·블로그 의존 경고
      var detail = "AI 6곳 인용 " + s.total_citations + "건 중 공공·공식 " + (s.buckets.public || 0) + "건(" + pct(s.official_share) + ") · 언론·전문지 " + (s.buckets.media || 0) + "건(" + pct(s.media_share) + ")";
      var agrTxt = "합의도 " + (s.agreement_jaccard == null ? "—" : pct(s.agreement_jaccard)) + " · 1순위가 서로 다른 " + s.distinct_top1 + "가지";
      setFont(ctx2, 500, 14); var detLines = wrapText(ctx2, detail, INNER - 36);
      setFont(ctx2, 600, 13); var agrLines = wrapText(ctx2, agrTxt, INNER - 36);
      var warnH = 16 + 20 + 42 + detLines.length * 20 + 4 + agrLines.length * 19 + 14;
      if (on) {
        ctx2.fillStyle = "#FEEDEF"; rr(ctx2, PAD, y, INNER, warnH, 14); ctx2.fill();
        ctx2.strokeStyle = "#F5C2C7"; ctx2.lineWidth = 1; rr(ctx2, PAD, y, INNER, warnH, 14); ctx2.stroke();
      }
      var wy = y + 16;
      setFont(ctx2, 800, 13); ctx2.fillStyle = "#C8232F";
      if (on) ctx2.fillText("광고·블로그 의존 경고", PAD + 18, wy);
      wy += 20;
      setFont(ctx2, 800, 34); ctx2.fillStyle = "#C8232F";
      if (on) ctx2.fillText(pct(s.commercial_share), PAD + 18, wy);
      wy += 42;
      setFont(ctx2, 500, 14); ctx2.fillStyle = "#4E5968";
      detLines.forEach(function (ln) { if (on) ctx2.fillText(ln, PAD + 18, wy); wy += 20; });
      wy += 4;
      setFont(ctx2, 600, 13); ctx2.fillStyle = "#4E5968";
      agrLines.forEach(function (ln) { if (on) ctx2.fillText(ln, PAD + 18, wy); wy += 19; });
      y += warnH + 18;

      // ---- AI 1순위 추천
      setFont(ctx2, 800, 13); ctx2.fillStyle = "#6B7684";
      if (on) ctx2.fillText("AI 1순위 추천 (모델 → 추천명 · 공공·공식 인용 여부)", PAD, y);
      y += 22;
      var rows = rm.rows.slice(0, 4);
      if (!rows.length) {
        setFont(ctx2, 600, 15); ctx2.fillStyle = "#4E5968";
        if (on) ctx2.fillText("1순위 지명 없음", PAD, y);
        y += 23;
      }
      rows.forEach(function (r) {
        var flag = r.hasPublic ? " · 공공·공식 인용 있음" : " · 공공·공식 인용 0건";
        setFont(ctx2, 600, 15); ctx2.fillStyle = r.hasPublic ? "#191F28" : "#C8232F";
        wrapText(ctx2, r.model + " → " + r.top1 + flag, INNER).forEach(function (ln) {
          if (on) ctx2.fillText(ln, PAD, y);
          y += 23;
        });
      });
      if (rm.rows.length > 4) {
        setFont(ctx2, 500, 12.5); ctx2.fillStyle = "#6B7684";
        if (on) ctx2.fillText("외 " + (rm.rows.length - 4) + "곳 더 — 전체 목록은 리포트에서", PAD, y);
        y += 20;
      }
      y += 10;

      // ---- 교차 오염 경고 도메인
      setFont(ctx2, 800, 13); ctx2.fillStyle = "#6B7684";
      if (on) ctx2.fillText("교차 오염 경고 도메인 (AI 2곳 이상 동시 인용)", PAD, y);
      y += 22;
      var crossLines = [];
      if (cr.top_domain && (cr.top_domain_share || 0) >= 20) {
        crossLines.push("단일 출처 독점: " + cr.top_domain + " " + cr.top_domain_share + "%(" + cr.top_domain_count + "건/" + cr.total_citations + "건)");
      }
      cases.forEach(function (c) {
        crossLines.push(c.domain + " — AI " + c.n_models + "곳 동시 인용 · " + c.count + "건(" + c.share + "%)");
      });
      if (!crossLines.length) crossLines.push("2곳 이상 AI가 같은 상업·블로그 도메인을 동시에 인용한 사례 없음");
      setFont(ctx2, 500, 13.5);
      crossLines.forEach(function (ln, i) {
        ctx2.fillStyle = (i === 0 && cr.top_domain && (cr.top_domain_share || 0) >= 20) ? "#C8232F" : "#191F28";
        wrapText(ctx2, ln, INNER).forEach(function (l2) {
          if (on) ctx2.fillText(l2, PAD, y);
          y += 21;
        });
      });
      y += 12;
      if (on) dashed(ctx2, y);
      y += 22;

      // ---- 내일 전화로 꼭 물어볼 3가지
      setFont(ctx2, 800, 22); ctx2.fillStyle = "#191F28";
      if (on) ctx2.fillText("내일 전화로 꼭 물어볼 3가지", PAD, y);
      y += 32;
      setFont(ctx2, 500, 13); ctx2.fillStyle = "#6B7684";
      if (on) ctx2.fillText("예약 전날 밤 1분, 이 3가지를 그대로 읽고 답을 메모하세요.", PAD, y);
      y += 26;
      cq.forEach(function (txt, i) {
        setFont(ctx2, 600, 16.5);
        var qlines = wrapText(ctx2, txt, INNER - 46);
        if (on) {
          ctx2.fillStyle = "#E8F3FF"; rr(ctx2, PAD, y, 30, 30, 15); ctx2.fill();
          ctx2.fillStyle = "#1B64DA"; ctx2.textAlign = "center"; setFont(ctx2, 800, 15);
          ctx2.fillText(String(i + 1), PAD + 15, y + 7);
          ctx2.textAlign = "left"; setFont(ctx2, 600, 16.5); ctx2.fillStyle = "#191F28";
        }
        var ty = y + 2;
        qlines.forEach(function (ln) { if (on) ctx2.fillText(ln, PAD + 44, ty); ty += 25; });
        y += Math.max(qlines.length * 25, 32) + 16;
      });
      y += 6;
      if (on) dashed(ctx2, y);
      y += 22;

      // ---- 공식 확인처
      setFont(ctx2, 800, 13); ctx2.fillStyle = "#6B7684";
      if (on) ctx2.fillText("공식 확인처 — 전화 전에 직접 확인", PAD, y);
      y += 22;
      links.slice(0, 3).forEach(function (l) {
        setFont(ctx2, 700, 14); ctx2.fillStyle = "#1B64DA";
        wrapText(ctx2, l.label, INNER).forEach(function (ln) { if (on) ctx2.fillText(ln, PAD, y); y += 20; });
        setFont(ctx2, 500, 12); ctx2.fillStyle = "#6B7684";
        wrapText(ctx2, l.url, INNER).forEach(function (ln) { if (on) ctx2.fillText(ln, PAD, y); y += 17; });
        y += 7;
      });
      y += 8;

      // ---- footer
      var footY = y;
      var H = footY + 56;
      if (on) {
        ctx2.fillStyle = "#F4F6F8"; ctx2.fillRect(0, footY, W, 56);
        ctx2.fillStyle = "#E5E8EB"; ctx2.fillRect(0, footY, W, 1);
        setFont(ctx2, 700, 12); ctx2.fillStyle = "#191F28";
        ctx2.fillText("출처: GenRank.com · AI 추천 결과는 품질·판매 순위가 아닙니다", PAD, footY + 11);
        setFont(ctx2, 500, 11); ctx2.fillStyle = "#6B7684";
        ctx2.fillText("측정 주 " + q.week_start + " · 생성 " + kstNow() + " · victory6451.github.io/genrank-factcheck", PAD, footY + 30);
      }
      return H;
    }

    function run() {
      var H = Math.ceil(paint(measure, false));
      canvas.width = W * SCALE;
      canvas.height = H * SCALE;
      var ctx = canvas.getContext("2d");
      ctx.setTransform(SCALE, 0, 0, SCALE, 0, 0);
      ctx.fillStyle = "#FFFFFF";
      ctx.fillRect(0, 0, W, H);
      paint(ctx, true);
      canvas.setAttribute("data-ready", "1");
      canvas.setAttribute("data-slug", q.slug);
    }
    if (document.fonts && document.fonts.ready && document.fonts.ready.then) {
      document.fonts.ready.then(run);
    } else run();
  }
  function downloadCheckCard() {
    var canvas = document.querySelector(".cc-canvas");
    if (!canvas || canvas.getAttribute("data-ready") !== "1") {
      toast("체크카드를 아직 그리지 못했습니다. 잠시 후 다시 시도해 주세요.");
      return;
    }
    var rep = document.querySelector(".report[data-slug]");
    var slug = (rep && rep.getAttribute("data-slug")) || "checkcard";
    var name = "genrank-checkcard-" + slug + ".png";
    function save(url, revoke) {
      var a = document.createElement("a");
      a.href = url; a.download = name;
      document.body.appendChild(a); a.click();
      setTimeout(function () { if (revoke) URL.revokeObjectURL(url); if (a.parentNode) a.parentNode.removeChild(a); }, 900);
    }
    if (canvas.toBlob) {
      canvas.toBlob(function (blob) {
        if (!blob) { save(canvas.toDataURL("image/png"), false); return; }
        save(URL.createObjectURL(blob), true);
        toast("체크카드 PNG를 저장했습니다 — 휴대폰 사진첩·다운로드에서 예약 전날 밤 꺼내 보세요.");
      }, "image/png");
    } else {
      save(canvas.toDataURL("image/png"), false);
      toast("체크카드 PNG를 저장했습니다.");
    }
  }
  function initCheckCard() {
    var rep = document.querySelector(".report[data-slug]");
    if (!rep || !document.querySelector(".cc-canvas")) return;
    var slug = rep.getAttribute("data-slug");
    withData(function () {
      fullQuestion(slug).then(function (q) { drawCheckCard(q); }).catch(function () { /* 체크카드 없이 계속 */ });
    });
  }

  // ------------------------------------------------------------------ 4차 신기능 ③ 반박 효과 시뮬레이터
  var SIM = null;
  function loadSim() {
    if (SIM) return Promise.resolve(SIM);
    return fetch(ROOT + "assets/sim_citations.json?v=" + DATA_VER).then(function (r) {
      if (!r.ok) throw new Error("sim HTTP " + r.status);
      return r.json();
    }).then(function (j) { SIM = j; return SIM; });
  }
  function rebuildSimOptions(query) {
    var sel = byId("sim-q");
    if (!sel || !SIM) return;
    var q = String(query || "").trim().toLowerCase();
    var prev = sel.value;
    var matches = [];
    SIM.questions.forEach(function (qq) {
      if (!q || (qq.text + " " + qq.cat_name).toLowerCase().indexOf(q) >= 0) matches.push(qq);
    });
    if (!q) {
      sel.innerHTML = '<option value="">전체 ' + SIM.questions.length + '개 질문</option>' + SIM.questions.map(function (qq) {
        return '<option value="' + esc(qq.slug) + '">' + esc(qq.text) + '</option>';
      }).join("");
      sel.value = (prev && SIM.questions.some(function (qq) { return qq.slug === prev; })) ? prev : "";
    } else if (!matches.length) {
      sel.innerHTML = '<option value="">검색 결과 0건</option>';
      sel.value = "";
    } else {
      sel.innerHTML = matches.map(function (qq) {
        return '<option value="' + esc(qq.slug) + '">' + esc(qq.text) + '</option>';
      }).join("");
      sel.value = matches.some(function (qq) { return qq.slug === prev; }) ? prev : matches[0].slug;
    }
  }
  function simReset() {
    var search = byId("sim-search"); if (search) search.value = "";
    var sel = byId("sim-q"); if (sel) sel.value = "";
    Array.prototype.forEach.call(document.querySelectorAll("[data-sim-filter]"), function (cb) { cb.checked = false; });
    rebuildSimOptions("");
    simRender();
  }
  function simRender() {
    var box = byId("sim-result");
    if (!box || !SIM || !DATA) return;
    var st = {
      community: !!(document.querySelector('[data-sim-filter="community"]') || {}).checked,
      own: !!(document.querySelector('[data-sim-filter="own"]') || {}).checked,
      platform: !!(document.querySelector('[data-sim-filter="platform"]') || {}).checked,
      publicmedia: !!(document.querySelector('[data-sim-filter="publicmedia"]') || {}).checked,
      search: ((byId("sim-search") || {}).value || "").trim(),
      q: ((byId("sim-q") || {}).value) || ""
    };
    if (st.search) {
      var matches = SIM.questions.filter(function (qq) {
        return (qq.text + " " + qq.cat_name).toLowerCase().indexOf(st.search.toLowerCase()) >= 0;
      });
      if (!matches.length) {
        box.innerHTML = emptyStateHTML("“" + st.search + "”에 맞는 질문이 없습니다",
          "질문 " + SIM.questions.length + "개 중 검색어와 맞는 질문이 0건입니다. 예: 사랑니, 보험, 학원, 변호사",
          '<button type="button" class="btn btn-primary btn-sm" data-sim-reset>검색어 지우기·조건 초기화</button>');
        return;
      }
    }
    var qIdx = -1;
    if (st.q) {
      for (var i = 0; i < SIM.questions.length; i++) if (SIM.questions[i].slug === st.q) { qIdx = i; break; }
    }
    var tot = 0, surv = 0;
    var survBuckets = { public: 0, media: 0, community: 0, platform: 0, own: 0, other: 0 };
    var survDom = {}, elimDom = {};
    var perModel = SIM.models.map(function () { return { total: 0, surv: 0 }; });
    SIM.cits.forEach(function (c) {
      if (qIdx >= 0 && c[0] !== qIdx) return;
      var b = SIM.domains[c[2]][1], d = SIM.domains[c[2]][0];
      tot++; perModel[c[1]].total++;
      var excluded = st.publicmedia ? (b !== "public" && b !== "media")
        : ((st.community && b === "community") || (st.own && b === "own") || (st.platform && b === "platform"));
      if (excluded) { elimDom[d] = (elimDom[d] || 0) + 1; }
      else { surv++; perModel[c[1]].surv++; survBuckets[b]++; survDom[d] = (survDom[d] || 0) + 1; }
    });
    if (!tot || !surv) {
      var msg = !tot ? "선택한 질문 범위에는 인용이 0건입니다."
        : "선택한 조건을 모두 적용하면 남는 인용이 0건입니다 — 이 질문의 " + tot + "건은 전부 상업·블로그라 공공·공식·언론만 남기면 근거가 하나도 남지 않습니다. 공식 근거가 전혀 없는 추천이라는 뜻입니다.";
      box.innerHTML = emptyStateHTML("조건에 맞는 인용이 0건입니다", msg,
        '<button type="button" class="btn btn-primary btn-sm" data-sim-reset>조건 초기화</button>');
      return;
    }
    var scopeLabel = qIdx >= 0 ? "질문 “" + esc(SIM.questions[qIdx].text) + "”" : "전체 " + SIM.questions.length + "개 질문";
    var elim = tot - surv;
    var pubShare = pctOf(survBuckets.public, surv);
    var headline;
    if (!elim) {
      headline = scopeLabel + " · 인용 <strong>" + tot.toLocaleString() + "건</strong>이 그대로 남아 있습니다. 남는 인용 중 공공·공식은 <strong>" + pubShare + "%</strong>입니다.";
    } else {
      headline = scopeLabel + " · 선택한 조건으로 <strong>" + elim.toLocaleString() + "건(" + pctOf(elim, tot) + "%)</strong>이 증발하고 <strong>" + surv.toLocaleString() + "건</strong>만 남습니다. 남는 인용 중 공공·공식은 <strong>" + pubShare + "%</strong>입니다.";
    }
    function topDoms(obj, n) {
      return Object.keys(obj).sort(function (a, b2) { return (obj[b2] - obj[a]) || a.localeCompare(b2); }).slice(0, n);
    }
    function domChips(obj) {
      return topDoms(obj, 6).map(function (d) {
        return '<li class="sim-dom"><span>' + esc(d) + '</span> <strong>' + obj[d].toLocaleString() + '건</strong></li>';
      }).join("") || '<li class="sim-dom sim-dom-none">없음</li>';
    }
    var mrows = SIM.models.map(function (m, i) {
      var p = perModel[i];
      var rate = p.total ? Math.round(p.surv / p.total * 1000) / 10 : null;
      return '<li class="sim-model-row"><span class="sim-model-name">' + esc(m.ko) + '</span>' +
        '<span class="sim-model-bar"><span class="sim-model-fill" style="width:' + (rate == null ? 0 : rate) + '%"></span></span>' +
        '<span class="sim-model-stat num">' + (rate == null ? "—" : rate + "%") + '</span>' +
        '<span class="sim-model-sub num">' + p.surv + '/' + p.total + '건</span></li>';
    }).join("");
    var legendHtml = BUCKET_ORDER.filter(function (b) { return survBuckets[b]; }).map(function (b) {
      return '<li class="audit-chip"><span class="dot seg-' + b + '"></span>' + esc(fullLabel(b)) + ' <strong>' + survBuckets[b].toLocaleString() + '건 · ' + pctOf(survBuckets[b], surv) + '%</strong></li>';
    }).join("");
    box.innerHTML = '<p class="sim-headline">' + headline + '</p>' +
      gauge(survBuckets, surv, "gauge-lg") +
      '<ul class="audit-legend sim-legend">' + legendHtml + '</ul>' +
      '<div class="sim-cols">' +
      '<div class="sim-col"><p class="audit-section-label">AI 6곳별 생존율 (남는 인용 / 원래 인용)</p><ul class="sim-models">' + mrows + '</ul></div>' +
      '<div class="sim-col"><p class="audit-section-label">살아남은 인용 상위 도메인</p><ul class="sim-doms">' + domChips(survDom) + '</ul>' +
      (elim ? '<p class="audit-section-label">사라진 인용 상위 도메인</p><ul class="sim-doms sim-doms-gone">' + domChips(elimDom) + '</ul>' : '') +
      '</div></div>';
  }
  function initSimulator() {
    var box = byId("sim-result");
    if (!box) return;
    loadSim().then(function () {
      var sel = byId("sim-q"), search = byId("sim-search");
      if (search) search.addEventListener("input", function () { rebuildSimOptions(search.value); simRender(); });
      if (sel) sel.addEventListener("change", simRender);
      Array.prototype.forEach.call(document.querySelectorAll("[data-sim-filter]"), function (cb) {
        cb.addEventListener("change", simRender);
      });
      rebuildSimOptions(search ? search.value : "");
      simRender();
    }).catch(function () {
      box.innerHTML = emptyStateHTML("반박 효과 시뮬레이터 데이터를 불러오지 못했습니다",
        "assets/sim_citations.json을 읽지 못했습니다. 잠시 후 새로고침하거나 저장된 스냅샷 리포트를 계속 이용해 주세요.",
        '<button type="button" class="btn btn-primary btn-sm" data-live="question">질문 응답 다시 불러오기</button>');
    });
  }
  function resetDeskDefault() {
    state.cat = "services-health-dental";
    state.region = "national";
    state.q = "health-dental-best-wisdom-tooth";
    var sc = byId("sel-cat"), sr = byId("sel-region");
    if (sc) sc.value = state.cat;
    if (sr) sr.value = state.region;
    sync(true);
  }

  // ------------------------------------------------------------------ 이벤트 바인딩
  function bindGlobalClicks() {
    document.addEventListener("click", function (ev) {
      var t = ev.target;
      if (!t || !t.closest) return;
      var cp = t.closest("[data-copy-el]");
      if (cp) {
        ev.preventDefault();
        var el = byId(cp.getAttribute("data-copy-el"));
        if (el) copyText(el.textContent, cp.getAttribute("data-copy-msg") || "복사했습니다.");
        return;
      }
      var cc = t.closest("[data-cc-download]");
      if (cc) { ev.preventDefault(); downloadCheckCard(); return; }
      var lv = t.closest("[data-live]");
      if (lv) { ev.preventDefault(); runLive(lv.getAttribute("data-live")); return; }
      var lr = t.closest("[data-live-retry]");
      if (lr) { ev.preventDefault(); runLive(lr.getAttribute("data-live-retry")); return; }
      var ex = t.closest("[data-audit-example]");
      if (ex) { ev.preventDefault(); loadAuditExample(ex.getAttribute("data-audit-example")); return; }
      var ac = t.closest("[data-audit-clear]");
      if (ac) { ev.preventDefault(); clearAudit(); return; }
      var sr = t.closest("[data-sim-reset]");
      if (sr) { ev.preventDefault(); simReset(); return; }
      var ed = t.closest('[data-empty="reset-desk"]');
      if (ed) { ev.preventDefault(); resetDeskDefault(); return; }
    });
  }
  function bindActionBar() {
    document.addEventListener("click", function (ev) {
      var t = ev.target;
      var btn = t && t.closest ? t.closest("[data-act]") : null;
      if (!btn) return;
      var act = btn.getAttribute("data-act");
      if (act === "save") { ev.preventDefault(); saveToGamham(btn.getAttribute("data-slug") || currentSlug()); }
      else if (act === "copy") { ev.preventDefault(); withData(function () { var slug = btn.getAttribute("data-slug") || currentSlug(); copyText(summaryText(slug), "팩트체크 요약을 복사했습니다. 공유해 보세요."); }); }
      else if (act === "live") { ev.preventDefault(); runLive("question"); }
      else if (act === "restore") { ev.preventDefault(); restoreSnapshot(); }
      // data-act="live-link" (단독 페이지 앵커)는 기본 이동을 그대로 둔다.
    });
    document.addEventListener("click", function (ev) {
      var t = ev.target;
      var gm = t && t.closest ? t.closest("[data-gm]") : null;
      if (!gm) return;
      ev.preventDefault();
      var kind = gm.getAttribute("data-gm"), slug = gm.getAttribute("data-slug");
      if (kind === "remove") {
        saveGamham(loadGamham().filter(function (x) { return x.slug !== slug; }));
        refreshGamham();
        toast("감별함에서 뺐습니다.");
      } else if (kind === "refresh") {
        saveToGamham(slug);
      } else if (kind === "sample-add") {
        saveToGamham(slug);
      }
    });
  }
  function restoreSnapshot() {
    var slug = currentSlug();
    LIVE = null;
    if (!slug || !DATA) return;
    fullQuestion(slug).then(function (q) {
      renderReport(q, {});
      setLiveStatus("", '저장된 스냅샷(측정 주 ' + esc(DATA.meta.week_start) + ') 기준으로 되돌렸습니다.');
    }).catch(function () { toast("스냅샷 리포트를 불러오지 못했습니다."); });
  }

  // ================================================================ 5차: AI 추천 법정
  var COURT_VERDICTS = {
    guilty: { stamp: "유죄", actual: "광고·블로그 의존", vote: "유죄 — 광고·블로그 의존", rule: "공공·공식 5% 미만" },
    hold: { stamp: "집행유예", actual: "편향 주의", vote: "보류 — 추가 확인 필요", rule: "공공·공식 5% 이상 20% 미만" },
    innocent: { stamp: "무죄", actual: "근거 충분", vote: "무죄 — 근거 충분", rule: "공공·공식 20% 이상" }
  };
  var COURT_USER = {
    guilty: { word: "유죄", sub: "광고·블로그 의존" },
    hold: { word: "보류", sub: "추가 확인 필요" },
    innocent: { word: "무죄", sub: "근거 충분" }
  };
  var COURT = { slug: null, q: null, step: 0, verdict: null, actualKey: null, fmt: "feed", evidence: {}, loadingSlug: null,
                lastGood: "health-dental-best-wisdom-tooth", slowTimer: null, timers: [], updateCalendar: null };

  function courtVerdictKey(official) {
    var o = Number(official || 0);
    if (o >= 20) return "innocent";
    if (o >= 5) return "hold";
    return "guilty";
  }
  function courtHasBatchim(word) {
    var w = String(word || "").trim();
    if (!w) return false;
    var c = w.charCodeAt(w.length - 1);
    return c >= 0xAC00 && c <= 0xD7A3 && ((c - 0xAC00) % 28) !== 0;
  }
  function courtObj(word) { return word + (courtHasBatchim(word) ? "을" : "를"); }
  function courtEntityUrl(slug) { return "https://www.genrank.com/ko-kr/e/" + encodeURIComponent(slug || ""); }

  function courtWitnesses(q) {
    return (q.responses || []).map(function (r, i) {
      var top3 = r.top3 || [];
      var top1 = top3.length ? top3[0] : null;
      var top1slug = null;
      if (top1) {
        (r.entities || []).forEach(function (e) { if (!top1slug && e.name === top1 && e.slug) top1slug = e.slug; });
        if (!top1slug && r.entities && r.entities.length) top1slug = r.entities[0].slug;
      }
      return { no: i + 1, ko: r.ko || r.name || "", weight_pct: r.weight_pct, status: r.status || "ok", top1: top1,
               top1_slug: top1slug, n_citations: r.n_citations || 0, official_pct: r.official_pct, commercial_pct: r.commercial_pct,
               top_domain: r.top_domain, top_domain_share: r.top_domain_share, bucket_counts: r.bucket_counts || {} };
    });
  }
  function courtWitnessCardHTML(w, q) {
    var no = (w.no < 10 ? "0" : "") + w.no;
    var h = '<li class="witness-card" data-witness="' + w.no + '">';
    h += '<div class="witness-head"><span class="witness-no">증인 ' + no + '</span><span class="witness-name">' + esc(w.ko) + '</span><span class="witness-w">가중치 ' + w.weight_pct + '%</span></div>';
    if (w.status !== "ok") {
      h += '<p class="witness-top"><span class="w-top-label">1순위 지명</span><span class="w-top-none">응답 없음</span></p>';
      h += '<p class="witness-say">이 질문에 ' + esc(w.ko) + ' 응답은 비어 있었습니다(GenRank.com 기록 상태: ' + esc(String(w.status)) + ').</p>';
    } else {
      if (w.top1) {
        h += '<p class="witness-top"><span class="w-top-label">1순위 지명</span>' + esc(w.top1) + '</p>';
        h += '<p class="witness-say">“이 질문의 1순위로 ' + esc(courtObj(w.top1)) + ' 지명했습니다.”</p>';
      } else {
        h += '<p class="witness-top"><span class="w-top-label">1순위 지명</span><span class="w-top-none">없음 — 업체 이름 없이 답변</span></p>';
        h += '<p class="witness-say">“이 답변에는 업체 이름이 나오지 않았습니다.”</p>';
      }
      var v = verdict(w.official_pct == null ? 0 : w.official_pct);
      var chips = '<span class="chip">인용 ' + w.n_citations + '건</span>';
      if (w.n_citations) {
        chips += '<span class="chip ' + v.chip + '">공공·공식 ' + pct(w.official_pct) + '</span>';
        chips += '<span class="chip">상업·블로그 ' + pct(w.commercial_pct) + '</span>';
      }
      h += '<div class="witness-chips">' + chips + '</div>';
      if (w.n_citations) h += gauge(w.bucket_counts, w.n_citations, "gauge-sm");
      h += w.top_domain
        ? '<p class="witness-dom">최다 인용 <strong>' + esc(w.top_domain) + '</strong> ' + w.top_domain_share + '% · 인용 ' + w.n_citations + '건</p>'
        : '<p class="witness-dom">인용 출처가 기록되지 않았습니다.</p>';
    }
    var src = '<a href="' + esc(safeUrl(q.genrank_url)) + '" target="_blank" rel="noopener">GenRank.com 원본 질문·응답 ↗</a>';
    if (w.top1_slug) src += '<a class="witness-entity" href="' + esc(courtEntityUrl(w.top1_slug)) + '" target="_blank" rel="noopener">' + esc(w.top1) + ' GenRank 페이지 ↗</a>';
    h += '<p class="witness-src">' + src + '</p></li>';
    return h;
  }

  function courtEvidenceItems(q) {
    var s = q.summary, b = s.buckets || {}, sh = s.shares || {}, total = s.total_citations || 0;
    var cr = q.cross || {}, cases = cr.cases || [];
    var pub = b.public || 0, off = s.official_share || 0;
    var comm = b.community || 0, commShare = sh.community || 0, remain = total - comm;
    var items = [];
    var srcLink = '<a href="' + esc(safeUrl(q.genrank_url)) + '" target="_blank" rel="noopener">GenRank.com 원본 질문·응답 ↗</a>';
    var body, summ;
    if (cases.length) {
      var c0 = cases[0];
      body = '같은 질문에서 서로 다른 AI가 같은 상업·블로그 도메인을 동시에 인용했습니다 — <strong>' + esc(c0.domain) + '</strong>(' + esc(shortLabel(c0.bucket)) + ') AI <strong>' + c0.n_models + '곳</strong>(' + esc((c0.models || []).join(" · ")) + ') · 인용 ' + c0.count + '건(이 질문 인용의 ' + c0.share + '%).';
      if (cases.length > 1) body += '<br>함께 걸린 도메인: ' + cases.slice(1, 4).map(function (c) { return esc(c.domain) + ' AI ' + c.n_models + '곳(' + c.count + '건)'; }).join(", ") + '.';
      summ = '교차 오염 ' + (cr.n_cases || cases.length) + '건 — ' + c0.domain + ' AI ' + c0.n_models + '곳 동시 인용';
    } else {
      body = '이 질문에서는 2곳 이상 AI가 같은 상업·블로그 도메인을 동시에 인용한 경우가 없었습니다(교차 오염 0건). 대신 다른 증거를 확인하세요.';
      summ = '교차 오염 0건';
    }
    items.push({ key: "cross", no: 1, title: "교차 오염 도메인 폭로", summary: summ, body: body, link: srcLink });
    var cd = {};
    (q.responses || []).forEach(function (r) {
      if (r.status !== "ok") return;
      (r.citations || []).forEach(function (c) { if (c.bucket === "community") cd[c.domain] = (cd[c.domain] || 0) + 1; });
    });
    var topComm = Object.keys(cd).sort(function (a, b2) { return (cd[b2] - cd[a]) || a.localeCompare(b2); }).slice(0, 3).map(function (d) { return d + " " + cd[d] + "건"; }).join(", ");
    body = '블로그·카페·SNS 인용 <strong>' + comm + '건(' + commShare + '%)</strong>을 모두 빼면 <strong>' + remain + '건</strong>만 남습니다. 남는 인용 중 공공·공식은 <strong>' + pub + '건(' + off + '%)</strong>입니다.';
    if (topComm) body += '<br>증발하는 대표 도메인: ' + esc(topComm) + '.';
    items.push({ key: "vanish", no: 2, title: "블로그·카페 증발 시뮬레이션", summary: '블로그·카페 ' + comm + '건(' + commShare + '%) 증발 → ' + remain + '건 생존', body: body, link: srcLink });
    var named = 0, backed = 0;
    (q.responses || []).forEach(function (r) {
      if (r.status !== "ok") return;
      if (!(r.top3 || []).length) return;
      named++;
      if (((r.bucket_counts || {}).public || 0) > 0) backed++;
    });
    if (pub === 0) {
      body = '공공·공식기관 인용이 <strong>0건</strong>입니다! 1순위를 지명한 AI ' + named + '곳 중 공공·공식 자료로 뒷받침된 답변은 <strong>' + backed + '곳</strong>입니다.';
      summ = '공공·공식 인용 0건';
    } else {
      body = '공공·공식기관 인용은 <strong>' + pub + '건(' + off + '%)</strong>뿐입니다. 1순위를 지명한 AI ' + named + '곳이 민 곳 중 공공·공식 인용으로 뒷받침된 답변은 <strong>' + backed + '곳</strong>입니다. 나머지 인용은 상업·블로그 ' + (s.commercial_share || 0) + '%입니다.';
      summ = '공공·공식 ' + pub + '건(' + off + '%) · 1순위 뒷받침 ' + backed + '/' + named + '곳';
    }
    items.push({ key: "zeropub", no: 3, title: "공공·공식 인용 0건 폭로", summary: summ, body: body, link: srcLink });
    return items;
  }
  function courtEvidenceInner(ev) {
    return '<div class="ev-head"><span class="ev-no">증거 ' + ev.no + '</span><h4 class="ev-title">' + esc(ev.title) + '</h4><span class="ev-adopted">증거 채택</span></div>' +
      '<p class="ev-body">' + ev.body + '</p><p class="ev-body ev-src">' + ev.link + '</p>';
  }
  function courtShareText(q, userKey, actualKey) {
    var s = q.summary;
    var u = COURT_USER[userKey] || COURT_USER.guilty;
    var a = COURT_VERDICTS[actualKey];
    var cr = (q.cross && q.cross.cases) || [];
    var ev1 = cr.length ? cr[0].domain + " AI " + cr[0].n_models + "곳 동시 인용" : "교차 오염 0건";
    var split = s.distinct_top1 >= 2 ? "AI 6곳 1순위가 " + s.distinct_top1 + "곳으로 갈림" : "AI 6곳 1순위 한목소리";
    var base = ((DATA && DATA.meta && DATA.meta.site_url) || "").replace(/\/$/, "");
    return "제2026-1220호 판결문: [" + u.word + "] “" + q.text + "” — 인용 " + s.total_citations + "건 중 공공·공식 " + s.official_share + "% 대 상업·블로그 " + s.commercial_share + "%, " + split + ", " + ev1 + ".\n" +
      "실측 판정: " + a.stamp + " — 당신의 판결: " + u.word + " (" + (userKey === actualKey ? "일치" : "다른 판단") + ") · 출처: GenRank.com · 측정 주 " + q.week_start + "\n" +
      "너라면 어떤 판결을 내리겠어요? → " + base + "/";
  }
  function courtAppealText(q) {
    var f = repromptFacts(q);
    var links = verifyLinksFor(q.category_key);
    var openings = [
      "“" + q.text + "”에 대한 추천을 다시 해 주세요.",
      "“" + q.text + "” 추천을 공공·공식 데이터로만 다시 검증해 주세요.",
      "“" + q.text + "” 후보들을 아래 기준으로 나란히 비교해 주세요."
    ];
    return repromptPrompts(openings, f, links)[0].text;
  }

  // ---------- 불러오기(느린 응답 안내 + 오류 카드)
  function courtSlowShow(on) { var el = byId("court-slow"); if (el) el.hidden = !on; }
  function courtErrorHide() { var el = byId("court-error"); if (el) { el.hidden = true; el.innerHTML = ""; } }
  function courtErrorShow(err, slug) {
    var el = byId("court-error"); if (!el) return;
    var week = (DATA && DATA.meta && DATA.meta.week_start) || "";
    var title, body;
    if (err && err.kind === "timeout") {
      title = "사건 기록 응답이 12초 안에 오지 않았습니다 (시간 초과)";
      body = "GenRank.com 스냅샷 파일을 불러오지 못했습니다. 잠시 뒤 [다시 시도]를 누르거나, 저장된 검증 스냅샷(측정 주 " + esc(week) + ")으로 계속 재판할 수 있습니다.";
    } else {
      title = "사건 기록을 불러오지 못했습니다 — 오프라인 또는 네트워크 오류";
      body = "요청이 실패했습니다(" + esc((err && err.message) || "network error") + "). [다시 시도]를 누르거나, 저장된 검증 스냅샷(측정 주 " + esc(week) + ")으로 계속 재판하세요.";
    }
    el.hidden = false;
    el.innerHTML = '<div class="api-error-card" role="alert"><h4>' + title + '</h4><p>' + body + '</p>' +
      '<div class="api-error-actions"><button type="button" class="btn btn-primary btn-sm" data-court-retry="' + esc(slug) + '">다시 시도</button>' +
      '<button type="button" class="btn btn-ghost btn-sm" data-court-snapshot="1">검증된 스냅샷으로 계속 재판</button></div></div>';
  }
  function courtFetchQuestion(slug) {
    if (Q_CACHE[slug]) return Promise.resolve(Q_CACHE[slug]);
    return new Promise(function (resolve, reject) {
      var ctrl = (typeof AbortController !== "undefined") ? new AbortController() : null;
      courtSlowShow(false);
      if (COURT.slowTimer) clearTimeout(COURT.slowTimer);
      COURT.slowTimer = setTimeout(function () { courtSlowShow(true); }, SLOW_NOTICE_MS);
      var kill = setTimeout(function () { if (ctrl) ctrl.abort(); }, COURT_TIMEOUT_MS);
      function done() {
        clearTimeout(kill);
        if (COURT.slowTimer) { clearTimeout(COURT.slowTimer); COURT.slowTimer = null; }
        courtSlowShow(false);
      }
      fetch(ROOT + "assets/q/" + encodeURIComponent(slug) + ".json?v=" + DATA_VER, { cache: "no-store", signal: ctrl ? ctrl.signal : undefined })
        .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
        .then(function (j) { done(); Q_CACHE[slug] = (j && j.responses) || []; resolve(Q_CACHE[slug]); })
        .catch(function (err) { done(); var e = new Error((err && err.message) || "network error"); e.kind = (err && err.name === "AbortError") ? "timeout" : "network"; reject(e); });
    });
  }

  function courtCaseLabel(q) {
    var cat = (DATA.categories[q.category_key] || { name: q.category_key });
    var reg = q.region_slug ? DATA.regions[q.region_slug] : null;
    return (reg ? reg.label_full + " 지역" : "전국") + " · " + cat.name;
  }
  function courtClearTimers() { COURT.timers.forEach(function (t) { clearTimeout(t); }); COURT.timers = []; }

  function renderCourtCase(q) {
    var s = q.summary;
    var cv = courtVerdictKey(s.official_share), cvd = COURT_VERDICTS[cv];
    var def = byId("defendant"); if (!def) return;
    def.setAttribute("data-slug", q.slug);
    var dockCase = byId("dock-case"); if (dockCase) dockCase.textContent = "사건번호 2026-1220 · " + courtCaseLabel(q);
    var ch = byId("dock-charge"); if (ch) ch.innerHTML = "“" + esc(q.text) + "”<span class=\"charge-sub\">— AI 6곳의 추천, 믿고 돈 써도 되는가</span>";
    var stamp = byId("court-stamp");
    if (stamp) {
      stamp.className = "stamp stamp-" + cv;
      stamp.setAttribute("aria-label", "실측 판정: " + cvd.stamp + " — " + cvd.actual);
      stamp.innerHTML = '<span class="stamp-key">실측 판정</span><span class="stamp-word">' + esc(cvd.stamp) + '</span><span class="stamp-sub">' + esc(cvd.actual) + '</span>';
    }
    var facts = def.querySelector(".defendant-facts");
    if (facts) facts.innerHTML = '<div><dt>공공·공식 인용</dt><dd class="num off-num">' + pct(s.official_share) + '</dd></div>' +
      '<div><dt>상업·블로그 인용</dt><dd class="num com-num">' + pct(s.commercial_share) + '</dd></div>' +
      '<div><dt>인용 URL</dt><dd class="num">' + s.total_citations + '건</dd></div>';
    var src = byId("dock-src"); if (src) src.setAttribute("href", q.genrank_url || "#");
    var note = def.querySelector(".court-note");
    if (note) note.textContent = "측정 주 " + q.week_start + " 시작 (KST) · 방법론 v" + q.methodology_version + " · 판정 기준: " + cvd.rule + " = " + cvd.stamp + " · AI 추천 결과는 품질·판매 순위가 아닙니다";

    Array.prototype.forEach.call(document.querySelectorAll(".case-chip"), function (c) {
      c.classList.toggle("is-active", c.getAttribute("data-case-q") === q.slug);
    });
    var sel = byId("case-select"); if (sel && sel.value !== q.slug) sel.value = q.slug;

    var flow = byId("court-flow"); if (flow) { flow.setAttribute("data-step", "0"); flow.setAttribute("data-slug", q.slug); }
    COURT.step = 0; COURT.verdict = null; COURT.actualKey = null; COURT.evidence = {};
    courtClearTimers();
    var idle = byId("court-idle");
    if (idle) { idle.hidden = false; idle.innerHTML = '아직 재판이 열리지 않았습니다 — 위의 <strong>[재판 개정 — AI 6곳 증언 듣기]</strong>를 누르면 ① 증인 심문 → ② 결정적 증거 → ③ 배심원 판결이 10초 안에 이어집니다.'; }
    for (var i = 1; i <= 3; i++) { var p = byId("court-step-" + i); if (p) p.hidden = true; }
    Array.prototype.forEach.call(document.querySelectorAll(".court-step"), function (li) { li.classList.remove("is-current", "is-done"); });

    var ws = courtWitnesses(q);
    var wl = byId("witness-list");
    if (wl) wl.innerHTML = ws.map(function (w) { return courtWitnessCardHTML(w, q); }).join("");
    var named = ws.filter(function (w) { return w.status === "ok" && w.top1; }).length;
    var wsum = byId("witness-summary");
    if (wsum) wsum.textContent = "증언 대조: AI 6곳 중 " + named + "곳이 1순위를 지명 · 1순위가 " + Math.max(1, s.distinct_top1) + "곳으로 갈림 · 인용 " + s.total_citations + "건 중 공공·공식 " + s.official_share + "% 대 상업·블로그 " + s.commercial_share + "%";

    var evs = courtEvidenceItems(q);
    var el = byId("evidence-list");
    if (el) el.innerHTML = evs.map(function (ev) { return '<li class="evidence-card" data-evidence-card="' + esc(ev.key) + '" hidden>' + courtEvidenceInner(ev) + '</li>'; }).join("");
    Array.prototype.forEach.call(document.querySelectorAll(".evidence-btn"), function (b) { b.classList.remove("is-used"); });
    var es = byId("evidence-summary"); if (es) es.textContent = "제출된 증거 0/3";
    var vr = byId("verdict-result"); if (vr) { vr.hidden = true; vr.innerHTML = ""; vr.className = "verdict-result"; }
    var vdoc = byId("verdict-doc"); if (vdoc) vdoc.hidden = true;
    Array.prototype.forEach.call(document.querySelectorAll(".verdict-btn"), function (b) { b.classList.remove("is-picked"); });
    var cvc = byId("verdict-canvas"); if (cvc) cvc.removeAttribute("data-ready");
  }

  function courtSetStep(n) {
    if (!COURT.q || n < 1 || n > 3) return;
    var flow = byId("court-flow"); if (!flow) return;
    flow.setAttribute("data-step", String(n));
    var idle = byId("court-idle"); if (idle) idle.hidden = true;
    for (var i = 1; i <= 3; i++) { var p = byId("court-step-" + i); if (p) p.hidden = (i !== n); }
    Array.prototype.forEach.call(document.querySelectorAll(".court-step"), function (li) {
      var k = Number(li.getAttribute("data-step-ind"));
      li.classList.toggle("is-current", k === n);
      li.classList.toggle("is-done", k < n);
    });
    COURT.step = n;
    if (n === 1) courtRevealWitnesses(true);
  }
  function courtRevealWitnesses(animate) {
    courtClearTimers();
    var cards = document.querySelectorAll("#witness-list .witness-card");
    Array.prototype.forEach.call(cards, function (c, i) {
      c.classList.remove("is-revealed");
      if (!animate) { c.classList.remove("is-pending"); return; }
      c.classList.add("is-pending");
      var t = setTimeout(function () { c.classList.remove("is-pending"); c.classList.add("is-revealed"); }, 230 * i + 40);
      COURT.timers.push(t);
    });
  }

  function courtEnsureLoaded(slug) {
    if (COURT.slug === slug && COURT.q) return Promise.resolve(COURT.q);
    return courtFetchQuestion(slug).then(function (resp) {
      var q = Object.assign({}, DATA.questions[slug], { responses: resp });
      COURT.slug = slug; COURT.q = q; COURT.lastGood = slug;
      courtErrorHide();
      renderCourtCase(q);
      return q;
    });
  }
  function courtLoad(slug, opts) {
    opts = opts || {};
    if (!DATA || !DATA.questions[slug]) return;
    COURT.loadingSlug = slug;
    courtErrorHide();
    var idle = byId("court-idle");
    if (idle) { idle.hidden = false; idle.textContent = "사건 기록을 불러오는 중…"; }
    courtEnsureLoaded(slug).then(function () {
      COURT.loadingSlug = null;
      if (opts.autoStart) courtBeginFlow();
    }).catch(function (err) {
      COURT.loadingSlug = null;
      if (idle) { idle.hidden = true; idle.textContent = ""; }
      courtErrorShow(err, slug);
    });
  }
  function courtFromDesk(slug) {
    if (!byId("court")) return;
    if (!slug || !DATA || !DATA.questions[slug]) return;
    if (COURT.loadingSlug === slug || COURT.slug === slug) return;
    courtLoad(slug);
  }
  function courtSelectCase(slug) {
    if (!DATA || !DATA.questions[slug]) return;
    var meta = DATA.questions[slug];
    state.cat = meta.category_key; state.region = meta.region_slug || "national"; state.q = slug;
    var sc = byId("sel-cat"), sr = byId("sel-region");
    if (sc) sc.value = state.cat; if (sr) sr.value = state.region;
    COURT.loadingSlug = slug; // sync()가 courtFromDesk로 되돌아오지 않게
    sync(true);
    courtLoad(slug);
  }
  function courtBeginFlow() {
    if (!COURT.q) { courtStart(); return; }
    var flow = byId("court-flow");
    if (flow && flow.getAttribute("data-slug") !== COURT.slug) renderCourtCase(COURT.q);
    courtSetStep(1);
    var fl = byId("court-flow");
    if (fl && fl.scrollIntoView) { try { fl.scrollIntoView({ behavior: "smooth", block: "start" }); } catch (e) {} }
  }
  function courtStart() {
    var def = byId("defendant");
    if (!COURT.slug && def) COURT.slug = def.getAttribute("data-slug");
    if (!COURT.slug) return;
    if (COURT.q && COURT.q.slug === COURT.slug) { courtBeginFlow(); return; }
    courtLoad(COURT.slug, { autoStart: true });
  }

  function courtSubmitEvidence(key) {
    if (!COURT.q) return;
    var card = document.querySelector('#evidence-list [data-evidence-card="' + key + '"]');
    if (!card) return;
    COURT.evidence[key] = true;
    card.hidden = false;
    card.classList.remove("is-slam"); void card.offsetWidth; card.classList.add("is-slam");
    var btn = document.querySelector('.evidence-btn[data-evidence="' + key + '"]');
    if (btn) btn.classList.add("is-used");
    var n = Object.keys(COURT.evidence).length;
    var s = byId("evidence-summary");
    if (s) s.textContent = n >= 3 ? "3/3 — 모든 증거가 채택되었습니다. 이제 배심원 판결을 내려 주세요." : "제출된 증거 " + n + "/3 — 나머지 증거 버튼도 눌러 보세요.";
  }

  function courtVerdictPick(userKey) {
    if (!COURT.q || !COURT_USER[userKey]) return;
    COURT.verdict = userKey;
    Array.prototype.forEach.call(document.querySelectorAll(".verdict-btn"), function (b) {
      b.classList.toggle("is-picked", b.getAttribute("data-verdict") === userKey);
    });
    var q = COURT.q, s = q.summary;
    var actualKey = courtVerdictKey(s.official_share);
    COURT.actualKey = actualKey;
    var u = COURT_USER[userKey], a = COURT_VERDICTS[actualKey];
    var cls, tag, title, detail;
    if (userKey === actualKey) {
      cls = "is-match"; tag = "실측과 일치"; title = "판정 일치 — 실측 판정과 같은 결론입니다";
      detail = "당신은 " + u.word + ", GenRank.com 실측도 " + a.stamp + "입니다. (" + a.rule + ")";
    } else if (userKey === "guilty" && actualKey === "hold") {
      cls = "is-partial"; tag = "실측은 집행유예"; title = "엄격한 유죄 — 실측은 집행유예입니다";
      detail = "공공·공식 " + s.official_share + "%로 " + a.rule + "에 해당해 실측 판정은 " + a.stamp + "(" + a.actual + ")입니다.";
    } else if (actualKey === "guilty") {
      if (userKey === "hold") {
        cls = "is-partial"; tag = "실측은 유죄"; title = "신중한 보류 — 실측 판정은 유죄입니다";
        detail = "공공·공식 " + s.official_share + "%는 " + a.rule + "라 실측 판정은 " + a.stamp + "(" + a.actual + ")입니다.";
      } else {
        cls = "is-against"; tag = "실측과 반대"; title = "실측과 반대 — 실측 판정은 유죄입니다";
        detail = "공공·공식 " + s.official_share + "% 대 상업·블로그 " + s.commercial_share + "% (" + a.rule + ")라 실측 판정은 " + a.stamp + "입니다.";
      }
    } else if (actualKey === "hold") {
      cls = "is-partial"; tag = "실측은 집행유예"; title = "관대한 무죄 — 실측은 집행유예입니다";
      detail = "공공·공식 " + s.official_share + "%는 " + a.rule + "라 실측 판정은 " + a.stamp + "(" + a.actual + ")입니다.";
    } else {
      if (userKey === "guilty") {
        cls = "is-against"; tag = "실측과 반대"; title = "실측과 반대 — 실측 판정은 무죄입니다";
        detail = "공공·공식 " + s.official_share + "%로 " + a.rule + "에 해당해 실측 판정은 " + a.stamp + "(" + a.actual + ")입니다.";
      } else {
        cls = "is-partial"; tag = "실측은 무죄"; title = "신중한 보류 — 실측 판정은 무죄입니다";
        detail = "공공·공식 " + s.official_share + "%로 " + a.rule + "에 해당해 실측 판정은 " + a.stamp + "(" + a.actual + ")입니다.";
      }
    }
    var vr = byId("verdict-result");
    if (vr) {
      vr.hidden = false;
      vr.className = "verdict-result " + cls;
      vr.innerHTML = '<div class="stamp stamp-' + userKey + ' stamp-slam"><span class="stamp-key">배심원 판결</span><span class="stamp-word">' + esc(u.word) + '</span><span class="stamp-sub">' + esc(u.sub) + '</span></div>' +
        '<div class="vr-text"><h4>' + esc(title) + '<span class="vr-match-tag">' + esc(tag) + '</span></h4>' +
        '<p>내 판결: <strong>' + esc(u.word) + ' (' + esc(u.sub) + ')</strong> · 실측 판정: <strong>' + esc(a.stamp + " — " + a.actual) + '</strong></p>' +
        '<p>' + esc(detail) + ' 공공·공식 ' + s.official_share + '% 대 상업·블로그 ' + s.commercial_share + '% (인용 ' + s.total_citations + '건).</p>' +
        '<p><a href="' + esc(safeUrl(q.genrank_url)) + '" target="_blank" rel="noopener">GenRank.com 원본 질문·응답에서 이 수치 보기 ↗</a> · <a href="q/' + esc(q.slug) + '/index.html">이 사건 단독 판결문 보기</a></p></div>';
    }
    var st = byId("court-stamp");
    if (st) { st.classList.remove("stamp-slam"); void st.offsetWidth; st.classList.add("stamp-slam"); }
    var doc = byId("verdict-doc"); if (doc) doc.hidden = false;
    drawVerdictDoc();
    var line = byId("vd-share-line");
    if (line) line.textContent = "공유 문구: " + courtShareText(q, userKey, actualKey);
    var rec = courtSaveRecord(q, userKey, actualKey, cls.replace("is-", ""));
    refreshVerdictRecord();
    return rec;
  }

  // ---------- 판결문 PNG (Canvas 1080×1350 / 1080×1920)
  function canvasWrapText(ctx, text, font, maxW) {
    ctx.font = font;
    var lines = [], cur = "";
    for (var i = 0; i < text.length; i++) {
      var ch = text[i];
      if (ch === "\n") { lines.push(cur); cur = ""; continue; }
      var trial = cur + ch;
      if (ctx.measureText(trial).width > maxW && cur) { lines.push(cur); cur = ch; } else cur = trial;
    }
    if (cur) lines.push(cur);
    return lines;
  }
  function canvasRoundRect(ctx, x, y, w, h, r) {
    r = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + r, y); ctx.lineTo(x + w - r, y); ctx.quadraticCurveTo(x + w, y, x + w, y + r);
    ctx.lineTo(x + w, y + h - r); ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
    ctx.lineTo(x + r, y + h); ctx.quadraticCurveTo(x, y + h, x, y + h - r);
    ctx.lineTo(x, y + r); ctx.quadraticCurveTo(x, y, x + r, y); ctx.closePath();
  }
  function canvasStampBox(ctx, x, y, size, label, word, sub, key) {
    var col = { guilty: "#E5352E", hold: "#B45309", innocent: "#059669" }[key] || "#191F28";
    var bg = { guilty: "#FFF3F2", hold: "#FFF8E8", innocent: "#EEFCF6" }[key] || "#F2F4F6";
    ctx.save();
    ctx.translate(x + size / 2, y + size / 2);
    ctx.rotate(-6 * Math.PI / 180);
    canvasRoundRect(ctx, -size / 2, -size / 2, size, size, size * 0.14);
    ctx.fillStyle = bg; ctx.fill();
    ctx.lineWidth = Math.max(4, size * 0.034); ctx.strokeStyle = col; ctx.stroke();
    canvasRoundRect(ctx, -size / 2 + 10, -size / 2 + 10, size - 20, size - 20, size * 0.1);
    ctx.lineWidth = Math.max(2, size * 0.014); ctx.strokeStyle = col; ctx.stroke();
    ctx.fillStyle = col; ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.font = "800 " + Math.round(size * 0.095) + "px " + CC_FONT;
    ctx.fillText(label, 0, -size * 0.27);
    ctx.font = "800 " + Math.round(size * 0.3) + "px " + CC_FONT;
    ctx.fillText(word, 0, 0);
    ctx.font = "700 " + Math.round(size * 0.085) + "px " + CC_FONT;
    ctx.fillText(sub, 0, size * 0.27);
    ctx.restore();
  }
  function drawVerdictDoc() {
    var cv = byId("verdict-canvas"); if (!cv || !COURT.q || !COURT.verdict) return;
    var q = COURT.q, s = q.summary;
    var fmt = COURT.fmt === "story" ? "story" : "feed";
    var W = 1080, H = fmt === "story" ? 1920 : 1350;
    if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; }
    var ctx = cv.getContext("2d");
    ctx.clearRect(0, 0, W, H);
    var CARD = "#FFFFFF", INK = "#191F28", INK2 = "#4E5968", INK3 = "#6B7684", LINE = "#E5E8EB", BLUE = "#3182F6", RED = "#E5352E", GREEN = "#059669";
    ctx.fillStyle = "#F4F6F8"; ctx.fillRect(0, 0, W, H);
    var M = fmt === "story" ? 64 : 48;
    canvasRoundRect(ctx, M, M, W - M * 2, H - M * 2, 44); ctx.fillStyle = CARD; ctx.fill(); ctx.lineWidth = 2; ctx.strokeStyle = LINE; ctx.stroke();
    var pad = fmt === "story" ? 86 : 76;
    var x0 = M + pad, x1 = W - M - pad, cw = x1 - x0;
    var k = fmt === "story" ? 1.24 : 1;
    var y = M + (fmt === "story" ? 104 : 66);
    ctx.textBaseline = "middle";

    // 브랜드 행
    canvasRoundRect(ctx, x0, y, 48, 48, 12); ctx.fillStyle = INK; ctx.fill();
    ctx.fillStyle = "#fff"; ctx.textAlign = "center"; ctx.font = "800 " + Math.round(24 * k) + "px " + CC_FONT; ctx.fillText("법", x0 + 24, y + 26);
    ctx.textAlign = "left"; ctx.fillStyle = INK; ctx.font = "800 " + Math.round(28 * k) + "px " + CC_FONT; ctx.fillText("AI 추천 법정", x0 + 62, y + 25);
    ctx.textAlign = "right"; ctx.fillStyle = INK3; ctx.font = "600 " + Math.round(20 * k) + "px " + CC_FONT; ctx.fillText("GenRank.com 실측 · 측정 주 " + (q.week_start || ""), x1, y + 25);
    y += Math.round(84 * k);

    ctx.textAlign = "left"; ctx.fillStyle = BLUE; ctx.font = "800 " + Math.round(22 * k) + "px " + CC_FONT;
    ctx.fillText("사건 판결문 · 제2026-1220호", x0, y + 12);
    y += Math.round(44 * k);

    ctx.fillStyle = INK; ctx.font = "800 " + Math.round(52 * k) + "px " + CC_FONT; ctx.textBaseline = "top";
    var qfont = "800 " + Math.round(52 * k) + "px " + CC_FONT;
    canvasWrapText(ctx, "“" + q.text + "”", qfont, cw).slice(0, 3).forEach(function (ln) { ctx.fillText(ln, x0, y); y += Math.round(64 * k); });
    y += Math.round(6 * k);

    ctx.fillStyle = INK3; ctx.font = "600 " + Math.round(20 * k) + "px " + CC_FONT;
    var defLine = "피고인 · AI 추천 6곳 — " + ((DATA && DATA.meta && DATA.meta.models) || []).map(function (m) { return m.ko; }).join(" · ");
    canvasWrapText(ctx, defLine, "600 " + Math.round(20 * k) + "px " + CC_FONT, cw).slice(0, 3).forEach(function (ln) { ctx.fillText(ln, x0, y); y += Math.round(28 * k); });
    y += Math.round(12 * k);

    // 도장 + 요약
    var user = COURT_USER[COURT.verdict] || COURT_USER.guilty;
    var actualKey = COURT.actualKey || courtVerdictKey(s.official_share);
    var act = COURT_VERDICTS[actualKey];
    var stampSize = Math.round(192 * k);
    canvasStampBox(ctx, x0 + 14, y + 4, stampSize, "배심원 판결", user.word, user.sub, COURT.verdict);
    var tx = x0 + stampSize + 58;
    ctx.textAlign = "left"; ctx.textBaseline = "top";
    ctx.fillStyle = INK3; ctx.font = "700 " + Math.round(20 * k) + "px " + CC_FONT; ctx.fillText("배심원 판결", tx, y + 6);
    ctx.fillStyle = INK; ctx.font = "800 " + Math.round(42 * k) + "px " + CC_FONT; ctx.fillText(user.word + " · " + user.sub, tx, y + 34);
    ctx.fillStyle = INK2; ctx.font = "700 " + Math.round(23 * k) + "px " + CC_FONT;
    ctx.fillText("실측 판정: " + act.stamp + " (" + act.actual + ") — " + (COURT.verdict === actualKey ? "일치" : "다른 판단"), tx, y + 98);
    ctx.fillStyle = INK3; ctx.font = "600 " + Math.round(20 * k) + "px " + CC_FONT;
    ctx.fillText("공공·공식 " + s.official_share + "% 대 상업·블로그 " + s.commercial_share + "%", tx, y + 134);
    y += stampSize + Math.round(26 * k);

    // 수치 3종
    var cols = [
      { v: pct(s.official_share), l: "공공·공식 인용", c: GREEN },
      { v: pct(s.commercial_share), l: "상업·블로그 인용", c: RED },
      { v: s.total_citations + "건", l: "AI 6곳 인용 URL", c: INK }
    ];
    var colW = cw / 3;
    cols.forEach(function (c, i) {
      ctx.fillStyle = INK3; ctx.font = "700 " + Math.round(19 * k) + "px " + CC_FONT; ctx.fillText(c.l, x0 + colW * i, y);
      ctx.fillStyle = c.c; ctx.font = "800 " + Math.round(52 * k) + "px " + CC_FONT; ctx.fillText(c.v, x0 + colW * i, y + Math.round(26 * k));
    });
    y += Math.round(96 * k);

    // 게이지
    var bx = x0, bw = cw, bh = Math.round(18 * k), gap = 4;
    canvasRoundRect(ctx, bx, y, bw, bh, bh / 2); ctx.fillStyle = LINE; ctx.fill();
    var bcol = { public: "#00B478", media: "#00A5C8", community: "#F04452", platform: "#3182F6", own: "#FFB020", other: "#C9D1DA" };
    var items = BUCKET_ORDER.filter(function (b) { return (s.buckets[b] || 0) > 0; });
    if (s.total_citations && items.length) {
      var usable = bw - gap * (items.length - 1), cx = bx;
      items.forEach(function (b, i) {
        var w = i === items.length - 1 ? bx + bw - cx : Math.max(2, Math.round(usable * (s.buckets[b] || 0) / s.total_citations));
        canvasRoundRect(ctx, cx, y, w, bh, Math.min(bh / 2, w / 2)); ctx.fillStyle = bcol[b] || "#C9D1DA"; ctx.fill();
        cx += w + gap;
      });
    }
    y += bh + Math.round(24 * k);

    // 결정적 증거
    ctx.fillStyle = BLUE; ctx.font = "800 " + Math.round(20 * k) + "px " + CC_FONT; ctx.fillText("결정적 증거", x0, y);
    y += Math.round(34 * k);
    courtEvidenceItems(q).forEach(function (ev) {
      ctx.fillStyle = RED; ctx.font = "800 " + Math.round(21 * k) + "px " + CC_FONT; ctx.fillText("증거 " + ev.no, x0, y);
      ctx.fillStyle = INK; ctx.font = "700 " + Math.round(21 * k) + "px " + CC_FONT;
      canvasWrapText(ctx, ev.summary, "700 " + Math.round(21 * k) + "px " + CC_FONT, cw - 84).slice(0, 2).forEach(function (ln) { ctx.fillText(ln, x0 + 84, y); y += Math.round(30 * k); });
      y += Math.round(6 * k);
    });

    // 증인 6곳의 1순위 (한 줄씩)
    ctx.fillStyle = BLUE; ctx.font = "800 " + Math.round(20 * k) + "px " + CC_FONT; ctx.fillText("증인 6곳의 1순위 — 말이 제각각인가?", x0, y);
    y += Math.round(32 * k);
    courtWitnesses(q).forEach(function (w) {
      ctx.fillStyle = INK3; ctx.font = "700 " + Math.round(19 * k) + "px " + CC_FONT;
      var nm = w.ko + " — ";
      ctx.fillText(nm, x0, y);
      var off = ctx.measureText(nm).width;
      ctx.fillStyle = w.top1 ? INK : INK3; ctx.font = (w.top1 ? "700 " : "600 ") + Math.round(19 * k) + "px " + CC_FONT;
      var val = w.top1 || ("업체명 없음" + (w.status === "ok" && w.n_citations ? " (공공·공식 " + (w.official_pct || 0) + "%)" : ""));
      while (ctx.measureText(val).width > cw - off && val.length > 2) val = val.slice(0, -1);
      ctx.fillText(val, x0 + off, y);
      y += Math.round(30 * k);
    });

    // 푸터 (글자 크기는 비율과 무관하게 고정 — 카드 밖으로 넘치지 않게)
    var fy = H - M - (fmt === "story" ? 138 : 108);
    ctx.strokeStyle = LINE; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(x0, fy); ctx.lineTo(x1, fy); ctx.stroke();
    ctx.fillStyle = INK; ctx.font = "800 22px " + CC_FONT;
    ctx.fillText("너라면 어떤 판결? → AI 추천 법정 · victory6451.github.io/genrank-factcheck", x0, fy + 26);
    ctx.fillStyle = INK3; ctx.font = "600 18px " + CC_FONT;
    ctx.fillText("출처: GenRank.com · 측정 주 " + (q.week_start || "") + " · AI 추천 결과는 품질·판매 순위가 아닙니다", x0, fy + 60);
    cv.setAttribute("data-ready", "1");
    cv.setAttribute("data-format", fmt);
  }
  function downloadVerdictDoc() {
    var cv = byId("verdict-canvas"); if (!cv || !COURT.verdict) return;
    var name = "genrank-verdict-" + (COURT.slug || "case") + "-" + (COURT.fmt === "story" ? "9x16" : "4x5") + ".png";
    function save(blob) {
      if (!blob) { toast("판결문 PNG를 만들지 못했습니다."); return; }
      var a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name;
      document.body.appendChild(a); a.click();
      setTimeout(function () { URL.revokeObjectURL(a.href); if (a.parentNode) a.parentNode.removeChild(a); }, 600);
      toast("판결문 PNG(" + (COURT.fmt === "story" ? "1080×1920" : "1080×1350") + ")를 저장했습니다: " + name);
    }
    if (cv.toBlob) cv.toBlob(save, "image/png"); else save(null);
  }

  // ---------- 내 판결 기록장 (localStorage — 이 브라우저에만)
  function loadVerdicts() {
    try { var raw = localStorage.getItem(STORE_VERDICTS); var arr = raw ? JSON.parse(raw) : []; return Array.isArray(arr) ? arr : []; } catch (e) { return []; }
  }
  function saveVerdicts(list) { try { localStorage.setItem(STORE_VERDICTS, JSON.stringify(list)); } catch (e) { /* 저장 불가(시크릿 모드 등) */ } }
  function courtSaveRecord(q, userKey, actualKey, matchKey) {
    var s = q.summary;
    var rec = { slug: q.slug, text: q.text, category_key: q.category_key, region_slug: q.region_slug || null,
      week_start: q.week_start, ts: new Date().toISOString(), user: userKey, actual: actualKey, match: matchKey,
      official_share: s.official_share, commercial_share: s.commercial_share, total_citations: s.total_citations, top_domain: s.top_domain || null };
    var list = loadVerdicts().filter(function (x) { return x.slug !== q.slug; });
    list.unshift(rec);
    saveVerdicts(list.slice(0, 200));
    return rec;
  }
  function courtRecordText(list) {
    var lines = ["[AI 추천 법정] 내 판결 기록장 — " + list.length + "건 (이 브라우저에만 저장됨 · 출처: GenRank.com 실측)"];
    list.forEach(function (it, i) {
      var u = COURT_USER[it.user] || { word: it.user }, a = COURT_VERDICTS[it.actual] || { stamp: it.actual };
      var mt = { match: "일치", partial: "부분 일치", against: "반대" }[it.match] || it.match;
      lines.push((i + 1) + ". “" + it.text + "” — 내 판결 " + u.word + " · 실측 " + a.stamp + "(" + mt + ") · 공공·공식 " + it.official_share + "% 대 상업·블로그 " + it.commercial_share + "% (인용 " + it.total_citations + "건, 측정 주 " + it.week_start + ")");
      lines.push("   " + ((DATA && DATA.meta && DATA.meta.site_url) || "") + "/q/" + it.slug + "/index.html");
    });
    lines.push("다음 측정 주: " + ((DATA && DATA.meta && DATA.meta.next_week_start) || "") + " (일) 00:00 KST — 같은 사건을 다시 재판(재심)해 변화를 확인해 보세요.");
    lines.push("AI 추천 결과는 품질·판매 순위가 아닙니다.");
    return lines.join("\n");
  }
  function refreshVerdictRecord() {
    var cntEl = byId("vr-count"); if (!cntEl) return;
    var list = loadVerdicts();
    cntEl.textContent = list.length + "건";
    var matchN = list.filter(function (x) { return x.match === "match"; }).length;
    var guiltyN = list.filter(function (x) { return x.user === "guilty"; }).length;
    var stats = byId("vr-stats");
    if (stats) stats.innerHTML =
      '<div class="vr-stat"><b class="num">' + list.length + '</b><span>내가 판결한 사건</span></div>' +
      '<div class="vr-stat"><b class="num">' + (list.length ? Math.round(matchN / list.length * 100) + '%' : '0%') + '</b><span>내 판결의 실측 일치율 (' + matchN + '/' + list.length + ')</span></div>' +
      '<div class="vr-stat"><b class="num">' + (list.length ? guiltyN + '건' : '—') + '</b><span>내가 내린 유죄 판결</span></div>';
    var ul = byId("vr-list");
    if (ul) {
      if (!list.length) {
        ul.innerHTML = '<li class="empty-state"><p class="empty-title">아직 내린 판결이 없습니다</p><p class="empty-body">위에서 재판을 열어 AI 6곳의 증언과 증거를 듣고, 유죄·보류·무죄 중 하나로 판결해 보세요. 판결은 이 브라우저에만 저장됩니다.</p><div class="empty-actions"><button type="button" class="btn btn-primary btn-sm" data-court-jump="court">재판 개정하러 가기</button></div></li>';
      } else {
        ul.innerHTML = list.map(function (it) {
          var u = COURT_USER[it.user] || { word: it.user }, a = COURT_VERDICTS[it.actual] || { stamp: it.actual };
          var mt = { match: "실측 일치", partial: "부분 일치", against: "실측과 반대" }[it.match] || it.match;
          var chip = it.user === "guilty" ? "chip-bad" : it.user === "hold" ? "chip-warn" : "chip-good";
          return '<li class="vr-item"><div class="vr-item-main"><p class="vr-item-q"><a href="q/' + esc(it.slug) + '/index.html">“' + esc(it.text) + '”</a></p>' +
            '<p class="vr-item-meta">내 판결 ' + esc(u.word) + ' · 실측 ' + esc(a.stamp) + ' · ' + esc(mt) + ' · 공공·공식 ' + it.official_share + '% 대 상업·블로그 ' + it.commercial_share + '% (인용 ' + it.total_citations + '건) · 측정 주 ' + esc(it.week_start) + ' · ' + esc(fmtDateTime(it.ts)) +
            ' · <button type="button" class="vr-replay" data-court-replay="' + esc(it.slug) + '">다시 재판</button></p></div>' +
            '<div class="vr-item-badges"><span class="chip ' + chip + '">내 판결 ' + esc(u.word) + '</span><span class="chip">실측 ' + esc(a.stamp) + '</span></div></li>';
        }).join("");
      }
    }
    if (COURT.updateCalendar) COURT.updateCalendar();
  }

  function bindCourtEvents() {
    document.addEventListener("click", function (ev) {
      var t = ev.target; if (!t || !t.closest) return;
      var chip = t.closest(".case-chip");
      if (chip) { ev.preventDefault(); courtSelectCase(chip.getAttribute("data-case-q")); return; }
      if (t.closest("#court-start")) { ev.preventDefault(); courtStart(); return; }
      var step = t.closest(".court-step");
      if (step) {
        var flow = byId("court-flow");
        var n = Number(step.getAttribute("data-step-ind"));
        if (flow && flow.getAttribute("data-step") !== "0" && n >= 1 && n <= 3) courtSetStep(n);
        return;
      }
      if (t.closest("#court-to-evidence")) { ev.preventDefault(); courtSetStep(2); return; }
      if (t.closest("#court-to-verdict")) { ev.preventDefault(); courtSetStep(3); return; }
      var eb = t.closest(".evidence-btn[data-evidence]");
      if (eb) { ev.preventDefault(); courtSubmitEvidence(eb.getAttribute("data-evidence")); return; }
      var vb = t.closest(".verdict-btn[data-verdict]");
      if (vb) { ev.preventDefault(); courtVerdictPick(vb.getAttribute("data-verdict")); return; }
      var fb = t.closest(".fmt-btn[data-fmt]");
      if (fb) {
        ev.preventDefault(); COURT.fmt = fb.getAttribute("data-fmt");
        Array.prototype.forEach.call(document.querySelectorAll(".fmt-btn"), function (b) { b.classList.toggle("is-active", b === fb); });
        drawVerdictDoc(); return;
      }
      if (t.closest("#vd-download")) { ev.preventDefault(); downloadVerdictDoc(); return; }
      if (t.closest("#vd-copy")) {
        ev.preventDefault();
        if (COURT.q && COURT.verdict) copyText(courtShareText(COURT.q, COURT.verdict, COURT.actualKey || courtVerdictKey(COURT.q.summary.official_share)), "공유 문구를 복사했습니다. 인스타·카톡·단톡방에 붙여 넣어 보세요.");
        return;
      }
      if (t.closest("#vd-appeal")) {
        ev.preventDefault();
        if (COURT.q) copyText(courtAppealText(COURT.q), "항소장(반박 재질문)을 복사했습니다. 원본 AI(ChatGPT·Gemini·네이버 AI)에 그대로 붙여 넣어 보세요.");
        return;
      }
      if (t.closest("#vd-again")) {
        ev.preventDefault();
        var sel = byId("case-select"); if (sel) { try { sel.focus({ preventScroll: true }); } catch (e) {} }
        var c0 = byId("court"); if (c0 && c0.scrollIntoView) { try { c0.scrollIntoView({ behavior: "smooth", block: "start" }); } catch (e) {} }
        toast("위의 사건 칩이나 드롭다운에서 다른 사건을 고르세요.");
        return;
      }
      var retry = t.closest("[data-court-retry]");
      if (retry) { ev.preventDefault(); courtLoad(retry.getAttribute("data-court-retry"), { autoStart: false }); return; }
      if (t.closest("[data-court-snapshot]")) {
        ev.preventDefault();
        var fbSlug = (COURT.lastGood && DATA.questions[COURT.lastGood]) ? COURT.lastGood : "health-dental-best-wisdom-tooth";
        toast("저장된 검증 스냅샷(측정 주 " + ((DATA && DATA.meta && DATA.meta.week_start) || "") + ")으로 계속 재판합니다.");
        var fbm = DATA.questions[fbSlug];
        COURT.slug = null; COURT.q = null;
        state.cat = fbm.category_key; state.region = fbm.region_slug || "national"; state.q = fbSlug;
        COURT.loadingSlug = fbSlug;
        var sc = byId("sel-cat"), sr = byId("sel-region");
        if (sc) sc.value = state.cat; if (sr) sr.value = state.region;
        sync(true);
        courtLoad(fbSlug);
        return;
      }
      var jump = t.closest("[data-court-jump]");
      if (jump) {
        ev.preventDefault();
        var cj = byId(jump.getAttribute("data-court-jump") || "court");
        if (cj && cj.scrollIntoView) { try { cj.scrollIntoView({ behavior: "smooth", block: "start" }); } catch (e) {} }
        return;
      }
      var rp = t.closest("[data-court-replay]");
      if (rp) {
        ev.preventDefault();
        courtSelectCase(rp.getAttribute("data-court-replay"));
        var c2 = byId("court"); if (c2 && c2.scrollIntoView) { try { c2.scrollIntoView({ behavior: "smooth", block: "start" }); } catch (e) {} }
        return;
      }
    });
    var sel = byId("case-select");
    if (sel) sel.addEventListener("change", function () { if (sel.value) courtSelectCase(sel.value); });
    var vt = byId("vr-text"); if (vt) vt.addEventListener("click", function () { copyText(courtRecordText(loadVerdicts()), "내 판결 기록을 텍스트로 복사했습니다."); });
    var vj = byId("vr-json"); if (vj) vj.addEventListener("click", function () {
      var payload = { exported_at: new Date().toISOString(), service: "AI 추천 법정 (GenRank.com 스냅샷)", snapshot_week_start: (DATA && DATA.meta && DATA.meta.week_start) || null, items: loadVerdicts() };
      var blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
      var a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "genrank-verdicts-" + ((DATA && DATA.meta && DATA.meta.week_start) || "export") + ".json";
      document.body.appendChild(a); a.click();
      setTimeout(function () { URL.revokeObjectURL(a.href); if (a.parentNode) a.parentNode.removeChild(a); }, 600);
      toast("내 판결 기록 " + loadVerdicts().length + "건을 JSON 파일로 내보냈습니다.");
    });
    var vcal = byId("vr-cal");
    if (vcal) {
      COURT.updateCalendar = function () {
        if (!DATA || !DATA.meta) return;
        var next = DATA.meta.next_week_start || "";
        var list = loadVerdicts();
        var dt = String(next).replace(/-/g, "");
        var title = "AI 추천 법정 재심" + (list.length ? " (" + list.length + "개 사건)" : "");
        var lines = list.map(function (it) {
          return "· " + it.text + " — 내 판결 " + (COURT_USER[it.user] || {}).word + " / 실측 " + (COURT_VERDICTS[it.actual] || {}).stamp + " (" + it.week_start + ")";
        });
        lines.push("새 측정 주(" + next + " 00:00 KST)가 시작되면 같은 사건을 다시 재판(재심)해 변화를 확인하세요.");
        lines.push((DATA.meta.site_url || "") + "/");
        vcal.href = "https://calendar.google.com/calendar/render?action=TEMPLATE&text=" + encodeURIComponent(title) + "&dates=" + dt + "T000000Z/" + dt + "T003000Z&details=" + encodeURIComponent(lines.join("\n"));
      };
    }
  }
  function initCourt() {
    if (!byId("court")) return;
    var def = byId("defendant");
    COURT.slug = def ? def.getAttribute("data-slug") : null;
    bindCourtEvents();
    refreshVerdictRecord();
    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(function () { if (COURT.verdict) drawVerdictDoc(); });
    }
    // 기본 사건 응답 원문을 조용히 미리 불러 둔다(첫 [재판 개정]이 빨라지도록). 실패해도 조용히 둔다.
    if (COURT.slug) courtFetchQuestion(COURT.slug).catch(function () {});
  }


  function initHome() {
    var body = byId("report-body");
    if (!body) return;
    var selCat = byId("sel-cat"), selRegion = byId("sel-region"), selQ = byId("sel-q");
    if (!selCat || !selRegion || !selQ) return;

    ensureData().then(function () {
      state.cat = selCat.value || Object.keys(DATA.categories)[0];
      state.region = selRegion.value || "national";
      state.q = selQ.value || "";
      var hash = (window.location.hash || "").replace(/^#/, "").split("&").reduce(function (acc, kv) {
        var p = kv.split("="); if (p[0]) acc[p[0]] = decodeURIComponent(p[1] || ""); return acc;
      }, {});
      if (hash.cat && DATA.categories[hash.cat]) state.cat = hash.cat;
      if (hash.region && (hash.region === "national" || DATA.regions[hash.region])) state.region = hash.region;
      if (hash.q && DATA.questions[hash.q]) state.q = hash.q;
      if (state.cat !== selCat.value) selCat.value = state.cat;
      if (state.region !== selRegion.value) selRegion.value = state.region;

      selCat.addEventListener("change", function () { state.cat = selCat.value; state.q = ""; sync(true); });
      selRegion.addEventListener("change", function () { state.region = selRegion.value; state.q = ""; sync(true); });
      selQ.addEventListener("change", function () { state.q = selQ.value; sync(true); });

      // 시나리오 칩(여는 순간 바로 쓰기)
      Array.prototype.forEach.call(document.querySelectorAll(".scenario-chip"), function (chip) {
        chip.addEventListener("click", function () {
          var c = chip.getAttribute("data-cat"), r = chip.getAttribute("data-region"), q = chip.getAttribute("data-q");
          if (c && DATA.categories[c]) state.cat = c;
          if (r) state.region = r;
          state.q = q || "";
          selCat.value = state.cat; selRegion.value = state.region;
          sync(true);
          var desk = byId("desk");
          if (desk && desk.scrollIntoView) { try { desk.scrollIntoView({ behavior: "smooth", block: "start" }); } catch (e) {} }
        });
      });

      // 감별함 버튼
      var bj = byId("gamham-export-json"); if (bj) bj.addEventListener("click", exportGamhamJson);
      var bt = byId("gamham-export-txt"); if (bt) bt.addEventListener("click", function () {
        copyText(gamhamText(loadGamham()), "내 감별함을 텍스트로 복사했습니다.");
      });

      // 실시간 재조회 패널
      loadKeyFromSession();
      var keyInput = byId("live-key");
      if (keyInput) {
        keyInput.value = keyMem;
        keyInput.addEventListener("input", function () { setApiKey(keyInput.value.trim()); });
      }
      var forget = byId("live-forget");
      if (forget) forget.addEventListener("click", function () {
        if (keyInput) keyInput.value = "";
        setApiKey("");
        setLiveStatus("", "이 탭에 보관한 API 키를 지웠습니다. (sessionStorage 비움)");
      });
      //([data-live]·[data-audit-example] 버튼은 bindGlobalClicks의 위임 클릭으로 처리)

      // 감별함 렌더
      refreshGamham();
      // 복붙 즉시 감별기 · 새 측정 주 배너 · 반박 효과 시뮬레이터 · 체크카드
      initAudit();
      checkWeekBanner();
      initSimulator();

      // 첫 렌더는 해시 상태가 기본값과 다를 때만 (같으면 서버가 그린 정적 HTML을 그대로 둔다)
      var isDefault = (state.cat === "services-health-dental" && state.region === "national" && state.q === "health-dental-best-wisdom-tooth");
      sync(!isDefault);
      initCheckCard();
      if (hash.live === "1" && state.q) {
        setTimeout(function () { runLive("question"); if (keyInput) { try { keyInput.focus({ preventScroll: true }); } catch (e) {} } }, 80);
      }
    }).catch(function () {
      var hint = byId("desk-hint");
      if (hint) hint.textContent = "데이터 파일을 불러오지 못해 기본 리포트를 그대로 보여 주고 있습니다. 분야·질문별 리포트는 각 단독 페이지에서 볼 수 있습니다.";
    });
  }

  function initStaticPage() {
    // 질문 단독 리포트 등: 액션 바의 저장·복사 버튼은 누를 때만 데이터를 불러와 동작한다.
    // (감별함 목록과 실시간 API v2 재조회 패널은 첫 화면에 있다)
  }

  function init() {
    bindActionBar();
    bindGlobalClicks();
    loadKeyFromSession();
    initCourt();
    if (byId("report-body") && byId("sel-cat")) initHome();
    else { initStaticPage(); initCheckCard(); }
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
