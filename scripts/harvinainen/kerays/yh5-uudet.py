"""Levyjahdin keruu yh5-uudet: noin 40 uutta helppoa kysymystä.

    python3 scripts/harvinainen/kerays/yh5-uudet.py                kirjoittaa data/kerays/yh5-uudet.json
    python3 scripts/harvinainen/kerays/yh5-uudet.py nayta hedelma,avaruus 20-40   osuneet sanat ja vastaukset 20-40

b(tunnus, teksti, malli, ei, kärki, pois): biisin nimessä oleva aihe säännöllä (ya3-uudet.py).
a(tunnus, teksti, ehto, kärki, pois, listat): artistin nimi säännöllä. q(tunnus, teksti, vastaukset): käsin.
"""
import collections, importlib.util, json, os, re, sys

TASSA = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location("ya3uudet", os.path.join(TASSA, "ya3-uudet.py"))
Y = importlib.util.module_from_spec(_s)
_s.loader.exec_module(Y)
S, X = Y.S, Y.X
ULOS = os.path.join(os.path.dirname(TASSA), "data", "kerays", "yh5-uudet.json")
Y.BIISIT.clear(), Y.ARTISTIT.clear()
b, a = Y.b, Y.a
FI = ("suomalaiset", "suomi-artistit")
SANAT = {}
VALI = os.path.join(os.path.dirname(TASSA), "valimuisti", "yh5", "biisit.json")
_nimet = []


def nimet():
    """Pelin kaikki biisit valmiiksi siistittynä: [nimi, avain, alkuperäinen, aliakset] (välimuistissa)."""
    if not _nimet:
        if not os.path.exists(VALI):
            os.makedirs(os.path.dirname(VALI), exist_ok=True)
            v = [(S.siisti(r["n"]).replace("’", "'"), r) for r in Y.kaikki_biisit()]
            json.dump([[n, S.J.avain(n), r["n"], sorted(r["a"])] for n, r in v if n], open(VALI, "w"), ensure_ascii=False)
        _nimet.extend(json.load(open(VALI)))
    return _nimet


def ehdokkaat(malli, ei):
    m, p, ulos = re.compile(malli, re.I), re.compile(ei, re.I) if ei else None, {}
    for n, k, alku, al in nimet():
        if m.search(n) and not (p and p.search(n)):
            o = ulos.setdefault(k, {"n": n, "a": set()})
            o["a"] |= set(al) | {alku}
    return ulos


S.ehdokkaat = ehdokkaat


def q(tunnus, teksti, vastaukset, jaa=True):
    SANAT[tunnus] = (teksti, S.jaa(vastaukset) if jaa else vastaukset)


_br = Y.biisirivit
PUUTTUU = {}


def biisirivit(t):
    """Kärjen biisi, jota ei ole pelin listoilla, jää pois, ellei sen edessä ole +."""
    te, malli, ei, karki, pois = Y.BIISIT[t]
    on = {k for _, k, *_ in nimet()}
    x = [y.strip() for y in karki.split(";") if y.strip()]
    ok = [y for y in x if y[0] == "+" or S.J.avain(y.split("|")[0]) in on]
    PUUTTUU[t] = [y for y in x if y not in ok]
    Y.BIISIT[t] = (te, malli, ei, "; ".join(y.lstrip("+") for y in ok), pois)
    r = _br(t)
    Y.BIISIT[t] = (te, malli, ei, karki, pois)
    return r


Y.biisirivit = biisirivit
_ar = Y.artistirivit


def artistirivit(t):
    """Kärjen +nimi lisätään, jos se ei ole pelin listoilla."""
    te, ehto, karki, pois, listat = Y.ARTISTIT[t]
    al = {S.nrm(y.split("|")[0]): y.strip().split("|")[1:] for y in karki.split(";")}
    x = [y.strip().split("|")[0] for y in karki.split(";") if y.strip()]
    Y.ARTISTIT[t] = (te, ehto, "; ".join(y for y in x if y[0] != "+"), pois, listat)
    r = _ar(t)
    Y.ARTISTIT[t] = (te, ehto, karki, pois, listat)
    on = {S.nrm(y) for o in r for y in [o["n"]] + o.get("a", [])}
    for i, y in enumerate(x):
        if y[0] == "+" and S.nrm(y) not in on:
            r.insert(i, {"n": y[1:], "s": 0, "t": []})
    for i, o in enumerate(r):
        o["s"] = round(3000 / (i + 2), 4)
        if al.get(S.nrm(o["n"])):
            o["a"] = o.get("a", []) + al[S.nrm(o["n"])]
    return r


Y.artistirivit = artistirivit
# --- kysymykset
b("hedelma", "Nimeä biisi, jonka nimessä on hedelmä tai marja (esim. lemon)",
  r"\b(lemons?|lemonade|cherry|cherries|strawberr\w*|blueberr\w*|raspberr\w*|blackberr\w*|cranberr\w*|bananas?|bananaphone|orange(?! blossom)|oranges|apples?|peach(es)?|watermelons?|pineapples?|mangos?|coconuts?|grapes?|grapevine|papaya|tutti frutti|fruits?|plums?|limes?|avocado|kiwi|guava|berry|berries|omena\w*|(kulta|puna|raaka|pihlaja)omena\w*|mansik\w*|mustik\w*|vadel\w*|puoluk\w*|marjat|marjoja|marjamehu|\w{3,}marja(t|n|a)?|karpalo\w*|puna[hv]iinimarja\w*|banaani\w*|appelsiini\w*|sitruuna\w*|sitruunoi\w*|päärynä\w*|ananas\w*|luumu\w*|kirsik\w*|persik\w*|hedelm\w*|viinirypäl\w*|kookos\w*|meloni\w*|vesimeloni\w*|lakka|lakkoja|karviais\w*)\b", r"halle berry|chuck berry",
  "Lemon Tree; Strawberry Fields Forever; Watermelon Sugar; I Heard It Through the Grapevine; Tutti Frutti; Kielletty hedelmä; Blueberry Hill; Cherry Pie; Raspberry Beret; Lemon; Peaches; Mansikkamäki; Cherry; Don't Sit Under the Apple Tree; Banana Boat Song (Day-O)|Banana Boat; Coconut; Forbidden Fruit; Cherry Cherry")
b("avaruus", "Nimeä biisi, jonka nimessä on avaruus, planeetta, raketti tai space",
  r"\b(avaruu\w*|avaruus\w*|planeet\w*|raket\w*|maapallo\w*|galaks\w*|linnunra\w*|satelliit\w*|astronaut\w*|kosmo\w*|cosm\w*|space\w*|spaceman|planets?|rockets?|rocketeer|rocketman|galaxy|galaxies|intergalactic|satellites?|astronauts?|universe|orbit|major tom|mars(iin|issa|ista)?|venus|venuks\w*|jupiter\w*|saturn|saturnu\w*|neptun\w*|pluto\w*|ufo\w*|aliens?|outer space|marsian\w*|meteori\w*|meteor|supernova|eclipse|komeet\w*|comet)\b", r"spaces between|bruno mars|parking space",
  "Space Oddity; Rocket Man (I Think It's Going to Be a Long, Long Time)|Rocket Man; Sukkula Venukseen; Life on Mars?; Lost in Space; Venus; Satellite; Champagne Supernova; My Universe; Space Jam; Spaceman; Maapallo; Major Tom (Coming Home)|Major Tom; Blank Space; Total Eclipse of the Heart; Space Man; Avaruus; Rocket; Intergalactic; Raketilla kuuhun")
b("kellonaika", "Nimeä biisi, jonka nimessä on keskiyö, midnight tai kellonaika (esim. 9 to 5)",
  r"\b(keskiyö\w*|puoliyö\w*|puolilta öin|midnight\w*|midnite|kello (yksi|kaksi|kolme|neljä|viisi|kuusi|seitsemän|kahdeksan|yhdeksän|kymmenen|yksitoista|kaksitoista|\d+)|\d{1,2} ?(am|pm|a\.m\.?|p\.m\.?)|\d{1,2}[:.]\d\d|(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve) ?(o'?clock|am|a\.m)|o'?clock|9 to 5|nine to five|25 or 6 to 4|noon|puolenyön|puolenpäivän|keskipäivä\w*|aamuyö\w*|(yhden|kahden|kolmen|neljän|viiden|kuuden|seitsemän|kahdeksan|yhdeksän|kymmenen) (juna|jälkeen|aikaan|uutiset|maissa)|\d+ in the morning|in the (midnight|wee) hours?)\b", r"\b\d+\.\d\d\d|3\.14",
  "Gimme! Gimme! Gimme! (A Man After Midnight)|Gimme Gimme Gimme; 9 to 5|Nine to Five; Midnight Sky; Keskiyö; After Midnight; 3 AM; In the Midnight Hour; 5 O'Clock; Midnight; 25 or 6 to 4; Midnight Special; Midnight Rain; Keskiyön aikaan; Midnight Train to Georgia; 2 Minutes to Midnight|Two Minutes to Midnight; Ten O'Clock Postman; Aamuyö")
b("vihrea", "Nimeä biisi, jonka nimessä on vihreä, keltainen, green tai yellow",
  r"\b(vihre\w*|viher\w*|kelta\w*|kellerv\w*|green\w*|evergreen|yellow\w*)\b", r"greenland|keltapin",
  "Yellow Submarine; Yellow; Green, Green Grass of Home; Goodbye Yellow Brick Road; Vihreän joen rannalla; Black and Yellow; Tie a Yellow Ribbon Round the Ole Oak Tree|Tie a Yellow Ribbon; Vihreät niityt; Keltainen ruusu; Green Light; Evergreen; Mellow Yellow; Bein' Green; Green River; Fiddler's Green; Green Onions; Village Green")
b("pinkki", "Nimeä biisi, jonka nimessä on pinkki, violetti, oranssi, ruskea tai harmaa (myös englanniksi)",
  r"\b(pinkki\w*|pink\w*|purppura\w*|violet\w*|lila\w*|orans\w*|orange|ruske(a|an|at|ita|ina|aa|assa|ita|iden)|harma\w*|harmaj\w*|purple|brown|gr[ea]y|vaaleanpuna\w*|turkoosi\w*|turquoise|lavender)\b", r"james brown|leroy brown|charlie brown|pinkerton|bobby brown|harmag|harmattan|pinkopahvi|violeta|violetera|\bvioletta",
  "Purple Rain; Pink Pony Club; Purple Haze; Brown Eyed Girl; Brown Sugar; Fade to Grey; Pink; The Pink Panther Theme|Pink Panther; Harmaa; Pink Cadillac; Lavender Haze; Pretty in Pink; +Purple People Eater; Violet; Oranssi")
b("kivi", "Nimeä biisi, jonka nimessä on kivi, hiekka, rauta, stone, sand tai iron",
  r"\b(kivi|kiven|kiveä|kivet|kiviä|kivien|kivinen|kiveen|kiveksi|kivis\w*|\w+kivi|hiek\w*|rauta\w*|rauda\w*|teräs\w*|stones?|stoned|stoney|sand|sands|sandy|sandman|sandstorm|iron|ironic|steel|rolling stone)\b", r"\bironic\b|stoned|stoney|rautavaara|\bsandy\b",
  "Enter Sandman; Sandstorm; Like a Rolling Stone; Iron Man; Mr. Sandman; Iron; Kivi; Hiekkaa; Iron Sky; Stone Cold; Set in Stone; Iron Lion Zion; Sand; Kivinen tie; Iron Fist; Heart of Stone; Stone Free")
b("kirje", "Nimeä biisi, jonka nimessä on kirje, kirja, sana, letter, book tai word",
  r"\b(kirje|kirjeen|kirjettä|kirjeet|kirjeitä|\w+kirje(et|itä)?|kirja|kirjan|kirjat|kirjaa|kirjassa|kirjasta|kirjoja|\w+kirja|sana|sanan|sanat|sanaa|sanoja|sanojen|sanaton|sanattomat|sanoilla|sanoin|sanasi|letters?|books?|notebook|words?|wordless|postcards?|postikort\w*)\b", r"word up|\bkirjava",
  "More Than Words; Words; The Letter; Love Letter; Kirje; Rakkauskirje; Love Letters; Sanat; Book of Love; Sana; Sanaton; Postikortti; Last Words; In Other Words; Sanoja; Lost for Words; Kirje sulle; Black Book")
b("nimi", "Nimeä biisi, jonka nimessä on nimi tai name",
  r"\b(nim(i|en|ee|eä|esi|eni|et|iä|ekseen|eltä|eltään|ellä|ettömät?|etön|essä|ekin|ikirjoitus|ipäivä\w*)|names?|named|nameless|nickname)\b", None,
  "You Give Love a Bad Name; Say My Name; My Name Is; Poika nimeltä Päivi; Where the Streets Have No Name; What's My Name; En tiiä sun nimee; You Know My Name; Pride (In the Name of Love); Killing in the Name; Call Me by Your Name; Nimeni on Dingo; Hallowed Be Thy Name; A Horse with No Name; Name; In the Name of the Father; Nimi")
b("kuolla", "Nimeä biisi, jonka nimessä on kuolla, kuolema, die, dead tai death",
  r"\b(kuol(la|en|et|ee|emme|evat|i|in|it|iko|isin|isi|kaa|tiin|lut|leen|leet|leiden|leita|leitten|leisiin|taisiin|ema\w*|evai\w*)|\w+kuolema|die|dies|died|dying|dead|deadly|deadline|death|deaths)\b",
  r"^die (?!young|for|with|another|hard|trying|in|by|to|today|alone|happy|slow|like|on|before|tonight|4|a|my|your|die|laughing|living|first|anyway)|\b(ich|der|und|für|ist|nicht|kommt|auf|mit|wir|das|ein|eine|über|ohne|wenn|den|dem|im|zu|von|durch|an die|für die|du|sind|wie|alle|hab|geht|dir|sich|noch|wird|bis|les|je) .*\bdie\b|\bdie \w+ (ist|der|und|von|sind|des|kommt)\b",
  "Live and Let Die; En haluu kuolla tänä yönä; Die with a Smile; Tomorrow Never Dies; Die Another Day; No Time to Die; Never Say Die; Born to Die; Die Young; Die for You; I Would Die 4 U; Kuolema; Love Never Dies; Kun mä kuolen; Dead or Alive; Wanted Dead or Alive; Kuolleet lehdet; Kuolleen miehen kupletti")
b("sota", "Nimeä biisi, jonka nimessä on sota, rauha, taistelu, war, peace tai fight",
  r"\b(sota\w*|soda(n|t|ssa|sta|ksi|lle)|sotia|sotien|(ydin|talvi|jatko|maailman|kansalais|risti|tähtien|vapaus)sota|rauha|rauhaa|rauhan\w*|rauhas\w*|rauhalli\w*|rauhoi\w*|taiste\w*|war|wars|warfare|warriors?|warzone|peace|peaceful|peacemaker|fight|fights|fighters?|fighting|fightin'|battle|battles|battlefield|battleground)\b", r"\bwar es|es war|warst|ich war|minnesota|\bwar (mal|ein|so|nie|das|da|der|die)\b",
  "War; Kung Fu Fighting; Give Peace a Chance; Love Is a Battlefield; Fight for Your Right; War Pigs; Warriors; The Fight Song|Fight Song; Sota; Rauhaa; Rauhaa, vain rauhaa; Warrior; Fighter; Taistelu; Peace; Street Fighting Man; Peace Train; Peace of Mind; Rauha")
b("hymy", "Nimeä biisi, jonka nimessä on hymy, nauru, smile tai laugh",
  r"\b(hymy\w*|naur(aa|an|at|avat?|oi|u|un|ut|ua|ettiin|etaan|akaa|attaa|ava|avan|avaa|oin|akin)|naura|naurav\w*|smil(e|es|ed|ey|in'?|ing)|laugh\w*|giggle\w*)\b", None,
  "Naurava kulkuri; Die with a Smile; Smile; Hymyile; Hymy; Your Smile; Brilliant Disguise; Sara Smile; Smile Like You Mean It; Smiling Faces; Hymyilevä Apollo; Who's Laughing Now; Smiley Faces; +The Laughing Policeman|Laughing Policeman; Laughing")
b("villi", "Nimeä biisi, jonka nimessä on villi tai wild",
  r"\b(villi|villin|villiä|villit|villejä|villien|villeimm\w*|villinä|villisti|villimpi|villi länsi|villiintyn\w*|villiruus\w*|wild\w*|wilder)\b", r"oscar wilde|kim wilde|wildwood",
  "Born to Be Wild; Wild World; Wild Thing; Wildest Dreams; Wild Boys; Villi ja vapaa; Villi länsi; Wild; Wildflower; Wildflowers; Wild Horses; Wild Ones; Wild Wild West; Wild Night; Villi; Wild Hearts; Walk on the Wild Side; Where the Wild Roses Grow; Where the Wild Things Are")
b("hiljaa", "Nimeä biisi, jonka nimessä on hiljaa, hiljaisuus, silence, silent tai quiet",
  r"\b(hilja|hiljaa|hilja(inen|isen|isia|ista|iset|isesti|isuu\w*|isuut\w*|isempaa|isella|isissa|isina|isten)|hiljenn\w*|hilje(nee|nen|ntyy|ne|nny)|silence|silenced|silent|silently|quiet|quietly|hush|shut up)\b", r"^hilja$",
  "The Sound of Silence|Sound of Silence; Enjoy the Silence; Aja hiljaa isi; Silent Night; Hiljaa; Hiljaisuus; Hiljainen tyttö; Shut Up; Silence; Hiljainen kylätie; Shut Up and Drive; Hiljaisuudessa; Shut Up and Dance; Hush; Hiljaa hiljaa; Silent All These Years; Quiet; Silent Lucidity; Hush Hush; Hiljaista; Quiet Nights of Quiet Stars")
b("syntya", "Nimeä biisi, jonka nimessä on syntyä, syntynyt tai born",
  r"\b(synty(ä|y|i|nyt|neet|nyttä|mä|män|mästä|mässä|mäpäivä\w*|nein|vät|vä|essään|essä|ssään|ivät|isi)|synnyin\w*|synnyi\w*|synnyt\w*|synny|synnyn|synnyttää|vastasynty\w*|syntymä\w*|born|newborn|reborn|birth|birthday\w*)\b", r"\bbirthday",
  "Born This Way; Born to Be Wild; Born in the U.S.A.|Born in the USA; Born to Run; Born to Die; Born to Be Alive; Born Slippy; I Was Born to Love You; Born to Make You Happy; Born to Try; Born for This; Syntynyt; Natural Born Killaz; Born Free; Born on the Bayou; Born Under a Bad Sign; Syntymä")
b("super", "Nimeä biisi, jonka nimessä on super (esim. Superstar)",
  r"\bsuper\w*", r"supers?tition|superficial|superior|supercali|supertramp",
  "Super Trouper; Superstar; Supernaiset; Superman; Supermassive Black Hole; Superstition; Super Freak; Supersonic; Champagne Supernova; Superheroes; Supermies; Super Bass; Supergirl; Superpower; Superman (It's Not Easy)|It's Not Easy; Super Shy; Supernova; Superhuman; Supersankari; Superwoman")
b("nopea", "Nimeä biisi, jonka nimessä on nopea, hidas, kiire, fast, slow tai hurry",
  r"\b(nope\w*|hidas|hitaa\w*|hitai\w*|hida(s|sta|ste|stus)\w*|kiire\w*|kiiru\w*|vauhti\w*|vauhdi\w*|slow\w*|fast|faster|fastlane|speed\w*|hurry|quick\w*|rush|rapid)\b", r"kiirehtij|breakfast",
  "Fast Car; You Can't Hurry Love; Harder, Better, Faster, Stronger; Slow Down; Slow; Speed of Sound; Life in the Fast Lane; Hitaasti; Slow Hands; Kiire; Too Fast; Speed; Slow Dancing in a Burning Room; Hurry Up; Slow Ride; Slowly; Ei kiirettä; Rush Rush; Rush; Speedy Gonzales; Fast as You Can; Faster")
b("kello", "Nimeä biisi, jonka nimessä on kello, clock tai bell",
  r"\b(kello|kellon|kellot|kelloa|kelloja|kellojen|kellokal\w*|kellosepä\w*|\w+kello(t|n|ja|jen)?|kulkus\w*|clocks?|clockwork|o'clock|bells?|bell's|doorbell|cowbell|watch)\b", r"\bwatch\b|\bkellokosk|kellokas|\bemily bell|isabell",
  "Rock Around the Clock; Jingle Bells; Clocks; Hells Bells; Jingle Bell Rock; For Whom the Bell Tolls; Kulkuset; Tubular Bells; Silver Bells; Carol of the Bells; Kello; Kellot; Joulun kellot; Joulukellot; Ring My Bell; Bells of Freedom; Kissankello; Wedding Bells; Church Bells; I Heard the Bells on Christmas Day; Ten O'Clock Postman; 5 O'Clock; Hear the Bells")
b("sankari", "Nimeä biisi, jonka nimessä on sankari, hero tai legenda",
  r"\b(sankar\w*|\w+sankar(i|it|in|ille|itar|eita|eiden)|hero|heroes|hero's|heroe|heroic|superhero\w*|legend(a|an|at|oja|aa|aarinen|ary|s|ery)?|antihero|anti-hero)\b", None,
  "Hero; Heroes; Holding Out for a Hero; Sankarit; Anti-Hero; We Don't Need Another Hero (Thunderdome)|We Don't Need Another Hero; Working Class Hero; Sankari; Lapsuuden sankarille; Superheroes; My Hero; Legenda; Legend; +Local Hero; Legends; Legends Never Die; Legendary; Hero of the Day; Juke Box Hero; Heroes (We Could Be); Sankaritar")
b("tarina", "Nimeä biisi, jonka nimessä on tarina, satu, story tai tale",
  r"\b(tarina\w*|tarino\w*|\w+tarina(t|n|a|ni)?|satu|sadun|satuja|sadut|satua|satumaa\w*|satulin\w*|satukir\w*|satuol\w*|satupri\w*|satuhahmo\w*|satuhäät|iltasatu\w*|kertomu\w*|legenda\w*|stor(y|ies)|storytime|storyteller|tales?|fairytales?|folktale|(love|bed)story)\b", r"\btoy story\b.*theme|legenda",
  "Love Story; Satumaa; Satulinna; Satumaa-tango; Fairytale; Fairytale of New York; Story of My Life; The Story; Fairytale Gone Bad; Never Ending Story|The NeverEnding Story|Neverending Story; Iltasatu; Lovestory; Satu; Tarinoita; Rakkaustarina; Tuhkimotarina; Same Old Story")
b("paratiisi", "Nimeä biisi, jonka nimessä on paratiisi tai paradise",
  r"\b(\w*paratii\w*|paradi[sz]\w*|paradis)\b", None,
  "Paradise; Gangsta's Paradise; Another Day in Paradise; Paradise City; Paratiisi; Paradise by the Dashboard Light; Two Tickets to Paradise; Paradis; Almost Paradise; Welcome to Paradise; Paradise Lost; Amish Paradise")
b("rikos", "Nimeä biisi, jonka nimessä on rikos, rosvo, vankila, killer, criminal tai jail",
  r"\b(riko(s|ksen|kset|kseni|llinen|lliset|llisia)|rikosta|rikokse\w*|rosvo\w*|ros[vo]o\w*|varas|varkaan|varkaat|varkaita|varasta\w*|ryöst\w*|ryövär\w*|gangsteri\w*|roisto\w*|konna(t|n|a)?|murha\w*|vank(i|ila\w*|ilan|ilassa|eja|ina|it)|vangit\w*|vangi(n|ksi)|linnakundi\w*|kill(er|ers|ed|a|az|as|in|s|ing|shot|4me)?|criminal\w*|crimes?|jail\w*|prison\w*|gangst\w*|thief|thieves|murder\w*|robber\w*|bandits?|outlaws?|psycho killer|stolen|steal\w*|assassin\w*)\b", r"killing(ton| joke)|\bkilling me softly|\bkilled by|killswitch|\bkill (me|you)|\b(kills?|killed|killing)\b(?! (in|for))",
  "Smooth Criminal; Killer Queen; Jailhouse Rock; Gangsta's Paradise; Rosvo-Roope; Psycho Killer; Criminal; Killer; Murder on the Dancefloor; Folsom Prison Blues; Partners in Crime; Gangsta; Jailbreak; Steal My Girl; The Prisoner; Rikollinen; Bandit; Outlaw; Thief; Prisoner; Vanki; Roistot; Rosvolaulu; Murder She Wrote; Crime of Passion")
b("sairaus", "Nimeä biisi, jonka nimessä on lääkäri, sairaus, lääke, doctor, fever tai medicine",
  r"\b(lääk\w*|tohtori\w*|sairaa\w*|saira(s|us|alan|uden|uteen|utta)|kuume\w*|\w+kuume|flunssa\w*|tauti|taudin|\w+tauti|influens\w*|yskä|migree\w*|syöpä|pilleri\w*|aspirin\w*|krapul\w*|hospital|doctors?|dr\.?|medicine|medication|fever|disease|sick|sickness|ill|illness|pills?|headache|ambulance|nurse|cancer|virus|cure|remedy|drugs?|flu|plague|insomnia)\b", r"drug|sickle|\bcure\b(?! for)|\bi'll|kuumem|kuumen[ei](?!n)",
  "Fever; Just Like a Pill; Night Fever; Doctor Jones; Bad Medicine; Kuume; Doctor! Doctor!|Doctor Doctor; Sick and Tired; Jungle Fever; Dr. Feelgood; Lääkäri; Medicine; Witch Doctor; Lääke; Virus; Insomnia; Krapula; Doctor My Eyes; Dr. Stein; The Doctor; Cat Scratch Fever; Dr. Love; Doctorin' the Tardis")
b("kansalaisuus", "Nimeä biisi, jonka nimessä on kansalaisuus tai kieli (esim. American tai suomalainen)",
  r"\b(suomalai\w*|suomen kieli|suomeksi|ruotsalai\w*|ruotsiksi|virolai\w*|venäläi\w*|saksalai\w*|englantilai\w*|amerikkalai\w*|ranskalai\w*|espanjalai\w*|italialai\w*|kreikkalai\w*|turkkilai\w*|kiinalai\w*|japanilai\w*|intialai\w*|meksikolai\w*|norjalai\w*|tanskalai\w*|puolalai\w*|egyptiläi\w*|eurooppalai\w*|afrikkalai\w*|unkarilai\w*|karjalai\w*|savolai\w*|americans?|americano|americana?|british|english(man|men)?|irish(man)?|scottish|french|german|italian|italiano|spanish|mexican|cuban|russians?|swedish|finnish|chinese|japanese|turkish|egyptian|african|indian|australian|greek|polish|jamaican|brazilian|norwegian|dutch|canadian|persian|arabian|hungarian|slavonic|european|asian|swede|svensk\w*|finsk\w*)\b", r"dutch oven|indian summer|\bamericana\b",
  "Olen suomalainen; American Pie; Englishman in New York; Walk Like an Egyptian; American Woman; American Idiot; Ei suomalaiset tanssi; Turning Japanese; Norwegian Wood (This Bird Has Flown)|Norwegian Wood; Tu vuò fa' l'americano; American Boy; +Hungarian Rhapsody No. 2|Hungarian Rhapsody; Young Americans; American Life; +Turkish March; L'Italiano; Suomalainen; American Girl; Russians; +An American in Paris; American Dream; Spanish Eyes; Suomalainen Superstara; +The Irish Rover|Irish Rover; Karjalaisten laulu; Spanish Harlem; English Rose")
b("miljoona", "Nimeä biisi, jonka nimessä on sata, tuhat, miljoona, hundred, thousand tai million",
  r"\b(sata|sataa|sadan|satoja|satojen|sataviisi\w*|satatuhatta|tuha(t|nnen|nsien|nnet|nnessa)|tuhatta|tuhansi\w*|tuhansien|tuhannen|miljoon\w*|miljonää\w*|miljard\w*|hundreds?|thousands?|millions?|millionaire\w*|billions?|billionaire|1000|100|1000000|500|1 000|10 000|10,000|100 000|1001)\b", r"\b(eilen|jos|kun|vettä|lunta|ulkona|alkaa|taivaalta) .*sataa\b|\bsataa (vettä|lunta|taas|aina)|^sataa$|\bsataa ropisee|\bsataa\b(?! (kesää|yötä|vuotta|kertaa|kilo|tuhatta))",
  "A Thousand Miles; A Thousand Years; Sata kesää, tuhat yötä|Sata kesää tuhat yötä; I'm Gonna Be (500 Miles)|500 Miles; Million Reasons; Tuhat yötä; Sata salamaa; Billionaire; One in a Million; Miljoona ruusua; Million Dollar Baby; Miljoonasade; 100 Years; Miljoona; 10,000 Hours; Miljonääri; Sata vuotta; If I Had $1000000; Million Years Ago")
b("musiikkityyli", "Nimeä biisi, jonka nimessä on musiikkityyli (esim. disco tai blues, ei rock)",
  r"\b(blues|bluesia|\w+blues|jazz\w*|disco|discos|discot\w*|disko\w*|reggae\w*|funk|funky|funkytown|rap|raps|rappers?|räppi\w*|räpin|räppiä|hip ?-?hop\w*|soul|punk\w*|techno|tekno|teknoa?|country|heavy metal|hevi|heviä|hevin|hevimet\w*|metal|metallia|folk|gospel|swing|pop|poppia|boogie|dubstep|salsa|bossa nova|rockabilly|humppa\w*|\w+humppa|iskelmä\w*|tango\w*|\w*tango|grunge|electro|house music|acid|ragtime|\w+ rag)\b", r"\b(my|your|and|the|of) soul\b|\bsoul (mate|sister|man|to|on|asylum)|pop(eye|corn)|\bold country|\bacid\b|\bmetal (heart|militia|gods)|this country|\bhumppa|\btango|pocket",
  "Uptown Funk; Disco Inferno; Take Me Home, Country Roads; Blame It on the Boogie; Summertime Blues; Disco; Folsom Prison Blues; Punk Rock Song; Play That Funky Music; Disco 2000; St. Louis Blues; Heavy Metal; Rappers Delight|Rapper's Delight; Hevimetallisarvet; Statesboro Blues; Boogie Wonderland; It Don't Mean a Thing (If It Ain't Got That Swing); +Disco Partizani; Reggae Night; Disco Duck; Pop Muzik; Sultans of Swing; Rap God; Funkytown|Funky Town; Sunshine Reggae; Reggae OK; Kun me diskossa suudeltiin")
b("kulkuri", "Nimeä biisi, jonka nimessä on kulkuri, matkamies, vieras, stranger tai passenger",
  r"\b(kulkuri\w*|maankulkuri\w*|matkamies\w*|matkamieh\w*|matkala\w*|matkustaja\w*|matkalai\w*|kiertolai\w*|reissumies\w*|reissumieh\w*|reppuri|vaeltaja\w*|vaelta(va|ja)\w*|vieras|vieraa\w*|vierai\w*|tuntemat(on|tomalle|toman|tomat|onta)|muukalai\w*|strangers?|passengers?|drifter|tramp|wanderer|wanderers|traveler|traveller|travellin'?|hobo|nomad|vagabond\w*|rolling stone|ramblin'?|rambler|outsider|foreigner|pilgrim|kulkija\w*)\b", r"matkalaulu|\bmatkala(lla|in|u)|ilola|matkalla",
  "Naurava kulkuri; Strangers in the Night; The Passenger; Kulkuri ja joutsen; Kulkurin valssi; Stranger in Moscow; Like a Rolling Stone; Passenger; Papa Was a Rollin' Stone; The Wanderer; Kulkuri; Matkamies; Matkamies maan; Stranger; Tuntematon sotilas; Perfect Strangers; Strangers; Nomad; Wayfaring Stranger; Kulkurin iltatähti; Reissumies; The Stranger; Vieras; Reissumies ja kissa; Matkustaja; Muukalainen; Midnight Rambler; Kaunotar ja kulkuri")
b("huonekalu", "Nimeä biisi, jonka nimessä on huonekalu tai kodin esine (esim. sänky)",
  r"\b(sänky\w*|sängy\w*|sänki\w*|\w+sänky|tuoli\w*|\w+tuoli(n|ssa|lla|t|sta)?|keinutuoli\w*|sohva\w*|pöytä|pöydän|pöytää|pöydällä|pöydässä|pöytiin|\w+pöytä|lamppu\w*|lamput|lampun|\w+lamppu|kynttil\w*|kynttelikkö|matto|maton|matot|matolla|jääkaap\w*|kaappi|kaapin|kaapissa|kaappikello|patja\w*|tyyny\w*|peitto|peiton|peitossa|verho\w*|kattila\w*|pannu|pannun|lusikka\w*|haarukka|veitsi|veitsen|lautanen|kuppi|kupin|kuppia|muki|mukin|sauna(kauha|vihta)|ämpäri\w*|imuri\w*|pesukone\w*|astianpesukone|herätyskello|kattokruunu|maljakko\w*|sateenvarjo\w*|avain|avaimet|avaimen|hylly|beds?|bedside|chairs?|armchair|sofa|couch|tables?|lamps?|lampshade|candles?|candlelight|candlestick|carpet|rug|refrigerator|fridge|pillows?|mattress|blanket|curtains?|chandelier|spoons?|knife|knives|cups?|mugs?|teapot|umbrella|keys?|furniture|drawer|closet|ladder|bucket|vase|cradle|bathtub|sänkykamari)\b", r"\bkeys? (to|of) |alicia keys|\bin the key|\bkey west|world cup|veitsen terä|tuolilla? puol|\bcup final|\bkeys$|\bkey$|stanley cup|cup of life|cup of (love|joy)|kieslin",
  "Umbrella; Candle in the Wind; Chandelier; Beds Are Burning; Bed of Roses; Keinutuoli; Sänky; Candle on the Water; Sateenvarjo; Magic Carpet Ride; Kynttilä; In My Bed; Tuhat kynttilää; Bed; Knives Out; Tears on My Pillow; The Chair; Closet; +Empty Chairs at Empty Tables; Bed of Lies")
b("ika", "Nimeä biisi, jonka nimessä on ikä, teini tai aikuinen (esim. Seventeen)",
  r"\b(ikä|iän|iässä|ikää|ikäinen|teini\w*|teinari\w*|murrosi\w*|\w+vuotia\w*|\w+kymppi(nen|set|siä|sen)|aikui\w*|teens|teen(?= (spirit|idle|age|angel|town|beat|queen|love|wolf|idol|dream))|teenage\w*|teenie|age|aged|middle age|(six|seven|eigh|nine|thir|four|fif)teen\w*|years old|sixty[- ]four|twenty[- ]?(one|two|three|five|nine)|18 and life|18 til|18-vuotias\w*|adolescen\w*)\b|^(1[5-9]|2[0-9]|7 years|30)$", r"itsy|new age|\bice age|age of (aq|the)|golden age|stone age|space age|\bpsalm|no\.? ?\d|part|op\.",
  "Smells Like Teen Spirit; Teenage Dream; Aikuinen nainen; When I'm Sixty-Four|When I'm 64; +18 til I Die; Aikuisten rannekkeet; 7 Years; Seventeen; Sweet Little Sixteen; 18 and Life; 22; Nineteen; Teenagers; You're Sixteen; Sixteen; Seventeen Going Under; Teenage Kicks; Christine Sixteen; Teenager in Love|A Teenager in Love; Teen Idle; Eighteen|I'm Eighteen; Teenage Rampage; +16 Candles|Sixteen Candles; Aikuinen; What's My Age Again?|What's My Age Again; Edge of Seventeen; At Seventeen; Kolmekymppinen; Teini")
b("loma", "Nimeä biisi, jonka nimessä on loma, viikonloppu, holiday, vacation tai weekend",
  r"\b(loma\w*|lomi\w*|\w+loma(lla|t|n|a|lle|päivä)?|viikonlop\w*|viikonloput|vapaapäiv\w*|holidays?|vacation|weekends?|week-end|semester|holidae)\b", r"billie holiday|lomas\b|lomax|diploma\w*|oklahoma|\w*kaloma|lomil+a de|traveler|traveller|travelin|matkailu|roy|\b(?!kesä|joulu|syys|hiihto|talvi|vappu|ranta|saari|pikku|kaupunki|etelän|pako)\w+loma\b|turisti|tourist",
  "Holiday; Summer Holiday; Viikonloppu; Happy Holiday; Weekend; Loma; Holidays; Kesäloma; Holiday Road; Lost Weekend; Happy Holidays; Vacation; Weekend Love; Holiday in Cambodia; Working for the Weekend; (There's No Place Like) Home for the Holidays|Home for the Holidays; Lomalla; Weekend in New England")
b("voittaja", "Nimeä biisi, jonka nimessä on voittaa, hävitä, winner, loser tai champion",
  r"\b(voitt(aa|aja\w*|amaton|amattomat|ava|avat|aneet|anut|aisin|i|o|oa|ovat|oon)|voitan|voitat|voito\w*|voitettu|häviä\w*|hävis\w*|hävinnyt|hävitä|häviö\w*|luuser\w*|looser\w*|winners?|win|wins|winning|losers?|lose|losing|lost|loses|champions?|championship|victory|victorious|defeat\w*|mestar\w*)\b", r"\blost\b|\blos(e|ing) my (mind|religion|way|head|grip)",
  "We Are the Champions; The Winner Takes It All; Rakastuin mä looseriin; Loser; Champion; Voittamaton; Beautiful Loser; Champions; Voittaja; Victorious; Winner; Win; Born to Lose; Winning; Victory; You Win Again; Winner at a Losing Game; Losing You; All I Do Is Win; Lose You to Love Me; Lose Yourself; Lose Control")
b("kaksi", "Nimeä biisi, jonka nimessä on kaksi tai two",
  r"\b(kaksi|kaks|kahden|kahta|kahdelle|kahdella|kahdessa|kaksin|kaksistaan|kahdestaan|two|two's|twos|2)\b", r"\b(no|nr|pt|part|vol|op|osa|act|volume|chapter|version)\.? ?2\b|[a-z,.]\b2 ?$|\b2 ?$|\b2 (be|the|u|me|you|my)\b|\d[ .,/]2|2[,./:]\d|\b2 pac",
  "Just the Two of Us; It Takes Two; Kaksi; Two Hearts; Two Princes; Tea for Two; Kahden; Two of Us; 2 Become 1|Two Become One; 2 Minutes to Midnight|Two Minutes to Midnight; Kahdestaan; Two Out of Three Ain't Bad; Kaksi puuta; Two Less Lonely People in the World; Kaksi vanhaa puuta; Two Steps Behind; Kaksin; Goody Two Shoes; Kaksi sisarta; Two Faces; Kaksi yötä")
def etu(*nimet):
    """Ihminen, jonka etunimi (tai yhdysnimen alku, Anna-Mari) on jokin nimistä. Yhtyeet pois."""
    m = re.compile(r"(%s)([- ]\S|$)" % "|".join(nimet), re.I)
    return lambda n, t: bool(m.match(n)) and "yhtye" not in t


def nimessa(malli, ei=None):
    m, p = re.compile(malli, re.I), re.compile(ei, re.I) if ei else None
    return lambda n, t: bool(m.search(n)) and not (p and p.search(n))


KAIKKI = ("artnimi-artistit",) + FI
a("artisti-anna", "Nimeä laulaja tai muusikko, jonka etunimi on Anna, Anne tai Anni", etu("Anna", "Anne", "Anni"),
  "Anna Abreu; Anna Puu; Anna Eriksson; Anne Mattila; Anna Hanski; Anne-Marie; Anna Järvinen; Anna-Mari Kähärä; Anna Netrebko; Anna Oxa; Anne Murray; Anna Vissi; Anna Tsuchiya; Anna of the North; Anne Sofie von Otter; Anna Ternheim; Anna Kendrick", "Anna Kournikova", KAIKKI)
a("artisti-laura", "Nimeä laulaja tai muusikko, jonka etunimi on Laura tai Lauri", etu("Laura", "Lauri"),
  "Lauri Tähkä; Laura Voutilainen; Laura Närhi; Lauri Ylönen; Laura Pausini; Laura Branigan; Laura Marling; Laura Sippola; Lauri Porra; Lauri Haav; Laura Moisio; Lauri Mikkola; Laura Põldvere", "Laura Malmivaara", KAIKKI)
a("artisti-chris", "Nimeä artisti, jonka etunimi on Chris, Christina, Christian tai Christopher", etu("Chris", "Christina", "Christian", "Christopher", "Cristina", "Christine", "Kris", "Christopher"),
  "Chris Brown; Christina Aguilera; Chris Martin; Chris Rea; Chris Cornell; Chris de Burgh; Chris Isaak; Christina Perri; Chris Stapleton; Chris Norman; Christopher Cross; Christopher; Kris Kristofferson; Christine McVie; Christina Milian; Chris Daughtry; Christina Stürmer", "", ("artnimi-artistit",))
a("artisti-kari", "Nimeä suomalainen laulaja tai muusikko, jonka etunimi on Kari, Kai, Kaija tai Katri", etu("Kari", "Kai", "Kaija", "Katri"),
  "Kari Tapio; Kaija Koo; Katri Helena; Kaija Kärkinen; Katri Ylander; Kai Hyttinen; Kari Peitsamo; Kaija Pohjola; Kari Rydman; Kaija Saariaho; Kari Väänänen; Kari Vepsä; Kaija Lustila; Kari Kuuva; Kari Kriikku", "", FI)
a("artisti-timo", "Nimeä suomalainen laulaja tai muusikko, jonka etunimi on Timo, Tomi, Tommi tai Toni", etu("Timo", "Tomi", "Tommi", "Toni"),
  "Tommi Läntinen; Timo Rautiainen; Toni Wirtanen; Tomi Metsäketo; Timo Kotipelto; Timo Turpeinen; Tomi Markkola; Timo Tolkki; Tomi Joutsen; +Tomi Putaansuu; Timo T. A. Mikkonen; Timo Mikkilä; +Timo Kojo; Timo Kiiskinen; Tommi Liimatta; Timo Koivusalo; Tomi Koivusaari; Tommi Soidinmäki", "", FI)
a("artisti-pekka", "Nimeä suomalainen laulaja tai muusikko, jonka etunimi on Pekka, Petri tai Paula", etu("Pekka", "Petri", "Paula"),
  "Paula Koivuniemi; Petri Nygård; Paula Vesala; Pekka Ruuska; Petri Laaksonen; Pekka Pohjola; Petri Munck; Pekka Streng; Pekka Simojoki; Pekka Himanka; Petri Lindroos; Pekka Kuusisto", "", FI)
a("artisti-kirjain", "Nimeä artisti tai yhtye, jonka nimessä on yksittäinen kirjain (esim. Pikku G)", nimessa(r"(^|[ .\-'])[a-zäö](?=$|[ .\-])", r"^i [a-z]|\ba [a-z]{2,}|\b(rock|r|drum|guns|salt|hall|big|simon) ?'?n'? |'s |\by |\be |\bo'|\bi [a-z]|[a-z] i$|'[a-z]\b|\bå"),
  "J. Karjalainen; Pikku G; Jay-Z; Tippa-T; Paperi T; Ice-T; Cardi B; Melanie C|Mel C; Kenny G; Heavy D; F. R. David; B.B. King; A-ha; R. Kelly; J. Cole; R.E.M.; T. Rex; Schoolboy Q; Jessie J; +Mel B; Plan B; Eazy-E; M.I.A.; N.W.A; E-Type; LL Cool J; The Notorious B.I.G.; A. Aallon Rytmiorkesteri")
a("artisti-aika", "Nimeä artisti tai yhtye, jonka nimessä on päivä, kuukausi, vuodenaika tai muu aika (esim. Green Day)",
  nimessa(r"\b(päivä\w*|\w+päivä\w*|yö|yön|\w*ilta|illan|aamu\w*|kevät|kesä\w*|kesän|syksy\w*|talvi|talven|winter|summers?|spring|autumn|days?|night|nights|nightwish|midnight|morning|evening|noon|today|tomorrow|yesterday|times?|years?|hours?|minutes?|seconds?|week|weeknd|weekend|month|january|february|march|april|may|june|july|august|september|october|november|december|monday|mondays|tuesday|wednesday|thursday|friday|saturday|saturdays|sunday|sundays|maanantai|tiistai|keskiviikko|torstai|perjantai|lauantai|sunnuntai|tammikuu|helmikuu|maaliskuu|huhtikuu|toukokuu|kesäkuu|heinäkuu|elokuu|syyskuu|lokakuu|marraskuu|joulukuu|millennium|century|hetki|vuosi|vuoden|aika|aikakone|aikamie\w*|yölintu|yökyöpel\w*|ajan)\b", r"^(april|june|may|august|summer|autumn|day|knight) (?!burns|sun)|brian may|imelda may|johnny may|\bjulie? "),
  "Green Day; Yö; Donna Summer; Nightwish; Pariisin Kevät; Aikakone; Yölintu; Pertti Kurikan Nimipäivät; The Weeknd; 30 Seconds to Mars; Happy Mondays; Doris Day; August Burns Red; Elokuu; 5 Seconds of Summer; Dead by April; Three Days Grace; A Day to Remember; Ilta; Midnight Oil; Edgar Winter; Johnny Winter; Perjantai")
a("artisti-kivi", "Nimeä artisti tai yhtye, jonka nimessä on kivi, metalli tai jalokivi (esim. gold)",
  nimessa(r"\b(\w*stones?|rolling stones|stoned|rocks?|rocka?|kivi|kiven|\w+kivi|metal\w*|metalli\w*|iron|steel\w*|gold\w*|golden|kulta\w*|kulla\w*|silver\w*|hopea\w*|bronze\w*|bronski|platinum|diamonds?|timantti\w*|timantit|rub(y|ies)|emerald|sapphire|pearl|pearls|crystal|jade|opal|amber|topaz|zinc|copper|teräs\w*|rauta\w*|kupari\w*|pronssi\w*|helmi|chrome|mercury|titanium|brass|zirkonia|jewel|gem|cobalt)\b", r"\brocks?\b|goldberg|goldstein|goldsmith|goldman|golding\b|\blead\b|metalliliitto"),
  "Metallica; The Rolling Stones; Iron Maiden; Teräsbetoni; Freddie Mercury; Neil Diamond; Pearl Jam; Joss Stone; Goldfrapp; Stone Temple Pilots; Stone Sour; Queens of the Stone Age; Stone; Tapio Rautavaara; Suvi Teräsniska; King Diamond; Silverchair; The Stone Roses; Crystal Castles; Sly and the Family Stone; Steely Dan; Bronski Beat; Iron Butterfly; Golden Earring; Ruby; Emerald; Crystal Kay; Amber")
a("artisti-kuninkaallinen", "Nimeä artisti tai yhtye, jonka nimessä on king, queen, prince, lady tai kuningas",
  nimessa(r"\b(kings?|kingston|kingsmen|king's|queens?|princes?|princess\w*|lad(y|ies)|kuninga\w*|kunink\w*|kuningat\w*|prinssi\w*|prinses\w*|asfalttiprin\w*|\w+king|drag queen|queensrÿche|queensryche)\b", r"\b(?!king)\w{2,}king\b|leading|\brey\b|\broi\b"),
  "Queen; Prince; Lady Gaga; B.B. King; Kings of Leon; King Crimson; Queens of the Stone Age; Queen Latifah; King Diamond; Carole King; Gipsy Kings; Kuningas Pähkinä; Kuningasidea; Ben E. King; Lady A; Diana King; King Princess; Albert King; Freddie King; Queensrÿche; Lady Sovereign; Nat King Cole; Prince Royce; Prinssi Jusuf")
a("artisti-keho", "Nimeä artisti tai yhtye, jonka nimessä on ihmisen ruumiinosa (esim. pää tai head)",
  nimessa(r"(\b(\w*pää|pään|käsi|käden|kädet|jalka|jalat|silmä|silmät|silmien|sydän|sydämen|suu|suun|korva|korvat|nenä|nenän|sormi|sormet|tukka|tukan|hiukset|parta|nahka|luu|luut|luuta|maksa|persus|polvi|poski|hammas|hampaat|kieli|aivo\w*|hands?|eyes?|faces?|mouth|teeth|tooth|tongue|lips?|nose|ears?|fingers?|foot|feet|legs?|arms?|knee|heels?|hearts?|heartbreakers|heartless|brain\w*|skin|skins|bones?|hair|beards?|cheeks?|chin|belly|ass|butt|bodies|body|neck|shoulder|skull\w*|breast|ribs?|heads?)\b|\w+(head|heads|heart|eye|face|foot|fist|bones|hand|hands)\b)", r"the band|beachhead|surface|birkenhead|aircraft|beforehand|\bhead$^|whitehead|\b(ian|adam|jim|paul|robert) \w+(head|hand)$|suu ja|broadhand|firsthand"),
  "Cheek; Motörhead; Jari Sillanpää; Radiohead; Talking Heads; Portishead; Paleface; Terveet Kädet; The 69 Eyes; Heart; Third Eye Blind; Smash Mouth; Eagle-Eye Cherry; Captain Beefheart; Machine Head; Juliet Jonesin Sydän; Diamond Head; The Flaming Lips; Babyface; Five Finger Death Punch; Small Faces; Buckethead; Body Count; Pää Kii; Bright Eyes; Scarface; Bones")
q("yhd-radio", "Nimeä yhdyssana, jossa on sana radio (esim. radiokanava)", """
radioasema; autoradio|auton radio; radiokanava; radiojuontaja; radio-ohjelma|radioohjelma; radiomainos; kelloradio|herätyskelloradio; nettiradio|internetradio; radiopuhelin|radiopuhelimet; radioaktiivinen; radioaalto|radioaallot; radiohitti; radiotoimittaja; matkaradio; paikallisradio; radiolähetys; radiosoitto; radiolupa; radioamatööri; radio-ohjattava auto|radio-ohjattava|radioauto; yleisradio|yle; radiokuuntelija; radioääni; radiolähetin; radiovastaanotin; radiotaajuus; radiouutiset; radiomasto; radioaktiivisuus; radiosoittolista;
radiokuunnelma; radiostudio; radiohiljaisuus; radionappi; radioantenni; radiomafia; radionova; putkiradio; taskuradio; patteriradio; suihkuradio; kasettiradio; cd-radio; digiradio; aamuradio; kesäradio; jouluradio; lähiradio; merirosvoradio|piraattiradio; kouluradio; urheiluradio; uutisradio; musiikkiradio; iskelmäradio; rokkiradio|rockradio; lastenradio; kirkkoradio; sotilasradio; kenttäradio; laivaradio|meriradio; ilmailuradio; poliisiradio; jääkaappiradio; keittiöradio; mökkiradio; työmaaradio; rakennusradio; saunaradio; kylpyhuoneradio; satelliittiradio; kaupunkiradio; maakuntaradio; opiskelijaradio; viihderadio; puheradio; ularadio;
radiotekniikka; radioteknikko; radioinsinööri; radiokauppa; radiohuolto; radiokorjaaja; radiolaite; radioliikenne; radiosignaali; radioyhteys; radioteleskooppi; radiotähti; radiopersoona; radioyhtiö; radiotoiminta; radiotoimisto; radiotalo; radiomuseo; radiotorni; radiolinkki; radiohaastattelu; radiokonsertti; radiovisa; radiokilpailu; radiokampanja; radiopalvelu; radiosarja; radioreportaasi; radioselostus; radioselostaja; radiopäivä; radioaika; radioedit|radioversio; radiobiisi; radiolaulu; radiomusiikki; radioteatteri; radiojumalanpalvelus; radiohartaus; radiopappi; radiosaarna; radiolääkäri; radiovuosi; radiohistoria; radiomies; radionainen; radiopoika; radiotyttö; radiokuuluvuus; radiohäirintä; radiohäiriö; radiotutka; radiosondi; radiomajakka; radiosuunnistus; radiometri; radiologi; radiologia; radiokirurgia; radiohoito; radiokaappi; radiovahvistin; radiokaiutin; radionauhuri; radiomankka; radiokompassi; radiokuuloke|radiokuulokkeet; radiopiuha; radiotaajuudet; radiouutinen; radiotilaisuus; radiopalkinto; radiogaala; radiokello; radioherätys; radiomainonta; radiotuottaja; radiojohtaja; radiopäällikkö; radiolaitos; radioviestintä; radioviesti; radiokutsu; radioverkko; radiopiiri; radiosarjakuva; radiosinfoniaorkesteri|radion sinfoniaorkesteri|rso; radiokuoro; radioorkesteri|radio-orkesteri
""")
q("yhd-keikka", "Nimeä yhdyssana, jossa on sana keikka (esim. keikkabussi)", """
keikkapaikka; keikkabussi; keikkalippu|keikkaliput; keikkajuliste; keikkamatka; festarikeikka|festivaalikeikka; keikkakalenteri; klubikeikka; ryöstökeikka; keikkakuva|keikkakuvat; stadionkeikka; jäähyväiskeikka; baarikeikka; keikkatyö; keikkalava; keikkavaatteet|keikka-asu; keikkapaita; työkeikka; keikkatyöläinen; keikkailu; keikkayleisö; keikkapäivä; keikkailta; keikkamyyjä; keikkamyynti; areenakeikka|hallikeikka; akustinen keikka|akustikeikka; ilmaiskeikka; keikkatauko; keikkajännitys;
keikkakiertue; keikkakunto; keikkapalkkio; keikkapalkka; keikkaviikonloppu; keikkakesä; keikkavuosi; keikkasyksy; keikkarundi; keikkareissu; keikkaputki; keikkalista|keikkalistat; keikkaohjelma; keikkasetti; keikkabiisi|keikkabiisit; keikkakitara; keikkarumpali; keikkabasisti; keikkakitaristi; keikkabändi; keikkakokoonpano; keikkamiksaaja; keikkaroudari; keikkavalot; keikka-auto|keikkapaku; keikkakamat|keikkatavarat; keikkalaukku; keikkakengät; keikkamekko; keikkafiilis; keikkatunnelma; keikkaelämä; keikkakokemus; keikkamuisto|keikkamuistot; keikkavideo; keikkataltiointi|keikkaäänite; keikka-arvio|keikka-arvostelu; keikkaraportti; keikkaseura; keikkakaveri; keikkajono; keikkapaikat; keikkaravintola; keikkaklubi; keikkajärjestäjä; keikkatarjous; keikkapyyntö; keikkasopimus; keikkaperuutus; keikkakrapula; keikkahuuma; keikkamankeli; keikkakassa; keikkarahat; keikkabudjetti; keikkatilaisuus; keikka-aika; keikkaväsymys; keikkarutiini; keikkapuhe; keikkamoka;
kesäkeikka; joulukeikka; pikkujoulukeikka; vappukeikka; uudenvuodenkeikka; juhannuskeikka; synttärikeikka|syntymäpäiväkeikka; juhlakeikka; hääkeikka; firmakeikka; yrityskeikka; yksityiskeikka; ulkoilmakeikka; ulkokeikka; puistokeikka; torikeikka; kirkkokeikka; koulukeikka; laivakeikka|risteilykeikka; ravintolakeikka; pubikeikka; kotikeikka; olohuonekeikka; striimikeikka|nettikeikka; ensikeikka|ekakeikka; debyyttikeikka; paluukeikka|comebackkeikka; loppuunmyyty keikka; julkkarikeikka|levynjulkaisukeikka; hyväntekeväisyyskeikka; tukikeikka; lämppärikeikka|lämmittelykeikka; soolokeikka; bändikeikka; rokkikeikka|rock-keikka; hevikeikka|metallikeikka; punkkeikka; räppikeikka|rap-keikka; jazzkeikka; dj-keikka; tanssikeikka; lavakeikka; humppakeikka; lastenkeikka; ulkomaankeikka; tuurauskeikka|tuuraajakeikka; sijaiskeikka; iltakeikka; yökeikka; viikonloppukeikka; päiväkeikka; aamukeikka; pikakeikka; lisäkeikka; viimeinen keikka; salakeikka|yllätyskeikka; pihakeikka; kattokeikka; mallikeikka; juontokeikka; puhekeikka; stand up -keikka|standupkeikka; mainoskeikka; kuvauskeikka; remonttikeikka; siivouskeikka; taksikeikka; muuttokeikka; pankkikeikka; murtokeikka; varkauskeikka; huumekeikka; palokeikka|hälytyskeikka; ambulanssikeikka; poliisikeikka
""")
q("hellittely", "Nimeä hellittelynimi, jota voi käyttää rakkauslaulussa (esim. beibi)", """
kulta|kultsi|kultaseni|kultani|kultanen|kultainen; rakas|rakkaani|rakkain|rakkaimpani|rakkaus; muru|muruseni|murunen|muruni|murut; beibi|baby|beibe|bebe|beib; hani|honey|hunni; enkeli|enkelini|angel; armas|armaani|armahain|armahin; darling|daarling; kulta pieni|kultapieni|kultapuppeli|kultamussukka; mussukka|mussu|mussukkani; pupu|pupuseni|pupuliini|pupunen; tyttöseni|tyttö|tyttöni|typy; sydänkäpy|sydänkäpyseni|sydänkäpynen; prinsessa|prinsessani; aarre|aarteeni|aarre pieni; sulo|suloinen|suloiseni; söpö|söpis|söpöläinen|söpönen; ihana|ihanuus|ihanaiseni|ihanainen; oma kulta|oma rakas|oma; hanipöö|hunajapupu|honeybunny|honey bunny|hunajainen; nalle|nallekarhu|nallepuh; kisu|kissa|kisuli|kisumirri|kissanpentu; sweetie|sweetheart|swetie; kaunokainen|kaunis|kaunotar|kaunoinen; tähti|tähtönen|tähtöseni|tähteni;
poju|poika|poikaseni; ruusu|ruusuni|ruusunnuppu; kyyhkyläinen|kyyhkynen|kyyhky; lintu|lintuseni|lintunen|pikkulintu; perhonen|perhoseni; aurinko|auringonsäde|aurinkoinen|päivänsäde|sunshine; hunaja|hunajani; sokeri|sugar|sokeripala|sokeripuppeli; karkki|namu|namunen|nami|candy; pusu|pusuhuuli|pusupupu; nuppu|nuppunen|nuppuseni; kukka|kukkanen|kukkaseni; lemmikki|lemmikkini; lempi|lemmitty|lemmittyni; my love|love|lööv; rakkain ystävä|ystäväni; mielitietty|mielitiettyni; heila|heilani; hempukka|hemppu; impi|neito|neitonen|neitoseni; prinssi|prinssini; kuningatar|kuningattareni|queen; kuningas|kuninkaani; leidi|lady; mami|mamma|mama; papi|papito|daddy; bae; boo|my boo; babe; dear|my dear; my girl; my boy; mi amor|amor|amore|amore mio; corazón|corazon; mon amour|mon cheri|cheri|chérie; liebling|schatz|schatzi; älskling|min älskling; habibi|habibti; señorita|senorita; bella|bellissima; mademoiselle; honeypie|honey pie|sweetie pie; sugar baby|sugar daddy; doll|nukke|nukkeni|barbie; pumpkin|kurpitsa; cupcake|kuppikakku; cookie|keksi; muffinssi|muffini; angel eyes|enkelisilmä; sinisilmä|sinisilmäni; ruskeasilmä|ruskosilmä; siippa; puoliso|vaimo|vaimoke; mieheni|ukkokulta|ukko|ukkeli; eukko|akka|muija; emäntä|emäntäni; isäntä; mirri|mirrikissa|kissimirri; rotta|hiiri|hiireni|hiirulainen|hiirulaiseni; possu|possunen|possuseni; karhu|karhuni|karhunen; leijona|leijonani; tiikeri|tiger; panda; kettu|kettuseni; orava|oravainen; kala|kalaseni; ankka|ankkaseni; siili; mansikka|mansikkani|mansikkapaikka; mustikka; kirsikka|cherry; vadelma; omena|omenani; persikka|peach; pulla|pullaseni|korvapuusti; piparkakku|piparkakkuni; toffee|suklaa|suklaasydän; timantti|jalokivi|helmi|helmeni; unelma|unelmani|dream girl; elämäni|elämäni rakkaus|love of my life; sydämeni|sydän|sydänystävä|sydämeni valittu; valittuni|valittu; kaikkeni|mun kaikki; ainoa|ainoani|ainokainen|ainokaiseni; ikioma|omani; onni|onneni; sielunkumppani|sielunkumppanini; höpsö|höpönassu; nassu|nassukka|nasu; rassukka; pallero|palleroinen|palleroiseni; pikkuinen|pikkuiseni|pikkuseni|pienoinen|pienokainen; vauva|vauvani; tipu|tipuseni; hömppä; tyllerö|tylleröinen; keiju|keijuni|keijukainen; merenneito; jumalatar|jumalattareni|venus; romeo; julia; casanova; sankari|sankarini; ritari; supertähti|superstar
""")
q("lauluaani", "Nimeä sana, jolla voi kuvata laulajan ääntä (esim. käheä)", """
käheä|käheenä|käheä ääni; kaunis|kauniin; matala|möreä matala|syvän matala; korkea|korkee; kirkas|kirkkaan; voimakas|voimakkaan|vahva|vahvan; heleä; möreä|möreän; karhea|karheeta|karkea; pehmeä|pehmee|pehmoinen; syvä; enkelimäinen|enkelin ääni|taivaallinen; kimeä|kimakka; hiljainen|hiljaa; kovaääninen|kova|kovaa|äänekäs|luja; puhdas; samettinen|sametinpehmeä; nasaali|nenä-ääni|honottava|honottaa; ruosteinen|raspi|raspinen|rahiseva; tumma; rosoinen|rouhea; särkynyt|särkyvä|särisevä; tulkitseva|tunteellinen|tunteikas; ihana|upea|mahtava|hieno|uskomaton; vetävä|seksikäs|sensuelli;
nuotinvierestä|epävireinen|falski|vireetön|nuotin vieressä; vireinen|puhdasvireinen|vireessä; soinnukas|soinnikas|sointuva; kuulas|kristallinkirkas|kristallinen; kantava; hento|hentoinen|ohut|heiveröinen; tuhti|jykevä; jylisevä|jylhä|jyrisevä; kähisevä|korisee|koriseva; murahteleva|murina|örinä|öristen|muriseva; kiljuva|kirkuva|huutava; raakkuva|rääkyvä|rääkyy|rääkynä; vinkuva|vikisevä|vinkuna; mankuva|valittava; piipittävä|pipittävä; kuiskaava|kuiskiva|supiseva; hengittävä|henkäilevä|huokaileva; väräjävä|värisevä|vapiseva|tärisevä|vibraava; lämmin; kylmä; pirteä|iloinen; surullinen|surumielinen|haikea|melankolinen|alakuloinen; herkkä|herkän; makea|hunajainen|siirappinen|sokerinen; kultainen|kultakurkku; hopeinen; lapsenomainen|lapsekas|lapsellinen; nuorekas; vanha|kulunut; väsynyt|uupunut; juopunut|känninen; tupakkainen|viskibasso|viskinen; miehekäs|miehinen|maskuliininen; naisellinen|feminiininen; poikamainen; tyttömäinen; persoonallinen|omaperäinen|omalaatuinen|erikoinen; tunnistettava; ainutlaatuinen; monipuolinen|laaja|laaja-alainen; koulutettu; oopperamainen|klassinen; mahtipontinen|dramaattinen; popahtava; rokki|rokahtava|rockääni; soulahtava|soul-ääni; bluesahtava|bluesmainen; jazzahtava; hevi|hevimäinen; aggressiivinen|vihainen|raivoisa; pelottava|demoninen; robottimainen|konemainen|autotune; metallinen|peltinen; tasainen|monotoninen; täyteläinen|täysi|runsas; rikas; kevyt; raskas; raikas; ilmava|ilmaisuvoimainen; leijuva|utuinen; tukkoinen|flunssainen|limainen; kireä|kiristetty|pinnistetty; rento|letkeä|laiska; venyvä|joustava|notkea; rytmikäs|rytmillinen; räjähtävä|energinen; villi; hallittu|varma; epävarma|arka|ujo; tyyni|rauhallinen|rauhoittava; unettava|uninen|unelias; ärsyttävä|raivostuttava|rasittava; kamala|kauhea|hirveä|ruma|huono; naurettava|hassu|hauska; terävä|pistävä|läpitunkeva; viiltävä; kaikuva|kumiseva|kumea; ontto; soiva; laulava; lempeä|hellä; ystävällinen; mystinen|salaperäinen; maaginen|lumoava|hypnoottinen; koskettava|liikuttava; naukuva|kissamainen; murea; paksu; terve; sointuisa|melodinen|melodisen; hunajaisen pehmeä|silkkinen|silkinpehmeä; basso|bassoääninen; baritoni; tenori; sopraano; altto; falsetti
""")
# --- koonti


def nayta(t, n):
    """Lyhyt tarkistus yhdellä ajolla: osuneet sanat, kärki ja listoilta puuttuvat."""
    if t in Y.BIISIT:
        X.tarkista(t, Y.BIISIT[t][1], Y.BIISIT[t][3].replace("+", ""))
        r, uusia = Y.biisirivit(t)
        uusia = PUUTTUU[t]
        m = re.compile(Y.BIISIT[t][1], re.I)
        c = collections.Counter(o.group(0).lower() for o in (m.search(x["n"]) for x in r) if o)
        print("## osumat", t, len(r), (", ".join(f"{k} {i}" for k, i in c.most_common(70)))[:800])
    else:
        r, uusia = (Y.artistirivit(t) if t in Y.ARTISTIT else S.sanarivit((SANAT[t][1],))), []
    print("##", t, len(r), "EI LISTOILLA:" + str(uusia) if uusia else "", "| seuraavat:", "; ".join(x["n"][:40] for x in r[n[0]:n[1]]))


def main():
    if sys.argv[1:2] == ["nayta"]:
        for t in sys.argv[2].split(","):
            nayta(t, [int(x) for x in sys.argv[3].split("-")])
        return
    listat, kys = {}, []
    for t, (teksti, malli, _, karki, _p) in Y.BIISIT.items():
        listat["s8-biisi-" + t] = Y.biisirivit(t)[0]
        kys.append({"id": "s8-biisi-" + t, "k": teksti, "l": "s8-biisi-" + t, "p": "biisit"})
    for t, (teksti, *_) in Y.ARTISTIT.items():
        listat["s8-" + t] = Y.artistirivit(t)
        kys.append({"id": "s8-" + t, "k": teksti, "l": "s8-" + t, "p": "suomi" if "suomalai" in teksti else "maailma"})
    for t, (teksti, v) in SANAT.items():
        listat["s8-sana-" + t] = S.sanarivit((v,))
        kys.append({"id": "s8-sana-" + t, "k": teksti, "l": "s8-sana-" + t, "p": "lajit", "vajaa": True})
    json.dump({"aihe": "yh5-uudet", "lahteet": ["pelin nykyiset biisi- ja artistilistat", "käsin koottu yleissanasto"],
               "listat": listat, "kysymykset": kys}, open(ULOS + ".tmp", "w"), ensure_ascii=False, separators=(",", ":"))
    json.load(open(ULOS + ".tmp"))
    os.replace(ULOS + ".tmp", ULOS)
    print("; ".join(f"{t[3:]} {len(r)}" for t, r in listat.items()))
    print("kärjestä pois:", {t: v for t, v in PUUTTUU.items() if v})
    print(len(kys), "kysymystä", "ALLE 80: " + str([t for t, r in listat.items() if len(r) < 80]))


if __name__ == "__main__":
    main()
