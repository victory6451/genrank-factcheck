"""전체 페이지 자동 점검: 태그·콘솔 오류·모바일 가로 넘침·새 기능 요소·내부 링크.

사용: (site/ 를 8765 포트로 서빙한 뒤) python3 scripts/qa_all_pages.py
"""
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8765"
files = []
for r, d, fs in os.walk("site"):
    for f in fs:
        if f.endswith(".html") and f != "404.html":
            p = os.path.relpath(os.path.join(r, f), "site").replace(os.sep, "/")
            files.append(p)
files.sort()
bad = []
internal_links = {}

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1440, "height": 900})
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append("pageerror " + str(e)))
    pg.on("console", lambda m: errs.append("console " + m.text) if m.type == "error" else None)
    pg.on("requestfailed", lambda r: errs.append("reqfail " + r.url))
    for i, path in enumerate(files):
        pg.goto(BASE + "/" + path, wait_until="load")
        pg.wait_for_timeout(60)
        info = pg.evaluate("""() => {
            const q = (s) => document.querySelectorAll(s).length;
            return {
                title: document.title, h1: q('h1'),
                desc: (document.querySelector('meta[name=description]')||{}).content || '',
                canonical: (document.querySelector('link[rel=canonical]')||{}).href || '',
                og: (document.querySelector('meta[property="og:image"]')||{}).content || '',
                bodyLen: document.body.innerText.length,
                sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
                actionBar: q('.action-bar'), receipt: q('.receipt'), verifyLink: q('.verify-link'),
                verifyPanel: q('.verify-panel'), livePanel: q('#live-panel'), liveSlow: q('#live-slow'), gamham: q('#gamham'),
                scenario: q('.scenario-chip'), genrankLinks: q('a[href^="https://www.genrank.com"]'),
                srcInline: q('.src-inline'), srcLink: q('.src-link'),
                auditInput: q('#audit-input'), auditRun: q('#audit-run'), cross: q('#cross'), timeline: q('#timeline'),
                weekBanner: q('#week-banner'), qcross: q('.qcross'),
                reprompt: q('#reprompt'), rpCard: q('#reprompt .rp-card'), rpCopy: q('#reprompt [data-copy-el]'),
                checkcard: q('#checkcard'), ccCanvas: q('.cc-canvas'), ccReady: (document.querySelector('.cc-canvas')||{}).getAttribute ? (document.querySelector('.cc-canvas')||{}).getAttribute('data-ready') : null,
                simulator: q('#simulator'), simToggle: q('[data-sim-filter]'), simResult: q('#sim-result'),
                emptyState: q('.empty-state'),
                attribution: document.body.innerText.includes('출처: GenRank.com'),
                apiRouteLink: q('a[href="services-health-dental/index.html"]') >= 0,
                hrefs: Array.from(document.querySelectorAll('a[href]')).map(a => a.getAttribute('href'))
            };
        }""")
        problems = []
        if not info["title"] or info["h1"] != 1 or not info["desc"] or not info["og"] or not info["canonical"] or info["bodyLen"] < 300:
            problems.append("meta/body")
        if not info["canonical"].startswith("https://victory6451.github.io/genrank-factcheck/"):
            problems.append("canonical " + info["canonical"][:60])
        if info["sw"] > info["cw"] + 1:
            problems.append("overflow %s>%s" % (info["sw"], info["cw"]))
        if not info["attribution"]:
            problems.append("no-attribution")
        if not info["genrankLinks"]:
            problems.append("no-genrank-link")
        if path == "index.html":
            for k, need in [("actionBar", 1), ("receipt", 1), ("verifyLink", 1), ("livePanel", 1), ("liveSlow", 1), ("gamham", 1),
                            ("auditInput", 1), ("auditRun", 1), ("cross", 1), ("timeline", 1), ("weekBanner", 1)]:
                if info[k] < need:
                    problems.append("missing " + k)
            if info["srcInline"] < 2:
                problems.append("src-inline<2 (" + str(info["srcInline"]) + ")")
            for k, need in [("reprompt", 1), ("rpCard", 3), ("rpCopy", 3), ("checkcard", 1), ("ccCanvas", 1),
                            ("simulator", 1), ("simToggle", 4), ("simResult", 1)]:
                if info[k] < need:
                    problems.append("missing-v4 " + k)
            try:
                pg.wait_for_function("() => { const c = document.querySelector('.cc-canvas'); return c && c.getAttribute('data-ready') === '1'; }", timeout=8000)
                if pg.evaluate("(() => { const c = document.querySelector('.cc-canvas'); const d = c.getContext('2d').getImageData(5,5,1,1).data; return c.width > 1000 && d[3] > 0; })()") is not True:
                    problems.append("checkcard-canvas-blank")
            except Exception as e:
                problems.append("checkcard-not-drawn " + str(e)[:60])
            if info["scenario"] < 4:
                problems.append("scenario<4")
        elif path.startswith("q/"):
            for k in ("actionBar", "receipt", "verifyLink", "qcross", "reprompt", "checkcard", "ccCanvas"):
                if info[k] < 1:
                    problems.append("missing " + k)
            if info["rpCard"] < 3:
                problems.append("missing rpCard")
            if info["srcInline"] < 2:
                problems.append("src-inline<2 (" + str(info["srcInline"]) + ")")
            try:
                pg.wait_for_function("() => { const c = document.querySelector('.cc-canvas'); return c && c.getAttribute('data-ready') === '1'; }", timeout=8000)
            except Exception as e:
                problems.append("q-checkcard-not-drawn " + str(e)[:60])
        elif path.startswith("c/"):
            if info["verifyPanel"] < 1:
                problems.append("missing verifyPanel")
        elif path.startswith("r/"):
            if info["verifyPanel"] < 1:
                problems.append("missing verifyPanel")
        if problems or errs:
            bad.append((path, problems, list(errs)))
            errs.clear()
        # 내부 링크 수집
        page_dir = os.path.dirname(path)
        for h in info["hrefs"]:
            if not h or h.startswith(("#", "http://", "https://", "mailto:", "tel:", "javascript:")):
                if h and h.startswith("#"):
                    # 같은 페이지 앵커는 무시
                    pass
                continue
            target = urllib.parse.urljoin("/" + page_dir + "/" if page_dir else "/", h.split("#")[0].split("?")[0])
            if target.endswith("/"):
                target += "index.html"
            internal_links.setdefault(target, path)
    ctx.close()

    # 모바일 넘침 샘플
    mctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, device_scale_factor=2)
    mp = mctx.new_page()
    for path in ["index.html", "c/services-health-dental/index.html", "q/health-dental-best-wisdom-tooth/index.html", "q/services-health-dental--cheonan/index.html", "r/cheonan/index.html", "about/index.html", "regions/index.html"]:
        mp.goto(BASE + "/" + path, wait_until="load")
        mp.wait_for_timeout(120)
        sw, cw = mp.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
        if sw > cw + 1:
            bad.append(("mobile-overflow", path, sw, cw))
    mp.goto(BASE + "/index.html", wait_until="networkidle")
    mp.locator("[data-audit-example=dental]").click()
    mp.wait_for_timeout(700)
    if mp.locator("#audit-result").get_attribute("hidden") is not None:
        bad.append(("audit-result-hidden",))
    if mp.locator("#reprompt-audit .rp-card").count() < 3:
        bad.append(("audit-reprompt-missing", mp.locator("#reprompt-audit .rp-card").count()))
    sw, cw = mp.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
    if sw > cw + 1:
        bad.append(("mobile-overflow-after-audit", sw, cw))
    mp.locator("[data-audit-example=insurance]").click()
    mp.wait_for_timeout(700)
    if mp.locator("#audit-result .audit-headline").count() < 1:
        bad.append(("audit-insurance-empty",))
    sw, cw = mp.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
    if sw > cw + 1:
        bad.append(("mobile-overflow-after-audit2", sw, cw))
    # 4차: 모바일 빈 상태 카드(복붙 감별기 빈 입력·시뮬레이터 0건)
    mp.fill("#audit-input", "")
    mp.locator("#audit-run").click(); mp.wait_for_timeout(300)
    if mp.locator("#audit-result .empty-state [data-audit-example]").count() < 1:
        bad.append(("mobile-audit-empty-state",))
    sw, cw = mp.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
    if sw > cw + 1:
        bad.append(("mobile-overflow-audit-empty", sw, cw))
    mp.goto(BASE + "/index.html", wait_until="networkidle")
    mp.locator("#simulator").scroll_into_view_if_needed(); mp.wait_for_timeout(300)
    mp.locator('[data-sim-filter="community"]').check(); mp.wait_for_timeout(300)
    if "1,937" not in mp.locator("#sim-result .sim-headline").inner_text():
        bad.append(("mobile-sim-toggle", mp.locator("#sim-result .sim-headline").inner_text()[:80]))
    mp.screenshot(path="scratch/qa_mobile_simulator.png")
    sw, cw = mp.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
    if sw > cw + 1:
        bad.append(("mobile-overflow-simulator", sw, cw))
    mp.locator("#reprompt").scroll_into_view_if_needed(); mp.wait_for_timeout(300)
    mp.screenshot(path="scratch/qa_mobile_reprompt.png")
    mp.locator("#checkcard").scroll_into_view_if_needed(); mp.wait_for_timeout(300)
    mp.screenshot(path="scratch/qa_mobile_checkcard.png")
    sw, cw = mp.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
    if sw > cw + 1:
        bad.append(("mobile-overflow-checkcard", sw, cw))
    mp.goto(BASE + "/q/services-health-dental--cheonan/index.html", wait_until="load")
    mp.screenshot(path="scratch/qa_mobile_question.png")
    mp.goto(BASE + "/index.html", wait_until="load")
    mp.locator("#categories").scroll_into_view_if_needed(); mp.wait_for_timeout(200)
    mp.screenshot(path="scratch/qa_mobile_categories.png")
    mp.goto(BASE + "/c/services-health-dental/index.html", wait_until="load")
    mp.locator("h3.sec-title").nth(3).scroll_into_view_if_needed(); mp.wait_for_timeout(200)
    mp.screenshot(path="scratch/qa_mobile_category_tables.png")
    mctx.close()

    # ---------------- 4차: 빈 상태·0건·새 기능 인터랙션 점검 (데스크톱) ----------------
    ectx = b.new_context(viewport={"width": 1440, "height": 1000})
    ep = ectx.new_page()
    eerrs = []
    ep.on("pageerror", lambda e: eerrs.append("pageerror " + str(e)))
    ep.on("console", lambda m: eerrs.append("console " + m.text) if m.type == "error" else None)
    ep.goto(BASE + "/index.html", wait_until="networkidle")
    ep.wait_for_timeout(800)
    def expect(cond, tag):
        if not cond:
            bad.append(("empty-state:" + tag,))
    # 1) 내 감별함 빈 상태
    expect(ep.locator("#gamham .empty-state [data-gm=sample-add]").count() >= 1, "gamham-empty")
    # 2) 복붙 감별기 빈 입력 → 빈 상태 카드 + 예시 버튼
    ep.locator("#audit-run").click(); ep.wait_for_timeout(250)
    expect(ep.locator("#audit-result .empty-state [data-audit-example]").count() >= 1, "audit-empty-input")
    ep.locator("#audit-result .empty-state [data-audit-example]").first.click(); ep.wait_for_timeout(700)
    expect(ep.locator("#reprompt-audit .rp-card").count() == 3, "audit-dental-reprompt")
    ep.fill("#audit-input", "사랑니 발치 잘하는 치과는 동네에서 상담받아 보세요. 링크는 없습니다.")
    ep.locator("#audit-run").click(); ep.wait_for_timeout(500)
    expect(ep.locator("#audit-result .empty-state [data-audit-example]").count() >= 1 and ep.locator("#audit-result .empty-state [data-audit-clear]").count() >= 1, "audit-zero-links")
    # 3) 시뮬레이터 토글 수치 · 검색 0건 · 필터 후 0건 · 초기화
    ep.locator('[data-sim-filter="community"]').check(); ep.wait_for_timeout(250)
    expect("1,937" in ep.locator("#sim-result .sim-headline").inner_text(), "sim-community-1937")
    ep.locator('[data-sim-filter="publicmedia"]').check(); ep.wait_for_timeout(250)
    expect("108" in ep.locator("#sim-result .sim-headline").inner_text(), "sim-publicmedia-108")
    ep.locator("#sim-reset").click(); ep.wait_for_timeout(250)
    expect("2,530" in ep.locator("#sim-result .sim-headline").inner_text(), "sim-reset")
    ep.fill("#sim-search", "zzzz없는질문"); ep.wait_for_timeout(250)
    expect(ep.locator("#sim-result .empty-state [data-sim-reset]").count() >= 1, "sim-search-0")
    ep.locator("#sim-result .empty-state [data-sim-reset]").click(); ep.wait_for_timeout(250)
    ep.select_option("#sim-q", "services-health-dental--cheonan"); ep.wait_for_timeout(250)
    ep.locator('[data-sim-filter="publicmedia"]').check(); ep.wait_for_timeout(250)
    expect(ep.locator("#sim-result .empty-state [data-sim-reset]").count() >= 1, "sim-filter-0")
    ep.locator("#sim-result .empty-state [data-sim-reset]").click(); ep.wait_for_timeout(250)
    # 4) 감별 데스크: 측정 문항 없는 지역×분야 조합 → 빈 상태 카드 → 초기화
    ep.select_option("#sel-region", "cheonan")
    ep.select_option("#sel-cat", "services-financial-insurance")
    ep.wait_for_timeout(500)
    expect(ep.locator("#report-body .empty-state [data-empty=reset-desk]").count() == 1, "desk-no-combo")
    ep.locator("#report-body .empty-state [data-empty=reset-desk]").click(); ep.wait_for_timeout(700)
    expect("사랑니" in ep.locator(".report-q").inner_text(), "desk-reset")
    # 5) 반박 재질문 복사 버튼 3개 + 체크카드 캔버스
    expect(ep.locator("#reprompt [data-copy-el]").count() == 3, "reprompt-copy-buttons")
    expect(ep.locator(".cc-canvas").get_attribute("data-ready") == "1", "checkcard-drawn")
    ep.locator("#reprompt [data-copy-el]").first.click(); ep.wait_for_timeout(250)
    expect("복사했습니다" in (ep.locator("#toast").inner_text() if ep.locator("#toast").count() else ""), "reprompt-copy-toast")
    # 6) 실시간 API v2 재조회가 빈 응답(0건)을 돌려줄 때 빈 결과 안내
    empty_q = {"question": {"text": "사랑니 발치 잘하는 치과 추천해 줘", "categories": ["services-health-dental"]},
               "week_start": "2026-12-20", "methodology_version": "7.2", "models": [], "responses": []}
    ep.route("**/api/v2/questions/*/results*", lambda route: route.fulfill(status=200, content_type="application/json", body=json.dumps(empty_q)))
    ep.locator("#live-run").click()
    ep.wait_for_timeout(900)
    expect(ep.locator("#report-body .empty-state").count() >= 1 and "0건" in ep.locator("#report-body .empty-state").first.inner_text(), "live-question-empty")
    expect("인용 0건" in ep.locator("#live-status").inner_text(), "live-question-zero-status")
    ep.locator("#report-body .empty-state [data-act=restore]").click(); ep.wait_for_timeout(700)
    expect("공공·공식" in ep.locator(".report .big-figure").first.inner_text(), "live-restore")
    ep.unroute("**/api/v2/questions/*/results*")
    empty_r = {"week_start": "2026-12-20", "methodology_version": "7.2", "total": 0, "rankings": []}
    ep.route("**/api/v2/categories/*/rankings*", lambda route: route.fulfill(status=200, content_type="application/json", body=json.dumps(empty_r)))
    ep.locator("[data-live=rankings]").click(); ep.wait_for_timeout(800)
    expect(ep.locator("#live-result .empty-state [data-live=rankings]").count() >= 1, "live-rankings-empty")
    ep.unroute("**/api/v2/categories/*/rankings*")
    if eerrs:
        bad.append(("empty-state-interactions-errors", list(eerrs)[:6]))
    ectx.close()

    # ---------------- 6차: 느린 응답 안내 · API 실패 오류 카드 ([다시 시도] · [검증된 스냅샷으로 계속 보기]) ----------------
    sctx = b.new_context(viewport={"width": 1440, "height": 1000})
    sp = sctx.new_page()
    serrs = []
    sp.on("pageerror", lambda e: serrs.append("pageerror " + str(e)))
    sp.on("console", lambda m: serrs.append("console " + m.text) if m.type == "error" else None)
    sp.goto(BASE + "/index.html", wait_until="networkidle"); sp.wait_for_timeout(500)
    # 1) 응답이 오지 않으면 3초 뒤 지연 안내
    sp.evaluate("() => { window.__origFetch = window.fetch; window.fetch = function(url){ if (String(url).indexOf('genrank.com/api/v2') >= 0) return new Promise(function(){}); return window.__origFetch.apply(window, arguments); }; }")
    sp.locator("#live-run").click()
    sp.wait_for_timeout(3300)
    slow_vis = sp.locator("#live-slow").is_visible()
    slow_txt = sp.locator("#live-slow").inner_text() if slow_vis else ""
    if not (slow_vis and "응답이 3초 이상 지연되고 있습니다" in slow_txt):
        bad.append(("live-slow-notice", slow_vis, slow_txt[:80]))
    # 2) 즉시 실패(CORS/네트워크 오류) → 오류 카드 + 두 버튼 → 스냅샷으로 계속 보기
    sp.evaluate("() => { window.fetch = function(url){ if (String(url).indexOf('genrank.com/api/v2') >= 0) return Promise.reject(new TypeError('Failed to fetch')); return window.__origFetch.apply(window, arguments); }; }")
    sp.locator("#live-run").click(); sp.wait_for_timeout(600)
    card = sp.locator("#live-result .api-error-card")
    if card.count() < 1:
        bad.append(("live-error-card-missing",))
    else:
        ct = card.inner_text()
        if "다시 시도" not in ct or "검증된 스냅샷으로 계속 보기" not in ct:
            bad.append(("live-error-card-buttons-text", ct[:120]))
        if sp.locator("#live-result .api-error-card [data-live-retry]").count() < 1 or sp.locator("#live-result .api-error-card [data-act=restore]").count() < 1:
            bad.append(("live-error-card-buttons",))
        sp.locator("#live-result .api-error-card [data-act=restore]").click(); sp.wait_for_timeout(600)
        if sp.locator(".report-q").count() < 1:
            bad.append(("live-error-restore-report",))
        if sp.locator("#live-result .api-error-card").count() != 0:
            bad.append(("live-error-restore-card-still",))
        # 다시 시도 버튼도 동작하는지(실패가 계속되면 카드가 다시 뜸)
        sp.locator("#live-run").click(); sp.wait_for_timeout(500)
        sp.locator("#live-result .api-error-card [data-live-retry]").click(); sp.wait_for_timeout(500)
        if sp.locator("#live-result .api-error-card").count() < 1:
            bad.append(("live-error-retry-no-card",))
    sp.screenshot(path="scratch/qa_live_error_card.png")
    if serrs:
        bad.append(("live-slow-interactions", serrs[:5]))
    sctx.close()
    b.close()

# 내부 링크 200 확인
broken_links = []
for target, src in sorted(internal_links.items()):
    if target.startswith("//"):
        continue
    try:
        req = urllib.request.Request(BASE + target, method="GET")
        with urllib.request.urlopen(req, timeout=10) as r:
            if r.status != 200:
                broken_links.append((target, src, r.status))
    except Exception as e:
        broken_links.append((target, src, str(e)[:60]))

print("pages checked:", len(files), "problems:", len(bad), "internal links checked:", len(internal_links), "broken:", len(broken_links))
for x in bad[:20]:
    print(json.dumps(x, ensure_ascii=False)[:500])
for x in broken_links[:20]:
    print("BROKEN", x)
sys.exit(1 if (bad or broken_links) else 0)
