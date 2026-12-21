// Piirtää videopohjan render(t)-funktiolla kuva kerrallaan ja koostaa kuvat
// ffmpegillä äänettömäksi mp4:ksi.
//
//   node video/renderoi.js <pohja.html> <data.json> <ulos.mp4> [kaappauskansio]
//
// data.json asetetaan sivulle window.DATA:ksi ennen latausta.
//
// Tarkistukset (video/TYYLI.md):
//  - turva-alue 1/3 s välein: näkyvä teksti tai kuva TikTokin painikkeiden alla
//  - tekstikoko 1/3 s välein: näkyvä teksti alle 40 px (ei luettava puhelimella)
//  - keskitys joka 1,5 s: sisällön keskikohta x = 540 ± 5 px. Kaappauskansio
//    annettuna samat hetket tallennetaan sinne kuvina (k-<t>.png).
// Rikkeet tulostetaan, ja keskitysrike kaataa ajon (paluuarvo 2).
const { chromium } = require("playwright");
const { spawn } = require("child_process");
const fs = require("fs");
const path = require("path");

(async () => {
  const [html, dataPolku, ulos, kaappaukset] = process.argv.slice(2);
  if (kaappaukset) fs.mkdirSync(kaappaukset, { recursive: true });
  const FPS = 30;
  const data = fs.readFileSync(dataPolku, "utf8");
  const selain = await chromium.launch();
  const sivu = await selain.newPage({ viewport: { width: 1080, height: 1920 } });
  let virhe = null;
  sivu.on("pageerror", (e) => { virhe = e; console.error("VIRHE", e.message); });
  await sivu.addInitScript(`window.DATA = ${data};`);
  // Tarkistusfunktiot sivun omiksi, jotta ne näkevät toisensa.
  await sivu.addInitScript([mustealueet, turvaAlue, keskitys, pienetTekstit].map((f) => `window.${f.name} = ${f};`).join("\n"));
  await sivu.goto("file://" + path.resolve(html));
  await sivu.evaluate(() => document.fonts.ready);
  await sivu.evaluate(() => Promise.all([...document.images].map((i) => i.decode().catch(() => {}))));
  await sivu.waitForTimeout(300);
  if (virhe) process.exit(1);
  const kesto = await sivu.evaluate(() => KESTO);
  const ff = spawn("ffmpeg", ["-loglevel", "error", "-y", "-f", "image2pipe", "-framerate", String(FPS), "-c:v", "mjpeg", "-i", "-",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium", ulos]);
  ff.stderr.pipe(process.stderr);
  const n = Math.round(kesto * FPS);
  const rikkeet = new Map(), pienet = new Map();
  let keskitysVirheita = 0;
  for (let i = 0; i < n; i++) {
    await sivu.evaluate((t) => render(t), i / FPS);
    if (i % 10 === 0) {
      for (const r of await sivu.evaluate("turvaAlue()")) if (!rikkeet.has(r)) rikkeet.set(r, i / FPS);
      for (const r of await sivu.evaluate("pienetTekstit()")) if (!pienet.has(r)) pienet.set(r, i / FPS);
    }
    if (i % 45 === 0) {
      const m = await sivu.evaluate("keskitys()");
      const ok = !m.virheet.length && (m.x === null || Math.abs(m.x - 540) <= 5);
      if (!ok) keskitysVirheita++;
      console.error(`KESKITYS ${(i / FPS).toFixed(1).padStart(5)} s: x ${m.x === null ? "-" : m.x.toFixed(1)}`
        + ` y ${m.y0}-${m.y1}${ok ? "" : "  RIKE " + m.virheet.join("; ")}`);
      if (kaappaukset) await sivu.screenshot({ path: path.join(kaappaukset, `k-${(i / FPS).toFixed(1).padStart(4, "0")}.png`) });
    }
    const kuva = await sivu.screenshot({ type: "jpeg", quality: 92 });
    if (!ff.stdin.write(kuva)) await new Promise((r) => ff.stdin.once("drain", r));
    if (i % 150 === 0) process.stderr.write(`  kuva ${i}/${n}\n`);
  }
  ff.stdin.end();
  const koodi = await new Promise((r) => ff.on("close", r));
  for (const [r, t] of rikkeet) console.error(`TURVA-ALUE ${t.toFixed(1)} s: ${r}`);
  for (const [r, t] of pienet) console.error(`PIENI TEKSTI ${t.toFixed(1)} s: ${r}`);
  await selain.close();
  if (virhe || koodi) process.exit(1);
  if (keskitysVirheita) { console.error(`Keskitys pettää ${keskitysVirheita} kaappauksessa.`); process.exit(2); }
})();

// Näkyvien tekstien ja kuvien musteen rajat (piilotettu ylivuoto rajattuna).
function mustealueet() {
  const nakyva = (el) => {
    for (let e = el; e && e !== document.body; e = e.parentElement) {
      const cs = getComputedStyle(e);
      if (cs.display === "none" || cs.visibility === "hidden" || parseFloat(cs.opacity) < 0.3) return false;
    }
    return true;
  };
  const out = [];
  for (const el of document.body.querySelectorAll("*")) {
    const teksti = [...el.childNodes].some((c) => c.nodeType === 3 && c.textContent.trim());
    if (!(teksti || el.tagName === "IMG") || !nakyva(el)) continue;
    const e = el.getBoundingClientRect();
    let r = e;
    if (teksti) {
      const rg = document.createRange();
      rg.selectNodeContents(el);
      const t = rg.getBoundingClientRect();
      r = { left: Math.max(t.left, e.left), top: Math.max(t.top, e.top), right: Math.min(t.right, e.right), bottom: Math.min(t.bottom, e.bottom) };
    }
    if (r.right - r.left <= 0 || r.bottom - r.top <= 0) continue;
    out.push({ el, r });
  }
  return out;
}

// TikTokin turva-alue (video/TYYLI.md): yläreuna y < 280, alareuna y > 1600 ja
// oikea reuna x > 880 kun y on 900-1680 jäävät painikkeiden alle. Palauttaa
// kuvaukset näkyvistä teksteistä ja kuvista, jotka ulottuvat niille.
function turvaAlue() {
  const out = [];
  for (const { el, r } of mustealueet()) {
    const ala = Math.max(r.top, 900) < Math.min(r.bottom, 1680);
    if (r.top < 280 || r.bottom > 1600 || (r.right > 880 && ala)) {
      // Ei tekstiä viestiin: se voi olla biisin nimi, eikä nimiä tulosteta lokiin.
      out.push(`${el.id || el.className || el.tagName} `
        + `(${Math.round(r.left)},${Math.round(r.top)})-(${Math.round(r.right)},${Math.round(r.bottom)})`);
    }
  }
  return out;
}

// Näkyvät tekstit, joiden piirretty fonttikoko (skaalaus mukaan lukien) on
// alle 40 px. Ei tekstiä viestiin, vain elementin tunniste ja koko.
function pienetTekstit() {
  const out = [];
  for (const { el } of mustealueet()) {
    if (el.tagName === "IMG") continue;
    const koko = parseFloat(getComputedStyle(el).fontSize);
    const sk = el.offsetWidth ? el.getBoundingClientRect().width / el.offsetWidth : 1;
    if (koko * sk < 39.5) out.push(`${el.id || el.className || el.tagName} ${Math.round(koko * sk)} px`);
  }
  return out;
}

// Sisällön keskikohta: kaiken näkyvän musteen yhteinen vaakakeskikohta, sekä
// jokainen keskitetty teksti ja kuva erikseen. Vasemmalle tasatut rivit
// (ylätunniste, tulostaulun rivit) ja .ryhma-luokalla merkityt
// vierekkäiset kokonaisuudet (iltavideon parit, ruudukot) mitataan
// laatikkonsa mukaan.
function keskitys() {
  const alueet = mustealueet();
  const virheet = [];
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
  const ryhmat = new Set();
  for (const { el, r } of alueet) {
    x0 = Math.min(x0, r.left); x1 = Math.max(x1, r.right); y0 = Math.min(y0, r.top); y1 = Math.max(y1, r.bottom);
    // Rivissä olevat osat mitataan kokonaisuutena, ja tekstin sisäiset
    // korostukset (b, small) kuuluvat isäntäänsä, joka mitataan jo.
    const ryhma = el.closest(".ylarivi, .rivi, .tikkaat, .ryhma");
    if (ryhma) { ryhmat.add(ryhma); continue; }
    if (el.tagName !== "IMG" && getComputedStyle(el).display === "inline") continue;
    const kx = (r.left + r.right) / 2;
    if (Math.abs(kx - 540) > 5) virheet.push(`${el.id || el.className || el.tagName} x ${kx.toFixed(0)}`);
  }
  for (const g of ryhmat) {
    const r = g.getBoundingClientRect(), kx = (r.left + r.right) / 2;
    if (Math.abs(kx - 540) > 5) virheet.push(`${g.id || g.className} x ${kx.toFixed(0)}`);
  }
  if (x0 === Infinity) return { x: null, y0: "-", y1: "-", virheet };
  return { x: (x0 + x1) / 2, y0: Math.round(y0), y1: Math.round(y1), virheet };
}
