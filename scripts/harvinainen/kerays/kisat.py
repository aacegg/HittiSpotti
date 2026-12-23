"""Harvinaisimman keruu: tv-ohjelmat, keikkapaikat, ammatit, termit, laitteet ja muu musiikin ympäriltä.

    python3 scripts/harvinainen/kerays/kisat.py

Lähteet: Wikidata SPARQL (keikkapaikat, lehdet, palkinnot, ammatit, juontajat),
MusicBrainz (Vain elämää -kokoelmat), en.wikipedia (Masked Singer Suomi,
The Voice of Finland), lajit-/soittimet-keruu. Yleissanaston listat (laitteet,
termit, keikkakalusto) on kirjoitettu käsin.
Tulos: scripts/harvinainen/data/kerays/kisat.json
"""
import json, os, re, sys, time, hashlib, unicodedata, urllib.parse, urllib.request

HAK = os.path.dirname(os.path.abspath(__file__))
H = os.path.dirname(HAK)
sys.path.insert(0, H)
import wd  # noqa: E402

ULOS = os.path.join(H, "data", "kerays", "kisat.json")
listat, kysymykset = {}, []


def nrm(s):
    s = unicodedata.normalize("NFD", str(s).lower().replace("&", " ja "))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def rivit(data, karki=()):
    """data: [(nimi, aliakset, paino)] -> rivit. karki = ilmeisimmät järjestyksessä."""
    r = {}
    avaimet = {}
    for n, a, p in data:
        n = n.strip()
        if not nrm(n):
            continue
        k = next((avaimet[x] for x in [nrm(n)] if x in avaimet), None)
        if k is None:
            k = nrm(n)
            r[k] = {"n": n, "a": [], "p": p}
            avaimet[k] = k
        r[k]["p"] = max(r[k]["p"], p)
        for x in a:
            if nrm(x) and x not in r[k]["a"] and nrm(x) != nrm(r[k]["n"]):
                r[k]["a"].append(x)
    # aliaksena jo oleva nimi yhdistetään
    al = {nrm(x): k for k, v in r.items() for x in v["a"]}
    for k in list(r):
        h = al.get(k)
        if h and h != k and h in r:
            r[h]["p"] = max(r[h]["p"], r[k]["p"])
            r[h]["a"] += [x for x in r[k]["a"] if x not in r[h]["a"]]
            del r[k]
    hae = {}
    for k, v in r.items():
        for x in [v["n"]] + v["a"]:
            hae.setdefault(nrm(x), k)
    sija = {}
    for nimi in karki:
        k = hae.get(nrm(nimi))
        if k and k not in sija:
            sija[k] = len(sija)
    muut = sorted((k for k in r if k not in sija), key=lambda k: (-r[k]["p"], k))
    jarj = sorted(sija, key=sija.get) + muut
    ulos = []
    for i, k in enumerate(jarj):
        v = r[k]
        s = round(3000 / (i + 2), 2)
        o = {"n": v["n"], "s": s, "t": []}
        if v["a"]:
            o["a"] = v["a"]
        ulos.append(o)
    return ulos


def kysy(qid, teksti, paikka, data, karki=(), vajaa=False, e=None, lista=None):
    lista = lista or qid
    if lista not in listat:
        listat[lista] = rivit(data, karki)
    q = {"id": qid, "k": teksti, "l": lista, "p": paikka}
    if e:
        q["e"] = e
    if vajaa:
        q["vajaa"] = True
    kysymykset.append(q)
    tallenna()


def tallenna():
    json.dump({"aihe": "kisat", "lahteet": [
        "Wikidata SPARQL", "MusicBrainz: Vain elämää -kokoelmat", "en.wikipedia: Masked Singer Suomi",
        "en.wikipedia: The Voice of Finland", "käsin koottu yleissanasto"],
        "listat": listat, "kysymykset": kysymykset}, open(ULOS, "w"), ensure_ascii=False, indent=1)


def sanat(teksti):
    """Rivit muodossa 'nimi|alias|alias; nimi; ...' järjestyksessä ilmeisimmästä."""
    ulos = []
    for osa in re.split(r"[;\n]", teksti):
        x = [y.strip() for y in osa.split("|") if y.strip()]
        if x:
            ulos.append((x[0], x[1:], 1000 - len(ulos)))
    return ulos


def raaka(sivu):
    u = "https://en.wikipedia.org/w/index.php?" + urllib.parse.urlencode({"title": sivu, "action": "raw"})
    p = os.path.join(wd.VM, hashlib.sha1(u.encode()).hexdigest() + ".json")
    if os.path.exists(p):
        return json.load(open(p))["t"]
    for i in range(5):
        try:
            t = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": wd.UA}), timeout=60).read().decode()
            json.dump({"t": t}, open(p, "w"))
            return t
        except Exception:
            time.sleep(8 * (i + 1))
    raise SystemExit("haku epäonnistui " + sivu)


L = 'SERVICE wikibase:label{bd:serviceParam wikibase:language "fi,en,sv,mul". ?x rdfs:label ?l; schema:description ?d}'


def wdl(q):
    ulos = []
    for x in wd.sparql(q):
        n = x.get("l", "")
        if n and not re.fullmatch(r"Q\d+", n):
            ulos.append((n, int(x.get("n", 0)), x.get("d", "")))
    time.sleep(1.2)
    return ulos


# ---------------------------------------------------------------- keikkapaikat Suomessa

PAIKKAHAKU = 'SELECT ?x ?l ?d ?n WHERE{?x wdt:P31/wdt:P279* wd:%s; wdt:P17 wd:Q33; wikibase:sitelinks ?n. ' + L + '}'
suomi_paikat = []
ROSKA = re.compile(r"(^bio |^kino|biograf|väentupa|uimahalli|kauppahalli|maauimala|museo|sivurakennus|edustuskerho|co-working|studios$|hiihto|ampuma|soutu|ratsastus|^q\d)", re.I)
for cls in ["Q8719053", "Q1060829", "Q641226", "Q483110", "Q622425", "Q18674739"]:
    for n, s, d in wdl(PAIKKAHAKU % cls):
        if ROSKA.search(n):
            continue
        if cls == "Q18674739" and (s < 3 or not re.search(r"teatter|teater|sali|talo|areena|arena|halli|satama|logomo|paasitorni|dipoli|messu|keskus", n, re.I)):
            continue
        suomi_paikat.append((n, [], s))

KASIN_SUOMI = """
Tavastia|Tavastia-klubi|Tavastiaklubi; Helsingin olympiastadion|Olympiastadion|Stadikka;
Nokia Arena|Nokia-areena|Tampereen Kannen areena|Kansi-areena|Tampereen Areena; Helsinki-halli|Hartwall Arena|Hartwall Areena|Hartwall-areena|Veikkaus Arena|Helsingin halli;
Helsingin Musiikkitalo|Musiikkitalo; Finlandia-talo|Finlandiatalo; Helsingin jäähalli|Nordis|Jäähalli; Raatin stadion|Raatti; On the Rocks|OTR;
Nosturi; Kulttuuritalo|Kultsa|Helsingin kulttuuritalo; Ratinan stadion|Ratina; Tampere-talo|Tamperetalo;
Kaisaniemen puisto|Kaisaniemi; Suvilahti; Kirjurinluoto Arena|Kirjurinluoto; Ruissalo|Ruissalon kansanpuisto; Logomo;
Sibeliustalo; Pakkahuone|Tampereen Pakkahuone; Tullikamari|Tullikamarin Klubi; Klubi|Tampereen Klubi|Turun Klubi;
G Livelab; Apollo Live Club|Apollo; Savoy-teatteri|Savoy; The Circus|Circus; Ääniwalli; Kulttuuritehdas Korjaamo|Korjaamo; Kaapelitehdas|Kaapeli; Messukeskus|Helsingin Messukeskus;
Tanssisali Lutakko|Lutakko; 45 Special; Semifinal; Kuudes Linja; Siltanen; Bar Loose|Loose; Gloria|Kulttuuriareena Gloria;
Turkuhalli|Gatorade Center|Elysée Arena; Gatorade Center; Turun konserttitalo; Oulun musiikkikeskus|Madetojan sali; Kuopion Musiikkikeskus; Jyväskylän Paviljonki|Paviljonki;
Mikaeli|Konserttitalo Mikaeli; Verkatehdas; Vanajanlinna; Himos|Himosvuori; Laulurinne|Joensuun Laulurinne; Olavinlinna|Savonlinnan oopperajuhlat; Suomenlinna; Kansallisooppera|Suomen Kansallisooppera|Oopperatalo;
Temppeliaukion kirkko; Bolt Arena|Telia 5G -areena; Espoo Metro Areena|Metro Areena|Barona Areena; Rock Cafe|Rock Café; Rytmikorjaamo; Vastavirta-klubi|Vastavirta; Virgin Oil Co.|Virgin Oil; Kantakrouvi;
Vanha ylioppilastalo|Vanha; Tavara-asema; Telakka; YO-talo; Teerenpeli; Ilokivi; Lepakko|Lepakkoluola; Tivoli; Linnanmäen Peacock-teatteri|Peacock|Peacock-teatteri; Aleksanterin teatteri; Svenska Teatern|Svenskan
"""
kasin = sanat(KASIN_SUOMI)
suomi_paikat += [(n, a, 100) for n, a, _ in kasin]
# Wikidatan nimet käsin annettujen aliaksiksi
for n, a in [("Tavastia-klubi", "Tavastia"), ("Tampereen Kannen areena", "Nokia Arena"), ("Helsinki-halli", "Helsinki-halli"),
             ("Savonlinnasali", None), ("Kulttuuritehdas Korjaamo", "Kulttuuritehdas Korjaamo")]:
    pass
paaksi = {nrm(x): n for n, a, _ in kasin for x in [n] + a}
suomi_paikat = [(paaksi.get(nrm(n), n), a + ([n] if paaksi.get(nrm(n), n) != n else []), p) for n, a, p in suomi_paikat]
kysy("kisat-keikkapaikka-suomi", "Nimeä suomalainen keikkapaikka, konserttisali tai areena", "tapahtumat",
     suomi_paikat, [n for n, _, _ in kasin], vajaa=True)

# ---------------------------------------------------------------- maailman konserttipaikat

maailma = []
for cls, m in [("Q1060829", 6), ("Q153562", 10), ("Q641226", 20), ("Q483110", 40), ("Q54831", 20), ("Q622425", 8), ("Q8719053", 5)]:
    for n, s, d in wdl('SELECT ?x ?l ?d ?n WHERE{?x wdt:P31/wdt:P279* wd:%s; wikibase:sitelinks ?n. FILTER(?n>=%d) FILTER NOT EXISTS{?x wdt:P17 wd:Q33} %s}' % (cls, m, L)):
        maailma.append((n, [], s))
KASIN_M = """
Wembley Stadium|Wembley|Wembleyn stadion; Madison Square Garden|MSG; Royal Albert Hall|Albert Hall; O2 Arena|The O2|Lontoon O2;
Sydneyn oopperatalo|Sydney Opera House|Sydneyn ooppera; Globen|Avicii Arena|Ericsson Globe; Carnegie Hall; Teatro alla Scala|La Scala|Milanon La Scala; Colosseum|Colosseo|Kolosseum;
Red Rocks Amphitheatre|Red Rocks; Hollywood Bowl; Sphere|The Sphere|Las Vegas Sphere; Ullevi|Nya Ullevi; Strawberry Arena|Friends Arena; Tele2 Arena|3Arena|Avicii Arena Tele2;
Camp Nou; Old Trafford; Estadio Santiago Bernabéu|Santiago Bernabéu|Bernabeu; Allianz Arena; Stade de France; Lontoon olympiastadion|London Stadium; Rooman olympiastadion|Stadio Olimpico; Münchenin olympiastadion|Olympiastadion München; Berliinin olympiastadion|Olympiastadion Berlin;
CBGB's|CBGB; Apollo-teatteri|Apollo Theater; The Cavern Club|Cavern Club|Cavern; Moulin Rouge; Berghain; Studio 54; Whisky a Go Go; Radio City Music Hall|Radio City; Crypto.com Arena|Staples Center; Caesars Palace; Budokan|Nippon Budōkan;
Scandinavium; Parken|Telia Parken; Royal Arena|Kööpenhaminan Royal Arena; Telenor Arena|Unity Arena; Oslo Spektrum; Wembley Arena|OVO Arena Wembley; Accor Arena|Bercy|Palais omnisports de Paris-Bercy; Ziggo Dome; Lanxess Arena; Mercedes-Benz Arena|Uber Arena; Waldbühne; Hyde Park; Slane Castle; Arena di Verona|Verona Arena|Arena; Elbphilharmonie; Concertgebouw; Musikverein; Wienin valtionooppera; Metropolitan-ooppera|Metropolitan Opera|Metropolitan|Met; Royal Opera House|Covent Garden; Bolšoi-teatteri|Bolshoi; Dolby Theatre; Walt Disney Concert Hall; Estonia Concert Hall|Estonia-konserttitalo; Saku Suurhall|Unibet Arena|Saku halli; Tallinnan laululava|Lauluväljak; Harpa; Berliinin filharmonia|Berliner Philharmonie; Sportpalace
"""
km = sanat(KASIN_M)
maailma += [(n, a, 100) for n, a, _ in km]
paaksi = {nrm(x): n for n, a, _ in km for x in [n] + a if nrm(x) != "arena"}
maailma = [(paaksi.get(nrm(n), n), a + ([n] if paaksi.get(nrm(n), n) != n else []), p) for n, a, p in maailma]
kysy("kisat-areena-maailma", "Nimeä maailmalla tunnettu konserttipaikka tai areena (Suomen ulkopuolelta)", "tapahtumat",
     maailma, [n for n, _, _ in km], vajaa=True)

# ---------------------------------------------------------------- Vain elämää -biisit

def mb(u):
    return wd.hae(u, odota=1.2)


rels, off = [], 0
while off < 500:
    d = mb("https://musicbrainz.org/ws/2/release?fmt=json&limit=100&offset=%d&query=" % off + urllib.parse.quote('release:"Vain elämää"'))
    rels += d["releases"]
    off += 100
    if off >= d["count"]:
        break
ryhmat = {}
for r in rels:
    t = r["title"].lower()
    if t.startswith("vain elämää") and (re.search(r"kausi|jatkuu|joulu", t) or t == "vain elämää"):
        ryhmat.setdefault(r["release-group"]["id"], r)
ve = []
for r in ryhmat.values():
    d = mb("https://musicbrainz.org/ws/2/release/%s?fmt=json&inc=recordings+artist-credits" % r["id"])
    for m in d.get("media", []):
        for t in m.get("tracks", []):
            ve.append(t["title"])

kat = json.load(open(os.path.join(H, "..", "..", "katalogi.json"), encoding="utf-8")) if os.path.exists(os.path.join(H, "..", "..", "katalogi.json")) else []
if isinstance(kat, dict):
    kat = next(v for v in kat.values() if isinstance(v, list))
tier = {}
for x in kat:
    k = nrm(x["title"])
    tier[k] = min(tier.get(k, 9), x.get("tier", 5))


def siisti(n):
    return re.sub(r"\s*[\(\[][^\)\]]*(radio|edit|versio|version|feat|vain el|live|remix)[^\)\]]*[\)\]]", "", n, flags=re.I).strip()


lkm = {}
for n in ve:
    lkm[nrm(siisti(n))] = lkm.get(nrm(siisti(n)), 0) + 1
vedata = []
for n in ve:
    n2 = siisti(n)
    a = []
    ilman = re.sub(r"\s*\([^)]*\)", "", n2).strip()
    if ilman and ilman != n2:
        a.append(ilman)
    if n2.startswith("("):
        a.append(n2.replace("(", "").replace(")", ""))
    t = tier.get(nrm(n2), tier.get(nrm(ilman), 9))
    vedata.append((n2, a, (10 - t) * 10 + lkm[nrm(n2)]))
kysy("kisat-vainelamaa-biisi", "Nimeä biisi, joka on kuultu Vain elämää -ohjelmassa", "tapahtumat", vedata,
     ["Levoton tyttö", "Pienessä rahassa", "Missä muruseni on", "Minun tuulessa soi", "Lintu ja lapsi", "Kuka keksi rakkauden",
      "Liekeissä", "Jippikayjei", "Anna mulle tähtitaivas", "Kylmä ilman sua", "Teflon Love", "Nahkatakkinen tyttö"], vajaa=True)

# ---------------------------------------------------------------- Masked Singer -hahmot

t = raaka("Masked Singer Suomi")
masked = []
kausi = 0
for osa in re.split(r"\n(?===\s*Season \d+\s*==\s*\n)", t):
    m = re.match(r"==\s*Season (\d+)\s*==", osa)
    if not m:
        continue
    kausi = int(m.group(1))
    taulu = osa.split("\n|}")[0]
    for r in re.split(r"\n\|-[^\n]*", taulu):
        r = r.strip()
        x = re.match(r"!(?!\s*(?:row|col)span)(?:\s*scope=\"?row\"?\s*\|)?\s*([^\n!]+)\n\|", r)
        if not x:
            continue
        n = re.sub(r"<ref.*?(</ref>|/>)|<[^>]+>|'''|\{\{[^}]*\}\}|\[\[(?:[^\]|]*\|)?|\]\]", "", x.group(1)).strip()
        if not n or n.isdigit() or n in ("Stage name", "Celebrity"):
            continue
        n = re.sub(r"(?i)rowspan=\"?\d+\"?\s*\||\s*\(WC\)|\s+2\s*(?=\(|$)", "", n).strip().replace("Corppi", "Korppi")
        y = re.match(r"(.+?)\s*\(([^)]+)\)\s*$", n)
        if y:
            masked.append((y.group(1), [y.group(2)], 100 - kausi))
        else:
            masked.append((n, [], 100 - kausi))
masked += [("Panda", ["Party Panda", "Bilepanda"], 99), ("Kissa", ["Kisu"], 98), ("Korppi", ["Raven"], 97)]
masked = [("Bilepanda" if n == "Party Panda" else n, a, p) for n, a, p in masked if n not in ("Kisu",)]
print("masked", len(masked), [x[0] for x in masked])
kysy("kisat-masked-hahmo", "Nimeä Masked Singer Suomen naamiohahmo", "tapahtumat", masked,
     ["Leijona", "Yksisarvinen", "Ampiainen", "Heinäseiväs", "Panda", "Korppi", "Supersankari", "Mansikka", "Kissa", "Pupu"], vajaa=True)

# ---------------------------------------------------------------- The Voice of Finland

t = raaka("The Voice of Finland")


def linkit(s):
    return [m.group(1).split("|")[-1].strip() for m in re.finditer(r"\[\[([^\]]+)\]\]", s)]


voice = []
aikajana = t[t.index("== Coaches' timeline"):t.index("=== Line-up of Coaches")]
for n in linkit(aikajana.split("Coaches Gallery")[0]):
    if not re.match(r"(File|The Voice|Category|:)", n) and not n.isdigit() and not re.search(r"season|\.jpg|\dpx", n, re.I):
        voice.append((n, [], 100))
so = t[t.index("== Series overview"):t.index("Coaches' results==")]
for s in re.findall(r'style="background:#?\w+"[^|]*\|\s*([^\n]+)', so):
    s = re.sub(r"<ref.*?(</ref>|/>)|<sup>.*?</sup>|\{\{efn.*$", "", s)
    s = re.sub(r"\{\{nowrap\|([^}]*)\}\}", r"\1", s)
    s = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]+)\]\]", r"\1", s).strip()
    if s and len(s) < 45 and "{" not in s:
        voice.append((s, [], 10))
valm = """Elastinen; Michael Monroe; Toni Wirtanen|Toni; Juha Tapio; Paula Koivuniemi; Olli Lindholm; Tarja Turunen; Redrama; Arttu Wiskari;
Anna Puu; Maija Vilkkumaa; Lauri Tähkä; Sipe Santapukki|Sipe; Mira Luoti; Anne Mattila; Sanni; Jenni Vartiainen; Saara Aalto; Antti Railio; Jesse Kaikuranta; Siru Airistola"""
kv = sanat(valm)
paaksi = {nrm(x): n for n, a, _ in kv for x in [n] + a}
voice = [(paaksi.get(nrm(n), n), a, p) for n, a, p in voice if nrm(n) != nrm("Toni & Sipe")] + [(n, a, 100) for n, a, _ in kv[:2]]
voice += [("Krista Siegfrids", [], 90), ("Diandra", [], 80)]
voice += [("Toni Wirtanen", ["Toni"], 100), ("Sipe Santapukki", ["Sipe"], 100)]
print("voice", sorted({x[0] for x in voice}))
kysy("kisat-voice", "Nimeä The Voice of Finlandin tähtivalmentaja tai neljän parhaan joukkoon yltänyt laulaja", "tapahtumat",
     voice, [n for n, _, _ in kv], vajaa=True)

# ---------------------------------------------------------------- musiikkilehdet

LEHDET = """
Soundi; Suosikki; Rumba; Rolling Stone; Inferno; NME|New Musical Express; Billboard; Kerrang!|Kerrang; Metal Hammer; Rytmi; Rondo|Rondo Classic; Riffi; Mix|Mix-lehti; Sue; Hilse; Blues News; Miasma;
Tuhma; Jazzrytmit|Jazz Rytmit; Pelimanni; Uusi Musiikkiuutiset|Musiikkiuutiset|Uudet Musiikkiuutiset; Iskelmä|Iskelmä-lehti; Finnish Music Quarterly; Nuorgam; Desibeli|Desibeli.net; Imperiumi; Kaaoszine; Intro; Stump|Stumppi; Help!|Help; Musa; Basso|Bassoradio-lehti;
Q|Q Magazine; Mojo|Mojo Magazine; Uncut; Melody Maker; Spin; Classic Rock; Guitar World; Guitar Player; DJ Magazine|DJ Mag; Mixmag; Gramophone; DownBeat; JazzTimes; Vibe; The Source; XXL; Pitchfork; Smash Hits; Bravo; OK!|OK; Top of the Pops; Sounds; Record Mirror;
Decibel; Terrorizer; Revolver; Metal Forces; Hit Parader; Creem; Circus; Alternative Press; The Wire; Modern Drummer; Total Guitar; Bass Player; Keyboard; Rock Sound; Sweden Rock Magazine; Close-Up Magazine|Close-Up; Okej; Poster; Metalliliitto-lehti
"""
kl = sanat(LEHDET.replace("; Metalliliitto-lehti", ""))
mag = [(n, a, 100) for n, a, _ in kl]
tunnettu = {nrm(x) for n, a, _ in kl for x in [n] + a}
mm = json.loads(json.dumps(wdl('SELECT ?x ?l ?d ?n WHERE{VALUES ?c {wd:Q1824338} ?x wdt:P31 ?c; wikibase:sitelinks ?n. ' + L + '}')))
mm += wdl('SELECT ?x ?l ?d ?n WHERE{?x wdt:P136|wdt:P921|wdt:P101 wd:Q638; wdt:P31/wdt:P279* wd:Q41298; wikibase:sitelinks ?n. ' + L + '}')
mag += [(n, [], s) for n, s, d in mm if nrm(n) not in tunnettu]
kysy("kisat-musiikkilehti", "Nimeä musiikkilehti (myös lopetettu tai verkkolehti käy)", "tapahtumat", mag, [n for n, _, _ in kl], vajaa=True)

# ---------------------------------------------------------------- musiikkipalkinnot

PALKINNOT = """
Emma|Emma-palkinto|Emma-gaala; Grammy|Grammy-palkinto|Grammyt; MTV Europe Music Awards|MTV EMA|EMA|MTV Music Awards; Eurovision laulukilpailu|Euroviisut; Brit Awards|BRIT; Parhaan laulun Oscar-palkinto|Oscar|Oscar-palkinto|Paras laulu Oscar; Iskelmä-Finlandia|Iskelmäfinlandia; MTV Video Music Awards|VMA; American Music Awards|AMA; Billboard Music Awards; Juha Vainio -palkinto|Juha Vainio -rahaston palkinto|Juha Vainio; Teosto-palkinto|Teosto; kultalevy; platinalevy; timanttilevy; hopealevy; Grammis; Polar Music Prize|Polar-palkinto; Pohjoismaiden neuvoston musiikkipalkinto; Wihurin Sibelius-palkinto|Sibelius-palkinto; Jussi-palkinto|Jussi|Paras musiikki Jussi; Golden Globe|Golden Globes; Rock Awards|Finnish Metal Awards|Metal Awards; Gaala-palkinto|Industry Awards|Music & Media Finland Industry Awards; Jazz-Emma; Tony|Tony-palkinto; Latin Grammy; Kerrang! Awards; NME Awards; Rockbjörnen; Spellemannprisen|Spellemann; Guldbaggen; Pulitzer-palkinto|Pulitzer; iHeartRadio Music Awards; Teen Choice -palkinto|Teen Choice; Kids' Choice Awards; Nickelodeon Kids' Choice Awards; People's Choice Awards; Mercury Prize; Echo; YleX Popstar; Reima Sopanen; Pro Finlandia; Suomi-palkinto; Valtion säveltaidepalkinto|Säveltaiteen valtionpalkinto; Tango-Finlandia; Iskelmägaala; Radio Suomipop -gaala; YouTube Music Awards; MOBO Awards; World Music Awards; Juno-palkinto|Juno Awards; ARIA-palkinto|ARIA Awards; Mnet Asian Music Awards|MAMA; Country Music Association Awards|CMA Awards; Academy of Country Music Awards|ACM Awards; Classic Brit Awards; Rock and Roll Hall of Fame|Rock and Roll Hall of Fame -jäsenyys; Songwriters Hall of Fame; Suomi-Areena-palkinto
"""
kp = sanat(PALKINNOT.replace("; Suomi-Areena-palkinto", "").replace("; Reima Sopanen", "").replace("; Gaala-palkinto|Industry Awards|Music & Media Finland Industry Awards", "; Industry Awards|Music & Media Finland Industry Awards").replace("; Suomi-palkinto", ""))
pal = [(n, a, 100) for n, a, _ in kp]
tunnettu = {nrm(x) for n, a, _ in kp for x in [n] + a}
for n, s, d in wdl('SELECT ?x ?l ?d ?n WHERE{?x wdt:P31/wdt:P279* wd:Q1364556; wikibase:sitelinks ?n. FILTER(?n>=4) ' + L + '}'):
    if nrm(n) in tunnettu:
        continue
    a = []
    m = re.match(r"(.*?)(?: Award)? for (.+)$", n)
    if n.startswith("Grammy Award for "):
        a = ["Grammy " + n[len("Grammy Award for "):]]
    pal.append((n, a, s))
kysy("kisat-musiikkipalkinto", "Nimeä musiikkipalkinto tai musiikkialan tunnustus", "tapahtumat", pal, [n for n, _, _ in kp], vajaa=True)

# ---------------------------------------------------------------- juontajat

KASIN_J = """
Jaajo Linnonmaa|Jaajo; Heikki Paasonen; Vappu Pimiä; Mikko Leppilampi; Ellen Jokikunnas; Janne Kataja; Maria Veitola; Aki Linnanahde; Anni Hautala; Axl Smith; Marja Hintikka; Joonas Hytönen; Heikki Hietamies; Jorma Pulkkinen; Kirsi Salo; Ilkka Uusivuori; Marco Bjurström; Simo Frangén; Tuomas Enbuske; Juuso Mäkilähde; Köpi Kallio|Juuso Kallio; Sami Kuronen; Arto Nyberg; Mikko Kuustonen; Hannu Karpo; Riku Rantala; Tunna Milonoff; Krisse Salminen; Susanne Päivärinta; Baba Lybeck; Jyrki Sukula; Jone Nikula; Njassa; Outi Popp; Pirkko Arstila; Lenita Airisto; Christoffer Strandberg; Tinni Wikström; Jaana Pelkonen; Kimmo Vehviläinen; Sebastian Linnanahde; Aleksi Valavuori; Ernest Lawson; Jani Juntunen; Sauli Koskinen; Jenni Pääskysaari; Antti Holma; Viivi Pumpanen; Niina Lahtinen; Ile Uusivuori; Roope Salminen; Heikki Ali-Hokka; Jarkko Valtee; Kari Peitsamo; Ilkka Lampi; Jenni Alexandrova; Elina Kottonen; Mikko Silvennoinen; Krista Siegfrids; Susanna Laine; Sebastian Rejman; Marko Terva-aho
"""
kj = sanat(KASIN_J.replace("; Kari Peitsamo", "").replace("; Sebastian Linnanahde", ""))
juo = [(n, a, 100) for n, a, _ in kj]
for n, s, d in wdl('SELECT ?x ?l ?d ?n WHERE{VALUES ?o {wd:Q2722764 wd:Q947873 wd:Q1520804 wd:Q13590141 wd:Q17125263} ?x p:P106/ps:P106 ?o; wdt:P27 wd:Q33; wikibase:sitelinks ?n. ' + L + '}'):
    if n != "Teemu Selänne":
        juo.append((n, [], s))
kysy("kisat-juontaja", "Nimeä suomalainen television tai radion juontaja", "tapahtumat", juo, [n for n, _, _ in kj], vajaa=True)

# ---------------------------------------------------------------- ammatit

AMMATIT = """
laulaja|vokalisti|laulusolisti; säveltäjä; muusikko|soittaja; kapellimestari|orkesterinjohtaja; DJ|tiskijukka|deejii; sanoittaja|lyyrikko; tuottaja|musiikkituottaja|levytuottaja; kitaristi; rumpali; basisti|bassokitaristi; pianisti|pianonsoittaja; äänittäjä|äänitysteknikko; roudari|roadie|lavamies; miksaaja|miksaus|ääniteknikko|äänimies|äänitarkkailija|äänisuunnittelija; manageri; keikkamyyjä|ohjelmatoimisto|keikkabuukkaaja|buukkaaja|agentti; sovittaja; lauluntekijä|laulaja-lauluntekijä|biisinikkari|biisintekijä; räppäri|rap-artisti; kosketinsoittaja|kiipparisti; viulisti|viulunsoittaja; urkuri; kanttori; kuoronjohtaja; musiikinopettaja|musiikin opettaja|musaope; soitonopettaja|pianonsoitonopettaja|kitaransoitonopettaja|viulunsoitonopettaja; laulunopettaja|laulupedagogi; oopperalaulaja; taustalaulaja; studiomuusikko|sessiomuusikko|sessiosoittaja; katusoittaja|katumuusikko; soitinrakentaja|viulunrakentaja|kitaranrakentaja; pianonvirittäjä|pianonviritysammattilainen|virittäjä; radiotoimittaja|radiojuontaja|juontaja; musiikkitoimittaja|toimittaja; musiikkikriitikko|kriitikko; musiikkitieteilijä|musikologi; musiikkiterapeutti; valomies|valoteknikko|valosuunnittelija|valomestari; lavastaja; koreografi; tanssija|taustatanssija; promoottori|tapahtumatuottaja|konserttijärjestäjä|keikkajärjestäjä; järjestyksenvalvoja|portsari|järkkäri; kiertuemanageri|kiertuepäällikkö; bussikuski|keikkabussin kuljettaja|kiertuebussin kuljettaja; levy-yhtiön johtaja|levypomo; A&R|A&R-henkilö|kykyjenetsijä; kustantaja|musiikkikustantaja; levymyyjä|levykauppias; musiikkivideo-ohjaaja|videonohjaaja; masteroija|masteroija-äänittäjä; konserttimestari; orkesterimuusikko; sotilasmuusikko; harmonikansoittaja|haitaristi; pelimanni|kansanmuusikko; trubaduuri; solisti; huilisti; trumpetisti; saksofonisti; klarinetisti; sellisti; alttoviulisti; kontrabasisti; harpisti; pasunisti; oboisti; fagotisti; käyrätorvisti|käyrätorvensoittaja; tuubisti|tuubansoittaja; lyömäsoittaja|perkussionisti; cembalisti; kanteleensoittaja|kanteletaiteilija; huuliharpisti; banjisti; ukulelisti; tenori; sopraano; baritoni; basso; mezzosopraano; altto; beatboxaaja; MC|räppijuontaja; soittokunnan johtaja|puhallinorkesterin johtaja; korrepetiittori|säestäjä; nuottien kopioija|nuotintaja|kopisti; musiikkiluokan opettaja; lastenmuusikko; artisti|taiteilija; poptähti|tähti; yhtyeen jäsen|bändäri; meikkaaja|maskeeraaja; stylisti|puvustaja; valokuvaaja|keikkakuvaaja; teknikko|soitinteknikko|kitarateknikko|rumputeknikko; pyroteknikko; catering-vastaava|catering; merkkarimyyjä|fanituotemyyjä|oheistuotemyyjä; kitaransoittaja; rumpujen soittaja; elokuvasäveltäjä; jingletekijä|jinglesäveltäjä; playback-laulaja; dubbaaja; imitaattori; esiintyjä; bändiohjaaja; musiikkikirjastonhoitaja; musiikkiopiston rehtori|rehtori; lukkari; kirkkomuusikko; äänivalmentaja|vocal coach|lauluvalmentaja; tanssiorkesterin solisti; karaokeisäntä|karaokejuontaja|karaokevetäjä; levynkansisuunnittelija|graafikko
"""
kam = sanat(AMMATIT)
kysy("kisat-ammatti", "Nimeä musiikkialan ammatti tai tehtävä", "lajit", kam, [n for n, _, _ in kam], vajaa=True)

# ---------------------------------------------------------------- musiikkitermit

TERMIT = """
nuotti; sävel|ääni; rytmi; tahti; sointu|akordi; melodia; kertosäe|kertsi|refrain; säkeistö|värssy; tempo; tahtilaji; sävellaji; duuri; molli; oktaavi; nuottiviivasto|viivasto; G-avain|diskanttiavain|viuluavain; F-avain|bassoavain; kokonuotti; puolinuotti; neljäsosanuotti; kahdeksasosanuotti; kuudestoistaosanuotti; tauko; risti|ylennys|ylennysmerkki; alennus|alennusmerkki|b-merkki; palautusmerkki; forte; piano; crescendo; diminuendo|decrescendo; fortissimo; pianissimo; allegro; adagio; andante; solo|soolo; duetto|duo; trio; kvartetti; kvintetti; sekstetti; kuoro; orkesteri; yhtye|bändi; intro|alkusoitto; outro|loppusoitto; bridge|väliosa|C-osa; riffi; harmonia; intervalli; priimi; sekunti; terssi; kvartti; kvintti; seksti; septimi; asteikko|sävelasteikko|skaala; sävelkorkeus|sävelkorkeudet; vire|viritys; nuotinluku|prima vista; improvisaatio|improvisointi; sovitus; sävellys; sanoitus|sanat|lyriikka; a cappella; playback; konsertti; keikka; harjoitukset|treenit|bänditreenit; demo; single|sinkku; albumi|levy; EP; hitti; cover|lainakappale|coverbiisi; remix; instrumentaali; medley|potpuri; balladi; hymni; kappale|biisi; laulu; sinfonia; konsertto; sonaatti; ooppera; operetti; aaria; kantaatti; oratorio; preludi|alkusoitto preludi; fuuga; alkusoitto|uvertyyri; marssi; valssi; kaanon; unisono; stemma; legato; staccato; vibrato; falsetti; tremolo; glissando; pizzicato; arpeggio; synkooppi; triolit|trioli; fermaatti; kertausmerkki|kertaus; da capo; coda; ritardando; accelerando; moderato; presto; largo; vivace; sordino|sordiino; metronomi; äänirauta; nuottiteline; solfeggio|solmisaatio|do re mi; do; re; mi; fa; so; la; si; bassolinja|bassokuvio; komppi|säestys; fiilis; groove; breikki|break; droppi|drop; hook|koukku; sample|sampletus; loop|luuppi; autotune; kaiku; efekti; miksaus; masterointi; äänitys|nauhoitus; studio; kiertue|turnee; soundcheck|äänentarkistus|soundtsekki; encore|ylimääräinen; lämppäri|lämmittelybändi; fanit; setlist|keikkalista|biisilista; akustinen; sähköinen; puoliääni|puolisävelaskel; kokoääni|kokosävelaskel; dynamiikka; artikulaatio; fraseeraus; intonaatio; vibra; tenuto; sforzando; marcato; rubato; ostinato; kadenssi; modulaatio; transponointi; soinnutus; kontrapunkti; polyfonia; homofonia; atonaalisuus|atonaalinen; pentatoninen asteikko|pentatoninen; kromaattinen asteikko|kromatiikka; barré|barré-ote; tabulatuuri|tabit|tabi; plektra; capo|otelautakapo
"""
ktm = sanat(TERMIT)
termit = list(ktm)
tunnettu = {nrm(x) for n, a, _ in ktm for x in [n] + a}
lj = json.load(open(os.path.join(H, "data", "kerays", "lajit.json"), encoding="utf-8"))["listat"]
for key in ["lajit-termit", "lajit-tempot"]:
    for i, r in enumerate(lj.get(key, [])):
        n = re.sub(r"<[^>]+>[^<]*</[^>]+>|<[^>]+>", "", r["n"]).strip()
        if nrm(n) and nrm(n) not in tunnettu and not n[0].isdigit():
            termit.append((n, r.get("a", []), 1))
            tunnettu.add(nrm(n))
kysy("kisat-musiikkitermi", "Nimeä musiikkiin liittyvä termi (nuoteista, biisin rakenteesta tai soittamisesta)", "lajit",
     termit, [n for n, _, _ in ktm], vajaa=True)

# ---------------------------------------------------------------- laitteet

LAITTEET = """
radio|radiovastaanotin; levysoitin|vinyylisoitin|vinyylilevysoitin|plattasoitin; CD-soitin|cd-levysoitin; kasettisoitin|C-kasettisoitin|kasettinauhuri; stereot|stereolaitteet|stereolaitteisto|hifi-laitteet; mankka|boombox|kannettava stereo; korvalappustereot|walkman|korvalappusoitin; kaiutin|kaiuttimet; kuulokkeet|kuuloke|nappikuulokkeet|vastamelukuulokkeet; älypuhelin|puhelin|kännykkä; tietokone|läppäri|PC|Mac; iPod; MP3-soitin|mp3; televisio|TV|telkkari; bluetooth-kaiutin|langaton kaiutin; älykaiutin|Google Home|Amazon Echo|HomePod|Alexa; soundbar; vahvistin|vahvari; gramofoni; savikiekkosoitin|veivigramofoni|kampigramofoni; jukeboksi|jukebox|levyautomaatti|jukeboxi; kelanauhuri|avokelanauhuri|kelanauha; nauhuri|magnetofoni; minidisc-soitin|MiniDisc|minidisc; DVD-soitin|DVD; Blu-ray-soitin|Blu-ray; videonauhuri|VHS; 8-raitasoitin|8-raita; DCC-soitin; autoradio; kotiteatteri|kotiteatterijärjestelmä; viritin|radioviritin; taajuuskorjain|ekvalisaattori|EQ; subwoofer|subbari|bassokaiutin; mikseri|mikseripöytä|miksauspöytä; mikrofoni|mikki; sanelin|sanelulaite; soittorasia|soittolipas; posetiivi; karaokelaite; pelikonsoli|PlayStation|Xbox; tabletti|iPad; älykello|Apple Watch; radiopuhelin|matkaradio|transistoriradio|transistori; herätyskello|kelloradio; putkiradio; phonographi|fonografi|vahalieriösoitin; äänirauta; MIDI-laite; soittokello; DJ-soitin|CDJ|DJ-mikseri; kasettisoitin autossa; USB-tikku|muistitikku; muistikortti|SD-kortti; Chromecast; Spotify-laite|striimeri|verkkosoitin; porttikaiutin|PA-laitteet|PA; megafoni; kaiutinkaappi
"""
kl2 = sanat(LAITTEET.replace("; kasettisoitin autossa", ""))
kysy("kisat-musiikkilaite", "Nimeä laite, jolla musiikkia voi kuunnella tai toistaa", "lajit", kl2, [n for n, _, _ in kl2])

# ---------------------------------------------------------------- tallennemuodot

MUODOT = """
CD|cd-levy|CD-levy; vinyyli|vinyylilevy|LP|LP-levy; C-kasetti|kasetti|c-kasetti; MP3; savikiekko|78-kierroksinen|78 rpm; MiniDisc; DVD; single|sinkku|7 tuuman single|7"; EP; 8-raita|8-raitakasetti|8-track; kelanauha|avokela|ääninauha; WAV; FLAC; AAC; MP4|M4A; Blu-ray; SACD|Super Audio CD; DAT|DAT-kasetti; DCC|Digital Compact Cassette; VHS|videokasetti; Ogg Vorbis|OGG; AIFF; WMA; ALAC; Opus; MIDI; LaserDisc; vahalieriö|fonografilieriö|fonografin lieriö; DVD-Audio; striimaus|suoratoisto|Spotify; muistikortti; USB-tikku|muistitikku; maxisingle|12 tuuman single|12"; picture-levy|kuvalevy; levyke|disketti; soittorasian rulla|pianorulla; reikärulla; Dolby Atmos; CD-R|poltettu CD; DSD; MQA; HDCD; nuotti|nuottivihko; flexi|flexi-levy; Betamax; PCM; AMR; APE
"""
km2 = sanat(MUODOT.replace("; nuotti|nuottivihko", ""))
kysy("kisat-tallenne", "Nimeä musiikin tallennemuoto, äänite tai äänitiedostomuoto", "lajit", km2, [n for n, _, _ in km2])

# ---------------------------------------------------------------- keikkakalusto

KALUSTO = """
mikrofoni|mikki; kitara|sähkökitara|akustinen kitara; rummut|rumpusetti|rumpu; vahvistin|vahvari|kitaravahvistin|bassovahvistin; kaiutin|kaiuttimet; basso|bassokitara; kosketinsoittimet|kiippari|syntetisaattori|syntikka|koskettimet; mikrofoniteline|mikkiständi|ständi; johdot|piuhat|kaapelit|plugi|plugit|johto; plektra|plektrat; rumpukapulat|kapulat|palikat; lautaset|lautanen|symbaali|hi-hat; valot|lavavalot|spotit|valaistus; mikseri|miksauspöytä|miksaus­pöytä; monitorit|monitorikaiutin|lavamonitori|monitori; korvamonitorit|in-ear; efektipedaali|pedaalit|efekti|pedaalilauta; savukone; jatkojohto|jatkojohdot; kitaralaukku|soitinlaukku|flight case|kuljetuslaatikko|keikkalaatikko|case; keikkabussi|bändibussi|pakettiauto|keikka-auto; kielet|varakielet|kitaran kieli; viritysmittari|viritin; kitarateline; kitarahihna|hihna|remmi; nuottiteline; jakkara|rumpujakkara|rumpupalli|tuoli; bassorumpu; virveli|virvelirumpu; tomi|tomtomit; rumpumatto|matto; setlist|biisilista|settilista; gaffateippi|jeesusteippi|ilmastointiteippi|teippi|gaffa; lava|estradi|koroke; taustakangas|banneri|bändin logo|lakana; verhot|esirippu; pyrotekniikka|pyrot|räjähteet|ilotulitus; konfettitykki|konfetti; kuulosuojaimet|korvatulpat|tulpat; tietokone|läppäri; DI-boksi|DI-box; PA-laitteet|PA|äänentoisto; subwoofer|subbari; screeni|videoscreen|näyttö|LED-näyttö; kamera; paitamyynti|fanituotteet|fanipaidat|merchandise|merkkari|oheistuotteet; juomapullo|vesipullo|vesi; pyyhe; olut|kalja|kaljakori; catering|eväät; takahuone|bäkkäri; lavapuku|esiintymisasu|keikkavaatteet; aurinkolasit; lippu|lipunmyynti; manageri; roudari|roadie; kitaristi; laulaja; rumpali; huuliharppu; tamburiini; maracas|marakassit; koskettimien teline; harmonikka|haitari; viulu; saksofoni|foni; trumpetti; piano|flyygeli; urut; kapo|capo; slide|slideputki; akkulataaja|paristot|paristo; aggregaatti|generaattori; trussi|valoteline|trussit; hazer|sumukone; lavaportaat; kompressori; kaiku|kaikulaite; samplepädi|sampleri; DJ-pöytä|levysoittimet; vocoder|talkbox; siirrettävä lava; kokoelma-CD|levyt; nimikirjoituskortti|fanikortti; fanit|yleisö
"""
kk = sanat(KALUSTO.replace("\u00ad", ""))
kysy("kisat-keikkakalusto", "Nimeä tavara, joka kuuluu bändin keikkakalustoon tai -varusteisiin", "lajit", kk, [n for n, _, _ in kk], vajaa=True)

# ---------------------------------------------------------------- festarit

FESTARI = """
lava|esiintymislava|päälava|estradi; teltta; bajamaja|vessa|huussi|wc|käymälä; olut|kalja|olutteltta|anniskelualue|kaljateltta; ranneke|festariranneke|lippu|pääsylippu; makkara|makkarakoju; korvatulpat|kuulosuojaimet; mutta|kura|muta; sadetakki|sadeviitta; kumisaappaat|kumpparit; aurinkolasit; aurinkorasva; järjestyksenvalvoja|järkkäri|vartija|portsari; narikka|säilytyslokerot; ruokakoju|ruokakojut|ruokateltta|food truck|ruoka; paitamyynti|fanituotteet|merchandise|oheistuotekoju; jono|jonot|vessajono; yleisö|ihmiset|festarikansa; bändi|artisti|esiintyjä; kaiutin|kaiuttimet; valot|valoshow; screeni|videotaulu|näyttö; savukone|savu; konfetti; pyrot|ilotulitus; aita|aidat|mellakka-aita; leirintäalue|camping|telttailualue; makuupussi; makuualusta|ilmapatja; asuntovaunu|asuntoauto; portti|sisäänkäynti; lippukioski|lipunmyynti; ensiapu|ensiapupiste|ensiaputeltta; poliisi; vesipiste|juomapiste|vesi; reppu; hattu|lippalakki; glitter|kimalle; kasvomaalaus; festaripäivä; setti|keikka; aikataulu|ohjelma|soittojärjestys; VIP-alue|VIP; aitio|katsomo; roskikset|roskis|roskat; tölkki|tyhjät tölkit; siideri; lonkero; energiajuoma; kahvi; jäätelö; hodari; pizza; ranskalaiset; hampurilainen; rannekevaihto; matkalippu|festaribussi|bussi; parkkipaikka; taksi; kännykkä|puhelin|älypuhelin; laturi|latauspiste|varavirtalähde; käteinen|raha|maksukortti|pankkikortti; liput|lippu kädessä; lavasukellus|stage diving; moshpit|mosh pit|pitti; crowdsurfing|yleisön käsillä kelluminen; encore; huutaminen|yhteislaulu; heviviitonen|sarvet; sytkäri|sytytin|tulitikku; valotikku|glowstick; ilmapallo; banderolli|kyltti|lippu fanin kädessä; humala|känni; krapula; sade; helle|auringonpaiste; hiekka|pöly; nurmikko; puisto; ranta; merkkari; arpajaiset; maskotti; tanssi; piknikviltti|viltti; juomalippu|drinkkilippu; hyttyset; korvakorut; bändipaita|bändin paita|t-paita; farkkuliivi|hihamerkit; nahkatakki; maiharit|saappaat
"""
kf = sanat(FESTARI)
kysy("kisat-festarit-asia", "Nimeä asia, jonka näet tai koet musiikkifestareilla", "tapahtumat", kf, [n for n, _, _ in kf], vajaa=True)

# ---------------------------------------------------------------- K-kirjain

sanasto = []
for i, (n, a, p) in enumerate(ktm + kam + kl2 + km2 + kk):
    for x in [n] + a:
        if nrm(x).startswith("k"):
            sanasto.append((x, [y for y in [n] + a if y != x], 1000 - i % 200))
            break
for key, v in lj.items():
    if key in ("lajit-vaski", "lajit-kansansoitin", "lajit-orkesteri", "lajit-sahkosoitin", "lajit-tyylit", "lajit-tanssit", "lajit-aanityypit", "lajit-termit"):
        for r in v:
            if nrm(r["n"]).startswith("k"):
                sanasto.append((r["n"], r.get("a", []), 1))
so = os.path.join(H, "data", "kerays", "lajit.json")
pohja = json.load(open(os.path.join(H, "data", "wd-soittimet.json"), encoding="utf-8")) if False else None
for y in ["klarinetti", "kantele", "kitara", "kosketinsoitin", "kontrabasso", "kornetti", "käyrätorvi", "kellopeli", "kastanjetit", "kongarumpu|konga", "ksylofoni", "kazoo|kazoopilli", "klavikordi", "karaoke", "kansanmusiikki", "klassinen musiikki", "kantri", "koraali", "kuplettilaulu|kupletti", "kehtolaulu", "kansallislaulu", "kirkkomusiikki", "kamarimusiikki", "kakofonia", "kantaatti", "korvamato", "kuulokorvakappale|korvakuuloke", "konserttitalo", "konservatorio", "klubi", "kärkikappale", "kokoelmalevy|kokoelma", "kultalevy", "keikkapaikka", "keikkalippu", "kiipparit|kiippari"]:
    x = y.split("|")
    sanasto.append((x[0], x[1:], 500))
kysy("kisat-k-sana", "Nimeä musiikkiin liittyvä sana, joka alkaa K-kirjaimella", "lajit", sanasto,
     ["kitara", "konsertti", "keikka", "kertosäe", "kuoro", "kantele", "kappale", "kaiutin", "kapellimestari", "klarinetti", "kitaristi",
      "kosketinsoitin", "karaoke", "kuulokkeet", "kvartetti", "kantri", "kontrabasso", "kasetti", "konservatorio", "kultalevy", "komppi",
      "klassinen musiikki", "kansanmusiikki", "kiertue", "kaiku", "kornetti", "käyrätorvi", "kanttori"], vajaa=True)
