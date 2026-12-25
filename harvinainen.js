/* Levyjahti (tiedostoissa harvinainen): Krillionin tapainen musiikkipeli. Seitsemän kysymystä
 * päivässä, 25 sekuntia kysymystä kohti. Pelaaja kirjoittaa vastauksen
 * itse, ja pisteet tulevat siitä, kuinka harva muu keksii saman: yleisin
 * oikea vastaus 10 p, harvinaisin 100 p.
 *
 * Tämä tiedosto on pelkkä käyttöliittymä. Kysymykset, hyväksytyt vastaukset
 * ja pisteytys ovat palvelimella (palvelin/harvinainen.js), jotta
 * vastauksia ja tulevia kysymyksiä ei näe selaimesta etukäteen:
 *   GET  /harvinainen/paiva?p=   päivän kysymysten tekstit
 *   POST /harvinainen/vapaa      { n } -> vapaan pelin kierros, n = jo nähdyt
 *   POST /harvinainen/ilmoita    { k, t } -> hylätty vastaus oli pelaajan mielestä oikein
 *   POST /harvinainen/vastaa     { p, k, t } -> ok / eisovi / tuntematon
 * Muiden vastauksia ei näytetä koskaan, vain oma vastaus, sen taso ja pisteet.
 *
 * Samasta vastauksesta saa koko päivän samat pisteet. Pisteet lukittuvat ja tallentuvat selaimeen, joten sivun
 * voi sulkea kesken ja jatkaa samana päivänä. Myös putki ja omat tilastot
 * ovat vain selaimessa (historia), ja niihin lasketaan vain päivän peli.
 */
(() => {
  "use strict";

  const PALVELIN = "https://hittispotti-tilastot.hittispotti.workers.dev";
  const AIKA = 25;            // sekuntia kysymystä kohti
  const LUKUAIKA = 3;         // sekuntia ennen kuin kello lähtee
  const STORE = "hittispotti:harv4:";

  /* Levyhyllyn tasot pisteiden mukaan: mitä harvinaisempi vastaus, sitä
   * syvemmältä hyllystä se löytyy. Värit samat kuin pääpelin tasoilla. */
  const TASOT = [
    { min: 100, nimi: "Keräilykappale", kuvaus: "Tätä ei keksi juuri kukaan.", t: 5, merkki: "💎" },
    { min: 65, nimi: "Levyhyllyn pohjalta", kuvaus: "Harvinainen löytö.", t: 4, merkki: "🟥" },
    { min: 45, nimi: "B-puoli", kuvaus: "Harvempi muistaa tämän.", t: 3, merkki: "🟧" },
    { min: 25, nimi: "Soittolistalla", kuvaus: "Tuttu monelle, mutta ei kaikille.", t: 2, merkki: "🟨" },
    { min: 10, nimi: "Radiohitti", kuvaus: "Tämän keksivät kaikki.", t: 1, merkki: "🟩" },
  ];
  const taso = (pisteet) => TASOT.find((x) => pisteet >= x.min) || null;
  /* Tason ylin pistemäärä. Keräilykappale on aina 100 p, ja sen ja seuraavan
   * välissä on tyhjää (palvelin/harvinainen.js, ASTEIKKO). */
  const ylin = (i) => (i === 0 ? 100 : i === 1 ? 80 : TASOT[i - 1].min - 1);

  const $ = (id) => document.getElementById(id);
  const TESTISIVU = location.hostname.startsWith("hittispotti-testi.");
  const PAIKALLINEN = /^(localhost|127\.0\.0\.1|\[::1\])$/.test(location.hostname) || location.protocol === "file:";
  const pad = (n) => String(n).padStart(2, "0");
  const paivaAvain = (d = new Date()) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  const store = {
    get(k, oletus) { try { const r = localStorage.getItem(STORE + k); return r ? JSON.parse(r) : oletus; } catch { return oletus; } },
    set(k, v) { try { localStorage.setItem(STORE + k, JSON.stringify(v)); } catch { /* yksityinen tila */ } },
  };
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  const HIIRI = matchMedia("(pointer: fine)");
  const tila = { pvm: paivaAvain(), kysymykset: [], peli: null, nyt: 0, ajastin: 0, alkaa: 0, loppuu: 0, odottaa: false, vapaa: false, testiPaiva: false };
  const tallenna = () => store.set(tila.vapaa ? "vapaa" : tila.pvm, tila.peli);
  const yhteensa = () => tila.peli.vastaukset.reduce((a, v) => a + ((v && v.pisteet) || 0), 0);

  /* Äänet tehdään selaimessa (Web Audio), joten ladattavia tiedostoja ei
   * ole. Voimakkuus on sama kuin pääpelissä (hittispotti:aani), ja
   * kaiutinnappi vaientaa ne kokonaan. iPhonen äänettömän kytkin vaientaa
   * ne myös. Selain sallii äänen vasta painalluksesta, joten heraa()
   * kutsutaan napeista. */
  const aanet = (() => {
    let c = null, ulos = null, kohina = null;
    const paalla = () => store.get("aanet", true);
    const taso = () => {
      try { const v = Number(JSON.parse(localStorage.getItem("hittispotti:aani") ?? "0.7")); return Number.isFinite(v) ? Math.min(1, Math.max(0, v)) : 0.7; } catch { return 0.7; }
    };
    function heraa() {
      if (!paalla()) return;
      try {
        if (!c) {
          c = new (window.AudioContext || window.webkitAudioContext)();
          ulos = c.createGain();
          const raja = c.createDynamicsCompressor();
          ulos.connect(raja).connect(c.destination);
          kohina = c.createBuffer(1, c.sampleRate, c.sampleRate);
          const d = kohina.getChannelData(0);
          for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
        }
        ulos.gain.value = taso() * 0.8;
        if (c.state !== "running") c.resume();
      } catch { c = null; }
    }
    const valmis = () => c && c.state === "running" && paalla() && !document.hidden;
    // Yksi ääni: taajuus (ja mihin se liukuu), alku ja kesto sekunteina.
    function savel(f, alku, kesto, { voima = 0.2, muoto = "triangle", liuku = 0, tumma = 3200 } = {}) {
      const t = c.currentTime + alku, o = c.createOscillator(), g = c.createGain(), s = c.createBiquadFilter();
      o.type = muoto; o.frequency.setValueAtTime(f, t);
      if (liuku) o.frequency.exponentialRampToValueAtTime(liuku, t + kesto);
      s.type = "lowpass"; s.frequency.value = tumma;
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(voima, t + 0.008);
      g.gain.exponentialRampToValueAtTime(0.0001, t + kesto);
      o.connect(s).connect(g).connect(ulos); o.start(t); o.stop(t + kesto + 0.02);
    }
    function suhina(alku, kesto, { voima = 0.15, f = 900, liuku = 0, q = 0.8 } = {}) {
      const t = c.currentTime + alku, b = c.createBufferSource(), s = c.createBiquadFilter(), g = c.createGain();
      b.buffer = kohina; s.type = "bandpass"; s.Q.value = q; s.frequency.setValueAtTime(f, t);
      if (liuku) s.frequency.exponentialRampToValueAtTime(liuku, t + kesto);
      g.gain.setValueAtTime(voima, t); g.gain.exponentialRampToValueAtTime(0.0001, t + kesto);
      b.connect(s).connect(g).connect(ulos); b.start(t, Math.random() * 0.5, kesto + 0.02);
    }
    const NUOTIT = [392, 493.88, 587.33, 783.99, 987.77, 1174.66];
    const soitot = {
      // Levy osuu hyllyyn, ja mitä harvinaisempi taso, sitä pidempi nousu.
      levy(t) {
        suhina(0, 0.09, { voima: 0.32, f: 420 });
        savel(120, 0, 0.16, { voima: 0.35, muoto: "sine", liuku: 62 });
        for (let i = 0; i <= t; i++) savel(NUOTIT[i], 0.12 + i * 0.085, i === t ? 0.75 : 0.32, { voima: 0.15 });
        if (t === 5) for (let i = 0; i < 6; i++) savel(1568 * (1 + (i % 3) * 0.25), 0.72 + i * 0.07, 0.4, { voima: 0.05, muoto: "sine", tumma: 9000 });
      },
      hylatty() { savel(196, 0, 0.11, { voima: 0.2, tumma: 900 }); savel(155.56, 0.11, 0.2, { voima: 0.2, tumma: 900 }); },
      ehdotus() { savel(523.25, 0, 0.12, { voima: 0.11 }); savel(659.25, 0.1, 0.22, { voima: 0.11 }); },
      sekunti() { savel(880, 0, 0.05, { voima: 0.08, muoto: "sine" }); },
      // Neula nousee levyltä.
      loppui() { suhina(0, 0.3, { voima: 0.25, f: 2600, liuku: 300, q: 2 }); savel(311, 0.02, 0.42, { voima: 0.16, liuku: 98, tumma: 1200 }); },
      tulos() { [[392, 493.88, 587.33], [440, 523.25, 659.25], [493.88, 587.33, 783.99]].forEach((a, i) => a.forEach((f) => savel(f, i * 0.17, i === 2 ? 1.2 : 0.22, { voima: 0.1 }))); },
    };
    const soi = (nimi, ...a) => { if (valmis()) try { soitot[nimi](...a); } catch { /* ääni ei saa kaataa peliä */ } };
    function piirra() {
      const n = $("h-aanet"), p = paalla();
      n.setAttribute("aria-pressed", String(p));
      n.setAttribute("aria-label", p ? "Vaienna äänet" : "Laita äänet päälle");
    }
    function vaihda() { store.set("aanet", !paalla()); piirra(); heraa(); setTimeout(() => soi("ehdotus"), 60); }
    return { heraa, soi, vaihda, piirra };
  })();

  async function palvelin(polku, runko) {
    const r = await fetch(PALVELIN + polku, runko
      ? { method: "POST", body: JSON.stringify(runko), headers: { "content-type": "text/plain" } } : undefined);
    if (!r.ok) throw new Error(`${polku} ${r.status}`);
    return r.json();
  }

  function nayta(nakyma) {
    for (const n of ["alku", "kysymys", "tulos"]) $(`h-${n}`).hidden = n !== nakyma;
    document.body.classList.toggle("h-pelissa", nakyma === "kysymys");
    document.body.classList.toggle("h-alussa", nakyma === "alku");
    if (nakyma !== "tulos" && $("h-kamera")) { const a = kokoAsento(); asetaKamera(a.k, a.x, a.y); }
    window.scrollTo(0, 0);
  }

  /* Tausta tummuu kohti kellaria, kun kysymyksiä on vastattu. */
  function syvenna() {
    const vastattu = tila.peli ? tila.peli.vastaukset.length : 0;
    const osuus = Math.min(1, vastattu / Math.max(1, tila.kysymykset.length - 1));
    document.body.style.setProperty("--syvyys", String(osuus));
    if (!$("h-taivas-yla")) return;
    // Iltapäivä, auringonlasku, hämärä ja yö
    const ILTA = [["#6fa3c0", "#f0c987"], ["#4d6f9c", "#ee9a5a"], ["#2d3e66", "#c96f3f"], ["#1c2747", "#5d3f55"], ["#141a30", "#1b2340"]];
    const kohta = osuus * (ILTA.length - 1), i = Math.min(ILTA.length - 2, Math.floor(kohta)), u = kohta - i;
    const sekoita = (a, b) => "#" + [1, 3, 5].map((k) => Math.round(parseInt(a.slice(k, k + 2), 16) * (1 - u) + parseInt(b.slice(k, k + 2), 16) * u).toString(16).padStart(2, "0")).join("");
    $("h-taivas-yla").style.fill = sekoita(ILTA[i][0], ILTA[i + 1][0]);
    $("h-taivas-ala").style.fill = sekoita(ILTA[i][1], ILTA[i + 1][1]);
    $("h-aurinko").style.transform = `translateY(${(osuus * 90).toFixed(1)}px)`;
    $("h-yo").style.opacity = String(Math.max(0, (osuus - 0.55) / 0.45));
    $("h-ikkunavalot").style.opacity = String(Math.max(0, (osuus - 0.25) / 0.75));
  }

  /* Kierroksen löydöt jäävät kaupan hyllyyn. Jokaisella kysymyksellä on oma
   * paikkansa, joten levyt eivät mene päällekkäin. */
  const loytoX = (i) => HY.x + 5 + i * ((HY.w - LEVY_K - 22) / Math.max(1, tila.kysymykset.length - 1));
  const tasoNro = (t) => TASOT.length - 1 - TASOT.indexOf(t);
  function piirraLoydot() {
    if (!$("h-loydot")) return;
    $("h-loydot").innerHTML = tila.peli ? tila.peli.vastaukset.map((v, i) => {
      const t = v && !v.ohi ? taso(v.pisteet) : null;
      return t ? `<g transform="translate(${loytoX(i).toFixed(1)} ${(lautaY(tasoNro(t)) - LEVY_K - 0.3).toFixed(1)})">${levySvg(t.t, v.nimi, i, false)}</g>` : "";
    }).join("") : "";
  }

  const siemen = (t) => { let h = 2166136261; for (const c of String(t)) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return h >>> 0; };
  const arpoja = (h) => () => { h = Math.imul(h ^ (h >>> 15), 2246822519) + 1013904223 | 0; return ((h ^ (h >>> 13)) >>> 0) / 4294967296; };

  /* Levynkannet: jokaisella vastauksella on oma kantensa, aina samanlainen.
   * Kannet ovat yhtä sarjaa kuin saman levy-yhtiön julkaisut: pohjana yksi
   * viidestä väristä, kuvio aina samalla mustalla ja vaalealla.
   * Kuvio ja asettelu arvotaan vastauksen nimestä, värit vaihtuvat
   * vuorotellen kierroksen aikana. 44 x 44 ruutua. */
  const kierros = () => (tila.vapaa ? tila.kysymykset.map((k) => k.id).join() : tila.pvm);
  const KANSIVARIT = ["#ff5f6d", "#6fa8d6", "#5ecf9a", "#bcd14a", "#ff8a4c"];   // keltainen puuttuu: kulta on vain Keräilykappaleella
  const MUSTA = "#1d1916", VAALEA = "#f2ebdf";
  const KUVIOT = [
    // Aurinko raitojen takana
    (s) => { const y = 14 + s() * 4; return `<circle cx="22" cy="${y}" r="12" fill="${VAALEA}"/>${[0, 1, 2, 3].map((i) => `<rect y="${y + 1 + i * 3.4}" width="44" height="${1 + i * 0.4}" fill="${MUSTA}"/>`).join("")}`; },
    // Renkaat kulmasta
    (s) => { const x = s() < 0.5 ? 0 : 44; return [32, 25, 18, 11].map((r, i) => `<circle cx="${x}" cy="0" r="${r}" fill="${i % 2 ? VAALEA : MUSTA}"/>`).join(""); },
    // Aallot
    (s) => { const v = s() * 12; return [0, 1, 2, 3].map((i) => `<path d="M${(-14 + v).toFixed(1)} ${8 + i * 6.4} q6 -6 12 0 t12 0 t12 0 t12 0 t12 0 t12 0" fill="none" stroke="${i % 2 ? VAALEA : MUSTA}" stroke-width="3.4"/>`).join(""); },
    // Pisteet, jotka kasvavat
    (s) => { const o = [], m = Math.floor(s() * 5); for (let i = 0; i < 6; i++) for (let j = 0; j < 4; j++) o.push(`<circle cx="${4 + i * 7.2}" cy="${4.6 + j * 7.2}" r="${(0.8 + ((i + j) / 8) * 2.4).toFixed(2)}" fill="${(i + j) % 5 === m ? VAALEA : MUSTA}"/>`); return s() < 0.5 ? `<g transform="matrix(-1 0 0 1 44 0)">${o.join("")}</g>` : o.join(""); },
    // Neljänneskaaret
    (s) => { const o = []; for (let i = 0; i < 3; i++) for (let j = 0; j < 2; j++) o.push(`<g transform="translate(${i * 14.7 + 7.35} ${j * 14.7 + 7.35}) rotate(${Math.floor(s() * 4) * 90})"><path d="M-7.35 -7.35 A14.7 14.7 0 0 1 7.35 7.35 H-7.35 Z" fill="${(i + j) % 2 ? MUSTA : VAALEA}"/></g>`); return o.join(""); },
  ];
  // Keräilykappaleen (taso 5) kansi on kultaa, kuvio sama kuin muutenkin olisi.
  const KULTA = "#d9a72e";
  function kansi(nimi, t, i) {
    const s = arpoja(siemen(nimi)); s(); s();
    // Värit vuorotellen kysymyksen järjestysnumeron mukaan, jotta hyllyyn ei tule neljää samanväristä.
    const pohja = t === 5 ? KULTA : KANSIVARIT[(siemen(kierros()) + i) % KANSIVARIT.length];
    let kuvio = KUVIOT[Math.floor(s() * KUVIOT.length)](s);
    if (t === 5) kuvio = kuvio.replaceAll(VAALEA, "#fbe7a8").replaceAll(MUSTA, "#7a5410");
    return { pohja, teksti: MUSTA, svg: `<rect width="44" height="44" fill="${pohja}"/>${kuvio}` };
  }
  /* Vinyyli kannen takana: Keräilykappale on kultalevy ja hyllyn pohjalta
   * löytynyt värivinyyli, muut mustia. */
  const VINYYLI = { 5: ["#e0b03a", "#a87814", "#fff0bd"], 4: ["#c7452f", "#a53422", "#e57a5e"] };
  function vinyyli(t, r) {
    const [v, ura, kiilto] = VINYYLI[t] || ["#1f1b19", "#3b3430", "#4a423b"];
    return `<circle r="${r}" fill="${v}" stroke="${ura}" stroke-width=".6"/>${[0.82, 0.66, 0.5].map((k) => `<circle r="${r * k}" fill="none" stroke="${ura}" stroke-width=".7"/>`).join("")}
      <path d="M0 0 L${r * 0.94} ${-r * 0.24} A${r} ${r} 0 0 1 ${r * 0.94} ${r * 0.24} Z M0 0 L${-r * 0.94} ${-r * 0.24} A${r} ${r} 0 0 0 ${-r * 0.94} ${r * 0.24} Z" fill="${kiilto}" opacity=".35"/>
      <circle class="h-levy-etiketti" r="${r * 0.3}"/><circle r="${r * 0.05}" fill="#0a0908"/>`;
  }
  const pikkukansi = (t, nimi, i) => `<svg class="h-pikkukansi" viewBox="0 0 ${t === 5 ? 62 : 58} 44" aria-hidden="true"><g transform="translate(${t === 5 ? 40 : 35} 22)">${vinyyli(t, 20.5)}</g><svg width="44" height="44">${kansi(nimi, t, i).svg}</svg></svg>`;

  /* Levyhylly: viisi tasoa, Radiohitti ylimpänä, Keräilykappale pohjalla.
   * Selkämykset ovat koristetta, siemen pitää ne samoina joka piirrolla. */
  const VARIT = ["#ff5f6d", "#f5b32e", "#5ecf9a", "#bcd14a", "#ff8a4c", "#3a3532", "#f2ebdf"];
  function hylly(levyt) {
    let r = 7;
    const satunnainen = () => (r = (r * 9301 + 49297) % 233280) / 233280;
    const tasot = TASOT.slice().reverse();
    return tasot.map((x, i) => {
      let selat = "";
      // Julisteiden painovärit, alemmat tasot himmeämpiä kuten myymälän hyllyssä.
      const himmeys = [1, 0.88, 0.74, 0.6, 0.46][i];
      for (let n = 0; n < 60; n++) {
        const v = VARIT[Math.floor(satunnainen() * VARIT.length)];
        selat += `<b style="width:${6 + Math.floor(satunnainen() * 4)}px;height:${90 + Math.floor(satunnainen() * 8)}%;--sv:color-mix(in srgb, ${v} ${Math.round(himmeys * 100)}%, #000)"></b>`;
      }
      const osui = levyt.some((l) => l.t === x.t);
      return `<div class="h-hyllytaso h-t${x.t}${osui ? " h-osui" : ""}" style="--o:1"><div class="h-selat">${selat}</div><span class="h-hyllynimi">${x.nimi}</span></div>`;
    }).join("") + levyt.map((l) => `<div class="h-kansi h-t${l.t}${l.pieni ? " h-pieni" : ""}" style="--x:${l.x};--ti:${tasot.findIndex((x) => x.t === l.t)}">
        ${pikkukansi(l.t, l.nimi, l.i)}</div>`).join("");
  }

  /* Pudottaa kannet tasoilleen: alku hyllyn yläpuolelta, perillä heilahdus. */
  function pudota(sailio) {
    requestAnimationFrame(() => requestAnimationFrame(() => {
      for (const k of sailio.querySelectorAll(".h-kansi")) k.classList.add("h-perilla");
    }));
  }

  /* Levykauppa koko näytön taustana. Yksi SVG-kohtaus (viewBox 390 x 780),
   * jota kamera lentää: ensin koko kauppa, vastattaessa hylly ja lopuksi
   * se hyllytaso, jolle levy laskeutuu, kuin avaruudesta maapalloon.
   * Hylly: x 150-378, y 330-640, viisi 62:n tasoa, ylin Radiohitti. */
  const KW = 390, KH = 870, OFS = 90;   // kohtaus piirretään 90 alemmas: yläosa jää kysymykselle
  const HY = { x: 150, y: 330, w: 228, t: 62 };
  const VAHENNETTY = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const tasonYla = (ti) => HY.y + ti * HY.t;
  const lautaY = (ti) => HY.y + (ti + 1) * HY.t - 8;

  /* Leveällä näytöllä näkyvät kaupan sivut: vasemmalla levyseinä ja
   * levysoitin, oikealla toinen hylly, laareja ja kaiutin. */
  function sivut(sat) {
    const rec = (x, y, w, h, f) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${f}"/>`;
    const V = ["#ff5f6d", "#f5b32e", "#5ecf9a", "#bcd14a", "#ff8a4c", "#f2ebdf", "#3a3532"];
    const vari = () => V[Math.floor(sat() * V.length)];
    const o = [];
    // Vasen: levyseinä, kannet kasvot edellä
    o.push(rec(-330, 360, 280, 230, "#2e1d12"), rec(-324, 366, 268, 218, "#1a120c"));
    for (let r = 0; r < 4; r++) {
      for (let s = 0; s < 6; s++) {
        const x = -318 + s * 44, y = 372 + r * 53;
        o.push(rec(x, y, 38, 38, vari()), rec(x + 6, y + 8, 26, 4, "#0a0908"));
        if (sat() < 0.5) o.push(`<circle cx="${x + 19}" cy="${y + 24}" r="7" fill="#0a0908"/><circle cx="${x + 19}" cy="${y + 24}" r="2" fill="#f2ebdf"/>`);
      }
      o.push(rec(-330, 412 + r * 53, 280, 4, "#5a3a22"));
    }
    // Vasen: levysoitin pöydällä ja kaiutin
    o.push(rec(-300, 600, 150, 50, "#3a2618"), rec(-304, 594, 158, 7, "#0a0908"));
    o.push(rec(-290, 578, 110, 16, "#2a2522"), `<circle cx="-246" cy="580" r="13" fill="#0a0908"/><circle cx="-246" cy="580" r="4" fill="#ff5f6d"/>`, rec(-200, 572, 3, 14, "#bfb6a8"));
    o.push(rec(-130, 520, 50, 130, "#1a1410"), `<circle cx="-105" cy="555" r="14" fill="#0a0908"/><circle cx="-105" cy="555" r="5" fill="#3a3532"/><circle cx="-105" cy="610" r="18" fill="#0a0908"/><circle cx="-105" cy="610" r="7" fill="#3a3532"/>`);
    // Oikea: toinen hylly
    o.push(rec(410, 400, 200, 250, "#2e1d12"), rec(416, 406, 188, 238, "#1a120c"));
    for (let t = 0; t < 4; t++) {
      const pohja = 462 + t * 60;
      for (let x = 420; ;) {
        const w = 5 + Math.floor(sat() * 4), h = 36 + Math.floor(sat() * 12);
        if (x + w > 600) break;
        o.push(rec(x, pohja - h, w, h, vari()));
        x += w + 1;
      }
      o.push(rec(410, pohja, 200, 7, "#6a4426"));
    }
    // Oikea: julisteet ja levylaarit
    o.push(rec(640, 420, 60, 80, "#0a0908"), rec(644, 424, 52, 72, "#5ecf9a"), `<circle cx="670" cy="456" r="16" fill="#18120e"/><circle cx="670" cy="456" r="5" fill="#ff5f6d"/>`);
    o.push(rec(720, 440, 50, 64, "#0a0908"), rec(724, 444, 42, 56, "#ff8a4c"), rec(730, 452, 30, 5, "#0a0908"));
    for (const bx of [440, 600]) {
      ["#f5b32e", "#ff5f6d", "#5ecf9a", "#f2ebdf"].forEach((cc, i) => o.push(rec(bx + 8 + i * 8, 670 + i * 3, 56 - i * 4, 48 - i * 3, "#0a0908"), rec(bx + 10 + i * 8, 672 + i * 3, 52 - i * 4, 44 - i * 3, cc)));
      o.push(rec(bx, 708, 104, 44, "#4a301c"), rec(bx, 708, 104, 5, "#5a3a22"));
    }
    // Vasen: laari lattialla
    ["#bcd14a", "#ff8a4c", "#f2ebdf"].forEach((cc, i) => o.push(rec(-250 + i * 8, 672 + i * 3, 56 - i * 4, 48 - i * 3, "#0a0908"), rec(-248 + i * 8, 674 + i * 3, 52 - i * 4, 44 - i * 3, cc)));
    o.push(rec(-262, 708, 104, 44, "#4a301c"), rec(-262, 708, 104, 5, "#5a3a22"));
    // Kauempana sama kalustus toistuu, jotta leveälläkään näytöllä reunat eivät jää tyhjiksi.
    return `<g id="h-sivut"><g id="h-sivut-sis">${o.join("")}</g><use href="#h-sivut-sis" x="-1130"/><use href="#h-sivut-sis" x="1130"/></g>`;
  }

  /* Kaupan täyte, joka näkyy puhelimellakin: kehystetyt levynkannet seinällä,
   * jouluvalot, matto, levylaatikot ja kukka lattialla. */
  function seinat(sat) {
    const rec = (x, y, w, h, f) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${f}"/>`;
    const V = ["#ff5f6d", "#f5b32e", "#5ecf9a", "#bcd14a", "#ff8a4c", "#f2ebdf"];
    const vari = () => V[Math.floor(sat() * V.length)];
    const o = [];
    // Kehystetyt levynkannet seinällä hyllyn ja ikkunan yläpuolella
    const kansi = (x, y, s) => {
      const p = vari(), q = vari();
      o.push(rec(x - 3, y - 3, s + 6, s + 6, "#0a0908"), rec(x, y, s, s, p));
      const m = Math.floor(sat() * 3);
      if (m === 0) o.push(`<circle cx="${x + s / 2}" cy="${y + s / 2}" r="${s * 0.3}" fill="#18120e"/><circle cx="${x + s / 2}" cy="${y + s / 2}" r="${s * 0.09}" fill="${q}"/>`);
      else if (m === 1) o.push(rec(x, y + s * 0.55, s, s * 0.12, q), rec(x, y + s * 0.74, s, s * 0.12, q));
      else o.push(`<polygon points="${x + s * 0.2},${y + s * 0.8} ${x + s / 2},${y + s * 0.2} ${x + s * 0.8},${y + s * 0.8}" fill="${q}"/>`);
    };
    [[20, 280], [62, 284], [104, 280], [158, 276], [200, 282], [298, 280], [342, 276]].forEach(([x, y]) => kansi(x, y, 32));
    // Jouluvalot seinän poikki
    let polku = "M-1200 228";
    const pallot = [];
    for (let x = -1200; x <= 1600; x += 10) {
      const y = 228 + 16 * Math.sin(Math.PI * (((x + 40) % 160) + 160) % 160 / 160);
      polku += ` L${x} ${y.toFixed(1)}`;
      if (x % 20 === 0) pallot.push(`<circle cx="${x}" cy="${(y + 4).toFixed(1)}" r="3" fill="${["#ffd98a", "#ff5f6d", "#5ecf9a", "#f5b32e"][(x / 20 + 400) % 4]}"/>`);
    }
    o.push(`<path d="${polku}" fill="none" stroke="#0a0908" stroke-width="1.2"/>`, `<g opacity=".9">${pallot.join("")}</g>`);
    // Matto, levylaatikot ja kukka lattialla
    o.push(rec(118, 742, 190, 30, "#4a2420"), rec(118, 748, 190, 3, "#ff8a4c"), rec(118, 762, 190, 3, "#ff8a4c"));
    for (const [bx, n] of [[16, 5], [300, 4]]) {
      for (let i = 0; i < n; i++) o.push(rec(bx + 6 + i * 6, 686 + i * 2, 50 - i * 3, 40 - i * 2, "#0a0908"), rec(bx + 7 + i * 6, 687 + i * 2, 48 - i * 3, 38 - i * 2, vari()));
      o.push(rec(bx, 716, 80, 34, "#5a3a22"), rec(bx, 716, 80, 4, "#6a4426"), rec(bx + 30, 726, 20, 3, "#3a2618"));
    }
    o.push(rec(352, 652, 26, 30, "#ff8a4c"), `<circle cx="365" cy="632" r="16" fill="#3c7a4a"/><circle cx="352" cy="620" r="11" fill="#4f9159"/><circle cx="378" cy="618" r="11" fill="#4f9159"/><circle cx="365" cy="606" r="10" fill="#3c7a4a"/>`);
    return o.join("");
  }

  /* Seinän väri, kehykset ja julisteet vaihtuvat kierroksen mukaan: päivän
   * pelissä kaikilla sama kauppa, vapaassa pelissä joka kierroksella uusi. */
  const SEINAT = [["#241c16", "#2a211a"], ["#18211c", "#1d2822"], ["#1a1c27", "#1f222f"], ["#271919", "#2f1f1e"], ["#221a26", "#29202e"]];
  function kauppaSvg(avain) {
    const sat = arpoja(siemen(avain)); sat();
    const seina = SEINAT[Math.floor(sat() * SEINAT.length)];
    const V = ["#ff5f6d", "#f5b32e", "#5ecf9a", "#bcd14a", "#ff8a4c", "#f2ebdf"];
    for (let i = V.length - 1; i > 0; i--) { const j = Math.floor(sat() * (i + 1)); [V[i], V[j]] = [V[j], V[i]]; }
    const rec = (x, y, w, h, f, extra = "") => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${f}"${extra}/>`;
    const o = [];
    // Seinä ja lattia jatkuvat kauas reunojen yli (leveä näyttö, lennot).
    o.push(rec(-5000, -3000, 10390, 3650, "url(#h-seina)"));
    o.push(seinat(sat));
    // Ikkuna: taivas tummuu kierroksen edetessä (syvenna). Kaupungin siluetti alareunassa.
    o.push(rec(14, 330, 118, 140, "#3a2c20"), `<g class="h-taivas"><rect id="h-taivas-yla" x="21" y="337" width="104" height="126"/><rect id="h-taivas-ala" x="21" y="408" width="104" height="55"/></g>`);
    o.push(`<g clip-path="url(#h-ruutu)"><circle id="h-aurinko" cx="52" cy="412" r="11"/></g>`, `<g id="h-yo" style="opacity:0">${[[34, 350], [50, 362], [88, 346], [112, 372], [40, 384], [82, 380], [104, 356]].map(([x, y]) => rec(x, y, 1.6, 1.6, "#f2ebdf")).join("")}<circle cx="98" cy="366" r="8" fill="#f2ebdf"/><circle cx="101.5" cy="363.5" r="7" fill="#141a30"/></g>`);
    o.push(`<path d="M21 463 V438 H33 V428 H44 V442 H56 V434 H64 V446 H78 V424 H86 V440 H99 V432 H112 V444 H125 V463 Z" fill="#17120f"/>`, `<g id="h-ikkunavalot" style="opacity:0">${[[36, 433], [24, 443], [59, 439], [80, 430], [80, 437], [102, 437], [115, 449], [90, 446], [48, 448]].map(([x, y]) => rec(x, y, 3, 3, "#f5b32e")).join("")}</g>`);
    o.push(rec(71, 337, 4, 126, "#3a2c20"), rec(21, 398, 104, 4, "#3a2c20"), rec(8, 468, 130, 7, "#5a3a22"));
    o.push(rec(94, 446, 16, 22, "#ff5f6d"), `<circle cx="102" cy="440" r="9" fill="#3c7a4a"/><circle cx="95" cy="434" r="6" fill="#4f9159"/><circle cx="109" cy="433" r="6" fill="#4f9159"/>`);
    // Julisteet
    o.push(rec(30, 488, 48, 56, "#0a0908"), rec(33, 491, 42, 50, V[0]), rec(39, 498, 30, 5, "#0a0908"), rec(42, 509, 24, 24, V[1]));
    o.push(rec(86, 486, 46, 60, "#0a0908"), rec(89, 489, 40, 54, V[2]), `<circle cx="109" cy="514" r="13" fill="#18120e"/><circle cx="109" cy="514" r="4" fill="${V[3]}"/>`, rec(95, 533, 28, 4, "#0a0908"));
    // Riippuva lamppu ja valokeila hyllylle
    o.push(rec(263, -700, 2, 956, "#0a0908"), `<path d="M246 270 L282 270 L272 254 L256 254 Z" fill="#3a2c20"/><circle cx="264" cy="272" r="4" fill="#ffd98a"/>`);
    o.push(`<polygon points="246,270 282,270 400,650 128,650" fill="#f5b32e" opacity=".09"/>`);
    // Hylly
    o.push(rec(HY.x - 6, HY.y - 8, HY.w + 12, HY.t * 5 + 10, "#2e1d12"), rec(HY.x, HY.y, HY.w, HY.t * 5, "#1a120c"));
    const VARIT = ["#ff5f6d", "#f5b32e", "#5ecf9a", "#bcd14a", "#ff8a4c", "#3a3532", "#f2ebdf"];
    const himmea = [1, 0.86, 0.72, 0.58, 0.45];
    const him = (h, k) => "#" + [1, 3, 5].map((i) => Math.round(parseInt(h.slice(i, i + 2), 16) * k).toString(16).padStart(2, "0")).join("");
    for (let ti = 0; ti < 5; ti++) {
      const pohja = lautaY(ti);
      for (let x = HY.x + 3; ;) {
        const w = [5, 6, 6, 7, 8][Math.floor(sat() * 5)], h = 40 + Math.floor(sat() * 10);
        if (x + w > HY.x + HY.w - 3) break;
        o.push(rec(x, pohja - h, w, h, him(VARIT[Math.floor(sat() * VARIT.length)], himmea[ti])));
        x += w + 1;
      }
      o.push(rec(HY.x - 6, pohja, HY.w + 12, 8, "#6a4426"), rec(HY.x - 6, pohja, HY.w + 12, 1.5, "#8a5a32"));
    }
    // Tiski ja kassakone
    o.push(rec(8, 566, 132, 84, "#3a2618"), rec(4, 560, 140, 8, "#0a0908"), rec(36, 532, 56, 28, V[4]), rec(42, 538, 26, 10, "#bfe0dc"), rec(72, 538, 14, 4, "#ff5f6d"), rec(32, 558, 64, 4, "#0a0908"));
    // Lattia ja levylaari
    o.push(rec(-5000, 650, 10390, 3000, "url(#h-lattia)"));
    o.push(sivut(sat));
    o.push('<g class="h-laari">');
    ["#5ecf9a", "#f5b32e", "#ff5f6d", "#f2ebdf"].forEach((c, i) => o.push(rec(170 + i * 8, 668 + i * 3, 60 - i * 4, 52 - i * 3, "#0a0908"), rec(172 + i * 8, 670 + i * 3, 56 - i * 4, 48 - i * 3, c)));
    o.push(`<circle cx="214" cy="700" r="10" fill="#0a0908"/><circle cx="214" cy="700" r="3" fill="#ff5f6d"/>`, rec(160, 708, 104, 44, "#4a301c"), rec(160, 708, 104, 5, "#5a3a22"));
    o.push("</g>");
    // Tasojen himmennys ja nimet (paljastuksessa)
    const tasot = TASOT.slice().reverse();
    const himm = tasot.map((x, ti) => `<rect class="h-himmennys" data-ti="${ti}" x="${HY.x - 6}" y="${tasonYla(ti) - 2}" width="${HY.w + 12}" height="${HY.t}" fill="#0a0908"/>`).join("");
    const nimet = tasot.map((x, ti) => `<g class="h-tasonimi h-t${x.t}" data-ti="${ti}"><rect x="${HY.x - 3}" y="${lautaY(ti) - 1.4}" width="${x.nimi.length * 5.1 + 8}" height="11.6" rx="1.5"/><text x="${HY.x + 1}" y="${lautaY(ti) + 7.6}">${x.nimi}</text></g>`).join("");
    return `<svg id="h-kauppa" viewBox="0 0 ${KW} ${KH}" preserveAspectRatio="xMidYMax slice">
      <defs><clipPath id="h-ruutu"><rect x="21" y="337" width="104" height="126"/></clipPath><pattern id="h-seina" width="14" height="20" patternUnits="userSpaceOnUse"><rect width="14" height="20" fill="${seina[0]}"/><rect width="6" height="20" fill="${seina[1]}"/></pattern>
      <pattern id="h-lattia" width="40" height="13" patternUnits="userSpaceOnUse" y="650"><rect width="40" height="13" fill="#2a1c12"/><rect width="40" height="1.5" fill="#22170f"/></pattern></defs>
      <g id="h-kamera"><g transform="translate(0 ${OFS})">${o.join("")}<g id="h-loydot"></g>${himm}${nimet}<g id="h-levy"></g></g></g></svg>`;
  }

  /* Piirtää kaupan kierroksen mukaan, jos se on vaihtunut. */
  let kaupanAvain = null;
  function avaaKauppa() {
    const avain = kierros();
    if (avain !== kaupanAvain) {
      kaupanAvain = avain;
      $("h-tausta").innerHTML = kauppaSvg(avain);
      const a = kokoAsento();
      asetaKamera(a.k, a.x, a.y);
    }
    piirraLoydot();
    syvenna();
  }

  const kamera = { k: 1, x: 0, y: 0 };
  function asetaKamera(k, x, y) {
    Object.assign(kamera, { k, x, y });
    $("h-kamera").setAttribute("transform", `translate(${x.toFixed(2)} ${y.toFixed(2)}) scale(${k.toFixed(4)})`);
  }
  /* Näkyvä alue viewBoxin koordinaateissa (slice rajaa reunoja). */
  function nakyva() {
    const r = $("h-kauppa").getBoundingClientRect();
    const s = Math.max(r.width / KW, r.height / KH) || 1;
    const w = r.width / s, h = r.height / s;
    return { x: (KW - w) / 2, y: KH - h, w, h };
  }
  /* Kameran asento, jossa alue täyttää ruudun välin ala..yla (osuus korkeudesta). */
  function sovita(alue, ala, yla) {
    const v = nakyva();
    const kohde = { x: v.x, y: v.y + v.h * ala, w: v.w, h: v.h * (yla - ala) };
    const k = Math.min(kohde.w / alue.w, kohde.h / alue.h);
    return { k, x: kohde.x + kohde.w / 2 - (alue.x + alue.w / 2) * k, y: kohde.y + kohde.h / 2 - (alue.y + alue.h / 2) * k };
  }
  const pehmea = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
  function animoi(kesto, f) {
    return new Promise((valmis) => {
      if (VAHENNETTY || !kesto) { f(1); valmis(); return; }
      const alku = performance.now();
      const askel = (nyt) => {
        const t = Math.min(1, (nyt - alku) / kesto);
        f(t);
        if (t < 1) requestAnimationFrame(askel); else valmis();
      };
      requestAnimationFrame(askel);
    });
  }
  /* Lento asennosta toiseen: mittakaava muuttuu eksponentiaalisesti sen
   * pisteen ympäri, joka pysyy paikallaan, joten zoomaus näyttää
   * sukeltamiselta eikä liukumiselta. */
  function lenna(b, kesto) {
    const a = { ...kamera };
    const suora = Math.abs(b.k - a.k) < 1e-6;
    const px = suora ? 0 : (a.x - b.x) / (b.k - a.k), py = suora ? 0 : (a.y - b.y) / (b.k - a.k);
    return animoi(kesto, (t) => {
      const e = pehmea(t);
      if (suora) { asetaKamera(a.k, a.x + (b.x - a.x) * e, a.y + (b.y - a.y) * e); return; }
      const k = a.k * Math.pow(b.k / a.k, e);
      asetaKamera(k, a.k * px + a.x - k * px, a.k * py + a.y - k * py);
    });
  }
  /* Lepoasento: koko kauppa ruudun alaosassa, yläosa jää kysymykselle. */
  const kokoAsento = () => {
    // Tietokoneella mukaan myös kaupan sivut; puhelimella pelkkä kauppa.
    const leve = innerWidth >= 700;
    // Kauppa on taustaa: sen paikka ei riipu näppäimistöstä, joten se ei
    // kutistu eikä hypi, kun näppäimistö aukeaa tai sulkeutuu.
    return sovita(leve ? { x: -340, y: OFS + 200, w: 1120, h: 520 } : { x: 0, y: OFS + 262, w: KW, h: 390 }, 0.33, 0.815);
  };
  const hyllyAsento = () => sovita({ x: HY.x - 8, y: OFS + HY.y - 10, w: HY.w + 16, h: HY.t * 5 + 14 }, 0.1, 0.67);
  const tasoAsento = (ti) => sovita({ x: HY.x - 4, y: OFS + tasonYla(ti) - 14, w: 150, h: HY.t + 22 }, 0.24, 0.66);

  function nimiRiveiksi(nimi) {
    const rivit = [];
    for (const sana of String(nimi).split(/\s+/)) {
      const v = rivit[rivit.length - 1];
      if (v !== undefined && (v + " " + sana).length <= 11) rivit[rivit.length - 1] = v + " " + sana;
      else rivit.push(sana.length > 13 ? sana.slice(0, 12) + "…" : sana);
    }
    return rivit.length > 3 ? [...rivit.slice(0, 2), rivit[2] + "…"] : rivit;
  }
  const LEVY_K = 44;
  function levySvg(t, nimi, nro, tarra = true) {
    const rivit = nimiRiveiksi(nimi);
    // Pitkä sana pienemmällä, jotta se mahtuu kanteen.
    const koko = Math.min(6.6, (LEVY_K - 7) / (Math.max(...rivit.map((r) => r.length)) * 0.58));
    const k = kansi(nimi, t, nro), vali = koko * 1.12, palkki = rivit.length * vali + 4.4;
    const teksti = rivit.map((r, i) => `<text x="3.4" style="font-size:${koko.toFixed(2)}px;fill:${k.teksti}" y="${(LEVY_K - palkki + 1.4 + (i + 0.82) * vali).toFixed(2)}">${esc(r)}</text>`).join("");
    return `<g class="h-levykansi h-t${t}"><g class="h-levy-vinyyli" transform="translate(${t === 5 ? 36 : 29} 22)">${vinyyli(t, 20.8)}</g>
      <svg width="${LEVY_K}" height="${LEVY_K}">${k.svg}<rect y="${(LEVY_K - palkki).toFixed(2)}" width="${LEVY_K}" height="${palkki.toFixed(2)}" fill="${k.pohja}"/>${teksti}
      ${t === 5 ? `<rect x=".9" y=".9" width="${LEVY_K - 1.8}" height="${LEVY_K - 1.8}" fill="none" stroke="#fbe7a8" stroke-width="1.8"/>` : ""}</svg>
      ${tarra ? `<g class="h-levy-hinta"><circle class="h-levy-tarra" cx="${LEVY_K - 2}" cy="2" r="9"/><text class="h-levy-pisteet" x="${LEVY_K - 2}" y="4.4">+0</text></g>` : ""}</g>`;
  }

  // Kysymys
  function piirraTila() {
    $("h-edistys").innerHTML = tila.kysymykset.map((_, i) => {
      const v = tila.peli.vastaukset[i];
      const t = v && !v.ohi ? taso(v.pisteet) : null;
      return `<i class="${t ? `h-t${t.t}` : v ? "h-tyhja" : i === tila.nyt ? "h-nyt" : ""}"></i>`;
    }).join("");
    $("h-summa").textContent = String(yhteensa());
  }

  /* Kysymys näkyy ensin ilman kelloa, jotta sen ehtii lukea. Kirjoittaa
   * saa jo lukuaikana, vastata vasta kun kello käy. */
  function aloitaKysymys() {
    const k = tila.kysymykset[tila.nyt];
    piirraTila();
    avaaKauppa();
    $("h-numero").textContent = `Kysymys ${tila.nyt + 1}/${tila.kysymykset.length}`;
    $("h-iso").textContent = k.k;
    $("h-kentta").value = "";
    $("h-viesti").textContent = "";
    tila.hylatty = null;
    piilotaEhdotus();
    tila.lahetaAlussa = false;
    $("h-lomake").hidden = false;
    $("h-lomake").classList.remove("h-pois");
    $("h-paljastus").hidden = true;
    $("h-kysymys").classList.remove("h-vastattu");
    $("h-kysymys").classList.add("h-lukee");
    nayta("kysymys");
    // Puhelimella näppäimistö aukeaa vasta, kun pelaaja napauttaa kenttää.
    if (HIIRI.matches) $("h-kentta").focus();
    clearInterval(tila.ajastin);
    tila.alkaa = Date.now() + LUKUAIKA * 1000;
    tila.loppuu = tila.alkaa + AIKA * 1000;
    tila.ajastin = setInterval(tikitys, 100);
    tikitys();
  }

  function tikitys() {
    const nyt = Date.now();
    if (nyt < tila.alkaa) {
      $("h-viesti").textContent = `Kello lähtee ${Math.ceil((tila.alkaa - nyt) / 1000)}`;
      $("h-aika-teksti").textContent = String(AIKA);
      $("h-kaari").style.strokeDashoffset = "0";
      return;
    }
    if ($("h-kysymys").classList.contains("h-lukee")) {
      $("h-kysymys").classList.remove("h-lukee");
      $("h-viesti").textContent = "";
      if (tila.lahetaAlussa) { tila.lahetaAlussa = false; yrita(); }
    }
    const jaljella = Math.max(0, tila.loppuu - nyt);
    const sek = Math.ceil(jaljella / 1000);
    if (sek !== tila.sek) { tila.sek = sek; if (sek > 0 && sek <= 5 && !tila.odottaa) aanet.soi("sekunti"); }
    $("h-kaari").style.strokeDashoffset = String(119.4 * (1 - jaljella / (AIKA * 1000)));
    $("h-aika-teksti").textContent = String(Math.ceil(jaljella / 1000));
    $("h-kysymys").classList.toggle("h-kiire", jaljella < 8000);
    if (!jaljella && !tila.odottaa) aikaLoppui();
  }

  /* Aika loppui: kentässä oleva teksti lähetetään vastauksena (ehdotus
   * hyväksytään suoraan), tyhjä kenttä on ohitus. */
  function aikaLoppui() {
    if ($("h-kentta").value.trim()) yrita(true); else ohita();
  }

  /* "Tarkoititko tätä?": Kyllä ja En tulevat kentän paikalle. Kenttä jää
   * kohdistetuksi, jotta näppäimistö pysyy auki ja Enter on Kyllä. Kello käy
   * koko ajan; jos aika loppuu, ehdotus hyväksytään. */
  function naytaEhdotus(nimi) {
    tila.ehdotus = nimi;
    aanet.soi("ehdotus");
    $("h-viesti").innerHTML = `Tarkoititko <b>${esc(nimi)}</b>?`;
    $("h-valinta").hidden = false;
    $("h-lomake").classList.add("h-ehdottaa");
  }
  function piilotaEhdotus() {
    tila.ehdotus = null;
    $("h-valinta").hidden = true;
    $("h-lomake").classList.remove("h-ehdottaa");
  }
  function hylkaaEhdotus() {
    if (tila.odottaa || !tila.ehdotus) return;
    tila.hylatty = $("h-kentta").value.trim();
    piilotaEhdotus();
    $("h-viesti").textContent = "Kirjoita tarkemmin tai keksi toinen.";
    $("h-kentta").focus();
    if (HIIRI.matches) $("h-kentta").select();
  }

  async function yrita(pakota = false) {
    const teksti = $("h-kentta").value.trim();
    if (!teksti || tila.odottaa || $("h-lomake").hidden || $("h-lomake").classList.contains("h-pois")) return;
    // Lukuaikana lähetetty vastaus lähtee heti, kun kello käynnistyy.
    if (Date.now() < tila.alkaa) { tila.lahetaAlussa = true; return; }
    if (Date.now() >= tila.loppuu) pakota = true;
    const k = tila.kysymykset[tila.nyt];
    tila.odottaa = true;
    $("h-lomake").classList.add("h-odottaa");
    let v;
    try {
      const vahvista = pakota || tila.ehdotus !== null;
      v = await palvelin("/harvinainen/vastaa", { p: tila.vapaa ? "vapaa" : tila.pvm, k: k.id, t: teksti,
        ...(vahvista ? { v: 1 } : {}), ...(teksti === tila.hylatty ? { e: 1 } : {}) });
    } catch (e) {
      // 400: palvelimen kysymykset päivittyivät kesken pelin. Haetaan uudet.
      if (/ 400$/.test(e && e.message)) {
        clearInterval(tila.ajastin);
        $("h-viesti").textContent = "Kysymykset päivittyivät juuri. Ladataan uudet.";
        store.set(tila.vapaa ? "vapaa" : tila.pvm, null);
        setTimeout(() => location.reload(), 1500);
        return;
      }
      $("h-viesti").textContent = "Yhteys palvelimeen katkesi. Yritä uudestaan.";
      if (Date.now() >= tila.loppuu) setTimeout(ohita, 0);
      return;
    } finally {
      tila.odottaa = false;
      $("h-lomake").classList.remove("h-odottaa");
    }
    if (v.tila === "ok") { lukitse({ nimi: v.nimi, osuus: v.osuus, pisteet: v.pisteet }); return; }
    if (v.tila === "ehdotus") {
      naytaEhdotus(v.nimi);
      if (Date.now() >= tila.loppuu) setTimeout(() => yrita(true), 0);
      return;
    }
    piilotaEhdotus();
    if (v.tila !== "tarkenna") muistaHylatty(teksti);
    aanet.soi("hylatty");
    $("h-viesti").textContent = v.tila === "tarkenna" ? "Kirjoita tarkemmin tai keksi toinen."
      : v.tila === "eisovi" ? `${v.nimi} ${v.syy}. Keksi toinen.`
      : `Ei löydy hyllystä: "${teksti}". Kokeile toista.`;
    $("h-lomake").classList.remove("h-ravistus");
    void $("h-lomake").offsetWidth;
    $("h-lomake").classList.add("h-ravistus");
    // Kosketusnäytöllä kenttä tyhjenee: valittu teksti avaisi Androidissa
    // kopiointivalikon näppäimistön päälle. Hylätty vastaus näkyy viestissä.
    if (HIIRI.matches) $("h-kentta").select(); else $("h-kentta").value = "";
    // Aika voi loppua odotuksen aikana.
    if (Date.now() >= tila.loppuu) ohita();
  }

  /* Hylätyt tekstit kysymyksittäin talteen: tulossivulla pelaaja voi
   * ilmoittaa, että vastaus oli oikein. Enintään viisi kysymystä kohti. */
  function muistaHylatty(teksti) {
    const h = (tila.peli.hylatyt = tila.peli.hylatyt || {});
    const lista = (h[tila.nyt] = h[tila.nyt] || []);
    if (lista.length >= 5 || lista.some((x) => x.t.toLowerCase() === teksti.toLowerCase())) return;
    lista.push({ t: teksti });
    tallenna();
  }

  const hylatytHtml = (i) => ((tila.peli.hylatyt || {})[i] || []).map((x, j) => `<p class="h-r-hylatty">
        <span>Ei kelvannut: <b>${esc(x.t)}</b></span>
        <button type="button" data-i="${i}" data-j="${j}"${x.ok ? " disabled" : ""} aria-label="Ilmoita, että ${esc(x.t)} oli oikein">${x.ok ? "Ilmoitettu" : "Oli oikein"}</button></p>`).join("");

  async function ilmoitaOikeaksi(nappi) {
    const { i, j } = nappi.dataset;
    const x = tila.peli.hylatyt[i][j];
    nappi.disabled = true;
    try {
      await palvelin("/harvinainen/ilmoita", { k: tila.kysymykset[i].id, t: x.t });
      x.ok = 1;
      tallenna();
      nappi.textContent = "Ilmoitettu";
    } catch {
      nappi.disabled = false;
      nappi.textContent = "Yritä uudestaan";
    }
  }

  function ohita() {
    if ($("h-lomake").hidden || $("h-lomake").classList.contains("h-pois") || tila.odottaa) return;
    lukitse({ ohi: true, pisteet: 0 });
  }

  function lukitse(tulos) {
    clearInterval(tila.ajastin);
    tila.peli.vastaukset[tila.nyt] = tulos;
    tallenna();
    $("h-kentta").blur();
    $("h-lomake").classList.add("h-pois");
    paljasta(tulos);
  }

  /* Paljastus kameralentona: kauppa -> koko hylly, levy laskeutuu omalle
   * tasolleen, taso korostuu ja kaikki tasot jäävät näkyviin. */
  async function paljasta(tulos) {
    const t = tulos.ohi ? null : taso(tulos.pisteet);
    const ti = t ? TASOT.length - 1 - TASOT.indexOf(t) : -1;
    piirraTila();
    $("h-kysymys").classList.add("h-vastattu");
    $("h-kysymys").classList.remove("h-kiire");
    if (!t) aanet.soi("loppui");
    await lenna(hyllyAsento(), 950);
    $("h-lomake").hidden = true;
    if (t) {
      const levy = $("h-levy");
      levy.innerHTML = levySvg(t.t, tulos.nimi, tila.nyt);
      const levyV = levy.querySelector(".h-levy-vinyyli"), hinta = levy.querySelector(".h-levy-hinta");
      hinta.style.opacity = "0";
      const iso = 2.9, isoX = HY.x + HY.w / 2 - (LEVY_K + 5) * iso / 2, isoY = HY.y + HY.t * 2.35 - LEVY_K * iso / 2;
      const loppuX = loytoX(tila.nyt), loppuY = lautaY(ti) - LEVY_K - 0.3;
      const aseta = (x, y, k, kulma = 0) => levy.setAttribute("transform", `translate(${x.toFixed(2)} ${y.toFixed(2)}) scale(${k.toFixed(3)}) rotate(${kulma.toFixed(2)} 22 22)`);
      // Kansi nousee ensin isona esiin, ja levy liukuu pyörien vähän ulos.
      await animoi(420, (s) => {
        const e = 1 + 2.4 * Math.pow(s - 1, 3) + 1.4 * Math.pow(s - 1, 2);
        levy.style.opacity = String(Math.min(1, s * 3));
        aseta(isoX, isoY + (1 - e) * 170, iso, (1 - e) * 10);
      });
      await animoi(520, (s) => {
        const e = pehmea(s);
        levyV.setAttribute("transform", `translate(${(29 + e * 9).toFixed(2)} 22) rotate(${(e * 150).toFixed(1)})`);
      });
      // Sitten se lentää omalle hyllylleen.
      let osui = false;
      await animoi(560, (s) => {
        const e = s < 0.72 ? Math.pow(s / 0.72, 2.2) : 1, pomppu = s < 0.72 ? 0 : Math.sin(((s - 0.72) / 0.28) * Math.PI) * 4;
        if (s >= 0.72 && !osui) { osui = true; aanet.soi("levy", t.t); }
        levyV.setAttribute("transform", `translate(${(38 - e * (t.t === 5 ? 2 : 9)).toFixed(2)} 22) rotate(${150 + e * 60})`);
        aseta(isoX + (loppuX - isoX) * e, isoY + (loppuY - isoY) * e - pomppu, iso + (1 - iso) * e, Math.sin(Math.min(1, s / 0.72) * Math.PI) * -5);
      });
      hinta.style.opacity = "1";
      laskuri(levy.querySelector(".h-levy-pisteet"), tulos.pisteet, "+");
      $("h-kauppa").classList.add("h-valmis");
      for (const el of document.querySelectorAll("#h-kauppa [data-ti]")) el.classList.toggle("h-osui", Number(el.dataset.ti) === ti);
      if (t.t === 5) juhli(loppuX + 22, loppuY + 10);
    }
    $("h-paljastus").dataset.t = t ? t.t : "";
    $("h-taso").textContent = t ? t.nimi : "Hiljaisuus";
    $("h-p-vastaus").textContent = tulos.ohi ? "" : tulos.nimi;
    $("h-p-osuus").textContent = tulos.ohi ? "Aika loppui." : t.kuvaus;
    $("h-paljastus").hidden = false;
    const viimeinen = tila.nyt === tila.kysymykset.length - 1;
    $("h-seuraava").textContent = viimeinen ? "Katso tulos" : "Seuraava kysymys";
    $("h-seuraava").focus({ preventScroll: true });
  }

  /* Keräilykappale: kultaista silppua levyn ympärille. */
  function juhli(x, y) {
    if (VAHENNETTY) return;
    const g = document.createElementNS("http://www.w3.org/2000/svg", "g");
    const palat = Array.from({ length: 64 }, (_, i) => ({ k: (i / 64) * Math.PI * 2 + Math.random() * 0.4, v: 40 + Math.random() * 115, w: 2 + Math.random() * 3, c: ["#e8bd4a", "#f3d27a", "#ff5f6d", "#e8bd4a", "#f2ebdf"][i % 5], r: Math.random() * 360 }));
    g.innerHTML = palat.map((p) => `<rect width="${p.w}" height="${p.w * 1.7}" fill="${p.c}"/>`).join("");
    $("h-levy").parentNode.appendChild(g);
    animoi(2000, (s) => palat.forEach((p, i) => {
      const e = 1 - Math.pow(1 - s, 2.4);
      g.children[i].setAttribute("transform", `translate(${(x + Math.cos(p.k) * p.v * e).toFixed(1)} ${(y + Math.sin(p.k) * p.v * e - 46 * e + 120 * s * s).toFixed(1)}) rotate(${(p.r + s * 400).toFixed(0)})`);
      g.children[i].style.opacity = String(Math.min(1, (1 - s) * 2.2));
    })).then(() => g.remove());
  }

  /* Kamera takaisin koko kauppaan. Levy jää hyllyyn. */
  async function palaaKauppaan(kesto) {
    $("h-paljastus").hidden = true;
    $("h-kauppa").classList.remove("h-valmis");
    $("h-lomake").hidden = false;
    $("h-levy").innerHTML = "";
    piirraLoydot();
    await lenna(kokoAsento(), kesto);
  }

  function laskuri(el, loppu, etu = "") {
    const alku = performance.now();
    const kesto = 600 + loppu * 6;
    const askel = (nyt) => {
      const t = Math.min(1, (nyt - alku) / kesto);
      el.textContent = etu + Math.round(loppu * (1 - Math.pow(1 - t, 3)));
      if (t < 1) requestAnimationFrame(askel);
    };
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) el.textContent = etu + loppu;
    else requestAnimationFrame(askel);
  }

  async function seuraava() {
    if (tila.nyt < tila.kysymykset.length - 1) {
      await palaaKauppaan(800);
      tila.nyt++;
      aloitaKysymys();
    } else {
      palaaKauppaan(0);
      naytaTulos();
    }
  }

  /* Alkuruutu: päivämäärä, pienoishylly tasoista ja jatkonappi. */
  function piirraAlku() {
    const [v, kk, pp] = tila.pvm.split("-").map(Number);
    const vk = ["Sunnuntai", "Maanantai", "Tiistai", "Keskiviikko", "Torstai", "Perjantai", "Lauantai"][new Date(v, kk - 1, pp).getDay()];
    $("h-alku-paiva").textContent = `${vk} ${pp}.${kk}.`;
    $("h-alku-hylly").innerHTML = TASOT.slice().reverse().map((x, i) => {
      const yla = ylin(TASOT.length - 1 - i);
      const selat = [22, 26, 19, 24, 21, 25, 18, 23].map((h, j) =>
        `<i style="height:${h}px;opacity:${1 - (j % 3) * 0.18}"></i>`).join("");
      return `<li class="h-t${x.t}"><span class="h-alku-selat" aria-hidden="true">${selat}</span><b>${x.nimi}</b><span>${x.min === yla ? yla : `${x.min}–${yla}`} p</span></li>`;
    }).join("");
    $("h-alku-putki").textContent = tila.testiPaiva ? "" : putkiTeksti(levytilastot(store.get("historia", {}), tila.pvm).putki);
    const n = tila.peli.vastaukset.length;
    $("h-aloita").textContent = n ? `Jatka, kysymys ${n + 1}/${tila.kysymykset.length}` : "Aloita levyjahti";
  }

  /* Vapaa peli: arvottuja kierroksia niin monta kuin jaksaa. Selain muistaa
   * nähdyt kysymykset (vanhin ensin), joten ne eivät toistu ennen kuin kaikki
   * on pelattu, ja sittenkin kauimmin sitten nähdyt tulevat ensin.
   * Kesken jäänyt kierros jatkuu samana päivänä. */
  function muistaNahdyt(kysymykset) {
    const nyt = kysymykset.map((k) => k.id);
    store.set("nahdyt", [...store.get("nahdyt", []).filter((id) => !nyt.includes(id)), ...nyt].slice(-1500));
  }

  /* Ankkurimainos ruudun alareunaan, vain tulossivulla. Kysymysten aikana
   * vastauskenttä on alareunassa, eikä mainos saa olla sen tiellä.
   *
   * AdSense kieltää omat kelluvat mainokset puhelimella, joten ankkuri on
   * Googlen oma: collapsed-bottom = vain matala, vain alareunassa, vain tällä
   * sivulla (support.google.com/adsense/answer/7478225). Se jää ruudulle,
   * kunnes sivu ladataan, joten seuraava kierros alkaa uudella latauksella
   * (?vapaa). ?mainos=1 näyttää paikanvaraajan ilman Googlea. */
  let ankkuri = false;
  function naytaAnkkuri() {
    const esikatselu = new URLSearchParams(location.search).get("mainos") === "1";
    if (ankkuri || !(esikatselu || /(^|\.)hittispotti\.fi$/.test(location.hostname))) return;
    ankkuri = true;
    if (esikatselu) {
      const d = document.createElement("div");
      d.className = "h-ankkuri-esikatselu";
      d.textContent = "Ankkurimainos";
      document.body.append(d);
      return;
    }
    const s = document.createElement("script");
    s.async = true;
    s.src = "https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-2029070076507506";
    s.crossOrigin = "anonymous";
    s.dataset.overlays = "collapsed-bottom";
    document.head.append(s);
  }

  async function pelaaVapaata() {
    if (ankkuri) {
      const q = new URLSearchParams(location.search);
      q.set("vapaa", "1");
      location.href = `${location.pathname}?${q}`;
      return;
    }
    const napit = [$("h-vapaa"), $("h-uusi")];
    if (napit.some((n) => n.disabled)) return;
    napit.forEach((n) => { n.disabled = true; });
    try {
      let peli = store.get("vapaa", null);
      const kesken = peli && peli.pvm === paivaAvain() && peli.vastaukset.length < peli.kysymykset.length;
      if (!kesken) {
        const v = await palvelin("/harvinainen/vapaa", { n: store.get("nahdyt", []) });
        muistaNahdyt(v.kysymykset);
        peli = { pvm: paivaAvain(), kysymykset: v.kysymykset, vastaukset: [] };
      }
      tila.vapaa = true;
      tila.kysymykset = peli.kysymykset;
      tila.peli = peli;
      tallenna();
      tila.nyt = peli.vastaukset.length;
      aloitaKysymys();
    } catch (e) {
      console.error(e);
      $("h-vapaa-viesti").textContent = $("h-vertailu").textContent = "Vapaa peli ei lähtenyt käyntiin. Yritä uudestaan.";
    } finally {
      napit.forEach((n) => { n.disabled = false; });
    }
  }

  /* Putki ja tilastot pelattujen päivien historiasta:
   * { "2026-12-23": { p: pisteet, t: "1204315", h: [nimi, pisteet] } }
   * t = kunkin vastauksen hyllytaso (0 = ei vastausta), h = päivän
   * harvinaisin vastaus. Putki on voimassa, jos viimeisin peli on tältä tai
   * eiliseltä päivältä. Testi: testit/harvinainen-tilastot.mjs. */
  function levytilastot(historia, tanaan) {
    const nro = (p) => Date.parse(`${p}T00:00:00Z`) / 864e5;
    const s = { paivia: 0, putki: 0, pisin: 0, paras: 0, keskiarvo: 0, vastattu: 0, tasot: [0, 0, 0, 0, 0, 0], harvinaisin: null };
    let jakso = 0, edellinen = null, summa = 0;
    for (const p of Object.keys(historia).sort()) {
      const x = historia[p];
      jakso = edellinen !== null && nro(p) === edellinen + 1 ? jakso + 1 : 1;
      edellinen = nro(p);
      s.paivia++;
      s.pisin = Math.max(s.pisin, jakso);
      s.paras = Math.max(s.paras, x.p);
      summa += x.p;
      for (const t of x.t) s.tasot[Number(t)]++;
      if (x.h && (!s.harvinaisin || x.h[1] > s.harvinaisin[1])) s.harvinaisin = x.h;
    }
    if (!s.paivia) return s;
    if (nro(tanaan) - edellinen <= 1) s.putki = jakso;
    s.keskiarvo = Math.round(summa / s.paivia);
    const kaikki = s.tasot.reduce((a, n) => a + n, 0);
    s.vastattu = kaikki ? Math.round(((kaikki - s.tasot[0]) / kaikki) * 100) : 0;
    return s;
  }

  const putkiTeksti = (n) => (n ? `${n} päivän putki` : "");

  /* Pelattu päivä historiaan kerran. Testisivun ?p=-päivät eivät kuulu siihen. */
  function kirjaaPaiva(yht) {
    const historia = store.get("historia", {});
    if (!historia[tila.pvm] && !tila.testiPaiva) {
      const v = tila.peli.vastaukset;
      const paras = v.filter((x) => x && !x.ohi).sort((a, b) => b.pisteet - a.pisteet)[0];
      historia[tila.pvm] = { p: yht, t: v.map((x) => (x && !x.ohi ? taso(x.pisteet).t : 0)).join(""), h: paras ? [paras.nimi, paras.pisteet] : null };
      store.set("historia", historia);
    }
    return historia;
  }

  function piirraTilastot(historia, yht) {
    const s = levytilastot(historia, tila.pvm);
    $("h-tulos-putki").textContent = putkiTeksti(s.putki);
    const muut = Object.keys(historia).filter((p) => p !== tila.pvm).map((p) => historia[p].p);
    $("h-ennatys").hidden = tila.testiPaiva || !muut.length || yht <= Math.max(...muut);
    $("h-tilasto").hidden = !s.paivia;
    if (!s.paivia) return;
    const luvut = [[s.paivia, s.paivia === 1 ? "pelattu päivä" : "pelattua päivää"], [s.putki, "putki nyt"], [s.pisin, "pisin putki"],
      [s.paras, "paras tulos"], [s.keskiarvo, "keskiarvo"], [`${s.vastattu} %`, "vastattu"]];
    // Yksi levy vastausta kohti, kunnes hylly (20 levyä) tulee täyteen.
    const max = Math.max(20, ...s.tasot.slice(1));
    const levyja = (n) => (n ? Math.max(1, Math.round((n / max) * 20)) : 0);
    $("h-tilasto").innerHTML = `<h2 class="h-tasot-otsikko">Omat tilastot</h2>
      <dl class="h-luvut">${luvut.map(([n, nimi]) => `<div><dt>${nimi}</dt><dd>${n}</dd></div>`).join("")}</dl>
      <h3 class="h-loydot-otsikko">Löytösi hyllyittäin</h3>
      <ul class="h-loydot">${TASOT.slice().reverse().map((x) => `<li class="h-t${x.t}"><span>${x.nimi}</span><i style="--n:${levyja(s.tasot[x.t])}"></i><b>${s.tasot[x.t]}</b></li>`).join("")}</ul>
      ${s.harvinaisin ? `<p class="h-harvinaisin">Harvinaisin löytösi on <b>${esc(s.harvinaisin[0])}</b>, ${s.harvinaisin[1]} pistettä.</p>` : ""}`;
  }

  /* Vapaan pelin ennätys tässä selaimessa. */
  function vapaaTulos(yht) {
    const e = store.get("vapaaennatys", { paras: 0, kierroksia: 0 });
    let uusi = false;
    if (!tila.peli.kirjattu) {
      uusi = e.kierroksia > 0 && yht > e.paras;
      e.kierroksia++;
      e.paras = Math.max(e.paras, yht);
      store.set("vapaaennatys", e);
      tila.peli.kirjattu = true;
      tallenna();
    }
    $("h-vertailu").textContent = uusi ? "Uusi ennätyksesi!"
      : e.kierroksia === 1 ? "Ensimmäinen vapaa kierroksesi. Tästä tuli ennätyksesi."
        : `Ennätyksesi on ${e.paras} pistettä, kierroksia ${e.kierroksia}.`;
  }

  // Tulos

  async function naytaTulos() {
    clearInterval(tila.ajastin);
    nayta("tulos");
    aanet.soi("tulos");
    const yht = yhteensa();
    $("h-tulos-otsikko").textContent = tila.vapaa ? "Vapaa levyjahti" : "Päivän levyjahti";
    $("h-uusi").textContent = tila.vapaa ? "Uusi kierros" : "Pelaa vapaata peliä";
    $("h-uusi").classList.toggle("h-nappi-paa", tila.vapaa);
    $("h-jaa").classList.toggle("h-nappi-paa", !tila.vapaa);
    $("h-napit").classList.toggle("h-napit-vapaa", tila.vapaa);
    $("h-jaa").textContent = "Jaa tulos";
    $("h-tarkentuu").textContent = tila.vapaa ? "Samasta vastauksesta saavat kaikki tänään samat pisteet."
      : "Samasta vastauksesta saavat kaikki tänään samat pisteet. Uudet kysymykset huomenna.";
    $("h-pisteet").textContent = `${yht}`;
    $("h-maksimi").textContent = `/ ${tila.kysymykset.length * 100} pistettä`;
    const levyt = tila.kysymykset.map((k, i) => {
      const v = tila.peli.vastaukset[i];
      const t = v && !v.ohi ? taso(v.pisteet) : null;
      return t ? { t: t.t, nimi: v.nimi, i, x: (i + 0.5) / tila.kysymykset.length, pieni: true } : null;
    }).filter(Boolean);
    $("h-loki").innerHTML = hylly(levyt);
    pudota($("h-loki"));
    $("h-rivit").innerHTML = tila.kysymykset.map((k, i) => {
      const v = tila.peli.vastaukset[i] || { ohi: true, pisteet: 0 };
      const t = v.ohi ? null : taso(v.pisteet);
      return `<li class="${t ? `h-t${t.t}` : ""}">
        ${t ? pikkukansi(t.t, v.nimi, i) : '<span class="h-r-tyhja"></span>'}
        <p class="h-r-kysymys">${esc(k.k)}</p>
        <p class="h-r-vastaus"><span>${v.ohi ? "Ei vastausta" : esc(v.nimi)}</span><b>${v.pisteet} p</b></p>
        <p class="h-r-muut">${t ? t.nimi : "Aika loppui."}</p>
        ${hylatytHtml(i)}
      </li>`;
    }).join("");
    $("h-tasot").innerHTML = TASOT.map((x, i) => `<li class="h-t${x.t}"><b>${x.nimi}</b> <span>${x.min}${i ? `–${ylin(i)}` : ""} p.</span> ${x.kuvaus}</li>`).join("");
    $("h-vertailu").textContent = "";
    $("h-kayra").innerHTML = "";
    $("h-kayra").style.display = tila.vapaa ? "none" : "";
    $("h-tilasto").hidden = $("h-ennatys").hidden = true;
    $("h-tulos-putki").textContent = $("h-palaute-tila").textContent = "";
    naytaAnkkuri();
    if (tila.vapaa) { vapaaTulos(yht); return; }
    piirraTilastot(kirjaaPaiva(yht), yht);
    let jakauma = null;
    try {
      if (!tila.peli.tulosLahetetty) {
        jakauma = await palvelin("/harvinainen/tulos", { p: tila.pvm, pisteet: yht });
        tila.peli.tulosLahetetty = true;
        tallenna();
      } else {
        jakauma = await palvelin(`/harvinainen/tulos?p=${tila.pvm}`);
      }
    } catch { /* ei verkkoa: vertailu jää näyttämättä */ }
    if (jakauma) piirraVertailu(jakauma, yht);
  }

  /* Vertailu muihin: osuus päivän pelaajista, joita pelaaja paremmin
   * (tasapelit puoliksi), ja jakaumakäyrä, jossa oma kohta merkittynä. */
  function piirraVertailu({ k, n }, yht) {
    if (n < 5) { $("h-vertailu").textContent = "Olet päivän ensimmäisten levyjahtaajien joukossa."; return; }
    const oma = Math.min(70, Math.floor(yht / 10));
    let alle = 0, sama = 0;
    for (const [kori, m] of k) { if (kori < oma) alle += m; else if (kori === oma) sama += m; }
    const pros2 = Math.round(((alle + sama / 2) / n) * 100);
    $("h-vertailu").textContent = `Parempi kuin ${pros2} % tämän päivän pelaajista (${n} pelaajaa).`;
    const korit = Array(71).fill(0);
    for (const [kori, m] of k) korit[kori] = m;
    const sileä = korit.map((_, i) => korit.reduce((a, m, j) => a + m * Math.exp(-((i - j) ** 2) / 18), 0));
    const max = Math.max(...sileä) || 1;
    const x = (i) => (i / 70) * 320, y = (v) => 86 - (v / max) * 78;
    const polku = sileä.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)} ${y(v).toFixed(1)}`).join(" ");
    $("h-kayra").innerHTML = `<path d="${polku} L320 86 L0 86 Z" class="h-kayra-ala"/><path d="${polku}" class="h-kayra-viiva"/>
      <line x1="${x(oma)}" x2="${x(oma)}" y1="4" y2="86" class="h-kayra-oma"/>`;
  }

  /* Palaute: samat tiedot kuin pelin omassa lomakkeessa, eli viesti, versio
   * ja laitteen tyyppi. Ei tulosta eikä tunnistetta. */
  async function lahetaPalaute(e) {
    e.preventDefault();
    const t = $("h-palaute-teksti").value.trim(), nappi = $("h-palaute-laheta");
    if (!t || nappi.disabled) return;
    nappi.disabled = true;
    const u = navigator.userAgent;
    const alusta = (u.match(/iPhone|iPad|Android|Macintosh|Windows|Linux/) || ["tuntematon"])[0];
    const selain = /CriOS|Chrome/.test(u) ? "Chrome" : /FxiOS|Firefox/.test(u) ? "Firefox" : /Safari/.test(u) ? "Safari" : "tuntematon";
    const versio = (document.querySelector('script[src*="harvinainen.js"]').getAttribute("src").match(/v=(\d+)/) || [])[1];
    try {
      await palvelin("/palaute", { t, l: "levyjahti", v: `Levyjahti beta (${versio}), ${alusta}, ${selain}` });
      $("h-palaute-teksti").value = "";
      $("h-palaute-tila").textContent = "Kiitos! Viestisi tuli perille.";
    } catch { $("h-palaute-tila").textContent = "Viesti ei lähtenyt. Yritä hetken päästä uudestaan."; }
    nappi.disabled = false;
  }

  async function jaa() {
    const [, kk, pp] = tila.pvm.split("-").map(Number);
    const rivit = tila.peli.vastaukset.map((v) => (!v || v.ohi ? "⬛" : taso(v.pisteet).merkki));
    const teksti = [tila.vapaa ? "Levyjahti, vapaa peli" : `Levyjahti ${pp}.${kk}.`, rivit.join(""), `${yhteensa()} / ${tila.kysymykset.length * 100} p`,
      "https://hittispotti.fi/levyjahti"].join("\n");
    if (navigator.share) { try { await navigator.share({ text: teksti }); return; } catch (e) { if (e && e.name === "AbortError") return; } }
    try { await navigator.clipboard.writeText(teksti); $("h-jaa").textContent = "Kopioitu"; } catch { /* ei leikepöytää */ }
  }

  async function kaynnista() {
    // Paikallisesti peli tarvitsee palvelimen; ?kokeile on testejä varten,
    // jotka ohjaavat palvelinkutsut paikalliseen kopioon.
    if (PAIKALLINEN && !new URLSearchParams(location.search).has("kokeile")) {
      $("h-lataus").textContent = "Peli tarvitsee palvelimen: kokeile testisivulla.";
      return;
    }
    // Testisivulla ?p=VVVV-KK-PP pelaa minkä tahansa päivän.
    const testiPaiva = new URLSearchParams(location.search).get("p");
    if ((TESTISIVU || PAIKALLINEN) && /^20\d\d-\d\d-\d\d$/.test(testiPaiva || "") && testiPaiva !== tila.pvm) { tila.pvm = testiPaiva; tila.testiPaiva = true; }
    tila.kysymykset = (await palvelin(`/harvinainen/paiva?p=${tila.pvm}`)).kysymykset;
    const idt = tila.kysymykset.map((k) => k.id).join();
    const tallennettu = store.get(tila.pvm, null);
    tila.peli = tallennettu && tallennettu.idt === idt ? tallennettu : { idt, vastaukset: [] };
    $("h-lataus").hidden = true;
    muistaNahdyt(tila.kysymykset);
    const valmis = tila.peli.vastaukset.length >= tila.kysymykset.length;
    const vapaaAlku = valmis && new URLSearchParams(location.search).has("vapaa");
    if (valmis && !vapaaAlku) { naytaTulos(); return; }
    piirraAlku();
    // Päivän peli on jo pelattu, joten ainoa nappi aloittaa vapaan pelin.
    if (vapaaAlku) { $("h-aloita").hidden = true; $("h-vapaa").textContent = "Aloita vapaa peli"; $("h-vapaa").classList.add("h-nappi-paa", "h-nappi-koko"); }
    nayta("alku");
  }

  document.addEventListener("DOMContentLoaded", () => {
    avaaKauppa();
    // Pelin aikana sivu ei vierity: muuten iOS siirtää näkymää näppäimistön
    // ollessa auki ja alalaidan vastausrivi liikkuu sormen mukana.
    document.addEventListener("touchmove", (e) => {
      if (document.body.classList.contains("h-pelissa")) e.preventDefault();
    }, { passive: false });
    addEventListener("resize", () => {
      if (!$("h-kysymys").classList.contains("h-vastattu")) { const a = kokoAsento(); asetaKamera(a.k, a.x, a.y); }
    });
    aanet.piirra();
    // Selain päästää äänen läpi vasta painalluksesta, ja iPhone voi katkaista sen taustalla.
    for (const tapahtuma of ["pointerup", "keydown"]) document.addEventListener(tapahtuma, () => aanet.heraa(), { passive: true });
    $("h-aanet").addEventListener("click", aanet.vaihda);
    $("h-aanet").addEventListener("pointerdown", (e) => e.preventDefault());
    $("h-aloita").addEventListener("click", () => { tila.nyt = tila.peli.vastaukset.length; aloitaKysymys(); });
    // Vastaa, Kyllä ja En eivät vie kohdistusta kentästä. Muuten näppäimistö
    // sulkeutuisi ja nousisi heti takaisin.
    $("h-lomake").addEventListener("mousedown", (e) => { if (e.target.closest("button")) e.preventDefault(); });
    $("h-lomake").addEventListener("submit", (e) => { e.preventDefault(); yrita(); });
    $("h-en").addEventListener("click", hylkaaEhdotus);
    // Napit eivät vie kohdistusta kentästä, joten näppäimistö ei sulkeudu.
    $("h-valinta").addEventListener("pointerdown", (e) => e.preventDefault());
    // Kirjoittamisen jatkaminen on sama kuin En.
    $("h-kentta").addEventListener("input", () => { if (tila.ehdotus) { piilotaEhdotus(); $("h-viesti").textContent = ""; } });
    $("h-seuraava").addEventListener("click", seuraava);
    $("h-rivit").addEventListener("click", (e) => { const n = e.target.closest(".h-r-hylatty button"); if (n) ilmoitaOikeaksi(n); });
    $("h-jaa").addEventListener("click", jaa);
    $("h-palaute").addEventListener("submit", lahetaPalaute);
    $("h-vapaa").addEventListener("click", pelaaVapaata);
    $("h-uusi").addEventListener("click", pelaaVapaata);
    // Vapaasta pelistä nuoli vie Levyjahdin alkuun, päivän pelistä etusivulle.
    document.querySelector(".h-takaisin").addEventListener("click", (e) => {
      if (tila.vapaa) { e.preventDefault(); location.href = location.pathname; }
    });
    kaynnista().catch((e) => { console.error(e); $("h-lataus").textContent = "Lataus ei onnistunut. Päivitä sivu."; });
  });
})();
