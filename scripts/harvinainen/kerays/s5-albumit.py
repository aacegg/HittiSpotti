"""Levyjahdin albumikysymysten toinen täydennys: julkaisuvuodet, suomalaiset soundtrackit ja kärki.

    python3 scripts/harvinainen/kerays/s5-albumit.py mb    (MusicBrainzin release-groupit välimuistiin, jatkaa kesken jäänyttä)
    python3 scripts/harvinainen/kerays/s5-albumit.py tee   (data/korjaukset/s5-albumit.json)

Välimuisti: valimuisti/s5.sqlite.mb. Artistilista ja haut tulevat r4-albumit.py:stä.
Julkaisuvuosi on MusicBrainzin release-groupin first-release-date. Pelin listat
luetaan hakemistosta PELI (oletus valimuisti/peli).
"""
import importlib.util, json, os, sys
from pathlib import Path

HAK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HAK))
os.environ["DEEZER_KANTA"] = str(HAK / "valimuisti" / "s5.sqlite")
os.environ.setdefault("PELI", str(HAK / "valimuisti" / "peli"))
_s = importlib.util.spec_from_file_location("r4", HAK / "kerays" / "r4-albumit.py")
r4 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(r4)
nrm = r4.nrm

SUOMI_N, ULKO_N = 260, 330


def muistin_idt():
    """r4:n mb_idt välimuistista. Kyselyn sanajärjestys vaihtelee ajoittain (set), joten luetaan kaikki tallennetut vastaukset."""
    ids = {}
    for u, d in r4.db.execute("SELECT u, d FROM mb WHERE u LIKE 'SELECT DISTINCT ?l ?p ?m ?s%'"):
        fi = "wd:Q33" in u
        for r in json.loads(d):
            ids.setdefault((nrm(r["l"]), fi), {})[r["m"]] = int(r["s"])
    return {k: sorted(v, key=lambda m: -v[m]) for k, v in ids.items()}


def haku(vain=False):
    """[(artisti, suomalainen, sija, release-group)] tunnetuimmille artisteille."""
    idt, out = muistin_idt() if vain else r4.mb_idt(), []
    # Suomalaiset ja ulkomaiset lomittain, tunnetuimmat ensin.
    a = [x for x in r4.artistit() if x[2] < (SUOMI_N if x[1] else ULKO_N)]
    for i, (n, fi, sija) in enumerate(sorted(a, key=lambda x: x[2])):
        for m in idt.get((nrm(n.replace("*", "")), fi), [])[:3]:
            off = 0
            while True:
                d = r4.mb("release-group", vain, artist=m, type="album", limit=100, offset=off,
                          **{"release-group-status": "website-default"})
                out += [(n, fi, sija, g) for g in d.get("release-groups", [])]
                off += 100
                if off >= d.get("release-group-count", 0) or off >= 400:
                    break
            if d.get("release-group-count"):
                break
        if i % 25 == 0 and not vain:
            print("levyt", i, len(a), n, len(out), flush=True)
    return out


TULOS = HAK / "data" / "korjaukset" / "s5-albumit.json"

# Nämä ovat metallia tai kovaa rockia, vaikka r4:n kärjessä ei ole m-merkkiä.
METALLIA = {nrm(x) for x in ("The 69 Eyes", "Hanoi Rocks", "Led Zeppelin", "Bon Jovi", "Kiss", "Linkin Park", "Aerosmith", "Van Halen",
                             "Scorpions", "Alice Cooper", "Alice in Chains", "Rage Against the Machine", "Meat Loaf")}
# Monen artistin samannimiset levyt: ei jaeta osiin.
EI_JAETA = {"greatest hits", "gold", "singles", "the singles", "celebration"}


def levyhakemisto():
    """nimi (n0) -> [(artisti, vuosi, tyypit, suomalainen, kieliversioita)] Wikidatan kaikista albumeista ja MusicBrainzin hausta."""
    import collections, pickle
    albumit, esittajat, _ = pickle.load(open(HAK / "valimuisti" / "levyt-wd.pkl", "rb"))
    H = collections.defaultdict(list)
    for x in albumit.values():
        nimi = x.get("nfi") or x.get("nmul") or x.get("nen")
        for p in x.get("p", ()):
            if nimi and p in esittajat and esittajat[p]["nimet"]:
                e = esittajat[p]
                n = e.get("n") or sorted(e["nimet"], key=len)[0]
                for m in {x.get("nfi"), x.get("nmul"), x.get("nen")} - {None}:
                    H[r4.n0(m)].append((n, x.get("v"), x["tyyppi"] - {""}, "Q33" in e["m"], x["s"]))
    return H


def puhdas(n):
    while r4.SIISTI.sub("", n).strip() not in (n, ""):
        n = r4.SIISTI.sub("", n).strip()
    return n.replace("\u2019", "'").replace("\u2010", "-")


def nimitagit(n, fi):
    """Nimestä luettavat tagit samoilla säännöillä kuin r4:ssä."""
    import re
    pelkka = re.sub(r"\s*[\(\[].*?[\)\]]\s*", " ", n).strip() or n
    m, t = nrm(pelkka), set()
    if len(m.split()) == 1 and len(pelkka.split()) == 1:
        t.add("yksisana")
    if r4.LUKU.search(m) or re.search(r"\s(I|V|X)$", pelkka) or pelkka in ("V", "X", "XV"):
        t.add("numero")
    if r4.VARIT.search(m) or fi and r4.VARIT_FI.search(m):
        t.add("vari")
    return t


# ---------------- Käsin tehty osa ----------------

# kohde: saman levyn muut painokset, jotka olivat listalla omina riveinään
YHTEEN = {
    "levyt-albumit": {
        "Thriller": ["Thriller 25"],
        "The Dark Side of the Moon": ["The Dark Side of the Moon 50th Anniversary", "Dark side of the Moon"],
        "The Wall": ["Pink Floyd – The Wall"],
        "Bad": ["Bad 25"],
        "Sgt. Pepper's Lonely Hearts Club Band": ["Sgt. Pepper's Lonely Hearts Club Band: 50th Anniversary Edition", "Sgt. Pepper's"],
        "OK Computer": ["OK Computer OKNOTOK 1997 2017"],
        "The Joshua Tree": ["Joshua Tree"],
        "Gold": ["ABBA Gold", "Abba Gold Anniversary Edition", "Gold – Greatest Hits"],
        "Greatest Hits": ["The Greatest Hits", "Whitney The Greatest Hits", "Al Green's Greatest Hits", "Elton John's Greatest Hits"],
        "Legend": ["The Legend"],
        "Jare Henrik Tiihonen 2": ["JHT2"],
        "Use Your Illusion I": ["Use Your Illusion"],
        "Viva la Vida or Death and All His Friends": ["Viva la Vida"],
        "Ziggy Stardust": ["Ziggy Stardust: The Motion Picture", "The Rise and Fall of Ziggy Stardust and the Spiders from Mars"],
        "Exile on Main St.": ["Exile On Main Street", "Exile On Main Street (2010 Re-Mastered)"],
        "Deep Purple In Rock": ["In Rock"],
        "Polaris": ["Polaris + Polaris Live"],
        "Tuulten viemää": ["Tuulten Viemää - 1994 Juhlapainos"],
        "The Marshall Mathers LP 2": ["The Marshall Mathers LP2"],
        "Before the Storm": ["Before the Storm, Special Edition"],
        "The River": ["The Ties That Bind: The River Collection"],
        "Music": ["Music (Songs From And Inspired By The Motion Picture)"],
    },
    "levyt-kokoelma": {
        "Greatest Hits": ["Whitney The Greatest Hits"],
        "Gold": ["Gold – Greatest Hits", "ABBA Gold: Greatest Hits"],
        "Greatest Hits II": ["Greatest Hits 2"],
        "The Essential Michael Jackson": ["The Essential"], "History: Past, Present and Future, Book I": ["History"],
        "The Platinum Collection": ["Platinum Collection"], "Tähtisarja - 30 Suosikkia": ["30 Suosikkia"],
        "The Singles Collection": ["The Singles Box"], "Queen": ["The Queen"], "The Album": ["Album"], "Stories": ["The Stories"],
    },
}
# Tuntematon levy vei tutun levyn puhekielisen nimen: rivi saa artistin nimensä perään.
UUSI_NIMI = {
    "The Black Album": "Prince", "Black Album": "Kari Peitsamo", "Musta albumi": "Julma Henri", "Twenty One": "Mystery Jets",
    "Imaginarium": "", "SIGN": "", "3": "", "Human": "", "Human Nature": "", "F.A.M.E.": "Chris Brown", "3.0": "Marc Anthony", "The War": "EXO",
}
# "nimi|toinen asu;tagit;suosio"
KASIN = {
    "levyt-soundtrack": """
Levottomat|Levottomat soundtrack|Levottomat 1;;128
Pahat pojat;;108
Kulkuri ja joutsen|Lauluja elokuvasta Kulkuri ja joutsen;;93.5
Tyttö sinä olet tähti|Tyttö, sinä olet tähti;;87.5
Menolippu Mombasaan;;85.5
Risto Räppääjä;;101.5
Napapiirin sankarit|Musiikkia elokuvasta Napapiirin sankarit;;80.5
Rentun ruusu|Rentun Ruusu -elokuva;;82.5
Tuntematon sotilas|Unknown Soldier;;83.5
Kummeli Stories|Kummeli;;78.5
Vares|Musiikkia elokuvasta Vares|Vares yksityisetsivä;;74.5
Juice|Musiikkia elokuvasta Juice|Juice-elokuva;;72.5
FC Venus;;68.5
Hevi reissu|Heavy Trip;;66.5
Pitkä kuuma kesä;;64.5
Levottomat 3|Levottomat kolme;;63.5
Matti|Musiikkia elokuvasta Matti|Matti Nykänen;;62.5
Nousukausi;;58.5
Minä ja Morrison;;57.5
Kuutamolla;;56.5
Helmiä ja sikoja;;55.5
Rölli ja metsänhenki|Rölli;;60.5
Rölli ja kultainen avain;;45.5
Leningrad Cowboys Go America|Leningrad Cowboys;;61.5
Rukajärven tie;;54.5
Iron Sky;;70.5
Hymypoika;;44.5
Vieraalla maalla;;40.5
Keisarikunta|Keisarikunta: Ei oltu niin kuin muut;;42.5
Kukkia ja sidontaa|Kukkia & sidontaa;;43.5
Koti-ikävä;;41.5
Miehen työ;;38.5
Äijät;;36.5
Sooloilua;;42.2
Toinen jalka haudasta;;40.2
Tulitikku;;30.5
Minä rakastan sinua;;26.5
Kenen joukossa seisot|Musiikkia elokuvasta Kenen joukossa seisot;;38.2
V2 Jäätynyt enkeli|Jäätynyt enkeli|Musiikkia elokuvasta V2 Jäätynyt enkeli|V2;;48.5
Roskisprinssi|Musiikkia elokuvasta Roskisprinssi;;46.5
Kesäkaverit;;43.2
Risto Räppääjä ja liukas Lennart;;52.5
Risto Räppääjä ja viileä Venla;;50.5
Risto Räppääjä ja polkupyörävaras;;51.5
Risto Räppääjä ja pullistelija;;49.5
Risto Räppääjä ja villi kone;;47.5
Sibelius;;53.5
Poika ja ilves;;52.2
Levoton Tuhkimo|Musiikkia elokuvasta Levoton Tuhkimo;;59.5
Rokkidiggari;;35.5
Mona ja palavan rakkauden aika;;24.5
Bad Luck Love;;34.5
Young Love;;24.2
Juha;;39.5
Äideistä parhain;;44.2
Lupaus;;50.2
Musta jää|Black Ice;;46.2
Teit meistä kauniin;;58.2
JVG – Vuodet ollu tuulisii|Vuodet ollu tuulisii|JVG;;54.2
Lapua 1976;;30.2
Tyttö nimeltä Varpu;;35.2
Tove;;45.2
Star Wreck: In the Pirkinning|Star Wreck;;43.8
Matti Pellonpää: Boheemi elää|Boheemi elää;;33.5
Euthanizer|Armomurhaaja;;30.8
Adalminan helmi;;29.5
Lumikuningatar|Music From the Film the Snow Queen;;40.8
Stormskerry Maja|Myrskyluodon Maija;;59.2
Herra Heinämäki ja leijonatuuliviiri;;36.2
Raid|Musiikkia elokuvasta Raid;;52.8
Shrek 2;;72.2
Cars|Autot;;94.5
The Commitments;;48.2
Across the Universe;;44.8
Yesterday;;46.8
Pinocchio;;55.2
Bambi;;56.2
Snow White and the Seven Dwarfs|Lumikki|Lumikki ja seitsemän kääpiötä;;60.2
Cinderella|Tuhkimo;;57.2
Singin' in the Rain|Laulavat sadepisarat;;45.8
The Wizard of Oz|Ihmemaa Oz;;48.8
Lilo & Stitch;;62.2
101 Dalmatians|101 dalmatialaista;;49.2
The Aristocats|Aristokatit;;47.2
My Fair Lady;;46.4
Fiddler on the Roof|Viulunsoittaja katolla;;41.2
Monsters, Inc.|Monsterit Oy|Monsters Inc;;42.6
A Bug's Life|Ötökän elämää;;24.6
Taxi Driver|Taksikuski;;31.6
Apocalypse Now|Ilmestyskirja. Nyt.|Ilmestyskirja nyt;;32.6
Platoon|Nuoret sotilaat;;22.6
Full Metal Jacket;;23.6
Good Morning, Vietnam|Hyvää huomenta Vietnam;;33.6
Out of Africa|Minun Afrikkani;;34.6
Sleepless in Seattle|Uneton Seattlessa;;26.6
Cabaret;;37.6
Can't Stop the Music;;18.6
Willy Wonka & the Chocolate Factory|Willy Wonka|Wonka;;27.6
Charlie and the Chocolate Factory|Jali ja suklaatehdas;;28.6
Fight Club;;25.6
Gone Girl;;12.6
Psycho;;21.6
Sinners;;20.6
The Polar Express|Napapiirin pikajuna;;22.8
Dr. Seuss' The Grinch|Grinch|The Grinch;;24.8
Cruella;;18.8
Raya and the Last Dragon|Raya|Raya ja viimeinen lohikäärme;;12.8
Elemental|Elementit;;12.9
Turning Red|Punainen;;12.7
Luca;;14.6
The Emoji Movie|Emoji-elokuva|Emoji;;8.6
500 Days of Summer|(500) Days of Summer;;16.6
The Italian Job;;13.6
""",
    "levyt-albumit": """
Tanssihitit (Smurffit)|Smurffit|Smurffit tanssihitit|Smurffien tanssihitit|Smurffihitit;suomi suomi-1990 v-1990 suomi-2000 v-2000 suomi-2010 v-2010;31.5
Hip hop hitit (Smurffit)|Smurffien hip hop hitit;suomi suomi-2000 v-2000;9
Avaruudessa (Smurffit)|Smurffit avaruudessa;suomi suomi-1990 v-1990;9
Number Ones;numero
Raskasta joulua;suomi-2010 v-2010;29.5
3. aste|Kolmas aste
Vain elämää|Vain elämää kausi 1|Vain elämää 1;suomi suomi-2010 v-2010 suomi-2020 v-2020
""",
    "levyt-kokoelma": """
Hits for Kids;;75
Kesähitit|Kesän hitit;;56.5
Suomipoppia|Suomipop|Suomi-pop|Suomipopin parhaat;;55.5
Kauneimmat joululaulut|Joululaulut;;58.5
80-luvun suursuosikit|80-luvun hitit|80-luvun parhaat|80-luvun suosikit;;57.5
90-luvun hitit|90-luvun parhaat|90-luvun suosikit;;49.5
Tangomarkkinat;;52.5
Suomirokkia|Suomirock|Suomi rock|Suomirokin parhaat;;50.5
NRJ Hits|NRJ;;54.5
Iskelmä Suomi|Iskelmä|Iskelmähitit|Suomi-iskelmä;;48.5
Eurovision Song Contest|Eurovision|Euroviisut|Euroviisuhitit;;47.5
Hittibuumi|Hitti Buumi;;45.5
Tenavatähti;;42.5
Joulun parhaat;;43.5
Kiss FM Hits|Kiss FM;;40.5
Kuschelrock|Kuschel Rock;;38.5
Kaikkien aikojen Suomihitit|Suomihitit|Suomi-hitit;;41.5
Rakkaimmat joululaulut;;35.5
Hittiparaati|Lasten hittiparaati;;34.5
Clubland;;33.5
Absolute Hits;;30.5
UMK – Uuden Musiikin Kilpailu|UMK|Uuden Musiikin Kilpailu;;31.5
Staraoke;;26.5
Emma-kokoelma|Emma;;24.5
80-luvun bilehitit|Bilehitit;;29.5
80-luvun Finnhits;;22.5
Loveradio;;21.5
Suuri suomalainen toivekonsertti|Toivekonsertti;;28.5
Ilosaarirock;;20.5
Metalliliitto;;27.5
U218 Singles|U218|18 Singles;;23.5
Twenty Five;;20.2
Echoes: The Best of Pink Floyd|Echoes;;32.5
Changesbowie|Changes;;20.8
Cross Road|Crossroad;;36.5
Simply the Best|Best of Tina Turner|Tina Turner greatest hits;;37.5
Highest Hopes – The Best of Nightwish|Best of Nightwish|Nightwish best of;;39.5
Jackpot;;27.8
Don't Bore Us - Get To the Chorus! Roxette's Greatest Hits|Best of Roxette|Roxette greatest hits|Don't bore us get to the chorus;;29.8
Best of the Beast;;25.8
Mothership;;25.2
Vuosikirja: 50 hittiä|Vuosikirja;;17.5
Kultainen 60-luku|60-luvun hitit|60-luvun parhaat;;32.8
70-luku: Suurten hittien vuosikymmen|70-luvun hitit|70-luvun parhaat;;32.2
Techno & Dance|Techno;;18.5
Jyrki Cool Dance|Cool Dance|Jyrki;;19.5
Dance Mania;;16.5
Dance Now!;;14.5
Baarikärpäsiä;;12.5
The Voice Hits|The Voice;;15.5
Coca-Cola Hits;;11.5
Kaikkien aikojen paras joululevy|Paras joululevy;;22.8
Kaikkien aikojen paras lastenlevy|Paras lastenlevy;;18.8
40 kaikkien aikojen lastenlaulua|Lastenlaulut|Lasten laulut|Lasten hitit;;36.8
Vain elämää joulu;;33.8
Suomen Euroviisut 1961–2006|Suomen euroviisut;;24.8
Radio Rock: Sahatuimmat|Radio Rock|Sahatuimmat;;16.8
Soundi CD|Soundi;;9.5
Maailman kauneimmat joululaulut;;21.8
Intiaanikesä;;10.5
Smurffit: Tanssihitit|Smurffit|Tanssihitit|Smurffihitit|Smurffien tanssihitit;;44.5
101 Power Ballads|Power Ballads|Rock Ballads;;31.8
Poptorin parhaat;;9.8
""",
}
# Samannimisistä levyistä tunnetuin: tämä artisti saa nimen ilman lisäystä.
PAALEVY = {"paranoid": "black sabbath", "circus": "britney spears", "faith": "george michael", "2001": "dr dre", "the album": "blackpink",
           "rush": "maneskin", "believe": "cher"}
# Suomalaisten elokuvien musiikkilevyjen vuodet (MusicBrainz, country:FI + secondarytype:soundtrack)
ST_VUODET = {
    "Levottomat": 2000, "Pahat pojat": 2003, "Kulkuri ja joutsen": 1999, "Tyttö sinä olet tähti": 2005, "Menolippu Mombasaan": 2002,
    "Napapiirin sankarit": 2010, "Rentun ruusu": 2001, "Kummeli Stories": 1995, "Vares": 2004, "Juice": 2018, "FC Venus": 2005,
    "Hevi reissu": 2018, "Pitkä kuuma kesä": 1999, "Levottomat 3": 2004, "Matti": 2006, "Nousukausi": 2003, "Minä ja Morrison": 2001,
    "Kuutamolla": 2002, "Helmiä ja sikoja": 2003, "Rölli ja kultainen avain": 2013, "Leningrad Cowboys Go America": 1989,
    "Rukajärven tie": 1999, "Hymypoika": 2003, "Vieraalla maalla": 2003, "Keisarikunta": 2004, "Kukkia ja sidontaa": 2004,
    "Koti-ikävä": 2005, "Miehen työ": 2007, "Äijät": 2007, "Sooloilua": 2008, "Toinen jalka haudasta": 2009, "Roskisprinssi": 2011,
    "Kesäkaverit": 2014, "Sibelius": 2003, "Poika ja ilves": 1999, "Salatut elämät": 2001,
}
# Säveltäjien levytykset eivät ole tavallisen pelaajan albumivastauksia.
EI_MB = {"jean sibelius", "sibelius", "johann sebastian bach", "ludwig van beethoven", "wolfgang amadeus mozart"}
# Lähteen vuosi on väärästä levystä (tarkistettu).
VUODET = {"Aikuinen nainen": 1982, "Play": 2025}
ALIAS = {
    "levyt-kokoelma": {
        "ELV1S: 30 No. 1 Hits": ["elvis 30 number one hits", "elvis number ones", "30 number 1 hits"],
        "O, Yeah! – Ultimate Aerosmith Hits": ["o yeah", "oh yeah"],
        "Parhaat Palat - Hittejä Levyiltä Ja Videoilta": ["fröbelin palikat"],
        "1962–1966": ["punainen tupla"], "1967–1970": ["sininen tupla"],
    },
    "levyt-soundtrack": {
        "The Lord of the Rings: The Two Towers": ["kaksi tornia", "two towers"],
        "The Lord of the Rings: The Return of the King": ["kuninkaan paluu", "return of the king"],
        "The Dark Knight": ["yön ritari"], "Les Misérables": ["kurjat"], "Sing": ["laula"],
        "The Hunchback of Notre Dame": ["notre damen kellonsoittaja"],
        "The Princess and the Frog – Original Songs and Score": ["prinsessa ja sammakko", "the princess and the frog"],
        "The Incredibles": ["ihmeperhe"], "Up": ["kohti korkeuksia", "up kohti korkeuksia"], "Ratatouille": ["rottatouille"],
        "Frozen 2": ["jäätynyt 2", "huurteinen seikkailu 2", "frozen ii"], "The Prince of Egypt": ["egyptin prinssi", "prinssi egyptiläinen"],
        "How to Train Your Dragon": ["näin koulutat lohikäärmeesi"], "Ice Age": ["jääkausi"], "Scarface": ["arpinaama"],
        "Goodfellas": ["mafiaveljet"], "The Good, the Bad and the Ugly": ["good bad ugly", "hyvät pahat ja rumat"],
        "Chariots of Fire": ["tulivaunut"], "City of Angels": ["enkelten kaupunki"], "A Clockwork Orange": ["kellopeli appelsiini"],
        "Harry Potter and the Chamber of Secrets": ["harry potter ja salaisuuksien kammio", "salaisuuksien kammio"],
        "Fantastic Beasts and Where to Find Them": ["ihmeotukset"], "Enchanted": ["lumottu"], "Maleficent": ["pahatar"],
        "Moana 2": ["vaiana 2"], "Zootopia": ["zootropolis"], "The Lego Movie": ["lego elokuva"],
        "The Chronicles of Narnia: The Lion, the Witch and the Wardrobe": ["narnia", "velho ja leijona"],
        "Tangled": ["kaksin karkuteillä", "tähkäpää"], "Home Alone": ["yksin kotona"], "Frozen": ["jäätynyt"],
    },
    "levyt-albumit": {"Human. :II: Nature.": ["human", "human nature"], "Kolme": ["3"], "The Fame": ["fame"], "The Rise and Fall of a Midwest Princess": ["midwest princess"], "808s & Heartbreak": ["808s"],
                      "Greatest Lovesongs Vol. 666": ["vol 666"], "Listen Without Prejudice Vol. 1": ["listen without prejudice"],
                      "Thank U, Next": ["thankunext"], "Number Ones": ["numbers ones"]},
    "alb-queen": {"A Night at the Opera": ["opera", "yö oopperassa", "night at opera"], "A Kind of Magic": ["magic"]},
    "alb-the-beatles": {"Sgt. Pepper’s Lonely Hearts Club Band": ["kersantti pepper", "lonely hearts club band"],
                        "Yellow Submarine (Remastered 2009)": ["keltainen sukellusvene"]},
    "alb-metallica": {"Metallica": ["musta levy", "musta"], "Hardwired… to Self‐Destruct": ["hardwired"]},
}
SUOSIO = {
    # Samannimisen kokoelman takia listalla, mutta tuttu levy ei ole kokoelma.
    "levyt-kokoelma": {n: 2.95 for n in ("Black Sabbath", "2.0", "Kaunis, rietas, onnellinen", "Stories", "The Album", "Queen", "The Works",
                                         "Sitkeä sydän", "The Doors", "Nostalgia", "Henkilökohtaisesti")},
    "levyt-albumit": {
        "Metallica": 280, "Master of Puppets": 205, "The Number of the Beast": 114, "Hatebreeder": 89, "Follow the Reaper": 86,
        "Hate Crew Deathroll": 84, "Ride the Lightning": 74.5, "Kill 'Em All": 72.5, "...And Justice for All": 70.8, "Paranoid": 69,
        "Iron Maiden": 58.6, "Fear of the Dark": 57.7, "Powerslave": 56.6, "Are You Dead Yet?": 54.6, "Something Wild": 53.6,
        "Killers": 50.6, "Toxicity": 49.6, "Mutter": 48.4, "Ace of Spades": 47.4, "Reign in Blood": 46.4, "Painkiller": 45.6,
        "British Steel": 44.6, "Black Sabbath": 47.8, "Tales from the Thousand Lakes": 43.6, "Slipknot": 42.6, "Iowa": 41.6,
        "Ecliptica": 40.6, "Rust in Peace": 39.6, "Blooddrunk": 40.1, "Seventh Son of a Seventh Son": 41.2, "Brave New World": 40.8,
        "Piece of Mind": 41.4, "Dawn": 4, "Faith": 33, "2001": 30, "Circus": 31, "Believe": 30.5,
    },
    "albumit-eppu-normaali": {
        "Valkoinen Kupla": 160, "Kahdeksas Ihme": 125, "Rupisia Riimejä Karmeita Tarinoita": 115, "Aknepop": 105, "Reppu 2": 97,
        "Tie Vie": 91, "Akun Tehdas": 84, "Imperiumin Vastaisku": 77, "Studio Etana": 72, "Syvään Päähän": 68, "Mutala": 66,
        "Sadan Vuoden Päästäkin": 64, "Cocktail Bar": 63, "Maximum Jee&Jee": 61, "Ratina": 50,
    },
}
TAGI_POIS = {
    "Terra": "metalli", "Hiekka": "metalli suomimetalli", "Kiila": "metalli suomimetalli", "Ehjä": "metalli suomimetalli",
    "Plastik": "metalli suomimetalli", "Kunnes siitä tuli totta": "metalli suomimetalli",
    "Ziggy Stardust": "v-2000",
    "Greatest Hits": "metalli",
}


def tee():
    import collections, json, re
    listat = {l: r4.pelin_lista(l) for l in ("levyt-albumit", "levyt-kokoelma", "levyt-soundtrack")}
    A = {nrm(r["n"]): r for r in listat["levyt-albumit"]}
    H = levyhakemisto()
    n0 = r4.n0
    sijat = {n0(n.replace("*", "")): (n.replace("*", ""), fi, s) for n, fi, s in reversed(r4.artistit())}
    lisaa = collections.defaultdict(dict)
    alias = collections.defaultdict(lambda: collections.defaultdict(set))
    suosio, pois = collections.defaultdict(dict), collections.defaultdict(set)
    tagi_pois = collections.defaultdict(lambda: collections.defaultdict(set))
    laskuri = collections.Counter()

    def lis(lid, nimi, tagit=(), al=(), s=None):
        x = lisaa[lid].setdefault(nrm(nimi), {"n": nimi, "a": set(), "t": set()})
        x["t"] |= set(tagit)
        x["a"] |= set(al)
        if s and s > x.get("s", 0):
            x["s"] = round(s, 2)

    def vuositagit(v, fi):
        return {f"v-{v // 10 * 10}"} | ({f"suomi-{v // 10 * 10}"} if fi else set()) if v and 1950 <= v <= 2029 else set()

    def pop(a, fi, kerroin=1.0):
        x = sijat.get(n0(a))
        return 2 + (14 if fi else 8) / (1 + x[2] / 90) * kerroin if x and x[1] == fi else 2.0

    # Metalliartisti: valtaosa levyistä on jo merkitty metalliksi.
    met = collections.defaultdict(list)
    for t, xs in H.items():
        for a, v, ty, fi, s in xs:
            r = next((A[k] for k in (t, "the " + t) if k in A), None)
            if r:
                met[n0(a)].append("metalli" in r["t"])
    metallia = {a for a, x in met.items() if len(x) >= 2 and sum(x) * 5 >= len(x) * 4 and a != "apulanta"} | {n0(x) for x in METALLIA}

    # MusicBrainz: puuttuvat vuosikymmenet ja levyt
    mb = collections.defaultdict(dict)
    for n, fi, sija, g in haku(True):
        ty = set(g.get("secondary-types", []))
        if ty & {"Interview", "Audiobook", "Spokenword", "DJ-mix", "Demo", "Audio drama", "Mixtape/Street", "Remix"}:
            continue
        v = g.get("first-release-date", "")[:4]
        nimi = puhdas(g["title"])
        if n0(nimi) and v and nrm(n) not in EI_MB:
            a = n.replace("*", "")
            x = mb[a].setdefault(n0(nimi), [nimi, 9999, set(), fi, sija])
            x[1] = min(x[1], int(v))
            x[2] |= {"live" if t == "Live" else "kokoelma" if t == "Compilation" else "soundtrack" for t in ty & {"Live", "Compilation", "Soundtrack"}}

    # Kärjen levyt: vain tunnetun levyn omat tagit, muiden artistien samannimiset omiksi riveikseen.
    karki, toiset = {}, {}
    for teksti in (r4.KARKI_FI, r4.KARKI_U):
        for i, (nm, artisti, *_) in enumerate(r4.lue(teksti)):
            toiset[n0(nm[0]), n0(artisti)] = round(22 + 3000 / (2 * i + 3), 2)
    for fi, teksti in ((True, r4.KARKI_FI), (False, r4.KARKI_U)):
        for nm, artisti, v0, merkit in r4.lue(teksti):
            k = nrm(nm[0])
            if k not in A or k in karki or k in EI_JAETA or not artisti or PAALEVY.get(k, nrm(artisti)) != nrm(artisti):
                continue
            r, a = A[k], n0(artisti)
            v = r4.VUODET.get((k, a)) or r4.VUODET.get((n0(nm[0]), a)) or min(
                [y for b, y, *_ in H[n0(nm[0])] if y and (n0(b) == a or n0(b).startswith(a) or a.startswith(n0(b)))]
                + [x[1] for b, xs in mb.items() if n0(b) == a for t, x in xs.items() if t == n0(nm[0])] + [9999])
            if v != 9999 and v0 and v // 10 != v0 // 10:
                print("vuosi", nm[0], artisti, v0, v)
            v = VUODET.get(nm[0]) or (v if v != 9999 else v0 or None)
            if not v:
                continue
            karki[k] = (artisti, fi, v)
            oma = {"suomi" if fi else "ulko"} | vuositagit(v, fi)
            if "m" in merkit or a in metallia:
                oma |= {"metalli"} | ({"suomimetalli"} if fi else set())
            if "k" in merkit:
                oma.add("kokoelma")
            merkitys = {t for t in r["t"] if re.fullmatch(r"(v|suomi)-\d{4}|suomi|ulko|metalli|suomimetalli", t)}
            liika, puute = merkitys - oma, oma - r["t"]
            if puute:
                lis("levyt-albumit", r["n"], puute)
                laskuri["kärjen tageja"] += 1
            if not liika:
                continue
            tagi_pois["levyt-albumit"][r["n"]] |= liika
            muut = {}
            for b, y, ty, bfi, s in H[n0(nm[0])]:
                if n0(b) != a and not n0(b).startswith(a) and y:
                    if b not in muut or y < muut[b][0]:
                        muut[b] = (y, ty, bfi, s)
            for b, (y, ty, bfi, s) in sorted(muut.items(), key=lambda x: (-toiset.get((n0(nm[0]), n0(x[0])), 0), -pop(x[0], x[1][2]), -x[1][3])):
                t = {"suomi" if bfi else "ulko"} | vuositagit(y, bfi) | ty
                if n0(b) in metallia:
                    t |= {"metalli"} | ({"suomimetalli"} if bfi else set())
                if not t & liika:
                    continue
                liika -= t
                lis("levyt-albumit", f"{r['n']} ({b})", t | nimitagit(r["n"], bfi), (), toiset.get((n0(nm[0]), n0(b))) or pop(b, bfi))
                laskuri["samannimisiä"] += 1

    for a, xs in mb.items():
        jarj = sorted(xs.items(), key=lambda x: (bool(x[1][2]), x[1][1]))
        for j, (t, (nimi, v, ty, fi, sija)) in enumerate(jarj):
            k = nrm(nimi)
            tg = {"suomi" if fi else "ulko"} | vuositagit(v, fi) | ty
            if n0(a) in metallia:
                tg |= {"metalli"} | ({"suomimetalli"} if fi else set())
            r = A.get(k) or A.get("the " + k) or A.get(re.sub("^the ", "", k))
            if r:
                kk = nrm(r["n"])
                if kk in EI_JAETA:
                    if fi:
                        lis("levyt-albumit", f"{r['n']} ({a})", tg | nimitagit(r["n"], fi), (), 2.5)
                    continue
                if kk in karki and n0(karki[kk][0]) != n0(a):
                    if not tg & {t for t in tg if t[:2] == "v-" or t == "suomi"} <= r["t"] and "live" not in ty:
                        lis("levyt-albumit", f"{r['n']} ({a})", tg | nimitagit(r["n"], fi), (), pop(a, fi))
                        laskuri["samannimisiä MB"] += 1
                    continue
                # MusicBrainzin päivä voi olla uusintajulkaisun: myöhempi vuosikymmen lisätään vain,
                # jos listalla olevat vuosikymmenet kuuluvat Wikidatan mukaan muiden artistien levyille.
                on = {int(x[2:]) for x in r["t"] if re.fullmatch(r"v-\d{4}", x)}
                muiden = {y // 10 * 10 for b, y, *_ in H.get(t, []) if y and n0(b) != n0(a)}
                if on and v // 10 * 10 > min(on) and v // 10 * 10 not in on and (
                        not on <= muiden or any(n0(b) == n0(a) and y for b, y, *_ in H.get(t, []))):
                    tg = {x for x in tg if not re.fullmatch(r"(v|suomi)-\d{4}", x)}
                if tg - r["t"] - ty and not (kk in karki):
                    lis("levyt-albumit", r["n"], tg - r["t"] - ty)
                    laskuri["vuosi tai tagi"] += 1
                continue
            if "live" in ty or r4.EI_ALBUMI.search(nimi) or " / " in nimi or len(nimi) > 70 or not n0(nimi).isascii() \
                    or re.search(r"\d{4}-\d\d|(19|20)\d\d: |, [A-Z]{2}\b", nimi) or nrm(nimi) in lisaa["levyt-albumit"]:
                continue
            # Ulkomaisista kokoelmista vain ne, joita pelaaja voisi sanoa (Best of ..., Gold, Hits).
            if ty and not fi and not re.search(r"\b(best|greatest|hits|gold|platinum|essential|singles|ultimate|anthology)\b", nrm(nimi)):
                continue
            lis("levyt-albumit", nimi, tg | nimitagit(nimi, fi), (), min(2.9, pop(a, fi, 1 / (1 + 0.12 * j) * (0.5 if ty else 1))))
            laskuri["uusia MB"] += 1
            if "kokoelma" in ty:
                lis("levyt-kokoelma", nimi, {"kokoelma"}, (), 4 if fi and sija < 80 else 2.5)

    # Saman levyn eri painokset yhdeksi vastaukseksi
    for lid, xs in YHTEEN.items():
        on = {nrm(r["n"]): r for r in listat[lid]}
        for kohde, vanhat in xs.items():
            assert nrm(kohde) in on, (lid, kohde)
            for v in vanhat:
                alias[lid][kohde].add(v)
                if nrm(v) in on:
                    pois[lid].add(on[nrm(v)]["n"])
                    alias[lid][kohde] |= {x for x in on[nrm(v)]["al"] if len(x) > 3 and lid != "x"}
    # Tuttua nimeä kantava tuntematon levy omalla artistinimellään
    for nimi, artisti in UUSI_NIMI.items():
        r = A[nrm(nimi)]
        if not artisti:
            artisti = max(H[n0(nimi)], key=lambda x: (x[4], x[0]))[0]
            print("uusi nimi", nimi, artisti)
        pois["levyt-albumit"].add(r["n"])
        lis("levyt-albumit", f"{r['n']} ({artisti})", r["t"], (), 3)
    for lid, xs in KASIN.items():
        on = {nrm(r["n"]): r for r in listat[lid]}
        for rivi in xs.strip().split("\n"):
            nimet, tagit, s = (rivi.split(";") + ["", ""])[:3]
            nimi, *al = nimet.split("|")
            r = on.get(nrm(nimi))
            lis(lid, r["n"] if r else nimi, tagit.split() + (sorted(nimitagit(nimi, "suomi" in tagit)) if lid == "levyt-albumit" else []), al, float(s or 0) if not r else None)
            if r and s:
                suosio[lid][r["n"]] = float(s)
    # Kotimaiset soundtrackit myös yleiseen albumilistaan (vuosi MusicBrainzista tai Deezeristä).
    for nimi, v in ST_VUODET.items():
        lis("levyt-albumit", nimi, {"suomi", "soundtrack"} | vuositagit(v, True) | nimitagit(nimi, True), (), 5)
    for lid, xs in ALIAS.items():
        for n, al in xs.items():
            alias[lid][n] |= set(al)
    for lid, xs in SUOSIO.items():
        suosio[lid].update(xs)
    for n, t in TAGI_POIS.items():
        tagi_pois["levyt-albumit"][n] |= set(t.split())
        if nrm(n) in lisaa["levyt-albumit"]:
            lisaa["levyt-albumit"][nrm(n)]["t"] -= set(t.split())

    def ulos(x):
        return {k: (sorted(v) if isinstance(v, set) else v) for k, v in x.items() if v}

    d = {"lisaa": {l: [ulos(x) for _, x in sorted(xs.items()) if x["t"] or x["a"] or x.get("s")] for l, xs in lisaa.items()},
         "alias": {l: {n: sorted(a) for n, a in xs.items()} for l, xs in alias.items()},
         "suosio": {l: x for l, x in suosio.items() if x},
         "tagi_pois": {l: {n: sorted(t) for n, t in xs.items() if t} for l, xs in tagi_pois.items()},
         "pois": {l: sorted(x) for l, x in pois.items()}}
    json.dump(d, open(TULOS, "w"), ensure_ascii=False, separators=(",", ":"))
    print(dict(laskuri), {k: {l: len(x) for l, x in v.items()} for k, v in d.items()})


if __name__ == "__main__":
    {"mb": haku, "tee": tee}[sys.argv[1]]()
