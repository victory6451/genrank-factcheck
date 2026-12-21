#!/usr/bin/env python3
"""GenRank.com 공개 API v2 클라이언트 — AI 추천 감별기 저장소 루트 진입점.

실제 호출 베이스: https://www.genrank.com/api/v2
  GET /questions/{slug}/results?language=ko     질문별 AI 6곳 원문 답변·인용 URL·지명 엔티티
  GET /categories/{key}/rankings?language=ko    분야별 최신 주 순위·지난주 순위
  GET /categories/{key}/citations?language=ko   분야별 인용 도메인
  GET /regions?language=ko                      지역 목록
  GET /models?language=ko                       AI 패널과 가중치
  GET /methodology?language=ko                  방법론 현재·다음 버전

인증: 모든 요청에 `Authorization: Bearer $GENRANK_API_KEY` (환경변수의 이름 있는 비밀값).
      키는 출력하거나 파일에 저장하지 않는다. 키가 없으면 401 안내와 함께 종료한다.

사용 예:
  python3 genrank_api.py question health-dental-best-wisdom-tooth
  python3 genrank_api.py question health-dental-best-wisdom-tooth --json
  python3 genrank_api.py rankings services-health-dental --limit 10
  python3 genrank_api.py models
  python3 genrank_api.py methodology
  python3 genrank_api.py regions --match cheonan,asan,cheongju

같은 로직이 웹 화면(web/app.js, "실시간 API v2 재조회" 패널)에도 브라우저 fetch로 들어 있습니다.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from itertools import combinations

ROOT = os.path.dirname(os.path.abspath(__file__))
API_BASE = "https://www.genrank.com/api/v2"
USER_AGENT = "genrank-factcheck-api-client/1.0 (https://victory6451.github.io/genrank-factcheck/)"
BUCKET_ORDER = ["public", "media", "community", "platform", "own", "other"]
BUCKET_LABELS = {
    "public": "공공·공식기관", "media": "언론·전문지", "community": "커뮤니티·블로그·SNS",
    "platform": "상업·중개 플랫폼", "own": "자사 공식 홈페이지", "other": "기타·미분류",
}

# ---- 도메인 6분류 규칙 (scripts/classify_sources.py의 규칙을 API 클라이언트용으로 옮긴 것) ----
PUBLIC_TLDS = (".go.kr", ".or.kr", ".ac.kr", ".gov", ".mil.kr", ".re.kr", ".edu",
               ".gouv.fr", ".go.jp", ".lg.jp")
PUBLIC_ORG_HOSTS = {"kaoms.org", "kperio.org", "koreanmedicine.org", "aafp.org"}
COMMUNITY_HOSTS = {"blog.naver.com", "cafe.naver.com", "kin.naver.com", "m.blog.naver.com",
                   "m.cafe.naver.com", "youtube.com", "m.youtube.com", "instagram.com",
                   "facebook.com", "threads.net", "x.com", "twitter.com", "brunch.co.kr",
                   "vod.afreecatv.com", "dcinside.com", "clien.net", "ppomppu.co.kr"}
COMMUNITY_SUFFIX = ("tistory.com", "blogspot.com", "velog.io", "brunch.co.kr")
COMMUNITY_PREFIX = ("blog.", "cafe.", "kin.", "m.blog.", "m.cafe.", "m.kin.")
PLATFORM_HOSTS = {
    "map.naver.com", "m.place.naver.com", "place.naver.com", "naver.me", "booking.naver.com",
    "map.kakao.com", "place.map.kakao.com", "local.kakao.com", "daangn.com", "karrotmarket.com",
    "modoodoc.com", "my-doctor.io", "dentstat.com", "cashdoc.me", "classup.io", "apt25.co.kr",
    "banksalad.com", "academy.prompie.com", "academy.hakwonsin.co.kr", "goodoc.co.kr",
    "doctornow.co.kr", "teamo.kr", "ddocdoc.com",
}
APPBUILDER_SUFFIX = (".vercel.app", ".netlify.app", ".pages.dev", ".github.io",
                     ".creatorlink.net", ".oopy.io", ".imweb.me", ".dothome.co.kr")
INFO_RE = re.compile(r"(순위|비교|총정리|후기|어디가|랭킹|체크리스트|모음|꿀팁|BEST\s*\d|TOP\s*\d|TOP\d|\d+곳|\d+개|가이드|정리해|선택\s*기준|고르는\s*법|추천\s*(사이트|top|TOP|best|BEST)|베스트|정보\s*공유)")
PROVIDER_RE = re.compile(r"(의원|병원|한의원|한방병원|치과|피부과|정형외과|이비인후과|성형외과|클리닉|법무법인|법률사무소|노무법인|변호사|노무사|세무사|회계사|학원|어학원|교습소|공인중개|부동산중개|개업공인중개|학원비|진료|상품안내|원장|전문의|어학|잉글리시|잉글리쉬|수학|과외|상가|분양)")
INSTITUTION_RE = re.compile(r"(법무법인|법률사무소|노무법인|노무사\s*사무소|한의원|한방병원|의원|병원|클리닉|학원|어학원|교습소|공인중개사\s*사무소)")
BUSINESS_TLDS = (".co.kr", ".kr", ".com", ".net", ".me", ".shop", ".store", ".app", ".legal",
                 ".healthcare", ".jp", ".io", ".cc", ".im")


def _load_domain_buckets():
    path = os.path.join(ROOT, "data", "domain_buckets.json")
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return {}


DOMAIN_BUCKETS = _load_domain_buckets()


def classify_domain(domain, title=""):
    """인용 URL의 도메인 → 6버킷(공공·공식 / 언론 / 커뮤니티·블로그 / 상업·중개 / 자사 / 기타)."""
    host = (domain or "").lower().strip().rstrip(".")
    if not host:
        return "other"
    if host in DOMAIN_BUCKETS:
        return DOMAIN_BUCKETS[host]
    if host.startswith("www."):
        host = host[4:]
    if host in DOMAIN_BUCKETS:
        return DOMAIN_BUCKETS[host]
    title = title or ""
    if host.endswith(PUBLIC_TLDS) and not host.endswith(".org"):
        return "public"
    if host in PUBLIC_ORG_HOSTS or (host.endswith(".org") and host != "en.wikipedia.org"):
        return "public"
    if host in COMMUNITY_HOSTS or host.endswith(COMMUNITY_SUFFIX) or host.startswith(COMMUNITY_PREFIX):
        return "community"
    if ".blog." in host or host.startswith(("blog.", "cafe.", "m.blog.", "m.cafe.")):
        return "community"
    if host in PLATFORM_HOSTS or host.endswith((".naver.com", ".daum.net", ".kakao.com")):
        return "platform"
    if host.endswith(APPBUILDER_SUFFIX):
        if title and PROVIDER_RE.search(title) and not INFO_RE.search(title):
            return "own"
        return "community"
    if title:
        if INFO_RE.search(title) and not (INSTITUTION_RE.search(title) and not re.search(r"순위|비교|총정리|\d+곳|\d+개|어디가|랭킹|BEST\s*\d|TOP\s*\d", title)):
            return "community"
        if PROVIDER_RE.search(title):
            return "own"
    if host.endswith(BUSINESS_TLDS):
        return "own"
    return "other"


# ------------------------------------------------------------------ HTTP
class GenRankAPIError(Exception):
    def __init__(self, message, status=0, retry_after=None):
        super().__init__(message)
        self.status = status
        self.retry_after = retry_after


def _headers():
    key = os.environ.get("GENRANK_API_KEY", "").strip()
    h = {"Accept": "application/json", "User-Agent": USER_AGENT}
    if key:
        h["Authorization"] = "Bearer " + key
    return h


def api_get(path, params=None, timeout=30, retries=1):
    """GET https://www.genrank.com/api/v2{path}?{params} → JSON(dict).

    429/503은 Retry-After(최대 60초)만큼 기다렸다가 한 번 더 시도한다.
    실패 시 status 코드를 담은 GenRankAPIError를 던진다(키 값은 절대 메시지에 넣지 않는다).
    """
    if not path.startswith("/"):
        path = "/" + path
    q = dict(params or {})
    q.setdefault("language", "ko")
    url = API_BASE + path + "?" + urllib.parse.urlencode(q)
    last_err = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, headers=_headers())
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read().decode("utf-8", "replace")
                try:
                    data = json.loads(body)
                except json.JSONDecodeError as e:
                    raise GenRankAPIError("응답 JSON을 읽지 못했습니다: %s" % e, status=r.status)
                data["_http"] = {"status": r.status, "etag": r.headers.get("ETag"),
                                 "quota_remaining": r.headers.get("X-Quota-Remaining"),
                                 "quota_month_remaining": r.headers.get("X-Quota-Month-Remaining"),
                                 "rate_remaining": r.headers.get("X-RateLimit-Remaining")}
                return data
        except urllib.error.HTTPError as e:
            detail = ""
            try:
                detail = e.read().decode("utf-8", "replace")[:200]
            except Exception:
                pass
            ra = e.headers.get("Retry-After") if e.headers else None
            if e.code in (429, 503) and attempt < retries:
                wait = min(int(ra or 20) + 1, 60)
                print("HTTP %d — %d초 뒤 다시 시도합니다…" % (e.code, wait), file=sys.stderr)
                time.sleep(wait)
                last_err = GenRankAPIError("HTTP %d: %s" % (e.code, detail), e.code, ra)
                continue
            if e.code in (401, 403):
                raise GenRankAPIError("HTTP %d — API 키가 없거나 올바르지 않습니다. 환경변수 GENRANK_API_KEY를 확인하세요." % e.code, e.code, ra)
            if e.code == 429:
                raise GenRankAPIError("HTTP 429 — 요청 한도를 초과했습니다(Retry-After %s초)." % (ra or "?"), 429, ra)
            raise GenRankAPIError("HTTP %d — %s" % (e.code, detail or e.reason), e.code, ra)
        except urllib.error.URLError as e:
            last_err = GenRankAPIError("네트워크 오류: %s" % e.reason, 0)
            if attempt < retries:
                time.sleep(2)
                continue
            raise last_err
        except TimeoutError:
            last_err = GenRankAPIError("응답 시간 초과(%d초)" % timeout, 0)
            if attempt < retries:
                continue
            raise last_err
    raise last_err or GenRankAPIError("알 수 없는 오류")


def redact(text):
    """로그·오류 메시지에 API 키나 Bearer 토큰이 섞이지 않게 가린다."""
    s = str(text or "")
    key = os.environ.get("GENRANK_API_KEY", "").strip()
    if key:
        s = s.replace(key, "[REDACTED]")
    s = re.sub(r"Bearer\s+[A-Za-z0-9_\-.]+", "Bearer [REDACTED]", s)
    return s


# ------------------------------------------------------------------ 질문 재분석(스냅샷과 같은 지표)# ------------------------------------------------------------------ 질문 재분석(스냅샷과 같은 지표)
def pct(n, d):
    return round(n / d * 100, 1) if d else 0.0


def naver_related(domain):
    return domain == "naver.com" or domain.endswith(".naver.com")


def analyze_results(payload, model_order=None):
    """GET /questions/{slug}/results 응답 → 감별기 지표(요약)와 모델별 분류 결과."""
    models = payload.get("models") or []
    # 가중치 순(같으면 이름순)으로 정렬해 스냅샷 패널과 같은 순서로 보여 준다
    models = sorted(models, key=lambda m: (-(m.get("weight") or 0), m.get("name") or ""))
    order = [m["model_id"] for m in models]
    by_id = {m["model_id"]: m for m in models}
    resp_by_id = {r.get("model_id"): r for r in (payload.get("responses") or [])}

    responses, total, bc_total, dom_counter, top3_sets, top1_list = [], 0, Counter(), Counter(), [], []
    naver_n = answered = 0
    for mid in order:
        m = by_id[mid]
        r = resp_by_id.get(mid)
        if not r:
            responses.append({"model_id": mid, "name": m.get("name"), "provider": m.get("provider"),
                              "weight_pct": round((m.get("weight") or 0) * 100), "status": "missing",
                              "n_citations": 0, "official_pct": None, "top1": None, "citations": []})
            continue
        cits, bc = [], Counter()
        for c in r.get("citations") or []:
            dom = (c.get("domain") or "").lower()
            b = classify_domain(dom, c.get("title") or "")
            cits.append({"url": c.get("url"), "domain": dom, "title": c.get("title") or "", "bucket": b})
            bc[b] += 1
            bc_total[b] += 1
            total += 1
            dom_counter[dom] += 1
            if naver_related(dom):
                naver_n += 1
        status = r.get("status", "ok")
        if status == "ok":
            answered += 1
        ents = sorted(r.get("entities") or [], key=lambda e: (e.get("rank") or 999))
        top3 = [e.get("name") for e in ents[:3] if e.get("name")]
        if top3:
            top3_sets.append(set(top3))
            top1_list.append(ents[0].get("name"))
        responses.append({
            "model_id": mid, "name": m.get("name"), "provider": m.get("provider"),
            "weight_pct": round((m.get("weight") or 0) * 100), "status": status,
            "response_text": r.get("response_text") or "", "top1": ents[0].get("name") if ents else None,
            "top3": top3, "n_citations": len(cits),
            "bucket_counts": {b: bc[b] for b in BUCKET_ORDER if bc[b]},
            "official_pct": pct(bc["public"], len(cits)) if cits else None,
            "commercial_pct": pct(bc["community"] + bc["platform"] + bc["own"], len(cits)) if cits else None,
            "citations": cits,
        })

    jac = None
    if len(top3_sets) >= 2:
        vals = []
        for a, b in combinations(top3_sets, 2):
            u = len(a | b)
            vals.append(len(a & b) / u if u else 0.0)
        jac = round(sum(vals) / len(vals) * 100)
    name_models = Counter(n for s in top3_sets for n in s)
    consensus = name_models.most_common(1)[0] if name_models else (None, 0)
    summary = {
        "total_citations": total,
        "buckets": {b: bc_total[b] for b in BUCKET_ORDER},
        "shares": {b: pct(bc_total[b], total) for b in BUCKET_ORDER},
        "official_share": pct(bc_total["public"], total),
        "commercial_share": pct(bc_total["community"] + bc_total["platform"] + bc_total["own"], total),
        "media_share": pct(bc_total["media"], total),
        "other_share": pct(bc_total["other"], total),
        "naver_share": pct(naver_n, total), "naver_citations": naver_n,
        "top_domain": dom_counter.most_common(1)[0][0] if dom_counter else None,
        "top_domain_share": pct(dom_counter.most_common(1)[0][1], total) if dom_counter else 0.0,
        "distinct_domains": len(dom_counter),
        "answered_models": answered, "named_models": len(top3_sets),
        "agreement_jaccard": jac,
        "consensus_entity": consensus[0], "consensus_models": consensus[1],
        "distinct_top1": len(set(top1_list)),
    }
    return {"summary": summary, "responses": responses,
            "week_start": payload.get("week_start"),
            "methodology_version": payload.get("methodology_version"),
            "question": (payload.get("question") or {}),
            "models": models}


def verdict_label(official_share):
    o = float(official_share or 0)
    if o >= 20:
        return "근거 충분"
    if o >= 5:
        return "편향 주의"
    return "광고·블로그 의존"


# ------------------------------------------------------------------ CLI 명령
def cmd_question(args):
    data = api_get("/questions/%s/results" % urllib.parse.quote(args.slug), {"language": args.language})
    a = analyze_results(data)
    s = a["summary"]
    if args.json:
        out = {"endpoint": "/questions/%s/results" % args.slug, "week_start": a["week_start"],
               "methodology_version": a["methodology_version"], "question": a["question"],
               "verdict": verdict_label(s["official_share"]), "summary": s, "models": a["responses"],
               "http": data.get("_http")}
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 0
    q = a["question"]
    print("질문: %s  (%s)" % (q.get("text") or args.slug, args.slug))
    print("측정 주: %s · 방법론 v%s · 언어 %s" % (a["week_start"], a["methodology_version"], args.language))
    print("판정: %s — 공공·공식 %.1f%% 대 상업·블로그 %.1f%% (인용 %d건)" % (
        verdict_label(s["official_share"]), s["official_share"], s["commercial_share"], s["total_citations"]))
    print("AI 합의도: %s%% · 1순위가 서로 다른 수: %d곳 · 최다 인용: %s %.1f%% · 네이버 계열 %.1f%%" % (
        "—" if s["agreement_jaccard"] is None else s["agreement_jaccard"], s["distinct_top1"],
        s["top_domain"] or "—", s["top_domain_share"], s["naver_share"]))
    print("버킷: " + " · ".join("%s %d건" % (BUCKET_LABELS[b], s["buckets"][b]) for b in BUCKET_ORDER))
    print("-" * 72)
    for m in a["responses"]:
        if m["status"] != "ok":
            print("· %-22s 응답 없음 (status=%s)" % (m["name"], m["status"]))
            continue
        print("· %-22s 인용 %2d건 · 공공·공식 %s%% · 상업·블로그 %s%% · 1순위 %s" % (
            m["name"], m["n_citations"],
            "—" if m["official_pct"] is None else m["official_pct"],
            "—" if m["commercial_pct"] is None else m["commercial_pct"],
            m["top1"] or "—"))
    if data.get("_http"):
        h = data["_http"]
        print("-" * 72)
        print("HTTP %s · 남은 일 한도 %s · 남은 월 한도 %s" % (h.get("status"), h.get("quota_remaining"), h.get("quota_month_remaining")))
    return 0


def cmd_rankings(args):
    data = api_get("/categories/%s/rankings" % urllib.parse.quote(args.category), {"language": args.language, "limit": args.limit})
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=1))
        return 0
    cat = data.get("category") or {}
    print("분야: %s (%s) · 측정 주 %s · 방법론 v%s · 전체 %s개 브랜드" % (
        cat.get("name_ko") or args.category, args.category, data.get("week_start"),
        data.get("methodology_version"), data.get("total")))
    for r in (data.get("rankings") or [])[:args.limit]:
        print("%3s. %-28s 점수 %s (지난주 %s)" % (r.get("rank"), r.get("name"), r.get("score"), r.get("previous_rank")))
    return 0


def cmd_regions(args):
    data = api_get("/regions", {"language": args.language})
    regs = data.get("regions") or []
    if args.match:
        want = [x.strip() for x in args.match.split(",") if x.strip()]
        regs = [r for r in regs if r.get("slug") in want or any(a in r.get("aliases", []) for a in want) or r.get("name_ko") in want]
    if args.json:
        print(json.dumps({"meta": data.get("meta"), "regions": regs}, ensure_ascii=False, indent=1))
        return 0
    print("지역 %d곳 (응답 전체 %d곳)" % (len(regs), len(data.get("regions") or [])))
    for r in regs[:args.limit]:
        leaves = r.get("leaves") or []
        pub = sum(1 for x in leaves if x.get("published"))
        print("· %-16s %-12s %-8s 측정 업종 %d개(공개 %d)" % (r.get("slug"), r.get("name_ko"), r.get("level"), len(leaves), pub))
    return 0


def cmd_models(args):
    data = api_get("/models", {"language": args.language})
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=1))
        return 0
    print("AI 패널 %d곳 (방법론 v%s)" % (len(data.get("models") or []), (data.get("meta") or {}).get("methodology_version")))
    for m in sorted(data.get("models") or [], key=lambda x: -(x.get("weight") or 0)):
        print("· %-24s %-28s 가중치 %3d%% · %s" % (m.get("model_id"), m.get("name"), round((m.get("weight") or 0) * 100), m.get("provider")))
    return 0


def cmd_methodology(args):
    data = api_get("/methodology", {"language": args.language})
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=1))
        return 0
    cur = data.get("current") or {}
    nxt = data.get("next") or {}
    print("현재 방법론: v%s (시행 %s)" % (cur.get("version"), cur.get("effective_from")))
    print("다음 방법론: v%s (시행 %s, 예고 %s)" % (nxt.get("version"), nxt.get("effective_from"), nxt.get("announced")))
    return 0


def cmd_citations(args):
    data = api_get("/categories/%s/citations" % urllib.parse.quote(args.category), {"language": args.language, "limit": args.limit})
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=1))
        return 0
    rows = []
    for d in (data.get("domains") or [])[:args.limit]:
        dom = (d.get("domain") or "").lower()
        rows.append((dom, classify_domain(dom, ((d.get("urls") or [{}])[0]).get("title") or ""), d.get("responses")))
    print("분야 %s 인용 도메인 상위 %d (측정 주 %s)" % (args.category, len(rows), data.get("week_start")))
    for dom, b, n in rows:
        print("· %-32s %-10s 응답 %s" % (dom, BUCKET_LABELS[b], n))
    return 0


def build_parser():
    p = argparse.ArgumentParser(description="GenRank.com API v2 클라이언트 — AI 추천 감별기")
    p.add_argument("--language", default="ko", help="언어 (기본 ko)")
    sub = p.add_subparsers(dest="cmd", required=True)

    q = sub.add_parser("question", help="질문별 AI 응답·인용을 받아 다시 분류")
    q.add_argument("slug")
    q.add_argument("--json", action="store_true")
    q.set_defaults(func=cmd_question)

    r = sub.add_parser("rankings", help="분야별 최신 주 순위")
    r.add_argument("category")
    r.add_argument("--limit", type=int, default=10)
    r.add_argument("--json", action="store_true")
    r.set_defaults(func=cmd_rankings)

    reg = sub.add_parser("regions", help="지역 목록")
    reg.add_argument("--match", help="쉼표로 구분한 slug 또는 이름 (예: cheonan,asan)")
    reg.add_argument("--limit", type=int, default=20)
    reg.add_argument("--json", action="store_true")
    reg.set_defaults(func=cmd_regions)

    m = sub.add_parser("models", help="AI 패널과 가중치")
    m.add_argument("--json", action="store_true")
    m.set_defaults(func=cmd_models)

    me = sub.add_parser("methodology", help="방법론 버전")
    me.add_argument("--json", action="store_true")
    me.set_defaults(func=cmd_methodology)

    c = sub.add_parser("citations", help="분야별 인용 도메인과 감별기 분류")
    c.add_argument("category")
    c.add_argument("--limit", type=int, default=15)
    c.add_argument("--json", action="store_true")
    c.set_defaults(func=cmd_citations)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    if not os.environ.get("GENRANK_API_KEY", "").strip():
        print("안내: 환경변수 GENRANK_API_KEY 가 비어 있습니다. GenRank.com API v2는 Bearer 키가 필요하며, 키 없이 호출하면 401이 납니다.", file=sys.stderr)
    try:
        return args.func(args)
    except GenRankAPIError as e:
        print("오류: " + redact(str(e)), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
