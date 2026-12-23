#!/usr/bin/env python3
"""Sanakysymysten korjaukset -> data/korjaukset/r5-sanat.json.

Lista kerrallaan (@lista):
  K: kärki suosiojärjestyksessä (puuttuvat lisätään omiksi vastauksiksi)
  A: nykyinen vastaus = puhekieliset asut
  U: sija: uusi vastaus = asut; ...
  P: poistettavat vastaukset
Ajo: python3 r5-sanat.py <pelin kopio, jossa listojen json-tiedostot>
"""
import glob
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from nimet import nrm  # noqa: E402

TANNE = Path(__file__).resolve()
TEKSTI = TANNE.with_name("r5-sanat.txt").read_text()
PELI = sys.argv[1].rstrip("/") + "/"
KORKEIN = 3e6     # kärki nousee kaikkien vanhojen suosioiden yläpuolelle


def nimet(lista):
    """nrm(nimi) -> [nimi, aliakset] ja alias -> nimi pelin nykyisestä listasta."""
    rivit = [r for f in glob.glob(f"{PELI}{lista}.json") + glob.glob(f"{PELI}{lista}/*.json") for r in json.load(open(f))]
    omat, alias = {}, {}
    for a, _, n, *_ in rivit:
        omat.setdefault(nrm(n), [n, set()])[1].add(a)
        alias[a] = n
    return omat, alias


def pilko(osa):
    nimi, _, asut = osa.partition("=")
    return nimi.strip(), [a.strip() for a in asut.split(",") if a.strip()]


lohkot = {}
for rivi in TEKSTI.splitlines():
    if rivi.startswith("@"):
        rivit = lohkot.setdefault(rivi[1:].strip(), [])
    elif rivi.strip() and not rivi.startswith("#"):
        laji, _, loput = rivi.partition(":")
        rivit.append((laji, [pilko(o) for o in loput.split(";") if o.strip()]))

ulos = {"lisaa": {}, "alias": {}, "suosio": {}, "pois": {}}
for lista, rivit in lohkot.items():
    vanhat, alias = nimet(lista)
    if not vanhat:
        print("LISTA PUUTTUU", lista)
        continue
    pois = {nrm(n): n for laji, osat in rivit if laji == "P" for n, _ in osat}
    ohi = set(pois)
    pois = {k: n for k, n in pois.items() if k in vanhat}
    uudet, asut, suosio = {}, {}, {}      # nrm(nimi) -> ...
    for laji, osat in rivit:
        if laji == "P":
            continue
        for i, (n, a) in enumerate(osat):
            k = nrm(n)
            if k in ohi:
                if k in pois:
                    print("POISTO JA KORJAUS", lista, n)
                continue
            if k not in vanhat and k not in uudet:
                if laji == "A":
                    print("ALIAS: ei listalla", lista, n)
                    continue
                uudet[k] = {"n": n, "sijalle": i if laji == "K" else int(laji[1:])}
            asut.setdefault(k, []).extend(a)
            if laji == "K":
                if k in suosio:
                    print("KAHDESTI", lista, n)
                suosio[k] = round(KORKEIN / (i + 2), 1)
    # Alias, joka on toisen vastauksen nimi, ei koskaan osuisi: oma nimi voittaa.
    # Silloin vastaukset yhdistetään (vanha rivi pois, sen asut mukaan).
    for k in list(asut):
        for a in list(asut[k]):
            x = nrm(a)
            if x == k or x not in {**vanhat, **uudet} or x in pois:
                continue
            if x in suosio or x in uudet:
                print("RISTIRIITA: alias on jo oma vastaus", lista, a, "->", k)
                asut[k].remove(a)
                continue
            print("yhdistetty", lista, vanhat[x][0], "->", k)
            pois[x] = vanhat[x][0]
            asut[k] += sorted(vanhat[x][1]) + asut.pop(x, []) if x != k else []
    nimi = lambda k: uudet[k]["n"] if k in uudet else vanhat[k][0]
    for k, a in asut.items():
        a = list(dict.fromkeys(x for x in a if nrm(x) != k))
        if k in uudet:
            uudet[k].update({"a": a} if a else {})
        elif a and k not in pois:
            ulos["alias"].setdefault(lista, {})[nimi(k)] = a
    if uudet:
        ulos["lisaa"][lista] = list(uudet.values())
    if suosio:
        ulos["suosio"][lista] = {nimi(k): s for k, s in suosio.items()}
    if pois:
        ulos["pois"][lista] = [vanhat[k][0] for k in pois]
    print(f"{lista}: kärki {len(suosio)}, uusia {len(uudet)}, pois {len(pois)}")
kohde = TANNE.parent.parent / "data" / "korjaukset" / "r5-sanat.json"
kohde.write_text(json.dumps(ulos, ensure_ascii=False, indent=1))
json.loads(kohde.read_text())
print("lisätty", sum(map(len, ulos["lisaa"].values())),
      "aliaksia", sum(len(a) for l in ulos["alias"].values() for a in l.values()) + sum(len(x.get("a", [])) for l in ulos["lisaa"].values() for x in l),
      "suosioita", sum(map(len, ulos["suosio"].values())), "pois", sum(map(len, ulos["pois"].values())))
