"""YL5: pelaajana testaus (sana- ja aihekysymykset). Lukee yl5-pelaajana-saannot.txt ja kirjoittaa
data/korjaukset/yl5-pelaajana.json ja kerays/yl5-pelaajana-jarjestys.txt.
Rivit: @kysymys-id | + Nimi | sija | alias;alias | tagit   (lisää)
  = Nimi | alias;alias  (alias, omat rivit jäävät)    > Nimi | a;b  (a ja b omina riveinä pois, aliaksiksi)
  - Nimi  (pois)    ^ sija Nimi; sija Nimi  (kärkijärjestys, vain ylöspäin; _ myös alas)    T uusi teksti    # huomio tiedostoon yl5-huomiot.txt"""
import json, sys
from pathlib import Path
J = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(J))
from nimet import nrm
P = J / "valimuisti/peli2"
kk = json.loads((P / "kysymykset.json").read_text())
KY = {q["id"]: q for q in kk["kysymykset"]}
muisti = {}
def lista(l):
    if l not in muisti:
        r = []
        if l in kk["jaetut"]:
            for f in (P / l).glob("*.json"): r += json.loads(f.read_text())
        else: r = json.loads((P / f"{l}.json").read_text())
        m = {}
        for a, i, n, p, t in r: m.setdefault(n, [p, t, set()])[2].add(a)
        muisti[l] = dict(sorted(m.items(), key=lambda x: -x[1][0]))
    return muisti[l]
def kay(v, q):
    e = q["e"]; n = nrm(v[0]); t = v[1][1].split()
    if any(not set(g) & set(t) for g in e.get("t", [])): return False
    return not (e.get("a") and not n.removeprefix("the ").startswith(e["a"]) and not n.startswith(e["a"])) and e.get("s", "") in n
D = {k: {} for k in ("lisaa", "alias", "suosio", "pois")}; D["teksti"] = {}
JARJ, RIVIT, HUOM, q, virhe = {}, {}, [], None, 0
osat = lambda s: [x.strip() for x in s.split(";") if x.strip()]
def nimi(n):
    global virhe
    L = lista(q["l"])
    if n in L: return n
    for x in L:
        if nrm(x) == nrm(n): return x
    if any(nrm(x["n"]) == nrm(n) for x in D["lisaa"].get(q["l"], [])): return n
    kohde = [x for x, v in L.items() if nrm(n) in v[2]]
    if len(kohde) != 1 or c != "^": print("PUUTTUU", q["id"], n, "| aliaksena:", kohde[:3]); virhe += 1
    return kohde[0] if kohde else None
for rivi in (J / "kerays/yl5-pelaajana-saannot.txt").read_text().split("\n"):
    rivi = rivi.strip()
    if not rivi: continue
    c, s = rivi[0], rivi[1:].strip()
    if c == "@":
        q = KY[s]; continue
    l = q["l"]; o = [x.strip() for x in s.split("|")]
    if c == "+":
        if nrm(o[0]) in map(nrm, lista(l)): print("JO", q["id"], o[0])
        x = {"n": o[0]}
        if len(o) > 1 and o[1]:
            omat = [v for v in lista(l).items() if kay(v, q)]
            i = min(int(o[1]), len(omat)) - 1
            x["s"] = omat[i][1][0] * 0.9999      # sija tässä kysymyksessä, ei koko listalla
        if len(o) > 2 and o[2]: x["a"] = osat(o[2])
        t = {t for g in q["e"].get("t", []) for t in g[:1]} | set(o[3].split() if len(o) > 3 else [])
        if t: x["t"] = sorted(t)
        D["lisaa"].setdefault(l, []).append(x)
    elif c in "=>":
        n = nimi(o[0])
        if n:
            D["alias"].setdefault(l, {}).setdefault(n, []).extend(osat(o[1]))
            if c == ">":
                for a in osat(o[1]):
                    for x in lista(l):
                        if nrm(x) == nrm(a) and x != n:
                            D["pois"].setdefault(l, []).append(x)
                            D["alias"][l][n] += [y for y in lista(l)[x][2] if y != nrm(x)]
    elif c == "-":
        for a in osat(s):
            n = nimi(a)
            if n: D["pois"].setdefault(l, []).append(n)
    elif c in "^_":
        for a in osat(s):
            i, n = a.split(" ", 1); n = nimi(n)
            nyt = [x for x, v in lista(l).items() if kay((x, v), q)]
            if n and c == "^" and n in nyt and nyt.index(n) + 1 <= int(i): print("ON JO", nyt.index(n) + 1, a); continue
            if n: JARJ.setdefault(q["id"], []).append((int(i), n))
    elif c == "G":       # G kys,kys: yhteinen järjestys, josta kukin kysymys saa omat vastauksensa
        idt, nimet = s.split(":", 1)
        for i in idt.split(","):
            q2 = KY[i.strip()]; L = lista(q2["l"]); pienet = {nrm(x): x for x in L}
            uudet = {nrm(x["n"]): (x["n"], [0, " ".join(x.get("t", []))]) for x in D["lisaa"].get(q2["l"], [])}
            ulos = []
            for n in osat(nimet):
                v = (pienet[nrm(n)], L[pienet[nrm(n)]]) if nrm(n) in pienet else uudet.get(nrm(n))
                if not v: print("G PUUTTUU", i, n, [x for x, y in L.items() if nrm(n) in y[2]][:2]); continue
                if kay(v, q2) and v[0] not in ulos: ulos.append(v[0])
            RIVIT[i.strip()] = ulos
    elif c == "C":       # C lista | nimi;nimi tai * | sija: kopioi puuttuvat toiselta listalta aliaksineen
        L2 = lista(o[0]); omat = set().union(*(v[2] for v in lista(l).values()))
        omat |= {nrm(x["n"]) for x in D["lisaa"].get(l, [])}
        i = [v[0] for v in lista(l).values()][int(o[2]) - 1]
        for n in (list(L2) if o[1] == "*" else osat(o[1])):
            if n not in L2: print("C PUUTTUU", n); continue
            if L2[n][2] & omat: continue
            D["lisaa"].setdefault(l, []).append({"n": n, "s": i * 0.9999, "a": sorted(L2[n][2] - {nrm(n)})})
    elif c == "T": D["teksti"][q["id"]] = s
    elif c == "#": HUOM.append(f"- {q['id']} ({q['k']}): {s}")
    else: print("?", rivi)
rivit = []
for i, ns in JARJ.items():
    q = KY[i]; pois = set(D["pois"].get(q["l"], [])); uudet = {n for _, n in ns}
    k = [n for n, v in lista(q["l"]).items() if kay((n, v), q) and n not in pois and n not in uudet][:50]
    for s, n in sorted(ns):
        if n not in pois: k.insert(s - 1, n)
    rivit.append(f"{i}: " + "; ".join(k[:max(45, max(s for s, _ in ns))]))
for i, k in RIVIT.items(): rivit.append(f"{i}: " + "; ".join(n for n in k if n not in D["pois"].get(KY[i]["l"], [])))
(J / "kerays/yl5-pelaajana-jarjestys.txt").write_text("\n".join(rivit) + "\n")
D = {k: v for k, v in D.items() if v}
for l in D.get("alias", {}):
    for n in D["alias"][l]: D["alias"][l][n] = sorted(set(D["alias"][l][n]))
(J / "data/korjaukset/yl5-pelaajana.json").write_text(json.dumps(D, ensure_ascii=False, indent=1))
alku = J / "valimuisti/yl5/huomiot-alku.txt"
(J / "kerays/yl5-huomiot.txt").write_text((alku.read_text() if alku.exists() else "") + "\n".join(HUOM) + "\n")
print("lisää", sum(map(len, D.get("lisaa", {}).values())), "alias", sum(len(a) for x in D.get("alias", {}).values() for a in x.values()),
      "pois", sum(map(len, D.get("pois", {}).values())), "järjestysrivejä", len(rivit), "tekstejä", len(D.get("teksti", {})), "virheitä", virhe)
