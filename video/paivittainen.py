"""Päivittäinen TikTok-arvausvideo: kolme biisiä eiliseltä päivältä.

    python3 video/generoi.py paiva [--pvm 2026-12-18] [--ei-puhetta]

Tulos: output/hittispotti-paiva-<pvm>.mp4, 1080 x 1920, 30 fps, tavoite noin 25 s, enintään 30 s.

MISTÄ BIISIT

Eilinen päivä scripts/arkisto.mjs:n menneet()-funktiosta: kiinnitetyt
päivät arkisto.json:sta, loput pelin omalla arvonnalla. Funktio ei koskaan
palauta kuluvaa päivää, joten video ei voi paljastaa tämän päivän
vastauksia. Päivämäärä on Suomen aikaa.

Viidestä biisistä valitaan kolme. Jos tilastopalvelimella on biisistä
tarpeeksi kierroksia (TILASTO_MIN), koukku on oikea luku: "Vain X %
tunnisti viimeisen biisin 0,1 sekunnista", ja se biisi soitetaan
viimeisenä. Muuten koukku on geneerinen. Lukuja ei koskaan keksitä.

RAKENNE (testi-2:n mukaan)

Koukku -> 3 x [intro, 0,1 s kahdesti, 0,5 s, 2 s, 3-2-1, paljastus]
-> tulostaulu. Ajoitus lasketaan puheen pituuksista: kertoja puhuu
väleissä mutta ei koskaan pätkän päällä.

ÄÄNI

Taustamusiikki on syntetisoitu (video/pohjat/mainokset/aanet.py), joten
sillä ei ole muita oikeudenhaltijoita. Se hiljenee puheen alle ja vaikenee
pätkien ajaksi. Pätkät ovat pelin kohdasta (alun hiljaisuus ohitetaan kuten
app.js:n findAudioStart) ja tasattu samaan tehollisarvoon. Lopuksi koko
miksaus normalisoidaan -14 LUFSiin.
"""
import base64
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import wave
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path

import numpy as np

TAALLA = Path(__file__).resolve().parent
JUURI = TAALLA.parent
POHJA = TAALLA / "pohjat" / "automaatti" / "paivittainen.html"
ULOS = JUURI / "output"
VALIMUISTI = ULOS / ".valimuisti"
TILASTOT = "https://hittispotti-tilastot.hittispotti.workers.dev"
UA = "Mozilla/5.0 (HittiSpotti-video)"
SR = 44100
TILASTO_MIN = 30     # vähintään näin monta kierrosta ennen kuin lukua käytetään
BPM = 116
JOULU_BPM = 104   # joulupikakierroksen taustamusiikki (video/ilta.py)

sys.path.insert(0, str(TAALLA / "pohjat" / "mainokset"))
import aanet  # noqa: E402  (syntetisoitu musiikki ja tehosteet)
from puhe import Kertoja  # noqa: E402

TASOT = ["", "helppo", "keskitaso", "vaikea", "mestari", "mahdoton"]
JARJ = ["", "Ensimmäinen", "Toinen", "Kolmas"]


# ---------------------------------------------------------------- data

def eilinen(pvm=None):
    """(pvm, [biisit]) viimeisimmältä menneeltä päivältä tai annetulta päivältä.

    Annettu päivä voi olla myös kuluva pelipäivä: yöajo tekee klo 20 jälkeen
    seuraavan aamun videon tämän päivän biiseistä (.github/workflows/video.yml).
    Tulevia päiviä ei hyväksytä."""
    koodi = """
import("./scripts/arkisto.mjs").then((m) => {
  const k0 = process.argv[1], raja = process.argv[2];
  const p = raja ? m.menneet(raja) : m.menneet();
  const k = k0 || Object.keys(p).sort().at(-1);
  if (!p[k]) { console.error("Päivää " + k + " ei ole menneissä päivissä."); process.exit(3); }
  console.log(JSON.stringify({ pvm: k, b: p[k].b }));
});"""
    if pvm and pvm > datetime.now(ZoneInfo("Europe/Helsinki")).date().isoformat():
        raise SystemExit(f"Päivä {pvm} on tulevaisuudessa; aamuvideo tehdään vain alkaneesta pelipäivästä.")
    # menneet(raja) antaa päivät ennen rajaa, joten raja = annettu päivä + 1.
    raja = (date.fromisoformat(pvm) + timedelta(days=1)).isoformat() if pvm else ""
    tulos = subprocess.run(["node", "-e", koodi, pvm or "", raja], cwd=JUURI, capture_output=True, text=True)
    if tulos.returncode:
        raise SystemExit(tulos.stderr.strip() or "arkisto.mjs kaatui")
    d = json.loads(tulos.stdout)
    # Vuosi aina katalogista, kuten pelissä: arkisto.json:n kiinnitetyissä
    # päivissä voi olla vuosi ennen katalogin korjauksia.
    vuodet = {s["id"]: s["year"] for s in json.loads((JUURI / "katalogi.json").read_text(encoding="utf-8"))}
    for b in d["b"]:
        b["v"] = vuodet.get(b["id"], b["v"])
    return d["pvm"], d["b"]


def hae(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def tilastot(idt):
    """{id: (kierroksia, tunnistettu 0,1 s:sta, tunnistettu kaikkiaan)} tilastopalvelimen
    julkisesta koosteesta."""
    try:
        rivit = json.loads(hae(f"{TILASTOT}/koonti?id={','.join(map(str, idt))}", 20))
    except Exception as e:
        print(f"Tilastoja ei saatu ({e}); koukku on geneerinen.")
        return {}
    tulos = {}
    for r in rivit:
        a = [int(x or 0) for x in (r.get("a") or [])] or [0]
        tulos[r["id"]] = (int(r.get("n") or 0), a[0], sum(a))
    return tulos


TASOT_VIDEOON = (1, 2, 3)   # TYYLI.md: Helppo, Keskitaso ja Vaikea


def valitse(biisit, tilasto):
    """Kolme laajasti tunnettua biisiä ja koukun luku (TYYLI.md, Biisivalinta).

    Biisit tulevat tasoilta Helppo, Keskitaso ja Vaikea, kultakin tasolta
    parhaiten tunnistettu. Pelissä on yksi biisi tasoa kohti, joten
    vuosikymmenten sekoitus on päivän oma. Koukun luku on näistä kolmesta
    pienin 0,1 s:n tunnistusosuus, ja sen biisi soi viimeisenä."""
    def tunnistus(b):
        n, _, kaikki = tilasto.get(b["id"], (0, 0, 0))
        return kaikki / n if n >= TILASTO_MIN else -1

    valitut = []
    for taso in TASOT_VIDEOON:
        ehdokkaat = [b for b in biisit if b["taso"] == taso]
        if ehdokkaat:
            valitut.append(max(ehdokkaat, key=tunnistus))
    for b in sorted(biisit, key=lambda x: x["taso"]):   # varalla, jos taso puuttuu
        if len(valitut) >= 3:
            break
        if b not in valitut:
            valitut.append(b)
    valitut.sort(key=lambda x: x["taso"])
    kelpaa = [(b, *tilasto[b["id"]][:2]) for b in valitut
              if tilasto.get(b["id"], (0,))[0] >= TILASTO_MIN]
    if not kelpaa:
        return valitut, None
    b, n, a0 = min(kelpaa, key=lambda x: (x[2] / x[1], -x[1]))
    return [x for x in valitut if x is not b] + [b], {"n": n, "a0": a0}


def esikuuntelu(biisi_id, songs):
    kohde = VALIMUISTI / "aani" / f"{biisi_id}.m4a"
    if kohde.exists():
        return kohde
    kohde.parent.mkdir(parents=True, exist_ok=True)
    url = (songs.get(biisi_id) or {}).get("preview")
    if url:
        try:
            kohde.write_bytes(hae(url))
            return kohde
        except Exception:
            pass
    tulos = json.loads(hae(f"https://itunes.apple.com/lookup?id={biisi_id}&country=fi"))
    osumat = [x for x in tulos.get("results", []) if x.get("previewUrl")]
    if not osumat:
        raise SystemExit(f"Biisille {biisi_id} ei löytynyt esikuuntelua.")
    kohde.write_bytes(hae(osumat[0]["previewUrl"]))
    return kohde


def kansi(biisi_id, songs):
    """Kansikuva data-URI:na, 600 x 600."""
    kohde = VALIMUISTI / "kannet" / f"{biisi_id}.jpg"
    if not kohde.exists():
        kohde.parent.mkdir(parents=True, exist_ok=True)
        url = (songs.get(biisi_id) or {}).get("art")
        if not url:
            tulos = json.loads(hae(f"https://itunes.apple.com/lookup?id={biisi_id}&country=fi"))
            url = next((x["artworkUrl100"] for x in tulos.get("results", []) if x.get("artworkUrl100")), None)
        if not url:
            raise SystemExit(f"Biisille {biisi_id} ei löytynyt kansikuvaa.")
        url = re.sub(r"/\d+x\d+bb\.", "/600x600bb.", url)
        kohde.write_bytes(hae(url))
    return "data:image/jpeg;base64," + base64.b64encode(kohde.read_bytes()).decode()


# ---------------------------------------------------------------- ääni

def lue_aani(polku):
    raaka = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(polku), "-f", "f32le", "-ac", "1",
                            "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raaka, dtype=np.float32).astype(np.float64)


def aanen_alku(x):
    """Sama kuin app.js:n findAudioStart."""
    huippu = float(np.max(np.abs(x))) if len(x) else 0.0
    if huippu < 0.005:
        return 0
    kynnys = max(huippu * 0.02, 0.004)
    ikkuna = max(1, round(SR * 0.01))
    n = len(x) // ikkuna
    rms = np.sqrt(np.mean(x[:n * ikkuna].reshape(n, ikkuna) ** 2, axis=1))
    yli = np.nonzero(rms >= kynnys)[0]
    if not len(yli):
        return 0
    return max(0, int(yli[0] * ikkuna - 0.03 * SR))


def normalisoi(x, alku, tavoite=0.2):
    """Tehollisarvo pätkäalueelta (2 s) tavoitteeseen, huiput pehmeästi rajattuina."""
    rms = np.sqrt(np.mean(x[alku:alku + 2 * SR] ** 2)) + 1e-9
    y = x * (tavoite / rms)
    return np.where(np.abs(y) > 0.9, np.sign(y) * (0.9 + 0.1 * np.tanh((np.abs(y) - 0.9) / 0.1)), y)


def pala(x, alku, kesto, hiv=0.02):
    s = x[alku:alku + int(kesto * SR)].copy()
    h = int(min(hiv, kesto / 4) * SR)
    if h:
        s[:h] *= np.linspace(0, 1, h)
        s[-h:] *= np.linspace(1, 0, h)
    return s


def lisaa(raita, s, t, gain=1.0):
    i = int(round(t * SR))
    if i < 0 or i >= len(raita):
        return
    s = s[:len(raita) - i]
    raita[i:i + len(s)] += s * gain


def kayra(n, alueet, oletus, ramppi=0.08):
    """Vahvistuskäyrä: alueet [(a, b, taso)] pienin voittaa, reunat pehmeinä."""
    g = np.full(n, oletus, dtype=np.float64)
    for a, b, taso in alueet:
        i, j = max(0, int(a * SR)), min(n, int(b * SR))
        g[i:j] = np.minimum(g[i:j], taso)
    k = int(ramppi * SR)
    ydin = np.ones(k) / k
    return np.convolve(np.pad(g, (k, k), mode="edge"), ydin, mode="same")[k:-k]


# ---------------------------------------------------------------- teksti

YKS = ["nolla", "yksi", "kaksi", "kolme", "neljä", "viisi", "kuusi", "seitsemän", "kahdeksan", "yhdeksän"]


def sanoin(n):
    if n < 10:
        return YKS[n]
    if n == 10:
        return "kymmenen"
    if n < 20:
        return YKS[n - 10] + "toista"
    if n == 100:
        return "sata"
    k, y = divmod(n, 10)
    return YKS[k] + "kymmentä" + (YKS[y] if y else "")


def siisti(nimi):
    """Pois (feat. ...), (Remastered) ja vastaavat: ne eivät kuulu ääneen luettuun nimeen."""
    nimi = re.sub(r"\s*[\(\[](feat\.?|ft\.?|with|featuring)\s[^\)\]]*[\)\]]", "", nimi, flags=re.I)
    nimi = re.sub(r"\s*[\(\[][^\)\]]*(remaster|version|versio|edit|mix|live)[^\)\]]*[\)\]]", "", nimi, flags=re.I)
    nimi = re.sub(r"\s+-\s+.*(remaster|version|edit).*$", "", nimi, flags=re.I)
    return nimi.strip()


def puheeksi(teksti):
    """Numerot ja prosentit sanoiksi, ettei puhesyntetisaattori lue niitä oudosti."""
    # Ääntämissanakirjan nimet ("2. Maanantai", "Neon 2") jätetään ennalleen:
    # sanakirja lausuu ne itse.
    from puhe import SANAKIRJA
    avaimet = sorted((k for k in SANAKIRJA if re.search(r"\d", k)), key=len, reverse=True)
    if avaimet:
        malli = "(" + "|".join(r"(?<!\w)" + re.escape(k) + r"(?!\w)" for k in avaimet) + ")"
        return "".join(o if i % 2 else puheeksi_osa(o) for i, o in enumerate(re.split(malli, teksti)))
    return puheeksi_osa(teksti)


def puheeksi_osa(teksti):
    teksti = re.sub(r"(\d+)\s*%", lambda m: f"{m.group(1)} prosenttia", teksti)
    return re.sub(r"\b\d{1,3}\b", lambda m: sanoin(int(m.group())) if int(m.group()) <= 100 else m.group(), teksti)


def sanat(teksti):
    return [(puheeksi(teksti), None)]


def sanat_luvuin(teksti):
    """Kuten sanat(), mutta tekstityksessä luvut numeroina ("12 %"), puheessa sanoina."""
    osat = []
    for i, o in enumerate(re.split(r"(\d+\s*%|\d+)", teksti)):
        if o.strip():
            osat.append((puheeksi(o.strip()), o.strip() if i % 2 else None))
    return osat


def osuus(a, n):
    """Tunnistusosuus ruudulle ja puheeseen samassa muodossa, oikeasta luvusta:
    alle 1 %: ("Alle 1/100", "alle yksi sadasta"), 1-9 %: ("Vain 3/100", "vain kolme
    sadasta"), 10 % ja yli: ("Vain 18 %", "vain 18 %"; sanat_luvuin lausuu
    prosentit). None, jos kukaan ei tunnistanut."""
    if not n or not a:
        return None
    x = 100 * a / n
    if x < 1:
        return "Alle 1/100", "alle yksi sadasta"
    k = round(x)
    if k < 10:
        return f"Vain {k}/100", f"vain {sanoin(k)} sadasta"
    return (f"Vain {k} %", f"vain {k} %") if k < 50 else (f"{k} %", f"{k} %")


def kasikirjoitus(rnd, biisit, luku):
    """Repliikit osina (puhe, näyttö) ja koukun näyttöteksti.

    Kun tilastoluku on, kertoja sanoo sen koukussa ääneen lyhyenä,
    yksinään toimivana lauseena (ruudulla sama luku isona). Ilman lukua
    avaus on geneerinen. Ensimmäinen pätkä soi silti viimeistään
    ENSIMMAINEN_MAX kohdalla."""
    avaukset = ["Tunnistatko nämä biisit?", "Kolme biisiä. Montako tunnistat?"]
    luku_puhe = None
    if luku:
        selitys = "tunnisti viimeisen biisin 0,1 sekunnista"
        o = osuus(luku["a0"], luku["n"])
        if o is None:
            iso, selitys = "Kukaan", "ei tunnistanut viimeistä biisiä 0,1 sekunnista"
            avaukset = ["Viimeistä ei tunnistanut kukaan!"]
        else:
            iso, puhe_o = o
            avaukset = [puhe_o[0].upper() + puhe_o[1:] + (" tunnisti viimeisen biisin!" if "sadasta" in puhe_o
                                                         else " tunnisti viimeisen!")]
        koukku = {"iso": iso, "selitys": selitys}
    else:
        koukku = {"iso": "0,1 s", "selitys": "Tunnistatko eilisen biisit näin lyhyestä pätkästä?"}
        avaukset = ["Tunnistatko eilisen biisit?", "Montako eilisen biisiä tunnistat?"]
    # Haaste on ruudulla heti (iso luku ja selitys), kertoja sanoo sen ja
    # ensimmäinen pätkä soi heti perään.
    puhe = sanat_luvuin(rnd.choice(avaukset))

    intro, arvaus, paljastus = [], [], []
    for i, b in enumerate(biisit):
        taso = TASOT[b["taso"]]
        intro.append(None)   # pätkä soi heti; biisin numero ja taso ovat ylärivillä
        arvaus.append(None)   # arvausaika: ruudulla 3-2-1 ja "Arvaa!", ei puhetta
        # Paljastuksessa kertoja sanoo nimen; artisti ja vuosi ovat ruudulla.
        paljastus.append([(puheeksi(f"{siisti(b['t'])}!"), None)])
    loppu = sanat(rnd.choice(["Montako tunnistit? Kommentoi!", "Montako sait? Kommentoi!"]))
    return puhe, koukku, intro, arvaus, paljastus, loppu


# ---------------------------------------------------------------- aikajana

VALI = 0.25      # hiljainen väli puheen ja pätkän välissä
PATKAVALI = 0.3  # saman biisin pätkien väli
PATKAT = [(0.1, 1), (0.5, 1), (2.0, 1)]   # (pituus, soittokerrat)
ENSIMMAINEN_MAX = 2.5   # ensimmäinen pätkä soi viimeistään tässä
ENSIMMAINEN_LUKU = 3.0  # ...paitsi jos koukun lukulause ei muuten mahdu (ylläpitäjä päättää)
LOPPU = 2.0             # tulostaulun kesto vähintään (lyhyt kommenttikehote)
LASKENTA = 1.5          # 3-2-1 ennen paljastusta
PALJASTUS = 1.5         # paljastus näkyy vähintään
KESTO_MAX = 30.0   # kaikki videotyypit paitsi Levyjahti; tavoite 20-25 s (video/TYYLI.md)
MUSIIKKI_HILJAA = 10 ** (-10 / 20)   # -10 dB


def aikajana(kertoja, puhe_k, intro, arvaus, paljastus, loppu):
    """Laskee ajat puheesta. Palauttaa (ajat, puheet [(t, Repliikki, tekstitys)], klipit [(i, t, kesto)],
    paljastukset)."""
    puheet, klipit, lohkot, paljastukset = [], [], [], []

    def sano(osat, t, tekstitys=True):
        r = kertoja.sano(osat)
        puheet.append((t, r, tekstitys))
        return t + r.kesto

    # Haaste heti ruudulla (iso luku) ja ääneen, ensimmäinen pätkä heti perään.
    e = sano(puhe_k, 0.1, tekstitys=False)
    koukku = e + 0.1
    t = koukku
    for i in range(len(intro)):
        alku = t
        if i == 0:
            e = alku - VALI + 0.05
        else:
            e = sano(intro[i], alku + 0.1) if intro[i] else alku + 0.05
        askeleet, s = [], e + VALI
        for k, (kesto, kerrat) in enumerate(PATKAT):
            soitot = []
            for _ in range(kerrat):
                soitot.append(s)
                klipit.append((i, s, kesto))
                s += kesto + 0.35          # uusinta: "Vielä kerran"
            askeleet.append({"alku": alku if k == 0 else soitot[0] - 0.3, "soitot": soitot, "kesto": kesto})
            s = soitot[-1] + kesto + PATKAVALI   # seuraava, pidempi pätkä
        laskenta = soitot[-1] + kesto + 0.2
        e = sano(arvaus[i], laskenta + 0.05) if arvaus[i] else laskenta
        vastaus = max(laskenta + LASKENTA, e + 0.1)
        e = sano(paljastus[i], vastaus + 0.2, tekstitys=False)   # nimi näkyy ruudulla
        loppu_l = max(e + 0.3, vastaus + PALJASTUS)
        paljastukset.append((i, vastaus, loppu_l))
        lohkot.append({"alku": alku, "askeleet": askeleet, "laskenta": laskenta, "vastaus": vastaus, "loppu": loppu_l})
        t = loppu_l
    loppu_a = t
    e = sano(loppu, loppu_a + 0.2, tekstitys=False)   # sama teksti tulostaulussa
    kesto = max(e + 0.3, loppu_a + LOPPU)
    ajat = {"koukku": koukku, "lohkot": lohkot, "loppu": loppu_a, "kesto": kesto}
    return ajat, puheet, klipit, paljastukset


def tarkista_ei_paallekkain(puheet, klipit):
    for _, tk, kk in klipit:
        for n, (tp, r, _) in enumerate(puheet):
            if tp < tk + kk + 0.1 and tk - 0.1 < tp + r.kesto:
                raise SystemExit(f"Repliikki {n + 1} osuu pätkän päälle ({tk:.2f} s).")


# ---------------------------------------------------------------- miksaus

def miksaa(kesto, puheet, klipit, paljastukset, aanet_, joulu=False):
    """(etuala, taustamusiikki) stereona. Musiikki on jo vaimennettu puheen ja pätkien kohdalta.
    joulu: jouluinen instrumentaali (aanet.joulukappale) tavallisen taustan tilalle."""
    n = int(kesto * SR)
    # Taustamusiikki koko videon ajan.
    m = aanet.Miksaus(kesto + 1)
    if joulu:
        aanet.joulukappale(m, JOULU_BPM, kesto + 1)
    else:
        aanet.kappale(m, BPM, [57, 53, 48, 55], 60 / BPM * 4, kesto, kesto + 1, 12)
    musa = np.stack([m.v[:n], m.o[:n]], axis=1)
    musa /= np.max(np.abs(musa)) + 1e-9
    alueet = [(t - 0.05, t + r.kesto + 0.1, 0.22) for t, r, _ in puheet]
    alueet += [(t - 0.3, t + k + 0.2, 0.0) for _, t, k in klipit]
    alueet += [(a, b, 0.12) for _, a, b in paljastukset]
    musa *= kayra(n, alueet, 0.55)[:, None]
    # Loppu häivytetään.
    h = int(0.8 * SR)
    musa[-h:] *= np.linspace(1, 0, h)[:, None]

    edessa = np.zeros(n)
    for i, t, k in klipit:
        x, alku = aanet_[i]
        lisaa(edessa, pala(x, alku, k), t, 1.0)
    # Paljastuksessa biisi soi pidempään ja painuu puheen alle.
    biisi = np.zeros(n)
    for i, a, b in paljastukset:
        x, alku = aanet_[i]
        lisaa(biisi, pala(x, alku, b - a, hiv=0.35), a, 1.0)
    biisi *= kayra(n, [(t - 0.05, t + r.kesto + 0.05, 0.35) for t, r, _ in puheet], 0.85)
    edessa += biisi
    for t, r, _ in puheet:
        lisaa(edessa, r.aani, t, 1.0)
    return np.stack([edessa, edessa], axis=1), musa


TEHOSTEET = TAALLA / "aanet"


TEHOSTE_DB = -6.0     # tehosteiden tehollisarvo suhteessa puheeseen


def tehosteet(n, ajat, klipit, puheet):
    """ElevenLabsilla tehdyt pehmeät tehosteet (video/tee_tehosteet.py): suhahdus biisien välissä,
    jännite 3-2-1:n aikana ja matala whoosh paljastuksessa.

    Voimakkuus mitoitetaan kertojan omasta tehollisarvosta (TEHOSTE_DB), jotta
    tehosteet kuuluvat puhelimen kaiuttimesta mutta jäävät puheen alle. Puheen
    ajaksi ne painuvat alas ja pätkien ajaksi hiljaisiksi. Ei klikkaus- eikä
    kilahdusääniä (video/TYYLI.md)."""
    def rms(x):
        x = x[np.abs(x) > 0.01]
        return float(np.sqrt(np.mean(x ** 2))) if len(x) else 0.0

    puhe_rms = rms(np.concatenate([r.aani for _, r, _ in puheet])) or 0.1
    tavoite = puhe_rms * 10 ** (TEHOSTE_DB / 20)

    def lataa(nimi):
        x = lue_aani(TEHOSTEET / f"{nimi}.mp3")
        return x * (tavoite / (rms(x) + 1e-9))

    jannite, paljastus, suhahdus = lataa("jannite"), lataa("paljastus"), lataa("suhahdus")
    raita = np.zeros(n)
    for k, l in enumerate(ajat["lohkot"]):
        if k:
            lisaa(raita, suhahdus, l["alku"] - 0.35)
        # Jännite päättyy vastaukseen: sen nouseva loppu osuu arvausrepliikin jälkeen.
        pit = min(len(jannite), int((l["vastaus"] - l["laskenta"]) * SR))
        j = jannite[len(jannite) - pit:].copy()
        h = min(len(j), int(0.08 * SR))
        j[:h] *= np.linspace(0, 1, h)
        lisaa(raita, j, l["vastaus"] - pit / SR)
        lisaa(raita, paljastus, l["vastaus"] - 0.1)
    alueet = [(t - 0.05, t + r.kesto + 0.05, 0.3) for t, r, _ in puheet]
    alueet += [(t - 0.15, t + k + 0.15, 0.0) for _, t, k in klipit]
    raita *= kayra(n, alueet, 1.0, ramppi=0.04)
    return np.stack([raita, raita], axis=1)


def kirjoita_wav(st, polku):
    st = np.clip(st, -1, 1)
    with wave.open(str(polku), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st * 32767).astype("<i2").tobytes())


# ---------------------------------------------------------------- pääohjelma

def tee(args):
    pvm, kaikki = eilinen(args.pvm)
    # Nimiä ei tulosteta lokiin (video/TYYLI.md): ajon loki voi olla julkinen.
    print(f"Päivä {pvm}: {len(kaikki)} biisiä, tasot {[b['taso'] for b in kaikki]}.")
    luvut = tilastot([b["id"] for b in kaikki])
    biisit, luku = valitse(kaikki, luvut)
    if luku:
        print(f"Koukku: {luku['a0']}/{luku['n']} tunnisti 0,1 s:sta (taso {biisit[-1]['taso']}).")
    else:
        print("Koukku: geneerinen (ei tarpeeksi tilastoja).")

    songs = {s["id"]: s for s in json.loads((JUURI / "songs.json").read_text(encoding="utf-8"))}
    aanet_ = []
    for b in biisit:
        x = lue_aani(esikuuntelu(b["id"], songs))
        alku = aanen_alku(x)
        aanet_.append((normalisoi(x, alku), alku))

    kertoja = Kertoja(VALIMUISTI / "puhe", hiljainen=args.ei_puhetta)
    if kertoja.hiljainen:
        if args.vaadi_puhe:
            raise SystemExit("ELEVENLABS_API_KEY puuttuu, eikä videota tehdä ilman puhetta (--vaadi-puhe).")
        print("Puhe: hiljainen arvio (ei ääntä, tekstitykset arvioiduissa kohdissa).")
    # Repliikit arvotaan päivän siemenellä, joten saman päivän uusinta on
    # sama video. Jos tulos venyy yli KESTO_MAX:n, arvotaan lyhyemmät.
    def kelpaa(tulos, raja=ENSIMMAINEN_MAX):
        return tulos[1]["kesto"] <= KESTO_MAX and tulos[3][0][1] <= raja

    # Ei lyhennettyjä varapolkuja: repliikit pysyvät täysimittaisina.
    yritykset = [random.Random(f"{pvm}-{args.siemen}-{y}" if y else f"{pvm}-{args.siemen}") for y in range(16)]
    tulokset = []
    for rnd in yritykset:
        puhe_k, koukku, intro, arvaus, paljastus, loppu = kasikirjoitus(rnd, biisit, luku)
        tulokset.append((koukku, *aikajana(kertoja, puhe_k, intro, arvaus, paljastus, loppu)))
        if kelpaa(tulokset[-1]):
            break
    raja = ENSIMMAINEN_MAX
    paras = next((t for t in tulokset if kelpaa(t)), None)
    if paras is None and luku:   # koukun lukulause on pitkä (esim. iso prosenttiluku)
        raja = ENSIMMAINEN_LUKU
        paras = next((t for t in tulokset if kelpaa(t, raja)), None)
        if paras:
            print(f"Koukun lukulause ei mahdu {ENSIMMAINEN_MAX} s:iin; ensimmäinen pätkä saa alkaa {raja} s kohdalla.")
    if paras is None:
        paras = min(tulokset, key=lambda t: (t[3][0][1], t[1]["kesto"]))
    koukku, ajat, puheet, klipit, paljastukset = paras
    tarkista_ei_paallekkain(puheet, klipit)
    eka = klipit[0][1]
    if eka > raja:
        raise SystemExit(f"Ensimmäinen pätkä soi vasta {eka:.2f} s kohdalla (raja {raja} s).")
    print(f"Kesto {ajat['kesto']:.1f} s, ensimmäinen pätkä {eka:.2f} s, {len(puheet)} repliikkiä, {len(klipit)} pätkää.")
    if os.environ.get("AIKAJANA"):   # vain kehitykseen: lohkojen ajat (ei nimiä)
        print([(round(l["alku"], 2), round(l["laskenta"], 2), round(l["vastaus"], 2), round(l["loppu"], 2)) for l in ajat["lohkot"]],
              [(round(t, 2), round(r.kesto, 2)) for t, r, _ in puheet])
    if ajat["kesto"] > KESTO_MAX:
        raise SystemExit(f"Kesto {ajat['kesto']:.1f} s ylittää {KESTO_MAX:.0f} s (video/TYYLI.md). Kokeile --siemen.")

    d = datetime.strptime(pvm, "%Y-%m-%d")
    data = {
        "pvm": f"{d.day}.{d.month}.", "bpm": BPM, "koukku": koukku, "ajat": ajat,
        "biisit": [{"tier": b["taso"], "artist": b["a"], "title": siisti(b["t"]), "year": b["v"],
                    "kansi": kansi(b["id"], songs)} for b in biisit],
        "sanat": [{**s, "a": round(t + s["a"], 3), "b": round(t + s["b"], 3)} for t, r, nakyy in puheet if nakyy for s in r.sanat],
    }

    ULOS.mkdir(exist_ok=True)
    nimi = f"hittispotti-paiva-{pvm}" + ("-ei-puhetta" if kertoja.hiljainen else "")
    perus = Path(args.ulos) if args.ulos else ULOS / f"{nimi}.mp4"
    musiikit = {"normaali": [("", 1.0)], "hiljaa": [("", MUSIIKKI_HILJAA)], "ei": [("", 0.0)],
                "molemmat": [("-ilman-musiikkia", 0.0), ("-musiikki-hiljaa", MUSIIKKI_HILJAA)]}[args.musiikki]
    tehos = {"kylla": [("", True)], "ei": [("", False)],
             "molemmat": [("", True), ("-ilman-tehosteita", False)]}[args.tehosteet]
    versiot = [(perus.with_name(perus.stem + m + e + ".mp4"), mg, mukaan) for m, mg in musiikit for e, mukaan in tehos]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "data.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        edessa, musa = miksaa(ajat["kesto"], puheet, klipit, paljastukset, aanet_)
        print("Renderöidään kuvat...")
        kaappaukset = ULOS / "kaappaukset" / pvm
        shutil.rmtree(kaappaukset, ignore_errors=True)
        tulos = subprocess.run(["node", str(TAALLA / "renderoi.js"), str(POHJA), str(tmp / "data.json"),
                                str(tmp / "kuva.mp4"), str(kaappaukset)])
        if tulos.returncode:
            raise SystemExit("Renderöinti tai asettelun tarkistus epäonnistui (ks. KESKITYS- ja TURVA-ALUE-rivit).")
        for ulos, mg, mukaan in versiot:
            r = edessa + mg * musa
            if mukaan:
                r = r + tehosteet(len(r), ajat, klipit, puheet)
            kirjoita_wav(r / (np.max(np.abs(r)) + 1e-9) * 0.9, tmp / "aani.wav")
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(tmp / "kuva.mp4"), "-i", str(tmp / "aani.wav"),
                            "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac",
                            "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(ulos)], check=True)
            print(f"Valmis: {ulos} ({ajat['kesto']:.1f} s, musiikki {mg:.2f}, "
                  f"{'tehosteilla' if mukaan else 'ilman tehosteita'})")
    if kertoja.merkkeja:
        print(f"ElevenLabs: {kertoja.merkkeja} merkkiä tilattu (loput välimuistista).")
    # Kuvatekstin data julkaisua varten (video/kuvateksti.py): ei nimiä.
    import kuvateksti
    for v in versiot:
        kuvateksti.tallenna(v[0], kuvateksti.tiedot_aamu(biisit, luku))
    return [v[0] for v in versiot]
