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
  for (let i = 0; i < n; i++) {
    await sivu.evaluate((t) => render(t), i / FPS);
    const kuva = await sivu.screenshot({ type: "jpeg", quality: 92 });
    if (!ff.stdin.write(kuva)) await new Promise((r) => ff.stdin.once("drain", r));
    if (i % 150 === 0) process.stderr.write(`  kuva ${i}/${n}\n`);
  }
  ff.stdin.end();
  const koodi = await new Promise((r) => ff.on("close", r));
  await selain.close();
  if (virhe || koodi) process.exit(1);
})();
