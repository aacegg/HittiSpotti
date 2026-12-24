import fs from "node:fs"; import {pathToFileURL} from "node:url";
const R="/home/user/SongSpot-Suomi/"; const H=await import(pathToFileURL(R+"palvelin/harvinainen.js"));
const D=R+"scripts/harvinainen/valimuisti/peli2/";
const rivit=l=>{const o=new Map();const fl=fs.existsSync(D+l)?fs.readdirSync(D+l).map(f=>l+"/"+f):[l+".json"];for(const f of fl)for(const r of JSON.parse(fs.readFileSync(D+f)))o.set(r[0],r);return o};
const hit=rivit("hitit-biisit"),rap=rivit("perinne-fi-rap"),ur=rivit("ulkom-rapbiisi"),up=rivit("ulkom-popbiisi"),ue=rivit("ulkom-tanssibiisi");
const top=JSON.parse(fs.readFileSync("top.json")); const nn=t=>H.normalize(t).replace(/^the /,"");
const puhd=t=>t.replace(/\s*[\(\[](feat|ft|with|prod|from|vain el|sped|slowed|remix|radio|single|bonus|explicit|album|live|acoustic|clean|deluxe).*$/i,"").replace(/\s+-\s+.*(version|remix|edit|mix|live).*$/i,"").trim();
const out=[];const nah=new Set();
for(const [k,ts] of Object.entries(top)){const [s,a]=k.split("|");for(const [t,ts2,rank,id,c,main] of ts){
 if(/vain elämää|remix|sped|slowed|live|acoustic|instrumental|karaoke|a cappella|mixed|version|edit/i.test(t))continue;
 const p=puhd(t),n=nn(p);const min=s=="fi"?90000:600000; if(rank<min||!n)continue;
 const r=hit.get(n)||hit.get(nn(ts2)); const tag=s=="fi"?/suomi-20[12]0/:/ulko-20[12]0/;
 const ok=r&&tag.test(r[4]); if(ok)continue; if(nah.has(s+n))continue;nah.add(s+n);
 out.push({s,a,main,t:p,rank,id,on:r?r[4]:"",c})}}
fs.writeFileSync("puu.json",JSON.stringify(out));
console.log(out.length,out.filter(x=>x.s=="fi").length);
