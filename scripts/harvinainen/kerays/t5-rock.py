#!/usr/bin/env python3
"""Rock-kysymys: kelpaa jokainen nimi, jossa on "rock" (Rockabye, Rocket Man).
Biisit haetaan pelin isoilta biisilistoilta, ja suosio samantuttuisesta
rock-biisistä. Kirjoittaa data/korjaukset/t5-rock.json."""
import json, re
from pathlib import Path
T = Path(__file__).resolve().parent
src = (T / "t3-ihmiset.py").read_text().replace('OMA = "t3-ihmiset"', 'OMA = "t5-rock"')
t3 = {"__name__": "t3", "__file__": str(T / "t3-ihmiset.py")}
exec(compile(src, "t3", "exec"), t3)
nrm, P = t3["nrm"], T.parents[2] / "palvelin/harvinainen"
R = t3["raaka"]("nimet-biisit")
oma = {k: v[1] for k, v in R.items() if "rock" in v[2]}
lisaa = {}
for l in ("perinne-biisit-ulk", "perinne-biisit-fi", "hitit-biisit"):
    L = {}
    for f in (P / l).glob("*.json"):
        for r in json.loads(f.read_text()):
            if r[0] == nrm(r[2]): L[r[0]] = (r[2], r[3])
    yht = sorted(((L[k][1], oma[k]) for k in oma if k in L))
    for k, (nimi, pop) in L.items():
        if "rock" not in k or k in oma or re.search(r"\((feat|live|remaster)|\[", nimi, re.I): continue
        s = max((o for q, o in yht if q <= pop), default=min(oma.values())) if yht else min(oma.values())
        s = sorted(o for q, o in yht if q <= pop)[-1:] and sorted((o for q, o in yht if q <= pop))[len([1 for q, o in yht if q <= pop]) // 2] or min(oma.values())
        if k not in lisaa or lisaa[k][1] < s: lisaa[k] = (nimi, s)
KASIN = {"rockabye": 25, "rocket man": 18, "rockafeller skank": 40, "rocky mountain high": 55, "rocky raccoon": 60, "rockit": 60, "rocket queen": 70, "let s get rocked": 60}
jarj = sorted(oma.values(), reverse=True)
J = {"lisaa": {"nimet-biisit": []}, "suosio": {"nimet-biisit": {}}, "teksti": {"nimet-rock": "Nimeä biisi, jonka nimessä on rock", "r8-artisti-ja": "Nimeä artisti tai yhtye, jonka nimessä on ja tai and"}}
for k, (nimi, s) in lisaa.items():
    if k in KASIN: s = jarj[KASIN[k]]
    if k in R:
        J["lisaa"]["nimet-biisit"].append({"n": R[k][0], "t": ["rock"]})
        if k in KASIN and R[k][1] < s: J["suosio"]["nimet-biisit"][R[k][0]] = s
    else: J["lisaa"]["nimet-biisit"].append({"n": nimi, "s": s, "t": ["rock"], **({"a": ["rockabye baby clean bandit", "rock a bye"]} if k == "rockabye" else {})})
(T.parent / "data/korjaukset/t5-rock.json").write_text(json.dumps(J, ensure_ascii=False, indent=1))
print(len(lisaa), [k for k in KASIN if k not in lisaa], J["suosio"])
