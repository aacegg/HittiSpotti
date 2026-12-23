"""Levyjahti r7: yleiset biisikysymykset (hitit-, nimet-, uudet-, laulut-, teema-,
tilanne-, perinne- ja ulkom-biisilistat).

    python3 scripts/harvinainen/kerays/r7-biisit.py <pelin kopion hakemisto> [mb]

Lähteet: käsin koottu lista tunnetuista biiseistä (r7-biisit-fi.txt, r7-biisit-ulk.txt),
katalogi.json, pelin omat listat ja MusicBrainz (vain "mb"-ajossa: puuttuvien suomalaisten
biisien olemassaolo ja vuosi, 1 pyyntö/s, välimuisti r7-biisit-mb.json).
Tulos: data/korjaukset/r7-biisit.json.
"""
import json, re, sys, time, urllib.parse, urllib.request
from pathlib import Path

TAMA = Path(__file__).resolve().parent
HAK = TAMA.parent
sys.path[:0] = [str(TAMA), str(HAK)]
from nimet import nrm  # noqa: E402

RIVI = re.compile(r"^(.*?) (\d{4})([!+]?)(e?)(&?)$")
the = lambda s: re.sub("^the ", "", s)


def lue_biisit(tiedosto, suomi):
    """[{n, artisti, tyyppi, maa, tyylit, vuosi, taso 1-3, eng, duetto}]"""
    out = []
    for rivi in (TAMA / tiedosto).read_text().splitlines():
        if not rivi.strip() or rivi.startswith("#"):
            continue
        alku, biisit = rivi.split(": ", 1)
        osat = [x.strip() for x in alku.rstrip(":").split(";")]
        artisti, tyyppi = osat[0], osat[1]
        maa, tyylit = ("fi", osat[2]) if suomi else (osat[2], osat[3] if len(osat) > 3 else "")
        # Pilkku kuuluu usein nimeen: biisi päättyy vasta vuoteen.
        for m in re.finditer(r"\s*(.+?) (\d{4})([!+]?)(e?)(&?)(?:,|$)", biisit):
            out.append({"n": m[1].strip(), "artisti": artisti, "tyyppi": tyyppi, "maa": maa, "tyylit": tyylit,
                        "vuosi": int(m[2]), "taso": {"!": 1, "+": 2, "": 3}[m[3]], "eng": bool(m[4]) or not suomi,
                        "duetto": bool(m[5])})
    return out


MB = TAMA / "r7-biisit-mb.json"
siivo = lambda s: re.sub(r"\s*[\(\[].*?[\)\]]", "", s)


def mb_haku(ehdokkaat):
    """Nauhoitteen varhaisin julkaisuvuosi artistilta: {"artisti|biisi": vuosi tai None}."""
    m = json.loads(MB.read_text()) if MB.exists() else {}
    for i, x in enumerate(ehdokkaat):
        k = f"{x['artisti']}|{x['n']}"
        if k in m:
            continue
        lain = lambda s: re.sub(r'["\\]', " ", s)
        q = f'recording:"{lain(x["n"])}" AND artist:"{lain(x["artisti"])}"'
        u = "https://musicbrainz.org/ws/2/recording?fmt=json&limit=60&query=" + urllib.parse.quote(q)
        for yritys in range(3):
            try:
                r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "music-quiz-data/1.0"}), timeout=30))
                break
            except Exception:
                time.sleep(5)
                r = None
        time.sleep(1.05)
        if r is None:
            continue
        osumat = [y for y in r["recordings"] if nrm(siivo(y["title"])) == nrm(siivo(x["n"]))
                  and any(nrm(x["artisti"]).split()[0] in nrm(a["name"]) for a in y.get("artist-credit", []) if isinstance(a, dict))]
        v = sorted(int(y["first-release-date"][:4]) for y in osumat if y.get("first-release-date", "")[:4].isdigit())
        m[k] = [len(osumat), v[0] if v else None]
        if i % 20 == 0:
            MB.write_text(json.dumps(m, ensure_ascii=False, indent=0))
    MB.write_text(json.dumps(m, ensure_ascii=False, indent=0))
    return m
