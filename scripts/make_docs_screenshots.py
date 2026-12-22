"""docs/screenshots/ — 실제 모바일(390px)·데스크톱(1440px) 플레이테스트 스크린샷 생성 (5차: AI 추천 법정).

사용: (site/ 를 8765 포트로 서빙한 뒤)
  python3 scripts/make_docs_screenshots.py [BASE]

생성 파일:
  법정 5차 — desktop_home, desktop_court_witness, desktop_court_evidence, desktop_court_verdict,
             mobile_home, mobile_court_witness, mobile_court_evidence, mobile_court_verdict,
             verdict_dental.png (사건 판결문 1080×1350), verdict_dental_9x16.png (1080×1920)
  자료실 유지 — desktop_audit, desktop_reprompt, desktop_checkcard, desktop_simulator,
             desktop_cross, desktop_timeline, desktop_question_cross,
             mobile_audit, mobile_reprompt, mobile_checkcard, mobile_simulator,
             mobile_cross, mobile_timeline, mobile_question, mobile_category_history,
             checkcard_dental.png (1520×2042)
"""
import base64
import os
import sys
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765"
OUT = os.path.join("docs", "screenshots")
os.makedirs(OUT, exist_ok=True)


def scroll_to(pg, selector, offset=-14):
    pg.evaluate(
        """(sel) => { const el = document.querySelector(sel); if (!el) return;
                     const y = el.getBoundingClientRect().top + window.scrollY - 14; window.scrollTo(0, y); }""",
        selector,
    )
    pg.wait_for_timeout(280)


def save_canvas_png(pg, selector, path):
    data = pg.evaluate("(sel) => document.querySelector(sel).toDataURL('image/png')", selector)
    with open(path, "wb") as f:
        f.write(base64.b64decode(data.split(",", 1)[1]))


def run_court(pg, prefix, shot):
    """법정 3단계를 실제로 클릭해 가며 스크린샷과 판결문 PNG를 저장한다."""
    pg.locator("#court-start").click()
    pg.wait_for_function("() => document.querySelectorAll('#witness-list .witness-card.is-revealed').length === 6", timeout=6000)
    pg.wait_for_timeout(200)
    scroll_to(pg, "#court-flow")
    pg.screenshot(path=os.path.join(OUT, prefix + "court_witness.png"))
    pg.locator("#court-to-evidence").click()
    pg.wait_for_timeout(250)
    for k in ("cross", "vanish", "zeropub"):
        pg.locator('.evidence-btn[data-evidence="%s"]' % k).click()
        pg.wait_for_timeout(220)
    scroll_to(pg, "#court-step-2")
    pg.screenshot(path=os.path.join(OUT, prefix + "court_evidence.png"))
    pg.locator("#court-to-verdict").click()
    pg.wait_for_timeout(250)
    pg.locator('.verdict-btn[data-verdict="guilty"]').click()
    pg.wait_for_timeout(700)
    pg.wait_for_function("() => { const c = document.querySelector('#verdict-canvas'); return c && c.getAttribute('data-ready') === '1'; }", timeout=6000)
    scroll_to(pg, "#verdict-result")
    pg.screenshot(path=os.path.join(OUT, prefix + "court_verdict.png"))
    return shot


with sync_playwright() as p:
    b = p.chromium.launch()

    # ---------------- 데스크톱 1440×1000 ----------------
    ctx = b.new_context(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)
    pg = ctx.new_page()
    pg.goto(BASE + "/index.html", wait_until="networkidle")
    pg.wait_for_timeout(900)
    pg.screenshot(path=os.path.join(OUT, "desktop_home.png"))
    run_court(pg, "desktop_", None)
    # 판결문 PNG 샘플 (4:5 1080×1350, 9:16 1080×1920)
    save_canvas_png(pg, "#verdict-canvas", os.path.join(OUT, "verdict_dental.png"))
    pg.locator('.fmt-btn[data-fmt="story"]').click()
    pg.wait_for_timeout(500)
    save_canvas_png(pg, "#verdict-canvas", os.path.join(OUT, "verdict_dental_9x16.png"))
    pg.locator('.fmt-btn[data-fmt="feed"]').click()
    pg.wait_for_timeout(300)

    # 법정 자료실 — 복붙 감별기·재질문·체크카드·시뮬레이터·교차 오염·시계열
    pg.locator("[data-audit-example=dental]").click()
    pg.wait_for_timeout(900)
    scroll_to(pg, "#audit")
    pg.screenshot(path=os.path.join(OUT, "desktop_audit.png"))

    scroll_to(pg, "#reprompt")
    pg.screenshot(path=os.path.join(OUT, "desktop_reprompt.png"))

    scroll_to(pg, "#checkcard")
    pg.screenshot(path=os.path.join(OUT, "desktop_checkcard.png"))
    save_canvas_png(pg, ".cc-canvas", os.path.join(OUT, "checkcard_dental.png"))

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
    ctx.close()

    # ---------------- 모바일 390×844 (iPhone급) ----------------
    mctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True)
    m = mctx.new_page()
    m.goto(BASE + "/index.html", wait_until="networkidle")
    m.wait_for_timeout(900)
    m.screenshot(path=os.path.join(OUT, "mobile_home.png"))
    run_court(m, "mobile_", None)

    m.goto(BASE + "/index.html", wait_until="networkidle")
    m.wait_for_timeout(500)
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
    mctx.close()
    b.close()

print("saved →", OUT)
for f in sorted(os.listdir(OUT)):
    print(" ", f, os.path.getsize(os.path.join(OUT, f)))
