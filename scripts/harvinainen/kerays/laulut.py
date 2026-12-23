"""Laulukysymykset: joululaulut, lastenlaulut, kansanlaulut, isänmaalliset ja juomalaulut.

Lähteet: MusicBrainz (suomalaisten kokoelmalevyjen kappaleet; se, monellako
levyllä laulu on, mittaa tuttuutta), Wikidata, en.wikipedia ja HittiSpotin
joululaulut (scripts/joulu-*.json). Käsin on annettu kärjen suosio, ulkomaisten
laulujen suomalaiset nimet ja alkuperänimet sekä roskan poisto.

    python3 scripts/harvinainen/kerays/laulut.py
"""
import collections, json, os, re, sys, time, unicodedata, urllib.parse, urllib.request

TAMA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(TAMA))
from wd import UA, VM, hae, sparql  # noqa: E402

ULOS = os.path.join(os.path.dirname(TAMA), "data", "kerays", "laulut.json")
SKRIPTIT = os.path.dirname(os.path.dirname(TAMA))


def avain(x):
    x = unicodedata.normalize("NFD", str(x).lower().replace("&", " ja ").replace("’", "'").replace("'", ""))
    x = "".join(c for c in x if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", x).strip()


def siisti(x):
    x = re.sub(r"\s*[\(\[].*?[\)\]]", "", x.replace("’", "'"))
    x = re.sub(r"\s+-\s+.*$", "", x).strip(" *.!\"")
    return x


# ---------------------------------------------------------------- MusicBrainz

HAUT = {
    "lapsi": ["release:lastenlaul*", 'release:"lasten laulu"', 'release:"lasten suosikit"', "release:muksu*",
              'release:"lasten lauluja"', "release:laululeikki*", 'release:"satu sopanen"',
              'release:"lasten toivelaulut"', 'release:"lastenmusiikin"'],
    "joulu": ["release:joululaul*", "release:joulu* AND country:FI", "release:jouluna* AND country:FI",
              'release:"kauneimmat joululaulut"', "release:tontut* AND country:FI"],
    "kansa": ["release:kansanlaul*", "release:kansanlauluja*", "release:pelimanni* AND country:FI"],
    "isanmaa": ["release:isänmaa*", 'release:"isänmaallisia lauluja"', 'release:"kotimaan lauluja"',
                'release:"sininen ja valkoinen" AND country:FI', "release:finlandia* AND release:laulu*"],
    "juoma": ["release:juomalaul*", "release:snapsilaul*", "release:snapsvisor*", "release:ryyppylaul*"],
}
LISAHAUT = {
    "lapsi": ["release:lasten* AND country:FI", 'artist:"Fröbelin Palikat"', 'artist:"Satu Sopanen"',
              'artist:"Ti-Ti Nalle"', "release:leikkilaul*", "release:unilaul*", "release:tuutulaul*",
              "release:piirileik*", "release:eläinlaul*"],
}


def mb(u):
    try:
        return hae("https://musicbrainz.org/ws/2/" + u, odota=1.1)
    except SystemExit:
        print("ohitettu:", u[:70], flush=True)
        return {}


def levyt(aihe):
    """[(levyn nimi, [kappaleet])] yhdelle aiheelle, yksi painos levyä kohti."""
    loydot = {}
    for q in HAUT[aihe] + LISAHAUT.get(aihe, []):
        for alku in (0, 100):
            d = mb("release/?" + urllib.parse.urlencode({"query": q, "fmt": "json", "limit": 100, "offset": alku}))
            for r in d.get("releases", []):
                kieli = (r.get("text-representation") or {}).get("language")
                if kieli == "fin" or r.get("country") == "FI":
                    loydot.setdefault((r.get("release-group") or {}).get("id", r["id"]), (r["id"], r["title"]))
            if d.get("count", 0) <= alku + 100:
                break
    tulos = []
    for rid, nimi in list(loydot.values())[:400]:
        d = mb(f"release/{rid}?inc=recordings&fmt=json")
        tulos.append((nimi, [t["title"] for m in d.get("media", []) for t in m.get("tracks", [])]))
    print(aihe, len(tulos), "levyä", flush=True)
    return tulos


def laske(levylista):
    """avain -> [näytettävä nimi, levyjen määrä, levyjen nimet]"""
    nimet, maara, mista = collections.defaultdict(collections.Counter), collections.Counter(), collections.defaultdict(str)
    for levy, kappaleet in levylista:
        for k, n in {avain(siisti(t)): siisti(t) for t in kappaleet}.items():
            if not k:
                continue
            nimet[k][n] += 1
            maara[k] += 1
            mista[k] += " | " + levy
    return {k: [nimet[k].most_common(1)[0][0], maara[k], mista[k]] for k in maara}


def wikiteksti(sivu):
    p = os.path.join(VM, "laulut-" + sivu + ".txt")
    if not os.path.exists(p):
        req = urllib.request.Request(f"https://en.wikipedia.org/w/index.php?title={sivu}&action=raw", headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=60) as r:
            open(p, "w").write(r.read().decode())
        time.sleep(1.5)
    return open(p).read()


class Lista:
    """Rivit, joissa jokainen kirjoitusasu osoittaa yhteen riviin."""

    def __init__(self):
        self.rivit, self.haku = [], {}

    def lisaa(self, nimi, aliakset=(), s=1.0, tagit=(), kiintea=False):
        if not avain(nimi):
            return None
        asut = [nimi, *aliakset]
        r = next((self.haku[avain(a)] for a in asut if avain(a) in self.haku), None)
        if r is None:
            r = {"n": nimi, "a": [], "s": s, "t": set(tagit), "kiintea": kiintea}
            self.rivit.append(r)
        elif not r["kiintea"]:
            r["s"] = max(r["s"], s)
            r["t"] |= set(tagit)
        for a in asut:
            if avain(a) and avain(a) not in self.haku:
                self.haku[avain(a)] = r
                if a != r["n"]:
                    r["a"].append(a)
        return r

    def __contains__(self, nimi):
        return avain(nimi) in self.haku

    def valmis(self):
        return [{"n": r["n"], **({"a": r["a"]} if r["a"] else {}), "s": round(r["s"], 2),
                 **({"t": sorted(r["t"])} if r["t"] else {})}
                for r in sorted(self.rivit, key=lambda r: -r["s"])]


def taulu(teksti):
    """'Nimi|alias|alias=suosio' riveinä."""
    for rivi in teksti.strip().splitlines():
        rivi = rivi.strip()
        if rivi:
            osat, _, s = rivi.partition("=")
            nimet = [x.strip() for x in osat.split("|")]
            yield nimet[0], nimet[1:], float(s or 0)


# ---------------------------------------------------------------- joululaulut

# Ulkomaista alkuperää olevat laulut (suosio = kuinka moni suomalainen keksii).
ULKOMAISET = """
Last Christmas=1000
All I Want for Christmas Is You|All I Want for Christmas=990
Kulkuset|Jingle Bells|Kulkunen=930
Jouluyö, juhlayö|Silent Night|Stille Nacht|Stille Nacht, heilige Nacht=900
Petteri Punakuono|Rudolph the Red-Nosed Reindeer|Rudolf punakuono|Rudolph=870
Joulupukki matkaan jo käy|Santa Claus Is Coming to Town|Santa Claus Is Comin' to Town=620
Valkea joulu|White Christmas=600
We Wish You a Merry Christmas|We Wish You a Merry Xmas|I Wish You a Merry Christmas|Toivotamme hyvää joulua=560
Feliz Navidad=520
Heinillä härkien kaukalon|Heinillä härkien|Il est né le divin enfant|Entre le boeuf et l'âne gris=430
Rockin' Around the Christmas Tree=400
Jingle Bell Rock=390
Driving Home for Christmas=370
Santa Baby=300
Merry Christmas Everyone=290
Happy Xmas (War Is Over)|Happy Xmas|War Is Over|So This Is Christmas|Happy Christmas=280
Let It Snow! Let It Snow! Let It Snow!|Let It Snow=330
Do They Know It's Christmas?|Do They Know It's Christmas=240
It's Beginning to Look a Lot Like Christmas=260
Winter Wonderland|Talven ihmemaa=230
Santa Tell Me=250
Underneath the Tree=200
Mistletoe=190
Snowman=180
Frosty the Snowman|Lumiukko Frosty=220
The Little Drummer Boy|Little Drummer Boy|Pieni rumpali|Pikku rumpalipoika|Pieni rumpalipoika=210
Oh Holy Night|O Holy Night|Oi jouluyö|Cantique de Noël|Minuit, chrétiens=380
Oi kuusipuu|O Christmas Tree|O Tannenbaum|Oh Christmas Tree=340
Deck the Halls|Deck the Hall=200
Joy to the World=180
Hark! The Herald Angels Sing=130
O Come, All Ye Faithful|Adeste Fideles|Oi, kaikki uskovaiset|Nyt riemuiten tänne=140
The First Noel|The First Nowell=100
We Three Kings|We Three Kings of Orient Are=80
Carol of the Bells|Shchedryk=170
It's the Most Wonderful Time of the Year=190
Wonderful Christmastime=170
Fairytale of New York=160
Blue Christmas=150
A Holly Jolly Christmas|Holly Jolly Christmas=140
Have Yourself a Merry Little Christmas=130
I'll Be Home for Christmas|Jouluksi kotiin|Going Home for Christmas=120
I Wish It Could Be Christmas Everyday=110
Merry Xmas Everybody=80
Step into Christmas=70
Thank God It's Christmas=90
Christmas Lights=80
Christmas Tree Farm=70
Mary, Did You Know?=60
Mary's Boy Child|Mary's Boy Child – Oh My Lord|Mary's Boy Child / Oh My Lord=90
I Saw Mommy Kissing Santa Claus|Äiti pussasi joulupukkia=110
Jingle Bells Rock=1
Sleigh Ride|Rekiretki joulumaassa=90
Silver Bells=60
Here Comes Santa Claus=70
The Christmas Song|Chestnuts Roasting on an Open Fire=70
Baby, It's Cold Outside=110
Christmas (Baby Please Come Home)=80
Little Saint Nick=40
Run Rudolph Run=40
Mele Kalikimaka=30
Stay Another Day=30
Happy New Year=20
You're a Mean One, Mr. Grinch=50
Walking in the Air|Leijun taivaalla=130
Tuikkikaa, oi joulun tähtöset|Tuikkikaa oi joulun tähtöset|Gläns över sjö och strand=200
Ensimmäinen joulu=40
Enkeli taivaan|Enkeli taivaan lausui näin|Vom Himmel hoch=190
Maa on niin kaunis|Schönster Herr Jesu=310
Oi sä riemuisa|O du fröhliche=70
Kuului laulu enkelten|Angels We Have Heard on High=60
Nisse-polkka|Nissepolkka=50
Pyhä Lucia|Santa Lucia=80
Ave Maria=60
Joulupuu|O Tannenbaum suomeksi=1
Jul, jul, strålande jul=15
The Holly and the Ivy=20
Good King Wenceslas=30
God Rest Ye Merry, Gentlemen|God Rest You Merry Gentlemen=40
What Child Is This?=40
Away in a Manger=30
In dulci jubilo=30
Gaudete=30
Ding Dong Merrily on High=30
Go Tell It on the Mountain=25
The Twelve Days of Christmas|Twelve Days of Christmas|12 Days of Christmas=90
Grandma Got Run Over by a Reindeer=25
All I Want for Christmas Is My Two Front Teeth=20
"""

# Suomalaiset joululaulut (mukaan lukien suomenruotsalaiset).
SUOMALAISET = """
Joulupuu on rakennettu=950
Tonttujen jouluyö|Soihdut sammuu|Tipi-tii tipi-tii=850
Sylvian joululaulu=800
Porsaita äidin oomme kaikki|Porsaita äidin|Äidin porsaat=300
En etsi valtaa, loistoa|En etsi valtaa loistoa|En etsi valtaa|Giv mig ej glans|Jouluvirsi op. 1 nro 4=700
Varpunen jouluaamuna|Varpunen|Sparven på julmorgonen=750
Joulumaa=480
Tonttu=260
Tulkoon joulu=300
Kun joulupukki suukon sai|Joulupukki suukon sai=320
Joulupukki, joulupukki|Joulupukki=280
Joulu on taas=290
Arkihuolesi kaikki heitä|On jouluyö, nyt laulaa saa=200
Kun joulu on=190
Sydämeeni joulun teen|Sydämmeeni joulun teen=320
Me käymme joulun viettohon=150
On hanget korkeat, nietokset|On hanget korkeat=180
Joulun kellot|Hiljaa, hiljaa=150
Konsta Jylhän joululaulu|Konstan joululaulu=170
Jossain on kai vielä joulu=140
Taas kaikki kauniit muistot=110
Jouluna|Juha Tapio Jouluna=1
No onkos tullut kesä|No onkos tullut kesä nyt talven keskelle=270
Hei tonttu-ukot hyppikää|Tonttu-ukot hyppikää=200
Joulupukin maa=80
Sika=130
Jouluksi mummolaan=60
Tähti tähdistä kirkkain=70
Sinivuorten yö=60
Mökit nukkuu lumiset=60
Tule joulu kultainen=70
"""

# Kokoelmalevyillä olevaa, mikä ei ole joululaulu.
JOULUROSKA = """Avaruus|Sinivuorten yö 2|Teuras|Adagio|Kansallispäivä|Prinsessalle|Partaradikaali|Hallatar|Salmelan luihu|
Urkurin joulu|Joulupakina 1945|Joulupakina 1946|Joulupakina 1950|Joulupakina 1953|Joulun saldo|Kärpänen ja joulupöytä|Jouluintro|
Alkusoitto|Koraali|Päätössoitto|Intro|Legenda|Hiljaisuus|Rukous|Jerusalem|Jubilate|Psallite|Gloria|Joulupotpuri|Joulusikermä|
Joulupolska-sikermä|Joulupotpuri 2005|Pikkuoravien joulupotkuri 1|Kulkuset 2|Joulu joka päivä mastered|Joulun suuri salaisuus mastered|
Sydämeeni joulun teen mastered|Panis Angelicus|Shepherd's Pipe Carol|Dead by Xmas|Jos sul' on jouluna märkä tyyny""".replace("\n", "").split("|")

VIERASKIELINEN = re.compile(
    r"\b(the|christmas|xmas|santa|snow|noel|carol|shepherds?|angels?|gentle|maiden|babe|heiland|jesu christ|"
    r"novum|puer|natus|ave|salve|scholares|scholarum|cantus|dnjes|nebo|madonna|lume|quelle|adam|come|notte|"
    r"winter|merry|holy)\b", re.I)


def joulu():
    lista = Lista()
    for taulukko, tagit in ((ULKOMAISET, ["ulk"]), (SUOMALAISET, ["suom"])):
        for n, a, s in taulu(taulukko):
            lista.lisaa(n, a, s, tagit, kiintea=True)
    for n in JOULUROSKA:
        lista.haku.setdefault(avain(n), {"kiintea": True, "n": n, "a": [], "s": 0, "t": set()})

    for k, (n, maara, mista) in laske(levyt("joulu")).items():
        if " / " in n or re.search(r"potpuri|sikerm|medley|kaappaus|oratorio|urkukoraali|[:=]", n, re.I):
            continue
        sana = re.search(r"joul|tont|pukki|betle|beetle|seim|enkel|poro|lumi|talv", k)
        if maara < 2 and not (sana or re.search("joululaul", mista, re.I)):
            continue
        tagi = "ulk" if VIERASKIELINEN.search(n) else "suom"
        lista.lisaa(n, s=maara * (4 if maara > 2 else 2), tagit=[tagi])

    # HittiSpotin joulupelin kappaleet
    for t in ("joulu-valinnat.json", "joulu-lisavalinnat.json"):
        for x in json.load(open(os.path.join(SKRIPTIT, t))):
            n = siisti(x["nimi"])
            if avain(n) in lista.haku or x["artisti"] in ("Pyotr Ilyich Tchaikovsky", "AC/DC"):
                continue
            ulk = VIERASKIELINEN.search(n)
            lista.lisaa(n, s=max(6, 50 - 8 * x["taso"]), tagit=["ulk" if ulk else "suom"])

    # Wikidata: joululaulut, joilla on kieliversioita (ei albumeja eikä artisteja)
    wd = sparql("""SELECT ?s ?fi ?en ?sl ?orig WHERE {
      VALUES ?g { wd:Q503354 wd:Q1443316 wd:Q21653344 }
      ?s wdt:P136|wdt:P31 ?g ; wikibase:sitelinks ?sl .
      FILTER EXISTS { VALUES ?c { wd:Q7366 wd:Q2188189 wd:Q105543609 wd:Q134556 wd:Q503354 wd:Q207628 } ?s wdt:P31 ?c }
      FILTER NOT EXISTS { ?s wdt:P31 wd:Q482994 }
      FILTER NOT EXISTS { ?s wdt:P407 wd:Q1412 }
      OPTIONAL { ?s rdfs:label ?fi FILTER(lang(?fi)="fi") }
      OPTIONAL { ?s rdfs:label ?en FILTER(lang(?en)="en") }
      OPTIONAL { ?s wdt:P1476 ?orig }
    }""")
    for x in sorted(wd, key=lambda x: -int(x["sl"])):
        nimet = [siisti(x[c]) for c in ("fi", "en", "orig") if x.get(c)]
        if nimet and int(x["sl"]) >= 1:
            lista.lisaa(nimet[0], nimet[1:], min(int(x["sl"]), 40) * 0.6 + 0.5, ["ulk"])

    # en.wikipedia: joululaululuettelo (kaikki kielet) ja suositut joulubiisit
    kieli = ""
    for rivi in wikiteksti("List_of_Christmas_carols").splitlines():
        m = re.match(r"==\s*([^=]+?)\s*==$", rivi)
        if m:
            kieli = m.group(1)
            continue
        m = re.match(r'\|\s*(?:\[\[)?\s*"\s*(.+?)"', rivi)
        if m and kieli and kieli not in ("See also", "References"):
            n = re.sub(r"\{\{[^}]*\}\}|''", "", re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]+)\]\]", r"\1", m.group(1)))
            n = siisti(n.replace("[", "").replace("]", ""))
            if n and "{" not in n and "|" not in n:
                lista.lisaa(n, s=2 if kieli in ("English", "Finnish") else 0.8,
                            tagit=["suom" if kieli == "Finnish" else "ulk"])
    teksti = wikiteksti("Christmas_music")
    teksti = teksti[teksti.index("==Popular Christmas songs=="):teksti.index("==Adopted Christmas music==")]
    for linkki, muu in re.findall(r'"\[\[(?:[^\]|]*\|)?([^\]]+)\]\]"|"([A-Z(][^"\[\]\n=;{}<>|]{3,55})"', teksti):
        n = siisti(linkki or muu).rstrip(",")
        if n and not re.search(r"Rhapsody|Killing|Cheeky|Wherever You Are|points|Choir|Number One", n):
            lista.lisaa(n, s=3, tagit=["ulk"])
    lista.rivit = [r for r in lista.rivit if r["s"] > 0 and avain(r["n"]) not in ("christmas", "merry christmas")]
    return lista.valmis()


def tallenna(listat, kysymykset):
    d = {"aihe": "laulut",
         "lahteet": ["MusicBrainz (suomalaiset kokoelmalevyt)", "Wikidata SPARQL", "en.wikipedia: List of Christmas carols",
                     "en.wikipedia: Christmas music", "HittiSpotin joululaulut (scripts/joulu-valinnat.json)"],
         "listat": listat, "kysymykset": kysymykset}
    json.dump(d, open(ULOS, "w"), ensure_ascii=False, indent=1)


def q(tunniste, teksti, lista, tagit=None, vajaa=False):
    k = {"id": "laulut-" + tunniste, "k": teksti, "l": lista, "p": "tapahtumat"}
    if tagit:
        k["e"] = {"t": [tagit]}
    if vajaa:
        k["vajaa"] = True
    return k


def main():
    listat = {"laulut-joulu": joulu()}
    kysymykset = [q("joululaulu", "Nimeä joululaulu", "laulut-joulu"),
                  q("suomalainen-joululaulu", "Nimeä suomalainen joululaulu", "laulut-joulu", ["suom"], True),
                  q("ulkomainen-joulubiisi", "Nimeä ulkomainen joulubiisi", "laulut-joulu", ["ulk"])]
    tallenna(listat, kysymykset)


if __name__ == "__main__":
    main()
