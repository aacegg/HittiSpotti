#!/usr/bin/env python3
"""Tuttujen biisien oikeat vuosikymmenet: muut tagit pois listalta hitit-biisit.

Kokoelmat ja coverit antavat tutulle biisille vääriä vuosikymmeniä (Moottoritie on
kuuma 2020-luvulla). Lisäksi yh1:n automaattiset tagit jätetään pois biiseiltä, jotka
olivat jo tuttuja: niiden vuosikymmenet on käyty käsin (y6). Kirjoittaa
data/korjaukset/yj-vuosikymmenet.json ja siistii yh1-puuttuvat.json:n.
Älä aja uudelleen sen jälkeen, kun peli on koottu: silloin poistettavat tagit eivät enää näy."""
import json, glob, re, sys
from pathlib import Path
J = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(J))
from nimet import nrm
OIKEAT = {}
for r in """Joutsenlaulu:80; Beibi:10; Paratiisi:70 10; Sininen ja valkoinen:70; Matkalaulu:00; Aikuinen nainen:80; Moottoritie on kuuma:80;
Rakastuin mä looseriin:90; Anna mulle piiskaa:90; Lautturi:00; Rappiolla:80; Tinakenkätyttö:90; 1972:00; Levoton Tuhkimo:80 10; Freestyler:90 00;
Mikan faijan BMW:00; Suomen muotoisen pilven alla:10; Satumaa:50 60; Tahroja paperilla:80 90; Teit meistä kauniin:90; Join Me in Death:90 00; Autiotalo:80;
Kuuma kesä:80; Vauhti kiihtyy:80 20; Ihmisen poika:80 90; Nahkatakkinen tyttö:80 90; Vasten auringon siltaa:70; Syksyn sävel:70; Olen suomalainen:80;
Mombasa:70; Lintu ja lapsi:70; Leijat:60; Doris:80; Telepatiaa:80 90; Kung Fu taistelee:70; Lapin kesä:70; Murheellisten laulujen maa:80; Rentun ruusu:80;
Blue (Da Ba Dee):90 00; Bad:80; What Is Love:90; Fields of Gold:90; Tattoo:20; Euphoria:10; Mamma Mia:70; Sweet Dreams (Are Made of This):80; Heart of Glass:70;
Joyride:90; What's Love Got to Do with It:80; You're Still the One:90; Strong Enough:90; Believe:90; Dream On:70; Castle on the Hill:10; Linda Linda:80;
Katson sineen taivaan:70; Poika nimeltä Päivi:80; Viidestoista yö:80; Kitara, taivas ja tähdet:80; Pohjois-Karjala:80; Surun pyyhit silmistäni:80;
Satulinna:90; Anna mulle tähtitaivas:90; Kersantti Karoliina:90; Romeo ja Julia:90 00; Hard Rock Hallelujah:00; In the Shadows:00; Rakkaus on lumivalkoinen:00;
Rusketusraidat:00; Nummela:00; Fairytale Gone Bad:00; Ingalsin Laura:00; Puhelinlangat laulaa:60; Letkis:60; Isoisän olkihattu:60 80; Hetki lyö:60;
Aurinko laskee länteen:60 70; Maailma on kaunis:80; Teuvo, maanteiden kuningas:80; Sandstorm:90 00; Nemo:00; Huhhahhei:00; Cha Cha Cha:20; Ich komme:20""".replace("\n", " ").split(";"):
    n, v = r.rsplit(":", 1)
    OIKEAT[nrm(n.strip())] = {("20" if int(x) < 30 else "19") + x for x in v.split()}
def rivit(kansio):
    m = {}
    for f in glob.glob(str(J / kansio / "hitit-biisit/[0-9]*.json")):
        for r in json.load(open(f)): m[nrm(r[2])] = r
    return m
nyt = rivit("../../palvelin/harvinainen"); vanha = rivit("valimuisti/peli2")
pois = {}
for k, sallitut in OIKEAT.items():
    r = nyt.get(k)
    if not r: print("ei listalla", k); continue
    t = [x for x in r[4].split() if (m := re.match(r"(?:v|suomi|ulko)-(\d{4})$", x)) and m[1] not in sallitut]
    if k == nrm("Blue (Da Ba Dee)"): t += [x for x in r[4].split() if x.startswith("suomi")]
    if t: pois[r[2]] = sorted(set(t))
(J / "data/korjaukset/yj-vuosikymmenet.json").write_text(json.dumps({"tagi_pois": {"hitit-biisit": pois}}, ensure_ascii=False, indent=1))
tutut = {nrm(r[2]) for r in sorted(vanha.values(), key=lambda r: -r[3])[:3000]}
kasin = nrm((J / "kerays/yh1-puuttuvat-kasin.txt").read_text())
p = J / "data/korjaukset/yh1-puuttuvat.json"; d = json.loads(p.read_text()); L = d["lisaa"]["hitit-biisit"]; n = len(L)
d["lisaa"]["hitit-biisit"] = [x for x in L if nrm(x["n"]) not in tutut or nrm(x["n"]) in kasin]
p.write_text(json.dumps(d, ensure_ascii=False))
print("tageja pois", sum(map(len, pois.values())), "biisiltä", len(pois), "| yh1-tuttuja ohitettu", n - len(d["lisaa"]["hitit-biisit"]))
