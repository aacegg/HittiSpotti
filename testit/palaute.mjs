/* Palautelomakkeen palvelintestit.
 *
 *   node testit/palaute.mjs     (projektin juuresta, Node 22+) */
import fs from "node:fs";
import { DatabaseSync } from "node:sqlite";
const db = new DatabaseSync(":memory:");
for (let i = 0; i < 2; i++) db.exec(fs.readFileSync("palvelin/migraatio-palaute.sql", "utf8"));
const DB = { prepare(sql) {
  const s = db.prepare(sql.replace(/\?\d+/g, "?")); let a = [];
  const l = { bind(...x) { a = x; return l; }, async first() { return s.get(...a) || null; }, async run() { s.run(...a); return {}; } };
  return l;
} };
const { default: palvelin } = await import("../palvelin/index.js");
const PELI = "https://hittispotti.fi", TESTI = "https://hittispotti-testi.hittispotti.workers.dev";
const laheta = async (runko, origin = PELI) => (await palvelin.fetch(new Request("https://x/palaute", {
  method: "POST", headers: origin ? { origin } : {}, body: typeof runko === "string" ? runko : JSON.stringify(runko),
}), { DB }, { waitUntil() {} })).status;
let ok = true;
const vaita = (nimi, ehto) => { ok = ok && ehto; console.log((ehto ? "OK " : "EI ") + nimi); };
const rivit = () => db.prepare("SELECT lahde, laite, teksti FROM palaute ORDER BY id").all().map((r) => Object.values(r).join("|"));

vaita("viesti tallentuu", await laheta({ t: "  Hyvä peli!\nLisää Kentiä  ", l: "valikko", v: "versio 2.0, iPhone" }) === 200
  && rivit()[0] === "valikko|versio 2.0, iPhone|Hyvä peli!\nLisää Kentiä");
vaita("kalenterin ja testisivun viestit erottuvat", await laheta({ t: "a", l: "joulu" }, TESTI) === 200 && rivit()[1] === "testi:joulu||a");
vaita("Levyjahdin palaute erottuu", await laheta({ t: "c", l: "levyjahti" }) === 200 && rivit()[2] === "levyjahti||c");
vaita("tuntematon lähde on valikko", await laheta({ t: "b", l: "x'; DROP TABLE palaute" }) === 200 && rivit()[3] === "valikko||b");
vaita("tyhjä, liian pitkä ja rikkinäinen hylätään", await laheta({ t: "  " }) === 400 && await laheta({ t: "a".repeat(2001) }) === 400
  && await laheta({ t: 5 }) === 400 && await laheta("null") === 400 && await laheta("{") === 400 && await laheta("a".repeat(9001)) === 413);
vaita("vieras sivu ei voi lähettää", await laheta({ t: "a" }, "https://muu.example") === 403 && await laheta({ t: "a" }, null) === 403);
vaita("hylätyt eivät tallennu", rivit().length === 4);
const lisaa = db.prepare("INSERT INTO palaute (paiva, lahde, laite, teksti) VALUES (?, 'valikko', '', 'x')");
for (let i = 0; i < 296; i++) lisaa.run(new Date().toISOString().slice(0, 10));
vaita("päivän viestimäärä on rajattu", await laheta({ t: "liikaa" }) === 429);
vaita("selite lupaa saman poistoajan", /365 \* 86400000/.test(fs.readFileSync("palvelin/index.js", "utf8")) && /vuoden kuluttua/.test(fs.readFileSync("tietosuoja.html", "utf8")));
console.log(ok ? "\nLÄPI" : "\nVIRHEITÄ."); process.exit(ok ? 0 : 1);
