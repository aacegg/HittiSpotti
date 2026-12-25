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
 * Pisteet kertovat, kuinka moni keksii harvinaisemman vastauksen kuin
 * pelaaja. Aluksi se arvioidaan vastauksen sijasta suosiojärjestyksessä, ja
 * oikeat vastaukset korvaavat arviota sitä mukaa kuin niitä kertyy.
 * Pelaajan oma vastaus ei ole laskussa mukana.
 */

/* Päivän seitsemän kysymystä tulevat näistä paikoista, yksi kustakin. */
// Kysymyksen p kertoo aiheen (tilastoja ja ylläpitoa varten), päivän
// valinta ei käytä sitä: ei kategorioita.
export const PAIKAT = ["suomi", "maailma", "biisit", "lajit", "klassinen", "tapahtumat", "kirjain"];
export const PAIVASSA = 7;
const A = 0.5;             // ennusteen varmuus, ks. harvinaisuus()
const ALKU = Date.UTC(2026, 11, 22);   // päivä 0

/* Vertailumuoto: sama kuin scripts/harvinainen/nimet.py:n nrm(). Heittomerkit
 * pois (don't = dont), y.m.c.a. = ymca ja and = & = 'n' = ja. */
export function normalize(s) {
  return String(s).toLowerCase()
    .normalize("NFD").replace(/[\u0300-\u036f]/g, "")
    .replace(/['’‘`´ʼ]n['’‘`´ʼ]/g, " n ").replace(/['’‘`´ʼ]/g, "")
    .replace(/&/g, " ja ").replace(/[^a-z0-9]+/g, " ").trim()
    .replace(/(?<![a-z0-9])[a-z](?: [a-z])+(?![a-z0-9])/g, (m) => m.replace(/ /g, ""))
    .split(" ").map((x) => (x === "and" || x === "n" ? "ja" : x)).join(" ");
}
const ilmanThe = (s) => s.replace(/^the /, "");

/* Ääntämisen mukainen muoto normalisoidusta nimestä: nirwana = nirvana,
 * metalica = metallica. Sama kuin scripts/harvinainen/nimet.py:n aanne(). */
const AANNE = [[/ph/g, "f"], [/ck/g, "k"], [/qu/g, "kv"], [/th/g, "t"], [/sch/g, "s"], [/sh/g, "s"], [/ch/g, "k"],
  [/c(?=[eiy])/g, "s"], [/[cq]/g, "k"], [/w/g, "v"], [/z/g, "s"], [/x/g, "ks"], [/y/g, "i"], [/([a-z])\1+/g, "$1"]];
export function aanne(n) {
  for (const [mika, tilalle] of AANNE) n = n.replace(mika, tilalle);
  return n;
}

/* Palan nimi: ääntämismuodon kaksi ensimmäistä merkkiä, välilyönti on "_".
 * Sama kuin nimet.py:n pala(). */
export function pala(alias) {
  return (aanne(ilmanThe(alias)) + "__").slice(0, 2).replace(/ /g, "_");
}

/* Tiedosto, josta vastaus etsitään: pala isoille listoille, koko lista
 * pienille. jaetut: kysymykset.json:n { lista: tiedostojen määrä }. Samaan
 * tiedostoon osuu monta palaa, jotta tiedostoja ei tule tuhansia. */
export function listaTiedosto(lista, jaetut, normalisoitu) {
  const n = jaetut[lista];
  return n ? `${lista}/${hashString(pala(normalisoitu)) % n}.json` : `${lista}.json`;
}

/* Ison listan tunnetuimmat vastaukset. Täältä haetaan, kun oma pala ei auta. */
export const tuttujenTiedosto = (lista, jaetut) => (jaetut[lista] ? `${lista}/tutut.json` : null);

/* Ison listan tiedostosta vain vastauksen oman palan rivit. */
export function palanRivit(rivit, lista, jaetut, normalisoitu) {
  if (!jaetut[lista]) return rivit;
  const p = pala(normalisoitu);
  return rivit.filter((r) => pala(r[0]) === p);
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

/* Päivän kysymykset ilman kategorioita. Koko pankki sekoitetaan kerran
 * kiinteään järjestykseen ja jaetaan seitsemän kysymyksen päiväpaketteihin,
 * joten kysymys toistuu vasta kun koko pankki on käyty läpi. Järjestystä
 * korjataan niin, ettei samassa paketissa ole kahta kysymystä samasta
 * vastauslistasta (esim. kaksi suomalaisten artistien kirjainkysymystä). */
const jarjestysMuisti = new WeakMap();
/* Kysymyksen ryhmät: samana päivänä ei tule kahta saman ryhmän kysymystä.
 * Ryhmä on lista, ja lisäksi samantapaiset kysymykset eri listoista ovat
 * keskenään samaa ryhmää: kaksi euroviisukysymystä samana päivänä tylsistyttää. */
const SAMAT = [
  ["alkukirjain", (k) => (k.e && k.e.a) || /-kirjaimella$|-kirjaimeen$/.test(k.k)],
  ["viisut", (k) => /viisu/i.test(k.id)],
  ["albumi", (k) => /^(levyt|alb|albumit)-/.test(k.id) || / (studio)?albumi$/.test(k.k)],
  ["biisin nimessä", (k) => /^nimet-/.test(k.id) && !/-kirjaimella$/.test(k.k)],
  ["biisin nimessä 2", (k) => /^[rs]8-biisi-/.test(k.id) && !/-kirjaimella$/.test(k.k)],
  ["suomalainen artisti", (k) => /^Nimeä .*(suomalai|helsinkiläi|tamperelai|turkulai|oululai|lahtelai|porilai|kuopiolai|lappilai|savolai|karjalai|pohjanmaa).*(artisti|yhtye|bändi|laulaja|duo)/i.test(k.k) && !/biisi|albumi/.test(k.k)],
  ["soitin", (k) => /soitin|soitti|soittime/.test(k.k)],
  ["vaikea", (k) => k.v >= 4],
  ["sanakysymys", (k) => /^(sanat2?|[rs]8-sana)-/.test(k.id) || /biisin nimessä$/.test(k.k)],
  ["tilanne", (k) => /^(tilanne|teema)-/.test(k.id)],
  ["joulu", (k) => /joulu/i.test(k.k)],
  ["festarit", (k) => /festar|festivaal/i.test(k.k)],
  ["musiikkityyli", (k) => /tyyli|alalaji/i.test(k.k)],
];
export const ARTISTIN_BIISI = /^(biisit|bm|tutut)-/;
const ryhmaMuisti = new WeakMap();
export function ryhmat(k) {
  if (!ryhmaMuisti.has(k)) ryhmaMuisti.set(k, [`lista ${k.l}`, ...SAMAT.filter(([, kuuluu]) => kuuluu(k)).map(([nimi]) => nimi)]);
  return ryhmaMuisti.get(k);
}

export function pankinJarjestys(kysymykset) {
  if (jarjestysMuisti.has(kysymykset)) return jarjestysMuisti.get(kysymykset);
  const kaikki = new Map(kysymykset.map((k) => [k.id, k]));
  const ids = sekoita([...kaikki.keys()].sort(), hashString("levyjahti:kaikki"));
  // "Nimeä artistin biisi" -kysymyksiä on kolmannes pankista. Ne jaetaan
  // tasaisesti, ettei mikään päivä ole pelkkiä niitä.
  const biisi = (id) => ARTISTIN_BIISI.test(id);
  const jonot = [ids.filter(biisi), ids.filter((id) => !biisi(id))];
  const paivia = Math.max(1, Math.floor(ids.length / PAIVASSA));
  const perPaiva = (jonot[0].length / ids.length) * PAIVASSA;
  const tulos = [];
  const pakat = [];
  const jaljella = new Map();     // ryhmä -> montako kysymystä vielä jakamatta
  for (const id of ids) for (const r of ryhmat(kaikki.get(id))) jaljella.set(r, (jaljella.get(r) || 0) + 1);
  for (let d = 0; d < paivia; d++) {
    const kaytetyt = new Set();
    const paiva = [];
    // Ryhmä, jota on jäljellä yhtä monta kuin päiviä, on käytettävä nyt,
    // muuten se kasautuisi viimeisiin päiviin.
    const kiireiset = new Set([...jaljella].filter(([, n]) => n >= paivia - d).map(([r]) => r));
    const kiire = (id) => ryhmat(kaikki.get(id)).some((r) => kiireiset.has(r));
    const vapaa = (id) => !ryhmat(kaikki.get(id)).some((r) => kaytetyt.has(r));
    const ota = (jono) => {
      if (!jono.length) return false;
      let i = kiireiset.size ? jono.findIndex((id) => kiire(id) && vapaa(id)) : -1;
      if (i < 0) i = Math.max(0, jono.findIndex(vapaa));
      const [id] = jono.splice(i, 1);
      for (const r of ryhmat(kaikki.get(id))) { kaytetyt.add(r); jaljella.set(r, jaljella.get(r) - 1); }
      paiva.push(id);
      return true;
    };
    const biiseja = Math.round(perPaiva * (d + 1)) - Math.round(perPaiva * d);
    for (let i = 0; i < PAIVASSA; i++) if (!ota(jonot[i < biiseja ? 0 : 1])) ota(jonot[i < biiseja ? 1 : 0]);
    pakat.push(paiva);
  }
  // Viimeisille päiville voi silti jäädä kaksi samantapaista. Toinen niistä
  // vaihdetaan toisen päivän kysymykseen niin, että molemmat päivät ovat ehjiä.
  const omat = (id) => ryhmat(kaikki.get(id));
  const sopii = (paiva, i, uusi) => {
    const muut = new Set(paiva.flatMap((id, j) => (j === i ? [] : omat(id))));
    return !omat(uusi).some((r) => muut.has(r));
  };
  for (const paiva of pakat) {
    for (let i = 0; i < paiva.length; i++) {
      if (sopii(paiva, i, paiva[i])) continue;
      vaihto: for (const toinen of pakat) {
        if (toinen === paiva) continue;
        for (let j = 0; j < toinen.length; j++) {
          if (biisi(toinen[j]) !== biisi(paiva[i]) || !sopii(paiva, i, toinen[j]) || !sopii(toinen, j, paiva[i])) continue;
          [paiva[i], toinen[j]] = [toinen[j], paiva[i]];
          break vaihto;
        }
      }
    }
  }
  pakat.forEach((paiva, d) => tulos.push(...sekoita(paiva, hashString(`levyjahti:paiva:${d}`))));
  tulos.push(...jonot[0], ...jonot[1]);
  jarjestysMuisti.set(kysymykset, tulos);
  return tulos;
}

/* paivat: { "2027-01-10": [7 tunnistetta] } on kiinnitetty lista
 * (scripts/harvinainen/kiinnita.mjs). Sen päivät eivät muutu, vaikka pankki
 * kasvaisi. Muut päivät tulevat pankin järjestyksestä. */
export function paivanKysymykset(kysymykset, pvm, paivat = null) {
  if (paivat && paivat[pvm]) {
    const kiinni = paivat[pvm].map((id) => kysymykset.find((k) => k.id === id));
    if (kiinni.length === PAIVASSA && kiinni.every(Boolean)) return kiinni;
  }
  const ids = pankinJarjestys(kysymykset);
  const paketteja = Math.max(1, Math.floor(ids.length / PAIVASSA));
  const n = ((paivaNumero(pvm) % paketteja) + paketteja) % paketteja;
  const kaikki = new Map(kysymykset.map((k) => [k.id, k]));
  return ids.slice(n * PAIVASSA, n * PAIVASSA + PAIVASSA).map((id) => kaikki.get(id));
}

/* Vapaa peli: kysymykset, jotka eivät ole päivän pelissä eilisestä lähiviikkoihin.
 * Näin vapaa peli ei paljasta tulevia päiviä. Vastauksen tarkistus käyttää
 * lyhyempää varausta, jotta kesken oleva kierros kelpaa keskiyön yli. */
export const VARAUS_PV = 30;
const vapaaMuisti = new Map();
export function vapaatKysymykset(kysymykset, tanaan, paivat = null, varaus = VARAUS_PV) {
  const avain = `${tanaan}:${varaus}`;
  const muisti = vapaaMuisti.get(avain);
  if (muisti && muisti.kysymykset === kysymykset) return muisti.vapaat;
  const varatut = new Set();
  for (let i = -1; i <= varaus; i++) {
    const p = new Date(Date.parse(tanaan + "T00:00:00Z") + i * 86400000).toISOString().slice(0, 10);
    for (const k of paivanKysymykset(kysymykset, p, paivat)) varatut.add(k.id);
  }
  const vapaat = kysymykset.filter((k) => !varatut.has(k.id));
  if (vapaaMuisti.size > 6) vapaaMuisti.clear();
  vapaaMuisti.set(avain, { kysymykset, vapaat });
  return vapaat;
}

/* Arpoo kierroksen: ei kahta samantapaista eikä yli kolmea artistin biisiä.
 * nahdyt on järjestyksessä vanhin ensin. Uudet kysymykset tulevat ennen
 * nähtyjä, ja kun ne loppuvat, palaavat kauimmin sitten nähdyt eivätkä juuri
 * pelatut (alusta: true). */
const PALAAVIA = 40;
export function arvoKierros(vapaat, nahdyt = new Set(), arpa = Math.random) {
  const sekoita = (l) => {
    for (let i = l.length - 1; i > 0; i--) {
      const j = Math.floor(arpa() * (i + 1));
      [l[i], l[j]] = [l[j], l[i]];
    }
    return l;
  };
  const uudet = vapaat.filter((k) => !nahdyt.has(k.id));
  const alusta = uudet.length < PAIVASSA;
  const kaikki = new Map(vapaat.map((k) => [k.id, k]));
  const vanhat = [...nahdyt].map((id) => kaikki.get(id)).filter(Boolean).slice(0, PALAAVIA);
  const pakka = [...sekoita(uudet), ...sekoita(vanhat)];
  const kierros = [];
  const kaytetyt = new Set();
  let biiseja = 0;
  for (const k of pakka) {
    if (kierros.length === PAIVASSA) break;
    if (ryhmat(k).some((r) => kaytetyt.has(r))) continue;
    if (ARTISTIN_BIISI.test(k.id) && ++biiseja > 3) continue;
    ryhmat(k).forEach((r) => kaytetyt.add(r));
    kierros.push(k);
  }
  for (const k of pakka) if (kierros.length < PAIVASSA && !kierros.includes(k)) kierros.push(k);
  return { kierros, alusta };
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

/* Kesken jääneen tai väärin kirjoitetun vastauksen sallitut virheet. Väljempi
 * kuin sallittu(), koska peli kysyy tästä aina ensin "Tarkoititko". */
const valjasti = (pituus) => (pituus <= 3 ? 0 : pituus <= 8 ? 1 : pituus <= 13 ? 2 : pituus <= 18 ? 3 : 4);

/* Virheet, kun a on koko nimi b tai vain sen alku: { koko, alku }. "hard rock
 * halle" on "hard rock hallelujah" -nimen alku ilman virheitä. */
export function alkuEtaisyys(a, b, raja) {
  const ei = { koko: Infinity, alku: Infinity };
  if (a.length - b.length > raja) return ei;
  const n = Math.min(b.length, a.length + raja);
  let ed2 = null, ed = Array.from({ length: n + 1 }, (_, j) => j);
  for (let i = 1; i <= a.length; i++) {
    const nyt = [i];
    let rivinMin = i;
    for (let j = 1; j <= n; j++) {
      let d = Math.min(ed[j] + 1, nyt[j - 1] + 1, ed[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      if (ed2 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) d = Math.min(d, ed2[j - 2] + 1);
      nyt.push(d);
      if (d < rivinMin) rivinMin = d;
    }
    if (rivinMin > raja) return ei;
    ed2 = ed; ed = nyt;
  }
  return { koko: n === b.length ? ed[n] : Infinity, alku: Math.min(...ed) };
}

/* The-sanan voi ohittaa tai laskea mukaan: The Weeknd käy sekä T:llä että W:llä. */
const alkaa = (n, kirjain) => n.startsWith(kirjain) || ilmanThe(n).startsWith(kirjain);

/* Täyttääkö rivi kysymyksen ehdon. e.t: tagiryhmät (jokaisesta ryhmästä
 * jokin), e.a: nimen alkukirjain, e.s: sana nimessä. */
export function taytyy(rivi, e = {}) {
  const tagit = String(rivi.tagit || "").split(" ");
  if ((e.t || []).some((ryhma) => !ryhma.some((t) => tagit.includes(t)))) return false;
  const n = normalize(rivi.nimi);
  if (e.a && !alkaa(n, e.a)) return false;
  if (e.s && !n.includes(e.s)) return false;
  return true;
}

export function syy(rivi, e = {}) {
  const n = normalize(rivi.nimi);
  if (e.a && !alkaa(n, e.a)) return `ei ala ${e.a.toUpperCase()}-kirjaimella`;
  if (e.s && !n.includes(e.s)) return `nimessä ei ole sanaa ${e.s}`;
  return "ei sovi tähän kysymykseen";
}

/* Suomen taivutus kevyesti: sanan mahdolliset vartalot ilman päätettä ja
 * loppuvokaaleja (julisteita, julisteet, juliste -> julist). Vain viimeinen
 * sana taipuu: "kitaran kieliä". Tekstit ovat jo vertailumuodossa (ä = a). */
const PAATTEET = ["eita", "oita", "issa", "illa", "ista", "ilta", "ille", "iksi", "eja", "oja", "uja", "ija", "ita", "ssa", "lla",
  "sta", "lta", "lle", "ksi", "tta", "ia", "ja", "ta", "et", "it", "at", "t", "n", "a"];
export function vartalot(n) {
  const vali = n.lastIndexOf(" ") + 1;
  const alku = n.slice(0, vali), w = n.slice(vali);
  const out = new Set();
  for (const p of ["", ...PAATTEET]) {
    if (p && !w.endsWith(p)) continue;
    const v = w.slice(0, w.length - p.length).replace(/[aeiouy]+$/, "");
    if (v.length >= 3) out.add(alku + v);
  }
  return out;
}
/* Kysymykset, joissa vastaus on tavallinen sana eikä nimi. */
export const SANAKYSYMYS = /^(sanat2?|kisat|arki|paikat|[rs]8-sana)-/;
/* Kysymykset, joissa vastaus on ihmisen tai yhtyeen nimi eikä teoksen. */
const TEOS = /biisi|laulu(?!ja)|kappale|albumi|levy|teos|ooppera(?!laulaja)|elokuva|(iskelmä|valssi|tango|polkka|musikaali|virsi)(?![a-zäö])/i;
export const tunnistustapa = (k) => ({ taivuta: SANAKYSYMYS.test(k.id), nimi: !SANAKYSYMYS.test(k.id) && !TEOS.test(k.k), tuttu: tuttuRaja(k) });
/* Suosio noin sijalla 60. Tätä tuntemattomampaa ehdotetaan vain, kun teksti on
 * hyvin lähellä: "punainen hame" ei ole harvinainen biisi Punainen Hattu. */
function tuttuRaja(k) {
  if (!k.s) return 0;
  const i = k.s[0].findIndex((x) => x >= 60);
  return i < 0 ? 0 : k.s[1][i];
}
const tarkkaan = (virheet, pituus) => virheet <= pituus / 8;

/* Paras arvaus sopivista vastauksista, kun teksti ei ole mikään nimi
 * sellaisenaan: kirjoitusvirheitä ("smels like ten spirt"), kesken jäänyt sana
 * ("hard rock halle") tai liikaa kirjoitettu ("hard rock hallelujah lordi").
 * Vähiten virheitä voittaa, mutta kymmenen kertaa tunnetumpi ohittaa yhden
 * virheen. Peli kysyy aina ensin "Tarkoititko". rivit voi olla vastauksen
 * oman palan rivit tai listan tunnetuimmat (tutut.json), jolloin löytyy myös
 * nimi, jonka ensimmäiset kirjaimet menivät väärin ("mitallica"). */
export function arvaus(rivit, teksti, e = {}, { taivuta = false, nimi = false, jaettu = false, tuttu = 0 } = {}) {
  const t = ilmanThe(normalize(teksti));
  if (t.length < 4) return null;
  // Ison listan palassa on tuhansia tuntemattomia, joten siellä pitää osua
  // tarkemmin, muuten Björk olisi Bjørkø. Tunnetut haetaan erikseen väljemmin.
  const raja = valjasti(t.length) - (jaettu ? 1 : 0);
  if (raja < 0) return null;
  // Sama ääntämisen mukaan tai väli väärässä kohdassa ("theclash", "hotn cold").
  const tiivis = (x) => aanne(x.replace(/ /g, ""));
  const samat = new Set([tiivis(t), tiivis(t.replace(/^the/, ""))]);
  // Kesken jäänyt sana vaatii enemmän kirjaimia: "björk" ei ole Björklund.
  const alkuKay = t.length >= (nimi ? 6 : 5);
  let paras = null, parasArvo = 0;
  for (const r of rivit) {
    if (r[3] <= parasArvo) continue;       // ei voi enää voittaa
    const b = r[0];
    let { koko: d, alku } = alkuEtaisyys(t, b, raja);
    if (r[3] < tuttu) {
      if (!tarkkaan(d, t.length)) d = Infinity;
      if (!tarkkaan(alku, t.length) || t.length < b.length * 0.6) alku = Infinity;
    }
    if (b.length < 4 || d > raja) d = Infinity;
    if (d > 0.5 && b.length >= 4 && Math.abs(b.length - t.length) <= 4 && samat.has(tiivis(b))) d = 0.5;
    // Lyhyen tekstin alku ilman virheitä. Sanakysymyksessä vähintään puolet
    // sanasta, muuten "kissa" olisi kissankello.
    if (alkuKay && alku <= (t.length <= 8 ? 0 : raja) && (!taivuta || t.length * 2 >= b.length)) d = Math.min(d, alku + 0.3);
    if (d === Infinity && !taivuta && !nimi && b.length >= 8 && t.startsWith(b + " ")) d = 1;
    // Artistin nimi edessä: "abba dancing queen". Pisin osuma on uskottavin.
    if (d === Infinity && !taivuta && !nimi && b.length >= (b.includes(" ") ? 5 : 6) && t.endsWith(" " + b)) d = 1.5 - b.length / t.length;
    if (d === Infinity) continue;
    const arvo = r[3] / 10 ** d;
    if (arvo > parasArvo && taytyy({ nimi: r[2], tagit: r[4] }, e)) { paras = r; parasArvo = arvo; }
  }
  return paras && { rivi: { alias: paras[0], id: paras[1], nimi: paras[2], pop: paras[3], tagit: paras[4] }, sopii: true, oma: false, tapa: "alku", arvo: parasArvo };
}

/* Ison listan toinen haku: tunnettu vastaus tutut-riveistä, jos se on
 * uskottavampi kuin oman palan ehdotus. Suoraa osumaa ei muuteta. */
/* Artistin nimi muilla sanoilla, kun sellaisenaan ei löydy: täytesana pois
 * ("lordi yhtye") tai nimi väärin päin ("tuisku antti"). Kelpaa vain, jos
 * tulos on täsmälleen jonkin sopivan vastauksen nimi. */
const TAYTE = / (yhtye|bandi|band|orkesteri|laulaja|artisti|rappari|duo|muusikko)$/;
export function toisinSanoin(teksti, { nimi = false } = {}) {
  if (!nimi) return [];
  const n = ilmanThe(normalize(teksti)), ilman = n.replace(TAYTE, "");
  const osat = ilman.split(" ");
  return [ilman, osat.length === 2 && osat.every((o) => o.length > 1) ? `${osat[1]} ${osat[0]}` : ""].filter((x) => x && x !== n);
}
export function tunnetumpi(osuma, tutut, teksti, e, asetukset) {
  if (!tutut || (osuma && osuma.tapa === "suora")) return osuma;
  const a = arvaus(tutut, teksti, e, asetukset);
  return a && (!osuma || !osuma.sopii || a.arvo > (osuma.arvo ?? osuma.rivi.pop)) ? a : osuma;
}

/* Etsii vastauksen palan riveistä: [alias, id, nimi, suosio, tagit].
 * Palauttaa { rivi, sopii } tai null. Järjestys: täsmälleen sama,
 * kirjoitusvirhe, alku ("kaikki häipyy" = "Kaikki häipyy, on vain nyt") kun
 * alku sopii vain yhteen vastaukseen. Samanarvoisista voittaa ehdon
 * täyttävä, sitten se jonka oma nimi on kirjoitettu ("basso" on basso eikä
 * bassokitara, jonka aliaksia basso myös on), sitten tunnetumpi.
 *
 * Pelkkä osa nimestä ("mikko", "virtanen") tarkoittaa aina tunnetuinta
 * sopivaa, ja koska vaihtoehtoja on monta, tapa on "alku" eli peli kysyy
 * ensin. Asetukset: taivuta = sanakysymys, nimi = vastaus on nimi (jo kolme
 * kirjainta riittää), tarkka = pelaaja hylkäsi ehdotuksen, vain oma nimi käy. */
export function tunnista(rivit, teksti, e = {}, { taivuta = false, nimi = false, tarkka = false, jaettu = false, tuttu = 0 } = {}) {
  const t = ilmanThe(normalize(teksti));
  if (!t) return null;
  const olio = (r) => ({ alias: r[0], id: r[1], nimi: r[2], pop: r[3], tagit: r[4] });
  // tapa: suora (nimi tai alias sellaisenaan), lahin (kirjoitusvirhe) tai alku.
  const paras = (ehdokkaat, tapa) => {
    const o = ehdokkaat.map(olio).map((r) => ({ rivi: r, sopii: taytyy(r, e), oma: ilmanThe(normalize(r.nimi)) === r.alias }));
    o.sort((a, b) => (b.sopii - a.sopii) || (b.oma - a.oma) || (b.rivi.pop - a.rivi.pop));
    return { rivi: o[0].rivi, sopii: o[0].sopii, oma: o[0].oma, tapa };
  };
  const suora = rivit.filter((r) => r[0] === t);
  const s = suora.length ? paras(suora, "suora") : null;
  if (tarkka) return s && s.oma ? s : null;
  // Sopivat vastaukset, joiden nimessä teksti on kokonaisina sanoina.
  const osat = new Map();
  if (t.length >= (nimi ? 3 : 5)) {
    for (const r of rivit) {
      if (r[0] !== t && !r[0].startsWith(t + " ")) continue;
      const n = ilmanThe(normalize(r[2]));
      if (!nimi && r[3] < tuttu && t.length < n.length * 0.6) continue;
      if (n !== t && ` ${n} `.includes(` ${t} `) && taytyy(olio(r), e)) osat.set(r[1], r);
    }
  }
  const tunnetuin = [...osat.values()].sort((a, b) => b[3] - a[3])[0];
  const osa = tunnetuin ? { rivi: olio(tunnetuin), sopii: true, oma: false, tapa: "alku", arvo: Infinity } : null;
  if (s) {
    if (!osa) return s;
    // Oma nimi kelpaa sellaisenaan, paitsi jos samanniminen on paljon tunnetumpi.
    // Jos oma nimi ei sovi kysymykseen ("pink" yhtyeeksi), tunnetumpi riittää.
    if (s.oma) {
      // Samalla lempinimellä tunnetumpi: "virtanen" on Toni Wirtanen eikä yhtye Virtanen.
      const muu = suora.filter((r) => r[1] !== s.rivi.id && r[3] > osa.rivi.pop && taytyy(olio(r), e)).sort((a, b) => b[3] - a[3])[0];
      const paremmin = muu ? { ...osa, rivi: olio(muu) } : osa;
      // Biisillä ero on isompi: "timantit" on Timantit on ikuisia, ei tuntematon Timantit.
      const kerroin = !s.sopii ? 1 : nimi ? 10 : 100;
      return (nimi || (!taivuta && s.sopii)) && paremmin.rivi.pop >= kerroin * s.rivi.pop ? paremmin : s;
    }
    if (!s.sopii || osa.rivi.pop > s.rivi.pop) return osa;
    const muita = [...osat.values()].some((r) => r[1] !== s.rivi.id && r[3] >= s.rivi.pop / 10);
    return muita ? { ...s, tapa: "alku", arvo: Infinity } : s;
  }
  if (taivuta) {
    const omat = vartalot(t);
    let samat = [], ero = Infinity;
    for (const r of rivit) {
      const d = Math.abs(r[0].length - t.length);
      if (d > 5 || d > ero || r[0].slice(0, 3) !== t.slice(0, 3)) continue;
      let osuu = false;
      for (const v of vartalot(r[0])) if (omat.has(v)) { osuu = true; break; }
      if (!osuu) continue;
      if (d < ero) { samat = []; ero = d; }
      samat.push(r);
    }
    if (samat.length) return paras(samat, "lahin");
  }
  let lahin = [], lahinD = Infinity;
  for (const r of rivit) {
    const raja = Math.min(sallittu(t.length), sallittu(r[0].length));
    if (!raja) continue;
    const d = etaisyys(t, r[0], raja);
    if (d > raja || d > lahinD) continue;
    if (r[3] < tuttu && !tarkkaan(d, t.length)) continue;
    if (d < lahinD) { lahin = []; lahinD = d; }
    lahin.push(r);
  }
  if (lahin.length) {
    const l = paras(lahin, "lahin");
    l.arvo = l.rivi.pop / 10 ** lahinD;
    // Paljon tunnetumpi vastaus parilla virheellä ohittaa tuntemattoman yhdellä.
    const a = osa ? null : arvaus(rivit, t, e, { taivuta, nimi, jaettu, tuttu });
    if (a && (!l.sopii || a.arvo > l.arvo)) return a;
    return osa && (!l.sopii || osa.rivi.pop >= l.rivi.pop) ? osa : l;
  }
  if (osa) return osa;
  // Ei löytynyt kirjoitusasulla: sama ääntämisen mukaan (varmistetaan pelaajalta).
  const ta = aanne(t);
  if (ta.length >= 3) {
    let samat = [], samaD = Infinity;
    for (const r of rivit) {
      const ra = aanne(r[0]);
      const raja = ra === ta ? 0 : Math.min(sallittu(ta.length), sallittu(ra.length));
      const d = ra === ta ? 0 : raja ? etaisyys(ta, ra, raja) : Infinity;
      if (d > raja || d > samaD) continue;
      if (d && r[3] < tuttu && !tarkkaan(d, t.length)) continue;
      if (d < samaD) { samat = []; samaD = d; }
      samat.push(r);
    }
    if (samat.length) {
      const l = paras(samat, "lahin");
      return l.sopii ? l : arvaus(rivit, t, e, { taivuta, nimi, jaettu, tuttu }) || l;
    }
  }
  const a = arvaus(rivit, t, e, { taivuta, nimi, jaettu, tuttu });
  if (a) return a;
  if (t.length >= 6) {
    const alut = new Map();
    for (const r of rivit) if (r[0].startsWith(t + " ")) alut.set(r[1], r);
    const o = [...alut.values()].map((r) => ({ r, sopii: taytyy(olio(r), e) }));
    if (!o.some((x) => x.sopii) && o.length === 1) return paras([o[0].r], "alku");
  }
  return null;
}

/* Harvinaisuus. Ennen oikeita vastauksia arvio tulee sijasta: kysymyksen
 * sopivat vastaukset ovat suosiojärjestyksessä, ja vastaukset jakautuvat
 * sijoille kuin sanojen luettelemisessa yleensä (muutama kärkivastaus, pitkä
 * häntä). Kysymyksen n = sopivia vastauksia, s = [[sijat], [suosiot]]. */
export function sija(kysymys, pop) {
  const [sijat, arvot] = kysymys.s;
  if (pop >= arvot[0]) return sijat[0];
  for (let i = 1; i < arvot.length; i++) {
    if (pop < arvot[i]) continue;
    const osa = Math.log(arvot[i - 1] / pop) / Math.log(arvot[i - 1] / arvot[i]);
    return sijat[i - 1] * Math.pow(sijat[i] / sijat[i - 1], osa);
  }
  return sijat[sijat.length - 1];
}

/* Osuus vastauksista, jotka ovat sijaa r harvinaisempia (r = 0.5 -> 1). */
const JYRKKYYS = 0.8;
function hanta(r, n) {
  const b = Math.min(12, n / 10);
  const t = (x) => Math.pow((x + b) / (0.5 + b), -JYRKKYYS);
  const loppu = t(n + 0.5);
  return Math.min(1, Math.max(0, (t(r) - loppu) / (1 - loppu)));
}
const sijanOsuus = (r, n) => hanta(r - 0.5, n) - hanta(r + 0.5, n);
export const ennuste = (kysymys, pop) => sijanOsuus(sija(kysymys, pop), kysymys.n);

/* Pelaajien vastaukset (rivit: { vastaus, e, n }) ja ennuste yhdessä.
 * Vastauksen osuus = (A + n) / (A / e + kaikki): harvinaiseksi arvioidun
 * vastauksen ennuste vaihtuu hitaasti ja yleisen nopeasti, joten yksi
 * sattuma ei pudota harvinaista vastausta tavalliseksi. Palauttaa osuuden
 * (kuinka moni antaa saman vastauksen), harvemmat (kuinka moni antaa
 * harvinaisemman) ja pelkän ennusteen harvemmista. */
const arvioituOsuus = (e, n, kaikki) => (A + n) / (A / Math.max(e, 1e-9) + kaikki);
export function harvinaisuus(kysymys, pop, vastaus = null, rivit = []) {
  const N = kysymys.n;
  const r = sija(kysymys, pop), e = sijanOsuus(r, N);
  const kaikki = rivit.reduce((a, x) => a + x.n, 0);
  const oma = rivit.find((x) => x.vastaus === vastaus);
  const osuus = arvioituOsuus(e, oma ? oma.n : 0, kaikki);
  // Kaikki listan vastaukset ennusteen sijoilla, isot sijat könttinä.
  let summa = 0, harvemmat = 0;
  for (let ala = 1; ala <= N;) {
    const yla = Math.min(N, Math.max(ala, Math.floor(ala * 1.08)));
    const m = yla - ala + 1, keski = (ala + yla) / 2;
    const o = m * arvioituOsuus(sijanOsuus(keski, N), 0, kaikki);
    summa += o;
    if (oma ? arvioituOsuus(sijanOsuus(keski, N), 0, kaikki) < osuus : ala > r) harvemmat += o;
    else if (!oma && yla > r) harvemmat += o * (yla - r) / m;
    ala = yla + 1;
  }
  // Annetut vastaukset siirtyvät ennusteen paikalta oikealle paikalleen.
  for (const x of rivit) {
    const ennen = arvioituOsuus(x.e, 0, kaikki), nyt = arvioituOsuus(x.e, x.n, kaikki);
    summa += nyt - ennen;
    if (ennen < osuus) harvemmat -= ennen;
    if (x === oma) continue;
    if (nyt < osuus) harvemmat += nyt; else if (nyt === osuus) harvemmat += nyt / 2;
  }
  return { osuus: osuus / summa, harvemmat: Math.min(1, Math.max(0, harvemmat / summa)), ennuste: hanta(r + 0.5, N), e };
}

/* Pisteet sen mukaan, kuinka moni keksii harvinaisemman vastauksen. Näin
 * hyllytasot jakautuvat joka kysymyksessä samalla tavalla, oli vastauksia
 * kymmenen tai tuhansia: Keräilykappale on harvinaisin 0,5 % (yksi
 * 200 vastauksesta, päivän pelissä noin kerran kuussa), Levyhyllyn
 * pohjalta seuraavat 7,5 %, B-puoli 22 %, Soittolistalla 30 %, loput
 * Radiohitteja. Lisäksi yleinen vastaus ei voi olla harvinainen: joka
 * viidennen keksimä antaa 10 p. Keräilykappaleelta vaaditaan lisäksi, että
 * saman antaa alle 0,25 % ja että se on harvinainen myös ennusteen mukaan:
 * muuten ensimmäinen, joka sattuu sanomaan jotain tuttua, saisi sellaisen.
 * Keräilykappale antaa aina täydet 100 p ja muut enintään 80 p, jotta
 * harvinaisin löytö erottuu selvästi seuraavasta. */
const KERAILY = 0.005;
const ASTEIKKO = [[0, 80], [KERAILY, 80], [0.08, 65], [0.3, 45], [0.6, 25], [0.88, 10], [1, 10]];
export function pisteet({ osuus, harvemmat, ennuste: arvio = 0 }) {
  if (harvemmat <= KERAILY && osuus <= 0.0025 && arvio <= 0.015) return 100;
  let p = 10;
  for (let i = 1; i < ASTEIKKO.length; i++) {
    const [a, x] = ASTEIKKO[i - 1], [b, y] = ASTEIKKO[i];
    if (harvemmat <= b) { p = x + (y - x) * (harvemmat - a) / (b - a); break; }
  }
  const katto = 10 + 90 * Math.log(0.2 / osuus) / Math.log(40);
  return Math.max(10, Math.round(Math.min(p, katto)));
}

/* Päivän tulosten jakauma: pisteet kymmenen pisteen koreissa 0-70. */
export const KOREJA = (PAIVASSA * 100) / 10 + 1;
export const kori = (pisteet) => Math.max(0, Math.min(KOREJA - 1, Math.floor(pisteet / 10)));
