"""Levyjahdin täydennys: tunnettujen ulkomaisten artistien 60 suosituinta biisiä Deezeristä.

    python3 kerays/yf3-ulkomaiset.py hae    (verkosta valimuisti/yf3/deezer.sqlite, jatkaa kesken jäänyttä)
    python3 kerays/yf3-ulkomaiset.py tee    (välimuistista data/korjaukset/yf3-ulkomaiset.json)

Artistit: kerays/yf3-artistit.txt (laji, maa, tyylit, tuttuus Suomessa 1-3).
"""
import collections, json, math, re, sqlite3, sys, threading, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HAK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HAK))
from nimet import nrm  # noqa: E402

VM = HAK / "valimuisti" / "yf3"
kanta = sqlite3.connect(VM / "deezer.sqlite", check_same_thread=False)
kanta.execute("CREATE TABLE IF NOT EXISTS vm (polku TEXT PRIMARY KEY, data TEXT)")
vanha = sqlite3.connect(f"file:{HAK / 'valimuisti' / 'deezer.sqlite'}?mode=ro", uri=True, check_same_thread=False)
lukko = threading.Lock()
seuraava = [0.0]


def hae(polku, verkko=True):
    with lukko:
        for k in (kanta, vanha):
            r = k.execute("SELECT data FROM vm WHERE polku = ?", (polku,)).fetchone()
            if r:
                return json.loads(r[0])
    for yritys in range(5 if verkko else 0):
        with lukko:
            nyt = time.time()
            odota = max(0, seuraava[0] - nyt)
            seuraava[0] = max(nyt, seuraava[0]) + 0.115
        time.sleep(odota)
        try:
            with urllib.request.urlopen(urllib.request.Request("https://api.deezer.com/" + polku,
                                        headers={"User-Agent": "music-quiz-data/1.0"}), timeout=20) as v:
                d = json.load(v)
        except Exception:
            time.sleep(2 * (yritys + 1))
            continue
        if (d.get("error") or {}).get("code") == 4:
            time.sleep(3)
            continue
        with lukko:
            kanta.execute("INSERT OR REPLACE INTO vm VALUES (?, ?)", (polku, json.dumps(d, ensure_ascii=False)))
            kanta.commit()
        return d
    return {}


def ilman(n):
    return re.sub(r"^the ", "", n)


def artistit():
    ulos, nahty, otsikko = [], set(), None
    for rivi in (HAK / "kerays" / "yf3-artistit.txt").read_text().splitlines():
        if not rivi.strip() or rivi.startswith("#"):
            continue
        paa, nimet = rivi.split(": ", 1)
        laji, maa, tyylit, taso = paa.split()
        for n in nimet.split("|"):
            k = ilman(nrm(n))
            if re.search(r" (XX|US|UK|SE|CA|DE|AU|NO)$", n) or k in nahty:
                continue
            nahty.add(k)
            ulos.append({"nimi": n, "laji": laji, "maa": maa, "tyylit": set(tyylit), "taso": int(taso)})
    return sorted(ulos, key=lambda a: a["taso"])


def haku(nimi):
    return "search/artist?" + urllib.parse.urlencode({"q": nimi, "limit": 15})


TUNNUS = {"korn": 1327, "cat stevens": 282417, "bigbang": 65209, "rose": 126335112, "kaj": 420616442, "corona": 40}
DNIMI = {"bob marley": "Bob Marley & The Wailers", "2pac": "2Pac"}


def ehdokkaat(a, verkko):
    a = {**a, "nimi": DNIMI.get(ilman(nrm(a["nimi"])), a["nimi"])}
    k = ilman(nrm(a["nimi"]))
    if k in TUNNUS:
        return [{"id": TUNNUS[k], "nb_fan": 10 ** 6}]
    e = [x for x in hae(haku(a["nimi"]), verkko).get("data", []) if ilman(nrm(x["name"])) == k]
    e.sort(key=lambda x: -x.get("nb_fan", 0))
    return [x for x in e if x["nb_fan"] >= 0.05 * e[0]["nb_fan"]][:2]


def top(aid, verkko):
    d = hae(f"artist/{aid}/top?limit=100", False)
    return (d.get("data") or hae(f"artist/{aid}/top?limit=60", verkko).get("data") or [])[:60]


def nouda(a):
    e = ehdokkaat(a, True)
    return None if e and [top(x["id"], True) for x in e] else a["nimi"]


if __name__ == "__main__" and "hae" in sys.argv:
    A, t0, ei = artistit(), time.time(), []
    print("artisteja", len(A), flush=True)
    with ThreadPoolExecutor(6) as p:
        for i, x in enumerate(p.map(nouda, A), 1):
            if x:
                ei.append(x)
            if i % 100 == 0:
                print(i, round(time.time() - t0), "s", flush=True)
    print("ei löytynyt:", "|".join(ei))
    print("valmis", flush=True)


# ---------------------------------------------------------------- vertailu peliin

ROSKA = re.compile(r"\b(intro|outro|skit|interlude|medley|karaoke|playback|instrumental|potpourri|commentary|megamix|trailer|voice ?(memo|note)|"
                   r"track by track|interview|rehearsal|a ?cappella|acapella|spoken|speech|dialogue|session|backing track|vip|dub|bpm|reprise|overture|"
                   r"main titles?|end (credits|titles)|soundcheck|ringtone|mixed|songbook|bonus (track|beats))\b|\b(re)?mix(es|ed)?$|remix|\blive (at|from|in the|on|version)\b|^live$|\bband intro|"
                   r"pt\.? ?[2-9]|part [2-9]|\bvol\b|^track \d|^untitled|\((live|demo)|- live|\bedit$|\bversion$|\bdemo$", re.I)
VERSIO = re.compile(r"\blive\b|remix|karaoke|instrumental|demo|commentary|medley|cappella|interview|sped|slowed|voice|session|take \d|outtake|rehearsal|tribute", re.I)
KLASSINEN = re.compile(r"\bop\. ?\d|\bno\. ?\d+ in\b|\b(sonata|concerto|symphony no|movement|suite)\b|\bBWV\b|: (I|II|III|IV|V)\b|\bact (1|2|3|I|II|III)\b", re.I)
EI_ALAOTSIKKO = re.compile(r"feat|ft\.|^con |with |from |live|version|mix|remaster|edit|taylor|bonus|demo|theme|soundtrack|duet|vault|mono|stereo|deluxe|acoustic|\d{4}|explicit|"
                           r"repeat|interlude|prod|re-?record|restrung|slowed|sped|acoustic|orig|rework|remake|bootleg|dub|bonus|unplugged|anthem|exclusive|club|extended|edition|reimagined|voc|vol|pt|part|instrumental|single|original|radio|cover|album|session|sing|digital|bzrp", re.I)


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
    lyh = re.sub(r"\s*[\(\[].*?[\)\]]\s*", " ", t).replace("\u00a0", " ")
    lyh = re.sub(r"\s+(\+ .*|\+|with [A-Z]{2,}.*)$", "", lyh)
    lyh = re.sub(r"\s+[-–/]\s+.*$", "", lyh).strip(" -–*\"")
    lyh = re.sub(r"\s+(feat|ft|featuring)\b\.? .*$", "", lyh, flags=re.I)
    k = nrm(lyh)
    if not k or ROSKA.search(lyh) or KLASSINEN.search(t) or len(lyh) > 60 or "/" in lyh or ": " in lyh or re.search(r"[^\x00-\u024f\u2010-\u2030]", lyh):
        return None
    if k.isdigit() and len(k) < 2:
        return None
    koko = re.sub(r"\s+[-–/]\s+.*$", "", t).strip(" -–*\"")
    lyh = VERSIOLISA.sub("", lyh) or lyh
    koko = VERSIOLISA.sub("", koko) or koko
    k = nrm(lyh)
    if ROSKA.search(lyh) or not k or EI_NIMIA.search(k) or re.search(r"\bn\*|\bkkk\b|n\*+[ag]|\bnr\b", lyh, re.I) and "Paris" not in lyh:
        return None
    nayta = koko if osat and not any(EI_ALAOTSIKKO.search(o) for o in osat) and len(koko) <= 60 and not ROSKA.search(koko) else lyh
    if nayta.islower() and len(nayta) > 3:
        nayta = nayta[0].upper() + nayta[1:]
    return nayta, {ilman(k), ilman(nrm(nayta))} - {""}



PELI = HAK / "valimuisti" / "peli2"
ULOS = HAK / "data" / "korjaukset" / "yf3-ulkomaiset.json"
LAJI = {"y": "yhtye", "n": "nainen", "m": "mies"}
# Tyylit artisteittain, kun ryhmän yhteinen tyyli ei ole oikein: tyylit|artistit ("-" = ei mitään).
TYYLIT = {}
for _t, _n in {
    "P": "Teddy Swims|Alex Warren|Benson Boone|Milli Vanilli|Bad Boys Blue|Los del Rio|Los Del Río|Las Ketchup|Laid Back|Vaya Con Dios|t.A.T.u.|Air Supply|Savage Garden|"
         "Jason Mraz|Stephen Sanchez|Christopher Cross|Michael Bolton|Gavin DeGraw|a-ha|Donkeyboy|Ylvis|Sheppard|Opus|Ricchi e Poveri|Matia Bazar|Lukas Graham|Matisyahu|Royel Otis",
    "K": "Noah Kahan|Hozier|Neil Young|Randy Newman|Paul Weller|Billy Idol|Joe Cocker|Chris Rea|George Harrison|Ringo Starr|Robert Plant|Mick Jagger|Freddie Mercury|Gary Moore|Morrissey|"
         "Liam Gallagher|Noel Gallagher's High Flying Birds|Elvis Costello|Adam Ant|Jake Bugg|Sam Fender|Yungblud|Peter Frampton|Steve Winwood|David Gilmour|Roger Waters|Rory Gallagher|"
         "Nick Cave & The Bad Seeds|Udo Lindenberg|Marius Müller-Westernhagen|Peter Maffay|Vasco Rossi|Ligabue|Tom Cochrane|Robbie Robertson|Bryan Adams|Pat Benatar|Patti Smith|Joan Jett|"
         "Janis Joplin|Melissa Etheridge|Stevie Nicks|PJ Harvey|Alanis Morissette|Avril Lavigne|Sheryl Crow|Die Ärzte|Die Toten Hosen|Spider Murphy Gang|Puhdys|Karat|BAP|Kraftklub|"
         "Fury in the Slaughterhouse|Alannah Myles|Gianna Nannini|Nina Hagen|Johnny Hallyday|Magnus Uggla|Ulf Lundell|Jerry Williams|Pugh Rogefeldt|Jimi Hendrix",
    "-": "Muddy Waters|B.B. King|Howlin' Wolf|John Lee Hooker|Robert Johnson|Ry Cooder|Elliott Smith|Sufjan Stevens|Bon Iver|Outlandish|Die Antwoord|The Dubliners|Clannad|Mercedes Sosa|"
         "Violeta Parra|Cesária Évora|Miriam Makeba|Angélique Kidjo|Oum Kalthoum|Fairuz|Amália Rodrigues|Mariza|Astrud Gilberto|Gal Costa|Elis Regina|Marlene Dietrich|Hildegard Knef|"
         "Juliette Gréco|Fela Kuti|Youssou N'Dour|Salif Keita|Hugh Masekela|Manu Dibango|Ali Farka Touré|Nusrat Fateh Ali Khan|Kitaro|João Gilberto|Antônio Carlos Jobim|Caetano Veloso|"
         "Gilberto Gil|Idan Raichel|Vladimir Vysotsky|Bulat Okudzhava|Ladysmith Black Mambazo|Kassav'|Jacob Collier|Leningrad|DakhaBrakha|Evert Taube|Cornelis Vreeswijk|Sven-Bertil Taube|"
         "Povel Ramel|Lee Hazlewood|James Last|Fausto Papetti|Mike Oldfield|Lindsey Stirling|Monica Zetterlund|Ella Fitzgerald|Billie Holiday|Louis Armstrong|Diana Krall|Loreena McKennitt|"
         "Al Jarreau|George Benson|Nick Drake|Heinz Rühmann|Georges Brassens|Jacques Brel|Rachid Taha|Khaled|Cheb Mami|Johnny Clegg|Eartha Kitt|Fabrizio De André|Paolo Conte|"
         "Godspeed You! Black Emperor|Philipp Poisel|Santiano|Mory Kanté|Matisyahu|Tangerine Dream|Can|Enigma|Dave Matthews Band|Secret Garden|Mahalia Jackson|Seu Jorge|Jorge Ben Jor|Vangelis|Yanni",
    "T": "Röyksopp|Air|Daft Punk|Datarock|PNAU|RÜFÜS DU SOL|Empire of the Sun|Skinny Puppy|Justice|Cassius|Modjo|Stardust|Klingande|Ofenbach|Nouvelle Vague X|Pendulum|Cheat Codes|Cash Cash",
    "D": "Cerrone|Giorgio Moroder|Ottawan|Patrick Hernandez|Eruption|Arabesque|Silver Convention|Goombay Dance Band|Dschinghis Khan|Baccara|The Weather Girls",
    "R": "Connor Price|bbno$|Tory Lanez|Nav|Kardinal Offishall|Tom MacDonald|k-os|Drake|MC Solaar|Gims|Petter|Timbuktu|Einár|Markoolio|Little Simz|Die Fantastischen Vier|Fettes Brot|"
         "SDP|01099|Shirin David|Badmómzjay|Nura|Cro|Punjabi MC|Iggy Azalea|Tommy Cash|Hov1 X|N-Dubz|Black Eyed Peas|Macklemore|M.I.A.|Preston Pablo",
    "C": "Hank Snow|Colter Wall|Stompin' Tom Connors|Shania Twain|Josh Ross|Keith Urban|Aaron Goodvin|Jill Johnson|Anne Murray",
    "M": "Annihilator|Voivod|Cryptopsy|Spiritbox|Strapping Young Lad|Protest the Hero|Anvil|Devin Townsend|Doro|Bruce Dickinson|Till Lindemann|Evanescence|Ozzy Osbourne",
    "S": "Daniel Caesar|PARTYNEXTDOOR|Sade|Seal|Joss Stone|H.E.R.|Victoria Monét|Cassie|Tinashe|Normani|Jorja Smith|Emeli Sandé|Craig David|Lisa Stansfield|Des'ree|Heather Small|"
         "Whitney Houston|Mariah Carey|Lionel Richie|Stevie Wonder|Ray Charles|Barry White|Prince|Michael Jackson|John Legend|Ne-Yo|Sam Cooke|Ben E. King|Khalid|Lizzo|Raye|The Weeknd|"
         "Destiny's Child|Natalie Cole|Billy Ocean|Imagination|Hot Chocolate|Joy Denalane|Xavier Naidoo|Silk Sonic|Gnarls Barkley|The Platters|The Drifters",
    "G": "Dawn Penn|Marcia Griffiths|Althea & Donna|Millie Small|Lady Saw|Spice|Koffee|Shenseea|Alaine|Diana King|UB40|Magic!|Snow|Eddy Grant X",
    "E": "Rocío Jurado|Ana Mena|Aitana|Bebe|Amaia Montero|Thalía|Paulina Rubio|Julieta Venegas|Natalia Lafourcade|Karol G|TINI|Emilia Mernes|Nathy Peluso|María Becerra|Nicki Nicole|Natti Natasha|"
         "Rosalía|Edurne|Ana Belén|Belinda|Danna Paola|RBD|Aventura|CNCO|Maná|Reik|Mecano|Soda Stereo|Héroes del Silencio|La Oreja de Van Gogh|Grupo Frontera|Fuerza Regida|Eslabon Armado|"
         "Calle 13|Sin Bandera|Bomba Estéreo|Aterciopelados|Orishas|Buena Vista Social Club|Mercedes Sosa|Violeta Parra|Celia Cruz|Julio Iglesias|Luis Fonsi",
}.items():
    for _x in _n.split("|"):
        if not _x.endswith(" X"):
            TYYLIT.setdefault(ilman(nrm(_x)), set()).update(set(_t) - {"-"})
LISAKSI = {"P": "Whitney Houston|Mariah Carey|Lionel Richie|Stevie Wonder|Prince|Michael Jackson|John Legend|Ne-Yo|Khalid|Lizzo|Raye|The Weeknd|Destiny's Child|Billy Ocean|Hot Chocolate|Imagination|Craig David|"
           "Lisa Stansfield|Des'ree|Seal|Sade|Joss Stone|Bryan Adams|Alanis Morissette|Avril Lavigne|Sheryl Crow|Stevie Nicks|Pat Benatar|Black Eyed Peas|Macklemore|Hozier|Noah Kahan|Shania Twain|Michael Bolton|"
           "Goombay Dance Band|Dschinghis Khan|Baccara|Arabesque|Ottawan|Snow|UB40|Magic!|Ana Mena|Aitana|Thalía|Paulina Rubio|TINI|Danna Paola|Luis Fonsi|Julio Iglesias|Rosalía|Karol G|CNCO|RBD|"
           "Freddie Mercury|Joe Cocker|Chris Rea|George Harrison|Magnus Uggla|Udo Lindenberg|Elton John|Air|Cash Cash|Cheat Codes|Diana King|Emeli Sandé|Jorja Smith|Anne Murray|Iggy Azalea",
           "K": "Evanescence|Ozzy Osbourne|Bruce Dickinson|Doro"}
B_YHT = """Backstreet Boys|*NSYNC|New Kids on the Block|98 Degrees|Hanson|Jonas Brothers|One Direction|Take That|East 17|Five|Blue|Westlife|Boyzone|The Wanted|JLS|Big Time Rush|Why Don't We|PRETTYMUCH|
Boyz II Men|New Edition|CNCO|Us5|The Moffatts|B4-4|FO&O|BTS|EXO|Stray Kids|SEVENTEEN|ENHYPEN|TOMORROW X TOGETHER|ATEEZ|NCT 127|BIGBANG|Super Junior|SHINee|The Vamps|McFly|Busted|Overground"""
Y_YHT = """Spice Girls|All Saints|Atomic Kitten|Sugababes|Girls Aloud|Little Mix|FLO|Mis-Teeq|Eternal|Destiny's Child|TLC|En Vogue|SWV|The Pussycat Dolls|Fifth Harmony|KATSEYE|HUNTR/X|3LW|Danity Kane|
Xscape|The Supremes|The Ronettes|The Shirelles|The Shangri-Las|The Crystals|Bananarama|No Angels|Monrose|Queensberry|Tic Tac Toe|B*Witched|Wilson Phillips|The Pointer Sisters|Arabesque|Luv'|
BLACKPINK|2NE1|TWICE|Red Velvet|Girls' Generation|aespa|NewJeans|LE SSERAFIM|IVE|(G)I-DLE|ITZY|BABYMONSTER|MAMAMOO|ILLIT|The Three Degrees|Martha Reeves & The Vandellas|The Marvelettes"""
LISTA = {"R": "ulkom-rapbiisi", "M": "ulkom-metallibiisi", "H": "ulkom-hardrockbiisi", "K": "ulkom-rockbiisi", "P": "ulkom-popbiisi", "T": "ulkom-tanssibiisi", "D": "ulkom-diskobiisi",
         "G": "ulkom-reggaebiisi", "C": "ulkom-kantribiisi", "S": "ulkom-soulbiisi", "B": "ulkom-poikabandibiisi", "Y": "ulkom-tyttobandibiisi", "E": "ulkom-espanjankielinen", "U": "teema-eurodance-biisi"}
MAA = {"gb": "ulkom-brittibiisi", "us": "ulkom-usa-biisi", "de": "ulkom-saksa-biisi", "ca": "ulkom-kanada-biisi"}
for _k, _s in ({"B": B_YHT, "Y": Y_YHT} | LISAKSI).items():
    LISAKSI[_k] = {ilman(nrm(x)) for x in _s.replace("\n", "").split("|")}
# Koko tuotanto ennen vuotta 1970.
VANHAT = {ilman(nrm(x)) for x in """The Beatles|Buddy Holly|Buddy Holly & The Crickets|Eddie Cochran|Ritchie Valens|Nat King Cole|Patsy Cline|Sam Cooke|Otis Redding|The Shirelles|Judy Garland|Billie Holiday|
Hank Williams|Robert Johnson|Jim Reeves|Johnny Horton|Bill Haley & His Comets|The Yardbirds|Cream|Small Faces|The Shangri-Las|The Crystals|The Chordettes|Marilyn Monroe|Mario Lanza|Lefty X|
Jimmie Rodgers X|Édith Piaf|The Ronettes X|Johnny Burnette""".replace("\n", "").split("|")}
BEATLES_70 = {nrm(x) for x in "Let It Be|Now And Then|Free As A Bird|Real Love|The Long And Winding Road|Two Of Us|I Me Mine|Dig A Pony|Dig It|Maggie Mae|I've Got A Feeling|One After 909|For You Blue|Get Back|Across the Universe".split("|")} - {"get back"}
KIRJ_YHT = set("skmtphal")
ERIKSEEN = set("bcdwirngf")
E_SANAT = set("the you my me of and in on to is it love your for with we be night baby girl boy one time up down all no".split()) - {"no", "me"}
RAJA = {1: 60, 2: 30, 3: 15}


VERSIOLISA = re.compile(r"(?<! of)\s+(['’]\d\d|(?<!of )(?<!in )20[12]\d|\d\.0)$", re.I)
EI_NIMIA = re.compile(r"\bnigg|horst wessel|hohe nacht der|\bhitler")
PAKKO = {nrm(x) for x in "America|Eazy-E|6ix9ine|Karat|Pur|Höhner|Juli|SDP|LaFee|Clueso|Death|Peaches|Trio|Poppy|Live|Down|Eternal|Sailor|Yazz|ROSÉ|BIGBANG|Snow|Cat Stevens|Bob Marley|Immortal|Gala|Elisa|Metric|Stardust|Indochine|Triggerfinger|Maná|Kaoma|CNCO|RBD|Mo-Do|Luv'|Gasolin'|Go_A|DeLillos|Maywood|Nephew|Mew|Kashmir|Spagna|Trooper|Giorgia|Milva|Bebe|Opus|Wanda|Crowbar|Mariza|Noa".split("|")}
DEMOTE = {nrm(x) for x in """Love Is A Compass|STRANGER THAN HEAVEN|Coming Home|Snowman|Underneath the Tree""".split("|")}
# Samannimisiä artisteja voi olla monta: näiltä vaaditaan enemmän tuttuja biisejä.
MONITULKINTAISET = {nrm(x) for x in """Style|Freestyle|Gemini|Agnes|Emilia|Black|V|RM|MK|Example|Max|Air|Live|Space|Free|Culture|Fabian|Anders|Christopher|Emma|Elisa|Olly|Nemo|JJ|Dana|Dave|Ash|Them|Focus|Jet|Five|Blue|Steps|
James|Yes|Asia|Bush|Mud|Sailor|Triumph|Default|Hazell|Mario|Lloyd|Joy|Lio|Mina|Giorgia|Milva|Bebe|Chanel|Belinda|Selena|Spice|Rain|Xavi|Feid|Raphael|Pooh|Pur|Can|Trio|Juli|Opus|Wanda|Rex|Loft|Dune|Fragma|
Activ|Datura|Savage|Pupo|Drupi|Nek|Blanco|Ultimo|Falco|Feder|Down|Death|Tesla|Slaughter|Warrant|Boston|America|Bread|Hole|Lit|Heart|Kansas|Chicago|Berlin|Starship|Labelle|Tweet|Eve|Monica|Brandy|Cassie|Willow|
Gayle|Melanie|Poppy|Fletcher|Hardy|Ernest|Common|Nas|Logic|NF|Future|Mase|Mims|JID|Redman|Nav|Snow|Lights|Peaches|Feist|Metric|Saga|Helix|Crowbar|Moist|Trooper|Medina|Dagny|Jain|Noa|Dara|Doda|Ceca|Margaret|
Mariza|Alexia|Minelli|Sanah|Alaine|Protoje|Patrice|Gentleman|Soja|Third World|Capella|Interactive|Intermission|666|Pharao|Sasha|Nicole|Alexandra|Nico|Loona|Casper|Luciano|Samra|Cro|Clueso|Waylon|Milow|Adamo|Fisher|
Regard|Kungs|Goose|Noisia|Telex|Yello|Sabrina|Gala|Spagna|Angelo|Vader|Avatar|Atrocity|Obscura|Sodom|Accept|Emperor|Immortal|Angra|TNT|Loudness|Kino|DDT|Mew|Nephew|Kashmir|Phoenix|Indochine|Kensington|
Triggerfinger|Texas|Eternal|Black Lace|Imagination|Sade|FLO|Griff|Foxes|Mabel|Celeste|Lulu|Gabrielle|Yazz|Dido|Duffy|Birdy|Aurora|Sigrid|Dotter|Mariette|September|Laleh|Felicia|Titiyo|Darin|Petter|Orup|Harpo|Tusse""".replace("\n", "").split("|")}


def asu(k):
    """Kirjoitusasuista riippumaton avain: wanna = want to, in' = ing, u = you."""
    k = re.sub(r"\b(\w{2,})in\b", r"\1ing", ilman(k))
    for a, b in (("wanna", "want to"), ("gonna", "going to"), ("gotta", "got to"), ("cuz", "because"), ("cause", "because"), ("coz", "because"), ("u", "you"), ("ya", "you"), ("ur", "your"),
                 ("til", "till"), ("until", "till"), ("tonite", "tonight"), ("nite", "night"), ("part", "pt"), ("em", "them"), ("luv", "love"), ("ok", "okay"), ("im", "i am"), ("dont", "do not")):
        k = re.sub(rf"\b{a}\b", b, k)
    return k.replace(" ", "")


def muodot(nimi):
    """Biisin nimen muut tavalliset kirjoitusasut aliaksiksi."""
    n, ulos = nimi.replace("’", "'"), set()
    for a, b in ((r"\bwanna\b", "want to"), (r"\bgonna\b", "going to"), (r"\bgotta\b", "got to"), (r"\bwant to\b", "wanna"), (r"\bgoing to\b", "gonna"), (r"\bgot to\b", "gotta"),
                 (r"(\w{3,})in'(?!\w)", r"\1ing"), (r"\b'?cause\b", "because"), (r"\bcuz\b", "because"), (r"\bU\b", "you"), (r"\b'til\b|\btil\b", "until"), (r"\btonite\b", "tonight"), (r"\bluv\b", "love")):
        for m in [n, *ulos]:
            x = re.sub(a, b, m, flags=0 if "U" in a else re.I)
            if x != m:
                ulos.add(x)
    if "*" in n:        # tähdillä sensuroitu nimi: pelaaja kirjoittaa sanan auki
        x = re.sub(r"\bf\*+(c?k)", "fuck", re.sub(r"\bs\*+t\b", "shit", re.sub(r"\bb\*+c?h\b", "bitch", n, flags=re.I), flags=re.I), flags=re.I).replace("Ni**as", "Niggas")
        ulos |= {x, x.replace("kin'", "king")} - {n}
    return {nrm(x) for x in ulos} - {nrm(nimi)}


class Lista:
    def __init__(self, lid):
        rivit = {}
        for t in (sorted((PELI / lid).glob("*.json")) if (PELI / lid).is_dir() else [PELI / f"{lid}.json"]):
            for alias, tunnus, nimi, pop, tagit in json.loads(t.read_text()):
                rivit.setdefault(tunnus, {"nimi": nimi, "pop": pop, "tagit": tagit.split(), "al": set()})["al"].add(alias)
        self.rivit = sorted(rivit.values(), key=lambda r: -r["pop"])
        self.oma, self.al, self.asut = {}, {}, {}
        for i, r in enumerate(self.rivit):
            r["i"] = i
            self.oma.setdefault(ilman(nrm(r["nimi"])), r)
            for a in {*r["al"], nrm(r["nimi"])}:
                self.al.setdefault(ilman(a), r)
                self.asut.setdefault(asu(a), r)

    def rivi(self, avaimet):
        for d, f in ((self.oma, str), (self.al, str), (self.asut, asu)):
            for k in avaimet:
                if f(k) in d:
                    return d[f(k)]


def raakalistat(tarvitaan):
    """Keruiden ja korjausten suosioluvut samassa järjestyksessä kuin tee_peli.py ne lukee ennen tätä tiedostoa."""
    ulos = {}
    for p in sorted((HAK / "data" / "kerays").glob("*.json")):
        for lid, rivit in json.loads(p.read_text()).get("listat", {}).items():
            if lid in tarvitaan and lid not in ulos:
                m = ulos[lid] = {}
                for r in rivit:
                    k = nrm(r.get("n", ""))
                    if k and r.get("s", 0) > 0:
                        m[k] = max(m.get(k, 0), float(r["s"]))
    for p in sorted((HAK / "data" / "korjaukset").glob("*.json")):
        if p.name >= "yf":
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


def tutut():
    """kerays/yf3-tutut.txt: biisit, jotka tavallinen suomalainen tuntee -> [(nimi, laji, maa, tyylit)]"""
    ulos = []
    for rivi in (HAK / "kerays" / "yf3-tutut.txt").read_text().splitlines():
        if "|" in rivi:
            paa, b = rivi.split("|")
            laji, maa, ty = paa.split()
            ulos += [(x.strip(), laji, maa, set(ty)) for x in b.split(";")]
    return ulos


def b_dem(o):
    return any(k in DEMOTE for k in o["k"]) or JOULU.search(o["n"])


def kokoa():
    """Kaikki biisit: avain -> tiedot, ja artistit joita ei tunnistettu."""
    perinne = {l: Lista(f"perinne-ulk-{n}") for l, n in LAJI.items()}
    ohi, ulos = [], []
    for a in artistit():
        k = ilman(nrm(a["nimi"]))
        t = TYYLIT[k] if k in TYYLIT else set(a["tyylit"])
        t = t | {x for x, s in LISAKSI.items() if k in s}
        paras = None
        for e in ehdokkaat(a, False):
            raidat = top(e["id"], False)
            nahty, omat = set(), []
            for r in [x for x in raidat if not joulua(x)] + [x for x in raidat if joulua(x)]:
                b = biisi(r)
                if not b or b[1] & nahty:
                    continue
                nahty |= b[1]
                omat.append({"n": b[0], "k": b[1], "rank": r.get("rank", 0) * (.3 if joulua(r) else 1), "oma": (r.get("artist") or {}).get("id") == e["id"]})
            osuu = sum(bool(perinne[a["laji"]].rivi(o["k"])) for o in omat if max(map(len, o["k"])) > 5)
            if not paras or osuu > paras[0]:
                paras = (osuu, omat, e)
        tunn = k in {nrm(x) for x in ("Bob Marley",)} or (0 if len(a["nimi"]) > 8 or " " in a["nimi"] else 1)
        if nrm(a["nimi"]) in PAKKO:
            tunn = 0
        elif nrm(a["nimi"]) in {"black", "loft", "alexandra", "nicole", "akcent", "kino", "emma", "sabrina", "dana", "chanel", "nate dogg"}:
            tunn = 10 ** 6
        raja = min(6, max(3, len(paras[1]) // 4)) if paras and nrm(a["nimi"]) in MONITULKINTAISET - PAKKO else tunn
        if not paras or not paras[1] or paras[0] < raja:
            ohi.append(f"{a['nimi']} {paras[0] if paras else '-'}/{len(paras[1]) if paras else 0}")
            continue
        for i, o in enumerate(paras[1][:RAJA[a["taso"]]]):
            if a["taso"] > 1 and o["rank"] < 200000 and i > 7:
                continue
            tuttuus = {1: 1.0, 2: 0, 3: -.2}[a["taso"]] - (1.1 if t == {"E"} else 0) - (.6 if a["maa"] == "us" and a["taso"] == 2 and t & set("CR") else 0) - (.5 if a["maa"] == "de" and a["taso"] == 2 else 0) \
                - (.6 if a["maa"] == "xx" and a["taso"] == 2 else 0) + (.5 if a["maa"] == "se" else 0) - (.5 if a["maa"] == "us" and a["taso"] == 2 and t & set("SM") else 0)
            ulos.append({**o, "a": a["nimi"], "laji": a["laji"], "maa": a["maa"], "t": t, "taso": a["taso"], "vanha": k in VANHAT,
                         "p": 3 * o["rank"] / 1e6 + tuttuus - .42 * math.log2(1 + i) - (3 if b_dem(o) else 0)})
    return ulos, ohi


KASIN = HAK / "kerays" / "yf3-vuodet.txt"      # nimi|vuosi: puuttuvat hitit, joiden ensijulkaisuvuosi on varma


def tee():
    biisit, ohi = kokoa()
    # Käsin luetellut tutut: nostetaan kerätyn biisin arviota, ja jos biisi ei ole keruussa, lisätään se.
    keratyt = collections.defaultdict(list)
    for b in biisit:
        for k in b["k"]:
            keratyt[asu(k), b["laji"]].append(b)
    for nimi, laji, maa, ty in tutut():
        n = nrm(nimi)
        lyh = nrm(re.sub(r"\s*[\(\[].*?[\)\]]", " ", nimi)) or n
        ty = ty - {"T"} if maa == "xx" and "P" in ty else ty
        osumat = [b for k in (n, lyh) for b in keratyt.get((asu(k), laji), []) if maa == b["maa"] and (ty & b["t"] or b["taso"] == 1)]
        osumat = sorted({id(b): b for b in osumat}.values(), key=lambda b: -b["p"])[:1]
        for b in osumat:
            b["p"] = max(b["p"] + .5, 2.6)
            b["tuttu"] = b["oma"] = True
            if not (ty == {"P"} and b["t"] & set("KHM")):
                b["t"] = b["t"] | ty
            if n.startswith("the ") and not nrm(b["n"]).startswith("the "):
                b["the"] = nimi
        if not osumat:
            nayta = nimi[0].upper() + nimi[1:]
            biisit.append({"n": nayta, "k": {ilman(n), ilman(lyh)}, "rank": 0, "oma": True, "a": "käsin", "laji": laji, "maa": maa, "t": ty | ({"K"} if ty & set("HM") else set()), "taso": 1, "vanha": False, "p": 2.6, "tuttu": True})
    D = {"suosio": collections.defaultdict(dict), "lisaa": collections.defaultdict(list), "alias": collections.defaultdict(dict)}
    kohteet = collections.defaultdict(list)
    for b in biisit:
        n = nrm(b["n"])
        lyh = nrm(re.sub(r"\s*[\(\[].*?[\)\]]", " ", b["n"])) or n
        for m in {n, ilman(n), nrm(b.get("the") or n)}:
            if m[:1] in KIRJ_YHT:
                kohteet["uudet-kirjain-ulk"].append(b)
                break
        for c in {n[:1], ilman(n)[:1]} & ERIKSEEN:
            kohteet[f"s8-biisi-ulk-{c}"].append(b)
        if len(n.split()) == 2:
            kohteet["uudet-kaksisanaa-ulk"].append(b)
        if b["vanha"] and n not in BEATLES_70 and "demo" not in n:
            kohteet["uudet-vanha-ulk"].append(b)
        kohteet["hitit"].append(b)
        if not b["oma"]:
            continue
        kohteet["perinne-ulk-" + LAJI[b["laji"]]].append(b)
        if b["maa"] == "se":
            kohteet["perinne-biisit-ulk"].append(b)
        if b["maa"] in MAA:
            kohteet[MAA[b["maa"]]].append(b)
        for t in b["t"]:
            if t == "E" and set(lyh.split()) & E_SANAT:
                continue
            kohteet[LISTA[t]].append(b)
            if t in "HM" and "K" not in b["t"]:
                kohteet[LISTA["K"]].append(b)
    puuttuvat = {}
    nostot = collections.defaultdict(list)
    R = raakalistat(set(kohteet))
    for lid, bs in kohteet.items():
        L = Lista("hitit-biisit" if lid == "hitit" else lid)
        paras = {}
        for b in bs:
            for k in b["k"]:
                if k not in paras or paras[k]["p"] < b["p"]:
                    paras[k] = b
        jono = sorted({id(b): b for b in paras.values()}.values(), key=lambda b: -b["p"])
        sija, otetut, the_nimet = 0, {}, {nrm(r["nimi"]) for r in L.rivit}
        for b in jono:
            r = L.rivi(b["k"])
            if r and lid == "uudet-kirjain-ulk" and b.get("tuttu") and nrm(b.get("the") or b["n"]).startswith("the ") and not nrm(r["nimi"]).startswith("the ") \
                    and nrm(b.get("the") or b["n"]) not in the_nimet:
                the_nimet.add(nrm(b.get("the") or b["n"]))
                D["lisaa"][lid].append({"n": b.get("the") or b["n"], "sijalle": max(sija, 45), "_k": set(b["k"]), "_b": b})
                sija += 1
                continue
            if r and lid == "perinne-biisit-ulk" and "ruotsi" not in r["tagit"] and not r.get("ruotsi"):
                r["ruotsi"] = 1
                D["lisaa"][lid].append({"n": r["nimi"], "sijalle": max(sija, 45), "t": ["ruotsi"], "_k": set(), "_b": b})
            if r:
                sija += 1
                tav = max(int(sija * (1 if b.get("tuttu") else 1.6)), 42)
                if lid in R and (b.get("tuttu") or b["taso"] == 1 and b["p"] > 2.3 or b["p"] > 2.9) and b["p"] > 1.9 and r["i"] > 1.8 * tav + 30 and not r.get("nostettu"):
                    r["nostettu"] = 1
                    raaka = R[lid]["_"] if "_" in R[lid] else R[lid].setdefault("_", sorted(R[lid].values(), reverse=True))
                    if nrm(r["nimi"]) in R[lid]:
                        D["suosio"][lid][r["nimi"]] = round(raaka[tav] * (1 - 1e-7 * (r["i"] % 97)), 5)
                        nostot[lid].append((r["i"], tav, r["nimi"], b["a"]))
                if lid == "hitit":
                    continue
                uudet = {k for k in b["k"] if k not in L.al and len(k) > 2}
                if b["taso"] == 1 or b["p"] > 1.2:
                    uudet |= {m for m in muodot(r["nimi"]) if ilman(m) not in L.al}
                if uudet:
                    x = D["alias"][lid].setdefault(r["nimi"], [])
                    x += sorted(uudet - set(x))
                    for u in uudet:
                        L.al.setdefault(ilman(u), r)
                continue
            avain = next((asu(k) for k in b["k"] if asu(k) in otetut), None)
            if avain:
                otetut[avain]["_k"] |= b["k"]
                continue
            sija += 1
            x = {"n": b["n"], "sijalle": max(sija, (45 if b.get("tuttu") else 90 if b["taso"] == 1 else 200) if len(L.rivit) > 3000 else 25 if b.get("tuttu") else 80), "_k": set(b["k"]) | muodot(b["n"]), "_b": b}
            if lid == "perinne-biisit-ulk":
                x["t"] = ["ruotsi", "ulk", LAJI[b["laji"]]]
            for k in b["k"]:
                otetut[asu(k)] = x
            D["lisaa"][lid].append(x)
        puuttuvat[lid] = [(x["sijalle"], x["n"], x["_b"]["a"], bool(x["_b"].get("tuttu")), x["_b"].get("rank"), x["_b"]["taso"], x["_b"]["p"]) for x in D["lisaa"][lid]]
        omat_nimet = {ilman(nrm(x["n"])) for x in D["lisaa"][lid]}
        for x in D["lisaa"][lid]:
            a = sorted(k for k in x.pop("_k") if k != nrm(x["n"]) and ilman(k) != ilman(nrm(x["n"])) and k not in L.oma and k not in omat_nimet)
            if a:
                x["a"] = a
            x.pop("_b")
    D["lisaa"].pop("hitit", None)
    if KASIN.exists():
        hitit = Lista("hitit-biisit")
        for rivi in KASIN.read_text().splitlines():
            if "|" in rivi:
                if hitit.rivi({ilman(nrm(rivi.split("|")[0]))}):
                    print("on jo hitit-listalla:", rivi)
                    continue
                n, v, s = (rivi.split("|") + ["900"])[:3]
                vk = int(v) // 10 * 10
                D["lisaa"]["hitit-biisit"].append({"n": n, "sijalle": int(s), "t": sorted(["ulko", f"ulko-{vk}", f"v-{vk}"]), **({"a": sorted(muodot(n))} if muodot(n) else {})})
    ULOS.write_text(json.dumps({k: {l: v for l, v in d.items() if v} for k, d in D.items()}, ensure_ascii=False, indent=0))
    json.loads(ULOS.read_text())
    (VM / "puuttuvat.json").write_text(json.dumps(puuttuvat, ensure_ascii=False))
    (VM / "nostot.json").write_text(json.dumps(nostot, ensure_ascii=False))
    (VM / "ohi.txt").write_text("\n".join(ohi))
    print("biisejä", len(biisit), "ohitettuja artisteja", len(ohi), "tiedosto", ULOS.stat().st_size // 1000, "kt")
    for lid, v in sorted(puuttuvat.items(), key=lambda x: -len(x[1])):
        print(lid, len(v), "lisää,", len(D["suosio"].get(lid, {})), "nostoa,", len(D["alias"].get(lid, {})), "aliasriviä; esim.", "; ".join(f"{s} {n} ({a})" for s, n, a, *_ in v[:6]))


if __name__ == "__main__" and "tee" in sys.argv:
    tee()
