import json
exec(open('kasin.py').read())
k=json.load(open('kasin.json'))
def L(l,xs):
    for n,p,*a in xs: k.setdefault(l,[]).append({"n":n,"sijalle":p,**({"a":a} if a else {})})
L("ulkom-tyttobandibiisi",[("Golden",10),("How It's Done",45),("Takedown",60),("Queencard",70)])
L("ulkom-poikabandibiisi",[("Soda Pop",35),("Your Idol",38),("XO (Only If You Say Yes)",150,"XO"),("Kick It",120),("Sticker",160)])
L("ulkom-tanssibiisi",[("Losing It",60),("Ferrari",90),("Pedro",60)])
L("ulkom-popbiisi",[])
k["alias"]["bm-taylor-swift"]={"Look What You Made Me Do":["LWYMMD"]}
json.dump(k,open("kasin.json","w"),ensure_ascii=False)
k["hitit-biisit"]=[{"n":"Nelisilmä","t":["suomi","suomi-2020","v-2020","duetto"]}]
L("biisit-jvg",[("Nelisilmä",14)])
json.dump(k,open("kasin.json","w"),ensure_ascii=False)
M={"mies":"Q34"}
for n,s,m,p in(("Ant Wan","mies","Q34",1500),("Z.E","mies","Q34",1700),("Jireel","mies","Q34",1700),("Ecco2k","mies","Q34",1700),("BabyTron","mies","Q30",1700),("BigXthaPlug","mies","Q30",1500),("BINI","yhtye","Q928",1700),("Shygirl","nainen","Q145",1700),("Soyeon","nainen","Q884",1700)):
    k["ulkomaiset"].append({"n":n,"sijalle":p,"t":[s]})
    k["maat-artistit"].append({"n":n,"sijalle":p,"t":[s,m,"ulk"]+(["pohjola"] if m=="Q34" else [])})
    k["artnimi-artistit"].append({"n":n,"sijalle":p*2,"t":[s]+(["n-yksinimi"] if s!="yhtye" and " " not in n else [])+(["n-lyhyt"] if len(n)<=4 else [])})
    if s!="yhtye": k["tyylit-artistit-hiphop"].append({"n":n,"sijalle":1200,"t":[m,"henkilo",s,"r-rappari"]})
k["tyylit-artistit-hiphop"]+=[{"n":"Vesta","t":["nainen"]},{"n":"Leikeli47","t":["nainen","r-rappari"]},{"n":"Ivorian Doll","t":["nainen","r-rappari"]}]
json.dump(k,open("kasin.json","w"),ensure_ascii=False)
