// Kokoaa epäonnistuneista asuista aliakset kaikille listoille, joilla vastaus on, ja kirjoittaa JSONin.
// node koosta.mjs
import fs from "node:fs";
import { H, kysymykset, rivit, aja, tyhjenna } from "./lib.mjs";
const JUURI = new URL("../../", import.meta.url).pathname;
const n0 = (s) => H.normalize(s).replace(/^the /, "");
const lataa = (f) => (fs.existsSync(f) ? fs.readFileSync(f, "utf8").split("\n").filter((x) => x.trim() && x[0] !== "#") : []);
const POIS = new Set(lataa("pois.txt").flatMap((r) => r.split(";")).map((x) => n0(x)).filter(Boolean));
const KUVAILU = /(tyyppi|bändi|bandi|laulaja|kitaristi|rumpali|miehet|ukot|dj|viisut|yhtye|räppäri|duo|biisi)$/i;
const lahde = new Map(), pari = new Set();         // biisin nimi -> fi / ulk; artisti+biisi-asut
const FI_LISTA = /^biisit-(?!abba|queen|the-beatles)|^perinne-(iskelma|fi-|biisit-fi|tangot)|^uudet-.*-fi$|^s8-biisi-fi|^suomi-ykk|^kisat-vainelamaa|^tapahtumat-(emma|umk)-biisit/;
const ULK_LISTA = /^ulkom-|^perinne-(ulk|biisit-ulk)|^uudet-.*-ulk$|^s8-biisi-ulk|^bm-|^tutut-|^biisit-(abba|queen|the-beatles)|^klassinen-oscar/;
const FI_NIMET = new Set(lataa("b-fi.txt").map((r) => r.split("|")[0].trim()));
const haluttu = { a: new Map(), b: new Map() };   // nimi -> Set(asu)
for (const f of fs.readdirSync(".").filter((f) => /^(a-|b-|asut-).*\.txt$/.test(f))) {
  let laji = f[0] === "b" ? "b" : "a";
  if (f === "b-fi.txt") continue;                 // korvattu asut-tiedostoilla
  for (const r of lataa(f)) {
    if (r.startsWith("@")) { laji = r[1]; continue; }
    const o = r.split("|"), nimi = o[0].trim();
    const s = haluttu[laji].get(nimi) || haluttu[laji].set(nimi, new Set()).get(nimi);
    for (const a of o.at(-1).split(";").map((x) => x.trim()).filter(Boolean)) {
      const v = n0(a);
      if (!v || v === n0(nimi) || POIS.has(v)) continue;
      if (KUVAILU.test(a) && (laji === "b" || !(v.split(" ").length === 2 && n0(nimi).length <= 7 && v.startsWith(n0(nimi) + " ")))) continue;
      s.add(v);
      if (laji === "b") { const y = /^asut-0/.test(f) || (f === "asut-30.txt" && FI_NIMET.has(nimi)) ? "fi" : "ulk"; lahde.set(nimi, lahde.has(nimi) && lahde.get(nimi) !== y ? "?" : y); if (f === "asut-30.txt") pari.add(nimi + "|" + v); }
    }
  }
}
// Mitkä listat ovat artistilistoja ja mitkä biisilistoja: tutkitaan kysymyksen tekstistä ja tunnetuista nimistä.
const BIISI = /biisi|laulu(?!ja)|kappale|hitti|iskelmä|valssi|tango(?!kunin)|polkka|ykkössingle|humppa|virsi|tanssi/i;
const EI = /^(sanat|sanat2|[rs]8-sana|arki|lajit|soittimet|paikat|teema-virsi|levyt|kisat-(keikka|areena|musiikki|ammatti|tallenne|festarit|k-sana|masked)|tapahtumat-(festarit|levy|musikaalit)|euroviisut-maat|laulut-elo-(disney|musikaali|bond)$)/;
const listat = [...new Set(kysymykset.map((k) => k.l))];
const tyyppi = (l) => { const k = kysymykset.filter((k) => k.l === l); if (/^(biisit|bm|tutut|laulut|nimet|nimet2|hitit|uudet-(kirjain|kaksi|vanha|laulukisa|kieli)|perinne-(iskelma|fi-|biisit|ulk|tangot)|ulkom-(?!superbowl|rockhall|kuolleet)|teema-|tilanne-|[rs]8-(biisi|joululaulu|lastenlaulu)|klassinen-oscar|kisat-vainelamaa|euroviisut-kappaleet|tapahtumat-(emma|umk)-biisit|suomi-ykkos)/.test(l)) return "b"; if (EI.test(l)) return ""; return "a"; };
const SALLI = new Set(lataa("salli.txt").flatMap((r) => r.split(";")).map((x) => n0(x)));
// Toisen tunnetun vastauksen nimi jollain samanlajisella listalla (4000 tunnetuinta): ei aliakseksi.
{ const N = "nimet.json"; let t = fs.existsSync(N) ? JSON.parse(fs.readFileSync(N)) : null;
  if (!t) { t = { a: {}, b: {} }; for (const l of listat) { const y = tyyppi(l); if (!y) continue; tyhjenna(); const m = new Map(); for (const r of rivit(l)) if (r[0] === n0(r[2])) m.set(r[1], r);
      [...m.values()].sort((x, z) => z[3] - x[3]).slice(0, 4000).forEach((r) => { t[y][r[0]] = 1; }); } fs.writeFileSync(N, JSON.stringify(t)); }
  for (const y of ["a", "b"]) for (const [, s] of haluttu[y]) for (const v of [...s]) if (t[y][v] && !SALLI.has(v)) s.delete(v); }
// Esikarsinta: asu, jonka peli tunnistaa jo tunnetuimmalla listalla, ei tarvitse aliasta.
const PAA = { a: ["suomalaiset", "ulkomaiset"], b: ["perinne-biisit-fi", "perinne-biisit-ulk", "uudet-kirjain-ulk", "ulkom-popbiisi", "ulkom-rockbiisi", "ulkom-tanssibiisi", "ulkom-metallibiisi", "hitit-biisit"] };
const puuttuu = [], MUISTI = "karsinta.json", karsittu = fs.existsSync(MUISTI) ? JSON.parse(fs.readFileSync(MUISTI)) : {};
for (const laji of ["a", "b"]) {
  const paa = PAA[laji].map((l) => { const m = new Map(); for (const r of rivit(l)) if (r[0] === n0(r[2]) && !(m.get(r[0])?.[3] > r[3])) m.set(r[0], r); return { l, m, K: kysymykset.filter((k) => k.l === l) }; });
  for (const [nimi, asut] of haluttu[laji]) {
    const p = paa.filter((x) => laji === "a" || !((lahde.get(nimi) === "ulk" && FI_LISTA.test(x.l)) || (lahde.get(nimi) === "fi" && ULK_LISTA.test(x.l)))).map((x) => ({ ...x, r: x.m.get(n0(nimi)) })).filter((x) => x.r).map((x) => ({ ...x, k: x.K.find((k) => H.taytyy({ nimi: x.r[2], tagit: x.r[4] }, k.e)) })).filter((x) => x.k)[0];
    if (!p) { puuttuu.push(nimi); continue; }
    for (const v of [...asut]) { const av = laji + nimi + "|" + v; karsittu[av] ??= (() => { const o = aja(p.k, v); return o && o.sopii && o.rivi.id === p.r[1] ? 1 : 0; })(); if (karsittu[av]) asut.delete(v); }
  }
}
fs.writeFileSync(MUISTI, JSON.stringify(karsittu));
console.log("ei päälistalla:", puuttuu.join("; "), "| testattavia", [...haluttu.a.values(), ...haluttu.b.values()].reduce((s, x) => s + x.size, 0));
const HAITTA = "haitta.json", hm = fs.existsSync(HAITTA) ? JSON.parse(fs.readFileSync(HAITTA)) : {};
const alias = {}, hylatty = [], selitys = []; let n = 0;
for (const l of listat) {
  const laji = tyyppi(l); if (!laji) continue;
  tyhjenna(); const R = rivit(l), oma = new Map(), al = new Map(), nimet = new Map(), idt = new Map();
  for (const r of R) { const o = n0(r[2]); if (!oma.has(o) || oma.get(o)[3] < r[3]) oma.set(o, r); (al.get(r[0]) || al.set(r[0], []).get(r[0])).push(r); nimet.set(o, r); idt.set(r[1], r); }
  const jarj = [...idt.values()].sort((a, b) => b[3] - a[3]); const sija = new Map(jarj.map((r, i) => [r[1], i + 1]));
  const K = kysymykset.filter((k) => k.l === l);
  for (const [nimi, asut] of haluttu[laji]) {
    const r = oma.get(n0(nimi)); if (!r) continue;
    if (laji === "b" && ((lahde.get(nimi) === "ulk" && FI_LISTA.test(l)) || (lahde.get(nimi) === "fi" && ULK_LISTA.test(l)))) continue;
    // Biisi: listalla sama nimi voi olla eri biisi vain, jos se on hännillä; sellaista ei kosketa artistilistalla.
    const rv = { nimi: r[2], tagit: r[4] };
    const sopivat = K.filter((k) => H.taytyy(rv, k.e));
    for (const v of asut) {
      if (pari.has(nimi + "|" + v) && /^(biisit|bm|tutut)-/.test(l)) continue;
      const o = oma.get(v); if (o && o[1] !== r[1]) { hylatty.push(`${l}: ${v} on oma nimi (${o[2]} [${o[3]}]) <- ${nimi}`); continue; }
      const muut = (al.get(v) || []).filter((x) => x[1] !== r[1] && x[3] > r[3] / 50);
      if ((al.get(v) || []).some((x) => x[1] === r[1])) continue;
      if (muut.length) { hylatty.push(`${l}: ${v} on jo alias (${muut[0][2]} [${muut[0][3]}]) <- ${nimi}`); continue; }
      if (!sopivat.length) continue;
      // Haittaako muita: kysymys, johon tämä ei sovi, mutta toinen tunnettu löytyi samalla tekstillä.
      const ha = `${l}|${r[1]}|${v}`;
      hm[ha] ??= (() => { const x = K.filter((k) => !sopivat.includes(k)).slice(0, 3).map((k) => aja(k, v)).find((x) => x && x.sopii && x.rivi.id !== r[1] && sija.get(x.rivi.id) <= 1500); return x ? x.rivi.nimi : ""; })();
      const haitta = hm[ha];
      if (haitta) { hylatty.push(`${l}: ${v} tarkoittaa toisessa kysymyksessä ${haitta} <- ${nimi}`); continue; }
      ((alias[l] ??= {})[r[2]] ??= []).push(v); n++;
    }
  }
}
const ulos = JUURI + "data/korjaukset/yl6-kirjoitusasut.json";
fs.writeFileSync(ulos + ".uusi", JSON.stringify({ alias }, null, 1)); JSON.parse(fs.readFileSync(ulos + ".uusi")); fs.renameSync(ulos + ".uusi", ulos);
fs.writeFileSync(HAITTA, JSON.stringify(hm));
fs.writeFileSync("hylatyt.log", hylatty.join("\n"));
const eri = new Set(Object.values(alias).flatMap((o) => Object.entries(o).flatMap(([k, v]) => v.map((x) => k + "|" + x))));
fs.writeFileSync("eri.log", [...eri].sort().join("\n"));
console.log(`listoja ${Object.keys(alias).length}, rivejä ${n}, eri aliaksia ${eri.size}, vastauksia ${new Set([...eri].map((x) => x.split("|")[0])).size}, hylättyjä ${hylatty.length}`);
