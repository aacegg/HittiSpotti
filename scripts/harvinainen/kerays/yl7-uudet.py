"""Levyjahdin keruu yl7-uudet: porukkakysymyksiä, joissa vastaus on tosiasia artistista tai biisistä.

    python3 scripts/harvinainen/kerays/yl7-uudet.py         kirjoittaa data/kerays/yl7-uudet.json
    python3 scripts/harvinainen/kerays/yl7-uudet.py puuttuu  nimet, joita ei ole pelin listoilla (kirjoitusvirheet)

Vastaukset ovat kerays/yl7-uudet.txt:ssä: "@id | paikka | kysymys", sen alla vastaukset tunnetuimmasta
tuntemattomimpaan puolipisteellä erotettuna, aliakset |-merkin jälkeen.
Lähteet: en.wikipedia (Helsinki Olympic Stadium, Masked Singer Suomi, The Voice of Finland, Idols, Tanssii tähtien
kanssa, List of Spotify streaming records, List of celebrity-branded perfumes, Dance crazes), hakukoneen
yhteenvedot (TTK-kaudet, stadionkeikat, käännösiskelmät) ja yleisesti tunnetut faktat. Epävarmat jätettiin pois.
"""
import json, re, sys, unicodedata
from pathlib import Path

HAK = Path(__file__).resolve().parent.parent
PELI = HAK.parent.parent / "palvelin" / "harvinainen"
ULOS = HAK / "data/kerays/yl7-uudet.json"
ARTISTILISTAT = ("suomalaiset", "ulkomaiset", "yhtye-suomi", "yhtye-kaikki", "suomi-artistit", "maat-artistit")
# Pelin listoilta tulevat asut, jotka tarkoittavat näissä kysymyksissä toista artistia.
POIS_ASUT = {("Sonny Bono", "bono"), ("Nick Drake", "drake"), ("Jim Morrison", "james morrison"), ("Drake", "boy"),
             ("Jonne Aaron", "aaron"), ("David Bowie", "davy jones"), ("Lil Wayne", "baby d"), ("HIM", "her"),
             ("After Forever", "apocalypse"), ("Chief Keef", "turbo"), ("Sorry", "seems to be the hardest word"),
             ("Paradise", "what about us"), ("Every Breath You Take", "backing track"), ("Rebecca Black", "black")}
BIISILISTAT = ("hitit-biisit", "perinne-biisit-fi", "perinne-biisit-ulk")


def nrm(s):
    s = unicodedata.normalize("NFD", s.lower().replace("&", " ja ").replace("ø", "o"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "", re.sub(r"^the ", "", s))


def rivit(lista):
    f = PELI / f"{lista}.json"
    for p in [f] if f.exists() else [p for p in sorted((PELI / lista).glob("*.json")) if p.stem != "tutut"]:
        yield from json.loads(p.read_text())


def asut(listat):
    """Pelin nykyiset puhekieliset asut samannimiselle vastaukselle."""
    ulos = {}
    for l in listat:
        for r in rivit(l):
            ulos.setdefault(nrm(r[2]), set()).add(r[0])
    return ulos


def lue():
    teksti = re.sub(r"(?m)^#.*\n", "", (HAK / "kerays/yl7-uudet.txt").read_text())
    for osa in re.split(r"(?m)^@", teksti)[1:]:
        otsikko, _, sisus = osa.partition("\n")
        i, p, k = [x.strip() for x in otsikko.split("|", 2)]
        yield i, p, k, [[y.strip() for y in x.split("|") if y.strip()] for x in sisus.replace("\n", " ").split(";") if x.strip()]


def main():
    artistit, biisit = asut(ARTISTILISTAT), asut(BIISILISTAT)
    listat, kys = {}, []
    for i, p, k, v in lue():
        tunnetut = biisit if p == "biisit" else artistit
        omat, out, kaytossa, puuttuu = {nrm(x[0]) for x in v}, [], {}, []
        for n, *a in v:
            if any(nrm(n) == nrm(o["n"]) for o in out):
                print("  kahdesti:", i, n)
                continue
            if nrm(n) not in tunnetut:
                puuttuu.append(n)
            a = a + sorted(x for x in tunnetut.get(nrm(n), ()) if nrm(x) != nrm(n))
            # Sama asu vain yhdelle, eikä toisen vastauksen nimeä aliakseksi.
            a = [x for x in dict.fromkeys(a) if nrm(x) and (n, x) not in POIS_ASUT and (nrm(x) not in omat or nrm(x) == nrm(n)) and kaytossa.setdefault(nrm(x), n) == n]
            out.append({"n": n, "a": a, "s": round(1000 / (len(out) + 2) ** 0.8, 2), "t": []})
        listat[i] = out
        kys.append({"id": i, "k": k, "l": i, "p": p, "vajaa": True})
        print(f"{len(out):4} {i:32} {k}")
        if sys.argv[1:2] == ["puuttuu"] and (len(sys.argv) < 3 or sys.argv[2] in i):
            print("     EI PELISSÄ:", "; ".join(puuttuu))
    d = {"aihe": "yl7-uudet", "lahteet": ["ks. kerays/yl7-uudet.py"], "listat": listat, "kysymykset": kys}
    t = ULOS.with_suffix(".tmp")
    t.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
    t.replace(ULOS)
    print(len(kys), "kysymystä", sum(map(len, listat.values())), "vastausta")


if __name__ == "__main__":
    main()
