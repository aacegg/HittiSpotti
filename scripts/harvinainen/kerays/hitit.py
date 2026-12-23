"""Harvinaisimman keruu: hitit (biisit vuosikymmenittäin, listaykköset, duetot).

    python3 scripts/harvinainen/kerays/hitit.py

Lähteet: katalogi.json, Wikidata (singlet, laulut, teokset), en.wikipedia
(Suomen listaykköset, Billboard Hot 100 -ykköset ja Year-End), euroviisut-keruu.
Tulos: scripts/harvinainen/data/kerays/hitit.json
"""
import json, math, os, re, sys, time, unicodedata
from collections import defaultdict

TAALLA = os.path.dirname(os.path.abspath(__file__))
H = os.path.dirname(TAALLA)
sys.path.insert(0, TAALLA)
sys.path.insert(0, H)
import wd  # noqa: E402
from euroviisut import raaka, poista_viitteet, mallineet  # noqa: E402

JUURI = os.path.dirname(os.path.dirname(H))
ULOS = os.path.join(H, "data", "kerays", "hitit.json")


def nrm(s):
    s = unicodedata.normalize("NFD", str(s).lower().replace("&", " ja "))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


# ---------------------------------------------------------------- wikitaulukot

def jaa(s, erotin):
    """Jako vain linkkien ja mallineiden ulkopuolella."""
    ulos, syv, alku, i, n = [], 0, 0, 0, len(erotin)
    while i < len(s):
        k = s[i:i + 2]
        if k in ("[[", "{{"):
            syv += 1
            i += 2
        elif k in ("]]", "}}"):
            syv = max(0, syv - 1)
            i += 2
        elif syv == 0 and s.startswith(erotin, i):
            ulos.append(s[alku:i])
            i += n
            alku = i
        else:
            i += 1
    ulos.append(s[alku:])
    return ulos


def taulukot(teksti):
    """Sivun wikitaulukot ruudukkoina (rowspan/colspan purettuna)."""
    teksti = mallineet(poista_viitteet(teksti))
    for m in re.finditer(r"^\{\|.*?^\|\}", teksti, re.S | re.M):
        rivit, rivi = [], []
        for l in m.group().split("\n")[1:-1]:
            l = l.strip()
            if l.startswith("|-"):
                rivit.append(rivi)
                rivi = []
            elif l.startswith("|+"):
                continue
            elif l[:1] in "|!":
                for c in jaa(l[1:].replace("!!", "||"), "||"):
                    o = jaa(c, "|")
                    attr = o[0] if len(o) > 1 else ""
                    arvo = "|".join(o[1:]) if len(o) > 1 else c
                    rs = re.search(r'rowspan\s*=\s*"?\s*(\d+)', attr)
                    cs = re.search(r'colspan\s*=\s*"?\s*(\d+)', attr)
                    rivi.append((arvo.strip(), int(rs.group(1)) if rs else 1, int(cs.group(1)) if cs else 1))
            elif rivi:
                a, r, c = rivi[-1]
                rivi[-1] = (a + " " + l, r, c)
        rivit.append(rivi)
        kesken, ruudukko = {}, []
        for r in rivit:
            if not r:
                continue
            ulos, i, k = [], 0, 0
            while k < len(r) or any(x >= i for x in kesken):
                if i in kesken:
                    arvo, n = kesken[i]
                    ulos.append(arvo)
                    if n <= 1:
                        del kesken[i]
                    else:
                        kesken[i] = (arvo, n - 1)
                    i += 1
                elif k < len(r):
                    arvo, rs, cs = r[k]
                    k += 1
                    for _ in range(min(cs, 8)):
                        ulos.append(arvo)
                        if rs > 1:
                            kesken[i] = (arvo, rs - 1)
                        i += 1
                else:
                    ulos.append("")
                    i += 1
            ruudukko.append(ulos)
        yield ruudukko


LINKKI = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]*))?\]\]")


def teksti_(s):
    s = LINKKI.sub(lambda m: m.group(2) or m.group(1), s)
    s = re.sub(r"<br\s*/?>", " ", s)
    s = re.sub(r"<[^>]+>|''+|\x01|\x02[^\]]*|\x03[^\x03]*\x03", "", s)
    s = s.replace("&nbsp;", " ").replace("&amp;", "&").replace("†", "").replace("‡", "")
    return re.sub(r"\s+", " ", s).strip()


def listarivit(sivu):
    """(nimet, artikkeli, artistiteksti, artistilinkit) jokaiselle taulukkoriville, jossa on "biisi" + artisti."""
    t = raaka(sivu)
    if not t:
        print("puuttuu", sivu)
        return
    for ruudukko in taulukot(t):
        jarj = 1
        for r in ruudukko[:3]:
            o = [teksti_(x.split("|")[-1] if "[[" not in x else x).lower() for x in r]
            ai = next((i for i, x in enumerate(o) if "rtist" in x), None)
            ti = next((i for i, x in enumerate(o) if re.search("itle|ong|ingle", x)), None)
            if ai is not None and ti is not None:
                jarj = 1 if ai > ti else -1
                break
        for r in ruudukko:
            for i, c in enumerate(r):
                if not 0 <= i + jarj < len(r):
                    continue
                p = teksti_(c)
                if not re.match(r'^["“].+["”]', p):
                    continue
                nimet = re.findall(r'["“]([^"“”]+)["”]', p)
                a = r[i + jarj]
                at = teksti_(a)
                if not nimet or not at or at.startswith(('"', "“")):
                    continue
                linkit = [m.group(1) for m in LINKKI.finditer(c)]
                art = linkit[0] if linkit and "#" not in linkit[0] else None
                yield nimet, art, at, [m.group(1) for m in LINKKI.finditer(a)]


# ---------------------------------------------------------------- Wikidata

def vuosihaut():
    ulos = []
    for y in range(2026, 1949, -1):
        for t in ("Q134556", "Q7366", "Q105543609"):
            r = wd.sparql('''SELECT ?x ?s ?d ?p WHERE { ?x wdt:P31 wd:%s; wdt:P577 ?d; wikibase:sitelinks ?s.
     FILTER(?d >= "%d-01-01T00:00:00Z"^^xsd:dateTime && ?d < "%d-01-01T00:00:00Z"^^xsd:dateTime) FILTER(?s >= 2)
     OPTIONAL { ?x wdt:P175 ?p } }''' % (t, y, y + 1))
            ulos += [(x["x"].rsplit("/", 1)[1], int(x["s"]), y, x.get("p", "").rsplit("/", 1)[-1], t) for x in r]
    return ulos


def lisahaut():
    """Täydennys: suomenkielisen artikkelin biisit (myös alle 2 kieliversiota), P571-päiväys ja albumin vuosi."""
    ulos = []
    for t in ("Q134556", "Q7366", "Q105543609"):
        kyselyt = [
            """SELECT ?x ?s ?d ?p WHERE { ?x wdt:P31 wd:%s; wikibase:sitelinks ?s; wdt:P577|wdt:P571 ?d.
               ?a schema:about ?x; schema:isPartOf <https://fi.wikipedia.org/>. OPTIONAL { ?x wdt:P175 ?p } }""" % t,
            """SELECT ?x ?s ?d ?p WHERE { ?x wdt:P31 wd:%s; wikibase:sitelinks ?s; wdt:P571 ?d. FILTER(?s >= 2)
               FILTER NOT EXISTS { ?x wdt:P577 ?e } OPTIONAL { ?x wdt:P175 ?p } }""" % t,
            """SELECT ?x ?s ?d ?p WHERE { ?x wdt:P31 wd:%s; wikibase:sitelinks ?s. FILTER(?s >= 3)
               FILTER NOT EXISTS { ?x wdt:P577 ?e } ?x wdt:P361|wdt:P1433 ?al. ?al wdt:P577 ?d.
               OPTIONAL { ?x wdt:P175 ?p } }""" % t,
        ]
        for k in kyselyt:
            try:
                r = wd.sparql(k)
            except SystemExit as e:
                print(e, flush=True)
                continue
            for x in r:
                m = re.match(r"(\d{4})-", x["d"])
                if m and 1900 <= int(m.group(1)) <= 2026:
                    ulos.append((x["x"].rsplit("/", 1)[1], int(x["s"]), int(m.group(1)),
                                 x.get("p", "").rsplit("/", 1)[-1], t))
            print("lisähaku", t, len(r), flush=True)
    return ulos


def arvot(qt):
    return " ".join("wd:" + q for q in qt)


def nimet_haku(qt, lisa="", sel=""):
    qt = sorted(set(qt))
    for i in range(0, len(qt), 250):
        r = wd.sparql("""SELECT ?x ?fi ?en ?mul ?fiw %s WHERE { VALUES ?x { %s }
          OPTIONAL { ?x rdfs:label ?fi. FILTER(LANG(?fi)="fi") }
          OPTIONAL { ?x rdfs:label ?en. FILTER(LANG(?en)="en") }
          OPTIONAL { ?x rdfs:label ?mul. FILTER(LANG(?mul)="mul") }
          OPTIONAL { ?a schema:about ?x; schema:isPartOf <https://fi.wikipedia.org/>; schema:name ?fiw. }
          %s }""" % (sel, arvot(qt[i:i + 250]), lisa))
        for x in r:
            x["q"] = x["x"].rsplit("/", 1)[1]
            yield x


# ---------------------------------------------------------------- kokoaminen

YHTYEET = {nrm(x) for x in ["Freud Marx Engels & Jung", "Florence and the Machine", "Earth, Wind & Fire",
    "Kingi Enzio & Röyhkeät Ritarit", "Bogart Co.", "Hall & Oates", "Simon & Garfunkel", "KC and the Sunshine Band",
    "Kool & the Gang", "Huey Lewis and the News", "Tom Petty and the Heartbreakers", "Sly and the Family Stone",
    "Gladys Knight & the Pips", "Bill Haley & His Comets", "Martha and the Vandellas", "Blood, Sweat & Tears",
    "Peter, Paul and Mary", "Crosby, Stills, Nash & Young", "Derek and the Dominos", "Joan Jett & the Blackhearts"]}


# (nimi, suomalainen, vuodet): käsin täydennetyt, lähteistä puuttuneet tai väärälle vuosikymmenelle jääneet
KASIN = [
    ("Stairway to Heaven", False, [1971]),
    ("Highway to Hell", False, [1979]),
    ("Y.M.C.A.", False, [1978]),
    ("YMCA", False, [1978]),
    ("Daddy Cool", False, [1976]),
    ("The Final Countdown", False, [1986]),
    ("I Want to Break Free", False, [1984]),
    ("Blinding Lights", False, [2019, 2020]),
    ("Dance Monkey", False, [2019, 2020]),
    ("Rööperiin", True, [1970, 1980]),
    ("Vasten auringon siltaa", True, [1975, 1980]),
]


# käsin korjattu suosio: nämä suomalainen pelaaja keksii ensimmäisten joukossa
TUNNETUT = """Yesterday|Hey Jude|(I Can't Get No) Satisfaction|I Want to Hold Your Hand|My Way|What a Wonderful World|Oh, Pretty Woman|Delilah|Puhelinlangat laulaa|Letkis|Satumaa|
Bohemian Rhapsody|Hotel California|Imagine|Dancing Queen|Mamma Mia|Waterloo|Stairway to Heaven|Smoke on the Water|We Will Rock You|Highway to Hell|Stayin' Alive|I Will Survive|Paratiisi|Vasten auringon siltaa|
The Final Countdown|I Want to Break Free|Billie Jean|Thriller|Take On Me|Like a Virgin|Eye of the Tiger|Careless Whisper|Last Christmas|Wake Me Up Before You Go-Go|Tahroja paperilla|Vuonna '85|Levoton tuhkimo|Hengaillaan|Sata salamaa|
Smells Like Teen Spirit|Wonderwall|...Baby One More Time|Wannabe|Barbie Girl|Macarena|My Heart Will Go On|Zombie|Nothing Else Matters|Freestyler|Sandstorm|
Hard Rock Hallelujah|Poker Face|Umbrella|Toxic|Lose Yourself|In the End|I Gotta Feeling|In the Shadows|Levikset repee|
Despacito|Shape of You|Uptown Funk|Gangnam Style|Call Me Maybe|Happy|Let It Go|Missä muruseni on|
Blinding Lights|Dance Monkey|As It Was|Flowers|Cha Cha Cha|Ich komme"""


class Rivit:
    def __init__(self):
        self.r = {}

    def lisaa(self, nimi, s, tagit, aliakset=()):
        nimi = re.sub(r"\s+", " ", re.sub(r"\s*\((?:[^()]*\b(?:song|single|laulu|kappale|biisi|From|Remaster\w*|"
                      r"feat\.?|version|versio)\b[^()]*)\)", "", nimi, flags=re.I)).strip()
        k = nrm(nimi)
        if not k or re.match(r"^Q\d+$", nimi):
            return
        x = self.r.get(k)
        if not x:
            x = self.r[k] = {"n": nimi, "s": 0, "t": set(), "a": set(), "paras": 0, "lkm": set()}
        if s > x["paras"]:
            x["paras"], x["n"] = s, nimi
        x["s"] = max(x["s"], s)
        x["t"] |= set(tagit)
        ilman = re.sub(r"\s*[\(\[][^)\]]*[\)\]]", "", nimi).strip()
        for a in list(aliakset) + [ilman, nimi]:
            if a and nrm(a):
                x["a"].add(a)


def vt(y):
    return f"v-{y // 10 * 10}" if 1900 <= y <= 2026 else None


def onko_duetto(teksti, linkit=()):
    if nrm(teksti) in YHTYEET:
        return False
    if re.search(r"\b(featuring|feat\.?|ft\.|duet with)\b", teksti, re.I):
        return True
    return len({l.split("#")[0] for l in linkit}) >= 2 and not any(y in nrm(teksti) for y in YHTYEET)


def suomalaisnimet():
    nimet = set()
    for r in json.load(open(os.path.join(H, "data", "wd-suomalaiset.json"))):
        nimet |= {nrm(a) for a in [r["n"]] + r.get("a", [])}
    for r in json.load(open(os.path.join(JUURI, "katalogi.json"))):
        nimet.add(nrm(r["artist"]))
    # katalogissa on muutama ulkomainen vierailija
    return nimet - {nrm(x) for x in ["Danny Ocean", "French Montana", "Alan Walker", "felix jaehn", "Robin Schulz", ""]}


def suomalainen(teksti, linkit, fin):
    ehdokkaat = [teksti] + [re.sub(r" \(.*\)$", "", l) for l in linkit]
    ehdokkaat.append(re.split(r"\s+(?:featuring|feat\.?|&|and|ja|x|with)\s+|\s*[,(]\s*", teksti)[0])
    return any(nrm(e) in fin for e in ehdokkaat)


def wikidata(rivit):
    haut = vuosihaut() + lisahaut()
    kohteet = {}
    for q, s, y, p, t in haut:
        k = kohteet.setdefault(q, {"s": s, "y": set(), "p": set(), "t": set()})
        k["y"].add(y)
        k["t"].add(t)
        if p.startswith("Q"):
            k["p"].add(p)
    # sävellykset ilman esittäjää ovat pääosin klassista
    kohteet = {q: k for q, k in kohteet.items() if k["p"] or k["t"] - {"Q105543609"}}
    print("Wikidata-kohteita", len(kohteet), flush=True)
    esit = sorted({p for k in kohteet.values() for p in k["p"]})
    maat = defaultdict(set)
    for i in range(0, len(esit), 300):
        for x in wd.sparql("SELECT ?x ?m WHERE { VALUES ?x { %s } ?x wdt:P27|wdt:P495 ?m }" % arvot(esit[i:i + 300])):
            maat[x["x"].rsplit("/", 1)[1]].add(x["m"].rsplit("/", 1)[1])
    print("esittäjät", len(esit), flush=True)
    nimet = {x["q"]: x for x in nimet_haku(kohteet)}
    for q, k in kohteet.items():
        x = nimet.get(q)
        if not x:
            continue
        fi_maa = any("Q33" in maat[p] for p in k["p"])
        fiw = x.get("fiw")
        en = x.get("en") or x.get("mul")
        nimi = (x.get("fi") or en) if fi_maa else (en or x.get("fi"))
        if not nimi:
            continue
        # kaikki julkaisuvuosikymmenet (alkuperäinen ja uudet julkaisut) kelpaavat
        tagit = [vt(y) for y in k["y"]] + ["suomi" if fi_maa else "ulko"]
        if "Q134556" in k["t"] and len(k["p"]) == 2:
            tagit.append("duetto")
        s = 5 + k["s"] * 7 + (120 + k["s"] * 3 if fiw else 0) + (150 if fi_maa else 0)
        ali = [a for a in (x.get("fi"), en, fiw) if a]
        rivit.lisaa(nimi, s, [t for t in tagit if t], ali)


def main():
    rivit = Rivit()
    fin = suomalaisnimet()
    lahteet = ["katalogi.json"]

    if not os.environ.get("OHITA_WD"):
        wikidata(rivit)
        lahteet.append("Wikidata SPARQL: singlet, laulut ja sävellykset (P577, P175, sitelinks)")
    wd_vuodet = {k: {int(t[2:]) for t in x["t"] if t.startswith("v-")} for k, x in rivit.r.items()}

    for r in json.load(open(os.path.join(JUURI, "katalogi.json"))):
        a = r["artist"]
        tagit = [vt(r["year"]), "suomi" if suomalainen(a, [], fin) else "ulko"]
        if re.search(r" & |, | ja |\bfeat", a) and nrm(a) not in YHTYEET and not re.search(r"\b(Kuoro|Lapset)\b", a):
            tagit.append("duetto")
        s = {1: 1000, 2: 650, 3: 420, 4: 260, 5: 160}.get(r["tier"], 160) + (60 if r.get("h") else 0)
        rivit.lisaa(r["title"], s, [t for t in tagit if t])

    def kaavio(sivu, vuosi, lisa, bonus):
        for nimet, _, at, linkit in listarivit(sivu):
            fi = suomalainen(at, linkit, fin)
            for nimi in nimet:
                k = nrm(nimi)
                tagit = list(lisa) + ["suomi" if fi else "ulko"]
                # jos julkaisuvuosi on Wikidatassa listavuotta edeltävä, se voittaa
                aiemmat = {vuosi // 10 * 10, (vuosi - 2) // 10 * 10}
                x = rivit.r.get(k)
                if not (x and wd_vuodet.get(k, set()) & aiemmat):
                    tagit.append(vt(vuosi))
                if onko_duetto(at, linkit):
                    tagit.append("duetto")
                vanha = x["s"] if x else 0
                lisays = 0 if x and bonus in x["lkm"] else bonus
                rivit.lisaa(nimi, vanha + lisays if vanha else bonus + (200 if fi else 40), tagit)
                if k in rivit.r:
                    rivit.r[k]["lkm"].add(bonus)

    for y in range(1959, 2026):
        kaavio(f"Billboard Year-End Hot 100 singles of {y}", y, [], 25)
    for y in range(1958, 2027):
        p = f"List of Billboard Hot 100 number-one singles of {y}"
        if not raaka(p):
            p = f"List of Billboard Hot 100 number ones of {y}"
        kaavio(p, y, ["us1"], 50)
    for y in range(1988, 2027):
        kaavio(f"List of number-one singles of {y} (Finland)", y, ["fi1"], 90)
    lahteet += ["en.wikipedia: Billboard Year-End Hot 100 singles 1959-2025",
                "en.wikipedia: Billboard Hot 100 number-one singles 1958-2026",
                "en.wikipedia: List of number-one singles (Finland) 1988-2026"]

    euro = os.path.join(H, "data", "kerays", "euroviisut.json")
    if os.path.exists(euro):
        for r in json.load(open(euro))["listat"]["euroviisut-kappaleet"]:
            fi = "Q33" in r["t"]
            tagit = [t for t in r["t"] if re.match(r"v-(19|20)\d0$", t)][:1] + ["suomi" if fi else "ulko"]
            rivit.lisaa(r["n"], min(900, 20 + r["s"] * (1 if fi else 0.4)), tagit, r.get("a", []))
        lahteet.append("euroviisut.json (en.wikipedia: Eurovision entries)")

    for nimi, fi, vuodet in KASIN:
        x = rivit.r.get(nrm(nimi))
        tagit = [vt(y) for y in vuodet] + ["suomi" if fi else "ulko"]
        rivit.lisaa(nimi, x["s"] if x else (500 if fi else 300), tagit)
    lahteet.append("käsin lisätyt ilmeiset hitit ja vuosikymmenet (KASIN, ei lähteistä tarkistettu)")

    for i, nimi in enumerate(x.strip() for x in TUNNETUT.split("|")):
        x = rivit.r.get(nrm(nimi))
        if x:
            x["s"] = max(x["s"], 2000)

    lista = []
    for k, x in rivit.r.items():
        e = {"n": x["n"]}
        a = sorted({a for a in x["a"] if nrm(a) != k})
        if a:
            e["a"] = a
        e["s"] = round(x["s"], 1)
        e["t"] = sorted(x["t"])
        lista.append(e)
    lista.sort(key=lambda r: (-r["s"], r["n"]))

    kys = []

    def q(i, k, tagit, vajaa=True):
        d = {"id": "hitit-" + i, "k": k, "l": "hitit-biisit", "p": "biisit", "e": {"t": [[t] for t in tagit]}}
        if vajaa:
            d["vajaa"] = True
        if sum(1 for r in lista if all(t in r["t"] for t in tagit)) >= 30:
            kys.append(d)

    for v in range(1960, 2030, 10):
        q(f"{v}", f"Nimeä {v}-luvun biisi", [f"v-{v}"])
    for v in range(1970, 2030, 10):
        q(f"suomi-{v}", f"Nimeä suomalainen {v}-luvun biisi", ["suomi", f"v-{v}"])
        q(f"ulko-{v}", f"Nimeä ulkomainen {v}-luvun biisi", ["ulko", f"v-{v}"])
    q("suomi-listaykkonen", "Nimeä biisi, joka on ollut Suomen listaykkönen", ["fi1"])
    q("usa-listaykkonen", "Nimeä biisi, joka on ollut Yhdysvaltain (Billboard) listaykkönen", ["us1"], False)
    q("duetto", "Nimeä duetto tai biisi, jolla on kaksi esittäjää", ["duetto"])

    json.dump({"aihe": "hitit", "lahteet": lahteet, "listat": {"hitit-biisit": lista}, "kysymykset": kys},
              open(ULOS, "w"), ensure_ascii=False, indent=0)
    print(len(lista), "biisiä", len(kys), "kysymystä")


if __name__ == "__main__":
    main()
