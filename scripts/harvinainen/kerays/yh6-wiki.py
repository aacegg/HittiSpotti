# yh6: suomalaisten artistien en.wikipedia-sivut (kotipaikka, toimintavuodet) -> valimuisti/yh6/wiki.json
import json, pickle, time, urllib.request, urllib.parse, sys
from pathlib import Path
V = Path(__file__).resolve().parents[1] / "valimuisti/yh6"
F = pickle.load(open(V / "F.pkl", "rb"))
UA = {"User-Agent": "music-quiz-data/1.0"}
Q = {f["wd"]: f["n"] for f in F.values() if f["wd"] and f["suomi"]}
def sparql(q):
    r = urllib.request.Request("https://query.wikidata.org/sparql", data=urllib.parse.urlencode({"query": q, "format": "json"}).encode(), headers=UA)
    return json.load(urllib.request.urlopen(r, timeout=60))["results"]["bindings"]
ots = {}; q = list(Q)
for i in range(0, len(q), 300):
    for b in sparql("SELECT ?i ?t WHERE { VALUES ?i { %s } ?a schema:about ?i ; schema:isPartOf <https://en.wikipedia.org/> ; schema:name ?t }" % " ".join("wd:" + x for x in q[i:i + 300])):
        ots[b["i"]["value"].rsplit("/", 1)[1]] = b["t"]["value"]
    time.sleep(1)
print("sivuja", len(ots), flush=True)
p = V / "wiki.json"; w = json.loads(p.read_text()) if p.exists() else {}
j = [x for x in ots if x not in w]
# sivu kerrallaan raakatekstinä
virheita = 0
for i, x in enumerate(j):
    u = "https://en.wikipedia.org/w/index.php?" + urllib.parse.urlencode({"title": ots[x], "action": "raw"})
    try: w[x] = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30).read().decode()[:9000]; virheita = 0
    except Exception as e:
        virheita += 1; print("virhe", str(e)[:60], flush=True); time.sleep(20)
        if virheita > 4: break
    if i % 10 == 0: p.write_text(json.dumps(w, ensure_ascii=False))
    time.sleep(1.3)
p.write_text(json.dumps(w, ensure_ascii=False))
print("valmis", len(w), flush=True)
