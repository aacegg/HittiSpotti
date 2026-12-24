import fs from "node:fs"; import * as H from "/home/user/SongSpot-Suomi/palvelin/harvinainen.js";
const D=(process.env.PELI||"/tmp/claude-0/-home-user-SongSpot-Suomi/96556ecd-0c1a-595e-80ac-8d4708c2d4f5/scratchpad/base/"); const {kysymykset,jaetut}=JSON.parse(fs.readFileSync(D+"kysymykset.json"));
const P=[],A=[];
for(const l of new Set(kysymykset.map(k=>k.l))){const r=jaetut[l]?fs.readdirSync(D+l).flatMap(f=>JSON.parse(fs.readFileSync(D+l+"/"+f))):JSON.parse(fs.readFileSync(D+l+".json"));
 const v=new Map(),oma=new Map(),al=new Set();for(const x of r){v.set(x[1],x);al.add(x[0]);const n=H.normalize(x[2]).replace(/^the /,"");if(n===x[0])oma.set(n,x)}
 const s=[...v.values()].map(x=>x[3]).sort((a,b)=>b-a);const sija=p=>{let a=0,b=s.length;while(a<b){const c=(a+b)>>1;if(s[c]>p)a=c+1;else b=c}return a+1};
 for(const x of r){const o=oma.get(x[0]);if(o&&o[1]!==x[1]&&x[3]>4*o[3]&&sija(x[3])<=Math.max(60,Math.min(400,v.size*0.05)))P.push([l,o[2],x[2],sija(o[3]),sija(x[3])])}
 for(const x of v.values()){const n=H.normalize(x[2]);const m=n.match(/^an? (.{4,})$/);if(m&&sija(x[3])<3000&&!al.has(m[1]))A.push([l,x[2],m[1]])}}
fs.writeFileSync("dup.json",JSON.stringify(P));fs.writeFileSync("aalias.json",JSON.stringify(A));console.log(P.length,A.length,A.slice(0,40).map(x=>x[2]).join("; "));
