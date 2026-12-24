"""Levyjahdin albumikysymysten toinen täydennys: julkaisuvuodet, suomalaiset soundtrackit ja kärki.

    python3 scripts/harvinainen/kerays/s5-albumit.py mb    (MusicBrainzin release-groupit välimuistiin, jatkaa kesken jäänyttä)
    python3 scripts/harvinainen/kerays/s5-albumit.py tee   (data/korjaukset/s5-albumit.json)

Välimuisti: valimuisti/s5.sqlite.mb. Artistilista ja haut tulevat r4-albumit.py:stä.
Julkaisuvuosi on MusicBrainzin release-groupin first-release-date. Pelin listat
luetaan hakemistosta PELI (oletus valimuisti/peli).
"""
import importlib.util, os, sys
from pathlib import Path

HAK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HAK))
os.environ["DEEZER_KANTA"] = str(HAK / "valimuisti" / "s5.sqlite")
os.environ.setdefault("PELI", str(HAK / "valimuisti" / "peli"))
_s = importlib.util.spec_from_file_location("r4", HAK / "kerays" / "r4-albumit.py")
r4 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(r4)
nrm = r4.nrm

SUOMI_N, ULKO_N = 260, 330


def haku(vain=False):
    """[(artisti, suomalainen, sija, release-group)] tunnetuimmille artisteille."""
    idt, out = r4.mb_idt(vain), []
    # Suomalaiset ja ulkomaiset lomittain, tunnetuimmat ensin.
    a = [x for x in r4.artistit() if x[2] < (SUOMI_N if x[1] else ULKO_N)]
    for i, (n, fi, sija) in enumerate(sorted(a, key=lambda x: x[2])):
        for m in idt.get((nrm(n.replace("*", "")), fi), [])[:3]:
            off = 0
            while True:
                d = r4.mb("release-group", vain, artist=m, type="album", limit=100, offset=off,
                          **{"release-group-status": "website-default"})
                out += [(n, fi, sija, g) for g in d.get("release-groups", [])]
                off += 100
                if off >= d.get("release-group-count", 0) or off >= 400:
                    break
            if d.get("release-group-count"):
                break
        if i % 25 == 0 and not vain:
            print("levyt", i, len(a), n, len(out), flush=True)
    return out


if __name__ == "__main__":
    {"mb": haku}[sys.argv[1]]()
