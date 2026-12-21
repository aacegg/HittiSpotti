"""Iltavideo: aamun "eilisen biisit" -videon rinnalle joka päivä eri tyyppi.

    python3 video/generoi.py ilta [--pvm 2026-12-21] [--tyyppi kumpi] [--ei-puhetta]

Tulos: output/hittispotti-ilta-<pvm>-<tyyppi>.mp4, 1080 x 1920, enintään 45 s (ei lyhennettyjä varapolkuja).

TYYPIT JA VIIKKORYTMI (tyyppi_paivalle)

    ma  pikakierros   6 biisiä, vaikeus nousee; 2,2 s pätkä, 1,5 s arvausaika,
                      paljastus vähintään 2 s ja biisin nimi ääneen; kuudes
                      jätetään katsojalle ("Tämän jätämme sinulle. Mikä biisi?")
    ti  kumpi         3 paria (2, jos 3 ei mahdu), pätkät 3,5 s, kumpi
                      julkaistiin ensin (katalogin vuosi, kuten pelissä;
                      epävarmat vuodet pois; vuosiero aikakauden mukaan)
    ke  artisti       3 saman artistin biisiä (ei vielä tehty)
    to  unohdettu     "Unohdettu hitti #N" (ei vielä tehty)
    pe  vaikein       viikon huonoiten tunnistettu biisi (ei vielä tehty)
    la, su            vuorotellen jokin edellisistä niin, ettei sama tyyppi
                      ole koskaan kahtena päivänä peräkkäin

MISTÄ BIISIT

Katalogista (katalogi.json) vain arvattavat biisit (ei täytebiisejä), ja
niistä pois kaikki, jotka pelin oma arvonta (scripts/arkisto.mjs, laskin)
tuo päivän peliin tänään tai seuraavan 90 päivän aikana, sekä aamuvideon
eilinen päivä. Näin iltavideo ei paljasta tulevia vastauksia. Pätkät ovat
Applen 30 s esikuunteluista kuten pelissä, ja nimiä ei tulosteta lokiin.

Kertoja, ulkoasu, miksaus ja tarkistukset ovat samat kuin aamuvideossa
(video/paivittainen.py, video/TYYLI.md).
"""
import json
import random
import shutil
import subprocess
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np

import kokoelmat
import paivittainen as P
from paivittainen import SR, sanat, sanoin, siisti, Kertoja

POHJA = P.TAALLA / "pohjat" / "automaatti" / "ilta.html"
TULEVAT_PV = 90

TYYPIT = ["pikakierros", "kumpi", "artisti", "unohdettu", "vaikein"]
TEHDYT = {"pikakierros", "kumpi"}
NIMET = {"pikakierros": "Pikakierros", "kumpi": "Kumpi on vanhempi?", "artisti": "Tunnistatko artistin?",
         "unohdettu": "Unohdettu hitti", "vaikein": "Viikon vaikein"}
VIIKKO0 = date(2026, 1, 5)   # maanantai, viikkolaskurin alku


# ---------------------------------------------------------------- tyyppikierto

def tyyppi_paivalle(pvm):
    """Arkipäivinä kiinteä tyyppi, viikonloppuna vuorotellen jokin muista.

    Lauantai ei ole perjantain "vaikein", sunnuntai ei ole lauantain tyyppi
    eikä maanantain "pikakierros", joten sama tyyppi ei koskaan osu kahdelle
    peräkkäiselle päivälle."""
    d = date.fromisoformat(pvm)
    vp = d.weekday()
    if vp < 5:
        return TYYPIT[vp]
    vk = (d - VIIKKO0).days // 7
    la = [t for t in TYYPIT if t != "vaikein"][vk % 4]
    if vp == 5:
        return la
    return [t for t in TYYPIT if t not in (la, "pikakierros")][vk % 3]


def tarkista_kierto(alku="2026-01-01", paivia=800):
    edellinen = None
    d = date.fromisoformat(alku)
    for _ in range(paivia):
        t = tyyppi_paivalle(d.isoformat())
        if t == edellinen:
            raise SystemExit(f"Tyyppikierto: {t} kahtena päivänä peräkkäin ({d}).")
        edellinen, d = t, d + timedelta(days=1)


# ---------------------------------------------------------------- biisit

def suljetut(pvm):
    """Tunnisteet, jotka eivät saa näkyä illan vastauksina: pelin päivät
    pvm ... pvm + TULEVAT_PV (pelin omalla arvonnalla tai kiinnitettyinä)
    ja eilinen päivä (aamuvideo)."""
    koodi = """
import("./scripts/arkisto.mjs").then((m) => {
  const [pvm, n] = [process.argv[1], Number(process.argv[2])];
  const lisaa = (k, d) => { const [y, kk, p] = k.split("-").map(Number);
    return new Date(Date.UTC(y, kk - 1, p + d)).toISOString().slice(0, 10); };
  const l = m.laskin(null), ark = m.lueArkisto().paivat, ids = new Set();
  for (let i = 0; i <= n; i++) {
    const k = lisaa(pvm, i);
    for (const s of (ark[k] ? ark[k].b : l.biisit(k))) ids.add(s.id);
  }
  const p = m.menneet(pvm), eil = Object.keys(p).sort().at(-1);
  if (eil) for (const s of p[eil].b) ids.add(s.id);
  console.log(JSON.stringify([...ids]));
});"""
    tulos = subprocess.run(["node", "-e", koodi, pvm, str(TULEVAT_PV)], cwd=P.JUURI, capture_output=True, text=True)
    if tulos.returncode:
        raise SystemExit(tulos.stderr.strip() or "arkisto.mjs kaatui")
    return set(json.loads(tulos.stdout))


def pooli(pvm, tasot, songs):
    pois = suljetut(pvm)
    kaikki = json.loads((P.JUURI / "katalogi.json").read_text(encoding="utf-8"))
    p = [{"id": s["id"], "a": s["artist"], "t": s["title"], "v": s["year"], "taso": s["tier"]}
         for s in kaikki if s.get("peli") is not False and s["tier"] in tasot and s["id"] not in pois
         and (songs.get(s["id"]) or {}).get("preview") and s.get("year")]
    print(f"Pooli: {len(p)} biisiä tasoilta {sorted(tasot)} ({len(pois)} pelin tulevaa tai eilistä pois).")
    return p


PIKA_TASOT = [1, 1, 2, 2, 3, 3]   # vaikeus nousee; kuudes jätetään katsojalle


def valitse_pikakierros(rnd, p):
    """Kuusi tunnettua biisiä, vaikeus nousee (PIKA_TASOT), eri artistit,
    enintään kaksi samalta vuosikymmeneltä."""
    rnd.shuffle(p)
    out, artistit, vk = [], set(), {}
    for taso in PIKA_TASOT:
        for b in p:
            d = b["v"] // 10
            if b["taso"] != taso or b in out or b["a"].lower() in artistit or vk.get(d, 0) >= 2:
                continue
            out.append(b)
            artistit.add(b["a"].lower())
            vk[d] = vk.get(d, 0) + 1
            break
    if len(out) < len(PIKA_TASOT):
        raise SystemExit("Pikakierrokselle ei löytynyt tarpeeksi sopivia biisejä.")
    return out


def ero_rajat(uudempi, vuosi):
    """Sallittu vuosiero aikakauden mukaan: tuoreet biisit ovat lähekkäin
    helposti erotettavia, joten ero on pieni; vanhemmilla suurempi."""
    if uudempi >= vuosi - 9:
        return 1, 4
    if uudempi >= 2000:
        return 2, 7
    return 3, 12


def valitse_kumpi(rnd, p, pareja=2, vuosi=None):
    """Parit tunnetuista biiseistä: eri artistit, vuosiero aikakauden mukaan
    (ero_rajat: viimeiset kymmenen vuotta 1-4, 2000-luku 2-7, vanhemmat
    3-12), parien vanhemmat eri vuosikymmeniltä. Vain biisit,
    joiden vuosi ei voi olla kokoelmalevyn (video/kokoelmat.py). Kumpi soi
    ensin arvotaan."""
    tiedot = kokoelmat.levytiedot([b["id"] for b in p])
    ennen = len(p)
    p = [b for b in p if not kokoelmat.epailyttava({"id": b["id"], "year": b["v"]}, tiedot)]
    print(f"Kumpi: {ennen - len(p)} biisiä pois epävarman vuoden takia.")
    rnd.shuffle(p)
    parit, artistit, vk = [], set(), set()
    for i, a in enumerate(p):
        if len(parit) == pareja:
            break
        if a["a"].lower() in artistit:
            continue
        for b in p[i + 1:]:
            ero = abs(a["v"] - b["v"])
            pien, suur = ero_rajat(max(a["v"], b["v"]), vuosi or date.today().year)
            if b["a"].lower() in artistit or b["a"].lower() == a["a"].lower() or not pien <= ero <= suur:
                continue
            if min(a["v"], b["v"]) // 10 in vk:
                continue
            pari = [a, b] if rnd.random() < 0.5 else [b, a]
            parit.append(pari)
            artistit |= {a["a"].lower(), b["a"].lower()}
            vk.add(min(a["v"], b["v"]) // 10)
            break
    if len(parit) < pareja:
        raise SystemExit("Kumpi on vanhempi -videolle ei löytynyt tarpeeksi pareja.")
    return parit


# ---------------------------------------------------------------- käsikirjoitus ja aikajana

PIKA_PATKA = 2.2      # pätkä
PIKA_ARVAUS = 1.5     # arvausaika pätkän jälkeen
PIKA_VASTAUS = 2.0    # paljastus vähintään
PIKA_AUKI = 3.0       # kuudes, katsojalle jätetty pätkä
PIKA_LOPPU = 3.0      # lopputaulu vähintään
KUMPI_PATKA = 3.5
KUMPI_VASTAUS = 2.5   # paljastus vähintään


def pikakierros(kertoja, rnd, biisit):
    """Koukku -> 5 x [pätkä, arvaa, paljastus kansikuvalla] -> kuudes pätkä
    kysymysmerkin kanssa ("Tämän jätämme sinulle") -> lopputaulu."""
    puheet, klipit, paljastukset, kierrokset = [], [], [], []

    def sano(osat, t, tekstitys=True):
        r = kertoja.sano(osat)
        puheet.append((t, r, tekstitys))
        return t + r.kesto

    n = len(biisit)
    e = sano(sanat(rnd.choice(["Kuusi biisiä. Montako tunnistat?", "Montako tunnistat?"])), 0.1, tekstitys=False)
    koukku = max(1.2, e + 0.05)
    t = koukku
    for i in range(n):
        auki = i == n - 1
        if auki:
            # Kysymysruutu ehtii näkyä ennen pätkää; pätkä soi rauhassa.
            soitto = t + 0.6
            klipit.append((i, soitto, PIKA_AUKI))
            # Pätkien aikana ei koskaan puhetta: kysymys vasta pätkän jälkeen.
            e = sano(sanat("Mikä biisi? Kerro kommenteissa!"),
                     soitto + PIKA_AUKI + 0.25, tekstitys=False)
            loppu = e + 0.3
            kierrokset.append({"alku": t, "soitto": soitto, "kesto": PIKA_AUKI, "arvaus": None,
                               "vastaus": None, "loppu": loppu})
        else:
            soitto = t + (0.25 if i == 0 else 0.15)
            klipit.append((i, soitto, PIKA_PATKA))
            v = soitto + PIKA_PATKA + PIKA_ARVAUS
            loppu = v + PIKA_VASTAUS
            # Kertoja sanoo biisin nimen lyhyesti; nimi ja artisti ruudulla.
            e = sano(sanat(siisti(biisit[i]["t"]) + "!"), v + 0.2, tekstitys=False)
            loppu = max(loppu, e + 0.5)
            paljastukset.append((n + i, v, loppu))   # sama biisi jatkuu pätkän perästä
            kierrokset.append({"alku": t, "soitto": soitto, "kesto": PIKA_PATKA, "arvaus": soitto + PIKA_PATKA,
                               "vastaus": v, "loppu": loppu})
        t = loppu
    loppu_a = t
    kesto = loppu_a + PIKA_LOPPU
    ajat = {"koukku": koukku, "kierrokset": kierrokset, "loppu": loppu_a, "kesto": kesto}
    tapahtumat = [("isku", "paljastus", k["vastaus"] - 0.08, -8) for k in kierrokset if k["vastaus"]]
    tapahtumat.append(("isku", "suhahdus", kierrokset[-1]["alku"] - 0.2, -6))
    return ajat, puheet, klipit, paljastukset, tapahtumat


def kumpi(kertoja, rnd, parit):
    """Koukku -> 2 x [pätkä 1, pätkä 2, kysymys, paljastus vuosineen] -> lopputaulu."""
    puheet, klipit, paljastukset, lohkot = [], [], [], []

    def sano(osat, t, tekstitys=True):
        r = kertoja.sano(osat)
        puheet.append((t, r, tekstitys))
        return t + r.kesto

    # Otsikko "Kumpi on vanhempi?" on ruudulla koko ajan, joten sama
    # kysymys puheena ei saa tekstitystä.
    e = sano(sanat(rnd.choice(["Kumpi on vanhempi?", "Kumpi julkaistiin ensin?"])), 0.1, tekstitys=False)
    koukku = max(1.2, e + 0.05)
    t = koukku
    np_ = len(parit)
    for p, pari in enumerate(parit):
        alku = t
        e = alku if p == 0 else sano(sanat(rnd.choice([["Toinen pari!", "Kolmas pari!"][p - 1], "Seuraava!"])), alku + 0.1)
        a = e + 0.3
        b = a + KUMPI_PATKA + 0.35
        i, j = 2 * p, 2 * p + 1
        klipit += [(i, a, KUMPI_PATKA), (j, b, KUMPI_PATKA)]
        kysymys = b + KUMPI_PATKA + 0.2
        kys = rnd.choice(["Kumpi on vanhempi?", "Ykkönen vai kakkonen?"])
        e = sano(sanat(kys), kysymys + 0.05, tekstitys=kys != "Kumpi on vanhempi?")
        vastaus = e + 0.4
        o = 0 if pari[0]["v"] < pari[1]["v"] else 1
        ero = abs(pari[0]["v"] - pari[1]["v"])
        nimi = ["Ykkönen", "Kakkonen"][o]
        e = sano(sanat(rnd.choice([f"{nimi}! Vuoden vanhempi." if ero == 1 else f"{nimi}! {sanoin(ero).capitalize()} vuotta vanhempi.",
                                   f"{nimi} on vanhempi!"])), vastaus + 0.2, tekstitys=False)   # vuodet ruudulla
        loppu = max(e + 0.7, vastaus + KUMPI_VASTAUS)
        paljastukset.append((2 * np_ + 2 * p + o, vastaus, loppu))   # vanhempi jatkuu pätkästään
        lohkot.append({"alku": alku, "soitot": [a, b], "kesto": KUMPI_PATKA, "kysymys": kysymys,
                       "vastaus": vastaus, "loppu": loppu, "vanhempi": o, "biisit": [i, j]})
        t = loppu
    loppu_a = t
    e = sano(sanat(rnd.choice(["Montako sait oikein? Kommentoi!", "Montako arvasit oikein? Kommentoi!"])),
             loppu_a + 0.3, tekstitys=False)
    kesto = max(e + 0.8, loppu_a + 3.0)
    ajat = {"koukku": koukku, "parit": lohkot, "loppu": loppu_a, "kesto": kesto}
    tapahtumat = []
    for p, l in enumerate(lohkot):
        if p:
            tapahtumat.append(("isku", "suhahdus", l["alku"] - 0.35, -6))
        tapahtumat.append(("nousu", "jannite", l["kysymys"], l["vastaus"], -6))
        tapahtumat.append(("isku", "paljastus", l["vastaus"] - 0.1, -6))
    return ajat, puheet, klipit, paljastukset, tapahtumat


# ---------------------------------------------------------------- tehosteet

def tehosteet(n, tapahtumat, klipit, puheet):
    """Samat ElevenLabs-tehosteet kuin aamussa (video/aanet/), voimakkuus
    kertojan tehollisarvosta. Isku soi kohdassaan, nousu päättyy annettuun
    kohtaan. Puheen alla vaimeammin, pätkien aikana ei mitään."""
    def rms(x):
        x = x[np.abs(x) > 0.01]
        return float(np.sqrt(np.mean(x ** 2))) if len(x) else 0.0

    puhe_rms = rms(np.concatenate([r.aani for _, r, _ in puheet])) or 0.1
    lataukset = {}
    raita = np.zeros(n)
    for tap in tapahtumat:
        nimi, db = tap[1], tap[-1]
        if nimi not in lataukset:
            x = P.lue_aani(P.TEHOSTEET / f"{nimi}.mp3")
            lataukset[nimi] = x / (rms(x) + 1e-9) * puhe_rms
        x = lataukset[nimi] * 10 ** (db / 20)
        if tap[0] == "isku":
            P.lisaa(raita, x, tap[2])
        else:
            a, b = tap[2], tap[3]
            pit = min(len(x), int(max(0.0, b - a) * SR))
            if pit <= 0:
                continue
            j = x[len(x) - pit:].copy()
            h = min(len(j), int(0.08 * SR))
            j[:h] *= np.linspace(0, 1, h)
            P.lisaa(raita, j, b - pit / SR)
    alueet = [(t - 0.05, t + r.kesto + 0.05, 0.3) for t, r, _ in puheet]
    alueet += [(t - 0.15, t + k + 0.15, 0.0) for _, t, k in klipit]
    raita *= P.kayra(n, alueet, 1.0, ramppi=0.04)
    return np.stack([raita, raita], axis=1)


# ---------------------------------------------------------------- pääohjelma

def suomen_paiva():
    from zoneinfo import ZoneInfo
    return datetime.now(ZoneInfo("Europe/Helsinki")).date().isoformat()


def tee(args):
    tarkista_kierto()
    pvm = args.pvm or suomen_paiva()
    tyyppi = args.tyyppi or tyyppi_paivalle(pvm)
    print(f"Ilta {pvm}: {tyyppi}.")
    if tyyppi not in TEHDYT:
        print(f"Tyyppiä {tyyppi} ei ole vielä tehty, iltavideo jää tältä päivältä väliin.")
        return []

    songs = {s["id"]: s for s in json.loads((P.JUURI / "songs.json").read_text(encoding="utf-8"))}
    kertoja = Kertoja(P.VALIMUISTI / "puhe", hiljainen=args.ei_puhetta)
    if kertoja.hiljainen:
        if args.vaadi_puhe:
            raise SystemExit("ELEVENLABS_API_KEY puuttuu, eikä videota tehdä ilman puhetta (--vaadi-puhe).")
        print("Puhe: hiljainen arvio (ei ääntä, tekstitykset arvioiduissa kohdissa).")

    rnd_b = random.Random(f"ilta-{pvm}-{tyyppi}-{args.siemen}")
    if tyyppi == "pikakierros":
        biisit = valitse_pikakierros(rnd_b, pooli(pvm, set(PIKA_TASOT), songs))
        jatko = PIKA_PATKA            # paljastus jatkaa pätkän perästä
    else:
        try:   # tunnetuimmat ensin, Vaikea mukaan vain jos pareja ei muuten löydy
            parit = valitse_kumpi(rnd_b, pooli(pvm, {1, 2}, songs), pareja=3, vuosi=int(pvm[:4]))
        except SystemExit:
            parit = valitse_kumpi(rnd_b, pooli(pvm, {1, 2, 3}, songs), pareja=3, vuosi=int(pvm[:4]))
        biisit = [b for pari in parit for b in pari]
        jatko = KUMPI_PATKA
    print(f"Valittu {len(biisit)} biisiä, tasot {[b['taso'] for b in biisit]}, "
          f"vuosikymmenet {sorted({b['v'] // 10 * 10 for b in biisit})}.")

    def tee_aikajana(rnd):
        if tyyppi == "pikakierros":
            return pikakierros(kertoja, rnd, biisit)
        return kumpi(kertoja, rnd, parit)

    def arvo():
        """Ei lyhennettyjä varapolkuja: vain eri arvonnat täysimittaisista repliikeistä."""
        paras = None
        for y in range(8):
            tulos = tee_aikajana(random.Random(f"ilta-{pvm}-{args.siemen}-{y}"))
            if tulos[0]["kesto"] <= P.KESTO_MAX and tulos[2][0][1] <= P.ENSIMMAINEN_MAX:
                return tulos
            if paras is None or tulos[0]["kesto"] < paras[0]["kesto"]:
                paras = tulos
        return paras

    paras = arvo()
    if tyyppi == "kumpi" and paras[0]["kesto"] > P.KESTO_MAX:
        # Kolme paria ei mahdu ilman pätkien lyhentämistä: kaksi paria.
        print(f"Kolme paria ei mahdu ({paras[0]['kesto']:.1f} s); tehdään kaksi.")
        parit = parit[:2]
        biisit = [b for pari in parit for b in pari]
        paras = arvo()
    ajat, puheet, klipit, paljastukset, tapahtumat = paras

    aanet_ = []
    for b in biisit:
        x = P.lue_aani(P.esikuuntelu(b["id"], songs))
        alku = P.aanen_alku(x)
        aanet_.append((P.normalisoi(x, alku), alku))
    aanet_ += [(x, alku + int(jatko * SR)) for x, alku in aanet_]
    P.tarkista_ei_paallekkain(puheet, klipit)
    eka = klipit[0][1]
    print(f"Kesto {ajat['kesto']:.1f} s, ensimmäinen pätkä {eka:.2f} s, {len(puheet)} repliikkiä, {len(klipit)} pätkää.")
    if eka > P.ENSIMMAINEN_MAX:
        raise SystemExit(f"Ensimmäinen pätkä soi vasta {eka:.2f} s kohdalla (raja {P.ENSIMMAINEN_MAX} s).")
    if ajat["kesto"] > P.KESTO_MAX:
        raise SystemExit(f"Kesto {ajat['kesto']:.1f} s ylittää {P.KESTO_MAX:.0f} s (video/TYYLI.md). Kokeile --siemen.")

    d = date.fromisoformat(pvm)
    data = {
        "tyyppi": tyyppi, "nimi": NIMET[tyyppi], "pvm": f"{d.day}.{d.month}.", "bpm": P.BPM, "ajat": ajat,
        "biisit": [{"tier": b["taso"], "artist": b["a"], "title": siisti(b["t"]), "year": b["v"],
                    "kansi": P.kansi(b["id"], songs)} for b in biisit],
        "sanat": [{**s, "a": round(t + s["a"], 3), "b": round(t + s["b"], 3)}
                  for t, r, nakyy in puheet if nakyy for s in r.sanat],
    }

    P.ULOS.mkdir(exist_ok=True)
    nimi = f"hittispotti-ilta-{pvm}-{tyyppi}" + ("-ei-puhetta" if kertoja.hiljainen else "")
    ulos = Path(args.ulos) if args.ulos else P.ULOS / f"{nimi}.mp4"
    mg = {"normaali": 1.0, "hiljaa": P.MUSIIKKI_HILJAA, "ei": 0.0}.get(args.musiikki, P.MUSIIKKI_HILJAA)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "data.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        edessa, musa = P.miksaa(ajat["kesto"], puheet, klipit, paljastukset, aanet_)
        print("Renderöidään kuvat...")
        kaappaukset = P.ULOS / "kaappaukset" / f"ilta-{pvm}-{tyyppi}"
        shutil.rmtree(kaappaukset, ignore_errors=True)
        tulos = subprocess.run(["node", str(P.TAALLA / "renderoi.js"), str(POHJA), str(tmp / "data.json"),
                                str(tmp / "kuva.mp4"), str(kaappaukset)])
        if tulos.returncode:
            raise SystemExit("Renderöinti tai asettelun tarkistus epäonnistui (ks. KESKITYS- ja TURVA-ALUE-rivit).")
        r = edessa + mg * musa
        if args.tehosteet != "ei":
            r = r + tehosteet(len(r), tapahtumat, klipit, puheet)
        P.kirjoita_wav(r / (np.max(np.abs(r)) + 1e-9) * 0.9, tmp / "aani.wav")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(tmp / "kuva.mp4"), "-i", str(tmp / "aani.wav"),
                        "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac",
                        "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(ulos)], check=True)
    print(f"Valmis: {ulos} ({ajat['kesto']:.1f} s)")
    if kertoja.merkkeja:
        print(f"ElevenLabs: {kertoja.merkkeja} merkkiä tilattu (loput välimuistista).")
    return [ulos]
