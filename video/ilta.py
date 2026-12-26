"""Iltavideo: aamun "eilisen biisit" -videon rinnalle joka päivä eri tyyppi.

    python3 video/generoi.py ilta [--pvm 2026-12-21] [--tyyppi kumpi] [--ei-puhetta]

Tulos: output/hittispotti-ilta-<pvm>-<tyyppi>.mp4, 1080 x 1920, tavoite 20-25 s, enintään 30 s (ei lyhennettyjä varapolkuja).

TYYPIT JA VIIKKORYTMI (tyyppi_paivalle)

    ma  pikakierros   6 biisiä, vaikeus nousee; 2,2 s pätkä, 1,5 s arvausaika,
                      paljastus vähintään 2 s ja biisin nimi ääneen; kuudes
                      jätetään katsojalle ("Tämän jätämme sinulle. Mikä biisi?")
    ti  kumpi         3 paria (2, jos 3 ei mahdu), pätkät 3,5 s, kumpi
                      julkaistiin ensin (katalogin vuosi, kuten pelissä;
                      epävarmat vuodet pois; vuosiero aikakauden mukaan)
    ke  artisti       3 saman artistin biisiä (tasot 1-3, vaikein ensin), 4 s
                      pätkät; sama artisti ei 60 päivään; ei ArtistiSpotin
                      artisteja eilisestä +90 päivään (video/artistispotti.mjs)
    to  unohdettu     "Unohdettu hitti #N": taso 2-3, viimeistään 2012, ei
                      toistu; merkkivuosi (10, 15, 20 ... v) jos osuu
    pe  vaikein       viikon pelipäivien huonoiten tunnistettu biisi tasoilta
                      1-3, oikea osuus tilastopalvelimelta koukussa ääneen
    la, su            vuorotellen jokin edellisistä niin, ettei sama tyyppi
                      ole koskaan kahtena päivänä peräkkäin

POIKKEUSPÄIVÄT (POIKKEUKSET)

    24.12.2026  joulupikakierros  torstain unohdetun hitin tilalle; unohdettu
                      siirtyy seuraavaan torstaihin samalla numerolla ja
                      biisillä (tyyppipaivat ohittaa poikkeuspäivän).
                      Pikakierroksen rakenne ja ajoitus, kuusi suomalaista
                      joulubiisiä joulukalenterin tiedostosta (joulu.json):
                      ehdokkaat ovat tunnisteina tiedostossa
                      video/joulupikakierros.json. Vuotta ei näytetä, koska
                      joulubiisien levytysvuodet ovat usein kokoelmien.
                      Jos joulukalenteri on päivänä auki (app.js), loppuun
                      maininta siitä.
                      Ulkoasu jouluinen (ilta.html, body.joulu): tumma vihreä
                      liukuväri ja vinjetti, pylväät punainen, vihreä ja kulta,
                      satava lumi taustakerroksessa, yksi tähti koukussa ja
                      lopputaulussa. Tasovärit ja oikean vastauksen vihreä
                      ennallaan. Taustamusiikki aanet.joulukappale (oma
                      sävellys, kulkuset osana musiikkia), sama -10 dB.

MISTÄ BIISIT

Katalogista (katalogi.json) vain arvattavat biisit (ei täytebiisejä), ja
niistä pois kaikki, jotka pelin oma arvonta (scripts/arkisto.mjs, laskin)
tuo päivän peliin tänään tai seuraavan 90 päivän aikana, sekä aamuvideon
eilinen päivä. Näin iltavideo ei paljasta tulevia vastauksia. Pätkät ovat
Applen 30 s esikuunteluista kuten pelissä, ja nimiä ei tulosteta lokiin.

Kertoja, ulkoasu, miksaus ja tarkistukset ovat samat kuin aamuvideossa
(video/paivittainen.py, video/TYYLI.md).
"""
import hashlib
import json
import random
import re
import shutil
import subprocess
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np

import kokoelmat
import paivittainen as P
from paivittainen import SR, sanat, sanat_luvuin, sanoin, siisti, Kertoja

POHJA = P.TAALLA / "pohjat" / "automaatti" / "ilta.html"
TULEVAT_PV = 90

TYYPIT = ["pikakierros", "kumpi", "artisti", "unohdettu", "vaikein"]
POIKKEUKSET = {"2026-12-24": "joulupikakierros",   # päivä -> tyyppi (ks. POIKKEUSPÄIVÄT)
               "2027-01-04": "levyjahti-teaser", "2027-01-05": "levyjahti-teaser",
               "2027-01-06": "levyjahti-teaser", "2027-01-07": "levyjahti-julkaisu"}
LEVYJAHTI = ("levyjahti", "levyjahti-teaser", "levyjahti-julkaisu")   # video/levyjahti.py
LEVYJAHTI_VKL = date(2027, 1, 16)   # lauantai; siitä alkaen levyjahti joka viikonloppu (7.1. on silloin viikon vanha)
TEHDYT = set(TYYPIT) | {"joulupikakierros"} | set(LEVYJAHTI)
PIKAT = {"pikakierros", "joulupikakierros"}       # sama rakenne ja ajoitus
NIMET = {"pikakierros": "Pikakierros", "joulupikakierros": "Joulupikakierros", "kumpi": "Kumpi on vanhempi?", "artisti": "Tunnistatko artistin?",
         "unohdettu": "Unohdettu hitti", "vaikein": "Viikon vaikein", "levyjahti": "Levyjahti",
         "levyjahti-teaser": "Levyjahti", "levyjahti-julkaisu": "Levyjahti"}
VIIKKO0 = date(2026, 1, 5)   # maanantai, viikkolaskurin alku


# ---------------------------------------------------------------- tyyppikierto

VKL_TYYPIT = ["pikakierros", "kumpi", "artisti"]   # parhaiten toimivat (1. viikon tilastot)
VKL_ALKU = date(2026, 12, 26)   # tästä alkaen viikonloppuisin vain VKL_TYYPIT


def tyyppi_paivalle(pvm):
    """Arkipäivinä kiinteä tyyppi, viikonloppuna parhaiten toimivista
    (VKL_TYYPIT: pikakierros, kumpi, artisti) vuorotellen; unohdettu ja
    vaikein ovat siis kerran viikossa (to ja pe).

    Lauantai ei ole perjantain "vaikein", sunnuntai ei ole lauantain tyyppi
    eikä maanantain "pikakierros", joten sama tyyppi ei koskaan osu kahdelle
    peräkkäiselle päivälle. Poikkeuspäivinä (POIKKEUKSET) oma tyyppi.
    LEVYJAHTI_VKL alkaen levyjahti on joka viikonloppu yhtenä päivänä,
    vuorotellen lauantaina ja sunnuntaina."""
    if pvm in POIKKEUKSET:
        return POIKKEUKSET[pvm]
    d = date.fromisoformat(pvm)
    vp = d.weekday()
    if vp < 5:
        return TYYPIT[vp]
    vk = (d - VIIKKO0).days // 7
    if d - timedelta(days=vp - 5) < VKL_ALKU:   # aiempi kierto (julkaistut videot)
        la = [t for t in TYYPIT if t != "vaikein"][vk % 4]
        if vp == 5:
            return la
        return [t for t in TYYPIT if t not in (la, "pikakierros")][vk % 3]
    la = VKL_TYYPIT[vk % 3]
    su = [t for t in VKL_TYYPIT if t not in (la, "pikakierros")][0]
    if d - timedelta(days=vp - 5) >= LEVYJAHTI_VKL:
        # Levyjahti joka viikonloppu, vuorotellen lauantaina ja sunnuntaina.
        lj_la = (d - timedelta(days=vp - 5) - LEVYJAHTI_VKL).days // 7 % 2 == 0
        # Toinen päivä: lauantaina pikakierros (sunnuntaina se ei käy, koska maanantai on
        # pikakierros), sunnuntaina vuorotellen kumpi ja artisti. Neljässä viikossa
        # pikakierros 6, kumpi 5, artisti 5.
        if vp == 5:
            return "levyjahti" if lj_la else "pikakierros"
        lj_vk = (d - timedelta(days=vp - 5) - LEVYJAHTI_VKL).days // 7
        return ["kumpi", "artisti"][lj_vk // 2 % 2] if lj_la else "levyjahti"
    return la if vp == 5 else su


def korvaava_tyyppi(pvm):
    """Levyjahdin tilalle, kun vastausdataa ei vielä ole: tyyppi, joka ei ole
    edellisen eikä seuraavan päivän tyyppi (kierron sääntö säilyy)."""
    d = date.fromisoformat(pvm)
    naapurit = {tyyppi_paivalle((d + timedelta(days=k)).isoformat()) for k in (-1, 1)}
    return next(t for t in ["artisti", "kumpi", "pikakierros", "unohdettu", "vaikein"] if t not in naapurit)


def tarkista_kierto(alku="2026-01-01", paivia=800):
    edellinen = None
    d = date.fromisoformat(alku)
    for _ in range(paivia):
        t = tyyppi_paivalle(d.isoformat())
        if t == edellinen and t != "levyjahti-teaser":   # kolme eri teaseria peräkkäin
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


PIKA_TASOT = [1, 2, 2, 3]   # vaikeus nousee; neljäs jätetään katsojalle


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


JOULU_VALINNAT = P.TAALLA / "joulupikakierros.json"


def joulubiisit():
    """Joulukalenterin biisit (joulu.json) tunnisteittain."""
    d = json.loads((P.JUURI / "joulu.json").read_text(encoding="utf-8"))
    return {s["id"]: s for l in d["luukut"] for s in l}


def joulukalenteri_auki(pvm):
    """Onko pelin joulukalenteri auki päivänä pvm: "kaikki" (kaikki luukut
    jo avattu), "auki" tai False. Rajat luetaan app.js:stä (JOULU_VUOSI,
    JOULU_ALKU 1.12., JOULU_LOPPU 6.1., JOULU_LUUKKUJA), jotta video ei lupaa
    kalenteria, joka on jo kiinni."""
    js = (P.JUURI / "app.js").read_text(encoding="utf-8")
    m = re.search(r"const JOULU_VUOSI = (\d{4});", js)
    n = re.search(r"const JOULU_LUUKKUJA = (\d+);", js)
    if not m or not n or "const JOULU_ALKU = `${JOULU_VUOSI}-12-01`;" not in js \
            or "const JOULU_LOPPU = `${JOULU_VUOSI + 1}-01-06`;" not in js:
        print("Joulukalenterin rajoja ei löytynyt app.js:stä; mainintaa ei tehdä.")
        return False
    v = int(m.group(1))
    if not f"{v}-12-01" <= pvm <= f"{v + 1}-01-06":
        return False
    return "kaikki" if pvm >= f"{v}-12-{int(n.group(1)):02d}" else "auki"


def valitse_joulupikakierros(pvm, songs):
    """Kuusi joulubiisiä tiedostosta video/joulupikakierros.json: jokaiselle
    paikalle ensimmäinen ehdokas, joka ei ole pelin tuleva tai eilinen biisi
    (tunniste tai sama nimi katalogissa) eikä jo valittu. Lisää esikuuntelun
    ja kannen songs-sanakirjaan. Nimiä ei tulosteta."""
    valinnat = json.loads(JOULU_VALINNAT.read_text(encoding="utf-8"))
    paikat, asu = valinnat.get(pvm), valinnat.get("kirjoitusasu", {})
    if not paikat:
        raise SystemExit(f"Joulupikakierroksen biisejä ei ole päivälle {pvm} ({JOULU_VALINNAT.name}).")
    jb, pois = joulubiisit(), suljetut(pvm)
    norm = lambda x: re.sub(r"\W", "", siisti(x).lower())
    kat = json.loads((P.JUURI / "katalogi.json").read_text(encoding="utf-8"))
    pois_nimet = {norm(s["title"]) for s in kat if s["id"] in pois}
    out, ohi = [], 0
    for ehd in paikat:
        for i in ehd:
            s = jb.get(i)
            if not s or not s.get("preview") or i in pois or norm(s["title"]) in pois_nimet \
                    or any(b["id"] == i for b in out):
                ohi += 1
                continue
            out.append({"id": i, "a": s["artist"], "t": s["title"], "v": None, "taso": s["tier"],
                        "naytto": asu.get(str(i))})
            songs.setdefault(i, {"preview": s["preview"], "art": s.get("art")})
            break
        else:
            raise SystemExit("Joulupikakierroksen paikalle ei löytynyt sopivaa biisiä.")
    print(f"Joulupikakierros: {len(out)} biisiä, {ohi} ehdokasta ohitettu.")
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


# ---------------------------------------------------------------- artisti, unohdettu, vaikein: valinta

# Iltavideoiden julkaisun ensimmäinen päivä: "Unohdettu hitti #N" lasketaan
# tästä. Ylläpitäjä kertoo päivän; siihen asti numero on aina 1.
ILTA_ALKU = date(2026, 12, 21)    # iltavideoiden julkaisu alkoi; unohdetun hitin numerointi tästä
ARTISTI_IKKUNA = 6               # artistilistan paikkoja päivää kohti (ks. valitse_artisti)
UNOHDETTU_IKKUNA = 4
UNOHDETTU_VUOSI_MAX = 2012       # "vanhempi biisi": julkaistu viimeistään tänä vuonna


def hajautus(siemen, avain):
    """Pysyvä järjestys: listaan lisätty uusi artisti tai biisi ei sekoita muiden paikkoja."""
    return hashlib.sha1(f"{siemen}:{avain}".encode()).hexdigest()


def tyyppipaivat(tyyppi, alku, loppu):
    """Päivät alku ... loppu (mukaan lukien), joina iltavideo on annettua tyyppiä."""
    d, out = alku, []
    while d <= loppu:
        if tyyppi_paivalle(d.isoformat()) == tyyppi:
            out.append(d)
        d += timedelta(days=1)
    return out


def katalogi_arvattavat(songs):
    return [{"id": s["id"], "a": s["artist"], "t": s["title"], "v": s["year"], "taso": s["tier"]}
            for s in json.loads((P.JUURI / "katalogi.json").read_text(encoding="utf-8"))
            if s.get("peli") is not False and s.get("year") and (songs.get(s["id"]) or {}).get("preview")]


def artistispotin_tulevat(pvm):
    """ArtistiSpotin artistit eilisestä pvm + TULEVAT_PV:hen pelin omalla arvonnalla.
    Nimiä ei tulosteta (TYYLI.md)."""
    t = subprocess.run(["node", str(P.TAALLA / "artistispotti.mjs"), pvm, str(TULEVAT_PV)],
                       cwd=P.JUURI, capture_output=True, text=True)
    if t.returncode:
        raise SystemExit(t.stderr.strip() or "artistispotti.mjs kaatui")
    return set(json.loads(t.stdout))


def artisti_osuu(nimi, kielletyt):
    """Katalogin artistikenttä (voi olla "X & Y" tai "X feat. Y") osuu kiellettyyn nimeen."""
    n = nimi.lower()
    osat = {o.strip() for o in re.split(r"\s*(?:&|,| feat\.? | ft\.? | ja | and | x )\s*", n) if o.strip()}
    return n in kielletyt or bool(osat & kielletyt)


def artistiehdokkaat(kaikki):
    """Artistit, joilla on vähintään kolme arvattavaa biisiä tasoilta 1-3
    (TYYLI.md: laajasti tunnetut) ja ainakin yksi tunnettu (taso 1-2),
    pysyvässä hajautusjärjestyksessä."""
    ryhmat = {}
    for b in kaikki:
        if b["taso"] <= 3:
            ryhmat.setdefault(b["a"], []).append(b)
    ok = [a for a, l in ryhmat.items() if len(l) >= 3 and min(b["taso"] for b in l) <= 2]
    return sorted(ok, key=lambda a: hajautus("artisti", a.lower())), ryhmat


def valitse_artisti(pvm, songs):
    """Saman artistin kolme biisiä, vaikein ensin ja tunnetuin viimeisenä.

    Sama artisti ei toistu 60 päivään: artistipäivät käyvät pysyvää listaa
    läpi ARTISTI_IKKUNA paikan ikkunoina, jotka eivät mene päällekkäin, ja
    lista kiertää vasta kun kaikki ikkunat on käytetty (tarkistettu
    tarkista_artistikierto). Ikkunasta otetaan ensimmäinen artisti, joka ei
    ole ArtistiSpotin tuleva artisti eikä jonka biisit tule peliin."""
    kaikki = katalogi_arvattavat(songs)
    jarj, ryhmat = artistiehdokkaat(kaikki)
    tarkista_artistikierto(len(jarj))
    k = len(tyyppipaivat("artisti", VIIKKO0, date.fromisoformat(pvm))) - 1
    pois, kielletyt = suljetut(pvm), artistispotin_tulevat(pvm)
    for j in range(len(jarj)):
        a = jarj[(k * ARTISTI_IKKUNA + j) % len(jarj)]
        if j == ARTISTI_IKKUNA:
            print("Artistin ikkunassa ei ollut sopivaa; jatketaan listaa.")
        if artisti_osuu(a, kielletyt):
            continue
        l = [b for b in ryhmat[a] if b["id"] not in pois]
        if len(l) < 3 or min(b["taso"] for b in l) > 2:
            continue
        rnd = random.Random(f"artisti-{pvm}")
        l.sort(key=lambda b: (b["taso"], rnd.random()))
        valitut = [l[0]] + rnd.sample(l[1:], 2)
        return sorted(valitut, key=lambda b: -b["taso"])   # vaikein ensin
    raise SystemExit("Artistivideolle ei löytynyt sopivaa artistia.")


def tarkista_artistikierto(lista_pituus, alku="2026-01-01", paivia=800):
    """Sama artisti ei 60 päivään: 60 päivän ikkunan artistipäivät x ikkuna < listan pituus."""
    d0 = date.fromisoformat(alku)
    paivat = tyyppipaivat("artisti", d0, d0 + timedelta(days=paivia))
    enint = max(sum(1 for x in paivat if p <= x < p + timedelta(days=60)) for p in paivat)
    if enint * ARTISTI_IKKUNA >= lista_pituus:
        raise SystemExit(f"Artistilista liian lyhyt 60 päivän sääntöön ({lista_pituus} artistia).")


def unohdettu_numero(pvm):
    if ILTA_ALKU is None:
        return 1
    return max(1, len(tyyppipaivat("unohdettu", ILTA_ALKU, date.fromisoformat(pvm))))


def valitse_unohdettu(pvm, songs):
    """Yksi vanhempi biisi (taso 2-3, viimeistään UNOHDETTU_VUOSI_MAX).
    Jakso N käyttää pysyvän listan ikkunaa N, joten sama biisi ei toistu
    ennen kuin lista on kierretty. Vuosi näkyy ja siitä lasketaan
    merkkivuosi, joten epävarman vuoden biisit (kokoelmat.py) jäävät pois."""
    n = unohdettu_numero(pvm)
    # Biisi vaihtuu unohdettu-päivien mukaan riippumatta näytettävästä numerosta.
    jakso = len(tyyppipaivat("unohdettu", VIIKKO0, date.fromisoformat(pvm)))
    lista = sorted((b for b in katalogi_arvattavat(songs) if b["taso"] in (2, 3) and b["v"] <= UNOHDETTU_VUOSI_MAX),
                   key=lambda b: hajautus("unohdettu", b["id"]))
    pois = suljetut(pvm)
    alku = (jakso - 1) * UNOHDETTU_IKKUNA
    ehdokkaat = [lista[(alku + j) % len(lista)] for j in range(min(len(lista), 40))]
    tiedot = kokoelmat.levytiedot([b["id"] for b in ehdokkaat])
    for j, b in enumerate(ehdokkaat):
        if b["id"] in pois or kokoelmat.epailyttava({"id": b["id"], "year": b["v"]}, tiedot):
            continue
        if j >= UNOHDETTU_IKKUNA:
            print("Unohdetun ikkunassa ei ollut sopivaa; jatketaan listaa.")
        return n, b
    raise SystemExit("Unohdetulle hitille ei löytynyt biisiä.")


def merkkivuosi(vuosi, pvm):
    ika = int(pvm[:4]) - vuosi
    return ika if ika >= 10 and ika % 5 == 0 else None


def vaikein_paivat(pvm, tanaan, paivat):
    """Pelipäivät, joilta viikon vaikein saa tulla: viikko ennen julkaisupäivää,
    mutta vain päättyneet päivät, jotka eivät ole aamuvideon päivä. Video
    julkaistaan pvm-päivänä klo 19, kun pvm:n peli on käynnissä; pvm ja tulevat eivät
    siis koskaan käy, eikä myöskään ajohetken kuluva päivä (tanaan) eikä eilinen
    (pvm - 1, aamuvideon biisit)."""
    d = date.fromisoformat(pvm)
    raja = min(d - timedelta(days=1), date.fromisoformat(tanaan))
    return sorted(k for k in paivat if d - timedelta(days=7) <= date.fromisoformat(k) < raja)


def valitse_vaikein(pvm, songs, tanaan=None):
    """Viikon (pvm-7 ... pvm-1) pelipäivien huonoiten nopeasti tunnistettu
    biisi tasoilta 1-3 (TYYLI.md: laajasti tunnetut). Mittari on
    tilastopalvelimen oikea luku: 2 sekunnissa tai nopeammin tunnistaneet
    (a0 + a1 + a2, pätkät 0,1 / 0,5 / 2 s) / kierrokset, vähintään
    TILASTO_MIN kierrosta.
    Pois biisit, jotka tulevat peliin uudelleen 90 päivän sisällä."""
    koodi = """
import("./scripts/arkisto.mjs").then((m) => {
  const p = m.menneet(process.argv[1]);
  console.log(JSON.stringify(Object.entries(p).map(([k, v]) => ({ pvm: k, b: v.b }))));
});"""
    t = subprocess.run(["node", "-e", koodi, pvm], cwd=P.JUURI, capture_output=True, text=True)
    if t.returncode:
        raise SystemExit(t.stderr.strip() or "arkisto.mjs kaatui")
    menneet = json.loads(t.stdout)
    sallitut = set(vaikein_paivat(pvm, tanaan or suomen_paiva(), [x["pvm"] for x in menneet]))
    viikko = [x for x in menneet if x["pvm"] in sallitut]
    vuodet = {s["id"]: s["year"] for s in json.loads((P.JUURI / "katalogi.json").read_text(encoding="utf-8"))}
    biisit = []
    for x in viikko:
        for b in x["b"]:
            if b["taso"] in (1, 2, 3) and (songs.get(b["id"]) or {}).get("preview"):
                biisit.append({**b, "v": vuodet.get(b["id"], b["v"]), "pelattu": x["pvm"]})
    idt, tilasto = [b["id"] for b in biisit], {}
    for k in range(0, len(idt), 10):   # tilastopalvelin ottaa enintään 10 tunnistetta kerralla
        try:
            rivit = json.loads(P.hae(f"{P.TILASTOT}/koonti?id={','.join(map(str, idt[k:k + 10]))}", 20))
        except Exception as e:
            raise SystemExit(f"Tilastoja ei saatu ({e}).")
        for rv in rivit:
            a = [int(x or 0) for x in (rv.get("a") or [])] + [0, 0, 0]
            tilasto[rv["id"]] = (int(rv.get("n") or 0), sum(a[:3]))
    pois = suljetut(pvm)
    kelpaa = [(b, *tilasto[b["id"]]) for b in biisit
              if tilasto.get(b["id"], (0,))[0] >= P.TILASTO_MIN and b["id"] not in pois]
    print(f"Vaikein: {len(viikko)} pelipäivää, {len(biisit)} biisiä tasoilta 1-3, {len(kelpaa)} tilastollista.")
    if not kelpaa:
        raise SystemExit("Viikon vaikeimmalle ei ole tarpeeksi tilastoja.")
    b, n, nopea = min(kelpaa, key=lambda x: (x[2] / x[1], -x[1]))
    # Varmistus: vastaus ei koskaan julkaisupäivän tai tulevan päivän biisi.
    if b["pelattu"] not in sallitut or b["id"] in pois:
        raise SystemExit("Viikon vaikein osui päivään, jota ei saa näyttää.")
    return b, {"n": n, "tunnisti": nopea}


def prosenttilause(osuus_n, n):
    """(ruutu, puhe) samassa muodossa (P.osuus): "Vain 3/100" / "vain kolme sadasta",
    "Vain 23 %" / "vain 23 %"; ("0 %", "ei kukaan"), jos kukaan ei tunnistanut."""
    return P.osuus(osuus_n, n) or ("0 %", "ei kukaan")


# ---------------------------------------------------------------- käsikirjoitus ja aikajana

PIKA_PATKA = 2.2      # pätkä
PIKA_ARVAUS = 1.2     # arvausaika pätkän jälkeen
PIKA_VASTAUS = 1.5    # paljastus vähintään
PIKA_AUKI = 3.0       # viimeinen, katsojalle jätetty pätkä
LOPPU = 1.6           # lopputaulu vähintään; kommenttikehote lyhyt (1-2 s)
KUMPI_PATKA = 2.8
KUMPI_ARVAUS = 1.2    # arvausaika toisen pätkän jälkeen
KUMPI_VASTAUS = 2.2   # paljastus vähintään


def pikakierros(kertoja, rnd, biisit, koukut=("Montako tunnistat?", "Montako näistä tunnistat?"), loppu_lisa=0.0):
    """Koukku (ensimmäisen biisin ruutu heti, kertoja kysyy) -> 3 x [pätkä, arvaa,
    paljastus kansikuvalla] -> neljäs pätkä kysymysmerkin kanssa ("Tämän jätämme
    sinulle") -> lyhyt lopputaulu."""
    puheet, klipit, paljastukset, kierrokset = [], [], [], []

    def sano(osat, t, tekstitys=True):
        r = kertoja.sano(osat)
        puheet.append((t, r, tekstitys))
        return t + r.kesto

    n = len(biisit)
    e = sano(sanat(rnd.choice(list(koukut))), 0.1)   # tekstitetty: ei otsikkoruutua
    koukku = 0.0
    t = -0.4   # ensimmäinen ruutu näkyy jo ensimmäisessä kuvassa
    for i in range(n):
        auki = i == n - 1
        if auki:
            # Kysymysruutu ehtii näkyä ennen pätkää; pätkä soi rauhassa.
            soitto = t + 0.5
            klipit.append((i, soitto, PIKA_AUKI))
            # Pätkien aikana ei koskaan puhetta: kysymys vasta pätkän jälkeen.
            e = sano(sanat("Mikä biisi? Kerro kommenteissa!"),
                     soitto + PIKA_AUKI + 0.2, tekstitys=False)
            loppu = e + 0.2
            kierrokset.append({"alku": t, "soitto": soitto, "kesto": PIKA_AUKI, "arvaus": None,
                               "vastaus": None, "loppu": loppu})
        else:
            soitto = e + 0.15 if i == 0 else t + 0.15
            klipit.append((i, soitto, PIKA_PATKA))
            v = soitto + PIKA_PATKA + PIKA_ARVAUS
            loppu = v + PIKA_VASTAUS
            # Kertoja sanoo biisin nimen lyhyesti; nimi ja artisti ruudulla.
            e = sano(sanat(siisti(biisit[i]["t"]) + "!"), v + 0.15, tekstitys=False)
            loppu = max(loppu, e + 0.3)
            paljastukset.append((n + i, v, loppu))   # sama biisi jatkuu pätkän perästä
            kierrokset.append({"alku": t, "soitto": soitto, "kesto": PIKA_PATKA, "arvaus": soitto + PIKA_PATKA,
                               "vastaus": v, "loppu": loppu})
        t = loppu
    loppu_a = t
    kesto = loppu_a + LOPPU + loppu_lisa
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

    # Ei otsikkoruutua: otsikko "Kumpi on vanhempi?" ja ensimmäinen pari näkyvät
    # heti, ja kertoja kysyy saman (ei tekstitystä, sama teksti ruudulla).
    e = sano(sanat(rnd.choice(["Kumpi on vanhempi?", "Kumpi julkaistiin ensin?"])), 0.1, tekstitys=False)
    koukku = 0.0
    t = -0.4
    np_ = len(parit)
    for p, pari in enumerate(parit):
        alku = t
        if p:
            e = alku   # toinen pari heti, suhahdus kertoo vaihdon
        a = e + 0.15 if p == 0 else e + 0.35
        b = a + KUMPI_PATKA + 0.3
        i, j = 2 * p, 2 * p + 1
        klipit += [(i, a, KUMPI_PATKA), (j, b, KUMPI_PATKA)]
        kysymys = b + KUMPI_PATKA + 0.15
        vastaus = kysymys + KUMPI_ARVAUS   # "Arvaa!" ja jännite; kysymys on otsikkona ruudulla
        o = 0 if pari[0]["v"] < pari[1]["v"] else 1
        ero = abs(pari[0]["v"] - pari[1]["v"])
        nimi = ["Ykkönen", "Kakkonen"][o]
        e = sano(sanat(f"{nimi}!"), vastaus + 0.15, tekstitys=False)   # vuodet ruudulla
        loppu = max(e + 0.4, vastaus + KUMPI_VASTAUS)
        paljastukset.append((2 * np_ + 2 * p + o, vastaus, loppu))   # vanhempi jatkuu pätkästään
        lohkot.append({"alku": alku, "soitot": [a, b], "kesto": KUMPI_PATKA, "kysymys": kysymys,
                       "vastaus": vastaus, "loppu": loppu, "vanhempi": o, "biisit": [i, j]})
        t = loppu
    loppu_a = t
    e = sano(sanat(rnd.choice(["Montako sait oikein? Kommentoi!", "Montako arvasit oikein? Kommentoi!"])),
             loppu_a + 0.2, tekstitys=False)
    kesto = max(e + 0.4, loppu_a + LOPPU)
    ajat = {"koukku": koukku, "parit": lohkot, "loppu": loppu_a, "kesto": kesto}
    tapahtumat = []
    for p, l in enumerate(lohkot):
        if p:
            tapahtumat.append(("isku", "suhahdus", l["alku"] - 0.2, -6))
        tapahtumat.append(("nousu", "jannite", l["kysymys"], l["vastaus"], -6))
        tapahtumat.append(("isku", "paljastus", l["vastaus"] - 0.1, -6))
    return ajat, puheet, klipit, paljastukset, tapahtumat


ARTISTI_PATKA = 3.2      # jokaisesta kolmesta biisistä; ääni ehtii kuulua
ARTISTI_ARVAUS = 1.2
ARTISTI_VASTAUS = 2.8    # artistin nimi ja kolme biisiä ruudulla
YKSI_PATKAT = {"unohdettu": [2.0, 4.0], "vaikein": [1.0, 3.0]}   # lyhyt, sitten pidempi
YKSI_ARVAUS = 1.2
YKSI_VASTAUS = {"unohdettu": 4.5, "vaikein": 3.0}   # unohdettu saa soida: nostalgia


def _puhuja(puheet, kertoja):
    def sano(osat, t, tekstitys=True):
        r = kertoja.sano(osat)
        puheet.append((t, r, tekstitys))
        return t + r.kesto
    return sano


def artisti(kertoja, rnd, biisit, nimi):
    """Koukku (otsikko ja kolme korttia heti) -> 3 x pätkä, ensimmäisen jälkeen
    "Tiedätkö jo?" -> "Kuka artisti?" -> paljastus (artisti ja kolme biisiä,
    viimeinen jatkuu) -> lyhyt lopputaulu."""
    puheet, klipit = [], []
    sano = _puhuja(puheet, kertoja)
    # Otsikko "Tunnistatko artistin?" on ruudulla heti, ei tekstitystä.
    e = sano(sanat(rnd.choice(["Tunnistatko artistin?", "Kuka laulaa nämä?"])), 0.1,
             tekstitys=False)
    koukku = 0.0
    t, lohkot = -0.4, []
    for i in range(3):
        alku = t
        soitto = e + 0.15 if i == 0 else alku + 0.3
        klipit.append((i, soitto, ARTISTI_PATKA))
        loppu = soitto + ARTISTI_PATKA
        if i == 0:
            loppu = sano(sanat(rnd.choice(["Tiedätkö jo?", "Tunnistatko?"])), loppu + 0.2) + 0.05
        lohkot.append({"alku": alku, "soitto": soitto, "kesto": ARTISTI_PATKA, "loppu": loppu})
        t = loppu
    kysymys = t + 0.2
    e = sano(sanat("Kuka artisti?"), kysymys)
    vastaus = e + ARTISTI_ARVAUS
    e = sano(sanat(f"{nimi}!"), vastaus + 0.15, tekstitys=False)   # nimi ruudulla
    loppu_a = max(e + 0.5, vastaus + ARTISTI_VASTAUS)
    e = sano(sanat(rnd.choice(["Monennestako tunnistit? Kommentoi!", "Montako biisiä tarvitsit? Kommentoi!"])),
             loppu_a + 0.2, tekstitys=False)
    kesto = max(e + 0.4, loppu_a + LOPPU)
    ajat = {"koukku": koukku, "lohkot": lohkot, "kysymys": kysymys, "vastaus": vastaus, "loppu": loppu_a, "kesto": kesto}
    tapahtumat = [("isku", "suhahdus", l["alku"] - 0.1, -6) for l in lohkot[1:]]
    tapahtumat += [("nousu", "jannite", kysymys, vastaus, -6), ("isku", "paljastus", vastaus - 0.1, -6)]
    return ajat, puheet, klipit, [(3 + 2, vastaus, loppu_a)], tapahtumat


def yksi(kertoja, rnd, tyyppi, b, avaus, kysymykset, paljastus, lisa, lopetus):
    """Yhden biisin video (unohdettu, vaikein): haaste ruudulla ja ääneen heti
    (ei johdantoa) -> lyhyt pätkä heti perään -> "Tiedätkö jo?" -> pidempi pätkä
    -> kysymys ja arvausaika -> paljastus (biisi jatkuu) -> mahdollinen
    lisärepliikki -> lyhyt lopputaulu."""
    puheet, klipit = [], []
    sano = _puhuja(puheet, kertoja)
    e = sano(sanat_luvuin(avaus), 0.1, tekstitys=False)   # sama teksti ruudulla isona
    koukku = e + 0.1
    p1, p2 = YKSI_PATKAT[tyyppi]
    s1 = koukku + 0.1
    klipit.append((0, s1, p1))
    e = sano(sanat(rnd.choice(["Tiedätkö jo?", "Tunnistatko?"])), s1 + p1 + 0.2)
    s2 = e + 0.25
    klipit.append((0, s2, p2))
    kysymys = s2 + p2 + 0.2
    e = sano(sanat(rnd.choice(kysymykset)), kysymys)
    vastaus = e + YKSI_ARVAUS
    e = sano(paljastus, vastaus + 0.15, tekstitys=False)   # nimi ruudulla
    if lisa:
        e = sano(sanat(lisa), e + 0.2, tekstitys=False)   # sama ruudulla merkkinä
    loppu_a = max(e + 0.5, vastaus + YKSI_VASTAUS[tyyppi])
    e = sano(sanat(rnd.choice(lopetus)), loppu_a + 0.2, tekstitys=False)
    kesto = max(e + 0.4, loppu_a + LOPPU)
    lohkot = [{"alku": koukku, "soitot": [s1, s2], "kestot": [p1, p2], "kysymys": kysymys, "vastaus": vastaus,
               "loppu": loppu_a}]
    ajat = {"koukku": koukku, "lohkot": lohkot, "kysymys": kysymys, "vastaus": vastaus, "loppu": loppu_a, "kesto": kesto}
    tapahtumat = [("nousu", "jannite", kysymys, vastaus, -6), ("isku", "paljastus", vastaus - 0.1, -6)]
    return ajat, puheet, klipit, [(1, vastaus, loppu_a)], tapahtumat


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
    if tyyppi in LEVYJAHTI:
        import levyjahti
        try:
            return levyjahti.tee(args, tyyppi, pvm)
        except levyjahti.EiDataa as e:
            if args.tyyppi:
                raise SystemExit(str(e))
            tyyppi = korvaava_tyyppi(pvm)
            print(f"{e} Iltavideo on tänään {tyyppi}.")

    songs = {s["id"]: s for s in json.loads((P.JUURI / "songs.json").read_text(encoding="utf-8"))}
    kertoja = Kertoja(P.VALIMUISTI / "puhe", hiljainen=args.ei_puhetta)
    if kertoja.hiljainen:
        if args.vaadi_puhe:
            raise SystemExit("ELEVENLABS_API_KEY puuttuu, eikä videota tehdä ilman puhetta (--vaadi-puhe).")
        print("Puhe: hiljainen arvio (ei ääntä, tekstitykset arvioiduissa kohdissa).")

    rnd_b = random.Random(f"ilta-{pvm}-{tyyppi}-{args.siemen}")
    d = date.fromisoformat(pvm)
    ekstra = {}
    if tyyppi == "artisti":
        biisit = valitse_artisti(pvm, songs)
        jatko = ARTISTI_PATKA
        ekstra = {"artisti": biisit[0]["a"]}
    elif tyyppi == "unohdettu":
        numero, b = valitse_unohdettu(pvm, songs)
        biisit, jatko = [b], YKSI_PATKAT[tyyppi][1]
        ekstra = {"numero": numero, "merkkivuosi": merkkivuosi(b["v"], pvm)}
    elif tyyppi == "vaikein":
        b, luku = valitse_vaikein(pvm, songs)
        biisit, jatko = [b], YKSI_PATKAT[tyyppi][1]
        iso, luku_puhe = prosenttilause(luku["tunnisti"], luku["n"])
        pd = date.fromisoformat(b["pelattu"])
        ekstra = {"iso": iso, "pelattu": f"{pd.day}.{pd.month}."}
        print(f"Vaikein: {luku['tunnisti']}/{luku['n']} tunnisti 2 sekunnissa ({iso}).")
        # Haaste heti ääneen ja ruudulle ("Vain 33 % tunnisti tämän!"), pätkä soi heti
        # perään. Ehto "kahdesta sekunnista" ja "Tunnistatko sinä?" ovat ruudulla.
        # Koko lause "... Tunnistatko sinä?" ääneen veisi lähes 5 s ennen pätkää, joten
        # kysymys on vain ruudulla haasteen alla.
        avaukset = [["Kukaan ei tunnistanut tätä!" if not luku["tunnisti"]
                     else luku_puhe[0].upper() + luku_puhe[1:] + " tunnisti tämän!"]]
    elif tyyppi == "pikakierros":
        biisit = valitse_pikakierros(rnd_b, pooli(pvm, set(PIKA_TASOT), songs))
        jatko = PIKA_PATKA            # paljastus jatkaa pätkän perästä
    elif tyyppi == "joulupikakierros":
        biisit = valitse_joulupikakierros(pvm, songs)
        jatko = PIKA_PATKA
        ekstra = {"joulukalenteri": joulukalenteri_auki(pvm)}
        print(f"Joulukalenteri: {ekstra['joulukalenteri'] or 'kiinni'}.")
    else:
        try:   # tunnetuimmat ensin, Vaikea mukaan vain jos pareja ei muuten löydy
            parit = valitse_kumpi(rnd_b, pooli(pvm, {1, 2}, songs), pareja=2, vuosi=int(pvm[:4]))
        except SystemExit:
            parit = valitse_kumpi(rnd_b, pooli(pvm, {1, 2, 3}, songs), pareja=2, vuosi=int(pvm[:4]))
        biisit = [b for pari in parit for b in pari]
        jatko = KUMPI_PATKA
    print(f"Valittu {len(biisit)} biisiä, tasot {[b['taso'] for b in biisit]}, "
          f"vuosikymmenet {sorted({b['v'] // 10 * 10 for b in biisit if b['v']})}.")

    def tee_aikajana(rnd):
        if tyyppi == "pikakierros":
            return pikakierros(kertoja, rnd, biisit)
        if tyyppi == "joulupikakierros":
            # Lyhyet koukut: "6 joulubiisiä" on ruudulla, ensimmäinen pätkä <= 2,5 s.
            return pikakierros(kertoja, rnd, biisit, ("Montako joulubiisiä tunnistat?", "Montako tunnistat?"),
                               loppu_lisa=1.0 if ekstra.get("joulukalenteri") else 0.0)   # aikaa lukea maininta
        if tyyppi == "kumpi":
            return kumpi(kertoja, rnd, parit)
        if tyyppi == "artisti":
            return artisti(kertoja, rnd, biisit, siisti(biisit[0]["a"]))
        b = biisit[0]
        nimi = [("Se oli", None), (P.puheeksi(f"{siisti(b['a'])},"), None), (P.puheeksi(f"{siisti(b['t'])}!"), None)]
        if tyyppi == "unohdettu":
            mv = ekstra["merkkivuosi"]
            # Kysymys ruudulla isona ja ääneen, pätkä heti perään; jakson numero ylärivillä.
            return yksi(kertoja, rnd, tyyppi, b, "Muistatko tämän hitin?",
                        ["Mikä biisi?", "Kenen biisi?", "Tunnistatko nyt?"], nimi,
                        f"Se täyttää tänä vuonna {sanoin(mv)} vuotta!" if mv else None,
                        ["Muistitko tämän? Kommentoi!", "Muistatko tämän? Kerro kommenteissa!"])
        return yksi(kertoja, rnd, tyyppi, b, rnd.choice(avaukset[0]),
                    ["Mikä biisi?", "Kenen biisi?", "Tunnistatko nyt?"], nimi, None,
                    ["Tunnistitko sinä? Kommentoi!", "Tunnistitko? Kerro kommenteissa!"])

    def arvo(raja=P.ENSIMMAINEN_MAX):
        """Ei lyhennettyjä varapolkuja: vain eri arvonnat täysimittaisista repliikeistä."""
        paras = None
        for y in range(8):
            tulos = tee_aikajana(random.Random(f"ilta-{pvm}-{args.siemen}-{y}"))
            if tulos[0]["kesto"] <= P.KESTO_MAX and tulos[2][0][1] <= raja:
                return tulos
            if paras is None or tulos[2][0][1] < paras[2][0][1]:
                paras = tulos
        return paras

    raja = P.ENSIMMAINEN_MAX
    paras = arvo()
    if tyyppi == "vaikein" and paras[2][0][1] > raja:
        # Sama periaate kuin aamussa: koukun luku sanotaan, raja joustaa.
        raja = P.ENSIMMAINEN_LUKU
        print(f"Koukun lukulause ei mahdu {P.ENSIMMAINEN_MAX} s:iin; ensimmäinen pätkä saa alkaa {raja} s kohdalla.")
        paras = arvo(raja)
        while paras[2][0][1] > raja and len(avaukset) > 1:
            print("Koko lukulause ei mahdu; \"kahdesta sekunnista\" vain ruudulla.")
            avaukset.pop(0)
            paras = arvo(raja)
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
    if eka > raja:
        raise SystemExit(f"Ensimmäinen pätkä soi vasta {eka:.2f} s kohdalla (raja {raja} s).")
    if ajat["kesto"] > P.KESTO_MAX:
        raise SystemExit(f"Kesto {ajat['kesto']:.1f} s ylittää {P.KESTO_MAX:.0f} s (video/TYYLI.md). Kokeile --siemen.")

    data = {
        "tyyppi": tyyppi, "ekstra": ekstra, "nimi": NIMET[tyyppi], "pvm": f"{d.day}.{d.month}.",
        "bpm": P.JOULU_BPM if tyyppi == "joulupikakierros" else P.BPM, "ajat": ajat,
        "biisit": [{"tier": b["taso"], "artist": b["a"], "title": b.get("naytto") or siisti(b["t"]), "year": b["v"],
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
        edessa, musa = P.miksaa(ajat["kesto"], puheet, klipit, paljastukset, aanet_,
                                joulu=tyyppi == "joulupikakierros")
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
    # Kuvatekstin data julkaisua varten (video/kuvateksti.py): ei nimiä.
    import kuvateksti
    kuvateksti.tallenna(ulos, kuvateksti.tiedot_ilta(
        tyyppi, biisit, ekstra, parit if tyyppi == "kumpi" else None, luku if tyyppi == "vaikein" else None))
    if kertoja.merkkeja:
        print(f"ElevenLabs: {kertoja.merkkeja} merkkiä tilattu (loput välimuistista).")
    return [ulos]
