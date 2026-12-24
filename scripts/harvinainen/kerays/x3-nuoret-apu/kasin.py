import json
A="""Djo;mies;Q30;700
Artemas;mies;Q145;900
Giveon;mies;Q30;1300
Mark Ambor;mies;Q30;1300
Stephen Sanchez;mies;Q30;1200
Imanbek;mies;Q232;1000;edm
Regard;mies;Q1246;1000;edm-on
Natalie Jane;nainen;Q30;1400
Freya Ridings;nainen;Q145;1000
Audrey Nuna;nainen;Q30;1100
Rei Ami;nainen;Q30;1100
John Summit;mies;Q30;1200;edm
Cheat Codes;yhtye;Q30;1300;edm
Mau P;mies;Q55;1500;edm
Loud Luxury;yhtye;Q16;1300;edm
Tungevaag;mies;Q20;1300;edm
Vize;yhtye;Q183;1500;edm
Gryffin;mies;Q30;1500;edm
Bassjackers;yhtye;Q55;1500;edm
Disco Lines;mies;Q30;1500;edm
Role Model;mies;Q30;1200
Tai Verdes;mies;Q30;1600
Surf Mesa;mies;Q30;1600;edm
SAINt JHN;mies;Q30;1300
Muni Long;nainen;Q30;1500"""
out={k:[] for k in("ulkomaiset","maat-artistit","artnimi-artistit","tyylit-artistit-elektroninen","tyylit-artistit-hiphop","suomart-2020","suomart-pop","uudet-lyhenne","nimet-biisit","nimet2-biisit","r8-biisi-lyhyt")}
for l in A.split("\n"):
    n,s,m,p,*e=l.split(";");p=int(p)
    out["ulkomaiset"].append({"n":n,"sijalle":p,"t":[s]})
    if n not in("Djo","Tungevaag"): out["maat-artistit"].append({"n":n,"sijalle":p,"t":[s,m,"ulk"]})
    t=[s]
    if " " not in n and s!="yhtye": t.append("n-yksinimi")
    if len(n)<=4: t.append("n-lyhyt")
    if n!="Djo": out["artnimi-artistit"].append({"n":n,"sijalle":p*2,"t":t})
    if e==["edm"]: out["tyylit-artistit-elektroninen"].append({"n":n,"sijalle":350,"t":["g-edm",m]+([s] if s=="yhtye" else ["henkilo",s,"r-dj"])})
for n in ("Steve Aoki","Clean Bandit","Dillon Francis","Zeds Dead","Slushii","DJ Orkidea","JS16"): out["tyylit-artistit-elektroninen"].append({"n":n,"t":["g-edm"]})
out["tyylit-artistit-hiphop"]+=[{"n":"Quavo","sijalle":330,"t":["Q30","henkilo","mies","r-rappari"]},{"n":"OsamaSon","t":["r-rappari"]}]
for n,p in(("Jesse Kaikuranta",70),("Saimaa",80),("Tiisu",110),("Luukas Oja",110),("Isaac Sene",140),("Danitello",80),("Hugo",75),("Kerza",120),("Pessa",150),("Victor Nordis",130),("Keko Salata",130),("Dog Hustlers",150)): out["suomart-2020"].append({"n":n,"sijalle":p})
for n,p,*a in(("Cristal Snow",110),("Tiisu",130),("F3M",70),("Iisa",150,"Iisa Pykäri")): out["suomart-pop"].append({"n":n,"sijalle":p,**({"a":a} if a else {})})
for n,p,a in(("1D",40,"One Direction"),("5SOS",70,"5 Seconds of Summer"),("SHM",70,"Swedish House Mafia"),("MCR",70,"My Chemical Romance"),("MGK",60,"Machine Gun Kelly"),("JID",120,"")): out["uudet-lyhenne"].append({"n":n,"sijalle":p,**({"a":[a]} if a else {})})
out["nimet-biisit"]+=[{"n":"Black Swan","sijalle":6000,"t":["elain"]},{"n":"Lavender Haze","sijalle":6000,"t":["vari"]}]
out["nimet2-biisit"]+=[{"n":"Lavender Haze","sijalle":6000,"t":["kasvi"]},{"n":"SugarCrash!","sijalle":4000,"t":["ruoka"]},{"n":"It's Raining Tacos","a":["Raining Tacos"],"sijalle":3000,"t":["ruoka"]}]
out["r8-biisi-lyhyt"]+=[{"n":"360","sijalle":90},{"n":"365","sijalle":110}]
al={"One Direction":["1D"],"Twenty One Pilots":["21 pilots"],"5 Seconds of Summer":["5SOS"],"My Chemical Romance":["MCR"],"Swedish House Mafia":["SHM"],"Rihanna":["RiRi"],"Post Malone":["Posty"],"Sabrina Carpenter":["Sabrina"]}
yht={k:al[k] for k in list(al)[:5]}
out["alias"]={"ulkomaiset":al,"maat-artistit":al,"artnimi-artistit":al,"uudet-art-2010":al,
 "tyylit-artistit-elektroninen":{"Swedish House Mafia":["SHM"]},
 "tyylit-artistit-hiphop":{"Kanye West":["Ye"],"XXXTentacion":["XXX"],"Playboi Carti":["Carti"],"Post Malone":["Posty"]}}
json.dump(out,open("kasin.json","w"),ensure_ascii=False)
