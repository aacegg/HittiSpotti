/* Kiinnittää Levyjahdin päivät, jotta pankin päivitys ei vaihda kysymyksiä
 * kesken päivän.
 *
 *   node scripts/harvinainen/kiinnita.mjs [montako päivää, oletus 200]
 *
 * Tänään, huominen ja menneet päivät jäävät ennalleen. Myöhemmät päivät
 * tehdään uudelleen: ensin kysymykset, joita ei ole vielä kysytty, sitten
 * koko pankki alusta. Aja aina pankin päivityksen jälkeen ennen julkaisua. */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import * as H from "../../palvelin/harvinainen.js";

export function kiinnita(kysymykset, vanhat, tanaan, maara) {
  const huominen = new Date(Date.parse(tanaan) + 86400000).toISOString().slice(0, 10);
  const tunnetut = new Set(kysymykset.map((k) => k.id));
  const paivat = {};
  const puuttuu = [];
  for (const [p, ids] of Object.entries(vanhat).sort()) {
    if (p > huominen) continue;
    paivat[p] = ids;
    if (p >= tanaan) puuttuu.push(...ids.filter((id) => !tunnetut.has(id)).map((id) => `${p}: ${id}`));
  }
  const kysytyt = new Set(Object.values(paivat).flat());
  const jono = H.pankinJarjestys(kysymykset.filter((k) => !kysytyt.has(k.id)));
  let paketit = [];
  const lisaa = (ids) => { for (let i = 0; i + H.PAIVASSA <= ids.length; i += H.PAIVASSA) paketit.push(ids.slice(i, i + H.PAIVASSA)); };
  if (jono.length >= H.PAIVASSA) lisaa(jono);
  while (paketit.length < maara) lisaa(H.pankinJarjestys(kysymykset));
  for (let i = 0, n = 0; i < maara; i++) {
    const p = new Date(Date.parse(tanaan) + i * 86400000).toISOString().slice(0, 10);
    if (!paivat[p]) paivat[p] = paketit[n++];
  }
  return { paivat, puuttuu };
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const HAK = path.dirname(fileURLToPath(import.meta.url));
  const oma = path.join(HAK, "data/paivat.json");
  const peli = path.join(HAK, "../../palvelin/harvinainen");
  const { kysymykset } = JSON.parse(fs.readFileSync(path.join(peli, "kysymykset.json"), "utf8"));
  const vanhat = fs.existsSync(oma) ? JSON.parse(fs.readFileSync(oma, "utf8")) : {};
  const { paivat, puuttuu } = kiinnita(kysymykset, vanhat, new Date().toISOString().slice(0, 10), Number(process.argv[2]) || 200);
  if (puuttuu.length) { console.error("Kiinnitetyn päivän kysymys on poistettu pankista, palauta se:", puuttuu); process.exit(1); }
  const teksti = JSON.stringify(paivat).replace(/\],/g, "],\n");
  fs.writeFileSync(oma, teksti);
  fs.writeFileSync(path.join(peli, "paivat.json"), teksti);
  console.log("kiinnitetty", Object.keys(paivat).length, "päivää");
}
