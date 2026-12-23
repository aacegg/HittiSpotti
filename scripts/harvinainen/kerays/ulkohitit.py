"""Ulkomaisten artistien biisilistojen aukot ja kärjet (bm-* ja tutut-*).

    python3 scripts/harvinainen/kerays/ulkohitit.py <levyjahti-tila>

Lähteet: en.wikipedian diskografia-artikkelit (singlet, listabiisit) ja
Wikidata (singlet ja laulut; suosio = kieliversioiden määrä). Kärki (12) on
käsin järjestetty (ulkohitit_karki.txt).
Tulos: data/korjaukset/biisit3.json
"""
import json, os, re, sys, unicodedata, urllib.parse
from pathlib import Path
HAK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HAK))
import wd

TILA = Path(sys.argv[1])
ULOS = HAK / "data" / "korjaukset" / "biisit3.json"

def nrm(s):
    s = unicodedata.normalize("NFD", s.lower().replace("’", "'").replace("&", " and "))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").replace("'", "")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()

def avaimet(t):
    """Vertailuavaimet: koko nimi, ilman sulkeita ja ilman viivaosaa."""
    ilman = re.sub(r"\s*[\(\[][^)\]]*[\)\]]", "", t).strip()
    out = set()
    for x in (t, ilman, re.split(r"\s+-\s+", ilman)[0]):
        k = nrm(x).replace(" ", "")
        if k:
            out.add(k); out.add(re.sub(r"^the", "", k) or k)
    return out

# ---------------- kärki ja artistien tiedot
ART = []   # (listaid, wikinimi, maa, tyylit, [kärki], [muut tunnetut raidat])
for rivi in (Path(__file__).with_name("ulkohitit_karki.txt")).read_text().splitlines():
    if rivi.strip():
        o = rivi.split("|")
        ART.append((o[0], o[1], o[2], o[3], o[4].split(";"), o[5].split(";") if len(o) > 5 else []))

def api(**p):
    p.update(format="json", formatversion="2")
    return wd.hae("https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(p), odota=0.3)

def sivut(otsikot):
    """otsikko -> wikiteksti (uudelleenohjaukset seurattu)."""
    out = {}
    for i in range(0, len(otsikot), 20):
        jono = otsikot[i:i+20]
        jatko = {}
        ohj, teksti = {}, {}
        while True:
            d = api(action="query", prop="revisions", rvprop="content", rvslots="main", redirects=1, titles="|".join(jono), **jatko)
            q = d.get("query", {})
            for r in q.get("normalized", []) + q.get("redirects", []):
                ohj[r["from"]] = r["to"]
            for s in q.get("pages", []):
                if s.get("revisions"):
                    teksti[s["title"]] = s["revisions"][0]["slots"]["main"]["content"]
            if "continue" not in d:
                break
            jatko = d["continue"]
        for t in jono:
            k = t
            for _ in range(3):
                k = ohj.get(k, k)
            if k in teksti:
                out[t] = teksti[k]
    return out

def singlet(teksti):
    """[(nimi, vuosi)] taulukoiden riviotsikoista, joissa nimi on lainausmerkeissä."""
    out, vuosi = [], None
    teksti = re.sub(r"<ref[^>/]*/>|<ref.*?</ref>|<!--.*?-->", "", teksti, flags=re.S)
    for r in teksti.split("\n"):
        r = r.strip()
        if r.startswith("=="):
            vuosi = None
        m = re.match(r"^[|!].*?\b((?:19|20)\d\d)\s*$", r)
        if m and len(r) < 60:
            vuosi = int(m.group(1))
        if r.startswith("!") and '"' in r:
            solu = re.sub(r"^!\s*(scope\s*=\s*\"?row\"?)?[^\[\"{|]*\|?\s*", "", r)
            solu = re.sub(r"\{\{[^{}]*\}\}", "", solu)
            solu = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", solu)
            m = re.search(r'"([^"]+)"', solu)
            if m:
                n = m.group(1).replace("''", "").strip()
                if 1 < len(n) < 80 and not re.search(r"[\[\]{}|=<]", n):
                    out.append((n, vuosi))
    return out

# ---------------- haut
otsikot = [t for a in ART for t in (f"{a[1]} singles discography", f"{a[1]} discography")]
S = sivut(otsikot)
print("diskografiasivuja", len(S), flush=True)

qid = {}
for i in range(0, len(ART), 40):
    d = api(action="query", prop="pageprops", ppprop="wikibase_item", redirects=1, titles="|".join(a[1] for a in ART[i:i+40]))["query"]
    ohj = {r["from"]: r["to"] for r in d.get("normalized", []) + d.get("redirects", [])}
    q = {s["title"]: s.get("pageprops", {}).get("wikibase_item") for s in d["pages"]}
    for a in ART[i:i+40]:
        k = a[1]
        for _ in range(3):
            k = ohj.get(k, k)
        qid[a[1]] = q.get(k)

def wikidata(q):
    r = wd.sparql("""SELECT ?s ?l ?n (MIN(YEAR(?d)) AS ?v) (COUNT(DISTINCT ?p) AS ?pn) WHERE {
      ?s wdt:P175 wd:%s; wdt:P31 ?t; wikibase:sitelinks ?n; rdfs:label ?l. FILTER(LANG(?l)="en")
      VALUES ?t {wd:Q134556 wd:Q7366 wd:Q105543609}
      ?s wdt:P175 ?p. OPTIONAL{?s wdt:P577 ?d} } GROUP BY ?s ?l ?n""" % q)
    return [(x["l"], int(x["v"]) if x.get("v") else None, int(x["n"])) for x in r if int(x["pn"]) <= 3]

# ---------------- pelin nykyiset listat
muisti = {}
def lue(lid):
    if lid not in muisti:
        p = TILA / lid
        if p.is_dir():
            muisti[lid] = [r for f in p.glob("*.json") for r in json.loads(f.read_text())]
        else:
            muisti[lid] = json.loads((TILA / f"{lid}.json").read_text())
    return muisti[lid]
avainmuisti = {}
def listalla(lid):
    """avain -> (näyttönimi, suosio)"""
    if lid not in avainmuisti:
        m = {}
        for r in lue(lid):
            k = r[0].replace(" ", "")
            if k not in m or m[k][1] < r[3]:
                m[k] = (r[2], r[3])
        avainmuisti[lid] = m
    return avainmuisti[lid]

MAA = {"uk": "brittibiisi", "us": "usa-biisi", "no": "norja-biisi", "de": "saksa-biisi", "ca": "kanada-biisi",
       "au": "australia-biisi", "ie": "irlanti-biisi", "fr": "ranska-biisi", "it": "italia-biisi"}
TYYLI = {"P": "popbiisi", "R": "rockbiisi", "H": "hardrockbiisi", "M": "metallibiisi", "D": "diskobiisi", "E": "tanssibiisi",
         "S": "soulbiisi", "A": "rapbiisi", "K": "punkbiisi", "G": "reggaebiisi", "C": "kantribiisi",
         "T": "tyttobandibiisi", "B": "poikabandibiisi"}
ARVOT = [320, 290, 264, 240, 218, 198, 180, 164, 150, 136, 124, 112]

ulos = {"lisaa": {}, "suosio": {}}
yleiset = {}          # (lista, avain) -> rivi
def yleiseen(lid, nimi, s, tagit):
    try:
        on = listalla(lid)
    except FileNotFoundError:
        return
    if avaimet(nimi) & on.keys():
        # jo listalla: hitit-biisit-listalla tagit voivat puuttua, muilla ei mitään tehtävää
        return
    yleiset.setdefault((lid, nrm(nimi)), {"n": nimi, "s": s, **({"t": tagit} if tagit else {})})

tilasto = []
for n, (lid, nimi, maa, tyylit, karki, muut) in enumerate(ART):
    laulut = {}       # avain -> [nimi, vuosi, kieliversiot, single]
    def laula(t, v, kv, single):
        k = nrm(re.sub(r"\s*\((?:[^)]*\bsong\b[^)]*|feat[^)]*|ft\.[^)]*)\)", "", t, flags=re.I)).replace(" ", "")
        if not k:
            return
        r = laulut.get(k)
        if r:
            r[1] = min(x for x in (r[1], v) if x) if (r[1] or v) else None
            r[2] = max(r[2], kv); r[3] |= single
        else:
            laulut[k] = [t, v, kv, single]
    for o in (f"{nimi} singles discography", f"{nimi} discography"):
        for t, v in singlet(S.get(o, "")):
            laula(t, v, 0, True)
    nsingle = len(laulut)
    for t, v, kv in (wikidata(qid[nimi]) if qid.get(nimi) else []):
        laula(t, v, kv, False)
    for t in muut + karki:
        if t:
            laula(t, None, 0, False)
    on = listalla(lid)
    # uudet artistilistalle
    uudet = []
    karkiav = set().union(*(avaimet(t) for t in karki))
    for k, (t, v, kv, single) in laulut.items():
        if avaimet(t) & on.keys() or avaimet(t) & karkiav:
            continue
        s = min(60, (14 if single else 5) + 1.5 * kv)
        uudet.append({"n": t, "s": round(s, 1)})
    # kärki
    suosio, karkinimet = {}, set()
    for i, t in enumerate(karki):
        av = avaimet(t)
        osumat = [on[k] for k in av if k in on]
        if osumat:
            for o in osumat:
                suosio[o[0]] = ARVOT[i]; karkinimet.add(o[0])
        else:
            uudet.append({"n": t, "s": ARVOT[i]})
    # muut vanhat kärkiarvot kärjen alle järjestys säilyttäen
    ylimmat = sorted({v for v in on.values() if v[0] not in karkinimet and v[1] > 90}, key=lambda v: -v[1])
    for i, (t, _) in enumerate(ylimmat):
        if t not in suosio:
            suosio[t] = round(max(62, 95 - i * 0.6), 1)
    ulos["lisaa"][lid] = uudet
    ulos["suosio"][lid] = suosio
    tilasto.append((lid, nsingle, len(uudet)))
    # yleislistat: kärki ja merkittävät singlet
    glist = [f"ulkom-{MAA[maa]}"] if maa in MAA else []
    glist += [f"ulkom-{TYYLI[c]}" for c in tyylit]
    valitut = [(t, v, (ARVOT[i] / 4)) for i, t in enumerate(karki)
               for v in [next((laulut[k][1] for k in laulut if k in avaimet(t) and laulut[k][1]), None)]]
    valitut += [(t, v, min(30, 2 + kv * 0.8)) for t, v, kv, single in laulut.values() if kv >= 4 or (single and kv >= 2)]
    for t, v, s in valitut:
        for g in glist:
            yleiseen(g, t, round(s, 1), [])
        if v and v >= 1950:
            d = v // 10 * 10
            yleiseen("hitit-biisit", t, round(s, 1), ["ulko", f"ulko-{d}", f"v-{d}"])
    if n % 10 == 9 or n == len(ART) - 1:
        for (l, _), r in yleiset.items():
            ulos["lisaa"].setdefault(l, [])
        g = {}
        for (l, _), r in yleiset.items():
            g.setdefault(l, []).append(r)
        ULOS.write_text(json.dumps({"lisaa": {**ulos["lisaa"], **g}, "suosio": ulos["suosio"]}, ensure_ascii=False, separators=(",", ":")))
        print(n + 1, "tallennettu", flush=True)

for t in tilasto:
    print(*t)
print("artistilistoille", sum(t[2] for t in tilasto), "yleislistoille", len(yleiset))
