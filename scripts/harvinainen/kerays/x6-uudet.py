"""Levyjahdin keruu x6-uudet: helppoja kysymyksiä biisien ja artistien nimistä säännöllä.

    python3 scripts/harvinainen/kerays/x6-uudet.py              kirjoittaa data/kerays/x6-uudet.json
    python3 scripts/harvinainen/kerays/x6-uudet.py nayta rikki 60   ehdokkaat ilman kirjoittamista

b(tunnus, teksti, malli, ei, kärki, pois): kuten s8-uudet.py, jonka funktioita käytetään.
a(tunnus, teksti, malli, kärki): sama artistien nimille, listana artnimi-artistit.
"""
import importlib.util, json, os, re, sys

TASSA = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location("s8uudet", os.path.join(TASSA, "s8-uudet.py"))
S = importlib.util.module_from_spec(_s)
_s.loader.exec_module(S)
ULOS = os.path.join(os.path.dirname(TASSA), "data", "kerays", "x6-uudet.json")
BIISIT, ARTISTIT = {}, {}


def b(tunnus, teksti, malli, ei=None, karki="", pois=""):
    # saman biisin versiot pois hännästä: "Hound Dog (Dinner Show)"
    versio = r"[(\[][^)\]]*\b(show|versio\w*|version|mix|remix|rmx|live|edit|demo|take \d+|karaoke|instrumental|acoustic)\b|,$|\bkaraoke\b"
    BIISIT[tunnus] = (teksti, malli, versio + ("|" + ei if ei else ""), karki, pois)


def a(tunnus, teksti, malli, karki="", tagi=None, pois=""):
    ARTISTIT[tunnus] = (teksti, malli, karki, tagi, pois)


# --- kysymykset
b("koira-kissa", "Nimeä biisi, jonka nimessä on koira, kissa, dog tai cat",
  r"\b(koir(a|an|at|aa|ia|ien|alle|asta|ani|anpentu\w*)|kissa(n|t|a|lle|sta|ni)?|kissoja|kissojen|dogs?|doggy|doggie|doggystyle|cats?)\b", None,
  "Who Let the Dogs Out; Hound Dog; Stray Cat Strut; Black Cat; I Wanna Be Your Dog; Atomic Dog; Cat's in the Cradle; Dog Days Are Over; Kissa vieköön; Everybody Wants to Be a Cat")
b("lintu", "Nimeä biisi, jonka nimessä on lintu tai bird",
  r"(\blinnu\w*|\blintu(?!koto)\w*|\blintuj\w*|\w+lintu\b|\w+linnut\b|\b\w*birds?\b|\bbirdie\b|\bbirdland\b)", None,
  "Lintu ja lapsi; Free Bird; Blackbird; Three Little Birds; I'm Like a Bird; Birds of a Feather; Songbird; Bird Set Free; Surfin' Bird; Mockingbird")
b("ruusu", "Nimeä biisi, jonka nimessä on ruusu, kukka, rose tai flower",
  r"\b(\w*ruusu(?!vuori)\w*|\w*kukka(?!ro)\w*|kuki(n|t|sta|lla|lle|ssa)|kukkii|roses?|flowers?)\b", None,
  "Flowers; Kiss from a Rose; La vie en rose; Miljoona ruusua; Bed of Roses; Every Rose Has Its Thorn; Desert Rose; Where Have All the Flowers Gone; The Rose; Ruusut", "Petri Ruusunen")
b("kuningas", "Nimeä biisi, jonka nimessä on kuningas, prinsessa, king, queen tai prince",
  r"\b(\w*kuninga\w*|\w*kuninka\w*|prinsess\w*|prinssi\w*|prinssin|kings?|queens?|prince|princes|princess|princesses)\b", None,
  "Dancing Queen; Killer Queen; King of Pain; Prinsessalle; Kuningaskobra; God Save the Queen; Kings & Queens; King of the Road; Caribbean Queen")
b("ota-anna", "Nimeä biisi, jonka nimessä on ota, anna, take, give tai gimme",
  r"\b(ota|otan|ottaa|otat|otetaan|ottakaa|anna|annan|annat|antaa|annetaan|antakaa|take|takes|taking|takin'|taken|give|gives|giving|given|gimme)\b", None,
  "Take On Me; Gimme! Gimme! Gimme! (A Man After Midnight)|Gimme gimme gimme; Never Gonna Give You Up; Take a Chance on Me; Anna mulle tähtitaivas; Take Me Home, Country Roads; You Give Love a Bad Name; Take Me to Church; Äiti anna anteeks; Give Me Everything")
b("menna", "Nimeä biisi, jonka nimessä on mennä, lähteä, go tai leave",
  r"\b(mennä|menen|menet|menee|mennään|menevät|menin|meni|menny|mennyt|meen|meet|mee|menköön|menoksi|lähteä|lähde|lähden|lähdet|lähtee|lähdetään|lähti|lähdin|lähtis\w*|lähtenyt|go|goes|going|goin'|gone|leave|leaves|leaving|leavin')\b", None,
  "My Heart Will Go On; Wake Me Up Before You Go-Go; Let It Go; Go West; Se ei mee pois; The Show Must Go On; Should I Stay or Should I Go; Go Your Own Way; Leaving on a Jet Plane", "Nothing's Gonna Stop Us Now")
b("sweet", "Nimeä biisi, jonka nimessä on sweet, sugar, honey, candy tai karkki",
  r"\b(sweet|sweets|sweeter|sweetest|sweetheart|sweetie|sugar|honey|candy|candyman|karkki\w*|karkit|karkin|namu\w*|sugababe)\b", None,
  "Sweet Dreams (Are Made of This)|Sweet dreams; Sweet Child o' Mine; Sweet Home Alabama; Sugar, Sugar|Sugar sugar; Sweet Caroline; Candy Shop; Honey, Honey; Sugar; Candy; Sweet but Psycho")
b("takaisin", "Nimeä biisi, jonka nimessä on takaisin, taas, back tai again",
  r"\b(takaisin|takas|taas|back|again)\b", None,
  "Back in Black; Back to Black; I'll Be Back; Get Back; Back for Good; Baby Come Back; Everybody (Backstreet's Back); Here I Go Again; Let's Twist Again; On the Road Again; Taas on aika", "Taas on aika")
b("rikki", "Nimeä biisi, jonka nimessä on rikki, särkynyt, särkyä, break tai broken",
  r"\b(rikki|rikkinäi\w*|särky\w*|särje\w*|särj\w*|särki\w*|\w*break\w*|broken\w*|broke)\b", None,
  "Boulevard of Broken Dreams; Un-Break My Heart; I Want to Break Free; Achy Breaky Heart; Särkyneiden sydänten kulmakunta; Heartbreak Hotel; Sun särkyä anna mä en; Heartbreaker; Break My Heart; Rikkinäinen prinsessa")
b("usko-toivo", "Nimeä biisi, jonka nimessä on usko, toivo, believe, faith tai hope",
  r"\b(usko(?!t)\w*|uskot|toivo\w*|toivei\w*|toive\w*|believ\w*|faith\w*|hope\w*|hoping|hopin')\b", r"\btoivot(tav|on)",
  "Believe; Don't Stop Believin'|Don't stop believing; I'm a Believer; I Believe I Can Fly; Faith; Keep the Faith; I Believe in a Thing Called Love; Toiveiden tynnyri; Hope; Uskon", "Uskonto")
b("ovi", "Nimeä biisi, jonka nimessä on ovi, ikkuna, door tai window",
  r"\b(ovi|oven|ovet|ovea|ovella|ovelta|ovelle|ovien|ikkuna\w*|doors?|\w*doors?|windows?)\b", r"\bmoldoor",
  "Knockin' on Heaven's Door")
b("odottaa", "Nimeä biisi, jonka nimessä odotetaan (esim. odota tai wait)",
  r"\b(odot\w*|wait|waiting|waitin'|waits|waited)\b", None,
  "Right Here Waiting; Waiting for Tonight; I'd Wait for Life; Waiting for Love")
b("muistaa", "Nimeä biisi, jonka nimessä on muistaa, unohtaa, remember tai forget",
  r"\b(muista\w*|muisto\w*|unohda\w*|unohta\w*|unohtu\w*|unoh\w*|remember\w*|forget\w*|forgot\w*|unforget\w*|memor\w*)\b", None,
  "Älä unohda minua; Remember the Time; Unforgettable; Memories; Don't You (Forget About Me)")
b("nukkua", "Nimeä biisi, jonka nimessä on nukkua, uni, sleep tai wake",
  r"\b(nuk\w*|uni|unen|unet|unia|unta|unelle|unissa\w*|unten|herää\w*|herät\w*|sleep\w*|asleep|wake|woke|waking)\b", r"\bnukke|\bnuken",
  "Wake Me Up!; Wake Me Up Before You Go-Go; Sleeping in My Car")
b("puhua", "Nimeä biisi, jonka nimessä on puhua, sanoa, kertoa, say, tell tai talk",
  r"\b(puhu\w*|puhe\w*|sano\w*|sana|sanat|sanoja|kerro\w*|kerto\w*|say|says|saying|said|tell|tells|telling|told|talk\w*|speak\w*)\b", r"puhelin|puhelim",
  "I Just Called to Say I Love You; Say My Name; Say You, Say Me; Don't Speak; Talk Dirty; Tell Me Why; You Say")
b("katsoa", "Nimeä biisi, jonka nimessä on katsoa, nähdä, look, see tai watch",
  r"\b(kats\w*|katse\w*|näh\w*|näen|näet|näe|näkee|näky\w*|look\w*|see|sees|seen|seeing|saw|watch\w*)\b", None,
  "The Look; Look What You Made Me Do; I Can See Clearly Now; See You Again; Katson sineen taivaan; Can You See Me; Look at Me")
b("feel", "Nimeä biisi, jonka nimessä on feel tai feeling",
  r"\b(feel|feels|feeling|feelings|feelin'|felt)\b", None,
  "I Gotta Feeling; Feel; Feel Good Inc.; I Feel Good; Can't Stop the Feeling!; Feeling Good; Can You Feel the Love Tonight; I Feel Love; Feel It Still; Hooked on a Feeling")
b("stop", "Nimeä biisi, jonka nimessä on stop, stay tai lopeta",
  r"\b(stop|stops|stopped|stopping|nonstop|stay|stays|stayin|stayin'|staying|stayed|lopeta\w*|lopetan|seis)\b", None,
  "Don't Stop Me Now; Don't Stop Believin'; Stayin' Alive|Staying alive; Stay; Can't Stop the Feeling!; Should I Stay or Should I Go; Stop!; Don't Stop 'Til You Get Enough; Can't Stop")
b("paras", "Nimeä biisi, jonka nimessä on paras, parempi, best tai better",
  r"\b(paras|parhaa\w*|parhai\w*|paremp\w*|parem\w*|parasta|best|better)\b", None,
  "The Best; Best Song Ever; Best Day of My Life; Harder, Better, Faster, Stronger; Nobody Does It Better; Better Now; You're the Best Thing That Ever Happened to Me; Parempi mies")
b("radio", "Nimeä biisi, jonka nimessä on radio, video, tv tai televisio",
  r"\b(radio\w*|video\w*|tv|televisio\w*|television|telkkari\w*|mtv)\b", None,
  "Video Killed the Radio Star; Radio Ga Ga; Radioactive; Video Games; Radio Nowhere; Radio; Radio, Video")
b("liike", "Nimeä biisi, jonka nimessä on jump, move, shake tai hyppää",
  r"\b(jump\w*|move|moves|moving|movin'|shake\w*|shaking|shakin'|hyppää\w*|hypät\w*|hyppy\w*|hypi\w*|heilu\w*|bounce)\b", None,
  "Jump; Shake It Off; Moves Like Jagger; Jump Around; I Like to Move It; Whole Lotta Shakin' Goin' On; Shake It; Jumpin' Jack Flash; Move Your Body")
b("jos", "Nimeä biisi, jonka nimessä on jos tai if",
  r"\b(jos|jospa|if)\b", None,
  "If You Could Read My Mind; Jos sä tahdot niin; If I Were a Boy; If I Could Turn Back Time; What If; If; If You Leave Me Now; If I Ain't Got You; Jos rakastat; If Tomorrow Never Comes")
b("kun", "Nimeä biisi, jonka nimessä on kun tai when",
  r"\b(kun|when)\b", None,
  "When a Man Loves a Woman; When Love Takes Over; When You Say Nothing at All; Ai ai ai kun nuori ois; When I Was Your Man; When We Were Young; When Doves Cry; Kun Chicago kuoli")
ARTISTIT["artisti-loppuu-n"] = ("Nimeä artisti tai yhtye, jonka nimi päättyy N-kirjaimeen", r"n$", "Queen", "", "")
ARTISTIT["artisti-loppuu-o"] = ("Nimeä artisti tai yhtye, jonka nimi päättyy O-kirjaimeen", r"o$", "", "", "")
# --- koonti


def tarkista(tunnus, malli, karki):
    for x in re.split(r"[;\n]", karki):
        n = x.split("|")[0].strip()
        if n and not re.search(malli, n, re.I):
            print("KÄRKI EI OSU MALLIIN:", tunnus, n)


def artistiehdokkaat(t):
    _, malli, karki, tagi, pois = ARTISTIT[t]
    osuu = malli if callable(malli) else lambda n: re.search(malli, n, re.I)
    ei = {S.nrm(x) for x in pois.split(";")}
    v = [r for r in S.J.lista("artnimi-artistit") if osuu(r["n"].replace("’", "'")) and S.nrm(r["n"]) not in ei
         and (not tagi or tagi in r["t"])]
    ylos = [S.nrm(x) for x in karki.split(";") if x.strip()]
    puuttuu = [x for x in ylos if x not in {S.nrm(r["n"]) for r in v}]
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


def main():
    if sys.argv[1:2] == ["nayta"]:
        S.BIISIT = BIISIT
        for t in sys.argv[2].split(","):
            v = S.biisirivit(t)[0] if t in BIISIT else artistirivit(t)
            print("##", t, len(v), "; ".join(r["n"][:40] for r in v[:int(sys.argv[3])]))
        return
    listat, kys = {}, []
    S.BIISIT = BIISIT
    for t, (teksti, malli, _, karki, _p) in BIISIT.items():
        tarkista(t, malli, karki)
        r, uusia = S.biisirivit(t)
        if uusia:
            print("ei pelin listoilla:", t, uusia)
        listat["s8-biisi-" + t] = r
        kys.append({"id": "s8-biisi-" + t, "k": teksti, "l": "s8-biisi-" + t, "p": "biisit"})
    for t, (teksti, *_) in ARTISTIT.items():
        listat["s8-" + t] = artistirivit(t)
        kys.append({"id": "s8-" + t, "k": teksti, "l": "s8-" + t, "p": "maailma"})
    json.dump({"aihe": "x6-uudet", "lahteet": ["pelin nykyiset biisi- ja artistilistat"],
               "listat": listat, "kysymykset": kys}, open(ULOS + ".tmp", "w"), ensure_ascii=False, separators=(",", ":"))
    json.load(open(ULOS + ".tmp"))
    os.replace(ULOS + ".tmp", ULOS)
    print("; ".join(f"{t.replace('s8-', '')} {len(r)}" for t, r in listat.items()))
    print(len(kys), "kysymystä", "ALLE 150: " + str([t for t, r in listat.items() if len(r) < 150]))


if __name__ == "__main__":
    main()
