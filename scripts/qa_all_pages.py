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
                og: (document.querySelector('meta[property="og:image"]')||{}).content || '',
                bodyLen: document.body.innerText.length,
                sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
                actionBar: q('.action-bar'), receipt: q('.receipt'), verifyLink: q('.verify-link'),
                verifyPanel: q('.verify-panel'), livePanel: q('#live-panel'), gamham: q('#gamham'),
                scenario: q('.scenario-chip'), genrankLinks: q('a[href^="https://www.genrank.com"]'),
                auditInput: q('#audit-input'), auditRun: q('#audit-run'), cross: q('#cross'), timeline: q('#timeline'),
                weekBanner: q('#week-banner'), qcross: q('.qcross'),
                reprompt: q('#reprompt'), rpCard: q('#reprompt .rp-card'), rpCopy: q('#reprompt [data-copy-el]'),
                checkcard: q('#checkcard'), ccCanvas: q('.cc-canvas'), ccReady: (document.querySelector('.cc-canvas')||{}).getAttribute ? (document.querySelector('.cc-canvas')||{}).getAttribute('data-ready') : null,
                simulator: q('#simulator'), simToggle: q('[data-sim-filter]'), simResult: q('#sim-result'),
                emptyState: q('.empty-state'),
                court: q('#court'), courtH1: q('h1.court-title'), caseChip: q('.case-chip'),
                caseOpts: q('#case-select option'), courtStart: q('#court-start'),
                witnessCard: q('.witness-card'), witnessGenrank: q('.witness-card a[href^="https://www.genrank.com"]'),
                evidenceBtn: q('.evidence-btn'), evidenceCard: q('.evidence-card'), verdictBtn: q('.verdict-btn'),
                verdictCanvas: q('#verdict-canvas'), verdictRecord: q('#verdict-record'), courtStamp: q('#court-stamp'),
                courtSlow: q('#court-slow'), courtError: q('#court-error'), liveSlow: q('#live-slow'),
                dockSrc: q('#dock-src[href^="https://www.genrank.com"]'),
                attribution: document.body.innerText.includes('출처: GenRank.com'),
                apiRouteLink: q('a[href="services-health-dental/index.html"]') >= 0,
                hrefs: Array.from(document.querySelectorAll('a[href]')).map(a => a.getAttribute('href'))
            };
        }""")
        problems = []
        if not info["title"] or info["h1"] != 1 or not info["desc"] or not info["og"] or info["bodyLen"] < 300:
            problems.append("meta/body")
        if info["sw"] > info["cw"] + 1:
            problems.append("overflow %s>%s" % (info["sw"], info["cw"]))
        if not info["attribution"]:
            problems.append("no-attribution")
        if not info["genrankLinks"]:
            problems.append("no-genrank-link")
        if path == "index.html":
            for k, need in [("actionBar", 1), ("receipt", 1), ("verifyLink", 1), ("livePanel", 1), ("gamham", 1),
                            ("auditInput", 1), ("auditRun", 1), ("cross", 1), ("timeline", 1), ("weekBanner", 1)]:
                if info[k] < need:
                    problems.append("missing " + k)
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
            # 5차: AI 추천 법정 (피고석·사건 칩 6·74개 드롭다운·증인 6·증거 3·판결 3·판결문 캔버스·기록장)
            for k, need in [("court", 1), ("courtH1", 1), ("caseChip", 6), ("courtStart", 1), ("witnessCard", 6),
                            ("witnessGenrank", 6), ("evidenceBtn", 3), ("evidenceCard", 3), ("verdictBtn", 3),
                            ("verdictCanvas", 1), ("verdictRecord", 1), ("courtStamp", 1), ("courtSlow", 1),
                            ("courtError", 1), ("liveSlow", 1), ("dockSrc", 1)]:
                if info[k] < need:
                    problems.append("missing-v5 " + k)
            if info["caseOpts"] < 75:
                problems.append("caseOpts<75 " + str(info["caseOpts"]))
        elif path.startswith("q/"):
            for k in ("actionBar", "receipt", "verifyLink", "qcross", "reprompt", "checkcard", "ccCanvas"):
                if info[k] < 1:
                    problems.append("missing " + k)
            if info["rpCard"] < 3:
                problems.append("missing rpCard")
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

    # ---------------- 5차: 모바일 390px 법정 흐름 (첫 화면에서 재판 시작 → 증인 → 증거 → 판결 → PNG) ----------------
    mp.goto(BASE + "/index.html", wait_until="networkidle"); mp.wait_for_timeout(500)
    sb = mp.locator("#court-start").bounding_box()
    if not sb or sb["y"] < 0 or sb["y"] + sb["height"] > 844:
        bad.append(("mobile-court-start-not-first-screen", sb))
    if mp.locator(".case-chip").count() != 6:
        bad.append(("mobile-case-chips", mp.locator(".case-chip").count()))
    mp.screenshot(path="scratch/qa_mobile_court_home.png")
    mp.locator("#court-start").click()
    try:
        mp.wait_for_function("() => document.querySelectorAll('#witness-list .witness-card.is-revealed').length === 6", timeout=5000)
    except Exception as e:
        bad.append(("mobile-court-witness-reveal", str(e)[:80]))
    sw, cw = mp.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
    if sw > cw + 1:
        bad.append(("mobile-overflow-court-witness", sw, cw))
    mp.screenshot(path="scratch/qa_mobile_court_witness.png")
    mp.locator("#court-to-evidence").click(); mp.wait_for_timeout(250)
    for k in ("cross", "vanish", "zeropub"):
        mp.locator('.evidence-btn[data-evidence="%s"]' % k).click(); mp.wait_for_timeout(200)
    if mp.locator("#evidence-list .evidence-card:not([hidden])").count() != 3:
        bad.append(("mobile-court-evidence", mp.locator("#evidence-list .evidence-card:not([hidden])").count()))
    sw, cw = mp.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
    if sw > cw + 1:
        bad.append(("mobile-overflow-court-evidence", sw, cw))
    mp.screenshot(path="scratch/qa_mobile_court_evidence.png")
    mp.locator("#court-to-verdict").click(); mp.wait_for_timeout(250)
    mp.locator('.verdict-btn[data-verdict="guilty"]').click(); mp.wait_for_timeout(600)
    try:
        mp.wait_for_function("() => { const c = document.querySelector('#verdict-canvas'); return c && c.getAttribute('data-ready') === '1'; }", timeout=5000)
    except Exception as e:
        bad.append(("mobile-verdict-canvas-not-drawn", str(e)[:80]))
    cdim = mp.evaluate("(() => { const c = document.querySelector('#verdict-canvas'); return [c.width, c.height]; })()")
    if cdim != [1080, 1350]:
        bad.append(("mobile-verdict-canvas-size", cdim))
    if mp.locator("#vr-count").inner_text() == "0건":
        bad.append(("mobile-verdict-record-empty",))
    sw, cw = mp.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
    if sw > cw + 1:
        bad.append(("mobile-overflow-court-verdict", sw, cw))
    mp.locator("#verdict-doc").scroll_into_view_if_needed(); mp.wait_for_timeout(250)
    mp.screenshot(path="scratch/qa_mobile_court_verdict.png")
    mctx.close()

    # ---------------- 4차: 빈 상태·0건·새 기능 인터랙션 점검 (데스크톱) ----------------
    ectx = b.new_context(viewport={"width": 1440, "height": 1000}, permissions=["clipboard-read", "clipboard-write"])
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

    # ---------------- 5차: AI 추천 법정 데스크톱 흐름 ----------------
    ep.goto(BASE + "/index.html", wait_until="networkidle"); ep.wait_for_timeout(600)
    vp = ep.viewport_size
    sb = ep.locator("#court-start").bounding_box()
    expect(bool(sb) and sb["y"] + sb["height"] <= vp["height"], "court-start-first-screen")
    ep.locator("#court-start").click()
    try:
        ep.wait_for_function("() => document.querySelectorAll('#witness-list .witness-card.is-revealed').length === 6", timeout=5000)
    except Exception as e:
        bad.append(("court-witness-reveal", str(e)[:80]))
    expect(ep.locator("#court-flow").get_attribute("data-step") == "1", "court-step-1")
    ep.locator("#court-to-evidence").click(); ep.wait_for_timeout(200)
    for k in ("cross", "vanish", "zeropub"):
        ep.locator('.evidence-btn[data-evidence="%s"]' % k).click(); ep.wait_for_timeout(150)
    expect(ep.locator("#evidence-list .evidence-card:not([hidden])").count() == 3, "court-evidence-3")
    expect("3/3" in ep.locator("#evidence-summary").inner_text(), "court-evidence-summary")
    ep.locator("#court-to-verdict").click(); ep.wait_for_timeout(200)
    ep.locator('.verdict-btn[data-verdict="guilty"]').click(); ep.wait_for_timeout(600)
    expect("판정 일치" in ep.locator("#verdict-result").inner_text(), "court-verdict-match")
    expect("GenRank.com" in ep.locator("#verdict-result").inner_text(), "court-verdict-genrank-link")
    expect(ep.locator("#verdict-canvas").get_attribute("data-ready") == "1", "court-verdict-canvas")
    cdim = ep.evaluate("(() => { const c = document.querySelector('#verdict-canvas'); return [c.width, c.height]; })()")
    expect(cdim == [1080, 1350], "court-verdict-canvas-1080x1350")
    expect(ep.evaluate("(() => { const c = document.querySelector('#verdict-canvas'); return c.getContext('2d').getImageData(500, 500, 1, 1).data[3]; })()") > 0, "court-verdict-canvas-pixel")
    expect(ep.locator("#vr-count").inner_text() == "1건", "court-record-1")
    expect(ep.evaluate("JSON.parse(localStorage.getItem('genrank_verdicts_v1')||'[]').length") == 1, "court-record-storage")
    # 9:16 토글 → 1080×1920
    ep.locator('.fmt-btn[data-fmt="story"]').click(); ep.wait_for_timeout(400)
    cdim2 = ep.evaluate("(() => { const c = document.querySelector('#verdict-canvas'); return [c.width, c.height]; })()")
    expect(cdim2 == [1080, 1920], "court-verdict-canvas-story")
    ep.locator('.fmt-btn[data-fmt="feed"]').click(); ep.wait_for_timeout(300)
    # 공유 문구 복사 · 항소장 복사 · PNG 다운로드
    ep.locator("#vd-copy").click(); ep.wait_for_timeout(300)
    expect("공유 문구를 복사했습니다" in ep.locator("#toast").inner_text(), "court-share-toast")
    try:
        clip = ep.evaluate("navigator.clipboard.readText()")
        expect("제2026-1220호 판결문" in clip and "너라면 어떤 판결" in clip, "court-share-clipboard")
    except Exception as e:
        bad.append(("court-clipboard", str(e)[:80]))
    ep.locator("#vd-appeal").click(); ep.wait_for_timeout(300)
    expect("항소장" in ep.locator("#toast").inner_text(), "court-appeal-toast")
    try:
        with ep.expect_download(timeout=6000) as dl:
            ep.locator("#vd-download").click()
        d = dl.value
        if not (d.suggested_filename.startswith("genrank-verdict-") and d.suggested_filename.endswith(".png")):
            bad.append(("court-download-name", d.suggested_filename))
        d.save_as("scratch/qa_verdict_download.png")
    except Exception as e:
        bad.append(("court-download", str(e)[:100]))
    ep.screenshot(path="scratch/qa_court_verdict.png")
    # 새로고침 후 내 판결 기록장 유지
    ep.reload(wait_until="networkidle"); ep.wait_for_timeout(500)
    expect(ep.locator("#vr-list .vr-item").count() == 1 and ep.locator("#vr-count").inner_text() == "1건", "court-record-persist")
    # 사건 칩 6종 · 74개 드롭다운으로 사건 전환 (보험=유죄, 변호사 선임=집행유예, 정형외과 스포츠=무죄)
    ep.locator('.case-chip').nth(1).click()
    ep.wait_for_function("() => { const d = document.querySelector('#defendant'); return d && d.getAttribute('data-slug') === 'financial-insurance-best-general' && document.querySelectorAll('#witness-list .witness-card').length === 6; }", timeout=8000)
    expect("stamp-guilty" in ep.locator("#court-stamp").get_attribute("class"), "court-chip-insurance-guilty")
    expect("암보험" in ep.locator("#dock-charge").inner_text(), "court-chip-insurance-text")
    ep.locator('.case-chip').nth(3).click()
    ep.wait_for_function("() => { const d = document.querySelector('#defendant'); return d && d.getAttribute('data-slug') === 'lawyers-car-accident-compensation-claims-ko' && document.querySelectorAll('#witness-list .witness-card').length === 6; }", timeout=8000)
    expect("stamp-hold" in ep.locator("#court-stamp").get_attribute("class"), "court-chip-lawyer-hold")
    ep.select_option("#case-select", "orthopedic-clinics-sports-injuries-ko")
    ep.wait_for_function("() => { const d = document.querySelector('#defendant'); return d && d.getAttribute('data-slug') === 'orthopedic-clinics-sports-injuries-ko' && document.querySelectorAll('#witness-list .witness-card').length === 6; }", timeout=8000)
    expect("stamp-innocent" in ep.locator("#court-stamp").get_attribute("class"), "court-select-innocent")
    # 무죄 사건에서 유죄 판결 → '실측과 반대' 표시
    ep.locator("#court-start").click(); ep.wait_for_timeout(1700)
    ep.locator("#court-to-evidence").click(); ep.wait_for_timeout(200)
    ep.locator("#court-to-verdict").click(); ep.wait_for_timeout(200)
    ep.locator('.verdict-btn[data-verdict="guilty"]').click(); ep.wait_for_timeout(500)
    expect("실측과 반대" in ep.locator("#verdict-result").inner_text(), "court-verdict-against")
    expect(ep.locator("#vr-count").inner_text() == "2건", "court-record-2")
    if eerrs:
        bad.append(("empty-state-interactions-errors", list(eerrs)[:6]))
    ectx.close()

    # ---------------- 5차: 느린 응답 안내 · API 실패 오류 카드 ([다시 시도] · [검증된 스냅샷으로 계속 재판]) ----------------
    sctx = b.new_context(viewport={"width": 1440, "height": 1000})
    sp = sctx.new_page()
    serrs = []
    sp.on("pageerror", lambda e: serrs.append("pageerror " + str(e)))
    sp.goto(BASE + "/index.html", wait_until="networkidle"); sp.wait_for_timeout(500)
    # 1) 실시간 API v2: 응답이 영원히 안 오면 3초 뒤 느린 응답 안내
    sp.evaluate("() => { window.__origFetch = window.fetch; window.fetch = function(url){ if (String(url).indexOf('genrank.com/api/v2') >= 0) return new Promise(function(){}); return window.__origFetch.apply(window, arguments); }; }")
    sp.locator("#live-run").click()
    sp.wait_for_timeout(3300)
    slow_vis = sp.locator("#live-slow").is_visible()
    slow_txt = sp.locator("#live-slow").inner_text() if slow_vis else ""
    if not (slow_vis and "응답이 3초 이상 지연되고 있습니다" in slow_txt):
        bad.append(("live-slow-notice", slow_vis, slow_txt[:80]))
    # 2) 즉시 실패(오프라인/네트워크 오류) → 오류 카드 + 두 버튼
    sp.evaluate("() => { window.fetch = function(url){ if (String(url).indexOf('genrank.com/api/v2') >= 0) return Promise.reject(new TypeError('Failed to fetch')); return window.__origFetch.apply(window, arguments); }; }")
    sp.locator("#live-run").click(); sp.wait_for_timeout(600)
    card = sp.locator("#live-result .api-error-card")
    if card.count() < 1:
        bad.append(("live-error-card-missing",))
    else:
        if "다시 시도" not in card.inner_text() or "검증된 스냅샷으로 계속 재판" not in card.inner_text():
            bad.append(("live-error-card-buttons-text", card.inner_text()[:120]))
        if sp.locator("#live-result .api-error-card [data-live-retry]").count() < 1 or sp.locator("#live-result .api-error-card [data-act=restore]").count() < 1:
            bad.append(("live-error-card-buttons",))
        sp.locator("#live-result .api-error-card [data-act=restore]").click(); sp.wait_for_timeout(600)
        if sp.locator(".report-q").count() < 1:
            bad.append(("live-error-restore-report",))
    sp.screenshot(path="scratch/qa_live_error_card.png")
    if serrs:
        bad.append(("live-slow-interactions", serrs[:5]))
    sctx.close()

    # 3) 법정 사건 기록 불러오기 실패 → 오류 카드 → [다시 시도] 성공 / [검증된 스냅샷으로 계속 재판]
    fctx = b.new_context(viewport={"width": 1440, "height": 1000})
    fctx.add_init_script("""(() => { const orig = window.fetch.bind(window); window.__allowQ = false; window.fetch = function(url){ if (String(url).indexOf('assets/q/') >= 0 && !window.__allowQ) return Promise.reject(new TypeError('Failed to fetch')); return orig(url); }; })();""")
    fp = fctx.new_page(); ferrs = []
    fp.on("pageerror", lambda e: ferrs.append("pageerror " + str(e)))
    fp.on("console", lambda m: ferrs.append("console " + m.text) if m.type == "error" else None)
    fp.goto(BASE + "/index.html", wait_until="networkidle"); fp.wait_for_timeout(500)
    fp.locator('.case-chip').nth(1).click()
    fp.wait_for_timeout(800)
    cerr = fp.locator("#court-error .api-error-card")
    if cerr.count() < 1:
        bad.append(("court-error-card-missing",))
    else:
        txt = cerr.inner_text()
        if "사건 기록을 불러오지 못했습니다" not in txt or "다시 시도" not in txt or "검증된 스냅샷으로 계속 재판" not in txt:
            bad.append(("court-error-card-text", txt[:160]))
        fp.screenshot(path="scratch/qa_court_error_card.png")
        fp.evaluate("() => { window.__allowQ = true; }")
        fp.locator("#court-error [data-court-retry]").click()
        try:
            fp.wait_for_function("() => { const d = document.querySelector('#defendant'); return d && d.getAttribute('data-slug') === 'financial-insurance-best-general' && document.querySelectorAll('#witness-list .witness-card').length === 6 && document.querySelector('#court-error').hidden; }", timeout=8000)
        except Exception as e:
            bad.append(("court-retry-failed", str(e)[:90]))
    # 스냅샷으로 계속 재판 (다시 실패 후)
    fp.evaluate("() => { window.__allowQ = false; }")
    fp.locator('.case-chip').nth(2).click(); fp.wait_for_timeout(700)
    if fp.locator("#court-error [data-court-snapshot]").count() < 1:
        bad.append(("court-snapshot-btn-missing",))
    else:
        fp.evaluate("() => { window.__allowQ = true; }")
        fp.locator("#court-error [data-court-snapshot]").click()
        try:
            fp.wait_for_function("() => { const d = document.querySelector('#defendant'); return d && d.getAttribute('data-slug') === 'financial-insurance-best-general' && document.querySelectorAll('#witness-list .witness-card').length === 6 && document.querySelector('#court-error').hidden; }", timeout=8000)
        except Exception as e:
            bad.append(("court-snapshot-fallback-failed", str(e)[:90]))
    if ferrs:
        bad.append(("court-error-interactions", list(ferrs)[:5]))
    fctx.close()

    # 4) 법정 사건 기록 느린 응답(3초 이상) → #court-slow 안내
    gctx = b.new_context(viewport={"width": 1440, "height": 1000})
    gctx.add_init_script("""(() => { const orig = window.fetch.bind(window); window.fetch = function(url){ if (String(url).indexOf('assets/q/') >= 0) return new Promise(function(){}); return orig(url); }; })();""")
    gp = gctx.new_page()
    gp.goto(BASE + "/index.html", wait_until="domcontentloaded"); gp.wait_for_timeout(900)
    gp.locator('.case-chip').nth(1).click()
    gp.wait_for_timeout(3300)
    cslow = gp.locator("#court-slow")
    if not (cslow.is_visible() and "응답이 3초 이상 지연되고 있습니다" in cslow.inner_text()):
        bad.append(("court-slow-notice", cslow.is_visible()))
    gctx.close()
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
