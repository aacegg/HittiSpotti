/* Harvinaisimman pelilogiikka palvelimella.
 *
 * Kysymykset ja vastauslistat ovat Workerin omina tiedostoina
 * (palvelin/harvinainen/, wrangler.toml [assets]), eivät sivustolla:
 * selain ei näe hyväksyttyjä vastauksia eikä tulevien päivien kysymyksiä.
 * Selain saa päivän kysymysten tekstit, lähettää vastauksen ja saa
 * takaisin vain tiedon, kelpasiko se, ja pisteet. Muiden vastauksia ei
 * näytetä koskaan.
 *
 * Isot listat on pilkottu paloihin vastauksen kahden ensimmäisen kirjaimen
 * mukaan (scripts/harvinainen/tee_peli.py), joten tarkistus lukee vain
 * yhden pienen palan; pienet listat ovat yhtenä tiedostona. Kirjoitusvirhe kahdessa ensimmäisessä kirjaimessa
 * jää siksi tunnistamatta; muualla sallitaan 1-2 virhettä, kun nimessä on
 * vähintään seitsemän merkkiä.
 *
 * Harvinaisuus = (oikeat vastaukset + K * ennuste) / (kaikki + K), missä
 * ennuste = suosio^alfa / z (alfa ja z kysymyksessä valmiina). Pelaajan oma
 * vastaus ei ole laskussa mukana: pisteet kertovat, kuinka moni muu keksi
 * saman.
 */

/* Päivän seitsemän kysymystä tulevat näistä paikoista, yksi kustakin. */
export const PAIKAT = ["suomi", "maailma", "biisit", "lajit", "klassinen", "tapahtumat", "kirjain"];
export const PAIVASSA = PAIKAT.length;
export const K = 30;
const ALKU = Date.UTC(2026, 11, 22);   // päivä 0

export function normalize(s) {
  return String(s).toLowerCase()
    .normalize("NFD").replace(/[\u0300-\u036f]/g, "")
    .replace(/&/g, " ja ").replace(/[^a-z0-9]+/g, " ").trim();
}
const ilmanThe = (s) => s.replace(/^the /, "");

/* Palan nimi: vastauksen kaksi ensimmäistä merkkiä, välilyönti on "_".
 * Sama kuin tee_peli.py:n pala(). */
export function pala(alias) {
  return (ilmanThe(alias) + "__").slice(0, 2).replace(/ /g, "_");
}

/* Tiedosto, josta vastaus etsitään: pala isoille listoille, koko lista
 * pienille. jaetut: kysymykset.json:n lista pilkotuista listoista. */
export function listaTiedosto(lista, jaetut, normalisoitu) {
  return jaetut.includes(lista) ? `${lista}/${pala(normalisoitu)}.json` : `${lista}.json`;
}

function hashString(str) {
  let h = 2166136261 >>> 0;
  for (let i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 16777619); }
  return h >>> 0;
}
function mulberry32(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
function sekoita(lista, siemen) {
  const r = mulberry32(siemen);
  const out = lista.slice();
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(r() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}
export const paivaNumero = (k) => {
  const [y, m, d] = k.split("-").map(Number);
  return Math.round((Date.UTC(y, m - 1, d) - ALKU) / 86400000);
};

/* Päivä kelpaa eilisestä huomiseen (UTC): Suomen päivä vaihtuu eri aikaan
 * kuin palvelimen. Tulevia päiviä ei anneta, jotta kysymyksiä ei näe
 * etukäteen. */
export function paivaKelpaa(p, nyt = Date.now()) {
  if (typeof p !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(p)) return false;
  const ero = Date.parse(p + "T00:00:00Z") - nyt;
  return ero > -2 * 86400000 && ero < 86400000;
}

/* Päivän kysymykset: jokaiselta seitsemältä paikalta yksi. Paikan
 * kysymykset ovat kiinteässä sekoitetussa järjestyksessä ja vaihtuvat
 * päivittäin, joten sama kysymys tulee uudestaan vasta kun paikan kaikki
 * muut on nähty.
 *
 * Kun paikan kysymyksillä on tunnettuussija r (biisit: artistin sija),
 * paikka jakautuu kahteen joukkoon: TUNNETUT ensimmäistä sijaa ja muut.
 * Kolmena päivänä neljästä kysymys tulee tunnettujen joukosta, joten
 * "Nimeä Queenin biisi" tulee useammin kuin harvinaisen artistin. */
const TUNNETUT = 150;
const joukosta = (lista, siemen, n) => {
  const jarj = sekoita(lista.map((k) => k.id).sort(), hashString(siemen));
  return jarj[((n % jarj.length) + jarj.length) % jarj.length];
};
const muidenPaiva = (p, paiva) => hashString(`harvinaisin:${p}:${paiva}`) % 4 === 0;

export function paivanKysymykset(kysymykset, pvm) {
  const paiva = paivaNumero(pvm);
  const out = [];
  for (const p of PAIKAT) {
    const omat = kysymykset.filter((k) => k.p === p);
    if (!omat.length) continue;
    let id;
    if (omat.some((k) => k.r !== undefined)) {
      const sija = (k) => (k.r === undefined ? Infinity : k.r);
      const jarj = [...omat].sort((a, b) => sija(a) - sija(b) || (a.id < b.id ? -1 : 1));
      const tunnetut = jarj.slice(0, TUNNETUT), muut = jarj.slice(TUNNETUT);
      const muille = muut.length && muidenPaiva(p, paiva);
      // Monesko kerta tämä joukko vuorossa: lasketaan päivät alusta.
      let n = 0;
      for (let d = 0; d < paiva; d++) if (Boolean(muut.length && muidenPaiva(p, d)) === Boolean(muille)) n++;
      id = joukosta(muille ? muut : tunnetut, `harvinaisin:${p}:${muille ? "muut" : "tunnetut"}`, n);
    } else {
      id = joukosta(omat, `harvinaisin:${p}`, paiva);
    }
    out.push(omat.find((k) => k.id === id));
  }
  return out;
}

/* Editointietäisyys (vierekkäinen vaihto lasketaan yhdeksi virheeksi). */
export function etaisyys(a, b, raja) {
  if (Math.abs(a.length - b.length) > raja) return raja + 1;
  const d = Array.from({ length: a.length + 1 }, (_, i) => [i]);
  for (let j = 1; j <= b.length; j++) d[0][j] = j;
  for (let i = 1; i <= a.length; i++) {
    let rivinMin = Infinity;
    for (let j = 1; j <= b.length; j++) {
      const c = a[i - 1] === b[j - 1] ? 0 : 1;
      d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + c);
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) d[i][j] = Math.min(d[i][j], d[i - 2][j - 2] + 1);
      rivinMin = Math.min(rivinMin, d[i][j]);
    }
    if (rivinMin > raja) return raja + 1;
  }
  return d[a.length][b.length];
}
/* Sallitut kirjoitusvirheet nimen pituuden mukaan. Lyhyissä ei yhtään:
 * muuten "kitara" olisi laulaja Kiiara ja kelpaisi naisartistiksi. */
const sallittu = (pituus) => (pituus <= 6 ? 0 : pituus <= 10 ? 1 : 2);

/* Täyttääkö rivi kysymyksen ehdon. e.t: tagiryhmät (jokaisesta ryhmästä
 * jokin), e.a: nimen alkukirjain (the-sana ohitetaan), e.s: sana nimessä. */
export function taytyy(rivi, e = {}) {
  const tagit = String(rivi.tagit || "").split(" ");
  if ((e.t || []).some((ryhma) => !ryhma.some((t) => tagit.includes(t)))) return false;
  const n = normalize(rivi.nimi);
  if (e.a && !ilmanThe(n).startsWith(e.a)) return false;
  if (e.s && !n.includes(e.s)) return false;
  return true;
}

export function syy(rivi, e = {}) {
  const n = normalize(rivi.nimi);
  if (e.a && !ilmanThe(n).startsWith(e.a)) return `ei ala ${e.a.toUpperCase()}-kirjaimella`;
  if (e.s && !n.includes(e.s)) return `nimessä ei ole sanaa ${e.s}`;
  return "ei sovi tähän kysymykseen";
}

/* Etsii vastauksen palan riveistä: [alias, id, nimi, suosio, tagit].
 * Palauttaa { rivi, sopii } tai null. Järjestys: täsmälleen sama,
 * kirjoitusvirhe, alku ("kaikki häipyy" = "Kaikki häipyy, on vain nyt") kun
 * alku sopii vain yhteen vastaukseen. Samanarvoisista voittaa ehdon
 * täyttävä, sitten se jonka oma nimi on kirjoitettu ("basso" on basso eikä
 * bassokitara, jonka aliaksia basso myös on), sitten tunnetumpi. */
export function tunnista(rivit, teksti, e = {}) {
  const t = ilmanThe(normalize(teksti));
  if (!t) return null;
  const olio = (r) => ({ alias: r[0], id: r[1], nimi: r[2], pop: r[3], tagit: r[4] });
  // tapa: suora (nimi tai alias sellaisenaan), lahin (kirjoitusvirhe) tai alku.
  const paras = (ehdokkaat, tapa) => {
    const o = ehdokkaat.map(olio).map((r) => ({ rivi: r, sopii: taytyy(r, e), oma: ilmanThe(normalize(r.nimi)) === r.alias }));
    o.sort((a, b) => (b.sopii - a.sopii) || (b.oma - a.oma) || (b.rivi.pop - a.rivi.pop));
    return { rivi: o[0].rivi, sopii: o[0].sopii, tapa };
  };
  const suora = rivit.filter((r) => r[0] === t);
  if (suora.length) return paras(suora, "suora");
  let lahin = [], lahinD = Infinity;
  for (const r of rivit) {
    const raja = Math.min(sallittu(t.length), sallittu(r[0].length));
    if (!raja) continue;
    const d = etaisyys(t, r[0], raja);
    if (d > raja || d > lahinD) continue;
    if (d < lahinD) { lahin = []; lahinD = d; }
    lahin.push(r);
  }
  if (lahin.length) return paras(lahin, "lahin");
  if (t.length >= 6) {
    const alut = new Map();
    for (const r of rivit) if (r[0].startsWith(t + " ")) alut.set(r[1], r);
    const o = [...alut.values()].map((r) => ({ r, sopii: taytyy(olio(r), e) }));
    const sopivat = o.filter((x) => x.sopii);
    if (sopivat.length === 1) return paras([sopivat[0].r], "alku");
    if (!sopivat.length && o.length === 1) return paras([o[0].r], "alku");
  }
  return null;
}

export const ennuste = (kysymys, pop) => Math.pow(Math.max(pop, 1e-6), kysymys.al) / kysymys.z;

export function osuus(n, kaikki, ennusteOsuus) {
  return (n + K * ennusteOsuus) / (kaikki + K);
}

/* Oikea vastaus antaa aina vähintään 10 p. 20 % vastaajista = 12 p, ja
 * jokainen puolitus tuo 20 p lisää: 1 % = 98 p, harvempi 100 p. */
export function pisteet(o) {
  return Math.max(10, Math.min(100, Math.round(20 * Math.log2(0.3 / o))));
}

/* Päivän tulosten jakauma: pisteet kymmenen pisteen koreissa 0-70. */
export const KOREJA = (PAIVASSA * 100) / 10 + 1;
export const kori = (pisteet) => Math.max(0, Math.min(KOREJA - 1, Math.floor(pisteet / 10)));
