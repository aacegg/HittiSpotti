/* Levyjahdin putki ja omat tilastot.
 *
 *   node testit/harvinainen-tilastot.mjs             (projektin juuresta)
 *
 * Laskenta luetaan suoraan harvinainen.js:stä, joten testi mittaa samaa
 * koodia kuin selain. */
import fs from "node:fs";
const src = fs.readFileSync("harvinainen.js", "utf8");
const osa = src.match(/ {2}function levytilastot\([\s\S]*?\n {2}\}\n/);
if (!osa) { console.log("EI levytilastot löytyi"); process.exit(1); }
const laske = new Function(`${osa[0]}; return levytilastot;`)();

let ok = true;
const vaita = (nimi, on, odotus) => {
  const hyva = JSON.stringify(on) === JSON.stringify(odotus);
  ok = ok && hyva;
  console.log((hyva ? "OK " : "EI ") + nimi + (hyva ? "" : `  ${JSON.stringify(on)}, piti olla ${JSON.stringify(odotus)}`));
};
const h = (...paivat) => Object.fromEntries(paivat.map((p) => [p, { p: 100, t: "1111111", h: ["a", 20] }]));

vaita("tyhjä historia", [laske({}, "2027-01-01").putki, laske({}, "2027-01-01").paivia, laske({}, "2027-01-01").keskiarvo], [0, 0, 0]);
vaita("ensimmäinen päivä", laske(h("2027-01-01"), "2027-01-01").putki, 1);
vaita("putki yli vuodenvaihteen", laske(h("2026-12-30", "2026-12-31", "2027-01-01"), "2027-01-01").putki, 3);
vaita("putki voimassa ennen tämän päivän peliä", laske(h("2026-12-30", "2026-12-31"), "2027-01-01").putki, 2);
vaita("väliin jäänyt päivä katkaisee", laske(h("2026-12-29", "2026-12-30"), "2027-01-01").putki, 0);
vaita("katkennut putki alkaa ykkösestä, pisin jää", (({ putki, pisin }) => [putki, pisin])(laske(h("2026-12-27", "2026-12-28", "2026-12-29", "2027-01-01"), "2027-01-01")), [1, 3]);
vaita("kesäaikaan siirtyminen ei katkaise", laske(h("2027-03-27", "2027-03-28", "2027-03-29"), "2027-03-29").putki, 3);
vaita("järjestys ei vaikuta", laske(h("2027-01-02", "2027-01-01"), "2027-01-02").putki, 2);
const s = laske({ "2027-01-01": { p: 200, t: "1205000", h: ["B", 96] }, "2027-01-02": { p: 301, t: "1111111", h: ["C", 24] }, "2027-01-03": { p: 0, t: "0000000", h: null } }, "2027-01-03");
vaita("paras, keskiarvo ja vastattu", [s.paras, s.keskiarvo, s.vastattu], [301, 167, 48]);
vaita("löydöt tasoittain", s.tasot, [11, 8, 1, 0, 0, 1]);
vaita("harvinaisin löytö", s.harvinaisin, ["B", 96]);
process.exit(ok ? 0 : 1);
