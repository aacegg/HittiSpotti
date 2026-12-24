"""Levyjahti s2: suomalaisten biisien vuosikymmenet ja puuttuvat hitit lähteistä.

    python3 scripts/harvinainen/kerays/s2-suomivuodet.py mb    (MusicBrainz välimuistiin, jatkaa kesken jäänyttä)
    python3 scripts/harvinainen/kerays/s2-suomivuodet.py wd    (Wikidatan julkaisupäivät)
    python3 scripts/harvinainen/kerays/s2-suomivuodet.py tee   (data/korjaukset/s2-suomivuodet.json)

Vihjelista swarmi/r7-biisit-fi.txt kertoo vain, mitä kannattaa tarkistaa.
Vuosi tulee aina lähteestä: katalogi.json, biisivuodet.json, MusicBrainz tai Wikidata.
"""
import json, re, sqlite3, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

HAK = Path(__file__).resolve().parents[1]
JUURI = HAK.parents[1]
sys.path.insert(0, str(HAK))
from nimet import nrm  # noqa: E402

UA = {"User-Agent": "music-quiz-data/1.0"}
KANTA = HAK / "valimuisti" / "s2-mb.sqlite"
PELI = HAK / "valimuisti" / "peli"
TULOS = HAK / "data" / "korjaukset" / "s2-suomivuodet.json"


def vihjeet():
    """[(artisti, tyyppi, tyylit, biisi, vuosi, taso, englanti, duetto)]"""
    ulos = []
    for rivi in (HAK / "swarmi" / "r7-biisit-fi.txt").read_text().splitlines():
        if not rivi.strip() or rivi.startswith("#"):
            continue
        alku, biisit = rivi.split(": ", 1)
        a, tyyppi, tyylit = [x.strip() for x in (alku.rstrip(":") + ";;").split(";")][:3]
        for m in re.finditer(r"\s*(.+?) (\d{4})([!+]?)(e?)(&?)(?:,|$)", biisit):
            ulos.append((a, tyyppi, tyylit, m[1].strip(), int(m[2]), {"!": 1, "+": 2, "": 3}[m[3]], bool(m[4]), bool(m[5])))
    return ulos


def katalogi():
    return json.loads((JUURI / "katalogi.json").read_text())


def lista(lid):
    """Pelin lista kopiosta: {id: rivi}, rivillä nimi, pop, tagit, aliakset."""
    tiedostot = sorted((PELI / lid).glob("*.json")) if (PELI / lid).is_dir() else [PELI / f"{lid}.json"]
    rivit = {}
    for t in tiedostot:
        for alias, tunnus, nimi, pop, tagit in json.loads(t.read_text()):
            rivit.setdefault(tunnus, {"nimi": nimi, "pop": pop, "tagit": set(tagit.split()), "al": set()})["al"].add(alias)
    return sorted(rivit.values(), key=lambda r: -r["pop"])


def suomalaiset():
    return {a: r["nimi"] for r in lista("suomalaiset") for a in [nrm(r["nimi"]), *r["al"]]}


def kanta():
    k = sqlite3.connect(KANTA, timeout=60)
    k.execute("CREATE TABLE IF NOT EXISTS vm (avain TEXT PRIMARY KEY, data TEXT)")
    return k


def mb(k, laji, q, offset=0):
    """Haku MusicBrainzista välimuistin kautta. Palvelin vastaa usein 503: odota ja yritä uudestaan."""
    avain = f"{laji}|{q}#{offset}"
    r = k.execute("SELECT data FROM vm WHERE avain=?", (avain,)).fetchone()
    if r:
        return json.loads(r[0])
    u = f"https://musicbrainz.org/ws/2/{laji}?" + urllib.parse.urlencode({"fmt": "json", "limit": 100, "offset": offset, "query": q})
    for yritys in range(60):
        time.sleep(1.3 if yritys < 10 else 3)
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40))
        except urllib.error.HTTPError as e:
            if e.code == 400:
                print("VIRHEELLINEN HAKU", q[:200], flush=True)
                return None
            continue
        except Exception:
            continue
        if laji == "artist":
            ulos = {"n": d["count"], "r": [[y["id"], y["name"], [x["name"] for x in y.get("aliases", [])], y.get("country")] for y in d["artists"]]}
        else:
            ulos = {"n": d["count"], "r": [[y["title"], y.get("first-release-date", ""), [a["artist"]["id"] for a in y.get("artist-credit", []) if isinstance(a, dict)]]
                                           for y in d["recordings"]]}
        k.execute("INSERT OR REPLACE INTO vm VALUES (?,?)", (avain, json.dumps(ulos, ensure_ascii=False)))
        k.commit()
        return ulos
    print("EI VASTAUSTA", q[:100], flush=True)
    return None


lain = lambda s: re.sub(r'["\\]', " ", s)


def tunnukset(k, nimet):
    """Artistin nimi -> MusicBrainz-tunnukset (Suomi; maattomat hyväksytään toisella haulla)."""
    ulos = {}
    for ehto in ("country:FI AND ", "-country:* AND "):
        jono = [n for n in dict.fromkeys(nimet) if nrm(n) not in ulos]
        for i in range(0, len(jono), 20):
            era = jono[i:i + 20]
            q = ehto + "artist:(" + " OR ".join(f'"{lain(n)}"' for n in era) + ")"
            d, o = mb(k, "artist", q), 0
            while d:
                for tunnus, nimi, al, maa in d["r"]:
                    for n in {nrm(nimi)} | {nrm(x) for x in al}:
                        if n in {nrm(x) for x in era}:
                            ulos.setdefault(n, set()).add(tunnus)
                o += 100
                d = mb(k, "artist", q, o) if o < min(d["n"], 400) else None
    return ulos


def vuodet(k, parit, koko=22):
    """{(artisti, biisi): varhaisin vuosi}. parit: [(artisti, biisi, viimeinen kelpaava vuosi tai None)]"""
    tun = tunnukset(k, [a for a, _, _ in parit])
    print("ilman tunnusta:", [a for a in dict.fromkeys(a for a, _, _ in parit) if nrm(a) not in tun], flush=True)
    ulos = {}
    ryhmat = {}
    for a, b, raja in parit:
        if nrm(a) in tun:
            ryhmat.setdefault((nrm(a), raja), []).append(b)
    palat, pala, n = [], [], 0
    for (a, raja), bb in ryhmat.items():
        for i in range(0, len(bb), koko):
            osa = bb[i:i + koko]
            if n + len(osa) > koko and pala:
                palat.append(pala)
                pala, n = [], 0
            pala.append((a, raja, osa))
            n += len(osa)
    palat.append(pala)
    for j, pala in enumerate(palat):
        ehdot = []
        for a, raja, bb in pala:
            e = "arid:(" + " OR ".join(sorted(tun[a])[:4]) + ") AND recording:(" + " OR ".join(f'"{lain(b)}"' for b in bb) + ")"
            ehdot.append("(" + e + (f" AND firstreleasedate:[1900 TO {raja}]" if raja else "") + ")")
        q = " OR ".join(ehdot)
        d, o = mb(k, "recording", q), 0
        while d:
            for nimi, pvm, ids in d["r"]:
                if pvm[:4].isdigit():
                    puhdas = nrm(re.sub(r"\s*[\(\[].*?[\)\]]", "", nimi)) or nrm(nimi)
                    for a, raja, bb in pala:
                        if tun[a] & set(ids):
                            for b in bb:
                                if puhdas == nrm(b):
                                    ulos[(a, nrm(b))] = min(ulos.get((a, nrm(b)), 9999), int(pvm[:4]))
            o += 100
            d = mb(k, "recording", q, o) if o < min(d["n"], 600) else None
        print(j + 1, "/", len(palat), len(ulos), flush=True)
    return ulos


def paikalliset():
    """{(artisti, biisi): varhaisin vuosi} repon tiedostoista ja Wikidatasta."""
    ulos = {}
    def lisaa(a, b, v, mista):
        ulos.setdefault((nrm(a), nrm(b)), {})[mista] = min(v, ulos.get((nrm(a), nrm(b)), {}).get(mista, 9999))
    for s in katalogi():
        for a in {s["artist"], *re.split(r"\s+(?:&|feat\.?|ft\.?|x)\s+|,\s+", s["artist"])}:
            lisaa(a, re.sub(r"\s*[\(\[].*?[\)\]]", "", s["title"]), s["year"], "kat")
    for a, bb in json.loads((HAK / "data" / "biisivuodet.json").read_text())["suomi"].items():
        for b, (alku, loppu) in bb.items():
            if alku == loppu:
                lisaa(a.replace("-", " "), b, alku, "bv")
    for a, b, v in json.loads((HAK / "valimuisti" / "s2-wd.json").read_text()):
        lisaa(a, b, v, "wd")
    return ulos


def puuttuvat():
    """Vihjeet, joiden vuosikymmentä pelissä ei ole."""
    hitit = {a: r for r in lista("hitit-biisit") for a in [nrm(r["nimi"]), *r["al"]]}
    return [v for v in vihjeet() if f"suomi-{v[4] // 10 * 10}" not in hitit.get(nrm(v[3]), {"tagit": ()})["tagit"]]


def nouda():
    k = kanta()
    pp = puuttuvat()
    v1 = vuodet(k, [(v[0], v[3], v[4] // 10 * 10 + 9) for v in pp])
    print("vahvistui", len(v1), "/", len(pp), flush=True)
    v2 = vuodet(k, [(v[0], v[3], None) for v in pp if (nrm(v[0]), nrm(v[3])) not in v1])
    (HAK / "valimuisti" / "s2-mb.json").write_text(json.dumps([[*a, v] for a, v in {**v2, **v1}.items()], ensure_ascii=False))
    print("valmis", len(v2), flush=True)


if __name__ == "__main__" and "mb" in sys.argv:
    nouda()


# ---------------------------------------------------------------- Deezer: olemassaolo ja esittäjä

puhdas = lambda s: nrm(re.sub(r"\s*[\(\[].*?[\)\]]", "", s)) or nrm(s)
SAMAT = {"vicky rosti": "virve rosti", "juice leskinen": "juice leskinen slam", "asa": "avain", "bomfunk mcs": "bomfunk mc s"}


def deezer():
    import os
    os.environ.setdefault("DEEZER_KANTA", str(HAK / "valimuisti" / "s2.sqlite"))
    os.environ.setdefault("DEEZER_VALI", "0.2")
    sys.path.insert(0, str(HAK / "kerays"))
    import deezer as d
    return d


def sama_artisti(a, b):
    a, b = nrm(a), nrm(b)
    return a == b or SAMAT.get(a) == b or (len(a) > 4 and (b.startswith(a) or a.startswith(b) and len(b) > 4))


def deezerissa(d, artisti, biisi):
    """[(albumin nimi, albumin id)] raidoista, joiden esittäjä ja nimi täsmäävät."""
    q = f'artist:"{lain(artisti)}" track:"{lain(biisi)}"' if artisti else f'track:"{lain(biisi)}"'
    r = d.hae("search?" + urllib.parse.urlencode({"q": q, "limit": 50})).get("data", [])
    if not r and artisti:
        r = d.hae("search?" + urllib.parse.urlencode({"q": f"{artisti} {biisi}", "limit": 50})).get("data", [])
    return [t for t in r if puhdas(t["title"].split(" - ")[0]) == puhdas(biisi) and (not artisti or sama_artisti(artisti, t["artist"]["name"]))]


def deezer_vuosi(d, raidat):
    """Varhaisin albumin päivä. Kelpaa vain vuodesta 2015 alkaen (vanhempien päivät ovat uusintajulkaisuja)."""
    vv = [int(p[:4]) for t in raidat[:12] for p in [d.hae(f"album/{t['album']['id']}").get("release_date") or ""] if p[:4].isdigit() and p[:4] != "0000"]
    return min(vv) if vv else None


def karki(tiedosto):
    """{osio: [(biisi, artisti)]} käsin järjestetyistä luetteloista."""
    ulos, osio = {}, None
    for l in (HAK / "kerays" / tiedosto).read_text().splitlines():
        if l.startswith("@"):
            osio = l[1:].strip()
        elif l.strip() and not l.startswith("#"):
            ulos.setdefault(osio, []).extend(tuple(y.strip() for y in x.strip().split("|")) for x in l.split(";") if x.strip())
    return ulos


# ---------------------------------------------------------------- Albumin vuosi: raidan albumi Deezeristä, albumin vuosi MusicBrainzista

ETSITTAVAT = {"vicky rosti": "Vicky Rosti", "marion rung": "Marion", "armi ja danny": "Danny & Armi", "topi sorsakoski ja agents": "Topi Sorsakoski",
              "bomfunk": "Bomfunk MC's", "lauri tahka": "Lauri Tähkä & Elonkerjuu"}


def albumivuodet(k, artistit):
    """{nrm(artisti): {puhdas(albumi): [varhaisin vuosi, kokoelma]}} MusicBrainzin julkaisuryhmistä."""
    tun = tunnukset(k, artistit)
    ulos = {}
    nimet = [a for a in dict.fromkeys(nrm(a) for a in artistit) if a in tun]
    kenen = {t: a for a in nimet for t in tun[a]}
    for i in range(0, len(nimet), 8):
        idt = [t for a in nimet[i:i + 8] for t in sorted(tun[a])[:3]]
        q = "arid:(" + " OR ".join(idt) + ")"
        o, d = 0, ryhmat(k, q, 0)
        while d:
            for nimi, pvm, lajit, ids in d["r"]:
                if pvm[:4].isdigit():
                    for t in ids:
                        if t in kenen:
                            x = ulos.setdefault(kenen[t], {}).setdefault(puhdas(nimi), [9999, False])
                            x[0], x[1] = min(x[0], int(pvm[:4])), x[1] or "Compilation" in lajit or "Live" in lajit
            o += 100
            d = ryhmat(k, q, o) if o < min(d["n"], 1500) else None
        print("albumit", i, len(ulos), flush=True)
    return ulos


def ryhmat(k, q, offset):
    avain = f"release-group|{q}#{offset}"
    r = k.execute("SELECT data FROM vm WHERE avain=?", (avain,)).fetchone()
    if r:
        return json.loads(r[0])
    u = "https://musicbrainz.org/ws/2/release-group?" + urllib.parse.urlencode({"fmt": "json", "limit": 100, "offset": offset, "query": q})
    for yritys in range(60):
        time.sleep(1.3 if yritys < 10 else 3)
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40))
        except Exception:
            continue
        ulos = {"n": d["count"], "r": [[y["title"], y.get("first-release-date", ""), [y.get("primary-type", "")] + y.get("secondary-types", []),
                                        [a["artist"]["id"] for a in y.get("artist-credit", []) if isinstance(a, dict)]] for y in d["release-groups"]]}
        k.execute("INSERT OR REPLACE INTO vm VALUES (?,?)", (avain, json.dumps(ulos, ensure_ascii=False)))
        k.commit()
        return ulos
    return None


# ---------------------------------------------------------------- Tulos

def lue(nimi, oletus):
    p = HAK / "valimuisti" / nimi
    return json.loads(p.read_text()) if p.exists() else oletus


def esittajat(a):
    osat = [x.strip(" ()") for x in re.split(r"\s*(?:\(?\bfeat(?:uring|\.)?\s|\bft\.?\s|\band\b|&|,|\bvs\.?\b|\bx\b|\bwith\b|/|\()\s*", a, flags=re.I)]
    return {a, *[x for x in osat if x]}


def todisteet():
    """{(artisti, biisi): {lähde: vuosi}}"""
    e = paikalliset()
    def lisaa(a, b, v, mista):
        x = e.setdefault((a, b), {})
        x[mista] = min(v, x.get(mista, 9999))
    for t in ("s2-mb.json", "s2-mb2.json", "s2-mb3.json"):
        for a, b, v in lue(t, []):
            lisaa(a, b, v, "mb")
    for ryhma in lue("s2-wikivuodet.json", []):
        for v, a, b in ryhma:
            for x in esittajat(a):
                lisaa(nrm(x), nrm(b), v, "wiki")
    for avain, (v, _, kokoelma) in lue("s2-alb.json", {}).items():
        a, b = avain.split("|", 1)
        lisaa(a, b, v, "koko" if kokoelma else "alb")
    for avain, (n, v) in lue("s2-deezer.json", {}).items():
        a, b = avain.split("|", 1)
        if n:
            lisaa(nrm(a), nrm(b), v if v and v >= 2015 else 9999, "dz")
    for uusi, vanha in SAMAT.items():       # sama artisti kahdella nimellä
        for (a, b), x in list(e.items()):
            if a == vanha:
                for s, v in x.items():
                    lisaa(uusi, b, v, s)
    return e


kym = lambda v: v // 10 * 10
VARMAT = ("kat", "mb", "wd", "wiki", "alb")


def vuosikymmenet(x):
    """Vuosikymmenet, jotka lähde vahvistaa: varhaisin varma vuosi ja jokainen katalogin tai listaykkösen vuosi."""
    ulos = {kym(x[s]) for s in ("kat", "wiki") if s in x}
    v = [x[s] for s in VARMAT + ("bv",) if s in x and x[s] < 9999]
    if v:
        ulos.add(kym(min(v)))
    elif x.get("dz", 9999) < 9999:
        ulos.add(kym(x["dz"]))
    return ulos
