"""Harvinaisimman keruu: paikat, kielet ja "sana biisin nimessä" -kysymykset.

    python3 scripts/harvinainen/kerays/paikat.py

Vastaus on tavallinen sana (kaupunki, eläin, väri...). Sana otetaan listalle vain,
jos jonkin repon biisilistan (tai artistinimen) nimestä löytyy se. Sanakirjat ovat
käsin laadittuja suosiojärjestyksessä (yleisimmin keksitty ensin).
Muut lähteet: en.wikipedia (Euroviisut: kielet, isäntäkaupungit, finaalit 2021-2026),
Wikidata (maiden nimet, Suomen kunnat), data/kerays/maat.json (artistien maat).
"""
import json, os, re, sys, glob, collections, unicodedata

HAK = os.path.dirname(os.path.abspath(__file__))
YLA = os.path.dirname(HAK)
JUURI = os.path.dirname(os.path.dirname(YLA))
DATA = os.path.join(YLA, "data", "kerays")
ULOS = os.path.join(DATA, "paikat.json")
sys.path.insert(0, YLA)
sys.path.insert(0, HAK)
import wd  # noqa: E402
import paikat_sanat as S  # noqa: E402


def nrm(s):
    s = str(s).lower().replace("\u2019", "'")
    return " ".join(re.sub(r"[^\w']+", " ", s, flags=re.U).split())


# ---------------------------------------------------------------- biisien ja artistien nimet
biisit, artistit = {}, {}


def lisaa(d, nimi, p):
    nimi = re.sub(r"\s*[\(\[][^)\]]*(remaster|feat|live|version|mix|edit|remix|karaoke)[^)\]]*[\)\]]", "", nimi, flags=re.I)
    k = nrm(nimi)
    if k and (k not in d or d[k][1] < p):
        d[k] = (nimi, p)


for x in json.load(open(os.path.join(JUURI, "katalogi.json"))):
    lisaa(biisit, x["title"], {1: 100, 2: 60, 3: 40}.get(x.get("tier"), 20))
    lisaa(artistit, x["artist"], {1: 100, 2: 60, 3: 40}.get(x.get("tier"), 20))
for f in sorted(glob.glob(os.path.join(DATA, "*.json"))):
    nimi = os.path.basename(f)[:-5]
    if nimi == "paikat":
        continue
    for lid, rivit in json.load(open(f))["listat"].items():
        if "albumi" in lid or not rivit:
            continue
        onbiisi = re.search(r"biisi|kappale|laulu|^bm-|nimet", lid) and not re.search(r"lauluntekija|laulaja", lid)
        onart = re.search(r"artisti|esittaj", lid)
        if not (onbiisi or onart):
            continue
        katto = max(r["s"] for r in rivit) or 1
        for r in rivit:
            lisaa(biisit if onbiisi else artistit, r["n"], 30 * (max(r["s"], 0) / katto) ** 0.5)
vuodet = json.load(open(os.path.join(YLA, "data", "biisivuodet.json")))
for osa in vuodet.values():
    if isinstance(osa, dict):
        for a, bs in osa.items():
            lisaa(artistit, a, 1)
            for b in bs:
                lisaa(biisit, b, 1)

# ---------------------------------------------------------------- sanahaku
PAATE = (r"(?:n|a|ä|t|ta|tä|na|nä|ssa|ssä|sta|stä|an|än|en|in|on|ön|un|yn|seen|lla|llä|lta|ltä|lle|ksi|tta|ttä|"
         r"i|ni|ne|ja|jä|ia|iä|ita|itä|ien|jen|in|den|tten|issa|issä|ista|istä|illa|illä|ille|iin)?"
         r"(?:ni|si|nsa|nsä|mme|nne)?(?:kin|kaan|kään|ko|kö|han|hän|pa|pä|s)?")

sanasto_b = collections.defaultdict(set)
for k in biisit:
    for w in k.split():
        sanasto_b[w].add(k)
sanasto_a = collections.defaultdict(set)
for k in artistit:
    for w in k.split():
        sanasto_a[w].add(k)
cache = {}


def osumat(muodot, sanasto, joukko):
    """muodot: lista (regex koko sanalle tai monisanainen fraasi)."""
    out = set()
    for m in muodot:
        if " " in m:
            eka = m.split()[0]
            rx = re.compile(r"(?<![\w'])" + m + r"(?:'s|n|ssa|ssä|in)?(?![\w'])")
            for w, ks in sanasto.items():
                if w == eka:
                    out |= {k for k in ks if rx.search(k)}
        else:
            if m not in cache:
                cache[m] = re.compile(m)
            rx = cache[m]
            alku = re.match(r"[\w-]*", m.replace("(?:", "")).group(0) if not m.startswith("(") else ""
            for w, ks in sanasto.items():
                if rx.fullmatch(w):
                    out |= ks
    return out


def muodot(fi, en):
    m = []
    for v in fi:
        m.append(v if " " in v else "(?:" + v + ")" + PAATE)
    for v in en:
        m.append(v if " " in v else "(?:" + v + r")(?:'s|')?")
    return m


def rivita(sanat, karki=40, artistitkin=False, nayta=False):
    """sanat: [(nimi, aliakset, fi-vartalot, en-sanat)] suosiojärjestyksessä."""
    loytyi = []
    for i, (n, al, fi, en) in enumerate(sanat):
        m = muodot(fi, en)
        o = osumat(m, sanasto_b, biisit)
        oa = osumat(m, sanasto_a, artistit) if artistitkin else set()
        if not o and not oa:
            continue
        esim = max([biisit[k] for k in o] or [artistit[k] for k in oa], key=lambda x: x[1])[0]
        loytyi.append((i, n, al, len(o) + len(oa), esim))
    paa = loytyi[:karki]
    hanta = sorted(loytyi[karki:], key=lambda x: (-x[3], x[0]))
    if nayta:
        print("; ".join(f"{x[1]}={x[4]}({x[3]})" for x in paa + hanta))
        print("  EI LÖYTYNYT:", ", ".join(s[0] for i, s in enumerate(sanat) if i not in {x[0] for x in loytyi}))
    return jarjestys([(x[1], x[2]) for x in paa + hanta])


def jarjestys(nimet):
    out, nahty = [], {}
    for n, al in nimet:
        if nrm(n) in nahty:
            continue
        rivi = {"n": n, "s": round(3000 / (len(out) + 3), 3)}
        a = [x for x in dict.fromkeys(al) if x and nrm(x) != nrm(n)]
        if a:
            rivi["a"] = a
        nahty[nrm(n)] = 1
        out.append(rivi)
    # aliakset eivät saa osua toisen rivin nimeen
    for r in out:
        if "a" in r:
            r["a"] = [x for x in r["a"] if nrm(x) not in nahty or nrm(x) == nrm(r["n"])]
    return out


# ---------------------------------------------------------------- listat
NAYTA = "-v" in sys.argv
listat, kysymykset = {}, []


def kys(id_, teksti, rivit, p="lajit", vajaa=False):
    listat[id_] = rivit
    q = {"id": id_, "k": teksti, "l": id_, "p": p}
    if vajaa:
        q["vajaa"] = True
    kysymykset.append(q)
    print(id_, len(rivit), [r["n"] for r in rivit[:15]])
    json.dump({"aihe": "paikat", "lahteet": [
        "repon biisilistat (data/kerays/*.json, katalogi.json, data/biisivuodet.json)",
        "Wikidata SPARQL (maat, Suomen kunnat)",
        "en.wikipedia: List of languages / host cities / Eurovision Song Contest 2021-2026"],
        "listat": listat, "kysymykset": kysymykset}, open(ULOS, "w"), ensure_ascii=False, indent=0)


def sanakys(id_, teksti, sanat, **kw):
    kys(id_, teksti, rivita(sanat, nayta=NAYTA, **kw))


sanakys("paikat-biisi-kaupunki", "Nimeä kaupunki, joka mainitaan jonkin biisin nimessä", S.kaupungit())
sanakys("paikat-biisi-suomipaikka", "Nimeä suomalainen paikkakunta tai kaupunginosa, joka mainitaan jonkin biisin nimessä", S.suomipaikat())
sanakys("paikat-biisi-maa", "Nimeä maa, joka mainitaan jonkin biisin nimessä", S.maat())
sanakys("paikat-nainen", "Nimeä naisen etunimi, joka on jonkin biisin nimessä", S.naiset())
sanakys("paikat-mies", "Nimeä miehen etunimi, joka on jonkin biisin nimessä", S.miehet())
sanakys("paikat-elain", "Nimeä eläin, joka on jonkin biisin tai artistin nimessä", S.elaimet(), artistitkin=True)
sanakys("paikat-vari", "Nimeä väri, joka on jonkin biisin nimessä", S.varit(), karki=25)
sanakys("paikat-ruoka", "Nimeä ruoka tai juoma, joka on jonkin biisin nimessä", S.ruoat())
sanakys("paikat-ammatti", "Nimeä ammatti tai arvonimi, joka on jonkin biisin nimessä", S.ammatit())
sanakys("paikat-automerkki", "Nimeä automerkki, joka on jonkin biisin nimessä", S.automerkit(), karki=20)
sanakys("paikat-numero", "Nimeä luku, joka on jonkin biisin nimessä", S.numerot(biisit))
sanakys("paikat-keho", "Nimeä kehonosa, joka on jonkin biisin nimessä", S.kehonosat())

kys("paikat-festaripaikka", "Nimeä suomalainen paikkakunta, jossa järjestetään musiikkifestivaali",
    jarjestys(S.festaripaikat()), p="tapahtumat")
kys("paikat-viisukaupunki", "Nimeä kaupunki, jossa on järjestetty Euroviisut", jarjestys(S.viisukaupungit()), p="tapahtumat")
kys("paikat-viisufinaali", "Nimeä maa, joka on ollut Euroviisujen finaalissa 2020-luvulla", jarjestys(S.viisufinalistit()), p="tapahtumat")
kys("paikat-viisukieli", "Nimeä kieli, jolla on laulettu Euroviisuissa", jarjestys(S.viisukielet()), p="tapahtumat")
kys("paikat-hittikieli", "Nimeä kieli, jolla on tehty hittibiisi", jarjestys(S.hittikielet()), p="lajit")
kys("paikat-artistimaa", "Nimeä maa, josta tulee tunnettu artisti tai yhtye", jarjestys(S.artistimaat()), p="lajit")
