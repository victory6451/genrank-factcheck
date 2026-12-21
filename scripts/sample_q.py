import json, time, sys
sys.path.insert(0, "scripts")
from fetch_common import get
d,h = get("/questions/health-dental-best-wisdom-tooth/results?language=ko")
print("size", len(json.dumps(d)), "quota", h.get("X-Quota-Remaining"))
json.dump(d, open("data/_sample_q.json","w"), ensure_ascii=False)
print(d.keys()); print(d["question"])
print("models", [(m["model_id"], m["name"], m["provider"], m["weight"], m["collection"]) for m in d["models"]])
for r in d["responses"]:
    print("RESP", r["model_id"], "status", r["status"], "len", len(r.get("response_text") or ""), "entities", len(r.get("entities") or []), "citations", len(r.get("citations") or []), "route", r.get("route"))
    print("   text:", (r.get("response_text") or "")[:300].replace("\n"," "))
    for c in (r.get("citations") or [])[:5]: print("   cite:", c)
print("cells_4w keys", d["cells_4w"].keys() if "cells_4w" in d else None)
print(json.dumps(d.get("cells_4w",{}).get("cells",[])[:3], ensure_ascii=False)[:500])
