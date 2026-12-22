"""Keruu biisit-maailma: "Nimeä Queenin biisi" ja "Nimeä Metallican albumi"
ulkomaisille artisteille ja yhtyeille, jotka ovat suomalaisille tuttuja.

    python3 scripts/harvinainen/kerays/biisit_maailma.py katselut   (Wikimedia, hidas)
    python3 scripts/harvinainen/kerays/biisit_maailma.py haku       (iTunes, hidas)
    python3 scripts/harvinainen/kerays/biisit_maailma.py kirjoita   (vain välimuistista)

Vaiheet:
  ehdokkaat  Wikidatan ulkomaiset artistit (data/wd-ulkomaiset.json), joilla on
             levytyksiä; suomenkielisen Wikipedian artikkeli (SPARQL).
             Käsittelyjärjestys: sitelinks * min(1, levytykset/15), suomen-
             kielinen artikkeli painaa.
  katselut   Suomenkielisen artikkelin katselut 12 kk (Wikimedia REST, 1,5 s
             välein). Tämä on suomalaisen tunnettuuden mittari.
  haku       iTunes Search API, country=fi, noin 20 pyyntöä minuutissa:
             1. search entity=song attribute=artistTerm: biisit Suomen kaupan
                suosiojärjestyksessä, s = 1000/(sija+5)
             2. lookup id=<artistId> entity=song: artistin muut raidat
             3. lookup id=<artistId> entity=album: albumit
             4. search entity=album: albumien suosiojärjestys (vain jos >= 30)
             5. isoille artisteille albumien raidat (lookup collectionId)
  kirjoita   data/kerays/biisit-maailma.json. Käyttää vain välimuistia: haut,
             joita ei ole tehty, ohitetaan.

Kaikki haut menevät valimuisti/-hakemiston kautta (wd.hae), joten uusinta-ajo
ei hae uudestaan.
"""
import hashlib, json, math, os, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request
from collections import Counter, defaultdict

HAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HAR)
import wd  # noqa: E402
from itunes import nrm_otsikko  # noqa: E402

DATA = os.path.join(HAR, "data")
ULOS = os.path.join(DATA, "kerays", "biisit-maailma.json")
SUOMI = os.path.join(DATA, "kerays", "biisit-suomi.json")
ODOTA = 3                 # iTunes: noin 20 pyyntöä minuutissa
MIN_BIISIT = 30
MIN_ALBUMIT = 30
EHDOKKAITA = int(os.environ.get("EHDOKKAITA", "1000"))        # monta käydään iTunesissa
ALBUMIARTISTEJA = int(os.environ.get("ALBUMIARTISTEJA", "120"))  # monelleko raidat albumeittain
ALBUMEJA_ENINTAAN = 12    # albumia artistia kohden täydennyksessä
VAIN_VALIMUISTI = False   # kirjoita-vaihe: älä hae verkosta


def nrm(s):
    """Sama vertailumuoto kuin tarkista_kerays.py:ssä."""
    s = unicodedata.normalize("NFD", str(s).lower().replace("&", " ja "))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def vm_polku(url):
    return os.path.join(wd.VM, hashlib.sha1(url.encode()).hexdigest() + ".json")


class EiValimuistissa(Exception):
    pass


def itunes(url):
    if VAIN_VALIMUISTI and not os.path.exists(vm_polku(url)):
        raise EiValimuistissa(url)
    return wd.hae(url, odota=ODOTA)


def haku_url(termi, entity):
    return "https://itunes.apple.com/search?" + urllib.parse.urlencode(
        {"term": termi, "entity": entity, "country": "fi", "limit": 200, "attribute": "artistTerm"})


# ---------------------------------------------------------------- ehdokkaat

# Wikidatan nimi -> nimi iTunesissa (kun eroaa muutenkin kuin kirjainkoossa
# tai välimerkeissä).
ITUNES_NIMI = {
    "Abba": "ABBA", "Pink": "P!nk", "Tupac Shakur": "2Pac", "Jay Z": "JAY-Z",
    "Bob Marley": "Bob Marley & The Wailers", "Sean Combs": "Diddy",
    "Wham": "Wham!", "Lisa Manobal": "LISA", "Jennie Kim": "JENNIE",
    "Simon ja Garfunkel": "Simon & Garfunkel", "The Notorious B.I.G.": "The Notorious B.I.G.",
    "Prodigy": "The Prodigy", "Ozzy": "Ozzy Osbourne",
}
# Näyttönimi kysymyksessä (muuten Wikidatan nimi).
NAYTTONIMI = {"Abba": "ABBA", "Tupac Shakur": "2Pac", "Jay Z": "Jay-Z", "Guns N’ Roses": "Guns N' Roses",
              "Girls’ Generation": "Girls' Generation", "Sinéad O’Connor": "Sinéad O'Connor",
              "Lisa Manobal": "Lisa", "Jennie Kim": "Jennie", "Kiss": "Kiss"}
# Wikidatasta puuttuvat (tai toisella nimellä olevat) suomalaisille tutut.
LISAA = ["Fugees", "Carola", "James Arthur", "Teddy Swims", "Dermot Kennedy"]
# Ei ensisijaisesti muusikoita (näyttelijöitä, koomikoita, klassisia säveltäjiä,
# elokuvasäveltäjiä) tai Wikidatan kohde ei ole se, jonka iTunes löytää.
POIS = {
    "Marilyn Monroe", "Robin Williams", "Johnny Depp", "Meryl Streep", "Brigitte Bardot",
    "Corbin Bleu", "Hebe Camargo", "Scarlett Johansson", "Amitabh Bachchan", "John Travolta",
    "Christopher Lee", "Paris Hilton", "Eddie Murphy", "Bruce Willis", "Zendaya",
    "Pierce Brosnan", "Clint Eastwood", "Zac Efron", "Adam Sandler", "David Lynch",
    "Tom Hanks", "Keanu Reeves", "Nicole Kidman", "Vanessa Hudgens", "Amanda Seyfried",
    "Bill Cosby", "Idris Elba", "Shaquille O’Neal", "John Goodman", "Joséphine Baker",
    "Hugh Jackman", "Viggo Mortensen", "Kristen Bell", "Anne Hathaway", "Jamie Foxx",
    "Audrey Hepburn", "Seth MacFarlane", "William Shatner", "Gwyneth Paltrow",
    "Leonard Nimoy", "Ryan Gosling", "Bella Thorne", "Alain Delon", "Miranda Cosgrove",
    "Tim Curry", "Peter Sellers", "Michelle Pfeiffer", "Victoria Justice", "Dan Castellaneta",
    "Lindsay Lohan", "Julie Andrews", "Judy Garland", "Fred Astaire", "Will Smith",
    "Johann Sebastian Bach", "Wolfgang Amadeus Mozart", "Ludwig van Beethoven",
    "Frédéric Chopin", "Pjotr Tšaikovski", "Antonio Vivaldi", "Hans Zimmer", "John Williams",
    "Ennio Morricone", "Luciano Pavarotti", "Plácido Domingo", "Freddie Mercury",
    "Marlene Dietrich", "Jim Carrey", "Jack Black", "Mel Brooks", "Steve Martin", "Danny Kaye",
    "Gene Kelly", "Mickey Rooney", "Frank Oz", "Jim Henson", "Kevin Bacon", "Bruce Lee",
    "Mr. T", "Hulk Hogan", "John Cena", "Dwayne Johnson", "Arnold Schwarzenegger",
    "Kim Kardashian", "Donald Trump", "Barack Obama", "Pope Francis", "Paavi Franciscus",
    "Charlie Chaplin", "Orson Welles", "Rowan Atkinson", "Jerry Lewis", "Sacha Baron Cohen",
    "Ricky Gervais", "Lin-Manuel Miranda", "Andrew Lloyd Webber", "Vangelis", "Mike Oldfield",
}


def ehdokkaat():
    d = json.load(open(os.path.join(DATA, "wd-ulkomaiset.json")))
    d = [r for r in d if r["s"] * min(1, r["w"] / 15) >= 12 and r["w"] >= 3 and r["n"] not in POIS]
    d.sort(key=lambda r: -r["s"] * min(1, r["w"] / 15))
    fi = {}
    for i in range(0, len(d), 300):
        arvot = " ".join("wd:" + r["q"] for r in d[i:i + 300])
        for x in wd.sparql("SELECT ?item ?fi WHERE { VALUES ?item {%s} ?a schema:about ?item; "
                           "schema:isPartOf <https://fi.wikipedia.org/>; schema:name ?fi }" % arvot):
            fi[x["item"].rsplit("/", 1)[1]] = x["fi"]
    for r in d:
        r["fi"] = fi.get(r["q"])
    d.sort(key=lambda r: -r["s"] * min(1, r["w"] / 15) * (1 if r["fi"] else 0.35))
    nimet = {nrm(x) for r in d for x in [r["n"]] + r["a"]}
    for i, n in enumerate(LISAA):
        if nrm(n) not in nimet:
            d.insert(100 + 20 * i, {"q": "", "n": n, "a": [], "s": 40, "w": 30, "fi": None, "t": "?", "m": []})
    return d


# ---------------------------------------------------------------- katselut

def katselu_url(artikkeli):
    a = urllib.parse.quote(artikkeli.replace(" ", "_"), safe="")
    return ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/fi.wikipedia/all-access/user/"
            f"{a}/monthly/2025120100/2026113000")


def katselut(artikkeli, hae=True):
    """fi.wikipedian katselut 12 kk; None jos ei haettu. Sama välimuisti kuin wd.katselut."""
    u = katselu_url(artikkeli)
    p = vm_polku(u)
    if os.path.exists(p):
        return sum(i["views"] for i in json.load(open(p)).get("items", []))
    if not hae:
        return None
    for y in range(8):
        try:
            req = urllib.request.Request(u, headers={"User-Agent": wd.UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                d = json.load(r)
            break
        except urllib.error.HTTPError as e:
            if e.code == 404:
                d = {"items": []}
                break
            time.sleep(10 * (y + 1))
        except Exception:
            time.sleep(10)
    else:
        return None
    json.dump(d, open(p, "w"))
    time.sleep(1.5)
    return sum(i["views"] for i in d.get("items", []))


# ---------------------------------------------------------------- biisit

SEP = re.compile(r"^\s*(,|&|\+|/|feat\b|feat\.|ft\.|ft\b|featuring\b|with\b|vs\.?|x\b|and\b|y\b|und\b|et\b|e\b|med\b|og\b|duet\b)", re.I)


def osuu(artisti, nimet, paa):
    """2 = artistin oma rivi, 1 = artisti ensin ja perässä '&', 'feat' tms., 0 = ei."""
    a = nrm(artisti)
    if a in nimet:
        return 2
    for n in paa:
        if not a.startswith(n + " "):
            continue
        for i in range(len(artisti) + 1):
            if nrm(artisti[:i]) == n and (i == len(artisti) or not artisti[i].isalnum()):
                if SEP.match(artisti[i:]):
                    return 1
                break
    return 0


SIIVOA_SULUT = re.compile(
    r"\s*[\(\[][^)\]]*(session|b-side|b side|revisited|outtake|rehearsal|alternat|\balt\b|rough|early|take \d|"
    r"\btake\b|mixed|re-?record|anniversary|deluxe|original|soundtrack|motion picture|score|sped up|slowed|"
    r"unplugged|reimagin|rework|karaoke|cappella|\bdub\b|extended|clean|explicit|bbc|peel|recorded|"
    r"\btv\b|film|movie|\b(19|20)\d\d\b|with |w/|duet|orchestra|symphon|piano|strings|stripped|"
    r"intro\b|edição|versión|vers\.|ao vivo|en vivo|en directo|dal vivo|unreleased|vault|"
    r"spanish|english|french|german|italian|español|francais|deutsch|lyric|sing-along|instr)[^)\]]*[\)\]]", re.I)
SIIVOA_PERA = re.compile(
    r"\s+-\s+.*(session|recorded|remaster|live|version|edit|mix|single|demo|mono|stereo|acoustic|bonus|"
    r"instrumental|take|from|anniversary|soundtrack|original|bbc|unplugged|edição|versión|\b(19|20)\d\d\b).*$", re.I)
ROSKA = re.compile(
    r"\b(intro|outro|medley|megamix|mashup|skit|interlude|interview|haastattelu|commentary|spoken word|"
    r"reprise|announcement|dialogue|tuning|untitled|hidden track|bonus track|track \d+|karaoke|instrumental|"
    r"in the style of|tribute|backing track|ringtone|soundcheck|band introduction|introduction|speech|"
    r"message from|greetings from|thank you message|count ?in|applause|crowd|potpuri|potpourri|"
    r"interlude|prelude|segue|encore)\b", re.I)
OSA = re.compile(r"\b(part|pt|vol|no|chapter|act)\b\.?\s*[0-9ivx]+|\b[ivx]+\b|^\s*\d+\s*$", re.I)


def siivoa(t):
    t = nrm_otsikko(t)
    for _ in range(3):
        t2 = SIIVOA_PERA.sub("", SIIVOA_SULUT.sub("", t)).strip()
        if t2 == t:
            break
        t = t2
    return re.sub(r"\s+", " ", t).strip(" -")


def avain(t):
    """Kaksoiskappaleiden tunnistus: sulut pois, paitsi osanumero (Part 2)."""
    def sulku(m):
        return m.group(0) if OSA.search(m.group(0)) else ""
    a = re.sub(r"\s*[\(\[][^)\]]*[\)\]]", sulku, t)
    a = re.split(r"\s+-\s+", a)[0]
    return nrm(a) or nrm(t)


def roskaa(t, raaka):
    if ROSKA.search(t) or " / " in t or not nrm(t):
        return True
    if re.search(r"\b(remix|re-?mix|mixed|live)\s*$", t, re.I):
        return True
    return len(t) > 90


class Biisit:
    """Kerää biisit: sama avain = sama biisi, näyttöön lyhin siisti muoto."""

    def __init__(self):
        self.r = {}

    def lisaa(self, raaka, s, lahde):
        t = siivoa(raaka)
        if roskaa(t, raaka):
            return
        k = avain(t)
        if not k:
            return
        x = self.r.setdefault(k, {"muodot": Counter(), "s": 0.0, "kerrat": Counter(), "lahde": lahde})
        x["muodot"][t] += 1
        x["kerrat"][lahde] += 1
        # Muilla kuin haulla suosio kasvaa julkaisujen määrän mukaan (kokoelmat),
        # mutta jää haun pienintä suosiota (1000/204) pienemmäksi.
        if lahde == "lookup":
            s = min(4.5, s + 0.5 * (x["kerrat"][lahde] - 1))
        elif lahde == "albumi":
            s = min(3.0, s + 0.25 * (x["kerrat"][lahde] - 1))
        x["s"] = max(x["s"], s)

    def rivit(self):
        out = []
        for k, x in self.r.items():
            muodot = sorted(x["muodot"], key=lambda m: (-x["muodot"][m], len(m)))
            # Yleisin kirjoitusasu; sulullinen vain jos sulutonta ei ole.
            ilman = [m for m in muodot if "(" not in m and "[" not in m]
            n = ilman[0] if ilman else muodot[0]
            a = []
            ilm = re.sub(r"\s*[\(\[][^)\]]*[\)\]]", "", n).strip()
            if ilm and nrm(ilm) != nrm(n):
                a.append(ilm)
            ilm2 = re.sub(r",?\s*\b(pt|part)\b\.?\s*([0-9]+|[ivx]+)\s*$", "", ilm, flags=re.I).strip()
            if ilm2 and nrm(ilm2) not in {nrm(n)} | {nrm(z) for z in a}:
                a.append(ilm2)
            for m in muodot:
                if m != n and nrm(m) != nrm(n) and nrm(m) not in {nrm(z) for z in a} and len(a) < 3:
                    a.append(m)
            out.append({"n": n, "a": a, "s": round(x["s"], 3)})
        return out


def albumi_nimi(t):
    t = re.sub(r"\s+-\s+(EP|Single)$", "", t)
    t = re.sub(r"\s*[\(\[][^)\]]*(deluxe|edition|editie|remaster|expanded|anniversary|collector|version|bonus|"
               r"special|super|legacy|reissue|explicit|clean|\bmix\b|\d{4} mix|edit|\bdisc\b|\bcd\b|"
               r"standard|international|japan|us |uk |ver\.|vers|tour|platinum|gold edition|soundtrack)[^)\]]*[\)\]]", "", t, flags=re.I)
    return t.strip()


ALBUMI_ROSKA = re.compile(r"karaoke|in the style of|tribute to|interview|ringtone|backing track|"
                          r"music videos?|the videos|video collection|videos?\)", re.I)
KOKOELMA = re.compile(r"greatest|best of|\bhits\b|collection|essential|anthology|gold\b|platinum|"
                      r"\bvery best\b|ultimate|definitive|singles|playlist|icon\b|20th century|"
                      r"masters|story|retrospective|box set|\blive\b|concert|unplugged|sessions", re.I)


def artistin_tiedot(r):
    """Hakee yhden artistin biisit ja albumit. Palauttaa sanakirjan tai None."""
    nimi = ITUNES_NIMI.get(r["n"], r["n"])
    paa = [nrm(nimi)] + ([nrm(r["n"])] if nrm(r["n"]) != nrm(nimi) else [])
    nimet = set(paa) | {nrm(a) for a in r.get("a", []) if len(nrm(a)) >= 3}
    hakutermit = [nimi] + [a for a in r.get("a", []) if nrm(a) not in {nrm(nimi)} and len(nrm(a)) >= 3][:1]
    tulos = []
    for termi in hakutermit:
        tulos = itunes(haku_url(termi, "song")).get("results", [])
        if any(osuu(x.get("artistName", ""), nimet, paa) == 2 for x in tulos):
            break
    omat = [x for x in tulos if x.get("kind") == "song" and osuu(x.get("artistName", ""), nimet, paa)]
    idt = Counter(x["artistId"] for x in omat if osuu(x["artistName"], nimet, paa) == 2)
    if not idt:
        return None
    aid = idt.most_common(1)[0][0]
    itunes_nimi = next(x["artistName"] for x in omat if x["artistId"] == aid)
    B = Biisit()
    sija = 0
    nahty = set()
    alb_pisteet = Counter()
    for x in omat:
        t = siivoa(x["trackName"])
        if roskaa(t, x["trackName"]):
            continue
        k = avain(t)
        if k not in nahty:
            nahty.add(k)
            sija += 1
        B.lisaa(x["trackName"], 1000 / (sija + 4), "haku")
        alb_pisteet[nrm(albumi_nimi(x.get("collectionName", "")))] += 1000 / (sija + 4)
    if len(nahty) < 8:
        return {"nimi": itunes_nimi, "aid": aid, "biisit": B, "albumit": {}, "vajaa": True}
    # Artistin kaikki raidat (järjestys ei ole suosio)
    for x in itunes(f"https://itunes.apple.com/lookup?id={aid}&entity=song&country=fi&limit=200").get("results", []):
        if x.get("wrapperType") == "track" and x.get("kind") == "song" and osuu(x.get("artistName", ""), nimet, paa):
            B.lisaa(x["trackName"], 2.5, "lookup")
    # Albumit
    al = {}
    def lisaa_albumi(x, s):
        if x.get("wrapperType") != "collection" or not osuu(x.get("artistName", ""), nimet, paa):
            return
        raaka = x.get("collectionName", "")
        if raaka.endswith(" - Single") or ALBUMI_ROSKA.search(raaka):
            return
        ep = raaka.endswith(" - EP")
        if not ep and (x.get("trackCount") or 0) < 4:
            return
        n = albumi_nimi(raaka)
        k = nrm(n)
        if not k:
            return
        y = al.setdefault(k, {"muodot": Counter(), "s": 0.0, "ep": ep, "idt": [], "raidat": 0})
        y["muodot"][n] += 1
        y["s"] = max(y["s"], s * (0.3 if ep else 1))
        y["ep"] = y["ep"] and ep
        y["idt"].append((x.get("trackCount") or 0, x["collectionId"], raaka))
    for x in itunes(f"https://itunes.apple.com/lookup?id={aid}&entity=album&country=fi&limit=200").get("results", []):
        lisaa_albumi(x, 1.0 + min(3, alb_pisteet.get(nrm(albumi_nimi(x.get("collectionName", ""))), 0) / 50))
    if len(al) >= MIN_ALBUMIT - 5:
        sija = 0
        nahty_a = set()
        for x in itunes(haku_url(nimi, "album")).get("results", []):
            if x.get("wrapperType") != "collection" or not osuu(x.get("artistName", ""), nimet, paa):
                continue
            k = nrm(albumi_nimi(x.get("collectionName", "")))
            if k not in nahty_a:
                nahty_a.add(k)
                sija += 1
            lisaa_albumi(x, 1000 / (sija + 4))
    return {"nimi": itunes_nimi, "aid": aid, "biisit": B, "albumit": al, "nimet": nimet, "paa": paa}


def albumiraidat(tiedot, enintaan=ALBUMEJA_ENINTAAN):
    """Täydentää biisejä albumien raidoilla. Studioalbumit ensin, laajin painos."""
    al = tiedot["albumit"]
    valinta = []
    for k, y in al.items():
        if y["ep"]:
            continue
        laajin = max(y["idt"])
        nimi = laajin[2]
        valinta.append((bool(KOKOELMA.search(nimi)), -y["s"], laajin[1]))
    valinta.sort()
    B = tiedot["biisit"]
    for kok, _, cid in valinta[:enintaan]:
        try:
            d = itunes(f"https://itunes.apple.com/lookup?id={cid}&entity=song&country=fi")
        except EiValimuistissa:
            continue
        for x in d.get("results", []):
            if x.get("wrapperType") == "track" and osuu(x.get("artistName", ""), tiedot["nimet"], tiedot["paa"]):
                B.lisaa(x["trackName"], 1.5, "albumi")


# ---------------------------------------------------------------- kysymykset

VOKAALI = "aeiouyåäöéèêëáàâíìîïóòôúùûüý"
RANSKA = {"Q142", "Q31", "Q39"}
# Käsin: genetiivi tai None (käytetään muotoa "Nimeä biisi, jonka esittää X").
GEN = {"ABBA": "ABBAn", "KISS": "KISSin", "Kiss": "Kissin", "TWICE": "TWICEn", "BLACKPINK": "BLACKPINKin",
       "Blackpink": "Blackpinkin", "Twice": "Twicen", "P!nk": "P!nkin", "Wham!": None, "INXS": "INXS:n",
       "Daft Punk": "Daft Punkin", "David Guetta": "David Guettan", "Indochine": "Indochinen",
       "Zaz": "Zazin", "Stromae": "Stromaen", "Édith Piaf": "Édith Piafin", "Charles Aznavour": "Charles Aznavourin",
       "Jacques Brel": "Jacques Brelin", "Johnny Hallyday": "Johnny Hallydayn", "Céline Dion": "Céline Dionin",
       "Jean-Michel Jarre": "Jean-Michel Jarren", "Air": "Airin", "Justice": "Justicen",
       "Usher": "Usherin", "Sade": "Saden", "Moby": "Mobyn", "Snap!": None, "Boney M.": "Boney M:n",
       "Bob Marley": "Bob Marleyn", "Barry Manilow": None, "Lil Wayne": "Lil Waynen",
       "Mylène Farmer": "Mylène Farmerin", "Serge Gainsbourg": None, "Yves Montand": None,
       "Maurice Chevalier": "Maurice Chevalier'n", "Joe Dassin": "Joe Dassinin", "Alizée": "Alizéen",
       "Christophe Maé": "Christophe Maén", "Louane": "Louanen", "Kendji Girac": "Kendji Giracin",
       "Vanessa Paradis": None, "France Gall": "France Gallin", "Dalida": "Dalidan", "Garou": "Garoun",
       "Renaud": None, "Patricia Kaas": "Patricia Kaasin", "Lara Fabian": "Lara Fabianin",
       "Jay-Z": "Jay-Z:n", "Dr. Dre": "Dr. Dren", "R.E.M.": "R.E.M.:n", "U2": "U2:n", "UB40": "UB40:n",
       "AC/DC": "AC/DC:n", "Blink-182": "Blink-182:n", "Maroon 5": "Maroon 5:n", "Sum 41": "Sum 41:n",
       "Matchbox Twenty": "Matchbox Twentyn", "B.B. King": "B.B. Kingin", "B. B. King": "B. B. Kingin",
       "Michael Bublé": "Michael Bublén", "Beyoncé": "Beyoncén", "Rosé": "Rosén", "Måneskin": "Måneskinin",
       "ZZ Top": "ZZ Topin", "MGMT": "MGMT:n", "HIM": "HIMin", "BTS": "BTS:n", "IU": "IU:n", "EXO": "EXO:n",
       "Eagles": "Eaglesin", "The Who": "The Whon", "Muse": "Musen", "Lorde": "Lorden", "Drake": "Draken",
       "Prince": "Princen", "Sting": "Stingin", "Adele": "Adelen", "Coldplay": "Coldplayn",
       "Shakira": "Shakiran", "Toto": "Toton", "Queen": "Queenin", "Metallica": "Metallican",
       "The Beatles": "The Beatlesin", "Madonna": "Madonnan", "Eminem": "Eminemin",
}


def genetiivi(nimi, maat=()):
    if nimi in GEN:
        return GEN[nimi]
    if re.search(r"\d$", nimi) or re.search(r"(^|[\s\-\.])[A-Z]\.?$", nimi):
        return nimi + ":n"
    sanat = re.sub(r"[^A-Za-zÀ-ÿ]", "", nimi)
    if sanat and sanat.isupper() and len(sanat) <= 5:
        return nimi + ":n"
    if not re.search(r"[A-Za-zÀ-ÿ]$", nimi):
        return None
    vika = nimi[-1].lower()
    if vika in VOKAALI:
        return nimi + "n"
    if set(maat) & RANSKA:
        return None
    if vika in "wx" or nimi.endswith("gh"):
        return None
    if not re.fullmatch(r"[A-Za-zÀ-ÿ0-9'’ .,&!\-/]+", nimi):
        return None
    return nimi + "in"


def tunniste(nimi):
    return re.sub(r"-+", "-", nrm(nimi).replace(" ", "-")).strip("-")


def tunnettuus(r, kat):
    """Suomalainen tunnettuus: fi.wikipedian katselut, sitelinks ja levytysmäärä."""
    musiikki = min(1, r["w"] / 15)
    k = kat if kat is not None else 0
    return math.sqrt(k + 300) * (r["s"] ** 0.5) * musiikki


def kasittele(E, hae_albumiraidat=True):
    """Käy ehdokkaat läpi järjestyksessä. Palauttaa [(r, tiedot)]."""
    tulokset = []
    nahty = set()
    for i, r in enumerate(E[:EHDOKKAITA]):
        k = nrm(ITUNES_NIMI.get(r["n"], r["n"]))
        if k in nahty:
            continue
        nahty.add(k)
        try:
            t = artistin_tiedot(r)
        except EiValimuistissa:
            continue
        except SystemExit as e:
            print("VIRHE", r["n"], e, flush=True)
            continue
        if not t:
            continue
        tulokset.append((r, t))
        if not VAIN_VALIMUISTI and i % 10 == 0:
            print(i, r["n"], "->", t["nimi"], len(t["biisit"].r), "biisiä", len(t["albumit"]), "albumia", flush=True)
    return tulokset


def valitse_albumiartistit(tulokset, kat):
    ok = [(r, t) for r, t in tulokset if len(t["biisit"].r) >= MIN_BIISIT and not t.get("vajaa")]
    ok.sort(key=lambda x: -tunnettuus(x[0], kat.get(x[0]["n"])))
    return ok[:ALBUMIARTISTEJA]


def kirjoita(tulokset, kat):
    suomi = set()
    if os.path.exists(SUOMI):
        sd = json.load(open(SUOMI))
        for lid, rivit in sd.get("listat", {}).items():
            suomi.add(re.sub(r"^(biisit|albumit)-", "", lid))
    listat, kysymykset, tilasto = {}, [], []
    tulokset = sorted(tulokset, key=lambda x: -tunnettuus(x[0], kat.get(x[0]["n"])))
    kaytetyt_id = set()
    for r, t in tulokset:
        rivit = t["biisit"].rivit()
        if len(rivit) < MIN_BIISIT or t.get("vajaa"):
            continue
        naytto = NAYTTONIMI.get(r["n"], r["n"])
        if nrm(naytto) != nrm(t["nimi"]) and r["n"] not in NAYTTONIMI and r["n"] not in ITUNES_NIMI:
            naytto = t["nimi"]
        slug = tunniste(naytto)[:29].strip("-")
        if slug in suomi or not slug or slug in kaytetyt_id:
            continue
        kaytetyt_id.add(slug)
        gen = genetiivi(naytto, r.get("m", []))
        rivit.sort(key=lambda x: -x["s"])
        lid = f"bm-{slug}"
        listat[lid] = rivit
        kysymykset.append({"id": lid, "k": f"Nimeä {gen} biisi" if gen else f"Nimeä biisi, jonka esittää {naytto}",
                           "l": lid, "p": "biisit"})
        al = []
        for k, y in t["albumit"].items():
            muodot = sorted(y["muodot"], key=lambda m: (-y["muodot"][m], len(m)))
            n = muodot[0]
            a = []
            ilm = re.sub(r"\s*[\(\[][^)\]]*[\)\]]", "", n).strip()
            if ilm and nrm(ilm) != nrm(n):
                a.append(ilm)
            al.append({"n": n, "a": a, "s": round(y["s"], 3)})
        al.sort(key=lambda x: -x["s"])
        tilasto.append((naytto, len(rivit), len(al)))
        if len(al) >= MIN_ALBUMIT:
            lid2 = f"bm-albumit-{slug}"
            listat[lid2] = al
            kysymykset.append({"id": lid2, "k": f"Nimeä {gen} albumi" if gen else f"Nimeä albumi, jonka esittää {naytto}",
                               "l": lid2, "p": "biisit"})
    d = {"aihe": "biisit-maailma",
         "lahteet": ["Wikidata: ulkomaiset artistit ja yhtyeet (data/wd-ulkomaiset.json), sitelinks ja levytysmäärä",
                     "fi.wikipedia: artikkelien katselukerrat 12/2025-11/2026 (Wikimedia REST)",
                     "iTunes Search API, country=fi: search entity=song/album (Suomen kaupan suosiojärjestys), "
                     "lookup entity=song/album ja albumien raidat"],
         "listat": listat, "kysymykset": kysymykset}
    os.makedirs(os.path.dirname(ULOS), exist_ok=True)
    tmp = ULOS + ".tmp"
    json.dump(d, open(tmp, "w"), ensure_ascii=False, indent=0)
    os.replace(tmp, ULOS)
    return tilasto


def kaikki_katselut(E, hae=False):
    return {r["n"]: katselut(r["fi"], hae=hae) for r in E if r.get("fi")}


if __name__ == "__main__":
    vaihe = sys.argv[1] if len(sys.argv) > 1 else "kirjoita"
    E = ehdokkaat()
    if vaihe == "ehdokkaat":
        for i, r in enumerate(E[:1500]):
            print(i, r["n"], r["s"], r["w"], r.get("fi"), sep="\t")
    elif vaihe == "katselut":
        for i, r in enumerate(E[:2500]):
            if r.get("fi"):
                katselut(r["fi"])
            if i % 100 == 0:
                print("katselut", i, flush=True)
    elif vaihe == "haku":
        # 1. kaikille ehdokkaille biisit ja albumit, välillä tallennus
        tulokset = []
        nahty = set()
        for i, r in enumerate(E[:EHDOKKAITA]):
            k = nrm(ITUNES_NIMI.get(r["n"], r["n"]))
            if k in nahty:
                continue
            nahty.add(k)
            try:
                t = artistin_tiedot(r)
            except SystemExit as e:
                print("VIRHE", r["n"], e, flush=True)
                continue
            if t:
                tulokset.append((r, t))
                print(i, r["n"], "->", t["nimi"], len(t["biisit"].r), "biisiä", len(t["albumit"]), "albumia", flush=True)
            else:
                print(i, r["n"], "-> ei löydy", flush=True)
            if i % 25 == 0:
                kirjoita(tulokset, kaikki_katselut(E))
        kirjoita(tulokset, kaikki_katselut(E))
        # 2. isoille artisteille albumien raidat
        kat = kaikki_katselut(E)
        for j, (r, t) in enumerate(valitse_albumiartistit(tulokset, kat)):
            ennen = len(t["biisit"].r)
            albumiraidat(t)
            print("albumit", j, r["n"], ennen, "->", len(t["biisit"].r), flush=True)
            if j % 5 == 0:
                kirjoita(tulokset, kat)
        kirjoita(tulokset, kat)
    elif vaihe == "kirjoita":
        VAIN_VALIMUISTI = True
        kat = kaikki_katselut(E)
        tulokset = kasittele(E)
        for r, t in valitse_albumiartistit(tulokset, kat):
            try:
                albumiraidat(t)
            except EiValimuistissa:
                pass
        tilasto = kirjoita(tulokset, kat)
        print(len(tilasto), "artistia, joilla >= 30 biisiä;", sum(1 for x in tilasto if x[2] >= MIN_ALBUMIT), "albumilistaa")
