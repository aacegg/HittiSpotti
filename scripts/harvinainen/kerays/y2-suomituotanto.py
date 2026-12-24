"""Levyjahdin korjaukset, y2: loppujen suomalaisten artistien puuttuvat biisit.

    python3 scripts/harvinainen/kerays/y2-suomituotanto.py mb       MusicBrainz, 1 pyyntö/s -> valimuisti/x1/
    python3 scripts/harvinainen/kerays/y2-suomituotanto.py deezer   Deezer -> valimuisti/y2/
    python3 scripts/harvinainen/kerays/y2-suomituotanto.py kokoa    data/korjaukset/y2-suomituotanto.json

Jatkoa x1-suomituotanto.py:lle: sama haku ja siivous, mutta oma tulostiedosto.
"""
import collections, difflib, importlib.util, json, re, sys, threading, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HAK = Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("x1", HAK / "kerays" / "x1-suomituotanto.py")
x1 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(x1)
nrm, av, siisti, lista = x1.nrm, x1.av, x1.siisti, x1.lista
VM = HAK / "valimuisti" / "y2"
ARTISTIT = """kirka paula-koivuniemi frederik vesa-matti-loiri pikku-g chisu pmmp erin apulanta anna-puu happoradio
maija-vilkkumaa jenni-vartiainen juha-tapio kaija-koo jari-sillanpaa matti-ja-teppo suvi-terasniska olavi-uusivirta sanni
vesala kasmir movetron aikakone elastinen cheek arttu-wiskari portion-boys kaarija erika-vikman hevisaurus
frobelin-palikat jope-ruonansuu kikka""".split()
NIMI = {"pikku-g": "Pikku G", "jari-sillanpaa": "Jari Sillanpää", "suvi-terasniska": "Suvi Teräsniska", "kaarija": "Käärijä",
        "frobelin-palikat": "Fröbelin Palikat", "matti-ja-teppo": "Matti ja Teppo", "pmmp": "PMMP"}
nimi = lambda s: NIMI.get(s, s.replace("-", " ").title())
MBID = {**x1.ARTISTIT}
if (VM / "mbid.json").exists():
    MBID.update(json.loads((VM / "mbid.json").read_text()))


def mb():
    VM.mkdir(parents=True, exist_ok=True)

    def yksi(x):
        l, s = x
        if s not in MBID:
            d = x1.pyynto("artist", {"query": f'artist:"{nimi(s)}"', "limit": 3})
            a = next((a for a in (d or {}).get("artists", []) if nrm(a["name"]) == nrm(nimi(s))), None)
            if not a:
                return print("EI ARTISTIA", s, flush=True)
            MBID[s] = [a["id"]]
            (VM / "mbid.json").write_text(json.dumps({k: v for k, v in MBID.items() if k not in x1.ARTISTIT}))
        for m in MBID[s]:
            t = time.time()
            x1.selaa(l, m)
            print(time.strftime("%H:%M:%S"), s, l, round(time.time() - t), flush=True)

    for laji in ("recording", "release"):
        with ThreadPoolExecutor(5) as ex:
            list(ex.map(yksi, [(laji, s) for s in ARTISTIT]))


_l, _t = threading.Lock(), [0.0]


def dz(polku):
    for i in range(6):
        with _l:
            t = max(time.time(), _t[0])
            _t[0] = t + 0.13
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


def deezer():
    VM.mkdir(parents=True, exist_ok=True)
    for s in ARTISTIT:
        f = VM / f"deezer-{s}.json"
        if f.exists():
            continue
        on = {a for r in lista(f"biisit-{s}") for a in r["a"]}
        ehd = [a for a in dz("search/artist?limit=15&q=" + urllib.parse.quote(nimi(s))).get("data", []) if nrm(a["name"]) == nrm(nimi(s))]
        valitut, tulos = [], []
        for a in ehd[:5]:
            top = dz(f"artist/{a['id']}/top?limit=100").get("data", [])
            osui = sum(av(siisti(t["title"])[0]) in on for t in top)
            valitut.append((a["id"], osui, len(top)))
            if (osui >= 3 and osui > 0.3 * len(top)) or len(top) < 5:
                omat = [{"t": t["title"], "p": t["duration"], "r": t["rank"], "al": t["album"]["title"], "tyyppi": "top", "v": 0} for t in top]
                albumit, o = [], 0
                while True:
                    d = dz(f"artist/{a['id']}/albums?limit=100&index={o}")
                    albumit += d.get("data", [])
                    o += 100
                    if not d.get("next"):
                        break

                def alb(x, aid=a["id"]):
                    return [{"t": t["title"], "p": t["duration"], "r": t["rank"], "al": x["title"], "tyyppi": x["record_type"], "v": int(x["release_date"][:4])}
                            for t in dz(f"album/{x['id']}/tracks?limit=300").get("data", []) if t["artist"]["id"] == aid]
                with ThreadPoolExecutor(4) as ex:
                    for x in ex.map(alb, albumit):
                        omat += x
                osuu = {av(siisti(t["t"])[0]) for t in omat}
                if len(osuu & on) >= 0.3 * len(osuu) and len(osuu & on) >= 3:
                    tulos += omat
        f.write_text(json.dumps(tulos, ensure_ascii=False))
        print(time.strftime("%H:%M:%S"), s, valitut, len(tulos), flush=True)


KASIN = HAK / "kerays" / "y2-suomituotanto.txt"      # lista: pois; väärä => oikea; oikea = pelin nimi; + lisä; + lisä @sija
OMAT = HAK / "kerays" / "y2-suomituotanto-kasin.json"
ULOS = HAK / "data" / "korjaukset" / "y2-suomituotanto.json"
LIVE = re.compile(r"\b(live|livenä|karaoke|konsertti\w*|remix\w*|instrumental\w*|unplugged|tavastia|akustinen|acoustic)\b", re.I)
VIERAAT = {"Maintenant", "ANTHOGONY", "Life Or Death", "SAY", "Tchaïka (feat. Дизи)", "night cloud", "again they", "Plus qu'à t'oublier",       # toinen Kirka
           "Immer", "Dimmi che mi amerai", "Noël sans frontières", "Noël reste la", "Ton premier Noël", "Speak Up", "Sugar Road", "rumore bianco"}  # toinen Kikka
SAMA = lambda a: re.sub(r"(.)\1+", r"\1", a.replace(" ", ""))


def kasin():
    K = collections.defaultdict(lambda: {"pois": set(), "nimi": {}, "ali": {}, "uusi": [], "uudelleen": {}})
    for r in KASIN.read_text().splitlines() if KASIN.exists() else []:
        if ":" not in r or r.startswith("#"):
            continue
        l, x = r.split(":", 1)
        for o in filter(None, map(str.strip, x.split(";"))):
            if o.startswith("+"):
                n, _, sija = o[1:].strip().partition(" @")
                n, *ali = n.split(" ~ ")
                K[l]["uusi"].append((n.strip(), int(sija) if sija else None, ali))
            elif " ==> " in o:          # pelin rikkinäinen nimi ==> oikea
                a, b = o.split(" ==> ")
                K[l]["uudelleen"][a] = b
            elif " => " in o:
                a, b = o.split(" => ")
                K[l]["nimi"][av(a)] = b
            elif " = " in o:
                a, b = o.split(" = ")
                K[l]["ali"][av(a)] = b
            else:
                K[l]["pois"].add(av(o))
    return K


def kerää(s):
    """avain -> nimet, lähteet, suosio"""
    B = {}

    def biisi(t, sek, lahde, r=0, sel=""):
        t = re.sub(r"\s*[-–(]\s*(remaster\w*|\d{4}) .*$", "", t, flags=re.I) if re.search(r"remaster", t, re.I) else t
        if x1.PUHE.search(t) or " / " in t or x1.VERSIO.search(sel or "") or (sek and sek < 50):
            return
        n, versio = siisti(t)
        k = av(n)
        if not k or len(n) > 70 or x1.PUHE.search(n):
            return
        b = B.setdefault(k, {"nimet": collections.Counter(), "puhdas": 0, "l": set(), "r": 0, "kpl": 0, "v": 9999, "single": 0})
        b["nimet"][n] += not versio
        b["puhdas"] += not versio
        b["l"].add(lahde)
        b["r"] = max(b["r"], r)
        b["kpl"] += 1
        return b
    f = VM / f"deezer-{s}.json"
    for t in json.loads(f.read_text()) if f.exists() else []:
        if not LIVE.search(t["al"]) and t["al"] not in VIERAAT:
            b = biisi(t["t"], t["p"], "dz", t["r"])
            if b and t["tyyppi"] == "single":
                b["single"] = 1
    for m in MBID.get(s, []):
        f = x1.VM / f"recording-{m}.json"
        for r in json.loads(f.read_text()) if f.exists() else []:
            if not r.get("video"):
                biisi(r["title"], (r.get("length") or 0) / 1000, "mb", sel=r.get("disambiguation"))
        f = x1.VM / f"release-{m}.json"
        for l in json.loads(f.read_text()) if f.exists() else []:
            g = l["release-group"]
            if set(g.get("secondary-types") or []) & {"Live", "Remix", "Demo", "DJ-mix", "Interview", "Audiobook", "Spokenword", "Audio drama"}:
                continue
            for md in l.get("media", []):
                for t in md.get("tracks") or []:
                    rec = t["recording"]
                    if any(c["artist"]["id"] in MBID[s] for c in rec.get("artist-credit", []) if isinstance(c, dict)):
                        b = biisi(rec["title"], (rec.get("length") or 0) / 1000, "mb", sel=rec.get("disambiguation"))
                        if b:
                            b["single"] |= g.get("primary-type") == "Single"
    return B


def kokoa():
    K = kasin()
    nimet_pois = collections.defaultdict(list)
    lisaa, alias = collections.defaultdict(list), collections.defaultdict(lambda: collections.defaultdict(list))
    for s in ARTISTIT:
        lid, k_ = f"biisit-{s}", K[s]
        oma = lista(lid)
        on = {a: i for i, r in enumerate(oma) for a in r["a"]}
        tiivis = {SAMA(a): i for a, i in on.items()}
        uudet = {}
        for k, b in kerää(s).items():
            if s == "jope-ruonansuu":       # levyillä enimmäkseen puhepätkiä, laulut ovat jo listalla
                b["puhdas"] = b["puhdas"] if k in on or any(o in on for o in map(av, max(b["nimet"], key=len).split(" - "))) or "(" in max(b["nimet"], key=len) else 0
            if not b["puhdas"] or k in on or k in k_["pois"] or k in K["kaikki"]["pois"]:
                continue
            n = max(b["nimet"], key=lambda n: (b["nimet"][n], n != n.upper(), n != n.title()))
            n = k_["nimi"].get(k, n)
            k2 = av(n)
            if k in k_["ali"]:
                alias[lid][k_["ali"][k]].append(n)
                continue
            if k2 != k and k2 in on:
                continue
            pohja = av(re.sub(r"\s*\(.*?\)", "", n))
            osat = [o for o in map(av, n.split(" - ")) if o in on]
            i = on.get(pohja, on.get(osat[0]) if osat else tiivis.get(SAMA(k2)))
            numero = bool(re.search(r"\d|\bi{2,3}\b", k2))
            if i is None and not numero:
                m = difflib.get_close_matches(k2, on, 1, 0.9)
                i = on[m[0]] if m and len(k2) > 7 else None
            if i is not None and not (numero and pohja not in on):
                if not k2.replace(" ", "") in {a.replace(" ", "") for a in oma[i]["a"]}:
                    alias[lid][oma[i]["n"]].append(n)
                continue
            b["n"], b["ali"] = n, []
            uudet[k2] = b
        jarj = sorted(uudet.items(), key=lambda x: (-x[1]["r"], -x[1]["single"], -x[1]["kpl"]))
        pid = {}
        for k, b in jarj:
            m = next(iter(difflib.get_close_matches(k, pid, 1, 0.9)), None) or next((p for p in pid if av(re.sub(r"\s*\(.*?\)", "", b["n"])) in (p, av(re.sub(r"\s*\(.*?\)", "", pid[p]["n"])))), None)
            m = m or next((p for p in pid if min(len(p), len(k)) >= 12 and ((p + " ").startswith(k + " ") or (k + " ").startswith(p + " "))), None)
            if m and not re.search(r"\d|\bi{2,3}\b", f"{k} {m}"):
                pid[m]["ali"].append(b["n"])
            else:
                pid[k] = b
        L = len(oma)
        for k, b in pid.items():
            x = {"n": b["n"], "sijalle": int(L * (0.5 if b["single"] or b["r"] > 250000 else 0.65 if b["kpl"] >= 3 else 0.85))}
            if " - " in b["n"]:
                x["n"], *loput = b["n"].split(" - ")
                b["ali"] += [b["n"], *loput]
            if b["ali"]:
                x["a"] = b["ali"]
            lisaa[lid].append(x)
        lisatyt = {av(x["n"]) for x in lisaa[lid]}
        for n, sija, ali in k_["uusi"]:
            if av(n) not in on and av(n) not in lisatyt:
                lisaa[lid].append({"n": n, "sijalle": sija or int(L * 0.5), **({"a": ali} if ali else {})})
            elif ali and av(n) in on:
                alias[lid][oma[on[av(n)]]["n"]] += ali
        for vanha, uusi in k_["uudelleen"].items():
            i = next((i for i, r in enumerate(oma) if r["n"] == vanha), None)
            if i is None or av(vanha) == av(uusi):     # sama vertailumuoto: pois veisi molemmat
                continue
            nimet_pois[lid].append(vanha)
            muut = sorted(oma[i]["a"] | {nrm(a) for a in alias[lid].pop(vanha, [])})
            if on.get(av(uusi), i) == i:
                lisaa[lid] = [x for x in lisaa[lid] if av(x["n"]) != av(uusi)] + [{"n": uusi, "sijalle": i + 1, "a": [a for a in muut if a != av(uusi)]}]
        if "-v" in sys.argv:
            print(f"\n## {s} oli {L}, uusia {len(lisaa[lid])}: " + "; ".join(x["n"] + ("~" + "~".join(x["a"]) if x.get("a") else "") for x in lisaa[lid]))
            print("   ALIAS " + "; ".join(f"{a} = {n}" for n, v in alias[lid].items() for a in v))
    d = {"lisaa": {l: v for l, v in lisaa.items() if v}, "alias": {l: {n: sorted(set(a)) for n, a in v.items() if a} for l, v in alias.items() if v}, "pois": dict(nimet_pois)}
    if OMAT.exists():
        for avain, v in json.loads(OMAT.read_text()).items():
            for l, x in v.items():
                if avain == "alias":
                    for n, a in x.items():
                        d["alias"].setdefault(l, {}).setdefault(n, []).extend(a)
                elif isinstance(x, dict):
                    d.setdefault(avain, {}).setdefault(l, {}).update(x)
                else:
                    d.setdefault(avain, {}).setdefault(l, []).extend(x)
    ULOS.write_text(json.dumps(d, ensure_ascii=False, indent=1))
    print("uusia", {l: len(v) for l, v in d["lisaa"].items()}, "aliaksia", sum(len(a) for v in d["alias"].values() for a in v.values()))


if __name__ == "__main__":
    {"mb": mb, "deezer": deezer, "kokoa": lambda: kokoa()}[sys.argv[1]]()
