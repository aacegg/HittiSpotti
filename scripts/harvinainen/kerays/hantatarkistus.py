"""Listojen hännän tarkistus: koneelliset roskat, versiorivit ja kaksoisrivit.

    python3 scripts/harvinainen/kerays/hantatarkistus.py [rakennuksen hakemisto]

Lukee valmiin rakennuksen (oletus palvelin/harvinainen, rakennettuna ILMAN
hanta.json:ia) ja kirjoittaa data/korjaukset/hanta.json:in. Artistien
biisilistat (bm-, tutut-, alb-, biisit-, albumit-) jätetään väliin.
"""
import json, re, sys
from collections import defaultdict
from pathlib import Path

HAK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HAK))
from nimet import nrm

R = Path(sys.argv[1]) if len(sys.argv) > 1 else HAK.parent.parent / "palvelin" / "harvinainen"
d = json.load(open(R / "kysymykset.json"))
ARTISTI = re.compile(r"^(bm|tutut|alb|biisit|albumit)-")
BIISI = re.compile(r"^(hitit-|laulut-|nimet|teema-|perinne-(biisit|fi-|ulk-|iskelma|tangot)|ulkom-.*biisi|ulkom-espanj|ulkom-grammy|"
                   r"tapahtumat-(emma|umk)-biisit|kisat-vainelamaa-biisi|euroviisut-kappaleet|klassinen-oscarlaulut)")

lisaa, alias, pois = defaultdict(dict), defaultdict(dict), defaultdict(set)

ROSKA = re.compile(r"^\W*(untitled|unnamed)( (track|song))?( #?\d+)?\W*$|^(track|raita) ?#?\d+$|^list of |^category/|"
                   r"^(complete )?discography( (cd|\d{4}.*))?$|[–-] (the )?(complete )?(singles )?(discography|discography collection)( cd)?$|"
                   r"redirection$", re.I)
BIISIROSKA = re.compile(r"^(intro|outro|skit|interview)( \d+)?$", re.I)
# Kokoelmat ja konserttilevyt teemabiisien joukossa.
LEVY = re.compile(r"suosikit|suosikkia|\bVol\.|, Volume \d|\bCollection\b.*[)\]]?$|: .*\b(Best|Greatest|Songs|Hits)\b|"
                  r"Greatest Hits|\bRecordings\b|\bLive (at|in|à)\b|\(Live at|Soundtrack|Essential (Collection|Love)|"
                  r"à l'Olympia|at the Olympia|Olympia (Paris|'?\d|\d{4}|Novembre)|^Olympia$|Rome Olympic|Rare Miles|"
                  r"The Best of (Doris|Dean|Whitney|the Specialty)|gospelia|Gospel (Music|Favorites|Recordings|Road|parhaat)|"
                  r"Gospel Concert|Gospel Greats|Gospel Heaven|Gospel Book|Gospel Singers|Sings the Gospel|Gospel According|"
                  r"Jerry Lee Lewis Gospel|Gospel 19|Gainsbourg & The Revol|Peace In the Valley", re.I)
LEVY_EI = {"the collection"}
VIRSI_EI = {"Kaikki Rakastaa Mua Kuin Jeesusta", "Seittemän Jeesusta", "Jeesus-jedimestari",
            "Kukaan ei rakasta Jeesusta enää", "Musta Jeesus", "Iso vauva Jeesus", "Use This Gospel"}
# "olut" osui sanoihin Revolution, Evolution, Absolute, Solution.
VALEOLUT = re.compile(r"(volu|solu)t", re.I)
JUOMA = re.compile(r"\b(olut|olue|olui|kalja|viina|beer|whisk|tequila|känni|ryypp|juopp|juoma|humala|scotch|bourbon)", re.I)

# Henkilöt, joilla ei ole musiikkiartistin uraa (käsin poimittu).
EI_ARTISTI = """Äiti Teresa|Thomas Mann|Robert Louis Stevenson|Federico García Lorca|Boris Pasternak|Romain Rolland|Vivekananda|
Nero|Jean Auguste Dominique Ingres|Stefan Zweig|Robert Burns|Albert Schweitzer|Condoleezza Rice|Eva Perón|Harper Lee|
Giacomo Casanova|Theodor Adorno|Imelda Marcos|John Donne|Sanae Takaichi|Pierre Beaumarchais|Colette|Edward Said|Thomas Young|
Paul Allen|Al-Kindi|John Glenn|Paul Auster|Gustavo Adolfo Bécquer|Mahmud Darwish|Rudolf Nurejev|Charles Dawes|Dorothy Parker|
Michael Ende|William Saroyan|Erich Kästner|Caroline Herschel|Ansel Adams|Prinssi Albert|Reza Pahlavi|Simon Wiesenthal|
Alan Greenspan|Andrea del Verrocchio|Benvenuto Cellini|Vasili Smyslov|Fredrik IX|Thich Nhat Hanh|Franz Werfel|
Francisco I. Madero|Asamoah Gyan|Sasha Grey|Erica Jong|Gabriel Marcel|Aleksandr Gribojedov|Georg Trakl|Andry Rajoelina|
Allen Iverson|Prayut Chan-ocha|Yann Martel|Damon Hill|Juan Rulfo|Jean Anthelme Brillat-Savarin|Gus Van Sant|
Ingeborg Bachmann|Sergei Mihalkov|Abbas ibn Firnas|Prajadhipok|Max Brod|Simonetta Sommaruga|Sirikit|Tiffany Trump|
Su Shi|Rey Mysterio|Sepp Maier|Madame du Barry|Shōkō Asahara|Mike Huckabee|Slaven Bilić|Alan Watts|Sophie Kinsella|
Jeff Hardy|Trevor Noah|Gaizka Mendieta|James Irwin|Nick Hornby|Audie Murphy|Hans Krankl|Aubrey Beardsley|
Alessandro Baricco|Marcel Reich-Ranicki|Ricarda Huch|Jesé Rodríguez|Ève Curie|Max Schmeling|Frauke Petry|
Metta Sandiford-Artest|Ri Sol-ju|Andreas Ivanschitz|Marc Janko|Balendra Shah|Martin O’Malley|Christian Cueva|Toni Polster|
Jaime Alguersuari|Glenn Beck|Theodor Billroth|Kâtip Çelebi|James May|Carsten Ramelow|Alexi Lalas|Trent Lott|
Richard Sennett|Terry Bradshaw|Solomon Northup|Ümit Davala|Liviu Dragnea|Toni Sailer|Trish Stratus|Elio de Angelis|
Raymond Smullyan|Germán Burgos|Earvin N’Gapeth|David Edward Hughes|Eike Immel|Mitch Albom|Neda Soltan|Jimmy Savile|
Beto O’Rourke|Marie-Georges Picquart|Don King|Jerry Lawler|Kofi Kingston|Claudia Pechstein|Matthias Steiner|
Patricia Hill Collins|Marty McFly|Wednesday Addams|Jesse Pinkman|Robin Scherbatsky|Kenny McCormick|Charlie Pace"""
EI_ARTISTI = {nrm(x) for x in EI_ARTISTI.split("|")}
EI_SUOMI = {"suomalaiset": ["Anna Vyrubova", "Mona-Liisa Nousiainen", "Bert Karlsson", "Baby Lasagna"],
            "suomi-artistit": ["Anna Vyrubova", "Mona-Liisa Nousiainen", "Bert Karlsson"],
            "suomart-metallilaulaja": ["Floor Jansen", "Anette Olzon"],
            "suomart-lappi": ["Arto Paasilinna", "Tuula Kallioniemi", "Johanna Sinisalo", "Markku Lahtela",
                              "Mona-Liisa Nousiainen"],
            "suomart-lasten": ["Lasten Parhaat Kirjat"],
            "lajit-tanssit": ["Azerbaijan"]}
EI_SAVELTAJA = ["Tom Hanks", "Anna Boleyn", "W. H. Auden", "George Sand", "Whoopi Goldberg", "Heinrich Heine",
                "Boris Pasternak"]

# Versiotarkenne nimen lopussa: "(2015 Remaster)", "[Live at ...]", "- Radio Edit".
AVAIN = (r"(?:^\s*live(?:$| at | in | from | on |, | version| \d)|^\s*in the style of|"
         r"\b(?:remaster(?:ed)?|remix|mix|mixed|version|ver\.?|edit|edited|demo|instrumental|karaoke|reprise|live|bonus track|"
         r"work tape|sped[ -]up|take \d+)\s*(?:\d{2,4})?\s*$|^\s*(?:\d{4} )?remaster)")
SULKU = re.compile(r"\s*[\(\[]([^()\[\]]*)[\)\]]\s*$")
VIIVA = re.compile(r"\s+-\s+((?:\d{4} )?(?:remaster(?:ed)?(?: \d{4})?|live(?: at .*| version)?|radio edit|.{0,20} (?:remix|version|mix)))$", re.I)


def perus(n):
    while True:
        m = SULKU.search(n) or VIIVA.search(n)
        if not m or not re.search(AVAIN, m[1], re.I) or not nrm(n[:m.start()]):
            return n
        n = n[:m.start()]


def kaksoisavain(n, biisi):
    s = nrm(n).split(" ")
    if not biisi:
        if len(s) > 1 and s[0] == "the":
            s = s[1:]
        s = [x for i, x in enumerate(s) if not (x == "ja" and 0 < i < len(s) - 1)]
    return "".join(s)


maarat = defaultdict(int)
for lid in sorted({k["l"] for k in d["kysymykset"] if not ARTISTI.match(k["l"])}):
    tiedostot = sorted((R / lid).glob("*.json")) if lid in d["jaetut"] else [R / f"{lid}.json"]
    e = {}
    for f in tiedostot:
        for a, i, n, p, t in json.load(open(f)):
            e.setdefault(i, {"n": n, "p": p, "t": set(t.split()), "a": set()})["a"].add(a)
    rivit = sorted(e.values(), key=lambda r: (-r["p"], r["n"]))
    biisi = bool(BIISI.match(lid))
    jaljella = []
    for sija, r in enumerate(rivit):
        n, syy = r["n"], None
        r["sija"] = sija
        if ROSKA.search(n):
            syy = "roska"
        elif biisi and BIISIROSKA.match(n):
            syy = "biisiroska"
        elif lid.startswith("teema-") and LEVY.search(n) and n.lower() not in LEVY_EI:
            syy = "levy"
        elif lid == "teema-virsi" and n in VIRSI_EI:
            syy = "virsi"
        elif lid == "teema-juomalaulu" and VALEOLUT.search(n) and not JUOMA.search(n):
            syy = "valeolut"
        elif lid in ("ulkomaiset", "maat-artistit", "artnimi-artistit") and nrm(n) in EI_ARTISTI:
            syy = "ei-artisti"
        elif n in EI_SUOMI.get(lid, []) or (lid == "saveltajat" and n in EI_SAVELTAJA):
            syy = "ei-sovi"
        if syy:
            pois[lid].add(n)
            maarat[syy] += 1
        else:
            jaljella.append(r)

    def yhdista(voittaja, havinnyt, syy):
        pois[lid].add(havinnyt["n"])
        lisaa[lid].pop(havinnyt["n"], None)
        uudet = alias[lid].setdefault(voittaja["n"], set())
        uudet |= {havinnyt["n"], *havinnyt["a"], *alias[lid].pop(havinnyt["n"], set())}
        if havinnyt["t"] - voittaja["t"]:
            x = lisaa[lid].setdefault(voittaja["n"], {"n": voittaja["n"], "t": set(), "sijalle": voittaja["sija"]})
            x["t"] |= havinnyt["t"] | voittaja["t"]
        voittaja["t"] = voittaja["t"] | havinnyt["t"]
        maarat[syy] += 1

    # Versiorivit perusnimen alle (levylistoissa konserttilevy on eri levy).
    if biisi:
        nimella = {nrm(r["n"]): r for r in jaljella}
        uusi = []
        for r in jaljella:
            p = perus(r["n"])
            if p == r["n"]:
                uusi.append(r)
                continue
            kohde = nimella.get(nrm(p))
            if kohde:
                yhdista(kohde, r, "versio yhdistetty")
            else:       # perusnimeä ei ole: rivi nimetään uudelleen
                kohde = {"n": p, "p": r["p"], "t": set(r["t"]), "a": set(r["a"]), "sija": r["sija"]}
                nimella[nrm(p)] = kohde
                lisaa[lid][p] = {"n": p, "t": set(r["t"]), "sijalle": r["sija"], "a": sorted(r["a"])}
                pois[lid].add(r["n"])
                uusi.append(kohde)
                maarat["versio nimetty uudelleen"] += 1
        jaljella = sorted(uusi, key=lambda r: r["sija"])

    avaimet = {}
    for r in jaljella:
        k = kaksoisavain(r["n"], biisi)
        v = avaimet.get(k)
        if not k or not v:
            avaimet.setdefault(k, r)
        elif not ({"yhtye"} & (v["t"] ^ r["t"]) and {"mies", "nainen", "henkilo"} & (v["t"] | r["t"])):
            yhdista(v, r, "kaksoisrivi")

ulos = {
    "lisaa": {l: [{**x, "t": sorted(x["t"])} for x in v.values()] for l, v in lisaa.items() if v},
    "alias": {l: {n: sorted(a) for n, a in v.items()} for l, v in alias.items() if v},
    "pois": {l: sorted(v) for l, v in pois.items() if v},
}
(HAK / "data" / "korjaukset" / "hanta.json").write_text(json.dumps(ulos, ensure_ascii=False, separators=(",", ":")))
print(dict(maarat))
# Varmistus: säilyvää nimeä ei saa samalla poistaa.
for l in ulos["pois"]:
    ulkona = {nrm(x) for x in ulos["pois"][l]}
    for n in [*ulos["alias"].get(l, {}), *(x["n"] for x in ulos["lisaa"].get(l, []))]:
        assert nrm(n) not in ulkona, (l, n)
