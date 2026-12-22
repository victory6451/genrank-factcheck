#!/usr/bin/env python3
"""OG 이미지(1200×630 PNG) 생성 — 토스·핀테크 스타일(쿨그레이 바탕, 화이트 카드,
Pretendard 타이포, 신호등 판정 배지 + 수평 스택 바 게이지). 그라데이션 없음."""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS_DIR = "/workspace/.fonts"
SANS_R = os.path.join(FONTS_DIR, "Pretendard-Regular.otf")
SANS_M = os.path.join(FONTS_DIR, "Pretendard-Medium.otf")
SANS_SB = os.path.join(FONTS_DIR, "Pretendard-SemiBold.otf")
SANS_B = os.path.join(FONTS_DIR, "Pretendard-Bold.otf")
SANS_XB = os.path.join(FONTS_DIR, "Pretendard-ExtraBold.otf")

BG = (244, 246, 248)        # #F4F6F8
CARD = (255, 255, 255)      # #FFFFFF
INK = (25, 31, 40)          # #191F28
INK2 = (78, 89, 104)        # #4E5968
INK3 = (107, 118, 132)      # #6B7684
INK4 = (139, 149, 161)      # #8B95A1
LINE = (229, 232, 235)      # #E5E8EB
BLUE = (49, 130, 246)       # #3182F6
BLUE_D = (27, 100, 218)     # #1B64DA
BLUE_T = (232, 243, 255)
GREEN = (0, 180, 120)       # #00B478
GREEN_D = (0, 128, 90)
GREEN_T = (231, 248, 241)
RED = (240, 68, 82)         # #F04452
RED_D = (200, 35, 47)
RED_T = (254, 237, 239)
AMBER = (255, 176, 32)      # #FFB020
AMBER_D = (154, 91, 0)
AMBER_T = (255, 244, 224)
CYAN = (0, 165, 200)        # #00A5C8
GREYSEG = (201, 209, 218)   # #C9D1DA

SEG_COLORS = {
    "public": GREEN, "media": CYAN, "community": RED,
    "platform": BLUE, "own": AMBER, "other": GREYSEG,
}
VERDICT_STYLE = {
    "good": ("근거 충분", GREEN_T, GREEN_D, GREEN),
    "warn": ("편향 주의", AMBER_T, AMBER_D, AMBER),
    "bad": ("광고·블로그 의존", RED_T, RED_D, RED),
}

W, H = 1200, 630
CARD_BOX = (36, 36, W - 36, H - 36)
PAD_X = 84
CONTENT_W = W - PAD_X * 2


def font(path, size):
    return ImageFont.truetype(path, size)


def verdict_key(official):
    o = float(official or 0)
    if o >= 20:
        return "good"
    if o >= 5:
        return "warn"
    return "bad"


def wrap(text, f, max_w, max_lines=2):
    lines, cur = [], ""
    for ch in text:
        if ch == "\n":
            lines.append(cur); cur = ""; continue
        trial = cur + ch
        if f.getlength(trial) > max_w and cur:
            lines.append(cur); cur = ch
        else:
            cur = trial
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        last = lines[-1]
        while last and f.getlength(last + "…") > max_w:
            last = last[:-1]
        lines[-1] = last + "…"
    return lines


def text_w(d, txt, f):
    b = d.textbbox((0, 0), txt, font=f)
    return b[2] - b[0]


def draw_gauge(img, d, x, y, w, h, buckets, total):
    # 트랙(둥근 회색 바) 위에 버킷별 둥근 세그먼트를 4px 간격으로 그린다.
    d.rounded_rectangle([x, y, x + w, y + h], radius=h // 2, fill=LINE)
    items = [(b, buckets.get(b, 0)) for b in ["public", "media", "community", "platform", "own", "other"] if buckets.get(b, 0)]
    if not total or not items:
        return
    gap = 4
    usable = w - gap * (len(items) - 1)
    cx = x
    for i, (b, n) in enumerate(items):
        sw = int(round(usable * n / total))
        if sw < 2:
            sw = 2
        if i == len(items) - 1:
            sw = max(2, x + w - cx)
        seg = Image.new("RGBA", (sw, h), (0, 0, 0, 0))
        sd = ImageDraw.Draw(seg)
        sd.rounded_rectangle([0, 0, sw - 1, h - 1], radius=min(h // 2, sw // 2), fill=SEG_COLORS[b] + (255,))
        img.paste(seg, (cx, y), seg)
        cx += sw + gap


def draw_badge(d, x, y, vkey):
    label, tint, dark, dot = VERDICT_STYLE[vkey]
    f = font(SANS_B, 21)
    tw = text_w(d, label, f)
    h = 42
    w = 20 + 11 + 10 + tw + 22
    d.rounded_rectangle([x, y, x + w, y + h], radius=h // 2, fill=tint)
    d.ellipse([x + 20, y + h / 2 - 5.5, x + 20 + 11, y + h / 2 + 5.5], fill=dot)
    d.text((x + 20 + 11 + 10, y + (h - 28) / 2 - 1), label, font=f, fill=dark)
    return w


def base(kicker, title, sub, vkey, caption, buckets, total,
         footer_left="측정 주 2026-12-20 시작 (KST) · 방법론 v7.2",
         footer_right="출처: GenRank.com · AI 추천 결과는 품질·판매 순위가 아닙니다"):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    # 화이트 카드
    d.rounded_rectangle(list(CARD_BOX), radius=28, fill=CARD, outline=LINE, width=2)

    # 브랜드 행
    d.rounded_rectangle([PAD_X, 64, PAD_X + 38, 64 + 38], radius=11, fill=BLUE)
    f_mark = font(SANS_B, 20)
    mw = text_w(d, "법", f_mark)
    d.text((PAD_X + (38 - mw) / 2, 64 + 5), "법", font=f_mark, fill=CARD)
    d.text((PAD_X + 50, 68), "AI 추천 법정", font=font(SANS_B, 24), fill=INK)
    fr = font(SANS_SB, 18)
    rt = "GenRank.com 공개 API v2 실측 스냅샷"
    d.text((W - PAD_X - text_w(d, rt, fr), 72), rt, font=fr, fill=INK3)

    # 키커
    f_k = font(SANS_B, 22)
    d.text((PAD_X, 122), kicker, font=f_k, fill=BLUE)

    # 제목
    tf = font(SANS_XB, 64)
    lines = wrap(title, tf, CONTENT_W, max_lines=2)
    if len(lines) == 1:
        tf2 = font(SANS_XB, 84 if len(title) <= 10 else 72)
        lines2 = wrap(title, tf2, CONTENT_W, max_lines=1)
        if len(lines2) == 1:
            tf, lines = tf2, lines2
    y = 154
    for ln in lines:
        d.text((PAD_X, y), ln, font=tf, fill=INK)
        y += int(tf.size * 1.2)

    # 부제
    sf = font(SANS_M, 25)
    sy = y + 8
    if len(lines) == 1 and sy < 302:
        sy = 302
    for ln in wrap(sub, sf, CONTENT_W, max_lines=2):
        d.text((PAD_X, sy), ln, font=sf, fill=INK2)
        sy += 35

    # 판정 배지 + 캡션 (게이지 위)
    by = 404
    bw = draw_badge(d, PAD_X, by, vkey)
    cf = font(SANS_SB, 21)
    d.text((PAD_X + bw + 14, by + 10), caption, font=cf, fill=INK2)

    # 게이지
    draw_gauge(img, d, PAD_X, 468, CONTENT_W, 22, buckets, total)

    # 푸터
    d.line([PAD_X, 520, W - PAD_X, 520], fill=LINE, width=2)
    ff = font(SANS_SB, 18)
    d.text((PAD_X, 538), footer_left, font=ff, fill=INK3)
    d.text((W - PAD_X - text_w(d, footer_right, ff), 538), footer_right, font=ff, fill=INK4)
    return img


def save(img, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, "PNG", optimize=True)


def generate_all(S, site_dir):
    og = os.path.join(site_dir, "og")
    os.makedirs(og, exist_ok=True)
    meta = S["meta"]
    week = meta["week_start"]
    ver = meta["methodology_version"]
    fl = f"측정 주 {week} 시작 (KST) · 방법론 v{ver}"
    ov = S["overall"]

    def make(kicker, title, sub, official_share, caption, buckets, total):
        vk = verdict_key(official_share)
        return base(kicker, title, sub, vk, caption, buckets, total, fl)

    # 홈 — 5차: AI 추천 법정 (AI 6곳 증언 대조·국민 판결소)
    save(make("AI 추천 법정 · AI 6곳 증언 대조·국민 판결소",
              "AI 추천 믿고 돈 써도 될까?",
              "피고석에 세운 AI 6곳의 증언과 결정적 증거를 듣고 직접 유죄·무죄 판결 → 판결문 PNG",
              ov["official_share"],
              f"74개 사건 중 유죄 63 · 집행유예 10 · 무죄 1 — 상업·블로그 {ov['commercial_share']}%",
              ov["buckets"], ov["total_citations"]),
         os.path.join(og, "home.png"))

    # 분야
    for key, c in S["categories"].items():
        s = c["summary"]
        save(make("분야 사건 기록", c["name"],
                  f"AI 추천의 인용 출처를 감별했습니다 — 질문 {s['n_questions']}개 · 인용 {s['total_citations']}건",
                  s["official_share"],
                  f"공공·공식 {s['official_share']}% 대 상업·블로그 {s['commercial_share']}%",
                  s["buckets"], s["total_citations"]),
             os.path.join(og, f"c-{key}.png"))

    # 질문 (전국·지역)
    for slug, q in S["questions"].items():
        s = q["summary"]
        cat_name = S["categories"][q["category_key"]]["name"]
        if q["scope"] == "regional":
            rlab = S["regions"][q["region_slug"]]["label_full"]
            kicker = f"지역 질문 · {rlab} · {cat_name}"
        else:
            kicker = f"사건 판결문 · {cat_name}"
        jac = "—" if s["agreement_jaccard"] is None else str(s["agreement_jaccard"]) + "%"
        sub = f"AI 6곳 인용 {s['total_citations']}건 · 합의도 {jac} · 공공·공식 {s['official_share']}%"
        save(make(kicker, q["text"], sub, s["official_share"],
                  f"공공·공식 {s['official_share']}% 대 상업·블로그 {s['commercial_share']}%",
                  s["buckets"], s["total_citations"]),
             os.path.join(og, f"q-{slug}.png"))

    # 지역
    for rslug, r in S["regions"].items():
        s = r["summary"]
        save(make("지역 사건 기록", r["label_full"],
                  f"지역 질문 {s['n_questions']}개 · 인용 {s['total_citations']}건 — {r['label_long']}",
                  s["official_share"],
                  f"공공·공식 {s['official_share']}% 대 상업·블로그 {s['commercial_share']}%",
                  s["buckets"], s["total_citations"]),
             os.path.join(og, f"r-{rslug}.png"))

    # 기타
    save(make("방법론", "AI 추천 법정은 어떻게 만들었나",
              "GenRank.com API v2 스냅샷 · 인용 출처 6분류 · 합의도·쏠림 지표 · 한계와 AI 도구 사용 범위",
              ov["official_share"],
              f"공공·공식 {ov['official_share']}% 대 상업·블로그 {ov['commercial_share']}%",
              ov["buckets"], ov["total_citations"]),
         os.path.join(og, "about.png"))
    save(make("지역별 리포트", "천안 · 아산 · 청주 · 서울",
              "GenRank.com 지역 인덱스의 질문별 AI 추천과 인용 출처 감별",
              ov["official_share"],
              f"지역 질문 공공·공식 1.1% 대 상업·블로그 96.6%",
              ov["buckets"], ov["total_citations"]),
         os.path.join(og, "regions.png"))
    return og
