"""Rumien nimien tuplat, karaoket, instrumentaalit ja medleyt pois biisilistoilta -> valimuisti/yh4/muut.json (yh4-siivous.py yhdistää)."""
import importlib.util, json, pickle, re, sys
from collections import Counter, defaultdict
from pathlib import Path
J = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(J))
import biisisaannot as B
from nimet import nrm
sp = importlib.util.spec_from_file_location("n", J / "kerays/yh4-nimet.py"); Y = importlib.util.module_from_spec(sp); sp.loader.exec_module(Y)
L, K = pickle.load(open(J / "valimuisti/yh4/lista.pkl", "rb"))
U = pickle.load(open(J / "valimuisti/yh4/ryhmat.pkl", "rb"))
OSUMAT = {k: {n: o for n, p, o in d["r"]} for k, d in U.items()}
MEDLEY = re.compile(r"^(medley|sikermä|potpourri)\s*[:/]|\bmedley\b.+|.+\bmedley\b|\bsikermä\b.*[:/]|\w+sikermä\b|^stadion sikermä", re.I)
KAR = re.compile(r"karaokeversio|\(karaoke|leijonakaraoke|\boff vocal|\(instrumentals?\b|[- ]instrumentaali\)|\binstrumental\)|\(backing track", re.I)
RIKKI = re.compile(r"\w\?\w|\?\w\?")
pois, tagi, lisaa, syy = defaultdict(set), defaultdict(dict), defaultdict(dict), Counter(); esim = defaultdict(list)
kys = defaultdict(list)
for q in K: kys[q["l"]].append(q)
def kelpaako(q, vanha, uusi):
    o = OSUMAT.get(q["id"], {}).get(vanha)
    f = B.RAKENNE.get(q["id"])
    if f and q["id"] in ("r8-biisi-viisi-sanaa", "r8-biisi-toisto"): return bool(f(B.Biisi(uusi)))
    if not o: return True
    p = re.sub("[’‘`´ʼ]", "'", uusi.lower()); w = set(B.SANA.findall(p))
    return any(x in w or x[0] == "~" and x[1:] in p for x, _ in o)
def puolet(lid, i, n, on):
    """"Scream / Childhood" pois, mutta Childhood omaksi vastauksekseen niihin kysymyksiin, joiden sana on siinä."""
    if " / " not in n or MEDLEY.search(n) and ":" not in n: return
    for osa in re.sub(r"^[^/:]*(?i:sikermä|medley)\s*:", "", n).split(" / "):
        osa = Y.siisti(osa.strip(), True, False)
        if not B.kunnossa(osa) or nrm(osa) in on: continue
        w = set(B.SANA.findall(re.sub("[’‘`´ʼ]", "'", osa.lower())))
        for q in kys[lid]:
            o = OSUMAT.get(q["id"], {}).get(n)
            if o and any(x in w for x, _ in o):
                x = lisaa[lid].setdefault(nrm(osa), {"n": osa, "sijalle": i, "t": []})
                x["sijalle"] = min(x["sijalle"], i); x["t"] = sorted({*x["t"], *(g[0] for g in q["e"].get("t", []))})
for lid, l in L.items():
    if not Y.BIISILISTA.match(lid): continue
    on = {nrm(r["nimi"]): r for r in l}
    for i, r in enumerate(l):
        n, u = r["nimi"], Y.siisti(r["nimi"], True, False)
        s = "medley" if MEDLEY.search(n) else "karaoke/instr" if KAR.search(n) else "rikki" if RIKKI.search(n) else None
        if not s and nrm(u) != nrm(n) and nrm(u) in on and on[nrm(u)] is not r:
            t = on[nrm(u)]
            # Tunnetumpi asu jätetään: nimisääntö siistii sen ja tee_peli yhdistää, jolloin suosio säilyy.
            if r["pop"] <= t["pop"] * 1.0001 or not all(kelpaako(q, n, u) for q in kys[lid]): s = "tupla"
        if not s and nrm(u) != nrm(n):
            huonot = [q for q in kys[lid] if all(any(t in r["tagit"] for t in g) for g in q["e"].get("t", [])) and not kelpaako(q, n, u)]
            if huonot:
                puolet(lid, i, n, on); tg = {g[0] for q in huonot for g in q["e"].get("t", [])}
                if tg: tagi[lid][n] = sorted({*tagi[lid].get(n, []), *tg}); syy["tagi"] += 1; esim["tagi"].append((r["pop"], n, u, tg)); continue
                s = "sana katoaa"
        if s: puolet(lid, i, n, on)
        if s: pois[lid].add(n); syy[s] += 1; esim[s].append((len(l) and l.index(r) if len(l) < 3000 else 9999, n, u, lid))
ulos = {"lisaa": {}, "pois": {k: sorted(v) for k, v in pois.items()}, "tagi_pois": tagi}
for lid, x in lisaa.items():
    pp = {nrm(n) for n in pois[lid]}
    ulos["lisaa"][lid] = [{k: v for k, v in y.items() if v or k != "t"} for a, y in x.items() if a not in pp]
(J / "valimuisti/yh4/muut.json").write_text(json.dumps(ulos, ensure_ascii=False))
print(syy, "lisätään puolikkaita", sum(map(len, ulos["lisaa"].values())))
print(" | ".join(f"{y['n'][:26]} {lid} {y.get('t', '')}" for lid, x in ulos["lisaa"].items() for y in x[:4])[:5000])
import random; random.seed(3)
for s, x in esim.items():
    n = sorted({a[1]: a for a in x}.values(), key=lambda a: a[0] if s != "tagi" else -a[0])
    print("##", s, len(n), " | ".join(f"{a[1][:50]}{' => ' + a[2][:26] if s not in ('medley', 'rikki') else ''}{a[3] if s == 'tagi' else ''}" for a in n[:22] + random.sample(n, min(18, len(n)))))
