# YH2: koepelin (582 kysymystä) korjaukset -> data/korjaukset/yh2-kierrokset.json
import json,os
R='/home/user/SongSpot-Suomi/scripts/harvinainen/'
D={"lisaa":{},"alias":{},"suosio":{},"pois":{},"tagi_pois":{}}
def L(l,n,s=None,a=None,t=None):
    r={"n":n}
    if s: r["sijalle"]=s
    if a: r["a"]=a.split(";")
    if t: r["t"]=t.split()
    D["lisaa"].setdefault(l,[]).append(r)
def A(l,n,a): D["alias"].setdefault(l,{}).setdefault(n,[]).extend(a.split(";"))
def S(l,n,x): D["suosio"].setdefault(l,{})[n]=x
J={}   # kysymys-id -> {nimi: sija}, yh2-jarjestys.mjs tekee rivit
def X(l,*n): D["pois"].setdefault(l,[]).extend(n)
# erä 1
A("sanat-luontoaani","kuikan huuto","kaakkuri")
for n,s in (("Kari Tapio",12),("Matti Esko",25),("Mikko Alatalo",30)): L("tyylit-artistit-country",n,s,t="Q33 henkilo mies r-laulaja")
A("tapahtumat-musikaalit","Så som i himmelen (musical)","niin kuin taivaassa;kuin taivaassa;så som i himmelen"); A("tapahtumat-musikaalit","Doctor Zhivago","tohtori zivago;tohtori živago")
A("kisat-festarit-asia","sade","huono sää;sadesää"); A("kisat-festarit-asia","kaverit","kamut;kaveriporukka;frendit"); A("kisat-festarit-asia","pullojen kerääjä","panttipullot;pullonkerääjät"); A("kisat-festarit-asia","festariromanssi","festariheila;festarirakkaus;ihastus")
J["kisat-festarit-asia"]={"moshpit":34,"crowdsurffaus":40}
# erä 2
X("nimet2-biisit","Abbey Road (Documentary)"); L("nimet2-biisit","Hämeentie",t="tie"); J["nimet-me"]={"Hit Me Baby One More Time":12}
L("laulut-joulu","Oh Holy Night",a="oi jouluyö",t="suom"); L("laulut-joulu","Nisse-polkka",a="nissepolkka",t="suom")
A("s8-sana-kaiutin","soiva kortti","musiikkikortti;soiva postikortti"); L("s8-sana-kaiutin","kaiutinpylväs",60,"kaiutinpylväät;kaiutintorni")
A("s8-sana-keikkajuliste","bändin nimi","esittäjä;esittäjät"); A("s8-sana-keikkajuliste","some","somekanavat;some-tilit")
A("nimet-biisit","Moonlight Sonata","kuutamosonaatti")
L("yhtye-jasenet","Netta Laurenne",t="hevi"); L("yhtye-jasenet","Rob Zombie",t="hevi")
A("lajit-tanssit","Ripaska","kasatsu;kasatsok")
# erä 3
A("yhtye-jasenet","Lzzy Hale","lizzy hale;lizzie hale")
A("kisat-musiikkilaite","kaiutin","ämyri;ämyrit"); L("maat-artistit","Anders Glenmark",300,t="Q34 mies pohjola ulk v-1970")
for n,s,a in (("pehmeä ääni",30,"pehmeä;pehmeä lauluääni"),("kirkas ääni",30,"kirkas;kirkas lauluääni;puhdas ääni"),("tumma ääni",35,"tumma;tumma lauluääni"),("raaka ääni",45,"raaka;raakalaulu;rouhea;rosoinen;rosoinen ääni"),("voimakas ääni",45,"vahva;vahva ääni;voimakas;iso ääni"),("kuiskaava ääni",50,"kuiskaus;kuiskaava;hengittävä ääni")): L("lajit-aanityypit",n,s,a)
A("lajit-aanityypit","basso profondo","syvä;syvä ääni;syvä basso"); A("lajit-aanityypit","vihellysrekisteri","pilliääni;vihellysääni"); A("lajit-aanityypit","murina","huuto;huutolaulu;karjunta")
A("r8-sana-hiustyyli","kiharat","kiharainen;kihara"); A("r8-sana-hiustyyli","siili","pilotti;pilottitukka"); A("r8-sana-hiustyyli","letit","lettipää")
A("r8-biisi-nainen-mies","Oh, Pretty Woman","pretty woman"); X("r8-biisi-nainen-mies","Pretty Woman")
L("suomi-artistit","Perunateatteri",3000,t="yhtye per-1980")
L("laulut-kansan","Hepokatti maantiellä poikittain",40,"hepokatti"); L("laulut-kansan","Piiri pieni pyörii",25); L("laulut-kansan","Jänis istui maassa",25)
A("s8-sana-kouluaani","oven paiskaus","oven paukahdus;ovi paukahtaa;ovien paukkuminen;ovi"); A("s8-sana-kouluaani","puhe","pulina;papatus;puheensorina"); A("s8-sana-kouluaani","hyss","hyshys;hyssytys"); A("s8-sana-kouluaani","pallon pomputus","pallon pomppiminen;pallon pomppu"); A("s8-sana-kouluaani","koulun kello","soittokello"); A("s8-sana-kouluaani","urkuharmoni","urku;urut")
# erä 4
A("arki-soitinmerkit","Yamaha","yahama;jamaha"); A("arki-soitinmerkit","Fender","stratocaster;telecaster;fender stratocaster"); A("arki-soitinmerkit","Gibson","les paul;flying v;gibson les paul")
A("euroviisut-esittajat","One More Time","nanne grönvall")
L("artnimi-artistit","Johnny Rotten",t="n-etu-john"); L("tapahtumat-festarit-ulko","Big Slap",400,t="Q34 x"); A("tapahtumat-festarit-ulko","Sensation","sensation white")
J["s8-biisi-rikki"]={"Särkynyt sydän":17,"Break Stuff":25}; J["nimet-sydan"]={"Särkynyt sydän":12}; J["perinne-suomenkielinen"]={"Sata salamaa":40}
# erä 5
L("suomart-1980","Gösta Sundqvist",20,"gösta",t="mies"); A("suomart-1980","Leevi and the Leavings","leevi & leavings")
A("r8-sana-tanssitunti","lämmittelyvaatteet","verryttelyvaatteet;verkkarit;verryttelypuku"); A("r8-sana-tanssitunti","tanko","tukitanko"); L("r8-sana-tanssitunti","huono rytmitaju",150,"rytmitajuton;kaksi vasenta jalkaa"); L("r8-sana-tanssitunti","kipu",130,"kipeät lihakset;venähdys")
A("sanat2-treenikamppa","bändikaverit","ystävät;kaverit"); A("sanat2-treenikamppa","tyttöystävä","groupiet;groupie;bändärit;bändäri"); A("sanat2-treenikamppa","nuotit","stemmalaput")
J["sanat2-treenikamppa"]={"melu":35}
A("r8-sana-kaupunkiaani","auto","liikennemelu;liikenteen melu;liikenteen humina"); A("r8-sana-kaupunkiaani","polkupyörän kello","pyörän soittokello;soittokello"); A("r8-sana-kaupunkiaani","humalaisen örinä","kännikalat;kännikala;känniläiset"); A("r8-sana-kaupunkiaani","askeleet","jalankulkija;jalankulkijat;kävely")
A("euroviisut-kappaleet","Poupée de cire, poupée de son","poupée de cire")
L("artnimi-artistit","The Housemartins",3500,t="yhtye"); L("artnimi-artistit","Heather Small",6000,t="nainen"); A("artnimi-artistit","HUNTR/X","huntrix;huntrx"); L("artnimi-artistit","Händel",1500,"handel;haendel",t="mies"); L("artnimi-artistit","Hall & Oates",900,"hall and oates;hall & oates",t="yhtye")
A("kisat-musiikkilehti","Billboard","billboard magazine"); A("kisat-musiikkilehti","Modern Drummer","drum;drummer"); L("kisat-musiikkilehti","Blender",120)
A("s8-sana-mikrofoni","hiusharja","pesuharja"); A("s8-sana-mikrofoni","kaulin","leivinkaulin;pulla kaulin"); A("s8-sana-mikrofoni","keppi","salibandymaila;pulikka;sähly maila")
A("s8-sana-tanssivaline","höyhenet","sulka;sulat"); A("s8-sana-tanssivaline","saappaat","kumisaappaat"); L("s8-sana-tanssivaline","käärme",120); L("s8-sana-tanssivaline","hapsut",110,"hapsupuku;hapsumekko")
# erä 6: paikkakunnat, joista on biisi pelin omilla listoilla (Suomussalmi, Kauhavan polkka, Leville lennä ...)
for n in "Suomussalmi Kauhava Kittilä Levi Koskenkorva Toijala Peräseinäjoki Tikkurila Asikkala Rööperi Suonenjoki Hollola Ikaalinen Parkano Jalasjärvi Loviisa Kilpisjärvi Saariselkä Tuusula Pietarsaari Ahvenanmaa Parainen Punavuori Vallila Kruununhaka Jakomäki Mellunmäki Matinkylä Punkaharju Kuortane Lappajärvi Evijärvi Vaala Pyhäjärvi Leppävirta Kuusankoski Maaninka".split():
    if n=="Maaninka": continue
    L("paikat-biisi-suomipaikka",n,{"Koskenkorva":45,"Levi":50,"Suomussalmi":60,"Rööperi":48,"Tikkurila":55,"Kauhava":60,"Ahvenanmaa":60}.get(n,120))
A("paikat-biisi-suomipaikka","Rööperi","röba"); A("paikat-biisi-suomipaikka","Kruununhaka","krunikka;krunika")
J["paikat-biisi-suomipaikka"]={"Säkkijärvi":3,"Kotka":7,"Kangasala":10,"Hanko":17,"Härmä":19,"Jyväskylä":24,"Savonlinna":30,"Lappeenranta":32}
A("paikat-ruoka","Viini","kotiviini"); A("paikat-ruoka","Keitto","hernekeitto;hernesoppa;soppa"); A("paikat-ruoka","Puuro","kaurapuuro"); A("paikat-ruoka","Piirakka","mustikkapiirakka;omenapiirakka"); L("paikat-ruoka","Kiisseli",130); L("paikat-ruoka","Hillo",130,"hillopulla;hillomunkki")
L("nimet2-biisit","Dollarihymy",t="raha"); L("nimet2-biisit","Pikavippi",t="raha")
L("tyylit-artistit-lauluntekija","Lasse Mårtenson",30,t="Q33 henkilo"); L("tyylit-artistit-lauluntekija","Herra Ylppö",45,t="Q33 henkilo")
# erä 7
A("tilanne-marssi","Imperial March","imperiumin marssi"); L("tilanne-marssi","Silmien välliin",45,"silmien väliin"); L("tilanne-marssi","Oolannin sota",40); A("tilanne-marssi","Varsovan laulu","varsovalaisten marssi;varsovalainen")
A("maat-artistit","Peg Parnevik","peg parnevik"); L("maat-artistit","Peg Parnevik",t="pohjola"); L("maat-artistit","Snoh Aalegra",t="pohjola"); L("maat-artistit","Elliphant",330,t="Q34 nainen pohjola ulk v-2010")
L("ihmiset-nayttelijat","Arja Koriseva",35,t="laulaja nainen nayttelija suomi")
L("nimet-biisit","Puerto Rico",t="maa"); L("nimet2-biisit","See You Again",t="hyvasti"); L("nimet2-biisit","See You Later, Alligator",t="hyvasti"); L("nimet2-biisit","Moido",t="hyvasti tervehdys"); L("nimet2-biisit","Soromnoo",t="hyvasti"); L("nimet2-biisit","Moi",t="hyvasti")
J["s8-biisi-auto"]={"Mercedes Benz":12}
for n,a in (("raakkua",None),("röhistä",None),("kihertää","kihistä"),("growlata","growlaus;möristä"),("määkiä","mäkättää"),("kähistä",None)):
    if n!="kähistä": L("s8-sana-puhetapa",n,70,a)
# erä 8
A("paikat-keho","Peppu","pakarat;pakara"); A("paikat-keho","Poski","poskipäät;poskipää"); A("paikat-keho","Sormi","pikkurilli;etusormi;keskisormi;nimetön")
for n,x in (("Jukka Pelkonen",45),("Asim Searah",70),("A.W. Yrjänä",12)): L("suomart-metallilaulaja",n,x,"yrjänä;aw yrjänä" if x==12 else None)
L("artnimi-artistit","Faija",t="n-suku"); A("s8-sana-puusoitin","kantele","virsikannel")
for n in ("konserttimusiikki","musiikkiteknologia","autotallimusiikki","musiikkiruutu"): L("s8-sana-yhd-musiikki",n,120)
# UUDET TÄHÄN

# sama biisi kahdella rivillä (dup2.mjs): tuntemattomampi rivi pois, asu aliakseksi
PARIT=json.load(open(R+"kerays/yh2-kierrokset-parit.json"))
poistuu={(l,b) for l,a,b,t in PARIT}
for l,a,b,t in PARIT:
    if (l,a) in poistuu: continue
    t=[x for x in t if not x.startswith("v-") and x not in("mies","yhtye")]
    if t: L(l,a,a=b,t=" ".join(t))
    else: A(l,a,b)
    X(l,b)

P=R+'data/korjaukset/yh2-kierrokset.json'
# sama nimi kahdesti -> yhteen
for l,rs in D["lisaa"].items():
    m={}
    for r in rs:
        if r["n"] in m:
            for k in("a","t"):
                if r.get(k): m[r["n"]][k]=list(dict.fromkeys(m[r["n"]].get(k,[])+r[k]))
        else: m[r["n"]]=r
    D["lisaa"][l]=list(m.values())
for l in D["pois"]: D["pois"][l]=list(dict.fromkeys(D["pois"][l]))
json.dump(J,open(R+"valimuisti/yh2/jarj.json","w"),ensure_ascii=False)
D={k:v for k,v in D.items() if v}
json.dump(D,open(P+'.uusi','w'),ensure_ascii=False,indent=1); json.load(open(P+'.uusi')); os.replace(P+'.uusi',P)
print({k:sum(len(x) for x in v.values()) for k,v in D.items()})
