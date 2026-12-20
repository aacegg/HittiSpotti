"""Kertojan puhe: ElevenLabsin with-timestamps-rajapinta.

Jokainen repliikki on lista osia (puhe, näyttö):

    [("Vain", None), ("kaksitoista prosenttia", "12 %"), ...]

`puhe` menee puhesyntetisaattorille sellaisenaan. Tekstitys näyttää sanan
kerrallaan; jos osalla on `näyttö`, koko osa näkyy yhtenä sanana sen
muodossa (luvut numeroina, "hittispotti piste fi" osoitteena).

Ajat tulevat ElevenLabsin merkkikohtaisista aikaleimoista, joten tekstitys
osuu puheeseen. Ilman API-avainta (tai valinnalla --ei-puhetta) tehdään
hiljainen arvio samoilla rakenteilla: video ajoittuu kuin puhetta olisi, ja
tekstitykset näkyvät arvioiduissa kohdissa.

Ympäristömuuttujat:
    ELEVENLABS_API_KEY    pakollinen oikealle puheelle
    ELEVENLABS_VOICE_ID   ääni (oletus OLETUSAANI)
    ELEVENLABS_MODEL      malli (oletus eleven_v3)
"""
import base64
import hashlib
import json
import os
import subprocess
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

SR = 44100
OLETUSAANI = "3OArekHEkHv5XvmZirVD"   # Christoffer Weiss, natiivi suomi (Voice Library)
OLETUSMALLI = "eleven_v3"
ASETUKSET = {"stability": 0.4, "similarity_boost": 0.8, "style": 0.35, "use_speaker_boost": True}
# eleven_v3 hyväksyy vakaudeksi vain 0.0 (luova), 0.5 (luonteva) tai 1.0 (vakaa).
ASETUKSET_V3 = {"stability": 0.5, "similarity_boost": 0.8}
# Arvio ilman puhetta: suomenkielinen kertoja puhuu noin 15 merkkiä sekunnissa.
MERKKIA_SEKUNNISSA = 15.0


@dataclass
class Repliikki:
    teksti: str                       # syntetisaattorille mennyt teksti
    aani: np.ndarray                  # mono, SR
    kesto: float
    sanat: list = field(default_factory=list)   # [{"w", "a", "b"}], ajat repliikin alusta


def _tokenit(osat):
    """Koko teksti ja tekstityksen sanat merkkiväleineen."""
    teksti, tokenit = "", []
    for puhe, naytto in osat:
        if teksti:
            teksti += " "
        alku = len(teksti)
        teksti += puhe
        if naytto is not None:
            tokenit.append((naytto, alku, len(teksti)))
            continue
        i = alku
        for sana in puhe.split(" "):
            if sana:
                tokenit.append((sana, i, i + len(sana)))
            i += len(sana) + 1
    return teksti, tokenit


def _sanat(tokenit, alut, loput):
    out = []
    for w, a, b in tokenit:
        if a >= len(alut):
            break
        out.append({"w": w, "a": float(alut[a]), "b": float(loput[min(b, len(loput)) - 1])})
    return out


def _dekoodaa(data):
    raaka = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", "-", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                           input=data, capture_output=True, check=True).stdout
    return np.frombuffer(raaka, dtype=np.float32).astype(np.float64)


class Kertoja:
    def __init__(self, valimuisti, hiljainen=False):
        self.avain = os.environ.get("ELEVENLABS_API_KEY", "").strip()
        self.aani = os.environ.get("ELEVENLABS_VOICE_ID", "").strip() or OLETUSAANI
        self.malli = os.environ.get("ELEVENLABS_MODEL", "").strip() or OLETUSMALLI
        self.hiljainen = hiljainen or not self.avain
        self.valimuisti = Path(valimuisti)
        self.merkkeja = 0   # ElevenLabsilta tilatut merkit tässä ajossa

    def sano(self, osat):
        teksti, tokenit = _tokenit(osat)
        if self.hiljainen:
            n = len(teksti)
            alut = [i / MERKKIA_SEKUNNISSA for i in range(n)]
            loput = [(i + 1) / MERKKIA_SEKUNNISSA for i in range(n)]
            kesto = n / MERKKIA_SEKUNNISSA + 0.15
            return Repliikki(teksti, np.zeros(int(kesto * SR)), kesto, _sanat(tokenit, alut, loput))
        aani, kohdistus = self._hae(teksti)
        alut = kohdistus["character_start_times_seconds"]
        loput = kohdistus["character_end_times_seconds"]
        if len(kohdistus["characters"]) != len(teksti):
            raise SystemExit("ElevenLabsin aikaleimat eivät vastaa tekstiä.")
        # Puheen loppuun ei jätetä ylimääräistä hiljaisuutta: ajoitus
        # perustuu siihen, milloin viimeinen äänne loppuu.
        kesto = min(len(aani) / SR, float(loput[-1]) + 0.12)
        return Repliikki(teksti, aani[:int(kesto * SR)], kesto, _sanat(tokenit, alut, loput))

    def _hae(self, teksti):
        asetukset = ASETUKSET_V3 if self.malli.startswith("eleven_v3") else ASETUKSET
        avain = hashlib.sha1(json.dumps([self.aani, self.malli, asetukset, teksti]).encode()).hexdigest()[:20]
        self.valimuisti.mkdir(parents=True, exist_ok=True)
        mp3, js = self.valimuisti / f"{avain}.mp3", self.valimuisti / f"{avain}.json"
        if not (mp3.exists() and js.exists()):
            runko = {"text": teksti, "model_id": self.malli, "voice_settings": asetukset}
            if "v2_5" in self.malli or self.malli.startswith("eleven_v3"):
                runko["language_code"] = "fi"
            req = urllib.request.Request(
                f"https://api.elevenlabs.io/v1/text-to-speech/{self.aani}/with-timestamps?output_format=mp3_44100_128",
                data=json.dumps(runko).encode(), method="POST",
                headers={"xi-api-key": self.avain, "content-type": "application/json", "accept": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=120) as r:
                    vast = json.load(r)
            except urllib.error.HTTPError as e:
                raise SystemExit(f"ElevenLabs vastasi {e.code}: {e.read().decode(errors='replace')[:400]}")
            mp3.write_bytes(base64.b64decode(vast["audio_base64"]))
            js.write_text(json.dumps(vast["alignment"]), encoding="utf-8")
            self.merkkeja += len(teksti)
        return _dekoodaa(mp3.read_bytes()), json.loads(js.read_text(encoding="utf-8"))
