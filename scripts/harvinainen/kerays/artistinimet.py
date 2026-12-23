"""Harvinaisimman keruu: artistinimet (eläin, väri, numero, alkukirjain jne.).

    python3 scripts/harvinainen/kerays/artistinimet.py

Lähtödata: data/kerays/maat.json (maat-artistit) ja data/kerays/suomi.json
(suomi-artistit). Sanaluokat tunnistetaan nimestä kokonaisina sanoina
(suomi + englanti); yhdyssanat ja väärät osumat on korjattu käsin alla.
Tulos: data/kerays/artistinimet.json
"""
import json, os, re, sys, unicodedata

HAKEMISTO = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HAKEMISTO), "data", "kerays")
ULOS = os.path.join(DATA, "artistinimet.json")
sys.path.insert(0, os.path.dirname(HAKEMISTO))
from tarkista_kerays import nrm  # noqa: E402


def sanat(n):
    """Nimen sanat pienellä, ä/ö säilyttäen."""
    n = unicodedata.normalize("NFC", n.lower()).replace("’", "'")
    n = re.sub(r"'s\b", "", n)
    return re.findall(r"[^\W_]+", n)


def joukko(s):
    return set(s.split())


ELAIN = joukko("""
animal animals ant ants alligator ape apes badger bat bats bear bears beaver beavers bee bees beetle bird birds bison
boar buffalo bull bulls bunny butterfly camel canary cat cats caterpillar cheetah chicken chickens chimp cobra
cockroach roach cougar cow cows coyote coyotes crab crane cricket crickets crocodile crow crows cuckoo deer dingo dinosaur
dog dogs dogg doggs dolphin dolphins donkey dove doves dragonfly duck ducks eagle eagles eel elephant elephants elk
falcon falcons ferret fish flamingo flamingos fox foxes frog frogs gazelle gecko giraffe goat goats goose gorilla
gorillas grasshopper hamster hare hawk hawks hedgehog hen heron hippo hippopotamus hornet hornets horse horses
hound hounds hummingbird hyena iguana jackal jaguar jaguars jellyfish kangaroo kitten kittens koala lamb lambs lark
leopard leopards lion lions lizard lizards llama lobster lynx magpie mammoth mantis mastodon mole mongoose monkey
monkeys moose mosquito moth mouse mice mule mustang mustangs nightingale octopus orca ostrich otter owl owls ox
oyster panda panther panthers parrot peacock pelican penguin penguins pig pigs pigeon pigeons piranha pony ponies
puma pup puppy puppies python rabbit rabbits raccoon rat rats rattlesnake raven ravens reindeer rhino rooster salamander
salmon scorpion scorpions seagull seagulls seahorse seal shark sharks sheep shrimp skunk sloth slug snail snake snakes
sparrow spider spiders squid squirrel starfish stallion stallions stingray swallow swan swans tiger tigers toad trout
turtle turtles viper vipers vulture vultures walrus wasp wasps weasel whale whales wildcat wildcats wolf wolves
wolverine woodpecker worm worms zebra dragonflies butterflies budgie chipmunk chipmunks mamba gorillas
monkees byrds

eläin eläimet ahma ahven ampiainen ankka ankat apina apinat eläintarha gorilla haikala hain hait hanhi hauki hevonen
hevoset hiiri hiiret hirvi hylje härkä ilves jänis joutsen jäniksen kala kalat kameli kana kanat karhu karhun karhut
kauris kettu ketut kimalainen kirahvi kissa kissat koira koirat korppi korpit kotka kotkat kukko kukot
kyy käki käärme lammas lehmä lehmät leijona leijonat lepakko lintu linnut lisko liskot lokki lokit majava
mato muurahainen mäyrä norsu orava peura pingviini pöllö pöllöt rotta rotat sammakko sika siat susi sudet suden
sääski tiikeri torakka varis varikset västäräkki pääsky peippo tikka käärmeet perhonen perhoset sisiliski lude
""")

VARI = joukko("""
black white red blue green yellow pink purple orange brown grey gray silver gold golden violet indigo crimson scarlet
turquoise magenta cyan beige maroon lilac colour color colors colours
musta mustan mustat valkoinen valkoiset valko punainen punaiset puna sininen siniset vihreä vihreät keltainen
keltaiset ruskea ruskeat harmaa harmaat oranssi violetti pinkki hopea hopeinen kulta kultainen turkoosi väri värit
""")

NUMERO = joukko("""
zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen
eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million billion dozen
first second third fifth
nolla yksi kaksi kolme neljä viisi kuusi seitsemän kahdeksan yhdeksän kymmenen sata tuhat miljoona miljardi
ensimmäinen toinen kolmas neljäs viides kuudes seitsemäs puoli kaks viis
""")

RUOKA = joukko("""
apple apples apricot bacon banana bananas bean beans beef beer berry biscuit bread burger butter cabbage cake candy
caramel carrot champagne cheese cherry cherries chili chilli chocolate cider cinnamon cocoa coconut coffee cola cookie
cookies corn cranberries cranberry cream cucumber curry donut doughnut egg eggs fig food fruit garlic gin ginger
grape grapes gravy ham honey jam jelly juice lemon lemons lemonade lime liquor mango marmalade mayonnaise meat melon
milk mint mocha muffin mushroom mushrooms mustard noodles nut nuts oats olive onion onions orange oranges oyster
pancake pasta peach peaches peanut peanuts pear peas pepper peppers pickle pickles pie pineapple pizza plum popcorn
pork potato potatoes pudding pumpkin pumpkins raspberry rice rum salad salami salmon salt sandwich sauce sausage
soda soup spice spices strawberry strawberries sugar sushi syrup taco tacos tea tequila toast tomato tuna turkey
vanilla vodka waffle wine whiskey whisky yogurt

appelsiini banaani glögi hernekeitto hillo hunaja jäätelö kaakao kahvi kakku kalja karamelli karkki keitto kerma kinkku
kossu kurkku lakritsi leipä limonadi maito makkara mansikka mehu muna munkki mustikka olut omena pannukakku peruna
piimä piirakka pulla puolukka puuro päärynä ruoka salmiakki sima sinappi sipuli sitruuna sokeri suklaa suola tee vadelma
viina viini voi porkkana lanttu nauris retiisi tomaatti
""") - {"voi", "tee", "nuts", "turkey"}

SUKU = joukko("""
sister sisters brother brothers bros mother mothers father fathers mom mum mama mamas mamma momma papa pappa dad
daddy son sons daughter daughters uncle aunt auntie cousin cousins family twins twin grandma grandpa granny grandfather
grandmother siblings wife wives husband nephew niece
veli veljet veljekset veljes veljesten sisko siskot sisar sisaret sisarukset äiti äidin isä isän isät äidit mummo mummi
ukki vaari pappa setä sedät täti tädit serkku serkut perhe tytär tyttäret kaksoset vaimo vaimot
hermanos hermanas brüder bröder systrar frères soeurs sœurs fratelli sorelle
""")

PAIKKA = joukko("""
europe asia africa america antarctica arctic atlantic pacific sahara himalaya alps amazon nile

afghanistan albania algeria angola argentina armenia australia austria bahamas bangladesh barbados belgium bolivia
bosnia brazil bulgaria cambodia cameroon canada chile china colombia congo croatia cuba cyprus denmark ecuador egypt
england estonia ethiopia fiji finland france gambia germany ghana gibraltar greece greenland guatemala guinea haiti
holland honduras hungary iceland india indonesia iran iraq ireland israel italy jamaica japan jordan kenya korea
kuwait latvia lebanon liberia libya lithuania macedonia madagascar malaysia mali malta mexico monaco mongolia
montenegro morocco mozambique nepal netherlands nicaragua niger nigeria norway oman pakistan palestine panama paraguay
peru philippines poland portugal qatar romania russia rwanda samoa scotland senegal serbia siberia singapore slovakia
slovenia somalia spain sudan sweden switzerland syria taiwan tanzania thailand tibet tobago trinidad tunisia turkey
uganda ukraine uruguay usa venezuela vietnam wales yemen zambia zimbabwe britain

alabama alaska arizona arkansas california colorado connecticut delaware florida georgia hawaii idaho illinois indiana
iowa kansas kentucky louisiana maine maryland massachusetts michigan minnesota mississippi missouri montana nebraska
nevada ohio oklahoma oregon pennsylvania tennessee texas utah vermont virginia wisconsin wyoming carolina dakota
manhattan brooklyn hollywood broadway bronx harlem nashville memphis

amsterdam athens atlanta austin baltimore bangkok barcelona beijing belfast belgrade berlin bern bombay bordeaux boston
bristol brussels budapest cairo calcutta chicago cincinnati cleveland copenhagen dallas delhi denver detroit dubai
dublin edinburgh florence geneva glasgow hamburg havana helsinki houston istanbul jakarta jerusalem kabul kiev kingston
kyoto lima lisbon liverpool london madrid manchester manila marseille melbourne miami milan milano montreal moscow
mumbai munich nairobi naples nazareth orlando oslo ottawa oxford cambridge paris phoenix pittsburgh prague rio roma
rome seattle seoul shanghai sheffield sofia stockholm sydney tallinn tehran tokio tokyo toronto vancouver venice
verona vienna warsaw washington york zagreb zurich babylon babylonia atlantis eden sparta troy wembley woodstock

suomi eurooppa aasia afrikka amerikka ruotsi norja tanska viro venäjä saksa ranska italia espanja kreikka englanti irlanti
skotlanti japani kiina intia brasilia kuuba meksiko egypti israel islanti puola unkari itävalta sveitsi belgia hollanti
tukholma pietari moskova lontoo pariisi rooma berliini tallinna
helsinki espoo tampere vantaa oulu turku jyväskylä lahti kuopio pori kouvola joensuu lappeenranta hämeenlinna vaasa
seinäjoki rovaniemi mikkeli kotka salo porvoo kokkola hyvinkää lohja järvenpää rauma kajaani kerava savonlinna nokia
imatra raahe riihimäki iisalmi kemi tornio varkaus forssa hanko kallio stadi kontula karjala savo häme lappi pohjanmaa
kainuu ahvenanmaa saimaa päijänne
""") - {"kallio"}
# Paikannimet, jotka ovat henkilöllä etunimenä: ei lasketa, kun sana on nimen ensimmäinen.
ETUNIMIPAIKAT = joukko("sofia florence verona carolina georgia virginia austin dakota orlando troy eden roma milan israel jordan "
                       "india paris brooklyn kenya china asia chelsea adelaide")

# Koko nimet, joissa luokan sana on yhdyssanan sisällä tai tahallisesti väärin kirjoitettu (painotettu tunnettuihin).
LISAA = {
    "elain": ["Whitesnake", "Gorillaz", "Def Leppard", "Ratt", "The Black Crowes", "22-Pistepirkko", "Pitbull",
              "The Yardbirds", "Yardbirds", "Phish", "Beartooth", "Wolfmother", "Wolfheart", "Tygers of Pan Tang",
              "Lapinlahden Linnut", "Buckethead"][:-1],
    "vari": ["Whitesnake", "Blackpink", "P!nk", "Silverchair", "Blackstreet", "Blackfoot", "Redrama", "Yellowcard",
             "Redbone"],
    "numero": ["Miljoonasade", "Sixpence None the Richer"],
    "ruoka": ["Korn", "Limp Bizkit", "Sugababes", "The Lemonheads", "Salt-N-Pepa", "Bananarama", "Sugarhill Gang",
              "The Sugarcubes", "Sugarcubes", "Honeycombs", "Marmeladi", "Buckcherry", "Sugarland", "Tangerine Dream"],
    "suku": ["Wolfmother"],
    "paikka": ["Londonbeat"],
}
# Väärät osumat käsipoistoina.
POISTA = {
    "suku": ["Son Dam-bi", "Son Chae-young", "Sasha Son", "Son Mieux", "Son de Sol"],
}

# Selvät suosiokorjaukset (suomalaiselle pelaajalle tuntemattomia kärkipäässä).
SUOSIO = {"Hebe Camargo": 8, "Nikolai Noskov": 15, "Miriam Makeba": 40}

JOHN = {"matti": "Matti", "jari": "Jari", "david": "David", "michael": "Michael", "john": "John"}
EI_ETUNIMI = joukko("dj mc lil little big the young sister brother mr mrs miss ms dr sir lady king queen los las les la le el")


def lue(tiedosto, lista):
    return json.load(open(os.path.join(DATA, tiedosto)))["listat"][lista]


def yhdista():
    rivit, haku = [], {}
    for tiedosto, lista in (("maat.json", "maat-artistit"), ("suomi.json", "suomi-artistit")):
        for r in lue(tiedosto, lista):
            # "Nimi (romanialainen yhtye)" -> "Nimi"
            r = dict(r, n=re.sub(r"\s*\([^)]*(yhtye|artisti|muusikko|laulaja|band|singer)[^)]*\)$", "", r["n"]))
            k = nrm(r["n"]) or r["n"].lower()
            perus = {t for t in r.get("t", []) if t in ("yhtye", "mies", "nainen", "duo", "lauluyhtye", "henkilo")}
            if tiedosto == "suomi.json" or "Q33" in r.get("t", []):
                perus.add("suomi")
            v = haku.get(k)
            if v is None:
                v = haku[k] = {"n": r["n"], "a": set(r.get("a", [])), "s": r["s"], "t": perus}
                rivit.append(v)
            else:
                v["a"] |= set(r.get("a", []))
                v["s"] = max(v["s"], r["s"])
                v["t"] |= perus
    for r in rivit:
        r["s"] = SUOSIO.get(r["n"], r["s"])
    return rivit


def luokittele(rivit):
    luokat = {"elain": ELAIN, "vari": VARI, "numero": NUMERO, "ruoka": RUOKA, "suku": SUKU, "paikka": PAIKKA}
    lisaa = {k: {nrm(x) for x in v} for k, v in LISAA.items()}
    poista = {k: {nrm(x) for x in POISTA.get(k, [])} for k in luokat}
    for r in rivit:
        n, t = r["n"], r["t"]
        k = nrm(n)
        w = sanat(n)
        ws = set(w)
        henkilo = bool(t & {"mies", "nainen", "henkilo"}) and not t & {"yhtye", "duo", "lauluyhtye"}
        for luokka, lst in luokat.items():
            sanasto = ws & lst
            if luokka == "paikka" and henkilo and w and w[0] in ETUNIMIPAIKAT and w[0] not in w[1:]:
                sanasto -= {w[0]}
            osuu = bool(sanasto) or k in lisaa[luokka]
            if luokka == "numero":
                osuu = osuu or bool(re.search(r"\d", n))
            if luokka == "vari" and "orange" in ws:
                osuu = True
            if osuu and k not in poista[luokka]:
                t.add("n-" + luokka)
        latin = all(not c.isalpha() or "LATIN" in unicodedata.name(c, "") for c in n)
        merkit = [c for c in n if c.isalnum()]
        if latin and k and 2 <= len(merkit) <= 4:
            t.add("n-lyhyt")
        if re.match(r"the\s+\S", n, re.I) and not henkilo:
            t.add("n-the")
        osat = n.split()
        if henkilo and len(osat) == 1 and latin and k:
            t.add("n-yksinimi")
        if henkilo and len(osat) >= 2 and osat[0].lower().strip(".") not in EI_ETUNIMI:
            eka = osat[0].lower()
            if eka in JOHN:
                t.add("n-etu-" + eka)
            keski = osat[1:-1]
            if (all(re.fullmatch(r"\w\.", x) for x in keski) and osat[-1][0].isalpha() and eka[0].isalpha()
                    and len(eka.strip(".")) > 1 and eka[0] == osat[-1][0].lower()):
                t.add("n-alliteraatio")


# (tunniste, kysymys, ehto)
KYSYMYKSET = [
    ("elain", "Nimeä artisti tai yhtye, jonka nimessä on eläin", "n-elain"),
    ("vari", "Nimeä artisti tai yhtye, jonka nimessä on väri", "n-vari"),
    ("numero", "Nimeä artisti tai yhtye, jonka nimessä on numero", "n-numero"),
    ("ruoka", "Nimeä artisti tai yhtye, jonka nimessä on ruoka tai juoma", "n-ruoka"),
    ("paikka", "Nimeä artisti tai yhtye, jonka nimessä on paikannimi", "n-paikka"),
    ("suku", "Nimeä artisti tai yhtye, jonka nimessä on sukulaisuussana", "n-suku"),
    ("the", "Nimeä yhtye, jonka nimi alkaa sanalla The", "n-the"),
    ("yksinimi", "Nimeä artisti, joka tunnetaan yhdellä nimellä", "n-yksinimi"),
    ("lyhyt", "Nimeä artisti tai yhtye, jonka nimessä on enintään neljä kirjainta", "n-lyhyt"),
    ("samat-alkukirjaimet", "Nimeä artisti, jonka etunimi ja sukunimi alkavat samalla kirjaimella", "n-alliteraatio"),
] + [("etu-" + e, "Nimeä artisti, jonka etunimi on " + E, "n-etu-" + e) for e, E in JOHN.items()]

KIRJAIMET = "abcdefghijklmnoprstv"


def main():
    rivit = yhdista()
    luokittele(rivit)
    kys = []
    for tunniste, teksti, tagi in KYSYMYKSET:
        n = sum(tagi in r["t"] for r in rivit)
        if n >= 30 and tunniste not in ("etu-matti", "etu-jari"):  # liian vähän tuttuja
            kys.append({"id": "artnimi-" + tunniste, "k": teksti, "l": "artnimi-artistit", "p": "maailma",
                        "e": {"t": [[tagi]]}})
    for c in KIRJAIMET:
        kys.append({"id": "artnimi-alkaa-" + c, "k": f"Nimeä artisti tai yhtye, jonka nimi alkaa {c.upper()}-kirjaimella",
                    "l": "artnimi-artistit", "p": "maailma", "e": {"a": c}})
    ulos = []
    for r in rivit:
        x = {"n": r["n"]}
        if r["a"]:
            x["a"] = sorted(r["a"])
        x["s"] = r["s"]
        x["t"] = sorted(r["t"])
        ulos.append(x)
    ulos.sort(key=lambda r: -r["s"])
    json.dump({"aihe": "artistinimet",
               "lahteet": ["data/kerays/maat.json (Wikidata)", "data/kerays/suomi.json (Wikidata, en.wikipedia)"],
               "listat": {"artnimi-artistit": ulos}, "kysymykset": kys},
              open(ULOS, "w"), ensure_ascii=False, separators=(",", ":"))
    if "-v" in sys.argv:
        for tunniste, _, tagi in KYSYMYKSET:
            osumat = [r for r in ulos if tagi in r["t"]]
            print(f"\n== {tunniste} {len(osumat)}")
            print(" | ".join(f"{r['n']} {r['s']:.0f}" for r in osumat[:int(sys.argv[-1]) if sys.argv[-1].isdigit() else 60]))


if __name__ == "__main__":
    main()
