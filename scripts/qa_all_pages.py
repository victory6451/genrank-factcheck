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
            if info["scenario"] < 4:
                problems.append("scenario<4")
        elif path.startswith("q/"):
            for k in ("actionBar", "receipt", "verifyLink", "qcross"):
                if info[k] < 1:
                    problems.append("missing " + k)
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
    mp.goto(BASE + "/q/services-health-dental--cheonan/index.html", wait_until="load")
    mp.screenshot(path="scratch/qa_mobile_question.png")
    mp.goto(BASE + "/index.html", wait_until="load")
    mp.locator("#categories").scroll_into_view_if_needed(); mp.wait_for_timeout(200)
    mp.screenshot(path="scratch/qa_mobile_categories.png")
    mp.goto(BASE + "/c/services-health-dental/index.html", wait_until="load")
    mp.locator("h3.sec-title").nth(3).scroll_into_view_if_needed(); mp.wait_for_timeout(200)
    mp.screenshot(path="scratch/qa_mobile_category_tables.png")
    mctx.close()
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
