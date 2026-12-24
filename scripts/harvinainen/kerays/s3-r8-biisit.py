"""Biisi- ja artistikysymysten järjestys: kerays/s3-r8-biisit.txt ja s3-r8-artistit.txt
-> kerays/s3-r8-muut.json, jonka s3-r8.py liittää korjaustiedostoon.
@<lista> [ehto]: ehto on nimen alkukirjain tai tagit "+Q16+mies".
r8-listoissa suosio on 3000/(sija+2), jaetuissa listoissa vanhat suosiot
annetaan uuteen järjestykseen (muiden kysymysten taso ei muutu).
"!Nimi" lisää myös tagit [t,t]: "Nimi[Q16,mies]|alias"."""
import json, re, sys
from pathlib import Path
HAK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HAK))
from nimet import nrm
PELI = HAK / "valimuisti/peli"
def rivit(lid):
    p = PELI / lid
    raw = [r for f in sorted(p.iterdir()) for r in json.loads(f.read_text())] if p.is_dir() else json.loads((PELI / f"{lid}.json").read_text())
    m = {}
    for a, i, n, s, t in raw:
        m.setdefault(i, {"n": n, "s": s, "t": t.split() if isinstance(t, str) else t, "a": set()})["a"].add(a)
    return sorted(m.values(), key=lambda r: -r["s"])
ilman = lambda s: re.sub(r"^the ", "", nrm(s))
ulos = {"lisaa": {}, "alias": {}, "suosio": {}, "pois": {}, "tagi_pois": {}}
teksti = "\n".join((HAK / f"kerays/s3-r8-{x}.txt").read_text() for x in ("biisit", "artistit") if (HAK / f"kerays/s3-r8-{x}.txt").exists())
LISTAT = {}
for osa in re.split(r"^@", teksti, flags=re.M)[1:]:
    paa, _, loput = osa.partition("\n")
    lid, _, ehto = paa.strip().partition(" ")
    d = {}
    for m in re.finditer(r"^(karki|muut|pois|tagit|tagi_pois):(.*?)(?=^(?:karki|muut|pois|tagit|tagi_pois):|\Z)", loput, re.M | re.S):
        d[m[1]] = [x.strip() for x in m[2].replace("\n", " ").split(";") if x.strip()]
    kaikki = LISTAT.setdefault(lid, rivit(lid))
    vakiotagit = d.get("tagit", [])
    if ehto.startswith("+"):
        tt = ehto[1:].split("+")
        sopii = lambda r: all(t in r["t"] for t in tt)
    elif ehto:
        sopii = lambda r: ilman(r["n"]).startswith(ehto)
    else:
        sopii = lambda r: True
    omat = [r for r in kaikki if sopii(r)]
    pois = {nrm(x) for x in d.get("pois", [])}
    nimella, alias = {}, {}
    for r in kaikki:
        nimella.setdefault(ilman(r["n"]), r)
    for r in kaikki:
        for a in r["a"]:
            alias.setdefault(ilman(a), r)
    L, A, S, P = (ulos[k].setdefault(lid, z) for k, z in (("lisaa", []), ("alias", {}), ("suosio", {}), ("pois", [])))
    for x in d.get("tagi_pois", []):
        n, _, tt = x.partition("=")
        ulos["tagi_pois"].setdefault(lid, {})[nimella[ilman(n)]["n"]] = tt.split(",")
    uudet = []
    def hae(x):
        x, _, tg = x.partition("[") if re.search(r"\[[^\]]*\]", x) else (x, "", "")
        if tg:
            tg, _, jatko = tg.partition("]"); x = x + jatko
        muodot = [y.strip() for y in x.split("|")]
        n = ilman(muodot[0])
        if nrm(muodot[0]) in pois:
            return None
        tagit = [t for t in tg.split(",") if t] or vakiotagit
        r = nimella.get(n)
        if r is None and n in alias:
            r = alias[n]
            print(f"  {lid}: '{muodot[0]}' = '{r['n']}'")
        if r is None:
            r = {"n": muodot[0], "s": None, "t": tagit, "a": {n}, "uusi": True}
            nimella[n] = r; kaikki.append(r); uudet.append(muodot[0])
            L.append({"n": r["n"], "a": muodot[1:], "t": tagit})
        else:
            puuttuu = [t for t in tagit if t not in r["t"]]
            if puuttuu and not r.get("uusi"):
                L.append({"n": r["n"], "t": puuttuu}); print(f"  {lid}: tagit {puuttuu} -> {r['n']}")
                r["t"] = r["t"] + puuttuu
            lis = [m for m in muodot[1:] if nrm(m) not in r["a"]]
            for m in lis:
                if ilman(m) in alias and alias[ilman(m)] is not r:
                    print(f"  {lid}: HUOM '{m}' on jo '{alias[ilman(m)]['n']}'")
            if lis: A.setdefault(r["n"], []).extend(lis)
        return r
    karki = [r for r in (hae(x) for x in d.get("karki", [])) if r]
    karki = list({id(r): r for r in karki}.values())
    muut = [r for r in (hae(x) for x in d.get("muut", [])) if r]
    # Kaksoiskappaleet: "X (feat. Y)", "X [Vain elämää]" pois, jos X on listalla.
    oma = lid.startswith("r8-biisi")
    if oma:
        for r in omat:
            pohja = re.sub(r"\s*(\((feat|ft)\.?[^)]*\)|\[[^\]]*\]|\((Remaster|Live|Personal|N\.S\.E\.)[^)]*\))", "", r["n"], flags=re.I).strip()
            n = ilman(pohja)
            if pohja != r["n"] and n and n in nimella and nimella[n] is not r:
                pois.add(nrm(r["n"]))
        if lid.endswith("aamu-ilta"):
            pois |= {nrm(r["n"]) for r in omat if re.search(r"haamu", r["n"], re.I) and not re.search(r"\baamu", r["n"], re.I)}
        if lid.endswith("rakennus"):
            pois |= {nrm(r["n"]) for r in omat if re.search(r"tallinna", r["n"], re.I)}
        if lid.endswith("vesi"):
            pois |= {nrm(r["n"]) for r in omat if re.search(r"waterloo|watermelon|watermark|watergate|waterproof", r["n"], re.I)}
        if lid.endswith("viisi-sanaa"):
            pois |= {nrm(r["n"]) for r in omat if " - " in r["n"] and len(re.findall(r"[\w']+", r["n"].split(" - ")[0])) < 5}
        if lid.endswith("lyhyt"):
            pois |= {nrm(r["n"]) for r in omat if sum(c.isalpha() for c in r["n"]) > 4}
    pois -= {nrm(r["n"]) for r in karki}
    P.extend(sorted({r["n"] for r in omat if nrm(r["n"]) in pois} - set(P)))
    kid = {id(r) for r in karki + muut}
    rest = [r for r in omat if id(r) not in kid and nrm(r["n"]) not in pois]
    if muut:        # muut heti kärjen jälkeen lomittain vanhojen kanssa
        k = []
        for i, r in enumerate(muut):
            k += rest[i * 2:i * 2 + 2] + [r]
        rest = k + rest[len(muut) * 2:]
    jarj = karki + rest
    N = min(len(jarj), len(karki) + 3 * len(muut) + (150 if lid.startswith("r8-") else 40))
    if oma or lid.startswith("r8-"):
        s = [round(3000 / (i + 2), 1) for i in range(N)]
    else:
        v = sorted((r["s"] for r in omat if r["s"]), reverse=True)
        s = [v[min(i, len(v) - 1)] for i in range(N)]
        for i in range(1, N):
            if s[i] >= s[i - 1]:
                s[i] = round(s[i - 1] * 0.999, 4)
    for i in range(N):
        r = jarj[i]
        if r.get("uusi"):
            next(x for x in L if x["n"] == r["n"])["s"] = s[i]
        elif r["s"] != s[i]:
            S[r["n"]] = s[i]
        r["s"] = s[i]
    print(f"{lid} {ehto}: kärki {len(karki)}, uusia {len(uudet)}, pois {len(P)}; UUDET: {'; '.join(uudet)}")
muuta = {"kysymys_pois": [], "teksti": {
    "r8-biisi-helvetti": "Nimeä biisi, jonka nimessä on helvetti, piru, saatana, hell tai devil",
    "r8-biisi-kaunis": "Nimeä biisi, jonka nimessä on kaunis, beautiful tai beauty",
    "r8-yli70-naislaulaja": "Nimeä elossa oleva yli 70-vuotias naislaulaja (suomalainen tai ulkomainen)",
    "r8-biisi-aina": "Nimeä biisi, jonka nimessä on aina, ikuinen, always, forever tai eternal"}}
ulos = {k: {l: v for l, v in d.items() if v} for k, d in ulos.items()}
for l in ulos["lisaa"].values():
    for x in l:
        x.setdefault("t", [])
        if not x.get("a"): x.pop("a", None)
        if not x["t"]: x.pop("t")
(HAK / "kerays/s3-r8-muut.json").write_text(json.dumps({**{k: v for k, v in ulos.items() if v}, **{k: v for k, v in muuta.items() if v}}, ensure_ascii=False, indent=1))
