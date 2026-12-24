# Sanakysymysten korjaukset: python3 y4-sanat.py [koekansio] -> data/korjaukset/y4-sanat.json
# y4-sanat.txt: "@lista", "+sija a|alias; b", "=nimi|alias|alias; ...", "-pois; pois"
#   +: uusi vastaus (*nimi: oma vastaus, vaikka olisi nyt toisen alias)
#   =: aliakset. Jos alias on itse vastaus, se yhdistetään nimeen asuineen.
# Koekansioon kirjoitetaan pelin kopio, jossa korjaukset ovat jo mukana.
import json, re, sys
from pathlib import Path
T = Path(__file__).resolve().parent
P = T.parent / "valimuisti/peli2"
def nrm(s): return re.sub(r"[^a-z0-9]+", " ", s.lower().translate(str.maketrans("åäöéü", "aaoeu"))).strip()
def lataa(l):
    if (P / l).is_dir():
        return list({(r[0], r[1]): r for f in sorted((P / l).glob("*.json")) for r in json.loads(f.read_text())}.values())
    return json.loads((P / f"{l}.json").read_text())
out = {"lisaa": {}, "alias": {}, "suosio": {}, "pois": {}}
osat = {}
for rivi in (T / "y4-sanat.txt").read_text().splitlines():
    rivi = rivi.strip()
    if not rivi or rivi[0] == "#": continue
    if rivi[0] == "@": L = rivi[1:].strip(); continue
    osat.setdefault(L, []).append(rivi)
KOE = {}
for L, rivit in osat.items():
    rs = lataa(L)
    V = {}                      # nimi -> {pop, al, tagit}
    for a, i, n, p, t in rs: V.setdefault(n, {"pop": p, "al": set(), "t": t, "id": i})["al"].add(a)
    oma = {nrm(n): n for n in V}
    jarj = sorted((v["pop"] for v in V.values()), reverse=True)
    def omistaja(a):            # vastaus, jolle asu nyt menee
        if a in oma: return oma[a]
        o = [n for n, v in V.items() if a in v["al"]]
        return max(o, key=lambda n: V[n]["pop"]) if o else None
    def liita(n, asut):
        omat = {nrm(a) for a in asut}       # rivin asut; yhdistetyn vastauksen mukana tuleva asu ei yhdistä muita
        for a in asut:
            k = nrm(a)
            if not k or k == nrm(n) or (k in oma and k not in omat): continue
            if k in oma and oma[k] != n:        # yhdistetään
                m = oma.pop(k); v = V.pop(m)
                out["pois"].setdefault(L, []).append(m)
                if m in out["alias"].get(L, {}): asut += out["alias"][L].pop(m)
                out["lisaa"][L] = [x for x in out["lisaa"].get(L, []) if x["n"] != m]
                asut += [x for x in v["al"] if x not in asut]
            else:
                o = omistaja(k)
                if o and o != n and V[o]["pop"] > V[n]["pop"]: print("  jää toiselle:", L, a, "->", o); continue
            V[n]["al"].add(k)
            u = out["alias"].setdefault(L, {}).setdefault(n, [])
            if a not in u: u.append(a)
    for r in sorted(rivit, key=lambda r: r[0] != "-"):
        merkki, r = r[0], r[1:]
        if merkki == "+": sija, r = r.split(" ", 1)
        for x in r.split(";"):
            o = [a.strip() for a in x.split("|") if a.strip()]
            if not o: continue
            if merkki == "-":
                if o[0] not in V: print("EI POIS", L, o[0]); continue
                oma.pop(nrm(o[0])); V.pop(o[0]); out["pois"].setdefault(L, []).append(o[0])
            elif merkki == "=":
                n = o[0] if o[0] in V else oma.get(nrm(o[0]))
                if not n: print("EI NIMI", L, o[0], "->", omistaja(nrm(o[0]))); continue
                liita(n, o[1:])
            else:
                pakko = o[0][0] == "*"; o[0] = o[0].lstrip("*")
                n = oma.get(nrm(o[0])) or (None if pakko else omistaja(nrm(o[0])))
                if n: liita(n, o); print("  oli jo:", L, o[0], "->", n); continue
                n = o[0]; V[n] = {"pop": jarj[min(int(sija), len(jarj) - 1)], "al": {nrm(n)}, "t": "", "id": hash(n) & 0xffffffff}; oma[nrm(n)] = n
                ennen = [a for a in o[1:]]
                rivi = {"n": n, "sijalle": int(sija), "a": [], "t": []}
                out["lisaa"].setdefault(L, []).append(rivi)
                liita(n, ennen)
                rivi["a"] = out["alias"].get(L, {}).pop(n, [])
    KOE[L] = [[a, v["id"], n, v["pop"], v["t"]] for n, v in V.items() for a in v["al"]]
# Omille uusille vastauksille tulleet asut samaan riviin, ja pois vain listalla nyt olevat.
for l, xs in out["lisaa"].items():
    for x in xs: x["a"] = list(dict.fromkeys([*x["a"], *out["alias"].get(l, {}).pop(x["n"], [])]))
for l in out["pois"]:
    nyt = {r[2] for r in lataa(l)}
    out["pois"][l] = [n for n in dict.fromkeys(out["pois"][l]) if n in nyt]
for k in out: out[k] = {l: v for l, v in out[k].items() if v}
(T.parent / "data/korjaukset/y4-sanat.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
print({k: sum(len(v) for v in d.values()) for k, d in out.items()}, "aliaksia", sum(len(a) for d in out["alias"].values() for a in d.values()) + sum(len(x["a"]) for d in out["lisaa"].values() for x in d))
if len(sys.argv) > 1:
    d = Path(sys.argv[1]); d.mkdir(exist_ok=True)
    k = json.loads((P / "kysymykset.json").read_text())
    k["kysymykset"] = [q for q in k["kysymykset"] if q["l"] in KOE]; k["jaetut"] = {}
    (d / "kysymykset.json").write_text(json.dumps(k))
    for l, r in KOE.items(): (d / f"{l}.json").write_text(json.dumps(r))
