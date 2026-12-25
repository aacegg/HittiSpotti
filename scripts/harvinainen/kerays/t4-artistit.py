#!/usr/bin/env python3
"""Artistikysymysten tutut nimet ylös: t4-vastaukset.txt -> data/korjaukset/t4-artistit.json.

Tekstitiedoston rivi: "kysymyksen-id: nimi; nimi" tutuimmasta alkaen. Nimet,
joita ei ole listalla, ohitetaan, ellei niitä lisätä alla (UUDET). Kysymyksen
omat suosioluvut jaetaan uudelleen annettuun järjestykseen, joten jaettujen
listojen (artnimi-artistit ym.) muiden kysymysten asteikko säilyy."""
import json, re, sys
from pathlib import Path
T = Path(__file__).resolve().parent
# Myös muille järjestystiedostoille: t4-artistit.py w1-jarjestys v2-jarjestys.txt v3-jarjestys.txt
OMA, *TEKSTIT = sys.argv[1:] or ["t4-artistit", "t4-vastaukset.txt"]
src = (T / "t3-ihmiset.py").read_text().replace('OMA = "t3-ihmiset"', f'OMA = "{OMA}"')
t3 = {"__name__": "t3", "__file__": str(T / "t3-ihmiset.py")}
exec(compile(src, "t3", "exec"), t3)
raaka, nrm = t3["raaka"], t3["nrm"]

# Lisättävät oikeat vastaukset: ("Nimi|alias", sija kysymyksessä)
UUDET = {
 "suomart-lappi": ["Lasse Hoikka & Souvarit|Lasse Hoikka@6", "Wimme Saari|Wimme@14", "Amoc@16", "Ulla Pirttijärvi@20", "Angelit@16", "Solju@18", "Ailu Valle@14"],
 "suomart-pop": ["Blind Channel@25", "Ida Paul & Kalle Lindroth@45"],
 "suomart-huumori": ["Solistiyhtye Suomi@30", "Jarkko Tamminen@22"],
 "suomart-lasten": ["Allu Tuppurainen@10", "Ipanapa@9", "Pelle Hermanni@14"],
 "suomart-tanssi": ["Taikakuu@32"],
 "suomart-1960": ["Kristian@25"],
 "suomart-1980": ["Gringos Locos@50"],
 "suomart-2020": ["View@18", "Jesse Markin@45", "F3M@40"],
 "suomart-englanniksi": ["Robin Packalen@16", "Rubik@50", "Tuomo|Tuomo Prättälä@48"],
 "suomart-taiteilijanimi": ["Juice Leskinen|Juice@12", "Isac Elliot@20", "Laineen Kasperi@60"],
 "suomart-yksinimi": ["Abreu@22", "Neumann@20", "Maarit@30", "Remu@24", "Juice@14", "Johnny@28", "Kristian@45", "Tuomo@50", "Tarja@20"],
 "suomart-sanoittaja": ["Eino Leino@10", "Mikko Kuustonen@16", "Tapio Rautavaara@20", "Jonna Tervomaa@28", "Anni Sinnemäki@22", "Aleksis Kivi@25", "Arttu Wiskari@25", "Dave Lindholm@24", "Sinikka Svärd@32", "Käärijä@26", "Jenni Vartiainen@28"],
 "suomart-metallilaulaja": ["Samy Elbanna@36", "Netta Laurenne@42"],
 "suomi-duo": ["Ruudolf & Karri Koira|Ruudolf ja Karri Koira@14", "Pasa ja Atte@22", "Samuli Edelmann & Sani|Sani & Samuli Edelmann@20", "Jaakko & Jay@34"],
 "suomi-koti-helsinki": ["Leningrad Cowboys@10", "Paperi T@32"],
 "suomi-koti-tampere": ["Aku Syrjä@14", "Virtanen@20", "Tundramatiks@24"],
 "r8-artisti-nen": ["Ilkka Lipsanen@30"],
 "r8-artisti-aeoe": ["Jätkäjätkät@40", "Kapteeni Käkkä@50"],
 "r8-yhtye-kaksi-sanaa": ["Trio Niskalaukaus@40"],
 "r8-yhtye-kolme-sanaa": ["Boyz II Men@22", "Crosby, Stills & Nash@45", "The Human League@45"],
 "r8-artisti-ja": ["Lauri Tähkä & Elonkerjuu@6", "Lasse Hoikka & Souvarit@12", "Bruce Springsteen & the E Street Band@30", "Crosby, Stills & Nash@32", "Ruudolf & Karri Koira@24", "Seksikäs-Suklaa & Dosdela@34", "Iron & Wine@50"],
 "r8-artisti-boy-girl": ["The Oak Ridge Boys@36", "Boys Town Gang@34", "The Cheetah Girls@28"],
 "r8-artisti-dj-mc-lil": ["DJ Mustard@28", "Lil Bow Wow@24", "MC Fioti@36", "MC Sar & The Real McCoy|MC Sar@38", "DJ Casper@34", "DJ Yoda@44", "Lil Dicky@20"],
 "artnimi-elain": ["The Pussycat Dolls@9", "Yölintu@20", "Grizzly Bear@40", "Teddybears@32", "T. Rex@20", "Blue Öyster Cult@30", "Ti-Ti Nalle@22", "Raptori@20"],
 "artnimi-vari": ["Black Pumas@50", "Karmiini@45", "Black Stone Cherry@50", "Blackstreet@50", "Black Lace@52", "Black Midi@60"],
 "artnimi-numero": ["Neljänsuora@24", "Steen1@34", "Windows95man@22", "112@50", "Haircut 100@55", "Ben Folds Five@55", "Take 6@60", "1910 Fruitgum Company@60"],
 "artnimi-ruoka": ["Wild Cherry@30", "Strawberry Switchblade@45", "Lemonator@35", "The Sugarhill Gang@25", "Sugar Ray@32", "The Raspberries|Raspberries@38", "The Lemon Twigs@45", "Sugarland@42", "Black Stone Cherry@40", "Moloko@38"],
 "naisrappari": ["City Girls@22", "Princess Nokia@30", "Angel Haze@36", "OG Ulla-Maija@30"],
 "suomalainen-rappari": ["View@16", "Joosu J@45", "Aivovuoto@48", "Mouhous@50", "Kevin Tandu@55", "Vesta@30"],
 "dj": ["Dimitri Vegas & Like Mike|Dimitri Vegas@30", "The Chainsmokers@25", "Disclosure@40", "Daft Punk@14", "Major Lazer@32"],
 "eurodance": ["Scatman John@8", "Bomfunk MC's@20", "Robert Miles@28", "Nana@34", "Intermission@48", "Blümchen@42", "XL5@30", "Lou Bega@30", "DJ Company@45", "Centory@48"],
 "suomalainen-iskelmalaulaja": ["Kaija Kärkinen@38"],
 "rockandroll": ["Rauli Badding Somerjoki|Rauli Badding|Badding@16", "Lonnie Donegan@30", "Eero Raittinen@30"],
 "poikabandi": ["The Osmonds|Osmonds@18", "KUUMAA@16", "Tomorrow X Together|TXT@22", "Gimmel@-"],
 "tyttobandi": ["F3M@28", "Karmiini@24", "Bond@40", "Mimmit@34", "The Three Degrees@30", "Labelle@34", "Precious@50"],
 "suomalainen-kitaristi": ["Janne Joutsenniemi@40", "Rauli Badding Somerjoki@30", "Jussi Raittinen@32", "Matti Johannes Koivu@45", "Reima Saarinen@50"],
 "rumpali": ["Edu Kettunen@-", "Heikki Virtanen@-"],
 "oopperalaulaja": ["Il Divo@20", "Pentti Hietanen@22", "Jyrki Anttila@28", "Usko Viitanen@40", "Pekka Nuotio@45", "Essi Luttinen@40"],
 "suomalainen-laulaja-lauluntekija": ["Johanna Kurkela@-", "Jenni Vartiainen@16", "Kaija Koo@22", "Tuomari Nurminen@34", "Mirella@36", "Pekka Streng@38", "Paperi T@38", "Jukka Nousiainen@42", "Freeman@44", "Tapio Rautavaara@30", "Mira Luoti@30", "Turisti@40", "Sakari Kuosmanen@-", "Pepe Willberg@34"],
 "uudet-etunimi-juha-jukka": ["Jukka-Pekka Saraste@12", "Juha Leskinen@-"],
 "uudet-laulukisa": ["Marion Rung@18", "Gimmel@16", "Anna Inginmaa@26"],
}

def main():
    kys = {k["id"]: k for k in json.loads((T.parents[2] / "palvelin/harvinainen/kysymykset.json").read_text())["kysymykset"]}
    J, listat, aliakset = {"lisaa": {}, "suosio": {}}, {}, {}
    for rivi in "\n".join((T / x).read_text() for x in TEKSTIT).split("\n"):
        m = re.match(r"^(\S+): (.*)$", rivi)
        if not m: continue
        q, k = m[1], kys.get(m[1])
        if not k: continue        # kysymys on poistettu pelistä
        l, e = k["l"], k["e"]
        tagit = [x[0] for x in e.get("t", [])]
        R = listat.setdefault(l, raaka(l))
        a = e.get("a", "")
        alkaa = lambda n: not a or nrm(n).startswith(a) or re.sub(r"^the ", "", nrm(n)).startswith(a)
        sopii = lambda r: alkaa(r[0]) and e.get("s", "") in nrm(r[0]) and all(any(t in r[2] for t in ryhma) for ryhma in e.get("t", []))
        # lempinimet ("Vesala", "2Pac") pelin aliasten kautta listan nimeen
        if l not in aliakset:
            D = T.parent / "valimuisti/peli2"
            aliakset[l] = {}
            for f in (sorted((D / l).glob("*.json")) or [D / f"{l}.json"]):
                for r in sorted(json.loads(f.read_text()), key=lambda r: r[3]): aliakset[l][r[0]] = nrm(r[2])
        oikea = lambda n: n if n in R and sopii(R[n]) else aliakset[l].get(re.sub(r"^the ", "", n), n)
        nimet = [n for n in dict.fromkeys(oikea(nrm(x)) for x in m[2].split(";")) if n in R and sopii(R[n])]
        for u in (UUDET.get(q, []) if OMA == "t4-artistit" else []):
            teksti, sija = u.rsplit("@", 1)
            if sija == "-": continue
            n, *alias = teksti.split("|")
            avain = nrm(n)
            if avain in R and sopii(R[avain]):
                if avain not in nimet: nimet.insert(min(int(sija), len(nimet)), avain)
                continue
            uusi = {"n": R[avain][0] if avain in R else n}
            if tagit: uusi["t"] = tagit
            if alias: uusi["a"] = alias
            if avain in R: R[avain][2] |= set(tagit)
            else:
                pienin = min(r[1] for r in R.values()) or 1
                R[avain] = [n, pienin, set(tagit)]
                uusi["s"] = pienin
            J["lisaa"].setdefault(l, []).append(uusi)
            nimet = [x for x in nimet if x != avain]
            nimet.insert(min(int(sija), len(nimet)), avain)
        vanhat = sorted((n for n in R if sopii(R[n])), key=lambda n: -R[n][1])
        luvut = [R[n][1] for n in vanhat]
        jarj = nimet + [n for n in vanhat if n not in set(nimet)]
        # nimetyt aidosti laskevaan järjestykseen (tasatilanteessa ylöspäin), muut entisillä luvuilla
        uudet = luvut[:]
        for i in range(len(nimet) - 1, -1, -1):
            uudet[i] = max(luvut[i], (uudet[i + 1] if i + 1 < len(uudet) else 0) * 1.0005)
        for n, s in zip(jarj, uudet):
            if abs(s - R[n][1]) > 1e-9 * max(1, s):
                R[n][1] = s; J["suosio"].setdefault(l, {})[R[n][0]] = float(f"{s:.9g}")
    p = T.parent / f"data/korjaukset/{OMA}.json"
    p.write_text(json.dumps(J, ensure_ascii=False, indent=1))
    print({a: sum(len(x) for x in b.values()) for a, b in J.items()}, "listoja", len(J["suosio"]))
main()
