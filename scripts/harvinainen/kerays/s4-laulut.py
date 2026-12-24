#!/usr/bin/env python3
"""Lauluteemat (joulu, lapset, kansanlaulut, tangot, valssit ...): puuttuvat
tutut laulut ja sijat. Kirjoittaa data/korjaukset/s4-laulut.json.

Rivi "Nimi=alias=alias@sija": laulu nostetaan (tai lisätään) nykyisen listan
sijalle. Olemassa oleva nimi löytyy myös aliaksella. Sijat lasketaan listasta
sellaisena kuin se on ilman näitä korjauksia, joten aja tämä ennen rakennusta."""
import json, os, re, unicodedata
J = os.path.join(os.path.dirname(__file__), "../../..")
PELI = os.path.join(J, "palvelin/harvinainen")
ULOS = os.path.join(J, "scripts/harvinainen/data/korjaukset/s4-laulut.json")

LAULUT = {
 "laulut-joulu:suom": "Valkea joulu=Valkoinen joulu;Tip-tap@12;Hoosianna@14;Joulupukki, joulupukki@8;Sika@50;Reippahasti käypi askelet@22;Kilisee, kilisee kulkunen@24;Kello löi jo viisi@38;Juokse porosein@34;Rekiretki@40;Nisse-polkka@38;Joulun tähti@44;Lapsuuden joulu@60;Joulun rauhaa@46;Taas kaikki kauniit muistot@36;Joululaulu@40",
 "laulut-joulu:ulk": "Ave Maria@44",
 "laulut-lasten": "Pienen pieni veturi@9;Leipuri Hiiva@14;Hämähäkki@20;Lapinäidin Kehtolaulu@40;Lumiukko@35;Aja hiljaa isi@38;Viisi pientä ankkaa@30;Kuusi pientä ankkaa@45;Magdaleena@42;Kolme varista@32;Ystävä sä lapsien@36;Karhunpoika sairastaa=Sairas karhunpoika@20;Ötökkä ja loppulaulu=Ötökkä@50;Apina ja gorilla=Apina gorilla@48;Muumien tunnari=Muumilaulu=Muumit=Muumilaakson tarinoita=Muumilaakson tunnari@24;Pikku Kakkosen tunnari=Pikku Kakkonen=Pikku Kakkosen tunnussävel=Pikku Kakkosen tunnuslaulu@26;Tuku tuku lampaitani@46;Hiiri mittaa maailmaa@52",
 "laulut-kansan": "Säkkijärven polkka@4;Tuu tuu tupakkarulla@14;Emma=Emma-valssi=Oi muistatko Emma@13;Vilho ja Bertta@26;Kreivin sylissä istunut=Kreivin sylissä@28;Velisurmaaja@28;Tuku tuku lampaitani@22;Jos mun tuttuni tulisi=Jos mun tuttuni tulis=Jospa tuttuni tulisi@24;Kun minä kotoani läksin@24;Hilu hilu@26;Luullahan, jotta on lysti olla@28;Sinisiä, punasia ruusunkukkia@18",
 "laulut-isanmaa": "Veteraanin iltahuuto@4;Sillanpään marssilaulu@9;Sotilaspoika@13;Olet maamme armahin Suomenmaa@13;Narvan marssi@14;Lippulaulu@15;Savolaisten laulu=Savolaisen laulu@15;Kymmenen virran maa@15;Vaasan marssi@17;Vartiossa@24;Elämää juoksuhaudoissa@18;Njet Molotoff@17;Äänisen aallot@16;Ateenalaisten laulu@20;Sotilaan valssi@40",
 "perinne-tangokuninkaalliset": "Marko Maunuksela@7;Eija Kantola@6;Risto Nevala@10;Henri Stenroth=Henri Stenroos@11;Aki Samuli@12;Jenna Bågeberg@12;Teemu Roivainen@12;Johanna Pakonen@13;Pekka Mikkola@14;Mira Sunnari@16;Petri Hervanto@17;Marko Lämsä@17;Jouni Keronen@18;Sebastian Ahlgren@15;Tomi Markkola@18;Elina Vettenranta@18",
 "teema-valssi": "Tonavan kaunoiset=Tonava kaunoinen=Kaunis Tonava=Kaunis tonavainen;Äänisen aallot@5;Saarenmaan Valssi@6;Kesäillan valssi@8;Akselin ja elinan Häävalssi=Akselin ja Elinan häävalssi@4;Orpopojan valssi@6;Surullinen valssi=Valse triste@6;Minuuttivalssi=Minute Waltz@9;Jazz-sarjan valssi nro 2=Toinen valssi=Second Waltz@16;Elämää juoksuhaudoissa@16;Rantakoivun alla@20;Villiruusu@26;Leskiäidin tyttäret@30;Keinumorsian@32;Asfalttikukka@34;Que Sera, Sera=Whatever Will Be, Will Be=Que Sera Sera@16;Amélien valssi=La Valse d'Amélie=Valse d'Amélie=Amelie@22;Ramona@30;Sotilaan valssi@34;Merimiesvalssi@30;Lapsuuden toverille@34",
 "teema-humppa": "Säkkijärven polkka@1;Ievan polkka@2;Letkis=Letkajenkka@3;Vesivehmaan jenkka@9;Severi Suhosen jenkka=Severi Suhonen@11;Lentävä kalakukko@13;Nisse-polkka@13;Tritsch-Tratsch-polkka@22;Pizzicato-polkka@24;Annen-polkka@26;Beer Barrel Polka=Roll Out the Barrel=Rosamunda@24;Kauhavan polkka@28;Humppamaratooni@20;Lapin jenkka@3;Juhannuspolkka@20",
 "teema-virsi": "Suojelusenkeli@9;Hyvyyden voiman ihmeelliseen suojaan=Hyvyyden voiman@12;Oi, muistatko vielä sen virren@22;Kuljeta ja johda@28;Hoosianna@14;Käyn kohti sinua, oi Herrani=Käyn kohti sinua Herrani=Nearer, My God, to Thee=Käyn kohti sinua@20;Isä meidän@8;Oi Jumalan Karitsa=Jumalan karitsa@22;Jumalan kämmenellä@10;Evankeliumi@20;Maan korvessa kulkevi=Maan korvessa kulkevi lapsosen tie@14",
 "teema-juomalaulu": "Ei tippa tapa@6;Tuoppi oltta@14;Korkki kiinni@26;Kippis kulaus=Kippis@18;One Bourbon, One Scotch, One Beer=One Bourbon One Scotch@24;Beer Barrel Polka=Roll Out the Barrel@26;Kaljaa@14;Ryyppajaiset=Ryyppäjäiset@24;Liikaa Viinaa=Viinaa viinaa@24;In Heaven There Is No Beer@28;Vodka Vodka=Vodka@24;Olen Kännissä@20;Minttu sano kaakao@-;Kaada, kaada@30;Juomalaulu@10",
 "tilanne-tuutulaulu": "Unilaulu@20;Pienen pieni veturi@30;Maan korvessa kulkevi=Maan korvessa kulkevi lapsosen tie@12;Sinisiä, punasia ruusunkukkia=Sinisiä punaisia ruusunkukkia@24;Aa, aa Allin lasta=Aa aa Allin lasta@6;Levon hetki nyt lyö@24;Lapin äidin kehtolaulu@5",
 "tilanne-marssi": "Surumarssi=Hautajaismarssi@10;Njet Molotoff@14;Liisa pien@24;Pikku Irmeli@28;Vartiossa@28;Asepojat@-;Partiomarssi@34;Yankee Doodle@32;Elefanttimarssi@14;Imperial March=Darth Vader=Star Wars=Star Wars -marssi@12;Sotilaan valssi@36;Elämää juoksuhaudoissa@10",
 "teema-eurodance-biisi": "Macarena@5;Dragostea din tei=Numa numa@14;Boten Anna@14;Samba de Janeiro@15;Pump It Up@20;Ecuador@22;Bailando@20;Dr. Jones=Doctor Jones@20;Maria@28;Romeo & Julia@28;Caramelldansen=Caramelldancen@15;Happy Boys & Girls@24",
 "kisat-vainelamaa-biisi": "Suojelusenkeli@30;Aikuinen nainen@10;Timantit on ikuisia@20;Vasten auringon siltaa@25;Puhu äänellä jonka kuulen@35;Sata salamaa@30;Tahdon rakastella sinua@36;Tuhlaajapoika@40;Pettävällä jäällä@45;Kuuleeko yö@42;In the Shadows@26;Fairytale Gone Bad@40;Rakkauslaulu@50;Peto on irti@36;Mun koti ei oo täällä@40",
}
POIS = {
 "laulut-kansan": ["Sininen Uni"],
 "teema-valssi": ["Lapin jenkka", "Säkkijärven polkka", "Kotkan ruusu", "What a Wonderful World", "Juhannuspolkka", "Muistojen jenkka", "Miilunpolttajan polska", "Kangastus", "Sä kuulut päivään jokaiseen", "valssi"],
 "teema-humppa": ["Nuoruustango", "Kesäillan valssi", "Tampereen valssi", "Akselin ja Elinan häävalssi", "Orpopojan valssi", "Tulipunaruusut", "Sä kuulut päivään jokaiseen"],
 "tilanne-marssi": ["Hyvin teeskennelty orgasmi", "Kivekseni ovat laskeutuneet", "Eukalyptustä", "Jeesuskin maksa", "Rujo valssi: Kuppa tai kuolema", "Fraktaalipavekset", "Kuikka kedolla", "Matias-raukka", "Rikoksen rytmi", "Kulta-aika", "Meri", "Pimeä Maa", "Viimeinen kultainen pikari"],
}

def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z0-9]+", " ", "".join(c for c in s if not unicodedata.combining(c))).strip()

def main():
    ulos = {"lisaa": {}, "alias": {}, "suosio": {}, "pois": {}}
    jaetut = json.load(open(f"{PELI}/kysymykset.json"))["jaetut"]
    for avain, teksti in LAULUT.items():
        lista, _, tagi = avain.partition(":")
        if lista in jaetut:
            rivit = [r for f in sorted(os.listdir(f"{PELI}/{lista}")) for r in json.load(open(f"{PELI}/{lista}/{f}"))]
        else:
            rivit = json.load(open(f"{PELI}/{lista}.json"))
        nimet, suosio = {}, {}
        for r in rivit:
            suosio[r[2]] = r[3]
            v = nimet.get(r[0])
            if v is None or suosio[v] < r[3]:
                nimet[r[0]] = r[2]
        jono = sorted(suosio.values(), reverse=True)
        for n, kohta in enumerate(x for x in teksti.split(";") if not x.endswith("@-")):
            nimi, _, sija = kohta.partition("@")
            nimi, *alias = nimi.split("=")
            oikea = nimet.get(norm(nimi))
            arvo = None
            if sija:
                yla, ala = jono[min(int(sija), len(jono)) - 1], jono[min(int(sija) + 1, len(jono)) - 1]
                arvo = round(ala + (yla - ala) * (0.9 - 0.7 * n / 25), 4)
            if oikea is None:
                ulos["lisaa"].setdefault(lista, []).append({"n": nimi, "a": alias, "s": arvo, **({"t": [tagi]} if tagi else {})})
                continue
            if arvo and arvo > suosio[oikea]:
                ulos["suosio"].setdefault(lista, {})[oikea] = arvo
            if sija and lista == "kisat-vainelamaa-biisi":   # s2:n raakaluvut: 1000000, 999900, ...
                ulos["suosio"].setdefault(lista, {})[oikea] = 1000050 - 100 * int(sija) - n
            uudet = [a for a in alias if nimet.get(norm(a)) != oikea]
            varattu = [a for a in uudet if norm(a) in nimet]
            if varattu: print(f"{lista}: {varattu} on jo toinen: {[nimet[norm(a)] for a in varattu]}")
            uudet = [a for a in uudet if norm(a) not in nimet]
            if uudet: ulos["alias"].setdefault(lista, {})[oikea] = uudet
        for p in POIS.get(lista, []):
            osumat = [n for n in suosio if norm(n) == norm(p)]
            if not osumat: print(f"{lista}: ei poistettavaa {p}")
            ulos["pois"].setdefault(lista, []).extend(osumat)
    json.dump(ulos, open(ULOS, "w"), ensure_ascii=False, indent=1)
    print({k: sum(len(x) for x in v.values()) for k, v in ulos.items()})
    print(json.dumps(ulos["lisaa"], ensure_ascii=False)[:2500])
main()
