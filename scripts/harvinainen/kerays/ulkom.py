"""Harvinaisimman keruu: ulkomaiset biisit ja artistit ryhmittäin (ulkom-).

    python3 scripts/harvinainen/kerays/ulkom.py

Biisit: biisit-maailma.json, tutut.json, katalogi.json, välimuistin iTunes-vastaukset
(uusia hakuja ei tehdä) ja Wikidata (P175) 8000 tunnetuimmalle ulkomaiselle artistille.
Artistin maa: maat.json ja wd-ulkomaiset.json. Tyyli: tyylit-artistit.json ja Wikidata P136.
Grammy-voittajat, Super Bowl ja Rock and Roll Hall of Fame: en.wikipedia.
"""
import collections, glob, hashlib, json, os, re, sys, time, unicodedata, urllib.parse, urllib.request
from pathlib import Path

HAK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HAK))
import wd  # noqa: E402

DATA = HAK / "data"
ULOS = DATA / "kerays" / "ulkom.json"


def lue(p):
    return json.loads((DATA / p).read_text())


def nrm(s):
    s = unicodedata.normalize("NFD", str(s).lower().replace("&", " ja ").replace("’", "'"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def sparql(k):
    d = urllib.parse.urlencode({"query": k, "format": "json"})
    p = os.path.join(wd.VM, hashlib.sha1(("https://query.wikidata.org/sparql" + d).encode()).hexdigest() + ".json")
    uusi = not os.path.exists(p)
    r = wd.sparql(k)
    if uusi:
        time.sleep(1.5)
    return r


def wiki(t):
    u = "https://en.wikipedia.org/w/index.php?title=%s&action=raw" % urllib.parse.quote(t.replace(" ", "_"))
    p = os.path.join(wd.VM, hashlib.sha1(u.encode()).hexdigest() + ".txt")
    if os.path.exists(p):
        return open(p).read()
    for y in range(5):
        try:
            s = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": wd.UA}), timeout=40).read().decode()
            if s.lstrip().startswith("#REDIRECT"):
                s = wiki(s.split("[[")[1].split("]]")[0])
            open(p, "w").write(s)
            time.sleep(2)
            return s
        except Exception:
            time.sleep(8 * (y + 1))
    raise SystemExit("wikipedia-haku epäonnistui: " + t)


# ---------------------------------------------------------------- artistit

MAAT = lue("kerays/maat.json")["listat"]["maat-artistit"]
TYYLIT = lue("kerays/tyylit-artistit.json")["listat"]
WDU = lue("wd-ulkomaiset.json")
SUOMALAISET = {nrm(r["n"]) for r in lue("kerays/suomi.json")["listat"]["suomi-artistit"]}
SUOMALAISET |= {nrm(r["n"]) for r in MAAT if "Q33" in r["t"]}

MAAT_TAGI = {"Q30": "c-us", "Q145": "c-uk", "Q20": "c-no", "Q183": "c-de", "Q16": "c-ca", "Q408": "c-au",
             "Q27": "c-ie", "Q142": "c-fr", "Q38": "c-it"}
ESPANJA_MAAT = {"Q29", "Q96", "Q739", "Q414", "Q241", "Q1183", "Q298", "Q419", "Q717", "Q786"}

art = {}


def artisti(k):
    return art.setdefault(k, {"fame": 0.0, "t": set(), "g": set()})


for r in MAAT:
    k = nrm(r["n"])
    if k in SUOMALAISET:
        continue
    a = artisti(k)
    if r["s"] > a["fame"]:
        a["fame"] = r["s"]
        a["t"] = set(r["t"])
for r in WDU:
    k = nrm(r["n"])
    if "Q33" in r.get("m", []) or k in SUOMALAISET:
        continue
    a = artisti(k)
    if not a["t"]:
        a["t"] = set(r.get("m", []))
        a["fame"] = max(a["fame"], min(r["s"], 150))

# Käsin: tunnetut artistit, joilta maa- tai tyylitiedot puuttuvat lähdetiedostoista
for nimi, fame, maat_, tyylit_ in [
        ("Justin Timberlake", 150, "Q30 mies", "g-pop g-soul"), ("NSYNC", 60, "Q30 yhtye", "g-pop g-poika"),
        ("Aurora", 60, "Q20 nainen", "g-pop g-edm"), ("Teddy Swims", 60, "Q30 mies", "g-pop g-soul"),
        ("Fugees", 70, "Q30 yhtye", "g-rap g-soul g-reggae"), ("Al Bano", 40, "Q38 mies", "g-pop"),
        ("Jennie", 40, "nainen", "g-kpop g-pop g-rap"), ("Dermot Kennedy", 40, "Q27 mies", "g-pop"),
        ("James Arthur", 60, "Q145 mies", "g-pop g-soul")]:
    a = artisti(nrm(nimi))
    a["fame"] = max(a["fame"], fame)
    a["t"] |= set(maat_.split())
    a["g"] |= set(tyylit_.split())
art.get("alan walker", {"t": set()})["t"].add("Q20")

# Wikidatan tyylit ja levytykset 8000 tunnetuimmalle
W8 = sorted([r for r in WDU if "Q33" not in r.get("m", [])], key=lambda r: -r["s"])[:8000]
qnimi = {r["q"]: nrm(r["n"]) for r in W8}
QS = [r["q"] for r in W8]


def tyylit_nimesta(g):
    out = set()
    if "metal" in g:
        out.add("g-metal")
    if "rock" in g and "rock and roll" not in g or "grunge" in g:
        out.add("g-rock")
    if "hard rock" in g:
        out.add("g-hardrock")
    if "punk" in g and "post-punk" not in g:
        out.add("g-punk")
    if re.search(r"hip.?hop|\brap\b|\btrap\b|gangsta", g):
        out.add("g-rap")
    if "pop" in g and not re.search(r"\bk-?pop", g) and "operatic" not in g:
        out.add("g-pop")
    if re.search(r"\bk-?pop", g):
        out.add("g-kpop")
    if "disco" in g and "post-disco" not in g:
        out.add("g-disko")
    if "reggae" in g or "dancehall" in g or g == "ska":
        out.add("g-reggae")
    if "country" in g:
        out.add("g-country")
    if g in ("soul", "soul music", "rhythm and blues", "contemporary r&b", "neo soul", "r&b", "soul blues"):
        out.add("g-soul")
    if g in ("electronic dance music", "house music", "trance", "trance music", "techno", "eurodance", "electro house",
             "progressive house", "deep house", "tropical house", "big room house", "future bass", "hardstyle",
             "drum and bass", "dubstep", "electronic music", "dance music", "eurodisco", "hi-nrg"):
        out.add("g-edm")
    return out


ehdokkaat = []  # (artisti, nimi, p, aliakset, lisätagit)
for i in range(0, len(QS), 250):
    v = " ".join("wd:" + x for x in QS[i:i + 250])
    biisit = sparql('SELECT ?s ?p ?fi ?en ?mul ?lang ?sl WHERE { VALUES ?p {%s} ?s wdt:P175 ?p . ?s wdt:P31 ?c . VALUES ?c {wd:Q134556 wd:Q7366 wd:Q105543609 wd:Q2188189 wd:Q207628} OPTIONAL{?s rdfs:label ?fi FILTER(lang(?fi)="fi")} OPTIONAL{?s rdfs:label ?en FILTER(lang(?en)="en")} OPTIONAL{?s rdfs:label ?mul FILTER(lang(?mul)="mul")} OPTIONAL{?s wdt:P407 ?lang} OPTIONAL{?s wikibase:sitelinks ?sl} }' % v)
    for r in sparql('SELECT ?x ?gl WHERE { VALUES ?x {%s} ?x wdt:P136 ?g . ?g rdfs:label ?gl FILTER(lang(?gl)="en") }' % v):
        k = qnimi[r["x"].rsplit("/", 1)[1]]
        if k in art:
            art[k]["g"] |= tyylit_nimesta(r["gl"].lower())
    esittajat = collections.defaultdict(set)
    for r in biisit:
        esittajat[r["s"]].add(r["p"])
    for r in biisit:
        maara = len(esittajat[r["s"]])
        k = qnimi[r["p"].rsplit("/", 1)[1]]
        n = r.get("en") or r.get("mul") or r.get("fi")
        if not n or k not in art:
            continue
        al = [r["fi"]] if r.get("fi") and r["fi"] != n else []
        es = ("espanja",) if r.get("lang", "").endswith("/Q1321") else ()
        ehdokkaat.append((k, n, min(0.7, 0.02 + int(r.get("sl", 0)) / 40) / (1 if maara < 3 else maara * 2), al, es))

# Maailmalla tunnetut biisit (vähintään 6 Wikipedia-kieliversiota) esittäjästä riippumatta:
# täydentää artisteja, jotka eivät ole 8000 tunnetuimman joukossa
tunnetut = []
for luokka in ("Q134556", "Q7366", "Q105543609"):
    tunnetut += sparql('SELECT ?s ?p ?fi ?en ?mul ?lang ?sl WHERE { ?s wdt:P31 wd:%s ; wikibase:sitelinks ?sl . FILTER(?sl>=6) ?s wdt:P175 ?p . OPTIONAL{?s rdfs:label ?fi FILTER(lang(?fi)="fi")} OPTIONAL{?s rdfs:label ?en FILTER(lang(?en)="en")} OPTIONAL{?s rdfs:label ?mul FILTER(lang(?mul)="mul")} OPTIONAL{?s wdt:P407 ?lang} }' % luokka)
pq = sorted({r["p"].rsplit("/", 1)[1] for r in tunnetut} - set(qnimi))
for i in range(0, len(pq), 300):
    v = " ".join("wd:" + x for x in pq[i:i + 300])
    for r in sparql('SELECT ?x ?en ?mul ?sl ?c ?sex ?gl ?i WHERE { VALUES ?x {%s} OPTIONAL{?x rdfs:label ?en FILTER(lang(?en)="en")} OPTIONAL{?x rdfs:label ?mul FILTER(lang(?mul)="mul")} OPTIONAL{?x wikibase:sitelinks ?sl} OPTIONAL{?x wdt:P27|wdt:P495 ?c} OPTIONAL{?x wdt:P21 ?sex} OPTIONAL{?x wdt:P31 ?i} OPTIONAL{?x wdt:P136 ?g . ?g rdfs:label ?gl FILTER(lang(?gl)="en")} }' % v):
        n = r.get("en") or r.get("mul")
        if not n:
            continue
        q = r["x"].rsplit("/", 1)[1]
        k = nrm(n)
        maa_ = r.get("c", "/").rsplit("/", 1)[1]
        if maa_ == "Q33" or k in SUOMALAISET:
            continue
        uusi = k not in art or art[k].get("q") == q
        qnimi[q] = k
        a = artisti(k)
        if uusi:
            a["q"] = q
            a["fame"] = max(a["fame"], min(int(r.get("sl", 0)), 100))
            if maa_:
                a["t"].add(maa_)
            sukup = {"Q6581097": "mies", "Q6581072": "nainen"}.get(r.get("sex", "/").rsplit("/", 1)[1])
            if sukup:
                a["t"].add(sukup)
            if "gl" in r:
                a["g"] |= tyylit_nimesta(r["gl"].lower())
esittajat = collections.defaultdict(set)
for r in tunnetut:
    esittajat[r["s"]].add(r["p"])
for r in tunnetut:
    k = qnimi.get(r["p"].rsplit("/", 1)[1])
    n = r.get("en") or r.get("mul") or r.get("fi")
    if not n or k not in art:
        continue
    maara = len(esittajat[r["s"]])
    al = [r["fi"]] if r.get("fi") and r["fi"] != n else []
    es = ("espanja",) if r.get("lang", "").endswith("/Q1321") else ()
    ehdokkaat.append((k, n, min(0.8, 0.05 + int(r["sl"]) / 40) / (1 if maara < 3 else maara), al, es))

LISTATAGI = {"metalli": "g-metal", "hiphop": "g-rap", "punk": "g-punk", "country": "g-country", "reggae": "g-reggae",
             "kpop": "g-kpop", "soul": "g-soul", "disko": "g-disko", "elektroninen": "g-edm", "dj": "g-edm",
             "eurodance": "g-edm", "hardrock": "g-hardrock", "grunge": "g-rock", "britpop": "g-rock",
             "vaihtoehtorock": "g-rock", "progerock": "g-rock", "glamrock": "g-rock", "poikabandit": "g-poika",
             "tyttobandit": "g-tytto", "tanssipop": "g-pop", "latino": "latino"}
for nimi, tagi in LISTATAGI.items():
    for r in TYYLIT["tyylit-artistit-" + nimi]:
        k = nrm(r["n"])
        if k in art:
            art[k]["g"].add(tagi)
            if tagi == "g-hardrock":
                art[k]["g"].add("g-rock")

POIKA = """Backstreet Boys,*NSYNC,NSYNC,One Direction,Take That,Westlife,Boyzone,New Kids on the Block,Jonas Brothers,BTS,Five,Blue,East 17,
Boyz II Men,The Jackson 5,Caught in the Act,98 Degrees,Hanson,A1,US5,CNCO,Stray Kids,Seventeen,Exo,Why Don't We,The Wanted,JLS,
Busted,McFly,O-Town,LFO,Menudo,New Edition,The Osmonds,Bros,5 Seconds of Summer,The Vamps,Big Time Rush,Enhypen"""
TYTTO = """Spice Girls,Destiny's Child,Little Mix,The Pussycat Dolls,Sugababes,All Saints,Girls Aloud,TLC,Bananarama,The Supremes,
Blackpink,Twice,Fifth Harmony,t.A.T.u.,Atomic Kitten,En Vogue,Salt-N-Pepa,The Bangles,Wilson Phillips,The Saturdays,NewJeans,
Katseye,Las Ketchup,B*Witched,Eternal,The Ronettes,The Shirelles,Sister Sledge,The Pointer Sisters,Girls' Generation,Aespa,Le Sserafim"""
for lista, tagi, vastatagi in ((POIKA, "g-poika", "g-tytto"), (TYTTO, "g-tytto", "g-poika")):
    for n in lista.replace("\n", "").split(","):
        if nrm(n) in art:
            art[nrm(n)]["g"].add(tagi)
            art[nrm(n)]["g"].discard(vastatagi)
# yksittäiset henkilöt eivät ole bändejä
for a in art.values():
    if a["t"] & {"mies", "nainen"} and "yhtye" not in a["t"]:
        a["g"] -= {"g-poika", "g-tytto"}

# Tunnetuimpien artistien tyylit käsin: lähteiden tyylitagit ovat liian laveita ja
# toisivat esim. The Beatlesin biisit hard rockiin
for nimi, tyylit_ in json.loads(Path(__file__).with_name("ulkom_tyylit.json").read_text()).items():
    a = art.get(nrm(nimi))
    if a:
        a["g"] = {"g-" + x for x in tyylit_.split()} | (a["g"] & {"g-poika", "g-tytto", "latino"})
for nimi, pois in (("Frank Sinatra", "Q38"), ("Michael Bublé", "Q38"), ("Avril Lavigne", "Q142")):
    art[nrm(nimi)]["t"] -= {pois}

# ---------------------------------------------------------------- biisit

BM = lue("kerays/biisit-maailma.json")
TUTUT = lue("kerays/tutut.json")
KAT = json.loads((HAK.parents[1] / "katalogi.json").read_text())


def tunniste(nimi):
    t = nrm(nimi).replace(" ", "-")
    if len(t) > 32:
        t = t[:32].rsplit("-", 1)[0]
    return t


slug = {}
for k, a in sorted(art.items(), key=lambda kv: -kv[1]["fame"]):
    slug.setdefault(tunniste(k), k)
slug.update({"2pac": "tupac shakur" if "tupac shakur" in art else "2pac", "daft-punk-pharrell-williams-j": "daft punk"})

for data in (BM, TUTUT):
    for q in data["kysymykset"]:
        lid = q["l"]
        if "albumi" in q["k"] or "albumit" in lid or q.get("albumi"):
            continue
        k = slug.get(re.match(r"(?:bm-|tutut-)?(?:biisit-)?(.+)", lid).group(1))
        if not k:
            continue
        rivit = data["listat"][lid]
        huippu = max(r["s"] for r in rivit)
        for r in rivit:
            ehdokkaat.append((k, r["n"], (r["s"] / huippu) ** 0.9, r.get("a", []), ()))
kattier = {}
for x in KAT:
    k = nrm(x["artist"])
    if k in art:
        ehdokkaat.append((k, x["title"], 0.5, [], ()))
        kattier[(k, nrm(x["title"]))] = {1: 2.5, 2: 1.8, 3: 1.4}.get(x.get("tier"), 1.2)

# iTunes-vastaukset välimuistista (pitkä häntä)
for p in glob.glob(os.path.join(wd.VM, "*.json")):
    with open(p) as f:
        s = f.read()
    if '"trackName"' not in s:
        continue
    for r in json.loads(s).get("results", []):
        k = nrm(r.get("artistName", ""))
        if k in art and r.get("kind") == "song" and r.get("trackName"):
            ehdokkaat.append((k, r["trackName"], 0.04, [], ()))

ROSKA = re.compile(r"\b(remix|commentary|karaoke|instrumental|interview|medley|megamix|intro|outro|skit|interlude)\b", re.I)
LISAKE = re.compile(r"\s*[\(\[][^)\]]*\b(feat|ft\.|with|remaster|live|version|edit|mix|mono|stereo|soundtrack|from|bonus|demo|"
                    r"acoustic|radio|single|album|song)\b[^)\]]*[\)\]]|\s+-\s+[^-]*\b(remaster(ed)?|live|version|edit|mix|mono|"
                    r"stereo|from|bonus|demo|soundtrack)\b.*$", re.I)


def siisti(t):
    t = re.sub(r"\s*\([^)]*\b(song|single)\)$", "", t)
    u = LISAKE.sub("", t).strip(" *")
    return u or t


ES_SANA = set("el la los las que mi tu amor corazon vida noche quiero como por para una con sin eres bonita loca loco baila "
              "bailando nina chica yo te eso esta donde cuando siempre nada todo dame mas fuego playa sol luna beso "
              "besos cancion mujer hombre dia".split())


def espanjaa(n):
    w = nrm(n).split()
    h = sum(x in ES_SANA for x in w)
    return bool(re.search("[ñ¿¡]", n.lower())) or h >= 2 or (h >= 1 and bool(re.search("[áíóú]", n.lower())))


hitit = {nrm(r["n"]): r["s"] for r in lue("kerays/hitit.json")["listat"]["hitit-biisit"] if "ulko" in r.get("t", [])}
versiot = collections.defaultdict(list)  # nimiavain -> [(s, nimi, tagit, aliakset)]


def lisaa(k, nimi, p, al, lisat):
    if ROSKA.search(nimi):
        return
    n = siisti(nimi)
    key = nrm(n)
    if not key or len(n) > 90 or re.fullmatch(r"Q\d+", n):
        return
    a = art[k]
    s = (10 + a["fame"]) * p * kattier.get((k, key), 1.0)
    t = {"ulk"} | {MAAT_TAGI[x] for x in a["t"] if x in MAAT_TAGI} | (a["g"] - {"latino"})
    t |= set(lisat)
    if (a["t"] & ESPANJA_MAAT or "latino" in a["g"]) and espanjaa(n):
        t.add("espanja")
    al = list(al) + ([nimi] if nimi != n else [])
    m = re.sub(r"\s*\([^)]*\)", "", n).strip()
    if m and nrm(m) != key:
        al.append(m)
    versiot[key].append((s, n, t, al, k))


for k, n, p, al, lisat in ehdokkaat:
    lisaa(k, n, p, al, lisat)

# Käsin: ilmeiset tunnetut biisit, jotka puuttuivat lähteistä tai tyyliltä (esittäjä, nimi, tagit)
for esittaja, nimi, tagit_ in [
        ("Lynyrd Skynyrd", "Sweet Home Alabama", "c-us g-rock g-hardrock g-country"), ("UB40", "Red Red Wine", "c-uk g-reggae g-pop"),
        ("UB40", "Can't Help Falling In Love", "c-uk g-reggae"), ("Hank Williams", "Jambalaya", "c-us g-country"),
        ("Darius Rucker", "Wagon Wheel", "c-us g-country"), ("Beyoncé", "Texas Hold 'Em", "c-us g-country"),
        ("Joe Dassin", "Aux Champs-Élysées", "c-fr g-pop"), ("Stray Kids", "God's Menu", "g-kpop g-poika"),
        ("Sugababes", "Freak Like Me", "c-uk g-tytto g-pop"), ("The Emotions", "Best of My Love", "c-us g-disko g-soul"),
        ("Labelle", "Lady Marmalade", "c-us g-disko g-soul g-tytto"),
        ("McFadden & Whitehead", "Ain't No Stoppin' Us Now", "c-us g-disko g-soul"),
        ("Cheryl Lynn", "Got to Be Real", "c-us g-disko g-soul"), ("Althea & Donna", "Uptown Top Ranking", "g-reggae"),
        ("Diana King", "Shy Guy", "g-reggae g-pop"), ("Chaka Demus & Pliers", "Murder She Wrote", "g-reggae"),
        ("Pato Banton", "Baby Come Back", "c-uk g-reggae"), ("Shabba Ranks", "Mr. Loverman", "g-reggae"),
        ("Laid Back", "Sunshine Reggae", "g-reggae g-pop"), ("Bobby McFerrin", "Don't Worry, Be Happy", "c-us g-reggae g-pop"),
        ("Waylon Jennings", "Mammas Don't Let Your Babies Grow Up to Be Cowboys", "c-us g-country"),
        ("Sam Hunt", "Body Like a Back Road", "c-us g-country"), ("Thomas Rhett", "Die a Happy Man", "c-us g-country"),
        ("George Strait", "Amarillo by Morning", "c-us g-country"),
        ("Charlie Daniels Band", "The Devil Went Down to Georgia", "c-us g-country"),
        ("Lit", "My Own Worst Enemy", "c-us g-punk g-rock"), ("Judas Priest", "Living After Midnight", "c-uk g-metal g-hardrock g-rock"),
        ("Metallica", "Seek & Destroy", "c-us g-metal g-rock"), ("Zombie Nation", "Kernkraft 400", "c-de g-edm"),
        ("Corona", "The Rhythm of the Night", "c-it g-edm g-pop")]:
    key = nrm(nimi)
    a = art.get(nrm(esittaja), {"fame": 30})
    versiot[key].append(((10 + a["fame"]) * 0.5, nimi, {"ulk"} | set(tagit_.split()), [], nrm(esittaja)))
for nimi, alias in [("Seek & Destroy", "Seek and Destroy"), ("Bring Me to Life", "Wake Me Up Inside"),
                    ("The Rhythm of the Night", "Rhythm of the Night"), ("The Devil Went Down to Georgia", "Devil Went Down to Georgia"),
                    ("Mr. Loverman", "Mr. Lover Man"), ("Y.M.C.A.", "YMCA")]:
    for v in versiot.get(nrm(nimi), []):
        v[3].append(alias)

KASIN = json.loads((Path(__file__).with_name("ulkom_karki.json")).read_text())
for n in KASIN.get("espanjankielinen", []):
    versiot[nrm(n)] = [(x, y, t | {"espanja"}, al, z) for x, y, t, al, z in versiot.get(nrm(n), [])]
for n in ["Beautiful Liar", "She Wolf", "Can't Remember to Forget You", "Did It Again", "The One", "Illegal", "Objection",
          "Don't Bother", "Give It Up to Me", "Dai Dai", "Love Don't Cost a Thing", "Gypsy", "I Like It"]:
    if n != "I Like It":
        versiot[nrm(n)] = [(x, y, t - {"espanja"}, al, z) for x, y, t, al, z in versiot.get(nrm(n), [])]
parhaat = {k: max(v, key=lambda x: x[0]) for k, v in versiot.items() if v}


def kokoa(tagi):
    """Lista yhden tagin biiseistä: suosio vain tagin täyttävistä esityksistä."""
    out = {}
    for key, v in versiot.items():
        sop = [x for x in v if tagi is None or tagi in x[2]]
        if not sop:
            continue
        s, n = max(sop, key=lambda x: x[0])[:2]
        h = hitit.get(key)
        if h and s >= 0.3 * parhaat[key][0]:
            s *= 1 + min(h, 800) / 400
        al = {}
        for x in sop:
            for y in x[3]:
                if nrm(y) != key:
                    al[nrm(y)] = y
        out[key] = {"n": n, "s": s}
        if al:
            out[key]["a"] = list(al.values())[:5]
    return out


def karkeen(out, nimet, lid):
    huippu = max(r["s"] for r in out.values())
    for i, n in enumerate(nimet):
        r = out.get(nrm(n))
        if r:
            r["s"] = huippu * (1.6 - i * 0.02)
        else:
            print("kärki puuttuu:", lid, n)


def rivit_listaksi(out):
    for key, r in out.items():
        al = {nrm(y): y for y in r.get("a", [])}
        if "." in r["n"]:
            al[nrm(r["n"].replace(".", ""))] = r["n"].replace(".", "")
        al = [v for n, v in al.items() if n not in out]
        r.pop("a", None)
        if al:
            r["a"] = al
        r["s"] = round(max(r["s"], 0.001), 4)
    return sorted(out.values(), key=lambda x: (-x["s"], x["n"]))


rivit = kokoa(None)
listat = {}

# ---------------------------------------------------------------- Grammy-voittajat


def linkkiteksti(s):
    return re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", s)


def lainaukset(s):
    s = re.sub(r"<ref[^>]*/>|<ref.*?</ref>|<!--.*?-->", "", s, flags=re.S)
    return [x.strip(" '") for x in re.findall(r'"\s*\'*(\[\[[^\]]+\]\]|[^"\n|{}<>=\[\]]{2,80}?)\'*\s*"', s)]


def biisirivit(nimet, taka):
    out = {}
    for n in nimet:
        n = siisti(linkkiteksti(n).strip("\"' "))
        key = nrm(n)
        if not key:
            continue
        x = dict(rivit[key]) if key in rivit else {"n": n, "s": taka}
        x["s"] = round(x["s"], 3)
        lyhyt = re.sub(r"\s*\([^)]*\)", "", x["n"]).strip()
        x["a"] = sorted(set(x.get("a", [])) | {y for y in (lyhyt, x["n"].replace(".", "")) if nrm(y) and nrm(y) != key})
        if not x["a"]:
            del x["a"]
        out[key] = x
    return sorted(out.values(), key=lambda x: (-x["s"], x["n"]))


grammy = []
PAAPALKINNOT = set()
for g in ["Record of the Year", "Song of the Year", "Best Pop Solo Performance", "Best Pop Duo/Group Performance",
          "Best Female Pop Vocal Performance", "Best Male Pop Vocal Performance",
          "Best Pop Performance by a Duo or Group with Vocals", "Best Rock Song", "Best Rock Performance", "Best Rap Song",
          "Best Rap Performance", "Best Melodic Rap Performance", "Best R&B Song", "Best R&B Performance",
          "Best Country Song", "Best Dance Recording", "Best Metal Performance", "Best Hard Rock Performance",
          "Best Female Rock Vocal Performance", "Best Male Rock Vocal Performance", "Best Female R&B Vocal Performance",
          "Best Male R&B Vocal Performance"]:
    ennen = len(grammy)
    sivu = wiki("Grammy Award for " + g)
    varitetty = "FAEB86" in sivu.upper()
    for lohko in re.split(r"\n\|-", sivu):
        if varitetty and re.search("FAEB86", lohko, re.I):
            pass
        elif not varitetty and re.search(r"scope=.{0,6}row.{0,60}Grammy", lohko):
            lohko = re.split(r"\n\*|smalldiv", lohko)[0]
        else:
            continue
        lohko = re.sub(r"<ref[^>]*/>|<ref.*?</ref>", "", lohko, flags=re.S)
        lohko = re.sub(r"[\w-]+\s*=\s*('\'row'\'|\"[^\"\n]*\")", "", lohko)
        q = lainaukset(lohko)
        if q:
            grammy.append(q[0])
            if g in ("Record of the Year", "Song of the Year"):
                PAAPALKINNOT.add(nrm(siisti(linkkiteksti(q[0]).strip("\"' "))))
    print("grammy", g, len(grammy) - ennen)
g_rivit = biisirivit(grammy, 15)
# samannimiset tunnetut biisit eivät saa nostaa vähän tunnettua voittajaa kärkeen
TUNNETUT = [nrm(n) for n in KASIN["grammybiisi"]]
for r in g_rivit:
    k = nrm(r["n"])
    if k in TUNNETUT:
        r["s"] = round(10000 - 100 * TUNNETUT.index(k), 3)
    elif k in PAAPALKINNOT:
        r["s"] = round(100 + min(r["s"], 3000) / 10, 3)
    else:
        r["s"] = round(min(r["s"], 3000) / 40 + 1, 3)
for n in KASIN["grammybiisi"]:
    if nrm(n) not in {nrm(r["n"]) for r in g_rivit}:
        print("kärki puuttuu: grammy", n)
listat["ulkom-grammy"] = sorted(g_rivit, key=lambda x: (-x["s"], x["n"]))

# ---------------------------------------------------------------- artistilistat


def artistirivit(nimet):
    out = {}
    for n in nimet:
        key = nrm(n)
        if not key:
            continue
        a = art.get(key) or art.get(re.sub(r"^the ", "", key)) or {"fame": 5}
        al = [n[4:]] if n.startswith("The ") else []
        if n == "Tom Petty and the Heartbreakers":
            al.append("Tom Petty")
        x = {"n": n, "s": round(a["fame"] + 5 + len(out) % 97 / 1000, 3)}
        if al:
            x["a"] = al
        out[key] = x
    return sorted(out.values(), key=lambda x: (-x["s"], x["n"]))


sb = []
s = wiki("List of Super Bowl halftime shows")
EI_SB = re.compile(r"band|university|college|high school|drill|team|choir|chorus|singers|marching|orchestra|ensemble|"
                   r"dancers|corps|state|disney|cheer|flag|up with people|skaters|pipers|nation|academy", re.I)
for taulu in re.findall(r"\{\|\s*class=\"wikitable.*?\n\|\}", s, flags=re.S):
    if "Performers who have" in taulu or "Location" not in taulu:
        continue
    for lohko in re.split(r"\n\|-", taulu):
        lohko = re.sub(r"<ref[^>]*/>|<ref.*?</ref>|<!--.*?-->", "", lohko, flags=re.S)
        lohko = re.split(r"smalldiv|\n\*\s*\"|Medley", lohko)[0]
        m = re.search(r"\[\[(19|20)\d\d NFL season.*?\n\|", lohko, flags=re.S)
        if not m:
            continue
        loput = lohko[m.end():].split("\n|", 1)
        for x in re.findall(r"\[\[([^\]]+)\]\]", loput[-1]):
            n = re.sub(r"\s*\([^)]*\)$", "", x.split("|")[-1])
            if not EI_SB.search(n):
                sb.append(n)
sb = [n for n in sb if nrm(n) in art or nrm(n.replace("The ", "")) in art]
listat["ulkom-superbowl"] = artistirivit(sb)
print("SB", [r["n"] for r in listat["ulkom-superbowl"]])

rh = []
s = wiki("List of Rock and Roll Hall of Fame inductees")
s = s[s.find("=== Performers ==="):s.find("===Early influence")]
for lohko in re.split(r"\n\|-", s):
    solut = [x for x in re.split(r"\n\s*[|!]", lohko)]
    for i, c in enumerate(solut[:-1]):
        if "[[File:" in c or "[[Image:" in c:
            n = solut[i + 1]
            m = re.search(r"\{\{sortname\|([^|}]*)\|([^|}]*)", n)
            if m:
                rh.append((m.group(1) + " " + m.group(2)).strip())
                break
            m = re.search(r"\{\{sort\|[^|]*\|(.*)\}\}", n)
            n = m.group(1) if m else n
            m = re.search(r"\[\[([^\]]+)\]\]", n)
            if m:
                rh.append(re.sub(r"\s*\([^)]*\)$", "", m.group(1).split("|")[-1]))
            break
listat["ulkom-rockhall"] = artistirivit(rh)

kuolleet = []
for r in lue("kerays/ihmiset.json")["listat"]["ihmiset-kuolleet"]:
    if {"ulk", "mies", "laulaja"} <= set(r["t"]) and "suomi" not in r["t"]:
        x = {"n": r["n"], "s": r["s"]}
        if r["n"] == "Tupac Shakur":
            r = dict(r, a=r.get("a", []) + ["2Pac", "Tupac"])
        if r.get("a"):
            x["a"] = r["a"]
        kuolleet.append(x)
listat["ulkom-kuolleet-mieslaulajat"] = kuolleet

# ---------------------------------------------------------------- kysymykset

kys = []


def kysymys(i, k, l, vajaa=True):
    q = {"id": "ulkom-" + i, "k": k, "l": l, "p": "maailma"}
    if vajaa:
        q["vajaa"] = True
    n = len(listat[l])
    if n >= 30:
        kys.append(q)
    else:
        print("liian vähän:", q["id"], n)


for i, k, t in [
    ("brittibiisi", "Nimeä brittiläisen artistin tai yhtyeen biisi", "c-uk"),
    ("usa-biisi", "Nimeä yhdysvaltalaisen artistin tai yhtyeen biisi", "c-us"),
    ("norja-biisi", "Nimeä norjalaisen artistin tai yhtyeen biisi", "c-no"),
    ("saksa-biisi", "Nimeä saksalaisen artistin tai yhtyeen biisi", "c-de"),
    ("kanada-biisi", "Nimeä kanadalaisen artistin tai yhtyeen biisi", "c-ca"),
    ("australia-biisi", "Nimeä australialaisen artistin tai yhtyeen biisi", "c-au"),
    ("irlanti-biisi", "Nimeä irlantilaisen artistin tai yhtyeen biisi", "c-ie"),
    ("ranska-biisi", "Nimeä ranskalaisen artistin tai yhtyeen biisi", "c-fr"),
    ("italia-biisi", "Nimeä italialaisen artistin tai yhtyeen biisi", "c-it"),
    ("rapbiisi", "Nimeä ulkomainen rap-biisi", "g-rap"),
    ("rockbiisi", "Nimeä ulkomainen rockbiisi", "g-rock"),
    ("metallibiisi", "Nimeä ulkomainen metallibiisi", "g-metal"),
    ("popbiisi", "Nimeä ulkomainen popbiisi", "g-pop"),
    ("tanssibiisi", "Nimeä ulkomainen tanssi- tai elektrobiisi", "g-edm"),
    ("diskobiisi", "Nimeä diskobiisi", "g-disko"),
    ("kpop-biisi", "Nimeä K-pop-biisi", "g-kpop"),
    ("reggaebiisi", "Nimeä reggaebiisi", "g-reggae"),
    ("kantribiisi", "Nimeä kantribiisi", "g-country"),
    ("punkbiisi", "Nimeä punkbiisi", "g-punk"),
    ("hardrockbiisi", "Nimeä hard rock -biisi", "g-hardrock"),
    ("soulbiisi", "Nimeä soul- tai R&B-biisi", "g-soul"),
    ("espanjankielinen", "Nimeä espanjankielinen biisi", "espanja"),
    ("poikabandibiisi", "Nimeä poikabändin biisi", "g-poika"),
    ("tyttobandibiisi", "Nimeä tyttöbändin biisi", "g-tytto"),
]:
    lid = "ulkom-" + i
    out = kokoa(t)
    karkeen(out, [n for n in KASIN.get(i, []) if nrm(n) in out or print("kärki puuttuu:", i, n)], lid)
    listat[lid] = rivit_listaksi(out)
    kysymys(i, k, lid)
kysymys("grammybiisi", "Nimeä Grammy-palkittu biisi", "ulkom-grammy")
kysymys("superbowl", "Nimeä Super Bowlin väliaikashow'ssa esiintynyt artisti tai yhtye", "ulkom-superbowl", vajaa=False)
kysymys("rockhall", "Nimeä Rock and Roll Hall of Famen jäsen", "ulkom-rockhall", vajaa=False)
kysymys("kuollut-mieslaulaja", "Nimeä edesmennyt ulkomainen mieslaulaja", "ulkom-kuolleet-mieslaulajat")

d = {"aihe": "ulkom",
     "lahteet": ["data/kerays/maat.json, tyylit-artistit.json, biisit-maailma.json, tutut.json, hitit.json, ihmiset.json",
                 "HittiSpotin katalogi.json", "iTunes-vastaukset välimuistista", "Wikidata SPARQL (P175, P136, P407)",
                 "en.wikipedia: Grammy-palkintosivut, List of Super Bowl halftime shows, "
                 "List of Rock and Roll Hall of Fame inductees"],
     "listat": listat, "kysymykset": kys}
tmp = str(ULOS) + ".tmp"
json.dump(d, open(tmp, "w"), ensure_ascii=False, separators=(",", ":"))
os.replace(tmp, ULOS)
print({k: len(v) for k, v in listat.items()}, len(kys))
