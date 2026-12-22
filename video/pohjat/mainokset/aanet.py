"""Mainosvideoiden musiikki ja ääniefektit, kokonaan syntetisoituna.

    python3.13 aanet.py a|b|c

Ei näytteitä eikä lainattua musiikkia: rummut, basso, soinnut ja
melodia lasketaan tässä, joten tekijänoikeuksia ei ole kenelläkään muulla.
"""
import sys
import wave
import numpy as np

try:
    from scipy.signal import butter, lfilter
except ImportError:  # pragma: no cover - ympäristö ilman scipyä
    butter = lfilter = None

SR = 44100
rng = np.random.default_rng(7)


def hz(n):
    return 440 * 2 ** ((n - 69) / 12)


def _suodin_fft(x, f, tyyppi, aste):
    """Butterworthin vahvistuskäyrä taajuustasossa, kun scipyä ei ole.
    Vaihe on nolla eikä Butterworthin oma, mutta korvin ero on olematon."""
    n = len(x)
    if n == 0:
        return x
    X = np.fft.rfft(x)
    fr = np.fft.rfftfreq(n, 1 / SR)
    fr[0] = 1e-9

    def ala(fc):
        return 1 / np.sqrt(1 + (fr / fc) ** (2 * aste))

    def yla(fc):
        return 1 / np.sqrt(1 + (fc / fr) ** (2 * aste))

    if tyyppi == "low":
        g = ala(f)
    elif tyyppi == "high":
        g = yla(f)
    else:
        g = yla(f[0]) * ala(f[1])
    return np.fft.irfft(X * g, n)


def suodin(x, f, tyyppi="low", aste=2):
    if butter is None:
        return _suodin_fft(x, f, tyyppi, aste)
    b, a = butter(aste, np.asarray(f, dtype=float) / (SR / 2), btype=tyyppi)
    return lfilter(b, a, x)


def aika(kesto):
    return np.arange(int(SR * kesto)) / SR


def saha(f, kesto, irti=0.0):
    t = aika(kesto)
    return 2 * ((t * f + irti) % 1) - 1


class Miksaus:
    def __init__(self, kesto):
        self.n = int(SR * kesto)
        self.v = np.zeros(self.n)
        self.o = np.zeros(self.n)

    def lisaa(self, s, t, gain=1.0, pan=0.0):
        i = int(t * SR)
        if i >= self.n or i < 0:
            return
        s = s[: self.n - i] * gain
        self.v[i:i + len(s)] += s * (1 - max(0, pan))
        self.o[i:i + len(s)] += s * (1 + min(0, pan))


# ---- Rummut ----
def potku():
    t = aika(0.45)
    f = 50 + 110 * np.exp(-t * 28)
    vaihe = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(vaihe) * np.exp(-t * 7)
    s += 0.25 * np.sin(vaihe * 2) * np.exp(-t * 30)
    return np.tanh(s * 1.6)


def taputus():
    t = aika(0.3)
    k = rng.standard_normal(len(t))
    k = suodin(k, [900, 4200], "band")
    kirje = np.exp(-t * 22) + 0.6 * np.exp(-((t - 0.012) % 0.011) * 400) * (t < 0.035)
    return k * kirje * 1.4


def hattu(auki=False):
    t = aika(0.25 if auki else 0.06)
    k = suodin(rng.standard_normal(len(t)), 7000, "high")
    return k * np.exp(-t * (14 if auki else 70)) * 0.5


# ---- Soittimet ----
def basso(nuotti, kesto):
    f = hz(nuotti)
    s = 0.6 * saha(f, kesto) + 0.6 * np.sin(2 * np.pi * f * aika(kesto))
    s = suodin(s, 520)
    t = aika(kesto)
    kirje = np.minimum(1, t / 0.005) * np.exp(-t * 3) * (t < kesto - 0.02)
    return s * kirje


def matto(nuotit, kesto):
    t = aika(kesto)
    s = np.zeros(len(t))
    for n in nuotit:
        for viritys in (-0.07, 0.0, 0.08):
            s += saha(hz(n + viritys), kesto, rng.random())
    s = suodin(s, 1700) / (len(nuotit) * 3)
    kirje = np.minimum(1, t / 0.35) * np.minimum(1, (kesto - t) / 0.25)
    return s * kirje


def nappaus(nuotti, kesto=0.35):
    f = hz(nuotti)
    t = aika(kesto)
    s = np.sin(2 * np.pi * f * t) + 0.45 * np.sin(4 * np.pi * f * t) + 0.2 * np.sin(6 * np.pi * f * t)
    return s * np.exp(-t * 11) * np.minimum(1, t / 0.003)


def kello(nuotti, kesto=1.2):
    f = hz(nuotti)
    t = aika(kesto)
    s = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * d)
            for r, a, d in [(1, 1, 3), (2.0, .4, 5), (3.01, .25, 7), (5.4, .1, 11)])
    return s * np.minimum(1, t / 0.003)


# ---- Efektit ----
def humahdus(kesto=0.55, ylos=True):
    t = aika(kesto)
    k = rng.standard_normal(len(t))
    out = np.zeros(len(t))
    paloja = 24
    for i in range(paloja):
        a, b = i * len(t) // paloja, (i + 1) * len(t) // paloja
        x = i / paloja if ylos else 1 - i / paloja
        out[a:b] = suodin(k, 400 + 7000 * x ** 2, "low")[a:b]
    kirje = np.sin(np.pi * t / kesto) ** 1.5
    return out * kirje * 0.8


def nousu(kesto):
    """Nouseva kohina ja ääni ennen pudotusta."""
    t = aika(kesto)
    s = humahdus(kesto, True) * (t / kesto)
    f = 200 + 600 * (t / kesto) ** 2
    s += 0.15 * np.sin(2 * np.pi * np.cumsum(f) / SR) * (t / kesto)
    return s


def napsautus():
    t = aika(0.05)
    return (np.sin(2 * np.pi * 1900 * t) + 0.5 * suodin(rng.standard_normal(len(t)), 3000, "high")) * np.exp(-t * 110)


def poks():
    t = aika(0.12)
    f = 300 + 900 * np.exp(-t * 40)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 30)


def onnistui(pohja=76):
    s = np.zeros(int(SR * 1.6))
    for i, d in enumerate([0, 4, 7, 12]):
        k = kello(pohja + d, 1.2)
        a = int(i * 0.07 * SR)
        s[a:a + len(k)] += k[: len(s) - a] * (0.6 + 0.1 * i)
    return s


# ---- Kappale ----
def kappale(m, bpm, soinnut, alku_pudotus, loppu, kesto, melodia_pohja):
    isku = 60 / bpm
    tahti = 4 * isku
    # Intro: matto ja nousu ennen pudotusta.
    t = 0.0
    j = 0
    while t < kesto:
        juuri = soinnut[j % len(soinnut)]
        sointu = [juuri + 12, juuri + 12 + (3 if juuri % 12 in (9, 4, 2, 1) else 4), juuri + 19]
        m.lisaa(matto(sointu, tahti + 0.3), t, 0.26 if t >= alku_pudotus else 0.3)
        if t < alku_pudotus - 1e-6:
            savel = [sointu[0] + melodia_pohja, sointu[1] + melodia_pohja, sointu[2] + melodia_pohja, sointu[0] + 12 + melodia_pohja]
            for k in range(8):
                tt = t + k * isku / 2
                if tt < alku_pudotus:
                    m.lisaa(nappaus(savel[[0, 2, 1, 3][k % 4]]), tt, 0.2 * (0.5 + 0.5 * tt / alku_pudotus))
        if t >= alku_pudotus - 1e-6 and t < loppu + tahti:
            for k in range(8):
                tt = t + k * isku / 2
                if tt >= kesto:
                    break
                m.lisaa(basso(juuri - 12 + (12 if k % 4 == 3 else 0), isku / 2), tt, 0.34)
            # Näppäilymelodia sointuäänistä kuudestoistaosina
            kuvio = [0, 2, 1, 2, 0, 2, 1, 3]
            savel = [sointu[0] + melodia_pohja, sointu[1] + melodia_pohja, sointu[2] + melodia_pohja, sointu[0] + 12 + melodia_pohja]
            for k in range(16):
                tt = t + k * isku / 4
                if tt >= kesto or k % 2 and k % 4 != 3:
                    continue
                m.lisaa(nappaus(savel[kuvio[(k // 2) % 8]]), tt, 0.26, pan=0.3 if k % 4 else -0.3)
        t += tahti
        j += 1
    # Rummut pudotuksesta loppuun.
    t = alku_pudotus
    k = 0
    while t < min(kesto, loppu + 2 * tahti):
        m.lisaa(potku(), t, 0.42)
        if k % 2 == 1:
            m.lisaa(taputus(), t, 0.3)
        m.lisaa(hattu(k % 4 == 3), t + isku / 2, 0.5, pan=0.2)
        m.lisaa(hattu(), t + isku / 4, 0.25, pan=-0.2)
        m.lisaa(hattu(), t + 3 * isku / 4, 0.25, pan=-0.2)
        t += isku
        k += 1
    m.lisaa(nousu(alku_pudotus * 0.9), alku_pudotus * 0.1, 0.5)


def kulkunen(voima=1.0):
    """Kulkusten helähdys: muutama epäharmoninen korkea osasävel ja kaistasuodatettu
    kohina, kolme pientä iskua 25 ms:n sisällä kuin ravistettaessa. Pehmeä alku."""
    t = aika(0.32)
    s = np.zeros(len(t))
    for viive in (0.0, 0.011, 0.024):
        i = int(viive * SR)
        tt = t[: len(t) - i]
        osa = sum(np.sin(2 * np.pi * f * tt + rng.random() * 6.28) * np.exp(-tt * d)
                  for f, d in [(3150, 26), (4420, 30), (5310, 34), (6870, 40), (8150, 46)]) / 5
        k = suodin(rng.standard_normal(len(tt)), [5000, 11000], "band") * np.exp(-tt * 38) * 0.6
        s[i:] += (osa + k) * (1 if viive == 0 else 0.6)
    return s * np.minimum(1, t / 0.002) * voima * 0.5


def joulukappale(m, bpm, kesto, soinnut=(48, 45, 41, 43)):
    """Oma jouluinen instrumentaali (ei mikään olemassa oleva joululaulu):
    duurikierto, lämmin matto, basso, celestamainen kellomelodia
    sointuäänistä ja kulkuset kahdeksasosina, painotus 2. ja 4. iskulla.
    Ei klikkaus- eikä kilahdusefektejä erikseen; kulkuset ovat osa musiikkia."""
    isku = 60 / bpm
    tahti = 4 * isku
    kuviot = [[0, 2, 3, None, 2, 1, 0, None], [1, None, 2, 3, None, 2, 1, None],
              [0, 1, 2, None, 3, 2, None, 1], [2, None, 1, 0, None, 1, 2, None]]
    t, j = 0.0, 0
    while t < kesto:
        juuri = soinnut[j % len(soinnut)]
        terssi = 3 if juuri % 12 in (9, 4, 2, 1) else 4
        sointu = [juuri + 12, juuri + 12 + terssi, juuri + 19]
        m.lisaa(matto(sointu, tahti + 0.3), t, 0.22)
        if j >= 1:   # ensimmäinen tahti: vain matto ja kulkuset
            m.lisaa(basso(juuri - 12, 2 * isku), t, 0.3)
            m.lisaa(basso(juuri - 12 + 7, 2 * isku), t + 2 * isku, 0.26)
            savel = [sointu[0] + 24, sointu[1] + 24, sointu[2] + 24, sointu[0] + 36]
            for k, v in enumerate(kuviot[j % 4]):
                if v is not None and t + k * isku / 2 < kesto:
                    m.lisaa(kello(savel[v], 1.0), t + k * isku / 2, 0.11, pan=-0.25 if k % 2 else 0.25)
            for k in (0, 2):
                m.lisaa(potku(), t + k * isku, 0.18)
        for k in range(8):
            tt = t + k * isku / 2
            if tt < kesto:
                m.lisaa(kulkunen(1.0 if k in (2, 6) else 0.55), tt, 0.16, pan=0.35)
        t += tahti
        j += 1


def kirjoita(m, nimi):
    v, o = m.v, m.o
    h = int(SR * 0.9)
    for x in (v, o):
        x[-h:] *= np.linspace(1, 0, h)
    st = np.stack([v, o], axis=1)
    st = np.tanh(st * 1.2)
    st /= np.max(np.abs(st)) / 0.9
    pcm = (st * 32767).astype(np.int16)
    with wave.open(nimi, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())


class Hidas:
    """Efektien ajat kerrotaan hidastuskertoimella, musiikki tehdään suoraan hitaampana."""
    def __init__(self, kesto, K):
        self.raaka = Miksaus(kesto)
        self.K = K

    def lisaa(self, s, t, gain=1.0, pan=0.0):
        self.raaka.lisaa(s, t * self.K, gain, pan)


def video_a(K=1.3):
    kesto = 18.0 * K
    m = Hidas(kesto, K)
    kappale(m.raaka, 118 / K, [57, 53, 48, 55], 2.4 * K, 15.5 * K, kesto, 12)
    for t in (2.35, 7.25, 10.45, 13.9):
        m.lisaa(humahdus(), t - 0.25, 0.45)
    kirjoita(m.raaka, "a.wav")


def video_b(K=1.3):
    kesto = 17.5 * K
    m = Hidas(kesto, K)
    kappale(m.raaka, 124 / K, [52, 48, 55, 50], 2.9 * K, 15.0 * K, kesto, 12)
    for t in (2.85, 6.45, 9.95, 13.9):
        m.lisaa(humahdus(), t - 0.25, 0.45)
    m.lisaa(humahdus(0.8, True), 8.0, 0.5)
    kirjoita(m.raaka, "b.wav")


def video_c(K=1.3):
    kesto = 16.5 * K
    m = Hidas(kesto, K)
    kappale(m.raaka, 112 / K, [50, 46, 53, 48], 2.8 * K, 14.0 * K, kesto, 12)
    for t in (2.75, 12.3):
        m.lisaa(humahdus(), t - 0.25, 0.45)
    kirjoita(m.raaka, "c.wav")


if __name__ == "__main__":
    {"a": video_a, "b": video_b, "c": video_c}[sys.argv[1]]()
