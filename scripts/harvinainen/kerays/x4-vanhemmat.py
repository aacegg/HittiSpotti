"""Kirjoittaa data/korjaukset/x4-vanhemmat.json ja x4-vanhemmat-jarjestys.txt.
Nimet voi antaa puhekielisinä: skripti etsii listan täsmällisen nimen aliaksista."""
import json, re, pathlib, unicodedata, sys
H = pathlib.Path(__file__).resolve().parent.parent
D = H / "valimuisti/peli2"
P = json.load(open(D / "kysymykset.json"))
K = {k["id"]: k for k in P["kysymykset"]}
_c = {}
def norm(s):
    s = s.lower().replace("&", " ja ")
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", s).strip()
def lista(l):
    if l not in _c:
        fs = sorted((D / l).glob("*.json")) if l in P["jaetut"] else [D / f"{l}.json"]
        al, n = {}, {}
        for f in fs:
            for r in json.load(open(f)):
                n[r[2]] = r
                k = norm(r[0])
                if k not in al or r[3] > al[k][3]: al[k] = r
        for x, r in n.items():
            k = norm(x)
            if al.get(k, r)[3] <= r[3]: al[k] = r
        _c[l] = (al, n)
    return _c[l]
VIAT = []
def nimi(l, x):
    al, n = lista(l)
    if x in n: return x
    r = al.get(norm(x))
    if not r: VIAT.append(f"{l}: {x}"); return None
    return r[2]
U = {"lisaa": {}, "alias": {}, "suosio": {}, "pois": {}, "tagi_pois": {}}
def lisaa(l, n, sij, a=(), t=()):
    if n in lista(l)[1] and not t: VIAT.append(f"{l}: {n} on jo")
    U["lisaa"].setdefault(l, []).append({"n": n, "sijalle": sij, "a": list(a), "t": list(t)})
def alias(l, x, *a):
    n = nimi(l, x)
    if n: U["alias"].setdefault(l, {}).setdefault(n, []).extend(a)
def yhdista(l, pidetaan, *pois):
    for p in pois:
        if p not in lista(l)[1]: VIAT.append(f"{l}: pois {p}"); continue
        U["pois"].setdefault(l, []).append(p); alias(l, pidetaan, p)
def tagi_pois(l, x, *t):
    n = nimi(l, x)
    if n:
        on = [y for y in t if y in lista(l)[1][n][4]]
        if on: U["tagi_pois"].setdefault(l, {})[n] = on
RIVIT = []
def jarj(q, teksti):
    l = K[q]["l"]; ulos = []
    for x in re.split(r"[;\n]", teksti):
        x = x.strip()
        if not x: continue
        n = nimi(l, x)
        if n and n not in ulos: ulos.append(n)
    RIVIT.append(f"{q}: " + "; ".join(ulos))
exec(open(H / "kerays/x4-vanhemmat-tiedot.txt", encoding="utf8").read())
U = {k: v for k, v in U.items() if v}
(H / "data/korjaukset/x4-vanhemmat.json").write_text(json.dumps(U, ensure_ascii=False, indent=1), "utf8")
(H / "kerays/x4-vanhemmat-jarjestys.txt").write_text("\n".join(RIVIT) + "\n", "utf8")
print({k: sum(len(v) for v in d.values()) for k, d in U.items()}, "järj", len(RIVIT))
print("\n".join(VIAT))
