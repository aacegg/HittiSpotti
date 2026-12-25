"""Kohta 3: eilen kärkeen (40) nousseet biisit, joita tavallinen suomalainen ei tunnista -> alemmas.
Kirjoittaa kerays/yh4-siivous-jarjestys.txt: kysymyksen nykyinen järjestys ilman tuntemattomia (ne putoavat listattujen alle)."""
import json, pickle, re, sys
from pathlib import Path
J = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(J))
from nimet import nrm
ALAS = """nimet-naisennimi: Jezebel; Bella's Lullaby
nimet-miehennimi: Ronald; Che Guevara; Johnny Too Bad
nimet-kaupunki: Nummela
paikat-biisi-kaupunki: Nummela; Vesivehmaa
nimet-elain: Habanera (L'amour est un oiseau rebelle); The Number of the Beast
nimet-viikonpaiva: What Am I Gonna Do On Sundays?
nimet-aurinko: Sunsetz
nimet-kuu: El toro y la luna; Soarele şi Luna; MOONSTRUCK; Luz de la Luna; Raggio di luna; Polka Dots and Moonbeams; Moonchild; Måne Och Sol; The Abba Dabba Honeymoon; Vakava kuu
nimet-tahti: My Superstar
nimet-taivas: Skyline; Vom Himmel hoch, da komm ich her
nimet-sade: The Blackened Rainbow; Raindance; Rainmaker
nimet-meri: Há um mar que nos separa; Nagu merelaine; Meri Kuri; Zoomeri; Som stormen river öppet hav; Högt över havet
nimet-tuli: Genom eld och vatten; Roihuvuori Orig.
nimet-tytto: Flickorna på TV2
nimet-poika: Ringo's Theme (This Boy); Lightskinboy; WHITEBOY; CITYBOY
nimet-maailma: The Best of Both Worlds
nimet-koti: Før vi går hjem; Kotiinpaluu, Jotenkin; Homemade Dynamite
nimet-dream: Kalaparven unelma
nimet-vaate: your favorite dress; Boot Scootin' Boogie
nimet-ammatti: Scientist; Doctor; The Pursuit of Vikings
nimet-kasvi: Hon har blommor i sitt hår
nimet-vuodenaika: Vintersaga; Winter Ahead; Dálveleaikkat (Wintergames)
nimet-kuukausi: January 1st; October Passed Me By; Día de Enero
nimet-raha: Rich Little Bitch; In for a Penny, In for a Pound
nimet-puhelin: They Call the Wind Maria; The WhatsApp Shakespeare.; A Warrior's Call; Call You Mine; The Call of Ktulu
nimet-enkeli: Snart kommer änglarna att landa; Angelburner; Dancing With an Angel
nimet-jumala: Óscar de Jesús zagarra pantoja; vaikkei ole Jumalaa; Vaggsång till Jesus; Precious Lord, Take My Hand
nimet-hullu: Maniac 2000; Maniac Dance; Everybody's Crazy; Insane
nimet-kysymys: W.D.Y.W.F.M?
nimet-juhla: American Wedding; Häitä pidelly
nimet-tie: Calle Schewens vals; New Way Home
nimet-silmat: Ojos Tristes
nimet-suudelma: Un baiser volé
nimet-hyvasti: Goodnight N.Y.C; Ok Love You Bye
nimet-tervehdys: Wassup
nimet-musta: Bolide Noir; The Blackened Rainbow
nimet-valkoinen: White Trainers; Blanca Mujer; Bianca; Bä, bä, vita lamm
nimet-punainen: Red Lights (Bang Chan, Hyunjin; The Red Poppies on Monte Cassino; Paint It Red; Blood Red Wine
nimet-aika: Gyllene tider; No Time To Die (Arr. for Orche; Everytime I Die
nimet-onni: Get Happy (2024)
nimet-peli: Dálveleaikkat (Wintergames); Playground Love; Dominoes; Leikkisät koiranpennut; Leikin vuoro
nimet-tuuli: Stormwind
nimet-lumi: Snön faller och vi med den; Comment c'est fait la neige; Snowfalls; Leise rieselt der Schnee; Gleichwie der Regen und Schnee; Snow Queen; Me Tehtiin Tää, Hula Hula
nimet-joulu: Count on Christmas
paikat-nainen: Isla
perinne-ruotsi: The Bones; Sorry
r8-biisi-kaunis: Me porto bonito
s8-biisi-ihana: Me porto bonito
r8-biisi-ystava: My love & homie
r8-biisi-kulta: Goldener Reiter
r8-biisi-vesi: Haapavesi
r8-biisi-koko: Pieni polkka
r8-biisi-hyva-paha: Mala; Johnny Too Bad
r8-biisi-lyhyt: 1972
r8-biisi-fi-o: Old Man Fiddle
s8-biisi-ase: Gunshit
s8-biisi-taru: Anti Hero (Brave New World); The Hero; Super Gremlin
s8-biisi-soitin: Raise Your Horns
s8-biisi-tanssilaji: Boot Scootin' Boogie
uudet-fi-biisi-a: Alle porte del sole
uudet-ulk-biisi-k: Kung för en dag; Känn ingen sorg för mig Göteborg
uudet-ulk-biisi-p: Patient Zero
uudet-ulk-biisi-h: hate that i made you love me
s8-biisi-ylos: Use It Up and Wear It Out
s8-biisi-kaupunki: Trench Town Rock
s8-biisi-alku-the: The Pursuit of Vikings
s8-biisi-koira-kissa: Greyhound
s8-biisi-ruusu: syreenit; Like a Rose; Gardenia
s8-biisi-kuningas: Queencard
s8-biisi-sweet: Sweet and Dandy
s8-biisi-paras: Lite bättre
s8-biisi-liike: (Somebody Else Been) Shakin'
s8-biisi-vain: Nur ein Wort
s8-biisi-ilman: Totuus sattuu (with Pehmoaino)
s8-biisi-yksi: 1 Wish
s8-biisi-ylla: Über sieben Brücken mußt du gehn
s8-biisi-herra: Ms. Bad
s8-biisi-ihmiset: New Person, Same Old Mistakes
s8-biisi-ulk-i: In the Bush"""
def ok(r, e): return all(any(t in r["tagit"] for t in g) for g in e.get("t", [])) and (not e.get("a") or re.sub("^the ", "", nrm(r["nimi"])).startswith(e["a"]))
L, K = pickle.load(open(J / "valimuisti/yh4/lista.pkl", "rb"))
d = json.loads((J / "data/korjaukset/yh4-siivous.json").read_text())
muut = {}
for f in ("yh2-kierrokset", "yh3-pisteet"):
    for r in (J / f"kerays/{f}-jarjestys.txt").read_text().split("\n"):
        if m := re.match(r"([a-z0-9-]+): *(.+)", r): muut[m[1]] = [x.strip() for x in m[2].split(";") if x.strip()]
Q = {q["id"]: q for q in K}; ulos, eil = [], 0
for r in ALAS.split("\n"):
    kid, x = r.split(": ", 1); x = [nrm(y) for y in x.split("; ")]
    q = Q[kid]; pois = {nrm(n) for n in d["pois"].get(q["l"], [])} | {nrm(n) for n, t in d["tagi_pois"].get(q["l"], {}).items() if any(t0 in t for g in q["e"].get("t", []) for t0 in g)}
    alas = lambda n: any(nrm(n).startswith(y) if len(y) > 14 else nrm(n) == y for y in x)
    rivit = [s["nimi"] for s in L[q["l"]] if ok(s, q["e"]) and nrm(s["nimi"]) not in pois]
    osui = [n for n in rivit[:120] if alas(n)]; eil += len(osui)
    for y in x:
        if not any(nrm(n).startswith(y) for n in osui) and not any(p.startswith(y) for p in pois): print("ei löydy", kid, y)
    if kid in muut:
        j = muut[kid]; huono = [n for n in j if alas(n) or nrm(n) in pois]
        if not huono: continue      # toinen järjestys hoitaa jo
        j = [n for n in j if n not in huono]; j += [n for n in rivit[:70] if not alas(n) and nrm(n) not in {nrm(z) for z in j}][:max(0, 60 - len(j))]
    else: j = [n for n in rivit[:75] if not alas(n)][:62]
    ulos.append(f"{kid}: " + "; ".join(n.replace(";", ",") for n in j))
(J / "kerays/yh4-siivous-jarjestys.txt").write_text("\n".join(ulos) + "\n")
print(len(ulos), "kysymystä,", eil, "pudotettua; yh2/yh3 jo hoiti", len(ALAS.split(chr(10))) - len(ulos))
