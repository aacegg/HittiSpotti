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
        for r in ruudukko:
            for i, c in enumerate(r[:-1]):
                p = teksti_(c)
                if not re.match(r'^["“].+["”]', p):
                    continue
                nimet = re.findall(r'["“]([^"“”]+)["”]', p)
                a = r[i + 1]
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
