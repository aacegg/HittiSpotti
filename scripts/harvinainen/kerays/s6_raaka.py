"""Listan raakasuosiot korjausten jälkeen (ilman s6:ta): kerays + korjaukset aakkosjärjestyksessä."""
import json, sys
from pathlib import Path
T = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(T))
from nimet import nrm  # noqa: E402

_tied = None
def tiedostot():
    global _tied
    if _tied is None:
        _tied = ([json.loads(f.read_text()) for f in sorted((T / "data/kerays").glob("*.json"))],
                 [(f.name, json.loads(f.read_text())) for f in sorted((T / "data/korjaukset").glob("*.json")) if not f.name.startswith("s6-")])
    return _tied

def raaka(lid):
    k, korj = tiedostot()
    d = {}
    for j in k:
        for x in j.get("listat", {}).get(lid, []):
            d.setdefault(nrm(x["n"]), [x["n"], x.get("s") or 0])
    for nimi, j in korj:
        jar = sorted((v[1] for v in d.values()), reverse=True)
        for x in j.get("lisaa", {}).get(lid, []):
            if nrm(x["n"]) not in d and jar:
                d[nrm(x["n"])] = [x["n"], x.get("s") or jar[min(x.get("sijalle", len(jar) // 2), len(jar) - 1)]]
        for n, s in j.get("suosio", {}).get(lid, {}).items():
            if nrm(n) in d:
                d[nrm(n)][1] = s
        for n in j.get("pois", {}).get(lid, []):
            d.pop(nrm(n), None)
    return sorted(d.values(), key=lambda v: -v[1])

if __name__ == "__main__":
    for lid in sys.argv[2:]:
        r = raaka(lid)
        print(lid, len(r), "; ".join(f"{n}[{s:g}]" for n, s in r[:int(sys.argv[1])]))
