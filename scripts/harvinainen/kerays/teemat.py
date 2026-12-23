"""Biisit teemoittain: karaoke, kesä, rakkaus, bileet, valssi, humppa, hengelliset,
juomalaulut, häät, eurodance, disko, voimaballadit, poikabändit ja urheilu.

Lähteet: MusicBrainz (teemakokoelmalevyjen kappaleet: monellako levyllä biisi on =
tuttuus), valmiiden keruiden biisilistat (perinne, hitit, biisit), biisivuodet.json
(artisti -> biisit) ja katalogi.json. Kärjen suosio on annettu käsin.

    python3 scripts/harvinainen/kerays/teemat.py          (hakee MusicBrainzista)
    python3 scripts/harvinainen/kerays/teemat.py --ei-mb  (vain välimuisti ja muut lähteet)
"""
import collections, hashlib, json, os, re, sys, time, unicodedata, urllib.parse, urllib.request

TAMA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(TAMA))
from wd import UA, VM  # noqa: E402

DATA = os.path.join(os.path.dirname(TAMA), "data")
ULOS = os.path.join(DATA, "kerays", "teemat.json")
JUURI = os.path.dirname(os.path.dirname(os.path.dirname(TAMA)))
EI_MB = "--ei-mb" in sys.argv
LEVYJA = int(os.environ.get("TEEMAT_LEVYJA", "36"))


def avain(x):
    x = unicodedata.normalize("NFD", str(x).lower().replace("&", " ja ").replace("’", "'").replace("'", ""))
    x = "".join(c for c in x if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", x).strip()


def siisti(x):
    x = re.sub(r"\s*[\(\[].*?[\)\]]", "", x.replace("’", "'").replace("‐", "-"))
    x = re.sub(r"\s+[-–]\s+.*$", "", x).strip(" *.\"")
    return x


ROSKA = re.compile(r"potpuri|sikerm|medley|megamix|\bintro\b|\boutro\b|\s/\s|^track \d|^\[|karaoke version|bonus track|^interview|^raita ", re.I)

# ---------------------------------------------------------------- MusicBrainz

K = " AND secondarytype:compilation"
FI = " AND country:FI"
HAUT = {
    "karaoke": ["release:karaoke" + FI, "release:karaoke*" + FI, "release:yhteislaul*" + FI],
    "kesa": ["release:kesähit*" + K, "release:kesäbiisi*", "release:kesä*" + FI + K, "release:suvi*" + FI + K,
             "release:juhannus*" + FI, 'release:"summer hits"' + FI, "release:mökki*" + FI + K],
    "rakkaus": ["release:rakkauslaul*", "release:rakkaus*" + FI + K, "release:balladi*" + FI + K,
                "release:tunteella" + FI + K, "release:love" + FI + K, 'release:"love songs"' + FI + K],
    "bile": ["release:bilehit*", "release:bilebiisi*", "release:bile*" + FI + K, "release:bileet" + FI,
             "release:party" + FI + K, "release:pikkujoul*" + FI],
    "valssi": ["release:valssi*" + FI, "release:valssi*", "release:valssit*" + FI + K],
    "humppa": ["release:humppa*" + FI, "release:humpat" + FI, "release:jenkka*", "release:jenkat"],
    "hengellinen": ["release:virsi*" + FI, "release:virret" + FI, "release:hengelli*", "release:gospel*" + FI + K],
    "juoma": ["release:juomalaul*", "release:snapsilaul*", "release:snapsvisor*", "release:ryyppylaul*", "release:rekilaul*"],
    "haat": ["release:häämusiikk*", "release:häälaul*", "release:häät" + FI, 'release:"häävalssi"', "release:häämarssi*"],
    "voima": ['release:"power ballads"' + K, 'release:"rock ballads"' + K, "release:rockballadi*"],
    "urheilu": ["release:jääkiek*", "release:leijonat" + FI, 'release:"stadium anthems"', "release:urheilu*" + FI,
                'release:"sport anthems"', "release:kiekko*" + FI],
    "disko": ["release:disko*" + FI + K, "release:disco" + FI + K],
    "eurodance": ["release:eurodance*" + K, "release:dancemania*" + FI],
}


TAKARAJA = time.time() + float(os.environ.get("TEEMAT_SEKUNNIT", "3600"))


def mb(u):
    """Kuten wd.hae (sama välimuisti), mutta luovuttaa nopeasti, jos MusicBrainz on ruuhkassa."""
    url = "https://musicbrainz.org/ws/2/" + u
    p = os.path.join(VM, hashlib.sha1(url.encode()).hexdigest() + ".json")
    if os.path.exists(p):
        return json.load(open(p))
    if EI_MB or time.time() > TAKARAJA:
        return {}
    for yritys in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                tulos = json.load(r)
            json.dump(tulos, open(p, "w"))
            time.sleep(1.1)
            return tulos
        except Exception:
            time.sleep(1.5 * (yritys + 1))
    print("ohitettu:", u[:70], flush=True)
    return {}


def laske(aihe):
    """avain -> [näytettävä nimi, levyjen määrä]"""
    haut = []
    for q in HAUT[aihe]:
        d = mb("release/?" + urllib.parse.urlencode({"query": q, "fmt": "json", "limit": 100}))
        loydot = {}
        for r in d.get("releases", []):
            loydot.setdefault((r.get("release-group") or {}).get("id", r["id"]), r["id"])
        haut.append(list(loydot.items()))
    # vuorotellen jokaisesta hausta, ettei yksi haku täytä kiintiötä
    levyt = {}
    for i in range(100):
        for h in haut:
            if i < len(h) and len(levyt) < LEVYJA:
                levyt.setdefault(*h[i])
    nimet, maara = collections.defaultdict(collections.Counter), collections.Counter()
    for rid in levyt.values():
        d = mb(f"release/{rid}?inc=recordings&fmt=json")
        kpl = [t["title"] for m in d.get("media", []) for t in m.get("tracks", [])]
        for k, n in {avain(siisti(t)): siisti(t) for t in kpl if not ROSKA.search(t)}.items():
            if k and len(n) <= 80 and not ROSKA.search(n):
                nimet[k][n] += 1
                maara[k] += 1
    print(aihe, len(levyt), "levyä", len(maara), "biisiä", flush=True)
    return {k: [nimet[k].most_common(1)[0][0], maara[k]] for k in maara}


# ---------------------------------------------------------------- omat lähteet

def kerays(tiedosto):
    return json.load(open(os.path.join(DATA, "kerays", tiedosto)))["listat"]


PERINNE, HITIT = kerays("perinne.json"), kerays("hitit.json")
MAAILMA, SUOMI_B, TUTUT = kerays("biisit-maailma.json"), kerays("biisit-suomi.json"), kerays("tutut.json")

NIMI = {}      # avain -> näytettävä nimi
ALIAKSET = {}  # avain -> muut kirjoitusasut
for lista in [PERINNE["perinne-biisit-fi"], PERINNE["perinne-biisit-ulk"], HITIT["hitit-biisit"],
              *MAAILMA.values(), *SUOMI_B.values(), *TUTUT.values()]:
    for r in lista:
        k = avain(r["n"])
        NIMI.setdefault(k, r["n"])
        if r.get("a"):
            ALIAKSET.setdefault(k, r["a"])

KATALOGI = json.load(open(os.path.join(JUURI, "katalogi.json")))
BOOSTI = {}
for x in KATALOGI:
    k = avain(siisti(x["title"]))
    NIMI.setdefault(k, siisti(x["title"]))
    BOOSTI[k] = max(BOOSTI.get(k, 0), {1: 24, 2: 14, 3: 7}.get(x["tier"], 3))
VUODET = json.load(open(os.path.join(DATA, "biisivuodet.json")))
ARTISTIT = collections.defaultdict(dict)
for osa in VUODET.values():
    for a, biisit in osa.items():
        ARTISTIT[avain(a)].update(biisit)


def artistien_biisit(nimet, vuodet=(0, 9999)):
    """Listattujen artistien biisien avaimet (näyttönimi löytyy NIMI-taulusta)."""
    tulos = collections.Counter()
    puuttuu = []
    for a in nimet:
        biisit = ARTISTIT.get(avain(a), {})
        loytyi = 0
        for b, (alku, loppu) in biisit.items():
            k = avain(b)
            if vuodet[0] <= alku <= vuodet[1] and k in NIMI:
                tulos[k] += 1
                loytyi += 1
        for x in KATALOGI:
            if avain(x["artist"]) == avain(a) and vuodet[0] <= (x.get("year") or 0) <= vuodet[1]:
                tulos[avain(siisti(x["title"]))] += 1
                loytyi += 1
        if not loytyi:  # ei muissa lähteissä: MusicBrainzin levytykset
            m = mb_artisti(a)
            for k, n in m.items():
                tulos[k] += min(n, 3)
            if not m:
                puuttuu.append(a)
    if puuttuu:
        print("  ei biisejä:", ", ".join(puuttuu), flush=True)
    return tulos


def mb_artisti(artisti):
    """Artistin levytysten nimet MusicBrainzista (kun muissa lähteissä ei ole häntä)."""
    d = mb("recording/?" + urllib.parse.urlencode({"query": f'artist:"{artisti}" AND status:official', "fmt": "json", "limit": 100}))
    tulos = collections.Counter()
    for r in d.get("recordings", []):
        if avain(artisti) not in {avain(c.get("name", "")) for c in r.get("artist-credit", []) if isinstance(c, dict)}:
            continue
        n = siisti(r["title"])
        if n and len(n) <= 80 and not ROSKA.search(n):
            NIMI.setdefault(avain(n), n)
            tulos[avain(n)] += 1
    return tulos


def sanalla(regex):
    r = re.compile(regex, re.I)
    return [k for k, n in NIMI.items() if r.search(n)]


# ---------------------------------------------------------------- lista

def rivit(karki, maarat, muut=(), lisat=""):
    """karki: 'Nimi|alias' riveinä, ilmeisin ensin. maarat: avain -> (nimi, n)."""
    haku, tulos = {}, []

    def lisaa(nimi, aliakset, s):
        asut = [nimi, *aliakset]
        if not avain(nimi) or any(avain(a) in haku for a in [nimi]):
            return
        r = {"n": nimi, "a": [], "s": s}
        tulos.append(r)
        for a in asut:
            if avain(a) and avain(a) not in haku:
                haku[avain(a)] = r
                if a != nimi:
                    r["a"].append(a)

    for i, rivi in enumerate(x for x in karki.strip().split("\n") if x.strip()):
        n, *a = [x.strip() for x in rivi.split("|")]
        lisaa(n, a + ALIAKSET.get(avain(n), []), round(3000 / (i + 2), 2))
    for i, n in enumerate(x for x in lisat.split("|") if x):
        lisaa(NIMI.get(avain(n), n), [n] + ALIAKSET.get(avain(n), []), round(90 - i, 2))
    maarat = {k: v for k, v in maarat.items() if not ROSKA.search(v[0]) and not ROSKA.search(NIMI.get(k, v[0]))}
    muut = [k for k in muut if not ROSKA.search(NIMI[k])]
    for k, (n, m) in sorted(maarat.items(), key=lambda x: (-x[1][1], -BOOSTI.get(x[0], 0))):
        lisaa(NIMI.get(k, n), ALIAKSET.get(k, []), min(8 * (m - 1), 56) + BOOSTI.get(k, 0) + 2)
    for k in muut:
        lisaa(NIMI[k], ALIAKSET.get(k, []), BOOSTI.get(k, 0) + 1)
    tulos.sort(key=lambda r: -r["s"])
    return [{"n": r["n"], **({"a": r["a"]} if r["a"] else {}), "s": r["s"]} for r in tulos]


def yhdista(a, *laskurit):
    for l in laskurit:
        for k, m in l.items():
            if k not in NIMI:
                continue
            if k in a:
                a[k][1] += min(m, 3)
            else:
                a[k] = [NIMI[k], min(m, 3)]
    return a


# ---------------------------------------------------------------- kärjet (käsin)

KARJET = {}
KARJET["karaoke"] = """
Paratiisi
Bohemian Rhapsody
Satumaa
My Way
Sata salamaa
Olen suomalainen
Dancing Queen
Levoton tyttö
Minä olen muistanut
Murheellisten laulujen maa
Vicki
I Will Survive
Mamma Mia
Autiotalo
Joutsenlaulu
Sweet Caroline
Jos vielä oot vapaa
Yö
Hopeinen kuu
Kaksi vanhaa puuta
Angels
Romanssi
I Will Always Love You
Summer of '69
Wonderwall
Rentun ruusu
Kuurupiiloa
Hengaillaan
Total Eclipse of the Heart
Let It Be
"""
KARJET["kesa"] = """
Kesäkatu
Hyvää kesää|Hyvää kesää!
Summer of '69
Kesä ja yö
Summertime
Sata kesää, tuhat yötä
Kesäyö
Ihana kesä
Kesäduuni
Summer Nights
Aurinkolaulu
Kesäpäivä
Juhannustanssit
Vamos a la playa
Macarena
Despacito
Summertime Sadness
Kesärenkaat
In the Summertime
Summer Wine
Cruel Summer
Paratiisi
Rantakadun kesä
Kesän lapsi
Walking on Sunshine
Kokomo
Mökkitie
Summer Jam
One Kiss
Lambada
"""
KARJET["rakkaus"] = """
I Will Always Love You
My Heart Will Go On
Love Me Tender
Perfect
All of Me
Yesterday
Something Stupid
Can't Help Falling in Love
Nothing Compares 2 U
Hello
Without You
Endless Love
Hopeinen kuu
Kaksi vanhaa puuta
Minä rakastan sinua
Jos sä tahdot niin
Kuka keksi rakkauden
Still Loving You
Always
Love Story
Everything I Do|(Everything I Do) I Do It for You
Careless Whisper
Unchained Melody
Someone Like You
Wonderful Tonight
Your Song
Thinking Out Loud
Lady in Red|The Lady in Red
Nothing Else Matters
I Don't Want to Miss a Thing
"""
KARJET["bile"] = """
I Gotta Feeling
Bailando
Macarena
Sandstorm
Gangnam Style
Cha Cha Cha
Dancing Queen
Uptown Funk
Freestyler
Letkis
Hengaillaan
Mambo No. 5
YMCA|Y.M.C.A.
We Are the Champions
Party Rock Anthem
The Ketchup Song
Who Let the Dogs Out
Barbie Girl
Celebration
We Like to Party
Pump It
Shots
Blue
Cotton Eye Joe
Waka Waka
Mr. Saxobeat
Jump Around
Timantit on ikuisia
Ievan polkka
Las Ketchup
"""
KARJET["valssi"] = """
Tonavan kaunoiset|An der schönen blauen Donau|The Blue Danube|Sininen Tonava
Metsäkukkia
Kulkurin valssi
Häävalssi
Lapin jenkka
Valssi Vapaalle|Vapauden valssi
Sininen uni
Romanssi
Kultainen nuoruus
Tulipunaruusut
Lokki
Orvokkeja
Elämän valssi
Päivänsäde ja menninkäinen
Sateenkaaren tuolla puolen
Säkkijärven polkka
Kaunis Veera
Emma|Emma-valssi
Hiljaa soivat kitarat
Muistojen valssi
Kaksipa poikaa Kurikasta
Valssi menneiltä ajoilta
Keisarivalssi|Kaiser-Walzer
Wienin metsän tarinoita
Kukkien valssi
Jazz-sarjan valssi nro 2|Toinen valssi|Waltz No. 2
Surullinen valssi|Valse triste
Hyvästijättö
Tähti ja meripoika
Moon River
"""
KARJET["humppa"] = """
Kaksi vanhaa tukkijätkää
Humppaa tai kuole
Lapin jenkka
Säkkijärven polkka
Jenkka Jenkki
Raatikkoon
Lauantai-illan humppa
Väliaikainen
Rovaniemen markkinoilla
Ievan polkka
Njet Molotoff
Letkis|Letkajenkka
Humppa-Veikko
Humppaveikot
Poikamies
Nuoruustango
Kesäillan valssi
Tampereen valssi
Pieni polkka
Daiga daiga duu
Akselin ja Elinan häävalssi
"""
KARJET["hengellinen"] = """
Suvivirsi|Jo joutui armas aika
Enkeli taivaan|Enkeli taivaan lausui näin
Maa on niin kaunis
Oi Herra, jos mä matkamies maan|Matkamies
Herraa hyvää kiittäkää
Jumala ompi linnamme
Soi kunniaksi Luojan
Amazing Grace
Ystävä sä lapsien
Taivas on sininen ja valkoinen
Mä silmät luon ylös taivaaseen
Sinuun turvaan Jumala
Tällä kohtaa
Joka aamu on armo uus
Olen kuullut on kaupunki tuolla
Kirkkoon
Tule kanssani Herra Jeesus
Herra, kädelläsi
Kiitos sulle Jumalani
Päivä vain ja hetki kerrallansa|Päivä vain
On suuri sun rantas autius
Kosketa minua Henki
Ilta on tullut Luojani
Levolle lasken Luojani
Armolaulu
Oi Herra suuri|How Great Thou Art
Kiitos Jeesus
Hallelujah
Oh Happy Day
Totuuden Henki
"""
KARJET["juoma"] = """
Helan går
Kännissä taas
Vodkaa, komisario Palmu
Juomaripoikien laulu
Nyt juodaan
Kalja
Viina, terva ja sauna
Pieni ryyppy
Rantamökissä
Halli hallaa
Nubbeparlamentet
Ryyppy
"""
KARJET["haat"] = """
Häävalssi
Häämarssi|Wedding March
Akselin ja Elinan häävalssi|Akseli ja Elina
Perfect
All of Me
A Thousand Years
Prinsessalle
Minä rakastan sinua
I Will Always Love You
Canon|Kaanon D-duurissa|Canon in D
Morsiusmarssi|Bridal Chorus|Lohengrinin häämarssi|Here Comes the Bride
Can't Help Falling in Love
Ave Maria
Marry You
Thinking Out Loud
Kaksi vanhaa puuta
Tässä tuulessa
Ikuinen
Ensitanssi
Endless Love
Love Me Tender
Sinulle
Maa on niin kaunis
Kultaiset korvarenkaat
My Heart Will Go On
Wonderful Tonight
Amazing Grace
Hallelujah
Sugar
White Wedding
"""
KARJET["voima"] = """
Still Loving You
Wind of Change
Nothing Else Matters
I Don't Want to Miss a Thing
Total Eclipse of the Heart
Every Rose Has Its Thorn
Carrie
November Rain
Always
Alone
I Want to Know What Love Is
Here I Go Again
Forever Young
The Final Countdown
Bed of Roses
Is This Love
To Be with You
More Than Words
Don't Cry
Listen to Your Heart
It Must Have Been Love
Dream On
The Flame
Heaven
Wasted Years
High Enough
Angel
I Remember You
Love Hurts
Purple Rain
"""
KARJET["urheilu"] = """
We Are the Champions
We Will Rock You
Den glider in
Löikö mörkö sisään|Mörkö
Taivas varjele
The Final Countdown
Sweet Caroline
Eye of the Tiger
Seven Nation Army
Waka Waka
Ihanaa, Leijonat, ihanaa
Antaa sen soida
Poika saunoo
Freed from Desire
Sandstorm
Olé Olé Olé
Kalinka
Rock and Roll Part 2
Thunderstruck
Jump
Cha Cha Cha
You'll Never Walk Alone
Song 2
Chelsea Dagger
Kyllä lähtee
Hockey Night
Wavin' Flag
The Cup of Life
Zombie Nation|Kernkraft 400
Welcome to the Jungle
"""
KARJET["disko"] = """
I Will Survive
Stayin' Alive
Dancing Queen
YMCA|Y.M.C.A.
Daddy Cool
Hot Stuff
Born to Be Alive
Night Fever
Rasputin
Le Freak
Don't Stop 'til You Get Enough
It's Raining Men
Gimme! Gimme! Gimme!
Celebration
Funkytown
Disco Inferno
Ma Baker
Le Disko
Kun me diskossa suudeltiin
Boogie Wonderland
September
We Are Family
I Feel Love
Yes Sir, I Can Boogie
In the Navy
Sunny
Last Dance
Ring My Bell
You Should Be Dancing
Voulez-Vous
"""
KARJET["eurodance"] = """
Freestyler
What Is Love
Rhythm Is a Dancer
Barbie Girl
Blue
Scatman
Mr. Vain
The Rhythm of the Night
All That She Wants
Cotton Eye Joe
Be My Lover
Coco Jamboo
We Like to Party
Boom, Boom, Boom, Boom!!|Boom Boom Boom Boom
No Limit
Sandstorm
Another Way
The Sign
Better Off Alone
Sing Hallelujah
It's My Life
Saturday Night
Move Your Body
How Much Is the Fish?
Eins, zwei, Polizei
Tarzan Boy
Short Dick Man
Around the World
Dr. Jones
Children
"""
KARJET["poika"] = """
I Want It That Way
What Makes You Beautiful
Everybody|Everybody (Backstreet's Back)
Bye Bye Bye
Dynamite
Story of My Life
Back for Good
Steal My Girl
As Long as You Love Me
Uptown Girl
Larger Than Life
Flying Without Wings
Best Song Ever
Live While We're Young
It's Gonna Be Me
Butter
Relight My Fire
Quit Playing Games|Quit Playing Games (with My Heart)
No Matter What
Drag Me Down
You Raise Me Up
Night Changes
Little Things
Picture of You
Love Me for a Reason
Pray
Shine
Girlfriend
Step by Step
MMMBop
"""

# Tuttuja biisejä, joita kokoelmat ja nimihaut eivät välttämättä tavoita.
LISAT = {
    "kesa": "Lähtisitkö|Aurinko|Sunshine Reggae|Here Comes the Sun|Tämä taivas tämä maa|Kesätuuli|Heinäkuun kesäyö|Nousuvesi|"
            "Club Tropicana|Hot Summer|Mansikkamäki|Kesän hitti|Rantabileet|Sunny|Mambo No. 5|Kesäpoika",
    "rakkaus": "Nuoruustango|Olet puolisoni nyt|Shallow|Angels|Iris|Amazed|True Colors|Kiss from a Rose|Sinun vuorosi|Tässä on kaikki|"
               "Jos mä annan sulle kaiken|Make You Feel My Love|How Deep Is Your Love|Creep|Sinun omasi|Pieni sydän|Just the Way You Are",
    "bile": "Timber|Levels|Don't Stop Believin'|Mr. Brightside|Wannabe|Ikuinen vappu|Jutataan|Tubthumping|Boom Boom Pow|Bilebändi|"
            "Lose Yourself|Poker Face|Don't Stop the Music|Wake Me Up|Titanium|Danza Kuduro",
    "valssi": "Muistatko Monrepos'n|Hopeinen kuu|Vaalea valssi|Tampereen valssi|Satumaan valssi|Ruususen valssi|Kirje sieltä jostakin|"
              "Orpopojan valssi|Äidin valssi|Kotkan ruusu|Sininen ja valkoinen|Kaksi vanhaa puuta|Sylvian joululaulu|Kodin kynttilät|"
              "Rosvo-Roope|Meripojan valssi|Vanhan myllyn taru|Muistojeni valssi|Delilah|Tennessee Waltz|Edelweiss|The Last Waltz|"
              "What a Wonderful World|Vaasan valssi|Saimaan valssi|Kesäinen valssi",
    "humppa": "Juokse sinä humma|Jätkän humppa|Humppa|Polkka|Ievan polkka|Orpopojan valssi|Humppa ei kuole",
    "hengellinen": "Sun haltuus, rakas Isäni|Kuule, Isä taivaan|Ylistetty Herraa|Jeesus, sinuun turvaan|Hoosianna|Herra siunaa|"
             "Herran siunaus|Oi Jumalan Karitsa|Siunaa ja varjele meitä|Lapsen usko|Jumalan kämmenellä|Evankeliumi|Kun on turva Jumalassa",
    "juoma": "Viinaa|Kossu|Koskenkorva|Krapula|Olutta|Nyt ryypätään|Kännissä|Whiskey in the Jar|Tequila|Red Red Wine|"
             "Juodaan viinaa|Beer|Tubthumping|Friends in Low Places",
    "haat": "Just the Way You Are|Sinun omasi|Pieni sydän|Onnenpäivä|Siskoni|All You Need Is Love|A Whole New World|Make You Feel My Love|"
            "Ensimmäinen suudelma|Sinä olet kaunis",
}


EURODANCE = """2 Unlimited|Aqua|Haddaway|Snap!|Culture Beat|Ace of Base|Dr. Alban|E-Type|La Bouche|Corona|Masterboy|Maxx|Cappella|
Fun Factory|Mr. President|Captain Jack|Vengaboys|Eiffel 65|Scooter|Real McCoy|DJ BoBo|Solid Base|Rednex|Whigfield|Alexia|Gala|
Sash!|Alice Deejay|Darude|Bomfunk MC's|Aikakone|Movetron|Taikapeili|Pandora|Basic Element|Leila K|Twenty 4 Seven|Activate|
Magic Affair|Intermission|Loft|U96|Sylver|Lasgo|Ian Van Dahl|DHT|Cascada|Basshunter|Günther|Crazy Frog|Smile.dk|Toy-Box|
Me & My|Daze|Dr. Bombay|Yaki-Da|Waldo's People|Kwan|JS16|Antiloop|Paradisio|2 Brothers on the 4th Floor|Playahitty|Ice MC|
Alexia|Double You|Jam & Spoon|Modjo|Sonique|Fragma|ATB|Robert Miles|Da Hool|Groove Coverage|Special D""".replace("\n", "").split("|")
DISKO = """Bee Gees|Boney M.|Donna Summer|Gloria Gaynor|Village People|Chic|Earth, Wind & Fire|KC and the Sunshine Band|
Kool & the Gang|Sister Sledge|The Trammps|Baccara|Ottawan|Patrick Hernandez|Lipps Inc.|Amii Stewart|Anita Ward|Tavares|
The Weather Girls|Silver Convention|Eruption|Dschinghis Khan|Arabesque|Hot Chocolate|Thelma Houston|Yvonne Elliman|
Sylvester|Cheryl Lynn|The Jacksons|Heatwave|A Taste of Honey|Shalamar|Odyssey|The Real Thing|La Bionda|Gibson Brothers|
Santa Esmeralda|Bellamy Brothers|Belle Epoque|Luv'""".replace("\n", "").split("|")
DISKO = [a for a in DISKO if a != "Bellamy Brothers"]
POIKA = """Backstreet Boys|NSYNC|*NSYNC|One Direction|Take That|Westlife|Boyzone|New Kids on the Block|BTS|Jonas Brothers|
Five|5ive|Blue|East 17|Caught in the Act|The Boyz|US5|McFly|Busted|The Wanted|Big Time Rush|Hanson|The Jackson 5|New Edition|
Boyz II Men|98 Degrees|O-Town|A1|JLS|The Vamps|5 Seconds of Summer|CNCO|Why Don't We|PRETTYMUCH|The Osmonds|Menudo|Bros|
Worlds Apart|Bad Boys Inc|Another Level|911|Stray Kids|Seventeen|EXO|TXT|Enhypen""".replace("\n", "").split("|")


def teema(nimi):
    maarat = laske(nimi) if nimi in HAUT else {}
    muut = []
    if nimi == "karaoke":
        # Karaokessa kelpaa kaikki tunnetut laulut: koko katalogi ja suurin osa kerätyistä biiseistä.
        muut = list(BOOSTI)
        muut += [avain(r["n"]) for r in HITIT["hitit-biisit"][:15000]]
        muut += [avain(r["n"]) for r in PERINNE["perinne-biisit-fi"][:15000]]
        muut += [avain(r["n"]) for r in PERINNE["perinne-biisit-ulk"][:8000]]
    elif nimi == "kesa":
        muut = sanalla(r"kes[äa]|\bsummer|\bsuvi|juhannus|helle")
    elif nimi == "rakkaus":
        muut = sanalla(r"rakk?a[us]|\blove|\bamor|\bsydän|\bheart|balladi")
    elif nimi == "bile":
        muut = sanalla(r"bile|\bparty|juhl|tanss|\bdance|celebrat|humppa")
        muut += list(artistien_biisit(EURODANCE))
    elif nimi == "valssi":
        muut = sanalla(r"valssi|\bwaltz|\bvalse|walzer")
    elif nimi == "humppa":
        muut = sanalla(r"humppa|jenkka|polkka")
        maarat = yhdista(maarat, artistien_biisit(["Eläkeläiset", "Humppa-Veikot"]))
    elif nimi == "hengellinen":
        muut = sanalla(r"virsi\b|jeesus|\bgospel|taivaan isä")
    elif nimi == "juoma":
        muut = sanalla(r"viina|kalja|olut|oluen|känni|ryyp|snapsi|\bsnaps|humala|juoma|juopp|\bbeer\b|whisk[ey]|tequila")
    elif nimi == "haat":
        muut = sanalla(r"häävalssi|häämarssi|\bhäät|\bhää|wedding|morsia|marry") + [k for k in map(avain, KARJET["rakkaus"].split("\n")) if k in NIMI]
    elif nimi == "urheilu":
        muut = sanalla(r"leijonat\b|kiekko|champions\b|\bgoal\b|futis|jalkapall|hockey|olympi")
    elif nimi == "disko":
        maarat = yhdista(maarat, artistien_biisit(DISKO, (1970, 1985)))
        muut = sanalla(r"disko|\bdisco")
    elif nimi == "eurodance":
        maarat = yhdista(maarat, artistien_biisit(EURODANCE, (1988, 2008)))
    elif nimi == "poika":
        maarat = artistien_biisit(POIKA)
        maarat = {k: [NIMI[k], min(m, 4)] for k, m in maarat.items()}
        for tiedosto, avaimet in ((MAAILMA, ["bm-backstreet-boys", "bm-one-direction", "bm-bts", "bm-jonas-brothers"]),
                                  (TUTUT, ["tutut-take-that", "tutut-westlife", "tutut-nsync"])):
            for lid in avaimet:
                for i, r in enumerate(tiedosto.get(lid, [])):
                    maarat.setdefault(avain(r["n"]), [r["n"], 4 if i < 8 else 2 if i < 30 else 1])
    return rivit(KARJET[nimi], maarat, muut, LISAT.get(nimi, ""))


# (teema, id, kysymys, vajaa)  -- tärkeimmät ensin (haetaan tässä järjestyksessä)
KYSYMYKSET = [
    ("karaoke", "karaokebiisi", "Nimeä karaokebiisi", True),
    ("kesa", "kesabiisi", "Nimeä kesäbiisi", True),
    ("rakkaus", "rakkauslaulu", "Nimeä rakkauslaulu tai balladi", True),
    ("bile", "bilebiisi", "Nimeä bilebiisi", True),
    ("valssi", "valssi", "Nimeä valssi", True),
    ("humppa", "humppa", "Nimeä humppa, jenkka tai polkka", True),
    ("hengellinen", "virsi", "Nimeä virsi tai hengellinen laulu", True),
    ("juoma", "juomalaulu", "Nimeä juomalaulu tai biisi ryyppäämisestä", True),
    ("haat", "haabiisi", "Nimeä biisi, joka sopii häihin", True),
    ("urheilu", "urheilubiisi", "Nimeä biisi, joka raikaa urheilukatsomossa tai liittyy urheiluun", True),
    ("voima", "voimaballadi", "Nimeä rockballadi", True),
    ("disko", "diskobiisi", "Nimeä diskobiisi", True),
    ("eurodance", "eurodance-biisi", "Nimeä eurodance-biisi", True),
    ("poika", "poikabandin-biisi", "Nimeä poikabändin biisi", True),
]


def main():
    listat, kysymykset = {}, {}
    if os.path.exists(ULOS):
        d = json.load(open(ULOS))
        listat, kysymykset = d["listat"], {q["id"]: q for q in d["kysymykset"]}
    vain = os.environ.get("TEEMAT_VAIN", "").split()  # vain nämä teemat, tässä järjestyksessä
    jarjestys = sorted((k for k in KYSYMYKSET if k[0] in vain), key=lambda k: vain.index(k[0])) if vain else KYSYMYKSET
    for t, tunnus, teksti, vajaa in jarjestys:
        lid = "teema-" + tunnus
        listat[lid] = teema(t)
        kysymykset[lid] = {"id": lid, "k": teksti, "l": lid, "p": "tapahtumat", **({"vajaa": True} if vajaa else {})}
        d = {"aihe": "teemat",
             "lahteet": ["MusicBrainz (teemakokoelmalevyt)", "scripts/harvinainen/data/kerays (perinne, hitit, biisit, tutut)",
                         "scripts/harvinainen/data/biisivuodet.json", "katalogi.json"],
             "listat": listat, "kysymykset": list(kysymykset.values())}
        json.dump(d, open(ULOS + ".tmp", "w"), ensure_ascii=False, separators=(",", ":"))
        os.replace(ULOS + ".tmp", ULOS)
        print("valmis", lid, len(listat[lid]), flush=True)


if __name__ == "__main__":
    main()
