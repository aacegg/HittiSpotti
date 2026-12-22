/* Harvinaisin: päivän musiikkitehtävät, joissa pisteet tulevat vastauksen
 * harvinaisuudesta. Kokeiluversio omalla sivullaan (harvinainen.html), jotta
 * se ei koske pääpeliin ennen kuin pisteytys on todettu toimivaksi.
 *
 * Päivän tehtävät arvotaan pelkästä päivämäärästä samoin kuin päivän
 * biisit, joten kaikilla on samat tehtävät ilman palvelinta. Vastaus
 * valitaan hakulistasta, joten kirjoitusasu ei ratkaise. Oikeellisuus
 * tarkistetaan katalogista ja ArtistiSpotin artistitiedoista.
 *
 * Harvinaisuus: palvelin laskee montako pelaajaa antoi minkäkin vastauksen
 * (palvelin/index.js, /harvinainen). Aamulla pelaajia on vähän, joten
 * jokaisella vastauksella on lisäksi ennakkopaino: biisin vaikeustaso ja
 * hittimerkintä, artistin biisien määrä katalogissa. Paino vastaa K:ta
 * pelaajaa ja hukkuu sitä mukaa kun oikeita vastauksia tulee. Pisteet siis
 * tarkentuvat päivän mittaan, ja sivu kertoo sen.
 */
(() => {
  "use strict";

  const PALVELIN = "https://hittispotti-tilastot.hittispotti.workers.dev";
  const TEHTAVIA = 5;
  const AIKA = 30;            // sekuntia tehtävää kohti
  const K = 20;               // ennakkopainon paino pelaajina
  const ALKU = Date.UTC(2026, 11, 22);   // päivä 0
  const STORE = "hittispotti:harv:";

  /* Pisteportaat: osuus pelaajista jotka antoivat saman vastauksen. */
  const PORTAAT = [
    [0.25, 10, "Yleinen"],
    [0.10, 25, "Tuttu"],
    [0.04, 50, "Harvinainen"],
    [0.01, 75, "Tosi harvinainen"],
    [0, 100, "Yksi sadasta"],
  ];

  // ---------- Apufunktiot (samat kuin app.js:ssä) ----------
  function hashString(str) {
    let h = 2166136261 >>> 0;
    for (let i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 16777619); }
    return h >>> 0;
  }
  function mulberry32(seed) {
    let a = seed >>> 0;
    return () => {
      a = (a + 0x6D2B79F5) >>> 0;
      let t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function sekoita(lista, siemen) {
    const r = mulberry32(siemen);
    const out = lista.slice();
    for (let i = out.length - 1; i > 0; i--) {
      const j = Math.floor(r() * (i + 1));
      [out[i], out[j]] = [out[j], out[i]];
    }
    return out;
  }
  function normalize(s) {
    return String(s).toLowerCase()
      .replace(/ä/g, "a").replace(/ö/g, "o").replace(/å/g, "a")
      .normalize("NFD").replace(/[\u0300-\u036f]/g, "")
      .replace(/&/g, " ja ").replace(/[^a-z0-9 ]+/g, " ").replace(/\s+/g, " ").trim();
  }
  const pad = (n) => String(n).padStart(2, "0");
  const paivaAvain = (d = new Date()) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  const paivaNumero = (k) => {
    const [y, m, d] = k.split("-").map(Number);
    return Math.round((Date.UTC(y, m - 1, d) - ALKU) / 86400000);
  };

  /* Biisin esittäjät: "A & B feat. C" -> [A, B, C]. Tehtävä "Nimeä biisi
   * tältä artistilta" hyväksyy myös yhteisbiisit ja vierailut, myös kun
   * vierailija on nimessä: "Nelostie (feat. Juha Tapio)". */
  function esittajat(artist, title = "") {
    const vieras = (/\((?:feat\.?|ft\.?|featuring)\s+([^)]+)\)/i.exec(title) || [])[1] || "";
    return [artist, vieras].filter(Boolean).join(" & ")
      .split(/\s+(?:&|feat\.?|ft\.?|ja|x)\s+|,\s+/i).map((s) => s.trim()).filter(Boolean);
  }

  const GENRE_PIENI = { Pop: "pop", Rap: "rap", Rock: "rock", Iskelmä: "iskelmä", Metalli: "metalli",
    Elektroninen: "elektroninen", Reggae: "reggae", Muu: "muu" };
  const SONG_PAINO = { 1: 8, 2: 4, 3: 2, 4: 1, 5: 0.5 };

  // ---------- Tehtävät ----------
  /* Rakentaa tehtävätyypit ehdokkaineen. Jokainen ehdokas on
   * { iso, ohje, tyyppi: "biisi"|"artisti", kelpaa: Set(id) }.
   * Vain ehdokkaat, joilla on tarpeeksi oikeita vastauksia: kun oikeita
   * on vähän, kaikki keksivät samat eikä harvinaisuutta synny. */
  function teeTyypit(kat, artistit) {
    const biisit = kat.filter((s) => s.id && s.artist && s.title && s.year);
    const tyypit = [];

    // 1. Artistin biisit
    const artistinBiisit = new Map();
    for (const s of biisit) for (const a of esittajat(s.artist, s.title)) {
      if (!artistinBiisit.has(a)) artistinBiisit.set(a, new Set());
      artistinBiisit.get(a).add(String(s.id));
    }
    tyypit.push([...artistinBiisit].filter(([, v]) => v.size >= 8).sort(([a], [b]) => (a < b ? -1 : 1))
      .map(([a, v]) => ({ iso: a, ohje: "Nimeä biisi tältä artistilta", tyyppi: "biisi", kelpaa: v })));

    // 2. Vuoden biisit
    const vuodet = new Map();
    for (const s of biisit) {
      if (!vuodet.has(s.year)) vuodet.set(s.year, new Set());
      vuodet.get(s.year).add(String(s.id));
    }
    tyypit.push([...vuodet].filter(([, v]) => v.size >= 20).sort(([a], [b]) => a - b)
      .map(([y, v]) => ({ iso: String(y), ohje: "Nimeä biisi tältä vuodelta", tyyppi: "biisi", kelpaa: v })));

    // 3. Vuosikymmenen tyylilaji
    const kymmen = new Map();
    for (const s of biisit) {
      if (!s.g || !GENRE_PIENI[s.g] || s.g === "Muu") continue;
      const k = `${Math.floor(s.year / 10) * 10}|${s.g}`;
      if (!kymmen.has(k)) kymmen.set(k, new Set());
      kymmen.get(k).add(String(s.id));
    }
    tyypit.push([...kymmen].filter(([, v]) => v.size >= 25).sort(([a], [b]) => (a < b ? -1 : 1))
      .map(([k, v]) => {
        const [d, g] = k.split("|");
        return { iso: `${d}-luvun ${GENRE_PIENI[g]}`, ohje: "Nimeä biisi", tyyppi: "biisi", kelpaa: v };
      }));

    // 4. Maakunnan artistit
    const maakunnat = new Map();
    for (const a of artistit) {
      if (!a.a || a.a === "Ulkomaat") continue;
      if (!maakunnat.has(a.a)) maakunnat.set(a.a, new Set());
      maakunnat.get(a.a).add(a.id);
    }
    tyypit.push([...maakunnat].filter(([, v]) => v.size >= 6).sort(([a], [b]) => (a < b ? -1 : 1))
      .map(([m, v]) => ({ iso: m, ohje: "Nimeä artisti tästä maakunnasta", tyyppi: "artisti", kelpaa: v })));

    // 5. Debyytin vuosikymmen ja kokoonpano
    const debyytit = new Map();
    for (const a of artistit) {
      if (!a.v) continue;
      const laji = a.j > 1 ? "yhtye" : a.s === "Nainen" ? "naisartisti" : a.s === "Mies" ? "miesartisti" : null;
      if (!laji) continue;
      const k = `${Math.floor(a.v / 10) * 10}|${laji}`;
      if (!debyytit.has(k)) debyytit.set(k, new Set());
      debyytit.get(k).add(a.id);
    }
    tyypit.push([...debyytit].filter(([, v]) => v.size >= 6).sort(([a], [b]) => (a < b ? -1 : 1))
      .map(([k, v]) => {
        const [d, laji] = k.split("|");
        return { iso: `${d}-luvulla debytoinut ${laji}`, ohje: "Nimeä artisti", tyyppi: "artisti", kelpaa: v };
      }));

    return tyypit;
  }

  /* Päivän tehtävät: yksi jokaisesta tyypistä. Ehdokkaat käydään läpi
   * sekoitetussa järjestyksessä kierros kerrallaan, joten sama tehtävä
   * toistuu vasta kun tyypin kaikki ehdokkaat on nähty. */
  function paivanTehtavat(tyypit, pvm) {
    const paiva = paivaNumero(pvm);
    return tyypit.slice(0, TEHTAVIA).map((ehdokkaat, t) => {
      const n = ehdokkaat.length;
      const kierros = Math.floor(paiva / n);
      const jarj = sekoita(ehdokkaat, hashString(`harvinainen:${t}:${kierros}`));
      return jarj[((paiva % n) + n) % n];
    });
  }

  // ---------- Pisteet ----------
  function ennakko(tehtava, painot) {
    let summa = 0;
    for (const id of tehtava.kelpaa) summa += painot.get(id) || 1;
    return (id) => (painot.get(id) || 1) / summa;
  }

  /* Osuus pelaajista, joka antoi saman vastauksen. maarat: { vastaus: n }
   * palvelimelta, oma vastaus mukana. */
  function osuus(id, maarat, ennakkoOsuus) {
    const kaikki = Object.values(maarat || {}).reduce((a, b) => a + b, 0);
    const oma = (maarat && maarat[id]) || 0;
    return (oma + K * ennakkoOsuus) / (kaikki + K);
  }

  function porras(o) {
    for (const [raja, pisteet, nimi] of PORTAAT) if (o >= raja) return { pisteet, nimi };
    return { pisteet: PORTAAT.at(-1)[1], nimi: PORTAAT.at(-1)[2] };
  }

  const ydin = { teeTyypit, paivanTehtavat, osuus, porras, ennakko, esittajat, normalize, PORTAAT, TEHTAVIA, K };
  if (typeof module !== "undefined") { module.exports = ydin; return; }
  if (typeof document === "undefined") return;

  // ---------- Sivu ----------
  const $ = (id) => document.getElementById(id);
  const TUOTANTO = /(^|\.)hittispotti\.fi$/.test(location.hostname);
  const PAIKALLINEN = /^(localhost|127\.0\.0\.1|\[::1\])$/.test(location.hostname) || location.protocol === "file:";
  const versio = new URL(document.currentScript.src).searchParams.get("v") || "1";
  const store = {
    get(k, oletus) { try { const r = localStorage.getItem(STORE + k); return r ? JSON.parse(r) : oletus; } catch { return oletus; } },
    set(k, v) { try { localStorage.setItem(STORE + k, JSON.stringify(v)); } catch { /* yksityinen tila */ } },
  };
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const pros = (o) => (o < 0.01 ? "alle 1 %" : `${Math.round(o * 100)} %`);

  const tila = { pvm: paivaAvain(), tehtavat: [], vastaukset: [], nyt: 0, ajastin: 0, loppuu: 0,
    biisit: [], artistit: [], painot: new Map(), nimet: new Map(), maarat: {}, valittu: null };

  async function haeMaarat() {
    if (PAIKALLINEN) return {};
    try {
      const r = await fetch(`${PALVELIN}/harvinainen?p=${tila.pvm}`);
      return r.ok ? (await r.json()).t || {} : {};
    } catch { return {}; }
  }

  async function laheta() {
    if (PAIKALLINEN || store.get(`lahetetty:${tila.pvm}`, false)) return;
    const v = tila.vastaukset.map((x, i) => (x && x.oikein ? [i, x.id] : null)).filter(Boolean);
    if (!v.length) { store.set(`lahetetty:${tila.pvm}`, true); return; }
    try {
      const r = await fetch(`${PALVELIN}/harvinainen`, {
        method: "POST", body: JSON.stringify({ p: tila.pvm, v }), headers: { "content-type": "text/plain" },
      });
      if (r.ok) store.set(`lahetetty:${tila.pvm}`, true);
    } catch { /* yritetään seuraavalla avauksella */ }
  }

  async function lataa() {
    const [kat, artistit] = await Promise.all([
      fetch(`katalogi.json?k=${versio}`).then((r) => r.json()),
      fetch(`artistit.json?k=${versio}`).then((r) => r.json()),
    ]);
    tila.biisit = kat.filter((s) => s.id && s.artist && s.title)
      .map((s) => ({ id: String(s.id), nimi: `${s.artist} – ${s.title}`,
        sanat: normalize(`${s.artist} ${s.title}`).split(" "), artistiSanat: normalize(s.artist).split(" ") }));
    tila.artistit = artistit.map((a) => ({ id: a.id, nimi: a.n, sanat: normalize(a.n).split(" "), artistiSanat: normalize(a.n).split(" ") }));
    for (const s of kat) tila.painot.set(String(s.id), (SONG_PAINO[s.tier] || 1) * (s.h ? 2 : 1));
    const maara = new Map();
    for (const s of kat) for (const a of esittajat(s.artist)) maara.set(normalize(a), (maara.get(normalize(a)) || 0) + 1);
    for (const a of artistit) tila.painot.set(a.id, 1 + (maara.get(normalize(a.n)) || 0));
    for (const x of tila.biisit.concat(tila.artistit)) tila.nimet.set(x.id, x.nimi);
    tila.tehtavat = paivanTehtavat(teeTyypit(kat, artistit), tila.pvm);
  }

  function nayta(nakyma) {
    for (const n of ["alku", "tehtava", "tulos"]) $(`h-${n}`).hidden = n !== nakyma;
  }

  // Tehtävä
  function aloitaTehtava() {
    const t = tila.tehtavat[tila.nyt];
    $("h-edistys").textContent = `Tehtävä ${tila.nyt + 1}/${tila.tehtavat.length}`;
    $("h-iso").textContent = t.iso;
    $("h-ohje").textContent = t.ohje;
    $("h-kentta").value = "";
    $("h-kentta").placeholder = t.tyyppi === "biisi" ? "Artisti tai biisi" : "Artistin nimi";
    $("h-palaute").hidden = true;
    $("h-lomake").hidden = false;
    tila.valittu = null;
    piirraEhdotukset();
    nayta("tehtava");
    $("h-kentta").focus();
    tila.loppuu = Date.now() + AIKA * 1000;
    clearInterval(tila.ajastin);
    tila.ajastin = setInterval(tikitys, 100);
    tikitys();
  }

  function tikitys() {
    const jaljella = Math.max(0, tila.loppuu - Date.now());
    $("h-aika").style.width = `${(jaljella / (AIKA * 1000)) * 100}%`;
    $("h-aika-teksti").textContent = `${Math.ceil(jaljella / 1000)} s`;
    if (!jaljella) vastaa(null);
  }

  function piirraEhdotukset() {
    const t = tila.tehtavat[tila.nyt];
    const haku = normalize($("h-kentta").value);
    const lista = $("h-ehdotukset");
    if (haku.length < 2) { lista.innerHTML = ""; return; }
    const sanat = haku.split(" ");
    const joukko = t.tyyppi === "biisi" ? tila.biisit : tila.artistit;
    // Jokainen kirjoitettu sana osuu jonkin sanan alkuun: "j k" löytää
    // J. Karjalaisen eikä kaikkea missä on j- ja k-kirjain.
    // Artistin nimeen osuvat ensin: "j k" on J. Karjalainen eikä
    // Haloo Helsinki! – Vapaus käteen jää.
    const osuu = (lista) => sanat.every((w) => lista.some((y) => y.startsWith(w)));
    const kaikki = joukko.filter((x) => osuu(x.sanat));
    const osumat = kaikki.filter((x) => osuu(x.artistiSanat)).concat(kaikki.filter((x) => !osuu(x.artistiSanat))).slice(0, 8);
    lista.innerHTML = osumat.length
      ? osumat.map((x) => `<li><button type="button" data-id="${esc(x.id)}">${esc(x.nimi)}</button></li>`).join("")
      : `<li class="h-tyhja">Ei osumia</li>`;
  }

  function vastaa(id) {
    if ($("h-lomake").hidden) return;
    clearInterval(tila.ajastin);
    const t = tila.tehtavat[tila.nyt];
    const oikein = !!id && t.kelpaa.has(id);
    tila.vastaukset[tila.nyt] = id ? { id, oikein } : null;
    store.set(tila.pvm, tila.vastaukset);
    $("h-lomake").hidden = true;
    $("h-ehdotukset").innerHTML = "";
    const p = $("h-palaute");
    p.hidden = false;
    if (oikein) {
      const o = osuus(id, (tila.maarat[tila.nyt] || {}), ennakko(t, tila.painot)(id));
      const { pisteet, nimi } = porras(o);
      p.innerHTML = `<p class="h-p-otsikko">${esc(nimi)}, ${pisteet} p</p>
        <p>${esc(tila.nimet.get(id))}</p>`;
    } else {
      p.innerHTML = `<p class="h-p-otsikko">${id ? "Ei kelpaa" : "Aika loppui"}, 0 p</p>
        ${id ? `<p>${esc(tila.nimet.get(id))} ei sovi tähän.</p>` : ""}`;
    }
    const viimeinen = tila.nyt === tila.tehtavat.length - 1;
    p.insertAdjacentHTML("beforeend",
      `<button type="button" class="h-nappi h-nappi-paa" id="h-seuraava">${viimeinen ? "Katso tulos" : "Seuraava"}</button>`);
    $("h-seuraava").addEventListener("click", () => {
      if (viimeinen) naytaTulos(); else { tila.nyt++; aloitaTehtava(); }
    });
    $("h-seuraava").focus();
  }

  // Tulos
  async function naytaTulos() {
    nayta("tulos");
    await laheta();
    const maarat = await haeMaarat();
    let yht = 0;
    const rivit = tila.tehtavat.map((t, i) => {
      const v = tila.vastaukset[i];
      const m = maarat[i] || {};
      const pelaajia = Object.values(m).reduce((a, b) => a + b, 0);
      const ennakkoOsuus = ennakko(t, tila.painot);
      let tulos = "0 p";
      if (v && v.oikein) {
        const o = osuus(v.id, m, ennakkoOsuus(v.id));
        const { pisteet, nimi } = porras(o);
        yht += pisteet;
        tulos = `${nimi}, ${pisteet} p`;
      }
      const yleisimmat = Object.entries(m).sort((a, b) => b[1] - a[1]).slice(0, 3)
        .map(([id, n]) => `${esc(tila.nimet.get(id) || id)} (${pros(n / pelaajia)})`).join(", ");
      return `<li><p class="h-r-tehtava">${esc(t.iso)}</p>
        <p class="h-r-vastaus">${v ? esc(tila.nimet.get(v.id) || "") : "Ei vastausta"}${v && !v.oikein ? " (ei kelpaa)" : ""}</p>
        <p class="h-r-pisteet">${tulos}</p>
        ${pelaajia ? `<p class="h-r-muut">Yleisimmät: ${yleisimmat}</p>` : ""}</li>`;
    });
    const pelaajiaMin = Math.min(...tila.tehtavat.map((_, i) => Object.values(maarat[i] || {}).reduce((a, b) => a + b, 0)));
    $("h-pisteet").textContent = `${yht} / ${tila.tehtavat.length * 100} p`;
    $("h-tarkentuu").hidden = pelaajiaMin >= 50;
    $("h-rivit").innerHTML = rivit.join("");
    tila.yht = yht;
  }

  async function jaa() {
    const teksti = [`🔎 Harvinaisin ${tila.pvm.split("-").reverse().map(Number).slice(0, 2).join(".")}.`,
      `${tila.yht} / ${tila.tehtavat.length * 100} pistettä`, "https://hittispotti.fi"].join("\n");
    if (navigator.share) { try { await navigator.share({ text: teksti }); return; } catch (e) { if (e && e.name === "AbortError") return; } }
    try { await navigator.clipboard.writeText(teksti); $("h-jaa").textContent = "Kopioitu"; } catch { /* ei leikepöytää */ }
  }

  async function kaynnista() {
    if (TUOTANTO) { $("h-tulossa").hidden = false; $("h-lataus").hidden = true; return; }
    await lataa();
    tila.maarat = await haeMaarat();
    tila.vastaukset = store.get(tila.pvm, []);
    $("h-lataus").hidden = true;
    if (tila.vastaukset.length >= tila.tehtavat.length) { naytaTulos(); return; }
    nayta("alku");
    $("h-aloita").addEventListener("click", () => { tila.nyt = tila.vastaukset.length; aloitaTehtava(); });
    $("h-kentta").addEventListener("input", piirraEhdotukset);
    $("h-ehdotukset").addEventListener("click", (e) => {
      const b = e.target.closest("button[data-id]");
      if (b) vastaa(b.dataset.id);
    });
    $("h-ohita").addEventListener("click", () => vastaa(null));
    $("h-kentta").addEventListener("keydown", (e) => {
      if (e.key !== "Enter") return;
      e.preventDefault();
      const eka = $("h-ehdotukset").querySelector("button[data-id]");
      if (eka) vastaa(eka.dataset.id);
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    $("h-jaa").addEventListener("click", jaa);
    kaynnista().catch((e) => { console.error(e); $("h-lataus").textContent = "Lataus ei onnistunut. Päivitä sivu."; });
  });
})();
