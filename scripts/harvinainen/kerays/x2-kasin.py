"""Käsin tarkistetut virheet -> x2-kasin.json (x2-siivous.py lukee)."""
import json
from pathlib import Path
pois, tp, alias, lisaa = {}, {}, {}, {}
def vaihda(l, vanha, uusi, i, t=(), a=()):
    pois.setdefault(l, []).append(vanha); lisaa.setdefault(l, []).append({"n": uusi, "sijalle": i, "a": [vanha, *a], "t": list(t)})
def yhd(l, pois_nimi, jaa, t=None):
    pois.setdefault(l, []).append(pois_nimi); alias.setdefault(l, {}).setdefault(jaa, []).append(pois_nimi)
    if t: lisaa.setdefault(l, []).append({"n": jaa, "a": [], "t": t})
exec(Path(__file__).with_name("x2-kasin.txt").read_text())
Path(__file__).with_name("x2-kasin.json").write_text(json.dumps({"pois": pois, "tagi_pois": tp, "alias": alias, "lisaa": lisaa}, ensure_ascii=False, indent=0))
