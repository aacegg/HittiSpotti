"""Artistien koko tuotanto Deezeristä kysymyksiin "Nimeä X:n biisi".

    python3 scripts/harvinainen/kerays/v1-tuotanto.py hae [id-regex]   (verkosta välimuistiin, jatkaa kesken jäänyttä)
    python3 scripts/harvinainen/kerays/v1-tuotanto.py wiki [id-regex]  (en.wikipedian diskografiat välimuistiin)
    python3 scripts/harvinainen/kerays/v1-tuotanto.py tee              (välimuistista data/korjaukset/v1-tuotanto.json)
    python3 scripts/harvinainen/kerays/v1-tuotanto.py nayta <id>       (yhden artistin uudet biisit)

Jokaisesta artistista albumit, EP:t ja singlet (kaikki sivut), niiden raidat,
100 suosituinta ja nimihaun raidat, joissa artisti on vierailijana. Vierailu
luetaan raidan nimestä (feat. X) tai raidan tekijätiedoista (track/ID).
Deezerissä näkyy vain osa suomalaisesta tuotannosta (maarajaus), joten
puuttuvat singlet ja albumien raidat täydennetään en.wikipedian
diskografioista: esim. Mikael Gabrielin Riippumatto on vain siellä.
Vanhemman deezer.py:n välimuistia luetaan apuna, siihen ei kirjoiteta.
"""
import collections, html, json, math, re, sqlite3, sys, threading, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HAK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HAK))
from nimet import nrm  # noqa: E402

PELI = HAK.parents[1] / "palvelin" / "harvinainen"
ULOS = HAK / "data" / "korjaukset" / "v1-tuotanto.json"
VM = HAK / "valimuisti" / "v1"
VM.mkdir(parents=True, exist_ok=True)
lukko = threading.Lock()
kanta = sqlite3.connect(VM / "deezer.sqlite", check_same_thread=False, timeout=60)
kanta.execute("PRAGMA journal_mode=WAL")
kanta.execute("CREATE TABLE IF NOT EXISTS vm (polku TEXT PRIMARY KEY, data TEXT)")
VANHA = HAK / "valimuisti" / "deezer.sqlite"
vanha = sqlite3.connect(f"file:{VANHA}?mode=ro", uri=True, check_same_thread=False) if VANHA.exists() else None
VALI = 1 / 8            # sekuntia pyyntöjen välissä
_seuraava = [0.0]
VERKKO = "hae" in sys.argv[1:2]


def hae(polku):
    with lukko:
        r = kanta.execute("SELECT data FROM vm WHERE polku = ?", (polku,)).fetchone()
        if not r and vanha:
            r = vanha.execute("SELECT data FROM vm WHERE polku = ?", (polku,)).fetchone()
    if r:
        return json.loads(r[0])
    if not VERKKO:
        return {}
    for yritys in range(6):
        with lukko:
            nyt = time.monotonic()
            odota = max(0.0, _seuraava[0] - nyt)
            _seuraava[0] = max(nyt, _seuraava[0]) + VALI
        time.sleep(odota)
        try:
            with urllib.request.urlopen(urllib.request.Request(
                    "https://api.deezer.com/" + polku, headers={"User-Agent": "music-quiz-data/1.0"}), timeout=20) as v:
                d = json.load(v)
        except Exception:
            time.sleep(2 * (yritys + 1))
            continue
        if d.get("error", {}).get("code") in (4, 700):      # raja täynnä
            time.sleep(3)
            continue
        with lukko:
            kanta.execute("INSERT OR REPLACE INTO vm VALUES (?, ?)", (polku, json.dumps(d, ensure_ascii=False)))
            kanta.commit()
        return d
    return {}


def sivut(polku, enint=5):
    """Kaikki sivut listasta, 100 kerrallaan."""
    ulos = []
    for i in range(enint):
        d = hae(polku + (f"&index={i * 100}" if i else ""))
        ulos += d.get("data", [])
        if not d.get("next"):
            break
    return ulos


# ---------------------------------------------------------------- artistit
NIMET = {   # hakunimi, kun se ei ole kysymyksen id:stä pääteltävä
    "him": "HIM", "yo": "Yö", "jvg": "JVG", "pmmp": "PMMP", "ac-dc": "AC/DC", "pink": "P!nk", "guns-n-roses": "Guns N' Roses",
    "daft-punk-pharrell-williams-j": "Daft Punk", "abreu": "ABREU", "kaarija": "Käärijä", "petri-nygard": "Petri Nygård",
    "jari-sillanpaa": "Jari Sillanpää", "lauri-tahka": "Lauri Tähkä", "suvi-terasniska": "Suvi Teräsniska", "terasbetoni": "Teräsbetoni",
    "frobelin-palikat": "Fröbelin Palikat", "maustetytot": "Maustetytöt", "matti-ja-teppo": "Matti ja Teppo", "ares": "Ares",
    "bomfunk-mc-s": "Bomfunk MC's", "destiny-s-child": "Destiny's Child", "nsync": "*NSYNC", "michael-buble": "Michael Bublé",
    "maneskin": "Måneskin", "beyonce": "Beyoncé", "celine-dion": "Céline Dion", "blink-182": "blink-182", "pikku-g": "Pikku G",
    "bob-marley": "Bob Marley & The Wailers", "leevi-and-the-leavings": "Leevi And The Leavings", "stig": "STIG",
    "rauli-badding-somerjoki": "Rauli Badding Somerjoki", "black-eyed-peas": "Black Eyed Peas", "j-karjalainen": "J. Karjalainen",
}
MUUT = {    # samat ihmiset toisella nimellä
    "abreu": ["Anna Abreu"], "robin-packalen": ["Robin"], "ares": ["Arese", "Areksen"], "lauri-tahka": ["Lauri Tähkä & Elonkerjuu", "Elonkerjuu"],
    "j-karjalainen": ["J. Karjalainen & Mustat Lasit", "J. Karjalainen yhtyeineen", "J. Karjalainen Electric Sauna", "J.Karjalainen", "Mustat Lasit"],
    "juice-leskinen": ["Juice Leskinen Slam", "Juice Leskinen Grand Slam", "Juice Leskinen & Coitus Int.", "Coitus Int", "Juice Leskinen Slam!"],
    "bob-marley": ["Bob Marley"], "pikku-g": ["Pikku-G"], "vesala": ["Paula Vesala"], "matti-ja-teppo": ["Matti & Teppo"],
    "jukka-poika": ["Jukka Poika & Sound Explosion Band", "Jukka Poika ja Jenkkarekka", "Jukka Poika & Jenkkarekka"],
    "rauli-badding-somerjoki": ["Rauli \"Badding\" Somerjoki", "Badding"], "black-eyed-peas": ["The Black Eyed Peas"],
    "nsync": ["NSYNC"], "macklemore": ["Macklemore & Ryan Lewis"], "the-chainsmokers": [], "stig": ["Pasi ja Anssi", "STIG Dogg"],
    "hector": ["Hector & Oscar"], "bess": [], "erin": ["Erin Anttila"], "evelina": [], "movetron": [], "kuumaa": ["KUUMAA"],
    "kikka": ["Kikka Sirén"], "frederik": ["Reetu Frederik"], "vesa-matti-loiri": ["Loiri", "Vesku Loiri"], "yo": ["Yö-yhtye"],
    "ibe": ["IBE"], "turisti": ["Turisti"], "petri-nygard": ["Petri Nygard"], "paula-koivuniemi": [], "sexmane": ["Sexmane"],
    "snoop-dogg": ["Snoop Lion"], "kanye-west": ["Ye", "KIDS SEE GHOSTS", "¥$"], "justin-timberlake": [], "children-of-bodom": [],
    "olavi-uusivirta": [], "beyonce": ["THE CARTERS"], "irwin-goodman": ["Irwin Goodman ja Vesivehmaan Jenkka"],
}


def kysymykset():
    return [q for q in json.loads((PELI / "kysymykset.json").read_text())["kysymykset"] if re.match(r"(biisit|bm|tutut)-", q["id"])]


def pelin_lista(lid):
    tiedostot = sorted((PELI / lid).glob("*.json")) if (PELI / lid).is_dir() else [PELI / f"{lid}.json"]
    rivit = {}
    for t in tiedostot:
        for alias, tunnus, nimi, pop, tagit in json.loads(t.read_text()):
            rivit.setdefault(tunnus, {"nimi": nimi, "pop": pop, "tagit": tagit.split(), "al": set()})["al"].add(alias)
    return sorted(rivit.values(), key=lambda r: -r["pop"])


ULKOMAISET = {"abba", "queen", "the-beatles"}


def loppu(q):
    return q["id"].split("-", 1)[1]


def suomalainen(q):
    return (q["id"].startswith("biisit-") and loppu(q) not in ULKOMAISET) or loppu(q) in ("nikke-ankara", "bomfunk-mc-s")


def tama_nimi(q):
    return NIMET.get(loppu(q), loppu(q).replace("-", " "))


def ilman_the(n):
    return re.sub(r"^the ", "", n)


SULKU = re.compile(r"\s*[\(\[].*?[\)\]]")


def avain(n):
    return ilman_the(nrm(SULKU.sub("", n))) or nrm(n)


def alist(lista):
    return {ilman_the(a) for r in lista for a in r["al"]} | {avain(r["nimi"]) for r in lista}


def omat_idt(q, lista_al):
    """[(id, nimi, osumat, fanit)] artistin Deezer-sivut: tarkka nimi ja pelin listan biisejä kärjessä."""
    ulos = []
    for i, nimi in enumerate([tama_nimi(q), *MUUT.get(loppu(q), [])]):
        d = hae("search/artist?" + urllib.parse.urlencode({"q": nimi, "limit": 15})).get("data", [])
        ehd = []
        for a in [a for a in d if ilman_the(nrm(a["name"])) == ilman_the(nrm(nimi))][:5]:
            top = hae(f"artist/{a['id']}/top?limit=100").get("data", [])
            n = {avain(t.get("title_short") or t["title"]) for t in top}
            ehd.append((len(n & lista_al), a.get("nb_fan", 0), a["id"], a["name"], len(n)))
        ehd.sort(reverse=True)
        for j, (osuu, fanit, aid, an, kaikki) in enumerate(ehd):
            if j and i == 0 and (not suomalainen(q) or osuu < 2):     # samanniminen pikkuartisti
                continue
            if (osuu >= 4 and osuu >= 0.12 * kaikki) or (osuu >= 1 and osuu >= 0.5 * kaikki) or (i == 0 and j == 0 and (osuu or fanit >= 500 and not kaikki)):
                # Kärkilista voi olla tyhjä (maarajaus): silloin albumien raidat ratkaisevat (osuus).
                if aid not in [x[0] for x in ulos]:
                    ulos.append((aid, an, osuu, fanit))
    return ulos


ALB_POIS = re.compile(r"karaoke|tribute|instrumental|remix|\blive\b|commentary|in concert|unplugged|megamix|concert", re.I)


def albumit(aid, q):
    fi = suomalainen(q)
    al, nahty = [], set()
    for a in sorted(sivut(f"artist/{aid}/albums?limit=100"), key=lambda a: (a.get("record_type") == "compile", -(a.get("fans") or 0))):
        k = (nrm(a["title"] if fi else SULKU.sub("", a["title"])), a.get("record_type"))
        if k in nahty or (not fi and ALB_POIS.search(a["title"])):
            continue
        nahty.add(k)
        al.append(a)
    return al[:220 if fi else 110 if VERKKO else 200]


def hakuraidat(nimi, fi):
    return sivut("search?" + urllib.parse.urlencode({"q": nimi, "limit": 100}), 4 if fi else 2)


def vierailu(r, idt, nimet):
    """Onko artisti raidalla, jonka pääesittäjä on toinen?"""
    t = nrm(r.get("title", ""))
    if any(re.search(r"\b(feat|ft|featuring|with|kanssa|vs|duet with)\b.*\b" + re.escape(n) + r"\b", t) for n in nimet):
        return True
    return bool(idt & {c["id"] for c in tekijat(r)})


def tekijat(r):
    return r.get("contributors") or hae(f"track/{r['id']}").get("contributors", [])


def kerää(q):
    """Kaikki artistin raidat: [(raita, albumi-id, tapa)], tapa = top, albumi, haku, vieras."""
    lista = pelin_lista(q["l"])
    al = alist(lista)
    idt = omat_idt(q, al)
    ids = {i for i, *_ in idt}
    nimet = {nrm(x) for x in (tama_nimi(q), *MUUT.get(loppu(q), [])) if len(nrm(x)) > 2}
    fi = suomalainen(q)
    ulos = []
    epaselvat = {}
    for aid, *_ in idt:
        for r in hae(f"artist/{aid}/top?limit=100").get("data", []):
            ulos.append((r, r["album"]["id"], "top"))
        for a in albumit(aid, q):
            raidat = hae(f"album/{a['id']}/tracks?limit=100").get("data", [])
            for r in raidat:
                if r["artist"]["id"] in ids:
                    ulos.append((r, a["id"], "albumi"))
                elif len(raidat) <= 3 or any(n in nrm(r["title"]) for n in nimet):
                    epaselvat[r["id"]] = (r, a["id"])
    for r in hakuraidat(tama_nimi(q), fi) if idt else []:
        if r["artist"]["id"] in ids:
            ulos.append((r, r["album"]["id"], "haku"))
        else:
            epaselvat.setdefault(r["id"], (r, r["album"]["id"]))
    nahty = {avain(r.get("title_short") or r["title"]) for r, *_ in ulos} | al
    n = 0
    for r, a in epaselvat.values():
        k = avain(r.get("title_short") or r["title"])
        if k in nahty or siisti(r) is None:
            continue
        nimessa = any(x in nrm(r["title"] + " " + r["artist"]["name"]) for x in nimet)
        if not nimessa:
            n += 1
            if n > (60 if fi else 15):
                continue
        if vierailu(r, ids, nimet):
            nahty.add(k)
            ulos.append((r, a, "vieras"))
    return lista, al, idt, ulos


# ---------------------------------------------------------------- nimen siivous
ROSKA = re.compile(r"\b(intro|outro|skit|interlude|introlude|interludi|välisoitto|medley|karaoke|playback|instrumental|instrumentaali|potpuri|potpourri|"
                   r"commentary|remix|megamix|radio edit|osa \d+|part \d+|trailer|äänitys|haastat\w+|interview|dub mix|club mix|"
                   r"puhe|juonto|spiikki|dialogue|monologue|speech|spoken word|message from|megamiksi|hittipotpuri|snippet|a cappella|acapella|"
                   r"rehearsal|soundcheck|sound check|outtake|voice memo|voicenote|audiobook|chapter \d+|luku \d+|kapitel \d+|bonus track|"
                   r"hidden track|podcast|jingle|track by track|reprise|overture|introductions?|closing (vamp|riff)|bzrp music|dinner show|chat|studio chatter|talking|tribute|"
                   r"live (at|in|from|on)|mixtape)\b|\b(live|mix|demo|cover|sessions?|theme|version|versio|edit|dub)$|sikermä|Pt\.|\bpt \d|^track \d|^untitled|demos$|^band intros?|\bw\/|end credits|^bows\b|^a few last words|\bvs\b|closing (vamp|riff)|^introductions?$|bzrp music|making (of|the)|screensaver|wallpaper|photo ?s?\b.*(gallery|taken)|computer stuff|\bepk\b|greets|night out|avausjuonto|uutiset$|^puhu pukille|^besser|^neurologi teemu|formaattiääni|mikä ihmeen apulanta|the rasmus player|maximum rasmus|tuttu tv", re.I)
VERSIO = re.compile(r"\s+[-–/]\s*(.*\b(remaster|version|versio|duet|festive|edit|mix|live|remix|mono|stereo|take|demo|bonus|feat|ft|single|album|original|"
                    r"acoustic|akustinen|from|radio|session|recorded|elokuva|soundtrack|video|explicit|clean|main|extended|dub|club|spanish|\d{4})\b.*|remaster(ed)?\b.*)$", re.I)


def siisti(raita):
    """Raidan nimi pelaajan kirjoittamassa muodossa, tai None jos se ei ole oma biisinsä."""
    t = (raita.get("title") or raita.get("title_short") or "").replace("’", "'").replace("‘", "'").replace("`", "'").replace("´", "'")
    t = re.sub(r"[\"“”″„]", "", t)
    if "%2" in t:
        t = urllib.parse.unquote(t)
    if "**" in t or "{" in t or "|" in t or re.fullmatch(r"\s*\[[^\]]*\]\s*", t):        # sensuroitu nimi, välisoitto
        return None
    t = re.sub(r"\s+(–\s*)?duet with\s.*$", "", t, flags=re.I)
    if re.search(r"karaoke|instrumental|medley|commentary|interview|\brmx\b|skit|intro\b|a ?cappella|playback", t, re.I):
        return None
    t = re.sub(r"\s*[\(\[][^\)\]]*[\)\]]?", "", t) if not re.match(r"\s*[\(\[]", t) else re.sub(r"(?<=\S)\s*[\(\[][^\)\]]*[\)\]]?", "", t)
    t = re.sub(r"^(.+?)\s*:\s*\1$", r"\1", t.strip())        # "My Mind : My Mind"
    t = VERSIO.sub("", t)
    t = re.sub(r"\s+(feat\.?|ft\.?|featuring)\s.*$", "", t, flags=re.I)
    t = re.sub(r"\s+(remastered|remaster|akustinen|acoustic version|radio edit|uusi versio|\d{4} versio|\d{4} remaster(ed)?)$", "", t, flags=re.I)
    t = re.sub(r"\S*\]", "", t) if "]" in t and "[" not in t else t
    t = re.sub(r"\s+", " ", t).strip(" .-–*\"“”,;")
    if not nrm(t) or ROSKA.search(t) or len(t) > 60 or (nrm(t).isdigit() and len(nrm(t)) > 4) or len(nrm(t)) < 2:
        return None
    if re.search(r":.*\b(act|scene)\b|\bop\b\.? ?\d|\bno\b\. ?\d|\b(sonata|concerto|symphony|movement|suite)\b", t, re.I):
        return None
    if t.islower() or (t.isupper() and len(t) > 6):
        t = t.lower()
        t = t[0].upper() + t[1:]
    return t


# ---------------------------------------------------------------- en.wikipedia
wkanta = sqlite3.connect(VM / "wiki.sqlite", check_same_thread=False, timeout=60)
wkanta.execute("PRAGMA journal_mode=WAL")
wkanta.execute("CREATE TABLE IF NOT EXISTS vm (sivu TEXT PRIMARY KEY, teksti TEXT)")
WIKI = "wiki" in sys.argv[1:2]


def wiki(sivu, taso=0):
    r = wkanta.execute("SELECT teksti FROM vm WHERE sivu = ?", (sivu,)).fetchone()
    if r:
        t = r[0]
    elif not WIKI:
        return ""
    else:
        t = None
        for yritys in range(3):
            time.sleep(0.8)      # nopeammin tulee 429
            try:
                with urllib.request.urlopen(urllib.request.Request(
                        "https://en.wikipedia.org/w/index.php?" + urllib.parse.urlencode({"title": sivu, "action": "raw"}),
                        headers={"User-Agent": "music-quiz-data/1.0"}), timeout=20) as v:
                    t = v.read().decode()
                break
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    t = ""
                    break
                time.sleep(min(60, int(e.headers.get('retry-after') or 0) or 5 * (yritys + 1)))
            except Exception:
                time.sleep(3)
        if t is None:
            return ""
        wkanta.execute("INSERT OR REPLACE INTO vm VALUES (?, ?)", (sivu, t))
        wkanta.commit()
    m = re.match(r"\s*#REDIRECT\s*:?\s*\[\[([^\]|#]+)", t, re.I)
    return wiki(m[1].strip(), taso + 1) if m and taso < 3 else t


def wsiisti(x):
    x = html.unescape(x)
    x = re.sub(r"\|(?:i|italic|nocat|cat|size|proto)=\w+", "", x)
    x = re.sub(r"<ref[^>]*/>|<ref.*?</ref>|<!--.*?-->", "", x, flags=re.S)
    x = re.sub(r"\b[\w-]+\s*=\s*\"[^\"\n]*\"", "", x)       # taulukon muotoilut
    x = re.sub(r"\{\{(?:nowrap|lang\|\w+|sort\|[^|{}]*|small)\|([^{}]*)\}\}", r"\1", x, flags=re.I)
    x = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", x)
    x = re.sub(r"\{\{sort(?:name)?\|[^|{}]*\|([^{}|]*)[^{}]*\}\}", r"\1", x, flags=re.I)
    return re.sub(r"<[^>]*>|'{2,}|\{\{[^{}]*\}\}", "", x)


OTSIKKO_ON = re.compile(r"single|discograph|songs|track ?list|promotional|appearance|featur|collaborat|charted|albums|guest|other", re.I)
OTSIKKO_EI = re.compile(r"video|award|reference|tour|filmograph|note|external|see also|written|production|unreleased|performed|background|not credited|cover|book|television", re.I)


def wiki_biisit(teksti, luettelo=False):
    """[(nimi, listasija tai None)] taulukoista ja luetteloista."""
    ulos, on = [], luettelo
    ylin_ei = False
    rivit = wsiisti(teksti).split("\n")
    for i, r in enumerate(rivit):
        m = re.match(r"(=+)\s*(.*?)\s*=+\s*$", r)
        if m:
            if len(m[1]) <= 2:
                ylin_ei = bool(OTSIKKO_EI.search(m[2]))
                on = bool(OTSIKKO_ON.search(m[2])) and not ylin_ei
            elif not ylin_ei:
                on = (on or bool(OTSIKKO_ON.search(m[2]))) and not OTSIKKO_EI.search(m[2])
            continue
        m = re.match(r"\s*[|!*#:]+(?:[^\"“|]*\|)?[^\"“A-Za-zÅÄÖåäö]{0,30}[\"“]([^\"”]{2,70})[\"”]", r)
        if m and on:
            sija = None
            for s in ([r[m.end():]] + rivit[i + 1:i + 5]):
                if s.startswith("|-"):
                    break
                for solu in re.split(r"\|\|", s.split("!!")[0]):
                    solu = solu.rsplit("|", 1)[-1].strip() if "|" in solu else (solu.strip() if s is not r[m.end():] else "")
                    if sija is None and re.fullmatch(r"\d{1,2}|[–—-]", solu):
                        sija = int(solu) if solu.isdigit() else 0
            ulos.append((m[1].strip(), sija or None))
    for m in re.finditer(r"\|\s*title\d+\s*=\s*([^\n]+)", teksti):
        ulos.append((re.split(r"\s*\|\s*(?:length|note|extra|writer|lyrics|music)", wsiisti(m[1]))[0].strip().strip('"'), None))
    return ulos


def albumisivut(teksti, nimi):
    """Linkit artistin omille albumisivuille diskografian taulukoissa."""
    osa = re.split(r"\n==[^=].*?(?:video|award|reference|member|external).*?==\s*\n", teksti, flags=re.I)[0]
    i = osa.lower().find("discography")
    linkit = re.findall(r"''\[\[([^\]|#]+)", osa[max(i, 0):])
    return list(dict.fromkeys(x.strip() for x in linkit))[:25]


def wiki_artisti(q, lista_al):
    """Artistin biisit en.wikipediasta: {avain: (nimi, listasija)}. Sivu kelpaa, jos siinä on pelin listan biisejä."""
    ulos = {}
    nimet = [tama_nimi(q), *MUUT.get(loppu(q), [])]
    fi = suomalainen(q)
    for nimi in nimet[:3]:
        N = nimi[0].upper() + nimi[1:] if fi and nimi[:1].isalpha() else nimi.title() if nimi.islower() else nimi
        if fi and nimi.islower():
            N = nimi.title()
        if fi:
            sivut_ = [N, *(f"{N} ({x})" for x in ("singer", "band", "rapper", "musician") if nimi == nimet[0])]
        else:
            sivut_ = [f"List of songs recorded by {N}", f"{N} discography", f"{N} singles discography"]
        loytyi = False
        for s in sivut_:
            if fi and loytyi:       # yksi artistisivu riittää, sen päälle erillinen diskografia
                s = f"{sivu} discography"
                if not re.search(r"discography *[\]|}]", wiki(sivu)):
                    break
            t = wiki(s)
            if fi and not loytyi:      # täsmennyssivulta oikea sivu
                for x in re.findall(r"[\[|{](" + re.escape(N) + r" \([^)|]*(?:singer|band|rapper|musician|duo|group)\))", t):
                    if x not in sivut_:
                        sivut_.append(x)
            if not t or (fi and not re.search(r"finnish|finland|suom", t, re.I)):
                continue
            b = wiki_biisit(t, s.startswith("List of songs"))
            if fi and "discography" not in s:
                for x in albumisivut(t, N):
                    at = wiki(x)
                    # Vain artistin oma levy: ei Vain elämää -kokoelmia, dokumentteja eikä keikkatallenteita.
                    m = re.search(r"\|\s*artist\s*=([^\n]*)", at)
                    laji = re.search(r"\|\s*type\s*=\s*([^\n|]*)", at)
                    if m and nrm(N) in nrm(m[1]) and not re.search(r"vain elämää", x, re.I) and not (laji and re.search("video|live|documentary|film", laji[1], re.I)):
                        b += [(n, None) for n, _ in wiki_biisit(at) if re.search(r"title\d+\s*=|track ?list", at, re.I)]
            osuu = {avain(n) for n, _ in b} & lista_al
            if len(osuu) < 2:
                if fi and loytyi:
                    break
                if fi and re.search(r"finnish[^.]{0,80}(singer|rapper|band|group|duo|musician|artist|hip hop|songwriter)", t[:6000], re.I) and re.search("infobox (musical|person|band)", t, re.I):
                    loytyi, sivu = True, s
                continue
            for n, sija in b:
                n = siisti({"title": n})
                if n:
                    v = ulos.get(avain(n))
                    ulos[avain(n)] = (v[0] if v else n, min(x for x in (sija, v[1] if v else None, 999) if x) if (sija or v and v[1]) else None)
            if fi and loytyi:
                break
            loytyi, sivu = True, s
    return ulos


# ---------------------------------------------------------------- vertailu peliin
VIERAS = set("nicht ich und der das ist zu von vom mein meine dein voor ik ogen sterren de dor drag dragostea ochii nu pune pentru "
             "el los las que tengo soy playa sexo noche corazon amor amo grande um uma sua sorte sinta casa todo mundo vai carona di "
             "il che non fuori som och pa mig dig jag ar du det ett vill hai haide fir vino le les des est je mon tu mi".split()) - {"vai", "hai", "mi", "tu"}
FI_MUOTO = re.compile(r"(ssa|ssä|lla|sta|lta|lle|ksi|nen|mme|tte|kaan|aan|een|iin|uun|inen|uus|ton|lee|vat|taa|kaa|jat|set)$|uo|ie[ln]|yy|aa|uu")
SANAT = {"suomeksi": collections.Counter(), "englanniksi": collections.Counter()}


def kieli(n):
    """suomeksi, englanniksi tai None biisin nimestä."""
    if not SANAT["suomeksi"]:
        for r in pelin_lista("perinne-biisit-fi"):
            for k in SANAT:
                if k in r["tagit"]:
                    SANAT[k].update(nrm(r["nimi"]).split())
    w = nrm(n).split()
    if VIERAS & set(w) or re.search(r"[^a-zåäöéü0-9 ',.!?&:/-]", n.lower()):
        return None
    fi, en = SANAT["suomeksi"], SANAT["englanniksi"]
    p = sum(math.log((fi[x] + .5) / (en[x] + .5) / 3) if fi[x] + en[x] else (0.6 if FI_MUOTO.search(x) else -0.8) for x in w) + (2 if re.search("[äö]", n) else 0)
    return "suomeksi" if p > 0 else "englanniksi" if all(en[x] >= 2 and en[x] > fi[x] for x in w) else None


VERSIOSULKU = re.compile(r"feat|ft\b|with |remaster|live|version|versio|remix|mix\b|edit|mono|stereo|demo|bonus|from|acoustic|akustinen|instrumental|"
                         r"karaoke|take|session|\d{4}|soundtrack|album|single|original|explicit|vain elämää|elokuva|radio|klubi|prod|kanssa|"
                         r"unplugged|cover|theme|tunnus|extended|deluxe|medley|part|pt|osa|featuring|and |ja |&|vs|english|spanish|video|dub|vip|tv|orchestral|tapes|relics|pascha|sword of|suomilove|rehearsal|vault|studio|long pond|night|by |dedicated|tribute|chapter|anniversary|recorded|bachata|sing-a-long|slowed|coldplay|aka|for you|roadblock|irreem|abridged|restrung|piano|mode|cabo|saturday|playstation|encore|interlude|duet|beats|no rap|track|versión|reimagined|ver$|mashup|back in time|sped up|stripped|surrender|save me|club|show|hayride|performance|bbc|incomplete|stockholm|alternate|girls trip|experience|mugler|inédit|rework|b-side|smoke|from rmx|bpm|kausi|secret|outro|accapella|unmastered", re.I)


def taysinimi(r):
    """Sulkeineen: "Don't You (Forget About Me)" -> alias "Don't You Forget About Me"."""
    t = VERSIO.sub("", (r.get("title") or "").replace("’", "'")).strip()
    t = re.sub(r"\s+from\s+[\"“].*$", ")" if t.count("(") else "", t)
    s = re.findall(r"[\(\[]([^\)\]]*)[\)\]]", t)
    if len(s) != 1 or VERSIOSULKU.search(s[0]) or len(nrm(s[0])) < 3 or re.search(r"\b(live|session|version|mix|remix|remaster\w*)\b", t, re.I) or len(t) > 60:
        return None
    return re.sub(r"\s+", " ", re.sub(r"\s+from\s+[\"“].*$|[\(\)\[\]]", " ", t)).strip()


# Silmämääräisesti tarkistetut: ei artistin biisejä tai väärä nimi.
OHITA = {
    "sunrise-avenue": ["6"], "antti-tuisku": ["Speak 1", "Speak 2", "Speak 3"], "alma": ["Sans pleurs"], "cheek": ["DJ RZY & Nuoriso"], "leevi-and-the-leavings": ["Nigger Jonas"], "frederik": ["Preteen"],
    "erin": ["Everything For Love", "Hypothetically", "Sarah"], "kaija-koo": ["Steel City", "Radio Girls"],
    "oasis": ["Setting Sun"], "spice-girls": ["Weird Al"], "benjamin": ["Paradise", "Kitobero", "Bad Luck Love", "Mama"], "mirella": ["Pardon"],
    "hector": ["1962", "Oodi \"Varjoille"], "sia": ["Mtg da sia - angel by the wings"], "apulanta": ["Motion Pictures"],
    "children-of-bodom": ["Trashed and Lost in Helsinki", "Past Talk", "Trashed And Lost In Helsinki - Children of Bodom's Night Out"],
    "ibe": ["Lampu Taman", "1/3 Waktu"], "jvg": ["Nacht", "Morgen", "Wachten Op Morgen", "Samen Met Jou"],
    "irina": ["3:17 am", "Allez on verra bien", "Mai Tare", "Tu si Eu", "Inima mea te striga", "Tu Secreto", "Roberto P", "Siempre fui yo"],
    "arttu-wiskari": ["Up Where We Belong", "In the Heat of the Night", "Ice Cream Man", "Romanssi"], "hevisaurus": ["Hirmuliskojen pikkujoululevy"],
    "happoradio": ["(Forgive me)", "Forgive me"], "limp-bizkit": ["Battlefield: The After-party"], "aqua": ["Aqua sangen", "Lollipop Acid Rave"],
    "zara-larsson": ["Stateside + Zara Larsson"], "daft-punk-pharrell-williams-j": ["Ian Pooley Chord Memory", "Off", "Drive Unreleased 1994", "Gabrielle , Forget About the World"],
    "sabrina-carpenter": ["Cupid – Twin Ver"], "dua-lipa": ["The Hills", "Rollin'", "Did You See", "In the Room : Tears Dry on Their Own"],
    "adele": ["1.2.3", "Le masque"], "basshunter": ["One,Two"], "billie-eilish": ["Bad Dude"], "red-hot-chili-peppers": ["Lyon 6.6.06"], "lady-gaga": ["Dagger One Is Hit", "Time To Let Go", "Penny Returns", "Tally Two", "What's The Plan", "F-14"],
    "madonna": ["Madonna vs. Avicii – Girl Gone Wild", "La Isla Bonita 2008"], "elvis-presley": ["Also Sprach Zarathustra"],
    "dingo": ["Maria Certeza", "Para pra Pensar", "Moving on", "Dip Yo Hips", "J word", "J word :", "Yahabibi 2", "YOLO 2", "ATLAS", "Sol", "Ikoni", "Indiana",
              "Lontoo Deluxe", "On Me", "D.i.n.g.o", "Girlzilla", "La flaca", "Fifteen", "Kuchek Dingo"],
}
OHITA_KAIKILTA = set()
# Vain nämä lähteet kelpaavat (Deezer-sivu on sekaisin samannimisten kanssa).
VAIN_SUOMI = {"ibe", "turisti", "ares", "stig", "evelina", "benjamin", "kasmir", "irina", "tiktak", "mirella", "dingo", "bess", "erin", "kikka", "frederik"}
PUHDAS = {"j-karjalainen", "juice-leskinen"}      # sivulla vain artistin omia, myös erikoiset nimet
WIKI_EI = {"vesala", "tiktak", "maroon-5"}     # sivulla PMMP:n biisejä, englanniksi käännettyjä nimiä tai muiden levytyksiä
YHTEISLAULU = {"lohtu"}      # monen artistin hyväntekeväisyyslaulu: ei kenenkään tunnetuin
# Listalla jo olevat samannimisten ulkomaisten artistien biisit pois: loppu(id) -> [nimi]
POIS = {
    "jvg": ["En el Fusion", "Viajando juntos", "Olvidando", "¿Por que?", "Déjame conocerte", "No dejan fumarla", "Indebida", "La noche"],
    "stig": ["Bezig", "Verleden", "Aftrap", "Gedaan", "Glas Halfvol", "Gelikt", "Meester", "Topvorm", "Feilloos", "Bankdrukken", "Sheraldo Becker",
             "Steekproef", "Evenaar", "Leef"],
    "frederik": ["Eu Acredito", "På Loftet Sidder Nissen", "Søren Banjomus", "Juletræet Med Sin Pynt", "Cykelsangen", "Er Det Sandt", "Jeg Gror",
                 "Lyset Og Mørket", "Det Lille Problem", "De Skal På Arbejde (Arbejder Sangen)", "Året Rundt", "På Madagaskar Er Jeg Født",
                 "Naturen Går Sin Gang", "Grün, Grün, Grün, Ist Alles Was Ich Habe", "Alle Meine Entlein", "Zeigt Her Eure Füße",
                 "Häschen In Der Grube", "Müde Bin Ich, Geh Zur Ruh", "Taler, Taler Du Mußt Wandern", "Hänsel Und Gretel",
                 "Fuchs Du Hast Die Gans Gestohlen", "Ich Gehe Mit Meiner Laterne", "(Gesungen)"],
    "ares": ["N-am Uitat", "Baietii Cu Speish", "Ultimul Cantec", "Parfum De Iarna"],
    "irina": ["ki tudja ez melyik kerület (Szelektor 24)", "Gynaika Einai", "mariposas", "enero", "calma", "water lilies", "hilos", "el mar", "Sem Você"],
    "evelina": ["Plaki, Plak", "Visko Bus", "Barbė", "Erotevmenes Thalasses", "Gnistrande Vinterfamn"],
    "erin": ["Em Đã Hứa Sẽ Không Khóc Nữa 2"], "sanni": ["Verliebt/Vermisst", "Ich stehe immer wieder auf"],
    "kikka": ["Dimmi che mi amerai", "Noël reste la", "Ton premier Noël", "Noël sans frontières"],
    "robin-packalen": ["Любит 2", "Kisko Bolu", "Wapis", "Kya Khabar Tenu", "Sadke Jawan"], "tiktak": ["Borrarte", "Pardonnez-moi"],
}
KASIN = {"sabrina-carpenter": [("Cupid", 60, [])], "zara-larsson": [("Stateside", 30, [])], "sunrise-avenue": [("6-0", 20, [])]}       # loppu(id) -> [(nimi, sijalle, [alias])]


TUNNETUT = {}


def toisen_hitti(k, lid):
    """Onko nimi toisen ulkomaisen artistin tunnetuimpia biisejä? Wikipedian luetteloissa on myös konserteissa laulettuja lainoja."""
    if not TUNNETUT:
        for q in kysymykset():
            if not suomalainen(q):
                l = pelin_lista(q["l"])
                for r in l[:int(len(l) * 0.3)]:
                    TUNNETUT.setdefault(avain(r["nimi"]), set()).add(q["l"])
    return " " in k and bool(TUNNETUT.get(k, set()) - {lid})


def lahella(a, b):
    """Enintään yhden kirjaimen lisäys, poisto tai vaihto (ei numeroero)."""
    if abs(len(a) - len(b)) > 1 or a == b:
        return a == b
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]:
        i += 1
    if (a[i:i + 1] + b[i:i + 1]).strip().isdigit():
        return False
    return a[i + 1:] == b[i + 1:] or a[i:] == b[i + 1:] or a[i + 1:] == b[i:]


def osat(n, sija, wikista=False):
    """Tuplasingle "Heartbreaker/Days" kahdeksi, kun toinen puoli on tuttu biisi. "Meistä/Teistä" on yksi biisi."""
    o = [x.strip() for x in re.split(r"\s*/\s*", n)]
    if len(o) > 1 and all(o) and (any(avain(x) in sija for x in o) or (wikista and " / " in n)):
        return [x for x in o if len(x) > 2]
    return [n]


def varma_suomi(n):
    """Suomea sanojen eikä pelkän päätteen perusteella."""
    w = nrm(n).split()
    return kieli(n) == "suomeksi" and not re.search("[^a-zåäö0-9 ',.!?&:/-]", n.lower()) and \
        2 * sum(SANAT["suomeksi"][x] > SANAT["englanniksi"][x] for x in w) >= len(w)


def ehdokkaat(q):
    """{avain: dict(n, rank, sija, tapa, a)} biisit, joita pelin listalla ei ole, ja aliakset listalla oleville."""
    lista, al, idt, raidat = kerää(q)
    fi = suomalainen(q)
    sija = {}
    for i, r in enumerate(lista):
        for a in {avain(r["nimi"]), *(ilman_the(x) for x in r["al"])}:
            sija.setdefault(a, i)
    kaikki, alb, rank = {}, collections.defaultdict(set), collections.Counter()
    for r, a, tapa in raidat:
        n = siisti(r)
        if n and fi:        # "Pianomies - Piano Man": suomennoksen alkuperäinen nimi pois
            n = re.split(r"\s+[-–]\s*(?!\d)|[-–]\s+|\s+:\s*", n)[0].strip() or n
        if not n:
            continue
        for osa in osat(n, sija, True):
            k = avain(osa)
            if not k:
                continue
            alb[a].add(k)
            if (r.get("rank") or 0) != 100000:
                rank[k] = max(rank[k], r.get("rank") or 0)
            x = kaikki.setdefault(k, {"n": osa, "tapa": tapa, "albumit": set(), "a": collections.Counter(), "e": r["artist"]["name"]})
            x["puolikas"] = x.get("puolikas", True) and osa != n
            if tapa != "vieras":
                x["tapa"] = tapa
            x["albumit"].add(a)
            ty = taysinimi(r)
            if ty and osa == n:
                x["a"][ty] += 1
    tuttu = lambda k: k in sija
    omia = [v["n"] for k, v in kaikki.items() if tuttu(k)]
    osuus = len(omia) / max(1, len(kaikki))
    suomea = fi and sum(kieli(r["nimi"]) == "suomeksi" for r in lista) >= 0.55 * len(lista)
    suomea = (suomea or loppu(q) in VAIN_SUOMI) and loppu(q) not in PUHDAS
    sekaisin = osuus < 0.4 or loppu(q) in VAIN_SUOMI
    w = {} if loppu(q) in WIKI_EI else wiki_artisti(q, al)
    huiput = [(p, sija[k]) for k, (_, p) in w.items() if p and k in sija]
    tiedetyt = sorted((-rank[k], sija[k]) for k in rank if k in sija and rank[k])
    N = len(lista)

    def paikka(k, wp):
        p = []
        if rank[k] and len(tiedetyt) >= 8:
            i = sum(x[0] < -rank[k] for x in tiedetyt)
            lahi = sorted(s for _, s in tiedetyt[max(0, i - 4):i + 5])
            p.append(max(int(i / len(tiedetyt) * N), lahi[len(lahi) // 2]))
        elif rank[k]:
            p.append(int(N * 0.7))
        if wp and fi:
            lahi = sorted(s for h, s in huiput if abs(h - wp) <= 3)
            p.append(max(3 + wp, lahi[len(lahi) // 2] if len(lahi) >= 3 else 6 + 2 * wp))
        return min(N - 1, max(3, min(p))) if p else int(N * 0.8)

    uudet, hylatyt, alias = {}, [], {}
    vieraita = sum(not tuttu(k) and kieli(v["n"]) is None for k, v in kaikki.items()) if suomea else 0
    tiivis = {s.replace(" ", "") for s in sija if len(s) > 6}
    listanimi = {i: r["nimi"] for i, r in enumerate(lista)}
    for k, x in kaikki.items():
        if k.replace(" ", "") in tiivis and not tuttu(k):      # #getitright = Get It Right
            continue
        if tuttu(k):
            uusia = [] if fi else [a for a, m in x["a"].items() if m >= 2 and ilman_the(nrm(a)) not in al]
            if uusia:
                alias.setdefault(listanimi[sija[k]], set()).update(uusia)
            continue
        tuttuja = max((sum(map(tuttu, alb[a])) for a in x["albumit"]), default=0)
        tiheys = max((sum(map(tuttu, alb[a])) / len(alb[a]) for a in x["albumit"]), default=0)
        ki = kieli(x["n"])
        if suomea:
            ok = (varma_suomi(x["n"]) if sekaisin or vieraita > 5 else ki == "suomeksi") or (not sekaisin and vieraita <= 5 and (tuttuja or ki == "englanniksi")) or (tuttuja >= 2 and tiheys >= 0.3)
        else:
            ok = not sekaisin or (tuttuja >= 2 and tiheys >= 0.3) or (fi and ki == "englanniksi" and osuus > 0.3)
        if x["tapa"] == "vieras" and suomea and (ki is None or sekaisin and not varma_suomi(x["n"])):
            ok = False
        if not ok and k not in w:
            hylatyt.append(x["n"])
            continue
        s = paikka(k, w.get(k, (0, None))[1])
        if (sekaisin and tuttuja < 2) or k in YHTEISLAULU:
            s = max(s, int(N * 0.6))
        elif not fi and x["tapa"] == "vieras" or x.get("puolikas"):
            s = max(s, int(N * 0.3))
        elif loppu(q) == "jope-ruonansuu":      # sketsit ja laulut sekaisin, Deezerin luvut vajaat
            s = max(s, int(N * 0.35))
        uudet[k] = {"n": x["n"], "sijalle": s, "a": sorted(x["a"]), "tapa": x["tapa"], "rank": rank[k], "e": x["e"]}
    for k, (n, wp) in w.items():
        for osa in osat(n, sija, True):
            k = avain(osa)
            if k and k not in sija and k not in uudet and k.replace(" ", "") not in tiivis and (fi or not toisen_hitti(k, q["l"])):
                uudet[k] = {"n": osa, "sijalle": paikka(k, wp), "a": re.findall(r":\s*[IVX]+\.\s*(.+)", osa), "tapa": "wiki", "rank": rank[k], "e": ""}
    for n, s, a in KASIN.get(loppu(q), []):
        uudet[avain(n)] = {"n": n, "sijalle": s, "a": a, "tapa": "käsin", "rank": 0, "e": ""}
    ohita = {avain(x) for x in OHITA.get(loppu(q), [])} | {avain(x) for x in OHITA_KAIKILTA}
    # Yhden kirjaimen ero pitkässä nimessä kelpaa pelissä jo nyt, joten sama biisi ei tule kahdesti.
    uudet = {k: v for k, v in uudet.items() if k not in ohita and not (len(k) >= 7 and any(lahella(k, s) for s in sija))}
    return {"uudet": uudet, "hylatyt": hylatyt, "alias": alias, "idt": idt, "osuus": osuus, "N": N, "raitoja": len(kaikki), "wiki": len(w),
            "sekaisin": sekaisin}


def valitut_kysymykset(regex=""):
    jarj = lambda q: (not suomalainen(q), not q["id"].startswith(("biisit-", "bm-")))
    return sorted((q for q in kysymykset() if re.search(regex or "", q["id"])), key=jarj)


if __name__ == "__main__" and VERKKO:
    t0 = time.time()
    qs = valitut_kysymykset(sys.argv[2] if len(sys.argv) > 2 else "")

    def yksi(q):
        try:
            _, al, idt, r = kerää(q)
            return f"{q['id']} {idt} raitoja {len(r)}"
        except Exception as e:
            return f"{q['id']} VIRHE {e!r}"
    with ThreadPoolExecutor(6) as p:
        for n, s in enumerate(p.map(yksi, qs), 1):
            print(n, round(time.time() - t0), s, flush=True)
    print("valmis")


if __name__ == "__main__" and WIKI:
    for q in valitut_kysymykset(sys.argv[2] if len(sys.argv) > 2 else ""):
        al = alist(pelin_lista(q["l"]))
        w = wiki_artisti(q, al)
        uudet = {k: v for k, v in w.items() if k not in al}
        print(q["id"], len(w), "uusia", len(uudet), sorted(uudet.values(), key=lambda v: v[1] or 99)[:6], flush=True)


if __name__ == "__main__" and sys.argv[1:2] == ["nayta"]:
    for q in valitut_kysymykset(sys.argv[2]):
        e = ehdokkaat(q)
        print(f"== {q['id']} N={e['N']} raitoja={e['raitoja']} osuus={e['osuus']:.2f} wiki={e['wiki']} idt={e['idt']} uusia={len(e['uudet'])}{' SEKAISIN' if e['sekaisin'] else ''}")
        print("; ".join(f"{v['n']}{'~' + v['e'] if v['tapa'] == 'vieras' else ''}{'*' if v['tapa'] == 'wiki' else ''} {v['sijalle']}" for v in sorted(e["uudet"].values(), key=lambda v: v["sijalle"])))
        print("  HYLÄTYT", len(e["hylatyt"]), "; ".join(e["hylatyt"][:40]))
        print("  ALIAS", {k: sorted(v) for k, v in list(e["alias"].items())[:12]})

if __name__ == "__main__" and sys.argv[1:2] == ["tee"]:
    ulos = {"lisaa": {}, "alias": {}}
    rivi = []
    for q in valitut_kysymykset():
        e = ehdokkaat(q)
        rivi.append((q["id"], e["N"], len(e["uudet"]), round(e["osuus"], 2), e["wiki"], len(e["idt"])))
        if e["uudet"]:
            ulos["lisaa"][q["l"]] = [{"n": v["n"], "sijalle": v["sijalle"], **({"a": v["a"]} if v["a"] else {})}
                                     for v in sorted(e["uudet"].values(), key=lambda v: v["sijalle"])]
        if POIS.get(loppu(q)):
            nimet = {r["nimi"] for r in pelin_lista(q["l"])}
            ulos.setdefault("pois", {})[q["l"]] = sorted(n for n in nimet if any(n == x or x == "(Gesungen)" and x in n for x in POIS[loppu(q)]))
        if e["alias"]:
            ulos["alias"][q["l"]] = {k: sorted(v) for k, v in e["alias"].items()}
    apu = ULOS.with_suffix(".tmp")
    apu.write_text(json.dumps(ulos, ensure_ascii=False, indent=1))
    apu.replace(ULOS)
    print("artisteja", len(ulos["lisaa"]), "biisejä", sum(map(len, ulos["lisaa"].values())), "aliaksia", sum(len(v) for v in ulos["alias"].values()))
    for r in rivi:
        print(*r)
