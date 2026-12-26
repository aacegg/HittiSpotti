"""Levyjahti-videot (iltavideon tyypit, video/ilta.py kutsuu tätä).

    python3 video/generoi.py ilta --tyyppi levyjahti --pvm 2027-01-16
    python3 video/generoi.py ilta --tyyppi levyjahti-teaser --osa 2 --pvm 2027-01-05
    python3 video/generoi.py ilta --tyyppi levyjahti-julkaisu --pvm 2027-01-07

Levyjahti (hittispotti.fi/levyjahti, tiedostoissa harvinainen) julkaistaan
to 7.1.2027. Videot ovat oikeaa pelikuvaa: video/levyjahti-peli.mjs nauhoittaa
pelin (harvinainen.html) puhelimen näkymässä 360 x 540 @3x (kuva 1080 x 1620,
alle jää TikTokin kuvausalue), pelin oma ulkoasu, animaatiot ja kello. Päälle
vain tekstikerros (pohjat/automaatti/levyjahti-peli.js): ylätunniste, kertojan
tekstitys, tilastot, joita peli ei itse näytä, ja loppukehote. Pelissä ei ole
ääniä; ääni on kertoja, taustamusiikki ja paljastustehoste (ei klikkejä).

    levyjahti           haaste, 15-25 s: kysymysnäkymä ja käyvä kello heti
                        alusta, kertoja lukee menneen päivän kysymyksen.
                        Yleisin vastaus kirjoitetaan kenttään, levy putoaa
                        hyllyyn (yleensä Radiohitti) ja päälle osuus
                        vastanneista. Sama kysymys uudestaan (sivulle
                        annetaan sama kysymys kahdesti): harvinainen vastaus
                        Keräilykappaleeksi ja "Vain N pelaajaa keksi tämän".
                        Loppu: pelin tulosnäkymä, "Kirjoita harvinaisin
                        vastauksesi kommentteihin!" ja hittispotti.fi/levyjahti.
                        Viikonloppujen kierrossa 16.1.2027 alkaen.
    levyjahti-teaser    ma 4.1. (osa 1: alkunäkymä, uusi peli tulossa),
                        ti 5.1. (osa 2: levyt putoavat hyllyyn), ke 6.1. (osa 3:
                        esimerkkikysymys ja kello ilman vastauksia). Ei
                        osoitetta /levyjahti, vaan "hittispotti.fi" ja "torstaina".
    levyjahti-julkaisu  to 7.1., julkaistaan klo 19 (julkaisut.json:n
                        julkaisuaika): pelin idea alkunäkymästä ja yksi
                        esimerkkikierros alusta tulosnäkymään.

Nauhoitus ei käytä tuotannon palvelinta: pelin palvelinkutsut ajetaan
palvelin/index.js:llä muistissa olevaa kantaa vasten, johon kylvetään
kysymyksen oikeat vastausmäärät. Pisteet ja tasot ovat siksi samat kuin
pelissä, eikä mitään mene tilastoihin tai kävijälaskuriin. Tulossivun vertailu
muihin pelaajiin jätetään pois (siinä olisi vain tämä nauhoitus).

MISTÄ VASTAUKSET (haaste)

Levyjahdin tauluista D1:stä (harv_vastaukset ja harv_paiva, ks.
palvelin/migraatio-harvinainen.sql) Cloudflaren REST-rajapinnan kautta
(CLOUDFLARE_API_TOKEN, CLOUDFLARE_ACCOUNT_ID, CLOUDFLARE_D1_ID, samat kuin
palvelimen julkaisussa) tai tiedostosta (--levyjahti-data).

- Vain päättyneiden päivien kysymyksiä: päivä on pelattavissa vielä
  seuraavana päivänä (palvelimen paivaKelpaa), joten mukaan tulevat päivät
  viimeistään kolme päivää ennen julkaisupäivää, ensisijaisesti vähintään
  viikon vanhat (MENNEET_PV, VIIKKO_PV). Kysymys ei saa olla päivän pelissä
  eilisestä 90 päivän päähän (pelin kiinnitetyt päivät tai pankin järjestys).
- Kysymykseen pitää olla vähintään VASTAUKSIA_MIN hyväksyttyä vastausta.
  Taulut sisältävät vain hyväksyttyjä vastauksia pelin omina niminä, joten
  kirjoitusvirheet on jo korjattu ja pilat hylätty. Tasot lasketaan pelin
  omilla funktioilla (video/levyjahti.mjs) kaikista vastauksista.
- Harvinainen vastaus: Keräilykappaleen tasolla oleva oikea vastaus, ei
  sama kuin yleisin, ei sopimaton (SOPIMATON) eikä estolistalla
  (video/levyjahti.json "esto", vastausten tunnisteet). Niistä tunnetuin
  (pelin suosioluku), jotta se on järkevä eikä sattuman nimi.
- Testisivun vastaukset (testi:-avaimet) vain --levyjahti-testi, ja silloin
  ylätunnisteessa lukee "Testidata". Testitila on vain koevideoihin: siinä
  tulevien päivien rajaus ohitetaan ja harvinainen on harvinaisimmalta
  löytyneeltä tasolta (vähintään B-puoli), oikealla tasollaan näytettynä.
- Jos sopivaa kysymystä ei ole (peli on vasta alkanut tai vastauksia on
  liian vähän), nostetaan EiDataa: ilta.py tekee päivälle toisen tyypin.

Vastauksia, kysymyksiä eikä nimiä tulosteta lokiin, vain määriä.

ESIMERKIT (teaserit ja julkaisu)

Videon omat esimerkkikysymykset (video/levyjahti.json "esimerkit") eivät ole
pelin pankissa, joten ne eivät tule koskaan päivän peliin. Ne käyttävät pelin
vastauslistoja ja ehtoja, ja niiden pisteytys lasketaan listasta samalla
tavalla kuin pankin kysymyksissä (video/levyjahti.mjs). Pelaajien vastauksia
niihin ei ole: yleisin on tunnetuin sopiva vastaus ja harvinainen pelin
ennusteen mukainen Keräilykappale (tunniste levyjahti.json:ssa). Pisteet ovat
pelin omat; videon tekstikerroksessa ei ole lukuja.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import urllib.request
from datetime import date, timedelta
from pathlib import Path

import numpy as np

import paivittainen as P
from paivittainen import sanat, sanoin, Kertoja

PELI = P.TAALLA / "levyjahti-peli.mjs"
ASETUKSET = P.TAALLA / "levyjahti.json"
APURI = P.TAALLA / "levyjahti.mjs"
JULKAISUPAIVA = date(2027, 1, 7)
VIIKONPAIVA = "torstaina"            # julkaisupäivä teasereissa
TEASERIT = {"2027-01-04": 1, "2027-01-05": 2, "2027-01-06": 3}
TYYPIT = ("levyjahti", "levyjahti-teaser", "levyjahti-julkaisu")
MENNEET_PV = 35          # haasteen kysymys enintään näin monen päivän takaa
VIIKKO_PV = 7            # ...mieluiten vähintään viikon takaa
PAATTYNYT_PV = 3         # päivä on pelattavissa seuraavana päivänä; video tehdään iltaa ennen
TULEVAT_PV = 90
VASTAUKSIA_MIN = 30
SOPIMATON = re.compile(r"vittu|perkele|saatana|paska|kusi|huora|neeker|nigg|fuck|shit|cunt|bitch|natsi|nazi|hitler|porn", re.I)


class EiDataa(Exception):
    pass


def asetukset():
    return json.loads(ASETUKSET.read_text(encoding="utf-8"))


def apuri(*args, syote=None):
    tulos = subprocess.run(["node", str(APURI), *args], cwd=P.JUURI, capture_output=True, text=True,
                           input=json.dumps(syote) if syote is not None else None)
    if tulos.returncode:
        # Virheviestissä ei ole vastauksia (apuri kirjoittaa ne vain stdoutiin).
        raise SystemExit("levyjahti.mjs kaatui: " + tulos.stderr.strip().splitlines()[-1][:200])
    return json.loads(tulos.stdout)


def paivat(alku, loppu):
    return apuri("paivat", alku.isoformat(), loppu.isoformat())


# ---------------------------------------------------------------- vastaukset D1:stä

def _d1(sql, params):
    tili, kanta, avain = (os.environ.get(m, "").strip() for m in ("CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_D1_ID", "CLOUDFLARE_API_TOKEN"))
    if not (tili and kanta and avain):
        raise EiDataa("Cloudflaren tunnukset puuttuvat (CLOUDFLARE_ACCOUNT_ID, CLOUDFLARE_D1_ID, CLOUDFLARE_API_TOKEN).")
    pyynto = urllib.request.Request(
        f"https://api.cloudflare.com/client/v4/accounts/{tili}/d1/database/{kanta}/query",
        data=json.dumps({"sql": sql, "params": params}).encode(), method="POST",
        headers={"Authorization": f"Bearer {avain}", "Content-Type": "application/json", "User-Agent": P.UA})
    with urllib.request.urlopen(pyynto, timeout=30) as r:
        vastaus = json.loads(r.read())
    if not vastaus.get("success"):
        raise EiDataa("D1-kysely epäonnistui.")
    return vastaus["result"][0]["results"]


def hae_rivit(ids, testi=False, tiedosto=None):
    """{kysymys: [{vastaus, nimi, e, n}]} kaikista tallennetuista päivistä (myös vapaa peli).
    ids None: testisivun kaikki kysymykset."""
    etu = "testi:" if testi else ""
    if tiedosto:
        rivit = json.loads(Path(tiedosto).read_text(encoding="utf-8"))["rivit"]
    elif ids is None:   # testisivun kaikki vastaukset
        rivit = _d1("""SELECT kysymys, vastaus, MAX(nimi) AS nimi, MAX(e) AS e, SUM(n) AS n FROM (
            SELECT kysymys, vastaus, nimi, e, n FROM harv_vastaukset WHERE kysymys LIKE 'testi:%'
            UNION ALL SELECT kysymys, vastaus, nimi, e, n FROM harv_paiva WHERE kysymys LIKE 'testi:%'
          ) GROUP BY kysymys, vastaus""", [])
    else:
        rivit, ids = [], sorted(ids)
        for i in range(0, len(ids), 80):   # D1: enintään 100 parametria kyselyssä
            osa = [etu + x for x in ids[i:i + 80]]
            paikat = ",".join("?" * len(osa))
            rivit += _d1(f"""SELECT kysymys, vastaus, MAX(nimi) AS nimi, MAX(e) AS e, SUM(n) AS n FROM (
                SELECT kysymys, vastaus, nimi, e, n FROM harv_vastaukset WHERE kysymys IN ({paikat})
                UNION ALL SELECT kysymys, vastaus, nimi, e, n FROM harv_paiva WHERE kysymys IN ({paikat})
              ) GROUP BY kysymys, vastaus""", osa + osa)
    out = {}
    for r in rivit:
        k = r["kysymys"]
        if testi != k.startswith("testi:"):
            continue
        out.setdefault(k[len(etu):], []).append({"vastaus": r["vastaus"], "nimi": r["nimi"], "e": r["e"], "n": r["n"]})
    return out


def valitse_haaste(pvm, testi=False, tiedosto=None):
    """Kysymys, yleisin ja harvinainen vastaus. Ks. moduulin ohje."""
    j = date.fromisoformat(pvm)
    esto = set(asetukset().get("esto", []))
    tulevat = {k for ids in paivat(j - timedelta(days=1), j + timedelta(days=TULEVAT_PV)).values() for k in ids}
    menneet = paivat(j - timedelta(days=MENNEET_PV), j - timedelta(days=PAATTYNYT_PV))
    if not testi:
        menneet = {p: ids for p, ids in menneet.items() if p >= JULKAISUPAIVA.isoformat()}
    paiva_kysymys = {}
    for p, ids in sorted(menneet.items()):
        for k in ids:
            paiva_kysymys[k] = p   # uusin päivä, jona kysymys oli pelissä
    rivit = hae_rivit(None if testi else set(paiva_kysymys), testi, tiedosto)
    ehdot = []
    for k, rr in rivit.items():
        # Testitila (vain ylläpitäjän koevideoihin, ei julkaisuun): testisivu
        # pelaa lähipäivien kysymyksiä, joten tulevien päivien rajaus ohitetaan.
        if (k in tulevat and not testi) or (not testi and k not in paiva_kysymys):
            continue
        yht = sum(x["n"] for x in rr)
        if yht < (5 if testi else VASTAUKSIA_MIN):
            continue
        arvio = apuri("arvioi", syote={"kysymys": k, "rivit": rr})
        vv = [x for x in arvio["vastaukset"] if x["taso"]]
        if not vv:
            continue
        yleisin = max(vv, key=lambda x: (x["n"], x["pop"]))
        # Testitilassa harvinaisin löytynyt taso (vähintään B-puoli), näytetään oikealla tasollaan.
        tavoite = 5 if not testi else max([x["taso"] for x in vv if x["vastaus"] != yleisin["vastaus"]] + [0])
        harvat = sorted((x for x in vv if x["taso"] == tavoite and tavoite >= 3 and x["vastaus"] != yleisin["vastaus"]
                         and x["vastaus"] not in esto and not SOPIMATON.search(x["nimi"])), key=lambda x: -x["pop"])
        # Videolla vastaus kirjoitetaan peliin: sen pitää tunnistua suoraan samaksi vastaukseksi.
        kirjoitettava = lambda x: apuri("kirjoitusasu", k, x["vastaus"])["teksti"]
        harvat = [x for x in harvat[:8] if kirjoitettava(x)]
        if not harvat or not kirjoitettava(yleisin):
            continue
        p = paiva_kysymys.get(k)
        vanha = testi or (p and date.fromisoformat(p) <= j - timedelta(days=VIIKKO_PV))
        ehdot.append({"id": k, "kysymys": arvio["kysymys"], "paiva": p, "vanha": bool(vanha), "yhteensa": yht,
                      "yleisin": yleisin, "harvinainen": harvat[0], "rivit": rr})
    print(f"Levyjahti: {len(paiva_kysymys)} päättyneen päivän kysymystä, {len(rivit)} vastauksineen, "
          f"{len(ehdot)} sopivaa ({sum(e['vanha'] for e in ehdot)} vähintään viikon vanhaa).")
    if not ehdot:
        raise EiDataa("Levyjahdin päättyneiltä päiviltä ei ole vielä tarpeeksi vastauksia.")
    ryhma = [e for e in ehdot if e["vanha"]] or ehdot
    ryhma = sorted(ryhma, key=lambda e: (-e["yhteensa"], e["id"]))[:3]
    valinta = ryhma[int(hashlib.sha1(f"levyjahti-{pvm}".encode()).hexdigest(), 16) % len(ryhma)]
    print(f"Levyjahti: valittu kysymys {valinta['yhteensa']} vastauksella, yleisin taso {valinta['yleisin']['taso']}, "
          f"harvinaisen keksi {valinta['harvinainen']['n']}.")
    return valinta


# ---------------------------------------------------------------- käsikirjoitukset

def kysymys_puheeksi(teksti):
    """ "1990-luvun" -> "yhdeksänkymmentäluvun", "2010-luvun" -> "kaksituhattakymmenluvun"."""
    def vk(m):
        v = int(m.group(1))
        if 1900 <= v < 2000:
            alku = sanoin(v - 1900) if v > 1900 else "tuhatyhdeksänsataa"
        else:
            alku = "kaksituhatta" + ("" if v == 2000 else "kymmen" if v == 2010 else sanoin(v - 2000))
        return alku + m.group(2)
    return re.sub(r"\b(\d{4})-(luvu\w*)", vk, teksti)


# Pelin ajat (harvinainen.js): kello lähtee 3 s lukuajan jälkeen, vastauksesta levy laskeutuu
# hyllyyn kameralennon (1,1 s) ja putoamisen (0,65 s) jälkeen, "Seuraava kysymys" lentää
# takaisin kauppaan 0,8 s. Lukuaika leikataan videolta pois.
NOPEUS = 10.0       # kirjoitusnopeus, merkkiä sekunnissa
LASKEUTUU = 1.8
PALUU = 0.84
LUKUAIKA = 3.05
FPS = 30


class Kasikirjoitus:
    """Nauhoituksen käsikirjoitus (video/levyjahti-peli.mjs), kertojan repliikit ja tekstikerros."""

    def __init__(self, kertoja, pvm, kysymys, maara=2, rivit=(), kysymysolio=None):
        self.kertoja = kertoja
        self.puheet = []
        self.K = {"pvm": pvm, "kysymys": kysymys, "maara": maara, "rivit": list(rivit), "korkeus": KORKEUS,
                  "alku": [], "toimet": [], "peitto": {"repliikit": [], "tekstit": [], "himmennys": []}}
        if kysymysolio:
            self.K["kysymysolio"] = kysymysolio
        self.V = self.K["peitto"]

    def sano(self, teksti, t, tekstitys=True, y=None, naytto=None, peita=None):
        r = self.kertoja.sano(sanat(teksti))
        self.puheet.append((t, r, tekstitys))
        if tekstitys:
            self.V["repliikit"].append({"a": round(t, 3), "b": round(t + r.kesto, 3), "teksti": naytto or teksti,
                                        "y": y or TEKSTITYS_Y, **({"peita": peita} if peita else {})})
        return t + r.kesto

    def toimi(self, t, a, **kw):
        self.K["toimet"].append({"t": round(t, 3), "a": a, **kw})

    def aloita_kysymyksesta(self):
        """Ensimmäinen kuva: kysymys ruudulla ja kello jo käynnissä."""
        self.K["alku"] = [{"a": "aloita"}, {"a": "hyppy", "s": LUKUAIKA}]

    def kirjoita(self, t, teksti):
        self.toimi(t, "kirjoita", teksti=teksti, nopeus=NOPEUS)
        return t + len(teksti) / NOPEUS

    def vastaa(self, t):
        self.toimi(t, "vastaa")
        return t + LASKEUTUU

    def seuraava(self, t, kysymys=True):
        """Seuraava kysymys (lukuaika leikataan) tai viimeisen jälkeen tulosnäkymä."""
        self.toimi(t, "seuraava")
        if not kysymys:
            return t
        self.toimi(t + PALUU, "hyppy", s=LUKUAIKA)
        return t + PALUU + 1 / FPS

    def teksti(self, alku, loppu, y, rivit, tausta=True):
        self.V["tekstit"].append({"alku": round(alku, 3), "loppu": None if loppu is None else round(loppu, 3), "y": y,
                                  "rivit": [dict(zip(("teksti", "koko", "paino", "vari", "vali"), r)) for r in rivit],
                                  "tausta": tausta})


KORKEUS = 540        # pelin näkymä 360 x 540 CSS-pikseliä, kuvassa 1080 x 1620; alle jää TikTokin kuvausalue
TEKSTITYS_Y = 262    # kysymysnäkymässä kaupan päällä
PALJASTUS_Y = 104    # paljastuksessa hyllyn yläosassa (levy laskeutuu ylätasolle tai pohjalle)
TEKSTITYS_PALJASTUS_Y = 200
SIVU = "#a99f91"


def kirjoitusasu(kysymys, vastaus, nimi):
    """Teksti, jonka peli tunnistaa suoraan tähän vastaukseen ilman "Tarkoititko"-ehdotusta."""
    return apuri("kirjoitusasu", kysymys, vastaus)["teksti"] or nimi


def haaste(kertoja, v, oikea):
    y, h = v["yleisin"], v["harvinainen"]
    K = Kasikirjoitus(kertoja, v["pelipaiva"], v["id"], 2, v["rivit"])
    K.V["ylarivi"] = {"vasen": "Levyjahti", "oikea": oikea, "alku": 0}
    K.aloita_kysymyksesta()
    e = K.sano("Keksi vastaus, jota kukaan muu ei keksi!", 0.15)
    e = K.sano(kysymys_puheeksi(v["kysymys"]) + ".", e + 0.25, tekstitys=False)   # kysymys on pelissä ruudulla
    e = K.kirjoita(e + 0.9, y["teksti"])
    K.V["ylarivi"]["loppu"] = round(e + 0.3, 3)
    lasku = K.vastaa(e + 0.3)
    # Paljastuksessa yksi laatikko: nimi ja osuus. Kertojan repliikki sanoo saman, joten sitä ei tekstitetä erikseen.
    e = K.sano(f"Yleisin vastaus: {y['nimi']}!", lasku - 0.15, tekstitys=False)
    seur = max(e + 0.45, lasku + 2.4)
    pros = round(100 * y["n"] / v["yhteensa"])
    K.teksti(lasku + 0.05, seur, PALJASTUS_Y, [("Yleisin vastaus", 15, 600, SIVU), (y["nimi"], 24, 800, None, 3),
                                              (f"{pros} % vastanneista", 19, 700, y["taso"], 4)])
    t = K.seuraava(seur)
    e = K.kirjoita(t + 0.25, h["teksti"])
    lasku = K.vastaa(e + 0.3)
    n = "vain yksi pelaaja" if h["n"] == 1 else f"vain {sanoin(h['n']) if h['n'] <= 100 else h['n']} pelaajaa"
    nn = "vain yksi pelaaja" if h["n"] == 1 else f"vain {h['n']} pelaajaa"
    e = K.sano(f"Mutta tämän keksi {n}: {h['nimi']}!", lasku - 0.15, tekstitys=False)
    seur = max(e + 0.45, lasku + 2.4)
    K.teksti(lasku + 0.05, seur, PALJASTUS_Y, [("Harvinainen vastaus", 15, 600, SIVU), (h["nimi"], 24, 800, None, 3),
                                              (f"{nn[0].upper() + nn[1:]} keksi tämän", 19, 700, h["taso"], 4)])
    K.seuraava(seur, kysymys=False)
    e = K.sano("Kirjoita harvinaisin vastauksesi kommentteihin!", seur + 0.7, tekstitys=False)
    K.V["lopetus"] = {"alku": round(seur + 0.8, 3), "otsikko": "Kirjoita harvinaisin vastauksesi kommentteihin! 👇",
                      "osoite": "hittispotti.fi/levyjahti", "pohja": LOPETUS_POHJA, "peita": ".h-tulos-otsikko, .h-pisteet"}
    K.K["kesto"] = round(e + 1.1, 3)
    tapahtumat = [("isku", "paljastus", x["t"] + LASKEUTUU - 0.7, -10) for x in K.K["toimet"] if x["a"] == "vastaa"]
    return K, tapahtumat


LOPETUS_POHJA = 296  # tulosnäkymässä alareuna tähän: leveä laatikko, hylly levyineen jää alle näkyviin
KESTO_MAX = 45.0     # Levyjahti-videoilla oma raja (video/TYYLI.md); muut videot P.KESTO_MAX
KOUKKU_ENNEN = 0.6   # julkaisuvideon koukku: kameralennosta ohitetaan alku
ALKU_Y = 158         # alkunäkymässä pelin esittelytekstin kohdalla


def _esimerkki(kertoja, avain, pvm):
    """Videon oma esimerkkikysymys (ei pankissa, ei koskaan päivän pelissä) ja sen vastaukset."""
    a = asetukset()[avain]
    olio = apuri("kysymys", a["kysymys"])
    if olio["id"] not in asetukset().get("esimerkit", {}):
        raise SystemExit(f"{avain}: esimerkkikysymyksen pitää olla levyjahti.json:n esimerkeissä (ei pankissa).")
    K = Kasikirjoitus(kertoja, pvm, olio["id"], 2 if a.get("harvinainen") else 1, (), olio)
    vastaukset = {}
    if a.get("harvinainen"):
        e = apuri("ennuste", olio["id"])
        harv = next((x for x in e["keraily"] if x["id"] == a["harvinainen"]), None)
        if not harv:
            raise SystemExit(f"{avain}: harvinainen vastaus ei ole pelin ennusteen mukaan Keräilykappale; vaihda se levyjahti.json:ssa.")
        y = e["yleisin"]
        vastaukset = {"yleisin": {**y, "teksti": kirjoitusasu(olio["id"], y["id"], y["nimi"])},
                      "harvinainen": {**harv, "teksti": kirjoitusasu(olio["id"], harv["id"], harv["nimi"])}}
    return K, olio, vastaukset


def teaser(kertoja, osa, pvm):
    lopetus = {"otsikko": "Levyjahti", "ala": f"Uusi peli {VIIKONPAIVA}", "osoite": "hittispotti.fi", "y": 200}
    tapahtumat = []
    if osa == 1:
        # Alkunäkymä ja vilaus kysymyksestä: uusi peli tulossa.
        K, olio, _ = _esimerkki(kertoja, "teaser1", JULKAISUPAIVA.isoformat())
        K.V["himmennys"].append({"alku": 0, "loppu": 2.9, "maara": 0.8})
        K.teksti(0, 2.9, 190, [("Uusi peli", 44, 800), (f"tulossa {VIIKONPAIVA}", 22, 700, SIVU, 4)], tausta=False)
        e = K.sano(f"HittiSpottiin tulee {VIIKONPAIVA} uusi peli.", 0.2, tekstitys=False)
        e = K.sano("Levyjahti!", max(e + 0.3, 3.1), y=ALKU_Y, peita=".h-ingressi")
        e = K.sano("Keksi vastaus, jota kukaan muu ei keksi.", e + 0.4, y=ALKU_Y, peita=".h-ingressi")
        K.toimi(e + 0.3, "aloita")
        K.toimi(e + 0.3 + 1 / FPS, "hyppy", s=LUKUAIKA)
        K.V["ylarivi"] = {"vasen": "Levyjahti", "oikea": "Uusi peli", "alku": round(e + 0.35, 3)}
        e = K.sano("Mitä harvinaisempi vastaus, sitä enemmän pisteitä.", e + 0.6)
        loppu = e + 1.6
    elif osa == 2:
        # Levyhylly ja tasot: tunnettu vastaus ylähyllylle, harvinainen pohjalle.
        K, olio, v = _esimerkki(kertoja, "teaser2", JULKAISUPAIVA.isoformat())
        K.V["ylarivi"] = {"vasen": "Levyjahti", "oikea": "Uusi peli", "alku": 0}
        K.aloita_kysymyksesta()
        e = K.sano("Tässä on Levyjahti, HittiSpotin uusi peli.", 0.15)
        e = K.kirjoita(e + 0.4, v["yleisin"]["teksti"])
        K.V["ylarivi"]["loppu"] = round(e + 0.35, 3)
        lasku = K.vastaa(e + 0.35)
        e = K.sano("Tunnetuin vastaus jää hyllyn ylätasolle.", lasku - 0.2, y=TEKSTITYS_PALJASTUS_Y)
        t = K.seuraava(max(e + 0.5, lasku + 2.2))
        e = K.kirjoita(t + 0.3, v["harvinainen"]["teksti"])
        lasku = K.vastaa(e + 0.35)
        e = K.sano("Mutta harvinaisin päätyy levyhyllyn pohjalle Keräilykappaleeksi!", lasku - 0.2, y=TEKSTITYS_PALJASTUS_Y)
        loppu = e + 0.7
        K.V["himmennys"].append({"alku": round(loppu - 0.2, 3), "loppu": 99, "maara": 0.82})
        tapahtumat = [("isku", "paljastus", x["t"] + LASKEUTUU - 0.7, -10) for x in K.K["toimet"] if x["a"] == "vastaa"]
    else:
        # Esimerkkikysymys ilman vastauksia: kello käy, katsoja vastaa kommentteihin.
        K, olio, _ = _esimerkki(kertoja, "teaser3", JULKAISUPAIVA.isoformat())
        K.V["ylarivi"] = {"vasen": "Levyjahti", "oikea": "Esimerkki", "alku": 0}
        K.aloita_kysymyksesta()
        e = K.sano(f"{VIIKONPAIVA.capitalize()} alkaa Levyjahti. Kokeile jo nyt:", 0.15)
        e = K.sano(kysymys_puheeksi(olio["k"]) + ".", e + 0.25, tekstitys=False)
        e = K.sano("Mitä sinä vastaisit? Kirjoita kommentteihin!", e + 2.2)
        K.V["ylarivi"]["loppu"] = round(e + 0.6, 3)
        loppu = e + 0.6
        K.V["himmennys"].append({"alku": round(loppu - 0.2, 3), "loppu": 99, "maara": 0.82})
        lopetus = {"otsikko": f"Levyjahti alkaa {VIIKONPAIVA}", "osoite": "hittispotti.fi", "y": 200}
    if osa == 1:
        K.V["himmennys"].append({"alku": round(loppu - 0.2, 3), "loppu": 99, "maara": 0.82})
    e = K.sano(f"Levyjahti alkaa {VIIKONPAIVA}, hittispotti.fi!", loppu + 0.3, tekstitys=False)
    K.V["lopetus"] = {**lopetus, "alku": round(loppu, 3)}
    if "ylarivi" in K.V and K.V["ylarivi"].get("loppu") is None:
        K.V["ylarivi"]["loppu"] = round(loppu - 0.2, 3)
    K.K["kesto"] = round(e + 1.3, 3)
    return K, tapahtumat


def julkaisu(kertoja, pvm):
    """Pelin idea alkunäkymästä ja yksi esimerkkikierros alusta tulosnäkymään."""
    K, olio, v = _esimerkki(kertoja, "julkaisu", pvm)
    y, h = v["yleisin"], v["harvinainen"]
    # Koukku: kultainen Keräilykappale putoaa hyllyn pohjalle (kameralento alkaa jo ennen
    # ensimmäistä kuvaa), sitten sivu alusta alkunäkymään.
    K.K["alku"] = [{"a": "aloita"}, {"a": "hyppy", "s": LUKUAIKA}, {"a": "syota", "teksti": h["teksti"]},
                   {"a": "vastaa"}, {"a": "odota", "s": KOUKKU_ENNEN}]
    koukku = LASKEUTUU - KOUKKU_ENNEN + 0.75
    K.toimi(koukku, "lataa")
    hook_isku = 1.1 - KOUKKU_ENNEN
    # Alkunäkymässä tekstitys (peittävä laatikko) pelin esittelytekstin päällä, jotta tasot jäävät näkyviin.
    e = K.sano("Uusi peli Levyjahti on nyt HittiSpotissa!", koukku + 0.15, y=ALKU_Y, peita=".h-ingressi")
    e = K.sano("Keksi vastaus, jota kukaan muu ei keksi.", e + 0.3, y=ALKU_Y, peita=".h-ingressi")
    K.toimi(e + 0.3, "aloita")
    K.toimi(e + 0.3 + 1 / FPS, "hyppy", s=LUKUAIKA)
    K.V["ylarivi"] = {"vasen": "Levyjahti", "oikea": "Esimerkki", "alku": round(e + 0.35, 3)}
    e = K.sano("Esimerkiksi: " + kysymys_puheeksi(olio["k"]) + ".", e + 0.5, tekstitys=False)
    e = K.kirjoita(e + 0.6, y["teksti"])
    K.V["ylarivi"]["loppu"] = round(e + 0.35, 3)
    lasku = K.vastaa(e + 0.35)
    e = K.sano("Tunnetuin vastaus on Radiohitti, kymmenen pistettä.", lasku - 0.1, y=TEKSTITYS_PALJASTUS_Y,
               naytto="Tunnetuin vastaus on Radiohitti, 10 pistettä.")
    t = K.seuraava(max(e + 0.5, lasku + 2.4))
    e = K.kirjoita(t + 0.3, h["teksti"])
    lasku = K.vastaa(e + 0.35)
    e = K.sano("Mutta tämän keksii vain harva: Keräilykappale!", lasku - 0.1, y=TEKSTITYS_PALJASTUS_Y)
    seur = max(e + 0.6, lasku + 2.6)
    K.seuraava(seur, kysymys=False)
    e = K.sano("Pelaa Levyjahtia nyt!", seur + 0.9, tekstitys=False)
    K.V["lopetus"] = {"alku": round(seur + 1.0, 3), "otsikko": "Pelaa Levyjahtia nyt!", "osoite": "hittispotti.fi/levyjahti",
                      "pohja": LOPETUS_POHJA, "peita": ".h-tulos-otsikko, .h-pisteet"}
    K.K["kesto"] = round(e + 1.6, 3)
    if y["pisteet"] != 10 or y["taso"] != 1 or h["taso"] != 5:
        raise SystemExit("Julkaisuvideon esimerkin tasot eivät ole enää Radiohitti 10 p ja Keräilykappale; tarkista levyjahti.json.")
    tapahtumat = [("isku", "paljastus", x["t"] + LASKEUTUU - 0.7, -10) for x in K.K["toimet"] if x["a"] == "vastaa"]
    tapahtumat.append(("isku", "paljastus", hook_isku, -10))
    return K, tapahtumat


def tee(args, tyyppi, pvm):
    import ilta
    import kuvateksti
    kertoja = Kertoja(P.VALIMUISTI / "puhe", hiljainen=args.ei_puhetta)
    if kertoja.hiljainen:
        if args.vaadi_puhe:
            raise SystemExit("ELEVENLABS_API_KEY puuttuu, eikä videota tehdä ilman puhetta (--vaadi-puhe).")
        print("Puhe: hiljainen arvio (ei ääntä, tekstitykset arvioiduissa kohdissa).")
    testi = getattr(args, "levyjahti_testi", False)
    if tyyppi == "levyjahti":
        v = valitse_haaste(pvm, testi, getattr(args, "levyjahti_data", None))
        for avain in ("yleisin", "harvinainen"):
            v[avain]["teksti"] = kirjoitusasu(v["id"], v[avain]["vastaus"], v[avain]["nimi"])
        v["pelipaiva"] = v["paiva"] or pvm
        if v["paiva"] and not testi:
            pd = date.fromisoformat(v["paiva"])
            oikea = f"Kysymys {pd.day}.{pd.month}."
        else:
            oikea = "Testidata"
        K, tapahtumat = haaste(kertoja, v, oikea)
        tiedot = {"vastanneita": v["yhteensa"], "harvinainen_n": v["harvinainen"]["n"]}
    elif tyyppi == "levyjahti-teaser":
        osa = getattr(args, "osa", None) or TEASERIT.get(pvm, 1)
        K, tapahtumat = teaser(kertoja, osa, pvm)
        tiedot = {"osa": osa}
        print(f"Levyjahti-teaser, osa {osa}.")
    else:
        K, tapahtumat = julkaisu(kertoja, JULKAISUPAIVA.isoformat())
        tiedot = {}
    kesto = K.K["kesto"]
    print(f"Kesto {kesto:.1f} s, {len(K.puheet)} repliikkiä.")
    if kesto > KESTO_MAX:
        raise SystemExit(f"Kesto {kesto:.1f} s ylittää {KESTO_MAX:.0f} s (video/TYYLI.md).")
    if tyyppi == "levyjahti" and not 15 <= kesto <= 25.5:
        print(f"::warning::Haastevideon kesto {kesto:.1f} s (tavoite 15-25 s).")

    P.ULOS.mkdir(exist_ok=True)
    nimi = f"hittispotti-ilta-{pvm}-{tyyppi}" + ("-ei-puhetta" if kertoja.hiljainen else "")
    ulos = Path(args.ulos) if args.ulos else P.ULOS / f"{nimi}.mp4"
    mg = {"normaali": 1.0, "hiljaa": P.MUSIIKKI_HILJAA, "ei": 0.0}.get(args.musiikki, P.MUSIIKKI_HILJAA)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "kasikirjoitus.json").write_text(json.dumps(K.K, ensure_ascii=False), encoding="utf-8")
        edessa, musa = P.miksaa(kesto, K.puheet, [], [], [])
        print("Nauhoitetaan peliä...")
        kaappaukset = P.ULOS / "kaappaukset" / f"ilta-{pvm}-{tyyppi}"
        shutil.rmtree(kaappaukset, ignore_errors=True)
        tulos = subprocess.run(["node", str(PELI), str(tmp / "kasikirjoitus.json"), str(tmp / "kuva.mp4"), str(kaappaukset)])
        if tulos.returncode:
            raise SystemExit("Pelin nauhoitus tai tekstikerroksen tarkistus epäonnistui (ks. TURVA-ALUE- ja PIENI TEKSTI -rivit).")
        r = edessa + mg * musa
        if args.tehosteet != "ei":
            r = r + ilta.tehosteet(len(r), tapahtumat, [], K.puheet)
        P.kirjoita_wav(r / (np.max(np.abs(r)) + 1e-9) * 0.9, tmp / "aani.wav")
        # Kaksivaiheinen loudnorm: lyhyissä videoissa yksivaiheinen jää jopa 1 LU sivuun -14 LUFS:sta.
        mitta = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(tmp / "aani.wav"), "-af",
                                "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                               capture_output=True, text=True).stderr
        m = json.loads(mitta[mitta.rindex("{"):mitta.rindex("}") + 1])
        suodin = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}"
                  f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(tmp / "kuva.mp4"), "-i", str(tmp / "aani.wav"),
                        "-c:v", "copy", "-af", suodin, "-ar", "48000", "-c:a", "aac",
                        "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(ulos)], check=True)
    print(f"Valmis: {ulos} ({kesto:.1f} s)")
    kuvateksti.tallenna(ulos, tiedot)
    if kertoja.merkkeja:
        print(f"ElevenLabs: {kertoja.merkkeja} merkkiä tilattu (loput välimuistista).")
    return [ulos]
