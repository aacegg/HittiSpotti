import fs from "node:fs";
import * as H from "/home/user/SongSpot-Suomi/palvelin/harvinainen.js";
const D=(process.env.PELI||"/tmp/claude-0/-home-user-SongSpot-Suomi/96556ecd-0c1a-595e-80ac-8d4708c2d4f5/scratchpad/base/");
const m=new Map(); const lue=p=>{if(!m.has(p))m.set(p,fs.existsSync(D+p)?JSON.parse(fs.readFileSync(D+p,"utf8")):[]);return m.get(p)};
const {kysymykset,jaetut}=lue("kysymykset.json"); const K=Object.fromEntries(kysymykset.map(k=>[k.id,k]));
const raja=Number(process.argv[3]||80); let n=0,q=0,bad=0,sovi=0;
for(const r of fs.readFileSync(process.argv[2],"utf8").split("\n")){ if(!r.trim()||r[0]=="#")continue;
 const i=r.indexOf(":"); const id=r.slice(0,i).trim(); const k=K[id]; if(!k){console.log("?? "+id);continue} q++;
 const o1=[],o2=[],o3=[],o4=[];
 for(const t of r.slice(i+1).split(";").map(x=>x.trim()).filter(Boolean)){ n++;
  const nn=H.normalize(t).replace(/^the /,""); const o=H.tunnista(H.palanRivit(lue(H.listaTiedosto(k.l,jaetut,nn)),k.l,jaetut,nn),t,k.e,H.tunnistustapa(k));
  if(!o){o1.push(t);bad++;continue} if(!o.sopii){o2.push(`${t}(${o.rivi.nimi})`);sovi++;continue}
  const p=H.pisteet(H.harvinaisuus(k,o.rivi.pop)); const on=H.normalize(o.rivi.nimi).replace(/^the /,"");
  if(on!==nn&&!(o.tapa==="suora"&&on.replace(/ /g,"")===nn.replace(/ /g,"")))o3.push(`${t}>${o.rivi.nimi}${o.tapa==="suora"?"":"~"}${p>raja?" "+p:""}`);
  else if(p>raja)o4.push(`${t} ${p}`); }
 if(o1.length+o2.length+o3.length+o4.length)console.log(`## ${id}`+(o1.length?`\n EI: ${o1.join("; ")}`:"")+(o2.length?`\n SOVI: ${o2.join("; ")}`:"")+(o3.length?`\n ERI: ${o3.join("; ")}`:"")+(o4.length?`\n P: ${o4.join("; ")}`:""));
}
console.log(`kysymyksiä ${q}, vastauksia ${n}, ei löydy ${bad}, ei sovi ${sovi}`);
