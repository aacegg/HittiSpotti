"""Levyjahdin keruu r8-uudet: helppoja uusia kysymyksiä.

    HARV_PELI=<pelin kopio> python3 scripts/harvinainen/kerays/r8-uudet.py

- sanakysymykset (r8_sanat.py): käsin koottu yleissanasto, taivutus sanat.rivit
- hahmot, lastenohjelmat, animaatiot, tv-sarjat (r8_teokset.py + Wikidata)
- biisien ja artistien nimistä johdetut (r8_johdetut.py): pelin nykyiset listat
- yhdistelmät: pelin nykyinen lista ja tagit sellaisinaan ("l" = nykyinen lista)
"""
import collections, json, os, re, sys

TASSA = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [TASSA, os.path.dirname(TASSA)]
import r8_johdetut as J  # noqa: E402
import r8_haut  # noqa: E402
import r8_teokset as T  # noqa: E402
from nimet import nrm  # noqa: E402
from r8_sanat import KYSYMYKSET as SANAT  # noqa: E402
from sanat import rivit as sanarivit  # noqa: E402

ULOS = os.path.join(os.path.dirname(TASSA), "data", "kerays", "r8-uudet.json")
LISTAT, KYS = {}, []


def kys(qid, teksti, paikka, rivit=None, lista=None, ehto=None, vajaa=False):
    lid = lista or qid
    if rivit is not None:
        LISTAT[lid] = rivit
    KYS.append({"id": qid, "k": teksti, "l": lid, "p": paikka, **({"e": ehto} if ehto else {}), **({"vajaa": True} if vajaa else {})})


def nimirivit(*lohkot, pohja=()):
    """Rivit ilman taivutusta: "nimi|alias; nimi"; pohja: [(nimi, [aliakset])] hännäksi."""
    r, hae = [], {}
    alkiot = [[y.strip() for y in x.split("|") if nrm(y)] for l in lohkot for x in re.split(r"[;\n]", l)]
    # Rivien omat nimet varataan ensin: toisen rivin alias ei saa viedä niitä.
    omat = {nrm(x[0]) for x in alkiot if x}
    for x in alkiot + [[n, *a] for n, a in pohja]:
        if not x:
            continue
        k = hae.get(nrm(x[0]))
        if k is None:
            k = hae[nrm(x[0])] = len(r)
            r.append({"n": x[0], "a": []})
        for a in x[1:]:
            if nrm(a) and nrm(a) not in hae and nrm(a) not in omat:
                hae[nrm(a)] = k
                r[k]["a"].append(a)
    return [{"n": v["n"], "s": round(3000 / (i + 2), 4), "t": [], **({"a": v["a"]} if v["a"] else {})} for i, v in enumerate(r)]


# ---------------------------------------------------------------- 1 sanat
for qid, teksti, paikka, v in SANAT:
    kys(qid, teksti, paikka, sanarivit((v,), paikka=qid == "r8-sana-tanssipaikka"), vajaa=True)

# ---------------------------------------------------------------- 2 hahmot ja ohjelmat
kys("r8-hahmo", "Nimeä elokuvan, piirretyn tai lastenohjelman hahmo, joka laulaa", "tapahtumat", nimirivit(T.HAHMOT), vajaa=True)
kys("r8-lastenohjelma", "Nimeä lastenohjelma tai piirretty, jolla on tunnuslaulu tai tunnusmusiikki", "tapahtumat", nimirivit(T.LASTENOHJELMAT), vajaa=True)
kys("r8-animaatio", "Nimeä animaatioelokuva, jossa lauletaan tai soi tunnettu laulu", "tapahtumat", nimirivit(T.ANIMAATIOT), vajaa=True)


def tv():
    d = {}
    for r in r8_haut.tv():
        x = d.setdefault(r["a"], {"fi": None, "en": None, "l": 0, "f": 0})
        x["fi"], x["en"], x["l"] = r.get("fi") or x["fi"], r.get("en") or x["en"], int(r["l"])
        x["f"] = x["f"] or int(r.get("f", 0))
    pois = re.compile(r"gaala|awards|MGP|\(jakso|Skibidi|jalkapallo|olympia|cup\b|mestaruus", re.I)
    ulos = []
    for x in d.values():
        n = re.sub(r"\s*\((televisio|tv-|visailu|vuoden|suomalai|piirros|anima)[^)]*\)", "", x["fi"] or x["en"] or "")
        if not n or pois.search(n):
            continue
        ulos.append((x["l"] + (45 if x["f"] else 25 if x["fi"] else 0), n, [x["en"]] if x["en"] and x["en"] != n else []))
    ulos.sort(key=lambda x: (-x[0], x[1]))
    return [(n, a) for _, n, a in ulos]


kys("r8-tv-tunnari", "Nimeä tv-ohjelma tai tv-sarja, jolla on tunnusmusiikki", "tapahtumat",
    nimirivit(T.TV_KARKI, T.LASTENOHJELMAT, pohja=tv()), vajaa=True)

# ---------------------------------------------------------------- 3 biisien nimistä
KARKI = json.load(open(os.path.join(TASSA, "r8_karki.json")))
for t, (teksti, malli, pois) in J.SANOJA.items():
    k = KARKI.get(t, {})
    r, puuttuu = J.tulos(J.nimessa(malli, pois), k.get("karki", ()), k.get("pois", ()))
    if puuttuu:
        print("kärjestä puuttuu pelin listoilta:", t, puuttuu)
    kys("r8-biisi-" + t, teksti, "biisit", r)
for t, teksti, v in (
        ("toisto", "Nimeä biisi, jonka nimessä sama sana on ainakin kahdesti", J.toisto()),
        ("viisi-sanaa", "Nimeä biisi, jonka nimessä on vähintään viisi sanaa", J.pituus(lambda w, x: len(w) >= 5)),
        ("lyhyt", "Nimeä biisi, jonka nimessä on enintään neljä kirjainta", J.pituus(lambda w, x: 0 < len(x) <= 4 and not x.isdigit()))):
    k = KARKI.get(t, {})
    r, puuttuu = J.tulos(v, k.get("karki", ()), k.get("pois", ()))
    if puuttuu:
        print("kärjestä puuttuu pelin listoilta:", t, puuttuu)
    kys("r8-biisi-" + t, teksti, "biisit", r)


def sanasto(lohko):
    """Sanat, jotka todella ovat jonkin pelin biisin nimessä, annetussa järjestyksessä."""
    nimet = [r["n"] for r in J.biisit()]
    ulos = []
    for rivi in lohko.strip().splitlines():
        sanat, malli = rivi.split(" = ")
        m = re.compile(malli, re.I)
        osumat = [n for n in nimet if m.search(n)][:3]
        if osumat:
            ulos.append(sanat)
            NAYTTEET.append((sanat.split("|")[0], osumat))
        else:
            print("ei biisiä:", sanat)
    return "\n".join(ulos)


NAYTTEET = []
kys("r8-sana-kulkuneuvo", "Nimeä kulkuneuvo tai automerkki, joka on jonkin biisin nimessä", "lajit", sanarivit((sanasto(T.KULKUNEUVOT),)))
kys("r8-sana-vaate", "Nimeä vaate tai asuste, joka on jonkin biisin nimessä", "lajit", sanarivit((sanasto(T.VAATTEET),)))
kys("r8-sana-kasvi", "Nimeä kukka, puu, marja tai muu kasvi, joka on jonkin biisin nimessä", "lajit", sanarivit((sanasto(T.KASVIT),)))

# Lastenlaulut ja joululaulut
ELAIN = r"kiss|koir|hauv|karhu|nalle|jänis|jänik|pupu|sammak|hämä-hämä|hämähäk|hevo|heppa|hepo|ihhah|ihaha|lamm|lehmä|possu|porsa|sika|kana|kuk+o |kukko|tipu|ankk|lintu|linnu|varpu|harak|varis|varek|kettu|susi|suden|orava|hiiri|hiire|rotta|norsu|elefant|leijon|tiiker|krokot|apina|matela|etana|muurahai|mehiläi|ampiai|perho|leppäkert|kala\b|kalat|hai\b|vauvahai|valas|delfiin|pingviin|poro|petteri punak|siili|mäyrä|majava|pöllö|pääsky|kyyhky|peippo|kotka|joutsen|aasi|vuohi|pukki|bee\b|bee, bee|dinos|lohikäär|kenguru|kameli|seepra|virtahe|sarvikuon|kilpikon|käärme|mato|mursu|hylje|hylke|varsa|vasik|kili|eläi|sheep|lamb|duck|bird|shark|monkey|spider|elephant|frog|bunny|rabbit|horse|pony|piippolan|hyttynen|itikka|kärpä|koppakuor|sirkka|sudenkor|tikka|kurki|hanhi|lokki|marsu|hamster|kakadu|papukai|simpanss|gorilla"
lasten = [r for r in J.lista("laulut-lasten") if re.search(ELAIN, r["n"], re.I)]
k = KARKI["lastenlaulu-elain"]
r, puuttuu = J.tulos(lasten, k["karki"], k["pois"])
print("lastenlaulu-elain puuttuu", puuttuu)
kys("r8-lastenlaulu-elain", "Nimeä lastenlaulu, jonka nimessä on eläin", "lajit", r)
joulu = [r for r in J.lista("laulut-joulu") if re.search(r"joulu|christmas|\bxmas|noel|noël|\bjul", r["n"], re.I)]
kys("r8-joululaulu-joulu", "Nimeä laulu, jonka nimessä on joulu, joulupukki tai jokin muu joulu-alkuinen sana", "lajit",
    J.tulos([r for r in joulu if re.search(r"joulu", r["n"], re.I)], KARKI["joulu"]["karki"], KARKI["joulu"]["pois"])[0])

# ---------------------------------------------------------------- 4 artistien nimistä
fi, kaikki, ulk = J.lista("suomalaiset"), J.lista("artnimi-artistit"), J.lista("ulkomaiset")
ihminen = lambda r: r["t"] & {"mies", "nainen", "henkilo"}  # noqa: E731


def nimet(qid, teksti, paikka, v, **kw):
    k = KARKI.get(qid[3:], {})
    r, puuttuu = J.tulos(v, k.get("karki", ()), k.get("pois", ()))
    if puuttuu:
        print("kärjestä puuttuu:", qid, puuttuu)
    kys(qid, teksti, paikka, r, **kw)


def siisti(n):
    return re.sub(r"\s*\([^)]*\)$", "", n).strip()


LUONTO = r"(mäki|mäen|vuori|vuoren|niemi|järvi|lahti|koski|saari|salo|metsä|koivu|kuusi|kuusisto|lehto|lehti|lehtinen|virta|virtanen|joki|ranta|rannan|kivi|maa|niitty|pelto|korpi|suo|lampi|harju|kangas|oja|puro|salmi|vaara|kallio|kivistö|koivisto|laine|aalto|meri|taivas|tähkä|lumi|halla|sora|hiekka|mänty|honka|haapa|haapala|pihlaja|kataja|leppä|leppänen|heinä|heinonen|kanerva|ruusu|kukka|lilja|marja|orvokki|kivelä|mäkelä|järvinen|järvelä|niemelä|niemi|nieminen|laakso|laaksonen|rantanen|koskinen|koskela|lahtinen|saarinen|mäkinen|salonen|salminen|lampinen|tuuli|myrsky|puu|puro|sammal|varpu|oksa|oksanen|juuri|taimi|syrjälä$^)$"
nimet("r8-artisti-luonto", "Nimeä suomalainen artisti, jonka sukunimessä on luontosana (esim. mäki tai lahti)", "suomi",
      [r for r in fi if ihminen(r) and " " in siisti(r["n"]) and re.search(LUONTO, siisti(r["n"]).split()[-1].lower())])
nimet("r8-artisti-nen", "Nimeä suomalainen laulaja tai muusikko, jonka sukunimi päättyy -nen", "suomi",
      [r for r in fi if ihminen(r) and " " in siisti(r["n"]) and siisti(r["n"]).lower().endswith("nen")])
nimet("r8-artisti-aeoe", "Nimeä suomalainen artisti tai yhtye, jonka nimessä on ä tai ö", "suomi",
      [r for r in fi if re.search("[äö]", siisti(r["n"]).lower())])
nimet("r8-yhtye-kaksi-sanaa", "Nimeä suomalainen yhtye, jonka nimessä on kaksi sanaa", "suomi",
      [r for r in fi if "yhtye" in r["t"] and len(J.sanat(siisti(r["n"]))) == 2])
nimet("r8-yhtye-kolme-sanaa", "Nimeä yhtye, jonka nimessä on vähintään kolme sanaa", "maailma",
      [r for r in kaikki if "yhtye" in r["t"] and len(J.sanat(siisti(r["n"]))) >= 3])
nimet("r8-artisti-ja", "Nimeä artisti tai yhtye, jonka nimessä on ja, and tai &-merkki", "maailma",
      [r for r in kaikki if re.search(r"(^| )(ja|and|&|'n'|n'|’n’|n’|und|och|\+)( |$)", siisti(r["n"]).lower())])
nimet("r8-artisti-boy-girl", "Nimeä artisti tai yhtye, jonka nimessä on boy, girl, poika tai tyttö", "maailma",
      [r for r in kaikki if re.search(r"boy|girl|\bpoika|\bpojat|\bpoja|tyttö|tytöt|boi\b|\bboiz", siisti(r["n"]).lower()) and not re.search("boyd|boyer|boyle|boyce|boyes", r["n"].lower())])
nimet("r8-artisti-dj-mc-lil", "Nimeä artisti tai yhtye, jonka nimessä on DJ, MC tai Lil", "maailma",
      [r for r in kaikki if re.search(r"\b(dj|d\.j\.|mc|mcs|mc's|mc’s|lil|lil'|lil’)( |$|-)|deejay", siisti(r["n"]).lower())])


def nimiosat(v, osa, yksin=(), pois=()):
    """Etu- tai sukunimet: suosio tunnetuimman kantajan ja kantajien määrän mukaan."""
    p, m = collections.defaultdict(list), collections.Counter()
    for r in v:
        w = siisti(r["n"]).split()
        if not ihminen(r) or len(w) < 2 or re.search(r"\b(dj|mc|lil|the|ja|and|&|von|van|de|af|big|king|queen|lady|mr|mrs|dr|sir|young|kid|miss|princess|father|mc)\b", r["n"].lower()):
            continue
        x = w[0] if osa == "etu" else w[-1]
        if re.fullmatch(r"[A-ZÅÄÖÉÁÓÍÚÜŠŽÇÑ][a-zåäöéèáóíúüšžçñëïôêâ]+(-[A-ZÅÄÖ][a-zåäöé]+)?", x) and len(x) > 1:
            p[x].append(r["s"])
    s = {n: max(x) + 0.25 * sum(sorted(x)[-12:]) for n, x in p.items()}
    return [n for n in dict.fromkeys(list(yksin) + sorted(s, key=lambda n: (-s[n], n))) if n not in pois]


for qid, teksti, v, osa, paikka in (
        ("r8-etunimi-suomi", "Nimeä etunimi, joka on jollakin suomalaisella laulajalla tai muusikolla", fi, "etu", "suomi"),
        ("r8-sukunimi-suomi", "Nimeä sukunimi, joka on jollakin suomalaisella laulajalla tai muusikolla", fi, "suku", "suomi"),
        ("r8-etunimi-ulkomaat", "Nimeä etunimi, joka on jollakin ulkomaisella laulajalla tai muusikolla", ulk, "etu", "maailma")):
    k = KARKI[qid[3:]]
    kys(qid, teksti, paikka, nimirivit("; ".join(nimiosat(v, osa, k["karki"], k["pois"]))))


# ---------------------------------------------------------------- 5 kotipaikat (Wikidata)
def paikat(haku, kunta=None):
    p = {}
    for r in haku:
        x = p.setdefault(r["p"], {"n": r.get("fi") or r.get("sv") or r.get("en"), "a": set(), "art": {}, "m": r.get("m")})
        x["a"] |= {r[k] for k in ("sv", "en") if r.get(k)}
        x["art"][r["a"]] = (int(r["l"]), r.get("an"))
    return p


MAAT_POIS = re.compile(r"^(Suomi|Finland|Yhdysvallat|Ruotsi|Uusimaa|Lappi|Åland|Ahvenanmaa|Kainuu|Pohjanmaa|Savo|Häme|Karjala|Satakunta|Pirkanmaa|Vienan.*|Pohjois-.*|Etelä-(Suomi|Savo|Karjala|Pohjanmaa)|Keski-Suomi|Varsinais-Suomi)$")


def kotipaikat(qid, teksti, paikka, p, raja=1):
    k = KARKI[qid[3:]]
    v = [(x["n"], sorted(x["a"] - {x["n"]}), sum(sorted((s for s, _ in x["art"].values()), reverse=True)[:8]) + 4 * len(x["art"]))
         for x in p.values() if x["n"] and not re.match(r"Q\d+$", x["n"]) and not MAAT_POIS.match(x["n"]) and len(x["art"]) >= raja]
    v = [x for x in v if x[0] not in k["pois"]]
    v.sort(key=lambda x: (-x[2], x[0]))
    kys(qid, teksti, paikka, nimirivit("; ".join(k["karki"]), pohja=[(re.sub(r"\s*\([^)]*\)$", "", n), a) for n, a, _ in v]), vajaa=True)


kotipaikat("r8-kotipaikka-suomi", "Nimeä suomalainen paikkakunta, josta tulee joku artisti tai yhtye", "suomi", paikat(r8_haut.suomi()))
# ---------------------------------------------------------------- 6 pelin nykyiset listat ja tagit
for qid, teksti, paikka, lista, ehto in (
        ("r8-duetto-suomi", "Nimeä suomalainen duetto tai biisi, jolla on kaksi esittäjää", "biisit", "hitit-biisit", {"t": [["duetto"], ["suomi"]]}),
        ("r8-listaykkonen-suomi", "Nimeä suomalainen biisi, joka on ollut Suomen listaykkönen", "biisit", "hitit-biisit", {"t": [["fi1"], ["suomi"]]}),
        ("r8-listaykkonen-ulko", "Nimeä ulkomainen biisi, joka on ollut Suomen listaykkönen", "biisit", "hitit-biisit", {"t": [["fi1"], ["ulko"]]}),
        ("r8-kanada-mies", "Nimeä kanadalainen miesartisti", "maailma", "maat-artistit", {"t": [["Q16"], ["mies"]]}),
        ("r8-pohjola-yhtye", "Nimeä pohjoismainen yhtye Suomen ulkopuolelta", "maailma", "maat-artistit", {"t": [["pohjola"], ["yhtye"]]}),
        ("r8-pohjola-nainen", "Nimeä pohjoismainen naisartisti Suomen ulkopuolelta", "maailma", "maat-artistit", {"t": [["pohjola"], ["nainen"]]}),
        ("r8-yli70-naislaulaja", "Nimeä yli 70-vuotias elossa oleva naislaulaja", "maailma", "ihmiset-idat", {"t": [["yli70"], ["nainen"], ["laulaja"]]}),
        ("r8-yli70-ulkomainen-mies", "Nimeä yli 70-vuotias elossa oleva ulkomainen miesartisti", "maailma", "ihmiset-idat", {"t": [["yli70"], ["ulk"], ["mies"]]}),
        ("r8-kuollut-2000", "Nimeä 2000-luvulla (vuosina 2000–2009) kuollut muusikko", "maailma", "ihmiset-kuolleet", {"t": [["k-2000"]]}),
        ("r8-artisti-w", "Nimeä artisti tai yhtye, jonka nimi alkaa W-kirjaimella", "kirjain", "artnimi-artistit", {"a": "w"}),
        ("r8-artisti-u", "Nimeä artisti tai yhtye, jonka nimi alkaa U-kirjaimella", "kirjain", "artnimi-artistit", {"a": "u"}),
        ("r8-artisti-z", "Nimeä artisti tai yhtye, jonka nimi alkaa Z-kirjaimella", "kirjain", "artnimi-artistit", {"a": "z"}),
        ("r8-biisi-fi-v", "Nimeä suomalainen biisi, jonka nimi alkaa V-kirjaimella", "kirjain", "perinne-biisit-fi", {"a": "v"}),
        ("r8-biisi-fi-j", "Nimeä suomalainen biisi, jonka nimi alkaa J-kirjaimella", "kirjain", "perinne-biisit-fi", {"a": "j"}),
        ("r8-biisi-fi-e", "Nimeä suomalainen biisi, jonka nimi alkaa E-kirjaimella", "kirjain", "perinne-biisit-fi", {"a": "e"}),
        ("r8-biisi-fi-o", "Nimeä suomalainen biisi, jonka nimi alkaa O-kirjaimella", "kirjain", "perinne-biisit-fi", {"a": "o"})):
    n = sum(1 for r in J.lista(lista) if all(set(g) & r["t"] for g in ehto.get("t", [])) and (not ehto.get("a") or re.sub("^the ", "", nrm(r["n"])).startswith(ehto["a"])))
    print(f"yhdistelmä {qid} {lista} n={n}")
    assert n >= 60, qid
    kys(qid, teksti, paikka, lista=lista, ehto=ehto)

json.dump({"aihe": "r8-uudet", "lahteet": ["käsin koottu yleissanasto", "pelin nykyiset listat", "Wikidata SPARQL (tv-sarjat, kotipaikat)"],
           "listat": LISTAT, "kysymykset": KYS}, open(ULOS, "w"), ensure_ascii=False, separators=(",", ":"))
if os.environ.get("NAYTTEET"):
    print("\n".join(f"{a}: {'; '.join(b)}" for a, b in NAYTTEET))
print(len(KYS), "kysymystä")
