"""Levyjahdin keruu s8-uudet: 40 uutta helppoa kysymystä.

    python3 scripts/harvinainen/kerays/s8-uudet.py          kirjoittaa data/kerays/s8-uudet.json
    python3 scripts/harvinainen/kerays/s8-uudet.py nayta saa 80   biisikysymyksen ehdokkaat

- sanakysymykset (SANAT): käsin koottu yleissanasto, taivutus sanat.rivit
- biisin nimessä oleva sanaryhmä (BIISIT): pelin nykyiset biisilistat + käsin annettu kärki
"""
import json, os, re, sys

TASSA = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [TASSA, os.path.dirname(TASSA)]
os.environ.setdefault("HARV_PELI", os.path.join(os.path.dirname(TASSA), "valimuisti", "peli"))
import r8_johdetut as J  # noqa: E402
from sanat import nrm, rivit as sanarivit  # noqa: E402

ULOS = os.path.join(os.path.dirname(TASSA), "data", "kerays", "s8-uudet.json")
BIISIT, SANAT = {}, []


def b(tunnus, teksti, malli, ei=None, karki="", pois=""):
    BIISIT[tunnus] = (teksti, malli, ei, karki, pois)


def q(tunnus, teksti, vastaukset):
    SANAT.append(("s8-sana-" + tunnus, teksti, vastaukset if tunnus in EI_JAETA else jaa(vastaukset)))


# Äänikysymysten synonyymiryhmät ovat saman äänen eri nimiä, muut jaetaan.
EI_JAETA = {"kauhu", "kouluaani", "aanisana", "elainaani"}


def verbit(ryhma):
    """kolina -> kolisee, kolista; vinkuna -> vinkuu"""
    w = [y.strip() for y in ryhma.split("|") if y.strip()]
    u = []
    for y in w:
        m = re.fullmatch(r"([a-zåäö]{2,}[^aeiouyäö])(in|un|yn)([aä])", y)
        if m and m[2] == "in":
            u += [m[1] + "isee", m[1] + "ist" + m[3], m[1] + "iseva" if m[3] == "a" else m[1] + "isevä"]
        elif m:
            u += [m[1] + m[2][0] * 2, m[1] + m[2][0] + m[3]]
    return "|".join(w + u)


def sukua(x, y):
    x, y = nrm(x), nrm(y)
    return x[:4] == y[:4] or (min(len(x), len(y)) >= 4 and (x in y or y in x))


def jaa(vastaukset, karki=25, vali=8):
    """Kärjen jälkeen ryhmän eri asiat ("lahti" ryhmässä "poukama") omiksi vastauksikseen, hieman
    ryhmänsä alapuolelle: pelaaja näkee sen vastauksen, jonka kirjoitti."""
    ulos = []
    for g, ryhma in enumerate(x for x in re.split(r"[;\n]", vastaukset) if x.strip()):
        osat = [y.strip() for y in ryhma.split("|") if y.strip()]
        ryhmat = [[osat[0]]]
        for y in osat[1:]:
            koti = next((r for r in ryhmat if any(sukua(y, z) for z in r)), None)
            if koti is None and g >= karki and len(nrm(y)) > 3:
                ryhmat.append([y])
            else:
                (koti or ryhmat[0]).append(y)
        ulos += [(g + vali * j, g, j, "|".join(r)) for j, r in enumerate(ryhmat)]
    return "; ".join(x[-1] for x in sorted(ulos))


# ---------------------------------------------------------------- biisit
b("saa", "Nimeä biisi, jonka nimessä on sääilmiö (esim. myrsky)",
  r"(\w*myrsky\w*|\bukko[ns]\w*|\w*salam\w*|\w*pakka[ns]\w*|\bsumu\w*|\bpilv\w*|\w*sateenkaar\w*|\baurinkoi\w*|tuisku|pyry|\bhelte[ei]|\bhelle\b|\brain(y|ing|in|s|bows?|drops?|fall|storm)?\b|\w*sade(tta|kesä|pisar\w*)?\b|\bsatee\w*|\w*satee(n|lla|ssa|seen|t)\b|\bsataa\b|\bstorm(y|s|vind)?\b|thunder|lightnin|\bclouds?\b|\bcloudy|\bfog|\bwinds?\b|\bwindy|\w*tuul(i|en|ee|et|ia|ta|essa|een|ella|eksi|ten|issa|inen|ii)\b|hurricane|\btornado|\bsunshine|\bsunny|\bsnow\w*|\blumi\w*|\w+lumi\b|\blunta|\blumen|\bweather|\bmyräkkä|\bräntä)",
  r"\bhelle (?!on)", karki="""
Sata salamaa; Purple Rain; Thunderstruck; November Rain; Lumi teki enkelin eteiseen; Rakkaus on lumivalkoinen; Singin' in the Rain|Singing in the rain; Wind of Change;
It's Raining Men; Thunder; Let It Snow! Let It Snow! Let It Snow!|Let it snow; Walking on Sunshine; Set Fire to the Rain; Ain't No Sunshine; Myrskyluodon Maija;
Myrskyn jälkeen; Candle in the Wind; Somewhere Over the Rainbow|Over the rainbow; Tornado; Have You Ever Seen the Rain?; Riders on the Storm; Rock You Like a Hurricane;
Blowin' in the Wind|Blowing in the wind; Suolaista Sadetta; Rain on Me; Kaduilla Tuulee; Tuulen värit; Raindrops Keep Fallin' on My Head; You Are My Sunshine; Snowman;
Sataa, sataa, ropisee|Sataa sataa ropisee|Sataa ropisee; Dust in the Wind; Suomen muotoisen pilven alla; Snow (Hey Oh)|Snow; Rain; Lumiukko; Kohta sataa; Pohjolan tuulet;
Sunny; Hurricane; Sateen tango; Sateenkaaren tuolla puolen; Get Off of My Cloud; Here Comes the Rain Again; Crying in the Rain; Lumilinna; Ukkonen; Tuuli; Huipulla tuulee;
""", pois="""
""")

b("ase", "Nimeä biisi, jonka nimessä on ase tai räjähde (esim. pommi)",
  r"(\bguns?\b|gunsho?t|shotgun|gunpowd|gunfire|gunsling|machinegun|\bbullets?\b|\bknife|\bknives|\bswords?\b|pistoo|\bpuukk?o|miek(ka|an|at|k)|\bpommi(n|t|a|tus|in|k\w*)?\b|\w*kivääri|\w*bombs?\b|\bbomber|\bbomb|\brifles?\b|trigger|\barrows?\b|\bnuol(i|et|en)\b|\btykki(n|en)?\b|\btykit|\bt\.?n\.?t\b|\bpistol|dynamite|dynamiit|\baxes?\b|\bkirve|\brevolver|\bblades?\b|\bluo(ti|din|dit|tisade)\b|haulik|\bweapon|\bgrenade|kranaat|\bmissile|\bpyssy|\brynk|\bkeihä|\bspears?\b|\bspear of|\base(en|et|ita|mies|miehet)?\b|\bkalash|\bammukse|\bcannon|\bdagger|\btikari)",
  r"\bbomb(a|o|ay)\b", karki="""
T.N.T.|TNT; Dynamite; Sex Bomb|Sexbomb; Pistoolisankari; Grenade; Machine Gun; Shotgun; 21 Guns; Janie's Got a Gun; Bullet with Butterfly Wings; Pommi;
Pommi (pampampam)|Pampampam; Puukko-Mackie|Puukko Mackie; Mack the Knife; Love Gun; Revolveri; Happiness Is a Warm Gun; Luotisade; Cherry Bomb; Big Gun;
Timebomb|Time Bomb; Bomber; Nuku pommiin; Bullet the Blue Sky; Puumiekka; Son of a Gun; The Man with the Golden Gun; Saatana, Olen Miekkasi; Tikaritaivas; 
In My Sword I Trust; Live By the Sword; Guns for Hire; Kids with Guns; Cuts Like a Knife; Bullet; Bullet in the Head; Miss Atomic Bomb; Spanish Bombs; The Guns of Brixton;
Pull the Trigger; Homemade Dynamite; Under the Gun; Cannonball; Gun; Young Guns (Go for It); Weapon of Choice; Don't Take Your Guns to Town; P niin kuin puukko;
""", pois="""
""")

b("ilmansuunta", "Nimeä biisi, jonka nimessä on ilmansuunta (esim. pohjoinen tai west)",
  r"\b(pohjoi\w*|pohjol\w*|etelä\w*|itä|itään|idän|idästä|itäi\w*|länsi\w*|länte\w*|länne\w*|kaakko\w*|koilli\w*|north(ern|side)?|south(ern|side|bound)?|east(ern|side|bound)?|west(ern|side|bound|coast)?|northeast|northwest|southeast|southwest)\b",
  None, karki="""
Go West; West End Girls; Villi Länsi; Pohjois-Karjala; Pohjoista Viljaa; Pohjola; Pohjolan Yö; Itä-Helsinki; Matkalla pohjoiseen; Westside Story|West Side Story;
Lännen nopein mies; Lännen lokari; Westside; Pohjoisen Taivaan Alla; Wild, Wild West|Wild Wild West; West Coast; Helvetistä itään; Pohjolan tuulet;
North to Alaska|Kohti Alaskaa; Kohti alaskaa - North to Alaska; Southern Man; Girl from the North Country; South of the Border; Etelän kutsu; Pohjoisen Poika;
Pohjoinen; Idän pikajuna; Matkalla Etelään; Pikajuna pohjoiseen; Veri vetää itään; Aurinko laskee länteen; Southern Nights; Eastside; Northern Lights;
Mä Lennän Pohjoiseen; True North; Etelän yössä; Songs from the North; Pohjolan Kesäyö; Once Upon a Time in the West; Mother North; Into the West;
It Never Rains in Southern California; West End Girl; South Side; Lännen tyttö;
""", pois="""
""")

b("paiva", "Nimeä biisi, jonka nimessä on sana päivä tai day",
  r"\b(\w*päiv(?!i\b|in\b)\w*|days?|\w+day|daylight|daydream\w*|daytime)\b",
  r"\bpäivi\b", karki="""
Yesterday; Friday; Sunday Bloody Sunday; Beautiful Day; Happy Birthday; Blue Monday; Päivänsäde ja menninkäinen; Friday I'm in Love; Holiday; A Hard Day's Night;
Päivä vain ja hetki kerrallansa|Päivä vain; Joka päivä ja joka ikinen yö; Perfect Day; Another Day in Paradise; Tilipäivä koittaa;
Last Friday Night (T.G.I.F.)|Last Friday Night; Mä Joka Päivä Töitä Teen; Someday; Everyday; Kaunis Päivä; Eight Days a Week; Selvä päivä; Saturday Night; Ruby Tuesday;
Manic Monday; Birthday; A Day in the Life; Syntymäpäivä!|Syntymäpäivä; Hyvää syntymäpäivää; New Year's Day; Daydream Believer|Daydream Beliver; Lovely Day;
Bad Day; Päiväni ilman sinua; Päiväkoti; Have a Nice Day; Those Were the Days; Banana Boat (Day-O)|Banana Boat Song|Day-O; Sunday Morning; Yesterday Once More;
Hyvää päivää; Onhan Päivä Vielä Huomennakin; Saturday; A New Day Has Come; Sä Kuulut Päivään Jokaiseen; Jokapäivä; Loput päivät; Doomsday; Daylight;
Poplaulajan Vapaapäivä;
""", pois="""
""")

b("mitta", "Nimeä biisi, jonka nimessä on vuosi, tunti, minuutti, year, hour tai minute",
  r"\b(minuut\w*|sekun\w*|tunti|tunnin|tuntia|tunnit|viik(ko|on|koa|ot)|vuo(si|den|tta|det|sia|sien|dessa|teen)|vuosi(ssa|sadan|sata|kymmen\w*|en)|\w*vuotias|years?|weeks?|hours?|minutes?|seconds)\b",
  None, karki="""
Happy New Year; Sata vuotta; 7 Years|Seven Years; A Thousand Years; 4 Minutes; Another Year; New Year's Day; 2 Minutes to Midnight; Minuuttivalssi;
7 Seconds|Seven Seconds; Golden Hour; Sadan vuoden päästä; In the Year 2525; 10,000 Hours; What's Another Year; Oo vielä sekunnin mun; 11 Minutes; Suden Tunti;
Kaikki Nämä Vuodet; Eight Days a Week; Kolmen minuutin muna; Sadan vuoden yksinäisyys; 10 Years; Vuosisadan Rakkaustarina; Miljoona vuotta (Meripihkahuone)|Miljoona vuotta; Golden Years;
After Hours; Year 3000; Five Years; In the Midnight Hour; Minuutti; Vuosien päästä; 100 Years; Still Crazy After All These Years; One Minute; 5 Minutes; 
Million Years Ago; Wasted Years; Wait a Minute; Vuosi vaihtuu; Vuosi nolla; Two Weeks; Mustat Vuodet; Year of the Cat; Sekunnit; Tunti; 24 Hours; The Living Years;
Next Year; 
""", pois="""
""")

b("ei", "Nimeä biisi, jonka nimessä on ei, en, no tai never",
  r"\b(ei|en|et|no|never|not|nobody|nothing|nothin|none)\b",
  r"\b(la|le|les|de|del|du|un|mon|je|tu|est|av|que|yo|por|si|te|rose|regalia|enfant|og|och|jag|du|mig|där|amour|mi|es|sa)\b", karki="""
No Woman, No Cry; Nothing Else Matters; (I Can't Get No) Satisfaction|Satisfaction|I can't get no satisfaction; Never Gonna Give You Up; Me Ei Olla Enää Me; En kommentoi;
Ei tippa tapa; Nothing Compares 2 U|Nothing compares to you; Mitä Silmät Ei Nää; No Time to Die; Ei suomalaiset tanssi|Ei suomalaiset tanssii; Kiitos ei ole kirosana;
En haluu kuolla tänä yönä; You'll Never Walk Alone; Ain't No Sunshine; Miks ei; Ei riidellä enää; Ei; Ei oo, ei tuu; No Limit; Aitous ei oo myynnissä;
Ei Itketä Lauantaina; Tytöt ei soita kitaraa; Ei yksinäinen unta saa; Money for Nothing; Mun koti ei oo täällä; Ei Kenenkään Maa; Mua Ei Voi Pelastaa;
Ei Elämästä Selviä Hengissä; We Are Never Ever Getting Back Together; Mä en osaa tanssii; Mies, Jolle Ei Koskaan Tapahdu Mitään; No One; Sä Et Ole Hullu; Miehet ei itke;
You Are Not Alone; Ain't No Mountain High Enough; No; Ei Mitään Hätää; No Diggity; No Scrubs; Meit ei oo; Taivas ei oo rajana; Mä en pelkää; Never Say Never; Not Like Us;
Ei se mennyt niin; Never Ending Story|Neverending Story; Ei enempää; Nobody;
""", pois="""
""")

b("tunne", "Nimeä biisi, jonka nimessä on jokin muu tunne kuin rakkaus (esim. ikävä)",
  r"(\bikäv|\bkaipau|\bkaipuu|\bkaiho|\bviha(n|a|ssa|aja|lla)?\b|\bvihaa|\bsuru|\bpelko|\bpelon|\bpelko[jt]|\bilo(n|a|ssa|sta|inen|isia)?\b|mustasuk|\bhäpe|\btunteet|\btunteen|\btunteisiin|\btunteita|\btunne(tta|lmaa)?\b|\bfeel(in|ing|ings|s)?\b|\bhat(e|red)\b|\bfear|\bsad(ness)?\b|\bjoy(ful)?\b|\bjealous|\bangry|\banger|\bsorrow|\bhapp(y|ier|iness|iest)\b|\bonnelli|\bonni\b|\bonnen\b|\bonnea|\bshame|\blonely|\blonel|yksinäi|\bscared|\bhurts?\b|\bpassion|melanchol|\braivo|\bpelkä|\bpelkoa|\bmasennu|\bdesire\b|\bnostalgi)",
  None, karki="""
Happy; Don't Worry, Be Happy; Onnellinen; I Gotta Feeling; Kaunis Rietas Onnellinen; Ikävä; I Got You (I Feel Good)|I Feel Good; Can You Feel the Love Tonight;
Can't Stop the Feeling!; Summertime Sadness; Paljon Onnea Vaan|Paljon onnea; Happy Birthday; Fear of the Dark; Surun pyyhit silmistäni; Happy New Year; Sad but True; Hurt;
Ei yksinäinen unta saa; Kellä Kulta Sillä Onni; Man! I Feel Like a Woman!; Mr. Lonely; Lonely; Happy Together; Vihaa mua; Joy to the World; Tunteisiin;
Angry Birds Theme|Angry Birds; Surulapsi; Suruton Nuoruusaika; Feeling Good; Don't Look Back in Anger; Happier; Ikävä lokakuu; Maailman onnellisin maa; I Feel Love;
Kuka pelkää Paulaa; Pelkään; Älä droppaa mun tunnelmaa; Mustasukkaisuutta; Onnelliset; Flashdance... What a Feeling|What a feeling; Kaipaus; Jealous; Onnen päivä; Feel;
Surullinen Klovni; Ikävä, kyllä; Happy Nation; Häpeä; Mä en pelkää; Can't Feel My Face; Lonely Day; Kaipuu; Hooked on a Feeling; Jealous Guy; Suru; Viha; 
Onni; Sad!;
""", pois="""
""")

b("ranta", "Nimeä biisi, jonka nimessä on ranta, saari, beach tai island",
  r"(\brannal|\brannan\b|\brannaton|\brannat|\brannoil|\b(?!lappeen|pa)\w*ranta(a|an|na|hiekkaa)?\b|\branta[rhlkt]|\bsaar(i|en|ella|elle|et|ille|elta|ista|isto\w*)\b|saar(i|en)\b|\bbeach|\bislands?\b|\bshores?\b|\bshoreline|\bcoast)",
  r"meriranta|mertaranta|rannanjärvi|tsaari|ahtisaari|parantaa|paranta\b|roller|jet coast", karki="""
Katson Autiota Hiekkarantaa|Katson autiota hiekkarantaa; Autiosaari; Vihreän joen rannalla; Island in the Sun; Rannalla; Saarenmaan Valssi;
Taakse taivaan rannan - Le ragazze al mare|Taakse taivaan rannan; muuttolinnut, rantahiekkaa,|Muuttolinnut rantahiekkaa; Aarresaari; Sex on the Beach;
Islands in the Stream; West Coast; Kaksin Rannalla Yksinäiset; Talo Meren Rannalla; Aurinkorantaa; Autolla Kanarian saarille; Päijänteen rannalla; Tuuleksi Taivaanrantaan;
Rantaregee; Korkeasaari; Rock Island Line; Pure Shores; Rantahärkä; Autioilla rannoilla; Saari; Näytän Sulle Rannan; On the Beach; Rockaway Beach; Ranta;
Snow on the Beach; Yö meren rannalla; Stranger on the Shore; Beach Baby; Rantakoivun alla; Vastaranta; Solvikin rannalla - Afton på Solvik|Solvikin rannalla;
Malibu Beach Nightmare; Taivasranta; Kultainen Ranta; Coney Island Baby; Meren rannalla; Saariston Sirkka; Island Girl; Kaunissaari; Rannalle; Rannaton;
Rakkauden Ranta; Ryysyranta; Island of My Heart; Christmas Island;
""", pois="""
""")

b("metsa", "Nimeä biisi, jonka nimessä on metsä, vuori, mäki, hill tai mountain",
  r"(\b(?!metsäst)metsä|metsä\b|\w*vuor(i|en|ella|elle|ten|ien|illa|elta|et)\b|\bvuoristo|\bmä(ki|en|elle|ellä|eltä|et|keä)\b|\w*mäe(n|llä|lle)\b|\bhills?\b|\bhillside|\bmountains?\b|\bforests?\b|\bwoods?\b|tuntur|\bjungle|viidak)",
  r"\bvuoren peikko$^", karki="""
Hollywood Hills; Welcome to the Jungle; Run to the Hills; Running Up That Hill; Metsämökin tonttu; Kas metsämökin ikkuna; Ain't No Mountain High Enough; Metsäkukkia;
Metsämies; Castle on the Hill; Tyttö metsässä; Norwegian Wood (This Bird Has Flown)|Norwegian Wood; Over the Hills and Far Away; Rocky Mountain High;
River Deep – Mountain High|River Deep Mountain High; Älä mene metsään; Metsä; Tulivuori; The Hills; Asfalttiviidakko; Jungle Drum; Blueberry Hill; Tuuli Tunturiin Käy;
Knock on Wood; Jungle Boogie; The Fool on the Hill|Fool on the Hill; Beverly Hills; Hall of the Mountain King|In the hall of the mountain king; A Forest;
Mountain Sound; Concrete Jungle; Vuoristorataa; Out of the Woods; Metsän viha; Hills; Violet Hill; Kalliovuorten kuu;
She'll Be Coming 'Round the Mountain; Solsbury Hill; Lasinen vuori; Tunturibiisi; Univiidakko; Magic Forest; Vuorien taa; Jungle; Misty Mountain Hop;
Black Mountain Side; Metsän Tyttö; Vuori; 
""", pois="""
""")

b("valo", "Nimeä biisi, jonka nimessä on valo, varjo, pimeä, light, shadow tai dark",
  r"(\bvalo(?!kuv)\w*|\w*valo(n|t|ssa|a|on|jen)?\b|\bpime|\w*lights?\b|\blighthouse|\blightning\b$^|\bdark|\w*shadow|\bvarjo)",
  r"\bvalokuv|delight|skinboy", karki="""
Blinding Lights; In the Shadows; Light My Fire; Dancing in the Dark; Moonlight Shadow; Fear of the Dark; Valot sammuu; Valonkantaja; Ray of Light; Moskovan Valot;
Dark Horse; Pimeä Tie, Mukavaa Matkaa|Pimeä tie; Lights; Shanghain Valot; Perävalot; Dark Side; Pimee; All of the Lights; Green Light; Relight My Fire; Daylight;
Valoa ikkunassa; Kuka pelkää pimeet; Pimeyden Tango; Valot; Darkside; Valo; Valoa; Red Light; Can't Fight the Moonlight; Shadow of the Day; Little Dark Age; Starlight;
Love in the Dark; Christmas Lights; Pimeä onni; Moonlight; Lights Up; Sateenkaari pimeessä; Love Shine a Light; Shot in the Dark; Spotlight;
Turn Your Lights Down Low; City Lights; One More Light; Voimaa ja valoa; Valoon päin; Dark Necessities; Valonsäteet;
Poika varjoiselta kujalta (Guaglione)|Poika varjoiselta kujalta; Pimeä; Pimeää; Varjo; Dark Lady; Tumma nainen - Dark Lady;
""", pois="""
""")

b("lento", "Nimeä biisi, jonka nimessä on lentää, siivet, fly tai wings",
  r"(\blen(tä|to|ti|nä|ne[tn]|nossa|nolla|si|sä)|siip|siive|\bfly|\bflies\b|\bflew\b|\w*fly\b|\bwings?\b|\bflight|\bwinged)",
  None, karki="""
I Believe I Can Fly; Fly Me to the Moon; Lentävä Kalakukko; Lentäjän poika; Kotkan poikii ilman siipii; Fly Away; Butterfly; Siipirikko; Lennetään; Hei Me Lennetään|Me lennetään;
Siivet; Learning to Fly; Wind Beneath My Wings; Lentokone; Pretty Fly (For A White Guy)|Pretty Fly; Eivät enkelitkään ilman siipiä lennä; Enkelit lentää sun uniin;
Viistäköön Siipeni Maata; Little Wing; Lentoon; Learn to Fly; Lensin matalalla; Fly on the Wings of Love; Setelit lentää; Come Fly with Me; Wings; Yön tummat siivet;
Lennän sun luo; Terassilta lentoon; Lento; Anna mennä lennä; Wings of a Butterfly; Mua siipeis suojaan kätke; Bullet with Butterfly Wings; Spread Your Wings; Flying;
Lentohiekkaa; Sä Olit Lentohiekkaa; Fly Like an Eagle; Amorin siivet; Hot Wings; Firefly; Flying Without Wings; Fly; Kaksi lensi yli käenpesän; Joka pojalla on siivet;
Fly by Night; Lentäjän valssi; Broken Wings; Perhosen Lento; Let Me Fly; Wings of Tomorrow; Superfly;
""", pois="""
""")

b("juosta", "Nimeä biisi, jonka nimessä on juosta, kävellä, run tai walk",
  r"(\bjuok|\bjuos|\bkävel|\brun\b|\brunn|\bruns\b|\brunaway|\bwalk)",
  None, karki="""
Run to the Hills; Juokse Sinä Humma|Juokse humma|Juokse sinä humma tuulen lailla; Walking on Sunshine; These Boots Are Made for Walkin'|These boots are made for walking; I Walk the Line|Walk the Line; Walk This Way;
You'll Never Walk Alone; Born to Run; Walk Like an Egyptian; Running Up That Hill; Juostaan; Runaway; Walking on the Moon; Run the World (Girls)|Run the world;
Walking in the Air; Walk of Life; Walk on the Wild Side; Runaway Train; Kävellään; Walking in Memphis; Runaway Baby; Walk; Run This Town; Run Boy Run; Time Is Running Out;
Run Rudolph Run; Fox on the Run; Run; Run for Your Life; Band on the Run; Juokse villi lapsi; Hän Kävelee; Minä Kävelen; Kuollut kävelee; Juokse; Run to You;
Long Train Runnin'; Run Run Run; Love Runs Out; Walk on Water; Running; I Walk Alone; Elämä juoksuhaudoissa; Runaways; Walking in My Shoes; Walk Away; Jesus Walks;
Walking on a Dream; Runnin' with the Devil; Star Walkin'; Run Baby Run; Walking Away; Olkaa Yksin Ja Juoskaa Karkuun; Run Away with Me;
""", pois="""
""")

b("want", "Nimeä biisi, jonka nimessä on haluan, tahdon, want tai need",
  r"(\bwant(s|ed)?\b|\bwanna|\bneed(s|ed|in|ing)?\b|\bhalu[at]|\bhaluu|\bhaluis|\bhalus|\btahdo|\btahto|\btarvi|\btarvet)",
  r"\btahto$^", karki="""
All I Want for Christmas Is You; All You Need Is Love; I Want to Break Free; Girls Just Want to Have Fun; I Wanna Dance with Somebody; Wannabe; I Want It That Way;
I Want to Hold Your Hand; I Want It All; Tahdon; Mä haluun viihdyttää; Who Wants to Live Forever; Tahdotko mut tosiaan; All That She Wants; I Want to Know What Love Is;
En haluu kuolla tänä yönä; Mä Tahdon Sun Elämään; Haluun takas mun perhoset; Haluun olla yksin; I Don't Want to Miss a Thing; Everybody Wants to Rule the World;
You're the One That I Want; Wanted Dead or Alive; Do I Wanna Know?; Tahdon Rakastella Sinua; I Wanna Be Your Slave; Tahdon Olla Sulle Hellä; Do You Really Want to Hurt Me;
I Wanna Rock; You Need to Calm Down; Teen Mitä Haluun; Tytöt tahtoo pitää hauskaa; I Want You Back; Tahdon Sinut; You Can't Always Get What You Want;
I Wanna Be Your Lover; All I Ever Wanted; Tarviin vielä yhden yön aikaa; What a Girl Wants; Wanna Be Startin' Somethin'; I Wanna Be Your Dog; Everything I Wanted;
Haluamanilainen; En Haluu Kuolla Helsinkiin; Mä haluun olla hippi; Kaikki Tahtoo; Money (That's What I Want); En Tahdo Sinua Enää; People Need Love; I Need a Dollar;
I Need Your Love;
""", pois="""
""")

b("tule", "Nimeä biisi, jonka nimessä on tule, tulla, come tai coming",
  r"(\btul(e|en|et|ee|la|kaa|emme|isit|isi|ossa|eva[nt]?|lut|leet|lessa|tiin|in|it|evat|eeko)\b|\bcom(e|es|in|ing)\b)",
  None, karki="""
Come Together; Here Comes the Sun; Come as You Are; Tulkaa Tytöt Takaisin; Tässä tulee Rölli; Taitaa tulla kesä; Come On Eileen; Tule tyttö uimaan;
It's All Coming Back to Me Now; Jos voit, tule luo; O Come, All Ye Faithful; Santa Claus Is Coming To Town|Santa Claus Is Comin' to Town; Tule Luo; 
Here Comes Santa Claus; Ei hassumpaa (Tässä tulee Risto Räppääjä)|Tässä tulee Risto Räppääjä; Kesä tulee; Come Fly with Me; Mama, I'm Coming Home;
Come & Get It|Come and Get It; Come with Me Now; Sinut tulen aina muistamaan; Milloin jätkät tulee; Tule tyttö kyytiin; Coming Home; I'm Coming Out; Tule meille jouluksi;
Tule joulu kultainen; Tule!|Tule; Tule sellaisena kuin olet; A New Day Has Come; Mikä laulaen tulee, se viheltäen menee; Tulkoon joulu; Hiljaa hyvä tulee;
Come Away with Me; Tyttö Tuli; Älä Tule Hyvä Tyttö; Älä tule myöhään; Tänään en voi luokses tulla (Partisaanivalssi)|Partisaanivalssi; Come Undone;
Here Comes the Rain Again; When I Come Around; Here You Come Again; They Only Come Out at Night; When Johnny Comes Marching Home; Jeesus Tulee; Tulkaa kotiin;
Tulin Voittamaan; Kingdom Come; Kevät tulee; Come On Over; A Change Is Gonna Come; Soon May the Wellerman Come|Wellerman;
""", pois="""
""")

b("kaikki", "Nimeä biisi, jonka nimessä on kaikki, all tai every",
  r"\b(kaik(?!u)\w*|all|every\w*)\b",
  None, karki="""
All You Need Is Love; All I Want for Christmas Is You; The Winner Takes It All; Every Breath You Take; All of Me; Everybody (Backstreet's Back)|Everybody;
All the Small Things; Tässä on kaikki; (Everything I Do) I Do It for You|Everything I Do; All That She Wants; You Shook Me All Night Long; I Want It All;
Kaiken Takana On Nainen; Every Rose Has Its Thorn; Everybody Wants to Rule the World; All About That Bass; All Star; All by Myself; All Along the Watchtower; Kaikki Hyvin;
Rock and Roll All Nite; Kaiken varalta; Everybody Hurts; Kaikkihan Me Ollaan Prinsessoi; Kaikki Häipyy, On Vain Nyt; All My Loving; All of the Lights; Kaikki viel edessä;
All I Ever Wanted; All Shook Up; All the Things She Said; Kaikki Tahtoo; All Night Long; Rockin' All Over the World; Alku Kaiken Kauniin; 
Sinä päivänä kun kaikki rakastaa mua; Lay All Your Love on Me; Love Is All Around; Every Little Thing She Does Is Magic; Kaikki Nuoret Tyypit; Everything I Wanted;
Kaikki Peliin; Kaikki; Gimme All Your Lovin'; Everyday; Saving All My Love for You; Minä Suojelen Sinua Kaikelta; It's All Coming Back to Me Now; Kaikki tytöt;
Against All Odds; Everything; Give Me Everything;
""", pois="""
""")

b("my", "Nimeä biisi, jonka nimessä on mun, minun tai my",
  r"\b(mun|minun|my|munkaa)\b",
  None, karki="""
Avaimet mun kiesiin; My Heart Will Go On; It's My Life; Jos Mun Pokka Pettää; My Way; Always On My Mind; Light My Fire; In My Life; Losing My Religion;
Luupilla Mun Korvissa; Mun sydän; All My Loving; Story of My Life; Mun sydämeni tänne jää; Haluun takas mun perhoset; While My Guitar Gently Weeps; Take My Breath Away;
Mun koti ei oo täällä; My Immortal; Piilotan mun kyyneleet; You're My Heart, You're My Soul; Can't Get You Out of My Head; Oo Siellä Jossain Mun; Sinä olet minun;
Mun elämä; Love of My Life; Älä droppaa mun tunnelmaa; My Generation; Vasten mun kasvojani; Say My Name; Ole sinä minun|Oo sä minun; Sleeping in My Car; My Universe;
Spending My Time; Haaveissa Vainko Oot Mun; My Sweet Lord; Shape of My Heart; (I've Had) The Time of My Life|Time of My Life; My Love; My Name Is; You Rock My World;
Can't Feel My Face; With a Little Help from My Friends; Dancing on My Own; Tuu Mun Vaimoksen; Oo vielä sekunnin mun; Mun; Mieleni minun tekevi; Minun Suomeni; 
You Are My Sunshine; My Number One; Anybody Seen My Baby?; Lähe mun kaa; My Girl; Be My Baby;
""", pois="""
""")

b("han", "Nimeä biisi, jonka nimessä on hän, she, he, her tai him",
  r"\b(hän|hänen|häntä|häne\w*|she|he|her|him|his)\b",
  None, karki="""
She Loves You; All That She Wants; Isn't She Lovely; Hän; She Wolf; All the Things She Said; She's the One; Let Her Go; She Bangs; She Will Be Loved; Minä Ja Hän;
Killing Me Softly with His Song|Killing me softly; She's a Lady; Hän on lady (She's a Lady)|Hän on lady; Kuka hän on; And I Love Her; She; He's a Pirate;
Hän On Täällä Tänään; Kertokaa hänelle miksi; She Works Hard for the Money; He Ain't Heavy, He's My Brother; She's Like the Wind; Hallelujah I Love Her So; Hän Kävelee;
I Saw Her Standing There; He's Got the Whole World in His Hands; She's Not There; She's Leaving Home; Eilen Hän Kertoi;
Tyttö sekä hän; Hän tahtoi voittaa; Hän On Se; He Lives in You; She's Out of My Life; She Drives Me Crazy; She's So High; Sinä & Hän|Sinä ja hän; Tell Him;
She's a Rainbow; She Believes in Me; Tell Laura I Love Her; The Shoop Shoop Song (It's in His Kiss)|Shoop Shoop Song; She Got Me; She's Madonna; She Looks So Perfect;
She's Gone; Jesus He Knows Me; Hän Uskoi Tuuleen; Get Him Back!; He Could Be the One; She's Always a Woman; Before He Cheats; She's Electric; Her Majesty; Him; Her; He;
""", pois="""
""")

b("taru", "Nimeä biisi, jonka nimessä on satuhahmo, hirviö tai supersankari",
  r"(\bnoi(ta|dan|dat|ta-\w*)\b|peikko|peikon|peikot|\bkeiju|\bvampyy|\bvampir|\bvampyr|\bzombi|\bmonster|\bhirviö|\bhaamu|\baave|\bghosts?\b|\bwitch(es|y)?\b|\bdragon|lohikäär|\bprinses|\bprinssi|\bprinsil|\bprince(ss|s|sses)?\b|menninkä|\btonttu|\btontu|\bmermaid|merenneit|\bfairy\b|\bfairies|\bhobi|\bjättiläi|\bgiants?\b|\bsupermies|\bsuperman|\bbatman|\bspider-?man|\bspider-man|\bwerewol|\bihmissu|\bunicorn|yksisarv|\bmör[kö]|\btroll(s|it)?\b|\bwizard|\bvelho|\bcinderella|\btuhkimo|\blumikki|\bpunahilk|\bdracula|\bfrankenst|\btarzan|\bking kong|\bgodzilla|\bmuumi|\bpeter pan|\brölli|\bpeppi|\bsupersankar|\bhero(es)?$^|\bsuperhero|\bpikachu|\bgenie\b|\bkummitu|\bphantom|\bmummo ankka|\bäiti hirviö)",
  None, karki="""
Päivänsäde ja menninkäinen; Zombie; Prinsessa; Levoton Tuhkimo; Prinsessoja & Astronautteja|Prinsessoja ja astronautteja; Yksinäisen Keijun Tarina; Tässä tulee Rölli;
Superman; Metsämökin tonttu; The Phantom of the Opera|Oopperan kummitus; Kaunotar ja Hirviö;
Genie in a Bottle; Monster; Kaikkihan Me Ollaan Prinsessoi; Would You Love a Monsterman?; Rikkinäinen prinsessa; Peppi Pitkätossu|Tässä tulee Peppi Pitkätossu;
Hammaspeikko; Jättiläinen; Supersankari; The Monster; Mörköooppera; Mörkö; Tarzan Boy; Tonttu; Vampire; Vampyyri; Peter Pan; Minä olen Peter Pan; Tonttujen jouluyö;
Aaveratsastajat; Lohikäärme Puff|Puff the magic dragon; Ghostbusters; Peikkoäidin kehtolaulu; Noita; Lapin noita; Tuhkimo; Ghost; Spider-Man|Spiderman; Batman; Dracula;
Frankenstein; Prinssi; King Kong Song; Monsters; Pinball Wizard; Godzilla; Hirviö; Supermies; Monster Mash; Lohikäärme; Monsteri;
(Ghost) Riders in the Sky: A Cowboy Legend|Ghost riders in the sky; Tonttu torvinen; Vampire Heart; Levoton Prinssi; Cinderella; Löikö Mörkö sisään?; Princess of China;
Maitolavan prinsessa; Prinsessalle; Kummitus; Werewolves of London; Peikonlehti; Prince Ali;
""", pois="""
""")

b("soitin", "Nimeä biisi, jonka nimessä on soitin (esim. kitara)",
  r"(kitara|\bguitar|\bdrum|\brummu(t|n|issa|ista|i)\b|\brumpu|\brumpal|\bpiano|\bviulu|\bviolin|\bfiddle|haitari|hanuri|harmonik|harmonica|\btambour|trumpet|\btorv|\bhuilu|\bflute|\bbells?\b|\bkellot\b|\bkulkus|\bkulkune|\bkantele|\bbanjo|\bukulele|\bhorn\b|saxo|saksofo|\bsax\b|\bbass\b|\bbasso|\burut|\burku|\borgan\b|\bharp\b|\bharppu|\bcello|\bmandol|\bbongo|\bkazoo|\bpilli(t|n|piipari\w*)?\b|\bbagpipe|\bmaracas|rumput|jingle bell|balalai|klarinet|\btuohitor|\baccord|\bsynteti|\bsyntik|\bmarakas|\btriangeli|\bxylo|\bpasuun|\bpan-?huilu|\bpanpipe)",
  None, karki="""
Kitara, taivas ja tähdet; Piano Man; Tytöt ei soita kitaraa; Hells Bells; While My Guitar Gently Weeps; Jingle Bells; Kulkuset; Jingle Bell Rock;
Pieni Rumpali (The Little Drummer Boy)|Pieni rumpali; Minä soitan harmonikkaa; Mandoliinimies; TV:n kokoinen haitari|Teeveen kokoinen haitari; Mr. Tambourine Man|Tambourine Man; Hanuri;
Rumpalipoika; The Little Drummer Boy; For Whom the Bell Tolls; Kellot Lyö; Pilli On Pajusta Tehty; Viulunkieli; Tartu Tiukasti Hanuriin; Silver Bells; Kellot;
All About That Bass; Tämän kylän pillipiipari|Pillipiipari; Jungle Drum; Surujen Kitara; Kaksi Kitaraa; Super Bass; Älä vie mun kitaraa; 
Hassu Huilumies (Fool On the Hill)|Hassu huilumies; Pianomies; Joulun kellot; Hiljaa, Hiljaa, Joulun Kellot Kajahtaa|Joulun kellot kajahtaa; Johnny Guitar; Mies ja kitara;
Annan Kitaran Laulaa Vaan; Mr. Saxobeat|Saxobeat; Haitari; Trumpets; Kellot Moskovan; Hullu hanuri; Vieläkö Soitan Banjoa?; Sähkökitara; Tubular Bells; Hanuristi;
Kelle kellot soivat; My Guitar Wants to Kill Your Mama; Kitara ja viinii; Hiljainen kitara; The Saxophone Song; Drummer Boy; Rumpali; Piano; Kantele;
Ruhtinaan viulu; Carol of the Bells; Green Tambourine;
""", pois="""
""")

b("tanssilaji", "Nimeä biisi, jonka nimessä on jokin tanssilaji (esim. tango)",
  r"(\btango|valssi|\bwaltz|\bvals\b|\bsamba|\bboogie|\btwist(?!ed)|\bsalsa|\bpolk(ka|an|at|kaa|alla)\b|\w+polkka|\bpolka\b(?! ?dot)|humpp|jenkk?a|\bjenkat|\bletki|\bletka|\brumba|\bcha[ -]cha|\bmambo|\bdis[ck]o(?!nn|v)|\bjive|\bfoxtrot|\bballet|\bbalet|\bbreakdance|\bmacarena|\blambada|\bflamenco|\bswing\b|\bbugg\b|\btwerk|\bmashed potato|\bcharleston|\bcan-can|\bcancan|\blimbo|\bbossa|\bfandango|\bshuffle|\bminuet|\bmenue|\bbolero|\bpogo|\bfoksi|ripaska|\bcongas?\b|\bsirtaki|\bhula\b|\bkatrilli|\bmasurk|\bmazurka|\bloco-?motion|\btime warp|\bmoonwalk|\bharlem shake|\btap ?dance|\bstep dance|\bbeguine|\bbachata|\bmerengue|\bbunny hop|\bhokey)",
  None, karki="""
Cha Cha Cha; Twist and Shout; Satumaa-tango|Satumaa tango; Säkkijärven Polkka; Ievan Polkka; Macarena; Lambada;
Mambo No. 5 (A Little Bit Of...)|Mambo No. 5|Mambo number five|Mambo nro 5; Letkis; Akselin ja elinan Häävalssi|Akselin ja Elinan häävalssi; Kun me diskossa suudeltiin;
Miksei Täällä Humppa Soi?; Kulkurin valssi; Yes Sir, I Can Boogie; Mikä boogie; Let's Twist Again; Häävalssi; Kohtalon Tango; Saarenmaan Valssi; Hula Hula;
Humppaa Tai Kuole!; Mustan kissan tango (Volevo un gatto nero)|Mustan kissan tango; Letkujenkka|Letkajenkka; Pimeyden Tango; Harlem Shake; Sultans of Swing; Disko;
Disco Inferno; Tango pelargonia; Jätkän humppa; The Loco-Motion|Locomotion; Juhannusvalssi; Twist; Severi Suhosen jenkka; Sateen tango; Tango; Minuuttivalssi;
Kesäyön Valssi; Hirsipuuhumppa; Mambo Italiano; Humppaa Suomesta; Boogie Wonderland; Boogie Woogie Bugle Boy; Limbo; Humppakeksi; Tango d'amore; Bossa Nova Baby;
Emma-valssi|Emma valssi; Lapin tango; Lapin Jenkka; Discothèque; Conga; Disco 2000; Sata kesää, tuhat yötä (Boogie Woogie Dancing Shoes)|Sata kesää tuhat yötä;
Tango humiko; Illan viimeinen tango; Viimeinen valssi; Blame It on the Boogie; Twistin' the Night Away;
""", pois="""
""")

# ---------------------------------------------------------------- sanat: vastaus|synonyymi; seuraava (järjestys = kuinka moni keksii)
q("keikkajuliste", "Nimeä asia, joka lukee tai näkyy keikkajulisteessa", """
bändin nimi|bändi|yhtyeen nimi|yhtye|artisti|artistin nimi|esiintyjä|esiintyjän nimi|nimi|pääesiintyjä|bändin nimet; päivämäärä|päivä|pvm|ajankohta|aika|milloin|esiintymispäivä; keikkapaikka|paikka|tapahtumapaikka|esiintymispaikka|konserttipaikka|missä|paikan nimi; kellonaika|kello|aloitusaika|alkamisaika|alkaa klo;
lipun hinta|hinta|lippujen hinta|lippu|pääsymaksu|sisäänpääsymaksu|euro|eurot|maksu; bändin kuva|kuva|valokuva|artistin kuva|bändikuva|kuvat|promokuva; ikäraja|k-18|k18|k-18 merkki|täysi-ikäinen; logo|bändin logo|logot; kaupunki|kaupungin nimi|paikkakunta|kunta|kylä; kitara|sähkökitara; lämmittelijä|lämppäri|lämppäribändi|lämmittelybändi|support; kiertueen nimi|kiertue|tour|maailmankiertue|rundi;
lipunmyynti|lippupiste|mistä liput saa|tiketti|ticketmaster|lippu.fi|liput ennakkoon|ennakkoliput; sponsori|sponsorit|sponsorin logo|mainos|yhteistyökumppani|mainokset; osoite|katuosoite; QR-koodi|koodi|qr; nettiosoite|verkkosivu|kotisivu|nettisivu|www|linkki|verkko-osoite; levyn nimi|albumi|albumin nimi|uusi levy|uusi albumi|levyn kansi; mikrofoni|mikki; laulaja|solisti|laulajan kuva;
viikonpäivä|perjantai|lauantai|la|pe; vuosi|vuosiluku; loppuunmyyty|sold out|loppuunmyyty-tarra; ilmainen sisäänpääsy|vapaa pääsy|ilmainen|free|ei pääsymaksua; ovet aukeavat|ovet|ovien aukeamisaika|ovet auki; tapahtuman nimi|festivaalin nimi|festarin nimi|festari|konsertti|keikka|otsikko|festivaali; kaiutin|kaiuttimet|kajari; nuotti|nuotit|nuottiavain|g-avain; rummut|rumpu|rumpusetti;
yleisö|fanit|ihmiset; lava|esiintymislava; valot|spottivalo|valokeila|valo; väri|värit|värikäs tausta|tausta|taustaväri; tähti|tähdet; pääkallo|kallo|luuranko; liekki|tuli|liekit; salama; teksti|kirjaimet|fontti|kirjain|iso teksti|kirjoitus|tekstit|sanat; numero|numerot; huutomerkki; puhelinnumero|puhelin; some|instagram|facebook|instagram-tili|hashtag|aihetunniste|some-tili|tiktok;
järjestäjä|järjestäjän nimi|järjestävä taho|tapahtumajärjestäjä; ohjelma|aikataulu|esiintymisaikataulu|esiintymisajat; vieraileva artisti|vierailija|erikoisvieras|special guest|vierailevat esiintyjät|solistivieras; dj|dj:n nimi; ravintola|ravintolan nimi|baari|baarin nimi|klubi|klubin nimi|yökerho; anniskelu|anniskelualue|b-oikeudet|a-oikeudet; narikka|narikkamaksu|narikan hinta;
piano|flyygeli|koskettimet; basso|bassokitara; saksofoni|saksi|trumpetti|torvi; viulu; soittimet|soitin|instrumentti|instrumentit; soittajat|bändin jäsenet|jäsenten nimet|kitaristi|rumpali|basisti|soittaja|jäsenet; kokoonpano; laulajatar|nainen|tyttö; mies|poika; kasvot|naama|silmät|silmä; käsi|kädet|nyrkki|nostettu käsi|pirunsarvet|sarvet; hiukset|tukka|pitkä tukka; aurinkolasit|lasit;
hattu|lippis; nahkatakki|vaatteet|asu; ruusu|kukka|kukat; sydän; ristin kuva|risti; pentagrammi; lohikäärme|hirviö|demoni|zombi|peikko; eläin|susi|kissa|leijona|koira|korppi|käärme|kotka|hevonen; auto|moottoripyörä|bussi; kuu|täysikuu; aurinko; meri|ranta|saari|laine|aalto; metsä|puu|puut|maisema|vuori|luonto; taivas|pilvi|pilvet|avaruus|planeetta; kaupungin siluetti|talo|rakennus|kerrostalo|linna;
discopallo|diskopallo|peilipallo; savu|savukone|usva; vinyylilevy|vinyyli|lp|levy|cd|levysoitin; kuulokkeet|luurit; musiikkityyli|genre|rock|metalli|iskelmä|hiphop|jazz; kesä|kesäkiertue|kesäkeikka; joulu|joulukonsertti|joulukuusi|tonttu; juhlakonsertti|juhlavuosi|juhlakiertue|20 vuotta; jäähyväiskiertue|jäähyväiskeikka|viimeinen kiertue|viimeinen keikka;
ainoa suomen keikka|ainoa keikka|suomen keikka|ensi kertaa suomessa; lisäkonsertti|lisäkeikka; kuukausi|heinäkuu|kesäkuu|elokuu; festivaalialue|areena|jäähalli|stadion|kulttuuritalo|konserttitalo|tavastia|hartwall|nokia-areena; levy-yhtiö|levy-yhtiön logo|levymerkki; ohjelmatoimisto|agentuuri|live nation; radiokanava|radiokanavan logo|media|radio;
kustantaja|kuvaaja|kuvaajan nimi|valokuvaajan nimi|suunnittelija|taiteilijan nimi; mainoslause|slogan|iskulause; arvostelu|lainaus|tähtiarvostelu|lehden arvio; kappaleen nimi|biisi|hittibiisi|biisin nimi|hitit|kappaleet; kehykset|kehys|reunus|raita|reunat; nuoli; kartta|suomen kartta; lippu maasta|suomen lippu|maan lippu|kansallislippu; turvallisemman tilan säännöt|säännöt|ohjeet;
ruoka|ruokailu|illallinen|dinner & show|makkara|buffet|ruokamyynti; juoma|olut|olutmerkki|tuoppi|oluttuoppi|kalja; tanssi|tanssija|tanssit|tanssilattia|tanssipari; jälkibileet|jatkot|afterparty; istumapaikka|seisomapaikka|istumapaikat|paikkanumero|katsomo; vip-lippu|vip|vip-paketti; opiskelijahinta|eläkeläishinta|alennus|lapset ilmaiseksi|lastenlippu; lastenkonsertti|koko perheen tapahtuma|lapset;
esteettömyys|pyörätuolimerkki|pyörätuoli; kiertuepäivät|kiertueen päivämäärät|keikkalista|kiertuekaupungit|keikkapäivät; sarjakuva|piirros|piirretty kuva|maalaus|taideteos; varjokuva|siluetti; palkinto|emma|emma-voittaja|grammy|kultalevy; tv-ohjelma|tuttu televisiosta|tuttu tv:stä|vain elämää; nasta|teippi|sinitarra|nitoja|nastat|niitti; roska|graffiti|töherrys|repeämä|tagi;
väliaika|kesto|päättymisaika|loppumisaika; peruutettu|peruttu|siirretty|uusi päivämäärä; tervetuloa|tule|tervetulotoivotus; kunnan logo|kaupungin vaakuna|vaakuna; kopiosuoja|tekijänoikeus|painotalo; kalenteri; nahkarotsi; mikrofoniteline|mikkiständi; vahvistin; megafoni; polkupyörä; laiva|risteily|risteilylaiva; traktori; enkeli|siivet; peili; kruunu; ase|miekka; naamio|maski; kello seinällä;
""")

q("keittiorumpu", "Nimeä keittiöstä löytyvä esine, jota voi käyttää rumpuna tai rumpukapulana", """
kattila|kasari|kattilat|keitinkattila|teräskattila|pata; paistinpannu|pannu|pannut|valurautapannu|rautapannu; lusikka|ruokalusikka|lusikat|teelusikka|pikkulusikka|jälkiruokalusikka; kattilankansi|kansi|kannet|kattilan kansi|paistinpannun kansi; puukauha|kauha|puulusikka|soppakauha|kapusta|puukapusta|kauhat; haarukka|haarukat; kaulin|pullakaulin; vispilä|käsivispilä|pallovispilä;
kulho|taikinakulho|metallikulho|teräskulho|salaattikulho|muovikulho; veitsi|pöytäveitsi|veitset|voiveitsi|keittiöveitsi; pöytä|keittiönpöytä|ruokapöytä|pöydänreuna|pöytälevy; syömäpuikot|puikot|syömäpuikko|puikko|sushipuikot|grillipuikko; lasi|juomalasi|lasit|vesilasi|maitolasi; muki|kahvikuppi|kuppi|kahvimuki|teekuppi|mukit|kupit|teemuki;
lautanen|lautaset|peltilautanen|pahvilautanen|syvä lautanen; paistinlasta|lasta|puulasta|pannulasta; ämpäri|sanko|muoviämpäri|pesuämpäri; purkki|peltipurkki|säilykepurkki|tölkki|säilyketölkki|tonnikalapurkki|purkit; uunipelti|pelti|pellit|leivinpelti|uuninpelti; leikkuulauta|leikkuulaudat|leipälauta|puulauta; roskakori|roskis|roska-astia|biojäteastia|roska-ämpäri;
muovirasia|rasia|eväsrasia|pakasterasia|tupperware|säilytysrasia|eväsrasiat|pakasterasiat; pullo|lasipullo|muovipullo|vesipullo|viinipullo|limupullo|mehupullo; siivilä|lävikkö|teesiivilä; jääkaappi|jääkaapin ovi|jääkaapinovi|pakastin; tarjotin; kaapin ovi|kaappi|kaapinovi|keittiönkaappi|astiakaappi; tuoli|keittiötuoli|jakkara|keittiöjakkara; raastin|juustoraastin;
vuoka|uunivuoka|kakkuvuoka|piirakkavuoka|lasagnevuoka|leipävuoka; hella|liesi|uuni|uuninluukku|uunin ovi; tiskiallas|allas|lavuaari|tiskipöytä; tiskiharja|harja|tiskiharjan varsi; kahvipurkki|kahvipaketti|kahvipannu; keksipurkki|keksirasia|peltirasia|pipariasia|piparipurkki|piparirasia|peltinen keksirasia; vedenkeitin|teepannu|teekannu|vesikannu|kannu|maitokannu|mehukannu;
mortteli|huhmare|mortteli ja survin; survin|perunasurvin|perunanuija|nuija|lihanuija; pihdit|grillipihdit|salaattipihdit|ottimet|salaattiottimet; juustohöylä|höylä; kahvinkeitin|kahvinkeittimen pannu; mikro|mikroaaltouuni|mikron ovi; astianpesukone|tiskikone|tiskikoneen luukku; leivänpaahdin|paahdin; wokkipannu|wok|vokkipannu|wokki; lettupannu|räiskälepannu|blinipannu|plättypannu;
valurautapata|rautapata|valurautapannun kansi; pannunalunen|alunen|lasinalunen; mitta-astia|desilitranmitta|litran mitta|mittakuppi|desimitta|kauhamitta; lautasen reuna|asetti|aluslautanen|tassi|kahvilautanen; viinilasi|kuohuviinilasi|snapsilasi|shottilasi; tuoppi|kolpakko|oluttuoppi; maustepurkki|maustepurnukka|maustehylly|pippurimylly|suolasirotin|sirotin|pippuripurkki;
lasipurkki|hillopurkki|pilttipurkki|kurkkupurkki|säilöntäpurkki; muropaketti|paketti|pahvilaatikko|laatikko|pahvipaketti|hiutalepaketti|riisipaketti; maitotölkki|maitopurkki|mehutölkki|maitokannu muovinen; vesimeloni|meloni|kurpitsa; porkkana|kurkku|selleri; patonki|ranskanleipä|leipä|näkkileipä; makaronipussi|spagetti|makaronit|spagettipaketti;
riisi|riisipurkki|herneet|herneet purkissa|kuivatut herneet; laatikko pöydässä|vetolaatikko|laatikosto|aterinlaatikko|ruokailuvälinelaatikko; aterimet|ruokailuvälineet|ottimet ja aterimet; kananmunakeitin|munakello; pizzapelti|pizzakivi|pizzalapio|pizzaleikkuri; muffinipelti|muffinivuoka|muffinssipelti; nuolija|kaavin|taikinakaavin|silikonilasta|nuolijat; pullasuti|suti|voitelusivellin;
kuorimaveitsi|perunankuorimaveitsi|kuorija; avaaja|pullonavaaja|korkinavaaja|purkinavaaja|tölkinavaaja|korkkiruuvi; sakset|keittiösakset; valkosipulipuristin|sitruunapuristin|puristin|mehupuristin; kakkulapio|juustoveitsi|kakkulasta|kakkuveitsi; leipäkori|hedelmäkori|kori|hedelmävati|vati|kulhovati; leipälaatikko|leipälaatikon kansi; tarjoiluvati|vadit|tarjoilualusta|kakkuvati|kakkulautanen;
kattilateline|lautasteline|astiankuivausteline|astianpesukoneen kori|kuivausteline; työtaso|taso|tiskipöydän taso|keittiötaso; seinä|lattia|ikkuna|ikkunalauta; ovi|keittiön ovi; liesituuletin|liesikupu|hellalevy; patteri|lämpöpatteri; vesihana|hana; tehosekoitin|sähkövatkain|yleiskone|blenderi|sauvasekoitin|vatkain|kenwood;
talouspaperirulla|paperirulla|talouspaperi|foliorulla|leivinpaperirulla|tuorekelmurulla; folio|foliovuoka|alumiinivuoka|leivinpaperi; patalappu|patakinnas|uunikinnas; pilli|juomapilli|mehupilli|metallipilli; grillivarras|varras|coctailtikku|hammastikku; jäätelökauha|jäätelörasia|jäätelöpurkki|jäätelölaatikko; lounasboksi|noutoruokarasia|pizzalaatikko;
margariinirasia|voirasia|voipaketti|jogurttipurkki|jugurttipurkki|rahkapurkki; termospullo|termari|termoskannu|termosmuki; juomapullo|shaker|sheikkeri|cocktailsekoitin; öljypullo|ketsuppipullo|sinappipurkki|ketsuppi; tiskiainepullo|pesuainepullo|tiskiaine; sokeripurkki|sokeriastia|jauhopurkki|jauhopussi|säilytyspurkki|suolapurkki|jauhopaketti; kello|keittiöajastin|munakellot|ajastin;
vaaka|keittiövaaka; limsatölkki|limutölkki|kaljatölkki|oluttölkki|kokistölkki|energiajuomatölkki; limukori|juomakori|pullokori|muovikori; pesuvati|tiskivati|pesusoikko; luuta|harjanvarsi|mopinvarsi|moppi|varsi|lattiaharja; rikkalapio|rikkaharja; tikkaat|tikas|porras|keittiötikkaat; painekattila|höyrykeitin|höyrytin|riisinkeitin|airfryer|airfryerin kori;
paellapannu|muurinpohjapannu|muurikka|parila|parilapannu; fonduepata|fonduehaarukka|fonduepuikko|munakasvispilä; aamiaiskulho|puurolautanen|murokulho|keittokulho|keittolautanen|kippo|kuppikulho; kannellinen astia|astia|astiat|lasikulho|posliinikulho; kiulu|puukulho|puuastia|kuksa|puukuppi; suppilo|trektti; perunat|peruna|sipuli|pähkinä|pähkinänsärkijä|pähkinät;
piparimuotti|piparkakkumuotti|muotti|jääpalamuotti|jääpala-astia; kermavaahtosifoni|kermanvaahdotin|maidonvaahdotin; kahvinporomitta|kahvimitta|kahvilusikka|mitta; lankakori|paistoritilä|ritilä|uuniritilä|grilliritilä; veitsiteline|veitsitukki|tukki; reikäkauha|spagettikauha|pastakauha|keittokauha; salaattilinko|linko; lautasliinateline|servettiteline; kynttilänjalka|kynttilä;
kukkaruukku|ruukku|maljakko; muovikansi|kannet muoviset|muovilautanen|muovimuki|kertakäyttölautanen|pahvimuki;
""")

q("kaiku", "Nimeä paikka, jossa kaikuu", """
kirkko|kirkkosali|katedraali|tuomiokirkko|temppeliaukion kirkko; luola|vuoristoluola|kalliohalli|tippukiviluola; tunneli|alikulkutunneli|alikulku|junatunneli|autotunneli|kävelytunneli|tunnelit; vuori|vuoristo|vuoret|vuorilla|alpit; rappukäytävä|porraskäytävä|rappu|portaikko|raput|rappuset|kerrostalon käytävä|porrashuone|rappari; parkkihalli|parkkitalo|pysäköintihalli|autohalli;
uimahalli|allasosasto|kylpylä|uima-allas|tyhjä uima-allas; kylpyhuone|vessa|suihku|suihkuhuone|kylppäri|wc|pesuhuone|veski; tyhjä huone|tyhjä talo|tyhjä asunto|kalustamaton asunto|tyhjä kämppä|tyhjä tila|iso huone|uusi asunto; liikuntasali|jumppasali|koulun liikuntasali|jumpsali|sali|juhlasali|voimistelusali; kaivo|kaivon pohja|syvä kaivo;
urheiluhalli|halli|liikuntahalli|palloiluhalli|sisähalli|jalkapallohalli|kuplahalli|ylipainehalli|tennishalli; kanjoni|rotko|grand canyon|kuilu|rotkolaakso; jäähalli|areena|nokia-areena|hartwall-areena|kaukalo; teollisuushalli|varastohalli|varasto|tehdashalli|tehdas|tyhjä halli|vanha tehdas|peltihalli; konserttisali|konserttitalo|musiikkitalo|finlandia-talo|konserttihalli;
metsä|kaikumetsä|synkkä metsä; kellari|kellarikäytävä|kellarikerros|kellaritila|kellarikomero; hissikuilu|hissi; käytävä|koulun käytävä|koulu|pitkä käytävä|koulun aula|sairaalan käytävä; aula|eteisaula|hotellin aula|sisääntuloaula|eteinen; metroasema|metro|metrotunneli|metrolaituri; rautatieasema|juna-asema|asema|asemahalli; linna|linnan sali|vanha linna|olavinlinna|linnan torni|turun linna;
stadion|olympiastadion|jalkapallostadion; laakso|vuoristolaakso; kallio|kallioseinämä|jyrkänne|kallion juuri|kallioluola|kallioseinä; järvi|järven ranta|tyyni järvi|järvellä|järven selkä|lampi; väestönsuoja|bunkkeri|pommisuoja|väestösuoja|vss; autotalli|garage|talli; silta|sillan alla|sillan alus|sillanalus|siltojen alla; putki|viemäriputki|betoniputki|iso putki|rumpuputki|tierumpu;
viemäri|viemäritunneli|viemäriverkosto; kaivos|kaivostunneli|kaivoskäytävä|kaivoskuilu|louhos|avolouhos|louhikko; museo|museon sali|taidemuseo|taidegalleria|galleria|näyttelytila; lentokenttä|lentokenttähalli|lentokoneen hangaari|hangaari|lentoasema|lentokonehalli; ostoskeskus|kauppakeskus|ostari|kauppahalli|tavaratalo; torni|kirkontorni|näkötorni|kellotapuli|vesitorni|majakka;
pyramidi|hautakammio|hauta|katakombi|krypta|katakombit; sauna|saunan pesuhuone|höyrysauna|löylyhuone; säiliö|öljysäiliö|vesisäiliö|siilo|viljasiilo|tynnyri|tankki; teatteri|teatterisali|amfiteatteri|antiikin teatteri|näyttämö|colosseum; ooppera|oopperatalo|oopperasali|oopperan lava; eduskuntatalo|eduskunta|istuntosali|valtiosali|presidentinlinna; kirjasto|kirjastosali|lukusali;
monitoimitalo|nuorisotalo|seurantalo|työväentalo; auditorio|luentosali|luokka|luokkahuone|tyhjä luokka; kongressikeskus|messuhalli|messukeskus|kokoushuone|neuvotteluhuone; tanssisali|balettisali|tanssistudio|peilisali; pelto|aukio|tori|kauppatori|tyhjä tori; piha|sisäpiha|kerrostalon piha|kerrostalojen välissä|takapiha; kuja|kapea kuja|katu|vanhakaupunki|porttikongi|porttikäytävä;
saari|ulkosaaristo|saaristo; vuono|norjan vuono|vuonot|vuonolla; satama|satamahalli|terminaali|laituri; laiva|laivan ruuma|laivan käytävä|laivan kansi|ruuma; juna|junavaunu|tyhjä juna; rekan perävaunu|kontti|merikontti|perävaunu|tyhjä kontti; navetta|lato|tyhjä lato|maneesi|heinälato|tyhjä navetta; kappeli|siunauskappeli|hautausmaa|krematorio;
luostari|valamon luostari|luostarin käytävä|temppeli|moskeija|synagoga; kupoli|kupolisali|planetaario|iglu|lumilinna|jäähotelli; ullakko|vintti|vinttikomero; keittiö|tyhjä keittiö|suurkeittiö|teollisuuskeittiö; ruokala|koulun ruokala|ruokasali|työpaikkaruokala; sairaala|leikkaussali|odotushuone|odotusaula; vankila|vankilan käytävä|selli|vankiselli|tyrmä; toimisto|avokonttori|tyhjä toimisto;
kerrostalo|pilvenpiirtäjä|talo betoninen|betonitalo; pesula|pesutupa|pyykkitupa|kuivaushuone; studio kaiku|kaikuhuone|kaiutushuone|äänitysstudio; autiotalo|aavetalo|kummitustalo|kartano|hylätty talo; betonihalli|betonitila|betonirakennus|betonibunkkeri|betonikuja; pukuhuone|pukkari|pukukoppi|koppi; keilahalli|biljardisali; vesiputous|koski|putous; tunturi|tunturit|tunturin laki|lappi;
mäki|hyppyrimäki|mäenrinne|rinne; ranta|merenranta|rantakallio|rantakalliot; meriluola|poukama|merenlahti|lahti|lahdenpoukama; kraatteri|tulivuori; suo|aarniometsä|korpi|erämaa; torniportaat|kierreportaat|kierreporras|portaat; tyhjä kauppa|tyhjä liiketila|liiketila|halpahalli|kauppa; ikea|rautakauppa; paloasema|poliisiasema|varikko|bussivarikko; voimalaitos|ydinvoimala|vesivoimala|pato|patoallas;
laululava|kesäteatteri; sirkusteltta|teltta; monttu|kuoppa|hiekkakuoppa|hiekkamonttu|soramonttu; kaivanto|tunnelityömaa|rakennustyömaa|työmaa; roskakuilu|jätekuilu|savupiippu|piippu; arkku|haarniska|ämpäri|astia; skeittihalli|skeittiramppi|sisäleikkipuisto|hoplop|trampoliinipuisto; kuntosali|sali punttis|punttisali|painisali; raviradan katsomo|katsomo|tyhjä katsomo;
vesitorni sisältä|kaasukello|suvilahti; bussitunneli|länsimetro|kampin keskus|kamppi; suomenlinna|linnake|linnoitus|tykkitunneli|kasematti|linnanpiha; retretti|punkaharju|taideluola; koli|ukko-koli|kolin huippu|olhava|korouoma|hiidenportti|julma-ölkky;
""")

q("dj", "Nimeä tavara, jota DJ tarvitsee tai käyttää keikalla", """
levysoitin|levysoittimet|vinyylisoitin|levari|dekki|dekit|soitin|technics; kuulokkeet|luurit|kuuloke|dj-kuulokkeet; vinyylilevy|levy|levyt|vinyyli|lp|lp-levy|vinyylit|sinkku; mikseri|mikseripöytä|miksauspöytä|mikserit|dj-mikseri; läppäri|tietokone|kannettava|kannettava tietokone|macbook|kone; kaiutin|kaiuttimet|kajari|kajarit|pa|äänentoisto|äänentoistolaitteet|subbari|subwoofer|äänijärjestelmä;
mikrofoni|mikki; dj-pöytä|pöytä|dj-pulpetti|pulpetti|dj-koppi|koppi|dj-tiski; valot|valo|diskovalo|diskovalot|spottivalo|strobo|valolaite|vilkkuvalo; usb-tikku|muistitikku|tikku|usb; johto|johdot|piuha|piuhat|kaapeli|kaapelit|rca-piuha; cd-levy|cd|cd-levyt|poltettu cd; cd-soitin|cd-soittimet|cdj; dj-kontrolleri|kontrolleri|dj-ohjain|ohjain|controller|dj-setti;
vahvistin|vahvari|pääte|päätevahvistin; aurinkolasit|arskat|lasit; levylaukku|levysalkku|levykassi|levylaatikko|levykotelo; soittolista|biisilista|lista|biisit|musiikki|musa|playlist|settilista; puhelin|kännykkä|älypuhelin; savukone|savu; diskopallo|discopallo|peilipallo; lippis|hattu|lippalakki|pipo; jatkojohto|roikka|jatkoroikka; äänikortti|audiokortti;
neula|levysoittimen neula|varaneula|neulat|äänirasia; pistorasia|sähkö|virta|sähköt|virtajohto; laturi|puhelimen laturi|läppärin laturi; juoma|vesi|vesipullo|energiajuoma|olut|kalja|drinkki|limsa; slipmat|levymatto|huopamatto|lipare; dj-ohjelma|serato|traktor|rekordbox|virtual dj|ohjelma|softa|ohjelmisto|sovellus; crossfader|liuku|fader|säädin|nappi|napit|liukusäädin;
sampleri|pad|launchpad|padit|sämpleri; rumpukone; syntetisaattori|syntikka|koskettimet; efektilaite|efekti|efektit|kaikulaite; monitorikaiutin|monitori|monitorit|lavamonitori; näyttö|screeni|led-näyttö|ledseinä|valotaulu|videoseinä; laser|laserit|laservalo; laukku|reppu|keikkalaukku|laitelaukku|flight case|kantolaukku|salkku|kuljetuslaatikko; adapteri|dongle|usb-c-adapteri|jakaja;
kovalevy|ulkoinen kovalevy|muistikortti|kiintolevy|ssd; netti|nettiyhteys|wifi|internet|spotify|tidal|youtube|beatport; läppäriteline|teline|ständi|laptopteline; mikkiteline|mikrofoniteline|mikkiständi; nahkatakki|huppari|t-paita|paita|vaatteet|farkut|asu; kuulosuojaimet|korvatulpat|tulpat|korvatulppa; konfettitykki|konfetti|konfetit|paukkuserpentiini; pyrot|pyrotekniikka|liekinheitin|ilotulite;
kello|rannekello; ketjut|kaulaketju|korut|kultaketju|sormus; lenkkarit|kengät|tennarit; pyyhe|hikipyyhe; teippi|ilmastointiteippi|jesari|gaffateippi; led-valot|ledi|ledivalot|neonvalo|led-nauha; uv-valo|blacklight|mustavalo; valopöytä|valo-ohjain|dmx-ohjain; liikkuva valo|movinghead|moving head|skanneri|valonheitin; kasettisoitin|kasetti|c-kasetti|kasettidekki; ipad|tabletti; mp3-soitin|ipod|mp3;
hiiri|näppäimistö|hiirimatto; kytkin|virtakytkin|virtanappi; taskulamppu|otsalamppu|lamppu; puhdistusliina|levyharja|levynpuhdistusaine|harja|liina; kynä|tussi|muistivihko|vihko|muistilappu|toivelista; toivekirja|biisitoive|toivebiisi|toive; tuoli|jakkara|baarijakkara; koroke|lava|dj-lava|esiintymislava; telineet|kaiutinteline|valoteline|valoständi|trussi; auto|pakettiauto|paku|peräkärry;
kärryt|nokkakärryt|rullakko; käyntikortti|mainos|juliste|banderolli|nimikyltti|logo; tuuletin|jäähdytin; varalaite|varakuulokkeet|varajohto; akku|varavirtalähde|paristot|paristo|patteri|virtapankki|aggregaatti|generaattori; sulake|virtalähde|muuntaja; eq|taajuuskorjain|ekvalisaattori|equalizer; scratch-levy|scratch|skrätsäys; bluetooth-kaiutin|bluetooth-vastaanotin|bluetooth;
radiomikrofoni|langaton mikrofoni|headset|kuulokemikrofoni; sampleja|ääniefekti|ääniefektit|jingle|sireeni|ilmatorvi|torvi; naamari|maski|kypärä|naamio; hanskat|käsineet; lompakko|avaimet|avain|lompsa; passi|lentolippu|henkilökortti|henkkarit; purkka|purukumi|pastilli|karkki; eväät|ruoka|pizza; kamera|kuvaaja|gopro; lasku|kuitti|sopimus|keikkasopimus; ranneke|backstage-passi|esiintyjäpassi;
pöytäliina|kangas; dj-nimi|taiteilijanimi; levyhylly|hylly|levykokoelma; plugari|plugi|rca-liitin|liitin|jakki|xlr-kaapeli|xlr; stereot|stereo|kotistereot; perkussiot|bongot|tamburiini; saksofoni|saksofonisti|laulaja; tanssilattia|yleisö|tanssijat|bileet; saippuakuplakone|kuplakone|vaahtokone|vaahto; ilmapallo|ilmapallot|koristeet; valotikku|glowstick|hehkutikku|valotikut;
sadesuoja|teltta|pressu|sadetakki; työkalut|ruuvimeisseli|yleistyökalu|meisseli|monitoimityökalu; deodorantti|hajuvesi|dödö; kampa|hiusgeeli|hiusvaha|hiuslakka; nenäliina|nessu|käsidesi; metronomi|tahtilaskuri|bpm-laskuri|tempomittari; analysaattori|desibelimittari|äänenpainemittari; äänitin|tallennin|nauhuri; striimauslaite|webkamera|striimi|web-kamera; huomioliivi|turvamies|järjestysmies;
matto|dj-matto; loopperi|looppi|loop station; midi-kontrolleri|midi-kaapeli|midi|midiohjain; hdmi-kaapeli|hdmi; verkkokaapeli|ethernet-kaapeli|reititin; levynvaihtaja|minidisc|minidisk;
""")

q("kovaaani", "Nimeä asia, josta lähtee kova ääni", """
moottorisaha; lentokone|suihkukone|jumbojetti|lentsikka; ilotulitus|raketti|ilotulite|raketit|ilotulitteet; kaiutin|kaiuttimet|kajari|kajarit|stereot; pora|porakone|iskupora|iskuporakone; ambulanssi|ambulanssin sireeni|pillit; räjähdys|räjähde|dynamiitti|räjäytys; palovaroitin|palohälytin|palohälytys|häkävaroitin; rummut|rumpu|rumpusetti; auto|auton moottori|kisa-auto|ralliauto;
ukkonen|salama|ukonilma|jyrähdys; moottoripyörä|prätkä|mopo|harrikka|moottoripyörät|skootteri|motskari; sireeni|hälytyssireeni|väestöhälytin|hälytys|hälytin|yleinen vaaramerkki; ase|pistooli|haulikko|kivääri|pyssy|laukaus|konekivääri|tykki|ampuminen; imuri|pölynimuri; paloauto; huuto|huutava ihminen|huutaminen|kiljuminen|kirkaisu|karjaisu; ruohonleikkuri|päältäajettava ruohonleikkuri;
konsertti|keikka|rokkikonsertti|hevikonsertti|festarit|bändi; helikopteri|kopteri; vauva|vauvan itku|itkevä vauva; juna|junan pilli|tavarajuna|höyryveturi|veturi; torvi|auton torvi|auton tööttäys|tööttä|tööttäys; trumpetti; pommi|atomipommi; hävittäjä|hornet|hävittäjälentokone|f-35|ylilentonäytös; koira|koiran haukunta|koiran haukku|haukkuva koira; herätyskello|kello;
poliisiauto|poliisiauton sireeni; megafoni; piikkauskone|lekavasara|poravasara|piikkaus|piikkari|piikkausvasara|rusnaus; sähkökitara|kitara|vahvistin|kitaravahvistin; traktori; lehtipuhallin|puhallin; vasara|leka|moukari|vasarointi|hakkaaminen; pilli|tuomarin pilli|vihellyspilli; vuvuzela; vihellys|viheltäminen; urut|kirkkourut; kirkonkello|kirkonkellot|kello kirkon; bassorumpu|isorumpu;
stadion|jääkiekkopeli|maaliyleisö|jääkiekko-ottelu|jalkapallopeli|maalisireeni; yleisö|väkijoukko|taputus|aplodit|kannustus; lapset|lapsi|huutavat lapset|päiväkoti; leijona|leijonan karjaisu|leijonan karjunta; elefantti|norsu; kukko|kukon kiekuminen; laivan torvi|laiva|sumutorvi|laivan sumutorvi; kaivinkone|kaivuri; rekka|rekka-auto|kuorma-auto|rekan torvi; blenderi|tehosekoitin|mehulinko;
hiustenkuivaaja|föönari|fööni; pesukone|pyykkikone|pyykinpesukone|linkous; raivaussaha|trimmeri|siimaleikkuri; sirkkeli|sahanterä|pöytäsirkkeli|saha|sahakone; kulmahiomakone|rälläkkä|hiomakone; pilli tehtaan|tehdas|tehtaan pilli; saksofoni|saksi; pasuuna|tuuba; piano|flyygeli; viulu; säkkipilli|säkkipillit; gongi; symbaali|symbaalit|lautaset|rummun lautanen;
ilmapallo|ilmapallon poksahdus|paukkuva ilmapallo; paukkupommi|papatti|paukku|papatit|jyty|kiinalainen; avaruusraketti|avaruussukkula|kantoraketti; tulivuori|tulivuorenpurkaus|purkaus; maanjäristys; myrsky|tornado|pyörremyrsky|hurrikaani|myrskytuuli; vesiputous|koski; aalto|meri|tyrsky|tsunami; lumivyöry|kivivyöry|maanvyörymä|vyöry; jäiden lähtö|jään pauke; panssarivaunu|tankki|panssari;
sota|sotaharjoitus|taistelu; kranaatti|käsikranaatti|sinko|singo; formula|formula-auto|f1-auto|formula 1|kilpa-auto|dragster; vesijetti|moottorivene|vesiskootteri; moottorikelkka|kelkka; mönkijä; puimuri|leikkuupuimuri; lumilinko|lumiaura|aura-auto; murskain|kivimurskain|paperisilppuri|jätekuorma-auto|roska-auto|roskakuski; naulapyssy|naulain|niittipyssy|naulaaja;
paalutuskone|paalujuntta|juntta|paalutus|rakennustyömaa|työmaa; kompressori|paineilmapora|ilmakompressori; generaattori|aggregaatti; monitoimikone|metsäkone|harvesteri|metsätraktori; painepesuri|painepesurin ääni; ovi|oven paiskaaminen|paiskattu ovi|oven pamautus; televisio|tv|telkkari|telkka; radio|autoradio; subwoofer|basso|subbari|bassokaiutin; mikrofoni|mikin kierto|mikin vinkuminen|kierto;
ovikello; murtohälytin|varashälytin|auton varashälytin|autohälytin; matkapuhelin|puhelin|soittoääni|kännykkä; kuorsaus|kuorsaaja|kuorsaava ihminen; aivastus|yskä|aivastaminen; pieru|röyhtäys; nauru|naurukohtaus|räkänauru; riita|tappelu|naapuri|naapurit; äiti|vaimo|isä|vihainen äiti; opettaja|ope|rehtori; oopperalaulaja|laulaja|ooppera|laulu|sopraano; hevilaulaja|örinä|örisijä;
kuoro|orkesteri|torvisoittokunta|soittokunta; susi|suden ulvonta; lokki|lokit; varis|harakka|korppi|varikset; papukaija|riikinkukko|kakadu; hevonen|hevosen hirnunta|aasi; lehmä|ammuva lehmä|sonni; sika|possu|kiljuva sika; sinivalas|valas; mölyapina|apina|gorilla; laulukaskas|kaskas|heinäsirkka; hyeena|karhu|tiikeri; sahalaitos|metallipaja|paja|sepän vasara; vuoristorata|huvipuisto|huvipuistolaite;
lentokenttä|kiitorata; moottoritie|liikenne|ruuhka; metro|raitiovaunu|ratikka|jarruttava juna|metrojuna; auton jarrutus|jarrut|jarrutus|renkaiden vinkuna|jarru; kolari|kolaroiva auto|törmäys|auto-onnettomuus; rikkoutuva lasi|lasi|ikkuna rikkoutuu|särkyvä lasi|astioiden särkyminen; kattilankannet|kattila|kattilat|kattilan kansi|tippuva kattila;
pakoputki|rikkinäinen pakoputki|avopakoputki|äänenvaimennin; höyrypilli|vihellyspannu|vesipannu; keilahalli|keilarata|keilapallo; ampumarata|ampuminen radalla; lähtölaukaus|starttipistooli; samppanjapullo|samppanjapullon avaaminen|kuohuviinipullo|poksahdus; piiska|ruoska|piiskan sivallus; yliäänipamaus|äänivalli|concorde; drooni|lennokki; tuulivoimala|tuulimylly;
ilmastointilaite|ilmanvaihto|tuuletin|liesituuletin; käsienkuivain|käsikuivain; lattiahiomakone|lattianpesukone|asfalttijyrä|jyrä|asfalttikone; betonimylly|betoniauto|betonisekoitin; karaoke|karaokelaulaja; dj|disko|yökerho|baari|bileet; koulun kello|koulun ruokala|välitunti|koulu; hätäjarru|hätätorvi|merkinantotorvi|ilmatorvi|paineilmatorvi;
""")

q("liikunta", "Nimeä laji, jumppa tai liikuntatunti, jossa soi musiikki", """
zumba; taitoluistelu|luistelu|figure skating|kaunoluistelu; tanssi|tanssiminen|tanssitunti; aerobic|aerobikki; jumppa|jumppatunti|ryhmäliikunta|voimistelu; baletti|klassinen baletti|balettitunti; spinning|sisäpyöräily|indoor cycling|spinningtunti|kuntopyörä; rytminen voimistelu|rytminen kilpavoimistelu; vesijumppa|vesivoimistelu; muodostelmaluistelu|synkronoitu luistelu;
joukkuevoimistelu|naisvoimistelu; jooga|astangajooga|hathajooga|vinjasajooga|flow-jooga; cheerleading|cheer|cheerleaderit|kannustustanssi|kilpacheerleading; katutanssi|street|streetdance|street dance; showtanssi|show|show dance; hiphop|hip hop|hiphop-tanssi|hip hop -tanssi; breakdance|breikki|breaking|breikkaus|breaktanssi; jazztanssi|jazz|modern jazz; paritanssi|lavatanssi|lavatanssit|seuratanssi;
kilpatanssi|kilpatanssit|kilpailutanssi|vakiotanssit|dancesport; taitouinti|kuviouinti; pilates; bodypump|body pump|pump|levytankojumppa; bodycombat|body combat|combat; stretching|venyttely|venyttelytunti|bodystretch; step|steppi|step-aerobic|steppilautajumppa|askellauta; jäätanssi; pariluistelu; telinevoimistelu|permantovoimistelu|permanto|naisten permanto; salsa; samba; tango;
valssi|wienervalssi; polkka|humppa|jenkka|masurkka; rumba|cha cha|cha cha cha; steppaus|steptanssi|steppitanssi|tap; flamenco; vatsatanssi|itämainen tanssi; tankotanssi|pole dance|polefitness|tankojumppa; twerkkaus|twerk|twerkki; kansantanssi|kansantanhu|tanhu|kansantanssit; rivitanssi|line dance|country-tanssi|countrytanssi; moderni tanssi|nykytanssi;
lasten jumppa|lastenjumppa|vauvajumppa|äiti-lapsijumppa|perhejumppa|muskari; fustra|syvävatsajumppa|core|corejumppa|vatsalihasjumppa|keskivartalojumppa; circuit|kiertoharjoittelu|kuntopiiri; hiit|hiit-treeni|tabata|intervallitreeni; crossfit; kuntosali|kuntosaliharjoittelu|punttisali|salitreeni|voimaharjoittelu|painonnosto|voimailu; kehonrakennus|fitness|bodybuilding|bodaus|vapaaohjelma;
kahvakuula|kahvakuulatunti|kahvakuulailu; kuntonyrkkeily|nyrkkeily|kickboxing|potkunyrkkeily|bodyboxing|nyrkkeilytunti; kouluratsastus|ratsastus|kür|hevostanssi|kouluratsastuksen kür|vapaaohjelma ratsastus; koiratanssi|freestyle koiran kanssa|heelwork to music; rullaluistelu|rollerdisco|rollerdisko|taitorullaluistelu; luisteludisko|jäädisko|yleisöluistelu;
trampoliini|trampoliinihyppely|trampoliinijumppa|bounce; aquazumba|vesizumba|aqua zumba; hydrobic|aqua|aquajumppa|allasjumppa|altaan jumppa; juoksu|lenkkeily|juoksumatto|juokseminen|lenkki; kävely|sauvakävely|kävelylenkki; bailatino|latinotanssi|latino|latinalaistanssit|lattarit|latinalaisamerikkalaiset tanssit|lattaritanssi; reggaeton|dancehall|afrotanssi|afro|afrikkalainen tanssi;
bollywood|bollywood-tanssi|intialainen tanssi; burleski|burleskitanssi; bachata; kizomba|merengue|zouk; lindy hop|lindyhop|swing|jitterbug; bugg|bugi|fusku; boogie woogie|rock'n'roll-tanssi|akrobaattinen rock'n'roll|rock'n'swing; jive; foksi|foxtrot|quickstep; paso doble|pasodoble; gymnastiikka|taukojumppa|taukoliikunta|toimistojumppa;
tuolijumppa|senioritanssi|seniorijumppa|eläkeläisjumppa|ikäihmisten jumppa|istumatanssi; äitiysjumppa|raskausjooga|äitiysjooga; kehonhuolto|rentoutus|rentoutustunti|liikkuvuustreeni|rullaus|foam roller; barre|balettijumppa|barrejumppa|balettitanko; body balance|bodybalance|tai chi|taiji|taijiquan; body attack|bodyattack|bodystep|body step|bodyjam|body jam|les mills;
cardio|kardio|sykejumppa|rasvanpolttojumppa|aerobinen; pepputreeni|bodytoning|pakarajumppa|reisi-vatsa-peppu|rvp|peba|muokkausjumppa|kiinteytys; kuminauhajumppa|jumppapallo|pallojumppa; naruhyppely|hyppynaru|hyppynaruhyppely|hyppiminen narulla; hulavanne|vannejumppa|hularengas|hulahula|vanteen pyöritys; keppihevoset|keppihevosharrastus|keppihevoskoulu;
akrobatia|sirkus|ilma-akrobatia|sirkuskoulu|trapetsi|kangasakrobatia; parkour|parkkour|skeittaus|skeittaaminen|rullalautailu|skuuttaus; lumilautailu|laskettelu|freestylehiihto|temppulaskettelu|kumparelasku|freestyle; surffaus|bmx|temppupyöräily; jääkiekko|lätkä|nhl|jääkiekko-ottelu; koripallo|koris|nba; salibandy|säbä|futsal; jalkapallo|futis; lentopallo|beach volley|rantalentopallo;
pesäpallo|pesis; käsipallo|amerikkalainen jalkapallo; keilailu|hohtokeilaus|diskokeilaus|disco-keilaus; minigolf|hohtominigolf; tennis|padel; paini|showpaini|vapaapaini|wrestling|wwe; vapaaottelu|ufc|mma; capoeira; karate|taekwondo|karaten musiikkikata|judo; marssi|marssiminen|kuviomarssi|sulkeiset|rumpusotilaat; twirling|batonipyöritys|baton twirling|majorettetanssi|majorettet|mazorettes;
värivartio|color guard|drill team|drill; ryhmätanssi|tanssiryhmä|tanssikilpailu|discotanssi|diskotanssi|disco|disko|freestyle-tanssi; lasten tanssi|lastentanssi|satubaletti|satutanssi|tanhukerho|leikkitanssi; k-pop-tanssi|k-pop|kpop-tanssi|kpop|tiktok-tanssi|tiktok-tanssit; just dance|dance dance revolution|ddr|just dance -peli|tanssimatto;
krumppaus|krump|locking|popping|lokkaus|house-tanssi|house|voguing|vogue|waacking; stiletto|korkkaritanssi|korkokenkätanssi|heels|high heels; high heels jumppa|bosu|bosupallo; soutulaite|sisäsoutu|crosstrainer|kuntopyöräily|stairmaster; pyöräily|maantiepyöräily; hiihto|hiihtäminen|rullahiihto; uinti|uiminen|uimahyppy|synkronoitu uimahyppy; soutu|sup-jooga|suppaus|kirkkovenesoutu;
kiipeily|boulderointi; maraton|juoksutapahtuma|puolimaraton|color run; triathlon|hyrox; sirkeli|jumppatuokio; kuorotanssi|steppikisa|tanssiaiset|vanhojen tanssit|vanhat; irlantilainen tanssi|irlanninkansantanssi|riverdance|skottilainen tanssi; hula|hula-tanssi|havaijilainen tanssi|limbo; tanssii tähtien kanssa|dance; twist|charleston|discofox; argentiinalainen tango;
pyörätuolitanssi|soveltava tanssi; ilmajooga|aerial yoga|antigravity|hot jooga|bikram|bikramjooga|yin-jooga; method putkisto|asahi|qigong|chi kung|kuntotanssi|tanssijumppa|lavis|lattarijumppa|dancemix|sh'bam;
""")
q("hiljaa", "Nimeä paikka tai tilanne, jossa pitää olla hiljaa", """
kirjasto|kirjaston lukusali|lukusali; kirkko|jumalanpalvelus|messu|kirkonmenot; elokuvateatteri|elokuvissa|leffateatteri|leffa|elokuva|elokuvat|kino; koe|kokeet|kokeessa|koetilanne|koulun koe; hautajaiset|hautajaistilaisuus|siunaustilaisuus|muistotilaisuus; oppitunti|tunti|koulu|luokka|luokkahuone|koulutunti|tunnilla; teatteri|teatteriesitys|näytelmä;
konsertti|klassinen konsertti|sinfoniakonsertti|konserttisali; hautausmaa|haudalla; sairaala|sairaalaosasto|teho-osasto; yö|yöllä|yöaika|yöaikaan|hiljaisuus yöllä|hiljaisuusaika; ylioppilaskirjoitukset|ylioppilaskoe|yo-kirjoitukset|yo-koe|kirjoitukset; hiljainen hetki|hiljentyminen|minuutin hiljaisuus|hiljainen minuutti; ooppera|oopperaesitys|baletti;
kun vauva nukkuu|vauva nukkuu|vauvan nukkuessa|nukkuva vauva|vauvan päiväunet|vauvan nukutus; luento|luentosali|yliopiston luento; museo|taidemuseo|näyttely|taidegalleria; piilosilla|piiloleikki|piilo|piilossa|kun leikkii piilosta|piilosleikki; kokous|palaveri|kokouksessa|työpalaveri; oikeudenkäynti|oikeus|oikeussali|käräjäsali|käräjäoikeus|käräjät;
metsästys|metsällä|hirvimetsä|jahti|passissa|metsästysreissu; lintujen tarkkailu|lintutorni|lintubongaus|lintuja tarkkaillessa; odotushuone|lääkärin odotushuone|lääkärin vastaanotto; hiljainen vaunu|junan hiljainen osasto|juna|junan hiljainen vaunu; jooga|joogatunti|meditaatio|meditointi|mindfulness|rentoutus; rukous|rukoushetki|rukoillessa|ruokarukous|iltarukous;
puhe|puheen aikana|juhlapuhe|toisen puhuessa|kun toinen puhuu|kun joku puhuu|esitelmä|esitys; äänitys|äänitysstudio|studio|levytys|nauhoitus|studiossa|kun nauhoitetaan; tv-kuvaukset|elokuvan kuvaukset|kuvaukset|tv-studio|suora lähetys|radiolähetys; päiväunet|päiväkodin päiväunet|lepohetki|päiväkodin lepohetki|unihetki|nukkumaanmeno|nukkumisaika;
makuuhuone|kun muut nukkuvat|kun joku nukkuu|nukkuessa; shakkipeli|shakki|shakkiturnaus|shakkikilpailu; golf|golfkenttä|golfin puttaus|golflyönti; tennisottelu|tennis|tennismatsi|syöttö tenniksessä; snooker|snookerottelu|biljardi|darts; kalastus|kalassa|kalareissu|onkiminen|ongella|pilkillä; kappeli|siunauskappeli|krematorio; luostari|temppeli|moskeija|synagoga|nunnaluostari;
hiljaisuuden retriitti|retriitti; vihkiminen|häät|vihkitilaisuus|vihkitoimitus; rippi|ripittäytyminen|ehtoollinen|rippikoulu|konfirmaatio; ristiäiset|kaste|kastetilaisuus|kastejuhla; joulukirkko|joulukonsertti|jouluevankeliumi|joulurauhan julistus; itsenäisyyspäivä|sankarihaudat|sankarihauta|kunniavartio|seppeleenlasku; armeija|asento|sulkeiset|vartiossa|vartio|rivissä|tarkastus;
ryöstö|murto|varkaus|varkaissa|murtokeikka|varas; väijytys|vakoilu|vakoillessa|vaaniminen|tiedustelu|hiipiminen|hiipiessä; sota|sodassa|poteri|taistelukenttä; kauhuelokuvan katselu|kun tappaja on lähellä|kun hirviö tulee|a quiet place|pako; uutiset|uutisten aikana|kun isä katsoo uutisia|säätiedotus|kun katsotaan televisiota|television katselu;
radion kuuntelu|kun kuunnellaan musiikkia|konserttitaltiointi|levyraati; puhelu|puhelun aikana|kun toinen on puhelimessa|puhelimessa|kun äiti puhuu puhelimessa; runoilta|runonlausunta|runoesitys|lausuntailta; satuhetki|satutunti|iltasatu|kun luetaan satua|lukuhetki|lukutunti; planetaario|observatorio|akvaario; kuulotutkimus|kuulotesti|kuulontutkimus;
magneettikuvaus|röntgen|sydänfilmi|sydämen kuuntelu|verenpaineen mittaus|verenpainemittaus|lääkärin kuunnellessa; hammaslääkäri|leikkaus|leikkaussali; elokuvan ensi-ilta|festivaalinäytös|näytös; eduskunta|istunto|täysistunto|kunnanvaltuusto|valtuuston kokous; kansallislaulu|maammelaulu|kansallislaulun aikana; juhla|juhlat|kevätjuhla|joulujuhla|koulun juhla|ohjelmanumero;
näyttämön takana|kulissit|esiripun takana|takahuone|backstage; pianokonsertti|soitto-oppilaiden konsertti|matinea|oppilaskonsertti|kamarikonsertti; kuorokonsertti|kuoro|orkesterin harjoitukset|orkesteri|kapellimestarin merkki; jazzklubi|stand up|stand up -esitys|stand-up; huutokauppa|pörssi; pokeri|pokeripöytä|korttipeli|kasino; visailu|tietovisa|bingo|lotto-arvonta|bingosali;
hiljaisuusleikki|kuka on pisimpään hiljaa|mykkäkoulu|mykkäleikki|hiljaisuuskilpailu; hississä|hissi; pankki|virasto|toimisto|avokonttori|avokonttorissa; etäpalaveri|teams-palaveri|teams|mikrofoni auki|zoom; työhaastattelu|haastattelu|kuulustelu|poliisikuulustelu; opettajan puhuessa|kun opettaja puhuu|opettaja puhuu; aamunavaus|päivänavaus|keskusradio|kuulutuksen aikana|kuulutus;
autokoulu|teoriakoe|ajokoe|ajokortin teoriakoe|inssiajo; valintakoe|pääsykoe|tentti|tenttisali|tenttitilaisuus; kilpailun lähtö|lähtötelineet|satasen lähtö|juoksukilpailun lähtö|lähtölaukaus; ammunta|ampumarata|jousiammunta|ampumahiihdon ampumapaikka; painonnosto|korkeushyppy; uimahyppy|taitoluistelun alku|voimistelukisa; ratsastus|hevosen lähellä|talli|navetta;
eläimen lähestyminen|karhu|karhun kohtaaminen|karhunkatselu|safari|villieläin|villieläinten tarkkailu; luonto|luonnonpuisto|erämaa|metsä|luontopolku|luontoretki; lumivyöryvaara|vuoristo|vuorilla|lumivyöryalue; sukellusvene|sukeltaessa|sukellus|avaruus|veden alla; lentokone|yölento|lentokoneessa|bussi|yöbussi|bussissa|yöjuna; hotelli|hotellin käytävä|kerrostalo|rappukäytävä|kerrostalossa;
leirintäalue|teltta|leiri|leirin hiljaisuus|partioleiri; retkeilymaja|hostelli|mökki|naapurin takia; vanhainkoti|saattohoito|kuolinvuode|vanhusten palvelutalo|kuoleman hetki; muistomerkki|muistohetki|auschwitz|keskitysleiri; sauna|saunassa|savusauna; hieronta|kylpylä|spa|hoitohuone|kauneushoitola|hieroja; terapia|terapiaistunto|psykologin vastaanotto|hypnoosi;
ravintola|hieno ravintola|ruokapöytä|ruokailu|ruoka suussa|syödessä; vankila|eristysselli|vankilan yö|putka; työpaikka|töissä|puhelinpalvelu|asiakaspalvelu; opiskelutila|läksyjen teko|läksyt|kun muut tekevät töitä|opiskelu|lukiessa; yllätysjuhla|yllätyssynttärit|yllätysjuhlat|yllätys|kun yllätetään joku; salaisuus|kun pitää salata jotain|salaisuuden pitäminen|vaitiolovelvollisuus;
taikurin esitys|taikatemppu|sirkuksen vaarallinen temppu|nuorallatanssi|sirkus; taidenäyttely|galleria|kuvataide|elävä malli|patsas; kirjailijavierailu|kirjailijahaastattelu|paneelikeskustelu|seminaari|webinaari; linnan juhlat|kättely|presidentin puhe|uudenvuodenpuhe|presidentin uudenvuodenpuhe; koiran koulutus|kun koira nukkuu|koiranäyttely|lemmikki nukkuu;
kun toisella on migreeni|migreeni|päänsärky|krapula|kun äidillä on päänsärky; pommin purku|pommin purkaminen|räjähdealue; pantomiimi|miimikko|aamu|varhainen aamu|aikainen aamu|sunnuntaiaamu; keskittyminen|keskittymistä vaativa työ; kun ei ole mitään sanottavaa|riita|kun joku itkee; opetustilanne|oppilaitos|esikoulu|eskari|aamupiiri|päiväkoti;
""")

q("reppusoitin", "Nimeä soitin, joka mahtuu reppuun", """
huuliharppu|munspeli|bluesharppu; nokkahuilu|nokkis|sopraanonokkahuilu; triangeli; huilu|poikkihuilu|poikkari; ukulele|uke; marakassit|marakassi|helistin|maracas; tamburiini|tampuriini|tampuri; kazoo|kazuu; rytmimuna|munamarakassi|rytmimunat|shaker|shakeri|muna; kastanjetit|kastanjetti; trumpetti|taskutrumpetti; pilli|vihellyspilli; panhuilu|pan-huilu; klarinetti;
viulu|lastenviulu|minikokoinen viulu; kulkunen|kulkuset|tiuku|tiu'ut|aisakello; okariina; pikkolohuilu|piccolo|pikkolo|piccolohuilu; rumpukapulat|kapulat|kapula; bongorummut|bongot|bongo; rytmikapulat|claves|klavesit|rytmikapula; munniharppu|suuharppu|leukaharppu|juutalaisharppu; kalimba|peukalopiano|sormipiano|mbira; kellopeli|metallofoni; ksylofoni|pieni ksylofoni|lasten ksylofoni;
melodika|melodica|suupiano; mandoliini|mandola; lehmänkello|cowbell; rumpu|pieni rumpu|käsirumpu|kehärumpu|lasten rumpu; oboe; kornetti|cornetti; pajupilli|pajupilli|pajuhuilu; torvi|tööttä|sumutorvi|metsästystorvi; tinapilli|tin whistle|irlantilainen huilu|irkkuhuilu; guiro|güiro|raaputin|raspa; käsikello|kello|soittokello|kellot|ovikello;
symbaalit|lautaset|sormisymbaalit|pienet lautaset|pikkulautaset; haitari|harmonikka|hanuri|pieni haitari|lasten haitari; konsertina|bandoneon; sadeputki|sadekeppi|sadepuu; kitara|matkakitara|pieni kitara|minikitara|lastenkitara; kantele|viisikielinen kantele|pienkantele|5-kielinen kantele; linnunpilli|käkipilli|lintupilli; vuvuzela; djembe|pieni djembe|darbuka|darabuka;
saksofoni|sopraanosaksofoni|saksi; syntetisaattori|minisyntetisaattori|taskusyntetisaattori|stylofoni|stylophone|syntikka|minikosketinsoitin; kosketinsoitin|pieni kosketinsoitin|lelupiano|rullapiano|minikoskettimet|lasten piano; lyyra|pieni harppu|harppu pieni|käsiharppu; soittorasia; banjo|pieni banjo|banjolele; balalaikka; charango|cavaquinho; rebec|jouhikko; tuohitorvi|tuohihuilu|tuohitorvi;
lusikat|soittolusikat|lusikka|lusikkasoitin; jousi|viulunjousi; huilu bambusta|bambuhuilu|dizi|bansuri|shakuhachi; blokkihuilu|alttonokkahuilu|alttohuilu|tenorinokkahuilu; ney|duduk|zurna|shenai; kaval|fujara|willow flute; chalumeau|sordino; pasuuna|muovipasuuna|p-buzz; fagotti|bassoklarinetti; flyygelitorvi|flygelitorvi|es-kornetti|posttorvi|postitorvi|signaalitorvi|merkkitorvi|bugle;
sinkki|cornetto; käsihelistin|helistinsoitin|cabasa|afuche|afoxe|caxixi; agogo|agogokellot|agogokello; templeblock|temppeliblokki|puublokki|woodblock|puupalikka|wood block|lehmänkello puinen; vibraslap|flexatone|fleksatoni; piiska|ruoska|helisevä keppi|kulkuskeppi|kulkusrengas|kulkusranneke; räikkä|räminä|räikät|rätinä|räikkäpilli; swanee|liukupilli|slide whistle|swanee-pilli|mäntäpilli;
sireeni|käsisireeni; gongi|pieni gongi|kulhogongi; äänimalja|tiibetiläinen äänimalja|kristallimalja; tingsha|ding|tiibetiläinen kello; tabla|pandero|pandeiro|riq|bodhran|bodhrán; bouzouki|baglama|saz; handpan|tankrumpu|tongue drum|steel tongue drum|hang; minicajon|cajonito|quinto; harjapari|vispilät|rumpuvispilät|vispilä; kampa|kampa ja paperi|kampasoitin; ruohonkorsi|ruoho|heinänkorsi|lehti;
pullo|puhallettava pullo|vesilasi|lasiharmonikka; theremin|elektroninen soitin|taskurumpukone|rumpukone|sampleri|minikeyboard|midikoskettimet; omnichord|autoharp|autoharppu; sitra|sitträ|pieni sitra; psalttari|psalteri|jousipsalttari|dulcimer|dulsimeri; sopraniino|sopraninonokkahuilu|garklein; säkkipilli|säkkipillin melodiapilli|harjoituspilli|chanter; xaphoon|taskusaksofoni|venova;
piccolotrumpetti|pikkolotrumpetti; kulmatorvi|vaskitorvi; erhu|kokyuu|ravanahatha; nenähuilu; ääniputki|boomwhacker|boomwhackerit|putki; rytmisoitin|rytmisoittimet|lyömäsoitin; sormirumpu|damaru|heilurumpu|helisevä rumpu|kiinalainen helistinrumpu; tuulikello|tuulikellot|chimes|bar chimes|sointupuut; kaskas-soitin|ganza|kokiriko; kuminauhakitara|itse tehty kitara|sikarilaatikkokitara|pahvikitara;
ilmatorvi|paineilmatorvi|polkupyörän torvi|pyörän torvi; ilmapallo|piipari|piip-pilli|juhlapilli|torvipilli|puhalluspilli; koiranpilli|koirapilli; tuomarin pilli; krummhorn|käyrätorvi pieni; shruti box|shrutibox; naputtimet|stepakengät|steppikengät; kännykkä|puhelinsovellus|tabletti; kokos|kookospuolikkaat|kookospähkinä|kookospähkinän puolikkaat; angklung|kemence|kemenche|gadulka;
quena|pinkillo|sikuri|siku|zampona|zampoña; ukkosputki|thunder tube|pärinäputki; otamatone|otamatoni; lasten soitin|lelusoitin|lelutorvi|leluksylofoni|lelutrumpetti; strumstick|kampisoittorasia; melodiapilli|melodiahuilu|kolmireikäinen huilu|galoubet; kitaralele|guitalele|pieni bassokitara|u-bass|ukulelebasso; lastenrumpu|peltirumpu;
virvelirummun kapulat|harjoituspadi|harjoitusalusta|harjoituslevy;
""")

q("puusoitin", "Nimeä soitin, joka on tehty puusta tai jossa on paljon puuta", """
kitara|akustinen kitara|puukitara|kitara akustinen; viulu; piano|pystypiano; kantele; nokkahuilu|puuhuilu|puinen huilu|puinen nokkahuilu; sello; kontrabasso|kontra; flyygeli; harppu; ksylofoni; rummut|rumpu|rumpusetti|puurumpu; rumpukapulat|kapulat|rytmikapulat|claves|kapula; mandoliini; ukulele|uke; banjo; klarinetti; alttoviulu; huilu; oboe; fagotti; cajon|laatikkorumpu|rumpulaatikko; djembe;
sähkökitara; basso|bassokitara|sähköbasso; kastanjetit|kastanjetti; urut|kirkkourut|harmoni|urkuharmoni|kotiurut; haitari|harmonikka|hanuri; luuttu; balalaikka; panhuilu|pan-huilu; pajupilli|pajuhuilu; tuohitorvi|puutorvi|tuohihuilu; didgeridoo; cembalo; marimba; marakassit|marakassi|puumarakassit|puuhelistin; jouhikko; alppitorvi; bongorummut|bongot; tamburiini|tampuriini;
woodblock|puublokki|wood block|puupalikka|puupalikat|templeblock|temppeliblokki; guiro|güiro|puinen guiro|raaputin; sadeputki|sadekeppi|sadepuu; lyyra; gamba|viola da gamba; sitra; bassoklarinetti; englannintorvi; säkkipilli; bouzouki; sitar; teräskielinen kitara|western-kitara|teräskielikitara|akustinen teräskielinen; klassinen kitara|nylonkielinen kitara|espanjalainen kitara|flamencokitara;
bambuhuilu|bambupilli|dizi|bansuri|shakuhachi; kalimba|peukalopiano|mbira; kongarummut|congat|congarummut|conga|kongat; bassorumpu|isorumpu; virvelirumpu|virveli|pikkurumpu; tomtom|tom|tomtomit|tom-tom; taikorumpu|taiko|taiko-rumpu; klavikordi; spinetti|virginaali; kampiliira|liira|hurdy gurdy; avainviulu|nyckelharpa; hardangerviulu|hardangerinviulu; barokkihuilu|traverso|barokkioboe;
kontrafagotti; piccolohuilu|pikkolohuilu|piccolo; bassettitorvi|bassettitorvi|bassettklarinetti; slidekitara|dobro|resonaattorikitara; puoliakustinen kitara|jazzkitara|orkesterikitara; 12-kielinen kitara|kaksitoistakielinen kitara; akustinen basso|bassokitara akustinen|ukulelebasso; rytmisoitin|rytmisoittimet|lyömäsoitin; lira|rebec|rebab; teorbi|teorbo|arkkiluuttu;
cittern|sistra|mandola|mandocello|oktaavimandoliini; bandura|kobza|domra; oud|ud; saz|baglama|baglamas; charango|cavaquinho|cuatro|ronroco|tres; koto; shamisen|shamisen-luuttu; erhu; pipa|guzheng|guqin|liuqin; gayageum|biwa|morin khuur|hevospääviulu; kora|balafon|balafoni|ngoni; skalmeija|krummhorn|dulcian|dulsiaani; chalumeau; cornetto|sinkki; paimentorvi|luikku|torvi|puinen torvi;
tuulikello|bambutuulikello|puinen tuulikello; räikkä|puuräikkä; vihellyspilli|puupilli|pilli|puinen pilli; dulcimer|appalakkidulcimer|vasaradulcimer|hakkapiano; cimbalom|psalttari|psalteri|santur|santoor; autoharp|autoharppu|sointusitra|zither; irlantilainen huilu|irlantilainen puuhuilu; duduk|ney|kaval|zurna; kehärumpu|noitarumpu|shamaanirumpu|šamaanirumpu|bodhran|lapinrumpu; tabla|darbuka|ashiko;
puhallinurut|positiivi|positiiviurut|portatiivi; soittorasia|puinen soittorasia; konsertina|bandoneon|durspel|kaksirivinen haitari; rakorumpu|slit drum|log drum|tongue drum|kielirumpu; puulusikat|lusikat|puulusikka; pyykkilauta|pyykkilautasoitin|laatikkobasso|varrenharjabasso|soikkobasso|pesusoikkobasso|saavibasso; bassonokkahuilu|alttonokkahuilu|sopraanonokkahuilu|tenorinokkahuilu;
piiska|slapstick|puupiiska; tanpura|tambura|veena|vina|sarod|sarangi; vihuela|barokkikitara|renessanssiluuttu; viulunjousi|jousi; mellotron|hammond|hammondurut|leslie|sähköurut; pianola|automaattipiano|soittokone; posetiivi|kampiurut|katuposetiivi; lap steel|pedal steel|steelkitara|havaijikitara; telecaster|stratocaster|les paul; sopraanoblokkihuilu|oktaavihuilu|okariina|puinen okariina;
quena|fujara|siku; angklung|gamelan|bambusoitin; octobasso|oktobasso|baryton|viola d'amore; piccoloviulu|taskuviulu|pochette|tenoriviulu; helistin|vauvan helistin|helistinkeppi; marssirumpu|sotilasrumpu; gudok|gusli|kannel|kokle; temppelirumpu|timbales|timbaalit; xaphoon|tarogato; pianoharmonikka|kaksirivinen; bamburumpu|puuputki|lusikkasoitin|puukello|puuksylofoni|txalaparta;
""")

q("mikkiammatti", "Nimeä ammatti tai tehtävä, jossa puhutaan tai lauletaan mikrofoniin", """
laulaja|solisti|laulajatar|artisti|vokalisti; juontaja|tv-juontaja|juontajatar|ohjelman juontaja; radiojuontaja|radiotoimittaja|radiopuhuja|aamujuontaja; selostaja|urheiluselostaja|kommentaattori|jääkiekkoselostaja|asiantuntijakommentaattori; pappi|pastori|kirkkoherra|saarnaaja|piispa|papitar; poliitikko|kansanedustaja|ehdokas;
koomikko|stand up -koomikko|stand up koomikko|stand-up-koomikko|stand up|standup-koomikko; toimittaja|reportteri|journalisti|haastattelija; kuuluttaja|juna-aseman kuuluttaja|lentokentän kuuluttaja|kuuluttajatar|stadionkuuluttaja|hallikuuluttaja; räppäri|rap-artisti|räppäriartisti|mc; uutistenlukija|uutisankkuri|uutistoimittaja|ankkuri|uutisjuontaja; dj|tiskijukka|deejay;
presidentti|tasavallan presidentti; tubettaja|youtubettaja|youtuber|somevaikuttaja|vaikuttaja|influensseri; lentoemäntä|stuertti|matkustamohenkilökunta|lentoemo; lentäjä|lentokapteeni|kapteeni|pilotti|perämies; podcastaaja|podcastin tekijä|podcast-juontaja|podcastin juontaja|podcasti; opettaja|luennoitsija|professori|ope|lehtori; bingoemäntä|bingon vetäjä|bingokuuluttaja|bingon juontaja;
puhuja|juhlapuhuja|puheenpitäjä|motivaatiopuhuja; ääninäyttelijä|dubbaaja|jälkiäänittäjä|ääninäyttelijätär; näyttelijä|musikaalinäyttelijä|teatterinäyttelijä; huutokauppias|meklari|huutokaupanpitäjä|huutokauppakeisari|vasaramies; meteorologi|säätieteilijä|säätiedottaja|säänlukija|säämies; opas|matkaopas|turistiopas|kiertoajeluopas|museo-opas;
karaokelaulaja|karaokeisäntä|karaoke-emäntä|karaokejuontaja|karaokevetäjä; taustalaulaja|kuorolaulaja|kuorolainen; striimaaja|twitch-striimaaja|pelistriimaaja|strimaaja|pelaaja; bussikuski|bussinkuljettaja|linja-autonkuljettaja|kuljettaja; konduktööri|junan konduktööri|veturinkuljettaja; jumppaohjaaja|zumba-ohjaaja|ryhmäliikuntaohjaaja|liikunnanohjaaja|spinning-ohjaaja|aerobic-ohjaaja|jumppari;
asiakaspalvelija|puhelinpalvelija|asiakaspalvelu|puhelinmyyjä|lehtimyyjä|puhelinmyynti|aspa; hätäkeskuspäivystäjä|hätäkeskus|päivystäjä; lennonjohtaja|lennonjohto; taksikuski|taksinkuljettaja|rekkakuski|taksi; poliisi|poliisi megafonissa; kanttori|urkuri; tuomari|erotuomari|jääkiekkotuomari|päätuomari; puheenjohtaja|puhemies|eduskunnan puhemies|kokouksen puheenjohtaja;
ministeri|pääministeri|ulkoministeri|valtiovarainministeri; rehtori|koulun rehtori; toimitusjohtaja|johtaja|pomo; tulkki|simultaanitulkki|tulkkaaja; tiedottaja|viestintäpäällikkö|lehdistösihteeri|tiedotusvastaava; seremoniamestari|bestman|kaaso|hääjuontaja; äänikirjan lukija|kirjanlukija|lukija; oopperalaulaja|sopraano|tenori; iskelmälaulaja|tangolaulaja|tangokuningas|haitarilaulaja;
rocklaulaja|rokkari|rocktähti|poptähti|laulaja-kitaristi; hevilaulaja|metallilaulaja|örisijä; häälaulaja|bilebändin solisti|hääbändin laulaja|tanssiorkesterin solisti; trubaduuri|katusoittaja|katulaulaja|lauluntekijä|laulaja-lauluntekijä; kitaristi|basisti|rumpali|muusikko|soittaja; miksaaja|ääniteknikko|äänimies|äänittäjä|äänitarkkailija; roudari|mikrofonin testaaja|testaaja|lavateknikko;
tuottaja|ohjaaja|elokuvaohjaaja|studio-ohjaaja|tv-tuottaja|kuvaussihteeri; valmentaja|jääkiekkovalmentaja|päävalmentaja; urheilija|jääkiekkoilija|jalkapalloilija|urheilija haastattelussa; jääkiekkoasiantuntija|studioasiantuntija|asiantuntija|analyytikko; kaupunginjohtaja|kaupunginjohtaja|pormestari|kunnanjohtaja; valtuutettu|kaupunginvaltuutettu|kunnanvaltuutettu;
mielenosoittaja|mielenosoituksen puhuja|aktivisti; taikuri|taikuri-juontaja|vatsastapuhuja; sirkustirehtööri|tirehtööri|sirkuksen juontaja|klovni; runoilija|lavarunoilija|runonlausuja|lausuja; kirjailija|satutäti|satujenkertoja|kirjailija kirjamessuilla; tarinankertoja|kertoja|dokumentin kertoja|kertojaääni; mainosääni|spiikkeri|speakkeri|mainosspiikkeri|kuuluttajaääni;
kaupan kuuluttaja|kaupan kassa|kassa|kaupan myyjä|myyjä|kassanhoitaja; konsulentti|tuote-esittelijä|esittelijä|messuesittelijä|tv-myyjä|ostos-tv-myyjä; laivan kapteeni|merikapteeni|laivan risteilyisäntä|risteilyemäntä|risteilyisäntä|matruusi; hotellin vastaanottovirkailija|vastaanottovirkailija|respa; sihteeri|vahtimestari|virkailija; lääkäri|lääkäri sanelee|sanelija|patologi;
asianajaja|syyttäjä|todistaja|oikeuden tuomari|lakimies; sotilas|upseeri|radisti|viestimies|kenraali|kersantti|viestiläinen; astronautti|avaruuslentäjä|kosmonautti; palomies|palopäällikkö|ensihoitaja; vartija|järjestyksenvalvoja|turvamies|järkkäri; radioamatööri|la-radisti; ravintoloitsija|baarimikko|tietovisan vetäjä|visailun vetäjä|visaisäntä|visaemäntä|pubivisan vetäjä; missi|malli|miss suomi;
tuomaristo|laulukilpailun tuomari|tv-tuomari|idols-tuomari; kilpailija|laulukilpailija|euroviisuedustaja|euroviisujuontaja|talk show -isäntä; talkshow-juontaja|keskusteluohjelman juontaja|talk show juontaja; visailujuontaja|visailuisäntä|tietovisajuontaja; lastenohjelman juontaja|pikku kakkosen juontaja|lasten tv-juontaja; lastenlaulaja|muskariopettaja|muskariope;
saarnamies|evankelista|lähetyssaarnaaja|gospel-laulaja|gospellaulaja; diakoni|suntio|lukkari|nuorisotyönohjaaja; imaami|rukouskutsuja|rabbi|munkki|paavi; urheiluhallin kuuluttaja|otteluisäntä|kentänlaidan toimittaja|kenttätoimittaja; ravikuuluttaja|raviselostaja|laukkaselostaja; kehäkuuluttaja|nyrkkeilykuuluttaja|showpainija; esilaulaja|kansallislaulun laulaja|johtaja kuoron|kuoronjohtaja;
beatboxaaja|beatboxer; huilisti|saksofonisti|puhallinsoittaja|huuliharpisti; videokuvaaja|tiktokkaaja|tiktok-tähti|bloggaaja|vlogaaja; tutkija|tiedemies|tohtori|väittelijä; kouluttaja|konsultti|valmentaja-kouluttaja|myyntikouluttaja; tapahtumajärjestäjä|promoottori|festivaalijuontaja; ammattiliiton johtaja|pääluottamusmies|puoluejohtaja|puolueen puheenjohtaja|puoluesihteeri;
kuningas|kuningatar|prinssi|kuninkaallinen; suurlähettiläs|diplomaatti|yk:n pääsihteeri; vaaliehdokas|presidenttiehdokas; oppilas|juhlan juontaja|koululainen|aamunavaaja; hovimestari|tarjoilija|autokaista-myyjä|hampurilaismyyjä|drive in -myyjä|mäkkärin työntekijä; pelinjohtaja|pesäpallon pelinjohtaja; joulupukki|muumipeikko|naamiohahmo;
pelinohjaaja|esports-selostaja|e-urheiluselostaja|pelikommentaattori; nosturikuski|torninosturin kuljettaja|työnjohtaja|varastotyöntekijä; laulunopettaja|laulunopiskelija|laulupedagogi;
""")

q("kaiutin", "Nimeä laite tai esine, jossa on kaiutin", """
puhelin|kännykkä|matkapuhelin|älypuhelin|luuri|iphone; televisio|tv|telkkari|telkka|töllö; radio|matkaradio; tietokone|läppäri|kannettava tietokone|kannettava|pöytäkone|mac|macbook; auto|autoradio|autostereot|auton kaiuttimet; stereot|stereo|stereolaitteet|musiikkisoitin; kuulokkeet|nappikuulokkeet|luurit|airpodsit|airpods|nappikset|korvanapit; tabletti|ipad|padi;
vahvistin|kitaravahvistin|bassovahvistin|kombo; soundbar|äänipalkki|soundbaari; bluetooth-kaiutin|kaiutin|jbl|kajari|blutooth-kaiutin|matkakaiutin|kannettava kaiutin; kotiteatteri|kotiteatterijärjestelmä; älykaiutin|alexa|google home|homepod|sonos|google nest; herätyskello|kelloradio|digitaalinen herätyskello; ovikello|ovipuhelin|ovisummeri|summeri; palovaroitin|häkävaroitin|palohälytin;
pelikonsoli|nintendo switch|nintendo|playstation|xbox|gameboy|switch|pleikkari|game boy; älykello|kello|apple watch|puhelinkello; levysoitin|matkalevysoitin|vinyylisoitin; cd-soitin|mankka|boombox|gettoblaster|cd-mankka; megafoni; lelu|puhuva lelu|vauvan lelu|soiva lelu|leluauto|lasten lelu; robotti|robotti-imuri|leikkirobotti|furby; puhuva nukke|puhuva nalle|puhuva pehmolelu|nukke|nalle;
syntetisaattori|kosketinsoitin|sähköpiano|digipiano|koskettimet|syntikka|digitaalipiano; mikroaaltouuni|mikro; pyykinpesukone|pesukone|pyykkikone; astianpesukone|tiskikone; navigaattori|gps|navi|autonavigaattori; radiopuhelin|walkie talkie|walkie-talkie|vhf-puhelin|vhf|la-puhelin; kuulolaite|kuulokoje; itkuhälytin|vauvahälytin|babymonitori; murtohälytin|hälytin|varashälytin|hälytyslaite;
lankapuhelin|pöytäpuhelin|puhelimen kuuloke; soiva kortti|onnittelukortti|musiikkikortti|soiva joulukortti|soiva onnittelukortti; elokuvateatteri|elokuvateatterin sali|leffateatteri; hissi; lentokone|lentokoneen kuulutusjärjestelmä; bussi|linja-auto; juna|metro|raitiovaunu|ratikka; laiva|vene; ambulanssi|poliisiauto|paloauto|hälytysajoneuvo; jäätelöauto; moottoripyörä|mopo|harrikka;
keskusradio|kuulutuslaite|kuulutusjärjestelmä|koulun keskusradio; monitori|tietokoneen näyttö|näyttö|pelinäyttö; projektori|videotykki; pelikone|kolikkopeli|flipperi|pelihallikone|arcade|arcadepeli; hedelmäpeli|kolikkoautomaatti|raha-automaatti|rahapelikone; jukeboksi|jukebox|levyautomaatti; karaokelaite|karaokekone|karaokemikki|karaokemikrofoni; mikrofoni jossa kaiutin|bluetooth-mikrofoni;
diktafoni|sanelukone|nauhuri|sanelin; kasettisoitin|kasettinauhuri|kasettimankka|kelanauhuri; mp3-soitin|ipod|walkman|korvalappustereot; dvd-soitin|matka-dvd|kannettava dvd-soitin; videokamera|kamera|valvontakamera|ovikamera|riistakamera|ring-ovikello|gopro; drooni|kauko-ohjattava auto|kauko-ohjattava|radio-ohjattava auto; kuntopyörä|juoksumatto|kuntolaite|crosstrainer|soutulaite;
jääkaappi|pakastin|älyjääkaappi|jääkaapin ovihälytin; uuni|liesi|induktioliesi; kahvinkeitin|kahviautomaatti|vedenkeitin; munakello|ajastin|keittiöajastin; leipäkone|riisinkeitin|airfryer|yleiskone; vaaka|puhuva vaaka|henkilövaaka; verenpainemittari|kuumemittari|digitaalinen kuumemittari; defibrillaattori|sydäniskuri|sydänmonitori|sairaalalaite;
pankkiautomaatti|maksupääte|otto-automaatti|korttimaksupääte; kassakone|kaupan kassa|itsepalvelukassa|kassa; lippuautomaatti|parkkiautomaatti|pullonpalautusautomaatti|juoma-automaatti|automaatti|myyntiautomaatti; liikennevalot|liikennevalo|suojatien painike|suojatie; väestöhälytin|sireeni|hälytyssireeni; stadion|jäähalli|urheiluhalli|areena; kauppa|kauppakeskus|tavaratalo|kaupan katto;
kirkko|kirkon äänentoisto|seurakuntasali; rautatieasema|juna-asema|lentokenttä|metroasema|asema; konserttilava|lava|lavamonitori|pa|pa-järjestelmä|äänentoistojärjestelmä|äänentoisto; subwoofer|subbari|bassokaiutin; dj-pöytä|disko|yökerho|baari|klubi; luokkahuone|älytaulu|smartboard|luokka|auditorio; kokoushuone|kokouslaite|kokouskaiutin|konferenssipuhelin;
kuulokkeet pelikuulokkeet|headset|pelikuulokkeet|gaming-kuulokkeet|sankakuulokkeet|vastamelukuulokkeet; vr-lasit|virtuaalilasit|vr-kypärä|meta quest; aurinkolasit joissa kaiutin|älylasit; kypärä|pyöräilykypärä|moottoripyöräkypärä|kypäräpuhelin; pipo jossa kuulokkeet|musiikkipipo|kuulokepipo; tyyny jossa kaiutin|kaiutintyyny; lamppu jossa kaiutin|älylamppu|kaiutinvalaisin|valaisin;
suihkukaiutin|suihkuradio|kylpyhuonekaiutin; poreallas|poreamme|palju|kylpytynnyri; sauna|saunan kaiutin; babysitteri|vauvan keinu|mobile|vauvan mobile|unikone|unilelu|unikaveri; lelupiano|lelupuhelin|leikkipuhelin; äänikirja|soiva kirja|laulukirja nappulalla|laulukirja; big mouth billy bass|laulava kala|tanssiva joulupukki|laulava joulupukki;
joulukoriste|joulukuusen soiva koriste|jouluvalot soivat|joulukylä; kaukosäädin|puheohjattu kaukosäädin|ohjain|peliohjain|playstation-ohjain|wii-ohjain; autohälytin|auton hälytin|auton avain|peruutustutka|parkkitutka|tutka; kaivinkone|traktori|rekka|rekka-auto|kuorma-auto|puimuri|trukki; asuntoauto|asuntovaunu|limusiini|taksi|sähköauto;
polkupyörä|sähköpotkulauta|sähköpyörä|potkulauta|tasapainolauta; golfkärry|mönkijä|moottorikelkka|ruohonleikkuri|robottiruohonleikkuri; termostaatti|ilmastointilaite|ilmalämpöpumppu; pager|hakulaite|piippari|kaulahakulaite; geigermittari|metallinpaljastin|sykemittari|yleismittari; puhuva kello|kaappikello|seinäkello|kukkuukello|käkikello; laskin|puhuva laskin|kielenkääntäjä|kääntäjä|käännöslaite;
metronomi|digitaalinen metronomi|viritysmittari; sampleri|rumpukone|sähkörummut|sähköurut|urut|leslie|hammond; theremin|stylofoni|omnichord|otamatone; gramofoni|radiovastaanotin|putkiradio|vanha radio|stereokaappi|radiogramofoni; huvipuistolaite|karuselli|vuoristorata|kummitusjuna|huvipuisto; museo-opas laite|audio-opas|ääniopas|infotaulu|infopiste;
uimahalli|kuntosali|jumppasali|liikuntasali|koulu; satelliittipuhelin|satelliittipuhelin|autopuhelin|puhelinkoppi|porttipuhelin|puhelinvastaaja; turvapuhelin|turvaranneke|hätäpuhelin|hätänappi; pianomatto|tanssimatto|lattiapiano; partykaiutin|bilekaiutin|juhlakaiutin|vedenpitävä kaiutin; äänitorvi|torvi|ilmatorvi; digikehys|digitaalinen valokuvakehys|valokuvakehys;
mainostaulu|mainosnäyttö|valomainos; retkikaiutin|rantaradio|aurinkokennoradio|kampiradio|veivattava radio; lukulaite|e-kirjan lukulaite|äänikirjasoitin|daisy-soitin;
""")

q("kilisee", "Nimeä esine, joka kilisee, helisee tai kalisee", """
kello|kellot|kirkonkello|käsikello; avaimet|avainnippu|avain|avainrengas; lasi|lasit|juomalasi|lasien kilistys; kulkunen|kulkuset|tiuku|tiu'ut|aisakello; kolikot|kolikko|raha|rahat|pikkuraha|hiluraha|hilut|pennit|eurot; viinilasi|kuohuviinilasi|samppanjalasi|viinilasit|skumppalasi|kristallilasi; ovikello; lusikka|lusikat|teelusikka; triangeli; pullo|pullot|lasipullo|tyhjät pullot|pullokassi;
haarukka|aterimet|ruokailuvälineet|haarukat; tamburiini|tampuriini; marakassit|marakassi; helistin|vauvan helistin; ketju|ketjut|kettinki|metalliketju; korut|koru|rannekoru|rannerengas|kaulakoru|rannekorut|rannerenkaat; tuulikello|tuulikellot; lehmänkello|lehmän kello; kahvikuppi|kuppi|kupit|kahvikupit|teekuppi|posliinikuppi; astiat|tiskit|astia|posliini|posliiniastiat; lautanen|lautaset;
kattila|kattilat|kattilankansi|kattilan kansi; kissan kello|kissan kulkunen|kissan panta|kissan kaulapanta; koiran panta|koiran nimilaatta|nimilaatta|koiran ketju; joulukoristeet|joulukello|joulupallo|joulukoriste|joulukuusen koriste; korvakorut|korvakoru|korvikset|renkaat; kristallikruunu|kattokruunu|kristallit; polkupyörän kello|pyörän kello|fillarin kello|soittokello;
säästöpossu|säästölipas|kolikkopurkki|kolikkopussi; kukkaro|rahapussi|lompakko; naulapurkki|naulat|naula|ruuvit|ruuvi|mutterit|nauloja purkissa; jääpalat|jääpala|jäät lasissa|jääkuutiot; symbaali|symbaalit|sormisymbaalit; veitsi|veitset|veitsisarja; haarniska|panssari|rintapanssari|rautapaita|ritarin haarniska; tölkki|tölkit|tyhjä tölkki|limsatölkki|tölkkipussi;
lasinsirut|lasinsirpale|sirpaleet|rikkoutunut lasi|lasinpalaset; kannukset|kannus|saappaankannukset; käsiraudat|käsirauta|kahleet|jalkaraudat|kahle; mitalit|mitali|kunniamerkit; vyö|vyönsolki|solki|niittivyö|ketjuvyö; hopeat|hopealusikat|hopea-astiat|pöytähopeat; kuulat|kuula|marmorikuulat|lasikuula|metallikuula; vispilä|kauha|soppakauha|metallikauha;
työkalut|työkalupakki|työkalulaatikko|jakoavain|hylsysarja|hylsyt; metalliputki|putki|rautaputki|metallitanko|rautakanki; vasara|moukari|alasin; nuppineula|neula|nuppineulat; lääkepurkki|pilleripurkki|pillerit|vitamiinipurkki; pastillirasia|pastillipurkki|tic tac|tic tac -rasia|karkkirasia; sadeputki|sadekeppi; rytmimuna|rytmimunat|shaker|cabasa; kellopeli|metallofoni|vibrafoni|putkikellot;
ksylofoni|marimba|celesta; gongi|äänimalja; kastanjetit|kastanjetti; tanssijan huivi|napatanssihuivi|vatsatanssihuivi|helisevä huivi|vatsatanssivyö|kolikkohuivi; nilkkakoru|varvassormus|sormus|sormukset|nilkkaketju; hammasmuki|hammasharjamuki|muki|emalimuki|peltimuki; kannu|lasikannu|peltikannu|maitotonkka|tonkka; ämpäri|sanko|peltiämpäri|peltisanko; peltipurkki|purkki|peltirasia|purkit;
ostoskärry|ostoskärryt|kärryt; lukko|munalukko|riippulukko|ketjulukko|lukot; polkupyörän ketju|pyörän ketju|ketjut pyörän|pyörä; auton lumiketjut|lumiketjut|lumiketju; ankkuri|ankkuriketju|ankkurikettinki; lipputanko|lipputangon naru|lipputangon köysi|maston vaijeri; keinu|keinun ketjut|riippukeinu; portti|rautaportti|metalliportti; hevosen valjaat|valjaat|suitset|kuolaimet|kuolain|länget;
reki|joulupukin reki|poro|poron kello|rekikello; juomatarjotin|tarjotin|lasitarjotin; coctailshaker|cocktailshaker|shakeri; ikkuna|ikkunalasi|helisevä ikkuna; peili|lasivitriini|vitriini|astiakaappi; lamppu|hehkulamppu|rikkinäinen hehkulamppu|lampunvarjostin; herätyskello|seinäkello|kaappikello|herätys; puhelin|vanha puhelin|lankapuhelin;
pyykkinaru|pyykkipojat|henkari|henkarit|vaatehenkari|metallihenkari; verhorenkaat|verhorengas|sälekaihtimet|kaihtimet|suihkuverhon renkaat; helminauha|helmet|helmi|helmiverho; noppa|nopat|noppapurkki|yatzy-kuppi; dominopalikat|domino|shakkinappulat|mahjong-tiilet|pelimerkit|pokerimerkit|pelinappulat; legot|lego|palikat|legolaatikko;
pähkinät|pähkinä|kuivatut herneet|herneet|herneet purkissa|riisipurkki|makaronit; simpukat|simpukka|simpukankuoret|simpukkakoru; luut|luuranko|luu|hampaat|kalisevat hampaat; tekohampaat|hampaiden kalina; kepit|keppi|rumpukapulat|kapulat|puupalikat; syömäpuikot|puikot|neulepuikot|sukkapuikot|kutimet; roskapussi|roskis|roskapönttö|roskakori|pullonkeräysastia;
pullonpalautus|pullokori|kaljakori|juomakori|olutkori; hylsy|patruunat|luodit|patruunavyö|patruuna|ammukset; miekka|miekat|miekan huotra|sapeli; tuoppi|oluttuoppi|kaljatuoppi|kolpakko; snapsilasi|shottilasi|konjakkilasi|cocktaillasi; maljakko|vaasi|lasimaljakko; pannu|paistinpannu|paistinpannut|uunipelti|pellit|pelti; teekannu|kahvipannu|sokeriastia|kermakko;
termospullo|termari|juomapullo|metallinen juomapullo; hiusneula|hiuspinni|hakaneula|hakaneulat|klemmari|klemmarit|nitojan niitit; sakset|pihdit|pinsetit|kirurgin välineet; saranat|sarana|salpa|ikkunan haka|haka|ovenkahva; magneetti|metallinpala|romumetalli|metalliromu|romu|romukuorma; ketjukoru|kaulaketju|kultaketju|rannekello|kellon ranneke|hihanappi;
peltikatto|räystäs|vesikouru|jääpuikko|jääpuikot|jää; hopeakulho|kulho|metallikulho|teräskulho|kuparikattila; kello kaulassa|lampaan kello|vuohen kello|pukin kello; kissanlelu|kulkuspallo|lemmikin lelu; tonttulakki|narrin hattu|narrinhattu|ilveilijän hattu|tonttulakin kulkunen; avainkaulanauha|avaimenperä|karabiini|sulkurengas; kuntosalin painot|käsipainot|painot|levypainot|levytanko|painolevyt;
ritarikilpi|kilpi|ketjuhaarniska; kaleidoskooppi|pullonkorkki|pullonkorkit|korkit|kruununkorkit;
""")

q("narisee", "Nimeä asia, joka narisee, vinkuu tai kitisee", """
ovi|vanha ovi|ovet|ulko-ovi; lattia|puulattia|lattialauta|lattialaudat|vanha lattia|parketti; sänky|vanha sänky|sängynjouset|sängynpohja|sänkyrunko|jousipatja|kerrossänky; sarana|saranat|oven saranat; portaat|puuportaat|raput|rappuset|porras|vanhat portaat; tuoli|keinutuoli|puutuoli|toimistotuoli|vanha tuoli|työtuoli|nojatuoli; keinu|puutarhakeinu|pihakeinu|riippukeinu|kiikku;
kengät|kenkä|uudet kengät|nahkakengät|saappaat|lenkkarit; lumi|pakkaslumi|lumi kenkien alla|hanki|pakkanen; jarrut|jarru|auton jarrut|polkupyörän jarrut; polkupyörä|pyörä|fillari|polkimet|pyörän ketjut|ketjut|ruosteinen pyörä|pyörän polkimet; koira|koiranpentu|pentu|hauva; lelu|vinkulelu|koiran lelu|koiranlelu|pehmolelu|vinkulelut|kumiankka; hiiri|rotta|hiiret;
viulu|aloittelijan viulu|viulunsoitto; portti|rautaportti|vanha portti; ikkuna|ikkunan sarana|ikkunanpoka; puu|puut|männyt|puu tuulessa|oksa|puun oksat|kelopuu; liitu|liitu taululla|liitu liitutaululla|liitutaulu|kynnet liitutaululla|kynnet; tuuli|myrsky|viima|tuuli nurkissa; vauva|lapsi|lapset|itkevä vauva|kitisevä lapsi|väsynyt lapsi;
mummo|vanhus|akka|nariseva akka|ukko|vaari|pappa|vanha ihminen; polvet|polvi|nivelet|nivel|luut|selkä; laituri|puulaituri|venelaituri; vene|puuvene|airot|airo|hankaimet|laiva|purjelaiva|purjevene; renkaat|auton renkaat|rengas|sutivat renkaat; auto|vanha auto|jousitus|iskunvaimentimet; ilmapallo|ilmapallot|ilmapallon hinkkaaminen; laatikko|vetolaatikko|lipaston laatikko;
kaappi|kaapinovi|vaatekaappi|kaapin ovi; köysi|kiristetty köysi|naru|riippumatto; silta|riippusilta|puusilta; mikrofoni|mikki|kaiutin|mikin kierto|kuulolaite; juna|metro|raitiovaunu|ratikka|junan jarrut|kiskot|ratikan kiskot; talo|vanha talo|hirsitalo|kummitustalo|mökki|puutalo|seinät|hirret; sohva|nahkasohva|vanha sohva; pöytä|puupöytä; lattialankku|lankku|lauta|laudat|parru; hissi|vanha hissi;
tuulimylly|mylly|vesiratas|vesimylly; kottikärryt|kottikärry|kärryt|kärry|ostoskärry|ostoskärryt|kauppakärry; lastenvaunut|vaunut|rattaat|vaununpyörä|lastenrattaat|rullatuoli|pyörätuoli; hamsteripyörä|hamsteri|marsu|hamsterin juoksupyörä|marsut; possu|sika|porsas; lokki|lintu|linnunpoikanen|naakka|varis; ääni|vanha ääni|käheä ääni|laulaja|huono laulaja;
hengitys|astma|astmaatikko|keuhkot|hengitystiet|nenä|tukkoinen nenä; korvat|korva|tinnitus; kuorsaus|kuorsaaja; vatsa|maha|suolisto; vesihana|hana|vanha hana|vesiputki|putket|putki; patteri|lämpöpatteri|termostaatti; pesukone|kuivausrumpu|pyykkikone|kuivuri; tuuletin|pöytätuuletin|ilmanvaihto|ilmastointi|kattotuuletin; imuri|tietokone|tulostin|tietokoneen tuuletin;
hammaslääkärin pora|pora|porakone; vesipannu|vihellyspannu|teepannu|pannu; pilli|huilu|nokkahuilu|klarinetti|säkkipilli; ovenkahva|kahva|ripa|lukko|avain|avain lukossa; vessan ovi|saunan ovi|liukuovi|autotallin ovi|autotallin ovet|nosto-ovi; auton ovi|auton luukku|konepelti|tavaratila|takaluukku; hihna|tuulettimen hihna|laturin hihna|auton hihna|laakeri|laakerit;
ohjauspyörä|ratti|poljin|kytkin|polkimet auton; tuulilasinpyyhkijät|pyyhkijät|pyyhkijänsulat|pyyhin|lasinpyyhkijät; lasi|märkä lasi|lasin reuna|ikkunanpesu|puhdas lasi|ikkunan pesu; styroksi|styrox|solumuovi; muovi|kumi|kumisaappaat|kumihanskat; tussi|tussi taululla|huopakynä|kynä; haarukka|haarukka lautasella|veitsi|veitsi lautasella|lautanen; sahat|saha|käsisaha;
sakset|ruosteiset sakset|puutarhasakset; pumppu|kaivon pumppu|käsipumppu|polkupyörän pumppu; kaivo|kaivon kansi|kaivon vintturi|vintturi; kela|vinssi|onkikela|virveli; tikkaat|tikapuut|kattotikkaat; katto|kattohirret|peltikatto|parveke|parvekkeen ovi; terassi|terassin lauta|terassilauta|kuisti; ullakko|vintti|ullakon ovi|kellarin ovi|kellari|luukku; aita|puuaita|aidan portti|veräjä;
arkku|aarrearkku|kirstu|arkun kansi|ruumisarkku; leikkikenttä|liukumäki|karuselli|keinulauta|leikkipuisto; trampoliini|trampoliinin jouset; kiipeilyteline|rekki|telineet; sukset|suksi|sauvat|suksisauva|kelkka|reki|pulkka; luistimet|luistin|jää|järven jää; matkalaukku|matkalaukun pyörät|laukun pyörät|vetolaukku; nahkatakki|nahkahousut|nahka|nahkavyö; satula|ratsastussatula|valjaat;
reppu|rinkka|kori|pajukori|korituoli|rottinkituoli; rautasänky|rautakehikko|runko|metalli|ruosteinen metalli|ruoste; ruosteinen naula|naula|ruuvi|pultti|mutteri; heteka|varavuode|vuodesohva|sohvasänky|divaani; penkki|puistonpenkki|kirkonpenkki; delfiini|orava|lepakko|marakatti; kissa|kissanpentu|kollikissa; hyttynen|itikka|sirkka|heinäsirkka; hevonen|vasikka|karitsa|varsa;
naapuri|vaimo|mies|sisko|pikkusisko|pikkuveli|veli|äiti; teini|murrosikäinen|teini-ikäinen|oppilas; asiakas|valittaja|työkaveri|pomo|opettaja; radio|vanha radio|levysoitin|vinyylilevy|kasetti; haitari|hanuri|harmonikka|kontrabasso|sello|soitin; roskiksen kansi|roska-astian kansi|roskis|postilaatikko; grilli|uuninluukku|uunin luukku|takan luukku|kamiina;
pianojakkara|piano|pianon pedaali|soittotuoli; teltta|telttakeppi|telttakepit|purje|masto|lipputanko; nosturi|kaivinkone|traktori|vaunu|vankkurit|hevoskärryt; hirsipuu|hirsipuun köysi|korppi|kyltti|kyltti tuulessa; hampaat|narskuvat hampaat|hampaiden narskutus|leuat|leuka; moottori|kone|koneisto|ratas|rattaat koneen|hammasratas|akseli; jumppapallo|kuntopyörä|kuntolaite|soutulaite;
vispilä|suihkuverho|suihku|kylpyamme|amme; lasten kolmipyörä|kolmipyörä|potkulauta|rullaluistimet|skeittilauta; henkari|naulakko|pyykkiteline|pyykkinaru; juusto|halloumi|halloumijuusto; tennarit parketilla|sisäpelikengät|kengät liikuntasalissa;
""")
q("kauhu", "Nimeä ääni, jonka voi kuulla kauhuelokuvassa", """
kirkuna|kirkaisu|huuto|kiljunta|huutaminen|kiljaisu|naisen kirkuna|kiljuminen|kirkuminen; oven narina|narina|narahdus|ovi narisee|nariseva ovi|narisee; askeleet|askel|askelten ääni|askeleiden ääni|kävely|lähestyvät askeleet; ukkonen|jyrinä|ukkosen jyrinä|salama|jyrähdys|ukonilma; tuuli|tuulen ujellus|ujellus|tuulen humina|humina|tuulen ulvonta|viima; moottorisaha|sahan ääni|saha;
suden ulvonta|ulvonta|ulvominen|susi|ihmissuden ulvonta; hengitys|raskas hengitys|huohotus|läähätys|huohottaminen|korina; kolina|kolahdus|kopina|kolinat; koputus|koputus oveen|kolkutus|kolkuttaminen|naputus|koputtaminen; nauru|ilkeä nauru|pahan nauru|hullun nauru|klovnin nauru|noidan nauru|käkätys|kikatus|räkänauru; kuiskaus|kuiskaaminen|kuiskinta|kuiskiminen|kuiskaukset;
puhelin|puhelimen soitto|puhelimen pirinä|puhelin soi; sydämen syke|sydämenlyönnit|sydämen lyönti|syke|sydän|sydämen tykytys; aseen laukaus|laukaus|ase|pistooli|ampuminen|pyssy|laukaukset; portaiden narina|portaat|lattian narina|lattia|lattialaudan narina|porras; itku|lapsen itku|vauvan itku|itkeminen|nyyhkytys|vauva;
pianomusiikki|piano|pianon soitto|pelottava musiikki|musiikki|jännitysmusiikki|taustamusiikki; viulu|viulut|viulun vingunta|viulun kirskunta|jouset; sade|sateen ropina|ropina|kaatosade; örinä|öriseminen|zombin örinä|zombi|murina|murahdus|muriseminen; karjunta|karjaisu|karjahdus|hirviön karjunta|hirviö|karjuminen; ovikello|ovikellon soitto;
kellon tikitys|tikitys|kello|kellonlyönti|kellon lyönti|kaappikello; lasin rikkoutuminen|lasin särkyminen|ikkunan rikkoutuminen|helinä|lasin helinä|lasi; ovi paiskautuu|oven pamahdus|oven paiskautuminen|pamahdus|paukahdus|paukaus|ovi pamahtaa kiinni; tippuva vesi|veden tippuminen|tipahtelu|vesipisara|tippuminen|vesihana|pisara|tipat;
ketjujen kalina|ketjut|kahleiden kalina|kalina|kahleet|kettingin kalina; rapina|rapistelu|rapsutus|raapiminen|raapiva ääni|kynsien raapiminen|seinän raapiminen|rahina; soittorasia|soittorasian musiikki; lapsen laulu|lapsen nauru|lastenlaulu|lapset laulaa|lapsen ääni|lasten nauru|lasten laulu; pöllö|pöllön huhuilu|huhuilu|pöllön huuto; korppi|variksen raakunta|raakunta|korpin raakunta|varis|linnut;
kissa|kissan sähinä|sähinä|kissan naukuminen|naukuminen|kissan maukuminen; koira|koiran haukunta|haukunta|koiran murina|haukku; kirkonkello|kirkonkellot|kumahdus|kellot; urkumusiikki|urut|urkujen soitto; veitsi|veitsen ääni|veitsen teroitus|puukon isku|veitsen kirskunta|isku|puukotus; auton käynnistysääni|auto ei käynnisty|auto|auton moottori|moottori|käynnistysääni;
auton jarrutus|renkaiden vinkuna|jarrutus|kolari|törmäys; sireeni|poliisiauto|poliisin sireeni|ambulanssi|hälytys; narskunta|soran rahina|lehtien rapina|lehtien kahina|kahina|oksan katkeaminen|oksa|risahdus|risahtaa|oksan risahdus|risun katkeaminen; radion kohina|kohina|television kohina|tv:n kohina|radio|valkoinen kohina|suhina; hiljaisuus|täysi hiljaisuus;
hiirten rapina|rotat|rotta|rottien vikinä|vikinä|hiiri|vinkuna|vinkuminen; lepakko|lepakoiden siipien ääni|siipien havina|havina|siipien lepatus|lepatus; käärmeen sihinä|sihinä|käärme|sihahdus; luiden naksuminen|luun murtuminen|luiden rusahdus|rusahdus|rusahtaa|niskojen naksahdus|naksahdus|raksahdus;
pureskelu|syöminen|maiskutus|mässytys|lihan repeytyminen|repeäminen|veren roiskuminen|roiskahdus|veri|läts; kuristusääni|kurlutus|kuristaminen|koriseminen|kakominen|yökkäys|oksentaminen; aavemainen ääni|haamu|aaveen ulina|ulina|haamun ulina|aave|kummitus|uliseminen; valitus|voihkinta|valittaminen|vaikerrus|vaikerointi|vaikertaminen|ähkinä|ähkiminen; laulu|hyräily|naisen laulu|hyräileminen;
rukous|latinankielinen loitsu|loitsu|manaus|manaaminen|riivatun puhe|demonin ääni|demoni|paholaisen ääni; matala ääni|möreä ääni|jylinä|bassoääni|jytinä|tumma ääni; korkea ääni|kimeä ääni|kirskunta|kirskuva ääni|vihlova ääni; sähkön rätinä|rätinä|lampun räpsyminen|sirinä|sähkökatko|räpsyntä|surina; hissin ääni|hissi; auton torvi|tööttäys|töötti; juna|junan pilli|junan ääni;
kaivaminen|lapio|haudan kaivaminen|lapion ääni; arkun kansi|arkku|arkun narina; portin narina|portti|saranat|saranan narina|saranoiden narina; keinun narina|keinu|keinutuoli|keinutuolin narina; laatikon aukaisu|laatikko|avaimen kääntyminen|avain|lukko|lukon naksahdus|avaimet; kahvan rämpytys|ovenkahva|ovenkahvan kääntyminen|rämpytys|ripa;
putoaminen|esineen putoaminen|kaatuminen|tömähdys|tömähtää|jysähdys|astian putoaminen; juoksu|juoksuaskeleet|juoksevat askeleet|juokseminen|juoksuaskelet; hiipiminen|hiippailu|laahustus|laahaava askel|laahustava askel|laahaus|raahaus|raahaaminen; hyönteisten surina|kärpäset|kärpäsen surina|kärpänen|hämähäkki|torakat; apua|avunhuuto|avunpyyntö|help|apua-huuto;
ei|älä|nimen kutsuminen|nimen huutaminen|nimen kuiskaus; puhe|epäselvä puhe|muminä|mumina|supina|mutina|ääniä päässä|äänet|supatus; olen täällä|puhelinääni|soittajan ääni|puhelinsoitto|hengitys puhelimessa; räjähdys|poksahdus; tuli|tulen rätinä|liekit|roihu; aallot|meri|meren kohina|uiminen|loiske|loiskahdus|hain musiikki|hai|tappajahain musiikki; kuplinta|kuplat|suon pulputus|pulputus;
huokaus|huokaisu|henkäys|henkäisy|haukkominen; aivastus|yskä|yskiminen|aivastaminen; vihellys|viheltely|viheltäminen; taputus|käsien taputus|taputtaminen|läimäys|lyönti|läimäytys; naula|vasara|vasaran isku|hakkaaminen|kirveen isku|kirves|hakkaus; pora|porakone|porakoneen ääni; lentokone|helikopteri|ufo|ufon ääni|avaruusolio; herätyskello|hälytin|palohälytin|varashälytin|hälytysääni;
tietokone|näppäimistö|näppäily|viestin ääni|viesti|kännykän värinä|värinä; kamera|kameran räpsähdys|kameran suljin|räpsähdys; nukke|puhuva nukke|puhuva lelu|lelu|nuken puhe|lelun ääni|chucky; klovni|sirkusmusiikki|karusellin musiikki|sirkus|tivolimusiikki; ilmapallon poksahdus|ilmapallo; dramaattinen ääni|jumpscare|säikäytysääni|säikäytys|säikähdysääni|bööh|böö|pöö;
kellopeli|kulkunen|tuulikello|pieni kello; torvi|torvet|rummut|rumpu|rummutus|basso; heinäsirkka|sirkat|sirkka|sirinä yöllä; sammakko|kurnutus|sammakon kurnutus; lehmä|hevonen|hevosen hirnunta|hirnunta|sika|lammas|possun röhkinä|röhkinä; ikkuna|ikkunan paukkuminen|ikkunaluukku|ikkunaluukkujen pauke|pauke|paukkuminen; seinän koputus|kolina ullakolta|ullakon äänet|vintin kolina;
höyry|putkien kolina|putket|putkiston ääni; hampaiden kalina|hampaiden narskutus|hampaat|narskutus; vedenalainen ääni|kylpyamme|suihku|suihkun ääni|psykon suihkukohtaus; ki ki ki ma ma ma|halloween-musiikki|halloweenin tunnari|psykon musiikki|manaajan musiikki; sakset|saksien ääni|metallin kirskunta|metalliääni|metallin raapiminen|kynnet liitutaululla;
teippi|vetoketju|vetoketjun ääni|ruumispussi|ruumiin raahaaminen|ruumis; nieleminen|nielaisu|nielaus|kurkku; popcornin rouske|katsojien kiljunta|yleisön kiljunta|katsojan kiljaisu; kauhunhuuto|hätähuuto|tuskanhuuto|parahdus|parkaisu|parkuminen|rääkäisy|rääkyminen; moottoripyörä|moottorivene|generaattori; liitu|tuolin raahaaminen|tuoli|huonekalujen siirtyminen|huonekalu liikkuu|raapaisu;
tulitikku|tulitikun raapaisu|sytytin;
""")

q("kouluaani", "Nimeä ääni, jonka kuulee koulussa", """
koulun kello|kello|kellon soitto|kellon pirinä|pirinä|välituntikello|kellon ääni; puhe|juttelu|höpötys|puheensorina|jutteleminen|puhuminen|hälinä|sorina|lörpöttely; huuto|huutaminen|kiljunta|kirkuna|kiljuminen|lasten huuto|huudot; opettajan ääni|opettajan puhe|opettaja|ope|opettajan huuto|opetus|opettajan puhuminen; nauru|naureskelu|kikatus|hihitys|nauraminen;
keskusradio|kuulutus|kuulutukset|rehtorin kuulutus|aamunavaus|päivänavaus; tuolien kolina|tuolin raahaus|tuolin kirskunta|tuolit|kolina|tuolin siirtäminen|tuolien raahaus; askeleet|juoksuaskeleet|juoksu|juokseminen|askel|askelten ääni|kävely; hyss|hys|shh|hiljaa|hiljaisuuspyyntö|ole hiljaa|olkaa hiljaa|hyssytys|hyssyttely;
laulu|laulaminen|musiikkitunnin laulu|kuoro|suvivirsi|kuorolaulu|yhteislaulu; oven paiskaus|ovi|ovien pauke|oven pamaus|oven sulkeminen|oven narina|ovien kolina; pallon pomputus|pallon pomppu|pallo|koripallo|pallon ääni|jalkapallo|koripallon pomppiminen; kynän rapina|kynän ääni|kynä|kirjoittaminen|kynien rapina|rapina|kynän naputus|kynän naksutus|naputus;
pilli|vihellyspilli|liikunnanopettajan pilli|pillin vihellys|vihellys; pianon soitto|piano|musiikki|soitto|musiikkitunti|soittaminen|musiikkiluokan äänet; rummut|rumpujen soitto|rumpu|rummutus; nokkahuilu|nokkahuilun soitto|huilu; kännykän soittoääni|kännykkä|puhelin|puhelimen pirinä|puhelimen soitto|viestiääni|piippaus|puhelimen piippaus|viestin ääni;
lautasten kilinä|kilinä|aterinten kilinä|ruokalan äänet|lautaset|aterimet|ruokalan kolina|haarukan kilinä|astioiden kilinä|ruokala; sivujen rapina|kirjan sivut|paperin rapina|kirjan sivujen kääntäminen|paperi|kirja|sivun kääntö|paperin rypistys; liitu|liidun kirskunta|liidun ääni|liitu taululla|taulu|kirskunta|tussin vinkuna;
palohälytys|palokello|palohälytin|hälytys|poistumisharjoitus|paloharjoitus; reppujen vetoketjut|vetoketju|repun vetoketju|reppu|repun sulkeminen|repun heitto; itku|itkeminen|nyyhkytys; kuiskaus|kuiskaaminen|kuiskuttelu|supina|supattelu|kuiskiminen|supatus; yskä|yskiminen|yskähdys|köhä; aivastus|niistäminen|niiskutus|aivastaminen|niistäminen nenän|nenän niisto;
kuorsaus|haukotus|oppilaan kuorsaus|haukottelu; vessanhuuhtelu|vessan veto|vessanpönttö|vessa|vessan vetäminen; käsienkuivain|vesihana|hana|käsipyyhe; näppäimistön naputus|näppäimistö|tietokone|tietokoneen ääni|hiiren klikkaus|klikkaus|näppäily|läppäri; tulostin|kopiokone|tulostimen ääni|kopiokoneen ääni; kaapin ovi|lokero|lokeron ovi|kaappi|lokeron paiskaus|kaapin kolina|lukko|lukkojen kolina;
taputus|aplodit|taputtaminen|käsien taputus; pulpetin kansi|pulpetti|pulpetin kolina|pöytä|pulpetin naputus|pöydän hakkaaminen; saha|vasara|teknisten töiden koneet|veistoluokan koneet|sirkkeli|pora|sahaaminen|hiomakone|vasarointi|puutyöluokka|käsityöluokka; ompelukone|ompelukoneen surina|ompelukoneen ääni|surina;
video|opetusvideo|elokuva|youtube|dokumentti|videon ääni|kuuntelu|englannin kuuntelu|kuullun ymmärtäminen; tikitys|kellon tikitys|seinäkello; ilmastointi|ilmanvaihto|ilmastoinnin humina|humina|tuuletin|kohina; piereskely|pieru|pierun ääni|röyhtäys|röyhtäily; purkka|purkan jauhaminen|purkan syöminen|maiskutus|maiskuttelu; kiroilu|kiroileminen|kirosana|haukkuminen|kirosanat;
riitely|riita|tappelu|väittely|kiusaaminen; hurraus|hurraaminen|kannustus|kannustaminen|jee; auto|koulubussi|koulubussin ääni|taksi|koulutaksi|autot|bussi; mopo|mopon ääni|skootteri|mopoauto|mopon pärinä; polkupyörä|pyörän kello|polkupyörän kello|potkulauta; linnunlaulu|linnut|lokki|varis|lokit; sade|sateen ropina|sade ikkunaan|tuuli;
laskeminen|kymppileikki|kirkonrotta|välituntileikki|piilosilla|hippa|leikkiminen|leikkien äänet; hyppynaru|hyppynarun ääni|hyppiminen|pomppiminen; keinu|keinun narina|narina|keinun kirskunta; lumipallo|lumen narina|lumi|luistelu|luistimet|lätkä|maila|jääkiekko; sulkapallo|pingis|pingispallo|pingispallon ääni|sähly|sählymaila|mailojen kolina|pesäpallo;
kengänpohjien vinkuna|kenkien vinkuna|kengät|sisäpelikenkien vinkuna|vinkuna|kenkien narina; nimenhuuto|nimien luettelu|läsnä|täällä|paikalla|nimen huutaminen; vastaus|vastaaminen|viittaaminen|kysymys|kysyminen; ääneen lukeminen|lukeminen|lukeminen ääneen|esitelmä|esitelmän pitäminen|esitys; hyvää huomenta|huomenta|tervehdys|moi|terve|hyvää päivää; hiljaisuus|täysi hiljaisuus|hiljaisuus kokeessa;
rehtori|rehtorin puhe|puhe juhlassa; siivouskone|siivoojan kone|siivooja|imuri|siivoojan imuri|lattianpesukone; avaimet|avainten kilinä|vahtimestari|avainnippu|talonmies; terotin|kynänteroitin|kynän teroitus|teroitin|kynän terottaminen; penaali|penaalin vetoketju|penaalin putoaminen|kynän putoaminen|penaalin ääni|viivotin|viivoittimen räpsyttäminen|viivoitin;
nitoja|rei'itin|nitojan ääni|paperisilppuri; teippi|sakset|saksien ääni|leikkaaminen|teipin repiminen; kitara|kitaran soitto|ukulele|ukulelen soitto; ksylofoni|triangeli|kellopeli|marakassit|tamburiini|djembe|soittimet|kazoo; viulu|orkesteri|koulun bändi|bändi|bändikerho; mikrofoni|mikrofonin kierto|mikrofonin vinkuminen|kaiutin|kaiutinten rätinä;
kaiku|liikuntasalin kaiku|jumppasalin äänet|liikuntasali|liikuntatunti|jumppatunti; jytinä|tömistys|tömistely|jalkojen tömistys|portaiden ryminä|ryminä|ryntäys; koputus|koputus oveen|koputtaminen; valitus|valittaminen|marina|mutina|vikinä|huokaus|huokailu|mumina; kuminauhan napsahdus|napsutus|sormien napsuttelu|napsahdus|rystysten naksuttelu|naksutus|sormien naksautus;
dataprojektori|projektori|tykki|videotykki|projektorin humina; mikroaaltouuni|kahvinkeitin|opettajainhuoneen kahvinkeitin|jääkaappi; tiskikone|keittiön äänet|keittäjä|keittiökoneet|tarjotin|tarjottimien kolina|roskakori; lasin särkyminen|lasin rikkoutuminen|ikkunan särkyminen|vesilasi; räjähdys|kemian tunnin poksahdus|kaasupoltin|bunsen-lamppu|poksahdus|kemian koe;
mölinä|möly|melu|meteli|metakka|mekkala|hälly|metelöinti; ilmapallon poksahdus|vappupilli|penkkaritorvi|penkkarit|abien huuto|torvi|vuvuzela; tanssiaskeleet|vanhojen tanssit|tanssi|disko|koulun disko; joululaulut|joulujuhla|tiernapojat|maamme-laulu|maamme; eläinten äänet|koira|koiran haukunta|apina|apinointi|matkiminen; ampiainen|kärpänen|kärpäsen surina|ampiaisen surina;
vesiautomaatti|limuautomaatti|juoma-automaatti|automaatti|juominen|pullon avaus|pullo|vesipullo; syöminen|karkkipaperin rapina|omena|omenan rouske|karkkipaperi|rouske|näkkileipä|näkkileivän rouske|sipsit; ambulanssi|sireeni|paloauto; rakennustyömaa|remontti|poraus|porakone|työmaan äänet; ruohonleikkuri|lehtipuhallin|traktori|lumitraktori|lumiaura; lähtölaukaus|sekuntikello|sekuntikellon piippaus;
peli|kännykkäpeli|tiktok|tiktok-video|pelin ääni|kahoot|kahootin musiikki; hissi|hissin ääni|hissikello; kuulokkeista kuuluva musiikki|kuulokkeet|räppi|rap; luennointi|höpinä|selitys|ohjeet; kellon kilkatus|käsikello|soittokello|käsikellon kilinä; tuolin keinuminen|tuolin narina|tuolin kaatuminen|kaatuminen; seis|lopettakaa|nyt riittää|istu alas|jälki-istunto;
penkkien nostaminen|tuolien nostaminen pöydälle|tuolit pulpetille;
läksyjen tarkistus|läksynanto|läksyt; kertotaulu|kertotaulun luettelu|laskeminen ääneen; aakkoslaulu|aakkoset|aakkosten luettelu; englannin puhe|vieras kieli|ruotsin puhe|englanti; suihku|pukuhuoneen suihku|pukuhuone; takin kahina|sadetakin kahina|kahina|ulkovaatteiden kahina; hei hei|heippa|moikka|heipat; kiitos|kiitos ruoasta|ole hyvä; pallo osuu ikkunaan|pallon potkaisu|potku|maali; ryystäminen|hörppiminen|keiton ryystäminen|mehupilli; sormien naputus|jalan naputus|jalan heilutus; opettajien keskustelu|opettajainhuone|opettajien juttelu; palautteen antaminen|kehuminen|hyvä|hienoa|kehu; roskapussi|roskis|roskien heittäminen; patteri|patterin kohina|lämpöpatteri|putket; peli-ilta|pelikortit|korttien sekoitus|shakkinappulat; kaasuhella|köksän äänet|vatkain|sähkövatkain|köksäluokka|kotitalousluokka
""")

q("laulu-elain", "Nimeä eläin, joka esiintyy jossakin lastenlaulussa", """
hämähäkki|hämä-hämähäkki|hämis; kissa|kisu|kissi|mirri|kollikissa|kissanpentu; koira|hauva|koiranpentu|musti|pentu; karhu|nalle|otso|kontio|karhunpentu|karhuemo; jänis|pupu|jänö|jänönen|jänöjussi|pupujussi|kani|kaniini; ankka|ankanpoikanen|sorsa|ankat; possu|sika|porsas|röhö|saparo; sammakko|konna|kurnuttava sammakko|sammakot; lehmä|ammuu|mansikki|muu; hevonen|heppa|humma|polle|poni|varsa|ihahaa;
lammas|karitsa|uuhi|bää bää; kana|kananpoika|kananen; kukko|kukkokiekuu; tipu|tipunen|kananpoikanen|tiput; elefantti|norsu|norsut|elefantit; krokotiili|kroko|alligaattori; apina|simpanssi|marakatti|gorilla|apinat; leijona|jalopeura; hai|vauvahai|baby shark|haikala; hiiri|hiirulainen|hiiret; susi|hukka|sudenpentu; kettu|repolainen|repo; orava|kurre|oravanpoika|oravainen;
lintu|lintunen|linnut|pikkulintu; siili|siiliäinen; perhonen|perho; muurahainen|muurahaiset|kusiainen; mehiläinen|ampiainen|pörriäinen|kimalainen|mehiläiset; leppäkerttu|leppis|leppäpirkko; etana|kotilo; käärme|kyy|rantakäärme; mato|kastemato|liero|mönkijäinen; kala|kalat|ahven|hauki|pikkukala; pöllö|huuhkaja; varis|korppi|naakka; harakka|harakkainen; varpunen|sparvi;
poro|petteri punakuono|petteri|punakuono; pingviini|pingu; tiikeri; kirahvi; virtahepo; sarvikuono; seepra; kameli|dromedaari; kenguru; delfiini; valas|sinivalas|miekkavalas; mursu; hylje|norppa|saimaannorppa; jääkarhu; hirvi|hirvenvasa; peura|kauris|bambi|metsäkauris; mäyrä; majava; rotta; hamsteri|marsu; vuohi|pukki|kili|vuohet; aasi|muuli; vasikka; pässi; hanhi|joutsen|hanhenpoikanen;
kurki|haikara; kalkkuna; pääskynen|haarapääsky|pääsky; peippo|peipponen; satakieli; käki; tikka; talitintti|tiainen|talitiainen|tintti|sinitiainen|tiitiäinen; västäräkki; lokki; kyyhky|kyyhkynen|pulu|puluset; kotka|haukka; papukaija|kakadu; riikinkukko; strutsi; kilpikonna; lisko|gekko|kameleontti|sisilisko; dinosaurus|dino|tyrannosaurus|t-rex|hirmulisko; lohikäärme|puff; mustekala|tursas;
rapu|merirapu|hummeri; simpukka|osteri; meduusa|meritähti|merihevonen; heinäsirkka|sirkka|hepokatti; kärpänen|paarma; hyttynen|itikka|sääski; koppakuoriainen|sittiäinen|sontiainen|kovakuoriainen|kuoriainen|kaarnakuoriainen; kirppu|täi; toukka|kaalimato|perhosentoukka; koi|yöperhonen|yökkönen; sudenkorento|korento; tuhatjalkainen|juoksujalkainen; lepakko; näätä|kärppä|lumikko; ilves|villikissa;
ahma|naali; supikoira; myyrä|päästäinen|maamyyrä|sopuli; panda|pandakarhu|koala; laiskiainen; pesukarhu; gepardi|leopardi|pantteri|puuma|jaguaari; hyeena|villisika|pahkasika; laama|alpakka; biisoni|puhveli|härkä|sonni|härkätaistelija; teeri|metso|riekko; kiuru|leivonen|leivo; rastas|mustarastas|punarinta|punatulkku; kottarainen|harmaasieppo|kirjosieppo; piisami|saukko|vesikko; mammutti;
yksisarvinen; tonnikala|lohi|silakka|sardiini|turska; kultakala|akvaariokala|nemo|klovnikala; nuijapää|sammakonpoikanen; tarantula|lukki; skorpioni; piraija|rausku; gnuu|antilooppi|gaselli; orangutaani|gorillat|paviaani; pelikaani|flamingo|marabu; kuikka|telkkä|koskelo; torakka|lude; punkki; villakoira|mäyräkoira|bernhardilainen|dalmatialainen|saksanpaimenkoira; paimenkoira|lammaskoira;
katti|kissimirri; jäniksenpoika|rusakko|metsäjänis; kärpät|hilleri|minkki; emu|kiivi|kiivilintu; vompatti|pussirotta|tasmanian tuholainen; vesimittari|vesikirppu|vesilisko; hanhiemo|hanhen poika|viisi pientä ankkaa; närhi|hömötiainen|töyhtötiainen|pyy; banaanikärpänen|mäkärä|mäkäräinen; iilimato|juotikas|matikka|made|ankerias; tapiiri|muurahaiskarhu|vyötiäinen; jakki|visentti|moskihärkä;
kobra|boa|anakonda|python|kuristajakäärme;
""")

q("kevatjuhla", "Nimeä asia, jonka näet tai kuulet koulun kevätjuhlassa", """
suvivirsi|jo joutui armas aika|virsi; todistus|todistukset|lukuvuositodistus|todistusten jako; rehtori|rehtorin puhe|puhe|puheet; kukat|kukka|ruusu|ruusut|kukkakimppu|kukkakimput|kukkapuska; opettaja|ope|opettajat|luokanopettaja; oppilaat|oppilas|lapset|koululaiset; vanhemmat|äiti|isä|isovanhemmat|mummo|vanhempi|sukulaiset|ukki; suomen lippu|lippu|liput|lipunnosto;
stipendi|stipendit|stipendien jako|palkinto; juhlavaatteet|kesämekko|mekko|juhlamekko|puku|kauluspaita|mekot; kuoro|koulun kuoro|kuoroesitys|kuorolaulu; piano|pianonsoitto|flyygeli|pianisti; laulu|laulut|yhteislaulu|laulaminen|kesälaulu; näytelmä|esitys|esitykset|näytelmät; lava|näyttämö|esiintymislava; tanssi|tanssiesitys|tanssijat; mikrofoni|mikki; liikuntasali|juhlasali|jumppasali|sali;
koivu|koivunoksat|koivut|koivun oksat|koivunlehdet; aurinko|auringonpaiste|kesä|kesäsää; taputus|aplodit|taputtaminen|käsien taputus; tuolit|tuoli|penkit|penkki|penkkirivit; maamme-laulu|maamme|kansallislaulu; bändi|koulun bändi|bändiesitys; juontajat|juontaja|juontaminen; nokkahuilu|nokkahuilut|nokkahuiluesitys; runo|runonlausunta|runot|lausunta;
kesäloma|loma|lomatoivotus|hyvää kesää|hyvää kesälomaa|kesäloman alku; itku|kyyneleet|liikutuksen kyyneleet|itkevä äiti|itkevä vanhempi; jäätelö|jäätelöt|jätski|jäde; kitara|kitaransoitto|kitaristi|ukulele; rummut|rumpali|rumpu; kamera|kamerat|puhelin|kännykkä|valokuvaus|videokuvaus|kuvaaminen; mehu|pulla|kakkukahvit|kahvi|kakku|pullakahvit|mehutarjoilu|täytekakku|kahvitus;
koristeet|koriste|ilmapallot|ilmapallo|serpentiini|viirinauha; käsiohjelma|ohjelma|juhlaohjelma|ohjelmalehtinen; esirippu|verho|verhot; kaiuttimet|kaiutin|äänentoisto|kajari; valkolakki|ylioppilaslakki|ylioppilaat|lakki|ylioppilas; kuudesluokkalaiset|ysit|ysiluokkalaiset|kutoset|yhdeksäsluokkalaiset|päättävät luokat|kuudennen luokan oppilaat;
ekaluokkalaiset|eskarit|ykköset|ekaluokkalaisten esitys|eskarilaiset; jumppaesitys|voimisteluesitys|akrobatia|temput|kärrynpyörä|voimistelu; koulun kello|kello|kellonsoitto; koulun piha|piha|pihajuhla|koulu|koulurakennus|kenttä; seppele|kukkaseppele|seppeleet; hymy|ilo|iloiset ilmeet|hymyilevät lapset; nauru|naurunremakka|nauraminen; hurraus|hurraahuuto|hurraaminen|riemunkiljahdukset|jee;
halaus|halaukset|halaaminen|halailu; kättely|kädenpuristus|kätteleminen; jännitys|jännittäminen|jännittynyt oppilas|unohdetut vuorosanat; pikkusisarukset|pikkusisko|pikkuveli|sisarukset|taapero|sisko|veli; vauvan itku|vauva|itkevä vauva|itkevä lapsi; lastenrattaat|lastenvaunut|rattaat|vaunut; viulu|viulisti|viulunsoitto|sello; huilu|poikkihuilu|klarinetti|trumpetti|saksofoni;
orkesteri|soittajat|soitto|koulun orkesteri|musiikkiesitys; musiikki|taustamusiikki|musiikinopettaja|musiikkiesitys; den blomstertid nu kommer|sommarpsalm|kesäpäivä kangasalla|kesäillan valssi; päivänsäde ja menninkäinen|maan korvessa|maan korvessa kulkevi|suojelusenkeli; satu meni saunaan|kesän lapsi|lapin kesä|taas on kesä|taitaa tulla kesä;
lahja|opettajan lahja|lahjat|kortti|kiitoskortti|lahjakortti; talonmies|vahtimestari|siivooja|keittäjä|koulun väki|koulunkäyntiavustaja|avustaja; kunnanjohtaja|kaupungin edustaja|pappi|seurakunnan edustaja|pastori|kirkkoherra; vanhempainyhdistys|vanhempainyhdistyksen edustaja|oppilaskunta|oppilaskunnan puheenjohtaja; hymypatsas|hymytyttö|hymypoika|hymypatsaan saaja;
kirja|kirjapalkinto|stipendikirja|kunniakirja|diplomi; arvosana|numerot|kymppi|keskiarvo|arvosanat; pöytä|pöytäliina|liina|pulpetti; valot|valo|spottivalo|kohdevalo; powerpoint|valkokangas|screeni|videoesitys|video|projektori|videotykki|valokuvat|kuvaesitys; solmio|rusetti|kravatti|rusetit; pikkutakki|bleiseri|liivi|suorat housut; juhlakengät|kengät|korkokengät|uudet kengät|sandaalit;
hiusrusetti|letti|letit|kampaus|kukka hiuksissa|pinni; roolivaatteet|puvustus|naamiaisasu|esiintymisasu|naamari|rooliasu; lavasteet|lavaste|rekvisiitta; nuotit|nuottiteline|nuotti; vessajono|jono|jonottaminen|tungos|ruuhka|täysi sali; seisovat vanhemmat|seinäruusut|seisovat ihmiset|seisomapaikka; yleisö|katsojat|ihmiset; hiki|kuumuus|kuuma sali|huono ilma|hikoilu;
kuiskaus|supina|kuiskailu|puheensorina; hys|hyssyttely|hyssyttävä opettaja|hiljentyminen; haukotus|tylsistyminen|tylsistynyt oppilas|haukottelu; sade|sadevaatteet|sateenvarjo|vesisade|räntäsade|lumisade; linnunlaulu|linnut|pääskynen|pääskyset; vihreä ruoho|nurmikko|nurmi|puut|vehreys; tuomi|tuomen kukka|tuomenkukat|tuomenoksa;
valkovuokko|valkovuokot|voikukka|voikukat|kielo|kielot|syreeni|syreenit|narsissi|narsissit|tulppaani|tulppaanit; ampiainen|hyttynen|itikka|kärpänen|kimalainen; autot|parkkipaikka|täysi parkkipaikka|auto; polkupyörä|polkupyörät|pyörä; reppu|laukku|käsilaukku; muistoesine|muistovihko|ystäväkirja|luokkakuva|vuosikirja|valokuva; muisto|muistelu|muistot|vuoden kohokohdat;
luokkahuone|luokka|oma luokka|tyhjä luokka; taideteokset|piirustukset|piirustus|kuvataidetyöt|käsityöt|oppilaiden työt|taidenäyttely; taululla teksti|liitutaulu|taulu|hyvää kesää -teksti; kesäkutri|kesätyö|mansikat|mansikka; leijona|eläinasu|perhonen|perhosasu; prinsessa|prinssi|keiju|tonttu; räppi|räppiesitys|rap|sketsi|huumori|vitsi|hauska sketsi;
taikatemppu|taikuri|taikaesitys|sirkusesitys|jonglööraus; kyltti|juliste|plakaatti|banderolli; kunniavieras|vieraat|vieras|entinen oppilas; kiitos|kiitokset|kiitospuhe|onnittelut|onnea; tervetulosanat|tervetuloa|avaussanat|tervetulotoivotus; loppukiitokset|loppusanat|lopetus|hyvästit|hei hei|heippa|näkemiin; joukkokuva|ryhmäkuva|selfie|yhteiskuva; ujo lapsi|vilkuttava lapsi|vilkutus|vilkuttaminen;
karaoke|playback|taustanauha; mikrofonin kierto|mikrofonin vinkuminen|mikki ei toimi|kaiuttimen rätinä; kaatuminen|tuolin kolina|kolina|kompastuminen|tuolien kolina; pilli|vihellys|vislaus|viheltäminen; valssi|kansantanssi|piiritanssi|polkka|letkajenkka; hiphop-tanssi|katutanssi|breikki|breakdance; pesäpallo|opettajat vastaan oppilaat|pesäpallo-ottelu|leikkimielinen kisa|kisailu;
grillimakkara|makkara|hodari|hattara|arpajaiset|karkki|arvat; aurinkolasit|hellehattu|lippis; kynttilä|risti|rukous|siunaus|hartaus|virsikirja; leirikoulu|luokkaretki|luokkaretkikuvat; avain|avaimet|kaapin tyhjennys|lokeron tyhjennys; jalkojen heilutus|levoton lapsi|juokseva lapsi|pelleilevä poika; parta|partainen isä|koira|mummon hattu|hattu; järjestysmies|nimilista;
""")

q("kuulosuojaimet", "Nimeä ammatti tai työ, jossa tarvitaan kuulosuojaimia", """
rakennustyöläinen|rakentaja|rakennusmies|raksamies|rakennustyömies|raksa|rakennustyö|rakennusala|työmaa|rakennusalan työntekijä|raksaduunari; metsuri|metsätyöläinen|metsätyömies|metsätyö; rumpali|muusikko|bändin rumpali|kitaristi|soittaja|basisti; kirvesmies|timpuri|puuseppä|puutyöläinen;
lentokentän työntekijä|lentokenttätyöntekijä|lentokentän maahenkilökunta|maahenkilökunta|lentokenttä|kenttätyöntekijä; sotilas|varusmies|armeija|upseeri|kersantti|inttiläinen|intti; ampuja|ammunnanohjaaja|ampumaradan valvoja|ampumahiihtäjä|ampumaurheilija; poraaja|porari|kallioporaaja|räjäyttäjä|panostaja|kaivosporari; tehdastyöläinen|tehdastyöntekijä|tehtaan työntekijä|tehdas|tehdastyö;
hitsaaja|hitsari|levyseppä-hitsaaja; metallimies|metallityöläinen|metallityö|levyseppä|metallialan työntekijä; lentäjä|pilotti|helikopterilentäjä|hävittäjälentäjä|lentokapteeni; dj|tiskijukka; miksaaja|ääniteknikko|äänimies|äänittäjä; roudari|lavateknikko|stagehand|lavamies; maanviljelijä|maajussi|viljelijä|maatalousyrittäjä|maatyöläinen|farmari; traktorikuski|traktorinkuljettaja|traktoristi;
poliisi|karhuryhmä|poliisin ampumaharjoitus; baarimikko|tarjoilija|yökerhon työntekijä|baarityöntekijä|baarimestari; järjestyksenvalvoja|portsari|turvamies|vartija|järkkäri|ovimies; puutarhuri|ruohonleikkaaja|puistotyöntekijä|puutarhatyöntekijä|nurmikonleikkaaja; asfaltoija|asfalttimies|tietyömies|tietyöntekijä|asfaltinlevittäjä|tietyö; kaivosmies|kaivostyöläinen|kaivostyöntekijä|kaivos;
kaivinkoneen kuljettaja|kaivinkonekuski|kaivurikuski|koneenkuljettaja|maansiirtomies; sahatyöntekijä|sahuri|sahan työntekijä|saha|sahatyöläinen; sirkkelimies|sahaaja|moottorisahaaja|moottorisahuri; remonttimies|remontoija|remonttireiska|remppamies; purkumies|purkutyöläinen|purkutyöntekijä|purkutyö; automekaanikko|mekaanikko|autokorjaaja|autonasentaja|asentaja|korjaamotyöntekijä;
formulakuski|kilpa-autoilija|rallikuski|kuljettaja|ralliautoilija|autourheilija; formulamekaanikko|varikkomies|varikkomekaanikko|varikkotyöntekijä|tallimekaanikko; talonmies|kiinteistönhoitaja|huoltomies|kiinteistöhuoltaja|kiinteistöhuolto; lehtipuhaltimen käyttäjä|lehtien puhaltaja|katujen puhtaanapito|puhtaanapitotyöntekijä|kadunlakaisija;
opettaja|teknisen työn opettaja|puukäsityön opettaja|musiikinopettaja|veistonopettaja|teknisten töiden ope; päiväkodin työntekijä|lastentarhanopettaja|päiväkodin opettaja|varhaiskasvattaja|lastenhoitaja|päiväkoti; paperitehtaan työntekijä|paperityöläinen|paperimies|paperitehdas|paperikonemies; painaja|painokoneen käyttäjä|kirjapainon työntekijä|painotyöntekijä|kirjapaino;
telakkatyöläinen|laivanrakentaja|telakkatyöntekijä|telakka; konemestari|laivan konemies|konepäällikkö|konehuoneen työntekijä|laivan konepäällikkö; putkimies|putkiasentaja|lvi-asentaja; sähkömies|sähköasentaja|sähkäri; muurari|laatoittaja|rappari|kiviseppä; betonimies|betoniraudoittaja|raudoittaja|betonityöntekijä|betoniporaaja; timanttiporaaja|timanttisahaaja|piikkaaja|piikkausmies;
peltiseppä|peltisepän työntekijä|kattomies|katontekijä|kattoasentaja; lattiamies|lattianhioja|parketinhioja|parkettiasentaja; seppä|taontatyöläinen|kengittäjä|kengitysseppä; koneistaja|cnc-koneistaja|sorvari|jyrsijä|työstökoneen käyttäjä; valimotyöntekijä|valuri|valimotyöläinen|terästehtaan työntekijä|terästyöläinen|terästehdas|sulattaja; lasinpuhaltaja|lasityöntekijä|lasitehtaan työntekijä;
hiekkapuhaltaja|maalari|ruiskumaalari|pintakäsittelijä|autonmaalaaja; painepesijä|painepesurin käyttäjä|julkisivupesijä|korkeapainepesijä; metsäkoneenkuljettaja|motokuski|metsäkonekuski|harvesterinkuljettaja|metsäkone; nosturinkuljettaja|nosturikuski|torninosturin kuljettaja; trukkikuski|varastotyöntekijä|varastomies|trukinkuljettaja; rekkakuski|kuorma-autonkuljettaja|rekkamies;
lumiauran kuljettaja|aurauskuski|lumitöiden tekijä|lumilinkoaja|aurakuski; roskakuski|jäteautonkuljettaja|roska-auton kuljettaja|jätetyöntekijä|kierrätyslaitoksen työntekijä; veturinkuljettaja|junankuljettaja|ratatyöläinen|ratatyöntekijä|kiskoasentaja|ratatyö; metron rakentaja|tunnelityöläinen|tunnelinrakentaja|louhija|louhintatyöntekijä;
kiitotien ohjaaja|marshaller|lentokoneen ohjaaja maassa|koneen vastaanottaja|marssalli; lentomekaanikko|lentokonemekaanikko|lentokoneasentaja|lentokonehuoltaja; matkatavarankäsittelijä|kuormaaja|laukkujen lastaaja|lastaaja|rahtityöntekijä; ahtaaja|satamatyöntekijä|satamatyöläinen|satama; öljynporaaja|öljynporauslautan työntekijä|öljytyöläinen|öljynporauslautta;
voimalaitoksen työntekijä|ydinvoimalan työntekijä|voimalaitos|voimalatyöntekijä|turbiiniasentaja; teurastaja|teurastamotyöntekijä|sikatilallinen|sikafarmari|teurastamo|lihatehtaan työntekijä; elintarviketyöntekijä|leipomotyöntekijä|juomatehtaan työntekijä|panimotyöntekijä|pullottamon työntekijä|meijerityöntekijä;
tekstiilityöntekijä|kutoja|ompelija tehtaassa|kutomotyöntekijä|ompelija|kehruutyöläinen; pesulatyöntekijä|siivooja|laitossiivooja|laitoshuoltaja|pesula; ensihoitaja|palomies|ambulanssikuski|pelastaja; helikopteripelastaja|lentolääkäri|helikopterimekaanikko|pintapelastaja; ilotulittaja|pyroteknikko|ilotulitusasentaja|pyromies; räjähdeasiantuntija|pomminpurkaja|miinanraivaaja|pioneeri;
tykkimies|panssarimies|tykistöupseeri|tykistö|konekivääriampuja; aseseppä|asekauppias|metsästäjä|metsästys|eräopas; erotuomari|jääkiekkotuomari|urheilutoimittaja|urheiluselostaja; laulaja|rocklaulaja|artisti|hevilaulaja; kapellimestari|orkesterimuusikko|trumpetisti|viulisti|sotilassoittaja|soittokunta;
konserttijärjestäjä|festarityöntekijä|festivaalityöntekijä|tapahtumatyöntekijä|narikkatyöntekijä|promoottori; kuvaaja|valokuvaaja|keikkakuvaaja|konserttikuvaaja|kameramies; valomies|valoteknikko|valosuunnittelija; tanssija|discotyöntekijä|tanssinopettaja|zumba-ohjaaja|spinning-ohjaaja; hammaslääkäri|hammasteknikko|suuhygienisti|hammashoitaja;
röntgenhoitaja|magneettikuvaaja|magneettihoitaja|kipsimestari; koiranhoitaja|koiratarhan hoitaja|eläintenhoitaja|eläinhoitaja|eläinlääkäri|koirankouluttaja; keilahallin työntekijä|ammattilaiskeilaaja|pelihallin työntekijä|huvipuistotyöntekijä; toimistotyöntekijä|avokonttorityöntekijä|koodari|ohjelmoija|toimistotyö|it-työntekijä; puhelinmyyjä|puhelinpalvelija|asiakaspalvelija|lennonjohtaja;
arboristi|puunkaataja|puunhakkaaja|puiden kaataja|puunkaato|halonhakkaaja; hakettaja|murskaaja|murskaamotyöntekijä|soramontun työntekijä|kivenmurskaaja|kivenhakkaaja; suutari|verhoilija|huonekalutehtaan työntekijä; huonekalupuuseppä|soitinrakentaja|veneenrakentaja|veneveistäjä; kuvanveistäjä|taiteilija|jääveistäjä|moottorisahataiteilija; haudankaivaja|hautausmaan työntekijä|suntio|kellonsoittaja;
moottoripyöräilijä|motoristi|crossikuski|motocross-kuski|speedway-kuski; veneenkuljettaja|merivartija|kalastaja|sukeltaja|ilmatyynyaluksen kuljettaja; puimurikuski|puimurinkuljettaja|leikkuupuimurin kuljettaja|lomittaja|karjanhoitaja|navettatyöntekijä; pakkaaja|kokoonpanija|liukuhihnatyöntekijä|autotehtaan työntekijä|autotehdas; keittiötyöntekijä|tiskaaja|kokki|suurtalouskokki|astianpesijä;
tutkija|melututkija|meluntorjunta-asiantuntija|akustikko|laborantti|insinööri; työnjohtaja|vastaava mestari|rakennusmestari|rakennusinsinööri|työmaainsinööri; ikkuna-asentaja|lasittaja|lasimestari|oviasentaja|elementtiasentaja; hissiasentaja|telineasentaja|telinemies|rakennustelineiden pystyttäjä; eristäjä|puhallusvillan asentaja|villaaja|vesieristäjä;
pihatyöntekijä|pihanrakentaja|kivenlatoja|pihakivien asentaja|viherrakentaja; laskuvarjohyppääjä|laskuvarjojääkäri|lentoemäntä|stuertti; stuntti|stunt-mies|stuntmies|elokuvan äänittäjä; maskotti|areenan työntekijä|jääkiekkoilija|jäänajaja|jäänhoitaja; tuulivoimala-asentaja|huoltoasentaja|konehuoltaja|huoltoteknikko|kunnossapitoasentaja;
kompressorimies|paineilma-asentaja|paineilmatyöntekijä|niittaaja|naulaaja; puutavarankuljettaja|tukkirekan kuljettaja|tukkijätkä|uittomies; geologi|koneoperaattori|prosessinhoitaja|prosessityöntekijä; äiti|kotiäiti|vanhempi|lastenvahti; jyrämies|jyräkuski|asfalttijyrän kuljettaja|tiehöyläkuski; viemärimies|lokautokuski|loka-auton kuljettaja|imuautokuski|nuohooja;
golfkentän hoitaja|kentänhoitaja|greenkeeper|jalkapallokentän hoitaja;
""")

q("aanisana", "Nimeä sana, joka kuvaa ääntä (esim. kolina)", """
kilinä|kilahdus|kilin kolin|kilkatus; kolina|kolinaa|kolistaa; humina|humaus; narina|narahdus; kohina|kohahdus; surina|surraus; pauke|paukahdus|paukaus|paukutus|paukutus|pau; jyrinä|jyrähdys|jyly; ryske|ryskyminen|ryskyä|ryske ja pauke|rysähdys|rys; kopina|kopsahdus|kopse|kops; suhina|suhahdus; ropina|ropsahdus|rops; helinä|helähdys; vinkuna|vingahdus|vinkuminen; räminä|rämähdys|räm; ulina|ulahdus; piippaus|piip|piippi|piipitys|piipittäminen; huuto|huudahdus|huutaminen;
pamaus|pamahdus|pam|pum|pum; rätinä|räsähdys; kirskunta|kirskahdus|kirskuna; tikitys|tik tak|tikitit|tikittäminen; pirinä|pirahdus; kahina|kahahdus; rapina|rapsahdus|raps; rahina|rahahdus; ryminä|rymähdys; jytinä|jytke|jytäminen; sihinä|sihahdus; sirinä|sirahdus; murina|murahdus; hurina|hurahdus; kolahdus|kolaus|kols|kolistelu; kalina|kalahdus|kalistelu; tömähdys|töminä|tömistys|tömistely;
naksahdus|naks|naksutus|naksuminen; napsahdus|naps|napsutus|napse; poksahdus|poks|poksuminen|poksautus; räjähdys|kabum|buum|bum|kaboom|boom; raksahdus|raks|raksutus; rusahdus|rusina|ruske; rouske|rouskutus|rouskahdus; ritinä|risahdus|risinä; vikinä|vikahdus|vikiseminen; uikutus|vaikerrus|valitus|voihkinta|vaikerointi; mumina|mutina|muminä|mutiseminen; örinä|öriseminen|örähdys;
korina|korahdus|koriseminen; röhinä|röhkinä|röhkäisy; pihinä|pihahdus; kuiskaus|kuiske|kuiskinta; supina|supatus; hälinä|hälinöinti|häly; melu|meteli|möly|melske|metakka; mölinä|mölähdys; pulina|puheensorina|sorina|puheen sorina|porina; pulputus|pulppuaminen|pulppu; lorina|lorotus|lorahdus; solina|solahdus; liplatus|lipinä|liplatteleminen; loiske|loiskahdus|loiskinta|läiske|loiskunta;
läiskähdys|läiskäys|läiskis; läpsähdys|läps|läpsytys; mäiskähdys|mäiske|mäiskis; molskahdus|molskis|pulahdus|plumps|pläts; roiskahdus|roiske; tippuminen|tipahdus|tip tip|tipahtelu|tip tap|tipinä; ujellus|ujeltaminen; viuhina|viuhahdus|viuhunta|vihinä; vihellys|viheltely|viheltäminen; vislaus|suihkaus; hyräily|hyrinä|hyräileminen; kehräys|kehrääminen|purrr; laulu|laulaminen|laulelu;
jodlaus|joiku|joikuminen; nauru|naurahdus|naurunremakka|nauraminen|hahaha|haha; kikatus|hihitys|tirskahdus|kikattaminen|hihi; hohotus|hörötys|hekotus|hörähdys|räkätys|käkätys; itku|nyyhkytys|itkeminen|parku|nyyhke; kirkuna|kirkaisu|kirkuminen; kiljunta|kiljaisu|kiljahdus|kiljuminen; karjunta|karjaisu|karjahdus|karjuminen; ärjyntä|ärjäisy|ärinä|ärähdys|murjaisu; ulvonta|ulvominen|ulvahdus;
haukunta|haukku|hau|vuh|haukahdus|haukkuminen; naukuminen|miau|maukuna|naukaisu|maukuminen; ammunta|ammuminen|ammuu|ammuminen lehmän; hirnunta|hirnahdus|hirnuminen|ihahaa; määintä|mää|bää|määkiminen|mäkätys; kiekuminen|kukkokiekuu|kiekaisu; kotkotus|kot kot|kaakatus|kotkottaminen; vaakunta|kvaak|vaakkuminen|raakunta|raakkuminen; kurnutus|kurnuttaminen|kurnutusääni;
viserrys|sirkutus|liverrys|visertely|tirp|tsirp|sirkuttaminen|livertely; kukunta|kukkuminen|kukkuu|huhuilu|huhuu; pörinä|pörräys|bzz|pärinä|pörrääminen; inahdus|inistys|ininä; vingunta|vinguntaa; jyskytys|jyske|jyskyttäminen; kolkutus|koputus|kop kop|koputtaminen; naputus|naputtelu|nakutus|naputtaminen|nakutusääni; rummutus|rumpujen pärinä|rummun pärinä; taputus|läpytys|aplodit|taputtaminen;
tööttäys|tööt|töötötys|tuuttaus|tuut|toitotus|töräytys; soitto|soiminen|sointi|soitanta; kumina|kumahdus|kumiseminen|bom; kajahdus|kaiku|kaikuminen; kalske|kalskahdus; kilke|kilkkaa|kilkuttelu|kilkatus kellon; ruksutus|ruksahdus; tuhina|tuhahdus|tuhiseminen; puhina|puhallus|puhahdus|puh; huohotus|läähätys|huohottaminen; huokaus|huoahdus|huokaisu; niiskutus|niisk|niistäminen;
kuorsaus|kuorsaaminen|krooh|zzz; yskä|yskäisy|köhä|köhinä|yskähdys|yskiminen; aivastus|atsii|hatshii|atsiu|aivastaminen; hikka|hik|hikkaaminen; röyhtäys|röyh|röyhtäisy; pieru|prööt|pörähdys|pärähdys|prrt; maiskutus|maiskahdus|mässytys|matustus; imaisu|hörppäys|ryystö|ryystäminen|särpiminen|slurps; kurina|kurahdus|kurlaus; pauhu|pauhina|pauhaaminen; jymy|jymähdys|jyminä; jylinä|jylähdys; kumu|kumea;
jyrsintä|raapiminen|rapsutus|raapiva|raapaisu; raastaminen|rahiseminen|raaputus; krahina|kräh; ratina|ratkeaminen|repeytyminen; rasahdus|rasahtelu; risahtelu; paukkina|paukkuna|paukkuminen; räiske|räiskähdys|räiskintä; räpsähdys|räps|räpyttely|räpse|räpsytys; räpätys|papatus|räppi; pölinä|pöhinä|höpinä|höpötys; jupina|marina|märinä|jupiseminen; lepatus|lepsahdus|läpätys;
havina|havahtelu|siipien havina; hyminä|hymähdys|hymistely; hurraus|hurraa-huuto|eläköön-huuto; piipatus|pilliin puhallus|pillitys; ding dong|ding|dong|pim pom|pimpom|rimpsis; klik|klikkaus|klikki|naksaus; tsuk tsuk|tsuku tsuku|puksutus|puks puks|puksuttaminen; brum|brum brum|vroom|prum|päristely|pärinä mopon; niks naks|niksnaks; plop|plup|plim|plim plom|plinplin; pling|kling|ping|kling klang;
swish|svuus|vuh vuh|viuh|sviuh; tirinä|tärinä|värinä; rumina|jumputus|jumpsutus; kvaakunta|kvaakkuminen; särinä|särähdys; säkätys|nalkutus|jankutus; vongahdus|vonkuna|vonkaisu; rämpytys|rämpsytys|tilutus; töksähdys|tömps|töks|tumps|humps; kihinä|kihahdus|kihiseminen; poreilu|kuplinta|kuplahdus; sähinä|sähähdys|sähiseminen; hyrräys|hyrskähdys; hihkaisu|hihkuminen|hihkuna;
älähdys|äännähdys|ynähdys|yninä|ynistys; parahdus|parkaisu|rääkäisy|rääkyminen|rääkynä; volina|voivotus|voivottelu; mylvintä|mylväisy|mylviminen; ölinä|ölähdys|ölinöinti; soperrus|sopotus|lässytys|sössötys; hiljaisuus|hiljainen; kimeä|kimitys|kimeys; äänekäs|ääni|kova|kovaääninen|hiljaa; falsetti|sointu|vibrato|melodia|sävel; räikkä|räikkyminen|räikynä; nitinä|natina|nitkutus|natiseminen;
kitinä|kitiseminen|kitkutus|kitkatus; lotina|litinä|lätinä|lätsähdys|lätkähdys; litsahdus|litsutus|litsuna; hölskyminen|hölskynä|hölskytys|hulina|hulahdus; tuiverrus|tohina|tohahdus|vohina; komina|komahdus; säksätys|räksytys|räkyttäminen|räkytys; pälätys|pälpätys|lörpötys; urahdus|urina|uriseminen; rutina|rutistus|rutinaa; ruikutus|ruinaus|inkutus; lausunta|puhe|puhuminen|jutustelu|jaarittelu;
siritys|sirittäminen|sirkkujen sirinä; piiskaus|sivallus|huitaisu|suhahdus piiskan; lirinä|lirutus|liritys|lirahdus; törinä|törähdys|toitotus torven; kähinä|kähähdys|kähiseminen; kurkutus|kujerrus|kujertaminen|kuherrus; hönkäys|henkäys|henkäisy|hönkäisy; honotus|narskunta|narske|narskutus|narskuminen; nirskunta|nirsku|nitistys|nirinä; pakatus|jorina|joriseminen|horina;
""")

q("elainaani", "Nimeä ääni, jonka jokin eläin päästää (esim. hau)", """
miau|mau|miu|nau|mjau; muu|ammuu|muuu|ammu; hau|hauhau|hau hau|vuh|vuh vuh|vau|vuff|wuf; kukkokiekuu|kukko kiekuu|kiekuminen|kiekaisu|kukkokiekuuu; nöf|nöf nöf|nöff|röh röh|röh|nöfnöf; kvaak|vaak|kvak|kvaak kvaak|vaakvaak; bää|bäää|mää|mäkätys|bäh|mäh; ihahaa|iihahaa|ihahaha|ihhahhaa|iihaa|ihhaa; piip|piip piip|piipitys|tipi tipi; murina|murr|grr|murahdus|muriseminen|grrr;
haukunta|haukkuminen|haukku|haukahdus; ulvonta|auuu|ulvominen|auu|au-uu; karjunta|roar|raaah|karjaisu|karjahdus|raar|karjuminen|roaar|rooaar; kehräys|hrrr|purr|hyrinä|kehrääminen|kehrää|purrr; naukuminen|maukuminen|naukaisu|maukuna|naukuna|naukua; hirnunta|hirnuminen|hirnahdus|hirnahtelu; röhkinä|röhkäisy|röhkiminen|röhinä; kot kot|kotkotus|kotkot|kot kot kot|kot|kotkottaminen|koko;
tirp|tsirp|sirkutus|viserrys|tsirp tsirp|tirpitys|titityy|tviit|tvit|tit; kukkuu|kukkuminen|kukunta|kuk-kuu; huhuu|huhuilu|huu huu|huuhuu|uhuu|hu-huu|huu; kvak kvak|kurnutus|kroak|rib bit|ribbit|kurr|kurnuttaminen|kuak; sihinä|sss|ssss|käärmeen sihinä|siih|sihahdus|hss; sähinä|sähiseminen|ksss|sähähdys; surina|bzz|bzzz|pörinä|surr|surraus|pörr|bzzt;
kraak|raakunta|vaakkuminen|kraa|raakuminen|kronk|krok|vaakunta; ammunta|ammuminen|mylvintä|ammuminen lehmän; määintä|määkiminen|määkinä|määkyminen; laulu|linnunlaulu|liverrys|livertely|laulaminen; vikinä|vinkuna|vinkuminen|vinkaisu|vingahdus|vikiseminen; ulina|uikutus|uliseminen|ulahdus|uliuli; inahdus|ininä|iniseminen|hyttysen ininä|iii|iiiii;
sirinä|siritys|sirkan siritys|sirittäminen|zirp|cri cri; uu uu aa aa|uu uu|uh uh|uhuhah|apinan kiljunta|ii ii|oo oo aa aa|uuhuu aahaa|u-u-a-a; kaakatus|kaakattaminen|hanhen kaakatus|kak kak; trumpetointi|töräytys|tööt|toitotus|prööt|töräys|norsun töräytys|tuut|tuuttaus|prööh|töttöröö; naksutus|naks|naksuttelu|naksutus delfiinin|klik|klikkaus;
rääkyminen|rääkynä|rääkäisy|rääkyvä|kirr|kiiiirr|kirkaisu; kuherrus|kujerrus|kurluttaminen|kujertaminen|kurr kurr|kruu|kruu kruu|krur; räksytys|räyh|räyhääminen|räkytys|räyh räyh|räksyttäminen; ii-aa|iiaa|iiaaa|kiljuminen|aasin huuto|hii-haa|iaa; kiljunta|kiljahdus|kiljaisu|kirkuna|kirkuminen; krääk|kräk kräk|räkätys|kräk|räkättäminen|harakan räkätys|räk räk;
polly wants a cracker|papukaijan puhe|puhuminen|terve|matkiminen|puhe; läähätys|huohotus|läähättäminen; tikutus|nakutus|tikan nakutus|tikan hakkaus|hakkaaminen|kop kop|koputus|tok tok; örinä|örähdys|karhun murina|möyr|öriseminen; ärinä|ärjyntä|ärähdys|äriseminen|ärr; mölinä|mölinää|hirven mölinä|mölähdys|mölyäminen; viheltäminen|vihellys|vislaus|viheltely|fiuu;
nauru|hyeenan nauru|naurunremakka|naurulokin nauru; valaan laulu|valaanlaulu; piiskutus|piu piu|piu|piu piu piu|pii pii|pi pi; kalkatus|kalkkunan kalkatus|kulkulkul|gobble gobble|kul kul|klugklug|klukklukluk; honk|honk honk|töttötöö|joutsenen toitotus|joutsenen laulu|kluuk; kikatus|hihitys|simpanssin nauru|kikikii; puhina|tuhina|tuhiseminen|siilin tuhina|puhiseminen|tuhahdus|puhahdus;
korskunta|pärskähdys|pärskintä|pärskäytys|pärskiminen|korskahdus|hörinä|höristely; narina|narskutus|hampaiden narskutus|rouskutus|rouske|jyrsintä|nakerrus; rapina|hiiren rapina|raps raps|rapsutus|raapiminen; sirkkojen sirinä|kaskaiden siritys|kaskas; kopina|kopotikop|kopotus|kavioiden kopina|kop koti kop|kopo ti kop|kopoti kopoti|töpötys;
läpsytys|pyrstön läiskäys|läiskähdys|loiske|loiskahdus|molskahdus; siipien havina|havina|siipien räpytys|lepatus|räpytys|räpyttely; mur mur|mrr|grau|gau; mää mää|määää|bee|bee bee; tii tii tyy|ti-ti-tyy|titi-tyy|titityy tintti|ti ti tyy; tiu tau|tilhi|sirr; kurluti klu|kurlutus|kurlaaminen|klu klu|teeren pulputus|pulputus|teeren kukerrus; kliu kliu|kiljuva kotka|kotkan huuto|kiii|kiiaa;
kaa kaa|kra kra|kaa|kraa kraa|krah; klop klop|pulp|plop|glub|glub glub|blub|blub blub|kup kup|blup blup; hiiiss|viuh|kss kss|hiss; tsik tsik|tsak tsak|tsk|tsak|tsik; rrrr|prrr|prr|r r r|pärinä|pärr; puh|puff|pfff|pöh|öh öh; jip|jip jip|vik|vik vik|viu viu|vikahdus; vingu|kviik|kviiik|viik|kvii|marsun vinkuna|kviik kviik|iik|vii vii; hurina|hyrräys|hurr|hurraus; urahdus|urina|uriseminen|ur|urr;
krahina|korina|koriseminen|kor kor|krr; honotus|koalan ääni|sorina|kamelin ääni|marina|jörinä; huokaus|haukotus|nauraminen|kuorsaus|krooh pyyh|aivastus|aivastaminen; lipsutus|lipittäminen|litkiminen|lipitys|latkiminen; maiskutus|mässytys|maiskuttelu|märehtiminen|märehdintä; kitinä|kitiseminen|valitus|itku|vaikerrus|voihkinta; parkuminen|parahdus|parkaisu|ruikutus|rukutus;
kiljuva lokki|lokin kirkuna|kiaa|kii kii|kiiau|mine mine mine|kjau|kaijaa; krex krex|crex crex|räk|rääk rääk|räädik; käk käk|käkätys|käkättäminen|kä kä kä; huh huh|gorillan rummutus|rinnan hakkaaminen|gorillan rummuttelu|rummutus; uuh|bölyäminen|böö|möö|mööö|mu|böööh; pip pip|tip tip|tipittäminen|tsip|tsip tsip|kip kip|cip cip;
cock-a-doodle-doo|moo|meow|woof|oink|oink oink|quack|baa|neigh|chirp|tweet|growl|bark; ring ding ding|what does the fox say|ketun ääni|ketun haukunta|wa-pa-pa-pa; kaakkuri|kuikan huuto|kuikan laulu; kiuru|satakielen laulu|satakieli|lurittelu|luritus|luikautus; sonnin mylväisy|mylväisy|mylviminen|puuskutus;
delfiinin naksutus|delfiinin vihellys|delfiinin ääni|ultraääni|lepakon ultraääni|kaikuluotaus|vingunta; hylkeen haukunta|öyk öyk|ark ark|öh|ouh ouh|urk; hihkunta|hihkaisu|hihkuminen|hihi; kalkkarokäärmeen kalina|kalina|kalkkarokäärmeen helistys|helinä|ratina; pieru|röyhtäys|röyh|pieraisu; huuto|huutaminen|huudahdus|ääntely|ääni; kähinä|kähiseminen|kohina|kurina|vatsan kurina;
suhina|suhiseminen|kahina|rahina; hyminä|hyräily|hyriseminen|hymähdys; säksätys|sätätys|orava säksättää|oravan naksutus|kurr oravan|mäyrän ääni; möly|melu|melske|meteli; pulina|pälpätys|höpötys|papatus|räpätys; kotkot kotaa|kot kotaa|kot kot kaa|kok kok|kok kok koo; kiek|kiek kiek|kie kie kie; kling|kling klang|kilinä|lehmänkellon kilinä; nuuhkiminen|nuuhkutus|niiskutus|nuuskutus|nuuh nuuh|niisk;
vaakkuva sorsa|kväk|kväk kväk|sorsan vaakunta|rääp rääp|vak vak; hoo hoo|pöllön huuto|pöllön huhuilu|uhu|uhuu-uhuu;
""")

# Kokeilussa puuttuneet: "olemassa oleva vastaus|uusi asu" tai uusi vastaus listan loppuun.
LISAT = {
    "keikkajuliste": """kellonaika|mihin aikaan|moneltako|monelta|klo|mihin aikaan alkaa; päivämäärä|milloin keikka on|millon keikka on|millon|koska|keikan päivämäärä|päiväys; keikkapaikka|missä se on|missä keikka on|missä se pidetään|keikan paikka; bändin kuva|kuva bändistä|kuva artistista|kuva esiintyjästä|soittajan kuva|soittajien kuvat|laulajan naama; lipun hinta|tikettien hinta|paljonko maksaa|mitä maksaa|keikan hinta; mustavalkoinen kuva|mustavalkokuva|musta|punainen; koskettimet|kosketinsoitin; laulaja|laulajan nimi; lipunmyynti|festariliput|mistä saa lippuja|lipunmyyntipaikka; tapahtuman nimi|bileet|bilekuva; soittimen kuva; ikäraja|ikä|kielletty alaikäisiltä; kustantaja|julisteen tekijä|graafikko|painotalon nimi|suunnittelijan nimi; kitara|kitaran kuva|soittimen kuva; teksti|paljon tekstiä; tuoppi|tuopin kuva; aukioloajat|aukioloaika; nettiosoite|yhteystiedot|sähköposti; maksutavat|käteinen; laulaja|laulaja kuvassa; kaiutin|kovaääninen""",
    "keittiorumpu": """haarukka|puuhaarukka; syömäpuikot|syömätikut|tikut|tikku; kulho|hedelmäkulho; pullo|limsapullo|kokispullo; keksipaketti|keksipussi|sipsipussi|pussi; kahvipannu|pressopannu; maustepurkki|maustepurkit; vati; puuro|puurokattila; kattilankansi|pannun kansi|purkinkansi|purkin kansi|lasikansi; pöytä|pöydän kansi; lelukattila; pyykkikone|pesukone; hyllykkö|hylly""",
    "kaiku": """liikuntasali|iso sali; ulkona|ulkoilma|ulkotila; metsä|kuusikko|hiljainen metsä; tyhjä makasiini|makasiini|rauniot|raunio; akustinen tila|kaikuva tila|iso tila|suuri tila|korkea huone|korkea tila; joki|jokilaakso|jokivarsi; rappukäytävä|kerrostalon rappu|kerrostalon rappukäytävä; laivahalli|venehalli|telakka; parkkihalli|parkkiluola|maanalainen parkki|parkkikellari; tyhjä huone|huone jossa ei ole huonekaluja|tyhjä koti|tyhjä olohuone|remontoitu huone; torni|kirkon torni; olkiluoto|onkalo|ydinjätteen loppusijoitus""",
    "dj": """läppäri|tietsikka|pc; levylaukku|kansio|levykansio|cd-kansio; levysoitin|turntable|pyörivät levyt|levylautanen|turntablet|vinyylisoittimet; dj-kontrolleri|setti|mikserisetti; mikki|headsetti; tanssilava; kahvi|kahvikuppi; penkki; levyt|levyvalikoima|levyjä; mikseri|äänipöytä|miksauslaite; kaiutin|kovaääninen|kovaääniset; sormet|kädet|käsi; soittolista|musiikkitiedostot|musiikkikirjasto""",
    "kovaaani": """lapset|huutava lapsi|kakara|kakarat|kiljuva lapsi; naapurit|naapurin musiikki|musiikki|kova musiikki|musa; katutyö|katuporaus|tietyö|tietyömaa|remontti; kattilankannet|kattila lattialle; hammaslääkärin pora; ukkosmyrsky|salamointi|ukkosen jyrinä; kaiutin|kovaääninen|kovaääniset; vauva|kiljuva vauva|huutava vauva; tykki|kanuuna; blenderi|sähkövatkain|yleiskone; jäämurtaja; huutokauppa; opettaja|opettajan huuto|huutava opettaja""",
    "liikunta": """vauvauinti|vauvajooga|vauvasirkus; koululiikunta|liikuntatunti|koulun liikuntatunti; esteaerobic|naisten jumppa|kuntojumppa|lantionpohjajumppa; bailujumppa|discojumppa|diskojumppa; taitoluistelu|jääbaletti; tanssijumppa|latinojumppa|latinotanssitunti; keppijumppa|kehonpainotreeni|lihaskunto|lihaskuntotreeni|lihaskuntojumppa; senioritanssi|mummojumppa|vanhusten jumppa; paini|painiminen""",
    "hiljaa": """kun vauva nukkuu|nukkuva lapsi|kun lapsi nukkuu|lapsi nukkuu|kun lapset nukkuu; vanhainkoti|palvelutalo|hoitokoti|palvelustalo; kuuntelutehtävä|englannin kuuntelu|kuullunymmärtäminen; naapurit|naapuri nukkuu|taloyhtiön hiljaisuus|kerrostalon hiljaisuus; kun vauva nukkuu|vauvan huone|vauvan huoneessa; kun isä nukkuu|kun äiti nukkuu|kun vanhemmat nukkuu|kun joku nukkuu; puhe|kun joku pitää puhetta|kun pidetään puhetta; piilosilla|kun on piilossa|kun piiloutuu|piiloutuessa; vaaratilanne|vaaran uhatessa|kun on vaarassa; päiväunet|päikkärit|unikoulu; lintujen tarkkailu|linturetki; puhelu|äidin puhelu""",
    "reppusoitin": """kosketinsoitin|pikkupiano; rumpu|minirumpu|pikkurumpu|lelurumpu; ; trumpetti|pikkutrumpetti|minitrumpetti; hang|hang-rumpu|hang drum; shaker|sheikkeri|ravistin""",
    "puusoitin": """puhallinsoitin|puhallin|puupuhallin|puupuhaltimet; jousisoitin|jousisoittimet|kielisoitin|kielisoittimet; koskettimet|kosketinsoitin; vibrafoni|kellopeli; cajon|puulaatikko; marakassit|shakeri|shaker; kitara|puinen kitara""",
    "mikkiammatti": """torimyyjä|myyjä torilla|torikauppias|kauppias; huutokauppias|huutokaupan pitäjä; karaokelaulaja|karaoken vetäjä|karaokepitäjä; liikunnanopettaja|liikunnanohjaaja koulussa|uimaopettaja; kellonsoittaja; politiikan toimittaja|kirjeenvaihtaja|ulkomaantoimittaja; hovikuuluttaja|jäähallin kuuluttaja|kaupan kuulutus; kuuluttaja|juna kuuluttaja|junakuuluttaja|juna-aseman ääni; toimittaja|urheilutoimittaja|musiikkitoimittaja; bingoemäntä|bingo-ohjaaja|bingoisäntä|bingonpitäjä; pappi|seurakunnan työntekijä""",
    "kaiutin": """tietokone|tietsikka|pc; levysoitin|vinyylilevysoitin; televisio|taulutelevisio|älytelevisio|älytv; dvd-soitin|dvd|blu-ray-soitin|vhs|videonauhuri; kaiutin|kovaääninen""",
    "kilisee": """joulukoristeet|joulukuusen pallo|joulukuusen pallot|kuusenkoristeet|kuusenpallot; lasipurkki|hillopurkki|lasipurkit; nappipurkki|napit|nappi; soitin|soittimet|rytmisoitin; kahvilusikka|kahvilusikat; pullonavaaja|korkinavaaja; korut|hopeakorut|kultakorut|korurasia; kello|huonekello|pöytäkello; koiran panta|lemmikin panta|koiran kaulapanta; astianpesukone|tiskikone; kukkaro|rahakukkaro|rahapurkki; laukku|käsilaukku""",
    "narisee": """mummo|vanha mummo; lumi|pakkasella lumi|narskuva lumi; saranat|ruosteiset saranat; nukke|soittorasia; puukenkä|puukengät|huopatossut|parkettilattia; silta|vanha silta; tuoli|tuolinjalat|tuolinjalka|puinen tuoli""",
    "kauhu": """ovi paiskautuu|ovi|pamaus|paukkina; örinä|mörinä|mölinä; huuto|huutoa|huutava nainen; ritinä|rasahdus|ratina; ovikello|ding dong; vauvan jokellus|lapsi|lapset; örinä|zombien ääntely|zombien ääni; kuristusääni|verinen kurlutus|kurlaus; pianomusiikki|pianon pimputus|pianon soittoa; kellon tikitys|tikittävä kello; kaiku|kaikuva ääni; moottorisaha|sahaaminen|sirkkeli""",
    "kouluaani": """koulun kello|välkkäkello|välituntikellot|välkän kello; opettajan ääni|ope huutaa|opettaja huutaa|huutava opettaja|open huuto; huuto|lasten kirkuna|kirkuvat lapset|lasten kiljunta; lautasten kilinä|haarukat|ruokailuvälineet|lusikat|lautasten kolina|haarukoiden kilinä; räppäys|bilemusiikki; koulun kello|koulukello|koulunkello; puhe|naapurin puhe|kaverin puhe|oppilaiden puhe; kännykän soittoääni|kännykän pirinä|kännykän ääni; välitunti|välituntimelu|pihan äänet; pianon soitto|pianonsoitto""",
    "laulu-elain": """lehmä|vasikat; karhu|nallekarhu|karhut; eläin|dinosaurukset; ötökkä|ötökät|hyönteinen""",
    "kevatjuhla": """suvivirsi|suvivirren laulaminen; penkkaripuku|nätti mekko|valkoinen mekko; luokanvalvoja|luokanope; rehtori|opettajan puhe|puheenpito; vanhemmat|liikuttuneet vanhemmat|itkevät vanhemmat; kaverit|kaveri|luokkakaverit|luokkakaveri|ystävä|ystävät|luokkatoverit; juhlavaatteet|valkoiset housut|siistit vaatteet|juhla-asu|juhlapuku|juhlahousut; esitelmä""",
    "kuulosuojaimet": """päiväkodin työntekijä|päiväkodin täti|tarhantäti|hoitaja päiväkodissa|tarhatäti; lentokentän työntekijä|lentokenttävirkailija|lentokenttävirkailijat|lentokoneiden ohjaaja; rakennustyöläinen|raksaäijä|raksaukko|raksajätkä|duunari; muusikko|bändin jäsen; kaivinkoneen kuljettaja|raskaan kaluston kuljettaja|raskaskonekuljettaja; metsuri|moottorisahamies|moottorisahan käyttäjä|moottorisaha; puutarhuri|ruohonleikkuri|nurmikon leikkaus|ruohonleikkuu|nurmikon leikkaaja|ruohon leikkaaja""",
    "aanisana": """paiske; rutistelu; kaakatus|kaakattaa; huuto|huutaa|huutava; tikitys|tikittää|tikittävä; vihellys|viheltää; piippaus|piippaa|piipata; jyskytys|jyskyttää; koputus|koputtaa; loiske|loiskua|loiskuu; liplatus|liplattaa; kuiskaus|kuiskata; pauke|paukkuu|paukkua; kirkuna|kirkua; karjunta|karjua; ulvonta|ulvoa|ulvoo; laulu|laulaa; itku|itkeä|itkee; nauru|nauraa""",
    "elainaani": """kukkuu|ku ku|kuku; viserrys|tirppa|tirskutus|visertää|sirkuttaa; hihihii|hii|hiihaa; haukunta|haukkua|haukkuu; naukuminen|naukuu|maukuu|maukua; ammunta|ammua|lehmä ammuu; kiekuminen|kiekua|kukko kiekaisee; ulvonta|ulvoa|ulvoo; karjunta|karjua|karjuu; kotkotus|kotkottaa|kotkottaminen; kurnutus|kurnuttaa; kehräys|kehrätä; hirnunta|hirnua|hirnuu; määintä|määkiä|määkii; rääkyminen|rääkyä|rääkyy; laulu|laulaa; ulina|ulista; vik|kvik; röhkinä|röhkiä|röhkii; siritys|sirittää; piip|hihnutus; haukunta|koira haukkuu|koiran haukunta|koiran haukku; kukkokiekuu|kukkuluuruu|kukkokiekuuu|kukon kiekuminen|kukkeliku|kukkelikuu; kot kot|kotkotkotkot|kot kot kot kot|kanan kotkotus; muu|muuuu|muuuuu|muu-u|lehmän ammunta; miau|miaau|mjäy|kissan naukuminen|miuku; ulvonta|uuu|auuuu|suden ulvonta|uuuu; ihahaa|ih-hah-haa|ihahahaa|ihahahaha|iihahahaa|hevosen hirnunta; murina|koiran murina; karjunta|leijonan karjunta; piip|hiiren piipitys""",
}

# ---------------------------------------------------------------- koonti
LISAKE = re.compile(r"\s*[(\[](feat|ft\.|with |vain elämää|radio|remix|live|originaali|älä käytä|unitas|remaster|\d{4}|from )[^)\]]*[)\]].*$", re.I)


def siisti(n):
    return LISAKE.sub("", n).strip()


def ehdokkaat(malli, ei):
    """Pelin biisit, joiden nimi osuu malliin; "(feat. X)" ym. lisäkkeet yhdistetään päänimeen."""
    m, p, ulos = re.compile(malli, re.I), re.compile(ei, re.I) if ei else None, {}
    for r in J.biisit():
        n = siisti(r["n"]).replace("’", "'")
        if not n or not m.search(n) or (p and p.search(n)):
            continue
        o = ulos.setdefault(J.avain(n), {"n": n, "a": set()})
        o["a"] |= r["a"] | {r["n"]}
    return ulos


def biisirivit(tunnus):
    _, malli, ei, karki, pois = BIISIT[tunnus]
    v = ehdokkaat(malli, ei)
    for x in pois.split(";"):
        v.pop(J.avain(x), None)
    ylos, uusia, nahty = [], [], set()
    for kohta in re.split(r"[;\n]", karki):
        x = [y.strip() for y in kohta.split("|") if y.strip()]
        if not x:
            continue
        k = J.avain(x[0])
        if k in nahty:
            print("kärjessä kahdesti:", tunnus, x[0])
            continue
        nahty.add(k)
        r = v.pop(k, None)
        if r is None:
            uusia.append(x[0])
            r = {"n": x[0], "a": set()}
        ylos.append({"n": x[0], "a": r["a"] | set(x[1:])})
    ulos, varatut = [], {nrm(r["n"]) for r in ylos} | {nrm(r["n"]) for r in v.values()}
    for i, r in enumerate(ylos + list(v.values())):
        o = {"n": r["n"], "s": round(3000 / (i + 2), 4), "t": []}
        a = {}
        for y in sorted(r["a"], key=lambda y: (len(y), y)):
            if nrm(y) and nrm(y) not in varatut:
                varatut.add(nrm(y))
                a[nrm(y)] = y
        if a:
            o["a"] = list(a.values())
        ulos.append(o)
    return ulos, uusia


def main():
    if sys.argv[1:2] == ["nayta"]:
        t, n = sys.argv[2], int(sys.argv[3])
        v = list(ehdokkaat(*BIISIT[t][1:3]).values())
        print(f"## {t} {len(v)}: " + "; ".join(r["n"] for r in v[:n]))
        return
    listat, kys = {}, []
    for qid, teksti, v in SANAT:
        t = qid[len("s8-sana-"):]
        if t in EI_JAETA:
            v = "; ".join(verbit(x) for x in re.split(r"[;\n]", v) if x.strip())
        v += "; " + LISAT.get(t, "")
        listat[qid] = sanarivit((v,), paikka="paikka" in teksti)
        kys.append({"id": qid, "k": teksti, "l": qid, "p": "lajit", "vajaa": True})
    for t, (teksti, *_, karki, _p) in BIISIT.items():
        r, uusia = biisirivit(t)
        if uusia:
            print("ei pelin listoilla:", t, uusia)
        listat["s8-biisi-" + t] = r
        kys.append({"id": "s8-biisi-" + t, "k": teksti, "l": "s8-biisi-" + t, "p": "biisit"})
    json.dump({"aihe": "s8-uudet", "lahteet": ["käsin koottu yleissanasto", "pelin nykyiset biisilistat"],
               "listat": listat, "kysymykset": kys}, open(ULOS, "w"), ensure_ascii=False, separators=(",", ":"))
    print(len(kys), "kysymystä")


if __name__ == "__main__":
    main()
