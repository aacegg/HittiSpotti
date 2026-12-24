"""Kokoaa v4-sanat2.txt:stä korjaustiedoston data/korjaukset/v4-sanat2.json.
Muoto: "## kysymys-id(+kysymys-id) [tagi,tagi]" ja rivejä "sija: nimi = alias = alias; nimi {tagi}; ...".
Pelissä jo olevat ohitetaan (samat aliakset täydentyvät); # aloittaa kommentin, [..] nimen perässä on selite.
"""
import json, pathlib, re, subprocess, sys
K = pathlib.Path(__file__).resolve().parent
JUURI = K.parents[2]
ULOS = K.parent / "data/korjaukset/v4-sanat2.json"
JS = r"""
import fs from "node:fs";
const J = process.argv[1], D = J + "/scripts/harvinainen/valimuisti/peli2/";
const H = await import(J + "/palvelin/harvinainen.js");
const lue = (p) => fs.existsSync(D + p) ? JSON.parse(fs.readFileSync(D + p, "utf8")) : [];
const { kysymykset, jaetut } = lue("kysymykset.json");
const kys = JSON.parse(fs.readFileSync(0, "utf8")), ulos = {};
for (const id of kys) {
  const k = kysymykset.find((x) => x.id === id);
  if (!k) { ulos[id] = null; continue; }
  const r = jaetut[k.l] ? fs.readdirSync(D + k.l).flatMap((f) => lue(k.l + "/" + f)) : lue(k.l + ".json");
  const nim = {}, al = {};
  for (const x of r) { nim[x[1]] = [x[2], x[4], x[3]]; (al[x[0]] ||= []).push(x[1]); }
  ulos[id] = { l: k.l, e: k.e, nim, al };
}
ulos["#n"] = 0;
console.log(JSON.stringify(ulos));
"""
sys.path.insert(0, str(K.parent))
from nimet import nrm

osiot, nyt = [], None
for rivi in (K / "v4-sanat2.txt").read_text().splitlines():
    if rivi.startswith("## "):
        m = re.match(r"## (\S+)(?: \[(.*)\])?", rivi)
        nyt = (m[1], (m[2] or "").split(",") if m[2] else [], [])
        osiot.append(nyt)
    elif rivi.strip() and not rivi.startswith("#"):
        sija, loput = rivi.split(":", 1)
        rivit = nyt[2]
        rivit.append([])
        for kohta in loput.split(";"):
            tagit = re.findall(r"\{(.*?)\}", kohta)
            kohta = re.sub(r"\{.*?\}|\[.*?\]", "", kohta)
            nimet = [re.sub(r"\s+", " ", x).strip() for x in kohta.split("=")]
            nimet = [x for x in nimet if x]
            if nimet:
                rivit[-1].append([int(sija), nimet, tagit[0].split(",") if tagit else []])
# Rivin vastaukset levitetään tasaisesti sen sijasta seuraavan rivin sijaan (järjestys = tuttuus).
for _, _, rivit in osiot:
    rivit[:] = [r for r in rivit if r]
    for i, r in enumerate(rivit):
        loppu = rivit[i + 1][0][0] if i + 1 < len(rivit) else r[0][0] * 1.15
        alku = r[0][0]
        for j, k in enumerate(r):
            k[0] = int(alku + (max(loppu, alku) - alku) * j / len(r))
    rivit[:] = [k for r in rivit for k in r]
# "## a+b" = samat vastaukset usealle kysymykselle.
osiot = [(k, t, r) for kid, t, r in osiot for k in kid.split("+")]
data = json.loads(subprocess.run(["node", "--input-type=module", "-e", JS, str(JUURI)], input=json.dumps([o[0] for o in osiot]),
                                 capture_output=True, text=True, check=True).stdout)
def samoin(a, b):
    """Sama sana eri muodossa: yhteinen alku kattaa lyhyemmän lähes kokonaan ("kaljaa" ~ "kalja")."""
    n = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    return n >= max(4, min(len(a), len(b)) - 2) and abs(len(a) - len(b)) <= 3

ERI = {"suklaalevy", "osteri", "punkkari", "punkkareita", "hipsteri"}   # ei koskaan samannäköisen aliakseksi
lisaa, alias, maarat = {}, {}, {}
# Avain listalla: normalisoitu nimi/alias -> uuden rivin tai vanhan nimen tieto.
uudet = {}
for kid, otagit, kohdat in osiot:
    d = data[kid]
    if not d:
        print("VAROITUS: kysymys puuttuu", kid); continue
    lid = d["l"]
    u = uudet.setdefault(lid, {})
    for sija, nimet, tagit in kohdat:
        tagit = tagit or otagit
        avaimet = {nrm(n): n for n in nimet}
        vanhat = [i for a in avaimet for i in d["al"].get(a, [])]   # tunnetuin osuma
        if lid.startswith(("sanat", "kisat")) and not any(nrm(d["nim"][i][0]) in avaimet for i in vanhat):
            # Näiden listojen aliakset ovat väljiä ("vadelmat" = mustikat): vain samannäköiset yhdistetään,
            # muut nimet muodostavat oman vastauksen.
            for i in dict.fromkeys(vanhat):
                mallit = [nrm(d["nim"][i][0]), *(x for x in avaimet if i in d["al"].get(x, []))]
                samat = {x: n for x, n in avaimet.items() if x not in d["al"] and x not in u and x not in ERI and any(samoin(x, m) for m in mallit)}
                if samat:
                    alias.setdefault(lid, {}).setdefault(d["nim"][i][0], []).extend(samat.values())
                    maarat.setdefault(kid, [0, 0])[1] += len(samat)
                    for x in samat: u[x] = d["nim"][i][0]
            avaimet = {x: n for x, n in avaimet.items() if x not in d["al"] and x not in u}
            vanhat = []
        vanha = max(vanhat, key=lambda i: d["nim"][i][2], default=None)
        muut = {a: n for a, n in avaimet.items() if a not in d["al"] and a not in u}
        if vanha:
            nimi, vtagit, _ = d["nim"][vanha]
            if muut:
                alias.setdefault(lid, {}).setdefault(nimi, []).extend(muut.values())
                maarat.setdefault(kid, [0, 0])[1] += len(muut)
            puuttuu = [t for t in tagit if t not in vtagit and lid == "soittimet"]
            if puuttuu:
                print("tagi puuttuu:", kid, nimi, vtagit, puuttuu)
                lisaa.setdefault(lid, []).append({"n": nimi, "t": puuttuu})
            for a in muut: u[a] = nimi
            continue
        tuttu = next((u[a] for a in avaimet if a in u), None)
        if isinstance(tuttu, dict):
            tuttu["a"] = tuttu.get("a", []) + list(muut.values()); tuttu["t"] = sorted({*tuttu.get("t", []), *tagit})
            for a in muut: u[a] = tuttu
            continue
        if isinstance(tuttu, str) and muut and not lid.startswith(("sanat", "kisat")):
            alias.setdefault(lid, {}).setdefault(tuttu, []).extend(muut.values())
            for a in muut: u[a] = tuttu
            continue
        if not muut:
            continue
        n, *a = muut.values()
        r = {"n": n, "sijalle": sija}
        if a: r["a"] = a
        if tagit: r["t"] = tagit
        lisaa.setdefault(lid, []).append(r)
        for x in muut: u[x] = r
        maarat.setdefault(kid, [0, 0])[0] += 1
        maarat[kid][1] += len(a)
for r in (x for l in lisaa.values() for x in l):
    if not r.get("t"): r.pop("t", None)
ULOS.write_text(json.dumps({"lisaa": lisaa, "alias": alias}, ensure_ascii=False, indent=1) + "\n")
json.loads(ULOS.read_text())
for k, (a, b) in maarat.items(): print(f"{k}: {a} uutta, {b} aliasta")
print("yhteensä", sum(a for a, _ in maarat.values()), "uutta,", sum(b for _, b in maarat.values()), "aliasta")
