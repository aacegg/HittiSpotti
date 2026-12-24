// Tulostaa kysymysten kärjet tiiviisti: node x2-tarkistus.mjs <n> <regex> [ohita-regex]
import fs from "node:fs";
import * as H from "../../../palvelin/harvinainen.js";
const D = new URL("../valimuisti/peli2/", import.meta.url).pathname;
const lue = (p) => JSON.parse(fs.readFileSync(D + p, "utf8"));
const { kysymykset, jaetut } = lue("kysymykset.json");
const muisti = {};
const lista = (l) => (muisti[l] ??= (() => { const m = new Map();
  for (const r of jaetut[l] ? fs.readdirSync(D + l).flatMap((f) => lue(`${l}/${f}`)) : lue(`${l}.json`)) m.set(r[1], { nimi: r[2], pop: r[3], tagit: r[4] });
  return [...m.values()].sort((x, y) => y.pop - x.pop); })());
const [, , n, re, ohi] = process.argv;
for (const k of kysymykset) {
  if (!new RegExp(re).test(k.id) || (ohi && new RegExp(ohi).test(k.id))) continue;
  const s = lista(k.l).filter((r) => H.taytyy(r, k.e)).slice(0, Number(n));
  console.log(`## ${k.id}: ` + s.map((r) => r.nimi).join("; "));
}
