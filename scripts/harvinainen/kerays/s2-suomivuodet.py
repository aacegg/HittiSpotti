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


def vuosikymmenet(x, odotettu=None):
    """Vuosikymmenet, jotka lähde vahvistaa: varhaisin varma vuosi ja jokainen katalogin tai listaykkösen vuosi.
    odotettu: arvattu vuosi. Paljon sitä myöhempi vuosi on uusintajulkaisu eikä kelpaa ilman katalogia."""
    ulos = {kym(x[s]) for s in ("kat", "wiki") if s in x}
    v = [x[s] for s in VARMAT + ("bv",) if s in x and x[s] < 9999]
    if v:
        if odotettu is None or min(v) <= odotettu + 5:
            ulos.add(kym(min(v)))
    elif x.get("dz", 9999) < 9999 and (odotettu is None or abs(x["dz"] - odotettu) <= 5):
        ulos.add(kym(x["dz"]))
    return ulos


# Kansan- ja isänmaallisia lauluja, joiden ikä on yleistä tietoa (perinteisiä tai ennen vuotta 1945 syntyneitä).
PERINTEISIA = set("""maamme|finlandia|jaakarimarssi|porilaisten marssi|kesapaiva kangasalla|minun kultani kaunis on|tuoll on mun kultani|
ievan polkka|kalliolle kukkulalle|karjalan kunnailla|sillanpaan marssilaulu|taivas on sininen ja valkoinen|yksi ruusu on kasvanut laaksossa|
laksin mina kesayona kaymaan|isontalon antti ja rannanjarvi|arvon mekin ansaitsemme|kotimaani ompi suomi|nalkamaan laulu|oolannin sota|
ol kaunis kesailta|niin mina neitonen sinulle laulan|kaksipa poikaa kurikasta|matalan torpan balladi|suomen laulu|raatikkoon|
saimaan valssi|emma|lannen lokari|vaasan marssi|savolaisten laulu""".replace("\n", "").split("|"))
VE = re.compile(r"kausi \d+|vain elämää \d{1,2}\b(?!\d|-)", re.I)
# Suomalaisen esittämä ulkomainen hitti ei ole suomalainen biisi: suomi-tagi pois vuosikymmenkysymyksistä.
ULKOMAISIA = """Eye of the Tiger|Paint It Black|Every Breath You Take|Boulevard of Broken Dreams|Bye Bye Bye|Oops!... I Did It Again|Piano Man|
Born in the U.S.A.|Let It Go|Money for Nothing|Lean On|Starboy|Rockstar|Tik Tok|Gimme! Gimme! Gimme! (A Man After Midnight)|Trap Queen|
Diggi-Loo Diggi-Ley""".replace("\n", "").split("|")


class Lista:
    def __init__(self, lid):
        self.lid, self.r = lid, lista(lid)
        self.oma, self.al, self.alku = {}, {}, {}
        for i, r in enumerate(self.r):
            r["i"] = i
            self.oma.setdefault(nrm(r["nimi"]), r)
            self.oma.setdefault(puhdas(r["nimi"]), r)
            for a in {nrm(r["nimi"]), *r["al"]}:
                self.al.setdefault(a, []).append(r)
                s = a.split()
                for j in range(1, len(s)):
                    self.alku.setdefault(" ".join(s[:j]), []).append(r)

    def rivit(self, n):
        """Kaikki rivit, jotka peli hyväksyisi tekstillä n."""
        return self.al.get(n, []) + (self.alku.get(n, []) if len(n) >= 5 else [])

    def etsi(self, n):
        return self.oma.get(n) or min((r for r in self.al.get(n, [])), key=lambda r: r["i"], default=None) or \
            min((r for r in self.alku.get(n, []) if nrm(re.split(r" [-–]|\s*[\(\[]", r["nimi"])[0]) == n), key=lambda r: r["i"], default=None)


def tee():
    e = todisteet()
    ulos = {"lisaa": {}, "alias": {}, "suosio": {}, "tagi_pois": {}}
    tilasto = {}
    kaikki = karki("s2-karki.txt")
    listat = karki("s2-listat.txt")
    olemassa = {b for (a, b), x in e.items() if x}
    epavarmat = []
    vanhat_iskelmat, vanhat_laulut = [], []

    tila = [""]

    def lisaa(lid, n, tagit=(), al=()):
        """Uusi vastaus tai puuttuva tagi/alias (sama nimi täydentää nykyistä)."""
        d = ulos["lisaa"].setdefault(lid, {})
        x = d.setdefault(nrm(n), {"n": n, "t": set(), "a": set(), "syy": tila[0]})
        x["t"] |= set(tagit)
        x["a"] |= set(al)

    # ---- vuosikymmenet
    h, v = Lista("hitit-biisit"), Lista("uudet-vanha-fi")
    tagissa = lambda n, d: any(f"suomi-{d}" in r["tagit"] for r in h.rivit(n))

    def vuosi(biisi, d, syy):
        n = nrm(biisi)
        tila[0] = syy
        if len(n) < 2:
            return
        if d < 1970 and not v.rivit(n):
            lisaa("uudet-vanha-fi", biisi)
            tilasto["ennen 1970"] = tilasto.get("ennen 1970", 0) + 1
        if d >= 1960 and not tagissa(n, d):
            r = h.oma.get(n)
            if r is None:
                r = next((r for r in h.rivit(n) if "suomi" in r["tagit"]), None)
            lisaa("hitit-biisit", r["nimi"] if r else biisi, ["suomi", f"suomi-{d}", f"v-{d}"])
            avain = f"{syy}: {'vuosikymmen' if r else 'uusi biisi'}"
            tilasto[avain] = tilasto.get(avain, 0) + 1

    vahvistettu = {}
    for osio, biisit in kaikki.items():
        for biisi, artisti in biisit:
            n = nrm(biisi)
            vv = vuosikymmenet(e.get((nrm(artisti), n), {}), 1964 if osio == "vanha" else int(osio) + 9) if artisti else set()
            if osio == "vanha":
                on = bool(v.rivit(n)) or n in PERINTEISIA or any(d < 1970 for d in vv)
                if on and not v.rivit(n):
                    vuosi(biisi, 1900 if not vv else min(vv), "kärki")
            else:
                on = tagissa(n, int(osio)) or int(osio) in vv
            for d in vv:
                vuosi(biisi, d, "kärki")
            vahvistettu[(osio, n)] = on
            if not on:
                epavarmat.append(f"{osio} {biisi}|{artisti}")
    for a, tyyppi, tyylit, b, y, taso, eng, du in vihjeet():
        for d in vuosikymmenet(e.get((nrm(a), nrm(b)), {}), y):
            vuosi(b, d, "vihje")
    fi = suomalaiset()
    for s in katalogi():
        if any(nrm(a) in fi for a in esittajat(s["artist"])):
            vuosi(re.sub(r"\s*[\(\[].*?[\)\]]", "", s["title"]).strip(), kym(s["year"]), "katalogi")
    # Biisin varhaisin vuosikymmen sen artistin albumista, kun pelissä on vain myöhempi.
    raidat = lue("s2-raidat.json", {})
    yleiset = {nrm(r["nimi"]) for r in lista("perinne-biisit-fi") if "suomalainen" in r["tagit"]}
    vanhat = {nrm(a) for _, a in kaikki["vanha"]}
    for (a, b), x in e.items():
        if a not in vanhat and a in raidat and b in raidat[a] and ({"alb", "wiki"} & set(x)) and len(b) > 2 and not b.isdigit():
            nimi = re.sub(r"\s+(feat|ft)\b.*", "", raidat[a][b], flags=re.I)
            if re.search(r"intro|outro|remix|live|medley|karaoke|instrumental|osa \d|part|sikermä|\bmix\b|demo|versio|potpuri|radio edit", nimi, re.I) or len(nimi) > 60:
                continue
            d = kym(min(x[s] for s in VARMAT if s in x))
            r = h.oma.get(b)
            if (r and "suomi" in r["tagit"]) or (not h.rivit(b) and b in yleiset):
                vuosi(nimi, d, "albumi")

    # Suomen myydyimmät singlet (en.wikipedia) ja listaykköset vuodesta 1990.
    yk, muu, myydyimmat = lue("s2-wikivuodet.json", [[], [], []])
    for y, a, b in myydyimmat:
        if y < 1997 and a not in ("Elvis Presley", "Renegades"):
            vuosi(b, kym(y), "myydyimmät")
            vahvistettu[("vanha", nrm(b))] = vahvistettu.get(("vanha", nrm(b))) or y < 1970
    for y, a, b in yk + muu:
        if any(nrm(x) in fi for x in esittajat(a)) and len(b) < 50:
            vuosi(re.sub(r"\s*[\(\[].*?[\)\]]", "", b).strip("* "), kym(y), "listaykkönen")
    # Artistit, jotka lopettivat levyttämisen ennen vuotta 1970: jokainen biisi kelpaa.
    for a, bb in lue("s2-vanhat-artistit.json", {}).items():
        for b, _ in bb:
            if re.search(r"\d|potpuri|osa\b|sarja", b, re.I):
                continue
            vahvistettu[("vanha", nrm(b))] = True
            vuosi(b, 1900, "vanha artisti")
            if a not in ("Viljo Vesterinen", "Tatu Pekkarinen", "Hiski Salomaa"):
                vanhat_iskelmat.append((b, "y" if "Sisters" in a else "m"))
            else:
                vanhat_laulut.append((b, "m"))
    # The Sounds hajosi 1965 (Wikidata).
    vuosi("Mandschurian Beat", 1960, "vanha artisti")
    vahvistettu[("vanha", nrm("Mandschurian Beat"))] = True

    # ---- tagit pois: vuosikymmen on vain arvattu kokoelmalevyn perusteella (biisivuodet.json: [alku, loppu]) ja
    # vähintään kaksi lähdettä kertoo, että artisti julkaisi biisin vasta myöhemmin
    muualta = {}
    for (a, b), x in e.items():
        muualta.setdefault(b, {}).setdefault(a, set()).update(kym(y) for y in x.values() if y < 9999)
    kasin = set()
    for p in (HAK / "data" / "korjaukset").glob("*.json"):
        if p.name != TULOS.name:
            kasin |= {nrm(x["n"]) for x in json.loads(p.read_text()).get("lisaa", {}).get("hitit-biisit", [])}
    arvattu = {}
    for a, bb in json.loads((HAK / "data" / "biisivuodet.json").read_text())["suomi"].items():
        for b, (alku, loppu) in bb.items():
            x = e.get((nrm(a.replace("-", " ")), b), {})
            v2 = [x[s] for s in VARMAT if s in x]
            if alku != loppu:
                varma = v2 and len({kym(y) for y in v2}) == 1 and ("kat" in x or len(v2) >= 2)
                arvattu.setdefault(b, []).append({d for d in range(kym(alku), loppu + 1, 10) if varma and (d > kym(v2[0]) or d < kym(v2[0]) and len(v2) >= 2)})
    for r in h.r:
        n = nrm(r["nimi"])
        if n in arvattu and len(arvattu[n]) == 1 and n not in kasin and n not in ulos["lisaa"].get("hitit-biisit", {}):
            tuettu = {d for dd in muualta.get(n, {}).values() for d in dd}
            vaarat = {d for d in arvattu[n][0] - tuettu if f"suomi-{d}" in r["tagit"]}
            if vaarat:
                ulos["tagi_pois"].setdefault("hitit-biisit", {})[r["nimi"]] = sorted(
                    [f"suomi-{d}" for d in vaarat] + [f"v-{d}" for d in vaarat if f"ulko-{d}" not in r["tagit"]])
    for n in ULKOMAISIA:
        r = h.oma.get(nrm(n))
        if r and "ulko" in r["tagit"]:
            ulos["tagi_pois"].setdefault("hitit-biisit", {})[r["nimi"]] = sorted(
                t for t in r["tagit"] if t.startswith("suomi") or t.startswith("v-") and "ulko-" + t[2:] not in r["tagit"])

    # "Menolippu" ja "Menolippu - One Way Ticket to the Blues" ovat sama biisi: lyhyelle nimelle molempien vuosikymmenet.
    tila[0] = "sama biisi"
    for r in h.r:
        osat = re.split(r" [-–] |\s*\(", r["nimi"], maxsplit=1)
        lyhyt = h.oma.get(nrm(osat[0])) if len(osat) > 1 and "vain elämää" not in r["nimi"].lower() else None
        if lyhyt and lyhyt is not r and nrm(lyhyt["nimi"]) == nrm(osat[0]) and "suomi" in lyhyt["tagit"]:
            uudet = {x for x in r["tagit"] if x.startswith("suomi-")} - lyhyt["tagit"]
            if uudet:
                lisaa("hitit-biisit", lyhyt["nimi"], ["suomi", *uudet, *("v-" + x[6:] for x in uudet)])
                tilasto["sama biisi: vuosikymmen"] = tilasto.get("sama biisi: vuosikymmen", 0) + 1

    # Lyhyt nimi kelpaa myös listaykkösissä.
    ulos["alias"]["hitit-biisit"] = {h.oma["join me in death"]["nimi"]: ["join me"]}

    # ---- järjestys
    tila[0] = ""
    # Kokeilussa puuttuneet, Deezeristä varmistetut.
    for lid, b in (("perinne-fi-metalli", "Battle Metal"), ("perinne-fi-metalli", "Stand Up and Fight"),
                   ("perinne-fi-rock", "Mitä yhdestä särkyneestä sydämestä"), ("perinne-fi-pop", "Olisitpa sylissäni"),
                   ("uudet-vanha-fi", "Reppu ja reissumies")):     # sanoittaja Reino Helismaa kuoli 1965
        lisaa(lid, b)
    vahvistettu[("vanha", nrm("Reppu ja reissumies"))] = True
    def jarjesta(L, tavoite, n=1500):
        """tavoite: {nimi: sija}. Kirjoittaa listan kärjen uudestaan niin, että tavoitteet toteutuvat."""
        avaimet = {}
        for r in L.r:
            avaimet[r["nimi"]] = (r["i"], 1)
        for nimi, sija in tavoite.items():
            avaimet[nimi] = (sija, 0)
        uudet = ulos["lisaa"].get(L.lid, {})
        nimet = {nrm(r["nimi"]) for r in L.r}
        jono = [x for x in sorted(avaimet, key=lambda x: avaimet[x]) if nrm(x) in nimet or nrm(x) in uudet][:n]
        ulos["suosio"][L.lid] = {x: 1_000_000 - 100 * i for i, x in enumerate(jono)}

    siirtyvat = {}
    for osio, biisit in kaikki.items():
        for i, (b, a) in enumerate(biisit):
            n = nrm(b)
            if osio != "vanha" and a and not vahvistettu[(osio, n)]:
                for d in vuosikymmenet(e.get((nrm(a), n), {}), int(osio) + 9):
                    if str(d) in kaikki and not any(nrm(x) == n for x, _ in kaikki[str(d)]):
                        siirtyvat.setdefault(str(d), []).append((i, b, a))
                        vahvistettu[(str(d), n)] = True
    for d, x in siirtyvat.items():
        for i, b, a in sorted(x, reverse=True):
            kaikki[d].insert(i, (b, a))
    # Vuosikymmenlista: kärki joka toiselle sijalle vuosikymmenen kaikkien biisien joukossa.
    tav = {}
    for osio, biisit in kaikki.items():
        if osio == "vanha":
            continue
        d_rivit = [r["i"] for r in h.r if f"v-{osio}" in r["tagit"]]
        s_rivit = [r for r in h.r if f"suomi-{osio}" in r["tagit"]]
        sija, omat = 0, set()
        for biisi, artisti in biisit:
            n = nrm(biisi)
            if not vahvistettu[(osio, n)] or n in omat:
                continue
            omat.add(n)
            r = next((r for r in [h.oma.get(n)] if r and "suomi" in r["tagit"]), None) or next((r for r in h.rivit(n) if f"suomi-{osio}" in r["tagit"]), None) or h.oma.get(n)
            nimi = r["nimi"] if r else biisi
            paikka = d_rivit[min(2 * sija + 1, len(d_rivit) - 1)] + 0.5 if sija < 100 else 10 ** 9
            tav[nimi] = min(paikka, tav.get(nimi, 10 ** 9))
            sija += 1
        # Muut suomalaiset biisit vasta kärjen 45 jälkeen.
        raja = d_rivit[min(90, len(d_rivit) - 1)] + 0.7
        for r in s_rivit[:400]:
            if puhdas(r["nimi"]) not in omat and nrm(r["nimi"]) not in omat and "ulko" not in r["tagit"] and r["nimi"] not in tav and r["i"] < raja:
                tav.setdefault("~" + r["nimi"], raja + r["i"] / 1e6)
    for k in [k for k in tav if k.startswith("~")]:
        s = tav.pop(k)
        tav.setdefault(k[1:], s)
    jarjesta(h, {k: s for k, s in tav.items() if s < 10 ** 9}, 3000)

    # Yleiset listat: käsin järjestetty kärki ensin, sitten nykyinen järjestys.
    def karkeen(L, biisit, lisattava):
        tav, sija = {}, 0
        for biisi, artisti in biisit:
            n = nrm(biisi)
            r = L.etsi(n)
            if not r:
                if not lisattava(n, artisti):
                    epavarmat.append(f"{L.lid} {biisi}|{artisti}")
                    continue
                lisaa(L.lid, biisi)
                tilasto[f"{L.lid} uusi"] = tilasto.get(f"{L.lid} uusi", 0) + 1
            nimi = r["nimi"] if r else biisi
            if nimi not in tav:
                tav[nimi] = -1000 + sija
                sija += 1
        jarjesta(L, tav)

    karkeen(v, [(b, a) for b, a in kaikki["vanha"]], lambda n, a: vahvistettu.get(("vanha", n)))
    ve = {k: x for k, x in lue("s2-ve.json", {}).items() if VE.search(x[2] + " " + x[0]) and "1992" not in x[2]}
    tunnettu = lambda n, a: bool(a) and bool(e.get((nrm(a), n)))
    for lid, biisit in listat.items():
        if lid == "englanniksi":
            continue
        L = Lista(lid)
        if lid == "kisat-vainelamaa-biisi":
            for k, x in ve.items():
                nimi = re.sub(r"\s*[\(\[].*?[\)\]]", "", x[0]).strip(" -")
                if not L.rivit(k) and k and not re.search(r"vain elämää|intro|remix|karaoke", nimi, re.I):
                    lisaa(lid, nimi)
                    tilasto["Vain elämää uusi"] = tilasto.get("Vain elämää uusi", 0) + 1
            karkeen(L, biisit, lambda n, a: n in ve)
        else:
            karkeen(L, biisit, tunnettu)

    # Yhteislista ja sen osat (kieli, mies, yhtye), alkukirjaimet ja kaksisanaiset: sama biisi samalle paikalle.
    paras = {}
    for luettelo, paino in ((kaikki, 1), ({k: x for k, x in listat.items() if k not in ("kisat-vainelamaa-biisi", "perinne-tangot", "perinne-fi-metalli")}, 1)):
        for osio, biisit in luettelo.items():
            for i, (b, a) in enumerate(biisit):
                if osio not in kaikki or vahvistettu.get((osio, nrm(b))):
                    s = paras.setdefault(nrm(b), [0, b, a])
                    s[0] += 1 / (i + 4)
                    s[2] = s[2] or a
    jono = sorted(paras.values(), key=lambda s: -s[0])
    tyypit = {nrm(a): (t, ty) for a, t, ty, *_ in vihjeet()}
    eng = {nrm(b) for _, _, _, b, _, _, en, _ in vihjeet() if en}
    LAJI = {"m": ["mies"], "n": ["nainen"], "y": ["yhtye"], "d": ["yhtye", "duo"]}
    TYYLI = {"r": "perinne-fi-rock", "p": "perinne-fi-pop", "i": "perinne-iskelma", "h": "perinne-fi-rap", "k": "perinne-fi-metalli"}
    pf = Lista("perinne-biisit-fi")
    muut = {l: Lista(l) for l in ("uudet-kirjain-fi", "uudet-kaksisanaa-fi")}
    osa = {l: Lista(l) for l in [*TYYLI.values(), "perinne-fi-nainen"]}
    kirjaimet = {q["e"].get("a") for q in json.loads((PELI / "kysymykset.json").read_text())["kysymykset"] if q["l"] == "uudet-kirjain-fi"}

    def kaikkialle(b, a, tyyppi, tyylit):
        """Varmasti olemassa oleva biisi niille listoille, joille artisti kuuluu."""
        n = nrm(b)
        if tyyppi not in LAJI or not e.get((nrm(a), n)):
            return
        tagit = ["suomalainen", *LAJI[tyyppi], "englanniksi" if n in eng else "suomeksi"]
        rr = pf.rivit(n)
        if not rr or not any(set(tagit) <= r["tagit"] for r in rr):
            r = pf.oma.get(n)
            lisaa(pf.lid, r["nimi"] if r else b, tagit)
            tilasto["suomibiisit uusi" if not rr else "suomibiisit tagit"] = tilasto.get("suomibiisit uusi" if not rr else "suomibiisit tagit", 0) + 1
        for l in {TYYLI[t] for t in tyylit if t in TYYLI} | ({"perinne-fi-nainen"} if tyyppi == "n" else set()):
            if not osa[l].rivit(n):
                lisaa(l, b)
                tilasto[f"{l} uusi"] = tilasto.get(f"{l} uusi", 0) + 1
        for l, on in (("uudet-kirjain-fi", n[0] in kirjaimet), ("uudet-kaksisanaa-fi", len(n.split()) == 2)):
            if on and not muut[l].rivit(n):
                lisaa(l, b)
                tilasto[f"{l} uusi"] = tilasto.get(f"{l} uusi", 0) + 1

    for a, tyyppi, tyylit, b, *_ in vihjeet():
        kaikkialle(b, a, tyyppi, tyylit)
    for rivit, lajit in ((vanhat_iskelmat, "i"), (vanhat_laulut, "")):
        for b, tyyppi in rivit:
            e.setdefault(("", nrm(b)), {"dz": 9999})
            kaikkialle(b, "", tyyppi, lajit)
    for _, b, a in jono:
        if nrm(a) in tyypit:
            kaikkialle(b, a, *tyypit[nrm(a)])
    laji = {}
    for r in lista("suomalaiset"):
        for a in {nrm(r["nimi"]), *r["al"]}:
            laji.setdefault(a, set()).update(r["tagit"] & {"mies", "nainen", "yhtye", "duo"})
    laulajat = {}
    for (a, b), x in e.items():
        if a and set(x) - {"dz"}:
            laulajat.setdefault(b, set()).add(a)
    for _, b, a in jono[:500]:
        n = nrm(b)
        r = pf.etsi(n)
        if not r or nrm(a) not in tyypit or tyypit[nrm(a)][0] not in LAJI:
            continue
        omat = set(LAJI[tyypit[nrm(a)][0]]) | {"duo"}
        for x in laulajat.get(n, ()):
            omat |= laji.get(x, {"mies", "nainen", "yhtye"})
        pois = sorted((r["tagit"] & {"mies", "nainen", "yhtye"}) - omat)
        if pois and r["tagit"] & omat:
            ulos["tagi_pois"].setdefault(pf.lid, {})[r["nimi"]] = pois
    for n in ("ICH KOMME", "Makso Mitä Makso", "SKYLINE", "Tempo"):
        r = pf.oma.get(nrm(n))
        if r and "englanniksi" in r["tagit"]:
            ulos["tagi_pois"].setdefault(pf.lid, {}).setdefault(r["nimi"], []).append("englanniksi")
            lisaa(pf.lid, r["nimi"], ["suomeksi"])
    if "suomeksi" in pf.oma["join me"]["tagit"]:
        ulos["tagi_pois"].setdefault(pf.lid, {})["Join Me"] = ["suomeksi"]
    tilasto["väärä esittäjätyyppi pois"] = len(ulos["tagi_pois"].get(pf.lid, {}))
    for L in (pf, *muut.values()):
        tav, sija = {}, 0
        for s, b, a in jono:
            n = nrm(b)
            r = L.etsi(n)
            if r or n in ulos["lisaa"].get(L.lid, {}):
                nimi = r["nimi"] if r else ulos["lisaa"][L.lid][n]["n"]
                if nimi not in tav:
                    tav[nimi] = 2 * sija + 0.5 if sija > 40 else -1000 + sija
                    sija += 1
        jarjesta(L, tav, 2500)

    # ---- kirjoitus
    for lid, d in ulos["lisaa"].items():
        m = len(lista(lid))
        ulos["lisaa"][lid] = [{"n": x["n"], "sijalle": m * 7 // 10 if x["syy"] in ("albumi", "vanha artisti") else m // 3, **({"a": sorted(x["a"])} if x["a"] else {}), **({"t": sorted(x["t"])} if x["t"] else {})}
                              for x in sorted(d.values(), key=lambda x: nrm(x["n"]))]
    ulos = {k: x for k, x in ulos.items() if x}
    TULOS.write_text(json.dumps(ulos, ensure_ascii=False, indent=0) + "\n")
    print(json.dumps(tilasto, ensure_ascii=False, indent=1))
    print("tagi_pois", len(ulos.get("tagi_pois", {}).get("hitit-biisit", {})))
    return ulos, epavarmat


if __name__ == "__main__" and "tee" in sys.argv:
    (HAK / "valimuisti" / "s2-epavarmat.txt").write_text("\n".join(tee()[1]))
