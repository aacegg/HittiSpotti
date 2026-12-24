// Tarkistaa y3-luonnoksen nimet: node y3-kirjaimet.mjs <luonnos> [ulos]. Alias muuttuu listan nimeksi; puuttuvat tulostetaan.
import fs from "node:fs";
import * as H from "../../../palvelin/harvinainen.js";
const D = new URL("../valimuisti/peli2/", import.meta.url).pathname;
const lue = (p) => (fs.existsSync(D + p) ? JSON.parse(fs.readFileSync(D + p, "utf8")) : []);
const { kysymykset, jaetut } = lue("kysymykset.json");
const K = Object.fromEntries(kysymykset.map((k) => [k.id, k]));
const muisti = {}, LISAA = JSON.parse(fs.readFileSync(new URL("../data/korjaukset/y3-kirjaimet.json", import.meta.url), "utf8")).lisaa;
const lista = (l) => (muisti[l] ??= (() => {
  const al = new Map(), nimet = new Map();
  for (const r of jaetut[l] ? fs.readdirSync(D + l).flatMap((f) => lue(`${l}/${f}`)) : lue(`${l}.json`)) {
    const o = { nimi: r[2], pop: r[3], tagit: r[4] };
    if (!al.has(r[0]) || al.get(r[0]).pop < o.pop) al.set(r[0], o);
    nimet.set(r[2], o);
  }
  for (const x of LISAA[l] || []) {
    const o = nimet.get(x.n) || { nimi: x.n, pop: 0, tagit: (x.t || []).join(" ") };
    nimet.set(o.nimi, o);
    al.set(H.normalize(x.n).replace(/^the /, ""), o);
  }
  return { al, nimet };
})());
const [, , luonnos, ulos] = process.argv;
const out = [], yht = new Map(); // sama kysymys useaan kertaan: jatko lisätään rivin loppuun
for (const r of fs.readFileSync(luonnos, "utf8").split("\n")) { const i = r.indexOf(":"); if (i > 0) yht.set(r.slice(0, i), (yht.get(r.slice(0, i)) || "") + r.slice(i + 1) + ";"); }
for (const rivi of [...yht].map(([a, b]) => `${a}: ${b}`)) {
  const m = rivi.match(/^([\w-]+):\s*(.+)$/);
  if (!m) continue;
  const k = K[m[1]];
  if (!k) { console.log("?? " + m[1]); continue; }
  const { al, nimet } = lista(k.l), ok = [], puuttuu = [], vaara = [], muut = [];
  for (const t of m[2].split(";").map((x) => x.trim()).filter(Boolean)) {
    const o = nimet.get(t) || al.get(H.normalize(t).replace(/^the /, ""));
    if (!o) puuttuu.push(t);
    else if (!H.taytyy(o, k.e)) vaara.push(`${t}=${o.nimi}[${o.tagit}]`);
    else { if (o.nimi !== t && H.normalize(o.nimi).replace(/^the /, "") !== H.normalize(t).replace(/^the /, "")) muut.push(`${t}=${o.nimi}`); if (!ok.includes(o.nimi)) ok.push(o.nimi); }
  }
  out.push(`${m[1]}: ${ok.join("; ")}`);
  console.log(`${m[1]} ${ok.length}` + (puuttuu.length ? ` PUUTTUU: ${puuttuu.join("; ")}` : "") + (vaara.length ? ` EI SOVI: ${vaara.join("; ")}` : "") + (muut.length ? ` ALIAS: ${muut.join("; ")}` : ""));
  const nyt = [...nimet.values()].filter((o) => H.taytyy(o, k.e)).sort((x, y) => y.pop - x.pop).slice(0, 45).map((o) => o.nimi).filter((n) => !ok.includes(n));
  console.log("   NYT KÄRJESSÄ, EI RIVILLÄ: " + nyt.join("; "));
}
if (ulos) fs.writeFileSync(ulos, out.join("\n") + "\n");
