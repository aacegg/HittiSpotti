// Lisää aliakset muistissa listoihin ja kokeilee ne kaikissa kysymyksissä, joihin vastaus sopii. Lisäksi haitat muille.
import fs from "node:fs"; import { H, jaetut, kysymykset, lue, rivit, tyhjenna } from "./lib.mjs";
const n0 = (s) => H.normalize(s).replace(/^the /, "");
const j = JSON.parse(fs.readFileSync("../../data/korjaukset/yl6-kirjoitusasut.json")).alias; let ok = 0; const huono = [], lajit = {};
for (const l in j) { tyhjenna(); const R = rivit(l), oma = new Map(); for (const r of R) if (r[0] === n0(r[2]) && !(oma.get(r[0])?.[3] > r[3])) oma.set(r[0], r);
  const uudet = []; for (const n in j[l]) { const r = oma.get(n0(n)); if (!r) { huono.push("PUUTTUU " + l + " " + n); continue; } for (const a of j[l][n]) uudet.push([a, r[1], r[2], r[3], r[4]]); }
  const palat = new Map(); if (jaetut[l]) for (const r of [...R, ...uudet]) { const p = H.pala(r[0]); (palat.get(p) || palat.set(p, []).get(p)).push(r); }
  const tutut = jaetut[l] ? lue(H.tuttujenTiedosto(l, jaetut)) : null, kaikki = jaetut[l] ? null : [...R, ...uudet];
  const K = kysymykset.filter((k) => k.l === l);
  for (const u of uudet) for (const k of K.filter((k) => H.taytyy({ nimi: u[2], tagit: u[4] }, k.e)).slice(0, 2)) {
    const t = H.tunnistustapa(k), o = H.tunnetumpi(H.tunnista(kaikki || palat.get(H.pala(u[0])), u[0], k.e, { ...t, jaettu: !!jaetut[l] }), tutut, u[0], k.e, t);
    if (o && o.rivi.id === u[1]) ok++; else huono.push(`${k.id}: ${u[0]} -> ${o ? o.rivi.nimi : "-"} (piti ${u[2]})`);
  } }
console.log("ok", ok, "huonoja", huono.length, "\n" + huono.slice(0, 60).join("\n"));
