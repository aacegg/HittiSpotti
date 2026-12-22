/* Harvinaisimman datan ja tunnistuksen testit.
 *
 *   node testit/harvinainen.mjs             (projektin juuresta)
 *
 * Pelilogiikka luetaan palvelin/harvinainen.js:stä, kysymykset ja
 * vastauspalat hakemistosta palvelin/harvinainen/. */
import fs from "node:fs";
import * as H from "../palvelin/harvinainen.js";

const HAK = "palvelin/harvinainen";
const lue = (polku) => JSON.parse(fs.readFileSync(`${HAK}/${polku}`, "utf8"));
const kaikki = lue("kysymykset.json").kysymykset;

let ok = true;
const vaita = (nimi, ehto, lisa = "") => {
  ok = ok && ehto;
  console.log((ehto ? "OK " : "EI ") + nimi + (lisa ? "  " + lisa : ""));
};
const lisaa = (k, n) => { const [y, m, d] = k.split("-").map(Number); return new Date(Date.UTC(y, m - 1, d + n)).toISOString().slice(0, 10); };

// 1. Kysymykset
const KYS = /^[a-z0-9-]{1,40}$/, VAST = /^[0-9a-z]{1,8}$/;
vaita("kysymyksiä vähintään 60", kaikki.length >= 60, `${kaikki.length}`);
vaita("kysymysten tunnisteet kelvollisia ja eri", kaikki.every((k) => KYS.test(k.id)) && new Set(kaikki.map((k) => k.id)).size === kaikki.length);
const paikat = Array.from({ length: H.PAIVASSA }, (_, i) => kaikki.filter((k) => k.p === i + 1).length);
vaita(`joka paikalla (1-${H.PAIVASSA}) vähintään 7 kysymystä`, paikat.every((n) => n >= 7), paikat.join(" "));
vaita("ennusteen kärki enintään viidennes", kaikki.every((k) => k.top[0][2] > 0.05 && k.top[0][2] < 0.21));
vaita("kysymyksen tiedoissa lista, alfa, z ja kärki", kaikki.every((k) => fs.existsSync(`${HAK}/${k.l}`) && k.al > 0 && k.z > 0 && k.top.length >= 20));

// 2. Palat
const listat = [...new Set(kaikki.map((k) => k.l))];
const palat = new Map();
for (const l of listat) for (const f of fs.readdirSync(`${HAK}/${l}`)) palat.set(`${l}/${f}`, lue(`${l}/${f}`));
vaita("palan nimi vastaa aliasta", [...palat].every(([polku, rivit]) => rivit.every((r) => polku.endsWith(`/${H.pala(r[0])}.json`))));
vaita("vastausten tunnisteet kelvollisia", [...palat.values()].every((rivit) => rivit.every((r) => VAST.test(r[1]))));
const nimiId = new Map();
let ristiriita = 0;
for (const [polku, rivit] of palat) for (const r of rivit) {
  const avain = polku.split("/")[0] + ":" + r[1];
  if (nimiId.has(avain) && nimiId.get(avain) !== r[2]) ristiriita++;
  nimiId.set(avain, r[2]);
}
vaita("sama tunniste on aina sama vastaus", ristiriita === 0, `${ristiriita}`);
const suurin = Math.max(...[...palat.values()].map((r) => r.length));
vaita("palat pieniä (alle 3000 riviä)", suurin < 3000, `${suurin}`);

const tunnista = (k, teksti) => {
  const n = H.normalize(teksti).replace(/^the /, "");
  const pala = palat.get(`${k.l}/${H.pala(n)}.json`);
  return pala ? H.tunnista(pala, teksti, k.e) : null;
};
const K = Object.fromEntries(kaikki.map((k) => [k.id, k]));
let puuttuu = [];
for (const k of kaikki) for (const [, nimi] of k.top) {
  const o = tunnista(k, nimi);
  if (!o || !o.sopii || o.rivi.nimi !== nimi) puuttuu.push(`${k.id}: ${nimi}`);
}
vaita("ennusteen kärjen vastaukset tunnistetaan omalla nimellään", !puuttuu.length, puuttuu.slice(0, 5).join("; "));

// 3. Päivän kysymykset
const sarjat = Array.from({ length: 400 }, (_, i) => H.paivanKysymykset(kaikki, lisaa("2026-12-22", i)).map((k) => k.id));
vaita(`joka päivä ${H.PAIVASSA} eri kysymystä`, sarjat.every((s) => s.length === H.PAIVASSA && new Set(s).size === s.length));
vaita("sama päivä antaa saman sarjan", JSON.stringify(H.paivanKysymykset(kaikki, "2027-03-01").map((k) => k.id))
  === JSON.stringify(H.paivanKysymykset([...kaikki].reverse(), "2027-03-01").map((k) => k.id)));
let lyhin = Infinity;
const viimeksi = new Map();
sarjat.forEach((s, i) => s.forEach((id) => { if (viimeksi.has(id)) lyhin = Math.min(lyhin, i - viimeksi.get(id)); viimeksi.set(id, i); }));
vaita("sama kysymys aikaisintaan viikon päästä", lyhin >= 7, `${lyhin} pv`);
vaita("tuleva päivä ei kelpaa", !H.paivaKelpaa(lisaa(new Date().toISOString().slice(0, 10), 2)) && H.paivaKelpaa(new Date().toISOString().slice(0, 10)));

// 4. Tunnistus
const tunnistaa = (id, teksti, odotus, sopii = true) => {
  const o = tunnista(K[id], teksti);
  vaita(`${id}: "${teksti}" -> ${odotus ? `${odotus}${sopii ? "" : " (ei sovi)"}` : "ei tunnisteta"}`,
    odotus ? o && o.rivi.nimi === odotus && o.sopii === sopii : !o, o ? `${o.rivi.nimi} ${o.sopii}` : "");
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

// 5. Pisteet
vaita("oikea vastaus antaa aina vähintään 10", H.pisteet(1) === 10);
vaita("yksi sadasta antaa lähes 100", H.pisteet(0.01) >= 95 && H.pisteet(0.001) === 100);
vaita("pisteet kasvavat harvinaisuuden mukana", [0.5, 0.3, 0.1, 0.03, 0.01, 0.001].map(H.pisteet).every((p, i, a) => i === 0 || p >= a[i - 1]));
const k0 = kaikki[0];
vaita("oikeat vastaukset ohittavat ennusteen",
  H.pisteet(H.osuus(1000, 1000, k0.top[0][2])) === 10 && H.pisteet(H.osuus(0, 1000, k0.top[0][2])) === 100);

console.log(ok ? "\nKaikki kunnossa." : "\nVIRHEITÄ.");
process.exit(ok ? 0 : 1);
