"""Harvinaisimman keruu: yhtyeet ja niiden jäsenet.

    python3 scripts/harvinainen/kerays/yhtyeet.py

Tulos: scripts/harvinainen/data/kerays/yhtyeet.json (ks. KERAYS.md).
Lähteet: kerays/suomi.json, maat.json, ihmiset.json (suosio), Wikidata SPARQL
(jäsenet P527/P463, sukupuoli, soitin, ammatti, sisarukset, perustamis- ja
lopetusvuodet, tyylit) ja MusicBrainz (jäsenyydet, soittimet, lopettaminen).
Ilmeisimmät jäsenet ja nimien kielet on täydennetty käsin.
"""
import json, os, re, sys, time, hashlib, unicodedata, urllib.request
from collections import defaultdict
from pathlib import Path

HAK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HAK))
import wd  # noqa: E402
D = HAK / "data"
ULOS = D / "kerays" / "yhtyeet.json"
J = lambda p: json.load(open(D / p))


def q(k):
    uusi = [f for f in os.listdir(wd.VM)].__len__()
    r = wd.sparql(k)
    if len(os.listdir(wd.VM)) != uusi:
        time.sleep(1.0)
    return r


def Q(u):
    return u.rsplit("/", 1)[1] if "/" in u else u


def v(l):
    return " ".join("wd:" + i for i in l)


def norm(s):
    s = s.lower().replace("’", "'").replace("&", " ja ")
    s = "".join(c if c in "åäö" else unicodedata.normalize("NFKD", c)[0] for c in s)
    s = re.sub(r"^the\s+", "", s)
    return re.sub(r"[^a-z0-9åäö]", "", s) or s


# ------------------------------------------------------------- Wikidata
fi = [x for x in J("wd-suomalaiset.json") if x["t"] == "yhtye"]
ul = [x for x in J("wd-ulkomaiset.json") if x["t"] == "yhtye" and x["s"] >= 6]
bands = [x["q"] for x in fi + ul]
mem = set()
for i in range(0, len(bands), 250):
    for r in q("SELECT ?b ?m WHERE { VALUES ?b {%s} {?b wdt:P527 ?m} UNION {?m wdt:P463 ?b} ?m wdt:P31 wd:Q5 }" % v(bands[i:i + 250])):
        mem.add((Q(r["b"]), Q(r["m"])))
binfo = {}
for i in range(0, len(bands), 300):
    for r in q("SELECT ?b ?p ?v WHERE { VALUES ?b {%s} VALUES ?p {wdt:P571 wdt:P2031 wdt:P576 wdt:P2032 wdt:P31 wdt:P434 wdt:P136} ?b ?p ?v }" % v(bands[i:i + 300])):
        binfo.setdefault(Q(r["b"]), {}).setdefault(Q(r["p"]), []).append(r["v"].rsplit("/", 1)[1] if "/entity/" in r["v"] else r["v"])
people = sorted({m for _, m in mem})
P = {}
for i in range(0, len(people), 300):
    for r in q("SELECT ?b ?p ?v WHERE { VALUES ?b {%s} { VALUES ?p {wdt:P21 wdt:P1303 wdt:P3373 wdt:P27} ?b ?p ?v } UNION { ?b p:P106/ps:P106 ?v BIND(wdt:P106 AS ?p) } }" % v(people[i:i + 300])):
        P.setdefault(Q(r["b"]), {}).setdefault(Q(r["p"]), []).append(Q(r["v"]) if "/" in r["v"] else r["v"])
L = {}
for i in range(0, len(people), 250):
    for r in q('SELECT ?b ?fi ?en ?mul ?s (GROUP_CONCAT(?a;separator="|") AS ?al) WHERE { VALUES ?b {%s} ?b wikibase:sitelinks ?s. OPTIONAL{?b rdfs:label ?fi FILTER(lang(?fi)="fi")} OPTIONAL{?b rdfs:label ?en FILTER(lang(?en)="en")} OPTIONAL{?b rdfs:label ?mul FILTER(lang(?mul)="mul")} OPTIONAL{?b skos:altLabel ?a FILTER(lang(?a)="fi"||lang(?a)="en")} } GROUP BY ?b ?fi ?en ?mul ?s' % v(people[i:i + 250])):
        n = r.get("fi") or r.get("en") or r.get("mul")
        if n and re.search(r"[A-Za-zÅÄÖåäö]", n):
            L[Q(r["b"])] = {"n": n, "en": r.get("en"), "s": int(r["s"]), "a": [a for a in r.get("al", "").split("|") if a]}
genret = sorted({g for x in fi for g in binfo.get(x["q"], {}).get("P136", [])})
G = {Q(r["b"]): r["l"].lower() for r in q('SELECT ?b ?l WHERE { VALUES ?b {%s} ?b rdfs:label ?l FILTER(lang(?l)="en") }' % v(genret))}


# ------------------------------------------------------------- MusicBrainz (vain välimuistista)
def mb(mbid):
    u = "https://musicbrainz.org/ws/2/artist/%s?inc=artist-rels&fmt=json" % mbid
    p = os.path.join(wd.VM, hashlib.sha1(u.encode()).hexdigest() + ".json")
    return json.load(open(p)) if os.path.exists(p) else None


MB = {}
for x in fi + ul:
    for m in binfo.get(x["q"], {}).get("P434", [])[:1]:
        d = mb(m)
        if d:
            MB[x["q"]] = d

# ------------------------------------------------------------- yhtyeet
suomi = [x for x in J("kerays/suomi.json")["listat"]["suomi-artistit"] if "yhtye" in x["t"] and "kuoro" not in x["t"]]
maat = [x for x in J("kerays/maat.json")["listat"]["maat-artistit"] if "yhtye" in x["t"] and "ulk" in x["t"] and "Q33" not in x["t"] and "klassinen" not in x["t"]]
suomi_nimet = {norm(x["n"]) for x in suomi}
maat = [x for x in maat if norm(x["n"]) not in suomi_nimet]
B = []  # {n,a,s,t:set,q}
qn = defaultdict(list)
for x in fi:
    qn[("fi", norm(x["n"]))].append(x)
for x in ul:
    qn[("ulk", norm(x["n"]))].append(x)
for maa, lahde in (("fi", suomi), ("ulk", maat)):
    for x in lahde:
        osumat = sorted(qn.get((maa, norm(x["n"])), []), key=lambda y: -y["s"])
        t = {"suomi" if maa == "fi" else "ulk"}
        t |= {c for c in x["t"] if c == "duo" or c.startswith("per-")}
        for c in x["t"]:
            if c.startswith("v-"):
                t.add("per-" + c[2:])
        B.append({"n": x["n"], "a": list(x.get("a", [])), "s": float(x["s"]), "t": t, "q": osumat[0]["q"] if osumat else None, "maa": maa})
BN = {}
for b in B:
    BN.setdefault((b["maa"], norm(b["n"])), b)
BQ = {b["q"]: b for b in B if b["q"]}


def hae_b(nimi, maa):
    return BN.get((maa, norm(nimi)))


def lisaa_b(nimi, maa, s=5):
    b = hae_b(nimi, maa)
    if not b:
        b = {"n": nimi, "a": [], "s": s, "t": {"suomi" if maa == "fi" else "ulk"}, "q": None, "maa": maa}
        B.append(b)
        BN[(maa, norm(nimi))] = b
    return b


for b in B:
    i = binfo.get(b["q"], {})
    for a in i.get("P571", []) + i.get("P2031", []):
        if a[:4].isdigit() and not any(c.startswith("per-") for c in b["t"]):
            b["t"].add("per-%s0" % a[:3])
    d = MB.get(b["q"])
    if d:
        ls = d.get("life-span") or {}
        if ls.get("ended"):
            b["t"].add("lopettanut")
        if ls.get("begin") and not any(c.startswith("per-") for c in b["t"]):
            b["t"].add("per-%s0" % ls["begin"][:3])
    if "P576" in i or "P2032" in i:
        b["t"].add("lopettanut")
    if "Q9212979" in i.get("P31", []):
        b["t"].add("duo")
    if "Q281643" in i.get("P31", []):
        b["t"].add("trio")
    gl = " ".join(G.get(g, "") for g in i.get("P136", []))
    if re.search(r"rock|metal|punk|grunge", gl):
        b["t"].add("rock")

# ------------------------------------------------------------- jäsenet
H = {}  # norm(nimi) -> {n,a,t,s}


YHDISTA = {"Marco Hietala": "Marko Hietala", "Lemmy": "Lemmy Kilmister", "Elli Haloo": "Elli", "Jonna Geagea": "Jonna Kosonen"}


def henkilo(n, a=(), s=0.0):
    n = YHDISTA.get(n, n)
    k = norm(n)
    h = H.get(k)
    if not h:
        h = H[k] = {"n": n, "a": [], "t": set(), "s": 0.0, "sl": 0, "bs": 0.0}
    h["a"] += [x for x in a if x != h["n"]]
    return h


def liita(h, b, roolit):
    h["t"] |= roolit
    h["t"].add("suomi-y" if b["maa"] == "fi" else "ulk-y")
    h["bs"] = max(h["bs"], b["s"])
    if "nainen" in h["t"] and "laulaja" in h["t"]:
        b["t"].add("naislaulu")


qh = {}
jasenet = defaultdict(set)
for bq, m in sorted(mem):
    b, l, p = BQ.get(bq), L.get(m), P.get(m, {})
    if not b or not l or re.match(r"Q\d+$", l["n"]):
        continue
    h = henkilo(l["n"], [a for a in l["a"] if len(a) < 40] + ([l["en"]] if l.get("en") else []))
    h["sl"] = max(h["sl"], l["s"])
    r = set()
    amm, soitin = set(p.get("P106", [])), set(p.get("P1303", []))
    if "Q6581072" in p.get("P21", []) or "Q1052281" in p.get("P21", []):
        r.add("nainen")
    if "Q6581097" in p.get("P21", []):
        r.add("mies")
    if "Q177220" in amm or "Q17172850" in soitin:
        r.add("laulaja")
    if "Q855091" in amm or soitin & {"Q6607", "Q159885", "Q8338"}:
        r.add("kitara")
    if "Q386854" in amm or "Q128309" in soitin:
        r.add("rumpu")
    liita(h, b, r)
    qh[m] = h
    jasenet[bq].add(m)

sukup = {k: h["t"] & {"mies", "nainen"} for k, h in H.items()}
for bq, d in MB.items():
    b = BQ.get(bq)
    if not b:
        continue
    for r in d.get("relations", []):
        if r.get("type") != "member of band" or r.get("direction") != "backward":
            continue
        a = r.get("artist") or {}
        if a.get("type") not in (None, "Person"):
            continue
        nimi = a.get("name", "")
        if not re.search(r"[A-Za-zÅÄÖåäö]", nimi):
            continue
        at = " ".join(r.get("attributes", []))
        roolit = set()
        if re.search(r"lead vocals|\bvocals\b(?!.*background)", at) or ("vocals" in at and "background" not in at):
            roolit.add("laulaja")
        if "guitar" in at and "bass guitar" not in at:
            roolit.add("kitara")
        if "drums" in at:
            roolit.add("rumpu")
        liita(henkilo(nimi), b, roolit)

# sisarukset: kaksi saman yhtyeen jäsentä on merkitty sisaruksiksi
for bq, ms in jasenet.items():
    if any(set(P.get(m, {}).get("P3373", [])) & ms for m in ms):
        BQ[bq]["t"].add("sisarukset")

# ------------------------------------------------------------- käsin
# yhtye: laulajat (ilmeisyysjärjestyksessä). n = nainen
KASIN_FI = """Lordi:Mr. Lordi|Apulanta:Toni Wirtanen|HIM:Ville Valo|The Rasmus:Lauri Ylönen|Nightwish:Tarja Turunen n;Floor Jansen n;Anette Olzon n;Marco Hietala|Eppu Normaali:Martti Syrjä|Popeda:Pate Mustajärvi|Yö:Olli Lindholm|Haloo Helsinki!:Elli n|PMMP:Paula Vesala n;Mira Luoti n|Dingo:Neumann|Children of Bodom:Alexi Laiho|JVG:Jare Brand;VilleGalle|Sunrise Avenue:Samu Haber|Leevi and the Leavings:Gösta Sundqvist|Hanoi Rocks:Michael Monroe|Hassisen kone:Ismo Alanko|Sielun Veljet:Ismo Alanko|Neljä Ruusua:Ilkka Alanko|Happoradio:Aki Tykki|Kotiteollisuus:Jouni Hynynen|Poets of the Fall:Marko Saaresto|Sonata Arctica:Tony Kakko|Stratovarius:Timo Kotipelto|Korpiklaani:Jonne Järvelä|Kuumaa:Johannes Brotherus|Blind Channel:Joel Hokka;Niko Moilanen|Teräsbetoni:Jarkko Ahola|Klamydia:Vesa Jokinen|Zen Café:Samuli Putro|Ultra Bra:Vuokko Hovatta n;Terhi Kokkonen n;Anni Sinnemäki n|Egotrippi:Mikki Kausteinen|Miljoonasade:Heikki Salo|Kolmas Nainen:Pauli Hanhiniemi|Don Huonot:Kalle Ahola|Juice Leskinen Slam:Juice Leskinen|Hurriganes:Remu Aaltonen|Tehosekoitin:Otto Grundström|Negative:Jonne Aaron|Lovex:Theon|Uniklubi:Jussi Selo|Mokoma:Marko Annala|Stam1na:Antti Hyyrynen|Viikate:Kaarle Viikate|Sentenced:Ville Laihiala|The 69 Eyes:Jyrki 69|Amorphis:Tomi Joutsen|Insomnium:Niilo Sevänen|Ensiferum:Petri Lindroos|Indica:Jonsu n|Tiktak:Petra Gargano n|Nylon Beat:Erin n;Jonna Kosonen n|Scandinavian Music Group:Terhi Kokkonen n|Maustetytöt:Anna Karjalainen n;Kaisa Karjalainen n|Kemopetrol:Laura Närhi n|Aikakone:Sani n|Movetron:Päivi Lepistö n|Gimmel:Jenni Vartiainen n;Susanna Korvala n;Ushma Karnani n|Kwan:Mari n|Battle Beast:Noora Louhimo n|Turmion Kätilöt:MC Raaka Pee|Pariisin Kevät:Arto Tuunela|Disco Ensemble:Miikka Koivisto|Waltari:Kärtsy Hatakka|CMX:A. W. Yrjänä|Absoluuttinen Nollapiste:Tommi Liimatta|Eläkeläiset:Onni Waris|Pertti Kurikan Nimipäivät:Kari Aalto|Vesterinen Yhtyeineen:Jussi Vesterinen|Sir Elwoodin hiljaiset värit:Mikko Hakala|Pelle Miljoona Oy:Pelle Miljoona|Ruoska:Patrik Mennander|Beast in Black:Yannis Papadopoulos|Softengine:Topi Latukka|Von Hertzen Brothers:Mikko von Hertzen|Boycott:Tommi Läntinen|Tarharyhmä:Maija Vilkkumaa n|Steel City:Kaija Koo n|Elokuu:Anssi Kela"""
del_fi = {"Elokuu"}
KASIN_UL = """Queen:Freddie Mercury|The Beatles:John Lennon;Paul McCartney|The Rolling Stones:Mick Jagger|Metallica:James Hetfield|Nirvana:Kurt Cobain|AC/DC:Brian Johnson;Bon Scott|U2:Bono|Coldplay:Chris Martin|Bon Jovi:Jon Bon Jovi|Guns N’ Roses:Axl Rose|Aerosmith:Steven Tyler|Iron Maiden:Bruce Dickinson|Black Sabbath:Ozzy Osbourne|The Doors:Jim Morrison|ABBA:Agnetha Fältskog n;Anni-Frid Lyngstad n|Led Zeppelin:Robert Plant|a-ha:Morten Harket|Europe:Joey Tempest|Roxette:Marie Fredriksson n;Per Gessle|Rammstein:Till Lindemann|Scorpions:Klaus Meine|Kiss:Paul Stanley;Gene Simmons|The Police:Sting|Linkin Park:Chester Bennington;Mike Shinoda|Red Hot Chili Peppers:Anthony Kiedis|Green Day:Billie Joe Armstrong|Deep Purple:Ian Gillan|Motörhead:Lemmy|The Who:Roger Daltrey|Radiohead:Thom Yorke|Pink Floyd:David Gilmour;Roger Waters|Dire Straits:Mark Knopfler|Genesis:Phil Collins|Foo Fighters:Dave Grohl|Muse:Matthew Bellamy|Oasis:Liam Gallagher;Noel Gallagher|Maroon 5:Adam Levine|Pearl Jam:Eddie Vedder|Depeche Mode:Dave Gahan|The Cure:Robert Smith|Judas Priest:Rob Halford|Slipknot:Corey Taylor|Korn:Jonathan Davis|System of a Down:Serj Tankian|Evanescence:Amy Lee n|Paramore:Hayley Williams n|No Doubt:Gwen Stefani n|The Cranberries:Dolores O’Riordan n|Blondie:Debbie Harry n|Fleetwood Mac:Stevie Nicks n;Christine McVie n|Black Eyed Peas:Fergie n;will.i.am|Måneskin:Damiano David|Backstreet Boys:Nick Carter|One Direction:Harry Styles;Zayn Malik;Niall Horan|Spice Girls:Geri Halliwell n;Victoria Beckham n;Mel B n;Mel C n;Emma Bunton n|Destiny’s Child:Beyoncé n;Kelly Rowland n|Eurythmics:Annie Lennox n|The Pretenders:Chrissie Hynde n|Heart:Ann Wilson n|Garbage:Shirley Manson n|Ace of Base:Jenny Berggren n;Linn Berggren n|The Cardigans:Nina Persson n|Aqua:Lene Nystrøm n;René Dif|Within Temptation:Sharon den Adel n|Lacuna Coil:Cristina Scabbia n|Arch Enemy:Angela Gossow n;Alissa White-Gluz n|No Angels:|Thompson Twins:|Megadeth:Dave Mustaine|Slayer:Tom Araya|Eagles:Don Henley|Bee Gees:Barry Gibb;Robin Gibb|The Beach Boys:Brian Wilson|Duran Duran:Simon Le Bon|Modern Talking:Thomas Anders|Sex Pistols:Johnny Rotten|The Clash:Joe Strummer|R.E.M.:Michael Stipe|The Killers:Brandon Flowers|Arctic Monkeys:Alex Turner|Imagine Dragons:Dan Reynolds|Whitesnake:David Coverdale|Rainbow:Ronnie James Dio|Van Halen:David Lee Roth;Sammy Hagar|Simple Minds:Jim Kerr|The Smiths:Morrissey|INXS:Michael Hutchence|Toto:|Journey:Steve Perry|Foreigner:Lou Gramm|Queens of the Stone Age:Josh Homme|Sabaton:Joakim Brodén|The Offspring:Dexter Holland|Placebo:Brian Molko|Blur:Damon Albarn|Pulp:Jarvis Cocker|Alphaville:Marian Gold|Boney M.:Liz Mitchell n;Marcia Barrett n|Smokie:Chris Norman|Sweet:Brian Connolly|Slade:Noddy Holder|Status Quo:Francis Rossi|T. Rex:Marc Bolan|Manowar:Eric Adams|Helloween:Michael Kiske|Kent:Joakim Berg|Gyllene Tider:Per Gessle|The Ark:Ola Salo|Ghost:Tobias Forge"""
METAL = "Lordi Nightwish HIM Stratovarius Apocalyptica Metallica Sentenced Amorphis Sonata_Arctica Children_of_Bodom Ensiferum Korpiklaani Teräsbetoni Insomnium Battle_Beast Mokoma Stam1na Turmion_Kätilöt Beast_in_Black Iron_Maiden Black_Sabbath Judas_Priest Motörhead Rammstein Slipknot Megadeth Slayer Manowar Helloween Sabaton Arch_Enemy Within_Temptation Lacuna_Coil Ghost Kotiteollisuus Viikate Ruoska Pantera Anthrax Sepultura Opeth In_Flames Dimmu_Borgir Kreator Testament Accept W.A.S.P. Dio Rainbow Ghost Korn System_of_a_Down Gojira Lamb_of_God Trivium Disturbed Avenged_Sevenfold Hammerfall Blind_Guardian Gamma_Ray Saxon Venom Mayhem Emperor Behemoth Cradle_of_Filth Epica Delain Evanescence Powerwolf Alestorm Arch_Enemy At_the_Gates Amon_Amarth Soilwork Meshuggah Type_O_Negative Marilyn_Manson Rob_Zombie Bullet_for_My_Valentine Five_Finger_Death_Punch Volbeat Twisted_Sister Def_Leppard_x"
METAL = {norm(x.replace("_", " ")) for x in METAL.split()} - {norm("Def Leppard x")}
ALIAS = {"Neumann": ["Pertti Neumann"], "Elli": ["Elli Haloo", "Elisa Tiilikainen"], "Jare Brand": ["Jare"], "Jonna Kosonen": ["Jonna Geagea", "Jonna"], "VilleGalle": ["Ville Galle", "Ville-Petteri Galle"], "Paula Vesala": ["Vesala"], "Jonsu": ["Johanna Salomaa"], "Erin": ["Erin Koivisto"], "Lemmy Kilmister": ["Lemmy"], "Marko Hietala": ["Marco Hietala"], "Bono": ["Bono Vox"], "Mr. Lordi": ["Tomi Putaansuu", "Mr Lordi"], "Remu Aaltonen": ["Remu"], "Pate Mustajärvi": ["Pate"], "Fergie": ["Stacy Ferguson"], "Sting": ["Gordon Sumner"], "Alexi Laiho": ["Laiho"], "A. W. Yrjänä": ["Yrjänä"], "Michael Monroe": ["Monroe"], "Mel C": ["Melanie C"], "Mel B": ["Melanie B"]}
KARKI = {"fi": [], "ulk": []}
for maa, teksti in (("fi", KASIN_FI), ("ulk", KASIN_UL)):
    for osa in teksti.split("|"):
        yn, lista = osa.split(":", 1)
        if maa == "fi" and yn in del_fi:
            continue
        b = lisaa_b(yn, maa)
        for x in filter(None, lista.split(";")):
            nainen = x.endswith(" n")
            n = x[:-2] if nainen else x
            h = henkilo(n, ALIAS.get(n, []))
            if nainen:
                h["t"].discard("mies")
            r = {"laulaja", "nainen" if nainen else "mies"}
            liita(h, b, r)
            if norm(yn) in METAL:
                h["t"].add("hevi")
            if nainen:
                b["t"].add("naislaulu")
            KARKI[maa].append(norm(n))
# kitaraa soittavat ilmeiset laulajat
for n in "Toni Wirtanen;James Hetfield;Kurt Cobain;John Lennon;Paul McCartney;Alexi Laiho;Billie Joe Armstrong;Dave Grohl;Mark Knopfler;David Gilmour;Matthew Bellamy;Noel Gallagher;Ismo Alanko;Chris Martin;Jonne Järvelä;Dave Mustaine;Robert Smith;Paul Stanley;Thom Yorke;Juice Leskinen;Gösta Sundqvist;Samu Haber;Josh Homme;Alex Turner;Brian Molko".split(";"):
    h = H.get(norm(n))
    if h:
        h["t"].add("kitara")
# naiskitaristit ja -rumpalit
for n, s, yn, maa in [("Meg White", "rumpu", "The White Stripes", "ulk"), ("Orianthi", "kitara", "Alice Cooper", "ulk"), ("Nancy Wilson", "kitara", "Heart", "ulk"), ("Joan Jett", "kitara", "The Runaways", "ulk"), ("Karen Carpenter", "rumpu", "Carpenters", "ulk"), ("Moe Tucker", "rumpu", "The Velvet Underground", "ulk")]:
    h = henkilo(n)
    h["t"] |= {"nainen", s}
    h["t"].add("ulk-y")

# sisarukset, duot, triot, lopettaneet käsin
for maa, tag, nimet in [
    ("fi", "sisarukset", "Matti ja Teppo;Maustetytöt;Eppu Normaali;Von Hertzen Brothers;Harmony Sisters"),
    ("ulk", "sisarukset", "Bee Gees;Oasis;AC/DC;Van Halen;Kings of Leon;Jonas Brothers;Hanson;The Corrs;Haim;The Kelly Family;The Jackson 5;The Beach Boys;The Kinks;Radiohead;Scorpions;Heart;Pantera;Sepultura;Carpenters;The Everly Brothers;INXS;Gojira;Sparks;The National;Tokio Hotel;Dire Straits;Ace of Base;The Proclaimers;Sister Sledge;The Pointer Sisters;The Andrews Sisters;Creedence Clearwater Revival;Stone Temple Pilots"),
    ("fi", "duo", "JVG;Matti ja Teppo;PMMP;Nylon Beat;Pasi ja Anssi;Maustetytöt;Kuunkuiskaajat;Jarkko ja Laura;Eino ja Aapeli"),
    ("ulk", "duo", "Roxette;Modern Talking;Simon & Garfunkel;Daft Punk;Eurythmics;Pet Shop Boys;Wham!;The White Stripes;Twenty One Pilots;Savage Garden;Hurts;Yazoo;Soft Cell;Erasure;The Black Keys;Chemical Brothers;Milli Vanilli;Aqua;Tears for Fears;OutKast"),
    ("fi", "trio", "Apulanta;Gasellit;Teflon Brothers;KAJ;Apocalyptica"),
    ("ulk", "trio", "Nirvana;The Police;Muse;Green Day;a-ha;Motörhead;Destiny’s Child;Bee Gees;Rush;ZZ Top;Cream;Alphaville;Blink-182;Placebo;Haim;Genesis;Bananarama;The Jimi Hendrix Experience;Emerson, Lake & Palmer;The Jam;Fugees;TLC;Sugababes;Jonas Brothers;Hanson;Chvrches;Alt-J"),
    ("fi", "lopettanut", "PMMP;HIM;Children of Bodom;Hassisen kone;Sielun Veljet;Ultra Bra;Zen Café;Don Huonot;Leevi and the Leavings;Tiktak;Sentenced;Sunrise Avenue;Hurriganes"),
    ("ulk", "lopettanut", "The Beatles;Nirvana;Led Zeppelin;The Doors;Oasis;One Direction;The White Stripes;Daft Punk;Black Sabbath;The Police;Wham!;Simon & Garfunkel;Queen;One Direction;R.E.M.;Slayer;Motörhead;The Smiths;Joy Division;Sex Pistols;The Clash;Cream"),
]:
    for n in nimet.split(";"):
        b = hae_b(n, maa)
        if not b and tag != "lopettanut":
            b = lisaa_b(n, maa)
        if b:
            b["t"].add(tag)
# Queen, Oasis ja The Police keikkailevat: ei lopettaneiksi
for n in ("Queen", "Oasis"):
    b = hae_b(n, "ulk")
    if b:
        b["t"].discard("lopettanut")
for n in "Apulanta;Eppu Normaali;Popeda;Yö;Stratovarius;Amorphis;Waltari;CMX;Klamydia;The Rasmus;Nightwish;Lordi;Kotiteollisuus;Värttinä;Dingo;Kolmas Nainen;Miljoonasade;Neljä Ruusua;Michael Monroe".split(";"):
    b = hae_b(n, "fi")
    if b:
        b["t"].discard("lopettanut")

for n in "Lordi;Stratovarius".split(";"):
    b = hae_b(n, "fi")
    if b:
        b["t"].discard("naislaulu")
for n in "Guns N’ Roses;Metallica".split(";"):
    b = hae_b(n, "ulk")
    if b:
        b["t"].discard("naislaulu")
for n in "Korpiklaani;Amorphis;Nightwish".split(";"):
    b = hae_b(n, "fi")
    if b:
        b["t"].discard("lopettanut")
for n, maa in [(x, "ulk") for x in "Måneskin;Megadeth;The Beach Boys;Jonas Brothers;Kraftwerk;Limp Bizkit;Green Day;Linkin Park".split(";")]:
    b = hae_b(n, maa)
    if b:
        b["t"].discard("lopettanut")
# hevilaulajat: käsin luetellut yhtyeet ja suomalaiset metalliyhtyeet (Wikidatan tyyli)
for b in B:
    if b["maa"] == "fi" and "metal" in " ".join(G.get(g, "") for g in binfo.get(b["q"], {}).get("P136", [])):
        if b["n"] not in ("Apulanta", "Eppu Normaali", "Popeda", "Yö", "Waltari"):
            METAL.add(norm(b["n"]))
for b in B:
    if norm(b["n"]) in METAL and b["q"]:
        for m in jasenet.get(b["q"], ()):
            if "laulaja" in qh[m]["t"]:
                qh[m]["t"].add("hevi")
for bq, d in MB.items():
    b = BQ.get(bq)
    if b and norm(b["n"]) in METAL:
        for r in d.get("relations", []):
            h = H.get(norm((r.get("artist") or {}).get("name", "")))
            if h and r.get("type") == "member of band" and "lead vocals" in r.get("attributes", []):
                h["t"].add("hevi")

# ------------------------------------------------------------- nimen kieli ja muoto
EN_K = "Lordi Korpiklaani"  # ei kumpikaan
EN = set("""the of and to for my me you dark death black white red blue night sun moon love dead blood new all one boys girls brothers sisters sir lost end fall rise swallow wish rasmus poets avenue rocks eyes bastards cowboys eagle wolf heart fire ice snow city of in on no sturm private burning before after reckless negative blind channel beast battle wheel silent voices star stone crash santa french films hockey horse attack squad sinergy diablo circle reverend shape despair rotten sound deep turtle end you dawn throes black league yearning iconcrash machine men mourning morning marianas rest damn seagulls steve seagulls pain one desire man eating tree fear domination hanging garden four cats studio killers kings northern husky rescue satellite stories cryhavoc ember falls bitch alert daniel lioneye problems savages bodom children sonata arctica amberian warmen killers country express beats styles little big fish dog cat king queen young old wild free soul rock metal stereo super tower line walk""".split())
OUTO = {norm(x) for x in "Lordi;Apocalyptica;Stratovarius;Ensiferum;Amorphis;Finntroll;Insomnium;JVG;PMMP;Kalmah;CMX;KAJ;Waltari;Skepticism;Thergothon;Loituma".split(";")}
ENG_KASIN = {norm(x) for x in "Nightwish;HIM;Softengine;Wintersun;The Rasmus;Sunrise Avenue;Hanoi Rocks;Blind Channel;Children of Bodom;Poets of the Fall;Leningrad Cowboys;The 69 Eyes;Battle Beast;Beast in Black;Bomfunk MC’s;Teflon Brothers;Nylon Beat;Sentenced;Norther;Lovex;Negative;Sonata Arctica;Leevi and the Leavings;Swallow the Sun;Tarot;Disco Ensemble;Scandinavian Music Group;Indica;Amberian Dawn;Poisonblack;Charon;Entwine;Reckless Love;Santa Cruz;The Crash;Von Hertzen Brothers;Lost Society;Sturm und Drang;Satellite Stories;Studio Killers;Brother Firetribe;Husky Rescue;Melrose;Smack;Stone;Wigwam".split(";")}
FI_KASIN = {norm(x) for x in "Korpiklaani;Apulanta;Popeda;Yö;Dingo;Eppu Normaali;Kuumaa;Happoradio;Gasellit;Zen Café;Yölintu;Kolmas Nainen;Hassisen kone;Matti ja Teppo;Pasi ja Anssi;Eläkeläiset;Teräsbetoni;Elonkerjuu;Miljoonasade;Mamba;Tehosekoitin;Komiat;Egotrippi;Uniklubi;Kymppilinja;Mokoma;Pariisin Kevät;Mouhous;Neljä Ruusua;Ultra Bra;Turmion Kätilöt;Aikakone;Elokuu;Kotiteollisuus;Sielun Veljet;Don Huonot;Värttinä;Yksi totuus;Aknestik;Hausmylly;Viikate;Ruoska;Portion Boys;Haloo Helsinki!;Klamydia;Kauko Röyhkä;Mansesteri;Maustetytöt;Horna;Raptori".split(";")}
EN_PORTION = {norm("Portion Boys")}
FI_KASIN -= EN_PORTION
ENG_KASIN |= EN_PORTION


def kieli(n):
    k = norm(n)
    if k in OUTO:
        return None
    if k in ENG_KASIN:
        return "en"
    if k in FI_KASIN:
        return "fi"
    s = n.lower()
    sanat = re.findall(r"[a-zåäö']+", s)
    if not sanat:
        return None
    if any(w in EN for w in sanat) or re.search(r"th|sh|ck|gh|w|'s|ing\b|tion\b", s):
        return "en"
    if re.search(r"[äö]", s) or all(not re.search(r"[bcfgqwxzå]", w) and re.search(r"[aeiouyäönt]$", w) and re.search(r"(aa|ee|ii|uu|oo|kk|tt|pp|ll|nn|mm|ss|nen\b|t\b|ja\b)", s) for w in sanat):
        return "fi"
    return None


ETU = set("""matti teppo pasi anssi leevi juice kari jussi pekka antti mikko ville timo jukka sami jari tuure marko hanna anna maria laura sara kaisa liisa eino aapeli heikki seppo erkki reijo jorma tapani kalle lasse olli paavo tommi juha arto kake jarkko pelle john joe jack james paul george david michael mike tom tommy jimmy jim billy bill bob bobby johnny alice jane mary maria sara sarah anna emma lucy rose ruby lily bruce frank franz fred freddie eddie eddy charlie kate katrina kim sam harry henry herman arthur ben max oscar oliver leo toto elvis adam dave steve steven peter pete robert rob richard rick ricky nick tony andy chris daniel danny dan kenny larry jerry gerry ray roy rod ron lee mia eve eva lola julia juliet victoria elisabeth molly polly sally nancy diana barbara susan carla carlos jose juan maya lana nina tina gina vanessa jess jessie jesse kurt karl hank hugo otto louis luis martin simon ferdinand florence jimi janis judas marilyn elton brian bryan suzi jethro""".split())
for b in B:
    n = b["n"]
    w = n.split()
    if b["maa"] == "fi":
        k = kieli(n)
        if k:
            b["t"].add("nimi-" + k)
    if len(w) == 1 and re.search(r"[A-Za-zÅÄÖåäö]", n):
        b["t"].add("yksisana")
    sanat = [re.sub(r"['’]s$", "", x.lower().strip(".,!")) for x in w]
    if any(x in ETU for x in sanat):
        b["t"].add("etunimi")
    per = sorted(c for c in b["t"] if c.startswith("per-"))
    if per and per[0] <= "per-1990" and "lopettanut" not in b["t"] and (b["q"] in MB or b["s"] >= 60):
        b["t"].add("vanha")
    b["t"] |= set()

# ------------------------------------------------------------- suosio
def pisteyta(rivit, karki):
    """Järjestys -> s = 3000/(sija+2)."""
    rivit.sort(key=lambda r: (karki.get(r["_k"], 10**6), -r["_p"], r["n"]))
    for i, r in enumerate(rivit):
        r["s"] = round(3000 / (i + 2), 3)


KARKI_FI_B = """Nightwish;Eppu Normaali;Apulanta;Lordi;HIM;Haloo Helsinki!;Popeda;Dingo;The Rasmus;Yö;PMMP;JVG;Leevi and the Leavings;Children of Bodom;Hurriganes;Kuumaa;Sunrise Avenue;Teflon Brothers;Happoradio;Hassisen kone;Zen Café;Portion Boys;Klamydia;Apocalyptica;Hanoi Rocks;Neljä Ruusua;Gasellit;Matti ja Teppo;Tiktak;Nylon Beat;Blind Channel;Ultra Bra;Sonata Arctica;Stratovarius;Korpiklaani;Kotiteollisuus;Amorphis;Kolmas Nainen;Miljoonasade;Egotrippi""".split(";")
KARKI_UL_B = """Queen;The Beatles;ABBA;Metallica;The Rolling Stones;AC/DC;Nirvana;Coldplay;U2;Bon Jovi;Guns N’ Roses;Iron Maiden;Europe;Roxette;Linkin Park;Kiss;Scorpions;Green Day;Led Zeppelin;Pink Floyd;a-ha;Rammstein;Red Hot Chili Peppers;Aerosmith;Black Sabbath;The Doors;Maroon 5;Spice Girls;Backstreet Boys;One Direction;Måneskin;Imagine Dragons""".split(";")
for maa, kl in (("fi", KARKI_FI_B), ("ulk", KARKI_UL_B)):
    kmap = {norm(n): i for i, n in enumerate(kl)}
    for b in B:
        if b["maa"] == maa:
            b["_k"], b["_p"] = norm(b["n"]), b["s"]
    pisteyta([b for b in B if b["maa"] == maa], kmap)

ih = {}
for l in J("kerays/ihmiset.json")["listat"].values():
    for r in l:
        ih[norm(r["n"])] = max(float(r["s"]), ih.get(norm(r["n"]), 0))
for k, h in H.items():
    fi_ = "suomi-y" in h["t"]
    # tunnettuus: yhtyeen suosio, henkilön oma näkyvyys ja laulajan rooli
    h["_p"] = (ih.get(k, 0) * 1.0 + min(h["sl"], 100) + h["bs"] * (1.0 if "laulaja" in h["t"] else 0.3)) * (1.0)
    h["_k"] = k
    if "laulaja" in h["t"] and "nainen" in h["t"]:
        pass
karki_h = {}
ORDER = """Ville Valo;Toni Wirtanen;Mr. Lordi;Freddie Mercury;Lauri Ylönen;Martti Syrjä;Tarja Turunen;Mick Jagger;Kurt Cobain;James Hetfield;Olli Lindholm;Pate Mustajärvi;Elli;Bono;John Lennon;Paul McCartney;Paula Vesala;Neumann;Chris Martin;Jon Bon Jovi;Axl Rose;Alexi Laiho;Michael Monroe;Samu Haber;Ozzy Osbourne;Steven Tyler;Gösta Sundqvist;Ismo Alanko;Floor Jansen;Mira Luoti;Agnetha Fältskog;Marie Fredriksson;Bruce Dickinson;Joey Tempest;Morten Harket;Jim Morrison;Robert Plant;Chester Bennington;Brian Johnson;Till Lindemann;Sting;Jouni Hynynen;Jare Brand;Anni-Frid Lyngstad;Amy Lee;Gwen Stefani;Dolores O’Riordan;Debbie Harry;Hayley Williams;Beyoncé""".split(";")
karki_h = {norm(n): i for i, n in enumerate(ORDER)}
hl = list(H.values())
pisteyta(hl, karki_h)

# ------------------------------------------------------------- kirjoitus
def rivi(r, nimet_varatut):
    a = [x for x in dict.fromkeys(r["a"]) if x and x != r["n"]]
    if r["n"].startswith("The "):
        a.append(r["n"][4:])
    return {"n": r["n"], "a": a[:12], "s": r["s"], "t": sorted(r["t"])}


def lista(rivit):
    rivit = sorted(rivit, key=lambda r: -r["s"])
    nimet = {norm(r["n"]) for r in rivit}
    nahty, out = set(), []
    for r in rivit:
        k = norm(r["n"])
        if k in nahty:
            continue
        x = rivi(r, nimet)
        x["a"] = [a for a in x["a"] if norm(a) == k or (norm(a) not in nimet and norm(a) not in nahty)]
        nahty.add(k)
        nahty |= {norm(a) for a in x["a"]}
        out.append(x)
    return out


listat = {
    "yhtye-jasenet": lista([h for h in hl if h["t"] & {"suomi-y", "ulk-y"}]),
    "yhtye-suomi": lista([b for b in B if b["maa"] == "fi"]),
    "yhtye-kaikki": lista([b for b in B]),
}
K = []


def kys(i, k, l, p, t, vajaa=False):
    e = {"id": i, "k": k, "l": l, "p": p, "e": {"t": t}}
    if vajaa:
        e["vajaa"] = True
    K.append(e)


J_, S, M = "yhtye-jasenet", "yhtye-suomi", "yhtye-kaikki"
kys("yhtye-laulaja-suomi", "Nimeä suomalaisen yhtyeen laulaja", J_, "suomi", [["laulaja"], ["suomi-y"]], True)
kys("yhtye-laulaja-ulk", "Nimeä ulkomaisen yhtyeen laulaja", J_, "maailma", [["laulaja"], ["ulk-y"]], True)
kys("yhtye-naislaulaja-suomi", "Nimeä suomalaisessa yhtyeessä laulanut nainen", J_, "suomi", [["laulaja"], ["nainen"], ["suomi-y"]], True)
kys("yhtye-naislaulaja-ulk", "Nimeä ulkomaisessa yhtyeessä laulanut nainen", J_, "maailma", [["laulaja"], ["nainen"], ["ulk-y"]], True)
kys("yhtye-hevilaulaja", "Nimeä hevibändin laulaja", J_, "maailma", [["laulaja"], ["hevi"]], True)
kys("yhtye-kitaralaulaja", "Nimeä yhtyeen laulaja, joka soittaa myös kitaraa", J_, "maailma", [["laulaja"], ["kitara"]], True)
kys("yhtye-naislaulu-suomi", "Nimeä suomalainen yhtye, jossa laulaa tai on laulanut nainen", S, "suomi", [["naislaulu"]], True)
kys("yhtye-naislaulu", "Nimeä yhtye, jossa laulaa tai on laulanut nainen", M, "maailma", [["naislaulu"]], True)
kys("yhtye-nimi-suomi", "Nimeä suomalainen yhtye, jonka nimi on suomea", S, "suomi", [["nimi-fi"]], True)
kys("yhtye-nimi-englanti", "Nimeä suomalainen yhtye, jonka nimi on englantia", S, "suomi", [["nimi-en"]], True)
kys("yhtye-yksisana", "Nimeä yhtye, jonka nimi on yksi sana", M, "maailma", [["yksisana"]])
kys("yhtye-yksisana-suomi", "Nimeä suomalainen yhtye, jonka nimi on yksi sana", S, "suomi", [["yksisana"]])
kys("yhtye-etunimi", "Nimeä yhtye, jonka nimessä on ihmisen etunimi", M, "maailma", [["etunimi"]], True)
kys("yhtye-duo", "Nimeä musiikkiduo", M, "maailma", [["duo"]], True)
kys("yhtye-trio", "Nimeä kolmihenkinen yhtye", M, "maailma", [["trio"]], True)
kys("yhtye-sisarukset", "Nimeä yhtye, jossa on soittanut tai laulanut sisaruksia", M, "maailma", [["sisarukset"]], True)
kys("yhtye-lopettanut", "Nimeä yhtye, joka on lopettanut", M, "maailma", [["lopettanut"]], True)
kys("yhtye-lopettanut-suomi", "Nimeä suomalainen yhtye, joka on lopettanut", S, "suomi", [["lopettanut"]], True)
kys("yhtye-vanha", "Nimeä yli 30 vuotta vanha yhtye, joka keikkailee yhä", M, "maailma", [["vanha"]], True)
kys("yhtye-rock-suomi", "Nimeä suomalainen rockbändi", S, "suomi", [["rock"]], True)
for vv in (1970, 1980, 1990, 2000, 2010):
    kys("yhtye-suomi-%d" % vv, "Nimeä suomalainen yhtye, joka on perustettu %d-luvulla" % vv, S, "suomi", [["per-%d" % vv]], True)

kelpaa = []
for k in K:
    n = sum(all(set(g) & set(r["t"]) for g in k["e"]["t"]) for r in listat[k["l"]])
    print(k["id"], n, "|", ", ".join([r["n"] for r in listat[k["l"]] if all(set(g) & set(r["t"]) for g in k["e"]["t"])][:14]))
    if n >= 30:
        kelpaa.append(k)
json.dump({"aihe": "yhtyeet", "lahteet": ["Wikidata SPARQL (P527, P463, P21, P106, P1303, P3373, P571, P576, P2031, P2032, P31, P136)", "MusicBrainz artist-rels (jäsenyydet)", "kerays/suomi.json, maat.json, ihmiset.json", "käsin täydennetyt tunnetuimmat laulajat"], "listat": listat, "kysymykset": kelpaa}, open(ULOS, "w"), ensure_ascii=False, separators=(",", ":"))
print(len(kelpaa), "kysymystä; MB-yhtyeitä", len(MB))
