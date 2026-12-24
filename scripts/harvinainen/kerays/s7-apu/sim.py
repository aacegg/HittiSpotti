# python3 sim.py ulos/ tiedosto1 tiedosto2 ... : kopio + korjaukset järjestyksessä -> ulos/ ja ulos/raw.json
import json,sys,os,shutil,bisect,re
sys.path.insert(0,'.'); from raaka import *
from nimet import pala
P2=sys.argv[1]; D=[json.load(open(B+"data/korjaukset/"+f+".json")) for f in sys.argv[2:]]
shutil.rmtree(P2,ignore_errors=True); shutil.copytree(P,P2)
kq=json.load(open(P+"kysymykset.json")); J=kq["jaetut"]
kq["kysymykset"]=[q for q in kq["kysymykset"] if not any(q["id"] in d.get("kysymys_pois",[]) for d in D)]
def hs(s):
    h=2166136261
    for c in s: h=((h^ord(c))*16777619)&0xffffffff
    return h
the=lambda s:s[4:] if s.startswith("the ") else s
ls={l for d in D for k in ("lisaa","alias","suosio","pois","tagi_pois") for l in d.get(k,{})}&{q["l"] for q in kq["kysymykset"]}
R=raaka({q["l"] for q in kq["kysymykset"]}); raws={}; uusi={}
for l in {q["l"] for q in kq["kysymykset"]}:
    k=kopio(l); fs=glob.glob(P+l+"/*.json") if l in J else [P+l+".json"]
    v=[(r[3],float(R[l][nrm(r[2])])) for r in k[:1500] if R[l].get(nrm(r[2])) is not None]
    same=(not v) or sum(abs(a-b)<=0.01*max(a,b) for a,b in v)>0.9*len(v)
    rw={}
    if same:
        for r in reversed(k): rw[nrm(r[2])]=r[3]
    else:
        last=None
        for r in k:
            x=R[l].get(nrm(r[2])); x=float(x) if x is not None else None
            if x is None or (last is not None and x>last): x=last if last is not None else 1e6
            last=x; rw.setdefault(nrm(r[2]),x)
    if l not in ls: raws[l]=rw; continue
    al={}
    for f in fs:
        for r in json.load(open(f)): al.setdefault(r[1],set()).add(r[0])
    rows={}
    for r in k: rows.setdefault(nrm(r[2]),[r[1],r[2],rw[nrm(r[2])],set(r[4].split()),al[r[1]]])
    muut=[[r[1],r[2],rw[nrm(r[2])],set(r[4].split()),al[r[1]]] for r in k if rows[nrm(r[2])][0]!=r[1]]
    for d in D:
        jar=sorted((r[2] for r in rows.values()),reverse=True)
        for x in d.get("lisaa",{}).get(l,[]):
            n=nrm(x["n"])
            if not n: continue
            if n in rows: rows[n][3]|=set(x.get("t",[])); rows[n][4]|={nrm(a) for a in x.get("a",[])}
            else: rows[n]=["u"+n,x["n"],float(x.get("s") or jar[min(x.get("sijalle",len(jar)//2),len(jar)-1)]),set(x.get("t",[])),{the(n)}|{the(nrm(a)) for a in x.get("a",[])}]
        for n,a in d.get("alias",{}).get(l,{}).items():
            if nrm(n) in rows: rows[nrm(n)][4]|={the(nrm(z)) for z in a}
        for n,s in d.get("suosio",{}).get(l,{}).items():
            if nrm(n) in rows: rows[nrm(n)][2]=float(s)
        for n,t in d.get("tagi_pois",{}).get(l,{}).items():
            if nrm(n) in rows: rows[nrm(n)][3]-=set(t)
        for n in d.get("pois",{}).get(l,[]): rows.pop(nrm(n),None)
    a=sorted([*rows.values(),*muut],key=lambda r:-r[2]); raws[l]={nrm(r[1]):r[2] for r in reversed(a)}
    if not same:
        for i,r in enumerate(a): r[2]=round(3000/(i+2),4)
    uusi[l]=a; out=[[z,r[0],r[1],r[2],' '.join(sorted(r[3]))] for r in a for z in r[4] if z]
    if l in J:
        b=[[] for _ in range(J[l])]
        for r in out: b[hs(pala(r[0]))%J[l]].append(r)
        for i,x in enumerate(b): json.dump(x,open(f"{P2}{l}/{i}.json","w"))
    else: json.dump(out,open(f"{P2}{l}.json","w"))
json.dump(raws,open(P2+"raw.json","w"))
SI=[1,2,3,4,5,7,10,15,20,30,40,50,70,100,140,200,300,400,500,700,1000,1500,2000,3000,5000,8000,12000,20000,30000,50000,80000]
for q in kq["kysymykset"]:
    if q["l"] in uusi:
        e=q["e"]; pop=[]
        for r in uusi[q["l"]]:
            if any(not any(t in r[3] for t in g) for g in e.get("t",[])): continue
            if e.get("a") or e.get("s"):
                n=nrm(r[1])
                if e.get("a") and not the(n).startswith(e["a"]): continue
                if e.get("s") and e["s"] not in n: continue
            pop.append(max(r[2],1e-6))
        q["n"]=len(pop); si=sorted({i for i in [*SI,len(pop)] if i<=len(pop)}); q["s"]=[si,[pop[i-1] for i in si]]
json.dump(kq,open(P2+"kysymykset.json","w"))
