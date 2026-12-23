"""Suomalaisten artistien biisilistojen aukot (koepelaajien palaute).

    python3 scripts/harvinainen/kerays/biisitaydennys.py hae <pelin-tila> <työkansio>
    python3 scripts/harvinainen/kerays/biisitaydennys.py kirjoita <pelin-tila> <työkansio>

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


# ---------------------------------------------------------------- käsin karsinta

# Kaimat ja äänikirjat: artistin nimellä mutta ei hänen (esittäjäkentän osa).
VIERAS = {
    "vesa-matti-loiri": ["Kusela", "Rag Paananen", "Silvasti"],
    "frederik": ["Nina &", "Pako &", "Fætr"],
    "mirella": ["Frank &", "CJ Stone", "LENNO", "Scotty", "Yo Fresh"],
    "hanoi-rocks": ["Fallen Angels"],
    "him": ["She & Him"],
    "dingo": ["Quoxx"],
    "hector": ["Tito", "Lundell", "ASH", "Folley"],
    "danny": ["Bharath", "Funkatomic", "Daniel, Danny", "RosvoSektori", "Q-Samo"],
    "ares": ["Larrisa", "Pusula", "Bvcovia", "Liviu", "Oscar", "LEWI"],
    "irina": ["Romel", "WUno", "Bleiz", "Cobra", "Nick L.A", "LARA", "Invisible", "DJ Runo", "Spetyusz", "Jerry Spoon"],
    "erin": ["bnkr44", "Aric", "Karno"],
    "benjamin": ["Sawano", "Saida", "Tess"],
    "stig": ["Jimi Python", "Hilltop", "Kapitány", "Duntastic", "Enkáel", "V-Slim", "AIVOT"],
    "kasmir": ["tyDi", "KAŠMIR", "Heavyweight", "View"],
    "sanni": ["Reetta", "Drescher"],
    "poets-of-the-fall": ["Ollie T"],
    "pyhimys": ["HUGEL", "Critical"],
    "ibe": ["Chris Faust", "DIME", "AfroSelecta", "Teemax", "Don Luca"],
    "michael-monroe": ["Corky", "Kinetik", "Hundred Million", "Black Eyed Sons", "Elliot's Crazy", "New Life",
                       "Three Decades", "Andrea Brosio", "Full Moon", "Mount Mary", "Humane", "Rock-Criminals"],
}
# Vain nämä yhteistyöt ovat varmasti oikean artistin.
VAIN = {"evelina": ["JVG", "Brädi", "Abreu", "Robin Packalen", "Radio Suomipop", "Mikael Laurent", "Sonia",
                    "Sara Siipola", "David Zaid", "Ellinoora"]}
EI_NIMI = {
    "ares": ["Baby", "Umblator", "Lovv", "De Piatra", "Rockxana", "Sezonul Meu", "Frica", "Gloante", "The NANA Song",
             "Cand Ma Vede", "Am Plecat"],
    "kikka": ["S.O.S.", "Glowing", "Bit By Bit", "Somebody To Love", "Somebody To Love (135 BPM)", "Take My Breath Away",
              "Take My Breath Away (132 BPM)", "Devil Gate Drive", "Singing In the Rain", "Take Me Home", "In The Sun"],
    "robin-packalen": ["Kun pojat tuloo takaasin", "Rakkahin", "Muuta ei tarvita", "Gadis Malaysia", "Tanda Cinta",
                       "Teman", "Regnbuen"],
    "dingo": ["Tear the Roof Off", "Synth Ack Ack Attack"],
    "erin": ["Ngamen 3", "Ngamen 7"],
}

# Tunnetut hitit: (lista, nimi) -> (sija artistin listalla, julkaisuvuosikymmen, esittäjien tagit).
HITIT = {
    ("erika-vikman", "Ruoska"): (3, 2020, "duo mies nainen g-pop pop"),
    ("kaarija", "Ruoska"): None,
    ("robin-packalen", "Miten eskimot suutelee?"): (15, 2010, "mies nainen g-pop pop"),
    ("sanni", "Miten eskimot suutelee?"): (12, 2010, "mies nainen g-pop pop"),
    ("sanni", "Flexaa"): (10, None, ""),
    ("robin-packalen", "Boom Kah"): None,
    ("mikael-gabriel", "Boom Kah"): (8, 2010, "mies g-pop g-rap pop rap"),
    ("anna-puu", "Lupaatko"): (10, None, ""),
    ("vesala", "Tule lähemmäs Beibi 2018"): (20, None, ""),
    ("jvg", "Miami"): (25, None, ""),
    ("jvg", "Swäg"): (30, None, ""),
    ("jvg", "Me ollaan ne, Pt. 2"): (20, None, ""),
    ("cheek", "Ku Kanye Kanyee"): (30, None, ""),
    ("kasmir", "Milloin nään sut uudestaan?"): (12, None, ""),
}


def nimilla(lid, n):
    return next((v for (l, m), v in HITIT.items() if "biisit-" + l == lid and avain(m) == avain(n)), None)


def valitut(tyo):
    """(lista, nimi, esittäjäkenttä, vuosi)."""
    e = json.load(open(os.path.join(tyo, "ehdokkaat.json")))
    for lid, x in e.items():
        a = lid[7:]
        for u in x["uudet"]:
            n, art = u["n"], u["art"]
            if len(n) > 55 or (art.count(",") > 3 and len(art) > 90) or " / " in n:
                continue
            if re.match(r"(Kullervo|Chapter|Luku )", n) or re.search(r"\b(Act|Op\.|BWV|Kappale \d|Jakso|BPM)\b", n):
                continue
            if any(v.lower() in art.lower() for v in VIERAS.get(a, [])):
                continue
            if a in VAIN and not any(v.lower() in art.lower() for v in VAIN[a]):
                continue
            if avain(n) in {avain(y) for y in EI_NIMI.get(a, [])}:
                continue
            yield lid, n, art, u["v"]


def kirjoita(tila, tyo):
    lisaa = collections.defaultdict(list)
    pituus = {}
    for lid, n, art, v in valitut(tyo):
        if lid not in pituus:
            pituus[lid] = len({r[1] for r in pelin_lista(tila, lid)})
        h = nimilla(lid, n)
        rivi = {"n": n, "sijalle": h[0] if h else int(pituus[lid] * 0.6)}
        al = bs.aliakset(n)
        if al:
            rivi["a"] = al
        lisaa[lid].append(rivi)

    def rivit(hak):
        return [r for f in glob.glob(os.path.join(tila, hak, "*.json")) for r in json.load(open(f))]
    perinne = {r[0] for r in rivit("perinne-biisit-fi")}
    hitit = {r[0]: r for r in rivit("hitit-biisit")}
    for (a, n), h in HITIT.items():
        if not h or not h[1]:
            continue
        kieli = "suomeksi"
        if bs.nrm(n) not in perinne:
            lisaa["perinne-biisit-fi"].append({"n": n, "t": ["suomalainen", kieli, *h[2].split()], "sijalle": 400})
        if not any(x["n"] == n for x in lisaa["hitit-biisit"]) and bs.nrm(n) not in hitit:
            t = ["suomi", f"v-{h[1]}", f"suomi-{h[1]}", "duetto"]
            lisaa["hitit-biisit"].append({"n": n, "t": t, "sijalle": 1500})
    ulos = os.path.join(HAK, "data", "korjaukset", "biisit2.json")
    json.dump({"lisaa": lisaa}, open(ulos, "w"), ensure_ascii=False, indent=1)
    print(len(lisaa), "listaa,", sum(map(len, lisaa.values())), "lisäystä")


if __name__ == "__main__":
    if sys.argv[1] == "hae":
        hae_kaikki(sys.argv[2], sys.argv[3])
    else:
        kirjoita(sys.argv[2], sys.argv[3])
