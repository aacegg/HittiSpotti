/* Joulukalenterin sijoituksen palvelintestit.
 *
 *   node testit/joulusija.mjs      (projektin juuresta, Node 22+)
 *
 * Ajaa palvelin/index.js:n oikeaa SQLite-kantaa vastaan (node:sqlite) ja
 * tarkistaa:
 *   - samaa luukkua ei lasketa kahdesti, eli uusinta ei paranna tulosta
 *   - pistejakauma pysyy oikeana kun pelaajan summa siirtyy korista toiseen
 *   - lukossa olevaa luukkua, liikoja pisteitä tai vierasta osoitetta ei
 *     hyväksytä
 *   - testisivun tulokset eivät sekoitu oikeaan sijoitukseen
 */
import fs from "node:fs";
import { DatabaseSync } from "node:sqlite";

const db = new DatabaseSync(":memory:");
db.exec(fs.readFileSync("palvelin/migraatio-joulu.sql", "utf8"));
db.exec(fs.readFileSync("palvelin/migraatio-palaute.sql", "utf8"));
db.exec(fs.readFileSync("palvelin/migraatio-harvinainen.sql", "utf8"));

// Pieni D1-jäljitelmä: prepare/bind/first/all/run/batch.
const D1 = {
  prepare(sql) {
    const s = db.prepare(sql.replace(/\?(\d+)/g, "?"));
    let arvot = [];
    const lause = {
      bind(...a) { arvot = a; return lause; },
      async first() { return s.get(...arvot) || null; },
      async all() { return { results: s.all(...arvot) }; },
      async run() { s.run(...arvot); return {}; },
      _aja() { s.run(...arvot); },
    };
    return lause;
  },
  async batch(lauseet) { lauseet.forEach((l) => l._aja()); return []; },
};
globalThis.caches = { default: { match: async () => null, put: async () => {} } };

// Kello joulukuun 10. päivään, jotta luukut 1-10 ovat auki.
const oikeaNyt = Date.now;
Date.now = () => Date.UTC(2026, 11, 10, 12);

const { default: palvelin } = await import("../palvelin/index.js");
const env = { DB: D1 };
const ctx = { waitUntil() {} };
const PELI = "https://hittispotti.fi";
const TESTI = "https://hittispotti-testi.hittispotti.workers.dev";

async function laheta(pelaaja, tulokset, origin = PELI) {
  const r = await palvelin.fetch(new Request("https://x/joulu", {
    method: "POST", headers: origin ? { origin } : {}, body: JSON.stringify({ pelaaja, tulokset }),
  }), env, ctx);
  return { status: r.status, data: await r.json() };
}
async function jakauma(origin = PELI) {
  const r = await palvelin.fetch(new Request("https://x/joulu", { headers: { origin } }), env, ctx);
  return r.json();
}

let ok = true;
const vaita = (nimi, ehto, lisa = "") => {
  ok = ok && ehto;
  console.log((ehto ? "OK " : "EI ") + nimi + (lisa ? "  " + lisa : ""));
};

const A = "aaaaaaaaaaaaaaaaaaaa", B = "bbbbbbbbbbbbbbbbbbbb", C = "cccccccccccccccccccc";
let v = await laheta(A, [{ l: 1, p: 3000 }, { l: 2, p: 2500 }]);
vaita("ensimmäinen lähetys", v.status === 200 && v.data.summa === 5500, JSON.stringify(v.data));
v = await laheta(A, [{ l: 1, p: 6000 }]);
vaita("sama luukku ei kasvata summaa", v.data.summa === 5500, JSON.stringify(v.data));
v = await laheta(A, [{ l: 3, p: 120 }]);
vaita("uusi luukku lisätään", v.data.summa === 5620);
await laheta(B, [{ l: 1, p: 1200 }]);
await laheta(C, [{ l: 1, p: 5550 }]);

let j = await jakauma();
const korit = Object.fromEntries(j.k);
vaita("jakaumassa kolme pelaajaa", j.n === 3, JSON.stringify(j));
vaita("A siirtyi korista 55 koriin 56", korit[56] === 1 && korit[55] === 1 && korit[12] === 1, JSON.stringify(j.k));

v = await laheta(A, [{ l: 11, p: 100 }]);
vaita("lukossa oleva luukku hylätään", v.status === 400);
v = await laheta(A, [{ l: 4, p: 6001 }]);
vaita("liikaa pisteitä hylätään", v.status === 400);
v = await laheta(A, [{ l: 4, p: 100 }, { l: 4, p: 100 }]);
vaita("sama luukku kahdesti hylätään", v.status === 400);
v = await laheta(A, [{ l: 4, p: 100 }], "https://huijari.example");
vaita("vieras osoite hylätään", v.status === 403);
v = await laheta("lyhyt", [{ l: 4, p: 100 }]);
vaita("kelvoton tunniste hylätään", v.status === 400);

await laheta(A, [{ l: 1, p: 100 }], TESTI);
j = await jakauma(TESTI);
vaita("testisivulla oma jakaumansa", j.n === 1);
j = await jakauma();
vaita("oikea jakauma ennallaan", j.n === 3);

Date.now = () => Date.UTC(2027, 2, 8);
await palvelin.scheduled({}, env);
vaita("rivit poistetaan maaliskuussa",
  db.prepare("SELECT COUNT(*) AS n FROM joulu_pelaaja").get().n === 0
  && db.prepare("SELECT COUNT(*) AS n FROM joulu_kori").get().n === 0);
Date.now = oikeaNyt;

console.log(ok ? "LÄPI" : "HYLÄTTY");
process.exit(ok ? 0 : 1);
