#!/usr/bin/env python3
"""snapshot.json + classification.json → data/site-data.json

사이트 빌드(scripts/build_site.py)와 인터랙티브 리포트(assets/app.js)가 함께 쓰는 분석 결과.
지표 정의
  - 근거 신뢰도(공공·공식 비율): 인용 URL 건수 중 '공공·공식기관' 버킷 비율
  - 상업·블로그 비율: (커뮤니티·블로그 + 상업·중개 플랫폼 + 자사 공식 홈페이지) 버킷 비율
  - AI 합의도: AI별 상위 3개 지명 브랜드 집합의 평균 쌍별 자카드(Jaccard) 유사도
               + 가장 많은 AI가 상위 3개에 올린 브랜드와 그 브랜드를 올린 AI 수
  - 쏠림: 단일 도메인/네이버 계열 도메인 인용 점유율, AI별 최다 인용 도메인 점유율
"""
import json
import os
import re
from collections import Counter, defaultdict
from itertools import combinations

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_URL = os.environ.get("SITE_URL", "https://victory6451.github.io/genrank-factcheck").rstrip("/")

BUCKET_ORDER = ["public", "media", "community", "platform", "own", "other"]
# ‘상업·블로그’ 버킷 — 교차 오염(단일 출처 동시 점령) 탐지 대상
COMMERCIAL_BUCKETS = ("community", "platform", "own")
BUCKET_LABELS = {
    "public": "공공·공식기관",
    "media": "언론·전문지",
    "community": "커뮤니티·블로그·SNS",
    "platform": "상업·중개 플랫폼",
    "own": "자사 공식 홈페이지",
    "other": "기타·미분류",
}
BUCKET_SHORT = {
    "public": "공공·공식",
    "media": "언론·전문지",
    "community": "커뮤니티·블로그",
    "platform": "상업·중개",
    "own": "자사 홈페이지",
    "other": "기타",
}

MODEL_KO = {
    "openai/gpt-6-luna": ("GPT-6 Luna", "챗GPT 계열"),
    "serpapi/naver-ai-overview": ("네이버 AI 브리핑", "네이버"),
    "anthropic/claude-haiku-5.5": ("Claude Haiku 5.5", "클로드"),
    "google/gemini-3.5-flash-lite": ("Gemini 3.5 Flash-Lite", "제미나이"),
    "serpapi/google-ai-overview": ("구글 AI 개요", "구글 검색 AI"),
    "serpapi/naver-ai-mode": ("네이버 AI 탭", "네이버"),
}
MODEL_SHORT = {
    "openai/gpt-6-luna": "gpt",
    "serpapi/naver-ai-overview": "naver_brief",
    "anthropic/claude-haiku-5.5": "claude",
    "google/gemini-3.5-flash-lite": "gemini",
    "serpapi/google-ai-overview": "google",
    "serpapi/naver-ai-mode": "naver_tab",
}
REGION_LABELS = {
    "cheonan": ("천안", "천안시", "충청남도 천안시"),
    "asan": ("아산", "아산시", "충청남도 아산시"),
    "cheongju": ("청주", "청주시", "충청북도 청주시"),
    "seoul-gangnam": ("서울 강남", "서울 강남구", "서울특별시 강남구"),
    "seoul-jongno": ("서울 종로", "서울 종로구", "서울특별시 종로구"),
}


def pct(n, d):
    return round(n / d * 100, 1) if d else 0.0


def naver_related(domain):
    return domain == "naver.com" or domain.endswith(".naver.com")


def analyze_question(slug, r, cat_key, region_slug, scope, models, cmap):
    model_by_id = {m["model_id"]: m for m in models}
    order = [m["model_id"] for m in models]  # /models 응답 순서 = 가중치 순
    resp_by_id = {x["model_id"]: x for x in r.get("responses", [])}
    responses = []
    buckets_total = Counter()
    total_citations = 0
    dom_counter = Counter()
    naver_n = 0
    top3_sets = []
    top1_list = []
    answered = 0

    for mid in order:
        m = model_by_id[mid]
        rr = resp_by_id.get(mid)
        short = MODEL_SHORT.get(mid, mid.split("/")[-1])
        ko = MODEL_KO.get(mid, (m["name"], ""))
        if not rr:
            responses.append({"id": mid, "short": short, "name": m["name"], "ko": ko[0], "provider": m["provider"],
                              "weight_pct": round(m["weight"] * 100), "status": "missing", "citations": [],
                              "response_text": "", "entities": [], "bucket_counts": {}, "n_citations": 0})
            continue
        cits = []
        bc = Counter()
        for c in rr.get("citations") or []:
            dom = (c.get("domain") or "").lower()
            cl = cmap.get(dom, {})
            b = cl.get("bucket", "other")
            cits.append({"url": c.get("url"), "domain": dom, "title": c.get("title") or "",
                         "bucket": b, "reason": cl.get("reason", "unclassified"), "note": cl.get("note", "")})
            bc[b] += 1
            buckets_total[b] += 1
            total_citations += 1
            dom_counter[dom] += 1
            if naver_related(dom):
                naver_n += 1
        status = rr.get("status", "ok")
        if status == "ok":
            answered += 1
        ents = sorted(rr.get("entities") or [], key=lambda e: (e.get("rank") or 999))
        ent_list = [{"name": e.get("name"), "slug": e.get("slug"), "rank": e.get("rank")} for e in ents]
        top3 = [e["name"] for e in ent_list[:3] if e.get("name")]
        if top3:
            top3_sets.append(set(top3))
            top1_list.append(ent_list[0]["name"])
        top_dom = dom_counter_for_resp(cits)
        responses.append({
            "id": mid, "short": short, "name": m["name"], "ko": ko[0], "provider": m["provider"],
            "weight_pct": round(m["weight"] * 100), "status": status, "route": rr.get("route"),
            "measured_at": rr.get("measured_at"),
            "response_text": rr.get("response_text") or "",
            "entities": ent_list[:12], "top3": top3,
            "citations": cits, "n_citations": len(cits),
            "bucket_counts": {b: bc[b] for b in BUCKET_ORDER if bc[b]},
            "official_pct": pct(bc["public"], len(cits)) if cits else None,
            "commercial_pct": pct(bc["community"] + bc["platform"] + bc["own"], len(cits)) if cits else None,
            "top_domain": top_dom[0] if top_dom else None,
            "top_domain_share": pct(top_dom[1], len(cits)) if top_dom else None,
        })

    # 합의도 (상위 3개 지명 브랜드 집합의 쌍별 자카드 평균)
    jac = None
    if len(top3_sets) >= 2:
        vals = []
        for a, b in combinations(top3_sets, 2):
            union = len(a | b)
            vals.append(len(a & b) / union if union else 0.0)
        jac = round(sum(vals) / len(vals) * 100)
    name_models = Counter()
    for s in top3_sets:
        for n in s:
            name_models[n] += 1
    consensus = name_models.most_common(1)[0] if name_models else (None, 0)
    consensus_list = [{"name": n, "models": c} for n, c in name_models.most_common(6)]
    top1_counter = Counter(top1_list)
    named_models = len(top3_sets)

    summary = {
        "total_citations": total_citations,
        "buckets": {b: buckets_total[b] for b in BUCKET_ORDER},
        "shares": {b: pct(buckets_total[b], total_citations) for b in BUCKET_ORDER},
        "official_share": pct(buckets_total["public"], total_citations),
        "media_share": pct(buckets_total["media"], total_citations),
        "commercial_share": pct(buckets_total["community"] + buckets_total["platform"] + buckets_total["own"], total_citations),
        "community_share": pct(buckets_total["community"], total_citations),
        "platform_share": pct(buckets_total["platform"], total_citations),
        "own_share": pct(buckets_total["own"], total_citations),
        "other_share": pct(buckets_total["other"], total_citations),
        "naver_share": pct(naver_n, total_citations),
        "naver_citations": naver_n,
        "top_domain": dom_counter.most_common(1)[0][0] if dom_counter else None,
        "top_domain_share": pct(dom_counter.most_common(1)[0][1], total_citations) if dom_counter else 0,
        "distinct_domains": len(dom_counter),
        "answered_models": answered,
        "named_models": named_models,
        "agreement_jaccard": jac,
        "consensus_entity": consensus[0],
        "consensus_models": consensus[1],
        "consensus_share": pct(consensus[1], named_models) if named_models else 0,
        "consensus_list": consensus_list,
        "distinct_top1": len(top1_counter),
    }
    q = r.get("question") or {}
    return {
        "slug": slug,
        "text": q.get("text") or slug,
        "intent": q.get("intent"),
        "category_key": cat_key,
        "region_slug": region_slug,
        "scope": scope,
        "week_start": r.get("week_start"),
        "methodology_version": r.get("methodology_version"),
        "genrank_url": f"https://www.genrank.com/ko-kr/q/{slug}",
        "summary": summary,
        "cross": cross_of(responses),
        "responses": responses,
        "entities": r.get("entities") or [],
    }


def dom_counter_for_resp(cits):
    c = Counter(x["domain"] for x in cits)
    return c.most_common(1)[0] if c else None


def cross_of(responses):
    """교차 오염(단일 출처 동시 점령) 탐지.

    같은 질문에서 서로 다른 AI 2곳 이상의 답변 인용 목록에 똑같은 ‘상업·블로그’
    (커뮤니티·블로그·SNS / 상업·중개 플랫폼 / 자사 공식 홈페이지) 도메인이 동시에 들어간
    (질문, 도메인) 쌍을 cases 로, 공공·공식·언론 등 비상업 도메인이 함께 인용된 경우는
    shared_good 으로 나눈다. top_domain_share 는 한 질문에서 최다 도메인이 차지한 점유율(독점률).
    """
    dom_count = Counter()
    dom_models = defaultdict(dict)
    dom_bucket = {}
    for r in responses:
        if r.get("status") != "ok":
            continue
        for c in r.get("citations") or []:
            d = c["domain"]
            dom_count[d] += 1
            dom_bucket.setdefault(d, c.get("bucket"))
            dom_models[d][r["id"]] = r["ko"]
    total = sum(dom_count.values())
    cases, shared_good = [], []
    for d, cnt in dom_count.items():
        if len(dom_models[d]) < 2:
            continue
        item = {"domain": d, "bucket": dom_bucket.get(d), "n_models": len(dom_models[d]),
                "models": sorted(dom_models[d].values()), "count": cnt, "share": pct(cnt, total)}
        (cases if dom_bucket.get(d) in COMMERCIAL_BUCKETS else shared_good).append(item)
    cases.sort(key=lambda x: (-x["n_models"], -x["share"], -x["count"]))
    shared_good.sort(key=lambda x: (-x["n_models"], -x["count"]))
    top_dom, top_cnt = (dom_count.most_common(1)[0] if dom_count else (None, 0))
    return {
        "cases": cases,
        "n_cases": len(cases),
        "n_models_sum": sum(c["n_models"] for c in cases),
        "shared_good": shared_good[:4],
        "n_shared_good": len(shared_good),
        "top_domain": top_dom,
        "top_domain_bucket": dom_bucket.get(top_dom),
        "top_domain_count": top_cnt,
        "top_domain_share": pct(top_cnt, total) if total else 0,
        "top_domain_models": sorted(dom_models[top_dom].values()) if top_dom else [],
        "total_citations": total,
    }


def summarize_cross(all_questions):
    """전체 질문의 cross 결과 → 홈 화면 ‘교차 오염 탐지기’ 요약."""
    n_citations = 0
    affected = 0
    cases_total = 0
    triple = 0
    shared_good_total = 0
    dom_stats = {}
    all_cases = []
    top_shares = []
    monopoly = {"threshold": 20, "questions": 0, "max": None}
    for slug, q in all_questions.items():
        cr = q["cross"]
        n_citations += cr["total_citations"]
        if cr["n_cases"]:
            affected += 1
        cases_total += cr["n_cases"]
        triple += sum(1 for c in cr["cases"] if c["n_models"] >= 3)
        shared_good_total += cr.get("n_shared_good", 0)
        for c in cr["cases"]:
            d = dom_stats.setdefault(c["domain"], {"domain": c["domain"], "bucket": c["bucket"], "cases": 0,
                                                    "max_models": 0, "citations": 0, "models": set(), "questions": []})
            d["cases"] += 1
            d["max_models"] = max(d["max_models"], c["n_models"])
            d["citations"] += c["count"]
            d["models"].update(c["models"])
            d["questions"].append(slug)
            all_cases.append({
                "slug": slug, "text": q["text"], "category_key": q["category_key"], "scope": q["scope"],
                "domain": c["domain"], "bucket": c["bucket"], "n_models": c["n_models"], "models": c["models"],
                "count": c["count"], "share": c["share"], "total_citations": cr["total_citations"],
                "official_share": q["summary"]["official_share"],
                "commercial_share": q["summary"]["commercial_share"],
                "is_top_domain": c["domain"] == cr["top_domain"],
            })
        share = cr["top_domain_share"]
        top_shares.append(share)
        if cr["top_domain"] and share >= monopoly["threshold"]:
            monopoly["questions"] += 1
        if cr["top_domain"] and (monopoly["max"] is None or share > monopoly["max"]["share"]):
            monopoly["max"] = {"slug": slug, "text": q["text"], "domain": cr["top_domain"],
                               "bucket": cr["top_domain_bucket"], "share": share,
                               "count": cr["top_domain_count"], "total_citations": cr["total_citations"],
                               "models": cr["top_domain_models"]}
    nq = len(all_questions)
    top_domains = []
    for d in sorted(dom_stats.values(), key=lambda x: (-x["cases"], -x["max_models"], -x["citations"])):
        top_domains.append({"domain": d["domain"], "bucket": d["bucket"], "cases": d["cases"],
                            "max_models": d["max_models"], "citations": d["citations"],
                            "models": sorted(d["models"]), "example_slug": d["questions"][0]})
    # 경고 카드: 여러 AI가 동시에 인용(모델 수) → 점유율 → 인용 수. 도메인·질문이 겹치지 않게 6장.
    ranked = sorted(all_cases, key=lambda x: (-x["n_models"], -x["share"], -x["count"]))
    highlights, seen_dom, seen_q = [], set(), set()
    for h in ranked:
        if h["domain"] in seen_dom or h["slug"] in seen_q:
            continue
        highlights.append(h)
        seen_dom.add(h["domain"])
        seen_q.add(h["slug"])
        if len(highlights) >= 6:
            break
    return {
        "n_questions": nq,
        "n_citations": n_citations,
        "n_cases": cases_total,
        "n_questions_affected": affected,
        "affected_share": pct(affected, nq),
        "triple_cases": triple,
        "shared_good_cases": shared_good_total,
        "n_domains": len(dom_stats),
        "top_domains": top_domains[:10],
        "highlights": highlights,
        "monopoly": {
            "threshold": monopoly["threshold"],
            "questions": monopoly["questions"],
            "share": pct(monopoly["questions"], nq),
            "avg_share": round(sum(top_shares) / nq, 1) if nq else 0,
            "max": monopoly["max"],
        },
    }


def _norm_name(s):
    return re.sub(r"\s+", "", str(s or "")).lower()


def find_rank(name, ranking):
    """AI 지명 이름과 GenRank 카테고리 순위표(상위 20)의 브랜드명을 공백 무시·포함 관계로 맞춘다."""
    n = _norm_name(name)
    if not n:
        return None
    for r in ranking:
        rn = _norm_name(r.get("name"))
        if rn and (rn == n or rn in n or n in rn):
            return r
    return None


def summarize_timeline(categories, all_questions):
    """10주 순위 이력(GenRank /categories/{key}/history)과 인용 출처 감별을 교차 검증."""
    weeks = sorted({w for c in categories.values() for w, _ in (c.get("history_weeks") or [])})
    cat_rows = []
    total_changes = 0
    for key, c in categories.items():
        wk = [w for w, _ in (c.get("history_weeks") or [])]
        top = c.get("history_top") or []
        series = []
        for i in range(len(wk)):
            r1 = None
            for e in top:
                ranks = e.get("ranks") or []
                if i < len(ranks) and ranks[i] == 1:
                    r1 = e["name"]
                    break
            series.append(r1)
        changes = sum(1 for i in range(1, len(series))
                      if series[i] and series[i - 1] and series[i] != series[i - 1])
        total_changes += changes
        cur = top[0] if top else None
        cur_series = (cur.get("ranks") if cur else []) or []
        best = sum(1 for x in cur_series if x == 1)
        cat_rows.append({
            "key": key, "name": c["name"], "n_weeks": len(wk), "weeks": wk,
            "series": series, "changes": changes,
            "distinct_rank1": len(set(x for x in series if x)),
            "current_rank1": cur["name"] if cur else None,
            "current_rank1_ranks": cur_series,
            "current_rank1_first": cur_series[0] if cur_series else None,
            "current_rank1_weeks_at_1": best,
            "top": [{"name": e["name"], "ranks": e.get("ranks") or []} for e in top[:5]],
            "official_share": c["summary"]["official_share"],
            "commercial_share": c["summary"]["commercial_share"],
        })
    # AI 1순위 추천 ↔ GenRank 카테고리 순위(상위 20) 대조
    total_top1 = matched = matched_top3 = matched_rank1 = 0
    zero_cases = []
    for slug, q in all_questions.items():
        cat = categories.get(q["category_key"]) or {}
        ranking = cat.get("ranking") or []
        top1_counter = Counter()
        named = 0
        for r in q["responses"]:
            if r.get("status") != "ok":
                continue
            t = r.get("top3") or []
            if not t:
                continue
            named += 1
            total_top1 += 1
            top1_counter[t[0]] += 1
            rk = find_rank(t[0], ranking)
            if rk:
                matched += 1
                if rk.get("rank", 99) <= 3:
                    matched_top3 += 1
                if rk.get("rank") == 1:
                    matched_rank1 += 1
        if q["summary"]["official_share"] == 0 and top1_counter:
            name, n = top1_counter.most_common(1)[0]
            rk = find_rank(name, ranking)
            zero_cases.append({
                "slug": slug, "text": q["text"], "category_key": q["category_key"],
                "category_name": cat.get("name"), "top1": name, "n_models": n, "named_models": named,
                "total_citations": q["summary"]["total_citations"],
                "genrank_rank": rk.get("rank") if rk else None,
                "genrank_delta": rk.get("delta") if rk else None,
                "genrank_score": rk.get("score") if rk else None,
                "genrank_url": rk.get("genrank_url") if rk else None,
            })
    zero_cases.sort(key=lambda x: (-x["n_models"], x["genrank_rank"] is None, -x["total_citations"]))
    return {
        "weeks": weeks,
        "n_weeks": len(weeks),
        "from_week": weeks[0] if weeks else None,
        "to_week": weeks[-1] if weeks else None,
        "n_categories": len(cat_rows),
        "total_rank1_changes": total_changes,
        "categories": cat_rows,
        "top1": {"total": total_top1, "matched": matched, "matched_share": pct(matched, total_top1),
                 "matched_top3": matched_top3, "matched_rank1": matched_rank1, "ranking_depth": 20},
        "zero_public_cases": zero_cases[:6],
        "zero_public_total": sum(1 for q in all_questions.values() if q["summary"]["official_share"] == 0),
    }


def cited_domain_index(all_questions):
    """브라우저 ‘복붙 즉시 감별기’가 붙여넣은 도메인을 GenRank 스냅샷과 대조할 수 있게 한 경량 색인."""
    m = {}
    for q in all_questions.values():
        for r in q["responses"]:
            if r.get("status") != "ok":
                continue
            for c in r.get("citations") or []:
                d = m.setdefault(c["domain"], {"bucket": c.get("bucket"), "questions": set(),
                                                  "models": set(), "citations": 0})
                d["questions"].add(q["slug"])
                d["models"].add(r["id"])
                d["citations"] += 1
    return {k: {"bucket": v["bucket"], "questions": len(v["questions"]),
                "models": len(v["models"]), "citations": v["citations"]} for k, v in m.items()}


def aggregate_questions(qmap):
    b = Counter()
    n = 0
    naver = 0
    for q in qmap.values():
        for k, v in q["summary"]["buckets"].items():
            b[k] += v
        n += q["summary"]["total_citations"]
        naver += q["summary"].get("naver_citations", 0)
    return {"total_citations": n, "buckets": {k: b[k] for k in BUCKET_ORDER},
            "shares": {k: pct(b[k], n) for k in BUCKET_ORDER},
            "official_share": pct(b["public"], n),
            "commercial_share": pct(b["community"] + b["platform"] + b["own"], n),
            "media_share": pct(b["media"], n),
            "naver_share": pct(naver, n), "naver_citations": naver,
            "n_questions": len(qmap)}


def main():
    snap = json.load(open(os.path.join(ROOT, "data", "snapshot.json"), encoding="utf-8"))
    cls = json.load(open(os.path.join(ROOT, "data", "classification.json"), encoding="utf-8"))
    cmap = cls["domains"]
    models = snap["models"]
    meta = snap["snapshot"]

    model_info = []
    for m in models:
        ko = MODEL_KO.get(m["model_id"], (m["name"], ""))
        model_info.append({
            "id": m["model_id"], "short": MODEL_SHORT.get(m["model_id"]),
            "name": m["name"], "ko": ko[0], "provider": m["provider"],
            "weight": m["weight"], "weight_pct": round(m["weight"] * 100), "web_search": m.get("web_search"),
        })

    categories = {}
    all_questions = {}
    by_model_total = defaultdict(Counter)
    by_model_n = Counter()
    for key, cat in snap["categories"].items():
        cmeta = snap["categories_meta"].get(key, {})
        qres = {}
        for slug, r in (cat.get("question_results") or {}).items():
            aq = analyze_question(slug, r, key, None, "national", models, cmap)
            qres[slug] = aq
            all_questions[slug] = aq
            for resp in aq["responses"]:
                for b, c in resp["bucket_counts"].items():
                    by_model_total[resp["short"]][b] += c
                    by_model_n[resp["short"]] += c
        rankings_raw = (cat.get("rankings") or {}).get("rankings") or []
        ranking = []
        for x in rankings_raw[:20]:
            prev = x.get("previous_rank")
            delta = (prev - x["rank"]) if isinstance(prev, int) else None
            ranking.append({"rank": x["rank"], "name": x["name"], "slug": x["slug"], "score": x.get("score"),
                            "previous_rank": prev, "delta": delta,
                            "genrank_url": "https://www.genrank.com/ko-kr/e/" + str(x["slug"])})
        hist = cat.get("history") or {}
        weeks = [w.get("week_start") for w in (hist.get("weeks") or [])]
        # /history 응답의 points는 최상위 배열이고 entity_id로 엔티티와 이어진다 (주별 순위 → 엔티티 순위표)
        pts_by_entity = defaultdict(dict)
        for p in (hist.get("points") or []):
            if p.get("week_start") and p.get("rank") is not None:
                pts_by_entity[p.get("entity_id")][p.get("week_start")] = p.get("rank")
        hist_top = []
        for e in (hist.get("entities") or [])[:10]:
            pts = pts_by_entity.get(e.get("id"), {})
            hist_top.append({"name": e["name"], "slug": e["slug"], "current_rank": e.get("current_rank"),
                             "ranks": [pts.get(w) for w in weeks]})
        hist_weeks_mv = [(w.get("week_start"), w.get("methodology_version")) for w in (hist.get("weeks") or [])]
        mat = cat.get("matrix") or {}
        surfaces = [{"id": s["model_id"], "short": MODEL_SHORT.get(s["model_id"]), "name": s["name"],
                     "ko": MODEL_KO.get(s["model_id"], (s["name"], ""))[0], "weight_pct": round((s.get("weight") or 0))}
                    for s in (mat.get("surfaces") or [])]
        matrix_rows = []
        for row in (mat.get("rows") or [])[:15]:
            matrix_rows.append({"name": row["name"], "slug": row["slug"], "rank": row.get("rank"),
                                "total": row.get("total"),
                                "cells": [{"mentions": c.get("mentions"), "trials": c.get("trials")} for c in row.get("cells") or []]})
        cit = cat.get("citations") or {}
        dom_rows = []
        bucket_volume = Counter()
        for d in (cit.get("domains") or [])[:30]:
            dom = (d.get("domain") or "").lower()
            cl = cmap.get(dom, {})
            b = cl.get("bucket", "other")
            bucket_volume[b] += d.get("responses") or 0
            dom_rows.append({"domain": dom, "bucket": b, "responses": d.get("responses"),
                             "questions": d.get("questions"), "models": d.get("models"),
                             "genrank_type": d.get("type"),
                             "urls": [{"url": u.get("url"), "title": u.get("title"), "responses": u.get("responses")} for u in (d.get("urls") or [])[:2]]})
        # GenRank citations의 by_model 기반 모델별 buckets
        per_model_bucket = defaultdict(Counter)
        for d in (cit.get("domains") or []):
            dom = (d.get("domain") or "").lower()
            b = cmap.get(dom, {}).get("bucket", "other")
            for bm in d.get("by_model") or []:
                per_model_bucket[bm["model_id"]][b] += bm.get("responses") or 0
        cit_model_rows = []
        for s in surfaces:
            cc = per_model_bucket.get(s["id"], Counter())
            tot = sum(cc.values())
            cit_model_rows.append({"id": s["id"], "short": s["short"], "ko": s["ko"], "total": tot,
                                   "official_pct": pct(cc["public"], tot), "community_pct": pct(cc["community"], tot),
                                   "platform_pct": pct(cc["platform"], tot), "own_pct": pct(cc["own"], tot)})
        # 질문 목록 (전체 문항 + 대표 질문 페이지 링크)
        qlist = []
        for q in (cat.get("questions") or {}).get("questions") or []:
            if q.get("status") != "active":
                continue
            qlist.append({"slug": q["slug"], "text": q["text"], "intent": q.get("intent"),
                          "score": (q.get("rank") or {}).get("score"), "weeks_measured": q.get("weeks_measured"),
                          "genrank_url": f"https://www.genrank.com/ko-kr/q/{q['slug']}",
                          "has_page": q["slug"] in qres})
        agg = aggregate_questions(qres)
        categories[key] = {
            "key": key,
            "name": cmeta.get("name_ko") or (cat.get("rankings") or {}).get("category", {}).get("name_ko") or key,
            "name_en": cmeta.get("name_en"),
            "parent_key": cmeta.get("parent_key"),
            "genrank_url": f"https://www.genrank.com/ko-kr/c/{key}",
            "summary": agg,
            "ranking_week": (cat.get("rankings") or {}).get("week_start"),
            "ranking_previous_week": (cat.get("rankings") or {}).get("previous_week"),
            "ranking_total": (cat.get("rankings") or {}).get("total"),
            "ranking": ranking,
            "history_weeks": hist_weeks_mv,
            "history_top": hist_top,
            "matrix_surfaces": surfaces,
            "matrix_rows": matrix_rows,
            "citations_week": cit.get("week_start"),
            "citations_answers": cit.get("answers") or [],
            "citations_types": cit.get("types") or [],
            "domains": dom_rows,
            "domain_bucket_volume": {b: bucket_volume[b] for b in BUCKET_ORDER},
            "domain_bucket_share": {b: pct(bucket_volume[b], sum(bucket_volume.values())) for b in BUCKET_ORDER},
            "cit_model_rows": cit_model_rows,
            "questions_all": qlist,
            "question_slugs": list(qres.keys()),
        }

    # 지역
    regions = {}
    for rslug, reg in snap.get("regional", {}).items():
        label, label_full, label_long = REGION_LABELS.get(rslug, (rslug, rslug, rslug))
        rq = {}
        for slug, r in (reg.get("question_results") or {}).items():
            ck = (r.get("question") or {}).get("categories") or [slug.split("--")[0]]
            ck = ck[0] if ck else slug.split("--")[0]
            aq = analyze_question(slug, r, ck, rslug, "regional", models, cmap)
            rq[slug] = aq
            all_questions[slug] = aq
            for resp in aq["responses"]:
                for b, c in resp["bucket_counts"].items():
                    by_model_total[resp["short"]][b] += c
                    by_model_n[resp["short"]] += c
        cat_map = {}
        for key in snap["categories"].keys():
            found = None
            for slug, aq in rq.items():
                if aq["category_key"] == key:
                    found = aq
                    break
            cat_map[key] = {"slug": found["slug"], "text": found["text"], "available": bool(found)} if found else {"slug": None, "text": None, "available": False}
        regions[rslug] = {"slug": rslug, "label": label, "label_full": label_full, "label_long": label_long,
                          "id": (snap.get("regions", {}).get(rslug) or {}).get("id"),
                          "categories": cat_map, "question_slugs": list(rq.keys()),
                          "summary": aggregate_questions(rq)}

    # 전체 집계
    nat = {s: q for s, q in all_questions.items() if q["scope"] == "national"}
    reg_all = {s: q for s, q in all_questions.items() if q["scope"] == "regional"}
    overall_buckets = Counter()
    overall_n = 0
    naver_n = 0
    dom_all = Counter()
    zero_public = []
    for q in all_questions.values():
        for k, v in q["summary"]["buckets"].items():
            overall_buckets[k] += v
        overall_n += q["summary"]["total_citations"]
        if q["summary"]["official_share"] == 0:
            zero_public.append(q["slug"])
        for resp in q["responses"]:
            for c in resp["citations"]:
                dom_all[c["domain"]] += 1
                if naver_related(c["domain"]):
                    naver_n += 1
    overall = {
        "n_questions": len(all_questions),
        "n_national": len(nat),
        "n_regional": len(reg_all),
        "n_categories": len(categories),
        "n_regions": len(regions),
        "n_responses": sum(1 for q in all_questions.values() for r in q["responses"] if r["status"] == "ok"),
        "n_empty_responses": sum(1 for q in all_questions.values() for r in q["responses"] if r["status"] != "ok"),
        "total_citations": overall_n,
        "buckets": {b: overall_buckets[b] for b in BUCKET_ORDER},
        "shares": {b: pct(overall_buckets[b], overall_n) for b in BUCKET_ORDER},
        "official_share": pct(overall_buckets["public"], overall_n),
        "media_share": pct(overall_buckets["media"], overall_n),
        "commercial_share": pct(overall_buckets["community"] + overall_buckets["platform"] + overall_buckets["own"], overall_n),
        "naver_share": pct(naver_n, overall_n),
        "naver_citations": naver_n,
        "distinct_domains": len(dom_all),
        "zero_public_questions": len(zero_public),
        "zero_public_slugs": zero_public,
        "top_domains": [{"domain": d, "citations": n, "bucket": cmap.get(d, {}).get("bucket", "other")} for d, n in dom_all.most_common(15)],
        "by_model": {},
        "national": aggregate_questions(nat),
        "regional": aggregate_questions(reg_all),
    }
    for m in model_info:
        cc = by_model_total.get(m["short"], Counter())
        nn = by_model_n.get(m["short"], 0)
        overall["by_model"][m["short"]] = {
            "id": m["id"], "ko": m["ko"], "name": m["name"], "provider": m["provider"], "weight_pct": m["weight_pct"],
            "n": nn, "buckets": {b: cc[b] for b in BUCKET_ORDER},
            "shares": {b: pct(cc[b], nn) for b in BUCKET_ORDER},
            "official_share": pct(cc["public"], nn), "media_share": pct(cc["media"], nn),
            "community_share": pct(cc["community"], nn), "platform_share": pct(cc["platform"], nn),
            "own_share": pct(cc["own"], nn), "commercial_share": pct(cc["community"] + cc["platform"] + cc["own"], nn),
        }

    # 자동 도출 발견 (표시용 문구는 build 단계에서 사용)
    cats_by_official = sorted(categories.items(), key=lambda kv: kv[1]["summary"]["official_share"])
    cats_by_community = sorted(categories.items(), key=lambda kv: -(kv[1]["summary"]["shares"]["community"]))
    findings = {
        "overall_official_share": overall["official_share"],
        "overall_commercial_share": overall["commercial_share"],
        "overall_naver_share": overall["naver_share"],
        "zero_public_ratio": pct(len(zero_public), len(all_questions)),
        "lowest_official_cats": [{"key": k, "name": v["name"], "official_share": v["summary"]["official_share"]} for k, v in cats_by_official[:3]],
        "highest_official_cats": [{"key": k, "name": v["name"], "official_share": v["summary"]["official_share"], "media_share": v["summary"]["media_share"]} for k, v in cats_by_official[-3:][::-1]],
        "most_community_cats": [{"key": k, "name": v["name"], "community_share": v["summary"]["shares"]["community"]} for k, v in cats_by_community[:3]],
        "national_vs_regional": {"national_official": overall["national"]["official_share"], "regional_official": overall["regional"]["official_share"]},
    }

    site_meta = {
        "site_url": SITE_URL,
        "source": "GenRank.com",
        "source_url": "https://www.genrank.com",
        "api_base": meta["api_base"],
        "collected_at": meta["collected_at"],
        "week_start": meta["measurement_week_start"],
        "week_previous": meta.get("measurement_week_previous"),
        "methodology_version": meta["methodology_version"],
        "attribution": "출처: GenRank.com",
        "disclaimer": "AI 추천 결과는 품질·판매 순위가 아닙니다",
        "bucket_order": BUCKET_ORDER,
        "bucket_labels": BUCKET_LABELS,
        "bucket_short": BUCKET_SHORT,
        "models": model_info,
        "counts": meta.get("counts"),
    }

    out = {"meta": site_meta, "overall": overall, "findings": findings, "categories": categories,
           "regions": regions, "questions": all_questions,
           "cross": summarize_cross(all_questions),
           "timeline": summarize_timeline(categories, all_questions),
           "cited_domains": cited_domain_index(all_questions)}
    out_path = os.path.join(ROOT, "data", "site-data.json")
    json.dump(out, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    # 사람이 읽는 요약
    json.dump({"meta": site_meta, "overall": overall, "findings": findings}, open(os.path.join(ROOT, "data", "summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("site-data.json:", os.path.getsize(out_path), "bytes")
    print("overall:", overall["total_citations"], "citations |", overall["shares"])
    print("naver share:", overall["naver_share"], "| zero-public q:", overall["zero_public_questions"], "/", overall["n_questions"])
    print("cross: cases", out["cross"]["n_cases"], "| affected q", out["cross"]["n_questions_affected"], "/", out["cross"]["n_questions"],
          "| monopoly q", out["cross"]["monopoly"]["questions"], "| highlights", len(out["cross"]["highlights"]))
    print("timeline: weeks", out["timeline"]["n_weeks"], out["timeline"]["from_week"], "~", out["timeline"]["to_week"],
          "| top1 matched", out["timeline"]["top1"]["matched"], "/", out["timeline"]["top1"]["total"],
          "| zero-public cases", len(out["timeline"]["zero_public_cases"]))
    print("findings:", json.dumps(findings, ensure_ascii=False))


if __name__ == "__main__":
    main()
