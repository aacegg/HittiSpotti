/* ArtistiSpotin päivän artistit päiville pvm ... pvm + n pelin omalla
 * arvonnalla (app.js), iltavideon "Tunnistatko artistin?" -tyypin
 * poissuljentaa varten.
 *
 *   node video/artistispotti.mjs 2026-12-23 90
 *
 * Tulostaa JSON-listan nimistä pieninä kirjaimina. Kutsuja (video/ilta.py)
 * lukee tulosteen eikä koskaan näytä tai tulosta niitä (TYYLI.md:
 * ArtistiSpotin tulevia artisteja ei näytetä eikä tulosteta). Funktiot
 * luetaan app.js:stä samoin kuin testit/artistipakka.mjs, jotta tämä
 * laskee täsmälleen saman kuin peli. */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const juuri = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const src = fs.readFileSync(path.join(juuri, "app.js"), "utf8");
const pala = (h) => { const m = src.match(h); if (!m) throw new Error("app.js: ei löytynyt " + h); return m[0]; };
const artistit = JSON.parse(fs.readFileSync(path.join(juuri, "artistit.json"), "utf8"));

const { paivanArtisti } = new Function(`
  const DAY_MS = 86400000;
  const state = { artistit: ${JSON.stringify(artistit)} };
  ${pala(/function hashString\(str\) \{[\s\S]*?\n  \}/)}
  ${pala(/function mulberry32\(seed\) \{[\s\S]*?\n  \}/)}
  ${pala(/function shuffled\(list, seed\) \{[\s\S]*?\n  \}/)}
  ${pala(/const ARTISTI_EPOCH = [\s\S]*?const ARTISTI_GAP = \d+;/)}
  ${pala(/function artistiDayIndex\(key\) \{[\s\S]*?\n  \}/)}
  ${pala(/const ARTISTI_JAADYTYKSET = [^\n]*/)}
  ${pala(/const kiertoArtistit = [^\n]*/)}
  ${pala(/const artistiPakat = new Map\(\);/)}
  ${pala(/function artistiPakka\(cycle\) \{[\s\S]*?\n  \}/)}
  ${pala(/const TASAPAINO_ALKU = [^\n]*/)}
  ${pala(/const ARTISTI_MIEHIA_PUTKEEN = [^\n]*/)}
  ${pala(/function tasapainota\(order, cycle\) \{[\s\S]*?\n  \}/)}
  ${pala(/function paivanArtisti\(key\) \{[\s\S]*?\n  \}/)}
  return { paivanArtisti };
`)();

const [pvm, n] = [process.argv[2], Number(process.argv[3] || 90)];
const [y, m, d] = pvm.split("-").map(Number);
const nimet = new Set();
for (let i = -1; i <= n; i++) {   // myös eilinen: sen ratkaisu voi olla vielä pelaajilla kesken
  const k = new Date(Date.UTC(y, m - 1, d + i)).toISOString().slice(0, 10);
  const a = paivanArtisti(k);
  if (a) nimet.add(a.n.toLowerCase());
}
process.stdout.write(JSON.stringify([...nimet]));
