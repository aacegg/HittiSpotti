"""Levyjahdin albumikysymysten täydennys: tunnetuimpien artistien studioalbumit ja uutuudet.

    python3 scripts/harvinainen/kerays/r4-albumit.py mb       (MusicBrainz: release-groupit välimuistiin)
    python3 scripts/harvinainen/kerays/r4-albumit.py deezer   (Deezer: albumien nimet ja suosio välimuistiin)
    python3 scripts/harvinainen/kerays/r4-albumit.py tee      (data/korjaukset/r4-albumit.json)

Julkaisuvuosi on MusicBrainzin release-groupin first-release-date (alkuperäinen
julkaisu). Deezerin vuosi kelpaa vasta vuodesta 2015. Kärjen järjestys on käsin
tehty (KARKI, KARKI_FI ja KARKI_U).
"""
import collections, json, os, re, sqlite3, sys, time, urllib.parse, urllib.request
from pathlib import Path

HAK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HAK))
sys.path.insert(0, str(HAK / "kerays"))
from nimet import nrm  # noqa: E402

KANTA = Path(os.environ.get("DEEZER_KANTA", HAK / "valimuisti" / "r4.sqlite"))
PELI = Path(os.environ.get("PELI", HAK.parents[1] / "palvelin" / "harvinainen"))

# Suomessa kuunneltuja, joita maat-artistit-listan kärjessä ei ole.
LISAA_U = """Sabrina Carpenter;Tate McRae;Travis Scott;Tyler, the Creator;Frank Ocean;SZA;Ghost;Sabaton;Volbeat;
Bring Me the Horizon;Chappell Roan;Benson Boone;Olivia Dean;Noah Kahan;Morgan Wallen;Zach Bryan;Hozier;Sleep Token;
Mumford & Sons;Lewis Capaldi;Tame Impala;Gorillaz;The 1975;Troye Sivan;Halsey;Khalid;Juice WRLD;Lil Nas X;Lil Peep;
Mac Miller;J. Cole;21 Savage;Future;Metro Boomin;Playboi Carti;A$AP Rocky;Childish Gambino;Frank Sinatra;
Children of Bodom;In Flames;Opeth;Dark Tranquillity;Arch Enemy;Amon Amarth;Bathory;HammerFall;Helloween;Blind Guardian;
Within Temptation;Epica;Kamelot;Powerwolf;Gojira;Mastodon;Lamb of God;Trivium;Bullet for My Valentine;Five Finger Death Punch;
Disturbed;Tool;Faith No More;Primus;Pixies;Sonic Youth;Stone Temple Pilots;The Verve;Pulp;Suede;Placebo;Garbage;
Kings of Leon;The Strokes;Interpol;Arcade Fire;Bon Iver;Sufjan Stevens;Lorde;Haim;Vampire Weekend;MGMT;Phoenix;
Massive Attack;Portishead;Moby;Fatboy Slim;The Chemical Brothers;Basement Jaxx;Röyksopp;Kygo;Marshmello;Skrillex;Deadmau5;
Tiësto;Armin van Buuren;Scooter;Aqua;Dr. Alban;2 Unlimited;E-Type;Vengaboys;Eiffel 65;Boyzone;Westlife;Blue;Five;*NSYNC;
Savage Garden;Texas;Simply Red;Eurythmics;Pet Shop Boys;Erasure;New Order;Tears for Fears;Talk Talk;Simple Minds;INXS;
Supertramp;ZZ Top;Journey;Foreigner;Toto;Boston;Kansas;Def Leppard;Whitesnake;Mötley Crüe;Poison;Skid Row;W.A.S.P.;
Accept;Dio;Rainbow;Saxon;Nazareth;Status Quo;Slade;Sweet;Smokie;T. Rex;Rory Gallagher;Thin Lizzy;Jethro Tull;King Crimson;
Emerson, Lake & Palmer;Mike Oldfield;Electric Light Orchestra;Talking Heads;Tom Petty and the Heartbreakers;Bob Seger;
John Mellencamp;Bruce Hornsby;Sade;Lauryn Hill;Fugees;Public Enemy;N.W.A;Wu-Tang Clan;Nas;Beastie Boys;Run-D.M.C.;Cypress Hill;
OutKast;Missy Elliott;Mary J. Blige;TLC;Ne-Yo;John Legend;John Mayer;Jason Mraz;Jack Johnson;Jason Derulo;Ellie Goulding;
Macklemore & Ryan Lewis;LMFAO;Swedish House Mafia;Major Lazer;The Chainsmokers;Alesso;Veronica Maggio;Håkan Hellström;Kent;
Gyllene Tider;Mando Diao;The Hives;The Cardigans;The Sounds;First Aid Kit;Tove Lo;Loreen;Carola;Per Gessle;Ulf Lundell;
Turbonegro;Satyricon;Darkthrone;Immortal;Emperor;Enslaved;Kvelertak;Mercyful Fate;King Diamond;Aurora;Sigrid;D.A.D.;
Billy Idol;Bryan Ferry;Roxy Music;Peter Gabriel;Van Morrison;The Band;The Byrds;Crosby, Stills, Nash & Young;The Stooges;
MC5;New York Dolls;Buzzcocks;The Damned;Dead Kennedys;Bad Religion;NOFX;Rancid;Pennywise;Social Distortion;Misfits;The Exploited;
Papa Roach;P.O.D.;Staind;Three Days Grace;3 Doors Down;Creed;Hoobastank;The Calling;Simple Plan;Good Charlotte;Fall Out Boy;
Panic! at the Disco;Yungblud;Machine Gun Kelly;The Lumineers;George Ezra;James Bay;Tom Odell;Passenger;Birdy;Jessie Ware;
Megan Thee Stallion;Tems;Burna Boy;Rosalía;Karol G;J Balvin;Maluma;Ozuna;Peso Pluma;Stray Kids;NewJeans;Seventeen;Tomorrow X Together;
Rosé;Lisa;Jimin;Jung Kook;RM;Suga;Agust D;Conan Gray;Gracie Abrams;Girl in Red;Clairo;Phoebe Bridgers;Boygenius;Mitski;
Beabadoobee;Laufey;Raye;Central Cee;Stormzy;Skepta;Dave;Fred again..;Disclosure;Flume;Justice;Air;Bonobo;Burial;Aphex Twin;
Weezer;Fontaines D.C.;Idles;Turnstile;Spiritbox;Bad Omens;Electric Callboy;Parkway Drive;Architects;Greta Van Fleet;Royal Blood;
Queens of the Stone Age;Audioslave;Velvet Revolver;Alter Bridge;Shinedown;Black Label Society;Anthrax;Testament;Kreator;Destruction;
Sodom;Exodus;Overkill;Death;Obituary;Morbid Angel;Cannibal Corpse;Carcass;At the Gates;Entombed;Type O Negative;Paradise Lost;
My Dying Bride;Anathema;Katatonia;Nightwish;Marilyn Manson;Rob Zombie;White Zombie;Ministry;Fear Factory;Soulfly;Machine Head;
Hollywood Vampires;The Cult;The Mission;The Sisters of Mercy;Bauhaus;Siouxsie and the Banshees;Nick Cave and the Bad Seeds;PJ Harvey;
Tina Turner;Joe Satriani;Steve Vai;Yngwie Malmsteen;Santana;Jean Michel Jarre;Kenny G;Il Divo;Josh Groban;Michael Bublé;Diana Krall;
Katie Melua;Duffy;Lily Allen;Paolo Nutini;Keane;Snow Patrol;Travis;Stereophonics;Kaiser Chiefs;Bloc Party;The Libertines;Editors;
Kid Cudi;Big Sean;Pusha T;DJ Khaled;Logic;G-Eazy;NF;Trippie Redd;Lil Uzi Vert;Lil Baby;Gunna;Young Thug;Migos;Offset;Quavo;
Ice Spice;Jack Harlow;Doechii;The Game;Busta Rhymes;DMX;Ja Rule;Nelly;Ludacris;T.I.;Eve;Gang Starr;A Tribe Called Quest;De La Soul;
Xzibit;Ice Cube;Vanilla Ice;MC Hammer;2Pac;Dua Lipa;Luke Combs;Chris Stapleton;Post Malone;Alex Warren;Lola Young;Sombr;Addison Rae;
Camila Cabello;Anne-Marie;Jess Glynne;Clean Bandit;Rudimental;Sigala;Jonas Blue;Little Mix;Fifth Harmony;5 Seconds of Summer;Niall Horan;
Louis Tomlinson;Why Don't We;Jacob Collier;Kamasi Washington;Esperanza Spalding;Gregory Porter;Jamie Cullum;Dave Brubeck;John Coltrane;
Chet Baker;Bill Evans;Stan Getz;Otis Redding;Sam Cooke;Bill Withers;Al Green;Barry White;Earth, Wind & Fire;Kool & the Gang;Chic;
The Jackson 5;The Supremes;The Temptations;The Isley Brothers;Curtis Mayfield;Isaac Hayes;Sly and the Family Stone;Parliament;Funkadelic;
Peter Tosh;Jimmy Cliff;Damian Marley;Sean Paul;Shaggy;UB40;Manu Chao;Buena Vista Social Club;Gipsy Kings;Kaoma;Los Lobos;Rammstein;
Till Lindemann;Lindemann;Apocalyptica;Tangerine Dream;Can;Neu!;Nena;Falco;Milli Vanilli;Bad Boys Blue;C. C. Catch;Sandra;Fancy;
Die Toten Hosen;Die Ärzte;Peter Fox;Sarah Connor;Blümchen;ATB;Cascada;Zucchero;Gianna Nannini;Al Bano;Ricchi e Poveri;Umberto Tozzi;
Tiziano Ferro;Manu Dibango;Ricky Martin;Marc Anthony;Gloria Estefan;Daddy Yankee;Don Omar;Luis Fonsi;Chayanne;Maná"""
LISAA_FI = """Averagekidluke;Louie Blue;Yeboyah;Lauri Haav;Bee;Goldielocks;Vesala;Ruusut;Litku Klemetti;Pykäri;Sanni;Lyyti;
Kuningasidea;Ricky-Tick Big Band;Julma Henri;Asa;Ceebrolistics;Notkea Rotta;Tulenkantajat;Paleface;Seremoniamestari;Avain;
Kerkko Koskinen;Ismo Alanko Säätiö;Sielun Veljet;Hassisen Kone;Liekki;Aavikko;Eleanoora Rosenholm;Risto;Jaakko Eino Kalevi;
K-X-P;Joose Keskitalo;Mikko Joensuu;Joensuu 1685;Lau Nau;Paavoharju;Von Hertzen Brothers;Michael Monroe;Hanoi Rocks;Smack;
Peer Günt;Gringos Locos;Boycott;Zero Nine;Havana Black;Stone;Airdash;National Napalm Syndicate;Tarot;Diablo;Mokoma;Trio Niskalaukaus;
Timo Rautiainen;Timo Rautiainen & Trio Niskalaukaus;Kotiteollisuus;Verjnuarmu;Teräsbetoni;Ruoska;Bloodpit;Private Line;
Kari Peitsamo;Tasavallan Presidentti;Wigwam;Piirpauke;Haikara;Jukka Tolonen;Pekka Streng;Dave Lindholm;Alwari Tuohitorvi;
Heikki Harma;Virve Rosti;Virve "Vicky" Rosti;Armi ja Danny;Maarit;Maarit ja Sami Hurmerinta;Aija Puurtinen;Honey B & T-Bones;
Kauko Röyhkä;Kauko Röyhkä ja Narttu;Pelle Miljoona 1980;Eppu Normaali;Ratsia;Kollaa kestää;Briard;Se;Problems?;Karanteeni;Lapinlahden Linnut;
Klamydia;Rehtorit;Apulanta;Sir Elwoodin hiljaiset värit;Neljä Ruusua;Keba;Tapani Kansa;Tarmo Pihlaja;Kaseva;Mikko Kuustonen;
Q.Stone;Aikuinen nainen;Pepe Willberg;Pepe Willberg & The Paradise;Kirka;Danny;Vesku Loiri;Heikki Silvennoinen;Q Stone;
Jarkko Ahola;Raskasta Joulua;Marko Hietala;Tuomas Holopainen;Auri;Emppu Vuorinen;Amoral;Battle Beast;Beast in Black;Santa Cruz;Reckless Love;
Shiraz Lane;Temple Balls;One Desire;Leverage;Thunderstone;Kiuas;Celesty;Altaria;Twilightning;Kalmah;Wolfheart;Ghost Brigade;Oranssi Pazuzu;
Hexvessel;Reverend Bizarre;Spiritus Mortis;Kuusumun Profeetta;Kemopetrol;Husky Rescue;Lemonator;Sweatmaster;The Flaming Sideburns;Disco Ensemble;
Rubik;French Films;Satellite Stories;Eva & Manu;LCMDF;Jenni Vartiainen;Mariska & Pahat Sudet;Irina;Kristiina Brask;Anna Puu;Emma Salokoski;Olavi Uusivirta;
Emma Salokoski Ensemble;Quintessence;Don Johnson Big Band;Kwan;Bomfunk MC's;JS16;Darude;Pepe Deluxé;Jori Hulkkonen;Op:l Bastards;Giant Robot;Nuspirit Helsinki;
The Five Corners Quintet;Jukka Perko;Iiro Rantala;Trio Töykeät;Teppo Mäkynen;Edward Vesala;Eero Koivistoinen;Jimi Tenor;Maria Kalaniemi;JPP;Gjallarhorn;
Loituma;Vuokko Hovatta;Johanna Kurkela;Jonna Geagea;Laura Sippola;Jukka Takalo;Aknestik;Tuomo;Sami Saari;Sam Yaffa;Jepa Lambert;Rajaton;Club for Five;
The Rasmus;Gimmel;Tiktak;Nylon Beat;Aikakone;XL5;Taikapeili;Ultra Bra;Maija Vilkkumaa;Kerkko Koskisen Kollektiivi;Jukka Nousiainen;Lasten Hautausmaa;Pää Kii;
Lapko;Damn Seagulls;Callisto;Viikate;Marko Haavisto & Poutahaukat;Jarkko Martikainen;YUP;CMX;Kolmas Nainen;Pauli Hanhiniemi;Hehkumo;Jukka Karjalainen;
Mustat Lasit;J. Karjalainen Yhtyeineen;J. Karjalainen ja Mustat Lasit;J. Karjalainen & Mustat Lasit;Lännen-Jukka;Topi Sorsakoski & Agents;Agents;Jorma Kääriäinen;Agents & Jorma Kääriäinen;
Tuomari Nurmio;Tuomari Nurmio & Alamaailman vasarat;Alamaailman Vasarat;Dumari & Spuget;Reino Nordin;Tippa-T;Tippa;Ruudolf;Eevil Stöö;Koksukoo;DJ Kridlokk;Mercedes Bentso;View;Adi L Hasla;Musta Barbaari;Prinssi Jusuf;
Gettomasa;Ruger Hauer;Teflon Brothers;Paperi T;Khid;Pyhimys;Heikki Kuula;Atomirotta;Räjäyttäjät;Vasas;Sini Sabotage;Kingfish;Jontti & Shaka;
Joosu J;Tuttiritari;Palmuja;Pentti Holappa;Sleepy Sleepers;Leningrad Cowboys;Hullujussi;Solistiyhtye Suomi;Finnhits;Souvarit;Charles Plogman;Kyösti Mäkimattila;
Yölintu;Finlanders;Tulipunaruusut;Arja Koriseva;Eija Kantola;Janne Tulkki;Joel Hallikainen;Anne Mattila;Saija Tuupanen;Heidi Kyrö;Amadeus Lundberg;Kari Tapio;Jaska Mäkynen;
Pate Mustajärvi;Lasse Hoikka & Souvarit;Vesterinen Yhtyeineen;Tuure Kilpeläinen;Pekka Ruuska;Mikko Kuustonen;Hearthill;Sir Christus;Neon 2;Beats and Styles;Fork;Osmo's Cosmos;
Eläkeläiset;Kumikameli;Ne Luumäet;Pojat;Lama;Terveet Kädet;Riistetyt;Kaaos;Rattus;Apulanta;Rytmihäiriö;Maho Neitsyt;Deep Turtle;Radiopuhelimet;Circle;Pharaoh Overlord;Kaaos;
Sentenced;Poisonblack;Thy Serpent;To/Die/For;Eternal Tears of Sorrow;Charon;Entwine;The 69 Eyes;Babylon Whores;Impaled Nazarene;Amorphis;Moonsorrow;Ajattara;Korpiklaani;
Turisas;Finntroll;Ensiferum;Wintersun;Norther;Children of Bodom;Sinergy;Lordi;Hevisaurus;Fröbelin Palikat;Jope Ruonansuu;Kummeli;Pirkka-Pekka Petelius;Mamba;Lauri Tähkä & Elonkerjuu;Elonkerjuu"""


def jaa(s):
    return [x.strip() for x in s.replace("\n", "").split(";") if x.strip()]


def pelin_lista(lid):
    ts = sorted((PELI / lid).glob("*.json")) if (PELI / lid).is_dir() else [PELI / f"{lid}.json"]
    d = {}
    for t in ts:
        for alias, tunnus, nimi, pop, tagit in json.loads(t.read_text()):
            d.setdefault(tunnus, {"n": nimi, "s": pop, "t": set(tagit.split()), "al": set()})["al"].add(alias)
    return sorted(d.values(), key=lambda r: -r["s"])


def artistit():
    """[(nimi, suomalainen, sija)]"""
    out, nahty = [], set()
    fi = [r["n"] for r in pelin_lista("suomalaiset")[:420]] + jaa(LISAA_FI)
    ul = [r["n"] for r in pelin_lista("maat-artistit") if "Q33" not in r["t"]][:330]
    lis = jaa(LISAA_U)
    # Käsin lisätyt lomitetaan sijasta 100 alkaen.
    ul = ul[:100] + [x for p in zip(ul[100:], lis) for x in p] + lis[len(ul) - 100:] + ul[100 + len(lis):]
    for lista, s in ((fi, True), (ul, False)):
        i = 0
        for n in lista:
            k = nrm(n.replace("*", ""))
            if k in nahty:
                continue
            nahty.add(k)
            out.append((n, s, i))
            i += 1
    return out


db = sqlite3.connect(str(KANTA) + ".mb", check_same_thread=False, timeout=60)
db.execute("CREATE TABLE IF NOT EXISTS mb (u TEXT PRIMARY KEY, d TEXT)")


def mb(polku, vain=False, **p):
    u = polku + "?" + urllib.parse.urlencode({**p, "fmt": "json"})
    r = db.execute("SELECT d FROM mb WHERE u=?", (u,)).fetchone()
    if r:
        return json.loads(r[0])
    if vain:
        return {}
    for i in range(60):
        time.sleep(1.05)
        try:
            with urllib.request.urlopen(urllib.request.Request(
                    "https://musicbrainz.org/ws/2/" + u, headers={"User-Agent": "music-quiz-data/1.0"}), timeout=40) as v:
                d = json.load(v)
            db.execute("INSERT OR REPLACE INTO mb VALUES (?,?)", (u, json.dumps(d, ensure_ascii=False)))
            db.commit()
            return d
        except Exception as e:  # ruuhka (503)
            time.sleep(min(2 + i, 6))
    print("ohitettu", u, flush=True)
    return {}


def lainaus(n):
    return '"' + n.replace("*", "").replace('"', "").replace("’", "'") + '"'


def sparql(q, vain=False):
    r = db.execute("SELECT d FROM mb WHERE u=?", (q,)).fetchone()
    if r:
        return json.loads(r[0])
    if vain:
        return []
    for i in range(6):
        try:
            req = urllib.request.Request("https://query.wikidata.org/sparql", urllib.parse.urlencode(
                {"query": q, "format": "json"}).encode(), {"User-Agent": "music-quiz-data/1.0"})
            with urllib.request.urlopen(req, timeout=70) as v:
                d = [{k: x["value"] for k, x in b.items()} for b in json.load(v)["results"]["bindings"]]
            db.execute("INSERT OR REPLACE INTO mb VALUES (?,?)", (q, json.dumps(d, ensure_ascii=False)))
            db.commit()
            return d
        except Exception as e:
            print("sparql", e, flush=True)
            time.sleep(8 * (i + 1))
    return []


def mb_idt(vain=False):
    """nimi (nrm) -> MB-artisti-id Wikidatasta (P434): täsmälleen samanniminen, suomalaisilta maa Suomi, tunnetuin."""
    a, ids = artistit(), {}
    for fi in (True, False):
        nimet = [n.replace("*", "").replace("’", "'") for n, f, _ in a if f == fi]
        for i in range(0, len(nimet), 60):
            arvot = " ".join(json.dumps(x, ensure_ascii=False) + "@" + k for n in nimet[i:i + 60]
                             for x in {n, n.replace("'", "’")} for k in ("fi", "en", "mul"))
            maa = "?p wdt:P27|wdt:P495|(wdt:P740/wdt:P17) wd:Q33. " if fi else ""
            for r in sparql("SELECT DISTINCT ?l ?p ?m ?s WHERE { VALUES ?l { %s } ?p rdfs:label|skos:altLabel ?l. "
                            "?p wdt:P434 ?m; wikibase:sitelinks ?s. %s}" % (arvot, maa), vain):
                k = nrm(r["l"])
                ids.setdefault((k, fi), {})[r["m"]] = int(r["s"])
        if not vain:
            print("id", fi, len(ids), len(nimet), flush=True)
    return {k: sorted(v, key=lambda m: -v[m]) for k, v in ids.items()}


def mb_levyt(vain=False):
    """[(artisti, suomalainen, sija, release-group)]"""
    idt, out = mb_idt(vain), []
    for i, (n, fi, sija) in enumerate(sorted(artistit(), key=lambda x: (x[2] if x[1] else 60 + x[2] * 4, x[2]))):
        for m in idt.get((nrm(n.replace("*", "")), fi), [])[:3]:       # tyhjä: seuraava samanniminen
            off = 0
            while True:
                d = mb("release-group", vain, artist=m, type="album", limit=100, offset=off, **{"release-group-status": "website-default"})
                out += [(n, fi, sija, g) for g in d.get("release-groups", [])]
                off += 100
                if off >= d.get("release-group-count", 0) or off >= 400:
                    break
            if d.get("release-group-count"):
                break
        if i % 50 == 0 and not vain:
            print("levyt", i, n, len(out), flush=True)
    return out


def deezer_kaikki(vain=False):
    import deezer
    out = {}
    for i, (n, fi, sija) in enumerate(sorted(artistit(), key=lambda x: x[2])):
        k = nrm(n.replace("*", ""))
        e = sorted(deezer.ehdokkaat(n.replace("*", ""), vain_muisti=vain), key=lambda a: -a.get("nb_fan", 0))
        if not e:
            continue
        out[k] = (e[0], deezer.albumit(e[0]["id"], vain_muisti=vain))
        if i % 50 == 0 and not vain:
            print("deezer", i, n, len(out[k][1]), flush=True)
    return out


KARKI_FI = """
Once;Nightwish;2004;m
Oceanborn;Nightwish;1998;m
The Arockalypse|Arockalypse|Hard Rock Hallelujah;Lordi;2006;m
Repullinen hittejä|Repullinen;Eppu Normaali;1996;k
Razorblade Romance;HIM;1999;m
Wishmaster;Nightwish;2000;m
Vain elämää|Vain elämää 1|Vain elämää kausi 1;;2012;k
Kiitos ei ole kirosana;Haloo Helsinki!;2014;
Alpha Omega;Cheek;2015;
Dead Letters;The Rasmus;2003;
Nimeni on Dingo;Dingo;1984;
Kerjäläisten valtakunta;Dingo;1985;
Maailma on tehty meitä varten;Haloo Helsinki!;2013;
Valkoinen kupla;Eppu Normaali;1986;
Imaginaerum|Imaginarium;Nightwish;2011;m
Kuka muu muka;Cheek;2013;
Hulluuden Highway;Haloo Helsinki!;2017;
Into;The Rasmus;2001;
Roadrunner;Hurriganes;1974;
Nummela;Anssi Kela;2001;
Century Child;Nightwish;2002;m
Sokka irti;Cheek;2012;
Love Metal;HIM;2003;m
Jare Henrik Tiihonen;Cheek;2009;
Jare Henrik Tiihonen 2|JHT2|JHT 2;Cheek;2010;
Seili;Jenni Vartiainen;2010;
En kommentoi;Antti Tuisku;2015;
Anatude;Antti Tuisku;2017;
Heinola 10|Heinola kymmenen;Apulanta;2001;
Kovemmat kädet;PMMP;2005;
Leskiäidin tyttäret;PMMP;2006;
Kuulkaas enot!|Kuulkaas enot;PMMP;2003;
Rakkaudesta;PMMP;2012;
Veden varaan;PMMP;2009;
Puuhevonen;PMMP;2007;
Dark Passion Play;Nightwish;2007;m
Endless Forms Most Beautiful|Endless Forms;Nightwish;2015;m
Dark Light;HIM;2005;m
Get Heavy;Lordi;2002;m
Hatebreeder;Children of Bodom;1999;m
Follow the Reaper;Children of Bodom;2000;m
Hate Crew Deathroll;Children of Bodom;2003;m
Voitolla yöhön;JVG;2012;
247365|24/7/365|24 7 365;JVG;2014;
Popkorni;JVG;2017;
Rallikansa;JVG;2025;
Aivan kuin kaikki muutkin;Apulanta;1998;
Mun tapa pelata;JVG;2022;
Kolme|3;Apulanta;1997;
Rata/Raitti|Rata raitti;JVG;2019;
Koodi;Robin Packalen;2012;
jvg.fi|jvg fi;JVG;2012;
Chillaa;Robin Packalen;2012;
Boom Kah;Robin Packalen;2013;
16;Robin Packalen;2014;
Yhdessä;Robin Packalen;2015;
Me tehtiin tää;Robin Packalen;2017;k
Valittu kansa;Antti Tuisku;2020;
Punasel;Robin Packalen;2024;
Toisenlainen tie;Antti Tuisku;2013;
Ensimmäinen;Antti Tuisku;2004;
Kaunis kaaos;Antti Tuisku;2010;
Pop-uskonto;Neljä Ruusua;1995;
Mood;Neljä Ruusua;1996;
New York;Antti Tuisku;2006;
Not for Sale;Neljä Ruusua;1997;
Täältä tullaan Venäjä;Hassisen kone;1980;
Uusi aalto;Neljä Ruusua;1999;
Rovaniemi;Antti Tuisku;2006;
Popmuseo;Neljä Ruusua;2000;
Rumat sävelet;Hassisen kone;1981;
Mustia ruusuja;Neljä Ruusua;2018;
Antti Tuisku;Antti Tuisku;2005;
Harsoinen teräs;Hassisen kone;1982;
Minun jouluni;Antti Tuisku;2005;
Moottoritie on kuuma;Pelle Miljoona Oy;1980;
Sisään ja ulos;Antti Tuisku;2023;
Pyhä klaani;Dingo;1986;
Pohjantähden alla;Popeda;1985;
Hengitän;Antti Tuisku;2009;
Harasoo;Popeda;1984;
Raswaa koneeseen;Popeda;1980;
Hullut koirat;Popeda;1980;
Kaasua;Popeda;1986;
Svoboda;Popeda;1992;
Ihmisten edessä;Jenni Vartiainen;2007;
Voitto;Popeda;2011;
Terra;Jenni Vartiainen;2013;
Haista... Popeda!|Haista Popeda;Popeda;2017;
Hiekka;Apulanta;2002;
Kans'an Popeda;Popeda;1990;
Kiila;Apulanta;2005;
Täydelliset miehet;Popeda;2008;
Ehjä;Apulanta;1996;
Plastik;Apulanta;2000;
Kunnes siitä tuli totta;Apulanta;2015;
Metallitotuus;Teräsbetoni;2005;m
Vaadimme metallia;Teräsbetoni;2006;m
Kalifornia;Ultra Bra;1999;
Kroketti;Ultra Bra;1997;
Vapaaherran elämää;Ultra Bra;1996;
Vesireittejä;Ultra Bra;2000;
Rupisia riimejä karmeita tarinoita|Rupisia riimejä;Eppu Normaali;1984;
Kahdeksas ihme;Eppu Normaali;1985;
Tie vie;Eppu Normaali;1982;
Akun tehdas;Eppu Normaali;1980;
Aknepop;Eppu Normaali;1978;
Maximum Jee & Jee|Maximum Jee Jee;Eppu Normaali;1979;
Aku ja köyhät pojat;Eppu Normaali;1983;
Imperiumin vastaisku;Eppu Normaali;1988;
Cocktail Bar;Eppu Normaali;1981;
Syvään päähän;Eppu Normaali;2007;
Sadan vuoden päästäkin;Eppu Normaali;2004;
Mutala;Eppu Normaali;2011;
Human. :II: Nature.|Human Nature|Human;Nightwish;2020;m
Yesterwynde;Nightwish;2024;m
Angels Fall First;Nightwish;1997;m
Greatest Lovesongs Vol. 666|Greatest Lovesongs|666;HIM;1997;m
Deep Shadows and Brilliant Highlights|Deep Shadows;HIM;2001;m
Venus Doom;HIM;2007;m
Screamworks: Love in Theory and Practice|Screamworks;HIM;2010;m
Tears on Tape;HIM;2013;m
Something Wild;Children of Bodom;1997;m
Are You Dead Yet?;Children of Bodom;2005;m
Blooddrunk;Children of Bodom;2008;m
Ecliptica;Sonata Arctica;1999;m
Silence;Sonata Arctica;2001;m
Reckoning Night;Sonata Arctica;2004;m
The Monsterican Dream|Monsterican Dream;Lordi;2004;m
Deadache;Lordi;2008;m
Babez for Breakfast;Lordi;2010;m
Killection;Lordi;2020;m
To Beast or Not to Beast;Lordi;2013;m
Hide from the Sun;The Rasmus;2005;
Black Roses;The Rasmus;2008;
Peep;The Rasmus;1996;
Playboys;The Rasmus;1997;
Hell of a Tester;The Rasmus;1998;
The Rasmus;The Rasmus;2012;
Dark Matters;The Rasmus;2017;
Rise;The Rasmus;2022;
Haloo Helsinki!|Haloo Helsinki;Haloo Helsinki!;2008;
Enemmän kuin elää;Haloo Helsinki!;2009;
III|3|Kolme;Haloo Helsinki!;2011;
Pitkä ihana leikki;Maija Vilkkumaa;1999;
Meikit, ketjut ja vyöt;Maija Vilkkumaa;2001;
Ei;Maija Vilkkumaa;2003;
Se ei olekaan niin;Maija Vilkkumaa;2005;
Superpallo;Maija Vilkkumaa;2008;
Alkovi;Chisu;2008;
Vapaa ja yksin;Chisu;2009;
Kun valaistun;Chisu;2011;
Polaris;Chisu;2015;
Anna Puu;Anna Puu;2009;
Sahara;Anna Puu;2010;
Antaudun;Anna Puu;2012;
Sotke mut;Sanni;2013;
Sanni;Sanni;2016;
Lelu;Sanni;2015;
Muutos;Sanni;2024;
Trippi;Sanni;2017;
Rakastavaiset;Sanni;2026;
Fantastista;Käärijä;2020;
People's Champion;Käärijä;2024;
Vesala;Vesala;2016;
Etsimässä rauhaa;Vesala;2020;
Näkemiin, melankolia;Vesala;2023;
Kasvukipuja;Cheek;2007;
Käännän sivuu;Cheek;2005;
Avaimet mun kulmille;Cheek;2004;
Kuka sä oot;Cheek;2008;
Valot sammuu;Cheek;2018;k
Timantit on ikuisia;Cheek;2018;k
Sinun vuorosi loistaa;Juha Tapio;2016;
Ohikiitävää;Juha Tapio;2005;
Kaunis ihminen;Juha Tapio;2006;
Mitä silmät ei nää;Juha Tapio;2003;
Suurenmoinen elämä;Juha Tapio;2008;
Kuka näkee sut;Juha Tapio;2018;
Hyvä voittaa;Juha Tapio;2011;
Pieniä taikoja;Juha Tapio;2019;
Lapislatsulia;Juha Tapio;2013;
Tuulen valtakunta;Juha Tapio;1999;
Tuulten viemää|Tuulten viemänä;Kaija Koo;1993;
Elävien maassa;Juha Tapio;2023;
Tuulikello;Kaija Koo;1995;
Tulihevonen;Juha Tapio;2026;
Kuka sen opettaa;Kaija Koo;2014;
Sitkeä sydän;Juha Tapio;2014;k
Irti;Kaija Koo;2009;
Sinun naisesi;Kaija Koo;2016;
Taipumaton;Kaija Koo;2017;
Unihiekkamyrsky;Kaija Koo;1997;
Artisti maksaa;Irwin Goodman;1973;
Operaatio jalokivimeri;Kaija Koo;1998;
Ei tippa tapa;Irwin Goodman;1966;
Tinakenkätyttö;Kaija Koo;1999;
Poing poing poing;Irwin Goodman;1971;
Mikään ei riitä;Kaija Koo;2002;
Rentun ruusu;Irwin Goodman;1988;
Häirikkö;Irwin Goodman;1976;
Kaunis, rietas, onnellinen|Kaunis rietas onnellinen;Kaija Koo;2011;k
Härmäläinen perusjuntti;Irwin Goodman;1984;
St. Pauli ja Reeperbahn;Irwin Goodman;1970;
Vuosikerta -89;Irwin Goodman;1989;
Las Palmas;Irwin Goodman;1972;
Reteesti vaan;Irwin Goodman;1968;
Olen suomalainen;Kari Tapio;1983;
Irwinismi;Irwin Goodman;1966;
Kuin taivaisiin;Kari Tapio;2007;
Lonkalta;Irwin Goodman;1971;
Paalupaikka;Kari Tapio;2007;
Si si si;Irwin Goodman;1974;
Viimeiseen pisaraan;Kari Tapio;2009;
Myrskyn jälkeen;Kari Tapio;1985;
Klabbi;Kari Tapio;1976;
Juna kulkee;Kari Tapio;;
Bella Capri;Kari Tapio;2000;
Moe!;Raptori;1990;
Tulevat tänne sotkemaan meidän ajopuuteorian;Raptori;1991;
Sinivalkoinen ääni;Kari Tapio;2009;
In Stereo;Bomfunk MC's;1999;
Burnin' Sneakers;Bomfunk MC's;2002;
Before the Storm;Darude;2000;
Vahva;Irina;2004;
Miten valmiiksi tullaan;Irina;2009;
Älä riko kaavaa;Irina;2005;
Liiba laaba;Irina;2007;
Askeleita;Irina;;
Kaunis minä;Happoradio;2008;
Vuosipäivä;Happoradio;2006;
Elefantti;Happoradio;;
Puolimieli;Happoradio;2010;
Tuhannen riemua;Lauri Tähkä & Elonkerjuu;2006;
Asemalla;Happoradio;2003;
Tänään ei huomista murehdita;Lauri Tähkä & Elonkerjuu;2009;
Pienet ja keskisuuret elämät;Happoradio;2004;
Polte;Lauri Tähkä;2011;
Hurmaan;Lauri Tähkä;2013;
Rakkaus on lumivalkoinen;Yö;2003;
Pelko ja rakkaus;Yö;2012;
Meidän tulevat päivät;Lauri Tähkä;2019;
Puolet taivaasta - puolet helvetistä|Puolet taivaasta puolet helvetistä;Yö;2016;
Varietee;Yö;1983;
Hyvässä ja pahassa;Yö;2014;
Maailma on renki;Elonkerjuu;2006;
Antaa soittaa;Yö;1991;
Nuorallatanssija;Yö;1984;
Valtakunta;Yö;2007;
Komia on aina komia;Elonkerjuu;2003;
Loisto;Yö;2009;
Syntymähäjyt;Elonkerjuu;2004;
Kuolematon;Yö;2006;
Helvetistä itään;Kotiteollisuus;2003;m
7;Kotiteollisuus;2005;m
Kuolleen kukan nimi;Kotiteollisuus;2002;m
Tomusta ja tuhkasta;Kotiteollisuus;2000;m
Iankaikkinen;Kotiteollisuus;2006;m
Renesanssi;Fintelligens;2000;
Tän tahtiin;Fintelligens;2001;
Mun tie tai maantie;Fintelligens;;
Kokemusten summa;Fintelligens;2002;
Räjähdysvaara;Pikku G;2003;
Lisää;Fintelligens;2008;
Suora lähetys;Pikku G;2004;
Täytyy tuntuu;Fintelligens;2011;
Nostalgia;Hector;1972;
Herra Mirandos;Hector;1973;
Hectorock I|Hectorock;Hector;1974;
Liisa pien;Hector;1975;
Hotelli Hannikainen;Hector;1976;
Ruusuportti;Hector;1979;
Linnut, linnut;Hector;1980;
Eurooppa;Hector;1981;
Yhtenä iltana;Hector;1990;
Rock and Roll All Night Long;Hurriganes;1973;
Crazy Days;Hurriganes;1975;
Hot Wheels;Hurriganes;1976;
Hanger;Hurriganes;1978;
10/80;Hurriganes;1980;
Fortissimo;Hurriganes;1981;
Perjantai 14. päivä;Leevi and the Leavings;1986;
Raha ja rakkaus;Leevi and the Leavings;1985;
Mies joka toi rock'n'rollin Suomeen;Leevi and the Leavings;1980;
Häntä koipien välissä;Leevi and the Leavings;1988;
Musiikkiluokka;Leevi and the Leavings;1989;
Raparperitaivas;Leevi and the Leavings;1991;
Varasteleva joulupukki;Leevi and the Leavings;1990;
Turkmenialainen tyttöystävä;Leevi and the Leavings;1993;
Rakkauden planeetta;Leevi and the Leavings;1995;
Kerran elämässä;Leevi and the Leavings;1996;
Bulebule;Leevi and the Leavings;1998;
Hopeahääpäivä;Leevi and the Leavings;2003;
Kadonnut laakso;Leevi and the Leavings;1982;
Keskitysleirin ruokavalio;Juice Leskinen;1976;
Per Vers, runoilija;Juice Leskinen;1974;
Juice Leskinen & Coitus Int|Juice Leskinen;Juice Leskinen;1973;
Lahtikaupungin rullaluistelijat;Juice Leskinen;1976;
Tauko II;Juice Leskinen Slam;1978;
XV yö (Tauko III)|XV yö;Juice Leskinen;1980;
Ajan henki;Juice Leskinen;1981;
Taivaan kappaleita;Juice Leskinen;1991;
Sinä;Juice Leskinen;1990;
Sivilisaatio;Juice Leskinen;1984;
Maamme;Juice Leskinen;2000;
Pyromaani palaa rikospaikalle;Juice Leskinen;1985;
L;Juice Leskinen;2000;
Yölento;Juice Leskinen;1986;
Kiveä ja sämpylää;Juice Leskinen;1996;
Minä;Juice Leskinen;1987;
Kautta aikain;Juice Leskinen;1997;k
J. Karjalainen ja Mustat Lasit|J. Karjalainen;J. Karjalainen;1982;
Yö kun saapuu Helsinkiin;J. Karjalainen;1981;
Doris;J. Karjalainen;1985;
Varaani;J. Karjalainen;1986;
Keltaisessa talossa;J. Karjalainen;1990;
Päiväkirja;J. Karjalainen;1991;
Soulavaris;J. Karjalainen;2022;
Tähtilampun alla;J. Karjalainen;1992;
Suomalaista muotoiluu;J. Karjalainen;2025;
Villejä lupiineja;J. Karjalainen;1994;
Polkabilly Rebels;J. Karjalainen;2010;
Laura Häkkisen silmät;J. Karjalainen;1998;
Paratiisin pojat;J. Karjalainen;2008;
Electric Picnic;J. Karjalainen;1999;
Marjaniemessä;J. Karjalainen;2001;
Lännen-Jukka;J. Karjalainen;2006;
Et ole yksin;J. Karjalainen;2013;
Sinulle, Sofia|Sinulle Sofia;J. Karjalainen;2015;
Sä kuljetat mua;J. Karjalainen;2018;
Soittorasia;J. Karjalainen;2022;
Kun Suomi putos puusta;Ismo Alanko;1990;
Taiteilijaelämää;Ismo Alanko;1995;
Pulu;Ismo Alanko;1998;
Jäätyneitä lauluja;Ismo Alanko;1993;
Hallanvaara;Ismo Alanko;2002;
Sielun Veljet;Sielun Veljet;1983;
Hei soturit;Sielun Veljet;1984;
L'amourha;Sielun Veljet;1985;
Suomi-Finland;Sielun Veljet;1988;
Kuka teki huorin;Sielun Veljet;1986;
Idiootti;Zen Café;1999;
Helvetisti järkeä;Zen Café;2001;
Elvis istuu oikealla;Olavi Uusivirta;2012;
Vuokralainen;Zen Café;2002;
Preeria;Olavi Uusivirta;2010;
Jättiläinen;Zen Café;2003;
Me ei kuolla koskaan;Olavi Uusivirta;2005;
Laiska, tyhmä ja saamaton;Zen Café;2005;
Minä olen hullu;Olavi Uusivirta;2008;
Ua Ua;Zen Café;1998;
Ikuiset lapset;Olavi Uusivirta;2014;
Stop;Zen Café;2006;
Elämä on juhla;Samuli Putro;2009;
Hyvää yötä ja huomenta;Don Huonot;1997;
Älä sammu aurinko;Samuli Putro;2011;
Don Huonot;Don Huonot;1998;
Tavalliset hautajaiset;Samuli Putro;2012;
Kameleontti;Don Huonot;1995;
Taitekohdassa;Samuli Putro;2014;
Tähti;Don Huonot;1999;
Astronautti;Pariisin Kevät;2010;
Haloo;Neljä Ruusua;1992;
Meteoriitti;Pariisin Kevät;2008;
Neljä Ruusua;Neljä Ruusua;1990;
Kaikki on satua;Pariisin Kevät;2012;
Hyvää päivää;Neljä Ruusua;1992;
Jossain on tie ulos;Pariisin Kevät;2013;
Karelia-Express|Karelia Express;Neljä Ruusua;2001;
Musta laatikko;Pariisin Kevät;2015;
Valuva taivas;Neljä Ruusua;1999;
Kuume;Pariisin Kevät;2017;
Discopolis;CMX;1996;
Aura;CMX;1994;
Rautakantele;CMX;1995;
Vainajala;CMX;1998;
Dinosaurus Stereophonicus;CMX;2000;
Isohaara;CMX;2002;
Aion;CMX;2003;
Pedot;CMX;2005;
Talvikuningas;CMX;2007;
Aurinko;CMX;1992;
Kolmikärki;CMX;1990;
Iäti;CMX;2010;
Oi Dai;Värttinä;1991;
Seleniko;Värttinä;1992;
Elämän tarkoitus;Kolmas Nainen;1991;
Hyvää ja kaunista;Kolmas Nainen;1992;
Onnen oikotie;Kolmas Nainen;1994;
Paha minut iski;Kolmas Nainen;1989;
Hikiset siivut;Kolmas Nainen;1990;
Nylon Beat;Nylon Beat;1996;
Satasen laina;Nylon Beat;1997;
Valehtelija;Nylon Beat;1999;
Extreme;Nylon Beat;2001;
Syvään valoon;Uniklubi;2009;
12 apinaa;Nylon Beat;2002;
Rakkautta ja piikkilankaa;Uniklubi;2004;
Frendit;Tiktak;1999;
Luotisade;Uniklubi;2007;
Jotain muuta;Tiktak;2001;
Myrskyn edellä;Tiktak;2005;
Ikuinen virta;Indica;2004;
Ympyrää;Tiktak;2003;
Romeo ja Julia;Movetron;;
Irtokarkkeja;Movetron;2008;k
Valoissa;Indica;2008;
Pelko ja viha;Pelle Miljoona;1979;
Tuuliset tienoot;Indica;2005;
Plays Metallica by Four Cellos|Plays Metallica;Apocalyptica;1996;m
Kadonnut puutarha;Indica;2007;
Inquisition Symphony;Apocalyptica;1998;m
When I Become Me;Hanna Pakarinen;2004;
Reflections;Apocalyptica;2003;m
Stronger;Hanna Pakarinen;2005;
Worlds Collide;Apocalyptica;2007;m
War of Love;Negative;2003;
Tales from the Thousand Lakes;Amorphis;1994;m
Sweet & Deceitful;Negative;2004;
Elegy;Amorphis;1996;m
Anorectic;Negative;2006;
Skyforger;Amorphis;2009;m
Onnen vuodet;Jonne Aaron;;
Silent Waters;Amorphis;2007;m
Risteyksessä;Jonne Aaron;;
Eclipse;Amorphis;2006;m
Under the Red Cloud;Amorphis;2015;m
Queen of Time;Amorphis;2018;m
My Winter Storm;Tarja Turunen;2007;m
What Lies Beneath;Tarja Turunen;2010;m
On the Way to Wonderland;Sunrise Avenue;2006;
Popgasm;Sunrise Avenue;2009;
Out of Style;Sunrise Avenue;2011;
Signs of Life;Poets of the Fall;2005;
Carnival of Rust;Poets of the Fall;2006;
Revolution Roulette;Poets of the Fall;2008;
Episode;Stratovarius;1996;m
Visions;Stratovarius;1997;m
Destiny;Stratovarius;1998;m
Infinite;Stratovarius;2000;m
Blessed Be;The 69 Eyes;2000;
Paris Kills;The 69 Eyes;2002;
Devils;The 69 Eyes;2004;
Amok;Sentenced;1995;m
Down;Sentenced;1996;m
The Cold White Light;Sentenced;2002;m
The Funeral Album;Sentenced;2005;m
Karkelo;Korpiklaani;2009;m
Tervaskanto;Korpiklaani;2007;m
Tales Along This Road;Korpiklaani;2006;m
Voice of Wilderness;Korpiklaani;2005;m
Iron;Ensiferum;2004;m
Victory Songs;Ensiferum;2007;m
Jaktens tid;Finntroll;2001;m
Nattfödd;Finntroll;2004;m
Wintersun;Wintersun;2004;m
Time I;Wintersun;2012;m
Exit Emotions;Blind Channel;2024;m
Lifestyles of the Sick & Dangerous|Lifestyles of the Sick and Dangerous;Blind Channel;2022;m
Bangkok Shocks, Saigon Shakes, Hanoi Rocks|Bangkok Shocks, Saigon Shakes;Hanoi Rocks;1981;
Two Steps from the Move;Hanoi Rocks;1984;
Back to Mystery City;Hanoi Rocks;1983;
Oriental Beat;Hanoi Rocks;1982;
Joka päivä koko päivä;Elastinen;2015;
Iso kuva;Elastinen;2015;
Tapa poika;Pyhimys;;
Profeetat kävi täällä;Elastinen;2017;
Olisinpa täällä;Pyhimys;2019;
Elastinen feat.;Elastinen;2016;
Mikko;Pyhimys;2020;
Uusia muistoi;Elastinen;2020;
Pettymys;Pyhimys;;
EK2;Elastinen;2024;
Paranoid;Pyhimys;2011;
E.L.A.;Elastinen;2007;
T;Teflon Brothers;;
Anna soida;Elastinen;2006;
Circus;Teflon Brothers;2019;
Loppuunmyyty;Teflon Brothers;2021;
Diplomaatti;Gettomasa;2018;
17;Gettomasa;2017;
Valkoisten dyynien ratsastajat;Teflon Brothers;2013;
Kalamies;Gettomasa;2020;
Versus;Mikael Gabriel;2017;
Mun maailma;Mikael Gabriel;2013;
Chosen One;Gettomasa;2016;
Pohjosen poika;Mikael Gabriel;2011;
Isänpäivä;Teflon Brothers;2014;
5 miljoonaa muuta;Mikael Gabriel;2009;
Vastustamaton;Gettomasa;2022;
8190;Mikael Gabriel;2011;
Ääripäät;Mikael Gabriel;;
Kaikki tai ei mitään;Petri Nygård;2009;
Valmis mihin vaan;Petri Nygård;2013;
Arttu Wiskari;Arttu Wiskari;2011;
Sirpaleet;Arttu Wiskari;2014;
Kaikkee pitää olla;Petri Nygård;2009;
Tappavan hiljainen rivarinpätkä;Arttu Wiskari;2013;
Suomen muotoisen pilven alla;Arttu Wiskari;;
IV;Arttu Wiskari;2016;
29 syntiä;Petri Nygård;2011;
Varpunen tuulikaapissa;Arttu Wiskari;2024;
In Beat;Topi Sorsakoski & Agents;1986;
Suomi Finland perkele;Arttu Wiskari;2026;
Mun levy!|Mun levy;Petri Nygård;2000;
Besame mucho;Topi Sorsakoski & Agents;1987;
Petri presidentixi;Petri Nygård;2001;
Pop;Topi Sorsakoski & Agents;1988;
Hovinarrin paluu;Petri Nygård;2002;
Katson sineen taivaan;Katri Helena;;
Alaston Suåmi;Petri Nygård;2020;
Anna mulle tähtitaivas;Katri Helena;1992;
Lady Love;Katri Helena;1976;
Lähemmäksi;Katri Helena;;
Paloma blanca;Katri Helena;1975;
Puhelinlangat laulaa;Katri Helena;;
Missä oot;Katri Helena;2007;
Virsiä;Samuli Edelmann;2007;
Taivaan tie;Katri Helena;2014;
Voittola;Samuli Edelmann;2006;
Vie minut pois;Paula Koivuniemi;1980;
Vaiheet;Samuli Edelmann;;
Aikuinen nainen;Paula Koivuniemi;1982;
Virsiä 2;Samuli Edelmann;;
Yöperhonen;Paula Koivuniemi;2006;
Pienellä kivellä;Samuli Edelmann;;
Tummat silmät, ruskea tukka;Paula Koivuniemi;;
Vaiheet 2;Samuli Edelmann;2019;
Matka;Paula Koivuniemi;2012;
Yön valot;Samuli Edelmann;;
Nainen;Paula Koivuniemi;2009;
Pimeä onni;Samuli Edelmann;2010;
Surun pyyhit silmistäni;Kirka;1988;
Tsingis Khan;Frederik;1979;
The Spell;Kirka;1987;
Tulin, näin ja voitin;Frederik;1972;
Hengaillaan;Kirka;1983;
Olen Dracula;Frederik;1977;
Anna käsi;Kirka;1989;
Kolmekymppinen;Frederik;1980;
R.O.C.K.;Kirka;1986;
Roadstar;Frederik;1983;
Pyydä vain;Kirka;1992;
Tuu jo tangoon;Frederik;1978;
Vesku Helismaasta;Vesa-Matti Loiri;;
Rokkivaari Hotanen;Tapani Kansa;1978;
Eino Leino;Vesa-Matti Loiri;1978;
Kuinka paljon rakkautta;Tapani Kansa;1975;
Uusi laulu;Vesa-Matti Loiri;;
Lasihelmipeli;Vesa-Matti Loiri;;
Inari;Vesa-Matti Loiri;2007;
Hyvää puuta;Vesa-Matti Loiri;2009;
Ivalo;Vesa-Matti Loiri;2006;
Eino Leino 2;Vesa-Matti Loiri;1980;
Kasari;Vesa-Matti Loiri;2008;
Eino Leino 3;Vesa-Matti Loiri;1985;
Skarabee;Vesa-Matti Loiri;2016;
Tuomittuna kulkemaan;Vesa-Matti Loiri;2013;
Naurava kulkuri;Vesa-Matti Loiri;;
4 + 20|4+20;Vesa-Matti Loiri;1971;
Vesa-Matti Loiri (4+20);Vesa-Matti Loiri;;
Ystävän laulut;Vesa-Matti Loiri;2003;
Näin käy rock and roll|Näin käy rock & roll;Rauli Badding Somerjoki;1975;
Pyhät tekstit;Vesa-Matti Loiri;2016;
Ikkunaprinsessa;Rauli Badding Somerjoki;1982;
Laivat;Rauli Badding Somerjoki;1985;
Sydämeeni joulun teen;Vesa-Matti Loiri;1988;
Sydän lämpöä täys;Rauli Badding Somerjoki;1975;
Synnyin rokkaamaan;Rauli Badding Somerjoki;1971;
Tähdet, tähdet|Tähdet tähdet;Rauli Badding Somerjoki;1983;
Mä haluan viihdyttää|Mä haluun viihdyttää;Kikka;;
Kikka 3|Kikka III;Kikka;;
Kiihkeät tuulet;Kikka;1990;
Pää kiinni painajainen!!;Klamydia;;
Ota vaatteet pois;Kikka;1994;
Punktsipum;Klamydia;;
Käyrä nousemaan;Kikka;1993;
Los celibatos;Klamydia;1991;
Masturbaatio ilman käsiä;Klamydia;1993;
Parhaat puoleni;Kikka;1992;
Tippurikvartetti;Klamydia;1994;
Älpee;Klamydia;1989;
Lahjattomat;Klamydia;1995;
Klamydia;Klamydia;;
Klamysutra;Klamydia;1996;
Rakkaus päällemme sataa;Suvi Teräsniska;;
Tango Delirium;Klamydia;1997;
Särkyneiden sydänten tie;Suvi Teräsniska;2008;
Zulupohjalta;Klamydia;1999;
Joulun henki;Suvi Teräsniska;2014;
Rujoa taidetta;Klamydia;2009;
Tulkoon joulu;Suvi Teräsniska;2009;
Loputon luokkaretki;Klamydia;2011;
Afrikan tähti;Tuure Kilpeläinen;;
XXV;Klamydia;2013;
Pohjantuuli;Suvi Teräsniska;2013;
Antisupersankarit;Klamydia;2016;
Surusilmäinen kauneus;Tuure Kilpeläinen;2016;
Aikuisilta kielletty;Klamydia;2018;
Sinä olet kaunis;Suvi Teräsniska;2016;
Valon pisaroita;Tuure Kilpeläinen;2011;
Pahalta piilossa;Suvi Teräsniska;2011;
Erämaa;Tuure Kilpeläinen;2011;
Hän tanssi kanssa enkeleiden;Suvi Teräsniska;2013;
Kaikki tiet vievät Peltolaan;Maustetytöt;2019;
Ihmisen poika;Suvi Teräsniska;2019;
Draaman kaari viehättää;Behm;2020;
Iltalauluja;Suvi Teräsniska;2020;
Eivät enkelitkään ilman siipiä lennä;Maustetytöt;2020;
Itken jos mua huvittaa;Maustetytöt;2026;
Merkittävät erot;Behm;2023;
Maustetytöt x Agents;Maustetytöt;2022;
Maailman onnellisin kansa;Maustetytöt;;
Hyvikset ja pahikset;Kuumaa;2023;
Villi lapsi;Ellinoora;2016;
Vaaleanpunainen vallankumous;Ellinoora;2019;
Kuumaa;Kuumaa;2019;
Viimeinen romantikko;Ellinoora;2021;
Melankolisten laulujen klubi;Ellinoora;2025;
Pisara meressä;Kuumaa;2024;
Valoa varten;Kuumaa;2026;
Kunpa oisin kertonut;Mirella;2024;
Erika Vikman;Erika Vikman;2021;
Hunningolla;Erin;2011;
Jari Sillanpää;Jari Sillanpää;1996;
Varastetut helmet;Jari Sillanpää;1998;
Sä osaat!|Sä osaat;Erin;2013;
Hyvää joulua;Jari Sillanpää;;
Auringonnousu;Jari Sillanpää;1997;
Seliseli;Erin;2016;
Rakkaudella merkitty mies;Jari Sillanpää;;
Miljoona vastausta;Erin;;
Tähtikaaren taa;Aikakone;1995;
Follow Me;Isac Elliot;2014;
Toiseen maailmaan;Aikakone;1996;
Maa;Aikakone;1998;
Wake Up World;Isac Elliot;2013;
2.0;Aikakone;2000;
Have U Seen Her?|Have You Seen Her;Alma;2020;
2001;Aikakone;2001;
Faith;Isac Elliot;2017;
Hääväki saapuu;Elokuu;2012;
Kävi miten kävi;Isac Elliot;2023;
Kiittämätön;Gasellit;;
Aina;Gasellit;2013;
Vanhasta uuteen;Isac Elliot;2025;
Seis;Gasellit;2015;
Kylmästä lämpimään;Jukka Poika;2011;
Elämäntyyli;Jukka Poika;2015;
Veli;Gasellit;2017;
Äänipää;Jukka Poika;2007;
Mansion Music;Isac Elliot;2026;
Jano;Gasellit;2018;
Laulajan testamentti;Jukka Poika;2008;
Zen;Gasellit;2021;
Anna Abreu;Anna Abreu;2007;
Yhdestä puusta;Jukka Poika;2012;
Now;Anna Abreu;2008;
Maapallo;Raappana;2010;
Päivä on nuori;Raappana;2007;
Just a Pretty Face?;Anna Abreu;2009;
Tuuliajolla;Raappana;2012;
Rush;Anna Abreu;2011;
Support de Microphones;Don Johnson Big Band;2003;
V;Anna Abreu;2014;
Breaking Daylight;Don Johnson Big Band;2003;
Räppäri;Ibe;2023;
Käyn ahon laitaa;Juha Vainio;1979;
Albatrossi ja sorsa;Juha Vainio;1981;
Perkele!;Ibe;2020;
Sellaista elämä on;Juha Vainio;1983;
Kari Tapio;Kari Tapio;;
Viiskymppisen viisut;Juha Vainio;1991;
ViO;Ibe;2022;
Kansi kiinni ja kuulemiin;Juha Vainio;1976;
Kohdusta hautaan;Tuomari Nurmio;1979;
Viisari värähtää;Juha Vainio;1972;
Ibelius;Ibe;2019;
Tulin, näin ja soitin;Juha Vainio;1975;
Lasten mehuhetki;Tuomari Nurmio;;
YUNO;Averagekidluke;2024;
Maailmanpyörä palaa;Tuomari Nurmio;;
DENIM;Averagekidluke;2025;
Käytettyä rakkautta;Tuomari Nurmio;;
ROADMAN;Turisti;2024;
Punainen planeetta;Tuomari Nurmio;1982;
Dumari ja Spuget;Tuomari Nurmio;2013;
Magic City;Turisti;2025;
Karaokekuningas;Tuomari Nurmio;1995;
Varoittava esimerkki;Tehosekoitin;1999;
Dynastia;Portion Boys;2023;
Köyhät syntiset;Tehosekoitin;1997;
24K;Evelina;2016;
Rock'n'roll monster movie show;Tehosekoitin;1998;
Aino;Lauri Haav;2023;
Freak out;Tehosekoitin;2001;
Se viimeinen kesä;Lauri Haav;2022;
Spell of Iron;Tarot;1986;m
No Haav No Love;Lauri Haav;2026;
Crows Fly Black;Tarot;2006;m
AMK Dropout;Kasmir;2014;
Kurimus;Mokoma;2003;m
Ceissi;Cledos;2020;
Tämän maailman ruhtinaan hovi;Mokoma;2004;m
Euro musik;Cledos;2023;
Kuoleman laulukunnaat;Mokoma;2006;m
Sanansaattaja;Sexmane;2024;
Sydänjuuret;Mokoma;2007;m
Bess;Bess;2019;
Lopunajan merkit;Timo Rautiainen & Trio Niskalaukaus;1999;m
Time Machine;Alma;2023;
Rajaportti;Timo Rautiainen & Trio Niskalaukaus;2002;m
Stig;Stig;2015;
Kylmä tila;Timo Rautiainen & Trio Niskalaukaus;2004;m
Puumaa mä metsästän;Stig;2012;
Uudet kymmenen käskyä;Stam1na;2006;m
Raja;Stam1na;2008;m
Taival;Stam1na;2018;m
Viimeinen Atlantis;Stam1na;2010;m
Elokuutio;Stam1na;2016;m
Nocebo;Stam1na;2012;m
Novus Ordo Mundi;Stam1na;2021;m
SLK;Stam1na;2014;m
X;Stam1na;2023;m
Apnea;Stam1na;2026;m
Jurahevin kuninkaat;Hevisaurus;2009;m
Räyh!;Hevisaurus;2011;m
Räyhällistä joulua;Hevisaurus;;m
Soittakaa Juranoid!;Hevisaurus;2015;m
Hirmuliskojen yö;Hevisaurus;2010;m
Bändikouluun!;Hevisaurus;2019;m
Fröbelin Palikat;Fröbelin Palikat;;
Sutsisatsi;Fröbelin Palikat;1993;
Vihreä vallankumous;Hevisaurus;2013;m
Hippulat vinkumaan;Fröbelin Palikat;1996;
Vuosi nolla|Vuosi 0;;;
Zupadibum;Fröbelin Palikat;1998;
Mikä minusta tulee isona?;Hevisaurus;;m
Pii-Paa;Fröbelin Palikat;2004;
Hopeinen kuu;Olavi Virta;;
Kadonneen louhikäärmeen arvoitus;Hevisaurus;2012;m
Matkustaja;Egotrippi;2003;
10;Egotrippi;2017;
Alter ego;Egotrippi;2001;
Helsinki - Hollola|Helsinki Hollola;Egotrippi;2000;
Vielä koittaa uusi aika;Egotrippi;;
Superego;Egotrippi;1997;
20 suosikkia;;;k
Egotrippi;Egotrippi;1995;
"""
KARKI_U = """
Thriller;Michael Jackson;1982;
Nevermind;Nirvana;1991;
Abbey Road;The Beatles;1969;
Back in Black;AC/DC;1980;m
The Dark Side of the Moon|Dark Side of the Moon;Pink Floyd;1973;
21|Twenty One;Adele;2011;
The Wall|Pink Floyd The Wall;Pink Floyd;1979;
Bad;Michael Jackson;1987;
Metallica|Black Album|The Black Album|Musta albumi;Metallica;1991;m
1989;Taylor Swift;2014;
Sgt. Pepper's Lonely Hearts Club Band|Sgt. Pepper|Sgt Peppers|Sergeant Pepper;The Beatles;1967;
Appetite for Destruction;Guns N’ Roses;1987;m
Master of Puppets;Metallica;1986;m
25;Adele;2015;
Rumours|Rumors;Fleetwood Mac;1977;
Born in the U.S.A.|Born in the USA;Bruce Springsteen;1984;
Hybrid Theory;Linkin Park;2000;m
A Night at the Opera;Queen;1975;
Let It Be;The Beatles;1970;
Dangerous;Michael Jackson;1991;
The Beatles|White Album|The White Album|Valkoinen albumi|Beatles;The Beatles;1968;
Highway to Hell;AC/DC;1979;m
American Idiot;Green Day;2004;
Arrival;ABBA;1976;
Hotel California;Eagles;1976;
Purple Rain;Prince;1984;s
Like a Virgin;Madonna;1984;
Led Zeppelin IV|IV|Led Zeppelin 4;Led Zeppelin;1971;
Lemonade;Beyoncé;2016;
OK Computer;Radiohead;1997;
Meteora;Linkin Park;2003;m
Joshua Tree|The Joshua Tree;U2;1987;
Back to Black;Amy Winehouse;2006;
The Number of the Beast|Number of the Beast;Iron Maiden;1982;m
Folklore;Taylor Swift;2020;
Midnights;Taylor Swift;2022;
The Tortured Poets Department|Tortured Poets Department|TTPD;Taylor Swift;2024;
The Life of a Showgirl|Life of a Showgirl;Taylor Swift;2025;
Reputation;Taylor Swift;2017;
Lover;Taylor Swift;2019;
Evermore;Taylor Swift;2020;
Fearless;Taylor Swift;2008;
Speak Now;Taylor Swift;2010;
Red;Taylor Swift;2012;
The Fame;Lady Gaga;2008;
Born This Way;Lady Gaga;2011;
Revolver;The Beatles;1966;
Help!|Help;The Beatles;1965;s
Yellow Submarine;The Beatles;1969;s
Rubber Soul;The Beatles;1965;
A Hard Day's Night;The Beatles;1964;s
Please Please Me;The Beatles;1963;
Magical Mystery Tour;The Beatles;1967;
Gold|ABBA Gold|Gold: Greatest Hits;ABBA;1992;k
Greatest Hits;Queen;1981;k
The Marshall Mathers LP|Marshall Mathers LP;Eminem;2000;
The Eminem Show|Eminem Show;Eminem;2002;
Legend;Bob Marley;1984;k
Divide|÷;Ed Sheeran;2017;
Multiply|x;Ed Sheeran;2014;
Plus|+;Ed Sheeran;2011;
Equals|=;Ed Sheeran;2021;
Subtract;Ed Sheeran;2023;
Autumn Variations;Ed Sheeran;2023;
Play;Ed Sheeran;2025;
19;Adele;2008;
30;Adele;2021;
When We All Fall Asleep, Where Do We Go?|When We All Fall Asleep;Billie Eilish;2019;
Happier Than Ever;Billie Eilish;2021;
Hit Me Hard and Soft;Billie Eilish;2024;
...Baby One More Time|Baby One More Time;Britney Spears;1999;
Future Nostalgia;Dua Lipa;2020;
Radical Optimism;Dua Lipa;2024;
Teenage Dream;Katy Perry;2010;
In Utero;Nirvana;1993;
Off the Wall;Michael Jackson;1979;
Californication;Red Hot Chili Peppers;1999;
Paranoid;Black Sabbath;1970;m
Black Sabbath;Black Sabbath;1970;m
Ten;Pearl Jam;1991;
Dookie;Green Day;1994;
Ride the Lightning;Metallica;1984;m
Kill 'Em All|Kill Em All;Metallica;1983;m
...And Justice for All|And Justice for All;Metallica;1988;m
St. Anger|Saint Anger;Metallica;2003;m
Death Magnetic;Metallica;2008;m
Load;Metallica;1996;m
Reload;Metallica;1997;m
72 Seasons;Metallica;2023;m
Hardwired... to Self-Destruct|Hardwired;Metallica;2016;m
Wish You Were Here;Pink Floyd;1975;
Animals;Pink Floyd;1977;
The Piper at the Gates of Dawn;Pink Floyd;1967;
The Division Bell;Pink Floyd;1994;
Never Mind the Bollocks, Here's the Sex Pistols|Never Mind the Bollocks|Nevermind the Bollocks;Sex Pistols;1977;
Slippery When Wet;Bon Jovi;1986;
Jagged Little Pill;Alanis Morissette;1995;
Come On Over;Shania Twain;1997;
Spice|Spice Girls;Spice Girls;1996;
Spiceworld|Spice World;Spice Girls;1997;s
Aquarium;Aqua;1997;
Happy Nation;Ace of Base;1992;
The Sign;Ace of Base;1993;
True Blue;Madonna;1986;
Like a Prayer;Madonna;1989;
Ray of Light;Madonna;1998;
Music;Madonna;2000;
Confessions on a Dance Floor|Confessions;Madonna;2005;
Hard Candy;Madonna;2008;
(What's the Story) Morning Glory?|Morning Glory|What's the Story Morning Glory;Oasis;1995;
Definitely Maybe;Oasis;1994;
Be Here Now;Oasis;1997;
The Rise and Fall of Ziggy Stardust and the Spiders from Mars|Ziggy Stardust;David Bowie;1972;
Let's Dance;David Bowie;1983;
Heroes|"Heroes";David Bowie;1977;
Aladdin Sane;David Bowie;1973;
Blackstar;David Bowie;2016;
Random Access Memories;Daft Punk;2013;
Discovery;Daft Punk;2001;
Homework;Daft Punk;1997;
Use Your Illusion I|Use Your Illusion;Guns N’ Roses;1991;m
Use Your Illusion II;Guns N’ Roses;1991;m
Chinese Democracy;Guns N’ Roses;2008;m
Toxicity;System of a Down;2001;m
Mezmerize;System of a Down;2005;m
Hypnotize;System of a Down;2005;m
System of a Down;System of a Down;1998;m
Mutter;Rammstein;2001;m
Sehnsucht;Rammstein;1997;m
Herzeleid;Rammstein;1995;m
Reise, Reise|Reise Reise;Rammstein;2004;m
Rosenrot;Rammstein;2005;m
Liebe ist für alle da;Rammstein;2009;m
Zeit;Rammstein;2022;m
Bleach;Nirvana;1989;
MTV Unplugged in New York|Nirvana Unplugged|Unplugged in New York;Nirvana;1994;
Reign in Blood;Slayer;1986;m
Painkiller;Judas Priest;1990;m
British Steel;Judas Priest;1980;m
Screaming for Vengeance;Judas Priest;1982;m
Iron Maiden;Iron Maiden;1980;m
Killers;Iron Maiden;1981;m
Powerslave;Iron Maiden;1984;m
Piece of Mind;Iron Maiden;1983;m
Fear of the Dark;Iron Maiden;1992;m
Somewhere in Time;Iron Maiden;1986;m
Seventh Son of a Seventh Son;Iron Maiden;1988;m
Brave New World;Iron Maiden;2000;m
Senjutsu;Iron Maiden;2021;m
The Black Parade|Black Parade;My Chemical Romance;2006;
Bat Out of Hell;Meat Loaf;1977;
Brothers in Arms;Dire Straits;1985;
Hysteria;Def Leppard;1987;m
The Final Countdown|Final Countdown;Europe;1986;m
Hunting High and Low;a-ha;1985;
Look Sharp!;Roxette;1988;
Joyride;Roxette;1991;
Crash! Boom! Bang!|Crash Boom Bang;Roxette;1994;
Super Trouper;ABBA;1980;
Voulez-Vous;ABBA;1979;
The Visitors;ABBA;1981;
Waterloo;ABBA;1974;
Voyage;ABBA;2021;
Ring Ring;ABBA;1973;
The Album|ABBA The Album;ABBA;1977;
ABBA;ABBA;1975;
Hot Fuss;The Killers;2004;
Parachutes;Coldplay;2000;
A Rush of Blood to the Head;Coldplay;2002;
X&Y;Coldplay;2005;
Viva la Vida or Death and All His Friends|Viva la Vida;Coldplay;2008;
Mylo Xyloto;Coldplay;2011;
Ghost Stories;Coldplay;2014;
Music of the Spheres;Coldplay;2021;
Achtung Baby;U2;1991;
War;U2;1983;
Boy;U2;1980;
All That You Can't Leave Behind;U2;2000;
Exile on Main St.|Exile on Main Street;The Rolling Stones;1972;
Sticky Fingers;The Rolling Stones;1971;
Let It Bleed;The Rolling Stones;1969;
Beggars Banquet;The Rolling Stones;1968;
Some Girls;The Rolling Stones;1978;
Hackney Diamonds;The Rolling Stones;2023;
Aftermath;The Rolling Stones;1966;
Pet Sounds;The Beach Boys;1966;
Are You Experienced|Are You Experienced?;Jimi Hendrix;1967;
Electric Ladyland;Jimi Hendrix;1968;
The Doors;The Doors;1967;
L.A. Woman|LA Woman;The Doors;1971;
Highway 61 Revisited;Bob Dylan;1965;
Blonde on Blonde;Bob Dylan;1966;
Blood on the Tracks;Bob Dylan;1975;
Imagine;John Lennon;1971;
Band on the Run;Paul McCartney;1973;
Elvis Presley;Elvis Presley;1956;
Blue Hawaii;Elvis Presley;1961;s
G.I. Blues;Elvis Presley;1960;s
King Creole;Elvis Presley;1958;s
From Elvis in Memphis;Elvis Presley;1969;
Born to Run;Bruce Springsteen;1975;
The River;Bruce Springsteen;1980;
Nebraska;Bruce Springsteen;1982;
Darkness on the Edge of Town;Bruce Springsteen;1978;
Led Zeppelin|Led Zeppelin I|Led Zeppelin 1;Led Zeppelin;1969;
Led Zeppelin II|Led Zeppelin 2;Led Zeppelin;1969;
Led Zeppelin III|Led Zeppelin 3;Led Zeppelin;1970;
Houses of the Holy;Led Zeppelin;1973;
Physical Graffiti;Led Zeppelin;1975;
Machine Head;Deep Purple;1972;m
Deep Purple in Rock|In Rock;Deep Purple;1970;m
Goodbye Yellow Brick Road;Elton John;1973;
Tapestry;Carole King;1971;
Bridge over Troubled Water;Simon & Garfunkel;1970;
Graceland;Paul Simon;1986;
London Calling;The Clash;1979;
Ramones;Ramones;1976;
Exodus;Bob Marley;1977;
Catch a Fire;Bob Marley;1973;
Kind of Blue;Miles Davis;1959;
Dynasty;Kiss;1979;
Destroyer;Kiss;1976;
Love Gun;Kiss;1977;
Alive!;Kiss;1975;
News of the World;Queen;1977;
Innuendo;Queen;1991;
A Kind of Magic;Queen;1986;
The Miracle;Queen;1989;
Jazz;Queen;1978;
The Game;Queen;1980;
The Works;Queen;1984;
Hot Space;Queen;1982;
Made in Heaven;Queen;1995;
Queen;Queen;1973;
Queen II|Queen 2;Queen;1974;
Sheer Heart Attack;Queen;1974;
A Day at the Races;Queen;1976;
Flash Gordon;Queen;1980;s
Dirty Deeds Done Dirt Cheap;AC/DC;1976;m
Let There Be Rock;AC/DC;1977;m
Powerage;AC/DC;1978;m
High Voltage;AC/DC;1975;m
For Those About to Rock We Salute You|For Those About to Rock;AC/DC;1981;m
The Razors Edge|Razor's Edge;AC/DC;1990;m
Black Ice;AC/DC;2008;m
Rock or Bust;AC/DC;2014;m
Power Up;AC/DC;2020;m
Stiff Upper Lip;AC/DC;2000;m
Blood Sugar Sex Magik;Red Hot Chili Peppers;1991;
By the Way;Red Hot Chili Peppers;2002;
Stadium Arcadium;Red Hot Chili Peppers;2006;
Nimrod;Green Day;1997;
21st Century Breakdown;Green Day;2009;
Minutes to Midnight;Linkin Park;2007;
From Zero;Linkin Park;2024;
A Thousand Suns;Linkin Park;2010;
One More Light;Linkin Park;2017;
Enema of the State;blink-182;1999;
Fallen;Evanescence;2003;m
The Open Door;Evanescence;2006;m
Let Go;Avril Lavigne;2002;
Under My Skin;Avril Lavigne;2004;
The Best Damn Thing;Avril Lavigne;2007;
Oops!... I Did It Again|Oops I Did It Again;Britney Spears;2000;
Britney;Britney Spears;2001;
In the Zone;Britney Spears;2003;
Blackout;Britney Spears;2007;
Circus;Britney Spears;2008;
Femme Fatale;Britney Spears;2011;
Millennium;Backstreet Boys;1999;
Backstreet's Back;Backstreet Boys;1997;
Laundry Service;Shakira;2001;
Oral Fixation, Vol. 2|Oral Fixation;Shakira;2005;
She Wolf;Shakira;2009;
Loud;Rihanna;2010;
Good Girl Gone Bad;Rihanna;2007;
Anti;Rihanna;2016;
Unapologetic;Rihanna;2012;
Talk That Talk;Rihanna;2011;
Rated R;Rihanna;2009;
Music of the Sun;Rihanna;2005;
A Girl like Me;Rihanna;2006;
Dangerously in Love;Beyoncé;2003;
I Am... Sasha Fierce|I Am Sasha Fierce;Beyoncé;2008;
Beyoncé;Beyoncé;2013;
Renaissance;Beyoncé;2022;
Cowboy Carter;Beyoncé;2024;
B'Day;Beyoncé;2006;
4;Beyoncé;2011;
Artpop;Lady Gaga;2013;
Chromatica;Lady Gaga;2020;
Mayhem;Lady Gaga;2025;
Joanne;Lady Gaga;2016;
Purpose;Justin Bieber;2015;
Believe;Justin Bieber;2012;
My World 2.0|My World;Justin Bieber;2010;
Justice;Justin Bieber;2021;
Changes;Justin Bieber;2020;
Swag;Justin Bieber;2025;
After Hours;The Weeknd;2020;
Starboy;The Weeknd;2016;
Dawn FM;The Weeknd;2022;
Beauty Behind the Madness;The Weeknd;2015;
Hurry Up Tomorrow;The Weeknd;2025;
Thank U, Next|Thank You Next;Ariana Grande;2019;
Sweetener;Ariana Grande;2018;
Positions;Ariana Grande;2020;
Dangerous Woman;Ariana Grande;2016;
My Everything;Ariana Grande;2014;
Eternal Sunshine;Ariana Grande;2024;
Short n' Sweet;Sabrina Carpenter;2024;
Emails I Can't Send;Sabrina Carpenter;2022;
Man's Best Friend;Sabrina Carpenter;2025;
Sour;Olivia Rodrigo;2021;
Guts;Olivia Rodrigo;2023;
Harry's House;Harry Styles;2022;
Fine Line;Harry Styles;2019;
Harry Styles;Harry Styles;2017;
Up All Night;One Direction;2011;
Take Me Home;One Direction;2012;
Midnight Memories;One Direction;2013;
Four;One Direction;2014;
Made in the A.M.;One Direction;2015;
Brat;Charli XCX;2024;
The Rise and Fall of a Midwest Princess;Chappell Roan;2023;
Born to Die;Lana Del Rey;2012;
Ultraviolence;Lana Del Rey;2014;
Norman Fucking Rockwell!|Norman Fucking Rockwell;Lana Del Rey;2019;
Lust for Life;Lana Del Rey;2017;
AM;Arctic Monkeys;2013;
Whatever People Say I Am, That's What I'm Not;Arctic Monkeys;2006;
Favourite Worst Nightmare;Arctic Monkeys;2007;
True;Avicii;2013;
Stories;Avicii;2015;
Tim;Avicii;2019;
Doo-Wops & Hooligans;Bruno Mars;2010;
Unorthodox Jukebox;Bruno Mars;2012;
24K Magic;Bruno Mars;2016;
The College Dropout;Kanye West;2004;
Graduation;Kanye West;2007;
Yeezus;Kanye West;2013;
My Beautiful Dark Twisted Fantasy;Kanye West;2010;
808s & Heartbreak;Kanye West;2008;
Donda;Kanye West;2021;
The Life of Pablo;Kanye West;2016;
Scorpion;Drake;2018;
Views;Drake;2016;
Take Care;Drake;2011;
Certified Lover Boy;Drake;2021;
To Pimp a Butterfly;Kendrick Lamar;2015;
Damn|DAMN.;Kendrick Lamar;2017;
Good Kid, M.A.A.D City|Good Kid Maad City;Kendrick Lamar;2012;
GNX;Kendrick Lamar;2024;
Astroworld;Travis Scott;2018;
Utopia;Travis Scott;2023;
Igor;Tyler, the Creator;2019;
Flower Boy;Tyler, the Creator;2017;
Chromakopia;Tyler, the Creator;2024;
Blonde;Frank Ocean;2016;
Channel Orange;Frank Ocean;2012;
Get Rich or Die Tryin'|Get Rich or Die Trying;50 Cent;2003;
The Massacre;50 Cent;2005;
The Slim Shady LP|Slim Shady LP;Eminem;1999;
Encore;Eminem;2004;
Relapse;Eminem;2009;
Recovery;Eminem;2010;
The Marshall Mathers LP 2;Eminem;2013;
Kamikaze;Eminem;2018;
The Death of Slim Shady (Coup de Grâce)|The Death of Slim Shady;Eminem;2024;
The Chronic;Dr. Dre;1992;
2001;Dr. Dre;1999;
Doggystyle;Snoop Dogg;1993;
All Eyez on Me;Tupac Shakur;1996;
Ready to Die;The Notorious B.I.G.;1994;
Illmatic;Nas;1994;
Hollywood's Bleeding;Post Malone;2019;
Beerbongs & Bentleys;Post Malone;2018;
Map of the Soul: 7|Map of the Soul 7;BTS;2020;
Born Pink;Blackpink;2022;
The Album;Blackpink;2020;
Supernatural;Santana;1999;
Rage Against the Machine;Rage Against the Machine;1992;
Superunknown;Soundgarden;1994;
The Colour and the Shape;Foo Fighters;1997;
Foo Fighters;Foo Fighters;1995;
Wasting Light;Foo Fighters;2011;
Kid A;Radiohead;2000;
In Rainbows;Radiohead;2007;
The Bends;Radiohead;1995;
Dummy;Portishead;1994;
Mezzanine;Massive Attack;1998;
The Fat of the Land;The Prodigy;1997;
Music for the Jilted Generation;The Prodigy;1994;
Debut;Björk;1993;
Homogenic;Björk;1997;
Post;Björk;1995;
Parklife;Blur;1994;
Urban Hymns;The Verve;1997;
Violator;Depeche Mode;1990;
Music for the Masses;Depeche Mode;1987;
Disintegration;The Cure;1989;
The Queen Is Dead;The Smiths;1986;
Unknown Pleasures;Joy Division;1979;
Rio;Duran Duran;1982;
Faith;George Michael;1987;
Make It Big;Wham!;1984;
Whitney Houston;Whitney Houston;1985;
Whitney;Whitney Houston;1987;
Private Dancer;Tina Turner;1984;
She's So Unusual;Cyndi Lauper;1983;
Falling into You;Céline Dion;1996;
Let's Talk About Love;Céline Dion;1997;
A New Day Has Come;Céline Dion;2002;
Music Box;Mariah Carey;1993;
Daydream;Mariah Carey;1995;
Butterfly;Mariah Carey;1997;
Merry Christmas;Mariah Carey;1994;
Believe;Cher;1998;
Reckless;Bryan Adams;1984;
Waking Up the Neighbours;Bryan Adams;1991;
Pump;Aerosmith;1989;
Get a Grip;Aerosmith;1993;
Van Halen;Van Halen;1978;
1984;Van Halen;1984;
Blackout;Scorpions;1982;
Crazy World;Scorpions;1990;
Love at First Sting;Scorpions;1984;
Ace of Spades;Motörhead;1980;m
Overkill;Motörhead;1979;m
Bomber;Motörhead;1979;m
Blizzard of Ozz;Ozzy Osbourne;1980;m
Bark at the Moon;Ozzy Osbourne;1983;m
No More Tears;Ozzy Osbourne;1991;m
Holy Diver;Dio;1983;m
Heaven and Hell;Black Sabbath;1980;m
Master of Reality;Black Sabbath;1971;m
13;Black Sabbath;2013;m
Rust in Peace;Megadeth;1990;m
Countdown to Extinction;Megadeth;1992;m
South of Heaven;Slayer;1988;m
Vulgar Display of Power;Pantera;1992;m
Cowboys from Hell;Pantera;1990;m
Slipknot;Slipknot;1999;m
Iowa;Slipknot;2001;m
Vol. 3: (The Subliminal Verses)|The Subliminal Verses|Vol 3;Slipknot;2004;m
All Hope Is Gone;Slipknot;2008;m
Follow the Leader;Korn;1998;m
Korn;Korn;1994;m
Chocolate Starfish and the Hot Dog Flavored Water|Chocolate Starfish;Limp Bizkit;2000;m
Significant Other;Limp Bizkit;1999;m
Roots;Sepultura;1996;m
Black Metal;Venom;1982;m
De Mysteriis Dom Sathanas;Mayhem;1994;m
Heroes;Sabaton;2014;m
Carolus Rex;Sabaton;2012;m
The Last Stand;Sabaton;2016;m
Primo Victoria;Sabaton;2005;m
Prequelle;Ghost;2018;m
Meliora;Ghost;2015;m
Impera;Ghost;2022;m
Blackwater Park;Opeth;2001;m
Trash;Alice Cooper;1989;
School's Out;Alice Cooper;1972;
Killer;Alice Cooper;1971;
Billion Dollar Babies;Alice Cooper;1973;
Play;Moby;1999;
Demon Days;Gorillaz;2005;
Gorillaz;Gorillaz;2001;
Plastic Beach;Gorillaz;2010;
Elephant;The White Stripes;2003;
Is This It;The Strokes;2001;
Only by the Night;Kings of Leon;2008;
Absolution;Muse;2003;
Black Holes and Revelations;Muse;2006;
Origin of Symmetry;Muse;2001;
Sam's Town;The Killers;2006;
Life for Rent;Dido;2003;
No Angel;Dido;1999;
Come Away with Me;Norah Jones;2002;
Fever;Kylie Minogue;2001;
Songs in A Minor;Alicia Keys;2001;
Stripped;Christina Aguilera;2002;
Missundaztood|M!ssundaztood;Pink;2001;
Funhouse;Pink;2008;
Try This;Pink;2003;
The Truth About Love;Pink;2012;
Elephunk;Black Eyed Peas;2003;
Monkey Business;Black Eyed Peas;2005;
The E.N.D.;Black Eyed Peas;2009;
FutureSex/LoveSounds;Justin Timberlake;2006;
Justified;Justin Timberlake;2002;
Loose;Nelly Furtado;2006;
Whoa, Nelly!;Nelly Furtado;2000;
Back to Bedlam;James Blunt;2004;
Silver Side Up;Nickelback;2001;
All the Right Reasons;Nickelback;2005;
Songs About Jane;Maroon 5;2002;
Overexposed;Maroon 5;2012;
Night Visions;Imagine Dragons;2012;
Evolve;Imagine Dragons;2017;
Life Thru a Lens;Robbie Williams;1997;
I've Been Expecting You;Robbie Williams;1998;
Swing When You're Winning;Robbie Williams;2001;
Escapology;Robbie Williams;2002;
Sing When You're Winning;Robbie Williams;2000;
In the Lonely Hour;Sam Smith;2014;
This Is Acting;Sia;2016;
1000 Forms of Fear;Sia;2014;
So Good;Zara Larsson;2017;
Poster Girl;Zara Larsson;2021;
Different World;Alan Walker;2018;
Bangerz;Miley Cyrus;2013;
Plastic Hearts;Miley Cyrus;2020;
Endless Summer Vacation;Miley Cyrus;2023;
Prism;Katy Perry;2013;
Witness;Katy Perry;2017;
Now You're Gone – The Album|Now You're Gone;Basshunter;2008;
LOL <(^^,)>|LOL;Basshunter;2006;
Teatro d'ira: Vol. I|Teatro d'ira;Måneskin;2021;
Rush!;Måneskin;2023;
Beautiful Things|Fireworks & Rollerblades;Benson Boone;2024;
Un verano sin ti;Bad Bunny;2022;
Debí tirar más fotos;Bad Bunny;2025;
Hot Pink;Doja Cat;2019;
Planet Her;Doja Cat;2021;
Scarlet;Doja Cat;2023;
Invasion of Privacy;Cardi B;2018;
SOS;SZA;2022;
Ctrl;SZA;2017;
Montero;Lil Nas X;2021;
Melodrama;Lorde;2017;
Pure Heroine;Lorde;2013;
Riot!;Paramore;2007;
Blurryface;Twenty One Pilots;2015;
Trench;Twenty One Pilots;2018;
Currents;Tame Impala;2015;
Pearl;Janis Joplin;1971;
Cosmo's Factory;Creedence Clearwater Revival;1970;
Tommy;The Who;1969;
Who's Next;The Who;1971;
Quadrophenia;The Who;1973;
Harvest;Neil Young;1972;
Blue;Joni Mitchell;1971;
What's Going On;Marvin Gaye;1971;
Songs in the Key of Life;Stevie Wonder;1976;
Aja;Steely Dan;1977;
Breakfast in America;Supertramp;1979;
Tubular Bells;Mike Oldfield;1973;
Autobahn;Kraftwerk;1974;
The Man-Machine;Kraftwerk;1978;
Trans-Europe Express;Kraftwerk;1977;
In the Court of the Crimson King;King Crimson;1969;
Aqualung;Jethro Tull;1971;
At Folsom Prison;Johnny Cash;1968;
American IV: The Man Comes Around;Johnny Cash;2002;
Horses;Patti Smith;1975;
Parallel Lines;Blondie;1978;
The Velvet Underground & Nico;The Velvet Underground;1967;
Transformer;Lou Reed;1972;
Unplugged;Eric Clapton;1992;
Slowhand;Eric Clapton;1977;
No Jacket Required;Phil Collins;1985;
Face Value;Phil Collins;1981;
...But Seriously|But Seriously;Phil Collins;1989;
Invisible Touch;Genesis;1986;
Synchronicity;The Police;1983;
Outlandos d'Amour;The Police;1978;
Ten Summoner's Tales;Sting;1993;
So;Peter Gabriel;1986;
Watermark;Enya;1988;
A Day Without Rain;Enya;2000;
Oxygène;Jean-Michel Jarre;1976;
Eliminator;ZZ Top;1983;
Toto IV;Toto;1982;
Parade;Prince;1986;
Sign o' the Times|Sign of the Times;Prince;1987;
Control;Janet Jackson;1986;
HIStory: Past, Present and Future, Book I|HIStory;Michael Jackson;1995;k
Invincible;Michael Jackson;2001;
Ben;Michael Jackson;1972;
Astral Weeks;Van Morrison;1968;
The Freewheelin' Bob Dylan;Bob Dylan;1963;
Songs of Leonard Cohen;Leonard Cohen;1967;
Bookends;Simon & Garfunkel;1968;
Surrealistic Pillow;Jefferson Airplane;1967;
Smash;The Offspring;1994;
Americana;The Offspring;1998;
All Killer No Filler;Sum 41;2001;
Holy Wood;Marilyn Manson;2000;m
Antichrist Superstar;Marilyn Manson;1996;m
Mechanical Animals;Marilyn Manson;1998;m
Dirt;Alice in Chains;1992;
Siamese Dream;The Smashing Pumpkins;1993;
Mellon Collie and the Infinite Sadness|Mellon Collie;The Smashing Pumpkins;1995;
Automatic for the People;R.E.M.;1992;
Out of Time;R.E.M.;1991;
No Need to Argue;The Cranberries;1994;
Tragic Kingdom;No Doubt;1995;
CrazySexyCool;TLC;1994;
The Writing's on the Wall;Destiny's Child;1999;
Survivor;Destiny's Child;2001;
The Miseducation of Lauryn Hill;Lauryn Hill;1998;
The Score;Fugees;1996;
Savage Garden;Savage Garden;1997;
Get Ready!;2 Unlimited;1992;
No Limits|No Limits!;2 Unlimited;1993;
Our Happy Hardcore;Scooter;1996;
Lungs;Florence and the Machine;2009;
Sigh No More;Mumford & Sons;2009;
Babel;Mumford & Sons;2012;
Hozier;Hozier;2014;
"""
# Elokuvien soundtrackit ja kokoelmat (* = suomalainen), järjestys = tunnettuus.
ST = """
Grease
Titanic|Titanic soundtrack
Dirty Dancing
The Lion King|Leijonakuningas|Lion King
Frozen|Frozen – huurteinen seikkailu|Huurteinen seikkailu
Mamma Mia!|Mamma Mia
The Greatest Showman|Greatest Showman
The Bodyguard|Bodyguard|Henkivartija
Saturday Night Fever|Lauantai-illan huumaa
Star Wars|Tähtien sota
Bohemian Rhapsody
A Star Is Born|Star Is Born|Tähti on syntynyt
Pulp Fiction
Top Gun
La La Land
Barbie|Barbie the Album|Barbie-elokuva
Guardians of the Galaxy: Awesome Mix Vol. 1|Guardians of the Galaxy|Awesome Mix Vol. 1|Awesome Mix
Flashdance
Footloose
Purple Rain
The Lord of the Rings: The Fellowship of the Ring|Taru sormusten herrasta|Lord of the Rings|The Lord of the Rings|LOTR|Sormuksen ritarit
Harry Potter and the Philosopher's Stone|Harry Potter|Harry Potter ja viisasten kivi|Harry Potter and the Sorcerer's Stone
Rocky
8 Mile|Eight Mile|8 Miles|Kahdeksas maili
Trainspotting
Pirates of the Caribbean: The Curse of the Black Pearl|Pirates of the Caribbean|Mustan helmen kirous
The Blues Brothers|Blues Brothers
High School Musical
Shrek
KPop Demon Hunters|K-pop Demon Hunters
Wicked|Wicked: The Soundtrack
Moana|Vaiana
Aladdin
Beauty and the Beast|Kaunotar ja hirviö
The Little Mermaid|Pieni merenneito
The Jungle Book|Viidakkokirja
Tarzan
Encanto
Coco
Trolls|Peikot
Toy Story
Cars|Autot
Mulan
Pocahontas
Help!
A Hard Day's Night|Hard Day's Night
Yellow Submarine|Keltainen sukellusvene
Kill Bill Vol. 1|Kill Bill
Kill Bill Vol. 2
The Matrix|Matrix
Men in Black|Miehet mustissa
Wild Wild West
Skyfall|Skyfall soundtrack
GoldenEye|Kultainen silmä
Goldfinger|Kultasormi
Casino Royale
No Time to Die
Armageddon
Romeo + Juliet|Romeo ja Julia|Romeo and Juliet
Gladiator|Gladiaattori
Interstellar
Inception
The Dark Knight
Batman|Lepakkomies
Batman Forever
Forrest Gump
Reservoir Dogs
Natural Born Killers
Moulin Rouge!|Moulin Rouge
Space Jam
The Hunger Games|Nälkäpeli|The Hunger Games: Songs from District 12 and Beyond
Twilight|Houkutus
Fifty Shades of Grey
Black Panther
Suicide Squad
Joker
Avatar
Rocketman
Elvis
Rocky IV|Rocky 4
Ghostbusters|Haamujengi
Back to the Future|Paluu tulevaisuuteen
Jaws|Tappajahai
Jurassic Park
E.T. the Extra-Terrestrial|E.T.
Indiana Jones and the Raiders of the Lost Ark|Raiders of the Lost Ark|Indiana Jones|Kadonneen aarteen metsästäjät
Pretty Woman
Ghost
The Sound of Music|Sound of Music
Mary Poppins|Maija Poppanen
Jesus Christ Superstar
Hair
Les Misérables
Evita
Chicago
Cats
West Side Story
Fame
Tommy
The Wall|Pink Floyd The Wall
Quadrophenia
The Doors
Magical Mystery Tour
Judgment Night
Spawn
The Crow
Queen of the Damned
Lost Highway
Spider-Man|Hämähäkkimies
Spider-Man: Into the Spider-Verse
The Amazing Spider-Man
The Fast and the Furious|Fast and Furious|Hurjapäät
Furious 7
F1 The Album|F1
Transformers
Mission: Impossible
Top Gun: Maverick
Drive
Coyote Ugly
American Pie
Notting Hill
Love Actually|Rakkautta vain
Bridget Jones's Diary|Bridget Jones
Clueless
Cruel Intentions
10 Things I Hate About You
Donnie Darko
Garden State
Juno
Amélie|Le Fabuleux Destin d'Amélie Poulain
The Good, the Bad and the Ugly|Hyvät, pahat ja rumat
Once Upon a Time in the West|Huuliharppukostaja
Once Upon a Time in Hollywood
Django Unchained
Inglourious Basterds
Blade Runner
Schindler's List|Schindlerin lista
Braveheart
Dances with Wolves|Tanssii susien kanssa
The Last of the Mohicans|Viimeinen mohikaani
Rain Man
The Godfather|Kummisetä
Scarface
Beverly Hills Cop
Cocktail
Days of Thunder
Last Action Hero
End of Days
Wayne's World
Bill & Ted's Bogus Journey
Singles
Empire Records
Almost Famous
School of Rock
O Brother, Where Art Thou?
Walk the Line
Ray
Straight Outta Compton
Get Rich or Die Tryin'
Sister Act|Nunnia ja konnia
The Rocky Horror Picture Show|Rocky Horror Picture Show
Hairspray
Xanadu
Labyrinth
Burlesque
Step Up
Save the Last Dance
Sing
Happy Feet
Despicable Me 2|Itse ilkimys 2
Minions|Kätyrit
Madagascar
Ice Age
Up
Inside Out
Finding Nemo|Nemoa etsimässä
Hannah Montana: The Movie|Hannah Montana
Camp Rock
Descendants
The Bling Ring
Baby Driver
Whiplash
Spirited Away|Henkien kätkemä
Oppenheimer
Dune
Titane
Tron: Legacy|Tron
Flash Gordon
Highlander
Rock Star
Eurovision Song Contest: The Story of Fire Saga|Fire Saga|Eurovision
"""
KOKOELMAT = """
Greatest Hits|Queen Greatest Hits
Gold|ABBA Gold|Gold: Greatest Hits
1|The Beatles 1|One|Beatles 1
*Vain elämää
*Repullinen hittejä|Repullinen
Legend
Now That's What I Call Music!|Now|Now That's What I Call Music
Absolute Music
Bravo Hits
*Finnhits
The Immaculate Collection|Immaculate Collection
Number Ones
Greatest Hits II|Greatest Hits 2
Curtain Call: The Hits|Curtain Call
1962–1966|Red Album|Punainen albumi
1967–1970|Blue Album|Sininen albumi
*20 suosikkia
*Tähtisarja: 30 suosikkia|Tähtisarja|30 suosikkia
*Täydet 100
*Kaikkien aikojen parhaat
Hot Rocks 1964–1971|Hot Rocks
Forty Licks
The Best of 1980–1990|Best of 1980-1990
*Valot sammuu
*Timantit on ikuisia
The Essential Michael Jackson|The Essential
ELV1S: 30 No. 1 Hits|Elvis 30
HIStory: Past, Present and Future, Book I|HIStory
And Love Said No – The Greatest Hits 1997–2004|And Love Said No
Celebration
The Platinum Collection|Platinum Collection
Best of Bowie
*Suuret suomalaiset
*40 unohtumatonta laulua
*Suomiklassikot
*Sinä päivänä kun synnyin
*Me tehtiin tää
The Singles Collection
Their Greatest Hits (1971–1975)|Their Greatest Hits
Singles
Changesonebowie
The Very Best Of
"""
EI_METALLIA = {'daft punk', 'fleetwood mac', 'beatles', 'bob marley', 'lady gaga', 'coldplay', 'ed sheeran', 'adele', 'the beatles', 'bob dylan', 'billie eilish', 'katy perry', 'eminem', 'elton john', 'miles davis', 'madonna', 'taylor swift', 'abba', 'britney spears', 'michael jackson', 'rihanna', 'red hot chili peppers', 'beyonce'}
# Yhden artistin albumilistat: järjestys ja aliakset
OMAT_LISTAT = {'alb-queen': {'suosio': {'A Night at the Opera': 500.0, 'A Kind of Magic': 350.0, 'Innuendo': 300.0, 'News of the World': 275.0, 'Queen': 260.0, 'The Miracle': 250.0, 'Made in Heaven': 242.9, 'Jazz': 237.5, 'The Game': 233.3, 'The Works': 230.0, 'Queen II': 227.3, 'A Day at the Races': 225.0, 'Sheer Heart Attack': 223.1, 'Hot Space': 221.4, 'Flash Gordon': 220.0, 'The Cosmos Rocks': 218.8}}, 'alb-the-beatles': {'suosio': {'Abbey Road': 500.0, 'Sgt. Pepper’s Lonely Hearts Club Band': 350.0, 'Let It Be': 300.0, 'The Beatles': 275.0, 'Yellow Submarine (Remastered 2009)': 260.0, 'Help!': 250.0, 'Revolver': 242.9, 'A Hard Day’s Night': 237.5, 'Rubber Soul': 233.3, 'Please Please Me': 230.0, 'Magical Mystery Tour': 227.3, 'With The Beatles': 225.0, 'Beatles for Sale': 223.1}}, 'alb-madonna': {'suosio': {'Like a Virgin': 500.0, 'Like a Prayer': 350.0, 'True Blue': 300.0, 'Ray of Light': 275.0, 'Music': 260.0, 'Madonna': 250.0, 'Confessions on a Dance Floor': 242.9, 'Hard Candy': 237.5, 'Erotica': 233.3, 'American Life': 230.0, 'Bedtime Stories': 227.3, 'MDNA': 225.0, 'Rebel Heart': 223.1, 'Madame X': 221.4, 'CONFESSIONS II': 220.0, 'I’m Breathless': 218.8}}, 'alb-nightwish': {'suosio': {'Once': 500.0, 'Oceanborn': 350.0, 'Wishmaster': 300.0, 'Imaginaerum': 275.0, 'Century Child': 260.0, 'Dark Passion Play': 250.0, 'Endless Forms Most Beautiful': 242.9, 'Angels Fall First': 237.5, 'Human. :||: Nature.': 233.3, 'Yesterwynde': 230.0, 'Imaginaerum: The Score': 227.3}}, 'alb-metallica': {'suosio': {'Metallica': 500.0, 'Master of Puppets': 350.0, 'Ride the Lightning': 300.0, 'Kill ’Em All': 275.0, '…And Justice for All': 260.0, 'St. Anger': 250.0, 'Load': 242.9, 'Reload': 237.5, 'Death Magnetic': 233.3, '72 Seasons': 230.0, 'Hardwired… to Self‐Destruct': 227.3, 'Lulu': 225.0}, 'alias': {'St. Anger': ['saint anger']}}, 'alb-him': {'suosio': {'Razorblade Romance': 500.0, 'Love Metal': 350.0, 'Dark Light': 300.0, 'Greatest Lovesongs Vol. 666': 275.0, 'Venus Doom': 260.0, 'Deep Shadows and Brilliant Highlights': 250.0, 'Tears on Tape': 242.9, 'Screamworks: Love in Theory and Practice, Chapters 1–13': 237.5}, 'alias': {'Greatest Lovesongs Vol. 666': ['666']}}, 'alb-cheek': {'suosio': {'Alpha Omega': 500.0, 'Kuka muu muka': 350.0, 'Sokka irti': 300.0, 'Jare Henrik Tiihonen': 275.0, 'Jare Henrik Tiihonen 2': 260.0, 'Kasvukipuja': 250.0, 'Käännän sivuu': 242.9, 'Avaimet mun kulmille': 237.5, 'Kuka sä oot': 233.3}, 'alias': {'Jare Henrik Tiihonen': ['jht']}}, 'alb-apulanta': {'suosio': {'Heinola 10': 500.0, 'Aivan kuin kaikki muutkin': 350.0, 'Kolme': 300.0, 'Hiekka': 275.0, 'Kiila': 260.0, 'Ehjä': 250.0, 'Plastik': 242.9, 'Kunnes siitä tuli totta': 237.5}, 'alias': {'Kolme': ['3']}}, 'albumit-eppu-normaali': {'alias': {'Maximum Jee&Jee': ['maximum jee jee'], 'Reppu 2': ['toinen repullinen']}}}


# ---------------- Koonti ----------------

# Tarkistettu käsin: lähteestä puuttuu alkuperäinen vuosi tai siinä on uusintajulkaisun vuosi.
VUODET = {("the beatles", "the beatles"): 1968, ("legend", "bob marley"): 1984, ("divide", "ed sheeran"): 2017,
          ("equals", "ed sheeran"): 2021, ("multiply", "ed sheeran"): 2014, ("plus", "ed sheeran"): 2011,
          ("subtract", "ed sheeran"): 2023, ("autumn variations", "ed sheeran"): 2023,
          ("band on the run", "paul mccartney"): 1973, ("the man machine", "kraftwerk"): 1978,
          ("enema of the state", "blink 182"): 1999, ("cowboys from hell", "pantera"): 1990,
          ("me tehtiin taa", "robin packalen"): 2017, ("sitkea sydan", "juha tapio"): 2014,
          ("maustetytot x agents", "maustetytot"): 2022, ("tuhannen riemua", "lauri tahka ja elonkerjuu"): 2007,
          ("kaunis rietas onnellinen", "kaija koo"): 2011, ("vain elamaa", ""): 2012, ("greatest hits", "queen"): 1981}

SIISTI = re.compile(r"\s*[\(\[][^\)\]]*(remaster|deluxe|edition|version|expanded|anniversary|bonus|mono|stereo|painos|juhla|"
                    r"reissue|special|collector|explicit|tour|international)[^\)\]]*[\)\]]|\s+-\s+(single|ep|remaster.*|deluxe.*|"
                    r".*(painos|edition))$", re.I)
EI_ALBUMI = re.compile(r"\b(ep|single|remix(es)?|karaoke|commentary|instrumentals?|interviews?|sped up|live (at|in|from)|mixed by|"
                       r"soundtrack|unplugged|sessions?)\b|\(live|vain elämää|top 10", re.I)
LUKU = re.compile(r"\d|\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|"
                  r"eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|million|billion|zero|"
                  r"first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|"
                  r"nolla|yksi|kaksi|kolme|nelja|viisi|kuusi|seitseman|kahdeksan|yhdeksan|kymmenen|sata|tuhat|miljoona|"
                  r"yhden|kahden|kolmen|neljan|viiden|kuuden|sadan|tuhannen|miljoonan|miljoonaa|tuhatta|sataa|"
                  r"kahdesta|kolmesta|kolmea|kahta|viitta|kuutta|neljaa|ensimmainen|toinen|kolmas|neljas|viides|kuudes|seitsemas|"
                  r"kahdeksas|yhdeksas|kymmenes|kolmetoista|kaksitoista|kaksikymmenta|kolmekymmenta|viisikymmenta|"
                  r"uno|dos|tres|cuatro|cinco|quattro|drei|zwei|vier|funf|sieben|acht|neun|zehn|hundert|tausend|deux|trois|quatre|cinq|"
                  r"tva|fyra|fem|sju|tio|ii|iii|iv|vi|vii|viii|ix|xi|xii|xiii|xv|xx|xxv)\b")
VARIT = re.compile(r"\b((black|white|yellow|purple|green)\w*|red|blue(?!s)\w*|pink|grey|gray|orange|brown|violet|scarlet|crimson|"
                   r"gold|golden|silver|turquoise|indigo|magenta|lilac|beige|ivory|noir|rouge|blanc|bleu|vert|rojo|negro|azul|verde|"
                   r"nero|bianco|rosso|schwarz|weiss|svart|svarta|vit|vita|rod|roda|bla|gron|grona|gul)\b", re.I)
VARIT_FI = re.compile(r"\b(must(a|at|an|aa|ia|ien|issa|assa|alla)|mustavalko\w*|valko\w*|valkoi\w*|puna(inen|is\w*)?|punaise\w*|punai\w*|sini(nen|sen|sia|set|sta)|"
                      r"sinivalko\w*|sinisilm\w*|vihre\w*|keltai\w*|kelta|harmaa\w*|ruskea\w*|oranssi\w*|pinkki\w*|violet\w*|turkoosi\w*|"
                      r"purppura\w*|vaaleanpuna\w*|kulta|kultai\w*|kultaa|hopea|hopeinen|hopeaa|hopeiset|liila)\b")


def n0(x):
    return re.sub(r"^the ", "", nrm(re.sub(r"\s*[\(\[].*?[\)\]]", "", x)) or nrm(x))


def lue(s):
    for r in s.strip().split("\n"):
        *nimi, artisti, vuosi, merkit = r.split(";")
        yield ";".join(nimi).split("|"), artisti, int(vuosi or 0), merkit


def luettelo():
    """(nimi n0, artisti n0) -> {n, vuodet lähteittäin, tyypit, fanit, sija, fi}"""
    import pickle, deezer
    albumit, esittajat, _ = pickle.load(open(HAK / "valimuisti" / "levyt-wd.pkl", "rb"))
    art = {n0(n.replace("*", "")): (n, fi, s) for n, fi, s in reversed(artistit())}
    L = {}

    def uusi(nimi, a, lahde, vuosi, tyypit=(), fanit=0):
        while SIISTI.sub("", nimi).strip() not in (nimi, ""):
            nimi = SIISTI.sub("", nimi).strip()
        nimi = nimi.replace("\u2019", "'").replace("\u2010", "-")
        if not n0(nimi) or len(nimi) > 90:
            return
        r = L.setdefault((n0(nimi), a), {"n": nimi, "v": {}, "t": set(), "f": 0, "fi": art[a][1], "sija": art[a][2], "l": set()})
        r["l"].add(lahde)
        if vuosi:
            r["v"][lahde] = min(vuosi, r["v"].get(lahde, 9999))
        r["t"] |= set(tyypit)
        r["f"] = max(r["f"], fanit)

    for x in albumit.values():
        # Samannimiset (Danny, Stone, Alma): esittäjän maan on täsmättävä.
        ar = {n0(n) for p in x.get("p", ()) if p in esittajat for n in esittajat[p]["nimet"]
              if n0(n) in art and art[n0(n)][1] == ("Q33" in esittajat[p]["m"])}
        nimi = x.get("nfi") or x.get("nmul") or x.get("nen")
        for a in ar if nimi else ():
            uusi(nimi, a, "W", x.get("v"), x["tyyppi"] - {""})
    for n, fi, sija, g in mb_levyt(True):
        ty = g.get("secondary-types", [])
        if set(ty) & {"Interview", "Audiobook", "Spokenword", "DJ-mix", "Demo", "Audio drama"}:
            continue
        v = g.get("first-release-date", "")[:4]
        uusi(g["title"], n0(n.replace("*", "")), "M", int(v) if v else None,
             [{"Live": "live", "Compilation": "kokoelma", "Soundtrack": "soundtrack"}[t] for t in ty
              if t in ("Live", "Compilation", "Soundtrack")])
    varmat = collections.defaultdict(set)
    for t, a in L:
        varmat[a].add(t)
    for a, (_, levyt) in deezer_kaikki(True).items():
        a = n0(a)
        if a not in art:
            continue
        fi = art[a][1]
        kaikki = [x for x in levyt if x["record_type"] == "album"]
        yhteisia = sum(n0(SIISTI.sub("", x["title"])) in varmat[a] for x in kaikki)
        # Samanniminen ulkomainen artisti Deezerissä: yhteisiä levyjä ei juuri ole.
        luotettava = fi and (yhteisia >= max(1, len(kaikki) * 0.3) or not varmat[a] and art[a][2] < 150 and a in OMAT_DZ)
        for x in kaikki:
            t, v = n0(SIISTI.sub("", x["title"])), int(x["release_date"][:4])
            tuttu = t in varmat[a]
            if not tuttu and (EI_ALBUMI.search(x["title"]) or not luotettava and (fi or x.get("fans", 0) < 5000)):
                continue
            vanha = any(min(L[k, a]["v"].values(), default=9999) < 2003 for k in varmat[a])
            uusi(x["title"], a, "D", v if v >= 2015 and not tuttu and not vanha else None, (), x.get("fans", 0))
    return L


# Suomalaisia uusia artisteja, joilla ei ole Wikidatassa levyjä mutta joiden Deezer-sivu on tarkistettu omaksi.
OMAT_DZ = {"averagekidluke", "cledos", "turisti", "sexmane", "ibe", "lauri haav", "portion boys", "korelon", "ege zulu", "behm", "kuumaa",
           "mirella", "vesala", "gettomasa", "shrty", "pehmoaino", "bizi", "melo", "kube"}


def tee():
    lista = pelin_lista("levyt-albumit")
    nimella = {nrm(r["n"]): r for r in lista}
    aliaksella = {}
    for r in lista:
        for a in r["al"]:
            aliaksella.setdefault(a, r)
    L = luettelo()
    nimet = collections.defaultdict(list)
    for (t, a), r in L.items():
        nimet[t].append((a, r))
    lisaa, alias, suosio, pois, tagi_pois = {}, collections.defaultdict(set), {}, set(), collections.defaultdict(set)
    kas = set()

    def lisays(nimi, tagit, al=(), s=None):
        """Tagit ja aliakset riville; uusi rivi, jos nimeä ei ole."""
        k = nrm(nimi)
        if not k:
            return None
        vanha = nimella.get(k)
        x = lisaa.get(k) or {"n": vanha["n"] if vanha else nimi, "a": set(), "t": set()}
        x["t"] |= set(tagit) - (vanha["t"] if vanha else set())
        omat = (vanha["al"] if vanha else set())
        x["a"] |= {a for a in al if nrm(a) and nrm(a) not in omat and nrm(a) != k}
        if not vanha and s and s > x.get("s", 0):
            x["s"] = round(s, 2)
        if not vanha or x["a"] or x["t"]:
            lisaa[k] = x
        return k

    def vuositagit(v, fi):
        if not v or not 1950 <= v <= 2029:
            return set()
        d = v // 10 * 10
        return {f"v-{d}"} | ({f"suomi-{d}"} if fi else set())

    def vuosi(r, t, a):
        k = VUODET.get((t, a)) or VUODET.get((nrm(r["n"]), a))
        return k or min((y for l, y in r["v"].items() if l in "MW"), default=0) or r["v"].get("D")

    # Käsin tehty kärki
    karki = []
    for i, x in enumerate(lue(KARKI_FI)):
        karki.append(((i + 1) * 1.15, True, x))
    for i, x in enumerate(lue(KARKI_U)):
        karki.append((i + 1, False, x))
    karki.sort(key=lambda x: x[0])
    puuttuu, sija = [], 0
    for _, fi, (nm, artisti, v0, merkit) in karki:
        a = n0(artisti)
        r = next((x for n in nm for b, x in nimet.get(n0(n), ()) if a and (b == a or b.startswith(a) or a.startswith(b))), None)
        v = VUODET.get((nrm(nm[0]), a)) or VUODET.get((n0(nm[0]), a)) or (vuosi(r, n0(nm[0]), a) if r else 0)
        vanha = nimella.get(nrm(nm[0]))
        if not vanha:
            e = next((aliaksella[nrm(n)] for n in nm if nrm(n) in aliaksella), None)
            if e and (n0(e["n"]).startswith(n0(nm[0])) or n0(nm[0]).startswith(n0(e["n"]))):
                vanha = e
        if not r and not vanha:
            if not v and not v0:
                puuttuu.append(nm[0])
                continue
        if not v and not vanha:
            v = v0
        if v and v0 and v // 10 != v0 // 10:
            print("vuosi", nm[0], artisti, v0, "->", v)
        t = {"suomi" if fi else "ulko"} | vuositagit(v, fi)
        for m, tagi in (("m", "metalli"), ("k", "kokoelma"), ("s", "soundtrack")):
            if m in merkit:
                t.add(tagi)
        if fi and "m" in merkit:
            t.add("suomimetalli")
        k = lisays(vanha["n"] if vanha else nm[0], t, nm[1:] + ([nm[0]] if vanha else []))
        if k in kas:
            continue
        kas.add(k)
        sija += 1
        suosio[k] = round(22 + 3000 / (sija + 1), 2)
        if not vanha:
            lisaa[k]["s"] = suosio[k]
        elif not fi and "m" not in merkit and "metalli" in vanha["t"] and a in EI_METALLIA:
            tagi_pois[k].add("metalli")
        if vanha and v:
            # Vuosikymmen, jota mikään lähde ei tue (väärä julkaisuvuosi).
            tuetut = {y // 10 * 10 for b, x in nimet.get(n0(nm[0]), ()) for y in x["v"].values()} | {v // 10 * 10}
            for tg in vanha["t"]:
                if re.fullmatch(r"(v|suomi)-\d{4}", tg) and int(tg[-4:]) not in tuetut and sija < 700:
                    tagi_pois[k].add(tg)
    print("kärjestä puuttuu:", puuttuu, "rivejä", sija)

    # Muut tunnettujen artistien levyt
    metallia = collections.defaultdict(list)
    for (t, a), r in L.items():
        o = nimella.get(nrm(r["n"]))
        if o:
            metallia[a].append("metalli" in o["t"])
    omat = collections.defaultdict(list)
    for (t, a), r in L.items():
        omat[a].append(r)
    for a, rs in omat.items():
        rs.sort(key=lambda r: (bool(r["t"] & {"live", "kokoelma"}), -r["f"], -len(r["l"])))
        for j, r in enumerate(rs):
            t, fi = n0(r["n"]), r["fi"]
            tg = {"suomi" if fi else "ulko"} | vuositagit(vuosi(r, t, a), fi) | r["t"]
            if len(metallia[a]) >= 2 and a != "apulanta" and sum(metallia[a]) * 5 >= len(metallia[a]) * 4 and "metalli" not in tg:
                tg |= {"metalli"} | ({"suomimetalli"} if fi else set())
            g = 1 / (1 + 0.12 * j) * (0.5 if r["t"] & {"live", "kokoelma"} else 1)
            s = 2 + (14 if fi else 8) / (1 + r["sija"] / 90) * g
            if nrm(r["n"]) not in nimella and ("live" in r["t"] or EI_ALBUMI.search(r["n"]) or " / " in r["n"]
                                               or re.search(r"\d{4}-\d\d|(19|20)\d\d: |, [A-Z]{2}\b", r["n"])):
                continue
            k = lisays(r["n"], tg, (), s)
            if not k or k in suosio and k in kas:
                continue
            vanha = nimella.get(k)
            if vanha and fi and "ulko" not in vanha["t"]:
                suosio[k] = max(s, suosio.get(k, 0))
    # Tuntemattomien suomalaisten levyt eivät saa olla tuttujen edellä.
    for r in lista:
        k = nrm(r["n"])
        if "suomi" in r["t"] and k not in suosio and k not in kas:
            if r["s"] > 4:
                suosio[k] = r["s"] * 0.35
    # Maa puuttuu (elokuvien soundtrackit, kokoelmat)
    for r in lista:
        if not r["t"] & {"suomi", "ulko"} and not (nrm(r["n"]) in lisaa and lisaa[nrm(r["n"])]["t"] & {"suomi", "ulko"}):
            fi = bool(re.search(r"[äö]", r["n"].lower())) or bool(re.search(r"\b(suom\w*|hitit|parhaat|kaikkien|laulu\w*|joulu\w*|elokuva\w*)\b", nrm(r["n"])))
            v = [x for x in r["t"] if x.startswith("v-")]
            lisays(r["n"], {"suomi", *("suomi" + x[1:] for x in v)} if fi else {"ulko"})

    # Soundtrackit ja kokoelmat: omat listat ja sama levy myös yleisessä listassa
    tulos = {}
    for lid, kaerki, tagi in (("levyt-soundtrack", ST, "soundtrack"), ("levyt-kokoelma", KOKOELMAT, "kokoelma")):
        ol = pelin_lista(lid)
        on, oa = {nrm(r["n"]): r for r in ol}, {}
        for r in ol:
            for a in r["al"]:
                oa.setdefault(a, r)
        li, su = {}, {}
        for i, rivi in enumerate(kaerki.strip().split("\n")):
            fi = rivi.startswith("*")
            nimi, *al = rivi.lstrip("*").split("|")
            vanha = on.get(nrm(nimi))
            if not vanha:
                e = oa.get(nrm(nimi))
                if e and n0(e["n"]).startswith(n0(nimi)):
                    vanha = e
            p = round(25 + 3000 / (i + 2), 2)
            x = {"n": vanha["n"] if vanha else nimi, "t": [tagi]}
            uud = [a for a in al + [nimi] if nrm(a) and nrm(a) != nrm(x["n"]) and not (vanha and nrm(a) in vanha["al"])]
            if uud:
                x["a"] = uud
            if vanha:
                su[vanha["n"]] = p
            else:
                x["s"] = p
            if uud or not vanha:
                li[nrm(x["n"])] = x
            lisays(nimi, {tagi, "suomi" if fi else "ulko"}, al, 9 if i < 60 else 5)
        for k in set(nimella) | set(lisaa):
            t = (nimella[k]["t"] if k in nimella else set()) | (lisaa[k]["t"] if k in lisaa else set())
            if tagi in t and k not in on and k not in li:
                n = nimella[k]["n"] if k in nimella else lisaa[k]["n"]
                s = suosio.get(k) or (lisaa[k].get("s") if k in lisaa else None) or nimella.get(k, {}).get("s", 2)
                li[k] = {"n": n, "s": round(min(s, 24), 2), "t": [tagi]}
        tulos[lid] = (list(li.values()), su)

    # Nimestä luettavat tagit kaikille riveille
    for k in set(nimella) | set(lisaa):
        r = nimella.get(k)
        n = r["n"] if r else lisaa[k]["n"]
        ta = (r["t"] if r else set()) | (lisaa[k]["t"] if k in lisaa else set())
        pelkka = re.sub(r"\s*[\(\[].*?[\)\]]\s*", " ", n).strip() or n
        m, t = nrm(pelkka), set()
        if len(m.split()) == 1 and len(pelkka.split()) == 1:
            t.add("yksisana")
        if LUKU.search(m) or re.search(r"\s(I|V|X)$", pelkka) or pelkka in ("V", "X", "XV"):
            t.add("numero")
        if VARIT.search(m) or "suomi" in ta and VARIT_FI.search(m):
            t.add("vari")
        if t - ta:
            lisays(n, t)
    lisays("The Beatles", {"vari"})
    lisays("Metallica", {"vari"})

    def ulos(x):
        o = {"n": x["n"]}
        if x.get("s"):
            o["s"] = x["s"]
        if x.get("a"):
            o["a"] = sorted(x["a"])
        o["t"] = sorted(x["t"])
        return o

    nyt = {k: r["s"] for k, r in nimella.items()}
    d = {"lisaa": {"levyt-albumit": [ulos(x) for _, x in sorted(lisaa.items()) if x["t"] or x["a"]]},
         "alias": {}, "suosio": {"levyt-albumit": {nimella[k]["n"]: round(s, 2) for k, s in sorted(suosio.items(), key=lambda x: -x[1])
                                                   if k in nyt and (k in kas or abs(s - nyt[k]) > 0.15 * nyt[k])}},
         "tagi_pois": {"levyt-albumit": {nimella[k]["n"]: sorted(t) for k, t in tagi_pois.items() if t}}}
    for lid, (li, su) in tulos.items():
        d["lisaa"][lid], d["suosio"][lid] = li, su
    for lid, osa in OMAT_LISTAT.items():
        for avain, arvo in osa.items():
            d.setdefault(avain, {})[lid] = arvo
    json.dump(d, open(HAK / "data" / "korjaukset" / "r4-albumit.json", "w"), ensure_ascii=False, separators=(",", ":"))
    uusia = sum(nrm(x["n"]) not in nimella for x in d["lisaa"]["levyt-albumit"])
    print("uusia", uusia, "täydennyksiä", len(d["lisaa"]["levyt-albumit"]) - uusia, "suosioita", len(d["suosio"]["levyt-albumit"]),
          "tagi pois", len(d["tagi_pois"]["levyt-albumit"]), {l: (len(x[0]), len(x[1])) for l, x in tulos.items()})


if __name__ == "__main__":
    {"mb": mb_levyt, "deezer": deezer_kaikki, "tee": tee}[sys.argv[1]]()
