"""Käsin lisätyt vastaukset ja artistinimien sääntöluokat -> kerays/yf5-kasin.json."""
import json, re, pickle, bisect, sys
from pathlib import Path
J = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(J))
from nimet import nrm
QS, L = pickle.load(open(J / "valimuisti/yf5/L.pkl", "rb"))
U = {"lisaa": {}, "alias": {}, "teksti": {}}
def lisaa(l, nimi, sija, a=(), t=()): U["lisaa"].setdefault(l, []).append({"n": nimi, "sijalle": sija, **({"a": list(a)} if a else {}), **({"t": list(t)} if t else {})})
def alias(l, nimi, *a):
    nimet = {nrm(r[0]): r[0] for r in L[l]}
    if nrm(nimi) not in nimet: print("alias puuttuu", l, nimi); return
    U["alias"].setdefault(l, {}).setdefault(nimet[nrm(nimi)], []).extend(a)
# Artistinimien luokat: sana -> tagi listalla artnimi-artistit
A = L["artnimi-artistit"]; jarj = sorted(A, key=lambda r: -r[1])
SIJA = {r[0]: i for i, r in enumerate(jarj)}
W = {
 "n-elain": "albatross ankka apina bear bears bee beetle bird birds bull bulls bunny butterfly cat cats cobra condor coyote cow cows cricket crow crows dinosaur dog dogs dolphin dove doves dragon duck eagle eagles elephant falcon fish fox foxes frog gorilla haukka hauki hawk hawks hiiri horse horses hyttynen joutsen kana kanat karhu karhut kettu kissa kissat koira koirat kotka kotkat kukko lambs lehmä leijona lepakko lintu linnut lion lions lizard monkey monkeys moose mouse mursu nalle norsu orava owl panda panther panthers parrot pig pigs pigeon pöllö puma python rabbit rabbits rat rats raven ravens rotta sammakko shark sharks sheep siili sika siat snake snakes sorsa sparrow spider spiders susi sudet swan swans tiger tigers tiikeri tikka turtle turtles varis viper wasp wasps whale wolf wolves worm zebra jaguar jaguars leopard rhino buffalo sirkka animal animals eläin eläimet peto pedot käärme kärpänen kärpäset kesärotta mörökölli",
 "n-vari": "black blackhearts blondie blonde blondes blue blues bluesounds brown crimson gold golden gray green grey harmaa hopea indigo kulta kultainen musta mustat oranssi orange pink pinkki pinks punainen punaiset purple rainbow red redman reds scarlet silver sininen siniset sateenkaari turquoise valkoinen vihreä vihreät violet white whites yellow keltainen keltaiset värit color colour colours bianco negro noir rouge schwarz ivory ebony blackout blackjack blackfoot greenday whitestone",
 "n-numero": "one two three four five six seven eight nine ten eleven twelve hundred thousand million millions billion zero first second third fifth yksi kaksi kolme neljä viisi kuusi seitsemän kahdeksan yhdeksän kymmenen sata tuhat tuhannen miljoona miljoonan nolla ensimmäinen toinen kolmas neljäs viides kolmen neljän sixx number twenty thirty forty double triple",
 "n-ruoka": "apple bacon banana bananas beans beer berry bread butter cake candy cheese cherry chicken chocolate cocktail coffee cola cookie cookies cream curry honey jam jelly juice kahvi karkki kerma lemon lemons lihapulla lime makkara mango mansikka meat milk mustard olut omena onion peach peaches pepper peppers pie pizza potato puolukka pulla rice salt sokeri soup spice sugar suklaa tea tequila toast tomato vanilla viina viini vodka whiskey wine bone hunaja leipä kakku mustikka banaani soppa peruna porkkana",
 "n-paikka": "alabama america amsterdam asia athens atlanta austin babylon baltimore barcelona beirut berlin birmingham boston brooklyn cairo california canada carolina chicago cuba dallas denver detroit dublin england espoo europe eurooppa finland france germany hanoi havana helsinki helsingin hollywood houston iceland imatran india ireland israel italy jamaica japan jerusalem joensuu kallio kallion kansas karelia karjala karjalan kemi kerava korea kotka kuopio kuopion lahti lahden lapin lappi leningrad liverpool london lontoo malta manchester manhattan memphis mexico miami mikkelin moscow moskova nashville nevada nokia norway oklahoma orleans oslo oulu oulun pariisin paris philadelphia pispalan poland pori porin rauman rio rome rovaniemen russia savannah savo savon scotland seinäjoen siberia spain stadi stadin stockholm suomen suomi sweden tampere tampereen tennessee texas tokio tokyo tukholma turku turun utah vaasan vegas venice venus vienna vietnam york africa afrika california kalifornia karibian amazon kainuun",
 "n-suku": "aunt brother brothers bros cousins dad daddy daughter daughters family father fathers grandma isä isän äiti äidin mama mamas mother mothers mummo mummi vaari nephew niece papa papas perhe serkku serkut sister sisters sisko siskot sisar sisaret sisarukset son sons twin twins uncle veli veljekset veljet velj wife widow mommy mamma pappa ukki setä täti tädit kaksoset lapset kids child children babies orphans brødre bröder syster systrar tytär tyttäret poikien sukulaiset",
}
SAN = {r[0]: set(re.split(r"[^a-z0-9åäöß]+", r[0].lower())) for r in A}
n0 = {}
for tagi, w in W.items():
    w = set(w.split())
    for r in A:
        i = SIJA[r[0]]
        if tagi in r[2] or not (SAN[r[0]] & w): continue
        if tagi == "n-ruoka" and "bone" in SAN[r[0]] and not nrm(r[0]).startswith("t bone"): continue
        if tagi == "n-suku" and "son" in SAN[r[0]] and "suomi" in r[2]: continue
        if i > 25000: continue
        lisaa("artnimi-artistit", r[0], i, t=[tagi]); n0[tagi] = n0.get(tagi, 0) + 1
def luokka(lid, ehto, raja=30000):
    on = {a for r in L[lid] for a in r[3] | {nrm(r[0])}}
    pop = sorted((-r[1] for r in L[lid]))
    yht = sorted((SIJA[r[0]], r[0]) for r in L[lid] if r[0] in SIJA)
    s = [x[0] for x in yht]
    for r in jarj[:raja]:
        if ehto(r) and nrm(r[0]) not in on:
            lisaa(lid, r[0], max(5, round(bisect.bisect_left(s, SIJA[r[0]]) * len(L[lid]) / max(1, len(s)))), a=sorted(r[3] - {nrm(r[0])})[:6]); n0[lid] = n0.get(lid, 0) + 1
luokka("r8-artisti-ja", lambda r: " ja " in " " + nrm(r[0]) + " ")
luokka("r8-artisti-boy-girl", lambda r: any(re.match(r"(.*boys?|boyz|.*girls?|boyfriend|pojat|poika|pojan|tytöt|tyttö|tytön|.*tytöt|.*pojat)$", x) for x in SAN[r[0]]))
luokka("r8-artisti-dj-mc-lil", lambda r: SAN[r[0]] & {"dj", "mc", "mcs", "lil", "deejay"} or re.search(r"\bdmc\b", r[0].lower()))
for lid, e in (("s8-artisti-loppuu-a", "a"), ("s8-artisti-loppuu-i", "i"), ("s8-artisti-loppuu-n", "n"), ("s8-artisti-loppuu-o", "o")):
    luokka(lid, lambda r, e=e: nrm(r[0])[-1:] == e and r[0].lower()[-1:] not in "äåö", 12000)
luokka("r8-yhtye-kolme-sanaa", lambda r: "yhtye" in r[2] and len(nrm(r[0]).split()) >= 3, 12000)
YH = {nrm(r[0]) for r in L["yhtye-kaikki"]}
luokka("r8-yhtye-kaksi-sanaa", lambda r: "yhtye" in r[2] and "suomi" in r[2] and nrm(r[0]) in YH and len(nrm(r[0]).split()) == 2)
luokka("r8-artisti-aeoe", lambda r: "suomi" in r[2] and re.search("[äö]", r[0].lower()))
luokka("s8-artisti-tupla", lambda r: "suomi" in r[2] and re.search(r"([a-zåäö])\1", r[0].lower()))
print(n0)
# Lyhenteet, joilla yhtyeistä puhutaan
for n, s, a in [("KISS", 40, []), ("SOAD", 60, ["System of a Down", "s.o.a.d"]), ("RATM", 60, ["Rage Against the Machine"]), ("SMG", 80, ["Smg", "Don Johnson Big Band"][:1]), ("CCR", 40, ["Creedence Clearwater Revival"]), ("BSB", 60, []), ("GNR", 50, ["Guns N' Roses", "gn'r"]), ("FOB", 120, []), ("MCR", 90, ["My Chemical Romance"]), ("CSN", 160, ["CSNY"]), ("B.o.B", 110, []), ("EPMD", 200, []), ("Run-DMC", 40, ["run dmc"]), ("RHCP", 45, ["Red Hot Chili Peppers"]), ("FM2000", 90, ["fm 2000"]), ("DJ", 0, [])]:
    if n not in ("DJ", "KISS"): lisaa("uudet-lyhenne", n, s, a)
# Sanakysymykset
lisaa("soittimet", "leivänrenkaat", 1200)
del U["lisaa"]["soittimet"]
for n, s, a in [("Dori", 90, ["dory"]), ("Maija Mehiläinen", 110, []), ("Herra Hakkarainen", 140, []), ("Haisuli", 160, []), ("Teemu Kettu", 230, [])][:3]: lisaa("r8-hahmo", n, s, a)
for n, s, a in [("Katti Matikainen", 70, ["katti-matikainen"]), ("Hinku", 80, []), ("Hopeanuoli", 75, []), ("Neposen talli", 110, []), ("Rasmus Nalle", 110, []), ("Leluklinikka", 90, ["tohtori mcstuffins"]), ("Kapteeni Kuutio", 150, []), ("Muksut", 120, [])]: lisaa("r8-lastenohjelma", n, s, a)
for n, s, a in [("karateliike", 300, ["karate", "karatepotku"]), ("sormimerkki", 300, ["sormella osoittaminen", "sormi pystyyn"]), ("Käärijän tanssi", 120, ["käärijä", "cha cha cha tanssi", "pina colada"]), ("hiusten heilutus", 90, ["hevitukka", "tukan heilutus"])]: lisaa("r8-sana-tanssiliike", n, s, a)
for n, s, a in [("samuraikampaus", 200, ["samurainuttura", "samurai"]), ("leopardikuosi", 230, ["pantterikuosi", "leopardi"])]: lisaa("r8-sana-hiustyyli", n, s, a)
lisaa("s8-sana-kaiutin", "drone", 400); lisaa("s8-sana-kaiutin", "soittokirja", 300, ["äänikirja lapsille", "laulukirja jossa nappi"][:1])
lisaa("s8-sana-puusoitin", "saksofoni", 420, ["saksofooni", "saksi", "saxofoni"])
lisaa("s8-sana-reppusoitin", "radio", 380); 
lisaa("s8-sana-mikkiammatti", "koripallokuuluttaja", 300, ["kentänkuuluttaja", "peliselostaja"])
lisaa("r8-sana-stadion", "kansallislaulu", 40, ["hymni", "maamme-laulu", "maamme"])
lisaa("sanat-festarijuoma", "boxiviini", 250, ["hanaviini", "pönttöviini", "laatikkoviini", "bag in box"])
lisaa("sanat-festarijuoma", "booli", 180, ["boolikulho"])
lisaa("s8-sana-kauhu", "bää", 340, ["böö", "pöö"])
lisaa("s8-sana-elainaani", "viserrys", 40, ["tsii", "tui tui"])
lisaa("arki-musiikkiohjelma" if "arki-musiikkiohjelma" in L else "arki-tvohjelmat", "Kultainen harppu", 150)
del U["lisaa"]["arki-tvohjelmat"]

# Nimet, paikat ja muut sanat, jotka ovat jonkin pelissä olevan biisin nimessä mutta puuttuivat paikat-listoilta
PARAS = {}
for l in ("hitit-biisit", "perinne-biisit-fi", "ulkom-popbiisi", "ulkom-rockbiisi", "nimet-biisit", "nimet2-biisit", "perinne-biisit-ulk", "uudet-vanha-fi", "laulut-lasten"):
    for i, r in enumerate(sorted(L[l], key=lambda r: -r[1])):
        for w in set(re.split(r"[^a-z0-9åäöéèü]+", re.sub(r"['’]", "", r[0].lower()))):
            if w and i < PARAS.get(w, (10**9,))[0]: PARAS[w] = (i, r[0])
def paras(*muodot): return min((PARAS[m] for m in muodot if m in PARAS), default=None)
def paikat(lid, ehdokkaat, raja=10**9):
    on = {a for r in L[lid] for a in r[3] | {nrm(r[0])}}
    s = sorted(paras(r[0].lower(), r[0].lower() + "n")[0] for r in L[lid] if paras(r[0].lower(), r[0].lower() + "n"))
    m = []
    for n, *muodot in ehdokkaat:
        if nrm(n) in on: continue
        b = paras(*(muodot or [n.lower(), n.lower() + "n", n.lower() + "in", n.lower() + "s"]))
        if not b or b[0] > raja: continue
        on.add(nrm(n)); m.append(f"{n}={b[1]}")
        lisaa(lid, n, max(5, round(bisect.bisect_left(s, b[0]) * len(L[lid]) / max(1, len(s)))))
    print(lid, len(m), "; ".join(m)[:1500])
OUT = set("Anja Alma Bella Brandy Candida Carol Cherie Donna Mari Mercedes Mira Mina Vera Tina Eine Ansa Aurora Harmony Penny Ruby Siiri Aila Toini Oodi Manta Mandi Violetta Kanerva Kirsikka Lilja Minttu Mimosa Marina Kikka Pandora Florence Shannon Virva Heini Vieno Elma Suoma Sini Anna Taina Marika".split())
OUTM = set("Ali Ari Art Ben Dan Don Jan Kari Ken Ian Ike Leo Levi Lou Manu Masa Max Messi Mick Mike Neil Nils Ole Pasi Pena Pave Repe Rob Roy Sam Sami Saul Tim Tom Tor Troy Vili Woody Aku Apollo Ismo Austin Amos Buddy Buster Dusty Jed Gus Dave Onassis Beethoven Mozart Bojangles Presley Lennon Bowie Jagger Chaplin Bond Einstein Freud Hemingway Lincoln Hitler Obama Trump Trotski Newton Picasso Putin Stalin Lenin Kekkonen Kekkosen Mannerheim Maradona Maradonan Bonaparte Garfunkel Litmanen Selänne Mertaranta Penttinen Edison Houdini Galileo Santeri Sulevi Valto Unto Merlin Jallu Mackie Tarmo Antton Skywalker Ukko-Pekka Che Guevara Kane Hannes Reino Topi Karri Panu Simo Tomi Timo Mika Bill Alexis Angelo Francis Dominique Calle Kimi Hari Francisco Hendrix Emil Benjam Junnu Floyd".split())
paikat("paikat-nainen", [(n,) for n in dict.fromkeys((J / "kerays/yf5-nimet-naiset.txt").read_text().split()) if n not in OUT], 9000)
paikat("paikat-mies", [(n,) for n in dict.fromkeys((J / "kerays/yf5-nimet-miehet.txt").read_text().split()) if n not in OUTM], 9000)
paikat("paikat-biisi-suomipaikka", [(n, *m.split()) for n, m in (x.split("=") for x in "Roihuvuori=roihuvuori|Sörkka=sörkka sörkan|Viipuri=viipurin viipuri|Lappi=lapin lappi|Karjala=karjalan karjala|Hanko=hangon hanko hangosta|Säkylä=säkylä säkylän|Tikkurila=tikkurila tikkurilan|Muhos=muhos muhoksen|Utsjoki=utsjoki utsjoen|Myllypuro=myllypuro myllypuron|Pohjanmaa=pohjanmaa pohjanmaan|Kannas=kannaksen kannaksella|Ruskeasuo=ruskeasuo ruskeasuon|Puotila=puotila puotilan|Munkkiniemi=munkkiniemi munkkiniemen|Linnanmäki=linnanmäki linnanmäen|Saimaa=saimaa saimaan saimaalla|Kittilä=kittilä kittilän|Petsamo=petsamo petsamon|Korso=korso korson korsoon|Vesivehmaa=vesivehmaan vesivehmaa|Kalajoki=kalajoen|Härmä=härmän härmä|Laatokka=laatokan laatokka|Kotkansaari=kotkansaari|Lauttasaari=lauttasaari|Haaga=haaga haagan|Puistola=puistola|Malmi=malmin malmille|Maunula=maunulan maunula|Kannelmäki=kannelmäki kannelmäen|Hakaniemi=hakaniemi hakaniemen|Kontula=kontulaan kontulan|Karhula=karhulan karhula|Ähtäri=ähtärin ähtäri|Hervanta=hervanta hervannan".split("|"))])
paikat("paikat-biisi-kaupunki", [(n, *m.split()) for n, m in (x.split("=") for x in "Nummela=nummela|Kontula=kontulaan|Kallio=kallion|Roihuvuori=roihuvuori|Soho=soho|Atlantic City=atlantic|Dover=dover|Copacabana=copacabana|Vesivehmaa=vesivehmaan|Soweto=soweto|Pompeji=pompeii".split("|"))])
paikat("paikat-biisi-maa", [(n, *m.split()) for n, m in (x.split("=") for x in "Eurooppa=eurooppa europe europa|Aasia=asia aasia|Afrikka=afrikka africa|Tansania=tansaniassa tansania|Bosnia=bosnia|Grönlanti=grönlanti grönlannin".split("|"))])
paikat("paikat-elain", [("Anakonda", "anaconda"), ("Peto", "peto", "beast"), ("Lepakko", "lepakko"), ("Haisunäätä", "haisunäätä"), ("Poikanen", "poikanen")])
paikat("paikat-ammatti", [("Rakettimies", "rocket"), ("Viikinki", "vikings", "viikinki"), ("Palkkasoturi", "palkkasoturi"), ("Upseeri", "upseeri", "officer"), ("Barbaari", "barbaari", "barbarian")])
paikat("r8-sana-kulkuneuvo", [("Ilmalaiva", "ilmalaivalla"), ("Vuoristorata", "rollercoaster"), ("Formula", "formula"), ("Moottorikelkka", "moottorikelkka"), ("Harley", "harleys"), ("Avaruuslaiva", "spaceship")])
paikat("r8-sana-kasvi", [("Sieni", "sieniä", "sieni", "mushroom"), ("Leppä", "leppä", "lepikössä", "lepikön"), ("Pumpuli", "cotton")])
paikat("r8-sana-vaate", [("Sombrero", "sombrero"), ("Pusero", "pusero")])
paikat("paikat-keho", [("Silmäkulma", "silmäkulmassa"), ("Takatukka", "takatukka"), ("Pallit", "balls"), ("Pikkusormi", "pikkusormi"), ("Hymy", "hymyyn", "hymy")][:4])
lisaa("paikat-numero", "ykkönen", 60, ["ykköset", "nro 1", "number one"]); lisaa("paikat-numero", "0700", 200, ["nolla seittemän nolla nolla"])
# Festivaalit, kielet, äänityypit
for n, s, a in [("Kuudes Aisti", 90, []), ("Odysseus Festival", 130, ["odysseus"]), ("Pyhä Unplugged", 140, []), ("Kalajoen Juhannus", 60, ["kalajoki", "kalajoki juhannus"]), ("Metal Capital Festival", 150, ["metal capital"])]: lisaa("tapahtumat-festarit-suomi", n, s, a)
for n, s, a in [("haitinkreoli", 60, ["haitti", "haiti", "kreoli"]), ("inarinsaame", 45, []), ("viittomakieli", 45, ["viittoma"]), ("portugali", 9, ["brasilian portugali", "portugali brasilian", "brasilia"]), ("espanja", 5, ["meksikon espanja", "meksiko", "meksikon"])]: lisaa("paikat-hittikieli", n, s, a)
for n, s, a in [("kimeä ääni", 45, ["kimeä"]), ("heleä ääni", 40, ["heleä"]), ("nasaaliääni", 60, ["nasaali", "nenä-ääni", "honottava"]), ("naisääni", 25, ["nainen", "naisen ääni"]), ("miesääni", 25, ["mies", "miehen ääni"]), ("möreä ääni", 50, ["möreä"])]: lisaa("lajit-aanityypit", n, s, a)
lisaa("arki-soitinmerkit", "Yamaha", 1)
del U["lisaa"]["arki-soitinmerkit"]
for n, s, a in [("Yamaha", 200, []), ("viulu", 3, []), ]: 
    if n == "Yamaha": lisaa("soittimet", "syntetisaattori", 10, ["yamaha", "yamahan syna"])
U["teksti"] = {
 "paikat-biisi-maa": "Nimeä maa tai maanosa, joka mainitaan jonkin biisin nimessä",
 "nimet-rakkaus": "Nimeä biisi, jonka nimessä on rakkaus tai rakastaa",
 "nimet-helsinki": "Nimeä biisi, jonka nimessä on Helsinki, Stadi tai Hesa",
 "nimet-maa": "Nimeä biisi, jonka nimessä on maan tai maanosan nimi",
 "nimet-raha": "Nimeä biisi, jonka nimessä on raha, valuutta tai rikkaus",
 "nimet-juhla": "Nimeä biisi, jonka nimessä on juhla (esim. häät, synttärit tai party)",
 "nimet-tuli": "Nimeä biisi, jonka nimessä on tuli, liekki, fire tai burn",
 "s8-biisi-lintu": "Nimeä biisi, jonka nimessä on lintu (esim. joutsen tai bird)",
 "s8-biisi-ruusu": "Nimeä biisi, jonka nimessä on kukka (esim. ruusu tai rose)",
 "s8-biisi-auto": "Nimeä biisi, jonka nimessä on auto, automerkki, ajaa, car, drive tai ride",
}
(J / "kerays/yf5-kasin.json").write_text(json.dumps(U, ensure_ascii=False, indent=0))
