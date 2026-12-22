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
ASSET_VER = "20261222e"

# 5차 대개편: 「AI 추천 법정 — AI 6곳 증언 대조·국민 판결소」
BRAND_NAME = "AI 추천 법정"
BRAND_TAG = "AI 6곳 증언 대조·국민 판결소"
BRAND_MARK = "법"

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


# ------------------------------------------------------------------ 예약 전날 밤 전화·상담 체크카드 3질문(분야별)
# app.js의 CALL_QUESTIONS와 같은 내용을 유지한다(site-data.json meta.call_questions로도 내려보냄).
CALL_QUESTIONS = {
    "services-health-dental": [
        "사랑니가 매복·수평으로 누워 신경과 가까운지, 발치 전 3D CT(파노라마)로 확인하나요?",
        "비급여 진료비 총액(발치·CT·마취·재진 포함)이 얼마이고, 추가로 붙는 비용은 무엇인가요?",
        "수면진료·추가 국소마취 비용과 회복 기간을 알려 주세요. 구강악안면외과 전문의가 직접 발치하나요?",
    ],
    "services-health-dermatology": [
        "여드름 흉터·색소침착 시술을 하는 전문의 자격과 시술 경력이 어떻게 되나요?",
        "비급여 시술비 총액과 회차별 추가 비용(마취·재생·압출 등)은 얼마인가요?",
        "다운타임·부작용(붓기·색소침착·감염)이 생기면 재진과 보상은 어떻게 되나요?",
    ],
    "services-health-orthopedics": [
        "초음파·MRI 등 진단 장비를 쓰고, 수술 없이 치료할 수 있는지 먼저 봐 주실 수 있나요?",
        "도수·주사·체외충격파 등 비급여 치료비 총액과 남는 횟수는 얼마인가요?",
        "수술을 권한다면 비수술 대안과 회복 기간·재활 비용도 함께 알려 주세요.",
    ],
    "services-health-oriental": [
        "추나·한약·침 치료의 비급여 비용과 총 예상 금액은 얼마인가요?",
        "한약 처방 기간과 복용 중 다른 약과 겹칠 수 있는 점을 알려 주세요.",
        "증상 호전을 판단할 기준과 재진 간격·중단 기준은 무엇인가요?",
    ],
    "services-legal-personal-injury": [
        "담당 변호사의 전문 분야와 교통사고·손해배상 사건 처리 건수를 알려 주세요.",
        "착수금·성공보수·비용(인지대·송달료·감정료)의 요율과 반환 기준은 어떻게 되나요?",
        "내 사건의 예상 흐름(합의·소송)과 제가 준비할 서류는 무엇인가요?",
    ],
    "services-legal-realestate": [
        "재건축·재개발·임대차 분쟁 중 제 사건과 같은 유형을 얼마나 다뤘나요?",
        "선임 비용(착수금·성공보수·조정 비용)과 조정·소송 기간은 어떻게 되나요?",
        "보증금 반환·분양에서 준비할 서류(계약서·대화 기록)와 예상 결과는 어떻게 보시나요?",
    ],
    "services-professional-labor": [
        "공인노무사 자격과 부당해고·임금체불 사건 처리 경험을 알려 주세요.",
        "상담·대리 비용은 얼마이고, 고용노동부 무료 상담(1350)과 무엇이 다른가요?",
        "진정·소송 기간과 제가 준비할 증거(근로계약서·임금명세서·메시지)는 무엇인가요?",
    ],
    "services-financial-insurance": [
        "추천한 보험이 보장하는 항목과 빠지는 항목(면책·감액·갱신 조건)은 무엇인가요?",
        "보험료 총액과 납입 기간, 중도 해지 시 환급금과 불이익은 얼마인가요?",
        "같은 담보를 파는 다른 보험사와 보험료·보장을 비교해 보여 주실 수 있나요?",
    ],
    "services-financial-loans": [
        "금리(표면·실제 연이자율)와 중도상환수수료, 부대 비용은 얼마인가요?",
        "제도권 금융회사나 등록 대부업체인지 등록 번호를 알려 주세요(금감원 파인 조회).",
        "월 상환액과 총 이자, 연체 시 불이익은 어떻게 되나요?",
    ],
    "services-education-math": [
        "등록 교습비와 교재비·시험비 등 총비용, 환불 규정은 어떻게 되나요?",
        "담당 강사의 경력과 반 정원, 수업 시간표를 알려 주세요.",
        "성적이 오르지 않을 때 중간에 바꿀 수 있는지, 보강·재수강 기준은 무엇인가요?",
    ],
    "services-education-english": [
        "등록 교습비 총액과 교재비, 환불 규정은 어떻게 되나요?",
        "레벨 테스트 방식과 반 정원, 담당 강사의 자격을 알려 주세요.",
        "목표 점수(토익·회화)까지 보통 몇 달 걸리고, 중간 점검은 어떻게 하나요?",
    ],
    "services-realestate-agents": [
        "한국공인중개사협회 등록 중개사무소인지 등록 번호와 대표를 알려 주세요.",
        "중개보수 요율과 부가세 포함 총액, 실제로 내는 금액은 얼마인가요?",
        "권리관계(근저당·전세권·가압류)와 관리비·대출 가능성을 서류로 확인해 주실 수 있나요?",
    ],
}
DEFAULT_CALL_QUESTIONS = [
    "총비용(부대 비용 포함)이 얼마이고, 추가로 붙는 비용은 무엇인가요?",
    "공식 기관에 등록·자격이 확인되는 곳인지 등록 번호를 알려 주세요.",
    "계약·해지·환불 조건과 위험·불이익은 어떻게 되나요?",
]


def call_questions(cat_key):
    return CALL_QUESTIONS.get(cat_key) or DEFAULT_CALL_QUESTIONS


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
    nav = [("index.html", "법정", "home"), ("index.html#archive", "자료실", "archive"),
           ("index.html#categories", "분야별", "cats"),
           ("regions/index.html", "지역별", "regions"), ("about/index.html", "방법론", "about")]
    nav_parts = []
    for href, label, key in nav:
        cur = ' aria-current="page"' if key == current else ""
        nav_parts.append(f'<a href="{rel}{href}"{cur}>{esc(label)}</a>')
    nav_html = "".join(nav_parts)
    top = (f'<div class="topbar"><div class="wrap"><span><strong>출처: GenRank.com</strong> · AI 추천 결과는 품질·판매 순위가 아닙니다</span>'
           f'<span>측정 주 {esc(week)} 시작 (KST) · 방법론 v{esc(ver)}</span></div></div>')
    head = (f'<header class="site-head"><div class="wrap">'
            f'<a class="brand" href="{rel}index.html"><span class="brand-mark" aria-hidden="true">{BRAND_MARK}</span>{BRAND_NAME}<span class="brand-sub">{BRAND_TAG}</span></a>'
            f'<nav class="mainnav" aria-label="주요 메뉴">{nav_html}</nav>'
            f'</div></header>')
    foot = (f'<footer class="site-foot"><div class="wrap">'
            f'<div class="disc"><strong>출처: GenRank.com</strong> · <strong>AI 추천 결과는 품질·판매 순위가 아닙니다.</strong> '
            f'이 페이지는 AI 추천 법정이 GenRank.com 공개 API v2가 {esc(meta["collected_at"][:10])}에 제공한 한국어 주간 지수의 스냅샷(측정 주 {esc(week)} 시작, 방법론 v{esc(ver)})을 분류·집계해 재판 형식으로 보여 주는 결과입니다. '
            f'GenRank.com은 이 리포트를 보증하거나 후원하지 않습니다.</div>'
            f'<div class="foot-grid"><div>'
            f'<p>데이터 출처: <a href="https://www.genrank.com" target="_blank" rel="noopener">GenRank.com</a> · <a href="https://www.genrank.com/methodology" target="_blank" rel="noopener">GenRank 방법론</a> · <a href="https://www.genrank.com/terms#data-license" target="_blank" rel="noopener">데이터 이용 조건</a>. '
            f'GenRank.com 약관에 따라 출처를 밝히고 데이터를 가공·분석해 씁니다.</p>'
            f'<p>AI 도구 사용: 데이터 수집·분류·사이트 생성 코드와 문장·디자인 초안 작성에 Pickle(AI 비서)을 사용했습니다. 자세한 범위는 <a href="{rel}about/index.html">방법론</a>에 적었습니다.</p>'
            f'<p>측정 주 {esc(week)} 시작 (KST) · 방법론 v{esc(ver)} · 출처 GenRank.com · AI 추천 결과는 품질·판매 순위가 아닙니다.</p>'
            f'</div><div><p><a href="{rel}index.html">AI 추천 법정(첫 화면)</a><br><a href="{rel}index.html#archive">법정 자료실</a><br><a href="{rel}index.html#categories">분야별 사건</a><br><a href="{rel}regions/index.html">지역별 사건</a><br><a href="{rel}about/index.html">방법론과 분류 기준</a></p></div></div>'
            f'</div></footer>')
    return (
        '<!doctype html>\n<html lang="ko">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f'<title>{esc(title)}</title>\n'
        f'<meta name="description" content="{esc(desc)}">\n'
        '<meta name="robots" content="index,follow">\n'
        f'<link rel="canonical" href="{esc(canon)}">\n'
        '<meta property="og:type" content="article">\n'
        '<meta property="og:site_name" content="AI 추천 법정">\n'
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
             f'<p class="big-figure">공공·공식 <span class="num official">{pctl(s["official_share"])}</span> <span class="vs">대</span> 상업·블로그 <span class="num commercial">{pctl(s["commercial_share"])}</span> <a class="src-inline" href="{esc(q["genrank_url"])}" target="_blank" rel="noopener">이 수치 GenRank.com 원본에서 보기 ↗</a></p>'
             + stackbar(s["buckets"], s["total_citations"], "gauge-lg") + legend(s["buckets"], s["total_citations"]) +
             f'<p class="note">AI 6곳의 응답에 실제로 붙은 인용 URL {s["total_citations"]}건을 분류했습니다. ‘상업·블로그’는 커뮤니티·블로그·SNS + 상업·중개 플랫폼 + 자사 공식 홈페이지의 합입니다. 언론·전문지 {pctl(s["media_share"])}, 기타 {pctl(s["other_share"])}.</p></div>')
    top_dom = f'{esc(s["top_domain"])} {s["top_domain_share"]}%' if s.get("top_domain") else "—"
    h.append('<div class="verdict-side"><p class="kicker">AI 6곳 합의도와 쏠림</p>'
             f'<p class="big-figure">합의도 <span class="num">{jac_txt}</span> <a class="src-inline" href="{esc(q["genrank_url"])}" target="_blank" rel="noopener">GenRank.com 원본 질문·응답 ↗</a></p>'
             '<p class="note">AI별 상위 3곳 지명 목록이 서로 얼마나 겹치는지(평균 쌍별 자카드 유사도)를 계산했습니다. 0%는 겹침 없음, 100%는 완전 일치입니다.</p>'
             '<dl class="kv-list">'
             f'<div><dt>응답</dt><dd>{s["answered_models"]}/6곳</dd></div>'
             f'<div><dt>가장 많이 꼽은 곳</dt><dd>{consensus}</dd></div>'
             f'<div><dt>1순위가 서로 다른 수</dt><dd>{s["distinct_top1"]}곳</dd></div>'
             f'<div><dt>인용 상위 도메인</dt><dd>{top_dom}</dd></div>'
             f'<div><dt>네이버 계열 점유</dt><dd>{pctl(s["naver_share"])}</dd></div>'
             '</dl></div>')
    h.append('</section>')

    # 지금 할 행동 액션 바 → AI 추천 영수증 → 교차 오염 탐지 카드 → 반박 재질문 · 체크카드
    h.append(render_action_bar(S, q, root, standalone=standalone))
    h.append(render_receipt(q, meta))
    h.append(render_cross_card_question(q))
    h.append(render_reprompt(q))
    h.append(render_checkcard(q, S))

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


# ------------------------------------------------------------------ 교차 오염(단일 출처 동시 점령) 탐지기
def render_cross_card(h):
    top = ' <span class="cross-top">이 질문 최다 인용</span>' if h.get("is_top_domain") else ""
    return (
        '<article class="cross-card">'
        f'<p class="cross-card-top"><span class="tag tag-{esc(h["bucket"])}">{esc(short(h["bucket"]))}</span>'
        f'<span class="cross-ai">AI {h["n_models"]}곳 동시 인용</span></p>'
        f'<h3 class="cross-card-q">“{esc(h["text"])}”</h3>'
        f'<p class="cross-card-dom"><span class="cross-dom-name">{esc(h["domain"])}</span>{top}'
        f'<span class="cross-dom-meta">{h["count"]}건 · 이 질문 인용의 {h["share"]}%</span></p>'
        f'<p class="cross-card-models">{esc(" · ".join(h["models"]))}</p>'
        f'<p class="cross-card-foot"><a href="q/{esc(h["slug"])}/index.html">이 질문 감별 리포트 보기</a>'
        f'<span>공공·공식 {h["official_share"]}% 대 상업·블로그 {h["commercial_share"]}%</span></p>'
        '</article>'
    )


def render_cross_section(S):
    cr = S["cross"]
    td = cr.get("top_domains") or []
    mono = cr["monopoly"]
    facts = []
    if mono.get("max"):
        m = mono["max"]
        facts.append(
            f'<li><strong>단일 출처 독점</strong> — 질문 {mono["questions"]}개({mono["share"]}%)에서 최다 도메인 한 곳이 인용의 {mono["threshold"]}% 이상을 차지했습니다. '
            f'평균 최다 도메인 점유율 {mono["avg_share"]}%, 최고는 “{esc(m["text"])}”의 <strong>{esc(m["domain"])} {m["share"]}%</strong>('
            f'{m["count"]}건/{m["total_citations"]}건)입니다.</li>')
    if len(td) >= 2:
        a, b = td[0], td[1]
        facts.append(
            f'<li><strong>가장 많이 겹친 도메인</strong> — {esc(a["domain"])}({esc(short(a["bucket"]))})이 {a["cases"]}개 질문에서 최대 {a["max_models"]}곳 AI에 동시 인용(총 {a["citations"]}건), '
            f'{esc(b["domain"])}({esc(short(b["bucket"]))})이 {b["cases"]}개 질문에서 최대 {b["max_models"]}곳 AI에 동시 인용(총 {b["citations"]}건)입니다.</li>')
    facts.append(
        f'<li><strong>공공·공식·언론 등 {cr.get("shared_good_cases", 0)}건은 오염에서 제외</strong> — 여러 AI가 같은 공식·언론 자료를 함께 인용한 것은 오염이 아니라 근거이기 때문입니다.</li>')
    cards = "".join(render_cross_card(h) for h in cr.get("highlights") or [])
    drows = []
    for d in td:
        q = S["questions"].get(d.get("example_slug")) or {}
        qlink = (f'<a href="q/{esc(d["example_slug"])}/index.html">“{esc(q.get("text", ""))}”</a>'
                 if d.get("example_slug") else "—")
        drows.append(f'<tr><td class="em">{esc(d["domain"])}</td><td>{tag(d["bucket"])}</td>'
                     f'<td class="r">{d["cases"]}개</td><td class="r">{d["max_models"]}곳</td><td class="r">{d["citations"]}건</td><td>{qlink}</td></tr>')
    table = ('<div class="table-card"><div class="table-scroll"><table class="data-table cross-table"><thead><tr>'
             '<th>도메인</th><th>감별기 분류</th><th class="r">동시 인용 질문</th><th class="r">최대 AI 수</th><th class="r">총 인용</th><th>대표 사례 질문</th>'
             '</tr></thead><tbody>' + "".join(drows) + '</tbody></table></div></div>')
    return f'''
  <section class="section" id="cross">
    <div class="section-head">
      <p class="eyebrow">3차 고도화 · 교차 오염 탐지기</p>
      <h2>서로 다른 AI가 같은 질문에서 똑같은 블로그·업체를 근거로 썼다</h2>
      <p class="lede">AI 6곳의 답변에 붙은 인용 URL {cr["n_citations"]:,}건을 도메인별로 역추적했습니다. 같은 질문에서 2곳 이상의 AI가 똑같은 상업·블로그 도메인을 동시에 인용한 경우를 ‘교차 오염’으로 셌습니다.</p>
    </div>
    <div class="cross-summary">
      <p class="cross-headline">질문 {cr["n_questions"]}개 중 <strong>{cr["n_questions_affected"]}개({cr["affected_share"]}%)</strong>에서 2곳 이상의 AI가 같은 상업·블로그 도메인을 동시에 인용 — 모두 <strong class="num">{cr["n_cases"]}건</strong>, 그중 {cr["triple_cases"]}건은 3곳 이상 AI가 같은 도메인을 근거로 들었습니다.</p>
      <ul class="cross-facts">{''.join(facts)}</ul>
    </div>
    <div class="cross-cards">{cards}</div>
    {table}
    <p class="note">정의 — 같은 질문에서 서로 다른 AI 2곳 이상의 답변 인용 목록에 같은 ‘상업·블로그’(커뮤니티·블로그·SNS / 상업·중개 플랫폼 / 자사 공식 홈페이지) 도메인이 등장한 (질문, 도메인) 쌍입니다. 한 AI가 같은 도메인을 여러 번 인용한 것은 제외하며, 공공·공식·언론·기타 도메인은 오염으로 세지 않습니다. 같은 출처를 여러 AI가 근거로 삼았다는 사실이 곧 광고나 조작을 뜻하지는 않지만, 한 업체·블로그가 여러 AI 답변의 근거를 동시에 점령한 상태를 소비자가 알아챌 수 있게 표시한 것입니다.</p>
  </section>
'''


# ------------------------------------------------------------------ 10주 시계열 × 공공 데이터 교차 검증
def spark_svg(ranks, weeks):
    pts = [(i, r) for i, r in enumerate(ranks) if isinstance(r, (int, float))]
    if len(pts) < 2:
        return '<span class="spark-empty">—</span>'
    w, h = 116, 28
    maxr = max(r for _, r in pts)
    spread = max(maxr - 1, 1)
    n = max(len(ranks) - 1, 1)

    def X(i):
        return 5 + i / n * (w - 10)

    def Y(r):
        return 4 + (r - 1) / spread * (h - 8)

    segs, cur = [], []
    for i, r in enumerate(ranks):
        if not isinstance(r, (int, float)):
            if len(cur) > 1:
                segs.append(cur)
            cur = []
            continue
        cur.append((X(i), Y(r)))
    if len(cur) > 1:
        segs.append(cur)
    lines = ""
    for seg in segs:
        p = " ".join(f"{x:.1f},{y:.1f}" for x, y in seg)
        lines += f'<polyline points="{p}" fill="none" stroke="#3182F6" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
    lx, ly = segs[-1][-1]
    lines += f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="3" fill="#3182F6"/>'
    label = "주별 순위: " + " → ".join((str(r) if isinstance(r, (int, float)) else "—") for r in ranks)
    return (f'<svg class="spark" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">'
            f'<title>{esc(label)}</title>{lines}</svg>')


def render_gap_card(z, S):
    if z.get("genrank_rank"):
        rank_txt = f'GenRank {esc(S["categories"][z["category_key"]]["name"])} 순위 {z["genrank_rank"]}위'
        d = z.get("genrank_delta")
        rank_txt += (" · 지난주 비교 불가" if d is None else
                     f' · 지난주 대비 ▲{d}' if d > 0 else
                     f' · 지난주 대비 ▼{abs(d)}' if d < 0 else " · 지난주와 동일")
    else:
        rank_txt = "GenRank 카테고리 상위 20위 밖"
    return (
        '<article class="gap-card">'
        f'<p class="gap-kicker">AI {z["n_models"]}/{z["named_models"]}곳이 1순위로 지명 · 공공·공식 인용 0%</p>'
        f'<h3 class="gap-q">“{esc(z["text"])}”</h3>'
        f'<p class="gap-pick">{esc(z["top1"])} <span>{rank_txt}</span></p>'
        f'<p class="gap-meta">인용 {z["total_citations"]}건 전부 상업·블로그 · 공공·공식 0건 · '
        f'<a href="q/{esc(z["slug"])}/index.html">질문 감별 리포트 보기 →</a></p>'
        '</article>'
    )


def render_timeline_section(S):
    tl = S["timeline"]
    weeks = tl.get("weeks") or []
    t1 = tl["top1"]
    gaps = "".join(render_gap_card(z, S) for z in tl.get("zero_public_cases") or [])
    rows = []
    for c in tl.get("categories") or []:
        cur = esc(c.get("current_rank1") or "—")
        sp = spark_svg(c.get("current_rank1_ranks") or [], weeks)
        rows.append(
            f'<tr><td><a href="c/{esc(c["key"])}/index.html">{esc(c["name"])}</a></td>'
            f'<td><strong>{cur}</strong><span class="sub">10주 중 {c.get("current_rank1_weeks_at_1", 0)}주 1위 · 1위 교체 {c.get("changes", 0)}회</span></td>'
            f'<td class="tl-spark-cell">{sp}</td>'
            f'<td class="r">{c.get("official_share", 0)}%</td></tr>')
    table = ('<div class="table-card"><div class="table-scroll"><table class="data-table tl-table"><thead><tr>'
             '<th>분야</th><th>최신 1위 브랜드</th><th>10주 순위 흐름 <span class="th-sub">위가 1위</span></th><th class="r">공공·공식 인용</th>'
             '</tr></thead><tbody>' + "".join(rows) + '</tbody></table></div></div>')
    return f'''
  <section class="section" id="timeline">
    <div class="section-head">
      <p class="eyebrow">3차 고도화 · {tl["n_weeks"]}주 시계열 × 공공 데이터 교차 검증</p>
      <h2>AI가 1순위로 민 곳, GenRank 순위에서도 상위일까</h2>
      <p class="lede">GenRank API v2의 분야별 순위 이력({esc(str(tl.get("from_week")))} ~ {esc(str(tl.get("to_week")))}, {tl["n_weeks"]}주)과 인용 출처 감별을 나란히 놓았습니다. 순위가 움직이는 동안 AI 답변의 공공 근거는 함께 오르지 않았다는 점을 교차 검증했습니다.</p>
    </div>
    <p class="tl-line">AI 6곳이 1순위로 민 {t1["total"]}건 가운데 GenRank 카테고리 상위 {t1["ranking_depth"]}위 안의 브랜드는 <strong>{t1["matched"]}건({t1["matched_share"]}%)</strong>뿐이었고, 1위 브랜드를 1순위로 꼽은 경우는 <strong>{t1["matched_rank1"]}건</strong>이었습니다. 같은 기간 12개 분야의 1위 자리는 모두 <strong>{tl["total_rank1_changes"]}번</strong> 바뀌었습니다.</p>
    <h3 class="sec-title"><span class="sec-en">GAP · 공공 인용 0건</span>공공·공식 인용이 0건인데 AI들이 한목소리로 추천한 곳</h3>
    <p class="note">공공·공식기관 인용이 단 한 건도 없는 질문 {tl["zero_public_total"]}개 중, AI 2곳 이상이 같은 곳을 1순위로 꼽은 사례입니다. GenRank 카테고리 순위(측정 주 {esc(S["meta"]["week_start"])})와 나란히 보여 줍니다.</p>
    <div class="gap-cards">{gaps}</div>
    <h3 class="sec-title"><span class="sec-en">RANK HISTORY · {tl["n_weeks"]} WEEKS</span>{tl["n_weeks"]}주간 1위 브랜드의 순위 흐름</h3>
    {table}
    <p class="note">GenRank API v2 <code>/categories/{{key}}/history</code>의 주별 순위(측정 주 {esc(str(tl.get("from_week")))} ~ {esc(str(tl.get("to_week")))} 시작 주)를 최신 1위 브랜드 기준으로 그렸습니다. 점선 없이 이어진 선이 위에 있을수록 상위 순위이며, 방법론 대 버전이 바뀐 주(2026-12-06 v7.0)에는 비교에 유의하세요. ‘AI 1순위 추천 ↔ GenRank 순위’ 대조는 브랜드명 문자열이 일치(공백 무시·포함 관계)하는 경우만 셌습니다.</p>
  </section>
'''


def render_audit_html(S):
    nb = S["meta"].get("domain_bucket_count", 0)
    nc = len(S.get("cited_domains") or {})
    return (
        '<section class="audit" id="audit" aria-labelledby="audit-title">'
        '<div class="audit-head"><h2 id="audit-title">내가 받은 AI 답변 피고석에 세우기 — 복붙 즉시 감별</h2>'
        '<span class="audit-tag">붙여넣기 3초 감별</span></div>'
        '<label class="sr-only" for="audit-input">AI 추천 답변 붙여넣기</label>'
        '<textarea id="audit-input" class="audit-input" rows="4" spellcheck="false" '
        'placeholder="ChatGPT·Gemini·네이버 AI에게 방금 받은 추천 답변을 그대로 붙여 넣으세요(링크가 있으면 함께). 예) “사랑니 발치 잘하는 치과 추천해 줘” 답변"></textarea>'
        '<div class="audit-bar">'
        '<button type="button" class="btn btn-primary" id="audit-run">복붙 즉시 감별</button>'
        '<button type="button" class="btn btn-ghost" data-audit-example="dental">치과 추천 답글 예시</button>'
        '<button type="button" class="btn btn-ghost" data-audit-example="insurance">보험 추천 답글 예시</button>'
        f'<span class="audit-hint">붙여넣은 내용은 서버로 보내지 않고 이 브라우저에서만 분석합니다 · 도메인 분류 사전 {nb}개 + GenRank 인용 도메인 {nc}개 대조</span>'
        '</div>'
        '<div id="audit-result" class="audit-result" hidden aria-live="polite"></div>'
        '<noscript><p class="note">복붙 즉시 감별기는 자바스크립트가 필요합니다. 아래 감별 데스크의 정적 리포트는 그대로 볼 수 있습니다.</p></noscript>'
        '</section>'
    )


# ------------------------------------------------------------------ 질문별 교차 오염 카드
def render_cross_card_question(q):
    cr = q.get("cross") or {}
    cases = cr.get("cases") or []
    if not cases:
        body = '<p class="qcross-none">이 질문에서는 2곳 이상의 AI가 같은 상업·블로그 도메인을 동시에 인용한 경우가 없었습니다.</p>'
    else:
        rows = []
        for c in cases[:5]:
            rows.append(
                f'<li><span class="tag tag-{esc(c["bucket"])}">{esc(short(c["bucket"]))}</span>'
                f'<span class="qcross-dom">{esc(c["domain"])}</span>'
                f'<span class="qcross-ai">AI {c["n_models"]}곳 · {c["count"]}건 ({c["share"]}%)</span>'
                f'<span class="qcross-models">{esc(" · ".join(c["models"]))}</span></li>')
        body = '<ul class="qcross-list">' + "".join(rows) + '</ul>'
    mono = ""
    if cr.get("top_domain") and (cr.get("top_domain_share") or 0) >= 20:
        mono = (f'<p class="qcross-mono">단일 출처 독점 — <strong>{esc(cr["top_domain"])}</strong> 한 곳이 이 질문 인용의 '
                f'<strong>{cr["top_domain_share"]}%</strong>({cr["top_domain_count"]}건/{cr["total_citations"]}건)를 차지합니다.</p>')
    return (
        '<section class="qcross" aria-label="교차 오염 탐지">'
        '<p class="qcross-title"><span class="qcross-badge">교차 오염 탐지</span> 서로 다른 AI가 같은 상업·블로그 도메인을 동시에 인용한 경우 '
        f'<strong>{cr.get("n_cases", 0)}건</strong></p>'
        f'{mono}{body}'
        '<p class="qcross-note">같은 질문에서 2곳 이상 AI의 인용 목록에 똑같은 상업·블로그(커뮤니티·상업·중개·자사) 도메인이 들어간 경우입니다. 공공·공식·언론 도메인은 제외합니다.</p>'
        '</section>'
    )


# ------------------------------------------------------------------ 4차 신기능 ① 원클릭 반박 재질문 생성기 (Re-Prompt Lab)
def reprompt_facts(q):
    s = q["summary"]
    b = s.get("buckets") or {}
    total = s.get("total_citations", 0)
    comm = b.get("community", 0) + b.get("platform", 0) + b.get("own", 0)
    dom_cnt = {}
    for r in q.get("responses", []):
        if r.get("status") != "ok":
            continue
        for c in r.get("citations", []):
            if c.get("bucket") in ("community", "platform", "own"):
                dom_cnt[c["domain"]] = dom_cnt.get(c["domain"], 0) + 1
    top_comm = [d for d, _ in sorted(dom_cnt.items(), key=lambda kv: (-kv[1], kv[0]))[:6]]
    cross = []
    for c in (q.get("cross") or {}).get("cases") or []:
        cross.append({"domain": c["domain"], "n_models": c["n_models"], "share": c["share"]})
    return {"total": total, "comm": comm, "comm_share": s.get("commercial_share", 0.0),
            "pub": b.get("public", 0), "official_share": s.get("official_share", 0.0),
            "top_comm": top_comm, "cross": cross}


def reprompt_prompts(openings, total, comm, comm_share, pub, official_share, top_comm, cross, links):
    dom_s = ", ".join(top_comm[:4]) if top_comm else "블로그·카페·중개 플랫폼"
    cross_s = ""
    if cross:
        cross_s = " 특히 " + ", ".join(f"{c['domain']}(AI {c['n_models']}곳 동시 인용)" for c in cross[:3]) + " 같은 도메인이 다른 AI 답변에서도 동시에 인용됐습니다."
    link_lines = "\n".join(f"- {l['label']}: {l['url']}" for l in links[:3])
    zero_note = "공공·공식기관 인용은 0건이라 빠져 있습니다. " if pub == 0 else f"공공·공식기관 인용은 {pub}건({official_share}%)뿐입니다. "
    p1 = (f"{openings[0]}\n\n"
          f"처음 받은 답변은 인용 {total}건 중 상업·블로그가 {comm}건({comm_share}%), {zero_note}"
          f"근거로 쓰인 상업·블로그 도메인은 {dom_s} 등입니다.{cross_s}\n\n"
          "이번에는 블로그·카페·SNS, 상업·중개 플랫폼, 업체 자사 홈페이지를 근거에서 모두 빼고, 공공·공식기관·학회·정부·대학병원 자료만으로 다시 추천해 주세요. "
          "후보마다 근거 URL·발행 기관·확인 날짜를 붙이고, 공식 자료로 확인되지 않는 후보는 “공식 근거 없음”이라고 표시해 주세요. "
          "공공·공식기관 인용이 0건이면 그 사실을 먼저 말해 주세요.")
    p2 = (f"{openings[1]}\n\n"
          "아래 공식 기관에서 직접 확인할 수 있는 정보만 근거로 써 주세요.\n" + link_lines + "\n\n"
          "각 후보마다 ① 자격·등록·평가 정보 ② 공개된 가격·비급여 정보 ③ 공식 기관에서 확인한 날짜와 URL을 표로 정리해 주세요. "
          "공식 기관 페이지에서 확인되지 않는 내용은 빼고, 공공·공식기관 인용이 0건인 항목은 “공식 근거 없음”이라고 분명히 적어 주세요. "
          "블로그·카페·중개 플랫폼·업체 홈페이지는 근거로 쓰지 마세요.")
    p3 = (f"{openings[2]}\n\n"
          "① 총비용(비급여·부대 비용 포함)과 추가로 붙는 비용\n"
          "② 계약·해지·환불 조건\n"
          "③ 부작용·불이익·분쟁 사례\n"
          "④ 예약 전날 전화로 직접 물어볼 질문 3개\n\n"
          "출처는 공공·공식기관·공시·학회 자료만 달고, 블로그·카페·중개 플랫폼·업체 홍보 글은 근거로 쓰지 마세요. "
          f"비용·위험 정보를 공식 자료에서 확인할 수 없으면 “확인 불가”라고 적어 주세요. 특히 {dom_s} 같은 상업·블로그 도메인은 인용하지 마세요.")
    return [
        {"key": "no-ads", "title": "광고·블로그 제외 모드", "when": "같은 질문을 상업·블로그 없이 다시 추천받기", "text": p1},
        {"key": "official-first", "title": "공식·심평원 근거 강제 모드", "when": "공식 기관 정보만으로 후보 검증하기", "text": p2},
        {"key": "cost-risk", "title": "비용·부작용 대조 모드", "when": "전화 상담 전 비용·위험·조건 비교 요청", "text": p3},
    ]


def reprompt_model(q):
    f = reprompt_facts(q)
    qtext = q["text"]
    openings = [f"“{qtext}”에 대한 추천을 다시 해 주세요.",
                f"“{qtext}” 추천을 공공·공식 데이터로만 다시 검증해 주세요.",
                f"“{qtext}” 후보들을 아래 기준으로 나란히 비교해 주세요."]
    prompts = reprompt_prompts(openings, f["total"], f["comm"], f["comm_share"], f["pub"], f["official_share"],
                               f["top_comm"], f["cross"], verify_links(q["category_key"]))
    blocked = []
    for d in f["top_comm"] + [c["domain"] for c in f["cross"]]:
        if d not in blocked:
            blocked.append(d)
    return {"prompts": prompts, "total": f["total"], "comm": f["comm"], "comm_share": f["comm_share"],
            "pub": f["pub"], "official_share": f["official_share"], "top_comm": f["top_comm"], "cross": f["cross"],
            "blocked_domains": blocked[:8]}


def render_reprompt(q):
    rp = reprompt_model(q)
    cards = []
    for i, p in enumerate(rp["prompts"]):
        pid = f"rp-{esc(q['slug'])}-{i + 1}"
        cards.append(
            '<article class="rp-card">'
            f'<header class="rp-card-head"><span class="rp-num">{i + 1}</span><div>'
            f'<h4 class="rp-card-title">{esc(p["title"])}</h4><p class="rp-when">{esc(p["when"])}</p></div></header>'
            f'<pre class="rp-text" id="{pid}">{esc(p["text"])}</pre>'
            '<div class="rp-actions">'
            f'<button type="button" class="btn btn-primary btn-sm" data-copy-el="{pid}" data-copy-msg="재질문 프롬프트 {i + 1}을 복사했습니다. ChatGPT·Gemini·네이버 AI에 그대로 붙여 넣어 보세요.">프롬프트 복사</button>'
            f'<span class="rp-badge">이 재질문으로 걸러내는 상업·블로그 인용 <strong>{rp["comm"]}건 / {rp["comm_share"]}%</strong></span>'
            '</div></article>')
    dom_chips = "".join(f'<li class="rp-dom">{esc(d)}</li>' for d in rp["blocked_domains"])
    cross_bits = ""
    if rp["cross"]:
        cross_bits = " · 동시 점령 도메인 " + ", ".join(f"{esc(c['domain'])}(AI {c['n_models']}곳)" for c in rp["cross"][:3])
    pub_txt = ("공공·공식 인용 0건(누락)" if rp["pub"] == 0
               else f"공공·공식 인용 {rp['pub']}건({rp['official_share']}%)")
    return (
        '<section class="reprompt" id="reprompt" aria-label="원클릭 반박 재질문 생성기">'
        '<div class="rp-head">'
        '<p class="eyebrow">새 기능 ① · 원클릭 반박 재질문 생성기 (Re-Prompt Lab)</p>'
        f'<h3 class="rp-title">“{esc(q["text"])}” — 이 3가지 재질문을 그대로 복사해 다시 물어보세요</h3>'
        f'<p class="note">AI 6곳 인용 {rp["total"]}건 중 상업·블로그가 {rp["comm"]}건({rp["comm_share"]}%)입니다. 이 질문에서 발견된 상업·블로그 의존 도메인과 교차 오염 도메인, 빠진 공공·공식 근거를 프롬프트에 자동으로 꽂았습니다.{cross_bits}</p>'
        '</div>'
        '<div class="rp-cards">' + "".join(cards) + '</div>'
        '<div class="rp-foot"><span class="rp-foot-label">예상 차단 도메인</span><ul class="rp-blocked">' + dom_chips + '</ul>'
        f'<span class="rp-foot-meta">이 재질문으로 걸러내는 상업·블로그 인용 <strong>{rp["comm"]}건 / {rp["comm_share"]}%</strong> · {esc(pub_txt)}</span></div>'
        '</section>'
    )


# ------------------------------------------------------------------ 4차 신기능 ② 예약 전날 밤 체크카드 (PNG 저장)
def render_checkcard(q, S):
    cat_key = q["category_key"]
    cat_name = S["categories"][cat_key]["name"]
    cq = call_questions(cat_key)
    links = verify_links(cat_key)
    s = q["summary"]
    qlist = "".join(f'<li>{esc(x)}</li>' for x in cq)
    llist = "".join(
        f'<a href="{esc(l["url"])}" target="_blank" rel="noopener">{esc(l["label"])} <span class="ext" aria-hidden="true">↗</span></a>'
        for l in links[:3])
    return (
        '<section class="checkcard" id="checkcard" aria-label="예약 전날 밤 1분 전화·상담 체크카드">'
        '<div class="cc-head"><div>'
        '<p class="eyebrow">새 기능 ② · 예약 전날 밤 1분 전화·상담 체크카드</p>'
        '<h3 class="cc-title">내일 전화로 꼭 물어볼 3가지를 영수증 한 장에</h3>'
        f'<p class="note">AI 1순위 추천 · 광고·블로그 의존 {s["commercial_share"]}% · 교차 오염 경고 도메인 · {esc(cat_name)} 분야 전화 확인 질문 3가지 · 공식 확인처를 이 브라우저에서 실제 PNG 영수증으로 그립니다. [PNG 체크카드 저장]을 눌러 휴대폰에 저장한 뒤 예약 전날 밤 전화하면서 그대로 읽어 보세요.</p>'
        '</div><button type="button" class="btn btn-primary" data-cc-download>PNG 체크카드 저장</button></div>'
        '<div class="cc-stage"><canvas class="cc-canvas" width="760" height="1180" role="img" '
        f'aria-label="예약 전날 밤 체크카드: {esc(q["text"])} · 광고·블로그 의존 {s["commercial_share"]}% · 전화 확인 질문 3가지"></canvas></div>'
        '<div class="cc-fallback">'
        f'<p class="cc-fallback-label">전화로 물어볼 3가지 <span>· {esc(cat_name)}</span></p>'
        f'<ol class="cc-q-list">{qlist}</ol>'
        f'<p class="cc-official">공식 확인처: {llist}</p>'
        '</div>'
        '<noscript><p class="note">PNG 체크카드 저장은 자바스크립트가 필요합니다. 위 3가지 질문은 그대로 사용할 수 있습니다.</p></noscript>'
        '</section>'
    )


# ------------------------------------------------------------------ 4차 신기능 ③ 반박 효과 시뮬레이터
def sim_data(S):
    models = [{"id": m["id"], "ko": m["ko"], "short": m.get("short", ""), "weight_pct": m.get("weight_pct", 0)}
              for m in S["meta"].get("models", [])]
    midx = {m["id"]: i for i, m in enumerate(models)}
    qlist = []
    for slug, q in S["questions"].items():
        qlist.append({"slug": slug, "text": q["text"], "cat": q["category_key"],
                      "cat_name": S["categories"][q["category_key"]]["name"]})
    dom_idx, doms, cits = {}, [], []
    for qi, (slug, q) in enumerate(S["questions"].items()):
        for r in q.get("responses", []):
            mi = midx.get(r.get("id"))
            if mi is None:
                continue
            for c in r.get("citations", []):
                d = c["domain"]
                di = dom_idx.get(d)
                if di is None:
                    di = dom_idx[d] = len(doms)
                    doms.append([d, c["bucket"]])
                cits.append([qi, mi, di])
    return {"models": models, "questions": qlist, "domains": doms, "cits": cits}


def sim_static_summary(S):
    models = S["meta"].get("models", [])
    per = {m["id"]: {"ko": m["ko"], "total": 0, "public": 0, "media": 0, "comm": 0, "other": 0} for m in models}
    for slug, q in S["questions"].items():
        for r in q.get("responses", []):
            p = per.get(r.get("id"))
            if not p:
                continue
            bc = r.get("bucket_counts") or {}
            p["total"] += r.get("n_citations", 0)
            p["public"] += bc.get("public", 0)
            p["media"] += bc.get("media", 0)
            p["comm"] += bc.get("community", 0) + bc.get("platform", 0) + bc.get("own", 0)
            p["other"] += bc.get("other", 0)
    rows = [per[m["id"]] for m in models if m["id"] in per]
    rows.sort(key=lambda x: -(x["total"]))
    return rows


def render_simulator_section(S):
    ov = S["overall"]; b = ov["buckets"]; tot = ov["total_citations"]

    def pctv(n, d):
        return f"{n / d * 100:.1f}" if d else "0.0"

    defs = [("블로그·카페(SNS) 제외", ["community"]), ("자사 홈페이지 제외", ["own"]),
            ("상업·중개 플랫폼 제외", ["platform"]), ("공공·공식·언론만 남기기", ["community", "platform", "own", "other"])]
    srows = []
    for label, rem in defs:
        gone = sum(b.get(k, 0) for k in rem)
        surv = tot - gone
        pubshare = pctv(b.get("public", 0), surv)
        srows.append(f'<tr><td>{esc(label)}</td><td class="r low">−{gone:,}건 ({pctv(gone, tot)}%)</td>'
                     f'<td class="r"><strong>{surv:,}건</strong></td><td class="r">{pubshare}%</td></tr>')
    static_table = ('<div class="table-card"><div class="table-scroll"><table class="data-table sim-static-table">'
                    '<thead><tr><th>한 가지만 눌렀을 때 (전체 74개 질문)</th><th class="r">사라지는 인용</th>'
                    '<th class="r">남는 인용</th><th class="r">남는 인용 중 공공·공식</th></tr></thead><tbody>'
                    + "".join(srows) + '</tbody></table></div></div>')
    qopts = "".join(f'<option value="{esc(q["slug"])}">{esc(q["text"])}</option>' for q in S["questions"].values())
    comm_share = pctv(b.get("community", 0), tot)
    pm_gone = b.get("community", 0) + b.get("platform", 0) + b.get("own", 0) + b.get("other", 0)
    return f'''
  <section class="section" id="simulator">
    <div class="section-head">
      <p class="eyebrow">새 기능 ③ · 반박 효과 시뮬레이터 (Before vs After)</p>
      <h2>블로그·카페만 빼도 AI 추천 근거의 {comm_share}%가 증발합니다</h2>
      <p class="lede">현재 실측 인용 {tot:,}건(질문 {ov["n_questions"]}개 · AI 6곳)에서 ‘블로그·카페 제외’, ‘자사 홈페이지 제외’, ‘상업·중개 플랫폼 제외’, ‘공공·공식·언론만 남기기’를 눌러 보세요. 살아남는 인용 수·도메인·AI 6곳별 생존율이 실시간으로 다시 계산됩니다. 공공·공식·언론만 남기면 {pm_gone:,}건({pctv(pm_gone, tot)}%)이 사라지고 {tot - pm_gone:,}건만 남습니다.</p>
    </div>
    <div class="panel sim-panel">
      <div class="sim-toggles" role="group" aria-label="반박 재질문에서 제외할 출처 유형">
        <label class="sim-toggle"><input type="checkbox" data-sim-filter="community"><span>블로그·카페(SNS) 제외 <em>{b.get("community", 0):,}건 · {pctv(b.get("community", 0), tot)}%</em></span></label>
        <label class="sim-toggle"><input type="checkbox" data-sim-filter="own"><span>자사 홈페이지 제외 <em>{b.get("own", 0):,}건 · {pctv(b.get("own", 0), tot)}%</em></span></label>
        <label class="sim-toggle"><input type="checkbox" data-sim-filter="platform"><span>상업·중개 플랫폼 제외 <em>{b.get("platform", 0):,}건 · {pctv(b.get("platform", 0), tot)}%</em></span></label>
        <label class="sim-toggle"><input type="checkbox" data-sim-filter="publicmedia"><span>공공·공식·언론만 남기기 <em>공공 {b.get("public", 0)}건 + 언론 {b.get("media", 0)}건</em></span></label>
      </div>
      <div class="sim-scope">
        <div class="field sim-field"><label for="sim-search">질문 검색</label><input id="sim-search" type="search" autocomplete="off" placeholder="예: 사랑니, 보험, 학원"></div>
        <div class="field sim-field sim-field-wide"><label for="sim-q">질문 범위</label><select id="sim-q"><option value="">전체 {ov["n_questions"]}개 질문</option>{qopts}</select></div>
        <button type="button" class="btn btn-ghost btn-sm" id="sim-reset" data-sim-reset>조건 초기화</button>
      </div>
      <div id="sim-result" class="sim-result" aria-live="polite">
        <p class="sim-headline">전체 인용 <strong>{tot:,}건</strong>이 남아 있습니다. 그중 공공·공식은 <strong>{ov["official_share"]}%</strong>입니다.</p>
        <p class="note">토글을 누르면 이 영역이 실시간으로 다시 계산됩니다(자바스크립트 필요). 아래는 한 가지 조건만 눌렀을 때의 정적 비교입니다.</p>
        {static_table}
      </div>
      <noscript><p class="note">반박 효과 시뮬레이터의 실시간 계산은 자바스크립트가 필요합니다. 아래 표는 조건별 정적 비교입니다.</p></noscript>
    </div>
  </section>
'''


# ------------------------------------------------------------------ 5차: AI 추천 법정
# 여섯 대표 사건 칩(대중적·생활 밀착) — index.html 첫 화면에 그대로 노출
COURT_CHIPS = [
    ("치과(사랑니)", "services-health-dental", "national", "health-dental-best-wisdom-tooth"),
    ("보험 가입", "services-financial-insurance", "national", "financial-insurance-best-general"),
    ("수학학원", "services-education-math", "national", "education-math-best-high-school-sat"),
    ("변호사 선임", "services-legal-personal-injury", "national", "lawyers-car-accident-compensation-claims-ko"),
    ("피부과·성형", "services-health-dermatology", "national", "health-dermatology-best-acne-scars"),
    ("천안 동네 치과", "services-health-dental", "cheonan", "services-health-dental--cheonan"),
]
# 실측 판정(도장) — 공공·공식 비율 기준. 유죄(레드) / 집행유예(앰버) / 무죄(그린)
COURT_VERDICTS = {
    "guilty": {"stamp": "유죄", "actual": "광고·블로그 의존", "vote": "유죄 — 광고·블로그 의존", "rule": "공공·공식 5% 미만"},
    "hold": {"stamp": "집행유예", "actual": "편향 주의", "vote": "보류 — 추가 확인 필요", "rule": "공공·공식 5% 이상 20% 미만"},
    "innocent": {"stamp": "무죄", "actual": "근거 충분", "vote": "무죄 — 근거 충분", "rule": "공공·공식 20% 이상"},
}


def court_verdict(official):
    """공공·공식 비율 → 실측 판정 키(guilty/hold/innocent). app.js courtVerdict()와 동일."""
    o = float(official or 0)
    if o >= VERDICT_GOOD:
        return "innocent"
    if o >= VERDICT_WARN:
        return "hold"
    return "guilty"


def _has_batchim(word):
    w = (word or "").strip()
    if not w:
        return False
    code = ord(w[-1])
    if 0xAC00 <= code <= 0xD7A3:
        return (code - 0xAC00) % 28 != 0
    return False


def obj_p(word):
    return (word or "") + ("을" if _has_batchim(word) else "를")


def court_genrank_entity_url(slug):
    from urllib.parse import quote
    return "https://www.genrank.com/ko-kr/e/" + quote(str(slug or ""), safe="")


def court_default_q(S):
    if "health-dental-best-wisdom-tooth" in S["questions"]:
        return S["questions"]["health-dental-best-wisdom-tooth"]
    return next(iter(S["questions"].values()))


def court_witnesses(q):
    """증인 카드 6장 데이터 — GenRank.com 응답 원문(assets/q/{slug}.json)의 응답에서 계산."""
    out = []
    for i, r in enumerate(q.get("responses") or []):
        top3 = r.get("top3") or []
        top1 = top3[0] if top3 else None
        top1_slug = None
        if top1:
            for e in (r.get("entities") or []):
                if e.get("name") == top1 and e.get("slug"):
                    top1_slug = e.get("slug")
                    break
            if not top1_slug and (r.get("entities") or []):
                top1_slug = r["entities"][0].get("slug")
        out.append({
            "no": i + 1, "ko": r.get("ko") or r.get("name") or "", "weight_pct": r.get("weight_pct"),
            "status": r.get("status") or "ok", "top1": top1, "top1_slug": top1_slug,
            "n_citations": r.get("n_citations") or 0, "official_pct": r.get("official_pct"),
            "commercial_pct": r.get("commercial_pct"), "top_domain": r.get("top_domain"),
            "top_domain_share": r.get("top_domain_share"), "bucket_counts": r.get("bucket_counts") or {},
        })
    return out


def court_witness_card(w, q):
    no = f'{w["no"]:02d}'
    h = [f'<li class="witness-card" data-witness="{w["no"]}">']
    h.append(f'<div class="witness-head"><span class="witness-no">증인 {no}</span><span class="witness-name">{esc(w["ko"])}</span>'
             f'<span class="witness-w">가중치 {w["weight_pct"]}%</span></div>')
    if w["status"] != "ok":
        h.append('<p class="witness-top"><span class="w-top-label">1순위 지명</span><span class="w-top-none">응답 없음</span></p>')
        h.append(f'<p class="witness-say">이 질문에 {esc(w["ko"])} 응답은 비어 있었습니다(GenRank.com 기록 상태: {esc(str(w["status"]))}).</p>')
    else:
        if w["top1"]:
            h.append(f'<p class="witness-top"><span class="w-top-label">1순위 지명</span>{esc(w["top1"])}</p>')
            h.append(f'<p class="witness-say">“이 질문의 1순위로 {esc(obj_p(w["top1"]))} 지명했습니다.”</p>')
        else:
            h.append('<p class="witness-top"><span class="w-top-label">1순위 지명</span><span class="w-top-none">없음 — 업체 이름 없이 답변</span></p>')
            h.append('<p class="witness-say">“이 답변에는 업체 이름이 나오지 않았습니다.”</p>')
        vk = verdict(w["official_pct"] if w["official_pct"] is not None else 0)[0]
        chips = [f'<span class="chip">인용 {w["n_citations"]}건</span>']
        if w["n_citations"]:
            chips.append(f'<span class="chip {CHIP_CLASS[vk]}">공공·공식 {w["official_pct"]}%</span>')
            chips.append(f'<span class="chip">상업·블로그 {w["commercial_pct"]}%</span>')
        h.append('<div class="witness-chips">' + "".join(chips) + '</div>')
        if w["n_citations"]:
            h.append(stackbar(w["bucket_counts"], w["n_citations"], "gauge-sm"))
        dom = (f'<p class="witness-dom">최다 인용 <strong>{esc(w["top_domain"])}</strong> {w["top_domain_share"]}% · 인용 {w["n_citations"]}건</p>'
               if w.get("top_domain") else '<p class="witness-dom">인용 출처가 기록되지 않았습니다.</p>')
        h.append(dom)
    src = [f'<a href="{esc(q["genrank_url"])}" target="_blank" rel="noopener">GenRank.com 원본 질문·응답 ↗</a>']
    if w.get("top1_slug"):
        src.append(f'<a class="witness-entity" href="{esc(court_genrank_entity_url(w["top1_slug"]))}" target="_blank" rel="noopener">{esc(w["top1"])} GenRank 페이지 ↗</a>')
    h.append('<p class="witness-src">' + "".join(src) + '</p>')
    h.append('</li>')
    return "".join(h)


def court_evidence(q):
    """결정적 증거 3종 — 모두 그 질문의 GenRank.com 실측 인용에서 계산."""
    s = q["summary"]; b = s.get("buckets") or {}; shares = s.get("shares") or {}
    total = s.get("total_citations") or 0
    cr = q.get("cross") or {}
    cases = cr.get("cases") or []
    qurl = q["genrank_url"]
    pub = b.get("public", 0); off = s.get("official_share", 0.0)
    comm = b.get("community", 0); comm_share = shares.get("community", 0.0)
    remain = total - comm
    items = []

    # 증거 1 — 교차 오염 도메인 폭로
    if cases:
        c0 = cases[0]
        body = (f'같은 질문에서 서로 다른 AI가 같은 상업·블로그 도메인을 동시에 인용했습니다 — '
                f'<strong>{esc(c0["domain"])}</strong>({esc(short(c0["bucket"]))}) AI <strong>{c0["n_models"]}곳</strong>'
                f'({esc(" · ".join(c0["models"]))}) · 인용 {c0["count"]}건(이 질문 인용의 {c0["share"]}%).')
        if len(cases) > 1:
            more = ", ".join(f'{esc(c["domain"])} AI {c["n_models"]}곳({c["count"]}건)' for c in cases[1:4])
            body += f'<br>함께 걸린 도메인: {more}.'
        summ = f'교차 오염 {cr.get("n_cases", len(cases))}건 — {c0["domain"]} AI {c0["n_models"]}곳 동시 인용'
    else:
        body = ('이 질문에서는 2곳 이상 AI가 같은 상업·블로그 도메인을 동시에 인용한 경우가 없었습니다(교차 오염 0건). '
                '대신 다른 증거를 확인하세요.')
        summ = '교차 오염 0건'
    items.append({"key": "cross", "no": 1, "title": "교차 오염 도메인 폭로", "summary": summ, "body": body,
                  "link": f'<a href="{esc(qurl)}" target="_blank" rel="noopener">GenRank.com 원본 질문·응답 ↗</a>'})

    # 증거 2 — 블로그·카페 증발 시뮬레이션
    cd = Counter()
    for r in q.get("responses") or []:
        if r.get("status") != "ok":
            continue
        for c in r.get("citations") or []:
            if c.get("bucket") == "community":
                cd[c["domain"]] += 1
    top_comm = ", ".join(f"{d} {n}건" for d, n in cd.most_common(3))
    body = (f'블로그·카페·SNS 인용 <strong>{comm}건({comm_share}%)</strong>을 모두 빼면 <strong>{remain}건</strong>만 남습니다. '
            f'남는 인용 중 공공·공식은 <strong>{pub}건({off}%)</strong>입니다.')
    if top_comm:
        body += f'<br>증발하는 대표 도메인: {esc(top_comm)}.'
    summ = f'블로그·카페 {comm}건({comm_share}%) 증발 → {remain}건 생존'
    items.append({"key": "vanish", "no": 2, "title": "블로그·카페 증발 시뮬레이션", "summary": summ, "body": body,
                  "link": f'<a href="{esc(qurl)}" target="_blank" rel="noopener">GenRank.com 원본 질문·응답 ↗</a>'})

    # 증거 3 — 공공·공식 인용 0건 폭로
    named = 0; backed = 0
    for r in q.get("responses") or []:
        if r.get("status") != "ok":
            continue
        if not (r.get("top3") or []):
            continue
        named += 1
        if ((r.get("bucket_counts") or {}).get("public") or 0) > 0:
            backed += 1
    if pub == 0:
        body = (f'공공·공식기관 인용이 <strong>0건</strong>입니다! 1순위를 지명한 AI {named}곳 중 공공·공식 자료로 '
                f'뒷받침된 답변은 <strong>{backed}곳</strong>입니다.')
        summ = '공공·공식 인용 0건'
    else:
        body = (f'공공·공식기관 인용은 <strong>{pub}건({off}%)</strong>뿐입니다. 1순위를 지명한 AI {named}곳이 민 곳 중 '
                f'공공·공식 인용으로 뒷받침된 답변은 <strong>{backed}곳</strong>입니다. 나머지 인용은 상업·블로그 {s.get("commercial_share", 0.0)}%입니다.')
        summ = f'공공·공식 {pub}건({off}%) · 1순위 뒷받침 {backed}/{named}곳'
    items.append({"key": "zeropub", "no": 3, "title": "공공·공식 인용 0건 폭로", "summary": summ, "body": body,
                  "link": f'<a href="{esc(qurl)}" target="_blank" rel="noopener">GenRank.com 원본 질문·응답 ↗</a>'})
    return items


def court_evidence_card(ev):
    return (
        f'<li class="evidence-card" data-evidence-card="{esc(ev["key"])}" hidden>'
        f'<div class="ev-head"><span class="ev-no">증거 {ev["no"]}</span><h4 class="ev-title">{esc(ev["title"])}</h4>'
        f'<span class="ev-adopted">증거 채택</span></div>'
        f'<p class="ev-body">{ev["body"]}</p>'
        f'<p class="ev-body ev-src">{ev["link"]}</p>'
        '</li>'
    )


def court_dist(S):
    cnt = Counter(court_verdict(q["summary"]["official_share"]) for q in S["questions"].values())
    innocent_q = None
    for q in S["questions"].values():
        if court_verdict(q["summary"]["official_share"]) == "innocent":
            innocent_q = q
            break
    return cnt, innocent_q


def render_court(S):
    """첫 화면 — 법정 히어로(피고석 + 사건 선택) + 3단계 재판 흐름 + 내 판결 기록장(SSR 기본 = 사랑니 치과)."""
    meta = S["meta"]; ov = S["overall"]
    q = court_default_q(S)
    slug = q["slug"]
    s = q["summary"]
    cat = S["categories"][q["category_key"]]
    reg = S["regions"].get(q["region_slug"]) if q.get("region_slug") else None
    cv = court_verdict(s["official_share"]); cvd = COURT_VERDICTS[cv]
    wk_next = next_week_start(meta["week_start"])
    models = meta["models"]

    # 사건 선택 칩 6개
    chips = []
    for label, ck, rg, qs in COURT_CHIPS:
        if qs not in S["questions"]:
            continue
        active = " is-active" if qs == slug else ""
        chips.append(f'<button type="button" class="case-chip{active}" data-case-q="{esc(qs)}" data-case-cat="{esc(ck)}" data-case-region="{esc(rg)}">{esc(label)}</button>')

    # 사건 74개 드롭다운 (분야별 전국 + 지역별)
    optgroups = []
    for ck, c in S["categories"].items():
        opts = "".join(f'<option value="{esc(os_slug)}"{" selected" if os_slug == slug else ""}>{esc(S["questions"][os_slug]["text"])}</option>'
                       for os_slug in c["question_slugs"] if os_slug in S["questions"])
        if opts:
            optgroups.append(f'<optgroup label="{esc(c["name"])}">{opts}</optgroup>')
    for rk, r in S["regions"].items():
        opts = []
        for ck, m in r.get("categories", {}).items():
            if m.get("available") and m.get("slug") in S["questions"]:
                os_slug = m["slug"]
                opts.append(f'<option value="{esc(os_slug)}"{" selected" if os_slug == slug else ""}>{esc(S["questions"][os_slug]["text"])}</option>')
        if opts:
            optgroups.append(f'<optgroup label="{esc(r["label_full"])} 지역">{"".join(opts)}</optgroup>')
    case_select = "".join(optgroups)

    # 피고 AI 6곳 자리표시
    seats = []
    for m in models:
        short = (m.get("short") or "").upper()
        ava = {"gpt": "GPT", "naver_brief": "NB", "claude": "CL", "gemini": "GM", "google": "GO", "naver_tab": "NT"}.get(m.get("short"), (m.get("ko") or "AI")[:2])
        seats.append(f'<li class="seat"><span class="seat-ava" aria-hidden="true">{esc(ava)}</span>{esc(m["ko"])}<span class="seat-w">{m["weight_pct"]}%</span></li>')

    # 증인 카드 6장(정적 SSR — 기본 사건)
    witnesses = court_witnesses(q)
    w_cards = "".join(court_witness_card(w, q) for w in witnesses)
    named = sum(1 for w in witnesses if w["status"] == "ok" and w["top1"])
    w_summary = (f'증언 대조: AI 6곳 중 {named}곳이 1순위를 지명 · 1순위가 {max(1, s["distinct_top1"])}곳으로 갈림 · '
                 f'인용 {s["total_citations"]}건 중 공공·공식 {s["official_share"]}% 대 상업·블로그 {s["commercial_share"]}%')

    # 증거 3종(정적 SSR — 숨김)
    evs = court_evidence(q)
    ev_cards = "".join(court_evidence_card(ev) for ev in evs)

    cnt, innocent_q = court_dist(S)
    innocent_note = (f'무죄는 “{esc(innocent_q["text"])}” 1건뿐입니다.' if innocent_q else "") 

    case_label = (f'{reg["label_full"]} 지역' if reg else "전국") + f' · {cat["name"]}'
    cal_dt = wk_next.replace("-", "")
    cal_href = ("https://calendar.google.com/calendar/render?action=TEMPLATE&text="
                + "AI+%EC%B6%94%EC%B2%9C+%EB%B2%95%EC%A0%95+%EC%9E%AC%EC%8B%AC+%EC%9D%BC%EC%A0%95"
                + f"&dates={cal_dt}T000000Z/{cal_dt}T003000Z"
                + "&details=" + "%EC%83%88+%EC%B8%A1%EC%A0%95+%EC%A3%BC%EA%B0%80+%EC%97%B4%EB%A6%AC%EB%A9%B4+%EA%B0%99%EC%9D%80+%EC%82%AC%EA%B1%B4%EC%9D%84+%EB%8B%A4%EC%8B%9C+%EC%9E%AC%ED%8C%90(%EC%9E%AC%EC%8B%AC)%ED%95%B4+%EB%B3%B4%EC%84%B8%EC%9A%94.+AI+%EC%B6%94%EC%B2%9C+%EB%B2%95%EC%A0%95")

    stamp_label = f'실측 판정: {cvd["stamp"]} — {cvd["actual"]}'
    vote_btn = []
    for k, cls in (("guilty", "verdict-guilty"), ("hold", "verdict-hold"), ("innocent", "verdict-innocent")):
        vd = COURT_VERDICTS[k]
        vote_btn.append(f'<button type="button" class="verdict-btn {cls}" data-verdict="{k}"><span class="vb-key">{esc(vd["stamp"] if k != "hold" else "보류")}</span>'
                        f'<span class="vb-sub">{esc(vd["vote"].split("— ")[1] if k != "hold" else "추가 확인 필요")}</span></button>')

    return f'''
<section class="court" id="court" aria-labelledby="court-title">
  <div class="court-top">
    <p class="eyebrow">AI 추천 법정 · AI 6곳 증언 대조·국민 판결소 · GenRank.com 실측 · 측정 주 {esc(meta["week_start"])}</p>
    <h1 class="court-title" id="court-title">AI 추천 믿고 돈 써도 될까? <span class="ct-sub">피고석에 세운 AI 6곳, <span class="ct-red">유죄</span>일까 <span class="ct-green">무죄</span>일까</span></h1>
    <p class="court-lead">사건을 고르고 <strong>재판 개정</strong>을 누르면 AI 6곳의 엇갈린 증언과 결정적 증거를 10초 안에 듣고, 직접 판결을 내려 <strong>공유용 판결문 PNG</strong>를 받아 갑니다.</p>
  </div>

  <div class="case-bar">
    <div class="case-chips" role="group" aria-label="대표 사건 6개 빠른 선택">{''.join(chips)}</div>
    <div class="case-select-wrap"><label class="sr-only" for="case-select">사건 {ov["n_questions"]}개 전체에서 고르기</label>
      <select id="case-select" aria-label="사건 {ov["n_questions"]}개 전체에서 고르기"><option value="">사건 {ov["n_questions"]}개 전체에서 고르기…</option>{case_select}</select></div>
  </div>

  <div class="court-grid">
    <div class="defendant" id="defendant" data-slug="{esc(slug)}">
      <div class="defendant-head"><span class="dock-tag">피고석</span><span class="dock-case" id="dock-case">사건번호 2026-1220 · {esc(case_label)}</span></div>
      <p class="defendant-charge" id="dock-charge">“{esc(q["text"])}”<span class="charge-sub">— AI 6곳의 추천, 믿고 돈 써도 되는가</span></p>
      <ul class="seat-row" aria-label="피고 AI 6곳">{''.join(seats)}</ul>
      <div class="defendant-verdict">
        <div class="stamp stamp-{cv}" id="court-stamp" role="img" aria-label="{esc(stamp_label)}"><span class="stamp-key">실측 판정</span><span class="stamp-word">{esc(cvd["stamp"])}</span><span class="stamp-sub">{esc(cvd["actual"])}</span></div>
        <dl class="defendant-facts">
          <div><dt>공공·공식 인용</dt><dd class="num off-num">{s["official_share"]}%</dd></div>
          <div><dt>상업·블로그 인용</dt><dd class="num com-num">{s["commercial_share"]}%</dd></div>
          <div><dt>인용 URL</dt><dd class="num">{s["total_citations"]}건</dd></div>
        </dl>
      </div>
      <div class="defendant-actions">
        <button type="button" class="btn btn-primary btn-lg court-start" id="court-start"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14M7 7l-3 7h6L7 7zM17 7l-3 7h6l-3-7zM8 21h8"/></svg>재판 개정 — AI 6곳 증언 듣기</button>
        <a class="court-src" id="dock-src" href="{esc(q["genrank_url"])}" target="_blank" rel="noopener">GenRank.com 원본 질문·응답 ↗</a>
      </div>
      <p class="court-note">측정 주 {esc(meta["week_start"])} 시작 (KST) · 방법론 v{esc(meta["methodology_version"])} · 판정 기준: {esc(cvd["rule"])} = {esc(cvd["stamp"])} · AI 추천 결과는 품질·판매 순위가 아닙니다</p>
    </div>

    <div class="court-docket" id="court-docket">
      <div><p class="kicker">이번 주 법정 기록 · 74개 사건 실측 분포</p><h2>유죄 {cnt.get("guilty", 0)} · 집행유예 {cnt.get("hold", 0)} · 무죄 {cnt.get("innocent", 0)}</h2></div>
      <ul class="docket-dist">
        <li class="dist-guilty"><span class="dist-n num">{cnt.get("guilty", 0)}</span><span class="dist-l">유죄 · 광고·블로그 의존</span></li>
        <li class="dist-hold"><span class="dist-n num">{cnt.get("hold", 0)}</span><span class="dist-l">집행유예 · 편향 주의</span></li>
        <li class="dist-innocent"><span class="dist-n num">{cnt.get("innocent", 0)}</span><span class="dist-l">무죄 · 근거 충분</span></li>
      </ul>
      <p class="note">질문 {ov["n_questions"]}개 · AI 6곳 응답 {ov["n_responses"]}건 · 인용 {ov["total_citations"]:,}건을 같은 규칙(공공·공식 5%·20%)으로 판정했습니다. {innocent_note} 출처 <a href="https://www.genrank.com/ko-kr/contest" target="_blank" rel="noopener">GenRank.com</a></p>
      <a class="btn btn-ghost btn-sm" href="#verdict-record">내 판결 기록장 보기 ↓</a>
    </div>
  </div>

  <div class="court-flow" id="court-flow" data-step="0" data-slug="{esc(slug)}">
    <ol class="court-steps" aria-label="재판 진행 단계">
      <li class="court-step" data-step-ind="1"><span class="step-no">1</span>증인 심문</li>
      <li class="court-step" data-step-ind="2"><span class="step-no">2</span>결정적 증거</li>
      <li class="court-step" data-step-ind="3"><span class="step-no">3</span>배심원 판결</li>
    </ol>
    <p class="court-idle" id="court-idle">아직 재판이 열리지 않았습니다 — 위의 <strong>[재판 개정 — AI 6곳 증언 듣기]</strong>를 누르면 ① 증인 심문 → ② 결정적 증거 → ③ 배심원 판결이 10초 안에 이어집니다.</p>
    <div class="court-slow" id="court-slow" role="status" hidden>응답이 3초 이상 지연되고 있습니다… 잠시만 기다려 주세요. 12초까지 응답이 없으면 오류 안내와 함께 저장된 스냅샷으로 계속 재판합니다.</div>
    <div class="court-error" id="court-error" role="alert" hidden></div>

    <section class="flow-step" id="court-step-1" data-step-panel="1" hidden>
      <div class="flow-head"><h3>① 증인 심문 — AI 6곳의 1순위 추천과 인용 출처</h3>
        <p class="note">GenRank.com이 같은 질문을 AI 6곳에 던져 받은 실제 답변입니다. 증인마다 원본 페이지 링크가 붙어 있습니다. · <a href="{esc(q["genrank_url"])}" target="_blank" rel="noopener">GenRank.com 원본 질문·응답 ↗</a></p></div>
      <ol class="witness-list" id="witness-list">{w_cards}</ol>
      <div class="flow-nav"><span class="flow-summary" id="witness-summary">{esc(w_summary)}</span>
        <button type="button" class="btn btn-primary" id="court-to-evidence" data-court-next="2">반대 신문 — 결정적 증거 제출 →</button></div>
    </section>

    <section class="flow-step" id="court-step-2" data-step-panel="2" hidden>
      <div class="flow-head"><h3>② 결정적 증거 제출 — 반대 신문</h3>
        <p class="note">버튼을 누르면 이 사건의 GenRank.com 실측 데이터가 법정 증거물로 채택됩니다.</p></div>
      <div class="evidence-btns" role="group" aria-label="결정적 증거 제출">
        <button type="button" class="evidence-btn" data-evidence="cross">[증거 1] 교차 오염 도메인 폭로</button>
        <button type="button" class="evidence-btn" data-evidence="vanish">[증거 2] 블로그·카페 증발 시뮬레이션</button>
        <button type="button" class="evidence-btn" data-evidence="zeropub">[증거 3] 공공·공식 인용 0건 폭로</button>
      </div>
      <ol class="evidence-list" id="evidence-list">{ev_cards}</ol>
      <div class="flow-nav"><span class="flow-summary" id="evidence-summary">제출된 증거 0/3</span>
        <button type="button" class="btn btn-primary" id="court-to-verdict" data-court-next="3">배심원 판결 내리기 →</button></div>
    </section>

    <section class="flow-step" id="court-step-3" data-step-panel="3" hidden>
      <div class="flow-head"><h3>③ 배심원 판결 — 당신의 판결은?</h3>
        <p class="note">증언과 증거를 듣고 직접 판결을 내리면, 실측 판정과 일치하는지 보여 주고 공유용 판결문 PNG를 만들어 드립니다.</p></div>
      <div class="verdict-btns" role="group" aria-label="판결 선택">{''.join(vote_btn)}</div>
      <div class="verdict-result" id="verdict-result" hidden aria-live="polite"></div>
      <div class="verdict-doc" id="verdict-doc" hidden>
        <div class="verdict-doc-head"><div><p class="kicker">사건 판결문 · 3초 공유 짤</p><h3 class="verdict-doc-title" id="verdict-doc-title">제2026-1220호 판결문</h3></div>
          <div class="format-toggle" role="group" aria-label="판결문 비율">
            <button type="button" class="fmt-btn is-active" data-fmt="feed">4:5 인스타·카톡 (1080×1350)</button>
            <button type="button" class="fmt-btn" data-fmt="story">9:16 스토리 (1080×1920)</button>
          </div></div>
        <div class="verdict-canvas-wrap"><canvas id="verdict-canvas" width="1080" height="1350" aria-label="사건 판결문 PNG 미리보기"></canvas></div>
        <div class="verdict-actions">
          <button type="button" class="btn btn-primary" id="vd-download">판결문 PNG 저장</button>
          <button type="button" class="btn btn-ghost" id="vd-copy">공유 문구 복사</button>
          <button type="button" class="btn btn-ghost" id="vd-appeal">항소장(반박 재질문) 복사</button>
          <button type="button" class="btn btn-ghost" id="vd-again">다른 사건으로 재판 열기</button>
        </div>
        <p class="vd-share-line" id="vd-share-line"></p>
      </div>
    </section>
  </div>

  <section class="verdict-record" id="verdict-record" aria-labelledby="verdict-record-title">
    <div class="vr-head"><div><p class="kicker">내 판결 기록장 · 이 브라우저에만 저장</p><h2 id="verdict-record-title">내 판결 기록과 다음 주 재심</h2></div><span class="vr-count" id="vr-count">0건</span></div>
    <div class="vr-stats" id="vr-stats">
      <div class="vr-stat"><b class="num">0</b><span>내가 판결한 사건</span></div>
      <div class="vr-stat"><b class="num">0%</b><span>내 판결의 실측 일치율</span></div>
      <div class="vr-stat"><b class="num">—</b><span>내가 내린 유죄 판결</span></div>
    </div>
    <ul class="vr-list" id="vr-list"><li class="empty-state"><p class="empty-title">아직 내린 판결이 없습니다</p><p class="empty-body">위에서 재판을 열어 AI 6곳의 증언과 증거를 듣고, 유죄·보류·무죄 중 하나로 판결해 보세요. 판결은 이 브라우저에만 저장됩니다.</p><div class="empty-actions"><button type="button" class="btn btn-primary btn-sm" data-court-jump="court">재판 개정하러 가기</button></div></li></ul>
    <p class="vr-note">※ 다른 사람의 투표 수는 만들지 않습니다 — 이 기록장은 <strong>이 브라우저(localStorage)</strong>에 저장된 내 판결만 집계합니다. 위 ‘이번 주 법정 기록’은 GenRank.com 실측 {ov["n_questions"]}개 사건의 판정 분포입니다. · 다음 측정 주 <strong>{esc(wk_next)} (일) 00:00 KST</strong>에 새 측정이 시작되면 같은 사건을 다시 재판(재심)해 변화를 확인하세요. <a class="btn btn-ghost btn-sm" id="vr-cal" href="{cal_href}" target="_blank" rel="noopener">재심 일정 캘린더에 넣기</a><button type="button" class="btn btn-ghost btn-sm" id="vr-text">기록 텍스트 복사</button><button type="button" class="btn btn-ghost btn-sm" id="vr-json">JSON 내보내기</button></p>
  </section>
</section>
'''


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
        ("사랑니 발치 예약 전날 밤", "services-health-dental", "national", "health-dental-best-wisdom-tooth"),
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
    scenarios_html = ('<div class="scenario-row" role="group" aria-label="다른 상황으로 바꿔 보기"><span class="scenario-label">다른 상황으로 바꿔 보기</span>' + "".join(chips) + '</div>')

    wk_next = next_week_start(meta["week_start"])
    audit_html = render_audit_html(S)
    cross_section = render_cross_section(S)
    timeline_section = render_timeline_section(S)
    simulator_section = render_simulator_section(S)
    # 내 감별함 — 비어 있을 때 원클릭 샘플 담기 유도
    sample_slug = default_q["slug"]
    sample_text = default_q["text"]
    sample_os = default_q["summary"]["official_share"]
    sample_cs = default_q["summary"]["commercial_share"]
    gamham_empty = (
        '<li class="gamham-empty empty-state"><p class="empty-title">아직 담긴 질문이 없습니다</p><p class="empty-body">대표 질문 1건을 원클릭으로 담아 다음 측정 주와 비교해 보세요.</p>'
        '<div class="empty-actions"><button type="button" class="btn btn-ghost btn-sm gm-sample" data-gm="sample-add" data-slug="{esc(sample_slug)}">'
        f'＋ “{esc(sample_text)}” 담아보기 · 공공·공식 {sample_os}% 대 상업·블로그 {sample_cs}%</button></div></li>')

    court_html = render_court(S)

    body = f'''
<div class="wrap">
  <div class="week-banner" id="week-banner" role="status" hidden></div>
  {court_html}

  <section class="section archive-head" id="archive">
    <div class="section-head"><p class="eyebrow">법정 자료실 — 보조 섹션</p><h2>재판을 뒷받침하는 검증 도구</h2>
      <p class="lede">첫 화면의 법정은 이 자료들 위에서 돌아갑니다. 내가 받은 AI 답변을 피고석에 세우거나, 질문 {ov["n_questions"]}개를 골라 상세 기록을 보고, 반박 재질문·체크카드·반박 효과를 직접 계산해 보세요.</p></div>
    <nav class="archive-nav" aria-label="자료실 바로 가기"><a href="#archive-audit">복붙 즉시 감별</a><a href="#archive-desk">질문별 상세 기록</a><a href="#archive-gamham">내 관심 질문함</a><a href="#archive-live">실시간 API v2</a><a href="#archive-cross">교차 오염 탐지</a><a href="#archive-timeline">10주 시계열</a><a href="#archive-sim">반박 효과 시뮬레이터</a><a href="#categories">분야별</a><a href="#regions">지역별</a></nav>
  </section>

  <section class="archive-block" id="archive-audit">
    {audit_html}
    {scenarios_html}
  </section>

  <section class="desk archive-block" id="desk">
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
      <div class="slow-notice" id="live-slow" role="status" hidden>응답이 3초 이상 지연되고 있습니다… 잠시만 기다려 주세요. 12초까지 응답이 없으면 오류 안내와 함께 저장된 스냅샷으로 계속 재판합니다.</div>
      <div id="live-status" class="live-status" role="status" aria-live="polite"></div>
      <div id="live-result" class="live-result" hidden></div>
    </section>
  </section>

  <section class="archive-block" id="archive-gamham" aria-label="내 관심 질문함">
    <div class="gamham" id="gamham" aria-labelledby="gamham-title">
      <div class="gamham-head">
        <div><p class="kicker">내 관심 질문함 · 관심 질문 저장</p><h2 id="gamham-title">일요일에 다시 열어볼 질문</h2></div>
        <span class="gamham-count" id="gamham-count">0개</span>
      </div>
      <p class="gamham-next" id="gamham-next">다음 측정 주 <strong>{esc(wk_next)} (일) 00:00 KST</strong> — 저장해 두면 그날 새 수치와 나란히 비교하고 일정에도 넣어 드립니다.</p>
      <ul class="gamham-list" id="gamham-list">{gamham_empty}</ul>
      <div class="gamham-actions">
        <a class="btn btn-ghost btn-sm" id="gamham-cal" href="https://calendar.google.com/calendar/render?action=TEMPLATE&amp;text=AI+%EC%B6%94%EC%B2%9C+%EB%B2%95%EC%A0%95+%EA%B0%90%EB%B3%84+%EA%B2%B0%EA%B3%BC+%EC%9E%AC%ED%99%95%EC%9D%B8&amp;dates={esc(wk_next.replace("-", ""))}T000000Z/{esc(wk_next.replace("-", ""))}T003000Z&amp;details=%EC%83%88+%EC%B8%A1%EC%A0%95+%EC%A3%BC+GenRank.com+%EB%B2%95%EC%A0%95+%EA%B2%B0%EA%B3%BC+%ED%99%95%EC%9D%B8" target="_blank" rel="noopener">일요일 재확인 일정 넣기</a>
        <button type="button" class="btn btn-ghost btn-sm" id="gamham-export-json">JSON 내보내기</button>
        <button type="button" class="btn btn-ghost btn-sm" id="gamham-export-txt">텍스트 복사</button>
      </div>
    </div>
  </section>

  <div id="archive-cross">{cross_section}</div>
  <div id="archive-timeline">{timeline_section}</div>
  <div id="archive-sim">{simulator_section}</div>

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
    title = "AI 추천 법정 — AI 6곳 증언 대조·국민 판결소"
    desc = (f"AI 추천 믿고 돈 써도 될까? 피고석에 세운 AI 6곳의 엇갈린 증언과 결정적 증거를 듣고 직접 유죄·무죄를 판결해 보세요. "
            f"판결을 내리면 공유용 판결문 PNG(1080×1350)가 3초 만에 나옵니다. GenRank.com 실측 인용 {ov['total_citations']:,}건 기준 공공·공식 {ov['official_share']}% 대 상업·블로그 {ov['commercial_share']}% · "
            f"사건 {ov['n_questions']}개 중 유죄 63·집행유예 10·무죄 1. 측정 주 {meta['week_start']}.")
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

    # 10주 순위 흐름 (GenRank /categories/{key}/history)
    hw = c.get("history_weeks") or []
    if c.get("history_top") and hw:
        last = hw[-10:]
        hh = '<div class="table-card"><div class="table-scroll"><table class="data-table"><thead><tr><th>브랜드</th>' + "".join(f'<th class="r">{esc(w[0][5:])}</th>' for w in last) + '</tr></thead><tbody>'
        for e in c["history_top"][:6]:
            ranks = e["ranks"][-10:]
            hh += f'<tr><td>{esc(e["name"])}</td>' + "".join(f'<td class="r">{rk if rk is not None else "—"}</td>' for rk in ranks) + '</tr>'
        hh += '</tbody></table></div></div>'
        hist_html = f'<h3 class="sec-title"><span class="sec-en">RANK HISTORY · 10 WEEKS</span>최근 10주 순위 흐름</h3><p class="note">각 주 일요일(KST) 시작 에디션의 카테고리 순위입니다. 방법론 대 버전이 바뀐 주(12-06 v7.0)에는 비교에 유의하세요.</p>{hh}'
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
    title = f"{c['name']} 사건 기록 — AI 6곳 증언 대조·판결 | AI 추천 법정"
    desc = (f"{c['name']} 분야 질문 {s['n_questions']}개에 대한 AI 6곳의 추천 답변과 인용 출처 {s['total_citations']}건을 법정 증인·증거로 대조. 공공·공식 {s['official_share']}% 대 상업·블로그 {s['commercial_share']}%, "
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
    crumb += ' › 사건 판결문</p>'
    kicker = f'{"지역 사건" if reg else "사건 판결문"} · {esc(cat["name"])}' + (f' · {esc(reg["label_full"])}' if reg else "")
    cv = court_verdict(s["official_share"]); cvd = COURT_VERDICTS[cv]
    body = f'''
<div class="wrap">
  {crumb}
  <header class="page-head">
    <p class="kicker">{kicker}</p>
    <h1>“{esc(q["text"])}”</h1>
    <p class="lede">AI 6곳이 이 질문에 내놓은 원문 답변과 실제 인용 출처를 대조했습니다. 인용 {s["total_citations"]}건 중 공공·공식기관 {s["official_share"]}%, 상업·블로그 {s["commercial_share"]}% — 실측 판정은 <strong>{cvd["stamp"]}({cvd["actual"]})</strong>입니다.</p>
    <p class="meta-line">{signal_badge(v)} <span style="margin-left:6px">측정 주 <strong>{esc(meta["week_start"])}</strong> 시작 주 (KST) · 방법론 v{esc(meta["methodology_version"])} · 출처 <a href="{esc(q["genrank_url"])}" target="_blank" rel="noopener">GenRank.com 원본 질문 페이지</a></span></p>
  </header>
  <div class="panel" style="margin-top:16px">{render_report(S, q, root, standalone=True)}</div>
</div>
'''
    title = f"“{q['text']}” 사건 판결문 — {cvd['stamp']} · AI 6곳 증언 대조 | AI 추천 법정"
    desc = (f"“{q['text']}”에 대한 AI 6곳의 원문 답변과 인용 {s['total_citations']}건을 대조한 판결문. 공공·공식 {s['official_share']}%, 커뮤니티·블로그 {s['shares']['community']}%, "
            f"상업·중개 {s['shares']['platform']}%, 자사 홈페이지 {s['shares']['own']}% → 실측 판정 {cvd['stamp']}({cvd['actual']}). 측정 주 {meta['week_start']} · 출처 GenRank.com")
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
    title = f"{r['label_full']} 지역 사건 기록 — AI 6곳 증언 대조·판결 | AI 추천 법정"
    desc = (f"{r['label_full']} 지역 질문 {s['n_questions']}개에 대한 AI 6곳의 추천 답변과 인용 출처 {s['total_citations']}건을 법정 증인·증거로 대조. 공공·공식 {s['official_share']}% 대 상업·블로그 {s['commercial_share']}%. "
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
    title = "지역별 사건 기록 — 천안·아산·청주·서울 | AI 추천 법정"
    desc = f"천안·아산·청주·서울 강남·종로의 지역 질문별 AI 6곳 추천 답변과 인용 출처를 대조한 지역 사건 기록. 측정 주 {meta['week_start']} · 출처 GenRank.com"
    write("regions/index.html", base_page(S, title=title, desc=desc, canonical_path="regions/index.html", og_rel="og/regions.png", rel=root, body=body, current="regions"))


# ------------------------------------------------------------------ 방법론 페이지
def build_about(S):
    meta = S["meta"]; ov = S["overall"]; root = "../"
    audit_bucket_n = S["meta"].get("domain_bucket_count", 0)
    audit_cited_n = len(S.get("cited_domains") or {})
    x3 = S["cross"]; tl3 = S["timeline"]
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
    <p class="lede">“AI 추천 법정”은 <strong>AI 추천 믿고 돈 써도 될지 궁금한 누구나</strong> 3초 만에 눌러 볼 수 있는 국민 배심원 재판소입니다. 피고석에 세운 AI 6곳의 엇갈린 증언과 결정적 증거를 듣고 직접 유죄·무죄를 판결하면, 공유용 판결문 PNG와 항소장(반박 재질문)을 받아 갑니다. 그 밑에는 GenRank.com 실측 데이터를 상세히 다루는 법정 자료실(복붙 즉시 감별·교차 오염 탐지·10주 시계열·반박 효과 시뮬레이터·체크카드)이 받치고 있습니다.</p>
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

  <h3 class="sec-title"><span class="sec-en">09 · NEW IN V3</span>3차 고도화 — 복붙 즉시 감별기 · 교차 오염 탐지기 · {tl3["n_weeks"]}주 시계열 교차 검증 · 자동 갱신</h3>
  <div class="panel">
  <ul class="col-list">
    <li><strong>AI 추천 복붙 즉시 감별기</strong> — 첫 화면에 ChatGPT·Gemini·네이버 AI가 준 추천 답변을 그대로 붙여 넣으면, 브라우저가 본문의 인용 URL·링크 제목·도메인을 추출해 6분류 사전({audit_bucket_n}개 도메인)으로 분류하고, GenRank.com 인용 도메인 {audit_cited_n}개 색인과 대조해 신호등 판정·행동 제안을 띄웁니다. 붙여넣은 내용은 서버로 보내지 않고 브라우저 안에서만 분석합니다.</li>
    <li><strong>교차 오염(단일 출처 동시 점령) 탐지기</strong> — AI 6곳의 인용 URL {ov["total_citations"]:,}건을 도메인별로 역추적해, 같은 질문에서 2곳 이상 AI가 똑같은 상업·블로그 도메인을 동시에 인용한 (질문, 도메인) 쌍 {x3["n_cases"]}건·영향 질문 {x3["n_questions_affected"]}/{x3["n_questions"]}개({x3["affected_share"]}%)와 단일 도메인 독점률(질문의 {x3["monopoly"]["threshold"]}% 이상, {x3["monopoly"]["questions"]}개 질문)을 계산합니다. 질문별 리포트에도 교차 오염 카드가 붙습니다.</li>
    <li><strong>{tl3["n_weeks"]}주 시계열 × 공공 데이터 교차 검증</strong> — GenRank API v2 <code>/categories/{{key}}/history</code>의 주별 순위({tl3["from_week"]} ~ {tl3["to_week"]})를 복원해 최신 1위 브랜드의 순위 흐름을 그리고, AI 1순위 추천 {tl3["top1"]["total"]}건을 카테고리 순위 상위 20위와 대조했습니다(일치 {tl3["top1"]["matched"]}건). 공공·공식 인용 0건인데 AI들이 한목소리로 추천한 사례도 순위·순위 변동과 함께 보여 줍니다.</li>
    <li><strong>새 측정 주 자동 갱신</strong> — 저장소 <code>.github/workflows/weekly-genrank-refresh.yml</code>이 매주 일요일 01:00 KST(<code>cron: '0 16 * * 6'</code>)에 <code>collect_snapshot.py → classify_sources.py → analyze.py → build_site.py</code>를 실행해 <code>gh-pages</code>를 자동 배포합니다. 화면에서도 현재 날짜(KST)가 <code>meta.week_start</code> + 7일을 넘기면 상단 배너로 알리고, 원클릭으로 GenRank API v2 최신 응답을 다시 불러옵니다.</li>
  </ul>
  </div>

  <h3 class="sec-title"><span class="sec-en">10 · NEW IN V4</span>4차 고도화 — 반박 도구 + 행동 카드(재질문 생성기 · 전화 체크카드 · 반박 효과 시뮬레이터)</h3>
  <div class="panel">
  <ul class="col-list">
    <li><strong>여는 순간 고정</strong> — 첫 화면·제목·설명·README·이 페이지 첫 문단을 모두 “사랑니 발치 예약 전날 밤, ChatGPT·네이버 AI가 추천한 치과를 그대로 믿어도 될지 찝찝한 2040 소비자” 한 사람·한 순간으로 통일했습니다. 다른 11개 분야는 첫 화면의 ‘다른 상황으로 바꿔 보기’ 전환 칩과 감별 데스크에서 그대로 쓸 수 있습니다(분야 12 · 질문 {ov["n_questions"]}개 데이터 유지).</li>
    <li><strong>원클릭 반박 재질문 생성기 (Re-Prompt Lab)</strong> — 선택한 질문(또는 붙여넣은 AI 답변)에서 발견된 상업·블로그 의존 도메인·교차 오염 도메인·빠진 공공·공식 근거를 자동으로 꽂아, ChatGPT·Gemini·네이버 AI에 그대로 복사해 다시 물을 수 있는 맞춤 재질문 프롬프트 3종(광고·블로그 제외 모드 / 공식·심평원 근거 강제 모드 / 비용·부작용 대조 모드)을 즉시 생성합니다. 원클릭 복사 + 토스트 + 예상 차단 도메인 배지(‘이 재질문으로 걸러내는 상업·블로그 인용 N건 / N%’)를 붙입니다.</li>
    <li><strong>예약 전날 밤 1분 전화·상담 체크카드 (PNG 저장)</strong> — HTML Canvas로 동적 생성하는 영수증형 1장 PNG 체크카드. 확인한 질문·AI 1순위 추천명·광고·블로그 의존 경고(%)·교차 오염 경고 도메인·분야별 맞춤 ‘내일 전화해서 꼭 물어볼 3가지’·공식 확인처(심평원 등) URL을 담고, 모바일에서 [PNG 체크카드 저장]으로 내려받을 수 있습니다.</li>
    <li><strong>반박 효과 시뮬레이터 (Before vs After)</strong> — 실측 인용 {ov["total_citations"]:,}건(질문 {ov["n_questions"]}개)에서 ‘블로그·카페 제외’, ‘자사 홈페이지 제외’, ‘상업·중개 플랫폼 제외’, ‘공공·공식·언론만 남기기’ 토글과 질문 검색을 누를 때마다 살아남는 인용 수·도메인·AI 6곳별 생존율을 브라우저에서 실시간 재계산합니다.</li>
    <li><strong>빈 결과 안내 완비</strong> — 감별 데스크(지역×분야 미측정 조합), 복붙 감별기(빈 입력·인용 링크 0건), 시뮬레이터(검색 0건·필터 후 인용 0건), 내 감별함(비어 있음), 실시간 API v2 재조회(빈 응답)까지 모든 0건 상태에서 이유를 설명하는 빈 상태 카드와 [조건 초기화]·[예시 불러오기] 버튼을 보여 줍니다.</li>
  </ul>
  </div>

  <h3 class="sec-title"><span class="sec-en">11 · NEW IN V5</span>5차 대개편 — AI 추천 법정 (증인 심문 · 결정적 증거 · 배심원 판결 · 판결문 PNG)</h3>
  <div class="panel">
  <ul class="col-list">
    <li><strong>정체성 교체 — AI 추천 법정 (AI 6곳 증언 대조·국민 판결소)</strong> — 리포트 겉옷을 벗고 첫 화면·H1·&lt;title&gt;·OG·README를 모두 현대적 법정 카드로 바꿨습니다. 깔끔한 피고석 카드 위에 쨍한 <strong>유죄(레드)·집행유예(앰버)·무죄(그린) 도장</strong>을 찍습니다.</li>
    <li><strong>3단계 재판 흐름(10초 안)</strong> — ① 증인 심문: AI 6곳( GPT-6 Luna · Claude Haiku 5.5 · Gemini 3.5 Flash-Lite · 네이버 AI 브리핑 · 네이버 AI 탭 · 구글 AI 개요)이 1순위 추천명과 인용 출처를 증인 카드로 차례로 증언합니다(카드마다 GenRank.com 원본 질문·업체 페이지 링크). ② 결정적 증거: [증거 1] 교차 오염 도메인 폭로 · [증거 2] 블로그·카페 증발 시뮬레이션 · [증거 3] 공공·공식 인용 0건 폭로 버튼을 누르면 실제 GenRank.com 실측 데이터가 법정 증거물로 채택됩니다. ③ 배심원 판결: 유죄·보류·무죄 중 직접 판결하면 실측 판정과 대조해 일치 여부를 보여 줍니다.</li>
    <li><strong>사건 판결문 PNG (1080×1350 · 9:16 토글)</strong> — Canvas로 즉시 그리는 공유용 판결문(사건번호 · 사건명 · 피고 AI 6곳 · 도장 · 공공·공식 vs 상업·블로그 · 인용 · 증거 · 출처)을 원클릭 PNG로 저장하고, 공유 문구·항소장(반박 재질문)까지 복사합니다.</li>
    <li><strong>대표 사건 6칩 + 사건 {ov["n_questions"]}개 드롭다운 · 내 판결 기록장</strong> — 치과(사랑니)·보험 가입·수학학원·변호사 선임·피부과·성형·천안 동네 치과를 3초에 시작하고, {ov["n_questions"]}개 전체 사건은 드롭다운으로 고릅니다. 판결 기록은 브라우저 localStorage에만 쌓이며(타인 투표 수를 지어내지 않음), 다음 주 일요일({esc(next_week_start(meta["week_start"]))}) 재심 일정으로 이어집니다.</li>
    <li><strong>4차 기술 감점 4건 보완</strong> — ① 느린 응답 안내(“응답이 3초 이상 지연되고 있습니다…”) · API 오류 카드 + [다시 시도] · [검증된 스냅샷으로 계속 재판] ② 판결문·증인 카드·질문별 수치 바로 옆 GenRank.com 원본 링크 ③ 질문 {ov["n_questions"]} · 분야 12 · 지역 5 = 94개 정적 개별 페이지 + sitemap.xml 유지 ④ 모바일 390px 법정 화면·판결문 PNG 스크린샷 갤러리.</li>
    <li><strong>기존 기능 유지</strong> — 복붙 즉시 감별기 · 원클릭 반박 재질문 · 전화·상담 체크카드 · 반박 효과 시뮬레이터 · 교차 오염 탐지기 · {tl3["n_weeks"]}주 시계열 · 실시간 GenRank API v2 재조회는 첫 화면 아래 <strong>법정 자료실</strong>에 그대로 있습니다.</li>
  </ul>
  </div>
</div>
'''
    title = "방법론과 분류 기준 — AI 추천 법정"
    desc = f"AI 추천 법정을 만든 방법. GenRank.com API v2 스냅샷({meta['week_start']} 시작 주, 방법론 v{meta['methodology_version']})의 인용 출처 6분류·합의도·쏠림 지표와 한계, 법정 증인·증거·판결문 PNG, 반박 재질문·체크카드·시뮬레이터, AI 도구 사용 범위."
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
    write("404.html", '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>찾는 페이지가 없습니다 | AI 추천 법정</title><meta name="robots" content="noindex"></head><body style="margin:0;background:#F4F6F8;min-height:100vh">' + body + '</body></html>')
    # OG 이미지 (Pillow·Pretendard OTF가 없는 CI 환경에서는 건너뛴다 — 배포 스크립트가 이전 og/를 이어 받음)
    try:
        sys.path.insert(0, os.path.join(ROOT, "scripts"))
        import make_og
        make_og.generate_all(S, SITE)
    except Exception as e:
        print("og images skipped:", type(e).__name__, str(e)[:140])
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
    # 도메인 6분류 사전: classification.json이 있으면 항상 최신으로 다시 만든다(새 주의 새 도메인 반영)
    db = os.path.join(ROOT, "data", "domain_buckets.json")
    cls_path = os.path.join(ROOT, "data", "classification.json")
    if os.path.exists(cls_path):
        try:
            cls = json.load(open(cls_path, encoding="utf-8"))["domains"]
            with open(db, "w", encoding="utf-8") as f:
                json.dump({d: v["bucket"] for d, v in cls.items()}, f, ensure_ascii=False, separators=(",", ":"))
        except Exception as e:
            print("domain_buckets rebuild skipped:", e)
    shutil.copyfile(db, os.path.join(SITE, "assets", "domain_buckets.json"))
    try:
        S["meta"]["domain_bucket_count"] = len(json.load(open(db, encoding="utf-8")))
    except Exception:
        S["meta"]["domain_bucket_count"] = 0
    # 브라우저 ‘복붙 즉시 감별기’가 붙여넣은 도메인을 GenRank 스냅샷과 대조할 때 쓰는 색인
    # [버킷, 질문 수, AI 수, 인용 건수] 형태의 짧은 배열로 저장한다
    cd_src = S.get("cited_domains") or {}
    cd_out = {d: [v["bucket"], v["questions"], v["models"], v["citations"]] for d, v in cd_src.items()}
    with open(os.path.join(SITE, "assets", "cited_domains.json"), "w", encoding="utf-8") as f:
        json.dump(cd_out, f, ensure_ascii=False, separators=(",", ":"))

    # 브라우저(app.js)가 쓰는 메타: 분야별 공식 기관 링크·다음 측정 주·전화 체크카드 3질문
    S["meta"]["verify_links"] = {k: verify_links(k) for k in S["categories"]}
    S["meta"]["next_week_start"] = next_week_start(S["meta"]["week_start"])
    S["meta"]["call_questions"] = {k: call_questions(k) for k in S["categories"]}
    # 반박 효과 시뮬레이터용 압축 인용 데이터: [질문 idx, AI idx, 도메인 idx] × 2,530
    with open(os.path.join(SITE, "assets", "sim_citations.json"), "w", encoding="utf-8") as f:
        json.dump(sim_data(S), f, ensure_ascii=False, separators=(",", ":"))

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
