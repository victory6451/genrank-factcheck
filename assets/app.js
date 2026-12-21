/* AI 추천 감별기 — 첫 화면 인터랙티브 리포트 (GenRank.com 스냅샷 기반, 브라우저에서 재계산) */
(function () {
  "use strict";
  var DATA = null;
  var BUCKET_ORDER = ["public", "media", "community", "platform", "own", "other"];

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }
  function pct(v) { return (Math.round(v * 10) / 10) + "%"; }
  function safeUrl(u) { u = String(u || ""); return /^https?:\/\//i.test(u) ? u : "#"; }
  function shortLabel(b) { return DATA.meta.bucket_short[b] || b; }
  function fullLabel(b) { return DATA.meta.bucket_labels[b] || b; }

  // 신호등 판정: 공공·공식 비율 20% 이상 근거 충분 · 5% 이상 편향 주의 · 5% 미만 광고·블로그 의존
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
      html += '<span class="seg seg-' + b + '" style="width:' + w + '%" title="' + esc(fullLabel(b)) + ' ' + n + '건 (' + (n / total * 100).toFixed(1) + '%)"></span>';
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

  function answersHTML(q) {
    var h = '<ol class="ai-list">';
    q.responses.forEach(function (r, i) { h += aiCard(r, i); });
    h += "</ol>";
    return h;
  }

  function reportHTML(q, meta) {
    var s = q.summary;
    var catName = DATA.categories[q.category_key] ? DATA.categories[q.category_key].name : q.category_key;
    var scopeKicker = (q.scope === "regional" ? (DATA.regions[q.region_slug] ? DATA.regions[q.region_slug].label_full : "지역") + " 지역" : "전국") + " · " + catName;
    var v = verdict(s.official_share);
    var jacTxt = s.agreement_jaccard == null ? "—" : pct(s.agreement_jaccard);
    var consensus = s.consensus_entity
      ? esc(s.consensus_entity) + " · 지명한 AI " + s.named_models + "곳 중 " + s.consensus_models + "곳"
      : "상위 3곳에 지명된 곳 없음";
    var h = "";
    h += '<article class="report" data-slug="' + esc(q.slug) + '">';
    h += '<header class="report-head"><p class="kicker">' + esc(scopeKicker) + ' · 측정 주 ' + esc(q.week_start) + '</p>' +
      '<h2 class="report-q">“' + esc(q.text) + '”</h2>' +
      '<p class="meta-line">측정 주 <strong>' + esc(meta.week_start) + '</strong> 시작 주 (KST) · 방법론 v' + esc(meta.methodology_version) +
      ' · 출처 <a href="' + esc(q.genrank_url) + '" target="_blank" rel="noopener">GenRank.com 원본 질문·응답</a>' +
      ' · <a href="q/' + esc(q.slug) + '/index.html">이 질문의 단독 리포트</a>' +
      ' · <a href="c/' + esc(q.category_key) + '/index.html">' + esc(catName) + ' 분야 리포트</a>' +
      (q.scope === "regional" ? ' · <a href="r/' + esc(q.region_slug) + '/index.html">' + esc(DATA.regions[q.region_slug].label_full) + ' 지역 리포트</a>' : '') +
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

    h += '<section class="answers"><h3 class="sec-title"><span class="sec-en">AI 6곳 비교</span>AI 6곳 답변과 인용 출처</h3>' +
      '<p class="note">가중치 순입니다. 인용 출처 배지(공공·공식 / 언론·전문지 / 커뮤니티·블로그 / 상업·중개 / 자사 홈페이지 / 기타)는 감별기의 규칙 기반 분류이며, 링크는 GenRank.com 응답에 기록된 실제 인용 URL입니다.</p>' +
      answersHTML(q) + '</section>';
    h += '<p class="note">출처: GenRank.com · AI 추천 결과는 품질·판매 순위가 아닙니다 · 측정 주 ' + esc(q.week_start) + ' 시작 주 (KST) · 방법론 v' + esc(q.methodology_version) + '</p>';
    h += '</article>';
    return h;
  }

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

  function init() {
    var body = document.getElementById("report-body");
    if (!body) return;
    var selCat = document.getElementById("sel-cat");
    var selRegion = document.getElementById("sel-region");
    var selQ = document.getElementById("sel-q");
    if (!selCat || !selRegion || !selQ) return;

    fetch("assets/site-data.json").then(function (r) { return r.json(); }).then(function (data) {
      DATA = data;
      var state = { cat: selCat.value || Object.keys(DATA.categories)[0], region: selRegion.value || "national", q: selQ.value || "" };
      function sync(report) {
        var qs = qOptionsFor(state.cat, state.region);
        if (!qs.length) {
          selQ.innerHTML = '<option value="">측정 문항 없음</option>';
          body.classList.remove("is-fresh");
          body.innerHTML = '<div class="panel"><p class="lede">이 지역·분야 조합은 GenRank.com 지역 인덱스에 아직 측정 문항이 없습니다. 전국 지수에는 있습니다: <a href="c/' + esc(state.cat) + '/index.html">' + esc(DATA.categories[state.cat].name) + ' 분야 리포트 보기</a></p></div>';
          return;
        }
        if (!qs.some(function (o) { return o.slug === state.q; })) state.q = qs[0].slug;
        setOptions(selQ, qs.map(function (o) { return { value: o.slug, label: o.text }; }), state.q);
        var q = DATA.questions[state.q];
        if (report) {
          body.classList.remove("is-fresh");
          body.innerHTML = reportHTML(q, DATA.meta);
          void body.offsetWidth;
          body.classList.add("is-fresh");
        }
        if (window.history && window.history.replaceState) {
          window.history.replaceState(null, "", "#cat=" + encodeURIComponent(state.cat) + "&region=" + encodeURIComponent(state.region) + "&q=" + encodeURIComponent(state.q));
        }
      }
      // hash에서 초기 상태 복원
      var hash = (window.location.hash || "").replace(/^#/, "").split("&").reduce(function (acc, kv) {
        var p = kv.split("="); if (p[0]) acc[p[0]] = decodeURIComponent(p[1] || ""); return acc;
      }, {});
      if (hash.cat && DATA.categories[hash.cat]) state.cat = hash.cat;
      if (hash.region && (hash.region === "national" || DATA.regions[hash.region])) state.region = hash.region;
      if (hash.q && DATA.questions[hash.q]) state.q = hash.q;
      selCat.addEventListener("change", function () { state.cat = selCat.value; state.q = ""; sync(true); });
      selRegion.addEventListener("change", function () { state.region = selRegion.value; state.q = ""; sync(true); });
      selQ.addEventListener("change", function () { state.q = selQ.value; sync(true); });
      // 첫 렌더는 해시 상태가 기본값과 다를 때만 (같으면 서버가 그린 정적 HTML을 그대로 둔다)
      var isDefault = (state.cat === "services-health-dental" && state.region === "national" && state.q === "health-dental-best-wisdom-tooth");
      sync(!isDefault);
    }).catch(function () {
      // 데이터 로드 실패: 정적 폴백을 유지하고 안내만 남긴다.
      var hint = document.getElementById("desk-hint");
      if (hint) hint.textContent = "데이터 파일을 불러오지 못해 기본 리포트를 그대로 보여 주고 있습니다. 분야·질문별 리포트는 각 단독 페이지에서 볼 수 있습니다.";
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
