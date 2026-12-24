"""Levyjahdin korjaukset, yf1: koko tuotanto suomalaisilta rock-, pop-, punk- ja metalliartisteilta,
joilla ei ole omaa "Nimeä X:n biisi" -kysymystä.

    python3 scripts/harvinainen/kerays/yf1-suomirock.py etsi     Deezer: ehdokkaat ja suosituimmat -> valimuisti/yf1/
    python3 scripts/harvinainen/kerays/yf1-suomirock.py albumit  Deezer: valittujen artistien albumit raitoineen
    python3 scripts/harvinainen/kerays/yf1-suomirock.py mb       MusicBrainz: maarajattujen artistien levyt ja alkuperäiset vuodet
    python3 scripts/harvinainen/kerays/yf1-suomirock.py kokoa    data/korjaukset/yf1-suomirock.json

Artistit: yf1-suomirock.txt. Käsin tarkistetut Deezer-id:t: yf1-suomirock-id.txt.
Käsin tarkistetut poistot ja nimet: yf1-suomirock-kasin.txt.
"""
import collections, importlib.util, json, re, sys, threading, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HAK = Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("x1", HAK / "kerays" / "x1-suomituotanto.py")
x1 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(x1)
nrm, av, lista = x1.nrm, x1.av, x1.lista
VM = HAK / "valimuisti" / "yf1"
TXT = HAK / "kerays" / "yf1-suomirock.txt"
IDT = HAK / "kerays" / "yf1-suomirock-id.txt"
KASIN = HAK / "kerays" / "yf1-suomirock-kasin.txt"
ULOS = HAK / "data" / "korjaukset" / "yf1-suomirock.json"


def artistit():
    for r in TXT.read_text().splitlines():
        o = [x.strip() for x in r.split("|")]
        if r.startswith("#") or len(o) < 4 or len(o) > 4 or o[0].endswith(" FI"):
            continue
        yield o[0], o[1].split(), o[2].split(), o[3]


_l, _t = threading.Lock(), [0.0]


def dz(polku):
    for _ in range(8):
        with _l:
            t = max(time.time(), _t[0])
            _t[0] = t + 0.125
        time.sleep(max(0, t - time.time()))
        try:
            with urllib.request.urlopen(urllib.request.Request("https://api.deezer.com/" + polku, headers=x1.UA), timeout=20) as r:
                d = json.load(r)
            if "error" not in d:
                return d
            if d["error"].get("code") != 4:
                return {}
        except Exception as e:  # noqa: BLE001
            print("  uusi yritys", str(e)[:50], flush=True)
        time.sleep(2)
    return {}


def etsi():
    f = VM / "ehdokkaat.json"
    E = json.loads(f.read_text()) if f.exists() else {}

    def yksi(x):
        n = x[0]
        if n in E:
            return
        ehd = [a for a in dz("search/artist?limit=20&q=" + urllib.parse.quote(n)).get("data", []) if nrm(a["name"]) == nrm(n)]
        E[n] = [{"id": a["id"], "fan": a["nb_fan"], "alb": a["nb_album"],
                 "top": [[t["title"], t["rank"], t["album"]["title"], t["duration"]] for t in dz(f"artist/{a['id']}/top?limit=100").get("data", [])]} for a in ehd[:5]]
    with ThreadPoolExecutor(5) as ex:
        list(ex.map(yksi, artistit()))
    f.write_text(json.dumps(E, ensure_ascii=False))
    on = {a for r in lista("perinne-biisit-fi") for a in r["a"]}
    for n, *_ in artistit():
        print(f"{n}:", " || ".join(f"{e['id']} fan{e['fan']} alb{e['alb']} osuu{sum(av(x1.siisti(t[0])[0]) in on for t in e['top'])}/{len(e['top'])} " +
                                  "; ".join(t[0][:22] for t in e["top"][:3]) for e in sorted(E[n], key=lambda e: -e["alb"])))


def valinnat():
    K = {}
    for r in IDT.read_text().splitlines():
        if ":" in r and not r.startswith("#"):
            n, x = r.rsplit(":", 1)
            K[n.strip()] = (None if x.strip() == "ei" else int(x.split()[0]), "epavarma" in x)
    E = json.loads((VM / "ehdokkaat.json").read_text())
    for n, *_ in artistit():
        i, e = K.get(n, (E[n][0]["id"] if E.get(n) else None, False))
        if i:
            yield n, i, e


def albumit():
    def yksi(x):
        n, i, _ = x
        f = VM / f"dz-{i}.json"
        if f.exists():
            return
        alb, o = [], 0
        while True:
            d = dz(f"artist/{i}/albums?limit=100&index={o}")
            alb += d.get("data", [])
            o += 100
            if not d.get("next"):
                break
        ulos = [{"al": a["title"], "tyyppi": a["record_type"], "v": int((a.get("release_date") or "0")[:4]),
                 "r": [[t["title"], t["duration"], t["rank"], t["artist"]["id"]] for t in dz(f"album/{a['id']}/tracks?limit=200").get("data", [])]} for a in alb]
        f.write_text(json.dumps(ulos, ensure_ascii=False))
        print(time.strftime("%H:%M:%S"), n, len(alb), sum(len(a["r"]) for a in ulos), flush=True)
    with ThreadPoolExecutor(10) as ex:
        list(ex.map(yksi, valinnat()))


def mb():
    """MusicBrainz täydentää: Deezerin vastaus on maarajattu, joten vanhat levyt puuttuvat siitä. 1 pyyntö/s."""
    f = VM / "mbid.json"
    ID = json.loads(f.read_text()) if f.exists() else {}
    DZ = {n: i for n, i, e in valinnat()}
    ALB = {n: v[0]["alb"] if v else 0 for n, v in json.loads((VM / "ehdokkaat.json").read_text()).items()}
    # ensin ne, joilta Deezeristä saa vähän
    L = sorted((a for a in artistit() if a[0] not in MB_EI), key=lambda a: ALB.get(a[0], 0) if a[0] in DZ else 0)
    R = {r[0]: r[1] for r in json.loads((VM / "raportti.json").read_text())} if (VM / "raportti.json").exists() else {}
    epav = {n for n, _, e in valinnat() if e}
    L.sort(key=lambda a: 0 if R.get(a[0], 0) < 10 else 1 if a[0] in epav else 2 if a[3].startswith("fi") else 3)

    def yksi(x):
        n = x[0]
        try:
            if n not in ID:
                d = x1.pyynto("artist", {"query": f'artist:"{n}" AND (country:FI OR area:Finland)', "limit": 5}) or {}
                a = [a for a in d.get("artists", []) if nrm(a["name"]) == nrm(n)]
                ID[n] = [(a["id"], a.get("disambiguation", ""), a.get("life-span", {}).get("begin", "")) for a in a]
                f.write_text(json.dumps(ID, ensure_ascii=False))
                print(n, ID[n], flush=True)
            if ID[n]:
                julkaisut(ID[n][0][0])
        except Exception as e:  # noqa: BLE001
            print("VIRHE", n, e, flush=True)
    with ThreadPoolExecutor(5) as ex:
        list(ex.map(yksi, L))


def julkaisut(m):
    f = VM / f"mb-{m}.json"
    if f.exists():
        return
    kaikki, o = [], 0
    while True:
        d = x1.pyynto("release", {"artist": m, "limit": 100, "offset": o, "type": "album|single|ep", "status": "official", "inc": "recordings+release-groups"})
        if d is None:
            return
        for l in d["releases"]:
            g = l["release-group"]
            kaikki.append({"al": g["title"], "tyyppi": (g.get("primary-type") or "").lower(), "muu": g.get("secondary-types") or [], "v": int((g.get("first-release-date") or "0")[:4] or 0),
                           "r": [[t["title"], (t.get("length") or 0) / 1000, t["recording"].get("disambiguation", "")] for md in l.get("media", []) for t in md.get("tracks") or []]})
        o += len(d["releases"])
        if not d["releases"] or o >= d["release-count"]:
            break
    f.write_text(json.dumps(kaikki, ensure_ascii=False))
    print(time.strftime("%H:%M:%S"), m, len(kaikki), flush=True)


# Deezerissä jo kattavasti
MB_EI = set("""Apocalyptica;Children Of Bodom;Sonata Arctica;Stratovarius;Amorphis;Poets of the Fall;Tarja;Tarja Turunen;The 69 Eyes;Impaled Nazarene;Finntroll;Ensiferum;Korpiklaani;Turisas;Wintersun;Insomnium;
Swallow the Sun;Battle Beast;Beast In Black;Brother Firetribe;Reckless Love;Norther;Kalmah;Poisonblack;Before The Dawn;Shape of Despair;Oranssi Pazuzu;Blind Channel;Lost Society;Bloodred Hourglass;Omnium Gatherum;Beherit;
Thunderstone;Jess And The Ancient Ones;Reverend Bizarre;Darude;Dallas Superstars;Satellite Stories;Arion;One Desire;Shiraz Lane;Temple Balls;Tuple;Maustetytöt;Lauri Haav;Tuure Boelius;Ellinoora;Yari;Bogart Co;VV;Moonsorrow;
Santa Cruz;Husky Rescue;Kiuas;Entwine;French Films;Luonteri Surf;Juha Lehti""".replace("\n", "").split(";"))


LIVE = re.compile(r"\b(live|livenä|liwe|karaoke|konsertti\w*|konsertissa|remix\w*|instrumental\w*|instrumentaali\w*|unplugged|tavastia\w*|akustinen|acoustic|commentary|demos?|sessions?|bootleg|soundtrack|vain elämää|8-bit|lullaby|tribute)\b", re.I)
EI_LAULU = re.compile(r"instrumental|\bchapter \d|\b[iv]+ osa\b|alkusoitto|alkusanat|introduzione|^introduction\b|tervehdys|mainostauko|seuraava kappale|koeaanitys|neliraiturilla|portfolio|^\'\'|välipuhe|repriisi|\bluku \d|dokumentti|esittely|livekeikka|short film|\brefix|\bremake|\breprise|\brehearsal|\bsäk\b|n 61°|\binstru\b|radiohuoneessa|lapsiporno|backstage|treenikämp|trailer|haastattelu|tunnelmia|hidden track|musiikkivideo|\bbiisejä\b|chill ?out|(?i:osa \d)|instrumentaali|\bintro\b|\boutro\b|\bprelude\b|\binterlude\b|\boverture\b|\btheme\b.*\b(from|for)\b|teema elokuvasta|tunnari|karaoke|kommentit|\bmedley\b|\bdemo\b|\blive\b|\blivenä\b|remix|\bmix\b|nightcore|sped up|slowed|orchestral|a ?cappella|\bosa \d|\bpart (\d|i)|\bpt\.? ?\d", re.I)
SAMA = lambda a: re.sub(r"(.)\1+", r"\1", a.replace(" ", ""))
PERUS = lambda n: av(re.sub(r"\s*[\(\[].*?[\)\]]", "", n))
KIRJAIN = {"r": "s8-biisi-fi-r", "n": "s8-biisi-fi-n", "i": "s8-biisi-fi-i", **{k: "uudet-kirjain-fi" for k in "skmtphal"}}
ALKU = {"ei": "s8-biisi-alku-ei-en", "en": "s8-biisi-alku-ei-en", "mä": "s8-biisi-alku-ma", "minä": "s8-biisi-alku-ma", "sä": "s8-biisi-alku-sa", "sinä": "s8-biisi-alku-sa"}
PERINNE = ["perinne-biisit-fi", "perinne-fi-rock", "perinne-fi-pop", "perinne-fi-metalli", "perinne-fi-nainen"]


def siisti(t):
    t = t.replace("’", "'").replace("´", "'").replace("`", "'").replace("“", '"').replace("”", '"')
    t = re.sub(r"['](?=\d\d(\s|$))", "ʼ", t)                     # Kesä '86 säilyy, x1 poistaisi vuoden
    t = re.sub(r"\s*[-–(\[]+\s*((digitally )?re-?master\w*|\d{4})\b.*$", "", t, flags=re.I) if re.search(r"re-?master", t, re.I) else t
    t = t.replace("‐", "-").replace("‑", "-").strip("_ ")
    t = re.sub(r",? Written-By.*$| – SV \d+$|\s*\(#?\d\)$|\s*\((lyhennetty|sis\.|elektrooninen pidennys)[^)]*\)$", "", t, flags=re.I)
    t = re.sub(r"\s*[\(\[](with|feat|mukana|ft)\b[^\)\]]*[\)\]]", "", t, flags=re.I)
    t = re.sub(r"\s*\(cover\)$|\s+ft\. .*$", "", t, flags=re.I)
    m = re.fullmatch(r"(.+) : \1", t)
    t = m[1] if m else re.sub(r"^(Muska|Maarit|Hector|Kirka): ", "", t)
    n, versio = x1.siisti(t)
    if n.count('"') == 2 and n[0] == n[-1] == '"':
        n = n.strip('"')
    return re.sub(r"\s+", " ", n.replace("ʼ", "'")).strip(" ,;"), versio


def kasin():
    """rivit: pois: a; b   |  nimi: väärä => oikea; ...  |  sija: Nimi @123; ...  |  albumi: Artisti > albumi"""
    K = {"pois": set(), "nimi": {}, "sija": {}, "albumi": set(), "artisti": set(), "vieras": set(), "kieli": {}}
    for r in KASIN.read_text().splitlines() if KASIN.exists() else []:
        if ":" not in r or r.startswith("#"):
            continue
        l, x = r.split(":", 1)
        for o in filter(None, map(str.strip, x.split(";"))):
            if l == "nimi":
                a, b = o.split(" => ")
                K["nimi"][av(a)] = b
            elif l == "sija":
                a, b = o.rsplit(" @", 1)
                K["sija"][av(a)] = int(b)
            elif l in ("albumi", "artisti"):
                K[l].add(o)
            elif l in ("fi", "en", "muu"):
                K["kieli"][av(o)] = l
            else:
                K[l].add(av(o))
    return K


class Kieli:
    """Suomi vai englanti nimen sanoista ja kirjainkolmikoista, opetettu pelin omista tageista."""
    def __init__(self, rivit):
        self.c = {"suomeksi": collections.Counter(), "englanniksi": collections.Counter()}
        for r in rivit:
            k = r["t"] & set(self.c)
            if len(k) == 1:
                self.c[k.pop()].update(self.piirteet(r["n"]))
        self.n = {k: sum(v.values()) for k, v in self.c.items()}

    def piirteet(self, n):
        w = nrm(n).split()
        return ["w " + x for x in w] + [f"_{x}_"[i:i + 3] for x in w for i in range(len(x))] + ["ä"] * bool(re.search("[äö]", n.lower())) * 3

    def __call__(self, n):          # > 0 suomea, < 0 englantia
        import math
        p = self.piirteet(n)
        return sum(math.log((self.c["suomeksi"][x] + .3) / self.n["suomeksi"]) - math.log((self.c["englanniksi"][x] + .3) / self.n["englanniksi"]) for x in p) / max(1, len(p)) ** .5


def keraa(n, i, epavarma, mbid, tutut, K):
    """avain -> {nimet, r, kok, v, single, l}"""
    B = {}

    def biisi(t, sek, lahde, sel=""):
        if x1.PUHE.search(t) or EI_LAULU.search(t) or " / " in t or x1.VERSIO.search(sel or "") or (sek and sek < 45):
            return None
        m, versio = siisti(t)
        k = av(m)
        if not k or versio or "/" in m and len(m) > 22 or len(m) > 60 or x1.PUHE.search(m) or k in K["pois"]:
            return None
        if re.search(r"[^\x00-\u024f‐-…€]", m):
            return None
        b = B.setdefault(k, {"nimet": collections.Counter(), "r": 0, "kok": 0, "v": 9999, "single": 0, "l": set()})
        b["nimet"][m] += 100 if lahde == "mb" else 1
        b["l"].add(lahde)
        return b
    f = VM / f"mb-{mbid}.json"
    vuosi = {}
    for a in json.loads(f.read_text()) if mbid and f.exists() else []:
        if set(a["muu"]) & {"Live", "Remix", "Demo", "DJ-mix", "Interview", "Audiobook", "Spokenword", "Audio drama"} or LIVE.search(a["al"]):
            continue
        for t, sek, sel in a["r"]:
            b = biisi(t, sek, "mb", sel)
            if not b:
                continue
            if "Compilation" in a["muu"]:
                b["kok"] += 1
            elif a["v"]:
                b["v"] = min(b["v"], a["v"])
            if a["tyyppi"] == "single" and av(siisti(a["al"])[0]).startswith(av(siisti(t)[0])):
                b["single"] = 1
    f = VM / f"dz-{i}.json"
    omat = set(B)
    for a in json.loads(f.read_text()) if i and f.exists() else []:
        if LIVE.search(a["al"]) or f"{n} > {a['al']}" in K["albumi"]:
            continue
        rs = [r for r in a["r"] if r[3] == i]
        if epavarma:
            avaimet = {av(siisti(r[0])[0]) for r in rs}
            if not avaimet or (len(avaimet & omat) if omat else len(avaimet & tutut)) < (.3 if len(rs) > 2 and omat else .5) * len(avaimet):
                continue
        for t, sek, rank, _ in rs:
            b = biisi(t, sek, "dz")
            if b:
                b["r"] = max(b["r"], rank)
                b["kok"] += a["tyyppi"] == "compile"
                b["dv"] = min(b.get("dv", 9999), a["v"] or 9999)
                if a["tyyppi"] == "single" and len({av(siisti(r[0])[0]) for r in rs}) <= 2:
                    b["single"] = 1
    return B


def kokoa():
    K = kasin()
    YL = {l: lista(l) for l in [*PERINNE, *sorted(set(KIRJAIN.values()) | set(ALKU.values())), "uudet-kaksisanaa-fi", "hitit-biisit"]}
    IX = {l: {a: r for r in reversed(v) for a in r["a"]} for l, v in YL.items()}
    SIJA = {a: i for i, r in reversed(list(enumerate(YL["perinne-biisit-fi"]))) for a in r["a"]}
    TIIVIS = {l: {SAMA(a): r for a, r in v.items() if len(a) > 5} for l, v in IX.items()}
    kieli = Kieli(YL["perinne-biisit-fi"])
    # sanat, jotka kirjoitetaan nimen keskellä pienellä
    pien, iso = collections.Counter(), collections.Counter()
    for r in YL["perinne-biisit-fi"]:
        w = r["n"].split()[1:]
        if len(w) >= 2 and any(x[:1].islower() for x in w):
            for x in w:
                (pien if x[:1].islower() else iso)[x.lower().strip(",.!?")] += 1
    E = dict((n, (i, e)) for n, i, e in valinnat())
    MB = json.loads((VM / "mbid.json").read_text())
    tutut = set(IX["perinne-biisit-fi"])
    FAN = {n: max([e["fan"] for e in v] or [0]) for n, v in json.loads((VM / "ehdokkaat.json").read_text()).items()}
    # maailmanhittien coverit eivät ole suomalaisia biisejä
    HITIT = {a for r in YL["hitit-biisit"][:6000] if not any(t.startswith("suomi") for t in r["t"]) for a in r["a"] if len(a.split()) > 1}
    lisaa = collections.defaultdict(dict)
    alias = collections.defaultdict(lambda: collections.defaultdict(set))
    raportti = []

    def suomeksi(n, k):
        """Otsikkokirjoitus pois suomenkielisestä nimestä: Moottoritie On Kuuma -> Moottoritie on kuuma"""
        w = n.split()
        if len(w) > 1 and n == n.upper() and re.search("[A-ZÅÄÖ]{3}", n):
            n = n.capitalize()
            w = n.split()
        if len(w) > 1 and all(not x[:1].islower() for x in w):
            w = [w[0]] + [x if x == x.upper() and len(x) > 1 or iso[x.lower().strip(",.!?")] >= pien[x.lower().strip(",.!?")] or w[j][-1] in ".:?!" or x[:1] in "('\"" else x[:1].lower() + x[1:]
                         for j, x in enumerate(w[1:]) if x]
        # sekakirjoitus: "Jokin meni Vikaan" -> "Jokin meni vikaan", kun sanasta on vahva näyttö
        pn = lambda x: x.lower().strip(",.!?")
        w = [w[0]] + [x[:1].lower() + x[1:] if x[:1].isupper() and x != x.upper() and w[j][-1] not in ".:?!" and pien[pn(x)] >= 3 and pien[pn(x)] > 4 * iso[pn(x)] else x for j, x in enumerate(w[1:])]
        return " ".join(x[0] + x[1:].lower() if re.search("[a-zäö][A-ZÅÄÖ]", x) and "-" not in x and "'" not in x else x for x in w)

    BB = {}
    for n, *_ in artistit():
        if n not in K["artisti"]:
            i, e = E.get(n, (None, False))
            BB[n] = keraa(n, i, e, MB[n][0][0] if MB.get(n) else None, tutut, K)
    # Sama biisi yhtyeen ja soolon levyillä: varhaisin vuosi on alkuperäinen
    EKA = {}
    for B in BB.values():
        for k, b in B.items():
            if len(k) > 9 or " " in k:
                EKA[k] = min(EKA.get(k, 9999), b["v"])
    for n, tyylit, laatu, kl in artistit():
        if n not in BB:
            continue
        B = BB[n]
        uusia, vuosia, nimia = 0, 0, []
        jarj = sorted(B, key=lambda k: -(B[k]["r"] + 60000 * min(B[k]["kok"], 5) + 80000 * B[k]["single"]))
        # sama biisi kahdella kirjoitusasulla
        omat = {}
        for k in jarj:
            b = B[k]
            for kk in ({SAMA(k), SAMA(PERUS(k))} if len(k) > 5 else {k}):
                omat.setdefault(kk, k)
        for sija, k in enumerate(jarj):
            b = B[k]
            if k in HITIT or PERUS(k) in HITIT or len(k) < 2:
                continue
            if av(re.sub(r"\s-?\d\d([/ -]+\d\d)?$", "", k)) != k and av(re.sub(r"\s-?\d\d([/ -]+\d\d)?$", "", k)) in B:
                continue            # Seireeni -98: tallennusvuosi
            nimi = max(b["nimet"], key=lambda x: (b["nimet"][x], x != x.upper(), x != x.lower()))
            nimi = K["nimi"].get(k, nimi)
            m = re.fullmatch(r"([^()]+?)\s*\(([^()]+)\)", nimi)
            if m and kl == "fi" and k not in K["nimi"] and kieli(m[1]) > 0 > kieli(m[2]):      # Sadelaulu (Rain Song): käännös pois
                if av(m[1]) in B or av(m[1]) in IX["perinne-biisit-fi"]:
                    continue
                nimi = m[1]
            osat = nimi.split(" - ")
            if len(osat) == 2 and kl == "fi" and k not in K["nimi"] and len(av(osat[0])) > 3:      # Suviunelma - Alkuperäinen nimi
                if av(osat[0]) in B or av(osat[0]) in IX["perinne-biisit-fi"]:
                    continue
                nimi = osat[0]
            p = kieli(nimi)
            kk = K["kieli"].get(k) or ("fi" if p > (-1.2 if kl == "fi" else 0.8 if kl == "en" else 0) else "en" if p < (-2.5 if kl == "fi" else 0.3 if kl == "en" else -0.5) else "?")
            if kl == "en" and kk == "fi" and k not in K["kieli"] and not (p > 1.2 and (re.search("[äö]", nimi) or len(nimi.split()) > 1 and all(kieli.c["suomeksi"]["w " + w] > 2 > kieli.c["englanniksi"]["w " + w] for w in nrm(nimi).split()))):
                kk = "?"
            sanat = nrm(nimi).split()
            if k not in K["kieli"] and (re.search(r"\b(och|jag|är|det|på|famn|inte|mitt|din|när|ett|att|av|som|för|und|ich|der|das|que|della|del|por|il|la|le|un|une|les|el|est)\b", nimi.lower())
                    or kk == "fi" and p < .5 and not any(kieli.c["suomeksi"]["w " + w] for w in sanat)
                    or kk == "en" and not any(kieli.c["englanniksi"]["w " + w] for w in sanat)):
                kk = "?"            # muu kieli tai tuntemattomia sanoja
            if kl in ("sv", "ru"):
                kk = "?"
            if kl == "fi" and kk == "en":
                kk = "?"                # suomeksi laulavan englanninkielinen nimi: laulun kieltä ei tiedetä
            if kk == "fi" and k not in K["nimi"]:
                nimi = suomeksi(nimi, k)
            nimi = nimi[:1].upper() + nimi[1:]
            kieltagi = {"fi": ["suomeksi"], "en": ["englanniksi"]}.get(kk, [])
            tagit = [f"g-{t}" for t in tyylit] + laatu + ["suomalainen"] + kieltagi
            paa = omat.get(SAMA(PERUS(k)) if len(k) > 5 else k, k)
            tuttu = b["single"] or b["kok"] >= 2
            fan = FAN.get(n, 0)
            # osuus listasta, jolle uusi biisi asettuu: tuttu 0.15.., albumiraidat 0.6-0.95
            osuus = (.17 if b["kok"] >= 3 and b["single"] else .3 if tuttu else .62) + min(.3, sija / 400) + (0 if fan > 1500 else .04)
            nr = nrm(nimi)
            kohteet = [("perinne-biisit-fi", tagit)] + [(f"perinne-fi-{t}", []) for t in tyylit if f"perinne-fi-{t}" in YL] + ([("perinne-fi-nainen", [])] if "nainen" in laatu else [])
            if re.match("[a-zåäö]", nr) and av(nimi)[:1] in KIRJAIN:
                kohteet.append((KIRJAIN[av(nimi)[0]], []))
            if nr.split()[0] in ALKU and len(nr.split()) > 1:
                kohteet.append((ALKU[nr.split()[0]], []))
            if len(nimi.split()) == 2 and len(nr.split()) == 2 and "(" not in nimi:
                kohteet.append(("uudet-kaksisanaa-fi", []))
            v = min(b["v"], EKA.get(k, 9999)) if b["v"] < 9999 else None
            if v and n.startswith("Pelle Miljoona") and v > 2009:       # uudelleen äänitettyjä vanhoja biisejä
                v = None
            if v and 1950 <= v <= 2026 and tuttu:
                vk = v // 10 * 10
                kohteet.append(("hitit-biisit", ["suomi", f"suomi-{vk}", f"v-{vk}"]))
            for l, t in kohteet:
                r = IX[l].get(k) or IX[l].get(av(nimi))
                if r and l == "hitit-biisit":
                    vanhin = min([int(x[6:]) for x in r["t"] if re.match(r"suomi-\d", x)] or [9999])
                    if vk >= vanhin or kk != "fi" and vanhin == 9999:      # ulkomainen hitti pysyy ulkomaisena
                        continue
                if r:
                    if set(t) - r["t"] - {"suomeksi" if "englanniksi" in r["t"] else "", "englanniksi" if "suomeksi" in r["t"] else ""}:
                        t = sorted(set(t) - r["t"] - ({"suomeksi", "englanniksi"} if r["t"] & {"suomeksi", "englanniksi"} else set()))
                        x = lisaa[l].setdefault(av(r["n"]), {"n": r["n"], "sijalle": 0, "t": [], "vanha": 1})
                        x["t"] = sorted({*x["t"], *t})
                    continue
                if "(" in nimi and (PERUS(nimi) in IX[l] or PERUS(nimi) in SIJA or PERUS(nimi) in B and PERUS(nimi) != k):
                    continue
                r = TIIVIS[l].get(SAMA(k)) if len(k) > 5 else None
                if r and min(abs(len(k.replace(" ", "")) - len(a.replace(" ", ""))) for a in r["a"] if SAMA(a) == SAMA(k)) > 1:
                    r = None
                if r:
                    if k.replace(" ", "") not in {a.replace(" ", "") for a in r["a"]}:
                        alias[l][r["n"]].add(nimi)
                    continue
                if paa != k and paa in B:       # saman artistin toinen kirjoitusasu
                    x = lisaa[l].get(paa)
                    if x:
                        x.setdefault("a", []).append(nimi)
                    continue
                N = len(YL[l])
                s = K["sija"].get(k)
                paasija = SIJA.get(k, SIJA.get(av(nimi)))
                f = min(.97, osuus)
                if paasija is not None and l != "hitit-biisit":     # tuttu nimi jo päälistalla
                    f = min(f, paasija / 49934 if not l.startswith("perinne") else (f + paasija / 49934) / 2)
                s = max(1, int(s * N / 49934)) if s else int(f * N)
                x = lisaa[l].setdefault(av(nimi), {"n": nimi, "sijalle": s, "t": []})
                x["sijalle"] = min(x["sijalle"], s)
                x["t"] = sorted({*x["t"], *t})
                if l == "perinne-biisit-fi":
                    uusia += 1
                    nimia.append((nimi, kk, b["r"], b["kok"], b["single"], v or b.get("dv")))
                vuosia += l == "hitit-biisit"
        raportti.append((n, len(B), uusia, vuosia, nimia))
    ulos = {"lisaa": {}, "alias": {l: {n: sorted(a) for n, a in v.items()} for l, v in alias.items()}}
    for l, v in lisaa.items():
        rivit = []
        for x in v.values():
            r = {"n": x["n"]}
            if not x.get("vanha"):
                r["sijalle"] = x["sijalle"]
            if x.get("a"):
                r["a"] = sorted(set(x["a"]))
            if x["t"]:
                r["t"] = x["t"]
            rivit.append(r)
        ulos["lisaa"][l] = rivit
    pois = {l: sorted({IX[l][a]["n"] for a in K["vieras"] if a in IX[l]}) for l in YL}
    ulos["pois"] = {l: v for l, v in pois.items() if v}
    vali = ULOS.with_suffix(".tmp")
    vali.write_text(json.dumps(ulos, ensure_ascii=False, indent=0))
    vali.replace(ULOS)
    (VM / "raportti.json").write_text(json.dumps(raportti, ensure_ascii=False))
    for l, v in ulos["lisaa"].items():
        print(l, "uusia", sum("sijalle" in x for x in v), "tageja", sum("sijalle" not in x for x in v), "aliaksia", len(alias[l]), "pois", len(ulos["pois"].get(l, [])))


if __name__ == "__main__":
    globals()[sys.argv[1]]()
