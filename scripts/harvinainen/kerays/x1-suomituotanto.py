"""Levyjahdin korjaukset, x1: suomalaisten artistien puuttuvat biisit MusicBrainzista.

    python3 scripts/harvinainen/kerays/x1-suomituotanto.py hae     1 pyyntö/s -> valimuisti/x1/
    python3 scripts/harvinainen/kerays/x1-suomituotanto.py kokoa   data/korjaukset/x1-suomituotanto.json

Äänitteet artistin mukaan (recording?artist=) kertovat biisit, julkaisut
(release?artist=&inc=recordings) sinkut ja studioalbumit vuosineen.
"""
import collections, json, re, sys, threading, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HAK = Path(__file__).resolve().parents[1]
VM = HAK / "valimuisti" / "x1"
PELI = HAK / "valimuisti" / "peli2"
UA = {"User-Agent": "music-quiz-data/1.0"}
sys.path.insert(0, str(HAK))
from nimet import nrm  # noqa: E402

# kysymyksen lista -> MusicBrainz-artistit (yhtye, soolo ja omat taustayhtyeet), tärkeimmät ensin
ARTISTIT = {
    "yo": ["a35d2112-4137-4c14-89fb-58e02036c326"],
    "juice-leskinen": ["d1d914e2-34df-4a84-8fc2-226889c10814", "73a919cc-c2d8-416e-a98c-7556eedb787d", "d87cd5c6-7bc4-4aee-92d6-cb4856623a66", "eea3524f-54da-4a20-86f0-857b981694a8", "5acb150a-87e1-49aa-a5ea-a50eceead45c"],
    "leevi-and-the-leavings": ["5ffb1041-7236-45d4-8523-60faf95946c6"],
    "rauli-badding-somerjoki": ["2b82ac4a-0264-4cf3-98d7-61e5bc941f28"],
    "hector": ["600bec42-17d9-432b-949c-9ec362b13348"],
    "popeda": ["c03b2a7e-1938-4a8a-83af-206c2f22df4c"],
    "dingo": ["f7c46d72-b6d1-4134-a34a-1f054b1aceb9"],
    "teflon-brothers": ["7b8d3013-0fdc-4609-89f6-866ae411e1c6"],
    "eppu-normaali": ["1bdd1d2d-5974-46e7-8003-2e2ee3176653"],
    "kikka": ["ebd3c387-27b3-4ae4-8924-1da36eda4cbb"],
    "happoradio": ["5d9e1ac7-2eea-4d9a-9697-9cdc3544dddb"],
    "movetron": ["2796db29-b7d4-4b7f-88e0-8d69fa8deaa2"],
    "aikakone": ["1c9a8777-e808-4ea3-a9a3-0358b454cf7b"],
    "nylon-beat": ["606fab29-6c2d-4fa8-92db-58dee35a1f2d"],
    "kasmir": ["d058b971-be6f-4027-b820-c23b3d12ce6e"],
    "anssi-kela": ["7d55d189-67d5-4ff4-abe4-311459bd999b"],
    "irwin-goodman": ["078f98b2-3a90-4443-817b-440c7089b0c4"],
    "j-karjalainen": ["ee03c284-c6dc-49b5-ba31-e388157f6ed3", "56a65457-97e6-4850-abf4-8e6132ba1074", "071f9e78-b850-41cb-9f88-6b43cdf64e9e", "3842b9af-363f-4d9a-8ba4-745a3e6bb552"],
    "lauri-tahka": ["897d58e9-5e49-43bb-b94e-17de0540a299", "80acb463-cfe4-44e1-a067-38f4b64e12ce"],
    "maija-vilkkumaa": ["5de56a0c-8860-4f7d-a819-51b8dd993ae6"],
    "jari-sillanpaa": ["973c00fb-ebdf-4436-a36b-8565fa32b82b"],
    "kari-tapio": ["cd379eaf-ac4e-4db3-88b1-ecdf19b58495"],
    "katri-helena": ["c6b7656c-c921-4f49-8510-f48055756076"],
    "kirka": ["985184b0-7772-4508-9d4a-c66a99562930"],
    "paula-koivuniemi": ["dca3c0f1-daa7-4a3d-9c1d-1daa4bf1fac5"],
    "frederik": ["4b598be3-8f19-4b21-bcf7-1bbda1d58d39"],
    "vesa-matti-loiri": ["c0f8b899-b3d3-44dc-8148-5ce21d670d5a"],
    "pikku-g": ["468c451b-70ee-4bb5-bac9-ffab3f3d5974"],
    "jenni-vartiainen": ["79494a58-eb27-49d1-8969-f1eac5433b5d"],
    "chisu": ["9b78f51a-c0f2-485c-ba28-fb9bcdb619d1"],
    "anna-puu": ["bc78fa63-5867-46ab-8636-d1172540d858"],
    "pmmp": ["ac1dd50d-9f23-4c9a-8fc7-f2d6b03a5c5d"],
    "erin": ["a59b07da-827d-4a1a-b206-8622654db703"],
    "vesala": ["15507f7d-3210-45a5-90bb-b5bd9fac27b9"],
    "arttu-wiskari": ["1031d059-2b65-4fc5-9770-eecbfadf1e6f"],
    "haloo-helsinki": ["e80bb0ef-c6bb-4769-8d35-4904617c5704"],
    "sunrise-avenue": ["fa57d5dc-bcfa-40ea-9638-3d3cd89d1258"],
    "him": ["4cc51547-88ae-49a2-bf7e-0ef65ee7a94c"],
    "sanni": ["06c77409-da80-4bac-a4d1-0c402300a32e"],
    "portion-boys": ["4d7d135f-cf43-4f1e-9f5c-6b31bacd5f31"],
    "hevisaurus": ["c964b49c-5482-4282-8980-f18501004368"],
    "erika-vikman": ["18664f08-9700-4154-91cc-b7ac4e62da80"],
    "bess": ["0b039a3e-9239-4088-ae74-ff9900b6163a"],
    "kaarija": ["7d863b14-ff39-49e0-9efc-956e15769457"],
    "kuumaa": ["cf9e32d3-940b-4424-9505-148eb60ffb01"],
    "robin-packalen": ["a993a891-ee5a-4bc1-88f8-90e31244cd6a"],
    "apulanta": ["d3fa206b-a8ff-4b53-a0e2-83aa19a40c66"],
    "olavi-uusivirta": ["a36db441-dbf5-45e9-80db-aedc90753a27"],
    "cheek": ["3eb680dc-4e8d-4c6b-986e-c69e52549df0"],
    "jukka-poika": ["c7460072-196a-4392-a582-8c93a211055b", "8aa16809-33a9-46db-b3e1-ee4c755f89e0"],
    "matti-ja-teppo": ["eb646490-1356-4c19-bdea-01fd008c593a"],
    "suvi-terasniska": ["1f7d16f6-a5a3-46f6-a46f-7019702efb60"],
    "juha-tapio": ["f11a8b5c-93ef-42bd-97bc-d93d00538a9d"],
    "antti-tuisku": ["94a6affa-30b1-4de7-baad-9e6c96908a87"],
    "kaija-koo": ["446455f2-7d62-45ca-a7ef-53c1c676ac5c"],
}
lukko, seur = threading.Lock(), [0.0]


def pyynto(polku, param):
    """1 pyyntö/s kaikista säikeistä yhteensä; 503 = palvelin ruuhkainen, uusi yritys."""
    u = f"https://musicbrainz.org/ws/2/{polku}?" + urllib.parse.urlencode({**param, "fmt": "json"})
    for _ in range(40):
        with lukko:
            t = max(time.time(), seur[0])
            seur[0] = t + 1.05
        time.sleep(max(0, t - time.time()))
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            print("  uusi yritys", str(e)[:60], u[23:90], flush=True)
            time.sleep(2)


def selaa(laji, mbid):
    f = VM / f"{laji}-{mbid}.json"
    if f.exists():
        return
    p = {"artist": mbid, "limit": 100, "inc": "artist-credits" if laji == "recording" else "recordings+release-groups+artist-credits"}
    if laji == "release":
        p.update(type="album|single|ep", status="official")
    kaikki, o = [], 0
    while True:
        d = pyynto(laji, {**p, "offset": o})
        if d is None:
            return
        x = d[laji + "s"]
        kaikki += x
        o += len(x)
        if not x or o >= d[laji + "-count"]:
            break
    f.write_text(json.dumps(kaikki, ensure_ascii=False))


def hae():
    VM.mkdir(parents=True, exist_ok=True)

    # Tärkeimmät artistit kokonaan, sitten muiden äänitteet, viimeisenä muiden julkaisut.
    nimet = list(ARTISTIT)
    jono = [(l, s, m) for osa, lajit in ((nimet[:9], ("recording", "release")), (nimet[9:], ("recording",)), (nimet[9:], ("release",)))
            for l in lajit for s in osa for m in ARTISTIT[s]]

    def yksi(x):
        t = time.time()
        selaa(x[0], x[2])
        print(time.strftime("%H:%M:%S"), x[1], x[0], round(time.time() - t), flush=True)

    with ThreadPoolExecutor(6) as ex:
        list(ex.map(yksi, jono))


# Esitysversiot ja muu kuin laulettu biisi.
VERSIO = re.compile(r"\b(live|livenä|remix|rmx|remaster\w*|mix|edit|instrumental\w*|instrumentaali\w*|karaoke\w*|playback|demo\w*|outtake|version|versio\w*|"
                    r"acoustic|akustinen|unplugged|radio|single|singleversio|extended|club|dub|a ?cappella|session\w*|soundcheck|harjoit\w*|bonus\w*|taustanauha|"
                    r"vain elämää|kausi|\w*miksaus|\w*mixaus|originaali|studioll?ive|uutuus sävellys|\w+mix|vihellys|\w+versio|mainossingle|mono|stereo|alternate|alternative|early|taltiointi|konsertti|tavastia\w*|sing-?along|uusi sovitus|re-?recorded|\d{4})\b", re.I)
PUHE = re.compile(r"\b(track by track|intro|outro|puhe\w*|juonto\w*|juonnot|välispiikki|spiikki\w*|speech|interview|haastattelu\w*|potpuri\w*|potpourri|medley|mainos|kommentti\w*|commentary|"
                  r"skit|interlude|untitled|\[.*\]|silence|data track|kertoo|tarina kappaleesta|bändiesittely|esittely|encore|jam|rumpusoolo|kitarasoolo|applause|megamix|sikermä|hittimix|minimix|osa (\d+|[iv]+)|trailer|jingle)\b|^\[|\bkpl\b", re.I)
ENG = set("the you your my me of and is it love to i in for with don't dont we are be all this night baby no on what like when can't cant never".split())


def siisti(t):
    """(perusnimi, onko nimetty versioksi)"""
    versio = False
    t, m = re.subn(r"\s*[\(,]?\s*['’]\d\d( miksaus)?\)?$|\s+remix$", "", t.split(" = ")[0], flags=re.I)
    versio = m > 0
    t = re.sub(r"\s*[\(\[]?\b(feat|ft|featuring)\.? [^\)\]]*[\)\]]?", "", t).strip()
    for m in list(re.finditer(r"\s*[\(\[]([^\)\]]*)[\)\]]", t)):
        if VERSIO.search(m[1]):
            versio, t = True, t.replace(m[0], "")
    m = re.search(r"\s+[-–:/]\s+([^-–]*)$", t)
    if m and VERSIO.search(m[1]):
        versio, t = True, t[:m.start()]
    t = re.sub(r"\s+", " ", t).strip(" -–")
    return re.sub(r"(?<=\w)(…|\.\.\.)$", "", t), versio


def lista(lid):
    fs = [f for f in sorted((PELI / lid).glob("*.json"))] if (PELI / lid).is_dir() else [PELI / f"{lid}.json"]
    d = {}
    for f in fs:
        for a, i, n, p, t in json.loads(f.read_text()):
            d.setdefault(i, {"n": n, "p": p, "t": set(t.split()), "a": set()})["a"].add(a)
    return sorted(d.values(), key=lambda r: -r["p"])


av = lambda n: re.sub(r"^the ", "", nrm(n))
KASIN = HAK / "kerays" / "x1-suomituotanto.txt"     # "lista: pois; pois; oikea = alias" silmin tarkistetut


def kokoa():
    import difflib
    nimi_k = collections.defaultdict(dict)
    pois_k, ali_k = collections.defaultdict(set), collections.defaultdict(dict)
    for r in KASIN.read_text().splitlines() if KASIN.exists() else []:
        if ":" in r and not r.startswith("#"):
            l, x = r.split(":", 1)
            for o in filter(None, map(str.strip, x.split(";"))):
                if " => " in o:         # väärin kirjoitettu näkyvä nimi => oikea
                    vanha, uusi = o.split(" => ")
                    nimi_k[l][vanha] = uusi
                elif " = " in o:
                    uusi, vanha = o.split(" = ")
                    ali_k[l][av(uusi)] = vanha
                else:
                    pois_k[l].add(av(o))
    nimet_pois = collections.defaultdict(list)
    YL = {l: lista(l) for l in ("hitit-biisit", "perinne-biisit-fi", "perinne-fi-rock", "perinne-fi-pop", "perinne-fi-nainen")}
    IX = {l: {a: (i, r) for i, r in reversed(list(enumerate(v))) for a in r["a"]} for l, v in YL.items()}
    lisaa, alias, nahty = collections.defaultdict(list), collections.defaultdict(lambda: collections.defaultdict(list)), collections.defaultdict(dict)
    for s, mbidit in ARTISTIT.items():
        fs = {(l, m): VM / f"{l}-{m}.json" for m in mbidit for l in ("recording", "release")}
        if not all(f.exists() for (l, m), f in fs.items() if l == "recording"):
            continue
        lid = f"biisit-{s}"
        oma = lista(lid)
        on = {a: i for i, r in enumerate(oma) for a in r["a"]}
        B = {}          # avain -> tiedot
        def biisi(t, pituus, sel, video):
            if video or PUHE.search(t) or " / " in t or VERSIO.search(sel or "") or (pituus and pituus < 50000):
                return None
            nimi, versio = siisti(t)
            if not av(nimi) or len(nimi) > 70 or PUHE.search(nimi):
                return None
            b = B.setdefault(av(nimi), {"nimet": collections.Counter(), "aanite": set(), "vuosi": 9999, "single": 0, "albumi": 0, "puhdas": 0})
            b["nimet"][nimi] += 0 if versio else 1
            b["puhdas"] += not versio
            return b
        for m in mbidit:
            for r in json.loads(fs["recording", m].read_text()):
                b = biisi(r["title"], r.get("length"), r.get("disambiguation"), r.get("video"))
                if b:
                    b["aanite"].add(r["id"])
                    b["alku"] = min(b.get("alku", 9999), int((r.get("first-release-date") or "9999")[:4] or 9999))
            for l in json.loads(fs["release", m].read_text()) if fs["release", m].exists() else []:
                g = l["release-group"]
                if set(g.get("secondary-types") or []) & {"Live", "Remix", "Demo", "DJ-mix", "Interview", "Audiobook", "Spokenword", "Audio drama"}:
                    continue
                kok = "Compilation" in (g.get("secondary-types") or [])
                v = int((g.get("first-release-date") or "9999")[:4] or 9999)
                for md in l.get("media", []):
                    for k in md.get("tracks", []) or []:
                        rec = k["recording"]
                        if not any(c["artist"]["id"] in mbidit for c in rec.get("artist-credit", []) if isinstance(c, dict)):
                            continue
                        b = biisi(rec["title"], rec.get("length"), rec.get("disambiguation"), rec.get("video"))
                        if not b:
                            continue
                        b["aanite"].add(rec["id"])
                        b["single"] |= g.get("primary-type") == "Single"
                        if not kok:
                            b["albumi"] = 1
                            b["vuosi"] = min(b["vuosi"], v)
        uudet = []
        for k, b in B.items():
            if not b["puhdas"] or k in map(av, nimi_k[s].values()) or k in pois_k[s] or k in pois_k["kaikki"]:
                continue
            nimi = max(b["nimet"], key=lambda n: (b["nimet"][n], n != n.upper(), n != n.title()))
            if k in ali_k[s]:
                alias[lid][ali_k[s][k]].append(nimi)
                continue
            b["n"] = nimi
            osat = [o for o in map(av, nimi.split(" - ")) if o in on]
            if k not in on and osat:        # "L'italiano - olen suomalainen"
                alias[lid][oma[on[osat[0]]]["n"]].append(nimi)
                b["n"], b["sija"] = oma[on[osat[0]]]["n"], on[osat[0]]
            elif k not in on:
                # Sulkeissa oleva loppu, "osa" ja kirjoitusasu: sama biisi toisella nimellä.
                pohja = av(re.sub(r"\s*\(.*?\)", "", nimi))
                lahi = pohja if pohja in on else next((a for a in on if av(re.sub(r"\s*\(.*?\)", "", oma[on[a]]["n"])) == k), None) or (
                    next(iter(difflib.get_close_matches(k, on, 1, 0.88)), None))
                if lahi and not re.search(r"\d|\bi{1,3}\b", f"{k} {lahi}"):
                    if pohja == lahi or k.replace(" ", "") != lahi.replace(" ", ""):
                        alias[lid][oma[on[lahi]]["n"]].append(nimi)
                    b["n"], b["sija"] = oma[on[lahi]]["n"], on[lahi]
                else:
                    uudet.append((k, b))
                    b["sija"] = 999
            else:
                b["n"], b["sija"] = oma[on[k]]["n"], on[k]
        # Kaksi uutta melkein samaa: yleisempi jää, toinen aliakseksi.
        uudet.sort(key=lambda x: (-x[1]["single"], -len(x[1]["aanite"])))
        pidetty = {}
        for k, b in uudet:
            sama = next(iter(difflib.get_close_matches(k, pidetty, 1, 0.9)), None) or next((p for p in pidetty if av(re.sub(r"\s*\(.*?\)", "", b["n"])) in (p, av(re.sub(r"\s*\(.*?\)", "", pidetty[p]["n"])))), None)
            # "Pikku prinsessa" = "Pikku prinsessa ja puoli valtakuntaa"
            sama = sama or next((p for p in pidetty if min(len(p), len(k)) >= 12 and min(p.count(" "), k.count(" ")) and (p + " ").startswith(k + " ") | (k + " ").startswith(p + " ")), None)
            if sama and not re.search(r"\d|\bi{1,3}\b", f"{k} {sama}"):
                pidetty[sama]["ali"].append(b["n"])
            else:
                b["ali"] = []
                pidetty[k] = b
        for v in alias[lid].values():
            v[:] = [a for a in v if "nigger" not in a.lower()]
        for vanha, uusi in nimi_k[s].items():
            i = next(i for i, r in enumerate(oma) if nrm(r["n"]) == nrm(vanha))
            lisaa[lid].append({"n": uusi, "sijalle": i, "a": sorted((oma[i]["a"] | {nrm(a) for a in alias[lid].pop(oma[i]["n"], [])}) - {av(uusi)})})
            nimet_pois[lid].append(oma[i]["n"])
        L = len(oma)
        for k, b in pidetty.items():
            osuus = 0.5 if b["single"] else 0.65 if len(b["aanite"]) >= 3 else 0.85
            x = {"n": b["n"], "sijalle": int(L * osuus)}
            if " - " in b["n"]:
                x["n"], *loput = b["n"].split(" - ")
                b["ali"] += [b["n"], *loput]
            if b["ali"]:
                x["a"] = b["ali"]
            lisaa[lid].append(x)
        # Yleiset listat: sinkut ja tunnetut, joiden vuosi on tiedossa.
        for l in YL:
            omat = [(IX[l][nrm(r["n"])]) for r in oma if nrm(r["n"]) in IX[l]]
            if l != "hitit-biisit" and len(omat) < 0.4 * len(oma):
                continue        # artisti ei kuulu tähän listaan
            paikat = sorted(i for i, r in omat)
            C = collections.Counter(t for i, r in omat for t in r["t"])
            yhteiset = {t for t, n in C.items() if n >= 0.75 * len(omat)} if omat else set()
            lisat = 0
            for k, b in B.items():
                if "n" not in b or k in pois_k["yleiset"] or b["vuosi"] < 1955 or b["vuosi"] > 2026 or not (b["single"] or b["sija"] < 40 or len(b["aanite"]) >= 4):
                    continue
                vk = b["vuosi"] // 10 * 10
                if b.get("alku", 9999) < vk:
                    continue
                r = IX[l].get(k) or IX[l].get(av(b["n"]))
                if l == "hitit-biisit":
                    t = ["suomi", f"suomi-{vk}", f"v-{vk}"]
                    if r and (set(t) <= r[1]["t"] or "suomi" not in r[1]["t"]):
                        continue
                else:
                    if r:
                        continue
                    sanat = set(b["n"].lower().split())
                    t = [x for x in yhteiset if x not in ("suomeksi", "englanniksi")]
                    if l == "perinne-biisit-fi":
                        if "suomeksi" in yhteiset and not sanat & ENG:
                            t.append("suomeksi")
                        elif "englanniksi" in yhteiset:
                            t.append("englanniksi")
                nimi = r[1]["n"] if r else b["n"]
                e = nahty[l].get(nrm(nimi))
                if e:
                    e["t"] = sorted({*e["t"], *t})
                    continue
                osuus = min(0.95, 0.5 if b["single"] else 0.7) if b["sija"] >= 40 else b["sija"] / max(40, len(oma))
                x = {"n": nimi, "sijalle": paikat[int(len(paikat) * osuus)] if paikat else len(YL[l]) * 2 // 3, "t": sorted(t)}
                nahty[l][nrm(nimi)] = x
                lisaa[l].append(x)
                lisat += 1
        print(f"{s:26} oli {L:3} biisejä MB:ssa {len(B):4} uusia {len(pidetty):3}  " + ("; ".join(b["n"] + ("*" if b["single"] else "") for b in pidetty.values()) if "-v" in sys.argv else ""))
    d = {"lisaa": {l: v for l, v in lisaa.items() if v}, "alias": {l: {n: sorted(set(a)) for n, a in v.items() if a} for l, v in alias.items()}}
    d["pois"] = dict(nimet_pois)
    if OMAT.exists():
        for avain, v in json.loads(OMAT.read_text()).items():
            for l, x in v.items():
                if avain in ("suosio",):
                    d.setdefault(avain, {}).setdefault(l, {}).update(x)
                elif avain == "alias":
                    for n, a in x.items():
                        d["alias"].setdefault(l, {}).setdefault(n, []).extend(a)
                else:
                    d.setdefault(avain, {}).setdefault(l, []).extend(x)
    ULOS.write_text(json.dumps(d, ensure_ascii=False, indent=1))
    print({l: len(v) for l, v in d["lisaa"].items()}, "aliaksia", sum(len(a) for v in d["alias"].values() for a in v.values()))


OMAT = HAK / "kerays" / "x1-suomituotanto-kasin.json"
ULOS = HAK / "data" / "korjaukset" / "x1-suomituotanto.json"

if __name__ == "__main__":
    {"hae": hae, "kokoa": kokoa}[sys.argv[1]]()
