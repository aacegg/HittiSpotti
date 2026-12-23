"""Harvinaisimman keruu: artistit ja yhtyeet maittain ja alkukirjaimittain.

    python3 scripts/harvinainen/kerays/maat.py

Tulos: scripts/harvinainen/data/kerays/maat.json (ks. KERAYS.md).

LÄHTÖTIETO
  data/wd-ulkomaiset.json ja data/wd-suomalaiset.json (hae_wikidata.py):
  Wikidatan muusikot ja yhtyeet, joilla on suomenkielinen nimi tai
  fi.wikipedia-artikkeli. Tämä skripti hakee niille Wikidatasta lisäksi
  (välimuistiin, wd.py): englanninkielisen nimen ja aliakset, oikean nimen
  (P1477), ammatit (P106), syntymä- ja perustamisvuoden, sekä
  syntymäpaikan / perustamispaikan nykyisen maan niille, joilta nykyinen
  kansalaisuus tai alkuperämaa puuttuu (Neuvostoliitto, Jugoslavia,
  Saksan keisarikunta...). Suomalaisille artisteille lisätään HittiSpotin
  tunnistustilastoista laskettu tunnettuus kuten tee_peli.py:ssä.

LISTA maat-artistit
  Tagit: tyyppi (yhtye / nainen / mies), maat nykyisinä Wikidata-id:inä
  (Q34 ...), "ulk" ulkomaisille, maanosaryhmät (pohjola, afrikka, aasia,
  latam), "klassinen" ennen vuotta 1880 syntyneille ja
  vuosikymmen v-1980 (uran tai yhtyeen alkuvuosi, kun se on tiedossa).
  Suosio: sitelinks * (0.1 + 0.9 * min(1, levytykset / 15)), ammattien
  musiikkiosuudella ja klassisen ajan kertoimella painotettuna; lisäksi
  katalogin tunnettuus ja käsin korjattu kärki (KARKI). Eri artistit, joilla
  on sama nimi, saavat sulkutarkenteen.

TÄYDENNYS
  Maittain haetaan lisäksi MusicBrainz-tunnukselliset artistit, joilta voi
  puuttua suomenkielinen nimi (TAYDENNYS, enintään KATTO henkilöä ja
  yhtyettä per maa). Ensimmäinen ajo ilman välimuistia kestää noin tunnin.
"""
import json, re, sys, unicodedata
from collections import defaultdict
from pathlib import Path

HAK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HAK))
import wd

DATA = HAK / "data"
ULOS = DATA / "kerays" / "maat.json"
ERA = 400


def q_(uri):
    return uri.rsplit("/", 1)[1]


def erissa(idt, runko):
    """Ajaa kyselyn VALUES-erissä. runko sisältää {v}:n paikalle VALUES ?x {...}."""
    out = []
    idt = sorted(set(idt))
    for i in range(0, len(idt), ERA):
        v = "VALUES ?x { " + " ".join("wd:" + q for q in idt[i:i + ERA]) + " }"
        out += wd.sparql(runko.replace("{v}", v))
    return out


# ---------------------------------------------------------------- haku
def hae_lisatiedot(kaikki, henkilot, yhtyeet):
    """Palauttaa sanakirjan q -> lisätiedot (välimuistista, jos haettu)."""
    L = defaultdict(lambda: defaultdict(set))
    print("haku: nimet", flush=True)
    for r in erissa(kaikki, """SELECT ?x ?k ?v1 WHERE { {v}
        { ?x rdfs:label ?v1. FILTER(lang(?v1)="en") BIND("en" AS ?k) }
        UNION { ?x skos:altLabel ?v1. FILTER(lang(?v1)="en") BIND("ea" AS ?k) }
        UNION { ?x skos:altLabel ?v1. FILTER(lang(?v1)="fi") BIND("fa" AS ?k) }
        UNION { ?x rdfs:label ?v1. FILTER(lang(?v1)="fi") BIND("fi" AS ?k) }
        UNION { ?x rdfs:label ?v1. FILTER(lang(?v1)="mul") BIND("mul" AS ?k) }
        UNION { ?x rdfs:label ?v1. FILTER(lang(?v1)="sv") BIND("sv" AS ?k) } }"""):
        L[q_(r["x"])][r["k"]].add(r["v1"])
    print("haku: ammatit", flush=True)
    for r in erissa(henkilot, "SELECT ?x ?o WHERE { {v} ?x wdt:P106 ?o }"):
        L[q_(r["x"])]["o"].add(q_(r["o"]))
    print("haku: oikea nimi, vuodet", flush=True)
    for r in erissa(henkilot, "SELECT ?x ?b WHERE { {v} ?x wdt:P1477 ?b }"):
        L[q_(r["x"])]["oikea"].add(r["b"])
    for r in erissa(kaikki, """SELECT ?x ?p ?v1 WHERE { {v}
        VALUES ?p { wdt:P569 wdt:P571 wdt:P2031 } ?x ?p ?v1 }"""):
        m = re.match(r"-?(\d{4})", r["v1"])
        if m:
            L[q_(r["x"])][q_(r["p"])].add(int(m.group(1)))
    print("haku: maat", flush=True)
    for r in erissa(kaikki, """SELECT ?x ?p ?m WHERE { {v}
        VALUES ?p { wdt:P27 wdt:P495 } ?x ?p ?m }"""):
        L[q_(r["x"])]["m"].add(q_(r["m"]))
    # Syntymä- tai perustamispaikan nykyinen maa (P17)
    for r in erissa(kaikki, """SELECT ?x ?p ?m WHERE { {v}
        VALUES ?p { wdt:P19 wdt:P740 } ?x ?p ?paikka. ?paikka wdt:P17 ?m }"""):
        L[q_(r["x"])]["paikka"].add(q_(r["m"]))
    print("haku: MusicBrainz", flush=True)
    for r in erissa(kaikki, "SELECT ?x WHERE { {v} FILTER EXISTS { ?x wdt:P434 ?mb } }"):
        L[q_(r["x"])]["mb"].add(1)
    return L


def hae_maat(idt):
    """Maiden tiedot: nimi, lakkautettu, maanosa, emovaltio."""
    M = defaultdict(lambda: defaultdict(set))
    for r in erissa(idt, """SELECT ?x ?l ?loppu ?mo ?emo ?valtio WHERE { {v}
        OPTIONAL { ?x rdfs:label ?l. FILTER(lang(?l)="fi") }
        OPTIONAL { ?x wdt:P576 ?loppu }
        OPTIONAL { ?x wdt:P30 ?mo }
        OPTIONAL { ?x wdt:P17 ?emo }
        OPTIONAL { ?x wdt:P31 ?valtio. VALUES ?valtio { wd:Q3624078 wd:Q6256 } } }"""):
        q = q_(r["x"])
        if r.get("l"):
            M[q]["l"].add(r["l"])
        if r.get("loppu"):
            M[q]["loppu"].add(1)
        for k in ("mo", "emo", "valtio"):
            if r.get(k):
                M[q][k].add(q_(r[k]))
    return M


def musiikkiammatit():
    """Musiikkiin liittyvät ammatit: muusikon, laulajan, säveltäjän,
    lauluntekijän, levytuottajan, DJ:n ja kapellimestarin alaluokat."""
    juuret = "Q639669 Q177220 Q36834 Q753110 Q183945 Q130857 Q158852 Q1327329 Q488205"
    out = set(juuret.split())
    for j in juuret.split():
        for r in wd.sparql(f"SELECT ?o WHERE {{ ?o wdt:P279+ wd:{j} }}"):
            out.add(q_(r["o"]))
    return out



# Maat, joista tehdään kysymyksiä. Luku = pienin kieliversiomäärä, jolla
# Wikidatan artisti (jolla on MusicBrainz-tunnus) otetaan täydennyksenä mukaan.
TAYDENNYS = dict(Q34=2, Q20=2, Q35=2, Q189=1, Q145=8, Q27=2, Q183=6, Q142=5, Q38=5, Q29=4, Q55=3,
                 Q31=2, Q16=4, Q408=4, Q664=2, Q17=4, Q884=3, Q155=4, Q96=3, Q766=1, Q191=1, Q159=5,
                 Q30=12, Q40=3, Q39=3, Q36=4, Q213=3, Q28=3, Q41=3, Q45=3, Q211=1, Q37=1, Q212=3,
                 Q43=4, Q801=3, Q414=4, Q739=3, Q241=2, Q298=3, Q258=2, Q1033=2, Q668=6, Q148=4,
                 Q403=2, Q224=2, Q218=3, Q219=2, Q214=2, Q215=2, Q1183=2)
KATTO = 350
# Suurissa maissa yhtyeille matalampi raja kuin henkilöille.
YHTYERAJA = dict(Q145=4, Q30=7, Q183=4, Q142=3, Q38=3, Q17=3, Q159=3, Q668=3)


def hae_taydennys():
    """q -> (sitelinks, on_henkilo) maittain: artistit, joilta voi puuttua
    suomenkielinen nimi ja artikkeli."""
    out = {}
    for maa, raja in TAYDENNYS.items():
        print("täydennys", maa, flush=True)
        for henkilo in (True, False):
            r_ = raja if henkilo else YHTYERAJA.get(maa, raja)
            ehto = (f"?x wdt:P27 wd:{maa}; wdt:P31 wd:Q5." if henkilo else
                    f"?x wdt:P495 wd:{maa}. FILTER NOT EXISTS {{ ?x wdt:P31 wd:Q5 }}")
            tulos = wd.sparql(f"""SELECT ?x ?s WHERE {{ {ehto} ?x wdt:P434 ?mb; wikibase:sitelinks ?s.
                                   FILTER(?s >= {r_}) }}""")
            tulos = sorted({(q_(r["x"]), int(r["s"])) for r in tulos}, key=lambda x: (-x[1], x[0]))
            # Enintään KATTO suosituinta: peli lataa listan joka päivä.
            for q, sl in tulos[:KATTO]:
                out[q] = (sl, henkilo)
    return out


def hae_kaikki():
    U = json.loads((DATA / "wd-ulkomaiset.json").read_text())
    S = json.loads((DATA / "wd-suomalaiset.json").read_text())
    vanhat = {r["q"] for r in U + S}
    T = {q: v for q, v in hae_taydennys().items() if q not in vanhat}
    print("täydennys", len(T), flush=True)
    kaikki = list(vanhat) + list(T)
    henk = [r["q"] for r in U + S if r["t"] != "yhtye"] + [q for q, v in T.items() if v[1]]
    L = hae_lisatiedot(kaikki, henk, [])
    print("haku: sukupuoli, lajit, levytykset", flush=True)
    for r in erissa(list(T), "SELECT ?x ?sp WHERE { {v} ?x wdt:P21 ?sp }"):
        L[q_(r["x"])]["sp"].add(q_(r["sp"]))
    for r in erissa([q for q, v in T.items() if not v[1]],
                    "SELECT ?x WHERE { {v} FILTER EXISTS { ?x wdt:P31/wdt:P279* wd:Q215380 } }"):
        L[q_(r["x"])]["yhtye"].add(1)
    for r in erissa(list(T), "SELECT ?x ?w WHERE { {v} ?w wdt:P175 ?x }"):
        L[q_(r["x"])]["w"].add(q_(r["w"]))
    maat = set()
    for d in L.values():
        maat |= d.get("m", set()) | d.get("paikka", set())
    maat = [q for q in maat if re.match(r"Q\d+$", q)]
    for r in U + S:
        maat += r.get("m", [])
    M = hae_maat(maat)
    return U, S, T, L, M, musiikkiammatit()


if __name__ == "__main__" and "--haku" in sys.argv:
    U, S, T, L, M, A = hae_kaikki()
    print(len(L), len(M), len(A))


# ---------------------------------------------------------------- koonti
# Q-id: (adjektiivi, id-runko)
MAAT = {
    "Q34": "ruotsalainen", "Q20": "norjalainen", "Q35": "tanskalainen", "Q189": "islantilainen",
    "Q145": "brittiläinen", "Q27": "irlantilainen", "Q30": "yhdysvaltalainen", "Q183": "saksalainen",
    "Q142": "ranskalainen", "Q38": "italialainen", "Q29": "espanjalainen", "Q55": "hollantilainen",
    "Q31": "belgialainen", "Q16": "kanadalainen", "Q408": "australialainen", "Q664": "uusiseelantilainen",
    "Q17": "japanilainen", "Q884": "eteläkorealainen", "Q155": "brasilialainen", "Q96": "meksikolainen",
    "Q766": "jamaikalainen", "Q191": "virolainen", "Q159": "venäläinen", "Q40": "itävaltalainen",
    "Q39": "sveitsiläinen", "Q36": "puolalainen", "Q213": "tšekkiläinen", "Q28": "unkarilainen",
    "Q41": "kreikkalainen", "Q45": "portugalilainen", "Q211": "latvialainen", "Q37": "liettualainen",
    "Q212": "ukrainalainen", "Q43": "turkkilainen", "Q801": "israelilainen", "Q414": "argentiinalainen",
    "Q739": "kolumbialainen", "Q241": "kuubalainen", "Q298": "chileläinen", "Q258": "eteläafrikkalainen",
    "Q1033": "nigerialainen", "Q668": "intialainen", "Q148": "kiinalainen", "Q403": "serbialainen",
    "Q224": "kroatialainen", "Q218": "romanialainen", "Q219": "bulgarialainen", "Q214": "slovakialainen",
    "Q215": "slovenialainen", "Q1183": "puertoricolainen",
}
NYKY = {"Q21": "Q145", "Q22": "Q145", "Q25": "Q145", "Q26": "Q145", "Q174193": "Q145",
        "Q29999": "Q55", "Q756617": "Q35", "Q713750": "Q183", "Q16957": "Q183"}
LATAM = set("Q155 Q96 Q414 Q739 Q241 Q298 Q419 Q717 Q736 Q750 Q733 Q77 Q800 Q804 Q783 Q792 "
            "Q811 Q774 Q786 Q1183".split())
POHJOLA = {"Q34", "Q20", "Q35", "Q189"}

# Käsin korjattu suosio: mitä suomalainen keksii ensimmäisenä (vähimmäisarvo).
KARKI = {
    "ABBA": 320, "Roxette": 230, "Avicii": 220, "The Beatles": 420, "Queen": 360, "The Rolling Stones": 270,
    "a-ha": 240, "Europe": 170, "Ace of Base": 160, "Zara Larsson": 110, "Robyn": 110, "Michael Jackson": 380,
    "Elvis Presley": 340, "Madonna": 320, "AC/DC": 250, "Metallica": 260, "Scorpions": 150, "Rammstein": 180,
    "Modern Talking": 130, "U2": 230, "Nightwish": 200, "HIM": 150, "Björk": 180, "Bob Marley": 280, "Coldplay": 250, "Céline Dion": 220,
    "Justin Bieber": 250, "BTS": 220, "Shakira": 240, "Sia": 130, "Abba": 320, "Eminem": 260, "Taylor Swift": 260,
}





NIMET = {"Abba": "ABBA", "Angèle Van Laeken": "Angèle"}


def latina(s):
    return all(not c.isalpha() or unicodedata.name(c, "").startswith("LATIN") for c in s)


def nrm(s):
    s = unicodedata.normalize("NFD", str(s).lower().replace("&", " ja "))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def katalogin_maine():
    """Tunnettuus HittiSpotin tunnistustilastoista, kuten tee_peli.py:ssä."""
    import os
    kat = json.loads((HAK.parent.parent / "katalogi.json").read_text())
    ennen = os.getcwd()
    os.chdir(DATA)
    try:
        import koonti
        tilastot = koonti.hae([s["id"] for s in kat])
    finally:
        os.chdir(ennen)
    maine = defaultdict(float)
    for s in kat:
        for a in re.split(r"\s+(?:&|feat\.?|ft\.?|x)\s+|,\s+", s["artist"]):
            maine[nrm(a)] += koonti.tunnettuus(tilastot.get(s["id"]), s.get("tier")) ** 2
    return maine


def rakenna():
    U, S, T, L, M, A = hae_kaikki()
    maine = katalogin_maine()
    KARKI_N = {nrm(k): v for k, v in KARKI.items()}

    def voimassa(q):
        q = NYKY.get(q, q)
        if q in MAAT or q == "Q33":
            return q
        if not re.match(r"Q\d+$", q) or M.get(q, {}).get("loppu"):
            return None
        return q

    def yksi(d, k):
        v = sorted(d.get(k, ()), key=lambda x: (len(x), x))
        return v[0] if v else None

    lahde = [dict(r) for r in U + S]
    suomalaiset = {r["q"] for r in S}
    for q, (s, henkilo) in T.items():
        d = L.get(q, {})
        nimi = yksi(d, "fi") or yksi(d, "mul") or yksi(d, "en") or yksi(d, "sv")
        if not nimi or not latina(nimi):
            continue
        if henkilo:
            if not d.get("o", set()) & A:
                continue
            sp = d.get("sp", set())
            t = "nainen" if sp & {"Q6581072", "Q1052281"} else "mies" if sp & {"Q6581097", "Q2449503"} else "henkilo"
        else:
            if not d.get("yhtye"):
                continue
            t = "yhtye"
        lahde.append({"q": q, "n": nimi, "a": [], "s": max(s, 1), "t": t, "w": len(d.get("w", ()))})

    rivit, alku_tieto = [], {}
    for r in lahde:
        q, t, nimi = r["q"], r["t"], re.sub(r"\s*\([^)]*\)$", "", r["n"]).strip()
        d = L.get(q, {})
        if not latina(nimi):
            nimi = yksi(d, "en") or nimi
        if not nimi or not nrm(nimi):
            continue
        maat = {voimassa(m) for m in set(r.get("m", [])) | d.get("m", set())} - {None}
        if not maat:
            maat = {voimassa(m) for m in d.get("paikka", set())} - {None}
        if q in suomalaiset:
            maat.add("Q33")
        syntyi = min(d.get("P569", []) or [9999])
        perustettu = min(d.get("P571", []) or [9999])
        w = r.get("w", 0)
        pop = r["s"] * (0.1 + 0.9 * min(1, w / 15))
        if t != "yhtye":
            o = d.get("o", set())
            osuus = len(o & A) / len(o) if o else 0.5
            if not d.get("mb") and w == 0 and osuus < 0.25:
                continue
            pop *= 0.3 + 0.7 * min(1, osuus * 1.4)
        klassinen = (t != "yhtye" and syntyi < 1880) or (t == "yhtye" and perustettu < 1880)
        if klassinen:
            pop *= 0.2
        nimi = NIMET.get(nimi, nimi)

        tagit = {t}
        for m in maat:
            tagit.add(m)
            if m != "Q33":
                for mo in M.get(m, {}).get("mo", set()):
                    if mo == "Q15":
                        tagit.add("afrikka")
                    if mo == "Q48" and m not in ("Q159", "Q41", "Q145", "Q142"):
                        tagit.add("aasia")
            if m in LATAM:
                tagit.add("latam")
            if m in POHJOLA:
                tagit.add("pohjola")
        if "Q33" not in maat:
            tagit.add("ulk")
        if klassinen:
            tagit.add("klassinen")
        alku = perustettu if t == "yhtye" else 9999
        alku = min([alku, *d.get("P2031", [])])
        if 1950 <= alku < 2030:
            tagit.add(f"v-{alku // 10 * 10}")
        if alku < 2030:
            tagit.add("alku")

        muut = list(r.get("a", []))
        for k in ("fi", "en", "mul", "ea", "fa", "oikea"):
            muut += sorted(d.get(k, ()), key=len)[:4 if k in ("ea", "fa") else 2]
        osat = nimi.split()
        if t != "yhtye" and len(osat) >= 2 and len(osat[-1]) >= 4:
            muut.append(osat[-1])
        if nimi.lower().startswith("the "):
            muut.append(nimi[4:])
        al, nahty = [], {nrm(nimi)}
        if r["n"] != nimi:
            muut.insert(0, r["n"])
        for a in muut:
            a = re.sub(r"\s*\([^)]*\)$", "", a).strip()
            if latina(a) and 1 < len(a) <= 60 and nrm(a) and nrm(a) not in nahty:
                nahty.add(nrm(a))
                al.append(a)
        rivit.append({"n": nimi, "a": al[:8], "s": pop, "t": tagit, "tyyppi": t, "maat": maat})

    # Samannimiset: peli (lisaa_lista) pitää yhden rivin per näytettävä nimi,
    # mutta tunnistus valitsee saman aliaksen riveistä ehdon täyttävän. Siksi
    # eri artistit saavat sulkutarkenteen (aliakseksi jää pelkkä nimi) eikä
    # tageja sekoiteta (näyttelijä Clint Eastwood ei ole jamaikalainen).
    ryhmat = defaultdict(list)
    for r in sorted(rivit, key=lambda r: -r["s"]):
        ryhmat[nrm(r["n"])].append(r)
    valmis = []
    for k, rr in ryhmat.items():
        omat = []
        for r in rr:
            sama = next((e for e in omat if e["tyyppi"] == r["tyyppi"]
                         and (e["maat"] & r["maat"] or not r["maat"])), None)
            if sama:
                sama["t"] |= r["t"]
            else:
                omat.append(r)
        # Tunnettuuslisä vain nimen tunnetuimmalle.
        omat[0]["s"] = max(omat[0]["s"] + 20 * maine.get(k, 0), KARKI_N.get(k, 0))
        nimet = {nrm(omat[0]["n"])}
        for r in omat[1:]:
            maa = sorted(r["maat"], key=lambda m: m not in MAAT)
            sana = {"yhtye": "yhtye", "nainen": "naisartisti", "mies": "miesartisti"}.get(r["tyyppi"], "artisti")
            adj = MAAT.get(maa[0], "suomalainen" if maa[0] == "Q33" else "") if maa else ""
            uusi = f"{r['n']} ({(adj + ' ' + sana).strip()})"
            if nrm(uusi) in nimet:
                continue
            nimet.add(nrm(uusi))
            r["a"] = [r["n"], *r["a"]]
            r["n"] = uusi
        valmis += [r for r in omat if omat.index(r) == 0 or "(" in r["n"]]
    for r in valmis:
        r["s"] = round(max(r["s"], 0.1), 1)
        r["t"] = sorted(r["t"])
        del r["tyyppi"], r["maat"]
    return valmis


def kysymykset(rivit):
    K = []

    def sopivat(tagit):
        return [r for r in rivit if all(set(g) & set(r["t"]) for g in tagit)]

    def lisaa(kid, teksti, paikka, tagit, raja=30, **muu):
        n = len(sopivat(tagit))
        if n >= raja:
            K.append({"id": "maat-" + kid, "k": teksti, "l": "maat-artistit", "p": paikka,
                      "e": {"t": tagit}, **muu})

    def runko(a):
        return nrm(a).replace(" ", "-")

    tyypit = (("artisti", "artisti tai yhtye", None, 30), ("yhtye", "yhtye", "yhtye", 35),
              ("naisartisti", "naisartisti", "nainen", 35), ("miesartisti", "miesartisti", "mies", 45))
    for q, adj in MAAT.items():
        for tid, sana, tag, raja in tyypit:
            lisaa(f"{runko(adj)}-{tid}", f"Nimeä {adj} {sana}", "maailma",
                  [[q]] + ([[tag]] if tag else []), raja)
    for ryhma, adj in (("afrikka", "afrikkalainen"), ("aasia", "aasialainen"),
                       ("latam", "latinalaisamerikkalainen"), ("pohjola", "ruotsalainen, norjalainen, tanskalainen tai islantilainen")):
        rid = ryhma if ryhma in ("pohjola", "latam") else runko(adj)
        for tid, sana, tag, raja in tyypit:
            lisaa(f"{rid}-{tid}", f"Nimeä {adj} {sana}", "maailma", [[ryhma]] + ([[tag]] if tag else []), raja)
    for tid, sana, tag, raja in tyypit:
        lisaa(f"suomalainen-{tid}", f"Nimeä suomalainen {sana}", "suomi", [["Q33"]] + ([[tag]] if tag else []), raja)
    # Vuosikymmenet vain yhtyeille: henkilöiden uran alkuvuosi puuttuu liian usein.
    for q, sana, paikka in (("Q145", "brittiyhtye", "maailma"), ("Q30", "yhdysvaltalainen yhtye", "maailma"),
                            ("Q34", "ruotsalainen yhtye", "maailma"), ("Q33", "suomalainen yhtye", "suomi"),
                            ("Q183", "saksalainen yhtye", "maailma"), ("Q16", "kanadalainen yhtye", "maailma"),
                            ("Q408", "australialainen yhtye", "maailma")):
        kaikki = sopivat([[q], ["yhtye"]])
        kattavuus = sum("alku" in r["t"] for r in kaikki) / max(1, len(kaikki))
        print("alkuvuoden kattavuus", sana, round(kattavuus, 2))
        if kattavuus < 0.8:      # Suomessa alkuvuosi puuttuu useimmilta
            continue
        for v in range(1960, 2020, 10):
            lisaa(f"{runko(sana)}-{v}", f"Nimeä {v}-luvulla aloittanut {sana}", paikka,
                  [[q], ["yhtye"], [f"v-{v}"]], 40, **({"vajaa": True} if kattavuus < 0.95 else {}))
    return K


if __name__ == "__main__" and "--haku" not in sys.argv:
    rivit = rakenna()
    K = kysymykset(rivit)
    for r in rivit:
        r["t"] = [t for t in r["t"] if t != "alku"]
    d = {"aihe": "maat",
         "lahteet": ["Wikidata SPARQL (P27, P495, P19/P740, P30, P106, P175, P434, P569, P571, P2031, nimet ja aliakset)",
                     "data/wd-ulkomaiset.json, data/wd-suomalaiset.json", "katalogi.json + HittiSpotin tunnistustilastot (suosio)"],
         "listat": {"maat-artistit": rivit}, "kysymykset": K}
    ULOS.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")))
    print(len(rivit), "riviä,", len(K), "kysymystä,", ULOS.stat().st_size // 1000, "kB")
