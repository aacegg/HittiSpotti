"""Harvinaisimman keruu, aihe klassinen: säveltäjät, teokset, oopperat,
baletit, musikaalit, oopperalaulajat, kapellimestarit, orkesterit ja
elokuvamusiikki.

    python3 scripts/harvinainen/kerays/klassinen.py
    python3 scripts/harvinainen/tarkista_kerays.py scripts/harvinainen/data/kerays/klassinen.json

Lähteet: Wikidata SPARQL (wd.py, välimuisti) ja en.wikipedian listasivujen
raakateksti (List of Baroque composers ym., Academy Award for Best Original
Song/Score, List of film score composers). Ks. KERAYS.md.

Suosio: Wikipedia-kieliversioiden määrä (sitelinks), säveltäjillä kerrottuna
teosmäärällä (P86) kuten tee_peli.py:n musiikki(); muut kuin taidemusiikin
säveltäjät painetaan alas. Kärkipään selvät virheet korjataan käsin
(KASIN_SUOSIO).
"""
import hashlib, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from collections import defaultdict
from pathlib import Path

HAK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HAK))
import wd  # noqa: E402

ULOS = HAK / "data" / "kerays" / "klassinen.json"
VALI = HAK / "valimuisti"
LAHTEET = set()


# ---------------------------------------------------------------- haut
def raw(otsikko):
    """en.wikipedian sivun raakateksti välimuistilla (API palauttaa virheen)."""
    u = "https://en.wikipedia.org/w/index.php?title=%s&action=raw" % urllib.parse.quote(otsikko.replace(" ", "_"))
    p = VALI / (hashlib.sha1(u.encode()).hexdigest() + ".json")
    if p.exists():
        x = json.loads(p.read_text())["t"]
    else:
        for y in range(6):
            try:
                req = urllib.request.Request(u, headers={"User-Agent": wd.UA})
                with urllib.request.urlopen(req, timeout=60) as r:
                    x = r.read().decode()
                break
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    x = ""
                    break
                time.sleep(15 * (y + 1))
            except Exception:
                time.sleep(10)
        else:
            raise SystemExit("haku epäonnistui: " + u)
        p.write_text(json.dumps({"t": x}))
        time.sleep(1)
    m = re.match(r"#REDIRECT\s*\[\[([^\]]+)\]\]", x, re.I)
    if m:
        return raw(m.group(1))
    LAHTEET.add("en.wikipedia: " + otsikko)
    return x


def q(uri):
    return uri.rsplit("/", 1)[1]


def erissa(idt, kysely, koko=400):
    """Ajaa kyselyn VALUES-erissä; kysely saa merkkijonon 'wd:Q1 wd:Q2 ...'."""
    idt = sorted(set(idt), key=lambda x: int(x[1:]))
    out = []
    for i in range(0, len(idt), koko):
        out += wd.sparql(kysely(" ".join("wd:" + x for x in idt[i:i + koko])))
    return out


def otsikko_url(url):
    return urllib.parse.unquote(url.rsplit("/wiki/", 1)[1]).replace("_", " ")


def ilman_sulkuja(s):
    return re.sub(r"\s*\([^)]*\)\s*$", "", s).strip()


def nrm(s):
    import unicodedata
    s = unicodedata.normalize("NFD", str(s).lower().replace("&", " ja "))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def vuosi(d):
    m = re.match(r"^(-?\d+)-", d or "")
    return int(m.group(1)) if m else None


# ---------------------------------------------------------------- tallennus
TULOS = {"aihe": "klassinen", "lahteet": [], "listat": {}, "kysymykset": []}


def tallenna():
    TULOS["lahteet"] = ["Wikidata SPARQL"] + sorted(LAHTEET)
    ULOS.parent.mkdir(parents=True, exist_ok=True)
    ULOS.write_text(json.dumps(TULOS, ensure_ascii=False, separators=(",", ":")))


def lista(lid, rivit, henkilot=False):
    """Rivit {n, a, s, t}; sama nimi (normalisoituna) yhdistetään."""
    nahty = {}
    for r in sorted(rivit, key=lambda r: -r["s"]):
        k = nrm(r["n"])
        if not k:
            continue
        if k in nahty:
            if henkilot:
                continue  # eri henkilö, sama nimi: tageja ei saa sekoittaa
            e = nahty[k]
            e["a"] = sorted(set(e["a"]) | set(r["a"]))
            e["t"] = sorted(set(e["t"]) | set(r["t"]))
            continue
        r["s"] = round(max(r["s"], 0.01), 2)
        r["a"] = sorted({a for a in r["a"] if nrm(a) and nrm(a) != k})
        r["t"] = sorted(set(r["t"]))
        nahty[k] = r
    TULOS["listat"][lid] = list(nahty.values())
    return TULOS["listat"][lid]


def kysymys(kid, teksti, lid, tagit=None, vajaa=False, paikka="klassinen"):
    k = {"id": kid, "k": teksti, "l": lid, "p": paikka}
    if tagit:
        k["e"] = {"t": tagit}
    if vajaa:
        k["vajaa"] = True
    TULOS["kysymykset"].append(k)


# ---------------------------------------------------------------- säveltäjät
VUOSIVALIT = [(-3000, 1500), (1500, 1650), (1650, 1750), (1750, 1820), (1820, 1860), (1860, 1890),
              (1890, 1910), (1910, 1925), (1925, 1935), (1935, 1945), (1945, 1955), (1955, 1965),
              (1965, 1975), (1975, 1985), (1985, 2030)]

# Historialliset valtiot nykyisiksi (kansalaisuus P27). Syntymäpaikan maa
# (P19/P17) lisätään aina, joten epäselvät (Pyhä saksalais-roomalainen
# keisarikunta, Itävalta-Unkari, Neuvostoliitto) jätetään kartoittamatta.
HIST = {
    "Q27306": "Q183", "Q43287": "Q183", "Q41304": "Q183", "Q7318": "Q183", "Q16957": "Q183", "Q713750": "Q183",
    "Q151624": "Q183", "Q150981": "Q183", "Q696651": "Q183", "Q153015": "Q183", "Q154195": "Q183",
    "Q164079": "Q183", "Q159631": "Q183",
    "Q131964": "Q40", "Q699964": "Q40", "Q153136": "Q40",
    "Q34266": "Q159", "Q2305208": "Q159", "Q2184": "Q159",
    "Q62633": "Q33",
    "Q161885": "Q145", "Q174193": "Q145", "Q179876": "Q145", "Q230791": "Q145", "Q21": "Q145", "Q22": "Q145",
    "Q25": "Q145",
    "Q172579": "Q38", "Q4948": "Q38", "Q170174": "Q38", "Q13002": "Q38", "Q173065": "Q38",
    "Q70972": "Q142", "Q71084": "Q142", "Q69461": "Q142", "Q58296": "Q142",
    "Q172107": "Q36", "Q207272": "Q36",
    "Q42585": "Q213", "Q33946": "Q213",
    "Q171150": "Q28",
    "Q170072": "Q55",
}

MAAT = [  # (adjektiivi, Q, tunnisteen osa)
    ("suomalainen", "Q33", "suomalainen"), ("saksalainen", "Q183", "saksalainen"),
    ("itävaltalainen", "Q40", "itavaltalainen"), ("italialainen", "Q38", "italialainen"),
    ("ranskalainen", "Q142", "ranskalainen"), ("venäläinen", "Q159", "venalainen"),
    ("brittiläinen", "Q145", "brittilainen"), ("ruotsalainen", "Q34", "ruotsalainen"),
    ("norjalainen", "Q20", "norjalainen"), ("tanskalainen", "Q35", "tanskalainen"),
    ("virolainen", "Q191", "virolainen"), ("tšekkiläinen", "Q213", "tsekkilainen"),
    ("puolalainen", "Q36", "puolalainen"), ("unkarilainen", "Q28", "unkarilainen"),
    ("yhdysvaltalainen", "Q30", "yhdysvaltalainen"), ("espanjalainen", "Q29", "espanjalainen"),
    ("alankomaalainen", "Q55", "alankomaalainen"), ("belgialainen", "Q31", "belgialainen"),
    ("sveitsiläinen", "Q39", "sveitsilainen"), ("kanadalainen", "Q16", "kanadalainen"),
    ("japanilainen", "Q17", "japanilainen"), ("brasilialainen", "Q155", "brasilialainen"),
    ("islantilainen", "Q189", "islantilainen"), ("latvialainen", "Q211", "latvialainen"),
    ("liettualainen", "Q37", "liettualainen"), ("ukrainalainen", "Q212", "ukrainalainen"),
    ("irlantilainen", "Q27", "irlantilainen"), ("kreikkalainen", "Q41", "kreikkalainen"),
    ("argentiinalainen", "Q414", "argentiinalainen"), ("australialainen", "Q408", "australialainen"),
]

ERALISTAT = {"keskiaika": "List of medieval composers", "renessanssi": "List of Renaissance composers",
             "barokki": "List of Baroque composers", "klassismi": "List of Classical-era composers",
             "romantiikka": "List of Romantic-era composers", "1900": "List of 20th-century classical composers",
             "2000": "List of 21st-century classical composers"}
# Aikakausi syntymävuodesta (väljästi: rajatapaukset kelpaavat kumpaankin).
ERAVUODET = {"keskiaika": (-3000, 1430), "renessanssi": (1390, 1600), "barokki": (1560, 1715),
             "klassismi": (1700, 1780), "romantiikka": (1770, 1875), "1900": (1850, 1985), "2000": (1930, 2030)}
# Ammatit, jotka viittaavat taidemusiikkiin: kapellimestari, urkuri,
# musiikkitieteilijä, oopperalaulaja, cembalisti, kanttori.
KLASSISET_AMMATIT = {"Q158852", "Q765778", "Q14915627", "Q2865819", "Q5371902", "Q1662281"}
ELOKUVA_AMMATIT = {"Q1415090"}           # elokuvasäveltäjä


def lahjakkaat():
    """Taidemusiikin muotojen ja tyylien luokat (Q9730 klassinen musiikki
    ja sen alaluokat): säveltäjän tyyli (P136) tai teoksen muoto (P7937)."""
    return {q(r["g"]) for r in wd.sparql("SELECT ?g WHERE { ?g wdt:P279* wd:Q9730 }")}


def oopperaluokat():
    return {q(r["g"]) for r in wd.sparql("SELECT ?g WHERE { ?g wdt:P279* wd:Q1344 }")}


def saveltajat():
    perus = {}
    for a, b in VUOSIVALIT:
        for r in wd.sparql(f"""SELECT ?x ?s ?d WHERE {{ ?x wdt:P106 wd:Q36834; wikibase:sitelinks ?s.
            FILTER(?s>=2) ?x wdt:P569 ?d. FILTER(YEAR(?d)>={a} && YEAR(?d)<{b}) }}"""):
            x, v = q(r["x"]), vuosi(r["d"])
            e = perus.setdefault(x, {"q": x, "s": int(r["s"]), "b": v})
            if v is not None and (e["b"] is None or v < e["b"]):
                e["b"] = v
        print("säveltäjät", a, b, len(perus), flush=True)
    # fi-artikkelilliset säveltäjät (myös ilman syntymäaikaa tai yhdellä kieliversiolla)
    for r in json.loads((HAK / "data" / "wd-saveltajat.json").read_text()):
        perus.setdefault(r["q"], {"q": r["q"], "s": r["s"], "b": None})
    idt = list(perus)
    print("säveltäjiä", len(idt), flush=True)

    for r in erissa(idt, lambda v: f"""SELECT ?x ?fi ?en ?mul ?fiart ?enart ?g ?d WHERE {{ VALUES ?x {{ {v} }}
        OPTIONAL {{ ?x rdfs:label ?fi FILTER(lang(?fi)="fi") }} OPTIONAL {{ ?x rdfs:label ?en FILTER(lang(?en)="en") }}
        OPTIONAL {{ ?x rdfs:label ?mul FILTER(lang(?mul)="mul") }}
        OPTIONAL {{ ?fiart schema:about ?x; schema:isPartOf <https://fi.wikipedia.org/> }}
        OPTIONAL {{ ?enart schema:about ?x; schema:isPartOf <https://en.wikipedia.org/> }}
        OPTIONAL {{ ?x wdt:P21 ?g }} OPTIONAL {{ ?x wdt:P569 ?d }} }}""", 500):
        e = perus[q(r["x"])]
        for k in ("fi", "en", "mul"):
            if r.get(k):
                e[k] = r[k]
        if r.get("fiart"):
            e["fiart"] = otsikko_url(r["fiart"])
        if r.get("enart"):
            e["enart"] = otsikko_url(r["enart"])
        if r.get("g") in ("http://www.wikidata.org/entity/Q6581072", "http://www.wikidata.org/entity/Q1052281"):
            e["nainen"] = True
        if e["b"] is None and vuosi(r.get("d")) is not None:
            e["b"] = vuosi(r["d"])
    print("nimet", flush=True)
    for r in erissa(idt, lambda v: f"""SELECT ?x ?al WHERE {{ VALUES ?x {{ {v} }}
        ?x skos:altLabel ?al FILTER(lang(?al)="fi" || lang(?al)="en") }}""", 500):
        perus[q(r["x"])].setdefault("al", set()).add(r["al"])
    print("aliakset", flush=True)
    for r in erissa(idt, lambda v: f"""SELECT ?x ?m ?bm WHERE {{ VALUES ?x {{ {v} }}
        {{ ?x wdt:P27 ?m }} UNION {{ ?x wdt:P19/wdt:P17 ?bm }} }}""", 500):
        m = q(r.get("m") or r["bm"])
        perus[q(r["x"])].setdefault("m", set()).add(HIST.get(m, m))
    print("maat", flush=True)
    for r in erissa(idt, lambda v: f"""SELECT ?x ?g ?o WHERE {{ VALUES ?x {{ {v} }}
        {{ ?x wdt:P136 ?g }} UNION {{ ?x wdt:P106 ?o }} }}""", 500):
        e = perus[q(r["x"])]
        if r.get("g"):
            e.setdefault("g", set()).add(q(r["g"]))
        else:
            e.setdefault("o", set()).add(q(r["o"]))
    print("tyylit", flush=True)
    for r in erissa(idt, lambda v: f"""SELECT ?x ?w ?f ?film WHERE {{ VALUES ?x {{ {v} }} ?w wdt:P86 ?x.
        OPTIONAL {{ ?w wdt:P7937 ?f }} OPTIONAL {{ ?w wdt:P31 ?film FILTER(?film = wd:Q11424) }} }}""", 250):
        e = perus[q(r["x"])]
        e.setdefault("w", set()).add(q(r["w"]))
        if r.get("f"):
            e.setdefault("wf", set()).add(q(r["f"]))
        if r.get("film"):
            e.setdefault("films", set()).add(q(r["w"]))
    print("teokset", flush=True)
    return perus


# ---------------------------------------------------------------- yhteiset haut
KIELET = ("fi", "en", "de", "it", "fr", "mul")


def nimitiedot(idt, al_kielet=("fi", "en"), koko=250):
    """q -> {s, fi, en, mul, de, it, fr, al, fiart, enart}."""
    out = defaultdict(lambda: {"s": 1, "al": set()})
    for r in erissa(idt, lambda v: f"""SELECT ?x ?s ?l (lang(?l) AS ?k) ?fiart ?enart ?t1 WHERE {{ VALUES ?x {{ {v} }}
        ?x wikibase:sitelinks ?s.
        OPTIONAL {{ ?x rdfs:label ?l FILTER(lang(?l) IN ("fi","en","de","it","fr","mul")) }}
        OPTIONAL {{ ?fiart schema:about ?x; schema:isPartOf <https://fi.wikipedia.org/> }}
        OPTIONAL {{ ?enart schema:about ?x; schema:isPartOf <https://en.wikipedia.org/> }}
        OPTIONAL {{ ?x wdt:P1476 ?t1 }} }}""", koko):
        e = out[q(r["x"])]
        e["s"] = int(r["s"])
        if r.get("l"):
            e[r["k"]] = r["l"]
        if r.get("fiart"):
            e["fiart"] = otsikko_url(r["fiart"])
        if r.get("enart"):
            e["enart"] = otsikko_url(r["enart"])
        if r.get("t1"):
            e["al"].add(r["t1"])
    suodin = ",".join('"%s"' % k for k in al_kielet)
    for r in erissa(idt, lambda v: f"""SELECT ?x ?al WHERE {{ VALUES ?x {{ {v} }}
        ?x skos:altLabel ?al FILTER(lang(?al) IN ({suodin})) }}""", koko):
        out[q(r["x"])]["al"].add(r["al"])
    return out


def nimi_ja_aliakset(e, henkilo=False):
    """Näytettävä nimi (fi-artikkeli > fi-nimi > en) ja aliakset."""
    n = next((e[k] for k in ("fiart", "fi", "en", "mul", "enart", "de", "it", "fr") if e.get(k)), None)
    if not n:
        return None, []
    n = ilman_sulkuja(n)
    al = {e.get(k) for k in KIELET} | {e.get("enart"), e.get("fiart")} | set(e.get("al", ()))
    al = {ilman_sulkuja(a) for a in al if a}
    al = {a for a in al if a and len(a) <= 80 and re.search(r"[A-Za-z0-9]", a)}
    if henkilo:
        osat = n.split()
        if len(osat) >= 2 and len(osat[-1]) >= 4 and osat[-1].lower() not in ("nuorempi", "vanhempi", "junior", "senior"):
            al.add(osat[-1])
    return n, sorted(al)


def kelpo(n):
    return n and not re.match(r"^Q\d+$", n)


def idlista(ehto):
    return sorted({q(r["x"]) for r in wd.sparql("SELECT DISTINCT ?x WHERE { %s }" % ehto)}, key=lambda x: int(x[1:]))


def linkit(teksti):
    return {m.strip().replace("_", " ") for m in re.findall(r"\[\[([^\]|#]+)", teksti)}


# ---------------------------------------------------------------- säveltäjät
def rakenna_saveltajat(S):
    muodot = lahjakkaat() | oopperaluokat()
    erat = {k: linkit(raw(v)) for k, v in ERALISTAT.items()}
    elokuvalista = linkit(raw("List of film score composers"))
    rivit, elokuva = [], []
    for x, e in S.items():
        n, al = nimi_ja_aliakset({**e, "al": e.get("al", set())}, henkilo=True)
        if not kelpo(n):
            continue
        listalla = [k for k, v in erat.items() if e.get("enart") in v]
        klas = bool(listalla or (e.get("g", set()) & muodot) or (e.get("o", set()) & KLASSISET_AMMATIT)
                    or (e.get("wf", set()) & muodot))
        suomi = "Q33" in e.get("m", ())
        leffa = bool((e.get("o", set()) & ELOKUVA_AMMATIT) or len(e.get("films", ())) >= 3
                     or e.get("enart") in elokuvalista)
        w, sl, b = len(e.get("w", ())), e["s"], e["b"]
        s = sl * (0.1 + 0.9 * min(1, w / 15)) * (1 if klas else 0.5 if leffa else 0.12)
        if e.get("fiart"):
            s *= 1.3
        if suomi:
            s *= 3
        t = sorted(m for m in e.get("m", ()) if re.match(r"^Q\d+$", m))
        if e.get("nainen"):
            t.append("nainen")
        for k, (a, z) in ERAVUODET.items():
            # listasivun linkki yksin ei riitä (sivuilla mainitaan muidenkin aikojen säveltäjiä)
            if (b is None and k in listalla) or (b is not None and a <= b < z and (k in listalla or (klas and k != "2000"))):
                t.append("e-" + k)
        if b is not None and 1860 <= b < 1975 and "e-1900" not in t:
            t.append("e-1900")
        if (sl >= 6 or e.get("fiart") or listalla or (klas and sl >= 3) or (suomi and sl >= 2)
                or (e.get("nainen") and klas and sl >= 2)):
            rivit.append({"n": n, "a": al, "s": s, "t": t})
        if leffa and (b is None or b >= 1865) and (sl >= 3 or e.get("fiart") or suomi):
            f = len(e.get("films", ()))
            elokuva.append({"n": n, "a": list(al), "t": list(t), "en": e.get("enart"),
                            "s": sl * (0.15 + 0.85 * min(1, f / 15)) * (1.3 if e.get("fiart") else 1) * (2.5 if suomi else 1)})
    return rivit, elokuva


KASIN_SUOSIO = {  # näytettävän nimen mukaan: kärjen järjestys suomalaiselle pelaajalle
    "Wolfgang Amadeus Mozart": 1000, "Ludwig van Beethoven": 950, "Johann Sebastian Bach": 900,
    "Jean Sibelius": 850, "Pjotr Tšaikovski": 600, "Antonio Vivaldi": 500, "Frédéric Chopin": 450,
    "Joseph Haydn": 400, "Franz Schubert": 380, "Georg Friedrich Händel": 360, "Richard Wagner": 340,
    "Giuseppe Verdi": 330, "Johannes Brahms": 300, "Johann Strauss nuorempi": 280, "Edvard Grieg": 270,
    "John Williams": 260, "Hans Zimmer": 250, "Ennio Morricone": 240, "Giacomo Puccini": 200,
}


def saveltajakysymykset(rivit):
    L = "klassinen-saveltajat"
    # käsinsuosio vasta samannimisten karsinnan jälkeen (Puccini vanhempi ei saa nuoremman sijaa)
    for r in lista(L, rivit, henkilot=True):
        r["s"] = KASIN_SUOSIO.get(r["n"], r["s"])
    for kid, teksti, tag in [("keskiaika", "Nimeä keskiajan säveltäjä", "e-keskiaika"),
                             ("renessanssi", "Nimeä renessanssin säveltäjä", "e-renessanssi"),
                             ("barokki", "Nimeä barokin säveltäjä", "e-barokki"),
                             ("klassismi", "Nimeä klassismin säveltäjä", "e-klassismi"),
                             ("romantiikka", "Nimeä romantiikan ajan säveltäjä", "e-romantiikka"),
                             ("1900", "Nimeä 1900-luvun säveltäjä", "e-1900"),
                             ("2000", "Nimeä 2000-luvun taidemusiikin säveltäjä", "e-2000")]:
        kysymys("klassinen-sav-" + kid, teksti, L, [[tag]])
    tehdyt = {"suomalainen", "saksalainen", "italialainen", "ranskalainen", "venalainen", "itavaltalainen"}
    for adj, m, kid in MAAT:
        if kid not in tehdyt and sum(1 for r in TULOS["listat"][L] if m in r["t"]) >= 40:
            a = "amerikkalainen" if m == "Q30" else adj
            kysymys("klassinen-sav-" + kid, f"Nimeä {a} säveltäjä", L, [[m]])
    kysymys("klassinen-sav-nainen", "Nimeä naissäveltäjä", L, [["nainen"]])
    kysymys("klassinen-sav-nainen-fi", "Nimeä suomalainen naissäveltäjä", L, [["nainen"], ["Q33"]])
    kysymys("klassinen-sav-barokki-it", "Nimeä italialainen barokkisäveltäjä", L, [["e-barokki"], ["Q38"]])
    kysymys("klassinen-sav-barokki-de", "Nimeä saksalainen barokkisäveltäjä", L, [["e-barokki"], ["Q183"]])


# ---------------------------------------------------------------- elokuvat
def oscar_laulut():
    t = raw("Academy Award for Best Original Song")
    t = t[t.find("==Winners and nominees=="):t.find("==Shortlisted")]
    t = re.sub(r"<ref[^>]*/>|<ref.*?</ref>|<!--.*?-->", "", t, flags=re.S)
    out, vuosi_ = [], None
    for rivi in re.split(r"\n\|-", t):
        y = re.search(r"\n!.*?(19[3-9]\d|20[0-2]\d)", rivi, re.S)
        if y:
            vuosi_ = int(y.group(1))
        for c in re.split(r"\n\||\|\|", rivi)[1:]:
            c = c.strip()
            c2 = re.sub(r"\{\{[^{}]*\}\}", "", c)
            c2 = re.sub(r"^(?:[a-z-]+=\"[^\"]*\"\s*)+\|", "", c2).strip()
            m = re.match(r"^'{0,5}\s*[\"“](.+?)[\"”]", c2)
            if not m:
                continue
            teksti = m.group(1)
            lm = re.match(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\](.*)", teksti)
            art, nimi = (lm.group(1), (lm.group(2) or lm.group(1)) + lm.group(3)) if lm else (None, teksti)
            nimi = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", nimi).replace("''", "").strip()
            out.append((ilman_sulkuja(nimi), art, "FAEB86" in rivi.upper() or c.startswith("'''"), vuosi_))
            break
    return out


def elokuvakysymykset(elokuva):
    t = raw("Academy Award for Best Original Score")
    taulu = t[t.find("==Winners and nominees=="):t.find("==Shortlisted")]
    voittajat, ehdokkaat = set(), linkit(taulu)
    for rivi in re.split(r"\n\|-", taulu):
        for c in re.split(r"\n\||\|\|", rivi):
            if "FAEB86" in rivi.upper() or c.strip().startswith("'''"):
                voittajat |= linkit(c)
    for r in elokuva:
        en = r.pop("en", None)
        if en in voittajat:
            r["t"].append("oscar")
        if en in ehdokkaat:
            r["t"].append("oscar-ehdokas")
        r["s"] = ELOKUVA_KASIN.get(r["n"], r["s"])
    L = "klassinen-elokuvasaveltajat"
    lista(L, elokuva, henkilot=True)
    kysymys("klassinen-elokuvasaveltaja", "Nimeä elokuvasäveltäjä", L, paikka="tapahtumat")
    kysymys("klassinen-elokuvasav-fi", "Nimeä suomalainen elokuvasäveltäjä", L, [["Q33"]], paikka="tapahtumat")
    kysymys("klassinen-elokuvasav-oscar", "Nimeä Oscar-ehdokkaana ollut elokuvasäveltäjä", L, [["oscar-ehdokas"]], paikka="tapahtumat")

    laulut = oscar_laulut()
    qd = {}
    ots = sorted({a[0].upper() + a[1:] for _, a, _, _ in laulut if a})
    for i in range(0, len(ots), 200):
        vals = " ".join('"%s"@en' % o.replace("\\", "\\\\").replace('"', '\\"') for o in ots[i:i + 200])
        for r in wd.sparql("""SELECT ?t ?s ?fi WHERE { VALUES ?t { %s } ?a schema:name ?t;
              schema:isPartOf <https://en.wikipedia.org/>; schema:about ?x. ?x wikibase:sitelinks ?s.
              OPTIONAL { ?x rdfs:label ?fi FILTER(lang(?fi)="fi") } }""" % vals):
            qd[r["t"]] = (int(r["s"]), r.get("fi"))
    rivit = []
    for nimi, art, voitto, v in laulut:
        sl, fi = qd.get(art[0].upper() + art[1:], (1, None)) if art else (1, None)
        al = [fi] if fi else []
        al += [re.sub(r"\s*\([^)]*\)", "", nimi).strip()] + re.findall(r"\(([^)]{4,})\)", nimi)
        s = (sl + 1) * (2 if voitto else 0.6) * (1 + max(0, (v or 1960) - 1970) / 40)
        rivit.append({"n": nimi, "a": al, "s": OSCAR_KASIN.get(nimi, s), "t": ["voittaja"] if voitto else []})
    L = "klassinen-oscarlaulut"
    lista(L, rivit)
    kysymys("klassinen-oscar-laulu", "Nimeä Oscar-palkittu elokuvalaulu", L, [["voittaja"]], paikka="tapahtumat")
    kysymys("klassinen-oscar-ehdokaslaulu", "Nimeä Oscar-ehdokkaana ollut elokuvalaulu", L, paikka="tapahtumat")


ELOKUVA_KASIN = {"John Williams": 1000, "Hans Zimmer": 950, "Ennio Morricone": 800, "Howard Shore": 400,
                 "James Horner": 350, "Danny Elfman": 330, "Alan Menken": 300, "Tuomas Kantelinen": 290}
OSCAR_KASIN = {"My Heart Will Go On": 1000, "Let It Go": 900, "Skyfall": 700, "Shallow": 650,
               "Over the Rainbow": 500, "Lose Yourself": 450, "(I've Had) The Time of My Life": 400,
               "Can You Feel the Love Tonight": 380, "Flashdance... What a Feeling": 300, "What Was I Made For?": 280}
MUSIKAALI_KASIN = {"Les Misérables": 200, "The Phantom of the Opera": 190, "Mamma Mia!": 180, "Cats": 170,
                   "The Lion King": 160, "Viulunsoittaja katolla": 150, "Sound of Music": 120, "West Side Story": 140,
                   "My Fair Lady": 100, "Grease": 95, "Hair": 80, "Chess": 75, "Chicago": 70}
MUSIKAALI_ALIAKSET = {"The Lion King": ["Leijonakuningas"], "The Phantom of the Opera": ["Oopperan kummitus"],
                      "Les Misérables": ["Kurjat", "Les Mis"], "Sound of Music": ["The Sound of Music"],
                      "Kaunotar ja hirviö": ["Beauty and the Beast"], "Chess": ["Shakki"],
                      "Grease": ["Rasvaa"], "Frozen": ["Frozen-musikaali"]}
OOPPERA_KASIN = {"Taikahuilu": 1000, "Carmen": 950, "La traviata": 900, "Figaron häät": 700, "Aida": 600, "Tosca": 550,
                 "La Bohème": 520, "Don Giovanni": 500, "Madama Butterfly": 480, "Pohjalaisia": 450}
BALETTI_KASIN = {"Joutsenlampi": 1000, "Pähkinänsärkijä": 950, "Prinsessa Ruusunen": 600, "Romeo ja Julia": 500,
                 "Giselle": 450, "Kevätuhri": 350, "Tulilintu": 300, "Don Quijote": 200, "Coppélia": 250}


BALETTI_ALIAKSET = {"Joutsenlampi": ["Swan Lake"], "Kevätuhri": ["Le sacre du printemps", "The Rite of Spring"],
                    "Prinsessa Ruusunen": ["Ruusunen", "Sleeping Beauty"], "Tulilintu": ["Firebird"],
                    "Tuhkimo": ["Cinderella"], "Romeo ja Julia": ["Romeo and Juliet"]}


# ---------------------------------------------------------------- yhden säveltäjän teokset
TEOSSAVELTAJAT = [("sibelius", "Sibeliuksen", "Q45682"), ("beethoven", "Beethovenin", "Q255"),
                  ("mozart", "Mozartin", "Q254"), ("bach", "Bachin", "Q1339"), ("tsaikovski", "Tšaikovskin", "Q7315")]
HYVA_LUOKKA = re.compile(r"musical work|group of works|ballet$|dramatico|musical works|missa|chorale|passion|anthem|hymn|"
                         r"concertante|composition|quartet|movement|lost work|^song|cantata|trio|carol|programme music", re.I)
HUONO_LUOKKA = re.compile(r"film|album|television|production|performance|video|program$|disambiguation|list|discography|"
                          r"manuscript|printed|edition|single|audio|game|^concert$", re.I)
MUODOT = {"symphony": "sinfonia", "piano sonata": "pianosonaatti", "piano concerto": "pianokonsertto",
          "string quartet": "jousikvartetto", "violin concerto": "viulukonsertto", "violin sonata": "viulusonaatti",
          "cello sonata": "sellosonaatti", "piano trio": "pianotrio", "orchestral suite": "orkesterisarja",
          "string quintet": "jousikvintetto", "horn concerto": "käyrätorvikonsertto", "cello suite": "sellosarja"}
JARJESTYS = ["", "ensimmäinen", "toinen", "kolmas", "neljäs", "viides", "kuudes", "seitsemäs", "kahdeksas", "yhdeksäs"]
TEOSALIAKSET = {  # englanninkielisen nimen mukaan: suomalaiset ja tutut nimet
    "Piano Sonata No. 14": ["Kuutamosonaatti", "Kuun sonaatti", "Moonlight Sonata", "Mondscheinsonate"],
    "Piano Sonata No. 8": ["Pateettinen sonaatti", "Pathétique"], "Piano Sonata No. 23": ["Appassionata"],
    "Piano Sonata No. 21": ["Waldstein-sonaatti", "Waldstein"], "Piano Sonata No. 29": ["Hammerklavier"],
    "Violin Sonata No. 9": ["Kreutzer-sonaatti"], "Violin Sonata No. 5": ["Kevätsonaatti"],
    "Symphony No. 3": ["Eroica"], "Symphony No. 5": ["Kohtalosinfonia"], "Symphony No. 6": ["Pastoraalisinfonia", "Pastoraali", "Pateettinen sinfonia", "Pathétique"],
    "Symphony No. 9": ["Kuorosinfonia"], "Piano Concerto No. 5": ["Keisarikonsertto", "Emperor"],
    "Anthem of Europe": ["Oodi ilolle", "Ode to Joy", "An die Freude"], "Für Elise": ["Elisalle", "Fur Elise"],
    "The Magic Flute": ["Die Zauberflöte"], "The Marriage of Figaro": ["Le nozze di Figaro"],
    "Die Entführung aus dem Serail": ["Ryöstö seraljista"], "Eine kleine Nachtmusik": ["Pieni yösoitto", "Pieni yömusiikki"],
    "Symphony No. 41": ["Jupiter", "Jupiter-sinfonia"], "Piano Sonata No. 11": ["Turkkilainen marssi", "Alla turca", "Rondo alla turca"],
    "Toccata and Fugue in D minor, BWV 565": ["Toccata ja fuuga", "Toccata"], "Air on the G String": ["Air", "Aaria G-kielellä"],
    "Jesu, Joy of Man's Desiring": ["Jesus bleibet meine Freude"], "The Well-Tempered Clavier": ["Hyvin viritetty klaveeri"],
    "The Art of Fugue": ["Fuugan taide"], "Mass in B minor": ["h-mollimessu"], "Christmas Oratorio": ["Jouluoratorio"],
    "St Matthew Passion": ["Matteus-passio", "Matthäus-Passion"], "St John Passion": ["Johannes-passio"],
    "Swan Lake": ["Joutsenlampi"], "The Nutcracker": ["Pähkinänsärkijä"], "The Sleeping Beauty": ["Prinsessa Ruusunen"],
    "1812 Overture": ["1812", "Alkusoitto 1812", "1812-alkusoitto"], "The Seasons": ["Vuodenajat"],
    "Finlandia Hymn": ["Finlandia-hymni"], "The Swan of Tuonela": ["Tuonelan joutsen"], "Karelia Suite": ["Karelia"],
    "Valse triste": ["Surullinen valssi"], "Lemminkäinen Suite": ["Lemminkäis-sarja"], "En Saga": ["Satu"],
    "Jäger March": ["Jääkärimarssi"], "Violin Concerto": ["Viulukonsertto"], "Romeo and Juliet": ["Romeo ja Julia"],
}
TEOS_KASIN = {"Finlandia": 100, "Joutsenlampi": 100, "Pähkinänsärkijä": 95, "Für Elise": 100, "Taikahuilu": 100,
              "Toccata ja fuuga d-molli": 100}


def fi_muoto(nimi):
    """'Symphony No. 5 in C minor' -> ('Sinfonia nro 5', [muut muodot])."""
    m = re.match(r"(%s) (?:No\.? ?)(\d+)" % "|".join(MUODOT), nimi or "", re.I)
    if not m:
        return None, []
    muoto, n = MUODOT[m.group(1).lower()], int(m.group(2))
    al = [f"{n}. {muoto}", f"{muoto} {n}", f"{muoto} no {n}", f"{m.group(1)} {n}"]
    if n < len(JARJESTYS):
        al.append(f"{JARJESTYS[n]} {muoto}")
    return f"{muoto.capitalize()} nro {n}", al


def teokset():
    for kid, gen, c in TEOSSAVELTAJAT:
        idt = idlista("?x wdt:P86 wd:%s" % c)
        N = nimitiedot(idt, al_kielet=("fi", "en", "de"))
        luokat = defaultdict(set)
        for r in erissa(idt, lambda v: f'SELECT ?x ?c ?l WHERE {{ VALUES ?x {{ {v} }} ?x wdt:P31 ?c. ?c rdfs:label ?l FILTER(lang(?l)="en") }}'):
            luokat[q(r["x"])].add(r["l"])
        rivit = []
        for x in idt:
            cl = luokat.get(x, set())
            if any(HUONO_LUOKKA.search(l) for l in cl) or not any(HYVA_LUOKKA.search(l) for l in cl):
                continue
            e = N[x]
            n, al = nimi_ja_aliakset(e)
            if not kelpo(n):
                continue
            en = ilman_sulkuja(e.get("enart") or e.get("en") or "")
            for nimi in {en, ilman_sulkuja(e.get("en", "")), n}:
                al += TEOSALIAKSET.get(nimi, [])
            fn, lisat = fi_muoto(en)
            if fn:
                al += lisat + [n]
                n = fn
            for a in list(al) + [n]:
                al += [m.group(0) for m in re.finditer(r"(?:BWV|KV?\.?|Op\.?) ?\d+[a-z]?$", a)]
                lyhyt = re.sub(r",? (?:BWV|K\.|KV|Op\.)\s?\d+.*$", "", a)
                lyhyt = re.sub(r" in [A-G](?:[- ](?:flat|sharp))? (?:major|minor)$", "", lyhyt)
                if lyhyt != a and len(lyhyt) > 6 and not re.match(r"(Symphony|Piano|String|Violin)[ a-z]*$", lyhyt):
                    al.append(lyhyt)
            rivit.append({"n": n, "a": al, "s": TEOS_KASIN.get(n, e["s"] * (1.3 if e.get("fiart") else 1)), "t": []})
        # sama teos toisena kohteena (esim. "Swan Lake" -versio): vähän tunnettu kaksoiskappale pois
        nahty, puhtaat = {}, []
        for r in sorted(rivit, key=lambda r: -r["s"]):
            if r["s"] < 0.3 * nahty.get(nrm(r["n"]), 0):
                continue
            puhtaat.append(r)
            for a in [r["n"]] + r["a"]:
                nahty.setdefault(nrm(a), r["s"])
        L = "klassinen-teokset-" + kid
        lista(L, puhtaat)
        kysymys("klassinen-teos-" + kid, f"Nimeä {gen} teos", L, vajaa=kid in ("sibelius", "tsaikovski"))


# ---------------------------------------------------------------- musikaalit, oopperat, baletit
def musikaalit():
    N = nimitiedot(idlista("{ ?x wdt:P31 wd:Q2743 } UNION { ?x wdt:P7937 wd:Q2743 } "
                           "UNION { ?x wdt:P136 wd:Q253137; wdt:P31 wd:Q58483083 }"))
    rivit = []
    for x, e in N.items():
        n, al = nimi_ja_aliakset(e)
        if kelpo(n) and not n.startswith("Harry Potter ja kirottu"):
            al += MUSIKAALI_ALIAKSET.get(n, [])
            rivit.append({"n": n, "a": al, "s": MUSIKAALI_KASIN.get(n, e["s"] * (1.3 if e.get("fiart") else 1)), "t": []})
    lista("klassinen-musikaalit", rivit)
    kysymys("klassinen-musikaali", "Nimeä musikaali", "klassinen-musikaalit", paikka="tapahtumat")


def saveltajat_teoksille(idt):
    sav = defaultdict(set)
    for r in erissa(idt, lambda v: f"SELECT ?x ?c WHERE {{ VALUES ?x {{ {v} }} ?x wdt:P86 ?c }}"):
        sav[q(r["x"])].add(q(r["c"]))
    return sav


def oopperat(S):
    idt = set()
    ls = sorted(oopperaluokat(), key=lambda x: int(x[1:]))
    for i in range(0, len(ls), 40):
        v = " ".join("wd:" + x for x in ls[i:i + 40])
        idt |= set(idlista("VALUES ?g { %s } { ?x wdt:P31 ?g } UNION { ?x wdt:P7937 ?g }" % v))
    N = nimitiedot(idt, al_kielet=("fi", "en", "de", "it"))
    sav = saveltajat_teoksille(idt)
    rivit = []
    for x, e in N.items():
        n, al = nimi_ja_aliakset(e)
        if not kelpo(n) or (e["s"] < 2 and not sav.get(x)):
            continue
        t = []
        for c in sorted(sav.get(x, ())):
            t.append(c)
            t += [m for m in S.get(c, {}).get("m", ()) if re.match(r"^Q\d+$", m)]
        s = e["s"] * (1.3 if e.get("fiart") else 1) * (3 if "Q33" in t else 1)
        rivit.append({"n": n, "a": al, "s": {nrm(k): v for k, v in OOPPERA_KASIN.items()}.get(nrm(n), s), "t": t})
    L = "klassinen-oopperat"
    lista(L, rivit)
    kysymys("klassinen-ooppera", "Nimeä ooppera", L)
    for kid, adj, m in [("it", "italialaisen", "Q38"), ("fr", "ranskalaisen", "Q142"), ("de", "saksalaisen", "Q183"),
                        ("ru", "venäläisen", "Q159"), ("fi", "suomalaisen", "Q33"), ("uk", "brittiläisen", "Q145"),
                        ("us", "amerikkalaisen", "Q30"), ("cz", "tšekkiläisen", "Q213")]:
        kysymys("klassinen-ooppera-" + kid, f"Nimeä {adj} säveltäjän ooppera", L, [[m]])
    for kid, nimi, c in [("verdi", "Verdin", "Q7317"), ("mozart", "Mozartin", "Q254"), ("handel", "Händelin", "Q7302"),
                         ("rossini", "Rossinin", "Q9726"), ("donizetti", "Donizettin", "Q101698"), ("vivaldi", "Vivaldin", "Q1340")]:
        k = sum(1 for r in TULOS["listat"][L] if c in r["t"])
        print("oopperoita", nimi, k)
        if k >= 30:
            kysymys("klassinen-ooppera-" + kid, f"Nimeä {nimi} ooppera", L, [[c]])


def baletit():
    idt = idlista("{ ?x wdt:P31 wd:Q58483088 } UNION { ?x wdt:P31 wd:Q41425 } UNION { ?x wdt:P7937 wd:Q41425 } "
                  "UNION { ?x wdt:P136 wd:Q41425; wdt:P86 ?c } UNION { ?x wdt:P31 wd:Q15079786 } "
                  "UNION { ?x wdt:P7937 wd:Q15079786 } UNION { ?x wdt:P7937 wd:Q4851628 } UNION { ?x wdt:P31 wd:Q4851628 }")
    N = nimitiedot(idt, al_kielet=("fi", "en", "de", "fr"))
    sav = saveltajat_teoksille(idt)
    rivit = []
    for x, e in N.items():
        n, al = nimi_ja_aliakset(e)
        if kelpo(n):
            al += BALETTI_ALIAKSET.get(n, [])
            rivit.append({"n": n, "a": al, "s": BALETTI_KASIN.get(n, e["s"] * (1.3 if e.get("fiart") else 1)),
                          "t": sorted(sav.get(x, ()))})
    lista("klassinen-baletit", rivit)
    kysymys("klassinen-baletti", "Nimeä baletti", "klassinen-baletit")


# ---------------------------------------------------------------- laulajat, kapellimestarit, orkesterit
def ihmiset(ammatti, kynnys=4):
    idt = idlista("?x wdt:P106 wd:%s; wikibase:sitelinks ?s FILTER(?s>=%d)" % (ammatti, kynnys))
    fi = set(idlista("?x wdt:P106 wd:%s; wdt:P27 wd:Q33" % ammatti))
    idt = sorted(set(idt) | fi, key=lambda x: int(x[1:]))
    N = nimitiedot(idt)
    lisa = defaultdict(set)
    for r in erissa(idt, lambda v: f"""SELECT ?x ?g ?v ?m WHERE {{ VALUES ?x {{ {v} }}
        {{ ?x wdt:P21 ?g }} UNION {{ ?x wdt:P412 ?v }} UNION {{ ?x wdt:P27 ?m }} }}""", 400):
        x = q(r["x"])
        if r.get("g"):
            lisa[x].add("nainen" if q(r["g"]) in ("Q6581072", "Q1052281") else "mies")
        elif r.get("v"):
            lisa[x].add("aani-" + q(r["v"]))
        else:
            lisa[x].add(HIST.get(q(r["m"]), q(r["m"])))
    return N, lisa, fi


def henkilorivit(N, lisa, fi, pop):
    rivit = []
    for x, e in N.items():
        n, al = nimi_ja_aliakset(e, henkilo=True)
        if not kelpo(n):
            continue
        t = {a for a in lisa[x] if re.match(r"^[A-Za-z0-9_-]{1,40}$", a)}
        if x in fi:
            t.add("Q33")
        s = pop(x, e) * (1.3 if e.get("fiart") else 1) * (4 if x in fi else 1)
        rivit.append({"n": n, "a": al, "s": s, "t": sorted(t)})
    return rivit


AANET = [("sopraano", "Nimeä sopraano", ["soprano"]), ("mezzo", "Nimeä mezzosopraano", ["mezzo-soprano"]),
         ("tenori", "Nimeä oopperatenori", ["tenor"]), ("baritoni", "Nimeä oopperabaritoni", ["baritone"]),
         ("basso", "Nimeä oopperabasso", ["bass", "bass-baritone"])]
LAULAJA_KASIN = {"Luciano Pavarotti": 2000, "Karita Mattila": 1900, "Martti Talvela": 1500, "Soile Isokoski": 1200,
                 "Matti Salminen": 1600, "Maria Callas": 1400, "Plácido Domingo": 1300, "Andrea Bocelli": 1100,
                 "Jorma Hynninen": 1000, "Camilla Nylund": 900, "José Carreras": 800}


def laulajat(S):
    N, lisa, fi = ihmiset("Q2865819")
    # äänialojen Q-tunnisteet haetaan käytössä olevista P412-arvoista
    arvot = sorted({t[5:] for v in lisa.values() for t in v if t.startswith("aani-")})
    aanet = defaultdict(set)
    for r in erissa(arvot, lambda v: f'SELECT ?x ?l WHERE {{ VALUES ?x {{ {v} }} ?x rdfs:label ?l FILTER(lang(?l)="en") }}'):
        aanet[r["l"].lower()].add("aani-" + q(r["x"]))

    def pop(x, e):
        return e["s"] * (0.3 if len(S.get(x, {}).get("w", ())) > 30 else 1)  # lähinnä muusta tunnetut alas
    rivit = henkilorivit(N, lisa, fi, pop)
    for r in rivit:
        r["s"] = LAULAJA_KASIN.get(r["n"], r["s"])
    L = "klassinen-oopperalaulajat"
    lista(L, rivit, henkilot=True)
    kysymys("klassinen-oopperalaulaja", "Nimeä oopperalaulaja", L)
    for kid, teksti, tag in [("fi", "Nimeä suomalainen oopperalaulaja", "Q33"),
                             ("nainen", "Nimeä naispuolinen oopperalaulaja", "nainen"),
                             ("mies", "Nimeä miespuolinen oopperalaulaja", "mies"),
                             ("it", "Nimeä italialainen oopperalaulaja", "Q38"),
                             ("ru", "Nimeä venäläinen oopperalaulaja", "Q159"),
                             ("se", "Nimeä ruotsalainen oopperalaulaja", "Q34")]:
        kysymys("klassinen-oopperalaulaja-" + kid, teksti, L, [[tag]])
    for kid, teksti, en in AANET:
        tagit = sorted(set().union(*(aanet.get(k, set()) for k in en)))
        if tagit and sum(1 for r in TULOS["listat"][L] if set(tagit) & set(r["t"])) >= 30:
            kysymys("klassinen-laulaja-" + kid, teksti, L, [tagit], vajaa=True)


KAPU_KASIN = {"Esa-Pekka Salonen": 2000, "Jukka-Pekka Saraste": 1500, "Susanna Mälkki": 1400, "Leif Segerstam": 1600,
              "Sakari Oramo": 1300, "Klaus Mäkelä": 1800, "Herbert von Karajan": 1700, "Osmo Vänskä": 1200,
              "Leonard Bernstein": 1000, "Jorma Panula": 900, "Santtu-Matias Rouvali": 800, "Atso Almila": 500}


def kapellimestarit(S):
    N, lisa, fi = ihmiset("Q158852")

    def pop(x, e):
        o = S.get(x, {}).get("o", set())  # laulajat ja lauluntekijät alas
        return e["s"] * (0.25 if o & {"Q177220", "Q488205", "Q753110", "Q639669"} else 1)
    rivit = henkilorivit(N, lisa, fi, pop)
    for r in rivit:
        r["s"] = KAPU_KASIN.get(r["n"], r["s"])
    L = "klassinen-kapellimestarit"
    lista(L, rivit, henkilot=True)
    kysymys("klassinen-kapellimestari", "Nimeä kapellimestari", L)
    kysymys("klassinen-kapellimestari-fi", "Nimeä suomalainen kapellimestari", L, [["Q33"]])
    kysymys("klassinen-kapellimestari-nainen", "Nimeä naiskapellimestari", L, [["nainen"]])


ORKESTERI_KASIN = {"Radion sinfoniaorkesteri": 2000, "Helsingin kaupunginorkesteri": 1800, "Berliinin filharmonikot": 1700,
                   "Wienin filharmonikot": 1600, "Sinfonia Lahti": 1500, "Lontoon sinfoniaorkesteri": 1400,
                   "Tampere Filharmonia": 1300}


def orkesterit():
    idt = idlista("?x wdt:P31/wdt:P279* wd:Q42998")
    N = nimitiedot(idt)
    maa = defaultdict(set)
    for r in erissa(idt, lambda v: f"SELECT ?x ?m WHERE {{ VALUES ?x {{ {v} }} ?x wdt:P17|wdt:P495 ?m }}"):
        maa[q(r["x"])].add(HIST.get(q(r["m"]), q(r["m"])))
    rivit = []
    for x, e in N.items():
        n, al = nimi_ja_aliakset(e)
        if not kelpo(n):
            continue
        s = e["s"] * (1.3 if e.get("fiart") else 1) * (5 if "Q33" in maa[x] else 1)
        rivit.append({"n": n, "a": al, "s": ORKESTERI_KASIN.get(n, s),
                      "t": sorted(m for m in maa[x] if re.match(r"^Q\d+$", m))})
    L = "klassinen-orkesterit"
    lista(L, rivit)
    kysymys("klassinen-orkesteri", "Nimeä sinfoniaorkesteri", L)
    kysymys("klassinen-orkesteri-fi", "Nimeä suomalainen orkesteri", L, [["Q33"]])


if __name__ == "__main__":
    S = saveltajat()
    rivit, elokuva = rakenna_saveltajat(S)
    saveltajakysymykset(rivit)
    tallenna()
    for vaihe in (lambda: elokuvakysymykset(elokuva), musikaalit, lambda: oopperat(S), baletit,
                  teokset, lambda: laulajat(S), lambda: kapellimestarit(S), orkesterit):
        vaihe()
        tallenna()
        print("tallennettu", len(TULOS["kysymykset"]), flush=True)
