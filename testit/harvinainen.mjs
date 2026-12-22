/* Harvinaisimman testit.
 *
 *   node testit/harvinainen.mjs             (projektin juuresta)
 *
 * Kysymysten arvonta, tunnistus ja pisteytys luetaan harvinainen.js:stä
 * sellaisenaan, kysymykset harvinainen.json:sta. */
import fs from "node:fs";
const src = fs.readFileSync("harvinainen.js", "utf8");
const mod = {};
new Function("module", src)(mod);
const h = mod.exports;
const data = JSON.parse(fs.readFileSync("harvinainen.json", "utf8"));

let ok = true;
const vaita = (nimi, ehto, lisa = "") => {
  ok = ok && ehto;
  console.log((ehto ? "OK " : "EI ") + nimi + (lisa ? "  " + lisa : ""));
};
const lisaa = (k, n) => { const [y, m, d] = k.split("-").map(Number); return new Date(Date.UTC(y, m - 1, d + n)).toISOString().slice(0, 10); };

// 1. Data
const kysymykset = data.kysymykset.map(h.valmistele);
const KYS = /^[a-z0-9-]{1,40}$/, VAST = /^[0-9a-z]{1,8}$/;   // samat kuin palvelin/index.js
vaita("kysymyksiä vähintään 20", kysymykset.length >= 20, `${kysymykset.length}`);
vaita("kysymysten tunnisteet kelpaavat palvelimelle", data.kysymykset.every((k) => KYS.test(k.id)));
vaita("kysymysten tunnisteet ovat eri", new Set(data.kysymykset.map((k) => k.id)).size === data.kysymykset.length);
vaita("vastausten tunnisteet kelpaavat palvelimelle", data.kysymykset.every((k) => k.v.every((v) => VAST.test(v[0]))));
vaita("vastausten tunnisteet ovat kysymyksen sisällä eri",
  data.kysymykset.every((k) => new Set(k.v.map((v) => v[0])).size === k.v.length));
vaita("joka kysymyksessä vähintään 40 vastausta", kysymykset.every((k) => k.vastaukset.length >= 40),
  `${Math.min(...kysymykset.map((k) => k.vastaukset.length))}`);
vaita("ennusteet summautuvat ykköseen", kysymykset.every((k) => Math.abs(k.vastaukset.reduce((a, v) => a + v.ennuste, 0) - 1) < 0.01));
vaita("jokainen vastaus tunnistetaan omalla nimellään",
  kysymykset.every((k) => k.vastaukset.every((v) => h.tunnista(k, v.nimi))),
  kysymykset.flatMap((k) => k.vastaukset.filter((v) => !h.tunnista(k, v.nimi)).map((v) => `${k.id}: ${v.nimi}`)).slice(0, 5).join("; "));

// 2. Päivän kysymykset
const alku = "2026-12-22";
const paivat = Array.from({ length: 400 }, (_, i) => lisaa(alku, i));
const sarjat = paivat.map((p) => h.paivanKysymykset(kysymykset, p).map((k) => k.id));
vaita(`joka päivä ${h.PAIVASSA} eri kysymystä`, sarjat.every((s) => s.length === h.PAIVASSA && new Set(s).size === s.length));
vaita("sama päivä antaa saman sarjan", JSON.stringify(h.paivanKysymykset(kysymykset, "2027-03-01").map((k) => k.id))
  === JSON.stringify(h.paivanKysymykset([...kysymykset].reverse(), "2027-03-01").map((k) => k.id)));
const kierros = Math.ceil(kysymykset.length / h.PAIVASSA);
const ekat = new Set(sarjat.slice(0, kierros - 1).flat());
vaita("ensimmäisellä kierroksella ei toistoja", ekat.size === (kierros - 1) * h.PAIVASSA, `${ekat.size}`);
let lyhinVali = Infinity;
const viimeksi = new Map();
sarjat.forEach((s, i) => s.forEach((id) => { if (viimeksi.has(id)) lyhinVali = Math.min(lyhinVali, i - viimeksi.get(id)); viimeksi.set(id, i); }));
vaita("sama kysymys aikaisintaan viikon päästä", lyhinVali >= 7, `${lyhinVali} pv`);

// 3. Tunnistus
const K = Object.fromEntries(kysymykset.map((k) => [k.id, k]));
const tunnistaa = (id, teksti, odotus) => {
  const v = K[id] && h.tunnista(K[id], teksti);
  vaita(`"${teksti}" -> ${odotus || "ei tunnisteta"}`, odotus ? v && v.nimi === odotus : !v, v ? v.nimi : "");
};
tunnistaa("euroviisut", "kaarija", "Käärijä");
tunnistaa("euroviisut", "Erika Wikman", "Erika Vikman");
tunnistaa("euroviisut", "rasmus", "The Rasmus");
tunnistaa("euroviisut", "Cheek", null);
tunnistaa("euroviisut", "x", null);
tunnistaa("saveltajat", "sibelius", "Jean Sibelius");
tunnistaa("artisti-eppu-normaali", "kaikki häipyy", "Kaikki Häipyy, On Vain Nyt");
tunnistaa("artisti-eppu-normaali", "vihreän joen rannalla", "Vihreän Joen Rannalla (Kauan Sitten)");
tunnistaa("artisti-queen", "bohemian rapsody", "Bohemian Rhapsody");
tunnistaa("artisti-queen", "rhapsody", null);
vaita("lyhyt sana ei hyväksy kirjoitusvirhettä", h.etaisyys("yö", "yo", 0) > 0 && !h.tunnista(K["artisti-queen"], "quen"));

// 4. Pisteet
const v0 = K.euroviisut.vastaukset[0];
const harv = K.euroviisut.vastaukset.at(-1);
vaita("ennustetuin vastaus antaa vähän pisteitä", h.pisteet(h.osuus(v0, {})) <= 15, `${h.pisteet(h.osuus(v0, {}))}`);
vaita("harvinaisin vastaus antaa 100", h.pisteet(h.osuus(harv, {})) === 100);
vaita("oikea vastaus antaa aina vähintään 10", h.pisteet(1) === 10);
const kaikkiSamaa = { [harv.id]: 1000 };
vaita("oikeat vastaukset ohittavat ennusteen", h.pisteet(h.osuus(harv, kaikkiSamaa)) === 10 && h.pisteet(h.osuus(v0, kaikkiSamaa)) === 100);
vaita("pisteet laskevat yleisyyden mukana",
  [0.5, 0.3, 0.1, 0.03, 0.01, 0.001].map(h.pisteet).every((p, i, a) => i === 0 || p >= a[i - 1]));

console.log(ok ? "\nKaikki kunnossa." : "\nVIRHEITÄ.");
process.exit(ok ? 0 : 1);
