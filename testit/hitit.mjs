/* Vapaan pelin Hitit-valinnan testit.
 *
 *   node testit/hitit.mjs             (projektin juuresta)
 *
 * Funktiot luetaan app.js:stä kuten muissakin testeissä. Tarkistaa että
 * katalogin hittimerkinnät ovat järkevät, että Hitit-sarja koostuu
 * valittujen vuosikymmenten hiteistä helpoimmasta vaikeimpaan, ettei sama
 * hitti toistu ennen kuin valinta on käyty läpi, ja ettei h-kenttä
 * vaikuta päivän biiseihin. */
import fs from "node:fs";
import { laskin } from "../scripts/arkisto.mjs";
const src = fs.readFileSync("app.js", "utf8");
const pala = (h) => { const m = src.match(h); if (!m) throw new Error("ei löytynyt " + h); return m[0]; };
const kaikki = JSON.parse(fs.readFileSync("katalogi.json", "utf8"));
const kat = kaikki.filter((s) => s.peli !== false);

const teePeli = (kaudet, pool = kat) => new Function(`
  const state = { pool: ${JSON.stringify(pool)}, used: new Set(),
                  genret: [], kaudet: ${JSON.stringify(kaudet)}, hitit: true };
  ${pala(/  const KAUDET = \[[\s\S]*?\n  \];/)}
  ${pala(/  const KAUSI_VANHA = [^\n]*/)}
  ${pala(/  KAUDET\.forEach\(\(k\) => \{ k\.nimi = [^\n]*/)}
  ${pala(/  function valitutKaudet\([\s\S]*?\n  \}/)}
  ${pala(/  function kausiNimi\([\s\S]*?\n  \}/)}
  ${pala(/  const GENRET = [^\n]*/)}
  ${pala(/  function valitutGenret\([\s\S]*?\n  \}/)}
  ${pala(/  function genreNimi\([\s\S]*?\n  \}/)}
  ${pala(/  function rajausNimi\(\) \{[\s\S]*?\n  \}/)}
  ${pala(/  const TIER_CYCLE = \[[^\]]*\];/)}
  ${pala(/  const DAILY_COUNT = \d+;/)}
  ${pala(/  function pickFreeSong\(tier\) \{[\s\S]*?\n  \}/)}
  ${pala(/  function pickHitit\(\) \{[\s\S]*?\n  \}/)}
  return { pickHitit, rajausNimi, KAUDET, state };`)();

let ok = true;
const vaita = (nimi, ehto, lisa = "") => {
  ok = ok && ehto;
  console.log((ehto ? "OK " : "EI ") + nimi + (lisa ? "  " + lisa : ""));
};

// 1. Katalogin merkinnät
const hitit = kat.filter((s) => s.h === 1);
vaita("katalogissa on hittejä", hitit.length >= 400, `${hitit.length}`);
vaita("vain arvattavat biisit ovat hittejä", kaikki.every((s) => !s.h || s.peli !== false));
vaita("h on aina 1 tai puuttuu", kaikki.every((s) => s.h === undefined || s.h === 1));
const { KAUDET } = teePeli([]);
for (const k of KAUDET) {
  const kaudella = kat.filter((s) => s.year >= (k.avain === "5070" ? 0 : k.alku) && s.year <= k.loppu);
  const h = kaudella.filter((s) => s.h === 1).length;
  vaita(`${k.nimi}: hittejä vähintään 30 ja enintään kolmannes`, h >= 30 && h <= kaudella.length / 3,
    `${h} / ${kaudella.length}`);
}

// 2. Sarja
for (const kaudet of [[], ["1990"], ["5070"], ["1980", "2020"]]) {
  const peli = teePeli(kaudet);
  const valitut = KAUDET.filter((k) => kaudet.includes(k.avain));
  const kaudella = (s) => !valitut.length || valitut.some((k) => s.year >= k.alku && s.year <= k.loppu);
  let oikein = true, jarjestys = true;
  for (let i = 0; i < 40; i++) {
    const sarja = peli.pickHitit();
    if (sarja.length !== 5 || !sarja.every((s) => s.h === 1 && kaudella(s))) oikein = false;
    if (!sarja.every((s, j) => j === 0 || sarja[j - 1].tier <= s.tier)) jarjestys = false;
  }
  const nimi = kaudet.length ? kaudet.join("+") : "kaikki";
  vaita(`${nimi}: viisi hittiä valituilta vuosikymmeniltä`, oikein);
  vaita(`${nimi}: helpoimmasta vaikeimpaan`, jarjestys);
}

// 3. Ei toistoa ennen kuin valinta on käyty läpi
{
  const peli = teePeli(["5070"]);
  const maara = kat.filter((s) => s.h === 1 && s.year <= 1979).length;
  const nahty = new Set();
  let toisto = false;
  for (let i = 0; i < Math.floor(maara / 5); i++) {
    for (const s of peli.pickHitit()) { if (nahty.has(s.id)) toisto = true; nahty.add(s.id); }
  }
  vaita(`50-70-luku: ${Math.floor(maara / 5)} sarjaa ilman toistoa`, !toisto);
  const jatko = peli.pickHitit();
  vaita("valinnan loputtua uusi kierros alkaa", jatko.length === 5);
}

// 4. Otsikko
vaita("otsikko: Hitit", teePeli([]).rajausNimi() === "Hitit");
vaita("otsikko: Hitit ja vuosikymmen", teePeli(["1990"]).rajausNimi() === "Hitit, 1990-luku",
  teePeli(["1990"]).rajausNimi());

// 5. Varasääntö: katalogi ilman hittejä antaa tavallisen sarjan eikä kaadu
{
  const ilman = kat.map(({ h, ...s }) => s);
  const sarja = teePeli([], ilman).pickHitit();
  vaita("ilman hittimerkintöjä tavallinen sarja", sarja.length === 5
    && sarja.map((s) => s.tier).join() === "1,2,3,4,5");
}

// 6. h-kenttä ei vaikuta päivän biiseihin
{
  const l = laskin(null);
  const tmp = "katalogi.json";
  const alkup = fs.readFileSync(tmp, "utf8");
  const lisaa = (k, n) => { const [y, m, d] = k.split("-").map(Number); return new Date(Date.UTC(y, m - 1, d + n)).toISOString().slice(0, 10); };
  const paivat = Array.from({ length: 200 }, (_, i) => lisaa("2026-12-21", i));
  const kanssa = paivat.map((k) => l.biisit(k).map((s) => s.id).join()).join(";");
  let ilman;
  try {
    fs.writeFileSync(tmp, alkup.replace(/,"h":1/g, ""));
    const l2 = laskin(null);
    ilman = paivat.map((k) => l2.biisit(k).map((s) => s.id).join()).join(";");
  } finally {
    fs.writeFileSync(tmp, alkup);
  }
  vaita("h-kenttä ei muuta päivän biisejä (200 päivää)", kanssa === ilman);
}

console.log(ok ? "\nLÄPI" : "\nHYLÄTTY");
process.exit(ok ? 0 : 1);
