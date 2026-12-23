"""Biisien julkaisuvuodet jo haetuista iTunes-vastauksista (valimuisti/).

    python3 scripts/harvinainen/kerays/biisivuodet.py

Vuosikymmenkysymykset ("Nimeä suomalainen 1980-luvun biisi") tarvitsevat vuoden
jokaiselle artistin biisille. Saman biisin versioista otetaan varhaisin vuosi,
koska kokoelmien ja uusintajulkaisujen päivät ovat myöhempiä.
Kokoelmalta löytyneelle biisille kelpaavat vuosikymmenet artistin ensimmäisestä
julkaisusta alkaen, koska oikeaa vuotta ei tiedetä.
Tulos: data/biisivuodet.json {"suomi"|"ulko": {artisti: {biisi: [alku, loppu]}}}, avaimet
normalisoituina. tee_peli.py yhdistää sen hitit-biisit-listaan.
"""
import glob, json, multiprocessing, os, re, sys

HAKEMISTO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HAKEMISTO)
from biisit_suomi import siivoa  # noqa: E402
from nimet import nrm, slug  # noqa: E402


# Kokoelmalta löytynyt vuosi on kokoelman vuosi, ei biisin.
KOKOELMA = re.compile(r"hitti|parhaat|kokoelma|best|collection|klassik|suur|vuodet|greatest|tähti|valitut|kaikki|unohtumat|"
                      r"anthology|essential|ultimate|gold|platinum|\b[2-9]\d\b|100|live|juhla|remaster|sings|singles", re.I)


def lue(polku):
    with open(polku, encoding="utf-8", errors="ignore") as f:
        alku = f.read(400)
        if "resultCount" not in alku:
            return []
        teksti = alku + f.read()
    try:
        d = json.loads(teksti)
    except ValueError:
        return []
    out = {}
    for r in d.get("results", []):
        nimi, artisti, pvm = r.get("trackName"), r.get("artistName"), r.get("releaseDate")
        if not nimi or not artisti or not pvm or r.get("kind") != "song":
            continue
        k = (slug(artisti), nrm(siivoa(nimi)))
        v = (int(pvm[:4]), int((r.get("trackCount") or 0) >= 18 or bool(KOKOELMA.search(r.get("collectionName") or ""))))
        if k[1] and v[0] > 1900 and v < out.get(k, (9999, 0)):
            out[k] = v
    return list(out.items())


if __name__ == "__main__":
    P = os.path.join(HAKEMISTO, "data", "kerays")
    maa = {}
    for tiedosto, m in (("biisit-suomi.json", "suomi"), ("biisit-maailma.json", "ulko")):
        for lid in json.load(open(os.path.join(P, tiedosto)))["listat"]:
            maa.setdefault(lid.split("-", 1)[1], m)
    vuodet = {}
    with multiprocessing.Pool(4) as pooli:
        for osa in pooli.imap_unordered(lue, glob.glob(os.path.join(HAKEMISTO, "valimuisti", "*.json")), chunksize=50):
            for k, v in osa:
                if v < vuodet.get(k, (9999, 0)):
                    vuodet[k] = v
    ulos = {"suomi": {}, "ulko": {}}
    ensimmainen = {}
    for (artisti, _), (v, _k) in vuodet.items():
        ensimmainen[artisti] = min(v, ensimmainen.get(artisti, 9999))
    for (artisti, biisi), (v, kokoelma) in sorted(vuodet.items()):
        m = maa.get(artisti)
        if m:
            ulos[m].setdefault(artisti, {})[biisi] = [ensimmainen[artisti] if kokoelma else v, v]
    json.dump(ulos, open(os.path.join(HAKEMISTO, "data", "biisivuodet.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    print({m: (len(a), sum(map(len, a.values()))) for m, a in ulos.items()}, len(vuodet))
