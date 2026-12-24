"""Levyjahdin korjaukset, v5: suomalaisten artistien ja yhtyeiden kattavuus.

    python3 scripts/harvinainen/kerays/v5-suomiartistit.py mb|jasenet|deezer|kokoa

mb       MusicBrainz-artistit alueelta Finland (1 pyyntö/s) -> valimuisti/v5/mb/
jasenet  MusicBrainz artist-rels suomalaisille yhtyeille
deezer   Deezer-artistihaku nimellä (fanit, levyt; enintään 8 pyyntöä/s)
kokoa    kirjoittaa data/korjaukset/v5-suomiartistit.json
"""
import bisect, collections, functools, json, re, sys, threading, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HAK = Path(__file__).resolve().parents[1]
SUOMI = "6a264f94-6ff1-30b1-9a81-41f7bfabd616"
V5 = HAK / "valimuisti" / "v5"
sys.path.insert(0, str(HAK))
from nimet import nrm  # noqa: E402

PELI = HAK / "valimuisti" / "peli2"      # kopio ennen tätä korjausta: uudesta rakennuksesta omat lisäykset näyttäisivät jo olevan listalla
UA = {"User-Agent": "music-quiz-data/1.0"}


def hae(url, tauko, yrita=90):
    for i in range(yrita):
        t = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                d = json.load(r)
            time.sleep(max(0, tauko - (time.time() - t)))
            return d
        except Exception as e:  # noqa: BLE001
            if i % 15 == 14 or "503" not in str(e):
                print("virhe", i, e, url[:120], flush=True)
            time.sleep(1.2)
    return None


def mb():
    """Selaus alueen mukaan (kevyempi palvelimelle kuin haku, joka antoi 503).
    Vastaus kestää 2-3 s: kuusi säiettä, mutta yhteensä enintään 1 pyyntö/s."""
    (V5 / "mb").mkdir(parents=True, exist_ok=True)
    lukko, seur = threading.Lock(), [0.0]

    def sivu(o):
        f = V5 / "mb" / f"alue-{o}.json"
        u = "https://musicbrainz.org/ws/2/artist?" + urllib.parse.urlencode({"area": SUOMI, "limit": 100, "offset": o, "inc": "tags", "fmt": "json"})
        for _ in range(60):
            if f.exists():
                return
            with lukko:
                t = max(time.time(), seur[0])
                seur[0] = t + 1.05
            time.sleep(max(0, t - time.time()))
            try:
                with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40) as r:
                    d = r.read()
                json.loads(d)
                f.write_bytes(d)
            except Exception:  # noqa: BLE001  (503: palvelin ruuhkainen)
                time.sleep(2)

    with ThreadPoolExecutor(6) as ex:
        list(ex.map(sivu, [o for a in (0, 200, 100, 300) for o in range(a, 26300, 400)]))
    print("valmis", flush=True)


def sparql(k):
    return [{a: b["value"].rsplit("/entity/", 1)[-1] for a, b in r.items()} for r in hae(
        "https://query.wikidata.org/sparql?" + urllib.parse.urlencode({"query": k, "format": "json"}), 1.5, 4)["results"]["bindings"]]


def wikidata():
    """Suomalaiset muusikot (P27) ja yhtyeet (P495/P17) sekä jäsenyydet ja soittimet."""
    NIMI = 'OPTIONAL{?b rdfs:label ?fi FILTER(lang(?fi)="fi")} OPTIONAL{?b rdfs:label ?en FILTER(lang(?en)="en")} OPTIONAL{?b rdfs:label ?mul FILTER(lang(?mul)="mul")}'
    AMM = ("Q177220 Q639669 Q488205 Q753110 Q855091 Q386854 Q2252262 Q130857 Q36834 Q486748 Q584301 Q9648008 Q183945 Q806349 "
           "Q765778 Q158852 Q1259917 Q12800682 Q15981151 Q822146 Q2643890 Q1327329 Q12377274 Q806349 Q4351403 Q10816969 Q55960555").split()
    ulos = {}
    for a in dict.fromkeys(AMM):
        r = sparql("SELECT ?b ?fi ?en ?mul ?s ?g ?d ?k ?dz WHERE { ?b wdt:P106 wd:%s; wdt:P27 wd:Q33; wikibase:sitelinks ?s. %s OPTIONAL{?b wdt:P21 ?g} OPTIONAL{?b wdt:P569 ?d} OPTIONAL{?b wdt:P570 ?k} OPTIONAL{?b wdt:P2722 ?dz} }" % (a, NIMI))
        for x in r:
            ulos.setdefault(x["b"], {**x, "amm": []})["amm"].append(a)
        print(a, len(r), len(ulos), flush=True)
    (V5 / "wd-henkilot.json").write_text(json.dumps(ulos, ensure_ascii=False))
    yht = {}
    for y in ("Q215380", "Q2088357", "Q5741069", "Q9212979", "Q216337", "Q281643", "Q641066", "Q109940", "Q1400264", "Q56816954"):
        for ma in ("P495", "P17", "P740/wdt:P17"):
            r = sparql("SELECT ?b ?fi ?en ?mul ?s ?alk ?lop ?dz WHERE { ?b wdt:P31 wd:%s; wdt:%s wd:Q33; wikibase:sitelinks ?s. %s OPTIONAL{?b wdt:P571 ?alk} OPTIONAL{?b wdt:P576 ?lop} OPTIONAL{?b wdt:P2722 ?dz} }" % (y, ma, NIMI))
            for x in r:
                yht.setdefault(x["b"], x)
            print(y, ma, len(r), len(yht), flush=True)
    (V5 / "wd-yhtyeet.json").write_text(json.dumps(yht, ensure_ascii=False))
    jas, ids = [], sorted(yht)
    for i in range(0, len(ids), 200):
        v = " ".join("wd:" + q for q in ids[i:i + 200])
        jas += sparql("SELECT ?y ?b ?fi ?en ?mul ?g ?i ?r ?d ?k WHERE { VALUES ?y {%s} {?y wdt:P527 ?b} UNION {?b wdt:P463 ?y} ?b wdt:P31 wd:Q5. %s OPTIONAL{?b wdt:P21 ?g} OPTIONAL{?b wdt:P1303 ?i} OPTIONAL{?b wdt:P106 ?r} OPTIONAL{?b wdt:P569 ?d} OPTIONAL{?b wdt:P570 ?k} }" % (v, NIMI))
    (V5 / "wd-jasenet.json").write_text(json.dumps(jas, ensure_ascii=False))
    print("jäsenrivejä", len(jas), flush=True)


@functools.lru_cache(None)
def lista(lid):
    """Pelin lista suosiojärjestyksessä: [{n, p, t, a}]"""
    fs = sorted((PELI / lid).glob("*.json")) if (PELI / lid).is_dir() else [PELI / f"{lid}.json"]
    d = {}
    for f in fs:
        for a, i, n, p, t in json.loads(f.read_text()):
            d.setdefault(i, {"n": n, "p": p, "t": set(t.split()), "a": set()})["a"].add(a)
    return sorted(d.values(), key=lambda r: -r["p"])


av = lambda n: re.sub(r"^the ", "", nrm(n))


def mb_kaikki():
    ulos = {}
    for f in sorted((V5 / "mb").glob("*.json")):
        try:
            for a in json.loads(f.read_text())["artists"]:
                ulos[a["id"]] = a
        except ValueError:      # kesken oleva tiedosto
            pass
    return ulos


def julkaisut():
    """Yhtyeet, joita Deezer ei tunne: onko MusicBrainzissa julkaisuja (20 artistia/haku, 1 pyyntö/s)."""
    tied = V5 / "julkaisut.json"
    val = json.loads(tied.read_text()) if tied.exists() else {}
    dz = json.loads((V5 / "deezer.json").read_text())
    tutut = {a for l in ("suomalaiset", "suomi-artistit") for r in lista(l) for a in [av(r["n"]), *r["a"]]}
    jono = [i for i, a in sorted(mb_kaikki().items(), key=lambda x: x[1].get("type") != "Group")
            if a.get("type") in ("Group", "Person") and i not in val and av(a["name"]) not in tutut and not dz.get(a["name"])
            and not RISKI.search(a["name"]) and (a["type"] == "Group" or a.get("tags") or a.get("begin-area"))]
    print("haettavia", len(jono), flush=True)
    era = [jono[i:i + 20] for i in range(0, len(jono), 20)]
    lukko, seur = threading.Lock(), [0.0]

    def yksi(ids):
        u = "https://musicbrainz.org/ws/2/release-group?" + urllib.parse.urlencode({"query": "arid:(" + " OR ".join(ids) + ")", "limit": 100, "fmt": "json"})
        for _ in range(40):
            with lukko:
                t = max(time.time(), seur[0]); seur[0] = t + 1.05
            time.sleep(max(0, t - time.time()))
            try:
                with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40) as r:
                    d = json.load(r)
            except Exception:  # noqa: BLE001
                time.sleep(2)
                continue
            c = collections.Counter(x["artist"]["id"] for g in d["release-groups"] for x in g.get("artist-credit", []) if "artist" in x)
            taysi = d["count"] > 100
            for i in ids:
                if c[i] or not taysi:
                    val[i] = c[i]
            tied.write_text(json.dumps(val))
            return

    with ThreadPoolExecutor(5) as ex:
        list(ex.map(yksi, era))
    print("valmis", len(val), sum(v > 0 for v in val.values()), flush=True)


def samankaltaiset():
    """Deezerin samankaltaiset artistit 420 tunnetulle suomalaiselle: listalta puuttuvat, joihin moni viittaa."""
    SU = lista("suomalaiset")
    tutut = {a for l in ("suomalaiset", "suomi-artistit") for r in lista(l) for a in [av(r["n"]), *r["a"]]}
    lukko, seur, tul = threading.Lock(), [0.0], {}

    def get(polku, **k):
        for _ in range(4):
            with lukko:
                t = max(time.time(), seur[0]); seur[0] = t + 1 / 7.9
            time.sleep(max(0, t - time.time()))
            try:
                u = "https://api.deezer.com/" + polku + "?" + urllib.parse.urlencode(k)
                with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30) as r:
                    d = json.load(r)
                if "data" in d:
                    return d["data"]
            except Exception:  # noqa: BLE001
                pass
            time.sleep(2)
        return []

    def yksi(n):
        o = [x for x in get("search/artist", q=n, limit=5) if av(x["name"]) == av(n)]
        if o:
            tul[n] = [[x["id"], x["name"], x["nb_fan"], x["nb_album"]] for x in get(f"artist/{max(o, key=lambda x: x['nb_fan'])['id']}/related", limit=40)]

    with ThreadPoolExecutor(8) as ex:
        list(ex.map(yksi, [r["n"] for r in SU[:420]]))
    (V5 / "samankaltaiset.json").write_text(json.dumps(tul, ensure_ascii=False))
    c, tieto = collections.Counter(), {}
    kaikki = collections.Counter()
    for n, x in tul.items():
        for i, m, f, a in x:
            kaikki[m] += 1
            if av(m) not in tutut:
                c[m] += 1; tieto[m] = (f, a)
    print(len(tul), "|".join(f"{m} {k} {tieto[m][0]}" for m, k in c.most_common(420)))


def nimi_wd(x):
    return x.get("fi") or x.get("mul") or x.get("en")


def deezer():
    """Puuttuvien nimien haku Deezeristä, enintään 8 pyyntöä/s; ajetaan rinnan mb-haun kanssa."""
    tied = V5 / "deezer.json"
    val = json.loads(tied.read_text()) if tied.exists() else {}
    tutut = {a for l in ("suomalaiset", "suomi-artistit") for r in lista(l) for a in [av(r["n"]), *r["a"]]}
    lukko, seur = threading.Lock(), [0.0]

    def yksi(n):
        for _ in range(8):
            with lukko:
                t = max(time.time(), seur[0]); seur[0] = t + 1 / 7.9
            time.sleep(max(0, t - time.time()))
            try:
                u = "https://api.deezer.com/search/artist?" + urllib.parse.urlencode({"q": n, "limit": 10})
                with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30) as r:
                    d = json.load(r)
                if "data" in d:
                    val[n] = [[x["id"], x["name"], x["nb_fan"], x["nb_album"]] for x in d["data"] if av(x["name"]) == av(n)]
                    return
            except Exception:  # noqa: BLE001
                pass
            time.sleep(2)

    tyhjia = 0
    while tyhjia < 40:
        nimet = {}
        tieto = lambda a: sum(bool(x) for x in (a.get("tags"), a.get("begin-area"), a.get("disambiguation"), (a.get("life-span") or {}).get("begin")))
        for a in sorted(mb_kaikki().values(), key=lambda a: (a.get("type") != "Group", -tieto(a))):
            if a.get("type") in ("Group", "Person") and not RISKI.search(a["name"]) and not EI_MUUSIKKO.search(a.get("disambiguation") or ""):
                nimet[a["name"]] = 1
        for f in ("wd-yhtyeet.json", "wd-henkilot.json"):
            if (V5 / f).exists():
                for x in json.loads((V5 / f).read_text()).values():
                    if nimi_wd(x):
                        nimet[nimi_wd(x)] = 1
        jono = [n for n in nimet if n not in val and av(n) and av(n) not in tutut][:300]
        if not jono:
            tyhjia += 1
            time.sleep(10)
            continue
        tyhjia = 0
        with ThreadPoolExecutor(8) as ex:
            list(ex.map(yksi, jono))
        tied.write_text(json.dumps(val, ensure_ascii=False))
        print(time.strftime("%H:%M:%S"), len(val), "jonossa", len([n for n in nimet if n not in val and av(n) not in tutut]), flush=True)


# ------------------------------------------------------------------ kokoaminen
ULOS = HAK / "data" / "korjaukset" / "v5-suomiartistit.json"
JARJ = Path(__file__).with_name("v5-jarjestys.txt")
YHT, SOL = {"yhtye"}, {"mies", "nainen", "henkilo"}
METALLI = re.compile(r"\bmetal\b|metalcore|deathcore|grindcore", re.I)
JA = re.compile(r"(^| )(ja|and|&|'n'|n'|’n’|n’|und|och|\+)( |$)", re.I)
RISKI = re.compile(r"kuoro|choir|koor\b|koulu|seurakun|orkesteri|orchestra|soittokunta|ensemble|quartet|kvartetti|kvintetti|filharmo|sinfoni|symphon|"
                   r"unknown|tuntematon|various|\bfeat\b|\bfeat\.|tribute|karaoke|podcast|lukija|näyttämö|teatter|theatre|oyj?$|records|recordings|studio musicians|"
                   r"opiskelija|laulajat$|orkesterit|chamber|kamari|barokki|baroque|sekakuoro|kappeli|oppilaat|finalisti|students|cast\b", re.I)


RUMA = re.compile(r"fuck|\bcum|cunt|porn|sodom|\brape|nazi|hitler|vittu|kyrpä|pillu|huora|\bn[ei]kru", re.I)


def muista(tiedosto, alku, loppu):
    """Lainaa sanastot ja kieli() toisesta keruuskriptistä ajamatta sen hakuja."""
    t = Path(__file__).with_name(tiedosto).read_text()
    return t[t.index(alku):t.index(loppu)]


def syntyma(d):
    """(vuosi, tarkka 'YYYY-MM-DD' tai None). Wikidatan 1.1. on usein pelkkä vuosi."""
    d = (d or "")[:10]
    if not re.match(r"\d{4}", d):
        return None, None
    return int(d[:4]), d if len(d) == 10 and not d.endswith("01-01") else None


def ika_tagit(synt, elossa):
    v, tark = syntyma(synt)
    if not v or not elossa:
        return set()
    if v >= 1997 or tark and tark > "1996-12-24":
        return {"alle30", "elossa"} if v < 2020 else set()
    if 1936 <= v <= 1955 or tark and "1936" < tark < "1956-12-24":
        return {"yli70", "elossa"} | ({"yli80"} if v <= 1945 or tark and tark < "1946-12-24" else set())
    return set()


def aineisto():
    """Yhdistää MusicBrainzin, Wikidatan ja Deezerin: av(nimi) -> tietue."""
    dz = json.loads((V5 / "deezer.json").read_text())
    dz = {av(k): v for k, v in dz.items() if v}
    A = {}
    amm = {"Q2252262": "rappari", "Q130857": "dj", "Q386854": "rumpali", "Q855091": "kitaristi", "Q488205": "lauluntekija", "Q177220": "laulaja", "Q12377274": "laulaja"}
    soi = {"Q128309": "rumpali", "Q6607": "kitaristi", "Q46185": "basisti", "Q17172850": "laulaja"}

    def uusi(n):
        return A.setdefault(av(n), {"n": n, "a": set(), "tyyppi": None, "roolit": set(), "tagit": set(), "lah": set(), "synt": None, "kuollut": False,
                                    "per": None, "lop": False, "koti": None, "dis": "", "wd": 0, "maar": 0})

    for a in mb_kaikki().values():
        n = re.sub(r"\s*\((yhtye|band|muusikko|laulaja|artisti)\)$", "", a["name"].strip())
        if not av(n) or a.get("type") not in ("Group", "Person") or re.search(r"[^\x00-\u024f’‘“”–…•★†]", n):
            continue
        r = uusi(n)
        r["maar"] += 1
        if r["maar"] > 1:      # samannimisiä: tiedot ensimmäiseltä, ei yhdistellä
            r["sama"] = True
            continue
        r["lah"].add("mb")
        ls = a.get("life-span") or {}
        r["dis"] = a.get("disambiguation") or ""
        r["tagit"] = {t["name"].lower() for t in a.get("tags", []) if t.get("count", 0) >= 0}
        r["koti"] = (a.get("begin-area") or {}).get("name")
        if a["type"] == "Group":
            r["tyyppi"], r["per"], r["lop"] = "yhtye", (ls.get("begin") or "")[:4] or None, bool(ls.get("ended"))
        else:
            r["tyyppi"] = {"male": "mies", "female": "nainen"}.get((a.get("gender") or "").lower(), "henkilo")
            r["synt"], r["kuollut"] = ls.get("begin"), bool(ls.get("ended") or ls.get("end"))
    G = {"Q6581097": "mies", "Q6581072": "nainen"}
    for x in json.loads((V5 / "wd-henkilot.json").read_text()).values():
        n = nimi_wd(x)
        if n and av(n) and not re.search(r"[^\x00-\u024f’]", n):
            r = uusi(n)
            if r["tyyppi"] == "yhtye":
                continue
            r["lah"].add("wd"); r["wd"] = max(r["wd"], int(x["s"]))
            r["tyyppi"] = G.get(x.get("g")) or r["tyyppi"] or "henkilo"
            r["synt"] = x.get("d") if (x.get("d") or "")[:4].isdigit() else r["synt"]
            r["kuollut"] |= "k" in x
            r["roolit"] |= {amm[q] for q in x["amm"] if q in amm}
    for x in json.loads((V5 / "wd-yhtyeet.json").read_text()).values():
        n = nimi_wd(x)
        if n and av(n) and not re.search(r"[^\x00-\u024f’]", n):
            r = uusi(n)
            if r["tyyppi"] in SOL:
                continue
            r["lah"].add("wd"); r["wd"] = max(r["wd"], int(x["s"])); r["tyyppi"] = "yhtye"
            r["per"] = r["per"] or ((x.get("alk") or "")[:4] if (x.get("alk") or "")[:4].isdigit() else None)
            r["lop"] |= "lop" in x
    jas = {}
    for x in json.loads((V5 / "wd-jasenet.json").read_text()):
        n = nimi_wd(x)
        if n and av(n) and re.search(r"[A-Za-zÅÄÖåäö]", n):
            j = jas.setdefault(av(n), {"n": n, "g": G.get(x.get("g")), "roolit": set(), "y": set()})
            j["roolit"] |= {soi.get(x.get("i")), amm.get(x.get("r"))} - {None}
            if x.get("i") == "Q17172850": j["ääni"] = True
            elif x.get("i"): j["soitin"] = True
            j["y"].add(x["y"])
    for k, j in jas.items():
        if k in A and A[k]["tyyppi"] in SOL:
            A[k]["roolit"] |= j["roolit"] - {"laulaja"}
    jul = json.loads((V5 / "julkaisut.json").read_text()) if (V5 / "julkaisut.json").exists() else {}
    for i, a in mb_kaikki().items():
        if jul.get(i) and av(a["name"]) in A:
            A[av(a["name"])]["mbjulk"] = jul[i]
    for k, r in A.items():
        o = dz.get(k) or []
        paras = max(o, key=lambda x: x[2], default=None)
        r["fanit"], r["levyt"] = (paras[2], max(x[3] for x in o)) if paras else (0, 0)
        r["levyt"] = max(r["levyt"], r.get("mbjulk", 0))
        d = r["dis"].lower() + " ; " + " ; ".join(r["tagit"])
        if r["tyyppi"] in SOL:
            for rooli, kuvio in (("rappari", r"\brapper\b|\brap artist|\bmc\b|räppäri"), ("dj", r"\bdj\b|\bdisc jockey"), ("rumpali", r"\bdrummer\b|rumpali"),
                                 ("kitaristi", r"\bguitarist\b|\bguitar player|kitaristi"), ("lauluntekija", r"singer[/ -]*songwriter|laulaja-lauluntekijä")):
                if re.search(kuvio, d) or rooli == "dj" and re.match(r"dj\b", r["n"], re.I):
                    r["roolit"].add(rooli)
    return A, jas


def sijoittaja():
    """Sija listalla 'suomalaiset' -> vastaava indeksi toisella listalla (yhteisten nimien mediaani)."""
    perus = {av(r["n"]): i for i, r in enumerate(lista("suomalaiset"))}
    muisti = {}

    def f(lid, sija):
        R = lista(lid)
        if lid == "suomalaiset":
            return min(sija, len(R) - 1)
        if lid not in muisti:
            muisti[lid] = sorted((perus[av(r["n"])], i) for i, r in enumerate(R) if av(r["n"]) in perus)
        M = muisti[lid]
        if len(M) < 12:
            return min(len(R) - 1, sija)
        c = min(bisect.bisect(M, (sija, 0)), len(M) - 1)
        ikk = sorted(i for _, i in M[max(0, c - 7):c + 8])
        return ikk[len(ikk) // 2]
    return f


def kokoa():
    import artistinimet as AN
    ns = {"norm": lambda s: re.sub(r"[^a-z0-9åäö]", "", re.sub(r"^the\s+", "", s.lower().replace("’", "'").replace("&", " ja "))), "re": re}
    exec(muista("yhtyeet.py", "EN = set(", "for b in B:\n    n = b[\"n\"]\n    w = n.split()"), ns)
    A, jas = aineisto()
    SU = lista("suomalaiset")
    # suomalaiset etunimet ja tunnettujen osanimet (uusi nimi ei saa viedä "Abreu"-vastausta)
    etu = collections.Counter(r["n"].split()[0].lower() for r in lista("suomi-artistit") if r["t"] & {"mies", "nainen"} and len(r["n"].split()) > 1)
    etunimet = ns["ETU"] | {e for e, c in etu.items() if c >= 4 and len(e) > 2}
    osat = {w for r in SU[:3500] for w in av(r["n"]).split()} | {w for r in lista("artnimi-artistit")[:3000] for w in av(r["n"]).split()} | {e for e, c in etu.items() if c >= 3}
    kaup = collections.defaultdict(collections.Counter)
    for r in lista("suomi-artistit"):
        for k in [t for t in r["t"] if t.startswith("k-")]:
            kaup[k].update(t for t in r["t"] if t.startswith("r-"))
    slug = lambda s: re.sub(r"[^a-z]+", "-", nrm(s))
    kasin, ohita = {}, set()
    for rivi in (JARJ.read_text().split("\n") if JARJ.exists() else []):
        rivi = rivi.split("#")[0].strip()
        if rivi.startswith("-"):
            ohita.add(av(rivi[1:]))
        elif "@" in rivi:
            nimi, sija = rivi.rsplit("@", 1)
            n, *al = [x.strip() for x in nimi.split("|")]
            tag = sija.split()
            kasin[av(n)] = (n, al, int(tag[0]), set(tag[1:]))
    sija_f = sijoittaja()
    LIS = collections.defaultdict(list)
    ALKU = {}

    def onko(l):
        if l not in ALKU:
            o, m = {}, {}
            for r in lista(l):
                o.setdefault(av(r["n"]), r)
                for a in r["a"]:
                    m.setdefault(a, r)
            ALKU[l] = (o, m)
        return ALKU[l]

    def lisaa(l, n, sija, tagit, al=()):
        o, m = onko(l)
        k = av(n)
        t = sorted(set(tagit))
        if k in o:
            on = o[k]["t"]
            uudet = sorted(x for x in set(t) - on if not (x[:4] in ("per-", "syn-") and any(y[:4] == x[:4] for y in on)
                           or x[:2] in ("k-", "r-") and any(y[:2] == x[:2] for y in on) or x == "lopettanut" and "vanha" in on
                           or x in ("nimi-fi", "nimi-en") or x in TYYPIT and on & TYYPIT or x == "suomi" and "ulk" in on))
            oma = l in TAYDENNA or k in kasin and l == "artnimi-artistit"
            if (uudet and oma and "ulk" not in on) or al:
                LIS[l].append({"n": o[k]["n"], **({"t": uudet} if uudet and oma else {}), **({"a": list(al)} if al else {})})
            return
        if k in m:
            return
        i = sija_f(l, sija)
        if l == "ihmiset-idat" and sija >= 400:
            i = max(i, 2500)    # listan suomalaiset nuoret ovat kärkeä, tuntematon ei
        x = {"n": n, "sijalle": i}
        if al:
            x["a"] = list(al)
        if t:
            x["t"] = t
        LIS[l].append(x)

    ulk = {}
    for r in lista("artnimi-artistit"):
        if "suomi" not in r["t"]:
            for a in {av(r["n"]), *r["a"]}:
                ulk[a] = max(ulk.get(a, 0), r["p"])
    su_sija = {id(q): i for i, q in enumerate(SU)}
    o_su, m_su = onko("suomalaiset")
    tilasto, epa = collections.Counter(), []
    TY = {"yhtye", "mies", "nainen", "henkilo"}
    SA = {av(r["n"]): r for r in lista("suomi-artistit")}
    for q in [*SU, *lista("suomi-artistit")]:
        t = q["t"] & TY
        if t and av(q["n"]) not in A:
            A[av(q["n"])] = {"n": q["n"], "a": set(), "tyyppi": min(t, key=["yhtye", "nainen", "mies", "henkilo"].index), "roolit": set(), "tagit": set(), "lah": {"peli"},
                             "synt": None, "kuollut": False, "per": None, "lop": False, "koti": None, "dis": "", "wd": 0, "maar": 1, "fanit": 0, "levyt": 1, "pelista": True}
    for k, (n, al, s, tag) in kasin.items():
        r = A.setdefault(k, {"n": n, "a": set(), "tyyppi": None, "roolit": set(), "tagit": set(), "lah": {"kasin"}, "synt": None, "kuollut": False, "per": None,
                             "lop": False, "koti": None, "dis": "", "wd": 0, "maar": 1, "fanit": 0, "levyt": 1})
        r["n"] = n; r["a"] |= set(al); r["sija"] = s; r["kasintagit"] = tag
        for t in tag & {"mies", "nainen", "yhtye"}:
            r["tyyppi"] = t
        r["roolit"] |= tag & {"rappari", "dj", "rumpali", "kitaristi", "lauluntekija"}
    for k, r in sorted(A.items(), key=lambda x: -x[1]["fanit"]):
        n, y = r["n"], r["tyyppi"] == "yhtye"
        vanha = k in o_su
        listalla = k in SA
        if listalla and "kuoro" in SA[k]["t"] and y or vanha and y and RISKI.search(n) and "sija" not in r:
            continue
        if k in ohita or not r["tyyppi"]:
            continue
        if not vanha and not listalla and "sija" not in r:
            syy = None
            if k in m_su: syy = "alias"
            elif RISKI.search(n) or "[" in n or RUMA.search(n) or len(n) > 45 or len(k) < 2 or n.isdigit(): syy = "nimi"
            elif not y and "wd" not in r["lah"] and EI_MUUSIKKO.search(r["dis"]): syy = "ei muusikko"
            elif r["levyt"] < 1 and not (r["wd"] >= 1 and "mb" in r["lah"]): syy = "ei julkaisuja"
            elif ulk.get(k, 0) >= 8 or k in ulk and not y and "wd" not in r["lah"]: syy = "ulkomainen samanniminen"
            elif " " not in k and k in osat: syy = "osanimi"
            elif " " not in k and r["fanit"] >= 3000 and not re.search("finn|suom", r["dis"], re.I): syy = "epäselvä"
            if syy:
                tilasto[syy] += 1
                if syy in ("epäselvä",): epa.append((n, r["fanit"], r["dis"]))
                continue
        f = r["fanit"]
        if " " not in k and not re.search("[äöÄÖ]", n) and "sija" not in r:
            f = min(f, 150)     # yksi sana: Deezerin fanit voivat olla samannimisen ulkomaisen
        sija = r.get("sija") or (600 if f >= 10000 else 750 if f >= 3000 else 1000 if f >= 1000 else 1400 if f >= 300 else 2200 if f >= 100 else 3500 if f >= 20 else len(SU) - 1)
        if vanha:
            sija = su_sija[id(o_su[k])] if "sija" not in r else r["sija"]
            # sama nimi, eri tyyppi: ei sotketa
            if o_su[k]["t"] and (r["tyyppi"] == "yhtye") != ("yhtye" in o_su[k]["t"]):
                continue
            n = o_su[k]["n"]
        kt = r.get("kasintagit", set())
        al = sorted(r["a"])
        perus = {r["tyyppi"]}
        tilasto["vanha" if vanha else "uusi " + r["tyyppi"]] += 1
        if k in ulk and not vanha:
            tilasto["samanniminen ulkomainen (pieni)"] += 1
        lisaa("suomalaiset", n, sija, perus, al)
        # kotipaikka, vuosikymmen, duo
        t = set(perus)
        if r["koti"] and not r.get("sama"):
            kk = "k-" + slug(r["koti"])
            if kk in kaup:
                t.add(kk)
                if kaup[kk]:
                    t.add(kaup[kk].most_common(1)[0][0])
        v = syntyma(r["synt"])[0]
        if not y and v and 1840 < v < 2020:
            t.add(f"syn-{v // 10 * 10}")
        per = int(r["per"]) if y and r["per"] and r["per"].isdigit() and 1900 < int(r["per"]) <= 2026 else None
        d = r["dis"].lower()
        w = re.split(r"\s+(?:&|ja|and)\s+", n)
        sel = lambda s: " ".join(s.split()).lower().split(" ")[0] in etunimet and len(s.split()) <= 2
        duo = y and ("duo" in kt or re.search(r"\bduo\b", d) or "duo" in n.lower().split() or len(w) == 2 and all(sel(x) for x in w))
        trio = y and ("trio" in kt or re.search(r"\btrio\b", d) or "trio" in n.lower().split())
        t |= {f"per-{per // 10 * 10}"} if per else set()
        t |= {"duo"} if duo else set()
        t |= {x for x in kt if x.startswith(("k-", "r-", "syn-", "per-"))}
        if listalla:
            t |= {x for x in SA[k]["t"] if x == "duo" or x.startswith("per-")}
            duo = duo or "duo" in t
        lisaa("suomi-artistit", n, sija, t, al)
        # nimen luokat
        rivi = {"n": n, "t": set(perus) | {"suomi"} | ({"duo"} if duo else set())}
        AN.luokittele([rivi])
        lisaa("artnimi-artistit", n, sija, rivi["t"], al)
        sanat = [x for x in n.split() if re.search(r"\w|^&$|^\+$", x)]   # "X & Y" on kolme sanaa
        if re.search("[äöÄÖ]", n):
            lisaa("r8-artisti-aeoe", n, sija, (), al)
        if JA.search(n) and (y or len(w) > 1):
            lisaa("r8-artisti-ja", n, sija, (), al)
        mtag = r["dis"].lower() + ";" + ";".join(r["tagit"] if not vanha else [x for x in r["tagit"] if METALLI.search(x)])
        if y:
            b = {"suomi"} | {x for x in t if x == "duo" or x.startswith("per-")} | ({"trio"} if trio and not duo else set()) | (kt & {"naislaulu", "sisarukset"})
            if len(n.split()) == 1 and re.search(r"[A-Za-zÅÄÖåäö]", n): b.add("yksisana")
            if any(re.sub(r"['’]s$", "", x.lower().strip(".,!")) in etunimet for x in n.split()): b.add("etunimi")
            if r["lop"] and not r.get("sama") and k not in EI_LOP: b.add("lopettanut")
            kl = kieli2(n, ns["kieli"], etunimet)
            if kl: b.add("nimi-" + kl)
            if re.search(r"\brock\b|punk|metal", mtag): b.add("rock")
            for l in ("yhtye-suomi", "yhtye-kaikki"):
                lisaa(l, n, sija, b, al)
            if len(sanat) == 2: lisaa("r8-yhtye-kaksi-sanaa", n, sija, (), al)
            if len(sanat) >= 3: lisaa("r8-yhtye-kolme-sanaa", n, sija, (), al)
            q = {"Q33", "yhtye"}
            if METALLI.search(mtag) and (not vanha or METALLI.search(r["dis"]) or sum(bool(METALLI.search(x)) for x in r["tagit"]) >= 2) and k not in EI_METALLI:
                g = {x for x, kuvio in (("g-heavy", "heavy metal"), ("g-death", "death metal"), ("g-melodeath", "melodic death metal"), ("g-power", "power metal")) if kuvio in mtag}
                lisaa("tyylit-artistit-metalli", n, sija, q | g, al)
            if re.search(r"\bpunk\b", mtag) and "pop punk" not in mtag: lisaa("tyylit-artistit-punk", n, sija, q, al)
            if re.search(r"hip[ -]?hop|\brap\b", mtag): lisaa("tyylit-artistit-hiphop", n, sija, q, al)
            if re.search(r"\bjazz\b", mtag): lisaa("tyylit-artistit-jazz", n, sija, q, al)
            if re.search(r"\breggae\b", mtag): lisaa("tyylit-artistit-reggae", n, sija, q, al)
            if "tyttobandi" in kt: lisaa("tyylit-artistit-tyttobandit", n, sija, q, al)
            if "poikabandi" in kt: lisaa("tyylit-artistit-poikabandit", n, sija, q, al)
        else:
            q = {"Q33", "henkilo"} | (perus & {"mies", "nainen"})
            ro = r["roolit"] if not r.get("sama") else set()
            if "rappari" in ro: lisaa("tyylit-artistit-hiphop", n, sija, q | {"r-rappari"}, al)
            if "dj" in ro: lisaa("tyylit-artistit-dj", n, sija, q | {"r-dj"}, al)
            if "rumpali" in ro: lisaa("tyylit-artistit-rumpali", n, sija, q | {"r-rumpali"}, al)
            if "kitaristi" in ro: lisaa("tyylit-artistit-kitaristi", n, sija, q | {"r-kitaristi"}, al)
            if "lauluntekija" in ro: lisaa("tyylit-artistit-lauluntekija", n, sija, q | {"r-laulaja"}, al)
            if re.search(r"iskelm|schlager", mtag) and "laulaja" in ro: lisaa("tyylit-artistit-iskelma", n, sija, q | {"r-laulaja"}, al)
            if re.search(r"\bjazz\b", mtag) and not vanha: lisaa("tyylit-artistit-jazz", n, sija, q, al)
            it = ika_tagit(r["synt"], not r["kuollut"]) if not r.get("sama") else set()
            if it:
                lisaa("ihmiset-idat", n, sija, it | {"suomi"} | (perus & {"mies", "nainen"}) | ({"laulaja"} if ro & {"laulaja", "rappari", "lauluntekija"} else set()), al)
            if len(sanat) >= 2 and not JA.search(n):
                if re.search(r"nen$", n.lower()): lisaa("r8-artisti-nen", n, sija, (), al)
                e = sanat[0].lower()
                if e in ("matti", "mikko"): lisaa("uudet-etunimi-matti-mikko", n, sija, (), al)
                if e.split("-")[0] in ("juha", "jukka"): lisaa("uudet-etunimi-juha-jukka", n, sija, (), al)
    # yhtyeiden jäsenet
    metallit = {av(r["n"]) for r in lista("tyylit-artistit-metalli") if "Q33" in r["t"]}
    ynimi = {q: nimi_wd(x) or "" for q, x in json.loads((V5 / "wd-yhtyeet.json").read_text()).items()}
    for k, j in jas.items():
        t = {"suomi-y"} | ({j["g"]} if j["g"] else set())
        t |= {"laulaja"} if "laulaja" in j["roolit"] and (j.get("ääni") or not j.get("soitin")) else set()
        t |= {"kitara"} if "kitaristi" in j["roolit"] else set()
        t |= {"rumpu"} if "rumpali" in j["roolit"] else set()
        if "laulaja" in t and any(av(ynimi.get(q, "")) in metallit for q in j["y"]):
            t.add("hevi")
        if all(RISKI.search(ynimi.get(q, "")) for q in j["y"]) or not t & {"laulaja", "kitara", "rumpu"} or k in ohita:
            continue
        s = su_sija[id(o_su[k])] if k in o_su else None
        lisaa("yhtye-jasenet", j["n"], s if s is not None else len(SU) - 1, t)
    ulos = {"lisaa": {l: x for l, x in sorted(LIS.items())}}
    for avain, arvo in KASIN.items():
        for l, x in arvo.items():
            if avain == "alias":
                x = {onko(l)[0][av(n)]["n"]: a for n, a in x.items() if av(n) in onko(l)[0]}
            if isinstance(x, list): ulos.setdefault(avain, {}).setdefault(l, []).extend(x)
            else: ulos.setdefault(avain, {}).setdefault(l, {}).update(x)
    ULOS.write_text(json.dumps(ulos, ensure_ascii=False, indent=1))
    json.loads(ULOS.read_text())
    print(dict(tilasto))
    for l, x in sorted(LIS.items()):
        print(f"{l:34} uusia {sum('sijalle' in z for z in x):5}  täydennyksiä {sum('sijalle' not in z for z in x):5}")
    if "-v" in sys.argv:
        print("epäselvät:", sorted(epa, key=lambda x: -x[1])[:60])


TAYDENNA = {"suomalaiset", "suomi-artistit", "yhtye-suomi", "yhtye-kaikki"}
EI_MUUSIKKO = re.compile(r"\bauthor\b|\bwriter\b|novelist|kirjailija|\bactor|actress|\bpoet\b|näyttelijä|narrator|translator|engineer|photograph|designer|journalist|"
                         r"\bartwork|\bartist manager|illustrat|graphic|cover art|pseudonym|vicar|DO NOT USE|placeholder|politician|visual artist|director\b|lyricist|mastering|toimittaja|kuvittaja|painter", re.I)
Y4 = ("suomalaiset", "suomi-artistit", "artnimi-artistit", "yhtye-suomi", "yhtye-kaikki")
_al = lambda ls, d: {l: {n: list(a) for n, a in d.items()} for l in ls}
KASIN = {
    "alias": _al(Y4, {"Sir Elwoodin hiljaiset värit": ["sir elwood", "sir elwoodin"], "Dallapé": ["dallape orkesteri"], "Kaihon Karavaani": ["karavaani"],
                      "Teflon Brothers": ["teflonit", "teflon veljet"], "Haloo Helsinki!": ["haloot"], "Fröbelin Palikat": ["frobelit", "froobelin palikat"]}),
    "lisaa": {
        # listalla jo, mutta ilman tyyppitagia: eivät kelvanneet yhtye-, mies- ja naiskysymyksiin
        "suomalaiset": [{"n": n, "t": [t]} for n, t in (("Protro", "mies"), ("Nost3", "mies"), ("Sarkastinen", "mies"), ("Pahat Sudet", "yhtye"))],
        "suomi-artistit": [{"n": n, "t": t.split()} for n, t in (
            ("Ruudolf & Karri Koira", "yhtye duo"), ("Pasa ja Atte", "yhtye duo"), ("Samuli Edelmann & Sani", "yhtye duo"), ("Jaakko & Jay", "yhtye duo"),
            ("Sara Maria Forsberg", "nainen"), ("Ronja Stanley", "nainen"), ("Minna Koivisto", "nainen"), ("Pietu Wikström", "mies"))],
        "yhtye-jasenet": [{"n": n, "sijalle": s, "t": t.split(), **({"a": a} if a else {})} for n, s, t, a in (
            ("Samy Elbanna", 2500, "laulaja kitara mies suomi-y hevi", []), ("Lassi Vääränen", 5500, "laulaja mies suomi-y hevi", []),
            ("Lotta Ruutiainen", 5500, "laulaja nainen suomi-y", []), ("JaloTiina", 3500, "laulaja nainen suomi-y", ["jalo tiina"]),
            ("Risto Ylihärsilä", 8000, "laulaja mies suomi-y", []), ("Jere Marttila", 6000, "rumpu mies suomi-y", []),
            ("Jonttu Luhtavaara", 5000, "rumpu mies suomi-y", ["johannes luhtavaara", "jonttu"]))],
        "tyylit-artistit-rumpali": [{"n": "Jere Marttila", "sijalle": 900, "t": ["Q33", "henkilo", "mies", "r-rumpali"]}],
        "tyylit-artistit-kitaristi": [{"n": "Kimmo Kuusniemi", "sijalle": 4600, "t": ["Q33", "henkilo", "mies", "r-kitaristi"]}],
    },
}
# MusicBrainzin mukaan lopettaneita, mutta palanneet keikoille tai epäselviä
TYYPIT = {"yhtye", "mies", "nainen", "henkilo"}
EI_METALLI = {av(x) for x in "Poets of the Fall;Terveet Kädet;Popeda;The Rasmus;Apulanta".split(";")}
EI_LOP = {av(x) for x in "One Morning Left;Melrose;Lapko;Lama;Appendix;Disgrace;Lemonator;YUP;Aknestik;Abhorrence;Unholy;Advanced Art;Fintelligens;Kaaos;Deep Turtle;Sotajumala;Colosseum;Terapia".split(";")}


def kieli2(n, kieli, etunimet):
    """Suomi vai englanti, vain varma muoto (muuten None: ei tagia)."""
    w = [x for x in re.findall(r"[a-zåäöüß'’]+", n.lower())]
    if not w:
        return None
    EN = en_sanat()
    if all(x in EN or re.sub(r"['’]?s$", "", x) in EN for x in w) and any(len(x) > 2 for x in w):
        return "en"
    if any(re.search(r"[bcfgqwxzåüß'’]", x) for x in w) or all(x in etunimet for x in w if x != "ja"):
        return "fi" if "ja" in w and all(x in etunimet or x == "ja" for x in w) else None
    if any(x in EN and x not in ("on", "me", "he") for x in w):
        return None
    loppu = all(re.search(r"(^|[aeiouyäö])[nts]?$", x) and not re.search(r"[^aeiouyäö]y$", x) or x in ("ja",) for x in w)
    merkki = any(re.search(r"aa|ee|ii|uu|oo|yy|kk|tt|pp|nen$", x) or re.search(r"[äö]", x) for x in w)
    return "fi" if loppu and merkki and not re.search(r"th|sh|ck|ph|ea|ou[^n]", n.lower()) else None


@functools.lru_cache(None)
def en_sanat():
    """Englannin sanoiksi ne, joita on monen ulkomaisen yhtyeen nimessä."""
    c = collections.Counter(x for r in lista("yhtye-kaikki") if "ulk" in r["t"] for x in set(re.findall(r"[a-z']+", r["n"].lower())))
    ei = set("los las la el de del le les en et du der die das und os da do di i banda orchestra orkester band big trio ensemble al o y e u n na van den il lo ma mi se te".split())
    return {x for x, m in c.items() if m >= 6 and len(x) > 1 and x not in ei} | set("the of and to for my me you a an in on no".split())


if __name__ == "__main__":
    globals()[sys.argv[1]]()
