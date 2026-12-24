"""Vuosikymmentagien korjaukset (y6). Taulukot:
y6-vuosikymmenet.txt        nimi|F7U8 = TÄSMÄLLEEN nämä vuosikymmenet (F suomi, U ulkomaat), muut pois
y6-vuosikymmenet-lisaa.txt  nimi|U9   = nämä lisätään, muita ei poisteta
y6-vuosikymmenet-muut.json  valmiit lisäykset sellaisenaan (levyt, suomart, uudet nimet)
"""
import json, re, sys, collections
from pathlib import Path
T = Path(__file__).resolve().parent; D = T.parent
sys.path.insert(0, str(T))
VUOSI = {str(v // 10 % 10): v for v in range(1930, 2030, 10)}  # 3=1930 ... 9=1990, 0=2000, 1=2010, 2=2020
def rivit(lista):
    p = D / "valimuisti/peli2" / lista
    tied = sorted(p.glob("*.json")) if p.is_dir() else [p.with_suffix(".json")]
    m = {}; al = {}
    for f in tied:
        for r in json.loads(f.read_text()):
            t = r[4].split() if isinstance(r[4], str) else (r[4] or [])
            m[r[2]] = (r[3], set(t)); al[r[0]] = r[2]
    return m, al
def tagit(koodi, lista="hitit-biisit"):
    ulos = set(); maa = None
    for c in koodi:
        if c in "FUV": maa = {"F": "suomi", "U": "ulko", "V": None}[c]; continue
        ulos.add(f"v-{VUOSI[c]}")
        if maa: ulos |= {maa, f"{maa}-{VUOSI[c]}"}
    return ulos
KYMMEN = re.compile(r"^(v|suomi|ulko)-(19|20)\d0$")
def lue(n):
    return [l.split("|") for l in (T / n).read_text().split("\n") if "|" in l and not l.startswith("#")]
def tee(lista, tasan, lisaa):
    m, _ = rivit(lista); pienella = {n.lower(): n for n in m}
    L, P = [], {}; uusi = {}
    for nimi, koodi in tasan:
        n = pienella.get(nimi.lower())
        if not n: print("PUUTTUU", lista, nimi); continue
        oik, nyt = tagit(koodi), uusi.get(n, m[n][1])
        pois = {t for t in nyt if KYMMEN.match(t)} - oik
        # maatagi pois, jos kaikki maan vuosikymmenet poistuivat
        for maa in ("suomi", "ulko"):
            if maa in nyt and maa not in oik and any(t.startswith(maa + "-") for t in pois): pois.add(maa)
        lis = oik - nyt
        if pois: P[n] = sorted(pois)
        if lis: L.append({"n": n, "t": sorted(lis)})
        uusi[n] = (nyt - pois) | oik
    for nimi, koodi in lisaa:
        n = pienella.get(nimi.lower())
        if not n: print("PUUTTUU", lista, nimi); continue
        lis = tagit(koodi) - uusi.get(n, m[n][1])
        if lis: L.append({"n": n, "t": sorted(lis)}); uusi[n] = uusi.get(n, m[n][1]) | lis
    return L, P, {n: (p, uusi.get(n, t)) for n, (p, t) in m.items()}
if __name__ == "__main__":
    L, P, tila = tee("hitit-biisit", lue("y6-vuosikymmenet.txt"), lue("y6-vuosikymmenet-lisaa.txt"))
    d = {"lisaa": {"hitit-biisit": L}, "tagi_pois": {"hitit-biisit": P}}
    muut = T / "y6-vuosikymmenet-muut.json"
    if muut.exists():
        for av, listat in json.loads(muut.read_text()).items():
            for lid, x in listat.items():
                if isinstance(x, list): d.setdefault(av, {}).setdefault(lid, []).extend(x)
                else: d.setdefault(av, {}).setdefault(lid, {}).update(x)
    (D / "data/korjaukset/y6-vuosikymmenet.json").write_text(json.dumps(d, ensure_ascii=False, indent=1))
    print("lisäyksiä", len(L), "poistoja", len(P))
    if len(sys.argv) > 1:
        json.dump({n: [p, sorted(t)] for n, (p, t) in tila.items()}, open(sys.argv[1], "w"))
