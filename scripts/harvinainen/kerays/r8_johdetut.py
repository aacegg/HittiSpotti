"""r8-uudet: pelin nykyisistä listoista johdetut kysymykset (biisien ja artistien nimet).

Käytetään tiedostosta r8-uudet.py. Lukee pelin listat hakemistosta
palvelin/harvinainen tai ympäristömuuttujan HARV_PELI osoittamasta kopiosta.
"""
import json, os, re

JUURI = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
PELI = os.environ.get("HARV_PELI") or os.path.join(JUURI, "palvelin", "harvinainen")
_muisti = {}


def lista(lid):
    """Pelin lista: [{n, s, t(set), a}], sama vastaus kerran."""
    if lid not in _muisti:
        p = os.path.join(PELI, lid)
        rivit = json.load(open(p + ".json")) if os.path.exists(p + ".json") else [
            r for f in sorted(os.listdir(p)) for r in json.load(open(os.path.join(p, f)))]
        m = {}
        for a, i, n, s, t in rivit:
            m.setdefault(i, {"n": n, "s": s, "t": set(t.split()), "a": set()})["a"].add(a)
        _muisti[lid] = sorted(m.values(), key=lambda r: (-r["s"], r["n"]))
    return _muisti[lid]


def avain(n):
    return re.sub(r"[^a-z0-9åäö]+", " ", n.lower().replace("’", "").replace("'", "")).strip()


_biisit = None


def biisit():
    """Kaikki pelin biisit: suosio on paras sijan mukainen suosio eri listoilla."""
    global _biisit
    if _biisit is None:
        m = {}
        for lid, kerroin in (("hitit-biisit", 1), ("nimet-biisit", 0.7), ("nimet2-biisit", 0.7),
                             ("perinne-biisit-fi", 0.8), ("perinne-biisit-ulk", 0.8),
                             ("uudet-kirjain-fi", 0.8), ("uudet-kirjain-ulk", 0.8)):
            for i, r in enumerate(lista(lid)):
                k = avain(r["n"])
                p = kerroin * 3000 / (i + 2)
                d = m.setdefault(k, {"n": r["n"], "s": 0, "k": 0, "a": set()})
                d["s"] += p
                d["a"] |= r["a"]
        _biisit = sorted(m.values(), key=lambda r: (-r["s"], r["n"]))
    return _biisit


def tulos(rivit, karki=(), pois=()):
    """Valmiit rivit: käsin annettu kärki ensin, sitten muut suosion mukaan."""
    pois = {avain(x) for x in pois}
    m = {avain(r["n"]): r for r in rivit if avain(r["n"]) not in pois}
    ylos, puuttuu = [], []
    for x in karki:
        k = avain(x)
        if k in m:
            ylos.append(m.pop(k))
        else:
            puuttuu.append(x)
            ylos.append({"n": x, "a": set()})
    ulos = []
    for i, r in enumerate(ylos + list(m.values())):
        o = {"n": r["n"], "s": round(3000 / (i + 2), 4), "t": []}
        a = sorted(x for x in r["a"] if x != avain(r["n"]))
        if a:
            o["a"] = a
        ulos.append(o)
    return ulos, puuttuu


def nimessa(malli, pois=None):
    m, p = re.compile(malli, re.I), re.compile(pois, re.I) if pois else None
    return [r for r in biisit() if m.search(r["n"].replace("’", "'")) and not (p and p.search(r["n"]))]


def sanat(n):
    n = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", n.lower().replace("’", "'"))
    return re.findall(r"[a-z0-9åäöéèáíóúñüç'&]+", n)


SANOJA = {   # tunnus: (kysymys, malli, ei-malli)
    "nainen-mies": ("Nimeä biisi, jonka nimessä on nainen, mies, woman tai man", r"\b(man|men|woman|women|womanizer|gentlem[ae]n|\w*mie(s|stä|sten|het|hen|hestä|helle|hiä)|(?!\w*punai|\w*muinai|\w*kokonai|\w*ainai)\w*nai(nen|se\w*|sia|sten|sta|sille)|(super|spider|iron|snow|post|hit|police|fire|sand|bogey|bat|cat|milk)man)\b", r"\b(kansainvälinen)\b"),
    "aamu-ilta": ("Nimeä biisi, jonka nimessä on aamu, ilta, morning tai evening", r"\b(\w*aamu\w*|ilta\w*|illa[nt]?|illalla|illassa|illasta|illoin|iltoja|iltoihin|(kesä|syys|talvi|kevät|joulu|aatto|lauantai|sunnuntai|perjantai|maanantai|keskiviikko|elokuun|elo|suvi|juhannus|koti|sauna|vapaa|kulkurin|syksy|tanssi|lava)-?(ilta|illan|illat|illalla|iltaisin|iltoja)|mornin\w*|evenings?)\b", None),
    "aina": ("Nimeä biisi, jonka nimessä on aina, ikuisesti, always tai forever", r"\b(aina|ainiaan|iku\w+|always|forever|4ever|eternal\w*|eternity)\b", None),
    "tanaan": ("Nimeä biisi, jonka nimessä on tänään, huomenna, eilen, tonight, today, tomorrow tai yesterday", r"\b(tänään|tänää|tän[äa] (yönä|iltana)|tänä (yönä|iltana)|huomen(na|nen|ta|ista|seen|sta|iseen)?|huomis\w*|eile[nt]\w*|eilinen|eilis\w*|tonight|tonite|today|tomorrow|yesterday\w*)\b", None),
    "kaunis": ("Nimeä biisi, jonka nimessä on kaunis tai beautiful", r"(\bkaunii|\bkaunis|\bkaunei|\bkauneu|\bkaunot|beautiful|\bbeauty)", None),
    "helvetti": ("Nimeä biisi, jonka nimessä on helvetti, piru, paholainen, hell tai devil", r"(helvet|helvat|\bpiru|\bpahola|perkel|\bsaatan|\bdevil|\bhell\b|\bhell'?s\b|\bsatan|\bhelluva)", r"\bpiruett"),
    "laulu-song": ("Nimeä biisi, jonka nimessä on laulu, musiikki, song tai music", r"(laulu\b|\blaulu|laulua\b|laulun\b|laulut\b|laulujen\b|musii?k|\bmusa\b|\bsongs?\b|\bmusic\b|\w+song\b|\bmusic)", r"laulu(koe|joutsen)| song\]$|\((?!the)[^()]* song\)$"),
    "ystava": ("Nimeä biisi, jonka nimessä on ystävä, kaveri tai friend", r"(ystäv|\bkaveri|\w*friend)", r"ystävällis"),
    "kulta": ("Nimeä biisi, jonka nimessä on kulta, hopea, timantti, gold, silver tai diamond", r"(\bkulta|\bkullan|\bkulla[st]|\bkultai|\bhope[ai]|\btimant|\bgold|\bsilver|\bdiamond)", r"kultt|\bgolds?chmi"),
    "rakennus": ("Nimeä biisi, jonka nimessä on rakennus tai huone (esim. hotelli)", r"\b((?!kohtalo)\w*talo(n|t|a|ssa|sta|on|lla|ja|jen)?|tuva(n|ssa|sta|lla)|tupa|\w*mök[ki]\w*|\w*sauna\w*|\w*huone\w*|\w*keitti\w*|\w*kirk(ko|on|osta|on|olle)|kirkos\w*|\w*hotel\w*|motel\w*|\w*house|houses|home sweet home|\w*room|rooms|kitchen|church|chapel|castle\w*|\w*linna(n|ssa|t|a|an|sta)?|palace|palatsi\w*|tower|torni\w*|prison|jail|jailhouse|\w*vankila\w*|\w*baari\w*|\bbar|club|klubi\w*|saluuna\w*|saloon|kapak\w*|\w*kellari\w*|basement|garage|autotalli\w*|\w*tehdas|\w*tehtaa\w*|factory|barn|cabin|cottage|mansion|\w*majakka\w*|\w*majakan|lighthouse|school|\w*koulu(n|ssa|sta|un|a|ja)?|kahvila\w*|\w*kauppa\w*|\w*kaupan|café|cafe|\w*teatteri\w*|theat(re|er)|disco|disko(ssa|on|sta|n)?|kioski\w*|\w*asema(lla|n|lle|sta|t)?|station|hospital|sairaala\w*|cathedral|temple|temppeli\w*|igloo|lato|ladossa|navetta|aitta\w*|satulinna|autiotalo|luostari\w*|villa|kartano\w*|chateau|studio\w*|museum|museo\w*|mosque|penthouse|bungalow|store|vintti\w*|vintillä|ullak\w*)\b", r"\b(balinna|talouden|disco inferno)\b"),
    "vesi": ("Nimeä biisi, jonka nimessä on joki, järvi, vesi, river, lake tai water", r"(\b\w*jo(ki|en|kea|ella|elle|essa|elta|kia|et)\b|\w*järv(i|en|ellä|elle|eltä|eä|et|ien)\b|\bjärv\w+|\bves(i|iä|ien|ille|illä|istä|issä|ipisara\w*|iputous\w*)\b|\bvede(n|ssä|stä|t|llä|lle)\b|\bvettä\b|\bvete(en|nä)\b|\briver|\blakes?\b|\bwater|\bwaterfall)", r"\b(jokin|joen|jokia)\b(?<!joen)|\b(hajoki|\w*ajoen)\b"),
    "koko": ("Nimeä biisi, jonka nimessä on pieni, iso, suuri, little tai big", r"\b(pien(i|en|tä|et|iä|ten|elle|ellä|een|essä|oinen|oista|ihän|empi|in)|pikku\w*|pikkui\w*|iso(n|t|a|ja|lla|lle|ssa|in|mpi|mman|sti|)?|suur(i|en|ta|et|ia|in|ten|empi|imman|imm\w+|essa|een)|little|lil'?|big|bigger|biggest)\b", None),
    "hyva-paha": ("Nimeä biisi, jonka nimessä on hyvä, paha, good tai bad", r"\b(hyvä(n|t|ä|ksi|ssä|stä|lle|llä|än|nä)?|hyvi(ä|en|n)|hyvää|parempi|paras|paremp\w*|paha(n|t|a|a|ksi|ssa|sta|lle|an|sti|na)?|pahoi\w*|pahaa|good|goodbye|baddest|bad)\b", r"\bgoodbye\b(?!.*\bgood\b(?! ?bye))"),
    "viimeinen": ("Nimeä biisi, jonka nimessä on ensimmäinen, viimeinen, first tai last", r"\b(ensimmäi\w*|ensi|eka\w*|viimei\w*|first|last)\b", None),
    "vapaa": ("Nimeä biisi, jonka nimessä on vapaa, vapaus, free tai freedom", r"(\bvapau|\bvapaa|\bvapai|\bfree\b|\bfreedom|\bfreed\b|\bfreebird|\bliberty|\bborn free)", r"vapaapäivä$^"),
    "katu-oh": ("Nimeä biisi, jonka nimessä on oh, yeah tai la la", r"\b(o+h+|o+oh+|uh|uuh|yeah|yeh|yea|jea|jee|la[ -]la|na[ -]na|whoa|woah|ah|aah|oo[ -]oo|dum[ -]dum|doo[ -]\w+|da[ -]da|du[ -]du|shalala|sha[ -]la\w*|lalala\w*|nanana\w*|ohoh\w*|ooo+h*)\b", r"\b(la la land)$^"),
}


def toisto():
    ulos = []
    for r in biisit():
        w = [x for x in sanat(r["n"])]
        if len(w) != len(set(w)):
            per = any(a == b for a, b in zip(w, w[1:])) or (len(w) >= 2 and len(set(w)) <= len(w) / 2)
            merk = {x for x in w if w.count(x) > 1} - {"the", "a", "i", "you", "of", "to", "in", "on", "me", "it", "my", "and", "ja", "is", "mä", "sä", "de", "la", "le", "ei", "se"}
            r = dict(r, s=r["s"] * (6 if per else 1 if merk else 0.15))
            ulos.append(r)
    return sorted(ulos, key=lambda r: -r["s"])


def pituus(f):
    return [r for r in biisit() if f(sanat(r["n"]), re.sub(r"[^0-9a-zåäöéü]", "", r["n"].lower()))]


if __name__ == "__main__":
    import sys
    for t, (k, malli, pois) in SANOJA.items():
        if len(sys.argv) > 1 and t not in sys.argv[1:]:
            continue
        v = nimessa(malli, pois)
        print(f"\n## {k} n={len(v)}\n" + "; ".join(r["n"] for r in v[:70]) + "\n ... " + "; ".join(r["n"] for r in v[70::max(1, len(v) // 40)]))
    if len(sys.argv) == 1:
        for nimi, v in (("toisto", toisto()), ("5+", pituus(lambda w, x: len(w) >= 5)), ("3", pituus(lambda w, x: len(w) == 3)), ("lyhyt", pituus(lambda w, x: 0 < len(x) <= 4 and len(w) == 1))):
            print(f"\n## {nimi} n={len(v)}\n" + "; ".join(r["n"] for r in v[:70]))
