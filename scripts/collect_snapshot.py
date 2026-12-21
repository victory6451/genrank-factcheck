#!/usr/bin/env python3
"""GenRank.com API v2 → data/snapshot.json 수집 스크립트.

- API 키는 환경변수 GENRANK_API_KEY 로만 읽는다 (vault named secret). 출력/저장하지 않는다.
- 호출 간 2.5초 간격(분당 24건 이하)을 지킨다.
- 받은 응답은 data/raw/ 에 캐시되고, 재실행 시 캐시된 응답은 다시 호출하지 않는다.
- --max-calls N 으로 한 번에 호출 수를 제한할 수 있다 (재개 가능).

사용:
  python3 scripts/collect_snapshot.py --max-calls 85          # 수집(재개 가능)
  python3 scripts/collect_snapshot.py --assemble-only        # 캐시에서 snapshot.json 재조립
  python3 scripts/collect_snapshot.py --force assemble       # assemble 까지 강제
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
os.makedirs(RAW, exist_ok=True)

BASE = "https://www.genrank.com/api/v2"
USER_AGENT = "genrank-factcheck-prototype/0.1 (educational factcheck prototype)"
PACING_SECONDS = 2.5  # 24 requests / minute

# 소비자가 광고·근거를 가장 헷갈려 하는 고관여 12개 카테고리
CATEGORIES = [
    "services-health-dental",
    "services-health-dermatology",
    "services-health-orthopedics",
    "services-health-oriental",
    "services-legal-personal-injury",
    "services-legal-realestate",
    "services-professional-labor",
    "services-financial-insurance",
    "services-financial-loans",
    "services-education-math",
    "services-education-english",
    "services-realestate-agents",
]

# 천안·아산·청주·서울(강남구·종로구)
REGIONS = ["cheonan", "asan", "cheongju", "seoul-gangnam", "seoul-jongno"]

NATIONAL_QUESTIONS_PER_CATEGORY = 3

STATE_PATH = os.path.join(RAW, "_state.json")
KST = timezone(timedelta(hours=9))


def load_state():
    if os.path.exists(STATE_PATH):
        return json.load(open(STATE_PATH, encoding="utf-8"))
    return {"last_call_ts": 0.0, "calls_total": 0, "last_quota": None, "last_rate": None}


def save_state(st):
    json.dump(st, open(STATE_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


class Client:
    def __init__(self, max_calls=10 ** 6):
        self.key = os.environ["GENRANK_API_KEY"]  # vault secret, never printed
        self.state = load_state()
        self.calls_this_run = 0
        self.max_calls = max_calls
        self.exhausted = False

    def wait_turn(self):
        if self.exhausted:
            return False
        if self.calls_this_run >= self.max_calls:
            self.exhausted = True
            return False
        delta = time.time() - float(self.state.get("last_call_ts", 0))
        if delta < PACING_SECONDS:
            time.sleep(PACING_SECONDS - delta)
        return True

    def fetch(self, name, path, retries=3):
        """Returns parsed JSON (or {'_error':...}) and caches it in data/raw/{name}.json"""
        fp = os.path.join(RAW, name + ".json")
        if os.path.exists(fp):
            try:
                return json.load(open(fp, encoding="utf-8"))
            except Exception:
                pass
        for attempt in range(retries + 1):
            if not self.wait_turn():
                return {"_deferred": True}
            req = urllib.request.Request(BASE + path, headers={
                "Authorization": "Bearer " + self.key,
                "User-Agent": USER_AGENT,
                "Accept": "application/json",
            })
            self.state["last_call_ts"] = time.time()
            self.state["calls_total"] = int(self.state.get("calls_total", 0)) + 1
            self.calls_this_run += 1
            try:
                with urllib.request.urlopen(req, timeout=45) as r:
                    body = r.read()
                    self.state["last_quota"] = r.headers.get("X-Quota-Remaining")
                    self.state["last_rate"] = {
                        "limit": r.headers.get("X-RateLimit-Limit"),
                        "remaining": r.headers.get("X-RateLimit-Remaining"),
                        "quota_limit": r.headers.get("X-Quota-Limit"),
                        "quota_month_limit": r.headers.get("X-Quota-Month-Limit"),
                    }
                    save_state(self.state)
                    data = json.loads(body)
                    json.dump(data, open(fp, "w", encoding="utf-8"), ensure_ascii=False)
                    return data
            except urllib.error.HTTPError as e:
                body = e.read().decode("utf-8", "replace")
                save_state(self.state)
                if e.code in (429, 503) and attempt < retries:
                    wait = int(e.headers.get("Retry-After") or 20)
                    time.sleep(min(wait + 1, 70))
                    continue
                if e.code == 404:
                    err = {"_error": 404, "body": body[:400]}
                    json.dump(err, open(fp, "w", encoding="utf-8"), ensure_ascii=False)
                    return err
                print(f"  [HTTP {e.code}] {name}: {body[:160]}")
                if attempt < retries:
                    time.sleep(5 + attempt * 5)
                    continue
                return {"_error": e.code, "body": body[:400], "_deferred": True}
            except Exception as e:  # network hiccup
                save_state(self.state)
                print(f"  [ERR] {name}: {e!r}")
                if attempt < retries:
                    time.sleep(4)
                    continue
                return {"_error": "network", "_detail": repr(e), "_deferred": True}
        return {"_deferred": True}

    def deferred(self):
        return self.exhausted


def pick_questions(qlist, n):
    """대표 질문 n개: 활성 문항 중 순위 점수(rank.score) 높은 순, intent 다양성 우선."""
    qs = [q for q in qlist if q.get("status") == "active"]
    def score(q):
        return ((q.get("rank") or {}).get("score") or 0, q.get("weeks_measured") or 0)
    qs.sort(key=score, reverse=True)
    picked, intents = [], set()
    for q in qs:
        if len(picked) >= n:
            break
        if q.get("intent") not in intents:
            picked.append(q); intents.add(q.get("intent"))
    for q in qs:
        if len(picked) >= n:
            break
        if q not in picked:
            picked.append(q)
    return picked[:n]


def trim_question_result(d):
    """질문 결과에서 화면·분석에 필요한 부분만 남긴다 (cells_4w 제외)."""
    if not isinstance(d, dict) or "_error" in d or "_deferred" in d:
        return d
    keep = {}
    for k in ["question", "week_start", "methodology_version", "models", "responses", "entities"]:
        if k in d:
            keep[k] = d[k]
    return keep


def clean_region(r):
    return {k: r.get(k) for k in ["id", "slug", "level", "parent_id", "name_ko", "name_en"]}


def assemble(client=None):
    meta = json.load(open(os.path.join(RAW, "meta.json"), encoding="utf-8"))
    cats_all = json.load(open(os.path.join(RAW, "categories_all.json"), encoding="utf-8"))
    regions_all = meta["regions"]["regions"]
    by_slug = {r["slug"]: r for r in regions_all}
    cat_by_key = {c["key"]: c for c in cats_all["categories"]}

    snap = {
        "snapshot": {
            "source": "GenRank.com",
            "source_url": "https://www.genrank.com",
            "api_base": BASE,
            "collected_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "attribution": "출처: GenRank.com",
            "disclaimer": "AI 추천 결과는 품질·판매 순위가 아닙니다",
            "measurement_week_start": None,
            "methodology_version": None,
            "language": "ko",
            "scope_note": "한국어 지수(주간). 국가 지수와 지역 지수는 각각 주 1회 측정되며, 한 주는 일요일 00:00 KST에 시작한다.",
        },
        "models": meta["models"].get("models", []),
        "models_retired": meta["models"].get("retired", []),
        "methodology": {
            "current": meta["methodology"].get("current"),
            "next": meta["methodology"].get("next"),
            "url": "https://www.genrank.com/methodology",
        },
        "runs_national": meta["runs_national"].get("runs", []),
        "runs_regional": meta["runs_regional"].get("runs", []),
        "index_sources": meta["sources"],
        "regions_all": [{k: r.get(k) for k in ["id", "slug", "level", "parent_id", "name_ko", "name_en"]} for r in regions_all],
        "regions": {},
        "categories_meta": {},
        "categories": {},
        "regional": {},
    }
    for slug in REGIONS:
        r = by_slug.get(slug)
        if r:
            snap["regions"][slug] = clean_region(r)
    for key in CATEGORIES:
        c = cat_by_key.get(key)
        if c:
            snap["categories_meta"][key] = {k: c.get(k) for k in ["key", "name_ko", "name_en", "level", "parent_key", "questions", "regional_questions", "brands"]}

    qres_cache = {}
    for key in CATEGORIES:
        cat = {"rankings": None, "history": None, "matrix": None, "citations": None, "questions": None, "question_results": {}}
        for part in ["rankings", "history", "matrix", "citations", "questions"]:
            fp = os.path.join(RAW, f"cat_{key}_{part}.json")
            if os.path.exists(fp):
                cat[part] = json.load(open(fp, encoding="utf-8"))
        qlist = (cat.get("questions") or {}).get("questions") or []
        for q in pick_questions(qlist, NATIONAL_QUESTIONS_PER_CATEGORY):
            slug = q["slug"]
            fp = os.path.join(RAW, f"q_{slug}.json")
            if os.path.exists(fp):
                cat["question_results"][slug] = trim_question_result(json.load(open(fp, encoding="utf-8")))
                qres_cache[slug] = cat["question_results"][slug]
        snap["categories"][key] = cat

    for rslug in REGIONS:
        entry = {"questions": {}, "question_results": {}}
        for key in CATEGORIES:
            fp = os.path.join(RAW, f"regq_{rslug}__{key}.json")
            if os.path.exists(fp):
                d = json.load(open(fp, encoding="utf-8"))
                entry["questions"][key] = d
                for q in (d.get("questions") or []):
                    slug = q["slug"]
                    fp2 = os.path.join(RAW, f"q_{slug}.json")
                    if os.path.exists(fp2):
                        entry["question_results"][slug] = trim_question_result(json.load(open(fp2, encoding="utf-8")))
        snap["regional"][rslug] = entry

    # 측정 주 · 방법론: 최신 국가 run 기준
    nruns = [r for r in snap["runs_national"] if r.get("status") == "completed"]
    if nruns:
        snap["snapshot"]["measurement_week_start"] = nruns[0]["week_start"]
        prev = [r for r in snap["runs_national"] if r["week_start"] < nruns[0]["week_start"] and r.get("status") == "completed"]
        snap["snapshot"]["measurement_week_previous"] = prev[0]["week_start"] if prev else None
    # 카테고리 응답의 방법론 버전 사용
    for key in CATEGORIES:
        r = snap["categories"][key].get("rankings")
        if isinstance(r, dict) and r.get("methodology_version"):
            snap["snapshot"]["methodology_version"] = r["methodology_version"]
            break
    if not snap["snapshot"]["methodology_version"]:
        snap["snapshot"]["methodology_version"] = (meta["methodology"].get("current") or {}).get("version")

    # 통계
    n_qres = 0
    for key in CATEGORIES:
        n_qres += len(snap["categories"][key]["question_results"])
    for rslug in REGIONS:
        n_qres += len(snap["regional"][rslug]["question_results"])
    snap["snapshot"]["counts"] = {
        "categories": len(snap["categories"]),
        "category_rankings": sum(1 for k in CATEGORIES if snap["categories"][k].get("rankings")),
        "national_questions": sum(len(snap["categories"][k]["question_results"]) for k in CATEGORIES),
        "regions": len([r for r in REGIONS if snap["regional"].get(r, {}).get("question_results")]),
        "regional_questions": sum(len(snap["regional"][r]["question_results"]) for r in REGIONS),
        "question_results_total": n_qres,
        "api_calls_total": json.load(open(STATE_PATH, encoding="utf-8")).get("calls_total") if os.path.exists(STATE_PATH) else None,
    }
    out = os.path.join(ROOT, "data", "snapshot.json")
    json.dump(snap, open(out, "w", encoding="utf-8"), ensure_ascii=False)
    print("assembled:", out, os.path.getsize(out), "bytes", snap["snapshot"]["counts"])
    return snap


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-calls", type=int, default=10 ** 6)
    ap.add_argument("--assemble-only", action="store_true")
    ap.add_argument("--phase", default="all", help="meta|cats|nq|regq|all")
    args = ap.parse_args()

    if args.assemble_only:
        assemble(); return

    c = Client(args.max_calls)

    # ---------- meta ----------
    def phase_meta():
        if not os.path.exists(os.path.join(RAW, "meta.json")):
            m = {
                "runs_national": c.fetch("runs_national", "/runs?language=ko&weeks=8"),
                "runs_regional": c.fetch("runs_regional", "/runs?language=ko&scope=regional&weeks=8"),
                "regions": c.fetch("regions", "/regions?language=ko"),
                "models": c.fetch("models", "/models?language=ko"),
                "methodology": c.fetch("methodology", "/methodology?language=ko"),
                "sources": c.fetch("sources", "/sources?language=ko&limit=100"),
            }
            if not any(v.get("_deferred") for v in m.values()):
                json.dump(m, open(os.path.join(RAW, "meta.json"), "w", encoding="utf-8"), ensure_ascii=False)
        c.fetch("categories_all", "/categories?language=ko&limit=1000")

    phase_meta()
    if args.phase in ("meta",):
        assemble(c); return
    if c.deferred():
        assemble(c); return

    # ---------- categories ----------
    for key in CATEGORIES:
        paths = {
            "rankings": f"/categories/{key}/rankings?language=ko&limit=50",
            "history": f"/categories/{key}/history?language=ko&weeks=12&top=10",
            "matrix": f"/categories/{key}/matrix?language=ko&limit=15",
            "citations": f"/categories/{key}/citations?language=ko&limit=30&urls=3",
            "questions": f"/categories/{key}/questions?language=ko&limit=100",
        }
        for part, p in paths.items():
            if os.path.exists(os.path.join(RAW, f"cat_{key}_{part}.json")):
                continue
            print(f"cat {key} {part} ...")
            d = c.fetch(f"cat_{key}_{part}", p)
            if d.get("_deferred"):
                break
        if c.deferred():
            break
    if args.phase in ("cats",):
        assemble(c); return

    # ---------- national question results ----------
    for key in CATEGORIES:
        fp = os.path.join(RAW, f"cat_{key}_questions.json")
        if not os.path.exists(fp):
            continue
        qlist = json.load(open(fp, encoding="utf-8")).get("questions", [])
        for q in pick_questions(qlist, NATIONAL_QUESTIONS_PER_CATEGORY):
            slug = q["slug"]
            if os.path.exists(os.path.join(RAW, f"q_{slug}.json")):
                continue
            print(f"q {slug} ...")
            d = c.fetch(f"q_{slug}", f"/questions/{slug}/results?language=ko")
            if d.get("_deferred"):
                break
        if c.deferred():
            break
    if args.phase in ("nq",):
        assemble(c); return

    # ---------- regional question lists ----------
    regions_meta = json.load(open(os.path.join(RAW, "meta.json"), encoding="utf-8"))["regions"]["regions"]
    by_slug = {r["slug"]: r for r in regions_meta}
    for rslug in REGIONS:
        rid = by_slug[rslug]["id"]
        for key in CATEGORIES:
            if os.path.exists(os.path.join(RAW, f"regq_{rslug}__{key}.json")):
                continue
            print(f"regq {rslug} {key} ...")
            d = c.fetch(f"regq_{rslug}__{key}", f"/categories/{key}/questions?language=ko&region_id={rid}")
            if d.get("_deferred"):
                break
        if c.deferred():
            break
    if args.phase in ("regq",):
        assemble(c); return

    # ---------- regional question results ----------
    for rslug in REGIONS:
        for key in CATEGORIES:
            fp = os.path.join(RAW, f"regq_{rslug}__{key}.json")
            if not os.path.exists(fp):
                continue
            d = json.load(open(fp, encoding="utf-8"))
            for q in (d.get("questions") or []):
                slug = q["slug"]
                if os.path.exists(os.path.join(RAW, f"q_{slug}.json")):
                    continue
                print(f"q {slug} ...")
                r = c.fetch(f"q_{slug}", f"/questions/{slug}/results?language=ko")
                if r.get("_deferred"):
                    break
            if c.deferred():
                break
        if c.deferred():
            break

    print("calls_this_run:", c.calls_this_run, "deferred:", c.deferred())
    assemble(c)


if __name__ == "__main__":
    main()
