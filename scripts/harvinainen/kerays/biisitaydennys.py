"""Suomalaisten artistien biisilistojen aukot (koepelaajien palaute).

    python3 scripts/harvinainen/kerays/biisitaydennys.py hae <pelin-tila> <työkansio>
    python3 scripts/harvinainen/kerays/biisitaydennys.py kirjoita <pelin-tila> <työkansio> <valinnat.py>

hae: iTunesin (country=fi) kaikki artistin biisit (haku, albumit, raidat, featuringit)
ja niistä ne, joita pelin listalla ei ole -> <työkansio>/ehdokkaat.json.
kirjoita: käsin läpikäydyt valinnat -> data/korjaukset/biisit2.json.
"""
import json, os, re, sys, glob, collections

HAK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HAK)
sys.path.insert(0, os.path.join(HAK, "kerays"))
import wd  # noqa: E402
import biisit_suomi as bs  # noqa: E402

ULKOM = {"biisit-abba", "biisit-queen", "biisit-the-beatles"}
EI = re.compile(r"\b(live|remix|rmx|instrumental|instrumentaali|karaoke|playback|backing track|demo|mix)\b", re.I)


def avain(t):
    return bs.nrm(t).replace(" ", "")


def artistit(tila):
    """lista-id -> (näyttönimi, hakutermit)."""
    kys = json.load(open(os.path.join(tila, "kysymykset.json")))["kysymykset"]
    lidit = [k["id"] for k in kys if k["id"].startswith("biisit-") and k["id"] not in ULKOM]
    eh = {}
    for v in bs.ehdokkaat():
        for n in [v["nimi"], *v["termit"]]:
            eh.setdefault("biisit-" + bs.tunniste(n), v)
    ulos = {}
    for lid in lidit:
        v = eh.get(lid)
        k = next(x["k"] for x in kys if x["id"] == lid)
        ulos[lid] = v
        if not v:
            print("ei artistia:", lid, k)
    return lidit, ulos


def mukana(artisti, rivi):
    """Onko artisti mukana raidalla (pää- tai vierailijana)."""
    a = bs.nrm(artisti)
    osat = re.split(r"\s*(?:,|&|\bfeat\.?|\bft\.?|\bfeaturing\b|\bja\b|\bx\b|\+|\(|\)|\[|\]|\bwith\b|\bvs\.?)\s*",
                    rivi.get("artistName", ""), flags=re.I)
    if any(bs.nrm(o) == a for o in osat if o):
        return True
    for m in re.finditer(r"[\(\[]\s*(?:feat\.?|ft\.?|featuring)\s+([^\)\]]*)", rivi.get("trackName", ""), re.I):
        if any(bs.nrm(o) == a for o in re.split(r"\s*(?:,|&|\bja\b|\bx\b)\s*", m.group(1))):
            return True
    return False


def raidat(v):
    paras = None
    for term in v["termit"]:
        rivit = bs.itunes_haku(term)
        tasan = [r for r in rivit if r.get("artistName", "").lower() == term.lower()]
        if paras is None or len(tasan) > len(paras[2]):
            paras = (term, rivit, tasan)
    term, rivit, tasan = paras
    if not tasan:
        return None
    aid = collections.Counter(r["artistId"] for r in tasan[:30]).most_common(1)[0][0]
    nimi = next(r["artistName"] for r in tasan if r["artistId"] == aid)
    kaikki = [dict(r, _l="haku") for r in rivit]
    albumit = [c for c in bs.lookup(aid, "album") if c.get("wrapperType") == "collection"]
    erat, era, summa = [], [], 0
    for c in albumit:
        if bs.LIVE.search(c.get("collectionName", "")):
            continue
        tc = c.get("trackCount", 10) or 10
        if era and (summa + tc > 450 or len(era) >= 60):
            erat.append(era); era, summa = [], 0
        era.append(c); summa += tc
    if era:
        erat.append(era)
    for era in erat[:10]:
        ids = ",".join(str(c["collectionId"]) for c in era)
        kaikki += [dict(r, _l="albumi") for r in bs.lookup(ids, "song", limit=500)]
    kaikki += [dict(r, _l="artisti") for r in bs.lookup(aid, "song")]
    ulos = []
    for r in kaikki:
        if r.get("wrapperType") != "track":
            continue
        an = r.get("artistName", "")
        if an.lower() == nimi.lower():
            if r.get("artistId") != aid:
                continue
            r["_rooli"] = "oma"
        elif mukana(nimi, r):
            r["_rooli"] = "yhteis"
        else:
            continue
        ulos.append(r)
    return nimi, aid, ulos


def pelin_lista(tila, lid):
    return json.load(open(os.path.join(tila, lid + ".json")))


def hae_kaikki(tila, tyo):
    lidit, art = artistit(tila)
    polku = os.path.join(tyo, "ehdokkaat.json")
    tulos = json.load(open(polku)) if os.path.exists(polku) else {}

    def jarjestys(lid):  # tunnetuimmat ensin
        v = art.get(lid)
        return -(v["pisteet"] if v else 0)
    for lid in sorted(lidit, key=jarjestys):
        if lid in tulos or not art.get(lid):
            continue
        try:
            x = raidat(art[lid])
        except SystemExit as e:
            print("VIRHE", lid, e, flush=True); continue
        if not x:
            print("ei osumia", lid, flush=True); continue
        nimi, aid, rr = x
        on = {avain(a) for r in pelin_lista(tila, lid) for a in (r[0], r[2])}
        uudet = collections.OrderedDict()
        for r in rr:
            t0 = r["trackName"]
            t = bs.siivoa(t0)
            if not bs.kelpo(t) or not bs.kelpo(t0) or EI.search(t):
                continue
            k = avain(t)
            if k in on or any(avain(y) in on for y in bs.aliakset(t)):
                continue
            u = uudet.setdefault(k, {"n": t, "r": r["_rooli"], "raaka": t0, "art": r["artistName"],
                                     "v": r.get("releaseDate", "")[:4], "g": r.get("primaryGenreName"),
                                     "alb": r.get("collectionName", ""), "kpl": 0})
            u["kpl"] += 1
            u["v"] = min(u["v"], r.get("releaseDate", "9999")[:4])
        tulos[lid] = {"nimi": nimi, "uudet": list(uudet.values()), "listalla": len(on)}
        print(f"{lid}: {len(uudet)} puuttuu", flush=True)
        json.dump(tulos, open(polku, "w"), ensure_ascii=False)


if __name__ == "__main__":
    if sys.argv[1] == "hae":
        hae_kaikki(sys.argv[2], sys.argv[3])
