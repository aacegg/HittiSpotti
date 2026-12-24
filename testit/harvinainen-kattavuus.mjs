/* Levyjahti: kelpaavatko tutut vastaukset? HittiSpotin kappaleluettelossa on
 * yli 2600 tunnettua biisiä vuosineen. Jokaisen pitää kelvata artistinsa
 * biisiksi ja oikean vuosikymmenen biisiksi. Lisäksi ilmeisin vastaus ei saa
 * antaa paljon pisteitä.
 *   node testit/harvinainen-kattavuus.mjs */
import fs from "node:fs";
import * as H from "../palvelin/harvinainen.js";
const HAK = "palvelin/harvinainen/";
const { kysymykset, jaetut } = JSON.parse(fs.readFileSync(HAK + "kysymykset.json", "utf8"));
const muisti = new Map();
const lue = (p) => {
  if (!muisti.has(p)) muisti.set(p, fs.existsSync(HAK + p) ? JSON.parse(fs.readFileSync(HAK + p, "utf8")) : []);
  return muisti.get(p);
};
let virheita = 0;
const vaita = (nimi, ehto, lisa = "") => { console.log(`${ehto ? "OK" : "EI"} ${nimi}`, ehto ? "" : lisa); if (!ehto) virheita++; };
const kelpaa = (k, teksti) => {
  const n = H.normalize(teksti).replace(/^the /, "");
  const t = H.tunnetumpi(H.tunnista(H.palanRivit(lue(H.listaTiedosto(k.l, jaetut, n)), k.l, jaetut, n), teksti, k.e, { ...H.tunnistustapa(k), jaettu: Boolean(jaetut[k.l]) }),
      jaetut[k.l] && lue(H.tuttujenTiedosto(k.l, jaetut)), teksti, k.e, H.tunnistustapa(k));
  return Boolean(t && t.sopii);
};

const katalogi = JSON.parse(fs.readFileSync("katalogi.json", "utf8"));
const siisti = (s) => s.replace(/\s*[([].*?[)\]]/g, "").trim();
const artistit = new Map(kysymykset.filter((k) => /^Nimeä .* biisi$/.test(k.k) && /^(biisit|bm|tutut)-/.test(k.id))
  .map((k) => [H.normalize(k.id.replace(/^(biisit|bm|tutut)-/, "").replace(/-/g, " ")), k]));
const tulos = { artisti: [0, []], vuosikymmen: [0, []] };
const kirjaa = (avain, ok, nimi) => { tulos[avain][0]++; if (!ok) tulos[avain][1].push(nimi); };
for (const s of katalogi) {
  const nimi = siisti(s.title);
  if (!H.normalize(nimi)) continue;              // nimi on pelkkä merkki
  for (const a of s.artist.split(/\s+(?:&|feat\.?|ft\.?|x)\s+|,\s+/)) {
    const k = artistit.get(H.normalize(a));
    if (k) kirjaa("artisti", kelpaa(k, nimi), `${a}: ${nimi}`);
  }
  const v = kysymykset.find((k) => k.id === `hitit-${Math.floor(s.year / 10) * 10}`);
  if (v) kirjaa("vuosikymmen", kelpaa(v, nimi), `${nimi} (${s.year})`);
}
for (const [avain, [n, huonot]] of Object.entries(tulos)) {
  vaita(`kappaleluettelon biisi kelpaa: ${avain} (${n - huonot.length}/${n})`, n > 700 && huonot.length <= n * 0.005, huonot.slice(0, 15).join("; "));
}

// Aiemmin puuttuneita suomalaisia biisejä (kerays/deezer.py).
const K = Object.fromEntries(kysymykset.map((k) => [k.id, k]));
const pitaa = [["biisit-kari-tapio", "Kaipuun kotimaa"], ["biisit-katri-helena", "Avaruuslaiva 109"], ["biisit-dingo", "Musta leski"],
  ["biisit-paula-koivuniemi", "Eilisen äänet"], ["perinne-tango", "Tango nuoruudesta"], ["laulut-kansanlaulu", "Istun järven rannalla"],
  ["teema-valssi", "Itämaan ruusuja"], ["perinne-suomibiisi", "Kylmä yö"], ["uudet-fi-biisi-s", "Särkyneiden sydänten pöytä"],
  ["nimet-sydan", "Särkyneiden sydänten pöytä"]].filter(([id, t]) => K[id] && !kelpaa(K[id], t));
vaita("aiemmin puuttuneet suomalaiset biisit kelpaavat", !pitaa.length, JSON.stringify(pitaa));

const liikaa = [];
for (const k of kysymykset) {
  const tiedostot = jaetut[k.l] ? Array.from({ length: jaetut[k.l] }, (_, i) => `${k.l}/${i}.json`) : [`${k.l}.json`];
  let ylin = 0;
  for (const t of tiedostot) for (const r of lue(t)) if (r[3] > ylin && H.taytyy({ nimi: r[2], tagit: r[4] }, k.e)) ylin = r[3];
  const p = H.pisteet(H.harvinaisuus(k, ylin));
  if (p > 25) liikaa.push(`${k.id} ${p}`);
}
vaita("ilmeisin vastaus antaa korkeintaan 25 pistettä", !liikaa.length, liikaa.slice(0, 15).join("; "));

console.log(virheita ? `\n${virheita} VIRHETTÄ.` : "\nKaikki kunnossa.");
process.exit(virheita ? 1 : 0);
