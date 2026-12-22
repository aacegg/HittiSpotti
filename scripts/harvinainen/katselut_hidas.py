import json, sys, time, urllib.parse, urllib.request, os, hashlib, wd
H = json.load(open("henkilot.json"))
kasin = {"Sanni":"Sanni","Virve Rosti":"Virve Rosti","Beat":"Beat (yhtye)","Pete Parkkonen":"Pete Parkkonen","Waldo's People":"Waldo’s People","Edea":"Edea","A.W. Yrjänä":"A. W. Yrjänä","VilleGalle":"VilleGalle","Ressu Redford":"Ressu Redford","Herra Ylppö":"Herra Ylppö","Windows95man":"Windows95man"}
t = {}
for k,v in H["ve"].items(): t["ve|"+k] = v or kasin.get(k, k)
for k,v in H["ev"].items(): t["ev|"+k] = v["fi"] or kasin.get(k, k)
out = json.load(open("katselut-h.json")) if os.path.exists("katselut-h.json") else {}
for k, a in t.items():
    if k in out: continue
    u = "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/fi.wikipedia/all-access/user/%s/monthly/2025120100/2026113000" % urllib.parse.quote(a.replace(" ","_"), safe="")
    for y in range(8):
        try:
            req = urllib.request.Request(u, headers={"User-Agent": wd.UA})
            with urllib.request.urlopen(req, timeout=30) as r: d = json.load(r)
            out[k] = {"art": a, "n": sum(i["views"] for i in d["items"])}; break
        except urllib.error.HTTPError as e:
            if e.code == 404: out[k] = {"art": a, "n": 0}; break
            time.sleep(10 * (y + 1))
        except Exception: time.sleep(10)
    json.dump(out, open("katselut-h.json","w"), ensure_ascii=False, indent=0)
    print(k, out.get(k), flush=True); time.sleep(1.5)
