"""Levyjahdin korjaukset: soittimet, tyylit, tanssit, tapahtumat, euroviisut, klassinen,
festivaalit, radiot, tv, elokuvat, musikaalit, levy-yhtiöt ja konserttipaikat.

Lukee pelin kopion (lista -> rivit) ja kirjoittaa data/korjaukset/r6-lajit.json.
    python3 r6-lajit.py <pelikansio>

Pisteet tulevat vain sijasta, joten jokaiselle listalle kirjoitetaan uusi järjestys:
KARKI-nimet ensin, sitten nykyinen järjestys, ja uudet vastaukset omille paikoilleen.
Merkinnät (r6-lajit.txt): ks. tiedoston alku.
"""
import json, sys
from pathlib import Path

TASSA = Path(__file__).resolve().parent
sys.path.insert(0, str(TASSA.parent))
from nimet import nrm  # noqa: E402

PELI = Path(sys.argv[1])
TULOS = TASSA.parent / "data" / "korjaukset" / "r6-lajit.json"
TAYSI = 400     # näin monelle sijalle kirjoitetaan suosio


def lue(lid):
    p = PELI / lid
    tiedostot = sorted(p.glob("*.json")) if p.is_dir() else [PELI / f"{lid}.json"]
    d = {}
    for f in tiedostot:
        for a, i, n, pop, t in json.loads(f.read_text()):
            d.setdefault(i, {"n": n, "p": pop, "t": set(t.split()), "a": set()})["a"].add(a)
    return sorted(d.values(), key=lambda r: -r["p"])


def raakamaksimi():
    m = {}
    for f in [*(TASSA.parent / "data/kerays").glob("*.json"), *(TASSA.parent / "data/korjaukset").glob("*.json")]:
        if f.name == TULOS.name:
            continue
        j = json.loads(f.read_text())
        for osa in ("listat", "lisaa"):
            for lid, rivit in j.get(osa, {}).items():
                m[lid] = max([m.get(lid, 0), *(x.get("s") or 0 for x in rivit)])
        for lid, s in j.get("suosio", {}).items():
            m[lid] = max([m.get(lid, 0), *s.values()])
    return m


def jaa(rivi):
    """'Nimi|alias|alias #tagi tagi' -> (nimi, aliakset, tagit)"""
    osa, _, tagit = rivi.partition(" #")
    nimi, *al = [x.strip() for x in osa.split("|")]
    return nimi, [a for a in al if a], tagit.split()


ohje = {}
lid = tila = None
for r in (TASSA / "r6-lajit.txt").read_text().splitlines():
    r = r.strip()
    if not r or r.startswith("//"):
        continue
    if r.startswith("["):
        lid = r.strip("[]")
        ohje.setdefault(lid, {"karki": [], "uusi": [], "alias": [], "pois": [], "tagi": []})
        tila = None
        continue
    avain, _, loput = r.partition(":")
    if avain in ("karki", "pois"):
        ohje[lid][avain] += [x.strip() for x in loput.split(";") if x.strip()]
    elif avain.startswith("uusi"):
        paikka = int(avain.split()[1])
        ohje[lid]["uusi"] += [(paikka, x.strip()) for x in loput.split(";") if x.strip()]
    elif avain in ("alias", "tagi"):
        ohje[lid][avain] += [x.strip() for x in loput.split(";") if x.strip()]
    else:
        sys.exit(f"outo rivi: {r}")

maksimi = raakamaksimi()
ulos = {k: {} for k in ("lisaa", "alias", "suosio", "pois")}
virheet = []
for lid, o in ohje.items():
    rivit = lue(lid)
    omat = {nrm(r["n"]): r for r in rivit}
    al = {}
    for r in rivit:
        for a in r["a"]:
            al.setdefault(a, r)

    def etsi(nimi):
        k = nrm(nimi)
        r = omat.get(k) or al.get(k)
        if not r:
            virheet.append(f"{lid}: ei löydy: {nimi}")
        elif k not in omat and "-v" in sys.argv:
            print(f"  {lid}: {nimi} = {r['n']}")
        return r

    lisaa, alias = {}, {}

    def uusi(teksti):
        nimi, muut, tagit = jaa(teksti)
        if nrm(nimi) in omat:       # jo listalla: aliakset ja tagit täydentyvät
            r = omat[nrm(nimi)]
            if muut:
                alias.setdefault(r["n"], []).extend(muut)
            if set(tagit) - r["t"]:
                lisaa[r["n"]] = {"n": r["n"], "a": [], "t": tagit}
            return r
        r = {"n": nimi, "p": 0, "t": set(tagit), "a": {nrm(x) for x in [nimi, *muut]}, "uusi": True}
        omat[nrm(nimi)] = r
        lisaa[nimi] = {"n": nimi, "a": muut, "t": tagit}
        return r

    pois = [r for r in map(etsi, o["pois"]) if r]
    karki = []
    for x in o["karki"]:
        r = uusi(x[1:]) if x.startswith("+") else etsi(x)
        if r and r not in karki:
            karki.append(r)
    jono = karki + [r for r in rivit if r not in karki and r not in pois]
    for paikka, x in sorted(o["uusi"], key=lambda p: p[0]):
        r = uusi(x)
        if r not in jono:
            jono.insert(min(paikka - 1, len(jono)), r)
    for x in o["alias"]:
        nimi, _, muut = x.partition("=")
        r = etsi(nimi)
        if r:
            uudet = [m.strip() for m in muut.split(",") if m.strip() and nrm(m) != nrm(r["n"])]
            if r.get("uusi"):
                lisaa[r["n"]]["a"] += uudet
            else:
                alias.setdefault(r["n"], []).extend(uudet)
    for x in o["tagi"]:
        nimi, _, tagit = x.partition("=")
        r = etsi(nimi)
        if r:
            lisaa[r["n"]] = {"n": r["n"], "a": lisaa.get(r["n"], {}).get("a", []), "t": tagit.split()}

    # Suosio sijasta; viimeinenkin on suurempi kuin mikään raakaluku listan loppupäässä.
    n = min(TAYSI, len(jono))
    for r in jono[n:]:
        if r.get("uusi"):
            lisaa[r["n"]]["sijalle"] = min(jono.index(r), len(rivit) - 1)
    pohja = 1.1 * max(maksimi.get(lid, 0), rivit[0]["p"], 1) * (n + 1)
    if karki or o["uusi"]:
        for i, r in enumerate(jono[:n]):
            s = round(pohja / (i + 2), 2)
            if r.get("uusi"):
                lisaa[r["n"]]["s"] = s
                lisaa[r["n"]]["sijalle"] = min(i, len(rivit) - 1)
            else:
                ulos["suosio"].setdefault(lid, {})[r["n"]] = s
    if lisaa:
        ulos["lisaa"][lid] = [{k: v for k, v in x.items() if v not in ([], None)} for x in lisaa.values()]
    if alias:
        ulos["alias"][lid] = {k: sorted(set(v)) for k, v in alias.items()}
    if pois:
        ulos["pois"][lid] = [r["n"] for r in pois]

print("\n".join(virheet))
TULOS.write_text(json.dumps({k: v for k, v in ulos.items() if v}, ensure_ascii=False, indent=1))
print({k: sum(len(x) for x in v.values()) for k, v in ulos.items()}, "aliaksia", sum(len(a) for v in ulos["alias"].values() for a in v.values()))
