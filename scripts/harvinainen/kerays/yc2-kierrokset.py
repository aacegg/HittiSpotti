import json
P='/home/user/SongSpot-Suomi/scripts/harvinainen/data/korjaukset/yc2-kierrokset.json'
D={"lisaa":{
 "r8-lastenlaulu-elain":[{"n":"Ihahaa","sijalle":6,"a":["ihahaa ihahaa","ihahaa hepo hirnahtaa","hepo hirnahtaa","ihahaa ihahaa hepo hirnahtaa"]}],
 "s8-sana-yleisohuuto":[{"n":"eläköön","sijalle":22,"a":["eläköön eläköön","kolminkertainen eläköön","eläköön-huuto","kauan eläköön"]}],
 "kisat-musiikkipalkinto":[{"n":"Syksyn Sävel","sijalle":14,"a":["syksyn sävel -kilpailu"]}],
 "teema-juomalaulu":[{"n":"Cha Cha Cha","sijalle":8,"a":["cha cha cha käärijä","tsa tsa tsa"]}],
},"alias":{
 "lajit-tyylit":{"hyperpop":["hyperpop-musiikki","hyper pop"]},
 "s8-sana-ilmakitara":{"onki":["kalastusvapa","kalastusonki","heittovapa","kalavapa"]},
 "sanat2-soittoaani":{"soittokello":["kellon pirinä","kellon pärinä","pirinää"]},
 "nimet2-biisit":{"Siniset Silmät":["ne siniset silmät"]},
 "kisat-musiikkipalkinto":{"Jussi-palkinto":["jussi patsas","jussi-patsas","jussipatsas","jussi gaala"]},
 "artnimi-artistit":{"Vesterinen Yhtyeineen":["vesterinen"]},
 "s8-biisi-laulaa":{"Laula kanssain - Sing My Love Song":["laula kanssain"]},
},"pois":{"lajit-tyylit":["hyperpop-musiikki"],"s8-biisi-laulaa":["Laula Kanssain"]}}
json.dump(D,open(P,'w'),ensure_ascii=False,indent=1); json.load(open(P)); print('ok')
S='/tmp/claude-0/-home-user-SongSpot-Suomi/96556ecd-0c1a-595e-80ac-8d4708c2d4f5/scratchpad/'

def L(l,*r): D["lisaa"].setdefault(l,[]).extend(r)
def A(l,n,*a): D["alias"].setdefault(l,{}).setdefault(n,[]).extend(a)
L("r8-lastenlaulu-elain",{"n":"Hiiri mittaa maailmaa","sijalle":35},{"n":"Bää bää karitsa","sijalle":18,"a":["bää bää valkoinen karitsa","bää bää musta lammas","bää bää lammas"]})
L("s8-sana-yleisohuuto",{"n":"hakkaa päälle","sijalle":35,"a":["hakkaa päälle pohjan poika","hakkaa päälle pohjanpoika"]},{"n":"perkele","sijalle":55,"a":["suomi perkele","saatana"]},{"n":"hep","sijalle":75},{"n":"peli poikki","sijalle":80})
A("s8-sana-yleisohuuto","uudestaan","yhden kerran vielä","vielä kerran","vielä yhden kerran")
A("r8-lastenlaulu-elain","Elefanttimarssi","kaksi pientä elefanttia","yksi pieni elefantti","kolme pientä elefanttia")
A("r8-biisi-vesi","Swan Lake","joutsenjärvi")
A("s8-biisi-metsa","In the Hall of the Mountain King","vuorenkuninkaan luolassa","vuoren kuninkaan luolassa","vuorenpeikkojen luolassa")
A("s8-biisi-ruusu","Kiss from a Rose","kissed by a rose","kiss by a rose","kissed from a rose")
L("s8-biisi-ruusu",{"n":"Flower Duet","sijalle":150,"a":["kukkaduetto","lakme flower duet"]})
L("s8-biisi-herra",{"n":"Rva Ruusunen","sijalle":24,"a":["rouva ruusunen"]},{"n":"Mr. Boombastic","sijalle":40,"a":["boombastic","mister boombastic"]})
L("nimet2-biisit",{"n":"Mikan faijan BMW","t":["kulkuneuvo"]},{"n":"Bussilaulu","t":["kulkuneuvo"]},{"n":"Juoppokuski","t":["alkoholi"]},{"n":"Pämppää","t":["alkoholi"]})
A("nimet2-biisit","Pikku-Pikku Bikinissä","pikku bikinit","pikkubikinit","pikku pikku bikinit")
L("yhtye-kaikki",{"n":"CatCat","a":["cat cat"],"t":["sisarukset"]},{"n":"The Staves","sijalle":3000,"t":["sisarukset","trio","ulk","naislaulu","per-2000"]})
A("ihmiset-kuolleet","Lisa Lopes","lisa left eye lopes","tlc lisa")
L("artnimi-artistit",{"n":"PinkPantheress","t":["n-vari"]},{"n":"Blackbear","t":["n-vari"]},{"n":"100 gecs","sijalle":2500,"t":["yhtye","n-numero"],"a":["hundred gecs"]})
A("s8-sana-lelu","leluauto","pikkuauto"); D["pois"]["s8-sana-lelu"]=["pikkuauto"]
A("s8-sana-lelu","mobile","vauvan mobile")
for n,a in (("Barbara",["barbara ann"]),("Peggy",["peggy sue"]),("Eleanor",["eleanor rigby"]),("Delilah",["hey there delilah"]),("Maria",["maria magdalena"]),("Carrie",["carrie anne"])): A("paikat-nainen",n,*a)
A("klassinen-oopperat","Król Roger","kuningas roger","king roger")
L("klassinen-oopperat",{"n":"Silkkirumpu","sijalle":150,"t":["Q33"],"a":["silkkirumpu ooppera"]})
A("s8-sana-ilmakitara","airo","soutuairo"); A("s8-sana-ilmakitara","harava","haravavarsi","haravanvarsi","haravan varsi")
A("s8-sana-askartelu","ruohonkorsi","oljenkorsi","olki","heinänkorsi")
A("sanat-musiikkipaikka","koti","olkkari","mummola"); A("sanat-musiikkipaikka","suihku","kylppäri"); A("sanat-musiikkipaikka","kauppa","kaupan kassa","kassajono","kaupan kassajono")
D["pois"]["sanat-musiikkipaikka"]=["mummola"]
A("sanat-laulupaikka","koti","mummola")
A("kisat-musiikkipalkinto","kultalevy","kultainen levy")
A("s8-sana-yhd-levy","levynkansi","levykansi","levyn kansi")
A("suomart-lasten","Hevisaurus","hevisaurukset")
A("r8-sana-tanssipaikka","kuntosali","treenisali"); A("r8-sana-tanssipaikka","heinälato","ladon lattia","latotanssit")
A("r8-sana-tanssiliike","lantion keinutus","lonkanpyöritys","lonkan pyöritys","lanteiden pyöritys","lonkkien pyöritys")
A("sanat2-soittoaani","sade","sadeääni","sateen ääni"); A("sanat2-soittoaani","leijonien maalilaulu","leijonien maalibiisi","maalibiisi"); A("sanat2-soittoaani","soittokello","drrr","trrr")
A("s8-sana-heiluttaa","huivi","kaulaliina"); A("s8-sana-heiluttaa","valotikku","lightstick","light stick"); A("s8-sana-heiluttaa","peukalo","peukku")
L("s8-sana-soittotapa",{"n":"forte","sijalle":60,"a":["fortissimo","mezzoforte"]},{"n":"piano","sijalle":65,"a":["pianissimo","mezzopiano"]})
L("suomart-taiteilijanimi",{"n":"Dave Lindholm","sijalle":38,"a":["isokynä lindholm","isokynä"],"t":["mies"]})
A("r8-sana-yokerho","shotti","tequila shotti","tequilashotti","viinashotti"); A("r8-sana-yokerho","stripparit","striptease","strippaus")
L("suomi-artistit",{"n":"Koria Kitten Riot","t":["yhtye"]})
L("ulkom-brittibiisi",{"n":"Rule, Britannia!","sijalle":300,"a":["rule britannia"]})
L("teema-juomalaulu")
L("s8-biisi-ulk-f",{"n":"Flashdance... What a Feeling","a":["flashdance","flash dance","flashdance what a feeling"]}); D["pois"]["s8-biisi-ulk-f"]=["Flashdance","Funky Town"]
A("s8-biisi-ulk-f","Funkytown","funky town"); 
M=json.load(open('/tmp/claude-0/-home-user-SongSpot-Suomi/96556ecd-0c1a-595e-80ac-8d4708c2d4f5/scratchpad/merge.json'))
for li,rs in M['lisaa'].items(): D['lisaa'].setdefault(li,[]).extend(rs)
for li,ns in M['pois'].items(): D['pois'][li]=sorted({*D['pois'].get(li,[]),*ns})
json.dump(D,open(P,'w'),ensure_ascii=False,indent=1); json.load(open(P)); print('ok2')

T=json.load(open(S+'tagit.json'))
from collections import defaultdict
for l in list(D['lisaa']):
    if not D['lisaa'][l]: del D['lisaa'][l]; continue
    m={}
    for r in D['lisaa'][l]:
        if r['n'] in m:
            for k in('a','t'):
                if r.get(k): m[r['n']][k]=list(dict.fromkeys(m[r['n']].get(k,[])+r[k]))
        else: m[r['n']]=r
        if r['n'] not in T[l] and 'sijalle' not in r: print('UUSI ILMAN SIJAA',l,r['n'])
        if r['n'] in T[l] and 'sijalle' in r: print('ON JO',l,r['n']); 
    D['lisaa'][l]=list(m.values())
for l in list(D['alias']):
    for n in list(D['alias'][l]):
        if n not in T[l]: print('ALIAS EI LISTALLA',l,n)
        if n in D['pois'].get(l,[]): print('ALIAS POISTETTAVASSA',l,n)
        oth=[a for a in D['alias'][l][n] if a in {x.lower() for x in T[l]} and a!=n.lower() and a not in [p.lower() for p in D['pois'].get(l,[])]]
        if oth: print('ALIAS ON OMA RIVI',l,n,oth)
for l in D['pois']:
    for n in D['pois'][l]:
        if n not in T[l]: print('POIS EI LISTALLA',l,n)
json.dump(D,open(P,'w'),ensure_ascii=False,indent=1); json.load(open(P))
print('lisäykset',sum(len(v) for v in D['lisaa'].values()),'joista uusia',sum(1 for l,v in D['lisaa'].items() for r in v if r['n'] not in T[l]),'aliasrivejä',sum(len(v) for v in D['alias'].values()),'pois',sum(map(len,D['pois'].values())))
J='/home/user/SongSpot-Suomi/scripts/harvinainen/kerays/yc2-kierrokset-jarjestys.txt'
ql={x.split('|')[0].strip():x.split('|')[2].split()[0] for x in open(S+'kys.txt')}
o=[]
for r in open(J):
    i,x=r.rstrip().split(': ',1); p=set(D['pois'].get(ql[i],[])); o.append(i+': '+'; '.join(n for n in x.split('; ') if n not in p))
open(J,'w').write('\n'.join(o)+'\n')
