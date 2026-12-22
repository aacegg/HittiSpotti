/* Harvinaisimman palvelintestit.
 *
 *   node testit/harvinainen-palvelin.mjs     (projektin juuresta, Node 22+)
 *
 * Ajaa palvelin/index.js:n /harvinainen-reittejä oikeaa SQLite-kantaa
 * vastaan (node:sqlite) ja tarkistaa, että määrät kertyvät kysymyksittäin,
 * testisivu pysyy erillään, tunnistamattomat tekstit tallentuvat siistittyinä
 * ja vanhat poistuvat, ja että kelvoton lähetys hylätään. */
import fs from "node:fs";
import { DatabaseSync } from "node:sqlite";

const db = new DatabaseSync(":memory:");
db.exec(fs.readFileSync("palvelin/migraatio-harvinainen.sql", "utf8"));
db.exec(fs.readFileSync("palvelin/migraatio-harvinainen.sql", "utf8"));   // toistettava
db.exec(fs.readFileSync("palvelin/migraatio-joulu.sql", "utf8"));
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

const { default: palvelin } = await import("../palvelin/index.js");
const env = { DB: D1 };
const ctx = { waitUntil() {} };
const PELI = "https://hittispotti.fi";
const TESTI = "https://hittispotti-testi.hittispotti.workers.dev";

async function laheta(runko, origin = PELI) {
  const r = await palvelin.fetch(new Request("https://x/harvinainen", {
    method: "POST", headers: origin ? { origin } : {}, body: JSON.stringify(runko),
  }), env, ctx);
  return r.status;
}
async function maarat(k, origin = PELI) {
  const r = await palvelin.fetch(new Request("https://x/harvinainen?k=" + k, { headers: { origin } }), env, ctx);
  return r.status === 200 ? (await r.json()).m : r.status;
}

let ok = true;
const vaita = (nimi, ehto, lisa = "") => {
  ok = ok && ehto;
  console.log((ehto ? "OK " : "EI ") + nimi + (lisa ? "  " + lisa : ""));
};

const p = "2026-12-23";
vaita("lähetys hyväksytään", await laheta({ p, v: [["euroviisut", "abc1"], ["saveltajat", "x9"]] }) === 200);
await laheta({ p, v: [["euroviisut", "abc1"]] });
await laheta({ p: "2027-01-02", v: [["euroviisut", "zz"]] });
let m = await maarat("euroviisut,saveltajat");
vaita("määrät kertyvät kysymyksittäin päivästä riippumatta",
  m.euroviisut.abc1 === 2 && m.euroviisut.zz === 1 && m.saveltajat.x9 === 1, JSON.stringify(m));

await laheta({ p, v: [["euroviisut", "abc1"]] }, TESTI);
vaita("testisivun vastaukset erillään", (await maarat("euroviisut", TESTI)).euroviisut.abc1 === 1
  && (await maarat("euroviisut")).euroviisut.abc1 === 2);

vaita("tunnistamaton teksti tallentuu", await laheta({ p, t: [["euroviisut", "  Kim  <b>Floor</b>\u0007 "]] }) === 200);
const rivi = db.prepare("SELECT * FROM harv_tuntematon").get();
vaita("teksti siistitään", rivi.teksti === "kim bfloor/b", JSON.stringify(rivi));
await laheta({ p, t: [["euroviisut", "Kim bFloor/b"]] });
vaita("samat tekstit lasketaan yhteen", db.prepare("SELECT n FROM harv_tuntematon").get().n === 2);

vaita("vieras osoite hylätään", await laheta({ p, v: [["euroviisut", "a"]] }, "https://huijari.example") === 403);
vaita("sama kysymys kahdesti hylätään", await laheta({ p, v: [["euroviisut", "a"], ["euroviisut", "b"]] }) === 400);
vaita("liian monta vastausta hylätään", await laheta({ p, v: Array.from({ length: 8 }, (_, i) => [`k${i}`, "a"]) }) === 400);
vaita("kelvoton kysymys hylätään", await laheta({ p, v: [["Euro viisut", "a"]] }) === 400);
vaita("kelvoton vastaus hylätään", await laheta({ p, v: [["euroviisut", "a-b"]] }) === 400);
vaita("tyhjä lähetys hylätään", await laheta({ p, v: [], t: [] }) === 400);
vaita("kelvoton päivä hylätään", await laheta({ p: "eilen", v: [["euroviisut", "a"]] }) === 400);
vaita("kelvoton haku hylätään", await maarat("a,b,c,d,e,f,g,h") === 400 && await maarat("") === 400);

const oikeaNyt = Date.now;
Date.now = () => Date.UTC(2027, 0, 30);
await palvelin.scheduled({}, env);
vaita("tunnistamattomat poistuvat kuukauden jälkeen", db.prepare("SELECT COUNT(*) AS n FROM harv_tuntematon").get().n === 0);
vaita("vastausmäärät säilyvät", db.prepare("SELECT COUNT(*) AS n FROM harv_maara").get().n > 0);
Date.now = oikeaNyt;

console.log(ok ? "LÄPI" : "HYLÄTTY");
process.exit(ok ? 0 : 1);
