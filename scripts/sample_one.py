import json, time, sys
sys.path.insert(0, "scripts")
from fetch_common import get
key = "services-health-dental"
out = {}
paths = {
 "rankings": f"/categories/{key}/rankings?language=ko&limit=50",
 "history": f"/categories/{key}/history?language=ko&weeks=12&top=10",
 "matrix": f"/categories/{key}/matrix?language=ko&limit=15",
 "citations": f"/categories/{key}/citations?language=ko&limit=20&urls=3",
 "questions": f"/categories/{key}/questions?language=ko&limit=50",
}
for n,p in paths.items():
    d,h = get(p); out[n]=d
    print(n, "bytes", len(json.dumps(d)), "quota", h.get("X-Quota-Remaining"))
    time.sleep(2.6)
json.dump(out, open("data/_sample_dental.json","w"), ensure_ascii=False)
print("== rankings keys", out["rankings"].keys(), "total", out["rankings"].get("total"), "week", out["rankings"]["meta"].get("week_start"))
print(json.dumps(out["rankings"]["rankings"][:3], ensure_ascii=False)[:800])
print("== history keys", out["history"].keys())
print(json.dumps({k: out["history"][k] for k in out["history"] if k not in ("entities",)}, ensure_ascii=False)[:900])
print(json.dumps(out["history"]["entities"][0], ensure_ascii=False)[:500])
print("== matrix", json.dumps(out["matrix"]["surfaces"], ensure_ascii=False)[:500])
print(json.dumps(out["matrix"]["rows"][0], ensure_ascii=False)[:600])
print("== citations keys", out["citations"].keys(), "week", out["citations"].get("week_start"))
print("answers:", json.dumps(out["citations"].get("answers"), ensure_ascii=False)[:600])
print("types:", json.dumps(out["citations"].get("types"), ensure_ascii=False)[:1200])
print(json.dumps(out["citations"]["domains"][:3], ensure_ascii=False)[:1500])
print("== questions total", out["questions"].get("total"), "keys", out["questions"].keys())
print(json.dumps(out["questions"]["questions"][:2], ensure_ascii=False)[:1500])
