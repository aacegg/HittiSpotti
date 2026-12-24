"""Artistien ja yhtyeiden korjaukset: t3-ihmiset.txt -> data/korjaukset/t3-ihmiset.json.

    python3 scripts/harvinainen/kerays/t3-ihmiset.py

Tekstitiedoston rivit (@lista aloittaa listan):
  karki [t1]: a; b; c     (tagit: varoitus, jos puuttuu) tunnetuimmat järjestyksessä; muut kärjen yläpuolella olevat siirtyvät niiden jälkeen
  kuin Viite: a; b        sama suosio kuin viitteellä (hieman alle)
  lisaa Viite [t1 t2]: n|alias|alias; n     uusi vastaus viitteen suosiolla
  tagi [t1 t2]: a; b      eitagi [t1]: a; b
  alias: nimi = a, b      pois: a; b      alas: a; b (hännille)
Suosioluvut ovat raakoja (keruu + aiemmat korjaukset), kuten tee_peli.py ne lukee.
"""
import json, re, sys, functools
from pathlib import Path

HAK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HAK))
from nimet import nrm  # noqa: E402

OMA = "t3-ihmiset"
TIET = [json.loads(p.read_text()) for p in sorted((HAK / "data/kerays").glob("*.json"))]
KORJ = [json.loads(p.read_text()) for p in sorted((HAK / "data/korjaukset").glob("*.json")) if p.stem < OMA]


@functools.lru_cache(maxsize=None)
def raaka(lid):
    """Listan suosiot ja tagit ennen tätä korjausta: nrm(nimi) -> [nimi, suosio, tagit]."""
    out = {}
    for d in TIET:
        if lid in d["listat"]:
            for r in d["listat"][lid]:
                if nrm(r["n"]) and r.get("s", 0) > 0:
                    o = out.setdefault(nrm(r["n"]), [r["n"], 0.0, set()])
                    o[1] = max(o[1], float(r["s"]))
                    o[2] |= set(r.get("t", []))
            break
    else:       # tee_peli.py:n omat listat: suosio valmiista pelistä (ei tasakärkisiä listoja)
        D = HAK / "valimuisti/peli2"
        for p in sorted((D / lid).glob("*.json")) or [D / f"{lid}.json"]:
            for r in json.loads(p.read_text()) if p.exists() else []:
                out[nrm(r[2])] = [r[2], r[3], set(r[4].split())]
        assert max((r[1] for r in out.values()), default=0) != 1500, lid
        return out
    # tee_peli.py yhdistää samat artistit eri nimillä ennen korjauksia
    if lid != "ihmiset-kuolleet" and "robin" in out:
        out.setdefault("robin packalen", ["Robin Packalen", *out["robin"][1:]])
        out.pop("robin")
    for d in KORJ:
        jarj = sorted((r[1] for r in out.values()), reverse=True)
        for x in d.get("lisaa", {}).get(lid, []):
            k = nrm(x["n"])
            if k in out:
                out[k][2] |= set(x.get("t", []))
            elif k:
                out[k] = [x["n"], float(x.get("s") or (jarj[min(x.get("sijalle", len(jarj) // 2), len(jarj) - 1)] if jarj else 1)), set(x.get("t", []))]
        for n, s in d.get("suosio", {}).get(lid, {}).items():
            if nrm(n) in out:
                out[nrm(n)][1] = float(s)
        for n, t in d.get("tagi_pois", {}).get(lid, {}).items():
            if nrm(n) in out:
                out[nrm(n)][2] -= set(t)
        for n in d.get("pois", {}).get(lid, []):
            out.pop(nrm(n), None)
    return out


def main():
    J = {"lisaa": {}, "alias": {}, "suosio": {}, "pois": {}, "tagi_pois": {}}
    huom = []
    lid = R = None

    def etsi(n):
        r = R.get(nrm(n))
        if not r:
            huom.append(f"{lid}: {n}")
        return r

    def aseta(r, s):
        r[1] = s
        J["suosio"].setdefault(lid, {})[r[0]] = float(f"{s:.6g}")

    for nro, rivi in enumerate(Path(__file__).with_suffix(".txt").read_text().split("\n"), 1):
        rivi = rivi.strip()
        if not rivi or rivi.startswith("#"):
            continue
        if rivi.startswith("@"):
            lid = rivi[1:].strip()
            R = raaka(lid)
            if not R:
                sys.exit(f"tuntematon lista {lid}")
            continue
        m = re.match(r"(karki|kuin|lisaa|tagi|eitagi|alias|pois|alas)\s*(.*?)\s*(?:\[(.*?)\])?:\s*(.*)$", rivi)
        if not m:
            sys.exit(f"rivi {nro}: {rivi[:80]}")
        k, viite, tagit, loput = m[1], m[2], (m[3] or "").split(), [x.strip() for x in m[4].split(";") if x.strip()]
        if k == "karki":
            omat = []
            for n in loput:
                r = etsi(n)
                if r and set(tagit) - r[2]:
                    huom.append(f"{lid}: {n} ilman tageja {' '.join(sorted(set(tagit) - r[2]))} ({' '.join(sorted(r[2]))})")
                if r and r not in omat:
                    omat.append(r)
            arvot = sorted((r[1] for r in R.values()), reverse=True)
            yla, ala = arvot[0], arvot[min(len(omat), len(arvot) - 1)]
            idt = {id(r) for r in omat}
            ohi = sorted((r for r in R.values() if id(r) not in idt and r[1] >= ala), key=lambda r: -r[1])
            # oma kärki: tasaisesti laskeva; ohitetut puristetaan sen alle
            alin = arvot[min(len(omat) + len(ohi), len(arvot) - 1)]
            ala = max(ala, alin * 1.02)
            yla = max(yla, ala * 4)
            for i, r in enumerate(omat):
                aseta(r, ala * (yla / ala) ** (1 - (i / max(1, len(omat) - 1)) ** 0.5))
            for i, r in enumerate(ohi):
                aseta(r, ala * (alin / ala) ** ((i + 1) / (len(ohi) + 1)))
        elif k == "kuin":
            v = etsi(viite)
            for i, n in enumerate(loput):
                r = etsi(n)
                if r and v:
                    aseta(r, v[1] * (0.999 - 0.001 * i))
        elif k == "lisaa":
            v = etsi(viite) if viite else None
            for i, x in enumerate(loput):
                n, *a = [y.strip() for y in x.split("|")]
                s = v[1] * (0.999 - 0.001 * i) if v else 1
                if nrm(n) in R:
                    huom.append(f"{lid}: on jo: {n}")
                    r = R[nrm(n)]
                    if v:
                        aseta(r, s)
                else:
                    R[nrm(n)] = [n, s, set(tagit)]
                x = {"n": n, "s": float(f"{s:.6g}")}
                if a:
                    x["a"] = a
                if tagit:
                    x["t"] = tagit
                J["lisaa"].setdefault(lid, []).append(x)
        elif k == "tagi":
            for n in loput:
                r = etsi(n)
                if r:
                    r[2] |= set(tagit)
                    J["lisaa"].setdefault(lid, []).append({"n": r[0], "t": tagit})
        elif k == "eitagi":
            for n in loput:
                r = etsi(n)
                if r:
                    o = J["tagi_pois"].setdefault(lid, {}).setdefault(r[0], [])
                    o += [t for t in tagit if t not in o]
        elif k == "alias":
            for x in loput:
                n, a = x.split(" = ")
                r = etsi(n)
                if r:
                    J["alias"].setdefault(lid, {}).setdefault(r[0], []).extend(y.strip() for y in a.split(","))
        elif k == "pois":
            for n in loput:
                r = etsi(n)
                if r:
                    J["pois"].setdefault(lid, []).append(r[0])
        elif k == "alas":
            arvot = sorted((r[1] for r in R.values()), reverse=True)
            for n in loput:
                r = etsi(n)
                if r:
                    aseta(r, min(r[1], arvot[len(arvot) * 2 // 3]))
    J = {a: b for a, b in J.items() if b}
    p = HAK / "data/korjaukset" / f"{OMA}.json"
    p.write_text(json.dumps(J, ensure_ascii=False, indent=1))
    json.loads(p.read_text())
    print({a: sum(len(x) for x in b.values()) for a, b in J.items()})
    if huom:
        print("HUOM (ei listalla tai on jo):", " | ".join(huom))


if __name__ == "__main__":
    main()
