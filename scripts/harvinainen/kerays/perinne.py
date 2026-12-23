"""Harvinaisimman keruu: kaikille tutut suomalaisen musiikin kysymykset (perinne-).

    python3 scripts/harvinainen/kerays/perinne.py               (hakee puuttuvat ja kirjoittaa)
    python3 scripts/harvinainen/kerays/perinne.py --valimuisti  (vain välimuistista, nopea)

Biisit: muiden keruiden tiedostot (biisit-suomi, biisit-maailma, tutut), katalogi.json ja
Wikidata. Artistin tyyppi ja maa: suomi.json ja maat.json. Tyyli: Wikidata P136, katalogin
lajitieto ja tyylit-artistit.json. Tangot: MusicBrainzin suomalaisten tangokokoelmien raidat,
Wikidata ja nimet, joissa on "tango". Tangokuninkaalliset: Tangomarkkinoiden virallinen
voittajalista (tangomarkkinat.fi). iTunesiin ei tehdä hakuja.
"""
import collections, hashlib, json, os, re, sys, time, unicodedata, urllib.parse, urllib.request
from pathlib import Path

HAK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HAK))
import wd  # noqa: E402

DATA = HAK / "data"
ULOS = DATA / "kerays" / "perinne.json"
VAIN = "--valimuisti" in sys.argv


def lue(p):
    return json.loads((DATA / p).read_text())


def nrm(s):
    s = unicodedata.normalize("NFD", str(s).lower().replace("&", " ja ").replace("’", "'"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def vm(url):
    return os.path.join(wd.VM, hashlib.sha1(url.encode()).hexdigest() + ".json")


def mb(polku, **p):
    u = "https://musicbrainz.org/ws/2/" + polku + "?" + urllib.parse.urlencode(p)
    if VAIN and not os.path.exists(vm(u)):
        return {}
    return wd.hae(u, odota=1.2)


def sparql(k):
    d = "https://query.wikidata.org/sparql" + urllib.parse.urlencode({"query": k, "format": "json"})
    uusi = not os.path.exists(vm(d))
    r = wd.sparql(k)
    if uusi:
        time.sleep(1.5)
    return r


def qid(u):
    return u.rsplit("/", 1)[1]


# ---------------------------------------------------------------- aineisto

WDS = lue("wd-suomalaiset.json")
QS = [x["q"] for x in WDS]
SUOMI = lue("kerays/suomi.json")["listat"]["suomi-artistit"]
MAAT = lue("kerays/maat.json")["listat"]["maat-artistit"]
WDU = lue("wd-ulkomaiset.json")
BS = lue("kerays/biisit-suomi.json")
BM = lue("kerays/biisit-maailma.json")
TUTUT = lue("kerays/tutut.json")
KAT = json.loads((HAK.parents[1] / "katalogi.json").read_text())
TYYLIT = lue("kerays/tyylit-artistit.json")["listat"]


def tunniste(nimi):
    t = nrm(nimi).replace(" ", "-")
    if len(t) > 32:
        t = t[:32].rsplit("-", 1)[0]
    return t


# suomalaiset artistit: nrm(nimi) -> {tyyppi, fame, tyylit}
fi_art = {}


def fiartisti(nimi):
    return fi_art.setdefault(nrm(nimi), {"nimi": nimi, "tyyppi": set(), "fame": 0.0, "tyylit": set()})


for r in SUOMI:
    a = fiartisti(r["n"])
    a["fame"] = max(a["fame"], r["s"])
    a["tyyppi"] |= set(r["t"]) & {"mies", "nainen", "yhtye", "duo"}
alias_fi = {}
for r in SUOMI:
    for x in r.get("a", []):
        alias_fi.setdefault(nrm(x), nrm(r["n"]))


# Wikidatan tyylit (P136)
qnimi = {x["q"]: x["n"] for x in WDS}
for i in range(0, len(QS), 600):
    for r in sparql('SELECT ?x ?g ?gl WHERE { VALUES ?x {%s} ?x wdt:P136 ?g . ?g rdfs:label ?gl FILTER(lang(?gl)="en") }'
                    % " ".join("wd:" + q for q in QS[i:i + 600])):
        a = fiartisti(qnimi[qid(r["x"])])
        g = r["gl"].lower()
        if "metal" in g:
            a["tyylit"] |= {"metalli", "rock"}
        elif "rock and roll" in g or "rautalanka" in g or "rock" in g or "punk" in g or "grunge" in g:
            a["tyylit"].add("rock")
        if "hip" in g or g.startswith("rap"):
            a["tyylit"].add("rap")
        if "pop" in g:
            a["tyylit"].add("pop")
        if "schlager" in g or g == "tango":
            a["tyylit"].add("iskelma")

for lid, nimi in [("tyylit-artistit-metalli", "metalli"), ("tyylit-artistit-hiphop", "rap"),
                  ("tyylit-artistit-punk", "rock")]:
    for r in TYYLIT.get(lid, []):
        if "Q33" in r["t"] and nrm(r["n"]) in fi_art:
            a = fi_art[nrm(r["n"])]
            a["tyylit"].add(nimi)
            if nimi == "metalli":
                a["tyylit"].add("rock")

for n in ("Apulanta", "Käärijä"):
    fi_art.get(nrm(n), {"tyylit": set()})["tyylit"].discard("metalli")

# Katalogin lajit
katlaji = collections.defaultdict(collections.Counter)
for x in KAT:
    katlaji[nrm(x["artist"])][x.get("g")] += 1
for k, c in katlaji.items():
    for g, t in (("Rap", "rap"), ("Rock", "rock"), ("Iskelmä", "iskelma"), ("Pop", "pop")):
        if k in fi_art and c[g] >= max(1, 0.4 * sum(v for gg, v in c.items() if gg)):
            fi_art[k]["tyylit"].add(t)

# Käsin: ilmeiset iskelmälaulajat, joilta tyylitieto puuttuu
ISKELMA = """Olavi Virta,Reijo Taipale,Eino Grön,Katri Helena,Danny,Tapani Kansa,Paula Koivuniemi,Kari Tapio,Jari Sillanpää,
Arja Koriseva,Matti ja Teppo,Souvarit,Agents,Topi Sorsakoski,Tauno Palo,Henry Theel,Laila Kinnunen,Brita Koivunen,Marion Rung,
Marion,Carola,Annikki Tähti,Fredi,Kirka,Markku Aro,Frederik,Lea Laven,Berit,Jamppa Tuominen,Tapio Rautavaara,Irwin Goodman,
Juha Vainio,Vesa-Matti Loiri,Anita Hirvonen,Johnny,Pasi Kaunisto,Esko Rahkonen,Erkki Junkkarinen,Taisto Tammi,Meiju Suvas,
Arttu Wiskari,Anna Hanski,Joel Hallikainen,Yölintu,Finlanders,Kaija Koo,Vicky Rosti,Ami Aspelund,Monica Aspelund,Armi ja Danny,
Seija Simola,Virve Rosti,Jukka Kuoppamäki,Pepe Willberg,Sammy Babitzin,Rauli Badding Somerjoki,Mikko Alatalo,Kake Randelin,
Teuvo Oinas,Jorma Kääriäinen,Saija Varjus,Eija Kantola,Sauli Lehtonen,Tarja Ylitalo,Mamba""".replace("\n", "").split(",")
for n in ISKELMA:
    if nrm(n) in fi_art:
        fi_art[nrm(n)]["tyylit"].add("iskelma")
# Rock-, metalli- ja rapartistit eivät ole iskelmää yhden Wikidata-merkinnän perusteella
kasin = {nrm(n) for n in ISKELMA}
for k, a in fi_art.items():
    if a["tyylit"] & {"rock", "rap", "metalli"} and k not in kasin and not katlaji[k]["Iskelmä"]:
        a["tyylit"].discard("iskelma")
# Käsin: vanhojen tähtien tunnettuus on listassa liian pieni
for n, f in {"Olavi Virta": 220, "Reijo Taipale": 210, "Katri Helena": 250, "Danny": 180, "Eino Grön": 130,
             "Kari Tapio": 250, "Tapio Rautavaara": 150, "Irwin Goodman": 160, "Kirka": 180, "Paula Koivuniemi": 200,
             "Jari Sillanpää": 220, "Arja Koriseva": 140}.items():
    if nrm(n) in fi_art:
        fi_art[nrm(n)]["fame"] = max(fi_art[nrm(n)]["fame"], f)

# ulkomaiset artistit
ulk = {}
for r in MAAT:
    if "Q33" in r["t"]:
        continue
    k = nrm(r["n"])
    if k not in ulk or r["s"] > ulk[k]["fame"]:
        ulk[k] = {"fame": r["s"], "t": set(r["t"]) & {"mies", "nainen", "yhtye", "Q34"}}
ulk_slug = {}
for k, v in sorted(ulk.items(), key=lambda kv: -kv[1]["fame"]):
    ulk_slug.setdefault(tunniste(k), k)
for r in sorted(WDU, key=lambda r: -r["s"]):
    if "Q33" in r.get("m", []):
        continue
    k = nrm(r["n"])
    if k not in ulk:
        ulk[k] = {"fame": r["s"], "t": ({"yhtye"} if r["t"] == "yhtye" else set()) | ({"Q34"} & set(r.get("m", [])))}
    for n in [r["n"]] + r["a"]:
        ulk_slug.setdefault(tunniste(n), k)
ulk_slug.update({"2pac": ulk_slug.get("tupac-shakur"), "jay-z": ulk_slug.get("jay-z", "jay z")})


for n, f, t in [("Justin Timberlake", 150, "mies"), ("James Arthur", 90, "mies"), ("Teddy Swims", 80, "mies"),
                ("Dermot Kennedy", 60, "mies"), ("Jennie", 60, "nainen"), ("Fugees", 80, "yhtye"),
                ("Carola", 150, "nainen Q34")]:
    ulk.setdefault(nrm(n), {"fame": f, "t": set(t.split())})
    ulk_slug.setdefault(tunniste(n), nrm(n))


# ---------------------------------------------------------------- kieli

def sanat(t):
    return re.findall(r"[a-zåäöéü']+", t.lower().replace("’", "'"))


en_laskuri = collections.Counter()
for k, l in BM["listat"].items():
    if not k.startswith("bm-albumit"):
        a = ulk.get(ulk_slug.get(k[3:]) or "", {})
        for r in l:
            en_laskuri.update(set(sanat(r["n"])))
EN = {w for w, n in en_laskuri.items() if n >= 8}
# sanat, jotka ovat myös suomea (tai molempia): eivät yksin todista kumpaakaan
MOLEMMAT = set("on he me no to so ei ja en mina sun tie ota one kuka ken pan tan man van den der die la le el de mi tu si "
               "you".split()) - {"you", "one", "man"}
EN_VAHVA = set("the you your my love of and is it don't i'm can't me we they this that what when where how night day "
               "heart life world baby never always with for from be are was will not all just like girl boy time "
               "dream fire light dark home gone down up out over back little good bad blue black white red".split())
FI_SANA = set("ja on se mä sä ei en oon kun mun sun tää mitä mua sua niin vain kaikki minä sinä olen ole me te yö "
              "rakkaus sydän kaunis kesä talvi tyttö poika elämä maa meri tie kuu aurinko taivas unta uni ilta aamu "
              "laulu tango koti ikävä rakas enkeli kulta tuuli sade lumi valo varjo joki järvi saari mies nainen "
              "kuin jos nyt vielä aina ilman kanssa sinun minun meidän takaisin pois luona".split())
FI_PAATE = re.compile(r"\w\w(ssa|ssä|lla|llä|sta|stä|lle|ksi|nen|mme|tte|kaan|kään|inen|ista|aan|ään|een|iin|uun|yyn|"
                      r"ton|tön|tar|uus|yys)$")
RUOTSI = re.compile(r"\b(och|jag|är|det|att|på|för|inte|mig|dig|från|når|när|så)\b", re.I)


def kieli(nimi):
    """'fi', 'en' tai None, vain nimen perusteella."""
    w = sanat(nimi)
    if not w or RUOTSI.search(nimi) or "å" in nimi.lower():
        return None
    aak = any(c in nimi.lower() for c in "äö")
    fi = sum(x in FI_SANA and x not in MOLEMMAT for x in w)
    fip = sum(bool(FI_PAATE.search(x)) and x not in EN for x in w)
    env = sum(x in EN_VAHVA for x in w)
    if not aak and not fi and all(x in EN for x in w) and env and (len(w) > 1 or w[0] not in MOLEMMAT):
        return "en"
    if not env and (aak or fi or fip) and not all(x in EN for x in w):
        return "fi"
    return None


# ---------------------------------------------------------------- suomalaiset biisit

OMAT_FI = {"perinne-iskelma": {"g-iskelma"}, "perinne-fi-nainen": {"nainen"}, "perinne-fi-rock": {"g-rock"},
           "perinne-fi-rap": {"g-rap"}, "perinne-fi-pop": {"g-pop"},
           "perinne-fi-metalli": {"g-metalli", "yhtye"}}
OMAT_ULK = {"perinne-ulk-nainen": "nainen", "perinne-ulk-mies": "mies", "perinne-ulk-yhtye": "yhtye"}
omat = {}


def siisti(t):
    """Pois "(feat. X)", "[Vain elämää ...]", "(instr.)" ja perässä oleva tähti."""
    t = re.sub(r"\s*[\(\[][^)\]]*\b(feat|ft\.|vain elämää|instr)[^)\]]*[\)\]]", "", t, flags=re.I)
    return t.strip(" *") or t


class Lista:
    def __init__(self):
        self.r = {}

    def lisaa(self, nimi, s, tagit=(), aliakset=()):
        nimi = siisti(nimi)
        k = nrm(nimi)
        if not k:
            return
        r = self.r.get(k)
        if not r:
            r = self.r[k] = {"n": nimi, "s": 0, "t": set(), "a": {}}
        if s > r["s"]:
            r["s"], r["n"] = s, nimi
        r["t"] |= set(tagit)
        for a in aliakset:
            if nrm(a) and nrm(a) != k:
                r["a"][nrm(a)] = a

    def rivit(self):
        out = []
        for k, r in self.r.items():
            x = {"n": r["n"], "s": round(max(r["s"], 0.01), 2)}
            a = [v for n, v in r["a"].items() if n not in self.r]
            if a:
                x["a"] = a
            if r["t"]:
                x["t"] = sorted(r["t"])
            out.append(x)
        out.sort(key=lambda x: (-x["s"], x["n"]))
        return out


slug_fi = {}
for k, a in sorted(fi_art.items(), key=lambda kv: -kv[1]["fame"]):
    slug_fi.setdefault(tunniste(a["nimi"]), k)
for x in KAT:
    k = nrm(x["artist"])
    if k in fi_art or k in alias_fi:
        slug_fi.setdefault(tunniste(x["artist"]), alias_fi.get(k, k) if k not in fi_art else k)
for q in BS["kysymykset"]:
    if q["id"].startswith("biisit-"):
        s = q["id"][7:]
        if s not in slug_fi:
            n = nrm(s.replace("-", " "))
            slug_fi[s] = alias_fi.get(n, n)

kattier = {}
for x in KAT:
    k = (nrm(x["artist"]), nrm(x["title"]))
    kattier[k] = max(kattier.get(k, 0), {1: 3.0, 2: 2.0, 3: 1.5}.get(x.get("tier"), 1.2) * (1.3 if x.get("h") else 1))

fi_biisit = []  # (artistiavain, nimi, biisin suosio 0..1, aliakset, lisätagit)
for lid, rivit in BS["listat"].items():
    if not lid.startswith("biisit-") or not rivit:
        continue
    ak = slug_fi.get(lid[7:], nrm(lid[7:].replace("-", " ")))
    huippu = max(r["s"] for r in rivit)
    for r in rivit:
        if re.search(r"\b(remix|commentary|karaoke|instrumental)\b", r["n"], re.I):
            continue
        fi_biisit.append((ak, r["n"], (r["s"] / huippu) ** 0.9, r.get("a", []), ()))
for x in KAT:
    k = nrm(x["artist"])
    k = k if k in fi_art else alias_fi.get(k)
    if k:
        g = {"Rap": "rap", "Rock": "rock", "Iskelmä": "iskelma", "Pop": "pop"}.get(x.get("g"))
        fi_biisit.append((k, x["title"], 0.4, [], (g,) if g else ()))

# Wikidatan levytykset (kattavuus)
for i in range(0, len(QS), 500):
    for r in sparql('SELECT ?s ?p ?fi ?en ?lang ?sl WHERE { VALUES ?p {%s} ?s wdt:P175 ?p . ?s wdt:P31 ?c . '
                    'VALUES ?c {wd:Q134556 wd:Q7366 wd:Q105543609 wd:Q2188189 wd:Q207628} '
                    'OPTIONAL{?s rdfs:label ?fi FILTER(lang(?fi)="fi")} OPTIONAL{?s rdfs:label ?en FILTER(lang(?en)="en")} '
                    'OPTIONAL{?s wdt:P407 ?lang} OPTIONAL{?s wikibase:sitelinks ?sl} }'
                    % " ".join("wd:" + q for q in QS[i:i + 500])):
        n = r.get("fi") or r.get("en")
        if n:
            n = re.sub(r"\s*\([^)]*\)$", "", n)
            kl = {"Q1412": ("suomeksi",), "Q1860": ("englanniksi",)}.get(qid(r.get("lang", "/x")), ())
            fi_biisit.append((nrm(qnimi[qid(r["p"])]), n, min(1, 0.05 + int(r.get("sl", 0)) / 20), [], kl))

# tutut.json: myös suomalaisten artistien listat
for q in TUTUT["kysymykset"]:
    ak = slug_fi.get(re.sub(r"^tutut-", "", q["l"]))
    if ak and "albumi" not in q["k"]:
        huippu = max(r["s"] for r in TUTUT["listat"][q["l"]])
        fi_biisit += [(ak, r["n"], (r["s"] / huippu) ** 0.9, r.get("a", []), ()) for r in TUTUT["listat"][q["l"]]]

# artistin valtakieli
kl_art = collections.defaultdict(collections.Counter)
for ak, n, p, a, t in fi_biisit:
    kl_art[ak][kieli(n)] += 1

fil = Lista()
for ak, n, p, al, lisat in fi_biisit:
    art = fi_art.get(ak) or fi_art.get(alias_fi.get(ak, "")) or {"tyyppi": set(), "fame": 10, "tyylit": set()}
    s = (15 + art["fame"]) * p * kattier.get((ak, nrm(n)), 1.0)
    t = {"suomalainen"} | {x for x in art["tyyppi"]} | set(lisat)
    if "duo" in t:
        t.add("yhtye")
    ty = art["tyylit"]
    t |= {"g-" + x for x in ty}
    kl = kieli(n)
    if not kl and not t & {"suomeksi", "englanniksi"}:
        c = kl_art[ak]
        kaikki = sum(c.values())
        f, e = c["fi"], c["en"]
        if kaikki >= 8 and f >= 5 and f / (f + e) >= 0.9 and e / kaikki <= 0.06 \
                and not all(x in EN for x in sanat(n)) and not RUOTSI.search(n):
            kl = "fi"
        elif kaikki >= 8 and e >= 5 and e / (f + e) >= 0.95 and f / kaikki <= 0.04 \
                and not any(c_ in n.lower() for c_ in "äöå"):
            kl = "en"
    if kl:
        t.add({"fi": "suomeksi", "en": "englanniksi"}[kl])
    fil.lisaa(n, s, t, al)
    for lid, ehto in OMAT_FI.items():
        if ehto <= t:
            omat.setdefault(lid, Lista()).lisaa(n, s, (), al)


# ---------------------------------------------------------------- ulkomaiset biisit

ul = Lista()
puuttuu = []
ulk_biisit = []
for data, etuliite in ((BM, "bm-"), (TUTUT, "")):
    for q in data["kysymykset"]:
        lid = q["l"]
        if "albumi" in q["k"] or "albumit" in lid or q.get("albumi"):
            continue
        m = re.match(r"(?:bm-|tutut-)?(?:biisit-)?(.+)", lid)
        ak = ulk_slug.get(m.group(1))
        if etuliite == "" and m.group(1) in slug_fi:
            continue
        if not ak:
            puuttuu.append(lid)
            continue
        rivit = data["listat"][lid]
        huippu = max(r["s"] for r in rivit)
        for r in rivit:
            if not re.search(r"\b(remix|commentary|karaoke|instrumental)\b", r["n"], re.I):
                ulk_biisit.append((ak, r["n"], (r["s"] / huippu) ** 0.9, r.get("a", [])))
for x in KAT:
    k = nrm(x["artist"])
    if k in ulk and k not in fi_art:
        ulk_biisit.append((k, x["title"], 0.5, []))
for ak, n, p, al in ulk_biisit:
    a = ulk[ak]
    s = (10 + a["fame"]) * p * kattier.get((ak, nrm(n)), 1.0)
    t = {"ulk"} | (a["t"] & {"mies", "nainen", "yhtye"})
    if "Q34" in a["t"]:
        t.add("ruotsi")
    ul.lisaa(n, s, t, al)
    for lid, ehto in OMAT_ULK.items():
        if ehto in t:
            omat.setdefault(lid, Lista()).lisaa(n, s, (), al)
print("ulkomaisia listoja ilman artistia:", len(puuttuu), puuttuu[:30])


# ---------------------------------------------------------------- tangot

EI_TANGO = re.compile(r"valssi|humppa|jenkka|foxtrot|polkka|medley|potpur|sikermä|sininen uni$|intro|^(satulinna|lili marleen|idi amin|tohtori fuckenstein)$", re.I)
tango = Lista()
rel = {}
for q in ['release:(tango OR tangot OR tangoja OR tangojen OR tangoa) AND country:FI',
          'release:(tango* AND (suomi OR suomalaiset OR suosikki*))',
          'release:(tangot OR tangoja OR tangomarkkinat OR tangokuningas OR tangokuningatar OR tangokuninkaalliset OR tangolaulut)',
          'release:(suomalaiset AND tangot) OR release:(suosikkitangot) OR release:(tangokansio) OR release:(tangoparatiisi) OR release:(tangolla) OR release:(tangon)',
          'releasegroup:(tango*) AND country:FI']:
    for off in range(0, 600, 100):
        p = {"query": q, "fmt": "json", "limit": 100}
        if off or q.startswith(("release:(tango OR", "release:(tango* AND", "release:(tangot OR")):
            p["offset"] = off
        d = mb("release", **p)
        for r in d.get("releases", []):
            rel[r["id"]] = (r["title"], r.get("country"), r.get("text-representation", {}).get("language"))
        if off + 100 >= d.get("count", 0) or "offset" not in p:
            break
FIN = re.compile(r"[äö]|suom|suosik|tangot|tangoja|kuning|markkin|unohtum|parhaat|kauneim|kulta", re.I)
valitut = {k: v for k, v in rel.items()
           if "tango" in v[0].lower() and (v[1] == "FI" or v[2] == "fin") and (FIN.search(v[0]) or v[2] == "fin")}
raidat = collections.defaultdict(lambda: [collections.Counter(), set()])
for k, v in valitut.items():
    u = "https://musicbrainz.org/ws/2/release/%s?inc=recordings+artist-credits&fmt=json" % k
    if VAIN and not os.path.exists(vm(u)):
        continue
    for m in wd.hae(u, odota=1.1).get("media", []):
        for t in m.get("tracks", []):
            arts = [nrm(a["artist"]["name"]) for a in t.get("artist-credit", [])]
            n = re.sub(r"\s*[\(\[][^)\]]*(live|remaster|versio|version|\d{4})[^)\]]*[\)\]]", "", t["title"], flags=re.I).strip()
            suom = any(a in fi_art or a in alias_fi for a in arts)
            if EI_TANGO.search(n) or not (suom or kieli(n) == "fi"):
                continue
            x = raidat[nrm(n)]
            x[0][n] += 1
            x[1].add(v[0])
for k, (nimet, levyt) in raidat.items():
    n = max(nimet, key=lambda x: (nimet[x], -sum(c.isupper() for c in x)))
    tuttu = fil.r.get(k, {}).get("s", 0)
    tango.lisaa(n, len(levyt) * 40 + min(tuttu, 400) * 0.15 + 1)
for r in sparql('SELECT ?s ?fi ?sl WHERE { ?s wdt:P136 ?g . ?g rdfs:label ?gl FILTER(lang(?gl)="en" && CONTAINS(?gl,"tango")) '
                '?s wdt:P407 wd:Q1412 . ?s rdfs:label ?fi FILTER(lang(?fi)="fi") OPTIONAL{?s wikibase:sitelinks ?sl} }'):
    n = re.sub(r"\s*\([^)]*\)$", "", r["fi"])
    if not n.endswith("muistolle"):
        tango.lisaa(n, 100 + 20 * int(r.get("sl", 0)))
for k, r in fil.r.items():
    if re.search(r"tango(n|a)?\b", k) and not EI_TANGO.search(r["n"]) and "englanniksi" not in r["t"] \
            and "g-metalli" not in r["t"]:
        tango.lisaa(r["n"], 20 + r["s"] * 0.2)
# Käsin: tunnetuimmat kärkeen (vain nimet, jotka jo ovat lähteistä tulleita)
for n, s in [("Satumaa", 1000), ("Täysikuu", 600), ("Liljankukka", 560), ("Tähdet meren yllä", 300),
             ("Sateen tango", 420), ("Hopeinen kuu", 200), ("Kotkan ruusu", 150), ("Tango Desirée", 380),
             ("Mustasukkaisuutta", 250), ("Syyspihlajan alla", 400), ("Yön tango", 250), ("Elämäni nainen", 300),
             ("Kangastus", 200), ("Pieni sydän", 100), ("Unohtumaton ilta", 100), ("Tango pelargonia", 450),
             ("Siks oon mä suruinen", 250), ("Erottamattomat", 200), ("Lapin tango", 250), ("Hurmio", 150)]:
    if nrm(n) in tango.r:
        tango.r[nrm(n)]["s"] = max(tango.r[nrm(n)]["s"], s)


# ---------------------------------------------------------------- tangokuninkaalliset

kuningas = Lista()


# Lähde: https://tangomarkkinat.fi/laulukilpailu/ (voittajat vuosittain, luettu 23.12.2026).
# Parit muodossa "kuningatar & kuningas".
VOITTAJAT = """Raija Mäntyniemi & Juho Punkeri; Hanna Hirvonen & Veeti Tikkanen; Miia Laitinen & Harri Hautaniemi;
Charlotta Saari & Pasi Flodström; Heta Halonen & Keijo Hietikko; Pirita Niemenmaa & Johannes Vatjus;
Saana Sassali & Jarno Kokko; Aino Niemi & Teijo Lindström; Erika Vikman & Marco Lundberg;
Susanna Heikki & Aki Samuli; Maria Tyyster & Teemu Roivainen; Heidi Pakarinen & Kyösti Mäkimattila;
Hanna Talikainen & Jukka Hallikainen; Jenna Bågeberg & Henri Stenroth; Elina Vettenranta & Marko Lämsä;
Kati Fors & Saska Helmikallio; Johanna Debreczeni & Tommi Soidinmäki; Saija Tuupanen & Kari Hirvonen;
Johanna Pakonen & Mikko Kilkkinen; Mira Sunnari & Erkki Räsänen; Mira Kunnasluoto & Antti Raiski;
Taina Kokkonen & Petri Hervanto; Kirsi Ranto & Jouni Keronen; Niina Päivänurmi & Matti Korkiala;
Saija Varjus & Tomi Markkola; Marita Taavitsainen & Jari Sillanpää; Tiina Räsänen & Sauli Lehtonen;
Merja Raski & Sebastian Ahlgren; Eija Kantola & Mika Pohjonen; Kaija Pohjola & Jaska Mäkynen;
Jaana Lammi & Jouni Raitio; Arja Koriseva & Risto Nevala; Kirsi Rissanen & Kari Piironen;
Arja Sipola & Harri Lahti"""
NAISET = ["Mervi Koponen"]
MIEHET = ["Pekka Mikkola", "Marko Maunuksela", "Amadeus Lundberg", "Teuvo Oinas", "Kauko Simonen"]
for pari in VOITTAJAT.replace("\n", " ").split(";"):
    n, m = (x.strip() for x in pari.split("&"))
    NAISET.append(n)
    MIEHET.append(m)
TUNNETUT = {"Jari Sillanpää": 1000, "Arja Koriseva": 800, "Erika Vikman": 700, "Saija Varjus": 300,
            "Sauli Lehtonen": 300, "Amadeus Lundberg": 250, "Marita Taavitsainen": 250, "Eija Kantola": 200,
            "Johanna Debreczeni": 180, "Kyösti Mäkimattila": 150}
for nimet, sp in ((NAISET, "nainen"), (MIEHET, "mies")):
    for n in nimet:
        kuningas.lisaa(n, TUNNETUT.get(n, 30) + fi_art.get(nrm(n), {"fame": 0})["fame"], {sp})


# ---------------------------------------------------------------- tiedosto

listat = {"perinne-biisit-fi": fil.rivit(), "perinne-biisit-ulk": ul.rivit(),
          "perinne-tangot": tango.rivit(), "perinne-tangokuninkaalliset": kuningas.rivit()}
listat.update({lid: l.rivit() for lid, l in omat.items()})

# Käsin: kärkeen kappaleet, jotka suomalainen keksii ensimmäisinä (vain lähteissä jo olevat)
KARKI = {
    "perinne-fi-pop": ["Beibi", "Missä muruseni on", "Frontside Ollie", "Vapaus käteen jää",
                       "Ei suomalaiset tanssi", "Pokka", "Prinsessalle", "Ohikiitävää", "Syypää sun hymyyn"],
    "perinne-fi-rap": ["Häissä", "Timantit on ikuisia", "Fresh", "Ikuinen vappu", "Selvä päivä"],
    "perinne-biisit-fi": ["Satumaa", "Hard Rock Hallelujah", "Cha Cha Cha", "Olen suomalainen", "Sandstorm",
                          "Paratiisi", "Häissä", "Timantit on ikuisia", "Tahroja paperilla", "Beibi",
                          "Murheellisten laulujen maa", "In the Shadows", "Hengaillaan", "Letkis"],
    "perinne-biisit-ulk": ["Dancing Queen", "Bohemian Rhapsody", "Yesterday", "Billie Jean", "Shape of You",
                           "We Will Rock You", "Let It Be", "Mamma Mia", "Thriller", "Blinding Lights"],
    "perinne-ulk-nainen": ["I Will Always Love You", "Poker Face", "My Heart Will Go On", "Rolling in the Deep",
                           "Shake It Off", "Like a Prayer", "Toxic", "Waka Waka (This Time for Africa)", "Jolene",
                           "...Baby One More Time", "Umbrella", "Euphoria"],
    "perinne-ulk-mies": ["Billie Jean", "Shape of You", "Thriller", "Can't Help Falling In Love", "Beat It",
                         "Blinding Lights", "Wake Me Up", "Perfect", "Angels", "Imagine"],
    "perinne-ulk-yhtye": ["Dancing Queen", "Bohemian Rhapsody", "Yesterday", "We Will Rock You", "Let It Be",
                          "Mamma Mia", "Nothing Else Matters", "The Final Countdown", "Highway to Hell"],
    "perinne-iskelma": ["Satumaa", "Kulkuri ja joutsen", "Hopeinen kuu", "Olen suomalainen", "Juna kulkee - Il Treno Va",
                        "Letkis", "Puhelinlangat laulaa", "Katson sineen taivaan", "Täysikuu", "Hengaillaan",
                        "Kielletyt leikit", "Myrskyn jälkeen", "Anna mulle tähtitaivas", "Sininen uni"],
    "perinne-fi-rock": ["Hard Rock Hallelujah", "Murheellisten laulujen maa", "Mitä kuuluu", "Paratiisi", "Nuoruustango",
                        "Autiotalo", "Levoton tyttö", "In the Shadows", "Join Me", "Pohjois-Karjala",
                        "Tahroja paperilla", "Jos sä tahdot niin", "Sininen ja valkoinen"],
}
for lid, nimet in KARKI.items():
    rivit = {nrm(r["n"]): r for r in listat.get(lid, [])}
    huippu = max(r["s"] for r in rivit.values())
    for i, n in enumerate(nimet):
        if nrm(n) in rivit:
            rivit[nrm(n)]["s"] = round(huippu * (1.6 - i * 0.03), 2)
        else:
            print("kärki puuttuu:", lid, n)
    listat[lid].sort(key=lambda r: (-r["s"], r["n"]))
kys = []


def kysymys(i, k, l, *tagit, vajaa=True):
    q = {"id": "perinne-" + i, "k": k, "l": l, "p": "suomi"}
    if tagit:
        q["e"] = {"t": [list(t) for t in tagit]}
    if vajaa:
        q["vajaa"] = True
    n = sum(all(set(t) & set(r.get("t", [])) for t in tagit) for r in listat[l])
    if n >= 30:
        kys.append(q)
    else:
        print("liian vähän:", q["id"], n)


F, U = "perinne-biisit-fi", "perinne-biisit-ulk"
kysymys("tango", "Nimeä suomalainen tango", "perinne-tangot")
kysymys("tangokuninkaalliset", "Nimeä tangokuningas tai tangokuningatar", "perinne-tangokuninkaalliset")
kysymys("iskelma", "Nimeä suomalainen iskelmä", "perinne-iskelma")
kysymys("rockbiisi", "Nimeä suomalainen rockbiisi", "perinne-fi-rock")
kysymys("rapbiisi", "Nimeä suomalainen rap-biisi", "perinne-fi-rap")
kysymys("popbiisi", "Nimeä suomalainen popbiisi", "perinne-fi-pop")
kysymys("suomibiisi", "Nimeä suomalaisen artistin biisi", F)
kysymys("suomenkielinen", "Nimeä suomenkielinen biisi", F, ["suomeksi"])
kysymys("suomi-englanniksi", "Nimeä suomalaisen artistin englanninkielinen biisi", F, ["englanniksi"])
kysymys("suomi-nainen", "Nimeä suomalaisen naisartistin biisi", "perinne-fi-nainen")
kysymys("suomi-mies", "Nimeä suomalaisen miesartistin biisi", F, ["mies"])
kysymys("suomi-yhtye", "Nimeä suomalaisen yhtyeen biisi", F, ["yhtye"])
kysymys("suomi-metalli", "Nimeä suomalaisen metalliyhtyeen biisi", "perinne-fi-metalli")
kysymys("ulk-nainen", "Nimeä ulkomaisen naisartistin biisi", "perinne-ulk-nainen")
kysymys("ulk-mies", "Nimeä ulkomaisen miesartistin biisi", "perinne-ulk-mies")
kysymys("ulk-yhtye", "Nimeä ulkomaisen yhtyeen biisi", "perinne-ulk-yhtye")
kysymys("ruotsi", "Nimeä ruotsalaisen artistin biisi", U, ["ruotsi"])

d = {"aihe": "perinne",
     "lahteet": ["data/kerays/biisit-suomi.json, biisit-maailma.json, tutut.json, suomi.json, maat.json, "
                 "tyylit-artistit.json", "HittiSpotin katalogi.json", "Wikidata SPARQL (P136, P175, P407)",
                 "MusicBrainz: suomalaisten tangokokoelmien raidat", "tangomarkkinat.fi/laulukilpailu: voittajat 1985-2026"],
     "listat": listat, "kysymykset": kys}
tmp = str(ULOS) + ".tmp"
json.dump(d, open(tmp, "w"), ensure_ascii=False, separators=(",", ":"))
os.replace(tmp, ULOS)
print({k: len(v) for k, v in listat.items()}, len(kys))
