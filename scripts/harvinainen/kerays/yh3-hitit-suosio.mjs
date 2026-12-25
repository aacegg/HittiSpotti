// hitit-biisit: simuloitu järjestys raakojen suosiolukujen asteikolle -> data/korjaukset/yh3-pisteet.json "suosio".
// Raakaluvut: valimuisti/yh3/raaka-hitit.json (t3-ihmiset.py:n raaka("hitit-biisit") ilman tätä suosio-kenttää).
import fs from "node:fs";
import * as Y from "./yh3-pisteet.mjs";
const U = (p) => new URL(p, import.meta.url), raaka = JSON.parse(fs.readFileSync(U("../valimuisti/yh3/raaka-hitit.json"), "utf8")), P = {};
for (const n in raaka) P[Y.nrm(n)] = raaka[n];
const L = Y.lista("hitit-biisit").rivit, vanha = [...L].sort((a, b) => b.pop - a.pop), paikka = new Map(vanha.map((r, i) => [r.id, i]));
const luvut = L.map((r) => P[Y.nrm(r.nimi)]).filter((p) => p !== undefined).sort((a, b) => b - a);
Y.simuloi(U("./yh3-pisteet-jarjestys.txt").pathname);
const uusi = [...L].sort((a, b) => b.pop - a.pop || paikka.get(a.id) - paikka.get(b.id));
const M = 4000;   // tätä alempana järjestys ei muuta pisteitä
const S = {}; let s = Infinity;
for (let i = 0; i < M; i++) { s = Math.min(luvut[i], s * 0.99999); S[uusi[i].nimi] = Number(s.toPrecision(9)); }
const F = U("../data/korjaukset/yh3-pisteet.json"), J = JSON.parse(fs.readFileSync(F)); J.suosio = { "hitit-biisit": S };
fs.writeFileSync(F, JSON.stringify(J, null, 1));
console.log("suosioita", M, "alin", s);
