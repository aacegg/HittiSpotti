"""Harvinaisin: "Nimeä X:n biisi" / "Nimeä X:n albumi" suomalaisille artisteille.

    python3 scripts/harvinainen/kerays/biisit_suomi.py [enintään_artisteja] [--ehdokkaat]

Artistit: HittiSpotin katalogi (katalogi.json) + Wikidatan suomalaiset
(data/wd-suomalaiset.json), järjestettynä tunnettuuden mukaan.
Biisit: iTunes Search API (country=fi, attribute=artistTerm), hakujärjestys = suosio.
Täydennys: artistin albumit (lookup entity=album) ja niiden raidat
(lookup usealla collectionId:llä kerralla, entity=song).
Kaikki haut kulkevat wd.hae-välimuistin kautta, joten uusinta-ajo on nopea.
Tulos tallennetaan väliajoin: data/kerays/biisit-suomi.json.
"""
import json, os, re, sys, time, unicodedata, urllib.parse, collections

HAKEMISTO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HAKEMISTO)
import wd  # noqa: E402

JUURI = os.path.dirname(os.path.dirname(HAKEMISTO))
ULOS = os.path.join(HAKEMISTO, "data", "kerays", "biisit-suomi.json")
ODOTA = 3  # noin 20 pyyntöä minuutissa


def nrm(s):
    s = unicodedata.normalize("NFD", str(s).lower().replace("&", " ja "))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


# ---------------------------------------------------------------- otsikot

AVAINSANAT = (r"live|remaster|versio|version|edit|mix|demo|mono|stereo|feat|ft\.|with |instrumental|acoustic|akustinen|"
              r"radio|single|bonus|kausi|from|taltioin|esittää|encore|unplugged|explicit|clean|extended|reprise|"
              r"alternate|take \d|karaoke|vain elämää|soundtrack|elokuva|recorded|nauhoitettu|konsert|keikka|"
              r"original|alkuperäi|digital|deluxe|anniversary|juhla|cover|sessio|session|vuoden \d|\d{4}|"
              r"tribute|pt\. ?\d|osa \d|part \d|osa [ivx]+|part [ivx]+|kitara|piano|orkester|orchestr|symphon|"
              r"sinfonia|sped up|slowed|nightcore|a cappella|accapella|unreleased|julkaisematon")
# Osat, jotka ovat eri kappaleen osia (pt. 2), jätetään nimeen: ne poistetaan listasta alta.
OSA = re.compile(r"\b(pt\. ?\d|osa \d|part \d|osa [ivx]+|part [ivx]+)\b", re.I)


def siivoa(t):
    """Raidan nimi ilman versiotietoja: "Tahroja paperilla (Live) - Remastered" -> "Tahroja paperilla"."""
    t = re.sub(r"^[\s.…*]+", "", t)

    def sulku(m):
        sis = m.group(0)
        if OSA.search(sis):
            return sis
        return "" if re.search(AVAINSANAT, sis, flags=re.I) else sis
    t = re.sub(r"\s*[\(\[][^)\]]*[\)\]]", sulku, t)
    t = re.sub(r"\s+[-–—]\s+[^-–—]*(" + AVAINSANAT + r").*$", "", t, flags=re.I)
    t = re.sub(r"\s+(feat\.?|ft\.|featuring)\s.*$", "", t, flags=re.I)
    t = re.sub(r"\s+(remix|live|demo|instrumental|akustinen|acoustic|remastered|radio edit)$", "", t, flags=re.I)
    t = re.sub(r"\s*[\(\[][^)\]]*$", "", t)  # katkennut sulku: "Housut roikkuu 2 [Toinen posk"
    t = re.sub(r"\s+", " ", t).strip(" -–—/")
    return t


ROSKA = re.compile(r"\b(intro|outro|medley|skit|haastattelu|interview|potpuri|potpourri|spiikki|välispiikki|interlude|"
                   r"jingle|soundcheck|yleisö|applodit|applause|kommentaari|commentary|hidden track|untitled|"
                   r"välisoitto|esittely|puheenvuoro|spoken word|liner notes|tervehdys|greeting)\b", re.I)
JOULU = re.compile(r"joulu|christmas|xmas|tonttu|santa claus|kulkuset|sylvian|tiernap|lumiukko|petteri punakuono|"
                   r"jingle bell|winter wonderland|silent night|heinillä härkien|let it snow|oi jouluyö|"
                   r"on hanget korkeat|maa on niin kaunis|varpunen jouluaamuna|hiljaa hiljaa joulun|"
                   r"tähdet,? tähdet|en etsi valtaa|arkihuolesi|ave maria|kun maass|joulun kellot|"
                   r"enkeli taivaan|happy xmas|last christmas|feliz navidad|pukki", re.I)


def kelpo(t):
    return bool(nrm(t)) and not ROSKA.search(t)


def aliakset(t):
    """Sulkeosa pois aliakseksi: "Vihreän joen rannalla (Kauan sitten)" -> "Vihreän joen rannalla"."""
    a = []
    ilman = re.sub(r"\s*[\(\[][^)\]]*[\)\]]", "", t).strip()
    if ilman and nrm(ilman) != nrm(t):
        a.append(ilman)
    m = re.match(r"^(.*?)\s*\(([^)]*)\)\s*$", t)
    if m and len(nrm(m.group(2))) > 3 and not re.search(AVAINSANAT, m.group(2), re.I):
        # "(Kauan sitten)" on usein kappaleen tunnetumpi toinen nimi
        a.append(m.group(2).strip())
    return a


def kirjainkoko(t):
    """Vähemmän isoja kirjaimia = luonnollisempi suomalainen kirjoitusasu ("Tahroja paperilla")."""
    return (sum(c.isupper() for c in t[1:]), t.isupper(), len(t))


# ---------------------------------------------------------------- artistin rivit

EROTIN = re.compile(r"^\s*(&|,|feat\b|feat\.|ft\.|ft\b|ja\b|and\b|x\b|with\b|vs\.?|\+|featuring\b|med\b|och\b)", re.I)


def oma_rivi(nimi, artisti):
    n, a = nimi.lower(), artisti.lower()
    if n == a:
        return "oma"
    if n.startswith(a) and EROTIN.match(nimi[len(artisti):]):
        return "yhteis"
    return None


def itunes_haku(term, entity="song"):
    u = "https://itunes.apple.com/search?" + urllib.parse.urlencode(
        {"term": term, "entity": entity, "country": "fi", "limit": 200, "attribute": "artistTerm"})
    return wd.hae(u, odota=ODOTA).get("results", [])


def lookup(ids, entity, limit=200):
    u = f"https://itunes.apple.com/lookup?id={ids}&entity={entity}&country=fi&limit={limit}"
    return wd.hae(u, odota=ODOTA).get("results", [])


LIVE = re.compile(r"\blive\b|elävänä|klubiotteella|konsert|keikalla|unplugged|in concert|tavastialla|"
                  r"nauhoitettu|taltiointi|kiertue|tour\b|\bmtv\b|lavalla|\d{1,2}\.\d{1,2}\.\s?\d{4}", re.I)
ALBUMIPOIS = re.compile(r"\s*[\(\[][^)\]]*(remaster|deluxe|edition|painos|expanded|bonus|special|anniversary|"
                        r"juhla|collector|version|versio|uusintapainos|reissue|explicit|clean)[^)\]]*[\)\]]", re.I)


def albuminimi(t):
    t = ALBUMIPOIS.sub("", t)
    t = re.sub(r"\s+-\s+(EP|Single)$", "", t)
    return t.strip()


def sinkku(c):
    nimi = c.get("collectionName", "")
    return bool(re.search(r"\s-\s(Single|EP)$", nimi)) or c.get("trackCount", 0) <= 3


SUOMEN_SANAT = re.compile(r"[äöÄÖ]|\b(ja|on|se|mä|sä|ei|en|oon|kun|mun|sun|tää|mitä|mua|sua|niin|vain|kaikki|minä|sinä|"
                          r"olen|ole|me|te|he|yö|päivä|rakkaus|sydän|kaunis|kesä|talvi|tyttö|poika|elämä)\b|"
                          r"\w(ssa|lla|sta|lle|ksi|ni|si|nen|mme|tte|kin|kaan|han)\b", re.I)
SUOMEN_LEVY = re.compile(r"\bOy\b|Finland|Suomi|Spinefarm|Poko|Love Records|Fazer|Ratas|Johanna|Rähinä|Sakara|Svart|"
                         r"Playground|Helmi|Monsp|Kaiku|Rocket Records|Ranka|Kuuma|Seal of Approval|Fullsteam|"
                         r"Gaea|Bluebird|Scandia|Finnlevy|Dynamo|Hi-Hat|Stupido|Bafe|Sound of Finland|Euros|Kompass|"
                         r"tuotanto|Musiikki|Levy|Inverse|Rytmi|Texicalli|Siboney|Ondine|Kaleva|Warner Music Nordic", re.I)


def kasittele(artisti, hakutermit, katalogibiisit, tarkista_suomi=False):
    """Palauttaa artistin tiedot tai None. hakutermit: nimet, joilla haetaan (ensimmäinen ensisijainen)."""
    paras = None
    for term in hakutermit:
        rivit = itunes_haku(term)
        # iTunesin nimi voi poiketa (Robin -> Robin Packalen): katsotaan kaikki termin muodot
        omat = [r for r in rivit if r.get("wrapperType") == "track" and oma_rivi(r.get("artistName", ""), term)]
        if paras is None or len(omat) > len(paras[1]):
            paras = (term, omat, rivit)
    term, omat, rivit = paras
    tasan = [r for r in omat if r["artistName"].lower() == term.lower()]
    if len(tasan) < 3:
        return None
    # Homonyymit pois: suosituin artistId
    aid = collections.Counter(r["artistId"] for r in tasan[:30]).most_common(1)[0][0]
    nimi_itunes = next(r["artistName"] for r in tasan if r["artistId"] == aid)
    hyv = [r for r in omat if (r["artistName"].lower() != term.lower()) or r["artistId"] == aid]
    lajit = collections.Counter(r.get("primaryGenreName") for r in tasan if r["artistId"] == aid)
    if lajit.most_common(1)[0][0] in ("Classical", "Opera", "Klassinen", "Klassiskt"):
        return {"hylatty": "klassinen"}

    biisit = collections.OrderedDict()  # avain -> {"muodot": [...], "s": float, "lahde": str}

    def lisaa(t, s, lahde):
        t0 = t
        t = siivoa(t)
        if not kelpo(t) or not kelpo(t0):
            return
        k = nrm(t)
        if k in biisit:
            b = biisit[k]
            b["muodot"].append(t)
            b["s"] = max(b["s"], s)
            return
        biisit[k] = {"muodot": [t], "s": s, "lahde": lahde}

    sija = 0
    nahty = set()
    for r in hyv:
        t = siivoa(r["trackName"])
        k = nrm(t)
        if k not in nahty:
            nahty.add(k)
            sija += 1
        s = 1000 / (sija + 4)
        if JOULU.search(r["trackName"]) or JOULU.search(r.get("collectionName", "")):
            s *= 0.25  # haku tehtiin joulukuussa: joulubiisit ovat nyt liian ylhäällä
        lisaa(r["trackName"], s, "haku")

    # Albumit
    albumit_raaka = [c for c in lookup(aid, "album") if c.get("wrapperType") == "collection"]
    if tarkista_suomi:
        # Yksisanainen nimi ilman katalogia: varmistetaan, ettei iTunesin artisti ole ulkomainen kaima
        otsikot = [r["trackName"] for r in hyv[:60]]
        fi_otsikot = sum(bool(SUOMEN_SANAT.search(t)) for t in otsikot) / max(1, len(otsikot))
        fi_levyt = sum(bool(SUOMEN_LEVY.search(c.get("copyright", ""))) for c in albumit_raaka) / max(1, len(albumit_raaka))
        if fi_otsikot < 0.2 and fi_levyt < 0.25:
            return {"hylatty": f"ei suomalainen? (otsikot {fi_otsikot:.2f}, levyt {fi_levyt:.2f})"}
    albumit = []
    for i, c in enumerate(albumit_raaka):
        c["_sija"] = i
        albumit.append(c)

    # Albumitäydennys: raidat usealla id:llä kerralla, enintään ~450 raitaa / pyyntö
    taydennettavat = [c for c in albumit if not LIVE.search(c.get("collectionName", ""))]
    erat, era, summa = [], [], 0
    for c in taydennettavat:
        tc = c.get("trackCount", 10) or 10
        if era and (summa + tc > 450 or len(era) >= 60):
            erat.append(era)
            era, summa = [], 0
        era.append(c)
        summa += tc
    if era:
        erat.append(era)
    for era in erat[:10]:
        ids = ",".join(str(c["collectionId"]) for c in era)
        sijat = {c["collectionId"]: c["_sija"] for c in era}
        for r in lookup(ids, "song", limit=500):
            if r.get("wrapperType") != "track":
                continue
            rooli = oma_rivi(r.get("artistName", ""), nimi_itunes)
            if not rooli or (rooli == "oma" and r.get("artistId") != aid):
                continue
            lisaa(r["trackName"], 100 / (sijat.get(r.get("collectionId"), 100) + 60), "albumi")

    # Katalogin biisit: varmasti tunnettuja; nostetaan
    if katalogibiisit and not any(nrm(siivoa(t)) in biisit for t, _ in katalogibiisit):
        return {"hylatty": "katalogin biisejä ei löydy (väärä artisti?)"}
    for t, tier in katalogibiisit:
        k = nrm(siivoa(t))
        bonus = 60 * (6 - tier)
        if k in biisit:
            biisit[k]["s"] += bonus
        elif kelpo(t):
            biisit[k] = {"muodot": [siivoa(t)], "s": bonus, "lahde": "katalogi"}

    lista = []
    for k, b in biisit.items():
        n = min(b["muodot"], key=kirjainkoko)
        a = []
        for m in [n] + b["muodot"]:
            for x in aliakset(m):
                if nrm(x) not in {nrm(n)} | {nrm(y) for y in a} and len(nrm(x)) >= 2:
                    a.append(x)
        rivi = {"n": n, "s": round(b["s"], 2)}
        if a:
            rivi["a"] = a
        lista.append(rivi)
    lista.sort(key=lambda r: -r["s"])
    # Samanniminen alias toisen rivin nimen kanssa: alias pois (rivit yhdistyisivät)
    nimet = {nrm(r["n"]) for r in lista}
    for r in lista:
        if "a" in r:
            r["a"] = [x for x in r["a"] if nrm(x) not in nimet]
            if not r["a"]:
                del r["a"]

    # Albumilista
    alb = collections.OrderedDict()
    for c in albumit:
        if sinkku(c):
            continue
        if not oma_rivi(c.get("artistName", ""), nimi_itunes):
            continue
        n = albuminimi(c["collectionName"])
        k = nrm(n)
        if not k:
            continue
        s = 1000 / (c["_sija"] + 5)
        if JOULU.search(n):
            s *= 0.3
        if k in alb:
            alb[k]["muodot"].append(n)
            alb[k]["s"] = max(alb[k]["s"], s)
        else:
            alb[k] = {"muodot": [n], "s": s}
    alblista = []
    for k, b in alb.items():
        n = min(b["muodot"], key=kirjainkoko)
        rivi = {"n": n, "s": round(b["s"], 2)}
        a = [x for x in aliakset(n) if nrm(x) not in alb]
        if a:
            rivi["a"] = a
        alblista.append(rivi)
    alblista.sort(key=lambda r: -r["s"])

    return {"nimi": nimi_itunes, "termi": term, "aid": aid, "biisit": lista, "albumit": alblista,
            "albumeita_raaka": len(albumit_raaka), "osumia_haussa": len(hyv)}


# ---------------------------------------------------------------- taivutus

# Käsin tarkistetut genetiivit. None = taivutus epävarma -> "Nimeä biisi, jonka esittää X".
GENETIIVI = {
    "Haloo Helsinki!": "Haloo Helsingin",
    "Apulanta": "Apulannan",
    "Olavi Virta": "Olavi Virran",
    "Rauli Badding Somerjoki": "Rauli Badding Somerjoen",
    "Kotiteollisuus": "Kotiteollisuuden",
    "Viikate": "Viikatteen",
    "Eläkeläiset": "Eläkeläisten",
    "Gasellit": "Gasellien",
    "Lapinlahden Linnut": "Lapinlahden Lintujen",
    "Matti ja Teppo": "Matin ja Tepon",
    "Absoluuttinen Nollapiste": "Absoluuttisen Nollapisteen",
    "Stratovarius": "Stratovariuksen",
    "Meiju Suvas": "Meiju Suvaksen",
    "Kuumaa": None,
    "Ares": None,
    "Piirpauke": None,
}

SUKUNIMI_I = {"järvi": "järven", "niemi": "niemen", "lahti": "lahden", "mäki": "mäen", "joki": "joen",
              "saari": "saaren", "koski": "kosken", "vuori": "vuoren", "kivi": "kiven", "lampi": "lammen",
              "nummi": "nummen", "suvi": "suven", "pohja": "pohjan", "sarvi": "sarven", "veri": "veren",
              "tähti": "tähden", "ovi": "oven", "meri": "meren", "talvi": "talven", "pilvi": "pilven",
              "uusi": "uuden", "käsi": "käden", "susi": "suden", "kuusi": "kuusen", "hiiri": "hiiren",
              "lehti": "lehden", "lumi": "lumen", "tuli": "tulen", "sieni": "sienen", "nimi": "nimen",
              "salmi": "salmen", "nurmi": "nurmen", "kaski": "kasken", "närhi": "närhen", "hirvi": "hirven",
              "lehto": "lehdon", "ranta": "rannan", "virta": "virran", "kangas": "kankaan", "rinne": "rinteen",
              "pelto": "pellon", "kotka": "kotkan", "lintu": "linnun", "luoto": "luodon", "kärki": "kärjen",
              "kulta": "kullan", "sota": "sodan", "lampi": "lammen", "aalto": "aallon", "kanto": "kannon"}
SUOMI = re.compile(r"^[a-zåäö-]+$")


def genetiivi(nimi):
    """Palauttaa (genetiivi tai None, varma). Epävarmat (False) korjataan GENETIIVI-taulussa tai
    kysymys tehdään muotoon "Nimeä biisi, jonka esittää X"."""
    for k, v in GENETIIVI.items():
        if k.lower() == nimi.lower():
            return v, v is not None
    if re.search(r"&| ja | and |[^\w\s.!'’-]|\.\.\.", nimi) and not re.search(r" and the ", nimi):
        return None, False  # parit ja yhdistelmät: "Pasin ja Anssin" -> käsin
    sanat = nimi.split(" ")
    vika = sanat[-1]
    alku = " ".join(sanat[:-1])
    alku = alku + " " if alku else ""
    if re.fullmatch(r"[A-ZÅÄÖ0-9.]{1,6}|[A-Za-z]*\d+", vika) and not re.fullmatch(r"[A-ZÅÄÖ][a-zåäö]+", vika):
        return nimi + ":n", True  # PMMP:n, HIM:n, Pikku G:n, Stam1na? (ei: päättyy kirjaimeen)
    if re.search(r"[^\w]$", vika):
        return None, False
    pieni = vika.lower()
    if pieni.endswith(("é", "è")):
        return nimi + "n", True  # Zen Cafén
    if re.search(r"[^a-zäöüéèå-]", pieni):
        return None, False  # The Dø
    vieras = bool(re.search(r"[bcfqwxzå]|th|sh|ph|ck|ch|ee|oo$|ea|ie$|y$|[^aeiouyäöns]$", pieni))
    if pieni.endswith("nen"):
        return alku + vika[:-3] + "sen", True
    for loppu, gen in SUKUNIMI_I.items():
        if pieni.endswith(loppu) and (len(pieni) > len(loppu) + 2 or (pieni == loppu and alku)):
            if pieni == loppu:
                gen = vika[0] + gen[1:]
            return alku + vika[: len(vika) - len(loppu)] + gen, True
    if re.search(r"[aeiouyäö]$", pieni):
        # vokaaliloppu: Koo -> Koon, Tapio -> Tapion. Astevaihtelu mahdollinen -> epävarma
        if not vieras and re.search(r"(kk|pp|tt|nt|nk|mp|lt|rt|lk|rk|lp|rp|[aeiouyäöhl][kpt])[aeiouyäö]$", pieni):
            return alku + vika + "n", False
        if pieni.endswith("e") and not vieras:
            return alku + vika + "n", False  # Viikate -> Viikatteen: tarkistettava
        return alku + vika + "n", True
    if not vieras and re.search(r"([aeiouyäö]t|[aeiouyäö]s|[aäeiu]n)$", pieni):
        # Suomen monikko (Gasellit), -us/-as/-is (Kiuas), -in/-än (Tehosekoitin, Sydän): käsin
        if not (pieni.endswith("n") and len(re.findall(r"[aeiouyäö]+", pieni)) <= 2):
            return None, False
    if re.search(r"[^aeiouyäö]$", pieni):
        if re.search(r"[^aeiou]us$", pieni) and len(pieni) > 5:
            return alku + vika[:-1] + "ksen", True  # Stratovarius -> Stratovariuksen
        return alku + vika + "in", True
    return None, False


def kysymysteksti(nimi, mita):
    gen, varma = genetiivi(nimi)
    if gen and varma:
        return f"Nimeä {gen} {mita}"
    return f"Nimeä {mita}, jonka esittää {nimi}" if mita == "biisi" else f"Nimeä albumi, jonka on julkaissut {nimi}"


# ---------------------------------------------------------------- ehdokkaat

OHITA = {
    # klassinen musiikki, säveltäjät, kapellimestarit, ei-muusikot
    "Jean Sibelius", "Kaija Saariaho", "Einojuhani Rautavaara", "Esa-Pekka Salonen", "Leif Segerstam",
    "Aino Ackté", "Magnus Lindberg", "Anna Falchi", "Matti Nykänen", "Linda Lampenius",
}


# Katalogin nimi -> iTunesin/Wikidatan nykyinen nimi
NIMIMUUTOS = {"Robin": "Robin Packalen"}


def ehdokkaat():
    kat = json.load(open(os.path.join(JUURI, "katalogi.json")))
    wdd = json.load(open(os.path.join(HAKEMISTO, "data", "wd-suomalaiset.json")))
    katbiisit = collections.defaultdict(list)
    katpisteet = collections.Counter()
    for x in kat:
        a = x["artist"]
        katbiisit[a.lower()].append((x["title"], x.get("tier", 5)))
        katpisteet[a] += 6 - x.get("tier", 5)
    e = {}  # avain (pieni nimi) -> tiedot
    alias = {}
    for x in wdd:
        if x["t"] == "henkilo":
            continue
        k = x["n"].lower()
        if k in e:
            e[k]["wd"] = max(e[k]["wd"], x["s"] + x["w"] / 2)
            continue
        e[k] = {"nimi": x["n"], "termit": [x["n"]], "wd": x["s"] + x["w"] / 2, "kat": 0, "katbiisit": [],
                "aliakset": [a for a in x.get("a", []) if not re.search(r"\(", a)], "tyyppi": x["t"]}
        for a in x.get("a", []):
            alias.setdefault(a.lower(), k)
    for a, p in katpisteet.items():
        if re.search(r"&|,| feat| x ", a):
            continue
        k = NIMIMUUTOS.get(a, a).lower()
        if k not in e and k in alias:
            k2 = alias[k]
            e[k2]["kat"] += p
            e[k2]["katbiisit"] += katbiisit[a.lower()]
            if a not in e[k2]["termit"]:
                e[k2]["termit"].append(a)
            continue
        if k in e and a not in e[k]["termit"]:
            e[k]["termit"].append(a)
        if k not in e:
            e[k] = {"nimi": a, "termit": [a], "wd": 0, "kat": 0, "katbiisit": [], "aliakset": [], "tyyppi": ""}
        e[k]["kat"] += p
        e[k]["katbiisit"] += katbiisit[a.lower()]
    for v in e.values():
        v["pisteet"] = v["kat"] * 1.5 + v["wd"]
    out = [v for v in e.values() if v["nimi"] not in OHITA and v["pisteet"] >= 3]
    out.sort(key=lambda v: -v["pisteet"])
    return out


# ---------------------------------------------------------------- koonti

def tunniste(nimi):
    t = nrm(nimi).replace(" ", "-")
    if len(t) > 32:
        t = t[:32].rsplit("-", 1)[0]
    return t


def kokoa(tulokset):
    listat, kysymykset = {}, []
    kaytetty = set()
    for r in tulokset:
        t = tunniste(r["nayttonimi"])
        if t in kaytetty:
            continue
        kaytetty.add(t)
        if len(r["biisit"]) >= 30:
            lid = "biisit-" + t
            listat[lid] = r["biisit"]
            kysymykset.append({"id": lid, "k": kysymysteksti(r["nayttonimi"], "biisi"), "l": lid, "p": "biisit"})
        # Kynnys lasketaan ilman päiväyksiä ja numeroita, ettei 20 keikkataltiointia ("Klubiotteella oulu
        # 4.2.2009") kelpuuta kysymystä.
        perusnimet = {re.sub(r"\d+|\b(live|vol|osa|part)\b.*$", "", nrm(x["n"])).strip() for x in r["albumit"]}
        if len(perusnimet) >= 30:
            lid = "albumit-" + t
            listat[lid] = r["albumit"]
            kysymykset.append({"id": lid, "k": kysymysteksti(r["nayttonimi"], "albumi"), "l": lid, "p": "biisit"})
    return {
        "aihe": "biisit-suomi",
        "lahteet": ["iTunes Search API (country=fi): artistin biisit hakujärjestyksessä",
                    "iTunes lookup: artistin albumit ja niiden raidat",
                    "HittiSpotin katalogi.json (artistit, tunnetuimmat biisit)",
                    "Wikidata (data/wd-suomalaiset.json): suomalaiset artistit ja yhtyeet"],
        "listat": listat,
        "kysymykset": kysymykset,
    }


def tallenna(tulokset):
    d = kokoa(tulokset)
    tmp = ULOS + ".tmp"
    json.dump(d, open(tmp, "w"), ensure_ascii=False, indent=0)
    os.replace(tmp, ULOS)
    return d


def main():
    enintaan = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 10 ** 6
    eh = ehdokkaat()
    if "--ehdokkaat" in sys.argv:
        for i, v in enumerate(eh[:enintaan]):
            print(i, v["nimi"], round(v["pisteet"], 1), v["termit"], v["tyyppi"])
        return
    os.makedirs(os.path.dirname(ULOS), exist_ok=True)
    tulokset, aidt = [], set()
    alku = time.time()
    for i, v in enumerate(eh[:enintaan]):
        yksisanainen = len(re.sub(r"^the ", "", v["nimi"].lower()).split()) == 1
        try:
            r = kasittele(v["nimi"], v["termit"], v["katbiisit"], tarkista_suomi=yksisanainen and not v["katbiisit"])
        except SystemExit as ex:
            print("VIRHE", v["nimi"], ex, flush=True)
            continue
        if not r:
            print(f"{i:4} {v['nimi']}: ei osumia", flush=True)
            continue
        if "hylatty" in r:
            print(f"{i:4} {v['nimi']}: hylätty: {r['hylatty']}", flush=True)
            continue
        if r["aid"] in aidt:
            print(f"{i:4} {v['nimi']}: sama artisti jo käsitelty", flush=True)
            continue
        aidt.add(r["aid"])
        # Näyttönimi: iTunesin nimi (Robin -> Robin Packalen), jos se vastaa jotain termiä
        r["nayttonimi"] = r["nimi"] if r["nimi"].lower() in [x.lower() for x in v["termit"]] else v["nimi"]
        tulokset.append(r)
        print(f"{i:4} {r['nayttonimi']}: {len(r['biisit'])} biisiä, {len(r['albumit'])} albumia "
              f"(haussa {r['osumia_haussa']}, albumeita {r['albumeita_raaka']}) "
              f"[{(time.time() - alku) / 60:.0f} min]", flush=True)
        if len(tulokset) % 5 == 0:
            tallenna(tulokset)
    d = tallenna(tulokset)
    print(f"valmis: {len(d['kysymykset'])} kysymystä, {len(d['listat'])} listaa")


if __name__ == "__main__":
    main()
