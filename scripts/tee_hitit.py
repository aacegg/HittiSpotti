#!/usr/bin/env python3
"""Merkitsee vapaan pelin Hitit: jokaisen vuosikymmenen nopeimmin tunnistettu
neljännes pelaajien tilastoista.

    python3 scripts/tee_hitit.py            hakee tilastot ja kirjoittaa
    python3 scripts/tee_hitit.py --kuiva    näyttää määrät, ei kirjoita
    python3 scripts/tee_aanet.py            sen jälkeen, vie h-kentän katalogiin

Kirjoittaa songs.json:iin arvattaville biiseille kentän "h": 1 ja poistaa sen
muilta. Aja aina kun tilastoja on kertynyt tai katalogi on muuttunut, ja nosta
sen jälkeen app.js:n KATALOGI_K.

MIKSI TILASTOISTA EIKÄ TASOISTA

Pelaajan toive oli "vuosikymmenten suosituimmat biisit". Vaikeustaso kertoo
saman suunnilleen, mutta tasot ovat sarjan rakennetta varten (yksi biisi
jokaiselta tasolta), eivätkä ne erottele tason sisällä. Tilastoista saadaan
suoraan se, mikä biisi tunnistetaan nopeimmin, ja se on hitin paras mitta.

MITTARI

Sama kuin vaikeustasojen tarkistuksessa (scripts/tasot.py): keskimääräinen
askel, jolla biisi tunnistettiin (0,1 s = 0 ... 15 s = 4) ja ohitus 5.
Mukana vain biisit, joilla on vähintään MINIMI kierrosta, ettei muutaman
pelin sattuma nosta biisiä hitiksi.

VUOSIKYMMENEN SISÄLLÄ

Vertailu tehdään vapaan pelin kauden sisällä (app.js:n KAUDET), ei koko
katalogissa. Koko katalogin nopein neljännes olisi lähes kokonaan 2010- ja
2020-lukua, eikä 50-70-luvulta tulisi yhtään hittiä. 1940-luku kulkee
1950-70:n mukana samoin kuin vapaassa pelissä.

Tilastot tulevat julkisesta /koonti-reitistä, kymmenen biisiä kerrallaan.
Se ei kerro pelaajista mitään, vain biisikohtaiset summat.
"""
import argparse
import json
import sys
import time
import urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SONGS = ROOT / "songs.json"
KOONTI = "https://hittispotti-tilastot.hittispotti.workers.dev/koonti?id="
UA = "Mozilla/5.0 (tilastoraportti)"
OSUUS = 0.25     # neljännes, ylläpitäjän päätös 20.12.2026
MINIMI = 40      # kierrosta, sama raja kuin tasojen tarkistuksessa

# app.js:n KAUDET: (nimi, alku, loppu). Ensimmäinen ottaa myös 1940-luvun.
KAUDET = [("1950–70", 0, 1979), ("1980", 1980, 1989), ("1990", 1990, 1999),
          ("2000", 2000, 2009), ("2010", 2010, 2019), ("2020", 2020, 2029)]


def kausi(vuosi):
    for nimi, alku, loppu in KAUDET:
        if alku <= vuosi <= loppu:
            return nimi
    return None


def hae(idt):
    """Tilastot {id: rivi}. Kaatuu äänekkäästi, ettei puolikas haku
    tallennu hiljaa vajaaksi hittilistaksi."""
    tulos = {}
    for i in range(0, len(idt), 10):
        pala = idt[i:i + 10]
        req = urllib.request.Request(KOONTI + ",".join(map(str, pala)),
                                     headers={"User-Agent": UA, "Origin": "https://hittispotti.fi"})
        for yritys in range(5):
            try:
                with urllib.request.urlopen(req, timeout=20) as r:
                    for rivi in json.load(r):
                        tulos[rivi["id"]] = rivi
                break
            except Exception as e:
                if yritys == 4:
                    raise SystemExit(f"Tilastojen haku kaatui: {e}")
                time.sleep(2 ** yritys)
        time.sleep(0.1)
    return tulos


def vaikeus(r):
    a = r["a"]
    ohitus = r["n"] - sum(a)
    return (sum(i * x for i, x in enumerate(a)) + 5 * ohitus) / r["n"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kuiva", action="store_true", help="näytä määrät, älä kirjoita")
    args = ap.parse_args()

    teksti = SONGS.read_text(encoding="utf-8")
    songs = json.loads(teksti)
    arvattavat = [s for s in songs if s.get("id") and s.get("peli") is not False]
    tilastot = hae([s["id"] for s in arvattavat])

    kaudet = defaultdict(list)
    for s in arvattavat:
        r = tilastot.get(s["id"])
        if r and r["n"] >= MINIMI and kausi(s["year"]):
            kaudet[kausi(s["year"])].append((vaikeus(r), s["id"]))

    hitit = set()
    for nimi, _, _ in KAUDET:
        rivi = sorted(kaudet[nimi])
        maara = round(len(rivi) * OSUUS)
        hitit.update(i for _, i in rivi[:maara])
        print(f"{nimi:8} {maara:4} hittiä {len(rivi):4} biisistä")
    print(f"yhteensä {len(hitit)} hittiä, tilastot {len(tilastot)} biisille {len(arvattavat)}:stä")

    muuttui = 0
    for s in songs:
        uusi = s.get("id") in hitit
        if uusi != bool(s.get("h")):
            muuttui += 1
        if uusi:
            s["h"] = 1
        else:
            s.pop("h", None)
    print(f"muuttuneita merkintöjä {muuttui}")
    if args.kuiva:
        return 0
    SONGS.write_text(json.dumps(songs, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("songs.json kirjoitettu. Aja seuraavaksi scripts/tee_aanet.py ja nosta KATALOGI_K.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
