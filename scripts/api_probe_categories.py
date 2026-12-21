import os, json, urllib.request, time
key = os.environ["GENRANK_API_KEY"]
base = "https://www.genrank.com/api/v2"
def get(path):
    req = urllib.request.Request(base + path, headers={"Authorization": "Bearer " + key, "User-Agent": "genrank-factcheck-prototype/0.1"})
    with urllib.request.urlopen(req, timeout=45) as r:
        return json.loads(r.read()), dict(r.headers)
data, hdr = get("/categories?language=ko&limit=1000")
json.dump(data, open("data/_raw_categories.json","w"), ensure_ascii=False)
print("total", data["total"], "len", len(data["categories"]))
for c in data["categories"]:
    if c["level"] <= 2:
        print("  "*(c["level"]-1) + f'[{c["level"]}] {c["key"]} :: {c["name_ko"]} (q={c["questions"]}, rq={c["regional_questions"]}, brands={c["brands"]}, parent={c["parent_key"]})')
