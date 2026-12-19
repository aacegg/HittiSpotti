#!/usr/bin/env python3
"""Arvausvideoiden (hittispotti-04..06-testi-N) valmistelu.

    cd video/pohjat/arvaus
    python3 valmistele.py

1. Kirjoittaa testi-1.html, testi-2.html ja testi-3.html pohjasta
   pohja.html: biisit.json jaetaan kolmeen kolmen biisin videoon
   (testi-2 = biisit 4-6).
2. Hakee biisien esikuuntelut kansioon aani/ ja kansikuvat kansioon
   kannet/ songs.json:n preview- ja art-kentistä. Ne ovat Applen
   tiedostoja, joten niitä ei versioida (ks. .gitignore).

Sen jälkeen ääni ja kuva, ks. README.md.
"""
import json
import urllib.request
from pathlib import Path

TAALLA = Path(__file__).resolve().parent
JUURI = TAALLA.parent.parent.parent
UA = "Mozilla/5.0 (HittiSpotti-video)"


def lataa(url, kohde):
    if kohde.exists():
        return
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        kohde.write_bytes(r.read())


def main():
    biisit = json.loads((TAALLA / "biisit.json").read_text(encoding="utf-8"))
    pohja = (TAALLA / "pohja.html").read_text(encoding="utf-8")
    for v in range(3):
        osa = biisit[v * 3:v * 3 + 3]
        (TAALLA / f"testi-{v + 1}.html").write_text(
            pohja.replace("__BIISIT__", json.dumps(osa, ensure_ascii=False)), encoding="utf-8")

    songs = {s["id"]: s for s in json.loads((JUURI / "songs.json").read_text(encoding="utf-8"))}
    (TAALLA / "aani").mkdir(exist_ok=True)
    (TAALLA / "kannet").mkdir(exist_ok=True)
    for b in biisit:
        s = songs[b["id"]]
        lataa(s["preview"], TAALLA / "aani" / f"{b['id']}.m4a")
        # Isompi kansi kuin pelissä: video on 1080 leveä.
        lataa(s["art"].replace("300x300", "600x600").replace("100x100", "600x600"),
              TAALLA / "kannet" / f"{b['id']}.jpg")
    print("testi-1..3.html kirjoitettu, äänet ja kannet haettu.")


if __name__ == "__main__":
    main()
