"""Levyjahti-videot (iltavideon tyypit, video/ilta.py kutsuu tätä).

    python3 video/generoi.py ilta --tyyppi levyjahti --pvm 2027-01-16
    python3 video/generoi.py ilta --tyyppi levyjahti-teaser --osa 2 --pvm 2027-01-05
    python3 video/generoi.py ilta --tyyppi levyjahti-julkaisu --pvm 2027-01-07

Levyjahti (hittispotti.fi/levyjahti, tiedostoissa harvinainen) julkaistaan
to 7.1.2027. Videot, kaikki 1080 x 1920, ilman biisipätkiä:

    levyjahti           haaste, 15-25 s: kertoja lukee menneen päivän
                        kysymyksen ("Keksi vastaus, jota kukaan muu ei
                        keksi"), 5 s hiljainen kello ja pelin levyhylly,
                        paljastus: yleisin vastaus ja osuus vastanneista
                        omalla tasollaan (yleensä Radiohitti) ja yksi
                        Keräilykappale ("Vain N pelaajaa keksi tämän"),
                        loppu: "Kirjoita harvinaisin vastauksesi
                        kommentteihin!" ja hittispotti.fi/levyjahti.
                        Viikonloppujen kierrossa 16.1.2027 alkaen.
    levyjahti-teaser    ma 4.1. (osa 1: uusi peli tulossa), ti 5.1.
                        (osa 2: levyhylly ja tasot), ke 6.1. (osa 3:
                        esimerkkikysymys ilman vastauksia). Ei osoitetta
                        /levyjahti, vaan "hittispotti.fi" ja "torstaina".
    levyjahti-julkaisu  to 7.1., julkaistaan klo 19 (julkaisut.json:n
                        julkaisuaika): pelin idea ja yksi esimerkkikysymys
                        paljastuksineen.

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

ESIMERKIT (teaser 3 ja julkaisu)

video/levyjahti.json: kysymykset pankin järjestyksen lopusta (päivän
pelissä aikaisintaan noin 100 päivän päästä julkaisusta), tarkistetaan
ajossa tulevia päiviä vastaan. Julkaisuvideossa ei ole vielä pelaajien
vastauksia: yleisin on tunnetuin sopiva vastaus ja harvinainen pelin
ennusteen mukainen Keräilykappale (tunniste levyjahti.json:ssa).
Ruudulla ei lukuja, vain tasot ("Tunnetuin vastaus", "Tämän keksii vain harva").
"""
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import tempfile
import urllib.request
from datetime import date, timedelta
from pathlib import Path

import numpy as np

import paivittainen as P
from paivittainen import SR, sanat, sanoin, Kertoja

POHJA = P.TAALLA / "pohjat" / "automaatti" / "levyjahti.html"
ASETUKSET = P.TAALLA / "levyjahti.json"
APURI = P.TAALLA / "levyjahti.mjs"
JULKAISUPAIVA = date(2027, 1, 7)
VIIKONPAIVA = "torstaina"            # julkaisupäivä teasereissa
TEASERIT = {"2027-01-04": 1, "2027-01-05": 2, "2027-01-06": 3}
TYYPIT = ("levyjahti", "levyjahti-teaser", "levyjahti-julkaisu")
KELLO = 5.0
MENNEET_PV = 35          # haasteen kysymys enintään näin monen päivän takaa
VIIKKO_PV = 7            # ...mieluiten vähintään viikon takaa
PAATTYNYT_PV = 3         # päivä on pelattavissa seuraavana päivänä; video tehdään iltaa ennen
TULEVAT_PV = 90
VASTAUKSIA_MIN = 30
TASONIMET = ["", "Radiohitti", "Soittolistalla", "B-puoli", "Levyhyllyn pohjalta", "Keräilykappale"]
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
        if not harvat:
            continue
        p = paiva_kysymys.get(k)
        vanha = testi or (p and date.fromisoformat(p) <= j - timedelta(days=VIIKKO_PV))
        ehdot.append({"id": k, "kysymys": arvio["kysymys"], "paiva": p, "vanha": bool(vanha), "yhteensa": yht,
                      "yleisin": yleisin, "harvinainen": harvat[0]})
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


def esimerkki(avain, pvm):
    """Teaserin tai julkaisuvideon esimerkkikysymys (levyjahti.json), ei tulevien päivien kysymys."""
    a = asetukset()[avain]
    j = date.fromisoformat(pvm)
    tulevat = {k for ids in paivat(j - timedelta(days=1), j + timedelta(days=TULEVAT_PV)).values() for k in ids}
    if a["kysymys"] in tulevat:
        raise SystemExit(f"Esimerkkikysymys ({avain}) on päivän pelissä {TULEVAT_PV} päivän sisällä; vaihda se levyjahti.json:ssa.")
    if "harvinainen" not in a:
        return {"kysymys": apuri("ennuste", a["kysymys"])["kysymys"]}
    e = apuri("ennuste", a["kysymys"])
    harv = next((x for x in e["keraily"] if x["id"] == a["harvinainen"]), None)
    if not harv:
        raise SystemExit("Julkaisuvideon harvinainen vastaus ei ole enää ennusteen mukaan Keräilykappale; vaihda se levyjahti.json:ssa.")
    return {"kysymys": e["kysymys"], "yleisin": e["yleisin"], "harvinainen": harv}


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


def _puhuja(kertoja, puheet):
    def sano(teksti, t, tekstitys=True):
        r = kertoja.sano(sanat(teksti))
        puheet.append((t, r, tekstitys))
        return t + r.kesto
    return sano


def otsikko(sano, t, puhe, iso, selitys="", luku=0.9, merkki=False, koko=200, tekstitys=False):
    e = sano(puhe, t + 0.15, tekstitys)
    return {"alku": t, "loppu": e + luku, "iso": iso, "selitys": selitys, "merkki": merkki, "koko": koko}


def kysymys_ja_kello(sano, t, kysymys, tagi=True):
    """Tagi ääneen, kysymys ääneen, sitten hiljainen kello. Palauttaa (ajat, kellon loppu)."""
    alku = t
    e = t
    if tagi:
        e = sano("Keksi vastaus, jota kukaan muu ei keksi!", t + 0.15, tekstitys=False)   # ruudulla
    e = sano(kysymys_puheeksi(kysymys) + ".", e + 0.25, tekstitys=False)                  # ruudulla isona
    kello = [round(e + 0.5, 3), round(e + 0.5 + KELLO, 3)]
    return {"kysymys": alku, "kello": kello}, kello[1]


def haaste(kertoja, v):
    puheet = []
    sano = _puhuja(kertoja, puheet)
    ajat, e = kysymys_ja_kello(sano, 0.0, v["kysymys"])
    y, h = v["yleisin"], v["harvinainen"]
    pros = round(100 * y["n"] / v["yhteensa"])
    pal1 = e + 0.35
    # Osuus on ruudulla; ääneen vain nimi, jotta haaste pysyy 15-25 s:ssa.
    e = sano(f"Yleisin vastaus: {y['nimi']}!", pal1 + 0.3, tekstitys=False)
    pal2 = max(e + 0.6, pal1 + 2.8)
    n = "vain yksi pelaaja" if h["n"] == 1 else f"vain {sanoin(h['n']) if h['n'] <= 100 else h['n']} pelaajaa"
    e = sano(f"Mutta tämän keksi {n}: {h['nimi']}!", pal2 + 0.3, tekstitys=False)
    loppu = max(e + 0.6, pal2 + 2.6)
    e = sano("Kirjoita harvinaisin vastauksesi kommentteihin!", loppu + 0.25, tekstitys=False)
    ajat.update(pal1=pal1, pal2=pal2, loppu=loppu, kesto=e + 1.1)
    nayta = {
        "yleisin": {"nimi": y["nimi"], "taso": y["taso"], "teksti": f"Yleisin, {pros} % vastanneista"},
        "harvinainen": {"nimi": h["nimi"], "taso": h["taso"],
                        "teksti": "Vain yksi pelaaja keksi tämän" if h["n"] == 1 else f"Vain {h['n']} pelaajaa keksi tämän"},
        "lopetus": {"otsikko": "Kirjoita harvinaisin vastauksesi kommentteihin! 👇", "osoite": "hittispotti.fi/levyjahti"},
    }
    tapahtumat = [("nousu", "jannite", ajat["kello"][0], pal1, -8), ("isku", "paljastus", pal1 - 0.08, -8),
                  ("isku", "paljastus", pal2 - 0.08, -8)]
    return ajat, puheet, tapahtumat, nayta


def teaser(kertoja, osa, kysymys=None):
    puheet = []
    sano = _puhuja(kertoja, puheet)
    lopetus = {"otsikko": "Levyjahti", "ala": f"Uusi peli {VIIKONPAIVA}", "osoite": "hittispotti.fi"}
    ajat, nayta, tapahtumat = {}, {}, []
    if osa == 1:
        o1 = otsikko(sano, 0.0, "HittiSpottiin tulee uusi peli!", "Uusi peli", f"tulossa {VIIKONPAIVA}")
        o2 = otsikko(sano, o1["loppu"], "Sen nimi on Levyjahti.", "Levyjahti", merkki=True)
        o3 = otsikko(sano, o2["loppu"], "Keksi vastaus, jota kukaan muu ei keksi.",
                     "Keksi vastaus, jota kukaan muu ei keksi", koko=120, luku=1.2)
        loppu = o3["loppu"] + 0.35   # otsikko ehtii häipyä ennen lopputaulua
        e = sano(f"Levyjahti alkaa {VIIKONPAIVA}!", loppu + 0.3, tekstitys=False)
        ajat = {"otsikot": [o1, o2, o3], "loppu": loppu, "kesto": max(e + 1.3, loppu + 3.2)}
        tapahtumat = [("isku", "suhahdus", o2["alku"] - 0.2, -8), ("isku", "paljastus", o2["alku"] + 0.05, -8)]
    elif osa == 2:
        o1 = otsikko(sano, 0.0, "Uusi peli: Levyjahti!", "Levyjahti", f"uusi peli {VIIKONPAIVA}", merkki=True, luku=0.5)
        t = o1["loppu"] + 0.1
        e = sano("Mitä harvinaisempi vastaus, sitä syvemmälle levyhyllyyn.", t + 0.2, tekstitys=False)
        valot = []
        for i, nimi in enumerate(TASONIMET[1:]):
            valot.append(round(e + 0.2, 3))
            e = sano(("Ja " if i == 4 else "") + nimi + ("!" if i == 4 else "."), e + 0.2, tekstitys=False)
        e = sano("Sen keksii vain harva.", e + 0.4)
        loppu = e + 0.8
        e = sano(f"Levyjahti alkaa {VIIKONPAIVA}!", loppu + 0.3, tekstitys=False)
        ajat = {"otsikot": [o1], "kysymys": t, "hylly": [t, loppu], "valot": valot, "loppu": loppu,
                "kesto": max(e + 1.3, loppu + 3.2)}
        nayta = {"kysymys": "Mitä harvinaisempi vastaus, sitä syvemmälle levyhyllyyn"}
        tapahtumat = [("isku", "suhahdus", t - 0.2, -8)]
    else:
        ajat, e = kysymys_ja_kello(sano, 0.0, kysymys)
        loppu = e + 0.3
        e = sano("Kirjoita vastauksesi kommentteihin!", loppu + 0.3, tekstitys=False)
        e = sano(f"Levyjahti alkaa {VIIKONPAIVA}!", e + 0.3, tekstitys=False)
        ajat.update(loppu=loppu, kesto=e + 1.3)
        lopetus = {"otsikko": "Kirjoita vastauksesi kommentteihin! 👇", "ala": f"Levyjahti alkaa {VIIKONPAIVA}",
                   "osoite": "hittispotti.fi"}
        nayta = {"kysymys": kysymys}
        tapahtumat = [("nousu", "jannite", ajat["kello"][0], ajat["kello"][1], -10)]
    nayta["lopetus"] = lopetus
    return ajat, puheet, tapahtumat, nayta


def julkaisu(kertoja, esim):
    puheet = []
    sano = _puhuja(kertoja, puheet)
    o1 = otsikko(sano, 0.0, "Uusi peli on täällä: Levyjahti!", "Levyjahti", "uusi peli HittiSpotissa", merkki=True, luku=0.6)
    o2 = otsikko(sano, o1["loppu"], "Seitsemän kysymystä joka päivä.", "7 kysymystä", "joka päivä", luku=0.6)
    o3 = otsikko(sano, o2["loppu"], "Keksi vastaus, jota kukaan muu ei keksi.",
                 "Keksi vastaus, jota kukaan muu ei keksi", koko=120, luku=0.8)
    t = o3["loppu"] + 0.1
    e = sano("Mitä harvinaisempi vastaus, sitä syvemmälle levyhyllyyn.", t + 0.2, tekstitys=False)
    valot = [round(t + 0.5 + 0.45 * i, 3) for i in range(5)]
    hylly_loppu = max(e + 0.5, valot[-1] + 1.0)
    esimerkki_alku = hylly_loppu + 0.35
    e = sano("Esimerkiksi:", esimerkki_alku + 0.1)
    e = sano(kysymys_puheeksi(esim["kysymys"]) + ".", e + 0.15, tekstitys=False)
    kello = [round(e + 0.5, 3), round(e + 0.5 + KELLO, 3)]
    y, h = esim["yleisin"], esim["harvinainen"]
    pal1 = kello[1] + 0.35
    e = sano(f"{y['nimi']} on {TASONIMET[y['taso']]}.", pal1 + 0.35, tekstitys=False)
    pal2 = e + 0.5
    e = sano(f"Mutta {h['nimi']} on {TASONIMET[h['taso']]}!", pal2 + 0.35, tekstitys=False)
    loppu = max(e + 0.8, pal2 + 2.6)
    e = sano("Pelaa nyt HittiSpotissa!", loppu + 0.3, tekstitys=False)
    ajat = {"otsikot": [o1, o2, o3], "hylly": [t, hylly_loppu], "valot": valot, "esimerkki": esimerkki_alku,
            "kysymys": esimerkki_alku, "kello": kello, "pal1": pal1, "pal2": pal2, "loppu": loppu, "kesto": e + 1.3}
    nayta = {
        "kysymys": esim["kysymys"],
        "yleisin": {"nimi": y["nimi"], "taso": y["taso"], "teksti": "Tunnetuin vastaus"},
        "harvinainen": {"nimi": h["nimi"], "taso": h["taso"], "teksti": "Tämän keksii vain harva"},
        "lopetus": {"otsikko": "Pelaa Levyjahtia nyt!", "osoite": "hittispotti.fi/levyjahti"},
    }
    tapahtumat = [("isku", "suhahdus", t - 0.2, -8), ("isku", "suhahdus", esimerkki_alku - 0.2, -8),
                  ("nousu", "jannite", kello[0], pal1, -8), ("isku", "paljastus", pal1 - 0.08, -8),
                  ("isku", "paljastus", pal2 - 0.08, -8)]
    return ajat, puheet, tapahtumat, nayta


# ---------------------------------------------------------------- pääohjelma

def tee(args, tyyppi, pvm):
    import ilta
    import kuvateksti
    d = date.fromisoformat(pvm)
    kertoja = Kertoja(P.VALIMUISTI / "puhe", hiljainen=args.ei_puhetta)
    if kertoja.hiljainen:
        if args.vaadi_puhe:
            raise SystemExit("ELEVENLABS_API_KEY puuttuu, eikä videota tehdä ilman puhetta (--vaadi-puhe).")
        print("Puhe: hiljainen arvio (ei ääntä, tekstitykset arvioiduissa kohdissa).")
    testi = getattr(args, "levyjahti_testi", False)
    if tyyppi == "levyjahti":
        v = valitse_haaste(pvm, testi, getattr(args, "levyjahti_data", None))
        ajat, puheet, tapahtumat, nayta = haaste(kertoja, v)
        nayta["kysymys"] = v["kysymys"]
        if v["paiva"] and not testi:
            pd = date.fromisoformat(v["paiva"])
            nayta["pvm"] = f"{pd.day}.{pd.month}."
        else:
            nayta["pvm"] = "testidata"
        tiedot = {"vastanneita": v["yhteensa"], "harvinainen_n": v["harvinainen"]["n"]}
    elif tyyppi == "levyjahti-teaser":
        osa = getattr(args, "osa", None) or TEASERIT.get(pvm, 1)
        kysymys = esimerkki("teaser", pvm)["kysymys"] if osa == 3 else None
        ajat, puheet, tapahtumat, nayta = teaser(kertoja, osa, kysymys)
        tiedot = {"osa": osa}
        print(f"Levyjahti-teaser, osa {osa}.")
    else:
        ajat, puheet, tapahtumat, nayta = julkaisu(kertoja, esimerkki("julkaisu", pvm))
        tiedot = {}
    print(f"Kesto {ajat['kesto']:.1f} s, {len(puheet)} repliikkiä.")
    if ajat["kesto"] > P.KESTO_MAX:
        raise SystemExit(f"Kesto {ajat['kesto']:.1f} s ylittää {P.KESTO_MAX:.0f} s (video/TYYLI.md).")
    if tyyppi == "levyjahti" and not 15 <= ajat["kesto"] <= 25.5:
        print(f"::warning::Haastevideon kesto {ajat['kesto']:.1f} s (tavoite 15-25 s).")

    data = {"tila": "haaste" if tyyppi == "levyjahti" else "julkaisu" if tyyppi == "levyjahti-julkaisu" else f"teaser{tiedot['osa']}",
            "bpm": P.BPM, "ajat": ajat, **nayta,
            "sanat": [{**s, "a": round(t + s["a"], 3), "b": round(t + s["b"], 3)}
                      for t, r, nakyy in puheet if nakyy for s in r.sanat]}
    P.ULOS.mkdir(exist_ok=True)
    nimi = f"hittispotti-ilta-{pvm}-{tyyppi}" + ("-ei-puhetta" if kertoja.hiljainen else "")
    ulos = Path(args.ulos) if args.ulos else P.ULOS / f"{nimi}.mp4"
    mg = {"normaali": 1.0, "hiljaa": P.MUSIIKKI_HILJAA, "ei": 0.0}.get(args.musiikki, P.MUSIIKKI_HILJAA)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "data.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        edessa, musa = P.miksaa(ajat["kesto"], puheet, [], [], [])
        print("Renderöidään kuvat...")
        kaappaukset = P.ULOS / "kaappaukset" / f"ilta-{pvm}-{tyyppi}"
        shutil.rmtree(kaappaukset, ignore_errors=True)
        tulos = subprocess.run(["node", str(P.TAALLA / "renderoi.js"), str(POHJA), str(tmp / "data.json"),
                                str(tmp / "kuva.mp4"), str(kaappaukset)])
        if tulos.returncode:
            raise SystemExit("Renderöinti tai asettelun tarkistus epäonnistui (ks. KESKITYS- ja TURVA-ALUE-rivit).")
        r = edessa + mg * musa
        if args.tehosteet != "ei":
            r = r + ilta.tehosteet(len(r), tapahtumat, [], puheet)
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
    print(f"Valmis: {ulos} ({ajat['kesto']:.1f} s)")
    kuvateksti.tallenna(ulos, tiedot)
    if kertoja.merkkeja:
        print(f"ElevenLabs: {kertoja.merkkeja} merkkiä tilattu (loput välimuistista).")
    return [ulos]
