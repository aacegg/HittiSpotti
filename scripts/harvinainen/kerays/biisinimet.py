"""Harvinaisimman keruu: biisinimikysymykset ("Nimeä biisi, jonka nimessä on sana rakkaus").

    python3 scripts/harvinainen/kerays/biisinimet.py

Lähteet:
  - Wikidata SPARQL: singlet (Q134556), laulut (Q7366), sävellykset joilla esittäjä
    (Q105543609 + P175), suomalaiset ja suomenkieliset kappaleet
  - Wikidata: etunimet (Q12308941, Q11879590), maat (Q3624078), suurkaupungit, Suomen kunnat
  - katalogi.json (HittiSpotin biisit)
  - scripts/harvinainen/data: itunes-biisit.json, albumibiisit.json sekä muiden keruiden
    biisit-suomi.json ja biisit-maailma.json (jos olemassa; vain luetaan)
Tulos: scripts/harvinainen/data/kerays/biisinimet.json (vain rivit, jotka
sopivat johonkin kysymykseen).
"""
import json, math, os, re, sys, time, unicodedata

HAKEMISTO = os.path.dirname(os.path.abspath(__file__))
YLA = os.path.dirname(HAKEMISTO)
JUURI = os.path.dirname(os.path.dirname(YLA))
sys.path.insert(0, YLA)
import wd  # noqa: E402

ULOS = os.path.join(YLA, "data", "kerays", "biisinimet.json")


def nrm(s):
    s = unicodedata.normalize("NFD", str(s).lower().replace("&", " ja "))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def kysy(q):
    """SPARQL välimuistilla; None jos epäonnistuu (ei kaada koko ajoa)."""
    try:
        r = wd.sparql(q)
    except SystemExit as e:
        print("  ", e, flush=True)
        return None
    time.sleep(0.5)
    return r


# ---------------------------------------------------------------- Wikidatan biisit

NIMIOT = """OPTIONAL { ?x rdfs:label ?fi FILTER(LANG(?fi)="fi") }
  OPTIONAL { ?x rdfs:label ?en FILTER(LANG(?en)="en") }
  OPTIONAL { ?x rdfs:label ?mul FILTER(LANG(?mul)="mul") }"""


def wd_biisit():
    palat = []
    for tyyppi, lisa, rajat in [
        ("Q134556", "", ["?s>=8", "?s>=5 && ?s<8", "?s=4", "?s=3", "?s=2", "?s=1"]),
        ("Q7366", "", ["?s>=4", "?s=3", "?s=2", "?s=1"]),
        ("Q105543609", "FILTER EXISTS { ?x wdt:P175 [] }", ["?s>=8", "?s>=5 && ?s<8", "?s=4", "?s=3", "?s=2"]),
    ]:
        for raja in rajat:
            palat.append("SELECT ?x ?s ?fi ?en ?mul WHERE { ?x wdt:P31 wd:%s ; wikibase:sitelinks ?s . "
                         "FILTER(%s) %s %s }" % (tyyppi, raja, lisa, NIMIOT))
    # Suomalaiset: pienikin artikkelimäärä kelpaa.
    for ehto in ["?x wdt:P175 ?p . ?p wdt:P27 wd:Q33 .", "?x wdt:P175 ?p . ?p wdt:P495 wd:Q33 .",
                 "?x wdt:P407 wd:Q1412 .", "?x wdt:P495 wd:Q33 ."]:
        for tyyppi in ["Q134556", "Q7366", "Q105543609"]:
            palat.append("SELECT DISTINCT ?x ?s ?fi ?en ?mul ('1' AS ?suomi) WHERE { %s ?x wdt:P31 wd:%s ; "
                         "wikibase:sitelinks ?s . %s }" % (ehto, tyyppi, NIMIOT))
    tulos = {}
    for i, q in enumerate(palat):
        r = kysy(q)
        print(f"pala {i + 1}/{len(palat)}: {None if r is None else len(r)}", flush=True)
        for x in r or []:
            d = tulos.setdefault(x["x"], {"s": int(x.get("s", 0)), "suomi": False})
            for k in ("fi", "en", "mul"):
                if x.get(k):
                    d[k] = x[k]
            if x.get("suomi"):
                d["suomi"] = True
    return tulos


# ---------------------------------------------------------------- nimet ja paikat

def nimiot(q):
    r = kysy(q)
    out = []
    for x in r or []:
        for k in ("fi", "en", "mul"):
            if x.get(k):
                out.append((x[k], int(x.get("s", 0))))
    return out


def wd_nimet(qid):
    out = []
    for raja in ["?s>=5", "?s>=2 && ?s<5"]:
        out += nimiot("SELECT ?x ?s ?fi ?en ?mul WHERE { ?x wdt:P31 wd:%s ; wikibase:sitelinks ?s . "
                      "FILTER(%s) %s }" % (qid, raja, NIMIOT))
    return out


def wd_maat():
    return nimiot("SELECT ?x ?fi ?en WHERE { ?x wdt:P31 wd:Q3624078 . %s }" % NIMIOT)


def wd_kaupungit():
    out = []
    for t, raja in [("Q515", 40), ("Q1549591", 40), ("Q5119", 40), ("Q1093829", 60), ("Q200250", 40)]:
        out += nimiot("SELECT ?x ?fi ?en WHERE { ?x wdt:P31 wd:%s ; wikibase:sitelinks ?s . FILTER(?s>=%d) %s }"
                      % (t, raja, NIMIOT))
    out += nimiot("SELECT ?x ?fi WHERE { ?x wdt:P31 wd:Q856076 . %s }" % NIMIOT)
    return out


# ---------------------------------------------------------------- otsikoiden siistiminen

ROSKA = re.compile(r"\s*[\(\[][^)\]]*(remaster|feat\.|feat |ft\.|live|version|versio|mix|edit\b|mono|stereo|"
                   r"from |soundtrack|instrumental|karaoke|demo|bonus|encore|radio|single|remix|acoustic|akustinen|"
                   r"vain elämää|elokuvasta|taken from|re-?record|song\)|kappale|laulu\))[^)\]]*[\)\]]", re.I)
HANTA = re.compile(r"\s+[-–]\s+.*\b(remaster\w*|live|version|versio|mix|edit|mono|stereo|demo|from|radio|single|remix|"
                   r"instrumental|karaoke|soundtrack|acoustic)\b.*$", re.I)


def siisti(t):
    t = str(t).replace("\u2019", "'").strip().strip('"')
    t = ROSKA.sub("", t)
    t = HANTA.sub("", t)
    t = re.sub(r"\s+(feat\.|featuring)\s.*$", "", t, flags=re.I)
    t = re.sub(r"\s*\((song|kappale|single)\)$", "", t, flags=re.I)
    t = re.sub(r"\s+", " ", t).strip(" -–")
    if not nrm(t) or len(t) > 90 or nrm(t) in ("intro", "outro", "interlude"):
        return None
    return t


# ---------------------------------------------------------------- kerääminen

KATALOGI_S = {1: 90, 2: 60, 3: 40, 4: 24, 5: 14}


class Joukko:
    def __init__(self):
        self.r = {}

    def lisaa(self, nimi, s, aliakset=(), suomi=False, paa=False):
        nimi = siisti(nimi)
        if not nimi or s <= 0:
            return
        k = nrm(nimi)
        if not k:
            return
        d = self.r.get(k)
        if d is None:
            d = self.r[k] = {"n": nimi, "s": 0.0, "a": set(), "suomi": False, "lahde": 0}
        d["s"] = max(d["s"], s) + (0.15 * min(d["s"], s) if paa else 0)
        d["suomi"] = d["suomi"] or suomi
        for a in aliakset:
            a = siisti(a)
            if a and nrm(a) != k:
                d["a"].add(a)
        lyhyt = re.sub(r"\s*\([^)]*\)", "", nimi).strip()
        if lyhyt and nrm(lyhyt) != k:
            d["a"].add(lyhyt)


def keraa():
    j = Joukko()
    for x in json.load(open(os.path.join(JUURI, "katalogi.json"))):
        j.lisaa(x["title"], KATALOGI_S.get(x.get("tier"), 12), suomi=True, paa=True)
    for d in wd_biisit().values():
        fi, en, mul = d.get("fi"), d.get("en"), d.get("mul")
        nimi = (fi or mul or en) if d["suomi"] else (en or mul or fi)
        if not nimi or re.match(r"^Q\d+$", nimi):
            continue
        s = d["s"] * 5 + 8 if d["suomi"] else d["s"] * 1.8 + 0.5
        j.lisaa(nimi, s, [a for a in (fi, en, mul) if a], suomi=d["suomi"], paa=True)
    data = os.path.join(YLA, "data")
    for f in ("itunes-biisit.json", "albumibiisit.json"):
        p = os.path.join(data, f)
        if os.path.exists(p):
            for lista in json.load(open(p)).values():
                for i, t in enumerate(lista):
                    j.lisaa(t, max(1.0, 14 - i * 0.5) if f.startswith("itunes") else 1.0, suomi=True)
    for f, kerroin, katto, suomi in (("biisit-suomi.json", 1 / 18, 28, True), ("biisit-maailma.json", 1 / 30, 16, False)):
        p = os.path.join(data, "kerays", f)
        if not os.path.exists(p):
            continue
        for lid, rivit in json.load(open(p))["listat"].items():
            if "albumit" in lid:
                continue
            for r in rivit:
                j.lisaa(r["n"], max(1.0, min(katto, r["s"] * kerroin)), r.get("a", []), suomi=suomi)
    return j.r


# ---------------------------------------------------------------- etunimet ja paikat

# Yleisiä etunimiä: nämä kelpaavat missä tahansa kohtaa nimeä ("Sweet Caroline").
NAISET = """roxanne jolene lola billie michelle angie layla peggy julia suzanne candy lucille donna rosanna
carolina caroline cecilia valerie diana gloria mandy maria marja leena marja-leena anna annie anne eleanor rigby
sara sarah laura linda lucy alice amanda jenny jennie jane mary marianne marian martha molly rita rosie rhiannon
emily emma eileen elise elisa elizabeth beth betty sally susie susan suzy sue sherry sheila sandy stella
barbara bernadette brandy britney carol carrie christine cindy claudia daisy dolly donna dinah delilah
heather helen helena helene irene isabella isabel iris ivy jackie janie janet jessica jessie joanna joanne josephine
judy juliet juliette julie kate katie kathleen kylie lily lisa liza lorelei louise lulu madeleine madeline maggie
mandy margaret margie marilyn marlene maggie matilda melissa michaela mona monica monika nancy natalie natasha
nikita ophelia olivia pamela patricia paula peggy penelope rachel ramona rebecca renee roberta rosa rosalie rosemary
roxette ruby sandra samantha sophie sofia stephanie sylvia tammy tracy tina valentina veronica victoria virginia
wendy yolanda aurora lolita maggie mimi clementine angelina angela adele alejandra aisha amelie
helmi hilda hilma aino elli ella siiri sanni saara sirpa sirkka kirsi kirsti päivi pirjo tarja tuula marita maarit
marjo marjatta annikki annika anniina anneli hanna hannele heidi johanna joanna katri katriina kaisa kaarina
kyllikki liisa lotta maija minna mirja mirjami riitta ritva raija leila laila eeva eila eija irja irma jaana
jenni niina nina noora nelli milla mira meeri hely outi pia piia päivikki raili ulla vilma emilia iida venla
veera viivi satu-maria maria-helena marleena marjukka tiina terhi teija sari suvi seija salme ansku annu
gabriella giulia chiara francesca martina silvia lucia sofie ingrid astrid frida agnetha anni-frid liv
mathilde mathilda amelia rosalinda esmeralda guantanamera juanita manuela marina natalia nadia tanja
tatjana katjuša katjusha katyusha natalie nathalie aline amy lucille luka prudence rosetta roseanna roseanne
michaela jolie josie kelly ruby-tuesday cherie sharona rosalita gina""".split()
MIEHET = """john johnny johnnie jimmy jim jimi james joe joey jack jackie ben bobby bob billy bill charlie daniel
danny david davy dave eddie eric frank frankie freddie fred george harry henry jeremy kevin leroy mickey mike
michael paul pete peter richard ricky robert ronnie sam sammy stan steve stephen tom tommy tony willie william
arnold alejandro fernando pedro pablo jose josé juan carlos antonio roberto mario marco giovanni diego
romeo vincent victor oscar oliver louis louie leo lee luke matt matthew andy andrew adam alfie alex alexander
anthony arthur austin barry benny brian bruce cecil chris christopher clyde dan dennis dick donald duncan
edward elvis ernie gabriel gary gerry gordon gregory hank howard ian isaac ivan jake jason jeff jerry jesse
jimbo jonathan joshua kenny larry lenny leon lionel marvin matti max maxwell michel moses nathan nelson nick jude joel
nicholas noah norman patrick patrik raymond reuben ringo rocky roger ron roy rudolph rudolf ryan sebastian
simon solomon teddy terry theo tim timothy toby walter wayne zachary amadeus
antti ari arto eero eetu erkki esa esko hannu harri heikki ilkka ismo jaakko jani janne jari jarmo jarno jorma
jouko jouni juha juho jukka jussi kalle kari kauko keijo kimmo lasse lauri markku marko martti matias mauri
mika mikko niko olavi olli paavo pasi pauli pekka pentti petri petteri reijo reino risto roope sakari sami
sampo seppo simo taisto tapani tapio teemu tero timo tommi toni topi tuomas tuomo urho veikko vesa ville
väinö yrjö aarne aleksi eino elias onni-pekka joonas joni juuso kalevi kullervo ilmari joonatan miro oskari
valtteri aatami hermanni kustaa einari santeri aku hessu matias esteri kalervo jalmari hjalmar""".split()
NAISET += ["esteri"]
MIEHET = [x for x in MIEHET if x != "esteri"]

# Koko nimenä ollessaankin sanoja tai muuta kuin etunimiä.
EI_NIMI = set("""armo nemo rio sisko diva aina toy rehab roar red africa venus tähti uno summer mall atlas patience
hope glory precious line peace hunter peaches lazarus sunshine aura america king kukka chase dare wolf princess
innocent valon deep melody genesis destiny cherry loyal chanel vida esperanza crystal ask santo peru will live
ray sun santa bando olive domingo amico charity zaman jasper nieve art odessa pandora veli mies queen amore
cherie fortuna dominicus aika ora sole vita joke reno nana mala sokol tranquillo lupo aita mato mars tea prince
silver mami corona bright rich reine dawn diamante saturno apollo ninja bonita may bent serenity gun blaze unity
destin geno hal rip rue baba ara etna leone dom ambra oceano desiderio aba kara vala visa ansa ainoa ilma solmu
valli basso rauha usko meri sisu eno kana tora grey auvo ata don anti ing till even buck mehr musa naila lava
lamia elle halla runo lauma prosper tunne vilja fani pelle safi nail varo aatos tuuli onni toivo armi lahja satu
aarre urpo laina palma tyyne salah freeman johnson roma gaja wagner castor alla amin amani imma sole ali ai my
mare luna terra sierra malo aja jul vali eros concordia hayati ultimo gaetano jehu augustin nace yani soma
madonna caesar jupiter michelangelo raphael galileo erasmus napoleon hannibal charlemagne cassandra electra
troy athena minerva ulysses aladdin samson delia jesus judas jezebel kullervo edelweiss amaryllis petunia
poppy ivy orion gardenia mille saga solo lilith seamus verona vienna austin houston chelsea melbourne argentina
italia georgia virginia victoria carolina florence paris mercedes dolores pace soledad caridad felicidad remedios
charity honor mario-kart solana bella""".split())
# Nämä ovat silti yleisiä etunimiä, vaikka osuvat yllä olevaan.
EI_NIMI -= {"madonna", "georgia", "virginia", "victoria", "carolina", "kullervo"}

FI_SIJAT = r"(?:n|a|ä|ssa|ssä|sta|stä|an|en|in|un|yn|on|ön|lla|llä|lta|ltä|lle)?"
MAAT_LISAA = """suomi suomen suomessa suomesta suomeen suomea finland englanti englannin england scotland skotlanti
skotlannin wales irlanti irlannin ireland amerikka amerikan amerikassa ameriikka ameriikan america usa ranska ranskan
ranskassa saksa saksan germany ruotsi ruotsin ruotsissa sweden norja norjan tanska tanskan venäjä venäjän russia
viro viron kiina kiinan china japani japanin japan intia intian india italia italian italy espanja espanjan spain
kreikka kreikan greece turkki turkin turkey brasilia brazil meksiko mexico mexican_radio jamaika jamaica kuuba cuba
kanada canada australia argentiina argentina chile peru kolumbia colombia portugali portugal puola poland unkari
itävalta austria sveitsi belgia belgium hollanti holland egypti egypt marokko morocco israel islanti iceland
jamaikan haiti congo kongo nigeria kenya vietnam korea thaimaa thailand nepal tiibet tibet""".split()
MAAT_LISAA = [m for m in MAAT_LISAA if "_" not in m]
MAAT_EI = {"chad", "guinea", "jordan", "mali", "togo", "tonga", "nauru", "oman", "monaco"}
MAAT_EI -= {"monaco"}
KAUP_EI = set("""jos ii soul mary nice como van sakura bar sano bam orange ray police david surprise martin nara nome
salt sanaa drama asti chico saga split nancy pueblo rahat buffalo sarai gori somero rosetta nelson americana aura
aurora victoria eugene gaya independence mobile austin ada asmara kanye lille moshi columbus corona latina lincoln
herne bukan bled yao mascara bender garland allen douglas coro limón norman hamilton beira manta pierre sari leh
amara tete damme itu tsu kure gera tours salé olympia mesa muscat ames tema guri daman tula butte pau simo petra
gary akashi toride mito geta prato oni aba ganja pello paro merced oral ise serra noda bolu paju gent tamale
darwin stanley quincy orly osaki itami kano arar acre charlotte helena regina toda bimbo wells marília essen kut
tyre wau klang aspen perho varkaus luoto torrent hino babol racine ghat ely surat bata gali anand antigua yola
roseau lowell laç colombes odda multia rusko kuki marinka buda derby vladimir larissa pomona kampen soini
lamia sund tirano douma frisco fujimi mandalay_no virginia sanford florence jackson houston madison savannah
providence corrientes callao salto rimini_no kemi_no salla_no sofia lafayette richmond lawrence jericho tombstone
italia washington_no charleston_no medina_no sparta_no allen nassau_no independence surrey fontana newport_no
livingstone arlington marinka shanti maria santa santos palmas guadalupe mendoza paraná leon león van
""".split())
FI_KAUPUNGIT = {
    "helsinki": r"helsin(?:ki|gi|ks)\w*|stadi(?:n|ssa)?", "tampere": r"tamper\w*|manse(?:n|ssa)?",
    "turku": r"turku|turu(?:n|ssa|sta)|turkuun", "oulu": r"oulu\w*", "lahti_": r"lahden|lahdessa|lahteen",
    "rovaniemi": r"rovanie\w*", "kuopio": r"kuopio\w*", "pori": r"porin|porissa|porista", "vaasa": r"vaasa\w*",
    "lontoo": r"lontoo\w*", "pariisi": r"pariisi\w*", "tukholma": r"tukholm\w*", "rooma": r"rooma(?:n|an|ssa|sta)?",
    "moskova": r"moskov\w*", "berliini": r"berliini\w*", "kotka": r"kotkan (?:poi|ruusu)\w*", "kemi": r"kemin",
    "hampuri": r"hampuri(?:n|ssa)?", "viipuri": r"viipuri\w*", "venetsia": r"venetsia\w*",
}

VARIT = (r"red|blue|blues?y|yellow|green|black|white|pink|purple|orange|brown|gr[ae]y|golden|silver|violet|scarlet|"
         r"crimson|turquoise|indigo|beige|"
         r"punai\w*|puna|punan|punaruusu\w*|sinine\w*|sinis\w*|sinitaiva\w*|sinivalk\w*|sininen|keltai\w*|keltain\w*|"
         r"vihre\w*|musta|mustan|mustaa|mustat|mustien|mustalla|mustassa|valk(?:ea|oi)\w*|valko\w+|harmaa\w*|ruskea\w*|"
         r"violet\w*|oranssi\w*|pinkki\w*|turkoosi\w*|kultainen|kultaiset|kultaisen|hopeinen|hopeiset|"
         r"röd|blå|svart|vit|grön")
LUKUSANAT = (r"one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|"
             r"seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|"
             r"million|billion|zero|"
             r"yksi|yhden|kaksi|kahden|kolme|kolmen|neljä|neljän|viisi|viiden|kuusi|kuuden|seitsemän|kahdeksan|"
             r"yhdeksän|kymmenen|yksitoista|kaksitoista|kaks|viis|kuus|sata|sadan|tuhat|tuhannen|miljoona\w*|nolla|"
             r"\w+toista|\w+kymmentä|uno|dos|tres|un|deux|trois|zwei|drei")
LUKUSANAT = LUKUSANAT.replace("|uno|dos|tres|un|deux|trois|zwei|drei", "|uno|dos|tres|deux|trois|zwei|drei")
LUKUSANAT = LUKUSANAT.replace(r"|\w+toista|", "|kolmetoista|neljätoista|viisitoista|kuusitoista|seitsemäntoista|"
                              "kahdeksantoista|yhdeksäntoista|").replace(r"\w+kymmentä|", r"\w+kymmentä|kaksikymmen\w*|")

# tagi -> säännöllinen lauseke nimen pieniin kirjaimiin (ä ja ö säilyvät)
SANAT = {
    "rakkaus": r"rakkau(?:s|d|t)",
    "love": r"\blov(?:e|es|ed|er|ers|in|ing)\b|\blovin'|\blove(?:song|sick|fool|ly|r)\w*|\b\w+love\b(?<!glove)(?<!clove)",
    "yo": r"(?<![^\W\d_])yö|yö(?![^\W\d_])(?<!työ)(?<!lyö)(?<!hyö)(?:(?<!syö)|(?<=ysyö)|(?<=usyö))|"
          r"(?:kesä|talvi|juhannus|syys|kevät|joulu|keski|sydän)yö",
    "night": r"(?<!k)night|\bnite\b|\btonite\b",
    "sydan": r"sydä[mn]",
    "heart": r"heart(?!h)",
    "kesa": r"(?<!kes)kesä(?!ken)|\bkesä",
    "summer": r"\bsummer|midsummer|indian summer",
    "tanssi": r"tanss|\bdanc(?:e|es|ed|er|ers|in|ing)\b|\bdancin'|\bdance(?:floor|hall)",
    "aurinko": r"aurin[kg]|\bsun\b|\bsun(?:shine|rise|set|ny|light|-kissed)|\bsun's\b",
    "kuu": r"(?<![^\W\d_])(?:kuu|kuun|kuuta|kuussa|kuuhun|kuulla|kuulle|kuulta)(?![^\W\d_])|kuutam|kuunsilta|"
           r"kuunvalo|\bmoon(?:s|light|shadow|lit|dance)?\b|täysikuu",
    "tahti": r"tähti|tähte|tähde[nt]|\bstars?\b|\bstar(?:light|man|dust|ship|boy|girl)\b",
    "taivas": r"taivas|taivaa|taivaisiin|\bsky\b|\bskies\b|\bskyfall|\bheaven",
    "meri": r"(?<![^\W\d_])(?:meri|meren|merta|merellä|merelle|mereen|merestä|meressä|meret)(?![^\W\d_])|\bsea\b|\bocean|merimie",
    "sade": r"\bsade(?!ness)|\bsatee|\brain(?:s|y|drops?)?\b|\brain(?:in|ing)\b|sateen|sadepisar",
    "tytto": r"tyttö|tytö|likka|\bgirls?\b|\bgirlfriend|\bgirl's\b",
    "poika": r"(?<![^\W\d_])(?:poika|pojan|pojat|poikaa|poikien|poikani)|poika(?![^\W\d_])|pojat(?![^\W\d_])|\bboys?\b|\bboyfriend|\bboy's\b",
    "baby": r"\bbab(?:y|ies|e|y's)\b",
    "maailma": r"maailm|\bworld",
    "koti": r"(?<![^\W\d_])(?:koti|kotiin|kotona|kotoa|kodin)(?![^\W\d_])|koti(?:maa|ssa|tie|seutu|in\b)|\bhome(?:town|sick)?\b",
    "elama": r"elämä|elämän|\blife\b|\blife's\b",
    "tuli": r"\bfire|\bburn(?:s|ed|ing|in)?\b|liekk|liekei",
    "dream": r"\bdream|(?<![^\W\d_])(?:unelm\w*)|haave",
    "rock": r"\brock(?:'n'roll|n'roll|abilly|er|in|in')?\b|rock ?'?n'? ?roll|\brokki\w*",
    "elain": r"\b(?:dog|dogs|cat|cats|bird|birds|wolf|wolves|lion|lions|tiger|tigers|horse|horses|bear|bears|snake|"
             r"fish|butterfly|butterflies|monkey|elephant|eagle|dove|duck|fox|rabbit|frog|shark|spider|crocodile|"
             r"koira|koiran|koirat|kissa|kissan|kissat|lintu|linnun|linnut|susi|suden|sudet|leijona\w*|tiikeri\w*|"
             r"hevonen|hevosen|hevoset|heppa|karhu|karhun|kala|kalat|perhonen|perhosen|perhoset|apina\w*|norsu\w*|"
             r"kotka|joutsen\w*|kettu|ketun|jänis|pupu|sammakko|hiiri|lehmä\w*|possu|kukko|varis|pääskynen|peura|"
             r"hirvi|poro|kurki|käki|satakieli|peipponen)\b",
    "viikonpaiva": r"\b(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)s?\b|maanantai|tiistai|keskiviik|"
                   r"torstai|perjantai|lauantai|sunnuntai",
    "vari": r"\b(?:" + VARIT + r")\b",
    "numero": r"\b(?:" + LUKUSANAT + r")\b",
}
SANAT = {k: re.compile(v) for k, v in SANAT.items()}
NUMERO_EI = re.compile(r"\b(?:pt|part|vol|no|op|act|bwv|wwv|k|rv|d|hob|osa|nro|kv)\.? ?\d+|"
                       r"\b(?:remaster\w*|live in|live at)\b.*\d{4}|[a-zäö]\d+[a-z]*\b(?<!u2)", re.I)
SANAKIRJA = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*")
# Klassisen musiikin osat yms. eivät ole biisivastauksia numerokysymykseen.
KLASSINEN = re.compile(r"\b(?:op\.|bwv|concerto|sonata|symphony|sinfonia|variations?|quartet|hob\.|k\.\s?\d|act [ivx\d]|"
                       r"allegro|adagio|andante)", re.I)


def nimilistat():
    f, m = {}, {}
    for d, qid in ((f, "Q11879590"), (m, "Q12308941")):
        for x, s in wd_nimet(qid):
            d[x.lower()] = max(s, d.get(x.lower(), 0))
    return f, m


def paikkalistat():
    kaup = {x.lower() for x, _ in wd_kaupungit()} - KAUP_EI
    maat = ({x.lower() for x, _ in wd_maat()} | set(MAAT_LISAA)) - MAAT_EI
    return {k for k in kaup if len(k) > 2}, maat


def fraasit(sanat, joukko, pituus=3):
    return any(" ".join(sanat[i:i + k]) in joukko
               for k in range(1, pituus + 1) for i in range(len(sanat) - k + 1))


# "sun" on suomeksi "sinun" ja "anna" on verbi: nämä lasketaan vain muunkielisissä nimissä.
SUOMEA = re.compile(r"[äö]|\b(?:mä|sä|mun|oot|oon|on|ei|en|et|ja|kun|jos|mut|vaan|niin|kanssa|kaa|luo|luokse|takii|takia|"
                    r"vuoksi|mies|muija\w*|kaikki|taas|vielä|olla|ollaan|tahdon|haluun|meen|mennä|mulle|sulle|mua|sua|"
                    r"oma|vain|kuin|se|nyt)\b")
ENGLANTIA = re.compile(r"\b(?:the|a|an|of|in|my|you|your|here|black|is|to|and|on the|rising|sleeping|midnight|no|"
                       r"goes|will|shines?|down|up|king|island|city|red|day|summer|winter|ain't|don't|i)\b")


def suomenkielinen(t, suomi):
    if SUOMEA.search(t):
        return True
    return suomi and t != "sun" and not ENGLANTIA.search(t)


def tagit(nimi, F, M, kaup, maat, fikaup, suomi=False):
    t = nimi.lower()
    fin = suomenkielinen(t, suomi)
    haku = re.sub(r"\bsun\b", " ", t) if fin else t
    tulos = {tag for tag, re_ in SANAT.items() if tag != "numero" and re_.search(haku)}
    puh = NUMERO_EI.sub(" ", t)
    if not KLASSINEN.search(t) and (re.search(r"\d", puh) or SANAT["numero"].search(puh)):
        tulos.add("numero")
    w = SANAKIRJA.findall(t)
    if fin and len(w) > 1:
        w = [x if x != "anna" or (i and w[i - 1] in NAISET_S | {"ja"}) else "_" for i, x in enumerate(w)]
    koko = " ".join(w)
    for tag, lista, muu, wl in (("naisennimi", F, M, NAISET_S), ("miehennimi", M, F, MIEHET_S)):
        if any(x in wl and (i == 0 or w[i - 1] not in ("san", "santa", "saint", "st", "los", "las"))
               for i, x in enumerate(w) if not (x == "lotta" and i and w[i - 1] in ("a", "whole"))):
            tulos.add(tag)
        elif (t.strip(" !?.") in lista and koko not in EI_NIMI and koko not in NAISET_S | MIEHET_S
              and lista[t.strip(" !?.")] >= muu.get(t.strip(" !?."), 0)):
            tulos.add(tag)
    if fraasit(w, kaup) or fikaup.search(t):
        tulos.add("kaupunki")
    if fraasit(w, maat):
        tulos.add("maa")
    if "helsin" in t:
        tulos.add("helsinki")
    return tulos


NAISET_S, MIEHET_S = set(NAISET), set(MIEHET)

KYSYMYKSET = [
    ("rakkaus", "Nimeä biisi, jonka nimessä on sana rakkaus"),
    ("love", "Nimeä biisi, jonka nimessä on sana love"),
    ("yo", "Nimeä biisi, jonka nimessä on sana yö"),
    ("night", "Nimeä biisi, jonka nimessä on sana night"),
    ("sydan", "Nimeä biisi, jonka nimessä on sana sydän"),
    ("heart", "Nimeä biisi, jonka nimessä on sana heart"),
    ("kesa", "Nimeä biisi, jonka nimessä on sana kesä"),
    ("summer", "Nimeä biisi, jonka nimessä on sana summer"),
    ("tanssi", "Nimeä biisi, jonka nimessä on tanssi tai dance"),
    ("naisennimi", "Nimeä biisi, jonka nimessä on naisen nimi"),
    ("miehennimi", "Nimeä biisi, jonka nimessä on miehen nimi"),
    ("kaupunki", "Nimeä biisi, jonka nimessä on kaupungin nimi"),
    ("maa", "Nimeä biisi, jonka nimessä on maan nimi"),
    ("vari", "Nimeä biisi, jonka nimessä on väri"),
    ("numero", "Nimeä biisi, jonka nimessä on numero"),
    ("elain", "Nimeä biisi, jonka nimessä on eläin"),
    ("viikonpaiva", "Nimeä biisi, jonka nimessä on viikonpäivä"),
    ("aurinko", "Nimeä biisi, jonka nimessä on aurinko tai sun"),
    ("kuu", "Nimeä biisi, jonka nimessä on kuu tai moon"),
    ("tahti", "Nimeä biisi, jonka nimessä on tähti tai star"),
    ("taivas", "Nimeä biisi, jonka nimessä on taivas, sky tai heaven"),
    ("sade", "Nimeä biisi, jonka nimessä on sade tai rain"),
    ("meri", "Nimeä biisi, jonka nimessä on meri, sea tai ocean"),
    ("tuli", "Nimeä biisi, jonka nimessä on liekki, fire tai burn"),
    ("tytto", "Nimeä biisi, jonka nimessä on tyttö tai girl"),
    ("poika", "Nimeä biisi, jonka nimessä on poika tai boy"),
    ("baby", "Nimeä biisi, jonka nimessä on sana baby"),
    ("maailma", "Nimeä biisi, jonka nimessä on maailma tai world"),
    ("elama", "Nimeä biisi, jonka nimessä on elämä tai life"),
    ("koti", "Nimeä biisi, jonka nimessä on koti tai home"),
    ("dream", "Nimeä biisi, jonka nimessä on unelma, haave tai dream"),
    ("rock", "Nimeä biisi, jonka nimessä on sana rock"),
    ("helsinki", "Nimeä biisi, jonka nimessä on sana Helsinki"),
]

# Käsin korjattu suosio: mitä suomalainen keksii ensin (nimi normalisoituna).
NOSTOT = {nrm(k): v for k, v in {
    "All You Need Is Love": 150, "I Will Always Love You": 140, "Love Me Do": 100, "Crazy in Love": 95,
    "Can't Help Falling in Love": 110, "Somebody to Love": 100, "I Just Called to Say I Love You": 90,
    "Summer of '69": 150, "Summertime": 110, "Summertime Sadness": 130, "Cruel Summer": 100,
    "Dancing Queen": 160, "Just Dance": 95, "Let's Dance": 90, "Dance Monkey": 110, "Dancing in the Dark": 90,
    "Jolene": 140, "Billie Jean": 160, "Roxanne": 120, "Michelle": 95, "Layla": 90, "Angie": 90, "Sweet Caroline": 140,
    "Hey Jude": 150, "Johnny B. Goode": 110, "Hit the Road Jack": 90, "Daniel": 60, "Vincent": 50,
    "London Calling": 110, "Englishman in New York": 100, "Barcelona": 80, "Viva Las Vegas": 80,
    "New York, New York": 90, "Born in the U.S.A.": 100, "Africa": 110,
    "Yellow Submarine": 140, "Paint It Black": 110, "Purple Rain": 140, "Yellow": 100, "Back in Black": 120,
    "One": 80, "7 Rings": 75, "99 Luftballons": 100, "Summer Wine": 80,
    "Eye of the Tiger": 140, "Black Dog": 60, "The Lion Sleeps Tonight": 95,
    "Friday": 100, "Blue Monday": 90, "Sunday Bloody Sunday": 100, "Friday I'm in Love": 90,
    "Here Comes the Sun": 140, "The House of the Rising Sun": 100,
    "Fly Me to the Moon": 120, "Moonlight Shadow": 90, "A Sky Full of Stars": 110, "Counting Stars": 110,
    "Stairway to Heaven": 140, "Knockin' on Heaven's Door": 130, "Tears in Heaven": 120,
    "It's Raining Men": 110, "November Rain": 130, "Set Fire to the Rain": 100, "Light My Fire": 90,
    "Barbie Girl": 160, "I Kissed a Girl": 100, "Girls Just Want to Have Fun": 120,
    "...Baby One More Time": 160, "Baby": 110, "Heal the World": 100, "What a Wonderful World": 140,
    "It's My Life": 140, "Take Me Home, Country Roads": 130, "Sweet Dreams (Are Made of This)": 110,
    "We Will Rock You": 160, "Hard Rock Hallelujah": 140, "My Heart Will Go On": 160,
    "Total Eclipse of the Heart": 120, "Last Friday Night (T.G.I.F.)": 80,
    "Satumaa": 80, "Hopeinen kuu": 100, "Syyspihlajan alla": 40,
}.items()}


def main():
    F, M = nimilistat()
    kaup, maat = paikkalistat()
    fikaup = re.compile(r"(?<![^\W\d_])(?:" + "|".join(FI_KAUPUNGIT.values()) + r")(?![^\W\d_])")
    rivit = []
    for k, d in keraa().items():
        t = tagit(d["n"], F, M, kaup, maat, fikaup, d["suomi"])
        if not t:
            continue
        s = NOSTOT.get(k, d["s"])
        r = {"n": d["n"], "s": round(s, 1), "t": sorted(t)}
        if d["a"]:
            r["a"] = sorted(d["a"])[:5]
        rivit.append(r)
    rivit.sort(key=lambda r: (-r["s"], r["n"]))
    ulos = {
        "aihe": "biisinimet",
        "lahteet": ["Wikidata SPARQL (singlet, laulut, sävellykset; etunimet, maat, kaupungit)",
                    "HittiSpotin katalogi.json", "data/itunes-biisit.json ja albumibiisit.json",
                    "muiden keruiden biisit-suomi.json ja biisit-maailma.json"],
        "listat": {"nimet-biisit": rivit},
        "kysymykset": [{"id": "nimet-" + tag, "k": k, "l": "nimet-biisit", "p": "biisit",
                        "e": {"t": [[tag]]}, "vajaa": True} for tag, k in KYSYMYKSET],
    }
    with open(ULOS, "w") as fh:
        json.dump(ulos, fh, ensure_ascii=False, separators=(",", ":"))
    for tag, _ in KYSYMYKSET:
        x = [r for r in rivit if tag in r["t"]]
        print(f"{tag} {len(x)}: " + " | ".join(r["n"] for r in x[:30]))
    print(len(rivit), "riviä", os.path.getsize(ULOS))


if __name__ == "__main__":
    main()
