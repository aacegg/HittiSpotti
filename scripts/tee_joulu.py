#!/usr/bin/env python3
"""Kokoaa joulukalenterin joulu.json valintatyökalun viennistä.

    python3 scripts/tee_joulu.py scripts/joulu-valinnat.json [--kiinnita N]

Valinnat ovat joulu-arviointi.html:n Vie valinnat -napin teksti:
[{id, artisti, nimi, vuosi, taso}, ...]. Uudet valinnat lisätään samaan
tiedostoon. Esikuuntelu ja kansikuva haetaan scripts/joulu-ehdokkaat.json:sta
tunnisteella.

Jokaiseen luukkuun tulee yksi biisi jokaiselta tasolta, kuten päivän
biiseissä. Tasoja ei siirrellä: luukkuja tulee niin monta kuin vajaimmalla
tasolla on biisejä, ja ylijäävät odottavat seuraavaa ajoa.

--kiinnita N pitää nykyisen joulu.json:n N ensimmäistä luukkua ennallaan ja
kokoaa vain loput. Julkaistut luukut eivät saa muuttua, koska pelaajan
kesken jäänyt luukku palautetaan biisien tunnisteilla.

Luukkujen kokoonpano haetaan kiinteällä siemenellä niin, että suomalaiset ja
ulkomaiset biisit jakautuvat tasaisesti eikä samaa artistia ole kahdesti
samassa luukussa.
"""
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EHDOKKAAT = ROOT / "scripts" / "joulu-ehdokkaat.json"
OUT = ROOT / "joulu.json"
LISAVALINNAT = ROOT / "scripts" / "joulu-lisavalinnat.json"
LUUKKUJA = 24
TASOJA = 5
SIEMEN = 2026
# Ehdokaslistassa ulkomaiset alkavat tästä hausta.
ULKOMAISET_ALKAA = "Mariah Carey|All I Want for Christmas Is You"

TURHA = re.compile(
    r"\s*[\(\[][^\)\]]*(remaster|version|edit|feat\.|featuring|live|from |mono|stereo|"
    r"single|vain elämää|bonus|with |alternate|acoustic|mix)[^\)\]]*[\)\]]",
    re.I,
)
# Nimet joita sääntö ei saa siistiksi.
NIMET = {
    203885282: "Varpunen jouluaamuna",
    203877381: "Joulun kellot",
    655297450: "Pikku rumpalipoika",
    1159442668: "Christmas Eve / Sarajevo 12/24",
    1177057321: "Jouluksi kotiin",
    267122041: "Mary's Boy Child",
}


def siisti(id_, nimi):
    if id_ in NIMET:
        return NIMET[id_]
    nimi = TURHA.sub("", nimi)
    nimi = re.sub(r"\s+-\s+.*(remaster|version|edit|live).*$", "", nimi, flags=re.I)
    return nimi.strip()


# Ylläpitäjän pyynnöstä Mestari-tason ylimääräiset siirretty vajaille
# tasoille (7.12.). Tässä eikä vain valintatiedostossa, koska valintatyökalu
# muistaa vanhat tasot ja seuraava vienti toisi ne takaisin.
TASOMUUTOKSET = {
    1159442668: 5,  # Trans-Siberian Orchestra: Christmas Eve / Sarajevo 12/24
    1565592907: 5,  # Johanna Kurkela: Oi joulunajan ihmiset
    1490369895: 5,  # Taylor Swift: Christmas Tree Farm
    1444213351: 3,  # Burl Ives: A Holly Jolly Christmas
    1565594988: 3,  # Juha Tapio: Kun joulu on
    1485815456: 3,  # Teflon Brothers: Tee mulle joulu
    # Keskitasolta Helppoon, jotta kalenteri saatiin täyteen (7.12.).
    1588136193: 1,  # Suvi Teräsniska: Sylvian joululaulu
    1440830243: 1,  # Dean Martin: Let It Snow! Let It Snow! Let It Snow!
}


def avain(nimi):
    return re.sub(r"[^0-9a-zåäö]", "", nimi.lower())


def tee_harhautukset(haut, valinnat, luukut):
    """Hakulistan täytteeksi kaikki ehdokkaat, jotka eivät ole luukuissa.

    Ilman näitä kalenterin hakulistassa olisi vain kalenterin omat biisit,
    ja pelaaja voisi päätellä vastauksen siitä, että hakuun osuu vain yksi
    biisi. Harhautuksia ei voi saada vastaukseksi. Valittu mutta vielä
    luukuttomasta biisistä käytetään valittua versiota, muuten haun
    ensimmäistä. Luukkujen kanssa samanniminen jää pois, koska kalenteri
    hyväksyy saman laulun minkä tahansa levytyksen oikeaksi."""
    valitut = {v["id"] for v in valinnat}
    otsikot = {avain(b["title"]) for l in luukut for b in l}
    ulos = []
    for h in haut:
        vaiht = h["vaihtoehdot"]
        if not vaiht:
            continue
        v = next((x for x in vaiht if x["id"] in valitut), vaiht[0])
        nimi = siisti(v["id"], v["nimi"])
        if avain(nimi) in otsikot:
            continue
        otsikot.add(avain(nimi))
        ulos.append({"id": v["id"], "artist": v["artisti"], "title": nimi})
    return ulos


def main():
    args = sys.argv[1:]
    kiinnita = 0
    if "--kiinnita" in args:
        i = args.index("--kiinnita")
        kiinnita = int(args[i + 1])
        del args[i:i + 2]
    if len(args) != 1:
        sys.exit(__doc__)
    valinnat = json.loads(Path(args[0]).read_text(encoding="utf-8"))
    # Ylläpitäjän pyynnöstä täydennetyt valinnat omassa tiedostossaan, jottei
    # valintatyökalun seuraava vienti hävitä niitä.
    if LISAVALINNAT.exists():
        olemassa = {v["id"] for v in valinnat}
        valinnat += [v for v in json.loads(LISAVALINNAT.read_text(encoding="utf-8"))
                     if v["id"] not in olemassa]
    for v in valinnat:
        if v["id"] in TASOMUUTOKSET:
            v["taso"] = TASOMUUTOKSET[v["id"]]

    ehdokkaat, ulkomaiset = {}, set()
    ulko = False
    haut = json.loads(EHDOKKAAT.read_text(encoding="utf-8"))
    for b in haut:
        ulko = ulko or b["haku"] == ULKOMAISET_ALKAA
        # Myöhemmin lisätyt ovat listan lopussa ja kertovat itse.
        for v in b["vaihtoehdot"]:
            ehdokkaat[v["id"]] = v
            if b.get("ulkomainen", ulko):
                ulkomaiset.add(v["id"])

    vanhat = json.loads(OUT.read_text(encoding="utf-8"))["luukut"] if OUT.exists() else []
    if kiinnita > len(vanhat):
        sys.exit(f"joulu.json:ssa on vain {len(vanhat)} luukkua")
    kiinni = vanhat[:kiinnita]
    kaytetyt = {b["id"] for l in kiinni for b in l}

    tasot = {t: [] for t in range(1, TASOJA + 1)}
    nahty = set()
    for v in valinnat:
        e = ehdokkaat.get(v["id"])
        if not e or not v.get("taso") or v["id"] in kaytetyt or v["id"] in nahty:
            continue
        nahty.add(v["id"])
        tasot[v["taso"]].append({
            "id": v["id"],
            "artist": e["artisti"],
            "title": siisti(v["id"], e["nimi"]),
            "year": e["vuosi"],
            "tier": v["taso"],
            "preview": e["esikuuntelu"],
            "art": e["kansi"].replace("100x100bb", "300x300bb"),
        })
    for t in tasot:
        tasot[t].sort(key=lambda b: b["id"])
    print("käyttämättä tasoittain:", {t: len(b) for t, b in tasot.items()})

    uusia = min(min(len(b) for b in tasot.values()), LUUKKUJA - len(kiinni))
    rnd = random.Random(SIEMEN + len(kiinni))
    paras, paras_hinta = None, None
    for _ in range(4000):
        jarj = {t: rnd.sample(b, len(b)) for t, b in tasot.items()}
        luukut = [[jarj[t][i] for t in range(1, TASOJA + 1)] for i in range(uusia)]
        ulkoa = [sum(b["id"] in ulkomaiset for b in l) for l in luukut]
        tuplat = sum(len(l) - len({b["artist"] for b in l}) for l in luukut)
        hinta = (tuplat, max(ulkoa, default=0) - min(ulkoa, default=0))
        if paras_hinta is None or hinta < paras_hinta:
            paras, paras_hinta = luukut, hinta
    luukut = kiinni + (paras or [])

    for i, l in enumerate(luukut, 1):
        print(f"  luukku {i:2}: ulkomaisia {sum(b['id'] in ulkomaiset for b in l)}")
    harhautukset = tee_harhautukset(haut, valinnat, luukut)
    print(f"harhautuksia hakuun: {len(harhautukset)}")
    OUT.write_text(json.dumps({"vuosi": 2026, "luukut": luukut, "harhautukset": harhautukset},
                              ensure_ascii=False, indent=1) + "\n",
                   encoding="utf-8")
    jaljella = {t: len(b) - uusia for t, b in tasot.items()}
    print(f"{OUT.name}: {len(luukut)} luukkua ({len(kiinni)} kiinnitetty), "
          f"ylijäämä tasoittain {jaljella}")
    puuttuu = LUUKKUJA - len(luukut)
    if puuttuu:
        print("täyteen kalenteriin tarvitaan vielä tasoittain:",
              {t: max(0, puuttuu - n) for t, n in jaljella.items()})


if __name__ == "__main__":
    main()
