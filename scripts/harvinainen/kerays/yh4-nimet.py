"""Testaa kerays/yh4-nimisaannot.txt koko pelin datalla: montako nimeä muuttuu ja esimerkkejä.
Ajo: python3 kerays/yh4-nimet.py [esimerkkejä]"""
import random, re, sys
from collections import Counter, defaultdict
from pathlib import Path
J = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(J))
import biisisaannot as B
from nimet import nrm
def lue():
    osat, nyt = defaultdict(list), None
    for r in (J / "kerays/yh4-nimisaannot.txt").read_text().split("\n"):
        if m := re.match(r"# \[(kaikki|biisi|suom)", r): nyt = m[1]
        elif r and not r.startswith("#"):
            a, b = r.split(" -> ", 1) if " -> " in r else (r[:-3], "")
            osat[nyt].append((re.compile(a), b))
    return osat
S = lue()
BIISILISTA = re.compile(r"^(biisit-(?!abba-al)|bm-|tutut-|nimet|r8-biisi|s8-biisi|perinne-|hitit|laulut|euroviisut-kappaleet|kisat-vain|uudet-(kirjain|kaksi|vanha|kieli)|ulkom-(?!superb|rockh)|paikat-biisi|teema-.*biisi)")
def suomeksi(n, x, tun):
    """Kokonaan isolla kirjoitettu suomenkielinen nimi: artisti suomalainen ja kieli suomi."""
    if not n.isupper() or set(x) != {"fi"}: return False
    b = B.Biisi(n, True, False, tun, (), "fi", set())
    return bool(b.sanat) and all(k == "fi" for k in b.kielet) and not re.search(r"\b(THE|OF|YOU|LOVE|MY|SINGLE|DOCTOR|RED|MOVALNF|GIRL|BOY)\b|[QWXZ]", n)
def siisti(n, biisi, suomi, loki=None):
    for osa in ("kaikki", "biisi") if biisi else ("kaikki",):
        for i, (r, k) in enumerate(S[osa]):
            u = r.sub(k, n)
            if u != n and re.search(r"[^\W_]", u) and u.strip():
                if loki is not None: loki.append((osa, i))
                n = u
    if biisi and suomi and n.isupper() and len(re.findall(r"[^\W\d_]", n)) >= 5:
        n = n[0] + n[1:].lower()
        if loki is not None: loki.append(("isot", 0))
    return n
if __name__ == "__main__":
    L, K = B.lataa(J / "valimuisti/peli2"); maat, tun = B.kokoa(L, nrm, {q["l"] for q in K})
    c, esim, rivit, yhd = Counter(), defaultdict(dict), 0, 0
    for lid, l in L.items():
        on = {nrm(r["nimi"]) for r in l}
        for r in l:
            x = maat.get(nrm(r["nimi"]), {}).get("maat", {}); lo = []
            u = siisti(r["nimi"], bool(BIISILISTA.match(lid)), suomeksi(r["nimi"], x, tun), lo)
            if u != r["nimi"]:
                rivit += 1; yhd += nrm(u) in on and nrm(u) != nrm(r["nimi"])
                for s in set(lo): c[s] += 1; esim[s][r["nimi"]] = u
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    kaikki = {a: b for e in esim.values() for a, b in e.items()}
    print(f"rivejä muuttuu {rivit}, eri nimiä {len(kaikki)}, yhdistyy olemassa olevaan {yhd}")
    random.seed(7)
    for s, k in sorted(c.items()): print(s, k, len(esim[s]), " | ".join(f"{a[:60]} => {b[:36]}" for a, b in random.sample(sorted(esim[s].items()), min(10, len(esim[s])))))
    print("\n60 SATUNNAISTA"); print("\n".join(f"{a[:80]} => {b[:60]}" for a, b in random.sample(sorted(kaikki.items()), min(n, len(kaikki)))))
