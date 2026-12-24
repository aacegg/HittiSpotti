"""Levyjahdin keruu ya3-uudet: helppoja kysymyksiä biisien ja artistien nimistä säännöllä.

    python3 scripts/harvinainen/kerays/ya3-uudet.py               kirjoittaa data/kerays/ya3-uudet.json
    python3 scripts/harvinainen/kerays/ya3-uudet.py nayta nyt,auto 20   kärjet ilman kirjoittamista

b(tunnus, teksti, malli, ei, kärki, pois, kieli): kieli "fi" tai "ulk" rajaa suomalaisten tai
ulkomaisten artistien biiseihin (pelin perinne- ja kirjainlistat). Muuten kuten x6-uudet.py.
a(tunnus, teksti, ehto, kärki, pois, listat): artistien nimet, ehto on funktio (nimi, tagit).
"""
import importlib.util, json, os, re, sys

TASSA = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location("x6uudet", os.path.join(TASSA, "x6-uudet.py"))
X = importlib.util.module_from_spec(_s)
_s.loader.exec_module(X)
S, J = X.S, X.S.J
ULOS = os.path.join(os.path.dirname(TASSA), "data", "kerays", "ya3-uudet.json")
VERSIO = (r"[(\[][^)\]]*\b(show|versio\w*|version|mix|remix|rmx|live|edit|demo|take \d+|karaoke|instrumental|acoustic|remaster\w*|mono|stereo)\b"
          r"|,$|\bkaraoke\b|\s-\s.*\b(live|mix|remix|version|edit|remaster\w*)\b")
BIISIT, KIELI, ARTISTIT = {}, {}, {}


def b(tunnus, teksti, malli, ei=None, karki="", pois="", kieli=None):
    BIISIT[tunnus] = (teksti, malli, VERSIO + ("|" + ei if ei else ""), karki, pois)
    KIELI[tunnus] = kieli


def a(tunnus, teksti, ehto, karki="", pois="", listat=("artnimi-artistit",)):
    ARTISTIT[tunnus] = (teksti, ehto, karki, pois, listat)


# --- kysymykset
b("nyt", "Nimeä biisi, jonka nimessä on nyt tai now", r"\b(nyt|now)\b", None,
  "Don't Stop Me Now; It's Now or Never; I Can See Clearly Now; If You Leave Me Now; I Think We're Alone Now; Nothing's Gonna Stop Us Now; Better Now; Need You Now; Now You're Gone; Älä tyri nyt; Don't Start Now; Nyt reppuni jupiset riimisi rupiset; Ole hyvä nyt; All Right Now; What About Now; Hold Me Now; Now and Then")
b("auto", "Nimeä biisi, jonka nimessä on auto, ajaa, car, drive tai ride",
  r"\b(autot?|auton|autoa|autolla|autoja|autossa|autostani|autoni|ajaa|ajetaan|aja|ajoin|ajan (?=päivin|autoa|itse|vaan|kotiin|sua|pois)|ajelen|ajellaan|ajelee|cars?|drives?|drivin'?|driving|driver'?s?|drove|rides?|ridin'?|riding|rider|riders)\b", r"\bajan (kuva|henki|kulku|patina|kanssa|hammas)",
  "Sleeping in My Car; Fast Car; Drivers License; Drive My Car; Riders on the Storm; Driving Home for Christmas; Ajetaan tandemilla; Aja hiljaa isi; Shut Up and Drive; Auto jää; Ticket to Ride; Chasing Cars; Drive; Low Rider; I Drove All Night; Ride; Ajoin koko yön; Ride Like the Wind")
b("taalla", "Nimeä biisi, jonka nimessä on täällä, siellä, tuolla, here tai there",
  r"\b(täällä|täälä|siellä|tuolla|here|there|here's|there's|here i'm|there'll)\b", None,
  "Right Here Waiting; Here Comes the Sun; Here I Go Again; I'll Be There; Täällä Pohjantähden alla; Wish You Were Here; There Must Be an Angel (Playing with My Heart)|There must be an angel; Reach Out I'll Be There; Here Without You; I'll Be There for You; Mun koti ei oo täällä; Oo siellä jossain mun; Kuvittele meidät siellä; Here Comes Santa Claus; Hey There Delilah; Say You'll Be There; Right Here in My Arms; Miksei täällä humppa soi; There's Nothing Holdin' Me Back; Let There Be Rock")
b("vain", "Nimeä biisi, jonka nimessä on vain, vaan, only tai just",
  r"\b(vain|vaan|only|just)\b", None,
  "Vain elämää; Just the Way You Are; Paljon onnea vaan; Girls Just Want to Have Fun; Just Dance; I Just Called to Say I Love You; Only You; Just Can't Get Enough; Only Girl (In the World)|Only girl; You're So Vain; Just Give Me a Reason; Just Like a Pill; Minä sinua vaan; Vie mut minne vaan; Mr. Vain; Only Time; Just the Two of Us; Something Just Like This; We've Only Just Begun")
b("ilman", "Nimeä biisi, jonka nimessä on ilman, kanssa, with tai without",
  r"\b(ilman|kanssa|kanssas|kanssani|kanssasi|kaa|with|without)\b", None,
  "With or Without You; Without Me; Without You; Stay with Me; Dance with Somebody; I Wanna Dance with Somebody (Who Loves Me)|I wanna dance with somebody; Dancing with Myself; Ilman sua; Ilman sinua; Stay with You; With a Little Help from My Friends; Die with a Smile; Lucy in the Sky with Diamonds; Killing Me Softly with His Song; What's Love Got to Do with It; You Belong with Me; Rock with You; Sinun kanssasi; Kylmä ilman sua")
b("yksi", "Nimeä biisi, jonka nimessä on yksi tai one", r"\b(yksi|yhden|yhtä|one|one's)\b", None,
  "Another One Bites the Dust; One Way or Another; One; One Love; One Kiss; One More Time; Baby One More Time|...Baby One More Time|Hit Me Baby One More Time; One Last Time; One Moment in Time; We Are One; One Night in Bangkok; One Way Ticket; You're the One That I Want; The One; One and Only; Yhden tähden hotelli; Tarviin vielä yhden yön aikaa; No One; You're Still the One; The One That Got Away; One Dance; One Day")
b("mita", "Nimeä biisi, jonka nimessä on mitä, mikä tai what", r"\b(mitä|mikä|what|what's|whatcha|whats)\b", None,
  "What a Wonderful World; What Is Love; What's Up?|What's up; What's Going On; What's Love Got to Do with It; What Makes You Beautiful; What About Us; What Do You Mean?; What About Now; Look What You Made Me Do; What Was I Made For?; Mitä kuuluu, Marja-Leena?|Mitä kuuluu Marja-Leena; Mitä kuuluu; The Fox (What Does the Fox Say?)|What Does the Fox Say?; Mitä vaan; What a Feeling|Flashdance... What a Feeling; So What; Whatcha Say; What If; That's What Friends Are For; That's What I Like")
b("kuin", "Nimeä biisi, jonka nimessä on kuin tai like", r"\b(kuin|niinku|like|likes)\b", None,
  "Moves Like Jagger; Like a Virgin; Like a Prayer; Smells Like Teen Spirit; Like a Rolling Stone; Just Like a Pill; Someone Like You; I Like to Move It; Walk Like an Egyptian; I Like It; I'm Like a Bird; Something Just Like This; Kuin tuhka tuuleen; Vapaana kuin taivaan lintu; Like Toy Soldiers; Ota minut tällaisena kuin oon; Love Me like You Do; Rise Like a Phoenix; Rock You Like a Hurricane; You Make Me Feel Like a Natural Woman|(You make me feel like) a natural woman")
b("tiedan", "Nimeä biisi, jonka nimessä on tiedän, tietää, know tai knows", r"\b(tiedän|tiedät|tiiän|tiiät|tiiä|tiedä|tietää|tietävät|tiedetään|tiesin|tiesit|tiesi|tietäisin|tietäisit|tietäisi|know|knows|known|knowing|knowin'|knew)\b", None,
  "Somebody That I Used to Know; Sexy and I Know It; I Want to Know What Love Is; I Know You Want Me (Calle Ocho)|I know you want me; I Knew You Were Trouble; Do They Know It's Christmas?; Knowing Me, Knowing You; Tiedän paikan armahan; You Know I'm No Good; How Will I Know; Does Your Mother Know; God Only Knows; You Oughta Know; Ei taida tietää tyttö; Mitä sä siit tiiät; Do I Wanna Know?; Somewhere Only We Know; En tiiä sun nimee; You Know My Name; Everybody Knows")
b("yhdessa", "Nimeä biisi, jonka nimessä on yhdessä, meidän, we tai together", r"\b(meidän|meijän|meitä|meille|meidät|meissä|yhdessä|yhes|we|we'll|we're|we've|together)\b", None,
  "We Are the Champions; We Will Rock You; We Are the World; We Found Love; We Can't Stop; Happy Together; Come Together; We Are Never Ever Getting Back Together; We Didn't Start the Fire; Let's Stay Together; Maailma on tehty meitä varten; We Are Family; We Belong Together; We Don't Talk Anymore; Yhdessä; Kuvittele meidät siellä; All Together Now; When We Were Young; Better Together; We Built This City")
b("saada", "Nimeä biisi, jonka nimessä on can, can't tai could", r"\b(can|can't|cannot|could|couldn't)\b", None,
  "Can You Feel the Love Tonight; I Can't Get No Satisfaction|(I Can't Get No) Satisfaction; Can't Stop the Feeling!; Can't Help Falling in Love; You Can't Hurry Love; I Can See Clearly Now; Can't Get You Out of My Head; We Can't Stop; I Believe I Can Fly; Just Can't Get Enough; Can't Buy Me Love; You Can Leave Your Hat On; If I Could Turn Back Time; Can't Take My Eyes Off You; Can't Stop; Can't Feel My Face; U Can't Touch This; Could You Be Loved; Heaven Can Wait; You Can't Always Get What You Want")
b("kadet", "Nimeä biisi, jonka nimessä on pidä, kosketa, hold tai touch", r"\b(pidä|pidän|pidät|pidetään|pitää|koske|kosketa|kosketat|kosketus|hold|holds|holding|holdin'|touch\w*)\b", None,
  "I Want to Hold Your Hand; Hold the Line; Hold On; Hold My Hand; U Can't Touch This; Touch Me; Hold Me Now; Holding Out for a Hero; Everytime We Touch; Pidä huolta; Tytöt tahtoo pitää hauskaa; Texas Hold 'Em; Hold Back the River; Kosketa mua; World, Hold On; Hold Me; Touch; Pidä kädestä; Touch Me (I Want Your Body)")
b("ylla", "Nimeä biisi, jonka nimessä on yli, alla, over tai under", r"\b(yli|alla|over|under)\b", r"\balla (känsl|fine|mia|radio|domenica|bara|faccia)|\ber alla",
  "Under Pressure; Somewhere Over the Rainbow|Over the Rainbow; Under the Bridge; It's Over; Täällä Pohjantähden alla; Suomen muotoisen pilven alla; Bridge Over Troubled Water; Game Over; Alla vaahterapuun; Syyspihlajan alla; Under the Sea; Down Under; Roll Over Beethoven; Over the Hills and Far Away; I've Got You Under My Skin; Head over Heels; When Love Takes Over; When the Party's Over")
b("kuulla", "Nimeä biisi, jonka nimessä on ääni, kuulla, kuunnella, hear, listen tai sound", r"\b(ääni|äänen|ääntä|äänet|ääniä|äänes(i|sä|tä)|kuule\w*|kuulla|kuulen|kuulet|kuulin|kuulit|kuulee|kuunte\w*|kuunnel\w*|hears?|heard|hearing|listen\w*|sounds?|soundcheck)\b", None,
  "The Sound of Silence; Do You Hear the People Sing?; I Heard It Through the Grapevine; Listen to Your Heart; The Sound of Music; Listen; Kuuntele; Lady (Hear Me Tonight); Kuuleeko yö?; Kun kuuntelen Tomppaa; Kuunnellaan vaan taivasta; Puhu äänellä jonka kuulen; Can You Hear Me; Speed of Sound; Safe and Sound; Music Sounds Better with You; Sound of the Underground")
b("loytaa", "Nimeä biisi, jonka nimessä on löytää, etsiä, find, found tai lost", r"\b(löyd\w*|löyt\w*|löys(?!ä(ä|l\w*)?\b)\w*|etsi\w*|finds?|finding|found|lost)\b", None,
  "We Found Love; I Still Haven't Found What I'm Looking For; Lost; Lost in Space; Lost on You; You've Lost That Lovin' Feelin'; En etsi valtaa loistoa; Lost Boy; Milloinkaan en löydä samanlaista; Mä löysin sut; I Finally Found Someone; Sisältäni portin löysin; Until I Found You; Löytäjä saa pitää; Meit ei löydä kukaan; Lost in France; Lost Without You; Etsit muijaa seuraavaa")
b("loppu", "Nimeä biisi, jonka nimessä on alku, loppu, start, begin tai end", r"\b(alku|alun|alussa|alusta|alkaa|alkoi|alkavat|loppu\w*|lopu\w*|starts?|started|starting|startin'|begins?|beginning|began|beginnings|ends?|ending|endless|ended)\b", None,
  "The End; In the End; We Didn't Start the Fire; Start Me Up; Don't Start Now; It's the End of the World as We Know It (And I Feel Fine)|It's the end of the world as we know it; Endless Love; Älä lopu yö; Wake Me Up When September Ends; End of the Road; West End Girls; Kuinka rakkaus alkoi; Let's Get It Started; Get the Party Started; Dance Me to the End of Love; Onnellinen loppu; Endless Summer; The End of the World; Lapsuuden loppu; My Happy Ending")
b("tosi", "Nimeä biisi, jonka nimessä on totta, totuus, valhe, true, truth, real tai lie", r"\b(totta|totuu\w*|totuut\w*|tosi|valhe\w*|valehtel\w*|valehtele\w*|true|truth|real|really|reality|lies?|liar|lying)\b", None,
  "Hips Don't Lie; The Real Slim Shady; Love the Way You Lie; True Colors; True; Would I Lie to You?; Little Lies; True Love; Reality; You Really Got Me; Do You Really Want to Hurt Me; Have You Ever Really Loved a Woman?; Sad but True; True Blue; Real Love; Liar; Beautiful Liar; Totuus; Karu totuus; Valehtelisin jos väittäisin; Policy of Truth")
b("voima", "Nimeä biisi, jonka nimessä on voima, vahva, heikko, power, strong tai weak", r"\b(voima\w*|voimi\w*|vahv\w*|heik\w*|power\w*|strong\w*|strength|weak\w*|superpower\w*)\b", r"powerpuff",
  "The Power of Love; Stronger; Stronger (What Doesn't Kill You)|What doesn't kill you; The Power; Harder, Better, Faster, Stronger; Säkenöivä voima; Raakaa voimaa; Voimaa ja valoa; Power; Power to the People; Heikolla jäällä; Strong Enough; The Power of Good-Bye; Voimanaiset; Vahva; Voima; Strong; Higher Power; Powerslave")
b("herra", "Nimeä biisi, jonka nimessä on herra, neiti, rouva, lady tai Mr", r"\b(herra\w*|herroj\w*|rouva\w*|neiti|neidin|neito|neitonen|lady|ladies|miss|mr|mister|mrs)\b", r"\b(i|we|you|i'll|gonna|'ll|will|don't|i'm|really|to) miss\b|\bmiss (you|me|ya|the|my|your|this|it|us|him|her)\b",
  "Lady in Black; Mr. Vain; Lady Marmalade; Mrs. Robinson; Mr. Tambourine Man; Mr. Sandman; The Lady in Red; Lady; Lady Madonna; Please Mr. Postman; Mr. Brightside; Cheri, Cheri Lady; Mr. Blue Sky; Neiti kesäheinä; Lady Domina; Mr. Saxobeat; Mr. Lonely; Herra Huu; Suomi-neito; Lady (Hear Me Tonight); Single Ladies (Put a Ring on It)|Single ladies; Dude (Looks Like a Lady)")
b("ihmiset", "Nimeä biisi, jonka nimessä on ihminen, people, human, somebody tai everybody", r"\b(ihmi(nen|se\w*|si\w*|st\w*)|\w+ihminen|ihmiskunta|people|people's|humans?|humanity|somebody|somebody's|everybody|everybody's)\b", None,
  "Somebody to Love; Somebody That I Used to Know; Everybody (Backstreet's Back)|Everybody; Human; Common People; People Are People; Everybody Hurts; Everybody Wants to Rule the World; Power to the People; I Wanna Dance with Somebody; Ihmisten edessä; Ihmisen poika; Kaksi ihmistä; Use Somebody; Somebody Told Me; Shiny Happy People; Ihmisen ikävä toisen luo; Human Nature; Merry Xmas Everybody; Ihminen; People Are Strange")
b("tyo-koulu", "Nimeä biisi, jonka nimessä on työ, koulu, work, job tai school", r"\b(työ|työn|työtä|työt|töitä|töihin|töissä|työmies\w*|työläi\w*|duuni\w*|koulu(?!am[mp]u)\w*|\w+koulu|work|works|working|workin'|worked|workout|job|jobs|schools?|schooldays|schoolboy)\b", None,
  "School's Out; Work; Work from Home; She Works Hard for the Money; Working Class Hero; Work Bitch|Work B**ch; School of Rock; High School; Mä joka päivä töitä teen; Kännissä kotiin, aamulla töihin; We Can Work It Out; Duuni; Kova duuni on rahaa; Mitä tänään koulussa opit; Elämän kova koulu; The Drugs Don't Work; Working Girl; Rock 'n' Roll High School; Why Don't You Get a Job?")
b("apu", "Nimeä biisi, jonka nimessä on apu, auttaa, pelastaa, help tai save", r"\b(apu|apua|avun|auta|auttaa|autan|pelast\w*|help|helping|helpless|helps|save|saved|saves|saving|savior|saviour)\b", None,
  "Help!; Save Tonight; God Save the Queen; Save the Last Dance for Me; Save Your Tears; Help Me; Can't Help Falling in Love; With a Little Help from My Friends; Auta mua; Pelasta maailma; Pelastaja; Last Night a D.J. Saved My Life; Save the World; How to Save a Life; Saving All My Love for You; Save Your Kisses for Me; Mua ei voi pelastaa; Save Me; Help Yourself; Jeesus pelastaa")
b("tama", "Nimeä biisi, jonka nimessä on tämä, tää, this tai that", r"\b(tämä|tää|tän|tämän|tässä|this|that|that's)\b", None,
  "This Is the Life; This Love; That's the Way I Like It; That's Amore; That's What I Like; That's What Friends Are For; Tässä elämä on; Sweet Dreams (Are Made of This); Tässäkö tää oli; This Is Me; Tämä taivas, tämä maa; U Can't Touch This; Somebody That I Used to Know; You're the One That I Want; I Want It That Way; ; Is This Love; This Kiss; Waka Waka (This Time for Africa); Tän kaa")
b("ihana", "Nimeä biisi, jonka nimessä on ihana, söpö, pretty tai lovely", r"\b(ihan(a|aa|an|at|ia|in|inta|alla|ista|uus|uutta)|söpö\w*|pretty|lovely)\b", None,
  "Oh, Pretty Woman|Pretty Woman; Pretty Fly (for a White Guy)|Pretty fly; Lovely; Lovely Day; Ihanaa Leijonat, ihanaa; Pretty Vacant; Isn't She Lovely; Maailman ihanin; Ihmeiden aika (Isn't She Lovely)|Ihmeiden aika; Ihana; Lovely Rita; Söpö; Ihana kipu; Oi mikä ihana ilta; Where Do You Go To (My Lovely)?; Pretty Boys; Ihanaa")
b("viela", "Nimeä biisi, jonka nimessä on vielä, enää, more tai still", r"\b(vielä|viel|vieläkin|enää|enään|enempää|more|still|anymore)\b", None,
  "One More Time; Baby One More Time; Still Loving You; I Still Haven't Found What I'm Looking For; More Than Words; More Than a Feeling; We Don't Talk Anymore; I'm Still Standing; Still; Still D.R.E.; Vielä on kesää jäljellä; Tarviin vielä yhden yön aikaa; Oo vielä sekunnin mun; Tuun viel himaan; You're Still the One; Feel It Still; Kiss Me More; More Than a Woman; Yesterday Once More; Gimme More; More; Onko vielä aikaa?")
b("kuva", "Nimeä biisi, jonka nimessä on kuva, peili, picture, photo tai mirror", r"\b(kuv(a|an|at|ia|assa|aa)|valoku\w+|\w+kuva|\w+kuvia|peili\w*|(?<!motion )pictures?|photos?|photographs?|mirrors?|mirrorball)\b", r"\b(hehkuva|maukuva|haukkuva|nukkuva|hehkuvia|liikkuva|jatkuva|sekuva|purkuva|hakkuva)",
  "Man in the Mirror; Photograph; Peilikuva; Mirrors; Picture of You; Pictures of You; Valokuva; Kuva; Picture; Koko kuva; Kasvot peilissä; Mirrorball; Poikien kuvat; Elokuva; Kuvia; Peili; Valokuvia; Mirror; Haavekuva")
b("ulk-b", "Nimeä ulkomainen biisi, jonka nimi alkaa B-kirjaimella", r"^\W*b", None,
  "Bohemian Rhapsody; Billie Jean; Bad Romance; Beat It; Blinding Lights; Born This Way; Baby One More Time|...Baby One More Time; Barbie Girl; Bad; Bad Guy; Believe; Beautiful Day; Believer; Baby; Born in the U.S.A.; Back to Black; Back in Black; Brother Louie; Big in Japan; Blowin' in the Wind", kieli="ulk")
b("ulk-c", "Nimeä ulkomainen biisi, jonka nimi alkaa C-kirjaimella", r"^\W*c", None,
  "Crazy; Creep; Cheri, Cheri Lady; Chandelier; California Gurls; Candle in the Wind; Can't Stop the Feeling!; Californication; Cotton Eye Joe|Cotton-Eyed Joe; Can You Feel the Love Tonight; Crazy in Love; Careless Whisper; Call Me Maybe; Cheap Thrills; Come Together; Caribbean Queen; Can't Get You Out of My Head; Counting Stars; Clocks; Circles", kieli="ulk")
b("ulk-d", "Nimeä ulkomainen biisi, jonka nimi alkaa D-kirjaimella", r"^\W*d", None,
  "Dancing Queen; Despacito; Don't Stop Me Now; Diamonds; Don't Stop Believin'; Don't Worry, Be Happy; Don't Cry; Dynamite; Daddy Cool; Dream On; Don't Speak; Drivers License; Dance Monkey; Don't Start Now; Da Da Da; Desert Rose; Die with a Smile; Diamonds Are a Girl's Best Friend; Dirty Diana; Dreams", kieli="ulk")
b("ulk-w", "Nimeä ulkomainen biisi, jonka nimi alkaa W-kirjaimella", r"^\W*w", None,
  "We Will Rock You; We Are the Champions; Waterloo; Wonderwall; Wake Me Up!|Wake Me Up; What a Wonderful World; What Is Love; We Are the World; Waka Waka (This Time for Africa)|Waka Waka; With or Without You; Whenever, Wherever; Wrecking Ball; Wish You Were Here; Wannabe; Wake Me Up Before You Go-Go; Wind of Change; Watermelon Sugar; Without Me; Wicked Game; Womanizer", kieli="ulk")
b("ulk-i", "Nimeä ulkomainen biisi, jonka nimi alkaa I-kirjaimella", r"^\W*i", None,
  "Imagine; I Will Always Love You; I Want to Break Free; It's My Life; I Will Survive; I Want It That Way; Irreplaceable; I Kissed a Girl; I Gotta Feeling; It's Raining Men; In the End; I'm Yours; I Was Made for Lovin' You; I Just Called to Say I Love You; I Don't Want to Miss a Thing; Informer; In the Ghetto; I Wanna Dance with Somebody (Who Loves Me)|I Wanna Dance with Somebody; Ice Ice Baby; Iris", kieli="ulk")
b("ulk-r", "Nimeä ulkomainen biisi, jonka nimi alkaa R-kirjaimella", r"^\W*r", None,
  "Rolling in the Deep; Rhythm Is a Dancer; Ring of Fire; Rock Around the Clock; Respect; Radio Ga Ga; Roar; Rasputin; Rivers of Babylon; Rehab; Red Red Wine; Rocket Man (I Think It's Going to Be a Long, Long Time)|Rocket Man; Run to the Hills; Right Here Waiting; Rock You Like a Hurricane; Run the World (Girls)|Run the World; Rude Boy; Radioactive; Rockstar; Rapper's Delight", kieli="ulk")
b("ulk-n", "Nimeä ulkomainen biisi, jonka nimi alkaa N-kirjaimella", r"^\W*n", None,
  "Never Gonna Give You Up; Nothing Else Matters; No Woman, No Cry; November Rain; Nothing Compares 2 U|Nothing Compares to You; Numb; Night Fever; New York, New York; Nothing's Gonna Stop Us Now; No Limit; Nikita; New Rules; New Year's Day; No Time to Die; Nights in White Satin; Not Afraid; Non, je ne regrette rien; Never Say Never", "", kieli="ulk")
b("ulk-g", "Nimeä ulkomainen biisi, jonka nimi alkaa G-kirjaimella", r"^\W*g", None,
  "Gangnam Style; Gimme! Gimme! Gimme! (A Man After Midnight)|Gimme Gimme Gimme; Girls Just Want to Have Fun; Get Lucky; Gangsta's Paradise; God Save the Queen; Gloria; Girls Like You; Galway Girl; Gimme More; God's Plan; Good Vibrations; Georgia on My Mind; Grenade; Great Balls of Fire; Goodbye Yellow Brick Road; Get Back; Greatest Love of All; Give It Away; Good 4 U", kieli="ulk")
b("ulk-f", "Nimeä ulkomainen biisi, jonka nimi alkaa F-kirjaimella", r"^\W*f", None,
  "Flowers; Firework; Fernando; Forever Young; Faded; Fix You; Fear of the Dark; Fade to Black; Freed from Desire; Fast Car; Fame; Feel; Feel Good Inc.; Felicità; Frozen; Flashdance... What a Feeling|What a Feeling; For Whom the Bell Tolls; Fairytale; Footloose", "Freestyler", kieli="ulk")
b("fi-r", "Nimeä suomalainen biisi, jonka nimi alkaa R-kirjaimella", r"^\W*r", None,
  "Romeo ja Julia; Rentun ruusu; Rakkaus on lumivalkoinen; Rakastuin mä looseriin; Ram Pam Pam; Rusketusraidat; Rakkauslaulu; Rantahärkä; Rahan takii; Ravistettava ennen käyttöä; Rikki mutta riittävä; Ruoska; Rakkaalleni; Rakkauden ammattilainen; Ryysyranta; Rio ohoi; Raparperitaivas; Reggaemiehen lauantai; Robotti-Rock; Rin Tin Tin", kieli="fi")
b("fi-n", "Nimeä suomalainen biisi, jonka nimi alkaa N-kirjaimella", r"^\W*n", None,
  "Nemo; Naurava kulkuri; Nuoruus on seikkailu; Nahkatakkinen tyttö; Nummela; Nettiin; Nuori rakkaus; Näitä polkuja tallaan; Nuorgam; Njet njet; Nyt reppuni jupiset riimisi rupiset; Nää yöt ei anna armoo; Nti Groove; Näin se kesäloma toimii; Nutellaa ja jutellaa; Neljä vuodenaikaa; Nyt on lähtö; Nimeni on Dingo; Niin paljon me teihin luotettiin; Nössö", kieli="fi")
b("fi-i", "Nimeä suomalainen biisi, jonka nimi alkaa I-kirjaimella", r"^\W*i", None,
  "In the Shadows; Ich komme; Ihmisten edessä; Ikuinen vappu; Ingalsin Laura; Ikkunaprinsessa; It's Crazy It's Party; Ihmisen poika; Itkisitkö onnesta?; Isoisän olkihattu; Ihme ja kumma; Ikävä; Iholla; Ihmisenpyörä; Ilves; Illan varjoon himmeään; It Snows in Hell; Ihanaa Leijonat, ihanaa; Intiaanin sotahuuto; In Joy and Sorrow", "Isoisän hinttipussi", kieli="fi")

b("alku-you", "Nimeä biisi, jonka nimi alkaa sanalla You (käy myös You're tai You've)", r"^\W*(you|you're|you've|you'll|you'd)\b", None,
  "You're Beautiful; You're the One That I Want; You Can't Hurry Love; You're My Heart, You're My Soul; You Never Can Tell; You Give Love a Bad Name; You Really Got Me; You've Got a Friend; You've Lost That Lovin' Feelin'; You Belong with Me; You Shook Me All Night Long; You're So Vain; You Know I'm No Good; You're Still the One; You Can Leave Your Hat On; You've Got a Friend in Me; You Raise Me Up; You Are Not Alone; You Can't Always Get What You Want; You Sexy Thing")
b("alku-my", "Nimeä biisi, jonka nimi alkaa sanalla My", r"^\W*my\b", None,
  "My Heart Will Go On; My Girl; My Way; My Generation; My Humps; My Immortal; My Sharona; My Bonnie; My Sweet Lord; My All; My Favorite Things; My Boy Lollipop; My Universe; My Happy Ending; My Number One; My Prerogative; My Life; My Name Is; My Love; My House")
b("alku-love", "Nimeä biisi, jonka nimi alkaa sanalla Love", r"^\W*love\b", None,
  "Love Me Tender; Love Me Do; Love Me like You Do; Love Story; Love Is All Around; Love the Way You Lie; Love Yourself; Love on Top; Love Never Felt So Good; Love Will Tear Us Apart; Love Is in the Air; Love Hurts; Love Shack; Love to Hate You; Love Me Again; Love Me Now; Love Generation; Love Is a Battlefield; Love of My Life; Love Bites")
b("alku-we", "Nimeä biisi, jonka nimi alkaa sanalla We (käy myös We're tai We'll)", r"^\W*(we|we're|we've|we'll|we'd)\b", None,
  "We Are the Champions; We Will Rock You; We Are the World; We Found Love; We Can't Stop; We Are Never Ever Getting Back Together; We Didn't Start the Fire; We Are Family; We Belong Together; We Don't Talk Anymore; We Built This City; We Are Young; We're Not Gonna Take It; We Can Work It Out; We Are One; We Are the People; We Like to Party; We Don't Need Another Hero; We'll Meet Again")
b("alku-ei-en", "Nimeä suomalainen biisi, jonka nimi alkaa sanalla ei tai en", r"^\W*(ei|en)\b", None,
  "Ei tippa tapa; Ei rakkaus kulu käyttämällä; Ei kenenkään maa; Ei elämästä selviä hengissä; Ei taida tietää tyttö; En kommentoi; Ei suomalaiset tanssi; Ei pystyny hengittää; En haluu kuolla tänä yönä; En etsi valtaa loistoa; Ei riidellä enää; Ei kauniimpaa; Ei saa surettaa; En tahdo sinua enää; En pelkää pimeää; Ei susta huomaa; Ei sinusta; Ei aikaa; En kerro kuinka jouduin naimisiin; En oo käyny Irlannissa", kieli="fi")
b("alku-ma", "Nimeä suomalainen biisi, jonka nimi alkaa sanalla mä tai minä", r"^\W*(mä|mää|minä)\b", None,
  "Minä suojelen sinua kaikelta; Minä ja hän; Mä haluun viihdyttää; Mä joka päivä töitä teen; Minä sinua vaan; Mä hiihdän; Minä olen muistanut; Mä en pelkää; Mää ja Tapparan mies; Mä meen; Minä rakastan sua; Mä haluan sun; Minä olen, sinä olet; Mä löysin sut; Minä toivon; Mä elän taas; Mä jäin kii; Minä soitan harmonikkaa (Pesenka Krokodila Geny)|Minä soitan harmonikkaa; Mä tanssin hullun lailla; Minä Tarzan, sinä Jane", kieli="fi")
b("alku-sa", "Nimeä suomalainen biisi, jonka nimi alkaa sanalla sä tai sinä", r"^\W*(sä|sää|sinä)\b", None,
  "Sä kuljetat mua; Sinä ansaitset kultaa; Sinä ja minä; Sinä olet kaunis; Sä kuulut päivään jokaiseen; Sä huudat; Sinä; Sä et ole yksin; Sinä & Hän|Sinä ja hän; Sinä 4ever; Sä et oo enää mun; Sinä olet minun; Sinä olet minä; Sinä lähdit pois; Sä minut syttymään saat; Sä et ole hullu; Sä tarviit paremman kuin mä; Sinä ja se poitsu; Sä olet kaunis", kieli="fi")
b("fi-loppu-a", "Nimeä suomalainen biisi, jonka nimi päättyy A-kirjaimeen", r"a\W*(\([^)]*\))?\W*$", None,
  "Cha Cha Cha; Satumaa; Finlandia; Timantit on ikuisia; Satulinna; Murheellisten laulujen maa; Romeo ja Julia; Suomen muotoisen pilven alla; Volga; Kipua; Pohjois-Karjala; Ingalsin Laura; Unelmia ja toimistohommia; Kersantti Karoliina; Joku raja; Odota; Älä droppaa mun tunnelmaa; Telepatiaa; Cicciolina; Ruoska", kieli="fi")
b("fi-loppu-i", "Nimeä suomalainen biisi, jonka nimi päättyy I-kirjaimeen", r"i\W*(\([^)]*\))?\W*$", None,
  "Beibi; Paratiisi; Lintu ja lapsi; Sokka irti; Työmiehen lauantai; Peto on irti; Surun pyyhit silmistäni; Silkkii; Poika nimeltä Päivi; Naurava kulkuri; Rahan takii; Uusi aamunkoi; Asfalttiprinssi; Ankkurinappi; Sutsisatsi; Kyläbaari; Viimeinen mammutti; En kommentoi; Lautturi; Jippikayjei", kieli="fi")
b("fi-loppu-n", "Nimeä suomalainen biisi, jonka nimi päättyy N-kirjaimeen", r"n\W*(\([^)]*\))?\W*$", None,
  "Katson sineen taivaan; Missä muruseni on; Aikuinen nainen; Lumi teki enkelin eteiseen; Olen suomalainen; Rakkaus on lumivalkoinen; Rakastuin mä looseriin; Kuka keksi rakkauden; Myrskyn jälkeen; Alla vaahterapuun; Kulkuri ja joutsen; Puhu äänellä jonka kuulen; Mä joka päivä töitä teen; Malagaan; Sukkula Venukseen; Ylivoimainen; On niin helppoo olla onnellinen; Väliaikainen; Morsian; Hän", kieli="fi")
b("fi-loppu-t", "Nimeä suomalainen biisi, jonka nimi päättyy T-kirjaimeen", r"t\W*(\([^)]*\))?\W*$", None,
  "Rusketusraidat; Kitara, taivas ja tähdet; Tähdet, tähdet; Pojat; Laivat; Kesäkaverit; Junat ja naiset; Älä tyri nyt; Toiset mimmit; Joutsenet; Leijat; Valot; Supernaiset; Siniset tikkaat; Sankarit; Aikuisten rannekkeet; Hevimetallisarvet; Koneeseen kadonnut; Kyyneleet; Njet njet", kieli="fi")

b("ulk-loppu-y", "Nimeä ulkomainen biisi, jonka nimi päättyy Y-kirjaimeen", r"y\W*(\([^)]*\))?\W*$", None,
  "Bohemian Rhapsody; Yesterday; Happy; Crazy; Baby; No Woman, No Cry; Don't Worry, Be Happy; I Want It That Way; Dance Monkey; Sorry; Don't Cry; My Way; Sunday Bloody Sunday; I Wanna Dance with Somebody; Money, Money, Money; Cheri, Cheri Lady; Love Story; The Real Slim Shady; Bad Guy; Born This Way", kieli="ulk")
a("artisti-tupla", "Nimeä suomalainen artisti tai yhtye, jonka nimessä on tuplakirjain (esim. ll)", lambda n, t: bool(re.search(r"([a-zåäö])\1", n.lower())),
  "Haloo Helsinki!; Eppu Normaali; Käärijä; Antti Tuisku; Danny; Sanni; Irwin Goodman; Kaija Koo; Jenni Vartiainen; Matti ja Teppo; Vesa-Matti Loiri; Jari Sillanpää; Arttu Wiskari; Cheek; Ville Valo; Neljä Ruusua; PMMP; Anna Puu; Hassisen Kone; Leevi and the Leavings", listat=("suomalaiset", "suomi-artistit"))
a("artisti-loppuu-s", "Nimeä artisti tai yhtye, jonka nimi päättyy S-kirjaimeen", lambda n, t: n.lower().endswith("s"),
  "The Beatles; The Rolling Stones; Kiss; Guns N' Roses; Hurriganes; The Rasmus; Backstreet Boys; Spice Girls; Britney Spears; Teflon Brothers; Bruno Mars; Red Hot Chili Peppers; Leningrad Cowboys; Leevi and the Leavings; Harry Styles; Hanoi Rocks; Bryan Adams; Eagles; Bee Gees; Jonas Brothers")
a("artisti-loppuu-e", "Nimeä artisti tai yhtye, jonka nimi päättyy E-kirjaimeen", lambda n, t: n.lower().endswith(("e", "é")),
  "Adele; Prince; David Bowie; Roxette; Europe; Ariana Grande; Beyoncé; Avril Lavigne; Darude; Hassisen Kone; Viikate; Ozzy Osbourne; Depeche Mode; Deep Purple; Drake; Muse; Justin Timberlake; Amy Winehouse; Kylie Minogue; Smokie")
a("artisti-loppuu-y", "Nimeä artisti tai yhtye, jonka nimi päättyy Y-kirjaimeen", lambda n, t: n.lower().endswith("y"),
  "Elvis Presley; Danny; Bob Marley; Coldplay; Freddie Mercury; Katy Perry; Paul McCartney; Green Day; Mariah Carey; Lana Del Rey; Rick Astley; Moby; Chuck Berry; Haddaway; Hausmylly; Bad Bunny; Buddy Holly; Bill Haley; Thin Lizzy; Shaggy")
a("artisti-fi-loppuu-t", "Nimeä suomalainen artisti tai yhtye, jonka nimi päättyy T-kirjaimeen", lambda n, t: n.lower().endswith("t"),
  "Fröbelin Palikat; Maustetytöt; Lapinlahden Linnut; Sielun Veljet; Turmion Kätilöt; Don Huonot; Eläkeläiset; Souvarit; Isac Elliot; Smurffit; Gasellit; Nylon Beat; Tavaramarkkinat; Kuunkuiskaajat; Pertti Kurikan Nimipäivät; Topmost; Tippa-T; Paperi T; Pariisin Kevät; Tarot; Battle Beast", "", listat=("suomalaiset", "suomi-artistit"))
# --- koonti


def artistiehdokkaat(t):
    _, ehto, karki, pois, listat = ARTISTIT[t]
    ei, m = {S.nrm(x) for x in pois.split(";")}, {}
    for l in listat:
        for i, r in enumerate(J.lista(l)):
            k = S.nrm(r["n"])
            if k in ei or not ehto(r["n"].replace("’", "'"), r["t"]):
                continue
            o = m.setdefault(k, {"n": r["n"], "s": 0, "a": set()})
            o["s"], o["a"] = o["s"] + 1 / (i + 2), o["a"] | r["a"]
    v = sorted(m.values(), key=lambda r: -r["s"])
    ylos = [S.nrm(x) for x in karki.split(";") if x.strip()]
    puuttuu = [x for x in ylos if x not in m]
    if puuttuu:
        print("artisti puuttuu:", t, puuttuu)
    return sorted(v, key=lambda r: ylos.index(S.nrm(r["n"])) if S.nrm(r["n"]) in ylos else 999)


def artistirivit(t):
    v = artistiehdokkaat(t)
    varatut, ulos = {S.nrm(r["n"]) for r in v}, []
    for i, r in enumerate(v):
        o = {"n": r["n"], "s": round(3000 / (i + 2), 4), "t": []}
        al = [x for x in sorted(r["a"]) if S.nrm(x) not in varatut]
        varatut |= {S.nrm(x) for x in al}
        if al:
            o["a"] = al
        ulos.append(o)
    return ulos


_kielet, _kaikki, POISTETUT = {}, J.biisit, []


def muut(kieli):
    """Tyyli-, maa- ja artistilistat, joiden biisit ovat varmasti ulkomaisia (ulk) tai suomalaisia (fi)."""
    n = sorted({f.split(".")[0] for f in os.listdir(os.environ["HARV_PELI"])})
    ulk = [x for x in n if re.match(r"ulkom-.*biisi$|bm-|perinne-ulk-|biisit-(abba|queen|the-beatles)$|teema-eurodance-biisi$", x)]
    return ulk if kieli == "ulk" else [x for x in n if x.startswith("biisit-") and x not in ulk]


def kaikki_biisit():
    """J.biisit() ja sen perään muilla listoilla olevat biisit."""
    if None not in _kielet:
        v = list(_kaikki())
        on = {J.avain(r["n"]) for r in v}
        _kielet[None] = v + [r for k in ("ulk", "fi") for r in kielen_biisit(k) if J.avain(r["n"]) not in on]
    return _kielet[None]


def kielen_biisit(kieli):
    """Biisit kielen (artistin kotimaan) mukaan. Molemmilla listoilla olevat jäävät kumpaankin."""
    if kieli not in _kielet:
        m = {}
        for lid in ["uudet-kirjain-" + kieli, "perinne-biisit-" + kieli, "hitit-biisit"] + muut(kieli):
            for i, r in enumerate(J.lista(lid)):
                if lid == "hitit-biisit" and ("ulko" if kieli == "ulk" else "suomi") not in r["t"]:
                    continue
                d = m.setdefault(J.avain(r["n"]), {"n": r["n"], "s": 0, "a": set()})
                d["s"], d["a"] = d["s"] + 3000 / (i + 2), d["a"] | r["a"]
        _kielet[kieli] = sorted(m.values(), key=lambda r: (-r["s"], r["n"]))
    if kieli == "ulk":   # suomalaisten artistien omat biisit pois, ellei nimi ole myös ulkomainen hitti
            fi = {J.avain(r["n"]) for r in J.lista("perinne-biisit-fi") if "suomeksi" in r["t"] and re.search(
                r"[äö]|rakkau|rakast|taan\b|^nuori|poika$|nolla|nauha|uuteni|^raatteen|^rummun|^nousin|^nostan", r["n"].lower()) and not re.search(r"\bnär|nattf", r["n"].lower())}
            fi |= {J.avain(x) for x in ("Freestyler", "In the Shadows", "It's Crazy It's Party", "First Day of My Life", "It Snows in Hell", "Funeral Song", "Ice Cold as Fire")}
            fi -= {J.avain(r["n"]) for r in J.lista("hitit-biisit") if "ulko" in r["t"]}
            fi -= {J.avain(r["n"]) for l in muut("ulk") if re.match("bm-|biisit-", l) for r in J.lista(l)}
            POISTETUT.extend(r["n"] for r in _kielet[kieli] if J.avain(r["n"]) in fi)
            _kielet[kieli] = [r for r in _kielet[kieli] if J.avain(r["n"]) not in fi]
    return _kielet[kieli]


def biisirivit(t):
    J.biisit = (lambda: kielen_biisit(KIELI[t])) if KIELI[t] else kaikki_biisit
    # kärjen aliakset pois omina vastauksinaan ("Hit Me Baby One More Time" = "Baby One More Time")
    te, malli, ei, karki, pois = BIISIT[t]
    al = [y for x in re.split(r"[;\n]", karki) for y in x.split("|")[1:] if J.avain(y) != J.avain(x.split("|")[0])]
    S.BIISIT = {t: (te, malli, ei, karki, ";".join([pois] + al))}
    return S.biisirivit(t)


def main():
    if sys.argv[1:2] == ["nayta"]:
        for t in sys.argv[2].split(","):
            v, uusia = biisirivit(t) if t in BIISIT else (artistirivit(t), [])
            print("##", t, len(v), "EI LISTOILLA:" + str(uusia) if uusia else "", "; ".join(r["n"][:45] for r in v[:int(sys.argv[3])]))
        return
    listat, kys = {}, []
    for t, (teksti, malli, _, karki, _p) in BIISIT.items():
        X.tarkista(t, malli, karki)
        r, uusia = biisirivit(t)
        if uusia:
            print("ei pelin listoilla:", t, uusia)
        listat["s8-biisi-" + t] = r
        kys.append({"id": "s8-biisi-" + t, "k": teksti, "l": "s8-biisi-" + t, "p": "biisit"})
    for t, (teksti, *_) in ARTISTIT.items():
        listat["s8-" + t] = artistirivit(t)
        kys.append({"id": "s8-" + t, "k": teksti, "l": "s8-" + t, "p": "maailma"})
    json.dump({"aihe": "ya3-uudet", "lahteet": ["pelin nykyiset biisi- ja artistilistat"],
               "listat": listat, "kysymykset": kys}, open(ULOS + ".tmp", "w"), ensure_ascii=False, separators=(",", ":"))
    json.load(open(ULOS + ".tmp"))
    os.replace(ULOS + ".tmp", ULOS)
    print("; ".join(f"{t.replace('s8-', '')} {len(r)}" for t, r in listat.items()))
    print(len(kys), "kysymystä", "ALLE 150: " + str([t for t, r in listat.items() if len(r) < 150]))


if __name__ == "__main__":
    main()
