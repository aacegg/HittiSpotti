/* Harvinaisimman palvelintestit.
 *
 *   node testit/harvinainen-palvelin.mjs     (projektin juuresta, Node 22+)
 *
 * Ajaa palvelin/index.js:n /harvinainen/-reittejä oikeaa SQLite-kantaa
 * (node:sqlite) ja oikeita kysymystiedostoja (palvelin/harvinainen/)
 * vastaan ja tarkistaa, että
 *   - päivän kysymyksistä annetaan vain tekstit, eikä tulevia päiviä
 *   - vastaus tunnistetaan ja pisteytetään, ja määrät kertyvät
 *   - oikea mutta kysymykseen sopimaton vastaus kerrotaan syineen
 *   - tunnistamaton teksti tallentuu ja poistuu kuukauden jälkeen
 *   - muiden vastauksia ei kerrota koskaan
 *   - testisivu pysyy erillään ja kelvoton pyyntö hylätään */
import fs from "node:fs";
import { DatabaseSync } from "node:sqlite";

const db = new DatabaseSync(":memory:");
db.exec(fs.readFileSync("palvelin/migraatio-harvinainen.sql", "utf8"));
db.exec(fs.readFileSync("palvelin/migraatio-harvinainen.sql", "utf8"));   // toistettava
db.exec(fs.readFileSync("palvelin/migraatio-joulu.sql", "utf8"));
db.exec(fs.readFileSync("palvelin/migraatio-palaute.sql", "utf8"));
const D1 = {
  prepare(sql) {
    // ?1 voi esiintyä kyselyssä monta kertaa: arvot järjestykseen numeron mukaan.
    const numerot = [...sql.matchAll(/\?(\d+)/g)].map((m) => Number(m[1]) - 1);
    const s = db.prepare(sql.replace(/\?(\d+)/g, "?"));
    let arvot = [];
    const lause = {
      bind(...a) { arvot = numerot.map((i) => a[i]); return lause; },
      async first() { return s.get(...arvot) || null; },
      async all() { return { results: s.all(...arvot) }; },
      async run() { s.run(...arvot); return {}; },
      _aja() { s.run(...arvot); },
    };
    return lause;
  },
  async batch(lauseet) { lauseet.forEach((l) => l._aja()); return []; },
};
const HARV = {
  async fetch(req) {
    const polku = "palvelin/harvinainen/" + new URL(req.url).pathname.slice(1);
    return fs.existsSync(polku) ? new Response(fs.readFileSync(polku)) : new Response("", { status: 404 });
  },
};
globalThis.caches = { default: { match: async () => null, put: async () => {} } };

const { default: palvelin } = await import("../palvelin/index.js");
const H = await import("../palvelin/harvinainen.js");
const env = { DB: D1, HARV };
const ctx = { waitUntil() {} };
const PELI = "https://hittispotti.fi";
const TESTI = "https://hittispotti-testi.hittispotti.workers.dev";
const p = new Date().toISOString().slice(0, 10);

async function paiva(pv, origin = PELI) {
  const r = await palvelin.fetch(new Request(`https://x/harvinainen/paiva?p=${pv}`, { headers: { origin } }), env, ctx);
  return { status: r.status, data: r.status === 200 ? await r.json() : null };
}
async function vastaa(runko, origin = PELI) {
  const r = await palvelin.fetch(new Request("https://x/harvinainen/vastaa", {
    method: "POST", headers: origin ? { origin } : {}, body: JSON.stringify(runko),
  }), env, ctx);
  return { status: r.status, data: r.status === 200 ? await r.json() : null };
}

let ok = true;
const vaita = (nimi, ehto, lisa = "") => {
  ok = ok && ehto;
  console.log((ehto ? "OK " : "EI ") + nimi + (lisa ? "  " + lisa : ""));
};

// Päivän kysymykset
const pv = await paiva(p);
vaita(`päivän kysymykset: ${H.PAIVASSA} kpl`, pv.status === 200 && pv.data.kysymykset.length === H.PAIVASSA);
vaita("kysymyksistä vain tunniste ja teksti", pv.data.kysymykset.every((k) => Object.keys(k).sort().join() === "id,k"));
const huominen = new Date(Date.now() + 86400000).toISOString().slice(0, 10);
const ylihuominen = new Date(Date.now() + 2 * 86400000).toISOString().slice(0, 10);
vaita("huominen kelpaa (aikavyöhyke), ylihuominen ei", (await paiva(huominen)).status === 200 && (await paiva(ylihuominen)).status === 400);

// Kysymys, johon on helppo keksiä oikea ja sopimaton vastaus
const { kysymykset: kaikki, jaetut } = JSON.parse(fs.readFileSync("palvelin/harvinainen/kysymykset.json", "utf8"));
const listanRivit = (l) => (jaetut[l]
  ? fs.readdirSync(`palvelin/harvinainen/${l}`).flatMap((f) => JSON.parse(fs.readFileSync(`palvelin/harvinainen/${l}/${f}`, "utf8")))
  : JSON.parse(fs.readFileSync(`palvelin/harvinainen/${l}.json`, "utf8")));
// Päivät on kiinnitetty (kiinnita.mjs), kuten palvelimella.
const paivat = fs.existsSync("palvelin/harvinainen/paivat.json") ? JSON.parse(fs.readFileSync("palvelin/harvinainen/paivat.json", "utf8")) : null;
const paivan = H.paivanKysymykset(kaikki, p, paivat);
const k = paivan.find((x) => x.p === "biisit" && !jaetut[x.l]) || paivan.find((x) => x.p === "biisit") || paivan[0];
const kRivit = listanRivit(k.l).filter((r) => H.taytyy({ nimi: r[2], tagit: r[4] }, k.e));
const jarj = [...new Map(kRivit.map((r) => [r[1], r])).values()].sort((a, b) => b[3] - a[3]);
const ylin = [jarj[0][1], jarj[0][2]];
let v = await vastaa({ p, k: k.id, t: ylin[1].toLowerCase() });
vaita(`yleisin vastaus hyväksytään (${k.id}: ${ylin[1]})`, v.data && v.data.tila === "ok" && v.data.nimi === ylin[1], JSON.stringify(v.data).slice(0, 120));
vaita("yleisin vastaus antaa vähän pisteitä", v.data.pisteet <= 15, `${v.data.pisteet}`);
vaita("muiden vastauksia ei kerrota", Object.keys(v.data).sort().join() === "nimi,osuus,pisteet,tila");
const harvinainen = [jarj[Math.min(60, jarj.length - 1)][1], jarj[Math.min(60, jarj.length - 1)][2]];
const ennenIltaa = (await vastaa({ p, k: k.id, t: harvinainen[1] })).data.pisteet;
for (let i = 0; i < 25; i++) await vastaa({ p, k: k.id, t: harvinainen[1] });
v = await vastaa({ p, k: k.id, t: harvinainen[1] });
vaita("samasta vastauksesta samat pisteet koko päivän", v.data.pisteet === ennenIltaa, `${ennenIltaa} -> ${v.data.pisteet}`);
vaita("harvinaisempi antaa enemmän", v.data.tila === "ok" && v.data.pisteet > 15, `${harvinainen[1]} ${v.data.pisteet}`);
for (let i = 0; i < 3; i++) await vastaa({ p, k: k.id, t: ylin[1] });
const rivi = db.prepare("SELECT n FROM harv_paiva WHERE kysymys = ? AND nimi = ?").get(k.id, ylin[1]);
vaita("määrät kertyvät", rivi && rivi.n === 4, JSON.stringify(rivi));

// Vapaa peli
{
  const vapaa = async (n) => { const r = await palvelin.fetch(new Request("https://x/harvinainen/vapaa", { method: "POST", headers: { origin: PELI }, body: JSON.stringify({ n }) }), env, ctx); return { status: r.status, data: await r.json() }; };
  const tulevat = new Set();
  for (let i = -1; i <= H.VARAUS_PV; i++) for (const x of H.paivanKysymykset(kaikki, new Date(Date.now() + i * 86400000).toISOString().slice(0, 10), paivat)) tulevat.add(x.id);
  const nahdyt = [];
  let ok = true, toisto = false;
  for (let i = 0; i < 20; i++) {
    const { data } = await vapaa(nahdyt);
    ok = ok && data.kysymykset.length === 7 && data.kysymykset.every((x) => !tulevat.has(x.id) && Object.keys(x).join() === "id,k");
    toisto = toisto || data.kysymykset.some((x) => nahdyt.includes(x.id));
    nahdyt.push(...data.kysymykset.map((x) => x.id));
  }
  vaita("vapaa peli ei paljasta tulevia päiviä", ok);
  vaita("vapaassa pelissä kysymykset eivät toistu", !toisto && new Set(nahdyt).size === 140);
  const { data } = await vapaa(kaikki.map((x) => x.id));
  vaita("kun kaikki on nähty, alkaa alusta", data.alusta === true && data.kysymykset.length === 7);
  // 200 kierrosta peräkkäin kuten selain: sama kysymys ei tule pian uudestaan.
  let muisti = [], lyhin = Infinity, samantapaisia = 0;
  const vapaat = H.vapaatKysymykset(kaikki, p, paivat), viimeksi = new Map();
  for (let i = 0; i < 200; i++) {
    const ids = H.arvoKierros(vapaat, new Set(muisti)).kierros;
    const r = ids.flatMap(H.ryhmat);
    if (new Set(r).size !== r.length) samantapaisia++;
    for (const { id } of ids) { if (viimeksi.has(id)) lyhin = Math.min(lyhin, i - viimeksi.get(id)); viimeksi.set(id, i); }
    muisti = [...muisti.filter((id) => !ids.some((x) => x.id === id)), ...ids.map((x) => x.id)];
  }
  vaita("vapaassa pelissä kysymys palaa aikaisintaan 50 kierroksen päästä", lyhin >= 50, `${lyhin} (vapaita ${vapaat.length})`);
  vaita("vapaan pelin kierrokset ovat monipuolisia", samantapaisia <= 4, `${samantapaisia}/200`);
  const vk = kaikki.find((x) => x.id === nahdyt[0]);
  const paras = [...listanRivit(vk.l)].filter((r) => H.taytyy({ nimi: r[2], tagit: r[4] }, vk.e)).sort((a, b) => b[3] - a[3])[0];
  const v2 = await vastaa({ p: "vapaa", k: vk.id, t: paras[2] });
  vaita("vapaan pelin vastaus tarkistetaan", v2.data.tila === "ok" && v2.data.pisteet >= 10, JSON.stringify(v2.data));
  const huominen2 = H.paivanKysymykset(kaikki, new Date(Date.now() + 3 * 86400000).toISOString().slice(0, 10), paivat)[0];
  vaita("tulevan päivän kysymykseen ei voi vastata vapaassa pelissä", (await vastaa({ p: "vapaa", k: huominen2.id, t: "a" })).status === 400);
}

// Kirjoitusvirhe ja tunnistamaton
const pitka = jarj.map((r) => [r[1], r[2]]).find((x) => H.normalize(x[1]).length >= 12 && !x[1].includes("("));
if (pitka) {
  const n = H.normalize(pitka[1]);
  // Kaksi vierekkäistä eri kirjainta vaihtaa paikkaa.
  let i = 4;
  while (i < n.length - 2 && (n[i] === n[i + 1] || n[i] === " " || n[i + 1] === " ")) i++;
  const virhe = n.slice(0, i) + n[i + 1] + n[i] + n.slice(i + 2);
  const ennen = db.prepare("SELECT SUM(n) s FROM harv_paiva").get().s;
  v = await vastaa({ p, k: k.id, t: virhe });
  vaita(`kirjoitusvirheestä ehdotus ("${virhe}")`, v.data.tila === "ehdotus" && v.data.nimi === pitka[1], JSON.stringify(v.data).slice(0, 80));
  vaita("ehdotus ei tallennu", db.prepare("SELECT SUM(n) s FROM harv_paiva").get().s === ennen);
  const tuntemattomia = db.prepare("SELECT COUNT(*) AS n FROM harv_tuntematon").get().n;
  v = await vastaa({ p, k: k.id, t: virhe, e: 1 });
  vaita("hylätty ehdotus pyytää koko nimen ja jää ylläpitäjän luettavaksi", v.data.tila === "tarkenna" && db.prepare("SELECT COUNT(*) AS n FROM harv_tuntematon").get().n === tuntemattomia + 1);
  v = await vastaa({ p, k: k.id, t: virhe, v: 1 });
  vaita("vahvistettu ehdotus hyväksytään", v.data.tila === "ok" && v.data.nimi === pitka[1], JSON.stringify(v.data).slice(0, 80));
}
v = await vastaa({ p, k: k.id, t: "  Ei Tällaista <b>Vastausta</b> Ole\u0007 " });
vaita("tunnistamaton", v.data.tila === "tuntematon" && Object.keys(v.data).length === 1);
const t = db.prepare("SELECT * FROM harv_tuntematon ORDER BY rowid DESC").get();
vaita("tunnistamaton teksti tallentuu siistittynä", t && t.teksti === "ei tällaista bvastausta/b ole", JSON.stringify(t));

// Sopimaton: alkukirjainkysymys tai tagiehto
const kirjainK = kaikki.find((x) => x.id === "suomalaiset-alku-k");
vaita("ehtojen tarkistus", H.taytyy({ nimi: "Kaija Koo", tagit: "nainen" }, kirjainK.e) && !H.taytyy({ nimi: "Sanni", tagit: "nainen" }, kirjainK.e));
vaita("syy kerrotaan", H.syy({ nimi: "Sanni" }, kirjainK.e) === "ei ala K-kirjaimella");

v = await vastaa({ p, k: paivan[1].id, ohi: true });
vaita("ohitus ei kerro mitään", v.status === 400);

// Testisivu ja kelvottomat
await vastaa({ p, k: k.id, t: ylin[1] }, TESTI);
vaita("testisivun vastaukset erillään", db.prepare("SELECT n FROM harv_paiva WHERE kysymys = ?").get("testi:" + k.id).n === 1);
vaita("vieras osoite hylätään", (await vastaa({ p, k: k.id, t: "x" }, "https://huijari.example")).status === 403);
const eiPaivan = kaikki.find((x) => !paivan.some((y) => y.id === x.id) && !H.paivanKysymykset(kaikki, huominen, paivat).some((y) => y.id === x.id));
vaita("muun päivän kysymys hylätään", (await vastaa({ p, k: eiPaivan.id, t: "x" })).status === 400);
vaita("tuleva päivä hylätään", (await vastaa({ p: ylihuominen, k: k.id, t: "x" })).status === 400);
vaita("tyhjä vastaus hylätään", (await vastaa({ p, k: k.id, t: "  " })).status === 400);

// Hylätyn vastauksen ilmoitus oikeaksi
async function ilmoita(runko, origin = PELI) {
  const r = await palvelin.fetch(new Request("https://x/harvinainen/ilmoita", {
    method: "POST", headers: origin ? { origin } : {}, body: JSON.stringify(runko) }), env, ctx);
  return r.status;
}
await ilmoita({ k: k.id, t: "Uusi <b>Biisi" });
await ilmoita({ k: k.id, t: "uusi bbiisi" });
await ilmoita({ k: k.id, t: "uusi bbiisi" }, TESTI);
vaita("ilmoitukset lasketaan yhteen, testisivu erillään", JSON.stringify(db.prepare("SELECT kysymys, teksti, n FROM harv_ilmoitus ORDER BY n DESC").all().map((r) => [r.kysymys, r.teksti, r.n]))
  === JSON.stringify([[k.id, "uusi bbiisi", 2], ["testi:" + k.id, "uusi bbiisi", 1]]));
vaita("tuntematon kysymys ei paljastu eikä tallennu", (await ilmoita({ k: "ei-ole", t: "x" })) === 200 && db.prepare("SELECT COUNT(*) AS n FROM harv_ilmoitus").get().n === 2);
vaita("kelvoton ilmoitus hylätään", (await ilmoita({ k: k.id, t: " " })) === 400 && (await ilmoita({ k: k.id, t: "x" }, "https://huijari.example")) === 403);

// Päivän tulosjakauma
async function tulos(runko, origin = PELI) {
  const r = await palvelin.fetch(new Request("https://x/harvinainen/tulos", {
    method: "POST", headers: origin ? { origin } : {}, body: JSON.stringify(runko) }), env, ctx);
  return { status: r.status, data: r.status === 200 ? await r.json() : null };
}
await tulos({ p, pisteet: 120 });
await tulos({ p, pisteet: 125 });
const tj = await tulos({ p, pisteet: 700 });
vaita("tulokset koreihin", tj.data.n === 3 && JSON.stringify(tj.data.k) === "[[12,2],[70,1]]", JSON.stringify(tj.data));
vaita("liikaa pisteitä hylätään", (await tulos({ p, pisteet: 701 })).status === 400 && (await tulos({ p, pisteet: 1.5 })).status === 400);
await tulos({ p, pisteet: 300 }, TESTI);
const tg = await palvelin.fetch(new Request(`https://x/harvinainen/tulos?p=${p}`, { headers: { origin: TESTI } }), env, ctx);
vaita("testisivun tulokset erillään", (await tg.json()).n === 1);

// Eiliset vastaukset vaikuttavat tänään, ja yöajo ei muuta pisteitä.
{
  const eilen = new Date(Date.now() - 86400000).toISOString().slice(0, 10), vanha = new Date(Date.now() - 5 * 86400000).toISOString().slice(0, 10);
  const pisteet = async () => (await vastaa({ p, k: k.id, t: harvinainen[1] })).data.pisteet;
  const e = H.ennuste(k, jarj[Math.min(60, jarj.length - 1)][3]);
  const lisaa = db.prepare("INSERT INTO harv_paiva VALUES (?,?,?,?,?,?)");
  lisaa.run(k.id, eilen, harvinainen[0], harvinainen[1], e, 40);
  const jalkeen = await pisteet();
  vaita("eilisen vastaukset laskevat pisteitä", jalkeen < ennenIltaa, `${ennenIltaa} -> ${jalkeen}`);
  lisaa.run(k.id, vanha, harvinainen[0], harvinainen[1], e, 7);
  const ennenYota = await pisteet(), summa = () => db.prepare("SELECT (SELECT SUM(n) FROM harv_paiva) + COALESCE((SELECT SUM(n) FROM harv_vastaukset), 0) AS s").get().s;
  const s0 = summa();
  await palvelin.scheduled({}, env); await palvelin.scheduled({}, env);
  vaita("yöajo siirtää vanhat päivät kerran", summa() === s0 && db.prepare("SELECT n FROM harv_vastaukset").all().map((r) => r.n).join() === "7"
    && db.prepare("SELECT COUNT(*) AS n FROM harv_paiva WHERE paiva = ?").get(vanha).n === 0);
  vaita("yöajo ei muuta pisteitä", await pisteet() === ennenYota, `${ennenYota}`);
}

const oikeaNyt = Date.now;
Date.now = () => oikeaNyt() + 40 * 86400000;
await palvelin.scheduled({}, env);
vaita("ilmoitukset säilyvät 90 päivää", db.prepare("SELECT COUNT(*) AS n FROM harv_ilmoitus").get().n === 2);
vaita("tunnistamattomat poistuvat kuukauden jälkeen", db.prepare("SELECT COUNT(*) AS n FROM harv_tuntematon").get().n === 0);
vaita("vastausmäärät säilyvät", db.prepare("SELECT COUNT(*) AS n FROM harv_vastaukset").get().n > 0);
vaita("tulosjakaumat poistuvat kuukauden jälkeen", db.prepare("SELECT COUNT(*) AS n FROM harv_tulos").get().n === 0);
Date.now = oikeaNyt;

console.log(ok ? "LÄPI" : "HYLÄTTY");
process.exit(ok ? 0 : 1);
