"""Ulkomaisten artistien biisilistojen aukot ja kärjet (bm-* ja tutut-*).

    python3 scripts/harvinainen/kerays/ulkohitit.py <levyjahti-tila>

Lähteet: en.wikipedian diskografia-artikkelit (singlet, listabiisit) ja
Wikidata (singlet ja laulut; suosio = kieliversioiden määrä). Kärki (12) on
käsin järjestetty (ulkohitit_karki.txt).
Tulos: data/korjaukset/q-biisit3.json
"""
import hashlib, json, os, re, sys, time, unicodedata, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
HAK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HAK))
import wd

TILA = Path(sys.argv[1])
ULOS = HAK / "data" / "korjaukset" / "q-biisit3.json"

def nrm(s):
    """Sama vertailu kuin pelin tunnistuksessa: & = and = 'n' = ja."""
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = re.sub(r"['’‘`´]n['’‘`´]", " n ", s)
    s = re.sub(r"['’‘`´]", "", s).replace("&", " ja ")
    sanat = re.sub(r"[^a-z0-9]+", " ", s).split()
    return " ".join("ja" if x in ("and", "n") else "pt" if x == "part" else x for x in sanat)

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

def vie(otsikot):
    """Special:Export: monta sivua yhdellä pyynnöllä (rajapinta rajoittaa 429:llä)."""
    nimi = os.path.join(wd.VM, "vie-" + hashlib.sha1("\n".join(otsikot).encode()).hexdigest() + ".xml")
    if not os.path.exists(nimi):
        data = urllib.parse.urlencode({"pages": "\n".join(otsikot), "curonly": "1", "title": "Special:Export", "wpDownload": "1"}).encode()
        for yritys in range(30):
            try:
                req = urllib.request.Request("https://en.wikipedia.org/w/index.php?title=Special:Export", data=data, headers={"User-Agent": wd.UA})
                with urllib.request.urlopen(req, timeout=120) as r:
                    b = r.read()
                open(nimi, "wb").write(b)
                time.sleep(3)
                break
            except Exception as e:
                print("vienti", yritys, e, flush=True); time.sleep(6)
        else:
            return {}
    ns = "{*}"
    return {p.findtext(ns + "title"): p.findtext(f"{ns}revision/{ns}text") or "" for p in ET.parse(nimi).getroot().iter() if p.tag.endswith("}page")}

def sivut(otsikot):
    """otsikko -> wikiteksti, uudelleenohjaukset seurattu."""
    raaka = {}
    for i in range(0, len(otsikot), 40):
        raaka.update(vie(otsikot[i:i+40]))
    ohj = {t: m.group(1).split("#")[0].strip() for t, x in raaka.items() if (m := re.match(r"\s*#REDIRECT\s*\[\[([^\]|]+)", x, re.I))}
    puuttuu = [o for o in set(ohj.values()) if o not in raaka]
    for i in range(0, len(puuttuu), 40):
        raaka.update(vie(puuttuu[i:i+40]))
    return {t: raaka[ohj.get(t, t)] for t in otsikot if ohj.get(t, t) in raaka}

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
        if r.startswith("!"):
            if re.search(r"scope\s*=\s*\"?col", r):
                continue
            r = re.sub(r"[\w-]+\s*=\s*\"[^\"]*\"", "", r)
        if r.startswith("!") and '"' in r:
            solu = re.sub(r"^!\s*(scope\s*=\s*\"?row\"?)?[^\[\"{|]*\|?\s*", "", r)
            solu = re.sub(r"\{\{[^{}]*\}\}", "", solu)
            solu = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", solu)
            m = re.search(r'"([^"]+)"', solu)
            if m:
                n = m.group(1).replace("''", "").strip()
                if 1 < len(n) < 80 and not re.fullmatch(r"\d{1,3}|col|.*(width|font-size).*", n) and not re.search(r"[\[\]{}|=<]", n):
                    out.append((n, vuosi))
    return out

# ---------------- haut
def disko(nimi):
    l = re.sub(r" \(.*\)$", "", nimi)
    return [f"{l} singles discography", f"{l} discography", f"{nimi} discography"]
otsikot = list(dict.fromkeys(t for a in ART for t in disko(a[1])))
S = sivut(otsikot)
print("diskografiasivuja", len(S), flush=True)

arvot = " ".join("<https://en.wikipedia.org/wiki/%s>" % urllib.parse.quote(a[1].replace(" ", "_"), safe="(),!-.*:/") for a in ART)
qid = {urllib.parse.unquote(x["en"].rsplit("/wiki/", 1)[1]).replace("_", " "): x["x"].rsplit("/", 1)[1]
       for x in wd.sparql("SELECT ?en ?x WHERE { VALUES ?en {%s} ?en schema:about ?x }" % arvot)}
qid.setdefault("Alan Walker (music producer)", "Q21808729")
print("qid", len(qid), [a[1] for a in ART if a[1] not in qid], flush=True)

def wikidata(q):
    time.sleep(1)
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
    for o in disko(nimi):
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
