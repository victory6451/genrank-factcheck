"""첫 화면·인터랙션·실시간 API v2·감별함 동작 검증 + 스크린샷.

사용: (site/ 를 8765 포트로 서빙한 뒤)
  python3 scripts/preview_shots.py [BASE]
환경변수 GENRANK_API_KEY 가 있으면 '--disable-web-security' 브라우저로
실시간 API v2 재조회 성공 경로까지 검증한다(키는 sessionStorage에만 주입, 출력·저장 없음).
"""
from playwright.sync_api import sync_playwright
import sys, json, os

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765"
os.makedirs("scratch", exist_ok=True)
out = {}


def new_desktop(browser, **kw):
    ctx = browser.new_context(viewport={"width": 1440, "height": 1000}, device_scale_factor=1, **kw)
    pg = ctx.new_page()
    errs = []
    pg.on("console", lambda m: errs.append(("console", m.type, m.text)) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append(("pageerror", str(e))))
    return ctx, pg, errs


with sync_playwright() as p:
    b = p.chromium.launch()

    # ---------- 1) 데스크톱 첫 화면 ----------
    ctx, pg, errs = new_desktop(b, permissions=["clipboard-read", "clipboard-write"])
    pg.goto(BASE + "/index.html", wait_until="networkidle")
    pg.wait_for_timeout(300)
    pg.screenshot(path="preview_desktop.png")
    out["desktop_title"] = pg.title()
    out["hero_h1"] = pg.locator("h1.court-title").inner_text()[:160]
    out["v5_court"] = pg.locator("#court").count()
    out["v5_case_chips"] = pg.locator(".case-chip").count()
    out["v5_case_options"] = pg.locator("#case-select option").count()
    out["v5_witness_cards"] = pg.locator(".witness-card").count()
    out["v5_witness_genrank_links"] = pg.locator('.witness-card a[href^="https://www.genrank.com"]').count()
    out["v5_evidence_btns"] = pg.locator(".evidence-btn").count()
    out["v5_verdict_btns"] = pg.locator(".verdict-btn").count()
    out["v5_stamp"] = pg.locator("#court-stamp").inner_text().replace("\n", " ")
    out["v5_court_start_box"] = pg.locator("#court-start").bounding_box()
    out["v5_court_start_in_first_screen"] = bool(pg.locator("#court-start").bounding_box() and pg.locator("#court-start").bounding_box()["y"] + pg.locator("#court-start").bounding_box()["height"] <= 1000)
    out["v5_docket"] = pg.locator("#court-docket").inner_text().replace("\n", " ")[:220]
    out["scenarios"] = pg.locator(".scenario-chip").count()
    out["gamham_visible_first_screen"] = pg.locator("#gamham").is_visible()
    out["gamham_box"] = pg.locator("#gamham").bounding_box()
    out["action_bar_count"] = pg.locator(".action-bar").count()
    out["receipt_count"] = pg.locator(".receipt").count()
    out["live_panel_count"] = pg.locator("#live-panel").count()
    out["audit_input"] = pg.locator("#audit-input").count()
    out["audit_box"] = pg.locator("#audit").bounding_box()
    out["cross_cards"] = pg.locator(".cross-card").count()
    out["gap_cards"] = pg.locator(".gap-card").count()
    out["qcross_count"] = pg.locator(".qcross").count()
    out["week_banner_hidden_today"] = pg.locator("#week-banner").get_attribute("hidden") is not None

    # ---------- 1a-1) 5차 AI 추천 법정: 재판 개정 → 증인 → 증거 → 판결 → 판결문 PNG ----------
    pg.locator("#court-start").click()
    pg.wait_for_function("() => document.querySelectorAll('#witness-list .witness-card.is-revealed').length === 6", timeout=6000)
    pg.wait_for_timeout(200)
    out["v5_flow_step1"] = pg.locator("#court-flow").get_attribute("data-step")
    out["v5_witness_revealed"] = pg.locator("#witness-list .witness-card.is-revealed").count()
    out["v5_witness_summary"] = pg.locator("#witness-summary").inner_text()
    pg.screenshot(path="scratch/qa_court_witness.png")
    pg.locator("#court-to-evidence").click(); pg.wait_for_timeout(250)
    for k in ("cross", "vanish", "zeropub"):
        pg.locator('.evidence-btn[data-evidence="%s"]' % k).click(); pg.wait_for_timeout(180)
    out["v5_evidence_shown"] = pg.locator("#evidence-list .evidence-card:not([hidden])").count()
    out["v5_evidence_summary"] = pg.locator("#evidence-summary").inner_text()
    out["v5_evidence_texts"] = pg.locator("#evidence-list .evidence-card:not([hidden]) .ev-body").all_inner_texts()[:6]
    pg.screenshot(path="scratch/qa_court_evidence.png")
    pg.locator("#court-to-verdict").click(); pg.wait_for_timeout(250)
    pg.locator('.verdict-btn[data-verdict="guilty"]').click(); pg.wait_for_timeout(700)
    out["v5_verdict_result"] = pg.locator("#verdict-result").inner_text().replace("\n", " ")[:260]
    out["v5_canvas_ready"] = pg.locator("#verdict-canvas").get_attribute("data-ready")
    out["v5_canvas_size"] = pg.evaluate("(() => { const c=document.querySelector('#verdict-canvas'); return [c.width,c.height]; })()")
    out["v5_share_line"] = pg.locator("#vd-share-line").inner_text()[:240]
    out["v5_record_count"] = pg.locator("#vr-count").inner_text()
    out["v5_record_items"] = pg.locator("#vr-list .vr-item").count()
    out["v5_record_storage"] = pg.evaluate("JSON.parse(localStorage.getItem('genrank_verdicts_v1')||'[]').length")
    pg.locator("#vd-copy").click(); pg.wait_for_timeout(300)
    out["v5_copy_toast"] = pg.locator("#toast").inner_text() if pg.locator("#toast").count() else ""
    try:
        out["v5_copy_clipboard_head"] = pg.evaluate("navigator.clipboard.readText()")[:120]
    except Exception as e:
        out["v5_copy_clipboard_head"] = "read-failed:" + str(e)[:60]
    pg.locator("#vd-appeal").click(); pg.wait_for_timeout(300)
    out["v5_appeal_toast"] = pg.locator("#toast").inner_text() if pg.locator("#toast").count() else ""
    try:
        with pg.expect_download(timeout=6000) as dl:
            pg.locator("#vd-download").click()
        d = dl.value
        out["v5_download_name"] = d.suggested_filename
        d.save_as("scratch/verdict_download_test.png")
        out["v5_download_bytes"] = os.path.getsize("scratch/verdict_download_test.png")
    except Exception as e:
        out["v5_download_err"] = str(e)[:160]
    pg.locator('.fmt-btn[data-fmt="story"]').click(); pg.wait_for_timeout(400)
    out["v5_canvas_story_size"] = pg.evaluate("(() => { const c=document.querySelector('#verdict-canvas'); return [c.width,c.height]; })()")
    pg.locator('.fmt-btn[data-fmt="feed"]').click(); pg.wait_for_timeout(300)
    pg.locator("#court-flow").scroll_into_view_if_needed(); pg.wait_for_timeout(200)
    pg.screenshot(path="scratch/qa_court_verdict.png")
    # 사건 전환: 보험 가입(유죄) → 변호사 선임(집행유예) → 드롭다운 정형외과(무죄)
    pg.locator('.case-chip').nth(1).click()
    pg.wait_for_function("() => { const d=document.querySelector('#defendant'); return d && d.getAttribute('data-slug')==='financial-insurance-best-general' && document.querySelectorAll('#witness-list .witness-card').length===6; }", timeout=8000)
    out["v5_chip_insurance"] = pg.locator("#court-stamp").inner_text().replace("\n", " ")
    pg.locator('.case-chip').nth(3).click()
    pg.wait_for_function("() => { const d=document.querySelector('#defendant'); return d && d.getAttribute('data-slug')==='lawyers-car-accident-compensation-claims-ko' && document.querySelectorAll('#witness-list .witness-card').length===6; }", timeout=8000)
    out["v5_chip_lawyer"] = pg.locator("#court-stamp").inner_text().replace("\n", " ")
    pg.select_option("#case-select", "orthopedic-clinics-sports-injuries-ko")
    pg.wait_for_function("() => { const d=document.querySelector('#defendant'); return d && d.getAttribute('data-slug')==='orthopedic-clinics-sports-injuries-ko' && document.querySelectorAll('#witness-list .witness-card').length===6; }", timeout=8000)
    out["v5_select_ortho"] = pg.locator("#court-stamp").inner_text().replace("\n", " ")
    # 기본 사건(사랑니 치과)으로 되돌리기 (이후 감별 데스크·자료실 테스트는 기본 사건 기준)
    pg.locator('.case-chip').nth(0).click()
    pg.wait_for_function("() => { const d=document.querySelector('#defendant'); return d && d.getAttribute('data-slug')==='health-dental-best-wisdom-tooth' && document.querySelectorAll('#witness-list .witness-card').length===6; }", timeout=8000)
    pg.wait_for_timeout(300)

    # ---------- 1a-2) 4차 고도화: 반박 재질문 · 체크카드 PNG · 반박 효과 시뮬레이터 ----------
    pg.wait_for_function("() => { const c = document.querySelector('.cc-canvas'); return c && c.getAttribute('data-ready') === '1'; }", timeout=8000)
    out["v4_reprompt_cards"] = pg.locator("#reprompt .rp-card").count()
    out["v4_reprompt_badges"] = pg.locator("#reprompt .rp-badge").all_inner_texts()[:1]
    out["v4_reprompt_blocked"] = pg.locator("#reprompt .rp-blocked").inner_text().replace("\n", " ")
    out["v4_reprompt_prompt1_head"] = pg.locator("#reprompt .rp-text").first.inner_text()[:140]
    out["v4_reprompt_prompt2_head"] = pg.locator("#reprompt .rp-text").nth(1).inner_text()[:140]
    out["v4_reprompt_prompt3_head"] = pg.locator("#reprompt .rp-text").nth(2).inner_text()[:140]
    out["v4_checkcard_ready"] = pg.locator(".cc-canvas").get_attribute("data-ready")
    out["v4_checkcard_size"] = pg.evaluate("(() => { const c=document.querySelector('.cc-canvas'); return [c.width,c.height]; })()")
    out["v4_checkcard_pixel_alpha"] = pg.evaluate("(() => { const c=document.querySelector('.cc-canvas'); return c.getContext('2d').getImageData(5,5,1,1).data[3]; })()")
    out["v4_checkcard_questions"] = pg.locator(".cc-q-list li").all_inner_texts()
    out["v4_sim_headline_initial"] = pg.locator("#sim-result .sim-headline").inner_text()
    pg.locator('[data-sim-filter="community"]').check(); pg.wait_for_timeout(250)
    out["v4_sim_after_blog_off"] = pg.locator("#sim-result .sim-headline").inner_text()
    out["v4_sim_models_after"] = pg.locator("#sim-result .sim-model-row").all_inner_texts()
    pg.locator('[data-sim-filter="publicmedia"]').check(); pg.wait_for_timeout(250)
    out["v4_sim_after_public_only"] = pg.locator("#sim-result .sim-headline").inner_text()
    pg.locator("#sim-reset").click(); pg.wait_for_timeout(250)
    pg.locator("#reprompt [data-copy-el]").first.click(); pg.wait_for_timeout(300)
    out["v4_reprompt_copy_toast"] = pg.locator("#toast").inner_text() if pg.locator("#toast").count() else ""
    try:
        out["v4_reprompt_clipboard_head"] = pg.evaluate("navigator.clipboard.readText()")[:100]
    except Exception as e:
        out["v4_reprompt_clipboard_head"] = "read-failed:" + str(e)[:60]
    try:
        with pg.expect_download(timeout=6000) as dl:
            pg.locator("[data-cc-download]").click()
        d = dl.value
        out["v4_checkcard_download_name"] = d.suggested_filename
        d.save_as("scratch/checkcard_download_test.png")
        out["v4_checkcard_download_bytes"] = os.path.getsize("scratch/checkcard_download_test.png")
    except Exception as e:
        out["v4_checkcard_download_err"] = str(e)[:160]

    # ---------- 1b) 복붙 즉시 감별기: 예시 2개 + 링크 없는 답변 + 직접 입력 ----------
    pg.locator("[data-audit-example=dental]").click(); pg.wait_for_timeout(800)
    out["audit_dental_badge"] = pg.locator("#audit-result .signal-badge").first.inner_text()
    out["audit_dental_headline"] = pg.locator("#audit-result .audit-headline").inner_text()
    out["audit_dental_domains"] = pg.locator("#audit-result .audit-domains").inner_text().replace("\n", " ")[:220]
    out["audit_dental_actions"] = pg.locator("#audit-result .audit-actions").inner_text().replace("\n", " | ")[:200]
    out["audit_dental_cited"] = pg.locator("#audit-result").inner_text().count("GenRank.com 실측 인용에도")
    out["v4_audit_reprompt_cards"] = pg.locator("#reprompt-audit .rp-card").count()
    out["v4_audit_reprompt_badge"] = pg.locator("#reprompt-audit .rp-badge").first.inner_text()
    pg.locator("#audit").scroll_into_view_if_needed(); pg.wait_for_timeout(200)
    pg.screenshot(path="scratch/qa_audit_dental.png")
    pg.locator("[data-audit-example=insurance]").click(); pg.wait_for_timeout(800)
    out["audit_ins_badge"] = pg.locator("#audit-result .signal-badge").first.inner_text()
    out["audit_ins_headline"] = pg.locator("#audit-result .audit-headline").inner_text()
    out["audit_ins_actions"] = pg.locator("#audit-result .audit-actions").inner_text().replace("\n", " | ")[:200]
    pg.locator("#audit").scroll_into_view_if_needed(); pg.wait_for_timeout(200)
    pg.screenshot(path="scratch/qa_audit_insurance.png")
    pg.fill("#audit-input", "사랑니 발치 잘하는 치과는 어디인가요? 가까운 동네 치과에서 상담받아 보세요. 링크는 따로 없습니다.")
    pg.locator("#audit-run").click(); pg.wait_for_timeout(700)
    out["audit_nolink_headline"] = pg.locator("#audit-result .audit-headline").inner_text()
    out["audit_nolink_badge"] = pg.locator("#audit-result .signal-badge").first.inner_text()
    reqs = []
    pg.on("request", lambda r: reqs.append(r.url))
    pg.fill("#audit-input", "치과 추천: [hira.or.kr](https://www.hira.or.kr/x) 그리고 blog.naver.com/foo")
    pg.locator("#audit-run").click(); pg.wait_for_timeout(700)
    out["audit_input_links"] = pg.locator("#audit-result .audit-headline").inner_text()
    out["audit_requests_after_input"] = [u for u in reqs if "127.0.0.1" not in u][:5]
    reqs.clear()

    # 첫 화면 아래 요소 스크린샷
    pg.locator(".action-bar").first.scroll_into_view_if_needed(); pg.wait_for_timeout(200)
    pg.screenshot(path="scratch/qa_action_bar.png")
    pg.locator(".receipt").first.scroll_into_view_if_needed(); pg.wait_for_timeout(200)
    pg.screenshot(path="scratch/qa_receipt.png")
    pg.locator("#live-panel").scroll_into_view_if_needed(); pg.wait_for_timeout(200)
    pg.screenshot(path="scratch/qa_live_panel.png")

    # ---------- 2) 내 감별함 저장 (/api 저장 버튼) ----------
    pg.locator(".action-bar [data-act=save]").first.scroll_into_view_if_needed()
    pg.locator(".action-bar [data-act=save]").first.click()
    pg.wait_for_timeout(400)
    out["gamham_count_after_save"] = pg.locator("#gamham-count").inner_text()
    out["gamham_items"] = pg.locator(".gamham-item").count()
    out["gamham_item_1"] = pg.locator(".gamham-item").first.inner_text()[:200]
    out["gamham_storage_len"] = pg.evaluate("JSON.parse(localStorage.getItem('genrank_gamham_v1')||'[]').length")
    out["toast_after_save"] = pg.locator("#toast").inner_text() if pg.locator("#toast").count() else ""

    # 새로고침 후에도 유지되는지(다시 찾아올 이유)
    pg.reload(wait_until="networkidle"); pg.wait_for_timeout(300)
    out["gamham_count_after_reload"] = pg.locator("#gamham-count").inner_text()
    pg.locator("#gamham").scroll_into_view_if_needed(); pg.wait_for_timeout(200)
    pg.screenshot(path="scratch/qa_gamham_saved.png")

    # ---------- 3) 시나리오 칩 → 질문 전환 ----------
    pg.locator(".scenario-chip").nth(4).click()  # 천안 치과 예약 전
    pg.wait_for_timeout(700)
    out["after_chip_q"] = pg.locator(".report-q").inner_text()
    out["after_chip_kicker"] = pg.locator(".report-head .kicker").inner_text()
    out["hash_after_chip"] = pg.evaluate("location.hash")
    out["receipt_after_chip"] = pg.locator(".receipt-title").inner_text()

    # ---------- 4) 분야 변경 → 액션 바 공식 링크 교체 ----------
    pg.select_option("#sel-region", "national")
    pg.select_option("#sel-cat", "services-financial-insurance")
    pg.wait_for_timeout(700)
    out["insurance_q"] = pg.locator(".report-q").inner_text()
    out["insurance_verify_links"] = pg.locator(".action-bar .verify-link").all_inner_texts()
    out["insurance_receipt"] = pg.locator(".receipt").inner_text()[:260]
    pg.locator(".action-bar").first.scroll_into_view_if_needed(); pg.wait_for_timeout(200)
    pg.screenshot(path="scratch/qa_insurance_action.png")

    # ---------- 5) 팩트체크 요약 복사 ----------
    pg.locator(".action-bar [data-act=copy]").first.click()
    pg.wait_for_timeout(400)
    out["toast_after_copy"] = pg.locator("#toast").inner_text() if pg.locator("#toast").count() else ""
    try:
        clip = pg.evaluate("navigator.clipboard.readText()")
        out["clipboard_head"] = clip[:120]
    except Exception as e:
        out["clipboard_head"] = "read-failed:" + str(e)[:80]

    # ---------- 6) 실시간 패널: 키 없이 실패 안내 + 스냅샷 폴백 ----------
    pg.locator("#live-panel").scroll_into_view_if_needed()
    pg.locator("#live-run").click()
    pg.wait_for_timeout(2500)
    out["live_nokey_status"] = pg.locator("#live-status").inner_text()[:300]
    out["live_nokey_status_class"] = pg.locator("#live-status").get_attribute("class")
    out["live_nokey_report_still"] = pg.locator(".report-q").inner_text()
    pg.screenshot(path="scratch/qa_live_nokey_error.png")

    # ---------- 7) 없는 지역 조합 안내 ----------
    pg.select_option("#sel-cat", "services-legal-realestate")
    pg.wait_for_timeout(600)
    out["missing_combo_or_q"] = pg.locator("#report-body").inner_text()[:120]
    out["desktop_errors"] = list(errs)
    ctx.close()

    # ---------- 8) 실시간 API v2 성공 경로(키 있을 때, 웹 보안 비활성 브라우저로 CORS 없이 검증) ----------
    key = os.environ.get("GENRANK_API_KEY", "").strip()
    if key:
        b2 = p.chromium.launch(args=["--disable-web-security", "--disable-features=IsolateOrigins,site-per-process"])
        ctx2, pg2, errs2 = new_desktop(b2)
        pg2.add_init_script("try{sessionStorage.setItem('genrank_api_key', %s);}catch(e){}" % json.dumps(key))
        pg2.goto(BASE + "/index.html", wait_until="networkidle")
        pg2.wait_for_timeout(400)
        out["live_key_input_filled"] = pg2.evaluate("(document.getElementById('live-key')||{}).value ? document.getElementById('live-key').value.length : 0")
        pg2.locator("#live-panel").scroll_into_view_if_needed()
        pg2.locator("#live-run").click()
        pg2.wait_for_timeout(4500)
        out["live_success_status"] = pg2.locator("#live-status").inner_text()[:400]
        out["live_success_class"] = pg2.locator("#live-status").get_attribute("class")
        out["live_banner"] = pg2.locator(".live-banner").inner_text()[:300] if pg2.locator(".live-banner").count() else ""
        out["live_summary_after"] = pg2.locator(".big-figure").first.inner_text()
        pg2.locator(".live-banner").scroll_into_view_if_needed(); pg2.wait_for_timeout(200)
        pg2.screenshot(path="scratch/qa_live_success.png")

        pg2.locator("[data-live=rankings]").click(); pg2.wait_for_timeout(2500)
        out["live_rankings_status"] = pg2.locator("#live-status").inner_text()[:160]
        out["live_rankings_result"] = pg2.locator("#live-result").inner_text()[:200]
        pg2.locator("#live-result").scroll_into_view_if_needed(); pg2.wait_for_timeout(200)
        pg2.screenshot(path="scratch/qa_live_rankings.png")

        pg2.locator("[data-live=models]").click(); pg2.wait_for_timeout(2500)
        out["live_models_status"] = pg2.locator("#live-status").inner_text()[:160]
        out["live_models_result"] = pg2.locator("#live-result").inner_text()[:200]

        pg2.locator("[data-live=regions]").click(); pg2.wait_for_timeout(2500)
        out["live_regions_status"] = pg2.locator("#live-status").inner_text()[:160]
        out["live_regions_result"] = pg2.locator("#live-result").inner_text()[:200]

        # 스냅샷으로 되돌리기
        pg2.locator(".live-banner [data-act=restore]").click(); pg2.wait_for_timeout(600)
        out["restored_banner_gone"] = pg2.locator(".live-banner").count() == 0
        out["restored_status"] = pg2.locator("#live-status").inner_text()[:120]

        # 해시 live=1 자동 재조회 (새 페이지로 열어 initHome부터 실행)
        pg3 = ctx2.new_page()
        pg3.goto(BASE + "/index.html#cat=services-health-dental&region=national&q=health-dental-best-wisdom-tooth&live=1", wait_until="load")
        pg3.wait_for_timeout(4500)
        out["hash_live_auto_status"] = pg3.locator("#live-status").inner_text()[:200]
        out["hash_live_banner"] = pg3.locator(".live-banner").count()
        pg3.close()
        out["live2_errors"] = list(errs2)
        ctx2.close(); b2.close()
    else:
        out["live_key_test"] = "GENRANK_API_KEY 없음 — 성공 경로 생략"

    # ---------- 8b) 새 측정 주 자동 알림 배너 (현재 날짜를 2026-12-28로 고정) ----------
    try:
        ctxb = b.new_context(viewport={"width": 1440, "height": 900})
        pgb = ctxb.new_page()
        pgb.add_init_script("""(() => { const RealDate = Date; const fixed = new RealDate('2026-12-28T09:00:00+09:00').getTime();
          class MockDate extends RealDate { constructor(...a) { if (a.length === 0) super(fixed); else super(...a); } static now() { return fixed; } }
          window.Date = MockDate; })();""")
        pgb.goto(BASE + "/index.html", wait_until="networkidle"); pgb.wait_for_timeout(400)
        out["week_banner_future_hidden_attr"] = pgb.locator("#week-banner").get_attribute("hidden")
        out["week_banner_future_text"] = pgb.locator("#week-banner").inner_text()[:220] if pgb.locator("#week-banner").get_attribute("hidden") is None else ""
        pgb.screenshot(path="scratch/qa_week_banner.png")
        if pgb.locator("#week-refresh").count():
            pgb.locator("#week-refresh").click(); pgb.wait_for_timeout(2500)
            out["week_banner_refresh_status"] = pgb.locator("#live-status").inner_text()[:140]
        ctxb.close()
    except Exception as e:
        out["week_banner_error"] = str(e)[:200]

    # ---------- 9) 단독 질문 페이지 · 분야 · 지역 페이지 ----------
    ctx3, pg3, errs3 = new_desktop(b)
    pg3.goto(BASE + "/q/health-dental-best-wisdom-ttooth/index.html", wait_until="domcontentloaded") if False else None
    pg3.goto(BASE + "/q/health-dental-best-wisdom-tooth/index.html", wait_until="networkidle")
    out["q_action_bar"] = pg3.locator(".action-bar").count()
    out["q_receipt"] = pg3.locator(".receipt").count()
    out["q_live_btn_href"] = pg3.locator(".action-bar [data-act=live-link]").get_attribute("href")
    pg3.locator(".action-bar [data-act=save]").click(); pg3.wait_for_timeout(500)
    out["q_save_toast"] = pg3.locator("#toast").inner_text() if pg3.locator("#toast").count() else ""
    out["q_save_storage"] = pg3.evaluate("JSON.parse(localStorage.getItem('genrank_gamham_v1')||'[]').length")
    pg3.locator(".action-bar").scroll_into_view_if_needed(); pg3.wait_for_timeout(200)
    pg3.screenshot(path="scratch/qa_question_page_action.png")

    pg3.goto(BASE + "/c/services-health-dental/index.html", wait_until="networkidle")
    out["c_verify_panel"] = pg3.locator(".verify-panel").count()
    out["c_genrank_links"] = pg3.locator('a[href^="https://www.genrank.com"]').count()
    pg3.goto(BASE + "/r/cheonan/index.html", wait_until="networkidle")
    out["r_verify_panel"] = pg3.locator(".verify-panel").count()
    out["r_genrank_region_link"] = pg3.locator('a[href="https://www.genrank.com/ko-kr/r/cheonan"]').count()
    out["r_genrank_cat_region_links"] = pg3.locator('a[href^="https://www.genrank.com/ko-kr/c/"][href$="/r/cheonan"]').count()
    pg3.goto(BASE + "/regions/index.html", wait_until="networkidle")
    out["regions_genrank_links"] = pg3.locator('a[href^="https://www.genrank.com/ko-kr/r/"]').count()
    pg3.goto(BASE + "/about/index.html", wait_until="networkidle")
    out["about_genrank_sections"] = pg3.evaluate("document.querySelector('main').innerText.includes('실시간 API v2 재조회') && document.querySelector('main').innerText.includes('genrank_api.py')")
    out["about_v3_section"] = pg3.evaluate("document.querySelector('main').innerText.includes('09 · NEW IN V3') && document.querySelector('main').innerText.includes('교차 오염') && document.querySelector('main').innerText.includes('weekly-genrank-refresh.yml')")
    out["about_v4_section"] = pg3.evaluate("document.querySelector('main').innerText.includes('10 · NEW IN V4') && document.querySelector('main').innerText.includes('반박 재질문 생성기') && document.querySelector('main').innerText.includes('체크카드') && document.querySelector('main').innerText.includes('반박 효과 시뮬레이터')")
    out["static_errors"] = list(errs3)
    ctx3.close()

    # ---------- 10) 모바일 ----------
    mctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True)
    m = mctx.new_page()
    merrs = []
    m.on("pageerror", lambda e: merrs.append(str(e)))
    m.goto(BASE + "/index.html", wait_until="networkidle"); m.wait_for_timeout(300)
    m.screenshot(path="preview_mobile.png")
    out["mobile_scroll_w"] = m.evaluate("document.documentElement.scrollWidth")
    out["mobile_client_w"] = m.evaluate("document.documentElement.clientWidth")
    out["mobile_court_start_box"] = m.locator("#court-start").bounding_box()
    out["mobile_court_start_in_first_screen"] = bool(out["mobile_court_start_box"] and out["mobile_court_start_box"]["y"] + out["mobile_court_start_box"]["height"] <= 844)
    m.locator("#court-start").click()
    m.wait_for_function("() => document.querySelectorAll('#witness-list .witness-card.is-revealed').length === 6", timeout=6000)
    m.wait_for_timeout(200)
    out["mobile_court_witness_revealed"] = m.locator("#witness-list .witness-card.is-revealed").count()
    m.screenshot(path="scratch/qa_mobile_court_witness.png")
    m.locator("#court-to-evidence").click(); m.wait_for_timeout(200)
    for k in ("cross", "vanish", "zeropub"):
        m.locator('.evidence-btn[data-evidence="%s"]' % k).click(); m.wait_for_timeout(180)
    out["mobile_court_evidence"] = m.locator("#evidence-list .evidence-card:not([hidden])").count()
    m.screenshot(path="scratch/qa_mobile_court_evidence.png")
    m.locator("#court-to-verdict").click(); m.wait_for_timeout(200)
    m.locator('.verdict-btn[data-verdict="guilty"]').click(); m.wait_for_timeout(600)
    out["mobile_court_canvas_ready"] = m.locator("#verdict-canvas").get_attribute("data-ready")
    out["mobile_court_verdict_result"] = m.locator("#verdict-result").inner_text().replace("\n", " ")[:140]
    sw, cw = m.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
    out["mobile_court_after_verdict_w"] = [sw, cw]
    m.locator("#verdict-result").scroll_into_view_if_needed(); m.wait_for_timeout(200)
    m.screenshot(path="scratch/qa_mobile_court_result.png")
    m.locator("#verdict-doc").scroll_into_view_if_needed(); m.wait_for_timeout(200)
    m.screenshot(path="scratch/qa_mobile_court_doc.png")
    m.reload(wait_until="networkidle"); m.wait_for_timeout(400)
    out["mobile_court_record_after_reload"] = m.locator("#vr-count").inner_text()
    out["mobile_gamham"] = m.locator("#gamham").is_visible()
    out["mobile_gamham_sample_btn"] = m.locator("#gamham [data-gm=sample-add]").count()
    out["mobile_reprompt_cards"] = m.locator("#reprompt .rp-card").count()
    out["mobile_checkcard_ready"] = m.locator(".cc-canvas").get_attribute("data-ready")
    out["mobile_sim_toggles"] = m.locator("[data-sim-filter]").count()
    m.locator("[data-audit-example=dental]").click(); m.wait_for_timeout(800)
    m.locator("#audit").scroll_into_view_if_needed(); m.wait_for_timeout(200)
    m.screenshot(path="scratch/qa_mobile_audit.png")
    out["mobile_audit_badge"] = m.locator("#audit-result .signal-badge").first.inner_text()
    sw, cw = m.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
    out["mobile_after_audit_w"] = [sw, cw]
    m.locator(".action-bar").first.scroll_into_view_if_needed(); m.wait_for_timeout(200)
    m.screenshot(path="scratch/qa_mobile_action_bar.png")
    m.locator(".receipt").first.scroll_into_view_if_needed(); m.wait_for_timeout(200)
    m.screenshot(path="scratch/qa_mobile_receipt.png")
    m.locator("#live-panel").scroll_into_view_if_needed(); m.wait_for_timeout(200)
    m.screenshot(path="scratch/qa_mobile_live_panel.png")
    sw = m.evaluate("document.documentElement.scrollWidth"); cw = m.evaluate("document.documentElement.clientWidth")
    out["mobile_scroll_w_after_scroll"] = [sw, cw]
    out["mobile_errors"] = merrs
    mctx.close()
    b.close()

print(json.dumps(out, ensure_ascii=False, indent=1))
