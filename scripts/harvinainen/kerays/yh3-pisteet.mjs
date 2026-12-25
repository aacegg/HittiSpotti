// Pisteiden reiluus: tutut vastaukset (yh3-pisteet-tutut.txt) kaikkiin kysymyksiin, joihin ne kelpaavat.
//   node kerays/yh3-pisteet.mjs [tarkista|simuloi]   -> valimuisti/yh3/tila-<ennen|jalkeen>.json ja yhteenveto
// simuloi: jakaa kysymyksen suosioluvut uudelleen kuten t4-artistit.py (yh3-pisteet-jarjestys.txt), rivit peräkkäin.
import fs from "node:fs";
import * as H from "../../../palvelin/harvinainen.js";
const T = new URL("..", import.meta.url).pathname, D = T + "valimuisti/peli2/", V = T + "valimuisti/yh3/";
const lue = (p) => (fs.existsSync(D + p) ? JSON.parse(fs.readFileSync(D + p, "utf8")) : []);
export const { kysymykset, jaetut } = lue("kysymykset.json");
export const nrm = (s) => H.normalize(s), ilman = (n) => n.replace(/^the /, "");
const slug = (s) => nrm(s).replace(/[åä]/g, "a").replace(/ö/g, "o").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
const muisti = {}; let KORJ;
export function lista(l) {
  if (muisti[l]) return muisti[l];
  const al = new Map(), id = new Map();
  for (const r of jaetut[l] ? fs.readdirSync(D + l).filter((f) => f !== "tutut.json").flatMap((f) => lue(`${l}/${f}`)) : lue(`${l}.json`)) {
    let o = id.get(r[1]);
    if (!o) id.set(r[1], (o = { id: r[1], nimi: r[2], pop: r[3], tagit: r[4] }));
    if (!al.has(r[0])) al.set(r[0], []);
    al.get(r[0]).push(o);
  }
  // oma JSON-korjaus mukaan (tee_peli.py:n järjestys: lisaa, alias, tagi_pois, pois)
  const O = process.env.EI_KORJAUKSIA ? null : (KORJ ||= JSON.parse(fs.readFileSync(T + "data/korjaukset/yh3-pisteet.json", "utf8")));
  if (O) {
    const N = new Map([...id.values()].map((r) => [nrm(r.nimi), r]));
    for (const x of O.lisaa[l] || []) { let r = N.get(nrm(x.n)); if (r) r.tagit = [...new Set([...r.tagit.split(" "), ...(x.t || [])])].join(" ");
      else if (x.sijalle) { r = { id: "yh3:" + x.n, nimi: x.n, pop: [...id.values()].map((y) => y.pop).sort((a, b) => b - a)[x.sijalle], tagit: (x.t || []).join(" ") }; id.set(r.id, r); N.set(nrm(x.n), r); for (const y of [x.n, ...(x.a || [])]) { const m = ilman(nrm(y)); al.has(m) ? al.get(m).push(r) : al.set(m, [r]); } } }
    for (const [n, ts] of Object.entries(O.tagi_pois[l] || {})) { const r = N.get(nrm(n)); if (r) r.tagit = r.tagit.split(" ").filter((x) => !ts.includes(x)).join(" "); }
    const pois = new Set((O.pois[l] || []).map((n) => N.get(nrm(n))).filter(Boolean));
    for (const r of pois) id.delete(r.id);
    for (const [a, v] of al) if (v.some((r) => pois.has(r))) { const u = v.filter((r) => !pois.has(r)); u.length ? al.set(a, u) : al.delete(a); }
    for (const [n, as] of Object.entries(O.alias[l] || {})) for (const a of as) { const x = ilman(nrm(a)), r = N.get(nrm(n)); if (r) al.has(x) ? al.get(x).push(r) : al.set(x, [r]); }
  }
  return (muisti[l] = { al, rivit: [...id.values()] });
}
const SULKU_OK = /are made of|man after midnight|who loves me|da ba dee|little bit of|spider-man|call me by|everybody dance|war is over|esto es|time for africa|yellow ribbon|forget about me|i've had|kuutamo|hoochie|in the wall|can't get no|time of my life|turn around|\(suomi|hooked|the angels sing/i;
const ALIAS_OK = new Set(['vesala', 'huntrx', 'tupacshakur', 'robinpackalen', 'bess', 'wham', 'blackeyedpeas', 'stayinalive', 'jamesbrown', 'rollin', 'ifeelgood', 'greasedlightnin', 'satisfaction']);
const omat = new Map();
export const sopivat = (k) => { if (!omat.has(k.id)) omat.set(k.id, lista(k.l).rivit.filter((r) => H.taytyy(r, k.e))); return omat.get(k.id); };
// nimi -> rivi: paras (tunnetuin) sopiva, jolla on tämä nimi; oma nimi ennen aliasta
export function hae(k, nimi) {
  const n = ilman(nrm(nimi)), kaikki = lista(k.l).al.get(n) || [], litu = (s) => (/^(yhtye|artnimi|suomal|ulkomais|suomi-|maat|tyylit|ihmiset|suomart|uudet-art|tapahtumat|r8-artisti|s8-artisti|r8-yhtye)/.test(k.l) ? ilman(nrm(s)) : nrm(s)).replace(/[^a-zåäö0-9]/g, "");
  // Jos juuri tämänniminen vastaus on listalla mutta ei käy kysymykseen, samanniminen remix tai cover ei ole sama biisi.
  const kirjaimin = (s) => /^(\w[.-]){3}/.test(s), sana = /^(nimet|r8-biisi|s8-biisi)-/.test(k.id),
    om = kaikki.filter((r) => litu(r.nimi) === litu(nimi) && (kirjaimin(r.nimi) === kirjaimin(nimi))), c = (om.length ? om : kaikki.filter((r) => !(/^the /i.test(r.nimi) && !/^the /i.test(nimi)) && !sana && (litu(r.nimi).startsWith(litu(nimi)) && (SULKU_OK.test(r.nimi) || / - |^another brick/i.test(r.nimi))) || ALIAS_OK.has(litu(nimi)))).filter((r) => H.taytyy(r, k.e));
  return c.length ? c.reduce((a, b) => (b.pop > a.pop ? b : a)) : null;
}
export function taulukko(pop) {
  const m = new Map(); for (const p of pop) m.set(p, (m.get(p) || 0) + 1);
  const e = [...m].sort((a, b) => b[0] - a[0]), sijat = [], arvot = []; let ohi = 0;
  e.forEach(([p, n], i) => { const s = Math.sqrt((ohi + 1) * (ohi + n)); ohi += n;
    if (!sijat.length || s <= 5 || s >= sijat.at(-1) * 1.3 || i === e.length - 1) { sijat.push(Math.round(s * 10) / 10); arvot.push(p); } });
  return [sijat, arvot];
}
// Kysymykset, joissa yleinen tunnettuus ei kerro, keksiikö nimen (rumpali Bruno Mars, suosikki 1980-luvulta): erillinen käsin tehty tarkistus.
export const ROOLI = /laulukisa|^euroviisut-(kappale-|esittaja|edustaja|voittaja$|top3-es)|kitaristi|rumpali|saveltaja|lauluntekija|nayttelija|soolo|yhtyeessa|laulaja-|yhtye-(kitara|hevi|nais)?laul|kantriartisti|rnb|soul-|edm|^dj$|rappari|jazz|punk|reggae-|disko-|eurodance$|rockandroll|sanoittaja|^suomart-|uudet-artisti-(19|20)|hitit-duetto|laulut-elo|kuollut|yli70|alle30|metalliyhtye|heavy-metal|hardrock|hiphop|oopperalaulaja|poikabandi$|tyttobandi$|umk|emma-biisi|grammy|rockhall|superbowl|listaykk|ykkossingle|juomalaulu|teema-|tilanne-|koti-|yhtye-helsinki|duo|trio|sisarukset|lopettanut|vanha|per-|yhtye-suomi-\d/;
export const pist = (k, pop) => H.pisteet(H.harvinaisuus(k, pop));
// ---- tutut
export const TUTUT = {};
{ let o; for (const r of fs.readFileSync(T + "kerays/yh3-pisteet-tutut.txt", "utf8").split("\n")) {
  if (r[0] === "#") continue; if (r[0] === "@") { TUTUT[(o = r.slice(1).trim())] = []; continue; }
  for (const x of r.split(";").map((y) => y.trim()).filter(Boolean)) {
    const top = x[0] === "!", y = x.replace(/^!/, ""), i = o.startsWith("biisit") ? y.lastIndexOf(" - ") : -1;
    TUTUT[o].push({ top, nimi: i > 0 ? y.slice(0, i) : y, artisti: i > 0 ? y.slice(i + 3) : null, laji: o }); } } }
// ---- mihin ominaisuuskysymyksiin tuttu biisi kuuluu: artistin laji ja maa (yh3-pisteet-lajit.json), julkaisuvuosikymmen
const LAJIT = Object.fromEntries(Object.entries(JSON.parse(fs.readFileSync(T + "kerays/yh3-pisteet-lajit.json", "utf8"))).map(([a, b]) => [a, new Set(b.split(";").map(slug))]));
const KATTO = JSON.parse(fs.readFileSync(T + "../../katalogi.json", "utf8")), VUODET = new Map();
{ const v = JSON.parse(fs.readFileSync(T + "data/biisivuodet.json", "utf8"));
  for (const o of Object.values(v)) for (const [a, bs] of Object.entries(o)) for (const [b, y] of Object.entries(bs)) if (Array.isArray(y)) VUODET.set(slug(a) + "|" + nrm(b), y[0]);
  for (const s of KATTO) VUODET.set(slug(s.artist) + "|" + nrm(s.title), s.year); }
export const vuosi = (x) => (x.artisti && x.artisti !== "x" ? VUODET.get(slug(x.artisti) + "|" + nrm(x.nimi)) : null);
const EHTO = { "perinne-iskelma": ["iskelma"], "perinne-rockbiisi": ["rock"], "perinne-rapbiisi": ["rap"], "perinne-popbiisi": ["pop"], "perinne-suomi-nainen": ["nainen"], "perinne-suomi-mies": ["!nainen", "!yhtye"], "perinne-suomi-yhtye": ["yhtye"], "perinne-suomi-metalli": ["metal"],
  "perinne-ulk-nainen": ["nainen"], "perinne-ulk-mies": ["!nainen", "!yhtye"], "perinne-ulk-yhtye": ["yhtye"], "perinne-ruotsi": ["ruotsi"], "ulkom-brittibiisi": ["brittibiisi"], "ulkom-usa-biisi": ["usa"], "ulkom-saksa-biisi": ["saksa"], "ulkom-kanada-biisi": ["kanada"], "ulkom-rapbiisi": ["rap"],
  "ulkom-rockbiisi": ["rock"], "ulkom-metallibiisi": ["metal"], "ulkom-popbiisi": ["pop"], "ulkom-tanssibiisi": ["tanssi"], "ulkom-diskobiisi": ["disko"], "ulkom-reggaebiisi": ["reggae"], "ulkom-kantribiisi": ["kantri"], "ulkom-hardrockbiisi": ["hardrock"], "ulkom-soulbiisi": ["soul"], "ulkom-poikabandibiisi": ["poikabandi"], "ulkom-tyttobandibiisi": ["tyttobandi"], "teema-eurodance-biisi": ["-"], "perinne-tango": ["-"], "uudet-biisi-ruotsi": ["-"], "uudet-biisi-saksa": ["-"], "ulkom-espanjankielinen": ["-"], "laulut-lastenlaulu": ["-"], "laulut-joululaulu": ["-"], "laulut-suomalainen-joululaulu": ["-"], "laulut-ulkomainen-joulubiisi": ["-"], "laulut-kansanlaulu": ["-"], "euroviisut-kappale": ["-"], "euroviisut-top3-kappale": ["-"] };
export function kuuluu(k, x) {
  if (!x.artisti) return true;
  const e = EHTO[k.id], a = slug(x.artisti), v = /-(19\d0|20\d0)$/.exec(k.id), en = /ennen-1970/.test(k.id);
  if (e && (x.artisti === "x" || !e.every((l) => (l[0] === "!" ? !LAJIT[l.slice(1)].has(a) : LAJIT[l]?.has(a))))) return false;
  if ((v && /^hitit|^euroviisut-kappale/.test(k.id)) || en) { const y = vuosi(x); return Boolean(y) && (en ? y < 1970 : Math.floor(y / 10) * 10 === +v[1]); }
  return true;
}
export function sopivatLajit(k) {
  if (/^(biisit|bm|tutut)-/.test(k.l)) return "artistin";
  const t = k.k.toLowerCase();
  if (/sana-|soitin|soittimet|^lajit|^genret|^arki|^paikat|^sanat|^kisat|festari|levyyhtio|maa$|kotipaikka|hahmo|lastenohjelma|animaatio|musikaali$|ooppera$|albumi|^levyt|^klassinen-ooppera/.test(k.id)) return null;
  const fi = /suomalai|suomenkiel|suomen |helsinkil|tamperel|poril|pohjanmaalta|emma-palk|vain elämää|umk|isänmaal/.test(t), ulk = /ulkomai|englannink|ulkom|usa|britti|ruotsal|saksa|ranska|italia|espanja|kanada|austral|norja|tanska|irlant|yhdysval|pohjola|maat-|grammy|rockhall|superbowl/.test(t + k.id);
  const biisi = /biisi|laulu(?!kisa)|kappale|valssi|humppa|virsi|marssi|tango,|tango$|iskelmä$|hitit/.test(t) && !/artisti, jonka biisi|laulaja|lauluntek|yhtye, jossa|laulaa$|laulanut/.test(t);
  const m = fi && !/suomen listaykk/.test(t) ? ["fi"] : ulk ? ["ulk"] : ["fi", "ulk"];
  if (/suomen listaykk/.test(t) && biisi) return ["biisit-fi", "biisit-ulk"];
  return m.flatMap((x) => (biisi ? [`biisit-${x}`] : [`artistit-${x}`, `yhtyeet-${x}`]));
}
export function kelpaavat(k) {
  const l = sopivatLajit(k); if (!l) return [];
  const xs = l === "artistin" ? [...TUTUT["biisit-fi"], ...TUTUT["biisit-ulk"]].filter((x) => x.artisti && k.l.replace(/^(biisit|bm|tutut)-/, "") === slug(x.artisti)) : l.flatMap((y) => TUTUT[y] || []);
  const out = new Map();
  for (const x of xs.filter((y) => l === "artistin" || kuuluu(k, y))) { const r = hae(k, x.nimi); if (r && (!out.has(r.id) || (x.top && !out.get(r.id).x.top))) out.set(r.id, { x, r }); }
  return [...out.values()];
}
export function arvioi(k) {
  const S = sopivat(k), s = taulukko(S.map((r) => r.pop)), q = { ...k, n: S.length, s };
  const jar = [...S].sort((a, b) => b.pop - a.pop), sija = new Map(jar.map((r, i) => [r.id, i + 1]));
  const t = kelpaavat(k).map(({ x, r }) => ({ nimi: r.nimi, haku: x.nimi, top: x.top, sija: sija.get(r.id), p: pist(q, r.pop) }));
  const tutut = new Set(t.map((x) => x.nimi));
  const karki = []; for (const r of jar) { const p = pist(q, r.pop); if (p >= 25) break; karki.push({ nimi: r.nimi, p, tuttu: tutut.has(r.nimi) }); }
  const topit = t.filter((x) => x.top);
  // väärässä kohdassa = sija ei kuulu tuttujen joukkoon: huippu alempana kuin 1,5 x huippujen määrä (väh. 25 p-raja), tuttu alempana kuin 2 x tuttujen määrä
  const vaara = t.filter((x) => (x.top ? x.p > 30 && x.sija > 1.5 * topit.length + 5 : x.p > 45 && x.sija > 2 * t.length + 10));
  return { id: k.id, l: k.l, rooli: ROOLI.test(k.id), n: S.length, tutut: t.length, yli: t.filter((x) => x.p > (x.top ? 30 : 45)), vaara, karki };
}
export function simuloi(polku) {
  const K = Object.fromEntries(kysymykset.map((k) => [k.id, k])), huom = [];
  for (const rivi of [polku, T + "kerays/yh3-hitit-rivit.txt"].flatMap((p) => fs.readFileSync(p, "utf8").split("\n"))) {
    const m = /^(\S+): (.*)$/.exec(rivi); if (!m || !K[m[1]]) { if (m) huom.push("ei kysymystä " + m[1]); continue; }
    const k = K[m[1]], nimet = [], on = new Set();
    for (const x of m[2].split(";").map((y) => y.trim()).filter(Boolean)) { const r = hae(k, x); if (!r) huom.push(`${k.id}: ${x}`); else if (!on.has(r.id)) { on.add(r.id); nimet.push(r); } }
    const vanhat = [...sopivat(k)].sort((a, b) => b.pop - a.pop), luvut = vanhat.map((r) => r.pop), uudet = [...luvut];
    for (let i = nimet.length - 1; i >= 0; i--) uudet[i] = Math.max(luvut[i], (uudet[i + 1] || 0) * 1.0005);
    [...nimet, ...vanhat.filter((r) => !on.has(r.id))].forEach((r, i) => { r.pop = uudet[i]; });
  }
  return huom;
}
if (import.meta.url === `file://${process.argv[1]}`) {
  const sim = process.argv[2] === "simuloi";
  if (sim) { const h = simuloi(T + "kerays/yh3-pisteet-jarjestys.txt"); console.log("puuttuvia nimiä", h.length, h.slice(0, 15).join(" | ")); }
  const kaikki = kysymykset.map(arvioi);
  fs.writeFileSync(V + `tila-${sim ? "jalkeen" : "ennen"}.json`, JSON.stringify(kaikki));
  for (const [nimi, T1] of [["nimi-, kirjain- ja yleiskysymykset", kaikki.filter((x) => !x.rooli)], ["rooli- ja lajikysymykset", kaikki.filter((x) => x.rooli)]]) {
  const s = (f) => T1.reduce((a, x) => a + f(x), 0);
  console.log(nimi, "kysymyksiä tutuilla", T1.filter((x) => x.tutut).length, "tarkistuksia", s((x) => x.tutut), "yli rajan", s((x) => x.yli.length), "väärässä kohdassa", s((x) => x.vaara.length), "huippuja väärässä", s((x) => x.vaara.filter((y) => y.top).length));
}}
