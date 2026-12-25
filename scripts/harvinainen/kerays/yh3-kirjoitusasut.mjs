// Sama biisi kahdella kirjoitusasulla ("Un-Break My Heart" ja "Unbreak My Heart", "Tipi-tii" ja "Tipitii"): tuntemattomampi rivi pois,
// asu aliakseksi ja tagit tunnetummalle. -> data/korjaukset/yh3-pisteet.json (käsin tehdyt tagikorjaukset: KASIN)
process.env.EI_KORJAUKSIA = "1";
import fs from "node:fs";
import * as H from "../../../palvelin/harvinainen.js";
const Y = await import("./yh3-pisteet.mjs");
const KASIN = JSON.parse(fs.readFileSync(new URL("./yh3-pisteet-kasin.json", import.meta.url)));
const J = { lisaa: {}, alias: {}, tagi_pois: KASIN.tagi_pois, pois: {} }; let n = 0;
for (const [l, v] of Object.entries(KASIN.lisaa)) J.lisaa[l] = [...v];
for (const l of new Set(Y.kysymykset.map((k) => k.l))) {
  if (/artisti|^yhtye|^ihmiset|^suomalaiset|^ulkomaiset|^suomi-|^maat|^saveltaj|soittimet|^euroviisut-e|vainelamaa|^lajit|tapahtumat-(emma|grammy)-art|rockhall|superbowl|laulukisa|etunimi|lyhenne|pianolaulaja|uudet-art/.test(l)) continue;
  const g = new Map();
  for (const r of Y.lista(l).rivit) { const x = H.normalize(r.nimi).replace(/[^a-z0-9åäö]/g, ""); if (x.length >= 5) (g.get(x) || g.set(x, []).get(x)).push(r); }
  for (const v of g.values()) {
    if (v.length < 2) continue;
    v.sort((a, b) => b.pop - a.pop); const [b, ...muut] = v;
    for (const w of muut) {
      const uudet = w.tagit.split(" ").filter((t) => t && !b.tagit.split(" ").includes(t));
      if (b.pop < 2 * w.pop || (l === "hitit-biisit" && uudet.length)) continue;
      ((J.alias[l] ||= {})[b.nimi] ||= []).push(w.nimi); (J.pois[l] ||= []).push(w.nimi); n++;
      if (uudet.length) (J.lisaa[l] ||= []).push({ n: b.nimi, t: uudet });
    }
  }
}
fs.writeFileSync(new URL("../data/korjaukset/yh3-pisteet.json", import.meta.url), JSON.stringify(J, null, 1));
console.log("kaksoisasuja", n, "listoja", Object.keys(J.pois).length);
