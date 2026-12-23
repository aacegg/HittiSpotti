"""Harvinaisimman keruu: "Nimeä <artistin> studioalbumi".

    python3 scripts/harvinainen/kerays/albumit_kerays.py

Lähteet:
  - MusicBrainz: artistin release-groupit (type=album, viralliset julkaisut);
    kokoelmat, livet, remixit, mixtapet jne. pois
  - Wikidata: sitelinks (suosio), kirjoitusasut ja MusicBrainzista puuttuvat
    studioalbumit
  - iTunes Search API (country=fi): albumien suosiojärjestys Suomessa
Tulos: scripts/harvinainen/data/kerays/albumit.json
"""
import hashlib, json, os, re, sys, time, unicodedata, urllib.parse, urllib.request
from collections import Counter
from itertools import zip_longest

HAKEMISTO = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HAKEMISTO))
import wd  # noqa: E402

ULOS = os.path.join(os.path.dirname(HAKEMISTO), "data", "kerays", "albumit.json")
MB = "https://musicbrainz.org/ws/2/"
MIN_STUDIO = 8
MIN_KAIKKI = 30

# Rivi: genetiivi|hakunimi[+muu kokoonpano ...]   (FI = suomalainen haku)
SUOMI = """J. Karjalaisen|J. Karjalainen+J. Karjalainen ja Mustat Lasit+J. Karjalainen Electric Sauna+J. Karjalainen Yhtyeineen
Popedan|Popeda
Leevi and the Leavingsin|Leevi and the Leavings
Nightwishin|Nightwish
HIMin|HIM
Cheekin|Cheek
Apulannan|Apulanta
Yön|Yö
Hectorin|Hector
Dingon|Dingo
Kari Tapion|Kari Tapio
Kaija Koon|Kaija Koo
Juha Tapion|Juha Tapio
Tapani Kansan|Tapani Kansa
Paula Koivuniemen|Paula Koivuniemi
Frederikin|Frederik
Dannyn|Danny
Fredin|Fredi
Sonata Arctican|Sonata Arctica
CMX:n|CMX
Tuomari Nurmion|Tuomari Nurmio+Tuomari Nurmio ja Köyhien Ystävät
Amorphisin|Amorphis
Stratovariuksen|Stratovarius
Children of Bodomin|Children of Bodom
22-Pistepirkon|22-Pistepirkko
The Rasmuksen|The Rasmus
Apocalyptican|Apocalyptica
The 69 Eyesin|The 69 Eyes
Lordin|Lordi
Korpiklaanin|Korpiklaani
Ensiferumin|Ensiferum
Impaled Nazarenen|Impaled Nazarene
Waltarin|Waltari
Kotiteollisuuden|Kotiteollisuus
Mokoman|Mokoma
Stam1nan|Stam1na
Viikatteen|Viikate
Klamydian|Klamydia
Neljän Ruusun|Neljä Ruusua
Zen Cafén|Zen Café
YUP:n|YUP
Miljoonasateen|Miljoonasade
Kolmannen Naisen|Kolmas Nainen
Hurriganesin|Hurriganes
Hanoi Rocksin|Hanoi Rocks
Michael Monroen|Michael Monroe
Ismo Alangon|Ismo Alanko+Ismo Alanko Säätiö+Ismo Alanko Teholla
Pelle Miljoonan|Pelle Miljoona+Pelle Miljoona Oy+Pelle Miljoona & 1980+Pelle Miljoona United+Pelle Miljoona & Rockers
Dave Lindholmin|Dave Lindholm
Kauko Röyhkän|Kauko Röyhkä+Kauko Röyhkä & Narttu
Mikko Kuustosen|Mikko Kuustonen
Mikko Alatalon|Mikko Alatalo
Pave Maijasen|Pave Maijanen
Pepe Willbergin|Pepe Willberg
Samuli Edelmannin|Samuli Edelmann
Jari Sillanpään|Jari Sillanpää
Anna Erikssonin|Anna Eriksson
Arja Korisevan|Arja Koriseva
Eija Kantolan|Eija Kantola
Eini Pajumäen (Eini)|Eini
Meiju Suvaksen|Meiju Suvas
Lea Lavenin|Lea Laven
Marion Rungin|Marion
Vicky Rostin|Vicky Rosti
Virve Rostin|Virve Rosti
Marita Taavitsaisen|Marita Taavitsainen
Tapio Rautavaaran|Tapio Rautavaara
Eino Grönin|Eino Grön
Reijo Taipaleen|Reijo Taipale
Esko Rahkosen|Esko Rahkonen
Matti ja Tepon|Matti ja Teppo
Matti Eskon|Matti Esko
Joel Hallikaisen|Joel Hallikainen
Kake Randelinin|Kake Randelin
Souvareiden|Souvarit
Yölinnun|Yölintu
Mamban|Mamba
Agentsin|Agents
Topi Sorsakosken|Topi Sorsakoski
Sleepy Sleepersin|Sleepy Sleepers
Eläkeläisten|Eläkeläiset
Värttinän|Värttinä
Piirpaukkeen|Piirpauke
Wigwamin|Wigwam
Elastisen|Elastinen
Petri Nygårdin|Petri Nygård
JVG:n|JVG
Antti Tuiskun|Antti Tuisku
Haloo Helsinki! -yhtyeen|Haloo Helsinki!
PMMP:n|PMMP
Maija Vilkkumaan|Maija Vilkkumaa
Suvi Teräsniskan|Suvi Teräsniska
Johanna Kurkelan|Johanna Kurkela
Anssi Kelan|Anssi Kela
Happoradion|Happoradio
Poets of the Fallin|Poets of the Fall
Sentencedin|Sentenced
Moonsorrow'n|Moonsorrow
Finntrollin|Finntroll
Barathrumin|Barathrum
Hornan|Horna
Tarja Turusen|Tarja
Edu Kettusen|Edu Kettunen
Heikki Sarmannon|Heikki Sarmanto
Jimi Tenorin|Jimi Tenor
Kari Peitsamon|Kari Peitsamo
Sir Elwoodin Hiljaisten Värien|Sir Elwoodin Hiljaiset Värit
Aknestikin|Aknestik
Don Huonojen|Don Huonot
Peer Güntin|Peer Günt
Von Hertzen Brothersin|Von Hertzen Brothers
Lauri Tähkän|Lauri Tähkä+Lauri Tähkä & Elonkerjuu
Jukka Pojan|Jukka Poika
Anne Mattilan|Anne Mattila
Jamppa Tuomisen|Jamppa Tuominen
Sakari Kuosmasen|Sakari Kuosmanen
Carolan|Carola
Arja Saijonmaan|Arja Saijonmaa
Laila Kinnusen|Laila Kinnunen
Olavi Virran|Olavi Virta
Georg Otsin|Georg Ots"""

MAAILMA = """Queenin|Queen
The Beatlesin|The Beatles
Madonnan|Madonna
Metallican|Metallica
The Rolling Stonesin|The Rolling Stones
ABBA:n|ABBA
AC/DC:n|AC/DC
Iron Maidenin|Iron Maiden
Black Sabbathin|Black Sabbath
Deep Purplen|Deep Purple
Led Zeppelinin|Led Zeppelin
Pink Floydin|Pink Floyd
Kissin|Kiss
Scorpionsin|Scorpions
Judas Priestin|Judas Priest
Motörheadin|Motörhead
Megadethin|Megadeth
Slayerin|Slayer
Anthraxin|Anthrax
Helloweenin|Helloween
Manowarin|Manowar
Acceptin|Accept
W.A.S.P.:n|W.A.S.P.
Europen|Europe
Bon Jovin|Bon Jovi
Aerosmithin|Aerosmith
Def Leppardin|Def Leppard
Whitesnaken|Whitesnake
Rainbow'n|Rainbow
Dion|Dio
Ozzy Osbournen|Ozzy Osbourne
Alice Cooperin|Alice Cooper
Van Halenin|Van Halen
Rushin|Rush
Yesin|Yes
Genesiksen|Genesis
Jethro Tullin|Jethro Tull
Uriah Heepin|Uriah Heep
Status Quon|Status Quo
Nazarethin|Nazareth
Sweetin|Sweet
Slade-yhtyeen|Slade
The Whon|The Who
The Kinksin|The Kinks
The Beach Boysin|The Beach Boys
The Doorsin|The Doors
The Byrdsin|The Byrds
Eaglesin|Eagles
Fleetwood Macin|Fleetwood Mac
Dire Straitsin|Dire Straits
Toton|Toto
Chicagon|Chicago
Santanan|Santana
ZZ Topin|ZZ Top
Lynyrd Skynyrdin|Lynyrd Skynyrd
U2:n|U2
R.E.M.:n|R.E.M.
Depeche Moden|Depeche Mode
The Curen|The Cure
Pet Shop Boysin|Pet Shop Boys
Duran Duranin|Duran Duran
a-ha:n|a-ha
Simple Mindsin|Simple Minds
INXS:n|INXS
Roxetten|Roxette
Erasuren|Erasure
New Orderin|New Order
Modern Talkingin|Modern Talking
Boney M.:n|Boney M.
Bee Geesin|Bee Gees
Radioheadin|Radiohead
Pearl Jamin|Pearl Jam
Red Hot Chili Peppersin|Red Hot Chili Peppers
Foo Fightersin|Foo Fighters
Green Dayn|Green Day
The Offspringin|The Offspring
Weezerin|Weezer
Oasiksen|Oasis
Blurin|Blur
Musen|Muse
Coldplayn|Coldplay
Linkin Parkin|Linkin Park
Kornin|Korn
Slipknotin|Slipknot
Marilyn Mansonin|Marilyn Manson
Nickelbackin|Nickelback
Rammsteinin|Rammstein
Sabatonin|Sabaton
In Flamesin|In Flames
Opethin|Opeth
Dream Theaterin|Dream Theater
Within Temptationin|Within Temptation
Blind Guardianin|Blind Guardian
HammerFallin|HammerFall
Panteran|Pantera
Sepulturan|Sepultura
Ramonesin|Ramones
Die Toten Hosenin|Die Toten Hosen
Kentin|Kent
Gyllene Tiderin|Gyllene Tider
David Bowien|David Bowie
Elton Johnin|Elton John
Elvis Presleyn|Elvis Presley
Bob Dylanin|Bob Dylan
Bruce Springsteenin|Bruce Springsteen
Neil Youngin|Neil Young
Bob Marleyn|Bob Marley+Bob Marley & The Wailers+The Wailers
Michael Jacksonin|Michael Jackson
Prince-artistin|Prince
Stevie Wonderin|Stevie Wonder
Aretha Franklinin|Aretha Franklin
Ray Charlesin|Ray Charles
James Brownin|James Brown
Marvin Gayen|Marvin Gaye
Diana Rossin|Diana Ross
Donna Summerin|Donna Summer
Tina Turnerin|Tina Turner
Whitney Houstonin|Whitney Houston
Mariah Careyn|Mariah Carey
Celine Dionin|Céline Dion
Barbra Streisandin|Barbra Streisand
Cherin|Cher
Dolly Partonin|Dolly Parton
Johnny Cashin|Johnny Cash
Willie Nelsonin|Willie Nelson
Kenny Rogersin|Kenny Rogers
Frank Sinatran|Frank Sinatra
Dean Martinin|Dean Martin
Nat King Colen|Nat King Cole
Louis Armstrongin|Louis Armstrong
Ella Fitzgeraldin|Ella Fitzgerald
Miles Davisin|Miles Davis
Cliff Richardin|Cliff Richard+Cliff Richard & The Shadows
Tom Jonesin|Tom Jones
Rod Stewartin|Rod Stewart
Eric Claptonin|Eric Clapton
Phil Collinsin|Phil Collins
Peter Gabrielin|Peter Gabriel
Stingin|Sting
Paul McCartneyn|Paul McCartney+Wings+Paul McCartney & Wings
John Lennonin|John Lennon
George Harrisonin|George Harrison
Ringo Starrin|Ringo Starr
Billy Joelin|Billy Joel
Bryan Adamsin|Bryan Adams
Joe Cockerin|Joe Cocker
Tom Waitsin|Tom Waits
Tom Pettyn|Tom Petty+Tom Petty and the Heartbreakers
Frank Zappan|Frank Zappa+The Mothers of Invention
Nick Caven|Nick Cave+Nick Cave & the Bad Seeds
Leonard Cohenin|Leonard Cohen
Joni Mitchellin|Joni Mitchell
Kate Bushin|Kate Bush
Björkin|Björk
Kylie Minoguen|Kylie Minogue
Janet Jacksonin|Janet Jackson
Cyndi Lauperin|Cyndi Lauper
Bonnie Tylerin|Bonnie Tyler
Britney Spearsin|Britney Spears
Christina Aguileran|Christina Aguilera
Jennifer Lopezin|Jennifer Lopez
Shakiran|Shakira
Beyoncén|Beyoncé
Rihannan|Rihanna
Taylor Swiftin|Taylor Swift
Lady Gagan|Lady Gaga
Miley Cyrusin|Miley Cyrus
Robbie Williamsin|Robbie Williams
George Michaelin|George Michael
Eminemin|Eminem
Snoop Doggin|Snoop Dogg
Jay-Z:n|Jay-Z
Kanye Westin|Kanye West
Jean-Michel Jarren|Jean-Michel Jarre
Mike Oldfieldin|Mike Oldfield
Vangeliksen|Vangelis
Enyan|Enya
Julio Iglesiasin|Julio Iglesias
Andrea Bocellin|Andrea Bocelli
Nana Mouskourin|Nana Mouskouri
Alla Pugatšovan|Алла Пугачёва"""

# Lisäkirjoitusasut: (artisti, albumin normalisoitu nimi) -> aliakset
ALIAKSET = {
    ("Weezer", "weezer 1994"): [],
    ("Metallica", "metallica"): ["Black Album", "The Black Album", "Musta albumi"],
    ("The Beatles", "the beatles"): ["White Album", "The White Album", "Valkoinen albumi", "Tuplavalkoinen"],
    ("The Beatles", "sgt pepper s lonely hearts club band"): ["Sgt. Pepper", "Sgt Peppers", "Sergeant Pepper"],
    ("Led Zeppelin", "led zeppelin iv"): ["IV", "Four Symbols", "Zoso", "Led Zeppelin 4"],
    ("Led Zeppelin", "untitled"): ["IV", "Led Zeppelin IV", "Led Zeppelin 4", "Four Symbols", "Zoso"],
    ("Led Zeppelin", "led zeppelin"): ["Led Zeppelin I", "Led Zeppelin 1"],
    ("Led Zeppelin", "led zeppelin ii"): ["Led Zeppelin 2", "II"],
    ("Led Zeppelin", "led zeppelin iii"): ["Led Zeppelin 3", "III"],
    ("AC/DC", "back in black"): ["Back in Black"],
    ("The Rolling Stones", "exile on main st"): ["Exile on Main Street"],
    ("Def Leppard", "hysteria"): [],
}


def nrm(s):
    s = unicodedata.normalize("NFD", str(s).lower().replace("&", " ja "))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def avain(t):
    """Vertailuavain: myös ei-latinalaiset nimet erottuvat."""
    t = re.sub(r"\s*[\(\[][^)\]]*(remaster|deluxe|edition|version|expanded|anniversary|painos)[^)\]]*[\)\]]", "", t, flags=re.I)
    t = t.replace("’", "").replace("'", "").replace("&", " and ")
    k = nrm(re.sub(r"\band\b|\bja\b", " ", t.lower()))
    return k.replace(" ", "") or t.lower().strip()


def hae(url, odota, data=None, otsakkeet=None):
    try:
        return wd.hae(url, data=data, otsakkeet=otsakkeet, odota=odota)
    except SystemExit as e:
        print(e, flush=True)
        return None


def sparql(q):
    d = hae("https://query.wikidata.org/sparql", 1.5, data=urllib.parse.urlencode({"query": q, "format": "json"}),
            otsakkeet={"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/sparql-results+json"})
    if not d:
        return []
    return [{k: v["value"] for k, v in r.items()} for r in d["results"]["bindings"]]


def mb(polku, **p):
    """MusicBrainz-haku samaan välimuistiin kuin wd.hae. 503 (ruuhka) on yleinen: monta uusintaa,
    ja epäonnistuminen keskeyttää artistin, ettei vajaa albumilista tallennu."""
    p["fmt"] = "json"
    url = MB + polku + "?" + urllib.parse.urlencode(p)
    t = os.path.join(wd.VM, hashlib.sha1(url.encode()).hexdigest() + ".json")
    if os.path.exists(t):
        return json.load(open(t))
    for yritys in range(20):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": wd.UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                d = json.load(r)
            json.dump(d, open(t, "w"))
            time.sleep(1.1)
            return d
        except Exception:
            time.sleep(min(2 + yritys, 10))
    raise RuntimeError("MusicBrainz ei vastaa: " + url)


def etsi_artisti(nimi, suomi):
    d = mb("artist", query='artist:"%s"' % nimi, limit=15)
    k = avain(nimi)
    osumat = [a for a in d.get("artists", []) if avain(a["name"]) == k]
    if not osumat:
        osumat = [a for a in d.get("artists", [])
                  if any(avain(x["name"]) == k for x in a.get("aliases", [])) and a.get("score", 0) >= 85]
    if suomi:
        osumat = [a for a in osumat if a.get("country") in ("FI", None)]
        osumat.sort(key=lambda a: a.get("country") != "FI")
    return osumat[0] if osumat else None


def release_groupit(mbid):
    kaikki, off = [], 0
    while True:
        d = mb("release-group", artist=mbid, type="album", limit=100, offset=off,
               **{"release-group-status": "website-default"})
        kaikki += d["release-groups"]
        off += 100
        if off >= d["release-group-count"]:
            return kaikki


def wikidata_rg(idt):
    tulos = {}
    for i in range(0, len(idt), 150):
        vals = " ".join('"%s"' % x for x in idt[i:i + 150])
        for r in sparql("""SELECT ?m ?n ?fi ?en ?lfi ?len WHERE { VALUES ?m { %s } ?x wdt:P436 ?m; wikibase:sitelinks ?n.
            OPTIONAL { ?fi schema:about ?x; schema:isPartOf <https://fi.wikipedia.org/>. }
            OPTIONAL { ?x rdfs:label ?lfi FILTER(lang(?lfi)="fi") }
            OPTIONAL { ?x rdfs:label ?len FILTER(lang(?len)="en") } }""" % vals):
            tulos[r["m"]] = r
    return tulos


def wikidata_lisat(mbidt):
    vals = " ".join('"%s"' % x for x in mbidt)
    return sparql("""SELECT ?x ?n ?fi ?lfi ?len ?d ?rg WHERE { VALUES ?m { %s } ?a wdt:P434 ?m.
        ?x wdt:P175 ?a; wdt:P7937 wd:Q208569; wikibase:sitelinks ?n.
        OPTIONAL { ?x wdt:P577 ?d } OPTIONAL { ?x wdt:P436 ?rg }
        OPTIONAL { ?fi schema:about ?x; schema:isPartOf <https://fi.wikipedia.org/>. }
        OPTIONAL { ?x rdfs:label ?lfi FILTER(lang(?lfi)="fi") }
        OPTIONAL { ?x rdfs:label ?len FILTER(lang(?len)="en") } }""" % vals)


def itunes_sijat(nimi):
    u = "https://itunes.apple.com/search?" + urllib.parse.urlencode(
        {"term": nimi, "entity": "album", "attribute": "artistTerm", "country": "fi", "limit": 200})
    d = hae(u, 4.5)
    sijat = {}
    k = avain(nimi)
    i = 0
    for r in (d or {}).get("results", []):
        if k not in avain(r.get("artistName", "")):
            continue
        t = r.get("collectionName", "")
        if t.endswith(" - Single") or t.endswith(" - EP"):
            continue
        sijat.setdefault(avain(t), i)
        i += 1
    return sijat


def aliakset(artisti, n, muut):
    a = set(x for x in muut if x)
    ehdot = [n] + list(a)
    for t in ehdot:
        if "’" in t or "'" in t:
            a.add(t.replace("’", "").replace("'", ""))
        if "‐" in t:
            a.add(t.replace("‐", "-"))
        s = re.sub(r"\s*[\(\[].*?[\)\]]", "", t).strip()
        if s and s != t:
            a.add(s)
        if t.lower().startswith("the ") and len(t) > 6:
            a.add(t[4:])
        if ": " in t and len(t.split(": ")[0]) >= 6 and nrm(t.split(": ")[0]) != nrm(artisti):
            a.add(t.split(": ")[0])
    a.update(ALIAKSET.get((artisti, nrm(n)), []))
    return sorted(x for x in a if x.lower() != n.lower() and nrm(x))


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", nrm(s.replace("Алла Пугачёва", "alla pugatsova"))).strip("-")[:36]


def kasittele(gen, nimet, suomi):
    artisti = nimet[0]
    mbidt, rg = [], {}
    for nimi in nimet:
        a = etsi_artisti(nimi, suomi)
        if not a:
            print("  ei artistia:", nimi, flush=True)
            continue
        mbidt.append(a["id"])
        print("  ", nimi, "->", a["name"], a.get("country"), a.get("disambiguation", ""), flush=True)
        for g in release_groupit(a["id"]):
            rg[g["id"]] = g
    if not rg:
        return None
    studio, muut = [], []
    for g in rg.values():
        sek = set(g.get("secondary-types", []))
        if not g.get("first-release-date"):
            continue
        if not sek or sek == {"Soundtrack"}:
            studio.append(g)
        elif sek <= {"Compilation", "Live", "Soundtrack"}:
            muut.append(g)
    kaikki_alb = False
    if len(studio) < MIN_STUDIO:
        if len(studio) + len(muut) < MIN_KAIKKI:
            print("  liian vähän:", artisti, len(studio), len(muut), flush=True)
            return None
        kaikki_alb = True
    valitut = studio + (muut if kaikki_alb else [])
    wikid = wikidata_rg([g["id"] for g in valitut])
    sij = itunes_sijat(artisti)

    rivit = {}

    def lisaa(n, vuosi, linkit, fi, muut_nimet):
        n = re.sub(r"\s*[\(\[][^)\]]*remaster[^)\]]*[\)\]]", "", n, flags=re.I)
        if n.startswith("[") and n.endswith("]"):
            n = n[1:-1]
        k = (avain(n), vuosi)
        samat = [x for x in rivit if x[0] == k[0] and abs(x[1] - vuosi) <= 1]
        if samat:
            r = rivit[samat[0]]
            r["linkit"] = max(r["linkit"], linkit)
            r["fi"] = r["fi"] or fi
            r["muut"].update(muut_nimet)
            return
        rivit[k] = {"n": n, "vuosi": vuosi, "linkit": linkit, "fi": fi, "muut": set(muut_nimet)}

    for g in sorted(valitut, key=lambda g: g["first-release-date"]):
        w = wikid.get(g["id"], {})
        lisaa(g["title"], int(g["first-release-date"][:4]), int(w.get("n", 0)), bool(w.get("fi")),
              [w.get("lfi"), w.get("len")])
    # Wikidatan studioalbumit, joita MusicBrainzissa ei ole millään tyypillä
    tunnetut = {avain(g["title"]) for g in rg.values()}
    for r in wikidata_lisat(mbidt):
        nimi = r.get("lfi") or r.get("len")
        if not nimi or r.get("rg") in rg or not r.get("d"):
            continue
        nimi = re.sub(r"\s*\((albumi|album)\)$", "", nimi)
        if any(avain(x) in tunnetut for x in (r.get("lfi"), r.get("len")) if x):
            continue
        lisaa(nimi, int(r["d"][:4]), int(r["n"]), bool(r.get("fi")), [r.get("len")])

    toistot = Counter(k[0] for k in rivit)
    ulos = []
    for (k, vuosi), r in rivit.items():
        n = r["n"]
        muut_n = set(r["muut"])
        if toistot[k] > 1:
            muut_n.add(n)
            n = f"{n} ({vuosi})"
        s = 1 + r["linkit"] + (8 if r["fi"] else 0)
        if k in sij:
            s += 60 / (sij[k] + 3) + 2
        al = aliakset(artisti, r["n"], muut_n - {None})
        if toistot[k] > 1 and r["n"] not in al:
            al.append(r["n"])
        e = {"n": n, "s": round(s, 2), "t": [f"v-{vuosi // 10 * 10}"]}
        if artisti == "Weezer":
            al += {1994: ["Blue Album", "The Blue Album", "Sininen albumi"], 2001: ["Green Album", "The Green Album", "Vihreä albumi"],
                   2008: ["Red Album", "The Red Album"], 2016: ["White Album", "The White Album"],
                   2019: ["Black Album", "Teal Album", "Black", "Teal"]}.get(vuosi, [])
        al = [x for x in al if x != n]
        if al:
            e["a"] = al
        ulos.append(e)
    ulos.sort(key=lambda e: -e["s"])
    return ulos, kaikki_alb


def main():
    listat, kysymykset, lahteet = {}, [], [
        "MusicBrainz: release-group (type=album, viralliset)", "Wikidata SPARQL (P436, P434/P175/P7937, sitelinks)",
        "iTunes Search API (country=fi, suosiojärjestys)"]
    # suomalaiset ja ulkomaiset vuorotellen, jotta keskeytyskin jättää parhaat talteen
    fi = [(r, True) for r in SUOMI.split("\n")]
    muu = [(r, False) for r in MAAILMA.split("\n")]
    tyot = [x for pari in zip_longest(fi, muu) for x in pari if x]
    epaonnistuneet = []
    for i, (rivi, suomi) in enumerate(tyot):
        gen, haku = rivi.split("|")
        nimet = haku.split("+")
        print(i, len(tyot), nimet[0], flush=True)
        try:
            t = kasittele(gen, nimet, suomi)
        except Exception as ex:
            print("  VIRHE", nimet[0], repr(ex), flush=True)
            if (rivi, suomi) not in epaonnistuneet:
                epaonnistuneet.append((rivi, suomi))
                tyot.append((rivi, suomi))  # uusi yritys lopussa
            continue
        if not t:
            continue
        rivit, kaikki_alb = t
        if len(rivit) < MIN_STUDIO:
            print("  alle 8 yhdistämisen jälkeen", nimet[0], len(rivit))
            continue
        lid = "alb-" + slug(nimet[0])
        listat[lid] = rivit
        sana = "albumi" if kaikki_alb else "studioalbumi"
        kysymykset.append({"id": lid, "k": f"Nimeä {gen} {sana}", "l": lid, "p": "biisit", "albumi": True})
        print("  =", len(rivit), ", ".join(r["n"] for r in rivit[:6]), flush=True)
        if len(kysymykset) % 3 == 0:
            tallenna(listat, kysymykset, lahteet)
    tallenna(listat, kysymykset, lahteet)
    print("VALMIS", len(kysymykset))


def tallenna(listat, kysymykset, lahteet):
    with open(ULOS + ".tmp", "w") as f:
        json.dump({"aihe": "albumit", "lahteet": lahteet, "listat": listat, "kysymykset": kysymykset},
                  f, ensure_ascii=False, indent=1)
    os.replace(ULOS + ".tmp", ULOS)


if __name__ == "__main__":
    main()
