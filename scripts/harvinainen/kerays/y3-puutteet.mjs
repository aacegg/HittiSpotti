// Mitä muissa listoissa on mutta kirjainlistasta puuttuu: node y3-puutteet.mjs <kohde> <lähteet,> [regex nimelle] [n]
import fs from "node:fs";
import * as H from "../../../palvelin/harvinainen.js";
const D = new URL("../valimuisti/peli2/", import.meta.url).pathname;
const lue = (p) => (fs.existsSync(D + p) ? JSON.parse(fs.readFileSync(D + p, "utf8")) : []);
const { jaetut } = lue("kysymykset.json");
const riv = (l) => (jaetut[l] ? fs.readdirSync(D + l).flatMap((f) => lue(`${l}/${f}`)) : lue(`${l}.json`));
const [, , kohde, lahteet, re = ".", n = 80] = process.argv;
const p = (s) => H.normalize(s).replace(/^the /, "");
const on = new Set(riv(kohde).map((r) => p(r[0]))), m = new Map();
for (const l of lahteet.split(",")) for (const r of riv(l)) if (!on.has(p(r[2])) && new RegExp(re, "i").test(r[2]) && !((m.get(r[2]) || 0) >= r[3])) m.set(r[2], r[3]);
console.log(m.size, [...m].sort((a, b) => b[1] - a[1]).slice(0, +n).map(([a, b]) => `${a}[${b}]`).join("; "));
