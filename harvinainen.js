/* Harvinaisin: Krillionin tapainen musiikkipeli. Seitsemän kysymystä
 * päivässä, 25 sekuntia kysymystä kohti. Pelaaja kirjoittaa vastauksen
 * itse, ja pisteet tulevat siitä, kuinka harva muu keksii saman: yleisin
 * oikea vastaus 10 p, harvinaisin 100 p.
 *
 * Tämä tiedosto on pelkkä käyttöliittymä. Kysymykset, hyväksytyt vastaukset
 * ja pisteytys ovat palvelimella (palvelin/harvinainen.js), jotta
 * vastauksia ja tulevia kysymyksiä ei näe selaimesta etukäteen:
 *   GET  /harvinainen/paiva?p=   päivän kysymysten tekstit
 *   POST /harvinainen/vastaa     { p, k, t } -> ok / eisovi / tuntematon,
 *                                tai { p, k, ohi: true } kun aika loppui
 * Yleisimmät vastaukset tulevat vasta kun kysymykseen on vastattu.
 *
 * Pisteet lukittuvat vastaushetkellä ja tallentuvat selaimeen, joten sivun
 * voi sulkea kesken ja jatkaa samana päivänä.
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
    { min: 95, nimi: "Keräilykappale", kuvaus: "Tätä ei keksi juuri kukaan.", t: 5, merkki: "💎" },
    { min: 75, nimi: "Levyhyllyn pohjalta", kuvaus: "Harvinainen löytö.", t: 4, merkki: "🟥" },
    { min: 50, nimi: "B-puoli", kuvaus: "Harvempi muistaa tämän.", t: 3, merkki: "🟧" },
    { min: 25, nimi: "Soittolistalla", kuvaus: "Tuttu monelle, mutta ei kaikille.", t: 2, merkki: "🟨" },
    { min: 10, nimi: "Radiohitti", kuvaus: "Tämän keksivät kaikki.", t: 1, merkki: "🟩" },
  ];
  const taso = (pisteet) => TASOT.find((x) => pisteet >= x.min) || null;

  const $ = (id) => document.getElementById(id);
  const TUOTANTO = /(^|\.)hittispotti\.fi$/.test(location.hostname);
  const PAIKALLINEN = /^(localhost|127\.0\.0\.1|\[::1\])$/.test(location.hostname) || location.protocol === "file:";
  const pad = (n) => String(n).padStart(2, "0");
  const paivaAvain = (d = new Date()) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  const store = {
    get(k, oletus) { try { const r = localStorage.getItem(STORE + k); return r ? JSON.parse(r) : oletus; } catch { return oletus; } },
    set(k, v) { try { localStorage.setItem(STORE + k, JSON.stringify(v)); } catch { /* yksityinen tila */ } },
  };
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const pros = (o) => (o < 0.01 ? "alle 1 %" : `${Math.round(o * 100)} %`);

  const tila = { pvm: paivaAvain(), kysymykset: [], peli: null, nyt: 0, ajastin: 0, alkaa: 0, loppuu: 0, odottaa: false };
  const tallenna = () => store.set(tila.pvm, tila.peli);
  const yhteensa = () => tila.peli.vastaukset.reduce((a, v) => a + ((v && v.pisteet) || 0), 0);

  async function palvelin(polku, runko) {
    const r = await fetch(PALVELIN + polku, runko
      ? { method: "POST", body: JSON.stringify(runko), headers: { "content-type": "text/plain" } } : undefined);
    if (!r.ok) throw new Error(`${polku} ${r.status}`);
    return r.json();
  }

  function nayta(nakyma) {
    for (const n of ["alku", "kysymys", "tulos"]) $(`h-${n}`).hidden = n !== nakyma;
    window.scrollTo(0, 0);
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
    $("h-numero").textContent = `Kysymys ${tila.nyt + 1}/${tila.kysymykset.length}`;
    $("h-iso").textContent = k.k;
    $("h-kentta").value = "";
    $("h-viesti").textContent = "";
    $("h-lomake").hidden = false;
    $("h-paljastus").hidden = true;
    $("h-kysymys").classList.remove("h-vastattu");
    $("h-kysymys").classList.add("h-lukee");
    nayta("kysymys");
    $("h-kentta").focus();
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
    }
    const jaljella = Math.max(0, tila.loppuu - nyt);
    $("h-kaari").style.strokeDashoffset = String(119.4 * (1 - jaljella / (AIKA * 1000)));
    $("h-aika-teksti").textContent = String(Math.ceil(jaljella / 1000));
    $("h-kysymys").classList.toggle("h-kiire", jaljella < 8000);
    if (!jaljella && !tila.odottaa) ohita();
  }

  async function yrita() {
    const teksti = $("h-kentta").value.trim();
    if (!teksti || tila.odottaa || $("h-lomake").hidden || Date.now() < tila.alkaa) return;
    const k = tila.kysymykset[tila.nyt];
    tila.odottaa = true;
    $("h-lomake").classList.add("h-odottaa");
    let v;
    try {
      v = await palvelin("/harvinainen/vastaa", { p: tila.pvm, k: k.id, t: teksti });
    } catch {
      $("h-viesti").textContent = "Yhteys palvelimeen katkesi. Yritä uudestaan.";
      return;
    } finally {
      tila.odottaa = false;
      $("h-lomake").classList.remove("h-odottaa");
    }
    if (v.tila === "ok") { lukitse({ nimi: v.nimi, osuus: v.osuus, pisteet: v.pisteet, yleisimmat: v.yleisimmat }); return; }
    $("h-viesti").textContent = v.tila === "eisovi"
      ? `${v.nimi} ${v.syy}. Keksi toinen.`
      : `Ei löydy hyllystä: "${teksti}". Kokeile toista.`;
    $("h-lomake").classList.remove("h-ravistus");
    void $("h-lomake").offsetWidth;
    $("h-lomake").classList.add("h-ravistus");
    $("h-kentta").select();
    // Aika voi loppua odotuksen aikana.
    if (Date.now() >= tila.loppuu) ohita();
  }

  async function ohita() {
    if ($("h-lomake").hidden || tila.odottaa) return;
    clearInterval(tila.ajastin);
    $("h-lomake").hidden = true;
    const k = tila.kysymykset[tila.nyt];
    let yleisimmat = [];
    try { yleisimmat = (await palvelin("/harvinainen/vastaa", { p: tila.pvm, k: k.id, ohi: true })).yleisimmat; } catch { /* ei verkkoa */ }
    lukitse({ ohi: true, pisteet: 0, yleisimmat });
  }

  function lukitse(tulos) {
    clearInterval(tila.ajastin);
    tila.peli.vastaukset[tila.nyt] = tulos;
    tallenna();
    $("h-lomake").hidden = true;
    paljasta(tulos);
  }

  /* Paljastus: vastaus putoaa levyhyllyyn sitä syvemmälle, mitä
   * harvinaisempi se on. Sen alla taso, pisteet ja yleisimmät vastaukset. */
  function paljasta(tulos) {
    const t = tulos.ohi ? null : taso(tulos.pisteet);
    piirraTila();
    $("h-paljastus").hidden = false;
    $("h-kysymys").classList.add("h-vastattu");
    $("h-kysymys").classList.remove("h-kiire");
    $("h-paljastus").dataset.t = t ? t.t : "";
    $("h-taso").textContent = t ? t.nimi : "Hiljaisuus";
    $("h-p-pisteet").textContent = "0";
    $("h-p-vastaus").textContent = tulos.ohi ? "Ei vastausta" : `"${tulos.nimi}"`;
    $("h-p-osuus").textContent = tulos.ohi ? "Aika loppui."
      : `${t.kuvaus} ${tulos.osuus < 0.01 ? "Alle 1 %" : `Noin ${pros(tulos.osuus)}`} vastaa samoin.`;
    $("h-hylly").innerHTML = TASOT.slice().reverse().map((x) => `<div class="h-hyllytaso h-t${x.t}"><span>${x.nimi}</span></div>`).join("")
      + (tulos.ohi ? "" : `<b class="h-levy h-t${t.t}"></b>`);
    if (!tulos.ohi) {
      const levy = $("h-hylly").querySelector(".h-levy");
      const syvyys = Math.max(0, Math.min(1, (tulos.pisteet - 10) / 90));
      requestAnimationFrame(() => requestAnimationFrame(() => { levy.style.top = `calc(${(syvyys * 100).toFixed(1)}% - ${(syvyys * 28).toFixed(1)}px)`; }));
    }
    $("h-p-palkit").innerHTML = palkit(tulos);
    laskuri($("h-p-pisteet"), tulos.pisteet);
    const viimeinen = tila.nyt === tila.kysymykset.length - 1;
    $("h-seuraava").textContent = viimeinen ? "Katso tulos" : "Seuraava kysymys";
    $("h-seuraava").focus();
  }

  function palkit(tulos) {
    const rivit = (tulos.yleisimmat || []).map(([nimi, o]) => ({ nimi, o }));
    if (!rivit.length) return "";
    const oma = !tulos.ohi && (rivit.find((r) => r.nimi === tulos.nimi) || { nimi: tulos.nimi, o: tulos.osuus, lisatty: true });
    if (oma && oma.lisatty) rivit.push(oma);
    const max = Math.max(...rivit.map((r) => r.o));
    return `<p class="h-palkit-otsikko">Yleisimmät vastaukset</p>` + rivit.map((r) => `
      <div class="h-palkki${oma && r.nimi === oma.nimi ? " h-oma" : ""}">
        <span class="h-palkki-nimi">${esc(r.nimi)}</span>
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
    clearInterval(tila.ajastin);
    nayta("tulos");
    const yht = yhteensa();
    $("h-pisteet").textContent = `${yht}`;
    $("h-maksimi").textContent = `/ ${tila.kysymykset.length * 100} pistettä`;
    $("h-loki").innerHTML = tila.kysymykset.map((k, i) => {
      const v = tila.peli.vastaukset[i] || { ohi: true, pisteet: 0 };
      const t = v.ohi ? null : taso(v.pisteet);
      return `<div class="h-loki-sarake" title="${esc(k.k)}"><i class="${t ? `h-t${t.t}` : "h-tyhja"}" style="height:${Math.max(4, v.pisteet)}%"></i><span>${i + 1}</span></div>`;
    }).join("");
    $("h-rivit").innerHTML = tila.kysymykset.map((k, i) => {
      const v = tila.peli.vastaukset[i] || { ohi: true, pisteet: 0 };
      const t = v.ohi ? null : taso(v.pisteet);
      const yleisimmat = (v.yleisimmat || []).slice(0, 3).map(([nimi, o]) => `${esc(nimi)} ${pros(o)}`).join(", ");
      return `<li class="${t ? `h-t${t.t}` : ""}">
        <p class="h-r-kysymys">${esc(k.k)}</p>
        <p class="h-r-vastaus"><span>${v.ohi ? "Ei vastausta" : esc(v.nimi)}</span><b>${v.pisteet} p</b></p>
        <p class="h-r-muut">${t ? `${t.nimi}. ` : ""}${yleisimmat ? `Yleisimmät: ${yleisimmat}.` : ""}</p>
      </li>`;
    }).join("");
    $("h-tasot").innerHTML = TASOT.map((x, i) => `<li class="h-t${x.t}"><b>${x.nimi}</b> <span>${x.min}${i ? `–${TASOT[i - 1].min - 1}` : "–100"} p.</span> ${x.kuvaus}</li>`).join("");
    $("h-vertailu").textContent = "";
    $("h-kayra").innerHTML = "";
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
    if (n < 5) { $("h-vertailu").textContent = "Olet päivän ensimmäisten diggaajien joukossa."; return; }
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

  async function jaa() {
    const [, kk, pp] = tila.pvm.split("-").map(Number);
    const rivit = tila.peli.vastaukset.map((v) => (!v || v.ohi ? "⬛" : taso(v.pisteet).merkki));
    const teksti = [`Harvinaisin ${pp}.${kk}.`, rivit.join(""), `${yhteensa()} / ${tila.kysymykset.length * 100} p`,
      "https://hittispotti.fi/harvinainen"].join("\n");
    if (navigator.share) { try { await navigator.share({ text: teksti }); return; } catch (e) { if (e && e.name === "AbortError") return; } }
    try { await navigator.clipboard.writeText(teksti); $("h-jaa").textContent = "Kopioitu"; } catch { /* ei leikepöytää */ }
  }

  async function kaynnista() {
    if (TUOTANTO) { $("h-tulossa").hidden = false; $("h-lataus").hidden = true; return; }
    // Paikallisesti peli tarvitsee palvelimen; ?kokeile on testejä varten,
    // jotka ohjaavat palvelinkutsut paikalliseen kopioon.
    if (PAIKALLINEN && !new URLSearchParams(location.search).has("kokeile")) {
      $("h-lataus").textContent = "Peli tarvitsee palvelimen: kokeile testisivulla.";
      return;
    }
    tila.kysymykset = (await palvelin(`/harvinainen/paiva?p=${tila.pvm}`)).kysymykset;
    const idt = tila.kysymykset.map((k) => k.id).join();
    const tallennettu = store.get(tila.pvm, null);
    tila.peli = tallennettu && tallennettu.idt === idt ? tallennettu : { idt, vastaukset: [] };
    $("h-lataus").hidden = true;
    if (tila.peli.vastaukset.length >= tila.kysymykset.length) { naytaTulos(); return; }
    nayta("alku");
  }

  document.addEventListener("DOMContentLoaded", () => {
    $("h-aloita").addEventListener("click", () => { tila.nyt = tila.peli.vastaukset.length; aloitaKysymys(); });
    $("h-lomake").addEventListener("submit", (e) => { e.preventDefault(); yrita(); });
    $("h-ohita").addEventListener("click", ohita);
    $("h-seuraava").addEventListener("click", seuraava);
    $("h-jaa").addEventListener("click", jaa);
    kaynnista().catch((e) => { console.error(e); $("h-lataus").textContent = "Lataus ei onnistunut. Päivitä sivu."; });
  });
})();
