import os, json, urllib.request, urllib.error
key = os.environ["GENRANK_API_KEY"]
base = "https://www.genrank.com/api/v2"
for path in ["/runs?language=ko", "/categories?language=ko&limit=5", "/regions?language=ko"]:
    req = urllib.request.Request(base + path, headers={"Authorization": "Bearer " + key, "User-Agent": "genrank-factcheck-prototype/0.1"})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            body = r.read()
            print("PATH", path, "STATUS", r.status)
            for h in ["X-RateLimit-Limit","X-RateLimit-Remaining","X-RateLimit-Reset","X-Quota-Limit","X-Quota-Remaining","X-Quota-Month-Limit","X-Quota-Month-Remaining","Retry-After","X-GenRank-Stale","Content-Type","ETag"]:
                if h in r.headers: print("  ", h, "=", r.headers[h])
            data = json.loads(body)
            print("  keys:", list(data.keys()))
            print("  meta:", json.dumps(data.get("meta"), ensure_ascii=False)[:400])
            if "runs" in data: print("  runs:", json.dumps(data["runs"][:3], ensure_ascii=False)[:1500])
            if "regions" in data: print("  regions count:", len(data["regions"]), "sample:", json.dumps(data["regions"][:2], ensure_ascii=False)[:800])
            if "categories" in data: print("  cats count:", data.get("total"), "sample:", json.dumps(data["categories"][:2], ensure_ascii=False)[:800])
    except urllib.error.HTTPError as e:
        print("PATH", path, "HTTPERR", e.code, e.read()[:500])
