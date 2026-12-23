/* Harvinaisin: Krillionin tapainen musiikkipeli. Seitsemän kysymystä
 * päivässä, 25 sekuntia kysymystä kohti. Pelaaja kirjoittaa vastauksen
 * itse, ja pisteet tulevat siitä, kuinka harva muu keksii saman: yleisin
 * oikea vastaus 10 p, harvinaisin 100 p.
 *
 * Tämä tiedosto on pelkkä käyttöliittymä. Kysymykset, hyväksytyt vastaukset
 * ja pisteytys ovat palvelimella (palvelin/harvinainen.js), jotta
 * vastauksia ja tulevia kysymyksiä ei näe selaimesta etukäteen:
 *   GET  /harvinainen/paiva?p=   päivän kysymysten tekstit
 *   POST /harvinainen/vastaa     { p, k, t } -> ok / eisovi / tuntematon
 * Muiden vastauksia ei näytetä koskaan, vain oma vastaus, sen taso ja pisteet.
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
  const TESTISIVU = location.hostname.startsWith("hittispotti-testi.");
  const PAIKALLINEN = /^(localhost|127\.0\.0\.1|\[::1\])$/.test(location.hostname) || location.protocol === "file:";
  const pad = (n) => String(n).padStart(2, "0");
  const paivaAvain = (d = new Date()) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  const store = {
    get(k, oletus) { try { const r = localStorage.getItem(STORE + k); return r ? JSON.parse(r) : oletus; } catch { return oletus; } },
    set(k, v) { try { localStorage.setItem(STORE + k, JSON.stringify(v)); } catch { /* yksityinen tila */ } },
  };
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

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
    document.body.classList.toggle("h-pelissa", nakyma === "kysymys");
    window.scrollTo(0, 0);
  }

  /* Tausta tummuu kohti kellaria, kun kysymyksiä on vastattu. */
  function syvenna() {
    const vastattu = tila.peli ? tila.peli.vastaukset.length : 0;
    document.body.style.setProperty("--syvyys", String(Math.min(1, vastattu / Math.max(1, tila.kysymykset.length))));
  }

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
        <i class="h-vinyyli"></i><div class="h-kansipaperi">${l.yla ? `<span>${esc(l.yla)}</span>` : ""}<b>${esc(l.nimi)}</b></div>${l.pieni ? "" : `<span class="h-tarra">+0</span>`}</div>`).join("");
  }

  /* Pudottaa kannet tasoilleen: alku hyllyn yläpuolelta, perillä heilahdus. */
  function pudota(sailio) {
    requestAnimationFrame(() => requestAnimationFrame(() => {
      for (const k of sailio.querySelectorAll(".h-kansi")) k.classList.add("h-perilla");
    }));
  }

  /* Paljastuksen levy esitellään ensin isona hyllyn edessä, sitten se
   * arkistoidaan omalle tasolleen. Laskeuduttua muut tasot himmenevät. */
  function arkistoi(sailio) {
    sailio.classList.remove("h-valmis");
    if (!sailio.querySelector(".h-kansi")) return;
    const odota = matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 1450;
    clearTimeout(tila.valmis);
    tila.valmis = setTimeout(() => sailio.classList.add("h-valmis"), odota);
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
    syvenna();
    $("h-numero").textContent = `Kysymys ${tila.nyt + 1}/${tila.kysymykset.length}`;
    $("h-iso").textContent = k.k;
    $("h-kentta").value = "";
    $("h-viesti").textContent = "";
    tila.ehdotus = null;
    $("h-lomake").hidden = false;
    $("h-lomake").classList.remove("h-pois");
    $("h-paljastus").hidden = true;
    $("h-kysymys").classList.remove("h-vastattu", "h-sukella");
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
    if (!jaljella && !tila.odottaa) aikaLoppui();
  }

  /* Aika loppui: kentässä oleva teksti lähetetään vastauksena (ehdotus
   * hyväksytään suoraan), tyhjä kenttä on ohitus. */
  function aikaLoppui() {
    if ($("h-kentta").value.trim()) yrita(true); else ohita();
  }

  async function yrita(pakota = false) {
    const teksti = $("h-kentta").value.trim();
    if (!teksti || tila.odottaa || $("h-lomake").hidden || $("h-lomake").classList.contains("h-pois") || Date.now() < tila.alkaa) return;
    if (Date.now() >= tila.loppuu) pakota = true;
    const k = tila.kysymykset[tila.nyt];
    tila.odottaa = true;
    $("h-lomake").classList.add("h-odottaa");
    let v;
    try {
      // Toinen Enter ehdotuksen päälle vahvistaa sen.
      const vahvista = pakota || (tila.ehdotus !== null && teksti === tila.ehdotus);
      v = await palvelin("/harvinainen/vastaa", { p: tila.pvm, k: k.id, t: teksti, ...(vahvista ? { v: 1 } : {}) });
    } catch {
      $("h-viesti").textContent = "Yhteys palvelimeen katkesi. Yritä uudestaan.";
      if (Date.now() >= tila.loppuu) setTimeout(ohita, 0);
      return;
    } finally {
      tila.odottaa = false;
      $("h-lomake").classList.remove("h-odottaa");
    }
    if (v.tila === "ok") { lukitse({ nimi: v.nimi, osuus: v.osuus, pisteet: v.pisteet }); return; }
    if (v.tila === "ehdotus") {
      tila.ehdotus = v.nimi;
      $("h-kentta").value = v.nimi;
      $("h-viesti").textContent = "Tarkoititko tätä? Vahvista painamalla Enter.";
      $("h-kentta").focus();
      if (Date.now() >= tila.loppuu) ohita();
      return;
    }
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
    // Kuva sukeltaa myymälän levyhyllyyn, ja sen jälkeen paljastus hyllyssä.
    $("h-kysymys").classList.add("h-sukella");
    const odota = matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 700;
    setTimeout(() => paljasta(tulos), odota);
  }

  /* Paljastus: vastaus putoaa levyhyllyyn sitä syvemmälle, mitä
   * harvinaisempi se on. Vieressä taso, pisteet ja oman vastauksen osuus. */
  function paljasta(tulos) {
    const t = tulos.ohi ? null : taso(tulos.pisteet);
    piirraTila();
    $("h-lomake").hidden = true;
    $("h-paljastus").hidden = false;
    $("h-kysymys").classList.add("h-vastattu");
    $("h-kysymys").classList.remove("h-kiire");
    $("h-paljastus").dataset.t = t ? t.t : "";
    $("h-taso").textContent = t ? t.nimi : "Hiljaisuus";
    $("h-p-vastaus").textContent = tulos.ohi ? "" : tulos.nimi;
    $("h-p-osuus").textContent = tulos.ohi ? "Aika loppui."
      : t.kuvaus;
    $("h-hylly").innerHTML = hylly(tulos.ohi ? [] : [{ t: t.t, nimi: tulos.nimi, yla: "", x: 0.5 }]);
    arkistoi($("h-hylly"));
    syvenna();
    const tarra = $("h-hylly").querySelector(".h-tarra");
    if (tarra) laskuri(tarra, tulos.pisteet, "+");
    const viimeinen = tila.nyt === tila.kysymykset.length - 1;
    $("h-seuraava").textContent = viimeinen ? "Katso tulos" : "Seuraava kysymys";
    $("h-seuraava").focus();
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
    const levyt = tila.kysymykset.map((k, i) => {
      const v = tila.peli.vastaukset[i];
      const t = v && !v.ohi ? taso(v.pisteet) : null;
      return t ? { t: t.t, nimi: v.nimi, yla: `${i + 1}.`, x: (i + 0.5) / tila.kysymykset.length, pieni: true } : null;
    }).filter(Boolean);
    $("h-loki").innerHTML = hylly(levyt);
    pudota($("h-loki"));
    $("h-rivit").innerHTML = tila.kysymykset.map((k, i) => {
      const v = tila.peli.vastaukset[i] || { ohi: true, pisteet: 0 };
      const t = v.ohi ? null : taso(v.pisteet);
      return `<li class="${t ? `h-t${t.t}` : ""}">
        <span class="h-r-nro">${i + 1}</span>
        <p class="h-r-kysymys">${esc(k.k)}</p>
        <p class="h-r-vastaus"><span>${v.ohi ? "Ei vastausta" : esc(v.nimi)}</span><b>${v.pisteet} p</b></p>
        <p class="h-r-muut">${t ? t.nimi : "Aika loppui."}</p>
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

  async function jaa() {
    const [, kk, pp] = tila.pvm.split("-").map(Number);
    const rivit = tila.peli.vastaukset.map((v) => (!v || v.ohi ? "⬛" : taso(v.pisteet).merkki));
    const teksti = [`Harvinaisin: levyjahti ${pp}.${kk}.`, rivit.join(""), `${yhteensa()} / ${tila.kysymykset.length * 100} p`,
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
    // Testisivulla ?p=VVVV-KK-PP pelaa minkä tahansa päivän (Uusi kierros -nappi).
    const testiPaiva = new URLSearchParams(location.search).get("p");
    if ((TESTISIVU || PAIKALLINEN) && /^20\d\d-\d\d-\d\d$/.test(testiPaiva || "")) tila.pvm = testiPaiva;
    tila.kysymykset = (await palvelin(`/harvinainen/paiva?p=${tila.pvm}`)).kysymykset;
    const idt = tila.kysymykset.map((k) => k.id).join();
    const tallennettu = store.get(tila.pvm, null);
    tila.peli = tallennettu && tallennettu.idt === idt ? tallennettu : { idt, vastaukset: [] };
    $("h-lataus").hidden = true;
    if (tila.peli.vastaukset.length >= tila.kysymykset.length) { naytaTulos(); return; }
    nayta("alku");
  }

  document.addEventListener("DOMContentLoaded", () => {
    // Alkuruudussa sama myymälä kuin kysymyksissä.
    $("h-alkukuva").append(document.querySelector(".h-talo").cloneNode(true));
    $("h-aloita").addEventListener("click", () => { tila.nyt = tila.peli.vastaukset.length; aloitaKysymys(); });
    $("h-lomake").addEventListener("submit", (e) => { e.preventDefault(); yrita(); });
    $("h-ohita").addEventListener("click", ohita);
    $("h-seuraava").addEventListener("click", seuraava);
    $("h-jaa").addEventListener("click", jaa);
    if (TESTISIVU || PAIKALLINEN) {
      $("h-uusi").hidden = false;
      $("h-uusi").addEventListener("click", () => {
        const d = new Date(Date.UTC(2027, 0, 1) + Math.floor(Math.random() * 3650) * 86400000);
        const q = new URLSearchParams(location.search);
        q.set("p", d.toISOString().slice(0, 10));
        location.search = q.toString();
      });
    }
    kaynnista().catch((e) => { console.error(e); $("h-lataus").textContent = "Lataus ei onnistunut. Päivitä sivu."; });
  });
})();
