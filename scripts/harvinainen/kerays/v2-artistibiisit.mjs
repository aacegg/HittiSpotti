// v2-artistibiisit.txt (artistin tutut biisit ja tavat kirjoittaa ne) -> korjaukset/v2-artistibiisit.json.
// Tulostaa puuttuvat biisit, kärjestä puuttuvat tutut (yli 45 p) ja ristiriitaiset aliakset.
import fs from "node:fs";
import * as H from "../../../palvelin/harvinainen.js";
const D = new URL("../valimuisti/peli2/", import.meta.url).pathname;
const lue = (p) => (fs.existsSync(D + p) ? JSON.parse(fs.readFileSync(D + p, "utf8")) : []);
const { kysymykset, jaetut } = lue("kysymykset.json");
const K = Object.fromEntries(kysymykset.map((k) => [k.id, k]));
const siisti = (t) => H.normalize(t).replace(/^the /, "");
const hae = (k, t) => { const n = siisti(t); return H.tunnista(H.palanRivit(lue(H.listaTiedosto(k.l, jaetut, n)), k.l, jaetut, n), t, k.e, H.tunnistustapa(k)); };
const pois = {};
const rivitX = (l) => (jaetut[l] ? fs.readdirSync(D + l).flatMap((f) => lue(`${l}/${f}`)) : lue(`${l}.json`));
const alias = {}, raportti = { puuttuu: [], hanta: [], risti: [], muu: [] };
let na = 0, np = 0, epamaaraisia = [];
// Liian epämääräinen: sana(t) myös tunnetumman tai usean muun biisin nimessä, tai yleinen sana / toinen biisi.
const YLEISET = new Set(("koti tyttö poika nainen elämä sydän puu puuta kaikki yö rakkaus tie veli kädet raja raidat sisarta koditon love fire dance baari biisi laina lainaa "
  + "queen nothing gone alive radio heaven girl beat bad yourself easy you|mean what|you|mean moon ball komme pöytä muka tarha raja lautta tyttö ich feuer on|irti "
  + "maailman kiiihtyy kiihtyy taivas tähti tähdet valo lappi lapin lumi enkelit sävel norjalainen aurinko marja pohjois laula ystävä ystävän kulta kelta "
  + "paperilla kitara njet joka|päivä joka|yö ikinen|yö edessä ihmisten kuolla tänä|yönä netti netissä kauniin toistaan kadonnut vittua mulle|piiskaa levoton puisto "
  + "haistakaa paska tippa työmies palmas polku täyteen täydellinen kuolema vene lautalla loistaa silmät laiva prinsessa nousemaan enkelitkin hiekkaa hiekalle rannalla virran "
  + "sleeping opera wolf fade shape castle habits photograph valokuva november|x sail love|the|way what|you|want this|way in|the|air in|the|jar your|body your|man your|love|on|me your|hand "
  + "monster inssi tupakka joulu auto ajetaan kävelee muuttaa halo mr|jones back|to|black black|in|black dö|dö|dö siciliano vuonna|86 viimeinen|tango dont|worry|be|happy dont|worry euroviisubiisi "
  + "kommentti stop|me heart baby|x levels|x thank|you is|love the|world care|about|us criminal|x diana|x with|somebody have|nothing in|the|night crazy my|friend my|way wanted roses give|it "
  + "tarkee hula boom goes ali seksi taksi viimeinen rakastuin satanen harmaa on|a|prayer|x vapaus|x kiitos|x 80|luvulla mutta|riittävä rikki riittävä kitaraa häät kivi ruusu renttu raha lauantai "
  + "jump sorry|x is|a|loser spirit|x go|on love|of|all music black devil sugar alla|puun lihaa suomi suomeni vettä silta tango onnellinen rakkauden the|music sateessa stand|up|x trouble|x beautiful hearts tuulessa "
  + "tuhkimo|x kun|me|suudeltiin suudeltiin tuntematon hengittää yöhön huominen kuuleeko aikuinen kuuntelen eteiseen prinssi viina viinaa juodaan enkelin|eteiseen|x kaverit saarnaaja|x valkoiset africa|x tytöt yellow material pohjoiskarjala|x")
  .split(/\s+/).filter((x) => !x.endsWith("|x")).map((x) => siisti(x.replace(/\|/g, " "))));
const epamaarainen = (l, n, o) => {
  if (YLEISET.has(n)) return true;
  const muut = new Map();
  for (const r of rivitX(l)) if (r[1] !== o.id && ` ${siisti(r[2])} `.includes(` ${n} `)) muut.set(siisti(r[2]).replace(/ .*?(take|remix|mix|live|version).*/, ""), r[3]);
  const paino = [...muut.values()];
  return paino.some((p) => p >= o.pop / 2) || (!n.includes(" ") && paino.length > 3);
};
for (const rivi of fs.readFileSync(new URL("v2-artistibiisit.txt", import.meta.url), "utf8").split("\n")) {
  if (!rivi || rivi[0] === "#") continue;
  const kaksois = rivi.match(/^(\S+) < (.+) > (.+)$/);
  if (kaksois) {
    const l = K[kaksois[1]].l, on = (n) => rivitX(l).find((r) => r[2].toLowerCase() === n.toLowerCase());
    const a = on(kaksois[2]), b = on(kaksois[3]);
    if (!a || !b || a[1] === b[1]) { console.log("KAKSOIS EI", rivi); continue; }
    (pois[l] ||= []).push(a[2]); ((alias[l] ||= {})[b[2]] ||= []).push(a[2]); na++; np++;
    continue;
  }
  const i = rivi.indexOf(": "), id = rivi.slice(0, i), k = K[id];
  if (!k) { console.log("EI KYSYMYSTÄ", id); continue; }
  const omat = new Map(), oikeat = new Map();
  const biisit = rivi.slice(i + 2).split("; ").map((s) => { const [n, a = ""] = s.split(" = "); return { n: n.trim(), a: a.split(", ").map((x) => x.trim()).filter(Boolean) }; });
  biisit.forEach((b, j) => {
    const o = hae(k, b.n);
    if (!o || o.tapa !== "suora") { raportti.puuttuu.push(`${id}: ${b.n}${o ? ` (~${o.rivi.nimi})` : ""}`); return; }
    const p = H.pisteet(H.harvinaisuus(k, o.rivi.pop));
    if (p > 45) raportti.hanta.push(`${id} #${j + 1} ${b.n} ${p}p`);
    b.o = o;
  });
  for (const b of biisit) if (b.o) for (const a of b.a) {
    const v = hae(k, a), n = siisti(a);
    if (omat.has(n) && omat.get(n) !== b.o.rivi.id) { raportti.risti.push(`${id}: ${a} kahdella`); continue; }
    if (v && v.rivi.id === b.o.rivi.id) continue;
    if (v && v.tapa === "suora") { raportti.risti.push(`${id}: ${a} -> ${v.rivi.nimi}${v.oma ? " (oma)" : ""}, halusin ${b.o.rivi.nimi}`); continue; }
    if (epamaarainen(k.l, n, b.o.rivi)) { epamaaraisia.push(`${id}:${a}`); continue; }
    if (v) raportti.muu.push(`${id}: ${a} -> ${v.rivi.nimi} (${v.tapa}), nyt ${b.o.rivi.nimi}`);
    omat.set(n, b.o.rivi.id);
    ((alias[k.l] ||= {})[b.o.rivi.nimi] ||= []).push(a); na++;
  }
}
const ulos = new URL("../data/korjaukset/v2-artistibiisit.json", import.meta.url);
fs.writeFileSync(ulos, JSON.stringify({ alias, pois }, null, 1) + "\n");
console.log("aliaksia", na, "joista kaksoisrivejä", np);
for (const rivi of fs.readFileSync(new URL("v2-jarjestys.txt", import.meta.url), "utf8").split("\n")) {
  if (!rivi) continue;
  const i = rivi.indexOf(": "), k = K[rivi.slice(0, i)], nimet = new Set(rivitX(k.l).map((r) => H.normalize(r[2])));
  for (const n of rivi.slice(i + 2).split("; ")) if (!nimet.has(H.normalize(n)) || (pois[k.l] || []).some((p) => H.normalize(p) === H.normalize(n))) console.log("JÄRJESTYS EI LISTALLA", k.id, n);
}
for (const [n, r] of Object.entries(raportti)) console.log(`\n== ${n} ${r.length}\n` + r.join("\n"));
console.log(`\n== epämääräisiä, jätetty pois ${epamaaraisia.length}\n` + epamaaraisia.join(", "));
