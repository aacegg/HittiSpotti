"""Harvinaisimman keruu: artistit ja yhtyeet musiikkityylin tai roolin mukaan.

    python3 scripts/harvinainen/kerays/tyylit_artistit.py

Tulos: scripts/harvinainen/data/kerays/tyylit-artistit.json (ks. KERAYS.md).

Lähde on Wikidata (SPARQL, välimuistissa):
- tyylilistat: P136 (tyyli) mihin tahansa tyylin alatyyliin (P279*),
  henkilöt (P31 Q5) ja yhtyeet (P31 jokin Q215380:n alaluokka);
- roolilistat: P106 (ammatti ja sen valitut alaluokat) sekä P1303
  (soitin) instrumenttirooleille.
Mukaan vain kohteet, joilla on suomenkielinen Wikipedia-artikkeli tai
vähintään 10 sitelinkkiä. Nimi: suomenkielinen nimi, fi-artikkelin otsikko
tai englanninkielinen nimi.

Suosio: sitelinks * (1 + levytykset), jossa levytykset = Wikidatan
kohteet, joiden esittäjä (P175) artisti on. Fi-artikkeli kertoo 1,5.
Roolilistoilla pelkän soitinmerkinnän (P1303) kautta tulleet saavat
kertoimen 0,3, jotta laulaja, joka myös soittaa kitaraa, ei ohita
kitaristeja. Kärkipään selvät virheet korjataan KORJAUS-taulukossa.

Wikidatan tyylitieto on vajaa, joten tyylikysymykset merkitään
"vajaa": true, kun tarkistusnimistä (TUNNETUT, vain tarkistukseen,
ei dataksi) puuttuu jokin.
"""
import hashlib, json, os, re, sys, time, unicodedata, urllib.error, urllib.request
from pathlib import Path
from urllib.parse import quote, unquote

HAK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HAK))
import wd  # noqa: E402
import wikiparse  # noqa: E402

ULOS = HAK / "data" / "kerays" / "tyylit-artistit.json"
AIHE = "tyylit-artistit"

# ---------------------------------------------------------------- määrittelyt

# Tyylilistat: lista -> (juurityylit, poissuljetut alapuut, alatyylitagit)
TYYLIT = {
    "metalli": (["Q12326776", "Q38848", "Q465978"], [], {
        "g-black": ["Q132438"], "g-death": ["Q483251"], "g-melodeath": ["Q253918"],
        "g-thrash": ["Q483352"], "g-power": ["Q57143"], "g-sinfoninen": ["Q486415"],
        "g-numetal": ["Q263734"], "g-glam": ["Q188539"], "g-doom": ["Q186170"],
        "g-folkmetal": ["Q484179"], "g-progemetal": ["Q484344"], "g-metalcore": ["Q183862"],
        "g-gootti": ["Q178145"], "g-heavy": ["Q38848"], "g-altmetal": ["Q20378"],
        "g-speed": ["Q211723"], "g-industrial": ["Q208494"], "g-viikinki": ["Q213149"],
        "g-grindcore": ["Q188534"]}),
    "hiphop": (["Q11401"], [], {"g-trap": ["Q2913982"], "g-gangsta": ["Q753679"]}),
    "jazz": (["Q8341"], [], {"g-swing": ["Q203775"], "g-bebop": ["Q105513"],
                             "g-fuusio": ["Q105527"], "g-bigband": ["Q207378"]}),
    "punk": (["Q3071"], ["Q12326776"], {"g-hardcore": ["Q10922"], "g-poppunk": ["Q487914"],
                             "g-postpunk": ["Q598929"]}),
    "country": (["Q83440"], [], {"g-bluegrass": ["Q213714"], "g-countryrock": ["Q613408"]}),
    "reggae": (["Q9794"], [], {"g-dancehall": ["Q474027"], "g-ska": ["Q54365"]}),
    "grunge": (["Q11365"], [], {"g-postgrunge": ["Q379671"]}),
    "kpop": (["Q213665"], [], {}),
    "jpop": (["Q131578"], [], {}),
    "blues": (["Q9759"], [], {"g-bluesrock": ["Q193355"]}),
    "soul": (["Q131272", "Q45981", "Q850412"], [], {"g-soul": ["Q131272"],
                                                    "g-rnb": ["Q45981", "Q850412"]}),
    "disko": (["Q58339"], [], {}),
    "funk": (["Q164444"], [], {}),
    "elektroninen": (["Q9778", "Q851213"], [], {
        "g-tekno": ["Q170611"], "g-house": ["Q20502"], "g-trance": ["Q170435"],
        "g-edm": ["Q851213"], "g-dubstep": ["Q20474"], "g-dnb": ["Q188994"],
        "g-synthpop": ["Q1298934"], "g-ambient": ["Q193207"], "g-industrialm": ["Q487965"],
        "g-eurodance": ["Q216961"], "g-elektropop": ["Q188450"]}),
    "hardrock": (["Q83270"], [], {}),
    "progerock": (["Q49451"], [], {}),
    "psykedeelinen": (["Q206159"], [], {}),
    "glamrock": (["Q76092"], [], {}),
    "goottirock": (["Q485395"], [], {}),
    "folkrock": (["Q186472"], [], {}),
    "vaihtoehtorock": (["Q11366", "Q183504", "Q842324"], [], {
        "g-indie": ["Q183504", "Q842324"], "g-shoegaze": ["Q272167"]}),
    "uusiaalto": (["Q187760", "Q1298934"], [], {"g-synthpop": ["Q1298934"]}),
    "britpop": (["Q189045"], [], {}),
    "eurodance": (["Q216961"], [], {}),
    "iskelma": (["Q959583", "Q1051575"], [], {}),
    "tango": (["Q14390274"], [], {}),
    "rockandroll": (["Q7749", "Q203720"], [], {"g-rockabilly": ["Q203720"]}),
    "emo": (["Q10926"], [], {}),
    "gospel": (["Q180268"], [], {}),
    "latino": (["Q202930", "Q547137", "Q208239", "Q40461", "Q282131"], [], {
        "g-reggaeton": ["Q202930"]}),
    "garagerock": (["Q211573"], [], {}),
    "industrial": (["Q487965"], [], {}),
    "chanson": (["Q1062400"], [], {}),
    "bossanova": (["Q486263", "Q11403"], [], {}),
    "fado": (["Q185676"], [], {}),
    "flamenco": (["Q9764"], [], {}),
    "tanssipop": (["Q211756", "Q739138"], [], {}),
}

# Roolilistat: lista -> (ammatit (alaluokkineen), poissuljetut ammatit,
#                        soittimet (alaluokkineen), poissuljetut soittimet)
ROOLIT = {
    "kitaristi": (["Q855091"], ["Q12360214", "Q84488218", "Q64354204", "Q66763779", "Q101572682"],
                  ["Q6607"], ["Q46185"]),
    "rumpali": (["Q386854"], ["Q103936916", "Q110818502", "Q11442087", "Q255994", "Q9355428"],
                ["Q128309", "Q11404"], []),
    "basisti": (["Q584301"], [], ["Q46185", "Q80019"], []),
    "pianisti": (["Q486748"], ["Q17303149", "Q1784753", "Q1733058"], ["Q5994"], []),
    "dj": (["Q130857", "Q3922505"], ["Q10730252", "Q117273509", "Q389435", "Q2276525"], [], []),
    "oopperalaulaja": (["Q2865819"], [], [], []),
    "kapellimestari": (["Q158852", "Q106651242", "Q215793", "Q1002228", "Q135107015",
                        "Q31271779", "Q61908373", "Q101584469", "Q20737153", "Q104245372"],
                       ["Q1076502", "Q42227156", "Q1031332", "Q4391922", "Q5280538",
                        "Q1788311", "Q641457", "Q10650203", "Q10678111", "Q107467726",
                        "Q767026"], [], []),
    "viulisti": (["Q1259917"], ["Q101570375"], ["Q8355"], []),
    "saksofonisti": (["Q12800682"], ["Q102036457"], ["Q9798"], []),
    "trumpetisti": (["Q12377274"], ["Q102036213"], ["Q8338"], []),
    "kosketinsoittaja": (["Q1075651"], [], ["Q163829", "Q1343007", "Q105891", "Q1136507"], []),
    "sellisti": (["Q13219637"], ["Q101571189"], ["Q8371"], []),
    "urkuri": (["Q765778"], ["Q101579667"], ["Q1444", "Q281460"], []),
    "harmonikka": (["Q1863064"], ["Q135921557"], ["Q79838"], []),
    "huilisti": (["Q12902372"], ["Q1412422", "Q101571553", "Q88189094"], ["Q209554"], []),
    "lauluntekija": (["Q488205", "Q956365", "Q13391399", "Q358518"], [], [], []),
    "tuottaja": (["Q183945"], ["Q123107245", "Q28007138", "Q123110484", "Q134524909"], [], []),
    "rappari": (["Q2252262"], ["Q131160620"], [], []),
}
# Roolitagit tyylilistojen henkilöille (ammatti tai soitin).
ROOLITAGIT = {"r-laulaja": "laulaja", "r-kitaristi": "kitaristi", "r-rumpali": "rumpali",
              "r-basisti": "basisti", "r-pianisti": "pianisti", "r-saksofonisti": "saksofonisti",
              "r-trumpetisti": "trumpetisti", "r-dj": "dj", "r-rappari": "rappari",
              "r-viulisti": "viulisti", "r-kosketin": "kosketinsoittaja"}
LAULAJA = "Q177220"
YHTYE = "Q215380"
EI_YHTYE = ["Q131186", "Q2972150"]          # kuorot eivät ole yhtyeitä

# Hiphop-lista sisältää myös kaikki räppärit (räppäri on aina hiphop-artisti).
LISAA_ROOLI = {"hiphop": "rappari"}

KLASSINEN = {"oopperalaulaja", "kapellimestari", "sellisti", "urkuri", "viulisti", "pianisti", "huilisti"}

# Kysymykset: (id, teksti, lista, tagiehto, tarkistusnimet). Suomalainen
# versio (tagi Q33) lisätään automaattisesti, kun SUOMI-taulukossa on teksti.
K = []


def k(qid, teksti, lista, ehto=None, tunnetut=(), suomi=None, suomi_tunnetut=()):
    K.append(dict(id=qid, k=teksti, l=lista, ehto=ehto or [], tunnetut=list(tunnetut),
                  suomi=suomi, suomi_tunnetut=list(suomi_tunnetut)))


Y, H = ["yhtye"], ["henkilo"]
# --- tyylit
k("metalliyhtye", "Nimeä metalliyhtye", "metalli", [Y],
  ["Metallica", "Iron Maiden", "Black Sabbath", "Slayer", "Megadeth", "Judas Priest", "Pantera",
   "Slipknot", "Nightwish", "Rammstein", "Children of Bodom", "Motörhead", "Sabaton"],
  "Nimeä suomalainen metalliyhtye",
  ["Nightwish", "Children of Bodom", "Stratovarius", "Amorphis", "Lordi", "Apocalyptica",
   "Sonata Arctica", "Korpiklaani", "Ensiferum", "Turisas", "Insomnium", "Moonsorrow",
   "Kotiteollisuus", "Mokoma", "Stam1na", "Beast in Black", "Battle Beast", "Wintersun"])
for tagi, nimi, tunnetut in [
        ("g-black", "black metal -yhtye", ["Mayhem", "Darkthrone", "Emperor", "Burzum", "Immortal", "Dimmu Borgir", "Gorgoroth", "Behemoth"]),
        ("g-death", "death metal -yhtye", ["Death", "Morbid Angel", "Cannibal Corpse", "Obituary", "Deicide", "Entombed", "Opeth"]),
        ("g-melodeath", "melodista death metallia soittava yhtye", ["In Flames", "Dark Tranquillity", "At the Gates", "Children of Bodom", "Arch Enemy", "Insomnium"]),
        ("g-thrash", "thrash metal -yhtye", ["Metallica", "Slayer", "Megadeth", "Anthrax", "Testament", "Exodus", "Kreator", "Sepultura"]),
        ("g-power", "power metal -yhtye", ["Helloween", "Blind Guardian", "Stratovarius", "Sonata Arctica", "Sabaton", "DragonForce", "Gamma Ray"]),
        ("g-sinfoninen", "sinfonista metallia soittava yhtye", ["Nightwish", "Epica", "Within Temptation", "Therion", "Rhapsody of Fire"]),
        ("g-numetal", "nu metal -yhtye", ["Korn", "Linkin Park", "Limp Bizkit", "Slipknot", "System of a Down", "Deftones", "Papa Roach"]),
        ("g-glam", "glam metal -yhtye", ["Mötley Crüe", "Poison", "Def Leppard", "Bon Jovi", "Twisted Sister", "Ratt", "Hanoi Rocks"]),
        ("g-doom", "doom metal -yhtye", ["Candlemass", "Black Sabbath", "Saint Vitus", "Paradise Lost", "My Dying Bride", "Swallow the Sun"]),
        ("g-folkmetal", "folk metal -yhtye", ["Korpiklaani", "Ensiferum", "Finntroll", "Eluveitie", "Turisas", "Moonsorrow"]),
        ("g-progemetal", "progressiivista metallia soittava yhtye", ["Dream Theater", "Tool", "Opeth", "Meshuggah", "Symphony X", "Mastodon"]),
        ("g-metalcore", "metalcore-yhtye", ["Killswitch Engage", "Bring Me the Horizon", "Parkway Drive", "Architects", "Trivium", "As I Lay Dying"]),
        ("g-gootti", "goottimetalliyhtye", ["Type O Negative", "Paradise Lost", "HIM", "Lacuna Coil", "Tiamat", "Theatre of Tragedy"]),
        ("g-heavy", "heavy metal -yhtye", ["Iron Maiden", "Judas Priest", "Black Sabbath", "Saxon", "Accept", "Dio", "Motörhead"]),
        ("g-altmetal", "alternative metal -yhtye", ["System of a Down", "Tool", "Faith No More", "Deftones", "Disturbed", "Alice in Chains"]),
        ("g-speed", "speed metal -yhtye", ["Motörhead", "Venom", "Exciter", "Agent Steel", "Helloween"]),
        ("g-industrial", "industrial metal -yhtye", ["Rammstein", "Ministry", "Fear Factory", "Static-X", "Godflesh", "Kotiteollisuus"]),
        ("g-viikinki", "viikinkimetalliyhtye", ["Bathory", "Amon Amarth", "Enslaved", "Ensiferum", "Einherjer", "Moonsorrow"]),
        ("g-grindcore", "grindcore-yhtye", ["Napalm Death", "Carcass", "Terrorizer", "Pig Destroyer", "Brutal Truth"])]:
    k(f"{tagi[2:]}-yhtye" if tagi != "g-heavy" else "heavy-metal-yhtye", f"Nimeä {nimi}", "metalli", [Y, [tagi]], tunnetut,
      f"Nimeä suomalainen {nimi}")
k("metallimuusikko", "Nimeä metallimuusikko", "metalli", [H],
  ["Ozzy Osbourne", "James Hetfield", "Lemmy", "Ronnie James Dio", "Bruce Dickinson", "Rob Halford", "Tarja Turunen", "Dave Mustaine"],
  "Nimeä suomalainen metallimuusikko", ["Tarja Turunen", "Alexi Laiho", "Tuomas Holopainen", "Timo Tolkki", "Mr. Lordi"])
k("metallilaulaja", "Nimeä metallilaulaja", "metalli", [H, ["r-laulaja"]],
  ["Ozzy Osbourne", "Bruce Dickinson", "Rob Halford", "Ronnie James Dio", "James Hetfield", "Tarja Turunen", "Corey Taylor"])
k("metallikitaristi", "Nimeä metallikitaristi", "metalli", [H, ["r-kitaristi"]],
  ["Tony Iommi", "Kirk Hammett", "Dimebag Darrell", "Zakk Wylde", "Dave Mustaine", "Alexi Laiho", "Yngwie Malmsteen"])

k("rappari", "Nimeä räppäri", "hiphop", [["r-rappari"]],
  ["Eminem", "Snoop Dogg", "Jay-Z", "Kanye West", "Drake", "Tupac Shakur", "The Notorious B.I.G.", "50 Cent",
   "Dr. Dre", "Kendrick Lamar", "Nicki Minaj", "Ice Cube", "Lil Wayne", "Travis Scott"],
  "Nimeä suomalainen räppäri",
  ["Cheek", "Paleface", "Elastinen", "Pyhimys", "Gracias", "Mikael Gabriel", "Brädi", "Petri Nygård", "JVG", "Ruudolf", "Asa", "Signmark",
   "Heikki Kuula", "Sini Sabotage", "Mercedes Bentso", "Lukas Leon", "Uniikki", "Fintelligens", "Ege Zulu", "Juno"])
k("naisrappari", "Nimeä naisräppäri", "hiphop", [["r-rappari"], ["nainen"]],
  ["Nicki Minaj", "Cardi B", "Missy Elliott", "Lil' Kim", "Queen Latifah", "Lauryn Hill", "Iggy Azalea", "Megan Thee Stallion"],
  "Nimeä suomalainen naisräppäri", ["Sini Sabotage", "Mercedes Bentso", "Adikia", "Yeboyah", "Gracias"])
k("hiphop-yhtye", "Nimeä hiphop-yhtye", "hiphop", [Y],
  ["Run-DMC", "Public Enemy", "N.W.A", "Wu-Tang Clan", "Beastie Boys", "Cypress Hill", "OutKast", "The Fugees", "Black Eyed Peas"],
  "Nimeä suomalainen hiphop-yhtye", ["Fintelligens", "JVG", "Kapasiteettiyksikkö", "Teflon Brothers", "Raptori", "Kemmuru", "Notkea Rotta"])
k("trap-artisti", "Nimeä trap-artisti", "hiphop", [["g-trap"]],
  ["Travis Scott", "Future", "Migos", "Young Thug", "21 Savage", "Lil Uzi Vert", "Gucci Mane"])
k("gangsta-rap", "Nimeä gangsta rap -artisti", "hiphop", [["g-gangsta"]],
  ["N.W.A", "Ice-T", "Ice Cube", "Dr. Dre", "Snoop Dogg", "Tupac Shakur", "50 Cent"])

k("jazzmuusikko", "Nimeä jazzmuusikko", "jazz", [H],
  ["Louis Armstrong", "Miles Davis", "John Coltrane", "Duke Ellington", "Charlie Parker", "Ella Fitzgerald", "Billie Holiday",
   "Thelonious Monk", "Dizzy Gillespie", "Herbie Hancock", "Benny Goodman", "Chet Baker"],
  "Nimeä suomalainen jazzmuusikko", ["Eero Koivistoinen", "Iiro Rantala", "Jukka Perko", "Juhani Aaltonen", "Edward Vesala",
                                     "Eero Ojanen", "Raoul Björkenheim", "Verneri Pohjola", "Rinne Radio"])
k("jazzlaulaja", "Nimeä jazzlaulaja", "jazz", [H, ["r-laulaja"]],
  ["Ella Fitzgerald", "Billie Holiday", "Sarah Vaughan", "Nina Simone", "Frank Sinatra", "Nat King Cole", "Diana Krall", "Norah Jones"])
k("jazzpianisti", "Nimeä jazzpianisti", "jazz", [H, ["r-pianisti"]],
  ["Thelonious Monk", "Bill Evans", "Herbie Hancock", "Oscar Peterson", "Keith Jarrett", "Chick Corea", "Art Tatum", "Iiro Rantala"])
k("jazzsaksofonisti", "Nimeä jazzsaksofonisti", "jazz", [H, ["r-saksofonisti"]],
  ["John Coltrane", "Charlie Parker", "Sonny Rollins", "Stan Getz", "Lester Young", "Coleman Hawkins", "Wayne Shorter"])
k("jazztrumpetisti", "Nimeä jazztrumpetisti", "jazz", [H, ["r-trumpetisti"]],
  ["Louis Armstrong", "Miles Davis", "Dizzy Gillespie", "Chet Baker", "Clifford Brown", "Wynton Marsalis"])
k("jazzkitaristi", "Nimeä jazzkitaristi", "jazz", [H, ["r-kitaristi"]],
  ["Django Reinhardt", "Wes Montgomery", "Pat Metheny", "Joe Pass", "Charlie Christian", "George Benson"])
k("jazzbasisti", "Nimeä jazzbasisti", "jazz", [H, ["r-basisti"]],
  ["Charles Mingus", "Jaco Pastorius", "Ron Carter", "Stanley Clarke", "Ray Brown", "Charlie Haden"])
k("jazzrumpali", "Nimeä jazzrumpali", "jazz", [H, ["r-rumpali"]],
  ["Buddy Rich", "Art Blakey", "Max Roach", "Elvin Jones", "Gene Krupa", "Tony Williams", "Edward Vesala"])
k("jazzyhtye", "Nimeä jazzyhtye", "jazz", [Y],
  ["Weather Report", "Modern Jazz Quartet", "Return to Forever", "Mahavishnu Orchestra", "Snarky Puppy"])
k("swing-artisti", "Nimeä swing-artisti", "jazz", [["g-swing", "g-bigband"]],
  ["Benny Goodman", "Glenn Miller", "Count Basie", "Duke Ellington", "Artie Shaw", "Tommy Dorsey"])

k("punkyhtye", "Nimeä punkyhtye", "punk", [Y],
  ["Sex Pistols", "Ramones", "The Clash", "Green Day", "The Offspring", "Dead Kennedys", "Misfits", "Bad Religion", "Blink-182", "Buzzcocks"],
  "Nimeä suomalainen punkyhtye", ["Ratsia", "Eppu Normaali", "Lama", "Pelle Miljoona", "Terveet Kädet", "Kollaa Kestää", "Klamydia",
                                  "Popeda", "Sielun Veljet", "Problems?", "Maukka Perusjätkä", "Kaaos", "Rattus", "Pää Kii", "Pertti Kurikan Nimipäivät"])
k("punkmuusikko", "Nimeä punkmuusikko", "punk", [H],
  ["Johnny Rotten", "Sid Vicious", "Joey Ramone", "Joe Strummer", "Iggy Pop", "Patti Smith", "Billie Joe Armstrong"])
k("hardcore-yhtye", "Nimeä hardcore punk -yhtye", "punk", [Y, ["g-hardcore"]],
  ["Black Flag", "Minor Threat", "Bad Brains", "Dead Kennedys", "Agnostic Front", "Terveet Kädet", "Fugazi"])
k("poppunk-yhtye", "Nimeä pop punk -yhtye", "punk", [Y, ["g-poppunk"]],
  ["Blink-182", "Green Day", "Sum 41", "Good Charlotte", "Simple Plan", "Fall Out Boy", "Paramore"])
k("postpunk-yhtye", "Nimeä post-punk-yhtye", "punk", [Y, ["g-postpunk"]],
  ["Joy Division", "The Cure", "Siouxsie and the Banshees", "Gang of Four", "Bauhaus", "Interpol", "Sielun Veljet"])

k("kantriartisti", "Nimeä kantriartisti", "country", [],
  ["Johnny Cash", "Dolly Parton", "Willie Nelson", "Garth Brooks", "Shania Twain", "Kenny Rogers", "Hank Williams",
   "Taylor Swift", "Patsy Cline", "Loretta Lynn", "Tammy Wynette", "Luke Combs"])
k("kantrilaulaja", "Nimeä kantrilaulaja", "country", [H, ["r-laulaja"]],
  ["Johnny Cash", "Dolly Parton", "Willie Nelson", "Garth Brooks", "Shania Twain", "Kenny Rogers", "Hank Williams"])
k("kantrilaulajatar", "Nimeä naispuolinen kantrilaulaja", "country", [H, ["nainen"]],
  ["Dolly Parton", "Shania Twain", "Patsy Cline", "Loretta Lynn", "Tammy Wynette", "Reba McEntire", "Faith Hill", "Carrie Underwood"])
k("kantriyhtye", "Nimeä kantriyhtye", "country", [Y],
  ["Eagles", "Lady A", "Rascal Flatts", "The Chicks", "Alabama", "Zac Brown Band", "Sugarland"])
k("reggae-artisti", "Nimeä reggae-artisti", "reggae", [],
  ["Bob Marley", "Peter Tosh", "Jimmy Cliff", "UB40", "Toots and the Maytals", "Burning Spear", "Ziggy Marley", "Shaggy", "Sean Paul"],
  "Nimeä suomalainen reggae-artisti", ["Jukka Poika", "Raappana", "Soul Captain Band", "Mikko Kuustonen", "Kapteeni Ä-ni"])
k("ska-artisti", "Nimeä ska-artisti", "reggae", [["g-ska"]],
  ["The Specials", "Madness", "The Skatalites", "Desmond Dekker", "No Doubt", "Bad Manners", "The Selecter"])
k("grunge-yhtye", "Nimeä grunge-yhtye", "grunge", [Y],
  ["Nirvana", "Pearl Jam", "Soundgarden", "Alice in Chains", "Stone Temple Pilots", "Mudhoney", "Screaming Trees", "Hole", "Temple of the Dog"])
k("kpop-yhtye", "Nimeä K-pop-yhtye", "kpop", [Y],
  ["BTS", "Blackpink", "Twice", "EXO", "Big Bang", "Stray Kids", "Seventeen", "Red Velvet", "Girls' Generation", "NewJeans", "Aespa", "Super Junior"])
k("kpop-artisti", "Nimeä K-pop-sooloartisti", "kpop", [H],
  ["Psy", "IU", "BoA", "Rain", "Jennie", "Lisa", "Rosé", "Jungkook", "Taeyeon", "G-Dragon", "Jimin"])
k("kpop-tyttoryhma", "Nimeä K-pop-tyttöryhmä", "kpop", [Y, ["nainen", "tyttoryhma"]],
  ["Blackpink", "Twice", "Red Velvet", "Girls' Generation", "NewJeans", "Aespa", "Itzy", "Mamamoo", "2NE1"])
k("kpop-poikaryhma", "Nimeä K-pop-poikaryhmä", "kpop", [Y, ["mies", "poikaryhma"]],
  ["BTS", "EXO", "Big Bang", "Stray Kids", "Seventeen", "Super Junior", "Shinee", "Ateez", "NCT"])
k("jpop-artisti", "Nimeä J-pop-artisti", "jpop", [],
  ["Utada Hikaru", "Ayumi Hamasaki", "Namie Amuro", "Kyary Pamyu Pamyu", "Arashi", "AKB48", "Morning Musume", "Perfume"])
k("bluesmuusikko", "Nimeä bluesmuusikko", "blues", [H],
  ["B.B. King", "Muddy Waters", "Robert Johnson", "John Lee Hooker", "Howlin' Wolf", "Eric Clapton", "Stevie Ray Vaughan", "Etta James"],
  "Nimeä suomalainen bluesmuusikko", ["Erja Lyytinen", "Dave Lindholm", "Albert Järvinen", "Esa Kuloniemi", "Wentus Blues Band", "Hector"])
k("blueskitaristi", "Nimeä blueskitaristi", "blues", [H, ["r-kitaristi"]],
  ["B.B. King", "Eric Clapton", "Stevie Ray Vaughan", "Buddy Guy", "Albert King", "Gary Moore", "Jimi Hendrix", "Joe Bonamassa"])
k("bluesyhtye", "Nimeä bluesyhtye", "blues", [Y],
  ["The Blues Brothers", "Canned Heat", "Fleetwood Mac", "The Black Keys", "ZZ Top", "The White Stripes", "Wentus Blues Band"])
k("bluesrock", "Nimeä bluesrockartisti", "blues", [["g-bluesrock"]],
  ["The Black Keys", "ZZ Top", "Gary Moore", "Joe Bonamassa", "Stevie Ray Vaughan", "Cream", "Led Zeppelin"])
k("soul-artisti", "Nimeä soul-artisti", "soul", [["g-soul"]],
  ["Aretha Franklin", "Otis Redding", "Ray Charles", "Marvin Gaye", "James Brown", "Stevie Wonder", "Sam Cooke", "Al Green", "Amy Winehouse"])
k("rnb-artisti", "Nimeä R&B-artisti", "soul", [["g-rnb"]],
  ["Beyoncé", "Rihanna", "Usher", "Alicia Keys", "The Weeknd", "Mariah Carey", "R. Kelly", "Whitney Houston", "Chris Brown", "Destiny's Child"])
k("soul-laulaja", "Nimeä soul- tai R&B-laulaja", "soul", [H, ["r-laulaja"]],
  ["Aretha Franklin", "Otis Redding", "Ray Charles", "Marvin Gaye", "Beyoncé", "Whitney Houston", "Alicia Keys"],
  "Nimeä suomalainen soul- tai R&B-laulaja", ["Jukka Poika", "Anna Abreu", "Isac Elliot", "Robin", "Sanni"])
k("disko-artisti", "Nimeä disko-artisti", "disko", [],
  ["ABBA", "Bee Gees", "Donna Summer", "Gloria Gaynor", "Boney M.", "Chic", "Village People", "KC and the Sunshine Band", "Earth, Wind & Fire"])
k("funk-artisti", "Nimeä funk-artisti", "funk", [],
  ["James Brown", "Parliament", "Funkadelic", "Sly and the Family Stone", "Prince", "Earth, Wind & Fire", "Kool & the Gang", "Rick James"])

k("elektroninen", "Nimeä elektronisen musiikin artisti", "elektroninen", [],
  ["Daft Punk", "Kraftwerk", "Aphex Twin", "The Chemical Brothers", "The Prodigy", "Avicii", "David Guetta", "Calvin Harris",
   "Jean-Michel Jarre", "Skrillex", "Darude", "Deadmau5", "Massive Attack"],
  "Nimeä suomalainen elektronisen musiikin artisti", ["Darude", "Bomfunk MC's", "Jori Hulkkonen", "Sasha Siem", "Pan Sonic", "Vladislav Delay", "Alma"])
k("elektroninen-yhtye", "Nimeä elektronista musiikkia tekevä yhtye", "elektroninen", [Y],
  ["Daft Punk", "Kraftwerk", "The Chemical Brothers", "The Prodigy", "Depeche Mode", "Pet Shop Boys", "Massive Attack", "Justice"])
for tagi, qid, nimi, tunnetut in [
        ("g-tekno", "tekno-artisti", "tekno-artisti", ["Jeff Mills", "Derrick May", "Juan Atkins", "Richie Hawtin", "Carl Cox", "Moby"]),
        ("g-house", "house-artisti", "house-artisti", ["Frankie Knuckles", "David Guetta", "Swedish House Mafia", "Calvin Harris", "Daft Punk", "Disclosure"]),
        ("g-trance", "trance-artisti", "trance-artisti", ["Armin van Buuren", "Tiësto", "Paul van Dyk", "Darude", "ATB", "Above & Beyond"]),
        ("g-edm", "edm-artisti", "EDM-artisti", ["Avicii", "David Guetta", "Calvin Harris", "Martin Garrix", "Skrillex", "Deadmau5", "Kygo"]),
        ("g-dubstep", "dubstep-artisti", "dubstep-artisti", ["Skrillex", "Burial", "Skream", "Benga", "Rusko", "Flux Pavilion"]),
        ("g-dnb", "drum-and-bass-artisti", "drum and bass -artisti", ["Goldie", "Pendulum", "Roni Size", "Chase & Status", "Netsky", "Noisia"]),
        ("g-synthpop", "synthpop-artisti", "synthpop-artisti", ["Depeche Mode", "Pet Shop Boys", "Erasure", "Yazoo", "The Human League", "a-ha", "Eurythmics"]),
        ("g-ambient", "ambient-artisti", "ambient-artisti", ["Brian Eno", "Aphex Twin", "The Orb", "Biosphere", "Boards of Canada"]),
        ("g-elektropop", "elektropop-artisti", "elektropop-artisti", ["Lady Gaga", "La Roux", "Robyn", "Ladytron", "Goldfrapp", "Grimes"])]:
    k(qid, f"Nimeä {nimi}", "elektroninen", [[tagi]], tunnetut)
k("dj", "Nimeä DJ", "dj", [],
  ["David Guetta", "Avicii", "Calvin Harris", "Tiësto", "Armin van Buuren", "Martin Garrix", "Deadmau5", "Skrillex", "Carl Cox", "Darude", "Kygo"],
  "Nimeä suomalainen DJ", ["Darude", "Orkidea", "Jori Hulkkonen", "Joonas Hahmo", "Ville Virtanen", "JS16", "DJ Slow"])
k("naisdj", "Nimeä naispuolinen DJ", "dj", [["nainen"]],
  ["Peggy Gou", "Nina Kraviz", "Charlotte de Witte", "Amelie Lens", "Annie Mac", "Paris Hilton"])

k("hardrock-yhtye", "Nimeä hard rock -yhtye", "hardrock", [Y],
  ["AC/DC", "Led Zeppelin", "Deep Purple", "Guns N' Roses", "Aerosmith", "Kiss", "Van Halen", "Whitesnake", "Scorpions", "Def Leppard", "Bon Jovi"],
  "Nimeä suomalainen hard rock -yhtye", ["Hanoi Rocks", "Popeda", "Lordi", "Peer Günt", "Tarot", "Smack", "Michael Monroe", "The 69 Eyes", "Reckless Love", "Sturm und Drang"])
k("hardrock-muusikko", "Nimeä hard rock -muusikko", "hardrock", [H],
  ["Axl Rose", "Slash", "Angus Young", "Bon Scott", "Robert Plant", "Jimmy Page", "Steven Tyler", "Ritchie Blackmore", "Michael Monroe"])
k("progerock-yhtye", "Nimeä progressiivista rockia soittava yhtye", "progerock", [Y],
  ["Pink Floyd", "Yes", "Genesis", "King Crimson", "Rush", "Emerson, Lake & Palmer", "Jethro Tull", "Camel", "Wigwam", "Tasavallan Presidentti"],
  "Nimeä suomalainen progressiivisen rockin yhtye", ["Wigwam", "Tasavallan Presidentti", "Haikara", "Pekka Pohjola", "Kingston Wall", "Uniklubi"])
k("psykedeelinen-yhtye", "Nimeä psykedeelistä rockia soittava yhtye", "psykedeelinen", [Y],
  ["Pink Floyd", "The Doors", "Jefferson Airplane", "Grateful Dead", "The Jimi Hendrix Experience", "Cream", "Tame Impala", "13th Floor Elevators"])
k("glamrock", "Nimeä glam rock -artisti", "glamrock", [],
  ["David Bowie", "T. Rex", "Slade", "Sweet", "Roxy Music", "Gary Glitter", "Suzi Quatro", "Kiss", "Queen", "Hanoi Rocks"])
k("goottirock-yhtye", "Nimeä goottirockyhtye", "goottirock", [Y],
  ["The Sisters of Mercy", "Bauhaus", "The Cure", "Siouxsie and the Banshees", "The Mission", "HIM", "The 69 Eyes", "Fields of the Nephilim"])
k("folkrock", "Nimeä folk rock -artisti", "folkrock", [],
  ["Bob Dylan", "Simon & Garfunkel", "The Byrds", "Fairport Convention", "Crosby, Stills, Nash & Young", "Neil Young", "Mumford & Sons"])
k("vaihtoehtorock-yhtye", "Nimeä vaihtoehtorockyhtye", "vaihtoehtorock", [Y],
  ["R.E.M.", "Radiohead", "Nirvana", "Pixies", "The Smashing Pumpkins", "Red Hot Chili Peppers", "Foo Fighters", "Muse", "Arctic Monkeys", "Coldplay"],
  "Nimeä suomalainen vaihtoehtorockyhtye", ["Ultra Bra", "Disco Ensemble", "Scandinavian Music Group", "Sweatmaster", "Liekki", "PMMP", "Don Huonot", "Zen Café", "Haloo Helsinki!", "Apulanta"])
k("indieyhtye", "Nimeä indieyhtye", "vaihtoehtorock", [Y, ["g-indie"]],
  ["Arctic Monkeys", "The Strokes", "The Killers", "Franz Ferdinand", "Arcade Fire", "Vampire Weekend", "The Smiths", "Belle and Sebastian", "Tame Impala"],
  "Nimeä suomalainen indieyhtye", ["Scandinavian Music Group", "Regina", "Lau Nau", "Ultra Bra", "Rubik", "French Films", "Satellite Stories"])
k("shoegaze-yhtye", "Nimeä shoegaze-yhtye", "vaihtoehtorock", [Y, ["g-shoegaze"]],
  ["My Bloody Valentine", "Slowdive", "Ride", "Lush", "The Jesus and Mary Chain", "Cocteau Twins"])
k("uusi-aalto", "Nimeä uuden aallon artisti", "uusiaalto", [],
  ["Blondie", "Talking Heads", "Duran Duran", "Depeche Mode", "The Police", "Elvis Costello", "Devo", "The Cars", "Eurythmics", "Tears for Fears"],
  "Nimeä suomalainen uuden aallon artisti", ["Eppu Normaali", "Hassisen Kone", "Sielun Veljet", "Popeda", "Pelle Miljoona", "Dingo", "Yö", "Hanoi Rocks"])
k("synthpop-yhtye", "Nimeä syntikkapopyhtye", "uusiaalto", [Y, ["g-synthpop"]],
  ["Depeche Mode", "Pet Shop Boys", "Erasure", "Yazoo", "The Human League", "a-ha", "Eurythmics", "Soft Cell", "OMD"])
k("britpop-yhtye", "Nimeä britpop-yhtye", "britpop", [Y],
  ["Oasis", "Blur", "Pulp", "Suede", "Supergrass", "Elastica", "The Verve", "Ocean Colour Scene", "Kula Shaker", "Manic Street Preachers"])
k("eurodance", "Nimeä eurodance-artisti", "eurodance", [],
  ["Haddaway", "2 Unlimited", "Dr. Alban", "Culture Beat", "Snap!", "Corona", "Eiffel 65", "Vengaboys", "Aqua", "Scooter", "Captain Jack", "Basshunter"])
k("iskelmalaulaja", "Nimeä iskelmälaulaja", "iskelma", [H],
  ["Katri Helena", "Kikka", "Jari Sillanpää", "Topi Sorsakoski", "Frederik", "Lea Laven", "Matti Esko", "Helene Fischer", "Roland Kaiser", "Andrea Berg"],
  "Nimeä suomalainen iskelmälaulaja",
  ["Katri Helena", "Kikka", "Jari Sillanpää", "Topi Sorsakoski", "Frederik", "Lea Laven", "Matti Esko", "Arja Koriseva", "Kari Tapio",
   "Tapani Kansa", "Marion Rung", "Irwin Goodman", "Fredi", "Danny", "Paula Koivuniemi", "Eino Grön", "Erkki Junkkarinen", "Olavi Virta"])
k("tango-artisti", "Nimeä tangoartisti", "tango", [],
  ["Carlos Gardel", "Astor Piazzolla", "Olavi Virta", "Unto Mononen", "Reijo Taipale", "Eino Grön", "Arja Koriseva", "Rauli Badding Somerjoki"])
k("rockandroll", "Nimeä rock and roll -artisti", "rockandroll", [],
  ["Elvis Presley", "Chuck Berry", "Little Richard", "Jerry Lee Lewis", "Buddy Holly", "Bill Haley", "Fats Domino", "Eddie Cochran", "Carl Perkins"],
  "Nimeä suomalainen rock and roll -artisti", ["Little Gerhard", "Vilperin Perikunta", "Rauli Badding Somerjoki", "Topi Sorsakoski", "Jussi & The Boys", "Kalle Ahola", "Eino Grön"])
k("emo-yhtye", "Nimeä emo-yhtye", "emo", [Y],
  ["My Chemical Romance", "Fall Out Boy", "Panic! at the Disco", "Jimmy Eat World", "Dashboard Confessional", "Taking Back Sunday", "Paramore"])
k("gospel", "Nimeä gospel-artisti", "gospel", [],
  ["Mahalia Jackson", "Kirk Franklin", "Sister Rosetta Tharpe", "Edwin Hawkins", "The Blind Boys of Alabama", "Andraé Crouch"])
k("latino", "Nimeä latinomusiikin artisti", "latino", [],
  ["Shakira", "Ricky Martin", "Enrique Iglesias", "Jennifer Lopez", "Daddy Yankee", "Bad Bunny", "J Balvin", "Marc Anthony", "Celia Cruz", "Gloria Estefan", "Luis Fonsi"])
k("reggaeton", "Nimeä reggaeton-artisti", "latino", [["g-reggaeton"]],
  ["Daddy Yankee", "Bad Bunny", "J Balvin", "Don Omar", "Ozuna", "Maluma", "Wisin & Yandel", "Karol G"])
k("garagerock-yhtye", "Nimeä garage rock -yhtye", "garagerock", [Y],
  ["The Sonics", "The Stooges", "The White Stripes", "The Strokes", "The Hives", "The Kingsmen", "Sweatmaster"])
k("industrial-artisti", "Nimeä industrial-artisti", "industrial", [],
  ["Nine Inch Nails", "Ministry", "Throbbing Gristle", "Einstürzende Neubauten", "Skinny Puppy", "Rammstein", "Front 242"])
k("chanson-laulaja", "Nimeä chanson-laulaja", "chanson", [],
  ["Édith Piaf", "Jacques Brel", "Charles Aznavour", "Serge Gainsbourg", "Georges Brassens", "Juliette Gréco", "Barbara"])
k("bossanova-samba", "Nimeä bossa novan tai samban artisti", "bossanova", [],
  ["João Gilberto", "Antônio Carlos Jobim", "Astrud Gilberto", "Stan Getz", "Vinícius de Moraes", "Caetano Veloso", "Gilberto Gil"])
k("tanssipop", "Nimeä tanssipopartisti", "tanssipop", [],
  ["Madonna", "Kylie Minogue", "Britney Spears", "Lady Gaga", "Dua Lipa", "Rihanna", "Katy Perry", "Spice Girls", "Backstreet Boys"])

# --- yhtyetyypit (P31)
k("poikabandi", "Nimeä poikabändi", "poikabandit", [],
  ["Backstreet Boys", "*NSYNC", "Take That", "Westlife", "Boyzone", "One Direction", "New Kids on the Block", "BTS", "Jonas Brothers", "Boyz II Men"])
k("tyttobandi", "Nimeä tyttöbändi", "tyttobandit", [],
  ["Spice Girls", "Destiny's Child", "The Supremes", "Sugababes", "Girls Aloud", "Little Mix", "All Saints", "TLC", "Blackpink", "The Bangles"])

# --- roolit
k("kitaristi", "Nimeä kitaristi", "kitaristi", [],
  ["Jimi Hendrix", "Eric Clapton", "Jimmy Page", "Slash", "Keith Richards", "David Gilmour", "Eddie Van Halen", "Brian May",
   "Carlos Santana", "Angus Young", "B.B. King", "Mark Knopfler", "Kirk Hammett"],
  "Nimeä suomalainen kitaristi", ["Albert Järvinen", "Alexi Laiho", "Andy McCoy", "Jukka Tolonen", "Timo Tolkki", "Esa Pulliainen",
                                  "Juha Torvinen", "Erja Lyytinen", "Peter Lerche", "Pekka Gröhn", "Emppu Vuorinen"])
k("naiskitaristi", "Nimeä naispuolinen kitaristi", "kitaristi", [["nainen"]],
  ["Joan Jett", "Sister Rosetta Tharpe", "Bonnie Raitt", "Orianthi", "Nita Strauss", "St. Vincent", "Lita Ford", "Erja Lyytinen"])
k("rumpali", "Nimeä rumpali", "rumpali", [],
  ["Ringo Starr", "John Bonham", "Keith Moon", "Phil Collins", "Lars Ulrich", "Neil Peart", "Dave Grohl", "Charlie Watts",
   "Buddy Rich", "Travis Barker", "Ginger Baker", "Stewart Copeland"],
  "Nimeä suomalainen rumpali", ["Edward Vesala", "Mikko Hakila", "Jussi Hakulinen", "Jukka Nevalainen", "Ippe Kätkä", "Rauli Badding Somerjoki",
                                "Sami Kuoppamäki", "Jari Huttunen", "Tommi Mustonen", "Kai Hahto"])
k("basisti", "Nimeä basisti", "basisti", [],
  ["Paul McCartney", "Flea", "Geddy Lee", "John Entwistle", "Cliff Burton", "Lemmy", "Jaco Pastorius", "Steve Harris", "Sting", "Sid Vicious"],
  "Nimeä suomalainen basisti", ["Marco Hietala", "Pave Maijanen", "Sami Yaffa", "Jouko Tervo", "Jukka Gustavson", "Pekka Pohjola"])
k("pianisti", "Nimeä pianisti", "pianisti", [],
  ["Elton John", "Ludwig van Beethoven", "Frédéric Chopin", "Franz Liszt", "Glenn Gould", "Vladimir Horowitz", "Lang Lang",
   "Ray Charles", "Billy Joel", "Thelonious Monk", "Arthur Rubinstein", "Sergei Rachmaninoff"],
  "Nimeä suomalainen pianisti", ["Olli Mustonen", "Ralf Gothóni", "Iiro Rantala", "Paavali Jumppanen", "Izumi Tateno", "Laura Mikkola", "Henri Sigfridsson"])
k("naispianisti", "Nimeä naispuolinen pianisti", "pianisti", [["nainen"]],
  ["Clara Schumann", "Martha Argerich", "Yuja Wang", "Alicia Keys", "Mitsuko Uchida", "Hélène Grimaud", "Maria João Pires"])
k("oopperalaulaja", "Nimeä oopperalaulaja", "oopperalaulaja", [],
  ["Luciano Pavarotti", "Plácido Domingo", "José Carreras", "Maria Callas", "Enrico Caruso", "Montserrat Caballé", "Andrea Bocelli",
   "Karita Mattila", "Jorma Hynninen", "Anna Netrebko", "Renée Fleming", "Kiri Te Kanawa", "Cecilia Bartoli"],
  "Nimeä suomalainen oopperalaulaja", ["Karita Mattila", "Jorma Hynninen", "Soile Isokoski", "Martti Talvela", "Matti Salminen",
                                       "Aulikki Rautawaara", "Jorma Silvasti", "Monica Groop", "Camilla Nylund", "Tom Krause", "Tarja Turunen"])
k("kapellimestari", "Nimeä kapellimestari", "kapellimestari", [],
  ["Herbert von Karajan", "Leonard Bernstein", "Esa-Pekka Salonen", "Arturo Toscanini", "Gustavo Dudamel", "Simon Rattle",
   "Sakari Oramo", "Georg Solti", "Klaus Mäkelä", "Riccardo Muti", "Daniel Barenboim", "André Rieu"],
  "Nimeä suomalainen kapellimestari", ["Esa-Pekka Salonen", "Sakari Oramo", "Klaus Mäkelä", "Jukka-Pekka Saraste", "Paavo Berglund",
                                       "Osmo Vänskä", "Leif Segerstam", "Susanna Mälkki", "Hannu Lintu", "Okko Kamu", "Santtu-Matias Rouvali", "Jorma Panula"])
k("naiskapellimestari", "Nimeä naispuolinen kapellimestari", "kapellimestari", [["nainen"]],
  ["Susanna Mälkki", "Marin Alsop", "Dalia Stasevska", "Mirga Gražinytė-Tyla", "Eva Ollikainen", "Nathalie Stutzmann", "Anna-Maria Helsing"])
k("viulisti", "Nimeä viulisti", "viulisti", [],
  ["Niccolò Paganini", "Itzhak Perlman", "Yehudi Menuhin", "Jascha Heifetz", "Anne-Sophie Mutter", "Nigel Kennedy", "Pekka Kuusisto",
   "Joshua Bell", "David Garrett", "Vanessa-Mae", "André Rieu", "Hilary Hahn", "Linda Lampenius"],
  "Nimeä suomalainen viulisti", ["Pekka Kuusisto", "Linda Lampenius", "Elina Vähälä", "Jaakko Kuusisto", "Réka Szilvay", "Arto Järvelä", "Kaija Saariaho"])
k("saksofonisti", "Nimeä saksofonisti", "saksofonisti", [],
  ["John Coltrane", "Charlie Parker", "Kenny G", "Sonny Rollins", "Stan Getz", "Clarence Clemons", "Jan Garbarek", "Juhani Aaltonen"],
  "Nimeä suomalainen saksofonisti", ["Juhani Aaltonen", "Eero Koivistoinen", "Jukka Perko", "Pepa Päivinen", "Timo Lassy", "Esa Pietilä"])
k("trumpetisti", "Nimeä trumpetisti", "trumpetisti", [],
  ["Louis Armstrong", "Miles Davis", "Dizzy Gillespie", "Chet Baker", "Wynton Marsalis", "Herb Alpert", "Maynard Ferguson"],
  "Nimeä suomalainen trumpetisti", ["Verneri Pohjola", "Mikko Hassinen", "Jukka Eskola", "Jouni Keyriläinen"])
k("kosketinsoittaja", "Nimeä kosketinsoittaja", "kosketinsoittaja", [],
  ["Jon Lord", "Rick Wakeman", "Keith Emerson", "Ray Manzarek", "Jean-Michel Jarre", "Vangelis", "Tuomas Holopainen", "Janne Wirman"],
  "Nimeä suomalainen kosketinsoittaja", ["Tuomas Holopainen", "Janne Wirman", "Jens Johansson", "Jukka Gustavson", "Pekka Pohjola"])
k("sellisti", "Nimeä sellisti", "sellisti", [],
  ["Yo-Yo Ma", "Mstislav Rostropovich", "Jacqueline du Pré", "Pablo Casals", "Arto Noras", "Perttu Kivilaakso", "Eicca Toppinen"],
  "Nimeä suomalainen sellisti", ["Arto Noras", "Perttu Kivilaakso", "Eicca Toppinen", "Anssi Karttunen", "Seeli Toivio", "Jan-Erik Gustafsson"])
k("urkuri", "Nimeä urkuri", "urkuri", [],
  ["Johann Sebastian Bach", "Dieterich Buxtehude", "César Franck", "Olivier Messiaen", "Kalevi Kiviniemi", "Charles-Marie Widor"],
  "Nimeä suomalainen urkuri", ["Kalevi Kiviniemi", "Oskar Merikanto", "Kari Jussila", "Jan Lehtola", "Taneli Kuusisto"])
k("harmonikansoittaja", "Nimeä harmonikansoittaja", "harmonikka", [],
  ["Kimmo Pohjonen", "Viljo Vesterinen", "Veikko Ahvenainen", "Astor Piazzolla", "Richard Galliano", "Maria Kalaniemi", "Lasse Pihlajamaa", "Weird Al Yankovic"],
  "Nimeä suomalainen harmonikansoittaja", ["Kimmo Pohjonen", "Viljo Vesterinen", "Veikko Ahvenainen", "Maria Kalaniemi", "Lasse Pihlajamaa",
                                           "Matti Rantanen", "Johanna Juhola", "Aimo Tukiainen"])
k("huilisti", "Nimeä huilisti", "huilisti", [],
  ["James Galway", "Jean-Pierre Rampal", "Emmanuel Pahud", "Ian Anderson", "Herbie Mann", "Sharon Bezaly", "Lizzo"])
k("laulaja-lauluntekija", "Nimeä laulaja-lauluntekijä", "lauluntekija", [],
  ["Bob Dylan", "Ed Sheeran", "Taylor Swift", "Leonard Cohen", "Joni Mitchell", "Neil Young", "Bruce Springsteen", "Adele",
   "Paul Simon", "Tom Waits", "Billie Eilish", "Elton John"],
  "Nimeä suomalainen laulaja-lauluntekijä", ["Juice Leskinen", "Dave Lindholm", "Ismo Alanko", "Maija Vilkkumaa", "Chisu", "Anssi Kela",
                                             "Ville Leinonen", "Jenni Vartiainen", "Mikko Kuustonen", "Kauko Röyhkä", "Vesa-Matti Loiri", "Lauri Tähkä"])
k("levytuottaja", "Nimeä levytuottaja", "tuottaja", [],
  ["Quincy Jones", "George Martin", "Phil Spector", "Rick Rubin", "Dr. Dre", "Max Martin", "Timbaland", "Pharrell Williams", "Brian Eno"],
  "Nimeä suomalainen levytuottaja", ["Jori Sjöroos", "Jukka Immonen", "Hiili Hiilesmaa", "Jussi Vuola", "Rake", "Tuomas Kauppinen", "Pete Parkkonen"])

# Käsin korjatut suosiot kärkipäässä: (lista, nimi) -> kerroin.
KORJAUS = {}

# ---------------------------------------------------------------- apufunktiot


def qid(uri):
    return uri.rsplit("/", 1)[1]


def vals(idt):
    return " ".join("wd:" + q for q in idt)


def palat(xs, n):
    xs = list(xs)
    for i in range(0, len(xs), n):
        yield xs[i:i + n]


def erat(idt, n):
    """Vakaat erät: kohteen lisääminen muuttaa vain yhtä erää (välimuisti säilyy)."""
    idt = list(idt)
    korit = max(1, len(idt) // n)
    korit = 1 << max(0, korit.bit_length() - 1)
    out = [[] for _ in range(korit)]
    for q in sorted(idt):
        out[int(q[1:]) % korit].append(q)
    for kori in out:
        yield from palat(kori, int(n * 2.5))


_sulku = {}


def sulkeuma(juuret, pois=()):
    """Juurien alaluokat (P279*) ilman poissuljettujen alapuita."""
    def yksi(q):
        if q not in _sulku:
            _sulku[q] = {qid(r["g"]) for r in wd.sparql(f"SELECT ?g WHERE {{ ?g wdt:P279* wd:{q} }}")}
        return _sulku[q]
    out = set()
    for q in juuret:
        out |= yksi(q)
    for q in pois:
        out -= yksi(q)
    return out


def nrm(s):
    s = unicodedata.normalize("NFD", str(s).lower().replace("&", " ja "))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


FILTTERI = """?x wikibase:sitelinks ?s.
  OPTIONAL { ?art schema:about ?x; schema:isPartOf <https://fi.wikipedia.org/>. }
  FILTER(?s >= 10 || BOUND(?art))"""


def hae_ominaisuudella(ominaisuus, arvot, tyyppi, koko=60):
    """{kohde: set(arvot)} niille, joilla ominaisuus saa jonkin arvoista.
    tyyppi 'h' = henkilöt, 'y' = yhtyeet."""
    tulos = {}
    if tyyppi == "h":
        tyyppiehto = "?x wdt:P31 wd:Q5."
    else:
        tyyppiehto = f"?x wdt:P31 ?t. VALUES ?t {{ {vals(YHTYELUOKAT)} }}"
    for osa in palat(sorted(arvot), koko):
        r = wd.sparql(f"""SELECT DISTINCT ?x ?g WHERE {{ VALUES ?g {{ {vals(osa)} }}
          ?x p:{ominaisuus}/ps:{ominaisuus} ?g. {tyyppiehto} {FILTTERI} }}""")
        for x in r:
            tulos.setdefault(qid(x["x"]), set()).add(qid(x["g"]))
    return tulos


# ---------------------------------------------------------------- en.wikipedian listasivut

# sivu -> (lista, tagit)
ENLISTAT = {
    "heavy metal bands": ("metalli", ["g-heavy"]), "black metal bands, 0–K": ("metalli", ["g-black"]),
    "black metal bands, L–Z": ("metalli", ["g-black"]), "death metal bands, !–K": ("metalli", ["g-death"]),
    "death metal bands, L–Z": ("metalli", ["g-death"]), "melodic death metal bands": ("metalli", ["g-melodeath"]),
    "thrash metal bands": ("metalli", ["g-thrash"]), "power metal bands": ("metalli", ["g-power"]),
    "symphonic metal bands": ("metalli", ["g-sinfoninen"]), "nu metal bands": ("metalli", ["g-numetal"]),
    "glam metal bands and artists": ("metalli", ["g-glam"]), "doom metal bands": ("metalli", ["g-doom"]),
    "folk metal bands": ("metalli", ["g-folkmetal"]), "progressive metal artists": ("metalli", ["g-progemetal"]),
    "metalcore bands": ("metalli", ["g-metalcore"]), "gothic metal bands": ("metalli", ["g-gootti"]),
    "alternative metal artists": ("metalli", ["g-altmetal"]), "speed metal bands": ("metalli", ["g-speed"]),
    "industrial metal bands": ("metalli", ["g-industrial"]), "Viking metal bands": ("metalli", ["g-viikinki"]),
    "grindcore bands": ("metalli", ["g-grindcore"]),
    "punk rock bands, 0–K": ("punk", []), "punk rock bands, L–Z": ("punk", []),
    "hardcore punk bands": ("punk", ["g-hardcore"]), "pop punk bands": ("punk", ["g-poppunk"]),
    "post-punk bands": ("punk", ["g-postpunk"]), "hip-hop groups": ("hiphop", []),
    "hip-hop musicians": ("hiphop", []), "grunge bands": ("grunge", []),
    "hard rock musicians (A–M)": ("hardrock", []), "hard rock musicians (N–Z)": ("hardrock", []),
    "progressive rock artists": ("progerock", []), "Britpop musicians": ("britpop", []),
    "shoegaze musicians": ("vaihtoehtorock", ["g-shoegaze"]), "emo artists": ("emo", []),
    "gothic rock artists": ("goottirock", []), "Eurodance artists": ("eurodance", []),
    "disco artists (0–E)": ("disko", []), "disco artists (F–K)": ("disko", []),
    "disco artists (L–R)": ("disko", []), "disco artists (S–Z)": ("disko", []),
    "funk musicians": ("funk", []), "soul musicians": ("soul", ["g-soul"]), "blues musicians": ("blues", []),
    "country music performers": ("country", []), "reggae musicians": ("reggae", []),
    "ska musicians": ("reggae", ["g-ska"]), "South Korean idol groups (2000s)": ("kpop", []),
    "South Korean idol groups (2010s)": ("kpop", []), "South Korean idol groups (2020s)": ("kpop", []),
    "boy bands": ("poikabandit", []), "girl groups": ("tyttobandit", []),
    "new wave artists": ("uusiaalto", []), "synth-pop artists": ("uusiaalto", ["g-synthpop"]),
    "rock and roll artists": ("rockandroll", []), "psychedelic rock artists": ("psykedeelinen", []),
    "garage rock bands": ("garagerock", []), "industrial music bands": ("industrial", []),
    "indie rock musicians": ("vaihtoehtorock", ["g-indie"]), "alternative rock artists": ("vaihtoehtorock", []),
    "jazz musicians": ("jazz", []), "jazz pianists": ("jazz", []), "jazz saxophonists": ("jazz", []),
    "jazz guitarists": ("jazz", []), "jazz trumpeters": ("jazz", []), "jazz drummers": ("jazz", []),
    "jazz bassists": ("jazz", []), "glam rock artists": ("glamrock", []),
    "trance artists": ("elektroninen", ["g-trance"]), "house music artists": ("elektroninen", ["g-house"]),
    "dubstep musicians": ("elektroninen", ["g-dubstep"]), "drum and bass artists": ("elektroninen", ["g-dnb"]),
    "ambient music artists": ("elektroninen", ["g-ambient"]),
    "electronic music performers": ("elektroninen", []), "trap musicians": ("hiphop", ["g-trap"]),
    "gangsta rap artists": ("hiphop", ["g-gangsta"]), "reggaeton musicians": ("latino", ["g-reggaeton"]),
    "tango musicians": ("tango", []), "folk rock artists": ("folkrock", []),
}


def raaka(sivu, syvyys=0):
    """Kuten _raaka, mutta seuraa uudelleenohjauksen."""
    t = _raaka(sivu)
    m = re.match(r"(?i)\s*#redirect\s*\[\[([^\]#|]+)", t)
    return raaka(m.group(1).strip(), syvyys + 1) if m and syvyys < 2 else t


def _raaka(sivu):
    """en.wikipedian raakateksti välimuistista tai verkosta; '' jos ei saada."""
    p = Path(wd.VM) / ("enraw_" + sivu.replace("/", "_") + ".txt")
    if p.exists():
        return p.read_text()
    u = "https://en.wikipedia.org/w/index.php?action=raw&title=" + quote(sivu.replace(" ", "_"))
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": wd.UA}), timeout=60) as r:
            t = r.read().decode()
    except urllib.error.HTTPError as e:
        print("  listasivu", sivu, e.code, flush=True)
        if e.code != 404:
            return ""
        t = ""
    except OSError:
        return ""
    p.write_text(t)
    time.sleep(3)
    return t


def enwiki_listat():
    """{q: {(lista, tagi|None)}} listasivujen linkeistä."""
    otsikot = {}
    for sivu, (lista, tagit) in ENLISTAT.items():
        t = raaka("List of " + sivu)
        t = re.split(r"(?m)^==\s*(?:See also|References|External links|Notes)\s*==", t)[0]
        t = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>|<!--.*?-->", "", t, flags=re.S)
        for en, _, _ in wikiparse.linkit(t):
            en = (en or "").split("#")[0].strip().replace("_", " ")
            if not en or ":" in en[:12] or en.startswith(("List of", "Lists of")):
                continue
            otsikot.setdefault(en[0].upper() + en[1:], set()).update([(lista, x) for x in tagit] or [(lista, None)])
    out = {}
    for osa in palat(sorted(otsikot), 100):
        arvot = " ".join("<https://en.wikipedia.org/wiki/%s>" % quote(o.replace(" ", "_"), safe="(),'!-.") for o in osa)
        for r in wd.sparql(f"SELECT ?en ?x WHERE {{ VALUES ?en {{ {arvot} }} ?en schema:about ?x. }}"):
            o = unquote(r["en"].rsplit("/wiki/", 1)[1]).replace("_", " ")
            out.setdefault(qid(r["x"]), set()).update(otsikot.get(o, ()))
    return out


# ---------------------------------------------------------------- tunnistus kuvauksista

# lista -> säännöllinen lauseke, jonka pitää näkyä kuvauksessa tai artikkelin alussa
SANAT = {
    "metalli": r"metal|metalli|metalcore|grindcore", "hiphop": r"\brap|hip[ -]?hop|räpp", "jazz": r"jazz",
    "punk": r"punk", "country": r"country (music|singer|artist|band|duo|group)|country[ -](pop|rock)|kantri|bluegrass",
    "reggae": r"reggae|dancehall|\bska\b", "grunge": r"grunge", "kpop": r"south korean|k-pop|eteläkorealai",
    "jpop": r"japanese|j-pop|japanilai", "blues": r"blues", "soul": r"\bsoul\b|r&b|rhythm and blues",
    "disko": r"\bdisco\b|disko", "funk": r"funk",
    "elektroninen": r"electronic|\bdj\b|techno|house music|trance|\bedm\b|synth|ambient|elektro|tekno|dubstep|drum and bass|eurodance",
    "hardrock": r"hard[ -]rock|heavy metal", "progerock": r"progressive|\bprog\b|progressiivi|progerock",
    "psykedeelinen": r"psychedel|psykedel", "glamrock": r"\bglam", "goottirock": r"goth|gootti",
    "folkrock": r"folk[ -]rock|folkrock", "vaihtoehtorock": r"alternative|indie|grunge|vaihtoehto|shoegaze|britpop",
    "uusiaalto": r"new wave|synth|post-punk|uuden aallon|syntikka", "britpop": r"britpop",
    "eurodance": r"eurodance|dance (act|music|group|project)", "iskelma": r"schlager|iskelm|dansband",
    "tango": r"tango", "rockandroll": r"rock and roll|rock 'n' roll|rock'n'roll|rockabilly",
    "emo": r"\bemo\b|pop punk|post-hardcore", "gospel": r"gospel", "latino": r"\blatin|reggaeton|salsa|bachata|latino",
    "garagerock": r"garage", "industrial": r"industrial", "chanson": r"chanson",
    "bossanova": r"bossa|samba", "fado": r"\bfado", "flamenco": r"flamenco", "tanssipop": r"dance[ -]pop|tanssipop|pop (singer|star|girl group)",
    # roolit
    "kitaristi": r"guitarist|kitaristi", "rumpali": r"drummer|rumpali", "basisti": r"bassist|bass guitar|basisti",
    "pianisti": r"pianist|pianisti", "dj": r"\bdj\b|disc jockey|deejay",
    "oopperalaulaja": r"opera|soprano|\btenor\b|baritone|mezzo|contralto|ooppera|sopraano",
    "kapellimestari": r"\bconductor\b|kapellimestari", "viulisti": r"violinist|fiddler|viulisti",
    "saksofonisti": r"saxophon|saksofon", "trumpetisti": r"trumpet", "kosketinsoittaja": r"keyboard|kosketinsoit|synthesi[sz]er",
    "sellisti": r"cellist|sellisti", "urkuri": r"\borganist|urkuri", "harmonikka": r"accordion|harmonikka|haitari",
    "huilisti": r"flautist|flutist|huilisti", "lauluntekija": r"singer[- ]songwriter|singer and songwriter|singer, songwriter|lauluntekijä",
    "tuottaja": r"record producer|music producer|levytuottaja|musiikkituottaja|producer", "rappari": r"rapper|räppär",
}
SOITTAJAT = {"kitaristi", "rumpali", "basisti", "pianisti", "viulisti", "saksofonisti", "trumpetisti",
             "kosketinsoittaja", "sellisti", "urkuri", "harmonikka", "huilisti"}


def alku(teksti):
    """Kaksi ensimmäistä virkettä."""
    return " ".join(re.split(r"(?<=[a-zä0-9)]{3}\.)\s+(?=[A-ZÅÄÖ])", teksti)[:2])


def intro(otsikko, haku):
    """en.wikipedia-artikkelin tiivistelmä (REST summary) välimuistilla."""
    avain = hashlib.sha1(("intro:" + otsikko).encode()).hexdigest()
    p = Path(wd.VM) / (avain + ".json")
    if p.exists():
        return json.loads(p.read_text()).get("extract", "")
    if not haku[0]:
        return ""
    u = "https://en.wikipedia.org/api/rest_v1/page/summary/" + quote(otsikko.replace(" ", "_"), safe="")
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": wd.UA}), timeout=30) as r:
            t = json.load(r).get("extract", "")
    except urllib.error.HTTPError as e:
        if e.code != 404:
            haku[1] += 1
            time.sleep(min(60, 5 * haku[1]))
            if haku[1] > 25:
                haku[0] = False
            return ""
        t = ""
    except OSError:
        return ""
    haku[1] = 0
    p.write_text(json.dumps({"extract": t}))
    time.sleep(0.25)
    return t


# ---------------------------------------------------------------- haku


def main():
    global YHTYELUOKAT
    YHTYELUOKAT = sorted(sulkeuma([YHTYE], EI_YHTYE))
    print("yhtyeluokkia", len(YHTYELUOKAT), flush=True)

    jasenet = {}      # lista -> {q: {"via": set(...)}}
    alatagit = {}     # lista -> {tagi: set(tyylit)}
    for lista, (juuret, pois, alat) in TYYLIT.items():
        G = sulkeuma(list(juuret) + [j for js in alat.values() for j in js], pois)
        alatagit[lista] = {t: sulkeuma(js) for t, js in alat.items()}
        m = {}
        for tyyppi in "hy":
            for q, gs in hae_ominaisuudella("P136", G, tyyppi).items():
                m.setdefault(q, {"g": set(), "via": set()})["g"] |= gs
        jasenet[lista] = m
        print(f"tyyli {lista}: {len(G)} tyyliä, {len(m)} artistia", flush=True)

    # Yhtyetyypit P31: poikabändi, tyttöbändi.
    for lista, luokka in [("poikabandit", "Q216337"), ("tyttobandit", "Q641066")]:
        C = sulkeuma([luokka])
        m = {}
        for osa in palat(sorted(C), 60):
            for x in wd.sparql(f"""SELECT DISTINCT ?x WHERE {{ VALUES ?c {{ {vals(osa)} }} ?x wdt:P31 ?c. {FILTTERI} }}"""):
                m.setdefault(qid(x["x"]), {"g": set(), "via": {"tyyppi"}})
        for x in wd.sparql(f"""SELECT DISTINCT ?x WHERE {{ ?x p:P136/ps:P136 wd:{luokka}. {FILTTERI} }}"""):
            m.setdefault(qid(x["x"]), {"g": set(), "via": {"tyyppi"}})
        jasenet[lista] = m
        print(f"tyyppi {lista}: {len(m)}", flush=True)

    roolisulku = {}
    for lista, (amm, amm_pois, soit, soit_pois) in ROOLIT.items():
        O = sulkeuma(amm, amm_pois)
        roolisulku[lista] = O
        m = {}
        for q in hae_ominaisuudella("P106", O, "h", koko=40):
            m.setdefault(q, {"g": set(), "via": set()})["via"].add("ammatti")
        if soit:
            S = sulkeuma(soit, soit_pois)
            for q in hae_ominaisuudella("P1303", S, "h", koko=80):
                m.setdefault(q, {"g": set(), "via": set()})["via"].add("soitin")
        jasenet[lista] = m
        print(f"rooli {lista}: {len(m)}", flush=True)
    for lista, rooli in LISAA_ROOLI.items():
        for q in jasenet[rooli]:
            if "ammatti" in jasenet[rooli][q]["via"]:
                jasenet[lista].setdefault(q, {"g": set(), "via": set()})["via"].add("ammatti")
    roolisulku["laulaja"] = sulkeuma([LAULAJA])
    soitinsulku = {l: sulkeuma(ROOLIT[l][2], ROOLIT[l][3]) for l in ROOLIT if ROOLIT[l][2]}

    # en.wikipedian listasivut täydentävät.
    enl = enwiki_listat()
    print("listasivuilta kohteita", len(enl), flush=True)
    # Suomalaiset musiikkitoimijat: kuvaus kertoo tyylin, vaikka P136 puuttuisi.
    muusikot = sulkeuma(["Q639669", "Q177220", "Q2252262", "Q36834", "Q753110"])
    suomi = set()
    for osa in palat(sorted(muusikot), 40):
        suomi |= {qid(x["x"]) for x in wd.sparql(f"""SELECT DISTINCT ?x WHERE {{ VALUES ?g {{ {vals(osa)} }}
            ?x p:P106/ps:P106 ?g; wdt:P27 wd:Q33; wdt:P31 wd:Q5. {FILTTERI} }}""")}
    for osa in palat(YHTYELUOKAT, 40):
        suomi |= {qid(x["x"]) for x in wd.sparql(f"""SELECT DISTINCT ?x WHERE {{ VALUES ?t {{ {vals(osa)} }}
            ?x wdt:P495 wd:Q33; wdt:P31 ?t. {FILTTERI} }}""")}
    print("suomalaisia musiikkitoimijoita", len(suomi), flush=True)

    kaikki = sorted(set().union(suomi, enl, *[set(m) for m in jasenet.values()]))
    print("kohteita yhteensä", len(kaikki), flush=True)

    # Ominaisuudet: P31 P27 P495 P17 P21 P106 P1303 P734 P1477
    om = {q: {} for q in kaikki}
    for osa in erat(kaikki, 250):
        for r in wd.sparql(f"""SELECT ?x ?p ?v WHERE {{ VALUES ?x {{ {vals(osa)} }}
            VALUES (?p ?ps) {{ (p:P31 ps:P31) (p:P27 ps:P27) (p:P495 ps:P495) (p:P17 ps:P17) (p:P21 ps:P21)
              (p:P106 ps:P106) (p:P136 ps:P136) (p:P1303 ps:P1303) (p:P734 ps:P734) (p:P1477 ps:P1477) }}
            ?x ?p ?st. ?st ?ps ?v. }}"""):
            p = r["p"].rsplit("/", 1)[1]
            v = r["v"].rsplit("/", 1)[1] if r["v"].startswith("http://www.wikidata.org/entity/") else r["v"]
            om[qid(r["x"])].setdefault(p, set()).add(v)
    print("ominaisuudet haettu", flush=True)

    # Nimet
    nimi = {}
    for osa in erat(kaikki, 250):
        for r in wd.sparql(f"""SELECT ?x ?s ?fi ?en ?art WHERE {{ VALUES ?x {{ {vals(osa)} }}
            ?x wikibase:sitelinks ?s.
            OPTIONAL {{ ?x rdfs:label ?fi. FILTER(lang(?fi)="fi") }}
            OPTIONAL {{ ?x rdfs:label ?en. FILTER(lang(?en)="en") }}
            OPTIONAL {{ ?art schema:about ?x; schema:isPartOf <https://fi.wikipedia.org/>. }} }}"""):
            nimi[qid(r["x"])] = {k: r.get(k) for k in ("s", "fi", "en", "art")}
        for r in wd.sparql(f"""SELECT ?x ?al WHERE {{ VALUES ?x {{ {vals(osa)} }}
            ?x skos:altLabel ?al. FILTER(lang(?al)="fi") }}"""):
            nimi.setdefault(qid(r["x"]), {}).setdefault("alt", set()).add(r["al"])
    print("nimet haettu", flush=True)
    kuv = {}
    for osa in erat(kaikki, 250):
        for r in wd.sparql(f"""SELECT ?x ?d WHERE {{ VALUES ?x {{ {vals(osa)} }}
            ?x schema:description ?d. FILTER(lang(?d)="en" || lang(?d)="fi") }}"""):
            kuv.setdefault(qid(r["x"]), []).append(r["d"])
    enots = {}
    for osa in erat(kaikki, 250):
        for r in wd.sparql(f"""SELECT ?x ?a WHERE {{ VALUES ?x {{ {vals(osa)} }}
            ?a schema:about ?x; schema:isPartOf <https://en.wikipedia.org/>. }}"""):
            enots[qid(r["x"])] = unquote(r["a"].rsplit("/wiki/", 1)[1]).replace("_", " ")
    print("kuvaukset haettu", flush=True)

    # Sukunimien nimet (P734)
    suku_idt = sorted({v for o in om.values() for v in o.get("P734", ()) if re.fullmatch(r"Q\d+", v)})
    suku = {}
    for osa in palat(suku_idt, 300):
        for r in wd.sparql(f"""SELECT ?x ?l WHERE {{ VALUES ?x {{ {vals(osa)} }}
            ?x rdfs:label ?l. FILTER(lang(?l)="en" || lang(?l)="mul") }}"""):
            suku[qid(r["x"])] = r["l"]

    # Levytysmäärät (P175), lasketaan itse.
    lev = {}
    for osa in erat(kaikki, 150):
        for r in wd.sparql(f"SELECT ?x ?w WHERE {{ VALUES ?x {{ {vals(osa)} }} ?w wdt:P175 ?x }}"):
            q = qid(r["x"])
            lev[q] = lev.get(q, 0) + 1
    print("levytykset haettu", flush=True)

    yhtyeluokat = set(YHTYELUOKAT)
    roolit_tag = {t: roolisulku[l] if l in roolisulku else set() for t, l in ROOLITAGIT.items()}

    def tiedot(q):
        o, n = om[q], nimi.get(q, {})
        luokat = o.get("P31", set())
        if "Q5" in luokat:
            tyyppi = "henkilo"
        elif luokat & yhtyeluokat:
            tyyppi = "yhtye"
        else:
            return None
        art = n.get("art")
        otsikko = re.sub(r"\s*\([^)]*\)$", "", unquote(art.rsplit("/wiki/", 1)[1]).replace("_", " ")) if art else None
        nm = n.get("fi") or otsikko or n.get("en")
        if not nm or re.fullmatch(r"Q\d+", nm):
            return None
        al = set()
        for a in [n.get("en"), otsikko, n.get("fi")] + sorted(n.get("alt", ())):
            if a:
                al.add(a)
        for a in list(al):
            if re.match(r"(?i)the ", a):
                al.add(a[4:])
        tagit = {tyyppi}
        if tyyppi == "henkilo":
            sp = o.get("P21", set())
            if sp & {"Q6581072", "Q1052281"}:
                tagit.add("nainen")
            elif sp & {"Q6581097", "Q2449503"}:
                tagit.add("mies")
            maat = o.get("P27", set())
            # Sukunimi aliakseksi, jos se näkyy nimessä.
            sn = [suku[s] for s in o.get("P734", ()) if s in suku]
            for s in sn:
                if len(s) >= 5 and any(s in x for x in [nm, n.get("en") or ""]) and nrm(s) != nrm(nm):
                    al.add(s)
            if not sn:
                sanat = (n.get("en") or nm).split()
                if 2 <= len(sanat) <= 3 and len(sanat[-1]) >= 5 and sanat[-1][0].isupper() and sanat[-1].isalpha():
                    al.add(sanat[-1])
            for b in o.get("P1477", ()):
                if re.fullmatch(r"[A-Za-zÀ-ÿ .'\-]+", b) and nrm(b) != nrm(nm):
                    al.add(b)
            amm = o.get("P106", set())
            soit = o.get("P1303", set())
            for t, l in ROOLITAGIT.items():
                if amm & roolit_tag[t] or (l in soitinsulku and soit & soitinsulku[l]):
                    tagit.add(t)
        else:
            maat = o.get("P495", set()) | o.get("P17", set())
            if luokat & sulkeuma(["Q216337"]):
                tagit |= {"poikaryhma", "mies"}
            if luokat & sulkeuma(["Q641066"]):
                tagit |= {"tyttoryhma", "nainen"}
        tagit |= {m for m in maat if re.fullmatch(r"Q\d+", m)}
        al = sorted({a for a in al if nrm(a) and nrm(a) != nrm(nm)})
        s = int(n.get("s") or 0)
        pis = s * (1 + lev.get(q, 0)) * (1.5 if art else 1.0)
        return {"n": nm, "a": al, "pis": pis, "t": tagit, "q": q}

    perus = {}
    for q in kaikki:
        t = tiedot(q)
        if t:
            perus[q] = t

    # Listasivut ja kuvaukset lisäävät jäseniä.
    on_listalla = set()
    for q, paikat in enl.items():
        if q not in perus:
            continue
        t = perus[q]["t"]
        amm = om[q].get("P106", set())
        if "henkilo" in t and not amm & muusikot:
            continue
        for lista, tagi in paikat:
            info = jasenet[lista].setdefault(q, {"g": set(), "via": {"lista"}})
            on_listalla.add((lista, q))
            if tagi:
                info.setdefault("tagit", set()).add(tagi)
    lausekkeet = {l: re.compile(x, re.I) for l, x in SANAT.items()}
    for q in suomi:
        if q not in perus:
            continue
        teksti = " | ".join(kuv.get(q, []))
        for lista in TYYLIT:
            if lista not in ("kpop", "jpop", "tanssipop") and lausekkeet[lista].search(teksti):
                jasenet[lista].setdefault(q, {"g": set(), "via": {"kuvaus"}})

    # Artikkelien alut: listojen kärki, joiden kuvaus ei kerro asiaa, ja suomalaiset.
    haku = [os.environ.get("INTROT", "1") == "1", 0]
    tarve = []
    for i in range(150):
        for lista, m in jasenet.items():
            if lista not in lausekkeet:
                continue
            if i == 0:
                m_ = sorted((q for q in m if q in perus and q in enots
                             and not lausekkeet[lista].search(" | ".join(kuv.get(q, [])))),
                            key=lambda q: -perus[q]["pis"])
                tarve.append(m_)
    jono = []
    for i in range(150):
        jono += [m_[i] for m_ in tarve if i < len(m_)]
    jono += sorted((q for q in suomi if q in perus and q in enots), key=lambda q: -perus[q]["pis"])
    jono = list(dict.fromkeys(jono))
    print("artikkelialkuja tarvitaan", len(jono), flush=True)
    introt = {}
    for i, q in enumerate(jono):
        introt[q] = alku(intro(enots[q], haku))
        if i % 500 == 499:
            print("  introt", i + 1, flush=True)
    print("introt haettu", sum(1 for v in introt.values() if v), flush=True)
    for q in suomi:
        if q in perus and introt.get(q):
            for lista in TYYLIT:
                if lista not in ("kpop", "jpop", "tanssipop") and lausekkeet[lista].search(introt[q]):
                    jasenet[lista].setdefault(q, {"g": set(), "via": {"kuvaus"}})

    tunnetut = {}
    for kq in K:
        tunnetut.setdefault(kq["l"], set()).update(nrm(x) for x in kq["tunnetut"] + kq["suomi_tunnetut"])
    genret = {l: sulkeuma(list(j) + [x for js in al.values() for x in js], p) for l, (j, p, al) in TYYLIT.items()}

    listat = {}
    for lista, m in jasenet.items():
        lause = lausekkeet.get(lista)
        rivit = []
        for q, info in m.items():
            if q not in perus:
                continue
            b = perus[q]
            tagit = set(b["t"])
            omat = om[q].get("P136", set())
            for t, G in alatagit.get(lista, {}).items():
                if (info["g"] | omat) & G:
                    tagit.add(t)
            tagit |= info.get("tagit", set())
            nimet = {nrm(x) for x in [b["n"]] + b["a"]}
            tuttu = bool(nimet & tunnetut.get(lista, set()))
            ku = " | ".join(kuv.get(q, []))
            al = introt.get(q, "")
            osuma = 0.0
            if lause:
                if lause.search(ku) or lause.search(al):
                    osuma = 1.0
                    # soittaja, joka esitellään ensin laulajana tms.
                    if lista in SOITTAJAT and not lause.search(ku):
                        sana = lause.search(al).start()
                        muu = re.search(r"singer|songwriter|actor|actress|rapper", al, re.I)
                        if muu and muu.start() < sana:
                            osuma = 0.5
            taso, poista = 1.0, False
            if tuttu:
                pass
            elif lista in TYYLIT:
                osuus = len(omat & genret[lista]) / len(omat) if omat else 0.0
                listalla = (lista, q) in on_listalla
                if not osuma:
                    if listalla:
                        taso = min(1.0, 0.25 + osuus)
                    elif osuus >= 0.5:
                        taso = 0.7
                    elif osuus >= 0.25:
                        taso = 0.25
                    elif osuus >= 0.12 or not omat:
                        taso = 0.05
                    else:
                        poista = True
            elif lause and not osuma:
                taso = 0.03 if info["via"] == {"soitin"} else 0.08
            elif lause:
                taso = osuma
            if poista:
                continue
            pis = b["pis"]
            if tuttu:
                pis *= 2.0
            if "Q33" in tagit:
                pis *= 1.5
            rivit.append({"n": b["n"], "a": b["a"], "pis": pis, "taso": taso, "t": sorted(tagit), "q": q})
        # Epävarmat eivät nouse kärkeen: katto on varmojen 80. suurin suosio.
        varmat = sorted((r["pis"] for r in rivit if r["taso"] >= 1.0), reverse=True)
        katto = varmat[min(80, len(varmat) - 1)] if varmat else None
        for r in rivit:
            pis, taso = r.pop("pis"), r.pop("taso")
            if taso < 1.0:
                pis = min(pis, katto or pis) * taso ** 0.5 if taso >= 0.4 else min(pis, (katto or pis)) * taso * 2
            r["s"] = max(1, round(pis))
        rivit.sort(key=lambda r: -r["s"])
        listat[f"{AIHE}-{lista}"] = rivit
    return listat


# ---------------------------------------------------------------- kysymykset


def sopii(r, ehto):
    return all(set(ryhma) & set(r["t"]) for ryhma in ehto)


def kysymykset(listat):
    TAYDENNETYT = {l for sivu, (l, _) in ENLISTAT.items() if raaka("List of " + sivu)}
    out, raportti = [], []
    for kq in K:
        lid = f"{AIHE}-{kq['l']}"
        rivit = listat.get(lid, [])
        tyyliperuste = kq["l"] in TYYLIT or kq["l"] in ("poikabandit", "tyttobandit")
        if kq["l"] in KLASSINEN:
            paikat = ("klassinen", "klassinen")
        else:
            paikat = ("maailma", "suomi")
        for versio in ("perus", "suomi"):
            if versio == "suomi" and not kq["suomi"]:
                continue
            ehto = kq["ehto"] + ([["Q33"]] if versio == "suomi" else [])
            teksti = kq["k"] if versio == "perus" else kq["suomi"]
            qid_ = (kq["id"] if versio == "perus" else "suomalainen-" + kq["id"])
            qid_ = (qid_ if len(qid_) <= 40 else qid_[:40]).strip("-")
            sop = [r for r in rivit if sopii(r, ehto)]
            nimet = {nrm(x) for r in sop for x in [r["n"]] + r["a"]}
            tunnetut = kq["tunnetut"] if versio == "perus" else kq["suomi_tunnetut"]
            puuttuu = [t for t in tunnetut if nrm(t) not in nimet and nrm(re.sub(r"(?i)^the ", "", t)) not in nimet]
            raportti.append((qid_, len(sop), puuttuu, [r["n"] for r in sop[:8]]))
            if len(sop) < 30:
                continue
            q = {"id": qid_, "k": teksti, "l": lid, "p": paikat[versio == "suomi"]}
            if ehto:
                q["e"] = {"t": ehto}
            if (puuttuu and (tyyliperuste or len(puuttuu) >= 2)) or (
                    kq["l"] in TYYLIT and (kq["l"] not in TAYDENNETYT or (versio == "suomi" and len(sop) < 60))):
                q["vajaa"] = True
            out.append(q)
    return out, raportti


def tallenna(listat, kys):
    kaytetyt = {q["l"] for q in kys}
    data = {
        "aihe": AIHE,
        "lahteet": ["Wikidata SPARQL: P136 tyyli (alatyyleineen P279*), P106 ammatti, P1303 soitin, "
                    "P31 yhtyetyyppi, kuvaukset; suosio sitelinks × (1 + P175-levytysten määrä), "
                    "painotettuna sillä, mainitaanko tyyli/rooli kuvauksessa",
                    "en.wikipedia: artikkelien alut (tyylin ja roolin varmistus)"]
        + ["en.wikipedia: List of " + s for s in ENLISTAT if raaka("List of " + s)],
        "listat": {l: [{k: v for k, v in r.items() if k != "q"} for r in rivit]
                   for l, rivit in listat.items() if l in kaytetyt},
        "kysymykset": kys,
    }
    ULOS.parent.mkdir(parents=True, exist_ok=True)
    ULOS.write_text(json.dumps(data, ensure_ascii=False, indent=None, separators=(",", ":")))


if __name__ == "__main__":
    listat = main()
    kys, raportti = kysymykset(listat)
    for qid_, n, puuttuu, karki in raportti:
        merkki = "" if n >= 30 else "  <30, POIS"
        print(f"{qid_:40} {n:6}{merkki}  kärki: {', '.join(karki[:6])}")
        if puuttuu:
            print(f"{'':40}   puuttuu: {', '.join(puuttuu)}")
    tallenna(listat, kys)
    print(len(kys), "kysymystä,", len({q['l'] for q in kys}), "listaa ->", ULOS)
