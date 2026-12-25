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
const { jaetut } = lue("kysymykset.json");
const KYS = /^[a-z0-9-]{1,40}$/, VAST = /^[0-9a-z]{1,8}$/;
vaita("kysymyksiä vähintään 60", kaikki.length >= 60, `${kaikki.length}`);
vaita("kysymysten tunnisteet kelvollisia ja eri", kaikki.every((k) => KYS.test(k.id)) && new Set(kaikki.map((k) => k.id)).size === kaikki.length);
vaita("jokainen kysymys jollakin päivän paikalla", kaikki.every((k) => H.PAIKAT.includes(k.p)));
const paikat = H.PAIKAT.map((p) => kaikki.filter((k) => k.p === p).length);
vaita(`joka paikalla vähintään 2 kysymystä`, paikat.every((n) => n >= 2), H.PAIKAT.map((p, i) => `${p} ${paikat[i]}`).join(", "));
vaita("kysymyksen tiedoissa lista ja sijataulukko", kaikki.every((k) => (fs.existsSync(`${HAK}/${k.l}.json`) || fs.existsSync(`${HAK}/${k.l}`)) && k.n > 0 && k.s[0].length === k.s[1].length && k.s[1].every((x, i, a) => x > 0 && (i === 0 || x < a[i - 1]))));

// 2. Listat ja palat
const listat = [...new Set(kaikki.map((k) => k.l))];
const tiedostot = new Map();
for (const l of listat) {
  if (jaetut[l]) for (const f of fs.readdirSync(`${HAK}/${l}`)) tiedostot.set(`${l}/${f}`, lue(`${l}/${f}`));
  else tiedostot.set(`${l}.json`, lue(`${l}.json`));
}
vaita("alias on siinä tiedostossa, josta palvelin sitä etsii", [...tiedostot].filter(([polku]) => polku.includes("/"))
  .every(([polku, rivit]) => polku.endsWith("/tutut.json") || rivit.every((r) => H.listaTiedosto(polku.split("/")[0], jaetut, r[0]) === polku)));
vaita("alias on valmiiksi vertailumuodossa", [...tiedostot.values()].every((rivit) => rivit.every((r) => H.normalize(r[0]) === r[0])));
vaita("vastausten tunnisteet kelvollisia", [...tiedostot.values()].every((rivit) => rivit.every((r) => VAST.test(r[1]))));
const nimiId = new Map();
let ristiriita = 0;
for (const [polku, rivit] of tiedostot) for (const r of rivit) {
  const avain = polku.split(/[/.]/)[0] + ":" + r[1];
  if (nimiId.has(avain) && nimiId.get(avain) !== r[2]) ristiriita++;
  nimiId.set(avain, r[2]);
}
vaita("sama tunniste on aina sama vastaus", ristiriita === 0, `${ristiriita}`);
const suurin = Math.max(...[...tiedostot.values()].map((r) => r.length));
vaita("tiedostot pieniä (alle 9000 riviä)", suurin < 9000, `${suurin}`);
const tiedostoja = fs.readdirSync(HAK, { recursive: true }).length;
vaita("tiedostoja Workerin rajan alla", tiedostoja < 19000, `${tiedostoja}`);

const tunnista = (k, teksti, asetus = {}) => {
  const n = H.normalize(teksti).replace(/^the /, "");
  const rivit = H.palanRivit(tiedostot.get(H.listaTiedosto(k.l, jaetut, n)) || [], k.l, jaetut, n);
  // Sama järjestys kuin palvelimella: oma pala, sitten listan tunnetuimmat.
  const tutut = tiedostot.get(H.tuttujenTiedosto(k.l, jaetut)), tapa = H.tunnistustapa(k);
  const o = H.tunnista(rivit, teksti, k.e, { ...tapa, jaettu: Boolean(tutut), ...asetus });
  if (asetus.tarkka) return o;
  const osuma = H.tunnetumpi(o, tutut, teksti, k.e, tapa);
  if (osuma && osuma.sopii || asetus.toinen) return osuma;
  for (const t of H.toisinSanoin(teksti, tapa)) {
    const toinen = tunnista(k, t, { toinen: true });
    if (toinen && toinen.sopii && toinen.tapa === "suora") return toinen;
  }
  return osuma;
};
const K = Object.fromEntries(kaikki.map((k) => [k.id, k]));
// Jokaisen kysymyksen kymmenen suosituinta sopivaa vastausta tunnistetaan omalla nimellään.
const kaikkiRivit = (l) => [...tiedostot].filter(([p]) => p === `${l}.json` || p.startsWith(`${l}/`)).flatMap(([, r]) => r);
let puuttuu = [];
for (const k of kaikki) {
  const nimet = new Map();
  for (const r of kaikkiRivit(k.l)) nimet.set(r[1], { nimi: r[2], pop: r[3], tagit: r[4] });
  const kärki = [...nimet.values()].filter((r) => H.taytyy(r, k.e)).sort((a, b) => b.pop - a.pop).slice(0, 10);
  for (const r of kärki) {
    const o = tunnista(k, r.nimi);
    if (!o || !o.sopii || o.rivi.nimi !== r.nimi) puuttuu.push(`${k.id}: ${r.nimi}${o ? ` -> ${o.rivi.nimi}` : ""}`);
  }
}
vaita("kärjen vastaukset tunnistetaan omalla nimellään", puuttuu.length <= kaikki.length * 0.05, `${puuttuu.length}: ${puuttuu.slice(0, 5).join("; ")}`);

// Ääntämisen mukaan kirjoitetut nimet ehdotetaan oikealle artistille.
const aantamys = { "nirwana": "Nirvana", "metalica": "Metallica", "kolplay": "Coldplay", "skorpions": "Scorpions", "rolling stouns": "The Rolling Stones" };
const vaarin = Object.entries(aantamys).filter(([v, n]) => { const o = tunnista(K["ulkomainen-yhtye"], v); return !o || !o.sopii || o.rivi.nimi !== n; });
vaita("ääntämisen mukaan kirjoitettu nimi löytyy", !vaarin.length, JSON.stringify(vaarin));

// Kesken jääneet ja väärin kirjoitetut vastaukset ehdotetaan oikein.
for (const [id, teksti, odotus] of [["nimet-rock", "hard rock halle", "Hard Rock Hallelujah"], ["nimet-rock", "hard rok hall", "Hard Rock Hallelujah"],
  ["nimet-rock", "hard rock hallelujah lordi", "Hard Rock Hallelujah"], ["biisit-queen", "bohemina rapso", "Bohemian Rhapsody"],
  ["ulkomainen-yhtye", "mitallica", "Metallica"], ["ulkomainen-yhtye", "red hot chil", "Red Hot Chili Peppers"], ["ulkomainen-yhtye", "thebeatles", "The Beatles"],
  ["suomalainen-yhtye", "haloo hels", "Haloo Helsinki!"], ["ulkom-popbiisi", "abba dancing queen", "Dancing Queen"], ["biisit-abba", "abba dancing queen", "Dancing Queen"], ["suomalainen-artisti", "paual koivunimei", "Paula Koivuniemi"]]) {
  const o = tunnista(K[id], teksti);
  vaita(`${id}: "${teksti}" -> tarkoititko ${odotus}`, o && o.sopii && o.tapa !== "suora" && o.rivi.nimi === odotus, o ? `${o.rivi.nimi} ${o.tapa}` : "");
}

// Tuntematonta vastausta ei tarjota sinne päin kirjoitetusta.
for (const [id, teksti] of [["nimet-vaate", "punainen hame"], ["s8-biisi-tanssilaji", "jenkka"], ["paikat-nainen", "kaarina"]]) {
  const o = K[id] && tunnista(K[id], teksti);
  vaita(`${id}: "${teksti}" ei ehdota tuntematonta`, !o || !o.sopii || o.tapa === "suora" || H.pisteet(H.harvinaisuus(K[id], o.rivi.pop)) <= 60, o ? o.rivi.nimi : "");
}

// Taivutetut sanat tunnistetaan sanakysymyksissä.
const samaVartalo = (a, b) => { const x = H.vartalot(H.normalize(a)); return [...H.vartalot(H.normalize(b))].some((v) => x.has(v)); };
vaita("taivutettu sana löytyy", [["julisteita", "juliste"], ["bajamajoja", "bajamaja"], ["englantia", "englanti"], ["kitaran kieliä", "kitaran kieli"]].every(([a, b]) => samaVartalo(a, b))
  && !samaVartalo("lava", "lavuaari") && !samaVartalo("rumpu", "rumba"));

// 3. Päivän kysymykset
const sarjat = Array.from({ length: 400 }, (_, i) => H.paivanKysymykset(kaikki, lisaa("2026-12-22", i)).map((k) => k.id));
vaita(`joka päivä ${H.PAIVASSA} eri kysymystä`, sarjat.every((s) => s.length === H.PAIVASSA && new Set(s).size === s.length));
const rivi = new Map(kaikki.map((k) => [k.id, k]));
vaita("päivässä ei kahta kysymystä samasta listasta eikä kahta alkukirjainkysymystä",
  sarjat.every((s) => { const r = s.flatMap((id) => H.ryhmat(rivi.get(id))); return new Set(r).size === r.length; }));
const biiseja = sarjat.map((s) => s.filter((id) => H.ARTISTIN_BIISI.test(id)).length);
vaita("biisikysymykset jakautuvat tasaisesti", Math.max(...biiseja) - Math.min(...biiseja) <= 1);
// Kiinnitys: pankin muutos ei vaihda tätä päivää eikä huomista, ja uudet kysymykset pääsevät mukaan.
{
  const { kiinnita } = await import("../scripts/harvinainen/kiinnita.mjs");
  const pieni = kaikki.slice(0, kaikki.length - 40);
  const eka = kiinnita(pieni, {}, "2027-01-10", 120).paivat;
  const toka = kiinnita(kaikki, eka, "2027-02-01", 120).paivat;
  const samat = Object.keys(eka).filter((p) => p <= "2027-02-02").every((p) => JSON.stringify(eka[p]) === JSON.stringify(toka[p]));
  vaita("kiinnitetty päivä ei muutu, kun pankki kasvaa", samat && Object.keys(toka).length === 142, `${Object.keys(toka).length}`);
  const alku = Object.keys(toka).sort().slice(0, 100).flatMap((p) => toka[p]);
  vaita("kiinnitetyissä päivissä ei toistoja 100 päivään", new Set(alku).size === alku.length);
  vaita("palvelin käyttää kiinnitettyä päivää", JSON.stringify(H.paivanKysymykset(kaikki, "2027-02-02", toka).map((k) => k.id)) === JSON.stringify(eka["2027-02-02"]));
  vaita("poistettu kysymys huomataan", kiinnita(kaikki.filter((k) => k.id !== eka["2027-01-10"][0]), eka, "2027-01-10", 10).puuttuu.length === 1);
}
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
    odotus ? o && H.normalize(o.rivi.nimi) === H.normalize(odotus) && o.sopii === sopii : !o, o ? `${o.rivi.nimi} ${o.sopii}` : "");
};
tunnistaa("euroviisut-edustaja-finland", "kaarija", "Käärijä");
tunnistaa("euroviisut-edustaja-finland", "Erika Wikman", "Erika Vikman");
tunnistaa("euroviisut-edustaja-finland", "rasmus", "The Rasmus");
tunnistaa("euroviisut-edustaja-finland", "Cheek", null);
tunnistaa("biisit-eppu-normaali", "kaikki häipyy", "Kaikki Häipyy, On Vain Nyt");
tunnistaa("biisit-queen", "bohemian rapsody", "Bohemian Rhapsody");
tunnistaa("suomalainen-yhtye", "Haloo Helsinki", "Haloo Helsinki!");
tunnistaa("suomalainen-yhtye", "Cheek", "Cheek", false);
tunnistaa("suomalaiset-alku-k", "Kaija Koo", "Kaija Koo");
tunnistaa("suomalaiset-alku-k", "Sanni", "Sanni", false);
tunnistaa("maat-brittilainen-yhtye", "beatles", "The Beatles");
tunnistaa("maat-brittilainen-yhtye", "Abba", "Abba", false);
tunnistaa("s8-biisi-mitta", "1972", "1972");
// Täytesana, väärä nimijärjestys ja tunnettu biisi tuntemattoman samannimisen sijaan.
tunnistaa("suomalainen-yhtye", "lordi yhtye", "Lordi");
tunnistaa("suomalainen-miesartisti", "tuisku antti", "Antti Tuisku");
tunnistaa("suomalainen-artisti", "tapio juha", "Juha Tapio");
tunnistaa("s8-biisi-mitta", "kesä 86", "Kesä -86");
tunnistaa("s8-biisi-mitta", "maradona", "Maradona (kesä '86)");
tunnistaa("s8-biisi-mitta", "vuonna 85", "Vuonna 85");
tunnistaa("soitin", "kitara", "kitara");
tunnistaa("soitin", "mikrofoni", null);
tunnistaa("kielisoitin", "kantele", "kantele");
tunnistaa("kielisoitin", "trumpetti", "trumpetti", false);
tunnistaa("metal-tyyli", "black metal", "black metal");
tunnistaa("saveltaja", "Mozart", "Wolfgang Amadeus Mozart");
tunnistaa("suomalainen-saveltaja", "Sibelius", "Jean Sibelius");

// Pelkkä osa nimestä: tunnetuin sopiva, ja peli kysyy ensin (tapa alku).
const kysyy = (id, teksti, odotus) => {
  const o = tunnista(K[id], teksti);
  vaita(`${id}: "${teksti}" -> tarkoititko ${odotus}`, o && o.rivi.nimi === odotus && o.sopii && o.tapa === "alku", o ? `${o.rivi.nimi} ${o.tapa}` : "");
};
kysyy("suomalainen-artisti", "mikko", "Mikko Alatalo");
kysyy("suomalainen-artisti", "Kaija", "Kaija Koo");
kysyy("suomalainen-artisti", "anna", "Anna Abreu");
kysyy("suomalainen-artisti", "juha", "Juha Tapio");
kysyy("ulkomainen-yhtye", "pink", "Pink Floyd");
kysyy("suomalainen-artisti", "kari", "Kari Tapio");
kysyy("suomalainen-miesartisti", "virtanen", "Toni Wirtanen");
kysyy("suomalainen-artisti", "virtanen", "Toni Wirtanen");
vaita("koko nimi ja yksiselitteinen sukunimi kelpaavat kysymättä", [["suomalainen-artisti", "Mikko Harju"], ["suomalainen-artisti", "alatalo"], ["saveltaja", "beethoven"], ["suomalainen-artisti", "Cheek"]]
  .every(([id, t]) => { const o = tunnista(K[id], t); return o && o.sopii && o.tapa === "suora"; }));
vaita("ulkomainen tähti ei ole suomalaisen sukunimi", ["Björk", "One Direction", "Coldplay", "Drake"].every((t) => { const o = tunnista(K["suomalainen-artisti"], t); return !o || !o.sopii; }));
vaita("hylättyä ehdotusta ei toisteta", tunnista(K["suomalainen-artisti"], "mikko", { tarkka: true }) === null
  && tunnista(K["suomalainen-artisti"], "Mikko Harju", { tarkka: true }).rivi.nimi === "Mikko Harju");

// 5. Pisteet
const pist = (id, teksti, rivit = []) => { const o = tunnista(K[id], teksti); return H.pisteet(H.harvinaisuus(K[id], o.rivi.pop, o.rivi.id, rivit)); };
const valilla = (id, teksti, a, b) => { const p = pist(id, teksti); vaita(`${id}: ${teksti} antaa ${a}-${b} p`, p >= a && p <= b, `${p}`); };
valilla("suomalainen-artisti", "Cheek", 10, 15);
valilla("suomalainen-artisti", "Chisu", 10, 60);
valilla("suomalainen-artisti", "Mikko Björk", 100, 100);
valilla("ulkomainen-yhtye", "Oasis", 30, 74);
valilla("ulkomainen-yhtye", "One Direction", 25, 60);
valilla("reggae-artisti", "Jukka Poika", 10, 30);
valilla("biisit-abba", "Super Trouper", 20, 55);
valilla("ulkomainen-miesartisti", "Michael Bublé", 45, 80);
valilla("suomalainen-miesartisti", "Toni Wirtanen", 45, 80);
valilla("suomalainen-artisti", "Mikko Alatalo", 45, 80);
{
  // Ennusteen mukaan harvinaisin 0,5 % vastauksista on Keräilykappaleita, joka kysymyksessä.
  let valissa = 0;
  const osuudet = kaikki.map((k) => {
    const suosiot = new Map(kaikkiRivit(k.l).filter((r) => H.taytyy({ nimi: r[2], tagit: r[4] }, k.e)).map((r) => [r[1], r[3]]));
    let kera = 0, summa = 0, radio = 0;
    for (const pop of suosiot.values()) {
      const h = H.harvinaisuus(k, pop), p = H.pisteet(h);
      if (p > 80 && p < 100) valissa++;
      summa += h.osuus; if (p === 100) kera += h.osuus; if (p < 25) radio += h.osuus;
    }
    return { id: k.id, kera: kera / summa, radio: radio / summa };
  });
  vaita("81-99 pistettä ei saa kukaan: Keräilykappale erottuu", !valissa, `${valissa}`);
  const yli = osuudet.filter((x) => x.kera > 0.03);
  const ka = osuudet.reduce((a, x) => a + x.kera, 0) / osuudet.length;
  vaita("Keräilykappaleita keskimäärin alle 1 % vastauksista", ka > 0 && ka < 0.01, `${(ka * 100).toFixed(2)} %`);
  vaita("Keräilykappaleita korkeintaan 3 % vastauksista joka kysymyksessä", !yli.length, yli.slice(0, 6).map((x) => `${x.id} ${x.kera.toFixed(3)}`).join(", "));
}
{
  // Oikeat vastaukset ohittavat ennusteen: kun harvinaista vastaavat kaikki, se on radiohitti.
  const k = K["suomalainen-artisti"], o = tunnista(k, "Mikko Björk").rivi, e = H.ennuste(k, o.pop);
  vaita("suosittu vastaus menettää harvinaisuutensa", H.pisteet(H.harvinaisuus(k, o.pop, o.id, [{ vastaus: o.id, e, n: 5000 }])) === 10);
  const al = tunnista(k, "Mikko Alatalo").rivi, ea = H.ennuste(k, al.pop);
  const eka = H.pisteet(H.harvinaisuus(k, al.pop)), toka = H.pisteet(H.harvinaisuus(k, al.pop, al.id, [{ vastaus: al.id, e: ea, n: 1 }]));
  vaita("yksi aiempi sama vastaus ei romahduta pisteitä", toka < eka && toka >= eka - 20, `${eka} -> ${toka}`);
  const cheek = tunnista(k, "Cheek").rivi;
  const muut = Array.from({ length: 200 }, (_, i) => ({ vastaus: `x${i}`, e: 1e-5, n: 50 }));
  vaita("tuttu vastaus, jota kukaan ei anna, nousee ylemmäs", H.pisteet(H.harvinaisuus(k, cheek.pop, cheek.id, muut)) >= 45, `${H.pisteet(H.harvinaisuus(k, cheek.pop, cheek.id, muut))}`);
}

console.log(ok ? "\nKaikki kunnossa." : "\nVIRHEITÄ.");
process.exit(ok ? 0 : 1);
