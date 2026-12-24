"""t2-tyylibiisit: biisikysymykset tyylin, maan, kielen ja vuosikymmenen mukaan.

    python3 scripts/harvinainen/kerays/t2-tyylibiisit.py

Lukee t2-tyylibiisit.txt:n (tunnetuin ensin) ja kirjoittaa data/korjaukset/t2-tyylibiisit.json:
    @kysymys-id
    + Biisi|toinen asu; Biisi; ...   oikeita vastauksia tuttuusjärjestyksessä: puuttuva lisätään
                                     tagien kanssa, liian kaukana oleva nostetaan
    ~ Biisi|toinen asu; ...          vain alias tai tagi, sijaa ei muuteta
    - Biisi; Biisi                   väärä vastaus: pois (tagiton lista) tai kysymyksen tagit pois
    ? Uusi kysymysteksti
Suosio annetaan rakennuksen omalla raaka-asteikolla (kerays + aiemmat korjaukset).
"""
import json, glob, os, re, sys
from pathlib import Path
from collections import defaultdict
HAK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HAK))
from nimet import nrm
P = HAK / "valimuisti/peli2"
OMA = "t2-tyylibiisit.json"
the = lambda s: re.sub(r"^the ", "", s)
Q = json.load(open(P / "kysymykset.json"))["kysymykset"]
QI = {q["id"]: q for q in Q}

def kopio(l):
    v, al, tark = {}, {}, {}
    for f in sorted(glob.glob(f"{P}/{l}/*.json")) if (P / l).is_dir() else [P / f"{l}.json"]:
        for r in json.load(open(f)):
            v[r[1]] = r
            o = al.get(r[0])
            if o is None or r[3] > o[3]: al[r[0]] = r
            if r[0] == the(nrm(r[2])) and (r[0] not in tark or r[3] > tark[r[0]][3]): tark[r[0]] = r
    return sorted(v.values(), key=lambda r: -r[3]), al, tark

lohkot, nyt = [], None
for rivi in open(Path(__file__).with_suffix(".txt")):
    rivi = rivi.strip()
    if not rivi or rivi[0] == "#": continue
    if rivi[0] == "@": nyt = {"id": rivi[1:].strip(), "+": [], "~": [], "-": [], "?": None}; lohkot.append(nyt)
    elif rivi[0] == "?": nyt["?"] = rivi[1:].strip()
    else:
        nyt[rivi[0]] += [[y.strip() for y in x.split("|") if y.strip()] for x in rivi[1:].split(";") if x.strip()]
listat = {QI[b["id"]]["l"] for b in lohkot}
RAW = {l: {} for l in listat}
for f in sorted(glob.glob(str(HAK / "data/kerays/*.json"))):
    for l, rv in (json.load(open(f)).get("listat") or {}).items():
        if l in RAW:
            for r in rv: RAW[l].setdefault(nrm(r["n"]), r.get("s"))
for f in sorted(glob.glob(str(HAK / "data/korjaukset/*.json"))):
    if os.path.basename(f) == OMA or os.path.basename(f).startswith("t"): continue
    d = json.load(open(f))
    for l in RAW:
        for x in d.get("lisaa", {}).get(l, []):
            RAW[l].setdefault(nrm(x["n"]), x.get("s"))
        for n, s in d.get("suosio", {}).get(l, {}).items(): RAW[l][nrm(n)] = s
ulos = {k: defaultdict(dict) for k in ("lisaa", "alias", "suosio", "tagi_pois")}
pois, teksti = defaultdict(set), {}
KO, SK, TARK = {}, {}, []
for l in listat:
    k, al, tark = kopio(l); KO[l] = (k, al, tark)
    v = [(r[3], float(RAW[l][nrm(r[2])])) for r in k[:1500] if RAW[l].get(nrm(r[2])) is not None]
    sama = (not v) or sum(abs(a - b) <= .01 * max(a, b) for a, b in v) > .9 * len(v)
    rw, last = {}, None
    for r in k:
        x = r[3] if sama else RAW[l].get(nrm(r[2]))
        x = float(x) if x is not None else None
        if x is None or (last is not None and x > last): x = last if last is not None else 1e6
        last = x; rw.setdefault(nrm(r[2]), x)
    SK[l] = rw; TARK.append((l, sama, len(k)))

def tayttaa(r, e):
    t = r[4].split(); n = the(nrm(r[2]))
    return all(any(x in t for x in g) for g in e.get("t", [])) and (not e.get("a") or n.startswith(e["a"]))
def osuma(l, nimi):
    n = nrm(nimi); k, al, _ = KO[l]
    r = al.get(the(n)) or al.get(n)
    return r
n_uusi = n_tagi = n_nosto = n_pois = 0
huom = []
for b in lohkot:
    q = QI[b["id"]]; l, e = q["l"], q["e"]
    if b["?"]: teksti[q["id"]] = b["?"]
    tagit = [g[0] for g in e.get("t", [])]
    lisat = []
    for t in tagit:
        m = re.match(r"(suomi|ulko)-(\d{4})$", t)
        if m: lisat += [m[1], f"v-{m[2]}"]
    if l == "perinne-biisit-ulk": lisat += ["ulk"]
    nahty = set(); b["+"] = [x for x in b["+"] if not (nrm(x[0]) in nahty or nahty.add(nrm(x[0])))]
    ristiin = {nrm(x[0]) for x in b["-"]} & {nrm(x[0]) for x in b["+"]}    # epävarma: ei kosketa
    if ristiin and '-v' in sys.argv: huom.append(f"{b['id']}: ristiin {sorted(ristiin)}")
    b["-"] = [x for x in b["-"] if nrm(x[0]) not in ristiin]; b["+"] = [x for x in b["+"] if nrm(x[0]) not in ristiin]
    poistot = {nrm(x[0]) for x in b["-"]}
    rs = [r for r in KO[l][0] if tayttaa(r, e) and nrm(r[2]) not in poistot]
    sija = {nrm(r[2]): i for i, r in enumerate(rs)}
    arvo = [SK[l][nrm(r[2])] for r in rs]
    for i, (nimi, *a) in enumerate(b["+"]):
        r = osuma(l, nimi)
        if r is not None and nrm(r[2]) in poistot: huom.append(f"{b['id']}: + ja -: {nimi}"); continue
        koht = min(int(i * .55 if i < 60 else 33 + (i - 60) * .3), len(rs) - 1)   # ensin 60 tutuinta, sitten tiheämmin
        s = arvo[koht] - 1e-4 * i
        if r is None:
            x = ulos["lisaa"][l].setdefault(nrm(nimi), {"n": nimi, "s": round(s, 4)})
            x["s"] = max(x.get("s", 0), round(s, 4)); n_uusi += 1
            if q["e"].get("a") and not the(nrm(nimi)).startswith(e["a"]): huom.append(f"{b['id']}: alkukirjain {nimi}")
        else:
            nm = r[2]; key = nrm(nm)
            if not tayttaa(r, e):
                x = ulos["lisaa"][l].setdefault(key, {"n": nm}); n_tagi += 1
            else: x = None
            if (key not in sija or sija[key] > koht * 1.4 + 6) and SK[l][key] < s:
                ulos["suosio"][l][nm] = max(round(s, 4), ulos["suosio"][l].get(nm, 0)); n_nosto += 1
        if x is not None and (tagit or lisat): x["t"] = sorted({*x.get("t", []), *tagit, *lisat})
        for y in [nimi, *a]:         # sama asu on listalla myös omana rivinään: nostetaan sekin
            o = KO[l][2].get(the(nrm(y)))
            if o is not None and o is not r and tayttaa(o, e) and nrm(y) not in poistot and SK[l][nrm(o[2])] < s:
                ulos["suosio"][l][o[2]] = max(round(s, 4), ulos["suosio"][l].get(o[2], 0))
        if a:
            if r is None: x["a"] = sorted({*x.get("a", []), *a})
            else: ulos["alias"][l].setdefault(r[2], []).extend(a)
    for nimi, *a in b["~"]:
        r = osuma(l, nimi)
        if r is None: huom.append(f"{b['id']}: ~ puuttuu {nimi}"); continue
        if not tayttaa(r, e): ulos["lisaa"][l].setdefault(nrm(r[2]), {"n": r[2]})["t"] = sorted({*tagit, *lisat}); n_tagi += 1
        if a: ulos["alias"][l].setdefault(r[2], []).extend(a)
    for nimi, *_ in b["-"]:
        r = next((r for r in KO[l][0] if nrm(r[2]) == nrm(nimi)), None)
        if r is None: continue
        n_pois += 1
        if not tagit: pois[l].add(r[2]); continue
        t = r[4].split(); T = set(tagit)
        for z in tagit:
            m = re.match(r"(suomi|ulko)-(\d{4})$", z)
            if m and f"{'ulko' if m[1] == 'suomi' else 'suomi'}-{m[2]}" not in t: T.add(f"v-{m[2]}")
            m = re.match(r"v-(\d{4})$", z)
            if m: T |= {f"ulko-{m[1]}", f"suomi-{m[1]}"}
        ulos["tagi_pois"][l][r[2]] = sorted({*ulos["tagi_pois"][l].get(r[2], []), *(T & set(t))})
d = {k: {l: (list(x.values()) if k == "lisaa" else x) for l, x in v.items() if x} for k, v in ulos.items()}
d["alias"] = {l: {n: sorted(set(a)) for n, a in x.items()} for l, x in d["alias"].items()}
d["pois"] = {l: sorted(x) for l, x in pois.items()}
d["teksti"] = teksti
(HAK / "data/korjaukset" / OMA).write_text(json.dumps({k: v for k, v in d.items() if v}, ensure_ascii=False, indent=0) + "\n")
print(f"uusia {n_uusi}, tagi {n_tagi}, nostoja {n_nosto}, pois {n_pois}, alias {sum(map(len, d['alias'].values()))}, teksti {len(teksti)}")
print("\n".join(huom))
if "-v" in sys.argv: print(TARK)
