import os, json, urllib.request, urllib.error, time, sys
KEY = os.environ["GENRANK_API_KEY"]
BASE = "https://www.genrank.com/api/v2"
HDRS = {"Authorization": "Bearer " + KEY, "User-Agent": "genrank-factcheck-prototype/0.1"}
def get(path, retries=2):
    for attempt in range(retries+1):
        req = urllib.request.Request(BASE + path, headers=HDRS)
        try:
            with urllib.request.urlopen(req, timeout=45) as r:
                data = json.loads(r.read())
                return data, {k: r.headers.get(k) for k in ["X-RateLimit-Limit","X-RateLimit-Remaining","X-Quota-Remaining","X-Quota-Month-Remaining","ETag"]}
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8","replace")
            print("HTTP", e.code, path, body[:300]); sys.stdout.flush()
            if e.code in (429, 503) and attempt < retries:
                ra = int(e.headers.get("Retry-After") or 20); time.sleep(min(ra+1, 70)); continue
            return {"error": body, "status": e.code}, {}
        except Exception as e:
            print("ERR", path, repr(e)); sys.stdout.flush()
            if attempt < retries: time.sleep(5); continue
            return {"error": repr(e), "status": 0}, {}
