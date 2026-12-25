import fs from "node:fs";
import * as H from "../../../../palvelin/harvinainen.js";
export { H };
export const D = new URL("../peli2/", import.meta.url).pathname;
const muisti = new Map();
export const lue = (p) => { if (!muisti.has(p)) muisti.set(p, fs.existsSync(D + p) ? JSON.parse(fs.readFileSync(D + p, "utf8")) : []); return muisti.get(p); };
export const { kysymykset, jaetut } = JSON.parse(fs.readFileSync(D + "kysymykset.json"));
export const rivit = (l) => (jaetut[l] ? fs.readdirSync(D + l).filter((f) => f !== "tutut.json").flatMap((f) => lue(`${l}/${f}`)) : lue(`${l}.json`));
export const K = Object.fromEntries(kysymykset.map((k) => [k.id, k]));
const palat = new Map();
function palan(l, n) {
  if (!jaetut[l]) return lue(`${l}.json`);
  const f = H.listaTiedosto(l, jaetut, n);
  if (!palat.has(f)) { const m = new Map(); for (const r of lue(f)) { const p = H.pala(r[0]); (m.get(p) || m.set(p, []).get(p)).push(r); } palat.set(f, m); }
  return palat.get(f).get(H.pala(n)) || [];
}
export const tyhjenna = () => { palat.clear(); muisti.clear(); };
export function aja(k, t, e = k.e) {
  const n = H.normalize(t).replace(/^the /, "");
  const tapa = H.tunnistustapa(k);
  return H.tunnetumpi(H.tunnista(palan(k.l, n), t, e, { ...tapa, jaettu: Boolean(jaetut[k.l]) }),
    jaetut[k.l] && lue(H.tuttujenTiedosto(k.l, jaetut)), t, e, tapa);
}
export const karki = (l, n) => { const m = new Map(); for (const r of rivit(l)) m.set(r[1], r); return [...m.values()].sort((a, b) => b[3] - a[3]).slice(0, n); };
