/* Harvinaisin-kokeilun testit.
 *
 *   node testit/harvinainen.mjs             (projektin juuresta)
 *
 * Tehtävien arvonta ja pisteytys luetaan harvinainen.js:stä sellaisenaan. */
import fs from "node:fs";
const src = fs.readFileSync("harvinainen.js", "utf8");
const mod = {};
new Function("module", src)(mod);
const h = mod.exports;
const kat = JSON.parse(fs.readFileSync("katalogi.json", "utf8"));
const artistit = JSON.parse(fs.readFileSync("artistit.json", "utf8"));

let ok = true;
const vaita = (nimi, ehto, lisa = "") => {
  ok = ok && ehto;
  console.log((ehto ? "OK " : "EI ") + nimi + (lisa ? "  " + lisa : ""));
};
const lisaa = (k, n) => { const [y, m, d] = k.split("-").map(Number); return new Date(Date.UTC(y, m - 1, d + n)).toISOString().slice(0, 10); };

// 1. Tehtävätyypit
const tyypit = h.teeTyypit(kat, artistit);
vaita(`tyyppejä vähintään ${h.TEHTAVIA}`, tyypit.length >= h.TEHTAVIA, `${tyypit.length}`);
tyypit.forEach((t, i) => vaita(`tyypissä ${i + 1} vähintään 6 ehdokasta`, t.length >= 6,
  `${t.length} ehdokasta, oikeita vastauksia ${Math.min(...t.map((x) => x.kelpaa.size))}-${Math.max(...t.map((x) => x.kelpaa.size))}`));

const biisiIdt = new Set(kat.map((s) => String(s.id)));
const artistiIdt = new Set(artistit.map((a) => a.id));
vaita("oikeat vastaukset löytyvät hakulistasta",
  tyypit.flat().every((t) => [...t.kelpaa].every((id) => (t.tyyppi === "biisi" ? biisiIdt : artistiIdt).has(id))));
vaita("tehtävätekstit ovat täytetyt", tyypit.flat().every((t) => t.iso && t.ohje && !/undefined|null/.test(t.iso)));

// 2. Päivän tehtävät
const p1 = h.paivanTehtavat(tyypit, "2026-12-22").map((t) => t.iso).join("|");
const p2 = h.paivanTehtavat(tyypit, "2026-12-22").map((t) => t.iso).join("|");
vaita("sama päivä antaa samat tehtävät", p1 === p2);
vaita(`päivässä ${h.TEHTAVIA} tehtävää`, h.paivanTehtavat(tyypit, "2026-12-22").length === h.TEHTAVIA);
vaita("peräkkäiset päivät eroavat", p1 !== h.paivanTehtavat(tyypit, "2026-12-23").map((t) => t.iso).join("|"));
let toisto = false;
tyypit.slice(0, h.TEHTAVIA).forEach((t, i) => {
  const nahty = new Set();
  for (let d = 0; d < t.length; d++) {
    const x = h.paivanTehtavat(tyypit, lisaa("2026-12-22", d))[i].iso;
    if (nahty.has(x)) toisto = true;
    nahty.add(x);
  }
});
vaita("sama tehtävä ei toistu ennen kuin tyypin ehdokkaat on käyty läpi", !toisto);

// 3. Pisteytys
vaita("ilman pelaajia osuus on ennakko", h.osuus("a", {}, 0.3) === 0.3);
const paljon = { a: 900, b: 100 };
vaita("paljon pelaajia: osuus lähestyy todellista", Math.abs(h.osuus("b", paljon, 0.9) - 0.1) < 0.02,
  h.osuus("b", paljon, 0.9).toFixed(3));
vaita("portaat: 30 % = 10 p", h.porras(0.3).pisteet === 10);
vaita("portaat: 5 % = 50 p", h.porras(0.05).pisteet === 50);
vaita("portaat: 0,5 % = 100 p", h.porras(0.005).pisteet === 100);
const t0 = tyypit[0][0];
const e = h.ennakko(t0, new Map());
const summa = [...t0.kelpaa].reduce((s, id) => s + e(id), 0);
vaita("ennakko-osuudet summautuvat yhteen", Math.abs(summa - 1) < 1e-9);

// 4. Esittäjät
vaita("yhteisbiisi jakautuu esittäjiin",
  h.esittajat("Juice Leskinen ja Coitus Int").join("|") === "Juice Leskinen|Coitus Int");

console.log(ok ? "\nLÄPI" : "\nHYLÄTTY");
process.exit(ok ? 0 : 1);
