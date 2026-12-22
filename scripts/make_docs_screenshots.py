"""docs/screenshots/ — 실제 모바일(390px)·데스크톱(1440px) 플레이테스트 스크린샷 생성.

사용: (site/ 를 8765 포트로 서빙한 뒤)
  python3 scripts/make_docs_screenshots.py [BASE]

생성 파일: docs/screenshots/{desktop_home,desktop_audit,desktop_reprompt,desktop_checkcard,
          desktop_simulator,desktop_cross,desktop_timeline,desktop_question_cross,
          mobile_home,mobile_audit,mobile_reprompt,mobile_checkcard,mobile_simulator,
          mobile_cross,mobile_timeline,mobile_question,mobile_category_history}.png
          + checkcard_dental.png (체크카드 캔버스를 PNG로 그대로 저장한 샘플 — 1520×2042)
"""
import base64
import os
import sys
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765"
OUT = os.path.join("docs", "screenshots")
os.makedirs(OUT, exist_ok=True)


def scroll_to(pg, selector, offset=-10):
    pg.evaluate(
        """(sel) => { const el = document.querySelector(sel); if (!el) return;
                     const y = el.getBoundingClientRect().top + window.scrollY - 14; window.scrollTo(0, y); }""",
        selector,
    )
    pg.wait_for_timeout(280)


def save_canvas_png(pg, path):
    data = pg.evaluate("document.querySelector('.cc-canvas').toDataURL('image/png')")
    with open(path, "wb") as f:
        f.write(base64.b64decode(data.split(",", 1)[1]))


with sync_playwright() as p:
    b = p.chromium.launch()

    # ---------------- 데스크톱 1440×1000 ----------------
    ctx = b.new_context(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)
    pg = ctx.new_page()
    pg.goto(BASE + "/index.html", wait_until="networkidle")
    pg.wait_for_timeout(900)
    pg.screenshot(path=os.path.join(OUT, "desktop_home.png"))

    pg.locator("[data-audit-example=dental]").click()
    pg.wait_for_timeout(900)
    scroll_to(pg, "#audit")
    pg.screenshot(path=os.path.join(OUT, "desktop_audit.png"))

    scroll_to(pg, "#reprompt")
    pg.screenshot(path=os.path.join(OUT, "desktop_reprompt.png"))

    scroll_to(pg, "#checkcard")
    pg.screenshot(path=os.path.join(OUT, "desktop_checkcard.png"))
    save_canvas_png(pg, os.path.join(OUT, "checkcard_dental.png"))

    pg.locator('[data-sim-filter="community"]').check()
    pg.wait_for_timeout(300)
    scroll_to(pg, "#simulator")
    pg.screenshot(path=os.path.join(OUT, "desktop_simulator.png"))
    pg.locator("#sim-reset").click()
    pg.wait_for_timeout(200)

    scroll_to(pg, "#cross")
    pg.screenshot(path=os.path.join(OUT, "desktop_cross.png"))

    scroll_to(pg, "#timeline")
    pg.screenshot(path=os.path.join(OUT, "desktop_timeline.png"))

    pg.goto(BASE + "/q/health-dental-best-wisdom-tooth/index.html", wait_until="networkidle")
    pg.wait_for_timeout(900)
    scroll_to(pg, ".qcross")
    pg.screenshot(path=os.path.join(OUT, "desktop_question_cross.png"))

    # 실시간 API v2: 3초 지연 안내 + CORS/네트워크 오류 카드 (안정성)
    pg.goto(BASE + "/index.html", wait_until="networkidle")
    pg.wait_for_timeout(500)
    pg.evaluate("() => { window.__origFetch = window.fetch; window.fetch = function(url){ if (String(url).indexOf('genrank.com/api/v2') >= 0) return new Promise(function(){}); return window.__origFetch.apply(window, arguments); }; }")
    pg.locator("#live-run").click()
    pg.wait_for_timeout(3300)
    scroll_to(pg, "#live-panel")
    pg.screenshot(path=os.path.join(OUT, "desktop_live_slow.png"))
    pg.evaluate("() => { window.fetch = function(url){ if (String(url).indexOf('genrank.com/api/v2') >= 0) return Promise.reject(new TypeError('Failed to fetch')); return window.__origFetch.apply(window, arguments); }; }")
    pg.locator("#live-run").click()
    pg.wait_for_timeout(700)
    scroll_to(pg, "#live-panel")
    pg.screenshot(path=os.path.join(OUT, "desktop_live_error.png"))
    ctx.close()

    # ---------------- 모바일 390×844 (iPhone급) ----------------
    mctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True)
    m = mctx.new_page()
    m.goto(BASE + "/index.html", wait_until="networkidle")
    m.wait_for_timeout(900)
    m.screenshot(path=os.path.join(OUT, "mobile_home.png"))

    m.locator("[data-audit-example=dental]").click()
    m.wait_for_timeout(900)
    scroll_to(m, "#audit")
    m.screenshot(path=os.path.join(OUT, "mobile_audit.png"))

    scroll_to(m, "#reprompt")
    m.screenshot(path=os.path.join(OUT, "mobile_reprompt.png"))

    scroll_to(m, "#checkcard")
    m.screenshot(path=os.path.join(OUT, "mobile_checkcard.png"))

    m.locator('[data-sim-filter="community"]').check()
    m.wait_for_timeout(300)
    scroll_to(m, "#simulator")
    m.screenshot(path=os.path.join(OUT, "mobile_simulator.png"))
    m.locator("#sim-reset").click()
    m.wait_for_timeout(200)

    scroll_to(m, "#cross")
    m.screenshot(path=os.path.join(OUT, "mobile_cross.png"))

    scroll_to(m, "#timeline")
    m.screenshot(path=os.path.join(OUT, "mobile_timeline.png"))

    m.goto(BASE + "/q/services-health-dental--cheonan/index.html", wait_until="networkidle")
    m.wait_for_timeout(900)
    scroll_to(m, ".qcross")
    m.screenshot(path=os.path.join(OUT, "mobile_question.png"))

    m.goto(BASE + "/c/services-health-dental/index.html", wait_until="networkidle")
    m.wait_for_timeout(300)
    m.evaluate("""() => { const hs = Array.from(document.querySelectorAll('h3.sec-title'));
                  const h = hs.find(x => x.innerText.indexOf('10') >= 0 && x.innerText.indexOf('순위 흐름') >= 0);
                  if (h) window.scrollTo(0, h.getBoundingClientRect().top + window.scrollY - 14); }""")
    m.wait_for_timeout(300)
    m.screenshot(path=os.path.join(OUT, "mobile_category_history.png"))

    sw = m.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
    print("mobile scrollWidth/clientWidth:", sw)

    # 모바일 오류 카드 (390px)
    m.goto(BASE + "/index.html", wait_until="networkidle")
    m.wait_for_timeout(500)
    m.evaluate("() => { window.__origFetch = window.fetch; window.fetch = function(url){ if (String(url).indexOf('genrank.com/api/v2') >= 0) return Promise.reject(new TypeError('Failed to fetch')); return window.__origFetch.apply(window, arguments); }; }")
    m.locator("#live-run").click()
    m.wait_for_timeout(700)
    scroll_to(m, "#live-panel")
    m.screenshot(path=os.path.join(OUT, "mobile_live_error.png"))
    sw2 = m.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
    print("mobile scrollWidth/clientWidth after error card:", sw2)
    mctx.close()
    b.close()

print("saved →", OUT, sorted(os.listdir(OUT)))
