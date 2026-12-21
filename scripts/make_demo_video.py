#!/usr/bin/env python3
"""GenRank 감별기 시연 영상(demo.mp4) 제작 스크립트.

  scratch/demo/webroot  : site/ 내용(심볼릭 링크) + 아웃트로 페이지(outro.html) 임시 웹루트
  로컬 HTTP 서버       : 127.0.0.1:8765 (쓰레드로 띄움)
  Playwright            : 1280x720 뷰포트, record_video_dir 로 장면 녹화(webm)
  ffmpeg                : 하단 한국어 자막(ASS, Pretendard) + 무음 오디오(anullsrc)
                          → H.264(yuv420p) MP4 (projects/genrank-factcheck/demo.mp4)

실행:
  cd projects/genrank-factcheck
  LD_LIBRARY_PATH=/workspace/sysroot/usr/lib/x86_64-linux-gnu python3 scripts/make_demo_video.py
    --reuse-raw   : 녹화를 건너뛰고 scratch/demo/record/raw.webm + marks.json 재사용(자막만 수정할 때)
"""
import argparse
import functools
import http.server
import json
import os
import shutil
import socketserver
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
SITE = PROJECT / "site"
DEMO_DIR = PROJECT / "scratch" / "demo"
WEBROOT = DEMO_DIR / "webroot"
REC_DIR = DEMO_DIR / "record"
FRAMES_DIR = DEMO_DIR / "frames"
FONTS_DIR = Path("/workspace/.fonts")
OUT_MP4 = PROJECT / "demo.mp4"
PORT = 8765
BASE = f"http://127.0.0.1:{PORT}"
W, H = 1280, 720
FPS_ANALYZE = 25

# ── 장면 타임라인 (T0 = 첫 화면 히어로가 안정된 순간, 초) ─────────────────────────
T_SCROLL_DESK = 4.80
T_SELECT_INSURANCE = 5.80
T_SELECT_Q = 7.70
T_REFRAME_VERDICT = 10.00
T_SELECT_DENTAL = 11.30
T_SELECT_CHEONAN = 11.95
T_HIGHLIGHT = 12.35
T_SCROLL_GPT = 17.60
T_SCROLL_BRIEF = 20.30
T_SCROLL_TAB = 23.00
T_SCROLL_CATEGORIES = 26.40
T_GOTO_ABOUT = 29.70
T_SCROLL_FOOTER = 32.30
T_GOTO_OUTRO = 34.40
T_END = 37.90

# 자막: (시작, 끝, 문장) — 모두 T0 기준 초
CAPTIONS = [
    (0.15, 2.45, "AI가 추천한 병원·보험, 그 근거는 공식 자료일까?"),
    (2.55, 4.80, "상업·블로그 92.3% · 공공·공식 2.4% → '광고·블로그 의존'"),
    (5.85, 7.75, "분야를 '보험'으로 바꾸면 → 공공·공식 3.1% 대 상업·블로그 90.6%"),
    (7.80, 10.95, "질문을 바꾸면 판정·게이지·AI 6곳 비교가 실시간으로 다시 계산"),
    (11.35, 12.95, "'분야 → 치과', '지역 → 천안시'로 바꾸면"),
    (12.95, 15.55, "공공·공식 0% 대 상업·블로그 100% — '광고·블로그 의존' 판정"),
    (15.55, 17.55, "인용 47건 중 공공·공식 0건 · AI 6곳 합의도도 7%에 그쳤습니다"),
    (17.70, 20.35, "AI 6곳 비교 — 같은 '천안 치과' 질문에도 인용 출처가 갈립니다"),
    (20.40, 22.95, "GPT=병원 자사 홈페이지 3건 · 네이버 AI 브리핑=블로그·카페·플랫폼 6건"),
    (23.30, 26.35, "네이버 AI 탭은 인용 20건 중 절반이 map.naver.com — 지도·플레이스 쏠림"),
    (27.50, 29.65, "분야 12 · 질문 74 · 지역 5 — 94개 정적 페이지로 검색에 노출"),
    (30.20, 32.25, "방법론 페이지 — 측정 주 2026-12-20, 분류 기준과 한계까지 모두 공개"),
    (32.75, 34.40, "출처: GenRank.com · AI 추천 결과는 품질·판매 순위가 아닙니다"),
    (34.75, 37.75, "광고인가, 근거인가 — AI 추천 감별기"),
]

SCROLL_JS = """
([y, ms]) => new Promise((res) => {
  y = Math.max(0, Math.min(y, document.documentElement.scrollHeight - window.innerHeight));
  const start = window.scrollY, dy = y - start, t0 = performance.now();
  if (Math.abs(dy) < 2) { window.scrollTo(0, y); res(); return; }
  const ease = (t) => t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
  function step(now) {
    const p = Math.min(1, (now - t0) / ms);
    window.scrollTo(0, start + dy * ease(p));
    if (p < 1) requestAnimationFrame(step); else res();
  }
  requestAnimationFrame(step);
})
"""

HIGHLIGHT_JS = """
() => {
  const main = document.querySelector('.verdict-main');
  if (!main) return false;
  if (!document.getElementById('demo-hl-style')) {
    const st = document.createElement('style');
    st.id = 'demo-hl-style';
    st.textContent = `
      .verdict-main.demo-hl { animation: demo-hl-pulse 1.15s ease-in-out infinite; }
      @keyframes demo-hl-pulse {
        0%, 100% { box-shadow: 0 0 0 3px #3182F6, 0 0 0 9px rgba(49,130,246,.20); }
        50%      { box-shadow: 0 0 0 3px #3182F6, 0 0 0 16px rgba(49,130,246,.06); }
      }`;
    document.head.appendChild(st);
  }
  main.classList.add('demo-hl');
  return true;
}
"""


# ──────────────────────────────────────────────────────────────────────────────
# 1) 임시 웹루트 + 로컬 HTTP 서버
# ──────────────────────────────────────────────────────────────────────────────
def prepare_webroot():
    if WEBROOT.exists():
        shutil.rmtree(WEBROOT)
    WEBROOT.mkdir(parents=True)
    for entry in SITE.iterdir():
        os.symlink(entry.resolve(), WEBROOT / entry.name)
    shutil.copy2(DEMO_DIR / "outro.html", WEBROOT / "outro.html")
    (WEBROOT / "fonts_otf").mkdir()
    for f in sorted(FONTS_DIR.glob("Pretendard-*.otf")):
        os.symlink(f.resolve(), WEBROOT / "fonts_otf" / f.name)


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def end_headers(self):
        # 아웃트로 폰트(OTF)를 브라우저 캐시에 담아 두어 장면 전환 시 글자 깜빡임을 없앤다
        if self.path.endswith((".otf", ".woff", ".woff2")):
            self.send_header("Cache-Control", "public, max-age=3600")
        super().end_headers()


def start_server():
    handler = functools.partial(QuietHandler, directory=str(WEBROOT))
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    for _ in range(50):
        try:
            urllib.request.urlopen(BASE + "/index.html", timeout=1).read(64)
            break
        except Exception:
            time.sleep(0.1)
    return httpd


# ──────────────────────────────────────────────────────────────────────────────
# 2) Playwright 녹화
# ──────────────────────────────────────────────────────────────────────────────
def record():
    from playwright.sync_api import sync_playwright

    REC_DIR.mkdir(parents=True, exist_ok=True)
    for f in REC_DIR.glob("*"):
        if f.is_file():
            f.unlink()

    marks = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--hide-scrollbars"])
        ctx = browser.new_context(
            viewport={"width": W, "height": H}, device_scale_factor=1,
            locale="ko-KR", reduced_motion="no-preference",
            record_video_dir=str(REC_DIR),
            record_video_size={"width": W, "height": H},
        )
        # 아웃트로 페이지를 한 번 미리 열어 폰트를 캐시에 올려 둔다(전환 순간 글자 안 보이는 현상 방지)
        warm = ctx.new_page()
        warm.goto(BASE + "/outro.html", wait_until="load")
        warm.evaluate("document.fonts.ready.then(() => true)")
        warm.wait_for_timeout(150)
        warm.close()

        pg = ctx.new_page()
        pg.goto(BASE + "/index.html", wait_until="networkidle")
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(350)
        T0 = time.time()

        def mark(name):
            marks.append({
                "t": round(time.time() - T0, 3), "name": name,
                "scrollY": pg.evaluate("Math.round(window.scrollY)"),
                "url": pg.url,
            })

        def at(t):
            while True:
                d = (T0 + t) - time.time()
                if d <= 0.002:
                    break
                pg.wait_for_timeout(max(1, min(150, int(d * 1000))))

        def smooth(y, ms):
            pg.evaluate(SCROLL_JS, [float(y), float(ms)])

        def top(sel, nth=0):
            return pg.evaluate(
                "([s, n]) => Math.round(document.querySelectorAll(s)[n].getBoundingClientRect().top + window.scrollY)",
                [sel, nth])

        mark("hero_ready")

        # ── 장면 1: 히어로 (0 ~ 4.8)
        at(T_SCROLL_DESK)
        mark("scroll_to_desk")
        smooth(top("#desk"), 750)

        # ── 장면 2: 감별 데스크 → 분야 '보험' → 질문 변경
        at(T_SELECT_INSURANCE)
        mark("select_insurance")
        pg.select_option("#sel-cat", "services-financial-insurance")

        at(T_SELECT_Q)
        opts = pg.eval_on_selector("#sel-q", "el => Array.from(el.options).map(o => o.value)")
        mark("select_q_child|" + json.dumps(opts, ensure_ascii=False))
        pg.select_option("#sel-q", opts[2])

        at(T_REFRAME_VERDICT)
        mark("reframe_verdict")
        smooth(top("#desk") + 70, 500)

        # ── 장면 3: 분야 '치과' → 지역 '천안시' → 판정 변화 강조
        at(T_SELECT_DENTAL)
        mark("select_dental")
        pg.select_option("#sel-cat", "services-health-dental")

        at(T_SELECT_CHEONAN)
        mark("select_cheonan")
        pg.select_option("#sel-region", "cheonan")

        at(T_HIGHLIGHT)
        mark("highlight_verdict|" + str(pg.evaluate(HIGHLIGHT_JS)))

        # ── 장면 4: AI 6곳 비교 카드 스크롤 (GPT → 네이버 AI 브리핑 → 네이버 AI 탭)
        at(T_SCROLL_GPT)
        mark("scroll_to_gpt")
        smooth(top(".ai-card", 0) - 80, 800)

        at(T_SCROLL_BRIEF)
        mark("scroll_to_naver_brief")
        smooth(top(".ai-card", 1) - 70, 500)

        at(T_SCROLL_TAB)
        mark("scroll_to_naver_tab")
        smooth(top(".ai-card", 5) - 70, 1100)

        # ── 장면 5: 분야별 → 방법론 → 고지
        at(T_SCROLL_CATEGORIES)
        mark("scroll_to_categories")
        smooth(top("#categories") + 20, 900)

        at(T_GOTO_ABOUT)
        mark("goto_about")
        pg.goto(BASE + "/about/index.html", wait_until="networkidle")

        at(T_SCROLL_FOOTER)
        mark("scroll_about_footer")
        smooth(pg.evaluate("document.documentElement.scrollHeight"), 800)

        # ── 장면 6: 아웃트로
        at(T_GOTO_OUTRO)
        mark("goto_outro")
        pg.goto(BASE + "/outro.html", wait_until="networkidle")

        at(T_END)
        mark("end")
        pg.wait_for_timeout(120)

        video = pg.video
        ctx.close()
        src = video.path()
        raw = REC_DIR / "raw.webm"
        shutil.move(str(src), str(raw))
        browser.close()

    (REC_DIR / "marks.json").write_text(json.dumps(marks, ensure_ascii=False, indent=1), encoding="utf-8")
    print("[record] raw:", raw)
    for m in marks:
        print("  %6.2fs  %s" % (m["t"], m["name"]))


# ──────────────────────────────────────────────────────────────────────────────
# 3) 타임라인 분석 (영상 시간 ↔ 스크립트 시간 정합)
# ──────────────────────────────────────────────────────────────────────────────
def analyze_timeline(raw_path):
    import numpy as np
    aw, ah = 320, 180
    cmd = ["ffmpeg", "-v", "error", "-i", str(raw_path), "-vf",
           f"fps={FPS_ANALYZE},scale={aw}:{ah}:flags=area", "-pix_fmt", "gray",
           "-f", "rawvideo", "-"]
    data = subprocess.run(cmd, capture_output=True, check=True).stdout
    frames = np.frombuffer(data, dtype=np.uint8).reshape(-1, ah, aw).astype(np.int16)
    n = len(frames)
    means = frames.reshape(n, -1).mean(axis=1)
    nonwhite = means < 250.0
    # 첫 히어로 프레임: 빈 흰 화면(mean≈255)이 아닌 프레임이 3장 연속 이어지는 첫 지점
    first_dark = None
    for k in range(n - 3):
        if nonwhite[k] and nonwhite[k + 1] and nonwhite[k + 2]:
            first_dark = k
            break
    if first_dark is None:
        raise RuntimeError("히어로 첫 프레임을 찾지 못했습니다.")
    t_first_dark = first_dark / FPS_ANALYZE
    # 히어로→데스크 스크롤 시작(T_SCROLL_DESK): 움직임이 3프레임 연속 이어지는 첫 지점
    # (폰트 교체 같은 한 프레임짜리 변동은 건너뛴다)
    diffs = np.abs(np.diff(frames, axis=0)).mean(axis=(1, 2))
    motion_idx = None
    for k in range(first_dark + 3, n - 3):
        if diffs[k] > 0.8 and diffs[k + 1] > 0.8 and diffs[k + 2] > 0.8:
            motion_idx = k + 1
            break
    if motion_idx is None:
        raise RuntimeError("스크롤 시작 프레임을 찾지 못했습니다.")
    t_motion = motion_idx / FPS_ANALYZE
    t0_video = t_motion - T_SCROLL_DESK
    # T0 직전까지 이어진 '안정된 히어로' 구간의 시작 프레임
    ref = frames[motion_idx - 2]
    hero_start = motion_idx - 2
    while hero_start - 1 >= first_dark and np.abs(frames[hero_start - 1] - ref).mean() < 0.25:
        hero_start -= 1
    t_hero_stable = hero_start / FPS_ANALYZE
    info = {
        "n_frames": n, "t_first_dark": round(t_first_dark, 3),
        "t_motion": round(t_motion, 3), "t0_video": round(t0_video, 3),
        "t_hero_stable": round(t_hero_stable, 3),
    }
    print("[timeline]", info)
    return info


# ──────────────────────────────────────────────────────────────────────────────
# 4) ASS 자막 작성 + ffmpeg 인코딩
# ──────────────────────────────────────────────────────────────────────────────
ASS_HEADER = """[Script Info]
Title: AI 추천 감별기 시연 영상 자막
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 720
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Pretendard,27,&H00FFFFFF,&H00FFFFFF,&H59191728,&H00191728,-1,0,0,0,100,100,0,0,3,12,0,2,60,60,26,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def ass_time(t):
    t = max(0.0, t)
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def write_ass(path, shift):
    lines = [ASS_HEADER]
    for a, b, text in CAPTIONS:
        lines.append("Dialogue: 0,%s,%s,Caption,,0,0,0,,{\\fad(160,140)}%s" % (ass_time(a + shift), ass_time(b + shift), text))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def encode(raw_path, trim_start, total):
    # 주의: webm을 -c copy로 자르면 키프레임 단위로 잘려 시간이 어긋난다.
    # 재인코딩 경로에서 -ss(입력 시킹)를 쓰면 프레임 단위로 정확히 잘린다.
    cmd = ["ffmpeg", "-y", "-v", "error", "-ss", f"{trim_start:.3f}", "-i", str(raw_path),
           "-f", "lavfi", "-t", f"{total:.3f}", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
           "-filter_complex",
           f"[0:v]fps=30,scale={W}:{H}:flags=lanczos,setsar=1,format=yuv420p,ass=filename=subs.ass:fontsdir={FONTS_DIR}[v]",
           "-map", "[v]", "-map", "1:a", "-t", f"{total:.3f}",
           "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-profile:v", "high", "-level", "4.0",
           "-pix_fmt", "yuv420p", "-r", "30", "-g", "60",
           "-c:a", "aac", "-b:a", "96k", "-ar", "48000", "-ac", "2",
           "-movflags", "+faststart", str(OUT_MP4)]
    subprocess.run(cmd, cwd=str(DEMO_DIR), check=True)
    print("[encode] ->", OUT_MP4)


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "format=duration,size,bit_rate:stream=index,codec_name,codec_type,width,height,r_frame_rate,pix_fmt,profile,sample_rate,channels",
                          "-of", "json", str(path)], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def extract_frames(times):
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    for f in FRAMES_DIR.glob("*.png"):
        f.unlink()
    outs = []
    for i, t in enumerate(times):
        p = FRAMES_DIR / f"frame_{i:02d}_{t:05.2f}s.png"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", str(OUT_MP4),
                        "-frames:v", "1", str(p)], check=True)
        outs.append(str(p))
    # 1초 간격 컨택트 시트
    sheet = FRAMES_DIR / "contact_sheet.png"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(OUT_MP4), "-vf",
                    "fps=1,scale=320:180,tile=6x8", "-frames:v", "1", str(sheet)], check=True)
    return outs, str(sheet)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reuse-raw", action="store_true")
    ap.add_argument("--only-analyze", action="store_true")
    args = ap.parse_args()

    raw = REC_DIR / "raw.webm"
    httpd = None
    if not args.reuse_raw and not args.only_analyze:
        prepare_webroot()
        httpd = start_server()
        try:
            record()
        finally:
            httpd.shutdown()
            httpd.server_close()
    if not raw.exists():
        sys.exit("raw.webm 이 없습니다. 먼저 녹화하세요.")

    info = analyze_timeline(raw)
    t0_video = info["t0_video"]
    trim_start = max(info["t_hero_stable"] + 0.02, t0_video - 0.30)
    trim_start = max(0.0, trim_start)
    raw_dur = float(probe(raw)["format"]["duration"])
    total = raw_dur - trim_start
    shift = t0_video - trim_start
    print(f"[plan] trim_start={trim_start:.3f}s shift={shift:.3f}s total={total:.3f}s")

    write_ass(DEMO_DIR / "subs.ass", shift)
    encode(raw, trim_start, total)
    print(json.dumps(probe(OUT_MP4), ensure_ascii=False, indent=1))

    # 핵심 프레임: 히어로(2.0s), 천안시·치과 판정(14.6s), AI 카드(21.2s / 24.8s), 방법론·고지(33.4s), 아웃트로(36.5s)
    key = [shift + t for t in (2.0, 14.6, 21.4, 24.9, 28.6, 33.4, 36.6)]
    outs, sheet = extract_frames(key)
    print("[frames]", *outs, sheet, sep="\n  ")


if __name__ == "__main__":
    main()
