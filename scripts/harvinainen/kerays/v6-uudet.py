"""Levyjahdin keruu v6-uudet: helppoja sanakysymyksiä vaikeiden biisikysymysten tilalle.

    python3 scripts/harvinainen/kerays/v6-uudet.py               kirjoittaa data/kerays/v6-uudet.json
    python3 scripts/harvinainen/kerays/v6-uudet.py nayta taika 80   biisikysymyksen ehdokkaat

- sanakysymykset: v6-osat/1-9.txt, "# tunnus | teksti" ja sen alla vastaukset ("nimi|alias; nimi");
  v6-osat/lisat.txt täydentää: "tunnus: nykyinen nimi|uusi asu; uusi vastaus"
- biisin tai artistin nimen kysymykset (BIISIT, ARTISTIT): säännöllä pelin nykyisistä listoista
Muuten kuten s8-uudet.py, jonka funktioita käytetään.
"""
import glob, importlib.util, json, os, re, sys

TASSA = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location("s8uudet", os.path.join(TASSA, "s8-uudet.py"))
S = importlib.util.module_from_spec(_s)
_s.loader.exec_module(S)
ULOS = os.path.join(os.path.dirname(TASSA), "data", "kerays", "v6-uudet.json")

# tunnus: (teksti, malli, ei, kärki, pois)
BIISIT = {}
# tunnus: (teksti, viimeinen kirjain)
ARTISTIT = {}


def b(tunnus, teksti, malli, ei=None, karki="", pois=""):
    BIISIT[tunnus] = (teksti, malli, ei, karki, pois)


def sanakysymykset():
    for f in sorted(glob.glob(os.path.join(TASSA, "v6-osat", "[0-9]*.txt")), key=lambda f: int(re.sub(r"\D", "", os.path.basename(f)))):
        for osa in re.split(r"^# ", open(f).read(), flags=re.M)[1:]:
            otsikko, v = osa.split("\n", 1)
            t, teksti = [x.strip() for x in otsikko.split("|", 1)]
            yield t, teksti, v


b("ylos", "Nimeä biisi, jonka nimessä on ylös, alas, up tai down",
  r"\b(up|down|ylös|alas|uptown|downtown|upside)\b", None,
  "Uptown Funk; Uptown Girl; Never Gonna Give You Up; Wake Me Up!; Eteen ja ylös; Shut Up; You Raise Me Up; Calm Down")
b("uusi", "Nimeä biisi, jonka nimessä on vanha, nuori, uusi, old, young tai new",
  r"\b(vanh(a|a[nat]|assa|asta|oja|ojen|at|us|uus|uuden)|uusi\w*|uude\w*|uutta|uuteen|nuor\w*|old|older|oldest|oldies|new|young|younger)\b", None,
  "Happy New Year; Forever Young; Old Town Road; Ai ai ai kun nuori ois; Kultainen nuoruus; New York, New York; Young and Beautiful; Uusi päivä")
b("kuuma", "Nimeä biisi, jonka nimessä on kuuma, kylmä, jää, hot, cold tai ice",
  r"\b(kuum\w*|kylm\w*|jää\w*|jäinen|jäisen|hot|hotter|hottest|cold|colder|ice|icy)\b", r"\bjäätelö|\bjääkär",
  "Moottoritie on kuuma; Kuuma kesä; Ice Ice Baby; Hot n Cold; Hot Stuff; Cold Heart; Kylmästä lämpimään; Hot")
b("laulaa", "Nimeä biisi, jonka nimessä lauletaan tai soitetaan (esim. laula tai play)",
  r"\b(laula\w*|laulo\w*|laule\w*|soi|soit\w*|soin|soiko|soikoon|soida|soiva\w*|sing|sings|singing|singin'|sang|sung|singer|play|plays|played|playing|playin'|player)\b", None,
  "Puhelinlangat laulaa; Tytöt ei soita kitaraa; Sing; Quit Playing Games; Singin' in the Rain|Singing in the rain; Se soi; Playing with Fire; Miksei täällä humppa soi?")
b("kaupunki", "Nimeä biisi, jonka nimessä on kaupunki, kylä, city tai town",
  r"\b(\w*kaupunki\w*|\w*kaupungi\w*|\w*kaupunkei\w*|kylä|kylän|kylässä|kylästä|kylät|kylään|city|cities|town|towns|\w+town)\b", None,
  "Uptown Funk; Paradise City; Tämän kylän poikii; Uptown Girl; Old Town Road; Mun City; Summer in the City; Funkytown")
b("lapsi", "Nimeä biisi, jonka nimessä on lapsi, lapsuus, child tai kid",
  r"\b(laps(i|e|ia|en|et|esi|eni|ena|elle|ille|ien|uus|uuden|uuteni|uutta|onen|osen|oset)|lasten|lasta|child|children|childhood|childish|kid|kids)\b", None,
  "Sweet Child o' Mine; Kesän lapsi; Lintu ja lapsi; Kids in America; Kids; Don't You Worry Child; Lapsuuden loppu; The Kids Aren't Alright")
b("taika", "Nimeä biisi, jonka nimessä on taika, ihme, magic, miracle tai wonder",
  r"\b(taika\w*|taian\w*|taiko\w*|ihme\w*|magic\w*|miracle\w*|wonder\w*)\b", r"\bihmette",
  "What a Wonderful World; Wonderwall; Black Magic Woman; A Kind of Magic; Taikatalvi; 24K Magic; Wonderful Life; Ihmeiden aika")
b("kiitos", "Nimeä biisi, jonka nimessä on kiitos, anteeksi, sorry, thank tai please",
  r"\b(kiitos\w*|kiitok\w*|kiitti|kiitä\w*|kiitoll\w*|anteek\w*|sorry|thank\w*|please|apolog\w*)\b", None,
  "Sorry; Kiitos ei ole kirosana; Thank U, Next; Äiti anna anteeks; Thank You for the Music; Please Please Please; Pyydä multa anteeks kunnolla; Apologize")
b("alku-i", "Nimeä biisi, jonka nimi alkaa englannin sanalla I (käy myös I'm tai I'll)",
  r"^(\([^)]*\) ?)?(I|I'm|I'll|I've|I'd)\b(?!\.)", None,
  "I Will Always Love You; I Want to Break Free; I Will Survive; I Want It That Way; I Love Rock 'n' Roll; I Gotta Feeling; I Was Made for Lovin' You; I Kissed a Girl")
b("alku-the", "Nimeä biisi, jonka nimi alkaa sanalla The",
  r"^the\b", None,
  "The Final Countdown; The Winner Takes It All; The Show Must Go On; The Look; The Best; The Sound of Silence; The Trooper; The Power of Love")
ARTISTIT["artisti-loppuu-a"] = ("Nimeä artisti tai yhtye, jonka nimi päättyy A-kirjaimeen", "a")
ARTISTIT["artisti-loppuu-i"] = ("Nimeä artisti tai yhtye, jonka nimi päättyy I-kirjaimeen", "i")


# Yhdyssanakysymysten häntään: tavallisia alkuosia, joita pelaaja voi keksiä.
ALUT = """kissa koira hevonen:hevos lehmä:lehmän possu karhu:karhun lintu sammakko hiiri:hiiren kesä talvi kevät syksy:syys
joulu:joulun vappu juhannus pääsiäis uudenvuoden kevään kesän aamu:aamun ilta:illan yö päivä perjantai lauantai viikonloppu maanantai
vauva:vauvan lapsi:lasten äidin isän mummon mummo ukin vaari perhe ystävyys rakkaus ilo:ilon suru:surun onni:onnen viha pelko voitto:voiton
koti koulu kirkko päiväkoti mökki:mökin sauna meri:meren metsä:metsän kaupunki:kaupungin katu ranta järvi tähti:tähtien kuu:kuun aurinko:auringon sade:sateen
tuuli:tuulen lumi ruoka jäätelö karkki auto:auton juna:junan bussi laiva pyörä jalkapallo jääkiekko pallo leikki peli piirretty tv:n radio video
merirosvo noita peikko:peikkojen tonttu:tonttujen enkeli:enkelien prinsessa haamu zombi robotti avaruus suomi:suomen kansan nuoriso opiskelija
kukka:kukkien känni humala perunan banaani omena suosikki lempi inhokki häät hää synttäri syntymäpäivä bile juhla ravintola laiva mummi:mummin pappa:papan veljen siskon opettajan ope kaverin ystävän
naisen miehen tytön pojan kuningas prinssi palomies poliisi sotilas rosvo pelle klovni pupu lohikäärme:lohikäärmeen dinosaurus apina leijona:leijonan tiikeri susi:suden kettu:ketun pöllö:pöllön käki:käen
kitara rumpu piano viulu haitari huilu torvi kuoro bändi soolo duo ryhmä rap rokki rock pop disko jazz tango valssi polkka humppa iskelmä hevi puukko talli takka hiihto uinti jumppa herätys unelma uni""".split()
LOPUT = """tunti kilpailu kisa kisat esitys ryhmä kaveri kamu ystävä koulu leiri kurssi kerho seura yhdistys ilta hetki tuokio leikki peli visa video kirja vihko opas ohjelma sarja elokuva
studio huone sali lava paikka talo kahvila harrastus harrastaja harjoitus treeni treenit fani intoilija hullu tähti mestari kuningas kuningatar työpaja sovellus laite festivaali juhla juhlat tapahtuma
konsertti keikka kiertue lahja lahjakkuus ammattilainen opiskelija oppilas luokka koe testi näyte maailma historia teoria tiede taide terapia terapeutti tuote kauppa myyjä tuottaja toimittaja valmentaja
ohjaaja perinne päivä viikko viikonloppu tyyli tapa taito into innostus kanava lista levy numero projekti retki matka hahmo mies nainen tyttö poika lapsi lapset ihminen idea neuvo virhe ongelma vuosi kesä kevät""".split()
YHDYS = {"yhd-laulu": "laulu", "yhd-tanssi": "tanssi", "yhd-aani": "ääni", "yhd-musiikki": "musiikki"}


AANET = {"naapuri", "mokki", "matka", "herata", "maatila", "keittioaani", "huvipuisto", "hammaslaakari", "autoaani",
         "talviaani", "ravintolaaani", "uimaaani"}
TYVI = {"yhd-laulu": "laulu", "yhd-tanssi": "tanssi|tanssin", "yhd-aani": "ään", "yhd-musiikki": "musiik|musa|muska",
        "yhd-levy": "levy", "yhd-soitto": "soit"}


def siivoa(t, rivit):
    """Yhdyssanoista pois asut, joissa sanaa ei ole; äänikysymyksiin myös "moottorin ääni"."""
    if t in TYVI:
        rivit = [r for r in rivit if re.search(TYVI[t], r["n"])]
        for r in rivit:
            r["a"] = [x for x in r.get("a", []) if re.search(TYVI[t], x)]
    if t in AANET:
        varatut = {S.nrm(x) for r in rivit for x in [r["n"]] + r.get("a", [])}
        for r in rivit:
            for x in [x for x in [r["n"]] + r.get("a", []) if x.endswith("n") and " " not in x]:
                if S.nrm(x + " ääni") not in varatut:
                    varatut.add(S.nrm(x + " ääni"))
                    r.setdefault("a", []).append(x + " ääni")
    return rivit


def alut(t):
    osa = YHDYS.get(t)
    return "; " + "; ".join("|".join(x + ("-" if x[-1] == osa[0] else "") + osa for x in a.split(":")) for a in ALUT if a != "tv:n") \
        + "; " + "; ".join(osa + ("-" if x[0] == osa[-1] else "") + x for x in LOPUT) if osa else ""


def lisat(t):
    r = dict(x.split(": ", 1) for x in open(os.path.join(TASSA, "v6-osat", "lisat.txt")).read().splitlines() if x)
    return "; " + r.get(t, "") + ("; " + r["yleisaanet"] if t in AANET else "")


def artistirivit(kirjain):
    v = [r for r in S.J.lista("artnimi-artistit") if S.nrm(r["n"])[-1:] == kirjain]
    varatut, ulos = {S.nrm(r["n"]) for r in v}, []
    for i, r in enumerate(v):
        o = {"n": r["n"], "s": round(3000 / (i + 2), 4), "t": []}
        a = [x for x in sorted(r["a"]) if S.nrm(x) not in varatut]
        varatut |= {S.nrm(x) for x in a}
        if a:
            o["a"] = a
        ulos.append(o)
    return ulos


def main():
    if sys.argv[1:2] == ["nayta"]:
        v = list(S.ehdokkaat(*BIISIT[sys.argv[2]][1:3]).values())
        print(len(v), "; ".join(r["n"] for r in v[:int(sys.argv[3])]))
        return
    listat, kys = {}, []
    for t, teksti, v in sanakysymykset():
        qid = "s8-sana-" + t
        assert qid not in listat, qid
        listat[qid] = siivoa(t, S.sanarivit((S.jaa(v) + lisat(t) + alut(t),), paikka="paikka" in teksti))
        kys.append({"id": qid, "k": teksti, "l": qid, "p": "lajit", "vajaa": True})
    S.BIISIT = BIISIT
    for t, (teksti, *_) in BIISIT.items():
        r, uusia = S.biisirivit(t)
        if uusia:
            print("ei pelin listoilla:", t, uusia)
        listat["s8-biisi-" + t] = r
        kys.append({"id": "s8-biisi-" + t, "k": teksti, "l": "s8-biisi-" + t, "p": "biisit"})
    for t, (teksti, kirjain) in ARTISTIT.items():
        listat["s8-" + t] = artistirivit(kirjain)
        kys.append({"id": "s8-" + t, "k": teksti, "l": "s8-" + t, "p": "maailma"})
    json.dump({"aihe": "v6-uudet", "lahteet": ["käsin koottu yleissanasto", "pelin nykyiset biisi- ja artistilistat"],
               "listat": listat, "kysymykset": kys}, open(ULOS, "w"), ensure_ascii=False, separators=(",", ":"))
    json.load(open(ULOS))
    for k in kys:
        r = listat[k["l"]]
        print(len(r), k["id"], "|", k["k"], "" if len(r) >= 100 else "  <-- ALLE 100")
    print(len(kys), "kysymystä")


if __name__ == "__main__":
    main()
