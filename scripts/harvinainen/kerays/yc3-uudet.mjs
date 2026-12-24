// yc3-uudet: kerays/yc3-uudet-rivit.txt -> yc3-uudet-jarjestys.txt ja data/korjaukset/yc3-uudet.json
//   node yc3-uudet.mjs [regex]     näyttää ongelmat (ei löydy, tulkitaan toiseksi), kirjoittaa aina kaiken
// Rivit: "id: nimi; nimi" tuttuusjärjestyksessä; "+Nimi|alias" = lisätään, jos puuttuu;
// "-id: nimi; nimi" = pois; "~id: nimi=alias,alias; ..." = aliakset
import fs from "node:fs";
import * as H from "../../../palvelin/harvinainen.js";
const T = new URL("./", import.meta.url).pathname, D = T + "../valimuisti/peli2/";
const C = {}, lue = (p) => C[p] ??= (fs.existsSync(D + p) ? JSON.parse(fs.readFileSync(D + p, "utf8")) : []);
const { kysymykset, jaetut } = lue("kysymykset.json"), K = Object.fromEntries(kysymykset.map((k) => [k.id, k]));
const nrm = (s) => H.normalize(s).replace(/^the /, "");
const suodin = process.argv[2] ? new RegExp(process.argv[2]) : null;
const J = { lisaa: {}, alias: {}, pois: {} }, ulos = [], L = {};
function lista(l) {
  if (L[l]) return L[l];
  const m = new Map(), al = new Map();
  for (const r of (jaetut[l] ? fs.readdirSync(D + l).flatMap((f) => lue(`${l}/${f}`)) : lue(`${l}.json`))) {
    let o = m.get(r[1]); if (!o) m.set(r[1], (o = { id: r[1], nimi: r[2], pop: r[3] })); 
    const a = al.get(r[0]); if (!a || a.pop < o.pop) al.set(r[0], o);
  }
  const nimella = new Map(); for (const o of [...m.values()].sort((a, b) => a.pop - b.pop)) nimella.set(nrm(o.nimi), o);
  return (L[l] = { m, al, nimella });
}
const tun = (k, t) => { const n = nrm(t); return H.tunnetumpi(H.tunnista(H.palanRivit(lue(H.listaTiedosto(k.l, jaetut, n)), k.l, jaetut, n), t, k.e, { ...H.tunnistustapa(k), jaettu: Boolean(jaetut[k.l]) }), jaetut[k.l] && lue(H.tuttujenTiedosto(k.l, jaetut)), t, k.e, H.tunnistustapa(k)); };
for (const r of fs.readFileSync(T + "yc3-uudet-rivit.txt", "utf8").split("\n")) {
  const m = r.match(/^([-~=]?)([a-z0-9-]+): (.*)$/); if (!m) continue;
  const q = "s8-" + m[2], k = K[q]; if (!k) { console.log("EI KYSYMYSTÄ", q); continue; }
  const { al, nimella, m: m0 } = lista(k.l), osat = m[3].split(";").map((x) => x.trim()).filter(Boolean), nayta = !suodin || suodin.test(m[2]);
  if (m[1] === "-") { for (const x of osat) { const o = [...m0.values()].find((y) => H.normalize(y.nimi) === H.normalize(x)); if (o) (J.pois[k.l] ??= []).push(o.nimi); else console.log("pois puuttuu", q, x); } continue; }
  if (m[1] === "~") { for (const x of osat) { const [n, a] = x.split("="), o = nimella.get(nrm(n)); if (o) ((J.alias[k.l] ??= {})[o.nimi] ??= []).push(...a.split(",").map((y) => y.trim())); else console.log("alias puuttuu", q, n); } continue; }
  if (m[1] === "=") { let oletus = 90; for (const x of osat) { const [, n, , a, sija] = x.match(/^([^|@]+)(\|([^@]+))?(?:@(\d+))?$/) ? [0, ...x.match(/^([^|@]+)(\|([^@]+))?(?:@(\d+))?$/).slice(1)] : []; if (!n) { console.log("huono", x); continue; }
    if (nimella.has(nrm(n))) { console.log("on jo", q, n); continue; } (J.lisaa[k.l] ??= []).push({ n: n.trim(), sijalle: Number(sija ?? oletus), ...(a ? { a: a.split("|") } : {}), t: [] }); } continue; }
  const ei = [], muu = [], kauas = [], nimet = [];
  for (const x0 of osat) {
    const uusi = x0.startsWith("+"), [x, ...alias] = x0.replace(/^\+|!$/g, "").split("|").map((y) => y.trim());
    const suora = nimella.get(nrm(x)) ?? al.get(nrm(x));
    if (uusi && !suora) { (J.lisaa[k.l] ??= []).push({ n: x, sijalle: nimet.length + 1, ...(alias.length ? { a: alias } : {}), t: [] }); nimet.push(x); continue; }
    if (alias.length && suora) ((J.alias[k.l] ??= {})[suora.nimi] ??= []).push(...alias);
    const o = tun(k, x), pp = o && H.pisteet(H.harvinaisuus(k, o.rivi.pop));
    if (!o || !o.sopii) { ei.push(x); continue; }
    if (o.tapa !== "suora") muu.push(`${x}→${o.rivi.nimi}`);
    const kirjain = /-(ulk|fi)-/.test(q);
    if (pp > 50 && nimet.length < 30) kauas.push(`${o.rivi.nimi.slice(0, 28)} ${pp}`);
    if (kirjain && !uusi && pp > 90 && nimet.length >= (/-fi-/.test(q) ? 45 : 60)) continue;
    if (!kirjain && !uusi && !x0.endsWith("!") && pp > (nimet.length >= 32 ? 65 : 80)) continue;
    if (o.tapa !== "suora" && !` ${nrm(o.rivi.nimi)} `.includes(` ${nrm(x)} `) && !x0.endsWith("!")) continue;
    const n = suora ? suora.nimi : o.rivi.nimi; if (!nimet.some((y) => nrm(y) === nrm(n))) nimet.push(n);
  }
  (globalThis.R ??= []).push([q, k.l, nimet]); // POIS suodatetaan lopuksi
  if (0) ulos.push(`${q}: ${nimet.filter((n) => !n.includes(";")).join("; ")}`);
  if (nayta) console.log(`${m[2]} (${nimet.length}) kaukana: ${kauas.join(", ")}${ei.length ? " | EI: " + ei.join("; ") : ""}${muu.length ? " | muu: " + muu.join("; ") : ""}`);
}
for (const [q, l, nimet] of globalThis.R) { const pois = new Set((J.pois[l] ?? []).map(H.normalize)); for (const n of nimet) if (pois.has(H.normalize(n))) console.log("rivillä mutta pois:", q, n); ulos.push(`${q}: ${nimet.filter((n) => !n.includes(";") && !pois.has(H.normalize(n))).join("; ")}`); }
for (const l in J.lisaa) { const m = new Map(); for (const x of J.lisaa[l]) { const a = nrm(x.n), y = m.get(a); if (!y) m.set(a, x); else { y.sijalle = Math.min(y.sijalle, x.sijalle); if (x.a) y.a = [...new Set([...(y.a ?? []), ...x.a])]; } } J.lisaa[l] = [...m.values()]; }
fs.writeFileSync(T + "../data/korjaukset/yc3-uudet.json", JSON.stringify(J, null, 1));
fs.writeFileSync(T + "yc3-uudet-jarjestys.txt", ulos.join("\n") + "\n");
