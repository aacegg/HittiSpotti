"""Tekee data/korjaukset/x2-tarkistus.json: käsin löydetyt virheet (KASIN), kaksoiskappaleet ja rumat nimet."""
import json, re, collections
from importlib.machinery import SourceFileLoader
from pathlib import Path
H = Path(__file__).parent
m = SourceFileLoader("x2t", str(H / "x2-tarkistus.py")).load_module()
K = json.loads((H / "x2-kasin.json").read_text()) if (H / "x2-kasin.json").exists() else {}
ULOS = {k: collections.defaultdict(dict if k in ("alias", "tagi_pois") else list) for k in ("lisaa", "alias", "pois", "tagi_pois")}
ART = re.compile(r"^(biisit|bm|tutut)-(?!yo$ )")
BIISI = re.compile(r"^(nimet2?-biisit|hitit-biisit|perinne-(biisit-(fi|ulk)|iskelma|tangot|fi-|ulk-)|r8-biisi|s8-biisi|ulkom-(?!superbowl|rockhall|kuolleet|grammy)|uudet-(kirjain|kaksisanaa|vanha|kieli)|suomi-ykkossinglet|kisat-vainelamaa|teema-|tilanne-|laulut-|r8-joul|r8-last|tapahtumat-emma-biisit|tapahtumat-umk-biisit)")
FI = re.compile(r"^(biisit-(?!abba|queen|the-beatles|the-rasmus|him|lordi|nightwish|sunrise)|perinne-(fi|iskelma|biisit-fi)|uudet-(kirjain|kaksisanaa|vanha)-fi)")
V = r"(remix|rmx|remaster(ed)?|mix|edit|dub|demo|instrumental|instrumentaali|karaoke|acoustic|akustinen|unplugged|mono|stereo|version|versio|albumiversio|live|undubbed|backing track|rerecorded|re-?recorded|extended|clean|explicit|take \d+.*|reconstruction|remake|revamped|alasti-klubi|suomilove|unitas sigma)"
SUL = rf"[\(\[][^\(\)\[\]]*\b{V}[\)\]]|[\(\[](live(?= (at|in|from|on|19|20))|take \d|remaster|feat\.?|ft\.|featuring|original mix|radio edit|b-side|backing track|vain elämää|tv-ohjelmasta|alasti|made in hong kong|avicii vs)\b[^\(\)\[\]]*[\)\]]|[\(\[]\s*from [\"“][^\)\]]*[\)\]]"
JUNK = re.compile(rf"\s*({SUL})\s*|\s+[-–/]\s+[^-–/]*\b(radio edit|remaster(ed)?( \d+)?|versio|version|live|remix|from the original motion picture.*)$|\s+feat\.\s.*$|\[[^\]]*\]", re.I)
KIEL = re.compile(r"\s+[-–]\s*(?=[A-ZÀ-Ž0-9]).*$|\s*\([^\)]*\)$")
nrm = m.nrm
VIERAS = re.compile(r"\b(the|of|you|your|me|i|i'm|i'll|is|to|my|in|on|a|an|and|love|don't|la|le|il|de|der|die|das|un|una|en|et|it|by|for|with|all|that|this|blue|rock|girl|man|she|he|we|when|what|go|no|non|je|che|mi|be|just|day|night|heart|dance|baby|du|och|jag|don|lady|woman|song|life|time|like|good|come|little|sweet)\b", re.I)
def siisti(n, l):
    s = JUNK.sub(" ", n)
    if not re.match(r"(nimet|r8|s8)", l) or True: s = re.sub(r"\s\((?!The |This |It )[^\)]*\bsong\)$", "", s)
    if s.count("(") != s.count(")") or s.count("[") != s.count("]") or " )" in s: return n
    o = re.split(r"\s/\s", s)
    if len(o) > 1 and len({nrm(x) for x in o}) == 1: s = o[0]
    s = re.sub(r"\s+", " ", s).strip(" -–/")
    return s if len(s) > 1 and nrm(s) else n
korvaa = collections.defaultdict(dict)      # lista -> poistettu nimi -> nimi, joka jää
n0 = lambda s: " ".join(re.sub(r"[^\w]+", " ", s.lower()).split())
tilasto = collections.Counter(); naytteet = collections.defaultdict(list)
for l in m.LISTAT:
    art, biisi = bool(ART.match(l)), bool(BIISI.match(l))
    if not (art or biisi): continue
    R = m.lista(l); nimi = {nrm(r["n"]): r for r in R}; uudet = {}; poistetut = set()
    OHITA = {nrm(x) for x in ("Pariisi – Barcelona", "Kesä -95")}      # suffiksi kuuluu nimeen
    kasin = OHITA | {nrm(x) for x in K.get("pois", {}).get(l, [])} | {nrm(x) for x in K.get("alias", {}).get(l, {})}
    for i, r in enumerate(R):
        n = r["n"]; a = nrm(n)
        if a in kasin or a in poistetut: continue
        if l == "hitit-biisit" and "taylor" in n.lower(): continue
        s = siisti(n, l); kielinen = False
        if s == n and FI.match(l):
            t = KIEL.sub("", n).strip()
            # vieraskielinen alkuperäisnimi: "Olen suomalainen (L'italiano)"
            if t != n and len(t) > 2 and (nrm(t) in nimi or (re.search(r"\s[-–]", n) and VIERAS.search(n[len(t):]) and "/" not in n)): s = t; kielinen = True
        b = nrm(s)
        if b == a or not b: continue
        if b in nimi and b not in poistetut:
            k = nimi[b]
            if k is r: continue
            lt, rt = set(k["t"].split()), set(r["t"].split())
            if ((l != "hitit-biisit" and not l.startswith("nimet")) or "vain elämää" in n.lower()) and rt - lt:
                ULOS["lisaa"][l].append({"n": k["n"], "a": [], "t": sorted(rt - lt)})
            ULOS["alias"][l].setdefault(k["n"], []).extend(sorted(r["a"] - k["a"]))
            tilasto["yhdistetty"] += 1; laji = "Y"; korvaa[l][n0(n)] = k["n"]
        elif b in uudet:
            uudet[b]["a"] = sorted({*uudet[b]["a"], *r["a"]}); uudet[b]["t"] = sorted({*uudet[b]["t"], *r["t"].split()}) if l != "hitit-biisit" else uudet[b]["t"]
            tilasto["yhdistetty"] += 1; laji = "Y"
        elif re.match(r"(nimet|r8-biisi|s8-biisi|r8-joul|r8-last)", l): continue
        else:
            uudet[b] = {"n": s, "sijalle": i, "a": sorted(r["a"]), "t": r["t"].split()}
            tilasto["siistitty"] += 1; laji = "S"
        naytteet[laji + ("k" if kielinen else "")].append(f"{l}: {n} => {s}")
        ULOS["pois"][l].append(n); poistetut.add(a)
    ULOS["lisaa"][l].extend(uudet.values())
    ryhma = {}
    KARKI = {id(r): i for i, r in enumerate(R)}
    for r in R if art else R[:3000]:
        n = r["n"]
        if nrm(n) in poistetut or n in ULOS["pois"][l] or nrm(n) in kasin or n in K.get("tagi_pois", {}).get(l, {}): continue
        b = nrm(re.sub(r"^\([^\)]*\)\s*|\s*\([^\)]*\)$", "", n)) or nrm(n)
        if len(b) < 2 or (b in uudet and b != nrm(n)): continue
        if b not in ryhma: ryhma[b] = r; continue
        k = ryhma[b]
        if nrm(k["n"]) != b and nrm(n) != b and not art: continue      # kumpikaan ei ole perusnimi
        rt = set(r["t"].split()) - set(k["t"].split())
        if rt and (l == "hitit-biisit" or l.startswith(("nimet", "euroviisut"))): continue
        if l.startswith("euroviisut"): continue
        if nrm(k["n"]) != b and nrm(n) == b and KARKI[id(k)] > 400:     # siisti nimi jää, jos ero ei näy pisteissä
            if k["n"] in ULOS["alias"][l]: ULOS["alias"][l].setdefault(n, []).extend(ULOS["alias"][l].pop(k["n"]))
            if any(x["n"] == k["n"] for x in ULOS["lisaa"][l]): continue
            rt = set(k["t"].split()) - set(r["t"].split()); ryhma[b] = r; r, k = k, r; n = r["n"]
            if rt and (l == "hitit-biisit" or l.startswith("nimet")): ryhma[b] = r; continue
        if rt: ULOS["lisaa"][l].append({"n": k["n"], "a": [], "t": sorted(rt)})
        ULOS["alias"][l].setdefault(k["n"], []).extend(sorted(r["a"] - k["a"]))
        korvaa[l][n0(n)] = k["n"]
        ULOS["pois"][l].append(n); tilasto["ryhma"] += 1; naytteet["R"].append(f"{l}: {n} => {k['n']}")
# Ketjut: jos kohde on itsekin poistettu, siirrytään sen korvaajaan.
def lopullinen(l, n):
    nahty = set()
    while n0(n) in korvaa[l] and n0(n) not in nahty: nahty.add(n0(n)); n = korvaa[l][n0(n)]
    return n
for l in list(ULOS["pois"]):
    P = {n0(n) for n in ULOS["pois"][l]}
    uusi = {}
    for n, y in ULOS["alias"][l].items():
        t = lopullinen(l, n); uusi.setdefault(t, []).extend(y if t == n else [*y, nrm(n)])
    ULOS["alias"][l] = uusi
    for x in ULOS["lisaa"][l]: 
        t = lopullinen(l, x["n"])
        if n0(t) != n0(x["n"]): x["n"] = t
    lis = {n0(x["n"]) for x in ULOS["lisaa"][l]}
    # siisti nimi on jo listalla toisella kirjoitusasulla: sitä ei poisteta
    ULOS["pois"][l] = [n for n in ULOS["pois"][l] if not (n0(n) in lis and n0(n) not in korvaa[l]) and n0(lopullinen(l, n)) != n0(n) or n0(n) not in lis and n0(n) not in {n0(z) for z in uusi}]
# käsin tehdyt
for k, d in K.items():
    for l, x in d.items():
        if isinstance(x, list): ULOS[k][l].extend(x)
        else:
            for n, y in x.items(): ULOS[k][l].setdefault(n, []).extend(y)
ulos = {k: {l: x for l, x in d.items() if x} for k, d in ULOS.items()}
ulos["alias"] = {l: {n: y for n, y in x.items() if y} for l, x in ulos["alias"].items()}
(H.parent / "data/korjaukset/x2-tarkistus.json").write_text(json.dumps(ulos, ensure_ascii=False, indent=0))
# tarkistus
virheet = 0
for k in ("alias", "pois", "tagi_pois"):
    for l, x in ulos[k].items():
        N = {nrm(r["n"]) for r in m.lista(l)} | {nrm(y["n"]) for y in ulos["lisaa"].get(l, [])}
        for n in x:
            if nrm(n) not in N: print("EI LISTALLA", k, l, n); virheet += 1
print(dict(tilasto), {k: sum(len(x) for x in d.values()) for k, d in ulos.items()}, "virheitä", virheet)
Path("/tmp/claude-0/-home-user-SongSpot-Suomi/96556ecd-0c1a-595e-80ac-8d4708c2d4f5/scratchpad/nayte.json").write_text(json.dumps(naytteet, ensure_ascii=False)) if Path("/tmp/claude-0/-home-user-SongSpot-Suomi/96556ecd-0c1a-595e-80ac-8d4708c2d4f5/scratchpad").exists() else None
