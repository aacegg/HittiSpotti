"""Wikidata- ja Wikipedia-haut välimuistilla ja uusintayrityksillä."""
import json, time, hashlib, os, urllib.request, urllib.parse
UA = "HittiSpotti/1.0 (https://hittispotti.fi; musiikkivisa)"
VM = os.path.join(os.path.dirname(__file__), "valimuisti")
os.makedirs(VM, exist_ok=True)

def hae(url, data=None, otsakkeet=None, odota=1.0):
    avain = hashlib.sha1((url + (data or "")).encode()).hexdigest()
    p = os.path.join(VM, avain + ".json")
    if os.path.exists(p):
        return json.load(open(p))
    h = {"User-Agent": UA, "Accept": "application/json"}
    h.update(otsakkeet or {})
    for yritys in range(6):
        try:
            req = urllib.request.Request(url, data=data.encode() if data else None, headers=h)
            with urllib.request.urlopen(req, timeout=60) as r:
                tulos = json.load(r)
            json.dump(tulos, open(p, "w"))
            time.sleep(odota)
            return tulos
        except Exception as e:
            time.sleep(3 * (yritys + 1))
    raise SystemExit(f"haku epäonnistui: {url[:120]}")

def sparql(kysely):
    d = hae("https://query.wikidata.org/sparql", data=urllib.parse.urlencode({"query": kysely, "format": "json"}),
            otsakkeet={"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/sparql-results+json"})
    return [{k: v["value"] for k, v in r.items()} for r in d["results"]["bindings"]]

def etsi(teksti, kieli="en"):
    u = "https://www.wikidata.org/w/api.php?" + urllib.parse.urlencode(
        {"action": "wbsearchentities", "search": teksti, "language": kieli, "format": "json", "limit": 5})
    return [(r["id"], r.get("label"), r.get("description", "")) for r in hae(u).get("search", [])]

def katselut(artikkeli, wiki="fi.wikipedia"):
    """Katselukerrat 12 kk (joulukuu 2025 - marraskuu 2026)."""
    a = urllib.parse.quote(artikkeli.replace(" ", "_"), safe="")
    u = f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/{wiki}/all-access/user/{a}/monthly/2025120100/2026113000"
    try:
        return sum(i["views"] for i in hae(u, odota=0.05).get("items", []))
    except SystemExit:
        return 0
