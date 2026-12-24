// Nostaa tutut biisit: ya2-biisit-nousut.txt -> ya2-biisit-jarjestys.txt (rivi per kysymys, t4-artistit.py lukee).
// Rivi "kysymys[,kysymys] alku: nimi; nimi": nimet, jotka ovat nyt sijan "alku" alapuolella, lomitetaan siitä alkaen.
// Saman listan kysymykset vaikuttavat toisiinsa, joten jokainen rivi sovelletaan heti (sama laskutapa kuin
// t4-artistit.py:ssä) ja seuraava rivi lasketaan uudesta tilanteesta. Yleiset kysymykset tulevat viimeisinä.
import fs from "node:fs";
import * as H from "../../../palvelin/harvinainen.js";
const T = new URL("./", import.meta.url).pathname, D = T + "../valimuisti/peli2/";
const lue = (p) => (fs.existsSync(D + p) ? JSON.parse(fs.readFileSync(D + p, "utf8")) : []);
const { kysymykset, jaetut } = lue("kysymykset.json"), K = Object.fromEntries(kysymykset.map((k) => [k.id, k])), C = {};
const nrm = (s) => H.normalize(s).replace(/^the /, "");
const J = JSON.parse(fs.readFileSync(T + "../data/korjaukset/ya2-biisit.json", "utf8")), ulos = [];
function lista(l) {
  if (C[l]) return C[l];
  const m = new Map(), al = new Map();
  const R = (jaetut[l] ? fs.readdirSync(D + l).flatMap((f) => lue(`${l}/${f}`)) : lue(`${l}.json`)).sort((a, b) => a[3] - b[3]);
  for (const r of R) { let o = m.get(r[1]); if (!o) m.set(r[1], (o = { nimi: r[2], pop: r[3], tagit: String(r[4]) })); al.set(r[0], [...(al.get(r[0]) ?? []), o]); }
  const rivit = [...m.values()].sort((a, b) => b.pop - a.pop), nimella = new Map([...rivit].reverse().map((o) => [nrm(o.nimi), o]));
  for (const x of J.lisaa?.[l] ?? []) {
    let o = nimella.get(nrm(x.n));
    if (o) o.tagit = [...new Set([...o.tagit.split(" "), ...(x.t ?? [])])].join(" ");
    else { o = { nimi: x.n, pop: rivit[Math.min(x.sijalle ?? 1e9, rivit.length - 1)].pop, tagit: (x.t ?? []).join(" ") }; rivit.push(o); nimella.set(nrm(x.n), o); }
    for (const a of [x.n, ...(x.a ?? [])]) al.set(nrm(a), [...(al.get(nrm(a)) ?? []), o]);
  }
  return (C[l] = { rivit, nimella, al });
}
const sopii = (o, e) => H.taytyy({ alias: nrm(o.nimi), nimi: o.nimi, pop: o.pop, tagit: o.tagit }, e);
const YLEISET = ["perinne-fi-", "perinne-suomenkielinen", "perinne-suomibiisi", "euroviisut-kappale", "levyt-suomalainen", "levyt-ulkomainen", "levyt-albumi",
  "hitit-duetto", "hitit-suomi-listaykkonen", "hitit-usa-listaykkonen", "hitit-1960", "hitit-1970", "hitit-1980", "hitit-1990", "hitit-2000", "hitit-2010", "hitit-2020"];
const EKAT = ["levyt-yksisana", "levyt-numero", "levyt-metalli"];
const tyot = fs.readFileSync(T + "ya2-biisit-nousut.txt", "utf8").split("\n").flatMap((r) => {
  const m = r.match(/^([a-z0-9,-]+) (\d+): (.*)$/); return m ? m[1].split(",").map((q) => [q, Number(m[2]), m[3]]) : [];
});
// kokeillut vastaukset: jo ennestään kohtuullisen ylhäällä olevat tutut eivät saa pudota nostettujen alta
const TUTUT = {};
for (const r of fs.readFileSync(T + "ya2-biisit-vastaukset.txt", "utf8").split("\n")) {
  const i = r.indexOf(": "); if (i < 0 || r.startsWith("#")) continue;
  for (const q of r.slice(0, i).split(",")) (TUTUT[q.trim()] ??= []).push(...r.slice(i + 2).split(";").map((x) => x.trim()).filter(Boolean));
}
// yleinen kysymys saa myös alakysymystensä nostot (hitit-1980 <- hitit-suomi-1980, hitit-ulko-1980)
const paino = (q) => (YLEISET.includes(q) ? 2 + YLEISET.indexOf(q) : EKAT.includes(q) ? 0 : 1);
tyot.sort((a, b) => paino(a[0]) - paino(b[0]));
for (const [q, alku, teksti] of tyot) {
  const k = K[q]; if (!k) { console.log("EI KYSYMYSTÄ", q); continue; }
  const { rivit, nimella, al } = lista(k.l);
  const nyt = rivit.filter((o) => sopii(o, k.e)).sort((a, b) => b.pop - a.pop), sija = new Map(nyt.map((o, i) => [o, i])), ylos = [];
  for (const t of teksti.split(";").map((x) => x.trim()).filter(Boolean)) {
    const oma = nimella.get(nrm(t)), o = oma && sija.has(oma) ? oma : (al.get(nrm(t)) ?? []).filter((x) => sija.has(x)).sort((a, b) => b.pop - a.pop)[0];
    if (!o) console.log("puuttuu", q, "|", t); else if (sija.get(o) >= alku && !ylos.includes(o)) ylos.push(o);
  }
  const n0 = nyt.length, pieni = n0 < 600, katto = 250, suojaa = [], alkuun = pieni ? Math.min(alku, 12) : alku;
  for (const t of TUTUT[q] ?? []) {
    const o = nimella.has(nrm(t)) && sija.has(nimella.get(nrm(t))) ? nimella.get(nrm(t)) : (al.get(nrm(t)) ?? []).filter((x) => sija.has(x)).sort((x, y) => y.pop - x.pop)[0];
    if (o && sija.get(o) >= alkuun && (pieni || sija.get(o) < katto) && !suojaa.includes(o) && (pieni || !ylos.includes(o))) suojaa.push(o);
  }
  let nousee = [], suoja = suojaa;
  if (pieni) {
    // pieni lista (artistin biisit, euroviisut): vastaukset ovat tiedostossa tuttuusjärjestyksessä, sitä noudatetaan
    nousee = [...new Set([...suoja, ...ylos])]; suoja = [];
  } else {
    // iso lista: vuorotellen nostettava, suojattu tuttu (nykyjärjestyksessä) ja muu nykyinen; ylempänä jo olevaa ei pudoteta
    for (const o of ylos) if (sija.get(o) > alku + 2 * nousee.length) nousee.push(o); else suoja.push(o);
    suoja.sort((a, b) => b.pop - a.pop);
  }
  const nimetyt = new Set([...nousee, ...suoja]), muut = nyt.filter((o) => !nimetyt.has(o)), tulos = [];
  const karki = nyt.slice(0, alkuun); tulos.push(...karki); for (const o of karki) { const j = muut.indexOf(o); if (j >= 0) muut.splice(j, 1); }
  if (pieni) nousee.forEach((o, j) => { if (!karki.includes(o)) tulos.push(o); if (j % 3 === 2 && muut.length) tulos.push(muut.shift()); });
  else for (let i = 0; i < Math.max(nousee.length, suoja.length); i++) for (const x of [nousee, suoja, muut]) if (x === muut ? muut.length : i < x.length && !karki.includes(x[i])) tulos.push(x === muut ? muut.shift() : x[i]);
  ulos.push(`${q}: ${tulos.filter((o) => !o.nimi.includes(";") && nimella.get(nrm(o.nimi)) === o).map((o) => o.nimi).join("; ")}`);
  const s = new Set(tulos), jarj = [...tulos, ...nyt.filter((o) => !s.has(o))], luvut = nyt.map((o) => o.pop), u = [...luvut];
  for (let j = tulos.length - 1; j >= 0; j--) u[j] = Math.max(luvut[j], (u[j + 1] ?? 0) * 1.0005);
  jarj.forEach((o, j) => (o.pop = u[j]));
}
fs.writeFileSync(T + "ya2-biisit-jarjestys.txt", ulos.join("\n") + "\n");
console.log(ulos.length, "riviä");
