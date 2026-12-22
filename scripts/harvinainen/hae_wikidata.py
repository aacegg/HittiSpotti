"""Hakee Harvinaisimman laajat vastauslistat Wikidatasta: data/wd-<lista>.json.

    python3 scripts/harvinainen/hae_wikidata.py [lista ...]
    TEOKSET=1 python3 scripts/harvinainen/hae_wikidata.py     (teosmäärät, haun jälkeen)

Mukana vain kohteet, joilla on suomenkielinen nimi (yleensä myös
suomenkielinen Wikipedia-artikkeli), koska pelaajat vastaavat suomeksi.
Suosioksi otetaan Wikipedia-kieliversioiden määrä (sitelinks): karkea
mutta koko listalle yhdellä haulla saatava. Pelaajien oikeat vastaukset
korjaavat sen pelissä.

Rivi: {"q": Wikidata-id, "n": nimi, "a": [aliakset], "s": sitelinks, ...}
"""
import json, os, re, sys
from pathlib import Path
HAK = Path(__file__).resolve().parent
sys.path.insert(0, str(HAK))
import wd

MUUSIKKO = "wd:Q639669"           # muusikko; laulaja, räppäri ym. ovat sen alaluokkia
# Ulkomaisille alaluokkahaku on Wikidatalle liian raskas, joten ammatit
# luetellaan: laulaja, muusikko, räppäri, laulaja-lauluntekijä, kitaristi,
# rumpali, pianisti, DJ, basisti, levytuottaja, lauluntekijä, kosketinsoittaja,
# viulisti, jazzmuusikko, vokalisti, oopperalaulaja.
AMMATIT = ("Q177220 Q639669 Q2252262 Q488205 Q855091 Q386854 Q486748 Q130857 Q584301 Q183945 "
           "Q753110 Q1075651 Q1259917 Q15981151 Q2643890 Q2865819")
YHTYE = "wd:Q215380"
SOITINLAJIT = {"Q1798603": "kieli", "Q173453": "puhallin", "Q133163": "lyomä", "Q52954": "kosketin"}


def nimet(muuttuja="x", kieli_en=False):
    en = f'OPTIONAL {{ ?{muuttuja} rdfs:label ?en. FILTER(lang(?en)="en") }}' if kieli_en else ""
    # Nimi: suomenkielinen nimi tai, jos sitä ei ole (The Beatles), suomen-
    # kielisen artikkelin otsikko. Ilman kumpaakaan kohde jätetään pois.
    return f"""OPTIONAL {{ ?{muuttuja} rdfs:label ?l. FILTER(lang(?l)="fi") }}
      OPTIONAL {{ ?art schema:about ?{muuttuja}; schema:isPartOf <https://fi.wikipedia.org/>. }}
      OPTIONAL {{ ?{muuttuja} skos:altLabel ?al. FILTER(lang(?al)="fi") }} {en}
      ?{muuttuja} wikibase:sitelinks ?s."""


def otsikko(art):
    from urllib.parse import unquote
    return re.sub(r"\s*\([^)]*\)$", "", unquote(art.rsplit("/wiki/", 1)[1]).replace("_", " "))


def koosta(rivit, lisa=(), englanti=False):
    """englanti: nimeksi englanninkielinen, jos suomenkielistä ei ole
    (musiikkityylit: punk rockilla ei ole suomenkielistä nimeä)."""
    out = {}
    for r in rivit:
        q = r["x"].rsplit("/", 1)[1]
        nimi = r.get("l") or (r.get("art") and otsikko(r["art"])) or (englanti and r.get("en"))
        if not nimi:
            continue
        e = out.setdefault(q, {"q": q, "n": nimi, "a": set(), "s": int(r["s"])})
        for k in ("al", "en"):
            if r.get(k):
                e["a"].add(r[k])
        for k in lisa:
            if r.get(k):
                e.setdefault(k, set()).add(r[k].rsplit("/", 1)[-1])
    for e in out.values():
        e["a"] = sorted(e["a"] - {e["n"]})
        for k in lisa:
            if k in e:
                e[k] = sorted(e[k])
    return list(out.values())


def suomalaiset():
    yhtyeet = wd.sparql(f"""SELECT ?x ?l ?al ?s ?art WHERE {{
      ?x wdt:P31/wdt:P279* {YHTYE}; wdt:P495 wd:Q33.
      ?art schema:about ?x; schema:isPartOf <https://fi.wikipedia.org/>. {nimet()} }}""")
    henkilot = wd.sparql(f"""SELECT ?x ?l ?al ?s ?sp ?art WHERE {{
      ?x wdt:P31 wd:Q5; wdt:P27 wd:Q33; wdt:P106/wdt:P279* {MUUSIKKO}.
      ?art schema:about ?x; schema:isPartOf <https://fi.wikipedia.org/>.
      OPTIONAL {{ ?x wdt:P21 ?sp }} {nimet()} }}""")
    y = koosta(yhtyeet)
    for e in y:
        e["t"] = "yhtye"
    h = koosta(henkilot, ["sp"])
    for e in h:
        sp = e.pop("sp", [])
        e["t"] = "nainen" if "Q6581072" in sp else "mies" if "Q6581097" in sp else "henkilo"
    return y + h


def ulkomaiset():
    yhtyeet = wd.sparql(f"""SELECT ?x ?l ?al ?en ?s ?m ?art WHERE {{
      ?x wdt:P31/wdt:P279* {YHTYE}. FILTER NOT EXISTS {{ ?x wdt:P495 wd:Q33 }}
      ?art schema:about ?x; schema:isPartOf <https://fi.wikipedia.org/>.
      OPTIONAL {{ ?x wdt:P495 ?m }} {nimet(kieli_en=True)} }}""")
    # Ammatti kerrallaan: kaikki kerralla aikakatkeaa. Ilman aliaksia, jotta
    # suurinkin (laulaja, noin 10 000) mahtuu aikarajaan.
    henkilot = []
    for o in AMMATIT.split():
        henkilot += wd.sparql(f"""SELECT ?x ?l ?s ?m ?sp ?art WHERE {{
          ?x wdt:P106 wd:{o}. ?art schema:about ?x; schema:isPartOf <https://fi.wikipedia.org/>.
          FILTER NOT EXISTS {{ ?x wdt:P27 wd:Q33 }}
          OPTIONAL {{ ?x rdfs:label ?l. FILTER(lang(?l)="fi") }} ?x wikibase:sitelinks ?s.
          OPTIONAL {{ ?x wdt:P27 ?m }} OPTIONAL {{ ?x wdt:P21 ?sp }} }}""")
        print(" ", o, len(henkilot), flush=True)
    y = koosta(yhtyeet, ["m"])
    for e in y:
        e["t"] = "yhtye"
    h = koosta(henkilot, ["m", "sp"])
    for e in h:
        sp = e.pop("sp", [])
        e["t"] = "nainen" if "Q6581072" in sp else "mies" if "Q6581097" in sp else "henkilo"
    return y + h


def soittimet():
    r = wd.sparql(f"""SELECT ?x ?l ?al ?s ?laji ?art WHERE {{
      ?x wdt:P279+ wd:Q34379. {nimet()}
      OPTIONAL {{ ?x wdt:P279+ ?laji. VALUES ?laji {{ {" ".join("wd:" + q for q in SOITINLAJIT)} }} }} }}""")
    out = koosta(r, ["laji"])
    for e in out:
        e["laji"] = [SOITINLAJIT[q] for q in e.get("laji", [])]
    return out


def genret():
    return koosta(wd.sparql(f"""SELECT ?x ?l ?al ?en ?s ?art WHERE {{ ?x wdt:P31/wdt:P279* wd:Q188451. {nimet(kieli_en=True)} }}"""),
                  englanti=True)


def saveltajat():
    r = wd.sparql(f"""SELECT ?x ?l ?al ?s ?m ?art WHERE {{
      ?x wdt:P31 wd:Q5; wdt:P106 wd:Q36834.
      ?art schema:about ?x; schema:isPartOf <https://fi.wikipedia.org/>.
      OPTIONAL {{ ?x wdt:P27 ?m }} {nimet()} }}""")
    return koosta(r, ["m"])


LISTAT = {"suomalaiset": suomalaiset, "ulkomaiset": ulkomaiset, "soittimet": soittimet,
          "genret": genret, "saveltajat": saveltajat}

if __name__ == "__main__" and not os.environ.get("TEOKSET"):
    for nimi in sys.argv[1:] or LISTAT:
        rivit = LISTAT[nimi]()
        (HAK / "data" / f"wd-{nimi}.json").write_text(json.dumps(rivit, ensure_ascii=False, separators=(",", ":")))
        print(nimi, len(rivit), flush=True)


def teokset(nimi, ominaisuus):
    """Montako Wikidata-kohdetta on henkilön tai yhtyeen nimissä (P175 esittäjä,
    P86 säveltäjä). Erottaa muusikot niistä, jotka Wikidata merkitsee
    laulajiksi yhden levytyksen takia (Marilyn Monroe, Franz Beckenbauer)."""
    p = HAK / "data" / f"wd-{nimi}.json"
    rivit = json.loads(p.read_text())
    idt = [r["q"] for r in rivit]
    maara = {}
    for i in range(0, len(idt), 400):
        osa = " ".join("wd:" + q for q in idt[i:i + 400])
        # Lasketaan täällä: Wikidatan GROUP BY palauttaa VALUES-lauseen
        # kanssa tyhjän tuloksen.
        for r in wd.sparql(f"SELECT ?x ?w WHERE {{ VALUES ?x {{ {osa} }} ?w wdt:{ominaisuus} ?x }}"):
            q = r["x"].rsplit("/", 1)[1]
            maara[q] = maara.get(q, 0) + 1
    for r in rivit:
        r["w"] = maara.get(r["q"], 0)
    p.write_text(json.dumps(rivit, ensure_ascii=False, separators=(",", ":")))
    print(nimi, ominaisuus, sum(1 for r in rivit if r["w"]), "/", len(rivit), "joilla teoksia", flush=True)


if __name__ == "__main__" and os.environ.get("TEOKSET"):
    teokset("ulkomaiset", "P175")
    teokset("suomalaiset", "P175")
    teokset("saveltajat", "P86")
