#!/usr/bin/env python3
"""Rajaa yf3-ulkomaiset.json:n suosiokorjaukset käsin järjestetyn kärjen alle.

Korjaus saa nostaa tutun biisin hänniltä, mutta ei 60 tunnetuimman ohi."""
import json
from pathlib import Path
T = Path(__file__).resolve().parent
src = (T / "t3-ihmiset.py").read_text().replace('OMA = "t3-ihmiset"', 'OMA = "yf3-ulkomaiset"')
t3 = {"__name__": "t3", "__file__": str(T / "t3-ihmiset.py")}
exec(compile(src, "t3", "exec"), t3)
raaka, nrm = t3["raaka"], t3["nrm"]
RAJA = {"perinne-biisit-ulk": 160}
p = T.parent / "data/korjaukset/yf3-ulkomaiset.json"
d = json.loads(p.read_text())
ennen = jalkeen = 0
for lid, s in list(d["suosio"].items()):
    R = raaka(lid)
    pop = sorted((r[1] for r in R.values()), reverse=True)
    katto = pop[min(RAJA.get(lid, 60), len(pop) - 1)]
    uusi = {}
    for i, (nimi, v) in enumerate(sorted(s.items(), key=lambda t: -t[1])):
        ennen += 1
        r = R.get(nrm(nimi))
        if r and r[1] >= katto:
            continue
        uusi[nimi] = min(v, katto * (0.999 - i * 0.0003))
        jalkeen += 1
    d["suosio"][lid] = uusi
p.write_text(json.dumps(d, ensure_ascii=False))
print("suosiokorjauksia", ennen, "->", jalkeen)
