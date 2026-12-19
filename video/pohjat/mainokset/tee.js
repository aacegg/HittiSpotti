const { chromium } = require('playwright');
const { spawn } = require('child_process');
(async () => {
  const [html, ulos] = process.argv.slice(2);
  const FPS = 30;
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  p.on('pageerror', e => console.log('VIRHE', e.message));
  await p.goto('file://' + __dirname + '/' + html);
  await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(500);
  const kesto = await p.evaluate(() => window.KESTO || KESTO);
  const ff = spawn('ffmpeg', ['-loglevel', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '17', '-preset', 'medium', '-movflags', '+faststart', __dirname + '/' + ulos]);
  ff.stderr.pipe(process.stderr);
  for (let i = 0; i < Math.round(kesto * FPS); i++) {
    await p.evaluate((t) => render(t), i / FPS);
    const buf = await p.screenshot({ type: 'jpeg', quality: 95 });
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
  }
  ff.stdin.end();
  await new Promise((r) => ff.on('close', r));
  await b.close();
})();
