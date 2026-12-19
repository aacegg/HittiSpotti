const { chromium } = require('playwright');
(async () => {
  const [html, ...ajat] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  p.on('pageerror', e => console.log('VIRHE', e.message));
  await p.goto('file://' + __dirname + '/' + html);
  await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(400);
  const kuvat = [];
  for (const t of ajat) { await p.evaluate((t) => render(t), Number(t)); const f = `${__dirname}/s-${html}-${t}.png`; await p.screenshot({ path: f }); kuvat.push(f); }
  await b.close();
  const { execFileSync } = require('child_process');
  const args = ['-loglevel', 'error', '-y']; kuvat.forEach((k) => args.push('-i', k));
  args.push('-filter_complex', kuvat.map((_, i) => `[${i}]scale=300:533[v${i}]`).join(';') + ';' + kuvat.map((_, i) => `[v${i}]`).join('') + `hstack=${kuvat.length}`, `${__dirname}/kontakti-${html}.png`);
  execFileSync('ffmpeg', args);
})();
