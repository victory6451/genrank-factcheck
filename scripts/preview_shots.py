from playwright.sync_api import sync_playwright
import sys, json, os
os.makedirs("scratch", exist_ok=True)
BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765"
out = {}
with sync_playwright() as p:
    b = p.chromium.launch()
    # Desktop
    pg = b.new_page(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)
    errs = []
    pg.on("console", lambda m: errs.append(("console", m.type, m.text)) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append(("pageerror", str(e))))
    pg.on("requestfailed", lambda r: errs.append(("reqfail", r.url)))
    pg.goto(BASE + "/index.html", wait_until="networkidle")
    pg.screenshot(path="preview_desktop.png")
    out["desktop_title"] = pg.title()
    out["desktop_h1"] = pg.locator(".lede").first.inner_text()[:120]
    # full desk top screenshot for QA
    pg.locator("#desk").scroll_into_view_if_needed()
    pg.wait_for_timeout(300)
    pg.screenshot(path="scratch/qa_desk_initial.png")
    # interaction: change category
    pg.select_option("#sel-cat", "services-financial-insurance")
    pg.wait_for_timeout(500)
    out["after_cat_q"] = pg.locator(".report-q").inner_text()
    out["after_cat_kicker"] = pg.locator(".report-head .kicker").inner_text()
    pg.screenshot(path="scratch/qa_insurance.png")
    # change question
    opts = pg.eval_on_selector("#sel-q", "el => Array.from(el.options).map(o=>o.value)")
    out["insurance_q_opts"] = opts
    if len(opts) > 1:
        pg.select_option("#sel-q", opts[1])
        pg.wait_for_timeout(400)
        out["after_q_change"] = pg.locator(".report-q").inner_text()
    # region cheonan + cat dental
    pg.select_option("#sel-cat", "services-health-dental")
    pg.select_option("#sel-region", "cheonan")
    pg.wait_for_timeout(500)
    out["cheonan_q"] = pg.locator(".report-q").inner_text()
    out["cheonan_verdict"] = pg.locator(".big-figure").first.inner_text()
    pg.screenshot(path="scratch/qa_cheonan_dental.png")
    # region with missing question
    pg.select_option("#sel-cat", "services-financial-insurance")
    pg.wait_for_timeout(400)
    out["missing_msg"] = pg.locator("#report-body").inner_text()[:160]
    out["hash"] = pg.evaluate("location.hash")
    out["errors"] = errs
    pg.close()

    # Mobile
    m = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True)
    m.goto(BASE + "/index.html", wait_until="networkidle")
    m.screenshot(path="preview_mobile.png")
    out["mobile_scroll_w"] = m.evaluate("document.documentElement.scrollWidth")
    out["mobile_client_w"] = m.evaluate("document.documentElement.clientWidth")
    m.locator("#desk").scroll_into_view_if_needed()
    m.wait_for_timeout(300)
    m.screenshot(path="scratch/qa_mobile_desk.png")
    m.close()

    # QA other pages
    pg = b.new_page(viewport={"width": 1440, "height": 1000})
    for path, name in [("/c/services-health-dental/index.html", "qa_category.png"), ("/q/services-health-dental--cheonan/index.html", "qa_question.png"), ("/r/cheonan/index.html", "qa_region.png"), ("/about/index.html", "qa_about.png"), ("/c/services-health-dental/index.html#", "qa_category_top.png")]:
        pg.goto(BASE + path, wait_until="networkidle")
        pg.screenshot(path="scratch/" + name)
    pg.close()
    b.close()
print(json.dumps(out, ensure_ascii=False, indent=1))
