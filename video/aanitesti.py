"""Ääntämistesti ääntämissanakirjaa varten (video/aantaminen.json).

    python3 video/aanitesti.py output/aanitesti/ehdokkaat.tsv

Syöte: rivi kerrallaan "nimi<TAB>ehdotus" (ehdotus voi puuttua). Kertoja
sanoo nimen ensin sellaisena kuin videot sen nyt sanoisivat ja heti perään
ehdotetussa asussa. Nimien välissä on selvä tauko. Tulos syötteen viereen:
nimet.mp3 ja numeroitu nimet.md, jossa jokaisen nimen aloitusaika.

Puhe tulee samasta välimuistista kuin videoissa, joten toistoajo ei tilaa
ElevenLabsilta uudestaan.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

import paivittainen as P
from puhe import Kertoja

VALI_PARI = 0.8    # alkuperäinen ... ehdotus
VALI_NIMET = 1.8   # nimestä seuraavaan


def main():
    syote = Path(sys.argv[1])
    rivit = []
    for rivi in syote.read_text(encoding="utf-8").splitlines():
        if rivi.strip():
            nimi, _, ehdotus = rivi.partition("\t")
            rivit.append((nimi.strip(), ehdotus.strip()))
    kertoja = Kertoja(P.VALIMUISTI / "puhe")
    if kertoja.hiljainen:
        raise SystemExit("ELEVENLABS_API_KEY puuttuu.")
    hiljaa = lambda s: np.zeros(int(s * P.SR))
    osat, ajat, t = [hiljaa(0.5)], [], 0.5
    for nimi, ehdotus in rivit:
        ajat.append(t)
        for k, teksti in enumerate([nimi, ehdotus] if ehdotus else [nimi]):
            if k:
                osat.append(hiljaa(VALI_PARI))
                t += VALI_PARI
            r = kertoja.sano(P.sanat(teksti + "."))
            osat.append(r.aani)
            t += r.kesto
        osat.append(hiljaa(VALI_NIMET))
        t += VALI_NIMET
    aani = np.concatenate(osat)
    ulos = syote.with_name("nimet.mp3")
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "a.wav"
        P.kirjoita_wav(np.stack([aani, aani], axis=1) / (np.max(np.abs(aani)) + 1e-9) * 0.9, wav)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(wav), "-af", "loudnorm=I=-16:TP=-1.5",
                        "-ar", "44100", "-b:a", "160k", str(ulos)], check=True)
    md = ["# Ääntämistesti", "", f"Äänitiedosto: `{ulos.name}` ({t:.0f} s). Ensin nimi sellaisena kuin videot "
          "sen nyt sanoisivat, sitten ehdotettu asu. Ilman ehdotusta vain alkuperäinen.", "",
          "| # | Aika | Nimi | Ehdotus |", "|---|---|---|---|"]
    for i, ((nimi, ehdotus), a) in enumerate(zip(rivit, ajat), 1):
        md.append(f"| {i} | {int(a // 60)}:{a % 60:04.1f} | {nimi.replace('|', '/')} | {ehdotus or '(ei ehdotusta)'} |")
    syote.with_name("nimet.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Valmis: {ulos} ({t:.0f} s, {len(rivit)} nimeä)")
    if kertoja.merkkeja:
        print(f"ElevenLabs: {kertoja.merkkeja} merkkiä tilattu.")


if __name__ == "__main__":
    main()
