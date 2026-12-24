// Tulostaa kysymysten kärkinimet riveittäin: node x7-karjet.mjs [n] [regex]
import fs from "node:fs";
import * as H from "../../../palvelin/harvinainen.js";
const D = new URL("../valimuisti/peli2/", import.meta.url).pathname;
const lue = (p) => (fs.existsSync(D + p) ? JSON.parse(fs.readFileSync(D + p, "utf8")) : []);
const { kysymykset, jaetut } = lue("kysymykset.json");
const M = {};
const rivit = (l) => (M[l] ??= jaetut[l] ? fs.readdirSync(D + l).flatMap((f) => lue(`${l}/${f}`)) : lue(`${l}.json`));
const tehty = new Set(["v2", "v3", "v4", "v5"].map((x) => `${x}-jarjestys.txt`).concat("t4-vastaukset.txt")
  .flatMap((f) => fs.readFileSync(new URL(f, import.meta.url), "utf8").split("\n").map((r) => r.split(":")[0].trim())));
const [, , n = 45, re, kaikki] = process.argv;
for (const k of kysymykset) {
  if (re ? !new RegExp(re).test(k.id) : /s8-sana|r8-sana|sanat|arki|kisat|alku|kirjain/.test(k.id + k.l)) continue;
  if (tehty.has(k.id) && !kaikki) continue;
  const m = new Map();
  for (const r of rivit(k.l)) m.set(r[1], { nimi: r[2], pop: r[3], tagit: r[4] });
  const s = [...m.values()].filter((r) => H.taytyy(r, k.e)).sort((x, y) => y.pop - x.pop).slice(0, Number(n));
  console.log(`${k.id} (${k.n}): ` + s.map((r) => r.nimi).join(";"));
}
