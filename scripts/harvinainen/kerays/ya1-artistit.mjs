// Artistikysymysten korjaukset: ya1-artistit.txt -> data/korjaukset/ya1-artistit.json ja ya1-artistit-jarjestys.txt
//   T kysymys-id: nimi|alias|alias+tagi; nimi   vastaus sopivaksi kysymykseen (puuttuvat tagit, tarvittaessa uusi nimi)
//   A lista: nimi=alias,alias; nimi=alias       alias
//   N kysymys-id@sija: nimi; nimi               tuttu nousee tälle sijalle (ei laske ketään, joka on jo ylempänä)
//   J kysymys-id: nimi; nimi                    kysymyksen kärki tässä järjestyksessä (muut perään)
//   P lista: nimi; nimi                          pois listalta
//   X lista tagi: nimi; nimi                     väärä tagi pois
// Lisäksi pelkkä sukunimi alias-nimeksi henkilöille, joita peli ei tunnista sukunimellä.
import fs from "node:fs";
import * as H from "../../../palvelin/harvinainen.js";
const T = new URL(".", import.meta.url).pathname, D = T + "../valimuisti/peli2/";
const M = new Map();
const lue = (p) => { if (!M.has(p)) M.set(p, fs.existsSync(D + p) ? JSON.parse(fs.readFileSync(D + p, "utf8")) : []); return M.get(p); };
const { kysymykset, jaetut } = lue("kysymykset.json");
const K = Object.fromEntries(kysymykset.map((k) => [k.id, k]));
const rivit = (l) => (jaetut[l] ? fs.readdirSync(D + l).filter((f) => f !== "tutut.json").flatMap((f) => lue(`${l}/${f}`)) : lue(`${l}.json`));
const nrm = (s) => H.normalize(s).replace(/^the /, "");
const L = new Map();
function lista(l) {
  if (L.has(l)) return L.get(l);
  const id = new Map(), al = new Map();
  for (const r of rivit(l)) {
    if (!id.has(r[1])) id.set(r[1], { id: r[1], nimi: r[2], pop: r[3], tagit: r[4] || "" });
    if (!al.has(r[0])) al.set(r[0], []);
    al.get(r[0]).push(id.get(r[1]));
  }
  const x = { kaikki: [...id.values()].sort((a, b) => b.pop - a.pop), al };
  for (const v of al.values()) v.sort((a, b) => b.pop - a.pop);
  L.set(l, x); return x;
}
const hae = (l, n) => { const v = lista(l).al.get(nrm(n)) || []; return v.find((r) => nrm(r.nimi) === nrm(n)) || v[0]; };
const J = { lisaa: {}, alias: {}, pois: {}, tagi_pois: {} };
const lisaa = (o, l, x) => (o[l] ??= []).push(x);
const aliaksia = (l, n, uudet) => { const a = (J.alias[l] ??= {}); a[n] = [...new Set([...(a[n] || []), ...uudet])]; };
const virheet = [];
const nostot = {};
let nTagit = 0, nUudet = 0, nAlias = 0;
for (const rivi of fs.readFileSync(T + "ya1-artistit.txt", "utf8").split("\n")) {
  const m = rivi.match(/^([TANPXJ]) (.+?): (.+)$/);
  if (!m) { if (rivi.trim() && !rivi.startsWith("#")) virheet.push("rivi: " + rivi.slice(0, 60)); continue; }
  const osat = m[3].split(";").map((x) => x.trim()).filter(Boolean);
  if (m[1] === "T") {
    const k = K[m[2]]; if (!k) { virheet.push("kysymys " + m[2]); continue; }
    const vaaditut = (k.e?.t || []);
    for (const o of osat) {
      const [alku, ...lisat] = o.split("+"), [n, ...a] = alku.split("|").map((x) => x.trim());
      const r = hae(k.l, n);
      if (r) {
        const nyt = new Set(r.tagit.split(" ").filter(Boolean));
        const t = [...new Set([...vaaditut.filter((g) => !g.some((x) => nyt.has(x))).map((g) => g[0]), ...lisat])].filter((x) => !nyt.has(x));
        if (t.length) { lisaa(J.lisaa, k.l, { n: r.nimi, t }); r.tagit = [...nyt, ...t].join(" "); nTagit++; }
        if (a.length) aliaksia(k.l, r.nimi, a);
      } else {
        const t = [...new Set([...vaaditut.map((g) => g[0]), ...lisat])];
        const s = lista(k.l).kaikki.filter((r) => H.taytyy(r, k.e))[Math.min(119, Math.floor(k.n / 2))];
        const uusi = { id: "uusi:" + n, nimi: n, pop: s.pop, tagit: t.join(" ") };
        lisaa(J.lisaa, k.l, { n, sijalle: lista(k.l).kaikki.indexOf(s), ...(a.length ? { a } : {}), ...(t.length ? { t } : {}) });
        lista(k.l).kaikki.splice(lista(k.l).kaikki.indexOf(s) + 1, 0, uusi);
        for (const x of [n, ...a]) { const v = lista(k.l).al; v.set(nrm(x), [...(v.get(nrm(x)) || []), uusi]); }
        nUudet++; if (process.env.NAYTA) console.log("uusi", k.l, n, t.join(","));
      }
    }
  } else if (m[1] === "A") {
    for (const o of osat) {
      const [n, a] = o.split("="), r = hae(m[2], n.trim());
      if (!r) { virheet.push(`alias ${m[2]} ${n}`); continue; }
      aliaksia(m[2], r.nimi, a.split(",").map((x) => x.trim())); nAlias++;
    }
  } else if (m[1] === "J") {
    if (!K[m[2]]) { virheet.push("kysymys " + m[2]); continue; }
    (nostot[m[2]] ??= []).unshift([0, osat]);
  } else if (m[1] === "N") {
    const [q, s] = m[2].split("@"); if (!K[q]) { virheet.push("kysymys " + q); continue; }
    (nostot[q] ??= []).push([Number(s), osat]);
  } else if (m[1] === "P") for (const o of osat) { const r = hae(m[2], o); r ? lisaa(J.pois, m[2], r.nimi) : virheet.push(`pois ${m[2]} ${o}`); }
  else { const [l, t] = m[2].split(" "); for (const o of osat) { const r = hae(l, o); if (r && r.tagit.split(" ").includes(t)) { (J.tagi_pois[l] ??= {})[r.nimi] = [t]; } else virheet.push(`tagi ${l} ${t} ${o}`); } }
}
// Kaikki tutut metalliyhtyeet kelpaavat "heavy metal -yhtyeeksi": suomeksi hevi = metalli.
for (const r of lista("tyylit-artistit-metalli").kaikki.filter((r) => H.taytyy(r, K.metalliyhtye.e)).slice(0, 700))
  if (!r.tagit.split(" ").includes("g-heavy")) { lisaa(J.lisaa, "tyylit-artistit-metalli", { n: r.nimi, t: ["g-heavy"] }); r.tagit += " g-heavy"; nTagit++; }

// Sukunimi riittää: kysymyksen tutuimmat henkilöt, joita peli ei löydä sukunimellä.
const LISTAT = /^(suomalaiset|suomi-artistit|suomart|yhtye-jasenet|maat-artistit|ihmiset|artnimi|tyylit-artistit|ulkomaiset|saveltajat|vainelamaa|kisat-voice|tapahtumat-(idols|umk|emma-artistit|grammy-artistit)$|perinne-tangok|euroviisut-esittajat|ulkom-(superbowl|rockhall|kuolleet)|uudet-(art-|lyhenne|etunimi|laulukisa|pianolaulaja)|klassinen-elokuvas)/;
const OHI = new Set("cat dog big again type machine creator island blue frequencies love again world god company trumpet flash loc again boy girl girls band boys sisters brothers clan mode system project the man baby kid men pop soul rock day may may dee spear fish cool loaf from yankee snow hill lipstick chance solo helmi into aho est".split(" "));
const ihm = new Set();
for (const l of ["suomalaiset", "ulkomaiset"]) for (const r of lista(l).kaikki) if (/(^| )(mies|nainen)( |$)/.test(r.tagit)) ihm.add(nrm(r.nimi));
for (const l of ["ihmiset-idat", "ihmiset-kuolleet"]) for (const r of lista(l).kaikki) ihm.add(nrm(r.nimi));
let nSuku = 0;
const tunnista = (k, t) => { const n = nrm(t); return H.tunnetumpi(H.tunnista(H.palanRivit(lue(H.listaTiedosto(k.l, jaetut, n)), k.l, jaetut, n), t, k.e, { ...H.tunnistustapa(k), jaettu: Boolean(jaetut[k.l]) }), jaetut[k.l] && lue(H.tuttujenTiedosto(k.l, jaetut)), t, k.e, H.tunnistustapa(k)); };
for (const k of kysymykset) {
  if (!LISTAT.test(k.l) || k.e?.a) continue;
  const nahty = new Set();
  for (const r of lista(k.l).kaikki.filter((r) => H.taytyy(r, k.e)).slice(0, 350)) {
    const n = nrm(r.nimi), o = n.split(" ");
    if (o.length < 2 || !ihm.has(n) || /^(jr|sr|ii|iii|.|..)$/.test(o.at(-1))) continue;
    const s = o.length > 2 && /^(van|von|de|di|da|del|le|la|der|af|den|el|bin)$/.test(o.at(-2)) ? o.slice(-2).join(" ") : o.at(-1);
    if (OHI.has(s) || nahty.has(s)) continue;
    nahty.add(s);
    if ((lista(k.l).al.get(s) || []).some((x) => H.taytyy(x, k.e))) continue;
    const v = tunnista(k, s);
    if (v && v.sopii && (v.rivi.id === r.id || v.rivi.pop > r.pop / 3)) continue;
    aliaksia(k.l, r.nimi, [s]); nSuku++;
    lista(k.l).al.set(s, [...(lista(k.l).al.get(s) || []), r]);
  }
}
// Järjestysrivit: nykyinen järjestys, johon nostettavat lisätään annetulle sijalle.
const out = [];
for (const [q, ryhmat] of Object.entries(nostot)) {
  const k = K[q], R = lista(k.l).kaikki.filter((r) => H.taytyy(r, k.e));
  let j = R.map((r) => r.id), loppu = 0;
  const nimi = new Map(R.map((r) => [r.id, r.nimi]));
  for (const [sija, nimet] of ryhmat.sort((a, b) => a[0] - b[0])) {
    let s = Math.max(0, sija - 1);
    for (const n of nimet) {
      const v = (lista(k.l).al.get(nrm(n)) || []).filter((r) => nimi.has(r.id)).sort((a, b) => (nrm(b.nimi) === nrm(n)) - (nrm(a.nimi) === nrm(n)) || b.pop - a.pop)[0];
      if (!v) { virheet.push(`nosto ${q}: ${n}`); continue; }
      const nyt = j.indexOf(v.id);
      if (sija && nyt <= s) continue;
      if (nyt < s) continue;
      j.splice(nyt, 1); j.splice(s, 0, v.id); s++; loppu = Math.max(loppu, s);
    }
  }
  if (loppu) out.push(`${q}: ${j.slice(0, loppu).map((i) => nimi.get(i)).filter((n) => !n.includes(";")).join("; ")}`);
}
for (const a of Object.keys(J)) if (!Object.keys(J[a]).length) delete J[a];
fs.writeFileSync(T + "../data/korjaukset/ya1-artistit.json", JSON.stringify(J, null, 1));
fs.writeFileSync(T + "ya1-artistit-jarjestys.txt", out.join("\n") + "\n");
console.log({ tagit: nTagit, uudet: nUudet, alias: nAlias, sukunimet: nSuku, jarjestysriveja: out.length });
console.log("VIRHEET\n" + virheet.join("\n"));
