"""Comeback-artistien täydennys ja "ei ole enää toiminnassa" -tagit (25.12.2026).
Kirjoittaa data/korjaukset/yl1-toiminnassa.json. Lähteet: Soundin, MTV Uutisten, Ylen ja Kalevan uutiset,
fi.wikipedian tiivistelmät (haku), Wikidata P576/P2032; ulkomaiset yleisesti tunnettuja paluita.
Lukee valimuisti/yl1/*.json (dump.mjs tekee ne pelin kopiosta). Aja: python3 kerays/yl1-toiminnassa.py"""
import json, re
from pathlib import Path
H = Path(__file__).resolve().parent.parent
L = {l: json.load(open(H / f"valimuisti/yl1/{l}.json")) for l in ("yhtye-suomi", "yhtye-kaikki", "suomalaiset", "ulkomaiset", "comeback-artistit")}
ALI = json.load(open(H / "valimuisti/yl1/aliakset.json"))
nrm = lambda s: re.sub(r"[^a-z0-9åäö]", "", s.lower().replace("’", "'").replace("é", "e").replace("ü", "u").replace("&", "ja"))
ytm = lambda s: re.sub(r"^the", "", nrm(s))
jaa = lambda s: [x.strip() for x in s.replace("\n", " ").split(";") if x.strip()]

# Comeback: "samalle sijalle kuin": nimet
FI = {
 "Nylon Beat": "Popeda",                       # jäähyväiskiertue 2023, jatkoi Olli Hermanin kanssa
 "Tiktak": "Isac Elliot; Yö",                  # Yle: tauon jälkeen, Mansion Music; Yö palasi 2021 Suvi Teräsniskan kanssa
 "Bomfunk MC's": "Pikku G; Chisu; Leningrad Cowboys",  # 2017 / 2015, 2019 / 2025
 "Kolmas Nainen": "Kaija Koo; Anssi Kela; Irwin Goodman; Mikael Gabriel; JVG",
 "Hector": "Indica; Mamba; Jukka Poika; Egotrippi; The Rasmus; Uniklubi; Vesala",
 "Teräsbetoni": "Ville Valo; Boycott; Waldo's People; Freeman; Eini; Neon 2; Elonkerjuu",
 "Pelle Miljoona Oy": "Don Johnson Big Band; YUP; Lapinlahden Linnut; Kemopetrol; Laura Närhi; Eläkeläiset; Jari Sillanpää; Vicky Rosti",
 "Kapasiteettiyksikkö": "Children of Bodom; Ne Luumäet; Aknestik; Juliet Jonesin Sydän; Santa Cruz; Regina; Melrose; Terveet Kädet; Lama; Nikke Ankara; SIG; Peer Günt; Kymppilinja",
 "Kingston Wall": "Ruusut; Ricky-Tick Big Band; Husky Rescue; Poisonblack; Mascara; Teddy & The Tigers; Ghost Brigade",
 "Kirsi Ranto": "Before the Dawn; Tabula Rasa; Beherit; Ajattara; Prestige; Altaria",
}
ULK = {
 "Take That": "The Rolling Stones; Bee Gees; AC/DC",
 "The Police": "The Corrs; Rick Astley",
 "Fleetwood Mac": "Alice Cooper; Ace of Base; Scorpions; Vanilla Ninja; Harry Styles; Status Quo; Black Eyed Peas",
 "Phil Collins": "Dire Straits; Whitesnake; Selena Gomez; George Michael; Prince; Nelly Furtado; Evanescence; Paramore",
 "Pantera": "Eric Clapton; The Cardigans; Gorillaz; Toto; Journey; Missy Elliott; TLC; Kim Wilde; Leonard Cohen",
 "Fall Out Boy": "Thin Lizzy; Robyn; Jethro Tull; Weezer; Gloria Estefan; Bob Dylan; Marie Fredriksson; Leila K; Scissor Sisters",
 "Soundgarden": "The Pogues; Portishead; New Order; The B-52's; Frankie Goes to Hollywood; Yes; Bros; Natalie Imbruglia; Audioslave; N.W.A; EXO",
 "Five": "Salt-N-Pepa; B*Witched; 911; Girls' Generation; Super Junior; Shinee; Got7; A1; The Strokes; Ugly Kid Joe; Turbonegro; Backyard Babies; Vikingarna",
 "McFly": "John Fogerty; Neil Diamond; Patti Smith; The Shadows; The Boomtown Rats; Ricchi e Poveri; Danity Kane; B2K; Living Colour; Echo & the Bunnymen; Jerry Lee Lewis; Little Richard; Marianne Faithfull; Rodriguez; Public Image Ltd.; Carcass; Running Wild; 98 Degrees; M2M; The Undertones; The Moody Blues; The Cult",
}
POIS = ["Nicki Minaj"]        # yksi twiitti lopettamisesta, ei oikea tauko
OMAT = {"Vicky Rosti": ["Virve Rosti"], "Vesala": ["Paula Vesala"], "Leningrad Cowboys": ["LC Cowboys"], "Yö": ["Yö-yhtye"], "Freeman": ["Leo Friman"],
        "Jukka Poika": ["Jukkapoika"], "The Rolling Stones": ["Rollarit", "Stones"], "Dire Straits": ["Dire Straights"], "Rodriguez": ["Sixto Rodriguez", "Sugar Man"],
        "Ricky-Tick Big Band": ["Ricky-Tick Big Band & Julkinen Sana"], "Harry Styles": [], "The B-52's": ["B52s"], "Got7": ["Got 7"], "Children of Bodom": ["COB", "Bodom"],
        "Mikael Gabriel": ["Mikael Gabriel"], "Regina": ["Regina-yhtye"], "Lama": ["Lama-yhtye"], "Ne Luumäet": ["Luumäet"]}

# Tagi "lopettanut"
POIS_FI = "Elonkerjuu; Sleepy Sleepers; Prestige; Endstand; Tabula Rasa; Problems?"   # uusi levy 2026 / Vauhtiajot 2027 / keikat 2026-2027
POIS_ULK = "Pussy Riot; Tsjuder; The Crown; Gong; The Fuzztones; Ruki vverh!; The Smile; The Ark"   # The Ark: 24 keikan kiertue kesällä 2026
LIS_FI = """Melrose; Damn Seagulls; Entwine; To/Die/For; Lyijykomppania; Mascara; Elokuu; Stone; Softengine; Ismo Alanko Säätiö;
J. Karjalainen Electric Sauna; Juice Leskinen Grand Slam; Northern Kings; Sturm und Drang; Profane Omen; Amoral; Kymppilinja"""
LIS_ULK = """Bob Marley & The Wailers; Tom Petty and the Heartbreakers; Ike & Tina Turner; Kris Kross; Electric Light Orchestra; Boney M.; Ace of Base;
Midnight Oil; Soft Cell; Girls Aloud; Crosby, Stills & Nash; Crosby, Stills, Nash & Young; Buddy Holly & the Crickets; Huey Lewis & The News;
Dr. Hook & The Medicine Show; Macklemore & Ryan Lewis; CNCO; Morphine; Ben Folds Five; Fun; Bros; Stone Sour; Cinderella; The Cramps; Lipps Inc; Mud; Bloodhound Gang;
The Zombies; The Osmonds; Topi Sorsakoski & Agents; Hepburn; M People; Entombed; At the Gates; No Use for a Name; The Sugarcubes; Clannad; The Archies; Wild Cherry;
Noir Désir; Rainbow; The Chieftains; City Girls; Labelle; Bolt Thrower; The Easybeats; The Seekers; Plastic Ono Band; Black Midi; Anathema; Japan; Fugazi; Gasolin’;
Crystal Castles; Blue System; Pussycat; Burzum;
Boyzone; Refused; Mew; Kodaline; The Stooges; The Runaways; Adam & the Ants; The Blues Brothers; Yellow Magic Orchestra; Fountains of Wayne; Soda Stereo; Trio;
Dead or Alive; Steppenwolf; The Judds; Split Enz; Divinyls; Kriss Kross; Hear'Say; Imperiet; Broder Daniel; BZN; Can; Neu!; Kaliber; Them; The Faces;
Crazy Town; Ich + Ich; Rosenstolz; Monrose; Budgie; Sam & Dave; Bread; The Triffids; The Go-Betweens; Planxty; Die Flippers; Extremoduro; Urban Symphony; Ruffus"""


def etsi(l, n):
    e = [r[0] for r in L[l] if r[0] == n] or [r[0] for r in L[l] if nrm(r[0]) == nrm(n)] or [r[0] for r in L[l] if ytm(r[0]) == ytm(n)]
    if not e: print("ei listalla:", l, n)
    return e[0] if e else None


cb = L["comeback-artistit"]
sija = {r[0]: i + 1 for i, r in enumerate(cb)}
onjo = {nrm(r[0]) for r in cb} | {ytm(r[0]) for r in cb}
varattu = {nrm(a) for a in ALI["comeback-artistit"]} | onjo
lisaa = []
for tagi, d in (("fi", FI), ("ulk", ULK)):
    for ankkuri, nimet in d.items():
        for i, n in enumerate(jaa(nimet)):
            if ytm(n) in onjo: print("jo listalla:", n); continue
            onjo.add(ytm(n)); varattu.add(nrm(n))
            a = []
            for x in OMAT.get(n, []) + [x for l in ("suomalaiset" if tagi == "fi" else "ulkomaiset", "yhtye-kaikki", "yhtye-suomi") if l in L
                                        for nimi in {r[0] for r in L[l] if ytm(r[0]) == ytm(n)} for x in ALI["nimet"].get(l + "|" + nimi, [])]:
                if nrm(x) not in varattu: varattu.add(nrm(x)); a.append(x)
            lisaa.append({"n": n, "sijalle": sija[ankkuri] + 1 + i * (1 if tagi == "fi" else 2), "t": [tagi], **({"a": a} if a else {})})
ulos = {"lisaa": {"comeback-artistit": lisaa}, "pois": {"comeback-artistit": POIS}, "tagi_pois": {}}
for l, li, po in (("yhtye-suomi", jaa(LIS_FI), jaa(POIS_FI)), ("yhtye-kaikki", jaa(LIS_FI) + jaa(LIS_ULK), jaa(POIS_FI) + jaa(POIS_ULK))):
    tagit = {r[0]: (r[2] or "").split() if isinstance(r[2], str) else r[2] for r in L[l]}
    ulos["lisaa"][l] = [{"n": x, "t": ["lopettanut"]} for n in li if (x := etsi(l, n)) and "lopettanut" not in tagit[x]]
    ulos["tagi_pois"][l] = {x: ["lopettanut"] for n in po if (x := etsi(l, n)) and "lopettanut" in tagit[x]}
assert all(p in sija for p in POIS)
(H / "data/korjaukset/yl1-toiminnassa.json").write_text(json.dumps(ulos, ensure_ascii=False, indent=1) + "\n")
print({k: {l: len(v) for l, v in d.items()} for k, d in ulos.items()})
