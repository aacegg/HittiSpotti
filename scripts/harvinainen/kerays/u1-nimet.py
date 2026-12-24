#!/usr/bin/env python3
"""Nimeen perustuvat kysymykset kattaviksi pelin omista listoista.

"Nimeä biisi, jonka nimessä on X" ja "artisti, jonka nimessä on ja tai and":
jokainen pelin muilla listoilla oleva biisi tai artisti, jonka nimi täyttää
ehdon, lisätään (esim. duo J&J oli suomalaisten listalla mutta ei ja/and-
listalla). Suosio tulee samantuttuisista vastauksista, jotka ovat molemmilla
listoilla. Ehdot: t1-biisinimet.py (SANAT) ja alla (ARTISTIT).
Kirjoittaa data/korjaukset/u1-nimet.json. Lukee kopion valimuisti/peli2."""
import json, re, bisect
from pathlib import Path
T = Path(__file__).resolve().parent
P = T.parent / "valimuisti/peli2"
src = (T / "t3-ihmiset.py").read_text().replace('OMA = "t3-ihmiset"', 'OMA = "u1-nimet"')
t3 = {"__name__": "t3", "__file__": str(T / "t3-ihmiset.py")}
exec(compile(src, "t3", "exec"), t3)
raaka, nrm = t3["raaka"], t3["nrm"]
t1 = (T / "t1-biisinimet.py").read_text()
ns = {"__file__": str(T / "t1-biisinimet.py"), "re": re, "json": json, "Path": Path, "nrm": nrm, "the": lambda s: re.sub(r"^the ", "", s)}
exec("W = lambda s: rf'(?<![a-z0-9])(?:{s})(?![a-z0-9])'\n" + t1[t1.index("SANAT = {"):t1.index("RE = {q:")], ns)
KJ = json.loads((P / "kysymykset.json").read_text())
Q = {q["id"]: q for q in KJ["kysymykset"]}

_l = {}
def lista(l):
    """Pelin lista: normalisoitu nimi -> [nimi, suosio, tagit]."""
    if l not in _l:
        d = {}
        for f in sorted((P / l).glob("*.json")) or [P / f"{l}.json"]:
            for r in json.loads(f.read_text()): d.setdefault(nrm(r[2]), [r[2], r[3], set((r[4] or "").split())])
        _l[l] = d
    return _l[l]

sanoja = lambda n: len(re.sub(r"[&+]", " ", n).split())
suomi = lambda l, r: l == "suomalaiset" or "suomi" in r[2]
yhtye = lambda r: "yhtye" in r[2]
A = ["suomalaiset", "artnimi-artistit", "maat-artistit", "yhtye-kaikki"]
S = ["suomalaiset"]
ARTISTIT = {
 "r8-artisti-ja": (A, lambda n, r: re.search(r"\S (ja|and|&) \S|\b\w&\w\b", n, re.I)),
 "r8-artisti-boy-girl": (A, lambda n, r: re.search(r"\b(boys?|girls?|boyz|girlz|poika|pojat|poikaa|tytto|tytot)\b", nrm(n))),
 "r8-artisti-dj-mc-lil": (A, lambda n, r: re.match(r"(dj|mc|lil) ", nrm(n))),
 "r8-artisti-nen": (S, lambda n, r: not yhtye(r) and re.fullmatch(r"[^&]+ \S+nen", n)),
 "r8-artisti-aeoe": (S, lambda n, r: re.search(r"[äöÄÖ]", n)),
 "r8-yhtye-kaksi-sanaa": (S, lambda n, r: yhtye(r) and sanoja(n) == 2 and not re.search(r"[&+]| ja ", n)),
 "r8-yhtye-kolme-sanaa": (["yhtye-kaikki"] + A, lambda n, r: yhtye(r) and sanoja(n) >= 3),
}
SIIVO = re.compile(r"[\[\]]|yhtye\)$|\((?:feat|ft|with|live|remaster|remix|radio|single|album|acoustic|version|instrumental|demo|mono|stereo)|"
                   r" - .*(?:remaster|live|mix|version|edit)|\bkaraoke\b|\btake \d|overdub|studio\)|documentary|n\W*i\W*g\W*g|\bfagg?ot", re.I)

sanat = lambda n: set(re.findall(r"[^\W\d_]+", n.lower().replace("'", "").replace("’", "")))
def kieli(lahde, r):
    """Biisin kieliryhmä lähdelistasta: suomalaisen artistin biisi tai ulkomainen."""
    if lahde == "hitit-biisit": return "fi" if "suomi" in r[2] else "ulk"
    return "fi" if lahde == "perinne-biisit-fi" or lahde.startswith("biisit-") else "ulk"
VAIN = {"nimet-mina": "fi", "nimet-sina": "fi", "nimet-me": "ulk"}

def sanasto(i, saanto):
    """Sanat, joilla kysymyksessä jo hyväksytyt biisit täyttävät ehdon, kielittäin.
    Ilman tätä "yö" osuisi sanaan youth ja "ranta" sanaan parantaa."""
    q, x = Q[i], re.compile(saanto)
    tagit = [g[0] for g in q["e"].get("t", [])]
    laskuri = {"fi": {}, "ulk": {}}
    FI, ULK = lista("perinne-biisit-fi"), lista("perinne-biisit-ulk")
    for k, r in lista(q["l"]).items():
        if not all(t in r[2] for t in tagit): continue
        for ryhma, L in (("fi", FI), ("ulk", ULK)):
            if k in L and not (ryhma == "fi" and k in ULK):
                for w in sanat(r[0]):
                    if len(w) > 1 and x.search(nrm(w)): laskuri[ryhma][w] = laskuri[ryhma].get(w, 0) + 1
    return {g: {w for w, n in d.items() if n >= 2} for g, d in laskuri.items()}

def main():
    biisit = ["hitit-biisit", "perinne-biisit-fi", "perinne-biisit-ulk"] + sorted({q["l"] for i, q in Q.items() if re.match(r"(biisit|bm|tutut)-", i)})
    tyot = []
    for i, s in ns["SANAT"].items():
        if i in Q:
            v = sanasto(i, s)
            tyot.append((i, biisit, lambda n, r, lahde, v=v, vain=VAIN.get(i): (vain or kieli(lahde, r)) == kieli(lahde, r) and sanat(n) & v[kieli(lahde, r)]))
    tyot += [(i, l, lambda n, r, lahde, f=f: f(n, r)) for i, (l, f) in ARTISTIT.items() if i in Q]
    lisaa, luvut, maara = {}, {}, {}
    for i, lahteet, ehto in tyot:
        l, tagit = Q[i]["l"], [g[0] for g in Q[i]["e"].get("t", [])]
        if l not in luvut: luvut[l] = raaka(l)
        R = luvut[l]
        for lahde in lahteet:
            L = lista(lahde)
            yht = None
            for k, r in L.items():
                n = r[0]
                if len(k) < 2 or len(n) > 70 or SIIVO.search(n) or not ehto(n, r, lahde): continue
                if k in R and all(t in R[k][2] for t in tagit): continue
                o = lisaa.setdefault(l, {}).setdefault(k, {"n": R[k][0] if k in R else n, "t": set(), "s": 0})
                if tagit and i not in maara.get((l, k), ()): o["t"] |= set(tagit)
                maara.setdefault((l, k), set()).add(i)
                if k not in R:
                    if yht is None: yht = sorted((L[x][1], R[x][1]) for x in R if x in L); py = [y[0] for y in yht]
                    if yht:
                        j = bisect.bisect_left(py, r[1]); ikk = sorted(y[1] for y in yht[max(0, j - 4):j + 4])
                        # vain lisäys: mediaania hieman alemmas, ettei tarkistettu järjestys sotkeudu
                        o["s"] = max(o["s"], ikk[len(ikk) // 3])
    ulos, kpl = {"lisaa": {}}, {}
    for l, d in lisaa.items():
        pohja = min(v[1] for v in luvut[l].values())
        for k, o in d.items():
            x = {"n": o["n"]}
            if o["t"]: x["t"] = sorted(o["t"])
            if k not in luvut[l]: x["s"] = float(f"{max(o['s'], pohja):.7g}")
            ulos["lisaa"].setdefault(l, []).append(x)
            for i in maara[(l, k)]: kpl[i] = kpl.get(i, 0) + 1
    # Käsin: duo J&J (pelaajan ilmoitus)
    ulos["lisaa"].setdefault("suomi-artistit", []).append({"n": "J&J", "t": ["duo", "yhtye"], "sijalle": 2500})
    (T.parent / "data/korjaukset/u1-nimet.json").write_text(json.dumps(ulos, ensure_ascii=False, indent=0))
    print(sum(len(v) for v in ulos["lisaa"].values()), sorted(kpl.items(), key=lambda x: -x[1]))
    import random; random.seed(3)
    for i in ("nimet-love", "nimet-yo", "nimet-tie", "nimet-raha", "nimet-perhe", "r8-biisi-vesi", "s8-biisi-ranta", "r8-artisti-ja", "r8-artisti-nen", "r8-yhtye-kolme-sanaa", "r8-artisti-boy-girl", "r8-artisti-aeoe"):
        x = [lisaa[l][k]["n"] for (l, k), s in maara.items() if i in s]; print(i, "|", "; ".join(random.sample(x, min(14, len(x)))))
main()
