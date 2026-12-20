// Piirtää videopohjan render(t)-funktiolla kuva kerrallaan ja koostaa kuvat
// ffmpegillä äänettömäksi mp4:ksi.
//
//   node video/renderoi.js <pohja.html> <data.json> <ulos.mp4>
//
// data.json asetetaan sivulle window.DATA:ksi ennen latausta.
const { chromium } = require("playwright");
const { spawn } = require("child_process");
const fs = require("fs");
const path = require("path");

(async () => {
  const [html, dataPolku, ulos] = process.argv.slice(2);
  const FPS = 30;
  const data = fs.readFileSync(dataPolku, "utf8");
  const selain = await chromium.launch();
  const sivu = await selain.newPage({ viewport: { width: 1080, height: 1920 } });
  let virhe = null;
  sivu.on("pageerror", (e) => { virhe = e; console.error("VIRHE", e.message); });
  await sivu.addInitScript(`window.DATA = ${data};`);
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
  const rikkeet = new Map();
  for (let i = 0; i < n; i++) {
    await sivu.evaluate((t) => render(t), i / FPS);
    if (i % 10 === 0) {
      for (const r of await sivu.evaluate(turvaAlue)) if (!rikkeet.has(r)) rikkeet.set(r, i / FPS);
    }
    const kuva = await sivu.screenshot({ type: "jpeg", quality: 92 });
    if (!ff.stdin.write(kuva)) await new Promise((r) => ff.stdin.once("drain", r));
    if (i % 150 === 0) process.stderr.write(`  kuva ${i}/${n}\n`);
  }
  ff.stdin.end();
  const koodi = await new Promise((r) => ff.on("close", r));
  for (const [r, t] of rikkeet) console.error(`TURVA-ALUE ${t.toFixed(1)} s: ${r}`);
  await selain.close();
  if (virhe || koodi) process.exit(1);
})();

// TikTokin turva-alue (video/TYYLI.md): yläreuna y < 280, alareuna y > 1600 ja
// oikea reuna x > 880 kun y on 900-1680 jäävät painikkeiden alle. Palauttaa
// kuvaukset näkyvistä teksteistä ja kuvista, jotka ulottuvat niille.
function turvaAlue() {
  const out = [];
  const nakyva = (el) => {
    for (let e = el; e && e !== document.body; e = e.parentElement) {
      const cs = getComputedStyle(e);
      if (cs.display === "none" || cs.visibility === "hidden" || parseFloat(cs.opacity) < 0.3) return false;
    }
    return true;
  };
  for (const el of document.body.querySelectorAll("*")) {
    const teksti = [...el.childNodes].some((c) => c.nodeType === 3 && c.textContent.trim());
    if (!(teksti || el.tagName === "IMG") || !nakyva(el)) continue;
    let r;
    if (teksti) {
      const rg = document.createRange();
      rg.selectNodeContents(el);
      // Ylivuoto voi olla piilotettu (text-overflow), joten rajataan elementin laatikkoon.
      const t = rg.getBoundingClientRect(), e = el.getBoundingClientRect();
      const l = Math.max(t.left, e.left), y = Math.max(t.top, e.top);
      r = { left: l, top: y, right: Math.min(t.right, e.right), bottom: Math.min(t.bottom, e.bottom) };
      r.width = r.right - r.left; r.height = r.bottom - r.top;
    } else r = el.getBoundingClientRect();
    if (r.width <= 0 || r.height <= 0) continue;
    if (!r.width || !r.height) continue;
    const ala = Math.max(r.top, 900) < Math.min(r.bottom, 1680);
    if (r.top < 280 || r.bottom > 1600 || (r.right > 880 && ala)) {
      // Ei tekstiä viestiin: se voi olla biisin nimi, eikä nimiä tulosteta lokiin.
      out.push(`${el.id || el.className || el.tagName} `
        + `(${Math.round(r.left)},${Math.round(r.top)})-(${Math.round(r.right)},${Math.round(r.bottom)})`);
    }
  }
  return out;
}
