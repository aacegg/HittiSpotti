"""Levyjahdin s6-korjaukset: festivaalit, keikkapaikat, radiot, levy-yhtiöt, oopperat, säveltäjät ym.
Lähteet: Wikidata, songkick.com, festivals.fi, musicfinland.com, yle/kaleva. Ohje: s6-tarkistus.txt.
    python3 s6-tarkistus.py   -> data/korjaukset/s6-tarkistus.json

s6-saveltajat.json: Wikidatan säveltäjät ja laulaja-lauluntekijät, joita listalla ei ollut.

Rivit: karki (järjestys alusta), uusi N (sijalle N), arvo S (suosio suoraan), alias, pois.
"+Nimi|alias|alias #tagi" on uusi vastaus. Arvot sovitetaan listan nykyiseen asteikkoon, koska
myöhemmät korjaustiedostot (s7, z-oma) käyttävät samaa asteikkoa.
"""
import json, sys
from pathlib import Path
T = Path(__file__).resolve().parent
sys.path[:0] = [str(T), str(T.parent)]
from nimet import nrm  # noqa: E402
from s6_raaka import raaka  # noqa: E402

PELI = T.parents[2] / "palvelin" / "harvinainen"
TULOS = T.parent / "data" / "korjaukset" / "s6-tarkistus.json"


def peli(lid):
    p = PELI / lid
    d, al = {}, {}
    for f in (sorted(p.glob("*.json")) if p.is_dir() else [PELI / f"{lid}.json"]):
        for a, _, n, pop, _t in json.loads(f.read_text()):
            d[n] = pop
            al[a] = n
    return d, al


ohje, lid = {}, None
for r in (T / "s6-tarkistus.txt").read_text().splitlines():
    r = r.strip()
    if not r or r.startswith("//"):
        continue
    if r.startswith("["):
        lid = r.strip("[]")
        ohje[lid] = []
        continue
    avain, _, loput = r.partition(":")
    ohje[lid].append((avain.split(), [x.strip() for x in loput.split(";") if x.strip()]))

# Aakkosissa myöhemmät tiedostot voittavat: niiden suosiot ovat kiintopisteitä.
kiinteat = {}
for f in sorted((T.parent / "data" / "korjaukset").glob("*.json")):
    if f.name > TULOS.name:
        for l, dd in json.loads(f.read_text()).get("suosio", {}).items():
            kiinteat.setdefault(l, {}).update({nrm(n): s for n, s in dd.items()})
ulos = {k: {} for k in ("lisaa", "alias", "suosio", "pois")}
for lid, rivit in ohje.items():
    d, al = peli(lid)
    for n, s in raaka(lid):         # raaka asteikko, jos se tunnetaan
        if n in d:
            d[n] = s
    jono = sorted(d, key=lambda n: -d[n])
    omat = {nrm(n): n for n in d}
    lisaa, alias, arvo, karki, uudet, pois = {}, {}, {}, [], [], []

    def etsi(x):
        if x.startswith("+"):
            osa, _, tagit = x[1:].partition(" #")
            n, *muut = [y.strip() for y in osa.split("|")]
            vanha = omat.get(nrm(n)) or al.get(nrm(n))
            if vanha:
                print(f"{lid}: on jo: {n} = {vanha}")
                uudet_al = [a for a in muut if al.get(nrm(a)) != vanha]
                if uudet_al:
                    alias.setdefault(vanha, []).extend(uudet_al)
                return vanha
            omat[nrm(n)] = n
            lisaa[n] = {"n": n, "a": muut, "t": tagit.split()}
            return n
        n = omat.get(nrm(x)) or al.get(nrm(x))
        if not n:
            print(f"{lid}: EI LÖYDY: {x}")
        return n

    for avain, nimet in rivit:
        if avain[0] == "alias":
            for x in nimet:
                n, _, muut = x.partition("=")
                k = etsi(n.strip())
                if k:
                    alias.setdefault(k, []).extend(a.strip() for a in muut.split(",") if a.strip())
            continue
        if nimet and nimet[0].startswith("@"):      # @N = nykyiset N ensimmäistä
            nimet = jono[:int(nimet[0][1:])] + nimet[1:]
        loyt = [n for n in map(etsi, nimet) if n]
        if avain[0] == "karki":
            karki += [n for n in loyt if n not in karki]
        elif avain[0] == "uusi":
            uudet += [(int(avain[1]), n) for n in loyt]
        elif avain[0] == "arvo":
            arvo.update({n: float(avain[1]) for n in loyt})
        elif avain[0] == "pois":
            pois += loyt
    if lid == "saveltajat":       # Wikidatan säveltäjät, joita listalla ei ole
        for x in json.loads((T / "s6-saveltajat.json").read_text()):
            if not (omat.get(nrm(x["n"])) or al.get(nrm(x["n"]))) and nrm(x["n"]):
                omat[nrm(x["n"])] = x["n"]
                lisaa[x["n"]] = {"n": x["n"], "a": x["a"], "t": x["t"]}
                arvo[x["n"]] = x["s"]

    vanhat = [n for n in jono if n not in arvo and n not in pois]
    lahto = {n: i for i, n in enumerate(vanhat)}
    uusi_jono = karki + [n for n in vanhat if n not in karki]
    for paikka, n in sorted(uudet, key=lambda p: p[0]):
        if n in uusi_jono:
            uusi_jono.remove(n)
        uusi_jono.insert(min(paikka - 1, len(uusi_jono)), n)
    # Viimeinen kohta, jossa järjestys muuttui: siihen asti arvot jaetaan uudestaan.
    m = max([i for i, n in enumerate(uusi_jono) if n in lisaa or n in karki
             or any(n == u for _, u in uudet)], default=-1) + 1
    if m:
        m = min(m + 60, len(uusi_jono))
        k = sum(n not in lahto for n in uusi_jono[:m])
        pop = [d[n] for n in vanhat[:max(m - k, 1)]]
        edel = float("inf")
        for i, n in enumerate(uusi_jono[:m]):
            j = i * (len(pop) - 1) / max(m - 1, 1)
            a = pop[int(j)] + (pop[min(int(j) + 1, len(pop) - 1)] - pop[int(j)]) * (j - int(j))
            a = min(a, edel * 0.9995)
            kiintea = kiinteat.get(lid, {}).get(nrm(n))
            if kiintea is not None:
                if n in karki:      # seuraavat jäävät tämän alle
                    edel = min(edel, kiintea)
                continue
            edel = a
            arvo[n] = round(a, 4)
    for n, s in arvo.items():
        if n in lisaa:
            lisaa[n]["s"] = s
        elif abs(s - d[n]) > 1e-4 * abs(s):
            ulos["suosio"].setdefault(lid, {})[n] = s
    if lisaa:
        ulos["lisaa"][lid] = [{k: v for k, v in x.items() if v not in ([], None)} for x in lisaa.values()]
    if alias:
        ulos["alias"][lid] = {k: sorted(set(v)) for k, v in alias.items()}
    if pois:
        ulos["pois"][lid] = pois
TULOS.write_text(json.dumps({k: v for k, v in ulos.items() if v}, ensure_ascii=False, indent=1))
print({k: {a: len(b) for a, b in v.items()} for k, v in ulos.items()})
