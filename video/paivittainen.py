"""Päivittäinen TikTok-arvausvideo: kolme biisiä eiliseltä päivältä.

    python3 video/generoi.py paiva [--pvm 2026-12-18] [--ei-puhetta]

Tulos: output/hittispotti-paiva-<pvm>.mp4, 1080 x 1920, 30 fps, noin 35 s.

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
import random
import re
import subprocess
import sys
import tempfile
import urllib.request
import wave
from datetime import datetime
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

sys.path.insert(0, str(TAALLA / "pohjat" / "mainokset"))
import aanet  # noqa: E402  (syntetisoitu musiikki ja tehosteet)
from puhe import Kertoja  # noqa: E402

TASOT = ["", "helppo", "keskitaso", "vaikea", "mestari", "mahdoton"]
JARJ = ["", "Ensimmäinen", "Toinen", "Kolmas"]


# ---------------------------------------------------------------- data

def eilinen(pvm=None):
    """(pvm, [biisit]) viimeisimmältä menneeltä päivältä tai annetulta päivältä."""
    koodi = """
import("./scripts/arkisto.mjs").then((m) => {
  const p = m.menneet();
  const k = process.argv[1] || Object.keys(p).sort().at(-1);
  if (!p[k]) { console.error("Päivää " + k + " ei ole menneissä päivissä."); process.exit(3); }
  console.log(JSON.stringify({ pvm: k, b: p[k].b }));
});"""
    tulos = subprocess.run(["node", "-e", koodi, pvm or ""], cwd=JUURI, capture_output=True, text=True)
    if tulos.returncode:
        raise SystemExit(tulos.stderr.strip() or "arkisto.mjs kaatui")
    d = json.loads(tulos.stdout)
    return d["pvm"], d["b"]


def hae(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def tilastot(idt):
    """{id: (kierroksia, tunnistettu 0,1 s:sta)} tilastopalvelimen julkisesta koosteesta."""
    try:
        rivit = json.loads(hae(f"{TILASTOT}/koonti?id={','.join(map(str, idt))}", 20))
    except Exception as e:
        print(f"Tilastoja ei saatu ({e}); koukku on geneerinen.")
        return {}
    return {r["id"]: (int(r["n"] or 0), int((r["a"] or [0])[0] or 0)) for r in rivit}


def valitse(biisit, tilasto):
    """Kolme biisiä ja koukun luku. Tilastobiisi soi viimeisenä."""
    kelpaa = [(b, *tilasto[b["id"]]) for b in biisit if tilasto.get(b["id"], (0, 0))[0] >= TILASTO_MIN]
    if kelpaa:
        b, n, a0 = min(kelpaa, key=lambda x: (x[2] / x[1], -x[1]))
        muut = sorted([x for x in biisit if x is not b], key=lambda x: x["taso"])[:2]
        return muut + [b], {"n": n, "a0": a0}
    return sorted(biisit, key=lambda x: x["taso"])[:3], None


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


def sanat(teksti, korostus=False):
    return [(teksti, None, korostus)]


def kasikirjoitus(rnd, biisit, luku):
    """Repliikit osina (puhe, näyttö, korostus) ja koukun näyttöteksti."""
    if luku:
        n, a0 = luku["n"], luku["a0"]
        pros = round(100 * a0 / n)
        if a0 == 0:
            puhe = [("Kukaan", None, True), ("ei tunnistanut viimeistä biisiä sekunnin kymmenyksestä!", None, False)]
            otsikko = "<em>Kukaan</em> ei tunnistanut viimeistä biisiä <em>0,1 sekunnista</em>"
        else:
            if pros == 0:
                pros_puhe, pros_naytto = "alle prosentti", "alle 1 %"
            else:
                pros_puhe, pros_naytto = f"{sanoin(pros)} prosenttia", f"{pros} %"
            alku = "Vain " if 0 < pros < 50 else ""
            if not alku:
                pros_puhe, pros_naytto = pros_puhe[0].upper() + pros_puhe[1:], pros_naytto[0].upper() + pros_naytto[1:]
            puhe = ([("Vain", None, False)] if alku else []) + [
                (pros_puhe, pros_naytto, True), ("tunnisti viimeisen biisin", None, False),
                ("sekunnin kymmenyksestä!", "0,1 sekunnista!", True)]
            otsikko = f"{alku}<em>{pros_naytto}</em> tunnisti viimeisen biisin <em>0,1 sekunnista</em>"
        koukku = {"otsikko": otsikko, "ala": rnd.choice(["Pystytkö parempaan?", "Entä sinä?"])}
    else:
        vaihtoehdot = [
            ([("Tunnistatko eilisen biisit", None, False), ("sekunnin kymmenyksestä?", "0,1 sekunnista?", True)],
             "Tunnistatko eilisen biisit <em>0,1 sekunnista?</em>"),
            ([("Kolme eilistä hittiä.", None, False), ("Montako tunnistat?", None, True)],
             "Kolme eilistä hittiä. <em>Montako tunnistat?</em>"),
        ]
        puhe, otsikko = rnd.choice(vaihtoehdot)
        koukku = {"otsikko": otsikko, "ala": "Pätkä pitenee joka kierroksella"}

    intro, arvaus, paljastus = [], [], []
    for i, b in enumerate(biisit):
        taso = TASOT[b["taso"]]
        if i == len(biisit) - 1 and luku:
            vaihto = ["Ja se viimeinen!", "Viimeinen biisi!", "Sitten se vaikea!" if b["taso"] >= 4 else "Viimeinen!"]
        else:
            vaihto = [f"Biisi {sanoin(i + 1)}!", f"{JARJ[i + 1]}, {taso}!", f"{JARJ[i + 1]} biisi!",
                      f"Biisi {sanoin(i + 1)}, {taso}."]
        intro.append(sanat(rnd.choice(vaihto)))
        arvaus.append(sanat(rnd.choice(["Kuka laulaa?", "Tiedätkö jo?", "Arvaa nyt!", "Mikä biisi?", "Tunnistitko?",
                                        "Kuka se on?"])))
        paljastus.append([("Se oli", None, False), (f"{siisti(b['a'])},", None, True), (f"{siisti(b['t'])}!", None, True)])
    loppu = [(rnd.choice(["Montako tunnistit?", "No, montako meni oikein?", "Montako sait?"]), None, False),
             ("Kommentoi!", None, True), ("Pelaa lisää:", None, False), ("hittispotti piste fi.", "hittispotti.fi", True)]
    return puhe, koukku, intro, arvaus, paljastus, loppu


# ---------------------------------------------------------------- aikajana

VALI = 0.3       # hiljainen väli puheen ja pätkän välissä
PATKAT = [(0.1, 2), (0.5, 1), (2.0, 1)]   # (pituus, soittokerrat)


def aikajana(kertoja, puhe_k, intro, arvaus, paljastus, loppu):
    """Laskee ajat puheesta. Palauttaa (ajat, puheet [(t, Repliikki)], klipit [(i, t, kesto)], paljastukset)."""
    puheet, klipit, lohkot, paljastukset = [], [], [], []

    def sano(osat, t):
        r = kertoja.sano(osat)
        puheet.append((t, r))
        return t + r.kesto

    e = sano(puhe_k, 0.15)
    koukku = max(2.2, e + 0.2)
    t = koukku
    for i in range(len(intro)):
        alku = t
        e = sano(intro[i], alku + 0.1)
        askeleet, s = [], e + VALI
        for k, (kesto, kerrat) in enumerate(PATKAT):
            soitot = []
            for _ in range(kerrat):
                soitot.append(s)
                klipit.append((i, s, kesto))
                s += kesto + 0.35          # uusinta: "Vielä kerran"
            askeleet.append({"alku": alku if k == 0 else soitot[0] - 0.3, "soitot": soitot, "kesto": kesto})
            s = soitot[-1] + kesto + 0.5   # seuraava, pidempi pätkä
        laskenta = soitot[-1] + kesto + 0.3
        e = sano(arvaus[i], laskenta + 0.05)
        vastaus = max(laskenta + 1.5, e + 0.1)
        e = sano(paljastus[i], vastaus + 0.35)
        loppu_l = e + 0.35
        paljastukset.append((i, vastaus, loppu_l))
        lohkot.append({"alku": alku, "askeleet": askeleet, "laskenta": laskenta, "vastaus": vastaus, "loppu": loppu_l})
        t = loppu_l
    loppu_a = t
    e = sano(loppu, loppu_a + 0.4)
    kesto = max(e + 1.2, loppu_a + 3.6)
    ajat = {"koukku": koukku, "lohkot": lohkot, "loppu": loppu_a, "kesto": kesto}
    return ajat, puheet, klipit, paljastukset


def tarkista_ei_paallekkain(puheet, klipit):
    for _, tk, kk in klipit:
        for tp, r in puheet:
            if tp < tk + kk + 0.1 and tk - 0.1 < tp + r.kesto:
                raise SystemExit(f"Puhe {r.teksti!r} osuu pätkän päälle ({tk:.2f} s).")


# ---------------------------------------------------------------- miksaus

def miksaa(kesto, puheet, klipit, paljastukset, aanet_):
    n = int(kesto * SR)
    # Taustamusiikki koko videon ajan.
    m = aanet.Miksaus(kesto + 1)
    aanet.kappale(m, BPM, [57, 53, 48, 55], 60 / BPM * 4, kesto, kesto + 1, 12)
    musa = np.stack([m.v[:n], m.o[:n]], axis=1)
    musa /= np.max(np.abs(musa)) + 1e-9
    alueet = [(t - 0.05, t + r.kesto + 0.1, 0.22) for t, r in puheet]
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
    biisi *= kayra(n, [(t - 0.05, t + r.kesto + 0.05, 0.35) for t, r in puheet], 0.85)
    edessa += biisi
    for t, r in puheet:
        lisaa(edessa, r.aani, t, 1.0)
    return np.stack([edessa, edessa], axis=1) + musa


def tehosteet(raita, ajat):
    """Samat kuin testi-2:ssa: humahdus lohkon alkuun, tikitys 3-2-1:een, kello vastaukseen."""
    for k, l in enumerate(ajat["lohkot"]):
        lisaa(raita, np.stack([aanet.humahdus()] * 2, axis=1), l["alku"] - 0.25, 0.25)
        for j in range(3):
            lisaa(raita, np.stack([aanet.nappaus(64 + j * 2, 0.25)] * 2, axis=1), l["laskenta"] + j * 0.5, 0.18)
        lisaa(raita, np.stack([aanet.onnistui(76 + 2 * k)[:int(1.2 * SR)]] * 2, axis=1), l["vastaus"], 0.12)
    lisaa(raita, np.stack([aanet.onnistui(81)] * 2, axis=1), ajat["loppu"] + 0.1, 0.15)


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
    print(f"Päivä {pvm}: {', '.join(b['a'] + ' - ' + b['t'] for b in kaikki)}")
    luvut = tilastot([b["id"] for b in kaikki])
    biisit, luku = valitse(kaikki, luvut)
    if luku:
        print(f"Koukku: {luku['a0']}/{luku['n']} tunnisti 0,1 s:sta ({biisit[-1]['a']} - {biisit[-1]['t']}).")
    else:
        print("Koukku: geneerinen (ei tarpeeksi tilastoja).")

    songs = {s["id"]: s for s in json.loads((JUURI / "songs.json").read_text(encoding="utf-8"))}
    aanet_ = []
    for b in biisit:
        x = lue_aani(esikuuntelu(b["id"], songs))
        alku = aanen_alku(x)
        aanet_.append((normalisoi(x, alku), alku))

    rnd = random.Random(f"{pvm}-{args.siemen}")
    puhe_k, koukku, intro, arvaus, paljastus, loppu = kasikirjoitus(rnd, biisit, luku)
    kertoja = Kertoja(VALIMUISTI / "puhe", hiljainen=args.ei_puhetta)
    if kertoja.hiljainen:
        print("Puhe: hiljainen arvio (ei ääntä, tekstitykset arvioiduissa kohdissa).")
    ajat, puheet, klipit, paljastukset = aikajana(kertoja, puhe_k, intro, arvaus, paljastus, loppu)
    tarkista_ei_paallekkain(puheet, klipit)
    print(f"Kesto {ajat['kesto']:.1f} s, {len(puheet)} repliikkiä, {len(klipit)} pätkää.")

    d = datetime.strptime(pvm, "%Y-%m-%d")
    data = {
        "pvm": f"{d.day}.{d.month}.", "bpm": BPM, "koukku": koukku, "ajat": ajat,
        "biisit": [{"tier": b["taso"], "artist": b["a"], "title": siisti(b["t"]), "year": b["v"],
                    "kansi": kansi(b["id"], songs)} for b in biisit],
        "sanat": [{**s, "a": round(t + s["a"], 3), "b": round(t + s["b"], 3)} for t, r in puheet for s in r.sanat],
    }

    ULOS.mkdir(exist_ok=True)
    nimi = f"hittispotti-paiva-{pvm}" + ("-ei-puhetta" if kertoja.hiljainen else "")
    ulos = Path(args.ulos) if args.ulos else ULOS / f"{nimi}.mp4"
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "data.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        raita = miksaa(ajat["kesto"], puheet, klipit, paljastukset, aanet_)
        tehosteet(raita, ajat)
        kirjoita_wav(raita / (np.max(np.abs(raita)) + 1e-9) * 0.9, tmp / "aani.wav")
        print("Renderöidään kuvat...")
        subprocess.run(["node", str(TAALLA / "renderoi.js"), str(POHJA), str(tmp / "data.json"), str(tmp / "kuva.mp4")],
                       check=True)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(tmp / "kuva.mp4"), "-i", str(tmp / "aani.wav"),
                        "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac",
                        "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(ulos)], check=True)
    if kertoja.merkkeja:
        print(f"ElevenLabs: {kertoja.merkkeja} merkkiä tilattu (loput välimuistista).")
    print(f"Valmis: {ulos} ({ajat['kesto']:.1f} s)")
    return ulos
