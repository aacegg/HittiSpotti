"""r8-uudet: Wikidata-haut (artistien kotipaikat, tv-sarjat). Välimuisti wd.py:ssä."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import wd
wd.UA = "music-quiz-data/1.0"

NIMET = """ OPTIONAL{?p rdfs:label ?fi FILTER(lang(?fi)="fi")} OPTIONAL{?p rdfs:label ?sv FILTER(lang(?sv)="sv")}
 OPTIONAL{?p rdfs:label ?en FILTER(lang(?en)="en")} OPTIONAL{?a rdfs:label ?an FILTER(lang(?an)="en")} }"""
AMMATIT = ["Q177220", "Q639669", "Q488205", "Q2252262", "Q855091", "Q386854"]    # laulaja, muusikko, laulaja-lauluntekijä, räppäri, kitaristi, rumpali
YHTYEET = "VALUES ?t {wd:Q215380 wd:Q5741069 wd:Q56816954 wd:Q216337 wd:Q641066 wd:Q9212979 wd:Q109940}"


def suomi():
    r = []
    for o in AMMATIT:
        r += wd.sparql(f"SELECT ?p ?fi ?sv ?en ?a ?an ?l WHERE {{ ?a wdt:P106 wd:{o}; wdt:P27 wd:Q33; wdt:P19 ?p; wikibase:sitelinks ?l. ?p wdt:P17 wd:Q33." + NIMET)
    return r + wd.sparql(f"SELECT ?p ?fi ?sv ?en ?a ?an ?l WHERE {{ {YHTYEET} ?a wdt:P31 ?t; wdt:P740 ?p; wikibase:sitelinks ?l. ?p wdt:P17 wd:Q33." + NIMET)


def ulkomaat():
    r = []
    for o in AMMATIT[:4]:
        r += wd.sparql(f"SELECT ?p ?fi ?sv ?en ?a ?an ?l ?m WHERE {{ {{ SELECT ?a ?l ?p WHERE {{ ?a wdt:P106 wd:{o}; wikibase:sitelinks ?l. FILTER(?l>=40) ?a wdt:P19 ?p. }} }} ?p wdt:P17 ?m." + NIMET)
    return r + wd.sparql(f"SELECT ?p ?fi ?sv ?en ?a ?an ?l ?m WHERE {{ {YHTYEET} ?a wdt:P31 ?t; wdt:P740 ?p; wikibase:sitelinks ?l. FILTER(?l>=20) ?p wdt:P17 ?m." + NIMET)


def tv():
    r = wd.sparql("""SELECT ?a ?fi ?en ?l WHERE { ?a wdt:P31 wd:Q5398426; wikibase:sitelinks ?l. FILTER(?l>=20)
 OPTIONAL{?a rdfs:label ?fi FILTER(lang(?fi)="fi")} OPTIONAL{?a rdfs:label ?en FILTER(lang(?en)="en")} }""")
    r += wd.sparql("""SELECT ?a ?fi ?en ?l WHERE { VALUES ?t {wd:Q581714 wd:Q117467246 wd:Q63952888 wd:Q15416 wd:Q526877 wd:Q1259759} ?a wdt:P31 ?t; wikibase:sitelinks ?l. FILTER(?l>=12)
 OPTIONAL{?a rdfs:label ?fi FILTER(lang(?fi)="fi")} OPTIONAL{?a rdfs:label ?en FILTER(lang(?en)="en")} }""")
    r += wd.sparql("""SELECT ?a ?fi ?en ?l ?f WHERE { VALUES ?t {wd:Q5398426 wd:Q15416 wd:Q581714 wd:Q526877 wd:Q21188110 wd:Q1259759} ?a wdt:P31 ?t; wdt:P495 wd:Q33; wikibase:sitelinks ?l.
 ?a rdfs:label ?fi FILTER(lang(?fi)="fi") BIND(1 AS ?f) }""")
    return r


if __name__ == "__main__":
    for f in (suomi, tv, ulkomaat):
        r = f()
        print(f.__name__, len(r), r[:2], flush=True)
