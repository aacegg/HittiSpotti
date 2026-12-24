import fs from "node:fs"; import {pathToFileURL} from "node:url";
const R="/home/user/SongSpot-Suomi/"; const H=await import(pathToFileURL(R+"palvelin/harvinainen.js"));
const D=R+"scripts/harvinainen/valimuisti/peli2/", U=R+"scripts/harvinainen/";
const {kysymykset}=JSON.parse(fs.readFileSync(D+"kysymykset.json"));const K=Object.fromEntries(kysymykset.map(k=>[k.id,k]));
const nn=t=>H.normalize(t).replace(/^the /,"");const C={};
const L=l=>{if(C[l])return C[l];const al=new Map(),id=new Map();const fl=fs.existsSync(D+l)?fs.readdirSync(D+l).map(f=>l+"/"+f):[l+".json"];for(const f of fl)for(const r of JSON.parse(fs.readFileSync(D+f))){const v=al.get(r[0]);const o=id.get(r[1])||{nimi:r[2],pop:r[3],tagit:r[4]};id.set(r[1],o);if(!v||v.pop<o.pop||nn(r[2])===r[0])al.set(r[0],o)}
 const kaikki=[...id.values()].sort((a,b)=>b.pop-a.pop);kaikki.forEach((r,i)=>r.i=i);return C[l]={al,kaikki}};
const q=(kid)=>L(K[kid].l).kaikki.filter(r=>H.taytyy(r,K[kid].e));
const J={lisaa:{},alias:{}};const lis=(l,x)=>{(J.lisaa[l]??=[]).push(x)};
const loki=[];
// 1. hittien puuttuvat
const P=JSON.parse(fs.readFileSync("puu2.json"));const pois=new Set(["Costi","Mirella","Olga"]);
const HYL=new Set(["How It's Done","Beast","Rich & Famous","Mama","Sob a luz do seu olhar","Alexa","Santo"]);
const QQ={};const sija=(kid,p)=>{const x=QQ[kid]??=q(kid);return x[Math.min(p,x.length-1)].i};
const lerp=(r,a,pa,b,pb)=>Math.round(Math.exp(Math.log(pa)+(Math.log(pb)-Math.log(pa))*Math.min(1,Math.max(0,(a-r)/(a-b)))));
const fi=new Map(),ulk=new Map();
for(const x of P){ const iy=Number(x.isrc.slice(5,7)),y=iy<=26?2000+iy:1900+iy,py=Number(x.pvm.slice(0,4));if(!x.isrc||!y)continue;
 if(y<2010)continue; if(py-y>2&&y<2020)continue; const v=Math.min(y,py); if(v<2010)continue; const dec=v>=2020?2020:2010;
 if(x.s=="fi"){if(pois.has(x.a)||HYL.has(x.t)||!(x.isrc.startsWith("FI")||x.main===x.a))continue;}
 const s=x.s=="fi"?"suomi":"ulko"; if((x.on||"").includes(`${s}-${dec}`))continue;
 if(/featuring|allstars|soundtrack|theme|\(extended|Pt\. ?2$| \/ |medley|interlude|recorded/i.test(x.t))continue;
 const n=nn(x.t); if(n.length<2||/christmas|xmas/i.test(x.t)&&x.on)continue;
 const p=x.s=="fi"?lerp(x.rank,300000,60,90000,900):lerp(x.rank,960000,110,600000,1500);
 lis("hitit-biisit",{n:x.t.replace(/\s*\((spider|league|for ).*$/i,""),sijalle:sija(`hitit-${s}-${dec}`,p),t:[s,`${s}-${dec}`,`v-${dec}`]});
 (x.s=="fi"?fi:ulk).set(n,x); if(x.s=="fi")loki.push(`${x.t}/${x.main} ${v}`);}
console.log("FI:",loki.join("; "));console.log("ulk",ulk.size);
// 2. genrelistat
const top=JSON.parse(fs.readFileSync("top.json"));
const RAP="Drake;Kendrick Lamar;Travis Scott;Juice WRLD;XXXTENTACION;Lil Nas X;Eminem;Kanye West;Nicki Minaj;Cardi B;Megan Thee Stallion;Doja Cat;Lil Baby;Lil Uzi Vert;Lil Peep;Lil Pump;Lil Wayne;Lil Tecca;Playboi Carti;Future;21 Savage;Central Cee;Dave;Tyler, The Creator;A$AP Rocky;J. Cole;Mac Miller;Jack Harlow;Ice Spice;6ix9ine;Pop Smoke;Roddy Ricch;DaBaby;Yeat;Ken Carson;Metro Boomin;Macklemore;Wiz Khalifa;NF;Doechii;Kid Cudi;Fetty Wap;Tyga;Trippie Redd;Stormzy;Skepta;Aitch;Einár;Flo Rida;Pitbull".split(";");
const EDM="Avicii;Kygo;Alan Walker;Martin Garrix;Calvin Harris;David Guetta;Swedish House Mafia;Marshmello;The Chainsmokers;Tiësto;Skrillex;Diplo;Major Lazer;DJ Snake;Zedd;deadmau5;Fred again..;Fisher;Joel Corry;Robin Schulz;Alesso;Axwell /\\ Ingrosso;Galantis;Clean Bandit;Jonas Blue;Purple Disco Machine;Basshunter;Jax Jones;Meduza".split(";");
const POP="The Weeknd;Taylor Swift;Olivia Rodrigo;Billie Eilish;Dua Lipa;Sabrina Carpenter;Chappell Roan;Ariana Grande;Harry Styles;One Direction;Justin Bieber;Ed Sheeran;Shawn Mendes;Selena Gomez;Miley Cyrus;Katy Perry;Lady Gaga;Rihanna;Beyoncé;SZA;Tate McRae;Charli xcx;Benson Boone;Teddy Swims;Alex Warren;Lola Young;Raye;Olivia Dean;Sombr;Addison Rae;Conan Gray;Gracie Abrams;Lewis Capaldi;Sam Smith;Adele;Bruno Mars;Charlie Puth;Maroon 5;OneRepublic;The Kid LAROI;Troye Sivan;Halsey;Lorde;Lana Del Rey;Bebe Rexha;Rita Ora;Ava Max;Zara Larsson;Anne-Marie;Jason Derulo;Jessie J;Camila Cabello;Fifth Harmony;Little Mix;Tones And I;Shakira;BTS;BLACKPINK;ROSÉ;JENNIE;LISA;Stray Kids;TWICE;aespa;NewJeans;LE SSERAFIM;ENHYPEN;SEVENTEEN;ITZY;KATSEYE;PSY;EXO;(G)I-DLE;Red Velvet;HUNTR/X;Saja Boys;Jimin;V;Meghan Trainor;Kesha;Carly Rae Jepsen;Ellie Goulding;Sia;Loreen;Tyla;PinkPantheress;d4vd;James Arthur;Lukas Graham;Benjamin Ingrosso;Miss Li".split(";");
const FIR="JVG;Gettomasa;Ibe;Sexmane;Turisti;Averagekidluke;Cledos;Cheek;Elastinen;Mikael Gabriel;Pyhimys;Teflon Brothers;Gasellit;Käärijä;Lukas Leon;View;Yeboyah;Nikke Ankara;Kube;Brädi;Uniikki;VilleGalle;Mouhous;Ege Zulu;Hassan Maikal;Sini Sabotage;Adi L Hasla;Tippa;Petri Nygård;Paperi T;Jambo;Pajafella;Spekti;MKDMSK;Ahti;Isaac Sene;Tuuttimörkö;Ruger Hauer;Aste;Musta Barbaari;pehmoaino".split(";");
const roska=/vain elämää|remix|sped|slowed|live|acoustic|instrumental|karaoke|cappella|mixed|version|rework|recorded|a colors show| mix\b|allstars|soundtrack| vs\.? |theme| \/ |Pt\. ?2$|edit\b|medley|skit|interlude|intro\b/i;
const puhd=t=>t.replace(/\s*[\(\[].*$/,"").replace(/ (featuring|ft\.) .*$/i,"").trim();
const tee=(lista,art,s,min,a,pa,b,pb)=>{const nah=new Set();for(const n0 of art)for(const [t,,rank,id,c] of top[s+"|"+n0]||[]){const p=puhd(t),n=nn(p);if(roska.test(t)||rank<min||n.length<2||nah.has(n)||HYL.has(p)||L(lista).al.has(n))continue;nah.add(n);lis(lista,{n:p,sijalle:lerp(rank,a,pa,b,pb)})}console.log(lista,nah.size,[...nah].slice(0,40).join("; "))};
tee("perinne-fi-rap",FIR,"fi",60000,300000,60,60000,900);
tee("ulkom-rapbiisi",RAP,"ulk",450000,960000,130,450000,2500);
tee("ulkom-tanssibiisi",EDM,"ulk",450000,960000,80,450000,2500);
tee("ulkom-popbiisi",POP,"ulk",550000,960000,200,550000,4000);
const MAA={"ulkom-brittibiisi":"Dua Lipa;Harry Styles;One Direction;Ed Sheeran;Adele;Coldplay;Raye;Olivia Dean;Lola Young;Lewis Capaldi;Sam Smith;Calvin Harris;Clean Bandit;Jonas Blue;Joel Corry;Central Cee;Dave;Stormzy;Skepta;Aitch;Charli xcx;PinkPantheress;Rita Ora;Anne-Marie;Little Mix;Ellie Goulding;James Arthur;George Ezra;Passenger;Arctic Monkeys;Glass Animals;Tom Odell;Jessie J","ulkom-kanada-biisi":"Justin Bieber;Drake;The Weeknd;Shawn Mendes;Tate McRae;Carly Rae Jepsen","ulkom-australia-biisi":"The Kid LAROI;Sia;Tame Impala;Tones And I;Vance Joy;Troye Sivan;Fisher","ulkom-norja-biisi":"Kygo;Alan Walker;Girl in Red","ulkom-ranska-biisi":"David Guetta;DJ Snake","ulkom-usa-biisi":"Kendrick Lamar;Travis Scott;Post Malone;Juice WRLD;XXXTENTACION;Lil Nas X;Eminem;Kanye West;Cardi B;Megan Thee Stallion;Doja Cat;Lil Uzi Vert;Lil Peep;Playboi Carti;Tyler, The Creator;Mac Miller;Taylor Swift;Olivia Rodrigo;Billie Eilish;Sabrina Carpenter;Chappell Roan;Ariana Grande;Selena Gomez;Miley Cyrus;Katy Perry;Lady Gaga;Beyoncé;SZA;Benson Boone;Teddy Swims;Alex Warren;Noah Kahan;Gracie Abrams;Sombr;Addison Rae;Conan Gray;Bruno Mars;Charlie Puth;Maroon 5;OneRepublic;Imagine Dragons;Twenty One Pilots;The Chainsmokers;Marshmello;Skrillex;d4vd;Djo;Zach Bryan;Morgan Wallen;Shaboozey;KATSEYE"};
for(const[l,a]of Object.entries(MAA)){for(const n of a.split(";"))if(top["ulk|"+n])top["ulk|~"+n]=top["ulk|"+n].filter(x=>x[5].toLowerCase()===n.toLowerCase());tee(l,a.split(";").map(x=>"~"+x),"ulk",l==="ulkom-usa-biisi"?600000:450000,960000,150,450000,1800)}
for(const k of Object.keys(top))if(k.startsWith("ulk|~"))delete top[k];
const puu=new Map(P.map(x=>[x.id,x]));
// 5. sanakysymykset, alkukirjaimet ja duetot nuorten artistien suosituista biiseistä
const w=(...a)=>new RegExp(`(^| )(${a.join("|")})( |$)`);
const N1={rakkaus:w("rakkau\\w*"),love:w("love"),yo:w("yo","yon","yota","yossa"),night:w("nights?","tonight"),sydan:/sydan|sydam/,heart:w("hearts?"),kesa:/(^| )kesa/,summer:w("summer"),tanssi:/(^| )(tanssi\w*|dance\w*|dancing)( |$)/,vari:w("black","white","red","blue","green","yellow","pink","purple","golden","grey","brown","violet","musta","mustaa","mustan","mustat","valkoi\\w*","punai\\w*","sinin\\w*"),tahti:w("stars?","starboy","superstar","rockstar","starlight","tahti\\w*","tahden"),sade:w("rain","raining","sade\\w*"),meri:w("sea","ocean","meri","meren"),tuli:w("fire","burn","burning","tuli","liekki","liekeissa"),tytto:w("girls?","tytto\\w*","tyton","tytot"),poika:w("boys?","poika","pojat","pojan"),baby:w("baby"),maailma:w("world","maailma\\w*"),elama:w("life","elama\\w*"),koti:w("home","koti\\w*","kotona"),dream:w("dreams?","unelm\\w*"),aurinko:w("sun","sunshine","sunflower","aurin\\w*"),kuu:w("moon","moonlight","kuu"),taivas:w("sky","heaven","taiva\\w*"),numero:/(^| )(\d+|one|two|three|four|five|six|seven|eight|nine|ten|yksi|kaksi|kolme|nelja)( |$)/,elain:w("bird","birds","birdie","wolf","wolves","dog","dogs","cat","cats","butterfly","butterflies","tiger","lion","snake","horse","horses","bear","monkey","linnut","lintu","karhu","koira","perho\\w*")};
const N2={ruoka:w("sugar","honey","candy","coffee","tea","cake","milk","apple","wine","lemon","lemonade","cherry","strawberry","vodka","tequila","juice","kahvi\\w*","tacos"),puhelin:w("phone","telephone","call","calling","soita","puhelin\\w*"),enkeli:w("angels?","enkeli\\w*"),jumala:w("god","gods","jesus","jumala\\w*"),hullu:w("crazy","hullu\\w*"),you:w("you"),juhla:w("party","bileet","juhl\\w*"),silmat:w("eyes?","silm\\w*"),suudelma:w("kiss","kisses","kissing","suudel\\w*","pusu\\w*","pusi"),itku:w("cry","crying","tears","itke\\w*","itku","kyynel\\w*"),musta:w("black","musta","mustaa","mustan","mustat"),valkoinen:w("white","valkoi\\w*"),sininen:w("blue","sinin\\w*"),punainen:w("red","punai\\w*"),aika:w("time","aika"),onni:w("happy","happier","lucky","luck","onni","onnellinen"),yksin:w("alone","lonely","yksin","yksinainen"),peli:w("games?","peli","leikki"),tuuli:w("wind","tuuli\\w*"),lumi:w("snow","lumi"),raha:w("money","cash","dollars?","raha\\w*"),ala:w("ala","dont")};
const N3={"r8-biisi-aina":w("always","forever","eternal","aina","ikuinen"),"r8-biisi-tanaan":w("tonight","today","tomorrow","yesterday","tanaan","huomenna","eilen","huominen"),"r8-biisi-kaunis":w("beautiful","beauty","kaunis"),"r8-biisi-helvetti":w("hell","devil","helvetti","piru","saatana"),"r8-biisi-laulu-song":w("song","music","laulu"),"r8-biisi-ystava":w("friends?","ystava\\w*","kaveri\\w*"),"r8-biisi-kulta":w("gold","silver","diamonds?","kulta","timantti","timantit"),"r8-biisi-koko":w("little","big","pieni","iso","suuri"),"r8-biisi-hyva-paha":w("good","bad","hyva","paha"),"r8-biisi-viimeinen":w("first","last","viimeinen","ensimmainen"),"r8-biisi-vapaa":w("free","freedom","vapaa\\w*","vapaus"),"s8-biisi-paiva":w("day","paiva\\w*"),"s8-biisi-ei":w("ei","en","no","never"),"s8-biisi-ranta":w("beach","island","ranta","saari"),"s8-biisi-valo":w("lights?","shadow","dark","valo\\w*","varjo\\w*","pimea\\w*"),"s8-biisi-lento":w("fly","wings","flying","lentaa","siivet"),"s8-biisi-juosta":w("run","running","walk","walking","juosta","kavella"),"s8-biisi-want":w("want","need","haluun","haluan","tahdon"),"s8-biisi-tule":w("come","coming","tule","tulla"),"s8-biisi-kaikki":w("all","every","kaikki"),"s8-biisi-my":w("my","mun","minun"),"s8-biisi-han":w("she","he","her","him","han"),"r8-biisi-nainen-mies":w("man","woman","nainen","mies")};
const biisit=new Map();const FIL=/christmas|xmas/i;
for(const [k,ts] of Object.entries(top)){const [s,a]=k.split("|");if(["Costi","Mirella","Olga"].includes(a))continue;for(const [t,,rank,id,c] of ts){
 let p=t.replace(/\s*[\(\[].*$/,"").replace(/ (featuring|ft\.) .*$/i,"").trim();
 if(roska.test(t)||HYL.has(p)||/ mix|rework| vs\.? |theme|recorded| \/ |Pt\. ?2$/i.test(p)||rank<(s=="fi"?90000:560000))continue; const n=nn(p);if(n.length<2)continue;
 if(s=="fi"){const q0=puu.get(id);if(q0&&!q0.isrc.startsWith("FI")&&q0.main!==a)continue;}
 const v=biisit.get(n);if(!v||v.rank<rank)biisit.set(n,{p,n,s,rank,a,c:c||[]});}}
let laskuri={};
const lisaaN=(l,b,tag,kid)=>{const v=L(l).al.get(b.n);const oma=v&&nn(v.nimi)===b.n;if(v&&(!tag||v.tagit.split(" ").includes(tag)))return;if(v&&!oma)return;
 const pos=b.s=="fi"?lerp(b.rank,300000,25,90000,250):lerp(b.rank,970000,40,560000,400);
 const vanha=(J.lisaa[l]||[]).find(x=>nn(x.n)===b.n);if(vanha){if(tag&&!(vanha.t??=[]).includes(tag))vanha.t.push(tag);return}
 lis(l,{n:b.p,sijalle:tag&&kid&&K[kid]?sija(kid,pos):pos*(kid==="kirj"?1:1),...(tag?{t:[tag]}:{})});(laskuri[kid||l]??=[]).push(b.p)};
for(const b of biisit.values()){
 for(const[t,r] of Object.entries(N1))if(r.test(b.n)&&(t!=="yo"||/yö/i.test(b.p)))lisaaN("nimet-biisit",b,t,"nimet-"+t);
 for(const[t,r] of Object.entries(N2)){const x=t==="you"&&b.s==="fi";if(!x&&r.test(b.n)&&(t!=="ala"||/don.?t|^älä| älä/i.test(b.p)))lisaaN("nimet2-biisit",b,t,"nimet-"+t);}
 if(!/ /.test(b.n))lisaaN("nimet2-biisit",b,"yksisana","nimet-yksisana");
 for(const[k,r] of Object.entries(N3))if(K[k]&&r.test(b.n))lisaaN(K[k].l,b,null,k);
 const f=b.s=="fi"?"fi":"ulk";
 if("skmtphal".includes(b.n[0])&&!/^the /i.test(b.p)){const l="uudet-kirjain-"+f;if(!L(l).al.get(b.n)){const kid=`uudet-${f}-biisi-${b.n[0]}`;lis(l,{n:b.p,sijalle:sija(kid,b.s=="fi"?lerp(b.rank,300000,40,90000,300):lerp(b.rank,970000,60,560000,500))});(laskuri[l]??=[]).push(b.p)}}
 if(b.p.split(/\s+/).length===2&&b.n.split(" ").length===2)lisaaN("uudet-kaksisanaa-"+f,b,null,"uudet-kaksisanaa-"+f);
 if(b.c.length===2&&b.rank>(b.s=="fi"?120000:700000)){const v=L("hitit-biisit").al.get(b.n);if(v&&nn(v.nimi)===b.n&&!v.tagit.includes("duetto")){const o=J.lisaa["hitit-biisit"].find(x=>nn(x.n)===b.n);if(o)o.t.push("duetto");else lis("hitit-biisit",{n:v.nimi,t:["duetto"]});(laskuri.duetto??=[]).push(b.p)}
  else if(!v){const o=J.lisaa["hitit-biisit"].find(x=>nn(x.n)===b.n);if(o)o.t.push("duetto")}}
}
for(const[k,v] of Object.entries(laskuri))console.log("·",k,v.length,v.slice(0,14).join("; "));
// 3. käsin
for(const [l,xs] of Object.entries(JSON.parse(fs.readFileSync("kasin.json")))){ if(l==="alias"){for(const[li,o] of Object.entries(xs))for(const[n,a] of Object.entries(o)){const r=L(li).al.get(nn(n));if(!r){console.log("ALIAS PUUTTUU",li,n);continue}((J.alias[li]??={})[r.nimi]??=[]).push(...a)}}
 else for(const x of xs){const v=L(l).al.get(nn(x.n));if(v&&nn(v.nimi)===nn(x.n)&&(x.t||[]).every(t=>v.tagit.split(" ").includes(t))&&!x.a){console.log("jo",l,x.n);continue}lis(l,x)}}
// 4. järjestys
const uusiN=new Map();for(const[l,xs] of Object.entries(J.lisaa))uusiN.set(l,new Map(xs.map(x=>[nn(x.n),x])));
let out="";for(const r of fs.readFileSync("karjet.txt","utf8").split("\n")){const m=r.match(/^([a-z0-9-]+): (.*)/);if(!m)continue;const kid=m[1],k=K[kid],Q=q(kid);const cur=new Map(Q.map((x,i)=>[nn(x.nimi),i]));
 const key=new Map();const POIS=/^(Girugamesh|Winny Puhh|Dimmu Borgir)$/;Q.slice(0,160).forEach((x,i)=>POIS.test(x.nimi)||key.set(nn(x.nimi),[i,x.nimi]));
 const alku=[0,22,60];let viim=0;m[2].split("|").forEach((os,ti)=>os.split(";").map(x=>x.trim()).filter(Boolean).forEach((n,i)=>{const a=L(k.l).al.get(nn(n));let nm=a&&H.taytyy(a,k.e)?a.nimi:null;const u=uusiN.get(k.l)?.get(nn(n));if(!nm&&u)nm=u.n;if(!nm){console.log("ei järj",kid,n);return}
  const c=cur.get(nn(nm))??99999;const t=alku[ti]+i*(ti?1.5:1)+0.4;const kk=Math.min(c,t);key.set(nn(nm),[kk,nm]);viim=Math.max(viim,kk)}));
 out+=`${kid}: ${[...key.values()].filter(x=>x[0]<=viim).sort((a,b)=>a[0]-b[0]).map(x=>x[1]).join("; ")}\n`}
fs.writeFileSync(U+"kerays/x3-nuoret-jarjestys.txt",out);
fs.writeFileSync(U+"data/korjaukset/x3-nuoret.json",JSON.stringify(J,null,1));
console.log(Object.fromEntries(Object.entries(J.lisaa).map(([a,b])=>[a,b.length])),Object.fromEntries(Object.entries(J.alias).map(([a,b])=>[a,Object.keys(b).length])));
