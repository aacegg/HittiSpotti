import fs from "node:fs"; import * as H from "/home/user/SongSpot-Suomi/palvelin/harvinainen.js";
const D=(process.env.PELI||"/tmp/claude-0/-home-user-SongSpot-Suomi/96556ecd-0c1a-595e-80ac-8d4708c2d4f5/scratchpad/base/"); const m=new Map(); const lue=p=>{if(!m.has(p))m.set(p,fs.existsSync(D+p)?JSON.parse(fs.readFileSync(D+p,"utf8")):[]);return m.get(p)};
const {kysymykset,jaetut}=lue("kysymykset.json"); const K=Object.fromEntries(kysymykset.map(k=>[k.id,k]));
const pal=new Map(); const rivit=(l,n)=>{const p=jaetut[l]?H.pala(n):"";const a=l+"|"+p;if(!pal.has(a))pal.set(a,H.palanRivit(lue(H.listaTiedosto(l,jaetut,n)),l,jaetut,n));return pal.get(a)};
const kok=(k,t)=>{const n=H.normalize(t).replace(/^the /,"");const o=H.tunnista(rivit(k.l,n),t,k.e,H.tunnistustapa(k));return o&&o.sopii?{nimi:o.rivi.nimi,tapa:o.tapa,sija:Math.round(H.sija(k,o.rivi.pop)),p:H.pisteet(H.harvinaisuus(k,o.rivi.pop))}:null};
const LAULUL=/^(hitit-biisit|nimet2?-biisit|perinne-|ulkom-.*biisi|ulkom-espanj|ulkom-grammy|uudet-kirjain|uudet-kaksi|uudet-vanha)/;
const LQ=kysymykset.filter(k=>LAULUL.test(k.l)&&k.l!=="perinne-tangokuninkaalliset");
const FI=/^(perinne-(suomi|iskelma|tango|rap|pop|rock)|hitit-suomi-\d|biisit-(?!abba|queen|the-beatles)|euroviisut-kappale-finland|tapahtumat-umk-biisi)/, UL=/^(hitit-(ulko|1980|1990|2000|1960)|bm-|ulkom-|biisit-(abba|queen|the-beatles))/;
const FIQ=/^(perinne-(?!ulk|ruotsi)|hitit-suomi-\d|uudet-fi)/, ULQ=/^(perinne-(ulk|ruotsi)|hitit-ulko|ulkom-|uudet-ulk)/, KAIK=/^(hitit-(19|20)|hitit-(suomi|usa)-lista|hitit-duetto|nimet-)/;
const out=[];
for(const r of fs.readFileSync("/home/user/SongSpot-Suomi/scripts/harvinainen/kerays/s7-vastaukset.txt","utf8").split("\n")){const i=r.indexOf(":");if(i<0)continue;const q=r.slice(0,i);if(!K[q])continue;const ts=r.slice(i+1).split(";").map(x=>x.trim()).filter(Boolean);
 ts.forEach((t,ix)=>{const o=kok(K[q],t);if(!o)return;const laulu=LAULUL.test(K[q].l);out.push({q,l:K[q].l,t,ix,m:ts.length,...o,oma:1,laulu,n:K[q].n});
  if(o.tapa!=="suora")return; const fi=FI.test(q),ul=UL.test(q);if(!fi&&!ul)return;
  for(const k of LQ){if(k.id===q)continue;if(!(KAIK.test(k.id)||(fi&&FIQ.test(k.id))||(ul&&ULQ.test(k.id))))continue;const z=kok(k,t);if(z&&z.tapa==="suora"&&z.p>74)out.push({q:k.id,l:k.l,t,ix,m:ts.length,...z,oma:0,laulu:true,n:k.n})}})}
fs.writeFileSync("nosta.json",JSON.stringify(out));
console.log(out.length,out.filter(x=>x.oma).length,"oma>80:",out.filter(x=>x.oma&&x.p>80).length,"muut>80:",out.filter(x=>!x.oma&&x.p>80).length);
