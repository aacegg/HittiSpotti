"""Epäilyttävät julkaisuvuodet: biisi kokoelmalevyllä, jonka oma vuosi on
sama kuin katalogin vuosi.

Generaattori käyttää aina samaa vuotta kuin peli (katalogi.json:n year),
ei iTunesin julkaisupäivää. Tämä moduuli vain tunnistaa vuodet, jotka voivat
olla kokoelman eivätkä biisin: kumpi on vanhempi -video jättää ne pois, ja
`python3 video/kokoelmat.py` listaa ne ylläpitäjälle. Vuosia ei muuteta.

Levytiedot haetaan iTunesin lookup-rajapinnasta (raidan levy ja levyn oma
julkaisupäivä) ja tallennetaan välimuistiin
output/.valimuisti/itunes_albumit.json.
"""
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

JUURI = Path(__file__).resolve().parent.parent
ALBUMIT = JUURI / "output" / ".valimuisti" / "itunes_albumit.json"

KOKOELMA = re.compile(
    r"suosik|parhaat|parasta\b(?! elämää)|\bbest\b|greatest|kokoelma|collection|essential|anthology|antologia"
    r"|\bhitit\b|hittejä|\bhits\b|tähtisarja|kultaiset|ikivihre|klassikot|classics"
    r"|\bsinglet\b|\bsingles\b|\d+\s*(?:laulua|biisiä|kappaletta|klassikkoa|iskelmää)"
    r"|\b(?:19|20)\d\d\s*[-–]\s*(?:19|20)\d\d\b|kaikkien aikojen|finnhits",
    re.I)
VARIOUS = re.compile(r"various|eri esittäjiä|useita esittäjiä", re.I)


def _hae(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (HittiSpotti-video)"})
    for yritys in range(4):
        try:
            return json.load(urllib.request.urlopen(req, timeout=60))
        except Exception:
            time.sleep(5 * (yritys + 1))
    raise RuntimeError("iTunes lookup ei vastannut")


def levytiedot(idt):
    """{str(id): {albumi, albumiartisti, levyn_pvm}} välimuistista, puuttuvat haetaan."""
    tiedot = json.loads(ALBUMIT.read_text()) if ALBUMIT.exists() else {}
    puuttuu = [str(i) for i in idt if not (tiedot.get(str(i)) or {}).get("levyn_pvm")]
    muuttui = False
    for k in range(0, len(puuttuu), 150):
        d = _hae("https://itunes.apple.com/lookup?id=" + ",".join(puuttuu[k:k + 150]) + "&country=fi")
        for r in d.get("results", []):
            if r.get("wrapperType") == "track":
                tiedot.setdefault(str(r["trackId"]), {}).update(
                    albumi=r.get("collectionName"), albumiartisti=r.get("collectionArtistName") or r.get("artistName"),
                    kokoelma_id=r.get("collectionId"))
                muuttui = True
        time.sleep(1)
    levyt = sorted({v["kokoelma_id"] for k, v in tiedot.items() if k in puuttuu and v.get("kokoelma_id")})
    for k in range(0, len(levyt), 150):
        d = _hae("https://itunes.apple.com/lookup?id=" + ",".join(map(str, levyt[k:k + 150])) + "&country=fi")
        pvm = {r["collectionId"]: (r.get("releaseDate") or "")[:10] for r in d.get("results", [])
               if r.get("wrapperType") == "collection"}
        for v in tiedot.values():
            if v.get("kokoelma_id") in pvm:
                v["levyn_pvm"] = pvm[v["kokoelma_id"]]
        time.sleep(1)
    if muuttui:
        ALBUMIT.parent.mkdir(parents=True, exist_ok=True)
        ALBUMIT.write_text(json.dumps(tiedot, ensure_ascii=False))
    return tiedot


def on_kokoelma(tieto):
    if not tieto or not tieto.get("albumi"):
        return None
    return bool(KOKOELMA.search(tieto["albumi"]) or VARIOUS.search(tieto.get("albumiartisti") or ""))


def epailyttava(biisi, tiedot):
    """True, jos vuosi voi olla kokoelman: levy on kokoelma ja sen oma vuosi on
    sama kuin katalogin vuosi. Myös tuntematon levy lasketaan epäilyttäväksi."""
    t = tiedot.get(str(biisi["id"]))
    kok = on_kokoelma(t)
    if kok is None or not t.get("levyn_pvm"):
        return True
    return kok and int(t["levyn_pvm"][:4]) == biisi["year"]


if __name__ == "__main__":
    kat = json.loads((JUURI / "katalogi.json").read_text(encoding="utf-8"))
    tiedot = levytiedot([s["id"] for s in kat])
    rivit = [s for s in kat if epailyttava(s, tiedot)]
    arv = [s for s in rivit if s.get("peli") is not False]
    print(f"Epäilyttäviä vuosia {len(rivit)} / {len(kat)} (arvattavia {len(arv)}).")
    if "--lista" in sys.argv:
        for s in sorted(rivit, key=lambda s: (s.get("peli") is False, s["artist"], s["year"])):
            t = tiedot.get(str(s["id"])) or {}
            print(f"{'peli' if s.get('peli') is not False else 'täyte'}\t{s['tier']}\t{s['artist']}\t{s['title']}"
                  f"\t{s['year']}\t{t.get('albumi') or '?'}")
