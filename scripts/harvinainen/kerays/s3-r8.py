"""s3-r8: r8-kysymysten korjaukset -> data/korjaukset/s3-r8.json.

Sanat: kerays/s3-r8-sanat.txt (muoto alla), muut: kerays/s3-r8-muut.json
(valmiita korjauksia samassa muodossa kuin korjaustiedosto).
  @tunnus            lista r8-sana-<tunnus> (tai koko nimi, jos siinä on r8-)
  karki: a|alias; b  järjestys sijasta 1 alkaen (vanhat ja uudet)
  muut: c|alias; d   kärjen jälkeen lomittain vanhojen loppujen kanssa
  pois: x; y         väärät pois
"+a" tekee oman vastauksen, vaikka a olisi jonkin toisen alias.
"""
import json, re, sys
from pathlib import Path
HAK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HAK))
from nimet import nrm

PELI = HAK / "valimuisti/peli"
ulos = {k: {} for k in ("lisaa", "alias", "suosio", "pois")}


def rivit(lid):
    p = PELI / lid
    d = [r for f in sorted(p.iterdir()) for r in json.loads(f.read_text())] if p.is_dir() else json.loads((PELI / f"{lid}.json").read_text())
    return d


def lohkot(teksti):
    kaikki = {}
    for osa in re.split(r"^@", teksti, flags=re.M)[1:]:
        tunnus, _, loput = osa.partition("\n")
        d = kaikki.setdefault(tunnus.strip(), {"karki": "", "muut": "", "pois": ""})
        for m in re.finditer(r"^(karki|muut|pois):(.*?)(?=^(?:karki|muut|pois):|\Z)", loput, re.M | re.S):
            d[m[1]] += ";" + m[2]
    for tunnus, d in kaikki.items():
        yield tunnus, {k: [x.strip() for x in v.replace("\n", " ").split(";") if x.strip()] for k, v in d.items()}


yht = 0
for tunnus, d in lohkot((HAK / "kerays/s3-r8-sanat.txt").read_text()):
    lid = tunnus if "r8-" in tunnus else "r8-sana-" + tunnus
    data = rivit(lid)
    nimet = {}
    for r in data:
        nimet.setdefault(nrm(r[2]), (r[2], r[3]))
    al = {}
    for r in sorted(data, key=lambda r: -r[3]):
        al.setdefault(r[0], nrm(r[2]))
    for n in nimet:
        al[n] = n
    uudet, aliakset, naytto = {}, {}, {n: v[0] for n, v in nimet.items()}
    pois = {nrm(x) for x in d["pois"]}

    def kasittele(x):
        muodot = [m.strip() for m in x.split("|") if m.strip()]
        oma = muodot[0].startswith("+")
        muodot[0] = muodot[0].lstrip("+")
        eka = nrm(muodot[0])
        if eka in pois:
            return None
        kohde = eka if oma else al.get(eka)
        if kohde is None:
            for m in muodot[1:]:
                k = al.get(nrm(m))
                if k and k not in pois:
                    kohde = k
                    print(f"  {lid}: '{muodot[0]}' -> vanha '{naytto[k]}' (aliaksen '{m}' takia)")
                    break
        if kohde in pois:
            kohde = None
        if kohde is None or (oma and eka not in naytto):
            kohde = eka
            naytto[eka] = muodot[0]
            uudet[eka] = []
        for m in muodot:
            n = nrm(m)
            if n in al and al[n] != kohde and al[n] not in pois and not (oma and n == eka):
                print(f"  {lid}: RISTIRIITA '{m}' on jo '{naytto[al[n]]}', ei '{naytto[kohde]}'")
                continue
            if n not in al or al[n] in pois:
                (uudet if kohde in uudet else aliakset).setdefault(kohde, []).append(m)
            al[n] = kohde
        return kohde
    karki = list(dict.fromkeys(kasittele(x) for x in d["karki"])); karki = [k for k in karki if k]
    muut = [k for k in dict.fromkeys(kasittele(x) for x in d["muut"]) if k and k not in karki]
    vanhat = [n for n, _ in sorted(nimet.items(), key=lambda x: -x[1][1]) if n not in pois and n not in karki and n not in muut]
    loput = []
    i = j = 0
    while i < len(muut) or j < len(vanhat):     # lomitus samassa suhteessa
        if j * len(muut) >= i * len(vanhat) and i < len(muut) or j >= len(vanhat):
            loput.append(muut[i]); i += 1
        else:
            loput.append(vanhat[j]); j += 1
    jarj = karki + loput
    s = {n: round(3000 / (i + 2), 1) for i, n in enumerate(jarj)}
    ulos["lisaa"][lid] = [{"n": naytto[n], "s": s[n], **({"a": [m for m in uudet[n] if nrm(m) != n]} if len(uudet[n]) > 1 else {})} for n in jarj if n in uudet]
    ulos["alias"][lid] = {naytto[n]: v for n, v in aliakset.items()}
    ulos["suosio"][lid] = {naytto[n]: s[n] for n in jarj if n not in uudet}
    if pois & set(nimet):
        ulos["pois"][lid] = [nimet[p][0] for p in pois if p in nimet]
    print(f"{lid}: kärki {len(karki)}, uusia {len(uudet)}, uusia aliaksia {sum(map(len, aliakset.values()))}, yhteensä {len(jarj)}")
ulos = {k: {l: v for l, v in d.items() if v} for k, d in ulos.items()}

muut = HAK / "kerays/s3-r8-muut.json"
if muut.exists():
    for k, v in json.loads(muut.read_text()).items():
        if isinstance(v, list):
            ulos[k] = v
        elif k == "teksti":
            ulos[k] = v
        else:
            for l, x in v.items():
                if l in ulos.setdefault(k, {}):
                    raise SystemExit(f"kaksi kertaa: {k} {l}")
                ulos[k][l] = x
(HAK / "data/korjaukset/s3-r8.json").write_text(json.dumps({k: v for k, v in ulos.items() if v}, ensure_ascii=False, indent=1))
