import os, sys, json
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
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1440, "height": 900})
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("requestfailed", lambda r: errs.append("reqfail " + r.url) if "site-data.json" not in r.url else None)
    for i, path in enumerate(files):
        pg.goto(BASE + "/" + path, wait_until="load")
        info = pg.evaluate("""() => ({
            title: document.title, h1: document.querySelectorAll('h1').length,
            desc: (document.querySelector('meta[name=description]')||{}).content || '',
            og: (document.querySelector('meta[property="og:image"]')||{}).content || '',
            bodyLen: document.body.innerText.length,
            sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth
        })""")
        if not info["title"] or info["h1"] != 1 or not info["desc"] or not info["og"] or info["bodyLen"] < 300 or info["sw"] > info["cw"] + 1:
            bad.append((path, info))
        if errs:
            bad.append((path, "errors", list(errs))); errs.clear()
    ctx.close()
    # mobile overflow sample
    mctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, device_scale_factor=2)
    mp = mctx.new_page()
    for path in ["index.html", "c/services-health-dental/index.html", "q/health-dental-best-wisdom-tooth/index.html", "q/services-health-dental--cheonan/index.html", "r/cheonan/index.html", "about/index.html", "regions/index.html"]:
        mp.goto(BASE + "/" + path, wait_until="load")
        sw, cw = mp.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
        if sw > cw + 1: bad.append(("mobile-overflow", path, sw, cw))
    mp.goto(BASE + "/q/services-health-dental--cheonan/index.html", wait_until="load")
    mp.screenshot(path="scratch/qa_mobile_question.png")
    mp.goto(BASE + "/index.html", wait_until="load")
    mp.locator("#categories").scroll_into_view_if_needed(); mp.wait_for_timeout(200)
    mp.screenshot(path="scratch/qa_mobile_categories.png")
    mp.goto(BASE + "/c/services-health-dental/index.html", wait_until="load")
    mp.locator("h3.sec-title").nth(3).scroll_into_view_if_needed(); mp.wait_for_timeout(200)
    mp.screenshot(path="scratch/qa_mobile_category_tables.png")
    b.close()
print("pages checked:", len(files), "problems:", len(bad))
for x in bad[:15]: print(json.dumps(x, ensure_ascii=False)[:400])
