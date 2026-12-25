"""Ryhmittelee nimestä näkyvien kysymysten vastaukset sen sanan mukaan, joka toi biisin kysymykseen.
Ajo: python3 kerays/yh4-ryhmat.py -> valimuisti/yh4/ryhmat.pkl ja ryhmat.txt"""
import sys, re, pickle, importlib.util, time
from collections import Counter, defaultdict
from pathlib import Path
J = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(J))
import biisisaannot as B
from nimet import nrm
t0 = time.time()
argv, sys.argv = sys.argv, ["x"]
sp = importlib.util.spec_from_file_location("yf5", J / "kerays/yf5-tulkinnat.py"); Y = importlib.util.module_from_spec(sp); sp.loader.exec_module(Y)
sys.argv = argv
LISTAT, K = B.lataa(J / "valimuisti/peli2")
biisit, tun = B.kokoa(LISTAT, nrm, {q["l"] for q in K})
print("ladattu", round(time.time() - t0))
S = dict(Y.saannot(sorted((J / "kerays").glob("yf5-saannot*.txt"))))
MUISTI = {}
def biisi(r):
    b = MUISTI.get(r["nimi"])
    if b is None:
        x = biisit.get(nrm(r["nimi"])) or {"maat": {}, "kielet": {}, "listat": set()}
        b = MUISTI[r["nimi"]] = B.Biisi(r["nimi"], "fi" in x["maat"], "ulk" in x["maat"], tun, tuple(x["kielet"]) if len(x["kielet"]) == 1 else (), min(x["maat"], key=x["maat"].get) if x["maat"] else "", x["listat"])
    return b
ulos = {}
for q in K:
    kid = q["id"]
    if kid not in B.SANASAANNOT and kid not in S: continue
    if not re.match(r"nimet-|r8-biisi|s8-biisi|paikat-biisi", kid): continue
    g = q["e"].get("t", [])
    rivit = [r for r in LISTAT[q["l"]] if all(any(t in r["tagit"] for t in x) for x in g)]
    plus, miinus, lauseet = Y.saanto(S.get(kid, ""))
    p, f, e, m = (Y.yhdista(x) for x in (plus[""], plus["fi"], plus["en"], miinus)); lista = plus.get("lista", set())
    tark = {x for x in (Y.siisti(o.strip()) for o in S.get(kid, "").split(",")) if x and re.fullmatch(r"[a-z0-9åäöß]+", x)}
    R = B.SANASAANNOT.get(kid)
    ym, bm = {}, {}
    def yf(w, fi):
        k = (w, fi)
        if k not in ym:
            ym[k] = bool((p.match(w) or w in lista) and not m.match(w) or w in tark or (f if fi else e).match(w))
        return ym[k]
    out = []
    for r in rivit:
        b = biisi(r); osat = set()
        if R:
            for w, k in b.sanat:
                if (w, k) not in bm: bm[w, k] = bool((R["kaikki"] and R["kaikki"].match(w)) or (R.get(k) and R[k].match(w)))
                if bm[w, k]: osat.add((w, k))
            for k in b.kielet:
                if k in R["lause"] and (x := R["lause"][k].search(b.p)): osat.add(("~" + x[0].strip(), k))
        if not osat or True:
            fi = b.fi and not b.ulk
            for w, k in b.sanat:
                for v in re.split(r"[^a-z0-9åäöß]+", Y.siisti(w)):
                    if v and yf(v, fi): osat.add((w, k))
            if lauseet and not osat:
                j = " " + " ".join(Y.sanat(r["nimi"])) + " "
                for x, s in lauseet:
                    if not x and (s in j if isinstance(s, str) else s.search(b.p.replace("'", ""))): osat.add(("~" + (s.strip() if isinstance(s, str) else "re"), b.kielet[0] if b.kielet else "?"))
        out.append((r["nimi"], r["pop"], osat))
    ulos[kid] = {"k": q["k"], "l": q["l"], "t": [x[0] for x in g], "r": out}
pickle.dump(ulos, open(J / "valimuisti/yh4/ryhmat.pkl", "wb"))
print("valmis", round(time.time() - t0), len(ulos))
for kid, d in ulos.items():
    n0 = sum(not o for *_, o in d["r"])
    print(kid, len(d["r"]), "ei osumaa", n0, "sanoja", len({w for *_, o in d["r"] for w, k in o}))
