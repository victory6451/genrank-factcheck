/* AI 추천 감별기 — 인터랙티브 감별 데스크 · AI 추천 영수증 · 지금 할 행동 · 내 감별함 · 실시간 GenRank API v2 재조회
 *
 * - 정적 스냅샷: assets/site-data.json(경량 인덱스) + assets/q/{slug}.json(질문별 AI 응답·인용)
 * - 실시간 재조회: 브라우저에서 https://www.genrank.com/api/v2 로 직접 fetch()
 *   (/questions/{slug}/results, /categories/{key}/rankings, /models, /methodology, /regions)
 *   API 키는 선택이며 이 탭의 sessionStorage에만 머묾 · 서버 전송 없음.
 *   실패(키 없음 401 · 느린 응답 12초 타임아웃 · 429 · 5xx · 네트워크/CORS)하면 이유를 안내하고 스냅샷으로 폴백.
 */
(function () {
  "use strict";

  var API_BASE = "https://www.genrank.com/api/v2";
  var DATA_VER = "20261222b";
  var STORE_GAMHAM = "genrank_gamham_v1";
  var SESSION_KEY = "genrank_api_key";
  var LIVE_TIMEOUT_MS = 12000;
  var BUCKET_ORDER = ["public", "media", "community", "platform", "own", "other"];
  var DEFAULT_LABELS = {
    public: "공공·공식기관", media: "언론·전문지", community: "커뮤니티·블로그·SNS",
    platform: "상업·중개 플랫폼", own: "자사 공식 홈페이지", other: "기타·미분류"
  };
  var DEFAULT_SHORT = {
    public: "공공·공식", media: "언론·전문지", community: "커뮤니티·블로그",
    platform: "상업·중개", own: "자사 홈페이지", other: "기타"
  };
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
      body.innerHTML = '<div class="panel"><p class="lede">이 지역·분야 조합은 GenRank.com 지역 인덱스에 아직 측정 문항이 없습니다. 전국 지수에는 있습니다: <a href="c/' + esc(state.cat) + '/index.html">' + esc(DATA.categories[state.cat].name) + ' 분야 리포트 보기</a></p></div>';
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
        body.innerHTML = '<div class="panel"><p class="lede">질문 데이터를 불러오지 못했습니다. 잠시 후 다시 시도하거나 <a href="q/' + esc(slug) + '/index.html">이 질문의 단독 리포트</a>를 열어 주세요.</p></div>';
      });
    }
    updateHash();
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
      listEl.innerHTML = '<li class="gamham-empty">아직 담긴 질문이 없습니다. 아래 감별 결과의 <strong>‘내 감별함에 담기’</strong>를 누르면 저장한 질문의 공공·상업 비율과 측정 주가 여기에 쌓입니다.</li>';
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
  function genrankFetch(path, params) {
    var qs = { language: "ko" };
    if (params) Object.keys(params).forEach(function (k) { qs[k] = params[k]; });
    var qstr = Object.keys(qs).map(function (k) { return encodeURIComponent(k) + "=" + encodeURIComponent(qs[k]); }).join("&");
    var url = API_BASE + path + "?" + qstr;
    var headers = { "Accept": "application/json" };
    if (apiKey()) headers["Authorization"] = "Bearer " + apiKey();
    var ctrl = (typeof AbortController !== "undefined") ? new AbortController() : null;
    if (ctrl) activeAbort = ctrl;
    var timer = setTimeout(function () { if (ctrl) ctrl.abort(); }, LIVE_TIMEOUT_MS);
    return fetch(url, { method: "GET", headers: headers, mode: "cors", cache: "no-store", signal: ctrl ? ctrl.signal : undefined })
      .then(function (res) {
        clearTimeout(timer);
        return res.text().then(function (txt) {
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
      slug: slug, text: qq.text || base.text, category_key: catKey, scope: scope,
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
      setLiveStatus("success", '<strong>성공 — GenRank.com API v2에서 방금 받아 다시 분류했습니다.</strong><br>' +
        '측정 주 ' + esc(liveQ.week_start) + ' · 방법론 v' + esc(liveQ.methodology_version) + ' · AI 응답 ' + s.answered_models + '/6곳 · 인용 ' + s.total_citations + '건 · 판정 ' + esc(verdict(s.official_share).label) +
        ' (공공·공식 ' + pct(s.official_share) + ' 대 상업·블로그 ' + pct(s.commercial_share) + ')<br>' +
        '저장된 스냅샷(측정 주 ' + esc(DATA.meta.week_start) + ') 대비 공공·공식 ' + (delta.official >= 0 ? "+" : "") + delta.official + '%p · 인용 ' + (delta.total >= 0 ? "+" : "") + delta.total + '건. 리포트 위에 결과가 반영됐습니다.');
    }).catch(function (err) {
      var g = errorGuidance(err, slug);
      setLiveStatus("error", '<strong>' + g.title + '</strong><br>' + g.body + '<br><span class="live-fallback">→ 안내: 화면은 지금 보이던 스냅샷 리포트를 그대로 유지합니다(데이터 손실 없음).</span>');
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
      setLiveResult('<p class="live-result-title">실시간 분야 순위 — ' + esc(catName) + ' · 측정 주 ' + esc(data.week_start || "—") + ' · 방법론 v' + esc(data.methodology_version || "—") +
        ' · 전체 ' + esc(data.total != null ? data.total : "—") + '개 브랜드</p>' +
        '<div class="table-scroll"><table class="data-table"><thead><tr><th class="r">순위</th><th>브랜드</th><th class="r">점수</th><th class="r">지난주</th></tr></thead><tbody>' + rows + '</tbody></table></div>' +
        '<p class="note">출처: GenRank.com · <a href="https://www.genrank.com/ko-kr/c/' + encodeURIComponent(catKey) + '" target="_blank" rel="noopener">GenRank.com ' + esc(catName) + ' 원본 페이지</a></p>');
      setLiveStatus("success", '<strong>성공 — 분야 순위를 실시간으로 받았습니다.</strong> 기준 스냅샷 측정 주 ' + esc(DATA.meta.week_start) + '.');
    }).catch(function (err) {
      var g = errorGuidance(err, slug);
      setLiveResult("");
      setLiveStatus("error", '<strong>' + g.title + '</strong><br>' + g.body + '<br><span class="live-fallback">→ 안내: 화면은 저장된 스냅샷 기준 순위표를 그대로 유지합니다.</span>');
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
      setLiveResult('<p class="live-result-title">실시간 AI 패널 · 방법론 — 현재 v' + esc(cur.version || "—") + ' (시행 ' + esc(cur.effective_from || "—") + ')</p>' +
        '<div class="table-scroll"><table class="data-table"><thead><tr><th>AI</th><th>제공자</th><th class="r">가중치</th><th>수집</th></tr></thead><tbody>' + rows + '</tbody></table></div>' +
        '<p class="note">다음 방법론: v' + esc(nxt.version || "—") + ' (시행 ' + esc(nxt.effective_from || "—") + ', 예고 ' + esc(nxt.announced || "—") + ') · 저장된 스냅샷은 방법론 v' + esc(DATA.meta.methodology_version) + ' · <a href="https://www.genrank.com/methodology" target="_blank" rel="noopener">GenRank.com 방법론 원문</a></p>');
      setLiveStatus("success", '<strong>성공 — 패널 ' + models.length + '곳과 방법론 v' + esc(cur.version || "—") + '를 실시간으로 확인했습니다.</strong>');
    }).catch(function (err) {
      var g = errorGuidance(err, currentSlug());
      setLiveResult("");
      setLiveStatus("error", '<strong>' + g.title + '</strong><br>' + g.body + '<br><span class="live-fallback">→ 안내: 화면은 저장된 스냅샷의 패널·방법론 v' + esc(DATA.meta.methodology_version) + ' 표기를 유지합니다.</span>');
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
      setLiveResult('<p class="live-result-title">실시간 지역 목록 — 전체 ' + regs.length + '곳 중 이 리포트가 다루는 5개 지역</p>' +
        '<div class="table-scroll"><table class="data-table"><thead><tr><th>지역</th><th>slug</th><th>단위</th><th class="r">측정 업종</th><th class="r">공개 업종</th></tr></thead><tbody>' + rows + '</tbody></table></div>' +
        '<p class="note">출처: GenRank.com · 측정 주 ' + esc(DATA.meta.week_start) + ' 스냅샷 · <a href="https://www.genrank.com/ko-kr" target="_blank" rel="noopener">GenRank.com 지역 인덱스</a></p>');
      setLiveStatus("success", '<strong>성공 — 지역 ' + regs.length + '곳 중 다루는 5개 지역을 실시간으로 확인했습니다.</strong>');
    }).catch(function (err) {
      var g = errorGuidance(err, currentSlug());
      setLiveResult("");
      setLiveStatus("error", '<strong>' + g.title + '</strong><br>' + g.body + '<br><span class="live-fallback">→ 안내: 화면은 저장된 스냅샷의 5개 지역(천안·아산·청주·서울 강남·종로)을 그대로 유지합니다.</span>');
    });
  }

  // ------------------------------------------------------------------ 이벤트 바인딩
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
      Array.prototype.forEach.call(document.querySelectorAll("[data-live]"), function (b) {
        b.addEventListener("click", function () { runLive(b.getAttribute("data-live")); });
      });

      // 감별함 렌더
      refreshGamham();

      // 첫 렌더는 해시 상태가 기본값과 다를 때만 (같으면 서버가 그린 정적 HTML을 그대로 둔다)
      var isDefault = (state.cat === "services-health-dental" && state.region === "national" && state.q === "health-dental-best-wisdom-tooth");
      sync(!isDefault);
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
    loadKeyFromSession();
    if (byId("report-body") && byId("sel-cat")) initHome();
    else initStaticPage();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
