#!/usr/bin/env python3
"""Päivittäisen videon äänitehosteet ElevenLabsin Sound Effects -rajapinnalla.

    python3 video/tee_tehosteet.py            tekee puuttuvat
    python3 video/tee_tehosteet.py --uudet    tekee kaikki uudestaan

Tulokset ovat repossa (video/aanet/), joten niitä ei generoida joka
ajossa. Ei klikkaus- eikä kilahdusääniä (video/TYYLI.md); miksaus
(video/paivittainen.py) pitää ne puhetta hiljempänä eikä soita niitä
pätkien aikana.

Vaatii ELEVENLABS_API_KEY:n.
"""
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

KANSIO = Path(__file__).resolve().parent / "aanet"
EFEKTIT = {
    # 3-2-1-laskennan aikana
    "jannite": ("Soft, low cinematic riser, gently swelling tension, warm synth pad and airy noise slowly building up, "
                "smooth, no clicks, no percussion, no impacts", 1.6),
    # kansikuvan paljastuessa
    "paljastus": ("Low, soft, deep whoosh, smooth airy swoosh with gentle low-end, mellow and warm, no clicks, "
                  "no impact, no chime", 1.2),
    # biisien välissä
    "suhahdus": ("Light, soft, short swish of air, gentle breathy transition sound, very subtle, no clicks, no impact",
                 0.8),
}


def main():
    avain = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not avain:
        raise SystemExit("ELEVENLABS_API_KEY puuttuu.")
    KANSIO.mkdir(exist_ok=True)
    for nimi, (teksti, kesto) in EFEKTIT.items():
        kohde = KANSIO / f"{nimi}.mp3"
        if kohde.exists() and "--uudet" not in sys.argv:
            continue
        req = urllib.request.Request(
            "https://api.elevenlabs.io/v1/sound-generation?output_format=mp3_44100_128",
            data=json.dumps({"text": teksti, "duration_seconds": kesto, "prompt_influence": 0.6}).encode(),
            headers={"xi-api-key": avain, "content-type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                kohde.write_bytes(r.read())
        except urllib.error.HTTPError as e:
            raise SystemExit(f"ElevenLabs vastasi {e.code}: {e.read().decode(errors='replace')[:300]}")
        print(f"{kohde.name} tehty")


if __name__ == "__main__":
    main()
