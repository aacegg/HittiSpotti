"""Levyjahdin korjaukset, kierros 2: suomalaiset artistit ja yhtyeet.

    python3 scripts/harvinainen/kerays/r2-suomiartistit.py <pelin kopio> <välitiedostot>

Lukee pelin listat kopiosta ja kirjoittaa data/korjaukset/r2-suomiartistit.json.
Lähteet: HittiSpotin katalogi (artistit, vuodet, tyylit), Deezer (samankaltaiset
artistit, suomalaiset soittolistat, Vain elämää -kaudet, biisit), MusicBrainz
(sukupuoli, oikea nimi, biisit), en.wikipedia (listaykköset). Suosiojärjestys
ja ilmeiset tyylit on korjattu käsin.
"""
import collections, functools, json, re, sys
from pathlib import Path

HAK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HAK))
import koonti  # noqa: E402
from nimet import nrm  # noqa: E402

PELI, VALI = Path(sys.argv[1]), Path(sys.argv[2])
ULOS = HAK / "data" / "korjaukset" / "r2-suomiartistit.json"
KYS = json.loads((PELI / "kysymykset.json").read_text())["kysymykset"]
LISTAT = {}


def av(n):
    return re.sub(r"^the ", "", nrm(n))


def lista(lid):
    if lid not in LISTAT:
        fs = sorted((PELI / lid).glob("*.json")) if (PELI / lid).is_dir() else [PELI / f"{lid}.json"]
        d = {}
        for f in fs:
            for a, i, n, p, t in json.loads(f.read_text()):
                d.setdefault(i, {"n": n, "p": p, "t": set(t.split()), "a": set()})["a"].add(a)
        LISTAT[lid] = sorted(d.values(), key=lambda r: -r["p"])
    return LISTAT[lid]


@functools.lru_cache(None)
def al(lid):
    d = {}
    for r in lista(lid):
        for a in [av(r["n"]), *r["a"]]:
            d.setdefault(a, r)
    # oma nimi voittaa toisen aliaksen
    for r in reversed(lista(lid)):
        d[av(r["n"])] = r
    return d


U = {k: collections.defaultdict(d) for k, d in (("lisaa", dict), ("alias", dict), ("suosio", dict), ("pois", list), ("tagi_pois", dict))}
S = lambda s: [x.strip() for x in s.split(";") if x.strip()]

# ---------------------------------------------------------------- suosio
# Suosio listalla "suomalaiset" (Cheek 372, sija 50 noin 85, sija 100 noin 50, sija 200 noin 26).
SUOSIO = {
    "Ares": 95, "Olga": 42, "emma & matilda": 60, "Ahti": 45, "Vicky Rosti": 50, "Anna Abreu": 72, "Eppu Normaali": 200, "HIM": 130,
    "The Rasmus": 122, "Popeda": 135, "Dingo": 118, "Yö": 108, "Kirka": 105, "Paula Koivuniemi": 105, "Juice Leskinen": 135,
    "Kari Tapio": 115, "J. Karjalainen": 118, "Danny": 88, "Hector": 82, "Darude": 84, "Hurriganes": 72, "CMX": 58, "Eino Grön": 60,
    "Mikko Alatalo": 64, "Michael Monroe": 58, "Ville Valo": 74, "Jean Sibelius": 66, "Olavi Virta": 66, "Tapio Rautavaara": 62,
    "Reijo Taipale": 52, "Juha Vainio": 60, "Matti Nykänen": 40, "Fredi": 33, "Topi Sorsakoski": 50, "Matti ja Teppo": 62,
    "Marko Hietala": 38, "Tuomas Holopainen": 32, "Olli Lindholm": 44, "Toni Wirtanen": 46, "Lauri Ylönen": 36, "Alexi Laiho": 26,
    "Mr. Lordi": 27, "Samu Haber": 44, "Jonne Aaron": 31, "Paula Vesala": 52, "Mira Luoti": 23, "Martti Syrjä": 24, "Ismo Alanko": 42,
    "M. A. Numminen": 34, "Arja Saijonmaa": 26, "Laila Kinnunen": 27, "Annikki Tähti": 14, "Georg Malmstén": 18, "Henry Theel": 8,
    "Armi Aavikko": 25, "Pepe Willberg": 21, "Dave Lindholm": 20, "Karita Mattila": 11, "Esa-Pekka Salonen": 13, "Kauko Röyhkä": 14,
    "Kari Peitsamo": 8, "Remu Aaltonen": 28, "Jope Ruonansuu": 24, "Jaakko Teppo": 21, "Gösta Sundqvist": 21, "Andy McCoy": 20,
    "Leningrad Cowboys": 44, "Neljä Ruusua": 47, "Ultra Bra": 47, "Sielun Veljet": 33, "Don Huonot": 37, "Maustetytöt": 36,
    "Fintelligens": 47, "Pikku G": 42, "Kotiteollisuus": 40, "Stam1na": 33, "Turmion Kätilöt": 36, "Viikate": 26,
    "Aikakone": 44, "Raptori": 27, "Kwan": 29, "Negative": 26, "Eini": 26, "Aki Sirkesalo": 23, "Tommi Läntinen": 27,
    "Joel Hallikainen": 14, "Erkki Junkkarinen": 13, "Maarit Hurmerinta": 13, "Blind Channel": 72, "Kasmir": 44, "Reino Nordin": 36,
    "Vesta": 40, "Teemu Keisteri": 38, "Linda Lampenius": 46, "Hevisaurus": 34, "Ella ja Aleksi": 14, "Anna Hanski": 26,
    "Sleepy Sleepers": 33, "Hanna Pakarinen": 44, "Timo Rautiainen": 14, "Jouni Hynynen": 12, "Dave Lindholm": 20,
    "Pauli Hanhiniemi": 12, "Heikki Salo": 7, "Reino Helismaa": 7, "Wigwam": 14, "Mimmit": 8, "Ti-Ti Nalle": 14, "Kummeli": 12,
    "Pete Parkkonen": 60, "Tarja Turunen": 66, "Bomfunk MC’s": 60, "Miljoonasade": 40, "Tehosekoitin": 40, "Egotrippi": 38,
    "Mamba": 42, "Souvarit": 12, "Finlanders": 9, "Tuure Kilpeläinen": 20, "Riki Sorsa": 34, "Vexi Salmi": 9, "Bat & Ryyd": 12,
    "Freud Marx Engels & Jung": 9, "Mercedes Bentso": 9, "Smack": 6, "Peer Günt": 12, "Loituma": 8, "Jore Marjaranta": 13,
    "Petra": 8, "Terhi Kokkonen": 6, "Ilkka Alanko": 8, "Sani": 14, "Aki Tykki": 14, "Anne Mattila": 34, "Meiju Suvas": 40,
    "Janne Tulkki": 11, "Armi ja Danny": 20, "Kuunkuiskaajat": 8, "XL5": 5, "Ti-Ti Nalle": 10, "Tippa": 22,
}
# Uudet nimet: nimi, m/n/y, suosio, aliakset
UUDET = [
    ("emma & matilda", "y", 60, ["emma ja matilda", "emma", "matilda"]),
    ("Armi ja Danny", "y", 20, ["armi & danny", "danny ja armi", "danny & armi"]),
    ("Smurffit", "y", 14, ["smurffi", "smurfs"]), ("Rajaton", "y", 9, []), ("Club for Five", "y", 7, ["club for 5"]),
    ("J. Karjalainen & Mustat Lasit", "y", 24, ["j karjalainen ja mustat lasit", "karjalainen ja mustat lasit"]),
    ("J. Karjalainen Yhtyeineen", "y", 8, []), ("Seksikäs-Suklaa & Dosdela", "y", 15, ["seksikäs suklaa ja dosdela", "seksikäs suklaa"]),
    ("Kuningas Pähkinä & Setä Tamu", "y", 7, ["kuningas pähkinä ja setä tamu"]), ("Solonen & Kosola", "y", 8.6, ["solonen ja kosola"]),
    ("Eero ja Jussi", "y", 5, ["eero ja jussi & the boys", "eero & jussi"]),
    ("Joalin", "n", 11, ["joalin loukamaa"]), ("Louie Blue", "m", 8, []), ("Rosa Coste", "n", 6, []), ("Laura Moisio", "n", 2.5, []),
    ("Karim B", "m", 5, []), ("Danitello", "m", 4, []), ("Alina Burnet", "n", 4, []), ("Mikael Laurent", "m", 5, []),
    ("Hussa", "m", 4, []), ("Lilja Lundén", "n", 3, []), ("ellimei", "n", 3, []), ("El Migu", "m", 4, []), ("Haavat", "y", 3, []),
    ("Suistamon Sähkö", "y", 2.5, []), ("Anna Järvinen", "n", 3, []), ("Risto Räppääjä", "m", 6, []),
    ("Pikku Papun Orkesteri", "y", 6, ["pikku papu"]), ("Soiva Siili", "y", 5, []), ("Lastenmusiikkiorkesteri Loiskis", "y", 5, ["loiskis"]),
    ("Herra Heinämäen lato-orkesteri", "y", 7, ["herra heinämäki", "heinämäki", "herra heinämäki ja lato-orkesteri"]),
    ("Pikku Orava", "y", 6, ["pikkuoravat", "pikku oravat"]), ("Kikattava Kakkiainen", "y", 4, []), ("DJ Ibusal", "m", 4.5, ["ibusal"]),
    ("Tanssiorkesteri Ässät", "y", 3, []), ("Jore & Zpoppa", "y", 30, ["jore ja zpoppa"]), ("Rautakoura", "y", 2, []),
]
UUSI = {av(n): (s, p, a) for n, s, p, a in UUDET}

M = {av(r["n"]): r["p"] for r in lista("suomalaiset")}
for r in lista("suomalaiset"):
    for a in r["a"]:
        M.setdefault(a, r["p"])

# Vieraat ja katkelmat pois suomalaisista
FRAGMENTIT = S("emma;matilda;Bat;Ryyd;Freud Marx Engels;Jung;Janji;Johnning;nublu;Basshunter;Joost;Pandora;Viidakkorumpu;Napander;Grand Slam;Tea;Armi")
# Näytetään virallisella esiintyjänimellä, ei henkilön omalla
UUDELLEEN = {"Aris Christian Staboulis": "Ares", "Ahti Peltonen": "Ahti", "Olga Heikkala": "Olga", "Atte Toikka": "MKDMSK", "Viivi Ågren": "keiju",
             "Konsta Saajanto": "HurHur", "Teemu Saario": "Chebaleba", "Seppo Lampela": "Steen1", "Sakke Aalto": "Keko Salata",
             "Farbod Karimi": "Fabe", "Kerim Khalid Ahmed Muslah": "KERZA", "Bertta Seppälä": "Bee", "Elli Haloo": "Ellips",
             "Tippa": "Tippa-T", "Teemu Keisteri": "Windows95man"}
SUOSIO |= {"Windows95man": SUOSIO.pop("Teemu Keisteri"), "Tippa-T": SUOSIO.pop("Tippa"), "MKDMSK": 24, "keiju": 17, "HurHur": 15, "Bee": 14,
           "Chebaleba": 9, "Steen1": 9, "Keko Salata": 6, "Fabe": 5, "KERZA": 14.4, "Ellips": 14}
for n, p in SUOSIO.items():
    M[av(n)] = p
for n, (_, p, _) in UUSI.items():
    M[n] = max(p, SUOSIO.get(n, 0))
for a, b in (("virve rosti", "vicky rosti"), ("abreu", "anna abreu")):
    M[a] = M[b]


def kohta(lid, m, ehto=lambda r: True):
    """Sija koko listalla sille, jonka suosio on m: yhtä monta tunnetumpaa edellä kuin suomalaisten listalla."""
    ix = [i for i, r in enumerate(lista(lid)) if av(r["n"]) in M and ehto(r)]
    k = sum(M[av(lista(lid)[i]["n"])] > m for i in ix)
    return ix[min(k, len(ix) - 1)] if ix else len(lista(lid)) // 2


def lisaa(lid, nimi, tagit=(), aliakset=(), m=None, sija=None, ehto=lambda r: True):
    k = av(nimi)
    r = al(lid).get(k)
    if r is not None and av(r["n"]) != k and nimi not in UUDELLEEN.values() and k not in UUSI:
        nimi, k = r["n"], av(r["n"])        # löytyy aliaksena: täydennetään sitä riviä
    x = U["lisaa"][lid].setdefault(k, {"n": nimi})
    if tagit:
        x["t"] = sorted({*x.get("t", []), *tagit})
    if aliakset:
        x["a"] = sorted({*x.get("a", []), *aliakset})
    if (r is None or av(r["n"]) != k) and "sijalle" not in x:
        x["sijalle"] = sija if sija is not None else kohta(lid, m if m is not None else M.get(k, 2), ehto)


SUKU = {"m": "mies", "n": "nainen", "y": "yhtye"}
SUOMALAISTAGI = {}
for r in lista("suomalaiset"):
    t = r["t"] & {"mies", "nainen", "yhtye"}
    if len(t) == 1:
        SUOMALAISTAGI[av(r["n"])] = next(iter(t))
        for a in r["a"]:
            SUOMALAISTAGI.setdefault(a, next(iter(t)))
for n, (s, _, _) in UUSI.items():
    SUOMALAISTAGI[n] = SUKU[s]
# Katalogista tulleet, joilta tagi puuttui kokonaan
TAGITTA = {
    "mies": S("Hugo;Jokrates;Zpoppa;Davy;Jaakko Kulta;Aarne Tenkanen;Dw;RobbeBoy;Lage;Samuell;Van Hegen;Rölli;Munamies;Jumal Velho;Phimi;"
              "Victor Nordis;KERZA;DAVI;Herba;Lakko;McLäskiTissi;Cavallini;Tupe.;Joe L;Martti Vainaa;Kirka Rapitzin;Vepu;"
              "DJ Oku Luukkainen;Aarne Alligaattori;M//O"),
    "nainen": S("Ida;S4RA;Mercedes Bentso;Sara Maria Forsberg;Ronja Stanley;Linda Fredriksson"),
    "yhtye": S("Sallitut Aineet;AikaPoliisi;Helsinki Philharmonic Orchestra;Erkki Liikanen ja Tuire Pentikäinen"),
}
for t, nimet in TAGITTA.items():
    for n in nimet:
        SUOMALAISTAGI[av(n)] = t
        if av(n) in al("suomalaiset"):
            lisaa("suomalaiset", n, [t])

# ---------------------------------------------------------------- perusnimilistat
LYHYT = lambda n: len(re.sub(r"[^a-z0-9åäöé]", "", n.lower())) <= 4


def nimitagit(n, t):
    ulos = ["n-lyhyt"] if LYHYT(n) else []
    return ulos + (["n-yksinimi"] if t != "yhtye" and " " not in n.strip() else [])


for lid in ("suomalaiset", "suomi-artistit", "artnimi-artistit"):
    for n, s, p, a in UUDET:
        t = SUKU[s]
        lisaa(lid, n, [t] + (["suomi", *nimitagit(n, t)] if lid == "artnimi-artistit" else []), a)
    omat = {av(r["n"]): r for r in lista(lid)}
    for n, p in SUOSIO.items():
        if av(n) in omat and abs(omat[av(n)]["p"] - p) > 1:
            U["suosio"][lid][omat[av(n)]["n"]] = p
    # katalogin nimet, jotka ovat vain "suomalaiset"-listalla
    if lid != "suomalaiset":
        A = al(lid)
        for r in lista("suomalaiset")[:900]:
            k = av(r["n"])
            if k not in A and r["n"] not in FRAGMENTIT and k in SUOMALAISTAGI and r["n"] not in UUDELLEEN:
                lisaa(lid, r["n"], [SUOMALAISTAGI[k]] + (["suomi", *nimitagit(r["n"], SUOMALAISTAGI[k])] if lid == "artnimi-artistit" else []))
for n in FRAGMENTIT:
    for lid in ("suomalaiset", "suomi-artistit"):
        if any(r["n"] == n for r in lista(lid)):
            U["pois"][lid].append(n)

# ---------------------------------------------------------------- esiintyjänimet
LAULULISTA = re.compile(r"^(biisi|bm-|alb|levyt|laulut|hitit|nimet|ulkom-|teema|perinne-(bi|fi|ulk|isk|tangot)|uudet-(k|vanha)|paikat|sanat|arki|tutut|kisat-(fes|kei))")
for lid in sorted({q["l"] for q in KYS}):
    if LAULULISTA.match(lid) or lid.startswith("uudet-etunimi"):
        continue
    for r in lista(lid):
        uusi = UUDELLEEN.get(r["n"])
        if not uusi or any(x["n"] == uusi for x in lista(lid)):
            continue
        t = set(r["t"]) | (set(nimitagit(uusi, "mies")) if lid == "artnimi-artistit" else set())
        x = {"n": uusi, "a": sorted({*r["a"], nrm(r["n"])}), "t": sorted(t)}
        x["sijalle"] = min(lista(lid).index(r), kohta(lid, M[av(uusi)]))
        vanha = U["lisaa"][lid].get(av(uusi))
        if vanha:
            x["t"] = sorted({*x["t"], *vanha.get("t", [])})
        U["lisaa"][lid][av(uusi)] = x
        U["pois"][lid].append(r["n"])

for lid in ("suomalaiset", "suomi-artistit", "artnimi-artistit"):
    A = {av(r["n"]): r["n"] for r in lista(lid)}
    for n, a in {"Souvarit": ["lasse hoikka ja souvarit", "lasse hoikka & souvarit"], "Agents": ["topi sorsakoski ja agents", "topi sorsakoski & agents"],
                 "Vicky Rosti": ["virve vicky rosti", "virve rosti"], "Tea Hiilloste": ["tea"], "Armi Aavikko": ["armi"], "Martti Servo": ["martti servo ja napander", "martti servo & napander"],
                 "Juice Leskinen Grand Slam": ["grand slam"], "Pepe & Paradise": ["pepe willberg & the paradise", "pepe willberg ja paradise"],
                 "Bomfunk MC’s": ["bomfunk"], "Kalevauva.fi": ["kalevauva"], "Hevisaurus": ["hevisaurukset"], "Sallitut Aineet": ["martti vainaa ja sallitut aineet", "martti vainaa & sallitut aineet"],
                 "Seminaarinmäen mieslaulajat": ["semmarit"], "Kuumaa": ["kuumaa yhtye"], "Humppa-Veikot": ["humppaveikot"], "Vesterinen Yhtyeineen": ["tero vesterinen"],
                 "Aarne Alligaattori": ["aarne alligaattori ja viidakkorumpu", "aarne alligaattori & viidakkorumpu"], "Bat & Ryyd": ["bat ja ryyd"]}.items():
        if av(n) in A:
            U["alias"][lid][A[av(n)]] = a

# ---------------------------------------------------------------- hiphop
hh = lambda r: "Q33" in r["t"]
H = "tyylit-artistit-hiphop"
RAPPARIT = S(
    "Blacflaco;Jore;Zpoppa;Lord Est;Isaac Sene;Roope Salminen;Raappana;Hugo;Jokrates;Dw;Cavallini;Nopsajalka;Joniveli;Karim B;Mikael Laurent;Hussa;"
    "Jaakko Kulta;Vepu;Tupe.;Joe L;Elias Gould;Axel Kala;Ege Zulu;Sara Bee;Davy;DAVI;Phimi;Victor Nordis;Van Hegen;M//O;RobbeBoy;Lage;S4RA;Överi;"
    "Kirka Rapitzin;Jami Faltin;Louie Blue;Kasmir;Goldielocks;Medi;Edorf;Voli;OX;Iso H;Stepa;Jodarok;Laineen Kasperi;Lauri Haav;Super Janne;Lavis;Ameeba;"
    "Solonen;Raimssi;Edu Kehäkettunen;Skandaali;Eino Antiwäkki;Kalle Kinos;Adi L Hasla;Silkinpehmee;Olli Antonio;Spesialisti;Pijall;Kosola;Kriso;"
    "Puhuva Kone;RJaarli;Draama-Helmi;Ramses II;Versace Henrik;Hätä-Miikka;Toinen Kadunpoika;Setä Koponen;Lossi Turunen;Bleakk;KERZA;Kesken;"
    "Tiedemies;Prinssi Jusuf;Jyrise;Kike;Apollo;Rauhatäti;Luomuhappo;Ideaali;Myyrä;Llapsi;Chebaleba;Lukas Leon;Seksikäs-Suklaa;Dosdela;Kuningas Pähkinä;"
    "Setä Tamu;Tommy Lindgren;Pajafella;VilleGalle;Shrty;Sliki;Bizi;Costi;Melo;Jambo;Averagekidluke;William;Korelon;Poju;El Migu;Danitello;Tippa-T;"
    "Lakko;Herba;Hank Solo;Elias Kaskinen")
EI_RAP = {av(x) for x in S("Elias Kaskinen;Poju;Danitello;El Migu;Kasmir")}
FI = al("suomalaiset")
OUDOT = []
for n in RAPPARIT:
    k = av(n)
    if k in EI_RAP:
        continue
    t = SUOMALAISTAGI.get(k)
    if t not in ("mies", "nainen") or (k not in FI and k not in UUSI and n not in UUDELLEEN.values()):
        OUDOT.append(n)
        continue
    lisaa(H, n, ["Q33", "henkilo", t, "r-laulaja", "r-rappari"], ehto=hh)
for n in S("Kapteeni Ä-ni;Pasi ja Anssi;Atomirotta;Kymppilinja;Kuningasidea;Bat & Ryyd;Hausmylly;Freud Marx Engels & Jung;Portion Boys;Ursus Factory;"
           "Soul Captain Band;Koirat;Jore & Zpoppa;Seksikäs-Suklaa & Dosdela;Solonen & Kosola;Kuningas Pähkinä & Setä Tamu;Veljenpojat;Töölön Ketterä;"
           "Saimaa;Tiisu;Hannibal & Soppa;Justimus;GG Caravan;Nyrkkitappelu;Finnish Hockey Mafia"):
    k = av(n)
    if (k in FI or k in UUSI) and n not in ("Hausmylly", "Saimaa", "Tiisu", "GG Caravan", "Nyrkkitappelu", "Finnish Hockey Mafia"):
        lisaa(H, n, ["Q33", "yhtye"], UUSI.get(k, (0, 0, []))[2], ehto=hh)
U["tagi_pois"][H]["Will.i.am"] = ["Q33"]

# ---------------------------------------------------------------- iskelmä, laulaja-lauluntekijät, kitaristit, metalli
ISK = S(
    "Topi Sorsakoski;Taiska;Laura Voutilainen;Anna Eriksson;Pirkko Mannola;Jamppa Tuominen;Rauli Badding Somerjoki;Mikko Alatalo;Eini;Armi Aavikko;"
    "Kai Hyttinen;Lauri Tähkä;Erika Vikman;Arttu Wiskari;Kaija Koo;Antti Ketonen;Janne Tulkki;Janne Hurme;Jorma Kääriäinen;Lasse Hoikka;Eveliina Kurki;"
    "Kaija Lustila;Heidi Kyrö;Heidi Pakarinen;Teemu Roivainen;Mira Sunnari;Kaija Pohjola;Sammy Babitzin;Päivi Paunu;Carola;Anneli Saaristo;Anna Hanski;"
    "Johnny Liebkind;Kari Kuuva;Esa Pakarinen;Vesa-Matti Loiri;Olli Lindholm;Samuli Edelmann;Anneli Mattila;Matti Ruohonen;Seppo Ruohonen;Kimmo Kleemola;"
    "Tarmo Pihlajaniemi;Kyösti Mäkimattila;Susanna Heikki;Mona Carita;Tea Hiilloste;Jesse Kaikuranta;Mikael Konttinen;Johanna Kurkela;Rosita Luu;Hanna Ekola;"
    "Riki Sorsa;Pave Maijanen;Simo Salminen;Eemeli;Viktor Klimenko;Leif Wager;Tamara Lund;Maynie Sirén;Ansa Ikonen;Tauno Palo;Harri Marstio;"
    "Ritva Oksanen;Marko Haavisto;Nina Tapio;Kristina Hautala;Eija Merilä;Mikko Mäkeläinen;Osmo Rutanen;Tuula Amberla;Irina Milan;Pauliina Kumpulainen;"
    "Henna Heikkinen;Arja Sipola;Diandra;Martti Servo;Olli Halonen;Olavi Uusivirta;Jukka Ruusumaa;Faija;Aarne Tenkanen;Jean-Pierre Kusela;Vera Telenius;"
    "Veikko Lavi;Eero Raittinen;Timo Koivusalo;Isto Hiltunen;VeePee Lehto;Eino Valtanen;Matti Louhivuori;Saija Tuupanen;Ari Klem;Mikko Harju;Antti Railio;"
    "Suvi Teräsniska;Jarkko Ahola;Jope Ruonansuu;Marco Lundberg;Jari Sillanpää;Erin;Juha Metsäperä;Ann-Christine;Laila Halme;Robin (Esa Simonen)")
E_I = {av(x) for x in S("Olavi Uusivirta;Matti Louhivuori;Jope Ruonansuu;Eino Valtanen")}
isk = lambda r: "Q33" in r["t"] and "henkilo" in r["t"]
for n in ISK:
    k = av(n)
    if k in E_I or k not in FI or SUOMALAISTAGI.get(k) not in ("mies", "nainen"):
        if k not in E_I:
            OUDOT.append("isk " + n)
        continue
    lisaa("tyylit-artistit-iskelma", n, ["Q33", "henkilo", SUOMALAISTAGI[k], "r-laulaja"], ehto=isk)

LL = S("Irina;Olavi Uusivirta;Jukka Kuoppamäki;Rauli Badding Somerjoki;Gösta Sundqvist;Mariska;Kari Peitsamo;Kauko Röyhkä;Pelle Miljoona;Aki Sirkesalo;"
       "Joel Hallikainen;Jarkko Martikainen;Ville Valo;Laura Närhi;Aliisa Syrjä;Heikki Hela;Kerkko Koskinen;Ville Leinonen;Jesse Kaikuranta;Lauri Haav;Knipi;"
       "Antti Autio;Laura Moisio;Viivi;Pehmoaino;Marko Haavisto;Hassan Maikal;Vilma Alina;Ilta;Pyhimys;Matti Johannes Koivu;Stig;Jore Marjaranta;Elastinen;"
       "Tuure Boelius;Mikael Gabriel;Martti Syrjä;Samu Haber;Timo Rautiainen;Tuomas Holopainen;Robin Packalen;M. A. Numminen;Janna;Kasmir;Reino Nordin;Aki Tykki;"
       "Antti Ketonen;Olga;Ares;Jouni Hynynen;Marko Hietala;Vesta;Cheek;Käärijä;Gettomasa;Hanna Ekola;Emma Salokoski;Mikko Joensuu;Kalle Ahola;Tuomas Kauhanen;"
       "Benjamin;Jonne Aaron;Lauri Ylönen;Veikko Lavi;Martti Servo;Kake Randelin;Juha Metsäperä;Lyyti;Tuuli;Ida Paul;Kalle Lindroth;Heikki Salo;Hannu Aravirta;"
       "Terhi Kokkonen;Iisa;Rosa Coste;Alina Burnet;Lilja Lundén;Anna Järvinen;Laura Voutilainen;Jaakko Teppo;Georg Malmstén;Neumann;Ville Laihiala;Kojo")
E_L = {av(x) for x in S("Hannu Aravirta;Laura Voutilainen;Kojo;Kake Randelin;Hanna Ekola")}
for n in LL:
    k = av(n)
    if k in E_L:
        continue
    if (k in FI or k in UUSI) and SUOMALAISTAGI.get(k) in ("mies", "nainen"):
        lisaa("tyylit-artistit-lauluntekija", n, ["Q33", "henkilo", "r-laulaja", SUOMALAISTAGI[k]], ehto=hh)
    else:
        OUDOT.append("ll " + n)

for n in S("Mikko Alatalo;Eero Raittinen;Frank Robson;Samuli Putro;Olavi Uusivirta;Antti Autio;Arttu Wiskari;Tuure Kilpeläinen;Gösta Sundqvist;Maija Vilkkumaa;"
           "Erin;Hannu Lindblom;Jore Marjaranta;Kauko Röyhkä;Kari Peitsamo;Kalle Ahola"):
    k = av(n)
    if k in FI and SUOMALAISTAGI.get(k) in ("mies", "nainen") and n not in ("Eero Raittinen", "Hannu Lindblom"):
        lisaa("tyylit-artistit-kitaristi", n, ["Q33", "henkilo", SUOMALAISTAGI[k], "r-kitaristi", "r-laulaja"], ehto=hh)
    elif k not in FI:
        OUDOT.append("kit " + n)
# Kitaristina tunnetuimmat kärkeen
KITARA = S("Alexi Laiho;Andy McCoy;Esa Pulliainen;Emppu Vuorinen;Albert Järvinen;Costello Hautamäki;Dave Lindholm;J. Karjalainen;Juice Leskinen;Toni Wirtanen;"
           "Pantse Syrjä;Mikko Lindström;Jukka Tolonen;Erja Lyytinen;Jouni Hynynen;Juha Torvinen;Pepe Ahlqvist;Ben Granfelt;Timo Tolkki;Pauli Rantasalmi;Samu Haber;"
           "Ismo Alanko;Juha Tapio;Anssi Kela;Olli Lindholm;Heikki Silvennoinen;Roope Latvala;Kie von Hertzen;Esa Holopainen;Jani Liimatainen;Tuomari Nurmio;"
           "Marzi Nyman;Nasty Suicide;Antti Hyyrynen;Timo Rautiainen;Ile Kallio;Riku Mattila;Peter Lerche;Topi Sorsakoski;Sipe Santapukki;Elias Viljanen")

ME = "tyylit-artistit-metalli"
me = lambda r: "Q33" in r["t"] and "yhtye" in r["t"]
for n, t in {"Negative": "g-glam", "Rytmihäiriö": "g-thrash", "Peer Günt": "g-heavy", "Zero Nine": "g-heavy", "Cyan Kicks": "g-altmetal", "Temple Balls": "g-glam",
             "One Desire": "g-heavy", "S-TOOL": "g-heavy", "Jess and the Ancient Ones": "g-heavy", "Luna Kills": "g-metalcore", "Tyrantti": "g-heavy",
             "Rautakoura": "g-heavy", "CMX": "g-altmetal", "Smackbound": "g-heavy", "Raaka-Aine": "g-thrash", "Maj Karma": "g-altmetal"}.items():
    if av(n) in FI or av(n) in UUSI:
        lisaa(ME, n, ["Q33", "yhtye", t], ehto=me)

# ---------------------------------------------------------------- yhtyeet
YK, YS, YJ = "yhtye-kaikki", "yhtye-suomi", "yhtye-jasenet"
yt = collections.defaultdict(set)
for n in S("Absoluuttinen Nollapiste;Taikapeili;Kuningasidea;Sir Elwoodin hiljaiset värit;Rautakoura;Lama;Hevisaurus;Kaaos;Timo Rautiainen & Trio Niskalaukaus;"
           "Solistiyhtye Suomi;Sotajumala;Raskasta joulua;Lapinlahden Linnut;KOM-teatteri;Turo’s Hevi Gee;Kilpi;RosvoSektori;Sara;Koirat;Seminaarinmäen mieslaulajat;Smurffit;"
           "Rajaton;Armi ja Danny;Seksikäs-Suklaa & Dosdela;Kuningas Pähkinä & Setä Tamu;Solonen & Kosola;Eero ja Jussi;Suistamon Sähkö;Tanssiorkesteri Ässät;"
           "J. Karjalainen & Mustat Lasit;Mustat Lasit;Maj Karma;Teleks;Pikku Orava;Kikattava Kakkiainen;Haavat;Verjnuarmu;Kaseva;Frigg;Lyijykomppania"):
    yt[n].add("nimi-fi")
for n in ("Frigg", "Kaseva", "Teleks"):
    yt.pop(n)
for n in S("Agents;Boycott;Beat;Giant Robot;Royals;Zero Nine;Temple Balls;Luna Kills;Lemonator;Topmost;Hanoi Rocks;Insomnium;Dreamtale;Club for Five;Killer;Smack;Bogart Co.;"
           "Dallas Superstars;Private Line;Rapture;Battlelore;Immortal Souls;Suburban Tribe;Torture Killer;Husky Rescue;Oz;Ruger Hauer;Bloodpit;Movetron;Finlanders"):
    yt[n].add("nimi-en")
for n in ("Insomnium", "Oz", "Ruger Hauer"):
    yt.pop(n)
U["tagi_pois"][YS]["Topmost"] = U["tagi_pois"][YK]["Topmost"] = ["nimi-fi"]
U["tagi_pois"][YS]["Sir Elwoodin hiljaiset värit"] = U["tagi_pois"][YK]["Sir Elwoodin hiljaiset värit"] = ["nimi-en"]
for n in S("Ruusut;Lasten hautausmaa;Litku Klemetti;Luna Kills;Tulipunaruusut;Metro-tytöt;Waldo’s People;Husky Rescue;Norma John;Pintandwefall;emma & matilda;Rajaton;"
           "Club for Five;Suistamon Sähkö;Armi ja Danny"):
    yt[n].add("naislaulu")
for n in S("Nylon Beat;Gimmel;Kwan;Stone;Wigwam;Elonkerjuu;Noitalinna huraa!;Kaseva;Karkkiautomaatti;Bodom After Midnight;Juice Leskinen Slam;Smack;CatCat;Kapasiteettiyksikkö;"
           "Kerkko Koskinen Kollektiivi;Ruoska;Bogart Co.;J. Karjalainen & Mustat Lasit;Mustat Lasit;Armi ja Danny;Eero ja Jussi;Topmost;Jormas;Metro-tytöt;Harmony Sisters"):
    yt[n].add("lopettanut")
for n in S("emma & matilda;Armi ja Danny;Eero ja Jussi;Jore & Zpoppa;Seksikäs-Suklaa & Dosdela;Kuningas Pähkinä & Setä Tamu;Solonen & Kosola;Bat & Ryyd;Suistamon Sähkö"):
    yt[n].add("duo")
yt.pop("Suistamon Sähkö") if not yt["Suistamon Sähkö"] else yt["Suistamon Sähkö"].discard("duo")
for n in ("emma & matilda", "Armi ja Danny", "Eero ja Jussi"):
    yt[n].add("etunimi")
for n in ("emma & matilda", "Eero ja Jussi"):
    yt[n].add("sisarukset")
for n, v in {"emma & matilda": 2020, "J. Karjalainen & Mustat Lasit": 1980, "Mustat Lasit": 1980, "Rajaton": 1990, "Club for Five": 2000, "Jore & Zpoppa": 2020,
             "Boycott": 1980, "Bogart Co.": 1980, "Zero Nine": 1970, "SIG": 1970, "Noitalinna huraa!": 1980, "Tavaramarkkinat": 1980, "Kaseva": 1970, "Arppa": 2010,
             "Ursus Factory": 2010, "Mouhous": 2010, "Karkkiautomaatti": 1990, "Kymppilinja": 2000, "Egotrippi": 1990, "Komiat": 2010, "Koirat": 2010, "Luna Kills": 2020}.items():
    yt[n].add(f"per-{v}")
for n in S("Mustat Lasit;J. Karjalainen & Mustat Lasit;Boycott;Zero Nine;Tavaramarkkinat;Kaseva;Arppa;Ursus Factory;Mouhous;Rautakoura;SIG;Kuumaa;Saimaa;Vesterinen Yhtyeineen;"
           "Suurlähettiläät;Karkkiautomaatti;Lemonator;Mamba;Noitalinna huraa!;Bogart Co.;Ruusut;Luna Kills;Lapko;Topmost;Jormas;Royals;Haavat;Maustetytöt"):
    yt[n].add("rock")
for n in ("Maustetytöt", "Ruusut", "Saimaa"):
    yt[n].discard("rock")
for lid in (YS, YK):
    for n in [x[0] for x in UUDET if x[1] == "y"] + ["Koirat", "Seminaarinmäen mieslaulajat"]:
        yt[n].add("suomi")
    for n, t in yt.items():
        t = {x for x in t if x} | {"suomi"} | ({"yksisana"} if " " not in n.strip() else set())
        if av(n) not in FI and av(n) not in UUSI:
            OUDOT.append("yh " + n)
            continue
        per = {x for x in (al(lid).get(av(n)) or {"t": set()})["t"] if x.startswith("per-")}
        lisaa(lid, n, {x for x in t if not (x.startswith("per-") and per)}, UUSI.get(av(n), (0, 0, []))[2],
              ehto=lambda r: "suomi" in r["t"] and av(r["n"]) in M)

for n, s, t in [(x, "mies", []) for x in S("J. Karjalainen;Topi Sorsakoski;Jorma Kääriäinen;Jore Marjaranta;Hannu Leidén;Matti Johannes Koivu;Mikko Joensuu;Teemu Brunila;Jim Pembroke;"
                                           "Iso H;Heikki Hela;Lauri Haav")] + [("Ringa Manner", "nainen", []), ("Kristiina Vaara", "nainen", [])]:
    if n in ("Lauri Haav", "Heikki Hela"):
        continue
    lisaa(YJ, n, ["laulaja", s, "suomi-y", *t], sija=int(min(kohta(YJ, M.get(av(n), 1), lambda r: {"suomi-y", "laulaja"} <= r["t"]) + 20, 3000)))
for n in S("Emppu Vuorinen;Leena Peisa;Troy Donockley;Jukka Koskinen;Kone;Amen;Kita;OX;Hella;Tuomas Holopainen;Mana;Simo Santapukki;Sami Lehtinen;Costello Hautamäki;Mikko Lindström"):
    r = next((r for r in lista(YJ) if r["n"] == n), None)
    if r and "laulaja" in r["t"]:
        U["tagi_pois"][YJ][n] = ["laulaja"]
for n in ("Glenn Hughes", "Joe Lynn Turner"):
    U["tagi_pois"][YJ][n] = ["suomi-y"]
YL = lambda r: {"laulaja", "suomi-y"} <= r["t"] and r["n"] not in U["tagi_pois"][YJ]
rivit = [r for r in lista(YJ) if YL(r)]
KARKI = S("Ville Valo;Toni Wirtanen;Mr. Lordi;Lauri Ylönen;Martti Syrjä;Tarja Turunen;Olli Lindholm;Pate Mustajärvi;Elli;Paula Vesala;Samu Haber;Neumann;Michael Monroe;Alexi Laiho;"
          "Gösta Sundqvist;Ismo Alanko;Mira Luoti;Jouni Hynynen;Remu Aaltonen;Jonne Aaron;Samuli Putro;Marko Hietala;VilleGalle;Elastinen;Lauri Tähkä;Juice Leskinen;"
          "Jare Brand;Aki Tykki;Johannes Brotherus;Floor Jansen;Pyhimys;Kaija Koo;Pauli Hanhiniemi;Timo Kotipelto;Tony Kakko;Joel Hokka;Vesku Jokinen;Ilkka Alanko;Erin;"
          "A. W. Yrjänä;Heikki Salo;Laura Närhi;Vesala;Jenni Vartiainen;Cheek;Anette Olzon;Kalle Ahola;Tero Vaara;Tuomari Nurmio;Pelle Miljoona;Heikki Kuula;Petra;Sani;"
          "Jonna Kosonen;Jyrki 69;Marko Annala;Noora Louhimo;Timo Rautiainen;Antti Hyyrynen;Tommi Läntinen;Jonsu;Terhi Kokkonen;Ville Laihiala;Niko Moilanen;Tuure Kilpeläinen;"
          "Mikko Kuustonen;Jarkko Ahola;Marko Saaresto;Jussi Selo;Kauko Röyhkä;Tomi Joutsen;Maija Vilkkumaa;Mariska;Roope Salminen;Kasmir")


def jarjesta(lid, sopii, avain):
    """Samat suosioluvut uuteen järjestykseen."""
    rs = [r for r in lista(lid) if sopii(r)]
    ps = [r["p"] for r in rs]
    for r, p in zip(sorted(rs, key=lambda r: -avain(r)), ps):
        if abs(p - r["p"]) > 1e-9:
            U["suosio"][lid][r["n"]] = p


def karkeen(lid, sopii, nimet):
    """Nimet luettelon järjestyksessä kärkeen, muut säilyttävät keskinäisen järjestyksensä."""
    sij = {av(n): i for i, n in enumerate(nimet)}
    jarj = {id(r): i for i, r in enumerate(lista(lid))}
    jarjesta(lid, sopii, lambda r: -sij[av(r["n"])] if av(r["n"]) in sij else -1000 - jarj[id(r)])


karkeen(YJ, YL, KARKI)
karkeen("tyylit-artistit-kitaristi", hh, KITARA)
m_ = lambda r: M.get(av(r["n"]), next((M[a] for a in r["a"] if a in M), 0.1))
jarjesta("vainelamaa", lambda r: True, m_)
UMK_LISA = {"kaarija": 1000, "erika vikman": 900, "windows95man": 800, "blind channel": 780, "kuumaa": 700, "portion boys": 650, "linda lampenius and pete parkkonen": 640,
            "krista siegfrids": 600, "bess": 560, "saara aalto": 540, "robin packalen": 520, "darude": 500, "rasmus": 480, "pertti kurikan nimipaivat": 460,
            "softengine": 300, "sandhja": 280, "aksel kankaanranta": 270, "norma john": 260, "teflon brothers": 440, "benjamin": 400}
jarjesta("tapahtumat-umk", lambda r: True, lambda r: UMK_LISA.get(av(r["n"]), m_(r)))
jarjesta("tapahtumat-emma-artistit", lambda r: True, lambda r: m_(r) * (0.3 if "ulko" in r["t"] else 1))
jarjesta("uudet-laulukisa", lambda r: True, lambda r: {"antti tuisku": 900, "hanna pakarinen": 800, "ari koivunen": 700, "anna puu": 600, "anna abreu": 590, "jari sillanpaa": 580,
                                                      "katri ylander": 500, "kristiina brask": 480, "pete parkkonen": 560, "arja koriseva": 470, "erika vikman": 450, "saara aalto": 440,
                                                      "koop arponen": 380, "ilkka jaaskelainen": 370, "diandra": 360, "kristian meurman": 350, "jani wickholm": 340,
                                                      "agnes pihlava": 330, "marita taavitsainen": 320, "antti railio": 310}.get(av(r["n"]), m_(r)))
jarjesta(H, lambda r: hh(r) and "henkilo" in r["t"] and r["n"] != "Will.i.am", lambda r: m_(r) * (0.4 if av(r["n"]) in ("kaarija",) else 1))
jarjesta(H, lambda r: hh(r) and "yhtye" in r["t"], lambda r: m_(r) * (0.3 if av(r["n"]) in ("kaj",) else 1))
jarjesta("tyylit-artistit-lauluntekija", hh, m_)
# Suomart-listojen kärki on käsin tehty: järjestetään vain häntä
for lid in sorted({q["l"] for q in KYS if q["l"].startswith("suomart-")}):
    if lid in ("suomart-huumori", "suomart-metallilaulaja", "suomart-sanoittaja", "suomart-lasten", "suomart-tanssi"):
        continue
    karki = {av(r["n"]) for r in lista(lid)[:14]}
    jarjesta(lid, lambda r: av(r["n"]) not in karki, m_)
karkeen("suomart-huumori", lambda r: True, S("Eläkeläiset;Sleepy Sleepers;Irwin Goodman;Petri Nygård;Kummeli;Leningrad Cowboys;Justimus;Jope Ruonansuu;M. A. Numminen;Jaakko Teppo;Esa Pakarinen;"
                                             "Raptori;Simo Salminen;Vesa-Matti Loiri;KAJ;Lapinlahden Linnut;Turo's Hevi Gee;Kivikasvot;Eemeli;Juha Vainio"))
karkeen("suomart-metallilaulaja", lambda r: True, S("Mr. Lordi;Tarja Turunen;Ville Valo;Alexi Laiho;Marko Hietala;Tony Kakko;Timo Kotipelto;Jouni Hynynen;Timo Rautiainen;Floor Jansen;Jarkko Ahola;"
                                                    "Joel Hokka;Marko Annala;Noora Louhimo;Ville Laihiala;Tomi Joutsen;Vesku Jokinen;Jyrki 69;Anette Olzon;Ari Koivunen"))
karkeen("suomart-lasten", lambda r: True, S("Fröbelin Palikat;Hevisaurus;Mimmit;Ti-Ti Nalle;Ella ja Aleksi;Satu Sopanen;Marjatta Pokela;Joel Hallikainen;M. A. Numminen;Mikko Alatalo;Tapiolan kuoro"))

# ---------------------------------------------------------------- suomart: puuttuvat
kat = json.loads((HAK.parents[1] / "katalogi.json").read_text())
vuodet, tyyli = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
for s in kat:
    for a in [*re.split(r"\s+(?:&|feat\.?|ft\.?|x)\s+|,\s+", s["artist"]), s["artist"]]:
        vuodet[av(a)][s["year"] // 10 * 10] += 1
        tyyli[av(a)][s.get("g")] += 1
POIS_NIMET = {av(x) for x in FRAGMENTIT}
KAYTTO = {av(v): v for v in UUDELLEEN.values()}


def nimena(k):
    if k in KAYTTO:
        return KAYTTO[k]
    if k in UUSI:
        return next(x[0] for x in UUDET if av(x[0]) == k)
    return FI[k]["n"] if k in FI else None


def suomart(lid, nimet):
    for n in nimet:
        k = av(n)
        nimi = nimena(k)
        if not nimi or k in POIS_NIMET or k not in SUOMALAISTAGI:
            OUDOT.append(f"{lid} {n}")
            continue
        if k not in al(lid):
            lisaa(lid, nimi, [SUOMALAISTAGI[k]], UUSI.get(k, (0, 0, []))[2], ehto=lambda r: r in lista(lid)[14:] or len(lista(lid)) < 100)


for v in range(1960, 2030, 10):
    suomart(f"suomart-{v}", [k for k in vuodet if vuodet[k][v] and nimena(k) and k not in POIS_NIMET and k in SUOMALAISTAGI and M.get(k, 0) > 1.5])
suomart("suomart-1960", S("Kristian;Jussi Raittinen;Vieno Kekkonen;Pirkko Mannola;Helena Siltala;Esa Pakarinen;Viktor Klimenko;Hootenanny Trio;Veikko Lavi;Lasse Liemola;Tamara Lund;Henry Theel;"
                          "Georg Malmstén;Tauno Palo;Erkki Junkkarinen;Metro-tytöt;Eila Pienimäki;Pepe Willberg;Barbara Helsingius;Reino Helismaa;Kai Lind;Eero ja Jussi"))
suomart("suomart-1970", S("Armi Aavikko;Armi ja Danny;Bluesounds;Pihasoittajat;Cumulus;Pasi Kaunisto;Riki Sorsa;Anneli Saaristo;Viktor Klimenko;Harri Marstio;Kake Randelin;Simo Salminen;"
                          "Petri Pettersson;Kivikasvot;Eero ja Jussi"))
suomart("suomart-1980", S("Geisha;Beat;Jokke Seppälä;Ressu Redford;Freeman;Sammy Babitzin;Aknestik;Keba;Trans-Siberia;J. Karjalainen & Mustat Lasit;Mustat Lasit"))
suomart("suomart-1990", S("Lemonator;Rainer Friman;Sleepy Sleepers;Kake Randelin;Timo Rautiainen;Aarne Tenkanen;Jamppa Tuominen;Bat & Ryyd;Smurffit;Pikku Orava;Rajaton;Armi Aavikko;Jarkko Ahola"))
U["lisaa"]["suomart-1990"].pop("armi aavikko", None), U["lisaa"]["suomart-1990"].pop("jarkko ahola", None)
suomart("suomart-2000", S("Fintelligens;Jarkko Ahola;Saara Aalto;Jonne Aaron;Rajaton;Club for Five;Seksikäs-Suklaa"))
U["lisaa"]["suomart-2000"].pop("seksikas suklaa", None)
suomart("suomart-2010", S("Joalin;Seksikäs-Suklaa & Dosdela;Suistamon Sähkö;Ellips;Louie Blue"))
suomart("suomart-2020", S("Hugo;Sara Bee;helmi marleena;Jokrates;Jaakko Kulta;Dw;Lage;Ida;Blacflaco;Jore;Louie Blue;Ege Zulu;KERZA;Reino Nordin;Tuure Boelius;Joalin;Vilma Jää;Luna Kills;Axel Kala;"
                          "emma & matilda;Rosa Coste;Karim B;Danitello;Alina Burnet;Mikael Laurent;Hussa;Lilja Lundén;ellimei;El Migu;Haavat;Jore & Zpoppa"))
suomart("suomart-pop", S("Etta;Sara Bee;Hugo;helmi marleena;Lxandra;Smurffit;Armi Aavikko;Armi ja Danny;William;Costi;Bizi;Aki Sirkesalo;Joalin;Ida;Axel Kala;emma & matilda;Rosa Coste;Alina Burnet;ellimei;"
                         "Lilja Lundén;Justimus;Louie Blue;Lage;Samuell;Munamies;Jaakko Kulta;Rajaton;Korelon;Shrty;Kymppilinja;Hank Solo;Ressu Redford"))
suomart("suomart-rockyhtye", S("Mustat Lasit;J. Karjalainen & Mustat Lasit;Vesterinen Yhtyeineen;Suurlähettiläät;Karkkiautomaatti;Lemonator;Mamba;Arppa;Mouhous;Noitalinna huraa!;Bogart Co.;Kuumaa;"
                               "Rautakoura;Haavat;Luna Kills"))
suomart("suomart-tanssi", S("Tulipunaruusut;Janne Tulkki;Amadeus Lundberg;Marko Maunuksela;Teemu Roivainen;Heidi Pakarinen;Eveliina Kurki;Kyösti Mäkimattila;Jamppa Tuominen;Erkki Junkkarinen;"
                            "Solistiyhtye Suomi;Neljänsuora;Kaija Pohjola;Mikko Mäkeläinen;Hurma;Hanna Ekola;Antti Ketonen;Janne Hurme;Susanna Heikki;Anneli Mattila;Jorma Kääriäinen;Vesa Harja;"
                            "Veikko Tuomi;Taiska;Tanssiorkesteri Ässät;Erika Vikman;Eini;Lea Laven"))
suomart("suomart-huumori", S("Pasi ja Anssi;Munamies;Seksikäs-Suklaa;Seksikäs-Suklaa & Dosdela;Eino ja Aapeli;Portion Boys;Windows95man;Aarne Tenkanen;Bat & Ryyd;Martti Servo;Martti Vainaa;"
                             "Jumal Velho;HesaÄijä;Poju;Faija;Solonen & Kosola;Pilvi Hämäläinen;DJ Ibusal;Teflon Brothers;Kikattava Kakkiainen;Loost Koos;Kylähullut;Pasi ja Anssi"))
suomart("suomart-lasten", S("Rölli;Risto Räppääjä;Smurffit;Kikattava Kakkiainen;Pikku Papun Orkesteri;Soiva Siili;Lastenmusiikkiorkesteri Loiskis;Aarne Alligaattori;Mikko Perkoila;Pikku Orava;"
                            "Herra Heinämäen lato-orkesteri;Hanna Ekola;Pekka Simojoki;Pentti Rasinkangas;Kaj Chydenius;Jukka Itkonen"))
for n in ("rolli", "smurffit", "herra heinamaen lato orkesteri", "pikku papun orkesteri", "risto rappaaja", "pikku orava"):
    if n in U["lisaa"]["suomart-lasten"]:
        U["lisaa"]["suomart-lasten"][n]["sijalle"] = {"rolli": 4, "smurffit": 5}.get(n, 9)
suomart("suomart-englanniksi", S("Santa Cruz;French Films;Satellite Stories;Private Line;Kwan;Paleface;Goldielocks;Daniel Lioneye;Kim Herold;Mikko Joensuu;Jaakko Eino Kalevi;Mirel Wagner;Luna Kills;Oz;"
                                 "Stala & SO.;Moonsorrow;Noah Kin;Joalin;Lemonator;JS16;Dallas Superstars;Rajaton;Jonne Aaron;Temple Balls;Beats and Styles;Club for Five"))
suomart("suomart-taiteilijanimi", S("Jokrates;Zpoppa;KERZA;Dw;Windows95man;MKDMSK;keiju;HurHur;Munamies;Rölli;Aarne Tenkanen;HesaÄijä;Mercedes Bentso;Jumal Velho;Phimi;RobbeBoy;S4RA;M//O;Vepu;Tupe.;Joe L;"
                                    "Cavallini;Lakko;Herba;Karim B;Hugo;Sara Bee;Jore;Lage;Martti Vainaa;Olga;Louie Blue;El Migu;Danitello;Ahti;Jaakko Kulta;Faija;Poju;Bee;Fabe;Chebaleba;DJ Ibusal;Blacflaco;"
                                    "Bizi;Vesta;Viivi;Tippa-T"))
suomart("suomart-yksinimi", [n for n in [r["n"] for r in lista("suomalaiset")[:700]] + [*KAYTTO.values(), *[x[0] for x in UUDET]]
                             if n not in UUDELLEEN and " " not in n.strip() and SUOMALAISTAGI.get(av(n)) in ("mies", "nainen") and av(n) not in POIS_NIMET])

# ---------------------------------------------------------------- kotipaikat ja duot
SA = "suomi-artistit"
for t, nimet in {
    "k-tampere": S("Uniklubi;Mikko Alatalo;Kaseva;Juice Leskinen Slam;Alivaltiosihteeri"),
    "k-helsinki": S("Leevi and the Leavings;Bomfunk MC’s;Gasellit;Egotrippi;Sielun Veljet;Tapio Rautavaara;Olavi Virta;Asa;Stella;Notkea Rotta;Stone;Nylon Beat;Smurffit"),
    "k-turku": S("Bogart Co.;Boycott;Michael Monroe"), "k-oulu": S("Joel Hokka;Niko Moilanen;Kauko Röyhkä"),
    "duo": S("emma & matilda;Armi ja Danny;Eero ja Jussi;Kuningas Pähkinä & Setä Tamu;Solonen & Kosola;Seksikäs-Suklaa & Dosdela;Jore & Zpoppa;Bat & Ryyd"),
}.items():
    for n in nimet:
        if n not in ("Alivaltiosihteeri", "Stone", "Nylon Beat", "Smurffit"):
            lisaa(SA, n, [t])

# ---------------------------------------------------------------- listaykköset, UMK, Vain elämää, syntymävuodet
Y1 = "suomi-ykkossinglet"
for n in S("Poju;Hugo;Sara Bee;Roope Salminen;Arttu Lindeman;Karri Koira;emma & matilda"):
    t = SUOMALAISTAGI[av(n)]
    lisaa(Y1, n, ["suomalainen", t] + (["duo"] if n == "emma & matilda" else []), UUSI.get(av(n), (0, 0, []))[2], ehto=lambda r: "suomalainen" in r["t"])
for lid, d in {
    "tapahtumat-umk": {"Linda Lampenius and Pete Parkkonen": ["linda lampenius", "pete parkkonen", "lampenius ja parkkonen", "linda lampenius ja pete parkkonen", "lampenius"],
                       "Laura": ["laura voutilainen"], "Pernilla Karlsson": ["pernilla"], "Mikael Gabriel and Nublu": ["mikael gabriel", "mikael gabriel ja nublu", "nublu"],
                       "Freeman and Uusi Fantasia": ["freeman", "uusi fantasia"]},
    "vainelamaa": {"Petra": ["petra gargano"], "Costello Hautamäki": ["costello"], "Anna Abreu": ["abreu"], "Jouni Hynynen": ["hynynen"], "Virve Rosti": ["vicky rosti", "vicky"],
                   "Jyrki 69": ["jyrki linnankivi"], "Maarit Hurmerinta": ["maarit"], "Hätä-Miikka": ["hätämiikka"]},
}.items():
    nyt = {av(r["n"]): r["n"] for r in lista(lid)}
    for n, a in d.items():
        if av(n) in nyt:
            U["alias"][lid][nyt[av(n)]] = a
        else:
            OUDOT.append(f"{lid} {n}")
# MusicBrainzin syntymäajat (2026-12): alle 30
for n in S("Hugo;Lage;helmi marleena"):
    lisaa("ihmiset-idat", n, ["alle30", "elossa", "laulaja", SUOMALAISTAGI[av(n)], "suomi"], ehto=lambda r: "suomi" in r["t"])

# ---------------------------------------------------------------- biisit
for lid in ("perinne-biisit-fi",):
    vanhat = {a for r in lista(lid) for a in r["a"]}
    uusi_b = json.loads((VALI / "r2_uudet_biisit.json").read_text()) if (VALI / "r2_uudet_biisit.json").exists() else {}
    for esittaja, (t, naisia, rock) in {"Hassisen Kone": (["yhtye"], 0, 1), "Ares": (["mies"], 0, 0), "Virve Rosti": (["nainen"], 1, 0), "Abreu": (["nainen"], 1, 0)}.items():
        for b in uusi_b.get(esittaja, []):
            k = nrm(b)
            kohteet = {"perinne-biisit-fi": ["suomalainen", "suomeksi", *t]}
            if naisia:
                kohteet["perinne-fi-nainen"] = []
            if rock:
                kohteet["perinne-fi-rock"] = []
            if esittaja == "Virve Rosti":
                kohteet["perinne-iskelma"] = []
            if k[0] in "skmtphal":
                kohteet["uudet-kirjain-fi"] = []
            if len(k.split()) == 2:
                kohteet["uudet-kaksisanaa-fi"] = []
            if esittaja == "Ares":
                kohteet |= {"biisit-ares": [], "perinne-fi-rap": []}
            if esittaja == "Abreu":
                kohteet |= {"biisit-abreu": [], "perinne-fi-pop": []}
            for l2, tt in kohteet.items():
                if k not in {a for r in lista(l2) for a in r["a"]}:
                    U["lisaa"][l2][k] = {"n": b, "sijalle": int(len(lista(l2)) * (0.6 if l2.startswith("biisit-") else 0.45)), **({"t": tt} if tt else {})}

# ---------------------------------------------------------------- tarkistus ja kirjoitus
ulos = {"lisaa": {l: list(d.values()) for l, d in U["lisaa"].items() if d}}
for l, rivit in ulos["lisaa"].items():
    nyt = {nrm(r["n"]): r for r in lista(l)}
    # turhat pois: tagit ja aliakset ovat jo rivillä
    ulos["lisaa"][l] = [x for x in rivit if nrm(x["n"]) not in nyt or set(x.get("t", [])) - nyt[nrm(x["n"])]["t"]
                        or {nrm(a) for a in x.get("a", [])} - nyt[nrm(x["n"])]["a"]]
for avn in ("alias", "suosio", "pois", "tagi_pois"):
    ulos[avn] = {l: d for l, d in U[avn].items() if d}
for l, nimet in ulos["pois"].items():
    ulos["pois"][l] = sorted(set(nimet))
    for n in nimet:
        ulos["suosio"].get(l, {}).pop(n, None)
ulos["kysymys_pois"] = ["suomi-ykkosalbumi-suomalainen"]
for avn in ("alias", "suosio", "pois", "tagi_pois"):
    for l, d in ulos[avn].items():
        on = {r["n"] for r in lista(l)}
        for n in d:
            assert n in on, (avn, l, n)
ULOS.write_text(json.dumps(ulos, ensure_ascii=False, indent=0) + "\n")
print("OUDOT:", "; ".join(OUDOT))
print({k: {l: len(d) for l, d in v.items()} if isinstance(v, dict) else v for k, v in ulos.items()})
