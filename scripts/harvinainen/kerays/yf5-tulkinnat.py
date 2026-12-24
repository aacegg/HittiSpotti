"""Tulkinta-aukot: hakee pelin muista biisilistoista ne, joiden nimi osuu kysymyksen laveampaan sanasääntöön.
Ennen: kerays/yf5-dump.py. Ajo: python3 kerays/yf5-tulkinnat.py [nayta [kysymys-regex] [n]]"""
import json, re, pickle, sys, bisect, unicodedata
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nimet import nrm
J = Path(__file__).resolve().parents[1]
QS, L = pickle.load(open(J / "valimuisti/yf5/L.pkl", "rb"))
Q = {q["id"]: q for q in QS}
the = lambda s: re.sub(r"^the ", "", s)
BIISI = [l for l in L if re.match(r"(biisit-|bm-|tutut-|nimet|r8-biisi|s8-biisi|perinne-(tangot|iskelma|fi|ulk|biisit)|hitit|laulut|euroviisut-kappaleet|kisat-vain|uudet-(kirjain|kaksi|vanha|kieli)|ulkom-(?!superb|rockh|kuol)|teema|tilanne|tapahtumat-(umk-b|emma-b)|r8-lastenlaulu|r8-joulu|klassinen-oscar)", l)]
UUSILISTAT = {"laulut-elo-disney", "laulut-elo-musikaali"}

def kartta(a, b):
    """Suosion kuvaus asteikolta a asteikolle b yhteisten nimien järjestyksen mukaan."""
    y = [n for n in a if n in b]
    A, B = sorted(a[n] for n in y), sorted(b[n] for n in y)
    if len(y) < 15:
        return None
    def f(x):
        i = bisect.bisect_left(A, x)
        if i <= 0: return B[0] * 0.98
        if i >= len(A): return B[-1]
        t = (x - A[i-1]) / ((A[i] - A[i-1]) or 1)
        return B[i-1] + t * (B[i] - B[i-1])
    return f

popit = {l: {nrm(r[0]): r[1] for r in L[l]} for l in BIISI}
G = dict(popit["hitit-biisit"])
for l in ["perinne-biisit-fi", "ulkom-popbiisi", "ulkom-rockbiisi", "ulkom-usa-biisi", "ulkom-brittibiisi", "perinne-biisit-ulk", "uudet-vanha-fi", "uudet-vanha-ulk", "nimet2-biisit", "nimet-biisit"] + sorted(BIISI, key=lambda l: -len(L[l])):
    if l not in popit or l == "hitit-biisit": continue
    f = kartta(popit[l], {n: G[n] for n in popit[l] if n in G and n in popit["hitit-biisit"]})
    if not f: continue
    for n, p in popit[l].items():
        G.setdefault(n, f(p))
NIMI, AL = {}, {}
FI, ULK = set(), set()
for l in BIISI:
    tyyppi = 1 if re.search(r"-fi$|-fi-|^biisit-(?!abba|queen|the-beat)|^perinne-(tangot|iskelma)", l) else 2 if re.search(r"^bm-|^ulkom-|-ulk$|-ulk-", l) else 0
    for n, p, tag, al in L[l]:
        k = nrm(n)
        if not k: continue
        if k not in NIMI or n.count("(") < NIMI[k].count("("): NIMI.setdefault(k, n)
        AL.setdefault(k, set()).update(al)
        if tyyppi == 1 or any(t.startswith("suomi-") for t in tag): FI.add(k)
        if tyyppi == 2 or any(t.startswith("ulko-") for t in tag): ULK.add(k)

def siisti(n):
    s = n.lower().replace("ø", "ö")
    s = "".join(c if c in "åäö" else "".join(d for d in unicodedata.normalize("NFD", c) if not "\u0300" <= d <= "\u036f") for c in unicodedata.normalize("NFC", s))
    return re.sub(r"[’'‘`´ʼ]", "", s)
def sanat(n):
    # we're -> were ja we: supistuksen perusosa kelpaa omana sananaan
    lisa = re.findall(r"\b(we|you|he|she|it|they|i|that|who|what|there|here)(?=[’'‘`´ʼ](?:re|ll|d|ve|s|m)\b)", n.lower())
    return [w for w in re.split(r"[^a-z0-9åäöß]+", siisti(n)) if w] + lisa
def tee(s):
    s = siisti(s.strip().strip('"'))
    s = re.sub(r"[^a-z0-9åäöß*# ]+", " ", s).strip()
    return re.compile("^" + "".join(".*" if c == "*" else r"\d+" if c == "#" else re.escape(c) for c in s) + "$") if s else None
def nimisanat(l):
    if (J / f"kerays/yf5-{l}.txt").exists():
        w = {siisti(x) for x in re.split(r"[\s,;]+", (J / f"kerays/yf5-{l}.txt").read_text())}
    elif l in L: w = {siisti(r[0]) if nrm(r[0]) == a else a for r in L[l] for a in r[3] | {nrm(r[0])} if " " not in a and len(a) > 2}
    else: return set()
    if l in ("paikat-nainen", "paikat-mies", "nimet-naiset", "nimet-miehet"):
        w = {x for x in w if len(x) > 2}
        w |= {x + p for x in w for p in ("n", "in", "lle", "lla", "s", "sta")}
    return w - {""}
def saanto(t):
    plus, miinus, lauseet, missa = {"": [], "fi": [], "en": []}, [], [], None
    for o in re.split(r"\s*,\s*", t.strip()):
        kohde = plus[""]
        if o[:3] in ("fi:", "en:"): kohde, o = plus[o[:2]], o[3:]
        o = re.sub(r"\s*\((sv|fr|da|es|it)\)", "", o)
        if o.startswith("-"): kohde, o = miinus, o[1:]
        if not o.strip(): continue
        if o.startswith("@"):
            plus["lista"] = plus.get("lista", set()) | nimisanat(o[1:]); continue
        if o.startswith("re:"): lauseet.append((False, re.compile(o[3:]))); continue
        if " " in o.strip().strip('"'):
            lauseet.append((kohde is miinus, " " + re.sub(r"[^a-z0-9åäöß]+", " ", siisti(o)).strip() + " "))
        elif tee(o): kohde.append(tee(o))
    return plus, miinus, lauseet
def yhdista(rs): return re.compile("|".join("(?:%s)" % r.pattern for r in rs)) if rs else re.compile(r"(?!x)x")
SANAT = {k: sanat(n) for k, n in NIMI.items()}
VOC = {w for ws in SANAT.values() for w in ws}
HAKEM = {}
for _k, _ws in SANAT.items():
    for _x in _ws: HAKEM.setdefault(_x, set()).add(_k)
def osuvat(t):
    plus, miinus, lauseet = saanto(t)
    p, f, e, m = (yhdista(x) for x in (plus[""], plus["fi"], plus["en"], miinus))
    kaikki = VOC
    lista = plus.get("lista", set())
    tarkat = {x for x in (siisti(o.strip()) for o in t.split(",")) if x and re.fullmatch(r"[a-z0-9åäöß]+", x)}
    miinustarkat = {siisti(o.strip()[1:]) for o in t.split(",") if o.strip().startswith("-") and "*" not in o}
    ok = {w for w in kaikki if ((p.match(w) or w in lista) and not m.match(w)) or (w in tarkat and w not in miinustarkat)}
    okf, oke = {w for w in kaikki if f.match(w)}, {w for w in kaikki if e.match(w)}
    out = {}
    ehd = {k for w in ok | okf | oke for k in HAKEM[w]}
    for x, s in lauseet:
        if x: continue
        if isinstance(s, str): ehd |= set.intersection(*(HAKEM.get(w, set()) for w in s.split())) if s.split() else set()
        else: ehd |= {k for k in SANAT if s.search(NIMI[k].lower().replace("'", ""))}
    for k in ehd:
        ws = SANAT[k]
        if not KELPO[k]: continue
        j = " " + " ".join(ws) + " "
        if any(x and s in j for x, s in lauseet): continue
        if any(not x and (s in j if isinstance(s, str) else s.search(NIMI[k].lower().replace("'", ""))) for x, s in lauseet): out[k] = "lause"; continue
        o = [w for w in ws if w in ok or (w in okf and suomea(k)) or (w in oke and not suomea(k))]
        if o:
            out[k] = o[0]
    return out

ROSKA = re.compile(r" / |/|mash.?up|session|remaster|medley|\.com|commentary|interview| = | x |rehearsal|audition|live at|instrumental", re.I)
ENGL = set("the you to and of in my i it is for with on be let love give tell your are im dont a that this what when all we she he no not up down out get got can have do was were so come like from by if one never i'll youre will take make time girl boy baby night heart want know".split())
SUOMI = re.compile(r"[äö]|(ssa|sta|lla|lta|lle|aa|ii|uu|nen|ista|kaa|oo|ee|kin|ko)$")
suomea = lambda k: k in FI and not (k in ULK and not any(SUOMI.search(w) for w in SANAT[k])) and not any(w in ENGL and w not in ("a", "on", "me", "no", "so") for w in SANAT[k])

KELPO = {k: not ROSKA.search(NIMI[k]) and len(NIMI[k]) <= 70 for k in SANAT}

def saannot(polut):
    S = {}
    for p in polut:
        for r in p.read_text().split("\n"):
            m = re.match(r"([a-z0-9-]+): *(\S.*)$", r)
            if m and not r.startswith("#"): S[m[1]] = S.get(m[1], "") + ", " + m[2]
    return list(S.items())
LASTEN = {nrm(r[0]) for r in L["laulut-lasten"]}
RAJAUS = {"nimet-sina": suomea, "nimet-mina": suomea, "r8-lastenlaulu-elain": lambda k: k in LASTEN,
          "nimet-me": lambda k: any(w in ENGL - {"me", "a", "on", "no", "so", "come", "to"} for w in SANAT[k])}
def puuttuvat(qid, osumat):
    if qid in RAJAUS: osumat = {k: v for k, v in osumat.items() if RAJAUS[qid](k)}
    q = Q[qid]; tag = [g for g in q["e"].get("t", [])]
    lista = L[q["l"]]
    sopii = {the(a) for n, p, t, al in lista if all(set(g) & t for g in tag) for a in al | {nrm(n)}}
    return [k for k in osumat if the(k) not in sopii and k in G]
def sijoitus(lid):
    """Biisin sija koko listalla sen mukaan, missä yhteiset biisit ovat."""
    a = {the(nrm(r[0])): r[1] for r in L[lid]}
    f = kartta({k: G[k] for k in G if k in a}, a)
    jono = sorted((-r[1] for r in L[lid]))
    return lambda k: max(3, bisect.bisect_left(jono, -f(G[k]))) if f and k in G else len(jono) * 3 // 4
MAAR = {}
# Muotoon perustuvat kysymykset: ehto lasketaan nimestä ilman sulkuja
def _paljas(k): return re.sub(r"\s*[(\[].*?[)\]]", "", NIMI[k]).strip() or NIMI[k]
def _w(k): return nrm(_paljas(k)).split()
def _raaka(k): return re.sub(r"[’‘`´ʼ]", "'", _paljas(k).lower())
def _toisto(k):
    w = [x for x in _w(k) if len(x) > 1 and x not in {"the", "you", "to", "of", "and", "ja", "in", "on", "is", "it", "me", "my", "we", "be", "so", "do", "de", "la", "le", "a", "i", "er", "die", "der", "en", "et", "mun", "sun", "no"}]
    return len(set(w)) < len(w)
_alku = lambda *a: (lambda k: re.match(r"(%s)\b" % "|".join(a), _raaka(k)))
_kirj = lambda c, kieli: (lambda k: k in kieli and k not in (ULK if kieli is FI else FI) and nrm(_paljas(k))[:1] == c)
LUOKAT = {"nimet-yksisana": lambda k: len(_w(k)) == 1, "r8-biisi-lyhyt": lambda k: 0 < len(re.sub(r"[^a-z0-9]", "", nrm(_paljas(k)))) <= 4,
          "r8-biisi-viisi-sanaa": lambda k: len(_w(k)) >= 5, "r8-biisi-toisto": _toisto,
          "s8-biisi-alku-i": _alku("i"), "s8-biisi-alku-the": _alku("the"), "s8-biisi-alku-you": _alku("you"), "s8-biisi-alku-my": _alku("my"),
          "s8-biisi-alku-love": _alku("love"), "s8-biisi-alku-we": _alku("we"),
          "s8-biisi-alku-ei-en": lambda k: k in FI and _alku("ei", "en")(k) and suomea(k), "s8-biisi-alku-ma": lambda k: k in FI and _alku("mä", "minä", "mää")(k),
          "s8-biisi-alku-sa": lambda k: k in FI and _alku("sä", "sinä", "sää")(k),
          "uudet-fi-kaksi-sanaa": lambda k: k in FI and k not in ULK and len(_w(k)) == 2, "uudet-ulk-kaksi-sanaa": lambda k: k in ULK and k not in FI and len(_w(k)) == 2}
for q in Q.values():
    if re.match(r"(uudet|s8|r8)-(biisi-)?(fi|ulk)-(biisi-)?[a-z]$", q["id"]): LUOKAT[q["id"]] = _kirj(q["id"][-1], FI if "-fi-" in q["id"] else ULK)
def luokan_puuttuvat(qid, raja=60000):
    karki = KARKI[:raja]
    return puuttuvat(qid, {k: 1 for k in karki if not ROSKA.search(NIMI[k]) and len(NIMI[k]) <= 60 and LUOKAT[qid](k)})
KARKI = sorted((k for k in G if k in NIMI), key=lambda k: -G[k])
def rivit(qid, ks, sij):
    tagit = [g[0] for g in Q[qid]["e"].get("t", [])]
    out = []
    for k in ks:
        r = {"n": NIMI[k], "sijalle": sij(k)}
        a = sorted(x for x in AL[k] if x != k and len(x) > 2)[:8]
        if a: r["a"] = a
        if tagit: r["t"] = tagit
        out.append(r)
    return out
def tallenna():
    import importlib.util
    ulos = {"lisaa": {}, "alias": {}, "teksti": {}}
    for qid, t in saannot(sorted((J / "kerays").glob("yf5-saannot*.txt"))):
        if qid not in Q: print("??", qid); continue
        ks = puuttuvat(qid, osuvat(t)); lid = Q[qid]["l"]
        MAAR[qid] = len(ks)
        ulos["lisaa"].setdefault(lid, []).extend(rivit(qid, ks, sijoitus(lid)))
    for qid in LUOKAT:
        if qid not in Q: continue
        ks = luokan_puuttuvat(qid); lid = Q[qid]["l"]; MAAR[qid] = len(ks)
        rr = rivit(qid, ks, sijoitus(lid))
        if Q[qid]["e"].get("a"):
            for r, k in zip(rr, ks): r["n"] = _paljas(k); r["a"] = sorted({*r.get("a", []), k})
        ulos["lisaa"].setdefault(lid, []).extend(rr)
    kasin = J / "kerays/yf5-kasin.json"
    if kasin.exists():
        d = json.loads(kasin.read_text())
        for l, r in d.get("lisaa", {}).items(): ulos["lisaa"].setdefault(l, []).extend(r)
        for av in ("alias", "teksti", "pois", "tagi_pois"): ulos.setdefault(av, {}).update(d.get(av, {}))
    # sama biisi samalla listalla kerran, tagit yhteen
    for l, r in ulos["lisaa"].items():
        m = {}
        for x in r:
            y = m.setdefault(nrm(x["n"]), x)
            if y is not x: y["t"] = sorted({*y.get("t", []), *x.get("t", [])}); y["a"] = sorted({*y.get("a", []), *x.get("a", [])}); y["sijalle"] = min(y["sijalle"], x["sijalle"])
        ulos["lisaa"][l] = list(m.values())
    tmp = J / "valimuisti/yf5/tulos.json"
    tmp.write_text(json.dumps(ulos, ensure_ascii=False, indent=0)); json.loads(tmp.read_text())
    tmp.replace(J / "data/korjaukset/yf5-tulkinnat.json")
    (J / "valimuisti/yf5/maarat.json").write_text(json.dumps(MAAR))
    print(sum(len(r) for r in ulos["lisaa"].values()), "riviä")

if __name__ == "__main__" and sys.argv[1:] == ["luokat"]:
    for qid in LUOKAT:
        ks = luokan_puuttuvat(qid) if qid in Q else []
        print(qid, len(L[Q[qid]["l"]]) if qid in Q else "??", len(ks), "; ".join(NIMI[k][:30] for k in ks[:14]))
if __name__ == "__main__" and sys.argv[1:] == ["tallenna"]: tallenna()
if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "nayta":
    rx = re.compile(sys.argv[2] if len(sys.argv) > 2 else "."); n = int(sys.argv[3]) if len(sys.argv) > 3 else 25
    for qid, t in saannot(sorted((J / "kerays").glob("yf5-saannot*.txt"))):
        if not rx.search(qid): continue
        o = osuvat(t); u = sorted(puuttuvat(qid, o), key=lambda k: -G.get(k, 0))
        from collections import Counter
        c = Counter(o[k] for k in u)
        print(f"## {qid} {len(o)} puuttuu {len(u)} | {dict(c.most_common(30))}\n   " + "; ".join(NIMI[k][:32] for k in u[:n]))
