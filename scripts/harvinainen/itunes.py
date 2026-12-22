import json, re, time, urllib.parse, wd
def nrm_otsikko(t):
    t = re.sub(r"\s*[\(\[][^)\]]*(live|remaster|versio|version|edit|mix|demo|mono|stereo|feat|ft\.|instrumental|acoustic|akustinen|radio|single|bonus|kausi|from|taltioin|esittää)[^)\]]*[\)\]]", "", t, flags=re.I)
    t = re.sub(r"\s+-\s+.*(live|remaster|versio|version|edit|mix|single).*$", "", t, flags=re.I)
    return t.strip()
def biisit(artisti, maa="fi"):
    """Artistin omat biisit iTunesin järjestyksessä (suosituin ensin), toistot pois."""
    out, nahty = [], set()
    for termi in (artisti,):
        u = "https://itunes.apple.com/search?" + urllib.parse.urlencode({"term": termi, "entity": "song", "country": maa, "limit": 200, "attribute": "artistTerm"})
        d = wd.hae(u, odota=1.5)
        for r in d.get("results", []):
            if r.get("artistName", "").lower() != artisti.lower(): continue
            t = nrm_otsikko(r["trackName"]); k = t.lower()
            if k in nahty: continue
            nahty.add(k); out.append(t)
    return out
