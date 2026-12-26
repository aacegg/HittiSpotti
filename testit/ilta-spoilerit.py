"""Iltavideoiden spoilerisuojat: viikon vaikein ei voi koskaan olla julkaisupäivän
oma päivän biisi eikä mikään tulevista (video julkaistaan klo 19 pelin ollessa käynnissä).

    python3 testit/ilta-spoilerit.py
"""
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "video"))
import ilta  # noqa: E402

virheet = 0


def tarkista(ehto, viesti):
    global virheet
    if not ehto:
        virheet += 1
        print("VIRHE:", viesti)


def paivat(alku, n):
    d = date.fromisoformat(alku)
    return [(d + timedelta(days=i)).isoformat() for i in range(n)]


kaikki = paivat("2026-11-01", 150)
# Oikea ajo: illalla tehdään huomisen (julkaisupäivän) video.
for tanaan in paivat("2026-12-01", 60):
    pvm = (date.fromisoformat(tanaan) + timedelta(days=1)).isoformat()
    sall = ilta.vaikein_paivat(pvm, tanaan, kaikki)
    tarkista(sall, f"{pvm}: ei yhtään sallittua päivää")
    tarkista(all(k < tanaan for k in sall), f"{pvm}: mukana ajopäivä tai tuleva ({sall[-1]})")
    tarkista(max(sall) == (date.fromisoformat(pvm) - timedelta(days=2)).isoformat(), f"{pvm}: viimeinen {max(sall)}")
    tarkista(min(sall) == (date.fromisoformat(pvm) - timedelta(days=7)).isoformat(), f"{pvm}: ensimmäinen {min(sall)}")
# Ajo etukäteen tai testiajo tulevalle päivälle: ei koskaan ajohetken kuluvaa tai tulevia päiviä.
for tanaan in paivat("2026-12-01", 40):
    for ero in range(0, 10):
        pvm = (date.fromisoformat(tanaan) + timedelta(days=ero)).isoformat()
        sall = ilta.vaikein_paivat(pvm, tanaan, kaikki)
        tarkista(all(k < tanaan and k < pvm for k in sall), f"ajo {tanaan}, julkaisu {pvm}: {sall}")

# Suljetut: julkaisupäivän ja tulevien päivien biisit sekä eilinen (aamuvideo) ovat aina pois.
pvm = (date.today() + timedelta(days=1)).isoformat()
suljetut = ilta.suljetut(pvm)
koodi = """
import("./scripts/arkisto.mjs").then((m) => {
  const l = m.laskin(null), ark = m.lueArkisto().paivat, k = process.argv[1];
  console.log(JSON.stringify((ark[k] ? ark[k].b : l.biisit(k)).map((s) => s.id)));
});"""
import json, subprocess  # noqa: E401,E402
for k in [pvm] + paivat(pvm, 30)[1::7]:
    t = subprocess.run(["node", "-e", koodi, k], cwd=ilta.P.JUURI, capture_output=True, text=True, check=True)
    tarkista(set(json.loads(t.stdout)) <= suljetut, f"päivän {k} biisit puuttuvat suljetuista")

print("ilta-spoilerit: OK" if not virheet else f"ilta-spoilerit: {virheet} virhettä")
sys.exit(1 if virheet else 0)
