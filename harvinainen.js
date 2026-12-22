/* Harvinaisin: Krillionin tapainen musiikkipeli. Seitsemän kysymystä
 * päivässä, 25 sekuntia kysymystä kohti. Pelaaja kirjoittaa vastauksen
 * itse, ja pisteet tulevat siitä, kuinka harva muu keksii saman: yleisin
 * oikea vastaus 10 p, harvinaisin 100 p.
 *
 * Kysymykset ja vastauslistat ovat hakemistossa harvinainen/
 * (scripts/harvinainen/tee_peli.py). Kysymys on lista ja ehto: "Nimeä
 * brittiläinen yhtye" = lista ulkomaiset, tagit yhtye ja Britannia.
 * Laajoissa listoissa on tuhansia vastauksia Wikidatasta.
 *
 * Jokaisella vastauksella on suosio (Wikipedia-kieliversiot, HittiSpotin
 * tunnistustilastot, iTunesin suosiojärjestys). Ennuste = suosio^alfa /
 * summa ehdon täyttävistä, ja alfa on laskettu kysymykselle valmiiksi.
 *
 * Harvinaisuus = (oikeat vastaukset + K * ennuste) / (kaikki + K).
 * Alussa ennuste ratkaisee, ja oikeat vastaukset ottavat vallan sitä mukaa
 * kuin niitä kertyy. Määrät ovat kysymyskohtaisia kaikkien päivien yli
 * (palvelin/index.js, /harvinainen), joten kysymyksen tullessa uudestaan
 * pohjana ovat kaikki aiemmat vastaukset.
 *
 * Pisteet lukittuvat vastaushetkellä. Tulosnäkymän prosentit päivittyvät,
 * kun muut pelaavat, mutta jo saadut pisteet eivät muutu.
 *
 * Vastaus etsitään koko listasta kirjoitusvirheistä huolimatta. Jos se on
 * listalla mutta ei täytä ehtoa, peli kertoo sen. Jos sitä ei tunnisteta,
 * pelaaja voi yrittää uudestaan, ja teksti tallentuu palvelimelle, jotta
 * puuttuvat vastaukset voi lisätä listoille.
 */
(() => {
  "use strict";

  const PALVELIN = "https://hittispotti-tilastot.hittispotti.workers.dev";
  const PAIVASSA = 7;
  const AIKA = 25;            // sekuntia kysymystä kohti
  const K = 30;               // ennusteen paino pelaajina
  const ALKU = Date.UTC(2026, 11, 22);   // päivä 0
  const STORE = "hittispotti:harv3:";

  // ---------- Apufunktiot ----------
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
  /* Sama normalisointi kuin pankki.py:n nrm(): pienet kirjaimet, ei
   * tarkkeita, vain kirjaimet ja numerot. & on "ja". */
  function normalize(s) {
    return String(s).toLowerCase()
      .normalize("NFD").replace(/[\u0300-\u036f]/g, "")
      .replace(/&/g, " ja ").replace(/[^a-z0-9]+/g, " ").trim();
  }
  const pad = (n) => String(n).padStart(2, "0");
  const paivaAvain = (d = new Date()) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  const paivaNumero = (k) => {
    const [y, m, d] = k.split("-").map(Number);
    return Math.round((Date.UTC(y, m - 1, d) - ALKU) / 86400000);
  };

  // ---------- Kysymykset ----------
  /* Lista tunnistusta varten. Rivi: [id, nimi, suosio, "alias|alias", "tagit"].
   * Hakemisto: alias -> rivit suosituin ensin (sama alias voi olla usealla,
   * esim. kahdella samannimisellä artistilla). */
  function valmisteleLista(data) {
    const rivit = data.v.map(([id, nimi, pop, al, tagit]) => ({ id, nimi, pop, tagit: new Set(String(tagit || "").split(" ")) }));
    const hakemisto = new Map();
    const lisaa = (alias, r) => {
      for (const a of [alias, alias.replace(/^the /, "")]) {
        if (!a) continue;
        if (!hakemisto.has(a)) hakemisto.set(a, []);
        if (!hakemisto.get(a).includes(r)) hakemisto.get(a).push(r);
      }
    };
    data.v.forEach(([, nimi, , al], i) => {
      lisaa(normalize(nimi), rivit[i]);
      for (const a of String(al || "").split("|")) lisaa(normalize(a), rivit[i]);
    });
    return { rivit, hakemisto, aliakset: [...hakemisto.keys()] };
  }

  /* Täyttääkö rivi kysymyksen ehdon. e.t: tagiryhmät (jokaisesta ryhmästä
   * jokin), e.a: nimen alkukirjain (the-sana ohitetaan), e.s: sana nimessä. */
  function taytyy(r, e) {
    if ((e.t || []).some((ryhma) => !ryhma.some((t) => r.tagit.has(t)))) return false;
    const n = normalize(r.nimi);
    if (e.a && !n.replace(/^the /, "").startsWith(e.a)) return false;
    if (e.s && !n.includes(e.s)) return false;
    return true;
  }

  /* Kysymys listan päällä: ehdon täyttävät vastaukset ennusteineen. */
  function valmistele(k, lista) {
    const e = k.e || {};
    const sopivat = lista.rivit.filter((r) => taytyy(r, e));
    const painot = sopivat.map((r) => Math.pow(Math.max(r.pop, 1e-6), k.al || 1));
    const summa = painot.reduce((a, b) => a + b, 0);
    const vastaukset = sopivat.map((r, i) => ({ id: r.id, nimi: r.nimi, ennuste: painot[i] / summa, rivi: r }));
    const sopiva = new Map(vastaukset.map((v) => [v.rivi, v]));
    return { id: k.id, teksti: k.k, ehto: e, lista, vastaukset, sopiva };
  }

  /* Päivän kysymykset: jokaiselta seitsemältä paikalta yksi. Paikan
   * kysymykset ovat kiinteässä sekoitetussa järjestyksessä ja vaihtuvat
   * päivittäin, joten sama kysymys tulee uudestaan vasta kun paikan kaikki
   * muut on nähty. */
  function paivanKysymykset(kysymykset, pvm) {
    const paiva = paivaNumero(pvm);
    const out = [];
    for (let p = 1; p <= PAIVASSA; p++) {
      const idt = kysymykset.filter((k) => k.p === p).map((k) => k.id).sort();
      if (!idt.length) continue;
      const jarj = sekoita(idt, hashString(`harvinaisin:${p}`));
      const id = jarj[((paiva % jarj.length) + jarj.length) % jarj.length];
      out.push(kysymykset.find((k) => k.id === id));
    }
    return out;
  }

  // ---------- Tunnistus ----------
  /* Editointietäisyys (vierekkäinen vaihto lasketaan yhdeksi virheeksi). */
  function etaisyys(a, b, raja) {
    if (Math.abs(a.length - b.length) > raja) return raja + 1;
    const d = Array.from({ length: a.length + 1 }, (_, i) => [i]);
    for (let j = 1; j <= b.length; j++) d[0][j] = j;
    for (let i = 1; i <= a.length; i++) {
      let rivinMin = Infinity;
      for (let j = 1; j <= b.length; j++) {
        const c = a[i - 1] === b[j - 1] ? 0 : 1;
        d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + c);
        if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) d[i][j] = Math.min(d[i][j], d[i - 2][j - 2] + 1);
        rivinMin = Math.min(rivinMin, d[i][j]);
      }
      if (rivinMin > raja) return raja + 1;
    }
    return d[a.length][b.length];
  }
  const sallittu = (pituus) => (pituus <= 4 ? 0 : pituus <= 8 ? 1 : 2);

  /* Etsii vastauksen koko listasta. Palauttaa { v, sopii } tai null:
   * v on kysymyksen vastaus (ennusteineen) kun sopii, muuten listan rivi.
   * Järjestys: täsmälleen sama, kirjoitusvirhe, alku ("kaikki häipyy" =
   * "Kaikki häipyy, on vain nyt") kun alku sopii vain yhteen. Ehdon
   * täyttävä voittaa samanarvoisen, joka ei täytä. */
  function tunnista(kysymys, teksti) {
    const t = normalize(teksti);
    if (!t) return null;
    const { hakemisto, aliakset } = kysymys.lista;
    const tulos = (rivit) => {
      const sopiva = rivit.find((r) => kysymys.sopiva.has(r));
      return sopiva ? { v: kysymys.sopiva.get(sopiva), sopii: true } : { v: rivit[0], sopii: false };
    };
    const suora = hakemisto.get(t) || hakemisto.get(t.replace(/^the /, ""));
    if (suora) return tulos(suora);
    let parhaat = [], parasD = Infinity;
    for (const a of aliakset) {
      const raja = Math.min(sallittu(t.length), sallittu(a.length));
      if (!raja) continue;
      const d = etaisyys(t, a, raja);
      if (d > raja || d > parasD) continue;
      if (d < parasD) { parhaat = []; parasD = d; }
      parhaat.push(...hakemisto.get(a));
    }
    if (parhaat.length) return tulos(parhaat.sort((x, y) => (kysymys.sopiva.has(y) - kysymys.sopiva.has(x)) || y.pop - x.pop));
    if (t.length >= 6) {
      const alut = new Set();
      for (const a of aliakset) if (a.startsWith(t + " ")) for (const r of hakemisto.get(a)) alut.add(r);
      const sopivat = [...alut].filter((r) => kysymys.sopiva.has(r));
      if (sopivat.length === 1) return tulos(sopivat);
      if (!sopivat.length && alut.size === 1) return tulos([...alut]);
    }
    return null;
  }

  // ---------- Pisteet ----------
  /* Osuus muista pelaajista, jotka antavat saman vastauksen. maarat:
   * { vastausId: n } palvelimelta. Pelaajan omaa vastausta ei lasketa:
   * pisteet kertovat, kuinka moni muu keksi saman. */
  function osuus(v, maarat) {
    const m = maarat || {};
    const kaikki = Object.values(m).reduce((a, b) => a + b, 0);
    return ((m[v.id] || 0) + K * v.ennuste) / (kaikki + K);
  }

  /* Oikea vastaus antaa aina vähintään 10 p. 20 % vastaajista = 12 p, ja
   * jokainen puolitus tuo 20 p lisää: 1 % = 98 p, harvempi 100 p. */
  function pisteet(o) {
    return Math.max(10, Math.min(100, Math.round(20 * Math.log2(0.3 / o))));
  }

  const ydin = { valmisteleLista, valmistele, taytyy, paivanKysymykset, tunnista, etaisyys, osuus, pisteet, normalize, PAIVASSA, AIKA, K };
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

  const tila = { pvm: paivaAvain(), kysymykset: [], peli: null, nyt: 0, ajastin: 0, loppuu: 0, maarat: {} };

  async function haeMaarat() {
    if (PAIKALLINEN) return {};
    try {
      const k = tila.kysymykset.map((x) => x.id).join(",");
      const r = await fetch(`${PALVELIN}/harvinainen?k=${encodeURIComponent(k)}`);
      return r.ok ? (await r.json()).m || {} : {};
    } catch { return {}; }
  }

  async function laheta() {
    const p = tila.peli;
    if (PAIKALLINEN || p.lahetetty) return;
    const v = p.vastaukset.map((x, i) => (x && x.id ? [tila.kysymykset[i].id, x.id] : null)).filter(Boolean);
    const t = p.tuntemattomat.slice(0, 15);
    if (!v.length && !t.length) { p.lahetetty = true; tallenna(); return; }
    try {
      const r = await fetch(`${PALVELIN}/harvinainen`, {
        method: "POST", body: JSON.stringify({ p: tila.pvm, v, t }), headers: { "content-type": "text/plain" },
      });
      if (r.ok) { p.lahetetty = true; tallenna(); }
    } catch { /* yritetään seuraavalla avauksella */ }
  }

  const tallenna = () => store.set(tila.pvm, tila.peli);

  function nayta(nakyma) {
    for (const n of ["alku", "kysymys", "tulos"]) $(`h-${n}`).hidden = n !== nakyma;
    window.scrollTo(0, 0);
  }

  // Kysymys
  function aloitaKysymys() {
    const k = tila.kysymykset[tila.nyt];
    $("h-edistys").textContent = `${tila.nyt + 1}/${tila.kysymykset.length}`;
    $("h-iso").textContent = k.teksti;
    $("h-kentta").value = "";
    $("h-viesti").textContent = "";
    $("h-lomake").hidden = false;
    $("h-paljastus").hidden = true;
    $("h-kysymys").classList.remove("h-vastattu");
    nayta("kysymys");
    $("h-kentta").focus();
    tila.loppuu = Date.now() + AIKA * 1000;
    clearInterval(tila.ajastin);
    tila.ajastin = setInterval(tikitys, 200);
    tikitys();
  }

  function tikitys() {
    const jaljella = Math.max(0, tila.loppuu - Date.now());
    $("h-aika").style.transform = `scaleX(${jaljella / (AIKA * 1000)})`;
    $("h-aika-teksti").textContent = `${Math.ceil(jaljella / 1000)} s`;
    $("h-aika-teksti").classList.toggle("h-kiire", jaljella < 8000);
    if (!jaljella) lukitse(null);
  }

  function yrita() {
    const teksti = $("h-kentta").value.trim();
    if (!teksti) return;
    const k = tila.kysymykset[tila.nyt];
    const osuma = tunnista(k, teksti);
    if (osuma && osuma.sopii) { lukitse(osuma.v); return; }
    if (osuma) {
      const e = k.ehto;
      const syy = e.a && !normalize(osuma.v.nimi).replace(/^the /, "").startsWith(e.a) ? `ei ala ${e.a.toUpperCase()}-kirjaimella`
        : e.s && !normalize(osuma.v.nimi).includes(e.s) ? `nimessä ei ole sanaa ${e.s}` : "ei sovi tähän kysymykseen";
      $("h-viesti").textContent = `${osuma.v.nimi} ${syy}. Keksi toinen.`;
      $("h-kentta").select();
      return;
    }
    const t = [k.id, teksti.slice(0, 60)];
    if (!tila.peli.tuntemattomat.some((x) => x[0] === t[0] && normalize(x[1]) === normalize(t[1]))) {
      tila.peli.tuntemattomat.push(t);
      tallenna();
    }
    $("h-viesti").textContent = `Emme tunnista vastausta "${teksti}". Tarkista kirjoitusasu tai keksi toinen.`;
    $("h-kentta").select();
  }

  function lukitse(v) {
    if ($("h-lomake").hidden) return;
    clearInterval(tila.ajastin);
    const k = tila.kysymykset[tila.nyt];
    const m = tila.maarat[k.id] || {};
    const tulos = v ? { id: v.id, nimi: v.nimi, osuus: osuus(v, m), pisteet: pisteet(osuus(v, m)) } : { ohi: true, pisteet: 0 };
    tila.peli.vastaukset[tila.nyt] = tulos;
    tallenna();
    $("h-lomake").hidden = true;
    paljasta(k, tulos, m);
  }

  /* Paljastus: pisteet, oma osuus ja yleisimmät vastaukset palkkeina. */
  function paljasta(k, tulos, m) {
    const p = $("h-paljastus");
    p.hidden = false;
    $("h-kysymys").classList.add("h-vastattu");
    $("h-p-pisteet").textContent = "0";
    $("h-p-vastaus").textContent = tulos.ohi ? "Ei vastausta" : tulos.nimi;
    $("h-p-osuus").textContent = tulos.ohi ? "Aika loppui."
      : tulos.osuus >= 0.2 ? `Yleinen vastaus: noin ${pros(tulos.osuus)} vastaa samoin.`
        : tulos.osuus >= 0.05 ? `Noin ${pros(tulos.osuus)} vastaa samoin.`
          : `Harvinainen! ${tulos.osuus < 0.01 ? "Alle 1 %" : `Vain ${pros(tulos.osuus)}`} vastaa samoin.`;
    $("h-p-palkit").innerHTML = palkit(k, m, tulos.id);
    laskuri($("h-p-pisteet"), tulos.pisteet);
    const viimeinen = tila.nyt === tila.kysymykset.length - 1;
    $("h-seuraava").textContent = viimeinen ? "Katso tulos" : "Seuraava kysymys";
    $("h-seuraava").focus();
  }

  function palkit(k, m, omaId) {
    const rivit = k.vastaukset.map((v) => ({ v, o: osuus(v, m) })).sort((a, b) => b.o - a.o);
    const nayta = rivit.slice(0, 5);
    const oma = rivit.find((r) => r.v.id === omaId);
    if (oma && !nayta.includes(oma)) nayta.push(oma);
    const max = rivit[0].o;
    return `<p class="h-palkit-otsikko">Yleisimmät vastaukset</p>` + nayta.map((r) => `
      <div class="h-palkki${r.v.id === omaId ? " h-oma" : ""}">
        <span class="h-palkki-nimi">${esc(r.v.nimi)}</span>
        <span class="h-palkki-pros">${pros(r.o)}</span>
        <i style="transform:scaleX(${(r.o / max).toFixed(3)})"></i>
      </div>`).join("");
  }

  function laskuri(el, loppu) {
    const alku = performance.now();
    const kesto = 600 + loppu * 6;
    const askel = (nyt) => {
      const t = Math.min(1, (nyt - alku) / kesto);
      el.textContent = String(Math.round(loppu * (1 - Math.pow(1 - t, 3))));
      if (t < 1) requestAnimationFrame(askel);
    };
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) el.textContent = String(loppu);
    else requestAnimationFrame(askel);
  }

  function seuraava() {
    if (tila.nyt < tila.kysymykset.length - 1) { tila.nyt++; aloitaKysymys(); } else naytaTulos();
  }

  // Tulos
  async function naytaTulos() {
    nayta("tulos");
    const yht = tila.peli.vastaukset.reduce((a, v) => a + ((v && v.pisteet) || 0), 0);
    $("h-pisteet").textContent = `${yht}`;
    $("h-maksimi").textContent = `/ ${tila.kysymykset.length * 100} pistettä`;
    piirraRivit(tila.maarat);
    await laheta();
    const uudet = await haeMaarat();
    if (Object.keys(uudet).length) { tila.maarat = uudet; piirraRivit(uudet); }
  }

  function piirraRivit(maarat) {
    $("h-rivit").innerHTML = tila.kysymykset.map((k, i) => {
      const v = tila.peli.vastaukset[i] || { ohi: true, pisteet: 0 };
      const m = maarat[k.id] || {};
      const yleisimmat = k.vastaukset.map((x) => ({ x, o: osuus(x, m) })).sort((a, b) => b.o - a.o).slice(0, 3)
        .map((r) => `${esc(r.x.nimi)} ${pros(r.o)}`).join(", ");
      return `<li>
        <p class="h-r-kysymys">${esc(k.teksti)}</p>
        <p class="h-r-vastaus"><span>${v.ohi ? "Ei vastausta" : esc(v.nimi)}</span><b>${v.pisteet} p</b></p>
        <p class="h-r-muut">Yleisimmät: ${yleisimmat}.</p>
      </li>`;
    }).join("");
  }

  async function jaa() {
    const yht = tila.peli.vastaukset.reduce((a, v) => a + ((v && v.pisteet) || 0), 0);
    const [, kk, pp] = tila.pvm.split("-").map(Number);
    const rivit = tila.peli.vastaukset.map((v) => (!v || v.ohi ? "▫️ 0" : `${v.pisteet >= 60 ? "💎" : v.pisteet >= 25 ? "🔹" : "▪️"} ${v.pisteet}`));
    const teksti = [`Harvinaisin ${pp}.${kk}.`, rivit.join("  "), `${yht} / ${tila.kysymykset.length * 100}`,
      "https://hittispotti.fi/harvinainen"].join("\n");
    if (navigator.share) { try { await navigator.share({ text: teksti }); return; } catch (e) { if (e && e.name === "AbortError") return; } }
    try { await navigator.clipboard.writeText(teksti); $("h-jaa").textContent = "Kopioitu"; } catch { /* ei leikepöytää */ }
  }

  async function kaynnista() {
    if (TUOTANTO) { $("h-tulossa").hidden = false; $("h-lataus").hidden = true; return; }
    const hae = (nimi) => fetch(`harvinainen/${nimi}.json?k=${versio}`).then((r) => { if (!r.ok) throw new Error(nimi); return r.json(); });
    const paivan = paivanKysymykset((await hae("kysymykset")).kysymykset, tila.pvm);
    const listat = new Map();
    await Promise.all([...new Set(paivan.map((k) => k.l))].map(async (l) => listat.set(l, valmisteleLista(await hae(l)))));
    tila.kysymykset = paivan.map((k) => valmistele(k, listat.get(k.l)));
    tila.maarat = await haeMaarat();
    tila.peli = store.get(tila.pvm, null) || { vastaukset: [], tuntemattomat: [], lahetetty: false };
    $("h-lataus").hidden = true;
    if (tila.peli.vastaukset.length >= tila.kysymykset.length) { naytaTulos(); return; }
    nayta("alku");
  }

  document.addEventListener("DOMContentLoaded", () => {
    $("h-aloita").addEventListener("click", () => { tila.nyt = tila.peli.vastaukset.length; aloitaKysymys(); });
    $("h-lomake").addEventListener("submit", (e) => { e.preventDefault(); yrita(); });
    $("h-ohita").addEventListener("click", () => lukitse(null));
    $("h-seuraava").addEventListener("click", seuraava);
    $("h-jaa").addEventListener("click", jaa);
    kaynnista().catch((e) => { console.error(e); $("h-lataus").textContent = "Lataus ei onnistunut. Päivitä sivu."; });
  });
})();
