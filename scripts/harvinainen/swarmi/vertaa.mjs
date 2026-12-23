// Mikä aiemmin kelvannut tuttu vastaus ei enää kelpaa, ja miltä uudet kärjet näyttävät.
import fs from "node:fs"; import * as H from "../../../palvelin/harvinainen.js";
const peli=(D)=>{const m=new Map();const lue=p=>{if(!m.has(p))m.set(p,fs.existsSync(D+p)?JSON.parse(fs.readFileSync(D+p,"utf8")):[]);return m.get(p)};const {kysymykset,jaetut}=lue("kysymykset.json");
 const kaikki=l=>jaetut[l]?fs.readdirSync(D+l).flatMap(f=>lue(`${l}/${f}`)):lue(`${l}.json`);
 return {K:new Map(kysymykset.map(k=>[k.id,k])),karki(k,n){const v=new Map();for(const r of kaikki(k.l))v.set(r[1],{nimi:r[2],pop:r[3],tagit:r[4]});return [...v.values()].filter(r=>H.taytyy(r,k.e)).sort((a,b)=>b.pop-a.pop).slice(0,n)},
 kelpaa(k,t){const n=H.normalize(t).replace(/^the /,"");const o=H.tunnista(H.palanRivit(lue(H.listaTiedosto(k.l,jaetut,n)),k.l,jaetut,n),t,k.e,H.tunnistustapa(k));return o&&o.sopii}}};
const A=peli(new URL("../valimuisti/peli/", import.meta.url).pathname),B=peli(new URL("../../../palvelin/harvinainen/", import.meta.url).pathname);
let n=0;const h=[];for(const [id,k] of A.K){const b=B.K.get(id);if(!b){h.push([id,"KYSYMYS POIS"]);continue}const x=A.karki(k,40).filter(r=>{n++;return !B.kelpaa(b,r.nimi)}).map(r=>r.nimi);if(x.length)h.push([id,x.join(", ")])}
console.log("vertailtu",n,"| kysymyksiä joissa menetyksiä",h.length);for(const [i,x] of h)console.log(i+": "+x.slice(0,260));
console.log("\nUUDET KÄRJET");for(const id of (process.argv[2]||"").split(",")){const k=B.K.get(id);if(k)console.log(id+": "+B.karki(k,16).map(r=>r.nimi).join(", "))}
