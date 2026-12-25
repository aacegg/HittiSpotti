# yh6: tyylien nimet, yhtyeiden jäsenet ja suomalaisten kotipaikat (Wikidata)
import importlib.util, json, collections, re, sys, time, urllib.request, urllib.parse
from pathlib import Path
s = importlib.util.spec_from_file_location("y", Path(__file__).parent / "yh6-artistit.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
def sparql(q):
    for y in range(4):
        try:
            r = urllib.request.Request("https://query.wikidata.org/sparql", data=urllib.parse.urlencode({"query": q, "format": "json"}).encode(),
                headers={"User-Agent": "music-quiz-data/1.0", "Accept": "application/sparql-results+json"})
            with urllib.request.urlopen(r, timeout=70) as f: d = json.load(f)
            time.sleep(1); return [{k: v["value"].replace("http://www.wikidata.org/entity/", "") for k, v in b.items()} for b in d["results"]["bindings"]]
        except Exception as e: print("virhe", str(e)[:80]); time.sleep(6 * (y + 1))
    return []
W = m.wikidata(); A = m.artistit()
era = lambda x, n: [x[i:i + n] for i in range(0, len(x), n)]
arv = lambda x: " ".join("wd:" + q for q in x)
g = sorted({q for _, x in W.values() for q in x.get("P136", []) if q[0] == "Q"})
o = {}
for b in era(g, 300):
    for r in sparql("SELECT ?i ?l WHERE { VALUES ?i { %s } ?i rdfs:label ?l FILTER(LANG(?l) IN ('en','mul')) }" % arv(b)): o[r["i"]] = r["l"]
(m.V / "genret.json").write_text(json.dumps(o, ensure_ascii=False)); print("tyylit", len(o))
y = [q for n, (q, x) in W.items() if "Q5" not in x.get("P31", [])]
j = collections.defaultdict(list)
for b in era(y, 150):
    for r in sparql("SELECT DISTINCT ?b ?m ?g ?l WHERE { VALUES ?b { %s } { ?m wdt:P463 ?b } UNION { ?b wdt:P527 ?m } ?m wdt:P21 ?g . OPTIONAL { ?m wdt:P106 ?l . FILTER(?l IN (wd:Q177220, wd:Q488205, wd:Q2252262)) } }" % arv(b)):
        j[r["b"]].append([r["m"], r["g"], r.get("l")])
(m.V / "jasenet.json").write_text(json.dumps(j)); print("jäsenet", len(j))
p = sorted({q for n, (q0, x) in W.items() if A.get(n, "??")[1] == "fi" for q in x.get("P740", []) + x.get("P19", []) + x.get("P551", []) if q[0] == "Q"})
o = {}
# paikka itse ja kaupunki, jonka osa se on (Kallio -> Helsinki)
for b in era(p, 150):
    for r in sparql("SELECT ?i ?l ?c WHERE { VALUES ?i { %s } { ?i rdfs:label ?l FILTER(LANG(?l) = 'fi') BIND(0 AS ?c) } UNION { ?i wdt:P131 ?k . ?k wdt:P31 wd:Q856076 ; rdfs:label ?l FILTER(LANG(?l) = 'fi') BIND(1 AS ?c) } }" % arv(b)):
        if r["i"] not in o or r["c"] == "1": o[r["i"]] = re.sub(r"[^a-z]+", "-", m.nrm(r["l"]))
(m.V / "paikat.json").write_text(json.dumps(o, ensure_ascii=False)); print("paikat", len(o), list(o.values())[:40])
