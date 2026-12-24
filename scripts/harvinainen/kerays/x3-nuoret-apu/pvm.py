import json
exec(open('dz.py').read().split("def h(l)")[0])
P=json.load(open('puu.json'))
def f(x):
    d=g("track/%d"%x["id"]); al=d.get("album",{}); x["pvm"]=min([y for y in (d.get("release_date"),al.get("release_date")) if y and y>"1950"] or ["?"]); x["isrc"]=(d.get("isrc") or "")
    return x
with ThreadPoolExecutor(6) as p: P=list(p.map(f,P))
json.dump(P,open('puu2.json','w'),ensure_ascii=False)
for s in("fi","ulk"): print(s,"; ".join(f'{x["t"]}/{x["main"]} {x["pvm"][:4]} {x["isrc"][5:7]} {x["rank"]//1000}{"*" if x["on"] else ""}' for x in P if x["s"]==s))
