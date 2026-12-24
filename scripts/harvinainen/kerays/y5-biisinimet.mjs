// Lukee y5-biisinimet-rivit.txt ja kirjoittaa y5-biisinimet-jarjestys.txt ja data/korjaukset/y5-biisinimet.json.
// Rivit: "id: nimi; +nimi|alias; ..." (järjestys; + = lisää, jos puuttuu) ja "id! nimi; ..." (pois).
import fs from "node:fs";
import * as H from "../../../palvelin/harvinainen.js";
const D = new URL("../valimuisti/peli2/", import.meta.url).pathname;
const lue = (p) => (fs.existsSync(D + p) ? JSON.parse(fs.readFileSync(D + p, "utf8")) : []);
const { kysymykset, jaetut } = lue("kysymykset.json");
const K = Object.fromEntries(kysymykset.map((k) => [k.id, k])), M = {};
const rivit = (l) => (M[l] ??= jaetut[l] ? fs.readdirSync(D + l).flatMap((f) => lue(`${l}/${f}`)) : lue(`${l}.json`));
const nrm = (t) => H.normalize(t).replace(/^the /, "");
// Muiden biisilistojen nimet: jos puuttuva nimi on oikea biisi jollain toisella listalla, se lisätään.
const muualla = new Map();
for (const l of new Set(kysymykset.filter((k) => /biisi|hitit/.test(k.l) && !/^paikat/.test(k.l)).map((k) => k.l))) for (const r of rivit(l)) if (nrm(r[2]) === r[0]) muualla.set(r[0], r[2]);
const J = { lisaa: {}, pois: {}, tagi_pois: {} }, ulos = [], nayta = process.argv[2] && new RegExp(process.argv[2]);
const tiedosto = new URL("y5-biisinimet-rivit.txt", import.meta.url);
for (const rivi of fs.readFileSync(tiedosto, "utf8").split("\n")) {
  const m = /^([a-z0-9-]+)([:!]) (.*)$/.exec(rivi); if (!m) { if (rivi.trim()) console.log("RIVI?", rivi.slice(0, 60)); continue; }
  const k = K[m[1]]; if (!k) { console.log("KYSYMYS?", m[1]); continue; }
  const l = k.l, tagit = (k.e.t || []).map((x) => x[0]), al = new Map();
  for (const r of rivit(l)) { const v = al.get(r[0]); const o = nrm(r[2]) === r[0], vo = v && nrm(v[2]) === v[0]; if (!v || (o === vo ? r[3] > v[3] : o)) al.set(r[0], r); }
  const nimet = m[3].split(";").map((x) => x.trim()).filter(Boolean), log = [];
  if (m[2] === "!") {
    const re = nimet.filter((n) => /^\/.*\/$/.test(n)).map((n) => new RegExp(n.slice(1, -1), "i"));
    const osuu = re.length ? [...new Set([...al.values()].filter((r) => H.taytyy({ nimi: r[2], pop: r[3], tagit: r[4] }, k.e) && re.some((x) => x.test(r[2]))).map((r) => r[2]))] : [];
    if (osuu.length) log.push("pois " + osuu.length);
    for (const n of nimet.filter((n) => !/^\/.*\/$/.test(n)).concat(osuu)) { const r = al.get(nrm(n)); if (!r) { log.push("POIS? " + n); continue; }
      if (tagit.length) ((J.tagi_pois[l] ??= {})[r[2]] ??= []).push(...tagit); else (J.pois[l] ??= []).push(r[2]); }
  } else {
    const kaikki = [...new Map(rivit(l).map((r) => [r[1], r])).values()].sort((a, b) => b[3] - a[3]);
    const omat = kaikki.filter((r) => H.taytyy({ nimi: r[2], pop: r[3], tagit: r[4] }, k.e));
    const jono = [], nahty = new Set();
    nimet.forEach((x, i) => {
      let varma = x.startsWith("+"); const [n0, ...a] = x.replace(/^\+/, "").split("|"); let n = n0; let r = al.get(nrm(n)); if (r && nrm(r[2]) !== nrm(n) && !H.taytyy({ nimi: r[2], pop: r[3], tagit: r[4] }, k.e)) r = null; let nimi = r?.[2] ?? n;
      const sopii = r && H.taytyy({ nimi: r[2], pop: r[3], tagit: r[4] }, k.e);
      if (r && !sopii && k.e.a) { log.push("EI KIRJAIN " + n); return; }
      if (!r && !a.length) { // sama laulu pidemmällä nimellä?
        const s = omat.find((q) => nrm(q[2]).startsWith(nrm(n) + " ") && / \(| - /.test(q[2].slice(n.length - 1, n.length + 3))); if (s) log.push(`${n} ~ ${s[2]}`); }
      if (!r && !varma && muualla.has(nrm(n))) { nimi = n = muualla.get(nrm(n)); varma = true; }
      if (!r && !varma) { log.push("PUUTTUU " + n); return; }
      if (nahty.has(nrm(nimi))) return; nahty.add(nrm(nimi)); jono.push(nimi);
      if (sopii) { const v = omat.indexOf(r); if (v > 250 && nayta?.test(k.id)) log.push(`nousi ${nimi} ${v + 1}`); if (a.length) (J.lisaa[l] ??= []).push({ n: nimi, t: tagit, a }); return; }
      const paikka = omat[Math.min(i, omat.length - 1)];
      const u = { n: nimi, sijalle: kaikki.indexOf(paikka) + 1 }; if (tagit.length) u.t = tagit; if (a.length) u.a = a;
      (J.lisaa[l] ??= []).push(u); log.push((r ? "TAGI " : "UUSI ") + nimi);
    });
    ulos.push(`${k.id}: ${jono.join("; ")}`);
  }
  if (nayta?.test(k.id) && log.length) console.log(`${k.id}${m[2]} ${log.join(" | ")}`);
}
fs.writeFileSync(new URL("y5-biisinimet-jarjestys.txt", import.meta.url), ulos.join("\n") + "\n");
fs.writeFileSync(new URL("../data/korjaukset/y5-biisinimet.json", import.meta.url), JSON.stringify(J, null, 1));
console.log("rivejä", ulos.length, "lisäyksiä", Object.values(J.lisaa).flat().length, "pois", Object.values(J.pois).flat().length);
