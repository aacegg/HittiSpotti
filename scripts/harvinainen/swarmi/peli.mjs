// Työkalu Levyjahdin datan kokeiluun. Lukee pelin kopiota, ei muuta mitään.
//   node peli.mjs kysymykset [regex]            id | kysymys | lista | n
//   node peli.mjs karki <kysymys-id> [n]        tunnetuimmat vastaukset järjestyksessä (sija nimi)
//   node peli.mjs kokeile <kysymys-id> "a;b;c"  kelpaako vastaus ja millä pisteillä
//   node peli.mjs etsi <lista> "a;b;c"          onko nimi tai alias listalla
import fs from "node:fs";
import * as H from "../../../palvelin/harvinainen.js";
// Kopio (valimuisti/peli2) otetaan swarmin alussa, jotta pelin rakentaminen ei häiritse.
const D = process.env.PELI_NYT ? new URL("../../../palvelin/harvinainen/", import.meta.url).pathname : new URL("../valimuisti/peli2/", import.meta.url).pathname; // PELI_NYT=1: tämänhetkinen rakennus
const lue = (p) => (fs.existsSync(D + p) ? JSON.parse(fs.readFileSync(D + p, "utf8")) : []);
const { kysymykset, jaetut } = lue("kysymykset.json");
const K = Object.fromEntries(kysymykset.map((k) => [k.id, k]));
const rivit = (l) => (jaetut[l] ? fs.readdirSync(D + l).flatMap((f) => lue(`${l}/${f}`)) : lue(`${l}.json`));
const [, , komento, a, b] = process.argv;
if (komento === "kysymykset") {
  for (const k of kysymykset) if (!a || new RegExp(a, "i").test(`${k.id} ${k.k} ${k.l}`)) console.log(`${k.id} | ${k.k} | ${k.l} ${JSON.stringify(k.e)} | n=${k.n}`);
} else if (komento === "karki") {
  const k = K[a], m = new Map();
  for (const r of rivit(k.l)) m.set(r[1], { nimi: r[2], pop: r[3], tagit: r[4] });
  const s = [...m.values()].filter((r) => H.taytyy(r, k.e)).sort((x, y) => y.pop - x.pop).slice(0, Number(b || 40));
  console.log(`${k.k} (n=${k.n})\n` + s.map((r, i) => `${i + 1} ${r.nimi} [${r.pop}]`).join("\n"));
} else if (komento === "kokeile") {
  const k = K[a];
  for (const t of b.split(";").map((x) => x.trim()).filter(Boolean)) {
    const n = H.normalize(t).replace(/^the /, "");
    const o = H.tunnetumpi(H.tunnista(H.palanRivit(lue(H.listaTiedosto(k.l, jaetut, n)), k.l, jaetut, n), t, k.e, { ...H.tunnistustapa(k), jaettu: Boolean(jaetut[k.l]) }),
      jaetut[k.l] && lue(H.tuttujenTiedosto(k.l, jaetut)), t, k.e, H.tunnistustapa(k));
    console.log(`${t} -> ` + (!o ? "EI LÖYDY" : !o.sopii ? `EI SOVI (${o.rivi.nimi})` : `${o.rivi.nimi} (${o.tapa}) ${H.pisteet(H.harvinaisuus(k, o.rivi.pop))} p`));
  }
} else if (komento === "etsi") {
  const al = new Map(); for (const r of rivit(a)) al.set(r[0], r);
  for (const t of b.split(";").map((x) => x.trim()).filter(Boolean)) { const r = al.get(H.normalize(t).replace(/^the /, "")); console.log(`${t} -> ${r ? `${r[2]} [${r[3]}] ${r[4]}` : "EI LISTALLA"}`); }
}
