#!/usr/bin/env python3
"""data/site-data.json → site/ 정적 사이트(SSG) 빌드.

생성물:
  site/index.html                    인터랙티브 감별 리포트(첫 화면, 기본 리포트 정적 렌더 포함)
  site/c/{key}/index.html            분야별 리포트 12개
  site/q/{slug}/index.html           질문별 리포트 74개 (전국 36 + 지역 38)
  site/r/{slug}/index.html           지역별 리포트 5개
  site/regions/index.html            지역 목록
  site/about/index.html              방법론·분류 기준
  site/og/*.png                      페이지별 og:image
  site/assets/{style.css,app.js,site-data.json,fonts/*}
  site/sitemap.xml, site/robots.txt, site/404.html

디자인: 토스·핀테크 스타일(화이트 카드 + 쿨그레이 바탕 + Pretendard,
        신호등 판정 배지 · 수평 스택 바 게이지 · AI 6곳 비교 카드).
실행: python3 scripts/build_site.py   (SITE_URL 환경변수로 배포 기본 주소 지정)
"""
import datetime
import html
import json
import os
import shutil
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
WEB = os.path.join(ROOT, "web")

BUCKET_ORDER = ["public", "media", "community", "platform", "own", "other"]
WEEKDAYS = ["월", "화", "수", "목", "금", "토", "일"]
# 정적 자원 캐시 버스트: HTML을 새로 받은 방문자가 예전 JS/CSS를 쓰지 않도록 버전을 붙인다
ASSET_VER = "20261222b"

# 신호등 판정 기준 (app.js의 verdict()와 동일하게 유지)
VERDICT_GOOD = 20.0
VERDICT_WARN = 5.0
CHIP_CLASS = {"good": "chip-good", "warn": "chip-warn", "bad": "chip-bad"}

esc = html.escape


def load():
    S = json.load(open(os.path.join(ROOT, "data", "site-data.json"), encoding="utf-8"))
    url = os.environ.get("SITE_URL")
    if url:
        S["meta"]["site_url"] = url.rstrip("/")
    return S


def week_text(week):
    if not week:
        return ""
    d0 = datetime.date.fromisoformat(week)
    d6 = d0 + datetime.timedelta(days=6)
    return f"{week} ({WEEKDAYS[d0.weekday()]}) ~ {d6.strftime('%m-%d')} ({WEEKDAYS[d6.weekday()]})"


def pctl(v):
    return f"{v}%"


def short(b): return SHORT[b]
def full(b): return LABELS[b]


SHORT = {}
LABELS = {}


def verdict(official):
    """공공·공식 비율 기준 신호등 판정 → (키, 라벨)."""
    o = float(official or 0)
    if o >= VERDICT_GOOD:
        return ("good", "근거 충분")
    if o >= VERDICT_WARN:
        return ("warn", "편향 주의")
    return ("bad", "광고·블로그 의존")


def signal_badge(v):
    key, label = v
    return f'<span class="signal-badge signal-{key}"><i class="signal-dot" aria-hidden="true"></i>{esc(label)}</span>'


def tag(b):
    return f'<span class="tag tag-{esc(b)}">{esc(SHORT.get(b, b))}</span>'


def stackbar(buckets, total, extra=""):
    if not total:
        return ""
    h = f'<div class="gauge{(" " + extra) if extra else ""}" role="img" aria-label="인용 출처 분류 비율">'
    for b in BUCKET_ORDER:
        n = buckets.get(b, 0)
        if not n:
            continue
        w = n / total * 100
        h += f'<span class="seg seg-{b}" style="width:{w:.2f}%" title="{esc(full(b))} {n}건 ({w:.1f}%)"></span>'
    return h + "</div>"


def legend(buckets, total, short=False):
    h = '<ul class="gauge-legend">'
    for b in BUCKET_ORDER:
        n = buckets.get(b, 0)
        p = f"{n / total * 100:.1f}" if total else "0.0"
        name = SHORT.get(b, b) if short else full(b)
        h += (f'<li><span class="dot seg-{b}"></span><span class="lg-name">{esc(name)}</span>'
              f'<span class="lg-val num">{p}%</span><span class="lg-cnt num">{n}건</span></li>')
    return h + "</ul>"


# ------------------------------------------------------------------ 공신력 교차 확인 링크(분야별 공식 기관)
# 액션 바 ①과 분야·지역 페이지에서 쓰는 실제 공식 기관 주소입니다.
VERIFY_LINKS = {
    "services-health-dental": [
        ("건강보험심사평가원 병원·약국 찾기", "https://www.hira.or.kr/ra/hosp/getHealthMap.do?WT.gnb=&pgmid=HIRAA030002010000", "진료과목·전문의·기관 정보"),
        ("병원평가통합포털", "https://ap.hira.or.kr/main", "요양급여 적정성 평가 등급"),
    ],
    "services-health-dermatology": [
        ("건강보험심사평가원 병원·약국 찾기", "https://www.hira.or.kr/ra/hosp/getHealthMap.do?WT.gnb=&pgmid=HIRAA030002010000", "진료과목·전문의·기관 정보"),
        ("병원평가통합포털", "https://ap.hira.or.kr/main", "요양급여 적정성 평가 등급"),
    ],
    "services-health-orthopedics": [
        ("건강보험심사평가원 병원·약국 찾기", "https://www.hira.or.kr/ra/hosp/getHealthMap.do?WT.gnb=&pgmid=HIRAA030002010000", "진료과목·전문의·기관 정보"),
        ("병원평가통합포털", "https://ap.hira.or.kr/main", "요양급여 적정성 평가 등급"),
    ],
    "services-health-oriental": [
        ("건강보험심사평가원 병원·약국 찾기", "https://www.hira.or.kr/ra/hosp/getHealthMap.do?WT.gnb=&pgmid=HIRAA030002010000", "진료과목·전문의·기관 정보"),
        ("병원평가통합포털", "https://ap.hira.or.kr/main", "요양급여 적정성 평가 등급"),
    ],
    "services-legal-personal-injury": [
        ("대한변호사협회 변호사 검색", "https://www.koreanbar.or.kr/pages/search/search.asp", "성명·전문분야·사무소 확인"),
        ("대한법률구조공단", "https://www.klac.or.kr/main.do", "무료 법률상담 132·상담 예약"),
    ],
    "services-legal-realestate": [
        ("대한변호사협회 변호사 검색", "https://www.koreanbar.or.kr/pages/search/search.asp", "성명·전문분야·사무소 확인"),
        ("대한법률구조공단", "https://www.klac.or.kr/main.do", "주택·상가건물 임대차 분쟁조정"),
    ],
    "services-professional-labor": [
        ("한국공인노무사회 공인노무사 찾기", "https://www.kcplaa.or.kr/labor/search", "공인노무사 사무소 확인"),
        ("고용노동부", "https://www.moel.go.kr", "노동관계 법령·상담 안내"),
    ],
    "services-financial-insurance": [
        ("금융감독원 파인(FINE)", "https://fine.fss.or.kr", "제도권 금융회사·보험상품 공시"),
        ("금융상품 한눈에", "https://finlife.fss.or.kr/finlife/main/main.do", "보험·예적금 상품 비교공시"),
        ("한국소비자원", "https://www.kca.go.kr", "소비자 상담·피해구제"),
    ],
    "services-financial-loans": [
        ("금융감독원 파인(FINE)", "https://fine.fss.or.kr", "등록대부업체·제도권 금융회사 조회"),
        ("금융상품 한눈에", "https://finlife.fss.or.kr/finlife/main/main.do", "대출 상품 비교공시"),
        ("한국소비자원", "https://www.kca.go.kr", "소비자 상담·피해구제"),
    ],
    "services-education-math": [
        ("나이스 학원서비스 (학원·교습소 정보)", "https://hakwon.neis.go.kr", "등록 교습비·강사 명단·정원 조회"),
    ],
    "services-education-english": [
        ("나이스 학원서비스 (학원·교습소 정보)", "https://hakwon.neis.go.kr", "등록 교습비·강사 명단·정원 조회"),
    ],
    "services-realestate-agents": [
        ("한국공인중개사협회 개업 중개사무소 검색", "https://www.kar.or.kr", "등록 중개사무소·대표자 확인"),
        ("LH 씨리얼 부동산중개업 조회", "https://seereal.lh.or.kr", "부동산중개업 등록 정보"),
    ],
}
DEFAULT_VERIFY = [
    ("건강보험심사평가원 병원·약국 찾기", "https://www.hira.or.kr/ra/hosp/getHealthMap.do?WT.gnb=&pgmid=HIRAA030002010000", "공공기관 공식 정보 확인"),
    ("한국소비자원", "https://www.kca.go.kr", "소비자 상담·피해구제"),
]


def verify_links(cat_key):
    return [{"label": l, "url": u, "desc": d} for (l, u, d) in VERIFY_LINKS.get(cat_key, DEFAULT_VERIFY)]


def render_verify_panel(cat_pairs, heading="공신력 교차 확인"):
    """분야·지역 페이지용: 분야별 공식 기관 링크 패널(중복 제거)."""
    seen = set()
    rows = []
    for cat_key, cat_name in cat_pairs:
        for l in verify_links(cat_key):
            if l["url"] in seen:
                continue
            seen.add(l["url"])
            rows.append(f'<li><a href="{esc(l["url"])}" target="_blank" rel="noopener">{esc(l["label"])} <span class="ext" aria-hidden="true">↗</span></a>'
                        f'<span class="verify-desc">{esc(l["desc"])} · {esc(cat_name)}</span></li>')
    if not rows:
        return ""
    return (f'<div class="panel verify-panel"><h3 class="sec-title"><span class="sec-en">CROSS-CHECK</span>{esc(heading)}</h3>'
            f'<p class="note">AI가 민 곳을 그대로 믿기 전에, 아래 공식 기관에서 직접 확인해 보세요.</p>'
            f'<ul class="verify-list">' + "".join(rows) + '</ul></div>')


def next_week_start(week):
    try:
        return (datetime.date.fromisoformat(week) + datetime.timedelta(days=7)).isoformat()
    except Exception:
        return ""


def base_page(S, *, title, desc, canonical_path, og_rel, rel, body, current="", extra_scripts=""):
    meta = S["meta"]
    base = meta["site_url"]
    canon = base + "/" + canonical_path.lstrip("/")
    og = base + "/" + og_rel.lstrip("/")
    week = meta["week_start"]
    ver = meta["methodology_version"]
    nav = [("index.html", "리포트", "home"), ("index.html#categories", "분야별", "cats"),
           ("regions/index.html", "지역별", "regions"), ("about/index.html", "방법론", "about")]
    nav_parts = []
    for href, label, key in nav:
        cur = ' aria-current="page"' if key == current else ""
        nav_parts.append(f'<a href="{rel}{href}"{cur}>{esc(label)}</a>')
    nav_html = "".join(nav_parts)
    top = (f'<div class="topbar"><div class="wrap"><span><strong>출처: GenRank.com</strong> · AI 추천 결과는 품질·판매 순위가 아닙니다</span>'
           f'<span>측정 주 {esc(week)} 시작 (KST) · 방법론 v{esc(ver)}</span></div></div>')
    head = (f'<header class="site-head"><div class="wrap">'
            f'<a class="brand" href="{rel}index.html"><span class="brand-mark" aria-hidden="true">감</span>AI 추천 감별기</a>'
            f'<nav class="mainnav" aria-label="주요 메뉴">{nav_html}</nav>'
            f'</div></header>')
    foot = (f'<footer class="site-foot"><div class="wrap">'
            f'<div class="disc"><strong>출처: GenRank.com</strong> · <strong>AI 추천 결과는 품질·판매 순위가 아닙니다.</strong> '
            f'이 페이지는 GenRank.com 공개 API v2가 {esc(meta["collected_at"][:10])}에 제공한 한국어 주간 지수의 스냅샷(측정 주 {esc(week)} 시작, 방법론 v{esc(ver)})을 감별기가 분류·집계한 결과입니다. '
            f'GenRank.com은 이 리포트를 보증하거나 후원하지 않습니다.</div>'
            f'<div class="foot-grid"><div>'
            f'<p>데이터 출처: <a href="https://www.genrank.com" target="_blank" rel="noopener">GenRank.com</a> · <a href="https://www.genrank.com/methodology" target="_blank" rel="noopener">GenRank 방법론</a> · <a href="https://www.genrank.com/terms#data-license" target="_blank" rel="noopener">데이터 이용 조건</a>. '
            f'GenRank.com 약관에 따라 출처를 밝히고 데이터를 가공·분석해 씁니다.</p>'
            f'<p>AI 도구 사용: 데이터 수집·분류·사이트 생성 코드와 문장·디자인 초안 작성에 Pickle(AI 비서)을 사용했습니다. 자세한 범위는 <a href="{rel}about/index.html">방법론</a>에 적었습니다.</p>'
            f'<p>측정 주 {esc(week)} 시작 (KST) · 방법론 v{esc(ver)} · 출처 GenRank.com · AI 추천 결과는 품질·판매 순위가 아닙니다.</p>'
            f'</div><div><p><a href="{rel}index.html">인터랙티브 리포트</a><br><a href="{rel}index.html#categories">분야별 리포트</a><br><a href="{rel}regions/index.html">지역별 리포트</a><br><a href="{rel}about/index.html">방법론과 분류 기준</a></p></div></div>'
            f'</div></footer>')
    return (
        '<!doctype html>\n<html lang="ko">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f'<title>{esc(title)}</title>\n'
        f'<meta name="description" content="{esc(desc)}">\n'
        '<meta name="robots" content="index,follow">\n'
        f'<link rel="canonical" href="{esc(canon)}">\n'
        '<meta property="og:type" content="article">\n'
        '<meta property="og:site_name" content="AI 추천 감별기">\n'
        f'<meta property="og:title" content="{esc(title)}">\n'
        f'<meta property="og:description" content="{esc(desc)}">\n'
        f'<meta property="og:url" content="{esc(canon)}">\n'
        f'<meta property="og:image" content="{esc(og)}">\n'
        '<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n'
        '<meta property="og:locale" content="ko_KR">\n'
        '<meta name="twitter:card" content="summary_large_image">\n'
        f'<meta name="twitter:title" content="{esc(title)}">\n'
        f'<meta name="twitter:description" content="{esc(desc)}">\n'
        f'<meta name="twitter:image" content="{esc(og)}">\n'
        f'<link rel="stylesheet" href="{rel}assets/style.css?v={ASSET_VER}">\n'
        '</head>\n<body>\n'
        f'{top}\n{head}\n<main>\n{body}\n</main>\n{foot}\n'
        f'<script src="{rel}assets/app.js?v={ASSET_VER}" defer></script>\n{extra_scripts}\n</body>\n</html>\n'
    )


# ------------------------------------------------------------------ AI 6곳 비교 카드(정적)
def render_ai_card(r, i):
    idx = f"{i + 1:02d}"
    is_empty = r["status"] != "ok"
    h = [f'<li class="ai-card{" is-empty" if is_empty else ""}">']
    sub = ((f'{esc(r["name"])} · ' if r.get("name") and r["name"] != r["ko"] else "")
           + f'{esc(r["provider"])} · 가중치 {r["weight_pct"]}%')
    h.append(f'<header class="ai-head"><div class="ai-id"><span class="ai-rank">{idx}</span>'
             f'<div class="ai-title"><h4>{esc(r["ko"])}</h4><p>{sub}</p></div></div>')
    if is_empty:
        chips = '<span class="chip">응답 없음</span>'
    elif not r["n_citations"]:
        chips = '<span class="chip">인용 0건</span>'
    else:
        key, _ = verdict(r["official_pct"])
        chips = (f'<span class="chip">인용 {r["n_citations"]}건</span>'
                 f'<span class="chip {CHIP_CLASS[key]}">공공·공식 {pctl(r["official_pct"])}</span>'
                 f'<span class="chip">상업·블로그 {pctl(r["commercial_pct"])}</span>')
        if r.get("top_domain"):
            share = f' {r["top_domain_share"]}%' if r.get("top_domain_share") is not None else ""
            chips += f'<span class="chip">최다 인용 {esc(r["top_domain"])}{share}</span>'
    h.append(f'<div class="ai-chips">{chips}</div></header>')
    if not is_empty and r["n_citations"]:
        h.append(stackbar(r.get("bucket_counts") or {}, r["n_citations"], "gauge-sm"))
    if is_empty:
        h.append(f'<p class="ai-answer">이 질문에 {esc(r["ko"])} 응답은 비어 있었습니다(GenRank.com 기록 상태: {esc(r["status"])}).</p>')
    else:
        h.append(f'<p class="ai-answer">{esc(r["response_text"])}</p>')
    ents = r.get("entities") or []
    if ents:
        ent_txt = "  ·  ".join(f'{k + 1}. {esc(e["name"])}' for k, e in enumerate(ents[:12]))
        h.append(f'<p class="answer-ents"><b>답변에 나온 곳</b> ({len(ents)}곳 중 상위 {min(12, len(ents))}): {ent_txt}</p>')
    cits = r.get("citations") or []
    if cits:
        h.append('<ul class="cite-list">')
        for c in cits:
            label = c["title"] if c.get("title") and c["title"] != c["domain"] else c["domain"]
            url = c.get("url") or "#"
            if not (url.startswith("http://") or url.startswith("https://")):
                url = "#"
            h.append(f'<li>{tag(c["bucket"])}<a href="{esc(url)}" target="_blank" rel="noopener nofollow">{esc(label)}</a><span class="dom">{esc(c["domain"])}</span></li>')
        h.append('</ul>')
    elif not is_empty:
        h.append('<p class="note">인용 출처가 기록되지 않았습니다.</p>')
    h.append('</li>')
    return "".join(h)


# ------------------------------------------------------------------ 지금 할 행동 액션 바
# 브라우저(app.js)의 renderActionBar()와 같은 구조를 유지한다.
def render_action_bar(S, q, root, standalone=False):
    cat_key = q["category_key"]
    cat_name = S["categories"][cat_key]["name"]
    slug = q["slug"]
    links = verify_links(cat_key)
    vh = []
    for l in links:
        vh.append(f'<a class="verify-link" href="{esc(l["url"])}" target="_blank" rel="noopener">{esc(l["label"])} <span class="ext" aria-hidden="true">↗</span></a>'
                  f'<span class="verify-desc">{esc(l["desc"])}</span>')
    region = q.get("region_slug") or "national"
    home_live = f'{root}index.html#cat={esc(cat_key)}&region={esc(region)}&q={esc(slug)}&live=1'
    if standalone:
        live_btn = (f'<a class="act-btn" href="{home_live}" data-act="live-link">GenRank API v2에 다시 묻기</a>')
    else:
        live_btn = '<button type="button" class="act-btn" data-act="live" data-slug="' + esc(slug) + '">GenRank API v2에 다시 묻기</button>'
    return (
        '<section class="action-bar" aria-label="지금 할 행동" data-action-bar>'
        '<p class="action-kicker">판정을 읽고 나면 — 지금 할 행동</p>'
        '<div class="action-grid">'
        '<div class="action-cell action-verify">'
        f'<p class="action-label"><span class="act-num">1</span>공신력 교차 확인 <span class="act-sub">{esc(cat_name)} 분야 공식 기관</span></p>'
        f'<div class="verify-links">{"".join(vh)}</div>'
        '</div>'
        '<div class="action-cell">'
        '<p class="action-label"><span class="act-num">2</span>실시간 API v2 재조회</p>'
        f'{live_btn}'
        '<p class="act-hint">지금 이 질문을 GenRank.com에 다시 물어 재분류</p>'
        '</div>'
        '<div class="action-cell">'
        '<p class="action-label"><span class="act-num">3</span>다시 볼 질문</p>'
        f'<button type="button" class="act-btn" data-act="save" data-slug="{esc(slug)}">내 감별함에 담기</button>'
        '<p class="act-hint">저장하고 일요일 새 측정 주에 변화 확인</p>'
        '</div>'
        '<div class="action-cell">'
        '<p class="action-label"><span class="act-num">4</span>공유하기</p>'
        f'<button type="button" class="act-btn" data-act="copy" data-slug="{esc(slug)}">팩트체크 요약 복사</button>'
        '<p class="act-hint">판정·비율·출처를 공유용 텍스트로 복사</p>'
        '</div>'
        '</div></section>'
    )


# ------------------------------------------------------------------ AI 추천 영수증(근거 대조 영수증)
# 브라우저(app.js)의 receiptModel()/renderReceipt()와 같은 구조를 유지한다.
def receipt_model(q):
    s = q["summary"]
    rows = []
    backed = 0
    named = 0
    for r in q["responses"]:
        if r.get("status") != "ok":
            continue
        top3 = r.get("top3") or []
        if not top3:
            continue
        named += 1
        has_pub = (r.get("bucket_counts") or {}).get("public", 0) > 0
        if has_pub:
            backed += 1
        rows.append({"model": r["ko"], "top1": top3[0], "has_public": has_pub, "n_citations": r.get("n_citations", 0)})
    jac = s.get("agreement_jaccard")
    if jac is None:
        agr = {"key": "none", "label": "비교 불가", "text": "1순위를 지명한 AI가 2곳 미만입니다."}
    elif jac < 10:
        agr = {"key": "bad", "label": "AI끼리 말 다름 경보",
               "text": f"합의도 {jac}% — 1순위가 서로 다른 {s['distinct_top1']}가지. AI들이 서로 다른 곳을 1순위로 꼽았습니다."}
    elif jac < 30:
        agr = {"key": "warn", "label": "의견 갈림 주의",
               "text": f"합의도 {jac}% — 1순위가 서로 다른 {s['distinct_top1']}가지. AI마다 추천이 꽤 다릅니다."}
    else:
        agr = {"key": "good", "label": "대체로 일치",
               "text": f"합의도 {jac}% — AI들이 비슷한 곳을 꼽았습니다."}
    return {"rows": rows, "backed": backed, "named": named, "agreement": agr,
            "total": s["total_citations"], "public_n": s["buckets"].get("public", 0),
            "official_share": s["official_share"], "commercial_share": s["commercial_share"],
            "community_share": s["community_share"], "platform_share": s["platform_share"],
            "own_share": s["own_share"], "naver_share": s["naver_share"],
            "top_domain": s.get("top_domain"), "top_domain_share": s.get("top_domain_share"),
            "distinct_top1": s["distinct_top1"], "jac": jac,
            "consensus": s.get("consensus_entity"), "consensus_models": s.get("consensus_models")}


def render_receipt(q, meta):
    rm = receipt_model(q)
    s = q["summary"]
    rows = []
    for r in rm["rows"]:
        flag = ('<span class="rt-flag ok">공공·공식 인용 있음</span>' if r["has_public"]
                else '<span class="rt-flag no">공공·공식 인용 0건</span>')
        rows.append(f'<li><span class="rt-model">{esc(r["model"])}</span><span class="rt-name">{esc(r["top1"])}</span>{flag}</li>')
    rows_html = "".join(rows) if rows else '<li class="receipt-note">1순위 지명 없음</li>'
    if rm["named"] and rm["backed"] == 0:
        warn = (f'<p class="receipt-warn"><strong>경고</strong> AI {rm["named"]}곳이 1순위로 민 {rm["named"]}곳 모두, '
                '그 답변의 인용 출처에 공공·공식기관이 단 1건도 없습니다.</p>')
    elif rm["named"]:
        warn = (f'<p class="receipt-ok">AI {rm["named"]}곳이 1순위로 민 곳 중 공공·공식기관 인용이 1건 이상 있는 곳은 '
                f'<strong>{rm["backed"]}곳</strong>입니다.</p>')
    else:
        warn = '<p class="receipt-note">이 질문에는 AI가 1순위로 지명한 곳이 없습니다.</p>'
    agr = rm["agreement"]
    topdom = (f'{esc(rm["top_domain"])} {rm["top_domain_share"]}%' if rm.get("top_domain") else "—")
    return (
        '<section class="receipt" aria-label="AI 추천 영수증 (근거 대조 영수증)">'
        '<div class="receipt-paper">'
        '<header class="receipt-head"><div>'
        '<p class="kicker">AI 추천 영수증 · 근거 대조 영수증</p>'
        f'<h3 class="receipt-title">“{esc(q["text"])}”</h3>'
        f'<p class="receipt-no">NO. {esc(q["week_start"])} · {esc(q["slug"])}</p>'
        '</div></header>'
        '<div class="receipt-block">'
        '<p class="receipt-label"><span>1</span>AI가 1순위로 민 곳 vs 실제 공공·공식 인용</p>'
        f'<ul class="receipt-top1">{rows_html}</ul>'
        f'{warn}'
        '</div>'
        '<div class="receipt-block">'
        '<p class="receipt-label"><span>2</span>AI끼리 말 다름 경보</p>'
        f'<p class="receipt-agree"><span class="receipt-stamp stamp-{agr["key"]}">{esc(agr["label"])}</span>'
        f'<span class="receipt-agree-text">{esc(agr["text"])}</span></p>'
        '<p class="receipt-note">'
        f'1순위가 서로 다른 수 {rm["distinct_top1"]}곳 · 가장 많이 꼽은 곳 '
        + (f'{esc(rm["consensus"])} (지명한 AI {s["named_models"]}곳 중 {rm["consensus_models"]}곳)' if rm.get("consensus") else '없음')
        + '</p>'
        '</div>'
        '<div class="receipt-block">'
        '<p class="receipt-label"><span>3</span>광고성 도메인 점유율 게이지</p>'
        f'<p class="receipt-big"><span class="num">{rm["commercial_share"]}%</span> <span class="receipt-big-sub">가 광고·블로그(커뮤니티·상업·중개·자사)</span></p>'
        + stackbar(s["buckets"], s["total_citations"], "gauge-lg") +
        '<p class="receipt-note">'
        f'커뮤니티·블로그 {rm["community_share"]}% · 상업·중개 {rm["platform_share"]}% · 자사 홈페이지 {rm["own_share"]}% · '
        f'네이버 계열 {rm["naver_share"]}% · 최다 도메인 {topdom}</p>'
        '</div>'
        '<footer class="receipt-foot">'
        f'<span>총 인용 {rm["total"]}건 · 공공·공식 {rm["public_n"]}건({rm["official_share"]}%)</span>'
        f'<span>출처: GenRank.com · 측정 주 {esc(q["week_start"])} · AI 추천 결과는 품질·판매 순위가 아닙니다</span>'
        '</footer>'
        '</div></section>'
    )


# ------------------------------------------------------------------ 리포트 본문(정적)
def render_report(S, q, root, standalone=False, live=None):
    meta = S["meta"]
    s = q["summary"]
    cat = S["categories"][q["category_key"]]
    reg = S["regions"].get(q["region_slug"]) if q.get("region_slug") else None
    scope_kicker = (f"{reg['label_full']} 지역" if reg else "전국") + f" · {cat['name']}"
    v = verdict(s["official_share"])
    jac_txt = "—" if s["agreement_jaccard"] is None else pctl(s["agreement_jaccard"])
    consensus = (f"{esc(s['consensus_entity'])} · 지명한 AI {s['named_models']}곳 중 {s['consensus_models']}곳"
                 if s.get("consensus_entity") else "상위 3곳에 지명된 곳 없음")
    links = [f'<a href="{esc(q["genrank_url"])}" target="_blank" rel="noopener">GenRank.com 원본 질문·응답</a>']
    if not standalone:
        links.append(f'<a href="{root}q/{esc(q["slug"])}/index.html">이 질문의 단독 리포트</a>')
    links.append(f'<a href="{root}c/{esc(q["category_key"])}/index.html">{esc(cat["name"])} 분야 리포트</a>')
    if reg:
        links.append(f'<a href="{root}r/{esc(q["region_slug"])}/index.html">{esc(reg["label_full"])} 지역 리포트</a>')

    h = [f'<article class="report" data-slug="{esc(q["slug"])}">']
    h.append('<header class="report-head">')
    h.append(f'<p class="kicker">{esc(scope_kicker)} · 측정 주 {esc(q["week_start"])}</p>')
    if not standalone:
        h.append(f'<h2 class="report-q">“{esc(q["text"])}”</h2>')
    h.append(f'<p class="meta-line">측정 주 <strong>{esc(meta["week_start"])}</strong> 시작 주 (KST) · 방법론 v{esc(meta["methodology_version"])} · ' + " · ".join(links) + '</p>')
    h.append('</header>')

    # 판정 요약 + 게이지
    h.append('<section class="report-verdict">')
    h.append('<div class="verdict-main"><div class="signal-line">' + signal_badge(v) +
             f'<span class="signal-caption">AI 6곳 답변의 근거는 <strong>{esc(v[1])}</strong>으로 판정됐습니다</span></div>'
             f'<p class="big-figure">공공·공식 <span class="num official">{pctl(s["official_share"])}</span> <span class="vs">대</span> 상업·블로그 <span class="num commercial">{pctl(s["commercial_share"])}</span></p>'
             + stackbar(s["buckets"], s["total_citations"], "gauge-lg") + legend(s["buckets"], s["total_citations"]) +
             f'<p class="note">AI 6곳의 응답에 실제로 붙은 인용 URL {s["total_citations"]}건을 분류했습니다. ‘상업·블로그’는 커뮤니티·블로그·SNS + 상업·중개 플랫폼 + 자사 공식 홈페이지의 합입니다. 언론·전문지 {pctl(s["media_share"])}, 기타 {pctl(s["other_share"])}.</p></div>')
    top_dom = f'{esc(s["top_domain"])} {s["top_domain_share"]}%' if s.get("top_domain") else "—"
    h.append('<div class="verdict-side"><p class="kicker">AI 6곳 합의도와 쏠림</p>'
             f'<p class="big-figure">합의도 <span class="num">{jac_txt}</span></p>'
             '<p class="note">AI별 상위 3곳 지명 목록이 서로 얼마나 겹치는지(평균 쌍별 자카드 유사도)를 계산했습니다. 0%는 겹침 없음, 100%는 완전 일치입니다.</p>'
             '<dl class="kv-list">'
             f'<div><dt>응답</dt><dd>{s["answered_models"]}/6곳</dd></div>'
             f'<div><dt>가장 많이 꼽은 곳</dt><dd>{consensus}</dd></div>'
             f'<div><dt>1순위가 서로 다른 수</dt><dd>{s["distinct_top1"]}곳</dd></div>'
             f'<div><dt>인용 상위 도메인</dt><dd>{top_dom}</dd></div>'
             f'<div><dt>네이버 계열 점유</dt><dd>{pctl(s["naver_share"])}</dd></div>'
             '</dl></div>')
    h.append('</section>')

    # 지금 할 행동 액션 바 → AI 추천 영수증
    h.append(render_action_bar(S, q, root, standalone=standalone))
    h.append(render_receipt(q, meta))

    # AI 6곳 비교 카드
    h.append('<section class="answers"><h3 class="sec-title"><span class="sec-en">AI 6곳 비교</span>AI 6곳 답변과 인용 출처</h3>')
    h.append('<p class="note">가중치 순입니다. 인용 출처 배지(공공·공식 / 언론·전문지 / 커뮤니티·블로그 / 상업·중개 / 자사 홈페이지 / 기타)는 감별기의 규칙 기반 분류이며, 링크는 GenRank.com 응답에 기록된 실제 인용 URL입니다.</p>')
    h.append('<ol class="ai-list">')
    for i, r in enumerate(q["responses"]):
        h.append(render_ai_card(r, i))
    h.append('</ol></section>')
    h.append(f'<p class="note">출처: GenRank.com · AI 추천 결과는 품질·판매 순위가 아닙니다 · 측정 주 {esc(q["week_start"])} 시작 주 (KST) · 방법론 v{esc(q["methodology_version"])}</p>')
    h.append('</article>')
    return "".join(h)


def write(path, content):
    full = os.path.join(SITE, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content)


# ------------------------------------------------------------------ 첫 화면
def build_home(S):
    meta = S["meta"]; ov = S["overall"]; F = S["findings"]
    cats = S["categories"]; regs = S["regions"]
    bm = ov["by_model"]
    top5 = sum(d["citations"] for d in ov["top_domains"][:5])
    top5_share = round(top5 / ov["total_citations"] * 100, 1)
    vov = verdict(ov["official_share"])

    def cshare(key, field):
        return cats[key]["summary"][field]
    fact1 = (f'AI 6곳이 내놓은 추천 근거 {ov["total_citations"]:,}건 가운데 <strong>공공·공식기관 인용은 {ov["official_share"]}%({ov["buckets"]["public"]}건)</strong>뿐입니다. '
             f'커뮤니티·블로그·SNS, 상업·중개 플랫폼, 자사 공식 홈페이지를 합친 ‘상업·블로그’가 {ov["commercial_share"]}%입니다. '
             f'{ov["n_questions"]}개 질문 중 <strong>{ov["zero_public_questions"]}개({F["zero_public_ratio"]}%)</strong>는 공공·공식기관 인용이 단 한 건도 없었습니다.')
    fact2 = (f'인용 5건 중 2건꼴(<strong>네이버 계열 도메인 {ov["naver_share"]}%</strong>)이 네이버 생태계입니다. '
             f'map.naver.com {ov["top_domains"][0]["citations"] if ov["top_domains"][0]["domain"] == "map.naver.com" else 0}건, m.place.naver.com, blog.naver.com, cafe.naver.com 순입니다. '
             f'상위 5개 도메인이 전체 인용의 {top5_share}%를 차지합니다.')
    fact3 = (f'같은 질문에도 AI마다 근거가 달랐습니다. GPT-6 Luna 인용의 <strong>{bm["gpt"]["official_share"]}%</strong>가 공공·공식기관인 반면 네이버 AI 탭은 <strong>{bm["naver_tab"]["official_share"]}%</strong>이고, '
             f'네이버 AI 탭 인용의 {bm["naver_tab"]["platform_share"]}%가 상업·중개 플랫폼(주로 네이버 지도·플레이스)입니다. 네이버 AI 브리핑은 인용의 {bm["naver_brief"]["community_share"]}%가 블로그·카페였습니다.')
    fact4 = (f'분야별로도 갈립니다. 보험({cshare("services-financial-insurance", "shares")["community"]}%)·대출 서비스({cshare("services-financial-loans", "shares")["community"]}%)는 블로그 의존, '
             f'교통사고·손해배상 변호사({cshare("services-legal-personal-injury", "shares")["own"]}%)는 로펌 자사 홈페이지 의존, '
             f'정형외과({cshare("services-health-orthopedics", "official_share")}%)·치과({cshare("services-health-dental", "official_share")}%)·부동산 중개업소({cshare("services-realestate-agents", "official_share")}%)는 상대적으로 공공·공식 비중이 높습니다. '
             f'지역 질문({ov["regional"]["official_share"]}%)은 전국 질문({ov["national"]["official_share"]}%)보다 공공·공식 비중이 더 낮았습니다.')
    findings = [fact1, fact2, fact3, fact4]

    # 분야 선택지
    cat_opts = "".join(f'<option value="{esc(k)}"{" selected" if k == "services-health-dental" else ""}>{esc(c["name"])}</option>' for k, c in cats.items())
    reg_opts = '<option value="national" selected>전국 (국가 지수)</option>' + "".join(f'<option value="{esc(k)}">{esc(r["label_full"])}</option>' for k, r in regs.items())
    default_q = None
    dc = cats["services-health-dental"]
    for s in dc["question_slugs"]:
        if S["questions"][s]["text"].startswith("사랑니"):
            default_q = S["questions"][s]
    default_q = default_q or S["questions"][dc["question_slugs"][0]]
    q_opts = "".join(f'<option value="{esc(s)}"{" selected" if s == default_q["slug"] else ""}>{esc(S["questions"][s]["text"])}</option>' for s in dc["question_slugs"])
    default_report = render_report(S, default_q, "", standalone=False)

    # 분야별 표
    rows = []
    for k, c in cats.items():
        s = c["summary"]
        rows.append(f'<tr><td><a href="c/{esc(k)}/index.html">{esc(c["name"])}</a></td>'
                    f'<td class="r">{s["n_questions"]}</td><td class="r">{s["total_citations"]}</td>'
                    f'<td class="r {"ok" if s["official_share"] >= 5 else "low" if s["official_share"] == 0 else ""}">{s["official_share"]}%</td>'
                    f'<td class="r">{s["commercial_share"]}%</td><td class="r">{s["naver_share"]}%</td>'
                    f'<td><a href="c/{esc(k)}/index.html">리포트 보기</a></td></tr>')
    cat_table = ('<div class="table-card"><div class="table-scroll"><table class="data-table index-table"><thead><tr><th>분야</th><th class="r">감별 질문</th><th class="r">인용</th><th class="r">공공·공식</th><th class="r">상업·블로그</th><th class="r">네이버 계열</th><th></th></tr></thead><tbody>'
                 + "".join(rows) + "</tbody></table></div></div>")

    # 지역 목록
    rrows = []
    for k, r in regs.items():
        s = r["summary"]
        rrows.append(f'<li><a href="r/{esc(k)}/index.html">{esc(r["label_full"])}</a> — 지역 질문 {s["n_questions"]}개 · 인용 {s["total_citations"]}건 · 공공·공식 {s["official_share"]}% 대 상업·블로그 {s["commercial_share"]}% · '
                     f'<a href="https://www.genrank.com/ko-kr/r/{esc(k)}" target="_blank" rel="noopener">GenRank.com {esc(r["label_full"])} 원본</a></li>')
    region_list = '<div class="panel"><ul class="col-list">' + "".join(rrows) + '<li><a href="regions/index.html">지역별 리포트 전체 보기</a></li></ul></div>'

    # 여는 순간 시나리오 칩(설명 없이 바로 쓰는 진입점)
    scenario_defs = [
        ("사랑니 발치 치과, 예약 전", "services-health-dental", "national", "health-dental-best-wisdom-tooth"),
        ("보험 가입 직전", "services-financial-insurance", "national", None),
        ("수학학원 등록 전", "services-education-math", "national", None),
        ("교통사고 변호사 선임 전", "services-legal-personal-injury", "national", None),
        ("천안 치과 예약 전", "services-health-dental", "cheonan", None),
    ]
    chips = []
    for label, ck, rg, qs in scenario_defs:
        if rg != "national":
            m = regs.get(rg, {}).get("categories", {}).get(ck)
            if not (m and m.get("available")):
                continue
            qs = qs or m["slug"]
        else:
            qs = qs or (cats[ck]["question_slugs"][0] if cats[ck]["question_slugs"] else None)
        if not qs or qs not in S["questions"]:
            continue
        chips.append(f'<button type="button" class="scenario-chip" data-cat="{esc(ck)}" data-region="{esc(rg)}" data-q="{esc(qs)}">{esc(label)}</button>')
    scenarios_html = ('<div class="scenario-row" role="group" aria-label="바로 감별해 볼 상황"><span class="scenario-label">지금 바로</span>' + "".join(chips) + '</div>')

    wk_next = next_week_start(meta["week_start"])

    body = f'''
<div class="wrap">
  <section class="hero">
    <div class="hero-main">
      <p class="eyebrow">이번 주의 문제 · 측정 주 {esc(meta["week_start"])} 시작 · 병원 예약·보험 가입·학원 등록 직전에 여는 화면</p>
      <h1 class="hero-title">병원 예약·보험 가입 직전, AI가 추천해 준 곳이 <span class="hl-bad">광고</span>인지 <span class="hl-good">공식 근거</span>인지 10초 만에 가려내는 소비자용 팩트체크 데스크</h1>
      <p class="hero-sub">AI가 추천한 병원·변호사·학원·보험, 그 근거는 공식 자료일까 광고·블로그일까? GenRank.com이 AI 6곳에 실제로 던진 질문과 받은 답변을 바탕으로 인용 URL {ov["total_citations"]:,}건을 여섯 가지 출처 성격으로 분류했습니다. 질문을 고르면 판정과 함께 <strong>AI 추천 영수증</strong>, <strong>지금 할 행동</strong>(공식 기관 교차 확인·실시간 API v2 재조회·감별함 저장)까지 한 화면에서 끝납니다.</p>
      {scenarios_html}
      <p class="hero-meta">측정 주 <strong>{esc(meta["week_start"])}</strong> 시작 (KST) · 방법론 v{esc(meta["methodology_version"])} · 분야 {ov["n_categories"]} · 질문 {ov["n_questions"]}개(전국 {ov["n_national"]}, 지역 {ov["n_regional"]}) · AI 응답 {ov["n_responses"]}건 · 인용 {ov["total_citations"]:,}건 · <a href="about/index.html">방법론과 분류 기준</a></p>
    </div>
    <div class="hero-side">
      <div class="hero-panel">
        <div class="signal-line">{signal_badge(vov)}
          <span class="signal-caption">AI 6곳 추천 근거의 <strong>{ov["commercial_share"]}%</strong>가 상업·블로그</span>
        </div>
        {stackbar(ov["buckets"], ov["total_citations"], "gauge-lg")}
        {legend(ov["buckets"], ov["total_citations"], short=True)}
        <p class="hero-foot">공공·공식기관 인용은 <strong>{ov["official_share"]}%</strong>({ov["buckets"]["public"]}건) · {ov["n_questions"]}개 질문 중 <strong>{ov["zero_public_questions"]}개({F["zero_public_ratio"]}%)</strong>는 공공·공식 인용 0건</p>
      </div>
      <aside class="gamham" id="gamham" aria-labelledby="gamham-title">
        <div class="gamham-head">
          <div><p class="kicker">내 감별함 · 관심 질문 저장</p><h2 id="gamham-title">일요일에 다시 열어볼 질문</h2></div>
          <span class="gamham-count" id="gamham-count">0개</span>
        </div>
        <p class="gamham-next" id="gamham-next">다음 측정 주 <strong>{esc(wk_next)} (일) 00:00 KST</strong> — GenRank.com은 일요일마다 새 주 측정을 시작합니다. 질문을 저장해 두면 그날 새 수치와 나란히 비교해 보여 드리고, 일정에도 넣어 드립니다.</p>
        <ul class="gamham-list" id="gamham-list"><li class="gamham-empty">아직 담긴 질문이 없습니다. 아래 감별 결과의 <strong>‘내 감별함에 담기’</strong>를 누르면 저장한 질문의 공공·상업 비율과 측정 주가 여기에 쌓입니다.</li></ul>
        <div class="gamham-actions">
          <a class="btn btn-ghost btn-sm" id="gamham-cal" href="https://calendar.google.com/calendar/render?action=TEMPLATE&amp;text=GenRank+%EA%B0%90%EB%B3%84+%EA%B2%B0%EA%B3%BC+%EC%9E%AC%ED%99%95%EC%9D%B8&amp;dates={esc(wk_next.replace("-", ""))}T000000Z/{esc(wk_next.replace("-", ""))}T003000Z&amp;details=%EC%83%88+%EC%B8%A1%EC%A0%95+%EC%A3%BC+GenRank.com+%EA%B0%90%EB%B3%84+%EA%B2%B0%EA%B3%BC+%ED%99%95%EC%9D%B8" target="_blank" rel="noopener">일요일 재확인 일정 넣기</a>
          <button type="button" class="btn btn-ghost btn-sm" id="gamham-export-json">JSON 내보내기</button>
          <button type="button" class="btn btn-ghost btn-sm" id="gamham-export-txt">텍스트 복사</button>
        </div>
      </aside>
    </div>
  </section>

  <section class="desk" id="desk">
    <div class="desk-head">
      <div><p class="eyebrow">감별 데스크</p><h2>분야·지역·질문을 골라 실시간으로 감별하기</h2></div>
      <span class="desk-meta">측정 주 {esc(meta["week_start"])} 시작 · 방법론 v{esc(meta["methodology_version"])} · 출처 GenRank.com</span>
    </div>
    <div class="desk-controls">
      <div class="field"><label for="sel-cat">분야</label><select id="sel-cat">{cat_opts}</select></div>
      <div class="field"><label for="sel-region">지역</label><select id="sel-region">{reg_opts}</select></div>
      <div class="field"><label for="sel-q">질문</label><select id="sel-q">{q_opts}</select></div>
    </div>
    <p class="desk-hint" id="desk-hint">선택을 바꾸면 신호등 판정(근거 충분 / 편향 주의 / 광고·블로그 의존), 출처 비율 게이지, AI 추천 영수증, AI 6곳 비교가 GenRank.com 실측 스냅샷으로 다시 계산됩니다. <noscript>자바스크립트가 꺼져 있으면 기본 선택(치과 · 전국)의 리포트만 보입니다. 다른 분야·질문은 각 단독 페이지에서 볼 수 있습니다.</noscript></p>
    <div id="report-body">{default_report}</div>

    <section class="live-panel" id="live-panel" aria-labelledby="live-title">
      <div class="live-head">
        <p class="eyebrow">GenRank.com API v2 · 실시간 재조회</p>
        <h3 id="live-title">지금 이 질문을 GenRank.com API v2에 직접 다시 묻기</h3>
        <p class="note">버튼을 누르면 이 브라우저가 <code>https://www.genrank.com/api/v2/questions/{{slug}}/results</code> 와 <code>/categories/{{key}}/rankings</code> · <code>/models</code> · <code>/methodology</code> · <code>/regions</code> 를 <code>fetch()</code>로 직접 호출해, 받은 응답과 인용 출처를 이 자리에서 바로 다시 분류합니다. API 키는 선택이며 브라우저 탭(sessionStorage)에만 머무르고 이 사이트 서버로는 전송하지 않습니다. 실패하면 이유를 알리고 저장된 스냅샷(측정 주 {esc(meta["week_start"])})으로 안전하게 폴백합니다.</p>
      </div>
      <div class="live-form">
        <div class="field live-key-field">
          <label for="live-key">GenRank API 키 (선택 · 이 탭에만 보관)</label>
          <input id="live-key" type="password" autocomplete="off" spellcheck="false" placeholder="GENRANK_API_KEY 값 — 비워 두면 키 없이 호출합니다">
        </div>
        <div class="live-buttons">
          <button type="button" class="btn btn-primary" data-live="question" id="live-run">질문·응답 재조회</button>
          <button type="button" class="btn btn-ghost" data-live="rankings">분야 순위 재조회</button>
          <button type="button" class="btn btn-ghost" data-live="models">패널·방법론 확인</button>
          <button type="button" class="btn btn-ghost" data-live="regions">지역 목록 확인</button>
          <button type="button" class="btn btn-quiet" id="live-forget">키 지우기</button>
        </div>
      </div>
      <div id="live-status" class="live-status" role="status" aria-live="polite"></div>
      <div id="live-result" class="live-result" hidden></div>
    </section>
  </section>

  <section class="section" id="findings">
    <div class="section-head"><p class="eyebrow">이번 주 감별 요약</p><h2>실측 데이터에서 드러난 네 가지</h2></div>
    <div class="panel"><ol class="findings-list">
      {"".join(f'<li><span class="fnum num">{i + 1}</span><span>{t}</span></li>' for i, t in enumerate(findings))}
    </ol></div>
  </section>

  <section class="section" id="categories">
    <div class="section-head"><p class="eyebrow">분야별 리포트</p><h2>12개 고관여 분야 한눈에 보기</h2></div>
    <p class="note">고관여 12개 분야의 전국 질문(분야별 대표 3개)을 감별한 결과입니다. 분야 이름을 누르면 순위·많이 인용된 출처·질문별 리포트가 있는 단독 페이지로 갑니다. 모든 수치는 측정 주 {esc(meta["week_start"])} 시작 (KST) 기준입니다.</p>
    {cat_table}
  </section>

  <section class="section" id="regions">
    <div class="section-head"><p class="eyebrow">지역별 리포트</p><h2>천안·아산·청주·서울 강남·종로</h2></div>
    <p class="note">GenRank.com 지역 인덱스는 지역별 질문(예: “천안 치과 추천해 줘”)으로 따로 측정합니다. 천안·아산·청주는 충청권, 강남구·종로구는 서울을 대표해 골랐습니다.</p>
    {region_list}
  </section>

  <section class="section" id="how">
    <div class="section-head"><p class="eyebrow">이 리포트가 읽는 것</p><h2>근거 신뢰도와 합의도, 이렇게 계산합니다</h2></div>
    <div class="cols-2">
      <div class="panel">
        <h3 class="sec-title"><span class="sec-en">METHOD 01</span>근거 신뢰도와 신호등 판정</h3>
        <p class="note" style="margin-top:0;color:var(--ink-2)">AI 답변에 붙은 인용 URL을 도메인 규칙으로 여섯 버킷으로 나눕니다. ‘공공·공식’은 .go.kr·.or.kr·.ac.kr 같은 공공 도메인과 정부·협회·학회·대학병원 공식 사이트이고, ‘상업·블로그’는 커뮤니티·블로그·SNS + 상업·중개 플랫폼 + 자사 공식 홈페이지입니다. 한 응답이 여러 출처를 인용하면 각각 셉니다.</p>
        <p class="note">신호등 판정은 공공·공식 비율 기준입니다 — <strong>20% 이상 근거 충분</strong> · <strong>5% 이상 20% 미만 편향 주의</strong> · <strong>5% 미만 광고·블로그 의존</strong>.</p>
      </div>
      <div class="panel">
        <h3 class="sec-title"><span class="sec-en">METHOD 02</span>합의도와 쏠림</h3>
        <p class="note" style="margin-top:0;color:var(--ink-2)">합의도는 AI별 상위 3곳 지명 목록의 평균 쌍별 자카드 유사도입니다. 쏠림은 특정 도메인·네이버 계열 도메인의 인용 점유율과, AI별 최다 인용 도메인으로 봅니다. 질문 단위 수치는 표본이 작아 방향만 참고하라는 것이 GenRank.com의 안내이며, 이 리포트도 그 점을 지킵니다. <a href="about/index.html">자세한 정의와 한계</a></p>
      </div>
    </div>
  </section>
</div>
'''
    title = "AI 추천 감별기: 광고인가 근거인가 — AI 6곳 추천과 인용 출처 팩트체크"
    desc = (f"AI가 추천한 병원·변호사·학원·보험의 근거를 GenRank.com 실측 데이터로 감별합니다. 측정 주 {meta['week_start']} 기준 분야 12·질문 {ov['n_questions']}·인용 {ov['total_citations']:,}건 — "
            f"공공·공식 {ov['official_share']}% 대 상업·블로그 {ov['commercial_share']}%, 네이버 계열 {ov['naver_share']}%.")
    html_out = base_page(S, title=title, desc=desc, canonical_path="index.html", og_rel="og/home.png", rel="", body=body,
                         current="home")
    write("index.html", html_out)


# ------------------------------------------------------------------ 분야 페이지
def build_category(S, key):
    meta = S["meta"]; c = S["categories"][key]; s = c["summary"]
    root = "../../"
    week = meta["week_start"]
    qs = [S["questions"][slug] for slug in c["question_slugs"]]
    testimonials = " ".join(f"“{q['text']}”" for q in qs[:2])
    lead = (f"{c['name']} 분야에서 사람들이 AI에게 가장 많이 묻는 질문 {len(qs)}개({testimonials})에 대한 AI 6곳의 답변과 인용 출처 {s['total_citations']}건을 감별했습니다. "
            f"공공·공식기관 비중은 {s['official_share']}%, 상업·블로그 비중은 {s['commercial_share']}%입니다.")
    v = verdict(s["official_share"])

    # 질문별 표
    qrows = []
    for q in qs:
        qs_ = q["summary"]
        jac = "—" if qs_["agreement_jaccard"] is None else f'{qs_["agreement_jaccard"]}%'
        qrows.append(f'<tr><td><a href="{root}q/{esc(q["slug"])}/index.html">“{esc(q["text"])}”</a><span class="sub">{esc(q["slug"])}</span></td>'
                     f'<td class="r">{qs_["total_citations"]}</td><td class="r {"ok" if qs_["official_share"] >= 10 else "low" if qs_["official_share"] == 0 else ""}">{qs_["official_share"]}%</td>'
                     f'<td class="r">{qs_["commercial_share"]}%</td><td class="r">{qs_["naver_share"]}%</td><td class="r">{jac}</td>'
                     f'<td><a href="{esc(q["genrank_url"])}" target="_blank" rel="noopener">GenRank 원문</a></td></tr>')
    qtable = ('<div class="table-card"><div class="table-scroll"><table class="data-table"><thead><tr><th>질문</th><th class="r">인용</th><th class="r">공공·공식</th><th class="r">상업·블로그</th><th class="r">네이버 계열</th><th class="r">합의도</th><th>GenRank</th></tr></thead><tbody>'
              + "".join(qrows) + "</tbody></table></div></div>")

    # 다른(대표로 뽑지 않은) 문항
    other_qs = [q for q in c["questions_all"] if not q["has_page"]]
    other_html = ""
    if other_qs:
        items = "".join(f'<li><a href="{esc(q["genrank_url"])}" target="_blank" rel="noopener">{esc(q["text"])}</a> <span class="small">— GenRank.com 질문 페이지</span></li>' for q in other_qs[:12])
        other_html = f'<div class="panel" style="margin-top:14px"><p class="kicker ink">이 분야의 다른 활성 질문 (GenRank.com 원문)</p><ul class="col-list">{items}</ul></div>'

    # 출처 도메인 표
    drows = []
    for d in c["domains"][:15]:
        u = d["urls"][0] if d.get("urls") else None
        ut = esc((u["title"] or "")[:70]) if u else "—"
        drows.append(f'<tr><td><span class="em">{esc(d["domain"])}</span><span class="sub">GenRank 유형: {esc(d.get("genrank_type") or "—")}</span></td><td>{tag(d["bucket"])}</td>'
                     f'<td class="r">{d["responses"]}</td><td class="r">{d["questions"]}</td><td class="r">{d["models"]}</td><td>{ut}</td></tr>')
    dom_table = ('<div class="table-card"><div class="table-scroll"><table class="data-table"><thead><tr><th>인용 도메인</th><th>감별기 분류</th><th class="r">인용 응답</th><th class="r">질문</th><th class="r">AI</th><th>대표 인용 페이지</th></tr></thead><tbody>'
                 + "".join(drows) + "</tbody></table></div></div>")

    # 순위 표
    rrows = []
    for r in c["ranking"][:20]:
        if r["previous_rank"] is None:
            delta = '<span class="rank-delta">신규·비교불가</span>'
        elif r["delta"] > 0:
            delta = f'<span class="rank-delta up">▲ {r["delta"]}</span>'
        elif r["delta"] < 0:
            delta = f'<span class="rank-delta down">▼ {abs(r["delta"])}</span>'
        else:
            delta = '<span class="rank-delta">—</span>'
        rrows.append(f'<tr><td class="r em">{r["rank"]}</td><td><a href="{esc(r["genrank_url"])}" target="_blank" rel="noopener">{esc(r["name"])}</a></td>'
                     f'<td class="r">{delta}</td><td class="r">{r["previous_rank"] if r["previous_rank"] is not None else "—"}</td><td class="r">{r["score"]}</td></tr>')
    rank_table = ('<div class="table-card"><div class="table-scroll"><table class="data-table"><thead><tr><th class="r">순위</th><th>브랜드</th><th class="r">지난주 대비</th><th class="r">지난주</th><th class="r">점수</th></tr></thead><tbody>'
                  + "".join(rrows) + "</tbody></table></div></div>")

    # 언급 매트릭스
    surfaces = c["matrix_surfaces"]
    if surfaces and c["matrix_rows"]:
        trials = c["matrix_rows"][0]["cells"][0]["trials"] if c["matrix_rows"][0]["cells"] else None
        mh = '<div class="table-card"><div class="table-scroll"><table class="data-table"><thead><tr><th class="r">순위</th><th>브랜드</th>' + "".join(
            f'<th class="r">{esc(sf["ko"])}<span class="sub">가중치 {sf["weight_pct"]}%</span></th>' for sf in surfaces) + '</tr></thead><tbody>'
        for row in c["matrix_rows"]:
            cells = "".join(f'<td class="r">{cell["mentions"]}</td>' for cell in row["cells"])
            mh += f'<tr><td class="r">{row["rank"]}</td><td>{esc(row["name"])}</td>{cells}</tr>'
        mh += '</tbody></table></div></div>'
        matrix_html = (f'<h3 class="sec-title"><span class="sec-en">SURFACE MATRIX · 4 WEEKS</span>AI 6곳은 상위 브랜드를 몇 번 언급했나</h3>'
                       f'<p class="note">최근 4주 창에서 상위 15개 브랜드가 각 AI 서비스 응답에 언급된 횟수입니다(각 칸의 분모: 그 AI 서비스의 측정 응답 {trials}건). 가중치가 높은 AI의 언급이 GenRank.com 점수에 더 크게 반영됩니다.</p>{mh}')
    else:
        matrix_html = ""

    # 최근 순위 흐름 (최근 6주)
    hw = c.get("history_weeks") or []
    if c.get("history_top") and hw:
        last = hw[-6:]
        hh = '<div class="table-card"><div class="table-scroll"><table class="data-table"><thead><tr><th>브랜드</th>' + "".join(f'<th class="r">{esc(w[0][5:])}</th>' for w in last) + '</tr></thead><tbody>'
        for e in c["history_top"][:6]:
            ranks = e["ranks"][-6:]
            hh += f'<tr><td>{esc(e["name"])}</td>' + "".join(f'<td class="r">{rk if rk is not None else "—"}</td>' for rk in ranks) + '</tr>'
        hh += '</tbody></table></div></div>'
        hist_html = f'<h3 class="sec-title"><span class="sec-en">RANK HISTORY · 6 WEEKS</span>최근 6주 순위 흐름</h3><p class="note">각 주 일요일(KST) 시작 에디션의 카테고리 순위입니다. 방법론 대 버전이 바뀐 주(12-06 v7.0)에는 비교에 유의하세요.</p>{hh}'
    else:
        hist_html = ""

    # 지역별 링크
    reg_links = []
    for rslug, r in S["regions"].items():
        m = r["categories"].get(key)
        if m and m.get("available"):
            reg_links.append(f'<li><a href="{root}r/{esc(rslug)}/index.html">{esc(r["label_full"])}</a> — “{esc(m["text"])}” <a href="{root}q/{esc(m["slug"])}/index.html">질문 리포트</a> · '
                             f'<a href="https://www.genrank.com/ko-kr/c/{esc(key)}/r/{esc(rslug)}" target="_blank" rel="noopener">GenRank 원문</a></li>')
    regs_html = ('<h3 class="sec-title"><span class="sec-en">BY REGION</span>이 분야의 지역 질문</h3><div class="panel"><ul class="col-list">' + "".join(reg_links) + '</ul></div>') if reg_links else ""

    sh = s["shares"]
    body = f'''
<div class="wrap">
  <p class="crumb"><a href="{root}index.html">홈</a> › 분야별 리포트 › {esc(c["name"])}</p>
  <header class="page-head">
    <p class="kicker">분야 리포트 · 고관여 {len(qs)}문항 감별</p>
    <h1>{esc(c["name"])}</h1>
    <p class="lede">{esc(lead)}</p>
    <p class="meta-line">측정 주 <strong>{esc(week)}</strong> 시작 주 (KST) · 방법론 v{esc(meta["methodology_version"])} · 출처 <a href="{esc(c["genrank_url"])}" target="_blank" rel="noopener">GenRank.com {esc(c["name"])} 카테고리 페이지</a> · 카테고리 순위 {c["ranking_total"]}개 브랜드 중 상위 20개 표시</p>
  </header>

  <section class="summary-card">
    <div>
      <div class="signal-line">{signal_badge(v)}<span class="signal-caption">이 분야 대표 질문 {s["n_questions"]}개의 인용 근거는 <strong>{esc(v[1])}</strong></span></div>
      <p class="big-figure">공공·공식 <span class="num official">{s["official_share"]}%</span> <span class="vs">대</span> 상업·블로그 <span class="num commercial">{s["commercial_share"]}%</span></p>
      {stackbar(s["buckets"], s["total_citations"], "gauge-lg")}
      {legend(s["buckets"], s["total_citations"])}
      <p class="note">분야 대표 질문 {s["n_questions"]}개의 응답 인용 URL {s["total_citations"]}건을 감별기 규칙으로 분류한 결과입니다. 출처: GenRank.com, 측정 주 {esc(week)} 시작.</p>
    </div>
    <div class="summary-side">
      <dl class="kv-list">
        <div><dt>감별 질문</dt><dd>{s["n_questions"]}개</dd></div>
        <div><dt>인용 URL</dt><dd>{s["total_citations"]}건 · 공공·공식 {s["buckets"]["public"]}건</dd></div>
        <div><dt>커뮤니티·블로그·SNS</dt><dd>{sh["community"]}%</dd></div>
        <div><dt>상업·중개 플랫폼</dt><dd>{sh["platform"]}%</dd></div>
        <div><dt>자사 공식 홈페이지</dt><dd>{sh["own"]}%</dd></div>
        <div><dt>언론·전문지 / 기타</dt><dd>{s["media_share"]}% / {sh["other"]}%</dd></div>
        <div><dt>네이버 계열 점유</dt><dd>{s["naver_share"]}% · {s["naver_citations"]}건</dd></div>
      </dl>
    </div>
  </section>

  {render_verify_panel([(key, c["name"])], c["name"] + " 분야 공신력 교차 확인")}

  <h3 class="sec-title"><span class="sec-en">EVIDENCE TRUST</span>질문별 근거 신뢰도와 합의도</h3>
  {qtable}
  {other_html}

  <div class="cols-2" style="margin-top:8px">
    <div class="panel">
      <h3 class="sec-title"><span class="sec-en">TOP CITED DOMAINS</span>많이 인용된 출처 도메인</h3>
      {dom_table}
      <p class="note">GenRank.com <code>/categories/{esc(key)}/citations</code>의 그 주 인용 집계(상위 30개 도메인 중 15개 표시)입니다. ‘GenRank 유형’은 GenRank.com 자체 분류(portal·directory·community 등 9종), ‘감별기 분류’는 이 리포트의 6버킷입니다.</p>
    </div>
    <div class="panel">
      <h3 class="sec-title"><span class="sec-en">AI BY AI</span>AI별 인용 출처 성향</h3>
      <div class="table-scroll"><table class="data-table"><thead><tr><th>AI</th><th class="r">인용 응답</th><th class="r">공공·공식</th><th class="r">커뮤니티</th><th class="r">상업·중개</th><th class="r">자사</th></tr></thead><tbody>
      {"".join(f'<tr><td>{esc(r["ko"])}</td><td class="r">{r["total"]}</td><td class="r">{r["official_pct"]}%</td><td class="r">{r["community_pct"]}%</td><td class="r">{r["platform_pct"]}%</td><td class="r">{r["own_pct"]}%</td></tr>' for r in c["cit_model_rows"])}
      </tbody></table></div>
      <p class="note">GenRank.com 카테고리 인용 집계(그 주의 응답 단위, 도메인별 responses 합)를 감별기 버킷으로 다시 묶었습니다. 한 응답이 여러 도메인을 인용하면 중복 집계될 수 있습니다.</p>
      <h3 class="sec-title"><span class="sec-en">GENRANK RANKING</span>GenRank.com 순위 상위 20 (전국)</h3>
      {rank_table}
      <p class="note">GenRank.com 점수는 AI 6곳이 브랜드를 언급한 빈도·순위·가중치를 합산한 가시성 점수로, 같은 카테고리·같은 주에서만 비교합니다. 이 순위는 품질·판매 순위가 아니며, GenRank.com 원문에서 전체 순위를 확인하세요. 측정 주 {esc(week)} 시작 (KST) · <a href="{esc(c["genrank_url"])}" target="_blank" rel="noopener">GenRank.com {esc(c["name"])} 페이지</a>.</p>
    </div>
  </div>

  {matrix_html}
  {hist_html}
  {regs_html}
</div>
'''
    title = f"{c['name']} AI 추천 근거 감별 — 공공·공식 {s['official_share']}% 대 상업·블로그 {s['commercial_share']}% | AI 추천 감별기"
    desc = (f"{c['name']} 분야 질문 {s['n_questions']}개에 대한 AI 6곳의 답변과 인용 출처 {s['total_citations']}건 분석. 공공·공식 {s['official_share']}% vs 상업·블로그 {s['commercial_share']}%, "
            f"네이버 계열 {s['naver_share']}%. 측정 주 {week} · 출처 GenRank.com")
    out = base_page(S, title=title, desc=desc, canonical_path=f"c/{key}/index.html", og_rel=f"og/c-{key}.png", rel=root,
                    body=body, current="cats")
    write(f"c/{key}/index.html", out)


# ------------------------------------------------------------------ 질문 페이지
def build_question(S, q):
    meta = S["meta"]; slug = q["slug"]; root = "../../"
    cat = S["categories"][q["category_key"]]
    reg = S["regions"].get(q["region_slug"]) if q.get("region_slug") else None
    s = q["summary"]
    v = verdict(s["official_share"])
    crumb = f'<p class="crumb"><a href="{root}index.html">홈</a> › <a href="{root}c/{esc(q["category_key"])}/index.html">{esc(cat["name"])}</a>'
    if reg:
        crumb += f' › <a href="{root}r/{esc(q["region_slug"])}/index.html">{esc(reg["label_full"])}</a>'
    crumb += ' › 질문 리포트</p>'
    kicker = f'{"지역 질문" if reg else "질문 감별"} · {esc(cat["name"])}' + (f' · {esc(reg["label_full"])}' if reg else "")
    body = f'''
<div class="wrap">
  {crumb}
  <header class="page-head">
    <p class="kicker">{kicker}</p>
    <h1>“{esc(q["text"])}”</h1>
    <p class="lede">AI 6곳이 이 질문에 내놓은 원문 답변과 실제 인용 출처를 감별했습니다. 인용 {s["total_citations"]}건 중 공공·공식기관 {s["official_share"]}%, 상업·블로그 {s["commercial_share"]}%입니다.</p>
    <p class="meta-line">{signal_badge(v)} <span style="margin-left:6px">측정 주 <strong>{esc(meta["week_start"])}</strong> 시작 주 (KST) · 방법론 v{esc(meta["methodology_version"])} · 출처 <a href="{esc(q["genrank_url"])}" target="_blank" rel="noopener">GenRank.com 원본 질문 페이지</a></span></p>
  </header>
  <div class="panel" style="margin-top:16px">{render_report(S, q, root, standalone=True)}</div>
</div>
'''
    title = f"“{q['text']}” AI 6곳 인용 출처 감별 — 공공·공식 {s['official_share']}% 대 상업·블로그 {s['commercial_share']}% | AI 추천 감별기"
    desc = (f"“{q['text']}”에 대한 AI 6곳의 원문 답변과 인용 {s['total_citations']}건을 분류. 공공·공식 {s['official_share']}%, 커뮤니티·블로그 {s['shares']['community']}%, "
            f"상업·중개 {s['shares']['platform']}%, 자사 홈페이지 {s['shares']['own']}%. 측정 주 {meta['week_start']} · 출처 GenRank.com")
    out = base_page(S, title=title, desc=desc, canonical_path=f"q/{slug}/index.html", og_rel=f"og/q-{slug}.png", rel=root, body=body, current="")
    write(f"q/{slug}/index.html", out)


# ------------------------------------------------------------------ 지역 페이지
def build_region(S, rslug):
    meta = S["meta"]; r = S["regions"][rslug]; s = r["summary"]; root = "../../"
    week = meta["week_start"]
    v = verdict(s["official_share"])
    rows = []
    for key, c in S["categories"].items():
        m = r["categories"].get(key)
        if m and m.get("available"):
            q = S["questions"][m["slug"]]; qs = q["summary"]
            jac = "—" if qs["agreement_jaccard"] is None else f'{qs["agreement_jaccard"]}%'
            rows.append(f'<tr><td><a href="{root}c/{esc(key)}/index.html">{esc(c["name"])}</a>'
                        f'<span class="sub"><a href="https://www.genrank.com/ko-kr/c/{esc(key)}/r/{esc(rslug)}" target="_blank" rel="noopener">GenRank {esc(r["label_full"])} {esc(c["name"])} 원본 ↗</a></span></td>'
                        f'<td><a href="{root}q/{esc(q["slug"])}/index.html">“{esc(q["text"])}”</a></td>'
                        f'<td class="r">{qs["total_citations"]}</td>'
                        f'<td class="r {"ok" if qs["official_share"] >= 10 else "low" if qs["official_share"] == 0 else ""}">{qs["official_share"]}%</td>'
                        f'<td class="r">{qs["commercial_share"]}%</td><td class="r">{qs["naver_share"]}%</td><td class="r">{jac}</td>'
                        f'<td><a href="{esc(q["genrank_url"])}" target="_blank" rel="noopener">GenRank 원문</a></td></tr>')
        else:
            rows.append(f'<tr><td><a href="{root}c/{esc(key)}/index.html">{esc(c["name"])}</a>'
                        f'<span class="sub"><a href="https://www.genrank.com/ko-kr/c/{esc(key)}/r/{esc(rslug)}" target="_blank" rel="noopener">GenRank 원본 ↗</a></span></td><td class="small">이 지역은 측정 문항 없음 — 전국 지수만 있음</td>'
                        f'<td class="r">—</td><td class="r">—</td><td class="r">—</td><td class="r">—</td><td class="r">—</td><td><a href="{root}c/{esc(key)}/index.html">전국 리포트</a></td></tr>')
    table = ('<div class="table-card"><div class="table-scroll"><table class="data-table"><thead><tr><th>분야</th><th>지역 질문</th><th class="r">인용</th><th class="r">공공·공식</th><th class="r">상업·블로그</th><th class="r">네이버 계열</th><th class="r">합의도</th><th>GenRank</th></tr></thead><tbody>'
             + "".join(rows) + "</tbody></table></div></div>")
    others = "".join(f'<li><a href="{root}r/{esc(k)}/index.html">{esc(v_["label_full"])}</a> — 질문 {v_["summary"]["n_questions"]}개 · '
                     f'<a href="https://www.genrank.com/ko-kr/r/{esc(k)}" target="_blank" rel="noopener">GenRank 원본</a></li>' for k, v_ in S["regions"].items() if k != rslug)
    avail_pairs = [(key, c["name"]) for key, c in S["categories"].items() if r["categories"].get(key, {}).get("available")]
    sh = s["shares"]
    body = f'''
<div class="wrap">
  <p class="crumb"><a href="{root}index.html">홈</a> › <a href="{root}regions/index.html">지역별 리포트</a> › {esc(r["label_full"])}</p>
  <header class="page-head">
    <p class="kicker">지역 리포트 · {esc(r["label_long"])}</p>
    <h1>{esc(r["label_full"])} AI 추천 감별 리포트</h1>
    <p class="lede">{esc(r["label_full"])} 지역의 “{esc(r["label"])} OO 추천해 줘” 질문 {s["n_questions"]}개에 대한 AI 6곳의 답변과 인용 출처 {s["total_citations"]}건을 감별했습니다. 공공·공식 {s["official_share"]}%, 상업·블로그 {s["commercial_share"]}%입니다.</p>
    <p class="meta-line">측정 주 <strong>{esc(week)}</strong> 시작 주 (KST) · 방법론 v{esc(meta["methodology_version"])} · 출처 <a href="https://www.genrank.com/ko-kr/r/{esc(rslug)}" target="_blank" rel="noopener">GenRank.com {esc(r["label_full"])} 지역 페이지</a> · 지역 질문은 지역마다 따로 측정됩니다</p>
  </header>

  <section class="summary-card">
    <div>
      <div class="signal-line">{signal_badge(v)}<span class="signal-caption">이 지역 질문 {s["n_questions"]}개의 인용 근거는 <strong>{esc(v[1])}</strong></span></div>
      <p class="big-figure">공공·공식 <span class="num official">{s["official_share"]}%</span> <span class="vs">대</span> 상업·블로그 <span class="num commercial">{s["commercial_share"]}%</span></p>
      {stackbar(s["buckets"], s["total_citations"], "gauge-lg")}
      {legend(s["buckets"], s["total_citations"])}
      <p class="note">지역 질문 {s["n_questions"]}개의 응답 인용 URL {s["total_citations"]}건을 감별기 규칙으로 분류한 결과입니다. 출처: GenRank.com, 측정 주 {esc(week)} 시작.</p>
    </div>
    <div class="summary-side">
      <dl class="kv-list">
        <div><dt>지역 질문</dt><dd>{s["n_questions"]}개</dd></div>
        <div><dt>인용 URL</dt><dd>{s["total_citations"]}건 · 공공·공식 {s["buckets"]["public"]}건</dd></div>
        <div><dt>커뮤니티·블로그·SNS</dt><dd>{sh["community"]}%</dd></div>
        <div><dt>상업·중개 플랫폼</dt><dd>{sh["platform"]}%</dd></div>
        <div><dt>자사 공식 홈페이지</dt><dd>{sh["own"]}%</dd></div>
        <div><dt>언론·전문지 / 기타</dt><dd>{s["media_share"]}% / {sh["other"]}%</dd></div>
        <div><dt>네이버 계열 점유</dt><dd>{s["naver_share"]}% · {s["naver_citations"]}건</dd></div>
      </dl>
    </div>
  </section>

  {render_verify_panel(avail_pairs, r["label_full"] + " 지역 공신력 교차 확인")}

  <h3 class="sec-title"><span class="sec-en">LOCAL QUESTIONS</span>{esc(r["label"])} 지역 질문별 감별 결과</h3>
  {table}
  <p class="note">‘측정 문항 없음’은 GenRank.com 지역 인덱스가 아직 그 (분야, 지역) 조합의 질문을 공개하지 않았다는 뜻입니다(예: 보험·대출은 지역 질문이 없고 전국 지수로만 측정).</p>

  <div class="cols-2" style="margin-top:8px">
    <div class="panel">
      <h3 class="sec-title"><span class="sec-en">CITATION MIX</span>이 지역 인용 출처 구성</h3>
      {stackbar(s["buckets"], s["total_citations"], "gauge-lg")}
      {legend(s["buckets"], s["total_citations"])}
      <p class="note">출처: GenRank.com · 측정 주 {esc(week)} 시작 (KST) · 방법론 v{esc(meta["methodology_version"])}</p>
    </div>
    <div class="panel">
      <h3 class="sec-title"><span class="sec-en">OTHER REGIONS</span>다른 지역</h3>
      <ul class="col-list">{others}<li><a href="{root}regions/index.html">지역 전체 보기</a></li></ul>
    </div>
  </div>
</div>
'''
    title = f"{r['label_full']} AI 추천 감별 리포트 — 공공·공식 {s['official_share']}% 대 상업·블로그 {s['commercial_share']}% | AI 추천 감별기"
    desc = (f"{r['label_full']} 지역 질문 {s['n_questions']}개에 대한 AI 6곳의 추천 답변과 인용 출처 {s['total_citations']}건 분석. 공공·공식 {s['official_share']}% vs 상업·블로그 {s['commercial_share']}%. "
            f"측정 주 {week} · 출처 GenRank.com")
    out = base_page(S, title=title, desc=desc, canonical_path=f"r/{rslug}/index.html", og_rel=f"og/r-{rslug}.png", rel=root, body=body, current="regions")
    write(f"r/{rslug}/index.html", out)


def build_regions_index(S):
    meta = S["meta"]; root = "../"
    rows = []
    for k, r in S["regions"].items():
        s = r["summary"]
        rows.append(f'<tr><td><a href="{root}r/{esc(k)}/index.html">{esc(r["label_full"])}</a></td><td>{esc(r["label_long"])}</td>'
                    f'<td class="r">{s["n_questions"]}</td><td class="r">{s["total_citations"]}</td>'
                    f'<td class="r {"ok" if s["official_share"] >= 5 else "low" if s["official_share"] == 0 else ""}">{s["official_share"]}%</td>'
                    f'<td class="r">{s["commercial_share"]}%</td><td class="r">{s["naver_share"]}%</td><td><a href="{root}r/{esc(k)}/index.html">리포트</a> · '
                    f'<a href="https://www.genrank.com/ko-kr/r/{esc(k)}" target="_blank" rel="noopener">GenRank 원본</a></td></tr>')
    table = ('<div class="table-card"><div class="table-scroll"><table class="data-table"><thead><tr><th>지역</th><th>범위</th><th class="r">질문</th><th class="r">인용</th><th class="r">공공·공식</th><th class="r">상업·블로그</th><th class="r">네이버 계열</th><th></th></tr></thead><tbody>'
             + "".join(rows) + "</tbody></table></div></div>")
    body = f'''
<div class="wrap">
  <p class="crumb"><a href="{root}index.html">홈</a> › 지역별 리포트</p>
  <header class="page-head">
    <p class="kicker">지역별 리포트</p>
    <h1>천안 · 아산 · 청주 · 서울 강남·종로</h1>
    <p class="lede">GenRank.com 지역 인덱스는 “천안 치과 추천해 줘”처럼 지역 이름이 들어간 질문을 지역마다 따로 측정합니다. 천안·아산·청주(충청권)와 서울 강남구·종로구를 골라 12개 고관여 분야의 지역 질문을 감별했습니다.</p>
    <p class="meta-line">측정 주 <strong>{esc(meta["week_start"])}</strong> 시작 주 (KST) · 방법론 v{esc(meta["methodology_version"])} · 출처 GenRank.com</p>
  </header>
  {table}
  <p class="note">GenRank.com 지역 질문의 측정 주기는 국가 지수와 같은 주간입니다. 지역별 질문이 없는 (분야, 지역) 조합은 각 지역 페이지에 ‘측정 문항 없음’으로 표시했습니다.</p>
</div>
'''
    title = "지역별 AI 추천 감별 리포트 — 천안·아산·청주·서울 | AI 추천 감별기"
    desc = f"천안·아산·청주·서울 강남·종로의 지역 질문별 AI 6곳 추천 답변과 인용 출처를 감별. 측정 주 {meta['week_start']} · 출처 GenRank.com"
    write("regions/index.html", base_page(S, title=title, desc=desc, canonical_path="regions/index.html", og_rel="og/regions.png", rel=root, body=body, current="regions"))


# ------------------------------------------------------------------ 방법론 페이지
def build_about(S):
    meta = S["meta"]; ov = S["overall"]; root = "../"
    try:
        dt = datetime.datetime.fromisoformat(meta["collected_at"].replace("Z", "+00:00"))
        collected_kst = (dt.astimezone(datetime.timezone(datetime.timedelta(hours=9)))).strftime("%Y-%m-%d %H:%M KST")
    except Exception:
        collected_kst = meta["collected_at"]
    models = meta["models"]
    model_rows = "".join(f'<tr><td>{esc(m["ko"])}</td><td>{esc(m["name"])}</td><td>{esc(m["provider"])}</td><td class="r">{m["weight_pct"]}%</td></tr>' for m in models)
    b = ov["buckets"]; sh = ov["shares"]
    bucket_rows = ""
    for k in BUCKET_ORDER:
        bucket_rows += f'<tr><td>{tag(k)} {esc(full(k))}</td><td class="r">{b[k]}</td><td class="r">{sh[k]}%</td></tr>'
    body = f'''
<div class="wrap">
  <p class="crumb"><a href="{root}index.html">홈</a> › 방법론과 분류 기준</p>
  <header class="page-head">
    <p class="kicker">방법론 · 데이터 · 한계 · AI 도구</p>
    <h1>이 리포트는 어떻게 만들었나</h1>
    <p class="lede">“AI 추천 감별기”는 GenRank.com이 공개 API로 제공하는 AI 추천 측정 데이터를 받아, 각 AI 답변에 실제로 붙은 인용 출처를 분류하고 AI 간 합의도와 쏠림을 계산하는 팩트체크 리포트입니다.</p>
  </header>

  <h3 class="sec-title"><span class="sec-en">01 · DATA</span>데이터와 측정 주</h3>
  <div class="panel">
  <p>모든 수치는 <a href="https://www.genrank.com" target="_blank" rel="noopener">GenRank.com</a> 공개 API v2(한국어 지수, <code>language=ko</code>)의 응답입니다. 스냅샷 수집 시각은 {esc(collected_kst)}, 측정 주는 <strong>{esc(week_text(meta["week_start"]))}</strong> KST이며, GenRank 방법론 버전은 v{esc(meta["methodology_version"])}입니다. 한국어 지수는 주 1회(일요일 00:00 KST 시작) 측정되고, 새 주의 측정이 끝나면 갱신합니다.</p>
  <p>이번 스냅샷 규모: 고관여 <strong>{ov["n_categories"]}개 분야</strong>, <strong>{ov["n_questions"]}개 질문</strong>(전국 대표 질문 {ov["n_national"]}개 + 지역 질문 {ov["n_regional"]}개), <strong>{ov["n_regions"]}개 지역</strong>(천안·아산·청주·서울 강남구·서울 종로구), AI 응답 {ov["n_responses"]}건(빈 응답 {ov["n_empty_responses"]}건 별도 표기), 인용 URL <strong>{ov["total_citations"]:,}건</strong>, 인용 도메인 {ov["distinct_domains"]}개.</p>
  </div>

  <h3 class="sec-title"><span class="sec-en">02 · PANEL</span>AI 6곳 측정 패널과 가중치</h3>
  <div class="panel">
  <div class="table-scroll"><table class="data-table"><thead><tr><th>표시 이름</th><th>GenRank 이름</th><th>제공자</th><th class="r">가중치</th></tr></thead><tbody>{model_rows}</tbody></table></div>
  <p class="note">GenRank.com 방법론 v7.2의 한국어 패널입니다. GenRank.com 점수에는 가중치가 반영되지만, 이 리포트의 ‘근거 신뢰도’와 ‘합의도’는 <strong>가중치를 적용하지 않은 단순 인용 건수·지명 집합</strong> 기준입니다.</p>
  </div>

  <h3 class="sec-title"><span class="sec-en">03 · BUCKETS</span>인용 출처 6분류와 신호등 판정</h3>
  <div class="panel">
  <p>질문별 응답에 기록된 인용 URL의 도메인을 규칙으로 분류합니다. 공공기관 도메인(.go.kr, .or.kr, .ac.kr, .gov 등), 언론·전문지·학술지 목록, 블로그·카페·SNS 플랫폼(blog.naver.com, cafe.naver.com, kin.naver.com, tistory.com, youtube.com 등), 상업·중개·디렉터리 플랫폼(네이버 지도·플레이스, 병원 예약·정보 사이트, 학원·부동산·보험 비교 플랫폼), 자사 공식 홈페이지(병원·법무법인·노무법인·학원·보험사·부동산 등의 자체 도메인)로 나누고, 어디에도 해당하지 않으면 기타로 둡니다. 제목의 기관·업체 표지와 정보성 표지(추천·순위·비교·총정리 등)를 보조 신호로 씁니다.</p>
  <p><strong>‘근거 신뢰도’(공공·공식 비율)</strong>는 인용 URL 중 공공·공식기관 버킷의 비율이고, <strong>‘상업·블로그 비율’</strong>은 커뮤니티·블로그·SNS + 상업·중개 플랫폼 + 자사 공식 홈페이지의 합입니다. 언론·전문지와 기타는 따로 표시합니다.</p>
  <p><strong>신호등 판정</strong>은 공공·공식 비율을 기준으로 합니다 — 20% 이상 <span class="signal-badge signal-good"><i class="signal-dot" aria-hidden="true"></i>근거 충분</span> · 5% 이상 20% 미만 <span class="signal-badge signal-warn"><i class="signal-dot" aria-hidden="true"></i>편향 주의</span> · 5% 미만 <span class="signal-badge signal-bad"><i class="signal-dot" aria-hidden="true"></i>광고·블로그 의존</span>. 전체 {ov["total_citations"]:,}건의 분류 결과는 다음 표와 같습니다.</p>
  <div class="table-scroll"><table class="data-table"><thead><tr><th>버킷</th><th class="r">인용 건수</th><th class="r">비율</th></tr></thead><tbody>{bucket_rows}</tbody></table></div>
  <p class="note">한계: 분류는 도메인 단위 규칙 기반이며, 상위 도메인과 대표 제목을 사람이 검수했지만 꼬리 도메인(개별 업체 홈페이지·정보성 블로그)에는 추정이 섞일 수 있습니다. 예를 들어 병원의 자사 블로그(blog.○○.co.kr)는 커뮤니티·블로그로, 법무법인이 .org 도메인으로 운영하는 홍보 사이트는 자사 홈페이지로 분류하는 식의 보정을 적용했습니다. 한 응답이 여러 출처를 인용하면 인용 건수는 각각 셉니다(응답 단위와 다름).</p>
  </div>

  <h3 class="sec-title"><span class="sec-en">04 · METRICS</span>합의도와 쏠림 지표</h3>
  <div class="panel">
  <ul class="col-list">
    <li><strong>합의도</strong> — AI별로 답변이 지명한 곳의 상위 3개 이름 집합을 만들고, 지명이 있는 AI끼리 쌍별 자카드 유사도(교집합 ÷ 합집합)를 구해 평균한 값입니다. 0%는 상위 3곳이 서로 전혀 겹치지 않음, 100%는 완전 일치입니다.</li>
    <li><strong>가장 많이 꼽은 곳</strong> — AI 6곳 중 몇 곳이 상위 3곳에 같은 곳을 올렸는지를 봅니다.</li>
    <li><strong>쏠림</strong> — 질문 인용에서 가장 많은 비중을 차지한 단일 도메인, 그리고 네이버 계열(*.naver.com) 도메인의 점유율입니다. AI별로는 최다 인용 도메인과 그 점유율을 함께 봅니다.</li>
    <li><strong>GenRank.com 순위</strong> — 카테고리 페이지의 순위·점수는 GenRank.com이 공개한 값을 그대로 옮긴 것이며, 감별기가 다시 계산하지 않습니다. 점수는 같은 카테고리·같은 주에서만 비교할 수 있습니다.</li>
  </ul>
  </div>

  <h3 class="sec-title"><span class="sec-en">05 · CAVEATS</span>읽을 때 주의할 점</h3>
  <div class="panel">
  <ul class="col-list">
    <li>질문 하나의 수치는 AI별 응답 표본이 작아 방향만 참고하고, 판단은 카테고리 순위로 하라는 것이 GenRank.com의 안내입니다. 이 리포트의 질문 단위 비율도 같은 한계를 가집니다.</li>
    <li>‘자사 공식 홈페이지’와 ‘커뮤니티·블로그’는 모두 이해관계가 있는 출처지만 성격이 다릅니다. 그래서 ‘상업·블로그’ 합계와 함께 6버킷을 모두 보여 줍니다.</li>
    <li>GenRank.com 자체 출처 유형(portal, directory, community 등 9종)과 이 리포트의 6버킷은 기준이 다릅니다. 예를 들어 GenRank.com은 blog.naver.com을 portal로 분류하지만, 감별기는 ‘커뮤니티·블로그’로 분류합니다.</li>
    <li>GenRank.com의 AI 추천 순위는 품질·판매 순위가 아닙니다. 이 리포트는 GenRank.com이 보증하거나 후원하지 않으며, 출처 표기 조건에 따라 데이터를 가공·분석해 보여 줍니다.</li>
  </ul>
  </div>

  <h3 class="sec-title"><span class="sec-en">06 · AI TOOLS</span>AI 도구 사용 범위</h3>
  <div class="panel">
  <p>수집 스크립트, 분류 규칙, 분석·정적 사이트 생성 코드, 화면 문구와 디자인 초안 작성에 <strong>Pickle</strong>(사용자의 AI 비서, Claude 계열 모델 기반)을 사용했습니다. 데이터 자체는 GenRank.com API v2 응답이며, 사이트의 정적 수치와 표는 스냅샷 JSON에서 스크립트로 계산해 정적 HTML에 넣었고, 첫 화면 감별 데스크는 브라우저에서 같은 지표를 다시 계산하며, ‘실시간 API v2 재조회’는 브라우저가 GenRank.com API v2를 직접 호출해 새 응답을 다시 분류합니다. API 키는 저장소·화면·스냅샷 어디에도 기록하지 않았습니다. 생성 코드와 데이터는 프로젝트 저장소에서 그대로 확인할 수 있습니다.</p>
  </div>

  <h3 class="sec-title"><span class="sec-en">07 · API ROUTES</span>사용한 GenRank API 경로</h3>
  <div class="panel">
  <ul class="col-list">
    <li><code>GET /questions/{{slug}}/results?language=ko</code> — 질문별 AI 6곳 원문 답변·인용 URL·지명 엔티티. 스냅샷 수집, 루트 <code>genrank_api.py</code>, 화면의 <strong>실시간 API v2 재조회</strong>(<code>web/app.js</code>의 <code>fetch()</code>)가 호출</li>
    <li><code>GET /categories/{{key}}/rankings?language=ko</code> — 분야별 최신 주 순위·지난주 순위. 분야 페이지 순위표와 실시간 재조회</li>
    <li><code>GET /categories/{{key}}/citations?language=ko</code> — 분야별 인용 도메인 집계</li>
    <li><code>GET /categories/{{key}}/history</code>, <code>/matrix</code>, <code>/questions</code> — 순위 이력·AI별 언급 매트릭스·분야 질문 목록</li>
    <li><code>GET /regions?language=ko</code>, <code>GET /models?language=ko</code>, <code>GET /methodology?language=ko</code> — 지역·AI 패널·방법론. 실시간 재조회 패널에서도 직접 호출</li>
    <li><code>GET /runs?language=ko</code> · <code>GET /categories?language=ko</code> · <code>GET /sources?language=ko</code> — 스냅샷 수집(측정 주·분야 목록·전체 출처)</li>
    <li><code>GET /categories/{{key}}/questions?language=ko&amp;region_id={{id}}</code> — 지역 질문</li>
  </ul>
  <p class="note">직접 호출 파일: 저장소 루트 <code>genrank_api.py</code> (예: <code>python3 genrank_api.py question health-dental-best-wisdom-tooth</code>), 브라우저 코드 <code>web/app.js</code>, 수집기 <code>scripts/collect_snapshot.py</code>. 사용법은 저장소 루트 <code>API_USAGE.md</code>에 정리했습니다. 베이스 <code>https://www.genrank.com/api/v2</code>, 모든 요청에 <code>Authorization: Bearer $GENRANK_API_KEY</code> + <code>language=ko</code>.</p>
  </div>

  <h3 class="sec-title"><span class="sec-en">08 · DESK TOOLS</span>화면이 이어 주는 일 — 영수증·액션 바·감별함·실시간 재조회</h3>
  <div class="panel">
  <ul class="col-list">
    <li><strong>AI 추천 영수증(근거 대조 영수증)</strong> — AI 6곳이 1순위로 민 곳 각각에 공공·공식 인용이 있는지 대조하고, 합의도에 따른 ‘AI끼리 말 다름’ 경보와 광고성 도메인(커뮤니티·상업·중개·자사) 점유율 게이지를 한 장에 담았습니다.</li>
    <li><strong>지금 할 행동 액션 바</strong> — 판정 바로 아래에서 ① 분야별 공식 기관 교차 확인 링크(심평원 병원평가·금감원 파인·대한법률구조공단·대한변호사협회·한국공인노무사회·나이스 학원서비스·한국공인중개사협회 등), ② 실시간 API v2 재조회, ③ 내 감별함에 담기, ④ 팩트체크 요약 복사를 바로 할 수 있습니다.</li>
    <li><strong>내 감별함</strong> — 관심 질문을 브라우저(localStorage)에 저장해 공공·상업 비율과 측정 주를 기록하고, 다음 측정 주(일요일 00:00 KST)에 새 수치와 나란히 비교합니다. JSON·텍스트 내보내기와 일요일 재확인 일정 링크를 함께 제공합니다.</li>
    <li><strong>실시간 API v2 재조회</strong> — GenRank API 키(선택, 브라우저 탭의 sessionStorage에만 보관·서버 전송 없음)로 <code>fetch()</code> 호출을 시도하고, 성공하면 새 응답을 브라우저에서 6버킷으로 다시 분류해 스냅샷과의 차이를 보여 줍니다. 키 미입력·느린 응답(12초 타임아웃)·한도 초과(429)·서버 오류(5xx)·네트워크/CORS 오류에는 이유를 안내하고 저장된 스냅샷으로 안전하게 폴백합니다.</li>
    <li><strong>데이터 파일 구조</strong> — 배포본 <code>assets/site-data.json</code>은 질문 요약·분류·지역 목록만 담은 경량 인덱스이고, 응답 원문은 <code>assets/q/{{slug}}.json</code>으로 질문별로 나눠 필요할 때 불러옵니다. 인용 도메인 6분류 사전은 <code>assets/domain_buckets.json</code>입니다.</li>
  </ul>
  </div>
</div>
'''
    title = "방법론과 분류 기준 — AI 추천 감별기"
    desc = f"GenRank.com API v2 스냅샷({meta['week_start']} 시작 주, 방법론 v{meta['methodology_version']})을 인용 출처 6분류·합의도·쏠림 지표로 분석하는 방법과 한계, AI 도구 사용 범위."
    write("about/index.html", base_page(S, title=title, desc=desc, canonical_path="about/index.html", og_rel="og/about.png", rel=root, body=body, current="about"))


# ------------------------------------------------------------------ 정적 자원·기타
def build_static(S):
    # 자산 복사 (assets/site-data.json 인덱스와 assets/q/*.json은 build_static_assets_first 에서 이미 생성)
    os.makedirs(os.path.join(SITE, "assets"), exist_ok=True)
    shutil.copyfile(os.path.join(WEB, "style.css"), os.path.join(SITE, "assets", "style.css"))
    shutil.copyfile(os.path.join(WEB, "app.js"), os.path.join(SITE, "assets", "app.js"))
    # sitemap
    base = S["meta"]["site_url"]
    today = S["meta"]["collected_at"][:10]
    paths = ["index.html", "regions/index.html", "about/index.html"]
    paths += [f"c/{k}/index.html" for k in S["categories"]]
    paths += [f"r/{k}/index.html" for k in S["regions"]]
    paths += [f"q/{slug}/index.html" for slug in S["questions"]]
    items = "".join(f'<url><loc>{esc(base + "/" + p)}</loc><lastmod>{today}</lastmod></url>' for p in paths)
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + items + "</urlset>\n")
    write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {base}/sitemap.xml\n")
    write(".nojekyll", "")  # GitHub Pages: Jekyll 처리 없이 정적 파일을 그대로 서빙
    # 404
    body = ('<div style="max-width:760px;margin:0 auto;padding:80px 22px;font-family:Pretendard,\'Malgun Gothic\',sans-serif;color:#191F28">'
            '<p style="color:#3182F6;font-weight:800;margin:0 0 6px">404</p>'
            '<h1 style="font-size:40px;font-weight:800;letter-spacing:-.03em;margin:0 0 10px">찾는 페이지가 없습니다</h1>'
            '<p><a href="index.html" style="color:#1B64DA;font-weight:600;text-decoration:none">첫 화면으로 돌아가기</a></p></div>')
    write("404.html", '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>찾는 페이지가 없습니다 | AI 추천 감별기</title><meta name="robots" content="noindex"></head><body style="margin:0;background:#F4F6F8;min-height:100vh">' + body + '</body></html>')
    # OG 이미지
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    import make_og
    make_og.generate_all(S, SITE)
    return len(paths)


def main():
    global SHORT, LABELS
    S = load()
    SHORT = S["meta"]["bucket_short"]
    LABELS = S["meta"]["bucket_labels"]
    if os.path.isdir(SITE):
        # 생성물만 다시 쓴다 (og·assets 포함 재생성)
        shutil.rmtree(SITE)
    os.makedirs(SITE, exist_ok=True)
    build_static_assets_first(S)
    build_home(S)
    for key in S["categories"]:
        build_category(S, key)
    for slug, q in S["questions"].items():
        build_question(S, q)
    for rslug in S["regions"]:
        build_region(S, rslug)
    build_regions_index(S)
    build_about(S)
    n = build_static(S)
    print("built pages:", n, "→", SITE)
    # 웹폰트 서브셋 (글자 집합이 바뀌었을 수 있으므로 빌드 후 다시 만든다)
    try:
        import subprocess
        r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "subset_fonts.py")], capture_output=True, text=True)
        print(r.stdout.strip() if r.returncode == 0 else ("font subset skipped: " + r.stderr[-200:]))
    except Exception as e:
        print("font subset skipped:", e)


def build_static_assets_first(S):
    os.makedirs(os.path.join(SITE, "assets", "q"), exist_ok=True)
    shutil.copyfile(os.path.join(WEB, "style.css"), os.path.join(SITE, "assets", "style.css"))
    shutil.copyfile(os.path.join(WEB, "app.js"), os.path.join(SITE, "assets", "app.js"))
    # 도메인 6분류 사전(브라우저 실시간 재조회의 재분류용, 906개 도메인 ≈ 23KB)
    db = os.path.join(ROOT, "data", "domain_buckets.json")
    if not os.path.exists(db):
        cls = json.load(open(os.path.join(ROOT, "data", "classification.json"), encoding="utf-8"))["domains"]
        with open(db, "w", encoding="utf-8") as f:
            json.dump({d: v["bucket"] for d, v in cls.items()}, f, ensure_ascii=False, separators=(",", ":"))
    shutil.copyfile(db, os.path.join(SITE, "assets", "domain_buckets.json"))

    # 브라우저(app.js)가 쓰는 메타: 분야별 공식 기관 링크·다음 측정 주
    S["meta"]["verify_links"] = {k: verify_links(k) for k in S["categories"]}
    S["meta"]["next_week_start"] = next_week_start(S["meta"]["week_start"])

    # 경량 인덱스: site/assets/site-data.json (질문 요약·분류·지역만. 응답 원문은 assets/q/{slug}.json)
    idx = {
        "meta": S["meta"],
        "categories": {k: {"name": c["name"], "question_slugs": c["question_slugs"]} for k, c in S["categories"].items()},
        "regions": {k: {"label": r["label"], "label_full": r["label_full"], "label_long": r["label_long"],
                        "categories": {ck: {"slug": m.get("slug"), "text": m.get("text"), "available": bool(m.get("available"))}
                                       for ck, m in r["categories"].items()}}
                    for k, r in S["regions"].items()},
        "questions": {slug: {k: v for k, v in q.items() if k not in ("responses", "entities")} for slug, q in S["questions"].items()},
    }
    with open(os.path.join(SITE, "assets", "site-data.json"), "w", encoding="utf-8") as f:
        json.dump(idx, f, ensure_ascii=False, separators=(",", ":"))
    for slug, q in S["questions"].items():
        with open(os.path.join(SITE, "assets", "q", slug + ".json"), "w", encoding="utf-8") as f:
            json.dump({"slug": slug, "responses": q["responses"]}, f, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
