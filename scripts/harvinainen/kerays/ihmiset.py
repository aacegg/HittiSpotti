"""Harvinaisimman keruu: ihmiset (edesmenneet, iäkkäät, nuoret, näyttelijät, yhtyeiden jäsenet).

    python3 scripts/harvinainen/kerays/ihmiset.py

Lähteet: data/wd-ulkomaiset.json, data/wd-suomalaiset.json, maat.py:n
Wikidata-haut (välimuistista; nimet, aliakset, ammatit), kerays/maat.json
(suosio) ja Wikidata SPARQL (P569, P570, P26, P463, P527, P175, P358).
Ikä lasketaan päivälle 2026-12-23. Kuolleeksi merkitään vain, jos
Wikidatassa on P570; elossa = ei P570:tä ja syntynyt 1926 tai myöhemmin.
"""
import json, re, sys, time
from collections import defaultdict
from pathlib import Path

HAK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HAK))
sys.path.insert(0, str(HAK / "kerays"))
import wd    # noqa: E402
import maat  # noqa: E402

ULOS = HAK / "data" / "kerays" / "ihmiset.json"
TANAAN = (2026, 12, 23)
nrm, q_ = maat.nrm, maat.q_


def sparql(k):
    ennen = time.time()
    r = wd.sparql(k)
    if time.time() - ennen > 0.5:
        time.sleep(1.0)
    return r


def erissa(idt, runko, era=400):
    out = []
    idt = sorted(set(idt))
    for i in range(0, len(idt), era):
        v = "VALUES ?x { " + " ".join("wd:" + q for q in idt[i:i + era]) + " }"
        out += sparql(runko.replace("{v}", v))
        if i // era % 10 == 0:
            print(f"  {i}/{len(idt)}", flush=True)
    return out


def alaluokat(*juuret):
    out = set(juuret)
    for j in juuret:
        out |= {q_(r["o"]) for r in sparql(f"SELECT ?o WHERE {{ ?o wdt:P279+ wd:{j} }}")}
    return out


def pvm(v):
    m = re.match(r"(\d{4})-(\d\d)-(\d\d)", v)
    return tuple(map(int, m.groups())) if m else None


def main():
    U, S, T, L, M, AMMATIT = maat.hae_kaikki()
    suomalaiset = {r["q"] for r in S}
    perus = {r["q"]: r for r in U + S}
    henkilot = [r["q"] for r in U + S if r["t"] != "yhtye"] + [q for q, v in T.items() if v[1]]
    yhtyeet = {r["q"] for r in U + S if r["t"] == "yhtye"} | {q for q, v in T.items() if not v[1]}

    # Täydennys: pohjalistoilta ja maat.py:n maakohtaisesta täydennyksestä puuttuu
    # tunnettujakin (Justin Timberlake, Gene Simmons), joten haetaan esittävät
    # muusikot ammatin mukaan suoraan (kaikki ammattiarvot).
    print("täydennys ammateittain", flush=True)
    lisat = {}
    ESITTAJAT = ("Q177220 Q639669 Q2252262 Q488205 Q855091 Q386854 Q486748 Q130857 "
                 "Q584301 Q183945 Q2643890 Q2865819 Q15981151 Q1259917").split()
    for o in ESITTAJAT:
        for r in sparql(f"SELECT ?x ?s WHERE {{ ?x p:P106/ps:P106 wd:{o}; wikibase:sitelinks ?s. FILTER(?s>=15) }}"):
            lisat[q_(r["x"])] = int(r["s"])
        # suomalaisilla ei kieliversiorajaa
        for r in sparql(f"SELECT ?x ?s WHERE {{ ?x wdt:P27 wd:Q33; p:P106/ps:P106 wd:{o}; wikibase:sitelinks ?s. FILTER(?s>=1) }}"):
            lisat[q_(r["x"])] = int(r["s"])
    lisat = {q: n for q, n in lisat.items() if q not in perus and q not in T}
    print("  uusia", len(lisat), flush=True)
    uudet_tiedot = defaultdict(lambda: defaultdict(set))
    for r in erissa(lisat, """SELECT ?x ?k ?v WHERE { {v}
            { ?x rdfs:label ?v. FILTER(lang(?v) IN ("fi","mul","en")) BIND(lang(?v) AS ?k) }
            UNION { ?x skos:altLabel ?v. FILTER(lang(?v)="en") BIND("ea" AS ?k) }
            UNION { ?x wdt:P31 wd:Q5; wdt:P21 ?v. BIND("sp" AS ?k) }
            UNION { ?x wdt:P27 ?v. BIND("m" AS ?k) }
            UNION { ?x wdt:P31 ?v. BIND("p31" AS ?k) } }"""):
        uudet_tiedot[q_(r["x"])][r["k"]].add(r["v"])
    for q, sl in lisat.items():
        d = uudet_tiedot[q]
        if "http://www.wikidata.org/entity/Q5" not in d.get("p31", ()):
            continue
        for k in ("fi", "mul", "en"):
            if d.get(k):
                L[q][k] |= d[k]
        L[q]["en"] |= d.get("ea", set()) if not d.get("en") else set()
        sp = {q_(x) for x in d.get("sp", ())}
        t = "nainen" if sp & {"Q6581072", "Q1052281"} else "mies" if sp & {"Q6581097", "Q2449503"} else "henkilo"
        nimi = next((sorted(d[k])[0] for k in ("fi", "mul", "en") if d.get(k)), None)
        if not nimi:
            continue
        perus[q] = {"q": q, "n": nimi, "s": sl, "t": t, "uusi": True}
        henkilot.append(q)
        if "http://www.wikidata.org/entity/Q33" in d.get("m", ()):
            suomalaiset.add(q)

    LAULAJA = alaluokat("Q177220", "Q2252262")
    NAYTTELIJA = alaluokat("Q33999")
    MUUSIKKO = AMMATIT | LAULAJA

    print("päivämäärät", flush=True)
    D = defaultdict(lambda: defaultdict(set))
    for r in erissa(henkilot, """SELECT ?x ?p ?v WHERE { {v}
            VALUES ?p { wdt:P569 wdt:P570 wdt:P26 wdt:P463 } ?x ?p ?v }"""):
        p = q_(r["p"])
        D[q_(r["x"])][p].add(r["v"] if p in ("P569", "P570") else q_(r["v"]))

    # Kaikki ammatit (myös normaaliarvoiset): wdt: antaa vain ensisijaisen, jolloin
    # esim. Justin Timberlake olisi pelkkä näyttelijä.
    print("ammatit", flush=True)
    for r in erissa(henkilot, """SELECT ?x ?v WHERE { {v} ?x p:P106 ?st. ?st ps:P106 ?v.
            FILTER NOT EXISTS { ?st wikibase:rank wikibase:DeprecatedRank } }"""):
        L[q_(r["x"])]["o"].add(q_(r["v"]))

    print("yhtyeet", flush=True)
    kohteet = {g for d in D.values() for g in d.get("P463", ())}
    ryhmat = {q_(r["x"]) for r in erissa([g for g in kohteet if g.startswith("Q")],
              "SELECT DISTINCT ?x WHERE { {v} ?x wdt:P31/wdt:P279* wd:Q215380 }", 300)}
    jasenyys = defaultdict(set)
    for q, d in D.items():
        jasenyys[q] |= d.get("P463", set()) & ryhmat
    hs = set(henkilot)
    for r in erissa(yhtyeet | ryhmat, "SELECT ?x ?m WHERE { {v} ?x wdt:P527 ?m }"):
        if q_(r["m"]) in hs:
            jasenyys[q_(r["m"])].add(q_(r["x"]))
    jasenet = [q for q in henkilot if jasenyys.get(q)]

    print("soololevytykset", len(jasenet), flush=True)
    TYYPIT = {"Q482994", "Q208569", "Q134556", "Q169930", "Q7366", "Q105543609"}
    soolo = {q_(r["x"]) for r in erissa(jasenet, "SELECT DISTINCT ?x ?t WHERE { {v} ?w wdt:P175 ?x. ?w wdt:P31 ?t }", 200)
             if q_(r["t"]) in TYYPIT}
    soolo |= {q_(r["x"]) for r in erissa(jasenet, "SELECT ?x WHERE { {v} ?x wdt:P358 ?disko }", 400)}

    # ------------------------------------------------ nimet ja suosio
    mrivit = json.loads((HAK / "data" / "kerays" / "maat.json").read_text())["listat"]["maat-artistit"]
    nimella = defaultdict(list)
    for r in mrivit:
        nimella[nrm(re.sub(r"\s*\([^)]*\)$", "", r["n"]))].append(r)

    def yksi(d, k):
        v = sorted(d.get(k, ()), key=lambda x: (len(x), x))
        return v[0] if v else None

    def nimi_(q):
        if q in perus:
            return re.sub(r"\s*\([^)]*\)$", "", perus[q]["n"]).strip()
        d = L.get(q, {})
        return yksi(d, "fi") or yksi(d, "mul") or yksi(d, "en") or yksi(d, "sv")

    def paino(q):
        return perus[q]["s"] if q in perus else T[q][0]

    nimet = {}
    for q in henkilot:
        n = nimi_(q)
        if n and not maat.latina(n):
            n = yksi(L.get(q, {}), "en")
        if n and nrm(n) and maat.latina(n):
            nimet[q] = maat.NIMET.get(n, n)
    samat = defaultdict(list)
    for q, n in nimet.items():
        samat[nrm(n)].append(q)

    tiedot = {}
    for avain, qt in samat.items():
        qt.sort(key=lambda q: -paino(q))
        ehdokkaat = [r for r in nimella.get(avain, []) if "yhtye" not in r["t"]]
        ehdokkaat.sort(key=lambda r: -r["s"])
        for q in qt:
            suku = perus[q]["t"] if q in perus else None
            fi = q in suomalaiset
            sopivat = [r for r in ehdokkaat if ("Q33" in r["t"]) == fi and (not suku or suku in r["t"])] \
                or [r for r in ehdokkaat if ("Q33" in r["t"]) == fi]
            if sopivat:
                r = sopivat[0]
                ehdokkaat.remove(r)
                s, a = r["s"], r["a"]
                sp = "nainen" if "nainen" in r["t"] else "mies" if "mies" in r["t"] else None
            else:
                s = max(paino(q), 1) * (0.8 if paino(q) >= 50 else 0.3)
                a, sp = sorted(L.get(q, {}).get("en", set())), suku
            if q == "Q16990155":   # iskelmälaulaja Robin: maat.json antaa hänelle Packalenin suosion
                s, a = 3, ["Esa Simonen"]
            tiedot[q] = (nimet[q], a, s, sp)

    # ------------------------------------------------ tagit
    musat = {q for q in tiedot if L.get(q, {}).get("o", set()) & MUUSIKKO}
    rivit = {}
    for q in musat:
        n, a, s, sp = tiedot[q]
        if n in EI_MUUSIKKOJA:
            continue
        o = L[q]["o"]
        d = D.get(q, {})
        t = {"suomi" if q in suomalaiset else "ulk"}
        if sp in ("mies", "nainen"):
            t.add(sp)
        if o & LAULAJA:
            t.add("laulaja")
        if o & NAYTTELIJA:
            t.add("nayttelija")
        syn = [x for x in map(pvm, d.get("P569", ())) if x]
        syn = min(syn) if syn else None
        if d.get("P570"):
            t.add("kuollut")
            vv = [x[0] for x in map(pvm, d["P570"]) if x]
            if vv:
                t.add(f"k-{max(vv) // 10 * 10}")
        elif syn and syn[0] >= 1926:
            t.add("elossa")
            ika = TANAAN[0] - syn[0] - ((syn[1], syn[2]) > TANAAN[1:])
            if ika > 70:
                t.add("yli70")
            if ika >= 80:
                t.add("yli80")
            if ika < 30:
                t.add("alle30")
        if jasenyys.get(q):
            t.add("yhtyeessa")
            if q in soolo:
                t.add("soolo")
        if set(d.get("P26", ())) & musat:
            t.add("puoliso")
        if perus.get(q, {}).get("uusi"):
            # sivuammattina musiikki (kirjailija, poliitikko...): suosio alas
            if len(o & MUUSIKKO) / len(o) < 0.34:
                s *= 0.2
        rivit[q] = {"n": n, "a": [x for x in a if maat.latina(x)], "s": round(s, 1), "t": sorted(t)}

    def lista(ehto):
        v = sorted((r for r in rivit.values() if ehto(set(r["t"]))), key=lambda r: (-r["s"], r["n"]))
        # Samannimiset yhdistetään (tagit yhteen), ettei nimi toistu
        out = {}
        for r in v:
            k = nrm(r["n"])
            if k not in out:
                out[k] = dict(r)
            else:
                out[k]["t"] = sorted(set(out[k]["t"]) | set(r["t"]))
        return list(out.values())

    listat = {
        "ihmiset-kuolleet": lista(lambda t: "kuollut" in t),
        "ihmiset-idat": lista(lambda t: t & {"yli70", "alle30"}),
        "ihmiset-nayttelijat": lista(lambda t: {"laulaja", "nayttelija"} <= t),
        "ihmiset-yhtyelaiset": lista(lambda t: "yhtyeessa" in t),
        "ihmiset-puolisot": lista(lambda t: "puoliso" in t),
    }

    for lid, korjaukset in KARKI.items():
        for r in listat["ihmiset-" + lid]:
            if r["n"] in korjaukset:
                r["s"] = korjaukset[r["n"]]
        listat["ihmiset-" + lid].sort(key=lambda r: (-r["s"], r["n"]))

    K = []
    def k(id_, teksti, l, *tagit, paikka="maailma", vajaa=False):
        q = {"id": "ihmiset-" + id_, "k": teksti, "l": "ihmiset-" + l, "p": paikka}
        if tagit:
            q["e"] = {"t": [[x] for x in tagit]}
        if vajaa:
            q["vajaa"] = True
        K.append(q)

    k("kuollut-muusikko", "Nimeä edesmennyt laulaja tai muusikko", "kuolleet")
    k("kuollut-suomalainen", "Nimeä edesmennyt suomalainen laulaja tai muusikko", "kuolleet", "suomi", paikka="suomi")
    k("kuollut-ulkomainen-nainen", "Nimeä edesmennyt ulkomainen naislaulaja", "kuolleet", "ulk", "nainen", "laulaja")
    k("kuollut-2010", "Nimeä 2010-luvulla kuollut muusikko", "kuolleet", "k-2010")
    k("kuollut-2020", "Nimeä 2020-luvulla kuollut muusikko", "kuolleet", "k-2020")
    k("yli70", "Nimeä yli 70-vuotias elossa oleva artisti", "idat", "yli70")
    k("yli80", "Nimeä vähintään 80-vuotias elossa oleva artisti", "idat", "yli80")
    k("yli70-suomi", "Nimeä yli 70-vuotias elossa oleva suomalainen artisti", "idat", "yli70", "suomi", paikka="suomi")
    k("alle30", "Nimeä alle 30-vuotias artisti", "idat", "alle30", vajaa=True)
    k("alle30-suomi", "Nimeä alle 30-vuotias suomalainen artisti", "idat", "alle30", "suomi", paikka="suomi", vajaa=True)
    k("nayttelija", "Nimeä laulaja, joka on myös näyttelijä", "nayttelijat")
    k("nayttelija-suomi", "Nimeä suomalainen laulaja, joka on myös näyttelijä", "nayttelijat", "suomi", paikka="suomi")
    k("soolo", "Nimeä yhtyeen jäsen, joka on tehnyt myös soolouran", "yhtyelaiset", "soolo", vajaa=True)
    k("laulaja-yhtyeessa", "Nimeä laulaja, joka on ollut yhtyeessä", "yhtyelaiset", "laulaja", vajaa=True)
    k("yhtyeessa-suomi", "Nimeä suomalainen muusikko, joka soittaa tai on soittanut yhtyeessä", "yhtyelaiset", "suomi", paikka="suomi", vajaa=True)
    k("puoliso", "Nimeä muusikko, jonka puoliso tai entinen puoliso on myös muusikko", "puolisot", vajaa=True)

    tulos = {"aihe": "ihmiset",
             "lahteet": ["Wikidata SPARQL (P569, P570, P106, P26, P463, P527, P175, P358)",
                         "data/wd-ulkomaiset.json, data/wd-suomalaiset.json", "kerays/maat.json (suosio)"],
             "listat": listat, "kysymykset": K}
    ULOS.write_text(json.dumps(tulos, ensure_ascii=False, separators=(",", ":")))
    print("kirjoitettu", ULOS, {a: len(b) for a, b in listat.items()})


# Wikidata antaa sivuammattina musiikin, mutta pelaaja ei pidä muusikkona.
EI_MUUSIKKOJA = {"Benjamin Franklin", "Ursula K. Le Guin", "Imelda Marcos"}

# Käsin korjattu suosio listoittain (mitä suomalainen keksii ensimmäisenä).
KARKI = {
    "kuolleet": {
        "Freddie Mercury": 300, "John Lennon": 280, "Whitney Houston": 230, "Prince": 200, "David Bowie": 230,
        "Amy Winehouse": 220, "George Michael": 190, "Kurt Cobain": 230, "Tina Turner": 180,
        "Ozzy Osbourne": 180, "Vesa-Matti Loiri": 200, "Juice Leskinen": 190, "Irwin Goodman": 180,
        "Kari Tapio": 170, "Olavi Virta": 160, "Tapio Rautavaara": 140, "Rauli Badding Somerjoki": 130,
        "Kirka": 130, "Juha Vainio": 110, "Olli Lindholm": 120, "Topi Sorsakoski": 90, "Jean Sibelius": 90,
        "Gene Simmons": 90, "Laila Kinnunen": 70, "Aki Sirkesalo": 70, "Pave Maijanen": 70, "Robin": 3, "Marilyn Monroe": 60, "Ludwig van Beethoven": 60, "Antonio Vivaldi": 40,
    },
    "idat": {
        "Paul McCartney": 300, "Mick Jagger": 270, "Elton John": 260, "Bob Dylan": 200, "Cher": 190,
        "Ringo Starr": 180, "Bruce Springsteen": 170, "Katri Helena": 170, "Stevie Wonder": 140,
        "Danny": 130, "Paula Koivuniemi": 130, "Frederik": 100,
        "Billie Eilish": 250, "Olivia Rodrigo": 110, "Shawn Mendes": 100, "Zara Larsson": 130,
        "Robin Packalen": 200, "Turisti": 120, "Averagekidluke": 80, "Lauri Haav": 80,
        "Pepe Willberg": 50, "Sylvester Stallone": 20, "Eino Grön": 50, "Pirkka-Pekka Petelius": 30,
    },
    "nayttelijat": {
        "Vesa-Matti Loiri": 220, "Samuli Edelmann": 170, "Jennifer Lopez": 220, "Elvis Presley": 250,
        "Cher": 220, "Lady Gaga": 250, "Volodymyr Zelenskyi": 5, "Will Smith": 180, "Justin Timberlake": 180,
    },
    "yhtyelaiset": {
        "Freddie Mercury": 340, "John Lennon": 300, "Paul McCartney": 300, "Ozzy Osbourne": 230,
        "Phil Collins": 200, "Sting": 200, "Harry Styles": 220, "Beyoncé": 230, "Robbie Williams": 200,
        "Tarja Turunen": 160, "Ville Valo": 150, "Lauri Ylönen": 130, "Toni Wirtanen": 120,
        "Jonne Aaron": 90, "Olli Lindholm": 100, "Elvis Presley": 60, "Madonna": 100, "Britney Spears": 30,
        "Katri Helena": 30, "Louis Armstrong": 40, "Kurt Cobain": 260, "Mick Jagger": 280, "Bono": 220,
        "Dave Grohl": 150, "James Hetfield": 100, "Martti Syrjä": 80, "Michael Monroe": 70,
        "Marko Hietala": 60, "Gene Simmons": 90, "Axl Rose": 110, "Steven Tyler": 80, "Chris Martin": 110,
        "Noel Gallagher": 50, "Ismo Alanko": 60, "Pate Mustajärvi": 80, "A. W. Yrjänä": 30, "Volodymyr Zelenskyi": 1,
    },
    "puolisot": {},
}

if __name__ == "__main__":
    main()
