import fs from "node:fs"; import {pathToFileURL} from "node:url";
const R="/home/user/SongSpot-Suomi/"; const H=await import(pathToFileURL(R+"palvelin/harvinainen.js"));
const D=R+"scripts/harvinainen/valimuisti/peli2/"; const c=new Map();
const lue=p=>{if(c.has(p))return c.get(p);const x=fs.existsSync(D+p)?JSON.parse(fs.readFileSync(D+p)):[];c.set(p,x);return x};
const {kysymykset,jaetut}=lue("kysymykset.json");const K=Object.fromEntries(kysymykset.map(k=>[k.id,k]));
const raja=Number(process.argv[3]||60);
for(const l of fs.readFileSync(process.argv[2],"utf8").split("\n")){const m=l.match(/^([a-z0-9-]+): (.*)/);if(!m)continue;const k=K[m[1]];if(!k){console.log("??",m[1]);continue}
 const ei=[],es=[],tul=[],pi=[];
 for(const t of new Set(m[2].split(";").map(x=>x.trim()).filter(Boolean))){const n=H.normalize(t).replace(/^the /,"");
 let r=H.palanRivit(lue(H.listaTiedosto(k.l,jaetut,n)),k.l,jaetut,n);
 const o=H.tunnetumpi(H.tunnista(r,t,k.e,{...H.tunnistustapa(k),jaettu:Boolean(jaetut[k.l])}),jaetut[k.l]&&lue(H.tuttujenTiedosto(k.l,jaetut)),t,k.e,H.tunnistustapa(k));
 if(!o)ei.push(t);else if(!o.sopii)es.push(`${t}(${o.rivi.nimi})`);else{const p=H.pisteet(H.harvinaisuus(k,o.rivi.pop));if(H.normalize(o.rivi.nimi).replace(/^the /,"")!==n)tul.push(`${t}→${o.rivi.nimi} ${p}`);else if(p>raja)pi.push(`${t} ${p}`)}}
 console.log(`## ${k.id} n=${k.n}\nEI: ${ei.join("; ")}\nEISOVI: ${es.join("; ")}\nTULK: ${tul.join("; ")}\nPIST: ${pi.join("; ")}`)}
