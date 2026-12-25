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
L("yhtye-jasenet","Lzzy Hale",a="lizzy hale;lizzie hale",t="hevi")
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
L("artnimi-artistit","The Housemartins",3500,t="yhtye"); L("artnimi-artistit","Heather Small",6000,t="nainen"); A("artnimi-artistit","HUNTR/X","huntrix;huntrx"); L("artnimi-artistit","Hall & Oates",900,"hall and oates;hall & oates",t="yhtye")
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
# erä 9-10
for n in ("Vanamo","Leskenlehti","Timotei"): L("r8-sana-kasvi",n,110)
J["r8-biisi-aamu-ilta"]={"Hyvää huomenta":10}
A("r8-sana-soittimenosa","pistoke","töpseli"); A("r8-sana-soittimenosa","hihna","kaulahihna;olkahihna"); A("r8-sana-soittimenosa","kellotorvi","suppilo;torven suppilo"); A("paikat-hittikieli","saame","saamen kieli;saamenkieli"); A("paikat-hittikieli","yoruba","joruba")
L("r8-sana-ooppera","musiikki",9,"klassinen musiikki;orkesterimusiikki"); L("r8-sana-ooppera","hiljaisuus",70); L("r8-sana-ooppera","juhlavaatteet",t=None,a="hieno mekko;hienot vaatteet;pukumiehet"); A("r8-sana-ooppera","puvut","vaatteet;naamiaisasu;roolivaatteet;pukuloisto"); A("r8-sana-ooppera","vanhukset","vanhat ihmiset;vanhoja ihmisiä"); A("r8-sana-ooppera","väliaika","tauko")
# säveltäjät tunnetaan sukunimellä: kelpaavat sukunimen alkukirjaimella
for n,a in (("Händel","handel;haendel"),("Schubert",None),("Strauss",None),("Verdi",None),("Wagner",None),("Puccini",None),("Tšaikovski","tchaikovsky;tsaikovski;tsaikovsky"),("Brahms",None),("Grieg",None),("Dvořák","dvorak"),("Liszt",None),("Debussy",None),("Stravinsky","stravinski"),("Haydn",None),("Ravel",None),("Rossini",None)): L("artnimi-artistit",n,900,a,"mies n-yksinimi")
# erä 11
LAJIT=json.load(open(R+"kerays/yh2-kierrokset-lajit.json"))   # nimi päättyy valssi/tango/humppa/marssi (laji.mjs)
for l,x in (("teema-valssi",330),("tilanne-marssi",150),("perinne-tangot",600),("teema-humppa",380)):
    for n in LAJIT[l]: L(l,n,x)
for n in ("Oasis","Ultra Bra","Kolmas Nainen","Roxette","Slayer","Pantera","Sex Pistols","Take That","Westlife","Swedish House Mafia","Teräsbetoni","Raptori","Boney M.","Atomic Kitten"): L("yhtye-kaikki",n,t="lopettanut")   # ovat lopettaneet (osa palannut myöhemmin)
A("r8-sana-orkesteri","kapellimestari","leif segerstam;segerstam"); A("r8-sana-soitinkauppa","ohjekirja","opaskirja;kitarakoulu"); A("kisat-keikkakalusto","keikkabussi","kiertuebussi;kiertueauto"); A("kisat-keikkakalusto","mikkiteline","teline;telineet"); A("kisat-keikkakalusto","meikit","tekoveri")
L("arki-tvohjelmat","Kultainen harmonikka",90)
# erä 12
for n in ("Jukka Tolonen Band","Pihasoittajat","Pepe & Paradise","Tuomari Nurmio ja Köyhien ystävät"): L("yhtye-suomi",n,t="per-1970")
L("nimet2-biisit","Mitä kuuluu",t="tervehdys"); L("nimet2-biisit","Hallo",t="tervehdys")
A("r8-sana-katusoittaja","rahakuppi","kolikkokuppi;kolikkomuki;kuppi rahalle"); A("r8-sana-katusoittaja","vahvistin","matkavahvistin;akkuvahvistin"); A("r8-sana-katusoittaja","kaveri","soittokaveri;toinen soittaja"); A("r8-sana-katusoittaja","kitaralaukku","tyhjä kitaralaukku;avoin kitaralaukku")
L("r8-sana-katusoittaja","capo",a="kapodasteri;kapotasto"); A("sanat-hevivaate","niittivyö","luodinvyö;patruunavyö")
# erä 13-14
L("suomart-pohjanmaa","JPP",60,"järvelän pikkupelimannit",t="yhtye")
L("tyylit-artistit-iskelma","Matti ja Teppo",t="henkilo mies r-laulaja"); L("tyylit-artistit-iskelma","Tapio Heinonen",45,t="Q33 henkilo mies r-laulaja")
L("suomi-artistit","Super Janne",t="yhtye"); L("suomi-artistit","Surunmaa",3500,t="yhtye")
for n,x in (("Sauli Tiilikainen",150),("Alfons Almi",250),("Jouni Kokora",300),("Lea Piltti",300),("Marjatta Airas",400)): L("tyylit-artistit-oopperalaulaja",n,x,t="Q33 henkilo r-laulaja "+("nainen" if n[:2] in("Le","Ma") else "mies"))
L("tyylit-artistit-oopperalaulaja","Paul Potts",120,t="henkilo mies r-laulaja")
L("hitit-biisit","Jackson",t="duetto")
J["hitit-duetto"]={"Shallow":3,"Don't Go Breaking My Heart":12,"You're the One That I Want":14,"Summer Nights":15,"I Got You Babe":18,"Tuhat yötä":10,"Under Pressure":20,"Endless Love":24,"Islands in the Stream":26,"Time to Say Goodbye":28,"Up Where We Belong":30}
A("sanat-joululaulun-aihe","seimi","kaukalo;tallinkkuna;talli"); A("sanat-joululaulun-aihe","joulusauna","saunominen;sauna"); L("sanat-joululaulun-aihe","soihdut",90,"soihtu")
L("maat-artistit","Aldo Nova",600,t="Q16 mies ulk v-1980")
for n,x,t in (("Elettra Lamborghini",330,"Q38 nainen ulk v-2010"),("J-Ax",400,"Q38 mies ulk v-1990"),("Pino D'Angiò",450,"Q38 mies ulk v-1980")): L("maat-artistit",n,x,t=t)
L("tyylit-artistit-tyttobandit","4 Non Blondes",40,t="yhtye"); L("tyylit-artistit-tyttobandit","CatCat",45,"cat cat",t="Q33 yhtye"); L("tyylit-artistit-tyttobandit","Cherish",250,t="yhtye")
A("sanat-kitaranosa","mikrofoni","pickuppi;pickup;pick-up"); A("sanat-kitaranosa","kaularauta","kaulatanko;kaulan rauta")
L("uudet-pianolaulaja","Emeli Sandé",150)
for n in ("Esa Pethman","Valto Laitinen","J. Alfred Tanner"): L("saveltajat",n,250,t="Q33")
for n,x,a in (("hali gali",60,"hali hali;hully gully"),("humppa humppa",80,None),("rillumarei",45,"hei rillumarei;hei rillumarei hei rillumarei"),("hey ho let's go",55,"hey ho lets go"),("rakastan sinua",30,"mä rakastan sua;rakastan sua;minä rakastan sinua"),("skibidi",70,"skibidi dop dop"),("kyllä",70,"kyllä vaan"),("do re mi",60,None) ): L("s8-sana-hokema",n,x,a)
A("s8-sana-hokema","hei","hej"); A("s8-sana-hokema","olé","olé olé olé;olee olee olee"); A("s8-sana-hokema","hurraa","yippee;jipii;jippikaijee")
# erä 15
L("s8-sana-keittiorumpu","raastinrauta",90,"raastin"); L("s8-sana-keittiorumpu","keittokirja",150); A("s8-sana-keittiorumpu","kattila","puuropata;pata"); A("s8-sana-keittiorumpu","kulho","tarjoiluastia;tarjoilukulho")
for n,x,a in (("Marseljeesi",45,"la marseillaise;marseljeesi"),("Star-Spangled Banner",45,"the star spangled banner;tähtilippu;yhdysvaltain kansallislaulu"),("Du gamla, du fria",50,"ruotsin kansallislaulu"),("God Save the King",50,"god save the queen;englannin kansallislaulu")): L("laulut-isanmaa",n,x,a)
A("laulut-isanmaa","Veteraanin iltahuuto","sotaveteraanin laulu;veteraanilaulu")
A("sanat2-yleisossa","humalainen","kännissä oleva;känninen;kännikala"); A("sanat2-yleisossa","teini","kiljuva teini;kiljuva teinityttö"); L("sanat2-yleisossa","katsoja",45,"katselija;kuuntelija;kuulija")
L("yhtye-kaikki","Lili & Susie",t="duo"); L("yhtye-kaikki","The Ting Tings",t="duo")
for n in ("Womack & Womack","K-Ci & JoJo","Captain & Tennille","Peaches & Herb"): L("yhtye-kaikki",n,3500,t="duo ulk")
for n,x in (("Tim Christensen",350),("Poul Krebs",450),("Ankerstjerne",500),("Rune RK",500),("DJ Encore",450),("Jada",500),("Remee",550)): L("maat-artistit",n,x+400,t="Q35 pohjola ulk "+("nainen" if n=="Jada" else "mies"))
# erä 16
L("s8-sana-yhd-laulu","maalilaulu",70); L("s8-sana-yhd-laulu","itkulaulu",140,"itkuvirsi")
L("nimet-biisit","Jackson",t="kaupunki"); J["nimet-kaupunki"]={"Paris":15}
# erä 17
J["hitit-suomi-1990"]={"Pop-musiikkia":18}
A("s8-sana-kuulosuojaimet","järjestyksenvalvoja","järjestysmies"); A("s8-sana-kuulosuojaimet","lastentarhanopettaja","päiväkotihoitaja;päiväkodin hoitaja")
# erä 18
for n in ("Of Montreal","Savoy","Itä-Hollola Installaatio","Buena Vista Social Club"): L("artnimi-artistit",n,t="n-paikka")
for n in ("Manchester Orchestra","Black Country, New Road"): L("artnimi-artistit",n,6000,t="n-paikka yhtye")
for n,x,a in (("Den glider in",12,"den glider in den glider in"),("Vi på Saltkråkan",60,"saltkråkan"),("Guldet blev till sand",80,None),("Min piraya Maja",150,None)): L("uudet-kieli-ruotsi",n,x,a)
L("tyylit-artistit-lauluntekija","Phoebe Bridgers",400,t="henkilo"); L("uudet-art-1980","Billy Ocean",110)
A("sanat-rumpusetti","pedaali","jalkapedaali"); A("sanat-rumpusetti","kapulat","puukapula;puukapulat")
# erä 19-20
L("s8-sana-yhd-tanssi","swingtanssi",150); L("s8-sana-yhd-tanssi","paritanssikurssi",200)
for l,t,x in (("suomalaiset","yhtye",5000),("suomi-artistit","per-1990 yhtye",4000),("artnimi-artistit","suomi yhtye",20000)):
    L(l,"Larry and the Lefthanded",x,"larry & the lefthanded",t); X(l,"And the Lefthanded")
L("artnimi-artistit","Feist",1500,t="nainen n-yksinimi"); L("artnimi-artistit","Freestylers",4000,"the freestylers",t="yhtye"); L("artnimi-artistit","Fifty Cent",300,"fifty cents",t="mies n-numero")
L("suomalaiset","Jussi & The Boys",300,"jussi and the boys",t="yhtye")
A("kisat-tallenne","vinyyli","älppy;kaksoisvinyyli;tuplavinyyli;tuplalevy"); A("kisat-tallenne","muistitikku","memory stick;tikku")
A("s8-sana-leikki","patsastanssi","stop-tanssi;stoptanssi;jäätanssi"); A("s8-sana-leikki","piirileikki","piiritanssi"); A("s8-sana-leikki","arvaa biisi","äänen arvausleikki;arvaa kappale;arvaa laulu"); L("s8-sana-leikki","BumtsiBum",40); L("s8-sana-leikki","leivotaan leivotaan",60)
# erä 21-22
for n in ("Ruutia","Torpedo"): L("s8-biisi-ase",n,350)
L("s8-biisi-soitin","Soittorasia",300)
for n in ("Elvis Presley","Lemmy Kilmister","Rauli Badding Somerjoki","Pharrell Williams","Stjepan Hauser","Arppa"): L("artnimi-artistit",n,t="n-yksinimi")
L("yhtye-suomi","Ripsipiirakka",350,t="naislaulu suomi"); L("suomi-artistit","Ripsipiirakka",3500,t="yhtye")
for n,x in (("Baha Men",120),("Bob the Builder",400),("Hannah Montana",130)): L("uudet-art-2000",n,x)
# erä 23 (nimistä on biisi pelin listoilla)
for n in "Ossi Ahti Sulo Kauko Ramses Tapani Jarkko Hessu".split(): L("paikat-mies",n,220)
A("sanat-festarijuoma","olut","keskari;kylmä kalja;keskiolut;kylmä bisse"); A("sanat-festarijuoma","lonkero","original;original long drink"); L("sanat-festarijuoma","lasten olut",400,"kotikalja lapsille")
L("teema-virsi","Tilkkutäkki",60); A("teema-virsi","Sun kätes, Herra, voimakkaan","sun kätes herra;isänmaan virsi"); L("teema-virsi","When the Saints Go Marching In",80,"oh when the saints"); A("teema-virsi","Enkeli taivaan","joulun virsi;jouluvirsi")
L("s8-sana-yhd-soitto","soitto-oppilas",110); L("s8-sana-yhd-soitto","sotilassoittokunta",90)
# erä 24
for n in ("Captain Beefheart","Jello Biafra","Reel Big Fish","The Bacon Brothers"): L("artnimi-artistit",n,t="n-ruoka")
A("s8-sana-kilisee","kissan kello","panta;kaulapanta;koiran panta"); A("s8-sana-kilisee","kulkunen","bjällra;tiuku"); L("ulkom-kantribiisi","Tequila",300); A("arki-audiomerkit","Polk Audio","polk"); L("arki-audiomerkit","DeWalt",200)
L("sanat-levykauppa","ovikello",200); L("sanat-levykauppa","kalenteri",150,"seinäkalenteri")
# erä 25
for n in ("Another Brick in the Wall","Candle in the Wind"): L("hitit-biisit",n,t="us1")
L("s8-artisti-loppuu-o","Al Bano",120); A("sanat2-keikkabussi","kondomi","kortonki;kortsu"); L("sanat2-keikkabussi","varapyörä",150,"vararengas"); L("sanat2-keikkabussi","pissapullo",200); L("arki-radiot","Radio Pohjanmaa",70)
# erä 27
A("laulut-elo-disney","Ev'rybody Wants to Be a Cat","jatsikissat;jatsikissa;jazzkissat;kaikki haluaa olla jatsikissoja;kaikki kissat haluaa olla jatsikissoja;aristokatit laulu"); A("laulut-elo-disney","The Bare Necessities","balun laulu;baloon laulu;baloo laulu;viidakkokirjan laulu")
A("uudet-kieli-saksa","Die Moritat von Mackie Messer","mackie messer;puukko-mackie"); A("uudet-kieli-saksa","Die Biene Maja","biene maja;maija mehiläinen")
for n,x in (("Leider geil",120),("Der Mussolini",250),("Männer",250)): L("uudet-kieli-saksa",n,x)
L("maat-artistit","Kadavar",900,t="Q183 ulk v-2010 yhtye"); A("soittimet","teorbi","theorbo"); A("soittimet","guitalele","kitaralele"); A("soittimet","sitra","tsitra")
# erä 28
L("ulkom-espanjankielinen","Rakata",400); L("ulkom-espanjankielinen","Shaky Shaky",250)
A("paikat-festaripaikka","Nummijärvi","nummirock"); A("paikat-festaripaikka","Rääkkylä","kihaus")
# erä 29
A("klassinen-oscarlaulut","Que Sera, Sera","whatever will be will be;que sera"); A("euroviisut-esittajat","Maria","maria haukaas storeng")
L("nimet-biisit","Laulu rakastamisen vaikeudesta",900,t="rakkaus"); L("nimet-biisit","Rakkaani, mennään Aasiaan",a="rakkaani",t="rakkaus")
A("r8-sana-joulujuhla","tiernapojat","tähtipojat;murjaani;murjaanien kuningas"); A("kisat-keikkapaikka-suomi","Kulttuuritalo","house of culture;kultsa")
A("soittimet","sähköpiano","clavinova"); A("soittimet","harmonikka","kosketinharmonikka;kosketinhaitari"); A("soittimet","syntetisaattori","casio"); A("soittimet","lelupiano","pienoispiano")
# erä 30
J["s8-biisi-nyt"]={"Nyt":15}
# erä 31
L("nimet2-biisit","Vesi",t="ruoka"); L("nimet2-biisit","Makaroonilaatikkoo",a="makaronilaatikko;makaroonilaatikko",t="ruoka"); J["nimet-ruoka"]={"Viina":38}
A("s8-sana-kokoonpano","torvisoittokunta","soittokunta"); L("s8-sana-kokoonpano","popkuoro",90)
L("artnimi-artistit","Rimsky-Korsakov",2500,"rimski-korsakov",t="mies n-yksinimi")
# erä 32
A("perinne-ulk-yhtye","Everybody","backstreets back;everybody backstreets back")
A("nimet2-biisit","Banana Boat (Day-O)","banana boat song;the banana boat song;banaanilaulu;banana boat;day o banana boat song"); X("nimet2-biisit","The Banana Boat Song","Banana Boat","Banana Boat Song (Day-O)","The Banana Boat Song (Day-O)")
# erä 33
for n in ("Soittaja","Soita","Älä soita","I Just Called to Say I Love You","Soittajan kaipuu","Tytöt ei soita kitaraa"): L("nimet2-biisit",n,t="puhelin")   # "puhelin tai soittaminen"
for n in ("Silverchair","Triumph","Gossip","Joy (itävaltalainen yhtye)"): L("yhtye-kaikki",n,t="trio")
L("artnimi-artistit","Blood Orange",4000,t="mies n-ruoka")
# erä 34-35
L("s8-biisi-taru","Jeti",250,"yeti"); L("s8-biisi-taru","Ritari",250); A("s8-biisi-taru","Haltija","haltia")
A("sanat-festariruoka","vegeruoka","vege;vegaani;vegaaniruoka"); A("sanat-festariruoka","hodari","pylsy;pølse"); A("sanat-festariruoka","makkara","metrimakkara")
A("kisat-ammatti","kapellimestari","bändin johtaja;orkesterinjohtaja"); A("kisat-ammatti","roudari","backliner;lavamies"); A("sanat-kotiaani","tehosekoitin","sekoitin;sauvasekoitin"); A("sanat-kotiaani","lattia","lattialankku;lattian narina;narina")
# erä 36-37
for n,x,a in (("Lautturi",40,None),("Salakuljettaja",70,None),("Työmies",60,"duunari;raksamies"),("Eläkeläinen",80,None),("Nokikolari",90,None),("Talonpoika",90,None),("Kulkuri",50,"matkamies")): L("paikat-ammatti",n,x,a)
A("paikat-ammatti","Metsuri","lokari;tukkilainen"); A("paikat-ammatti","Kapteeni","merikapteeni")
J["r8-sana-stadion"]={"summeri":12}; A("r8-sana-stadion","kiekon kolahdus","kiekko osuu tolppaan;kiekko tolppaan;kiekko laitaan"); A("r8-sana-stadion","pillin vihellys","erotuomari"); L("r8-sana-stadion","juopot",150,"humalaisten huuto;känniläiset")
A("s8-sana-reppusoitin","rytmimuna","rytmikananmuna;kananmuna"); A("r8-sana-kulkuneuvo","Autolautta","lautta")
# erä 38-39
A("suomi-artistit","Ruudolf & Karri Koira","karri koira & ruudolf"); L("suomi-artistit","Harju & Pöntinen",3000,t="duo yhtye")
L("paikat-biisi-kaupunki","Mombasa",14)
for n,x in (("Verdi",120),("Puccini",200),("Rossini",200)): L("s8-artisti-loppuu-i",n,x)
L("s8-biisi-lintu","El Condor Pasa",60,"el condor pasa if i could"); L("s8-biisi-lintu","Tiputanssi",40)
A("lajit-orkesteri","tuuba","bassotuuba")
# erä 40
L("laulut-elo-musikaali","Send in the Clowns",120)
# erä 41
for n in ("Lautturi","Paparazzi","Lännenlokari"): L("nimet2-biisit",n,t="ammatti")
L("ulkom-diskobiisi","Disco Stomp",500); A("sanat-elainaani","lehmä","nauta;nautaeläin")
# erä 42
for n,x,a in (("Franklin",120,"franklin kilpikonna"),("Tik Tak",120,None),("Pikku Prinsessa",150,None),("Käytöskukka",130,"käytöskukkanen")): L("r8-lastenohjelma",n,x,a)
J["r8-lastenohjelma"]={"Nils Holgerssonin ihmeelliset matkat":38}
for n,x,t in (("Emilia Sisco",300,"Q33 g-soul henkilo nainen"),("Jo Stance",400,"Q33 g-soul yhtye"),("Ona Kamu",350,"Q33 g-soul henkilo nainen")): L("tyylit-artistit-soul",n,x,t=t)
# erä 43
L("uudet-vanha-fi","Vanhan myllyn taru",40); L("uudet-vanha-fi","Njet Molotoff",50,"njet molotov"); L("uudet-vanha-fi","Lasten liikennelaulu",120); A("uudet-vanha-fi","Letkis","letkajenkka;letka jenkka"); X("uudet-vanha-fi","Vanhan myllyn tarina")
A("r8-sana-vaate","Huivi","kaulaliina;kaulahuivi;bandana"); A("r8-sana-vaate","Takki","pikkutakki"); A("r8-sana-vaate","Kengät","tohvelit;tossut")
# erä 44
L("suomi-artistit","Black Bruin",2000)
# erä 45
L("nimet2-biisit","Mansikoita Suonenjoella",a="mansikoita;mansikoita suonenjoelta",t="kasvi ruoka")
# erä 46
for n,x,a in (("Maserati",55,None),("Renault",60,"renu"),("Range Rover",58,"rangerover")): L("paikat-automerkki",n,x,a)
L("s8-sana-yhd-aani","äänitunnistus",90,"äänentunnistus"); L("s8-sana-yhd-aani","ääniasetus",120,"ääniasetukset"); L("r8-sana-ihmisaani","hampaiden narskutus",a="hammasten kiristys;hampaiden kiristys;narskutus")
# erä 47
L("hitit-biisit","Vill Ha Dig",t="ulko-1990 v-1990")
# erä 48
for n in ("Muistipalatsi","Lasipalatsi","Tangopalatsi","Keskussairaalassa","Kirjastossa","Kirjasto","Viidakkohotelli"): L("r8-biisi-rakennus",n,1500)
L("uudet-art-1990","Meredith Brooks",200); L("tilanne-tuutulaulu","Trollmors vaggvisa",200)
# erä 49
A("kisat-musiikkitermi","rytmi","poljento"); A("kisat-musiikkitermi","solo","sooloilu"); L("kisat-musiikkitermi","opus",120); A("kisat-musiikkitermi","äänenväri","timbre;sointiväri")
for n,x in (("Tulenkantajat",100),("Pääkköset",150),("KC/MD Mafia",150),("Definite Four",250),("Rähinä Hiphop",160),("Damn the Band",300)): L("tyylit-artistit-hiphop",n,x,"rähinä" if n[:2]=="Rä" else None,"Q33 yhtye")
for n,x in (("Dr. Bombay",80),("K-System",90),("CatCat",85),("Tatjana",110),("Bad Boys Blue",100)): L("tyylit-artistit-eurodance",n,x,"jonny jakobsen" if n[0]=="D" else None)
A("sanat2-studio","ohjelma","softa;ohjelmisto;tekniikka")
# erä 50
L("suomart-1970","Tapio Heinonen",110,t="mies"); L("s8-biisi-taalla","Tuoll' on mun kultani",70,"tuoll on mun kultani;tuolla on mun kultani")
# erä 51-52
L("laulut-elo-biisit","Rosvo-Roope",500)
L("yhtye-kaikki","Sophie and the Giants",t="etunimi")
for n in ("Ultra Bra","Kolmas Nainen","Raptori","Teräsbetoni","YUP","Kwan","Lama","Stone","Kemopetrol"): L("yhtye-suomi",n,t="lopettanut")   # ovat lopettaneet (osa palannut myöhemmin)
# pop-tyyli-rivi nosti kaikki poptyylit rockin ja jazzin edelle (rock 40.): koko listan järjestys
J["lajit-musiikkityyli"]="pop;rock;rap;metalli;jazz;iskelmä;punk;blues;tekno;klassinen musiikki;reggae;country;disko;tango;hard rock;kansanmusiikki;soul;K-pop;humppa;house;R&B;ooppera;gospel;funk;elektroninen musiikki;rock and roll;death metal;EDM;dubstep;trance;swing;suomirock;grunge;black metal;suomipop;indie;suomirap;eurodance;schlager;ska;polkka;drum and bass;valssi;trap;folk metal;joulumusiikki;lastenmusiikki;progressiivinen rock;reggaeton;indie pop;synthpop;hyperpop;brittipop;punk rock;pop-punk;J-pop;pop rock;ambient;power metal".split(";")
J["lajit-elektro"]="tekno;house;EDM;trance;dubstep;drum and bass;eurodance;disko;ambient;hardstyle;synthpop;hyperpop;Psytrance;electro;trap;synthwave;deep house;hardcore;elektropop;tanssipop".split(";")
J["nimet-lumi"]={"Snow":10}
# erä 54
L("suomart-yksinimi","Badding",30,"rauli badding"); L("suomart-yksinimi","Orkidea",120,"dj orkidea"); A("soittimet","ksylofoni","laattasoitin")
# erä 55
J["laulut-elo-bond"]={"James Bond Theme":8}
for n in ("Marillion","Pixies"): L("yhtye-kaikki",n,t="vanha")
A("ihmiset-yhtyelaiset","Ronnie James Dio","dio")
# erä 56
L("hitit-biisit","I Love to Love",t="ulko ulko-1970 v-1970")
# erä 57
L("maat-artistit","Fleetwood Mac",t="Q30"); L("ulkom-rapbiisi","Whoopty",500)
# erä 58
for n,x in (("KC/MD Mafia",250),("KRS-One",180),("GG Allin",200),("JJ",120)): L("uudet-lyhenne",n,x)
L("r8-hahmo","Uuno Turhapuro",80,"uuno"); L("artnimi-artistit","Elliphant",6000,t="nainen")
# erä 60-63 (artistien biisit)
J["biisit-paula-koivuniemi"]={"Kuka pelkää Paulaa":10}
A("biisit-happoradio","Kalifornia","pois kalifornia"); J["biisit-happoradio"]={"Kalifornia":14}
# loppukierros: ensimmäinen mieleen tuleva yli 40 p
J["yhtye-trio"]={"ZZ Top":8}; J["nimet-ammatti"]={"Rekkamies":20}; J["r8-biisi-viisi-sanaa"]={"I Still Haven't Found What I'm Looking For":25}; J["s8-biisi-alku-ei-en"]={"Ei":15}
A("uudet-kirjain-ulk","Killing Me Softly With His Song","killing me softly"); X("uudet-kirjain-ulk","Killing Me Softly")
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
