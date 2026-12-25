/* Levyjahti-videon tekstikerros oikean pelikuvan päällä (video/levyjahti-peli.mjs).
 * Ladataan pelisivulle ennen sen omia skriptejä. Kaikki mitat CSS-pikseleinä
 * (360 px leveä näkymä, kuva 3x = 1080 px). Pelin omiin elementteihin ei kosketa.
 *
 * window.VP:
 *   ylarivi:  { vasen, oikea, alku, loppu }             ylätunniste pelin kysymyksen alla
 *   repliikit: [{ a, b, teksti, y }]                    kertojan tekstitys
 *   tekstit:  [{ alku, loppu, y, rivit: [{ teksti, koko, vari, paino }], tausta }]
 *   himmennys: [{ alku, loppu, maara }]                 pelikuvan tummennus tekstin alla
 *   peita (repliikissä ja lopetuksessa): pelin elementit (CSS-valitsimet), joiden päälle teksti
 *     tulee. Ne peitetään omalla taustavärillään, jottei pelin teksti näy laatikon reunojen ohi,
 *     ja laatikko keskitetään niiden kohdalle.
 *   lopetus:  { alku, otsikko, ala, osoite, y | pohja }  loppukehote
 * TikTokin turva-alue (video/TYYLI.md) CSS-pikseleinä: y 93-533, x >= 33, ja
 * x <= 293, kun teksti ulottuu alemmas kuin y = 300. Laatikot ovat keskellä
 * (x = 180, kuvassa 540) pelinäkymän kanssa: 292 px leveitä, jos ne jäävät
 * kokonaan y = 300 yläpuolelle, muuten 226 px (oikea reuna 293). */
(() => {
  const S = 3;
  const VARIT = ["#f2ebdf", "#5ecf9a", "#bcd14a", "#f5b32e", "#ff8a4c", "#ff5f6d"];
  const pehmea = (x) => x * x * (3 - 2 * x);
  const nakyvyys = (t, alku, loppu, sisaan = 0.3, ulos = 0.3) => {
    if (t < alku || (loppu !== undefined && loppu !== null && t > loppu)) return 0;
    let o = Math.min(1, (t - alku) / sisaan);
    if (loppu !== undefined && loppu !== null) o = Math.min(o, (loppu - t) / ulos);
    return pehmea(Math.max(0, Math.min(1, o)));
  };
  let juuri = null;
  const el = (tag, luokka, isa) => { const e = document.createElement(tag); if (luokka) e.className = luokka; (isa || juuri).appendChild(e); return e; };

  function rakenna() {
    const V = window.VP || {};
    const tyyli = document.createElement("style");
    tyyli.textContent = `
      #vp-peitto { position: fixed; inset: 0; z-index: 2147483000; pointer-events: none;
        font-family: "Bricolage Grotesque", sans-serif; color: #f2ebdf; -webkit-font-smoothing: antialiased; }
      #vp-peitto * { box-sizing: border-box; }
      #vp-peitto .vp-himmennys { position: absolute; inset: 0; background: #0a0908; opacity: 0; }
      #vp-peitto .vp-peite { position: absolute; opacity: 0; }
      #vp-peitto .vp-ylarivi { position: absolute; left: 34px; right: 34px; display: flex; justify-content: space-between;
        font-weight: 700; font-size: 15px; opacity: 0; text-shadow: 0 1px 3px #0a0908, 0 0 8px #0a0908; }
      #vp-peitto .vp-ylarivi span:last-child { color: #a99f91; }
      #vp-peitto .vp-laatikko, #vp-peitto .vp-tekstitys, #vp-peitto .vp-lopetus { left: 34px; width: 292px; }
      #vp-peitto .vp-kapea { left: 67px !important; width: 226px !important; }
      #vp-peitto .vp-laatikko { position: absolute; padding: 10px 14px 12px;
        background: #14120f; border-radius: 12px; text-align: center; opacity: 0; }
      #vp-peitto .vp-laatikko.vp-avoin { background: none; padding: 0;
        text-shadow: 0 2px 4px #0a0908, 0 0 14px #0a0908, 0 0 24px #0a0908; }
      #vp-peitto .vp-laatikko p { margin: 0; line-height: 1.12; text-wrap: balance; }
      #vp-peitto .vp-tekstitys { position: absolute; text-align: center; font-weight: 700;
        font-size: 19px; line-height: 1.2; text-wrap: balance; opacity: 0; padding: 9px 12px 10px;
        background: #14120f; border-radius: 12px; }
      #vp-peitto .vp-lopetus { position: absolute; text-align: center; opacity: 0;
        padding: 16px 14px 18px; background: #14120f; border-radius: 14px; }
      #vp-peitto .vp-lopetus .vp-ots { font-weight: 800; font-size: 27px; line-height: 1.1; text-wrap: balance; margin: 0; }
      #vp-peitto .vp-lopetus .vp-ala { font-weight: 600; font-size: 16px; color: #a99f91; margin: 8px 0 0; }
      #vp-peitto .vp-lopetus .vp-osoite { display: inline-block; margin-top: 16px; padding: 8px 16px 9px; border-radius: 10px;
        background: #5ecf9a; color: #0a0908; font-weight: 800; font-size: 19px; }`;
    document.head.appendChild(tyyli);
    juuri = document.createElement("div");
    juuri.id = "vp-peitto";
    document.body.appendChild(juuri);
    V._him = el("div", "vp-himmennys");
    if (V.ylarivi) {
      const y = el("div", "vp-ylarivi");
      el("span", "", y).textContent = V.ylarivi.vasen || "";
      el("span", "", y).textContent = V.ylarivi.oikea || "";
      V.ylarivi._el = y;
    }
    for (const x of V.tekstit || []) {
      const l = el("div", "vp-laatikko" + (x.tausta === false ? " vp-avoin" : ""));
      l.style.top = `${x.y}px`;
      for (const r of x.rivit) {
        const p = el("p", "", l);
        p.textContent = r.teksti;
        p.style.fontSize = `${r.koko || 18}px`;
        p.style.fontWeight = String(r.paino || 700);
        p.style.color = typeof r.vari === "number" ? VARIT[r.vari] : r.vari || "#f2ebdf";
        if (r.vali) p.style.marginTop = `${r.vali}px`;
      }
      x._el = l;
    }
    V._peite = el("div", "vp-peite");
    V._teks = el("div", "vp-tekstitys");
    if (V.lopetus) {
      const l = el("div", "vp-lopetus");
      l.style.top = `${V.lopetus.y || 200}px`;
      el("p", "vp-ots", l).textContent = V.lopetus.otsikko;
      if (V.lopetus.ala) el("p", "vp-ala", l).textContent = V.lopetus.ala;
      if (V.lopetus.osoite) el("span", "vp-osoite", l).textContent = V.lopetus.osoite;
      V.lopetus._el = l;
    }
  }
  document.addEventListener("DOMContentLoaded", rakenna);

  /* Pelin elementtien yhteinen alue ja niiden alla oleva taustaväri (ensimmäinen ei-läpinäkyvä). */
  function alue(valitsimet) {
    const ee = [...document.querySelectorAll(valitsimet)].filter((e) => e.offsetParent);
    if (!ee.length) return null;
    const rr = ee.map((e) => e.getBoundingClientRect());
    const x0 = Math.min(...rr.map((r) => r.left)) - 4, x1 = Math.max(...rr.map((r) => r.right)) + 4;
    const y0 = Math.min(...rr.map((r) => r.top)) - 4, y1 = Math.max(...rr.map((r) => r.bottom)) + 4;
    let tausta = "#0a0908";
    for (let e = ee[0].parentElement; e; e = e.parentElement) {
      const b = getComputedStyle(e).backgroundColor;
      if (b && b !== "transparent" && !/rgba\(.*, 0\)$/.test(b)) { tausta = b; break; }
    }
    return { x: Math.max(0, x0), y: y0, w: Math.min(360, x1) - Math.max(0, x0), h: y1 - y0, tausta };
  }

  /* Leveä, jos mahtuu kokonaan TikTokin oikean reunan painikkeiden yläpuolelle, muuten kapea. */
  const sovita = (e) => {
    e.classList.remove("vp-kapea");
    if (e.offsetTop + e.offsetHeight > 298) e.classList.add("vp-kapea");
  };
  window.vpPiirra = (t) => {
    const V = window.VP || {};
    if (!juuri) return;
    // Loppukehote voidaan ankkuroida alareunastaan (pohja), jotta se mahtuu leveänä
    // oikean reunan painikkeiden yläpuolelle ja tulosnäkymän hylly jää näkyviin.
    if (V.lopetus && V.lopetus.pohja) V.lopetus._el.style.top = `${V.lopetus.pohja - V.lopetus._el.offsetHeight}px`;
    let peite = null;
    for (const e of juuri.querySelectorAll(".vp-laatikko, .vp-tekstitys, .vp-lopetus")) sovita(e);
    let him = 0;
    for (const h of V.himmennys || []) him = Math.max(him, (h.maara || 0.75) * nakyvyys(t, h.alku, h.loppu, 0.35, 0.35));
    V._him.style.opacity = String(him);
    if (V.ylarivi) {
      // Kysymyksen ja kaupan väliin: kysymys voi olla yhdellä tai kolmella rivillä.
      const iso = document.getElementById("h-iso");
      const ala = iso && iso.offsetParent ? iso.getBoundingClientRect().bottom : 0;
      V.ylarivi._el.style.top = `${Math.max(96, Math.round(ala + 12))}px`;
      V.ylarivi._el.style.opacity = String(nakyvyys(t, V.ylarivi.alku || 0, V.ylarivi.loppu, 0.01, 0.3));
    }
    for (const x of V.tekstit || []) {
      const o = nakyvyys(t, x.alku, x.loppu, 0.25, 0.25);
      x._el.style.opacity = String(o);
      x._el.style.transform = `translateY(${(1 - o) * 10}px)`;
    }
    const r = (V.repliikit || []).find((x) => t >= x.a - 0.05 && t <= x.b + 0.25);
    if (r && V._teks.textContent !== r.teksti) { V._teks.textContent = r.teksti; V._teks.style.top = `${r.y || 262}px`; }
    const ro = r ? nakyvyys(t, r.a - 0.05, r.b + 0.25, 0.12, 0.15) : 0;
    V._teks.style.opacity = String(ro);
    if (r && r.peita && ro > 0) {
      peite = { alue: alue(r.peita), o: ro };
      if (peite.alue) V._teks.style.top = `${Math.round(peite.alue.y + peite.alue.h / 2 - V._teks.offsetHeight / 2)}px`;
    }
    if (V.lopetus) {
      const o = nakyvyys(t, V.lopetus.alku, null, 0.35);
      if (V.lopetus.peita && o > 0) peite = { alue: alue(V.lopetus.peita), o };
      V.lopetus._el.style.opacity = String(o);
      V.lopetus._el.style.transform = `translateY(${(1 - o) * 14}px)`;
    }
    if (peite && peite.alue) {
      const a = peite.alue;
      Object.assign(V._peite.style, { left: `${a.x}px`, top: `${a.y}px`, width: `${a.w}px`, height: `${a.h}px`,
        background: a.tausta, opacity: String(peite.o) });
    } else V._peite.style.opacity = "0";
  };

  /* Pelin CSS-animaatiot ja -siirtymät virtuaalikelloon: jokainen animaatio
   * pysäytetään ja sen kohta asetetaan sen mukaan, kauanko virtuaaliaikaa on
   * kulunut sen alusta. JavaScript-animaatiot kulkevat jo Playwrightin kellolla. */
  const alut = new WeakMap();
  let edellinen = performance.now();
  window.vpSynkronoi = () => {
    const nyt = performance.now();
    for (const a of document.getAnimations()) {
      if (!alut.has(a)) alut.set(a, edellinen);
      a.pause();
      a.currentTime = Math.max(0, nyt - alut.get(a));
    }
    edellinen = nyt;
  };

  /* Videon oman tekstikerroksen tarkistus (video/TYYLI.md), kuvapikseleinä. */
  window.vpTarkista = () => {
    const rikkeet = [];
    if (!juuri) return rikkeet;
    for (const e of juuri.querySelectorAll("*")) {
      if (![...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) continue;
      if (!e.checkVisibility({ opacityProperty: true })) continue;
      let o = 1;
      for (let x = e; x && x !== document.body; x = x.parentElement) o *= Number(getComputedStyle(x).opacity);
      if (o < 0.05) continue;
      const r = e.getBoundingClientRect();
      const laatikko = e.closest(".vp-laatikko, .vp-tekstitys, .vp-lopetus");
      if (laatikko) {
        const b = laatikko.getBoundingClientRect(), k = ((b.left + b.right) / 2) * S;
        if (Math.abs(k - 540) > 5) rikkeet.push({ laji: "KESKITYS", avain: "k" + teksti, kuvaus: `laatikon keskikohta x = ${Math.round(k)}` });
      }
      const x0 = r.left * S, x1 = r.right * S, y0 = r.top * S, y1 = r.bottom * S;
      const teksti = e.textContent.trim().slice(0, 30);
      const koko = parseFloat(getComputedStyle(e).fontSize) * S;
      if (koko < 39.5) rikkeet.push({ laji: "PIENI TEKSTI", avain: "p" + teksti, kuvaus: `${Math.round(koko)} px` });
      if (y0 < 280 || y1 > 1600) rikkeet.push({ laji: "TURVA-ALUE", avain: "y" + teksti, kuvaus: `y ${Math.round(y0)}-${Math.round(y1)}` });
      if (x0 < 99) rikkeet.push({ laji: "TURVA-ALUE", avain: "x" + teksti, kuvaus: `vasen reuna ${Math.round(x0)} px` });
      if (x1 > 880 && y1 > 900 && y0 < 1680) rikkeet.push({ laji: "TURVA-ALUE", avain: "o" + teksti, kuvaus: `oikea reuna ${Math.round(x1)} px, y ${Math.round(y0)}-${Math.round(y1)}` });
    }
    return rikkeet;
  };
})();
