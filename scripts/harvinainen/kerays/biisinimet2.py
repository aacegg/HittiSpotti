"""Harvinaisimman keruu: lisää biisinimikysymyksiä ("Nimeä biisi, jonka nimessä on ...").

    python3 scripts/harvinainen/kerays/biisinimet2.py

Lähteet: repon valmiit biisilistat (data/kerays/biisit-suomi.json, biisit-maailma.json,
tutut.json, hitit.json, perinne.json ja katalogi.json). Ei verkkohakuja.
Tulos: data/kerays/biisinimet2.json (vain biisit, jotka saavat jonkin tagin).
"""
import json, os, re, sys

HAKEMISTO = os.path.dirname(os.path.abspath(__file__))
YLA = os.path.dirname(HAKEMISTO)
JUURI = os.path.dirname(os.path.dirname(YLA))
sys.path.insert(0, HAKEMISTO)
sys.path.insert(0, YLA)
from biisinimet import siisti, nrm, ENGLANTIA, KLASSINEN  # noqa: E402

DATA = os.path.join(YLA, "data", "kerays")
ULOS = os.path.join(DATA, "biisinimet2.json")


# ---------------------------------------------------------------- biisit

def keraa():
    rivit = {}

    def lisaa(nimi, lahde, p, suomi=False, aliakset=(), ulko=False):
        nimi = siisti(nimi)
        if not nimi or KLASSINEN.search(nimi):
            return
        k = nrm(nimi)
        d = rivit.get(k)
        if d is None:
            d = rivit[k] = {"n": nimi, "p": {}, "a": set(), "suomi": False, "ulko": False}
        d["p"][lahde] = max(p, d["p"].get(lahde, 0))
        d["suomi"] = d["suomi"] or suomi
        d["ulko"] = d["ulko"] or ulko
        for a in list(aliakset) + [re.sub(r"\s*\([^)]*\)", "", nimi).strip()]:
            a = siisti(a) if a else None
            if a and nrm(a) != k:
                d["a"].add(a)

    def lue(f):
        return json.load(open(os.path.join(DATA, f)))["listat"]

    for x in json.load(open(os.path.join(JUURI, "katalogi.json"))):
        lisaa(x["title"], "kat", {1: 90, 2: 60, 3: 40, 4: 25, 5: 15}.get(x.get("tier"), 12))
    for r in lue("hitit.json")["hitit-biisit"]:
        lisaa(r["n"], "hitit", 100 * (r["s"] / 2000) ** 0.7, "ulko" not in r.get("t", []), r.get("a", []), "ulko" in r.get("t", []))
    for lid, v in lue("perinne.json").items():
        if lid == "perinne-tangokuninkaalliset":
            continue
        ulk = "ulk" in lid
        katto = max(r["s"] for r in v)
        kerroin = 80 if lid.startswith("perinne-biisit") else 30
        for r in v:
            lisaa(r["n"], "per", kerroin * (r["s"] / katto) ** 0.5, not ulk, r.get("a", []), ulk)
    for f, paino, suomi in (("biisit-suomi.json", 40, True), ("biisit-maailma.json", 30, False), ("tutut.json", 25, False)):
        for lid, v in lue(f).items():
            if "albumit" in lid or not v:
                continue
            katto = max(r["s"] for r in v)
            for r in v:
                lisaa(r["n"], f, paino * (r["s"] / katto) ** 0.8, suomi, r.get("a", []), f == "biisit-maailma.json")
    for d in rivit.values():
        d["pisteet"] = sum(d["p"].values())
    return rivit


# ---------------------------------------------------------------- tagit

# Suomen sijapäätteet, monikko, omistusliitteet ja liitepartikkelit.
P = (r"(?:n|a|ä|t|ta|tä|na|nä|ssa|ssä|sta|stä|an|än|en|in|on|ön|un|yn|seen|lla|llä|lta|ltä|lle|ksi|tta|ttä|"
     r"i|ni|ne|ja|jä|ia|iä|ita|itä|ien|jen|in|den|tten|issa|issä|ista|istä|illa|illä|ilta|iltä|ille|ihin|hin|iin|"
     r"ina|inä|ineen|neen)?(?:ni|si|nsa|nsä|mme|nne)?(?:kin|kaan|kään|ko|kö|han|hän|pa|pä|s)?")


def f(*vartalot):
    """Suomen sana päätteineen (koko sana)."""
    return r"(?:" + "|".join(vartalot) + r")" + P


def yh(*vartalot):
    """Myös yhdyssanan loppuosana (vähintään kolme kirjainta edessä)."""
    return r"(?:\w{3,})?" + f(*vartalot)


# tagi: (kysymys, sanat millä kielellä tahansa, vain suomenkielisissä, vain muunkielisissä)
T = {}


def tagi(tag, kysymys, aina=(), suomi=(), muu=()):
    T[tag] = (kysymys,) + tuple(re.compile("|".join(x)) if x else None for x in (aina, suomi, muu))


tagi("ruoka", "Nimeä biisi, jonka nimessä on ruoka tai juoma (esim. sokeri, kahvi, viini)", [
    yh("leipä", "leivän", "leivä", "leipi"), f("maito", "maidon", "kahvi", "mehu", "limu", "limonadi"),
    yh("kakku", "kakun", "piirakka", "piiraka", "pulla", "puuro", "keitto", "keiton", "makkara", "juusto"),
    f("liha", "kala", "kalan", "peruna", "perunan", "porkkana", "kurkku", "tomaatti", "tomaati", "sipuli", "kaali"), r"nakin|nakit|nakkeja", r"teetä|teehetki|teekuppi|marjat|marjoja|suolaa|suola",
    yh("omena", "mansikka", "mansikan", "mansiko", "mustikka", "mustikan", "puolukka", "puolukan", "vadelma", "kirsikka",
       "kirsikan", "banaani", "appelsiini", "sitruuna", "persikka", "rypäle"),
    f("hunaja", "sokeri", "karkki", "karkin", "karamelli", "karamell[ei]", "suklaa", "jäätelö", "tikkari",
      "nekku", "pizza", "pitsa", "hampurilai", "hampurilainen", "hampurilaise", "nakki", "lihapull[ai]", "salmiakki"),
    yh("viina", "viini", "kalja", "olut", "oluen", "olu"), f("siideri", "lonkero", "konjakki", "konjaki", "vodka", "votka",
                                                             "viski", "kossu", "jallu", "samppanja", "sahti", "booli"),
    r"(?:sugar|honey|candy|candies|cake|cakes|pie|cherry|cherries|apple|apples|strawberry|strawberries|banana|bananas|"
    r"lemon|lemonade|peach|peaches|mango|coconut|watermelon|melon|pineapple|berry|blueberry|raspberry|milk|milkshake|"
    r"coffee|tea|wine|beer|whiskey|whisky|vodka|tequila|champagne|rum|martini|margarita|cocktail|juice|lemonade|soda|"
    r"cola|bread|butter|cheese|meat|chicken|ham|salt|pepper|spice|chocolate|cream|icecream|lollipop|bubblegum|cookie|"
    r"cookies|pizza|hamburger|cheeseburger|burger|popcorn|breakfast|jam|jelly|marmalade|peanut|pancakes|spaghetti|"
    r"sushi|tacos?|salsa|toast|soup|gravy|potato|tomato|onion|cinnamon|vanilla|gin)",
    yh("popkorn", "popcorn")])
tagi("keho", "Nimeä biisi, jonka nimessä on kehonosa (esim. sydän, käsi, silmä)", [
    yh("sydän", "sydäme", "sydämi"), f("käsi", "käden", "kättä", "käde", "käsi[ea]?", "kätö(?:se)?"), yh("silmä", "silmi"),
    f("huuli", "huule", "huulta", "suu", "suun", "jalka", "jalan", "jala", "jalko", "hius", "hiukse", "hiuksi",
      "tukka", "tukan", "selkä", "selän", "iho", "sormi", "sorme", "polvi", "polve", "niska", "kaula", "poski", "poske",
      "nenä", "korva", "hammas", "hampaa", "hampai", "kasvot", "kasvo(?:j|i)", "rinta", "rinna", "rinnoi", "pylly",
      "perse", "persee", "vatsa", "maha", "vartalo", "aivot", "aivo", "napa", "varvas", "varpaa", "lantio", "olkapää",
      "kämmen", "kynsi", "kynne", "parta", "parran", "viikse", "viiksi"),
    r"(?:pää|pään|päätä|päätön|päät|päitä)(?:ni|si|nsä|kin)?",
    r"(?:heart|hearts|heartbeat|hand|hands|eye|eyes|lip|lips|mouth|leg|legs|foot|feet|head|hair|skin|finger|fingers|"
    r"fingertips|knee|knees|neck|cheek|nose|ear|ears|tongue|teeth|tooth|face|faces|body|bodies|brain|bones|bone|hips|"
    r"booty|butt|ass|bum|arm|arms|shoulder|shoulders|toes|thumb|belly|lungs|veins)"],
    suomi=[f("luu", "kieli")])
tagi("kulkuneuvo", "Nimeä biisi, jonka nimessä on kulkuneuvo (esim. auto, juna, laiva)", [
    yh("auto", "juna", "laiva", "vene", "venee", "pyörä", "bussi", "rekka", "taksi", "traktori", "raketti", "raketi",
       "mopo", "lentokone", "lentokonee", "purje(?:vene|venee)"),
    f("fillari", "prätkä", "pyöräi", "jaguar", "mersu", "volga", "lada", "datsun", "volkkari", "skootteri", "ratikka", "ratika", "metro",
      "helikopteri", "kanootti", "reki", "reen", "reessä", "vankkuri", "troikka", "paatti", "paati", "pursi", "purre"),
    r"(?:car|cars|train|trains|ship|ships|boat|boats|bike|bicycle|motorbike|motorcycle|motorcycles|bus|truck|trucks|taxi|"
    r"cab|plane|planes|airplane|airplanes|aeroplane|jet|jets|helicopter|rocket|submarine|yacht|ambulance|cadillac|"
    r"chevrolet|chevy|mustang|corvette|porsche|ferrari|mercedes|limousine|limo|scooter|tractor|sleigh|canoe|ufo|"
    r"spaceship|starship|steamboat|riverboat|lifeboat)"])
tagi("vaate", "Nimeä biisi, jonka nimessä on vaate tai jalkine (esim. hattu, mekko, kengät)", [
    f("hattu", "hatu", "paita", "paida", "paido", "housu", "farkku", "farku", "farkkui", "mekko", "meko", "takki", "takin", "takis",
      "kenkä", "kengä", "kengi", "saappaa", "saappai", "saapas", "hame", "hamee", "sukka", "sukan", "suka", "sukki", "lakki",
      "huivi", "puku", "puvu", "bikini", "bikine", "tennari", "pipo", "essu", "hansikas", "hansikkaa", "hanska",
      "lapane", "lapase", "toppi", "verkkari", "kalsari", "stringi", "liivi", "kaapu", "kaavu", "viitta", "kravatti",
      "sandaali", "tossu", "monot", "kumisaappaa", "nahkatakki", "nahkatakin"),
    f("villapaita", "villapaida", "yöpaita", "yöpaida", "pelipaita", "pelipaida", "kauluspaita"),
    yh("hattu", "takki", "mekko", "kengä", "kenkä", "saappaa", "saappai", "housu"),
    r"(?:hat|hats|shirt|t-shirt|tshirt|pants|trousers|jeans|dress|jacket|coat|raincoat|shoe|shoes|boot|boots|skirt|socks|"
    r"scarf|necktie|gloves|glove|bikini|sweater|hoodie|shorts|sneakers|sandals|stilettos|underwear|lingerie|bra|"
    r"pyjamas|pajamas|cap|uniform|veil|gown|apron|miniskirt|overalls|stockings)"])
tagi("ammatti", "Nimeä biisi, jonka nimessä on ammatti tai arvonimi (esim. lääkäri, merimies, kuningas)", [
    yh("lääkäri", "merimies", "merimiehe", "poliisi", "opettaja", "kuljettaja", "kokki", "leipuri", "seppä",
       "sepän", "suutari", "postimies", "postimiehe", "sotilas", "sotilaa", "kapteeni", "lentäjä", "kalastaja", "paimen",
       "palomies", "palomiehe", "hoitaja", "pappi", "papin", "tuomari", "kauppias", "kauppiaa", "myyjä", "tarjoilija",
       "tanssija", "laulaja", "soittaja", "maalari", "siivooja", "kampaaja", "rumpali", "kitaristi", "insinööri",
       "kuningas", "kuninkaa", "kuninkai", "kuningatar", "kuningattare", "prinssi", "prinsessa", "keisari", "kreivi"),
    f("sheriffi", "cowboy", "lehmipoika", "tukkijätkä", "jätkä", "renki", "rengin", "piika", "piian", "pelle", "klovni",
      "astronautti", "astronauti", "kosmonautti", "etsivä", "vakooja", "agentti", "agenti", "taiteilija", "runoilija",
      "kulkukauppias", "mylläri", "nikkari", "puuseppä", "nuohooja", "nuohoojan", "kaivosmies", "kaivosmiehe", "tohtori",
      "professori", "rehtori", "pankkiiri", "parturi", "baarimikko", "portsari", "vahtimestari", "konduktööri", "pastori",
      "munkki", "nunna", "kenraali", "luutnantti", "kersantti", "korpraali", "majuri", "eversti", "presidentti", "ministeri",
      "urheilija", "nyrkkeilijä", "stuertti", "lentoemäntä", "emäntä", "isäntä", "talonmies"),
    r"(?:doctor|doctors|sailor|sailors|police|policeman|cop|cops|teacher|driver|chef|baker|tailor|blacksmith|shoemaker|"
    r"postman|mailman|soldier|soldiers|captain|pilot|fisherman|cowboy|cowboys|cowgirl|shepherd|miner|fireman|firefighter|"
    r"nurse|priest|preacher|judge|lawyer|banker|salesman|waitress|waiter|dancer|singer|painter|carpenter|janitor|barber|"
    r"stripper|drummer|engineer|farmer|bartender|astronaut|detective|spy|agent|sheriff|deputy|clown|secretary|ranger|"
    r"lumberjack|boxer|writer|poet|artist|actor|actress|superstar|rockstar|popstar|president|general|officer|sergeant|"
    r"colonel|professor|king|kings|queen|queens|prince|princess|emperor|duke|maid|butler|gardener|hunter|"
    r"butcher|dealer|gambler|guitarist|pianist|deejay|dj|jockey|maestro|matador|gondolier|troubadour)"])
tagi("kasvi", "Nimeä biisi, jonka nimessä on kukka, puu tai muu kasvi", [
    f("puu", "puun", "puiden", "puita", "koivupuu", "omenapuu", "joulupuu", "kuusipuu", "kirsikkapuu", "palmupuu", "honkapuu"),
    yh("kukka", "kukan", "kukki", "ruusu", "lilja", "koivu", "mänty", "männy", "pihlaja", "pihlajan",
       "haapa", "haavan", "vaahtera", "kataja", "syreeni", "orvokki", "orvoki", "vanamo", "apila", "lehmus"),
    f("kielo", "unikko", "uniko", "tulppaani", "päivänkakkara", "päivänkakkaro", "kanerva", "tuomi", "tuome", "paju",
      "tammi", "tamme", "palmu", "kaktus", "kaktukse", "bambu", "pelargoni", "narsissi", "neilikka", "neilika", "orkidea",
      "sinikello", "kullero", "horsma", "nurmi", "ruoho", "ruis", "rukii", "vilja", "heinä"),
    r"(?:joulu)?kuus(?:ipuu|enoksa|ikko)" + P, r"joulukuusi",
    r"(?:flower|flowers|rose|roses|lily|lilies|daisy|daisies|tulip|tulips|violets|sunflower|sunflowers|poppy|orchid|"
    r"magnolia|lotus|blossom|blossoms|bloom|tree|trees|palm|willow|oak|pine|maple|bamboo|cactus|grass|ivy|edelweiss|"
    r"wildflower|wildflowers|lilac|lavender|clover|shamrock|rosebud|evergreen|mistletoe)"])
tagi("vuodenaika", "Nimeä biisi, jonka nimessä on talvi, syksy tai kevät (myös winter, autumn, spring)", [
    r"(?:talvi|talve|talvo|syksy|syys(?!kuu|tä)|kevät|kevää|kevää|keväi)\w*",
    r"(?:winter|winters|wintertime|autumn|springtime|spring)"])
tagi("kuukausi", "Nimeä biisi, jonka nimessä on kuukausi", [
    r"(?:tammi|helmi|maalis|huhti|touko|kesä|heinä|elo|syys|loka|marras|joulu)kuu(?!s[ie])\w*",
    r"(?:january|february|april|june|july|august|september|october|november|december)"])
tagi("perhe", "Nimeä biisi, jonka nimessä on perheenjäsen tai sukulainen (esim. äiti, isä, sisko)", [
    f("äiti", "äidi", "äite", "äitee", "äiskä", "mutsi", "isä", "iskä", "isi", "faija", "veli", "velje", "veljeni", "veikko",
      "broidi", "sisko", "sisar", "sisare", "tytär", "tyttäre", "tytärt", "vaimo", "serkku", "serku", "mummo", "mummi",
      "mummu", "vaari", "ukki", "pappa", "mamma", "setä", "sedän", "täti", "tädi", "eno", "isoäiti", "isoäidi", "isoisä",
      "aviomies", "aviomiehe", "vanhemmat", "vanhempie"),
    r"(?:mother|mothers|mom|mum|mommy|mummy|mama|mamma|momma|papa|daddy|dad|father|fathers|brother|brothers|sister|"
    r"sisters|son|sons|daughter|daughters|uncle|aunt|auntie|grandma|grandpa|grandmother|grandfather|granny|wife|husband|"
    r"cousin|stepmom|madre|padre)"])
tagi("raha", "Nimeä biisi, jonka nimessä on raha tai valuutta (esim. money, markka)", [
    f("raha", "rahoi", "markka", "markan", "marka", "penni", "dollari", "rupla", "kolikko", "koliko"),
    r"euro(?:a|n|t|ja|lla|on|ksi|issa)?",
    r"(?:money|cash|dollar|dollars|penny|pennies|coin|coins|peso|pesos|dinero)", yh("raha")])
tagi("puhelin", "Nimeä biisi, jonka nimessä on puhelin tai soittaminen (esim. soita, call, phone)", [
    r"(?:puhelin|puhelime|puhelimi|puhelu)\w*", r"(?:soit(?:a|an|at|ti|to|ton|taa|taen|taisit|tais|tele\w*)|soittaa)" + r"(?:han|pa|ko|s)?",
    r"(?:phone|phones|telephone|call|calls|calling|called|callin'?|hotline|dial|voicemail|payphone)"])
tagi("enkeli", "Nimeä biisi, jonka nimessä on enkeli tai angel", [
    r"(?:\w{3,})?enkel(?!t)\w*", r"(?:angel|angels|angelic)"])
tagi("jumala", "Nimeä biisi, jonka nimessä on Jumala, Jeesus tai God (myös Lord, Luoja)", [
    r"(?:jumala|jumalan|jumalaa|jumalat|jumalten|jumalalle|jumalainen|jumalatar)", f("jeesus", "jeesukse", "luoja"),
    r"(?:god|gods|goddess|jesus|lord|christ)"])
tagi("hullu", "Nimeä biisi, jonka nimessä on hullu tai crazy (myös mad, sekaisin)", [
    r"(?:hullu|hullun|hulluu|hulluj|hulluin|hulluim)\w*", r"(?:sekaisin|sekopää\w*|kahjo\w*|pöhkö\w*)",
    r"(?:crazy|crazier|craziest|crazed|mad|madness|insane|lunatic|loco|loca|psycho)"])
tagi("sina", "Nimeä suomalainen biisi, jonka nimessä on sinä tai sä (myös sun, sua, sulle...)",
     suomi=[r"(?:sinä|sinun|sinut|sinua|sinulle|sinulla|sinulta|sinussa|sinusta|sinuun|sinuna|sinuthan|sinäkin|sinäpä|"
            r"sinua|sä|sun|sut|sua|sulle|sulla|sulta|susta|sussa|suhun|sustakin|sullekin|säkin|sinäkö|säkö|sinuhun)"
            r"(?:kin|kaan|han|pa|ko)?"])
tagi("mina", "Nimeä suomalainen biisi, jonka nimessä on minä tai mä (myös mun, mua, mulle...)",
     suomi=[r"(?:minä|minun|minut|minua|minulle|minulla|minulta|minussa|minusta|minuun|mä|mun|mut(?=x)|mua|mulle|mulla|"
            r"multa|musta(?= (?:tuntuu|tuli|tulee))|mussa|muhun|mäkin|minäkin)(?:kin|kaan|han|pa|ko)?"])
tagi("you", "Nimeä biisi, jonka nimessä on englannin sana you (myös you're, you've)",
     [r"(?:you|you're|you've|you'll|you'd|ya)"])
tagi("me", "Nimeä englanninkielinen biisi, jonka nimessä on sana me", muu=[r"me"])
tagi("kysymys", "Nimeä biisi, jonka nimessä on kysymysmerkki tai kysymyssana (kuka, miksi, what, how...)", [
    r"(?:what|what's|where|where's|why|who|who's|how|how's|when|which)"],
    suomi=[r"(?:mikä|mitä|minkä|mitkä|missä|mistä|mihin|miksi|miks|kuka|kenen|ketä|kenelle|kenet|milloin|miten|kuinka|"
           r"millainen|millaista|kumpi|monelta|paljonko|onko|ootko|oletko|voiko|saanko|tuutko)(?:hän|han|s)?"])
tagi("juhla", "Nimeä biisi, jonka nimessä on juhla, bileet tai party", [
    yh("juhla", "juhli"), f("bile", "bilee", "bilei"), r"\w{3,}(?:bileet|bileissä|bileisiin|bileitä)", r"(?:juhlimaan|juhlitaan|juhliin|bileisiin|bileet|biletän|bilettää)",
    r"(?:party|parties|partying|celebrate|celebration|fiesta)"])
tagi("alkoholi", "Nimeä biisi, jonka nimessä on alkoholijuoma tai känni (esim. viina, kalja, drunk)", [
    r"(?:viina|viinan|viinaa|viinat|viinamä\w+|viinapä\w+|viini|viinin|viiniä|viinit|viinii|kalja|kaljan|kaljaa|kaljat|"
    r"kaljoi\w*|olut|olutta|oluen|känni|kännin|känniin|kännissä|kännit|humala|humalassa|humalaan|kossu|kossua|koskenkorva|"
    r"konjakki|konjakkia|votka|votkaa|vodka|viski|viskiä|samppanja|samppanjaa|sahti|siideri|siideriä|lonkero|jallu|booli|"
    r"juoppo|juopon|juoppohulluus|krapula|darra|darrassa)",
    r"(?:\w{3,})?(?:viini|viina|kalja)(?:a|ä|n|t)?",
    r"(?:drunk|drunken|drunk-dial|beer|wine|whiskey|whisky|vodka|tequila|champagne|rum|cocktail|martini|margarita|"
    r"drink|drinks|drinking|drinkin'?|booze|hangover|alcohol|bourbon|liquor|gin)"])
tagi("tie", "Nimeä biisi, jonka nimessä on tie, katu tai matka (myös road, street)", [
    r"(?:road|roads|street|streets|highway|journey|trip|avenue|boulevard|route|railroad|crossroads|autobahn|path|alley)"],
    suomi=[r"(?:tie|tien|tietä|tiet|tiellä|tielle|tieltä|tiessä|tiestä|teiden|teillä(?=x)|katu|kadun|katua|kadut|kadulla|"
           r"kadulle|kadulta|kujan|kuja|kujalla|polku|polun|polkua|polut|polulla|matka|matkan|matkaa|matkat|matkalla|"
           r"matkalle|matkalta|matkaan|matkassa|matkoilla)(?:ni|si)?(?:kin|han)?",
           r"\w{3,}(?<![htrlk])(?:tie|tien)", r"\w{3,}(?:tiellä|tielle|katu|kadun|kadulla|kuja|kujan|kujalla|polku|polun|polulla|matka|matkan|matkalla)"])
tagi("silmat", "Nimeä biisi, jonka nimessä on silmät tai eyes", [
    r"(?!silmitö|silmittö)(?:\w{3,})?(?:silmä|silmi)\w*", r"(?:eye|eyes|eyed)"])
tagi("suudelma", "Nimeä biisi, jonka nimessä on suudelma, pusu tai kiss", [
    r"(?:suudel|suutel|suukko|suuko[nt]|pusu|muisku)\w*", r"(?:kiss|kisses|kissed|kissing|kissin'?)"])
tagi("itku", "Nimeä biisi, jonka nimessä on itku, kyynel, cry tai tears", [
    r"(?:\w{3,})?(?:kyynel|itku)\w*", r"(?:itke|itkin|itki)\w*", r"(?:cry|crying|cryin'?|cried|cries|tear|tears|teardrop|teardrops)"])
tagi("hyvasti", "Nimeä biisi, jonka nimessä on hyvästit (hyvästi, näkemiin, goodbye, bye)", [
    r"(?:hyvästi|näkemiin|näkemii|heippa|heihei|hyvästit|hyvästejä|jäähyväis\w*|goodbye|goodbyes|bye|farewell|adios|arrivederci|"
    r"good-bye)"])
tagi("tervehdys", "Nimeä biisi, jonka nimessä on tervehdys (hei, moi, hello, hi)", [
    r"(?:moikka|terve|tervetuloa|hello|hey|heippa|aloha|bonjour|ciao)"], suomi=[r"hei|moi"], muu=[r"hi"])
tagi("musta", "Nimeä biisi, jonka nimessä on musta tai black", [
    r"(?:black|blackbird|blacker)"],
    suomi=[r"(?!musta (?:tuntuu|tuli|tulee))(?:musta|mustan|mustaa|mustat|mustien|mustia|mustalla|mustalle|mustassa|"
           r"mustasta|mustaan|mustiin|mustin|mustissa|mustempi)(?!\w| tuntuu| tuli| tulee)",
           r"(?:musta(?!l|sukk|ng|pha|fa|rd|ch)\w{3,}|\w+musta[nt])"])
tagi("valkoinen", "Nimeä biisi, jonka nimessä on valkoinen, valkea tai white", [
    r"(?:white|whiter|whiteout)", r"\w*(?:valkoi|valkea)\w*", r"valko(?!-?venä)\w+"])
tagi("sininen", "Nimeä biisi, jonka nimessä on sininen tai blue", [
    r"(?:blue|bluer|bluest|bluebird|bluebirds|blueberry)", r"(?!sinist(?:er|ra|re))\w*(?:sininen|sinise|sinisi|sinist|sinivalk|sinitaiv|sinisorsa)\w*",
    r"sini"])
tagi("punainen", "Nimeä biisi, jonka nimessä on punainen tai red", [
    r"(?:red|redder|redhead)", r"\w*(?:punai|punane)\w*", r"puna\w*"])
tagi("aika", "Nimeä biisi, jonka nimessä on aika tai time", [
    r"(?:time|times|time's|timeless)", r"\w{3,}(?<!t)(?:aika|aikaa|aikaan|aikana|aikoina|aikojen|aikain|aikani)",
    r"(?:aika|ajan|ajat|ajassa|ajasta|aikaan|aikaa|aikana|aikoina|aikojen)(?:kin)?"])
tagi("onni", "Nimeä biisi, jonka nimessä on onni, onnellinen tai happy", [
    r"(?:onni|onnen|onnea|onneen|onnessa|onneni|onnesi|onnelli\w*|onnekas|onnela|onnenpäiv\w+|happy|happiness|happier|lucky|luck)"])
tagi("yksin", "Nimeä biisi, jonka nimessä on yksin, yksinäinen, alone tai lonely", [
    r"(?:yksin|yksinäi\w*|yksinäis\w*|yksinään|alone|lonely|loneliness|lonesome)(?:kin|han)?"])
tagi("peli", "Nimeä biisi, jonka nimessä on peli, leikki tai game", [
    r"(?:peli|pelin|peliä|pelit|pelissä|peliin|leikki|leikin|leikkiä|leikit|leikissä|leikitään|leikki\w*|pelimies|"
    r"pelataan|game|games|gamer)", r"\w{3,}(?<!temp)(?<!simp)(?<!kaa)(?:peli|leikki|leikit|peliä|leikkiä|pelit)"])
tagi("tuuli", "Nimeä biisi, jonka nimessä on tuuli tai wind", [
    r"(?:\w{3,})?tuul(?!ik(?!ell))(?:i|en|ta|et|ee|essa|esta|ella|elle|een|ia|ien)(?:ni|kin|han)?", r"tuul(?:i|ten)\w*(?<!tuulikki)",
    r"(?:wind|winds|windy)"])
tagi("lumi", "Nimeä biisi, jonka nimessä on lumi tai snow", [
    r"(?:lumi|lumen|lunta|lumet|lumessa|lumella|lumeen)",
    r"(?:snow|snowflake|snowflakes|snowman|snowy|snowing|snowfall|snowbird)"], suomi=[r"lumi(?!nou|no|neer|èr|er)\w{3,}", r"\w{3,}(?:lumi|lunta|lumen)"])
tagi("joulu", "Nimeä biisi, jonka nimessä on joulu tai Christmas", [
    r"\w*joulu\w*", r"(?:christmas|xmas|x-mas|noel)"])
tagi("ala", "Nimeä biisi, jonka nimessä on kielto älä tai don't", [r"(?:älä|älkää|älähän|äläkä|don't|dont)"])
tagi("yksisana", "Nimeä biisi, jonka nimi on vain yksi sana")

SANA = re.compile(r"[^\W\d_]+(?:['-][^\W\d_]+)*'?")


# Näiden jälkeen "musta" tarkoittaa "minusta".
OSA = {"teit", "teet", "tee", "teki", "tekee", "tykkää", "tykkäät", "pidät", "välität", "välitä", "tiedät", "tullut", "kiinni"}


ENGL_SUN = re.compile(r"\b(?:the|of|morning|dying|another|sunday|same|queen|cyanide|forever)\b|sun's")
# Solvaavia nimiä ei oteta listalle.
KIELLETYT = re.compile(r"n\W*i\W*g\W*g\W*(?:e\W*r|a)|\bneeker|\bfagg?ot", re.I)


# Varmasti suomea (biisinimet.SUOMEA ilman englannissakin esiintyviä sanoja kuten "on").
VARMA_SUOMI = re.compile(r"[äö]|\b(?:mä|sä|mun|oot|oon|ja|kun|jos|mut|vaan|niin|kanssa|kaa|luo|luokse|takii|takia|vuoksi|"
                         r"mies|muija\w*|kaikki|taas|vielä|olla|ollaan|tahdon|haluun|meen|mennä|mulle|sulle|mua|sua|"
                         r"oma|vain|kuin)\b")


def tagit(nimi, suomi, ulko):
    t = nimi.lower().replace("’", "'").replace("´", "'")
    fin = bool(VARMA_SUOMI.search(t)) or (suomi and not ulko and t != "sun" and not ENGLANTIA.search(t))
    sanat = []
    for s in SANA.findall(t):
        s = s.rstrip("'") if not s.endswith("in'") else s
        osat = [s] + (s.split("-") if "-" in s else [])
        sanat.append([o for x in osat for o in ([x, x[:-2]] if x.endswith("'s") else [x])])
    tulos = set()
    for tag, (_, aina, sre, mre) in T.items():
        for r in (aina, sre if fin else None, mre if not fin else None):
            if r is None:
                continue
            for i, osat in enumerate(sanat):
                seur = " " + sanat[i + 1][0] if i + 1 < len(sanat) else ""
                for o in osat:
                    m = r.fullmatch(o)
                    if not m and tag in ("mina", "musta"):  # seuraavaan sanaan katsovat ehdot
                        m = r.match(o + seur)
                        m = m if m and m.end() == len(o) else None
                    if m:
                        if tag == "musta" and o == "musta" and (re.match(r" (tuntuu|tuli|tulee)", seur) or i and sanat[i - 1][0] in OSA):
                            continue
                        tulos.add(tag)
    # "sun" englanninkielisessä nimessä (aurinko) suomalaisen artistin biisissä
    if "sina" in tulos and "sun" in t and ENGL_SUN.search(t) and not re.search(r"[äö]|\b(?:sä|sut|sua|sulle|sinä|sinun)\b", t):
        tulos.discard("sina")
    if "tervehdys" in tulos and re.search(r"\b(?:no|ga|tum) hi\b|\bhi no\b|\bje\b|\bet moi\b|\bmoi non\b|\bpas\b", t):
        tulos.discard("tervehdys")
    # monisanaiset
    if re.search(r"\bhei hei\b|\bgood bye\b|\bau revoir\b", t):
        tulos.add("hyvasti")
    if re.search(r"\b(?:in|month of) (?:may|march)\b", t):
        tulos.add("kuukausi")
    if "?" in t:
        tulos.add("kysymys")
    if re.search(r"\bx-mas\b", t):
        tulos.add("joulu")
    if re.fullmatch(r"[^\s/&+]+", nimi) and re.search(r"[^\W\d_]", nimi):
        tulos.add("yksisana")
    return tulos - EI.get(nrm(nimi), set())


# Käsin poistetut väärät osumat (nimi -> tagit, joita se ei saa).
EI = {nrm(k): v for k, v in {
    "Spring nicht": {"vuodenaika"}, "Poupée de cire, poupée de son": {"perhe"}, "Váimmustan Lea Biegga": {"musta"},
}.items()}

# Käsin nostettu suosio: kunkin kysymyksen ilmeisimmät vastaukset, ilmeisin ensin.
NOSTOT = """
ruoka: American Pie|Sokeri|Juodaan viinaa|Strawberry Fields Forever|Brown Sugar|Sugar, Sugar|Watermelon Sugar|Whiskey in the Jar|Tequila|Red Red Wine|Lemon Tree|Cherry Cherry Lady|Honey, Honey|Sugar|Mansikka|Popkorni|Coco Jamboo|Banana Boat (Day-O)|Lollipop|Cherry Pie|Milkshake|Summer Wine|Peaches|Breakfast at Tiffany's
keho: My Heart Will Go On|Eye of the Tiger|Poker Face|I Want to Hold Your Hand|Total Eclipse of the Heart|Listen to Your Heart|Heart of Gold|Hips Don't Lie|Achy Breaky Heart|Head & Heart|Mun sydän|Sydänpuu|Kiss from a Rose|Heart of Glass|Put Your Head on My Shoulder|Shape of My Heart|Behind Blue Eyes|Sweet Child o' Mine|Cold Heart|Hand in My Pocket|Lips Are Movin|Uptown Funk|Silmät|Käsi kädessä
kulkuneuvo: Yellow Submarine|Fast Car|Crazy Train|Drive My Car|Big Yellow Taxi|Mercedes Benz|Little Red Corvette|Juna kulkee|Bicycle Race|Last Train to London|Long Train Runnin'|Leaving on a Jet Plane|Rocket Man|Laivat|Mustang Sally|Pikku laiva|Little Deuce Coupe|Sleeping in My Car|Cars|Boat On the River|Kesämopo|Maantierosvo|Runaway Train
vaate: Blue Suede Shoes|These Boots Are Made for Walkin'|T-paita|Lady in a Red Dress|Raspberry Beret|You Can Leave Your Hat On|Isoisän olkihattu|Itsy Bitsy Teenie Weenie Yellow Polkadot Bikini|Blue Jeans|Sun paita|Red Shoes|Venus in Blue Jeans|Devil with a Blue Dress On|Famous Blue Raincoat|Pikku-pikku bikinissä|Kengät|Norjalainen villapaita|Paita pois|Forever in Blue Jeans|Boots|New Rules|Old Brown Shoe
ammatti: Dancing Queen|Killer Queen|I Shot the Sheriff|Poliisi|Please Mr. Postman|Teuvo, maanteiden kuningas|Rockstar|Uptown Girl|Smooth Operator|King of Pop|Karma Police|Prinsessa|God Save the Queen|Paperback Writer|Doctor Jones|Private Dancer|Merimies|Buffalo Soldier|Rasputin|Cowboys from Hell|King of the Road|Lentäjän poika|Rock Me Amadeus
kasvi: Kiss from a Rose|Flowers|Rentun ruusu|Lemon Tree|Where the Wild Roses Grow|Norwegian Wood|La vie en rose|Syyspihlajan alla|The Rose|Juhannusruusu|Where Have All the Flowers Gone?|Roses|Sunflower|Ruusu|Tie Me Up|Lännen ruusu|Ruusuja hopeamaljassa|Kaksi puuta|Flower|Desert Rose|Kukkurukuu|Kielon jäähyväiset
vuodenaika: Syyspihlajan alla|Winter Wonderland|Kevät|Pariisin kevät|A Hazy Shade of Winter|Autumn Leaves|Hei kevät|Syksyn sävel|Talvi|Forever Autumn|Spring|Winter|Neiti Kevät|Talviyö|Winter Song|Spring Day|Syksy|Autumn in New York
kuukausi: November Rain|Wake Me Up When September Ends|September|Back to December|Marraskuu|Elokuu|Heinäkuu|December|April in Paris|Kesäkuu|October|January|September Song|Toukokuu|July Morning|Fourth of July|August
perhe: Mamma Mia|Papa Don't Preach|Mama|Isoisän olkihattu|Daddy Cool|Hey Brother|Sisko|Sweet Child o' Mine|Brother Louie|Fortunate Son|Brothers in Arms|Who's Your Daddy|Veli mä vannon|Äiti pojastaan pappia toivoi|Mother|Isä meidän|Daddy|Äidin pikkupoika|Mama Mia|Mother and Father|Sisters|Tell Your Mama|Father and Son
raha: Money, Money, Money|Money for Nothing|Money|Rahan takii|Billionaire|Price Tag|Money Money|She Works Hard for the Money|Rahaa|Penny Lane|Money, That's What I Want|Mo Money Mo Problems|Dollar|For a Few Dollars More|Viimeiset dollarit|Money on My Mind|Cash
puhelin: Call Me Maybe|I Just Called to Say I Love You|London Calling|Call Me|Hotline Bling|Telephone|Kelle mä soitan|Puhelinlangat laulaa|Hanging on the Telephone|Call Out My Name|One Call Away|The Call|Jos et sä soita|Call On Me|Wake Up Call|Payphone|Soita mulle|Don't Call Me Up
enkeli: Angels|Angel|Send Me an Angel|Enkeli|Wish I Had an Angel|Angel Eyes|Angel of Death|Enkelin silmin|Rafaelin enkeli|Lumi teki enkelin eteiseen|Angie|Fallen Angel|Guardian Angel|Angel of Harlem|Teen Angel|City of Angels|Enkelit|Angels Fall|Angel Baby
jumala: God Only Knows|Personal Jesus|My Sweet Lord|God Save the Queen|Rap God|God Is a DJ|God Is a Woman|God's Plan|Jeesus|Thank God It's Christmas|Jumalan selän takana|Jumala|Dear God|Oh My God|Jesus to a Child|Iso vauva Jeesus|Jeesus pelastaa|What If God Was One of Us|God of Thunder
hullu: Crazy|Crazy in Love|Crazy Little Thing Called Love|Crazy Train|Crazy for You|Livin' la Vida Loca|Hulluuden highway|Mad World|Crazy Frog|Madness|Sä et ole hullu|Hullu|Sekaisin|Shine On You Crazy Diamond|Loca|The Loco-Motion|Psycho|Still Crazy After All These Years|Let's Go Crazy
sina: Sinä ja minä|Syypää sun hymyyn|Sinä ansaitset kultaa|Tykkään susta niin että halkeen|Sua varten|Maailma on sun|Jos mä oisin sä|Sun särkyä anna mä en|Onko sulla pokkaa|Sä huudat|Sinua varten|Jos sä tahdot niin|Sun luokse|Sinä lähdit pois|Sinun vuorosi loistaa|Sä et ole hullu|Kuka sun vierelle jää|Juokse sinä humma|Tahdon rakastella sinua|Sinun vuoksesi
mina: Avaimet mun kiesiin|Sinä ja minä|Mä joka päivä töitä teen|Minä|Kelle mä soitan|Jos mä oisin sä|Jos mun pokka pettää|Rakastuin mä looseriin|Minä olen|Olen suomalainen|Mun sydän|Älä droppaa mun tunnelmaa|Mä annan sut pois|Minun kultani kaunis on|Ota minut tällaisena kuin oon|Muistuta mua|Kun katsoit minuun|Mä elän
you: Shape of You|We Will Rock You|I Will Always Love You|With or Without You|All I Want for Christmas Is You|I Love You|Someone Like You|Wish You Were Here|Every Breath You Take|Just the Way You Are|Still Loving You|Because of You|You're Beautiful|Can't Get You Out of My Head|See You Again|You're My Heart, You're My Soul|Thank You|I Was Made for Lovin' You|You Raise Me Up|You Are Not Alone
me: Don't Stop Me Now|Call Me Maybe|Love Me Do|Stand by Me|Wake Me Up|Take On Me|Kiss Me|Bring Me to Life|Wake Me Up Before You Go-Go|Love Me Tender|All of Me|Killing Me Softly with His Song|Let Me Entertain You|Drag Me Down|Join Me in Death|Cry Me a River|Love Me like You Do|Fly Me to the Moon|Rock Me Amadeus|Call Me
kysymys: What Is Love|Kuka muu muka|What a Wonderful World|Missä muruseni on|Where Is the Love?|What's Up?|Who Let the Dogs Out|How Deep Is Your Love|What Do You Mean?|Mitä kuuluu|Why|Who Wants to Live Forever|Where Have You Been|Kuka keksi rakkauden|Mitä tänne jää|Miks ei|Onko sulla pokkaa|What's Love Got to Do with It|Why Does My Heart Feel So Bad?|Do You Really Want to Hurt Me
juhla: Celebration|Party in the U.S.A.|Kotibileet|Party Rock Anthem|Get the Party Started|It's My Party|Juhlamieli|Party|Fiesta|Elämä on juhla|Don't Stop the Party|Celebrate|Bileet|Party Like a Russian|We Like to Party|Last Friday Night (T.G.I.F.)|Juhli elämää
alkoholi: Juodaan viinaa|Tequila|Red Red Wine|Whiskey in the Jar|Summer Wine|Champagne Supernova|Oispa kaljaa|Olutta ja mennyttä|Viinamäen mies|Kotiviini|Tequila Sunrise|Vodka|Drunk|Lisää viinaa|Beer|Drink|Cigarettes & Alcohol|Madafakin darra|Samppanjaa|Booze
tie: Highway to Hell|Take Me Home, Country Roads|Hit the Road Jack|Hulluuden highway|Mökkitie|Moottoritie on kuuma|Streets of Philadelphia|Boulevard of Broken Dreams|On the Road Again|Matkalla Alabamaan|Tällä tiellä|Penny Lane|Long and Winding Road|The Long and Winding Road|Where the Streets Have No Name|Goodbye Yellow Brick Road|Highway Star|Road to Hell|Kesäkatu|Baker Street|Matkalla
silmat: Eye of the Tiger|Behind Blue Eyes|Angel Eyes|In Your Eyes|Silmät|Nelisilmä|Mitä silmät ei nää|Ocean Eyes|Surun pyyhit silmistäni|Brown Eyed Girl|Close Your Eyes|Lyin' Eyes|Tummat silmät, ruskea tukka|Enkelin silmin|Kato mua silmiin|Green Eyes|Electric Eye|Eyes Without a Face|Siniset silmät|Bette Davis Eyes
suudelma: Kiss|I Kissed a Girl|Kiss from a Rose|Kiss Me|Kiss Kiss|This Kiss|Kun me diskossa suudeltiin|One Kiss|Kiss Me More|Sealed with a Kiss|I Saw Mommy Kissing Santa Claus|Suudellaan|Suudelmin suljetut kirjeet|Last Kiss|Kiss the Girl|Suukko|French Kiss
itku: No Woman, No Cry|Boys Don't Cry|Tears in Heaven|Cry Me a River|Don't Cry|Big Girls Don't Cry|Crying|Kyyneleet|When Doves Cry|No Tears Left to Cry|Itke en lemmen tähden|Crying in the Rain|Don't Cry for Me Argentina|96 Tears|Cry Baby|Teardrop|Miehet ei itke|As Tears Go By
hyvasti: Bye Bye Bye|Goodbye My Lover|Hello, Goodbye|Goodbye Yellow Brick Road|Hei hei kesä|Time to Say Goodbye|Bye Bye Love|Bye Bye Baby|Never Say Goodbye|Goodbye|Näkemiin|Kiss Me Good-Bye|Hyvästi yö|Say Goodbye|Who Wants to Live Forever|Late Goodbye|Too Good at Goodbyes|Au revoir
tervehdys: Hello|Hey Jude|Hei hei kesä|Hello, Goodbye|Hey Ya!|Hei kevät|Hello, Dolly!|Hey Baby|Moi moi vain|Hei rakas|Hey Brother|Bella ciao|Hello, I Love You|Hey Joe|Hei sisko|Hummani hei|Hey There Delilah|Hei Supermario|Ciao Adios|Aloha
musta: Paint It Black|Back in Black|Black or White|Black Magic Woman|Men in Black|Musta aurinko nousee|Black Hole Sun|Black Diamond|Fade to Black|Black Dog|Blackbird|Musta mies|Black Velvet|Black Widow|Mustat silmät|Black Black Heart|Musta Pekka|Welcome to the Black Parade|Mustaa vain
valkoinen: White Christmas|A Whiter Shade of Pale|Black or White|Nights in White Satin|Valkoinen joulu|White Wedding|Sininen ja valkoinen|White Flag|Rakkaus on lumivalkoinen|White Rabbit|Valkea joulu|White Room|Valkeaa unelmaa|White Horse|Valkoiset tiikerit|Lady in White
sininen: Sininen ja valkoinen|Blue Suede Shoes|Behind Blue Eyes|Blue (Da Ba Dee)|Blue Monday|Blue Moon|Sininen uni|Blue Christmas|Blue Velvet|Mr. Blue Sky|Siniset tikkaat|Blue Eyes|Blue Jeans|True Blue|Blue Hawaii|Sinitaivas|Sininen huvimaja|Baby Blue
punainen: Red Red Wine|The Lady in Red|Red|Ruusu on punainen|Blood Red Sandman|99 Red Balloons|Roses Are Red|Punainen Tiili|Little Red Corvette|Red Light|Petteri Punakuono|Rudolph the Red-Nosed Reindeer|Red Dress|Red Rain|Punaiset lehdet|Paint the Town Red|Punatukkaiselle tytölleni
aika: ...Baby One More Time|Time After Time|Time|Good Times|Summertime|The Final Countdown|Sign of the Times|Time of My Life|(I've Had) The Time of My Life|Long Time|One More Time|Remember the Time|Kun aika on|Aikaa|Child in Time|Spending My Time|Hard Times|No Time to Die|Tästä asti aikaa
onni: Happy|Happy New Year|Get Lucky|Happy Together|Don't Worry, Be Happy|Onnellinen|Paljon onnea vaan|Happy Xmas (War Is Over)|Lucky|Lucky Star|I Should Be So Lucky|Maailman onnellisin maa|Happier|Onnellinen perhe|Happy Birthday|Happy Nation|Onnen maa
yksin: Alone|One and Only|Lonely|Only the Lonely|Yksin|You Are Not Alone|Are You Lonesome Tonight?|Leave Me Alone|Never Walk Alone|You'll Never Walk Alone|Mr. Lonely|Lonely Day|Alone Again (Naturally)|Ei yksinäinen unta saa|Sgt. Pepper's Lonely Hearts Club Band|Haluun olla yksin|I'm Not Alone
peli: Video Games|Wicked Game|The Name of the Game|Elämä on peli|Game Over|Pelimies|Kaikki peliin|Poker Face Game|Play the Game|The Game|Love Is a Losing Game|Mind Games|End Game|Games People Play|Quit Playing Games (With My Heart)|Kielletyt leikit|Leikkiä|The Winner Takes It All
tuuli: Wind of Change|Blowin' in the Wind|Candle in the Wind|Dust in the Wind|Tuulee|Wind Beneath My Wings|Colors of the Wind|Tuulen värit|Kaduilla tuulee|The Wind Cries Mary|Tuuli|Four Strong Winds|Pohjantuuli|Against the Wind|Wild Is the Wind|Tuulisina öinä|Ride Like the Wind
lumi: Let It Snow! Let It Snow! Let It Snow!|Snow (Hey Oh)|Frosty the Snowman|Rakkaus on lumivalkoinen|Lumi teki enkelin eteiseen|Snowman|Let It Snow|Lumiukko|Snow on the Beach|The Snowman|Lumilinna|Snow on the Sahara|Lumi|Snowbird|Don't Eat the Yellow Snow
joulu: Last Christmas|All I Want for Christmas Is You|White Christmas|Joulumaa|Jingle Bells|Sylvian joululaulu|Happy Xmas (War Is Over)|Jouluyö, juhlayö|Valkea joulu|Driving Home for Christmas|Blue Christmas|Joulupuu on rakennettu|Thank God It's Christmas|Merry Christmas Everyone|Jossain on kai vielä joulu|Sydämeeni joulun teen|Wonderful Christmastime|Christmas Lights|Tonttu
ala: Don't Stop Me Now|Don't Stop Believin'|Don't Speak|Don't Cry|Don't You Worry Child|Älä pyydä mitään|I Don't Want to Miss a Thing|Don't Stop the Music|Don't Look Back in Anger|Don't Start Now|Älä mee|Don't Worry, Be Happy|Don't Stop 'Til You Get Enough|Älä droppaa mun tunnelmaa|Älä tyri nyt|Hips Don't Lie|They Don't Care About Us|Papa Don't Preach
yksisana: Sandstorm|Imagine|Yesterday|Thriller|Satumaa|Jolene|Africa|Happy|Believer|Despacito|Hallelujah|Paratiisi|Letkis|Freestyler|Flowers|Umbrella|Firework|Angie|Zombie|Waterloo
"""


def main():
    rivit = keraa()
    nostot = {}
    for rivi in NOSTOT.strip().split("\n"):
        for i, n in enumerate(rivi.split(": ", 1)[1].split("|")):
            nostot[nrm(n)] = max(nostot.get(nrm(n), 0), 150 - 4 * i)
    for k, v in nostot.items():
        if k in rivit:
            rivit[k]["pisteet"] += v
    jarj = sorted(rivit.values(), key=lambda d: (-d["pisteet"], d["n"]))
    ulos_rivit = []
    for d in jarj:
        if KIELLETYT.search(d["n"]):
            continue
        t = tagit(d["n"], d["suomi"], d["ulko"])
        if not t:
            continue
        r = {"n": d["n"], "s": round(3000 / (len(ulos_rivit) + 2), 5), "t": sorted(t)}
        if d["a"]:
            r["a"] = sorted(d["a"])[:4]
        ulos_rivit.append(r)
    ulos = {
        "aihe": "biisinimet2",
        "lahteet": ["repon biisilistat: biisit-suomi, biisit-maailma, tutut, hitit, perinne", "HittiSpotin katalogi.json"],
        "listat": {"nimet2-biisit": ulos_rivit},
        "kysymykset": [{"id": "nimet-" + tag, "k": v[0], "l": "nimet2-biisit", "p": "biisit",
                        "e": {"t": [[tag]]}, "vajaa": True} for tag, v in T.items()],
    }
    with open(ULOS, "w") as fh:
        json.dump(ulos, fh, ensure_ascii=False, separators=(",", ":"))
    for tag in T:
        x = [r for r in ulos_rivit if tag in r["t"]]
        print(f"{tag} {len(x)}: " + " | ".join(r["n"] for r in x[:30]))
    print(len(T), "kysymystä", len(ulos_rivit), "riviä", os.path.getsize(ULOS))


if __name__ == "__main__":
    main()
