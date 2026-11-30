#!/usr/bin/env python3
"""Kokoaa joulukalenterin joulu.json valintatyökalun viennistä.

    python3 scripts/tee_joulu.py valinnat.json

valinnat.json on joulu-arviointi.html:n Vie valinnat -napin teksti:
[{id, artisti, nimi, vuosi, taso}, ...]. Esikuuntelu ja kansikuva
haetaan scripts/joulu-ehdokkaat.json:sta tunnisteella.

Jokaiseen luukkuun tulee yksi biisi jokaiselta tasolta helpoimmasta
vaikeimpaan, kuten päivän biiseissä. Jos jollakin tasolla on enemmän kuin
24 biisiä ja toisella vähemmän, ylimääräiset siirretään lähimmälle vajaalle
tasolle, ja siitä kerrotaan. Järjestys tason sisällä on sekoitettu
kiinteällä siemenellä, joten sama vienti antaa aina saman kalenterin.
"""
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EHDOKKAAT = ROOT / "scripts" / "joulu-ehdokkaat.json"
OUT = ROOT / "joulu.json"
LUUKKUJA = 24
TASOJA = 5
SIEMEN = 2026

TURHA = re.compile(
    r"\s*[\(\[][^\)\]]*(remaster|version|edit|feat\.|featuring|live|from |mono|stereo|"
    r"single|vain elämää|bonus|with |alternate|acoustic)[^\)\]]*[\)\]]",
    re.I,
)


def siisti(nimi):
    nimi = TURHA.sub("", nimi)
    nimi = re.sub(r"\s+-\s+.*(remaster|version|edit|live).*$", "", nimi, flags=re.I)
    return nimi.strip()


def tasapainota(tasot):
    """Siirtää ylimääräiset lähimmälle vajaalle tasolle."""
    for _ in range(LUUKKUJA * TASOJA):
        yli = [t for t in tasot if len(tasot[t]) > LUUKKUJA]
        vaja = [t for t in tasot if len(tasot[t]) < LUUKKUJA]
        if not yli or not vaja:
            break
        t = yli[0]
        kohde = min(vaja, key=lambda v: abs(v - t))
        # Siirretään se joka on lähimpänä kohdetasoa: helpompaan tasoon
        # siirrettäessä ensimmäinen, vaikeampaan viimeinen.
        biisi = tasot[t].pop(0 if kohde < t else -1)
        print(f"  siirto: {biisi['artist']} – {biisi['title']} tasolta {t} tasolle {kohde}")
        biisi["tier"] = kohde
        tasot[kohde].append(biisi)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    valinnat = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    ehdokkaat = {}
    for b in json.loads(EHDOKKAAT.read_text(encoding="utf-8")):
        for v in b["vaihtoehdot"]:
            ehdokkaat[v["id"]] = v
    tasot = {t: [] for t in range(1, TASOJA + 1)}
    for v in valinnat:
        e = ehdokkaat.get(v["id"])
        if not e or not v.get("taso"):
            print(f"  ohitettu (ei tasoa tai tietoja): {v}")
            continue
        tasot[v["taso"]].append({
            "id": v["id"],
            "artist": e["artisti"],
            "title": siisti(e["nimi"]),
            "year": e["vuosi"],
            "tier": v["taso"],
            "preview": e["esikuuntelu"],
            "art": e["kansi"].replace("100x100bb", "300x300bb"),
        })
    print("tasoittain ennen:", {t: len(b) for t, b in tasot.items()})
    tasapainota(tasot)
    rnd = random.Random(SIEMEN)
    for t in tasot:
        tasot[t].sort(key=lambda b: b["id"])
        rnd.shuffle(tasot[t])
    luukut = []
    for i in range(LUUKKUJA):
        if all(len(tasot[t]) > i for t in tasot):
            luukut.append([tasot[t][i] for t in range(1, TASOJA + 1)])
    nimet = [b["title"].lower() for l in luukut for b in l]
    tuplat = {n for n in nimet if nimet.count(n) > 1}
    if tuplat:
        print("  HUOM: sama nimi kahdesti:", ", ".join(sorted(tuplat)))
    OUT.write_text(json.dumps({"vuosi": 2026, "luukut": luukut}, ensure_ascii=False, indent=1) + "\n",
                   encoding="utf-8")
    print(f"{OUT.name}: {len(luukut)} luukkua, {sum(len(l) for l in luukut)} biisiä")


if __name__ == "__main__":
    main()
