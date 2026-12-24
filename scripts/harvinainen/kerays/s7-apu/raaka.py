# raakasuosiot: kerays + korjaukset (ne jotka olivat mukana kopiossa) ilman pelin rakentamista
import json,glob,os,sys
sys.path.insert(0,"/home/user/SongSpot-Suomi/scripts/harvinainen")
from nimet import nrm
B="/home/user/SongSpot-Suomi/scripts/harvinainen/"
P=os.environ.get("PELIKOPIO",B+"valimuisti/peli/")
def kopio(l):
    v={}
    fs=glob.glob(P+l+"/*.json") if os.path.isdir(P+l) else [P+l+".json"]
    for f in fs:
        for r in json.load(open(f)): v[r[1]]=r
    return sorted(v.values(),key=lambda r:-r[3])
def raaka(listat):
    out={l:{} for l in listat}
    for f in sorted(glob.glob(B+"data/kerays/*.json")):
        d=json.load(open(f))
        for l,rv in (d.get("listat") or {}).items():
            if l in out:
                for r in rv: out[l].setdefault(nrm(r["n"]),r.get("s"))
    for f in sorted(glob.glob(B+"data/korjaukset/*.json")):
        if os.path.basename(f).startswith("s"): continue
        d=json.load(open(f))
        for l in out:
            for x in d.get("lisaa",{}).get(l,[]):
                if nrm(x["n"]) not in out[l]: out[l][nrm(x["n"])]=x.get("s")
            for n,s in d.get("suosio",{}).get(l,{}).items(): out[l][nrm(n)]=s
    return out
if __name__=="__main__":
    ls=sys.argv[1:]
    R=raaka(ls)
    for l in ls:
        k=kopio(l); 
        print(l,len(k),len(R[l]),"tunnettu",sum(1 for r in k if R[l].get(nrm(r[2])) is not None))
        for i in [0,1,5,10,20,50,100,200,300,500,1000,2000,5000,10000,20000,30000]:
            if i<len(k): print("  ",i+1,k[i][2][:30],k[i][3],R[l].get(nrm(k[i][2])))
