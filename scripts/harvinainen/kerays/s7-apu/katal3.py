import json,sys,re,glob,os
sys.path.insert(0,'.'); from raaka import kopio,nrm
kat=json.load(open("/home/user/SongSpot-Suomi/katalogi.json"))
P="/home/user/SongSpot-Suomi/scripts/harvinainen/valimuisti/peli/"
def al(l):
    fs=glob.glob(P+l+"/*.json") if os.path.isdir(P+l) else [P+l+".json"]
    d={}
    for f in fs:
        for r in json.load(open(f)): d.setdefault(r[0],[]).append(r)
    return d
c=lambda s:nrm(re.sub(r"\s*[\(\[].*?[\)\]]","",s)).removeprefix("the ")
H=al("hitit-biisit"); t=[]
for s in kat:
    r=[]
    for n in {c(s["title"]),nrm(s["title"]).removeprefix("the ")}: r+=H.get(n,[])
    d=s["year"]//10*10
    if d>=1960 and not any(f"v-{d}" in x[4].split() for x in r): t.append((s["artist"],s["title"],s["year"],[(x[2],x[4]) for x in r][:2]))
print("VUOSI",len(t)); 

# puuttuuko katalogin biisi tyylilistoilta: maa- ja sukupuolilistat, uudet-kirjain
kf=al("uudet-kirjain-fi"); ku=al("uudet-kirjain-ulk"); pf=al("perinne-biisit-fi"); pu=al("perinne-biisit-ulk")
print({k for s in kat for k in s})
o=[]
for s in kat:
    n=c(s["title"]);n2=nrm(s["title"]).removeprefix("the ")
    if not any(x in L for x in (n,n2) for L in (pf,pu)): o.append(s)
print(len(o));json.dump(o,open("kputtuu.json","w"));print("\n".join(f'{i} {s["artist"]} | {s["title"]} | {s["year"]} {s.get("g")} t{s["tier"]} h{s.get("h")}' for i,s in enumerate(o)))
