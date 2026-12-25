"""Levyjahdin korjaukset, yh1: suomalaisten artistien biisit, joita Deezer ei näyttänyt, MusicBrainzista.

    python3 scripts/harvinainen/kerays/yh1-puuttuvat.py mb       MusicBrainz -> valimuisti/yh1/ (id:t, julkaisut, äänitteet)
    python3 scripts/harvinainen/kerays/yh1-puuttuvat.py tee      data/korjaukset/yh1-puuttuvat.json

Suodatus, kieli ja kirjoitusasu: yf1-suomirock.py ja yf2-iskelmarap.py.
"""
import collections, importlib.util, json, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HAK = Path(__file__).resolve().parents[1]


def lataa(nimi, tiedosto):
    s = importlib.util.spec_from_file_location(nimi, HAK / "kerays" / tiedosto)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


yf1, yf2 = lataa("yf1", "yf1-suomirock.py"), lataa("yf2", "yf2-iskelmarap.py")
x1, nrm, av, lista = yf1.x1, yf1.nrm, yf1.av, yf1.lista
VM = HAK / "valimuisti" / "yh1"
ULOS = HAK / "data" / "korjaukset" / "yh1-puuttuvat.json"
EKAT = """Fintelligens;Tiktak;Ruudolf;Diandra;Behm;Prinssi Jusuf;Kapasiteettiyksikkö;Tehosekoitin;Ultra Bra;Don Huonot;Kemopetrol;Neljä Ruusua;Miljoonasade;Hassisen Kone;Sielun Veljet;Mamba;Yölintu;Danny;Markku Aro;
Tapio Rautavaara;Olavi Virta;Laila Kinnunen;Eini;Meiju Suvas;Kake Randelin;Topi Sorsakoski;Topi Sorsakoski & Agents;Agents;Jamppa Tuominen;Matti Esko""".replace("\n", "").split(";")
TUTUT = """Hurriganes;Mikko Alatalo;Tapani Kansa;Samuli Edelmann;Juha Vainio;Johanna Kurkela;Arja Koriseva;Uniklubi;Pepe Willberg;Saara Aalto;Pariisin Kevät;Samuli Putro;Hanna Pakarinen;Tuure Kilpeläinen;Lea Laven;Tauski;Fredi;
Marion Rung;Eino Grön;Reijo Taipale;Annikki Tähti;Jukka Kuoppamäki;Mikko Kuustonen;Herra Ylppö;Mira Luoti;Jesse Kaikuranta;Kim Herold;Pate Mustajärvi;Tommi Läntinen;Waltari;Vesterinen Yhtyeineen;Rajaton;Isac Elliot;Lauri Ylönen;
Puolikuu;Virve Rosti;Georg Malmstén;Esa Pakarinen;Ressu Redford;Heikki Silvennoinen;Pete Parkkonen;Reino Nordin;Von Hertzen Brothers;Jonne Aaron;Eero Raittinen;Pyhimys;Tippa-T;Gettomasa;Laura Voutilainen;Anne Mattila;Raappana;
Asa;Paperi T;Uniikki;Brädi;Gasellit;Lord Est;Tuomas Kauhanen;Nikke Ankara;Abreu;Alma;Carola;Lasse Mårtenson;Erkki Junkkarinen;Brita Koivunen;Annikki Tähti;Armi Aavikko;Sammy Babitzin;Kristiina Hautala;Jaakko Teppo;Joel Hallikainen;
Antti Ketonen;Seija Simola;Sonja Lumme;Kaija Pohjola;Simo Silmu;Lasse Hoikka & Souvarit;Lasse Hoikka;Maarit Hurmerinta;Arja Saijonmaa;Club for Five;Juice Leskinen & Coitus Int;Katri Ylander;Paleface;Notkea Rotta;Steen1;Redrama;
Krista Siegfrids;Charles Plogman;Pasi Kaunisto;Ritva Oksanen;Viktor Klimenko;Veikko Lavi;Aikamiehet;Rauli Somerjoki;Samu Haber;Koop Arponen;Kristiina Brask;Emma Salokoski;Marko Haavisto & Poutahaukat;Mercedes Bentso;Stig;Kumikameli"""
TUTUT = list(dict.fromkeys(TUTUT.replace("\n", "").split(";")))
TYYLI2 = {"isk": "iskelma", "rap": "rap", "pop": "pop"}


# artistit, joilla on oma kysymys: nimet ovat jo listoilla, täältä vain julkaisuvuodet. slug: tyylit, laatu, kieli
ISOT = {s: (t.split(), l, k) for r, l, k in (
    ("yo:rock pop;leevi-and-the-leavings:rock pop;popeda:rock;dingo:rock pop;eppu-normaali:rock;happoradio:rock pop;movetron:pop;aikakone:pop;haloo-helsinki:pop rock;kuumaa:pop;teflon-brothers:rap pop;portion-boys:pop;hevisaurus:metalli;apulanta:rock", "yhtye", "fi"),
    ("pmmp:pop rock;nylon-beat:pop", "yhtye", "fi"), ("him:rock metalli;sunrise-avenue:rock pop", "yhtye", "en"),
    ("juice-leskinen:rock;rauli-badding-somerjoki:rock iskelma;hector:rock pop;kasmir:pop;anssi-kela:pop rock;irwin-goodman:iskelma;j-karjalainen:rock pop;lauri-tahka:pop rock;jari-sillanpaa:iskelma pop;kari-tapio:iskelma;kirka:iskelma pop rock;"
     "frederik:iskelma;vesa-matti-loiri:iskelma pop;pikku-g:rap;arttu-wiskari:pop;kaarija:rap pop;olavi-uusivirta:pop rock;cheek:rap;jukka-poika:pop;juha-tapio:pop;antti-tuisku:pop;robin-packalen:pop", "mies", "fi"),
    ("matti-ja-teppo:iskelma", "yhtye", "fi"),
    ("kikka:iskelma pop;maija-vilkkumaa:pop rock;katri-helena:iskelma;paula-koivuniemi:iskelma pop;jenni-vartiainen:pop;chisu:pop;anna-puu:pop;erin:pop;vesala:pop;sanni:pop;erika-vikman:pop iskelma;bess:pop;suvi-terasniska:iskelma pop;kaija-koo:pop", "nainen", "fi"))
    for o in r.split(";") for s, t in [o.split(":")]}


def artistit():
    """nimi -> (tyylit, laatutagit, kieli)"""
    A = {n: (t, l, k) for n, t, l, k in yf1.artistit()}
    B = {n: ([TYYLI2[t] for t in ty], [laji], "fi") for n, laji, ty, _ in yf2.ART}
    kaikki = {**B, **A}
    jarj = [n for n in EKAT if n in kaikki] + [n for n in A if n not in EKAT] + [n for n in B if n not in A and n not in EKAT]
    return {n: kaikki[n] for n in jarj}, set(A)


def lue(nimi, oletus):
    f = VM / nimi
    return json.loads(f.read_text()) if f.exists() else oletus


def kirjoita(f, d):
    v = f.with_suffix(".tmp")
    v.write_text(json.dumps(d, ensure_ascii=False))
    v.replace(f)


KASINID = {"Vilma Alina": "c839d4da-26d5-476f-8e93-ecffff5f2e76", "Dawn of Solace": "59a86277-44a0-4e69-b784-77b93f35c1fe", "Nyrkkitappelu": "bb41e608-b924-4037-9caa-d138502f238b",
           "Vasas Flora Och Fauna": "060a03a4-cc4b-4cd4-8708-dee9e9d052c7", "Kaihoro": "29e1ee38-8f03-437b-982a-adfc1ac9f348", "Hiski Salomaa": "19914c3c-e6b3-4a89-9c65-d160717ded59",
           "Kemopetrol": "ea65e66b-c6ba-465a-ba18-380423b173b4", "Gettomasa": "3d52eb30-3917-4d4b-9511-c32d84e3ce5e", "Kumikameli": "f4164dcf-a8d8-4344-9031-dbf8772bb5ec",
           "Magenta Skycode": "4f15542f-248a-4e61-868d-1e841166e7d5", "Pertti Kurikan Nimipäivät": "728f637b-0a2b-41c0-a2ff-273ab09005a4", "Noitalinna Huraa!": "dbe69d6c-fb74-4da9-8f60-7127f0fe8e72"}


def tunnus(n, ID, YF1ID):
    if n in KASINID:
        ID[n] = [[KASINID[n], "käsin", ""]]
        kirjoita(VM / "mbid.json", ID)
    if YF1ID.get(n):
        return YF1ID[n]
    if n not in ID:
        d = x1.pyynto("artist", {"query": f'artist:"{n}" OR alias:"{n}"', "limit": 25})
        if d is None:
            return []
        ehd = [a for a in d.get("artists", []) if nrm(a["name"]) == nrm(n) or any(nrm(x["name"]) == nrm(n) for x in a.get("aliases", []) or [])]
        fi = [a for a in ehd if a.get("country") == "FI" or "Finland" in json.dumps([a.get("area"), a.get("begin-area")]) or re.search("finnish|finland|suomi|suomalainen", json.dumps([a.get("tags"), a.get("disambiguation")]), re.I)]
        ID[n] = [(a["id"], a["name"] + " / " + a.get("disambiguation", ""), a.get("life-span", {}).get("begin", "")) for a in fi]
        if not fi and ehd:
            print("EI SUOMALAISTA", n, [(a["id"], a.get("country"), a.get("disambiguation")) for a in ehd[:4]], flush=True)
        kirjoita(VM / "mbid.json", ID)
    return ID[n]


def aanitteet(m):
    f = VM / f"rec-{m}.json"
    if f.exists():
        return
    ulos, o = [], 0
    while o < 4000:
        r = x1.pyynto("recording", {"artist": m, "limit": 100, "offset": o, "inc": "artist-credits"})
        if r is None:
            return
        rs = r.get("recordings", [])
        ulos += [{"t": x["title"], "p": (x.get("length") or 0) / 1000, "d": x.get("disambiguation", ""), "v": int((x.get("first-release-date") or "0")[:4] or 0),
                  "eka": x["artist-credit"][0]["artist"]["id"] == m} for x in rs if not x.get("video")]
        o += len(rs)
        if not rs or o >= r["recording-count"]:
            break
    kirjoita(f, ulos)
    print(time.strftime("%H:%M:%S"), "rec", m, len(ulos), flush=True)


def varmista():
    """valimuisti/yh1/varmista.txt: Artisti > Biisi = vuosikymmen. Löytyykö äänite MusicBrainzista tältä artistilta ja miltä vuosilta."""
    V = lue("varma.json", {})

    def yksi(r):
        a, n = re.sub(r" = \d+$", "", r).split(" > ", 1)
        if f"{a} > {n}" in V:
            return
        p = lambda x: re.sub(r'(["\\\\])', " ", x)
        d = x1.pyynto("recording", {"query": f'recording:"{p(n)}" AND artist:"{p(a)}"', "limit": 40})
        if d is not None:
            V[f"{a} > {n}"] = sorted({(int((x.get("first-release-date") or "0")[:4] or 0), x["title"]) for x in d.get("recordings", []) if x.get("score", 0) >= 70})
            kirjoita(VM / "varma.json", V)
    f = VM / "varmista.txt"
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(yksi, f.read_text().splitlines() if f.exists() else []))
    print("VARMISTETTU", len(V), flush=True)


def mb():
    A, oma1 = artistit()
    ID, YF1ID = lue("mbid.json", {}), json.loads((HAK / "valimuisti/yf1/mbid.json").read_text())
    yf1.VM = VM         # yf1.julkaisut tallentaa tähän

    def yksi(x):
        n, mita = x
        try:
            for m in tunnus(n, ID, YF1ID)[:1]:
                ollut = (HAK / "valimuisti/yf1" / f"mb-{m[0]}.json").exists()
                if "j" in mita and not ollut:
                    yf1.julkaisut(m[0])
                if "a" in mita and (n in EKAT or not ollut):
                    aanitteet(m[0])
        except Exception as e:  # noqa: BLE001
            print("VIRHE", n, repr(e)[:200], flush=True)
    muut = [n for n in A if n not in EKAT and n not in yf1.MB_EI]
    jono = [(m, "x") for s in ISOT for m in x1.ARTISTIT[s]]

    def iso(x):
        try:
            if not (HAK / "valimuisti/x1" / f"release-{x[0]}.json").exists():
                yf1.julkaisut(x[0])
        except Exception as e:  # noqa: BLE001
            print("VIRHE", x, repr(e)[:200], flush=True)
    muut.sort(key=lambda n: (TUTUT.index(n) if n in TUTUT else 999, n not in oma1))
    with ThreadPoolExecutor(4) as ex:       # palvelin on hidas; tahti silti 1 pyyntö/s
        list(ex.map(yksi, [(n, "ja") for n in EKAT]))
        list(ex.map(iso, jono))
        list(ex.map(yksi, [(n, "ja") for n in muut if n in TUTUT]))
    varmista()
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(yksi, [(n, "j") for n in muut if n in oma1] + [(n, "a") for n in muut if n in oma1] + [(n, "j") for n in muut]))
    print("VALMIS", flush=True)


# ---------------------------------------------------------------- kokoaminen
KOOSTE = re.compile(r"\b(parhaa\w*|parhaimm\w*|suosik\w*|hiti(t|n|ll\w*)|hits?|greatest|best|very best|collection|kokoelma\w*|kaikki|unohtumattom\w*|ikimuisto\w*|ikivihre\w*|muistojen|tähtisarja|tähtiä|legenda\w*|"
                    r"kootut|single[st]|singlet|anthology|antologia|valitut|toivotu\w*|juhla\w*|vuotta|vuosilta|platinum|golden|kulta\w*|\d+ (laulua|hittiä|biisiä)|19\d\d ?[-–/] ?(19|20)?\d\d|uudelleen|arkisto\w*|taltioin\w*|radio\w*|harvinai\w*|box|klassik\w*|nostalgi\w*)\b", re.I)
# levytysuran loppu: myöhemmät julkaisuvuodet ovat uusintoja
LOPPU = {"Pekka Streng": 1976, "Loose Prick": 2010, "Olavi Virta": 1972, "Tapio Rautavaara": 1979, "Georg Malmstén": 1970, "Annikki Tähti": 1975, "Laila Kinnunen": 1980, "Juha Vainio": 1990, "Esa Pakarinen": 1989, "Topi Sorsakoski": 2011, "Topi Sorsakoski & Agents": 2009,
         "Jamppa Tuominen": 1998, "Hassisen Kone": 1983, "Sielun Veljet": 1992, "Hurriganes": 1988, "Ultra Bra": 2001, "Don Huonot": 2003, "Tehosekoitin": 2004, "Armi Aavikko": 2002, "Sammy Babitzin": 1973, "Carola": 1980, "Brita Koivunen": 1975,
         "Erkki Junkkarinen": 2008, "Fredi": 2010, "Reijo Taipale": 2015, "Veikko Lavi": 1990, "Rauli Somerjoki": 1987, "Juice Leskinen & Coitus Int": 1976, "Rauli Badding Somerjoki & The Agents": 1987, "Remu & Hurriganes": 1990,
         "irwin-goodman": 1991, "juice-leskinen": 2006, "leevi-and-the-leavings": 2003, "rauli-badding-somerjoki": 1987, "kari-tapio": 2010, "kirka": 2010, "kikka": 2005, "him": 2013, "pmmp": 2013}
VAIN_SINGLE = {"Olavi Virta", "Tapio Rautavaara", "Georg Malmstén", "Annikki Tähti", "Laila Kinnunen", "Esa Pakarinen", "Brita Koivunen", "Erkki Junkkarinen", "Eino Grön", "Reijo Taipale", "Carola", "Lasse Mårtenson"}
COVERIT = {"Agents", "Topi Sorsakoski & Agents", "Topi Sorsakoski", "Yölintu", "Diandra", "Danny", "Rajaton", "Club for Five", "Pate Mustajärvi", "vesa-matti-loiri"}
EI_VUOTTA = {"Kaj Chydenius", "Finntrio", "Värttinä"}
EI = {"Rauli Badding Somerjoki", "Rähinä Live"}


def kasin():
    """yh1-puuttuvat-kasin.txt: pois: a; b | nimi: väärä => oikea | sija: Nimi @123 | vuosi: Nimi = 1999 | lisaa: Artisti > Nimi @sija =vuosi; ..."""
    K = {"pois": set(), "nimi": {}, "sija": {}, "vuosi": {}, "lisaa": []}
    f = HAK / "kerays" / "yh1-puuttuvat-kasin.txt"
    for r in f.read_text().splitlines() if f.exists() else []:
        if ":" not in r or r.startswith("#"):
            continue
        l, x = r.split(":", 1)
        art = None
        if l == "lisaa":
            art, x = map(str.strip, x.split(" > ", 1))
        for o in filter(None, map(str.strip, x.split(";"))):
            if l == "nimi":
                a, b = o.split(" => ")
                K["nimi"][av(a)] = b
            elif l == "sija":
                a, b = o.rsplit(" @", 1)
                K["sija"][av(a)] = int(b)
            elif l == "vuosi":
                a, b = o.rsplit(" = ", 1)
                K["vuosi"][av(a)] = int(b)
            elif l == "lisaa":
                m = re.fullmatch(r"(.+?)(?: @(\d+))?(?: =(\d{4}))?", o)
                K["lisaa"].append((art, m[1], int(m[2] or 0), int(m[3] or 0)))
            else:
                K["pois"].add(av(o))
    return K


def keraa(n, mbid, K):
    """avain -> {nimet, kok, v (levyltä), rv (äänitteeltä), single, n}"""
    B = {}

    def biisi(t, sek, sel):
        t = yf2.puhdas(t)
        if x1.PUHE.search(t) or yf1.EI_LAULU.search(t) or " / " in t or x1.VERSIO.search(re.sub(r"\d{4}|single|radio|mono|stereo|bonus|original\w*|album\w*|clean|explicit", "", sel or "", flags=re.I)) or (sek and not 45 <= sek <= 1200):
            return None
        t = re.sub(r"^" + re.escape(n) + r"\s*[–:-]\s*", "", t)
        m, versio = yf1.siisti(t)
        k = av(m)
        if len(k) < 2 or versio or "/" in m or len(m) > 60 or x1.PUHE.search(m) or yf2.MUU.search(k) or k in K["pois"] or k.isdigit() and int(k) < 100 or re.search(r"[^\x00-\u024f‐-…€]", m):
            return None
        b = B.setdefault(k, {"nimet": collections.Counter(), "kok": 0, "v": 9999, "rv": 9999, "single": 0, "n": 0})
        b["nimet"][m] += 1
        b["n"] += 1
        return b
    raaka = HAK / "valimuisti/x1" / f"release-{mbid}.json"
    levyt = [{"al": l["release-group"]["title"], "tyyppi": (l["release-group"].get("primary-type") or "").lower(), "muu": l["release-group"].get("secondary-types") or [], "v": int((l["release-group"].get("first-release-date") or "0")[:4] or 0),
              "r": [[t["title"], (t.get("length") or 0) / 1000, t["recording"].get("disambiguation", "")] for md in l.get("media", []) for t in md.get("tracks") or []]} for l in (json.loads(raaka.read_text()) if raaka.exists() else [])]
    for h in ("yf1", "yh1", ""):
        f = HAK / "valimuisti" / h / f"mb-{mbid}.json"
        for a in (json.loads(f.read_text()) if f.exists() else []) if h else levyt:
            if set(a["muu"]) & {"Live", "Remix", "Demo", "DJ-mix", "Interview", "Audiobook", "Spokenword", "Audio drama"} or yf1.LIVE.search(a["al"]):
                continue
            for t, sek, sel in a["r"]:
                b = biisi(t, sek, sel)
                if not b:
                    continue
                if "Compilation" in a["muu"] or KOOSTE.search(a["al"]):
                    b["kok"] += 1
                elif a["v"] and (a["tyyppi"] != "album" or n not in VAIN_SINGLE):
                    b["v"] = min(b["v"], a["v"])
                if a["tyyppi"] == "single" and av(yf1.siisti(a["al"])[0]).startswith(av(yf1.siisti(t)[0])):
                    b["single"] = 1
    raaka = HAK / "valimuisti/x1" / f"recording-{mbid}.json"
    for r in lue(f"rec-{mbid}.json", []) or [{"t": x["title"], "p": (x.get("length") or 0) / 1000, "d": x.get("disambiguation", ""), "v": int((x.get("first-release-date") or "0")[:4] or 0),
                                              "eka": x["artist-credit"][0]["artist"]["id"] == mbid} for x in (json.loads(raaka.read_text()) if raaka.exists() else []) if not x.get("video")]:
        if r["eka"]:
            b = biisi(r["t"], r["p"], r["d"])
            if b and r["v"]:
                b["rv"] = min(b["rv"], r["v"])
    return B


def lahella(a):
    """Nimi ja sen muodot yksi merkki poistettuna: kahdella nimellä on yhteinen, kun ne eroavat yhden merkin verran."""
    a = a.replace(" ", "")
    return {a, *(a[:i] + a[i + 1:] for i in range(len(a)))}


def tee():
    K, K1 = kasin(), yf1.kasin()
    K["pois"] |= K1["pois"] | K1["vieras"] | yf2.POIS
    K["nimi"] = {**yf2.NIMI, **K1["nimi"], **K["nimi"]}
    EI.update(K1["artisti"])
    A, oma1 = artistit()
    TYYLIT = ["rock", "pop", "metalli", "rap"]
    YL = {l: lista(l) for l in ["perinne-biisit-fi", *[f"perinne-fi-{t}" for t in TYYLIT], "perinne-iskelma", "perinne-fi-nainen", "hitit-biisit"]}
    IX = {l: {a: r for r in reversed(v) for a in r["a"]} for l, v in YL.items()}
    TIIVIS = {l: {yf1.SAMA(a): r for a, r in v.items() if len(a) > 5} for l, v in IX.items()}
    P = IX["perinne-biisit-fi"]
    SIJA = {a: i / len(YL["perinne-biisit-fi"]) for i, r in reversed(list(enumerate(YL["perinne-biisit-fi"]))) for a in r["a"]}
    HITIT = {a for r in YL["hitit-biisit"][:8000] if not any(t.startswith("suomi") for t in r["t"]) for a in r["a"] if len(a.split()) > 1}
    ulk = {a for r in lista("perinne-biisit-ulk") for a in r["a"] if len(a.split()) > 1}
    kieli = yf1.Kieli(YL["perinne-biisit-fi"])
    yf2.kieli("a")
    ID = {**json.loads((HAK / "valimuisti/yf1/mbid.json").read_text()), **{k: v for k, v in lue("mbid.json", {}).items() if v}}
    BB = {n: keraa(n, ID[n][0][0], K) for n in A if ID.get(n) and n not in EI}
    for s, x in ISOT.items():
        for m in x1.ARTISTIT[s]:
            BB[f"{s}:{m}"], A[f"{s}:{m}"], ID[f"{s}:{m}"] = keraa(s, m, K), (x[0], x[1].split(), x[2]), [[m]]
    BB = {n: B for n, B in BB.items() if B}
    iso = {n for n in BB if n.split(":")[0] in ISOT}
    vain_vuosi = {n for n in BB if n not in EKAT and (HAK / "valimuisti/yf1" / f"mb-{ID[n][0][0]}.json").exists()} | iso     # yf1 on käynyt nimet läpi
    LAHI = {x for a in P if len(a) >= 9 for x in lahella(a)}
    for n in [r["n"] for r in YL["perinne-biisit-fi"]] + [n for B in BB.values() for b in B.values() for n in b["nimet"]]:
        if not yf2.isot(n) and not n.isupper():
            for w in n.split()[1:]:
                w = w.strip("(),.!?")
                yf2.ISO[w.lower()][w] += 1
    EKA, EKA2 = {}, {}
    for n, B in BB.items():
        eka = sorted(b["v"] for b in B.values() if b["v"] < 9999) or sorted(b["rv"] for b in B.values() if b["rv"] < 9999) or [9999]
        alku = eka[len(eka) // 20]
        for k, b in B.items():
            v = b["v"]
            if b["rv"] < v and (v < 9999 or alku >= 1990 or b["rv"] <= alku + 10) and n not in VAIN_SINGLE:
                v = b["rv"]
            if v >= 1986 and alku < 1985 and "iskelma" in A[n][0] and not b["single"] and (n not in iso and n not in EKAT or b["v"] == 9999):
                v = 9999            # uusintalevytys mahdollinen
            b["vuosi"] = K["vuosi"].get(k) or (v if v <= LOPPU.get(n.split(":")[0], 2026) else None)
            if b["vuosi"]:
                EKA2[k] = min(EKA2.get(k, 9999), b["vuosi"])
            if b["vuosi"] and (len(k) > 9 or " " in k):
                EKA[k] = min(EKA.get(k, 9999), b["vuosi"])
    lisaa, alias = collections.defaultdict(dict), collections.defaultdict(lambda: collections.defaultdict(set))
    raportti = {}

    def kirjain(t):
        """yf2.kirjain, mutta MusicBrainzin iso kirjain säilyy sanassa, jota ei tunneta tavallisena sanana (Harmaa Ferguson)."""
        u = yf2.kirjain(t)
        a, b = t.split(), u.split()
        if t.isupper() or len(a) != len(b):
            return u
        return " ".join(x if x[:1].isupper() and not x.isupper() and y == x.lower() and not any(kieli.c["suomeksi"]["w " + w] > (yf2.ISO[x.lower().strip("(),.!?")][x.strip("(),.!?")]) for w in nrm(x).split()) else y for x, y in zip(a, b))

    def kielitagi(nimi, k, kl):
        p, sanat = kieli(nimi), nrm(nimi).split()
        if kl in ("sv", "ru") or not sanat:
            return None
        kk = "fi" if p > (-1.2 if kl == "fi" else 0.8 if kl == "en" else 0) else "en" if p < (0.3 if kl == "en" else -0.5) and kl != "fi" else None
        if kk == "fi" and kl == "en" and not (p > 1.2 and yf2.varma_suomi(nimi)):
            kk = None
        if re.search(r"tsh|shk|zh|dozhd|njem\b|^(el|la|los|las|le|il) ", nimi.lower()):
            kk = None
        if "å" in nimi.lower() or len(set(sanat) & (yf2.VIERAS | set("ein komm mir aus kleines liebes katt med klos litet the trollmors hymn soner sohne skarp kleine lied".split()))) >= 2:
            kk = None
        if re.search(r"\b(och|jag|är|det|på|famn|inte|mitt|din|när|ett|att|av|som|för|und|ich|der|das|que|della|del|por|il|la|le|un|une|les|el|est)\b", nimi.lower()):
            kk = None
        if kk == "fi" and not yf2.varma_suomi(nimi) and not (kl == "fi" and yf2.suomea(nimi)) and not any(kieli.c["suomeksi"]["w " + w] for w in sanat):
            kk = None
        if kk == "en" and not any(kieli.c["englanniksi"]["w " + w] for w in sanat):
            kk = None
        return {"fi": "suomeksi", "en": "englanniksi"}.get(kk)

    def lis(n, nimi, k, b, sija, ali=()):
        tyylit, laatu, kl = A[n]
        kt = kielitagi(nimi, k, kl)
        if (k in HITIT or yf1.PERUS(k) in HITIT or kt != "suomeksi" and k in ulk) and not b.get("kasin"):
            return
        if kt != "suomeksi" and "iskelma" in tyylit and not b["single"] and k not in P:
            return              # vieraskieliset coverit
        tyylit = [t for t in tyylit if t in ("rock", "pop", "metalli", "rap", "iskelma", "punk")]
        tagit = [f"g-{t}" for t in tyylit] + tyylit + laatu + ["suomalainen"] + ([kt] if kt else [])
        tuttu = b["single"] or b["kok"] >= 2
        osuus = (.17 if b["single"] and (b["kok"] >= 2 or n in EKAT or n in iso) else .3 if tuttu else .55 if n in EKAT or n in TUTUT or n in iso else .62) + min(.33, sija / 400)
        if n not in EKAT and n not in TUTUT and n not in oma1:
            osuus += .05
        s0 = K["sija"].get(k) or b.get("kasin")
        kohteet = [("perinne-biisit-fi", tagit)] + [("perinne-iskelma" if t == "iskelma" else f"perinne-fi-{t}", []) for t in tyylit if t != "punk"] + ([("perinne-fi-nainen", [])] if "nainen" in laatu else [])
        v = b["vuosi"]
        if v and v > EKA.get(k, 9999):
            v = EKA[k]
        # iskelmälaulajien uudemmat levytykset ovat usein vanhojen laulujen uusintoja
        if v and k not in K["vuosi"] and v >= 1986 and "iskelma" in tyylit and n not in EKAT and n not in iso and not b["single"] and k in P and not b.get("kasin"):
            v = None
        if v and 1950 <= v <= 2026 and (tuttu or n in EKAT or n in iso or n in TUTUT or n in oma1 and n not in EI_VUOTTA and kl == "fi" and kt == "suomeksi" or b.get("kasin")):
            vk = v // 10 * 10
            # omia biisejään tekevän artistin samanniminen biisi on oma biisinsä myös myöhemmältä vuosikymmeneltä
            oma_vk = b["vuosi"] // 10 * 10 if "iskelma" not in tyylit and n not in COVERIT and kt == "suomeksi" else vk
            kohteet.append(("hitit-biisit", ["suomi", f"suomi-{vk}", f"v-{vk}"]))
        for l, t in kohteet:
            r = IX[l].get(k)
            if r and l == "hitit-biisit":
                vanhin = min([int(x[6:]) for x in r["t"] if re.match(r"suomi-\d", x)] or [9999])
                if vk < vanhin:
                    t = [*t, f"suomi-{oma_vk}", f"v-{oma_vk}"]
                elif oma_vk > vanhin and (n in EKAT or n in iso or len(k) < 6 or EKA2.get(k, 9999) > b["vuosi"] - 5) or b.get("kasin"):
                    t = ["suomi", f"suomi-{oma_vk}", f"v-{oma_vk}"]
                else:
                    continue
                if kt != "suomeksi" and vanhin == 9999 and not b.get("kasin"):
                    continue
            if r:
                t = sorted({z for z in t if l != "perinne-biisit-fi" or z in ("suomeksi", "englanniksi", "mies", "nainen", "yhtye") or z[:2] == "g-"} - r["t"] - ({"suomeksi", "englanniksi"} if r["t"] & {"suomeksi", "englanniksi"} else set()))
                if t:
                    x = lisaa[l].setdefault(av(r["n"]), {"n": r["n"], "t": []})
                    x["t"] = sorted({*x["t"], *t})
                continue
            if n in vain_vuosi and k not in P:
                continue
            r = TIIVIS[l].get(yf1.SAMA(k)) if len(k) > 5 and not re.search(r"\d", k) else None
            if r and yf1.SAMA(nimi.lower()) in {yf1.SAMA(r["n"].lower())}:
                if k.replace(" ", "") not in {a.replace(" ", "") for a in r["a"]}:
                    alias[l][r["n"]].add(nimi)
                continue
            if l != "hitit-biisit" and k not in P and len(k) >= 9 and not re.search(r"\d", k) and lahella(k) & LAHI and not b.get("kasin"):
                continue            # kirjoitusvirhe tai taivutus listalla jo olevasta: peli korjaa itse
            N = len(YL[l])
            f = min(.97, osuus)
            if k in SIJA and l != "hitit-biisit":
                f = min(f, SIJA[k] if n in iso or n in EKAT or l == "perinne-biisit-fi" else max(SIJA[k], .02))     # cover ei ole tyylilajinsa kärkeä
            s = max(1, int(s0 * N / len(YL["perinne-biisit-fi"]))) if s0 else int(f * N)
            x = lisaa[l].setdefault(k, {"n": nimi, "sijalle": s, "a": [], "t": []})
            if "sijalle" in x:
                x["sijalle"] = min(x["sijalle"], s)
                x["a"] = sorted({*x["a"], *ali})
            x["t"] = sorted({*x["t"], *t} - ({"englanniksi"} if "suomeksi" in {*x["t"], *t} else set()))
            raportti.setdefault(n, {}).setdefault(l, []).append((nimi, kt, b["n"], b["kok"], b["single"], v))

    for n, B in BB.items():
        omat, lahi = {}, {}
        for sija, k in enumerate(sorted(B, key=lambda k: -(3 * B[k]["single"] + min(B[k]["kok"], 8) + B[k]["n"] / 10))):
            b = B[k]
            if re.search(r"^\W*#|: [IVX]+\b|oratorio: |the Opera|^Canto |\bTrack \d|\s(I{1,3}|IV|VI{0,3}|IX)$|^(El|La|Los|Las) ", max(b["nimet"], key=b["nimet"].get)) and k not in P:
                continue
            if re.search(r"\s-?\d\d$", k) and k[:-2].strip(" -") in B:
                continue
            nimi = K["nimi"].get(k) or kirjain(max(b["nimet"], key=lambda x: (not yf2.isot(x) and not x.isupper(), x != x.lower(), b["nimet"][x])))
            ali = []
            nimi = re.sub(r"\s*\[[^\]]*\]$", "", nimi).replace(" — ", " - ")
            if k not in K["nimi"] and (" - " in nimi or "(" in nimi):
                osat = [o for o in re.split(r"\s+-\s+|\s*\(|\)\s*", nimi) if av(o)]
                if not nimi.startswith("(") and osat and len(av(osat[0])) > 3:
                    ali, nimi = [nimi], osat[0]
                    ali = [a for a in ali if not re.search(r"\b(feat|ft|sung|prod|with|orchestra)\b", a, re.I)]
            if av(nimi) in P:
                nimi = P[av(nimi)]["n"]
            nimi = nimi[:1].upper() + nimi[1:]
            nimi = nimi.strip(" ,").rstrip(".") if not nimi.endswith("...") else nimi[:-3]
            k2 = av(nimi)
            if len(k2) < 2 or k2 in K["pois"]:
                continue
            ss = yf1.SAMA(k2) if len(k2) > 5 else k2
            if omat.setdefault(ss, k2) != k2:
                continue            # sama biisi toisella kirjoitusasulla
            if len(k2) > 8 and not re.search(r"\d", k2):
                if k2 not in P and lahella(k2) & lahi.keys():
                    continue        # artistin oman tunnetumman biisin kirjoitusvirhe
                lahi.update(dict.fromkeys(lahella(k2)))
            lis(n, nimi, k2, b, sija, [a for a in ali if av(a) != k2])
    for n, nimi, s, v in K["lisaa"]:
        n = n if n in A else next((x for x in iso if x.split(":")[0] == importlib.import_module("nimet").slug(n)), n)
        A.setdefault(n, (["rock"], ["yhtye"], "fi"))
        lis(n, nimi, av(nimi), {"single": 1, "kok": 3, "n": 9, "vuosi": v or None, "kasin": s or 9000}, 0)
    ulos = {"lisaa": {}, "alias": {l: {n: sorted(a) for n, a in v.items()} for l, v in alias.items()}}
    for l, v in lisaa.items():
        ulos["lisaa"][l] = [{a: b for a, b in x.items() if b or a in ("n", "sijalle")} for x in v.values()]
    vali = ULOS.with_suffix(".tmp")
    vali.write_text(json.dumps(ulos, ensure_ascii=False, indent=0))
    vali.replace(ULOS)
    kirjoita(VM / "raportti.json", raportti)
    print("artisteja", len(BB), {l: (sum("sijalle" in x for x in v), sum("sijalle" not in x for x in v), len(alias[l])) for l, v in ulos["lisaa"].items()})


if __name__ == "__main__":
    globals()[sys.argv[1]]()
