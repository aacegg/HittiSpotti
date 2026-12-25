/* Levyjahti-videoiden apuri (video/levyjahti.py). Käyttää pelin omia
 * funktioita (palvelin/harvinainen.js), jotta päivän kysymykset ja
 * hyllytasot ovat videolla samat kuin pelissä.
 *
 *   node video/levyjahti.mjs paivat <alku> <loppu>
 *       { "VVVV-KK-PP": [7 kysymystunnistetta] } kiinnitetyistä päivistä
 *       (palvelin/harvinainen/paivat.json) tai pankin järjestyksestä
 *   node video/levyjahti.mjs arvioi < { kysymys, rivit: [{ vastaus, nimi, e, n }] }
 *       kysymyksen teksti ja jokaisen annetun vastauksen pisteet ja taso
 *       kaikkien vastausten perusteella, kuten peli ne nyt laskisi
 *   node video/levyjahti.mjs ennuste <kysymys>
 *       ilman pelaajien vastauksia: tunnetuin sopiva vastaus ja
 *       Keräilykappaleeksi ennustetut tunnetuimmasta alkaen (esimerkit
 *       ennen julkaisua, kun oikeita vastauksia ei vielä ole)
 *
 * Tulostaa JSONin vain stdoutiin (python lukee sen); vastauksia ei kirjoiteta lokiin. */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import * as H from "../palvelin/harvinainen.js";

const PELI = path.join(path.dirname(fileURLToPath(import.meta.url)), "../palvelin/harvinainen");
const { kysymykset, jaetut = {} } = JSON.parse(fs.readFileSync(path.join(PELI, "kysymykset.json"), "utf8"));
const kiinni = fs.existsSync(path.join(PELI, "paivat.json")) ? JSON.parse(fs.readFileSync(path.join(PELI, "paivat.json"), "utf8")) : null;
const kysymys = (id) => kysymykset.find((k) => k.id === id) || (() => { throw new Error("tuntematon kysymys"); })();

// Hyllytasot pisteiden mukaan, samat kuin harvinainen.js:n TASOT (t 1 = Radiohitti ... 5 = Keräilykappale).
const taso = (p) => (p >= 95 ? 5 : p >= 75 ? 4 : p >= 50 ? 3 : p >= 25 ? 2 : 1);

/* Listan kaikki rivit tunnisteittain: { id: { nimi, pop, tagit } }. */
function lista(nimi) {
  const n = jaetut[nimi];
  const tiedostot = n ? [...Array(n).keys()].map((i) => `${nimi}/${i}.json`) : [`${nimi}.json`];
  const out = new Map();
  for (const t of tiedostot) {
    for (const r of JSON.parse(fs.readFileSync(path.join(PELI, t), "utf8"))) {
      if (!out.has(r[1])) out.set(r[1], { id: r[1], nimi: r[2], pop: r[3], tagit: r[4] });
    }
  }
  return out;
}

const lisaa = (p, d) => new Date(Date.parse(p + "T00:00:00Z") + d * 86400000).toISOString().slice(0, 10);
const lue = () => JSON.parse(fs.readFileSync(0, "utf8"));
const [komento, a, b] = process.argv.slice(2);

if (komento === "paivat") {
  const out = {};
  for (let p = a; p <= b; p = lisaa(p, 1)) out[p] = H.paivanKysymykset(kysymykset, p, kiinni).map((k) => k.id);
  console.log(JSON.stringify(out));
} else if (komento === "arvioi") {
  const { kysymys: id, rivit } = lue();
  const k = kysymys(id), l = lista(k.l);
  const out = rivit.map((x) => {
    const r = l.get(x.vastaus);
    if (!r) return { ...x, pisteet: null, taso: null };
    const p = H.pisteet(H.harvinaisuus(k, r.pop, x.vastaus, rivit));
    return { vastaus: x.vastaus, nimi: r.nimi, n: x.n, pop: r.pop, pisteet: p, taso: taso(p) };
  });
  console.log(JSON.stringify({ kysymys: k.k, n: k.n, vastaukset: out }));
} else if (komento === "ennuste") {
  const k = kysymys(a);
  const sopivat = [...lista(k.l).values()].filter((r) => H.taytyy(r, k.e)).sort((x, y) => y.pop - x.pop);
  const arvio = (r) => { const p = H.pisteet(H.harvinaisuus(k, r.pop, r.id, [])); return { id: r.id, nimi: r.nimi, pop: r.pop, pisteet: p, taso: taso(p) }; };
  const keraily = [];
  for (const r of sopivat) {
    const x = arvio(r);
    if (x.taso === 5) keraily.push(x);
    if (keraily.length >= 40) break;
  }
  console.log(JSON.stringify({ kysymys: k.k, n: k.n, yleisin: arvio(sopivat[0]), keraily }));
} else {
  console.error("käyttö: paivat <alku> <loppu> | arvioi | ennuste <kysymys>");
  process.exit(2);
}
