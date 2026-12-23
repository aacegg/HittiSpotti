"""Harvinaisin: "Nimeä X:n biisi" tutuille artisteille, joilta lista puuttui.

    python3 scripts/harvinainen/kerays/tutut.py itunes   iTunes-haut (enintään 15/min), kirjoittaa JSONin
    python3 scripts/harvinainen/kerays/tutut.py mb       MusicBrainz-levytykset välimuistiin (1/s)
    python3 scripts/harvinainen/kerays/tutut.py koonti   JSON uudestaan pelkästä välimuistista

Suosio = iTunesin Suomen kaupan hakujärjestys (+ HittiSpotin katalogin biisit).
Albumien raidat ja MusicBrainz täydentävät pitkän hännän. Remixit ja live-versiot
yhdistetään perusbiisiin tai jätetään pois.
"""
import collections, json, os, re, sys, urllib.parse

HAKEMISTO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HAKEMISTO)
sys.path.insert(0, os.path.join(HAKEMISTO, "kerays"))
import wd  # noqa: E402
from biisit_suomi import siivoa, nrm, aliakset, kirjainkoko, ROSKA, JOULU, LIVE  # noqa: E402

JUURI = os.path.dirname(os.path.dirname(HAKEMISTO))
ULOS = os.path.join(HAKEMISTO, "data", "kerays", "tutut.json")

# iTunesin artistinimi | genetiivi (kysymyksessä). Järjestys = käsittelyjärjestys.
ARTISTIT = """
Behm|Behmin
Imagine Dragons|Imagine Dragonsin
Roxette|Roxetten
OneRepublic|OneRepublicin
Post Malone|Post Malonen
Kygo|Kygon
The Chainsmokers|The Chainsmokersin
Marshmello|Marshmellon
Martin Garrix|Martin Garrixin
Pitbull|Pitbullin
Flo Rida|Flo Ridan
Jason Derulo|Jason Derulon
Charlie Puth|Charlie Puthin
Meghan Trainor|Meghan Trainorin
Lewis Capaldi|Lewis Capaldin
George Ezra|George Ezran
Justin Timberlake|Justin Timberlaken
Ne-Yo|Ne-Yon
The Pussycat Dolls|The Pussycat Dollsin
No Doubt|No Doubtin
Destiny's Child|Destiny's Childin
Little Mix|Little Mixin
5 Seconds of Summer|5 Seconds of Summerin
Fall Out Boy|Fall Out Boyn
Panic! At the Disco|Panic! at the Discon
Twenty One Pilots|Twenty One Pilotsin
The Offspring|The Offspringin
Three Days Grace|Three Days Gracen
Skillet|Skilletin
Volbeat|Volbeatin
Sabaton|Sabatonin
Powerwolf|Powerwolfin
Gorillaz|Gorillazin
The Script|The Scriptin
Hozier|Hozierin
Take That|Take Thatin
Westlife|Westlifen
*NSYNC|*NSYNCin
Boney M.|Boney M:n
Smokie|Smokien
Creedence Clearwater Revival|Creedence Clearwater Revivalin
Electric Light Orchestra|Electric Light Orchestran
The Police|The Policen
Pet Shop Boys|Pet Shop Boysin
Wham!|Wham!:n
a-ha|a-han
Europe|Europen
Journey|Journeyn
Van Halen|Van Halenin
Def Leppard|Def Leppardin
Whitesnake|Whitesnaken
Tom Jones|Tom Jonesin
Cliff Richard|Cliff Richardin
Neil Diamond|Neil Diamondin
ZZ Top|ZZ Topin
Status Quo|Status Quon
Scooter|Scooterin
Macklemore|Macklemoren
Tiësto|Tiëston
Clean Bandit|Clean Banditin
Swedish House Mafia|Swedish House Mafian
Michael Bublé|Michael Bublén
Olly Murs|Olly Mursin
Tove Lo|Tove Lon
Robyn|Robynin
Halsey|Halseyn
Anne-Marie|Anne-Marien
Tate McRae|Tate McRaen
Benson Boone|Benson Boonen
Noah Kahan|Noah Kahanin
Chappell Roan|Chappell Roanin
Gracie Abrams|Gracie Abramsin
John Legend|John Legendin
Travis Scott|Travis Scottin
Ace of Base|Ace of Basen
Aqua|Aquan
Bring Me The Horizon|Bring Me the Horizonin
Marilyn Manson|Marilyn Mansonin
Kings of Leon|Kings of Leonin
Snow Patrol|Snow Patrolin
Blur|Blurin
Culture Club|Culture Clubin
Darin|Darinin
Nikke Ankara|Nikke Ankaran
Karri Koira|Karri Koiran
Bomfunk MC's|Bomfunk MC'sin
Jaakko Teppo|Jaakko Tepon
Krista Siegfrids|Krista Siegfridsin
Pauli Hanhiniemi|Pauli Hanhiniemen
Tarja|Tarja Turusen
"""
ARTISTIT = [r.split("|") for r in ARTISTIT.strip().splitlines()]
ALIAS_HAKU = {"Tarja": "Tarja Turunen"}  # MusicBrainzin nimi
NAYTTO = {"Tarja": "Tarja Turunen", "Panic! At the Disco": "Panic! at the Disco"}

VERSIO_ROSKA = re.compile(r"karaoke|tribute|in the style of|originally performed|instrumental version|"
                          r"\binterview\b|commentary|ringtone", re.I)
MIX = re.compile(r"remix|\bre-?mix|\bmixed\b|\brework\b|\bbootleg\b|\bvip\b|\bmashup\b|dj mix", re.I)
MB_POIS = re.compile(r"live|remix|\bmix\b|demo|karaoke|instrumental|a ?cappella|interview|rehearsal|session|"
                     r"edit|version|soundcheck|\d{4}|backing|mashup|dj", re.I)


def hae(url, odota):
    try:
        return wd.hae(url, odota=odota)
    except SystemExit as ex:
        print("VIRHE", ex, flush=True)
        return {}


class EiValimuistissa(Exception):
    pass


VAIN_VALIMUISTI = False


def valimuistissa(url):
    import hashlib
    return os.path.exists(os.path.join(wd.VM, hashlib.sha1(url.encode()).hexdigest() + ".json"))


def itunes(polku, **p):
    u = f"https://itunes.apple.com/{polku}?" + urllib.parse.urlencode(p)
    if VAIN_VALIMUISTI and not valimuistissa(u):
        raise EiValimuistissa(u)
    return hae(u, 4.2).get("results", [])


def mb(polku, vain=False, **p):
    u = f"https://musicbrainz.org/ws/2/{polku}?" + urllib.parse.urlencode(dict(p, fmt="json"))
    if vain and not valimuistissa(u):
        return None
    return hae(u, 1.1)


def mb_levytykset(nimi, vain=False, sivuja=15):
    """(otsikko, erottelu) MusicBrainzin recording-selauksesta."""
    haku = ALIAS_HAKU.get(nimi, nimi)
    d = mb("artist", vain, query='artist:"%s"' % haku.replace('"', ""), limit=8)
    if not d:
        return []
    k = nrm(haku)
    osumat = [a for a in d.get("artists", []) if nrm(a["name"]).replace(" ", "") == k.replace(" ", "")]
    if not osumat:
        return []
    mbid = osumat[0]["id"]
    out = []
    for i in range(sivuja):
        d = mb("recording", vain, artist=mbid, limit=100, offset=i * 100)
        if not d:
            break
        out += [(r.get("title", ""), r.get("disambiguation", ""), bool(r.get("video"))) for r in d.get("recordings", [])]
        if (i + 1) * 100 >= d.get("recording-count", 0):
            break
    return out


def kasittele(nimi, katalogi):
    omanimi = nrm(nimi).replace(" ", "")
    rivit = itunes("search", term=nimi, entity="song", country="fi", limit=200, attribute="artistTerm")
    tasan = [r for r in rivit if nrm(r.get("artistName", "")).replace(" ", "") == omanimi]
    if not tasan:
        return None
    aid = collections.Counter(r["artistId"] for r in tasan[:40]).most_common(1)[0][0]
    biisit = {}

    def lisaa(raaka, s, paa=True):
        if VERSIO_ROSKA.search(raaka) or (MIX.search(raaka) and not paa):
            return
        t = siivoa(raaka.replace("’", "'"))
        t = re.sub(r"\s+-\s+.*\b(mix|remix|live|edit|version|remaster(ed)?)\b.*$", "", t, flags=re.I)
        k = nrm(t)
        if not k or ROSKA.search(t) or " / " in t or len(t) > 80 or MIX.search(t):
            return
        b = biisit.setdefault(k, {"muodot": [], "s": 0.0})
        b["muodot"].append(t)
        b["s"] = max(b["s"], s)

    def oma(r):
        a = r.get("artistName", "")
        return r.get("artistId") == aid or (
            nrm(a).replace(" ", "").startswith(omanimi) and re.match(r"\s*(&|,|feat|ft\.|x |and |vs)", a[len(nimi):], re.I))

    sija, nahty = 0, set()
    for r in rivit:
        if not oma(r):
            continue
        k = nrm(siivoa(r["trackName"]))
        if k not in nahty:
            nahty.add(k)
            sija += 1
        s = 1000 / (sija + 4)
        if JOULU.search(r["trackName"]) or JOULU.search(r.get("collectionName", "")):
            s *= 0.25  # haku tehtiin joulukuussa
        lisaa(r["trackName"], s, r.get("artistName", "").lower().startswith(nimi.lower()))
    haussa = len(biisit)

    def oma_lookup(r):
        # artistId-haun tulokset: omat ja ne yhteisbiisit, joissa nimi näkyy
        return r.get("wrapperType") == "track" and (r.get("artistId") == aid or omanimi in nrm(r.get("artistName", "")).replace(" ", ""))

    for i, r in enumerate(x for x in itunes("lookup", id=aid, entity="song", country="fi", limit=200) if oma_lookup(x)):
        lisaa(r["trackName"], 1000 / (i + 250), r.get("artistId") == aid)

    albumit = [c for c in itunes("lookup", id=aid, entity="album", country="fi", limit=200)
               if c.get("wrapperType") == "collection" and not LIVE.search(c.get("collectionName", ""))
               and not VERSIO_ROSKA.search(c.get("collectionName", "")) and not MIX.search(c.get("collectionName", ""))]
    erat, era, summa = [], [], 0
    for c in albumit:
        n = c.get("trackCount", 10) or 10
        if era and (summa + n > 190 or len(era) >= 40):
            erat.append(era)
            era, summa = [], 0
        era.append(str(c["collectionId"]))
        summa += n
    if era:
        erat.append(era)
    for era in erat[:8]:
        for r in itunes("lookup", id=",".join(era), entity="song", country="fi", limit=200):
            if oma_lookup(r):
                lisaa(r["trackName"], 1.5, r.get("artistId") == aid)

    # MusicBrainz (vain välimuistista; haetaan vaiheessa "mb")
    lev = mb_levytykset(nimi, vain=True)
    otsikot = collections.Counter()
    muodot = {}
    for t, erottelu, video in lev:
        if video or MB_POIS.search(erottelu) or re.search(r"[\(\[].*(live|mix|demo|edit|version|karaoke|instrumental)", t, re.I):
            continue
        k = nrm(siivoa(t.replace("’", "'")))
        if k:
            otsikot[k] += 1
            muodot.setdefault(k, t)
    # Väärä kaima: MusicBrainzin ja iTunesin biisit eivät juuri kohtaa
    if len(set(otsikot) & set(biisit)) >= min(8, len(biisit) // 4):
        for k, n in otsikot.items():
            if k in biisit:
                biisit[k]["s"] += min(n, 20) * 0.05
            else:
                lisaa(muodot[k], 0.3 + min(n, 10) * 0.05)

    for t, tier in katalogi:
        k = nrm(siivoa(t))
        if k in biisit:
            biisit[k]["s"] += 60 * (6 - tier)

    lista = []
    for k, b in biisit.items():
        yleisyys = collections.Counter(b["muodot"])
        n = min(yleisyys, key=lambda m: (-yleisyys[m], kirjainkoko(m)))
        a = []
        for m in [n] + b["muodot"]:
            for x in aliakset(m):
                if len(nrm(x)) >= 2 and nrm(x) not in {nrm(n)} | {nrm(y) for y in a}:
                    a.append(x)
        rivi = {"n": n, "s": round(b["s"], 2)}
        if a:
            rivi["a"] = a[:4]
        lista.append(rivi)
    nimet = {nrm(r["n"]) for r in lista}
    for r in lista:
        if "a" in r:
            r["a"] = [x for x in r["a"] if nrm(x) not in nimet]
            if not r["a"]:
                del r["a"]
    lista.sort(key=lambda r: -r["s"])
    print(f"  {nimi}: haussa {haussa}, yhteensä {len(lista)}, mb {len(lev)}", flush=True)
    return lista


def tunniste(nimi):
    return nrm(nimi).replace(" ", "-")


def kokoa():
    kat = collections.defaultdict(list)
    for x in json.load(open(os.path.join(JUURI, "katalogi.json"))):
        kat[nrm(x["artist"])].append((x["title"], x.get("tier", 5)))
    listat, kysymykset = {}, []
    for nimi, gen in ARTISTIT:
        nayta = NAYTTO.get(nimi, nimi)
        try:
            lista = kasittele(nimi, kat.get(nrm(nayta), []))
        except EiValimuistissa:
            continue
        if not lista or len(lista) < 30:
            print(f"  {nimi}: hylätty ({len(lista or [])})", flush=True)
            continue
        lid = "tutut-" + tunniste(nayta)
        listat[lid] = lista
        kysymykset.append({"id": lid, "k": f"Nimeä {gen} biisi", "l": lid, "p": "biisit"})
        tallenna(listat, kysymykset)
    tallenna(listat, kysymykset)
    print(f"valmis: {len(kysymykset)} kysymystä")


def tallenna(listat, kysymykset):
    d = {"aihe": "tutut",
         "lahteet": ["iTunes Search API (country=fi): haku artistin nimellä (järjestys = suosio), lookup biisit ja albumit",
                     "MusicBrainz ws/2: artistin levytykset (pitkä häntä)",
                     "HittiSpotin katalogi.json (tunnetuimpien biisien nosto)"],
         "listat": listat, "kysymykset": kysymykset}
    json.dump(d, open(ULOS + ".tmp", "w"), ensure_ascii=False, indent=0)
    os.replace(ULOS + ".tmp", ULOS)


if __name__ == "__main__":
    vaihe = sys.argv[1] if len(sys.argv) > 1 else "koonti"
    if vaihe == "mb":
        for nimi, _ in ARTISTIT:
            print(nimi, len(mb_levytykset(nimi)), flush=True)
    else:
        VAIN_VALIMUISTI = vaihe == "koonti"
        kokoa()
