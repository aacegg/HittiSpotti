"""Harvinaisimman keruu: arjen musiikkiaiheet (merkit, elokuvat, tv, radio, sovellukset).

    python3 scripts/harvinainen/kerays/arki.py

Tulos: scripts/harvinainen/data/kerays/arki.json (ks. KERAYS.md).
Wikidata-haut wd.py:n välimuistiin, wikisivut valimuisti/arki/.
Suosio: käsin järjestetty kärki, muille Wikidatan kieliversioiden määrä.
"""
import json, re, sys, time, urllib.parse, urllib.request
from pathlib import Path

HAK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HAK))
import wd
from tarkista_kerays import nrm

TYO = HAK / "valimuisti" / "arki"
ULOS = HAK / "data" / "kerays" / "arki.json"


def q_(u): return u.rsplit("/", 1)[1]


def wiki(sivu):
    TYO.mkdir(parents=True, exist_ok=True)
    p = TYO / (sivu + ".txt")
    if not p.exists():
        u = f"https://en.wikipedia.org/w/index.php?title={urllib.parse.quote(sivu)}&action=raw"
        for yritys in range(5):
            try:
                with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": wd.UA}), timeout=60) as r:
                    p.write_text(r.read().decode())
                break
            except Exception:
                time.sleep(20 * (yritys + 1))
        else:
            raise SystemExit("sivun haku epäonnistui: " + sivu)
        time.sleep(5)
    return p.read_text()


def kysy(k):
    try:
        r = wd.sparql(k)
    except SystemExit:
        print("EPÄONNISTUI:", k[:300], file=sys.stderr)
        raise
    time.sleep(1.2)
    return r


def idt(where):
    return sorted({q_(r["x"]) for r in kysy("SELECT DISTINCT ?x WHERE { %s }" % where)})


def tiedot(ids, vuosi=False):
    """qid -> {fi, en, art, s, al, y}"""
    ids = sorted(set(ids))
    D = {q: {"al": [], "s": 0} for q in ids}
    for i in range(0, len(ids), 250):
        v = "VALUES ?x {%s}" % " ".join("wd:" + q for q in ids[i:i + 250])
        for r in kysy("""SELECT ?x ?fi ?en ?mul ?s ?art WHERE { %s ?x wikibase:sitelinks ?s.
 OPTIONAL{?x rdfs:label ?fi FILTER(lang(?fi)="fi")} OPTIONAL{?x rdfs:label ?en FILTER(lang(?en)="en")}
 OPTIONAL{?x rdfs:label ?mul FILTER(lang(?mul)="mul")}
 OPTIONAL{?a schema:about ?x; schema:isPartOf <https://fi.wikipedia.org/>; schema:name ?art} }""" % v):
            d = D[q_(r["x"])]
            for k in ("fi", "en", "art", "mul"):
                if r.get(k): d[k] = r[k]
            d["s"] = int(r["s"])
        for r in kysy('SELECT ?x ?al WHERE { %s ?x skos:altLabel ?al FILTER(lang(?al) IN ("fi","en")) }' % v):
            D[q_(r["x"])]["al"].append(r["al"])
        if vuosi:
            for r in kysy("SELECT ?x (YEAR(MIN(?d)) AS ?y) WHERE { %s ?x wdt:P577 ?d } GROUP BY ?x" % v.replace("VALUES", "VALUES")):
                if r.get("y"): D[q_(r["x"])]["y"] = int(float(r["y"]))
    return D


def siisti(n):
    n = re.sub(r"\s*\((?:[^()]*(?:elokuva|film|yhtye|sarja|ohjelma|company|brand|radio|yritys|peli|game|guitar|series|manufacturer|TV|vuoden)[^()]*|\d{4})\)\s*$", "", n)
    return n.strip()


class Lista:
    def __init__(self):
        self.r, self.ix = [], {}

    def lisaa(self, nimi, al=(), s=1, t=()):
        nimi = siisti(nimi)
        if not nrm(nimi) or re.fullmatch(r"Q\d+", nimi):
            return None
        al = [siisti(a) for a in al if a and nrm(a)]
        avaimet = [nrm(nimi)]
        rivi = self.ix.get(avaimet[0])
        if rivi is None:
            rivi = {"n": nimi, "a": [], "s": s, "t": []}
            self.r.append(rivi)
            self.ix[avaimet[0]] = rivi
        rivi["s"] = max(rivi["s"], s)
        for a in [nimi] + al:
            if nrm(a) != nrm(rivi["n"]) and nrm(a) not in {nrm(x) for x in rivi["a"]} and len(a) <= 90:
                rivi["a"].append(a)
                self.ix.setdefault(nrm(a), rivi)
        rivi["t"] = sorted(set(rivi["t"]) | set(t))
        return rivi

    def wd(self, D, q, t=(), lisa_al=()):
        d = D[q]
        nimi = d.get("art") or d.get("fi") or d.get("en") or d.get("mul")
        if not nimi:
            return
        al = [d.get(k) for k in ("fi", "en", "mul")] + [a for a in d["al"] if len(a) > 1] + list(lisa_al)
        al = [a for a in al if a and not re.fullmatch(r"[\x00-\x7f]{0,1}", a)]
        return self.lisaa(nimi, al, 1 + d["s"], t)

    def karki(self, teksti):
        """'Nimi|alias|alias' riveittäin, tärkein ensin."""
        rivit = [x.strip() for x in teksti.strip().split("\n") if x.strip()]
        for i, x in enumerate(rivit):
            osat = x.split("|")
            vanha = next((self.ix[nrm(o)] for o in osat if nrm(o) in self.ix), None)
            if vanha is not None:
                if nrm(osat[0]) != nrm(vanha["n"]):
                    vanha["a"].append(vanha["n"])
                    vanha["n"] = osat[0]
                    vanha["a"] = [a for a in vanha["a"] if nrm(a) != nrm(osat[0])]
                    self.ix[nrm(osat[0])] = vanha
                r = vanha
                self.lisaa(r["n"], osat[1:])
            else:
                r = self.lisaa(osat[0], osat[1:])
            r["s"] = 100000 - i * 100

    def pois(self, nimet):
        pois = {nrm(x) for x in nimet.split(";") if x.strip()}
        self.r = [r for r in self.r if nrm(r["n"]) not in pois]
        self.ix = {k: v for k, v in self.ix.items() if v in self.r}


def linkit(teksti):
    """luettelorivien ensimmäinen linkki tai pelkkä teksti"""
    teksti = re.sub(r"<!--.*?-->|<ref[^>]*/>|<ref.*?</ref>", "", teksti, flags=re.S)
    out = []
    for rivi in teksti.split("\n"):
        m = re.match(r"^\*+\s*(.*)", rivi)
        if not m: continue
        x = m.group(1)
        x = re.sub(r"\{\{ill\|([^|}]+)(?:\|[^}]*?lt=([^|}]+))?[^}]*\}\}", lambda g: "[[%s]]" % (g.group(2) or g.group(1)), x)
        l = re.match(r"\s*'*\[\[([^\]|#]*)(?:#[^\]|]*)?(?:\|([^\]]+))?\]\]", x)
        if l:
            out.append((l.group(2) or l.group(1), l.group(1)))
        else:
            n = re.split(r"\s[–-]\s|\(|\{\{|\[", x)[0].strip(" ',*:")
            if n: out.append((n, ""))
    return out


L, K = {}, []


def kysymys(qid, teksti, lista, vajaa=False, ehto=None):
    k = {"id": qid, "k": teksti, "l": lista, "p": "lajit"}
    if ehto: k["e"] = ehto
    if vajaa: k["vajaa"] = True
    K.append(k)


def tallenna():
    for l in L.values():
        for r in l.r:
            r["a"] = r["a"][:14]
    json.dump({"aihe": "arki", "lahteet": [
        "Wikidata SPARQL (P1056, P136, P921, P31; sitelinks)",
        "en.wikipedia: List of guitar manufacturers", "en.wikipedia: List of piano brand names",
        "en.wikipedia: List of loudspeaker manufacturers", "en.wikipedia: List of radio stations in Finland",
        "en.wikipedia: Comparison of music streaming services",
        "en.wikipedia: Disney- ja Pixar-elokuvien ja soundtrackien kappaleluettelot"],
        "listat": {k: v.r for k, v in L.items()}, "kysymykset": K},
        open(ULOS, "w"), ensure_ascii=False, indent=1)


def wd_lista(lista, ids, vuosi=False, t=(), suodata=None):
    D = tiedot(ids, vuosi)
    for q in sorted(D, key=lambda q: -D[q]["s"]):
        if suodata is None or suodata(D[q]):
            lista.wd(D, q, t)
    return D


# ------------------------------------------------------------ soittimet ja audio
def yhdista(l):
    """'Gibson Guitar Corporation' ja 'ESP Guitars' samaan riviin kuin lyhyt nimi."""
    paate = r"(?i)[ ,]+(guitars?|guitar (company|corporation)|drums|company|corporation|inc\.?|ltd\.?|co\.)$"
    for r in sorted(l.r, key=lambda r: -r["s"]):
        lyhyt = re.sub(paate, "", r["n"]).strip()
        if lyhyt == r["n"] or r not in l.r or len(lyhyt) < 2:
            continue
        v = l.ix.get(nrm(lyhyt))
        if v is not None and v is not r and v in l.r:
            l.r.remove(r)
            for a in [r["n"]] + r["a"]:
                l.ix[nrm(a)] = v
                if a not in v["a"]: v["a"].append(a)
            v["s"] = max(v["s"], r["s"])
        else:
            r["a"].append(lyhyt)
            l.ix.setdefault(nrm(lyhyt), r)


def merkit():
    soitin = idt("?x wdt:P1056 ?p . ?p wdt:P279* wd:Q34379 .")
    kitara = idt("VALUES ?g {wd:Q6607 wd:Q46185} ?x wdt:P1056 ?p . ?p wdt:P279* ?g .")
    ala = idt("VALUES ?i {wd:Q5986189} ?x wdt:P452 ?i .")
    audio = idt("VALUES ?p {wd:Q570 wd:Q186819} ?x wdt:P1056 ?p .")

    kit = L["arki-kitaramerkit"] = Lista()
    for nimi, _ in linkit(wiki("List_of_guitar_manufacturers").split("==See also")[0]):
        m = re.match(r"^([^,]+), (.+)$", nimi)
        al = []
        if m: nimi, al = f"{m.group(2)} {m.group(1)}", [m.group(1)]
        kit.lisaa(nimi, al, 2, ["kitara"])
    wd_lista(kit, kitara, t=["kitara"])

    so = L["arki-soitinmerkit"] = Lista()
    wd_lista(so, soitin + ala)
    for r in kit.r:
        so.lisaa(r["n"], r["a"], r["s"])
    piano = wiki("List_of_piano_brand_names")
    piano = piano[piano.find("== A =="):]
    piano = re.split(r"==\s*(?:See also|References|Notes)", piano)[0]
    for nimi, _ in linkit(piano):
        al = []
        m = re.match(r"^([^,]+), ([A-Z][\w. ]{0,12})$", nimi)
        if m: nimi, al = f"{m.group(2)} {m.group(1)}", [m.group(1)]
        so.lisaa(nimi, al, 1)

    au = L["arki-audiomerkit"] = Lista()
    teksti = wiki("List_of_loudspeaker_manufacturers")
    for m in re.finditer(r"\n\|-\s*\n\|\s*\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", teksti):
        au.lisaa(m.group(2) or m.group(1), [m.group(1)], 2)
    wd_lista(au, audio)

    for l in (so, kit):
        l.karki(KARKI_KITARA if l is kit else KARKI_SOITIN)
        l.pois(POIS_MERKIT)
    so.pois(POIS_SOITIN)
    for l in (so, kit):
        yhdista(l)
        for r in l.r:
            lyhyt = re.sub(r"\s*\((?:yhtiö|soitinvalmistaja|pianotehdas)\)$", "", r["n"])
            r["n"] = lyhyt
    au.karki(KARKI_AUDIO)
    au.pois(POIS_MERKIT)
    kysymys("arki-soitinmerkki", "Nimeä soitinvalmistaja tai soitinmerkki", "arki-soitinmerkit", True)
    kysymys("arki-kitaramerkki", "Nimeä kitaramerkki", "arki-kitaramerkit", True)
    kysymys("arki-audiomerkki", "Nimeä kuuloke- tai kaiutinmerkki", "arki-audiomerkit", True)


KARKI_KITARA = """
Fender
Gibson
Yamaha
Ibanez
Landola
Epiphone
Martin|C.F. Martin|C. F. Martin & Company|Martin & Co
Squier
Gretsch
Rickenbacker
Jackson|Jackson Guitars
ESP|ESP Guitars
Taylor|Taylor Guitars
PRS|Paul Reed Smith|PRS Guitars
Cort
Washburn
B.C. Rich|BC Rich
Schecter
Ovation
Takamine
Dean|Dean Guitars
Hagström|Hagstrom
Höfner|Hofner
Ruokangas
"""
KARKI_SOITIN = """
Yamaha
Fender
Gibson
Roland
Steinway & Sons|Steinway
Casio
Marshall|Marshall Amplification
Ibanez
Korg
Landola
Hohner
Kawai
Epiphone
Hellas
Gretsch
Pearl|Pearl Drums
Tama
Ludwig|Ludwig Drums
Zildjian|Avedis Zildjian Company
Stradivarius|Antonio Stradivari|Stradivari
Martin|C.F. Martin|C. F. Martin & Company
Selmer
Rickenbacker
Fazer
Moog
Bösendorfer|Bosendorfer
"""
KARKI_AUDIO = """
JBL
Sony
Bose
Marshall|Marshall Amplification
Apple|Apple Inc.
Samsung|Samsung Electronics
Sennheiser
Philips
Beats|Beats Electronics|Beats by Dre
Genelec
Jabra
Bang & Olufsen|B&O
Sonos
Yamaha
Panasonic
Pioneer
Skullcandy
AKG
Audio-Technica
Harman Kardon|Harman/Kardon
Logitech
Huawei
Xiaomi
Sony Ericsson
Koss
Beyerdynamic
Anker|Soundcore
Amphion|Amphion Loudspeakers
"""
# kuuloke-, mikrofoni-, puhelin- ym. yritykset, jotka eivät ole soitinmerkkejä
POIS_SOITIN = ("Apple;Realme;Logitech;Radio Corporation of America;Razer;Kenwood Corporation;Redmi;Nothing Technology Ltd.;"
               "Bose Corporation;Fairphone;Kielisoitinrakentaja;Soitinrakentaja;Anker;Technics;Shure;Røde Microphones;"
               "Koss Corporation;Axis Communications;Mediaset España;Radio Televisión Madrid;Genelec;Verisure;Cerwin-Vega;"
               "Skullcandy;Edifier;pianonrakentaja;Kano Computing;Sonab;Oppo Digital;Hercules Computer Technology;KEF;Klipsch Audio Technologies;Ultrasone;Elac;"
               "Teufel Audio;Turtle Beach;Brionvega;Oktava;Electrocompaniet;FiiO;Focal-JMLab;Guitar Center;Musikhaus Thomann;"
               "Blue Microphones;Avid Audio;Lokomo;bell founder")
POIS_MERKIT = ""


# ------------------------------------------------------------ elokuvat ja pelit
def elokuvalisaa(lista, ids, t=()):
    D = tiedot(ids, True)
    for q in sorted(D, key=lambda q: -D[q]["s"]):
        d = D[q]
        r = lista.wd(D, q, t)
    return D


def elokuvat():
    musikaali = idt("?x wdt:P136 ?g . ?g wdt:P279* wd:Q842256 . ?x wdt:P31/wdt:P279* wd:Q11424 . ?x wikibase:sitelinks ?n FILTER(?n>=2)")
    henk = idt("?x wdt:P921 ?s . ?s wdt:P106 ?o . ?o wdt:P279* wd:Q639669 . ?x wdt:P31/wdt:P279* wd:Q11424 .")
    yht = idt("?x wdt:P921 ?s . ?s wdt:P31 ?o . ?o wdt:P279* wd:Q2088357 . ?x wdt:P31/wdt:P279* wd:Q11424 .")
    rock = idt("VALUES ?g {wd:Q430525 wd:Q1800833} { ?x wdt:P136 ?g } UNION { ?x wdt:P31 ?g } ?x wikibase:sitelinks ?n FILTER(?n>=2)")
    tanssi = idt("?x wdt:P136 wd:Q3072043 . ?x wikibase:sitelinks ?n FILTER(?n>=1)")

    mk = L["arki-musikaalielokuvat"] = Lista()
    elokuvalisaa(mk, musikaali)
    art = L["arki-artistielokuvat"] = Lista()
    elokuvalisaa(art, henk + yht + rock)
    mus = L["arki-musiikkielokuvat"] = Lista()
    for l in (mk, art):
        for r in l.r:
            mus.lisaa(r["n"], r["a"], r["s"])
    tan = L["arki-tanssielokuvat"] = Lista()
    elokuvalisaa(tan, tanssi)
    for l in (mk, art, mus):
        l.pois("Pianisti;Oppitunti;Pain & Gain;Blondi;Iivana Julma;Casanova;M. Butterfly;Jeanne du Barry;Grace of Monaco;"
               "Kuningattaren sisar;Luther;Pelé: Birth of a Legend")
    for l, k in ((mk, KARKI_MUSIKAALI), (art, KARKI_ARTISTI), (mus, KARKI_MUSIIKKI), (tan, KARKI_TANSSI)):
        l.karki(k)
    kysymys("arki-musiikkielokuva", "Nimeä musiikkielokuva tai musiikista kertova elokuva", "arki-musiikkielokuvat", True)
    kysymys("arki-musikaalielokuva", "Nimeä musikaalielokuva", "arki-musikaalielokuvat", True)
    kysymys("arki-artistielokuva", "Nimeä artistista tai yhtyeestä kertova elokuva", "arki-artistielokuvat", True)
    kysymys("arki-tanssielokuva", "Nimeä tanssielokuva", "arki-tanssielokuvat", True)


KARKI_MUSIKAALI = """
Grease
Mamma Mia!|Mamma Mia
The Sound of Music|Sound of Music
La La Land
The Greatest Showman
Frozen – huurteinen seikkailu|Frozen
Mary Poppins|Maija Poppanen
High School Musical
Les Misérables|Kurjat
Dirty Dancing
West Side Story
Hair
Leijonakuningas|The Lion King
Moulin Rouge!|Moulin Rouge
Chicago
Oopperan kummitus|The Phantom of the Opera
Cats
My Fair Lady
Laulavat sadepisarat|Singin' in the Rain
The Rocky Horror Picture Show|Rocky Horror
Annie
Wicked
"""
KARKI_ARTISTI = """
Bohemian Rhapsody
Elvis
Rocketman
Walk the Line
Amadeus
Ray
A Complete Unknown
Back to Black
Bob Marley: One Love
This Is It|Michael Jackson's This Is It
Michael
Straight Outta Compton
La Bamba
8 Mile
The Doors
Amy
Respect
The Dirt
Better Man
Whitney Houston: I Wanna Dance with Somebody|I Wanna Dance with Somebody
"""
KARKI_MUSIIKKI = """
Bohemian Rhapsody
Mamma Mia!|Mamma Mia
Grease
Tähti on syntynyt|A Star Is Born
La La Land
Elvis
Rocketman
The Greatest Showman
Dirty Dancing
The Sound of Music|Sound of Music
School of Rock
Sister Act|Nunnia ja konnia
Walk the Line
Whiplash
The Blues Brothers|Blues Brothers
High School Musical
Amadeus
Pitch Perfect
Hetki lyö|Music and Lyrics
"""
KARKI_TANSSI = """
Dirty Dancing
Step Up
Footloose
Flashdance
Saturday Night Fever|Lauantai-illan huumaa
Black Swan
Grease
Billy Elliot
Save the Last Dance
Shall We Dance?|Shall We Dance
StreetDance 3D|StreetDance
Magic Mike
"""


def pelit():
    ids = idt("?x wdt:P136 ?g . ?g wdt:P279* wd:Q584105 .")
    p = L["arki-musiikkipelit"] = Lista()
    wd_lista(p, ids)
    p.karki("""
SingStar
Guitar Hero
Just Dance
Rock Band
Beat Saber
Dance Dance Revolution|Dancing Stage
Guitar Hero World Tour
Lips
Dance Central
Fortnite Festival
""")
    kysymys("arki-musiikkipeli", "Nimeä musiikkipeli (videopeli)", "arki-musiikkipelit", True)


# ------------------------------------------------------------ tv, radio, sovellukset
def tv():
    ids = idt("""VALUES ?g {wd:Q6942441 wd:Q11664270 wd:Q60723717}
 { ?x wdt:P136 ?g } UNION { ?x wdt:P31 ?g }
 ?x wikibase:sitelinks ?n FILTER(?n>=2)""")
    fi = idt("""VALUES ?g {wd:Q6942441 wd:Q11664270 wd:Q60723717 wd:Q1484397}
 { ?x wdt:P136 ?g } UNION { ?x wdt:P31 ?g } ?x wdt:P495 wd:Q33 .""")
    o = L["arki-tvohjelmat"] = Lista()
    D = tiedot(ids + fi)
    for q in sorted(D, key=lambda q: -D[q]["s"]):
        o.wd(D, q)
    o.karki(KARKI_TV)
    o.pois(TV_POIS + ";MTV (televisiokanava);MTV")
    for r in list(o.r):
        if re.match(r"Eurovision laulukilpailu \d{4}", r["n"]):
            o.r.remove(r)
    kysymys("arki-musiikkiohjelma", "Nimeä television musiikkiohjelma tai laulukilpailu", "arki-tvohjelmat", True)


KARKI_TV = """
Idols|Idols Suomi|Pop Idol
Vain elämää
The Voice of Finland|The Voice|Voice of Finland|The Voice Kids
Euroviisut|Eurovision laulukilpailu|Eurovision Song Contest|Eurovisio
UMK|Uuden Musiikin Kilpailu
Tähdet, tähdet|Tähdet tähdet
Masked Singer Suomi|Masked Singer|The Masked Singer
X Factor|The X Factor
Laulu rakkaudelle
SuomiLOVE|Suomi Love
Kuorosota
Levyraati
Tartu mikkiin
Bumtsibum
Syksyn sävel
Tangomarkkinat
Elämä lapselle
Toivotaan toivotaan
Kymppitonni
Popstars
American Idol
MTV Unplugged
Top of the Pops
Jyrki
Hittimittari
Lista|Lista Top 40
Tenavatähti
Melodifestivalen
Stjärnornas stjärna
Britain's Got Talent
Talent Suomi|Talent
Laulava sydän
Kaunis päivä
All Together Now
Got to Dance
"""
# Kärjessä olleet, jotka eivät ole musiikkiohjelmia
TV_POIS = "Kymppitonni;Kaunis päivä;Got to Dance"


def radio():
    fi = idt("?x wdt:P31/wdt:P279* wd:Q14350 . ?x wdt:P17 wd:Q33 .")
    o = L["arki-radiot"] = Lista()
    wd_lista(o, fi)
    teksti = wiki("List_of_radio_stations_in_Finland").split("== Foreign stations")[0]
    teksti = re.sub(r"==== (?:Yle Radio Suomi|Yle Vega) ====.*?(?=\n===)", "", teksti, flags=re.S)
    for nimi, linkki in linkit(teksti):
        if nimi.startswith(("Sveriges Radio", "Bauer", "Sanoma", "Mix Megapol", "Rock Klassiker", "Regional")):
            continue
        o.lisaa(nimi, [], 2)
    o.karki(KARKI_RADIO)
    o.pois("Yleisradio;Yle;Radio Groups;Sanoma;Bauer Media;Nelonen Media")
    kysymys("arki-radiokanava", "Nimeä suomalainen radiokanava", "arki-radiot", True)


KARKI_RADIO = """
Radio Suomipop|Suomipop
YleX|Yle X|Ylex
Radio Nova|Nova
NRJ|Energy|NRJ Finland
Radio Rock
Yle Radio Suomi|Radio Suomi|Ylen Radio Suomi
Yle Radio 1|Radio 1|Ylen ykkönen|Yle 1
Iskelmä|Radio Iskelmä
Radio City|City
Radio Aalto|Aalto
SuomiRock|Radio SuomiRock
Loop|Radio Loop|Loop FM
HitMix|Hitmix
Groove FM
Radio Nostalgia|Nostalgia
Basso|Bassoradio
Kiss FM|Kiss
Radio Helsinki
Radio Dei|Dei
Järviradio
Radio Classic|Classic|Classic Radio
Aito Iskelmä
Kasari|Radio Kasari
Yle Vega|Vega|Radio Vega
Yle X3M|X3M|Radio X3M
Yle Puhe|Puhe
Radio 957
Auran Aallot
Radio Pooki
Radio Mafia|Radiomafia
Radio Ysäri|Ysäri
"""


def sovellukset():
    ids = idt("?x wdt:P31/wdt:P279* wd:Q15590336 .")
    o = L["arki-sovellukset"] = Lista()
    wd_lista(o, ids)
    t = wiki("Comparison_of_music_streaming_services")
    a = t.find("{|")
    for rivi in re.split(r"\n\|-[^\n]*", t[a:t.find("\n|}", a)]):
        m = re.match(r"\s*\n[|!][^\[\n]{0,40}\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", rivi)
        if m:
            o.lisaa(m.group(2) or m.group(1), [m.group(1)], 3)
    o.karki(KARKI_SOV)
    for r in o.r:
        lyhyt = re.sub(r"\s*\([^)]*\)$", "", r["n"])
        if lyhyt != r["n"]:
            r["n"] = lyhyt
    kysymys("arki-musiikkisovellus", "Nimeä musiikkisovellus tai suoratoistopalvelu", "arki-sovellukset", True)


KARKI_SOV = """
Spotify
YouTube Music|Youtube Musiikki|YouTube|Youtube
Apple Music
SoundCloud
Shazam
Tidal
Deezer
Amazon Music|Amazon Prime Music|Prime Music
iTunes|Apple iTunes|iTunes Store
Napster
Audiomack
Bandcamp
Pandora
Google Play Music
Supla
Yle Areena|Areena
Qobuz
TikTok
Musixmatch
SoundHound
Winamp
Yousician
Smule
GarageBand
"""


# ------------------------------------------------------------ Disney-laulut
# Wikipedian soundtrack- ja elokuvasivujen kappaleluettelot (haettu valimuisti/arki/disney/).
DISNEY_SAVELTAJAT = ("Christophe Beck", "Giacchino", "James Newton Howard", "Silvestri", "Broughton", "Joseph Trapanese",
                     "Frode Fjellheim", "Dave Metzger", "Henry Jackman", "Mark Mothersbaugh", "Geoff Zanelli")


def puhdas(x):
    x = re.sub(r"<ref[^>]*/>|<ref.*?</ref>|<!--.*?-->", "", x, flags=re.S)
    x = re.sub(r"\{\{(?:efn|refn|sfn)[^{}]*\}\}|\{\{[^{}]*\}\}", "", x)
    x = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", x)
    return re.sub(r"<[^>]+>", " ", x).replace("'''", "").replace("''", "").strip(' "”“\n')


def disney():
    o = L["arki-disneylaulut"] = Lista()
    for p in sorted((TYO / "disney").glob("*.txt")):
        t = re.sub(r"<ref[^>]*/>|<ref.*?</ref>|<!--.*?-->", "", p.read_text(), flags=re.S)
        for osa in re.split(r"(?i)\{\{\s*track ?list(?:ing)?\b", t)[1:]:
            syv, n = 2, 0
            while n < len(osa) and syv > 0:
                syv += {"{{": 2, "}}": -2}.get(osa[n:n + 2], 0)
                n += 2 if osa[n:n + 2] in ("{{", "}}") else 1
            b = osa[:n]
            f = {}
            for m in re.finditer(r"\|\s*([a-z_]+?)(\d*)\s*=[ \t]*(.*?)(?=\n\s*\||\|\s*[a-z_]+\d*\s*=|\}\}\s*$|\Z)", b, flags=re.S):
                f[(m.group(1), m.group(2))] = m.group(3)
            if re.search(r"(?i)score|karaoke|instrumental|demo|international|version|outtake|commentary|remix", f.get(("headline", ""), "")):
                continue
            for (k, i), v in f.items():
                if k != "title" or not i:
                    continue
                nimi, extra, note = puhdas(v), puhdas(f.get(("extra", i), "")), puhdas(f.get(("note", i), ""))
                if not extra or re.search(r"(?i)score|instrumental|karaoke|demo", note + " " + nimi):
                    continue
                if any(s in extra for s in DISNEY_SAVELTAJAT) and "&" not in extra and "," not in extra:
                    continue
                nimi = re.split(r'["”]?\s*\((?:[Ff]rom|[Rr]eprise|[Ee]nd |[Ss]ingle|[Pp]op |[Ss]oundtrack|[Ff]ilm |[Oo]utro|[Ff]inale)', nimi)[0].strip(' "')
                nimi = re.sub(r"\s*\(Aladdin's Theme\)", "", nimi)
                if re.search(r"Inspirado|Interpretada|Recuérdame \(|\(Dúo\)", nimi):
                    continue
                if not nimi or re.search(r"(?i)\b(reprise|main title|overture|score|medley|suite|fanfare|prologue|end title|dialogue)\b", nimi):
                    continue
                al = []
                m = re.match(r"^(.*?)\s*\((.*)\)$", nimi)
                if m and m.group(1): al = [m.group(1)]
                o.lisaa(nimi, al, 3 if "[[" in v else 1)
    o.pois("I Wan'na Be like You")
    o.karki(KARKI_DISNEY)
    kysymys("arki-disneylaulu", "Nimeä Disney- tai Pixar-elokuvan laulu", "arki-disneylaulut", True)


# Suomenkieliset nimet aliaksina vain, kun nimi on varma.
KARKI_DISNEY = """
Let It Go|Taakse jää
Hakuna Matata
Under the Sea|Alla meren
A Whole New World
Circle of Life
Can You Feel the Love Tonight
The Bare Necessities
Beauty and the Beast|Kaunotar ja hirviö
How Far I'll Go
We Don't Talk About Bruno
You've Got a Friend in Me
Do You Want to Build a Snowman?
Ev'rybody Wants to Be a Cat|Everybody Wants to Be a Cat|Kaikki haluaa olla kissoja|Kaikki maailman kissat
Part of Your World
I Just Can't Wait to Be King
When You Wish Upon a Star
Supercalifragilisticexpialidocious
A Spoonful of Sugar
Heigh-Ho|Hei ho
I Wanna Be Like You|I Wan'na Be Like You
Kiss the Girl
Friend Like Me
You're Welcome
Colors of the Wind
Reflection
Into the Unknown
Remember Me
Be Our Guest
Whistle While You Work
Someday My Prince Will Come
I See the Light
"""


if __name__ == "__main__":
    for f in (radio, merkit, elokuvat, tv, pelit, sovellukset, disney):
        f()
        tallenna()
        print(f.__name__, {k: len(v.r) for k, v in L.items()}, flush=True)

