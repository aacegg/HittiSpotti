#!/usr/bin/env python3
"""Sanakysymysten laajennus: v3-sanat1.txt -> data/korjaukset/v3-sanat1.json.

Txt: @lista, sitten rivejä "alku-loppu: uusi=toinen asu, kolmas; uusi2; *nahka|farkku+hame|liivi".
Rivin vastaukset jaetaan tasaisesti sijoille alku..loppu (loppu puuttuu = listan viimeinen).
*a|b+c|d = kaikki yhdyssanat ac, ad, bc, bd. Jo kelpaavat jäävät pois, mutta niiden
uudet asut lisätään aliaksiksi. Ajo: python3 v3-sanat1.py
"""
import glob
import json
import re
import sys
from itertools import product
from pathlib import Path

TANNE = Path(__file__).resolve()
sys.path.insert(0, str(TANNE.parent.parent))
from nimet import nrm  # noqa: E402

PELI = TANNE.parent.parent / "valimuisti" / "peli2"
ULOS = TANNE.parent.parent / "data" / "korjaukset" / "v3-sanat1.json"


def samanlainen(x, vanhat):
    return any(len(v) > 3 and x[:max(4, min(len(v), len(x), 9) - 2)] == v[:max(4, min(len(v), len(x), 9) - 2)] for v in vanhat)


# Täysiä synonyymejä: menevät nykyisen vastauksen aliaksiksi, vaikka nimi on vain sen alias.
SYNONYYMIT = set("""boxerit|body|kylpytakki|tekoripset|cargohousut|pupunkorvat|dreadlocks|hiuslisäkkeet|naurunremakka|lastenvaunut
pulu|oma huone|lumihanki|matto|ritilä|desimitta|lävikkö|salaattiottimet|kolikko|eurot|samppanjalasi|juomalasi|tic tac -rasia|kauha
vessa|jumppasali|alikulku|autotunneli|puuskahdus|röyhtäily|niistäminen|pusu|hmm|höpötys|ammuminen|yläfemma|pissa|oksennus|rykäisy
kävely|jupina|claves|sormisymbaalit|virveli|lusikat|poks|surraus|tik tak|vonkuna|viuhahdus|kalahdus|kilkatus|murahdus|narahdus|pärinä
johtaja|kapellimestarin koroke|papin puku|kuoropuku|kolehti|musiikinopettaja|projektori|johto|tussitaulu|kynät|drinkki|humalainen
tupakkakoppi|sisäänpääsymaksu|dj-koppi|kossu|portsari|kaiuttimet|tanssinopettaja|jive|verkkarit|klarinetin lehti|kitarahihna|kitarapussi
paristo|viulun kielet|viltti|sadetakki|vaimo|panhuilut|hanskat|hyttysiä|letut|kalja|puulattia|nolla pistettä|12 pistettä|iso-britannia
mikko silvennoinen|alexander rybak|euroviisulogo|sponsori|tekstitys|valosarja|vahtimestari|nauhat|valurautakehys|läpät|buu|jes
suomi suomi|kuukävely|takaperinvoltti|las ketchup|locking|flare|step touch|liukuminen|eteenpäin|taaksepäin|avaus|nuppi|jog wheel
filter|sävellajin vaihto|mikkivalitsin|äänet kovemmalle|volume down|jatkuva toisto|input|+48v|disc change|dolby nr|neulan nosto|layer
mega bass|kellonlyönti|vesihana|huutaminen|naurua|kynä|hauhau|hyrinä|hirnahdus|määkiminen|huhuilu|kujerrus|siritys|pörinä|vikiseminen
röh|miu|röhinä|urina|ärähdys|pärskähdys|tsirp|kaakattaminen|töräytys|rääkäisy|ssss|ulvominen|vinkuna|viserrys|piipitys|peliohjain|gps
kannettava|roikka|muistitikku|energiajuoma|neulat|hiusvaha|saranat|laakerit|hana|styrox|lämpöpatteri|rappuset|polvi|jarru|suksi
artistin nimi|pvm|paikka|kiertue|k18|ilmainen|nuotit|rap-artisti|tv-juontaja|puhelinmyyjä|vastaanottovirkailija|armeija|putkiasentaja
kissanpentu|koiranpentu|sika|pupu|sammakot|mehiläiset|muurahaiset|kyy|ravut|tursaat|ruis|kumisaappaat|minihame|stringit|smokki
sulkaboa|summeri|vatsan murina|aave|väärin""".replace("\n", "|").split("|"))
# Ryhmät, joiden jäsenet ovat eri asioita: jokaisesta oma vastaus.
ERIKSEEN = set("""pikkukala|karhut|boa|levy-yhtiön logo|urheiluselostaja|olutmainos|taidemuseo|katedraali|höyrysauna
flow|kaustinen|haalaribileet|prätkä|ampiainen|astioiden kilinä|lätäkkö|kansallislaulu|lasin rikkoutuminen|ääniohjaus|pelin äänet
pyrotekniikka|sisarukset|karkki|kulkuset|kahvikuppi|meikit|lihakset|savu|vip|viulukotelo|orkesteri|bändi|lapsi|kivimuuri|juliste
opiskelija|diskovalot|valot|kolikot|naamari|marionetti|ranneke|hirviömaski|kylpylä|pyykkinaru|vanha talo|kumihanskat|tietokoneen tuuletin
ruotsin puhe|jalkapallo|kahina|hana kouluaani|siivooja|viivoitin|vasara|tuuli|saha|ovi|space buns|tiara|lävistys|soittimet|mankka
apple watch|robotti-imuri|playstation|ravintola|pubi|bileet|lavatanssit|puhelinpalvelija|astmaatikko|esiintymisasu|papit""".replace("\n", "|").split("|"))


lohkot = {}
for rivi in TANNE.with_suffix(".txt").read_text().splitlines():
    if rivi.startswith("@"):
        rivit = lohkot.setdefault(rivi[1:].strip(), [])
    elif rivi.strip() and not rivi.startswith("#"):
        m = re.match(r"(\d+)(?:-(\d+))?:(.*)", rivi)
        if not m:
            sys.exit(f"Outo rivi: {rivi[:80]}")
        osat = []
        for o in m[3].split(";"):
            o = o.strip()
            if o.startswith("*"):
                osat += [("".join(p), []) for p in product(*[x.strip().split("|") for x in o[1:].split("+")])]
            elif o:
                n, _, a = o.partition("=")
                osat.append((n.strip(), [x.strip() for x in a.split(",") if x.strip()]))
        rivit.append((int(m[1]), int(m[2]) if m[2] else None, osat))

ulos = {"lisaa": {}, "alias": {}}
yht = 0
for lista, rivit in lohkot.items():
    data = [r for f in glob.glob(f"{PELI}/{lista}.json") + glob.glob(f"{PELI}/{lista}/*.json") for r in json.load(open(f))]
    if not data:
        sys.exit(f"LISTA PUUTTUU {lista}")
    alias = {r[0]: r[2] for r in data}
    n = len({r[1] for r in data})
    uudet, asut, oma, irto = [], {}, dict(alias), []
    vanhat = {}
    for a, k in alias.items():
        vanhat.setdefault(k, []).append(a)
    for alku, loppu, osat in rivit:
        loppu = min(loppu or n - 1, n - 1)
        alku = min(alku, loppu)
        for i, (nimi, a) in enumerate(osat):
            k = nrm(nimi)
            if k in oma:
                kohde = oma[k]
            else:
                kohde = nimi
                oma[k] = nimi
                uudet.append({"n": nimi, "sijalle": alku + round((loppu - alku) * i / max(1, len(osat) - 1)), "a": []})
            # Nimi on jo jonkin laajemman vastauksen alias: vain samankaltaiset asut sen
            # aliaksiksi, muista tulee oma vastaus (kala=särki ei saa olla pelkkä kala).
            if k in alias and nrm(kohde) != k:
                jaa = [x for x in a if nrm(x) not in oma and nimi.lower() not in SYNONYYMIT and not samanlainen(nrm(x), vanhat[kohde])]
                a = [x for x in a if x not in jaa]
                if jaa:
                    irto.append(f"{nimi}>{kohde}: {'=' if len(jaa) > 1 else ''}{', '.join(jaa)}")
                    for x in jaa:
                        if nrm(x) in oma:
                            continue
                        eka = x if nimi.lower() in ERIKSEEN else jaa[0]
                        oma[nrm(x)] = eka
                        if x == eka:
                            uudet.append({"n": x, "sijalle": alku + round((loppu - alku) * i / max(1, len(osat) - 1)), "a": []})
                        else:
                            asut.setdefault(eka, []).append(x)
            for x in a:
                if nrm(x) and nrm(x) not in oma:
                    oma[nrm(x)] = kohde
                    asut.setdefault(kohde, []).append(x)
    for u in uudet:
        u["a"] = asut.pop(u["n"], [])
        if not u["a"]:
            del u["a"]
    ulos["lisaa"][lista] = uudet
    if asut:
        ulos["alias"][lista] = asut
    yht += len(uudet)
    if "irto" in sys.argv:
        print("  " + " | ".join(irto))
    print(f"{lista}: n={n} uusia {len(uudet)}, aliaksia {sum(len(u.get('a', [])) for u in uudet) + sum(map(len, asut.values()))}")
ULOS.write_text(json.dumps(ulos, ensure_ascii=False, indent=1) + "\n")
print("YHTEENSÄ", yht)
