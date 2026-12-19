// Mainosvideoiden yhteinen pohja: ajastus, tausta, puhelin, tekstit ja loppukortti.
const W = 1080, H = 1920;
const $ = (id) => document.getElementById(id);
const clamp = (x) => Math.max(0, Math.min(1, x));
const ease = (x) => 1 - Math.pow(1 - clamp(x), 3);
const easeIO = (x) => { x = clamp(x); return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
const pomppu = (x) => { x = clamp(x); const c = 1.70158; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
const sisaan = (t, a, d = .45) => ease((t - a) / d);
const ulos = (t, b, d = .35) => 1 - clamp((t - b) / d);
const nakyy = (t, a, b, d = .4) => Math.min(sisaan(t, a, d), ulos(t, b, d * .8));
const VARIT = ["#5ecf9a", "#bcd14a", "#f5b32e", "#ff8a4c", "#ff5f6d"];

function aseta(el, op, y = 0, sk = 1, x = 0, rot = 0) {
  el = typeof el === "string" ? $(el) : el;
  el.style.opacity = op;
  el.style.transform = `translate(${x}px, ${y}px) scale(${sk}) rotate(${rot}deg)`;
}

/* Tausta: pelin viiden palkin merkki isona alareunassa, sykkii tahdissa.
 * Pelin omat tasovärit, hillitysti, jotta ruutu on brändin näköinen
 * mutta sisältö pysyy pääosassa. */
function tausta(t, bpm, voima = 1) {
  const g = $("tausta").getContext("2d");
  g.clearRect(0, 0, W, H);
  const isku = (t * bpm / 60) % 1;
  const syke = Math.exp(-isku * 5);
  const korkeudet = [.42, .74, 1, .6, .84];
  const lev = 150, vali = 36, x0 = (W - (5 * lev + 4 * vali)) / 2;
  g.globalAlpha = .13 * voima;
  korkeudet.forEach((k, i) => {
    const vaihe = Math.sin(t * 2.1 + i * 1.3) * .08 + syke * .06 * (i % 2 ? 1 : .6);
    const h = (k + vaihe) * 620;
    const x = x0 + i * (lev + vali), y = H + 60 - h;
    g.fillStyle = VARIT[i];
    g.beginPath(); g.roundRect(x, y, lev, h + 100, 75); g.fill();
  });
  g.globalAlpha = 1;
}

function rengas(el, t, alku, loppu, vari = "#5ecf9a", koko0 = 330, kasvu = 110) {
  const vaihe = ((t - alku) % .8) / .8;
  const paalla = t > alku && t < loppu;
  const koko = koko0 + vaihe * kasvu;
  el.style.width = el.style.height = koko + "px";
  el.style.margin = `${-koko / 2}px 0 0 ${-koko / 2}px`;
  el.style.borderColor = vari;
  el.style.opacity = paalla ? (1 - vaihe) * .9 : 0;
}

function napautus(el, t, aika, x, y) {
  const nt = (t - aika) / .6;
  el.style.left = x + "px"; el.style.top = y + "px";
  el.style.opacity = nt > 0 && nt < 1 ? 1 - nt : 0;
  el.style.transform = `scale(${.4 + nt * 1.1})`;
}
