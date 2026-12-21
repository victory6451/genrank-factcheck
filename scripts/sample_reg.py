import json, sys
sys.path.insert(0, "scripts")
from fetch_common import get
regs = json.load(open("data/_raw_meta.json"))["regions"]["regions"]
che = [r for r in regs if r["slug"]=="cheonan"][0]
d,h = get(f"/categories/services-health-dental/questions?language=ko&region_id={che['id']}")
print("status", h.get("X-Quota-Remaining"), "total", d.get("total"), "keys", list(d.keys()))
print(json.dumps(d.get("questions",[])[:3], ensure_ascii=False)[:1500])
if d.get("questions"):
    slug = d["questions"][0]["slug"]
    r2,h2 = get(f"/questions/{slug}/results?language=ko")
    print("qres size", len(json.dumps(r2)), "quota", h2.get("X-Quota-Remaining"))
    json.dump(r2, open("data/_sample_regq.json","w"), ensure_ascii=False)
    print(r2.get("question"))
    for resp in r2.get("responses",[]):
        print(" ", resp["model_id"], resp["status"], "len", len(resp.get("response_text") or ""), "ents", len(resp.get("entities") or []), "cits", len(resp.get("citations") or []))
        print("    ", (resp.get("response_text") or "")[:200].replace("\n"," "))
        for c in (resp.get("citations") or [])[:4]: print("      ", c["domain"], c["type"], c["url"][:90])
