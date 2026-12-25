"""Kokoaa Harvinaisimman pelitiedostot palvelimelle: palvelin/harvinainen/.

    python3 scripts/harvinainen/hae_wikidata.py     (laajat listat, harvoin)
    python3 scripts/harvinainen/pankki.py           (pienet listat ja artistien biisit)
    python3 scripts/harvinainen/tee_peli.py

TULOS (Workerin omat tiedostot, eivät sivustolla, ks. palvelin/harvinainen.js)
  kysymykset.json        kaikki kysymykset: teksti, lista, ehto, paikka
                         (päivän seitsemästä), n ja sijataulukko s
  <lista>/<pala>.json    hyväksytyt vastaukset paloina aliaksen kahden
                         ensimmäisen merkin mukaan:
                         [alias, tunniste, nimi, suosio, "tagit"]

Selain ei saa kumpaakaan: se saa päivän kysymysten tekstit ja vastauksen
tarkistuksen tuloksen. Kysymys on lista ja ehto, esim.
"ulkomaiset" + tagi "yhtye" + alkukirjain "k". Pelaajan vastaus etsitään
koko listasta, joten peli osaa sanoa "Cheek ei ala K:lla" eikä vain "emme
tunnista".

ENNUSTE
Vastauksen ennuste lasketaan palvelimella sen sijasta kysymyksen sopivien
joukossa (palvelin/harvinainen.js, harvinaisuus). Tänne tallennetaan vain
taulukko suosiosta sijaksi. Suosio:
Wikipedia-kieliversioiden määrä (Wikidata), suomalaisille artisteille
lisäksi HittiSpotin tunnistustilastot, artistien biiseille iTunesin
hakujärjestys.

TUNNISTEET
Vastauksen tunniste lasketaan listan nimestä ja Wikidata-id:stä (tai
nimestä), kysymyksen tunniste on kirjoitettu alle käsin. Kumpaakaan ei saa
muuttaa julkaisun jälkeen: palvelimen vastausmäärät ovat niiden alla.
"""
import functools, gc, hashlib, pickle
gc.disable()      # miljoonia pieniä olioita, ei syklejä: roskankeruu vain hidastaisi
import json, os, re, sys, unicodedata
from collections import Counter, defaultdict
from pathlib import Path

HAK = Path(__file__).resolve().parent
JUURI = HAK.parent.parent
DATA = HAK / "data"
ULOS = JUURI / "palvelin" / "harvinainen"
sys.path.insert(0, str(HAK))
sys.path.insert(0, str(JUURI / "scripts" / "harvinainen"))
os.chdir(DATA)          # koonti.py:n välimuisti data/-hakemistoon
import koonti
from nimet import nrm, pala, slug

KARKI = 0.2


def tunniste(teksti):
    h = 2166136261
    for c in teksti.encode():
        h = ((h ^ c) * 16777619) & 0xFFFFFFFF
    n, out = h, ""
    while n:
        n, r = divmod(n, 36)
        out = "0123456789abcdefghijklmnopqrstuvwxyz"[r] + out
    return out or "0"


def aliakset(nimi, muut=()):
    a = set()
    for x in [nimi, *muut]:
        a.add(x)
        a.add(re.sub(r"\s*[\(\[][^)\]]*[\)\]]", "", x).strip())
    a = {nrm(x) for x in a} - {nrm(nimi), ""}
    return sorted(a)


# ---------------- Siivous ----------------
SOITIN_POIS = re.compile(
    r"^(fender|gibson|jackson|shure|roland|korg|yamaha|technics|esp|rickenbacker|martin|minimoog|polymoog|moog taurus|ems|"
    r"fairlight|synclavier|wii|airpods|continuum|upic|telharmonium|trautonium|rhodes$|humbucker|p-90|fuzz|e-bow|talk box)"
    r"|mikrofon|kaiutin|kuuloke|subwoofer|miksaus|äänityöasema|musiikkityöasema|efekti|pedaali|pianolanka|sormio$|äänirasia|"
    r"kaikulaite|stenomaski|tracker|circuit bending|luettelo|multimedia|hypermedia|^hyrrä$|spinneri|dreidel|sireeni|"
    r"hälytin|megafoni|hydrofoni|kunnialaukaus|tuulikone|myrskykone|^kieli$|^se$|^tiny$|laidallinen|jalkio|gramofoni|"
    r"fonografi|äänipalkki|resonanssikieli|automaattisoitin|kansansoitin|soittorasia|"
    r"sopraano|sopranista|tenori|tenor buffo|basso buffo|baritoni|bassobaritoni|baritenori|altto$|kontra-altto|"
    r"haute-contre|subretti|lauluääni|naisääni|puhelaulu|"
    r"(^|\s)(idiofoni|membranofoni|aerofoni|kordofoni|elektrofoni)|fonit$|aerofonit|idiofonit|"
    r"^(kielisoitin|kielisoittimet|lyömäsoitin|puhallinsoitin|kosketinsoitin|jousisoitin|näppäilysoitin|sähkösoitin|"
    r"signaalisoitin|laattasoitin|viulusoittimet|vapaalehdykkäsoitin|ruokolehdykkäsoitin|yksilehdykkäinen ruokolehtisoitin|"
    r"kaksoisruokolehdykkäsoittimet|tuulikapselisoitin|kiinteärakenteinen kordofoni|varsiluuttu|vapaa-aerofoni|"
    r"kehykselliset näppäilyidiofonit|lastuidiofonit|levymäiset tai kammanmuotoiset näppäilyidiofonit|näppäilyidiofonit)$",
    re.I)


def lue(nimi):
    p = DATA / f"wd-{nimi}.json"
    return json.loads(p.read_text()) if p.exists() else []


# ---------------- Listat ----------------
LISTAT = {}          # lista -> [ {id, nimi, pop, al, tagit} ]


def lisaa_lista(lid, rivit):
    nahty, out = set(), []
    for r in rivit:
        r["al"] = list({nrm(a) for a in r["al"]} - {""})
    for r in sorted(rivit, key=lambda r: -r["pop"]):
        k = nrm(r["nimi"])
        if not k or k in nahty:
            continue
        nahty.add(k)
        out.append(r)
    # Tunniste on 32-bittinen, joten kymmenien tuhansien rivien listassa kaksi
    # nimeä voi saada saman. Vähemmän tunnettu saa silloin uuden.
    idt = set()
    for r in out:
        n = 0
        while r["id"] in idt:
            n += 1
            r["id"] = tunniste(f"{lid}:{nrm(r['nimi'])}:{n}")
        idt.add(r["id"])
    LISTAT[lid] = out


kat = json.load(open(JUURI / "katalogi.json"))
tilastot = koonti.hae([s["id"] for s in kat])
maine = defaultdict(float)
for s in kat:
    for a in re.split(r"\s+(?:&|feat\.?|ft\.?|x)\s+|,\s+", s["artist"]):
        maine[nrm(a)] += koonti.tunnettuus(tilastot.get(s["id"]), s.get("tier")) ** 2


def musiikki(e, taysi=15):
    """Wikipedia-kieliversiot kerrottuna sillä, kuinka paljon Wikidatassa on
    henkilön tai yhtyeen nimissä biisejä ja levyjä (sävellyksiä): yksi levytys
    ei tee Marilyn Monroesta tai Franz Beckenbauerista yleistä vastausta."""
    return e["s"] * (0.1 + 0.9 * min(1, e.get("w", 0) / taysi))


def sukunimi(e):
    """Henkilön sukunimi omaksi aliakseen ("Mozart", "Presley"), kun se on
    tarpeeksi pitkä ollakseen tunnistettava. Jos sama sukunimi on usealla,
    peli tulkitsee sen tunnetuimmaksi."""
    if e.get("t", "henkilo") == "yhtye":
        return []
    osat = re.sub(r"\s*\([^)]*\)", "", e["n"]).split()
    return [osat[-1]] if len(osat) >= 2 and len(osat[-1]) >= 5 else []


def wd_lista(lid, nimi, suodin=None, tagit=lambda e: [], pop=musiikki, henkilot=False):
    rivit = []
    for e in lue(nimi):
        if suodin and not suodin(e):
            continue
        rivit.append({"id": tunniste(f"{lid}:{e['q']}"), "nimi": e["n"], "pop": pop(e),
                      "al": aliakset(e["n"], e.get("a", []) + (sukunimi(e) if henkilot else [])), "tagit": tagit(e)})
    return rivit


# Suomalaiset artistit ja yhtyeet: Wikidata + HittiSpotin katalogin artistit.
suo = wd_lista("suomalaiset", "suomalaiset", tagit=lambda e: [e["t"]], henkilot=True,
               pop=lambda e: musiikki(e) + 20 * maine.get(nrm(e["n"]), 0))
tunnetut = {nrm(r["nimi"]) for r in suo} | {a for r in suo for a in r["al"]}
lisatyt = 0
for a, m in maine.items():
    if a and a not in tunnetut and m > 0.3:
        nimi = next((x for s in kat for x in re.split(r"\s+(?:&|feat\.?|ft\.?|x)\s+|,\s+", s["artist"]) if nrm(x) == a), a)
        suo.append({"id": tunniste(f"suomalaiset:{a}"), "nimi": nimi, "pop": 20 * m, "al": [], "tagit": []})
        lisatyt += 1
lisaa_lista("suomalaiset", suo)
print("suomalaiset", len(LISTAT["suomalaiset"]), "joista katalogista lisätty", lisatyt)

# Pitkä häntä pois: tuskin kukaan kirjoittaa henkilöä, jolla on kaksi
# kieliversiota eikä yhtään levytystä, ja lista on joka päivä ladattavana.
# Käsin korjattu kärki: Suomessa tutuimmat ulkomaiset yhtyeet, joita
# kieliversiomäärä aliarvioi (ABBA jäi B-puoleksi), ja muutama yliarvioitu.
ULK_KASIN = {"abba": 260, "queen": 255, "the beatles": 250, "metallica": 215, "the rolling stones": 205,
             "ac/dc": 200, "nirvana": 190, "u2": 190, "coldplay": 190, "pink floyd": 185, "led zeppelin": 180,
             "kiss": 175, "rammstein": 175, "iron maiden": 175, "guns n' roses": 175, "bon jovi": 170,
             "linkin park": 170, "roxette": 165, "imagine dragons": 160, "red hot chili peppers": 160,
             "green day": 155, "europe": 150, "carpenters": 100, "paramore": 95, "motorhead": 110}
ULK_KASIN = {nrm(k): v for k, v in ULK_KASIN.items()}
ulk = wd_lista("ulkomaiset", "ulkomaiset", suodin=lambda e: e["s"] > 2 or e.get("w", 0) > 0, henkilot=True,
               tagit=lambda e: [e["t"], *e.get("m", [])])
for r in ulk:
    if "yhtye" in r["tagit"] and nrm(r["nimi"]) in ULK_KASIN:
        r["pop"] = ULK_KASIN[nrm(r["nimi"])]
lisaa_lista("ulkomaiset", ulk)
lisaa_lista("soittimet", wd_lista("soittimet", "soittimet", suodin=lambda e: not SOITIN_POIS.search(e["n"]),
                                  tagit=lambda e: e.get("laji", [])))
# Musiikkityylit: Wikidatan kieliversiomäärä painottaa maailmalla tunnettuja
# (flamenco, samba) suomalaisten tuttujen (iskelmä, humppa) ohi. Tutuimmille
# annetaan suosio käsin, ja yleiset kirjoitusasut lisätään aliaksiksi.
TUTUT_TYYLIT = {"rock": 200, "popmusiikki": 190, "rap": 160, "metallimusiikki": 150, "jazz": 150,
                "punk rock": 130, "iskelmämusiikki": 130, "blues": 120, "länsimainen taidemusiikki": 110,
                "heavy metal": 110, "reggae": 100, "country": 100, "tango": 90, "disko": 90, "tekno": 90,
                "kansanmusiikki": 80, "ooppera": 80, "humppa": 80, "soul": 70, "rock and roll": 70, "hard rock": 70,
                "funk": 60, "house": 60, "rhythm and blues": 60, "elektroninen musiikki": 60, "gospel": 50, "ska": 50,
                "grunge": 50, "trance": 50, "black metal": 50, "death metal": 50, "indie rock": 50, "emo": 40,
                "dubstep": 40, "swing": 40, "valssi": 40, "jenkka": 30}
LISA_ALIAKSET = {"punk rock": ["punk", "punkrock", "punk-rock"], "rap": ["hiphop", "hip hop", "hip-hop", "räppi"],
                 "kansanmusiikki": ["folk", "folkmusiikki"], "indie rock": ["indie"], "metallimusiikki": ["metalli", "metal", "hevi", "heavy"],
                 "iskelmämusiikki": ["iskelmä", "schlager"], "länsimainen taidemusiikki": ["klassinen", "klassinen musiikki"],
                 "country": ["kantri"], "elektroninen musiikki": ["elektroninen", "elektro"]}
TUTUT_TYYLIT_N = {nrm(k): v for k, v in TUTUT_TYYLIT.items()}
LISA_N = {nrm(k): v for k, v in LISA_ALIAKSET.items()}
genret = wd_lista("genret", "genret")
for r in genret:
    n = nrm(r["nimi"])
    r["pop"] = TUTUT_TYYLIT_N.get(n, r["pop"])
    r["al"] = sorted(set(r["al"]) | {nrm(a) for a in LISA_N.get(n, [])})
# Tutut tyylit, jotka puuttuvat Wikidatan haulta (punk rockilta puuttuu
# Wikidatassa nimi kaikilla kielillä), lisätään käsin.
loytyy = {nrm(r["nimi"]) for r in genret}
for nimi, pop in TUTUT_TYYLIT.items():
    if nrm(nimi) not in loytyy:
        genret.append({"id": tunniste(f"genret:{nrm(nimi)}"), "nimi": nimi, "pop": pop,
                       "al": sorted({nrm(a) for a in LISA_ALIAKSET.get(nimi, [])}), "tagit": []})
        print("musiikkityyli lisätty käsin:", nimi)

# Käsin lisätty kirjoitusasu voittaa samannimisen vähäisen kohteen: "punk"
# on punk rock eikä Wikidatan pieni "punk"-kohde.
varatut = {nrm(a) for v in LISA_ALIAKSET.values() for a in v}
genret = [r for r in genret if nrm(r["nimi"]) not in varatut or nrm(r["nimi"]) in TUTUT_TYYLIT_N]
lisaa_lista("genret", genret)
lisaa_lista("saveltajat", wd_lista("saveltajat", "saveltajat", suodin=lambda e: e["s"] > 2 or e.get("w", 0) > 0, henkilot=True,
                                   tagit=lambda e: e.get("m", []) + ([] if "Q33" in e.get("m", []) else ["ulk"]),
                                   pop=lambda e: musiikki(e, 30)))

# Pienet listat pankki.py:ltä (euroviisut, Vain elämää, artistien biisit).
PIENET = {"euroviisut": "euroviisut", "vainelamaa": "vainelamaa"}
pankki = json.loads((DATA / "pankki.json").read_text())
for q in pankki:
    if q["id"] in PIENET or q["id"].startswith("artisti-"):
        lid = PIENET.get(q["id"], q["id"].replace("artisti-", "biisit-"))
        lisaa_lista(lid, [{"id": tunniste(f"{lid}:{nrm(x['n'])}"), "nimi": x["n"], "pop": x["o"],
                           "al": [a for a in x["a"] if a != nrm(x["n"])], "tagit": []} for x in q["vastaukset"]])

# ---------------- Kysymykset ----------------
MAAT = {"ruotsalainen": "Q34", "norjalainen": "Q20", "tanskalainen": "Q35", "brittiläinen": "Q145",
        "yhdysvaltalainen": "Q30", "saksalainen": "Q183", "ranskalainen": "Q142", "italialainen": "Q38",
        "kanadalainen": "Q16", "venäläinen": "Q159", "itävaltalainen": "Q40", "irlantilainen": "Q27",
        "australialainen": "Q408", "virolainen": "Q191"}
K = []


def kys(paikka, kid, teksti, lista, tagit=(), alku=None, sana=None):
    K.append({"id": kid, "k": teksti, "l": lista, "p": paikka,
              "e": {k: v for k, v in (("t", [list(t) for t in tagit]), ("a", alku), ("s", sana)) if v}})


def kirjain(lista, paikka, kuvaus, kirjaimet):
    for x in kirjaimet:
        kys(paikka, f"{lista}-alku-{x}", f"Nimeä {kuvaus}, jonka nimi alkaa {x.upper()}-kirjaimella", lista, alku=x)


# 1 suomalaiset
kys(1, "suomalainen-yhtye", "Nimeä suomalainen yhtye", "suomalaiset", [["yhtye"]])
kys(1, "suomalainen-naisartisti", "Nimeä suomalainen naisartisti", "suomalaiset", [["nainen"]])
kys(1, "suomalainen-miesartisti", "Nimeä suomalainen miesartisti", "suomalaiset", [["mies"]])
kys(1, "suomalainen-artisti", "Nimeä suomalainen artisti tai yhtye", "suomalaiset")
kys(1, "euroviisut", "Nimeä Suomen euroviisuedustaja", "euroviisut")
kys(1, "vainelamaa", "Nimeä artisti, joka on ollut Vain elämää -ohjelmassa", "vainelamaa")
kirjain("suomalaiset", 1, "suomalainen artisti tai yhtye", "kms")
# 2 ulkomaiset
kys(2, "ulkomainen-yhtye", "Nimeä ulkomainen yhtye", "ulkomaiset", [["yhtye"]])
kys(2, "ulkomainen-naisartisti", "Nimeä ulkomainen naisartisti", "ulkomaiset", [["nainen"]])
kys(2, "ulkomainen-miesartisti", "Nimeä ulkomainen miesartisti", "ulkomaiset", [["mies"]])
kys(2, "ruotsalainen-artisti", "Nimeä ruotsalainen artisti tai yhtye", "ulkomaiset", [[MAAT["ruotsalainen"]]])
kys(2, "brittilainen-yhtye", "Nimeä brittiläinen yhtye", "ulkomaiset", [["yhtye"], [MAAT["brittiläinen"]]])
kys(2, "yhdysvaltalainen-naisartisti", "Nimeä yhdysvaltalainen naisartisti", "ulkomaiset", [["nainen"], [MAAT["yhdysvaltalainen"]]])
kys(2, "pohjoismainen-artisti", "Nimeä ruotsalainen, norjalainen, tanskalainen tai islantilainen artisti tai yhtye",
    "ulkomaiset", [["Q34", "Q20", "Q35", "Q189"]])
kys(2, "saksalainen-artisti", "Nimeä saksalainen artisti tai yhtye", "ulkomaiset", [[MAAT["saksalainen"]]])
# 3 soittimet
kys(3, "soitin", "Nimeä soitin", "soittimet")
kys(3, "kielisoitin", "Nimeä kielisoitin", "soittimet", [["kieli"]])
kys(3, "puhallinsoitin", "Nimeä puhallinsoitin", "soittimet", [["puhallin"]])
kys(3, "lyomasoitin", "Nimeä lyömäsoitin", "soittimet", [["lyomä"]])
kys(3, "kosketinsoitin", "Nimeä kosketinsoitin", "soittimet", [["kosketin"]])
kirjain("soittimet", 3, "soitin", "kbt")
# 4 artistien biisit
for lid in sorted(l for l in LISTAT if l.startswith("biisit-")):
    q = next(x for x in pankki if x["id"] == lid.replace("biisit-", "artisti-"))
    kys(4, lid, q["kysymys"], lid)
    K[-1]["r"] = 0      # käsin valitut 25 tunnettua artistia
# 5 musiikkityylit
kys(5, "musiikkityyli", "Nimeä musiikkityyli", "genret")
kys(5, "rock-tyyli", "Nimeä musiikkityyli, jonka nimessä on sana rock", "genret", sana="rock")
kys(5, "metal-tyyli", "Nimeä musiikkityyli, jonka nimessä on sana metal", "genret", sana="metal")
kys(5, "pop-tyyli", "Nimeä musiikkityyli, jonka nimessä on sana pop", "genret", sana="pop")
kirjain("genret", 5, "musiikkityyli", "bfps")
# 6 säveltäjät
kys(6, "saveltaja", "Nimeä säveltäjä", "saveltajat")
kys(6, "suomalainen-saveltaja", "Nimeä suomalainen säveltäjä", "saveltajat", [["Q33"]])
kys(6, "ulkomainen-saveltaja", "Nimeä ulkomainen säveltäjä", "saveltajat", [["ulk"]])
for maa in ("saksalainen", "italialainen", "ranskalainen", "venäläinen", "itävaltalainen"):
    kys(6, f"{maa.replace('ä', 'a')}-saveltaja", f"Nimeä {maa} säveltäjä", "saveltajat", [[MAAT[maa]]])
# 7 kirjaimet sekaisin
kirjain("ulkomaiset", 7, "ulkomainen artisti tai yhtye", "abmst")
kirjain("suomalaiset", 7, "suomalainen artisti tai yhtye", "ahjlprtv")


# ---------------- Keruut (KERAYS.md) ----------------
# Agenttien ja skriptien keruutiedostot: data/kerays/<aihe>.json.
PAIKAT = ["suomi", "maailma", "biisit", "lajit", "klassinen", "tapahtumat", "kirjain"]
NUMERO = {1: "suomi", 2: "maailma", 3: "lajit", 4: "biisit", 5: "lajit", 6: "klassinen", 7: "kirjain"}
for q in K:
    q["p"] = "tapahtumat" if q["id"] in ("euroviisut", "vainelamaa") else NUMERO[q["p"]]
# Biisipaikan tunnettuusjärjestys: keruut käsittelivät artistit tunnetuimmasta
# alkaen, joten kysymyksen sija tiedostossa on artistin sija. Suomalaiset
# painavat enemmän kuin ulkomaiset. Albumikysymykset vain tunnetuimmille.
SIJAKERROIN = {"biisit-suomi.json": 1.0, "biisit-maailma.json": 1.6}
ALBUMIT_ENINTAAN = 40
# Keruiden käsin tarkistetut korjaukset: virheelliset kysymykset pois ja
# kärkipään oudot vastaukset alas (lista, nimi) -> suosio.
KERAYS_POIS = {"klassinen-ooppera-fr", "klassinen-ooppera-de", "klassinen-ooppera-uk", "klassinen-ooppera-us",
               "klassinen-ooppera-cz", "tapahtumat-vainelamaa", "klassinen-kapellimestari-nainen", "klassinen-sav-belgialainen",
               # iät vanhenevat ja puolisoita ei tiedä kukaan
               "kisat-juontaja", "teema-voimaballadi", "teema-urheilubiisi", "teema-diskobiisi", "teema-haabiisi", "ulkom-yhden-hitin-ihme", "arki-disneylaulu",  # laulut-elo-disney on sama laajempana
               "ihmiset-yli80", "ihmiset-puoliso", "ihmiset-laulaja-yhtyeessa"}
KERAYS_SUOSIO = {("klassinen-teokset-mozart", "Land der Berge"): 1, ("klassinen-teokset-mozart", "Land am Strome"): 1}
KOODI = (HAK / "nimet.py").read_bytes() + re.search(rb"def tunniste.*?# -{5,} Listat.*?LISTAT\[lid\] = out", (HAK / "tee_peli.py").read_bytes(), re.S)[0]
KESKEN = set()      # keräys on vielä työn alla, ei peliin
for polku in sorted((DATA / "kerays").glob("*.json")):
    if polku.name in KESKEN:
        continue
    raaka = polku.read_bytes()
    d = json.loads(raaka)
    # Valmiiksi normalisoidut listat välimuistista, avaimena tiedoston sisältö
    # ja rakennuskoodi. Rakennus lyhenee yli puoleen.
    muisti = HAK / "valimuisti" / f"listat-{polku.stem}.pickle"
    avain = hashlib.sha1(raaka + KOODI).hexdigest()
    valmiit, uutta = {}, False
    if muisti.exists():
        tallessa = pickle.loads(muisti.read_bytes())
        if tallessa[0] == avain:
            valmiit = tallessa[1]
    d["kysymykset"] = [q for q in d["kysymykset"] if q["id"] not in KERAYS_POIS]
    for lid, rivit in d["listat"].items():
        for r in rivit:
            # Edesmennyt Robin on Esa Simonen, ei Robin Packalen.
            if polku.name == "ihmiset.json" and r["n"] == "Robin" and "Esa Simonen" in r.get("a", []):
                r["n"], r["s"] = "Robin (Esa Simonen)", 8
                r["a"] = [*r["a"], "Robin"]
            if (lid, r.get("n")) in KERAYS_SUOSIO:
                r["s"] = KERAYS_SUOSIO[(lid, r["n"])]
    for lid, rivit in d["listat"].items():
        if lid in LISTAT and not lid.startswith("biisit-"):
            print("VAROITUS: lista kahdesti, jälkimmäinen ohitetaan:", lid, polku.name)
            continue
        # Keruun biisilista korvaa vanhan pankki.py:n listan (laajempi).
        if lid in valmiit:
            LISTAT[lid] = valmiit[lid]
            continue
        lisaa_lista(lid, [{"id": tunniste(f"{lid}:{nrm(r['n'])}"), "nimi": r["n"], "pop": float(r["s"]),
                           "al": aliakset(r["n"], r.get("a", [])), "tagit": list(r.get("t", []))}
                          for r in rivit if nrm(r.get("n", "")) and r.get("s", 0) > 0])
        valmiit[lid] = LISTAT[lid]
        uutta = True
    if uutta:
        muisti.parent.mkdir(exist_ok=True)
        muisti.write_bytes(pickle.dumps((avain, valmiit), protocol=5))
    ennen = {q["id"] for q in K}
    for q in d["kysymykset"]:
        if q["id"] in ennen:
            print("VAROITUS: kysymys kahdesti, jälkimmäinen ohitetaan:", q["id"], polku.name)
            continue
        # Sama kysymysteksti kuin vanhassa: keruun lista on kattavampi, se korvaa.
        # Paitsi suomalaiset: vanhassa listassa ovat myös HittiSpotin artistit.
        if any(x["k"] == q["k"] and x["p"] == "suomi" for x in K):
            continue
        vanha = [x for x in K if x["k"] == q["k"] and x["p"] != "biisit"]
        for x in vanha:
            K.remove(x)
            ennen.discard(x["id"])
            print("korvattu:", x["id"], "->", q["id"])
        e = dict(q.get("e", {}))
        if e.get("s"):
            e["s"] = nrm(e["s"])
        sija = None
        if polku.name == "albumit.json":
            # Albumikeruu tunnetuimmasta artistista alkaen: harvemmin kuin biisit.
            sija = round(d["kysymykset"].index(q) * 2 + 60, 1)
        elif polku.name in SIJAKERROIN:
            sija = round(d["kysymykset"].index(q) * SIJAKERROIN[polku.name], 1)
            if "albumi" in q["k"]:
                if sija > ALBUMIT_ENINTAAN:
                    continue
                sija = round(sija * 3 + 60, 1)    # albumit biisejä vaikeampia: harvemmin
        K.append({"id": q["id"], "k": q["k"], "l": q["l"], "p": q["p"], "e": e, **({"v": 1} if q.get("vajaa") else {}), **({"albumi": 1} if q.get("albumi") else {}),
                  **({"r": sija} if sija is not None else {})})
        ennen.add(q["id"])
    print("keruu", polku.name, len(d["listat"]), "listaa", len(d["kysymykset"]), "kysymystä")

# Lajit-keruun siivottu tyylilista korvaa Wikidatan raakalistan (siinä oli
# muotoja ja termejä kuten fuuga). Vanha "Nimeä musiikkityyli" on keruussa.
if "lajit-tyylit" in LISTAT:
    K[:] = [q for q in K if q["id"] != "musiikkityyli"]
    for q in K:
        if q["l"] == "genret":
            q["l"] = "lajit-tyylit"
    del LISTAT["genret"]


# Liian erikoiset kysymykset pois: tavallisen pelaajan pitää keksiä heti
# useita vastauksia. Säännöt kysymystekstin mukaan (ei koske biisejä).
TUTUT_MAAT = ("ruotsalainen|norjalainen|tanskalainen|islantilainen|brittiläinen|irlantilainen|yhdysvaltalainen|"
              "saksalainen|ranskalainen|italialainen|espanjalainen|kanadalainen|australialainen|jamaikalainen|"
              "eteläkorealainen")
TUTUT_TYYLIT_K = ("metalliyhtye|heavy metal -yhtye|thrash metal -yhtye|räppäri|naisräppäri|hiphop-yhtye|jazzmuusikko|"
                  "punkyhtye|kantriartisti|reggae-artisti|grunge-yhtye|K-pop-yhtye|bluesmuusikko|soul-artisti|"
                  "disko-artisti|DJ|hard rock -yhtye|poikabändi|tyttöbändi|kitaristi|rumpali|laulaja-lauluntekijä|"
                  "eurodance-artisti|rock and roll -artisti|EDM-artisti|R&B-artisti")
SALLITUT = [
    # tapahtumat
    r"Vain elämää", r"^Nimeä Euroviisujen voittaja", r"^Nimeä euroviisujen voittajakappale$",
    r"^Nimeä maa, joka on osallistunut Euroviisuihin$", r"^Nimeä euroviisu(kappale|esiintyjä)$",
    r"Euroviisuissa kolmen parhaan", r"^Nimeä (19[89]0|20[0-2]0)-luvu(n euroviisukappale|lla Euroviisuissa)",
    r"^Nimeä (suomen|ruotsin)kielinen euroviisukappale$", r"^Nimeä (Suomen|Ruotsin) euroviisu",
    r"^Nimeä (Emma|Grammy)-palkittu (artisti tai yhtye|yhtye|naisartisti|miesartisti|kappale)$",
    r"^Nimeä (suomalainen|ulkomainen) musiikkifestivaali$", r"^Nimeä levy-yhtiö$", r"^Nimeä UMK:ssa",
    r"^Nimeä Suomen Idolsin finalisti$", r"^Nimeä Masked Singer Suomessa",
    r"^Nimeä elokuvasäveltäjä$", r"^Nimeä Oscar-palkittu elokuvalaulu$", r"^Nimeä musikaali$",
    # klassinen
    r"^Nimeä (suomalainen |ulkomainen )?säveltäjä$", r"^Nimeä (ooppera|baletti)$",
    r"^Nimeä (suomalainen )?oopperalaulaja$",
    r"^Nimeä suomalainen kapellimestari$",
    # maailma
    r"^Nimeä ulkomainen (yhtye|naisartisti|miesartisti)$",
    r"^Nimeä (ruotsalainen|brittiläinen|yhdysvaltalainen) (artisti tai yhtye|yhtye|naisartisti|miesartisti)$",
    r"^Nimeä (saksalainen|norjalainen) yhtye$", rf"^Nimeä ({TUTUT_MAAT}) artisti tai yhtye$",
    r"^Nimeä ruotsalainen, norjalainen, tanskalainen tai islantilainen artisti tai yhtye$",
    r"^Nimeä 19[6-9]0-luvulla aloittanut (brittiyhtye|yhdysvaltalainen yhtye)$",
    rf"^Nimeä ({TUTUT_TYYLIT_K})$",
    # suomi
    r"^Nimeä suomalainen (artisti tai yhtye|yhtye|naisartisti|miesartisti)$",
    r"^Nimeä suomalainen (metalliyhtye|räppäri|hiphop-yhtye|punkyhtye|DJ|iskelmälaulaja|kitaristi|"
    r"laulaja-lauluntekijä|rumpali|duo)$",
    r"^Nimeä (helsinkiläinen|tamperelainen|turkulainen|oululainen) (artisti tai yhtye|yhtye)$",
    r"listaykkös", r"jonka nimi alkaa [A-ZÅÄÖ]-kirjaimella$",
    # lajit
    r"^Nimeä (kieli|puhallin|lyömä|kosketin|vaski)?soitin$", r"^Nimeä sinfoniaorkesterin soitin$",
    r"^Nimeä musiikkityyli", r"^Nimeä (rockin|metallin) alalaji$", r"^Nimeä elektronisen musiikin tyyli$",
    r"^Nimeä (pari)?tanssi$", r"^Nimeä lauluäänen tyyppi$", r"^Nimeä musiikin tempomerkintä$",
]
SALLITUT_RE = re.compile("|".join(f"(?:{s})" for s in SALLITUT))
ennen_karsintaa = len(K)
# Biiseissä vain tunnetuimmat artistit. Ulkomaisten keruun järjestys on
# maailmanlaajuinen (Wikipedia), joten ulkomaisille käsin valittu lista
# artisteista, jotka suomalainen pelaaja tuntee. Albumeita vain kärjestä.
TUTUT_ULKOMAISET = set("""michael-jackson elvis-presley shakira the-beatles madonna lady-gaga taylor-swift abba
metallica celine-dion the-rolling-stones queen miley-cyrus whitney-houston amy-winehouse britney-spears rihanna
beyonce jennifer-lopez lana-del-rey avril-lavigne adele justin-bieber selena-gomez eminem bob-marley ariana-grande
katy-perry pink-floyd billie-eilish mariah-carey bts kylie-minogue led-zeppelin elton-john linkin-park dua-lipa u2
nirvana tina-turner blackpink prince iron-maiden bruno-mars ozzy-osbourne george-michael red-hot-chili-peppers
coldplay ac-dc one-direction ed-sheeran enrique-iglesias guns-n-roses rammstein green-day bryan-adams
robbie-williams pink phil-collins avicii drake olivia-rodrigo sabrina-carpenter bon-jovi kiss aerosmith
harry-styles sia spice-girls oasis maroon-5 maneskin backstreet-boys evanescence the-weeknd bee-gees
shawn-mendes blink-182 james-blunt eros-ramazzotti calvin-harris zara-larsson alan-walker sam-smith doja-cat
foo-fighters nickelback limp-bizkit snoop-dogg david-bowie frank-sinatra elvis 50-cent black-eyed-peas
basshunter scorpions modern-talking slipknot daft-punk-pharrell-williams-j arctic-monkeys the-killers
bad-bunny charli-xcx teddy-swims chris-brown kanye-west""".split())
ALBUMIT_TUTUT = ("Queenin", "The Beatlesin", "Metallican", "ABBA:n", "Madonnan", "Eppu Normaalin", "J. Karjalaisen",
                 "Popedan", "Leevi and the Leavingsin", "Nightwishin", "Apulannan", "Cheekin", "HIMin")
# Helppouden mukaan kerätyt keruut (laulut, biisinimet, arki, tutut artistit)
# menevät sellaisinaan; niiden agentit ohjeistettiin tekemään vain helppoja.
HELPOT = ("laulut-", "nimet-", "arki-", "tutut-", "hitit-", "artnimi-", "ihmiset-", "perinne-", "suomart-", "teema-", "levyt-", "kisat-", "ulkom-", "sanat-", "yhtye-", "paikat-", "sanat2-", "uudet-", "tilanne-", "r8-", "s8-")
# Tutut-keruusta pois artistit, joita harva suomalainen tuntee.
TUTUT_POIS = ("Three Days Gracen", "Skilletin", "Powerwolfin", "Noah Kahanin", "Gracie Abramsin", "Bring Me the Horizonin",
              "Snow Patrolin", "Journeyn", "Whitesnaken", "Def Leppardin", "Status Quon", "Cliff Richardin", "Neil Diamondin",
              "Darinin", "Blurin", "Kings of Leonin", "Tove Lon", "Halseyn", "Hozierin", "The Scriptin", "Fall Out Boyn",
              "Panic! at the Discon", "Olly Mursin", "Travis Scottin", "Electric Light Orchestran", "5 Seconds of Summerin",
              "Culture Clubin", "Van Halenin", "Ne-Yon", "Little Mixin", "Take Thatin", "Westlifen", "No Doubtin",
              "George Ezran", "ZZ Topin", "Marilyn Mansonin", "Pauli Hanhiniemen", "John Legendin", "Jason Derulon",
              "Clean Banditin", "Anne-Marien", "Tate McRaen", "The Offspringin")
# Suomalaiset, jotka jäävät tunnistustilaston rajan alle mutta jotka tunnetaan laajasti.
SUOMALAISET_LISAKSI = set("""ultra-bra danny nelja-ruusua kolmas-nainen mamba laura-voutilainen irina agents egotrippi
pete-parkkonen hanna-pakarinen johanna-kurkela pate-mustajarvi frobelin-palikat terasbetoni pave-maijanen meiju-suvas
leningrad-cowboys eino-gron bess kwan benjamin ari-koivunen lord-est tauski pikku-g reino-nordin don-huonot fintelligens
tommi-lantinen tuure-boelius jesse-kaikuranta raptori movetron aikakone stam1na kotiteollisuus cmx ismo-alanko sielun-veljet
samuli-putro hevisaurus mirella costee maustetytot lapinlahden-linnut reijo-taipale fredi markku-aro arja-koriseva raappana
uniikki stig kasmir turmion-katilot viikate antti-ketonen joel-hallikainen anna-hanski vesterinen-yhtyeineen
jope-ruonansuu""".split())
def tuttu_biisi(q):
    if q["id"].startswith(HELPOT):
        return not any(q["k"] == f"Nimeä {n} biisi" for n in TUTUT_POIS)
    if q["l"].startswith("biisit-") and q["l"][7:] in SUOMALAISET_LISAKSI and "albumi" not in q["k"]:
        return True
    if "albumi" in q["k"]:
        return any(f"Nimeä {n} " in q["k"] for n in ALBUMIT_TUTUT)
    if q["l"].startswith("bm-"):
        return q["l"][3:] in TUTUT_ULKOMAISET and ("albumi" not in q["k"] or q.get("r", 9999) <= 60)
    r = q.get("r", 9999)
    return r <= 120
K[:] = [q for q in K if (q["id"].startswith(HELPOT) and q["p"] != "biisit") or (tuttu_biisi(q) if q["p"] == "biisit" else bool(SALLITUT_RE.search(q["k"])))]
# Sama artisti sekä "albumi" että "studioalbumi": vain jälkimmäinen.
# Sama biisikysymys kahdesta keruusta: laajempi lista jää.
_paras = {}
for q in K:
    vanha = _paras.get(q["k"])
    if vanha is None or len(LISTAT[q["l"]]) > len(LISTAT[vanha["l"]]):
        _paras[q["k"]] = q
K[:] = [q for q in K if _paras[q["k"]] is q]
# Kirjainkysymyksiä olisi liikaa: "artisti alkaen A" riittää, eikä samaa
# kysytä erikseen ulkomaisista, naisista ja miehistä. Muutama kysymys on
# vaikea ilman alan harrastusta.
LIIKAA = re.compile(r"^(ulkomaiset-alku-|suomi-(nainen|mies)-alku-|suomi-ykkos(single|albumi)(-yhtye|-nainen|-mies)?$|suomi-ykkosalbumi-ulkomainen$|thrash-yhtye$|lajit-tempo$|levyt-(live|nimikko|suomiyhtye|2020|1970|suomi-1980|suomimetalli)$|suomalainen-kapellimestari$)")
K[:] = [q for q in K if not LIIKAA.match(q["id"])]
# Käsin tarkistetut taivutukset: keruu kiersi epävarmat muodolla "biisi, jonka
# esittää X" ja taivutti osan monisanaisista nimistä väärin.
JONKA = {
    "Tina Turner": "Tina Turnerin", "Daft Punk, Pharrell Williams & Nile Rodgers": "Daft Punkin", "Charli XCX": "Charli XCX:n",
    "Kirka": "Kirkan", "Kuumaa": "Kuumaa-yhtyeen", "Ares": "Areksen", "Darude": "Daruden", "Sunrise Avenue": "Sunrise Avenuen",
    "Lauri Tähkä": "Lauri Tähkän", "Jukka Poika": "Jukka Pojan", "Kikka": "Kikan", "Pyhimys": "Pyhimyksen",
    "The 69 Eyes": "The 69 Eyesin", "Saara Aalto": "Saara Aallon", "Michael Monroe": "Michael Monroen",
    "Miljoonasade": "Miljoonasateen", "Olavi Uusivirta": "Olavi Uusivirran", "Uniikki": "Uniikin",
    "Reijo Taipale": "Reijo Taipaleen", "Egotrippi": "Egotripin", "Ismo Alanko": "Ismo Alangon", "Aikakone": "Aikakoneen",
    "Hevisaurus": "Hevisauruksen", "Jesse Kaikuranta": "Jesse Kaikurannan",
}
GENETIIVI = {
    "Kolmas Naisen": "Kolmannen Naisen", "Vesterinen Yhtyeineenin": "Vesterinen yhtyeineen -yhtyeen",
    "Maustetytötin": "Maustetyttöjen", "Sielun Veljetin": "Sielun Veljien", "Fröbelin Palikatin": "Fröbelin Palikoiden",
    "Turmion Kätilötin": "Turmion Kätilöiden", "Don Huonotin": "Don Huonojen", "Pikku Gin": "Pikku G:n",
    "Neljä Ruusuan": "Neljän Ruusun", "iben": "Iben", "costeen": "Costeen", "Amorphisin": "Amorphiksen",
    "Abreun": "Anna Abreun", "*NSYNCin": "NSYNCin", "Pinkin": "P!nkin", "a-han": "a-ha:n", "ABBA:n": "ABBAn",
}
for q in K:
    m = re.match(r"^Nimeä (biisi|albumi), jonka esittää (.+)$", q["k"])
    if m and m[2] in JONKA:
        q["k"] = f"Nimeä {JONKA[m[2]]} {m[1]}"
    m = re.match(r"^Nimeä (.+) (biisi|albumi|studioalbumi)$", q["k"])
    if m and m[1] in GENETIIVI:
        q["k"] = f"Nimeä {GENETIIVI[m[1]]} {m[2]}"
_jaljella = [q["k"] for q in K if "jonka esittää" in q["k"]]
if _jaljella:
    print("taivuttamatta:", _jaljella)
_studio = {q["k"].replace(" studioalbumi", " albumi") for q in K if q["k"].endswith(" studioalbumi")}
K[:] = [q for q in K if not (q["k"].endswith(" albumi") and q["k"] in _studio)]
print("karsittu liian erikoisia:", ennen_karsintaa - len(K))


def tayttaa(r, e):
    tagit = r["tagit"]
    if any(not any(t in tagit for t in ryhma) for ryhma in e.get("t", [])):
        return False
    if not e.get("a") and not e.get("s"):
        return True
    n = nrm(r["nimi"])
    # T-kirjaimella käy myös The Weeknd, W-kirjaimella Weeknd.
    if e.get("a") and not n.startswith(e["a"]) and not re.sub(r"^the ", "", n).startswith(e["a"]):
        return False
    if e.get("s") and e["s"] not in n:
        return False
    return True


def sijataulukko(pop):
    """Suosio -> sija kysymyksen sopivien joukossa: [[sijat], [suosiot]].
    Tasoissa olevat saavat sijojensa geometrisen keskiarvon, koska vastaukset
    painottuvat ryhmän alkupäähän. Noin 25 pistettä riittää, väli
    arvataan palvelimella (palvelin/harvinainen.js, sija)."""
    maarat = sorted(Counter(pop).items(), reverse=True)
    sijat, arvot, ohi = [], [], 0
    for i, (p, n) in enumerate(maarat):
        s = ((ohi + 1) * (ohi + n)) ** 0.5
        ohi += n
        if not sijat or s <= 5 or s >= sijat[-1] * 1.3 or i == len(maarat) - 1:
            sijat.append(round(s, 1) if s % 1 else int(s))
            arvot.append(p)
    return [sijat, arvot]


def pyorista(p):
    return round(p, 4) if p < 10 else round(p, 1)


import shutil
if ULOS.exists():
    shutil.rmtree(ULOS)
ULOS.mkdir(parents=True)
# HittiSpotin oman kappaleluettelon biisit kelpaavat aina artistinsa biisiksi.
_lisatty = 0
for s in kat:
    nimi = re.sub(r"\s*[\(\[].*?[\)\]]", "", s["title"]).strip()
    if not nrm(nimi):
        continue
    for a in re.split(r"\s+(?:&|feat\.?|ft\.?|x)\s+|,\s+", s["artist"]):
        for lid in (f"{alku}-{slug(a)}" for alku in ("biisit", "bm", "tutut")):
            rivit = LISTAT.get(lid)
            if not rivit or any(nrm(nimi) == x for r in rivit for x in [nrm(r["nimi"]), *r["al"]]):
                continue
            rivit.append({"id": tunniste(f"{lid}:{nrm(nimi)}"), "nimi": nimi, "al": [], "tagit": [],
                          "pop": sorted(r["pop"] for r in rivit)[len(rivit) // 2]})
            _lisatty += 1
print("kappaleluettelosta lisätty:", _lisatty)

# Tutut lempinimet ja pelkät etu- tai sukunimet menevät aina sille, jota
# suomalainen pelaaja tarkoittaa: "elvis" ei ole Roméo Elvis eikä "irwin"
# Bill Irwin. Muilta sama alias poistetaan.
LEMPINIMET = {
    "elvis": "Elvis Presley", "beethoven": "Ludwig van Beethoven", "mozart": "Wolfgang Amadeus Mozart",
    "bach": "Johann Sebastian Bach", "irwin": "Irwin Goodman", "juice": "Juice Leskinen", "leskinen": "Juice Leskinen",
    "stones": "The Rolling Stones", "rollarit": "The Rolling Stones", "ozzy": "Ozzy Osbourne", "britney": "Britney Spears",
    "aha": "a-ha", "mj": "Michael Jackson", "leevit": "Leevi and the Leavings", "leevi": "Leevi and the Leavings",
    "vesku": "Vesa-Matti Loiri", "loiri": "Vesa-Matti Loiri", "gnr": "Guns N' Roses", "guns n roses": "Guns N' Roses",
    "guns and roses": "Guns N' Roses", "guns": "Guns N' Roses", "haloo": "Haloo Helsinki!", "whitney": "Whitney Houston",
    "celine": "Céline Dion", "mariah": "Mariah Carey", "miley": "Miley Cyrus", "selena gomes": "Selena Gomez",
    "ariana": "Ariana Grande", "billie": "Billie Eilish", "eilish": "Billie Eilish", "bieber": "Justin Bieber",
    "gaga": "Lady Gaga", "taylor": "Taylor Swift", "swift": "Taylor Swift", "jlo": "Jennifer Lopez", "j lo": "Jennifer Lopez",
    "lana": "Lana Del Rey", "dua": "Dua Lipa", "freddie": "Freddie Mercury", "mercury": "Freddie Mercury",
    "jimi": "Jimi Hendrix", "hendrix": "Jimi Hendrix", "cobain": "Kurt Cobain", "kurt": "Kurt Cobain",
    "amy": "Amy Winehouse", "winehouse": "Amy Winehouse", "springsteen": "Bruce Springsteen", "bruce": "Bruce Springsteen",
    "manson": "Marilyn Manson", "tupac": "Tupac Shakur", "2pac": "Tupac Shakur", "jennie": "Jennie Kim", "carola": "Carola Häggkvist", "2 pac": "Tupac Shakur", "biggie": "The Notorious B.I.G.", "floyd": "Pink Floyd",
    "zeppelin": "Led Zeppelin", "led zeppelin": "Led Zeppelin", "maiden": "Iron Maiden", "sabbath": "Black Sabbath",
    "chili peppers": "Red Hot Chili Peppers", "rhcp": "Red Hot Chili Peppers", "weeknd": "The Weeknd",
    "depeche": "Depeche Mode", "spaissarit": "Spice Girls", "bakkarit": "Backstreet Boys", "biitlesit": "The Beatles",
    "beatlesit": "The Beatles", "remu": "Remu Aaltonen", "ismo": "Ismo Alanko", "jope": "Jope Ruonansuu",
    "pate": "Pate Mustajärvi", "badding": "Rauli Badding Somerjoki", "robin": "Robin Packalen", "hietala": "Marko Hietala",
    "ylonen": "Lauri Ylönen", "valo": "Ville Valo", "holopainen": "Tuomas Holopainen", "tarja": "Tarja Turunen",
    "turunen": "Tarja Turunen", "arja": "Arja Koriseva", "koriseva": "Arja Koriseva", "katri": "Katri Helena",
    "marion": "Marion Rung", "sting": "Sting", "madonna": "Madonna", "prince": "Prince", "cher": "Cher", "sia": "Sia",
    "adele": "Adele", "pink": "Pink", "bowie": "David Bowie", "dylan": "Bob Dylan", "marley": "Bob Marley",
    "lennon": "John Lennon", "mccartney": "Paul McCartney", "ringo": "Ringo Starr", "sinatra": "Frank Sinatra",
    "adams": "Bryan Adams", "elton": "Elton John", "clapton": "Eric Clapton", "santana": "Carlos Santana",
    "jagger": "Mick Jagger", "sheeran": "Ed Sheeran", "guetta": "David Guetta", "avicii": "Avicii", "zimmer": "Hans Zimmer",
    "pavarotti": "Luciano Pavarotti", "bocelli": "Andrea Bocelli", "sibelius": "Jean Sibelius", "vivaldi": "Antonio Vivaldi",
    "tsaikovski": "Pjotr Tšaikovski", "hammarberg": "Irwin Goodman",
}
# Vuosikymmenlistaan kaikki artistien biisit, joiden vuosi tiedetään
# (kerays/biisivuodet.py). Suosio artistin oman biisilistan mukaan.
_vuodet = DATA / "biisivuodet.json"
if _vuodet.exists() and "hitit-biisit" in LISTAT:
    hitit = LISTAT["hitit-biisit"]
    hitti = {}
    for r in hitit:
        for a in [nrm(r["nimi"]), *r["al"]]:
            hitti.setdefault(a, r)
    alaraja = sorted(r["pop"] for r in hitit)[len(hitit) // 2]
    uusia = 0
    # Maa ja vuosikymmen yhdessä ("suomi-1980"), ettei ulkomaisen hitin
    # suomalainen cover tee siitä suomalaista 1970-luvun biisiä.
    pari = lambda maa, vv: {f"{maa}-{v}" for v in vv}
    for r in hitit:
        vv = [t[2:] for t in r["tagit"] if t.startswith("v-")]
        r["tagit"] = sorted({*r["tagit"], *(p for m in ("suomi", "ulko") if m in r["tagit"] for p in pari(m, vv))})
    alkup = defaultdict(set)     # tunnettu biisi -> parit, joissa se on esittäjänsä kärkibiisi
    TUNNETTU = 300
    for maa, artistit in json.loads(_vuodet.read_text()).items():
        for artisti, biisit in artistit.items():
            artistin = artisti
            lista = next((LISTAT[f"{alku}-{artistin}"] for alku in ("biisit", "bm", "tutut") if f"{alku}-{artistin}" in LISTAT), [])
            nimet = {a: (n, r) for n, r in enumerate(lista) for a in [nrm(r["nimi"]), *r["al"]]}
            paras = max((hitti[nrm(r["nimi"])]["pop"] for r in lista[:10] if nrm(r["nimi"]) in hitti), default=alaraja)
            for biisi, (alku, loppu) in biisit.items():
                if biisi not in nimet:
                    continue
                sija, oma = nimet[biisi]
                vv = range(alku // 10 * 10, loppu + 1, 10)
                r = hitti.get(nrm(oma["nimi"]))
                if r and r["pop"] >= TUNNETTU:
                    if sija < 12:
                        alkup[r["id"]] |= pari(maa, vv)
                    continue
                if r:
                    r["tagit"] = sorted({*r["tagit"], maa, *(f"v-{v}" for v in vv), *pari(maa, vv)})
                    continue
                r = {"id": tunniste(f"hitit-biisit:{nrm(oma['nimi'])}"), "nimi": oma["nimi"], "al": [],
                     "tagit": [maa, *(f"v-{v}" for v in vv), *sorted(pari(maa, vv))],
                     "pop": min(TUNNETTU - 1, max(0.5, 0.5 * paras / (1 + sija)))}
                hitti[nrm(oma["nimi"])] = r
                hitit.append(r)
                uusia += 1
    # Tunnetuille hiteille vain esittäjänsä kärkibiisien vuosikymmenet; coverien
    # ja uusintajulkaisujen vuodet pois, muuten Yesterday olisi 2010-luvun hitti.
    for r in hitit:
        parit = alkup.get(r["id"])
        if parit:
            vv = {p.split("-")[1] for p in parit}
            muut = [t for t in r["tagit"] if t in ("us1", "fi1", "duetto")]
            r["tagit"] = sorted({*muut, *parit, *(f"v-{v}" for v in vv), *(p.split("-")[0] for p in parit)})
    # Kappaleluettelon vuodet on tarkistettu käsin, joten ne kelpaavat aina.
    suomalaisia = {x for lid in ("suomi-artistit", "suomalaiset") for r in LISTAT.get(lid, []) for x in [nrm(r["nimi"]), *r["al"]]}
    for s in kat:
        nimi = re.sub(r"\s*[\(\[].*?[\)\]]", "", s["title"]).strip()
        r = hitti.get(nrm(nimi)) or hitti.get(nrm(s["title"]))
        if not r or not s.get("year"):
            continue
        tekijat = [nrm(a) for a in re.split(r"\s+(?:&|feat\.?|ft\.?|x)\s+|,\s+", s["artist"])] + [nrm(s["artist"])]
        maa, v = "suomi" if any(t in suomalaisia for t in tekijat) else "ulko", s["year"] // 10 * 10
        r["tagit"] = sorted({*r["tagit"], maa, f"v-{v}", f"{maa}-{v}"})
    for q in K:
        m = re.match(r"^hitit-(suomi|ulko)-(\d{4})$", q["id"])
        if m:
            q["e"] = {"t": [[f"{m[1]}-{m[2]}"]]}
    lisaa_lista("hitit-biisit", hitit)
    print("vuosikymmenlistaan lisätty:", uusia)

# Artistit, jotka puuttuivat perusluetteloista. Wikidatan ensisijainen ammatti
# voi olla näyttelijä (Justin Timberlake), jolloin laulajahaku ohitti heidät.
MAA_KASIN = [("Justin Timberlake", 180, "Q30", "mies", "v-2000"), ("Teddy Swims", 60, "Q30", "mies", "v-2020"),
             ("James Arthur", 50, "Q145", "mies", "v-2010"), ("Dermot Kennedy", 30, "Q27", "mies", "v-2010"),
             ("Gene Simmons", 40, "Q30", "mies", "v-1970"), ("John Coltrane", 30, "Q30", "mies", "v-1950"),
             ("Conan Gray", 11, "Q30", "mies", "v-2010"), ("Liza Minnelli", 25, "Q30", "nainen", "v-1960"),
             ("Laufey", 25, "Q189", "nainen", "v-2020"), ("Feist", 20, "Q16", "nainen", "v-2000")]


def lisaa_puuttuvat(lid, rivit):
    lista = LISTAT.get(lid)
    if not lista:
        return
    tunnetut = {re.sub("^the ", "", a) for r in lista for a in [nrm(r["nimi"]), *r["al"]]}
    for nimi, pop, al, tagit in rivit:
        if re.sub("^the ", "", nrm(nimi)) not in tunnetut:
            tunnetut.add(re.sub("^the ", "", nrm(nimi)))
            lista.append({"id": tunniste(f"{lid}:{nrm(nimi)}"), "nimi": nimi, "pop": pop, "al": aliakset(nimi, al), "tagit": tagit})
    lisaa_lista(lid, lista)


lisaa_puuttuvat("maat-artistit", [(n, s, [], [q, sp, "ulk", v]) for n, s, q, sp, v in MAA_KASIN])
for lid, ulkomaiset in (("ulkomaiset", True), ("artnimi-artistit", False)):
    lisaa_puuttuvat(lid, [(n, s, [], [sp]) for n, s, q, sp, v in MAA_KASIN])
    lisaa_puuttuvat(lid, [(r["nimi"], min(r["pop"], 15), r["al"], [t for t in r["tagit"] if t in ("mies", "nainen")])
                          for l in ("ihmiset-kuolleet", "ihmiset-idat", "ihmiset-nayttelijat", "ihmiset-yhtyelaiset")
                          for r in LISTAT.get(l, []) if "laulaja" in r["tagit"] and ("ulk" in r["tagit"] or not ulkomaiset)])
# Kappaleluettelon jokainen artisti kelpaa artistiksi.
lisaa_puuttuvat("artnimi-artistit", [(a, 5, [], []) for s in kat
                                     for a in re.split(r"\s+(?:&|feat\.?|ft\.?|x)\s+|,\s+", s["artist"]) if nrm(a)])

# Makuasiat: mikä tahansa tunnettu hitti kelpaa rakkauslauluksi, bilebiisiksi
# ja karaokebiisiksi, mutta teemakokoelmien biisit ovat edellä.
for q in K:
    if q["id"] in ("teema-rakkauslaulu", "teema-bilebiisi", "teema-karaokebiisi"):
        _lista = LISTAT[q["l"]]
        _pohja = _lista[len(_lista) * 9 // 10]["pop"]
        _tagit = [ryhma[0] for ryhma in q["e"].get("t", [])]
        lisaa_puuttuvat(q["l"], [(re.sub(r"\s*[\(\[].*?[\)\]]", "", s["title"]).strip(), _pohja, [], _tagit) for s in kat]
                        + [(r["nimi"], _pohja, r["al"], _tagit) for r in LISTAT["hitit-biisit"] if r["pop"] >= 300])

# Laulu tunnetaan alkusanoistaan tai puuttui keruusta kokonaan.
ALKUSANAT = {"satumaa": ["aavan meren tuolla puolen"], "maamme": ["oi maamme suomi", "maamme laulu"]}
for rivit in LISTAT.values():
    for r in rivit:
        for a in ALKUSANAT.get(nrm(r["nimi"]), []):
            if a not in r["al"]:
                r["al"] = [*r["al"], a]
for lid, nimi, pop, tagit in [("laulut-joulu", "Tip-tap", 60, []), ("laulut-lasten", "Robotti Ruttunen", 40, [])]:
    if lid in LISTAT and all(nrm(r["nimi"]) != nrm(nimi) for r in LISTAT[lid]):
        malli = next((r for r in LISTAT[lid] if r["nimi"] == "Joulumaa"), None)
        LISTAT[lid].append({"id": tunniste(f"{lid}:{nrm(nimi)}"), "nimi": nimi, "pop": pop, "al": [],
                            "tagit": list(malli["tagit"]) if malli else tagit})
LEMPINIMET = {nrm(a): n for a, n in LEMPINIMET.items()}
# Yksisanaiset maailmantähdet: "björk" ei ole Mikko Björk eikä "drake" Nick Drake.
TAHDET = {nrm(r["nimi"]) for r in sorted(LISTAT["ulkomaiset"], key=lambda r: -r["pop"])[:600] if " " not in nrm(r["nimi"])}
for lid, rivit in LISTAT.items():
    # Robin Packalen oli osassa keruista sekoittunut edesmenneeseen Robiniin (Esa Simonen).
    if not lid.startswith("ihmiset-"):
        robinit = [r for r in rivit if r["nimi"] in ("Robin", "Robin Packalen") and
                   ("robin packalen" in [nrm(r["nimi"]), *r["al"]] or "esa simonen" in r["al"])]
        if robinit:
            oikea = next((r for r in robinit if r["nimi"] == "Robin Packalen"), robinit[0])
            oikea["pop"] = max(r["pop"] for r in robinit)
            oikea["nimi"] = "Robin Packalen"
            oikea["al"] = [a for a in oikea["al"] if "simonen" not in a and a != "ola elo"]
            for r in robinit:
                if r is not oikea:
                    r["nimi"], r["pop"] = "Robin (Esa Simonen)", min(8, r["pop"])
                    r["al"] = [a for a in r["al"] if "packalen" not in a]
    # Vain artistilistat: biisin nimi "Juice" tai "Robin" saa olla mitä on.
    nimella = {nrm(r["nimi"]): r for r in rivit}
    kohde = {alias: nimella.get(nrm(nimi)) for alias, nimi in LEMPINIMET.items()}
    if not any(kohde.values()):
        continue
    for r in rivit:
        if TAHDET & set(r["al"]) and " " in nrm(r["nimi"]):
            r["al"] = [a for a in r["al"] if a not in TAHDET]
    pois = set()
    for r in rivit:
        oma = re.sub("^the ", "", nrm(r["nimi"]))
        for x in [a for a in r["al"] if re.sub("^the ", "", a) in kohde]:
            alias = re.sub("^the ", "", x)
            if (kohde[alias] or alias == "beethoven") and r is not kohde[alias] and alias != oma:
                r["al"] = [a for a in r["al"] if a != x]
        oikea = kohde.get(oma)
        if oikea and r is not oikea and oikea["pop"] > 5 * r["pop"]:
            pois.add(id(r))
    for alias, oikea in kohde.items():
        if oikea and alias not in oikea["al"] and nrm(oikea["nimi"]) != alias:
            oikea["al"] = [*oikea["al"], alias]
    LISTAT[lid] = sorted((r for r in rivit if id(r) not in pois), key=lambda r: -r["pop"])
# Koepelaajien korjaukset: data/korjaukset/*.json.
#   {"lisaa": {lista: [{"n", "s", "a", "t"}]}, "alias": {lista: {nimi: [...]}},
#    "pois": {lista: [nimi]}, "suosio": {lista: {nimi: s}},
#    "kysymys_pois": [id], "teksti": {id: "uusi kysymysteksti"}}
# "sijalle": lisättävä vastaus saa saman suosion kuin nykyinen vastaus sillä sijalla.
for polku in sorted((DATA / "korjaukset").glob("*.json")):
    d = json.loads(polku.read_text())
    K[:] = [q for q in K if q["id"] not in set(d.get("kysymys_pois", []))]
    for q in K:
        q["k"] = d.get("teksti", {}).get(q["id"], q["k"])
    for lid in {*d.get("lisaa", {}), *d.get("alias", {}), *d.get("pois", {}), *d.get("suosio", {}), *d.get("tagi_pois", {})}:
        if lid not in LISTAT:
            print("VAROITUS: korjauksen lista puuttuu:", polku.name, lid)
            continue
        lista = LISTAT[lid]
        nimella = {nrm(r["nimi"]): r for r in lista}
        jarjestys = [r["pop"] for r in lista]
        for x in d.get("lisaa", {}).get(lid, []):
            r = nimella.get(nrm(x["n"]))
            if not nrm(x["n"]):
                continue
            if r:       # on jo listalla: tagit ja aliakset täydentyvät
                r["tagit"] = sorted({*r["tagit"], *x.get("t", [])})
                r["al"] = sorted({*r["al"], *aliakset(x["n"], x.get("a", []))})
                continue
            pop = x.get("s") or jarjestys[min(x.get("sijalle", len(jarjestys) // 2), len(jarjestys) - 1)]
            r = {"id": tunniste(f"{lid}:{nrm(x['n'])}"), "nimi": x["n"], "pop": float(pop),
                 "al": aliakset(x["n"], x.get("a", [])), "tagit": list(x.get("t", []))}
            lista.append(r)
            nimella[nrm(x["n"])] = r
        for nimi, uudet in d.get("alias", {}).get(lid, {}).items():
            if nrm(nimi) in nimella:
                r = nimella[nrm(nimi)]
                r["al"] = sorted({*r["al"], *(nrm(a) for a in uudet)} - {""})
        for nimi, s in d.get("suosio", {}).get(lid, {}).items():
            if nrm(nimi) in nimella:
                nimella[nrm(nimi)]["pop"] = float(s)
        for nimi, tagit in d.get("tagi_pois", {}).get(lid, {}).items():
            if nrm(nimi) in nimella:
                r = nimella[nrm(nimi)]
                r["tagit"] = [t for t in r["tagit"] if t not in tagit]
        pois = {nrm(n) for n in d.get("pois", {}).get(lid, [])}
        lisaa_lista(lid, [r for r in lista if nrm(r["nimi"]) not in pois])

# JVG on monelle räppäri siinä missä Cheek: rap-yhtyeet kelpaavat räppärikysymyksiin.
for q in K:
    if q["id"] in ("rappari", "suomalainen-rappari"):
        q["k"] = q["k"].replace("räppäri", "räppäri tai rap-yhtye")
        q["e"]["t"] = [["r-rappari", "yhtye"] if g == ["r-rappari"] else g for g in q["e"]["t"]]

# Biisin nimestä näkyvät kysymykset (nimessä on kesä, alkaa K:lla, kaksi sanaa)
# täyttyvät säännöllä: uusi biisi riittää lisätä yhdelle yleiselle listalle.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import biisisaannot  # noqa: E402
print("biisisäännöt:", sum(biisisaannot.taydenna(LISTAT, K, nrm).values()))

# Tasainen kärki: jos moni vastaus on yhtä suosittu, ilmeisinkin antaisi paljon
# pisteitä ("Spotify" 56 p). Silloin suosio lasketaan sijasta (1/sija).
# Tasatilanteet ratkaisee biisin tunnettuus HittiSpotissa, sitten keruun järjestys.
biisin_maine = {}
for s in kat:
    n = nrm(re.sub(r"\s*[\(\[].*?[\)\]]", "", s["title"]))
    biisin_maine[n] = max(biisin_maine.get(n, 0), koonti.tunnettuus(tilastot.get(s["id"]), s.get("tier")))
KAYTOSSA = {q["l"] for q in K}
sopii = {}
for lid in sorted(KAYTOSSA):
    rivit = LISTAT[lid]
    tasainen = False
    for q in K:
        if q["l"] == lid and not tasainen:
            sopii[q["id"]] = [r for r in rivit if tayttaa(r, q["e"])]
            pop = [max(pyorista(r["pop"]), 1e-6) for r in sopii[q["id"]]]
            if len(pop) >= 8:
                karki = max(pop)
                tasainen = sum((x / karki) ** 4 for x in pop) > 1 / (KARKI * 0.8)
    if tasainen:
        lauluja = lid.startswith(("hitit-", "laulut-elo-"))
        rivit.sort(key=lambda r: (-r["pop"], -(biisin_maine.get(nrm(r["nimi"]), 0) if lauluja else 0)))
        for n, r in enumerate(rivit):
            r["pop"] = 3000 / (n + 2)
        print("tasainen kärki, suosio sijasta:", lid)
# Pelaajalle näkyvä nimi siistiksi: hakasulkujen lisätiedot pois ("[MTV
# Unplugged]") ja lähteen rikkinäiset ääkköset oikeiksi. Vanha asu jää aliakseksi.
RIKKI = {"Viimeinen yo": "Viimeinen yö", "Elžmžn Ja Kuoleman Tanssi": "Elämän ja kuoleman tanssi", "Filmitžhti": "Filmitähti",
         "Kaukosžždin Ja Kaljapullo": "Kaukosäädin ja kaljapullo", "Mennžžn Karjalaan": "Mennään Karjalaan",
         "Mikž Meno Tžžllž On Pžžllž": "Mikä meno täällä on päällä", "Palava Sydžn": "Palava sydän",
         "Sitž Tai Tžtž": "Sitä tai tätä", "Tžynnž Elžmžž": "Täynnä elämää", "Yhtenž Ynž": "Yhtenä yönä",
         "Žlž Valita (Ole Jee Jee)": "Älä valita (Ole jee jee)",
         "(Tžstž On) Niin Turhaa Kirjoittaa - About Not Worth Writin Home About": "Niin turhaa kirjoittaa"}
# Biisien lisätiedot pois (feat., Radio Edit, From the film ...): kerays/yh4-nimisaannot.txt.
import importlib.util as _iu  # noqa: E402
_m = _iu.spec_from_file_location("nimisiisti", Path(__file__).resolve().parent / "kerays/yh4-nimet.py")
nimisiisti = _iu.module_from_spec(_m)
_m.loader.exec_module(nimisiisti)
for lid, lista in LISTAT.items():
    biiseja = bool(nimisiisti.BIISILISTA.match(lid))
    for r in lista:
        siisti = RIKKI.get(r["nimi"]) or re.sub(r"\s*\[[^\]]*\]?", "", r["nimi"]).strip()
        siisti = nimisiisti.siisti(siisti, biiseja, bool(re.search("[ÄÖ]", siisti)))
        if siisti != r["nimi"] and nrm(siisti):
            r["al"] = sorted({*r["al"], nrm(r["nimi"]), nrm(siisti)})
            r["nimi"] = siisti

# Sama vastaus kahdella kirjoitusasulla yhdeksi: Stayin' Alive = Staying Alive,
# Wanna = Want to. Muuten tarkka osuma tuntemattomampaan riviin antaisi liikaa
# pisteitä. Tunnetuin jää, tagit ja aliakset yhdistyvät.
ASUT = [(re.compile(rf"\b{a}\b"), b) for a, b in (("wanna", "want to"), ("gonna", "going to"), ("u", "you"), ("ur", "your"),
        ("colour", "color"), ("favourite", "favorite"), ("til", "till"))]


def asu(nimi, biisi=False):
    n = re.sub(r"\b(\w{3,})in\b", r"\1ing", nrm(nimi))
    if not biisi:
        return n
    for r, b in ASUT:
        n = r.sub(b, n)
    return n.replace(" ", "")       # Un-Break = Unbreak, Suomi-Neito = Suomineito


yhdistetty = 0
for lid, lista in LISTAT.items():
    asut, biiseja = {}, bool(nimisiisti.BIISILISTA.match(lid))
    for r in sorted(lista, key=lambda r: -r["pop"]):
        k = asut.setdefault(asu(r["nimi"], biiseja), r)
        if k is not r:
            k["tagit"] = sorted({*k["tagit"], *r["tagit"]})
            k["al"] = sorted({*k["al"], *r["al"], nrm(r["nimi"])} - {""})
            yhdistetty += 1
    pidetyt = {id(r) for r in asut.values()}
    lista[:] = [r for r in lista if id(r) in pidetyt]
print("kirjoitusasuja yhdistetty:", yhdistetty)

# Isoilla listoilla kaksi nimeä voi saada saman 32-bittisen tunnisteen.
# Tunnetumpi pitää omansa, toinen saa uuden.
for lid, lista in LISTAT.items():
    varatut = {}
    for r in sorted(lista, key=lambda r: -r["pop"]):
        while r["id"] in varatut:
            r["id"] = tunniste(f"{lid}:{nrm(r['nimi'])}:{r['id']}")
        varatut[r["id"]] = 1

kaytetyt = set()
karjet = {}      # lista -> jokaisen kysymyksen tunnetuimpien vastausten tunnisteet
ulos_k = []
# Vaikeus 1-5 (data/vaikeus.json, arvio siitä montako vastausta tavallinen
# pelaaja keksii). Päivässä on enintään yksi vaikea (4) kysymys.
VAIKEUS = json.loads((DATA / "vaikeus.json").read_text())
for q in K:
    sopivat = sopii.get(q["id"]) or [r for r in LISTAT[q["l"]] if tayttaa(r, q["e"])]
    sopivat.sort(key=lambda r: -r["pop"])
    # Albumikysymyksessä täydellinen studioalbumilista riittää (vähintään 8).
    if len(sopivat) < (8 if q.pop("albumi", 0) else 30):
        print("POIS, liian vähän vastauksia:", q["id"], len(sopivat))
        continue
    pop = [max(pyorista(r["pop"]), 1e-6) for r in sopivat]
    q["n"] = len(pop)
    q["s"] = sijataulukko(pop)
    if VAIKEUS.get(q["id"], 0) >= 4:
        q["v"] = 4
    kaytetyt.add(q["l"])
    karjet.setdefault(q["l"], set()).update(r["id"] for r in sopivat[:150])
    ulos_k.append(q)
    print(f"{q['p']} {q['id']:42} {len(sopivat):5}  " + ", ".join(r["nimi"] for r in sopivat[:4]))

# Isot listat paloina: jokainen alias omalle rivilleen. Palan avain on aliaksen
# kaksi ensimmäistä merkkiä (the-sana pois), ja palat jaetaan avaimen tiivisteen
# mukaan tiedostoihin, joissa on keskimäärin RIVIA_TIEDOSTOSSA riviä. Näin
# tiedostoja on alle tuhat, kun Workerin raja on 20 000.
# Rivi: [alias, id, nimi, suosio, tagit].
JAA_YLI = 1500
RIVIA_TIEDOSTOSSA = 1200
palat = 0
jaetut = {}


def tiiviste(teksti):
    """Sama kuin palvelin/harvinainen.js:n hashString()."""
    h = 2166136261
    for m in teksti:
        h = ((h ^ ord(m)) * 16777619) & 0xFFFFFFFF
    return h


for lid in sorted(kaytetyt):
    rivit_kaikki = []
    for r in LISTAT[lid]:
        for a in sorted({re.sub(r"^the ", "", x) for x in [nrm(r["nimi"]), *r["al"]]} - {""}):
            rivit_kaikki.append([a, r["id"], r["nimi"], pyorista(r["pop"]), " ".join(r["tagit"])])
    if len(rivit_kaikki) <= JAA_YLI:
        (ULOS / f"{lid}.json").write_text(json.dumps(rivit_kaikki, ensure_ascii=False, separators=(",", ":")))
        palat += 1
        continue
    # Listan tunnetuimmat yhdessä tiedostossa: niistä löytyy nimi, jonka
    # ensimmäiset kirjaimet pelaaja kirjoitti väärin (palvelimen arvaus()).
    tutut = {r["id"] for r in sorted(LISTAT[lid], key=lambda r: -r["pop"])[:600]}
    omat = sorted(karjet[lid] - tutut, key=lambda i: tiiviste(i))
    tutut |= set(omat[:900])
    n = jaetut[lid] = -(-len(rivit_kaikki) // RIVIA_TIEDOSTOSSA)
    (ULOS / lid).mkdir()
    (ULOS / lid / "tutut.json").write_text(json.dumps(sorted((r for r in rivit_kaikki if r[1] in tutut), key=lambda r: -r[3]), ensure_ascii=False, separators=(",", ":")))
    palat += 1
    jako = [[] for _ in range(n)]
    paikka = {}         # palan avain -> tiedosto
    for r in rivit_kaikki:
        avain = pala(r[0])
        if avain not in paikka:
            paikka[avain] = tiiviste(avain) % n
        jako[paikka[avain]].append(r)
    for i, rivit in enumerate(jako):
        (ULOS / lid / f"{i}.json").write_text(json.dumps(rivit, ensure_ascii=False, separators=(",", ":")))
        palat += 1
(ULOS / "kysymykset.json").write_text(json.dumps({"kysymykset": ulos_k, "jaetut": jaetut}, ensure_ascii=False, separators=(",", ":")))
# Kiinnitetyt päivät (kiinnita.mjs) kulkevat mukana sellaisinaan.
if (DATA / "paivat.json").exists():
    shutil.copy(DATA / "paivat.json", ULOS / "paivat.json")
    _tunnisteet = {q["id"] for q in ulos_k}
    _tanaan = str(__import__("datetime").date.today())
    for _pvm, _ids in json.loads((DATA / "paivat.json").read_text()).items():
        if _pvm >= _tanaan and not set(_ids) <= _tunnisteet:
            print("VAROITUS: kiinnitetyn päivän kysymys puuttuu, aja kiinnita.mjs:", _pvm, set(_ids) - _tunnisteet)
koko = sum(p.stat().st_size for p in ULOS.rglob("*.json"))
maarat = {p: sum(1 for q in ulos_k if q["p"] == p) for p in PAIKAT}
print(len(ulos_k), "kysymystä,", len(kaytetyt), "listaa,", palat, "tiedostoa,", koko // 1024, "kt;", maarat)
assert palat < 19000, "liikaa tiedostoja Workerille"
