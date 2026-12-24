"""Etsii listoilta kaksoiskappaleehdokkaat ja rumat nimet (vain lukee pelin kopiota)."""
import json, re, sys, unicodedata, collections
from pathlib import Path
D = Path(__file__).parent.parent / "valimuisti/peli2"
KJ = json.loads((D / "kysymykset.json").read_text())
JAETUT = KJ["jaetut"]
OHI = re.compile(r"^(sana|kisat-(?!voice|vain)|arki|[rs]8-sana|paikat|soittimet|lajit)")
def lista(l):
    p = [f for f in (D / l).glob("*.json") if f.name != "tutut.json"] if l in JAETUT else [D / f"{l}.json"]
    m = {}
    for f in p:
        for a, i, n, s, t in json.loads(f.read_text()):
            r = m.setdefault(i, {"n": n, "s": s, "t": t, "a": set()}); r["a"].add(a)
    return sorted(m.values(), key=lambda r: -r["s"])
LISTAT = sorted({k["l"] for k in KJ["kysymykset"] if not OHI.match(k["l"])})
ROSKA = r"feat\.?|ft\.?|with|remaster(ed)?|version|versio|remix|mix|edit|live|acoustic|akustinen|demo|mono|stereo|single|album|radio|bonus|deluxe|soundtrack|from|original|instrumental|karaoke|explicit|clean|extended|re-?recorded|sekoitus|elokuvasta"
SULKU = re.compile(r"[\(\[][^\)\]]*[\)\]]")
RUMA = re.compile(rf"\[[^\]]*\]|\([^)]*\b({ROSKA})\b[^)]*\)|\s[-–]\s.*\b({ROSKA})\b.*$|\s(feat\.|ft\.)\s.*$|\b(19|20)\d\d remaster", re.I)
def nrm(s):
    s = unicodedata.normalize("NFD", s.lower().replace("&", " ja ").replace(" and ", " ja ")); s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"^the ", "", re.sub(r"[^a-z0-9]+", " ", re.sub(r"['’]", "", s)).strip())
def siisti(n):
    return re.sub(r"\s+", " ", RUMA.sub("", n)).strip(" -–")
if __name__ == "__main__":
    for l in LISTAT:
        R = lista(l)
        rumat = [(i + 1, r["n"]) for i, r in enumerate(R) if RUMA.search(r["n"])]
        ryhma = collections.defaultdict(list)
        for i, r in enumerate(R):
            avaimet = {nrm(r["n"]).replace(" ", ""), nrm(siisti(r["n"])).replace(" ", ""), nrm(SULKU.sub("", r["n"])).replace(" ", "")} - {""}
            for a in avaimet: ryhma[a].append((i + 1, r["n"]))
        kak = sorted({tuple(v) for v in ryhma.values() if len(v) > 1})
        if rumat: print("RUMA", l, len(R), "|", "; ".join(f"{i} {n}" for i, n in rumat))
        if kak: print("KAKS", l, len(R), "|", "; ".join(" = ".join(f"{i} {n}" for i, n in v) for v in kak))
