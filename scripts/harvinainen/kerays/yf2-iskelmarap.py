"""Levyjahdin korjaukset, yf2: iskelmän, rapin ja popin suomalaisartistit, joilla ei ole omaa "Nimeä X:n biisi" -kysymystä.

    python3 scripts/harvinainen/kerays/yf2-iskelmarap.py hae      Deezer -> valimuisti/yf2/dz-*.json
    python3 scripts/harvinainen/kerays/yf2-iskelmarap.py kokoa    data/korjaukset/yf2-iskelmarap.json

Lisälähteet samassa välimuistissa: soittolistat.json (valimuisti/yf2/soitto*.py) ja arvaukset.json (valimuisti/yf2/arvaa.py).
Artistit: yf2-iskelmarap.txt (nimi|mies/nainen/yhtye|tyylit|muut hakunimet), käsin tehdyt korjaukset samassa
tiedostossa riveillä "id: Nimi = 123", "väärä artisti: Nimi", "pois: biisi; biisi", "vuosi: biisi = 1975".
"""
import collections, functools, html, importlib.util, json, math, re, sys, threading, time, unicodedata, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HAK = Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("x1", HAK / "kerays" / "x1-suomituotanto.py")
x1 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(x1)
nrm, av, siisti, lista, slug = x1.nrm, x1.av, x1.siisti, x1.lista, importlib.import_module("nimet").slug
VM = HAK / "valimuisti" / "yf2"
KASIN = HAK / "kerays" / "yf2-iskelmarap.txt"
ULOS = HAK / "data" / "korjaukset" / "yf2-iskelmarap.json"

ART, ID, VAARA, POIS, VUOSI, NIMI, KOHTA, ALKU = [], {}, set(), set(), {}, {}, {}, {}
for r in KASIN.read_text().splitlines():
    if not r.strip() or r.startswith("#"):
        continue
    if m := re.match(r"(id|väärä artisti|pois|vuosi|nimi|sija|alku): *(.*)", r):
        for x in filter(None, map(str.strip, m[2].split(";"))):
            a, _, b = x.partition(" = ")
            if m[1] == "id":
                ID.setdefault(a, []).append(int(b))
            elif m[1] == "väärä artisti":
                VAARA.add(a)
            elif m[1] == "pois":
                POIS.add(av(x))
            elif m[1] == "vuosi":
                VUOSI[av(a)] = int(b)
            elif m[1] == "sija":
                KOHTA[av(a)] = int(b)
            elif m[1] == "alku":
                ALKU[a] = int(b)
            else:
                NIMI[av(a)] = b
        continue
    n, laji, tyylit, *muut = r.split("|")
    if n not in [a[0] for a in ART]:
        ART.append((n, laji, tyylit.split(","), [n, *(muut[0].split(";") if muut else [])]))

RUUHKA = [0]
_l, _t = threading.Lock(), [0.0]


def dz(polku):
    for _ in range(8):
        with _l:
            t = max(time.time(), _t[0])
            _t[0] = t + 0.12
        time.sleep(max(0, t - time.time()))
        try:
            with urllib.request.urlopen(urllib.request.Request("https://api.deezer.com/" + polku, headers=x1.UA), timeout=20) as r:
                d = json.load(r)
            if "error" not in d:
                return d
            if d["error"].get("code") != 4:
                return {}
            RUUHKA[0] += 1
        except Exception as e:  # noqa: BLE001
            print("  uusi yritys", str(e)[:50], flush=True)
        time.sleep(1.5)
    return {}


def puhdas(t):
    """HTML-koodit, erillisistä merkeistä kootut ääkköset ja reunojen roskat pois."""
    return unicodedata.normalize("NFC", html.unescape(t)).strip(" …_\u200b").replace("’", "'").replace("´", "'")


def rivi(t, al="", v=0, tyyppi="top"):
    return {"t": t["title"], "p": t["duration"], "r": t.get("rank", 0), "al": al or t.get("album", {}).get("title", ""), "v": v, "ty": tyyppi,
            "a": t["artist"]["name"], "ai": t["artist"]["id"]}


def ehdokkaat(x):
    """Samannimiset artistit; suosituimpien kappaleiden lista on tyhjä, jos ne on estetty hakumaassa, joten sitä ei käytetä."""
    f = VM / f"dz-{slug(x[0])}.json"
    d = json.loads(f.read_text()) if f.exists() else None
    if d is None or not d or "top" in d[0]:
        ehd = {}
        for h in x[3]:
            for a in dz("search/artist?limit=25&q=" + urllib.parse.quote(h)).get("data", []):
                if nrm(a["name"]) in map(nrm, x[3]):
                    ehd[a["id"]] = {"id": a["id"], "nimi": a["name"], "fanit": a["nb_fan"], "levyja": a["nb_album"]}
        d = sorted(ehd.values(), key=lambda a: -a["fanit"])
        f.write_text(json.dumps(d, ensure_ascii=False))
    return [a for a in d if a["id"] in ID[x[0]]] if x[0] in ID else d[:4]


def suomalainen(rs):
    """Levy on suomalainen, jos äänitteiden ISRC-tunnus alkaa FI:llä tai nimet ovat suomea (samannimisiä on myös Saksassa ja Virossa)."""
    fi = sum(r["i"][:2] == "FI" for r in rs)
    return bool(rs) and (fi >= 0.4 * len(rs) or sum(varma_suomi(siisti(puhdas(r["t"]))[0]) for r in rs) >= 0.6 * len(rs))


def syva(x):
    """Levyt kokonaan. Samannimisen ulkomaalaisen levyt karsiutuvat levy kerrallaan; jos viisi ensimmäistä on vieraita, artisti ohitetaan."""
    if x[0] in VAARA:
        return
    for a in ehdokkaat(x):
        f = VM / f"alb-{a['id']}.json"
        if f.exists() or not a["levyja"]:
            continue
        albumit, o = [], 0
        while o < 400:
            d = dz(f"artist/{a['id']}/albums?limit=100&index={o}")
            albumit += d.get("data", [])
            o += 100
            if not d.get("next"):
                break
        nahty = {}
        for al in albumit:      # sama levy moneen kertaan: vanhin riittää
            k = nrm(al["title"])
            if k not in nahty or al["release_date"] < nahty[k]["release_date"]:
                nahty[k] = al
        jono = sorted(nahty.values(), key=lambda al: -al.get("fans", 0))[:80]
        ulos, vieraita, omia = [], 0, 0
        for al in jono:
            rs = [{**rivi(t, al["title"], int(al["release_date"][:4] or 0), al["record_type"]), "i": t.get("isrc", ""), "lid": al["id"]}
                  for t in dz(f"album/{al['id']}/tracks?limit=200").get("data", []) if t["artist"]["id"] == a["id"]]
            ok = suomalainen(rs)
            omia += ok
            vieraita += not ok and bool(rs)
            ulos += [{**r, "ok": ok} for r in rs]
            if vieraita >= 5 and not omia or vieraita > 8 + 3 * omia:
                break
        if omia:        # yhteisjulkaisut ja kokoelmat, joita ei ole artistin levyissä
            on = {r["t"] for r in ulos}
            for o in (0, 100, 200):
                d = dz(f"search?q={urllib.parse.quote(a['nimi'])}&limit=100&index={o}")
                ulos += [{**rivi(t), "i": t.get("isrc", ""), "ok": True} for t in d.get("data", []) if t["artist"]["id"] == a["id"] and t["title"] not in on and t.get("isrc", "")[:2] == "FI"]
                if not d.get("next"):
                    break
        f.write_text(json.dumps(ulos, ensure_ascii=False))
        print(time.strftime("%H:%M:%S"), x[0], a["id"], a["fanit"], "levyjä", len(jono), "omia", omia, "vieraita", vieraita, "kappaleita", len(ulos), flush=True)


def hae():
    ryhma = collections.Counter()
    jono = []
    for x in ART[-int(sys.argv[2]) if len(sys.argv) > 2 else 0:]:       # iskelmä, rap ja pop vuorotellen
        ryhma[x[2][0]] += 1
        jono.append((ryhma[x[2][0]] * (0.5 if x[2][0] == "isk" else 1), x))
    with ThreadPoolExecutor(6) as ex:
        for _ in ex.map(syva, [x for _, x in sorted(jono, key=lambda j: j[0])]):
            pass
    print("VALMIS", time.strftime("%H:%M:%S"), flush=True)


def mb():
    """MusicBrainzin äänitteet rapille ja popille sekä niille, joilta Deezeristä löytyi vain vähän: osa levyistä puuttuu hakumaasta."""
    def yksi(x):
        f = VM / f"mb-{slug(x[0])}.json"
        if f.exists() or x[0] in VAARA:
            return
        d = x1.pyynto("artist", {"query": " OR ".join(f'artist:"{n}"' for n in x[3]), "limit": 25})
        a = [a for a in (d or {}).get("artists", []) if nrm(a["name"]) in map(nrm, x[3]) and
             (a.get("country") == "FI" or "Finland" in json.dumps([a.get("area"), a.get("begin-area")]) or re.search("finnish|suomi", json.dumps(a.get("tags", []))))]
        ulos = []
        for a in a[:2]:
            o = 0
            while o < 1500:
                r = x1.pyynto("recording", {"artist": a["id"], "limit": 100, "offset": o, "inc": "artist-credits"})
                rs = (r or {}).get("recordings", [])
                ulos += [{"t": r["title"], "p": (r.get("length") or 0) // 1000, "d": r.get("disambiguation", ""), "v": int((r.get("first-release-date") or "0")[:4] or 0),
                          "eka": r["artist-credit"][0]["artist"]["id"] == a["id"]} for r in rs if not r.get("video")]
                o += 100
                if not rs or o >= r["recording-count"]:
                    break
        f.write_text(json.dumps(ulos, ensure_ascii=False))
        print(time.strftime("%H:%M:%S"), "mb", x[0], len(ulos), flush=True)
    jarj = {"rap": 0, "pop": 1, "isk": 2}
    with ThreadPoolExecutor(1) as ex:
        list(ex.map(yksi, sorted(ART, key=lambda x: jarj[x[2][0]])))


# ---------------------------------------------------------------- kokoaminen
VIERAS = set("nicht ich und der das ist zu von vom mein meine dein voor ik ogen el los las que tengo soy playa noche corazon amor amo um uma sua di il che non fuori som och pa mig dig jag "
             "noel navidad habitacion todo llega tiempo debo hacer nose sola nacht stille weihnacht adios bella ciao mio mia cuore vita per sempre mucho buenas dias ar du det ett vill haide fir vino le les des est je mon o e yo quiero ya te esta".split())
FI_MUOTO = re.compile(r"(ssa|sta|lta|lla|lle|ksi|nen|mme|tte|kaan|aan|een|iin|uun|inen|uus|ton|lee|vat|taa|kaa|jat|set)$|uo|ie[ln]|yy|aa|uu")
MUU = re.compile(r"^(bonus track.*|alkumusiikki|loppumusiikki|luku|kappale|osa|chapter|track|raita|numero|jakso|kohtaus|alkusoitto|valisoitto|prologi|epilogi|johdanto|loppusanat|alkusanat|tunnari|tunnussavel\w*|tervehdys\w*)( \d+)?$"
                 r"|\b(op \d+|act [i\d]+|bwv|kv? ?\d{3}|no \d+|arr|audiobook|aanikirja|sketsi|mainos\w*|haastattelu\w*|instr\w*|playback|remix\w*|rmx|karaoke\w*|live|livena|versio|version|edit|mix|sped up|slowed|nightcore|a cappella|intro|outro|skit|interlude|demo|potpuri|potpurri|puhe\w*|medley|potpourri|valikko|aaria|oopperasta|operetista|elokuvasta|savelmia)\b|(sikerma|intro|outro|livena)$")
SANAT = {"suomeksi": collections.Counter(), "englanniksi": collections.Counter()}


@functools.lru_cache(maxsize=None)
def kieli(n):
    """suomeksi, englanniksi tai None biisin nimestä (sama päättely kuin v1-tuotanto.py)."""
    if not SANAT["suomeksi"]:
        for r in lista("perinne-biisit-fi"):
            for k in SANAT:
                if k in r["t"]:
                    SANAT[k].update(nrm(r["n"]).split())
    w = nrm(n).split()
    if "å" in n.lower() or set(w) & {"och", "inte", "hinner", "liten", "valsen", "kvinna", "vissla", "drommar", "karlek", "nar", "karl"}:
        return None
    fi, en = SANAT["suomeksi"], SANAT["englanniksi"]
    if set(w) & VIERAS and sum(x in VIERAS or (not fi[x] and not FI_MUOTO.search(x)) for x in w) * 2 >= len(w) or re.search(r"[^a-zåäöéü0-9 ',.!?&:/()’-]", n.lower()):
        return None
    p = sum(math.log((fi[x] + .5) / (en[x] + .5) / 3) if fi[x] + en[x] else (0.6 if FI_MUOTO.search(x) else -0.8) for x in w) + (2 if re.search("[äö]", n.lower()) else 0)
    return "suomeksi" if p > 0 else "englanniksi" if all(en[x] >= 2 and en[x] > fi[x] for x in w) else None


@functools.lru_cache(maxsize=None)
def varma_suomi(n):
    """Tiukempi: vähintään puolet sanoista on suomenkielisistä biiseistä tuttuja tai nimessä on ä/ö ja suomen pääte."""
    w = nrm(n).split()
    tuttu = [SANAT["suomeksi"][x] > max(1, 2 * SANAT["englanniksi"][x]) for x in w]
    return kieli(n) == "suomeksi" and 2 * sum(tuttu) >= len(w) and all(t or FI_MUOTO.search(x) for t, x in zip(tuttu, w)) and not re.search("[éèêëçñíóúáàìîôûüß]", n.lower())


def suomea(n):
    """Suomen äänteitä noudattava nimi ilman englannin sanoja: kelpaa suomeksi, kun artisti laulaa suomeksi (Kultareunapilvet)."""
    w = [x for x in nrm(n).split() if not x.isdigit()]
    kieli("a")
    return bool(w) and not set(w) & VIERAS and not re.search("[cqwxzåšžéèêëçñíóúáàìîôûüß/]", n.lower()) and \
        all(SANAT["englanniksi"][x] <= SANAT["suomeksi"][x] and len(x) > 1 and (x[-1] in "aeiouylnrst") and not re.match("(th|sh|wh|bl|gl|fl|pl|sw|kn|gr|dr|br|cr)", x) for x in w)


SUOMEKSI = collections.defaultdict(lambda: [0, 0])      # artisti -> suomenkielisiä, kaikkiaan
suomenkielinen = lambda a: SUOMEKSI[a][1] >= 3 and SUOMEKSI[a][0] >= 0.6 * SUOMEKSI[a][1]


ISO = collections.defaultdict(collections.Counter)      # sana -> kirjoitusasut muualla kuin nimen alussa
isot = lambda n: len(n.split()) > 1 and all(not w[:1].isalpha() or w[:1].isupper() for w in n.split())


def kirjain(n):
    """Otsikko Kuten Tämä -> Otsikko kuten tämä; erisnimet säilyvät."""
    n = re.sub(r"(?<!\w)(MÄ|SÄ|ET|OO|EI|SUN|MUN|OON|MUA|SUA)(?!\w)", lambda m: m[0].lower(), n) if not n.isupper() else n
    n = re.sub(r" -(?=\w)", " - ", n)
    n = re.sub(r"\s*\([^)]*$", "", n)
    if kieli(n) != "suomeksi":
        return n.title() if n.isupper() and len(n) > 5 else n[:1].upper() + n[1:]
    if not (isot(n) or n.isupper()):
        return n[:1].upper() + n[1:]
    ws = []
    for i, w in enumerate(n.split()):
        c = ISO[w.lower().strip("(),.!?")]
        ylin = c.most_common(1)[0][0] if c else None
        pieni = ylin if ylin and c[ylin] >= 2 and c[ylin] > 0.75 * sum(c.values()) else w.lower()
        w2 = w.lower().replace(w.lower().strip("(),.!?"), pieni.strip("(),.!?")) if pieni else w.lower()
        ws.append(w2 if i else w2[:1].upper() + w2[1:])
    return " ".join(ws)


SAMA = lambda a: re.sub(r"(.)\1+", r"\1", a.replace(" ", ""))
TAGIT = {"isk": ["g-iskelma", "iskelma"], "rap": ["g-rap", "rap"], "pop": ["g-pop", "pop"]}
TYYLILISTA = {"isk": "perinne-iskelma", "rap": "perinne-fi-rap", "pop": "perinne-fi-pop"}


def keraa(x):
    """avain -> biisin tiedot"""
    B = {}
    for a in ehdokkaat(x):
        f = VM / f"alb-{a['id']}.json"
        d = json.loads(f.read_text()) if f.exists() else []
        levyt = collections.defaultdict(list)
        for r in d:
            levyt[r.get("lid")].append(r)
        selva = x[0] in ID or sum(suomalainen(rs) for rs in levyt.values()) >= 0.75 * len(levyt)      # ei sekoitu samannimiseen
        for lid, rs in levyt.items():
            if lid and not suomalainen(rs) and x[0] not in ID:
                continue
            if x1.VERSIO.search(re.sub(r"\d{4}|single|radio|mono|bonus|original\w*|early", "", rs[0]["al"], flags=re.I)) and lid:
                continue
            for r in rs:
                r["t"] = re.sub(r"\bF(ea)?t\b", lambda m: m[0].lower(), puhdas(r["t"]))
                if (r["p"] and not 70 <= r["p"] <= 600) or " / " in r["t"] or re.search("[:#]", r["t"]):
                    continue
                n, versio = siisti(re.sub(r"\s*-\s*(\d{4} )?(- )?(digital )?remaster.*$", "", r["t"], flags=re.I))
                n = re.sub(r"\s*[\(\[]([^\)\]]*)$", "", n).strip()
                k = av(n)
                if not k or len(n) > 60 or MUU.search(k) or x1.PUHE.search(n) or k.isdigit() and int(k) < 100 or not selva and r["i"][:2] != "FI" and not varma_suomi(n):
                    continue
                b = B.setdefault(k, {"nimet": collections.Counter(), "puhdas": 0, "r": 0, "levyt": set(), "single": 0, "v": []})
                b["nimet"][n] += 1
                b["puhdas"] += not versio
                b["r"] = max(b["r"], r["r"] if r["r"] != 100000 else 0)      # 100000 = ei tietoa
                b["levyt"].add(lid)
                b["single"] |= r["ty"] in ("single", "ep") and len(rs) <= 6
                iv = int(r["i"][5:7]) if re.match(r"FI\w{3}\d{7}$", r["i"]) else None
                iv = iv and (1900 + iv if iv > 27 else 2000 + iv)
                b["v"].append((iv, r["v"], r["ty"]))
    f = VM / f"mb-{slug(x[0])}.json"
    for r in json.loads(f.read_text()) if f.exists() else []:
        if not r["eka"] or r["p"] and not 70 <= r["p"] <= 600 or " / " in r["t"] or re.search("[:#]", r["t"]) or x1.VERSIO.search(re.sub(r"\d{4}|single|radio|bonus|album", "", r["d"])):
            continue
        n, versio = siisti(puhdas(r["t"]))
        k = av(n)
        if not k or len(n) > 60 or MUU.search(k) or x1.PUHE.search(n) or k.isdigit() and int(k) < 100:
            continue
        b = B.setdefault(k, {"nimet": collections.Counter(), "puhdas": 0, "r": 0, "levyt": set(), "single": 0, "v": []})
        b["nimet"][n.replace("’", "'")] += 2
        b["puhdas"] += not versio
        b["mbv"] = min(filter(None, (b.get("mbv"), r["v"])), default=None)
    return {k: b for k, b in B.items() if b["puhdas"]}


def vuosi(b, alku):
    """Alkuperäinen vuosi: ISRC-vuosi ennen 1986 on annettu takautuvasti alkuperäisen levytyksen mukaan; muuten vain uusilta artisteilta, joiden levyjä ei ole julkaistu uudelleen."""
    vanhat = [i for i, v, t in b["v"] if i and i < 1986]
    if vanhat:       # vanhimpien laulajien uudelleenjulkaisuilla on 1980-luvun tunnuksia
        return min(vanhat) if alku > 1965 or min(vanhat) < 1976 else None
    if alku >= 1995:
        ehd = [min(i, v) if v else i for i, v, t in b["v"] if i]
        return min(ehd) if ehd and min(ehd) >= alku else None
    return None


def kokoa():
    oma = {l: lista(l) for l in ("perinne-biisit-fi", "perinne-iskelma", "perinne-fi-rap", "perinne-fi-pop", "perinne-fi-nainen", "uudet-kirjain-fi", "uudet-kaksisanaa-fi", "hitit-biisit")}
    ulkolista = lista("perinne-biisit-ulk")
    ulk = {a for r in ulkolista for a in r["a"]}
    on = {l: {a: r for r in rs for a in r["a"]} for l, rs in oma.items()}
    tiivis = {l: {SAMA(a): r for a, r in d.items()} for l, d in on.items()}
    sijaluku = {r["n"]: i / len(oma["perinne-biisit-fi"]) for i, r in enumerate(oma["perinne-biisit-fi"])}
    data = [(x, keraa(x)) for x in ART if x[0] not in VAARA]
    f = VM / "soittolistat.json"
    listat = json.loads(f.read_text()) if f.exists() else []
    for a, n in [(av(x[0]), max(b["nimet"], key=b["nimet"].get)) for x, B in data for b in B.values()] + [(av(r["a"]), siisti(puhdas(r["t"]))[0]) for r in listat]:
        SUOMEKSI[a][0] += kieli(n) == "suomeksi"
        SUOMEKSI[a][1] += 1
    for n in [r["n"] for r in oma["perinne-biisit-fi"]] + [n for _, B in data for b in B.values() for n in b["nimet"]]:
        if not isot(n) and not n.isupper():
            for w in n.split()[1:]:
                w = w.strip("(),.!?")
                ISO[w.lower()][w] += 1
    uudet = {}
    for x, B in data:
        paras = sorted(B, key=lambda k: -B[k]["r"])
        vuodet = sorted(v for b in B.values() for i, v, t in b["v"] if v) or [0]
        isrc = sorted(i for b in B.values() for i, v, t in b["v"] if i) or [0]
        alku = ALKU.get(x[0]) or isrc[len(isrc) // 20]
        for k, b in B.items():
            if k in POIS:
                continue
            n = NIMI.get(k) or kirjain(max(b["nimet"], key=lambda n: (not isot(n) and not n.isupper(), b["nimet"][n])))
            ali = []
            if " - " in n or "(" in n:
                osat = [o for o in re.split(r"\s+-\s+|\s*\(|\)\s*", n) if av(o)]
                if not n.startswith("(") and len(av(osat[0])) > 3:
                    # vieraskielinen alkunimi ei yksin kelpaa suomalaiseksi biisiksi, suomenkielinen lisänimi kelpaa
                    ali, n = [n, *osat[1:]] if len(osat) == 2 and len(av(osat[1])) > 5 and varma_suomi(osat[1]) else [n], osat[0]
                    ali = [a for a in ali if not re.search(r"\b(feat|ft|sung|prod|with|orchestra)\b", a, re.I)]
            n = n.replace("´", "'").replace("`", "'").strip(" .,") if not n.endswith("...") else n[:-3]
            k2 = av(n)
            if len(k2) < 3 or k2 in POIS or k in on["perinne-biisit-fi"] and on["perinne-biisit-fi"][k] is None:
                continue
            u = uudet.setdefault(k2, {"n": n, "a": set(), "t": set(), "tyyli": set(), "sukup": set(), "r": 0, "levyt": 0, "single": 0, "vuosi": None, "art": [], "sija": 999})
            u["a"] |= {a for a in ali if av(a) != k2}
            u["tyyli"].add(x[2][0])
            u["sukup"].add(x[1])
            u["r"] = max(u["r"], b["r"])
            u["levyt"] += len(b["levyt"])
            u["single"] |= b["single"]
            u["sija"] = min(u["sija"], paras.index(k))
            u["art"].append(x[0])
            v = VUOSI.get(k2) or vuosi(b, alku)
            u["vuosi"] = min(filter(None, (v, u["vuosi"])), default=None)
            # vanhan artistin levytys ilman varmaa vuotta tai uuden iskelmäartistin tuttu laulu: cover on mahdollinen, ei vuotta
            u["epavarma"] = u.get("epavarma") or not v or k2 not in VUOSI and v >= 1986 and x[2][0] == "isk" and k2 in on["perinne-biisit-fi"]
    # tavalliset sanat ja sanaparit, jotka Deezerin haku vahvisti suomalaisen (ISRC FI) biisin nimeksi
    laji = {}
    for r in lista("suomalaiset"):
        for a in r["a"]:
            laji.setdefault(a, r["t"] & {"mies", "nainen", "yhtye"})
    tyyli = {a: y for l, y in (("suomart-pop", "pop"), ("tyylit-artistit-hiphop", "rap"), ("tyylit-artistit-iskelma", "isk")) for r in lista(l) if y == "pop" or "Q33" in r["t"] for a in r["a"]}
    f = VM / "arvaukset.json"
    for t, o in (json.loads(f.read_text()) if f.exists() else {}).items():
        k = av(t)
        o = {a: v for a, v in o.items() if not re.search(r"karaoke|orkesteri|orchestra|kuoro|choir|quartet|ensemble|sinfoni", a, re.I)}
        if not o or k in uudet or k in POIS or MUU.search(k) or kieli(t) != "suomeksi":
            continue
        art = [av(a) for a in o]
        uudet[k] = {"n": t, "a": set(), "t": set(), "tyyli": {tyyli[a] for a in art if a in tyyli}, "sukup": {x for a in art for x in laji.get(a, ())}, "r": max(v[0] for v in o.values() if v),
                    "levyt": 0, "single": len(o) > 1, "vuosi": None, "epavarma": True, "art": [], "sija": 9}
    # käyttäjien suomalaisilta soittolistoilta (Deezer, 60 hakua) kappaleet, joiden ISRC alkaa FI:llä; n = monellako listalla
    listoilla = {}
    for r in listat:
        n, versio = siisti(re.sub(r"\s*-\s*(\d{4} )?(- )?(digital )?remaster.*$", "", re.sub(r"\bF(ea)?t\b", lambda m: m[0].lower(), puhdas(r["t"])), flags=re.I))
        n = NIMI.get(av(n)) or kirjain(re.sub(r"\s*[\(\[]([^\)\]]*)$", "", n).strip())
        a, k = av(r["a"]), av(n)
        if not k or len(n) > 60 or MUU.search(k) or x1.PUHE.search(n) or re.search("[:#/]", n) or not 70 <= r["p"] <= 600 or k in POIS or k.isdigit() and int(k) < 100 or re.search(r"karaoke|sinfoni|orchestra", a):
            continue
        ali = []
        if " - " in n:
            ali, n = [n], n.split(" - ")[0]
        elif "(" in n and not n.startswith("("):
            ali, n = [n], re.sub(r"\s*\(.*", "", n)
        k = av(n)
        if not k or k in POIS:
            continue
        if len(k) < 3 or re.search(r"\wPt\.|\($", n):
            continue
        listoilla[k] = listoilla.get(k, 0) + r["n"]
        u = uudet.setdefault(k, {"n": n, "a": set(), "t": set(), "tyyli": set(), "sukup": set(), "r": r["r"], "levyt": 0, "single": 0, "vuosi": None, "epavarma": True, "art": [], "sija": 999})
        u["art"].append(r["a"])
        u["a"] |= {x for x in ali if av(x) != k}
        u["tyyli"] |= {tyyli[a]} if a in tyyli else set()
        u["sukup"] |= laji.get(a, set())
    lisaa = collections.defaultdict(list)
    tilasto = collections.Counter()
    esim = collections.defaultdict(list)
    for k, u in uudet.items():
        ki = kieli(u["n"]) or ("suomeksi" if suomea(u["n"]) and any(suomenkielinen(av(a)) for a in u["art"]) else None)
        t = {"suomalainen", *u["sukup"], *([ki] if ki else [])} | {t for y in u["tyyli"] for t in TAGIT[y]}
        kohta = KOHTA.get(k) or (0.35 if u["sija"] < 3 and (u["single"] or u["levyt"] >= 4) else 0.5 if u["single"] and u["r"] > 100000 or u["levyt"] >= 8 else 0.65 if u["single"] or u["levyt"] >= 4 or u["sija"] < 10 else 0.85 if u["levyt"] >= 2 else 0.95)

        if k not in KOHTA and listoilla.get(k, 0) > 1:
            kohta = min(kohta, next(v for m, v in ((10, 0.06), (7, 0.1), (5, 0.14), (3, 0.22), (2, 0.34)) if listoilla[k] >= m))
        # suomalaisen laulama ulkomainen hitti (Can't Buy Me Love) ei ole suomalainen biisi
        if ki != "suomeksi" and len(k.split()) > 1 and k in ulk and k not in on["perinne-biisit-fi"]:
            tilasto["ulkomaisia covereita pois"] += 1
            continue
        r0 = on["perinne-biisit-fi"].get(k)
        osuus = max(0.02 if u["sija"] < 5 else 0.1, sijaluku[r0["n"]]) if r0 else None

        def lis(l, tagit=(), k=k, u=u, kohta=kohta):
            r = on[l].get(k) or (tiivis[l].get(SAMA(k)) if len(k) > 7 and not re.search(r"\d", k) else None)
            if r:
                puuttuu = sorted(set(tagit) - r["t"] - ({"suomeksi", "englanniksi"} if r["t"] & {"suomeksi", "englanniksi"} else set())) if l == "perinne-biisit-fi" else []
                if puuttuu:
                    if not (varma_suomi(u["n"]) or ki == "englanniksi"):       # tutun biisin kieli vain varmasti
                        puuttuu = [z for z in puuttuu if z not in ("suomeksi", "englanniksi")]
                    if not puuttuu:
                        return False
                    lisaa[l].append({"n": r["n"], "t": puuttuu})
                    tilasto["tageja"] += 1
                return False
            L = len(oma[l])
            if osuus and k not in KOHTA:
                kohta = osuus
            sija = kohta if kohta > 1 else int(kohta * L)
            sija = int(sija * L / len(oma["perinne-biisit-fi"])) if kohta > 1 and l not in ("perinne-biisit-fi",) and L < 25000 else sija
            z = {"n": u["n"], "sijalle": max(20, sija)}
            if u["a"]:
                z["a"] = sorted(u["a"])
            if tagit:
                z["t"] = sorted(tagit)
            lisaa[l].append(z)
            tilasto[l] += 1
            return True
        if lis("perinne-biisit-fi", t):
            for a in u["art"][:1]:
                esim[a].append(u)
        for y in u["tyyli"]:
            lis(TYYLILISTA[y])
        if "nainen" in u["sukup"]:
            lis("perinne-fi-nainen")
        if k[0] in "skmtphal":
            lis("uudet-kirjain-fi")
        if len(nrm(u["n"]).split()) == 2:
            lis("uudet-kaksisanaa-fi")
        if u["vuosi"] and not u["epavarma"] and u["vuosi"] >= 1960 and (u["single"] or u["levyt"] >= 3 or u["r"] > 150000 or k in KOHTA):
            v = u["vuosi"] // 10 * 10
            if k not in on["hitit-biisit"]:
                lis("hitit-biisit", ["suomi", f"suomi-{v}", f"v-{v}"], kohta=KOHTA.get(k) or max(kohta, 0.5))
    for l in lisaa:         # sama uusi nimi kahdesti (Muuttunut maailma / Muuttunut Maailma) pois
        nahty = {}
        for z in lisaa[l]:
            nahty.setdefault((av(z["n"]), "sijalle" in z), z)
        lisaa[l] = list(nahty.values())
    ULOS.write_text(json.dumps({"lisaa": lisaa}, ensure_ascii=False).replace("}, {", "},\n{"))
    print(dict(tilasto))
    if "-v" in sys.argv:
        for a, us in esim.items():
            us.sort(key=lambda u: (-u["single"], -u["r"]))
            print(f"## {a} {len(us)}: " + "; ".join(f"{u['n']}{'*' if u['single'] else ''}[{u['r'] // 1000}/{u['levyt']}/{u['vuosi'] or '-'}/{(kieli(u['n']) or '?')[0]}]" for u in us[:int(sys.argv[-1])]))


if __name__ == "__main__":
    {"hae": hae, "mb": mb, "kokoa": lambda: kokoa()}[sys.argv[1]]()
