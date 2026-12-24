import json,sys,urllib.request,urllib.parse,time,re
from concurrent.futures import ThreadPoolExecutor
def g(u):
    for i in range(3):
        try:
            d=json.load(urllib.request.urlopen(urllib.request.Request("https://api.deezer.com/"+u,headers={"User-Agent":"music-quiz-data/1.0"}),timeout=15))
            if d.get("error",{}).get("code")==4: time.sleep(3);continue
            return d
        except Exception as e: time.sleep(1)
    return {}
def h(l):
    t,_,a=l.partition("/"); t=t.strip();a=a.strip()
    r=g("search?limit=4&q="+urllib.parse.quote(f"{t} {a}")).get("data",[])
    o=[]
    for x in r[:2]:
        d=g("track/%d"%x["id"]); o.append(f'{x["title"]} / {",".join(c["name"] for c in d.get("contributors",[]))} / {d.get("release_date")} / {x["rank"]//1000}')
    return l+"  =>  "+"  ||  ".join(o)
with ThreadPoolExecutor(4) as p:
    for r in p.map(h,[l.strip() for l in open(sys.argv[1]) if l.strip()]): print(r)
