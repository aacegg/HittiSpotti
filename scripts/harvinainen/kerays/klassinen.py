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


def lista(lid, rivit):
    """Rivit {n, a, s, t}; sama nimi (normalisoituna) yhdistetään."""
    nahty = {}
    for r in sorted(rivit, key=lambda r: -r["s"]):
        k = nrm(r["n"])
        if not k:
            continue
        if k in nahty:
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


if __name__ == "__main__":
    S = saveltajat()
    print(len(S))
