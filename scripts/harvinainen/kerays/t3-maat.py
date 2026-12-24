#!/usr/bin/env python3
"""Korjaa t3-ihmiset.json:n maalistan (maat-artistit) suosiot. Aja aina t3-ihmiset.py:n jälkeen.

t3 antoi maille omat asteikkonsa, jolloin käymättömät maat (UK, USA) menivät
sekaisin. Tässä maan omat suosioluvut vain jaetaan uudelleen t3:n järjestyksessä,
joten maiden välinen asteikko säilyy."""
import importlib.util, json, re
from pathlib import Path
T = Path(__file__).resolve().parent
KOHDE = T.parent / "data/korjaukset/t3-ihmiset.json"
sp = importlib.util.spec_from_file_location("t3", T / "t3-ihmiset.py")
t3 = importlib.util.module_from_spec(sp)
vanha = KOHDE.read_text()
sp.loader.exec_module(t3)
KOHDE.write_text(vanha)
L = "maat-artistit"
r = {k: [v[0], float(v[1]), set(v[2])] for k, v in t3.raaka(L).items()}
d = json.loads(vanha)
for x in d["lisaa"].get(L, []):
    if t3.nrm(x["n"]) in r: r[t3.nrm(x["n"])][2] |= set(x.get("t", []))
osa = (T / "t3-ihmiset.txt").read_text().split("@" + L, 1)[1].split("\n@", 1)[0]
uusi = {}
for m in reversed(re.findall(r"^karki \[(\S+)\]: (.*)$", osa, re.M)):   # pohjola ensin, sitten yksittäiset maat
    maa, nimet = m[0], [t3.nrm(n) for n in m[1].split(";")]
    puuttuu = [n for n in nimet if n not in r or maa not in r[n][2]]
    if puuttuu: print(maa, "ei listalla:", puuttuu)
    nimet = [n for n in dict.fromkeys(nimet) if n in r and maa in r[n][2]]
    vanhat = sorted((k for k, v in r.items() if maa in v[2]), key=lambda k: -r[k][1])
    luvut = [r[k][1] for k in vanhat]
    jarj = nimet + [k for k in vanhat if k not in set(nimet)]
    for k, s in zip(jarj, luvut):
        s = min(s, r[k][1] * 3) if k not in nimet else s
        if abs(s - r[k][1]) > 1e-9: uusi[k] = r[k][1] = s
d["suosio"][L] = {r[k][0]: round(s, 4) for k, s in sorted(uusi.items(), key=lambda x: -x[1])}
KOHDE.write_text(json.dumps(d, ensure_ascii=False, indent=1))
print(len(uusi), list(d["suosio"][L].items())[:12])
for maa in ("Q145", "Q30", "Q38", "Q142", "Q183", "Q27", "Q34", "pohjola"):
    print(maa, [r[k][0] for k in sorted((k for k, v in r.items() if maa in v[2]), key=lambda k: -r[k][1])[:16]])
