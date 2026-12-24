#!/usr/bin/env python3
"""Biisi- ja levykysymysten käsin löydetyt korjaukset -> data/korjaukset/ya2-biisit.json.

LISAA: lista: "Nimi|alias|alias@sija #tagi #tagi"; ALIAS: lista: "Nimi": "alias; alias"."""
import json
from pathlib import Path
T = Path(__file__).resolve().parent
LISAA = {
 "bm-michael-jackson": ["ABC@30", "I Want You Back@35"],
 "bm-bon-jovi": ["Blaze of Glory@22"],
 "biisit-kuumaa": [],
}
ALIAS = {
 "alb-queen": {"Queen": "queen 1; queen i; queen yksi; ensimmäinen albumi"},
 "alb-madonna": {"CONFESSIONS II": "confessions 2; confessions on a dance floor 2; confessions on a dance floor ii"},
 "alb-metallica": {"72 Seasons": "72; seventy two seasons"},
 "bm-michael-jackson": {"Will You Be There": "free willy; free willy biisi; vapauttakaa willy"},
 "bm-lady-gaga": {"Shallow": "a star is born; tähti on syntynyt", "Bloody Mary": "wednesday; wednesday biisi; wednesday tanssi", "Bad Romance": "ra ra; rah rah; ra ra ah ah ah; rah rah ah ah ah"},
 "bm-whitney-houston": {"I Will Always Love You": "bodyguard; bodyguard biisi; henkivartija"},
 "bm-britney-spears": {"I'm A Slave 4 U": "slave 4 u; slave for u", "3": "three"},
 "bm-adele": {"Skyfall": "bond biisi; bond; james bond"},
 "bm-billie-eilish": {"What Was I Made For?": "barbie; barbie biisi", "No Time To Die": "bond; bond biisi; james bond", "bad guy": "duh"},
 "bm-celine-dion": {"My Heart Will Go On": "titanic biisi; titanicin biisi; titanic laulu; titanicin tunnari"},
 "bm-elton-john": {"Can You Feel the Love Tonight": "leijonakuningas; leijonakuninkaan biisi; lion king", "Candle In the Wind": "goodbye englands rose; goodbye england's rose; diana biisi"},
 "bm-backstreet-boys": {"I Want It That Way": "tell me why"},
 "bm-katy-perry": {"Last Friday Night (T.G.I.F.)": "t g i f; tgif"},
 "bm-ac-dc": {"T.N.T.": "oi oi oi"},
 "bm-rammstein": {"Amerika": "amerika is wonderful; were all living in amerika; living in amerika; were all living in america; america"},
 "bm-shakira": {"Shakira: Bzrp Music Sessions, Vol. 53": "bzrp; bizarrap; session 53; bzrp music sessions 53; bzrp music sessions vol 53; pique biisi"},
}
LISAA.update({
 "hitit-biisit": ["Maneater@- #v-1980 #ulko-1980 #ulko", "Boys Don't Cry@- #v-1980 #ulko-1980 #ulko", "What a Feeling@- #v-1980 #ulko-1980 #ulko",
   "Brown Girl in the Ring|browngirl in the ring@700 #v-1970 #ulko-1970 #ulko",
   "Prayer@- #duetto", "Time to Say Goodbye@- #duetto", "Nothing's Gonna Stop Us Now@- #duetto"],
 "uudet-vanha-ulk": ["Silent Night|stille nacht|silent night holy night@75"],
 "uudet-vanha-fi": ["Suomen laulu@60", "Isontalon Antti|isontalon antti ja rannanjärvi|rannanjärvi@50", "Härmän häät|härmässä oli häät kauhiat@70", "Sylvian joululaulu@60",
   "Varpunen jouluaamuna@30", "Kulkuset@45", "Porsaita äidin oomme kaikki|porsaita äidin@50", "Jänis istui maassa@55", "Piippolan vaari|piippolan vaarilla oli talo@40",
   "Maan korvessa kulkevi|maan korvessa|maan korvessa kulkevi lapsosen tie@90", "Oolannin sota@60", "Vapaussoturin valloituslaulu@200", "Varsovan laulu@120", "Valse triste@70"],
 "laulut-isanmaa": ["Vapaussoturin valloituslaulu|vapaussoturin laulu@20"],
 "tilanne-marssi": ["Vapaussoturin valloituslaulu|vapaussoturin laulu@22", "Preussens Gloria|preussin kunnia@40", "Pomp and Circumstance|pomp & circumstance|land of hope and glory@30", "Varsovan laulu|varshavjanka@40"],
 "tilanne-tuutulaulu": ["Summertime@40", "Byssan lull@45", "Videvisan|sov du lilla videung|sov du lilla vide ung|sov du lilla@45"],
 "teema-virsi": ["Ave Maria@25", "Jouluyö, juhlayö|jouluyö@12", "Te Deum@60"],
 "teema-valssi": ["Livet i Finnskogarna@60", "Lumihiutaleiden valssi|waltz of the snowflakes@50", "Prinsessa Ruususen valssi|prinsessa ruusunen|sleeping beauty waltz@40"],
 "teema-juomalaulu": ["Drunken Sailor|what shall we do with the drunken sailor|what shall we do with a drunken sailor@25", "The Wild Rover|wild rover|no nay never@40", "I Drink Alone@50", "Gin and Juice|gin & juice@45",
   "Cheers (Drink to That)|cheers@40", "Kotiviini@30", "Bottoms Up@45", "Pämppää@22"],
 "teema-eurodance-biisi": ["La passion@90"],
 "laulut-elo-musikaali": ["Fame@25", "There's No Business Like Show Business|theres no business like showbusiness@50"],
 "laulut-elo-biisit": ["Wild Thing@120", "Blueberry Hill@150"],
 "perinne-ulk-nainen": ["Dance Monkey@30", "Je veux|zaz je veux@70", "Goldfinger|kultasormi@60", "It's Raining Men@50", "APT.|apt|apateu@35"],
 "perinne-ulk-mies": ["Ice Ice Baby@50", "U Can't Touch This|cant touch this|you cant touch this|hammer time@50"],
 "perinne-biisit-ulk": ["Pass This On@2500 #ruotsi", "Ooa hela natten|oa hela natten@3500 #ruotsi", "7 Seconds|seven seconds@1500 #ruotsi"],
 "perinne-fi-nainen": ["Tom Tom Tom|tom tom@40"],
 "levyt-albumit": [],
 "biisit-kuumaa": [],
})
ALIAS.update({
 "hitit-biisit": {"Kuuma kesä": "pitkä kuuma kesä", "Boombastic": "mr boombastic; mister boombastic", "We Like to Party! (The Vengabus)": "vengabus; the vengabus is coming; the venga bus is coming",
   "Down Under": "land down under; men at work down under", "Kun Kuuntelen Tomppaa": "kuuntelen tomppaa; tomppaa", "APT.": "apateu; apt apt"},
 "teema-eurodance-biisi": {"We Like to Party": "vengabus; the vengabus is coming; the venga bus is coming", "Blue": "blue da ba dee; im blue; da ba dee; daba dee daba daa", "No Limit": "no no limit; no no no no no no there's no limit"},
 "laulut-lasten": {"Oravan pesä": "kas kuusen latvassa; kas kuusen latvassa oksien alla; kuusen latvassa"},
 "tilanne-tuutulaulu": {"Oravan pesä": "kas kuusen latvassa; kas kuusen latvassa oksien alla; kuusen latvassa", "Nukkumatti": "nukkumatin laulu; nukkumatti tulee", "Brahmsin kehtolaulu": "guten abend gut nacht; guten abend gute nacht; brahmsin tuutulaulu; tuutulaulu brahms"},
 "tilanne-marssi": {"Häämarssi": "mendelssohnin häämarssi; mendelssohn; häämarssi mendelssohn", "Colonel Bogey": "river kwai; bridge on the river kwai; kwaijoen silta; kwai"},
 "laulut-isanmaa": {"Suomen laulu": "suomis sång; suomis sang"},
 "teema-valssi": {"Emma": "oi muistatkos emma; oi muistatko emma; muistatkos emma", "Jazz-sarjan valssi nro 2": "shostakovich; shostakovitsin valssi; valssi 2; šostakovitšin valssi; shostakovich valssi"},
 "teema-virsi": {"Kumbaya": "kum ba yah; kumbajaa; kum bah yah"},
 "laulut-kansan": {"Emma": "oi muistatkos emma; oi muistatko emma"},
 "laulut-elo-bond": {"Writing's on the Wall": "spectre; spectren tunnari", "For Your Eyes Only": "vain sinun silmillesi; erittäin salainen", "Skyfall": "adele; adele skyfall; adelen skyfall", "Under the Mango Tree": "underneath the mango tree", "GoldenEye": "tina turner goldeneye; tina turner", "Live and Let Die": "paul mccartney; elä ja anna toisten kuolla"},
 "laulut-elo-musikaali": {"If I Were a Rich Man": "rikas mies jos oisin; rikas mies jos olisin; jos rikas oisin; viulunsoittaja katolla", "Aquarius": "age of aquarius; the age of aquarius; vesimiehen aika", "Superstar": "jesus christ superstar; jeesus kristus superstar", "The Phantom of the Opera": "oopperan kummitus; oopperan kummituksen tunnari"},
 "laulut-elo-disney": {"Do You Want to Build a Snowman?": "tahdotko lumiukon tehdä; haluatko lumiukon tehdä; tehdäänkö lumiukko anna"},
 "klassinen-oopperat": {"La bohème": "boheemielämää; boheemi elämää"},
 "euroviisut-kappaleet": {"Ooh Aah... Just a Little Bit": "just a little bit", "Baila el Chiki Chiki": "chiki chiki; chikichiki; chiki chiki", "Run Away": "epic sax guy; epic sax", "My Słowianie – We Are Slavic": "we are slavic", "I Can't Go On": "cant go on", "Ding-a-dong": "ding ding dong; ding dinge dong; ding dong song", "Rim Tim Tagi Dim": "baby lasagna; rimtim tagidim"},
 "perinne-iskelma": {"Muistan sua Elaine": "elaine; elaine elaine"},
 "uudet-vanha-ulk": {},
})

LISAA.update({
 "kisat-vainelamaa-biisi": ["Ohita intro@150", "Mä en tiedä mitään@200", "Kai surra saan@250", "Oota mua@60", "Kuinka kangas kudotaan@300"],
 "ulkom-saksa-biisi": ["Das Boot|u96@35", "Captain Jack@30", "Toca's Miracle|tocas miracle|i need a miracle@45", "Love Is a Shield@120", "Get-A-Way|get away@110", "Baller@110"],
 "ulkom-italia-biisi": ["The Summer Is Magic@70", "Dreamer@90", "La notte vola@110", "Così celeste@90", "Supereroi@120", "Sempre sempre@80", "La dolce vita@50"],
 "ulkom-australia-biisi": ["A Pub with No Beer|pub with no beer@90", "Howzat@100", "Innerbloom@110", "Black Fingernails, Red Wine@130", "I Am Australian|we are australian@120"],
 "ulkom-ranska-biisi": [],
 "uudet-kieli-ruotsi": ["Tusen bitar@70", "Flicka från Backafall@110", "Trollhammaren@80", "Var bor du lilla råtta@100", "Din tid kommer@120", "Ålänningens sång|ålandsvisan|ålandssången@100"],
 "uudet-kieli-saksa": ["Schatzi schenk mir ein Foto@90", "Blau blüht der Enzian|blau blau blau@90", "Holzmichl|lebt denn dr alte holzmichl|lebt der alte holzmichl noch@100"],
})
ALIAS.update({
 "kisat-vainelamaa-biisi": {"Lindholmin Ollie": "frontside ollie", "Menoo": "get on"},
 "ulkom-italia-biisi": {"Un'estate italiana": "notti magiche", "L'italiano": "sono un italiano; sono italiano"},
 "ulkom-australia-biisi": {"Down Under": "land down under"},
 "ulkom-ranska-biisi": {"La Marseillaise": "marseljeesi; ranskan kansallislaulu"},
 "ulkom-norja-biisi": {"In the Hall of the Mountain King": "peer gynt; vuorenkuninkaan salissa"},
 "uudet-kieli-ruotsi": {"Diggi-loo diggi-ley": "diggiloo; diggilo", "Änglamark": "kalla den änglamarken; änglamarken; den änglamarken", "Bara bada bastu": "bastu; bada bastu"},
})

def main():
    J = {"lisaa": {}, "alias": {}}
    for l, R in LISAA.items():
        for r in R:
            r, *tagit = r.split(" #")
            nimet, sija = r.rsplit("@", 1)
            n, *a = nimet.split("|")
            x = {"n": n, "sijalle": int(sija)} if sija != "-" else {"n": n}
            if a: x["a"] = a
            if tagit: x["t"] = tagit
            J["lisaa"].setdefault(l, []).append(x)
    for l, d in ALIAS.items():
        for n, a in d.items(): J["alias"].setdefault(l, {})[n] = [x.strip() for x in a.split(";")]
    (T.parent / "data/korjaukset/ya2-biisit.json").write_text(json.dumps(J, ensure_ascii=False, indent=1))
    print({k: sum(len(v) for v in d.values()) for k, d in J.items()})
if __name__ == "__main__": main()
