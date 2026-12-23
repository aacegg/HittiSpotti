"""Laulut tilanteen mukaan: häät, hautajaiset, nuotio, kiekkokatsomo, lavatanssit, diskot jne.

Lähteet: MusicBrainz (teemakokoelmalevyt, teemat.py:n haku ja välimuisti), valmiiden
keruiden laululistat (laulut, perinne, hitit, teemat) ja katalogi.json. Näissä
kelpaaminen on makuasia: tunnetut hitit hyväksytään matalalla suosiolla. Kärki on
annettu käsin.

    python3 scripts/harvinainen/kerays/tilanteet.py          (hakee MusicBrainzista)
    python3 scripts/harvinainen/kerays/tilanteet.py --ei-mb  (vain välimuisti)
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import teemat as T  # noqa: E402

ULOS = os.path.join(T.DATA, "kerays", "tilanteet.json")
K, FI = T.K, T.FI
T.LEVYJA = int(os.environ.get("TILANNE_LEVYJA", "24"))
T.HAUT.update({
    "koulu": ["release:koululaul*", "release:päiväkoti*", "release:laulukirja*" + FI, "release:kevätjuhla*"],
    "yhteis": ["release:yhteislaul*", "release:toivelaulu*" + FI],
    "hautaus": ["release:hautaja*", "release:muistolaul*", "release:surun*" + FI, 'release:"funeral songs"'],
    "nuotio": ["release:nuotio*", "release:leirilaul*", "release:retkilaul*"],
    "vappu": ["release:vappu*", "release:ylioppilaslaul*", "release:teekkarilaul*"],
    "lava": ["release:lavatanssi*", "release:tanssilava*", "release:juhannustanssi*", "release:lavatähdet*", "release:tanssit*" + FI + K],
    "tuutu": ["release:tuutulaul*", "release:unilaul*", "release:kehtolaul*", "release:lullab*" + K],
    "marssi": ["release:marssi*" + FI, "release:sotilasmarssi*", "release:sotilaslaul*", "release:varusmies*"],
    "aiti": ["release:äitienpäivä*", "release:äidille*"],
    "ajo": ["release:autoradio*" + FI, "release:rekka*" + FI + K, "release:matkalaul*", 'release:"road trip"' + K, 'release:"driving songs"'],
    "ero": ["release:sydänsuru*", 'release:"break up"' + K, 'release:"heartbreak"' + K],
})

perinne, laulut = T.PERINNE, T.kerays("laulut.json")
teema = T.kerays("teemat.json")
HITIT = T.HITIT["hitit-biisit"]
KAT = T.KATALOGI
for lista in [*laulut.values()]:
    for r in lista:
        k = T.avain(r["n"])
        T.NIMI.setdefault(k, r["n"])
        if r.get("a"):
            T.ALIAKSET.setdefault(k, r["a"])


def rivitk(lista, n=None):
    return [(r["n"], r.get("a", [])) for r in lista[:n]]


def hitit(ehto, n):
    return [(r["n"], r.get("a", [])) for r in sorted((r for r in HITIT if ehto(set(r.get("t", [])))), key=lambda r: -r["s"])[:n]]


def katalogi(ehto=lambda x: True):
    return [(T.siisti(x["title"]), []) for x in sorted(KAT, key=lambda x: x["tier"]) if ehto(x)]


def suomi(x):
    return T.avain(x["artist"]) in SUOMIART


SUOMIART = {T.avain(a) for a in T.VUODET["suomi"]}

# ---------------------------------------------------------------- kärjet (käsin)
KARKI = {}
KARKI["koulu"] = """Suvivirsi|Jo joutui armas aika
Maamme|Maamme-laulu
Ukko Nooa
Jaakko kulta|Jaakko-kulta
Hämä-hämä-häkki|Hämähäkki
Tuiki tuiki tähtönen
Satu meni saunaan
Enkeli taivaan|Enkeli taivaan lausui näin
Paljon onnea vaan|Happy Birthday
Pienet sammakot
Jänis istui maassa|Jänis istui maassa torkkuen
Piiri pieni pyörii
Leipuri Hiiva
Maa on niin kaunis
Joulupuu on rakennettu
Porsaita äidin oomme kaikki
On lapsilla nyt hauskaa
Karhu nukkuu
Sinisorsa
Tip-tap
Nuku nuku nurmilintu
Jos sul lysti on
Me käymme joulun viettohon
Arvon mekin ansaitsemme
Finlandia-hymni|Finlandia
Kevät toi muurarin
Ystävä sä lapsien
Karjalan kunnailla
Hiiri mittaa maailmaa
Pää olkapää peppu polvet varpaat|Pää, olkapää, peppu
Varpunen jouluaamuna
Mörri-möykky
Pikku Matin autoretki
Oravan pesä"""
KARKI["yhteis"] = """Paljon onnea vaan|Happy Birthday
Maamme|Maamme-laulu
Suvivirsi|Jo joutui armas aika
Ukko Nooa
Satumaa
Karjalan kunnailla
Säkkijärven polkka
Jaakko kulta
Paratiisi
Finlandia-hymni|Finlandia
Enkeli taivaan
Joulupuu on rakennettu
Kalliolle kukkulalle
Minun kultani kaunis on
Tuiki tuiki tähtönen
Hämä-hämä-häkki
Kulkurin valssi
Olen suomalainen
Hopeinen kuu
Sata salamaa
We Are the Champions
Jingle Bells|Kulkuset
Porsaita äidin oomme kaikki
Kaksi vanhaa puuta
Den glider in
Juokse sinä humma
Rentun ruusu
Tuu tuu tupakkarulla
Hey Jude
We Will Rock You"""
KARKI["hautaus"] = """Päivä vain ja hetki kerrallansa|Päivä vain
Oi Herra, jos mä matkamies maan|Matkamies|Matkamiehen virsi
Amazing Grace
Maa on niin kaunis
Sinua sinua rakastan
Ave Maria
Kun on pitkä matka
Tears in Heaven
My Way
Hallelujah
Sinuun turvaan Jumala
Taivas on sininen ja valkoinen
Tässä tuulessa
Candle in the Wind
Hiljaa soivat kitarat
Myrskyn jälkeen
Lapin äidin kehtolaulu
Finlandia-hymni|Finlandia
Kaksi vanhaa puuta
You Raise Me Up
Angels
Muistojen valssi
Lokki
Herraa hyvää kiittäkää
Oi muistatko vielä sen virren
Vain elämää
Mä elän
Ystävän laulu
Sateenkaaren tuolla puolen|Somewhere Over the Rainbow
Goodbye My Lover
Veteraanin iltahuuto
Narvan marssi
Knockin' on Heaven's Door
Who Wants to Live Forever
See You Again
Stairway to Heaven
Enkeli
Wind of Change"""
KARKI["haat"] = """Häävalssi
Häämarssi|Wedding March
Akselin ja Elinan häävalssi|Akseli ja Elina
Perfect
All of Me
Prinsessalle
A Thousand Years
Häissä
I Will Always Love You
Morsiusmarssi|Bridal Chorus|Here Comes the Bride
Canon|Kaanon D-duurissa|Canon in D
Marry You
Can't Help Falling in Love
Thinking Out Loud
Paratiisi
Dancing Queen
Minä rakastan sinua
Ave Maria
Kaksi vanhaa puuta
Tässä tuulessa
I Gotta Feeling
Love Me Tender
Endless Love
Maa on niin kaunis
Wonderful Tonight
My Heart Will Go On
Just the Way You Are
Sugar
Sinun omasi
Pieni sydän
All You Need Is Love
White Wedding
Happy
Shut Up and Dance
Mamma Mia
At Last
Yellow
Love on Top
Signed Sealed Delivered|Signed, Sealed, Delivered I'm Yours
Better Together
Uptown Funk"""
KARKI["nuotio"] = """Kalliolle kukkulalle
Kulkurin valssi
Säkkijärven polkka
Paratiisi
Rentun ruusu
Satumaa
Ukko Nooa
Wonderwall
Karjalan kunnailla
Kymmenen pientä neekeripoikaa
Jokamies
Let It Be
Country Roads|Take Me Home, Country Roads
Minun kultani kaunis on
Lapin kesä
Hopeinen kuu
Kaksi vanhaa tukkijätkää
Kumbaya
Vanha holvikirkko
Metsäkukkia
Blowin' in the Wind
Knockin' on Heaven's Door
Sata salamaa
Levoton tyttö
Nuotiolla
Juokse sinä humma
Kesäyö
Hotel California
Tuulee
Autiotalo
Imagine
Riders on the Storm"""
KARKI["kiekko"] = """Den glider in|Den glider in (Ja se on siinä)
Löikö mörkö sisään|Mörkö
Taivas varjele
We Will Rock You
We Are the Champions
Ihanaa, Leijonat, ihanaa
Sweet Caroline
Seven Nation Army
The Final Countdown
Sandstorm
Eye of the Tiger
Maamme
Antaa sen soida
Poika saunoo|Poika (saunoo)
Freed from Desire
Cha Cha Cha
Kalinka
Rock and Roll Part 2
Thunderstruck
Song 2
Chelsea Dagger
Jump
Kernkraft 400|Zombie Nation
Welcome to the Jungle
Kyllä lähtee
Olé Olé Olé
Hockey Night
Enter Sandman
Narvan marssi
Porilaisten marssi
Highway to Hell
You'll Never Walk Alone
Wavin' Flag
The Cup of Life"""
KARKI["vappu"] = """Ikuinen vappu
Vappumarssi
Porilaisten marssi
Kevään merkkejä
Gaudeamus igitur|Gaudeamus
Helan går
Sillanpään marssilaulu
Arvon mekin ansaitsemme
Maamme
Teekkarihymni
Vodkaa, komisario Palmu
Kevät toi muurarin
Kevät
Kännissä taas
Paratiisi
Letkis
Säkkijärven polkka
Juomaripoikien laulu
Ievan polkka
Kansainvälinen|Internationaali
Toukokuu
Cha Cha Cha
Olen suomalainen
Kevätauringon säteet
Hengaillaan
Bailando
Ukko Nooa
Sandstorm
I Gotta Feeling
Mökkitie"""
KARKI["lava"] = """Satumaa
Säkkijärven polkka
Kulkurin valssi
Metsäkukkia
Hopeinen kuu
Täysikuu
Lapin jenkka
Tango pelargonia
Sateenkaaren tuolla puolen
Juhannustanssit
Kesäillan valssi
Liljankukka
Lapin tango
Olen suomalainen
Kaksi vanhaa puuta
Tulipunaruusut
Puhelinlangat laulaa
Letkis|Letkajenkka
Juokse sinä humma
Siks' oon mä suruinen
Muistojen valssi
Myrskyn jälkeen
Sininen uni
Kesäkatu
Anna mulle tähtitaivas
Kotkan ruusu
Paratiisi
Sata salamaa
Tampereen valssi
Humppa-Veikko"""
KARKI["tuutu"] = """Tuu tuu tupakkarulla
Nuku nuku nurmilintu
Tuiki tuiki tähtönen|Twinkle Twinkle Little Star
Unihiekkaa|Unihiekka
Päivänsäde ja menninkäinen
Brahmsin kehtolaulu|Kehtolaulu|Wiegenlied
Sininen uni
Hämä-hämä-häkki
Lapin äidin kehtolaulu
Ajomies|Aa aa allin lasta
Sydämeeni joulun teen
Levolle lasken Luojani
Ilta on tullut Luojani
Unten maille
Pieni tytön tylleröinen
Pikku-Marjan eläinlaulu
Kehtolaulu kaikille
Suojelusenkeli
Sinisen unen maa
Lullaby
Hush Little Baby
Golden Slumbers
Mörri-möykky
Rock-a-bye Baby
Nalle Puh
Oravan pesä
Lennä, lennä leppäkerttu
Somewhere Over the Rainbow
Enter Sandman
Jo ilta on
Pieni nukkumatti
Nukkumatti
Sininen unimaa
Oi mutsi mutsi
Ilta on
Uinu"""
KARKI["marssi"] = """Porilaisten marssi
Jääkärimarssi|Jääkärien marssi
Sillanpään marssilaulu
Äänisen aallot
Narvan marssi
Vaasan marssi
Eldankajärven jää
Radetzky-marssi|Radetzky Marsch
Häämarssi
Silta
Karjalan jääkärit
Erika
Kalinka
Lippulaulu
Sotilaspoika
Laatokka
Suomalaisen ratsuväen marssi 30-vuotisessa sodassa|Hakkapeliittain marssi
Ateenalaisten laulu
Marssilaulu
Kaunis Veera
Eläköön sotilas
Elämää juoksuhaudoissa
Kirje sieltä jostakin
Lili Marleen
Imperial March|The Imperial March
Vanhojen toverien marssi|Alte Kameraden
Stars and Stripes Forever
Pohjolan miehet
Sotaveteraanin iltahuuto|Veteraanin iltahuuto
Armeijan leivissä
Kansainvälinen|Internationaali
Turkkilainen marssi|Turkish March|Rondo alla turca
Surumarssi|Funeral March
Vappumarssi
Triumfimarssi|Triumphal March
Colonel Bogey|Colonel Bogey March|Kwai-joen marssi
Akselin ja Elinan häävalssi
Washington Post|The Washington Post
Björneborgarnas marsch
Marseljeesi|La Marseillaise"""
KARKI["aiti"] = """Äidin sydän
Äidille
Mama|Mamma
Lapin äidin kehtolaulu
Äidin pikku pellavapää
Mamma Mia
Bohemian Rhapsody
Mother
Mama, I'm Coming Home
Äiti pojastaan pappia toivoi
Kotiäiti
Äidin valssi
Mamma
Mama Said
Sweet Child o' Mine
Maailman kaunein äiti
Äiti maan päällä
Rakas äiti
Mama Told Me
Mother's Little Helper
Stacy's Mom
Mamy Blue
Äidin kädet
Mutsi
Dear Mama
Slipping Through My Fingers
Tie äidin luo
Äiti
Because of You"""
KARKI["ajo"] = """Life Is a Highway
Highway to Hell
Born to Be Wild
On the Road Again
Teuvo, maanteiden kuningas
Avaimet mun kiesiin
Valtatie 66|Route 66
Drive
Fast Car
Radar Love
Highway Star
Road Trip
Kesärenkaat
Mökkitie
I'm on My Way
Rallikansa
Hulluuden highway
Kuumat renkaat
Born to Run
Drivers License
Take Me Home, Country Roads|Country Roads
Little Red Corvette
Moottoritie on kuuma
Matkalla pohjoiseen
Passenger|The Passenger
Holiday
500 Miles|I'm Gonna Be (500 Miles)
Driving Home for Christmas
Leaving on a Jet Plane
Junat eivät kulje
Roadhouse Blues
Cars
Wind of Change
Bohemian Rhapsody
Take It Easy"""
KARKI["ero"] = """Someone Like You
Nothing Compares 2 U
I Will Survive
Flowers
Since U Been Gone
Total Eclipse of the Heart
Don't Speak
Drivers License
We Are Never Ever Getting Back Together
Someone You Loved
Without You
Rolling in the Deep
It Must Have Been Love
Jos vielä oot vapaa
Irti
Somebody That I Used to Know
Cry Me a River
Always
Yesterday
Ex's & Oh's
Believe
Bye Bye Bye
Back to Black
Lähtisitkö
Syyspihlajan alla
Eron hetki on kaunis
Se ei kuulu mulle
I Want to Break Free
Wrecking Ball
The Winner Takes It All
Unbreak My Heart|Un-Break My Heart
Love Yourself
All by Myself"""
KARKI["kasari"] = """Billie Jean
Take On Me
The Final Countdown
Wake Me Up Before You Go-Go
Girls Just Want to Have Fun
Like a Virgin
Hengaillaan
Kun me diskossa suudeltiin
Thriller
Sweet Dreams
Flashdance... What a Feeling|What a Feeling
Footloose
Karma Chameleon
You're My Heart, You're My Soul
Cheri, Cheri Lady
I Wanna Dance with Somebody
Never Gonna Give You Up
Tarzan Boy
Self Control
Maniac
Celebration
Call Me
Holiday
Vicki
Levoton Tuhkimo
Sata salamaa
Big in Japan
Forever Young
99 Luftballons
Tainted Love
Flashdance
Material Girl
Gimme! Gimme! Gimme!
Africa
Beat It
Don't You Want Me
Relax
Physical
Jump"""
KARKI["ysari"] = """Freestyler
Macarena
Barbie Girl
What Is Love
Blue
Sandstorm
Rhythm Is a Dancer
Wannabe
Scatman
Mr. Vain
All That She Wants
The Rhythm of the Night
Cotton Eye Joe
Be My Lover
Coco Jamboo
Everybody|Everybody (Backstreet's Back)
...Baby One More Time|Baby One More Time
Mambo No. 5
We Like to Party
Saturday Night
No Limit
Boom, Boom, Boom, Boom!!|Boom Boom Boom Boom
Around the World
Children
The Sign
It's My Life
Believe
Lambada
Levoton tyttö
Vogue"""
KARKI["millen"] = """I Gotta Feeling
Poker Face
Toxic
Sandstorm
Umbrella
In da Club
Hips Don't Lie
Crazy in Love
Hey Ya!
Around the World
Can't Get You Out of My Head
SexyBack
Don't Stop the Music
Hung Up
Just Dance
Lady Marmalade
Dragostea din tei
Get the Party Started
The Ketchup Song
Who Let the Dogs Out
Gimme More
Yeah!
Promiscuous
Right Round
Boom Boom Pow
Evacuate the Dancefloor
Satisfaction
Freestyler
Cooler Than Me
Hot n Cold
Get Low
Waka Waka|Waka Waka (This Time for Africa)
TiK ToK
Low
Womanizer
Disturbia
Stereo Love
Mr. Brightside"""
KARKI["balladi"] = """Myrskyn jälkeen
Sinä ansaitset kultaa
Kuka keksi rakkauden
Rakkaus on lumivalkoinen
Jos sä tahdot niin
Sinua sinua rakastan
Lumi teki enkelin eteiseen
Minä rakastan sinua
Pieni sydän
Prinsessalle
Anna mulle tähtitaivas
Liekeissä
Tässä tuulessa
Ikuinen
Maailman toisella puolen
Kaksi vanhaa puuta
Vasten auringon siltaa
Syypää sun hymyyn
Hiljaa soivat kitarat
Puhu äänellä jonka kuulen
Mä annan sut pois
Tahdon sut
Ihmisten edessä
Niin kaunis on hiljaisuus
Valot pimeyksien reunoilla
Kahdestaan
Sinun vuorosi loistaa
Jos vielä oot vapaa
Rakastuin mä looseriin
Ei mittään
Nelisen
Rakas"""


def pohja(nimi):
    """(nimi, aliakset) tärkeysjärjestyksessä: nämä hyväksytään matalalla suosiolla."""
    l, p, t = laulut, perinne, teema
    if nimi == "koulu":
        return (rivitk(l["laulut-lasten"]) + rivitk(l["laulut-joulu"], 400) + rivitk(l["laulut-kansan"])
                + rivitk(l["laulut-isanmaa"]) + rivitk(t["teema-virsi"], 80))
    if nimi == "yhteis":
        return (rivitk(l["laulut-kansan"]) + rivitk(l["laulut-lasten"], 500) + rivitk(l["laulut-joulu"], 250) + rivitk(l["laulut-isanmaa"])
                + rivitk(p["perinne-iskelma"], 500) + rivitk(t["teema-karaokebiisi"], 1200) + katalogi(lambda x: x["tier"] == 1)
                + rivitk(t["teema-virsi"], 50))
    if nimi == "hautaus":
        return (rivitk(t["teema-virsi"]) + rivitk(t["teema-rakkauslaulu"], 500) + rivitk(p["perinne-iskelma"], 300) + rivitk(l["laulut-isanmaa"], 30))
    if nimi == "haat":
        return (rivitk(t["teema-haabiisi"]) + rivitk(t["teema-rakkauslaulu"], 1500) + rivitk(t["teema-bilebiisi"], 500)
                + rivitk(t["teema-valssi"], 100) + katalogi())
    if nimi == "nuotio":
        return (rivitk(l["laulut-kansan"]) + rivitk(p["perinne-iskelma"], 600) + katalogi(suomi) + rivitk(t["teema-karaokebiisi"], 800)
                + rivitk(l["laulut-lasten"], 100))
    if nimi == "kiekko":
        return rivitk(t["teema-bilebiisi"], 600) + rivitk(t["teema-eurodance-biisi"], 100) + katalogi()
    if nimi == "vappu":
        return (rivitk(t["teema-juomalaulu"], 120) + rivitk(t["teema-bilebiisi"], 500) + rivitk(t["teema-kesabiisi"], 100)
                + katalogi(lambda x: x["tier"] <= 2))
    if nimi == "lava":
        return (rivitk(p["perinne-tangot"]) + rivitk(t["teema-humppa"]) + rivitk(t["teema-valssi"]) + rivitk(p["perinne-iskelma"], 2500))
    if nimi == "tuutu":
        return rivitk(l["laulut-lasten"], 500)
    if nimi == "marssi":
        return [(T.NIMI[k], []) for k in T.sanalla(r"marssi\b|marssilaulu|\bmarsch\b|marcia\b|jääkär|sotilas|soldier")]
    if nimi == "aiti":
        return [(T.NIMI[k], []) for k in T.sanalla(r"\bäi[td]i|\bmam[ma]a?\b|\bmother(?!f)|\bmom(ma|my)?\b|\bmum(my)?\b|mutsi|\bmammy|\bmutter\b|\bmadre\b")]
    if nimi == "ajo":
        sanat = [(T.NIMI[k], []) for k in T.sanalla(r"\bdriv(e|in)|\broad\b|highway|moottoritie|valtatie|maantie|\bautolla\b|\bauto\b|\brekka|\bcar\b|\bride\b|\bmatka|\btravel|\bjourney|\bjuna|\btrain\b")]
        return sanat + katalogi()
    if nimi == "ero":
        sanat = [(T.NIMI[k], []) for k in T.sanalla(r"\beron\b|jäähyväi|hyvästi|goodbye|heartbreak|break ?up|sydänsur|särkyn")]
        return sanat + rivitk(t["teema-rakkauslaulu"], 1000) + katalogi()
    if nimi in ("kasari", "ysari", "millen"):
        v = {"kasari": 1980, "ysari": 1990, "millen": 2000}[nimi]
        # vanhemman laulun uusintaversio ei tee siitä vuosikymmenen biisiä
        return (hitit(lambda s: min((x for x in s if x.startswith("v-")), default="") == f"v-{v}", 1500) + katalogi(lambda x: v <= (x.get("year") or 0) < v + 10))
    if nimi == "balladi":
        kat = katalogi(suomi)
        return kat + rivitk(p["perinne-iskelma"], 1200) + rivitk(p["perinne-tangot"], 150)


KYSYMYKSET = [
    ("lava", "lavatanssibiisi", "Nimeä biisi, joka soi tanssilavalla"),
    ("haat", "haabiisi", "Nimeä biisi, joka voisi soida häissä"),
    ("hautaus", "hautajaislaulu", "Nimeä laulu, joka voisi soida hautajaisissa"),
    ("nuotio", "nuotiolaulu", "Nimeä laulu, jota voisi laulaa nuotiolla"),
    ("kiekko", "kiekkokatsomo", "Nimeä biisi, joka soi jääkiekkokatsomossa"),
    ("koulu", "koululaulu", "Nimeä laulu, jota lauletaan koulussa tai päiväkodissa"),
    ("yhteis", "yhteislaulu", "Nimeä yhteislaulu, jonka kaikki osaavat"),
    ("kasari", "kasaridisko", "Nimeä biisi, joka soi kasaridiskossa"),
    ("ysari", "ysaridisko", "Nimeä biisi, joka soi ysäridiskossa"),
    ("millen", "bile2000", "Nimeä 2000-luvun bilebiisi"),
    ("tuutu", "tuutulaulu", "Nimeä tuutulaulu tai unilaulu"),
    ("ero", "erobiisi", "Nimeä erobiisi"),
    ("ajo", "ajomatkabiisi", "Nimeä biisi ajamisesta tai matkalla olosta"),
    ("balladi", "suomiballadi", "Nimeä suomalainen balladi"),
    ("vappu", "vappubiisi", "Nimeä biisi, joka sopii vappuun"),
    ("marssi", "marssi", "Nimeä marssi tai sotilaslaulu"),
    ("aiti", "aitilaulu", "Nimeä laulu, joka kertoo äidistä"),
]


def lista(nimi):
    maarat = T.laske(nimi) if nimi in T.HAUT else {}
    # Kokoelmat, joiden sisältö ei kerro tilanteesta mitään varmaa, jäävät pohjalistaksi.
    rivit = T.rivit(KARKI[nimi], maarat)
    haku = {T.avain(a) for r in rivit for a in [r["n"], *r.get("a", [])]}
    lisa = []
    for n, a in pohja(nimi):
        k = T.avain(n)
        if not k or k in haku or len(n) > 80 or T.ROSKA.search(n):
            continue
        a = [x for x in dict.fromkeys([*a, *T.ALIAKSET.get(k, [])]) if T.avain(x) and T.avain(x) not in haku]
        haku.update([k, *map(T.avain, a)])
        lisa.append((n, a))
    for i, (n, a) in enumerate(lisa):
        rivit.append({"n": n, **({"a": a} if a else {}), "s": round(1 + 5 * (1 - i / len(lisa)) ** 3, 3)})
    rivit.sort(key=lambda r: -r["s"])
    return rivit


def main():
    listat, kysymykset = {}, []
    for t, tunnus, teksti in KYSYMYKSET:
        lid = "tilanne-" + tunnus
        listat[lid] = lista(t)
        kysymykset.append({"id": lid, "k": teksti, "l": lid, "p": "tapahtumat", "vajaa": True})
        d = {"aihe": "tilanteet",
             "lahteet": ["MusicBrainz (teemakokoelmalevyt)", "scripts/harvinainen/data/kerays (laulut, perinne, hitit, teemat)",
                         "scripts/harvinainen/data/biisivuodet.json", "katalogi.json"],
             "listat": listat, "kysymykset": kysymykset}
        json.dump(d, open(ULOS + ".tmp", "w"), ensure_ascii=False, separators=(",", ":"))
        os.replace(ULOS + ".tmp", ULOS)
        print("valmis", lid, len(listat[lid]), flush=True)


if __name__ == "__main__":
    main()
