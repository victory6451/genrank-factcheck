#!/usr/bin/env python3
"""빌드된 HTML·site-data.json에 실제로 쓰인 글자만 남겨 웹폰트를 서브셋한다(woff).
사용 글리프: 사이트 HTML 전체 + assets/site-data.json + assets/app.js + 기본 ASCII·문장부호.
토스·핀테크 스타일 — Pretendard 5굵기(400/500/600/700/800)."""
import glob, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
OUT = os.path.join(SITE, "assets", "fonts")
os.makedirs(OUT, exist_ok=True)
chars = set(chr(c) for c in range(0x20, 0x7f))
chars.update("가나다라마바사아자차카타파하고노도로모보소오조초코토포호…—·‘’“”《》〈〉「」『』※→←↑↓▲▼●○■□◆◇★☆℃％～〜（）［］｛｝！？，．：；、。₩×÷±≥≤≠")
files = glob.glob(os.path.join(SITE, "**", "*.html"), recursive=True)
files += [os.path.join(SITE, "assets", "site-data.json"), os.path.join(SITE, "assets", "app.js")]
for f in files:
    try:
        chars.update(open(f, encoding="utf-8").read())
    except Exception:
        pass
chars = {c for c in chars if c not in "\n\r\t"}
txt = os.path.join(ROOT, "data", "_charset.txt")
open(txt, "w", encoding="utf-8").write("".join(sorted(chars)))
print("unique chars:", len(chars))

FONTS = [
    ("/workspace/.fonts/Pretendard-Regular.otf", "Pretendard-Regular.subset.woff"),
    ("/workspace/.fonts/Pretendard-Medium.otf", "Pretendard-Medium.subset.woff"),
    ("/workspace/.fonts/Pretendard-SemiBold.otf", "Pretendard-SemiBold.subset.woff"),
    ("/workspace/.fonts/Pretendard-Bold.otf", "Pretendard-Bold.subset.woff"),
    ("/workspace/.fonts/Pretendard-ExtraBold.otf", "Pretendard-ExtraBold.subset.woff"),
]
for src, name in FONTS:
    dst = os.path.join(OUT, name)
    cmd = ["pyftsubset", src, "--text-file=" + txt, "--flavor=woff", "--output-file=" + dst, "--layout-features=*", "--no-hinting"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print("FAILED", name, r.stderr[-400:]); sys.exit(1)
    print(name, os.path.getsize(dst), "bytes")
