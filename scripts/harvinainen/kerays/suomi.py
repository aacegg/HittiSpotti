"""Harvinaisimman keruu: suomalainen musiikki (paikka "suomi").

    python3 scripts/harvinainen/kerays/suomi.py

Tulos: scripts/harvinainen/data/kerays/suomi.json (ks. KERAYS.md).

Lähteet: data/wd-suomalaiset.json (pelin suomalaiset), Wikidata SPARQL
(synnyin- ja perustamispaikka, syntymä- ja perustamisvuosi, tyyppi),
en.wikipedia (luokat ja Suomen listaykköset).
"""
import hashlib, json, os, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request
from collections import defaultdict
from pathlib import Path

HAK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HAK))
import wd  # noqa: E402

ULOS = HAK / "data" / "kerays" / "suomi.json"
LAHTEET = {"Wikidata SPARQL", "data/wd-suomalaiset.json (Wikidata)"}


def wp(params, raw=False):
    """en.wikipedia: api.php tai index.php?action=raw, välimuistissa, 429 kestäen."""
    u = "https://en.wikipedia.org/w/" + ("index.php?" if raw else "api.php?") + urllib.parse.urlencode(params)
    p = os.path.join(wd.VM, hashlib.sha1(u.encode()).hexdigest() + ".json")
    if os.path.exists(p):
        return json.load(open(p))["t"]
    for yritys in range(12):
        try:
            req = urllib.request.Request(u, headers={"User-Agent": wd.UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                t = r.read().decode("utf-8")
            break
        except urllib.error.HTTPError as e:
            if e.code == 404:
                t = ""
                break
            time.sleep(min(60, int(e.headers.get("retry-after") or 0) or 5 * (yritys + 1)))
        except Exception:
            time.sleep(5 * (yritys + 1))
    else:
        raise SystemExit("haku epäonnistui " + u)
    json.dump({"t": t}, open(p, "w"))
    time.sleep(1.5)
    return t


def sparql(k):
    uusi = not os.path.exists(os.path.join(wd.VM, hashlib.sha1(
        ("https://query.wikidata.org/sparql" + urllib.parse.urlencode({"query": k, "format": "json"})).encode()).hexdigest() + ".json"))
    for yritys in range(6):
        try:
            r = wd.sparql(k)
            break
        except SystemExit:
            print("odotetaan, kysely:", k[:300], flush=True)
            time.sleep(30)
    else:
        raise SystemExit("sparql epäonnistui: " + k[:300])
    if uusi:
        time.sleep(1.0)
    return r


def qid(u):
    return u.rsplit("/", 1)[1]


def arvot(qt):
    return " ".join("wd:" + q for q in qt)


def ominaisuudet(qt, props):
    out = defaultdict(lambda: defaultdict(set))
    qt = list(qt)
    for i in range(0, len(qt), 400):
        k = "SELECT ?x ?p ?v WHERE { VALUES ?x { %s } VALUES ?p { %s } ?x ?p ?v }" % (
            arvot(qt[i:i + 400]), " ".join("wdt:" + p for p in props))
        for r in sparql(k):
            out[qid(r["x"])][qid(r["p"])].add(r["v"].rsplit("/", 1)[-1] if "/entity/" in r["v"] else r["v"])
    return out


def luokka(nimi):
    """en.wikipedian luokan artikkelit -> {otsikko: qid}."""
    out, jatko = {}, {}
    while True:
        d = json.loads(wp({"action": "query", "generator": "categorymembers", "gcmtitle": "Category:" + nimi,
                           "gcmlimit": 500, "gcmnamespace": 0, "prop": "pageprops", "ppprop": "wikibase_item",
                           "format": "json", "formatversion": 2, **jatko}))
        for s in d.get("query", {}).get("pages", []):
            q = s.get("pageprops", {}).get("wikibase_item")
            if q:
                out[s["title"]] = q
        if "continue" not in d:
            break
        jatko = d["continue"]
    if out:
        LAHTEET.add("en.wikipedia: Category:" + nimi)
    return out


# ---------------------------------------------------------------- apurit

def nrm(s):
    s = unicodedata.normalize("NFD", str(s).lower().replace("&", " ja ").replace("’", "'"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


DATA = HAK / "data"
S = json.loads((DATA / "wd-suomalaiset.json").read_text())


def katalogin_maine():
    """HittiSpotin biisien artistit: kuinka hyvin heidät tunnetaan pelissä (kuten tee_peli.py)."""
    import koonti
    kat = json.load(open(HAK.parents[1] / "katalogi.json"))
    v = json.load(open(DATA / "koonti-valimuisti.json"))
    maine = defaultdict(float)
    for s in kat:
        for a in re.split(r"\s+(?:&|feat\.?|ft\.?|x)\s+|,\s+", s["artist"]):
            maine[nrm(a)] += koonti.tunnettuus(v.get(str(s["id"])), s.get("tier")) ** 2
    return maine


MAINE = katalogin_maine()


def suosio(e):
    return e["s"] * (0.1 + 0.9 * min(1, e.get("w", 0) / 15)) + 20 * MAINE.get(nrm(e["n"]), 0) + 0.1


def aliakset(e):
    a = list(e.get("a", []))
    osat = re.sub(r"\s*\([^)]*\)", "", e["n"]).split()
    if e["t"] != "yhtye" and len(osat) >= 2 and len(osat[-1]) >= 5:
        a.append(osat[-1])
    return sorted({x for x in a if nrm(x) and nrm(x) != nrm(e["n"])})


# ---------------------------------------------------------------- tiedot

KAUPUNGIT = {  # nimi: (tagi, adjektiivi)
    "Helsinki": "helsinkiläinen", "Tampere": "tamperelainen", "Turku": "turkulainen", "Oulu": "oululainen",
    "Espoo": "espoolainen", "Vantaa": "vantaalainen", "Lahti": "lahtelainen", "Jyväskylä": "jyväskyläläinen",
    "Kuopio": "kuopiolainen", "Pori": "porilainen", "Vaasa": "vaasalainen", "Joensuu": "joensuulainen",
    "Rovaniemi": "rovaniemeläinen", "Kotka": "kotkalainen", "Lappeenranta": "lappeenrantalainen",
    "Hämeenlinna": "hämeenlinnalainen", "Seinäjoki": "seinäjokelainen", "Kouvola": "kouvolalainen",
    "Mikkeli": "mikkeliläinen", "Porvoo": "porvoolainen", "Rauma": "raumalainen", "Kokkola": "kokkolalainen",
    "Kajaani": "kajaanilainen"}
MAAKUNNAT = {  # nimi: ablatiivi
    "Uusimaa": "Uudeltamaalta", "Pirkanmaa": "Pirkanmaalta", "Varsinais-Suomi": "Varsinais-Suomesta",
    "Pohjois-Pohjanmaa": "Pohjois-Pohjanmaalta", "Satakunta": "Satakunnasta", "Keski-Suomi": "Keski-Suomesta",
    "Pohjois-Savo": "Pohjois-Savosta", "Päijät-Häme": "Päijät-Hämeestä", "Kanta-Häme": "Kanta-Hämeestä",
    "Lappi": "Lapista", "Kymenlaakso": "Kymenlaaksosta", "Etelä-Pohjanmaa": "Etelä-Pohjanmaalta",
    "Pohjois-Karjala": "Pohjois-Karjalasta", "Etelä-Karjala": "Etelä-Karjalasta", "Pohjanmaa": "Pohjanmaalta",
    "Etelä-Savo": "Etelä-Savosta"}


def tagi(nimi):
    return nrm(nimi).replace(" ", "-")


def vuosi(arvo):
    m = re.match(r"(\d{4})-", arvo)
    return int(m.group(1)) if m else None


def kerro_artistit():
    """Pelin suomalaiset + kuorot, tagit täydennettyinä."""
    rivit = {e["q"]: {"q": e["q"], "n": e["n"], "a": aliakset(e), "s": suosio(e), "t": {e["t"]}} for e in S}
    # Kuorot: kaikki eivät ole pelin listalla.
    kuorot = sparql("""SELECT ?x ?l ?en ?al ?s ?art WHERE {
      ?x wdt:P31/wdt:P279* wd:Q131186. ?x wdt:P17|wdt:P495 wd:Q33. ?x wikibase:sitelinks ?s.
      OPTIONAL { ?x rdfs:label ?l. FILTER(lang(?l)="fi") }
      OPTIONAL { ?x rdfs:label ?en. FILTER(lang(?en)="en") }
      OPTIONAL { ?x skos:altLabel ?al. FILTER(lang(?al)="fi") }
      OPTIONAL { ?art schema:about ?x; schema:isPartOf <https://fi.wikipedia.org/>. } }""")

    def lisaa(q, nimi, s, alt=()):
        if q not in rivit:
            rivit[q] = {"q": q, "n": nimi, "a": [], "s": s * 0.1 + 0.1, "t": {"yhtye"}}
        r = rivit[q]
        r["a"] = sorted(set(r["a"]) | {a for a in alt if a and nrm(a) != nrm(r["n"])})

    for r in kuorot:
        nimi = r.get("l") or r.get("en")
        if not nimi:
            continue
        q = qid(r["x"])
        lisaa(q, nimi, int(r["s"]), [r.get("al"), r.get("en")])
        rivit[q]["t"].add("kuoro")

    kuorocat = luokka("Finnish choirs")
    for ots, q in kuorocat.items():
        if re.match(r"List of", ots):
            continue
        lisaa(q, re.sub(r" \(.*\)$", "", ots), 3)
        rivit[q]["t"].add("kuoro")

    qt = list(rivit)
    om = ominaisuudet(qt, ["P19", "P740", "P159", "P569", "P571", "P2031", "P31", "P136"])

    kuvaus = defaultdict(str)
    for i in range(0, len(qt), 400):
        for r in sparql('SELECT ?x ?d WHERE { VALUES ?x { %s } ?x schema:description ?d. FILTER(lang(?d)="fi"||lang(?d)="en") }'
                        % arvot(qt[i:i + 400])):
            kuvaus[qid(r["x"])] += " | " + r["d"].lower()

    # Paikat -> kaupunki ja maakunta.
    paikat = sorted({v for q in qt for p in ("P19", "P740", "P159") for v in om[q].get(p, ()) if re.match(r"Q\d+$", v)})
    # Ylemmät hallintoalueet taso kerrallaan (P131* yhdellä haulla aikakatkeaa).
    ylapuoli, rintama = {}, list(paikat)
    for _ in range(6):
        om2 = ominaisuudet(rintama, ["P131"])
        for x in rintama:
            ylapuoli[x] = {v for v in om2[x].get("P131", ()) if re.match(r"Q\d+$", v)}
        rintama = sorted({v for x in rintama for v in ylapuoli[x]} - set(ylapuoli))
        if not rintama:
            break
    solmut = sorted(set(ylapuoli) | {v for l in ylapuoli.values() for v in l})
    nimilappu = {}
    for i in range(0, len(solmut), 400):
        for r in sparql('SELECT ?x ?l WHERE { VALUES ?x { %s } ?x rdfs:label ?l. FILTER(lang(?l)="fi") }' % arvot(solmut[i:i + 400])):
            nimilappu[qid(r["x"])] = r["l"]

    def ketju(x):
        nahty, jono = set(), [x]
        while jono:
            y = jono.pop()
            if y not in nahty:
                nahty.add(y)
                jono += ylapuoli.get(y, ())
        return {nimilappu[y] for y in nahty if y in nimilappu}
    ylat = {x: ketju(x) for x in paikat}
    for q in qt:
        r, o, d = rivit[q], om[q], kuvaus[q]
        yhtye = "yhtye" in r["t"]
        nimet = set()
        for p in (("P740", "P159") if yhtye else ("P19",)):
            for v in o.get(p, ()):
                nimet |= ylat.get(v, set())
        for n in nimet:
            if n in KAUPUNGIT:
                r["t"].add("k-" + tagi(n))
            m = n.replace(" maakunta", "")
            for mk in MAAKUNNAT:
                if n in (mk, mk + "n maakunta") or m == mk:
                    r["t"].add("r-" + tagi(mk))
        for n, adj in KAUPUNGIT.items():
            if re.search(r"\b%s|\b(from|in) %s\b|\b%s-based" % (adj[:-4], n.lower(), n.lower()), d):
                r["t"].add("k-" + tagi(n))

        # Vuodet
        if yhtye:
            v = [x for p in ("P571", "P2031") for x in map(vuosi, o.get(p, ())) if x and x >= 1850]
            m = re.search(r"(?:perustettu|founded|formed|established)(?: vuonna| in)? ((?:19|20)\d\d)", d)
            if not v and m:
                v = [int(m.group(1))]
            if v:
                r["per"] = min(v)
        else:
            v = [x for x in map(vuosi, o.get("P569", ())) if x]
            m = re.search(r"\bborn (?:in )?(1[89]\d\d|20[01]\d)\b|\(s\. (1[89]\d\d|20[01]\d)", d)
            if not v and m:
                v = [int(m.group(1) or m.group(2))]
            if v:
                r["syn"] = min(v)

        # Tyypit
        p31, p136 = o.get("P31", set()), o.get("P136", set())
        if yhtye and (p31 & {"Q9212979", "Q12360944"} or re.search(r"\b\w*duo\b", d)):
            r["t"].add("duo")
        if yhtye and ("Q120544" in p31 or re.search(r"lauluyhtye|vocal (group|ensemble|quartet)", d)):
            r["t"].add("lauluyhtye")
        if "Q113292621" in p31 or re.search(r"kansanmusiik|kansanmuusik|pelimann|folk (music )?(group|band|musician|singer|ensemble)", d):
            r["t"].add("kansanmusiikki")
        if p31 & {"Q131186", "Q1684352", "Q3276909", "Q1723154"} or re.search(r"\b\w*kuoro\b|\bchoir\b", d) and yhtye:
            r["t"].add("kuoro")
        if "Q2389651" in p136 or re.search(r"lastenmusiik|children's (music|singer)", d):
            r["t"].add("lasten")
        r["p136"] = p136

    # Kansanmusiikin alatyylit (P136).
    tyylit = sorted({v for r in rivit.values() for v in r["p136"] if re.match(r"Q\d+$", v)})
    kansan = set()
    for i in range(0, len(tyylit), 200):
        kansan |= {qid(r["x"]) for r in sparql(
            "SELECT DISTINCT ?x WHERE { VALUES ?x { %s } ?x wdt:P279* wd:Q235858. }" % arvot(tyylit[i:i + 200]))}
    for r in rivit.values():
        if r.pop("p136") & kansan:
            r["t"].add("kansanmusiikki")

    # en.wikipedian luokat täydentävät.
    def merkitse(cat, tag, ehto=lambda r: True):
        for q in luokka(cat).values():
            if q in rivit and ehto(rivit[q]):
                rivit[q]["t"].add(tag)

    for n in KAUPUNGIT:
        for cat in ("Musical groups from %s", "Musicians from %s", "Singers from %s", "People from %s", "Rappers from %s"):
            merkitse(cat % n, "k-" + tagi(n))
    merkitse("Finnish musical duos", "duo")
    merkitse("Finnish folk music groups", "kansanmusiikki")
    merkitse("Finnish folk musicians", "kansanmusiikki")
    merkitse("Finnish folk singers", "kansanmusiikki")
    merkitse("Finnish vocal groups", "lauluyhtye")
    for y in range(1960, 2024):
        for q in luokka("Musical groups established in %d" % y).values():
            if q in rivit and "yhtye" in rivit[q]["t"]:
                rivit[q]["per"] = min(y, rivit[q].get("per", 9999))

    for r in rivit.values():
        if r["n"] in EI_KANSAN:
            r["t"].discard("kansanmusiikki")
        # "Robin" on pelaajalle ennen kaikkea Robin Packalen.
        if r["n"] == "Robin Packalen":
            r["n"], r["a"] = "Robin", sorted(set(r["a"]) | {"Robin Packalen"})
            r["s"] += 20 * MAINE.get("robin", 0)
        elif r["n"] == "Robin":
            r["s"] -= 20 * MAINE.get("robin", 0)

    # Kaupungista seuraa maakunta.
    kaup_mk = {"Helsinki": "Uusimaa", "Espoo": "Uusimaa", "Vantaa": "Uusimaa", "Porvoo": "Uusimaa", "Tampere": "Pirkanmaa",
               "Turku": "Varsinais-Suomi", "Oulu": "Pohjois-Pohjanmaa", "Lahti": "Päijät-Häme", "Jyväskylä": "Keski-Suomi",
               "Kuopio": "Pohjois-Savo", "Pori": "Satakunta", "Rauma": "Satakunta", "Vaasa": "Pohjanmaa",
               "Joensuu": "Pohjois-Karjala", "Rovaniemi": "Lappi", "Kotka": "Kymenlaakso", "Kouvola": "Kymenlaakso",
               "Lappeenranta": "Etelä-Karjala", "Hämeenlinna": "Kanta-Häme", "Seinäjoki": "Etelä-Pohjanmaa",
               "Mikkeli": "Etelä-Savo"}
    for r in rivit.values():
        for k, mk in kaup_mk.items():
            if "k-" + tagi(k) in r["t"]:
                r["t"].add("r-" + tagi(mk))
        if "syn" in r:
            r["t"].add("syn-%d" % (r["syn"] // 10 * 10))
        if "per" in r:
            r["t"].add("per-%d" % (r["per"] // 10 * 10))
    return rivit


# ---------------------------------------------------------------- listaykköset

def solut(rivi):
    """Wikitaulukon rivi -> [(teksti, rowspan, colspan, otsikko?)]."""
    out = []
    for line in rivi.split("\n"):
        line = line.strip()
        if not line or line[0] not in "|!" or line.startswith(("|}", "|+", "{|")):
            if out and line and not line.startswith(("|}", "|+", "{|", "|-")):
                out[-1][0] += " " + line
            continue
        ots = line[0] == "!"
        for osa in re.split(r"\|\||!!" if ots else r"\|\|", line[1:]):
            syv, kohta = 0, None
            for i, c in enumerate(osa):
                if osa[i:i + 2] in ("[[", "{{"):
                    syv += 1
                elif osa[i:i + 2] in ("]]", "}}"):
                    syv -= 1
                elif c == "|" and syv <= 0:
                    kohta = i
                    break
            attr, sis = (osa[:kohta], osa[kohta + 1:]) if kohta is not None else ("", osa)
            rs = re.search(r'rowspan\s*=\s*"?\s*(\d+)', attr)
            cs = re.search(r'colspan\s*=\s*"?\s*(\d+)', attr)
            out.append([sis.strip(), int(rs.group(1)) if rs else 1, int(cs.group(1)) if cs else 1, ots])
    return out


def artistisolut(teksti):
    """Sivun virallisen listan taulukoiden ensimmäisen artistisarakkeen solut."""
    teksti = re.sub(r"<ref[^>/]*/>|<ref[^>]*>.*?</ref>|<!--.*?-->|\{\{(?:r|efn|sfn)\|[^}]*\}\}", "", teksti, flags=re.S)
    out, otsikko = [], ""
    for osa in re.split(r"(^==+.*?==+\s*$|^\{\|.*?^\|\})", teksti, flags=re.M | re.S):
        if osa.startswith("=="):
            otsikko = osa
            continue
        if not osa.startswith("{|") or re.search(r"airplay|radio|download", otsikko, re.I):
            continue
        sarake, jaljella = None, {}
        for rivi in re.split(r"^\s*\|-.*$", osa, flags=re.M):
            c = solut(rivi)
            if not c:
                continue
            if all(x[3] for x in c) and sarake is None:
                i = 0
                for x in c:
                    if re.search(r"artist|performer", x[0], re.I):
                        sarake = i
                        break
                    i += x[2]
                continue
            if sarake is None:
                continue
            i, k = 0, 0
            while k < len(c) or i <= sarake:
                if jaljella.get(i, 0) > 0:
                    jaljella[i] -= 1
                    i += 1
                    continue
                if k >= len(c):
                    break
                x = c[k]
                k += 1
                for j in range(x[2]):
                    if x[1] > 1:
                        jaljella[i + j] = x[1] - 1
                if i == sarake:
                    out.append(x[0])
                i += x[2]
    return out


KOKONAISET = {"Lil Nas X", "Jam & Spoon", "Lilly Wood and the Prick", "AC/DC", "Run–D.M.C."}
LINKKI = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]*))?\]\]")
EROTIN = re.compile(r"\s*(?:,|&|\bfeat(?:uring|\.)?(?=\s)|\bft\.|\band\b|\bwith\b|\bvs\.?(?=\s)|\bx\b|\s/\s|\+|<br\s*/?>)\s*", re.I)


def artistit_solusta(solu, tunnetut):
    """-> [(en-otsikko tai None, näyttönimi)]"""
    solu = solu.replace("&ndash;", "–")
    solu = re.sub(r"</?small>|<br\s*/?>(?=\s*\()", " ", solu)
    solu = re.sub(r"\{\{sort(?:name)?\|([^|}]*)\|([^|}]*)\}\}", r"\1 \2", solu)
    solu = re.sub(r"\{\{[^{}]*\}\}|'''?|&nbsp;", " ", solu).strip()
    koko = LINKKI.sub(lambda m: m.group(2) or m.group(1), solu).strip(" \"")
    if not LINKKI.search(solu) and (nrm(koko) in tunnetut or koko in KOKONAISET):
        return [(None, koko)]
    out = [(m.group(1).split("#")[0].strip(), (m.group(2) or m.group(1)).strip()) for m in LINKKI.finditer(solu)]
    for osa in EROTIN.split(LINKKI.sub(",", solu)):
        osa = re.sub(r"<[^>]*>", "", osa).strip(" \"()*.–-")
        if len(osa) > 1 and not re.match(r"\d|(featuring|feat|presents|ja)$", osa, re.I):
            out.append((None, osa))
    return out


def qidt_otsikoista(otsikot):
    out, ots = {}, sorted(set(otsikot))
    for i in range(0, len(ots), 50):
        osa = ots[i:i + 50]
        d = json.loads(wp({"action": "query", "titles": "|".join(osa), "redirects": 1, "prop": "pageprops",
                           "ppprop": "wikibase_item", "format": "json", "formatversion": 2}))["query"]
        norm = {x["from"]: x["to"] for x in d.get("normalized", [])}
        uud = {x["from"]: x["to"] for x in d.get("redirects", [])}
        sivut = {p["title"]: p.get("pageprops", {}).get("wikibase_item") for p in d["pages"]}
        for o in osa:
            t = norm.get(o, o)
            t = uud.get(t, t)
            if sivut.get(t):
                out[o] = sivut[t]
    return out


def listaykkoset(artistit):
    tunnetut = {nrm(x) for r in artistit.values() for x in [r["n"], *r["a"]]}
    raaka = {"single": [], "album": []}
    puuttuu = []
    for laji, sana, alku in (("single", "singles", 1988), ("album", "albums", 1989)):
        for y in range(alku, 2027):
            sivu = f"List of number-one {sana} of {y} (Finland)"
            t = wp({"title": sivu, "action": "raw"}, raw=True)
            m = re.match(r"\s*#REDIRECT\s*\[\[([^\]|#]+)", t, re.I)
            if m:
                t = wp({"title": m.group(1), "action": "raw"}, raw=True)
            s = [a for c in artistisolut(t) for a in artistit_solusta(c, tunnetut)]
            if not s:
                puuttuu.append((laji, y))
                continue
            LAHTEET.add("en.wikipedia: " + sivu)
            raaka[laji] += s
    # Kaikki singlelistan ykkösartistit vuodesta 1995.
    sivu = "List of artists who reached number one in Finland"
    t = wp({"title": sivu, "action": "raw"}, raw=True)
    LAHTEET.add("en.wikipedia: " + sivu)
    maarat = {}
    kirjainosa = False
    for line in t.split("\n"):
        if line.startswith("=="):
            kirjainosa = bool(re.match(r"==\s*([A-ZÅÄÖ]|0-9)\s*==", line))
        if not kirjainosa:
            continue
        m = re.match(r"\*\s*(.+?)\s*(?:\((\d+)\))?\s*(?:\}\})?$", line)
        if not m or line.startswith("*All") or line.startswith("*Solo") or line.startswith("*Featured"):
            continue
        for a in artistit_solusta(m.group(1), tunnetut if re.search(r" and ", m.group(1)) else tunnetut | {nrm(m.group(1))}):
            raaka["single"].append(a)
            maarat[a] = int(m.group(2) or 1)
    print("listasivuja puuttuu:", puuttuu)

    linkit = qidt_otsikoista([o for l in raaka.values() for o, _ in l if o])
    nimi_q = {}
    for r in sorted(artistit.values(), key=lambda r: r["s"]):
        for x in [*r["a"], r["n"]]:
            nimi_q[nrm(x)] = r["q"]
    for l in raaka.values():
        for o, n in l:
            if o in linkit:
                nimi_q[nrm(n)] = linkit[o]

    qt = sorted({q for l in raaka.values() for o, n in l for q in [linkit.get(o) or nimi_q.get(nrm(n))] if q})
    om = ominaisuudet(qt, ["P27", "P495", "P31", "P21"])
    tiedot = {}
    for i in range(0, len(qt), 300):
        for r in sparql("""SELECT ?x ?s ?l ?en WHERE { VALUES ?x { %s } ?x wikibase:sitelinks ?s.
          OPTIONAL { ?x rdfs:label ?l. FILTER(lang(?l)="fi") } OPTIONAL { ?x rdfs:label ?en. FILTER(lang(?en)="en") } }"""
                        % arvot(qt[i:i + 300])):
            tiedot[qid(r["x"])] = r
    # Vain ihmiset ja kokoonpanot (ei ohjelmia, elokuvia tms.).
    tyypit = sorted({v for q in qt for v in om[q].get("P31", ())})
    kelpo = {"Q5"}
    for i in range(0, len(tyypit), 100):
        kelpo |= {qid(r["x"]) for r in sparql(
            "SELECT DISTINCT ?x WHERE { VALUES ?x { %s } ?x wdt:P279* ?y. VALUES ?y { wd:Q2088357 wd:Q215380 wd:Q16334295 wd:Q14073567 } }"
            % arvot(tyypit[i:i + 100]))}

    singlemaara = defaultdict(int)
    for (o, n), m in maarat.items():
        q = linkit.get(o) or nimi_q.get(nrm(n))
        singlemaara[q or nrm(n)] += m

    listat = {}
    for laji, l in raaka.items():
        out = {}
        for o, n in l:
            n = SAMA.get(n, n)
            if n in JAANTEET:
                continue
            q = linkit.get(o) or nimi_q.get(nrm(n))
            if nrm(n) in ("various artists", "various", "soundtrack", "eri esittajia", "") or q == "Q3108914":
                continue
            if q and om[q].get("P31") and not (om[q]["P31"] & kelpo):
                continue
            avain = q or nrm(n)
            if avain not in out:
                t = tiedot.get(q, {})
                sl = int(t.get("s", 0))
                if q in artistit:
                    a = artistit[q]
                    out[avain] = {"n": a["n"], "a": set(a["a"]), "s": a["s"], "t": {"suomalainen", *(a["t"] & {"yhtye", "mies", "nainen", "duo"})}}
                else:
                    suomi = "Q33" in om.get(q, {}).get("P27", set()) | om.get(q, {}).get("P495", set()) if q else False
                    nimi = (t.get("l") or re.sub(r" \([^)]*\)$", "", n))
                    out[avain] = {"n": nimi, "a": set(), "s": sl * 0.4 + 20 * MAINE.get(nrm(nimi), 0) + 1,
                                  "t": ({"suomalainen"} if suomi or nimi in SUOMALAISIA else {"ulkomainen"} if q else set())}
                    if suomi:
                        p31, sp = om[q].get("P31", set()), om[q].get("P21", set())
                        out[avain]["t"].add("yhtye" if "Q5" not in p31 else "nainen" if "Q6581072" in sp else "mies")
                out[avain]["s"] += 2 * singlemaara.get(avain, 0)
            e = out[avain]
            e["a"] |= {x for x in (n, re.sub(r" \([^)]*\)$", "", o or ""), tiedot.get(q, {}).get("en")) if x}
        listat[laji] = [{"n": e["n"], "a": sorted(x for x in e["a"] if nrm(x) != nrm(e["n"])), "s": e["s"], "t": e["t"]}
                        for e in out.values()]
    return listat


# ---------------------------------------------------------------- suosion käsikorjaukset

# Kerroin suosioon: Wikidatan kieliversiot nostavat ulkomailla tunnettuja.
KORJAUS = {"Mieskuoro Huutajat": 4, "Ylioppilaskunnan Laulajat": 4, "Tapiolan kuoro": 4, "Cantores Minores": 2,
           "Suomen Laulu": 2}
# Wikidatan väljä folk-tyylimerkintä: näitä ei pidetä kansanmusiikin esittäjinä.
EI_KANSAN = {"Irwin Goodman", "Erin", "Matti ja Teppo", "Axel Ehnström", "Erkki Melartin", "Armas Launis"}
# Listaykköset ilman artikkelia, jotka tiedetään suomalaisiksi.
SUOMALAISIA = set()  # ei arvauksia: suomalaisuus vain lähteestä
# Jäsennyksen jäänteet.
JAANTEET = {"Boyat", "Willem", "Lilly Wood", "the Prick", "Lil Nas", "Jam", "Spoon", "Clever"}
SAMA = {"J. Karjalainen ja Mustat lasit": "J. Karjalainen", "Lucas Leon": "Lukas Leon"}


def valmis(rivit):
    """Suosiokorjaus, samannimiset yhteen, järjestys."""
    out = {}
    for r in sorted(rivit, key=lambda r: -r["s"] * KORJAUS.get(r["n"], 1)):
        k = nrm(r["n"])
        if not k:
            continue
        e = out.get(k)
        if e:
            e["t"] |= set(r["t"])
            e["a"] |= set(r["a"])
            continue
        out[k] = {"n": r["n"], "a": set(r["a"]), "s": round(r["s"] * KORJAUS.get(r["n"], 1), 2), "t": set(r["t"])}
    res = []
    for e in out.values():
        x = {"n": e["n"], "s": e["s"], "t": sorted(e["t"])}
        if e["a"]:
            x["a"] = sorted(e["a"])
        res.append(x)
    return res


# ---------------------------------------------------------------- kysymykset

K = []
LISTAT = {}


def kys(kid, teksti, lista, tagit=(), alku=None, p="suomi", vajaa=False):
    e = {}
    if tagit:
        e["t"] = [[t] for t in tagit]
    if alku:
        e["a"] = alku
    rivit = [r for r in LISTAT[lista] if all(t in r["t"] for t in tagit)
             and (not alku or re.sub(r"^the ", "", nrm(r["n"])).startswith(alku))]
    if len(rivit) < 30:
        print("  liian pieni:", kid, len(rivit))
        return
    q = {"id": kid, "k": teksti, "l": lista, "p": p, "e": e}
    if vajaa:
        q["vajaa"] = True
    K.append(q)


def tallenna():
    ULOS.parent.mkdir(exist_ok=True)
    ULOS.write_text(json.dumps({"aihe": "suomi", "lahteet": sorted(LAHTEET), "listat": LISTAT, "kysymykset": K},
                               ensure_ascii=False, indent=1))


def main():
    artistit = kerro_artistit()
    L = "suomi-artistit"
    LISTAT[L] = valmis(artistit.values())
    for n, adj in KAUPUNGIT.items():
        kys(f"suomi-koti-{tagi(n)}", f"Nimeä {adj} artisti tai yhtye", L, ["k-" + tagi(n)], vajaa=True)
    for n, adj in KAUPUNGIT.items():
        kys(f"suomi-yhtye-{tagi(n)}", f"Nimeä {adj} yhtye", L, ["k-" + tagi(n), "yhtye"], vajaa=True)
    for mk, abl in MAAKUNNAT.items():
        kys(f"suomi-mk-{tagi(mk)}", f"Nimeä {abl} kotoisin oleva artisti tai yhtye", L, ["r-" + tagi(mk)], vajaa=True)
    for v in range(1930, 2011, 10):
        kys(f"suomi-syntynyt-{v}", f"Nimeä {v}-luvulla syntynyt suomalainen artisti", L, [f"syn-{v}"])
    for v in range(1940, 2001, 10):
        kys(f"suomi-nainen-syn-{v}", f"Nimeä {v}-luvulla syntynyt suomalainen naisartisti", L, ["nainen", f"syn-{v}"])
        kys(f"suomi-mies-syn-{v}", f"Nimeä {v}-luvulla syntynyt suomalainen miesartisti", L, ["mies", f"syn-{v}"])
    for v in range(1950, 2021, 10):
        kys(f"suomi-perustettu-{v}", f"Nimeä {v}-luvulla perustettu suomalainen yhtye", L, ["yhtye", f"per-{v}"], vajaa=True)
    kys("suomi-duo", "Nimeä suomalainen duo", L, ["duo"], vajaa=True)
    kys("suomi-kuoro", "Nimeä suomalainen kuoro", L, ["kuoro"], vajaa=True)
    kys("suomi-lauluyhtye", "Nimeä suomalainen lauluyhtye", L, ["lauluyhtye"], vajaa=True)
    kys("suomi-kansanmusiikkiyhtye", "Nimeä suomalainen kansanmusiikkiyhtye", L, ["kansanmusiikki", "yhtye"], vajaa=True)
    kys("suomi-kansanmusiikki", "Nimeä suomalainen kansanmusiikin esittäjä", L, ["kansanmusiikki"], vajaa=True)
    kys("suomi-lastenmusiikki", "Nimeä suomalainen lastenmusiikin esittäjä", L, ["lasten"], vajaa=True)
    tallenna()

    y = listaykkoset(artistit)
    for laji, lid in (("single", "suomi-ykkossinglet"), ("album", "suomi-ykkosalbumit")):
        LISTAT[lid] = valmis(y[laji])
        mika = "listaykkössingle" if laji == "single" else "listaykkösalbumi"
        # en.wikipedian vuosilistat: singlet 1988-, albumit 2007-.
        alkaen = "vuodesta 1988 alkaen" if laji == "single" else "vuodesta 2007 alkaen"
        u = "single" if laji == "single" else "albumi"
        kys(f"suomi-ykkos{u}", f"Nimeä artisti, jolla on ollut Suomen listaykkös{u} {alkaen}", lid)
        kys(f"suomi-ykkos{u}-suomalainen", f"Nimeä suomalainen artisti tai yhtye, jolla on ollut {mika} {alkaen}", lid, ["suomalainen"], vajaa=True)
        kys(f"suomi-ykkos{u}-ulkomainen", f"Nimeä ulkomainen artisti tai yhtye, jolla on ollut {mika} Suomessa {alkaen}", lid, ["ulkomainen"])
        kys(f"suomi-ykkos{u}-yhtye", f"Nimeä suomalainen yhtye, jolla on ollut {mika} {alkaen}", lid, ["suomalainen", "yhtye"], vajaa=True)
        kys(f"suomi-ykkos{u}-nainen", f"Nimeä suomalainen naisartisti, jolla on ollut {mika} {alkaen}", lid, ["suomalainen", "nainen"], vajaa=True)
        kys(f"suomi-ykkos{u}-mies", f"Nimeä suomalainen miesartisti, jolla on ollut {mika} {alkaen}", lid, ["suomalainen", "mies"], vajaa=True)
    tallenna()

    # Alkukirjaimet: K, M ja S sekä A/H/J/L/P/R/T/V ("artisti tai yhtye") ovat jo pelissä.
    for x in "beinoufgdy":
        kys(f"suomi-alku-{x}", f"Nimeä suomalainen artisti tai yhtye, jonka nimi alkaa {x.upper()}-kirjaimella", L, alku=x, p="kirjain")
    for x in "ahjklmprstv":
        kys(f"suomi-yhtye-alku-{x}", f"Nimeä suomalainen yhtye, jonka nimi alkaa {x.upper()}-kirjaimella", L, ["yhtye"], x, p="kirjain")
    for x in "ahjklmst":
        kys(f"suomi-nainen-alku-{x}", f"Nimeä suomalainen naisartisti, jonka nimi alkaa {x.upper()}-kirjaimella", L, ["nainen"], x, p="kirjain")
        kys(f"suomi-mies-alku-{x}", f"Nimeä suomalainen miesartisti, jonka nimi alkaa {x.upper()}-kirjaimella", L, ["mies"], x, p="kirjain")
    tallenna()
    print(len(K), "kysymystä")


if __name__ == "__main__":
    main()
