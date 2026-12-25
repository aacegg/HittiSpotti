// Tekee yh3-pisteet-jarjestys.txt:n rivit: nykyinen järjestys säilyy, väärässä kohdassa olevat tutut nostetaan oikealle korkeudelle.
//   node kerays/yh3-rivit.mjs      (käsin tehdyt rivit: yh3-pisteet-kasin.txt, alas laskettavat: rivi "alas <kysymys>: a; b")
import fs from "node:fs";
import * as Y from "./yh3-pisteet.mjs";
const T = new URL(".", import.meta.url).pathname, litu = (s) => Y.nrm(s);
const kasin = new Map(), alas = new Map(), nosta = new Map();
for (const r of fs.existsSync(T + "yh3-pisteet-kasin.txt") ? fs.readFileSync(T + "yh3-pisteet-kasin.txt", "utf8").split("\n") : []) {
  const m = /^(alas |nosta )?(\S+): (.*)$/.exec(r); if (!m) continue;
  const n = m[3].split(";").map((x) => x.trim()).filter(Boolean);
  if (m[1] === "alas ") alas.set(m[2], new Set(n.map(litu))); else if (m[1]) nosta.set(m[2], n); else kasin.set(m[2], n);
}
const K = Y.kysymykset, tila = new Map(), G = new Map();
for (const k of K) { const t = Y.kelpaavat(k); if (!t.length) continue; tila.set(k.id, t);
  if (Y.ROOLI.test(k.id) || t.length < 8) continue;
  const jar = [...Y.sopivat(k)].sort((a, b) => b.pop - a.pop), s = new Map(jar.map((r, i) => [r.id, i + 1]));
  for (const { x, r } of t) { const a = x.laji.slice(0, 5) + litu(x.nimi) + "|" + x.artisti; if (!G.has(a)) G.set(a, []); G.get(a).push(s.get(r.id) / (t.length + 10)); } }
const g = (x) => { const v = (G.get(x.laji.slice(0, 5) + litu(x.nimi) + "|" + x.artisti) || [1]).sort((a, b) => a - b); return v[Math.floor(v.length / 2)] * (x.top ? 0.3 : 1); };
const NIMET = new Set(Object.values(Y.TUTUT).flat().map((x) => litu(x.nimi)));
const rivit = [];
const aja = (k, nimet) => { // sama jako kuin t4-artistit.py
  const on = new Set(nimet.map((r) => r.id)), vanhat = [...Y.sopivat(k)].sort((a, b) => b.pop - a.pop), luvut = vanhat.map((r) => r.pop), uudet = [...luvut];
  for (let i = nimet.length - 1; i >= 0; i--) uudet[i] = Math.max(luvut[i], (uudet[i + 1] || 0) * 1.0005);
  [...nimet, ...vanhat.filter((r) => !on.has(r.id))].forEach((r, i) => { r.pop = uudet[i]; });
  rivit.push(`${k.id}: ${nimet.map((r) => r.nimi).join("; ")}`);
};
const jono = K.filter((k) => (tila.has(k.id) || kasin.has(k.id) || alas.has(k.id) || nosta.has(k.id))).sort((a, b) => b.n - a.n);
// Toinen ja kolmas kierros: saman listan pienemmät kysymykset ovat voineet sotkea laajemman, joten vain rikkoutuneet uudelleen.
for (let kierros = 0; kierros < 3; kierros++) for (const k of jono) {
  if (kierros && (!tila.has(k.id) || !Y.arvioi(k).vaara.length || nosta.has(k.id) || alas.has(k.id))) continue;
  if (kasin.has(k.id)) { const n = [], on = new Set(); for (const x of kasin.get(k.id)) { const r = Y.hae(k, x); if (!r) console.log("EI:", k.id, x); else if (!on.has(r.id)) { on.add(r.id); n.push(r); } } aja(k, n); continue; }
  const al = alas.get(k.id) || new Set(), no = (nosta.get(k.id) || []).map((n) => { const r = Y.hae(k, n); if (!r) console.log("EI:", k.id, n); return r; }).filter(Boolean);
  const rooli = Y.ROOLI.test(k.id); if (rooli && !al.size && !no.length) continue;
  const t = rooli ? [] : (tila.get(k.id) || []), m = t.length, nTop = t.filter((y) => y.x.top).length, laaja = m > 80;
  const jar = [...Y.sopivat(k)].sort((a, b) => b.pop - a.pop).filter((r) => !al.has(litu(r.nimi))), s = new Map(jar.map((r, i) => [r.id, i + 1])), tut = new Map(t.map((y) => [y.r.id, y.x]));
  const vt = t.filter((y) => y.x.top && s.get(y.r.id) > 1.2 * nTop + 4 && s.get(y.r.id) > 11).sort((a, b) => g(a.x) - g(b.x));
  const vv = t.filter((y) => !y.x.top && s.get(y.r.id) > 1.6 * m + 8 && s.get(y.r.id) > 25).sort((a, b) => g(a.x) - g(b.x));
  if (!vt.length && !vv.length && !al.size && !no.length) continue;
  const pist = new Map(), W = Math.min(320, Math.max(45, Math.round(m * 1.35 + 10)));
  jar.slice(0, W).forEach((r, i) => pist.set(r.id, (i + 1) * (laaja && i >= 12 && !tut.has(r.id) && !NIMET.has(litu(r.nimi)) ? 1.6 : 1)));
  const lev = (v, lo, hi) => v.forEach((y, i) => pist.set(y.r.id, lo + (hi - lo) * (i + 0.5) / v.length + 0.01));
  lev(vt, 0.4 * nTop + 4, 1.05 * nTop + 5); lev(vv, Math.max(14, nTop + 6, 0.4 * m + 6), Math.max(32, 1.35 * m + 10));
  no.forEach((r, i) => pist.set(r.id, Math.min(pist.get(r.id) ?? 1e9, 6 + 1.7 * i)));
  const by = new Map(jar.map((r) => [r.id, r]));
  aja(k, [...pist].sort((a, b) => a[1] - b[1]).map(([i]) => by.get(i)).filter((r) => !r.nimi.includes(";")).slice(0, W));
}
// hitit-biisit-listan vuosikymmentagit syntyvät vasta tee_peli.py:ssä, joten t4-artistit.py ei voi ajaa niitä rivejä:
// ne menevät omaan tiedostoonsa ja sieltä JSONin suosio-kenttään (yh3-kirjoitusasut.mjs).
const HIT = new Set(K.filter((k) => k.l === "hitit-biisit").map((k) => k.id)), hit = (r) => HIT.has(r.slice(0, r.indexOf(":")));
fs.writeFileSync(T + "yh3-hitit-rivit.txt", rivit.filter(hit).join("\n") + "\n");
fs.writeFileSync(T + "yh3-pisteet-jarjestys.txt", rivit.filter((r) => !hit(r)).join("\n") + "\n");
console.log("rivejä", rivit.length);
