"""Harvinaisimman keruu: suomalaiset artistit helpoissa ryhmissä (paikka "suomi").

    python3 scripts/harvinainen/kerays/suomart.py

Tulos: scripts/harvinainen/data/kerays/suomart.json (ks. KERAYS.md).
Pohjana suomi-, tyylit-artistit- ja ihmiset-keruut sekä biisivuodet ja katalogi;
täydennys Wikidatasta, MusicBrainzista (alue, tagit) ja en.wikipedian luokista.
Ryhmään kuuluminen tulee aina lähteestä; käsin on säädetty vain järjestystä
(KARKI) ja lisätty kirjoitusasuja (ALIAKSET).
"""
import ast, json, re, sys, urllib.parse
from collections import Counter, defaultdict
from pathlib import Path

HAK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HAK))
sys.path.insert(0, str(HAK / "kerays"))
import wd  # noqa: E402
import suomi  # noqa: E402  (sparql, luokka, nrm)
from suomi import nrm, qid  # noqa: E402

DATA = HAK / "data"
ULOS = DATA / "kerays" / "suomart.json"


def lue(n):
    return json.load(open(DATA / n))


SU = lue("kerays/suomi.json")["listat"]["suomi-artistit"]
TY = lue("kerays/tyylit-artistit.json")["listat"]
S = lue("wd-suomalaiset.json")
BV = lue("biisivuodet.json")["suomi"]
KAT = json.load(open(HAK.parents[1] / "katalogi.json"))
QS = [e["q"] for e in S]
QNIMI = {e["q"]: nrm(e["n"]) for e in S}
SITE = {nrm(e["n"]): e["s"] for e in S}

# ---------------------------------------------------------------- Wikidata


def arvot(l):
    return " ".join("wd:" + q for q in l)


def paloina(l, n):
    for i in range(0, len(l), n):
        yield l[i:i + n]


OM = defaultdict(lambda: defaultdict(set))
for osa in paloina(QS, 600):
    for r in suomi.sparql('SELECT ?x ?p ?v WHERE { VALUES ?x { %s } { ?x wdt:P103 ?v. BIND("P103" AS ?p)} UNION { ?x wdt:P1412 ?v. BIND("P1412" AS ?p)} UNION { ?x p:P106/ps:P106 ?v. BIND("P106" AS ?p)} UNION { ?x wdt:P136 ?v. BIND("P136" AS ?p)} UNION { ?x wdt:P742 ?v. BIND("P742" AS ?p)} UNION { ?x wdt:P463 ?v. BIND("P463" AS ?p)} }' % arvot(osa)):
        OM[QNIMI[qid(r["x"])]][r["p"]].add(r["v"].rsplit("/", 1)[-1] if "/entity/" in r["v"] else r["v"])
KUOLI = {}
for osa in paloina(QS, 800):
    for r in suomi.sparql("SELECT ?x (YEAR(?d) AS ?y) WHERE { VALUES ?x { %s } ?x wdt:P570|wdt:P576 ?d. }" % arvot(osa)):
        if "y" in r:
            KUOLI[QNIMI[qid(r["x"])]] = int(r["y"])
VUODET = defaultdict(list)  # nimi -> [(vuosi, kieli)]
for osa in paloina(QS, 500):
    for r in suomi.sparql("SELECT ?x (YEAR(?d) AS ?y) (LANG(?t) AS ?tl) ?l WHERE { VALUES ?x { %s } ?w wdt:P175 ?x. ?w wdt:P577 ?d. OPTIONAL{?w wdt:P407 ?l} }" % arvot(osa)):
        if "y" in r:
            VUODET[QNIMI[qid(r["x"])]].append((int(r["y"]), r.get("l", "").rsplit("/", 1)[-1]))
KUV = defaultdict(str)
for osa in paloina(QS, 600):
    for r in suomi.sparql('SELECT ?x ?d WHERE { VALUES ?x { %s } ?x schema:description ?d. FILTER(lang(?d)="fi"||lang(?d)="en") }' % arvot(osa)):
        KUV[QNIMI[qid(r["x"])]] += " | " + r["d"].lower()


def alatyylit(juuret, ehdokkaat):
    out = set()
    for osa in paloina(sorted(ehdokkaat), 200):
        out |= {qid(r["x"]) for r in suomi.sparql(
            "SELECT DISTINCT ?x WHERE { VALUES ?x { %s } VALUES ?j { %s } ?x wdt:P279* ?j. }" % (arvot(osa), arvot(juuret)))}
    return out


TYYLIT = {v for o in OM.values() for v in o.get("P136", ()) if re.match(r"Q\d+$", v)}
POP = alatyylit(["Q37073"], TYYLIT)
ROCK = alatyylit(["Q11399"], TYYLIT)
METALLI = alatyylit(["Q38848"], TYYLIT)
# Viipurissa syntyneet ovat pelaajalle karjalaisia (maakuntatieto kattaa vain nyky-Suomen).
VIIPURI = set()
for osa in paloina(QS, 800):
    for r in suomi.sparql('SELECT ?x WHERE { VALUES ?x { %s } ?x wdt:P19|wdt:P740 ?p. ?p rdfs:label ?l. FILTER(?l IN ("Viipuri"@fi, "Sortavala"@fi, "Käkisalmi"@fi, "Terijoki"@fi, "Koivisto"@fi)) }' % arvot(osa)):
        VIIPURI.add(QNIMI[qid(r["x"])])

# ---------------------------------------------------------------- MusicBrainz


def mb(q, maks=1000):
    out, off = [], 0
    while off < maks:
        try:
            d = wd.hae("https://musicbrainz.org/ws/2/artist?" + urllib.parse.urlencode(
                {"query": q, "limit": 100, "offset": off, "fmt": "json"}), odota=1.2)
        except SystemExit:
            print("MusicBrainz ohitettu:", q)
            break
        out += d.get("artists", [])
        off += 100
        if off >= d.get("count", 0):
            break
    return out


PAIKAT = {
    "lahti": ["Lahti", "Heinola", "Nastola", "Hollola"], "jkl": ["Jyväskylä", "Jämsä", "Äänekoski"],
    "kuopio": ["Kuopio"], "pori": ["Pori"],
    "pohjanmaa": ["Vaasa", "Seinäjoki", "Kokkola", "Jakobstad", "Pietarsaari", "Lapua", "Kauhava", "Kurikka", "Alavus",
                  "Ilmajoki", "Närpes", "Vörå", "South Ostrobothnia", "Ostrobothnia", "Central Ostrobothnia"],
    "lappi": ["Rovaniemi", "Kemi", "Tornio", "Sodankylä", "Inari", "Kemijärvi", "Keminmaa", "Kittilä", "Lapland"],
    "savo": ["Kuopio", "Iisalmi", "Varkaus", "Mikkeli", "Savonlinna", "Pieksämäki", "Siilinjärvi", "North Savo",
             "South Savo", "Northern Savonia", "Southern Savonia"],
    "karjala": ["Joensuu", "Lappeenranta", "Imatra", "Kitee", "Lieksa", "Nurmes", "Outokumpu", "North Karelia", "South Karelia"]}


def mb_paikka(k):
    nimet = {nrm(p) for p in PAIKAT[k]}
    for p in PAIKAT[k]:
        for a in mb('(beginarea:"%s" OR area:"%s") AND country:FI' % (p, p)):
            if nimet & {nrm(a.get("area", {}).get("name", "")), nrm(a.get("begin-area", {}).get("name", ""))}:
                yield a


MBT = {k: mb("country:FI AND " + q) for k, q in {
    "huumori": '(tag:comedy OR tag:parody OR tag:humppa OR tag:humor OR tag:"comedy rock")',
    "lasten": '(tag:"children\'s music" OR tag:lastenmusiikki)',
    "tanssi": "(tag:iskelmä OR tag:dansband OR tag:tango OR tag:schlager)",
    "rock": '(tag:suomirock OR tag:"suomi rock" OR tag:rock) AND type:group',
    "pop": "tag:pop"}.items()}

LUOKAT = {c: {nrm(re.sub(r" \(.*\)$", "", o)) for o in suomi.luokka(c)} for c in [
    "Swedish-speaking Finns", "Finnish lyricists", "Finnish heavy metal singers", "Finnish pop singers",
    "Finnish pop music groups", "Finnish rock music groups", "Finnish children's musicians"]}

# ---------------------------------------------------------------- artistit

R = {}  # nrm(nimi) -> rivi
for r in SU:
    k = nrm(r["n"])
    if k not in R:
        R[k] = {"n": r["n"], "a": set(r.get("a", [])), "s": r["s"], "t": set(r["t"])}
    else:
        R[k]["a"] |= set(r.get("a", []))
        R[k]["t"] |= set(r["t"])
ALIASNIMI = {}
for k, r in R.items():
    for a in r["a"]:
        ALIASNIMI.setdefault(nrm(a), k)


def rivi(nimi, yhtye=None):
    """Olemassa oleva rivi tai uusi (vain lähteen nimellä)."""
    k = nrm(nimi)
    k = k if k in R else ALIASNIMI.get(k, k)
    if k not in R:
        R[k] = {"n": nimi, "a": set(), "s": 0.05, "t": {"yhtye"} if yhtye else set()}
    return k


def mb_avain(a):
    if not nrm(a["name"]) or a.get("type") in ("Character", "Other") or a["name"].startswith("["):
        return None
    k = rivi(a["name"], a.get("type") in ("Group", "Orchestra", "Choir"))
    R[k]["a"] |= {x["name"] for x in a.get("aliases", []) if x.get("locale") in (None, "fi", "en") and nrm(x["name"]) != k}
    return k


def nimista(joukko):
    """Lähteen nimet -> rivien avaimet (vain jo tunnetut)."""
    return {n if n in R else ALIASNIMI[n] for n in joukko if n in R or n in ALIASNIMI}


def on_yhtye(k):
    return "yhtye" in R[k]["t"]


def tyyli(joukko):
    return {k for k, o in OM.items() if o.get("P136", set()) & joukko}


def tyylilista(lid, ehto=lambda r: True):
    out = set()
    for r in TY[lid]:
        if "Q33" in r["t"] and ehto(r):
            k = rivi(r["n"], "yhtye" in r["t"])
            R[k]["a"] |= set(r.get("a", []))
            out.add(k)
    return out


# katalogin tyylilaji ja vuodet
KATG, KATV = defaultdict(Counter), defaultdict(list)
for s in KAT:
    for a in re.split(r"\s+(?:&|feat\.?|ft\.?|x)\s+|,\s+", s["artist"]):
        if nrm(a) in R or nrm(a) in ALIASNIMI:
            k = nrm(a) if nrm(a) in R else ALIASNIMI[nrm(a)]
            KATG[k][s.get("g")] += 1
            KATV[k].append(s.get("year"))

# ---------------------------------------------------------------- täydennys ehdokkaista

# Ehdokas hyväksytään vain, jos en.wikipedian artikkeli vahvistaa asian (säännöllinen lauseke).
EHDOKKAAT = {
    "huumori": (r"humou?r|comic|comed|parod|satir", "Irwin Goodman|M. A. Numminen|Jaakko Teppo|Juha Vainio|Teemu Keisteri|Kummeli|Turo's Hevi Gee|Solistiyhtye Suomi|Frederik|Matti ja Teppo|Alivaltiosihteeri|Kari Tapio|Martti Servo|Sepi Kumpulainen|Mertaranta|Aki Sirkesalo|Gösta Sundqvist|Tuomari Nurmio|Pertti Kurikan Nimipäivät|Vesa-Matti Loiri|Spede Pasanen|Reino Helismaa|Matti Jurva|Pikku G|Armi Aavikko|Elmo (singer)"),
    "lasten": (r"children|kids", "M. A. Numminen|Mimmit|Fröbelin Palikat|Hevisaurus|Ti-Ti Nalle|Pikku Kakkonen|Soili Perkiö|Mikko Alatalo|Mikko Perkoila|Marjatta Pokela|Ella ja Aleksi|Arttu Wiskari|Benny Törnroos|Simo Salminen|Pentti Rasinkangas"),
    "sanoittaja": (r"lyricist|lyrics (for|by)|wrote (the )?lyrics|songwriter", "Vexi Salmi|Gösta Sundqvist|Sinikka Svärd|Heikki Salo|Pertti Reponen|J. Karjalainen|Tuomas Holopainen|Turkka Mali|Saukki|Liisa Akimof|Orvokki Itä|Jukka Itkonen|Raul Reiman|Anna-Leena Härkönen"),
    "lahti": (r"\bLahti\b|Heinola|Hollola", "Uniikki|Elonkerjuu|Kymppilinja|Pelle Miljoona|Teräsbetoni|Lapinlahden Linnut|Tommi Läntinen"),
    "pori": (r"\bPori\b", "Pate Mustajärvi|Frederik"),
    "kuopio": (r"Kuopio", "Kari Tapio|Ruudolf"),
    "jkl": (r"Jyväskylä", "Ressu Redford|Jukka Poika|Pekka Ruuska"),
    "pohjanmaa": (r"Ostrobothnia|Vaasa|Seinäjoki|Kokkola", "Jaakko Teppo|Jukka Kuoppamäki|Komiat|Suvi Teräsniska"),
    "karjala": (r"Joensuu|Lappeenranta|Imatra|Kitee|Karelia|Vyborg", "Pekka Ruuska|Anna Hanski"),
    "englanti": (r"English", "Disco Ensemble|Indica (Finnish band)|The 69 Eyes|Lovex|Reckless Love|Battle Beast|Negative (band)|Softengine|Amorphis|Saara Aalto"),
}

# ---------------------------------------------------------------- ryhmät

J = {}
for k, mk in {"lahti": ["k-lahti", "r-paijat-hame"], "jkl": ["k-jyvaskyla"], "kuopio": ["k-kuopio"], "pori": ["k-pori"],
              "pohjanmaa": ["r-pohjanmaa", "r-etela-pohjanmaa", "k-kokkola"], "lappi": ["r-lappi"],
              "savo": ["r-pohjois-savo", "r-etela-savo"], "karjala": ["r-pohjois-karjala", "r-etela-karjala"]}.items():
    J[k] = {n for n, r in R.items() if set(mk) & r["t"]} | {x for x in map(mb_avain, mb_paikka(k)) if x}
J["karjala"] |= nimista(VIIPURI)

# Ruotsinkieliset: en.wikipedian luokka, äidinkieli ruotsi tai kuvaus.
J["ruotsi"] = nimista(LUOKAT["Swedish-speaking Finns"]) \
    | {k for k, o in OM.items() if "Q9027" in o.get("P103", ()) or ("Q9027" in o.get("P1412", ()) and "Q1412" not in o.get("P1412", ()))} \
    | {k for k, d in KUV.items() if re.search(r"suomenruotsal|ruotsinkiel|swedish.speaking|finland.swedish|finnish.swedish", d)}
J["ruotsi"] = nimista(J["ruotsi"])

# Ulkomailla menestynyt: artikkeli vähintään kahdeksassa Wikipedian kieliversiossa.
J["maailmalla"] = nimista({k for k, s in SITE.items() if s >= 8})

J["pop"] = nimista(tyyli(POP) | LUOKAT["Finnish pop singers"] | LUOKAT["Finnish pop music groups"]
                   | {k for k, c in KATG.items() if c.get("Pop")} | {k for k, d in KUV.items() if re.search(r"\bpop", d)}) \
    | {x for x in map(mb_avain, MBT["pop"]) if x}

J["rock"] = {k for k in nimista(tyyli(ROCK | METALLI) | LUOKAT["Finnish rock music groups"]
                                | {k for k, c in KATG.items() if c.get("Rock") or c.get("Metalli")}
                                | {k for k, d in KUV.items() if re.search(r"rock|punk", d)}) if on_yhtye(k)} \
    | {x for x in map(mb_avain, MBT["rock"]) if x}

J["huumori"] = nimista({k for k, d in KUV.items() if re.search(r"huumori|parodi|koomik|comedian|comedy|humor|humpp", d)}
                       | {k for k, o in OM.items() if "Q245068" in o.get("P106", ())}) \
    | nimista(tyyli(alatyylit(["Q5151495", "Q1063451", "Q1361363"], TYYLIT))) \
    | {x for x in map(mb_avain, MBT["huumori"]) if x}

J["lasten"] = nimista(tyyli({"Q2389651"}) | LUOKAT["Finnish children's musicians"]
                      | {k for k, d in KUV.items() if re.search(r"lastenmusiik|lastenlaul|children.s (music|singer|entertain)", d)}
                      | {k for k, r in R.items() if "lasten" in r["t"]}) | {x for x in map(mb_avain, MBT["lasten"]) if x}

J["tanssi"] = tyylilista("tyylit-artistit-iskelma") | tyylilista("tyylit-artistit-tango") \
    | {x for x in map(mb_avain, MBT["tanssi"]) if x} \
    | nimista({k for k, d in KUV.items() if re.search(r"tanssiorkest|tanssiyhty|dance band|dansband|iskelmä|schlager|tango singer", d)})

# Lasten kokoelmalevyjen esittäjät (MusicBrainz).
def mb_haku(polku, **kw):
    try:
        return wd.hae("https://musicbrainz.org/ws/2/" + polku + "?" + urllib.parse.urlencode({**kw, "fmt": "json"}), odota=1.2)
    except SystemExit:
        print("MusicBrainz ohitettu:", polku, kw)
        return {}


ei_lasten = re.compile(r"joulu|hautausmaa|vitsi|rock|disco|limu|käsiin|tv-", re.I)
levyt = [g for g in mb_haku("release-group", query="releasegroup:(lastenlaulut OR lastenlauluja OR lasten)", limit=100).get("release-groups", [])
         if re.search(r"lasten", g["title"], re.I) and re.search(r"laulu|leikki|suosik|toive|sävel|hitti", g["title"], re.I)
         and not ei_lasten.search(g["title"])]
for g in levyt[:30]:
    for c in g.get("artist-credit", []):
        if c["name"] not in ("Various Artists", "[unknown]", "Piritta", "Reima", "Jussi"):
            J["lasten"].add(rivi(c["name"]))
    if any(c["name"] == "Various Artists" for c in g.get("artist-credit", [])):
        julk = mb_haku("release", **{"release-group": g["id"], "limit": 1}).get("releases", [])
        if julk:
            d = mb_haku("release/" + julk[0]["id"], inc="recordings+artist-credits")
            for m in d.get("media", []):
                for t in m.get("tracks", []):
                    for c in t.get("artist-credit", []):
                        n = c["artist"]["name"]
                        # vain suomalaisiksi jo tunnetut, ettei ulkomaisia tai säveltäjiä livahda
                        if nrm(n) in R or nrm(n) in ALIASNIMI:
                            J["lasten"].add(rivi(n))

# Julkaisuvuodet: iTunes (biisivuodet), Wikidatan teokset ja HittiSpotin katalogi.
for d in range(1960, 2030, 10):
    J["v%d" % d] = set()
for k in list(R):
    v = [x[0] for x in BV.get(k, {}).values()] + [y for y, _ in VUODET.get(k, ())] + [y for y in KATV.get(k, ()) if y]
    loppu = KUOLI.get(k)
    aikaisin = max([int(t[4:]) + 10 for t in R[k]["t"] if t.startswith("syn-")]
                   + [int(t[4:]) for t in R[k]["t"] if t.startswith("per-")] + [0])
    for y in v:
        d = y // 10 * 10
        if "v%d" % d in J and d >= aikaisin and not (loppu and d > loppu):
            J["v%d" % d].add(k)
    for t in R[k]["t"]:  # yhtyeen perustamisvuosikymmen
        if t.startswith("per-") and "v" + t[4:] in J:
            J["v" + t[4:]].add(k)

# Englanniksi: teoksen kieli Wikidatassa tai vähintään kolme selvästi englanninnimistä biisiä
# (sama nimeen perustuva tunnistus kuin perinne.py:ssä).
puu = ast.parse((HAK / "kerays" / "perinne.py").read_text())
osat = [n for n in puu.body if (isinstance(n, ast.FunctionDef) and n.name in ("sanat", "kieli"))
        or (isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") in ("FI_SANA", "EN", "EN_VAHVA", "MOLEMMAT", "FI_PAATE", "RUOTSI", "en_laskuri"))
        or (isinstance(n, ast.For) and "en_laskuri" in ast.unparse(n))]
import collections
ns = {"re": re, "nrm": nrm, "collections": collections, "BM": lue("kerays/biisit-maailma.json"), "ulk": {}, "ulk_slug": {}}
exec(compile(ast.Module(body=osat, type_ignores=[]), "perinne", "exec"), ns)
J["englanti"] = set()
for k in R:
    c = Counter(ns["kieli"](b) for b in BV.get(k, {}))
    if (c["en"] >= 3 and c["en"] >= 0.25 * (c["en"] + c["fi"])) or any(l == "Q1860" for _, l in VUODET.get(k, ())):
        J["englanti"].add(k)
J["englanti"] |= nimista(LUOKAT["Finnish heavy metal singers"] & set(BV))


# Taiteilijanimi: näytettävässä nimessä ei ole mitään virallisen nimen osaa, tai se on Wikidatan salanimi.
def taiteilija(k):
    r = R[k]
    if on_yhtye(k) or not {"mies", "nainen"} & r["t"]:
        return False
    n = set(k.split())
    if any(nrm(p) == k for p in OM.get(k, {}).get("P742", ())):
        return True
    return any(len(nrm(a).split()) >= 2 and not n & set(nrm(a).split()) for a in r["a"])


J["taiteilija"] = {k for k in R if taiteilija(k)}
J["yksinimi"] = {k for k, r in R.items() if not on_yhtye(k) and {"mies", "nainen"} & r["t"] and len(r["n"].split()) == 1}
J["taiteilija"] |= {k for k in J["yksinimi"] if R[k]["s"] > 20}
J["sanoittaja"] = nimista(LUOKAT["Finnish lyricists"] | {k for k, o in OM.items() if "Q822146" in o.get("P106", ())}
                          | {k for k, d in KUV.items() if re.search(r"sanoittaja|lyricist", d)})

# Metallibändin laulaja: en.wikipedian luokka tai laulaja, joka on metalliyhtyeen jäsen.
bandit = {nrm(r["n"]) for r in TY["tyylit-artistit-metalli"] if "yhtye" in r["t"] and "Q33" in r["t"]}
bandiq = {e["q"] for e in S if nrm(e["n"]) in bandit}
J["metallilaulaja"] = nimista(LUOKAT["Finnish heavy metal singers"]
                              | {k for k, o in OM.items() if o.get("P463", set()) & bandiq and "Q177220" in o.get("P106", ())}
                              | {k for k, o in OM.items() if o.get("P136", set()) & METALLI and "Q177220" in o.get("P106", ())})
J["metallilaulaja"] = {k for k in J["metallilaulaja"] if not on_yhtye(k)}

# Sanoittajat myös Wikidatan teosten tekijätiedoista (P676).
for osa in paloina(QS, 800):
    for r in suomi.sparql("SELECT DISTINCT ?x WHERE { VALUES ?x { %s } ?w wdt:P676 ?x. }" % arvot(osa)):
        J["sanoittaja"] |= nimista({QNIMI[qid(r["x"])]})

for ryhma, (lauseke, nimet) in EHDOKKAAT.items():
    for nimi in nimet.split("|"):
        t = suomi.wp({"title": nimi.replace(" ", "_").replace("'", "’") if nimi.startswith("Turo") else nimi.replace(" ", "_"), "action": "raw"}, raw=True)
        m = re.match(r"#REDIRECT\s*\[\[([^\]#|]+)", t, re.I)
        if m:
            t = suomi.wp({"title": m.group(1).replace(" ", "_"), "action": "raw"}, raw=True)
        n = re.sub(r" \(.*\)$", "", nimi)
        k = nrm(n) if nrm(n) in R else ALIASNIMI.get(nrm(n))
        if k and re.search(r"Finn|Finland", t) and re.search(lauseke, t, 0 if ryhma not in ("huumori", "lasten", "sanoittaja") else re.I):
            J[ryhma].add(k)
        else:
            print("ei vahvistunut:", ryhma, nimi, bool(k), bool(t))

# ---------------------------------------------------------------- järjestys

# Käsin säädetty kärki: mitä suomalainen keksii ensin. Ei lisää ketään ryhmään.
YLEIS = """Cheek|JVG|Antti Tuisku|Eppu Normaali|Nightwish|Katri Helena|Haloo Helsinki!|Jari Sillanpää|Kirka|Lordi|Käärijä|Popeda|Juice Leskinen|
Vesa-Matti Loiri|Danny|Paula Koivuniemi|Kari Tapio|Apulanta|Jenni Vartiainen|Kaija Koo|Elastinen|PMMP|Sanni|Robin|Leevi and the Leavings|Dingo|HIM|
The Rasmus|Yö|J. Karjalainen|Hurriganes|Tapio Rautavaara|Olavi Virta|Irwin Goodman|Juha Tapio|Arttu Wiskari|Children of Bodom|Darude|Sunrise Avenue|
Behm|Chisu|Anna Puu|Tarja Turunen|Gettomasa|Hanoi Rocks|Michael Monroe|Ville Valo|Erika Vikman|Kikka|Frederik|Hector|Samuli Edelmann|Anssi Kela|
Maija Vilkkumaa|Apocalyptica|Stratovarius|Sonata Arctica|Alma|Bomfunk MC’s|Nylon Beat|Tiktak|Kolmas Nainen|CMX|Teflon Brothers|Petri Nygård|
Mikael Gabriel|Portion Boys|Eino Grön|Reijo Taipale|Marion|Tapani Kansa|Topi Sorsakoski|Pate Mustajärvi|Suvi Teräsniska|Anna Eriksson|Laura Voutilainen|
Korpiklaani|Leningrad Cowboys|Eläkeläiset|Sleepy Sleepers|Esa Pakarinen|Juha Vainio|Mirella|Isac Elliot|Ellinoora|Vesala|Paula Vesala|Olavi Uusivirta|
Pyhimys|Happoradio|Stig|Evelina|Saara Aalto|Meiju Suvas|Anna Abreu|Krista Siegfrids|KAJ|Matti ja Teppo|Yölintu|Agents|Rauli Badding Somerjoki|
Tuomari Nurmio|Ismo Alanko|Hassisen kone|Ultra Bra|Zen Café|Negative|Poets of the Fall|Amorphis|The 69 Eyes|Blind Channel|Marko Hietala|Alexi Laiho|
Kuumaa|Turmion Kätilöt|Stam1na|Kotiteollisuus|Mokoma|Viikate|Klamydia|Tehosekoitin|Neljä Ruusua|Miljoonasade|Egotrippi|Laura Närhi|Irina|Jippu"""
YLEIS = [nrm(x) for x in YLEIS.replace("\n", "").split("|")]

KARKI = {
    "lahti": "Cheek|Korpiklaani|Sleepy Sleepers|Nikke Ankara|Jimi Tenor|Freeman|Raappana|Brädi|Entwine|Jonne Järvelä",
    "jkl": "Laura Voutilainen|Miljoonasade|Lauri Haav|Matti Nykänen|Timo Rautiainen & Trio Niskalaukaus|Swallow the Sun",
    "kuopio": "Juice Leskinen|Jenni Vartiainen|Alma|Marko Hietala|Turmion Kätilöt|Reckless Love|Erja Lyytinen|Verjnuarmu",
    "pori": "Dingo|Yö|Danny|Samuli Edelmann|Erika Vikman|Eino Grön|Mamba|Olli Lindholm|Mira Luoti|Mari Rantasila|Tuure Boelius",
    "pohjanmaa": "Juha Tapio|Paula Koivuniemi|Lauri Tähkä|KAJ|Krista Siegfrids|Topi Sorsakoski|Irina|Vesku Jokinen|Sturm und Drang",
    "lappi": "Antti Tuisku|Lordi|Mr. Lordi|Absoluuttinen Nollapiste|Souvarit|Veeti Kallio|Beherit|Mona-Liisa Nousiainen",
    "savo": "Juice Leskinen|Jenni Vartiainen|Kari Tapio|Alma|Fredi|Marko Hietala|Kake Randelin|Mikko Kuustonen|Jaakko Teppo|Arja Saijonmaa|Sexmane",
    "karjala": "Nightwish|Katri Helena|Anna Puu|Tarja Turunen|Esa Pakarinen|Hanna Pakarinen|Neljä Ruusua|Hassisen kone|Pave Maijanen|Kotiteollisuus|Stam1na|Mokoma",
    "ruotsi": "KAJ|Krista Siegfrids|Ami Aspelund|Monica Aspelund|Linda Lampenius|Redrama|Marion|Kim Herold|Sturm und Drang",
    "maailmalla": "Nightwish|HIM|The Rasmus|Lordi|Darude|Children of Bodom|Sunrise Avenue|Apocalyptica|Hanoi Rocks|Bomfunk MC’s|Stratovarius|Käärijä|Sonata Arctica|Alma|Tarja Turunen|Jean Sibelius|Amorphis|Poets of the Fall|Blind Channel|Korpiklaani",
    "pop": "Antti Tuisku|Haloo Helsinki!|Jenni Vartiainen|Sanni|Robin|Behm|Kaija Koo|PMMP|Chisu|Anna Puu|Alma|Isac Elliot|Juha Tapio|Nylon Beat|Ellinoora|Mirella|Anna Abreu|Kirka|Tiktak",
    "rock": "Eppu Normaali|Apulanta|Popeda|Dingo|Hurriganes|Yö|HIM|The Rasmus|Nightwish|Leevi and the Leavings|Hanoi Rocks|Kolmas Nainen|CMX|Lordi|Haloo Helsinki!|Sunrise Avenue|Zen Café|Happoradio|Hassisen kone|Neljä Ruusua",
    "huumori": "Eläkeläiset|Sleepy Sleepers|Irwin Goodman|Petri Nygård|Leningrad Cowboys|Esa Pakarinen|KAJ|Vesa-Matti Loiri|Teemu Keisteri|M. A. Numminen|Juha Vainio|Jaakko Teppo|Simo Salminen",
    "lasten": "Fröbelin Palikat|Hevisaurus|Mimmit|Ella ja Aleksi|Robin|Pikku Kakkonen|Joel Hallikainen|Marjatta Pokela|Soili Perkiö",
    "tanssi": "Kari Tapio|Jari Sillanpää|Katri Helena|Paula Koivuniemi|Olavi Virta|Reijo Taipale|Eino Grön|Yölintu|Matti ja Teppo|Agents|Souvarit|Topi Sorsakoski|Suvi Teräsniska|Finlanders",
    "v1960": "Katri Helena|Danny|Kirka|Tapio Rautavaara|Olavi Virta|Irwin Goodman|Eino Grön|Reijo Taipale|Marion|Vesa-Matti Loiri|Fredi|Laila Kinnunen|Tapani Kansa|Juha Vainio|Esa Pakarinen",
    "v1970": "Hurriganes|Juice Leskinen|Kirka|Katri Helena|Danny|Irwin Goodman|Hector|Eppu Normaali|Vesa-Matti Loiri|Frederik|Tapani Kansa|Paula Koivuniemi|Rauli Badding Somerjoki|Popeda|Pelle Miljoona",
    "v1980": "Eppu Normaali|Dingo|Juice Leskinen|Popeda|Yö|Hanoi Rocks|J. Karjalainen|Kirka|Leevi and the Leavings|Kikka|Sielun Veljet|Paula Koivuniemi|Kolmas Nainen|Mamba|Hassisen kone",
    "v1990": "Apulanta|Kikka|J. Karjalainen|Leevi and the Leavings|Jari Sillanpää|Tiktak|Nylon Beat|Bomfunk MC’s|Nightwish|HIM|CMX|Aikakone|Movetron|Ultra Bra|Anna Eriksson",
    "v2000": "PMMP|Cheek|Nightwish|HIM|The Rasmus|Lordi|Apulanta|Anna Abreu|Maija Vilkkumaa|Antti Tuisku|Darude|Children of Bodom|Sunrise Avenue|Elastinen|Kaija Koo",
    "v2010": "Cheek|JVG|Antti Tuisku|Robin|Haloo Helsinki!|Jenni Vartiainen|Sanni|Elastinen|Isac Elliot|Chisu|Anna Puu|Arttu Wiskari|Teflon Brothers|Lauri Tähkä|Mikael Gabriel",
    "v2020": "Käärijä|Behm|Antti Tuisku|Erika Vikman|Gettomasa|Mirella|Kuumaa|Portion Boys|JVG|Arttu Wiskari|BEHM|Sexmane|Blind Channel|Isac Elliot|Haloo Helsinki!",
    "englanti": "HIM|The Rasmus|Nightwish|Lordi|Sunrise Avenue|Alma|Darude|Children of Bodom|Hanoi Rocks|Bomfunk MC’s|Apocalyptica|Stratovarius|Sonata Arctica|Poets of the Fall|Isac Elliot|Blind Channel",
    "taiteilija": "Cheek|Kirka|Danny|Irwin Goodman|Käärijä|Behm|Robin|Elastinen|Frederik|Gettomasa|Kikka|Sanni|Chisu|Anna Puu|Hector|Stig|Pyhimys|Darude",
    "yksinimi": "Cheek|Kirka|Danny|Behm|Sanni|Robin|Chisu|Käärijä|Elastinen|Frederik|Kikka|Hector|Gettomasa|Alma|Ellinoora|Mirella|Stig|Darude",
    "sanoittaja": "Juice Leskinen|Vexi Salmi|Juha Vainio|Reino Helismaa|Hector|Gösta Sundqvist|J. Karjalainen|Sinikka Svärd|Tuomas Holopainen|Heikki Salo|Aki Sirkesalo|A. W. Yrjänä|Pauli Hanhiniemi",
    "metallilaulaja": "Mr. Lordi|Tarja Turunen|Ville Valo|Alexi Laiho|Marko Hietala|Tony Kakko|Timo Kotipelto|Floor Jansen|Timo Rautiainen|Jouni Hynynen|Joel Hokka|Ari Koivunen",
}
ALIAKSET = {
    "leevi and the leavings": ["Leevi & the Leavings"], "him": ["H.I.M."], "mr lordi": ["Tomi Putaansuu"],
    "bomfunk mc s": ["Bomfunk MCs", "Bomfunk"], "rauli badding somerjoki": ["Badding", "Rauli Somerjoki"],
    "vesa matti loiri": ["Vesku Loiri", "Loiri"], "j karjalainen": ["Jukka Karjalainen", "J Karjalainen"],
    "haloo helsinki": ["Haloo Helsinki"], "absoluuttinen nollapiste": ["Nollapiste"], "behm": ["Rita Behm"],
    "timo rautiainen trio niskalaukaus": ["Trio Niskalaukaus"], "children of bodom": ["Bodom"],
}
POIS = {"sotilasmusiikkikoulu", "teatteri vanha juko", "pikku kakkonen", "various artists", "unknown"}
# Ryhmässä selvästi väärät (tarkistettu käsin).
EI = {"maailmalla": {"Matti Nykänen", "Tove Jansson"}, "huumori": {"Finntroll", "Kari Tapio"},
      "metallilaulaja": {"Emppu Vuorinen", "Tuomas Holopainen", "Leena Peisa", "Costello Hautamäki", "Mikko Lindström"}}


def viimeistele(ryhma, joukko):
    karki = [nrm(x) for x in KARKI.get(ryhma, "").split("|") if x]
    ei = {nrm(x) for x in EI.get(ryhma, ())}

    def avain(k):
        r = R[k]
        return (karki.index(k) if k in karki else len(karki),
                YLEIS.index(k) if k in YLEIS else len(YLEIS), -r["s"], k)

    out = []
    for i, k in enumerate(sorted((k for k in joukko if k not in POIS and k not in ei), key=avain)):
        r = R[k]
        a = set(r["a"]) | set(ALIAKSET.get(k, ()))
        if r["n"].startswith("The "):
            a.add(r["n"][4:])
        out.append({"n": r["n"], "a": sorted(x for x in a if nrm(x) and x != r["n"]),
                    "s": round(3000 / (i + 3), 4), "t": sorted(r["t"] & {"yhtye", "mies", "nainen"})})
    return out


KYS = [
    ("lahti", "lahtelainen", "Nimeä artisti tai yhtye Lahdesta tai Päijät-Hämeestä"),
    ("jkl", "jyvaskyla", "Nimeä jyväskyläläinen artisti tai yhtye"),
    ("kuopio", "kuopio", "Nimeä kuopiolainen artisti tai yhtye"),
    ("pori", "pori", "Nimeä porilainen artisti tai yhtye"),
    ("pohjanmaa", "pohjanmaa", "Nimeä artisti tai yhtye Pohjanmaalta"),
    ("lappi", "lappi", "Nimeä artisti tai yhtye Lapista"),
    ("savo", "savo", "Nimeä savolainen artisti tai yhtye"),
    ("karjala", "karjala", "Nimeä artisti tai yhtye Karjalasta"),
    ("ruotsi", "suomenruotsalainen", "Nimeä suomenruotsalainen artisti tai yhtye"),
    ("maailmalla", "maailmalla", "Nimeä ulkomailla menestynyt suomalainen artisti tai yhtye"),
    ("pop", "pop", "Nimeä suomalainen popartisti tai -yhtye"),
    ("rock", "rockyhtye", "Nimeä suomalainen rockyhtye"),
    ("huumori", "huumori", "Nimeä suomalainen huumori- tai parodia-artisti"),
    ("lasten", "lasten", "Nimeä suomalainen lastenmusiikin esittäjä"),
    ("tanssi", "tanssi", "Nimeä suomalainen tanssilavojen artisti tai tanssiorkesteri"),
    *[("v%d" % d, "%d" % d, "Nimeä suomalainen artisti tai yhtye, joka julkaisi musiikkia %d-luvulla" % d)
      for d in range(1960, 2030, 10)],
    ("englanti", "englanniksi", "Nimeä suomalainen artisti tai yhtye, joka laulaa englanniksi"),
    ("taiteilija", "taiteilijanimi", "Nimeä suomalainen artisti, joka esiintyy taiteilijanimellä"),
    ("yksinimi", "yksinimi", "Nimeä suomalainen artisti, joka tunnetaan yhdellä nimellä"),
    ("sanoittaja", "sanoittaja", "Nimeä suomalainen sanoittaja"),
    ("metallilaulaja", "metallilaulaja", "Nimeä suomalaisen metallibändin laulaja"),
]

listat, kys = {}, []
for ryhma, tunnus, teksti in KYS:
    rivit = viimeistele(ryhma, J[ryhma])
    if len(rivit) < 30:
        print("liian vähän:", ryhma, len(rivit), [r["n"] for r in rivit])
        continue
    listat["suomart-" + tunnus] = rivit
    q = {"id": "suomart-" + tunnus, "k": teksti, "l": "suomart-" + tunnus, "p": "suomi"}
    if ryhma != "yksinimi":
        q["vajaa"] = True
    kys.append(q)

ULOS.write_text(json.dumps({
    "aihe": "suomart",
    "lahteet": ["data/kerays/suomi.json ja tyylit-artistit.json (Wikidata)", "Wikidata SPARQL: kieli, tyyli, ammatti, jäsenyys, julkaisut",
                "MusicBrainz: alue ja tagit", "en.wikipedia: luokat", "data/biisivuodet.json (iTunes)", "katalogi.json"],
    "listat": listat, "kysymykset": kys}, ensure_ascii=False, separators=(",", ":")))
print(len(kys), "kysymystä ->", ULOS)
for q in kys:
    l = listat[q["l"]]
    print(q["id"], len(l), "|", ", ".join(r["n"] for r in l[:30]))
