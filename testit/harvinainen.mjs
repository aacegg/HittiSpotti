/* Harvinaisimman testit.
 *
 *   node testit/harvinainen.mjs             (projektin juuresta)
 *
 * Kysymysten arvonta, tunnistus ja pisteytys luetaan harvinainen.js:stä
 * sellaisenaan, kysymykset ja listat hakemistosta harvinainen/. */
import fs from "node:fs";
const src = fs.readFileSync("harvinainen.js", "utf8");
const mod = {};
new Function("module", src)(mod);
const h = mod.exports;
const lue = (nimi) => JSON.parse(fs.readFileSync(`harvinainen/${nimi}.json`, "utf8"));
const kaikki = lue("kysymykset").kysymykset;

let ok = true;
const vaita = (nimi, ehto, lisa = "") => {
  ok = ok && ehto;
  console.log((ehto ? "OK " : "EI ") + nimi + (lisa ? "  " + lisa : ""));
};
const lisaa = (k, n) => { const [y, m, d] = k.split("-").map(Number); return new Date(Date.UTC(y, m - 1, d + n)).toISOString().slice(0, 10); };

// 1. Data
const KYS = /^[a-z0-9-]{1,40}$/, VAST = /^[0-9a-z]{1,8}$/;   // samat kuin palvelin/index.js
const listaData = new Map([...new Set(kaikki.map((k) => k.l))].map((l) => [l, lue(l)]));
const listat = new Map([...listaData].map(([l, d]) => [l, h.valmisteleLista(d)]));
const kysymykset = kaikki.map((k) => h.valmistele(k, listat.get(k.l)));
vaita("kysymyksiä vähintään 60", kysymykset.length >= 60, `${kysymykset.length}`);
vaita("kysymysten tunnisteet kelpaavat palvelimelle", kaikki.every((k) => KYS.test(k.id)));
vaita("kysymysten tunnisteet ovat eri", new Set(kaikki.map((k) => k.id)).size === kaikki.length);
vaita("vastausten tunnisteet kelpaavat palvelimelle", [...listaData.values()].every((d) => d.v.every((v) => VAST.test(v[0]))));
vaita("vastausten tunnisteet ovat listan sisällä eri", [...listaData.values()].every((d) => new Set(d.v.map((v) => v[0])).size === d.v.length));
vaita(`joka paikalla (1-${h.PAIVASSA}) vähintään 7 kysymystä`,
  Array.from({ length: h.PAIVASSA }, (_, i) => kaikki.filter((k) => k.p === i + 1).length).every((n) => n >= 7),
  Array.from({ length: h.PAIVASSA }, (_, i) => kaikki.filter((k) => k.p === i + 1).length).join(" "));
vaita("joka kysymyksessä vähintään 30 vastausta", kysymykset.every((k) => k.vastaukset.length >= 30),
  `${Math.min(...kysymykset.map((k) => k.vastaukset.length))}`);
vaita("ennusteet summautuvat ykköseen", kysymykset.every((k) => Math.abs(k.vastaukset.reduce((a, v) => a + v.ennuste, 0) - 1) < 0.01));
vaita("yleisin vastaus noin viidennes", kysymykset.every((k) => Math.max(...k.vastaukset.map((v) => v.ennuste)) < 0.25));
const pienet = kysymykset.filter((k) => k.vastaukset.length < 1000);
vaita("jokainen vastaus tunnistetaan omalla nimellään (listat alle 1000)",
  pienet.every((k) => k.vastaukset.every((v) => { const o = h.tunnista(k, v.nimi); return o && o.sopii; })),
  pienet.flatMap((k) => k.vastaukset.filter((v) => { const o = h.tunnista(k, v.nimi); return !o || !o.sopii; }).map((v) => `${k.id}: ${v.nimi}`)).slice(0, 5).join("; "));

// 2. Päivän kysymykset
const alku = "2026-12-22";
const paivat = Array.from({ length: 400 }, (_, i) => lisaa(alku, i));
const sarjat = paivat.map((p) => h.paivanKysymykset(kaikki, p).map((k) => k.id));
vaita(`joka päivä ${h.PAIVASSA} eri kysymystä`, sarjat.every((s) => s.length === h.PAIVASSA && new Set(s).size === s.length));
vaita("sama päivä antaa saman sarjan", JSON.stringify(h.paivanKysymykset(kaikki, "2027-03-01").map((k) => k.id))
  === JSON.stringify(h.paivanKysymykset([...kaikki].reverse(), "2027-03-01").map((k) => k.id)));
let lyhinVali = Infinity;
const viimeksi = new Map();
sarjat.forEach((s, i) => s.forEach((id) => { if (viimeksi.has(id)) lyhinVali = Math.min(lyhinVali, i - viimeksi.get(id)); viimeksi.set(id, i); }));
vaita("sama kysymys aikaisintaan viikon päästä", lyhinVali >= 7, `${lyhinVali} pv`);

// 3. Tunnistus
const K = Object.fromEntries(kysymykset.map((k) => [k.id, k]));
const tunnistaa = (id, teksti, odotus, sopii = true) => {
  const o = K[id] && h.tunnista(K[id], teksti);
  vaita(`${id}: "${teksti}" -> ${odotus ? `${odotus}${sopii ? "" : " (ei sovi)"}` : "ei tunnisteta"}`,
    odotus ? o && o.v.nimi === odotus && o.sopii === sopii : !o, o ? `${o.v.nimi} ${o.sopii}` : "");
};
tunnistaa("euroviisut", "kaarija", "Käärijä");
tunnistaa("euroviisut", "Erika Wikman", "Erika Vikman");
tunnistaa("euroviisut", "rasmus", "The Rasmus");
tunnistaa("euroviisut", "Cheek", null);
tunnistaa("biisit-eppu-normaali", "kaikki häipyy", "Kaikki Häipyy, On Vain Nyt");
tunnistaa("biisit-queen", "bohemian rapsody", "Bohemian Rhapsody");
tunnistaa("suomalainen-yhtye", "Haloo Helsinki", "Haloo Helsinki!");
tunnistaa("suomalainen-yhtye", "Cheek", "Cheek", false);
tunnistaa("suomalaiset-alku-k", "Kaija Koo", "Kaija Koo");
tunnistaa("suomalaiset-alku-k", "Sanni", "Sanni", false);
tunnistaa("brittilainen-yhtye", "beatles", "The Beatles");
tunnistaa("brittilainen-yhtye", "Abba", "Abba", false);
tunnistaa("soitin", "kitara", "kitara");
tunnistaa("soitin", "mikrofoni", null);
tunnistaa("kielisoitin", "kantele", "kantele");
tunnistaa("kielisoitin", "trumpetti", "trumpetti", false);
tunnistaa("metal-tyyli", "black metal", "black metal");
tunnistaa("saveltaja", "Mozart", "Wolfgang Amadeus Mozart");
tunnistaa("suomalainen-saveltaja", "Sibelius", "Jean Sibelius");
vaita("tunnistus nopea isossa listassa", (() => {
  const t = performance.now();
  for (let i = 0; i < 5; i++) h.tunnista(K["ulkomainen-miesartisti"], "jotain ihan muuta tekstia");
  return (performance.now() - t) / 5 < 150;
})());

// 4. Pisteet
const v0 = [...K.euroviisut.vastaukset].sort((a, b) => b.ennuste - a.ennuste)[0];
const harv = [...K.euroviisut.vastaukset].sort((a, b) => a.ennuste - b.ennuste)[0];
vaita("ennustetuin vastaus antaa vähän pisteitä", h.pisteet(h.osuus(v0, {})) <= 15, `${h.pisteet(h.osuus(v0, {}))}`);
vaita("harvinaisin vastaus antaa 100", h.pisteet(h.osuus(harv, {})) === 100);
vaita("oikea vastaus antaa aina vähintään 10", h.pisteet(1) === 10);
const kaikkiSamaa = { [harv.id]: 1000 };
vaita("oikeat vastaukset ohittavat ennusteen", h.pisteet(h.osuus(harv, kaikkiSamaa)) === 10 && h.pisteet(h.osuus(v0, kaikkiSamaa)) === 100);
vaita("pisteet laskevat yleisyyden mukana",
  [0.5, 0.3, 0.1, 0.03, 0.01, 0.001].map(h.pisteet).every((p, i, a) => i === 0 || p >= a[i - 1]));

console.log(ok ? "\nKaikki kunnossa." : "\nVIRHEITÄ.");
process.exit(ok ? 0 : 1);
