# yh6: artistilistojen tarkistus (yf1–yf3:n artistit artistikysymyksiin).
# Käyttö: python3 yh6-artistit.py <vaihe>
import json, re, sys, unicodedata, collections
from pathlib import Path
T = Path(__file__).resolve().parent.parent
D = T / "valimuisti/peli2"
V = T / "valimuisti/yh6"
V.mkdir(exist_ok=True)

def lista(l):
    """kanoninen nimi -> {pop, t:set, al:set}"""
    p = D / l
    tied = sorted(p.glob("*.json")) if p.is_dir() else [D / f"{l}.json"]
    o = {}
    for f in tied:
        for r in json.loads(f.read_text()):
            x = o.setdefault(r[1], {"n": r[2], "pop": r[3], "t": set((r[4] or "").split()) if isinstance(r[4], str) else set(r[4]), "al": set()})
            x["al"].add(r[0])
    return {x["n"]: x for x in o.values()}

def artistit():
    """[(nimi, laatu, maa, tyylit, taso)]"""
    o = {}
    K = T / "kerays"
    for rv in (K / "yf1-suomirock.txt").read_text().splitlines():
        if rv.startswith("#") or "|" not in rv: continue
        a = [x.strip() for x in rv.split("|")]
        if "SKIP" in rv: continue
        o.setdefault(a[0], (a[2], "fi", a[1].split(), 1))
    for rv in (K / "yf2-iskelmarap.txt").read_text().splitlines():
        if rv.startswith("#") or "|" not in rv: continue
        a = [x.strip() for x in rv.split("|")]
        o.setdefault(a[0], (a[1], "fi", re.split(r"[ ,]+", a[2]) if len(a) > 2 else [], 1))
    for rv in (K / "yf3-artistit.txt").read_text().splitlines():
        if rv.startswith("#") or ":" not in rv: continue
        alku, nimet = rv.split(":", 1)
        a = alku.split()
        if len(a) < 4: print("??", rv[:80]); continue
        for n in nimet.split("|"):
            n = n.strip()
            if n: o.setdefault(n, ({"y": "yhtye", "n": "nainen", "m": "mies"}[a[0]], a[1], list(a[2]), int(a[3])))
    return o

sys.path.insert(0, str(T))
sys.path.insert(0, str(T / "kerays"))
from nimet import nrm  # noqa: E402
av = lambda n: re.sub(r"^the ", "", nrm(n))
_M = {}
def haku(l):
    """(alias -> rivi, sijajärjestys)"""
    if l not in _M:
        L = lista(l); al = {}
        for x in L.values():
            for a in x["al"]: al.setdefault(a, x)
        for x in L.values(): al[av(x["n"])] = x
        R = sorted(L.values(), key=lambda x: -x["pop"])
        for i, x in enumerate(R): x["i"] = i
        _M[l] = (al, R)
    return _M[l]

MAAT = {"us": "Q30", "gb": "Q145", "de": "Q183", "se": "Q34", "ca": "Q16", "fi": "Q33"}
YHT = {"Q215380", "Q105756498", "Q5741069", "Q9212979", "Q641066", "Q56816954", "Q216337", "Q109940", "Q281643", "Q2088357", "Q1229079", "Q742421", "Q207628", "Q106043376", "Q56816944", "Q7302866", "Q3873429", "Q27978206", "Q19464263", "Q20819922", "Q2491498", "Q10648343", "Q1400264"}
MUUS = set("Q639669 Q177220 Q488205 Q753110 Q2252262 Q130857 Q183945 Q36834 Q386854 Q855091 Q584301 Q486748 Q2865819 Q1259917 Q822146 Q158852 Q55960555 Q12800682 Q806349 Q1415090 Q3560496 Q5716684 Q245068 Q15981151 Q2643890 Q13219637 Q19723482 Q1198887 Q21680663 Q12377274 Q1075651 Q12902372 Q6168364 Q222344 Q1278335 Q1327329 Q1643514".split())

def wikidata():
    """nimi -> (qid, tiedot) vain, kun kohde on yksiselitteinen: laji, sukupuoli ja maa täsmäävät."""
    A = artistit()
    nim = json.loads((V / ("nimet2.json" if (V / "nimet2.json").exists() else "nimet.json")).read_text())
    wd = json.loads((V / "wd.json").read_text())
    o = {}
    for n, (laatu, maa, ty, taso) in A.items():
        n0 = re.sub(r" (FI|SE|UK|US|XX|DE|CA|AU|NO)$", "", n)
        ok = []
        for q in nim.get(n, []) or nim.get(re.sub(r" (FI|SE|UK|US|XX|DE|CA|AU|NO)$", "", n), []):
            x = wd.get(q)
            if not x: continue
            p31 = set(x.get("P31", []))
            mm = set(x.get("P27", []) + x.get("P495", []))
            if laatu.startswith("yhtye"):
                if "Q5" in p31 or not (p31 & YHT or x.get("P527") and x.get("P136")): continue
            else:
                if "Q5" not in p31 or not (set(x.get("P106", [])) & MUUS): continue
                s = {"mies": "Q6581097", "nainen": "Q6581072"}.get(laatu)
                if s and x.get("P21") and s not in x["P21"]: continue
            if mm:
                if maa in MAAT and MAAT[maa] not in mm: continue
                if maa == "xx" and "Q33" in mm: continue
            ok.append((x["s"], q))
        ok.sort(reverse=True)
        if ok and (len(ok) == 1 or ok[0][0] >= 3 * max(1, ok[1][0])):
            o[n] = (ok[0][1], wd[ok[0][1]])
    return o

# ------------------------------------------------------------------ kokoaminen
G = {"heavy": r"heavy metal", "metal": r"metal|metalcore|djent|grindcore|crossover thrash", "punk": r"punk|oi!", "hiphop": r"hip.?hop|\brap\b|trap music|drill music|crunk|grime",
     "hardrock": r"hard rock", "reggae": r"reggae\b|dancehall|\bska\b|rocksteady|\bdub\b", "disko": r"disco", "jazz": r"jazz|bebop|swing music", "soul": r"soul|motown",
     "rnb": r"rhythm and blues|r&b", "edm": r"electronic dance|house|trance|techno|eurodance|dubstep|drum and bass|hardstyle|electro house",
     "country": r"country", "rocknroll": r"rock and roll|rockabilly", "rock": r"rock|punk|metal|grunge", "pop": r"\bpop|synth-pop|europop", "eurodance": r"eurodance|euro house|italo dance",
     "iskelma": r"schlager|iskelm|tango", "death": r"death metal", "power": r"power metal", "black": r"black metal"}
EI_POP = {av_ for av_ in """trio toykeat;piirpauke;agit prop;hootenanny trio;cumulus;loituma;pekka simojoki;jaakko loytty;lenni kalle taipale;alivaltiosihteeri;souvarit;ella ja aleksi;sanna kurki suonio""".split(";")}
EI_TANSSI = set("seminaarinmaen mieslaulajat;faija;seitseman seinahullua veljesta;olli halonen;remonttimies;miska sebastian;linda lampenius".split(";"))
# Sama nimi on listalla toisen artistin aliaksena: tunnettu artisti saa oman rivin.
PAKKO = set("medina;miguel;hardy;gayle;griff;black;fletcher;spice;jj;james;meduza;maxwell;mario;tavares;sheppard;vines;lucas;meco;baby d;max;anders;hugo;loona;emma;sasha;nena".split(";"))
ETU_EI = re.compile(r" (FI|SE|UK|US|XX|DE|CA|AU|NO)$")
SOL = {"mies", "nainen", "henkilo"}
JA = re.compile(r"(^| )(ja|and|&|'n'|n'|’n’|n’|und|och|\+)( |$)", re.I)
# yf-listojen nimet, jotka eivät ole artisteja (katkelmia, levyn nimiä) tai eivät ole suomalaisia
OHITA = {av(x) for x in """Kikka Sirén;Amaranthe;Karjalan Sissit;Olavi Uusivirta & FI;Rähinä Live;Värttinä & co;Lauri;Mira;Ina;AK;Wil;Karma to Burn;Mustasch;Dead by April;Troy Donockley;Kiki;Karma;Kolme Naista;
Greta;Of Monsters;The Everly;Salt;Oak;Avril;Alessia;Alannah;Enrique;Gloria;Lukas;Engelbert;Melanie;Eagle-Eye;Aretha & George;Creedence;Jung;Emmy;Snap;Inner;Steel;Magic;Swedish;Marcus;
Ella Eronen;Georg Ots;Iina Kuustonen;Capella;Overground;Humlan Djojj;Jump In The Water;Justeeri;Prezioso;Cascade""".replace("\n", "").split(";")}

def muista(tiedosto, alku, loppu):
    t = (T / "kerays" / tiedosto).read_text()
    return t[t.index(alku):t.index(loppu)]

def deezervuodet():
    """nrm(nimi) -> {vuosikymmen: julkaisuja} yf1:n ja yf2:n levytiedoista (kokoelmat ja livet pois)"""
    KOK = re.compile(r"kootut|kokoelma|parhaat|hitit|suosik|collection|best of|greatest|\blive\b|kaikki|alkuper|klassik|muisto|vuodet|years|antolog|antholog|remaster|versio|deluxe|\d{4}\s*[-–]\s*\d{2,4}|juhla", re.I)
    o = collections.defaultdict(lambda: collections.Counter())
    for f in (T / "valimuisti/yf2").glob("alb-*.json"):
        try: d = json.loads(f.read_text())
        except ValueError: continue
        nahty = set()
        for x in d if isinstance(d, list) else []:
            if x.get("v") and x.get("lid") not in nahty and not KOK.search(x.get("al") or ""):
                nahty.add(x["lid"]); o[av(x["a"])][int(x["v"]) // 10 * 10] += 1
    idt = {}
    for rv in (T / "kerays/yf1-suomirock.txt").read_text().splitlines():
        a = [x.strip() for x in rv.split("|")]
        if len(a) > 4 and not rv.startswith("#"):
            for i in re.findall(r"\d+", a[4]): idt[i] = a[0]
    for rv in (T / "kerays/yf1-suomirock-id.txt").read_text().splitlines():
        x = re.match(r"([^#:]+):\s*(\d+)$", rv.strip())
        if x: idt[x[2]] = x[1]
    for i, n in idt.items():
        f = T / f"valimuisti/yf1/dz-{i}.json"
        if f.exists():
            for x in json.loads(f.read_text()):
                if x.get("v") and not KOK.search(x.get("al") or ""): o[av(n)][int(x["v"]) // 10 * 10] += 1
    return o

def vuosi(x, *p):
    for k in p:
        v = sorted(y[:4] for y in x.get(k, []) if re.match(r"\d{4}", y))
        if v: return int(v[0])

KAUP = {"helsinki": "k-helsinki", "tampere": "k-tampere", "pori": "k-pori", "turku": "k-turku", "espoo": "k-espoo", "vantaa": "k-vantaa", "oulu": "k-oulu", "lahti": "k-lahti", "jyvaskyla": "k-jyvaskyla",
        "kuopio": "k-kuopio", "vaasa": "k-vaasa", "seinajoki": "k-seinajoki", "kokkola": "k-kokkola", "lapua": "k-lapua", "kauhava": "k-kauhava", "joensuu": "k-joensuu", "lappeenranta": "k-lappeenranta", "kotka": "k-kotka", "kouvola": "k-kouvola", "rovaniemi": "k-rovaniemi", "mikkeli": "k-mikkeli"}
def wiki():
    """qid -> (kotikaupungit, [(alku, loppu)]) en.wikipedian tietolaatikosta"""
    p = V / "wiki.json"
    if not p.exists(): return {}
    puh = lambda t: re.sub(r"\[\[[^\]|]*\|", "", re.sub(r"<ref.*?(/>|</ref>)|<!--.*?-->", "", t, flags=re.S))
    o = {}
    for q, t in json.loads(p.read_text()).items():
        k = {}
        for a in ("origin", "birth_place", "years_active"):
            x = re.search(r"\|\s*%s\s*=[ \t]*(.*?)(?=\n\s*\||\n\}\})" % a, t, re.S)
            k[a] = puh(x[1]) if x else ""
        yk = lambda s: {v for c, v in KAUP.items() if re.search(r"\b%s\b" % c, nrm(s))}
        vali = []
        for a, b in re.findall(r"(\d{4})(?:s)?(?:\s*(?:[-–—]|&ndash;|\{\{(?:en)?dash\}\}|to|\{\{snd\}\})\s*(\d{4}|present|nykyään|ongoing|current|$|\n))?", k["years_active"]):
            vali.append((int(a), int(b) if b and b.isdigit() else 2026 if re.search(a + r"s?\s*(?:[-–—]|&ndash;|\{\{(?:en)?dash|\{\{snd)", k["years_active"]) else int(a), bool(b and b.isdigit())))
        o[q] = (yk(k["origin"]), yk(k["birth_place"]), vali)
    return o

def tosiasiat():
    WI = wiki()
    A = artistit(); W = wikidata()
    GN = json.loads((V / "genret.json").read_text())
    JAS = json.loads((V / "jasenet.json").read_text()) if (V / "jasenet.json").exists() else {}
    PA = json.loads((V / "paikat.json").read_text()) if (V / "paikat.json").exists() else {}
    dz = deezervuodet()
    BANDIT = set(json.loads((V / "bandit.json").read_text()))
    F = {}
    for n, (laatu, maa, ty, taso) in A.items():
        n0 = ETU_EI.sub("", n); loppu = n0 != n; k = av(n0)
        if not k or k in OHITA or k in F: continue
        w = W.get(n) if n not in EI_WD else None
        if loppu and not (w and " " in n0): continue
        f = {"n": n0, "laji": "yhtye" if laatu.startswith(("yhtye", "duo")) else laatu, "duo": "duo" in laatu, "suomi": maa == "fi", "maa": MAAT.get(maa), "ty": set(), "taso": taso, "wd": w and w[0]}
        T_ = {"rock": "rock", "pop": "pop", "metalli": "metal", "isk": "iskelma", "iskelma": "iskelma", "rap": "hiphop"} if maa == "fi" else {"R": "hiphop", "M": "metal", "H": "hardrock", "K": "rock", "P": "pop", "D": "disko", "G": "reggae", "C": "country", "S": "soul", "U": "eurodance"}
        f["yty"] = {T_[t] for t in ty if t in T_}
        f["dzn"] = dz.get(k, collections.Counter()); f["dz"] = {d for d, c in dz.get(k, {}).items()} if maa == "fi" else set()
        x = dict(w[1]) if w else {}
        x["P463"] = [q for q in x.get("P463", []) if q in BANDIT]
        f["x"] = x
        if w:
            gl = [GN.get(g, "").lower() for g in x.get("P136", [])]
            f["ty"] = {t for t, r in G.items() if any(re.search(r, g) for g in gl)}
            # tyyli vain, kun se on selvästi artistin lajia: vähintään 40 % Wikidatan tyyleistä
            f["vty"] = {t for t in f["ty"] if sum(bool(re.search(G[t], g)) for g in gl) >= 0.4 * len(gl)}
            m2 = [q for q in x.get("P27", []) + x.get("P495", []) if re.match(r"Q\d+$", q)]
            m2 = [{"Q756617": "Q35"}.get(q, q) for q in m2]
            if not f["maa"]: f["maa"] = m2[0] if len(set(m2)) == 1 else next((q for q in m2 if q in {"Q142", "Q38", "Q29", "Q20", "Q35", "Q27", "Q408"}), None)
            f["ty"] = f["vty"] | (f["ty"] & {"rock", "heavy", "death", "power", "black"}); f["amm"] = set(x.get("P106", [])); f["soi"] = set(x.get("P1303", []))
            if f["laji"] == "yhtye":
                f["per"] = vuosi(x, "P571", "P2031"); f["lop"] = vuosi(x, "P576", "P2032")
                p31 = set(x.get("P31", []))
                f["duo"] |= "Q9212979" in p31; f["trio"] = "Q281643" in p31 and not f["duo"]
                f["tytto"] = "Q641066" in p31; f["poika"] = "Q216337" in p31
                j = JAS.get(w[0], [])
                f["naislaulu"] = any(g == "Q6581072" and l for _, g, l in j)
            else:
                f["synt"] = min(x.get("P569", [""]))[:10]; f["kuol"] = min([d for d in x.get("P570", []) if re.match(r"\d{4}", d)] or [""])[:10]
                f["per"] = vuosi(x, "P2031"); f["lop"] = vuosi(x, "P2032")
            f["paikat"] = [PA[q] for q in x.get("P740" if f["laji"] == "yhtye" else "P19", []) if q in PA]
        f["wiki"] = WI.get(f["wd"]) if f["wd"] else None
        F[k] = f
    return F

ULOS = {"lisaa": collections.defaultdict(list), "alias": collections.defaultdict(dict)}
TYYPIT = {"yhtye", "mies", "nainen", "henkilo"}
_S = {}
def sija(l, perus, i):
    """Sija i listalla perus -> vastaava sija listalla l (yhteisten nimien mediaani)."""
    if l == perus: return i
    if (l, perus) not in _S:
        al, _ = haku(perus); _, R = haku(l)
        _S[l, perus] = sorted((al[av(x["n"])]["i"], j) for j, x in enumerate(R) if av(x["n"]) in al)
    import bisect
    M = _S[l, perus]; R = haku(l)[1]
    if len(M) < 12: return min(len(R) - 1, i)
    c = min(bisect.bisect(M, (i, 0)), len(M) - 1)
    ik = sorted(j for _, j in M[max(0, c - 7):c + 8])
    return ik[len(ik) // 2]

RISTI, TILA = [], collections.Counter()
def lisaa(l, f, tagit=()):
    al, R = haku(l); k = av(f["n"]); t = set(tagit) - {None}
    if k not in al:         # sama artisti pidemmällä nimellä (Sissel = Sissel Kyrkjebø): alias eikä uusi rivi
        for z in f["x"].get("al", []):
            r = al.get(av(z))
            if r and av(r["n"]) == av(z) and set(k.split()) & set(av(z).split()) and " " in av(z) and "agents" not in k:
                if f["laji"] in r["t"] or not r["t"] & TYYPIT:
                    if f["n"] not in ULOS["alias"][l].setdefault(r["n"], []): ULOS["alias"][l][r["n"]].append(f["n"])
                    TILA[l, "ALIAS"] += 1; f = {**f, "n": r["n"]}; k = av(r["n"]); break
    if k in al:
        r = al[k]
        if av(r["n"]) != k and not (k in PAKKO and l not in ("suomalaiset", "suomi-artistit")):     # alias: sama artisti toisella nimellä tai eri artisti
            if not f.get("sama_kuin", {}).get(l): RISTI.append((l, f["n"], r["n"])); return
        if av(r["n"]) != k: al.pop(k)
    if k in al:
        on = r["t"]
        laji = on & TYYPIT
        if laji and f["laji"] not in laji and not (f["laji"] in SOL and "henkilo" in laji): RISTI.append((l, f["n"], "LAJI " + "/".join(laji) + " vs " + f["laji"])); return
        if "ulk" in t and ("suomi" in on or "Q33" in on) or ("suomi" in t or "Q33" in t) and "ulk" in on: RISTI.append((l, f["n"], "MAA")); return
        uudet = {x for x in t - on if not (x[:4] in ("per-", "syn-") and any(y[:4] == x[:4] for y in on)
                 or x == "lopettanut" and "vanha" in on or x == "vanha" and "lopettanut" in on or x in ("nimi-fi", "nimi-en", "etunimi")
                 or x in TYYPIT or x[:2] == "k-" and x[2:3].isdigit() and any(re.match(r"k-\d", y) for y in on)
                 or re.match(r"Q\d", x) and any(re.match(r"Q\d", y) for y in on) or x == "duo" and "trio" in on or x == "trio" and "duo" in on)}
        if uudet:
            ULOS["lisaa"][l].append({"n": r["n"], "t": sorted(uudet)})
            for x in uudet: TILA[l, "tagi " + re.sub(r"(per|syn)-.*", r"\1", x)] += 1
        return
    i = min(sija(l, *f["sija"]), len(R) - 1)
    x = {"n": f["n"], "sijalle": i}
    if t: x["t"] = sorted(t)
    ULOS["lisaa"][l].append(x); TILA[l, "UUSI"] += 1

POHJ = {"Q34", "Q20", "Q35", "Q189"}
NAYT = {"Q33999", "Q10800557", "Q2259451", "Q10798782", "Q2405480"}
LAUL = {"Q177220", "Q488205", "Q2252262", "Q12800682", "Q183945"}
def ika(s):
    v = int(s[:4]); tarkka = not s.endswith("01-01")
    if v >= 1997 or tarkka and s > "1996-12-24": return {"alle30", "elossa"} if v < 2020 else set()
    if 1936 <= v <= 1955 or tarkka and "1936" < s < "1956-12-24": return {"yli70", "elossa"} | ({"yli80"} if v <= 1945 or tarkka and s < "1946-12-24" else set())
    return set()

def tee():
    import artistinimet as AN
    ns = {"norm": lambda s: re.sub(r"[^a-z0-9åäö]", "", re.sub(r"^the\s+", "", s.lower().replace("’", "'").replace("&", " ja "))), "re": re}
    exec(muista("yhtyeet.py", "EN = set(", "for b in B:\n    n = b[\"n\"]\n    w = n.split()"), ns)
    import importlib.util
    s = importlib.util.spec_from_file_location("v5", T / "kerays/v5-suomiartistit.py"); v5 = importlib.util.module_from_spec(s); s.loader.exec_module(v5)
    F = tosiasiat()
    kaup = collections.defaultdict(collections.Counter)
    for x in haku("suomi-artistit")[1]:
        for q in (y for y in x["t"] if re.match(r"k-\D", y)): kaup[q].update(y for y in x["t"] if y.startswith("r-"))
    uudet_nimet = []
    for k, f in F.items():
        n, y, x, su = f["n"], f["laji"] == "yhtye", f["x"], f["suomi"]
        # sijan pohja: ensimmäinen lista, jolla nimi on
        f["sija"] = None
        for l in (("suomalaiset", "suomi-artistit", "artnimi-artistit") if su else ("ulkomaiset", "maat-artistit", "artnimi-artistit")):
            r = haku(l)[0].get(k)
            if r and (av(r["n"]) == k or su): f["sija"] = (l, r["i"]); break
        if not f["sija"]:
            f["sija"] = ("suomalaiset", 2500) if su else None
            uudet_nimet.append(n)
        if not su and (not f["sija"] or f["sija"][0] != "ulkomaiset"):
            sl = x.get("s", 0); pohja = {1: 250, 2: 700, 3: 2200}[f["taso"]] + (0 if sl >= 40 else 400 if sl >= 20 else 900 if sl >= 10 else 1600)
            f["sija"] = ("ulkomaiset", min(pohja, sija("ulkomaiset", *f["sija"])) if f["sija"] else pohja)
        L = lambda l, *t: lisaa(l, f, t)
        laji = f["laji"]; q = f["maa"]; ty, yty = f["ty"], f["yty"]
        duo = "duo" if f["duo"] else None
        per = f"per-{f['per'] // 10 * 10}" if y and f.get("per") and f["per"] >= 1900 else None
        syn = f.get("synt") or ""; kuol = f.get("kuol") or ""
        laulaja = not y and bool(f.get("amm", set()) & LAUL)
        AN.luokittele([rv := {"n": n, "t": {laji} | ({"suomi"} if su else set())}])
        L("artnimi-artistit", *(rv["t"] - {"n-alliteraatio"}))
        # nimestä näkyvät listat
        sanat = [w for w in n.split() if re.search(r"\w|^&$|^\+$", w)]
        nl = n.lower()
        for c in "aino":
            if nl.rstrip("!?.").endswith(c): L(f"s8-artisti-loppuu-{c}")
        if JA.search(n): L("r8-artisti-ja")
        if re.search(r"boy|girl|\bpoika|\bpojat|\bpoja|tyttö|tytöt|boi\b|\bboiz", nl) and not re.search("boyd|boyer|boyle|boyce|boyes", nl): L("r8-artisti-boy-girl")
        if re.search(r"\b(dj|mc|lil|lil')\b", nl): L("r8-artisti-dj-mc-lil")
        if y and len(sanat) >= 3: L("r8-yhtye-kolme-sanaa")
        if su:
            koti = {"k-" + p for p in f.get("paikat", []) if "k-" + p in kaup}
            if f["wiki"]:
                on = haku("suomi-artistit")[0].get(k, {"t": ()})["t"]
                koti |= f["wiki"][0] or (set() if y or any(re.match(r"k-\D", z) for z in on) else f["wiki"][1])
            koti = {z for z in koti if z in kaup}
            maak = {kaup[p].most_common(1)[0][0] for p in koti if kaup[p]}
            L("suomalaiset", laji)
            L("suomi-artistit", laji, duo, per, f"syn-{int(syn[:4]) // 10 * 10}" if syn[:4].isdigit() else None, *koti, *maak)
            L("maat-artistit", "Q33", laji)
            if re.search("[äöÄÖ]", n): L("r8-artisti-aeoe")
            if re.search(r"([a-zåäö])\1", nl): L("s8-artisti-tupla")
            if y and len(sanat) == 2: L("r8-yhtye-kaksi-sanaa")
            if not y and len(sanat) >= 2 and nl.endswith("nen") and not JA.search(n): L("r8-artisti-nen")
            if not y and len(sanat) == 1 and k not in EI_YKSI: L("suomart-yksinimi", laji); L("suomart-taiteilijanimi", laji)
            if "k-pori" in koti: L("suomart-pori", laji)
            if maak & {"r-pohjanmaa", "r-etela-pohjanmaa"} or "k-kokkola" in koti: L("suomart-pohjanmaa", laji)
            if "pop" in yty and k not in EI_POP: L("suomart-pop", laji)
            if y and yty & {"rock", "metal"}: L("suomart-rockyhtye", laji)
            if "iskelma" in yty and k not in EI_TANSSI: L("suomart-tanssi", laji)
            if "iskelma" in yty: L("tyylit-artistit-iskelma", "Q33", *(("yhtye",) if y else ("henkilo", laji, "r-laulaja")))
            if KIELI.get(k) in ("en", "fien"): L("suomart-englanniksi", laji)
            alku = max([int(syn[:4]) // 10 * 10 + 10 if syn[:4].isdigit() else 0, f["per"] // 10 * 10 if f.get("per") else 0])
            lop = min([int(d) for d in (kuol[:4], str(f.get("lop") or "")) if d.isdigit()] or [2026])
            vv = {d for d in f["dz"] if d >= alku and d <= lop} | ({f["per"] // 10 * 10} if y and f.get("per") else set())
            pohjat = {d for d in range(1960, 2030, 10) if k in haku(f"suomart-{d}")[0]}
            if pohjat: vv = {d for d in vv if min(abs(d - e) for e in pohjat) <= 10 or f["dzn"][d] >= 3 and syn[:4] > "1945"}
            if syn[:4].isdigit(): vv = {d for d in vv if int(syn[:4]) >= d - 72}
            if not syn and pohjat and min(pohjat) <= 1960: vv = {d for d in vv if d <= max(pohjat)}
            if f["wiki"]:
                for a, b, _ in f["wiki"][2]:
                    vv |= {d for d in range(a // 10 * 10, b // 10 * 10 + 1, 10) if a <= d + 8 and (b >= d + 1 or b == 2026)}
                if y and f["wiki"][2] and max(b for _, b, _ in f["wiki"][2]) < 2022 and all(e for *_, e in f["wiki"][2]) and k not in v5.EI_LOP: f["wlop"] = True
            if k in EI_VUOSI: vv = set()
            f["uv"] = sorted(d for d in vv if d not in pohjat)
            for d in vv:
                if 1960 <= d <= 2020: L(f"suomart-{d}", laji)
        else:
            L("ulkomaiset", q, laji); L("maat-artistit", q, laji, "ulk", "pohjola" if q in POHJ else None)
            vv = set()
            a, b = f.get("per"), min([int(d) for d in (kuol[:4], str(f.get("lop") or "")) if d.isdigit()] or [0])
            # alku- ja loppuvuosikymmen vain, jos artisti toimi siinä vähintään pari vuotta
            if a: vv = {d for d in range(a // 10 * 10, (b // 10 * 10 if b and b - a <= 45 else a // 10 * 10) + 1, 10) if a <= d + 7 and (not b or b >= d + 2)}
            for d in vv:
                if 1980 <= d <= 2010: L(f"uudet-art-{d}")
        Q = q or None
        maa = "suomi" if su else "ulk"
        if y:
            b = {maa, duo, "trio" if f.get("trio") else None, per}
            if len(n.split()) == 1 and re.search(r"[A-Za-zÅÄÖåäö]", n): b.add("yksisana")
            if f.get("lop") and x.get("P576") or f.get("wlop"): b |= set() if k in EI_LOP else {"lopettanut"}
            if (f.get("naislaulu") or f.get("tytto")) and k not in EI_NAINEN: b.add("naislaulu")
            if (yty | ty) & {"rock", "metal", "punk"}: b.add("rock")
            kl = v5.kieli2(n, ns["kieli"], ns["ETU"])
            if su and kl: b.add("nimi-" + kl)
            for l in (("yhtye-suomi", "yhtye-kaikki") if su else ("yhtye-kaikki",)): L(l, *b)
            h = {Q, "yhtye"}
        else:
            h = {Q, "henkilo", laji} | ({"r-laulaja"} if laulaja else set())
            o = {maa, laji} | ({"laulaja"} if laulaja else set()) | ({"yhtyeessa", "soolo"} if x.get("P463") else set())
            if kuol[:4].isdigit(): 
                L("ihmiset-kuolleet", *o, "kuollut", f"k-{int(kuol[:4]) // 10 * 10}")
                if not su and laji == "mies" and laulaja: L("ulkom-kuolleet-mieslaulajat")
            elif syn[:4].isdigit() and ika(syn): L("ihmiset-idat", *o, *ika(syn))
            if x.get("P463"): L("ihmiset-yhtyelaiset", *o)
            if f.get("amm", set()) & NAYT and laulaja: L("ihmiset-nayttelijat", *o, "nayttelija")
            if laulaja and "Q5994" in f["soi"]: L("uudet-pianolaulaja")
            if "Q488205" in f.get("amm", ()): L("tyylit-artistit-lauluntekija", *h)
            if "Q855091" in f.get("amm", ()): L("tyylit-artistit-kitaristi", *h, "r-kitaristi")
            if "Q386854" in f.get("amm", ()): L("tyylit-artistit-rumpali", *h, "r-rumpali")
            if "Q130857" in f.get("amm", ()): L("tyylit-artistit-dj", *h, "r-dj")
        # tyylit: yf-listan oma merkintä tai Wikidatan tyyli
        if y and "metal" in yty | (ty if su or f["taso"] < 9 else set()): L("tyylit-artistit-metalli", *h, *("g-" + g for g in ty & {"heavy", "death", "power", "black"}))
        if y and "punk" in ty: L("tyylit-artistit-punk", *h)
        if "hiphop" in yty or "hiphop" in ty and "Q2252262" in f.get("amm", ()): L("tyylit-artistit-hiphop", *h, *(() if y else ("r-rappari",)))
        if "hardrock" in yty | ty: L("tyylit-artistit-hardrock", *h)
        if "reggae" in yty | ty: L("tyylit-artistit-reggae", *h)
        if "disko" in yty | ty: L("tyylit-artistit-disko", *h)
        if "country" in yty | ty: L("tyylit-artistit-country", *h)
        if not y and "jazz" in ty: L("tyylit-artistit-jazz", *h)
        if "soul" in ty or "rnb" in ty: L("tyylit-artistit-soul", *h, "g-soul" if "soul" in ty else None, "g-rnb" if "rnb" in ty else None)
        if "edm" in ty: L("tyylit-artistit-elektroninen", *h, "g-edm")
        if "eurodance" in ty: L("tyylit-artistit-eurodance", *h)
        if "rocknroll" in ty: L("tyylit-artistit-rockandroll", *h)
        if f.get("poika"): L("tyylit-artistit-poikabandit", *h)
        if f.get("tytto"): L("tyylit-artistit-tyttobandit", *h)
    kasin(); aliakset(F)
    return F, uudet_nimet

def kasin():
    omat = {(l, av(x["n"])): x for l, v in ULOS["lisaa"].items() for x in v}
    for rv in (T / "kerays/yh6-kasin.txt").read_text().splitlines():
        if rv.startswith("#") or "|" not in rv: continue
        l, n, i, t, a = [z.strip() for z in rv.split("|")]
        al, R = haku(l); r = al.get(av(n)); on = r and av(r["n"]) == av(n); t = set(t.split()); a = [z.strip() for z in a.split(";") if z.strip()]
        if i == "-" and not on: print("KÄSIN puuttuu", l, n); continue
        x = omat.get((l, av(n)))
        if on: t -= r["t"]
        if on and not t and not a: continue
        if not x:
            x = {"n": r["n"] if on else n}
            if not on: x["sijalle"] = min(int(i), len(R) - 1)
            ULOS["lisaa"][l].append(x); omat[l, av(n)] = x
        if t: x["t"] = sorted(t | set(x.get("t", [])))
        if a: x["a"] = a

AL_LISTAT = re.compile(r"^(suomalaiset|suomi-artistit|ulkomaiset|maat-artistit|artnimi-artistit|suomart-|tyylit-artistit-|uudet-art-|uudet-pianolaulaja|yhtye-|ihmiset-|vainelamaa|tapahtumat-(emma|grammy)-artistit|euroviisut-esittajat|saveltajat|ulkom-kuolleet|r8-artisti|r8-yhtye|kisat-voice)")
def aliakset(F):
    K = json.loads((D / "kysymykset.json").read_text())["kysymykset"]
    LL = sorted({q["l"] for q in K if AL_LISTAT.match(q["l"])} | {"r8-yhtye-kaksi-sanaa"})
    # nimestä näkyvillä listoilla alias saa olla mikä tahansa artistin nimi: pelaaja kirjoitti oikean artistin
    for rv in (T / "kerays/yh6-aliakset.txt").read_text().splitlines():
        if rv.startswith("#") or "=" not in rv: continue
        n, a = rv.split("=", 1); k = av(n)
        for l in LL:
            if l.startswith(("r8-artisti", "r8-yhtye", "suomart-yksinimi")): continue
            al, _ = haku(l); r = al.get(k)
            if not r or r["n"].lower().replace("’", "'") != n.lower(): continue
            uudet = []
            for z in a.split("/"):
                m = al.get(av(z))
                if m and (m is r or av(m["n"]) == av(z)): continue      # on jo tai oikea toinen artisti
                uudet.append(z)
            if uudet: ULOS["alias"][l][r["n"]] = [*ULOS["alias"][l].get(r["n"], []), *(z for z in uudet if z not in ULOS["alias"][l].get(r["n"], []))]

def tallenna(lisat=None):
    p = T / "data/korjaukset/yh6-artistit.json"
    o = {a: {l: v for l, v in d.items() if v} for a, d in ULOS.items()}
    t = p.with_suffix(".tmp"); t.write_text(json.dumps(o, ensure_ascii=False, indent=0)); json.loads(t.read_text()); t.rename(p)

EI_LOP = {"kaj", "yolintu", "peer gunt", "jonas brothers", "eiffel 65", "pooh", "matia bazar", "the ark"}
EI_WD = {"Leon Thomas"}
# Vain uudelleenjulkaisuja näillä vuosikymmenillä
EI_YKSI = {"loiri", "hynynen", "kaartamo", "kotipelto", "arppa"}
EI_NAINEN = {"stratovarius", "gorillaz", "guns ja roses", "bob marley ja the wailers", "style", "activ"}
EI_VUOSI = {"leif wager", "vexi salmi", "tauno palo", "ansa ikonen", "linda lampenius", "irina bjorklund", "harmony sisters", "lasse liemola", "kipparikvartetti", "humppa veikot", "ritva oksanen", "four cats", "jorma juselius", "seitseman seinahullua veljesta", "kalevi nyqvist", "kivikasvot", "metro tytot"}
KIELI = {}
for _r in (T / "kerays/yf1-suomirock.txt").read_text().splitlines():
    _a = [x.strip() for x in _r.split("|")]
    if len(_a) > 3 and not _r.startswith("#"): KIELI[av(_a[0])] = _a[3]

if __name__ == "__main__":
    F, U = tee()
    tallenna()
    print(len(F), sum(map(len, ULOS["lisaa"].values())))
    (V / "tila.txt").write_text("\n".join(f"{a} {b}: {c}" for (a, b), c in sorted(TILA.items())))
    (V / "risti.txt").write_text("\n".join(" | ".join(x) for x in RISTI))
    (V / "vuodet.txt").write_text("\n".join(f"{f['n']} s.{(f.get('synt') or '')[:4]} k.{(f.get('kuol') or '')[:4]} per {f.get('per')} lop {f.get('lop')} UUDET {f['uv']} {dict(f['dzn'])}" for f in F.values() if f.get("uv")))
    (V / "uudet.txt").write_text("\n".join(U))
