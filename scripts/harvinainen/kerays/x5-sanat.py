# Sanakysymysten korjaukset: python3 x5-sanat.py -> data/korjaukset/x5-sanat.json
# x5-sanat.txt: "@kysymyslista", "+sija a|alias; b", "=nimi|alias|alias; ...", "-pois; pois"
import json, re, sys, unicodedata
from pathlib import Path
T = Path(__file__).resolve().parent
P = T.parent / "valimuisti/peli2"
def nrm(s): return re.sub(r"[^a-z0-9]+", " ", s.lower().translate(str.maketrans("åäöé", "aaoe"))).strip()
out = {"lisaa": {}, "alias": {}, "suosio": {}, "pois": {}}
L = None
YHD = {}          # (lista, poistettu nimi) -> nimi, johon se yhdistyy
RIVIT = {}
SAILYTA = {'s8-sana-yhd-aani': {'lauluääni', 'pianoääni', 'äänielokuva'}, 's8-sana-yhd-laulu': {'opiskelijalaulu', 'hiihtolaulu', 'lauluopas'}}
def lataa(l):
    p = P / f"{l}.json"
    if p.exists(): return json.loads(p.read_text())
    return [r for f in sorted((P / l).glob("*.json")) for r in json.loads(f.read_text())] if (P / l).is_dir() else []
for rivi in (T / "x5-sanat.txt").read_text().splitlines():
    rivi = rivi.strip()
    if not rivi or rivi[0] == "#": continue
    if rivi[0] == "@":
        L = rivi[1:].strip(); rs = lataa(L); RIVIT[L] = rs
        nimet = {r[2]: r[2] for r in rs}; al = {nrm(r[0]): r[2] for r in rs}; uudet = set()
        if not rs: print("LISTA PUUTTUU", L)
        continue
    if rivi[0] == "+":
        sija, loput = rivi[1:].split(" ", 1)
        for x in loput.split(";"):
            o = [a.strip() for a in x.split("|") if a.strip()]
            if not o or nrm(o[0]) in uudet: continue
            pakko = o[0][0] == '*'      # *nimi: oma vastaus, vaikka olisi nyt toisen alias
            o[0] = o[0].lstrip('*')
            # jokin asu on jo listalla: sama asia, joten kaikki asut samaan vastaukseen
            tuttu = [a for a in o if nrm(a) in al]
            if tuttu and nrm(o[0]) not in al and not pakko:
                n = al[nrm(tuttu[0])]; al[nrm(o[0])] = n
                o = [o[0], *o]
            if nrm(o[0]) in al and not pakko:
                n = al[nrm(o[0])]
                if len(o) > 1: out["alias"].setdefault(L, {}).setdefault(n, []).extend(a for a in o[1:] if al.get(nrm(a), n) == n)
                continue
            uudet.add(nrm(o[0]))
            if not pakko: o = [o[0], *(a for a in o[1:] if nrm(a) not in al)]
            out["lisaa"].setdefault(L, []).append({"n": o[0], "sijalle": int(sija), "a": o[1:], "t": []})
    if rivi[0] == "=":
        for x in rivi[1:].split(";"):
            o = [a.strip() for a in x.split("|") if a.strip()]
            if not o: continue
            if o[0] not in nimet: print("EI NIMI", L, o[0]); continue
            o = [o[0], *(a for a in o[1:] if al.get(nrm(a), o[0]) == o[0] or a in nimet)]
            out["alias"].setdefault(L, {}).setdefault(o[0], []).extend(o[1:])
            # jos alias on oma vastauksensa, se yhdistetään
            for a in o[1:]:
                if a in nimet and a != o[0]: out["pois"].setdefault(L, []).append(a); YHD[L, a] = o[0]
    if rivi[0] == "-":
        for x in rivi[1:].split(";"):
            x = x.strip()
            if x and x not in nimet: print("EI POIS", L, x); continue
            if x in SAILYTA.get(L, ()): continue
            if x: out["pois"].setdefault(L, []).append(x)
# Yhdistetyn vastauksen asut siirtyvät uudelle nimelle.
YHD["s8-sana-hokema", "so so"] = "joo"; YHD["s8-sana-heiluttaa", "tuikku"] = "kynttilä"
for (l, a), n in YHD.items():
    while (l, n) in YHD: n = YHD[l, n]
    A = out["alias"].setdefault(l, {})
    A[n] = list(dict.fromkeys([*A.get(n, []), *A.pop(a, []), a, *(r[0] for r in RIVIT[l] if r[2] == a)]))
for l in out["pois"]: out["pois"][l] = list(dict.fromkeys(out["pois"][l]))
for l in out["alias"]: out["alias"][l] = {n: list(dict.fromkeys(v)) for n, v in out["alias"][l].items()}
(T.parent / "data/korjaukset/x5-sanat.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
print({k: sum(len(v) for v in d.values()) for k, d in out.items()})
