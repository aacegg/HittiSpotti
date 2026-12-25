#!/usr/bin/env python3
"""HittiSpotin automaattiset videot.

    python3 video/generoi.py paiva             TikTok-arvausvideo eilisestä päivästä
    python3 video/generoi.py paiva --pvm 2026-12-18 --ei-puhetta
    python3 video/generoi.py ilta              iltavideo, tyyppi viikonpäivän mukaan (video/ilta.py)
    python3 video/generoi.py ilta --tyyppi kumpi --pvm 2026-12-22
    python3 video/generoi.py ilta --tyyppi levyjahti --pvm 2027-01-16   Levyjahti (video/levyjahti.py)
    python3 video/generoi.py teaser            tämän päivän viisi biisiä
    python3 video/generoi.py teaser --sivu http://127.0.0.1:8765/

Tulos: output/hittispotti-<tila>-<pvm>.mp4, 1080 x 1920, 30 fps.

Riippuvuudet: numpy, ffmpeg ja Node + playwright (paiva) tai Pythonin
playwright (teaser). Päivittäisen videon kuvaus: video/paivittainen.py.

TEASER

Päivän viiden biisin 0,1 sekunnin pätkät tasoväreissä ilman vastauksia,
lopuksi "Tunnistatko? hittispotti.fi". Pätkä soi kolmesti.

MISTÄ PÄIVÄN BIISIT TULEVAT

Pelin omasta dailySongs()-funktiosta, ajettuna oikealla sivulla
Playwrightilla. Logiikkaa ei kopioida tänne: valinta riippuu katalogin
versiosta, karanteenista ja sekoituksesta, ja kopio menisi ennen pitkää
eri tahtiin pelin kanssa. Funktio on pelin sisäinen, joten se tuodaan
näkyviin lisäämällä app.js:n vastaukseen pieni koukku vain tässä
selaimessa. Pelaajien app.js:ään ei lisätä mitään: koukku palauttaisi
konsolista tämän päivän vastaukset kenelle tahansa.

Koukku palauttaa biiseistä vain tunnisteen ja tason. Teaser ei tarvitse
nimiä, joten niitä ei käsitellä eikä tulosteta missään vaiheessa: ajon
loki voi olla julkinen, eikä päivän vastauksia saa näkyä siinä.

ÄÄNI

Esikuuntelu songs.json:n preview-kentästä, ja jos se on vanhentunut,
tuore osoite iTunesin lookupista. Pätkä alkaa samasta kohdasta kuin
pelissä: alun hiljaisuus ohitetaan samalla kynnyksellä kuin app.js:n
findAudioStart, ja reunoilla on sama 20 ms:n häivytys.
"""
import argparse
import json
import subprocess
import sys
import tempfile
import urllib.request
import wave
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

JUURI = Path(__file__).resolve().parent.parent
POHJAT = Path(__file__).resolve().parent / "pohjat"
ULOS = JUURI / "output"
SIVU = "https://hittispotti.fi/"
SR = 44100
FPS = 30
UA = "Mozilla/5.0 (HittiSpotti-video)"
AIKAVYOHYKE = "Europe/Helsinki"

# Mainokset, analytiikka ja tilastopalvelin pois: ajo ei saa näkyä
# kävijänä eikä lähettää mitään.
ESTETYT = ("googlesyndication", "doubleclick", "adtrafficquality", "fundingchoices",
           "goatcounter", "workers.dev", "google-analytics", "googletagmanager")

# Lisätään app.js:n sisään ennen init()-funktiota, jossa dailySongs,
# todayKey ja state ovat näkyvissä.
KOUKKU = """
  window.__hittispottiVideo = {
    valmis: () => state.pool.length > 0,
    paiva: () => {
      const pvm = todayKey();
      return { pvm, biisit: dailySongs(pvm).map((s) => ({ id: s.id, tier: s.tier })) };
    },
  };
"""
KOUKUN_PAIKKA = "  async function init() {"


def paivan_biisit(sivu):
    """Tämän päivän biisit pelin omalla logiikalla: (pvm, [{id, tier}])."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        selain = p.chromium.launch()
        konteksti = selain.new_context(timezone_id=AIKAVYOHYKE, locale="fi-FI", service_workers="block")
        sivu_ = konteksti.new_page()

        def esto(route):
            if any(s in route.request.url for s in ESTETYT):
                return route.abort()
            return route.continue_()

        def koukuta(route):
            vastaus = route.fetch()
            teksti = vastaus.text()
            if teksti.count(KOUKUN_PAIKKA) != 1:
                raise SystemExit("app.js on muuttunut: koukun paikkaa ei löydy. Päivitä KOUKUN_PAIKKA.")
            route.fulfill(response=vastaus, body=teksti.replace(KOUKUN_PAIKKA, KOUKKU + KOUKUN_PAIKKA))

        sivu_.route("**/*", esto)
        sivu_.route("**/app.js*", koukuta)
        sivu_.goto(sivu, wait_until="domcontentloaded")
        sivu_.wait_for_function("window.__hittispottiVideo && window.__hittispottiVideo.valmis()", timeout=60000)
        tulos = sivu_.evaluate("window.__hittispottiVideo.paiva()")
        selain.close()
    if len(tulos["biisit"]) != 5:
        raise SystemExit(f"Odotettiin viittä biisiä, saatiin {len(tulos['biisit'])}.")
    return tulos["pvm"], tulos["biisit"]


def lataa(url, kohde):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        kohde.write_bytes(r.read())


def esikuuntelu(biisi_id, esikuuntelut, kansio):
    """Esikuuntelutiedosto levylle. songs.json ensin, lookup varalle."""
    kohde = kansio / f"{biisi_id}.m4a"
    url = esikuuntelut.get(biisi_id)
    if url:
        try:
            lataa(url, kohde)
            return kohde
        except Exception:
            pass
    req = urllib.request.Request(f"https://itunes.apple.com/lookup?id={biisi_id}&country=fi",
                                 headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        osumat = [x for x in json.load(r).get("results", []) if x.get("previewUrl")]
    if not osumat:
        raise SystemExit(f"Biisille {biisi_id} ei löytynyt esikuuntelua.")
    lataa(osumat[0]["previewUrl"], kohde)
    return kohde


def lue_aani(polku):
    raaka = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(polku), "-f", "f32le", "-ac", "1",
                            "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raaka, dtype=np.float32).astype(np.float64)


def aanen_alku(x):
    """Sama kuin app.js:n findAudioStart: ensimmäinen 10 ms:n ikkuna, jonka
    tehollisarvo ylittää 2 % huipusta (vähintään 0,004), miinus 30 ms."""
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


def patka(x, alku, kesto):
    s = x[alku:alku + int(kesto * SR)].copy()
    h = int(min(0.02, kesto / 4) * SR)
    s[:h] *= np.linspace(0, 1, h)
    s[-h:] *= np.linspace(1, 0, h)
    return s


def kirjoita_wav(x, polku):
    x = np.clip(x, -1, 1)
    with wave.open(str(polku), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())


def renderoi(pohja, data, kuva_ulos):
    """Pohjan render(t) kuva kerrallaan ffmpegille. Palauttaa (KESTO, KLIPIT)."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        selain = p.chromium.launch()
        sivu = selain.new_page(viewport={"width": 1080, "height": 1920})
        sivu.add_init_script(f"window.DATA = {json.dumps(data, ensure_ascii=False)};")
        sivu.goto(pohja.as_uri())
        sivu.evaluate("document.fonts.ready")
        sivu.wait_for_timeout(300)
        kesto, klipit = sivu.evaluate("[KESTO, KLIPIT]")
        ff = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "image2pipe", "-framerate", str(FPS),
                               "-c:v", "mjpeg", "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                               "-preset", "medium", str(kuva_ulos)], stdin=subprocess.PIPE)
        for i in range(round(kesto * FPS)):
            sivu.evaluate("(t) => render(t)", i / FPS)
            ff.stdin.write(sivu.screenshot(type="jpeg", quality=92))
        ff.stdin.close()
        ff.wait()
        selain.close()
    if ff.returncode:
        raise SystemExit("ffmpeg kaatui kuvan koostamisessa.")
    return kesto, klipit


def teaser(args):
    pvm, biisit = paivan_biisit(args.sivu)
    print(f"Päivä {pvm}: biisit haettu (tasot {[b['tier'] for b in biisit]}).")

    songs = json.loads((JUURI / "songs.json").read_text(encoding="utf-8"))
    esikuuntelut = {s["id"]: s.get("preview") for s in songs}

    ULOS.mkdir(exist_ok=True)
    nimi = f"hittispotti-teaser-{pvm}"
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        patkat = []
        for b in biisit:
            x = lue_aani(esikuuntelu(b["id"], esikuuntelut, tmp))
            alku = aanen_alku(x)
            # Biisit ovat eri voimakkuisia. Tasataan tehollisarvo pätkän
            # ympäriltä, jottei hiljainen 60-luvun biisi huku.
            rms = np.sqrt(np.mean(x[alku:alku + SR] ** 2)) + 1e-9
            patkat.append(patka(x * (0.2 / rms), alku, 0.1))

        d = datetime.strptime(pvm, "%Y-%m-%d")
        data = {"pvm": f"{d.day}.{d.month}.", "biisit": [{"tier": b["tier"]} for b in biisit]}
        kuva = tmp / "kuva.mp4"
        kesto, klipit = renderoi(POHJAT / "automaatti" / "teaser.html", data, kuva)

        raita = np.zeros(int(kesto * SR) + SR)
        for i, t in klipit:
            a = int(t * SR)
            raita[a:a + len(patkat[i])] += patkat[i]
        aani = tmp / "aani.wav"
        kirjoita_wav(raita[:int(kesto * SR)], aani)

        ulos = ULOS / f"{nimi}.mp4"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(kuva), "-i", str(aani), "-c:v", "copy",
                        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart",
                        str(ulos)], check=True)
    print(f"Valmis: {ulos.relative_to(JUURI)} ({kesto:.1f} s)")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("tila", choices=["paiva", "ilta", "teaser"])
    ap.add_argument("--sivu", default=SIVU, help="teaser: pelin osoite (oletus hittispotti.fi)")
    ap.add_argument("--pvm", help="paiva: mennyt päivä VVVV-KK-PP (oletus eilinen); ilta: päivä (oletus tänään)")
    ap.add_argument("--tyyppi", choices=["pikakierros", "kumpi", "artisti", "unohdettu", "vaikein", "joulupikakierros",
                                         "levyjahti", "levyjahti-teaser", "levyjahti-julkaisu"],
                    help="ilta: pakota tyyppi (oletus viikkorytmin mukaan)")
    ap.add_argument("--osa", type=int, choices=[1, 2, 3], help="ilta, levyjahti-teaser: teaserin osa (oletus päivän mukaan)")
    ap.add_argument("--levyjahti-testi", action="store_true",
                    help="ilta, levyjahti: testisivun vastaukset (testi:-avaimet), ylätunnisteessa \"Testidata\"")
    ap.add_argument("--levyjahti-data", help="ilta, levyjahti: vastaukset tiedostosta {\"rivit\": [...]} D1:n sijaan")
    ap.add_argument("--ei-puhetta", action="store_true", help="paiva: ei ElevenLabsia, puheen ajat arvioidaan")
    ap.add_argument("--siemen", default="", help="paiva: vaihtaa repliikkien arvontaa")
    ap.add_argument("--tehosteet", choices=["kylla", "ei", "molemmat"], default="kylla",
                    help="paiva: äänitehosteet video/aanet/:sta (molemmat = kaksi versiota vertailuun)")
    ap.add_argument("--musiikki", choices=["normaali", "hiljaa", "ei", "molemmat"], default="hiljaa",
                    help="paiva: taustamusiikki (hiljaa = -10 dB; molemmat = ilman ja hiljaa vertailuun)")
    ap.add_argument("--vaadi-puhe", action="store_true",
                    help="paiva: kaadu, jos ELEVENLABS_API_KEY puuttuu (automaattiajo)")
    ap.add_argument("--ulos", help="paiva: tulostiedosto (oletus output/hittispotti-paiva-<pvm>.mp4)")
    args = ap.parse_args()
    if args.tila == "teaser":
        teaser(args)
    else:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        if args.tila == "ilta":
            import ilta
            ilta.tee(args)
        else:
            import paivittainen
            paivittainen.tee(args)


if __name__ == "__main__":
    sys.exit(main())
