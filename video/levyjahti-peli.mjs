// Nauhoittaa oikeaa Levyjahtia (harvinainen.html) puhelimen näkymässä kuva kerrallaan
// ja koostaa kuvat äänettömäksi mp4:ksi. Pelikuvan päälle piirretään vain videon oma
// tekstikerros (levyjahti-peli.js): ylätunniste, tekstitys, tilastot ja loppukehote.
//
//   node video/levyjahti-peli.mjs <kasikirjoitus.json> <ulos.mp4> [kaappauskansio]
//
// Peli ladataan repon tiedostoista samaan tapaan kuin testisivulla, mutta sen
// palvelinkutsut ohjataan tähän prosessiin: palvelin/index.js ajetaan muistissa
// olevaa SQLite-kantaa vasten. Mitään ei lähetetä tuotannon tilastoihin eikä
// kävijälaskuriin, ja sivun yritys hakea muuta ulkopuolista osoitetta kaataa ajon.
// Kantaan kylvetään käsikirjoituksen rivit (kysymyksen oikeat vastausmäärät D1:stä),
// joten peli antaa samat pisteet ja tasot kuin oikeassa pelissä.
//
// Aika: Playwrightin kello (Date, ajastimet, requestAnimationFrame, performance) ja
// CSS-animaatiot ajetaan virtuaaliajassa 1/30 s kerrallaan, joten nauhoitus on tasainen
// koneen nopeudesta riippumatta. "hyppy"-toimi siirtää pelin kelloa ilman kuvia (leikkaus).
//
// Käsikirjoitus:
//   { pvm, kysymys, kysymysolio, maara, rivit: [{vastaus, nimi, e, n}], kesto, korkeus,
//     alku: [toimet ennen ensimmäistä kuvaa], toimet: [{t, a, ...}], peitto: {...} }
// kysymysolio: videon oma esimerkkikysymys (ei pankissa), lisätään palvelimen kysymyksiin.
// Toimet: aloita, kirjoita {teksti, nopeus}, syota {teksti} (heti), vastaa, seuraava, vapaa,
// hyppy {s}, odota {s}, lataa (sivu alusta alkunäkymään).
// Tulossivun vertailu muihin pelaajiin jätetään pois (/harvinainen/tulos ei vastaa), koska
// muistissa olevassa kannassa ei ole muita pelaajia ja vertailu olisi keksitty.
// Tarkistukset (video/TYYLI.md) koskevat videon omaa tekstikerrosta: turva-alue,
// vähintään 40 px teksti ja 100 px vasemmasta reunasta. Rike kaataa ajon (paluuarvo 2).
// Mitään kysymyksiä, vastauksia tai nimiä ei tulosteta.
import fs from "node:fs";
import path from "node:path";
import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import { DatabaseSync } from "node:sqlite";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");
const JUURI = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..") + "/";
const PALVELIN = "https://hittispotti-tilastot.hittispotti.workers.dev";
const TESTISIVU = "https://hittispotti-testi.hittispotti.workers.dev";
const SIVU = "http://localhost:8765/";
const FPS = 30, LEVEYS = 360, SKAALA = 3;

const [kasikirjoitus, ulos, kaappaukset] = process.argv.slice(2);
const K = JSON.parse(fs.readFileSync(kasikirjoitus, "utf8"));
const KORKEUS = K.korkeus || 540;
if (kaappaukset) fs.mkdirSync(kaappaukset, { recursive: true });

// ------------------------------------------------------------- palvelin muistissa
const db = new DatabaseSync(":memory:");
for (const m of ["migraatio-harvinainen.sql", "migraatio-joulu.sql", "migraatio-palaute.sql"]) {
  db.exec(fs.readFileSync(JUURI + "palvelin/" + m, "utf8"));
}
const D1 = {
  prepare(sql) {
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
// Videon päivä kiinnitetään yhteen kysymykseen (paivat.json), ja sivulle annetaan siitä
// K.maara kappaletta: sama kysymys monta kertaa, jotta siihen voi vastata eri vastauksilla.
const paivat = K.kysymys ? { [K.pvm]: Array(7).fill(K.kysymys) } : {};
const HARV = {
  async fetch(req) {
    const nimi = new URL(req.url).pathname.slice(1);
    if (nimi === "paivat.json") return new Response(JSON.stringify(paivat));
    if (nimi === "kysymykset.json" && K.kysymysolio) {
      const d = JSON.parse(fs.readFileSync(JUURI + "palvelin/harvinainen/kysymykset.json", "utf8"));
      d.kysymykset.push(K.kysymysolio);
      return new Response(JSON.stringify(d));
    }
    const p = JUURI + "palvelin/harvinainen/" + nimi;
    return fs.existsSync(p) ? new Response(fs.readFileSync(p)) : new Response("", { status: 404 });
  },
};
globalThis.caches = { default: { match: async () => null, put: async () => {} } };
const { default: palvelin } = await import(JUURI + "palvelin/index.js");
const env = { DB: D1, HARV }, ctx = { waitUntil() {} };
if (K.kysymys) {
  const lisaa = db.prepare("INSERT INTO harv_vastaukset (kysymys, vastaus, nimi, e, n) VALUES (?, ?, ?, ?, ?)");
  for (const r of K.rivit || []) lisaa.run("testi:" + K.kysymys, r.vastaus, r.nimi, r.e, r.n);
}

// ------------------------------------------------------------- selain
const TYYPIT = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml",
  ".json": "application/json", ".woff2": "font/woff2", ".png": "image/png" };
const selain = await chromium.launch();
const sivu = await selain.newPage({
  viewport: { width: LEVEYS, height: KORKEUS }, deviceScaleFactor: SKAALA, isMobile: true, hasTouch: true,
  colorScheme: "dark", reducedMotion: "no-preference", locale: "fi-FI", timezoneId: "Europe/Helsinki",
});
let virhe = null;
sivu.on("pageerror", (e) => { virhe = e; console.error("VIRHE sivulla:", e.message); });
await sivu.route("**/*", async (r) => {
  const u = r.request().url();
  if (u.startsWith(PALVELIN)) {
    const q = r.request();
    const otsakkeet = { origin: TESTISIVU, "content-type": q.headers()["content-type"] || "text/plain" };
    const runko = q.method() === "POST" ? q.postData() : undefined;
    const polku = u.slice(PALVELIN.length);
    if (polku.startsWith("/harvinainen/tulos")) return r.fulfill({ status: 503, headers: { "access-control-allow-origin": "*" }, body: "" });
    const res = await palvelin.fetch(new Request(PALVELIN + polku, { method: q.method(), headers: otsakkeet, body: runko }), env, ctx);
    let body = Buffer.from(await res.arrayBuffer());
    if (polku.startsWith("/harvinainen/paiva") && K.maara && res.status === 200) {
      const d = JSON.parse(body.toString());
      d.kysymykset = d.kysymykset.slice(0, K.maara);
      body = Buffer.from(JSON.stringify(d));
    }
    return r.fulfill({ status: res.status, headers: { "access-control-allow-origin": "*", "content-type": "application/json" }, body });
  }
  if (u.startsWith(SIVU)) {
    let p = JUURI + decodeURIComponent(new URL(u).pathname.slice(1));
    if (p.endsWith("/")) p += "index.html";
    if (new URL(u).pathname.startsWith("/video-fontit/")) p = JUURI + "video/fontit/" + path.basename(p);
    if (!fs.existsSync(p)) return r.fulfill({ status: 404, body: "" });
    return r.fulfill({ status: 200, headers: { "content-type": TYYPIT[path.extname(p)] || "application/octet-stream" }, body: fs.readFileSync(p) });
  }
  console.error("Estetty ulkoinen pyyntö:", new URL(u).hostname);
  virhe = virhe || new Error("ulkoinen pyyntö");
  return r.abort();
});
// Pelin fontti on system-ui eli puhelimen oma fontti. Nauhoitus näyttää sen kuten
// Android-puhelin (Roboto); tämän koneen system-ui olisi Inter, jota videoissa ei käytetä.
await sivu.addInitScript(() => {
  try { localStorage.clear(); } catch { /* tyhjä */ }
  const tyyli = document.createElement("style");
  tyyli.textContent = `
    @font-face { font-family: "Roboto"; font-weight: 100 900; src: url(/video-fontit/roboto-latin.woff2) format("woff2");
      unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD; }
    @font-face { font-family: "Roboto"; font-weight: 100 900; src: url(/video-fontit/roboto-latin-ext.woff2) format("woff2");
      unicode-range: U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+0304, U+0308, U+0329, U+1D00-1DBF, U+1E00-1E9F, U+1EF2-1EFF, U+2020, U+20A0-20AB, U+20AD-20C0, U+2113, U+2C60-2C7F, U+A720-A7FF; }
    :root { --sans: "Roboto", "Noto Color Emoji", sans-serif !important; }
    /* Videossa sama kysymys annetaan kahdesti: kysymyslaskuri, edistymispalkki,
       enimmäispisteet ja putki eivät vastaisi oikeaa peliä, joten ne piilotetaan. */
    #h-numero, #h-edistys, #h-maksimi, #h-tulos-putki, #h-alku-putki { visibility: hidden !important; }`;
  document.addEventListener("DOMContentLoaded", () => document.head.appendChild(tyyli));
});
await sivu.addInitScript(`window.VP = ${JSON.stringify(K.peitto || {})}; window.VP_KORKEUS = ${KORKEUS};`);
await sivu.addInitScript({ path: JUURI + "video/pohjat/automaatti/levyjahti-peli.js" });
// Pelin kello alkaa käsikirjoituksen päivän keskipäivästä ja seisoo, kunnes sitä siirretään.
const ALKU = Date.parse(`${K.pvm}T12:00:00+02:00`);
await sivu.clock.install({ time: ALKU });
await sivu.clock.pauseAt(ALKU + 1000);
await sivu.goto(`${SIVU}harvinainen.html?kokeile&p=${K.pvm}`);
const nuku = (ms) => new Promise((r) => setTimeout(r, ms));
async function odotaEhto(f, ms = 4000) {
  for (let i = 0; i < ms / 10; i++) { if (await sivu.evaluate(f)) return; await nuku(10); }
  throw new Error("Peli ei vastannut ajoissa.");
}
await odotaEhto(() => document.fonts.status === "loaded" && document.getElementById("h-lataus").hidden);
await sivu.evaluate(() => document.fonts.ready);

// ------------------------------------------------------------- toimet
const kirjoitukset = [];
async function toimi(x, t) {
  if (x.a === "aloita") await sivu.click("#h-aloita");
  else if (x.a === "vapaa") await sivu.click("#h-vapaa");
  else if (x.a === "seuraava") await sivu.click("#h-seuraava");
  else if (x.a === "syota") { await sivu.focus("#h-kentta"); await sivu.keyboard.insertText(x.teksti); }
  else if (x.a === "lataa") {
    // Sivu alusta (alkunäkymä): selaimen muisti tyhjennetään, kello jatkaa samaa aikaa.
    await sivu.goto(`${SIVU}harvinainen.html?kokeile&p=${K.pvm}`);
    await odotaEhto(() => document.fonts.status === "loaded" && document.getElementById("h-lataus").hidden);
    await sivu.evaluate(() => window.vpSynkronoi());
  } else if (x.a === "kirjoita") { await sivu.focus("#h-kentta"); kirjoitukset.push({ ...x, t, n: 0 }); }
  else if (x.a === "vastaa") {
    await sivu.evaluate(() => document.getElementById("h-lomake").requestSubmit());
    // Palvelinvastaus tulee oikeassa ajassa: odotetaan se, jotta tulos on joka kerta sama.
    await odotaEhto(() => !document.getElementById("h-lomake").classList.contains("h-odottaa"));
  } else if (x.a === "hyppy") await sivu.clock.runFor(Math.round(x.s * 1000));
  else if (x.a === "odota") { for (let i = 0; i < x.s * FPS; i++) await askel(); }
  else throw new Error("Tuntematon toimi " + x.a);
}
async function askel() {
  await sivu.clock.runFor(1000 / FPS);
  await sivu.evaluate(() => window.vpSynkronoi());
}
for (const x of K.alku || []) await toimi(x, 0);
await sivu.evaluate(() => window.vpSynkronoi());

const ff = spawn("ffmpeg", ["-loglevel", "error", "-y", "-f", "image2pipe", "-framerate", String(FPS), "-c:v", "mjpeg", "-i", "-",
  "-vf", `pad=1080:1920:0:0:color=${K.tausta || "#0a0908"}`,
  "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium", ulos]);
ff.stderr.pipe(process.stderr);
const kirjoita = (b) => new Promise((ok) => (ff.stdin.write(b) ? ok() : ff.stdin.once("drain", ok)));

const toimet = [...(K.toimet || [])].sort((a, b) => a.t - b.t);
const n = Math.round(K.kesto * FPS);
let rikkeita = 0;
const nahdyt = new Set();
for (let i = 0; i < n; i++) {
  const t = i / FPS;
  while (toimet.length && toimet[0].t <= t + 1e-6) await toimi(toimet.shift(), t);
  for (const k of kirjoitukset) {
    const kpl = Math.min(k.teksti.length, Math.floor((t - k.t) * (k.nopeus || 9)) + 1);
    if (kpl > k.n) { await sivu.keyboard.insertText(k.teksti.slice(k.n, kpl)); k.n = kpl; }
  }
  await sivu.evaluate((t) => window.vpPiirra(t), t);
  const kuva = await sivu.screenshot({ type: "jpeg", quality: 92, caret: "hide" });
  if (virhe) break;
  await kirjoita(kuva);
  if (i % 10 === 0) {
    for (const r of await sivu.evaluate(() => window.vpTarkista())) {
      if (nahdyt.has(r.avain)) continue;
      nahdyt.add(r.avain);
      rikkeita++;
      console.error(`${r.laji} ${t.toFixed(1)} s: ${r.kuvaus}`);
    }
  }
  if (kaappaukset && i % 45 === 0) fs.writeFileSync(path.join(kaappaukset, `k-${t.toFixed(1).padStart(4, "0")}.png`), await sivu.screenshot({ caret: "hide" }));
  await askel();
}
ff.stdin.end();
await new Promise((r) => ff.on("close", r));
await selain.close();
if (virhe) process.exit(1);
process.exit(rikkeita ? 2 : 0);
