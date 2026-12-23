"""Tarkistaa Harvinaisimman keruutiedoston muodon (ks. KERAYS.md).

    python3 scripts/harvinainen/tarkista_kerays.py data/kerays/<aihe>.json [...]

Tulostaa virheet ja yhteenvedon: kysymykset, sopivien vastausten määrät,
suosituimmat vastaukset. Paluuarvo 1, jos virheitä.
"""
import json, re, sys, unicodedata

PAIKAT = {"suomi", "maailma", "biisit", "lajit", "klassinen", "tapahtumat", "kirjain"}
TUNNISTE = re.compile(r"^[a-z0-9-]{1,40}$")
TAGI = re.compile(r"^[A-Za-z0-9_-]{1,40}$")


def nrm(s):
    s = unicodedata.normalize("NFD", str(s).lower().replace("&", " ja "))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def tayttaa(r, e):
    if any(not set(ryhma) & set(r.get("t", [])) for ryhma in e.get("t", [])):
        return False
    n = nrm(r["n"])
    if e.get("a") and not re.sub(r"^the ", "", n).startswith(e["a"]):
        return False
    if e.get("s") and nrm(e["s"]) not in n:
        return False
    return True


def tarkista(polku):
    virheet = []
    d = json.load(open(polku))
    for k in ("aihe", "lahteet", "listat", "kysymykset"):
        if k not in d:
            virheet.append(f"puuttuu {k}")
    if virheet:
        return virheet
    for lid, rivit in d["listat"].items():
        if not TUNNISTE.match(lid):
            virheet.append(f"listan tunniste {lid!r}")
        nimet = set()
        for r in rivit:
            if not isinstance(r.get("n"), str) or not nrm(r["n"]):
                virheet.append(f"{lid}: tyhjä nimi {r}")
                continue
            if not isinstance(r.get("s"), (int, float)) or r["s"] <= 0:
                virheet.append(f"{lid}: {r['n']}: suosio {r.get('s')!r}")
            for a in r.get("a", []):
                if not isinstance(a, str):
                    virheet.append(f"{lid}: {r['n']}: alias {a!r}")
            for t in r.get("t", []):
                if not isinstance(t, str) or not TAGI.match(t):
                    virheet.append(f"{lid}: {r['n']}: tagi {t!r}")
            nimet.add(nrm(r["n"]))
        if len(nimet) < len(rivit):
            print(f"  huom: {lid}: {len(rivit) - len(nimet)} toistuvaa nimeä (yhdistetään)")
    idt = set()
    for q in d["kysymykset"]:
        qid = q.get("id", "")
        if not TUNNISTE.match(qid):
            virheet.append(f"kysymyksen tunniste {qid!r}")
        if qid in idt:
            virheet.append(f"kysymys kahdesti {qid}")
        idt.add(qid)
        if not str(q.get("k", "")).startswith("Nimeä "):
            virheet.append(f"{qid}: teksti {q.get('k')!r}")
        if q.get("p") not in PAIKAT:
            virheet.append(f"{qid}: paikka {q.get('p')!r}")
        if q.get("l") not in d["listat"]:
            virheet.append(f"{qid}: lista {q.get('l')!r} puuttuu")
            continue
        sopivat = [r for r in d["listat"][q["l"]] if nrm(r.get("n", "")) and tayttaa(r, q.get("e", {}))]
        if len(sopivat) < (8 if q.get("albumi") else 30):
            virheet.append(f"{qid}: vain {len(sopivat)} sopivaa vastausta")
        q["_n"] = len(sopivat)
        q["_kärki"] = [r["n"] for r in sorted(sopivat, key=lambda r: -r.get("s", 0))[:5]]
    print(f"{polku}: {len(d['listat'])} listaa, {sum(len(v) for v in d['listat'].values())} riviä, "
          f"{len(d['kysymykset'])} kysymystä")
    for q in d["kysymykset"][:400]:
        if "_n" in q:
            print(f"  {q['p']:10} {q['id']:40} {q['_n']:6}  {', '.join(q['_kärki'])}{'  (vajaa)' if q.get('vajaa') else ''}")
    return virheet


if __name__ == "__main__":
    kaikki = []
    for polku in sys.argv[1:]:
        v = tarkista(polku)
        for x in v[:50]:
            print("VIRHE", x)
        kaikki += v
    print("OK" if not kaikki else f"{len(kaikki)} virhettä")
    sys.exit(1 if kaikki else 0)
