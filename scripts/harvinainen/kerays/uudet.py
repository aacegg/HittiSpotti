"""Harvinaisimman keruu: uudet helpot biisi- ja artistikysymykset.

    python3 scripts/harvinainen/kerays/uudet.py

Lähteet: keruut perinne, hitit, maat, suomi, tyylit-artistit, tapahtumat, kisat,
biisivuodet.json, katalogi.json ja Wikidata (laulujen kieli).
Tulos: scripts/harvinainen/data/kerays/uudet.json
"""
import json, os, re, sys, unicodedata
from collections import defaultdict

H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, H)
import wd  # noqa: E402

JUURI = os.path.dirname(os.path.dirname(H))
D = os.path.join(H, "data")
ULOS = os.path.join(D, "kerays", "uudet.json")


def nrm(s):
    s = unicodedata.normalize("NFD", str(s).lower().replace("&", " ja "))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def tiivis(s):
    return nrm(s).replace(" ", "")


def lue(nimi):
    return json.load(open(os.path.join(D, "kerays", nimi + ".json")))["listat"]


listat, kysymykset = {}, []


def rivit(jarjestys, tagit=None):
    """[(avain, nimi, aliakset, pisteet, tagit)] -> listan rivit, suosio 3000/(sija+2)."""
    jarjestys = sorted(jarjestys, key=lambda x: -x[2])
    ulos = []
    for i, (n, a, _, t) in enumerate(jarjestys):
        r = {"n": n, "s": round(3000 / (i + 2), 4), "t": sorted(t)}
        if a:
            r["a"] = sorted(a)
        ulos.append(r)
    return ulos


def kysy(qid, k, lista, paikka, e=None, vajaa=False):
    q = {"id": "uudet-" + qid, "k": k, "l": lista, "p": paikka}
    if e:
        q["e"] = e
    if vajaa:
        q["vajaa"] = True
    kysymykset.append(q)


def tallenna():
    json.dump({"aihe": "uudet", "lahteet": ["keruut perinne, hitit, maat, suomi, tyylit-artistit, tapahtumat, kisat",
               "biisivuodet.json", "katalogi.json", "Wikidata SPARQL"], "listat": listat, "kysymykset": kysymykset},
              open(ULOS, "w"), ensure_ascii=False, separators=(",", ":"))


perinne = lue("perinne")
katalogi = json.load(open(os.path.join(JUURI, "katalogi.json")))
suomiart_kat = {tiivis(b["artist"]) for b in katalogi}
kat = {}
for b in katalogi:
    kat[tiivis(b["title"])] = min(b["tier"], kat.get(tiivis(b["title"]), 9))


def lisaa(d, n, a, s, kerroin=True):
    k = nrm(n)
    if not k:
        return
    if kerroin:
        s *= {1: 1.6, 2: 1.25, 3: 1.1}.get(kat.get(tiivis(n)), 1)
    if k not in d:
        d[k] = [n, set(a), s, set()]
    else:
        d[k][1] |= set(a)


fi, ulk = {}, {}
for d, lista in ((fi, "perinne-biisit-fi"), (ulk, "perinne-biisit-ulk")):
    for r in perinne[lista]:
        lisaa(d, r["n"], r.get("a", []), r["s"])
suomiartistit = {tiivis(r["n"]) for r in lue("suomi")["suomi-artistit"]}
maaulk = {tiivis(r["n"]) for r in lue("maat")["maat-artistit"] if "ulk" in r["t"]} - suomiartistit


def puoli_kat(b):
    osat = [tiivis(x) for x in [b["artist"]] + re.split(r",|&| feat\.? | ft\.? | x ", b["artist"])]
    if any(o in suomiartistit for o in osat):
        return fi
    return ulk if any(o in maaulk for o in osat) else None


for b in katalogi:
    d = puoli_kat(b)
    if d is not None:
        lisaa(d, b["title"], [], {1: 200, 2: 60}.get(b["tier"], 20), False)
for r in lue("hitit")["hitit-biisit"]:
    lisaa(fi if "suomi" in r.get("t", []) else ulk, r["n"], r.get("a", []), 20, False)
for lid, rr in lue("ulkom").items():
    if lid.endswith("biisi"):
        for r in rr:
            if nrm(r["n"]) not in fi:
                lisaa(ulk, r["n"], r.get("a", []), min(r["s"] / 100, 15), False)
for k in list(ulk):
    if k in fi and re.search("[äöÄÖ]", ulk[k][0]):
        del ulk[k]

# ---- alkukirjain
KIRJAIMET = "skmtphal"
for tunnus, d, sana, nimi in (("fi", fi, "suomalainen", "suomalainen"), ("ulk", ulk, "ulkomainen", "ulkomainen")):
    lid = f"uudet-kirjain-{tunnus}"
    listat[lid] = rivit([(v[0], v[1], v[2], []) for k, v in d.items() if re.sub("^the ", "", k)[:1] in KIRJAIMET])
    for c in KIRJAIMET:
        kysy(f"{tunnus}-biisi-{c}", f"Nimeä {sana} biisi, jonka nimi alkaa {c.upper()}-kirjaimella",
             lid, "kirjain", {"a": c})


# ---- kaksi sanaa
def sanoja(n):
    n = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", n)
    n = re.split(r"\s[-–]\s", n)[0]
    return len([w for w in n.split() if nrm(w) or w == "&"])


for tunnus, d, sana in (("fi", fi, "suomalainen"), ("ulk", ulk, "ulkomainen")):
    lid = f"uudet-kaksisanaa-{tunnus}"
    listat[lid] = rivit([(v[0], v[1], v[2], []) for v in d.values() if sanoja(v[0]) == 2])
    kysy(f"{tunnus}-kaksi-sanaa", f"Nimeä {sana} biisi, jonka nimessä on tasan kaksi sanaa", lid, "biisit")
tallenna()

# ---- julkaisuvuodet
bv = json.load(open(os.path.join(D, "biisivuodet.json")))
vuodet = {"suomi": {}, "ulko": {}}
for puoli in vuodet:
    for a, s in bv[puoli].items():
        for t, y in s.items():
            vuodet[puoli][t] = min(y[0], vuodet[puoli].get(t, 9999))
for b in katalogi:
    for puoli, d in (("suomi", fi), ("ulko", ulk)):
        if nrm(b["title"]) in d and b.get("year"):
            k = nrm(b["title"])
            vuodet[puoli][k] = min(b["year"], vuodet[puoli].get(k, 9999))
kaikkiv = {"suomi": defaultdict(list), "ulko": defaultdict(list)}
for puoli in kaikkiv:
    for a, ss in bv[puoli].items():
        for t, y in ss.items():
            kaikkiv[puoli][t].append(y[0])
mediaani = {p: {t: sorted(v)[(len(v) - 1) // 2] for t, v in d.items()} for p, d in kaikkiv.items()}
katv = {"suomi": {}, "ulko": {}}
for b in katalogi:
    if b.get("year"):
        for puoli, d in (("suomi", fi), ("ulko", ulk)):
            k = nrm(b["title"])
            if k in d:
                katv[puoli][k] = min(b["year"], katv[puoli].get(k, 9999))
hv = {}
for r in lue("hitit")["hitit-biisit"]:
    v = [int(t[2:]) for t in r.get("t", []) if t.startswith("v-")]
    if v:
        hv[nrm(r["n"])] = min(v + [hv.get(nrm(r["n"]), 9999)])
def tuoreet_lisat():
    """Vuosina 2024-2026 julkaistut singlet (Wikidata) ja listabiisit (en.wikipedia)."""
    ulos = {}
    r = wd.sparql("""SELECT ?x ?nimi ?n ?maa WHERE { VALUES ?tyyppi { wd:Q134556 wd:Q7366 wd:Q105543609 }
      ?x wdt:P31 ?tyyppi ; wdt:P577 ?pvm ; wikibase:sitelinks ?n . FILTER(?pvm >= "2024-01-01"^^xsd:dateTime)
      ?x rdfs:label ?nimi FILTER(lang(?nimi) IN ("en","fi"))
      OPTIONAL { ?x wdt:P175 ?e . ?e wdt:P495|wdt:P27 ?maa } }""")
    for x in r:
        puoli = "suomi" if x.get("maa", "").endswith("/Q33") else "ulko"
        n = re.sub(r"\s*\([^)]*(song|single|kappale)[^)]*\)$", "", x["nimi"])
        v = ulos.get((puoli, nrm(n)), (n, 0))
        ulos[(puoli, nrm(n))] = (v[0], max(v[1], int(x["n"])))
    return ulos


wdt = tuoreet_lisat()
KASIN_UUDET = {
    "ulko": "Espresso;Birds of a Feather;Die With a Smile;APT.;Beautiful Things;Abracadabra;Ordinary;Golden;Please Please Please;"
            "Taste;Houdini;Too Sweet;Messy;Anxiety;Manchild;Wildflower;Good Luck, Babe!;Texas Hold 'Em;Lose Control;Stargazing;"
            "The Code;Wasted Love;Fortnight;The Fate of Ophelia;Not Like Us;A Bar Song (Tipsy)",
    "suomi": "Ich komme",
}
for puoli, d, sana, tunnus in (("suomi", fi, "suomalainen", "fi"), ("ulko", ulk, "ulkomainen", "ulk")):
    uudet, vanhat = {}, []
    for (p_, k), (n, sl) in wdt.items():
        if p_ == puoli and k and not (katv[puoli].get(k, 9999) < 2024):
            uudet[k] = (n, set(), sl * 3 + 1, [])
    for i, n in enumerate(KASIN_UUDET[puoli].split(";")):
        uudet[nrm(n)] = (n, set(), 5000 - i * 10, [])
    for k, v in d.items():
        y = vuodet[puoli].get(k)
        if y is None:  # biisivuodet käyttää samaa normalisointia ilman heittomerkkejä
            y = vuodet[puoli].get(nrm(v[0].replace("'", "").replace("’", "")))
        h = hv.get(k)
        ky = katv[puoli].get(k)
        if ((y and y >= 2024) or (ky and ky >= 2024)) and not (h and h < 2020) and not (ky and ky < 2024):
            paino = v[2] * (100 if ky else 1) * (3 if h else 1)
            vanha_p = uudet.get(k, (0, 0, 0))[2]
            uudet[k] = (v[0], v[1], max(paino, vanha_p), [])
        m = mediaani[puoli].get(k) or mediaani[puoli].get(nrm(v[0].replace("'", "").replace("’", "")))
        if h is not None:
            vanha = h < 1970
        elif ky:
            vanha = ky < 1970
        else:
            vanha = bool(m and m < 1970)
        if vanha:
            paino = v[2] * (20 if ky else 3 if h else 1)
            vanhat.append((v[0], v[1], paino, []))
    listat[f"uudet-tuore-{tunnus}"] = rivit(list(uudet.values()))
    kysy(f"{tunnus}-biisi-2024", f"Nimeä {sana} biisi, joka on julkaistu vuonna 2024 tai sen jälkeen",
         f"uudet-tuore-{tunnus}", "biisit", vajaa=True)
    if puoli == "suomi":
        for n in ("Satumaa", "Säkkijärven polkka", "Kulkurin valssi", "Kotkan ruusu"):
            if not any(nrm(x[0]) == nrm(n) for x in vanhat):
                vanhat.append((n, set(), 2000, []))
    if puoli == "ulko":
        klassikot = ("Yesterday;Hey Jude;(I Can't Get No) Satisfaction;Jailhouse Rock;My Way;What a Wonderful World;Rock Around the Clock;"
                     "Help!;Love Me Tender;Can't Help Falling In Love;Twist and Shout;Delilah;Respect;Johnny B. Goode;I Want to Hold Your Hand;"
                     "Stand by Me;White Christmas;Paint It, Black;Good Vibrations;It's Now or Never;Suspicious Minds;Here Comes the Sun;"
                     "Sweet Caroline;Yellow Submarine;Blue Suede Shoes;Hound Dog").split(";")
        for i, n in enumerate(klassikot):
            vanha_r = [x for x in vanhat if nrm(x[0]) == nrm(n)]
            aliakset = set(vanha_r[0][1]) if vanha_r else set()
            if "Satisfaction" in n:
                aliakset.add("Satisfaction")
            vanhat = [x for x in vanhat if nrm(x[0]) != nrm(n)]
            vanhat.append((n, aliakset, 10 ** 7 - i, []))
    listat[f"uudet-vanha-{tunnus}"] = rivit(vanhat)
    kysy(f"{tunnus}-biisi-ennen-1970", f"Nimeä {sana} biisi, joka on julkaistu ennen vuotta 1970",
         f"uudet-vanha-{tunnus}", "biisit", vajaa=True)
tallenna()

# ---- artistit
maat = lue("maat")["maat-artistit"]
ulkoart = {}
for r in maat:
    if "ulk" in r["t"]:
        ulkoart.setdefault(tiivis(r["n"]), r)

# vuosikymmenet: aloittanut silloin tai julkaissut silloin vähintään 3 biisiä
dek = defaultdict(lambda: defaultdict(int))
bv_avaimet = {tiivis(a) for a in bv["ulko"]}
for a, s in bv["ulko"].items():
    for t, y in s.items():
        dek[tiivis(a)][y[0] // 10 * 10] += 1
for b in katalogi:
    if b.get("year") and tiivis(b["artist"]) not in bv_avaimet:
        dek[tiivis(b["artist"])][b["year"] // 10 * 10] += 1
KASIN_DEK = {
    1980: "Michael Jackson;Madonna;Queen;Modern Talking;a-ha;Europe;Bon Jovi;Prince;Whitney Houston;Roxette;Wham!;"
          "Cyndi Lauper;Duran Duran;Depeche Mode;U2;Phil Collins;Tina Turner;Guns N' Roses;Bryan Adams;AC/DC;Scorpions;Toto;Kiss",
    1990: "Spice Girls;Backstreet Boys;Nirvana;Britney Spears;Aqua;Ace of Base;Eminem;Oasis;Céline Dion;Mariah Carey;Scooter;"
          "Dr. Alban;Haddaway;2 Unlimited;Green Day;Metallica;Robbie Williams;Take That;NSYNC;Shania Twain;Ricky Martin",
    2000: "Eminem;Rihanna;Britney Spears;Beyoncé;Lady Gaga;Linkin Park;Coldplay;Shakira;Avril Lavigne;Black Eyed Peas;Katy Perry;"
          "Amy Winehouse;Justin Timberlake;Pink;Nickelback;Evanescence;50 Cent;Christina Aguilera;Green Day;Kanye West",
    2010: "Ed Sheeran;Justin Bieber;Taylor Swift;Adele;Bruno Mars;Ariana Grande;The Weeknd;Avicii;One Direction;Billie Eilish;"
          "Dua Lipa;Sia;Drake;Imagine Dragons;David Guetta;Pitbull;Lorde;Miley Cyrus;Selena Gomez;Alan Walker",
}
for v in (1980, 1990, 2000, 2010):
    out = []
    for k, r in ulkoart.items():
        n = dek.get(k, {}).get(v, 0)
        if n >= 1 or f"v-{v}" in r["t"]:
            alku = f"v-{v}" in r["t"]
            aikaisempi = any(t.startswith("v-") and int(t[2:]) < v - 10 for t in r["t"])
            paino = r["s"] * (1.5 if alku else 0.5 if aikaisempi else 1) * (0.5 + min(n, 10) / 10)
            out.append((r["n"], set(r.get("a", [])), paino, []))
    for i, x in enumerate(KASIN_DEK[v].split(";")):
        osumat = [o for o in out if tiivis(o[0]) == tiivis(x) or (x == "Pink" and o[0] == "P!nk")]
        if osumat:
            o = osumat[0]
            out.remove(o)
            out.append((o[0], o[1] | ({"Pink"} if x == "Pink" else set()), 100000 - i, []))
        else:
            out.append((x, {"Pink"} if x == "Pink" else set(), 100000 - i, []))
    listat[f"uudet-art-{v}"] = rivit(out)
    luku = f"{v}-luvulla"
    kysy(f"artisti-{v}", f"Nimeä ulkomainen artisti tai yhtye, joka teki musiikkia {luku}",
         f"uudet-art-{v}", "maailma", vajaa=True)
tallenna()

suomi = lue("suomi")["suomi-artistit"]
kaikki = {}
for r in maat + suomi:
    k = tiivis(r["n"])
    if k and k not in kaikki:
        kaikki[k] = [r["n"], set(r.get("a", [])), r["s"] * (2 if "ulk" not in r["t"] else 1), set(r["t"])]


def alist(lid, ehto):
    listat[lid] = rivit([(v[0], v[1], v[2], []) for v in kaikki.values() if ehto(v)])


TITTELI = re.compile(r"(^|\s)(DJ|Dj|MC|Dr\.?|Mr\.?|Mrs\.?|Ms\.?|Miss|Lil'?|Kings?|Queens?|Lady|Sir|Prince|Princess|Duke|Count|Captain|Kapteeni|Professor|Madame|Herra|Rouva|Neiti|Tohtori)(\s|$)|^(Lil |DJ|MC )")
alist("uudet-titteli", lambda v: bool(TITTELI.search(v[0])))
kysy("artisti-titteli", "Nimeä artisti tai yhtye, jonka nimessä on titteli tai arvonimi (esim. DJ, Lady, King)",
     "uudet-titteli", "maailma")

LYH = re.compile(r"^(?:[A-ZÅÄÖ]{2,5}\d{0,2}|(?:[A-ZÅÄÖ]\.){2,}[A-ZÅÄÖ]?|[A-Z]{1,3}[/&-][A-Z]{1,3}|[A-Z]\d{1,2}|\d[A-Z]{2,3}|[A-Z]{2}\d{2})$")
EI_LYH = {"ABBA", "KISS", "MUSE", "BLUR", "TOTO", "SAGA"}
KASIN = ["ABBA", "AC/DC", "U2", "JVG", "PMMP", "CMX", "YUP", "ZZ Top", "R.E.M.", "INXS", "BTS", "NSYNC", "TLC",
         "UB40", "HIM", "BESS", "DMX", "NWA", "N.W.A", "LMFAO", "MGMT", "AJR", "A-ha", "ELO", "Electric Light Orchestra",
         "ELP", "ATB", "RBD", "SWV", "OMD", "MØ", "KSI", "XTC", "REO Speedwagon", "MC5", "W.A.S.P.", "L7", "EMF", "KLF", "The KLF",
         "DJ BoBo", "E-Type", "M.I.A.", "SZA", "NF", "XXXTentacion", "BLACKPINK", "ITZY", "TXT", "ENHYPEN", "DNCE", "LFO",
         "B.B. King", "OMC", "UFO", "MFÖ", "DAF", "D-A-D", "H.E.A.T", "P.O.D.", "S.O.A.D", "System of a Down", "MSG", "AFI", "TNT", "GG Allin"]
kasin = {tiivis(x) for x in KASIN} - {tiivis(x) for x in ("A-ha", "Electric Light Orchestra", "System of a Down", "DJ BoBo", "E-Type", "B.B. King", "GG Allin", "XXXTentacion", "BLACKPINK")}
alist("uudet-lyhenne", lambda v: bool(LYH.match(v[0])) or tiivis(v[0]) in kasin)
for r in listat["uudet-lyhenne"]:
    if tiivis(r["n"]) == "ej":
        r["n"] = r["n"]
kysy("artisti-lyhenne", "Nimeä artisti tai yhtye, jonka nimi on kirjainlyhenne tai lyhyesti isoilla kirjaimilla (esim. U2)",
     "uudet-lyhenne", "maailma", vajaa=True)

yht = [v for v in kaikki.values() if "yhtye" in v[3]]
listat["uudet-yhtye-s"] = rivit([(v[0], v[1], v[2], []) for v in yht if nrm(v[0]).endswith("s")])
kysy("yhtye-loppuu-s", "Nimeä yhtye, jonka nimi päättyy S-kirjaimeen", "uudet-yhtye-s", "kirjain")
tallenna()

# ---- etunimet (suomalaiset)
for tunnus, nimet, teksti in (("antti", ["Antti"], "Antti"), ("jari-jani", ["Jari", "Jani"], "Jari tai Jani"),
                              ("matti-mikko", ["Matti", "Mikko"], "Matti tai Mikko"),
                              ("anna-anne", ["Anna", "Anne", "Anni"], "Anna, Anne tai Anni"),
                              ("juha-jukka", ["Juha", "Jukka"], "Juha tai Jukka")):
    out = []
    for r in suomi:
        osat = r["n"].split()
        muut = [a.split() for a in r.get("a", [])]
        if "yhtye" not in r["t"] and any(len(o) >= 2 and o[0] in nimet for o in [osat] + muut):
            suora = osat[0] in nimet
            out.append((r["n"], set(r.get("a", [])), r["s"] * (1 if suora else 0.15), []))
    listat[f"uudet-etunimi-{tunnus}"] = rivit(out)
    kysy(f"etunimi-{tunnus}", f"Nimeä suomalainen laulaja tai muusikko, jonka etunimi on {teksti}",
         f"uudet-etunimi-{tunnus}", "suomi")

# ---- laulaja joka soittaa pianoa
piano = {}
for lid, rr in lue("tyylit-artistit").items():
    for r in rr:
        t = set(r.get("t", []))
        if "henkilo" in t and "r-laulaja" in t and t & {"r-pianisti", "r-kosketin"}:
            k = tiivis(r["n"])
            p = kaikki.get(k)
            piano[k] = (r["n"], set(r.get("a", [])), (p[2] if p else 5) * (1 if "r-pianisti" in t else 0.4), [])
for n, s in (("Elton John", 2000), ("Alicia Keys", 1500), ("Billy Joel", 800), ("Freddie Mercury", 1400), ("Lady Gaga", 1300),
             ("Stevie Wonder", 900), ("Ray Charles", 850), ("Adele", 500), ("Jerry Lee Lewis", 600), ("John Legend", 700),
             ("Little Richard", 450), ("Tori Amos", 250), ("Regina Spektor", 120), ("Norah Jones", 400), ("Vanessa Carlton", 100),
             ("Sara Bareilles", 110), ("Fats Domino", 300), ("Lewis Capaldi", 300), ("Tom Odell", 280), ("Coldplay", 0),
             ("Chris Martin", 1000), ("John Lennon", 550), ("Paul McCartney", 650), ("Jukka Kuoppamäki", 0)):
    if s:
        k = tiivis(n)
        v = piano.get(k) or (n, set(kaikki.get(k, [n, set()])[1]), 0, [])
        piano[k] = (v[0], v[1], s * 100, [])
listat["uudet-pianolaulaja"] = rivit(list(piano.values()))
kysy("laulaja-piano", "Nimeä laulaja, joka soittaa myös pianoa tai kosketinsoittimia", "uudet-pianolaulaja", "maailma", vajaa=True)

# ---- laulukilpailusta julkisuuteen
kisa = {}
for nimi, lista, paino in (("tapahtumat", "tapahtumat-idols", 2), ("kisat", "kisat-voice", 1),
                           ("perinne", "perinne-tangokuninkaalliset", 1.5)):
    for r in lue(nimi)[lista]:
        k = tiivis(r["n"])
        p = kaikki.get(k)
        s = (p[2] if p else 1) * paino + (r["s"] / 1000)
        if k not in kisa or kisa[k][2] < s:
            kisa[k] = (r["n"], set(r.get("a", [])), s, [])
listat["uudet-laulukisa"] = rivit(list(kisa.values()))
kysy("laulukisa", "Nimeä suomalainen laulaja, joka on ollut Idolsissa, tangokisassa tai The Voicessa (myös valmentajana)",
     "uudet-laulukisa", "suomi", vajaa=True)
tallenna()

def kk(teksti):
    """'Nimi|alias;...' tunnettuusjärjestyksessä."""
    ulos = []
    for i, x in enumerate(teksti.split(";")):
        n, *a = x.strip().split("|")
        ulos.append((n, 500 - i, *a))
    return ulos


KASINK = {
    "saksa": kk("99 Luftballons|99 Red Balloons;Du hast;Atemlos durch die Nacht|Atemlos;Rock Me Amadeus;Sonne;Major Tom;Da Da Da;Der Kommissar;Ich will;Amerika;Engel;Du|Du (Peter Maffay);Deutschland;Mein Teil;Ohne dich;Links 2 3 4;Ein bisschen Frieden;Moskau;Dschinghis Khan;Hoch auf uns|Ein Hoch auf uns;Tage wie diese;Cordula Grün;Skandal im Sperrbezirk;Komet;Roller;Durch den Monsun;Er gehört zu mir;Griechischer Wein;Marmor, Stein und Eisen bricht;Ein Stern;Auf uns;Mutter;Ausländer;Radio;Mein Herz brennt;Pussy;Keine Lust;Benzin;Lili Marleen;Jeanny;Völlig losgelöst;Verlieben, verloren, vergessen, verzeih'n;Über den Wolken;O Tannenbaum;Stille Nacht;Das Model;Autobahn;Nur geträumt;Irgendwie, irgendwo, irgendwann;Leuchtturm;Fürstenfeld;Herzilein;Anton aus Tirol;Schrei nach Liebe;Hier kommt die Sonne;Übers Ende der Welt;Schrei;Rosenrot;Haifisch;Zick Zack"),
    "ranska": kk("La Vie en rose;Non, je ne regrette rien;Je t'aime… moi non plus|Je t'aime moi non plus|Je t'aime;Alors on danse;Papaoutai;Dernière danse;Voyage, voyage;Joe le taxi;Ella, elle l'a;Frère Jacques;Alouette;Aux Champs-Élysées|Les Champs-Élysées;La Mer;Comme d'habitude;Ne me quitte pas;Hymne à l'amour;Poupée de cire, poupée de son;Moi... Lolita|Moi Lolita;Je veux;Formidable;Tous les mêmes;Djadja;Désenchantée;Ça plane pour moi;Sympathique;Le Freak;Lady Marmalade;Michelle;Ma Philosophie;Tourner dans le vide;La Bohème;For me formidable;Tombe la neige;Aline;Capri c'est fini;Paroles, paroles;Nathalie;L'Été indien;Et si tu n'existais pas;Salut;Sous le ciel de Paris;Milord;Padam padam;Belle;Balance ton quoi;Santé;La Marseillaise;Sur le pont d'Avignon;Au clair de la lune;Amoureux solitaires;Mon amie la rose;Tous les garçons et les filles"),
    "italia": kk("Felicità;Sarà perché ti amo;Volare|Nel blu dipinto di blu;L'italiano|Lasciatemi cantare;Ti amo;Gloria;Bella ciao;Zitti e buoni;Più bella cosa;O sole mio;Ciao ciao;Soldi;Due vite;Con te partirò|Time to Say Goodbye;Tu vuò fà l'americano;Mambo italiano;Laura non c'è;Ancora;Mamma Maria;Liberi;Che sarà;Non ho l'età;Quando, quando, quando;La solitudine;Se bastasse una canzone;Cinque giorni;Azzurro;Tornerò;Furore;Santa Lucia;Funiculì funiculà;Caruso;Vivo per lei;Coraline;Torna a casa;Marlena;Occidentali's Karma;Grande amore;Brividi;La noia"),
    "ruotsi": kk("Du gamla, du fria;Små grodorna;Ja, må du leva|Ja må du leva;Idas sommarvisa;Här kommer Pippi Långstrump|Pippi Långstrump;Vem kan segla förutan vind|Vem kan segla;Sommartider;Gyllene tider;Vill ha dig;Öppna din dörr;Främling;Diggi-loo diggi-ley;Sofia dansar go-go;Boten Anna;Vi sitter i Ventrilo och spelar DotA;Dur och moll;Waterloo;Honung, honung|Honey, Honey;Kung för en dag;Sverige;Utan dina andetag;Himlen i min famn;Gabriellas sång;Trettifyran;Teddybjörnen Fredriksson;Du är den ende;Stad i ljus;Det börjar verka kärlek, banne mej;Augustin;Sommaren är kort;En stund på jorden"),
}


# ---- kielet
KIELET = (("saksa", "Q188", "saksaksi"), ("ranska", "Q150", "ranskaksi"), ("italia", "Q652", "italiaksi"),
          ("ruotsi", "Q9027", "ruotsiksi"))
for tunnus, q, sana in KIELET:
    r = wd.sparql("""SELECT ?x ?fi ?en ?oma ?n WHERE { ?x wdt:P407 wd:%s ; wikibase:sitelinks ?n .
      VALUES ?tyyppi { wd:Q7366 wd:Q134556 wd:Q105543609 wd:Q2188189 } ?x wdt:P31 ?tyyppi .
      OPTIONAL { ?x rdfs:label ?fi FILTER(lang(?fi)="fi") } OPTIONAL { ?x rdfs:label ?en FILTER(lang(?en)="en") }
      OPTIONAL { ?x rdfs:label ?oma FILTER(lang(?oma)="%s") } }""" % (q, {"saksa": "de", "ranska": "fr", "italia": "it", "ruotsi": "sv"}[tunnus]))
    out = {}
    for x in r:
        nimet = [x[k] for k in ("oma", "fi", "en") if k in x]
        if not nimet:
            continue
        nimet = [re.sub(r"\s*\([^)]*(chanson|song|Lied|brano|låt|kappale|single|canzone)[^)]*\)$", "", n) for n in nimet]
        k = nrm(nimet[0])
        if k:
            out[k] = (nimet[0], set(nimet[1:]) - {nimet[0]}, int(x["n"]), [])
    for n, s, *a in KASINK.get(tunnus, []):
        k = nrm(n)
        v = out.get(k, (n, set(), 0, []))
        out[k] = (n, v[1] | set(a), 1000 + s, [])
    listat[f"uudet-kieli-{tunnus}"] = rivit(list(out.values()))
    print(tunnus, len(out))
    if len(out) >= 60:
        kysy(f"biisi-{tunnus}", f"Nimeä biisi, jota lauletaan {sana}", f"uudet-kieli-{tunnus}", "biisit", vajaa=True)
tallenna()
