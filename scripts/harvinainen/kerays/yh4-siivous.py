"""Eilen säännöillä lisättyjen rivien siivous -> data/korjaukset/yh4-siivous.json.
1) kerays/yh4-ryhmat.py  (kopioi biisit ryhmiin sen sanan mukaan, joka toi ne kysymykseen)
2) python3 kerays/yh4-siivous.py [nayta]
Säännöt: kerays/yh4-vaarat-sanat.txt ("kysymys: sana sana/kieli sana:/nimi-regex/ sana!:/poikkeus-regex/ /koko nimen regex/")."""
import json, pickle, re, sys
from collections import defaultdict
from pathlib import Path
J = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(J))
from nimet import nrm
U = pickle.load(open(J / "valimuisti/yh4/ryhmat.pkl", "rb"))
S = defaultdict(lambda: ([], []))      # kysymys -> (sanat, nimiregexit)
for r in (J / "kerays/yh4-vaarat-sanat.txt").read_text().split("\n"):
    m = re.match(r"([a-z0-9-]+): ?(.*)$", r)
    if not m: continue
    for ehto, rx, sana in re.findall(r"(\S+?!?:)?/((?:[^/\\]|\\.)+?)/(?= |$)|(\S+)", m[2]):
        if ehto == "0:": S[m[1]][1].append((re.compile(rx), True))
        elif rx and ehto: w, _, k = ehto.rstrip(":!").partition("/"); S[m[1]][0].append((w, k or None, re.compile(rx), "!" in ehto))
        elif rx: S[m[1]][1].append((re.compile(rx), False))
        else:
            w, _, k = sana.partition("/")
            S[m[1]][0].append((w.replace("·", " "), k or None, None, False))
KAYT = set()
def pahat(kid, n, o):
    sanat, nimet = S[kid]
    n1 = re.sub("[’‘`´ʼ]", "'", n)
    for r, tyhja in nimet:
        if not (tyhja and o) and r.search(n1): KAYT.add((kid, r.pattern)); return r.pattern[:30]
    if not o: return None
    syyt = []
    yksi = len(re.sub(r"\(.*", "", n).split()) == 1      # yhden sanan nimestä kieltä ei tunnista: Stan, Ben, Salama
    for w, k in o:
        s = next((x for x in sanat if x[0] == w and (not x[1] or x[1] == k) and (not x[2] or bool(x[2].search(n1)) != x[3]) and not (yksi and x[1])), None)
        if not s: return None
        KAYT.add((kid, s[0], s[1])); syyt.append(w)
    return "+".join(sorted(syyt))
RAK = re.compile(r"(?<!ush)(?<!\bd)(?<!\bv)(?<!big)room|huone|talo\b|talo[a-z]|disc?o|studio|kaup|mökk|saun|bungalow|mök|torni\b|koulu|baari|hotelli|steps|kellari|tehta|linna|kuontal", re.I)
def tee():
    pois, tagi, loki = defaultdict(set), defaultdict(lambda: defaultdict(set)), defaultdict(list)
    for kid, d in U.items():
        for n, p, o in sorted(d["r"], key=lambda x: -x[1]):
            syy = pahat(kid, n, o)
            if not syy and kid == "r8-biisi-rakennus" and not o:
                ydin = re.sub(r"[(\[].*", "", n)
                if not RAK.search(ydin) or re.search(r"Alatalo|Tornio|Headroom", ydin): syy = "vain sulkeissa"
            if not syy: continue
            loki[kid].append((n, syy))
            if d["t"]: tagi[d["l"]][n].update(d["t"])
            else: pois[d["l"]].add(n)
    return pois, tagi, loki
if __name__ == "__main__":
    pois, tagi, loki = tee()
    muut = J / "valimuisti/yh4/muut.json"
    d = json.loads(muut.read_text()) if muut.exists() else {}
    ulos = {"pois": {l: sorted(x) for l, x in pois.items()}, "tagi_pois": {l: {n: sorted(t) for n, t in x.items()} for l, x in tagi.items()}}
    for l, x in d.get("pois", {}).items(): ulos["pois"][l] = sorted({*ulos["pois"].get(l, []), *x})
    for l, x in d.get("tagi_pois", {}).items():
        for n, t in x.items(): ulos["tagi_pois"].setdefault(l, {})[n] = sorted({*ulos["tagi_pois"].get(l, {}).get(n, []), *t})
    vaarat = {l: {nrm(n) for n in x} for l, x in pois.items()}
    if d.get("lisaa"):      # puolikas ei saa olla itse väärä vastaus
        ulos["lisaa"] = {l: [y for y in x if nrm(y["n"]) not in vaarat.get(l, ())] for l, x in d["lisaa"].items()}
    for tiedosto in ("karki.json",):        # kohta 3
        kk = J / "valimuisti/yh4" / tiedosto
        if kk.exists():
            e = json.loads(kk.read_text())
            for l, x in e.get("pois", {}).items(): ulos["pois"][l] = sorted({*ulos["pois"].get(l, []), *x})
            for l, x in e.get("tagi_pois", {}).items():
                for n, t in x.items(): ulos["tagi_pois"].setdefault(l, {})[n] = sorted({*ulos["tagi_pois"].get(l, {}).get(n, []), *t})
            ulos["suosio"] = e.get("suosio", {})
    t = J / "valimuisti/yh4/tulos.json"
    t.write_text(json.dumps(ulos, ensure_ascii=False, indent=0)); json.loads(t.read_text()); t.replace(J / "data/korjaukset/yh4-siivous.json")
    print("pois", sum(map(len, ulos["pois"].values())), "tagi_pois", sum(map(len, ulos["tagi_pois"].values())), "väärät yht", sum(map(len, loki.values())))
    kaikki = {(k, s[0], s[1]) for k, x in S.items() for s in x[0]} | {(k, r.pattern) for k, x in S.items() for r, _ in x[1]}
    if "nayta" in sys.argv:
        for k, x in loki.items(): print(f"## {k} {len(x)}/{len(U[k]['r'])}: " + "; ".join(n[:34] for n, s in x[:14]))
        print("KÄYTTÄMÄTTÄ:", " ".join(f"{x[0]}:{x[1]}" + (f"/{x[2]}" if len(x) > 2 and x[2] else "") for x in sorted(kaikki - KAYT, key=str)))
        print("TUNTEMATON KYSYMYS:", set(S) - set(U))
