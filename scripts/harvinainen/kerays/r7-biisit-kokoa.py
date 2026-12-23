"""Kokoaa r7-biisit.json:n. Käyttää väliaikaista lib.py:tä (pelin kopion luku) ja puut.pkl:ää."""
import re,collections
exec(open("tark1.py").read().split('print("== fi puuttuu')[0])
mbp=H/"kerays/r7-biisit-mb.json"; mb=json.loads(mbp.read_text()) if mbp.exists() else {}
kat=json.load(open("/home/user/SongSpot-Suomi/katalogi.json"))
siivo=lambda s:re.sub(r"\s*[\(\[].*?[\)\]]","",s).strip()
kv={(nrm(s["artist"]),nrm(siivo(s["title"]))):s["year"] for s in kat}
L=collections.defaultdict(dict); suosio=collections.defaultdict(dict); pois=collections.defaultdict(dict)
def lisaa(l,m,n,t,sija):
    k=the(nrm(n)); r=m.get(k); nimi=r["n"] if r else n
    if r and set(t)<=r["t"]: return
    x=L[l].setdefault(nrm(nimi),{"n":nimi}); 
    if not r: x["sijalle"]=min(sija,x.get("sijalle",10**9))
    if t: x["t"]=sorted({*x.get("t",[]),*t})
for x in U:
    d=x["vuosi"]//10*10
    lisaa("hitit-biisit",hit,x["n"],["ulko"]+([f"ulko-{d}"] if d>=1970 else [])+([f"v-{d}"] if d>=1960 else []),{1:150,2:500}[x["taso"]])
vahv=0
for x in F:
    m=mb.get(f"{x['artisti']}|{x['n']}"); ky=kv.get((nrm(x["artisti"]),nrm(siivo(x["n"])))); d=x["vuosi"]//10*10
    ok=(m and m[1] and m[1]//10*10==d) or (ky and ky//10*10==d)
    if not (ok or (m and m[0])): continue
    vahv+=1; s={1:400,2:1200,3:4000}[x["taso"]]
    if ok: lisaa("hitit-biisit",hit,x["n"],["suomi"]+([f"suomi-{d}"] if d>=1970 else [])+([f"v-{d}"] if d>=1960 else []),s)
    if the(nrm(x["n"])) not in pf:
        lisaa("perinne-biisit-fi",pf,x["n"],["suomalainen",{"m":"mies","n":"nainen","y":"yhtye","d":"duo"}[x["tyyppi"]],"englanniksi" if x["eng"] else "suomeksi"],s)
print("suomalaisia vahvistettu",vahv)
if Path("puut.pkl").exists():
    pool,puut=pickle.load(open("puut.pkl","rb")); NL={l:al(l) for l in("nimet-biisit","nimet2-biisit")}
    # muistinvaraiset, joita peli tai MusicBrainz ei vahvista, sekä versionimet pois
    epav={the(nrm(x['n'])) for x in F if the(nrm(x['n'])) not in pf and the(nrm(x['n'])) not in hit and not (mb.get(f"{x['artisti']}|{x['n']}") or [0])[0]}
    versio=re.compile(r'[\[/]|MTV|RMX|\(EP|\bEP\d|Mashup|Theme from|Re-Rec|\(Piano|\(Strings|Revisited|Writing Session|Alternate|feat',re.I)
    for (l,t),v in puut.items():
        for s,n,_ in v:
            if s>=.4 and the(nrm(n)) not in epav and not versio.search(n): lisaa(l,NL[l],n,[t],200 if s>=.85 else 1500 if s>=.6 else 6000)
else: print("EI puut.pkl")
print('mb',len(mb),sum(1 for v in mb.values() if v[0]))
# numero-tagi tuli Beatles-otosten aliaksista ("hey jude 1")
num=re.compile(r"\d"); import biisinimet as b1
for r in lista("nimet-biisit"):
    if "numero" in r["t"] and not num.search(r["n"]) and not b1.SANAT["numero"].search(r["n"].lower()): pois["nimet-biisit"][r["n"]]=["numero"]
# Tasaisen kärjen listat: kärki 400 uuteen järjestykseen, tutut ulkomaiset ylös
mu={the(nrm(x["n"])):x["taso"] for x in U}; mf={the(nrm(x["n"])) for x in F}
ls={"hitit-biisit","nimet-biisit","nimet2-biisit","perinne-ulk-mies","perinne-ulk-nainen","perinne-ulk-yhtye","uudet-kaksisanaa-ulk","uudet-kirjain-ulk"}|{k["l"] for k in K.values() if k["l"].startswith("ulkom-") and k["l"].endswith("biisi")}
for l in ls:
    if not flat(l): continue
    a=[]
    for i,r in enumerate(lista(l)[:3000]):
        k=the(nrm(r["n"])); t=mu.get(k)
        if t: a.append(((.5*min(i,150) if t==1 else .7*min(i,300)),i,r["n"]))
        elif i<400: a.append((i if k in mf else i*1.3+10,i,r["n"]))
    a.sort()
    for j,(_,_,n) in enumerate(a): suosio[l][n]=1000000-j*100
ulos={"lisaa":{l:list(d.values()) for l,d in L.items() if d},"suosio":suosio,"tagi_pois":pois}
p=H/"data/korjaukset/r7-biisit.json"; p.write_text(json.dumps(ulos,ensure_ascii=False,indent=0)+"\n")
z=json.loads(p.read_text())
print({l:(len(v),sum("sijalle" in x for x in v)) for l,v in z["lisaa"].items()},{l:len(v) for l,v in z["suosio"].items()},{l:len(v) for l,v in z["tagi_pois"].items()})
for lid in z["suosio"]:
    s={nrm(r["n"]) for r in lista(lid)}; assert all(nrm(n) in s for n in z["suosio"][lid])
print([x for x in z["lisaa"].get("nimet-biisit",[])][:12]); print([x for x in z["lisaa"].get("nimet2-biisit",[])][:12])
for l in("hitit-biisit","ulkom-rockbiisi","nimet-biisit"): print(l,[n for n in z["suosio"].get(l,{})][:15])
