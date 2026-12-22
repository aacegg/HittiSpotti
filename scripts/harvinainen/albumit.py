"""Täydentää artistin biisilistan albumeittain (iTunes lookup)."""
import json, urllib.parse, wd, itunes, sys
A = json.load(open("itunes-biisit.json"))
out = {}
for a in A:
    u = "https://itunes.apple.com/search?" + urllib.parse.urlencode({"term": a, "entity": "musicArtist", "country": "fi", "limit": 5})
    ids = [r["artistId"] for r in wd.hae(u, odota=3).get("results", []) if r["artistName"].lower() == a.lower()]
    if not ids: print("ei artistia", a); continue
    al = wd.hae(f"https://itunes.apple.com/lookup?id={ids[0]}&entity=album&country=fi&limit=200", odota=3)
    kok = [r["collectionId"] for r in al["results"] if r.get("wrapperType") == "collection"]
    biisit = []
    for c in kok:
        d = wd.hae(f"https://itunes.apple.com/lookup?id={c}&entity=song&country=fi", odota=3)
        for r in d["results"]:
            if r.get("wrapperType") == "track" and r.get("artistName","").lower().startswith(a.lower()):
                biisit.append(itunes.nrm_otsikko(r["trackName"]))
    out[a] = sorted(set(biisit), key=str.lower)
    print(a, len(kok), "albumia", len(out[a]), "biisiä", flush=True)
    json.dump(out, open("albumibiisit.json", "w"), ensure_ascii=False, indent=0)
