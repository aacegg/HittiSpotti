"""Albumit yleisillä kysymyksillä ("Nimeä suomalainen 1980-luvun albumi").

    python3 scripts/harvinainen/kerays/levyt.py

Lähteet: Wikidata (albumit, joilla on vähintään 2 kieliversiota, sekä kaikki
suomalaisten esittäjien albumit), MusicBrainz (Suomessa julkaistut ja
suomenkieliset albumit), iTunes-välimuisti ja valmiit keruutiedostot.
Haut tallentuvat välimuistiin, joten uusinta-ajo ei hae uudestaan.
"""
import glob, json, os, re, sys, time, unicodedata, urllib.parse, urllib.request, collections

H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, H)
import wd  # noqa: E402
P = os.path.join(H, "data", "kerays")

LUOKAT = {"Q482994": "", "Q209939": "live", "Q222910": "kokoelma", "Q4176708": "soundtrack",
          "Q208569": "", "Q963099": "live", "Q10590726": "", "Q24672043": "soundtrack"}


def paloina(x, n):
    x = list(x)
    for i in range(0, len(x), n):
        yield x[i:i + n]


def q(uri):
    return uri.rsplit("/", 1)[-1]


def wikidata():
    albumit = {}
    for c, tyyppi in LUOKAT.items():
        for r in wd.sparql(f"SELECT ?a ?s WHERE {{ ?a wdt:P31 wd:{c}; wikibase:sitelinks ?s. FILTER(?s>=2) }}"):
            a = albumit.setdefault(q(r["a"]), {"s": int(r["s"]), "tyyppi": set()})
            a["tyyppi"].add(tyyppi)
        print(c, len(albumit), flush=True)
    for maa in ("?p wdt:P495 wd:Q33.", "?p wdt:P27 wd:Q33.", "?p wdt:P740/wdt:P17 wd:Q33."):
        for r in wd.sparql(f"SELECT ?a ?s WHERE {{ {maa} ?a wdt:P175 ?p; wdt:P31 ?c; wikibase:sitelinks ?s. "
                           f"VALUES ?c {{ {' '.join('wd:' + c for c in LUOKAT)} }} }}"):
            albumit.setdefault(q(r["a"]), {"s": int(r["s"]), "tyyppi": set()})["fi"] = True
        print("fi", sum(1 for a in albumit.values() if a.get("fi")), flush=True)
    # Perustiedot erissä
    n = 0
    for era in paloina(sorted(albumit), 400):
        v = " ".join("wd:" + i for i in era)
        for r in wd.sparql("SELECT ?a ?fi ?en ?mul ?p ?d ?g ?f ?c WHERE { VALUES ?a { %s } "
                           "OPTIONAL{?a rdfs:label ?fi FILTER(LANG(?fi)='fi')} OPTIONAL{?a rdfs:label ?en FILTER(LANG(?en)='en')} "
                           "OPTIONAL{?a rdfs:label ?mul FILTER(LANG(?mul)='mul')} "
                           "OPTIONAL{?a wdt:P175 ?p} OPTIONAL{?a wdt:P577 ?d} OPTIONAL{?a wdt:P136 ?g} "
                           "OPTIONAL{?a wdt:P7937 ?f} OPTIONAL{?a wdt:P31 ?c} }" % v):
            a = albumit[q(r["a"])]
            for k in ("fi", "en", "mul"):
                if k in r:
                    a["n" + k] = r[k]
            for k in ("p", "g", "f", "c"):
                if k in r:
                    a.setdefault(k, set()).add(q(r[k]))
            if "d" in r and r["d"][:4].isdigit():
                a["v"] = min(a.get("v", 9999), int(r["d"][:4]))
        n += len(era)
        if n % 8000 == 0:
            print("tiedot", n, flush=True)
    esittajat = {}
    for era in paloina(sorted({p for a in albumit.values() for p in a.get("p", ())}), 400):
        v = " ".join("wd:" + i for i in era)
        for r in wd.sparql("SELECT ?p ?fi ?en ?mul ?m ?i ?g WHERE { VALUES ?p { %s } "
                           "OPTIONAL{?p rdfs:label ?fi FILTER(LANG(?fi)='fi')} OPTIONAL{?p rdfs:label ?en FILTER(LANG(?en)='en')} "
                           "OPTIONAL{?p rdfs:label ?mul FILTER(LANG(?mul)='mul')} "
                           "OPTIONAL{?p wdt:P495|wdt:P27|(wdt:P740/wdt:P17) ?m} OPTIONAL{?p wdt:P31 ?i} OPTIONAL{?p wdt:P136 ?g} }" % v):
            e = esittajat.setdefault(q(r["p"]), {"nimet": set(), "m": set(), "i": set(), "g": set()})
            for k in ("fi", "en", "mul"):
                if k in r:
                    e["nimet"].add(r[k])
            for k in ("m", "i", "g"):
                if k in r:
                    e[k].add(q(r[k]))
    genret = {}
    idt = {g for x in list(albumit.values()) + list(esittajat.values()) for g in x.get("g", ())}
    for era in paloina(sorted(idt), 400):
        for r in wd.sparql("SELECT ?g ?l WHERE { VALUES ?g { %s } ?g rdfs:label ?l FILTER(LANG(?l)='en') }"
                           % " ".join("wd:" + i for i in era)):
            genret[q(r["g"])] = r["l"].lower()
    return albumit, esittajat, genret


def mb_hae(u):
    """Välimuistin kautta; MusicBrainzin ruuhkassa (503) uusi yritys pian."""
    d = mb_valimuistista(u)
    if d is not None:
        return d
    for _ in range(60):
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "HittiSpotti/1.0 (musiikkivisa)"})
            with urllib.request.urlopen(req, timeout=60) as r:
                d = json.load(r)
            p = os.path.join(wd.VM, wd.hashlib.sha1(u.encode()).hexdigest() + ".json")
            json.dump(d, open(p, "w"))
            time.sleep(1.1)
            return d
        except Exception:
            time.sleep(3)
    print("ohitettu", u, flush=True)


def mb_url(haku, off):
    return "https://musicbrainz.org/ws/2/release?" + urllib.parse.urlencode(
        {"query": haku, "limit": 100, "offset": off, "fmt": "json"})


# MusicBrainzin haku antaa enintään 500 tulosta, joten suomenkieliset albumit
# haetaan vuosi kerrallaan (joka vuonna alle 500).
MB_PERUS = "lang:fin AND primarytype:album AND status:official AND date:{}"
MB_VUODET = range(1965, 2027)


def mb_kaikki(lue):
    """Ensin jokaisen vuoden 1. sivu, sitten 2. jne., niin keskeytynytkin haku kattaa kaikki vuodet."""
    maarat = {}
    for off in range(0, 500, 100):
        for y in MB_VUODET:
            if off and off >= maarat.get(y, 0):
                continue
            d = lue(mb_url(MB_PERUS.format(y), off))
            if d is None:
                continue
            maarat[y] = d.get("count", 0)
            yield from d.get("releases", [])


def mb_valimuistista(u):
    p = os.path.join(wd.VM, wd.hashlib.sha1(u.encode()).hexdigest() + ".json")
    return json.load(open(p)) if os.path.exists(p) else None


# ---------- Koonti ----------

def nrm(s):
    s = unicodedata.normalize("NFD", str(s).lower().replace("&", " ja "))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def anrm(s):
    return re.sub(r"^the ", "", nrm(s))


LISAOSA = re.compile(r"\s*[\(\[][^\)\]]*(remaster|deluxe|edition|version|expanded|anniversary|bonus|mono|stereo|"
                     r"painos|juhla|reissue|remix|special|collector|explicit|tour|international)[^\)\]]*[\)\]]"
                     r"|\s+-\s+(single|ep|remastered.*|deluxe.*)$", re.I)


def siisti(t):
    t = re.sub(r"\s+", " ", t.replace("\u2019", "'").replace("\u2010", "-")).strip()
    while True:
        u = LISAOSA.sub("", t).strip()
        if u == t or not u:
            return t
        t = u


VARIT_FI = re.compile(r"\b(musta(?!ng)|mustat\b|mustan|valkoi|valko|punai|punert|sini(?!kk|a\b)|vihre|keltai|kelta\b|harmaa|"
                      r"ruskea|oranssi|pinkki|violet|turkoosi|purppura)")
VARIT_EN = re.compile(r"\b(black|white|red|blue|blues\b(?!)|green|yellow|purple|pink|grey|gray|orange|brown|violet|scarlet|crimson|"
                      r"musta|valkoinen|punainen|sininen|keltainen|vihre[aä])\b")
LUKU = re.compile(r"\d|\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|hundred|thousand|million|"
                  r"yksi|kaksi|kolme|nelja|viisi|kuusi|seitseman|kahdeksan|yhdeksan|kymmenen|sata|tuhat|miljoona|"
                  r"ii|iii|iv|vii|viii|ix|xi|xii)\b")
KOKOELMA = re.compile(r"\bgreatest hits\b|\bbest of\b|\bvery best\b|\bparhaat\b|suurimmat hitit|\bkokoelma|\banthology\b|"
                      r"\bcollection\b|\bsuosikit\b|\bkaikki hitit\b|\bsingles\b|20 suosikkia|\bhitit\b|\bgold\b", re.I)
LIVE = re.compile(r"\blive\b|\bunplugged\b|\bin concert\b|\bkonsertti", re.I)
OST = re.compile(r"soundtrack|original motion picture|music from the (motion|film)|elokuvan musiikki", re.I)
OSTHANTA = re.compile(r"\s*(:|\(|\[| [-–—] )[^:\(\[]*(soundtrack|sound track|motion picture|music from|original score)"
                      r".*$|\s+(original )?(motion picture )?soundtrack$", re.I)
ROSKA = re.compile(r"\bkaraoke\b|\btribute to\b|\b(single|ep)$|ringtone", re.I)


def lue_itunes(polku):
    with open(polku, encoding="utf-8", errors="ignore") as f:
        alku = f.read(400)
        if "resultCount" not in alku:
            return []
        try:
            d = json.loads(alku + f.read())
        except ValueError:
            return []
    out = []
    for r in d.get("results", []):
        c, a = r.get("collectionName"), r.get("collectionArtistName") or r.get("artistName")
        if not c or not a or (r.get("trackCount") or 0) < 7 or r.get("kind", "song") != "song":
            continue
        pvm = r.get("releaseDate")
        out.append((a, c, int(pvm[:4]) if pvm else None, r.get("primaryGenreName") or "",
                    r.get("wrapperType") == "collection"))
    return out


A = {}          # (artisti, levy) -> tietue
FIA = {}        # suomalainen artisti -> yhtye (True/False/None)
ULA = {}        # ulkomainen artisti -> yhtye
METALLI = set()  # metalliartistit


def lisaa(artisti, nimi, vuosi=None, lahde=0, suomi=None, yhtye=None, tyyppi=(), alias=(), suosio=0.0):
    nimi = siisti({"÷": "Divide", "×": "x", "+": "Plus", "=": "Equals"}.get(nimi, nimi))
    pitka = None
    m = OSTHANTA.search(nimi)
    if m and nrm(nimi[:m.start()]):
        pitka, nimi = nimi, nimi[:m.start()].strip()
        tyyppi = set(tyyppi) | {"soundtrack"}
        alias = set(alias) | {pitka}
    k = (anrm(artisti or ""), nrm(nimi))
    if not k[1] or len(nimi) > 90 or ROSKA.search(nimi) or re.fullmatch(r"Q\d+", nimi):
        return
    r = A.setdefault(k, {"n": nimi, "a": set(), "v": None, "l": 9, "fi": None, "y": None, "t": set(), "s": 0.0,
                         "artisti": artisti})
    if "&" in nimi:
        alias = set(alias) | {nimi.replace("&", "and")}
    if vuosi and 1940 <= vuosi <= 2026 and (lahde < r["l"] or lahde == r["l"] and vuosi < r["v"]):
        r["v"], r["l"] = vuosi, lahde
    if suomi is None:
        suomi = True if k[0] in FIA else False if k[0] in ULA else None
    if suomi:
        r["fi"] = True
    elif r["fi"] is None:
        r["fi"] = suomi
    if yhtye is None:
        yhtye = FIA.get(k[0]) if k[0] in FIA else ULA.get(k[0])
    if yhtye is not None and r["y"] is None:
        r["y"] = yhtye
    r["t"].update(x for x in tyyppi if x)
    r["a"].update(alias)
    r["s"] = max(r["s"], suosio)


def artistit(wd_albumit, wd_es, genret):
    for p, e in wd_es.items():
        yhtye = (False if "Q5" in e["i"] else True) if e["i"] else None
        fi = "Q33" in e["m"]
        metal = sum("metal" in genret.get(g, "") for g in e["g"]) * 3 >= len(e["g"]) > 0
        for n in e["nimet"]:
            if fi:
                FIA.setdefault(anrm(n), yhtye)
            elif e["m"]:
                ULA.setdefault(anrm(n), yhtye)
            if metal:
                METALLI.add(anrm(n))
    for f in glob.glob(os.path.join(P, "*.json")):
        if f.endswith("levyt.json"):
            continue
        for lid, rivit in json.load(open(f))["listat"].items():
            if "artist" not in lid and "ykkos" not in lid:
                continue
            for r in rivit:
                t = set(r.get("t", []))
                k = anrm(r["n"])
                yhtye = True if "yhtye" in t else False if t & {"mies", "nainen"} else None
                if t & {"suomalainen", "Q33"}:
                    FIA.setdefault(k, yhtye)
                elif "metalli" in lid:
                    pass
                if "g-metal" in t or lid.endswith("-metalli"):
                    METALLI.add(k)
    for x in list(FIA) + list(ULA):
        if not x:
            FIA.pop(x, None), ULA.pop(x, None)


def kerää(wd_albumit, wd_es, genret, ykkoset):
    artistit(wd_albumit, wd_es, genret)
    # Wikidata
    for x in wd_albumit.values():
        es = [wd_es[p] for p in x.get("p", ()) if p in wd_es]
        fi = any("Q33" in e["m"] for e in es) or bool(x.get("fi"))
        suomi = True if fi else False if any(e["m"] for e in es) else None
        e0 = es[0] if es else {"nimet": set(), "i": set()}
        artisti = sorted(e0["nimet"])[0] if e0["nimet"] else ""
        for e in es[:1]:
            for k in e["nimet"]:
                if anrm(k) == nrm(x.get("nen", "")):
                    artisti = k
        yhtye = (False if "Q5" in e0["i"] else True) if e0["i"] else None
        nimi = (x.get("nfi") if fi else None) or x.get("nmul") or x.get("nen") or x.get("nfi")
        if not nimi:
            continue
        alias = {siisti(x[k]) for k in ("nfi", "nen", "nmul") if k in x}
        ty = set(x["tyyppi"])
        for f in x.get("f", set()) | x.get("c", set()):
            ty.add({"Q209939": "live", "Q963099": "live", "Q222910": "kokoelma", "Q4176708": "soundtrack",
                    "Q24672043": "soundtrack"}.get(f, ""))
        g = [genret.get(i, "") for i in x.get("g", ())]
        if anrm(artisti) in METALLI and (not g or any("metal" in i for i in g)):
            ty.add("metalli")
        if any("soundtrack" in i or "film score" in i for i in g):
            ty.add("soundtrack")
        s = x["s"] * (6 if fi else 1)
        lisaa(artisti, nimi, x.get("v"), 0, suomi, yhtye, ty, alias, s)
    # MusicBrainz
    for r in mb_kaikki(mb_valimuistista):
        rg = r.get("release-group", {})
        if rg.get("primary-type") != "Album":
            continue
        ac = r.get("artist-credit") or []
        artisti = ac[0]["name"] if ac else ""
        if artisti == "Various Artists":
            artisti = ""
        ty = {{"Compilation": "kokoelma", "Live": "live", "Soundtrack": "soundtrack"}.get(t, "")
              for t in rg.get("secondary-types", [])}
        if set(rg.get("secondary-types", [])) & {"Interview", "Audiobook", "Spokenword", "DJ-mix", "Demo",
                                                 "Mixtape/Street", "Audio drama"}:
            continue
        d = r.get("date") or ""
        suomi = True
        lisaa(artisti, rg.get("title") or r["title"], int(d[:4]) if d[:4].isdigit() else None, 1, suomi,
              None, ty, (), 2.0)
    # iTunes-välimuisti
    import multiprocessing
    with multiprocessing.Pool(4) as pooli:
        for osa in pooli.imap(lue_itunes, sorted(glob.glob(os.path.join(wd.VM, "*.json"))), chunksize=50):
            for artisti, c, v, g, _ in osa:
                k = anrm(artisti)
                if k not in FIA and k not in ULA:
                    continue
                if re.search(r" - (single|ep)$", c, re.I):
                    continue
                uusinta = re.search(r"remaster|deluxe|anniversary|edition|painos|version", c, re.I) or KOKOELMA.search(c)
                ty = set()
                if "metal" in g.lower() and k in METALLI:
                    ty.add("metalli")
                if g == "Soundtrack":
                    ty.add("soundtrack")
                lisaa(artisti, c, None if uusinta else v, 3, None, None, ty, (), 1.0 if k in FIA else 0.2)
    # Valmiit albumilistat
    for tiedosto, fi in (("biisit-suomi.json", True), ("biisit-maailma.json", False), ("albumit.json", None)):
        for lid, rivit in json.load(open(os.path.join(P, tiedosto)))["listat"].items():
            if "albumit-" not in lid and not lid.startswith("alb-"):
                continue
            artisti = lid.split("albumit-")[-1].removeprefix("alb-").replace("-", " ")
            for r in rivit:
                v = next((int(t[2:]) for t in r.get("t", []) if t.startswith("v-")), None)
                vk = (anrm(artisti), nrm(siisti(r["n"])))
                if vk in A and A[vk]["v"]:
                    v = None
                lisaa(artisti, r["n"], v, 2, fi, None, {"metalli"} if anrm(artisti) in METALLI else (),
                      r.get("a", ()), 3.0)
    # Suomen listaykköset (en.wikipedia)
    for vuosi, teksti in ykkoset.items():
        for rivi in teksti.split("\n"):
            m = re.match(r"\|(?:[^|\[']*\|)?\s*''(.+?)''", rivi)
            if not m:
                continue
            nimi = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", m.group(1)).strip("'")
            nimi = re.sub(r"<.*?>|\{\{.*?\}\}", "", nimi).strip()
            if nimi:
                lisaa("", nimi, None, 5, None, None, {"ykkonen"}, (), 4.0)


# Käsin järjestetty kärki: mitä suomalainen pelaaja keksii ensin (nimi|alias|...).
# Vain järjestys ja aliakset tulevat tästä; rivin on löydyttävä lähteistä.
KARKI_FI = """
Vain elämää|Vain elämää 1
Jumala on dj|Jumala on DJ
Oceanborn
Once
Wishmaster
Imaginaerum
Century Child
Aku Ankka
Valkoinen kupla
Hitit ja hutit
Repullinen hittejä
Kultaiset korvat
Alpha Omega
Kuka teki huorin
Aivan sama
Mustaa kahvia
Kuudes aisti
Sakara
Paranormaali
Jee jee
Pop-uskonto
Arvo
Räjähdysvaara
Dawn
Razorblade Romance
Love Metal
Dark Light
Dead Letters
Into
The Arockalypse|Arockalypse
Hatebreeder
Follow the Reaper
Ecliptica
Silence
Reckoning Night
Matkalla Alaskaan
Perjantai-iltana
Koneeseen kadonnut
Kalevala
Levoton tyttö
Tabu
Kiusaus
Ilmiöitä
Vauhti kiihtyy
Raswaa koneeseen
Harrastelijat
Tie vie
Lintu
Henkilökohtaisesti
Ei milloinkaan
Kiitos ei ole kirosana
Sinulle
Kohta sataa
Maailma on tehty meitä varten
Nostalgia
Kaikki kuvat
Kahdeksas ihme
Rupisia riimejä karmeita tarinoita
Täysin raakileet
Tolerance
Back to Mystery City
Two Steps from the Move
Bangkok Shocks, Saigon Shakes, Hanoi Rocks
"""
KARKI_U = """
Thriller
Nevermind
Back in Black|Back In Black
The Dark Side of the Moon|Dark Side of the Moon
Abbey Road
The Wall|Wall
Bad
21
25
Appetite for Destruction
Metallica|Black Album|The Black Album|Musta albumi
Rumours
Born in the U.S.A.|Born in the USA
A Night at the Opera
Hotel California
Sgt. Pepper's Lonely Hearts Club Band|Sgt. Pepper|Sgt Peppers|Sergeant Pepper
1989
Dangerous
The Beatles|White Album|The White Album|Valkoinen albumi
Master of Puppets
Like a Virgin
Highway to Hell
American Idiot
Led Zeppelin IV|IV|Led Zeppelin 4
Purple Rain
OK Computer
Hybrid Theory
Let It Be
Lemonade
True Blue
Arrival
Joshua Tree|The Joshua Tree
Born This Way
Revolver
Meteora
The Fame
Legend
Gold|Gold: Greatest Hits|ABBA Gold
Greatest Hits
Never Mind the Bollocks, Here's the Sex Pistols|Never Mind the Bollocks|Nevermind the Bollocks
Ten
Dookie
Off the Wall
Jagged Little Pill
Come On Over
Teenage Dream
In Utero
Slippery When Wet
Wish You Were Here
The Number of the Beast|Number of the Beast
Paranoid
Ride the Lightning
The Marshall Mathers LP
The Eminem Show
Fearless
Midnights
Folklore
Californication
(What's the Story) Morning Glory?|Morning Glory|What's the Story Morning Glory
Ziggy Stardust|The Rise and Fall of Ziggy Stardust and the Spiders from Mars
Supernatural
Random Access Memories
Discovery
Use Your Illusion I
Toxicity
Divide
Future Nostalgia
When We All Fall Asleep, Where Do We Go?
MTV Unplugged in New York|Nirvana Unplugged|Unplugged in New York
"""


def tagit(artisti, r):
    """Yhden (artisti, levy) -tietueen tagit."""
    t = set()
    fi = r["fi"]
    if fi is None and artisti in ULA:
        fi = False
    if fi:
        t.add("suomi")
        if r["y"]:
            t.add("suomiyhtye")
    elif fi is False:
        t.add("ulko")
    if r["v"] and 1950 <= r["v"] <= 2029:
        d = r["v"] // 10 * 10
        t.add(f"v-{d}")
        if fi:
            t.add(f"suomi-{d}")
    for tyyppi in r["t"]:
        if tyyppi:
            t.add(tyyppi)
            if tyyppi == "metalli" and fi:
                t.add("suomimetalli")
    if artisti and anrm(r["n"]) == artisti:
        t.add("nimikko")
    return t


# Näin tunnetun levyn (kieliversioita vähintään tämän verran) samannimiset muut levyt
# ja uusintajulkaisut eivät anna riville vuosikymmentä, maata eivätkä lajia.
TUNNETTU = 8


def koonti(wd_albumit, wd_es, genret, ykkoset):
    kerää(wd_albumit, wd_es, genret, ykkoset)
    nimet = collections.defaultdict(list)
    for (artisti, k), r in A.items():
        nimet[k].append((artisti, r))
    kasin = {}
    for lista, siirto, fi in ((KARKI_FI, 0.0, True), (KARKI_U, 0.4, False)):
        for i, rivi in enumerate(lista.strip().split("\n")):
            nimi, *al = rivi.split("|")
            k = next((nrm(c) for c in [nimi] + al if nrm(c) in nimet), None)
            if k is None:
                kasin.setdefault(None, []).append(nimi)
            else:
                kasin.setdefault(k, (nimi, al, 3000 / (i + siirto + 2), fi))
    rivit = {}
    for k, tietueet in nimet.items():
        raaka = lambda x: x[1]["s"] / (6 if x[1]["fi"] and x[1]["l"] == 0 else 1)
        ehdokkaat = tietueet
        if k in kasin:
            fi = kasin[k][3]
            omat = [x for x in tietueet if bool(x[1]["fi"]) == fi and x[0]]
            ehdokkaat = omat or tietueet
        paa_ = max(ehdokkaat, key=raaka)
        tunnettu = k in kasin or raaka(paa_) >= TUNNETTU
        x = rivit[k] = {"n": paa_[1]["n"], "a": {}, "s": 0.0, "t": set()}
        for artisti, r in tietueet:
            if tunnettu and artisti != paa_[0]:
                x["t"] |= {"ykkonen"} & r["t"]
            else:
                x["t"] |= tagit(artisti, r)
            x["s"] = max(x["s"], r["s"])
            for a in sorted(r["a"]) + [r["n"]]:
                if nrm(a) and nrm(a) != nrm(x["n"]):
                    x["a"].setdefault(nrm(a), a)
    for k, x in rivit.items():
        n, t = x["n"], x["t"]
        pelkka = re.sub(r"\s*[\(\[].*?[\)\]]\s*", " ", n).strip() or n
        if nrm(pelkka) != k and nrm(pelkka):
            x["a"].setdefault(nrm(pelkka), pelkka)
        if nrm(n).startswith("the "):
            x["a"].setdefault(k[4:], n[4:])
        m = nrm(pelkka)
        if len(m.split()) == 1 and len(pelkka.split()) == 1:
            t.add("yksisana")
        if LUKU.search(m):
            t.add("numero")
        if VARIT_FI.search(m) and "suomi" in t or VARIT_EN.search(m):
            t.add("vari")
        if KOKOELMA.search(n):
            t.add("kokoelma")
        if LIVE.search(n) and ("live" in t or re.search(r"\blive (at|in|from)\b|unplugged|[\(\-:] ?live|live!?\)?$", n, re.I)):
            t.add("live")
        if OST.search(n):
            t.add("soundtrack")
        x["s"] = round(1 + 25 * x["s"] / (x["s"] + 60), 3)
    for k, x in rivit.items():
        if k in kasin:
            nimi, al, piste, fi = kasin[k]
            x["n"], x["s"] = nimi, round(piste, 2)
            for a in al:
                x["a"].setdefault(nrm(a), a)
            if fi:
                x["t"].discard("ulko")
                x["t"].add("suomi")
                x["t"] |= {f"suomi-{v[2:]}" for v in x["t"] if v.startswith("v-")}
    for k in ("the beatles", "metallica"):
        if k in rivit:
            rivit[k]["t"].add("vari")
    print("kärjestä puuttuu:", kasin.get(None))
    return rivit


def rivilista(rivit):
    out = []
    for k, x in sorted(rivit.items(), key=lambda r: (-r[1]["s"], r[0])):
        o = {"n": x["n"], "s": x["s"], "t": sorted(x["t"])}
        al = [a for n2, a in x["a"].items() if n2 != nrm(x["n"])]
        if al:
            o["a"] = al[:8]
        out.append(o)
    return out


def tyyppilista(rivit, tyyppi):
    """Oma lista ja oma kärkijärjestys live-, kokoelma- ja soundtrack-levyille."""
    osa = {k: {**x, "a": dict(x["a"]), "t": set(x["t"])} for k, x in rivit.items() if tyyppi in x["t"]}
    for x in osa.values():
        x["s"] = min(x["s"], 25.0)
    puuttuu = []
    for i, rivi in enumerate(KARJET[tyyppi].strip().split("\n")):
        nimi, *al = rivi.split("|")
        k = next((nrm(c) for c in [nimi] + al if nrm(c) in rivit), None)
        if k is None:
            puuttuu.append(nimi)
            continue
        x = osa.setdefault(k, {**rivit[k], "a": dict(rivit[k]["a"]), "t": set(rivit[k]["t"])})
        x["n"], x["s"] = nimi, round(3000 / (i + 2), 2)
        x["t"].add(tyyppi)
        if tyyppi == "metalli" and "suomi" in x["t"]:
            x["t"].add("suomimetalli")
        for a in al:
            x["a"].setdefault(nrm(a), a)
    print(tyyppi, "kärjestä puuttuu:", puuttuu)
    return rivilista(osa)


# Käsin tarkistetut tunnetuimmat: levy on varmasti tätä lajia.
KARJET = {
"metalli": """
Metallica|Black Album|The Black Album
Master of Puppets
The Number of the Beast|Number of the Beast
Ride the Lightning
Paranoid
Once
Oceanborn
Wishmaster
Reign in Blood
Toxicity
The Arockalypse|Arockalypse
Kill 'Em All|Kill Em All
...And Justice for All|And Justice for All
Painkiller
Holy Diver
British Steel
Powerslave
Rust in Peace
Iowa
Hatebreeder
Ecliptica
Mutter
Vulgar Display of Power
Black Sabbath
Appetite for Destruction
""",
"live": """
MTV Unplugged in New York|Unplugged in New York|Nirvana Unplugged
Live at Wembley '86|Live at Wembley|Queen Live at Wembley
Unplugged|MTV Unplugged
Made in Japan
Live at Pompeii
Alive!
Live After Death
S&M
Frampton Comes Alive!|Frampton Comes Alive
At Folsom Prison
Live at Leeds
Live Killers
Alchemy|Alchemy: Dire Straits Live
Pulse
Live 1975–85|Live 1975-85
The Song Remains the Same
How the West Was Won
Live in Texas
Live at Donington
Live
Aloha from Hawaii via Satellite|Aloha from Hawaii
Stop Making Sense
If You Want Blood You've Got It|If You Want Blood
Alive III
Get Yer Ya-Ya's Out!|Get Yer Ya-Ya's Out
At San Quentin
Under a Blood Red Sky
Delirium Cordia
From Wishes to Eternity
End of an Era
Showtime, Storytime
Keikalla
""",
"soundtrack": """
Grease
Dirty Dancing
Saturday Night Fever
The Bodyguard|Bodyguard
Titanic
Purple Rain
The Lion King|Leijonakuningas
Frozen
Pulp Fiction
Mamma Mia!|Mamma Mia
Footloose
Flashdance
Top Gun
Bohemian Rhapsody
A Star Is Born
The Greatest Showman
Barbie|Barbie the Album
Trainspotting
8 Mile
The Blues Brothers|Blues Brothers
Rocky
Star Wars
Armageddon
Moulin Rouge!|Moulin Rouge
High School Musical
Help!
A Hard Day's Night
Yellow Submarine
The Sound of Music
Black Panther
Space Jam
Guardians of the Galaxy: Awesome Mix Vol. 1|Guardians of the Galaxy|Awesome Mix Vol. 1
Romeo + Juliet|Romeo and Juliet
Gladiator
Interstellar
Fifty Shades of Grey
Twilight
Shrek
The Crow
Queen of the Damned
""",
"kokoelma": """
Greatest Hits
Gold|ABBA Gold|Gold: Greatest Hits
1|The Beatles 1|One
Legend
The Immaculate Collection|Immaculate Collection
Number Ones
Greatest Hits II|Greatest Hits 2
1962–1966|Red Album|The Red Album|Punainen albumi
1967–1970|Blue Album|The Blue Album|Sininen albumi
Forty Licks
The Essential Michael Jackson|The Essential
Curtain Call: The Hits|Curtain Call
Repullinen hittejä
Their Greatest Hits (1971–1975)|Their Greatest Hits
ELV1S: 30 No. 1 Hits|Elvis 30 #1 Hits
Singles
The Singles Collection
Best of Bowie
Changesonebowie
History: Past, Present and Future, Book I|HIStory
The Very Best Of
20 suosikkia
Celebration
""",
}


KYSYMYKSET = [
    ("albumi", "Nimeä albumi", None),
    ("suomalainen", "Nimeä suomalainen albumi", "suomi"),
    ("ulkomainen", "Nimeä ulkomainen albumi", "ulko"),
    ("suomiyhtye", "Nimeä suomalaisen yhtyeen albumi", "suomiyhtye"),
    *[(f"{v}", f"Nimeä {v}-luvun albumi", f"v-{v}") for v in (1970, 1980, 1990, 2000, 2010, 2020)],
    *[(f"suomi-{v}", f"Nimeä suomalainen {v}-luvun albumi", f"suomi-{v}") for v in (1980, 1990, 2000, 2010)],
    ("metalli", "Nimeä metallialbumi", "metalli"),
    ("suomimetalli", "Nimeä suomalainen metallialbumi", "suomimetalli"),
    ("nimikko", "Nimeä albumi, joka on nimetty artistin tai yhtyeen itsensä mukaan", "nimikko"),
    ("yksisana", "Nimeä albumi, jonka nimi on yksi sana", "yksisana"),
    ("numero", "Nimeä albumi, jonka nimessä on numero", "numero"),
    ("kokoelma", "Nimeä kokoelmalevy", "kokoelma"),
    ("live", "Nimeä livealbumi", "live"),
    ("vari", "Nimeä albumi, jonka nimessä on väri", "vari"),
    ("soundtrack", "Nimeä elokuvan soundtrack-levy", "soundtrack"),
    ("ykkonen", "Nimeä Suomen albumilistan ykköseksi noussut levy", "ykkonen"),
]


def hae_ykkoset():
    import urllib.request, urllib.error
    out = {}
    for y in range(1990, 2027):
        u = ("https://en.wikipedia.org/w/index.php?action=raw&title="
             f"List_of_number-one_albums_of_{y}_(Finland)")
        for _ in range(4):
            try:
                out[y] = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": wd.UA}),
                                                timeout=30).read().decode()
                break
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    break
                time.sleep(5)
        time.sleep(1)
    return out


def paa(wd_tiedosto, ykkos_tiedosto):
    import pickle
    if not os.path.exists(ykkos_tiedosto):
        pickle.dump(hae_ykkoset(), open(ykkos_tiedosto, "wb"))
    if os.path.exists(wd_tiedosto):
        w = pickle.load(open(wd_tiedosto, "rb"))
    else:
        w = wikidata()
        pickle.dump(w, open(wd_tiedosto, "wb"))
    rivit = koonti(*w, pickle.load(open(ykkos_tiedosto, "rb")))
    kys = []
    for i, k, t in KYSYMYKSET:
        q_ = {"id": f"levyt-{i}", "k": k, "l": "levyt-albumit", "p": "tapahtumat"}
        if t in KARJET:
            q_["l"] = f"levyt-{t}"
        elif t == "suomimetalli":
            q_["l"], q_["e"] = "levyt-metalli", {"t": [[t]]}
        elif t:
            q_["e"] = {"t": [[t]]}
        if "metalli" in i or i in ("soundtrack", "ykkonen", "live", "kokoelma"):
            q_["vajaa"] = True
        kys.append(q_)
    json.dump({"aihe": "levyt", "lahteet": ["Wikidata SPARQL (albumit)", "MusicBrainz (Suomen julkaisut)",
                                            "iTunes-välimuisti", "en.wikipedia: List of number-one albums (Finland)",
                                            "valmiit albumilistat"],
               "listat": {"levyt-albumit": rivilista(rivit), **{f"levyt-{t}": tyyppilista(rivit, t) for t in KARJET}},
               "kysymykset": kys},
              open(os.path.join(P, "levyt.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    print(len(rivit))


if __name__ == "__main__" and "--mb" in sys.argv:
    n = 0
    for r in mb_kaikki(mb_hae):
        n += 1
        if n % 1000 == 0:
            print(n, r.get("date"), flush=True)
    print("valmis", n, flush=True)
elif __name__ == "__main__":
    # Listaykköset haetaan ja Wikidata-tulos säilytetään valimuisti-hakemistossa.
    paa(os.path.join(wd.VM, "levyt-wd.pkl"), os.path.join(wd.VM, "levyt-ykkoset.pkl"))
