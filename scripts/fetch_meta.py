import json, time, sys
sys.path.insert(0, "scripts")
from fetch_common import get
out = {}
paths = {
 "runs_national": "/runs?language=ko&weeks=8",
 "runs_regional": "/runs?language=ko&scope=regional&weeks=8",
 "regions": "/regions?language=ko",
 "models": "/models?language=ko",
 "methodology": "/methodology?language=ko",
 "sources": "/sources?language=ko&limit=100",
}
for name, p in paths.items():
    d, h = get(p)
    out[name] = d
    print(name, "ok" if "error" not in d else "ERR", h.get("X-Quota-Remaining"))
    time.sleep(2.6)
json.dump(out, open("data/_raw_meta.json","w"), ensure_ascii=False)
reg = out["regions"]["regions"]
for r in reg:
    if any(k in r["name_ko"] for k in ["천안","아산","청주","서울","충북","충남"]):
        leaves = [l for l in r["leaves"] if l.get("published")]
        print("REGION", r["id"], r["slug"], r["level"], r["name_ko"], "leaves:", len(r["leaves"]), "published:", len(leaves))
        print("   ", [(l["key"], l["weeks_measured"]) for l in r["leaves"]])
print("models:", [(m["model_id"], m["name"], m["provider"], m["weight"], m.get("web_search")) for m in out["models"]["models"]])
print("runs national:", [(x["week_start"], x["status"], x["questions_completed"]) for x in out["runs_national"]["runs"]])
print("runs regional:", [(x["week_start"], x["status"], x["questions_completed"]) for x in out["runs_regional"]["runs"]])
print("methodology:", json.dumps(out["methodology"].get("current"), ensure_ascii=False))
print("sources week:", out["sources"].get("week_start"), "n types", len(out["sources"].get("types",[])), "n surfaces", len(out["sources"].get("surfaces",[])))
