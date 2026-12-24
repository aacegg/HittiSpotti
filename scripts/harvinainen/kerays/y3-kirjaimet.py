"""Kokoaa data/korjaukset/y3-kirjaimet.json: kirjainlistoilta puuttuvat vastaukset.
Käsin valitut + samat kappaleet pelin muista listoista (esim. "The ..." -biisit puuttuivat T-kysymyksestä)."""
import json, re, unicodedata
# Huom: vertaa kopioon valimuisti/peli2; jos kopio päivitetään, jo lisätyt nimet jäävät pois tuloksesta. Älä siis aja uudelleen.
from pathlib import Path
H = Path(__file__).resolve().parents[1]
P = H / "valimuisti/peli2"

def rivit(l):
    p = P / l
    fs = sorted(p.iterdir()) if p.is_dir() else [P / f"{l}.json"]
    return [r for f in fs for r in json.loads(f.read_text())]

def nrm(s):
    s = unicodedata.normalize("NFKD", s.lower().replace("ø", "o").replace("’", "'"))
    s = "".join(c for c in s if not unicodedata.combining(c)).replace("'", "")
    return re.sub(r"^the ", "", re.sub(r"\s+", " ", re.sub(r"[^\w&]+", " ", s)).strip())

lisaa, alias = {}, {}
UUDET = []
def L(lista, n, sijalle, t=(), a=()):
    k = lisaa.setdefault(lista, {})
    if n not in k:
        k[n] = {"n": n, "sijalle": sijalle, **({"a": list(a)} if a else {}), **({"t": list(t)} if t else {})}

def puuttuvat(kohde, lahteet, ehto):
    on = {nrm(r[0]) for r in rivit(kohde)} | {nrm(r[2]) for r in rivit(kohde)}
    m = {}
    for l in lahteet:
        for r in rivit(l):
            if nrm(r[2]) not in on and re.search(ehto, r[2], re.I):
                m.setdefault(nrm(r[2]), [r[2], 0]); m[nrm(r[2])][1] = max(m[nrm(r[2])][1], r[3])
    return [n for n, _ in sorted(m.values(), key=lambda x: -x[1])]

# --- Käsin: kärki ja artistit
exec((Path(__file__).with_name("y3-kasin.py")).read_text())

# --- Ulkomaiset biisit: The-alkuiset ja muut puuttuvat hitit
U = ["perinne-ulk-mies", "perinne-ulk-nainen", "perinne-ulk-yhtye", "biisit-abba", "biisit-queen", "biisit-the-beatles",
     "laulut-elo-disney", "teema-eurodance-biisi"] + sorted({p.name.replace(".json", "") for p in P.iterdir()
     if re.match(r"(ulkom-.*biisi$|bm-)", p.name.replace(".json", ""))})
EI = {nrm(x) for x in ("Paratiisi", "Alla Koivupuun", "Alla vaahterapuun", "Anna mun bailaa", "Kulkurin valssi", "Akselin ja Elinan häävalssi")}
for i, n in enumerate(puuttuvat("uudet-kirjain-ulk", U, r"^(the |[skmtphal])")):
    if nrm(n) not in EI and not re.search(r"\(theme|main title|/ ", n, re.I):
        L("uudet-kirjain-ulk", n, 600 + 10 * i)
# --- Suomalaiset biisit: lasten-, kansan-, isänmaalliset laulut, tangot, UMK
VIERAS = re.compile(r"\b(the|an?|and|my|of|you|your|with|on the|to|is|in|little|one|two|three|der|die|das|ein|eine|und|ist|sich|en|et|la|le|les|el|els|de|il|un|une|det|och|vi|i|af|jack|john|peter|mary|sprat|jingle|pat-a-cake|baby|old|see|she|he|be|humpty|hickory|polly|yankee|frère|frere|au clair|alle|mein|wer|zum|im|zwei|hänschen|sleep|happy|birthday|twinkle|star|lullaby|piper|poll|pumpkin|sov|jag|froh|klappert|ladybird|schnappi|moriaantje|margery|waruno|bandura|mann|child|cole|hubbard|rigby|kanaka|jeg|khodyt|diddle|a ram sam sam|hine|hyd|akai|krokodil|hör|mama|maman|papa|taiyaki-kun|evening|lovely)\b", re.I)
EIF = {"humppaveikot", "margaritaville", "ayrton senna", "haeffner", "klami", "malmsten", "trad preussi"}
for l, s in (("laulut-lasten", 1500), ("tapahtumat-umk-biisit", 3000), ("laulut-isanmaa", 6000), ("laulut-kansan", 7000), ("perinne-tangot", 8000)):
    for kohde, e in (("uudet-kirjain-fi", r"^[skmtphalä]"), ("perinne-biisit-fi", r"^[vjeoö]")):
        for i, n in enumerate(puuttuvat(kohde, [l], e)):
            n = re.split(r"\s*[–=]\s+", n)[1 if "– " in n else 0].strip()   # "Esittäjä– Laulu", "Laulu = Sång"
            if nrm(n) in EIF or not re.search(e, n, re.I) or (l != "tapahtumat-umk-biisit" and VIERAS.search(n)):
                continue
            L(kohde, n, s + 5 * i)
# Virret, humpat, marssit, juoma- ja joululaulut: vain selvästi suomenkieliset nimet
def suomea(n):
    sanat = re.findall(r"[^\W\d]+", n.lower())
    return (not VIERAS.search(n) and not re.search(r"[wqxczåøéñíb]|sh|th|ck|gh|ph|\bop\b", n.lower())
            and bool(re.search(r"aa|ee|ii|oo|uu|ä|ö|kk|tt|pp|ll|nn|ss|uo|ie|humppa|polkka|marssi|laulu|ilta|joulu|kalja|kossu|krapula", n.lower()))
            and all(re.search(r"(?:[aeiouyäö]|[aeiouyäö][nst]|[aeiouyäö]l|kin)$", x) for x in sanat))
for l, s in (("teema-humppa", 4000), ("teema-juomalaulu", 1500), ("teema-virsi", 4000), ("tilanne-marssi", 4500), ("laulut-joulu", 5000)):
    for kohde, e in (("uudet-kirjain-fi", r"^[skmtphalä]"), ("perinne-biisit-fi", r"^[vjeoö]")):
        for i, n in enumerate(x for x in puuttuvat(kohde, [l], e) if suomea(x)):
            L(kohde, n, s + 10 * i); UUDET.append(n)
B = [p.name.replace(".json", "") for p in sorted(P.iterdir()) if p.name.startswith("biisit-") and not re.search("abba|queen|beatles", p.name)]
for kohde, e, muu in (("uudet-kirjain-fi", r"^(the |[skmtphalä])", "perinne-biisit-fi"), ("perinne-biisit-fi", r"^[vjeoö]", "uudet-kirjain-fi")):
    for i, n in enumerate(puuttuvat(kohde, B + [muu], e)):
        if n.lower().startswith("the ") and any(nrm(n) == nrm(x) for x in lisaa["uudet-kirjain-ulk"]):
            continue        # suomalaisen artistin cover ulkomaisesta hitistä
        L(kohde, n, 2500 + 10 * i)
# --- Artistin viimeinen kirjain: suomalaiset, jotka puuttuvat
for k in "aino":
    for l in ("suomalaiset", "suomi-artistit"):
        for i, n in enumerate(puuttuvat(f"s8-artisti-loppuu-{k}", [l], k + "!?$")):
            L(f"s8-artisti-loppuu-{k}", n, 700 + 3 * i)

ulos = {"lisaa": {l: list(k.values()) for l, k in lisaa.items()}, "alias": alias}
(H / "data/korjaukset/y3-kirjaimet.json").write_text(json.dumps(ulos, ensure_ascii=False, indent=0))
print({l: len(k) for l, k in lisaa.items()})

import sys
if "-u" in sys.argv: print(len(UUDET), "; ".join(UUDET))
