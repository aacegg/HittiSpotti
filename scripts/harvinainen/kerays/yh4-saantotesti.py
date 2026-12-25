"""Testaa yh4-saantokorjaukset.txt:n ehdotukset: mitkä osumat poistuvat koko datasta."""
import re, sys
from pathlib import Path
J = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(J))
import biisisaannot as B
from nimet import nrm
alku = (J / "biisisaannot.py").read_text()
P = [(r"\w+toista", r"(?!muis|viras|\w*luon)\w+toista"), (r"(?!yks)\w+mies", r"(?!yks|(?:com|ho|huo)mies\Z)\w+mies"), (r"unelm\w*|haave\w*", r"unelm\w*|haave(?!ri)\w*"),
     (r"|\w+hattu|", r"|(?!sahattu|vihattu|uhattu|rahattu)\w+hattu|"), (r'fi=r"enkel\w*|', r'fi=r"enkel(?!beck)\w*|'), (r'ei=r"\bfruit fl', r'ei=r"\b(?:john|jon|sean|julian) lennon|\blennon elää|\bfruit fl'),
     (r'ei=r"\bkaikuu"', r'ei=r"\bkaikuu|\bkaikkonen"'), (r"|ihmis\w+", r"|ihmis(?!ä\b)\w+")]
uusi = alku
for a, b in P:
    print(alku.count(a), a); uusi = uusi.replace(a, b)
ns = {"__name__": "u", "__file__": str(J / "biisisaannot.py")}; exec(compile(uusi, "u", "exec"), ns)
L, K = B.lataa(J / "valimuisti/peli2"); biisit, tun = B.kokoa(L, nrm, {q["l"] for q in K})
for av, x in biisit.items():
    if not B.kunnossa(x["nimi"]): continue
    b = B.Biisi(x["nimi"], "fi" in x["maat"], "ulk" in x["maat"], tun, (), "", x["listat"])
    for k in ("nimet-numero", "r8-biisi-nainen-mies", "nimet-dream", "nimet-vaate", "nimet-enkeli", "s8-biisi-lento", "s8-biisi-kaikki", "s8-biisi-ihmiset", "nimet-ammatti"):
        v, u = B._sana(k, b), ns["_sana"](k, b)
        if v != u: print("-" if v else "+", k, "|", x["nimi"])
