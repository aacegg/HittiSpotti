#!/usr/bin/env python3
"""yl8: väärät vastaukset ja väärät faktat tunnetuissa vastauksissa -> data/korjaukset/yl8-vaarat.json

    node valimuisti/yl8/dump.mjs  (pelin kopio dump.json:iin) ja sitten tämä.
"""
import json, re, unicodedata
from collections import defaultdict
from pathlib import Path

H = Path(__file__).resolve().parents[1]
D = json.loads((H / "valimuisti/yl8/dump.json").read_text())


def nrm(s):
    s = re.sub("[\u0300-\u036f]", "", unicodedata.normalize("NFD", str(s).lower()))
    s = re.sub("['’‘`´ʼ]", "", s).replace("&", " ja ")
    return " ".join("ja" if x in ("and", "n") else x for x in re.sub("[^a-z0-9]+", " ", s).split())


R = {l: {nrm(r[0]): r for r in reversed(rs)} for l, rs in D.items()}
SIJA = {l: {nrm(r[0]): i for i, r in reversed(list(enumerate(rs)))} for l, rs in D.items()}
ennen = defaultdict(list)       # yl8-vaarat-b.json: ajetaan aakkosissa ennen päätiedostoa
lisaa, alias, suosio, pois, tagi_pois = defaultdict(list), defaultdict(dict), defaultdict(dict), defaultdict(list), defaultdict(dict)
virheet = []


def rivi(l, n):
    r = R.get(l, {}).get(nrm(n))
    if not r:
        virheet.append((l, n))
    return r


def ulos(l, *nimet):
    """Väärä vastaus pois."""
    for n in nimet:
        if (r := rivi(l, n)) and r[0] not in pois[l]:
            pois[l].append(r[0])


def tagi(l, n, *tagit):
    if r := rivi(l, n):
        puuttuu = [t for t in tagit if t not in r[2].split()]
        if puuttuu:
            virheet.append((l, n, "ei tagia", puuttuu))
        tagi_pois[l][r[0]] = sorted({*tagi_pois[l].get(r[0], []), *(t for t in tagit if t not in puuttuu)})


def yhdista(l, pidettava, tupla, tagit=()):
    """Sama vastaus kahdesti: tupla pois, sen asut ja (pyydetyt) tagit pidettävälle."""
    a, b = rivi(l, pidettava), rivi(l, tupla)
    if a and b:
        uudet = sorted({nrm(b[0]), *b[3]} - {nrm(a[0]), *a[3]})
        if tagit:
            lisaa[l].append({"n": a[0], "a": uudet, "t": [t for t in b[2].split() if t in tagit]})
        elif uudet:
            alias[l][a[0]] = sorted({*alias[l].get(a[0], []), *uudet})
        ulos(l, tupla)


def nimea(l, vanha, uusi):
    """Ruma nimi: uusi rivi samoilla tiedoilla, vanha pois (toimii vain, jos normalisoitu nimi muuttuu)."""
    if r := rivi(l, vanha):
        if nrm(uusi) in R[l]:
            return yhdista(l, uusi, vanha)
        assert nrm(uusi) != nrm(vanha), vanha
        lisaa[l].append({"n": uusi, "sijalle": SIJA[l][nrm(vanha)], "a": sorted({nrm(vanha), *r[3]} - {nrm(uusi)}), "t": r[2].split()})
        ulos(l, vanha)


def uudestaan(l, nimi, uusi=None, sijalle=None):
    """Sama normalisoitu nimi eri asussa tai eri sijalle: rivi pois b-tiedostossa, takaisin päätiedostossa."""
    if r := rivi(l, nimi):
        uusi = uusi or r[0]
        assert nrm(uusi) == nrm(nimi), (nimi, uusi)
        ennen[l].append(r[0])
        lisaa[l].append({"n": uusi, "sijalle": SIJA[l][nrm(nimi)] if sijalle is None else sijalle,
                         "a": sorted({*r[3]} - {nrm(uusi)}), "t": r[2].split()})


# ---------------------------------------------------------------- tuplat ja rumat nimet
for l in ("suomalaiset", "suomi-artistit"):
    yhdista(l, "Jean Sibelius", "Sibelius")
yhdista("tyylit-artistit-hiphop", "Kris Kross", "Kriss Kross")
nimea("tyylit-artistit-hiphop", "Chancelor Bennett", "Chance the Rapper")
for l in D:
    if "treasure yhtye" in R[l]:
        nimea(l, "Treasure (yhtye)", "Treasure")
    if "dune tanskalainen yhtye" in R[l] and "dune" not in R[l]:     # saksalainen Dune on eri yhtye
        nimea(l, "Dúné (tanskalainen yhtye)", "Dúné")
    if "vargas ja lagola ruotsalainen artisti" in R[l]:
        nimea(l, "Vargas & Lagola (ruotsalainen artisti)", "Vargas & Lagola")
nimea("tyylit-artistit-poikabandit", "B1A4m", "B1A4")
nimea("yhtye-kaikki", "Nena (saksalainen yhtye)", "Nena")
yhdista("tyylit-artistit-dj", "JS16", "Jaakko Salovaara")
yhdista("tyylit-artistit-dj", "Oku Luukkainen", "DJ Oku Luukkainen")
yhdista("yhtye-jasenet", "Paula Vesala", "Vesala")
yhdista("yhtye-jasenet", "Jeon Jungkook", "Jung Kook")
yhdista("maat-artistit", "Tomas Ledin", "Thomas Ledin")
yhdista("maat-artistit", "Björn Afzelius", "Bjørn Afzelius")
yhdista("maat-artistit", "Mariette", "Mariette Hansson")
yhdista("maat-artistit", "Ivana Spagna", "Spagna")
yhdista("maat-artistit", "Emma Marrone", "Emma")
nimea("maat-artistit", "Joan Manuel Serrat i Teresa", "Joan Manuel Serrat")
yhdista("suomart-1970", "Kristiina Hautala", "Kristina Hautala")
yhdista("suomart-1960", "Remu Aaltonen", "Remu")
yhdista("tapahtumat-emma-artistit", "Robin Packalen", "Robin (Esa Simonen)", ("voittaja", "tulokas", "e-2010", "g-pop", "v-2010", "vg-pop"))
ulos("tapahtumat-emma-artistit", "Virpi Räisänen (& Quatour Danel", "Dalia Stasevska (& BBC Symphony Orchestra", "Elastinen feat.",
     "The Baseballs73.886 kpl (Warner Music", "Leena Hirvonen (ESEK")
yhdista("biisit-eppu-normaali", "Osa Luonnollista Karsintaa", "Osa Luonollista Karsintaa")
yhdista("biisit-him", "The Beginning of the End", "The Begining of the End")
yhdista("biisit-sunrise-avenue", "All Because of You", "All Beacuse of You")
yhdista("biisit-lauri-tahka", "Riittää Meillä Päiviä", "Ritttää Meillä Päiviä")
yhdista("biisit-the-rasmus", "Not Like the Other Girls", "Not Like Other Girls")
ulos("biisit-juice-leskinen", "Maalaispoika/Marilyn/Do You Wanna Dance",
     "Kiiminkijoki/Juankoski here I come/Ajolähtö/Rakkauden ammattilainen/Leuhkat eväät/Pilvee/Hasardi/Ei elämästä selviä hengissä")
ulos("bm-billie-eilish", "Billie Eilish and FINNEAS on SKINNY")
yhdista("teema-eurodance-biisi", "Doctor Jones", "Dr. Jones")
ulos("laulut-isanmaa", "Haeffner", "Klami", "Malmstén", "Trad Preussi")
yhdista("laulut-isanmaa", "Finlandia-hymni", "Finlandia-hymni, Op. 26")
yhdista("laulut-isanmaa", "Elämää juoksuhaudoissa", "Elämä juoksuhaudoissa")

uudestaan("laulut-kansan", "Sakkijarven polkka", "Säkkijärven polkka")
uudestaan("tapahtumat-umk", 'Norlan "El Misionario', "Norlan El Misionario")
for l in ("euroviisut-esittajat", "tapahtumat-umk"):
    for r in D[l]:
        if " and " in r[0] and not re.search("the Waves|Milk and Honey|and (the|The|His|his) ", r[0]):
            uudestaan(l, r[0], r[0].replace(" and ", " & "))
nimea("euroviisut-esittajat", "BandjoAnne-Cathrine Herdorf", "Anne-Cathrine Herdorf & Bandjo")

# ---------------------------------------------------------------- suosio vuotanut kaimalta (Whitney Houston, Paul Simon, The Temptations)
uudestaan("ulkomaiset", "Houston", sijalle=2500)
uudestaan("tyylit-artistit-lauluntekija", "Simón", sijalle=2000)
uudestaan("tyylit-artistit-soul", "The Elgins", sijalle=700)

# ---------------------------------------------------------------- väärä tyyli
ulos("tyylit-artistit-hiphop", "Freud Marx Engels & Jung")
ulos("tyylit-artistit-jazz", "Gigi D’Agostino")
ulos("tyylit-artistit-punk", "Rammstein", "Depeche Mode", "Limp Bizkit", "Negative", "Cocteau Twins", "Nena")
ulos("tyylit-artistit-country", "Justin Bieber", "Backstreet Boys", "U2", "Avicii", "Ed Sheeran")
ulos("tyylit-artistit-reggae", "Twenty One Pilots", "Pidżama Porno")
ulos("tyylit-artistit-eurodance", "Stephen Gately", "Laura Branigan")
ulos("tyylit-artistit-iskelma", "Toivo Kärki")
ulos("tyylit-artistit-kitaristi", "Kaija Saariaho", "Pekka Pohjola", "Spencer Cox (politician)")
ulos("tyylit-artistit-oopperalaulaja", "Il Divo")
ulos("suomart-rockyhtye", "KAJ", "Maustetytöt")
tagi("yhtye-suomi", "Sturm und Drang", "nimi-en")
tagi("yhtye-suomi", "Kypck", "nimi-en")
tagi("yhtye-jasenet", "Anthony Kiedis", "kitara")
tagi("yhtye-jasenet", "Michael Jackson", "kitara")
tagi("suomi-artistit", "Samuli Edelmann & Sani", "duo")

# ---------------------------------------------------------------- väärä maa
tagi("maat-artistit", "DEUS", "Q183")
tagi("maat-artistit", "Go-Jo", "Q142")
tagi("maat-artistit", "Kaija Saariaho", "Q142")
tagi("maat-artistit", "Goran Bregović", "Q142")
tagi("maat-artistit", "Alison Moyet", "Q142")
tagi("maat-artistit", "Alsou", "Q145")

# ---------------------------------------------------------------- väärä vuosikymmen
ulos("suomart-pohjanmaa", "Callisto")
ulos("suomart-1960", "Pepe Ahlqvist")
ulos("suomart-1980", "Irina", "Tapio Rautavaara")
ulos("suomart-1990", "Saara Aalto", "Costi", "VV")
tagi("hitit-biisit", "Nuori ja kaunis", "ulko", "ulko-2010")
tagi("hitit-biisit", "Vampire", "ulko-2010", "v-2010")
tagi("hitit-biisit", "Escapism", "ulko-2000", "v-2000")
tagi("hitit-biisit", "Bed of Roses", "ulko-1980", "v-1980")
tagi("hitit-biisit", "Don't Speak", "ulko-2000", "v-2000")
tagi("hitit-biisit", "Are You Dead Yet?", "suomi-1990", "v-1990")
tagi("hitit-biisit", "Up Where We Belong", "ulko-1960", "ulko-1970", "v-1960", "v-1970")
tagi("hitit-biisit", "While My Guitar Gently Weeps", "ulko-1970", "v-1970")
yhdista("hitit-biisit", "I Got You (I Feel Good)", "I Feel Good")
ulos("uudet-vanha-fi", "Myrskyluodon Maija", "Kuusamo")

# ---------------------------------------------------------------- väärä aihe tai kieli
tagi("laulut-joulu", "Candy Cane Lane", "suom")
ulos("teema-eurodance-biisi", "Ice Ice Baby")
ulos("perinne-tangot", "Metsäkukkia")
ulos("tilanne-marssi", "Akselin ja Elinan häävalssi", *(f"Varisevien tanssi {i}" for i in range(1, 10)))
ulos("ulkom-soulbiisi", "Texas Hold 'Em")
ulos("ulkom-diskobiisi", "My Girl", "Who's Loving You")
ulos("ulkom-tanssibiisi", "Somebody That I Used To Know")
ulos("ulkom-espanjankielinen", "Je n'ai pas changé (No Vengo Ni Voy)", "Vous les femmes (Pobre Diablo)", "Il faut toujours un perdant (Hey)")
# Väliajan kunnianosoitus: Armstrong (k. 1971) ja Ellington (k. 1974) eivät itse esiintyneet.
ulos("ulkom-superbowl", "Louis Armstrong", "Duke Ellington")
tagi("maat-artistit", "Tom Morello", "Q38")          # vain Pratiglionen kunniakansalainen
tagi("suomi-artistit", "Lordi", "k-helsinki")        # Rovaniemeltä
tagi("perinne-biisit-fi", "Bara Bada Bastu", "suomeksi")
tagi("perinne-biisit-fi", "Rakkauslaulu", "englanniksi")
tagi("perinne-biisit-fi", "Angelique", "englanniksi")
tagi("artnimi-artistit", "Teemu Keisteri", "n-numero")
ulos("r8-artisti-dj-mc-lil", "René Angélil")
for n in ("Numb", "Sorry", "Diamonds", "Torn", "Creep", "Feel", "Stronger", "September", "Teenage Dream", "Silkkii", "Linger", "Fields of Gold"):
    tagi("hitit-biisit", n, "duetto")
# Leikki- ja joululaulut eivät ole tuutulauluja.
ulos("tilanne-tuutulaulu", "Enter Sandman", "Oi mutsi mutsi", "Taiteilijaelämää", "Melankolia", "Superman", "Kun Suomi putos puusta", "Valoa ikkunassa",
     "Baby Shark", "Paljon onnea vaan", "Popsi popsi porkkanaa", "Pää, olkapää, peppu, polvet, varpaat", "Jos sul lysti on", "Bussilaulu", "Peppi Pitkätossu",
     "Elefanttimarssi", "Huugi-guugi", "Telefooni Afrikassa", "Lasten liikennelaulu", "Intiaanin sotahuuto", "Autorämärokki", "Lähdetään Korkeasaareen",
     "Hopoti hoi", "Hottentottilaulu", "Satu meni saunaan", "Leijonan metsästys", "Tonttujen jouluyö", "Tässä tulee Rölli", "Känkkäränkkä", "Herra Huu",
     "Opettaja ja lapset kaupungissa", "Raparperin alla", "Polkupyörä", "Harakka huttua keittää", "Helikopteri", "Kenkärokki", "Kapteeni Koukku", "Batman",
     "Puruluurock", "Joulu on taas", "Joulupuu on rakennettu", "Pukki ovella kolkuttaa", "Honky Tonk", "Hänkki-pänkki", "Leipuri Hiiva", "On sika kunnossa",
     "Auto synnyttää", "Jummi jammi", "Mörri-Möykky tanssii", "Petteri Punakuono", "Tonttu Torvinen", "Pöllörock", "Pii-paa autot", "Körö körö kirkkoon")

# Väärän henkilön asut eivät siirry.
for l, xs in lisaa.items():
    for x in xs:
        x["a"] = [a for a in x["a"] if a not in ("robin esa simonen", "simonen", "teresa", "quien es joan manuel serrat")]
# Poistettujen yläpuolella olleiden määrä pois sijasta, koska rivit puuttuvat uudelleenlisäyksen hetkellä.
for l, xs in lisaa.items():
    poistetut = sorted(SIJA[l][nrm(n)] for n in ennen.get(l, []))
    for x in xs:
        if "sijalle" in x:
            x["sijalle"] -= sum(p < x["sijalle"] for p in poistetut)

if __name__ == "__main__":
    for v in virheet:
        print("VIRHE", *v)
    ulos_ = {k: {l: x for l, x in v.items() if x} for k, v in (("lisaa", lisaa), ("alias", alias), ("suosio", suosio), ("pois", pois), ("tagi_pois", tagi_pois))}
    (H / "data/korjaukset/yl8-vaarat.json").write_text(json.dumps(ulos_, ensure_ascii=False, indent=1) + "\n")
    (H / "data/korjaukset/yl8-vaarat-b.json").write_text(json.dumps({"pois": ennen}, ensure_ascii=False, indent=1) + "\n")
    print("b-tiedosto (pois ennen uudelleenlisäystä):", sum(map(len, ennen.values())))
    print({k: sum(len(x) for x in v.values()) for k, v in ulos_.items()})
