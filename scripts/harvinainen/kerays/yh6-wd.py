# yh6: Wikidata-tiedot yf1–yf3:n artisteille -> valimuisti/yh6/wd.json
import importlib.util, json, time, urllib.request, urllib.parse, sys
from pathlib import Path
s = importlib.util.spec_from_file_location("y", Path(__file__).parent / "yh6-artistit.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
V = m.V
def sparql(q):
    for y in range(5):
        try:
            r = urllib.request.Request("https://query.wikidata.org/sparql", data=urllib.parse.urlencode({"query": q, "format": "json"}).encode(),
                headers={"User-Agent": "music-quiz-data/1.0", "Accept": "application/sparql-results+json"})
            with urllib.request.urlopen(r, timeout=70) as f: d = json.load(f)
            time.sleep(1); return [{k: v["value"] for k, v in b.items()} for b in d["results"]["bindings"]]
        except Exception as e:
            print("virhe", str(e)[:80], flush=True); time.sleep(6 * (y + 1))
    return None
def era(x, n): return [x[i:i + n] for i in range(0, len(x), n)]
A = m.artistit()
import re
A = {**A, **{re.sub(r" (FI|SE|UK|US|XX|DE|CA|AU|NO)$", "", n): v for n, v in A.items()}}
L = lambda x: json.loads((V / x).read_text()) if (V / x).exists() else {}
nimet = L("nimet.json")   # nimi -> [qid]
KIELET = ("mul", "en", "fi")
for b in era([n for n in A if n not in nimet], 60):
    v = " ".join(json.dumps(n, ensure_ascii=False) + "@" + k for n in b for k in KIELET)
    r = sparql("SELECT DISTINCT ?l ?i WHERE { VALUES ?l { %s } ?i rdfs:label ?l . }" % v)
    if r is None: continue
    for n in b: nimet[n] = []
    for x in r:
        q = x["i"].rsplit("/", 1)[1]
        if q.startswith("Q") and q not in nimet.setdefault(x["l"], []): nimet[x["l"]].append(q)
    (V / "nimet.json").write_text(json.dumps(nimet, ensure_ascii=False))
print("nimet", len(nimet), sum(1 for x in nimet.values() if x), flush=True)
# vanhojen keruiden tunnisteet
for f in ("wd-suomalaiset", "wd-ulkomaiset"):
    for x in json.loads((m.T / f"data/{f}.json").read_text()):
        for n in [x["n"], *x.get("a", [])]:
            if n in A and x["q"] not in nimet.setdefault(n, []): nimet[n].append(x["q"])
wd = L("wd.json")
(V / "nimet2.json").write_text(json.dumps(nimet, ensure_ascii=False))
import re
B = lambda n: re.sub(r" (FI|SE|UK|US|XX|DE|CA|AU|NO)$", "", n)
tunnettu = {x["q"] for f in ("wd-suomalaiset", "wd-ulkomaiset") for x in json.loads((m.T / f"data/{f}.json").read_text())}
Q, nahty = [], set(wd)
def ota(q):
    if q not in nahty: nahty.add(q); Q.append(q)
for n in A:
    for q in nimet.get(n, []):
        if q in tunnettu: ota(q)
for n in sorted(A, key=lambda n: len(nimet.get(n, []))):
    if len(nimet.get(n, [])) <= 40:
        for q in nimet.get(n, []): ota(q)
print("kohteita", len(Q), flush=True)
P = "P31 P21 P569 P570 P27 P495 P571 P576 P136 P106 P740 P19 P527 P2031 P2032 P1303 P463 P551 P3373".split()
for b in era(Q, 150):
    v = " ".join("wd:" + q for q in b)
    r = sparql("SELECT ?i ?p ?v WHERE { VALUES ?i { %s } VALUES ?p { %s } ?i ?p ?v . }" % (v, " ".join("wdt:" + p for p in P)))
    a = sparql("SELECT ?i ?a ?s WHERE { VALUES ?i { %s } { ?i skos:altLabel ?a FILTER(LANG(?a) IN ('fi','en','mul')) } UNION { ?i wikibase:sitelinks ?s } }" % v)
    if r is None or a is None: continue
    for q in b: wd[q] = {"al": [], "s": 0}
    for x in r:
        wd[x["i"].rsplit("/", 1)[1]].setdefault(x["p"].rsplit("/", 1)[1], []).append(x["v"].replace("http://www.wikidata.org/entity/", ""))
    for x in a:
        e = wd[x["i"].rsplit("/", 1)[1]]
        if "a" in x: e["al"].append(x["a"])
        if "s" in x: e["s"] = int(x["s"])
    (V / "wd.json").write_text(json.dumps(wd, ensure_ascii=False))
print("valmis", len(wd), flush=True)
