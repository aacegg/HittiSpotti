"""yl2: tapahtumat (Emma, Grammy, festivaalit, keikkapaikat, kuolleet). Kirjoittaa data/korjaukset/yl2-tapahtumat.json.
Lähteet: kerays/yl2-lahteet.txt"""
import json
from pathlib import Path
OUT = Path(__file__).resolve().parent.parent / "data/korjaukset/yl2-tapahtumat.json"
E = "tapahtumat-emma-artistit"
lisaa, alias, suosio, pois, tpois = {}, {}, {}, {}, {}
def L(lista, n, tagit="", sija=None, a=()):
    x = {"n": n}
    if sija is not None: x["sijalle"] = sija
    if a: x["a"] = list(a)
    if tagit: x["t"] = tagit.split()
    lisaa.setdefault(lista, []).append(x)

# --- Emma: listalla olevat voittajat, joilta voittaja-tagi puuttui
L(E, "Robin Packalen", "voittaja e-2010 v-2010 g-pop vg-pop tulokas", a=["Robin", "Robin Packalén"])
L(E, "Virve Rosti", "voittaja e-2020 v-2020", a=["Vicky Rosti", "Rosti", "Vicky"])
L(E, "Tiktak", "voittaja v-2000")
L(E, "Asa", "voittaja v-2000 vg-rap", a=["Avain"])
L(E, "Disco Ensemble", "voittaja v-2000")
L(E, "Herra Ylppö & Ihmiset", "voittaja e-2000 v-2000", a=["Herra Ylppö", "Ylppö"])
L(E, "Metallica", "voittaja v-2000")
L(E, "The Baseballs", "voittaja v-2000")
L(E, "Rinneradio", "voittaja e-1990 v-1990 vg-jazz")
L(E, "Agents", "voittaja e-1990 v-2000 g-iskelma vg-iskelma", a=["Agents & Jorma Kääriäinen", "Jorma Kääriäinen & Agents", "Esa Pulliainen & Agents"])
L(E, "The Five Corners Quintet", "voittaja v-2000 vg-jazz")
L(E, "Iro Haarla", "voittaja v-2010 vg-jazz")
L(E, "Freija", "voittaja v-2010 vg-etno")
L(E, "Jukka Perko", "voittaja v-2000 vg-jazz")
L(E, "Radion sinfoniaorkesteri", "voittaja v-2010 vg-klassinen", a=["RSO", "Radion sinfoniaorkesteri RSO"])
L(E, "Nils Schweckendiek", "voittaja v-2020 vg-klassinen")
L(E, "Litku Klemetti", "nainen e-2010 v-2010", a=["Litku Klementti", "Sanna Klemetti"])
L(E, "Anna Abreu", "e-2020", a=["Abreu"])
L(E, "emma & matilda", "", a=["emma matilda", "emma and matilda"])
for n in ("Jaakko Kulta;Juhani Merimaa;Antti Einiö;Risto Ryti;Pekka Säilä;Hannu Marttila;Lauri Rechardt;Jake Nyman;"
          "Jukka Liedes;Seppo Matintalo;Pekka Sipilä;Jukka Haarma").split(";"): L(E, n, "ihminen mies")
for n in "Kadi Vija;Miley Cyrus;BILLIE EILISH;Kaarina Suonio".split(";"): L(E, n, "ihminen nainen")
for n in ("Dalindèo;Megasakki;3TM;Tuuletar;Celenka;Superposition;Siba Folk Big Band;Kamus Quartet;Verneri Pohjola Quartet;"
          "Alexi Tuomarila Trio;Juhani Aaltonen Trio;Bergå Folk Project;Robin Hund & Hans glada orkester;Juuri & juuri;"
          "Sanna Kurki-Suonio Trio;Markus Holkko Quartet;André Sumelius Lift").split(";"): L(E, n, "yhtye")
# --- Emma: kokonaan puuttuneet voittajat
for n, t, s, a in (
    ("Hurriganes", "yhtye e-1990 v-1990", 45, []),
    ("Jorma Kääriäinen", "ihminen mies e-2000 v-2000 g-iskelma vg-iskelma", 190, ["Jorma Kääriäinen & Riku Niemi Orchestra"]),
    ("Trio Töykeät", "yhtye e-1990 v-1990 g-jazz vg-jazz", 330, ["Töykeät"]),
    ("Krakatau", "yhtye e-1990 v-1990 g-jazz vg-jazz", 600, []),
    ("Big Bad Family", "yhtye e-1990 v-1990 g-jazz vg-jazz", 650, []),
    ("Perko-Pyysalo Poppoo", "yhtye e-1990 v-1990 g-jazz vg-jazz", 600, []),
    ("Ammuu!", "yhtye e-2010 v-2010 g-lasten vg-lasten", 500, ["Lastenmusiikkiorkesteri Ammuu!", "Ammuu"]),
    ("Hilja Grönfors", "ihminen nainen e-2000 v-2000 g-etno vg-etno", 500, []),
    ("Erik Lindström", "ihminen mies e-2000 v-2000", 450, []),
    ("Gugi Kokljuschkin", "ihminen mies e-2000 v-2000", 350, ["Vasilij Gugi Kokljuschkin", "Gugi"]),
    ("Pekka Gronow", "ihminen mies e-2000 v-2000", 600, []),
    ("Kari Närvä", "ihminen mies e-2020 v-2020", 700, []),
    ("Wille Mannila", "ihminen mies e-2020 v-2020", 650, []),
    ("Kim Mannila", "ihminen mies e-2020 v-2020", 650, []),
    ("Los Rollos", "e-2020 v-2020", 700, []),
    ("Markus Ketola", "ihminen mies e-1990 v-1990 g-jazz vg-jazz", 700, []),
    ("Leena Hirvonen", "ihminen nainen e-2000 v-2000", 800, []),
): L(E, n, "voittaja ehdokas " + t, s, a)
# väärä henkilö, kaksoisrivit ja arkiston jäsennysroska
pois[E] = ["Robin (Esa Simonen)", "Vicky Rosti", "Paula Vesala", "ABREU", "emma", "matilda", "Agents & Jorma Kääriäinen",
           "Hot Corner  The Five Corners Quintet", "Litku Klementti", "Robin Hund & Hands Glada Orkester", "JVGSäv. &",
           "Don Johnson Big Bandsäv. ja", "164 119 kappaletta", "The Baseballs73.886 kpl (Warner Music", "ohj. Miska Berg", "kitara",
           "Eskelinen", "Eri esittäjiä", "Hurriganes Live in Stockholm 1977", "Leena Hirvonen (ESEK"]
suosio[E] = {"Anna Abreu": 36737, "emma & matilda": 24380}
# --- Emma-biisit (Vuoden biisi / sävellys / musiikkivideo)
B = "tapahtumat-emma-biisit"
for n, t, s, a in (
    ("Missä muruseni on", "e-2010 v-2010", 6, ["Missä muruseni on nyt", "Jenni Vartiainen Missä muruseni on"]),
    ("Kuka keksi rakkauden", "e-1990 v-1990", 15, ["Kaija Koo Kuka keksi rakkauden"]),
    ("Tuhat yötä", "e-1990 v-1990", 17, ["Samuli Edelmann Tuhat yötä"]),
    ("Ihana ilta", "e-1990 v-1990", 25, []),
    ("Mies, jolle ei koskaan tapahdu mitään", "e-1990 v-1990", 26, ["Mies jolle ei tapahdu mitään"]),
    ("Mennyt mies", "e-2010 v-2010", 28, ["Mennyt mies J. Karjalainen"]),
    ("Taivas varjele", "e-1990 v-1990", 50, []),
    ("Surupuku", "e-2000 v-2000", 45, []),
): L(B, n, "ehdokas voittaja " + t, s, a)
# --- Grammy 2026
G = "tapahtumat-grammy-artistit"
L(G, "The Cure", "yhtye voittaja e-2020", 140, ["Cure"])
L(G, "Turnstile", "yhtye voittaja e-2020", 900)
L(G, "Zach Top", "ihminen mies voittaja e-2020", 1300)
# --- Kuolleet
K, I = "ihmiset-kuolleet", "ihmiset-idat"
L(K, "Eila Pienimäki", "k-2020 kuollut laulaja nainen suomi", 420)
for n, s, sp in (("Evelyn Thomas", 900, "nainen"), ("Mary Weiss", 2500, "nainen"), ("Carl Carlton", 2000, "mies"),
                 ("Rich Homie Quan", 1500, "mies"), ("Wayne Osmond", 1200, "mies"), ("Frankie Beverly", 2500, "mies")):
    L(K, n, "k-2020 kuollut laulaja ulk " + sp, s)
pois[K] = ["Robert Forster"]
suosio[K] = {"Dolly Parton": 66.0, "Bonnie Tyler": 53.0}
tpois[I] = {"Eila Pienimäki": ["elossa", "yli70", "yli80"], "Jouko Saari": ["elossa", "yli70", "yli80"]}
# --- Festivaalit
F = "tapahtumat-festarit-suomi"
for n, s, a in (("Downtown Calling", 60, []), ("Vauhti kiihtyy", 45, ["Vauhti kiihtyy -festivaali", "Vauhti kiihtyy festarit"]),
                ("Tapiola-festivaali", 65, ["Tapiola festivaali", "Tapiola Festival", "Tapiolan festivaali"]),
                ("Ankea Festival", 110, ["Ankea", "Ankea festivaali"]), ("Tanssi tai kuole", 120, ["Tanssi tai kuole -festivaali"]),
                ("Linnajazz", 130, ["Linna Jazz"]), ("Tampere Chamber Music", 180, ["Tampereen kamarimusiikki", "Tampereen kamarimusiikkifestivaali"])):
    L(F, n, "", s, a)
# --- Keikkapaikat
P = "kisat-keikkapaikka-suomi"
L(P, "Musiikkitalo Fuuga", "", 45, ["Fuuga", "Turun musiikkitalo", "Turun musiikkitalo Fuuga", "Turun uusi musiikkitalo"])
L(P, "Vaakahuoneen paviljonki", "", 130, ["Vaakahuone", "Vaakahuone Turku"])
alias[P] = {"Kivikylän Areena": ["Rauman jäähalli"], "Kaapelitehdas": ["Cable Factory"], "Messukeskus": ["Messukeskus Helsinki"],
            "Allas Sea Pool": ["Allas Pool"], "Kuusisaari": ["Kuusisaari Oulu"], "kisapuisto": ["Lappeenrannan jäähalli", "Lappeenrannan kisapuisto"],
            "Särkänniemi": ["Särkänniemen areena", "Särkänniemi areena"], "Harjun stadion": ["Harju"],
            "Kuopion keskuskenttä": ["Savon Sanomat Areena", "Väre Areena"], "Kalevankankaan jäähalli": ["Mikkelin jäähalli", "Ikioma Areena"]}
# --- Vain elämää: suomennetut Lordi-versiot, pelaaja muistaa alkuperäisen nimen
V = "kisat-vainelamaa-biisi"
alias[V] = {"Soft Pop Hallelujah": ["Hard Rock Hallelujah"], "Monstermies": ["Would You Love a Monsterman?", "Monsterman", "Would You Love a Monster Man"]}
alias["vainelamaa"] = {"Nylon Beat": ["Jonna Geagea", "Jonna Kosonen", "Jonna ja Erin", "Erin ja Jonna"], "Stig": ["Stig Dogg"]}
# --- Levy-yhtiöt (Emma-arkiston merkinnöistä)
Y = "tapahtumat-levyyhtiot"
alias[Y] = {"XL Recordings": ["XL"]}
for n, a in (("Babyface", ["Babyface. Music & Publishing"]), ("Cyber Recordings", []), ("BloodBros", ["Blood Bros"]), ("Lusti Music & Arts", ["Lusti"])):
    L(Y, n, "", 1200, a)
OUT.write_text(json.dumps({"lisaa": lisaa, "alias": {k: v for k, v in alias.items() if v}, "suosio": suosio, "pois": pois, "tagi_pois": tpois}, ensure_ascii=False, indent=1))
print({k: len(v) for k, v in lisaa.items()})
