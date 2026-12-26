"""Ehdotetut kuvatekstit julkaisuille (video/julkaise.py -> julkaisut.json).

Rakenne: avauslause + kommenttipyyntö, rivinvaihto, "Pelaa: hittispotti.fi",
tyhjä rivi ja hashtagit. Avauslauseita on jokaiselle tyypille 9 ja
kommenttipyyntöjä 8. Valinta tehdään julkaisupäivän järjestysnumerosta
kiinteässä sekoitetussa järjestyksessä päivän datalle sopivista
lauseista, joten sama avaus ei toistu viikon sisällä (sopivia >= 7)
eikä sama kommenttipyyntö (8 > 7).

Lauseissa käytetään vain päivän dataa, joka ei paljasta vastauksia:
koukun prosenttiluku, vuosikymmenet, vuosierot, jakson numero ja ikä.
Ei biisien eikä artistien nimiä (video/TYYLI.md), eikä vaikeimman
biisin pelipäivää, josta vastauksen voisi hakea arkistosta.

Levyjahti-videoilla (video/levyjahti.py) omat lauseet haasteelle,
teasereille ja julkaisuvideolle, tagi #levyjahti ja Pelaa-rivillä
Levyjahdin osoite (teasereissa "Levyjahti alkaa torstaina: hittispotti.fi",
ei osoitetta /levyjahti ennen julkaisua). Haasteen lauseissa vain
vastanneiden ja harvinaisen keksineiden määrät, ei vastauksia.

Joulupikakierroksella (poikkeuspäivä, video/ilta.py) on omat lauseensa
ja tagit #joulubiisit ja #joulu, ja jos joulukalenteri on auki, sama
maininta kuin videon lopussa. Erikoispäivinä (ERIKOISAVAUS, esim.
joulupäivän vaikein) avaus on päivän oma, jos sen data sopii.

Generaattorit tallentavat datan videon viereen (tallenna), ja
julkaisuskripti lukee sen (lue).
"""
import hashlib
import json
from datetime import date
from pathlib import Path

PERUSTAGIT = ["#hittispotti", "#suomimusiikki", "#musavisa", "#tunnistabiisi"]
TYYPPITAGI = {
    "aamu": "#päivänbiisit", "pikakierros": "#pikakierros", "kumpi": "#kumpionvanhempi",
    "artisti": "#arvaaartisti", "unohdettu": "#unohdettuhitti", "vaikein": "#viikonvaikein",
    "joulupikakierros": "#joulubiisit #joulu",
    "levyjahti": "#levyjahti", "levyjahti-teaser": "#levyjahti", "levyjahti-julkaisu": "#levyjahti",
}
# Pelaa-rivi: Levyjahdin osoite vasta julkaisusta alkaen, teasereissa päivä.
PELAA = {"levyjahti": "Pelaa: hittispotti.fi/levyjahti", "levyjahti-julkaisu": "Pelaa nyt: hittispotti.fi/levyjahti",
         "levyjahti-teaser": "Levyjahti alkaa torstaina: hittispotti.fi"}
KALENTERI = {"kaikki": "Joulukalenterin kaikki luukut ovat auki.", "auki": "Joulukalenteri on auki."}
ALKU = date(2026, 1, 1)


# ---------------------------------------------------------------- data generaattoreista

def tiedot_aamu(biisit, luku):
    """Aamuvideo: koukun luku (viimeisen biisin 0,1 s tunnistus) ja tasot."""
    t = {"tasot": [b["taso"] for b in biisit]}
    if luku:
        t.update(n=luku["n"], a0=luku["a0"])
    return t


def tiedot_ilta(tyyppi, biisit, ekstra=None, parit=None, luku=None):
    ekstra = ekstra or {}
    vk = sorted({b["v"] // 10 * 10 for b in biisit if b.get("v")})
    if tyyppi == "pikakierros":
        return {"vuosikymmenet": vk, "biiseja": len(biisit)}
    if tyyppi == "joulupikakierros":
        return {"biiseja": len(biisit), "joulukalenteri": ekstra.get("joulukalenteri") or None}
    if tyyppi == "kumpi":
        return {"erot": [abs(a["v"] - b["v"]) for a, b in parit]}
    if tyyppi == "artisti":
        return {"vuosikymmenet": vk}
    if tyyppi == "unohdettu":
        return {"vuosikymmen": vk[0] if vk else None, "numero": ekstra.get("numero"),
                "ika": ekstra.get("merkkivuosi")}
    if tyyppi == "vaikein":
        return {"tunnisti": luku["tunnisti"], "n": luku["n"]} if luku else {}
    return {}


def polku(mp4):
    return Path(mp4).with_suffix(".kuvateksti.json")


def tallenna(mp4, tiedot):
    polku(mp4).write_text(json.dumps(tiedot, ensure_ascii=False), encoding="utf-8")


def lue(mp4):
    p = polku(mp4)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


# ---------------------------------------------------------------- muotoilu

def prosentti(osuus, n):
    """Sama muotoilu kuin videon ruudulla: "Alle 1 %", "Vain 5 %", "60 %"; None jos ei kukaan."""
    if not n or osuus == 0:
        return None
    p = round(100 * osuus / n)
    if p == 0:
        return "Alle 1 %"
    return f"Vain {p} %" if p < 50 else f"{p} %"


def luvun(v):
    """1990 -> "90-luvun", 2010 -> "2010-luvun"."""
    return f"{v % 100:02d}-luvun" if v < 2000 else f"{v}-luvun"


def lta(v):
    return f"{v % 100:02d}-luvulta" if v < 2000 else f"{v}-luvulta"


def lle(v):
    return f"{v % 100:02d}-luvulle" if v < 2000 else f"{v}-luvulle"


def vuotta(n):
    return "1 vuosi" if n == 1 else f"{n} vuotta"


def muuttujat(tyyppi, t):
    """Lauseisiin sijoitettavat arvot; puuttuva arvo = lause ei käy tälle päivälle."""
    m = {}
    if tyyppi == "aamu":
        if "n" in t:
            if t["a0"] == 0:
                m["kukaan"] = True
            else:
                m["P"] = prosentti(t["a0"], t["n"])
                m["p"] = m["P"][0].lower() + m["P"][1:]
        if t.get("tasot") and max(t["tasot"]) >= 3:
            m["vaikea"] = True
    elif tyyppi in ("pikakierros", "artisti"):
        vk = t.get("vuosikymmenet") or []
        if len(vk) >= 2:
            m["D1"], m["D2"] = lta(vk[0]), lle(vk[-1])
        if len(vk) == 1:
            m["D"] = luvun(vk[0])
    elif tyyppi == "kumpi":
        erot = t.get("erot") or []
        if erot:
            m["E"], m["N"] = vuotta(min(erot)), len(erot)
            if min(erot) <= 3:
                m["Etiukka"] = vuotta(min(erot))
            if max(erot) != min(erot):
                m["Emin"], m["Emax"] = min(erot), max(erot)
    elif tyyppi == "unohdettu":
        if t.get("vuosikymmen"):
            m["V"] = luvun(t["vuosikymmen"])
        if t.get("numero"):
            m["NRO"] = t["numero"]
        if t.get("ika"):
            m["IKA"] = t["ika"]
    elif tyyppi == "vaikein":
        p = prosentti(t.get("tunnisti", 0), t.get("n", 0))
        if p:
            m["P"], m["p"] = p, p[0].lower() + p[1:]
    elif tyyppi == "levyjahti":
        if t.get("vastanneita"):
            m["N"] = t["vastanneita"]
        if t.get("harvinainen_n"):
            m["R"] = t["harvinainen_n"]
            m["Rsana"] = "vain yksi pelaaja" if t["harvinainen_n"] == 1 else f"vain {t['harvinainen_n']} pelaajaa"
    elif tyyppi == "levyjahti-teaser":
        m[f"osa{t.get('osa', 1)}"] = True
    return m


# Jokaisessa avauksessa on yksi emoji; kommenttipyynnöissä enintään yksi.
AVAUKSET = {
    "aamu": [
        "{P} tunnisti viimeisen biisin 0,1 sekunnista 👀",
        "Eilisen biisit 0,1 sekunnin pätkistä 🎧",
        "Viimeistä ei tunnistanut kukaan 0,1 sekunnista 😮",   # vain kun kukaan
        "Kolme eilistä biisiä, alkaen sekunnin kymmenyksestä ⏱️",
        "Viimeinen oli kova pala: {p} tunnisti sen heti 😅",
        "Eilisen HittiSpotin biisit, pystytkö parempaan? 🎶",
        "Viimeinen biisi on vaikeimmasta päästä 🔥",   # vain kun taso >= 3
        "0,1 s, 0,5 s vai 2 s? Missä kohtaa tunnistit? 🤔",
        "Testaa korvasi eilisen biiseillä 🎧",
    ],
    "pikakierros": [
        "Neljä biisiä, kaksi sekuntia per biisi ⚡",
        "Pikakierros: montako tunnistat neljästä? 🎯",
        "Biisejä {D1} {D2}, pysytkö mukana? ⏱️",
        "Neljäs jää sinulle arvattavaksi 👀",
        "Helposta vaikeaan neljässä biisissä 🔥",
        "Nopeat korvat tarvitaan tähän ⚡",
        "Neljä pätkää, ei aikaa miettiä 🎧",
        "Saatko kaikki neljä? 😅",
        "Pikakierros alkaa, valmiina? 🎶",
    ],
    "kumpi": [
        "Vuosieroa vain {Etiukka} 👀",
        "Kumpi biisi on vanhempi? {N} paria 🤔",
        "Pienimmillään eroa on {E}, tiukkaa! 😅",
        "Kumpi julkaistiin ensin? Luota vaistoosi 🎧",
        "Ykkönen vai kakkonen? ⏳",
        "Aikakone päälle: kumpi on vanhempi? 🕰️",
        "Vuosieroa {Emin}–{Emax} vuotta, kuinka hyvin tunnet listat? 📅",
        "Tiedätkö, kumpi tuli ensin? {N} kierrosta 🎶",
        "Musiikkihistorian pikatesti ⏱️",
    ],
    "artisti": [
        "Kolme biisiä, sama artisti 🎤",
        "Monennestako biisistä tunnistat artistin? 👀",
        "Yksi artisti, kolme biisiä, vaikein ensin 🔥",
        "Biisejä {D1} {D2}, kuka artisti? 🤔",
        "Tunnistatko artistin jo ensimmäisestä biisistä? 🎧",
        "Artistivisa: kenen biisejä nämä ovat? 🎤",
        "Kolme vihjettä, yksi artisti 🕵️",
        "Riittääkö yksi biisi vai tarvitsetko kaikki kolme? 😅",
        "Arvaa artisti mahdollisimman aikaisin ⏱️",
    ],
    "unohdettu": [
        "{V} hitti, muistatko? 📼",
        "Unohdettu hitti #{NRO} 👀",
        "Kaivettu esiin {V} kätköistä 📼",
        "Täyttää tänä vuonna {IKA} vuotta 🎂",
        "Muistatko vielä tämän {V} biisin? 🎶",
        "Nostalgiaa luvassa: {V} hitti 📻",
        "Kuinka nopeasti tämä palaa mieleen? 🤔",
        "Unohdettu, mutta ei kadonnut 📼",
        "Tunnistatko tämän {V} kappaleen? 🎧",
    ],
    "vaikein": [
        "{P} tunnisti tämän kahdesta sekunnista 👀",
        "Viikon vaikein biisi, oletko parempi kuin muut? 🔥",
        "Kahdessa sekunnissa tämän tunnisti {p} pelaajista 😮",
        "Tämä oli viikon kovin pala 🧠",
        "Viikon vaikein: {p} tunnisti kahdessa sekunnissa 👀",
        "Tunnistatko sen, jonka moni ohitti? 🤔",
        "Viikon vaikein haaste on täällä 🔥",
        "Pelaajille viikon vaikein, entä sinulle? 🎧",
        "Kahden sekunnin haaste: {p} onnistui 😅",
    ],
    "joulupikakierros": [
        "Kuusi joulubiisiä, kaksi sekuntia per biisi 🎄",
        "Joulupikakierros: montako tunnistat kuudesta? 🎄",
        "Tunnistatko joulun klassikot pätkästä? 🎧",
        "Kuudes joulubiisi jää sinulle arvattavaksi 👀",
        "Kuusi joulubiisiä helposta vaikeaan 🔥",
        "Joulun pikakierros alkaa, valmiina? 🎶",
        "Montako joulubiisiä tunnistat heti? ⏱️",
        "Tutut joulubiisit, mutta tunnistatko pätkästä? 🤔",
        "Joulun soittolista pikakierroksena 🎄",
    ],
    "levyjahti": [
        "Keksi vastaus, jota kukaan muu ei keksi 💎",
        "Levyjahdin kysymys: {N} vastausta, yksi harvinaisuus 👀",
        "Tämän keksi {Rsana}, keksitkö sinä? 💎",
        "Mikä on sinun harvinaisin vastauksesi? 🤔",
        "Radiohitti vai Keräilykappale? 💿",
        "Yleisin vastaus on helppo, harvinainen ei 😅",
        "Levyjahti: mitä harvinaisempi vastaus, sitä parempi 🎯",
        "Viisi sekuntia aikaa, keksi jotain harvinaista ⏱️",
        "Kaivetaan levyhyllyn pohjalta 💿",
    ],
    "levyjahti-teaser": [
        "Uusi peli tulossa torstaina 💿",
        "HittiSpottiin tulee uusi peli 👀",
        "Levyjahti alkaa torstaina 🎯",
        "Radiohitistä Keräilykappaleeseen 💎",   # vain osa 2
        "Mitä harvinaisempi vastaus, sitä syvemmälle levyhyllyyn 💿",
        "Keksi vastaus, jota kukaan muu ei keksi 🤔",
        "Lämmittelykysymys ennen torstaita ⏱️",   # vain osa 3
        "Uusi peli musiikin tuntijoille 🎶",
        "Pian pelataan Levyjahtia 👀",
    ],
    "levyjahti-julkaisu": [
        "Uusi peli on täällä: Levyjahti 💿",
        "Levyjahti alkoi tänään 🎯",
        "Keksi vastaus, jota kukaan muu ei keksi 💎",
        "Seitsemän kysymystä joka päivä 👀",
        "Radiohitti vai Keräilykappale? 💎",
        "Uusi peli HittiSpotissa, pelaa heti 🎶",
        "Kuinka harvinaisen vastauksen keksit? 🤔",
        "Mitä harvinaisempi vastaus, sitä syvemmälle levyhyllyyn 💿",
        "Levyjahti on auki, oletko valmis? ⏱️",
    ],
}
# Päiväkohtainen avaus (tyyppi, KK-PP): käytetään, jos päivän data sopii siihen.
ERIKOISAVAUS = {
    ("vaikein", "12-25"): "Joulupäivän vaikein: {p} tunnisti tämän kahdesta sekunnista 🎄",
}
# Lauseet, jotka käyvät vain tietyssä tilanteessa (eivät pelkän muuttujan perusteella).
VAIN_KUN = {("aamu", 2): "kukaan", ("aamu", 6): "vaikea", ("levyjahti-teaser", 3): "osa2",
            ("levyjahti-teaser", 6): "osa3"}

KOMMENTIT = {
    "aamu": ["Montako tunnistit? Kerro kommenteissa!", "Monesko pätkä riitti? Kommentoi! 👇",
             "Montako sait? 👇", "Kirjoita tuloksesi kommentteihin!", "Missä kohtaa tunnistit? Kerro kommenteissa!",
             "Kerro kommenteissa!", "Montako meni oikein? 👇", "Haasta kaveri ja kerro tulos kommenteissa!"],
    "pikakierros": ["Montako neljästä? Kerro kommenteissa!", "Mikä oli neljäs? Kommentoi! 👇",
                    "Montako sait? 👇", "Kirjoita pisteesi kommentteihin!", "Kerro kommenteissa, montako meni oikein!",
                    "Kaikki neljä? Kerro kommenteissa!", "Montako tunnistit? 👇", "Haasta kaveri ja kerro tulos kommenteissa!"],
    "kumpi": ["Montako paria meni oikein? 👇", "Kerro tuloksesi kommenteissa!", "Montako sait? Kommentoi!",
              "Arvasitko kaikki? Kerro kommenteissa!", "Mikä pari oli vaikein? 👇", "Kerro kommenteissa!",
              "Montako oikein? 👇", "Haasta kaveri ja kerro tulos kommenteissa!"],
    "artisti": ["Monennestako biisistä tunnistit? Kommentoi!", "Montako biisiä tarvitsit? 👇",
                "Kerro kommenteissa, missä kohtaa tunnistit!", "Tunnistitko? Kerro kommenteissa!",
                "Ensimmäisestä vai viimeisestä? 👇", "Kerro kommenteissa!", "Monesko biisi riitti? 👇",
                "Haasta kaveri ja kerro tulos kommenteissa!"],
    "unohdettu": ["Muistitko? Kerro kommenteissa!", "Mitä tästä muistuu mieleen? 👇", "Tunnistitko? Kommentoi!",
                  "Kerro kommenteissa, muistitko heti!", "Muistatko, missä kuulit tämän? 👇", "Kerro kommenteissa!",
                  "Tunnistitko heti? 👇", "Kerro muistosi kommenteissa!"],
    "joulupikakierros": ["Montako kuudesta? Kerro kommenteissa!", "Mikä oli kuudes joulubiisi? Kommentoi! 👇",
                         "Montako sait? 👇", "Kirjoita pisteesi kommentteihin!", "Mikä on sinun joulubiisisi? 👇",
                         "Täydet kuusi? Kerro kommenteissa!", "Montako tunnistit? 👇",
                         "Haasta kaveri ja kerro tulos kommenteissa!"],
    "levyjahti": ["Kirjoita harvinaisin vastauksesi kommentteihin!", "Mitä sinä vastasit? 👇",
                  "Keksitkö jotain, mitä kukaan muu ei keksi? Kommentoi!", "Kerro vastauksesi kommenteissa!",
                  "Mikä olisi sinun Keräilykappaleesi? 👇", "Kirjoita vastauksesi kommentteihin!",
                  "Haasta kaveri ja kerro vastauksesi kommenteissa!", "Radiohitti vai Keräilykappale? Kommentoi! 👇"],
    "levyjahti-teaser": ["Kerro kommenteissa, mitä odotat!", "Mitä luulet? 👇", "Kirjoita vastauksesi kommentteihin!",
                         "Kerro kommenteissa!", "Pelaatko torstaina? 👇", "Kirjoita kommentteihin, jos olet mukana!",
                         "Haasta kaveri mukaan ja kerro kommenteissa!", "Kommentoi! 👇"],
    "levyjahti-julkaisu": ["Kirjoita harvinaisin vastauksesi kommentteihin!", "Mitä sinä vastaisit? 👇",
                           "Kerro tuloksesi kommenteissa!", "Montako Keräilykappaletta sait? Kommentoi!",
                           "Kerro kommenteissa, miltä peli tuntui!", "Haasta kaveri ja kerro tulos kommenteissa!",
                           "Mikä oli sinun harvinaisin vastauksesi? 👇", "Kerro kommenteissa!"],
    "vaikein": ["Tunnistitko sinä? Kerro kommenteissa!", "Kuinka nopeasti tunnistit? 👇", "Tunnistitko? Kommentoi!",
                "Kerro kommenteissa, oliko liian vaikea!", "Oliko tämä sinulle helppo? 👇", "Kerro kommenteissa!",
                "Tunnistitko kahdessa sekunnissa? 👇", "Haasta kaveri ja kerro tulos kommenteissa!"],
}


def _jarjestys(tyyppi, laji, n):
    """Kiinteä sekoitettu järjestys 0..n-1 tyypille."""
    return sorted(range(n), key=lambda i: hashlib.sha1(f"{laji}-{tyyppi}-{i}".encode()).hexdigest())


def _kelpaa(tyyppi, i, lause, m):
    ehto = VAIN_KUN.get((tyyppi, i))
    if ehto and not m.get(ehto):
        return False
    try:
        lause.format(**m)
        return True
    except KeyError:
        return False


def kuvateksti(tyyppi, julkaisupaiva, tiedot):
    """Valmis kuvateksti. julkaisupaiva: date tai VVVV-KK-PP."""
    if isinstance(julkaisupaiva, str):
        julkaisupaiva = date.fromisoformat(julkaisupaiva)
    idx = (julkaisupaiva - ALKU).days
    m = muuttujat(tyyppi, tiedot or {})
    lauseet = AVAUKSET[tyyppi]
    # Päivälle sopivat lauseet kiinteässä järjestyksessä; päivänumero kiertää
    # niitä, joten kun sopivia on vähintään 7, sama ei toistu viikon sisällä.
    sopivat = [i for i in _jarjestys(tyyppi, "avaus", len(lauseet)) if _kelpaa(tyyppi, i, lauseet[i], m)]
    avaus = lauseet[sopivat[idx % len(sopivat)]].format(**m)
    erikois = ERIKOISAVAUS.get((tyyppi, julkaisupaiva.strftime("%m-%d")))
    if erikois:
        try:
            avaus = erikois.format(**m)
        except KeyError:
            pass
    kommentit = KOMMENTIT[tyyppi]
    kommentti = kommentit[_jarjestys(tyyppi, "kommentti", len(kommentit))[idx % len(kommentit)]]
    kalenteri = KALENTERI.get((tiedot or {}).get("joulukalenteri")) if tyyppi == "joulupikakierros" else None
    return (f"{avaus} {kommentti}\n" + (f"{kalenteri}\n" if kalenteri else "") + PELAA.get(tyyppi, "Pelaa: hittispotti.fi") + "\n\n"
            + " ".join(PERUSTAGIT + [TYYPPITAGI[tyyppi]]))
