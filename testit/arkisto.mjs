/* Arkisto: kiinnitetyt päivät, sivun rajat ja julkaisun tarkistus.
 *
 *   node testit/arkisto.mjs             (projektin juuresta)
 */
import fs from "node:fs";
import { execFileSync } from "node:child_process";
import { lueArkisto, laskin, menneet, teeSivu } from "../scripts/arkisto.mjs";

let ok = true;
const vaita = (nimi, ehto) => { ok = ok && ehto; console.log((ehto ? "OK " : "EI ") + nimi); };
const lisaa = (k, n) => {
  const [y, m, d] = k.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d + n)).toISOString().slice(0, 10);
};

const ark = lueArkisto();
const avaimet = Object.keys(ark.paivat);
vaita("arkisto alkaa pelin ensimmäisestä päivästä", avaimet[0] === "2026-09-03");
vaita("päivät ovat järjestyksessä ilman aukkoja",
  avaimet.every((k, i) => i === 0 || lisaa(avaimet[i - 1], 1) === k));
vaita("jokaisessa päivässä viisi biisiä tasoilla 1-5",
  avaimet.every((k) => ark.paivat[k].b.map((s) => s.taso).join() === "1,2,3,4,5"));
vaita("jokaisella biisillä nimi, artisti ja tunniste",
  avaimet.every((k) => ark.paivat[k].b.every((s) => s.id && s.a && s.t)));
vaita("päivän artisti on jokaisena päivänä 24.9. alkaen eikä ennen",
  avaimet.every((k) => (k >= "2026-09-24") === !!(ark.paivat[k].a && ark.paivat[k].a.n)));

// Laskin toimii nykyisellä koodilla ja antaa saman muodon kuin arkisto.
const l = laskin(null);
const huomenna = lisaa(avaimet.at(-1), 1);
const laskettu = l.biisit(huomenna);
vaita("laskin antaa viisi biisiä", laskettu.length === 5 && laskettu.every((s) => s.id && s.t));
vaita("laskin antaa päivän artistin", !!(l.artisti(huomenna) || {}).n);

// Sivulle ei tule kuluvaa eikä tulevaa päivää.
const tanaan = lisaa(avaimet.at(-1), 3);
const m = menneet(tanaan);
vaita("menneet loppuvat eiliseen", Object.keys(m).sort().at(-1) === lisaa(tanaan, -1));
vaita("kuluva päivä ei ole mukana", !(tanaan in m));
const sivu = teeSivu(tanaan);
vaita("sivulla ei ole kuluvaa päivää", !sivu.includes(`id="p-${tanaan}"`));
vaita("sivulla on eilinen", sivu.includes(`id="p-${lisaa(tanaan, -1)}"`));
vaita("pohjan kentät on täytetty", !/\{\{\w+\}\}/.test(sivu));

// Vielä pelattavan päivän artisti ei näy, vanhempi näkyy.
const menneetMaara = Number(fs.readFileSync("app.js", "utf8").match(/const ARTISTI_MENNEET = (\d+);/)[1]);
const pelattava = lisaa(tanaan, -menneetMaara);
const vanha = lisaa(tanaan, -menneetMaara - 1);
const osio = (k) => sivu.slice(sivu.indexOf(`id="p-${k}"`), sivu.indexOf("</article>", sivu.indexOf(`id="p-${k}"`)));
vaita("vielä pelattavan päivän artisti on piilossa",
  osio(pelattava).includes("vielä pelattavissa") && !osio(pelattava).includes("<strong>"));
vaita("vanhemman päivän artisti näkyy", osio(vanha).includes("<strong>"));

// Pelattujen karanteeni: viimeisen PELATUT_PV päivän biisit eivät palaa
// ikkunassa. Vaihtokohteiden loppuminen näkyisi tässä.
const appSrc = fs.readFileSync("app.js", "utf8");
const pAlku = appSrc.match(/const PELATUT_ALKU = dayIndex\("([\d-]+)"\);/)[1];
const pPv = Number(appSrc.match(/const PELATUT_PV = (\d+);/)[1]);
const pIdt = new Set([...appSrc.match(/const PELATUT_IDT = new Set\(\[([\s\S]*?)\]\)/)[1].matchAll(/\d+/g)].map((m) => Number(m[0])));
let palaa = 0;
for (let i = 0; i <= pPv; i++) for (const s of l.biisit(lisaa(pAlku, i))) if (pIdt.has(s.id)) palaa++;
vaita(`karanteenin ${pIdt.size} biisiä eivät palaa ${pPv} päivään (${pAlku} alkaen)`, palaa === 0);
const pelatut = new Set(avaimet.filter((k) => k >= lisaa(pAlku, -pPv) && k < pAlku).flatMap((k) => ark.paivat[k].b.map((s) => s.id)));
vaita("karanteeni kirjoitettu viimeisimmän kiinnityksen jälkeen (kiinnita ja karanteeni yhdessä)",
  avaimet.at(-1) === lisaa(pAlku, -1));
vaita("karanteenissa ovat kaikki ikkunaa edeltävät pelatut", [...pelatut].every((id) => pIdt.has(id)));

/* Julkaisupäivä kiinnitetty peliin: pelin laskema päivä on täsmälleen
 * arkiston päivä, joten julkaisu ei voi vaihtaa kesken päivän pelattavia
 * biisejä (22.12.2026 karanteenin uusi ikkuna olisi vaihtanut yhden). */
const kiinniPv = (appSrc.match(/const KIINNITETTY_PAIVA = "([\d-]*)";/) || [])[1];
vaita(`julkaisupäivä kiinnitetty peliin (${kiinniPv || "puuttuu"})`, kiinniPv === avaimet.at(-1));
if (kiinniPv && ark.paivat[kiinniPv]) {
  vaita("kiinnitetyn päivän biisit samat kuin arkistossa",
    l.biisit(kiinniPv).map((s) => s.id).join() === ark.paivat[kiinniPv].b.map((s) => s.id).join());
}

// Julkaisun tarkistus: tuotannon koodi laskee kiinnittämättömät menneet
// päivät samoin kuin nykyinen. Sama ajetaan julkaisussa.
// Vertailukohta on oletuksena origin/main. Julkaisuputki antaa edellisen
// julkaisun commitin (ARKISTO_VERTAA), koska siellä origin/main on jo uusi.
let tuotanto = null;
const vertaa = process.env.ARKISTO_VERTAA || "origin/main";
try { execFileSync("git", ["rev-parse", "--verify", "-q", `${vertaa}^{commit}`], { stdio: "ignore" }); tuotanto = vertaa; } catch {}

/* Menneet päivät täsmälleen samat kuin vertailukohdassa: arkisto ja
 * menneet() ovat videogeneraattorin ja arkistosivun lähde, joten yksikään
 * jo pelattu päivä ei saa vaihtua. Vertailu kattaa kaikki päivät
 * ensimmäisestä eiliseen: kiinnitetyt arkisto.json:sta ja kiinnittämättömät
 * kummankin version omalla laskennalla, samoin kuin menneet() ne kokoaa.
 * Lisäksi jokainen vertailukohdan kiinnittämä päivä, myös kuluva, on
 * arkisto.json:ssa sellaisenaan. */
if (tuotanto) {
  const tanaanFi = new Intl.DateTimeFormat("sv-SE", { timeZone: "Europe/Helsinki" }).format(new Date());
  const nyt = menneet(tanaanFi);
  const vanhaArk = JSON.parse(execFileSync("git", ["show", `${tuotanto}:arkisto.json`], { encoding: "utf8", maxBuffer: 64 * 1024 * 1024 })).paivat;
  const vanhaL = laskin(tuotanto);
  const vanhaPaiva = (k) => vanhaArk[k] || { b: vanhaL.biisit(k), a: vanhaL.artisti(k) || undefined };
  const sama = (x, y) => !!x && !!y
    && x.b.map((s) => s.id).join() === y.b.map((s) => s.id).join()
    && ((x.a && x.a.n) || "") === ((y.a && y.a.n) || "");
  const eri = [];
  for (let k = "2026-09-03"; k < tanaanFi; k = lisaa(k, 1)) if (!sama(nyt[k], vanhaPaiva(k))) eri.push(k);
  vaita(`menneet päivät samat kuin ${tuotanto}:ssa (${Object.keys(nyt).length} päivää)`
    + (eri.length ? `, eroaa ${eri.length}, ensimmäinen ${eri[0]}` : ""), eri.length === 0);
  const muuttuneet = Object.keys(vanhaArk).filter((k) => JSON.stringify(vanhaArk[k]) !== JSON.stringify(ark.paivat[k]));
  vaita(`kiinnitetyt päivät ennallaan (${tuotanto})` + (muuttuneet.length ? `, muuttunut ${muuttuneet[0]}` : ""),
    muuttuneet.length === 0);
}
if (tuotanto) {
  let tarkistus = true;
  try { execFileSync(process.execPath, ["scripts/arkisto.mjs", "tarkista", tuotanto], { stdio: "pipe" }); }
  catch { tarkistus = false; }
  vaita(`kiinnittämättömät päivät pysyvät (${tuotanto})`, tarkistus);
} else {
  console.log("-- origin/main puuttuu, julkaisun tarkistus ohitettu");
}

console.log(ok ? "\nLÄPI" : "\nHYLÄTTY");
process.exit(ok ? 0 : 1);
