import json, os, time, urllib.request
TIED = "koonti-valimuisti.json"
def hae(idt):
    v = json.load(open(TIED)) if os.path.exists(TIED) else {}
    puuttuu = [i for i in idt if str(i) not in v]
    for k in range(0, len(puuttuu), 10):
        pala = puuttuu[k:k+10]
        req = urllib.request.Request("https://hittispotti-tilastot.hittispotti.workers.dev/koonti?id=" + ",".join(map(str, pala)),
                                     headers={"User-Agent": "Mozilla/5.0 (tilastoraportti)", "Origin": "https://hittispotti.fi"})
        with urllib.request.urlopen(req, timeout=20) as r:
            for rivi in json.load(r): v[str(rivi["id"])] = rivi
        for i in pala: v.setdefault(str(i), None)
        time.sleep(0.3)
    json.dump(v, open(TIED, "w"))
    return {int(k): x for k, x in v.items()}
def tunnettuus(r, tier, k=20):
    """Osumaosuus 0..1, kutistettu vaikeustason ennakkoon (k näennäistä kierrosta)."""
    ennakko = {1: .85, 2: .65, 3: .45, 4: .3, 5: .2}.get(tier, .4)
    if not r:
        return ennakko
    return (r["o"] + k * ennakko) / (r["n"] + k)
