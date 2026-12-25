#!/usr/bin/env python3
"""Biisikysymysten pisteiden viilaus -> data/korjaukset/yl4-biisipisteet.json (käsin koottu).

Järjestys on tiedostossa yl4-biisipisteet-jarjestys.txt. UUDET: lista|nimi|sija koko listalla|tagit."""
import json
from pathlib import Path
T = Path(__file__).resolve().parent
UUDET = """
laulut-elo-biisit|Tähdet, Tähdet|48|
laulut-elo-biisit|Who Let the Dogs Out?|53|
laulut-isanmaa|Minun Suomeni|36|
laulut-isanmaa|Sun kätes, Herra, voimakkaan|24|
laulut-joulu|Winter Wonderland|24|suom
laulut-lasten|Linja-autossa on tunnelmaa|37|
laulut-lasten|Sataa, sataa, ropisee|31|
nimet-biisit|Juokse sinä humma|1460|elain
nimet-biisit|Jyrki Boy|1780|miehennimi
nimet-biisit|Kalajoen Hiekat (California Dreamin')|1620|kaupunki
nimet-biisit|Kolme cowboyta|1620|poika
nimet-biisit|Lähiöunelmii|1220|dream
nimet-biisit|Malagaan|1220|kaupunki
nimet-biisit|Rakastettu|1620|rakkaus
nimet-biisit|Reetu on rautaa|2460|miehennimi
nimet-biisit|Rivariunelmii|1780|dream
nimet-biisit|Rokkenroll-elämää|2180|rock
nimet-biisit|Stadin kesä|1940|helsinki
nimet-biisit|Suomirokkia|2100|rock
nimet-biisit|Tahdon rakastella sinua|1460|rakkaus
nimet-biisit|Tähtitaivas|1060|taivas
nimet-biisit|Ukkometso|2540|elain
nimet2-biisit|Appelsiinipuita aavikkoon|2580|kasvi
nimet2-biisit|Bailantai|1620|juhla
nimet2-biisit|Bikini|2260|vaate
nimet2-biisit|Häissä|620|juhla
nimet2-biisit|Hääkellot soi|1380|juhla
nimet2-biisit|Häämarssi|1220|juhla
nimet2-biisit|Juhannussimaa|980|alkoholi
nimet2-biisit|Juuret|2100|kasvi
nimet2-biisit|Kippis Kulaus|1300|alkoholi
nimet2-biisit|Luutarhahäät|2340|juhla
nimet2-biisit|Maalari|2820|ammatti
nimet2-biisit|Mansikkapaikka|2660|kasvi
nimet2-biisit|Matkalla Omiin Hautajaisiin|2180|juhla
nimet2-biisit|Neljä vuodenaikaa|980|vuodenaika
nimet2-biisit|Nutellaa ja jutellaa|1780|ruoka
nimet2-biisit|Oodi Jaloviinalle|1540|alkoholi
nimet2-biisit|Paperilennokki|2020|kulkuneuvo
nimet2-biisit|Pianomies|2580|ammatti
nimet2-biisit|Pikkujoulut kiihtyy|1300|juhla
nimet2-biisit|Polttarit|2260|juhla
nimet2-biisit|Professori|2500|ammatti
nimet2-biisit|Raparperitaivas|1380|kasvi
nimet2-biisit|Sorateiden sankarit|1500|tie
nimet2-biisit|Syysmyrsky|2260|vuodenaika
nimet2-biisit|Tinakenkätyttö|620|vaate
nimet2-biisit|Tuu mun vaimoksen|1700|perhe
nimet2-biisit|Vakosamettihousuinen mies|1220|vaate
nimet2-biisit|Velisurmaaja|2620|perhe
nimet2-biisit|Verkkareis|1300|vaate
nimet2-biisit|Viihdyttäjä|2420|ammatti
r8-biisi-aina|Ikivihree|36|
r8-biisi-kulta|Kissankultaa|16|
r8-biisi-vesi|Kymmenen virran maa|20|
r8-biisi-vesi|Laatokka|40|
r8-biisi-vesi|Veden varaan|32|
r8-biisi-vesi|Volga|8|
s8-biisi-ase|Spagettipyssyt|20|
s8-biisi-auto|Avaimet mun kiesiin|4|
s8-biisi-auto|Lada|45|
s8-biisi-auto|Pieni Hiace|10|
s8-biisi-auto|Vanhan Taunuksen tarina|20|
s8-biisi-ilmansuunta|Pohjantuuli|28|
s8-biisi-kaupunki|Hiljainen kylätie|14|
s8-biisi-kaupunki|Kyläbaari|8|
s8-biisi-kaupunki|Kylähäät|18|
s8-biisi-kun|Siks ku mä halusin|38|
s8-biisi-kun|Sit ku mä oon vapaa|24|
s8-biisi-laulaa|Hääkellot soi|12|
s8-biisi-lento|Paperilennokki|32|
s8-biisi-lintu|Kotkan poikii ilman siipii|8|
s8-biisi-loppu|Maailmanlopun reunalla|34|
s8-biisi-menna|Läksin minä kesäyönä käymään|24|
s8-biisi-metsa|Kalliolle, kukkulalle|10|
s8-biisi-metsa|Karjalan kunnailla|14|
s8-biisi-metsa|Kukkulan kuningas|28|
s8-biisi-ranta|Kalajoen hiekat|8|
s8-biisi-ruusu|Villejä lupiineja|12|
s8-biisi-saa|Tuulisii|22|
s8-biisi-soitin|Hääkellot soi|22|
s8-biisi-taru|Mörri-Möykky|10|
s8-biisi-tule|Tulisitko|32|
s8-biisi-tunne|Ei saa surettaa|22|
s8-biisi-voima|Supervoimii|4|
s8-biisi-voima|Väkevänä kuin metsä|24|
teema-eurodance-biisi|#eurodab|55|
teema-juomalaulu|Ein Prosit|39|
teema-juomalaulu|Juhannussimaa|16|
teema-juomalaulu|Kyläbaari|26|
teema-juomalaulu|Minttu sekä Ville|27|
teema-juomalaulu|Siideripissis|12|
tilanne-marssi|When the Saints Go Marching In|41|
tilanne-tuutulaulu|Tuuti lasta tuonelahan|40|
uudet-kieli-saksa|Heidi|49|
uudet-kieli-saksa|In München steht ein Hofbräuhaus|41|
nimet2-biisit|Hautajaiset|2600|juhla
nimet2-biisit|Uusivuosi|2600|juhla
nimet2-biisit|Pääsiäinen|2800|juhla
nimet2-biisit|Syntymäpäivät|2400|juhla
nimet2-biisit|Talvitie|2800|vuodenaika
nimet2-biisit|Fall|3000|vuodenaika
nimet-biisit|Gonna Make You Sweat (Everybody Dance Now)|900|tanssi
laulut-joulu|Winter Wonderland|24|suom
laulut-lasten|Etana, etana|60|
laulut-lasten|Hokipoki|70|
laulut-kansan|Voi äiti parka ja raukka|60|
laulut-elo-biisit|The Ecstasy of Gold|120|
teema-juomalaulu|In München steht ein Hofbräuhaus|45|
teema-juomalaulu|Swimming Pools (Drank)|60|
teema-juomalaulu|Ikuinen vappu|30|
tilanne-tuutulaulu|Baby Mine|60|
uudet-kieli-saksa|Alles nur geklaut|60|
uudet-kieli-saksa|Hulapalu|65|
uudet-kieli-saksa|Barbaras Rhabarberbar|62|
uudet-kieli-saksa|So ein Tag, so wunderschön wie heute|80|
uudet-kieli-saksa|Tanz der Moleküle|75|
uudet-kieli-ruotsi|Alla vill till himmelen men ingen vill dö|80|
"""
# Uusien vastausten muut asut
ASUT = {
 "Gonna Make You Sweat (Everybody Dance Now)": ["Gonna Make You Sweat", "Everybody Dance Now"],
 "Winter Wonderland": ["Talven ihmemaa"], "Etana, etana": ["Etana etana näytä sarves"], "Hokipoki": ["Hoki poki", "Hokey Pokey"],
 "Voi äiti parka ja raukka": ["Voi äiti parka"], "Alla vill till himmelen men ingen vill dö": ["Alla vill till himmelen", "Alla vill till himlen"],
 "In München steht ein Hofbräuhaus": ["Hofbräuhaus"], "So ein Tag, so wunderschön wie heute": ["So ein Tag"], "#eurodab": ["eurodab"],
 "Sun kätes, Herra, voimakkaan": ["Isänmaan virsi"], "Swimming Pools (Drank)": ["Swimming Pools"], "Minttu sekä Ville": ["Minttu ja Ville"],
 "Mörri-Möykky": ["Mörri (Möykky)"],
 "Avaimet mun kiesiin": ["Avaimet mun kiesii"], "Tähdet, Tähdet": ["Tähdet tähdet"],
}
J = {"lisaa": {}, "alias": {
  "biisit-eppu-normaali": {"Vuonna 85": ["vuonna kasiviis", "vuonna kaheksanviis", "vuonna kahdeksan viisi"]},
  "bm-coldplay": {"feelslikeimfallinginlove": ["feels like im falling in love", "feels like I'm falling in love"]},
  "bm-the-rolling-stones": {"Paint It, Black": ["painted black"]},
  "bm-whitney-houston": {"I Wanna Dance With Somebody": ["I Wanna Dance with Somebody (Who Loves Me)", "I wanna dance with somebody who loves me"]},
  "bm-ac-dc": {"For Those About to Rock (We Salute You)": ["For Those About to Rock"]},
  "laulut-elo-musikaali": {"Money, Money": ["money makes the world go round", "money makes the world go around"], "Time Warp": ["lets do the time warp again", "let's do the time warp again"]},
  "laulut-joulu": {"Joulupukki, joulupukki": ["valkoparta vanha ukki", "joulupukki joulupukki valkoparta vanha ukki"]},
  "ulkom-saksa-biisi": {"Sonne": ["hier kommt die sonne"]},
  "perinne-biisit-ulk": {"Diggi-Loo Diggi-Ley": ["diggiloo", "diggi loo", "diggiloo diggiley"]},
  "nimet2-biisit": {"Terve, Sirkka Lautamies": ["terve sirkka"]},
 }, "suosio": {"hitit-biisit": {"Boten Anna": 2135993.25, "Hei rakas": 2082227.27, "Jippikayjei": 2082226.27, "Blue (Da Ba Dee)": 2063575.93, "No Limit": 2063574.93, "Mr. Vain": 2063573.93, "Odota": 2063572.93, "Wake Me Up!": 2093708.2, "Get Lucky": 2093707.2, "Sukkula Venukseen": 2028800.25, "Missä se Väinö on?": 2028799.25, "Ihmisten edessä": 2051234.62, "Puistossa": 2051233.62, "Dragostea din tei": 2051232.62, "Selvä päivä": 2060483.66, "Silkkii": 2060482.66, "Boom Kah": 2060481.66, "Waka Waka (This Time for Africa)": 2060480.66, "Mä haluun viihdyttää": 1983673.08, "Alla Koivupuun": 1983672.08, "Scatman (Ski-Ba-Bop-Ba-Dop-Bop)": 1983671.08, "Coco Jamboo": 1983670.08, "Me Ollaan Nuoriso": 1981690.9, "Satumaa-tango": 1981689.9, "Blondina": 1977732.46, "Cruel Summer": 1977731.46, "Beautiful Things": 1977730.46, "Elämän ABC": 1938580.41, "Paidaton riehuja": 1938579.41, "Zitti e buoni": 1938578.41}}   # raaka-asteikko: yh3-pisteet.json:n naapurin luku - 1
 , "tagi_pois": {"nimet-biisit": {"Siniset tikkaat": ["elain"], "Kotkan poikii ilman siipii": ["kaupunki"]}}, "pois": {
  "bm-whitney-houston": ["I Wanna Dance with Somebody (Who Loves Me)"],
  "bm-ac-dc": ["For Those About to Rock", "It's a Long Way to the Top (If You Wanna Wanna Rock 'N' Roll)"],
 }, "teksti": {"nimet-juhla": "Nimeä biisi, jonka nimessä on juhla (esim. häät tai party, ei joulu)"}}
for r in UUDET.strip().split("\n"):
    l, n, s, t = r.split("|")
    x = {"n": n, "sijalle": int(s)}
    if n in ASUT: x["a"] = ASUT[n]
    if t: x["t"] = t.split(",")
    J["lisaa"].setdefault(l, []).append(x)
(T.parent / "data/korjaukset/yl4-biisipisteet.json").write_text(json.dumps(J, ensure_ascii=False, indent=1))
print({k: sum(len(v) for v in d.values()) for k, d in J.items() if k != "teksti"})
