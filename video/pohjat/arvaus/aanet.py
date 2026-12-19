import json, subprocess, sys
import numpy as np
sys.path.insert(0, "../mainokset")
from aanet import Miksaus, matto, nappaus, humahdus, napsautus, onnistui, kello, kirjoita, SR

HOOK, LOHKO, VASTAUS, LASKENTA = 2.4, 16.3, 13.2, 11.6
KLIPIT = [[0.8, 1.5], [3.6, 4.5], [6.8, 9.1]]
PITUUDET = [0.1, 0.5, 2.0]


def lue(polku):
    raaka = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", polku, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                           capture_output=True, check=True).stdout
    x = np.frombuffer(raaka, dtype=np.float32).astype(float)
    # Alun hiljaisuus pois, kuten pelissä.
    kynnys = 0.02 * np.max(np.abs(x))
    i = int(np.argmax(np.abs(x) > kynnys))
    # Biisit eri vuosikymmeniltä ovat eri voimakkuisia. Tasataan tehollisarvo
    # pätkäalueelta, jottei 60-luvun biisi kuulu hiljaisempana kuin uusi.
    rms = np.sqrt(np.mean(x[i:i + 5 * SR] ** 2)) + 1e-9
    x = x * (0.18 / rms)
    return np.clip(x, -1, 1), i


def pala(x, alku, kesto, hiv=0.012):
    s = x[alku:alku + int(kesto * SR)].copy()
    h = int(hiv * SR)
    s[:h] *= np.linspace(0, 1, h)
    s[-h:] *= np.linspace(1, 0, h)
    return s


def tee(v, biisit):
    kesto = HOOK + len(biisit) * LOHKO + 3.6
    m = Miksaus(kesto)
    # Koukku ja loppu: lyhyt tunnari
    for t0, juuret in ((0.0, [57, 53]), (kesto - 3.6, [53, 55, 57])):
        for j, r in enumerate(juuret):
            m.lisaa(matto([r + 12, r + 16, r + 19], 1.3), t0 + j * 1.2, 0.3)
            for k in range(6):
                m.lisaa(nappaus(r + 24 + [0, 7, 4, 12, 7, 4][k]), t0 + j * 1.2 + k * 0.2, 0.22)
    m.lisaa(onnistui(81), kesto - 3.5, 0.35)
    for i, b in enumerate(biisit):
        x, alku = lue(f"aani/{b['id']}.m4a")
        t0 = HOOK + i * LOHKO
        m.lisaa(humahdus(), t0 - 0.25, 0.4)
        for (a1, a2), p in zip(KLIPIT, PITUUDET):
            for a in (a1, a2):
                m.lisaa(pala(x, alku, p), t0 + a, 0.9)
        for k in range(3):
            m.lisaa(nappaus(64 + k * 2, 0.25), t0 + LASKENTA + k * 0.5, 0.3)
        m.lisaa(pala(x, alku, LOHKO - VASTAUS - 0.3, hiv=0.4), t0 + VASTAUS, 0.85)
    kirjoita(m, f"testi-{v}.wav")


if __name__ == "__main__":
    b = json.load(open("biisit.json"))
    for v in range(3):
        tee(v + 1, b[v * 3:v * 3 + 3])
        print("testi", v + 1)
