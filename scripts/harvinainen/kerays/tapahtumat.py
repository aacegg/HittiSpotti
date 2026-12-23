"""Harvinaisimman keruu: tapahtumat (palkinnot, festivaalit, levy-yhtiöt, tv-kilpailut,
konserttitapahtumat, elokuvamusiikki, musikaalit). Euroviisut ovat euroviisut.py:ssä.

    python3 scripts/harvinainen/kerays/tapahtumat.py

Lähteet: emmagaala.fi/arkisto (Emma-ehdokkaat ja -voittajat 1983–), en.wikipedian
raakateksti, Wikidata SPARQL. Suosio: fi.wikipedian artikkelien katselukerrat 12 kk
(Wikimedia REST), sitelinks ja esiintymiskerrat.
Tulos: scripts/harvinainen/data/kerays/tapahtumat.json
"""
import hashlib, html, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from collections import defaultdict, Counter

HAKEMISTO = os.path.dirname(os.path.abspath(__file__))
JUURI = os.path.dirname(HAKEMISTO)
sys.path.insert(0, JUURI)
sys.path.insert(0, HAKEMISTO)
import wd  # noqa: E402
import euroviisut as ev  # noqa: E402  (raakateksti, mallineiden purku, q-id-haku)

ULOS = os.path.join(JUURI, "data", "kerays", "tapahtumat.json")
LAHTEET = set()
LISTAT, KYSYMYKSET = {}, []


# ---------------------------------------------------------------- haku

def teksti_haku(url, odota=0.7):
    """Mikä tahansa tekstisivu välimuistilla."""
    p = os.path.join(wd.VM, hashlib.sha1(url.encode()).hexdigest() + ".json")
    if os.path.exists(p):
        try:
            d = json.load(open(p))  # sama välimuisti kuin wd.hae: voi olla valmis JSON
            return d["t"] if "t" in d else json.dumps(d)
        except ValueError:
            pass
    for yritys in range(30):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": wd.UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                t = r.read().decode("utf-8")
            break
        except urllib.error.HTTPError as e:
            if e.code == 404:
                t = ""
                break
            time.sleep(min(2 + yritys, 20))
        except Exception:
            time.sleep(4 * (yritys + 1))
    else:
        raise SystemExit("haku epäonnistui " + url[:100])
    json.dump({"t": t}, open(p, "w"))
    time.sleep(odota)
    return t


def sivu(nimi):
    t = ev.raaka(nimi)
    if t:
        LAHTEET.add("en.wikipedia: " + nimi)
    return t or ""


def sparql(k):
    r = wd.sparql(k)
    LAHTEET.add("Wikidata SPARQL")
    return r


def qid(uri):
    return uri.rsplit("/", 1)[1]


def ohjaukset(otsikot):
    """en-wikin otsikko -> Q-id (uudelleenohjaukset seuraten)."""
    tulos = {}
    ots = sorted({o for o in otsikot if o and not re.search(r"[|\[\]{}<>#]", o)})
    for i in range(0, len(ots), 50):
        osa = ots[i:i + 50]
        u = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(
            {"action": "query", "redirects": 1, "titles": "|".join(osa), "prop": "pageprops",
             "ppprop": "wikibase_item", "format": "json", "formatversion": 2})
        d = json.loads(teksti_haku(u, odota=1.2))["query"]
        nor = {x["from"]: x["to"] for x in d.get("normalized", [])}
        red = {x["from"]: x["to"] for x in d.get("redirects", [])}
        sivut = {p["title"]: p.get("pageprops", {}).get("wikibase_item") for p in d.get("pages", [])}
        for o in osa:
            t = nor.get(o, o)
            t = red.get(t, t)
            if sivut.get(t):
                tulos[o] = sivut[t]
    return tulos


# ---------------------------------------------------------------- tiedot ja suosio

TIETO = {}


def tiedot(qt):
    """Q-id -> sitelinks, fi-otsikko, nimet, ihminen, sukupuoli, maat, aliakset."""
    puuttuu = sorted(set(q for q in qt if q and q not in TIETO))
    for i in range(0, len(puuttuu), 200):
        osa = puuttuu[i:i + 200]
        v = " ".join("wd:" + q for q in osa)
        for x in sparql("""SELECT ?x ?s ?fi ?en ?fil ?enl WHERE { VALUES ?x { %s } ?x wikibase:sitelinks ?s.
            OPTIONAL { ?a schema:about ?x; schema:isPartOf <https://fi.wikipedia.org/>; schema:name ?fi. }
            OPTIONAL { ?b schema:about ?x; schema:isPartOf <https://en.wikipedia.org/>; schema:name ?en. }
            OPTIONAL { ?x rdfs:label ?fil. FILTER(LANG(?fil)="fi") }
            OPTIONAL { ?x rdfs:label ?enl. FILTER(LANG(?enl)="en") } }""" % v):
            TIETO[qid(x["x"])] = {"sl": int(x["s"]), "fi": x.get("fi"), "en": x.get("en"), "fil": x.get("fil"),
                                  "enl": x.get("enl"), "p31": set(), "sp": set(), "maa": set(), "al": set(),
                                  "P106": set(), "P136": set(), "P264": set(), "P1303": set(), "P175": set()}
        for x in sparql("""SELECT ?x ?p ?v WHERE { VALUES ?x { %s } VALUES ?p { wdt:P31 wdt:P21 wdt:P27 wdt:P495 wdt:P17 wdt:P106 wdt:P136 wdt:P264 wdt:P1303 wdt:P175 }
            ?x ?p ?v. }""" % v):
            d = TIETO.get(qid(x["x"]))
            if d:
                p = qid(x["p"])
                d[{"P31": "p31", "P21": "sp", "P27": "maa", "P495": "maa", "P17": "maa"}.get(p, p)].add(qid(x["v"]) if "/entity/" in x["v"] else x["v"])
        for x in sparql("""SELECT ?x ?a WHERE { VALUES ?x { %s } ?x skos:altLabel ?a. FILTER(LANG(?a) IN ("fi","en")) }""" % v):
            d = TIETO.get(qid(x["x"]))
            if d:
                d["al"].add(x["a"])
        time.sleep(1.0)


KATSELU = {}


def _katselupolku(otsikko):
    a = urllib.parse.quote(otsikko.replace(" ", "_"), safe="")
    u = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/fi.wikipedia/all-access/user/"
         f"{a}/monthly/2025120100/2026113000")  # sama osoite ja välimuisti kuin wd.katselut
    return u, os.path.join(wd.VM, hashlib.sha1(u.encode()).hexdigest() + ".json")


def _valimuistista(polku):
    try:
        d = json.load(open(polku))
        if "t" in d:
            d = json.loads(d["t"]) if d["t"] else {}
        return sum(i["views"] for i in d.get("items", []))
    except (OSError, ValueError):
        return None


BUDJETTI = [float(os.environ.get("KATSELU_S", "0"))]  # sekunteja uusiin katseluhakuihin


def katselut(jono):
    """jono: [(prioriteetti, fi-otsikko)]. Hakee puuttuvat rauhallisesti aikabudjetin rajoissa."""
    for _, o in sorted(jono, reverse=True):
        if o in KATSELU:
            continue
        u, p = _katselupolku(o)
        n = _valimuistista(p)
        if n is None and BUDJETTI[0] > 0:
            alku = time.time()
            for yritys in range(5):
                try:
                    req = urllib.request.Request(u, headers={"User-Agent": wd.UA})
                    with urllib.request.urlopen(req, timeout=30) as r:
                        d = json.load(r)
                except urllib.error.HTTPError as e:
                    if e.code != 404:
                        time.sleep(1.5 * (yritys + 1))
                        continue
                    d = {"items": []}
                except Exception:
                    time.sleep(2)
                    continue
                json.dump(d, open(p, "w"))
                n = sum(i["views"] for i in d.get("items", []))
                break
            time.sleep(0.6)
            BUDJETTI[0] -= time.time() - alku
        if n is not None:
            KATSELU[o] = n


# ---------------------------------------------------------------- listat

def nrm(s):
    import unicodedata
    s = unicodedata.normalize("NFD", str(s).lower().replace("&", " ja "))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


class Lista:
    """Kerää rivit nimen (tai Q-id:n) mukaan yhdistäen."""

    def __init__(self):
        self.r = {}
        self.alias = {}

    def lisaa(self, nimi, t=(), a=(), q=None, en=None, bonus=0.0, kpl=1):
        nimi = re.sub(r"\s+", " ", str(nimi)).strip(" \"'–-,")
        if not nrm(nimi):
            return None
        avain = ("q", q) if q else ("n", nrm(nimi))
        if not q and nrm(nimi) in self.alias:
            avain = self.alias[nrm(nimi)]
        x = self.r.get(avain)
        if x is None:
            x = self.r[avain] = {"n": nimi, "q": q, "en": en, "t": set(), "a": set(), "bonus": 0.0, "kpl": 0}
        self.alias.setdefault(nrm(nimi), avain)
        x["en"] = x["en"] or en
        x["t"] |= set(t)
        x["a"] |= {v for v in a if v}
        if nimi != x["n"]:
            x["a"].add(nimi)
        x["bonus"] += bonus
        x["kpl"] += kpl
        return x


AMMATIT = {"Q639669", "Q177220", "Q36834", "Q753110", "Q488205", "Q2252262", "Q855091", "Q584301", "Q486748",
           "Q806349", "Q158852", "Q1259917", "Q183945", "Q130857", "Q386854", "Q6168364"}
YHTYELAJIT = {"Q215380", "Q5741069", "Q9212979", "Q2088357", "Q42998", "Q641066", "Q281643", "Q56816954", "Q105756498",
              "Q109940", "Q216337", "Q19351429", "Q1293220"}
TEOSLAJIT = {"Q7366", "Q134556", "Q482994", "Q105543609", "Q208569", "Q222910", "Q169930", "Q11424", "Q5398426", "Q2743"}


def musiikillinen(q):
    d = TIETO.get(q)
    if not d or d["P175"] or d["p31"] & TEOSLAJIT:
        return False
    if "Q5" in d["p31"]:
        return bool(d["P106"] & AMMATIT or d["P264"] or d["P1303"])
    return bool(d["p31"] & YHTYELAJIT or d["P264"] or (d["P136"] and d["maa"]))


def valmis(L, kpl_paino=150, nimi_wd=True, sl_paino=25, ihmiset=False, maatagit=False, vain_muusikot=False, vain_wd=False):
    """Lista -> rivit: hakee Q-id:t, tiedot ja katselut ja laskee suosion."""
    rivit = list(L.r.values())
    q_en = ohjaukset([r["en"] for r in rivit if r["en"] and not r["q"]])
    for r in rivit:
        if not r["q"] and r["en"]:
            r["q"] = q_en.get(r["en"])
    tiedot([r["q"] for r in rivit])
    katselut([(TIETO[r["q"]]["sl"] + 20 * r["kpl"], TIETO[r["q"]]["fi"]) for r in rivit
              if r["q"] in TIETO and TIETO[r["q"]]["fi"]])
    yhd = {}
    for r in rivit:
        d = TIETO.get(r["q"])
        if vain_muusikot and not musiikillinen(r["q"]):
            continue
        if vain_wd and not d:
            continue
        t, a = set(r["t"]), set(r["a"])
        nimi = r["n"]
        kats = sl = 0
        if d:
            sl = d["sl"]
            # puuttuva katselutieto arvioidaan sitelinks-määrästä
            kats = KATSELU.get(d["fi"], 1500 + 250 * sl) if d["fi"] else 0
            if nimi_wd:
                uusi = d["fil"] or (re.sub(r" \([^)]*\)$", "", d["fi"]) if d["fi"] else None) or nimi
                if uusi != nimi:
                    a.add(nimi)
                    nimi = uusi
            for v in (d["fi"], d["en"], d["fil"], d["enl"]):
                if v:
                    a.add(re.sub(r" \([^)]*\)$", "", v))
            a |= {v for v in d["al"] if len(v) < 60}
            if ihmiset:
                if "Q5" in d["p31"]:
                    t.add("ihminen")
                    if "Q6581072" in d["sp"]:
                        t.add("nainen")
                    elif "Q6581097" in d["sp"]:
                        t.add("mies")
                elif d["p31"]:
                    t.add("yhtye")
            if maatagit:
                t |= d["maa"]
        s = kats + sl * sl_paino + r["kpl"] * kpl_paino + r["bonus"] + 1
        for x in list(a) + [nimi]:
            if re.match(r"(?i)the ", x):
                a.add(x[4:])
        a = sorted(x for x in a if nrm(x) and nrm(x) != nrm(nimi))
        k = nrm(nimi)
        if k in yhd:
            y = yhd[k]
            y["s"] = max(y["s"], round(s, 1))
            y["t"] = sorted(set(y["t"]) | t)
            y["a"] = sorted(set(y.get("a", [])) | set(a))
            continue
        yhd[k] = {"n": nimi, "s": round(float(s), 1), "t": sorted(t)}
        if a:
            yhd[k]["a"] = a
    return sorted(yhd.values(), key=lambda r: -r["s"])


def kysy(qid_, k, lista, t=None, vajaa=False):
    ehto = {"t": t} if t else {}
    n = sum(1 for r in LISTAT[lista] if all(set(g) & set(r.get("t", [])) for g in ehto.get("t", [])))
    if n < 30:
        print("  (ohitettu, vain %d: %s)" % (n, qid_))
        return
    q = {"id": qid_, "k": k, "l": lista, "p": "tapahtumat"}
    if ehto:
        q["e"] = ehto
    if vajaa:
        q["vajaa"] = True
    KYSYMYKSET[:] = [x for x in KYSYMYKSET if x["id"] != qid_] + [q]


def tallenna():
    kaytossa = {q["l"] for q in KYSYMYKSET}
    with open(ULOS, "w") as f:
        json.dump({"aihe": "tapahtumat", "lahteet": sorted(LAHTEET),
                   "listat": {k: v for k, v in LISTAT.items() if k in kaytossa},
                   "kysymykset": KYSYMYKSET}, f, ensure_ascii=False, indent=1)
    print("tallennettu:", len(KYSYMYKSET), "kysymystä", flush=True)


# ================================================================ 1. EMMA

EMMA_URL = "https://emmagaala.fi/arkisto/"


def emma_rivit():
    t = teksti_haku(EMMA_URL)
    LAHTEET.add("emmagaala.fi/arkisto (Emma-ehdokkaat ja -voittajat 1983–)")
    out = []
    for m in re.finditer(r'<li class="listing-item"><span class="title">(.*?)</span>(.*?)</li>', t, re.S):
        otsikko = html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip()
        cats = [html.unescape(c) for c in re.findall(r'/category/[^"]*">([^<]+)</a>', m.group(2))]
        vuosi = next((int(c) for c in cats if c.isdigit()), None)
        kat = " ".join(c for c in cats if not c.isdigit() and c not in ("Emma", "Voittaja", "Ehdokas"))
        if vuosi and otsikko:
            out.append((otsikko, vuosi, kat.lower(), "Voittaja" in cats))
    return out


def suomalaiset():
    out = {}
    for r in sorted(json.load(open(os.path.join(JUURI, "data", "wd-suomalaiset.json"))), key=lambda r: r.get("s", 0) + r.get("w", 0)):
        for n in [r["n"]] + r.get("a", []):
            out[nrm(n)] = r
    LAHTEET.add("Wikidata (data/wd-suomalaiset.json)")
    return out


def nimihaku(nimet):
    """Tarkka nimi -> Q-id muusikoille ja yhtyeille (suurin sitelinks voittaa)."""
    tulos = {}
    nimet = sorted(n for n in set(nimet) if n and '"' not in n and "\\" not in n and len(n) < 50)
    ammatit = {"Q639669", "Q177220", "Q36834", "Q753110", "Q488205", "Q2252262", "Q855091", "Q584301", "Q486748",
               "Q806349", "Q158852", "Q1259917", "Q183945"}
    lajit = {"Q215380", "Q5741069", "Q9212979", "Q2088357", "Q42998", "Q641066", "Q281643", "Q56816954", "Q105756498", "Q109940"}
    for i in range(0, len(nimet), 60):
        osa = nimet[i:i + 60]
        v = " ".join('"%s"@fi "%s"@en "%s"@mul' % (n, n, n) for n in osa)
        r = sparql("""SELECT ?l ?x ?s ?k ?o WHERE { hint:Query hint:optimizer "None". VALUES ?l { %s }
              ?x rdfs:label ?l. ?x wikibase:sitelinks ?s. ?x wdt:P31 ?k. OPTIONAL { ?x wdt:P106 ?o } }""" % v)
        for x in r:
            k, o = qid(x["k"]), qid(x["o"]) if "o" in x else None
            if not (k in lajit or (k == "Q5" and o in ammatit)):
                continue
            l, s = x["l"], int(x["s"])
            if l not in tulos or s > tulos[l][1]:
                tulos[l] = (qid(x["x"]), s)
        time.sleep(1.2)
    return {k: v[0] for k, v in tulos.items()}


def siisti_osa(s):
    s = s.split(";;")[0]
    s = re.sub(r"(?i)\s*/?\s*ohjaaja.*$", "", s)
    s = re.split(r"(?i)\s*(?:,|/|\()?\s*\b(?:säv|san|sov)\.|\s+written by |\s*/\s*(?:ohj|ohjaaja)", s)[0]
    return s.strip(" \"”“',;/")


EMMA_HENKILO = ("tuottaja", "musiikintekijä", "sävellys", "kultainen", "tuomari")
EMMA_GENRE = [("rock", ("rock",)), ("metalli", ("metalli",)), ("iskelma", ("iskelm",)), ("rap", ("rap", "hiphop", "hip hop")),
              ("jazz", ("jazz",)), ("etno", ("etno",)), ("klassinen", ("klassi",)), ("lasten", ("lasten",)),
              ("pop", ("vuoden pop", "pop-albumi", "pop/rock", "pop- / rock", "poptulokas")), ("alternative", ("alternative",))]


KUOLLEET_SAVELTAJAT = re.compile(r"Sibelius|Mozart|Beethoven|Bach|Brahms|Schubert|Schumann|Chopin|Tšaikovsk|Tchaikovsk|Mahler|Bart[oó]k|Šostakovit|Shostakovich|Prokofjev|Prokofiev|Stravinsk|Debussy|Ravel|Grieg|Nielsen|Madetoja|Melartin|Klami|Merikanto|Crusell|Haydn|Vivaldi|H[aä]ndel|Handel|Liszt|Wagner|Verdi|Strauss|Dvo[rř]|Rahmaninov|Rachmaninov|Englund|Rameau")


def emma():
    R = emma_rivit()
    wds = suomalaiset()
    tunnetut = set(wds)
    for o, v, k, w in R:
        if " – " not in o and any(s in k for s in ("yhtye", "solisti", "artisti", "tulokas", "vienti")):
            tunnetut.add(nrm(o))

    def osat(o):
        o2 = siisti_osa(o)
        p = o2.split(" – ")
        return p

    def on_tunnettu(s):
        if nrm(s) in tunnetut:
            return 2
        for x in re.split(r"(?i)\s+(?:feat\.?|ft\.?|featuring)\s+|\s*[&,/]\s*|\s+ja\s+", s):
            if nrm(x) in tunnetut:
                return 1
        return 0

    paatos, tapa = {}, defaultdict(Counter)
    for i, (o, v, k, w) in enumerate(R):
        p = osat(o)
        if len(p) < 2:
            continue
        a, b = on_tunnettu(p[0]), on_tunnettu(p[-1])
        if a != b:
            paatos[i] = "eka" if a > b else "vika"
            tapa[(v, k)][paatos[i]] += 1
            tapa[v][paatos[i]] += 1
    for i, (o, v, k, w) in enumerate(R):
        if len(osat(o)) >= 2 and i not in paatos:
            c = tapa.get((v, k)) or tapa.get(v) or Counter(eka=1)
            paatos[i] = c.most_common(1)[0][0]

    artistit, albumit, biisit = Lista(), Lista(), Lista()
    teosten_tekijat = []
    for i, (o, v, k, w) in enumerate(R):
        p = osat(o)
        teos = None
        if len(p) >= 2:
            if paatos[i] == "eka":
                art, teos = p[0], " – ".join(p[1:])
            else:
                art, teos = p[-1], " – ".join(p[:-1])
        else:
            art = p[0] if p else ""
            if any(s in k for s in ("biisi", "albumi", "sävellys", "video")) and nrm(art) not in tunnetut:
                continue  # pelkkä teoksen tai henkilön nimi
        art, teos = siisti_osa(art), siisti_osa(teos or "")
        henkilo = any(s in k for s in EMMA_HENKILO)
        tag = {"ehdokas", f"e-{v // 10 * 10}"}
        if w:
            tag |= {"voittaja", f"v-{v // 10 * 10}"}
        for g, avaimet in EMMA_GENRE:
            if any(s in k for s in avaimet):
                tag.add("g-" + g)
                if w:
                    tag.add("vg-" + g)
        if "tulokas" in k:
            tag.add("tulokas")
        if "naissolisti" in k:
            tag |= {"nainen", "ihminen"}
        if "miessolisti" in k:
            tag |= {"mies", "ihminen"}
        if re.search(r"yhtye(?!/)", k) and "artisti" not in k:
            tag.add("yhtye")
        if "ulkomai" in k:
            tag.add("ulko")

        # artistit
        nimet = []
        if art:
            if nrm(art) in wds or (nrm(art) in tunnetut and not re.search(r"(?i)\bfeat", art)):
                nimet = [art]
            else:
                nimet = [x.strip() for x in re.split(r"(?i)\s*\(?\s*\b(?:feat\.?|ft\.?|featuring)\s+|\s*[,/]\s*|\s+&\s+", art)]
                if " & " in art and not re.search(r"[,/]|feat", art) and not all(nrm(x) in tunnetut for x in nimet):
                    nimet = [art]
                nimet = [x.strip(" )") for x in nimet if len(nrm(x)) > 1]
        nimet = [n for n in nimet if nrm(n) in tunnetut or (len(n) < 45 and not re.search(r"\d\s*&|[:;”“]|(?i:sinfonia \d|konsertto|requiem)", n))]
        if "g-klassinen" in tag:
            nimet = [n for n in nimet if not KUOLLEET_SAVELTAJAT.search(n)]
        for n in nimet:
            tg = set(tag)
            if len(nimet) > 1:
                tg -= {"nainen", "mies", "ihminen", "yhtye"}
            if henkilo and nrm(n) not in tunnetut:
                continue
            artistit.lisaa(n, tg)

        # teokset
        if teos and art and len(teos) < 90 and not henkilo:
            monta = " / " in teos
            albumi = any(s in k for s in ("albumi", "levy", "debyytti", "jazz", "etno", "klassi", "lasten", "alternative", "metalli", "kriitikoiden")) and not monta
            biisi = any(s in k for s in ("biisi", "sävellys", "video")) or (k == "vuoden iskelmä" and v < 1995)
            for t_ in ([teos] if not biisi else teos.split(" / ")):
                t_ = t_.strip(" \"”“'")
                if not nrm(t_):
                    continue
                tg = {x for x in tag if x in ("ehdokas", "voittaja") or x[:2] in ("e-", "v-", "g-", "vg")}
                if albumi or biisi:
                    (biisit if biisi else albumit).lisaa(t_, tg, a=[f"{art} {t_}"])
                    teosten_tekijat.append(("b" if biisi else "a", nrm(t_), nrm(art)))

    # Q-id:t
    puuttuu = []
    for r in artistit.r.values():
        x = wds.get(nrm(r["n"]))
        if x:
            r["q"] = x["q"]
            r["a"] |= set(x.get("a", []))
            if x.get("t") == "yhtye":
                r["t"].add("yhtye")
        else:
            puuttuu.append(r["n"])
    h = nimihaku(puuttuu)
    for r in artistit.r.values():
        if not r["q"]:
            r["q"] = h.get(r["n"])
    rivit = valmis(artistit, kpl_paino=250, nimi_wd=False, ihmiset=True)
    for r in rivit:
        t = set(r["t"])
        if "yhtye" in t and t & {"mies", "nainen"}:
            if "ihminen" in t:
                t.discard("yhtye")
        r["t"] = sorted(t)
    LISTAT["tapahtumat-emma-artistit"] = rivit

    suosio = {nrm(r["n"]): r["s"] for r in rivit}
    for tunnus, L, merkki in (("tapahtumat-emma-albumit", albumit, "a"), ("tapahtumat-emma-biisit", biisit, "b")):
        tek = defaultdict(set)
        for m, t_, a_ in teosten_tekijat:
            if m == merkki:
                tek[t_].add(a_)
        out = []
        for r in L.r.values():
            r["a"].add(re.sub(r"\s*\((?:feat|ft)\.?[^)]*\)", "", r["n"], flags=re.I))
            s = max([suosio.get(a, 500) for a in tek[nrm(r["n"])]] or [500])
            s = s ** 0.8 * (1 + 0.5 * ("voittaja" in r["t"])) + 40 * r["kpl"]
            rivi = {"n": r["n"], "s": round(s, 1), "t": sorted(r["t"])}
            a = sorted(x for x in r["a"] if nrm(x) != nrm(r["n"]))
            if a:
                rivi["a"] = a
            out.append(rivi)
        LISTAT[tunnus] = sorted(out, key=lambda r: -r["s"])

    A = "tapahtumat-emma-artistit"
    V = ["voittaja"]
    kysy("tapahtumat-emma-voittaja", "Nimeä Emma-palkittu artisti tai yhtye", A, [V])
    kysy("tapahtumat-emma-ehdokas", "Nimeä Emma-ehdokkaana ollut artisti tai yhtye", A, [["ehdokas"]])
    kysy("tapahtumat-emma-yhtye", "Nimeä Emma-palkittu yhtye", A, [V, ["yhtye"]])
    kysy("tapahtumat-emma-nainen", "Nimeä Emma-palkittu naisartisti", A, [V, ["nainen"]])
    kysy("tapahtumat-emma-mies", "Nimeä Emma-palkittu miesartisti", A, [V, ["mies"]])
    for vk in (1980, 1990, 2000, 2010, 2020):
        kysy(f"tapahtumat-emma-{vk}", f"Nimeä {vk}-luvulla Emma-palkittu artisti tai yhtye", A, [[f"v-{vk}"]])
        kysy(f"tapahtumat-emma-ehd-{vk}", f"Nimeä {vk}-luvulla Emma-ehdokkaana ollut artisti tai yhtye", A, [[f"e-{vk}"]])
    for g, teksti in (("rock", "rockin"), ("metalli", "metallin"), ("iskelma", "iskelmän"), ("rap", "rapin tai hiphopin"),
                      ("jazz", "jazzin"), ("etno", "etnomusiikin"), ("klassinen", "klassisen musiikin"),
                      ("lasten", "lastenmusiikin"), ("pop", "popin"), ("alternative", "vaihtoehtomusiikin")):
        kysy(f"tapahtumat-emma-g-{g}", f"Nimeä artisti tai yhtye, joka on ollut Emma-ehdokkaana {teksti} sarjassa", A, [["g-" + g]])
    kysy("tapahtumat-emma-tulokas", "Nimeä Emman tulokassarjassa ehdolla ollut artisti tai yhtye", A, [["tulokas"]])
    kysy("tapahtumat-emma-albumi-v", "Nimeä Emma-palkittu albumi", "tapahtumat-emma-albumit", [V])
    kysy("tapahtumat-emma-albumi-e", "Nimeä Emma-ehdokkaana ollut albumi", "tapahtumat-emma-albumit", [["ehdokas"]])
    kysy("tapahtumat-emma-biisi-e", "Nimeä Emma-ehdokkaana ollut kappale", "tapahtumat-emma-biisit", [["ehdokas"]])
    kysy("tapahtumat-emma-biisi-v", "Nimeä Emma-palkittu kappale", "tapahtumat-emma-biisit", [V])


# ================================================================ 2. apurit wikitaulukoille

def rivit_taulukoista(nimi, osio=None):
    """[(sarakkeet, solut, voittaja?)] sivun taulukoista."""
    s = ev.poista_viitteet(sivu(nimi))
    if osio:
        s = osio(s)
    out = []
    for _, sar, data, _a in ev.taulukot("\n" + s):
        for r in data:
            out.append((sar, r))
    return out


def linkkikohteet(raaka):
    """Solun linkit (kohde, näyttönimi); sortname-mallineet linkeiksi."""
    def sn(m):
        osat = [o for o in m.group(1).split("|") if "=" not in o]
        nimi = " ".join(x.strip() for x in osat[:2] if x.strip())
        kohde = osat[2].strip() if len(osat) > 2 and osat[2].strip() else nimi
        return "[[%s|%s]]" % (kohde, nimi)
    raaka = re.sub(r"\{\{\s*[Ss]ortname\s*\|([^{}]*)\}\}", sn, raaka)
    return ev.linkit(raaka)


def muoto(nimi):
    return re.sub(r" \((?:band|singer|musician|rapper|group|duo|song|album|[^)]*(?:band|singer|song|album|musician|rapper|group)[^)]*)\)$", "", nimi)


def osio_valilta(alku, loppu=None):
    def f(s):
        m = re.search(r"^==+\s*%s.*?==+\s*$" % alku, s, re.M)
        if not m:
            raise SystemExit("osio puuttuu: " + alku)
        t = s[m.end():]
        if loppu:
            n = re.search(r"^==+\s*%s.*?==+\s*$" % loppu, t, re.M)
            if n:
                t = t[:n.start()]
        return t
    return f


def vuodet(tag_set, v):
    tag_set.add("v-%d" % (v // 10 * 10))


# ================================================================ 3. Grammy

def grammy_taulut(nimi):
    """[(vuosi, voittaja?, [solut])] 'vuosi | ... ' -taulukoista; vuoden 1. rivi = voittaja."""
    out, nahty = [], set()
    s = ev.poista_viitteet(sivu(nimi))
    for _, sar, data, _a in ev.taulukot(s):
        if not sar or ev.sarake(sar, "year") != 0:
            continue
        for r in data:
            m = re.search(r"\b(19[5-9]\d|20[0-3]\d)\b", ev.teksti(r[0][0]))
            if not m:
                continue
            v = int(m.group(1))
            out.append((v, v not in nahty, sar, r))
            nahty.add(v)
    return out


def grammy():
    artistit, albumit, levyt, laulut, uudet = Lista(), Lista(), Lista(), Lista(), Lista()

    def artisti(solu, tagit):
        for kohde, nimi in linkkikohteet(solu):
            artistit.lisaa(muoto(nimi), tagit, en=kohde)

    def tagit(v, voitto, extra):
        t = {"ehdokas", extra} | ({"voittaja", "v-%d" % (v // 10 * 10)} if voitto else set())
        t.add("e-%d" % (v // 10 * 10))
        return t

    def teos(L, solu, taiteilija, t):
        txt = ev.teksti(solu)
        m = re.search(r'"(.+?)"', txt)
        nimi = m.group(1) if m else re.sub(r"\s*\([^)]*\)$", "", txt).strip(" *†‡")
        if not nimi or len(nimi) > 90:
            return
        lk = [k for k, _ in linkkikohteet(solu)]
        art = [muoto(n) for _, n in linkkikohteet(taiteilija)] or [ev.teksti(taiteilija)]
        L.lisaa(nimi, t, a=["%s %s" % (art[0], nimi)], en=lk[0] if lk else None)

    for sivunimi, L, extra, teossarake in (
            ("Grammy Award for Album of the Year", albumit, "aoty", ("album",)),
            ("Grammy Award for Record of the Year", levyt, "roty", ("record", "single", "song", "work")),
            ("Grammy Award for Song of the Year", laulut, "soty", ("song", "work"))):
        for v, voitto, sar, r in grammy_taulut(sivunimi):
            i = ev.sarake(sar, *teossarake)
            j = ev.sarake(sar, "artist", "performing", "performer")
            if i is None or j is None or max(i, j) >= len(r):
                continue
            t = tagit(v, voitto, extra)
            teos(L, r[i][0], r[j][0], t)
            artisti(r[j][0], t)
    for v, voitto, sar, r in grammy_taulut("Grammy Award for Best New Artist"):
        if len(r) < 2:
            continue
        t = tagit(v, voitto, "bna")
        for kohde, nimi in linkkikohteet(r[1][0]):
            uudet.lisaa(muoto(nimi), t, en=kohde)
            artistit.lisaa(muoto(nimi), t, en=kohde)

    # kaikkien kategorioiden voittajat Wikidatasta (vajaa mutta laaja)
    r = sparql("""SELECT DISTINCT ?x WHERE { { ?a wdt:P31 wd:Q41254 } UNION { ?a wdt:P361+ wd:Q41254 } ?x wdt:P166 ?a }""")
    wdn = {qid(x["x"]) for x in r}
    tiedot(wdn)
    olemassa = ohjaukset([x["en"] for x in artistit.r.values() if x["en"]])
    on = {}
    for x in artistit.r.values():
        x["q"] = olemassa.get(x["en"])
        if x["q"]:
            on[x["q"]] = x
    for q_ in wdn:
        d = TIETO.get(q_)
        if not d or not (d["en"] or d["enl"]):
            continue
        if q_ in on:
            on[q_]["t"].add("voittaja")
        elif musiikillinen(q_):
            artistit.lisaa(d["enl"] or d["en"], {"voittaja"}, q=q_, kpl=1)

    LISTAT["tapahtumat-grammy-artistit"] = valmis(artistit, ihmiset=True, vain_muusikot=True)
    LISTAT["tapahtumat-grammy-albumit"] = valmis(albumit, nimi_wd=False)
    LISTAT["tapahtumat-grammy-levyt"] = valmis(levyt, nimi_wd=False)
    LISTAT["tapahtumat-grammy-laulut"] = valmis(laulut, nimi_wd=False)
    LISTAT["tapahtumat-grammy-uudet"] = valmis(uudet, ihmiset=True)

    A, V = "tapahtumat-grammy-artistit", ["voittaja"]
    kysy("tapahtumat-grammy-voittaja", "Nimeä Grammy-palkittu artisti tai yhtye", A, [V])
    kysy("tapahtumat-grammy-yhtye", "Nimeä Grammy-palkittu yhtye", A, [V, ["yhtye"]], vajaa=True)
    kysy("tapahtumat-grammy-nainen", "Nimeä Grammy-palkittu naisartisti", A, [V, ["nainen"]], vajaa=True)
    kysy("tapahtumat-grammy-mies", "Nimeä Grammy-palkittu miesartisti", A, [V, ["mies"]], vajaa=True)
    kysy("tapahtumat-grammy-aoty-art", "Nimeä artisti, joka on ollut ehdolla vuoden albumin Grammyn saajaksi", A, [["aoty"]])
    kysy("tapahtumat-grammy-albumi-v", "Nimeä vuoden albumin Grammyn voittanut albumi", "tapahtumat-grammy-albumit", [V])
    kysy("tapahtumat-grammy-albumi-e", "Nimeä vuoden albumin Grammy-ehdokkaana ollut albumi", "tapahtumat-grammy-albumit", [["ehdokas"]])
    kysy("tapahtumat-grammy-levy-v", "Nimeä vuoden levyn (Record of the Year) Grammyn voittanut kappale", "tapahtumat-grammy-levyt", [V])
    kysy("tapahtumat-grammy-levy-e", "Nimeä vuoden levyn (Record of the Year) Grammy-ehdokkaana ollut kappale", "tapahtumat-grammy-levyt", [["ehdokas"]])
    kysy("tapahtumat-grammy-laulu-e", "Nimeä vuoden laulun (Song of the Year) Grammy-ehdokkaana ollut kappale", "tapahtumat-grammy-laulut", [["ehdokas"]])
    kysy("tapahtumat-grammy-uusi-v", "Nimeä parhaan uuden artistin Grammyn voittaja", "tapahtumat-grammy-uudet", [V])
    kysy("tapahtumat-grammy-uusi-e", "Nimeä parhaan uuden artistin Grammy-ehdokkaana ollut artisti tai yhtye", "tapahtumat-grammy-uudet", [["ehdokas"]])


# ================================================================ 4. Rock and Roll Hall of Fame, Brit, Polar, Mercury

def rrhof():
    L = Lista()
    s = ev.poista_viitteet(sivu("List of Rock and Roll Hall of Fame inductees"))
    for alku, loppu, tagi in (("Performers", "Early influence", "esiintyja"), ("Early influence", "Non-performers", "vaikuttaja"),
                              ("Award for Musical Excellence", "Singles", "muu")):
        osa = osio_valilta(alku, loppu)(s)
        for _, sar, data, _a in ev.taulukot("\n" + osa):
            i, y = ev.sarake(sar, "name", "inductee", "artist"), ev.sarake(sar, "year")
            if i is None:
                print("rrhof: sarakkeet", sar)
                continue
            for r in data:
                if i >= len(r):
                    continue
                m = re.search(r"(19|20)\d\d", ev.teksti(r[y][0])) if y is not None else None
                lk = linkkikohteet(r[i][0])
                nimi = muoto(lk[0][1]) if lk else ev.teksti(r[i][0])
                t = {tagi}
                if m:
                    vuodet(t, int(m.group()))
                L.lisaa(nimi, t, en=lk[0][0] if lk else None)
    LISTAT["tapahtumat-rrhof"] = valmis(L, ihmiset=True)
    A = "tapahtumat-rrhof"
    kysy("tapahtumat-rrhof", "Nimeä Rock and Roll Hall of Fameen valittu artisti tai yhtye", A)
    kysy("tapahtumat-rrhof-yhtye", "Nimeä Rock and Roll Hall of Fameen valittu yhtye", A, [["yhtye"]])
    kysy("tapahtumat-rrhof-nainen", "Nimeä Rock and Roll Hall of Fameen valittu nainen", A, [["nainen"]])
    for vk in (1980, 1990, 2000, 2010, 2020):
        kysy("tapahtumat-rrhof-%d" % vk, "Nimeä %d-luvulla Rock and Roll Hall of Fameen valittu artisti tai yhtye" % vk, A, [["v-%d" % vk]])


BRIT = ["British Male Solo Artist", "British Female Solo Artist", "British Group", "International Male Solo Artist",
        "International Female Solo Artist", "International Group", "British Breakthrough Act", "British Single",
        "British Album", "International Breakthrough Act", "British Solo Artist", "International Solo Artist",
        "British Pop Act", "British Rock/Alternative Act", "British Dance Act"]


def brit():
    L = Lista()
    for k in BRIT:
        nimi = "Brit Award for " + k
        s = ev.poista_viitteet(sivu(nimi))
        for _, sar, data, _a in ev.taulukot(s):
            i = ev.sarake(sar, "artist", "group", "act", "recipient", "performer", "nominee", "winner")
            y = ev.sarake(sar, "year")
            if i is None:
                continue
            nahty = set()
            for r in data:
                if i >= len(r):
                    continue
                m = re.search(r"(19|20)\d\d", ev.teksti(r[y if y is not None else 0][0]))
                v = int(m.group()) if m else None
                voitto = v is not None and v not in nahty
                nahty.add(v)
                t = {"ehdokas", "kv" if k.startswith("International") else "br"}
                if voitto:
                    t.add("voittaja")
                for kohde, n in linkkikohteet(r[i][0]):
                    L.lisaa(muoto(n), t, en=kohde)
    LISTAT["tapahtumat-brit"] = valmis(L, ihmiset=True, vain_muusikot=True)
    A, V = "tapahtumat-brit", ["voittaja"]
    kysy("tapahtumat-brit-voittaja", "Nimeä Brit Awards -voittaja (artisti tai yhtye)", A, [V])
    kysy("tapahtumat-brit-ehdokas", "Nimeä Brit Awards -ehdokkaana ollut artisti tai yhtye", A, [["ehdokas"]])
    kysy("tapahtumat-brit-kv", "Nimeä kansainvälisessä sarjassa Brit Awards -ehdokkaana ollut artisti tai yhtye", A, [["kv"]])
    kysy("tapahtumat-brit-nainen", "Nimeä Brit Awards -ehdokkaana ollut nainen", A, [["nainen"]])
    kysy("tapahtumat-brit-yhtye", "Nimeä Brit Awards -ehdokkaana ollut yhtye", A, [["yhtye"]])


def muut_palkinnot():
    L = Lista()
    for _, sar, data, _a in ev.taulukot(ev.poista_viitteet(sivu("Polar Music Prize"))):
        i = ev.sarake(sar, "laureate", "name", "recipient", "winner")
        if i is None:
            continue
        for r in data:
            if i < len(r):
                lk = linkkikohteet(r[i][0])
                if lk:
                    L.lisaa(muoto(lk[0][1]), {"polar"}, en=lk[0][0])
    LISTAT["tapahtumat-polar"] = valmis(L, vain_muusikot=True)
    kysy("tapahtumat-polar", "Nimeä Polar-musiikkipalkinnon saaja", "tapahtumat-polar")

    albumit, artistit = Lista(), Lista()
    osa = osio_valilta("Winners and shortlisted nominees", "Artists with multiple wins")(ev.poista_viitteet(sivu("Mercury Prize")))
    for rivi in osa.split("\n"):
        rivi = re.sub(r"\{\{nowrap\|\s*(.*?)\}\}", r"\1", rivi)
        if not re.match(r"[|*]", rivi) or "–" not in rivi or "''" not in rivi:
            continue
        art, alb = rivi.split("–", 1)
        t = {"ehdokas"} | ({"voittaja"} if rivi.startswith("|") else set())
        for kohde, n in linkkikohteet(art.split("|", 1)[1] if art.startswith("|style") else art):
            artistit.lisaa(muoto(n), t, en=kohde)
        lk = linkkikohteet(alb)
        nimi = ev.teksti(alb).strip(" *†‡")
        if nimi and len(nimi) < 80:
            albumit.lisaa(nimi, t, en=lk[0][0] if lk else None)
    LISTAT["tapahtumat-mercury"] = valmis(artistit)
    LISTAT["tapahtumat-mercury-albumit"] = valmis(albumit, nimi_wd=False)
    kysy("tapahtumat-mercury", "Nimeä Mercury Prize -ehdokkaana ollut artisti tai yhtye", "tapahtumat-mercury")
    kysy("tapahtumat-mercury-albumi", "Nimeä Mercury Prize -ehdokkaana ollut albumi", "tapahtumat-mercury-albumit")


# ================================================================ 5. konsertit ja festivaaliesiintyjät

def osa_tekstista(nimi, alku, loppu=None):
    return osio_valilta(alku, loppu)(ev.poista_viitteet(sivu(nimi)))


def lisaa_linkit(L, teksti_, tagit=("x",)):
    for kohde, n in linkkikohteet(teksti_):
        L.lisaa(muoto(n), set(tagit), en=kohde)


def sarakkeesta(L, teksti_, nimet, tagit=("x",)):
    for _, sar, data, _a in ev.taulukot("\n" + teksti_):
        i = ev.sarake(sar, *nimet)
        if i is None:
            continue
        for r in data:
            if i < len(r):
                lisaa_linkit(L, r[i][0], tagit)


def tapahtuma(tunnus, L, kysymys):
    LISTAT[tunnus] = valmis(L, kpl_paino=100, ihmiset=True, vain_muusikot=True)
    print(tunnus, len(LISTAT[tunnus]))
    kysy(tunnus, kysymys, tunnus)


def konsertit():
    L = Lista()
    sarakkeesta(L, osa_tekstista("Woodstock", "Artists", "Declined"), ("artist",))
    tapahtuma("tapahtumat-woodstock", L, "Nimeä Woodstockissa 1969 esiintynyt artisti tai yhtye")

    L = Lista()
    sarakkeesta(L, osa_tekstista("Live Aid", "Performances", "Notable absences"), ("performer",))
    tapahtuma("tapahtumat-liveaid", L, "Nimeä Live Aidissa 1985 esiintynyt artisti tai yhtye")

    L = Lista()
    sarakkeesta(L, ev.poista_viitteet(sivu("List of Super Bowl halftime shows")), ("performer",))
    tapahtuma("tapahtumat-superbowl", L, "Nimeä Super Bowlin puoliaikashow'ssa esiintynyt artisti tai yhtye")

    L = Lista()
    for rivi in ev.poista_viitteet(sivu("List of Glastonbury Festival line-ups")).split("\n"):
        if rivi.startswith(("*", "|", "'''")):
            lisaa_linkit(L, rivi)
    tapahtuma("tapahtumat-glastonbury", L, "Nimeä Glastonbury-festivaalilla esiintynyt artisti tai yhtye")

    L = Lista()
    for rivi in ev.poista_viitteet(sivu("Lollapalooza lineups by year")).split("\n"):
        if not re.search(r"(?i)cancel|\bwas\b|\bwere\b|\bdeath\b", rivi):
            lisaa_linkit(L, rivi)
    tapahtuma("tapahtumat-lollapalooza", L, "Nimeä Lollapalooza-festivaalilla esiintynyt artisti tai yhtye")

    L = Lista()
    lisaa_linkit(L, osa_tekstista("Monterey Pop Festival", "Performers", "See also"))
    lisaa_linkit(L, osa_tekstista("Isle of Wight Festival 1970", "Artists lineup", "Planning").split("The event had")[0])
    for rivi in osa_tekstista("Isle of Wight Festival 1970", "Performances", "Films").split("\n"):
        if rivi.startswith(("*", ";", "=")):
            lk = linkkikohteet(rivi)
            if lk:
                L.lisaa(muoto(lk[0][1]), {"x"}, en=lk[0][0])
    sarakkeesta(L, osa_tekstista("Woodstock", "Artists", "Declined"), ("artist",))
    tapahtuma("tapahtumat-60-festarit", L,
              "Nimeä Woodstockissa, Montereyssa (1967) tai Isle of Wightilla (1970) esiintynyt artisti tai yhtye")

    L = Lista()
    for rivi in osa_tekstista("Freddie Mercury Tribute Concert", "Performances", "Reception").split("\n"):
        if re.match(r"#[^*:#]", rivi) or (rivi.startswith("#*") and "with " in rivi):
            lisaa_linkit(L, rivi)
    for rivi in osa_tekstista("Do They Know It's Christmas?", "Personnel").split("\n==")[0].split("\n"):
        if rivi.startswith("*"):
            lk = linkkikohteet(rivi)
            if lk:
                L.lisaa(muoto(lk[0][1]), {"x"}, en=lk[0][0])
    sarakkeesta(L, osa_tekstista("Live Aid", "Performances", "Notable absences"), ("performer",))
    tapahtuma("tapahtumat-hyvantekevaisyys", L,
              "Nimeä Live Aidissa, Band Aid -levytyksellä tai Freddie Mercuryn muistokonsertissa mukana ollut artisti")


# ================================================================ 6. Oscar-musiikki

def oscar():
    for sivunimi, tunnus, sarakkeet in (
            ("Academy Award for Best Original Song", "laulu", ("song",)),
            ("Academy Award for Best Original Score", "saveltaja", ("composer", "nominee", "recipient", "winner"))):
        L = Lista()
        nahty = set()
        for _, sar, data, _a in ev.taulukot(ev.poista_viitteet(sivu(sivunimi))):
            i, y, f = ev.sarake(sar, *sarakkeet), ev.sarake(sar, "year"), ev.sarake(sar, "film")
            if i is None or y is None:
                continue
            for r in data:
                if i >= len(r):
                    continue
                m = re.search(r"(19|20)\d\d", ev.teksti(r[y][0]))
                if not m:
                    continue
                v = int(m.group())
                voitto = (v, _a) not in nahty
                nahty.add((v, _a))
                t = {"ehdokas", "v-%d" % (v // 10 * 10)} | ({"voittaja"} if voitto else set())
                if tunnus == "laulu":
                    txt = ev.teksti(r[i][0])
                    mm = re.search(r'"(.+?)"', txt)
                    nimi = mm.group(1) if mm else txt
                    lk = linkkikohteet(r[i][0])
                    elok = ev.teksti(r[f][0]) if f is not None and f < len(r) else ""
                    if nimi and len(nimi) < 90:
                        L.lisaa(nimi, t, a=["%s %s" % (elok, nimi)] if elok else [], en=lk[0][0] if lk else None)
                else:
                    for kohde, n in linkkikohteet(r[i][0]):
                        L.lisaa(muoto(n), t, en=kohde)
        LISTAT["tapahtumat-oscar-" + tunnus] = [r for r in valmis(L, nimi_wd=False) if "Music Department" not in r["n"]]
    kysy("tapahtumat-oscar-laulu-v", "Nimeä parhaan alkuperäisen laulun Oscarin voittanut kappale", "tapahtumat-oscar-laulu", [["voittaja"]])
    kysy("tapahtumat-oscar-laulu-e", "Nimeä parhaan laulun Oscar-ehdokkaana ollut kappale", "tapahtumat-oscar-laulu", [["ehdokas"]])
    kysy("tapahtumat-oscar-sav-v", "Nimeä parhaan elokuvamusiikin Oscarin voittanut säveltäjä", "tapahtumat-oscar-saveltaja", [["voittaja"]])
    kysy("tapahtumat-oscar-sav-e", "Nimeä parhaan elokuvamusiikin Oscar-ehdokkaana ollut säveltäjä", "tapahtumat-oscar-saveltaja", [["ehdokas"]])


# ================================================================ 7. tv-kilpailut

def umk():
    L, B = Lista(), Lista()
    for v in range(2012, 2028):
        for _, sar, data, _a in ev.taulukot(ev.poista_viitteet(sivu("Uuden Musiikin Kilpailu %d" % v))):
            i, j = ev.sarake(sar, "artist"), ev.sarake(sar, "song")
            if i is None or j is None:
                continue
            for r in data:
                if max(i, j) >= len(r):
                    continue
                lk = linkkikohteet(r[i][0])
                nimi = ev.teksti(r[i][0])
                biisi = re.search(r'"(.+?)"', ev.teksti(r[j][0]))
                if not nimi or len(nimi) > 60 or not biisi:
                    continue
                t = {"umk", "v-%d" % (v // 10 * 10)}
                L.lisaa(nimi, t, en=lk[0][0] if len(lk) == 1 else None)
                lb = linkkikohteet(r[j][0])
                B.lisaa(biisi.group(1), t, a=["%s %s" % (nimi, biisi.group(1))], en=lb[0][0] if lb else None)
    LISTAT["tapahtumat-umk"] = valmis(L, nimi_wd=False)
    LISTAT["tapahtumat-umk-biisit"] = valmis(B, nimi_wd=False)
    kysy("tapahtumat-umk", "Nimeä UMK:ssa (Uuden Musiikin Kilpailu) kilpaillut artisti", "tapahtumat-umk")
    kysy("tapahtumat-umk-biisi", "Nimeä UMK:ssa kilpaillut kappale", "tapahtumat-umk-biisit")


def voice():
    L = Lista()
    osa = osa_tekstista("The Voice of Finland", "Coaches semifinalists and finalists", "Season synopses")
    valmentajat = {nrm(n) for rivi in osa.split("\n") if rivi.startswith("!") for _, n in linkkikohteet(rivi)}
    valmentajat |= {"toni ja sipe", "toni wirtanen", "michael monroe", "tarja turunen", "olli lindholm", "juha tapio", "anna puu",
                    "maija vilkkumaa", "jenni vartiainen", "mira luoti", "arttu wiskari"}
    for _, sar, data, _a in ev.taulukot("\n" + osa):
        for r in data:
            for solu, _attr in r:
                if "(season" in solu:
                    continue
                for pala in re.split(r"<br\s*/?>|</?small>|</?center>|\n", solu):
                    nimi = ev.teksti(pala).strip(" '*†")
                    if not (2 < len(nimi) < 40) or " " not in nimi or re.search(r"[{}|=:\d]|[Ss]eason", nimi):
                        continue
                    lk = linkkikohteet(pala)
                    if nrm(nimi) in valmentajat:
                        continue
                    L.lisaa(nimi, {"voice"}, en=lk[0][0] if lk else None)
    LISTAT["tapahtumat-voice"] = valmis(L, nimi_wd=False)
    print("voice", [r["n"] for r in LISTAT["tapahtumat-voice"][:40]])
    kysy("tapahtumat-voice", "Nimeä The Voice of Finlandin live-lähetyksissä kilpaillut laulaja", "tapahtumat-voice")


def idols():
    L = Lista()
    osa = osa_tekstista("Idols (Finnish TV series)", "Season synopses", "Top-selling")
    for _, sar, data, _a in ev.taulukot("\n" + osa):
        for r in data:
            for solu, _attr in r:
                for pala in re.split(r"<br\s*/?>|\n", solu):
                    nimi = re.sub(r"\s*\(\d\)", "", ev.teksti(pala)).strip(" '")
                    if not re.fullmatch(r"[A-ZÅÄÖ][\w'’-]+(?: [A-ZÅÄÖ\"”][\w'’\".-]+){1,3}", nimi) or re.search(
                            r"My Idol|Birth|Finale|Week|Live|Theme|Grand|Bottom|Night|Songs|Music|Hits|January|February|March|April|September|October|November|December", nimi):
                        continue
                    lk = linkkikohteet(pala)
                    L.lisaa(nimi, {"idols"}, en=lk[0][0] if lk else None)
    LISTAT["tapahtumat-idols"] = valmis(L, nimi_wd=False)
    print("idols", [r["n"] for r in LISTAT["tapahtumat-idols"]])
    kysy("tapahtumat-idols", "Nimeä Suomen Idolsin finalisti", "tapahtumat-idols", vajaa=True)


def masked():
    L = Lista()
    for _, sar, data, _a in ev.taulukot(ev.poista_viitteet(sivu("Masked Singer Suomi"))):
        i = ev.sarake(sar, "celebrity")
        if i is None:
            continue
        for r in data:
            if i < len(r):
                nimi = ev.teksti(r[i][0])
                lk = linkkikohteet(r[i][0])
                if 2 < len(nimi) < 40 and not re.search(r"(?i)unknown|TBA|^N/A", nimi):
                    L.lisaa(nimi, {"masked"}, en=lk[0][0] if lk else None)
    LISTAT["tapahtumat-masked"] = valmis(L, nimi_wd=False)
    kysy("tapahtumat-masked", "Nimeä Masked Singer Suomessa naamion takaa paljastunut julkkis", "tapahtumat-masked")


def mb_haku(polku, **p):
    u = "https://musicbrainz.org/ws/2/%s?%s" % (polku, urllib.parse.urlencode(dict(p, fmt="json")))
    d = json.loads(teksti_haku(u, odota=1.5))
    LAHTEET.add("MusicBrainz (kokoelmalevyjen raidat)")
    return d


def vainelamaa():
    L = Lista()
    for _, sar, data, _a in ev.taulukot(ev.poista_viitteet(sivu("Vain elämää"))):
        i = ev.sarake(sar, "featured artist", "artist", "performer")
        if i is None:
            continue
        for r in data:
            if i < len(r):
                for kohde, n in linkkikohteet(r[i][0]):
                    L.lisaa(muoto(n), {"vain"}, en=kohde)
    try:
        r = mb_haku("release", query='release:"Vain elämää"', limit=100)
        idt = {}
        for x in r["releases"]:
            if re.fullmatch(r"vain elämää(\s*[:–-]?\s*(kausi \d+.*|jatkuu|joulu))?", x["title"].lower()):
                idt.setdefault(x["title"].lower(), x["id"])
        for nimi, i in sorted(idt.items()):
            d = mb_haku("release/" + i, inc="recordings+artist-credits")
            for m in d.get("media", []):
                for tr in m.get("tracks", []):
                    for ac in tr.get("artist-credit", []):
                        if ac["name"].lower() not in ("various artists", "vain elämää"):
                            L.lisaa(ac["name"], {"vain"})
        print("vain elämää, levyjä", len(idt), sorted(idt))
    except SystemExit as e:
        print("MusicBrainz ei vastaa", e)
    for vanha, uusi in (("ABREU", "Anna Abreu"), ("Vicky Rosti", "Virve Rosti"), ("Vesala", "Paula Vesala"),
                        ("Maarit", "Maarit Hurmerinta"), ("Robin", "Robin Packalen"), ("Irina", "Irina (laulaja)")):
        if uusi == "Irina (laulaja)":
            continue
        k = L.alias.get(nrm(vanha))
        if k in L.r:
            x = L.r.pop(k)
            L.lisaa(uusi, x["t"], a=[vanha])
            L.alias[nrm(vanha)] = L.alias[nrm(uusi)]
    wds = suomalaiset()
    for x in L.r.values():
        w = wds.get(nrm(x["n"]))
        if w and not x["en"]:
            x["q"] = w["q"]
    LISTAT["tapahtumat-vainelamaa"] = valmis(L, nimi_wd=False)
    print("vain elämää", [r["n"] for r in LISTAT["tapahtumat-vainelamaa"]])
    kysy("tapahtumat-vainelamaa", "Nimeä Vain elämää -ohjelmassa esiintynyt artisti", "tapahtumat-vainelamaa", vajaa=True)


# ================================================================ 8. festivaalit, levy-yhtiöt, musikaalit (Wikidata)

def wd_joukko(ehto):
    r = {qid(x["x"]) for x in sparql("SELECT DISTINCT ?x WHERE { %s }" % ehto)}
    time.sleep(1.2)
    return r


def wd_lista(qt, tagit=None):
    tiedot(qt)
    L = Lista()
    for q_ in sorted(qt):
        d = TIETO.get(q_)
        if not d:
            continue
        nimi = d["fil"] or (re.sub(r" \([^)]*\)$", "", d["fi"]) if d["fi"] else None) or d["enl"] \
            or (re.sub(r" \([^)]*\)$", "", d["en"]) if d["en"] else None)
        if not nimi or re.fullmatch(r"Q\d+", nimi):
            continue
        x = L.lisaa(nimi, (tagit or {}).get(q_, {"x"}), kpl=0)
        if x and not x["q"]:
            x["q"] = q_
    return L


def kategoria(nimi):
    u = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(
        {"action": "query", "list": "categorymembers", "cmtitle": "Category:" + nimi, "cmlimit": 500, "cmtype": "page",
         "format": "json", "formatversion": 2})
    sivut = [p["title"] for p in json.loads(teksti_haku(u, odota=1.2))["query"]["categorymembers"]]
    if sivut:
        LAHTEET.add("en.wikipedia: Category:" + nimi)
    return [t for t in sivut if not t.startswith(("List of", "Template:"))]


EI_FESTARI = re.compile(r"(?i)laulukilpailu|song contest|eurovis|euroviisu|awards|gaala|(19|20)\d\d$")


def korjaa(rivit, aliakset=None, karki=()):
    """Käsikorjaukset: aliakset ja kärkeen nostettavat (suomalaiselle tutuimmat) annetussa järjestyksessä."""
    huippu = max(r["s"] for r in rivit)
    for r in rivit:
        nimet = {nrm(x) for x in [r["n"]] + r.get("a", [])}
        for n, a in (aliakset or {}).items():
            if nrm(n) == nrm(r["n"]):
                r["a"] = sorted(set(r.get("a", [])) | set(a))
                nimet |= {nrm(x) for x in a}
        for i, k in enumerate(karki):
            if nrm(k) == nrm(r["n"]) or (nrm(k) in nimet and k in ("Glastonbury", "Coachella", "Roskilde", "Woodstock")):
                r["s"] = round(huippu * (2 - i / (len(karki) + 1)), 1)
    rivit.sort(key=lambda r: -r["s"])


def festivaalit():
    fest = "?x wdt:P31/wdt:P279* wd:Q868557 . "
    suomi = wd_joukko(fest + "?x wdt:P17 wd:Q33")
    for k in ("Music festivals in Finland", "Rock festivals in Finland", "Jazz festivals in Finland",
              "Classical music festivals in Finland", "Folk festivals in Finland", "Heavy metal festivals in Finland",
              "Electronic music festivals in Finland", "Opera festivals in Finland", "Pop music festivals in Finland"):
        suomi |= set(ohjaukset(kategoria(k)).values())
    LISTAT["tapahtumat-festarit-suomi"] = [r for r in valmis(wd_lista(suomi), nimi_wd=False, sl_paino=300)
                                          if not EI_FESTARI.search(r["n"])]
    ulko = wd_joukko(fest + "?x wikibase:sitelinks ?s . FILTER(?s >= 1)") - suomi
    tiedot(ulko)
    ulko = {q_ for q_ in ulko if TIETO.get(q_) and "Q33" not in TIETO[q_]["maa"]}
    tagit = {q_: {"x"} | TIETO[q_]["maa"] for q_ in ulko}
    LISTAT["tapahtumat-festarit-ulko"] = [r for r in valmis(wd_lista(ulko, tagit), nimi_wd=False, sl_paino=300)
                                         if not EI_FESTARI.search(r["n"])]
    korjaa(LISTAT["tapahtumat-festarit-ulko"], {"Roskilde Festival": ["Roskilde"], "Glastonburyn festivaali": ["Glastonbury"],
           "Coachella Valley Music and Arts Festival": ["Coachella"], "Woodstockin musiikki- ja taidefestivaali": ["Woodstock"]},
           ["Glastonburyn festivaali", "Coachella", "Tomorrowland", "Roskilde Festival", "Wacken Open Air", "Sweden Rock Festival",
            "Lollapalooza", "Woodstock", "Sziget", "Rock am Ring", "Montreux Jazz Festival"])
    kysy("tapahtumat-festari-suomi", "Nimeä suomalainen musiikkifestivaali", "tapahtumat-festarit-suomi", vajaa=True)
    kysy("tapahtumat-festari-ulko", "Nimeä ulkomainen musiikkifestivaali", "tapahtumat-festarit-ulko", vajaa=True)
    for q_, slug, gen in (("Q30", "usa", "yhdysvaltalainen"), ("Q145", "britannia", "brittiläinen"),
                          ("Q183", "saksa", "saksalainen"), ("Q34", "ruotsi", "ruotsalainen")):
        kysy("tapahtumat-festari-" + slug, "Nimeä %s musiikkifestivaali" % gen, "tapahtumat-festarit-ulko", [[q_]], vajaa=True)


def levyyhtiot():
    pohja = "?x wdt:P31/wdt:P279* wd:Q18127 . "
    suomi = wd_joukko(pohja + "{ ?x wdt:P17 wd:Q33 } UNION { ?x wdt:P495 wd:Q33 }")
    suomi |= set(ohjaukset(kategoria("Finnish record labels")).values())
    kaikki = wd_joukko("?x wdt:P31 wd:Q18127 ; wikibase:sitelinks ?s . FILTER(?s >= 1)")
    kaikki |= suomi
    tiedot(kaikki)
    tagit = {q_: {"x"} | TIETO[q_]["maa"] for q_ in kaikki if TIETO.get(q_)}

    def lyhyet(rivit):
        for r in rivit:
            a = set(r.get("a", []))
            for n in [r["n"]] + list(a):
                m = re.sub(r"(?i)[ ,]+(records|recordings|music|record label|oy|ab|ltd\.?|inc\.?|entertainment|levy-yhtiö)$", "", n)
                if len(m) > 2:
                    a.add(m)
            a = sorted(x for x in a if nrm(x) != nrm(r["n"]))
            if a:
                r["a"] = a
        return rivit

    L = wd_lista(kaikki, tagit)
    for n, a, maa in (("Universal Music", ["Universal", "Universal Music Group", "UMG"], "Q30"),
                      ("Sony Music", ["Sony", "Sony Music Entertainment", "Sony BMG"], "Q30"),
                      ("Warner Music", ["Warner", "Warner Music Group", "Warner Bros. Records", "Warner Records"], "Q30"),
                      ("EMI", ["EMI Records", "EMI Music"], "Q145")):
        if nrm(n) not in L.alias:
            L.lisaa(n, {"x", maa}, a=a)
    LISTAT["tapahtumat-levyyhtiot"] = lyhyet(valmis(L, nimi_wd=False, sl_paino=300))
    LISTAT["tapahtumat-levyyhtiot"] = [r for r in LISTAT["tapahtumat-levyyhtiot"] if r["n"] not in ("JTBC",)]
    korjaa(LISTAT["tapahtumat-levyyhtiot"], {}, ["Universal Music", "Sony Music", "Warner Music", "EMI", "Columbia Records",
           "Spinefarm Records", "Atlantic Records", "Motown", "Nuclear Blast", "Sub Pop", "Apple Records", "Def Jam Recordings",
           "Virgin Records", "RCA Records", "Island Records", "Capitol Records", "Polydor Records"])
    S = wd_lista(suomi)
    # Emma-arkiston levy-yhtiömaininnat täydentävät suomalaisia
    n = Counter()
    for m in re.finditer(r'<li class="listing-item">.*?<div class="content">(.*?)</div>', teksti_haku(EMMA_URL), re.S):
        txt = html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"<br ?/?>|</p>", "\n", m.group(1))))
        for rivi in txt.split("\n"):
            rivi = rivi.strip()
            mm = re.match(r"Levy-yhtiö:\s*([^,]+)", rivi)
            if mm:
                rivi = mm.group(1)
            elif re.search(r"(?i)säv|san\.|sov\.|kust|ohjaa|tuotanto|:", rivi):
                continue
            for p in re.split(r"\s*/\s*", rivi):
                p = p.strip()
                if 2 < len(p) < 35:
                    n[p] += 1
    for p, c in n.items():
        if c >= 3 and p not in ("Levy-yhtiö", "HMC", "Elements Music", "PSO", "M&T Production", "Merceedees Tuotanto", "AXR", "Euros",
                                "Herodes", "Cityboy", "Suomen Musiikki") and not re.search(r"\d{4}|(?i:publishing|kustannus$|production$|universal music publishing|warner chappell)", p):
            S.lisaa(p, {"x"}, kpl=min(c, 20))
    LISTAT["tapahtumat-levyyhtiot-suomi"] = lyhyet(valmis(S, nimi_wd=False, sl_paino=200, kpl_paino=200))
    korjaa(LISTAT["tapahtumat-levyyhtiot-suomi"], {}, ["Universal Music", "Sony Music", "Warner Music", "Spinefarm Records",
           "Poko Rekords", "Love Records", "PME Records", "Rähinä Records", "Monsp Records", "Svart Records", "Sakara Records"])
    print("fi-levyyhtiöt", [r["n"] for r in LISTAT["tapahtumat-levyyhtiot-suomi"]])
    kysy("tapahtumat-levyyhtio", "Nimeä levy-yhtiö", "tapahtumat-levyyhtiot")
    kysy("tapahtumat-levyyhtio-suomi", "Nimeä suomalainen levy-yhtiö", "tapahtumat-levyyhtiot-suomi", vajaa=True)
    for q_, slug, gen in (("Q30", "usa", "yhdysvaltalainen"), ("Q145", "britannia", "brittiläinen")):
        kysy("tapahtumat-levyyhtio-" + slug, "Nimeä %s levy-yhtiö" % gen, "tapahtumat-levyyhtiot", [[q_]], vajaa=True)


def musikaalit():
    m = wd_joukko("{ ?x wdt:P31 wd:Q2743 } UNION { ?x wdt:P7937 wd:Q2743 } ?x wikibase:sitelinks ?s . FILTER(?s >= 1)")
    rivit = valmis(wd_lista(m), nimi_wd=False, sl_paino=300)
    for r in rivit:
        a = set(r.get("a", []))
        a |= {re.sub(r"(?i)\s*(?: – |: ).*$| (the )?musical$", "", x) for x in [r["n"]] + list(a)}
        a = sorted(x for x in a if nrm(x) and nrm(x) != nrm(r["n"]))
        if a:
            r["a"] = a
    rivit = [r for r in rivit if r["n"] != "Harry Potter and the Cursed Child"]
    korjaa(rivit, {"The Phantom of the Opera": ["Oopperan kummitus"], "Viulunsoittaja katolla": ["Fiddler on the Roof"],
           "Kaunotar ja hirviö": ["Beauty and the Beast"], "Sound of Music": ["The Sound of Music"], "Les Misérables": ["Les Mis"]},
           ["Mamma Mia!", "The Phantom of the Opera", "Cats", "Les Misérables", "Grease", "West Side Story", "Sound of Music",
            "Chicago", "Hair", "Evita", "Viulunsoittaja katolla", "My Fair Lady", "Wicked", "Hamilton", "Jesus Christ Superstar",
            "Miss Saigon"])
    LISTAT["tapahtumat-musikaalit"] = rivit
    kysy("tapahtumat-musikaali", "Nimeä musikaali", "tapahtumat-musikaalit")


OSIOT = [emma, grammy, rrhof, brit, muut_palkinnot, festivaalit, levyyhtiot, musikaalit, umk, voice, idols, masked,
         konsertit, oscar, vainelamaa]


def main():
    valitut = sys.argv[1:]
    if os.path.exists(ULOS) and valitut:
        d = json.load(open(ULOS))
        LISTAT.update(d["listat"])
        KYSYMYKSET.extend(d["kysymykset"])
        LAHTEET.update(d["lahteet"])
    for f in [f for f in OSIOT if not valitut or f.__name__ in valitut]:
        print("==", f.__name__, flush=True)
        f()
        tallenna()


if __name__ == "__main__":
    main()
