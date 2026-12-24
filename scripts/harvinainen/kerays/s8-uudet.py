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
    SANAT.append(("s8-sana-" + tunnus, teksti, vastaukset))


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
  r"(\bguns?\b|gunsho?t|shotgun|gunpowd|gunfire|gunsling|machinegun|\bbullets?\b|\bknife|\bknives|\bswords?\b|pistoo|\bpuukk?o|miek(ka|an|at|k)|\bpommi(n|t|a|tus|in|k\w*)?\b|\w*kivääri|\w*bombs?\b|\bbomber|\brifles?\b|trigger|\barrows?\b|\bnuol(i|et|en)\b|\btykki(n|en)?\b|\btykit|\bt\.?n\.?t\b|\bpistol|dynamite|dynamiit|\baxes?\b|\bkirve|\brevolver|\bblades?\b|\bluo(ti|din|dit|tisade)\b|haulik|\bweapon|\bgrenade|kranaat|\bmissile|\bpyssy|\brynk|\bkeihä|\bspears?\b|\bspear of|\base(en|et|ita|mies|miehet)?\b|\bkalash|\bammukse|\bcannon|\bdagger|\btikari)",
  None, karki="""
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
I Believe I Can Fly; Fly Me to the Moon; Lentävä Kalakukko; Lentäjän poika; Kotkan poikii ilman siipii; Fly Away; Butterfly; Siipirikko; Lennetään; Hei Me Lennetään;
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
Run to the Hills; Juokse Sinä Humma; Walking on Sunshine; These Boots Are Made for Walkin'|These boots are made for walking; I Walk the Line|Walk the Line; Walk This Way;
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
Pieni Rumpali (The Little Drummer Boy)|Pieni rumpali; Minä soitan harmonikkaa; Mandoliinimies; TV:n kokoinen haitari|Teeveen kokoinen haitari; Mr. Tambourine Man; Hanuri;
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

#SANAT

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
