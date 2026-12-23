"""Levyjahdin täydennys: ulkomaisten artistien biisit Deezeristä.

    python3 scripts/harvinainen/kerays/r1-ulkobiisit.py hae   (verkosta välimuistiin, jatkaa kesken jäänyttä)
    python3 scripts/harvinainen/kerays/r1-ulkobiisit.py tee   (välimuistista data/korjaukset/r1-ulkobiisit.json)

Ympäristö: DEEZER_KANTA (välimuisti), DEEZER_VALI (pyyntöväli), PELI_KOPIO
(rakennettu peli ILMAN tätä tiedostoa, oletus palvelin/harvinainen).
Biisikysymysten artisteilta haetaan suosituimmat 100 ja albumien raidat,
listan "ulkomaiset" kärjeltä ja käsin lisätyiltä uusilta tähdiltä suosituimmat 100.
"""
import collections, json, math, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import deezer as D  # noqa: E402
from nimet import nrm, slug  # noqa: E402

if os.environ.get("PELI_KOPIO"):
    D.PELI = Path(os.environ["PELI_KOPIO"])
ULOS = D.HAK / "data" / "korjaukset" / "r1-ulkobiisit.json"
ILMAN = D.ilman_the
KARKI = 520

# Kysymyksen tunnisteesta ei saa oikeaa nimeä.
NIMET = {"daft-punk-pharrell-williams-j": "Daft Punk", "pink": "P!nk", "ac-dc": "AC/DC", "destiny-s-child": "Destiny's Child",
         "bomfunk-mc-s": "Bomfunk MC's", "guns-n-roses": "Guns N' Roses", "beyonce": "Beyoncé", "celine-dion": "Céline Dion",
         "michael-buble": "Michael Bublé", "maneskin": "Måneskin", "nsync": "*NSYNC", "blink-182": "blink-182"}
SUOMALAISET = {"Nikke Ankara", "Bomfunk MC's"}
# Uusia tähtiä ja Suomessa isoja tanssi- ja radionimiä, jotka ovat listalla
# "ulkomaiset" kauempana. nimi|mies/nainen/yhtye|maa
LISAKSI = """Tate McRae|nainen|Q16;Chappell Roan|nainen|Q30;Benson Boone|mies|Q30;SZA|nainen|Q30;Lizzo|nainen|Q30;Tones And I|nainen|Q408;
Alex Warren|mies|Q30;Teddy Swims|mies|Q30;Gracie Abrams|nainen|Q30;Noah Kahan|mies|Q30;Doechii|nainen|Q30;RAYE|nainen|Q145;Tyla|nainen|Q258;
Hozier|mies|Q27;George Ezra|mies|Q145;Rag'n'Bone Man|mies|Q145;Sigrid|nainen|Q20;Kygo|mies|Q20;Marcus & Martinus|yhtye|Q20;Molly Sandén|nainen|Q34;
Benjamin Ingrosso|mies|Q34;Anne-Marie|nainen|Q145;Clean Bandit|yhtye|Q145;Rudimental|yhtye|Q145;Jonas Blue|mies|Q145;Robin Schulz|mies|Q183;
Felix Jaehn|mies|Q183;Tiësto|mies|Q55;Marshmello|mies|Q30;Lil Nas X|mies|Q30;Travis Scott|mies|Q30;Conan Gray|mies|Q30;Addison Rae|nainen|Q30;
KATSEYE|yhtye|Q30;HUNTR/X|yhtye|Q30;Stray Kids|yhtye|Q884;Lola Young|nainen|Q145;Myles Smith|mies|Q145;Sombr|mies|Q30;Djo|mies|Q30;Shaboozey|mies|Q30;
Zach Bryan|mies|Q30;Morgan Wallen|mies|Q30;Luke Combs|mies|Q30;Tom Odell|mies|Q145;Dean Lewis|mies|Q408;James Arthur|mies|Q145;Troye Sivan|mies|Q408;
Kim Petras|nainen|Q183;Megan Thee Stallion|nainen|Q30;Central Cee|mies|Q145;Dave|mies|Q145;Jack Harlow|mies|Q30;Tyler, The Creator|mies|Q30;
Juice WRLD|mies|Q30;Frank Ocean|mies|Q30;Rosalía|nainen|Q29;Karol G|nainen|Q739;Maluma|mies|Q739;J Balvin|mies|Q739;Luis Fonsi|mies|Q30;
Major Lazer|yhtye|Q30;DJ Snake|mies|Q142;Swedish House Mafia|yhtye|Q34;Axwell /\\ Ingrosso|yhtye|Q34;Galantis|yhtye|Q34;Kungs|mies|Q142;
Lost Frequencies|mies|Q31;Sigala|mies|Q145;Joel Corry|mies|Q145;Fred again..|mies|Q145;Disclosure|yhtye|Q145;Bastille|yhtye|Q145;The 1975|yhtye|Q145;
Tame Impala|yhtye|Q408;MGMT|yhtye|Q30;Glass Animals|yhtye|Q145;The Script|yhtye|Q27;Snow Patrol|yhtye|Q145;Keane|yhtye|Q145;Passenger|mies|Q145;
Ella Henderson|nainen|Q145;Jess Glynne|nainen|Q145;Leona Lewis|nainen|Q145;Duffy|nainen|Q145;Kate Nash|nainen|Q145;Tove Lo|nainen|Q34;Robyn|nainen|Q34;
Icona Pop|yhtye|Q34;Eric Saade|mies|Q34;KAJ|yhtye|Q34;Veronica Maggio|nainen|Q34;Håkan Hellström|mies|Q34;Kent|yhtye|Q34;Lars Winnerbäck|mies|Q34;
Miriam Bryant|nainen|Q34;Victor Leksell|mies|Q34;Hov1|yhtye|Q34;Carola|nainen|Q34;Arvingarna|yhtye|Q34;Gyllene Tider|yhtye|Q34;The Ark|yhtye|Q34;
The Cardigans|yhtye|Q34;In Flames|yhtye|Q34;Sabaton|yhtye|Q34;Ghost|yhtye|Q34;HammerFall|yhtye|Q34;Volbeat|yhtye|Q35;Lukas Graham|yhtye|Q35;MØ|nainen|Q35;
Eiffel 65|yhtye|Q38;Gigi D'Agostino|mies|Q38;Vengaboys|yhtye|Q55;Ace of Base|yhtye|Q34;Dr. Alban|mies|Q34;E-Type|mies|Q34;Haddaway|mies|Q183;
Culture Beat|yhtye|Q183;Snap!|yhtye|Q183;La Bouche|yhtye|Q183;2 Unlimited|yhtye|Q55;Corona|yhtye|Q38;DJ BoBo|mies|Q39;Cascada|yhtye|Q183;Inna|nainen|Q218;
Edward Maya|mies|Q218;O-Zone|yhtye|Q403;September|nainen|Q34;Alcazar|yhtye|Q34;Rednex|yhtye|Q34;Smash Mouth|yhtye|Q30;Journey|yhtye|Q30;Toto|yhtye|Q30;
Survivor|yhtye|Q30;a-ha|yhtye|Q20;Tears for Fears|yhtye|Q145;Simple Minds|yhtye|Q145;Wham!|yhtye|Q145;Eurythmics|yhtye|Q145;The Human League|yhtye|Q145;
Smokie|yhtye|Q145;Sweet|yhtye|Q145;Slade|yhtye|Q145;Status Quo|yhtye|Q145;Suzi Quatro|nainen|Q30;ZZ Top|yhtye|Q30;Foreigner|yhtye|Q30;Whitesnake|yhtye|Q145;
Mötley Crüe|yhtye|Q30;Twisted Sister|yhtye|Q30;Disturbed|yhtye|Q30;Five Finger Death Punch|yhtye|Q30;Bring Me The Horizon|yhtye|Q145;Sleep Token|yhtye|Q145;
Fall Out Boy|yhtye|Q30;Panic! At The Disco|yhtye|Q30;Papa Roach|yhtye|Q30;Three Days Grace|yhtye|Q16;Hoobastank|yhtye|Q30;3 Doors Down|yhtye|Q30;
Westlife|yhtye|Q27;Boyzone|yhtye|Q27;Blue|yhtye|Q145;Take That|yhtye|Q145;5 Seconds of Summer|yhtye|Q408;Little Mix|yhtye|Q145;Fifth Harmony|yhtye|Q30;
TLC|yhtye|Q30;Sugababes|yhtye|Q145;Ne-Yo|mies|Q30;Sean Paul|mies|Q766;Jason Derulo|mies|Q30;Taio Cruz|mies|Q145;Nelly|mies|Q30;Ja Rule|mies|Q30;
Kid Cudi|mies|Q30;Future|mies|Q30;21 Savage|mies|Q30;Tyga|mies|Q30;Ludacris|mies|Q30;Cypress Hill|yhtye|Q30;The Fugees|yhtye|Q30;LMFAO|yhtye|Q30;
Ellie Goulding|nainen|Q145;James Bay|mies|Q145;John Legend|mies|Q30;Jason Mraz|mies|Q30;Train|yhtye|Q30;Owl City|yhtye|Q30;Fun.|yhtye|Q30;Gotye|mies|Q408;
Milky Chance|yhtye|Q183;The Lumineers|yhtye|Q30;Mumford & Sons|yhtye|Q145;Kings of Leon|yhtye|Q30;The Black Keys|yhtye|Q30;The Strokes|yhtye|Q30;
Placebo|yhtye|Q145;The Verve|yhtye|Q145;Crazy Town|yhtye|Q30;Wheatus|yhtye|Q30;Natasha Bedingfield|nainen|Q145;Vanessa Carlton|nainen|Q30;
Melanie Martinez|nainen|Q30;Laufey|nainen|Q189;PinkPantheress|nainen|Q145;Chris Stapleton|mies|Q30;Kacey Musgraves|nainen|Q30;
Khalid|mies|Q30;Zedd|mies|Q183;Vance Joy|mies|Q408;Flume|mies|Q408;Julia Michaels|nainen|Q30;Niall Horan|mies|Q27;Ashe|nainen|Q30;Dermot Kennedy|mies|Q27;
Mark Ronson|mies|Q145;Kim Wilde|nainen|Q145;Samantha Fox|nainen|Q145;Sandra|nainen|Q183;Nena|yhtye|Q183;Alphaville|yhtye|Q183;Baccara|yhtye|Q29;
Lou Bega|mies|Q183;Scatman John|mies|Q30;Mr. President|yhtye|Q183;Fatboy Slim|mies|Q145;The Chemical Brothers|yhtye|Q145;Bob Sinclar|mies|Q142;
Armin van Buuren|mies|Q55;Skrillex|mies|Q30;Hardwell|mies|Q55;Martin Solveig|mies|Q142;Earth, Wind & Fire|yhtye|Q30;Kool & The Gang|yhtye|Q30;
Village People|yhtye|Q30;Chic|yhtye|Q30;The Jackson 5|yhtye|Q30;Kenny Loggins|mies|Q30;Faithless|yhtye|Q145;Kaiser Chiefs|yhtye|Q145;The Fray|yhtye|Q30;
Sophie Ellis-Bextor|nainen|Q145;Gala|nainen|Q38;Bananarama|yhtye|Q145;Rainbow|yhtye|Q145;Dio|yhtye|Q30;Accept|yhtye|Q183;Helloween|yhtye|Q183;
Manowar|yhtye|Q30;W.A.S.P.|yhtye|Q30;Cinderella|yhtye|Q30;Poison|yhtye|Q30;Skid Row|yhtye|Q30;Extreme|yhtye|Q30;Mr. Big|yhtye|Q30;Yngwie Malmsteen|mies|Q34;
Opeth|yhtye|Q34;Arch Enemy|yhtye|Q34;Trivium|yhtye|Q30;Bullet for My Valentine|yhtye|Q145;Within Temptation|yhtye|Q55;Epica|yhtye|Q55;Mastodon|yhtye|Q30;
Rancid|yhtye|Q30;Bad Religion|yhtye|Q30;NOFX|yhtye|Q30;Good Charlotte|yhtye|Q30;Simple Plan|yhtye|Q16;The Hives|yhtye|Q34;Millencolin|yhtye|Q34;
Per Gessle|mies|Q34;Magnus Uggla|mies|Q34;Ted Gärdestad|mies|Q34;Tomas Ledin|mies|Q34;Ulf Lundell|mies|Q34;Laleh|nainen|Q34;Darin|mies|Q34;Danny Saucedo|mies|Q34;
Army of Lovers|yhtye|Q34;Vikingarna|yhtye|Q34;Evert Taube|mies|Q34;Cornelis Vreeswijk|mies|Q34;Secret Service|yhtye|Q34;Amon Amarth|yhtye|Q34;Neneh Cherry|nainen|Q34;
José González|mies|Q34;First Aid Kit|yhtye|Q34;Herreys|yhtye|Q34;Lena Philipsson|nainen|Q34;Eagle-Eye Cherry|mies|Q34;Mando Diao|yhtye|Q34;Cornelia Jakobs|nainen|Q34;
Tusse|mies|Q34;John Lundvik|mies|Q34;Thomas Stenström|mies|Q34;Peg Parnevik|nainen|Q34;Movits!|yhtye|Q34"""
LISAKSI = [x.split("|") for x in re.sub(r"\n", "", LISAKSI).split(";")]
# Klassista, elokuvamusiikkia tai muuta, jonka raidat eivät ole biisejä.
EI = {nrm(x) for x in """Johann Sebastian Bach;Wolfgang Amadeus Mozart;Ennio Morricone;Hans Zimmer;John Williams;James Horner;Maurice Jarre;Philip Glass;
Danny Elfman;John Barry;Luciano Pavarotti;Plácido Domingo;Charles Chaplin;Ravi Shankar;David Lynch;Andrew Lloyd Webber;Mikis Theodorakis;Bill Cosby;
Richard Chamberlain;Selena;Kara;Dan Castellaneta;Peter Sellers;Burzum;Brian Eno;Paco de Lucía;Django Reinhardt""".replace("\n", "").split(";")}


def artistit():
    """[{nimi, q, tagit}] biisikysymysten artistit ensin, sitten tunnetuimmat ulkomaiset."""
    ulk = D.pelin_lista("ulkomaiset")
    hakemisto = {}
    for r in reversed(ulk):
        for a in r["al"] | {ILMAN(nrm(r["nimi"]))}:
            hakemisto[ILMAN(a)] = r
    for r in reversed(ulk):
        hakemisto[ILMAN(nrm(r["nimi"]))] = r
    ulos, nahty = [], set()

    def lisaa(nimi, q, tagit):
        k = ILMAN(nrm(nimi))
        if k not in nahty and k not in EI:
            nahty.add(k)
            ulos.append({"nimi": nimi, "q": q, "tagit": tagit})

    kysymykset = json.loads((D.PELI / "kysymykset.json").read_text())["kysymykset"]
    for q in kysymykset:
        m = re.match(r"(bm|tutut|biisit)-(.+)", q["id"])
        if not m or (m[1] == "biisit" and m[2] not in ("abba", "queen", "the-beatles")):
            continue
        nimi = NIMET.get(m[2]) or m[2].replace("-", " ")
        r = hakemisto.get(ILMAN(nrm("Pink" if nimi == "P!nk" else nimi)))
        if nimi in SUOMALAISET:
            lisaa(nimi, q, None)
            continue
        if not r:
            print("ei listalla ulkomaiset:", nimi)
        lisaa(nimi if m[2] in NIMET or not r else r["nimi"].replace("’", "'"), q, r["tagit"] if r else [])
    nahty.add("pink")
    for r in ulk[:KARKI]:
        lisaa(r["nimi"].replace("’", "'"), None, r["tagit"])
    for nimi, laji, maa in LISAKSI:
        lisaa(nimi, None, [laji, maa])
    return ulos


DNIMI = {"abba": "ABBA", "bob marley": "Bob Marley & The Wailers", "tupac shakur": "2Pac", "p nk": "P!nk", "30 seconds to mars": "Thirty Seconds to Mars", "jennie kim": "JENNIE",
         "lisa manobal": "LISA", "zayn malik": "ZAYN", "carlos santana": "Santana", "lena meyer landrut": "Lena", "sean combs": "Diddy",
         "xxxtentacion": "XXXTENTACION", "wham": "Wham!", "jay z": "JAY-Z", "florence ja the machine": "Florence + The Machine",
         "dorota rabczewska": "Doda", "netta barzilai": "Netta", "alla pugatsova": "Alla Pugacheva", "weird al yankovic": "\"Weird Al\" Yankovic"}


TUNNUS = {"korn": 1327, "cat stevens": 282417, "big bang": 65209, "rose": 126335112, "kaj": 420616442}
OMAT = {ILMAN(nrm(x[0])) for x in LISAKSI}      # käsin annettuja: riittää, että nimi on oikein


def ehdokkaat(nimi, **kw):
    nimi = DNIMI.get(nrm(nimi), nimi)
    n = ILMAN(nrm(nimi))
    e = [a for a in D.hae(D.haku(nimi), **kw).get("data", []) if ILMAN(nrm(a["name"])) == n]
    if ILMAN(nrm(nimi)) in TUNNUS:
        e = [{"id": TUNNUS[ILMAN(nrm(nimi))], "nb_fan": 1000000}]
    e.sort(key=lambda a: -a.get("nb_fan", 0))
    return [a for a in e if a.get("nb_fan", 0) >= 0.02 * e[0]["nb_fan"]][:3]


def valitse(a, **kw):
    """(osumat, ehdokas, kärkiraidat): samannimisistä se, jonka biiseistä moni on jo pelissä."""
    paras = None
    for e in ehdokkaat(a["nimi"], **kw):
        top = D.hae(f"artist/{e['id']}/top?limit=100", **kw).get("data", [])
        nimet = {nrm(n) for r in top if (n := D.siisti(r))}
        osuu = sum(k in TUTUT.get(a["q"]["l"] if a["q"] else None, TUTUT[None]) and (bool(a["q"]) or len(k) > 5) for k in nimet)
        if not paras or osuu > paras[0]:
            paras = (osuu, e, top, len(nimet))
    return paras


KOKOELMA = re.compile(r"\b(live|remix(es|ed)?|karaoke|greatest hits|best of|collection|anthology|instrumentals?|commentary|essential|box|mixtape vol|"
                      r"unplugged|concert|bbc|radio|sessions?|tour|remaster(ed)?|anniversary|spotify|sped up|mix(es)?|demos?|outtakes|tribute)\b", re.I)


def levyt(aid, **kw):
    """(albumit joiden raidat haetaan, singlet joiden nimi riittää)."""
    al, sinkut, nahty = [], [], set()
    for x in D.hae(f"artist/{aid}/albums?limit=100", **kw).get("data", []):
        if x.get("record_type") == "single":
            sinkut.append(x)
            continue
        k = nrm(re.sub(r"\s*[\(\[].*?[\)\]]|\s*:.*| - .*", "", x["title"]))
        if k in nahty or KOKOELMA.search(x["title"]) or x.get("record_type") == "compile":
            continue
        nahty.add(k)
        al.append(x)
    return al[:28], sinkut


def raitapolku(nimi):
    """Raitahaku artistin nimellä: suosituimpien listalta voi puuttua se kaikkein tunnetuin (Dance Monkey, Sucker)."""
    return "search?" + D.urllib.parse.urlencode({"q": DNIMI.get(nrm(nimi), nimi), "limit": 100, "index": 0})


def nouda(a):
    p = valitse(a)
    if not p:
        return a["nimi"]
    if len(p[2]) < 20:
        D.raitahaku(DNIMI.get(nrm(a["nimi"]), a["nimi"]))
    else:
        D.hae(raitapolku(a["nimi"]))
    if a["q"]:
        for x in levyt(p[1]["id"])[0]:
            D.hae(f"album/{x['id']}/tracks?limit=100")


TUTUT = {None: D.aliakset(D.pelin_lista("perinne-biisit-ulk"))}
ARTISTIT = artistit()
for _a in ARTISTIT:
    if _a["q"]:
        TUTUT[_a["q"]["l"]] = D.aliakset(D.pelin_lista(_a["q"]["l"]))

if __name__ == "__main__" and "hae" in sys.argv:
    t0 = time.time()
    print("artisteja", len(ARTISTIT), "joista kysyttyjä", sum(bool(a["q"]) for a in ARTISTIT), flush=True)
    with ThreadPoolExecutor(6) as p:
        for n, ei in enumerate(p.map(nouda, ARTISTIT), 1):
            if ei:
                print("ei ehdokasta:", ei, flush=True)
            if n % 50 == 0:
                print(n, round(time.time() - t0), "s", D.kanta.execute("SELECT COUNT(*) FROM vm").fetchone()[0], flush=True)
    print("valmis", round(time.time() - t0))


# ---------------------------------------------------------------- vertailu peliin

# Vuosina 2015-2026 julkaistut hitit, jotka suomalainen keksii helposti,
# tunnetuin ensin: nimi|artisti|vuosi. Vanhemmat lähteet eivät tunne näitä,
# joten sija yleisillä listoilla annetaan tästä järjestyksestä. Hitti otetaan
# mukaan vain, jos artistin biisi löytyy Deezeristä samalla nimellä.
HITIT = """Shape of You|Ed Sheeran|2017;Blinding Lights|The Weeknd|2019;Hello|Adele|2015;Bad Guy|Billie Eilish|2019;Despacito|Luis Fonsi|2017;
Flowers|Miley Cyrus|2023;Dance Monkey|Tones And I|2019;As It Was|Harry Styles|2022;Perfect|Ed Sheeran|2017;Espresso|Sabrina Carpenter|2024;
APT.|ROSÉ|2024;Levitating|Dua Lipa|2020;Shallow|Lady Gaga|2018;Lush Life|Zara Larsson|2015;Watermelon Sugar|Harry Styles|2019;Faded|Alan Walker|2015;
Believer|Imagine Dragons|2017;Havana|Camila Cabello|2017;Someone You Loved|Lewis Capaldi|2018;Tattoo|Loreen|2023;Señorita|Shawn Mendes|2019;
Beautiful Things|Benson Boone|2024;Die With A Smile|Lady Gaga|2024;drivers license|Olivia Rodrigo|2021;Birds of a Feather|Billie Eilish|2024;
Don't Start Now|Dua Lipa|2019;Closer|The Chainsmokers|2016;Bones|Imagine Dragons|2022;Stitches|Shawn Mendes|2015;Sorry|Justin Bieber|2015;
Love Yourself|Justin Bieber|2015;7 rings|Ariana Grande|2019;thank u, next|Ariana Grande|2018;Anti-Hero|Taylor Swift|2022;Symphony|Zara Larsson|2017;Symphony|Clean Bandit|2017;
New Rules|Dua Lipa|2017;Thunder|Imagine Dragons|2017;Old Town Road|Lil Nas X|2019;Easy On Me|Adele|2021;good 4 u|Olivia Rodrigo|2021;
Starboy|The Weeknd|2016;Bad Habits|Ed Sheeran|2021;Unholy|Sam Smith|2022;Golden|HUNTR/X|2025;One Dance|Drake|2016;Rockstar|Post Malone|2017;
Hymn For The Weekend|Coldplay|2015;Can't Stop the Feeling|Justin Timberlake|2016;Cheap Thrills|Sia|2016;Lovely|Billie Eilish|2018;
Abracadabra|Lady Gaga|2025;Midnight Sun|Zara Larsson|2025;The Fate of Ophelia|Taylor Swift|2025;Manchild|Sabrina Carpenter|2025;
Please Please Please|Sabrina Carpenter|2024;Taste|Sabrina Carpenter|2024;Beggin'|Måneskin|2017;I Wanna Be Your Slave|Måneskin|2021;
Zitti e buoni|Måneskin|2021;Bara bada bastu|KAJ|2025;Cruel Summer|Taylor Swift|2019;God's Plan|Drake|2018;Sunflower|Post Malone|2018;
Circles|Post Malone|2019;Sucker|Jonas Brothers|2019;Ain't My Fault|Zara Larsson|2016;I Would Like|Zara Larsson|2016;Ruin My Life|Zara Larsson|2018;
Attention|Charlie Puth|2017;Something Just Like This|The Chainsmokers|2017;Before You Go|Lewis Capaldi|2019;Treat You Better|Shawn Mendes|2016;
There's Nothing Holdin' Me Back|Shawn Mendes|2017;Stay|Justin Bieber|2021;Peaches|Justin Bieber|2021;Industry Baby|Lil Nas X|2021;
Montero|Lil Nas X|2021;Save Your Tears|The Weeknd|2020;Can't Feel My Face|The Weeknd|2015;The Hills|The Weeknd|2015;Physical|Dua Lipa|2020;
IDGAF|Dua Lipa|2017;One Kiss|Calvin Harris|2018;Houdini|Dua Lipa|2023;Houdini|Eminem|2024;Training Season|Dua Lipa|2024;Dance the Night|Dua Lipa|2023;
What Was I Made For?|Billie Eilish|2023;Ocean Eyes|Billie Eilish|2015;Everything I Wanted|Billie Eilish|2019;Happier Than Ever|Billie Eilish|2021;
When the Party's Over|Billie Eilish|2018;Wildflower|Billie Eilish|2024;Therefore I Am|Billie Eilish|2020;No Time To Die|Billie Eilish|2020;
vampire|Olivia Rodrigo|2023;deja vu|Olivia Rodrigo|2021;traitor|Olivia Rodrigo|2021;bad idea right?|Olivia Rodrigo|2023;Shivers|Ed Sheeran|2021;
Castle on the Hill|Ed Sheeran|2017;Galway Girl|Ed Sheeran|2017;I Don't Care|Ed Sheeran|2019;Azizam|Ed Sheeran|2025;Sapphire|Ed Sheeran|2025;
Sign of the Times|Harry Styles|2017;Adore You|Harry Styles|2019;Late Night Talking|Harry Styles|2022;Aperture|Harry Styles|2026;
Side to Side|Ariana Grande|2016;No Tears Left to Cry|Ariana Grande|2018;We Can't Be Friends|Ariana Grande|2024;Into You|Ariana Grande|2016;
God is a woman|Ariana Grande|2018;positions|Ariana Grande|2020;yes, and?|Ariana Grande|2024;Look What You Made Me Do|Taylor Swift|2017;
cardigan|Taylor Swift|2020;Fortnight|Taylor Swift|2024;Lover|Taylor Swift|2019;ME!|Taylor Swift|2019;You Need To Calm Down|Taylor Swift|2019;
Karma|Taylor Swift|2022;Lavender Haze|Taylor Swift|2022;willow|Taylor Swift|2020;Opalite|Taylor Swift|2025;Sugar|Maroon 5|2015;Girls Like You|Maroon 5|2017;
Memories|Maroon 5|2019;24K Magic|Bruno Mars|2016;That's What I Like|Bruno Mars|2016;Rain On Me|Lady Gaga|2020;Million Reasons|Lady Gaga|2016;
Always Remember Us This Way|Lady Gaga|2018;Adventure of a Lifetime|Coldplay|2015;My Universe|Coldplay|2021;Higher Power|Coldplay|2021;
Send My Love|Adele|2015;When We Were Young|Adele|2015;Formation|Beyoncé|2016;Texas Hold 'Em|Beyoncé|2024;CUFF IT|Beyoncé|2022;BREAK MY SOUL|Beyoncé|2022;
Work|Rihanna|2016;Love on the Brain|Rihanna|2016;Needed Me|Rihanna|2016;Bitch Better Have My Money|Rihanna|2015;Lift Me Up|Rihanna|2022;
Too Good at Goodbyes|Sam Smith|2017;Writing's On The Wall|Sam Smith|2015;Dancing With A Stranger|Sam Smith|2019;Alone|Alan Walker|2016;
On My Way|Alan Walker|2019;Sing Me To Sleep|Alan Walker|2016;The Spectre|Alan Walker|2017;Darkside|Alan Walker|2018;Without You|Avicii|2017;
SOS|Avicii|2019;For A Better Day|Avicii|2015;Waiting For Love|Avicii|2015;The Nights|Avicii|2014;Wolves|Selena Gomez|2017;Lose You To Love Me|Selena Gomez|2019;
It Ain't Me|Selena Gomez|2017;Calm Down|Selena Gomez|2022;Same Old Love|Selena Gomez|2015;Good For You|Selena Gomez|2015;Midnight Sky|Miley Cyrus|2020;
Used To Be Young|Miley Cyrus|2023;Malibu|Miley Cyrus|2017;Better Now|Post Malone|2018;Congratulations|Post Malone|2016;I Had Some Help|Post Malone|2024;
Hotline Bling|Drake|2015;In My Feelings|Drake|2018;Toosie Slide|Drake|2020;Enemy|Imagine Dragons|2021;Natural|Imagine Dragons|2018;
Whatever It Takes|Imagine Dragons|2017;Bad Liar|Imagine Dragons|2018;Sharks|Imagine Dragons|2022;Eyes Closed|Imagine Dragons|2024;Eyes Closed|Ed Sheeran|2023;
Forget Me|Lewis Capaldi|2022;Bruises|Lewis Capaldi|2017;Wish You The Best|Lewis Capaldi|2023;Don't Let Me Down|The Chainsmokers|2016;Paris|The Chainsmokers|2017;
Roses|The Chainsmokers|2015;I Ain't Worried|OneRepublic|2022;Me Too|Meghan Trainor|2016;Made You Look|Meghan Trainor|2022;No|Meghan Trainor|2016;
How Deep Is Your Love|Calvin Harris|2015;This Is What You Came For|Calvin Harris|2016;Chained To The Rhythm|Katy Perry|2017;Swish Swish|Katy Perry|2017;
Never Really Over|Katy Perry|2019;Woman's World|Katy Perry|2024;What About Us|P!nk|2017;Cover Me In Sunshine|P!nk|2021;Never Gonna Not Dance Again|P!nk|2022;
TRUSTFALL|P!nk|2023;Walk On Water|Eminem|2017;Lucky You|Eminem|2018;Godzilla|Eminem|2020;River|Eminem|2017;The Emptiness Machine|Linkin Park|2024;
Heavy|Linkin Park|2017;Heavy Is the Crown|Linkin Park|2024;Clint Eastwood|Gorillaz|2001;Young Dumb & Broke|Khalid|2017;Waterloo|ABBA|1974;I Still Have Faith In You|ABBA|2021;
Don't Shut Me Down|ABBA|2021;Radio|Rammstein|2019;Deutschland|Rammstein|2019;Ausländer|Rammstein|2019;Hardwired|Metallica|2016;72 Seasons|Metallica|2023;
Lux Æterna|Metallica|2022;The Writing On The Wall|Iron Maiden|2021;Angry|The Rolling Stones|2023;Now And Then|The Beatles|2023;Cold Heart|Elton John|2021;
Chantaje|Shakira|2016;Try Everything|Shakira|2016;Summertime Sadness|Lana Del Rey|2012;Say Yes To Heaven|Lana Del Rey|2023;
Paint The Town Red|Doja Cat|2023;Say So|Doja Cat|2019;Kiss Me More|Doja Cat|2021;Woman|Doja Cat|2021;Good Luck, Babe!|Chappell Roan|2024;
Pink Pony Club|Chappell Roan|2020;HOT TO GO!|Chappell Roan|2023;Lose Control|Teddy Swims|2023;Ordinary|Alex Warren|2025;Messy|Lola Young|2024;
Stargazing|Myles Smith|2024;greedy|Tate McRae|2023;Sports car|Tate McRae|2025;Water|Tyla|2023;Escapism.|RAYE|2022;Too Sweet|Hozier|2024;
Take Me To Church|Hozier|2013;Kill Bill|SZA|2022;About Damn Time|Lizzo|2022;Truth Hurts|Lizzo|2017;Juice|Lizzo|2019;Human|Rag'n'Bone Man|2016;
Shotgun|George Ezra|2018;Paradise|George Ezra|2018;Firestone|Kygo|2014;Stole the Show|Kygo|2015;Higher Love|Kygo|2019;Rockabye|Clean Bandit|2016;
Solo|Clean Bandit|2018;2002|Anne-Marie|2018;FRIENDS|Marshmello|2018;Happier|Marshmello|2018;Alone|Marshmello|2016;Silence|Marshmello|2017;
Lean On|Major Lazer|2015;Cold Water|Major Lazer|2016;Let Me Love You|DJ Snake|2016;Taki Taki|DJ Snake|2018;Mi Gente|J Balvin|2017;
Heat Waves|Glass Animals|2020;Say You Won't Let Go|James Arthur|2016;Another Love|Tom Odell|2012;Sweet but Psycho|Ava Max|2018;Kings & Queens|Ava Max|2020;
Salt|Ava Max|2018;I'm Good|David Guetta|2022;Titanium|David Guetta|2011;Stolen Dance|Milky Chance|2012;Stressed Out|Twenty One Pilots|2015;Ride|Twenty One Pilots|2015;
Heathens|Twenty One Pilots|2016;Without Me|Halsey|2018;I Like It|Cardi B|2018;Bodak Yellow|Cardi B|2017;WAP|Cardi B|2020;Up|Cardi B|2021;
Gangnam Style|PSY|2012;Dynamite|BTS|2020;Butter|BTS|2021;Boy With Luv|BTS|2019;DDU-DU DDU-DU|BLACKPINK|2018;How You Like That|BLACKPINK|2020;
Kill This Love|BLACKPINK|2019;JUMP|BLACKPINK|2025;like JENNIE|Jennie Kim|2025;Not Like Us|Kendrick Lamar|2024;HUMBLE.|Kendrick Lamar|2017;luther|Kendrick Lamar|2024;
Sicko Mode|Travis Scott|2018;Lucid Dreams|Juice WRLD|2018;SAD!|XXXTENTACION|2018;Riptide|Vance Joy|2013;All Falls Down|Alan Walker|2017;
Never Be Like You|Flume|2016;Stay With Me|Sam Smith|2014;Issues|Julia Michaels|2017;Never Enough|Loren Allred|2017;Apple|Charli XCX|2024;360|Charli XCX|2024;
Guess|Charli XCX|2024;Von dutch|Charli XCX|2024;Speed Drive|Charli XCX|2023;Pillowtalk|Zayn Malik|2016;I Don't Wanna Live Forever|Zayn Malik|2016;
Slow Hands|Niall Horan|2017;Strip That Down|Liam Payne|2017;Stay|Zedd|2017;The Middle|Zedd|2018;Bad Romance|Lady Gaga|2009;Training Wheels|Melanie Martinez|2015;
Wrecked|Imagine Dragons|2021;Moral of the Story|Ashe|2019;Undressed|sombr|2025;back to friends|sombr|2024;End of Beginning|Djo|2022;Stick Season|Noah Kahan|2022;
A Bar Song (Tipsy)|Shaboozey|2024;That's So True|Gracie Abrams|2024;I Love You, I'm Sorry|Gracie Abrams|2024;Diet Pepsi|Addison Rae|2024;Anxiety|Doechii|2025;
Gabriela|KATSEYE|2025;Gnarly|KATSEYE|2025;Tears|Sabrina Carpenter|2025;Feather|Sabrina Carpenter|2023;Nonsense|Sabrina Carpenter|2022;Bed Chem|Sabrina Carpenter|2024;
Nobody's Son|Sabrina Carpenter|2025;House Tour|Sabrina Carpenter|2025;DAISIES|Justin Bieber|2025;Yummy|Justin Bieber|2020;What Do You Mean?|Justin Bieber|2015;
Intentions|Justin Bieber|2020;Timeless|The Weeknd|2024;Sao Paulo|The Weeknd|2024;I Feel It Coming|The Weeknd|2016;Call Out My Name|The Weeknd|2018;
Heartless|The Weeknd|2019;Die For You|The Weeknd|2016;Creepin'|The Weeknd|2022;You Love Who You Love|Zara Larsson|2022;End Of Time|Zara Larsson|2022;
Can't Tame Her|Zara Larsson|2023;Never Forget You|Zara Larsson|2015;WOW|Zara Larsson|2018;Talk About Love|Zara Larsson|2021;Crush|Zara Larsson|2025;
Pretty Ugly|Zara Larsson|2025;All the Time|Zara Larsson|2019;Love Me Land|Zara Larsson|2020;Is It Love|Loreen|2023"""
HITIT = [x.split("|") for x in re.sub(r"\n", "", HITIT).split(";")]

MAAT = {"Q145": "brittibiisi", "Q30": "usa-biisi", "Q20": "norja-biisi", "Q183": "saksa-biisi", "Q16": "kanada-biisi",
        "Q408": "australia-biisi", "Q27": "irlanti-biisi", "Q142": "ranska-biisi", "Q38": "italia-biisi"}
# Kaksi maata listalla "ulkomaiset": synnyinmaa tai toinen kansalaisuus, joka ei tee biiseistä sen maan biisejä.
EI_MAATA = {"Avril Lavigne": "Q142", "Vanessa Paradis": "", "Scarlett Johansson": "Q38", "Keanu Reeves": "", "Bryan Adams": "Q145",
            "Kylie Minogue": "Q145", "Mika": "Q30", "Tina Turner": "", "Eric Clapton": "Q30", "Frank Sinatra": "Q38", "Carla Bruni": "Q38",
            "Mylène Farmer": "Q16", "Nicole Kidman": "Q30", "Hans Zimmer": "Q30", "Drake": "Q30", "Slash": "Q145", "Rod Stewart": "",
            "Amy Adams": "Q38", "Colin Firth": "Q38", "Natalie Imbruglia": "Q145", "Michael Bublé": "Q38", "Tim Curry": "Q30",
            "Alanis Morissette": "Q30", "Olivia Newton-John": "", "Paul Anka": "", "Neil Young": "", "Lara Fabian": ""}
TYYLIT = {"rapbiisi": "hiphop", "metallibiisi": "metalli", "punkbiisi": "punk", "reggaebiisi": "reggae", "kantribiisi": "country",
          "hardrockbiisi": "hardrock", "diskobiisi": "disko", "tanssibiisi": "elektroninen", "soulbiisi": "soul",
          "poikabandibiisi": "poikabandit", "tyttobandibiisi": "tyttobandit", "popbiisi": None, "rockbiisi": None, "espanjankielinen": None}
# Kenen kaikki biisit lisätään tyylin listalle. Koneellinen päättely (osuus biiseistä
# jo listalla) kelpaa vain nostoihin: se antaisi Elvikselle diskon ja Paris Hiltonille hard rockin.
VARMAT = {t: {ILMAN(nrm(x)) for x in n.replace("\n", "").split(";")} for t, n in {
    "rapbiisi": """Eminem;50 Cent;Kanye West;Snoop Dogg;Drake;Post Malone;Pitbull;Flo Rida;Macklemore;Tupac Shakur;Nicki Minaj;Dr. Dre;Akon;Jay Z;Cardi B;Ice Cube;
Lil Wayne;Kendrick Lamar;Sean Combs;Wiz Khalifa;The Notorious B.I.G.;XXXTentacion;Coolio;Iggy Azalea;Travis Scott;Lil Nas X;Jack Harlow;Central Cee;Dave;Doechii;
Megan Thee Stallion;Tyler, The Creator;Juice WRLD;Nelly;Ja Rule;Kid Cudi;Future;21 Savage;Tyga;Ludacris;Cypress Hill;The Fugees;Black Eyed Peas;Doja Cat;Queen Latifah;Will Smith""",
    "metallibiisi": """Metallica;Iron Maiden;Rammstein;Slipknot;Black Sabbath;Judas Priest;Megadeth;System of a Down;Lacuna Coil;Slayer;Motörhead;Ozzy Osbourne;Bruce Dickinson;
Korn;Limp Bizkit;Evanescence;Linkin Park;Dream Theater;Avenged Sevenfold;Pantera;Deftones;Sepultura;Mayhem;Dimmu Borgir;Till Lindemann;Tool;In Flames;Sabaton;Ghost;HammerFall;Volbeat;
Disturbed;Five Finger Death Punch;Bring Me The Horizon;Sleep Token;Mötley Crüe;Twisted Sister;Dio;Accept;Helloween;Manowar;W.A.S.P.;Yngwie Malmsteen;Opeth;Arch Enemy;Trivium;
Bullet for My Valentine;Within Temptation;Epica;Mastodon""",
    "hardrockbiisi": """AC/DC;Guns N' Roses;Bon Jovi;Led Zeppelin;Kiss;Europe;Deep Purple;Aerosmith;Alice Cooper;Scorpions;Black Sabbath;Ozzy Osbourne;Motörhead;Slash;Van Halen;
Def Leppard;Uriah Heep;Whitesnake;Mötley Crüe;Twisted Sister;Cinderella;Poison;Skid Row;Extreme;Mr. Big;Rainbow;Dio;ZZ Top;Foreigner;Nickelback;Survivor;Journey;Accept;W.A.S.P.""",
    "punkbiisi": "Sex Pistols;The Clash;Ramones;Green Day;blink-182;The Offspring;Sum 41;Rancid;Bad Religion;NOFX;Simple Plan;Good Charlotte;Millencolin",
    "reggaebiisi": "Bob Marley;Sean Paul", "espanjankielinen": "Juanes;Karol G;Maluma;Bad Bunny;J Balvin;Rosalía",
    "kantribiisi": """Dolly Parton;Johnny Cash;Kenny Rogers;Shania Twain;Hank Williams;Willie Nelson;Kris Kristofferson;Reba McEntire;John Denver;Carrie Underwood;Morgan Wallen;Luke Combs;
Chris Stapleton;Zach Bryan;Kacey Musgraves;Shaboozey""",
    "diskobiisi": "Donna Summer;Bee Gees;Boney M.;Village People;Chic;Gloria Gaynor;Modern Talking;Baccara;Kool & The Gang;Earth, Wind & Fire",
    "tanssibiisi": """Avicii;Basshunter;Calvin Harris;Alan Walker;The Chainsmokers;Daft Punk;Scooter;Ace of Base;Aqua;David Guetta;Depeche Mode;The Prodigy;Jean-Michel Jarre;Moby;Martin Garrix;
Kraftwerk;Pet Shop Boys;Kygo;Clean Bandit;Rudimental;Jonas Blue;Robin Schulz;Felix Jaehn;Tiësto;Marshmello;Major Lazer;DJ Snake;Swedish House Mafia;Axwell /\\ Ingrosso;Galantis;Kungs;
Lost Frequencies;Sigala;Joel Corry;Fred again..;Disclosure;Icona Pop;Eiffel 65;Gigi D'Agostino;Vengaboys;Dr. Alban;E-Type;Haddaway;Culture Beat;Snap!;La Bouche;2 Unlimited;Corona;DJ BoBo;
Cascada;Inna;Edward Maya;September;Alcazar;Zedd;Flume;Mr. President;Fatboy Slim;The Chemical Brothers;Bob Sinclar;Armin van Buuren;Skrillex;Hardwell;Martin Solveig;Faithless;Gala;Robyn;
Lady Gaga;Dua Lipa;Kylie Minogue;Zara Larsson;Black Eyed Peas""",
    "soulbiisi": """Whitney Houston;Amy Winehouse;Rihanna;Beyoncé;Mariah Carey;Bruno Mars;The Weeknd;Destiny's Child;Aretha Franklin;Tina Turner;Ray Charles;Janet Jackson;Alicia Keys;Prince;
Stevie Wonder;James Brown;R. Kelly;Nina Simone;Diana Ross;Usher;Marvin Gaye;Chris Brown;Aaliyah;Lionel Richie;Jennifer Hudson;Etta James;Kelly Rowland;SZA;RAYE;Frank Ocean;John Legend;Ne-Yo;
TLC;Khalid;Michael Jackson;The Jackson 5;Lizzo;Jason Derulo;Teddy Swims""",
    "poikabandibiisi": "One Direction;Backstreet Boys;*NSYNC;Jonas Brothers;Take That;Westlife;Boyzone;Blue;5 Seconds of Summer;BTS;EXO;Stray Kids",
    "tyttobandibiisi": "Spice Girls;The Pussycat Dolls;Destiny's Child;Blackpink;Twice;Girls' Generation;Red Velvet;Little Mix;Fifth Harmony;TLC;Sugababes;KATSEYE;Bananarama"}.items()}
EI_ROCKIA = {ILMAN(nrm(x)) for x in """Bing Crosby;Will Smith;Shakira;Billie Eilish;Dua Lipa;One Direction;Enrique Iglesias;Shawn Mendes;Demi Lovato;Scarlett Johansson;Noemi;Ella Fitzgerald;
Miriam Makeba;Natalia Oreiro;Julie Andrews;Ricky Martin;Joséphine Baker;Kesha;Teresa Teng;William Shatner;Leonard Nimoy;Lisa Gerrard;Ellie Goulding;Rosé;Loreen;Bella Thorne;Lily Allen;
Hailee Steinfeld;Kenny Rogers;Shania Twain;Laura Pausini;Bette Midler;Miranda Cosgrove;Lionel Richie;Michelle Pfeiffer;Julio Iglesias;Zendaya;Lindsay Lohan;Zac Efron;Hilary Duff;Kelly Clarkson;
Hugh Jackman;Adriano Celentano;Jamie Foxx;Gwen Stefani;Nick Jonas;Vanessa Paradis;Alexander Rybak;Lorde;Zayn Malik;Lewis Capaldi;Paris Hilton;Yoko Ono;Carpenters;Björk;Katy Perry;Miley Cyrus""".replace("\n", "").split(";")}
YLEISET = ["perinne-biisit-ulk", "perinne-ulk-nainen", "perinne-ulk-mies", "perinne-ulk-yhtye", "uudet-kirjain-ulk", "uudet-kaksisanaa-ulk"]
# Uran alusta asti Deezerissä: julkaisuvuosi on luotettava, joten biisit saa merkitä vuosikymmeneen.
UUDET = {nrm(x) for x in """Billie Eilish;Olivia Rodrigo;Sabrina Carpenter;Dua Lipa;Harry Styles;Zara Larsson;Post Malone;Shawn Mendes;Alan Walker;
Lewis Capaldi;Måneskin;Meghan Trainor;The Chainsmokers;Sam Smith;Ariana Grande;The Weeknd;Imagine Dragons;Ed Sheeran""".replace("\n", "").split(";")}

ROSKA = re.compile(r"\b(intro|outro|skit|interlude|medley|karaoke|playback|instrumental|potpourri|commentary|megamix|trailer|voice ?(memo|note)|"
                   r"track by track|interview|rehearsal|a ?cappella|acapella|spoken|speech|dialogue|session|backing track|vip|dub|bpm|reprise|overture|"
                   r"main titles?|end (credits|titles)|soundcheck|ringtone|mixed|songbook|bonus (track|beats))\b|\b(re)?mix(es|ed)?$|remix|\blive (at|from|in the|on|version)\b|^live$|\bband intro|"
                   r"pt\.? ?[2-9]|part [2-9]|\bvol\b|^track \d|^untitled|\((live|demo)|- live|\bedit$|\bversion$|\bdemo$", re.I)
VERSIO = re.compile(r"\blive\b|remix|karaoke|instrumental|demo|commentary|medley|cappella|interview|sped|slowed|voice|session|take \d|outtake|rehearsal|tribute", re.I)
KLASSINEN = re.compile(r"\bop\. ?\d|\bno\. ?\d+ in\b|\b(sonata|concerto|symphony no|movement|suite)\b|\bBWV\b|: (I|II|III|IV|V)\b|\bact (1|2|3|I|II|III)\b", re.I)
EI_ALAOTSIKKO = re.compile(r"feat|ft\.|with |from |live|version|mix|remaster|edit|taylor|bonus|demo|theme|soundtrack|duet|vault|mono|stereo|deluxe|acoustic|\d{4}|explicit|"
                           r"repeat|interlude|prod|vol|pt|part|instrumental|single|original|radio|cover|album|session|sing|digital|bzrp", re.I)


# Deezerin suosio on tämän hetken: joulun alla joulubiisit ovat jokaisen kärjessä.
JOULU = re.compile(r"christmas|x-?mas|santa|sleigh|jingle|silent night|holy night|no[eë]l\b|rudolph|reindeer|snow|drummer boy|winter wonder|winter things|"
                   r"holiday|merry|merriest|bethlehem|herald|mistletoe|frosty|navidad|deck the hall|joy to the world|ave maria|chestnuts|fairytale of|"
                   r"wonderful (life|time of)|\bmanger|away in a|auld lang|grinch|nutcracker|yule|bells\b|adeste|faithful|underneath the tree|under the tree|little drummer|god rest", re.I)


def joulua(raita):
    return bool(JOULU.search(raita.get("title") or "") or JOULU.search((raita.get("album") or {}).get("title") or ""))


def biisi(raita):
    """(näyttönimi, avaimet) tai None. Alaotsikko "(This Time for Africa)" jää nimeen."""
    t = (raita.get("title_short") or raita.get("title") or "").strip()
    if VERSIO.search(raita.get("title_version") or "") or VERSIO.search(" ".join(re.findall(r"[\(\[](.*?)[\)\]]", raita.get("title") or ""))):
        return None
    osat = re.findall(r"\s*[\(\[](.*?)[\)\]]", t)
    ilman = re.sub(r"\s*[\(\[].*?[\)\]]\s*", " ", t).replace("\u00a0", " ")
    ilman = re.sub(r"\s+(\+ .*|\+|with [A-Z]{2,}.*)$", "", ilman)
    ilman = re.sub(r"\s+[-–/]\s+.*$", "", ilman).strip(" -–*\"")
    ilman = re.sub(r"\s+(feat|ft|featuring)\b\.? .*$", "", ilman, flags=re.I)
    k = nrm(ilman)
    if not k or ROSKA.search(ilman) or KLASSINEN.search(t) or len(ilman) > 60 or "/" in ilman or ": " in ilman or re.search(r"[^\x00-\u024f\u2010-\u2030]", ilman):
        return None
    if k.isdigit() and len(k) < 2:
        return None
    koko = re.sub(r"\s+[-–/]\s+.*$", "", t).strip(" -–*\"")
    nayta = koko if osat and not any(EI_ALAOTSIKKO.search(o) for o in osat) and len(koko) <= 60 and not ROSKA.search(koko) else ilman
    if nayta.islower() and len(nayta) > 3:
        nayta = nayta[0].upper() + nayta[1:]
    return nayta, {ILMAN(k), ILMAN(nrm(nayta))} - {""}


def tiivis(k):
    k = re.sub(r"\bpart\b", "pt", ILMAN(k)).replace("ing ", "in ")
    return re.sub(r"(in)g$", r"\1", k).replace(" ", "")


class Lista:
    """Pelin lista: rakennetut rivit ja raaka suosio (ennen tasaisen kärjen korjausta), jota korjaukset käyttävät."""
    def __init__(self, lid, raaka):
        self.lid, self.rivit = lid, D.pelin_lista(lid)
        self.al, self.oma, self.tii = {}, {}, set()
        for i, r in enumerate(self.rivit):
            for a in r["al"]:
                self.al.setdefault(ILMAN(a), i)
                self.tii.add(tiivis(a))
            self.oma.setdefault(ILMAN(nrm(r["nimi"])), i)
        raaka = raaka or {nrm(r["nimi"]): r["pop"] for r in self.rivit}
        self.raaka = raaka
        self.jarj = sorted(raaka.values(), reverse=True)

    def sija(self, avaimet):
        s = [d[k] for k in avaimet for d in (self.oma, self.al) if k in d]
        return min(s) if s else None

    def on(self, avaimet):
        return any(k in self.al or tiivis(k) in self.tii for k in avaimet)

    def s(self, sija):
        return round(self.jarj[max(0, min(int(sija), len(self.jarj) - 1))], 4)


def raakalistat(tarvitaan):
    """Keruiden ja muiden korjausten suosioluvut samassa järjestyksessä kuin tee_peli.py ne lukee."""
    ulos = {}
    for p in sorted((D.HAK / "data" / "kerays").glob("*.json")):
        for lid, rivit in json.loads(p.read_text())["listat"].items():
            if lid in tarvitaan and lid not in ulos:
                m = ulos[lid] = {}
                for r in rivit:
                    k = nrm(r.get("n", ""))
                    if k and r.get("s", 0) > 0:
                        m[k] = max(m.get(k, 0), float(r["s"]))
    for p in sorted((D.HAK / "data" / "korjaukset").glob("*.json")):
        if p.name >= ULOS.name:
            break
        d = json.loads(p.read_text())
        for lid, m in ulos.items():
            j = sorted(m.values(), reverse=True)
            for x in d.get("lisaa", {}).get(lid, []):
                k = nrm(x["n"])
                if k and k not in m:
                    m[k] = float(x.get("s") or j[min(x.get("sijalle", len(j) // 2), len(j) - 1)])
            for n, s in d.get("suosio", {}).get(lid, {}).items():
                if nrm(n) in m:
                    m[nrm(n)] = float(s)
            for n in d.get("pois", {}).get(lid, []):
                m.pop(nrm(n), None)
    return ulos


def biisit(a, valinta):
    """[(nimi, avaimet, rank, sija kärjessä tai None, vuosi tai None)]"""
    _, e, top, _ = valinta
    aid, ulos, nahty = e["id"], [], {}
    omat = [(r, i) for i, r in enumerate(top)]
    if len(top) < 20:
        h = [r for r in D.raitahaku(DNIMI.get(nrm(a["nimi"]), a["nimi"]), vain_muisti=True) if r.get("artist", {}).get("id") == aid]
        omat = [(r, i) for i, r in enumerate(sorted(top + h, key=lambda r: -r.get("rank", 0)))]
    else:
        idt = {r["id"] for r in top}
        for r in D.hae(raitapolku(a["nimi"]), vain_muisti=True).get("data", []):
            if r.get("artist", {}).get("id") == aid and r["id"] not in idt:
                omat.append((r, sum(x.get("rank", 0) > r.get("rank", 0) for x in top) - 0.5))
        omat.sort(key=lambda x: x[1])
    # joulubiisit kärjen perään, muiden sijat tiiviisti
    omat = [x for x in omat if not joulua(x[0])] + [x for x in omat if joulua(x[0])]
    muita = sum(not joulua(r) for r, _ in omat)
    omat = [(r, i if i < muita else max(i, 45)) for i, (r, _) in enumerate(omat)]
    pvm = {}
    if a["q"]:
        al, sinkut = levyt(aid, vain_muisti=True)
        kaikki = D.hae(f"artist/{aid}/albums?limit=100", vain_muisti=True).get("data", [])
        pvm = {x["id"]: x.get("release_date", "") for x in kaikki}
        for x in al:
            for r in D.hae(f"album/{x['id']}/tracks?limit=100", vain_muisti=True).get("data", []):
                if r.get("artist", {}).get("id") == aid:
                    omat.append(({**r, "album": {"id": x["id"]}}, None))
        for x in sinkut:
            if not KOKOELMA.search(re.sub(r"[\(\[].*?[\)\]]", "", x["title"])) and not re.search(r"\b(ep|e\.p\.)\b|, |\+|spotify|apple music|/|:", x["title"], re.I):
                omat.append(({"title": x["title"], "title_short": x["title"], "album": {"id": x["id"]}, "rank": 0}, None))
    for r, i in omat:
        b = biisi(r)
        if not b:
            continue
        v = (pvm.get(r["album"]["id"]) or "")[:4]
        v = int(v) if v.isdigit() and int(v) > 1950 else None
        vanha = next((nahty[k] for k in b[1] if k in nahty), None)
        if vanha is not None:
            x = ulos[vanha]
            ulos[vanha] = (x[0], x[1] | b[1], max(x[2], r.get("rank", 0)), x[3], min((y for y in (x[4], v) if y), default=None))
        else:
            ulos.append((b[0], b[1], r.get("rank", 0), i, v))
        for k in b[1]:
            nahty.setdefault(k, vanha if vanha is not None else len(ulos) - 1)
    return ulos


def pns(X, y):
    """Pienimmän neliösumman sovitus ilman numpya."""
    n = len(X[0])
    A = [[sum(x[i] * x[j] for x in X) for j in range(n)] + [sum(x[i] * v for x, v in zip(X, y))] for i in range(n)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(A[r][i]))
        A[i], A[p] = A[p], A[i]
        A[i] = [v / A[i][i] for v in A[i]]
        for r in range(n):
            if r != i:
                A[r] = [v - A[r][i] * w for v, w in zip(A[r], A[i])]
    return [r[n] for r in A]


def piirteet(sija, i, rk):
    return [1, math.log(sija + 5), math.log(i + 2), rk / 1e6]


def tee():
    kysymykset = json.loads((D.PELI / "kysymykset.json").read_text())["kysymykset"]
    ulkom = [f"ulkom-{x}" for x in [*MAAT.values(), *TYYLIT] if any(q["l"] == f"ulkom-{x}" for q in kysymykset)]
    qlistat = [a["q"]["l"] for a in ARTISTIT if a["q"]]
    nimilistat = ["nimet-biisit", "nimet2-biisit"]
    raaka = raakalistat({*YLEISET, *ulkom, *qlistat, *nimilistat, "hitit-biisit"})
    L = {lid: Lista(lid, raaka.get(lid)) for lid in [*YLEISET, *ulkom, *qlistat, *nimilistat, "hitit-biisit"]}
    P = L["perinne-biisit-ulk"]
    # Mitä muut korjaukset ovat poistaneet (väärät vastaukset ja tagit), sitä ei tuoda takaisin.
    poistetut, poistetut_tagit = collections.defaultdict(set), collections.defaultdict(set)
    for polku in (D.HAK / "data" / "korjaukset").glob("*.json"):
        if polku.name != ULOS.name:
            d = json.loads(polku.read_text())
            for lid, nimet in d.get("pois", {}).items():
                poistetut[lid] |= {nrm(n) for n in nimet}
            for lid, x in d.get("tagi_pois", {}).items():
                for n, tagit in x.items():
                    poistetut_tagit[lid, nrm(n)] |= set(tagit)
    lisaa, suosio, tagita = (collections.defaultdict(dict) for _ in range(3))
    raportti, nostot, lasku = [], [], collections.Counter()

    # Artistit ja biisit
    valitut = []
    for sija, a in enumerate(ARTISTIT):
        v = valitse(a, vain_muisti=True)
        if not v or not v[3]:
            raportti.append((a["nimi"], "ei löydy"))
            continue
        fanit = v[1].get("nb_fan", 0)
        if v[0] < (4 if a["q"] else 3) and fanit < 150000 or v[0] < 0.08 * v[3] and fanit < 100000:
            if ILMAN(nrm(a["nimi"])) in OMAT and fanit >= 1000:
                valitut.append((a, v, biisit(a, v)))
                continue
            raportti.append((a["nimi"], f"osumia {v[0]}/{v[3]}, faneja {fanit}"))
            continue
        bs = biisit(a, v)
        # hitti, jota Deezerin listoilla ei ole mutta joka on jo artistin omalla listalla
        for n, art, vuosi in HITIT:
            k = ILMAN(nrm(n))
            if ILMAN(nrm(art)) == ILMAN(nrm(a["nimi"])) and (a["q"] and k in L[a["q"]["l"]].al or any(k in L[x].oma for x in YLEISET + ["hitit-biisit"])) and not any(k in b[1] for b in bs):
                bs.append((n, {k}, 0, 10, int(vuosi)))
        valitut.append((a, v, bs))

    # Artistin tunnettuus: sija listalla ulkomaiset
    ulk = {}
    for i, r in enumerate(D.pelin_lista("ulkomaiset")):
        for k in r["al"] | {nrm(r["nimi"])}:
            ulk.setdefault(ILMAN(k), i)
    tunnettu = lambda a: min(ulk.get(ILMAN(nrm(a["nimi"])), 700), 700)

    def malli(lista, joukko):
        X, y = [], []
        for a, _, bs in joukko:
            for n, av, rk, i, _ in bs:
                if i is not None and i < 60:
                    s = next((lista.oma[k] for k in av if k in lista.oma), None)
                    if s is not None:
                        X.append(piirteet(tunnettu(a), i, rk)); y.append(math.log(s + 3))
        return pns(X, y) if len(X) > 60 else None

    def ennuste(m, lista, a, i, rk):
        if not m:
            return int(len(lista.rivit) * 0.3)
        return max(15, min(int(math.exp(sum(p * q for p, q in zip(m, piirteet(tunnettu(a), i, rk))))), int(len(lista.rivit) * 0.7)))

    # Hittien sija yleisillä listoilla käsin annetusta järjestyksestä
    hitti = {}
    for i, (n, art, vuosi) in enumerate(HITIT):
        hitti[(ILMAN(nrm(art)), ILMAN(nrm(n)))] = (i, int(vuosi), n)
    osuneet = set()

    # Mihin listoihin artisti kuuluu
    kuuluu, vahvat = {}, {}
    tyylialiakset = {t: D.aliakset(D.pelin_lista(f"tyylit-artistit-{k}")) for t, k in TYYLIT.items() if k}
    for a, v, bs in valitut:
        k = ILMAN(nrm(a["nimi"]))
        lt = ["perinne-biisit-ulk"] if a["tagit"] is not None else []
        if a["tagit"] is None:
            kuuluu[a["nimi"]] = []
            continue
        lt += [f"perinne-ulk-{t}" for t in ("nainen", "mies", "yhtye") if t in a["tagit"]]
        maat = [t for t in a["tagit"] if t in MAAT and EI_MAATA.get(a["nimi"]) != t]
        lt += [f"ulkom-{MAAT[t]}" for t in maat]
        # tuntomerkkinä monisanaiset nimet: yksisanaisia on listoilla sattumalta
        omat = [av for n, av, _, i, _ in bs if i is not None and i < 50 and len(n.split()) >= 2 and P.on(av)]
        for t in TYYLIT:
            lid = f"ulkom-{t}"
            if lid not in L or len(omat) < 4:
                continue
            osuus = sum(L[lid].on(av) for av in omat) / len(omat)
            on = TYYLIT[t] and any(ILMAN(x) == k for x in tyylialiakset[t])
            if osuus >= (0.35 if on else 0.65 if t in ("popbiisi", "rockbiisi") else 0.6 if TYYLIT[t] is None else 0.7):
                lt.append(lid)
        muu = {t for t in ("rapbiisi", "tanssibiisi", "soulbiisi", "kantribiisi", "diskobiisi") if k in VARMAT[t]}
        varma = {f"ulkom-{t}" for t in TYYLIT if k in VARMAT.get(t, ())}
        lt += [x for x in sorted(varma) if x not in lt and x in L]
        if "ulkom-popbiisi" in lt and k not in VARMAT["rapbiisi"] | VARMAT["metallibiisi"]:
            varma.add("ulkom-popbiisi")
        if {"ulkom-metallibiisi", "ulkom-hardrockbiisi", "ulkom-punkbiisi"} & varma or "ulkom-rockbiisi" in lt and not muu and k not in EI_ROCKIA:
            varma.add("ulkom-rockbiisi")
            lt = [*dict.fromkeys([*lt, "ulkom-rockbiisi"])]
        kuuluu[a["nimi"]] = lt
        vahvat[a["nimi"]] = {x for x in lt if x in varma or x.startswith("perinne-") or x[6:] in MAAT.values()}

    mallit = {lid: malli(L[lid], [x for x in valitut if lid in kuuluu[x[0]["nimi"]] or lid.startswith("uudet-")]) for lid in [*YLEISET, *ulkom]}
    kirjaimet = {q["e"].get("a") for q in kysymykset if q["l"] == "uudet-kirjain-ulk"}

    def lisays(lid, n, av, sija, tagit=None, artisti=None):
        """Uusi rivi, tai olemassa olevan nosto, jos se on selvästi liian kaukana."""
        if artisti and lid.startswith("ulkom-") and lid not in vahvat[artisti]:
            return
        k = nrm(n)
        tagit = sorted(set(tagit or []) - poistetut_tagit[lid, k])
        if k in poistetut[lid]:
            return
        r = lisaa[lid].get(k)
        if r:
            r["sijalle"] = min(r["sijalle"], sija)
            r["t"] = sorted({*r.get("t", []), *(tagit or [])})
            return
        alaotsikko = [x for x in av if x != ILMAN(k)]
        lisaa[lid][k] = {"n": n, "sijalle": sija, "t": sorted(tagit or []), **({"a": alaotsikko} if alaotsikko else {})}
        lasku[lid] += 1

    # 1. Artistin oma lista
    for a, v, bs in valitut:
        if not a["q"]:
            continue
        lista = L[a["q"]["l"]]
        m = len(lista.rivit)
        for n, av, rk, i, vuosi in bs:
            h = next((hitti[(ILMAN(nrm(a["nimi"])), k)] for k in av if (ILMAN(nrm(a["nimi"])), k) in hitti), None)
            sija = lista.sija(av)
            if sija is None and not lista.on(av):
                lisays(a["q"]["l"], n, av, 12 if h else 12 + int(1.5 * i) if i is not None else int(m * (0.65 if rk > 250000 else 0.8)))
            elif sija is not None and i is not None:
                tavoite = 14 + 2 * i if i < 15 else None
                if h:
                    tavoite = 12
                if tavoite and sija > (20 if h else 2.2 * tavoite + 10):
                    nimi = lista.rivit[sija]["nimi"]
                    if ILMAN(nrm(nimi)) in av:
                        suosio[a["q"]["l"]][nimi] = lista.s(tavoite)
                        nostot.append((a["nimi"], nimi, sija + 1, "->", tavoite + 1))

    # 2. Yleiset listat
    # Käsin järjestetty kärki (12) artistin omalta listalta kertoo, mitkä ovat isoimmat hitit.
    karki12 = {a["nimi"]: {k: j for j, r in enumerate(L[a["q"]["l"]].rivit[:12]) for k in r["al"] | {nrm(r["nimi"])}} for a, _, _ in valitut if a["q"]}
    omat_biisit = {}
    H = L["hitit-biisit"]
    vuosikymmen = {d: [i for i, r in enumerate(H.rivit) if f"ulko-{d}" in r["tagit"]] for d in range(1950, 2030, 10)}
    for a, v, bs in valitut:
        ak = ILMAN(nrm(a["nimi"]))
        if not kuuluu[a["nimi"]]:
            continue
        for n, av, rk, i, vuosi in bs:
            h = next((hitti[(ak, k)] for k in av if (ak, k) in hitti), None)
            if h:
                osuneet.add((ak, ILMAN(nrm(h[2]))))
            if i is None and not h:
                # albumiraita: vain artistin omalle listalle ja yleiseen hännille
                kohde = ["perinne-biisit-ulk", *[x for x in kuuluu[a["nimi"]] if x.startswith("perinne-ulk-")]]
            else:
                kohde = [*kuuluu[a["nimi"]]]
            k = ILMAN(nrm(n))
            if k[0] in kirjaimet:
                kohde.append("uudet-kirjain-ulk")
            if len(re.findall(r"[^\W_]+(?:['’.&-][^\W_]+)*", re.sub(r"\s*[\(\[].*?[\)\]]", "", n))) == 2:
                kohde.append("uudet-kaksisanaa-ulk")
            j = min((karki12[a["nimi"]][x] for x in av if x in karki12[a["nimi"]]), default=None) if a["q"] else None
            for lid in kohde:
                lista = L[lid]
                p = ennuste(mallit[lid], lista, a, i, rk) if i is not None else int(len(lista.rivit) * 0.75)
                if h:
                    # pienellä listalla hitti on kärjessä, isolla muiden vuosikymmenten hittien lomassa
                    p = min(p, 20 + int(h[0] * (1.6 if len(lista.rivit) > 12000 else 0.8)))
                karjessa = h is not None
                if j is not None:
                    iso = lid in ("perinne-biisit-ulk", "ulkom-popbiisi", "ulkom-usa-biisi", "ulkom-rockbiisi", "uudet-kirjain-ulk")
                    p, karjessa = min(p, int((60 + 45 * j + 3 * tunnettu(a)) * (1 if iso else 0.6))), True
                tagit = ["ulk", *[t for t in ("mies", "nainen", "yhtye") if t in a["tagit"]], *(["ruotsi"] if "Q34" in a["tagit"] else [])] if lid == "perinne-biisit-ulk" else []
                sija = lista.sija(av)
                oma = next((lista.oma[x] for x in av if x in lista.oma), None)
                if sija is None:
                    if not lista.on(av):
                        lisays(lid, n, av, p, tagit, a["nimi"])
                    continue
                rivi = lista.rivit[sija]
                if tagit and "ruotsi" in tagit and oma is not None and "ruotsi" not in lista.rivit[oma]["tagit"] and i is not None and (i < 5 or oma > 0.4 * p):
                    tagita[lid][lista.rivit[oma]["nimi"]] = ["ruotsi", "ulk"]
                # selvästi liian kaukana: vain hitit ja tunnettujen artistien ykkösbiisit
                raja = 2 * p + 40 if h else 2.5 * p + 100 if karjessa else 6 * p + 400 if i is not None and i < 6 and tunnettu(a) < 250 else None
                if raja and sija > raja:
                    if oma is None:
                        if karjessa or len(k.split()) > 1:
                            lisays(lid, n, av, p, tagit, a["nimi"])
                    else:
                        x = lista.rivit[oma]["nimi"]
                        s = lista.s(p)
                        if s > suosio[lid].get(x, 0):
                            suosio[lid][x] = s
                            if lid in ("perinne-biisit-ulk", "perinne-ulk-nainen", "perinne-ulk-mies", "perinne-ulk-yhtye"):
                                nostot.append((a["nimi"], x, lid, oma + 1, "->", p + 1))
            if i is not None:
                omat_biisit.setdefault(k, (n, av, i, h, ennuste(mallit["perinne-biisit-ulk"], P, a, i, rk) / len(P.rivit)))
            # vuosikymmen
            vv = h[1] if h else vuosi if ak in UUDET and i is not None and vuosi and vuosi >= 2012 else None
            if vv:
                d = vv // 10 * 10
                t = ["ulko", f"ulko-{d}", f"v-{d}"]
                oma = next((H.oma[x] for x in av if x in H.oma), None)
                paikka = 10 + int(h[0] * 0.45) if h else 150 + 12 * i + tunnettu(a) // 2
                sija = vuosikymmen[d][min(paikka, len(vuosikymmen[d]) - 1)]
                if oma is None:
                    lisays("hitit-biisit", n, av, sija, t)
                else:
                    r = H.rivit[oma]
                    if f"ulko-{d}" not in r["tagit"]:
                        tagita["hitit-biisit"][r["nimi"]] = t
                    if h and oma > 2 * sija + 40:
                        suosio["hitit-biisit"][r["nimi"]] = H.s(sija)

    # 3. "Biisi, jonka nimessä on ...": sama tagitus kuin keruissa
    import biisinimet as b1
    import biisinimet2 as b2
    fikaup = re.compile(r"(?!x)x")
    for lid, f in (("nimet-biisit", lambda n: b1.tagit(n, {}, {}, set(), set(), fikaup, False)), ("nimet2-biisit", lambda n: b2.tagit(n, False, True))):
        kaytossa = {t for q in kysymykset if q["l"] == lid for ryhma in q["e"].get("t", []) for t in ryhma}
        for k, (n, av, i, h, osuus) in omat_biisit.items():
            if (i < 40 or h) and not L[lid].on(av):
                t = sorted(set(f(n)) & kaytossa)
                if t:
                    lisays(lid, n, av, 60 + h[0] if h else int(len(L[lid].rivit) * min(0.6, osuus * 1.4)), t)

    for lid, d in tagita.items():
        for nimi, t in d.items():
            t = sorted(set(t) - poistetut_tagit[lid, nrm(nimi)])
            if not t:
                continue
            if nrm(nimi) not in lisaa[lid]:
                lisaa[lid][nrm(nimi)] = {"n": nimi, "sijalle": len(L[lid].rivit) - 1, "t": t}
    for lid in lisaa:       # tyhjät tagit pois
        for r in lisaa[lid].values():
            if not r.get("t"):
                r.pop("t", None)
    ulos = {"lisaa": {lid: sorted(d.values(), key=lambda r: (r["sijalle"], nrm(r["n"]))) for lid, d in sorted(lisaa.items())},
            "suosio": {lid: d for lid, d in sorted(suosio.items()) if d}}
    ULOS.write_text(json.dumps(ulos, ensure_ascii=False, indent=0) + "\n")
    print("artisteja", len(valitut), "ohitettu", raportti)
    print("lisäyksiä", sum(lasku.values()), "joista kysymysten omille listoille", sum(lasku[x] for x in qlistat), dict(lasku.most_common(45)))
    print("suosio", {k: len(v) for k, v in ulos["suosio"].items()}, "tagit", {k: len(v) for k, v in tagita.items()})
    print("hittejä ilman osumaa:", ["|".join(h[:2]) for h in HITIT if (ILMAN(nrm(h[1])), ILMAN(nrm(h[0]))) not in osuneet])
    return {"valitut": valitut, "L": L, "kuuluu": kuuluu, "nostot": nostot, "ulos": ulos, "mallit": mallit}


if __name__ == "__main__" and "tee" in sys.argv:
    tee()
