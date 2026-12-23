"""Levyjahdin täydennys: suomalaisten artistien biisit Deezerin avoimesta rajapinnasta.

    python3 scripts/harvinainen/kerays/deezer.py hae      (verkosta välimuistiin, jatkaa kesken jäänyttä)
    python3 scripts/harvinainen/kerays/deezer.py tee      (välimuistista data/korjaukset/deezer.json)

Artistit: pelin lista "suomalaiset" suosiojärjestyksessä. Jokaiselta haetaan
nimellä löytyvät ehdokkaat ja suosituimmat 100 biisiä, ja niiltä, joiden
biisejä peli kysyy ("Nimeä Dingon biisi"), myös albumien raidat. Raja on 50 pyyntöä viidessä sekunnissa.
"""
import collections, json, math, os, re, sqlite3, sys, threading, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HAK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HAK))
from nimet import nrm  # noqa: E402

PELI = HAK.parents[1] / "palvelin" / "harvinainen"
KANTA = Path(os.environ.get("DEEZER_KANTA", HAK / "valimuisti" / "deezer.sqlite"))
lukko = threading.Lock()
kanta = sqlite3.connect(KANTA, check_same_thread=False)
kanta.execute("CREATE TABLE IF NOT EXISTS vm (polku TEXT PRIMARY KEY, data TEXT)")
_seuraava = [0.0]


def hae(polku, vain_muisti=False):
    with lukko:
        r = kanta.execute("SELECT data FROM vm WHERE polku = ?", (polku,)).fetchone()
    if r:
        return json.loads(r[0])
    if vain_muisti:
        return {}
    for yritys in range(6):
        with lukko:                      # tahti: 9 pyyntöä sekunnissa
            nyt = time.time()
            odota = max(0, _seuraava[0] - nyt)
            _seuraava[0] = max(nyt, _seuraava[0]) + float(os.environ.get("DEEZER_VALI", 0.112))
        time.sleep(odota)
        try:
            with urllib.request.urlopen(urllib.request.Request(
                    "https://api.deezer.com/" + polku, headers={"User-Agent": "music-quiz-data/1.0"}), timeout=20) as v:
                d = json.load(v)
        except Exception:
            time.sleep(2 * (yritys + 1))
            continue
        if d.get("error", {}).get("code") == 4:      # raja täynnä
            time.sleep(3)
            continue
        with lukko:
            kanta.execute("INSERT OR REPLACE INTO vm VALUES (?, ?)", (polku, json.dumps(d, ensure_ascii=False)))
            kanta.commit()
        return d
    return {}


def pelin_lista(lid):
    tiedostot = sorted((PELI / lid).glob("*.json")) if (PELI / lid).is_dir() else [PELI / f"{lid}.json"]
    rivit = {}
    for t in tiedostot:
        for alias, tunnus, nimi, pop, tagit in json.loads(t.read_text()):
            rivit.setdefault(tunnus, {"nimi": nimi, "pop": pop, "tagit": tagit.split(), "al": set()})["al"].add(alias)
    return sorted(rivit.values(), key=lambda r: -r["pop"])


def haku(nimi):
    return "search/artist?" + urllib.parse.urlencode({"q": nimi, "limit": 15})


def ehdokkaat(nimi, **kw):
    n = nrm(nimi)
    return [a for a in hae(haku(nimi), **kw).get("data", []) if nrm(a["name"]) == n][:4]


def albumit(aid, **kw):
    return hae(f"artist/{aid}/albums?limit=100", **kw).get("data", [])


def biisikysymykset():
    """Artistin nimi vertailumuodossa -> kysymys "Nimeä X:n biisi"."""
    kaikki = json.loads((PELI / "kysymykset.json").read_text())["kysymykset"]
    return {nrm(q["id"][7:].replace("-", " ")): q for q in kaikki if q["id"].startswith("biisit-")}


def raitahaku(nimi, **kw):
    """Artistin nimellä löytyvät raidat. Osalta suosituimpien lista on Deezerissä tyhjä, mutta haku löytää biisit."""
    return [t for i in (0, 100) for t in hae("search?" + urllib.parse.urlencode({"q": nimi, "limit": 100, "index": i}), **kw).get("data", [])]


def nouda(r):
    raitahaku(r["nimi"])
    for a in ehdokkaat(r["nimi"]):
        hae(f"artist/{a['id']}/top?limit=100")
        if nrm(r["nimi"]) in KYSYTYT:
            for al in albumit(a["id"])[:40]:
                hae(f"album/{al['id']}/tracks?limit=100")


ARTISTEJA = 1500
KYSYTYT = biisikysymykset()
# Teemalistat: lista -> (albumihaut, albumin nimi, ei nimessä, raidan nimi).
# Raidan nimi riittää ilman albumiakin, kun esittäjä on suomalainen.
TEEMAT = {
    "perinne-tangot": (["suomalaiset tangot", "suuret suomalaiset tangot", "tangot suosikkia", "tangokuningas", "tangomarkkinat",
                        "tangon taikaa", "tangoja", "suomalainen tango", "satumaa tangot", "kauneimmat tangot", "tangokuningatar"],
                       r"suomalais\w+ tango|tangomarkkina|tangokuninga|tangon taikaa|suosikkia / .*tango|suosikkia / satumaa|kauneimmat tangot",
                       r"kansainväli|jalousie", r"tango(n|a|t)?\b"),
    "laulut-kansan": (["kansanlauluja", "suomalaisia kansanlauluja", "kansanlaulut", "kauneimmat kansanlaulut",
                       "karjalaisia kansanlauluja", "kansanlauluja suomi", "rakkaimmat kansanlaulut"],
                      r"kansanlaul", r"kuula|virsi|kaupungista|surullinen|pieni|viihteen|Heavy", None),
    "laulut-isanmaa": (["isänmaallisia lauluja", "sota-ajan laulut", "sotilaslauluja", "isänmaan"],
                       r"isänmaallis|isänmaan marss|sota-ajan laul", None, None),
    "teema-virsi": (["virsiä", "kauneimmat virret", "virret", "suomalaisia virsiä", "hengellisiä lauluja", "rakkaimmat virret",
                     "hengelliset laulut"],
                    r"virsiä|virret|hengelli", r"tekoäly|kansanlaul|joulu", None),
    "teema-valssi": (["valssit", "suomalaiset valssit", "valsseja", "kauneimmat valssit"], r"valssi(t|en)?\b.*|valsseja",
                     r"humppaan|jenkkoja|tangoja|menneiltä|saimaan|saarenmaan|orpopojan", r"valssi\b"),
    "teema-humppa": (["humpat", "humppaa", "jenkat", "suomalaiset humpat", "jenkka", "suomalaiset jenkat"],
                     r"jenkat ja polkat|suomalaiset humpat|humppaa 1|jenkkaa ja polkkaa", None, r"(humppa|jenkka|polkka)\b"),
}


def albumihaku(q, **kw):
    return hae("search/album?" + urllib.parse.urlencode({"q": q, "limit": 60}), **kw).get("data", [])


def teema_albumit(lid, **kw):
    haut, on, ei, _ = TEEMAT[lid]
    al = {a["id"]: a for q in haut for a in albumihaku(q, **kw)}
    return [a for a in al.values() if re.search(on, a["title"], re.I) and not (ei and re.search(ei, a["title"], re.I))]


if __name__ == "__main__" and "hae" in sys.argv:
    kaikki = pelin_lista("suomalaiset")
    artistit = [r for i, r in enumerate(kaikki) if i < ARTISTEJA or nrm(r["nimi"]) in KYSYTYT]
    print("kysytyistä puuttuu:", sorted(set(KYSYTYT) - {nrm(r["nimi"]) for r in artistit}), flush=True)
    t0 = time.time()
    with ThreadPoolExecutor(32) as p:
        for n, _ in enumerate(p.map(nouda, artistit), 1):
            if n % 100 == 0:
                print(n, round(time.time() - t0), "s", kanta.execute("SELECT COUNT(*) FROM vm").fetchone()[0], flush=True)
        for lid in TEEMAT:
            al = teema_albumit(lid)
            list(p.map(lambda a: hae(f"album/{a['id']}/tracks?limit=100"), al))
            print(lid, len(al), "albumia", flush=True)
    print("valmis")


# ---------------------------------------------------------------- vertailu peliin

ROSKA = re.compile(r"\b(intro|outro|skit|interlude|medley|karaoke|playback|instrumental|instrumentaali|potpuri|potpourri|"
                   r"commentary|remix|megamix|mix|live|demo|radio edit|osa \d+|part \d+|pt|trailer|äänitys|vip)\b|medley|sikermä|Pt\.", re.I)


# Saksaa, romaniaa, espanjaa, hollantia ja ruotsia: samannimisten artistien biisejä.
VIERAS = set("nicht ich und der das ist zu von vom mein meine dein voor ik ogen sterren de dor drag dragostea ochii nu pune pentru "
             "el los las que tengo soy playa sexo noche corazon amor amo grande um uma sua sorte sinta casa todo mundo vai carona di "
             "il che non fuori som och pa mig dig jag ar du det ett vill hai haide fir vino le les des est je mon tu mi".split()) - {"vai"}
FI_MUOTO = re.compile(r"(ssa|lla|sta|lta|lle|ksi|nen|mme|tte|kaan|aan|een|iin|uun|inen|uus|ton|lee|vat|taa|kaa|jat|set)$|(.)\\2.*(.)\\3|uo|ie[ln]|yy|aa|uu")


def siisti(raita):
    """Raidan nimi pelaajan kirjoittamassa muodossa, tai None jos se ei ole oma biisinsä."""
    t = raita.get("title_short") or raita.get("title") or ""
    if ROSKA.search(raita.get("title_version") or ""):
        return None
    t = re.sub(r"\s*[\(\[].*?[\)\]]", "", t)
    t = re.sub(r"\s+[-–/]\s+.*$", "", t).strip(" .-–*\"")
    if not nrm(t) or ROSKA.search(t) or len(t) > 60 or nrm(t).isdigit() or len(nrm(t)) < 3:
        return None
    return t[0].upper() + t[1:] if t.islower() else t


def raidat(aid, nimi, albumeista):
    """[(nimi, rank, sija, albumi)] artistin omista raidoista, suosituimmat ensin. Sija on None, jos biisi ei ole kärjessä."""
    ulos = {}
    top = hae(f"artist/{aid}/top?limit=100", vain_muisti=True).get("data", [])
    muut = [{**r, "album": a} for a in albumit(aid, vain_muisti=True)[:40]
            for r in hae(f"album/{a['id']}/tracks?limit=100", vain_muisti=True).get("data", [])] if albumeista else []
    haetut = [r for r in raitahaku(nimi, vain_muisti=True) if r.get("artist", {}).get("id") == aid]
    if len(top) < 20:       # lista vajaa: kärki hausta suosion mukaan
        top = sorted(top + haetut, key=lambda r: -r.get("rank", 0))
    else:
        muut = haetut + muut
    for i, r in enumerate(top + muut):
        if i >= len(top) and r.get("artist", {}).get("id") != aid:
            continue
        n = siisti(r)
        if n and re.search(r":|\bop\b|\bno\b\. ?\d|\b(sonata|concerto|symphony|violin|hidden track|version|soundtrack|movement|suite)\b", n, re.I):
            continue
        if n and nrm(n) not in ulos:
            ulos[nrm(n)] = (n, r.get("rank", 0), len(ulos) if i < len(top) else None, r["album"]["id"])
    return list(ulos.values())


def aliakset(lista):
    return {a for r in lista for a in r["al"]} | {nrm(r["nimi"]) for r in lista}


def ilman_the(n):
    return re.sub(r"^the ", "", n)


def tee():
    lisaa = collections.defaultdict(dict)
    # Peli sisältää jo edellisen ajon lisäykset, joten ne eivät näy enää
    # puuttuvina: uusi ajo täydentää tiedostoa. Alusta: poista tiedosto,
    # rakenna peli ja aja uudestaan.
    vanha = HAK / "data" / "korjaukset" / "deezer.json"
    if vanha.exists():
        for lid, rivit in json.loads(vanha.read_text())["lisaa"].items():
            lisaa[lid] = {nrm(r["n"]): r for r in rivit}
    suomi = {nrm(r["nimi"]): r for r in reversed(pelin_lista("suomalaiset"))}
    kaikki_fi = pelin_lista("perinne-biisit-fi")
    tutut_fi = {nrm(r["nimi"]): r for r in kaikki_fi}
    fi_al = aliakset(kaikki_fi)
    osalistat = {lid: aliakset(pelin_lista(lid)) for lid in ("perinne-fi-nainen", "perinne-fi-metalli", "perinne-iskelma", "perinne-fi-rock", "perinne-fi-rap", "perinne-fi-pop")}
    kysytyt = biisikysymykset()

    # Kieli sanoista: kummassa joukossa sana on yleisempi.
    sanat = {k: collections.Counter() for k in ("suomeksi", "englanniksi")}
    for r in kaikki_fi:
        for k in sanat:
            if k in r["tagit"]:
                sanat[k].update(nrm(r["nimi"]).split())

    def kieli(n):
        if re.search(r"[^a-zåäöéü0-9 ',.!?&:-]", n.lower()):
            return []
        w = nrm(n).split()
        if VIERAS & set(w) or "schw" in n.lower():
            return []
        # Vähintään puolet sanoista pitää olla ennestään tuttua suomea.
        if not re.search("[äö]", n) and sum(sanat["suomeksi"][x] > sanat["englanniksi"][x] for x in w) < len(w) / 2:
            return ["englanniksi"] if all(sanat["englanniksi"][x] >= 3 and sanat["englanniksi"][x] > sanat["suomeksi"][x] for x in w) else []
        p = sum(math.log((sanat["suomeksi"][w] + .5) / (sanat["englanniksi"][w] + .5) / 5) if sanat["suomeksi"][w] + sanat["englanniksi"][w]
                else (0.6 if FI_MUOTO.search(w) else -0.8) for w in nrm(n).split()) + (2 if re.search("[äö]", n) else 0)
        en = all(sanat["englanniksi"][x] >= 3 and sanat["englanniksi"][x] > sanat["suomeksi"][x] for x in w)
        return ["suomeksi"] if p > 0.5 else ["englanniksi"] if en else []

    # Deezerin suosio -> pelin suosio niistä biiseistä, jotka ovat jo listalla.
    parit, valitut, raportti = [], [], []
    artistit = [r for i, r in enumerate(pelin_lista("suomalaiset")) if i < ARTISTEJA or nrm(r["nimi"]) in kysytyt]
    for a in artistit:
        an = nrm(a["nimi"])
        q = kysytyt.get(an)
        lista = pelin_lista(q["l"]) if q else None
        al = aliakset(lista) if q else None
        paras = None
        for e in ehdokkaat(a["nimi"], vain_muisti=True):
            rt = raidat(e["id"], a["nimi"], bool(q))
            if q:
                osuu = sum(nrm(n) in al for n, *_ in rt)
            else:
                osuu = sum(nrm(n) in tutut_fi and ("suomeksi" in tutut_fi[nrm(n)]["tagit"] or " " in nrm(n)) and len(nrm(n)) > 5 for n, *_ in rt)
            if rt and (not paras or osuu > paras[0]):
                paras = (osuu, rt, e)
        # Pieni artisti, jonka biisejä pelissä ei vielä ole: riittää, että
        # selvä enemmistö nimistä on suomea (samanniminen ulkomainen karsiutuu).
        if not q and paras and paras[0] < 2 and len(paras[1]) >= 4 and \
                sum(kieli(n) == ["suomeksi"] for n, *_ in paras[1]) >= 0.6 * len(paras[1]):
            valitut.append((a, None, None, None, [(n, rk, i) for n, rk, i, _ in paras[1] if kieli(n) == ["suomeksi"]]))
            continue
        if not paras or paras[0] < (4 if q else 2) or paras[0] < len(paras[1]) * 0.12:
            raportti.append((a["nimi"], "ei varmaa osumaa", bool(q)))
            continue
        # Samanniminen ulkomainen artisti on usein samalla Deezer-sivulla
        # (Dingo, Ibe, Turisti). Raita kelpaa, jos sen albumilla on muitakin
        # tuttuja biisejä tai jos artisti laulaa suomeksi ja nimi on suomea.
        tuttu = lambda n: nrm(n) in (al if q else fi_al)
        omia = [n for n, *_ in paras[1] if tuttu(n)]
        suomenkielinen = sum(kieli(n) == ["suomeksi"] for n in omia) >= 0.5 * len(omia)
        alb = collections.defaultdict(list)
        for n, _, _, x in paras[1]:
            alb[x].append(tuttu(n) and (kieli(n) == ["suomeksi"] or not suomenkielinen))
        rt = [(n, rk, i) for n, rk, i, x in paras[1]
              if tuttu(n) or (suomenkielinen and kieli(n) == ["suomeksi"])
              or (not suomenkielinen and kieli(n) and sum(alb[x]) >= 2 and sum(alb[x]) >= 0.3 * len(alb[x]))]
        valitut.append((a, q, lista, al, rt))
        parit += [(rk, tutut_fi[nrm(n)]["pop"]) for n, rk, _ in rt if nrm(n) in tutut_fi and rk]
    parit.sort()
    lohko = max(1, len(parit) // 40)
    kayra = [(parit[i][0], sorted(p for _, p in parit[i:i + lohko])[lohko // 3]) for i in range(0, len(parit) - lohko, lohko)]

    def suosio(rk):
        arvo = kayra[0][1]
        for raja, p in kayra:
            if rk >= raja:
                arvo = max(arvo, p)
        return round(arvo, 2)

    uusia_q = collections.Counter()
    for a, q, lista, al, rt in valitut:
        omat = [t for t in a["tagit"] if t in ("mies", "nainen", "yhtye", "duo")]
        tunnetut = [nrm(n) for n, _, _ in rt if nrm(n) in fi_al]
        for n, rk, sija in rt:
            k = nrm(n)
            if q and k not in al and ilman_the(k) not in al:
                lisaa[q["l"]].setdefault(k, {"n": n, "sijalle": max(3, sija) if sija is not None else int(len(lista) * 0.6)})
                uusia_q[a["nimi"]] += 1
            if k not in fi_al:
                lisaa["perinne-biisit-fi"].setdefault(k, {"n": n, "s": suosio(rk), "t": ["suomalainen", *omat, *kieli(n)]})
            for lid, on in osalistat.items():
                kuuluu = "nainen" in omat if lid == "perinne-fi-nainen" else \
                    len(tunnetut) >= 5 and sum(t in on for t in tunnetut) >= 0.6 * len(tunnetut)
                if kuuluu and k not in on:
                    lisaa[lid].setdefault(k, {"n": n, "s": suosio(rk)})

    for lid, (_, _, _, nimi_re) in TEEMAT.items():
        lista = pelin_lista(lid)
        al = aliakset(lista)
        maarat = collections.Counter()
        nimet = {}
        etu = re.compile(r"^([^:]{3,25}?)\s*:\s*")      # "Merikanto : Aa tuuti lasta"
        saveltajat = set()
        for x in teema_albumit(lid, vain_muisti=True):
            for r in hae(f"album/{x['id']}/tracks?limit=100", vain_muisti=True).get("data", []):
                n = siisti(r)
                e = etu.match(n or "")
                if e:
                    saveltajat |= {nrm(e[1]), nrm(e[1]).split()[0]}
                    n = n[e.end():] if lid != "laulut-kansan" or nrm(e[1]) in ("trad", "kansanlaulu") else None
                if n and nrm(n) and nrm(n) not in al:
                    maarat[nrm(n)] += 1
                    nimet.setdefault(nrm(n), n)
        if nimi_re:
            for _, _, _, _, rt in valitut:
                for n, _, _ in rt:
                    if re.search(nimi_re, n, re.I) and nrm(n) not in al:
                        maarat[nrm(n)] += 0
                        nimet.setdefault(nrm(n), n)
        for k, m in maarat.items():
            if k in saveltajat:
                continue
            # usealla levyllä = tutumpi
            lisaa[lid][k] = {"n": nimet[k], "sijalle": int(len(lista) * (0.25 if m >= 4 else 0.45 if m >= 2 else 0.75))}

    # Samat biisit myös kysymyksiin nimen muodosta: alkukirjain, kaksi sanaa
    # ja "nimessä on sana X". Sana tarkistetaan listan nykyisistä biiseistä.
    omat_biisit = {nrm(n): n for *_, rt in valitut for n, _, _ in rt}
    kaikki_k = json.loads((PELI / "kysymykset.json").read_text())["kysymykset"]
    kirjaimet = {x["e"].get("a") for x in kaikki_k if x["l"] == "uudet-kirjain-fi"}
    muodot = {"uudet-kirjain-fi": lambda n: [] if n[0] in kirjaimet else None, "uudet-kaksisanaa-fi": lambda n: [] if len(n.split()) == 2 else None}
    for lid, ehto in muodot.items():
        lista = pelin_lista(lid)
        al = aliakset(lista)
        for n, nimi in omat_biisit.items():
            if n not in al and ehto(n) is not None:
                lisaa[lid][n] = {"n": nimi, "sijalle": int(len(lista) * 0.8)}
    kaikki_k = json.loads((PELI / "kysymykset.json").read_text())["kysymykset"]
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import biisinimet as b1
    import biisinimet2 as b2
    fikaup = re.compile(r"(?<![^\W\d_])(?:" + "|".join(b1.FI_KAUPUNGIT.values()) + r")(?![^\W\d_])")
    tagittajat = {"nimet-biisit": lambda n: b1.tagit(n, {}, {}, set(), set(), fikaup, True),
                  "nimet2-biisit": lambda n: b2.tagit(n, True, False)}
    for lid, tagita in tagittajat.items():
        lista = pelin_lista(lid)
        al = aliakset(lista)
        kaytossa = {t for x in kaikki_k if x["l"] == lid for ryhma in x["e"].get("t", []) for t in ryhma}
        for n, nimi in omat_biisit.items():
            t = sorted(set(tagita(nimi)) & kaytossa) if n not in al else []
            if t:
                lisaa[lid][n] = {"n": nimi, "sijalle": int(len(lista) * 0.8), "t": t}

    ulos = {"lisaa": {lid: sorted(d.values(), key=lambda x: nrm(x["n"])) for lid, d in sorted(lisaa.items())}}
    (HAK / "data" / "korjaukset" / "deezer.json").write_text(json.dumps(ulos, ensure_ascii=False, indent=0) + "\n")
    print("artisteja", len(valitut), "ilman varmaa osumaa", len(raportti), "joista kysyttyjä", [r[0] for r in raportti if r[2]])
    print({lid: len(d) for lid, d in ulos["lisaa"].items() if not lid.startswith("biisit-")})
    print("pieniä ilman osumaa:", [r[0] for r in raportti][:60])
    print("biisikysymyksiin", sum(uusia_q.values()), uusia_q.most_common(25))
    return ulos


if __name__ == "__main__" and "tee" in sys.argv:
    tee()
