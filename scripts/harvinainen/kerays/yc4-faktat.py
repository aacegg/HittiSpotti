"""Tarkistaa 24.12.2026 muistista lisätyt faktat Wikidatasta.

  python3 yc4-faktat.py hae       hakee raakadatan (Grammy-palkitut, suomalaiset muusikot, yhtyeet)
Kaikki korjaukset kootaan tiedostoon data/korjaukset/yc4-faktat.json (katso `koosta`).
"""
import hashlib, json, os, sys, time, urllib.parse, urllib.request
UA = "music-quiz-data/1.0"
J = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VM = os.path.join(J, "valimuisti", "yc4")
os.makedirs(VM, exist_ok=True)


def hae(url, data=None, odota=1.0, yrityksia=3):
    p = os.path.join(VM, hashlib.sha1((url + (data or "")).encode()).hexdigest() + ".json")
    if os.path.exists(p):
        return json.load(open(p))
    virhe = None
    for y in range(yrityksia):
        try:
            r = urllib.request.Request(url, data=data.encode() if data else None,
                                       headers={"User-Agent": UA, "Accept": "application/sparql-results+json, application/json"})
            with urllib.request.urlopen(r, timeout=65) as v:
                t = json.load(v)
            json.dump(t, open(p, "w"))
            time.sleep(odota)
            return t
        except Exception as e:
            virhe = e
            time.sleep(4 * (y + 1))
    print("VIRHE", virhe, (data or url)[:100], file=sys.stderr)
    return None


def sparql(q):
    d = hae("https://query.wikidata.org/sparql", urllib.parse.urlencode({"query": q, "format": "json"}))
    return [{k: v["value"].split("/entity/")[-1] for k, v in r.items()} for r in d["results"]["bindings"]] if d else []


GRAMMY = """SELECT DISTINCT ?x ?en ?mul ?fi WHERE {
  { ?p wdt:P31 wd:Q41254 } UNION { ?p wdt:P361 wd:Q41254 } UNION { ?p wdt:P279 wd:Q41254 } UNION { BIND(wd:Q41254 AS ?p) }
  ?x wdt:P166 ?p . { ?x wdt:P31 wd:Q5 } UNION { ?x wdt:P31/wdt:P279* wd:Q215380 }
  OPTIONAL { ?x rdfs:label ?en FILTER(LANG(?en)="en") } OPTIONAL { ?x rdfs:label ?mul FILTER(LANG(?mul)="mul") }
  OPTIONAL { ?x rdfs:label ?fi FILTER(LANG(?fi)="fi") } }"""
AMMATIT = "wd:Q177220 wd:Q639669 wd:Q36834 wd:Q488205 wd:Q2252262 wd:Q753110 wd:Q855091 wd:Q2865819 wd:Q158852 wd:Q183945 wd:Q386854 wd:Q584301 wd:Q486748 wd:Q822146 wd:Q130857 wd:Q2643890 wd:Q55960555 wd:Q806349"
SUOMI = """SELECT ?x ?fi ?en ?mul ?s ?k ?g ?sl WHERE { ?x wdt:P27 wd:Q33 ; wikibase:sitelinks ?sl . FILTER EXISTS { ?x wdt:P106 ?a . VALUES ?a { %s } }
  OPTIONAL { ?x p:P569/psv:P569 [ wikibase:timeValue ?s0 ; wikibase:timePrecision ?t ] . BIND(CONCAT(STR(?s0),"/",STR(?t)) AS ?s) }
  OPTIONAL { ?x wdt:P570 ?k } OPTIONAL { ?x wdt:P21 ?g }
  OPTIONAL { ?x rdfs:label ?fi FILTER(LANG(?fi)="fi") } OPTIONAL { ?x rdfs:label ?en FILTER(LANG(?en)="en") } OPTIONAL { ?x rdfs:label ?mul FILTER(LANG(?mul)="mul") } }""" % AMMATIT
YHTYE = """SELECT ?x ?fi ?en ?mul ?per ?lop ?loppu WHERE { ?x wdt:P495 wd:Q33 ; wdt:P31/wdt:P279* wd:Q215380 .
  OPTIONAL { ?x wdt:P571 ?per } OPTIONAL { ?x wdt:P576 ?lop } OPTIONAL { ?x wdt:P2034|wdt:P2032 ?loppu }
  OPTIONAL { ?x wdt:P2031 ?alku }
  OPTIONAL { ?x rdfs:label ?fi FILTER(LANG(?fi)="fi") } OPTIONAL { ?x rdfs:label ?en FILTER(LANG(?en)="en") } OPTIONAL { ?x rdfs:label ?mul FILTER(LANG(?mul)="mul") } }"""


def nimilla(nimet, era=120):
    """Nimi -> [Wikidata-id] otsakkeen (en/fi/mul) mukaan, vain ihmiset ja musiikkikohteet."""
    ulos = {}
    for i in range(0, len(nimet), era):
        v = " ".join("%s@%s" % (json.dumps(n, ensure_ascii=False), k) for n in nimet[i:i + era] for k in ("en", "fi", "mul"))
        for r in sparql("SELECT DISTINCT ?l ?x WHERE { VALUES ?l { %s } ?x rdfs:label ?l . { ?x wdt:P31 wd:Q5 ; wdt:P106 [] } UNION { ?x wdt:P31 ?t . ?t wdt:P279* wd:Q215380 } }" % v):
            ulos.setdefault(r["l"], [])
            if r["x"] not in ulos[r["l"]]:
                ulos[r["l"]].append(r["x"])
    return ulos


def tiedot(idt, era=350):
    """id -> väitteet (P569 tarkkuuden kanssa: /11 päivä, /9 vuosi, /8 vuosikymmen, /7 vuosisata)."""
    P = {"P570": "k", "P21": "g", "P27": "m", "P495": "m", "P571": "per", "P576": "lop", "P2031": "alku", "P2032": "loppu", "P740": "tk", "P19": "syn"}
    ulos = {}
    for i in range(0, len(idt), era):
        v = " ".join("wd:" + x for x in idt[i:i + era])
        for r in sparql("SELECT ?x ?p ?v WHERE { VALUES ?x { %s } VALUES ?p { %s wikibase:sitelinks } ?x ?p ?v }" % (v, " ".join("wdt:" + p for p in P))):
            o = ulos.setdefault(r["x"], {"sl": 0})
            p = r["p"].split("/")[-1]
            if p in P:
                o.setdefault(P[p], []).append(r["v"][:10] if P[p] not in "gm tk syn" else r["v"])
            else:
                o["sl"] = int(r["v"])
        for r in sparql("SELECT ?x ?v ?t WHERE { VALUES ?x { %s } ?x p:P569 ?s . ?s a wikibase:BestRank ; psv:P569 [ wikibase:timeValue ?v ; wikibase:timePrecision ?t ] }" % v):
            ulos.setdefault(r["x"], {"sl": 0}).setdefault("s", []).append(r["v"][:10] + "/" + r["t"])
    return ulos


if __name__ == "__main__" and sys.argv[1:] == ["hae"]:
    for n, q in (("grammy", GRAMMY), ("suomi", SUOMI), ("yhtye", YHTYE)):
        r = sparql(q)
        json.dump(r, open(os.path.join(VM, n + ".rivit"), "w"), ensure_ascii=False)
        print(n, len(r), len({x["x"] for x in r}))


# ---------------------------------------------------------------- korjaukset
# Lähde: (W) Wikidata P166, (E) en.wikipedian artistisivun luokka "Grammy Award winners" tai
# "Grammy Lifetime Achievement Award winners". Rivi: nimi | sija listalla (uudet) | tagit
GRAMMY_LISTALLA = """Joss Stone; Diana Krall; Tame Impala; Miriam Makeba; Huey Lewis & The News; J. Cole; 21 Savage; Tim McGraw;
Ne-Yo; Plácido Domingo; José Carreras; Elvis Costello; Gloria Gaynor; Maren Morris; Dave Matthews Band; Erykah Badu; Imogen Heap;
DJ Khaled; Macy Gray; John Mellencamp; Corinne Bailey Rae; James Ingram; Svjatoslav Richter; Maxwell; Ashanti; Emmylou Harris"""
GRAMMY_LISTALLA_T3 = """Barry Manilow; Wet Leg; Peter Frampton; James Blake; Michel Legrand; Daniel Caesar; Steve Lacy; Shaboozey;
Jelly Roll; Wings; The Commodores; Peter, Paul and Mary; Don Henley; Amy Grant; Anita Baker; Brad Paisley; Gnarls Barkley; André 3000;
D’Angelo; Sananda Maitreya; Bill Withers; Fiona Apple; Alabama Shakes; Cee Lo Green; Petula Clark; Helen Reddy; Kaytranada;
Vince Gill; Tanya Tucker; Clipse; Kirk Franklin; De La Soul; Trisha Yearwood; Mary Chapin Carpenter; Chuck Mangione; Roddy Ricch; Baby Keem;
Peabo Bryson; Indigo Girls; Aaron Neville; Joe South; Boz Scaggs; Ray Conniff; Donald Fagen; Warren Zevon; Tori Kelly; Lynn Anderson;
Lontoon sinfoniaorkesteri; Nate Ruess; Susan Tedeschi; Erich Leinsdorf; Ella Mai; Jill Scott; Michelle Branch; Jefferson Airplane; Eddy Arnold;
Sheila E.; Robin Thicke; Ledisi; Coco Jones; Miguel; Jazmine Sullivan; Sturgill Simpson; Gretchen Wilson; Eumir Deodato;
Prince and the Revolution; India Arie; B. J. Thomas; Grover Washington Jr.; The Brothers Johnson; Los Lonely Boys; Sugarland; Little Big Town; All-4-One; Regina Belle; Ray Stevens; Ramsey Lewis; Al Hirt; Jeannie C. Riley; Jimmy Dean; Jennifer Holliday; Vikki Carr; Take 6; Tony Rich; Digable Planets; Molly Tuttle; The New Christy Minstrels; The Kentucky Headhunters; Allan Sherman; Johnny Green; Ernest Gold"""
GRAMMY_UUDET = """Tiësto|150|mies
Bono|68|mies
The Edge|315|mies
Dave Grohl|300|mies
Stevie Nicks|252|nainen
Billie Joe Armstrong|266|mies
Jimmy Page|185|mies
Dave Mustaine|294|mies
Jon Bon Jovi|165|mies
Lou Reed|400|mies
Anthony Kiedis|275|mies
Frankie Valli|350|mies
John McLaughlin|355|mies
Will.i.am|172|mies
Afrojack|189|mies
Montserrat Caballé|141|nainen
Nina Simone|185|nainen
Yes|269|yhtye
Solange Knowles|287|nainen
Keith Urban|297|mies
Clannad|304|yhtye
LCD Soundsystem|360|yhtye
John Fogerty|348|mies
Kehlani|262|
Thelma Houston|304|nainen
The Trammps|323|yhtye
Mike Shinoda|311|mies
Amy Lee|309|nainen
Van Morrison|247|mies
Tom Waits|264|mies
Justice|255|yhtye
Steve Vai|500|mies
Kenny G|412|mies
Serj Tankian|313|mies
Burna Boy|521|mies
Lzzy Hale|650|nainen
Stevie Ray Vaughan|600|mies
Steve Earle|573|mies
Jan Hammer|644|mies
Lalo Schifrin|798|mies
Simon Rattle|543|mies
Martha Argerich|750|nainen
Daniel Barenboim|800|mies
Claudio Abbado|850|mies
Lorin Maazel|900|mies
Jevgeni Kisin|1000|mies
Tobias Forge|600|mies
Chucho Valdés|941|mies
Charley Pride|900|mies
Marty Robbins|900|mies
King Curtis|900|mies
Hiromi Uehara|900|nainen
Pierre Boulez|1000|mies
Merle Travis|1050|mies
Michael Nesmith|656|mies
Maurice White|910|mies
Jerry Reed|900|mies
Gerry Mulligan|835|mies
Gary Burton|913|mies
Colin Davis|900|mies
Maxim Vengerov|1000|mies
Joyce DiDonato|1000|nainen
Mirella Freni|950|nainen
John Adams|900|mies
Osvaldo Golijov|1046|mies
Thomas Adès|900|mies
Jay Rock|800|mies
Dweezil Zappa|900|mies
Bernard Herrmann|900|mies
Janet Baker|1050|nainen
Dawn Upshaw|1050|nainen
Roger Norrington|1050|mies
Mitsuko Uchida|1000|nainen
Teresa Stratas|1050|nainen
Bebo Valdés|1000|mies
Ildar Abdrazakov|1050|mies
Yury Bashmet|1050|mies
Maria Schneider|1050|nainen
János Starker|1050|mies
Kayhan Kalhor|1050|mies
Homer and Jethro|1050|yhtye
Chanticleer|1050|yhtye"""
GRAMMY_ALIAS = {"Jevgeni Kisin": ["Evgeny Kissin", "Jevgeni Kissin"], "Solange Knowles": ["Solange"], "The Trammps": ["Trammps"], "Tobias Forge": ["Papa Emeritus"], "Hiromi Uehara": ["Hiromi"], "Tiësto": ["DJ Tiësto"]}


def koosta(muut):
    G = [{"n": n.strip(), "t": ["voittaja"]} for n in (GRAMMY_LISTALLA + ";" + GRAMMY_LISTALLA_T3).replace("\n", " ").split(";")]
    for r in GRAMMY_UUDET.split("\n"):
        n, s, t = r.split("|")
        G.append({"n": n, "sijalle": int(s), "t": ["voittaja"] + ([t, "ihminen"] if t in ("mies", "nainen") else [t] if t else ["ihminen"])}
                 | ({"a": GRAMMY_ALIAS[n]} if n in GRAMMY_ALIAS else {}))
    d = json.loads(json.dumps(muut))
    d.setdefault("lisaa", {})["tapahtumat-grammy-artistit"] = G
    # Wikidatasta poimitut puuttuvat kuolleet (2025-2026) ja yli 70- / alle 30-vuotiaat suomalaiset
    for l, x in json.load(open(os.path.join(VM, "lisat.json"))).items():
        d["lisaa"].setdefault(l, []).extend(r for r in x if r["n"] != "Timo Spears")
    G.append({"n": "Annie Clark", "t": ["nainen"]})
    p = os.path.join(J, "data", "korjaukset", "yc4-faktat.json")
    json.dump(d, open(p + ".uusi", "w"), ensure_ascii=False, indent=1)
    json.load(open(p + ".uusi"))
    os.replace(p + ".uusi", p)


VUOSISATA = ["Jarno Salomaa", "Ike Vil", "Kirsti Alho", "Annika Sjölund", "Juha Hämäläinen", "Apollo"]
# en.wikipedian "years active" loppuu sanaan "present" (tai Wikidatassa ei loppua): ei ole lopettanut
PALANNEET_VANHA = ["Slayer", "Roxette", "Pantera", "The Smashing Pumpkins", "Die Toten Hosen", "Boney M.", "Culture Club", "The Black Crowes",
                   "Bachman-Turner Overdrive", "The Righteous Brothers", "Canned Heat", "Rush", "Sex Pistols", "Entombed", "The Animals", "Gang of Four", "Twisted Sister",
                   "Creed", "Mudvayne", "Supergrass", "E Street Band", "Dead Kennedys", "Bikini Kill", "Sham 69", "Soft Machine", "D12", "Dead Can Dance"]
PALANNEET = PALANNEET_VANHA + ["t.A.T.u.", "Delain", "Fall Out Boy", "My Chemical Romance", "Sugababes", "LCD Soundsystem", "A-Teens", "Al Bano & Romina Power",
             "The Ark", "Toy-Box", "O-Zone", "Kara", "Girls Aloud", "Burzum",
             "The Sounds", "JLS", "Gossip", "Kaizers Orchestra", "T-ara", "Axwell Λ Ingrosso", "Karpe Diem", "Ian Van Dahl", "My Shameful"]
PALANNEET_SUOMI = ["Stone", "Charon", "Kwan", "Fintelligens", "Amoral", "Aikakone", "Indica", "Reflexion", "Damn Seagulls", "Ultra Bra", "Verjnuarmu"]
MUUT = {
    "lisaa": {
        "maat-artistit": [{"n": "Will.i.am", "sijalle": 492, "t": ["mies", "Q30", "ulk", "v-1990"]}],
        "yhtye-kaikki": [{"n": n, "t": ["vanha"]} for n in PALANNEET_VANHA if n not in ("Slayer", "Roxette", "Boney M.")]
        + [{"n": "Loituma", "t": ["lopettanut"]}],
        "yhtye-suomi": [{"n": "...And Oceans", "t": ["per-1990"]}, {"n": "Loituma", "t": ["lopettanut"]}],
    },
    "tagi_pois": {
        "ihmiset-idat": {n: ["alle30"] for n in VUOSISATA},
        "yhtye-kaikki": {**{n: ["lopettanut"] for n in PALANNEET + PALANNEET_SUOMI},
                         "Topi Sorsakoski & Agents": ["vanha"], "Wigwam": ["vanha"], "Loituma": ["vanha"]},
        "yhtye-suomi": {**{n: ["lopettanut"] for n in PALANNEET_SUOMI}, "Wigwam": ["vanha"], "Loituma": ["vanha"], "...And Oceans": ["per-1980"]},
    },
}

if __name__ == "__main__" and sys.argv[1:] == ["koosta"]:
    koosta(MUUT)
