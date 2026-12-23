"""Harvinaisimman keruu: arkiset sanakysymykset, joihin osaa vastata ilman musiikkitietoa.

    python3 scripts/harvinainen/kerays/sanat.py

Vastaukset ovat yleiskielen sanoja ja ne on kirjoitettu käsin (yleissanasto,
ks. sanat_sanasto.py). Monikkomuodot lisätään aliaksiksi koneellisesti.
Tulos: scripts/harvinainen/data/kerays/sanat.json
"""
import json, os, re, sys, unicodedata

HAK = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HAK)
from sanat_sanasto import KYSYMYKSET  # noqa: E402

ULOS = os.path.join(os.path.dirname(HAK), "data", "kerays", "sanat.json")
VOKAALIT = "aeiouyäö"


def nrm(s):
    s = unicodedata.normalize("NFD", str(s).lower().replace("&", " ja "))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def monikot(s):
    """Todennäköiset monikon nominatiivit. Väärät muodot eivät haittaa, koska niitä ei kirjoita kukaan."""
    alku, _, w = s.rpartition(" ")
    if len(w) < 3 or not w.islower() and not w.istitle() or w[-1] in "0123456789":
        return []
    a = "ä" if not re.search("[aou]", w.split("-")[-1][-5:]) else "a"
    m = []
    if w.endswith("nen"):
        m = [w[:-3] + "set"]
    elif w.endswith(("as", "äs")):
        m = [w[:-1] + w[-2] + "t", w[:-2] + w[-2] + "kset"]
        for h, v in (("ng", "nk"), ("mm", "mp"), ("nn", "nt"), ("ll", "lt"), ("rr", "rt"), ("d", "t"), ("v", "p")):
            i = w[:-2].rfind(h)
            if i >= len(w) - 5 and i > 0:
                m.append(w[:i] + v + w[i + len(h):-1] + w[-2] + "t")
        for k in "kpt":
            if w[-3] == k:
                m.append(w[:-3] + k + k + w[-2] * 2 + "t")
    elif w.endswith(("us", "ys", "os", "ös")):
        m = [w[:-1] + "kset", w[:-1] + "det"]
    elif w.endswith("is"):
        m = [w[:-1] + "kset", w[:-1] + "it", w + "et"]
    elif w.endswith("in"):
        m = [w[:-1] + "met", w + "it"]
    elif w.endswith(("el", "en", "ar", "er", "al", "or", "on", "an", "un", "ik", "ng", "ck", "rt", "ff", "ss", "us")):
        m = [w + "it"]
    elif w[-1] in VOKAALIT:
        m = [w + "t"]
        r, v = w[:-1], w[-1]
        for h, h2 in (("kk", "k"), ("pp", "p"), ("tt", "t"), ("nk", "ng"), ("mp", "mm"), ("nt", "nn"),
                      ("lt", "ll"), ("rt", "rr"), ("ht", "hd"), ("k", ""), ("p", "v"), ("t", "d")):
            if r.endswith(h):
                m.append(r[: -len(h)] + h2 + v + "t")
                break
        if v == "i":
            m += [r + "et", r + "et"]
            if r.endswith("s"):
                m.append(r[:-1] + "det")
        if v == "e":
            m.append(w + "et")
            for h, h2 in (("k", "kk"), ("t", "tt"), ("p", "pp"), ("d", "t"), ("v", "p"), ("", "")):
                if r.endswith(h):
                    m.append(r[: len(r) - len(h)] + h2 + "eet")
                    break
    else:
        m = [w + "it"]
    return [(alku + " " if alku else "") + x for x in m]


def rivit(osat):
    r, hae = [], {}
    for osa in osat:
        for kohta in re.split(r"[;\n]", osa):
            x = [y.strip() for y in kohta.split("|") if y.strip() and nrm(y)]
            if not x:
                continue
            k = hae.get(nrm(x[0]))
            if k is None:
                k = len(r)
                r.append({"n": x[0], "a": []})
                hae[nrm(x[0])] = k
                x = x[1:]
            for a in x:
                if nrm(a) not in hae:
                    hae[nrm(a)] = k
                    r[k]["a"].append(a)
    for k, v in enumerate(r):
        for x in [v["n"]] + list(v["a"]):
            for m in monikot(x):
                if nrm(m) not in hae:
                    hae[nrm(m)] = k
                    v["a"].append(m)
    ulos = []
    for i, v in enumerate(r):
        o = {"n": v["n"], "s": round(3000 / (i + 2), 3), "t": []}
        if v["a"]:
            o["a"] = v["a"]
        ulos.append(o)
    return ulos


def main():
    listat, kys = {}, []
    for qid, teksti, paikka, osat in KYSYMYKSET:
        listat[qid] = rivit(osat)
        kys.append({"id": qid, "k": teksti, "l": qid, "p": paikka, "vajaa": True})
    json.dump({"aihe": "sanat", "lahteet": ["käsin koottu yleissanasto"], "listat": listat, "kysymykset": kys},
              open(ULOS, "w"), ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
