"""Comeback-kysymykset ja lopettaneiden yhtyeiden korjaus (käyttäjän pyyntö 25.12.2026).

Kirjoittaa data/kerays/yk-comeback.json (lista comeback-artistit, kaksi kysymystä) ja
data/korjaukset/yk-comeback.json (tagi "lopettanut" pois tai lisää).

Säännöt:
- comeback kelpaa miltä vuodelta tahansa, vaikka yhtye olisi sen jälkeen lopettanut uudestaan
- pitkältä, selvältä tauolta palaaminen kelpaa, samoin yksittäinen paluukonsertti
- "lopettanut"-kysymys on nyt "ei ole enää toiminnassa" (käyttäjän idea): comeback ei ratkaise,
  vaan se, onko yhtye nyt toiminnassa. Tagi "lopettanut" lähtee vain niiltä palanneilta, joilla on
  keikkoja tai uutta musiikkia 2026 tai sovittuna 2027. Jos comeback näyttää jääneen siihen
  (PMMP 2024, Ultra Bra 2025, Tiktak 2018-2019), yhtye kelpaa.
Kotimaiset paluut: MTV Uutiset, Ylen Elävä arkisto ("He tekivät comebackin"), Gramex, Kaleva,
festivaalien sivut 25.12.2026. Ulkomaiset: Songfactsin reunions-kalenteri, Ultimate Classic Rock,
Loudwire ja yleisesti tunnetut paluut. Järjestys = kuinka moni suomalainen keksisi vastauksen.
Aja: python3 kerays/yk-comeback.py, sitten tee_peli.py.
"""
import json, re, sys
from pathlib import Path

HAK = Path(__file__).resolve().parent.parent
PELI = HAK.parent.parent / "palvelin" / "harvinainen"

FI = """PMMP; Dingo; Ultra Bra; Nylon Beat; Eppu Normaali; Haloo Helsinki!; Antti Tuisku; Jenni Vartiainen; Tiktak; Hanoi Rocks;
Zen Café; Bomfunk MC's; Raptori; Don Huonot; Robin Packalen; Kolmas Nainen; Neljä Ruusua; Hassisen Kone; Fintelligens; Tehosekoitin;
Aikakone; Hector; Hurriganes; Sielun Veljet; Miljoonasade; Blind Channel; Negative; Kwan; Sanni; Teräsbetoni;
Maija Vilkkumaa; Movetron; Pelle Miljoona Oy; XL5; Gettomasa; Timo Rautiainen & Trio Niskalaukaus; Kapasiteettiyksikkö; Anna Abreu; Suurlähettiläät; Kaseva;
Valvomo; Petri Nygård; Anna Eriksson; Jonna Tervomaa; Technicolour; Kingston Wall; Sleepy Sleepers; Lemonator; Ruoska; 22-Pistepirkko;
Wigwam; Stone; Diandra; Charon; Norther; Maj Karma; Suburban Tribe; Wilma; Tarot; Kirsi Ranto;
Tasavallan Presidentti; Elonkorjuu; Private Line; Damn Seagulls; Amoral; The Scenes; Reflexion; Verjnuarmu"""
ULK = """ABBA; Oasis; Spice Girls; Take That; Backstreet Boys; Guns N' Roses; Black Sabbath; Led Zeppelin; Pink Floyd; Eagles;
The Police; Elvis Presley; Tina Turner; Britney Spears; Eminem; Blink-182; Linkin Park; Aerosmith; Roxette; Kiss;
Céline Dion; Cher; BTS; Jonas Brothers; Ozzy Osbourne; Fleetwood Mac; Simon & Garfunkel; Rage Against the Machine; Genesis; Pussycat Dolls;
Sex Pistols; Deep Purple; Aqua; Modern Talking; My Chemical Romance; Destiny's Child; Phil Collins; Westlife; Blur; Adele;
Robbie Williams; Frank Sinatra; David Bowie; Johnny Cash; The Cranberries; a-ha; Fugees; Limp Bizkit; Kent; Bon Jovi;
Rush; Slayer; Pantera; System of a Down; Boyzone; Smashing Pumpkins; New Kids on the Block; Swedish House Mafia; Shania Twain; Whitney Houston;
Justin Timberlake; Justin Bieber; Avril Lavigne; Mariah Carey; Kylie Minogue; Rihanna; Jay-Z; Fall Out Boy; Creed; No Doubt;
The Beach Boys; Van Halen; Mötley Crüe; Lynyrd Skynyrd; The Who; Blondie; Europe; Duran Duran; Tears for Fears; Electric Light Orchestra;
Eurythmics; Culture Club; Spandau Ballet; Cream; The Everly Brothers; The Monkees; The Jackson 5; The Velvet Underground; Soundgarden; Stone Temple Pilots;
Alice in Chains; Faith No More; Jane's Addiction; Pixies; The Stooges; The Stone Roses; Pulp; Suede; The Verve; The Libertines;
Gyllene Tider; Vengaboys; 2 Unlimited; Eiffel 65; t.A.T.u.; Army of Lovers; Alcazar; A-Teens; O-Zone; Tokio Hotel;
Five; Blue; S Club 7; Steps; Atomic Kitten; All Saints; East 17; Girls Aloud; Sugababes; Busted;
'N Sync; Fifth Harmony; RBD; Blackpink; 2NE1; Bigbang; Kara; The Kelly Family; JLS; McFly;
Kate Bush; Céline Dion; Meat Loaf; Cat Stevens; Barbra Streisand; Garth Brooks; Santana; Roy Orbison; John Lennon; Joni Mitchell;
Billy Joel; Paul Simon; Janet Jackson; Kesha; Demi Lovato; Nicki Minaj; Lily Allen; Craig David; Sade; Sinéad O'Connor;
Toni Braxton; Agnetha Fältskog; D'Angelo; Dido; Marilyn Manson; Tom Jones; Nine Inch Nails; OutKast; The Darkness; Keane;
Good Charlotte; Disturbed; Staind; Yellowcard; Sublime; Phish; Ween; Pavement; Slowdive; My Bloody Valentine;
Ride; Refused; At the Drive-In; At the Gates; The Hellacopters; Accept; Extreme; Mr. Big; Twisted Sister; Ratt;
Emperor; Mercyful Fate; Celtic Frost; X Japan; Black Flag; Misfits; Bauhaus; L7; Mr. Bungle; Hole;
Bananarama; Bangles; The Go-Go's; Devo; The Cars; Steely Dan; The Doobie Brothers; Heart; Crosby, Stills, Nash & Young; The Byrds;
Buffalo Springfield; Jefferson Airplane; Traffic; Emerson, Lake & Palmer; King Crimson; Asia; Supertramp; Roxy Music; Squeeze; Ultravox;
Orchestral Manoeuvres in the Dark; Soft Cell; Yazoo; Siouxsie and the Banshees; Madness; The Specials; Buzzcocks; Happy Mondays; The Zombies; Bay City Rollers;
Small Faces; New York Dolls; Kajagoogoo; Triumph; The Guess Who; Grand Funk Railroad; Stray Cats; Mudvayne; The Black Crowes; Supergrass;
A Tribe Called Quest; Clipse; Three 6 Mafia; Peter, Paul and Mary; Al Bano & Romina Power; LCD Soundsystem; Gossip; Delain; The Ark; Toy-Box;
Kaizers Orchestra; T-ara; Bachman-Turner Overdrive; The Righteous Brothers; Entombed; The Animals; Gang of Four; E Street Band; Dead Kennedys; Bikini Kill;
Sham 69; Soft Machine; Dead Can Dance; Neutral Milk Hotel; Le Tigre; Babes in Toyland; The Academy Is…; Something Corporate; Agalloch; Da Weasel;
4 Non Blondes; Héroes del Silencio; Kino; Leningrad; Powderfinger; The Sugarcubes; Bush; The Osmonds; Jeff Lynne's ELO; Spinal Tap"""
ALIAS = {"Robin Packalen": ["Robin"], "Hanoi Rocks": ["Hanoi"], "'N Sync": ["NSYNC", "N Sync"], "Pussycat Dolls": ["The Pussycat Dolls"],
         "Smashing Pumpkins": ["The Smashing Pumpkins"], "Bangles": ["The Bangles"], "Bigbang": ["Big Bang"], "Five": ["5ive"], "Kent": ["Kent-yhtye"],
         "Electric Light Orchestra": ["ELO"], "Orchestral Manoeuvres in the Dark": ["OMD"], "Crosby, Stills, Nash & Young": ["CSNY", "Crosby Stills & Nash"],
         "Cat Stevens": ["Yusuf Islam", "Yusuf"], "The Stooges": ["Iggy Pop and the Stooges", "Iggy and the Stooges", "Iggy Pop"], "Boyzone": ["Boyzone-yhtye"],
         "The Jackson 5": ["The Jacksons", "Jacksons", "Jackson Five"], "Pelle Miljoona Oy": ["Pelle Miljoona"], "Hurriganes": ["Hurrikaanit"],
         "Timo Rautiainen & Trio Niskalaukaus": ["Trio Niskalaukaus", "Timo Rautiainen"], "Bomfunk MC's": ["Bomfunk"], "S Club 7": ["S Club"],
         "Haloo Helsinki!": ["Haloo Helsinki", "Haloo"], "Al Bano & Romina Power": ["Al Bano ja Romina Power", "Al Bano"], "Kapasiteettiyksikkö": ["Kapasiteetti"],
         "E Street Band": ["Bruce Springsteen and the E Street Band", "Bruce Springsteen & E Street Band"], "Rage Against the Machine": ["RATM"]}
POIS_COMEBACKISTA = {"Jeff Lynne's ELO", "Spinal Tap"}    # sama kuin ELO / keksitty yhtye

# Palanneet, jotka ovat yhä toiminnassa.
EI_LOPETTANUT_SUOMI = """Nylon Beat; Zen Café; Tehosekoitin; Ruoska; Timo Rautiainen & Trio Niskalaukaus; Kaseva;
Suurlähettiläät; XL5; Technicolour; Pelle Miljoona Oy; Norther;
Tasavallan Presidentti; Valvomo; CatCat"""    # CatCat ei ole lopettanut lainkaan (keikkoja 2026)
EI_LOPETTANUT_ULK = """The Fugees; Gyllene Tider; Boyzone; L7; Pavement; Clipse; Mr. Bungle; Phish; Sublime; Leningrad;
Three 6 Mafia; The Academy Is…; Something Corporate; 4 Non Blondes; Agalloch; Da Weasel; The Guess Who"""
# Viimeiset keikat: Eput 2026, 22-Pistepirkko 17.8.2024, Ultra Bra elokuu 2025, Raptori kesä 2025,
# Fintelligens kesäkuu 2025 (kertakeikka). Kwanin keikkoja ei löytynyt vuoden 2024 jälkeen.
LOPETTANUT_SUOMI = ["Eppu Normaali", "22-Pistepirkko", "Ultra Bra", "Raptori", "Fintelligens", "Kwan"]


def jaa(s):
    return [x.strip() for x in s.replace("\n", " ").split(";") if x.strip()]


def nrm(s):
    return re.sub(r"[^a-z0-9åäö]", "", s.lower().replace("’", "'").replace("é", "e").replace("ü", "u").replace("&", "ja"))


def rivit(lista):
    f = PELI / f"{lista}.json"
    for p in [f] if f.exists() else [p for p in sorted((PELI / lista).glob("*.json")) if p.stem != "tutut"]:
        yield from json.loads(p.read_text())


def main():
    # Pelin nykyiset puhekieliset asut samoille artisteille.
    asut, nimet = {}, {}
    for l in ("yhtye-kaikki", "yhtye-suomi", "suomalaiset", "ulkomaiset"):
        nimet[l] = set()
        for r in rivit(l):
            asut.setdefault(nrm(r[2]), set()).add(r[0])
            nimet[l].add(r[2])
    out, nahty = [], set()
    for tagi, lista, kerroin in (("fi", jaa(FI), 1.0), ("ulk", jaa(ULK), 0.93)):
        for i, n in enumerate(lista):
            if n in POIS_COMEBACKISTA or nrm(n) in nahty:
                continue
            nahty.add(nrm(n))
            # Kotimaisen listan häntä on tuntemattomampaa kuin ulkomaisen saman sijan nimet.
            sija = i if tagi == "ulk" or i < 40 else 40 + (i - 40) * 5
            a = set(ALIAS.get(n, [])) | asut.get(nrm(n), set()) | asut.get(nrm("The " + n), set())
            out.append({"n": n, "s": round(kerroin * 1000 / (sija + 2) ** 0.8, 2), "t": [tagi], "a": sorted(a)})
    out.sort(key=lambda r: -r["s"])
    # Asu kuuluu tunnetuimmalle, ei kahdelle.
    omat = {nrm(r["n"]) for r in out}
    kaytossa = {}
    for r in out:
        r["a"] = [x for x in r["a"] if (nrm(x) not in omat or nrm(x) == nrm(r["n"])) and kaytossa.setdefault(nrm(x), r["n"]) == r["n"]]
    d = {"aihe": "yk-comeback", "lahteet": ["ks. kerays/yk-comeback.py"], "listat": {"comeback-artistit": out},
         "kysymykset": [
             {"id": "yhtye-comeback", "k": "Nimeä artisti tai yhtye, joka on tehnyt comebackin", "l": "comeback-artistit", "p": "maailma", "e": {}, "vajaa": True},
             {"id": "yhtye-comeback-suomi", "k": "Nimeä suomalainen artisti tai yhtye, joka on tehnyt comebackin", "l": "comeback-artistit", "p": "suomi", "e": {"t": [["fi"]]}, "vajaa": True}]}
    (HAK / "data/kerays/yk-comeback.json").write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n")

    def loyda(l, nimi):
        for x in nimet[l]:
            if nrm(x) in (nrm(nimi), nrm("The " + nimi)):
                return x
        print("ei listalla:", l, nimi)
    suomi, kaikki = jaa(EI_LOPETTANUT_SUOMI), jaa(EI_LOPETTANUT_SUOMI) + jaa(EI_LOPETTANUT_ULK)
    k = {"teksti": {"yhtye-lopettanut": "Nimeä yhtye, joka ei ole enää toiminnassa",
                    "yhtye-lopettanut-suomi": "Nimeä suomalainen yhtye, joka ei ole enää toiminnassa"},
         "tagi_pois": {"yhtye-suomi": {x: ["lopettanut"] for n in suomi if (x := loyda("yhtye-suomi", n))},
                       "yhtye-kaikki": {x: ["lopettanut"] for n in kaikki if (x := loyda("yhtye-kaikki", n))}},
         "lisaa": {l: [{"n": x, "t": ["lopettanut"]} for n in LOPETTANUT_SUOMI if (x := loyda(l, n))] for l in ("yhtye-suomi", "yhtye-kaikki")}}
    (HAK / "data/korjaukset/yk-comeback.json").write_text(json.dumps(k, ensure_ascii=False, indent=1) + "\n")
    print(len(out), "artistia, suomalaisia", sum(r["t"] == ["fi"] for r in out))


main()
