"""s1: elokuvat, tv-ohjelmat, musikaalit ja hahmot. Lukee s1-elokuvat.txt:n
(käsin järjestetyt kärjet ja aliakset) ja pelin kopion ja kirjoittaa
data/korjaukset/s1-elokuvat-tv.json. Aja: python3 s1-elokuvat-tv.py [-v]"""
import json, re, sys
from pathlib import Path
H = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(H))
from nimet import nrm as _n
P = H / "valimuisti" / "peli"
OSAT = sorted((H / "kerays").glob("s1-elokuvat*.txt"))
v = "-v" in sys.argv
def nrm(x): return re.sub(r"^the ", "", _n(x))

def lista(l):
    p = P / f"{l}.json"
    rs = json.loads(p.read_text()) if p.exists() else [r for f in sorted((P / l).iterdir()) for r in json.loads(f.read_text())]
    o = {}
    for a, i, n, s, t in rs:
        o.setdefault(i, {"n": n, "s": s, "t": t.split(), "a": set()})["a"].add(a)
    return list(o.values())

# ---- luetaan tekstit ----
karki, hanta, alas, pois, aliakset, tagit, teksti, paikat, uusi = {}, {}, {}, {}, {}, {}, {}, {}, set()
for osa in OSAT:
    kohde = None
    for rivi in osa.read_text().splitlines():
        rivi = rivi.strip()
        if not rivi or rivi.startswith("# "): continue
        if rivi.startswith("##"):
            laji, _, l = rivi.lstrip("#").strip().rpartition(" ")
            kohde = (laji.strip() or "karki", l); continue
        if kohde[0] == "teksti":
            teksti[kohde[1]] = rivi; continue
        for x in rivi.split(";"):
            x = x.strip()
            if not x or x.endswith("~"): continue
            x, _, paikka = x.partition("@")                   # Nimi=alias@40 = uusi vastaus sijalle 40
            n, *a = [y.strip() for y in x.split("=") if not y.endswith("~")]
            t = []
            pakko = n.startswith("+"); n = n.lstrip("+")
            if paikka: paikat[(kohde[1], n)] = int(paikka)
            # + = oma uusi vastaus, vaikka nimi olisi jonkin alias
            if pakko: uusi.add(nrm(n))
            if "#" in n and "tapahtumat" in kohde[1]: n, _, tt = n.partition("#"); n = n.strip(); t = tt.split(",")
            if kohde[0] == "pois": pois.setdefault(kohde[1], []).append(n); continue
            d = {"karki": karki, "hanta": hanta, "alas": alas}[kohde[0]].setdefault(kohde[1], [])
            if n not in d: d.append(n)
            # elokuvalistojen aliakset ovat yhteisiä, muiden omia
            yht = "elo" if "elokuvat" in kohde[1] else kohde[1]
            s = aliakset.setdefault((yht, nrm(n)), [])
            s += [y for y in a if y not in s]
            if t: tagit[(kohde[1], n)] = t

out = {"lisaa": {}, "alias": {}, "suosio": {}, "pois": {}, "teksti": teksti}
uusia = 0
for l in {**karki, **hanta, **alas, **pois}:
    rivit = lista(l)
    oma = {nrm(r["n"]): r for r in sorted(rivit, key=lambda r: r["s"])}
    al = {}
    for r in sorted(rivit, key=lambda r: r["s"]):
        for a in r["a"]: al[a] = r
    yht = "elo" if "elokuvat" in l else l
    pp = {nrm(n) for n in pois.get(l, [])}
    for n in pois.get(l, []):
        if nrm(n) not in oma: print("POIS ei listalla:", l, n)
        else: out["pois"].setdefault(l, []).append(oma[nrm(n)]["n"])
    def ratkaise(n):
        k = nrm(n); a = aliakset.get((yht, k), [])
        if k in oma and k not in pp: return oma[k], a
        if k in uusi: return None, a
        if k in al and nrm(al[k]["n"]) not in pp: return al[k], a
        for y in a:
            if nrm(y) in oma and nrm(y) not in pp: return oma[nrm(y)], a
        return None, a
    kasitelty, jarj, uudet = set(), [], []
    for laji, nimet in (("karki", karki.get(l, [])), ("hanta", hanta.get(l, []))):
        for n in nimet:
            r, a = ratkaise(n)
            nimi = r["n"] if r else n
            if nrm(nimi) in kasitelty:
                if v: print("KAHDESTI", l, n, "->", nimi)
                continue
            kasitelty.add(nrm(nimi))
            if r:
                if v and nrm(nimi) != nrm(n): print(f"  {l}: {n} -> {nimi}")
                lis = [y for y in [n, *a] if nrm(y) not in r["a"]]
                if lis: out["alias"].setdefault(l, {}).setdefault(nimi, []).extend(lis)
                t = tagit.get((l, n))
                if t and set(t) - set(r["t"]): out["lisaa"].setdefault(l, []).append({"n": nimi, "t": t})
            else:
                uusia += 1
                x = {"n": n, "a": a}
                if tagit.get((l, n)): x["t"] = tagit[(l, n)]
                uudet.append((x, laji))
                out["lisaa"].setdefault(l, []).append(x)
            if v:
                for y in a:
                    m = oma.get(nrm(y))
                    if m and m["n"] != nimi and nrm(y) not in pp: print(f"  KAKSOISKAPPALE? {l}: {nimi} / {m['n']}")
            if laji == "karki": jarj.append((nimi, r is None))
    # sijat: käsin järjestetty kärki 1500/sija, sitten vanhat korkeat järjestyksessään
    s = {}
    def pop(i): return round(1500 / (1 + i * 0.5), 4)
    for i, (n, u) in enumerate(jarj): s[n] = pop(i)
    if jarj:
        raja, i = pop(len(jarj)), len(jarj)
        yli = [r for r in sorted(rivit, key=lambda r: -r["s"]) if nrm(r["n"]) not in kasitelty and nrm(r["n"]) not in pp]
        for r in yli:
            if r["s"] < pop(i): break
            s[r["n"]] = pop(i); i += 1
    ss = sorted((r["s"] for r in rivit), reverse=True)
    for n in hanta.get(l, []):          # Nimi@40 nostaa myös vanhan vastauksen sijalle 40
        r, _ = ratkaise(n); k = paikat.get((l, n))
        if r and k and r["n"] not in s and r["s"] < ss[min(k, len(ss) - 1)]: s[r["n"]] = ss[min(k, len(ss) - 1)]
    for n in alas.get(l, []):
        r, _ = ratkaise(n)
        if r: s[r["n"]] = ss[int(len(ss) * 0.6)]
        else: print("ALAS ei listalla:", l, n)
    for x, laji in uudet:
        if laji == "karki": x["s"] = s.pop(x["n"])
        else:
            x["s"] = ss[min(paikat.get((l, x["n"]), int(len(ss) * 0.4)), len(ss) - 1)]
    if s: out["suosio"][l] = s
    print(f"{l}: listalla {len(rivit)}, kärki {len(jarj)}, uusia {len(uudet)}, aliaksia {sum(map(len, out['alias'].get(l, {}).values()))}, pois {len(out['pois'].get(l, []))}")
    if v: print("  UUDET:", "; ".join(x["n"] for x, _ in uudet))
out = {k: w for k, w in out.items() if w}
(H / "data" / "korjaukset" / "s1-elokuvat-tv.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
print("uusia yhteensä", uusia)
