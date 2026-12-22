"""Harvinaisimman keruu: artistit ja yhtyeet maittain ja alkukirjaimittain.

    python3 scripts/harvinainen/kerays/maat.py

Tulos: scripts/harvinainen/data/kerays/maat.json (ks. KERAYS.md).

LÄHTÖTIETO
  data/wd-ulkomaiset.json ja data/wd-suomalaiset.json (hae_wikidata.py):
  Wikidatan muusikot ja yhtyeet, joilla on suomenkielinen nimi tai
  fi.wikipedia-artikkeli. Tämä skripti hakee niille Wikidatasta lisäksi
  (välimuistiin, wd.py): englanninkielisen nimen ja aliakset, oikean nimen
  (P1477), ammatit (P106), syntymä- ja perustamisvuoden, sekä
  syntymäpaikan / perustamispaikan nykyisen maan niille, joilta nykyinen
  kansalaisuus tai alkuperämaa puuttuu (Neuvostoliitto, Jugoslavia,
  Saksan keisarikunta...). Suomalaisille artisteille lisätään HittiSpotin
  tunnistustilastoista laskettu tunnettuus kuten tee_peli.py:ssä.

LISTA maat-artistit
  Tagit: tyyppi (yhtye / nainen / mies), maat nykyisinä Wikidata-id:inä
  (Q34 ...), "ulk" ulkomaisille, maanosaryhmät (pohjola, eurooppa, afrikka,
  aasia, latam, ...), "klassinen" ennen vuotta 1880 syntyneille ja
  vuosikymmen v-1980 (uran tai yhtyeen alkuvuosi, kun se on tiedossa).
  Suosio: sitelinks * (0.1 + 0.9 * min(1, levytykset / 15)), ammattien
  musiikkiosuudella ja klassisen ajan kertoimella painotettuna.
"""
import json, re, sys, unicodedata
from collections import Counter, defaultdict
from pathlib import Path

HAK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HAK))
import wd

DATA = HAK / "data"
ULOS = DATA / "kerays" / "maat.json"
ERA = 400


def q_(uri):
    return uri.rsplit("/", 1)[1]


def erissa(idt, runko):
    """Ajaa kyselyn VALUES-erissä. runko sisältää {v}:n paikalle VALUES ?x {...}."""
    out = []
    idt = sorted(set(idt))
    for i in range(0, len(idt), ERA):
        v = "VALUES ?x { " + " ".join("wd:" + q for q in idt[i:i + ERA]) + " }"
        out += wd.sparql(runko.replace("{v}", v))
    return out


# ---------------------------------------------------------------- haku
def hae_lisatiedot(kaikki, henkilot, yhtyeet):
    """Palauttaa sanakirjan q -> lisätiedot (välimuistista, jos haettu)."""
    L = defaultdict(lambda: defaultdict(set))
    print("haku: nimet", flush=True)
    for r in erissa(kaikki, """SELECT ?x ?en ?ea ?fa WHERE { {v}
        OPTIONAL { ?x rdfs:label ?en. FILTER(lang(?en)="en") }
        OPTIONAL { ?x skos:altLabel ?ea. FILTER(lang(?ea)="en") }
        OPTIONAL { ?x skos:altLabel ?fa. FILTER(lang(?fa)="fi") } }"""):
        for k in ("en", "ea", "fa"):
            if r.get(k):
                L[q_(r["x"])][k].add(r[k])
    print("haku: ammatit", flush=True)
    for r in erissa(henkilot, "SELECT ?x ?o WHERE { {v} ?x wdt:P106 ?o }"):
        L[q_(r["x"])]["o"].add(q_(r["o"]))
    print("haku: oikea nimi, vuodet", flush=True)
    for r in erissa(henkilot, "SELECT ?x ?b WHERE { {v} ?x wdt:P1477 ?b }"):
        L[q_(r["x"])]["oikea"].add(r["b"])
    for r in erissa(kaikki, """SELECT ?x ?p ?v1 WHERE { {v}
        VALUES ?p { wdt:P569 wdt:P571 wdt:P2031 } ?x ?p ?v1 }"""):
        m = re.match(r"-?(\d{4})", r["v1"])
        if m:
            L[q_(r["x"])][q_(r["p"])].add(int(m.group(1)))
    print("haku: maat", flush=True)
    for r in erissa(kaikki, """SELECT ?x ?p ?m WHERE { {v}
        VALUES ?p { wdt:P27 wdt:P495 } ?x ?p ?m }"""):
        L[q_(r["x"])]["m"].add(q_(r["m"]))
    # Syntymä- tai perustamispaikan nykyinen maa (P17)
    for r in erissa(kaikki, """SELECT ?x ?p ?m WHERE { {v}
        VALUES ?p { wdt:P19 wdt:P740 } ?x ?p ?paikka. ?paikka wdt:P17 ?m }"""):
        L[q_(r["x"])]["paikka"].add(q_(r["m"]))
    print("haku: MusicBrainz", flush=True)
    for r in erissa(kaikki, "SELECT ?x WHERE { {v} FILTER EXISTS { ?x wdt:P434 ?mb } }"):
        L[q_(r["x"])]["mb"].add(1)
    return L


def hae_maat(idt):
    """Maiden tiedot: nimi, lakkautettu, maanosa, emovaltio."""
    M = defaultdict(lambda: defaultdict(set))
    for r in erissa(idt, """SELECT ?x ?l ?loppu ?mo ?emo ?valtio WHERE { {v}
        OPTIONAL { ?x rdfs:label ?l. FILTER(lang(?l)="fi") }
        OPTIONAL { ?x wdt:P576 ?loppu }
        OPTIONAL { ?x wdt:P30 ?mo }
        OPTIONAL { ?x wdt:P17 ?emo }
        OPTIONAL { ?x wdt:P31 ?valtio. VALUES ?valtio { wd:Q3624078 wd:Q6256 } } }"""):
        q = q_(r["x"])
        if r.get("l"):
            M[q]["l"].add(r["l"])
        if r.get("loppu"):
            M[q]["loppu"].add(1)
        for k in ("mo", "emo", "valtio"):
            if r.get(k):
                M[q][k].add(q_(r[k]))
    return M


def musiikkiammatit():
    """Musiikkiin liittyvät ammatit: muusikon, laulajan, säveltäjän,
    lauluntekijän, levytuottajan, DJ:n ja kapellimestarin alaluokat."""
    juuret = "Q639669 Q177220 Q36834 Q753110 Q183945 Q130857 Q158852 Q1327329 Q488205"
    out = set(juuret.split())
    for j in juuret.split():
        for r in wd.sparql(f"SELECT ?o WHERE {{ ?o wdt:P279+ wd:{j} }}"):
            out.add(q_(r["o"]))
    return out


if __name__ == "__main__" and "--haku" in sys.argv:
    U = json.loads((DATA / "wd-ulkomaiset.json").read_text())
    S = json.loads((DATA / "wd-suomalaiset.json").read_text())
    kaikki = [r["q"] for r in U + S]
    henk = [r["q"] for r in U + S if r["t"] != "yhtye"]
    L = hae_lisatiedot(kaikki, henk, [r["q"] for r in U + S if r["t"] == "yhtye"])
    print(len(L))
