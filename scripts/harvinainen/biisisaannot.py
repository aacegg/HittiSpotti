#!/usr/bin/env python3
"""Biisin nimestä pääteltävät kysymykset kattaviksi säännöillä.

    import biisisaannot
    biisisaannot.taydenna(LISTAT, K, nrm)        # tee_peli.py kutsuu
    biisisaannot.kelpaa("nimet-kesa", "Kesäyö", "fi")
    python3 biisisaannot.py [kysymys-regex]      # testi pelin kopiolla, raportti

Kun biisi lisätään mille tahansa yleiselle biisilistalle, taydenna() lisää sen
myös jokaiseen kysymykseen, jonka ehto näkyy nimestä ("nimessä on kesä",
"alkaa K-kirjaimella", "kaksi sanaa"). Säännöt ovat sanakohtaisia ja
kielittäin: "sun" on suomeksi sinun ja englanniksi aurinko. Nimen kieli
tunnistetaan pelin omista kielitageista opituilla sanoilla (Kieli).
Kysymykset, joita ei voi päätellä nimestä varmasti (satuhahmo, tunne),
puuttuvat tarkoituksella. Mieluummin jää biisi pois kuin tulee väärä.
"""
import bisect, gc, json, math, re, sys, unicodedata
from collections import Counter, defaultdict
from pathlib import Path

TASSA = Path(__file__).resolve().parent
KARKI = 60      # automaattinen lisäys ei nouse näin monen tunnetuimman joukkoon

# ---------------------------------------------------------------- nimen siivous
VERSIO = re.compile(
    r"[(\[{][^)\]}]*\b(alt|tk\d?|bonus|show|versio\w*|version|mix|remix\w*|rmx|live|edit|demo|take \d+|karaoke|instrumental\w*|acoustic|akustinen|remaster\w*|mono|stereo|"
    r"\w*mix|mixed|edition|speech|rehearsals?|introduction|outtakes?|overdubs?|takes?|alternate|alternative|arr|arranged|recorded|recording|re-?recorded|mash-?up|mock-?up|reimagined|ringtone|"
    r"broadcast|interview|a cappella|acappella|style of|demos?|stripped|rework|ep ?\d*|tv size|excerpt|studio|remode|originals?|cut|sequel|virsi|backing track|slideshow|anniversary|duet|dúo|trailer|end title|"
    r"feat|ft|with|from|theme|bonus|encore|radio|single|album|original|originaali|unplugged|reprise|session\w*|medley|vain elämää|"
    r"cover|kappale|laulu|song|dub|explicit|clean|extended|interlude|intro|outro|skit|orchestral|sped up|slowed|soundtrack|suomeksi|en español|\d{4})\b"
    r"|\b(karaoke|remix|remaster\w*|medley|potpuri|megamix|unplugged|instrumental|sinfonia|symphony|sonata|concerto|op\.|bwv|allegro|andante|adagio|feat\.?|ft\.)(?!\w)"
    r"|\blive (at|in|from|on|\d)|\b(radio|club|dance|single|album|extended) (edit|mix|version)\b"
    r"|\s[-–—]\s|[–—/;:\[\]\"“”„]|\w[–—]|,$|^\W*$|\b(part|pt|pts|vol|act|scene|chapter|kohtaus|osa|movement)\b\.? ?[\divx]+\b|\btake \d|#\d|\s[+=]\s|\bmix$|\bvirsi \d|\b(advertisement|commercial|introduction of|speech \d|mash-up|medley|duet with|interview with|recording|outtakes?|ringtone|edition)\b"
    r"|^(?![('¡¿.]?[^\W_])|\S 20(?!00)\d\d$|\S \S+ 1[5-9]\d\d$|-passion \d|, (d|k|kv|rv|hwv|hob|wq|h)\.? ?\d|[a-zäö]{3}\d$|\bft\b|\bsong\)$|\S [1-9]$|\b(I{2,3}|IV|VI{1,3})$", re.I)
RUMA = re.compile(r"n\W*i\W*g\W*g|\bfagg?ot", re.I)
SANA = re.compile(r"[^\W_]+(?:'[^\W_]+)*")
SULUT = re.compile(r"\([^)]*\)?")


def siisti(n):
    return re.sub(r"\s+", " ", re.sub(r"[’‘`´ʼ]", "'", n)).strip()


def kunnossa(n):
    """Kelpaako nimi lisättäväksi: ei versioita, sulkeita auki eikä muuta kirjaimistoa."""
    if len(n) > 60 or VERSIO.search(n) or RUMA.search(n) or n.count("(") != n.count(")"):
        return False
    if n[0].islower() and n.count(" ") > 2:       # elokuvalistoilla on lauseita, jotka eivät ole laulujen nimiä
        return False
    return all(ord(c) < 0x250 or c in "’‘…–" for c in n)


# ---------------------------------------------------------------- kieli
# Sanat, jotka paljastavat muun kielen kuin suomen tai englannin.
VIERAS = set("""el la los las un una uno unos y que de del al mi tu te se su por para con sin no-es es esta soy eres quiero amor corazon corazón vida noche
le les des du je juste sur sans avec chez t'aime moi toi est et une mon ma mes ton ta sur dans pour pas ne qui c'est j'ai l'amour l'homme amour avec
il lo gli di da che non per io sei sono ti mio mia amore cuore una nel della vita ragazza
der die das ein eine und ich du dich mir mich nicht ist im zum auf mit wir liebe wenn wo von
det den en ett och jag du är på som när för med inte min mitt din ditt vi om till av var har kan ska en-gång natt kärlek
og jeg ikke er mig dig til af een het van ik je niet voor met mijn jij liefde
não uma meu minha você é o os da na nos eu
no wo ga wa ni boku kimi koi yume hana kokoro watashi ai sakura namida sora kaze anata
kom dichterbij pea meeles
bir ve ben sen aşk seni beni ya nie jest się mi na ja ty""".split())
HINDI = set("""hai hain ka ki kya mera meri mere dil tere tera teri pyar pyaar aaja bhi nahin nahi tum aur yeh ye zara naa na jaane jaana mein keh raha rahe uska uske bahut jab kab
kahan ishq sajna sajan sanam yaar baaja baja bole bhagwan jitne koi kuch kaise aaj gaya gaye chalo wale wali diwana deewana seesa kaiga nuku banto baat neend lagi""".split())
VAHVA_EN = set("""the of and to in is on you your my me it for with i i'm don't be all we are that this what when how love a can't like just from up down out by at not
do get got go so if one never she he her his they our was have has will more gonna wanna ain't it's you're""".split())
VAHVA_FI = set("""on ja ei en se kun mä sä sun mun oon oot niin vain vaan sua mua minä sinä minun sinun kuin jos mitä mikä olen olet ole oli että tää tämä
älä yö nyt kanssa hän me te ne nää aina sen sille mulle sulle mulla sulla ilman kaikki joka""".split())
VIERAAT_KIRJAIMET = re.compile(r"[åñçßøæœãõşğıłżźćńęąčšžřůěőűțșăāēīōūëïîôûâêàèìòùáíóúüýé¿¡]")


class Kieli:
    """Naiivi Bayes sanoista: fi, en, muu. Opetetaan pelin omista listoista."""

    def __init__(self, opetus):
        self.n = {k: Counter() for k in ("fi", "en", "muu")}
        for k, nimet in opetus.items():
            for n in nimet:
                self.n[k].update(SANA.findall(siisti(n).lower()))
        self.v = {k: sum(c.values()) + 1 for k, c in self.n.items()}
        self.muisti = {}

    def paino(self, w):
        p = self.muisti.get(w)
        if p is None:
            x = {k: (c[w] + 0.3) / (self.v[k] + 30000) for k, c in self.n.items()}
            if not any(c[w] for c in self.n.values()):
                x = dict.fromkeys(x, 1.0)       # tuntematon sana: vain kirjoitusasu ratkaisee
            if w in VAHVA_EN and w not in VIERAS:
                x["en"] *= 3
            if w in VAHVA_FI and w not in VAHVA_EN:
                x["fi"] *= 3
            if w in VIERAS and w not in VAHVA_EN and w not in VAHVA_FI:
                x["muu"] *= 15
            if re.search(r"[äö]", w):
                x["en"] *= 0.01
            if VIERAAT_KIRJAIMET.search(w):
                x["en"] *= 0.05
                x["fi"] *= 0.05
            if re.search(r"(.)\1.*(.)\2|[aouäöyie]{2}[^aeiouyäö]+(aa|ää|ee|en|in|an|än)$|nen$|ssa$|ssä$|lla$|llä$", w):
                x["en"] *= 0.4
                x["fi"] *= 1.5
            if re.search(r"[wxqcz]|th|sh|^[bdfg]|'", w):
                x["fi"] *= 0.4
            p = self.muisti[w] = {k: math.log(y) for k, y in x.items()}
        return p

    def __call__(self, sanat, maa="", tagit=()):
        """Todennäköisin kieli; maa = "fi"/"ulk"/"", tagit listan kielitageista."""
        s = {"fi": 0.0, "en": 0.0, "muu": -0.7}
        if maa == "fi":
            s["fi"] += 1.5
        elif maa == "ulk":
            s["fi"] -= 5
        for k in tagit:
            s[k] += 4
        if maa != "fi" and "fi" not in tagit and len(sanat) > 1 and sum(w in HINDI for w in sanat) >= (1 if len(sanat) < 4 else 2):
            return "muu"
        for w in sanat:
            for k, p in self.paino(w).items():
                s[k] += p
        paras = max(s, key=s.get)
        # Epävarma nimi ei saa kieltä, jolloin vain kielestä riippumattomat säännöt pätevät.
        toka = max(v for k, v in s.items() if k != paras)
        return paras if s[paras] - toka > (0.4 if len(sanat) > 1 else 0.9) else "?"


class Biisi:
    """Biisin nimi säännöille: .p = pieninä, .sanat = [(sana, kieli)], .fi/.ulk = artistin maa."""
    __slots__ = ("nimi", "p", "sanat", "fi", "ulk", "kielet", "ydin", "alku", "listat", "maa")

    def __init__(self, nimi, fi=False, ulk=False, tunnista=None, tagit=(), maa="", listat=()):
        self.nimi, self.fi, self.ulk = nimi, fi, ulk
        # Pääasiallinen maa, kun samannimisiä on sekä suomalaisilla että ulkomaisilla.
        self.maa, self.listat = maa or ("fi" if fi and not ulk else "ulk" if ulk and not fi else ""), listat
        self.p = siisti(nimi).lower()
        self.ydin = re.sub(r"\s+", " ", SULUT.sub(" ", self.p)).strip()
        self.alku = _ilman_tarkkeita(self.p)
        maa = "fi" if fi and not ulk else "ulk" if ulk and not fi else ""
        osat = [re.sub(r"\b([^\W_])\.(?=[^\W_]\b)", r"\1", x) for x in re.split(r"[()]", self.p) if SANA.search(x)]
        self.sanat, self.kielet = [], []
        for o in osat:
            w = SANA.findall(o)
            # Sulkeissa on usein toinen kieli ("Rekkakuski (Truck Driving Man)"): tagi koskee vain alkua.
            k = tunnista(w, maa if o is osat[0] else "", tagit if o is osat[0] else ()) if tunnista else (tagit[0] if tagit else "fi" if maa == "fi" else "en")
            self.kielet.append(k)
            self.sanat += [(x, k) for x in w]


# ---------------------------------------------------------------- sanasäännöt
# s(kysymys, fi=, en=, kaikki=, ei=): sana kelpaa, jos se täsmää kokonaan oman kielensä
# lausekkeeseen; "kaikki" ei riipu kielestä. ei = lauseke koko nimelle (pienin kirjaimin).
# lause = {kieli: lauseke koko nimelle} monisanaisille ehdoille. maa = "fi"/"ulk" rajaa.
SANASAANNOT = {}


def _vaihtoehdot(x):
    """Lausekkeen ylimmän tason |-osat."""
    osat, syvyys, alku, i = [], 0, 0, 0
    while i < len(x):
        c = x[i]
        if c == "\\":
            i += 1
        elif c in "([":
            syvyys += 1
        elif c in ")]":
            syvyys -= 1
        elif c == "|" and not syvyys:
            osat.append(x[alku:i])
            alku = i + 1
        i += 1
    return osat + [x[alku:]]


def _alkukirjaimet(o):
    """Merkit, joilla osa voi alkaa, tai {"*"}, jos sitä ei näe suoraan."""
    if o[:3] == "(?:":
        syvyys = 0
        for i, c in enumerate(o):
            syvyys += (c == "(") - (c == ")")
            if not syvyys:
                break
        if o[i + 1:i + 2] not in ("?", "*"):
            return set().union(*(_alkukirjaimet(v) for v in _vaihtoehdot(o[3:i])))
    return {o[0]} if o and o[0].isalnum() and o[1:2] not in ("?", "*") else {"*"}


class Sanat:
    """Sanalauseke, joka kokeilee vain sanan alkukirjaimella alkavia vaihtoehtoja."""

    def __init__(self, x):
        ryhmat = defaultdict(list)
        for o in _vaihtoehdot(re.sub(r"\s*\n\s*", "", x)):
            for c in _alkukirjaimet(o):
                ryhmat[c].append(o)
        self.r = {c: re.compile("(?:" + "|".join(ryhmat[c] + (ryhmat["*"] if c != "*" and "*" in ryhmat else [])) + r")\Z") for c in list(ryhmat)}
        self.muut = self.r.get("*")

    def match(self, w):
        r = self.r.get(w[0], self.muut)
        return r is not None and r.match(w) is not None


def s(kid, fi=None, en=None, kaikki=None, ei=None, lause=None, maa=None):
    c = lambda x: Sanat(x) if x else None
    SANASAANNOT[kid] = {"fi": c(fi), "en": c(en), "kaikki": c(kaikki), "ei": re.compile(ei) if ei else None,
                        "lause": {k: re.compile(v) for k, v in (lause or {}).items()}, "maa": maa}


SIJA = r"(?:n|a|ä|t|ssa|ssä|sta|stä|lla|llä|lle|lta|ltä|ni|si|ksi|na|nä)?"
VIINAT = (r"viina\w*|viini|viinin|viiniä|viinit|viinistä|punavii\w*|valkoviin\w*|kalja|kaljaa|kaljan|kaljat|kaljaa?\w*|olut|oluen|oluet|olutta|kossu\w*|siideri\w*|"
          r"lonkero\w*|samppanja\w*|shampanja\w*|konjakki\w*|konjakin|viski|viskiä|viskin|vodka\w*|pontikka\w*|pontikan|skumppa\w*|sahti|sahtia|jallu\w*|rommi|rommia|drinkki\w*|"
          r"booli|boolia|likööri\w*")
DRINKIT = (r"whiske?y|whiskeys|wine|beer|beers|vodka|rum|gin|tequila|champagne|bourbon|cocktails?|cognac|martini|mojito|booze|moonshine")
KOIRA = r"koira(?:n|t|a|lle|sta|ni|nsa|nne)?|koirat|koiria|koirien|koiranpentu\w*|koiranpen\w*"
KISSA = r"kissa(?:n|t|a|lle|sta|ni)?|kissoja|kissojen|kissat"
LINTU = r"lintu|lintua|lintuja|lintujen|linnun|linnut|linnuille|linnuksi|lintunen|lintuset|lintuseni|linnunrata|linnunradan|linnunradalla|lintuseni|muuttolinnut|muuttolintu|pikkulintu|pikkulinnut"
BIRD = r"birds?|bird's|birdie|birdland|birdman|(?:black|mocking|song|humming|free|love|jail|blue|red|fire|lady|thunder|jay|yard)birds?"
ARKI_EN = r"(?:mon|tues|wednes|thurs|fri|satur|sun)day"
MIES_FI = r"mies|miehe\w*|miest\w*|miehi\w*|(?!yks|(?:com|ho|huo)mies\Z)\w+mies"
NIMI_MIES = r"""john|jack|bob|johnny|johnnie|jimmy|jim|jimi|james|joe|joey|billy|charlie|daniel|danny|david|davy|dave|eddie|eric|frankie|freddie|george|
harry|henry|jeremy|kevin|leroy|mickey|michael|paul|pete|peter|richard|ricky|robert|ronnie|sammy|stevie|steven|stephen|tommy|tony|willie|william|arnold|
alejandro|fernando|pedro|pablo|juan|carlos|antonio|roberto|giovanni|diego|romeo|vincent|oscar|oliver|louie|luke|matthew|andrew|anthony|arthur|benny|brian|bruce|
christopher|donald|duncan|edward|elvis|gary|gordon|gregory|howard|isaac|jason|jeff|jerry|jesse|jonathan|joshua|kenny|larry|lenny|marvin|nathan|jude|nicholas|
norman|patrick|raymond|roger|rudolph|ryan|sebastian|simon|solomon|teddy|timothy|walter|adam|alexander|andy|bobby|jackie|joseph|martin|thomas|tom|joe's|johnny's|jimmy's"""
NIMI_NAINEN = r"""roxanne|jolene|lola|michelle|angie|layla|peggy|julia|suzanne|lucille|donna|rosanna|caroline|cecilia|valerie|diana|gloria|mandy|maria|annie|anne|
eleanor|sara|sarah|laura|linda|lucy|alice|amanda|jenny|jennie|jane|mary|marianne|martha|molly|rita|rosie|rhiannon|emily|emma|eileen|elise|elisa|elizabeth|betty|sally|susie|susan|
suzy|sheila|barbara|bernadette|britney|christine|cindy|claudia|dinah|delilah|helen|helena|irene|isabella|isabel|janie|janet|jessica|jessie|joanna|
josephine|juliet|julie|kate|katie|kathleen|kylie|lisa|liza|louise|lulu|madeleine|maggie|matilda|margaret|marilyn|melissa|monica|nancy|natalie|natasha|ophelia|olivia|pamela|patricia|
paula|penelope|rachel|ramona|rebecca|roberta|rosalie|rosemary|sandra|samantha|sophie|sofia|stephanie|sylvia|tammy|tracy|tina|valentina|veronica|wendy|yolanda|amelie|clementine|
guantanamera|roseanna|gina|billie|mary's|maria's"""
MIEHET_FI = r"""antti|eero|eetu|erkki|esko|hannu|harri|heikki|ilkka|jaakko|janne|jari|jarmo|jorma|jouko|jouni|juha|juhani|jukka|jussi|kalle|kauko|keijo|kimmo|lasse|lauri|markku|marko|
martti|mauri|mikko|olli|paavo|pasi|pauli|pekka|pentti|petri|petteri|reijo|reino|risto|sakari|seppo|tapani|tapio|teemu|tero|timo|tommi|topi|tuomas|tuomo|veikko|ville|väinö|yrjö|aarne|
aleksi|elias|joonas|kalevi|kullervo|ilmari|oskari|aatami|hermanni|kustaa|einari|matti|juhana|nikke|jonne|niilo|arvi|eemeli|vilho|taavetti|teuvo|raimo|jorge"""
NAISET_FI = r"""sanni|siiri|sirpa|sirkka|kirsi|kirsti|pirjo|tarja|tuula|maarit|marjatta|annikki|annika|anniina|anneli|hannele|heidi|johanna|katri|katriina|kaarina|kyllikki|liisa|
liisi|lotta|maija|minna|mirja|riitta|raija|leila|laila|eeva|eila|eija|irja|irma|jaana|jenni|niina|noora|nelli|milla|outi|päivikki|raili|ulla|vilma|emilia|iida|venla|veera|marleena|tiina|terhi|
sari|suvi-tuuli|seija|salme|annu|maija-liisa|kaisa|elina|susanna|marketta|kerttu|lyyti|reetta|hilma|hilda|elli|leena|kaija|sylvi|sirkku|amalia|amanda|loviisa|helena|maria|marjaana"""
NIMISIJA = lambda x: "(?:" + re.sub(r"\s", "", x) + ")(?:n|lle|a|ä|ni)?"
KAUPUNGIT = r"""london|paris|berlin|moscow|tokyo|chicago|boston|philadelphia|detroit|dallas|houston|memphis|nashville|amsterdam|barcelona|madrid|vienna|budapest|istanbul|liverpool|manchester|
birmingham|dublin|belfast|glasgow|miami|seattle|atlanta|baltimore|cincinnati|pittsburgh|tulsa|denver|hollywood|brooklyn|stockholm|copenhagen|oslo|reykjavik|warsaw|prague|
bangkok|singapore|shanghai|beirut|baghdad|havana|casablanca|marrakesh|kingston|montreal|toronto|vancouver|sydney|jerusalem|bethlehem|napoli|milano|roma|lisboa|hiroshima|nagasaki|
leningrad|moskau|hamburg|münchen|köln|rio|vegas|helsinki|tallinn"""
KAUPUNGIT_FI = r"""helsin[kg]\w*|tamper(?:e|een|eella|eelle|eelta)|turku|turussa|turun|turkuun|oulu|oulun|oulussa|ouluun|rovanieme\w*|rovaniemi|kuopio\w*|vaasa\w*|lontoo\w*|pariisi\w*|tukholma\w*|tukholman|
rooma|rooman|roomassa|moskova\w*|berliini\w*|viipuri\w*|venetsia\w*|joensuu\w*|jyväskylä\w*|seinäjoki|seinäjoen|seinäjoella|hämeenlinna\w*|lappeenranta|lappeenrannan|savonlinna\w*|porvoo\w*|
kokkola\w*|kajaani\w*|rauma|rauman|raumalla|tallinna\w*|pietari\w*|hampuri\w*|kööpenhamina\w*|betlehem\w*|jerusalem\w*|chicago\w*|hollywood\w*"""
MAAT_EN = r"""finland|england|scotland|ireland|wales|america|usa|france|germany|sweden|norway|denmark|russia|china|japan|india|italy|italia|spain|españa|greece|turkey|brazil|brasil|mexico|jamaica|
cuba|canada|australia|argentina|chile|peru|colombia|portugal|poland|austria|switzerland|belgium|holland|egypt|morocco|israel|iceland|haiti|congo|nigeria|kenya|vietnam|korea|thailand|nepal|
tibet|ethiopia|zimbabwe|panama|iran|iraq|afghanistan|ukraine|deutschland|amerika"""
MAAT_FI = r"""suomi|suomen|suomessa|suomesta|suomeen|suomea|englan(?:ti|nin|nissa|tiin)|skotlan(?:ti|nin)|irlan(?:ti|nin|nissa)|amerik(?:ka|an|assa|kaan|asta|kaa)|ameriik(?:ka|an|assa)|ransk(?:a|an|assa|aan)|
saks(?:a|an|assa|aan)|ruotsi|ruotsin|ruotsissa|ruotsiin|norja|norjan|norjassa|tanskan|tanska|tanskassa|venäjä|venäjän|venäjällä|venäjälle|viro|viron|virossa|kiina|kiinan|kiinassa|japani|japanin|japanissa|
intia|intian|intiassa|italia|italian|italiassa|espanja|espanjan|espanjassa|kreikka|kreikan|kreikassa|turkki|brasilia|brasilian|meksiko|meksikon|meksikossa|jamaika|jamaikan|kuuba|kuuban|
argentiina|argentiinan|puola|puolan|itävalta|sveitsi|hollanti|hollannin|egypti|egyptin|marokko|islanti|islannin"""
LUVUT_FI = r"""yksi|yhden|yks|kaksi|kaks|kahden|kahdelle|kolme|kolmen|neljä|neljän|viisi|viis|viiden|kuuden|seitsemän|seittemän|kahdeksan|yhdeksän|kymmenen|sata|sadan|tuhat|tuhannen|tuhansien|tuhansia|miljoona\w*|
miljoonia|nolla|(?!muis|viras|\w*luon)\w+toista|\w+kymmentä"""
LUVUT_EN = r"""one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|
million|billion|zero|one's"""
# "musta" on myös pronomini (musta tuntuu, pidä musta): väriksi vain, kun ympäristö sanoo niin.
MUSTA_EI = (r"\bmusta (?:tunt|tule|tuli|tull|tuu|tee|on\b|ei|et\b|oo|ootte|huol|näkee|näyttä|näki|kii|väli|pid|saa|jää|irti|kaikki|mitä|sä\b|sun\b|se\b|mies tuli|aina|enää|niin|tykk|ehkä|joka|sano|puhu|laulu[jn]|kiinni|vaan|vain|eroon|vielä|läpi|parem|parhaan|hyv|oikee|sulle|kert)"
            r"|\b(?:pid\w*|välit\w*|saa\w*|teit|tee|teet|teki|tehdä|tykkä\w*|huol\w*|irti|et|sä|te|tullu\w*|tulee|tuli|puhu\w*|sano\w*|ota|otat|jää\w*|kii|tiedä|tiedät|kiinni|eroon|osa|pala|unta|kerro\w*|löyd\w*|löyty\w*|kuul\w*|irtoo|ootsä|oo|vaan|ettei|kunnon|kato|näet|luulet|ajattelet|aattelee|haluat|haluut|mitä|kuka) musta\b"
            r"|\S musta$|mustasuk|mustalai")
MUSTA = r"musta|mustan|mustaa|mustat|mustien|mustia|mustassa|mustalla|mustaksi|mustavalko\w*|mustakaapu"

s("nimet-rakkaus", fi=r"rakkau(?:s|d|t|k)\w*|\w+rakkaus")
s("nimet-love", en=r"love|love's", fi=r"love", lause={"?": r"\blove\b"})
s("nimet-yo", fi=r"yö|yön|yöt|yötä|yössä|yöhön|yöllä|yöksi|yönä|yöni|yöstä|yöstäs|öiden|yö[a-zäö]{3,}|(?:kesä|aamu|joulu|juhannus|tähti|kuutamo|syys|talvi|kevät|lauantai|perjantai|sydän|keski|vappu|hää|juhla|elokuun)yö(?:n|tä|ssä|t|hön|llä|nä|stä)?")
s("nimet-night", en=r"nights?|night's|midnight|tonight|tonight's|overnight|nightfall|nighttime|nightlife|nightmares?|nightshift|goodnight|nightingale", kaikki=r"nights?")
s("nimet-sydan", fi=r"(?:\w+)?sydä(?:n|m)\w*")
s("nimet-heart", en=r"hearts?|heart's|hearted|heartbreak\w*|heartache\w*|heartbeats?|heartless|heartland|sweethearts?|heartstrings?")
s("nimet-kesa", fi=r"kesä(?!ken)\w*|\w+kesä")
s("nimet-summer", en=r"summers?|summer's|summertime|midsummer|summerland", kaikki=r"summer")
s("nimet-tanssi", fi=r"tanss\w+|\w+tanss(?:i|it|in|iin|eihin|eissa)", en=r"dance|dances|dancing|dancin|dancer|dancers|danced|dancefloor|dancehall|dance's")
s("nimet-aurinko", fi=r"\w*aurin[kg]\w*", en=r"suns?|sun's|sunny|sunshine|sunrise|sunsets?|sunlight|sunflowers?|sundown|sunday's sun")
s("nimet-kuu", fi=r"kuu|kuun|kuuta|kuussa|kuuhun|kuulle|kuut|täysikuu\w*|täydenkuun|uusikuu|kuutam\w*|kuunsil\w*|kuunvalo\w*|kuunsäde|kuunsäteet", en=r"moons?|moon's|moonlight|moonshine|moonshadow|moonlit|moondance|moonwalk|moonchild")
s("nimet-tahti", fi=r"tähti\w*|tähte\w*|tähde(?:n|t|ks|stä|llä|lle|ssä|nlen)\w*|tähdis\w*|tähdil\w*|\w+tähti|\w+tähdet", en=r"stars?|star's|superstars?|starlight|starman|stardust|starry|starship|popstar|rockstar|starboy|starfish")
s("nimet-taivas", fi=r"taivas\w*|taivaa\w*|taivai\w*", en=r"sky|skies|sky's|skyline|heaven|heavens|heaven's|heavenly|skyfall")
s("nimet-sade", fi=r"sade|sadetta|sateet|satee(?:n|ssa|lla|ksi|seen|lle|t|ton)|sateenkaar\w*|sataa|sadepäiv\w*|sadepisar\w*|(?:vesi|kesä|lumi|syys|purppura|tähti|raju|kevät|ruusu)sade", en=r"rains?|rainy|raining|rainin|rained|rainbows?|raindrops?|rainfall|rainstorm|rainman")
s("nimet-meri", ei=r"\bsea mi\b", fi=r"meri|meren|merta|merellä|merelle|mereltä|mereen|merestä|meressä|meret|merten|merille|merillä|meri(?:mies|miehe|tuuli|tuulen|tähti|matka|ranta|poika)\w*|merenneito\w*|merenranna\w*|(?:itä|väli|jää|musta|väli)mer(?:i|en|ellä|elle)", en=r"seas?|sea's|oceans?|ocean's|seaside|seashore|seashell|seashells")
s("nimet-tuli", fi=r"(?!lieksa)liekk\w*|liekeissä|liekeis|liekit|liekin|liekeillä", en=r"fire|fires|fire's|burn|burns|burned|burnt|burning|burnin|burner|firefly|fireflies|fireball|firework|fireworks|fireman|firestarter|firestorm|wildfire|bonfire")
s("nimet-tytto", fi=r"tyttö\w*|tytö\w*|\w+tyttö|\w+tytöt|\w+tytön", en=r"girls?|girl's|girls'|girlfriends?|girlie|supergirl|showgirl|cowgirl", kaikki=r"girls?")
s("nimet-poika", fi=r"poik(?:a|aa|ia|ani|asi|ien|amies|amiehen|atyttö|aystävä|akaveri|anen|asen|aset)|poja(?:n|t|lle|sta|ssa|lla|lta|ksi)|pojil\w*|(?:kulkuri|talon|lentäjän|sotilas|kylän|maalais|merimies|peli|paimen|rumpali|tiku|savon|pohjan|hevi|rokki|stadin|kesä)poi(?:ka|jan)|kulkuripoja[nt]", en=r"boys?|boy's|boyz|boyfriends?|cowboys?|playboy|bad-boy|homeboy|schoolboy", kaikki=r"boys?")
s("nimet-baby", en=r"baby|babies|baby's|crybaby", kaikki=r"baby")
s("nimet-maailma", fi=r"\w*maailm\w*", en=r"worlds?|world's|worldwide|underworld|wonderworld")
s("nimet-elama", fi=r"eläm\w+", en=r"life|life's|lifetime|lifeline|lifestyle|nightlife|afterlife")
s("nimet-koti", fi=r"koti|kodin|kodit|koti(?:in|ni|si|a|nsa|ini|insa|isi|kin|maa|maan|matka|matkalla|polku|katu|kadun|ranta|rannan|ikävä|kontu|seutu|satama|tie|tiellä|talo|talon|kylä|kylän|kaupun\w+|paikka|läksy|ovi|joukot|inpaluu)|kotona\w*|kotoa\w*|kotoisin|koteihin", en=r"home|homes|home's|hometown|homesick|homecoming|homeland|homeward|homemade")
s("nimet-dream", fi=r"unelm\w*|haave(?!ri)\w*", en=r"dreams?|dream's|dreaming|dreamin|dreamers?|dreamed|dreamt|dreamland|daydream\w*|dreamy|dreamtime")
s("nimet-rock", kaikki=r"rock|rocks|rockin|rocking|rocker|rockers|rockabilly|rock'n'roll|rock'n|rockstar|rocka")
s("nimet-helsinki", kaikki=r"helsin[kg]\w*")
s("nimet-viikonpaiva", fi=r"(?:maanan|tiis|tors|perjan|lauan|sunnun)tai\w*|keskiviik\w*", en=ARKI_EN + r"(?:s|'s)?", kaikki=r"(?:mon|tues|wednes|thurs|fri|satur)days?|sunday")
s("nimet-vari", fi=MUSTA + r"|valkoi(?:nen|se\w*|si\w*|sta)|valkea|valkean|valkeat|valkeaa|punai(?:nen|se\w*|si\w*|sta)|sininen|sinise\w*|sinisi\w*|sinistä|sinisilm\w*|sinivalkoi\w*|vihreä\w*|vihreiden|vihreitä|keltai(?:nen|se\w*|si\w*|sta)|harmaa\w*|harmaita|ruskea|ruskean|ruskeat|ruskeaa|ruskeita|pinkki|pinkin|pinkit|pinkkiä|violetti|violetin|oranssi|oranssin|kultai(?:nen|se\w*|si\w*|sta)|hopeinen|hopeise\w*",
  en=r"red|blue|black|white|green|yellow|pink|purple|orange|brown|gr[ae]y|golden|silver|violet|scarlet|crimson|turquoise|lilac|blackbird|bluebird|redder|bluer|whiter|yellowbrick", ei=MUSTA_EI)
s("nimet-numero", fi=LUVUT_FI, en=LUVUT_EN, kaikki=r"\d{1,7}", ei=r"'\d\d\b|\b(?:no|nro|n:o|k|kv)\.? ?\d|\b\w-\d|\d-\w|\d'|#|\d[.,]\d|[({]\d+[)}]|\b(?:c|t|b|x|v|r|mk|dj|mc|bpm|ep|mp|ver|version|track|raita|mix)\.? ?\d+\b|\S \d$")
s("nimet-elain", fi=KOIRA + "|" + KISSA + r"|lintu|lintua|lintuja|lintujen|linnun|linnut|linnuille|lintunen|lintuset|pikkulintu|muuttolin\w*|susi|suden|sudet|sutta|susia|susien|leijona(?:n|t|a|sydän)?|tiikeri(?:n|t|ä|t)?|hevonen|hevosen|hevoset|hevosia|hevosta|hevosella|heppa|heppaa|heput|karhu(?:n|t|a|sta|jen)?|kala|kalat|kalan|kaloja|perho(?:nen|sen|set|sia|sta)|apina(?:n|t|a|lla)?|norsu(?:n|t|a)?|elefantti|elefantin|joutsen(?:en|et|ia|ten|laulu)?|kettu|ketun|ketut|jänis|jäniksen|jänöjussi|pupu|pupun|sammakko|sammakon|sammakot|hiiri|hiiren|hiiret|lehmä(?:n|t|ä)?|possu(?:n|t|a)?|porsas|porsaan|porsaat|kukko|kukon|varis|variksen|varikset|pääsky|pääsky(?:nen|sen|set)|peura|peuran|hirvi|hirven|hirvet|poro(?:n|t|a|ja)?|käki|käen|satakieli|satakielen|hämähäk(?:ki|in|it)|muurahai(?:nen|set|sen)|mehiläi(?:nen|set|sen)|ampiai(?:nen|set|sen)|käärme|käärmeen|käärmeet|orava(?:n|t|a)?|siili|siilin|siilit|lammas|lampaat|lampaan|vuohi|aasi|aasin|ankka|ankan|ankat|hauki|krokotiili\w*|villihevo\w*|haukka|haukan|haukat|pöllö|pöllöt|pöllön|lokki|lokit|lokin|kärpä(?:nen|sen|set)|hytty(?:nen|sen|set)|etana|etanan|korppi|korpit|korpin|kyyhky(?:nen|set|n|t|ä)?|delfiini\w*|pingviini\w*|kameli\w*|gorilla\w*",
  en=r"dogs?|dog's|cats?|cat's|birds?|bird's|wolf|wolves|wolf's|lions?|lion's|tigers?|tiger's|horses?|snakes?|fish|fishes|butterfly|butterflies|monkeys?|elephants?|eagles?|eagle's|doves?|ducks?|fox|foxes|rabbits?|frogs?|sharks?|spiders?|crocodiles?|pigs?|cows?|goats?|sheep|lambs?|mouse|rats?|bees|bumblebee|crows?|raven|ravens|swans?|swan's|blackbirds?|mockingbird|songbird|hummingbird|bluebirds?|seagulls?|donkey|kitten|kittens|puppy|puppies|turtles?|dolphins?|whales?|octopus|penguins?|rooster|chickens?|peacock|owls?|hounds?|coyotes?|panthers?|leopard|cheetah|gorilla|bears|wildcats?|werewolf|nightingale|sparrow|sparrows|scorpions?|rattlesnake|reindeer|pony|ponies|stallion|alligator|dragonfly|fireflies|firefly|ants|worms?",
  lause={"en": r"\b(?:teddy|polar|grizzly|dancing|yogi) bear\b"}, ei=r"\bcat stevens|\bdogg\b|\bfox ?trot")
s("nimet-miehennimi", fi=NIMISIJA(MIEHET_FI) + r"|(?:kalle|antti|jussi|pekka|heikki|ville|matti|erkki)-?\w*(?<=poika)", en="(?:" + re.sub(r"\s", "", NIMI_MIES) + ")(?:'s)?", kaikki=r"james|tom|johnny|jimmy|fernando|alejandro|romeo|elvis|michael|robert",
  ei=r"\bjack (?:daniel|in the|and coke)|\b(?:apple ?)?jacks\b|\bjoey?s? ?dirt|\bpeter pan\b|\bst\.? |\bsaint |\bsan |\btom[- ]tom|\btommy gun|\btony the|\bjerry can")
s("nimet-naisennimi", fi=NIMISIJA(NAISET_FI) + r"|aino|ainon|päivi|päiville|marjo|marja|riitta|leena|helena", en="(?:" + re.sub(r"\s", "", NIMI_NAINEN) + ")(?:'s)?", kaikki=r"laura|emma|maria|marianne|angelina|isabella|carmen|juliet|julia|roxanne|gloria|marie|sofia|rosalinda|esmeralda",
  ei=r"\bchristmas carol|\bcarol of|\bsandy (?:shore|beach|toes)|\bnorth carolina|\bsouth carolina|carolina (?:on|in)|\bsanta|\bave maria|\bmary jane|\bdolly dagger|\bsally forth|ulla\b(?=.*(?:mulla|sulla))|bernadette soub|\bvirgin|\blinda (?!ann|lou|lee|on)\w+$|\bst\.? |\bemma-(?:teat|gaal|palk)")
s("nimet-kaupunki", fi=re.sub(r"\s", "", KAUPUNGIT_FI), en=re.sub(r"\s", "", KAUPUNGIT), kaikki=r"london|paris|berlin|tokyo|chicago|moscow|barcelona|amsterdam|helsinki|tukholma|lontoo|hollywood",
  lause={"en": r"\b(?:new york|new orleans|los angeles|las vegas|san francisco|san antonio|san diego|kansas city|salt lake city|abu dhabi|buenos aires|tel aviv|cape town|santa fe|monte carlo|hong kong)\b", "fi": r"\bnew york\w*\b"},
  ei=r"\b(?:rauma|vaasa)$(?<!^\w{5})|\bparis hilton|\bphoenix (?:rising|from)|rising phoenix|^phoenix$|\bplaster of paris|\bboston (?:tea|legal)|\bpietari(?:n)? (?:kieltää|ja)")
s("nimet-maa", fi=re.sub(r"\s", "", MAAT_FI), en=re.sub(r"\s", "", MAAT_EN), kaikki=r"finland|usa|mexico|vietnam|haiti|brasil|italia|españa|deutschland|jamaica|cuba|argentina|suomi",
  lause={"en": r"\bu\.s\.a\b|\bunited states\b|\bnew zealand\b|\bsouth africa\b|\bunited kingdom\b"}, ei=r"\bscotland yard|\bnew england|\bnew mexico|\bpelle peloton|\bviron vai|\bturkey (?:in the straw|trot|chase|day|hunt)|\bwild turkey|^turkey|\bcold turkey|\bbig turkey|\bconga|\bchina (?:doll|cat|white|cup|plate|shop)|\bfine china|\bindia\.arie|suomi-?neito$|\b(?:keski|pohjois|etelä|itä|länsi|varsinais|lounais)-?(?:suom|amer)|\bnorth america|\bsouth america|suomi-filmi|\bviro(?:n)?$(?<!^viro)")

s("nimet-ruoka", fi=VIINAT + r"|jäätelö\w*|mansik(?:ka\w*|oita|an|at|oiden)|\w*makkara\w*|suklaa\w*|kahvi|kahvia|kahvin|kahvit|kahville|leipä|leipää|leivän|omena|omenan|omenat|omenaa|omenapuu\w*|peruna\w*|perunoi\w*|karkki\w*|karkit|karkin|sokeri\w*|hunaja|hunajaa|hunajan|puuro|puuroa|\w*keitto|\w*keittoa|pulla|pullaa|pullan|pullat|\w*kakku|\w*kakkua|kakun|lettu|lettuja|letut|pizza\w*|hampurilai\w*|sipuli\w*|porkkana\w*|banaani\w*|appelsiini\w*|sitruuna\w*|mustik(?:ka|oita|an|at)|mustikka\w*|vadelma\w*|puoluk(?:ka|oita)|kinkku|kinkkua|juusto|juustoa|juustoo|voileip\w*|maito|maitoa|maidon|salmiakki\w*|piparkakku\w*|pipari|piparit|mämmi\w*|limsa\w*|mehu|mehua|nakki|nakit|nakkeja|suolakurkku|mustikkapiirakka|\w*piirakka|tomaatti|tomaatit|popcorn|purkka|purkkaa|kaviaari\w*|riisipuuro\w*|rusina\w*",
  en=DRINKIT + r"|coffee|tea|bread|butter|cakes?|cupcakes?|candy|chocolate|sugar|honey|milk|milkshake|lemons?|lemonade|apples?|cherry|cherries|strawberry|strawberries|bananas?|peach|peaches|pizza|burger|hamburger|cheese|cheeseburger|potato|potatoes|tomato|tomatoes|pie|pies|sandwich|spaghetti|juice|soup|watermelon|blueberry|raspberry|cookies?|coconuts?|mango|popcorn|bubblegum|bacon|pancakes?|lollipop|soda|pumpkin|peanut|peanuts|marmalade|vanilla|cinnamon|gumbo|biscuits?|donuts?|doughnuts?|cornbread",
  lause={"en": r"\bice cream\b|\bcoca[- ]?cola\b|\bbubble gum\b"}, ei=r"\bcherry blossom|\bmashed potato|\bbig apple|\bhot potato|\bgin wigmore")
s("nimet-keho", fi=r"(?!sydänmaa|sydänyö|sydäntalv)(?:\w+)?sydä[nm]\w*|(?:\w*)silmä\w*|silmi(?:in|iin|ssä|llä|en|iisi|iis|ini|iini|ssäsi|ssäs|ssäni|stä|siis|ä)\w{0,3}|käsi|kädet|käden|käsiä|kädessä|kädestä|käteen|käteni|kätesi|kätes|käsissä|käsiin|käsien|huulet|huulilla\w*|huulien|huulten|huuliin|huulille|huulillain|pää|pään|päässä|päähän|päästäni|pääni|jalka|jalat|jalan|jalkaa|jalkojen|jalkoihin|jaloissa|tukka|tukan|tukkaan|tukkaa|hiukset|hiuksiin\w*|hiuksissa\w*|hiusten|nenä|nenän|nenässä|kasvot|kasvosi|kasvojen|kasvojesi|iho|iholla\w*|ihon|iholle|ihollani|polvi|polvet|polvillaan|polvilleni|polvillani|hammas|hampaat|sormi|sormet|sormen|sormissa|varpaat|korva|korvat|korvaan|korvissa|korvaani|selkä|selän|selässä|selkään|rinta|rinnat|peppu|pepun|peput|perse|parta|parran|partaa|luut|olkapää\w*|leuka|kynnet|peukalo",
  en=r"hearts?|heart's|eyes?|eye's|hands?|hand's|heads?|faces?|lips?|skin|bones?|legs?|foot|feet|knees?|arms?|shoulders?|fingers?|tongue|teeth|tooth|toes?|hair|nose|ears?|neck|chest|cheeks?|belly|brains?|hips|spine|butt|fist|fists|mouth|thumb|elbow|ankle|chin|eyelids|forehead|fingertips",
  ei=r"\bhead (?:for|to the|on down|south|north|west|east|back)\b|\bbrothers? in arms|\bup in arms|\bcall to arms|\bfoot (?:locker|patrol)|\bface (?:it|the|up to|off|down)\b|\btreasure chest|\bskin ?head|\bhand me|\bunder arms|\bto arms\b|\bsmall arms|\bpikku hiljaa|parta(?:-|\w* veturi)|\biho aho|\bnose ?dive")
s("nimet-kulkuneuvo", fi=r"auto|auton|autolla|autoa|autot|autoja|autossa|autoni|autoon|(?:paloauto|poliisiauto|linja-?auto|kuorma-?auto|henkilöauto|taksiauto)\w*|autoradio|juna|junan|junat|junassa|junalla|junaan|junaa|junia|yöjuna\w*|laiva|laivan|laivat|laivaan|laivalla|laivassa|laivoja|laivaa|\w+laiva|\w+laivan|vene|veneen|veneessä|veneet|veneellä|polkupyör\w*|moottoripyör\w*|mopo|mopon|mopolla|mopoa|mopot|mopoauto\w*|bussi|bussin|bussissa|bussilla|bussit|bussiin|rekka|rekan|rekat|rekalla|rekkaa|traktori\w*|taksi|taksin|taksissa|taksilla|lentokone\w*|raketti|raketit|raketin|raketilla|helikopteri\w*|mersu\w*|lada|ladan|ladalla|metro|metron|metrossa|metrolla|ratikka|ratikan|ratikassa|ratikalla|fillari\w*|skootteri\w*|veturi|veturin|kelkka|soutuvene\w*|purjevene\w*|purjelaiva\w*|sukellusvene\w*|cadillac\w*",
  en=r"cars?|car's|trains?|train's|bus|buses|trucks?|boats?|ships?|ship's|airplanes?|aeroplanes?|planes?|bicycles?|bikes?|motorcycles?|motorbike|motorcar|rockets?|taxi|taxis|cadillacs?|mercedes|ferrari|limousine|helicopters?|submarine|jet|jets|jetplane|subway|tractor|wagon|sleigh|yacht|spaceship|chevy|chevrolet|corvette|streetcar|steamboat|sailboat|speedboat|locomotive|scooter|ambulance|carriage",
  kaikki=r"taxi|lamborghini|porsche|bmw|cadillac|ferrari|volvo", ei=r"\bpocket rocket|\bjet black|\bastral plane|\bjet set|\bjet lag|\brocket science|\bplain jane")
s("nimet-vaate", fi=r"kengät|kenkä|kengän|kenkää|kengissä|kengillä|\w+kengät|hattu|hatun|hattua|hatut|(?!sahattu|vihattu|uhattu|rahattu)\w+hattu|takki|takin|takkia|\w+takki|paita|paidan|paidat|paidassa|(?:arki|villa|pyhä|verkko|juhla|peli|pusero|kaulus|flanelli|yö|collari|t)paita|mekko|mekon|mekossa|mekkoa|mekot|\w+mekko|housut|housuissa|housuja|housujen|\w+housut|farkut|farkuissa|farkkuja|hame|hameen|hameessa|minihame\w*|saappaat|saapas|saappaissa|\w+saappaat|sukat|sukka|sukan|\w+sukat|lakki|lakin|\w*lippalakki|lippis|pipo|pipon|huivi|huivin|bikini|bikinit|bikineis\w*|kravatti\w*|lapanen|lapaset|hanskat|korkkarit|tennarit|verkkarit|hääpuku|hääpuvun|hääpukuni|huppari|liivit|rintsikat|sandaalit",
  en=r"shoes?|hat|hats|dress|dresses|jeans|boots|shirts?|shirt's|jackets?|coat|coats|skirts?|pants|trousers|sneakers|gloves?|bikini|bikinis|tuxedo|sweater|socks|beret|pajamas|panties|underwear|scarf|slippers|moccasins|overcoat|raincoat|sundress|stilettos|sombrero|hoodie|petticoat",
  lause={"en": r"\bhigh heels\b|\bbaseball cap\b"}, ei=r"\bdress(?:ed)? (?:up|you|me|to)\b|\bsugar ?coat|\bto the bac\b|\bcoat of arms")
s("nimet-ammatti", fi=r"merimie(?:s|hen|het|helle|sten)|sotilas|sotilaan|sotilaat|sotilaspoika|poliisi|poliisin|poliisit|poliisille|opettaja\w*|lääkäri\w*|tohtori\w*|pappi|papin|papit|kuningas|kuninkaan|kuninkaat|kuninkaalle|kuningatar|kuningattaren|kuningattaret|prinssi|prinssin|prinssit|prinsessa\w*|keisari|keisarin|kreivi|kreivin|kreivitär|paroni|paronin|paronitar|presidentti|presidentin|kapteeni\w*|leipuri|leipurin|seppä|sepän|palomie(?:s|het)|rekkamie(?:s|hen|het)|rekkakuski\w*|taksikuski\w*|bussikuski|lentäjä|lentäjän|renki|rengin|cowboy|cowboyn|\w*kauppias|kauppiaan|postimies|kalastaja|kalastajan|metsuri|taiteilija\w*|runoilija\w*|laulaja|laulajan|tanssija|tanssijat|näyttelijä\w*|insinööri\w*|pormestari|ministeri|piispa|piispan|kenraali|kenraalin|kersantti|jääkäri|jääkärin|parturi|parturin|räppäri|tangokuningas|kaivosmies|sairaanhoitaja|hoitaja|kirjailija|pianisti|viulunsoittaja\w*|merirosvo\w*|yökuningatar",
  en=r"doctors?|doctor's|kings?|king's|queens?|queen's|prince|princes|princess|soldiers?|soldier's|sailors?|sailor's|teachers?|teacher's|preacher|preachers|captain|cowboys?|cowboy's|policeman|sheriff|president|presidents|singer|singers|dancers?|writer|farmer|farmer's|fireman|pilots?|nurse|lawyers?|detective|postman|mailman|taxman|butcher|baker|carpenter|emperor|emperor's|sergeant|sgt|priest|pirates?|bartender|waitress|engineer|scientist|astronaut|fisherman|shepherd|lineman|plumber|gardener|repairman|actress|journalist|hairdresser|blacksmith|milkman|undertaker|professor|poet|poets|painter|knights?|duke|baron|empress|landlord|secretary|trucker",
  ei=r"\bburger king|\bking (?:size|kong)|\bb\.?b\.? king|\bdr\.? pepper|\bking's x|\bdairy queen|\bdoctor me")
s("nimet-kasvi", fi=r"kuk(?:ka|an|at|kaa|kia|kien|kani|kaset|kanen|issa|ista|illa)|kukka(?!ro)\w+|(?!hu)\w+kukka|\w+kukat|\w+kukkia|ruusu(?!vuo|la|nen|sen|set)\w*|\w+ruusu|\w+ruusut|puu|puun|puut|puussa|puuhun|puita|puiden|(?:omena|kuusi|joulu|tuomi|kirsikka|palmu|oliivi|pihlaja|koivu|sitruuna)puu\w*|koivu|koivun|koivut|koivua|koivujen|pihlaja|pihlajan|pihlajat|syreeni\w*|syreenit|orvokki|orvokit|orvokin|kielo|kielon|kielot|kieloja|tulppaani\w*|lilja|liljan|liljat|liljoja|lumme|lumpeen\w*|valkovuok\w*|päivänkakkara\w*|voikuk\w*|vaahtera\w*|mänty|männyn|apila|unikko|unikot|kanervan?|ruis|rukiin|lehmus|lehmuksen|kissankello\w*|sinivuok\w*|kaktus|vanamo",
  en=r"flowers?|flower's|roses?|trees?|lily|lilies|daisy|daisies|tulips?|sunflowers?|wildflowers?|orchids?|cactus|willow|oak|grass|clover|blossoms?|mistletoe|lotus|lavender|magnolia|chrysanthemum|dandelions?|lilac|lilacs|gardenia|mulberry|evergreen|cornflower|marigold|poppies|rosebud",
  ei=r"\brose (?:up|to|above|from|again|tattoo|tint)|\bsun rose|\brose tremain|\bgrass ?hopper|\bpuu(?:t|n)? ?j|\blily (?:allen|was)|^rose$|\bi rose|\baxl rose")
s("nimet-vuodenaika", fi=r"(?!talvit)talvi\w*|talven|talvella|talvet|talveksi|talveen|talvea|talvelta|talvesta|\w+talvi|syksy\w*|syys(?:illa|ilta|sade|sateen|tuul|laulu|yö|pihlaja|päivä|sato|tanssi|unelm|lomalla|lehti)\w*|kevät\w*|kevää\w*|keväi\w*", en=r"winters?|winter's|wintertime|autumn|autumn's|spring|spring's|springtime|midwinter|wintery", ei=r"\bspring (?:loaded)|\bjohnny winter|\bedgar winter|\bspring(?:s)? (?:from|forth|back|to mind)|\bhot spring|syystä")
s("nimet-kuukausi", fi=r"(?:tammi|helmi|maalis|huhti|touko|kesä|heinä|elo|syys|loka|marras|joulu)kuu(?:n|ta|ssa|sta|lla|lle|hun|ksi|inen|isen|iset|yö)?", en=r"january|february|april|july|august|september|october|november|december|(?:january|april|august|september|october|november|december)'s|june", kaikki=r"september|november|october",
  lause={"en": r"\b(?:first|1st|end|month|queen|day|days|night|nights) of may\b|^may day\b|\bin may$|\bides of march\b|\bmarch of (?!the)\d{4}"}, ei=r"\bjune (?:moon|carter|bug)|\bapril wine|\bapril o'neil")
s("nimet-perhe", fi=r"äiti|äidin|äidille|äidit|äitini|äidistä|äitiä|äidiltä|äitee|isä|isän|isälle|isät|isäni|isää|isin|isi|veli|veljen|veljet|veljeni|veljeä|veljelle|veljeksi|veljekset|sisko|siskot|siskon|siskoni|siskoa|sisar|sisaren|sisaret|sisareni|mummo|mummon|mummoni|mummot|mummi|mummola\w*|vaari|vaarin|ukki|ukin|isoisä\w*|isoäi\w*|serkku|serkun|serkkutyttö\w*|vaimo|vaimon|vaimoni|vaimolle|anoppi|anopin|anoppini|tytär|tyttären|tyttäreni|setä|sedän|täti|tädin|poikani|perhe|perheen|perheeni",
  en=r"mama|mama's|mamma|mother|mothers|mother's|mom|mommy|momma|papa|papa's|father|fathers|father's|dad|daddy|daddy's|sisters?|sister's|brothers?|brother's|uncle|aunt|grandma|grandma's|grandpa|grandfather|grandfather's|grandmother|son|sons|daughters?|cousins?|family|wife|wives|husband|stepmom|stepdad|motherless|brotherhood", ei=r"\bbig brother uk|\bmother nature|\bson of a (?:bitch|gun)|\bmotherf|\bson house|\bvaari(?:n)? (?:vaara)")
s("nimet-raha", fi=r"(?!rahast)raha\w*|rahoja|rahoilla|rahoista|euro|euroa|euron|eurot|markka|markkaa|markan|markat|miljonääri\w*|fyrkka|fyrkkaa|dollari\w*|penni|pennin|penniä|pennit", en=r"money|money's|moneymaker|cash|dollars?|dollar's|pennies|dimes?|millionaires?|billionaires?|coins?", ei=r"\bjohnny cash|\bpete penn")
s("nimet-puhelin", fi=r"puhelin\w*|puhelim\w*|puhelu|puhelun|puhelut|puhelua|puhelusi|kännykkä\w*|kännykän|luuri|luurin|luuriin", en=r"phones?|phone's|telephones?|payphone|hotline|iphone|cellphone|phonecall", kaikki=r"telephone|telefon|telefone",
  lause={"fi": r"\bsoita (?:mulle|minulle|sulle)\b|\bsoitan (?:sulle|sinulle)\b|\bsoititko\b", "en": r"^(?:just )?call me(?: maybe| back| up| later| anytime| tonight| tomorrow| now)?$|\b(?:long distance|missed|last|collect|wake[- ]up) call\b|\bi called\b|\bcalling you\b"}, ei=r"\b(?:head|micro|saxo|xylo)phone")
s("nimet-enkeli", fi=r"enkel(?!beck)\w*|\w+enkeli|\w+enkelit", en=r"angels?|angel's|angels'|archangel", ei=r"\blos angel")
s("nimet-jumala", fi=r"jumal\w*|jeesu\w*|jeesuksen", en=r"god|gods|god's|jesus|godless", kaikki=r"jesus|jumala")
s("nimet-hullu", fi=r"hullu\w*|hulluu\w*|hullut\w*", en=r"crazy|crazier|craziest", kaikki=r"crazy")
s("nimet-sina", fi=r"sinä|sä|sinun|sun|sinua|sua|sinulle|sulle|sinut|sut|sinuun|suhun|sinusta|susta|sinussa|sussa|sinulla|sulla|sinulta|sulta|sinutko|sinäkin|säkin|sinäkö|sunkin|sinunkin|sullekin", maa="fi", lause={"fi": r"\bsää (?:oot|olet|et|oo|ootko|saat|tiiät|tiedät)\b"})
s("nimet-mina", fi=r"minä|mä|mää|minun|mun|minua|mua|minulle|mulle|minut|minuun|muhun|minusta|minussa|mussa|minulla|mulla|minulta|minäkin|mäkin|minutkin|mullekin|mullakin|munkin", maa="fi", lause={"fi": r"\S (?:ota|vie|jätä|jätit|saat|sait|teit|näät|nää|löysit|viet|tunnet|unohda|kuulet) mut\b|\S mut$"}, ei=r"\bmää,? mää|\blam(?:mas|paani) mää")
s("nimet-you", en=r"you|u|you're|you'll|you've|you'd|youre|you'", kaikki=r"you|you're|you'll|you've")
s("nimet-me", en=r"me", ei=r"\bme (?:gusta|voy|duele|quiero|enamor)|\bm\.e")
s("nimet-kysymys", fi=r"mitä|miksi|miks|mikä|kuka|missä|mistä|mihin|minne|milloin|miten|kuinka|kenen|kenelle|kumpi|montako|mikset|miksei|mites|mitäs|miltä|mitkä|ketkä|kelle|kuinkahan|oletko|onko|muistatko|haluatko|tahdotko|saanko|tuletko|kuuletko",
  en=r"what|what's|whats|why|why'd|who|who's|whom|whose|where|where's|when|how|how's|how'd|which|wherefore|whatcha", lause={"fi": r"\?\W*$", "en": r"\?\W*$|^(?:do|does|did|are|will|would|can|could|should|have) (?:you|i|we|they)\b", "muu": r"\?\W*$"}, ei=r"\bthe who\b|\bdoctor who")
s("nimet-juhla", fi=r"juhl\w*|\w+juhla|\w+juhlat|bile|bileet|bilee\w*|bileis\w*|bilehile|kotibileet", en=r"party|parties|party's|partying|afterparty|partytime", kaikki=r"party", ei=r"\btea party|\bcommunist party")
s("nimet-alkoholi", fi=VIINAT + r"|känni|kännissä|kännit|kännin|känniin|kännis|kännissäki|humala|humalassa|humalaan|humalan|humalainen|humalaiset|humalais\w*|sokerihumala", en=DRINKIT + r"|drunk|drunken|drunkard|alcohol|alcoholic|liquor")
s("nimet-tie", fi=r"tie|tien|tiet|teiden|tiellä|tielle|tieltä|tiellämme|tieni|tiemme|(?:moottori|maan|koti|valta|kylä|rauta|linnun|metsä|pikku|erä|hiekka|mökki|ohikulku)tie(?:n|t|llä|lle|ltä)?|maanteiden|moottoriteillä|katu|kadun|kadut|kaduilla|kadulla|kadulle|kaduille|katuja|katujen|katu(?:poika|pojat|valo|valot|valojen|juna|lamppu)\w*|(?:kesä|pää|tähti|sivu|unikko|koti)ka(?:tu|dun|dulla)|matka|matkan|matkat|matkalla|matkaa|matkalle|matkaan|matkani|matkansa|matkoilla|kotimatka\w*|matkamies\w*|matkalaulu|automatka|kesämatka|junamatka",
  en=r"roads?|road's|streets?|street's|highways?|avenue|boulevard|journey|journeys|trip|trips|route|railroad|crossroads|crossroad|roadhouse|railway|backstreets?|freeway|autobahn|expressway|pathway", ei=r"\bkadun(?=.*\ben\b)|\btie (?:your|my|a|me|up|it|the|him|her|that)\b|\bei kadu|\broad ?runner|\btrip (?:me|you|over|on|hop)")
s("nimet-silmat", fi=r"silmä|\w*silmä(?:t|n|ni|si|s|nsä|än|ssä|stä|llä|lle|ä|npilke\w*|kulma\w*|lasit)|silmi(?:in|iin|ssä|llä|en|iisi|iis|ini|iini|ssäsi|ssäs|ssäni|stä|ä|stäsi|sin)|silmiensä|silmies\w*|silmiisi|silmieni|\w+silmä", en=r"eyes?|eye's|eyed|eyes'")
s("nimet-suudelma", fi=r"suudel\w*|suutel\w*|suukko\w*|suukon|suukot|pusu\w*", en=r"kiss|kisses|kissed|kissing|kissin|kiss's|kisser", ei=r"\bkiss fm")
s("nimet-itku", fi=r"itku\w*|itke\w*|itki|itkin|itkit|kyynel\w*", en=r"cry|crying|cryin|cries|cried|tears|teardrops?|crybaby", ei=r"\btears (?:it|me|you|them|us) |battle cry|war cry|\btears apart")
s("nimet-hyvasti", fi=r"hyvästi|hyvästit|hyvästiksi|heippa|näkemiin|hyvästejä|hyvästijättö|jäähyväiset", en=r"goodbye|goodbyes|bye|farewell|goodbye's|byebye|goodby|farewells", kaikki=r"adios|adiós|sayonara|arrivederci|goodbye",
  lause={"en": r"^so long\b(?! (?:as|since|ago|to))|\bgood bye\b", "muu": r"\bau revoir\b|\bhasta la vista\b|\bauf wiedersehen\b", "fi": r"\bmoi moi\b"})
s("nimet-tervehdys", fi=r"hei|moi|moikka|moro|haloo|huomenta|morjens|tervehdys|heissan", en=r"hello|hey|hi|howdy|hello's", kaikki=r"aloha|hola|bonjour|hello", lause={"en": r"\bgood morning\b|\bgood evening\b", "fi": r"^terve\b|\bhyvää (?:päivää|iltaa|huomenta)\b"}, ei=r"\bhi[- ](?:fi|hat|de|heel|lo|tech|way)|\bmoi (?:non|aussi|je)")
s("nimet-musta", fi=MUSTA + r"|mustat", en=r"black|black's|blackbirds?|blacker|blackest", kaikki=r"black", ei=MUSTA_EI)
s("nimet-valkoinen", fi=r"valkoi\w*|valkea\w*|valkei\w*|valko(?:vuok|kaulus|hai|sipuli|hiuks)\w*|mustavalkoi\w*|sinivalkoi\w*|lumivalkoi\w*", en=r"white|whiter|whitest|white's|whites", kaikki=r"white", ei=r"\bbarry white|\bjack white|\bwhite ?wash|\bwalter white|\bvalkeakos")
s("nimet-sininen", fi=r"sininen|sinise\w*|sinisi\w*|sinistä|sinisilm\w*|sinivalk\w*|sinitaiv\w*", en=r"blue|bluer|bluebirds?|bluebell|blueberry|bluest|bluejeans|blue's", kaikki=r"blue")
s("nimet-punainen", fi=r"punai\w*|punatuk\w*|punahuul\w*|punaru\w*|punavii\w*|tummanpunai\w*", en=r"red|redder|red's|redbird", ei=r"\bsimply red")
s("nimet-aika", fi=r"aika|aikaa|ajat|aikoja|aikojen|ajassa|aikaan|aikana|aikani|ajasta|aikansa|aikamme|aikakone\w*|(?:kesä|joulun|loma|nuoruus|yhteis|ruoka|raju|maailman|herkkä|lapsuus|kevät|koulu)aika", en=r"times?|time's|timeless|(?:summer|christmas|night|day|winter|spring|bed|party)time",
  lause={"fi": r"\bajan (?:hammas|kulku|kulu|henki|virta|virra|virrassa|rattaat|ratas|hiekka|hiekkaa|saatos|patina|valtimo|portit|laulu|tuuli|tuulet|käsi|kanssa|oloon|lapsi|lapset|lahja|viima)\b"}, ei=r"\baika-ajo")
s("nimet-onni", fi=r"onni|onnen\w*|onnea\w*|onnel\w*|onneni|onnesta|onneen|onneksi|onnes\w*|onnemme|epäonni|onnessaan", en=r"happy|happier|happiest|happiness|happily|lucky|luck|unlucky|unhappy", kaikki=r"happy")
s("nimet-yksin", fi=r"yksin|yksinä(?:i\w*)|yksinään|yksinäs|yksinäns|yksinhuoltaja\w*", en=r"alone|lonely|loneliness|lonesome|loneliest")
s("nimet-peli", fi=r"peli|pelit|pelin|peliä|pelissä|peliin|peleissä|pelejä|(?:politiikka|kortti|noppa|pallo|jalkapallo|video|tieto|rakkaus|ihmis|valta|raha|kilpa|nuken|kaksin|tosi|seura|uhka|loppu)peli|leikki\w*|leikit\w*|leikin|leikkejä|leikeissä|leikeistä|lastenleikki|sotaleikki", en=r"games?|game's|endgame|gamer", ei=r"\bviipeli")
s("nimet-tuuli", fi=r"(?!tuulin|tuulim|tuulil$|tuulah)tuul(?:i|ille|ien|ia|et|en|een|ee|ten|essa|ella|elle|elta|esta|ta|issa|inen|isena|is|ennopeus|isia|iselle|iajolla|entuoma|enpesä)|(?:etelä|pohjois|itä|länsi|meri|kesä|syys|myrsky|kevät|ilta|vasta|myötä|suvi|raju)tuul(?:i|en|et|ta|essa|een)", en=r"winds?|wind's|windy|whirlwind|headwind|windsong", ei=r"\bwind (?:it|me|you|up|down|her|him|them)\b|\brewind|^tuuli(?=.*\b(?:tunnetko|rakas|ja lassi)\b)|\bwinds? (?:its|his) way")
s("nimet-lumi", fi=r"lumi|lumen|lumet|lunta|lumessa|lumelle|lumella|lumeen|lumia|lumien|lumi(?:sade|sateen|sateessa|ukko|ukon|ukolle|ukot|linna|enkeli|enkelin|enkelit|hiutal\w*|valkoi\w*|myrsky\w*|pyry\w*|pallo\w*|kuningatar\w*|kukka\w*|tähti|leopardi|nen|set|sen|sota\w*|penkka)|ensilumi|ensilumen", en=r"snow|snowy|snowing|snowflakes?|snowfall|snowman|snowball|snowbird|snowstorm|snowbound|snows|snow's|snowblind", ei=r"\bhank snow|\bjon snow|\bsnow (?:patrol)")
s("nimet-joulu", fi=r"joulu\w*|\w+joulu", en=r"christmas|christmas's|christmastime|xmas|x-mas", kaikki=r"christmas|xmas|joulu")
s("nimet-ala", fi=r"älä|älä\w*|älkää\w*|älkäämme", en=r"don't|dont|don’t", kaikki=r"don't")

s("r8-biisi-nainen-mies", fi=r"naiset|nai(?:nen|sen|set|sia|sten|sta|selle|sesta|sille|silla|seksi|seni|seen|sissa|sellisuu\w*)|" + MIES_FI, en=r"woman|women|man|men|woman's|women's|man's|men's|superwoman|gentleman|gentlemen|gentleman's", ei=r"\bman(?:,| ?!)? (?:i feel|that|this)|\bpac[- ]man|\bnaisin")
s("r8-biisi-aamu-ilta", fi=r"aamu\w*|ilta\w*|illan|illalla|illassa|illat|illoin|iltoja|iltojen|illaksi|illasta|illan\w*|(?:kesä|talvi|syys|lauantai|perjantai|sunnuntai|torstai|koti|joulu|sade|kevät|juhannus|tanssi|sävel|elokuun|huhti|marras|koulu|pikkulauantai)il(?:ta|lan|lat|tana|lassa|taan|lalla|taa)", en=r"mornings?|morning's|mornin|evenings?|evening's")
s("r8-biisi-aina", fi=r"aina|ainaisesti|ikui\w*|ikuisuu\w*|ainainen|ainainen\w*", en=r"always|forever|eternal|eternally|eternity|4ever|foreva|forevermore", kaikki=r"forever")
s("r8-biisi-tanaan", fi=r"tänään|huomen|huomenna|huominen|huomisen|huomista|huomiseen|huomisesta|huomiselle|eilen|eilinen|eilisen|eilistä|eiliseen|eilisestä|eilispäivä\w*", en=r"tonight|tonight's|tonite|today|today's|tomorrow|tomorrow's|tomorrows|yesterday|yesterday's|yesterdays")
s("r8-biisi-kaunis", fi=r"kaunis|kaunii\w*|kaunein|kauneimm\w*|kauneu\w*|kaunoka\w*|kaunota\w*|kauniimp\w*|kauneinta|kaunista", en=r"beautiful|beauty|beauties|beautifully|beauty's", kaikki=r"beautiful")
s("r8-biisi-helvetti", fi=r"helvet\w*|piru|pirun|pirut|pirua|pirulle|pirulainen|paholai\w*|saatana\w*|pirunpel\w*", en=r"hell|hell's|hells|devils?|devil's|satan|satan's|hellfire|hellhound|hellraiser|hellbound|devilish|shedevil", kaikki=r"devil", ei=r"\bhelle?r\b|\bhell-ico|\bhe ll\b|\bpiruett")
s("r8-biisi-laulu-song", fi=r"laulu|laulun|laulut|laulua|lauluja|lauluni|laulujen|laululla|lauluksi|laulusta|lauluista|laulunsa|laulumme|laulussa|laululle|\w+laulu(?:n|t|ni|ja|a)?|musiikki\w*|musiikin|musiikista|musiikkia|musiikilla", en=r"songs?|song's|songbird|songbook|lovesongs?|swansong|music|music's", kaikki=r"song|music")
s("r8-biisi-ystava", fi=r"ystäv\w*|\w+ystävä|kaveri\w*|kaverei\w*|\w+kaveri", en=r"friends?|friend's|friends'|friendship|friendly|girlfriends?|boyfriends?|friendzone|girlfriend's|boyfriend's")
s("r8-biisi-kulta", fi=r"kulta|kultaa|kullan|kultai\w*|kultani|kullalle|kultakala|kulta(?:kuume|katri|hippu|raha|maa|aika|sormus|sade|rinta|sydän|sepän|set|nen)\w*|kullalla|kullasta|kullasta\w*|kullankaiv\w*|hopea\w*|hopei\w*|timant\w*|kullanmur\w*", en=r"gold|golden|silver|diamonds?|diamond's|goldmine|goldfinger|goldrush|quicksilver", ei=r"\bneil diamond|\bsilver ?(?:chair|sun pickups)|\bkultala")
s("r8-biisi-rakennus", fi=r"talo|talon|talot|talossa|talosta|taloon|taloja|talolla|(?:piparkakku|karkki|kerros|maja|vanhain|puu|kumma|kesä|omakoti|huvi|aitta|kauppa|aave|kivi|kummitus|seuran|työväen|lauta|rivi|farmi|rinta|vinttikerros)talo(?:n|t|ssa|on)?|hotelli\w*|motelli|kirkko|kirkon|kirkossa|kirkolla|kirkkoon|linna|linnan|linnassa|linnat|linnaan|linnaani|pilvilinn\w*|hiekkalinn\w*|mökki|mökin|mökissä|mökillä|mökille|mökkiin|\w+mökki|\w+mökissä|huone|huoneen|huoneessa|huonetta|huoneet|huoneeseen|makuuhuone\w*|olohuone\w*|odotushuone\w*|hotellihuone\w*|vankila\w*|vankilan|kellari|kellarin|kellarissa|baari|baarin|baarissa|baariin|koulu|koulussa|koulun|kouluun|tehdas|tehtaan|tehtaat|tehtaalla|mylly|myllyn|torni|tornin|tornissa|asema|asemalla|aseman|asemalle|rautatieasema\w*|sauna|saunassa|saunaan|saunan|saunasta|tupa|tupaan|tuvassa|tuvan|huvila\w*|kahvila\w*|teatteri|teatterin|teatterissa|kapakka|kapakan|kapakassa|kapakkaan|ravintola\w*|navetta|navetan|navetassa|kioski|kioskilla|majakka|majakan|majakat|maja|majan|majassa|huvimaja|sairaala\w*",
  en=r"houses?|house's|hotel|hotels|motel|castles?|church|churches|rooms?|bedroom|ballroom|bathroom|courtroom|prison|prisons|jail|jailhouse|towers?|palace|temple|temples|barn|cabin|cottage|lighthouse|hospital|factory|mansion|school|museum|theatre|theater|library|cathedral|warehouse|penthouse|kitchen|farmhouse|barroom|chapel|skyscrapers?|saloon|penitentiary|dollhouse|playhouse|schoolhouse|skyscraper",
  ei=r"\bold school|\bacid house|\bdeep house|\bhouse (?:music|nation|beat)|\bmake room|\btower records|\bno room for|\bin house|\broom to (?:breathe|move|grow)|\btech house|\bold skool")
s("r8-biisi-vesi", fi=r"vesi|vettä|veden|vedet|vedessä|veteen|vesillä|vesille|vesien|vedestä|järvi|järven|järvellä|järvelle|järvet|järvessä|järveen|järveä|joki|joen|joella|joelle|jokea|jokeen|joet|vesi(?:sade|lasi|pisara\w*|putous|raja)|(?:kaivo|musta|kossu|kivennäis|sade|suola|kylmä)vesi|(?:joutsen|kuolema|metsä|erä)järv(?:i|en|ellä)", en=r"rivers?|river's|riverside|riverbank|lakes?|lakeside|water|waters|water's|waterfalls?|underwater|holywater|backwater|floodwater", ei=r"\bjoan rivers|\bphil lake")
s("r8-biisi-koko", fi=r"pieni|pienen|pienet|pieniä|pientä|pieneen|pienelle|pienellä|pienessä|pienten|pienin|pienempi|pienestä|iso|ison|isot|isoa|isoja|isossa|isoon|isolla|isompi|isoin|suuri|suuren|suuret|suurta|suuria|suureen|suurin|suurempi|suurten|suuressa|suurella|suurelle|suurien|suurimmat|suurimman", en=r"little|big|bigger|biggest|littlest")
s("r8-biisi-hyva-paha", fi=r"hyvä(?:n|t|ä|ssä|stä|lle|llä|ksi|nä|ni|t|ki|kin|ähän|ää)?|hyviä|hyvin|hyvien|hyvyy\w*|hyvillä|paha|pahaa|pahan|pahat|pahasti|pahoja|pahuu\w*|pahempi|pahin|pahassa|pahaan|pahojen|pahalta|pahaksi", en=r"good|bad|goodness|badder|baddest|good's|badman")
s("r8-biisi-viimeinen", fi=r"viimei\w*|ensimmäi\w*", en=r"first|last|first's", ei=r"\bfirst aid kit")
s("r8-biisi-vapaa", fi=r"vapaa\w*|vapai\w*|vapau\w*", en=r"free|freedom|freed|freebird|freely|freedom's", kaikki=r"freedom", ei=r"\bfree(?:style|way|ze)")
s("r8-biisi-katu-oh", kaikki=r"oh|ooh|oooh|ohh|yeah|yeahh?|lalala|lalalala|trala|tralala", lause={k: r"\bla[ ,!-]+la\b" for k in ("fi", "en", "muu", "?")}, ei=r"\boh (?:land|sees)")
s("s8-biisi-saa", fi=r"(?:\w+)?myrsky(?!luo)\w*|ukkonen|ukkosen|ukkosta|ukkoset|ukkosella|ukkosmyrsky|salama|salaman|salamat|salamoi\w*|salamoita|pakkanen|pakkasen|pakkasta|pakkaset|pakkasessa|sumu|sumun|sumua|sumussa|sumuun|sumuinen|pilvi|pilvet|pilven|pilveä|pilvien|pilviä|pilviin|pilvissä|pilvistä|pilvillä|pilvestä|sadepilv\w*|ukkospilv\w*|sateenkaar\w*|tuisku|lumituisku|pyry|lumipyry|helle|hellettä|hellepäivä|sade|sadetta|sateet|satee(?:n|ssa|lla|ksi|seen|lle)|sataa|(?:vesi|kesä|lumi|syys|rae|kevät|ukkos)sade|tuuli|tuulen|tuulee|tuulet|tuulia|tuulta|tuulessa|tuuleen|tuulten|tuulella|(?:etelä|pohjois|itä|länsi|meri|kesä|syys|kevät|vasta|myötä)tuuli|usva|usvan|usvaa|räntää|räntäsade|lumi|lunta|lumen|hurrikaani|tornado|pyörremyrsky|rajuilma",
  en=r"rains?|rainy|raining|rainin|rainbows?|raindrops?|rainfall|rainstorm|storms?|storm's|stormy|thunder|thunderstorm|thunderstorms|lightning|lightnin|clouds?|cloudy|fog|foggy|winds?|wind's|windy|snow|snowy|snowing|snowstorm|snowfall|hurricane|hurricanes|tornado|blizzard|whirlwind|sandstorm|snowflakes?", kaikki=r"tornado|hurricane",
  ei=r"\bwind (?:it|me|you|up|down|her|him)\b|\bhelle on|\bsnow white|\bstorm the|\bword ?cloud|\bsoundcloud|\blightning seeds|\btuuli(?=.*(?:tunnetko|rakas))|\bhank snow|\bwinds? his")
s("s8-biisi-ase", fi=r"miekka|miekan|miekat|miekkaa|miekkani|pommi|pommin|pommit|pommia|pommeja|(?:aika|atomi|ydin|seksi|vety|valo)pommi|kivääri\w*|konekivääri\w*|pistooli\w*|konepistooli\w*|puukko|puukon|puukkoa|puukot|puukkojunkkar\w*|nuoli|nuolen|tykki|tykin|tykit|luoti|luodin|luodit|luodinkestävä\w*|dynamiitti\w*|haulikko|haulikon|ase|aseen|aseet|aseita|asetta|aseella|aseilla|kirves|kirveen|kranaat\w*|revolveri\w*|veitsi|veitsen|veitset|keihäs|keihään",
  en=r"guns?|gun's|shotguns?|handgun|gunpowder|gunshots?|gunfire|machinegun|bullets?|bulletproof|knife|knives|swords?|bombs?|bomber|atombomb|rifles?|pistols?|trigger|arrows?|tnt|dynamite|axe|blades?|revolver|weapons?|grenades?|cannon|cannons|cannonball|missiles?|dagger|daggers|razorblade|razorblades|switchblade|torpedo|tomahawk|bazooka|flamethrower|warhead", ei=r"\bbath bomb|\bphotobomb|\bguns n|\bblade ?runner|\broller ?blade|\bgrace knives")
s("s8-biisi-ilmansuunta", fi=r"pohjoi\w*|pohjol\w*|pohjanma\w*|etelä\w*|itä|itään|idän|idästä|idässä|itäi\w*|itämer\w*|itärajal\w*|länsi\w*|länte\w*|länne\w*|lännes\w*|kaakko\w*|kaakon|koilli\w*|lounais\w*|luoteis\w*", en=r"north|northern|northside|south|southern|southside|southbound|northbound|east|eastern|eastside|eastbound|west|western|westside|westbound|westcoast|northeast|northwest|southeast|southwest|southerner|west's", ei=r"\bkanye west|\bmae west|\bkim west|\balex west|\b(?:mexican|spaghetti) western|\bnorth west \(k|\bpohjola(?:inen|n) (?:oy|vakuutus)|itään\b(?=.*itää)")
s("s8-biisi-paiva", fi=r"päivä\w*|päivi(?:en|ä|in|ini|sin|ini)|\w+päivä\w*|\w+päiviä", en=r"days?|day's|days'|" + ARKI_EN + r"(?:s|'s)?|(?:birth|holi|yester|to|some|every|pay|dooms|mid|week|work|school|good|wash|rainy|judgement|present)days?(?:'s)?|birthday's|daydream\w*|daylight|daytime|daybreak", kaikki=r"day|birthday", ei=r"\bdoris day|\bgreen day")
s("s8-biisi-mitta", fi=r"vuosi|vuoden|vuodet|vuotta|vuosia|vuosien|vuodessa|vuoteen|vuodesta|vuosisa\w*|vuosituha\w*|vuosikymmen\w*|vuosikausi\w*|vuosiin|vuosista|tunti|tunnin|tunnit|tuntia|tuntien|tunnissa|minuut\w*|uudenvuoden|uusivuosi|kellotunti", en=r"years?|year's|hours?|hour's|minutes?|minute's|yearly", kaikki=r"1[6-9]\d\d|20[0-4]\d")
s("s8-biisi-ei", fi=r"ei|en|eikä|enkä|eipä|enpä|eihän|enhän", en=r"no|never|no's|not|cannot|nothing|nobody|\w+n't|cant|dont|wont|aint", kaikki=None, ei=r"\bno\. ?\d|\bno \d|\bdr\.? no\b")
s("s8-biisi-ranta", fi=r"ranta|rannan|rannalla|rannalle|rannat|rantaan|rannassa|rannoilla|rannoille|rannalta|rantoja|rannoilta|rantojen|rantaa|(?:hiekka|uima|meren|järven|joen|koti|satama|lapsuuden|unelma|onnen|kesä|paratiisi)ran(?:ta|nan|nalla|nat|taan|nalle)|rantahiek\w*|rantabile\w*|saari|saaren|saaret|saarella|saarelle|saareen|saaressa|saaristo\w*|saaristossa|(?:paratiisi|aarre|autio|unelma|onnen|lintu|kesä|hiekka|koti|palmu)saar(?:i|en|ella|et)", en=r"beach|beaches|beachside|islands?|island's|shores?|seashores?|shoreline", ei=r"\bbeach boys|\brannan? järv|\bpauly shore")
s("s8-biisi-metsa", fi=r"metsä|metsän|metsässä|metsään|metsät|metsästä(?!\w)|metsien|metsiä|metsissä|metsiin|(?:sade|havu|kuusi|koivu|salo|taika|synkkä|satu)metsä(?:n|ssä)?|vuori|vuoren|vuorella|vuorelle|vuoret|vuorten|vuorien|vuorilla|vuorille|vuoria|vuorelta|vuoristo\w*|mäki|mäen|mäellä|mäelle|mäet|mäkeä|mäeltä|mäkien", en=r"hills?|hill's|hillside|hilltop|mountains?|mountain's|mountainside|mountaintop|forests?|foothills", ei=r"\blauryn hill|\bbenny hill|\bfaith hill|\bforest whitak|\bcypress hill")
s("s8-biisi-valo", fi=r"valo|valon|valot|valoa|valossa|valoon|valoja|valojen|valoissa|valosta|valoihin|valoisa\w*|(?:kynttilän|kuun|päivän|aamun|auringon|tähtien|neon|katu|joulu|kesäyön|jouluyön|disko|ajo|liikenne|himmeän)valo(?:n|t|ssa|a|jen|ja|issa|on)?|varjo|varjon|varjot|varjoon|varjossa|varjoa|varjoja|varjojen|varjoissa|varjoista|varjosta|varjosi|varjoihin|varjoni|varjo\w{4,}|pime\w*", en=r"lights?|light's|shadows?|shadow's|dark|darkness|darker|darkest|darkside|(?:moon|day|sun|spot|star|candle|search|head|flash|street|twi|lime|traffic|fire|neon)lights?|lighthouse|shadowland", ei=r"\bbud light")
s("s8-biisi-lento", fi=r"lentä\w*|lennä\w*|lensi|lensin|lensit|lento|lennon|lentoon|lennossa|lennolla|lennot|lentokone\w*|lentävä\w*|siivet|siiven|siivin|siipi|siipien|siipeni|siipiä|siipesi|siivillä\w*|siivilleen|siivekäs|siivekkäät|siivekkäi\w*|siipirik\w*", en=r"fly|flying|flyin|flew|wings?|wing's|flyaway", ei=r"\b(?:john|jon|sean|julian) lennon|\blennon elää|\bfruit fl|\bpretty fly|\bso fly\b|\bflies on|\bwing(?:s)? stop|\bbuffalo wing|\bwest wing|\bsuper ?fly")
s("s8-biisi-juosta", fi=r"juokse\w*|juoksi\w*|juosta\w*|juoksu|juoksua|juoksun|juossut|juostu|juostava|kävel\w*", en=r"run|runs|running|runnin|runaways?|runner|runners|walk|walks|walkin|walking|walked|sleepwalking|sleepwalker|moonwalk", ei=r"\brun[- ]d\.?m\.?c|\brun (?:dmc|the jewels)|\bout of|\bhome ?run")
s("s8-biisi-want", fi=r"halua\w*|haluu\w*|haluis\w*|haluta\w*|halusi\w*|halus|tahdon|tahdot|tahdo|tahtoisin|tahtoisit|tahtoo|tahtoa|tahtois\w*|tahdomme|tahdotko|tahtoi|tahdotaan|tahdonko|tahtoisinko", en=r"wants?|wanted|wanting|wanna|needs?|needed|needing|needin", ei=r"\b(?:sun|hänen|jumalan|kansan|isän|herran|lujan|vahvan) tahdon\b|\btahdon asia")
s("s8-biisi-tule", fi=r"tule|tulla|tuu|tuun|tuut|tulee|tulkaa|tullaan|tulkoon|tullut|tullu|tulleet|tulin|tulit|tulisi|tulisin|tulisit|tuletko|tuutko|tulevat|tulethan|tuleehan|tulkaapa|tullessa|tullessaan|tuletkos|tultiin|tuutsä|tuuksä|tuleeko|tuleekohan|tulitko", en=r"come|comes|coming|comin|came|comin'", ei=r"\btuu tuu|\btuut tuut|\btuuti",
  lause={"fi": r"\b(?:se|hän|joulu|kesä|yö|kuka|päivä|syksy|talvi|kevät|sieltä|sitten|vieras|sulta|mies|sieltä|niin|kun|mistä) tuli\b(?! palaa)|\b(?:mä|minä|vielä|sulle|luoksesi|kotiin) tulen\b|\btulen (?:sun|sinun|luokse\w*|luo|takaisin|kotiin|taas|pian|vielä|sieltä|kanssas)\b|\b(?:kun|sä|sinä|jos|vielä) tulet\b"})
s("s8-biisi-kaikki", fi=r"kaikk\w*|kaike\w*|kaikil\w*|kaikis\w*|kaikin", en=r"all|every|everything|everything's|everybody|everybody's|everyone|everyone's|everyday|everywhere|everytime|all's", ei=r"\bkaikuu|\bkaikkonen")
s("s8-biisi-my", fi=r"mun|minun|munkin|minunkin", en=r"my")
s("s8-biisi-han", fi=r"hän|hänen|häntä|hänet|hänelle|hänellä|hänestä|häneen|häneltä|hänkin|hänessä", en=r"she|he|her|him|she's|he's|she'll|he'll|he'd|she'd|hers|herself|himself")
SOITIN_FI = r"""\w*kitara\w*|kitaran|rumpu|rummut|rummun|rumpua|rumpujen|rummuissa|rumpusoolo|rumpali|rumpalin|rumpalipoika|\w*piano|pianon|pianolla|pianoa|pianomies|\w*viulu|viulun|viulut|viulua|viulunsoittaja\w*|viululla|haitari\w*|hanuri\w*|harmonik\w*|huuliharp\w*|
trumpetti|trumpetin|trumpetit|torvi|torven|torvet|torvisoit\w*|\w*huilu|huilun|huilut|huilua|kantele|kanteleen|kanteleet|kanteletta|banjo|banjon|ukulele|saksofoni\w*|basso|bassot|basson|urut|urkujen|harppu|harpun|sello|sellon|mandoliini\w*|pasuuna|säkkipilli|tamburiini|pajupilli|syntikka|bongo|bongorum\w*|marakas\w*|kosketinsoit\w*|triangeli"""
s("s8-biisi-soitin", fi=re.sub(r"\s", "", SOITIN_FI), en=r"guitars?|guitar's|drums?|drum's|drummer|drumbeat|drumming|piano|pianos|violins?|fiddle|fiddler|harmonica|trumpets?|flutes?|banjos?|ukulele|saxophone|sax|harp|harps|cello|mandolin|tambourine|accordion|bongos?|bagpipes?|bells|kazoo|trombones?|clarinet|xylophone|marimba|maracas|bass|bassline|synth|cowbell|saxobeat|tuba", kaikki=r"banjo|ukulele|piano|saxophone",
  ei=r"\bbells and whistles|\bbass (?:hunter|fishing)|\bharp(?:er)? lee|\bbig[- ]mouth[- ]bass")
s("s8-biisi-tanssilaji", fi=r"\w*tango\w*|\w*tangon|\w*valssi\w*|\w*valssin|\w*humppa|\w*humppaa|humpan|humppaan|humpat|humppaa\w*|\w*jenkka|\w*jenkkaa|jenkat|jenkan|\w*polkka|\w*polkkaa|polkan|polkalla|samba|samban|sambaa|rumba|rumban|rumbaa|mambo|mamboa|salsa|salsaa|boogie|disko|diskossa|diskoon|disco|foksi|foxtrot|jive|baletti|baletin|letkis|\w+letkis|masurkka|masurkan|sottiisi|swing|twist|twistiä|lambada|hambo|menuetti|breikki|breikkiä|breakdance|cha",
  en=r"waltz|waltzing|waltzes|tango|polka|samba|rumba|mambo|salsa|boogie|disco|twist|twistin|foxtrot|jive|jivin|swing|ballet|lambada|macarena|flamenco|limbo|charleston|fandango|bossa|breakdance|breakdancing|merengue|hustle|calypso|quickstep|bolero|jitterbug|lindy", kaikki=r"tango|samba|rumba|mambo|salsa|lambada|disco|valse|vals|polka|macarena|flamenco|boogie|bolero|twist|merengue|charleston|cumbia|bachata",
  ei=r"\bpolka[- ]?dot|\btwist (?:of|in|my|it|ed)|\bplot twist|\bswing (?:low|of|set|state|vote|your|the|life|with|batt)|\bhustle (?:hard|and|harder|&|gang|bones)|\bhustle$|\bjenkkakah|\bswing on|\bin limbo|\bplaya|\blimbo$|\bjive ?turkey|\bhumppa-?veikot|\bpurple? disco machine|\bjenkkaf|\bcalypso$|\b(?:my|the|a) hustle")
s("s8-biisi-koira-kissa", fi=KOIRA + "|" + KISSA, en=r"dogs?|dog's|doggy|doggie|cats?|cat's|bulldog|wildcat|dogs'", ei=r"\bcat stevens")
s("s8-biisi-lintu", fi=LINTU, en=BIRD, ei=r"\blarry bird")
s("s8-biisi-ylos", fi=r"ylös|alas|ylöspäin|alaspäin", en=r"up|down|uptown|downtown|upside|downside|up's|countdown|breakdown|upwards|downhearted|meltdown|sundown")
s("s8-biisi-uusi", fi=r"vanha|vanhaa|vanhan|vanhat|vanhassa|vanhasta|vanhalla|vanhoja|vanhojen|vanhus|vanhuus|vanhuuden|vanhempi|vanhuksen|vanhalle|vanhoina|vanhana|vanhoille|uusi|uusia|uusien|uuden|uudet|uutta|uuteen|uudessa|uudella|uudelle|uusin|uudenvuoden\w*|uusivuosi|uusikuu|nuori|nuoret|nuoren|nuorena|nuorta|nuoria|nuorten|nuoruu\w*|nuorukai\w*|nuorempi|nuorille", en=r"old|older|oldest|oldies|oldie|new|newer|newest|young|younger|youngest|brand-new|newborn", kaikki=None, ei=r"\bneil young")
s("s8-biisi-kuuma", fi=r"kuum(?:a|aa|an|at|ana|assa|alla|ia|empi|uus|uutta|in|ina|imman|immat|entaa|enee|eta|eet|ee|eessa)|kylmä\w*|kylmi\w*|kylmy\w*|kylmenee|kylmen|jäinen|jäisen|jäiset|jäistä|jäisiä|jääkylmä\w*|jäätikö\w*|jäämer\w*|jääkausi|jääkauden|jäätynyt|jäätyy|jäätävä\w*|jäätyneet|jäätä", en=r"hot|hotter|hottest|cold|colder|coldest|coldness|ice|ice's|icy|iceman|icebox|icicles?|iceberg|red-hot", ei=r"\bhot (?:dog|rod|wheels|topic|pocket|line)|\bcold ?play|\bice[- ]t\b|\bcommon cold")
s("s8-biisi-laulaa", fi=r"laula|laulan|laulat|laulaa|laulamaan|laulava|laulavat|laulakaa\w*|laulakaamme|laulain|laulaen|laulanut|laulaisin|laulais\w*|lauletaan|laulettiin|laulettu|lauloi|lauloin|laulavan|soi|soikoon|soiko|soivat|soittaa|soitan|soitat|soita|soittaisin|soittaja\w*|soitetaan|soittaen|soittavat|soittakaa|soittaisi|soittelen|soitellaan|soittaneet", en=r"sing|sings|singing|singin|sang|sung|singer|sing-along|singalong|play|plays|playing|playin|played",
  ei=r"\bsoita\w* (?:mulle|minulle|sulle|sinulle|kotiin|äidille|poliisi|numero|ovikello|joskus)|\bsoitan sulle|\bplay(?:ed|ing|in|s)? (?:with|games?|hard|the game|god|dead|it cool|by|dumb|dirty|house|around|along|fair|nice|hide|for keeps|pretend|no games|chess|ball|cards|date|ground|dice|your cards|to win|hooky|me)\b|\bfair play|\bpower play|\bfoul play|\bchild'?s play|\bwordplay|\bplay ?(?:boy|time|station|house|ground|mate|er)|\bouija|\bplay$")
s("s8-biisi-kaupunki", fi=r"\w*kaupun[kg]\w*|kylä|kylän|kylässä|kylästä|kylät|kylään|kylille|kylillä|kylältä|kylälle|\w+kaupunki", en=r"city|cities|city's|towns?|town's|uptown|downtown|hometown|(?:funky|motor|china|crack|shanty|smalltown|boom|ghost|tinsel|jungle|cross)town|village", ei=r"\bvillage people")
s("s8-biisi-lapsi", fi=r"laps(?:i|e|ia|en|et|eni|ena|elle|ille|ien|uus|uuden|uuteni|uutta|onen|osen|oset|uudes|esi|estani|uudessa|uudesta|uuteen|enlapsi|inen|ellinen)|lasten|lasta|lastenhuone|lastensa|lapsellin\w*|(?:kesän|luonnon|orpo|maailman|auringon|katu|joulu|sota|onnen)laps(?:i|et|en|ia)", en=r"child|children|child's|children's|childhood|childish|childlike|kids?|kid's|kiddo|godchild|brainchild", ei=r"\bkid (?:rock|cudi|ink|creole)|\bdestiny'?s child|\bi kid|\bno kidding|\bkid you")
s("s8-biisi-taika", fi=r"taika|taian|taikaa|taikaa\w*|taikat\w*|taikayö\w*|taikuri\w*|taikuu\w*|taikak\w*|taikam\w*|taikahuil\w*|taikalam\w*|taikasau\w*|taikoja|taikojen|ihme|ihmeen|ihmeet|ihmeitä|ihmeiden|ihmettä|ihmeellin\w*|ihmeellis\w*|ihmemaa\w*|ihmeisiin|ihmeestä|ihmeenteko\w*|joulunihme", en=r"magic|magical|magician|magic's|miracles?|miracle's|wonder|wonders|wonderful|wonderland|wonderwall|wonderous|wondrous|wonderboy", kaikki=r"magic", ei=r"\bmagic johnson|\bstevie wonder|\bi wonder|\bwonder (?:why|what|if|who|how|where|when)|\bno wonder|\bmakes? (?:me|you) wonder|\bwonder about")
s("s8-biisi-kiitos", fi=r"kiitos|kiitokset|kiitti|kiitoksen|kiitän|kiitollinen|kiitollisuus|kiitoksia|anteeksi\w*|anteeks|anteeksipyyntö", en=r"sorry|thank|thanks|thankful|thankyou|please|apologi[sz]e|apology|apologies|thanksgiving", kaikki=r"sorry", ei=r"\bas (?:you|i|we|she|they) please|\bto please|\beager to please|\beasy to please|\bpleased")
s("s8-biisi-ota-anna", fi=r"ota|otan|ottaa|otat|otetaan|ottakaa|otin|otti|ottaisin|otetaanko|annan|annat|antaa|annetaan|antakaa|anna|annathan|antaisin|annoin|annoit|antoi|antaisit|annatko", en=r"take|takes|taking|takin|taken|took|give|gives|giving|given|givin|gave|gimme", ei=r"\banna (?:kaisa|mari|liisa|leena|maija|karenina|abreu|puu|ja|lee|riikka|eerika|maria|kaarina|on\b|erika|sofia|stesia|k\b)|^anna$|\b(?:rakas|pikku|oi|hei|voi|boten|pieni|santa|nimeni on) anna\b|\banna-\w|\btake (?:five|6|six|two|one|\d)$|\bdouble take|\bgive ?away")
s("s8-biisi-menna", fi=r"mennä|menen|menet|menee|mennään|menevät|menin|meni|menny|mennyt|meen|meet|mee|menköön|menit|menisin|menis|mentiin|meetkö|menetkö|lähteä|lähde|lähden|lähdet|lähtee|lähdetään|lähdetäänkö|lähti|lähdin|lähdit|lähtisin|lähtisit|lähtisitkö|lähtis|lähtenyt|lähtevät|lähdetkö|lähetään|lähetäänkö|lähe|lähen|lähetkö", en=r"go|goes|going|goin|gone|leave|leaving|leavin|left|go-go|go's", ei=r"\blähde(?:n)?(?: |$)(?=vesi|vettä)|\bnuoruuden lähde|\belämän lähde|\bilon lähde|\blähde$|\bgo[- ]go|\bleft (?:hand|foot|side|right|behind|4|to right|or right|turn|bank|lane|of|eye|wing|field)|\bright left|\bleave(?:s)? of|\bto the left|\bpokemon go|\bkuin lähe|\btree leave|\bright and left|\bfrom left|\bvoi olla\b|\blähe(?:mmä|kk|t)|^leaves|\bleft$(?<=the left)|\bturn(?:ed|s|ing)? left|\bveden lähde|\brakkauden lähde|\blähe(?:llä|lle)")
s("s8-biisi-sweet", fi=r"karkki\w*|karkit|karkin|karkkia", en=r"sweet|sweets|sweeter|sweetest|sweethearts?|sweetie|sweetness|sweetly|sugar|sugar's|honey|honey's|candy|candyman|candyland|honeybee|honeycomb|honeysuckle|sugarcane|sugartown|sugarcoat|sugarcoated|bittersweet", kaikki=r"candy|sugar")
s("s8-biisi-takaisin", fi=r"takaisin|takasin|takas|taas|taaskin|takaisinkaan", en=r"back|again|back's|comeback|payback", ei=r"\bback (?:door|seat|street|bone|pack|yard|stage|to front|porch|side|room|alley)|\bnickelback|\bon (?:my|your|his|her|the) back\b(?! )|\bbareback|\bbreak(?:s|ing)? (?:my|your) back|\bhunch|\bbaby got back|\b(?:my|your|his) back\b$|\bbroke back|\bback ?beat|\bback ?water|\bback ?wood|\bfat back|\bleather ?back|\bback pain")
s("s8-biisi-rikki", fi=r"rikki|rikkinäi\w*|rikkoutu\w*|rikottu|rikotut|rikoit|särky\w*|särje\w*|särkee|särkenyt|särki|särkyneet|särkynyt|särkyny|särkymätön|särjit|särkeä|särkien", en=r"break|breaks|breaking|breakin|broken|broke|heartbreak\w*|unbreak|unbroken|unbreakable|breakable|breaker|breakup|breakdown|brokenhearted|breakaway|breakthrough|heartbreak's|breaker's|icebreaker|daybreak|break's", ei=r"\bbreak ?(?:dance|fast|beat)|\bspring break|\bsärkän|\blunch break|\bcoffee break|\btoo broke|\bbroke (?:ass|boy|boi|bitch|as)|\bgoing broke|\bflat broke|\bi'?m broke|\bgive me a break|\bgimme a break|\bbreak ?fast")
s("s8-biisi-usko-toivo", fi=r"usko|uskon|uskoa|uskot|uskoo|uskokaa|uskoin|uskoit|uskotko|uskonsa|uskoni|uskooks|uskollin\w*|uskoton|uskomaton|uskomatonta|uskoisin|toivo|toivoa|toivon|toivoo|toivoton|toivottomuu\w*|toivotko|toivot|toivoisin|toivossa|toivonkipinä|epätoivo\w*|toivoni|toivotaan|toivoisit|toivomus|toivorikas\w*", en=r"believe|believes|believed|believer|believers|believing|believin|unbelievable|faith|faithful|faithfully|faith's|faithless|hope|hopes|hope's|hopeful|hopefully|hopeless|hopelessly|hoping|hopin|hoped|hopelessness", kaikki=None, ei=r"\btoivo kuula|\btoivo kärki|\bfaith (?:hill|no more|evans)|\bbob hope|\btoivotan")
s("s8-biisi-ovi", fi=r"ovi|oven|ovet|ovea|ovella|ovelta|ovelle|ovien|ovesta|oveen|oveni|ovellani|ovia|ovikello\w*|(?:etu|taka|ulko|koti|saunan|ladon|parveke|sivu|kellarin|pihan|väli)ovi|ikkuna\w*|ikkunoi\w*|ikkunalaud\w*", en=r"doors?|door's|doorway|doorstep|doorbell|backdoor|windows?|window's|windowsill|outdoor|outdoors|indoors|trapdoor|windowpane", ei=r"\bvaikka|\bpovi|\bkovi|\bsovi|\btarjo ovi|\bwindows (?:9|x)|\brovi|\bmanovi")
s("s8-biisi-odottaa", fi=r"odot(?:a|an|at|ti|in|it|taa|taja\w*|etaan|akaan|akoon|us|in|tavat|tele\w*|taisin|ettu|ettiin|tanut|tava|ellaan|athan|athan|atko|usta|uksen|telua|ellessa|taessa|tamaan|takaa)|oottaa|oota|ootan|ootat|ootas", en=r"wait|waiting|waitin|waits|waited|await|awaits|awaiting|wait's", ei=r"\btom waits|\bootan? oo")
s("s8-biisi-muistaa", fi=r"muista|muistan|muistat|muistaa|muistatko|muistathan|muistaakseni|muistaen|muistavat|muistetaan|muistanko|muistelen|muistele|muistella|muistellaan|muistelee|muistit|muistin|muistaisin|muistaisit|unohda\w*|unohta\w*|unohdin|unohdit|unohti|unohtu\w*|unohdu\w*|unohdetaan|unohdettu\w*|unohdet\w*", en=r"remember|remembers|remembered|remembering|rememberin|remembrance|forget|forgets|forgetting|forgot|forgotten|unforgettable|unforgotten|forgetful", ei=r"\bmuistin (?:mu|ta|jäl|ark)|\bforget-me-not")
s("s8-biisi-nukkua", fi=r"nuku\w*(?<!nukutus)|nukku\w*|nukah\w*|nukut\w*|uni|unen|unet|unia|unta|uneen|unelle|unessa|unissa\w*|unissani|unesta|unten|unien|unihiek\w*|unilaulu\w*|unikuva\w*|uneton|unettom\w*|unettoma|uneni|unessani|unessain|herätä|herää|herään|heräät|heräsin|heräsi|heräsit|herätys|herätyskello\w*|heräämme|heräävät|herättää|heräätkö|herätkää|heräämin\w*", en=r"sleep|sleeps|sleeping|sleepin|sleepless|sleepy|sleeper|asleep|sleepwalk\w*|sleepyhead|sleepover|wake|wakes|waking|wakin|woke|awake|awaken|awakening|awakened|woken|slept|oversleep|sleepwalker", ei=r"\bunta (?:\d|gleep)|\bin the wake|\bnukku(?:koti|vieru)|\bwake (?:of|forest|board)|\bunikko")
s("s8-biisi-puhua", fi=r"puhu|puhua|puhun|puhut|puhuu|puhutaan|puhuin|puhuit|puhuvat|puhukaa|puhuisin|puhuttiin|puhunut|puhutko|puhutaanko|puhumatta|puhumaan|puhuttais|sano|sanoa|sanon|sanot|sanoo|sanoi|sanoin|sanoit|sanokaa|sanotaan|sanottiin|sanottu|sanoivat|sanoisin|sanoisit|sanonut|sanoiko|sanoitko|sanottava\w*|sanonko|sanovat|sanomatta|kerro|kerron|kerrot|kertoa|kertoo|kertoi|kertokaa|kerrotaan|kerrottu|kertoisin|kertoisit|kertovat|kerrothan|kerroppa|kertonut|kerrottiin|kerronko|kerrotko", en=r"say|says|saying|sayin|said|tell|tells|telling|tellin|told|talks?|talking|talkin|talked|talker|talkative", ei=r"\bwilliam tell|\bkerrot (?:\d)")
s("s8-biisi-katsoa", fi=r"katso|katson|katsot|katsoo|katsoa|katsoi|katsoin|katsoit|katsotaan|katsokaa|katsovat|katsellaan|katselen|katselee|katsella|katselin|katsele|katsoessani|katsomaan|katselija\w*|katsotko|katsoisin|katsoisit|katsottiin|katsoppa|katsopa|katsottuna|katsoen|katsottu|katsahda|näen|näet|näkee|nähdä|nähdään|nähty|nähnyt|nähny|nähdäänkö|nähdessäni|nähnytkään|näkisin|näkisit|näkevät|näetkö|näethän|näkemään|nähtiin|nähdähän", en=r"look|looks|looking|lookin|looked|looks'|see|sees|seen|seeing|saw|watch|watching|watches|watchin|watched|watchin'", ei=r"\blook ?alike|\bchain ?saw|\bsee ?saw|\bwrist ?watch|\bbuzz ?saw|\bwatch ?(?:man|dog|tower)|\bapple watch|\bnight ?watch|\bpocket watch|\bholy see|\bstop ?watch|\brolex|\b(?:good|new|that|my|your) looks?$|\bwatch out")
s("s8-biisi-feel", en=r"feel|feels|feeling|feelings|feelin|felt|feeling's|feelgood|feel's", kaikki=r"feeling")
s("s8-biisi-stop", fi=r"lopeta|lopetan|lopetetaan|lopettaa|lopetat|lopettakaa|lopetetaanko", en=r"stop|stops|stopped|stopping|stoppin|nonstop|unstoppable|stay|stays|stayin|staying|stayed|stay's", kaikki=r"stop", ei=r"\bbus stop|\btruck ?stop|\bwhistle stop|\bstop ?watch|\bstop ?light|\bshort stop|\bpit ?stop|\brest stop")
s("s8-biisi-paras", fi=r"paras|parhaa\w*|parhai\w*|parasta|parempi|parempaa|paremman|paremmat|paremmin|parempia|parempiin|paremmassa|paremmaksi|parempana|parhain|parhautta|paremmalta", en=r"best|better|best's|bestest|bestie", ei=r"\bpete best|\bbetter midler|\bparhaillaan|\bparhaat? \d")
s("s8-biisi-radio", fi=r"radio|radion|radiossa|radiosta|radiot|radiota|radioon|radioaalto\w*|autoradio\w*|video|videon|videot|videolla|televisio\w*|televisiossa|tv|telkkari\w*|telkkarissa|telkkarista", en=r"radio|radios|radio's|video|videos|television|televisions|tv|tvs|mtv|radioactive", kaikki=r"radio|radioactive|video|tv", ei=r"\btv on the radio|\bmusic video$")
s("s8-biisi-liike", fi=r"hyppää\w*|hyppäs\w*|hypät\w*|hyppy|hypyn|hyppyjä|hypi|hyppiä|hyppii|hypitään|hypin|hyppelee|hyppivät", en=r"jump|jumps|jumping|jumpin|jumped|jumper|jumpstart|move|moves|moving|movin|moved|shake|shakes|shaking|shakin|shaker|shaken|shakedown|shaky|move's", kaikki=r"jump|shake", ei=r"\bmilk ?shake|\bprotein shake|\bjumpsuit|\bbunny ?hop")
s("s8-biisi-jos", fi=r"jos|jospa|josko", en=r"if|if's|ifs", ei=r"\bjos van")
s("s8-biisi-kun", fi=r"kun", en=r"when|when's", ei=r"\bkung")
s("s8-biisi-nyt", fi=r"nyt|nytkin", en=r"now|now's", ei=r"\bnow that's what")
s("s8-biisi-auto", fi=r"auto|auton|autoa|autolla|autoja|autossa|autosta|autoni|autot|autoon|autoradio\w*|\w+auto|ajaa|ajetaan|ajoin|ajelen|ajellaan|ajelee|ajoi|ajavat|ajelulle|ajeluu?\w*|ajetaanko", en=r"cars?|car's|drive|drives|drivin|driving|driver|drivers|driver's|drove|driven|ride|rides|ridin|riding|rider|riders|rode|joyride|ride's|racecar|overdrive|carpool|rider's", ei=r"\bajaa? (?:hiuk|parta|parran|karvat|takaa|pois|hulluksi|asiaa|säären)|\bparta|\bdrive ?(?:me|you|us|him|her)(?: \w+)? (?:crazy|insane|mad|wild)|\bdrives? me (?:crazy|insane|mad|wild)|\bsex ?drive|\bhard ?drive|\bflash ?drive|\bbride|\bautopilot|\bauto-?tune|\bkari|\b(?:drive|driving|drivin'?) (?:me|you|a man)")
s("s8-biisi-taalla", fi=r"täällä|täälä|täällähän|täälläkin|siellä|siellähän|sielläkin|tuolla|tuollapäin", en=r"here|there|here's|there's|there'll|there'd|here'll", ei=r"\bovertheretik|\btuolla (?:tavalla|lailla|tavoin|asenteella)")
s("s8-biisi-vain", fi=r"vain|vaan|vainko", en=r"only|just|just's", ei=r"\bvaanii|\bvain(?:o|aja)|\bjust (?:blaze)|\bjust(?:ice|in)")
s("s8-biisi-ilman", fi=r"ilman|kanssa|kanssasi|kanssani|kanssas|kanssain|kanssamme|kanssaan|kanssain", en=r"with|without|witout|w/o", ei=r"\bilman (?:valta|halki|haltija|tuuli|suunta|linnut|lintu|lämpö|kosteus|saaste|laatu|täytti)")
s("s8-biisi-yksi", fi=r"yksi|yhden|yks|yhdelle|yksikin|yhtenä|yhdestä|yhdeksi", en=r"one|one's", kaikki=None, ei=r"\bone direction|\byks\.")
s("s8-biisi-mita", fi=r"mitä|mikä|mitäs|mitäpä|mikäs|mikäpä|mitähän|mikähän|mitäköhän|mitästä", en=r"what|what's|what'll|whatcha|whats|what'd|what're", ei=r"\bmikä(?:li)")
s("s8-biisi-kuin", fi=r"kuin|niinku|niinkuin", en=r"like|likes|like's")
s("s8-biisi-yhdessa", fi=r"yhdessä|yhes|meidän|meijän|meitä|meille|meidät|meissä|meillä|meistä|meihin|meidänkin|meidäthän", en=r"we|we'll|we're|we've|we'd|together|we's|togetherness", ei=r"\byhdessä (?:päivässä|yössä|hetkessä|illassa|huoneessa|kohden|kohtaa)|\bwe the kings")
s("s8-biisi-ylla", fi=r"yli|ylitse|alla", en=r"over|under|underneath|under's", ei=r"\balla (?:känsl|fine|mia|radio|domenica|bara|faccia|vill|har|kan|är|dessa|vi|de|dom|marcia|turca)|\ber alla|\bylioppil|\b(?:för|till|med|och|vi|för) alla|\byli(?:-|lauta|opisto|mieli)")
s("s8-biisi-loppu", fi=r"alku|alun|alussa|alusta|alkuun|alkaa|alkoi|alkavat|alkaen|alkanut|alkavan|loppu|loppua|loppuu|loppuun|loppunut|loppui|loppuvat|loppuukin|loppuiko|loppuuko|loppumaton|loppumatonta|loppuisi|loppumattomiin|lopun|lopu|lopussa|lopulta|lopuksi|loputon|loputtomasti|loputtoman|loputtomiin|loputonta|loppuunpalanut", en=r"starts?|started|starting|startin|starter|begins?|beginning|beginnings|began|begun|end|ends|ending|endings|ended|endless|endlessly|unending|endin|beginner|end's", ei=r"\bweek ?end|\bupside|\bback end|\bwest end|\brear end|\blow end|\bhead start|\bkick ?start|\beast end|\bfriend|\b(?:sillan|kuun|kannen|minun|sun|mun|kengän) alusta\b")
s("s8-biisi-voima", fi=r"voima|voimaa|voiman|voimani|voimat|voimakas|voimakkaam\w*|voimalla|voimasi|voimasta|voimaton|voimia|voimattom\w*|voimansa|voimien|(?:tahdon|rakkauden|tyttö|elämän|sisun|taika|luonnon|veto|supervoim\w*)voima|supervoima\w*|vahva|vahvat|vahvan|vahvaa|vahvempi|vahvemmin|vahvempaa|vahvoja|vahvasti|vahvana|vahvuus|vahvuutta|vahvin|heikko|heikon|heikkoa|heikot|heikkoja|heikkous|heikkoutta|heikkouden|heikkouteni|heikoilla|heikompi|heikoimm\w*|heikkona|heikkoudet", en=r"power|powers|power's|powerful|powerless|superpowers?|firepower|horsepower|powerhouse|overpower|willpower|strong|stronger|strongest|strength|weak|weaker|weakness|weaknesses|weakest|headstrong|strongman|strongly", ei=r"\baustin powers|\bjäitä|\bpower ?(?:ranger|point|puff|play|trip|nap|couple|lines?)|\bvoima(?:la|tie)|\blouis armstrong|\bperipower")
s("s8-biisi-herra", fi=r"herra|herran|herrat|herralle|herraa|herrain|herrasmie\w*|herroja|herrojen|rouva|rouvan|rouvat|rouvalle|rouvaa|rouvia|neiti|neidin|neito|neidon|neitonen|neitokai\w*|neidit", en=r"lady|lady's|ladies|ladies'|landlady|first-lady|mr|mister|mrs|miss|ms|ladykiller|mr's", kaikki=r"mr|mister|lady|mrs", ei=r"\b(?:i|we|you|i'll|gonna|'ll|will|don't|i'm|really|to|not|never|can't|always|they|didn't|won't|should|i'd|would|gon|might|still|ya|you'll|she'll|he'll|cause|and|who|they'll|do|does|did|just|a|near|hit or|else|that|even|people|things|friends|already|boy|much|we'll|girls|hit and|must|so|dont|gone|y'all|if|baby|let's|u|swing and|ima|imma|cant) miss\b|\bmiss (?:you|me|ya|the|my|your|this|it|us|him|her|u|out|that|a|those|them|these|being|having|love|when|how|our|all|no|and|y'all|every|home|what|one|this|cha|not|god|his|is|loving|old|talking|so|sometimes|everything|kissing|or|u's|calling)\b|\bmiss$|\blady ?(?:gaga|bug|bird|antebellum)|\bherranjestas|\bms\.? (?:dos|13)|\bhyvä herra jestas")
s("s8-biisi-ihmiset", fi=r"ihminen|ihmise\w*|ihmisi\w*|ihmistä|ihmisten|ihmisyys|ihmisyyttä|ihmiskunta|ihmiskunnan|ihmissuhde\w*|ihmisyyden|(?:yli|kesä|yö|ali|perus|aamu|ilta|lähi|kissa|koira)ihmi(?:nen|set)|ihmis(?!ä\b)\w+", en=r"people|people's|peoples|humans?|human's|humanity|humankind|superhuman|humanoid|inhuman|somebody|somebody's|everybody|everybody's|everybodys", ei=r"\bihmissu(?:den|si|det)|\bvillage people|\bihmissyö|\bforster the people|\bhuman (?:league)|\bm people")
s("s8-biisi-tama", fi=r"tämä|tää|tämän|tän|tässä|tästä|tähän|tämähän|tämäkin|täähän|tääkin|tämähän|tällä|tältä|tälle", en=r"this|that|that's|this's|that'll|that'd|this'll|thats|that's", ei=r"\btällä(?:kää|ry)|\btän (?:tän)")
s("s8-biisi-ihana", fi=r"ihan(?:a|aa|an|at|ia|in|inta|alla|ista|uus|uutta|uuden|ammat|uuksien|asti|uuksia|assa|asta|alta|aks)|söpö\w*", en=r"pretty|prettier|prettiest|lovely|loveliest|lovelier", kaikki=None, ei=r"\bpretty (?:much|good|well|fly|soon|sure|damn|bad|please|boy floyd|maids|ricky|reckless|lights)|\bpretty-ish|\bpretty(?:-| )pretty(?:-| )pretty good|\bihan (?:a|in)\b")
s("s8-biisi-kuva", fi=r"kuva|kuvan|kuvat|kuvia|kuvassa|kuvaa|kuvasi|kuvani|kuvasta|kuvien|kuvassani|valokuv(?:a|an|at|ia|assa|asi|aaja|asta|auksellinen|aamo)\w*|muotokuva\w*|omakuva|peilikuva\w*|kuvajaise\w*|unikuva\w*|taivaskuva|kuvakirja\w*|alastonkuv\w*|passikuva|kesäkuva|kuvakortti|peili|peilin|peilit|peiliin|peilissä|peilistä|peiliä|peilikuva", en=r"pictures?|picture's|photos?|photographs?|photography|mirrors?|mirror's|mirrorball|photobooth|picturebook|photogenic", ei=r"\bmotion picture|\bpeili(?:kari|tyyni)")
s("s8-biisi-kuningas", fi=r"kunin(?:gas|gasten|kaan|kaat|kaalle|kaallinen|kaiden|kaita|kaana)|kuningatar|kuningattar\w*|kuningaskun\w*|kuningaskobra\w*|\w+kuningas|\w+kuningatar|prinsess\w*|prinssi|prinssin|prinssiä|prinssille|prinssit", en=r"kings?|king's|queens?|queen's|princes?|prince's|princess|princesses|kingdom", ei=r"\bburger king|\bkanye|\bb\.?b\.? king|\bking (?:size|kong)|\bdairy queen|ruusu(?:nen|sen)")
s("s8-biisi-ruusu", fi=r"ruusu(?!vuo|la|nen|sen|set)\w*|\w+ruusu|\w+ruusut|kukka|kukan|kukat|kukkaa|kukkia|kukkien|kukkani|kukista|kukilla|kukkanen|kukkaset|kukkaloisto|kukkameri|(?!hu)\w+kukka|\w+kukat", en=r"roses?|rose's|flowers?|flower's|sunflowers?|wildflowers?", ei=r"\brose (?:up|to|above|from|again|tremain)|\bsun rose|\baxl rose|\bi rose")
s("r8-joululaulu-joulu", kaikki=r"joulu\w*|\w+joulu(?:n)?")
SANASAANNOT["r8-lastenlaulu-elain"] = SANASAANNOT["nimet-elain"]
s("s8-biisi-alku-ei-en", lause={"fi": r"^\W*(?:ei|en)\b(?!-)"}, maa="fi")
s("s8-biisi-alku-ma", lause={"fi": r"^\W*(?:mä|mää|minä)\b(?!-)"}, maa="fi")
s("s8-biisi-alku-sa", lause={"fi": r"^\W*(?:sä|sää|sinä)\b(?!-)"}, maa="fi", ei=r"^\W*sää(?:tä|n|\b(?=.*(?:muuttu|ennust|kylm|on\b)))")
s("s8-biisi-alku-i", lause={"en": r"^i(?:'m|'ll|'ve|'d)?\b(?![-.*]|'ma|'n)"}, ei=r"^i(?:i|,| &|$)")
s("s8-biisi-alku-the", lause={"en": r"^the\b(?!-)"})
s("s8-biisi-alku-you", lause={"en": r"^you(?:'re|'ve|'ll|'d)?\b(?!-)"})
s("s8-biisi-alku-my", lause={"en": r"^my\b(?!-)"})
s("s8-biisi-alku-love", lause={"en": r"^love\b(?!-|')"})
s("s8-biisi-alku-we", lause={"en": r"^we(?:'re|'ve|'ll|'d)?\b(?!-)"})


# Kysymys koskee vain tietyn lajin lauluja: biisin pitää olla tällä listalla.
VAIN_LISTALTA = {"r8-lastenlaulu-elain": "laulut-lasten", "r8-joululaulu-joulu": "laulut-joulu"}


def _sana(kid, b):
    """Osuuko biisin jokin sana tai lause kysymyksen sääntöön."""
    r = SANASAANNOT[kid]
    if kid in VAIN_LISTALTA and VAIN_LISTALTA[kid] not in b.listat:
        return False
    if r["maa"] == "fi" and not b.fi or r["maa"] == "ulk" and not b.ulk:
        return False
    osuu = any((r["kaikki"] and r["kaikki"].match(w)) or (r.get(k) and r[k].match(w)) for w, k in b.sanat) \
        or any(k in r["lause"] and r["lause"][k].search(b.p) for k in b.kielet)
    return bool(osuu) and not (r["ei"] and r["ei"].search(b.p))


# ---------------------------------------------------------------- rakennesäännöt
def _ilman_tarkkeita(n):
    """(alku, alku ilman the-sanaa): merkkien alkumerkit ja tarkkeet pois."""
    n = re.sub(r"^\W+", "", "".join(c for c in unicodedata.normalize("NFD", n) if unicodedata.category(c) != "Mn"))
    return n, re.sub(r"^the ", "", n)


def _alku(kirjain, maa):
    def f(b):
        if b.maa != maa and not (maa == "fi" and b.fi and b.kielet[0] == "fi") or maa == "ulk" and b.fi and b.kielet[0] == "fi":
            return False
        return b.alku[0].startswith(kirjain) or b.alku[1].startswith(kirjain)
    f.kirjain = kirjain
    return f


def _maarasanat(b):
    return [w for w in b.ydin.split() if SANA.search(w)]


def _kaksi(maa):
    kansa = _alku("", maa)
    return lambda b: kansa(b) and len(_maarasanat(b)) == 2 and len(b.ydin.split()) == 2 and "(" not in b.p


def _toisto(b):
    w = [x for x in SANA.findall(b.ydin) if len(x) > 1 and not x.isdigit()]
    return len(w) > len(set(w))


RAKENNE = {
    "nimet-yksisana": lambda b: "(" not in b.p and bool(re.fullmatch(r"[^\W_][^\s/,]*", b.p)) and bool(re.search(r"[^\W\d_]{2}", b.p)) and b.p.count("-") < 2,
    "r8-biisi-viisi-sanaa": lambda b: len(_maarasanat(b)) >= 5,
    "r8-biisi-lyhyt": lambda b: "(" not in b.p and 1 <= len(re.findall(r"[^\W_]", b.p)) <= 4 and bool(re.search(r"[^\W\d_]", b.p)),
    "r8-biisi-toisto": _toisto,
    "uudet-fi-kaksi-sanaa": _kaksi("fi"),
    "uudet-ulk-kaksi-sanaa": _kaksi("ulk"),
}
for _k in "vjeo":
    RAKENNE["r8-biisi-fi-" + _k] = _alku(_k, "fi")
for _k in "skmtphal":
    RAKENNE["uudet-fi-biisi-" + _k] = _alku(_k, "fi")
    RAKENNE["uudet-ulk-biisi-" + _k] = _alku(_k, "ulk")
for _k in "rni":
    RAKENNE["s8-biisi-fi-" + _k] = _alku(_k, "fi")
for _k in "bcdwirngf":
    RAKENNE["s8-biisi-ulk-" + _k] = _alku(_k, "ulk")

SAANNOT = {**{k: (lambda b, k=k: _sana(k, b)) for k in SANASAANNOT}, **RAKENNE}


def kelpaa(kid, nimi, maa="", kieli=None):
    """Yksittäinen kokeilu: kelpaa("nimet-aurinko", "Sun oma", "fi", "fi") -> False."""
    return SAANNOT[kid](Biisi(nimi, maa == "fi", maa == "ulk", None, (kieli,) if kieli else (), listat=tuple(VAIN_LISTALTA.values())))


# ---------------------------------------------------------------- lähdelistat
SUOM_EI = {"biisit-abba", "biisit-queen", "biisit-the-beatles"}      # ulkomaiset biisit-listat
LAHDE = re.compile(r"(perinne-biisit-|perinne-(fi|ulk)-|perinne-(iskelma|tangot)$|hitit-biisit$|ulkom-(\w+biisi|espanjankielinen|grammy)$|uudet-(kirjain|kaksisanaa|vanha)-|"
                   r"uudet-kieli-|biisit-|bm-|tutut-|euroviisut-kappaleet$|laulut-|kisat-vainelamaa-biisi$|tapahtumat-(umk|emma)-biisit$|teema-(eurodance-biisi|humppa|valssi)$)")


def lahteen_maa(lid, tagit):
    """Artistin maa listasta: "fi", "ulk" tai "" (ei tiedossa)."""
    if lid == "hitit-biisit":
        return "fi" if "suomi" in tagit else "ulk" if "ulko" in tagit else ""
    if lid == "euroviisut-kappaleet":
        return "fi" if "Q33" in tagit else "ulk" if any(t[:1] == "Q" for t in tagit) else ""
    if lid in SUOM_EI or lid.startswith(("bm-", "ulkom-", "perinne-ulk", "perinne-biisit-ulk")) or lid.endswith("-ulk") or lid == "tutut-aqua":
        return "ulk"
    if lid.startswith(("biisit-", "perinne-", "tutut-bomfunk", "tapahtumat-")) or lid.endswith("-fi"):
        return "fi"
    return ""


def lahteen_kieli(lid, tagit):
    if "suomeksi" in tagit or "k-fi" in tagit or lid == "laulut-joulu" and "suom" in tagit or lid in ("laulut-kansan", "laulut-isanmaa", "perinne-tangot", "perinne-iskelma"):
        return "fi"
    if "englanniksi" in tagit or "k-en" in tagit:
        return "en"
    if lid in ("ulkom-espanjankielinen", "uudet-kieli-saksa", "uudet-kieli-ruotsi") or any(t.startswith("k-") for t in tagit):
        return "muu"
    return None


def _kirjoituspoistot(kansio, nrm):
    """Käsin poistetut (pois, tagi_pois) eivät saa palata säännöllä."""
    pois, tagi = defaultdict(set), defaultdict(set)
    for f in sorted(Path(kansio).glob("*.json")):
        d = json.loads(f.read_text())
        for l, nimet in d.get("pois", {}).items():
            pois[l] |= {nrm(n) for n in nimet}
        for l, x in d.get("tagi_pois", {}).items():
            for n, tagit in x.items():
                tagi[l] |= {(nrm(n), t) for t in tagit}
    return pois, tagi


def tunniste(teksti):       # sama kuin tee_peli.py:n tunniste()
    h = 2166136261
    for c in teksti.encode():
        h = ((h ^ c) * 16777619) & 0xFFFFFFFF
    n, out = h, ""
    while n:
        n, r = divmod(n, 36)
        out = "0123456789abcdefghijklmnopqrstuvwxyz"[r] + out
    return out or "0"


def kokoa(LISTAT, nrm, kaytossa):
    """Kaikki pelin biisit: avain -> {nimi, maat, osuus, karki, al, kieli}."""
    biisit, opetus = {}, {"fi": [], "en": [], "muu": []}
    listat = sorted((l for l in LISTAT if l in kaytossa and LAHDE.match(l)), key=lambda l: -len(LISTAT[l]))
    for lid in listat:
        rivit = sorted(LISTAT[lid], key=lambda r: -r["pop"])
        n = len(rivit)
        iso = n >= 2000
        if iso:
            osuudet = [i / n for i in range(n)]
        else:
            # Artistin 70 biisin listan kärki ei ole yhtä tuttu kuin koko maan kärki:
            # sijan osuus muunnetaan yhteisten biisien avulla yleislistan osuudeksi.
            osat = [(i, biisit[k]["osuus"]) for i, r in enumerate(rivit) if (k := nrm(r["nimi"])) in biisit and biisit[k]["iso"]]
            osuudet = []
            for i in range(n):
                j = bisect.bisect_left(osat, (i, 0))
                lahi = sorted(x[1] for x in osat[max(0, j - 4):j + 4])
                osuudet.append(max(lahi[len(lahi) // 2], 0.002) if lahi else 0.3 + 0.7 * i / n)
        for i, r in enumerate(rivit):
            avain = nrm(r["nimi"])
            if not avain:
                continue
            tagit = r.get("tagit") or ()
            maa, kieli = lahteen_maa(lid, tagit), lahteen_kieli(lid, tagit)
            b = biisit.get(avain)
            if b is None:
                b = biisit[avain] = {"nimi": r["nimi"], "maat": {}, "listat": set(), "osuus": osuudet[i], "karki": False, "al": set(), "kielet": Counter(), "iso": iso}
            elif iso and b["iso"] or not iso and not b["iso"]:
                b["osuus"] = min(b["osuus"], osuudet[i])
            b["listat"].add(lid)
            if maa:
                b["maat"][maa] = min(osuudet[i], b["maat"].get(maa, 9))
            if kieli:
                b["kielet"][kieli] += 1
                opetus[kieli].append(r["nimi"])
            elif lid in ("ulkom-usa-biisi", "ulkom-brittibiisi", "ulkom-kantribiisi") or lid.startswith("bm-") and lid not in ("bm-shakira", "bm-rammstein", "bm-celine-dion"):
                opetus["en"].append(r["nimi"])
            b["karki"] |= iso and i < KARKI
            b["al"].update(r.get("al") or ())
    return biisit, Kieli(opetus)


def taydenna(LISTAT, K, nrm, korjaukset=TASSA / "data/korjaukset", loki=None):
    """Lisää säännöillä puuttuvat biisit kysymysten listoille (muuttaa LISTAT:ia).

    Palauttaa {kysymys-id: lisättyjen määrä}. loki: dict, johon kerätään
    kysymyksittäin [(nimi, "uusi"/"tagi", sija-arvio)]."""
    roskat = gc.isenabled()
    gc.disable()        # paljon pieniä olioita, ei syklejä: roskienkeruu vain hidastaisi
    try:
        return _taydenna(LISTAT, K, nrm, korjaukset, loki)
    finally:
        if roskat:
            gc.enable()


def _taydenna(LISTAT, K, nrm, korjaukset, loki):
    biisit, tunnista = kokoa(LISTAT, nrm, {q["l"] for q in K})
    pois, tagi_pois = _kirjoituspoistot(korjaukset, nrm)
    kysymykset = [q for q in K if q["id"] in SAANNOT]
    # Sanasäännöt lasketaan kerran jokaiselle eri sanalle, ei biiseittäin.
    sanoille = [q["id"] for q in kysymykset if q["id"] in SANASAANNOT]
    lauseet = {k: [(i, SANASAANNOT[i]["lause"][k].search) for i in sanoille if k in SANASAANNOT[i]["lause"]] for k in ("fi", "en", "muu", "?")}
    muisti = {}

    def sanan(w, k):
        o = muisti.get((w, k))
        if o is None:
            o = muisti[(w, k)] = [i for i in sanoille if (r := SANASAANNOT[i]) and
                                  (r["kaikki"] and r["kaikki"].match(w) or r.get(k) and r[k].match(w))]
        return o

    osumat = defaultdict(list)
    rakenteet, kirjaimet = [], defaultdict(list)
    for q in kysymykset:
        f = RAKENNE.get(q["id"])
        if f:
            (kirjaimet[f.kirjain] if hasattr(f, "kirjain") else rakenteet).append((q["id"], f))
    for avain, x in biisit.items():
        nimi = x["nimi"]
        if not kunnossa(nimi) or len(avain) < 2 and not avain.isalnum():
            continue
        b = Biisi(nimi, "fi" in x["maat"], "ulk" in x["maat"], tunnista, tuple(x["kielet"]) if len(x["kielet"]) == 1 else (),
                  min(x["maat"], key=x["maat"].get) if x["maat"] else "", x["listat"])
        if not b.sanat:
            continue
        ehd = {i for w, k in b.sanat for i in sanan(w, k)}
        for k in set(b.kielet):
            ehd.update([i for i, etsi in lauseet[k] if etsi(b.p)])
        for i in ehd:
            if _sana(i, b):
                osumat[i].append(avain)
        for i, f in rakenteet + [x for c in {b.alku[0][:1], b.alku[1][:1]} for x in kirjaimet.get(c, ())]:
            if f(b):
                osumat[i].append(avain)

    maarat = {}
    nimella, aliaksella, jaot = {}, {}, {}
    for q in kysymykset:
        lid, kid = q["l"], q["id"]
        lista = LISTAT.get(lid)
        if lista is None:
            continue
        if lid not in nimella:
            nimella[lid] = {nrm(r["nimi"]): r for r in reversed(lista)}
            aliaksella[lid] = {a: r for r in lista for a in r["al"]}
        N, A = nimella[lid], aliaksella[lid]
        tagit = [g[0] for g in q.get("e", {}).get("t", [])]
        alku = q.get("e", {}).get("a")
        ryhmat = q.get("e", {}).get("t", [])
        omat = lista
        if ryhmat:
            if lid not in jaot:     # tagi -> rivit; kysymyksen omat lisäykset eivät muuta muiden tageja
                jaot[lid] = defaultdict(list)
                for r in lista:
                    for x in set(r["tagit"]):
                        jaot[lid][x].append(r)
            omat = [r for x in ryhmat[0] for r in jaot[lid][x] if all(any(t in r["tagit"] for t in g) for g in ryhmat[1:])]
        if alku:
            omat = [r for r in omat if (n := nrm(r["nimi"])).startswith(alku) or n.startswith("the " + alku)]
        pop = sorted((r["pop"] for r in omat), reverse=True)
        if not pop:
            continue
        # Kohdelistan asteikko: miten suosio kulkee samojen biisien tuttuuden mukaan.
        yht = sorted((biisit[a]["osuus"], r["pop"]) for r in omat if (a := nrm(r["nimi"])) in biisit)
        osuudet = [y[0] for y in yht]
        laskeva = [-y for y in pop]
        katto = pop[min(KARKI, len(pop)) - 1] * 0.97
        uudet = []
        for avain in osumat[kid]:
            x = biisit[avain]
            if avain in pois[lid]:
                continue
            r = N.get(avain)
            if r is not None:
                puuttuu = [t for t in tagit if t not in r["tagit"] and (avain, t) not in tagi_pois[lid]]
                if puuttuu and len(puuttuu) == len([t for t in tagit if t not in r["tagit"]]):
                    r["tagit"] = sorted({*r["tagit"], *puuttuu})
                    uudet.append((x["nimi"], "tagi", sum(p > r["pop"] for p in pop[:KARKI]) + 1))
                continue
            if avain in A or any((avain, t) in tagi_pois[lid] for t in tagit):
                continue        # sama laulu toisella nimellä jo listalla, tai käsin poistettu
            # Lähteensä hännillä oleva biisi menee hännille täälläkin, vaikka naapureita olisi vähän.
            p = pop[min(int(x["osuus"] * len(pop) * (0.6 if yht else 1)), len(pop) - 1)]
            if yht:
                j = bisect.bisect_left(osuudet, x["osuus"])
                lahi = sorted(y[1] for y in yht[max(0, j - 8):j + 8])
                p = min(p, lahi[len(lahi) // 3])
            if not x["karki"]:
                p = min(p, katto)
            r = {"id": tunniste(f"{lid}:{avain}"), "nimi": x["nimi"], "pop": float(f"{max(p, 1e-6):.6g}"),
                 "al": sorted(a for a in x["al"] if a and a not in N and a not in A and a != avain)[:8], "tagit": list(tagit)}
            lista.append(r)
            N[avain] = r
            for a in r["al"]:
                A[a] = r
            uudet.append((x["nimi"], "uusi", bisect.bisect_left(laskeva, -p) + 1))
        lista.sort(key=lambda r: -r["pop"])
        maarat[kid] = len(uudet)
        if loki is not None:
            loki[kid] = uudet
    return maarat


# ---------------------------------------------------------------- testi
def lataa(kansio):
    """Pelin kopio samaan rakenteeseen kuin tee_peli.py:ssä."""
    kansio = Path(kansio)
    kj = json.loads((kansio / "kysymykset.json").read_text())
    LISTAT = {}
    for lid in {q["l"] for q in kj["kysymykset"]}:
        d = {}
        for f in sorted((kansio / lid).glob("*.json")) or [kansio / f"{lid}.json"]:
            for alias, i, nimi, pop, tagit in json.loads(f.read_text()):
                r = d.setdefault(i, {"id": i, "nimi": nimi, "pop": pop, "al": [], "tagit": (tagit or "").split()})
                r["al"].append(alias)
        LISTAT[lid] = sorted(d.values(), key=lambda r: -r["pop"])
    return LISTAT, kj["kysymykset"]


# Nykyisten listojen todennäköiset virheet: sana on listalla väärän kielen merkityksessä.
EPAILYT = {"nimet-aurinko": ("sun", "fi"), "nimet-sina": ("sun", "en"), "nimet-me": ("me", "muu"), "nimet-vari": ("sinister", "en")}


def epailyt(LISTAT, K, nrm):
    """{kysymys-id: [nimi]}: vastaukset, jotka sääntö hylkää väärän kielen takia (ei muuta mitään)."""
    biisit, tun = kokoa(LISTAT, nrm, {q["l"] for q in K})
    ulos = {}
    for q in K:
        if q["id"] in EPAILYT:
            nimet = []
            for r in LISTAT[q["l"]]:
                x = biisit.get(nrm(r["nimi"]))
                if x and all(any(t in r["tagit"] for t in g) for g in q["e"]["t"]):
                    b = Biisi(x["nimi"], "fi" in x["maat"], "ulk" in x["maat"], tun, tuple(x["kielet"]) if len(x["kielet"]) == 1 else ())
                    if EPAILYT[q["id"]] in b.sanat and not SAANNOT[q["id"]](b):
                        nimet.append(r["nimi"])
            ulos[q["id"]] = nimet
    return ulos


def main():
    import random, time
    sys.path.insert(0, str(TASSA))
    from nimet import nrm
    rajaus = re.compile(sys.argv[1] if len(sys.argv) > 1 else "")
    LISTAT, K = lataa(TASSA / "valimuisti/peli2")
    for l in LISTAT.values():
        for r in l:
            r["al"] = [a for a in r["al"] if a != nrm(r["nimi"])]
    ennen = {q["id"]: q["n"] for q in K}
    vaarat = {} if rajaus.pattern else epailyt(LISTAT, K, nrm)
    if "--kattavuus" in sys.argv:       # montako nykyistä vastausta sääntö tunnistaa, ja mitä se ei tunnista
        biisit, tun = kokoa(LISTAT, nrm, {q["l"] for q in K})
        for q in K:
            if q["id"] in SAANNOT and rajaus.search(q["id"]):
                ohi, n = Counter(), 0
                for r in LISTAT[q["l"]]:
                    x = biisit.get(nrm(r["nimi"]))
                    if x is None or not kunnossa(x["nimi"]) or any(t[0] not in r["tagit"] for t in q["e"].get("t", [])) or \
                            q["e"].get("a") and not re.sub("^the ", "", nrm(r["nimi"])).startswith(q["e"]["a"]):
                        continue
                    b = Biisi(x["nimi"], "fi" in x["maat"], "ulk" in x["maat"], tun, tuple(x["kielet"]) if len(x["kielet"]) == 1 else (),
                              min(x["maat"], key=x["maat"].get) if x["maat"] else "", x["listat"])
                    n += 1
                    if not SAANNOT[q["id"]](b):
                        ohi.update({f"{w}/{k}" for w, k in b.sanat})
                        ohi["*"] += 1
                print(q["id"], f"{1 - ohi.pop('*', 0) / max(n, 1):.0%} / {n}", " ".join(f"{w}:{c}" for w, c in ohi.most_common(26)))
        return
    loki, t = {}, time.time()
    maarat = taydenna(LISTAT, K, nrm, loki=loki)
    kesto = time.time() - t
    random.seed(24)
    ulos = [f"Säännöillä täydennettävät biisikysymykset: {len(maarat)} kysymystä, lisäyksiä {sum(maarat.values())}, kesto {kesto:.0f} s",
            f"Ilman sääntöä jätetyt nimikysymykset: " + ", ".join(sorted(q["id"] for q in K if q["id"] not in SAANNOT and re.match(r"(nimet|r8-biisi|s8-biisi|uudet-(fi|ulk))-", q["id"]))), ""]
    for q in K:
        if q["id"] in loki and rajaus.search(q["id"]):
            x = loki[q["id"]]
            karjessa = [n for n, laji, sija in x if sija <= KARKI]
            ulos.append(f"## {q['id']} | {q['k']} | oli {ennen[q['id']]}, lisää {len(x)} (uusia {sum(y[1] == 'uusi' for y in x)}, tageja {sum(y[1] == 'tagi' for y in x)})")
            ulos.append("   " + "; ".join(n for n, *_ in random.sample(x, min(25, len(x)))))
            if karjessa:
                ulos.append(f"   60 kärkeen ({len(karjessa)}): " + "; ".join(karjessa[:12]))
    if vaarat:
        ulos += ["", "# Nykyisillä listoilla jo olevat epäillyt virheet (moduuli ei poista niitä)"]
        ulos += [f"{i} ({len(n)}): " + "; ".join(n) for i, n in vaarat.items()]
    teksti = "\n".join(ulos) + "\n"
    if rajaus.pattern:
        print(teksti)
    else:
        (TASSA / "kerays/yf4-saannot-raportti.txt").write_text(teksti)
        print(ulos[0])


if __name__ == "__main__":
    main()
