#!/usr/bin/env python3
"""Artistikysymysten korjaukset: puhekieliset nimet, kaksoiskappaleet ja puuttuvat tagit
-> data/korjaukset/yl3-artistipisteet.json. Lukee pelin kopion (valimuisti/peli2)."""
import json, re, sys
from pathlib import Path
T = Path(__file__).resolve().parent
sys.path.insert(0, str(T.parent))
from nimet import nrm
D = T.parent / "valimuisti/peli2"
P = json.loads((D / "kysymykset.json").read_text())
ilman = lambda s: re.sub("^the ", "", nrm(s))

def lista(l):
    out = {}      # nimi -> [pop, tagit, aliakset]
    for f in sorted((D / l).glob("*.json")) or [D / f"{l}.json"]:
        for a, _, n, s, t in json.loads(f.read_text()):
            o = out.setdefault(n, [s, set(t.split()), set()]); o[2].add(a)
    return out

ARTISTI = re.compile(r"^(suomalaiset|ulkomaiset|artnimi-artistit|maat-artistit|suomi-artistit|suomart-|yhtye-|ihmiset-|tyylit-artistit|uudet-(art|lyhenne|piano|laulu)|s8-artisti|r8-(artisti|yhtye)|euroviisut-esittajat|tapahtumat-(emma|grammy)-artistit|vainelamaa$|ulkom-(superbowl|rockhall|kuolleet)|comeback-artistit|suomi-ykkossinglet)")
LISTAT = {q["l"]: None for q in P["kysymykset"] if ARTISTI.match(q["l"])}
for l in LISTAT: LISTAT[l] = lista(l)

# puhekieli ja lyhenteet, joita peli ei tunnista tai tulkitsee tuntemattomaksi
PUHE = {
 "Guns N’ Roses": ["gunsnroses", "gunsit", "guns", "gn'r"], "Leevi and the Leavings": ["leevarit"], "Earth, Wind & Fire": ["earth wind fire"],
 "System of a Down": ["system of down"], "Maroon 5": ["maroon five"], "The Notorious B.I.G.": ["biggie smalls"], "Justin Timberlake": ["timberlake"],
 "Megadeth": ["mega death"], "Status Quo": ["statuskuo"], "Mr. Lordi": ["mister lordi"], "Stam1na": ["stamina"], "U2": ["u 2", "u two"],
 "Turmion Kätilöt": ["kätilöt"], "Sielun Veljet": ["sieluveljet"], "Smokie": ["smoky"], "Roxette": ["roxet"], "Spice Girls": ["spaisgirls", "spaissarit"],
 "Dr. Alban": ["tohtori alban"], "Hurriganes": ["hurrikaanit"], "Kolmas Nainen": ["3 nainen"], "Neljä Ruusua": ["4 ruusua"], "Pikku G": ["pikku gee"],
 "Children of Bodom": ["bodom", "cob"], "Red Hot Chili Peppers": ["peppers"], "Deep Purple": ["purple"], "50 Cent": ["fifty cent"], "Pink": ["p!nk"],
 "Ti-Ti Nalle": ["titi", "titi nalle"], "Tupac Shakur": ["2pac", "tupac"], "Twenty One Pilots": ["21 pilots"], "Beyoncé": ["beyonse"],
 "Problems?": ["tumppi varonen ja problems"], "Jukka Poika": ["jukka poika ja sound explosion band"], "SOJA": ["soldiers of jah army"],
}
J = {"lisaa": {}, "alias": {}, "pois": {}}
for l, R in LISTAT.items():
    omat = {ilman(n) for n in R}; kaikki = {}
    for n, r in R.items():
        for a in r[2]: kaikki.setdefault(re.sub("^the ", "", a), set()).add(n)
    for n, al in PUHE.items():
        if n not in R: continue
        uudet = [a for a in al if ilman(a) not in omat and n not in kaikki.get(ilman(a), ()) and
                 all(R[m][0] < R[n][0] for m in kaikki.get(ilman(a), ()))]
        if uudet: J["alias"].setdefault(l, {})[n] = uudet

# sama ihminen kahtena vastauksena: tuttu nimi antoi eri pisteet kuin toinen asu. (jää, poistuu)
SAMAT = {
 "ulkomaiset": [("Pink", "P!nk"), ("Lena Meyer-Landrut", "Lena"), ("Zayn Malik", "Zayn"), ("Melanie Brown", "Mel B"), ("Netta", "Netta Barzilai"),
                ("Albano Carrisi", "Al Bano"), ("Agnetha Fältskog", "Agnetha")],
 "suomalaiset": [("Neumann", "Pertti Neumann"), ("Jean Sibelius", "Sibelius")],
 "artnimi-artistit": [("50 Cent", "Fifty Cent"), ("Neumann", "Pertti Neumann")],
 "ihmiset-kuolleet": [("Juha Vainio", "Junnu Vainio")], "maat-artistit": [("Juha Vainio", "Junnu Vainio"), ("Neumann", "Pertti Neumann")],
 "yhtye-jasenet": [("Paula Vesala", "Vesala"), ("Zayn Malik", "ZAYN"), ("Lisa Manobal", "Lisa"), ("Melanie Brown", "Mel B"), ("Neumann", "Pertti Neumann")],
 "ihmiset-yhtyelaiset": [("Neumann", "Pertti Neumann")], "suomart-pop": [("Neumann", "Pertti Neumann")], "suomi-artistit": [("Neumann", "Pertti Neumann")],
 "s8-artisti-loppuu-n": [("Neumann", "Pertti Neumann")], "s8-artisti-tupla": [("Neumann", "Pertti Neumann")],
 "suomart-1960": [("Remu Aaltonen", "Remu")], "suomart-2010": [("Remu Aaltonen", "Remu")], "suomart-2020": [("Remu Aaltonen", "Remu"), ("Maarit Hurmerinta", "Maarit")],
 "tapahtumat-emma-artistit": [("Vicky Rosti", "Virve Rosti")], "uudet-art-2000": [("30 Seconds to Mars", "Thirty Seconds to Mars")],
 "s8-artisti-aika": [("30 Seconds to Mars", "Thirty Seconds to Mars")], "tyylit-artistit-iskelma": [("Johnny Liebkind", "Johnny")],
 "tyylit-artistit-hiphop": [("P. Diddy", "Sean Combs")], "uudet-art-1990": [("Puff Daddy", "Sean Combs")],
}
korvaa = {}
def lisaa(l, n, t=(), a=(), sija=None):
    R = LISTAT[l]
    if n not in R and sija is None: print("PUUTTUU", l, n); return
    x = {"n": n}
    if n not in R: x["sijalle"] = sija
    elif sija is not None and set(t) <= R[n][1]: print("ON JO", l, n)
    if t: x["t"] = list(t)
    if a: x["a"] = list(a)
    J["lisaa"].setdefault(l, []).append(x)
for l, parit in SAMAT.items():
    R = LISTAT[l]
    for hyva, huono in parit:
        if hyva not in R or huono not in R: print("ei paria", l, hyva, huono); continue
        J["alias"].setdefault(l, {}).setdefault(hyva, []).extend([huono])
        J["pois"].setdefault(l, []).append(huono)
        korvaa.setdefault(l, {})[huono] = hyva
        uudet = R[huono][1] - R[hyva][1]
        if uudet: lisaa(l, hyva, sorted(uudet))

exec((T / "yl3-artistipisteet-lisat.txt").read_text())
J = {k: v for k, v in J.items() if v}
(T.parent / "data/korjaukset/yl3-artistipisteet.json").write_text(json.dumps(J, ensure_ascii=False, indent=1))
(T.parent / "valimuisti/yl3/korvaa.json").write_text(json.dumps(korvaa, ensure_ascii=False))
print({k: sum(len(x) for x in v.values()) for k, v in J.items()})
