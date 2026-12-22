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
  const STORE = "hittispotti:harv4:";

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

  const tila = { pvm: paivaAvain(), kysymykset: [], peli: null, nyt: 0, ajastin: 0, loppuu: 0, odottaa: false };
  const tallenna = () => store.set(tila.pvm, tila.peli);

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
  function aloitaKysymys() {
    const k = tila.kysymykset[tila.nyt];
    $("h-edistys").textContent = `${tila.nyt + 1}/${tila.kysymykset.length}`;
    $("h-iso").textContent = k.k;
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
    if (!jaljella && !tila.odottaa) ohita();
  }

  async function yrita() {
    const teksti = $("h-kentta").value.trim();
    if (!teksti || tila.odottaa || $("h-lomake").hidden) return;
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
      : `Emme tunnista vastausta "${teksti}". Tarkista kirjoitusasu tai keksi toinen.`;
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

  /* Paljastus: pisteet, oma osuus ja yleisimmät vastaukset palkkeina. */
  function paljasta(tulos) {
    $("h-paljastus").hidden = false;
    $("h-kysymys").classList.add("h-vastattu");
    $("h-p-pisteet").textContent = "0";
    $("h-p-vastaus").textContent = tulos.ohi ? "Ei vastausta" : tulos.nimi;
    $("h-p-osuus").textContent = tulos.ohi ? "Aika loppui."
      : tulos.osuus >= 0.2 ? `Yleinen vastaus: noin ${pros(tulos.osuus)} vastaa samoin.`
        : tulos.osuus >= 0.05 ? `Noin ${pros(tulos.osuus)} vastaa samoin.`
          : `Harvinainen! ${tulos.osuus < 0.01 ? "Alle 1 %" : `Vain ${pros(tulos.osuus)}`} vastaa samoin.`;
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
  const yhteensa = () => tila.peli.vastaukset.reduce((a, v) => a + ((v && v.pisteet) || 0), 0);

  function naytaTulos() {
    nayta("tulos");
    $("h-pisteet").textContent = `${yhteensa()}`;
    $("h-maksimi").textContent = `/ ${tila.kysymykset.length * 100} pistettä`;
    $("h-rivit").innerHTML = tila.kysymykset.map((k, i) => {
      const v = tila.peli.vastaukset[i] || { ohi: true, pisteet: 0 };
      const yleisimmat = (v.yleisimmat || []).slice(0, 3).map(([nimi, o]) => `${esc(nimi)} ${pros(o)}`).join(", ");
      return `<li>
        <p class="h-r-kysymys">${esc(k.k)}</p>
        <p class="h-r-vastaus"><span>${v.ohi ? "Ei vastausta" : esc(v.nimi)}</span><b>${v.pisteet} p</b></p>
        ${yleisimmat ? `<p class="h-r-muut">Yleisimmät: ${yleisimmat}.</p>` : ""}
      </li>`;
    }).join("");
  }

  async function jaa() {
    const [, kk, pp] = tila.pvm.split("-").map(Number);
    const rivit = tila.peli.vastaukset.map((v) => (!v || v.ohi ? "▫️" : v.pisteet >= 60 ? "💎" : v.pisteet >= 25 ? "🔹" : "▪️"));
    const teksti = [`Harvinaisin ${pp}.${kk}.`, rivit.join(""), `${yhteensa()} / ${tila.kysymykset.length * 100}`,
      "https://hittispotti.fi/harvinainen"].join("\n");
    if (navigator.share) { try { await navigator.share({ text: teksti }); return; } catch (e) { if (e && e.name === "AbortError") return; } }
    try { await navigator.clipboard.writeText(teksti); $("h-jaa").textContent = "Kopioitu"; } catch { /* ei leikepöytää */ }
  }

  async function kaynnista() {
    if (TUOTANTO) { $("h-tulossa").hidden = false; $("h-lataus").hidden = true; return; }
    if (PAIKALLINEN) { $("h-lataus").textContent = "Peli tarvitsee palvelimen: kokeile testisivulla."; return; }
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
