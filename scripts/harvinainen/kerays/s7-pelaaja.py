"""s7-pelaaja: tavallisen pelaajan vastauksista tehdyt korjaukset.

    python3 scripts/harvinainen/kerays/s7-pelaaja.py <työhakemisto>

Työhakemistossa: nosta.json (kokeiltujen vastausten sijat), dup.json (tuttu alias, jonka
samanniminen tuntematon vastaus varastaa), aalias.json (nimet ilman a-artikkelia),
kputtuu.json (HittiSpotin suomalaiset biisit, jotka puuttuvat suomibiiseistä).
Suosio annetaan keruun omalla asteikolla: se luetaan naapurin raakasuosiosta.
"""
import json, sys, re, glob, os
from bisect import bisect_left
from pathlib import Path
from collections import defaultdict
T = Path(sys.argv[1]); HAK = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HAK), str(T)]
from nimet import nrm
from raaka import kopio      # lukee pelin kopion, johon s1-s3 on lisätty (base/)
Q = json.load(open(T / "base/kysymykset.json"))["kysymykset"]
QI = {q["id"]: q for q in Q}
LAULU = re.compile(r"^(hitit-biisit|nimet2?-biisit|perinne-(?!tangokun)|ulkom-(.*biisi|espanj.*|grammy)$|uudet-(kirjain|kaksi|vanha)|(biisit|bm|tutut)-|kisat-vainelamaa-biisi|euroviisut-kappaleet|tapahtumat-(umk|emma)-biisit)")
the = lambda s: re.sub(r"^the ", "", s)
rivit = {}
def lista(l):
    if l not in rivit: rivit[l] = kopio(l)
    return rivit[l]
LISTAT = {q["l"] for q in Q}
RAW = json.load(open(T / "base/raw.json"))
def tayttaa(r, e):
    t = r[4].split()
    if any(not any(x in t for x in g) for g in e.get("t", [])): return False
    n = nrm(r[2])
    return (not e.get("a") or the(n).startswith(e["a"])) and (not e.get("s") or e["s"] in n)
sop = {}
def sopivat(qid):
    if qid not in sop: q = QI[qid]; sop[qid] = [r for r in lista(q["l"]) if tayttaa(r, q["e"])]
    return sop[qid]
def raw(l, rs, sija):
    """Raakasuosio, jolla uusi vastaus asettuu rivien rs sijalle sija."""
    v = []
    for r in rs[max(0, sija - 2):sija + 6]:
        x = RAW[l].get(nrm(r[2]))
        if x is not None: v.append(float(x))
    if not v: return None
    v.sort(); return v[len(v) // 2]
suosio, lisaa, alias, pois = defaultdict(dict), defaultdict(dict), defaultdict(lambda: defaultdict(set)), defaultdict(set)
nimet = {}
def nimio(l):
    if l not in nimet: nimet[l] = {nrm(r[2]): r for r in reversed(lista(l))}
    return nimet[l]
def nosta(l, nimi, s, pakko=False):
    if s is None: return
    nyt = RAW[l].get(nrm(nimi))
    if nyt is not None and float(nyt) >= s: return
    suosio[l][nimi] = round(max(s, suosio[l].get(nimi, 0)), 3)
def lis(l, n, sija=None, t=(), a=()):
    x = lisaa[l].setdefault(n, {"n": n})
    if sija is not None: x["sijalle"] = sija
    if t: x["t"] = sorted({*x.get("t", []), *t})
    if a: x["a"] = sorted({*x.get("a", []), *a})

# 1. Tuttu alias, jonka tuntematon samanniminen varastaa: samalle tasolle.
EI = set("""Davy Jones|Satoshi|H.E.R.|LP|Margaret|Boy|BoBo|The System|JBJ|Big Boss|Camille|Fabian|Bones|Robert Williams|Jack Frost|
Harry Crosby|Eino Rautavaara|LiSA|Emma Bunton|Bardot|Blunt|Angèle Van Laeken|West.|M.A.R.S.|Tero Vesterinen|Aavikko|Martti Servo & Napander|
Aika|lira|+suomi-iskelmä|The Chicken|anniskelualue""".replace("\n", "").split("|"))
for l, pieni, iso, sp, si in json.load(open(T / "dup.json")):
    if pieni in EI or re.match(r"^(r8-|sanat|laulut-|teema-|tilanne-|arki-(musiikkiel|musikaali|artistiel|tanssiel|tvoh)|levyt-sound|kisat-(festarit|keikkakal))", l): continue
    if l == "hitit-biisit" and not {t for t in nimio(l)[nrm(pieni)][4].split() if t[:2] == "v-"} & set(nimio(l)[nrm(iso)][4].split()): continue
    x = RAW[l].get(nrm(iso))
    x = float(x) if x is not None else raw(l, lista(l), si)
    if x: nosta(l, pieni, x)
# 2. Kokeillut vastaukset, joista tuttu vastaus sai liikaa pisteitä.
OUDOT = {nrm(x) for x in """isa;louna;lemonator;luonteri surf;faarao pirttikangas;aikamiehet;dirty loops;yrjänä;tundramatiikka;malla;kissa;
mikko mattila;the jam;jari perkiömäki;jukka hallikainen;antti huovila;matti mikkola;anne lainto;roy rogers;anni;lahti symphony orchestra;i love you""".replace("\n", "").split(";")}
for x in json.load(open(T / "nosta.json")):
    if x["tapa"] != "suora" or nrm(x["t"]) in OUDOT: continue
    f = x["ix"] / max(1, x["m"])
    if x["laulu"]:
        if x["p"] <= 74: continue
        koh = 90 + 150 * f if x["oma"] else 180 + 220 * f
        koh = min(koh, x["n"] * 0.3)
    else:
        if x["p"] <= 80 or re.match(r"^(biisit|bm|tutut|alb)-", x["l"]): continue
        koh = min(60 + 80 * f, x["n"] * 0.3)
    if x["sija"] <= koh * 1.25: continue
    nosta(x["l"], x["nimi"], raw(x["l"], sopivat(x["q"]), max(1, round(koh))))
# 3. Nimet ilman a-artikkelia.
for l, n, a in json.load(open(T / "aalias.json")):
    if re.search(r"\b(take|overdub)\b", n) or a in ("beginning", "teens", "star is born"): continue
    if LAULU.match(l) or l.startswith(("levyt-", "alb-")): alias[l][n].add(a)
# 4. HittiSpotin suomalaiset biisit, jotka puuttuvat suomibiiseistä.
GL = {"Rap": ("perinne-fi-rap", "g-rap"), "Pop": ("perinne-fi-pop", "g-pop"), "Rock": ("perinne-fi-rock", "g-rock"), "Iskelmä": ("perinne-iskelma", "g-iskelma")}
ENG = ("Danny Ocean", "Janji & Johnning", "Djvi", "Music Legends")
ENGLANTI = ("What Is My Name", "Fear No Man", "My love", "Catch the Game", "RICK ROSS", "Sky High", "Bad Piggies", "Everybody Falls", "Ms. Bad", "Sonic Youth", "Back on Track", "Heroes")
for s in json.load(open(T / "kputtuu.json")):
    if s["artist"] in ENG or s["title"] == "Ɐ": continue
    n = re.sub(r"\s*[\(\[](feat|bonus|radio|from).*?[\)\]]", "", s["title"], flags=re.I).strip()
    n = re.sub(r"\s*\[Bonus Track\]", "", n)
    sija = {1: 400, 2: 900, 3: 2500}.get(s["tier"], 6000)
    g = GL.get(s.get("g"))
    lis("perinne-biisit-fi", n, sija, ["suomalainen", "englanniksi" if s["title"].startswith(ENGLANTI) else "suomeksi"] + ([g[1]] if g else []))
    if g and nrm(n) not in nimio(g[0]): lis(g[0], n, sija // 3)
    if nrm(n)[:1] in "skmtphal" and nrm(n) not in nimio("uudet-kirjain-fi"): lis("uudet-kirjain-fi", n, sija)
# 5. Käsin tehdyt.
def osat(s):
    return [x.strip() for x in re.split(r";(?![^(]*\))", s) if x.strip()]
for rivi in open(Path(__file__).with_suffix(".txt"), encoding="utf8"):
    rivi = rivi.strip()
    if not rivi or rivi[0] == "#": continue
    k, loput = rivi.split(" ", 1); l, s = loput.split(": ", 1)
    if k in "NS":
        if l not in QI: print("kysymys puuttuu", l); continue
        lid = QI[l]["l"]; so = {nrm(r[2]) if k == "S" else the(nrm(r[2])): r for r in reversed(sopivat(l))}
        for o in osat(s):
            n, sija = o.rsplit("@", 1); r = so.get(nrm(n) if k == "S" else the(nrm(n)))
            if not r: print("ei löydy:", l, n); continue
            if k == "S": suosio[lid][r[2]] = raw(lid, sopivat(l), int(sija)); continue
            if sopivat(l).index(r) + 1 > int(sija): nosta(lid, r[2], raw(lid, sopivat(l), int(sija)), True)
    elif k == "L":
        for o in osat(s):
            m = re.match(r"^(.*?)(?:@(\d+))?(?: \{([^}]*)\})?(?: \(([^()]*)\))?$", o)
            if "@" not in o and "{" in o: m = re.match(r"^(.*)()? \{([^}]*)\}()?$", o)
            n, sija, t, a = m[1], m[2], (m[3] or "").split(), [x.strip() for x in (m[4] or "").split(",") if x.strip()]
            r = nimio(l).get(nrm(n))
            if not r and not sija: print("ei listalla:", l, n); continue
            if r and sija:
                if lista(l).index(r) + 1 > int(sija): nosta(l, r[2], raw(l, lista(l), int(sija)), True)
            if r and not t and not a: continue
            lis(l, r[2] if r else n, None if r else int(sija) - 1, t, a)
    elif k == "A":
        for o in osat(s):
            n, a = o.split(" = "); loytyi = 0
            for lid in ([x for x in LISTAT if LAULU.match(x)] if l == "*" else [l]):
                r = nimio(lid).get(nrm(n))
                if r:
                    loytyi += 1
                    alias[lid][r[2]] |= {x.strip() for x in a.split(",") if nrm(x) not in nimio(lid)}
            if not loytyi: print("alias, ei löydy:", l, n)
    elif k == "P":
        for o in osat(s):
            if nrm(o) in nimio(l): pois[l].add(nimio(l)[nrm(o)][2])
ulos = {"lisaa": {l: list(d.values()) for l, d in sorted(lisaa.items())},
        "alias": {l: {n: sorted(a) for n, a in d.items() if a} for l, d in sorted(alias.items())},
        "suosio": {l: d for l, d in sorted(suosio.items()) if d},
        "pois": {l: sorted(d) for l, d in sorted(pois.items())}}
ulos["alias"] = {l: d for l, d in ulos["alias"].items() if d}
json.dump(ulos, open(HAK / "data/korjaukset/s7-pelaaja.json", "w"), ensure_ascii=False, indent=0)
print({k: sum(len(x) for x in v.values()) for k, v in ulos.items()})
