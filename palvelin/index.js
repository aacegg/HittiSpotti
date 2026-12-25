import * as H from "./harvinainen.js";

/* HittiSpotin tilastopalvelin.
 *
 * Yksi tehtävä: kerätä kaikilta pelaajilta tieto siitä, monenko sekunnin
 * pätkästä kukin biisi tunnistetaan. Se on ainoa luotettava tapa tarkentaa
 * vaikeustasoja, koska askel on käyttäytymistä eikä mielipidettä.
 *
 * Tallennus on koosteita, ei tapahtumarivejä. Kaksi syytä:
 *   1. Yksityisyys. Kun rivejä ei ole, ei ole myöskään mitään mikä voisi
 *      yhdistää saman pelaajan kierroksia toisiinsa. Palvelin ei tallenna
 *      IP-osoitetta, aikaleimaa kierrostasolla eikä tunnistetta.
 *   2. Koko. Taulussa on enintään yksi rivi biisiä kohti, eli alle tuhat
 *      riviä ikuisesti. Tapahtumarivit kasvaisivat rajatta.
 *
 * Vastineeksi menetetään aikasarja: emme näe muuttuiko biisin vaikeus
 * vuoden aikana. Se ei ole tämän datan käyttötarkoitus.
 */

const SALLITUT = ["https://hittispotti.fi", "https://www.hittispotti.fi"];

/* Kaverihaasteen vertailuun saa puhua myös testisivu, jotta ominaisuutta
 * voi kokeilla ennen julkaisua. Testisivun haasteet ovat omia koodejaan,
 * joten ne eivät sekoitu kenenkään oikeaan haasteeseen. Tilastoihin
 * testisivu ei pääse. */
const TESTISIVU = "https://hittispotti-testi.hittispotti.workers.dev";
const HAASTE_SALLITUT = [...SALLITUT, TESTISIVU];

/* Palautelomake: viestin enimmäispituus ja viestejä yhteensä päivässä. */
const PALAUTE_PITUUS = 2000;
const PALAUTE_PAIVASSA = 300;

/* Joulukalenterin sijoitus. Luukkuja 24, luukusta enintään 6000 pistettä.
 * Testisivun tulokset tallentuvat omaksi vuodekseen, jotta kokeilut eivät
 * sekoitu pelaajien sijoitukseen. */
const JOULU_VUOSI = 2026;
const JOULU_TESTI = 9026;
const JOULU_KORI = 100;
const JOULU_LOPPU = Date.UTC(2027, 0, 8);
const JOULU_POISTO = Date.UTC(2027, 2, 7);

function jouluTulokset(k) {
  if (!k || typeof k.pelaaja !== "string" || !/^[0-9a-z]{16,32}$/.test(k.pelaaja)) return null;
  if (!Array.isArray(k.tulokset) || !k.tulokset.length || k.tulokset.length > 24) return null;
  const nyt = Date.now();
  if (nyt > JOULU_LOPPU) return null;
  const nahty = new Set();
  for (const r of k.tulokset) {
    if (!r || !Number.isInteger(r.l) || r.l < 1 || r.l > 24 || nahty.has(r.l)) return null;
    if (!Number.isInteger(r.p) || r.p < 0 || r.p > MAKSIMI) return null;
    /* Luukku kelpaa vasta kun se on auki. Suomessa luukku aukeaa jo 22 UTC
     * edellisenä päivänä, ja kolmen tunnin vara kattaa sen. */
    if (Date.UTC(JOULU_VUOSI, 11, r.l) - nyt > 3 * 3600 * 1000) return null;
    nahty.add(r.l);
  }
  return k.tulokset;
}

/* Harvinaisin. Pelilogiikka on tiedostossa harvinainen.js, kysymykset ja
 * vastauslistat Workerin omina tiedostoina (env.HARV, wrangler.toml).
 * Vastausmäärät ovat kysymyskohtaisia kaikkien päivien yli, joten
 * kysymyksen tullessa uudestaan harvinaisuus lasketaan kaikista aiemmista
 * vastauksista. Testisivun määrät ovat omia avaimiaan. */
const HARV_SAILYTYS_PV = 30;      // tunnistamattomat tekstit

function harvinainenTeksti(t) {
  if (typeof t !== "string") return "";
  return t.replace(/[\u0000-\u001f\u007f<>]/g, "").replace(/\s+/g, " ").trim().slice(0, 60);
}

/* Viimeksi käytetyt tiedostot pidetään muistissa. Raja, koska Workerilla on
 * muistia 128 Mt ja koko aineisto on suurempi. */
const HARV_MUISTISSA = 60;
const harvTiedostot = new Map();
async function harvTiedosto(env, polku) {
  if (!harvTiedostot.has(polku)) {
    harvTiedostot.set(polku, (async () => {
      const r = await env.HARV.fetch(new Request("https://harvinainen/" + polku));
      return r.ok ? r.json() : null;
    })());
    for (const vanha of harvTiedostot.keys()) {
      if (harvTiedostot.size <= HARV_MUISTISSA) break;
      if (vanha !== "kysymykset.json" && vanha !== "paivat.json" && vanha !== polku) harvTiedostot.delete(vanha);
    }
  }
  return harvTiedostot.get(polku);
}

async function harvPaivan(env, p) {
  const { kysymykset } = await harvTiedosto(env, "kysymykset.json");
  return H.paivanKysymykset(kysymykset, p, await harvTiedosto(env, "paivat.json"));
}
/* Vapaan pelin kysymykset tänään. */
async function harvVapaat(env, varaus) {
  const { kysymykset } = await harvTiedosto(env, "kysymykset.json");
  return H.vapaatKysymykset(kysymykset, new Date().toISOString().slice(0, 10), await harvTiedosto(env, "paivat.json"), varaus);
}
const harvJaetut = async (env) => (await harvTiedosto(env, "kysymykset.json")).jaetut || {};

/* Kaverihaasteen tulos. Koodi samassa muodossa kuin pelin haastelinkissä
 * (siemen-kierrokset-vuosikymmenet[-versio], base36). Pisteiden yläraja
 * on kierrosten maksimi, nimi on pelaajan oma nimimerkki. */
const HAASTE_MAKSIMI_KIERROKSET = 5;
const HAASTE_RIVEJA_MAX = 40;
const HAASTE_SAILYTYS_MS = 60 * 86400 * 1000;

function puhdistaNimi(nimi) {
  if (typeof nimi !== "string") return "";
  return nimi.replace(/[\u0000-\u001f\u007f<>]/g, "").replace(/\s+/g, " ").trim().slice(0, 16);
}

function haasteKelpaa(k) {
  return k
    && typeof k.koodi === "string" && /^[0-9a-z]{1,8}-[0-9a-z]{1,2}-[0-9a-z]{1,4}(-[0-9]{1,2}(-[0-9a-z]{1,2})?)?$/.test(k.koodi)
    && typeof k.pelaaja === "string" && /^[0-9a-z]{16,32}$/.test(k.pelaaja)
    && puhdistaNimi(k.nimi).length >= 1
    && Number.isInteger(k.pelatut) && k.pelatut >= 1 && k.pelatut <= HAASTE_MAKSIMI_KIERROKSET
    && Number.isInteger(k.pisteet) && k.pisteet >= 0 && k.pisteet <= k.pelatut * MAKSIMI;
}

/* Kelpuutetaan vain se mitä peli oikeasti lähettää. Osoite on julkinen,
 * joten kuka tahansa voi lähettää sinne mitä tahansa; tiukka tarkistus on
 * ainoa asia joka pitää taulun järkevänä. */
function kelpaa(k) {
  return k
    && Number.isInteger(k.id) && k.id > 0 && k.id < 1e13
    && Number.isInteger(k.taso) && k.taso >= 1 && k.taso <= 5
    && Number.isInteger(k.askel) && k.askel >= 0 && k.askel <= 4
    && typeof k.osui === "boolean"
    && (k.tila === "daily" || k.tila === "free");
}

/* Arvio on pelaajan oma mielipide biisin vaikeudesta, 1-5. Se on eri asia
 * kuin askel: askel mittaa mitä ihminen teki, arvio mitä hän ajatteli.
 * Molemmat tallennetaan, jotta niitä voi verrata keskenään. */
function arvioKelpaa(k) {
  return k
    && Number.isInteger(k.id) && k.id > 0 && k.id < 1e13
    && Number.isInteger(k.taso) && k.taso >= 1 && k.taso <= 5
    && Number.isInteger(k.arvio) && k.arvio >= 1 && k.arvio <= 5;
}

/* Päivän sarjan tulos. Viisi biisiä ja paras askel on 1200 pistettä, joten
 * 6000 on maksimi eikä bonuksia ole. Osoite on julkinen, joten yläraja on
 * ainoa este sille ettei joku syötä miljoonaa ja pilaa keskiarvoa.
 *
 * Päivä on pelaajan oma, koska pakka johdetaan selaimen päivämäärästä.
 * Kelpuutetaan kahden vuorokauden haarukka palvelimen päivästä: se kattaa
 * kaikki aikavyöhykkeet mutta estää rivien kylvämisen mielivaltaisille
 * päiville. */
const MAKSIMI = 6000;
const KORI = 500;

/* Harvinaisin: testisivulla saa pelata minkä tahansa päivän, jotta peliä voi
 * testata loputtomasti. Testisivun vastaukset tallentuvat testi:-avaimilla. */
const harvPaivaOk = (p, origin) => origin === TESTISIVU
  ? typeof p === "string" && /^20\d\d-\d\d-\d\d$/.test(p) && !Number.isNaN(Date.parse(p))
  : H.paivaKelpaa(p);

function paivaKelpaa(k) {
  if (!k || !Number.isInteger(k.pisteet) || k.pisteet < 0 || k.pisteet > MAKSIMI) return false;
  if (typeof k.paiva !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(k.paiva)) return false;
  const ero = Math.abs(Date.parse(k.paiva + "T00:00:00Z") - Date.now());
  return Number.isFinite(ero) && ero < 2 * 86400 * 1000;
}

/* Päivän artistin tulos. Arvauksia 1-7 jos ratkesi, 0 jos ei ratkennut.
 * Sama kahden vuorokauden haarukka kuin biisipelissä ja samasta syystä:
 * se kattaa kaikki aikavyöhykkeet mutta estää rivien kylvämisen
 * mielivaltaisille päiville. */
const ARVAUKSIA_MAX = 7;

function artistiKelpaa(k) {
  if (!k || !Number.isInteger(k.arvauksia)) return false;
  if (k.arvauksia < 0 || k.arvauksia > ARVAUKSIA_MAX) return false;
  if (typeof k.paiva !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(k.paiva)) return false;
  const ero = Math.abs(Date.parse(k.paiva + "T00:00:00Z") - Date.now());
  return Number.isFinite(ero) && ero < 2 * 86400 * 1000;
}

/* Haasteen taulukko pisteiden mukaan. Pelaajatunnisteita ei palauteta:
 * kysyjä saa tietää vain mikä riveistä on hänen omansa. */
async function haasteTaulu(env, koodi, pelaaja) {
  const { results } = await env.DB.prepare(
    `SELECT pelaaja, nimi, pisteet, pelatut FROM haaste_tulos
     WHERE koodi = ?1 ORDER BY pisteet DESC, aika ASC LIMIT ${HAASTE_RIVEJA_MAX}`).bind(koodi).all();
  return {
    rivit: (results || []).map((r) => ({
      nimi: r.nimi, pisteet: r.pisteet, pelatut: r.pelatut, oma: !!pelaaja && r.pelaaja === pelaaja,
    })),
  };
}

function vastaus(body, status, origin, tyyppi = "application/json") {
  const h = { "content-type": tyyppi + "; charset=utf-8" };
  if (origin) {
    h["access-control-allow-origin"] = origin;
    h["vary"] = "Origin";
  }
  return new Response(body, { status, headers: h });
}

/* Lähetysten rajoitus. Tulokset tulevat selaimesta, joten skripti voisi
 * lähettää niitä rajattomasti: vääristää vaikeustasodataa, nostaa itsensä
 * joulukalenterin kärkeen tai sotkea harvinaisuuspisteet. Siksi kaikki
 * kirjoitukset ja avaimella suojattu /tilastot rajoitetaan osoitetta
 * kohti. Tavallinen pelaaja lähettää vapaassa pelissäkin korkeintaan
 * kymmenkunta kierrosta minuutissa, joten 40 ei osu häneen koskaan.
 * Osoitetta käytetään vain laskurin avaimena hetkellisesti, eikä sitä
 * tallenneta mihinkään (tietosuoja.html). */
async function rajoitettu(req, env, url) {
  if (!env.RAJA) return false;
  const kirjoitus = req.method === "POST";
  if (!kirjoitus && url.pathname !== "/tilastot") return false;
  const ip = req.headers.get("cf-connecting-ip") || "-";
  const { success } = await env.RAJA.limit({ key: (kirjoitus ? "k:" : "t:") + ip });
  return !success;
}

export default {
  async fetch(req, env, ctx) {
    const url = new URL(req.url);
    const sallitut = ["/haaste", "/joulu", "/palaute"].includes(url.pathname) || url.pathname.startsWith("/harvinainen/")
      ? HAASTE_SALLITUT : SALLITUT;
    const origin = sallitut.includes(req.headers.get("origin")) ? req.headers.get("origin") : null;

    if (req.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: origin ? {
        "access-control-allow-origin": origin,
        "access-control-allow-methods": "GET, POST, OPTIONS",
        "access-control-allow-headers": "content-type",
        "access-control-max-age": "86400",
      } : {} });
    }

    if (await rajoitettu(req, env, url)) {
      return vastaus('{"virhe":"liian monta pyyntöä"}', 429, origin);
    }

    /* ---- Koosteen julkinen luku ----
     *
     * Peli näyttää paljastuksessa miten muut pärjäsivät samalla biisillä.
     * Luvut ovat samat jotka on jo kerätty: montako kierrosta, montako
     * osumaa ja miten osumat jakautuivat pätkän pituuden mukaan.
     *
     * Tämä ei paljasta pelaajista mitään. Taulussa ei ole tapahtumarivejä
     * eikä tunnisteita, joten koosteesta ei voi päätellä ketään yksittäistä.
     *
     * Vastaus ei sisällä kynnystä pienelle otokselle: palvelin kertoo mitä
     * tietää, ja peli päättää milloin luku on tarpeeksi suuri näytettäväksi.
     * Näin kynnystä voi muuttaa julkaisematta Workeria uudelleen.
     */
    if (req.method === "GET" && url.pathname === "/koonti") {
      const idt = [...new Set((url.searchParams.get("id") || "").split(",")
        .map((s) => parseInt(s, 10))
        .filter((n) => Number.isInteger(n) && n > 0 && n < 1e13))];
      if (!idt.length || idt.length > 10) {
        return vastaus('{"virhe":"väärä määrä"}', 400, origin);
      }

      /* Järjestetty tunnistelista tekee avaimesta vakaan: päivän sarja on
       * kaikille sama, joten kaikkien pelaajien pyyntö on sama pyyntö ja
       * osuu reunavälimuistiin. D1:tä kosketaan kerran viidessä minuutissa
       * eikä kerran pelaajaa kohti.
       *
       * Origin on osa avainta eikä pelkkä Vary-otsake. Vastauksen CORS-otsake
       * riippuu pyytäjästä, ja vastaus() jättää Varyn pois silloin kun origin
       * ei ole sallittu. Jos ensimmäinen pyyntö tulisi ilman originia, ilman
       * Varya tallentunut vastaus tarjoiltaisiin myös pelille, jolloin siitä
       * puuttuisi CORS-otsake ja selain estäisi sen. Avaimessa ne pysyvät
       * erillään ilman että Varyn varaan tarvitsee luottaa. */
      idt.sort((a, b) => a - b);
      const avain = new Request(url.origin + "/koonti?id=" + idt.join(",")
        + "&o=" + encodeURIComponent(origin || "-"));
      const valimuisti = caches.default;
      const osuma = await valimuisti.match(avain);
      if (osuma) return osuma;

      const paikat = idt.map((_, i) => "?" + (i + 1)).join(",");
      const { results } = await env.DB.prepare(
        `SELECT id, kierroksia, osumia, a0, a1, a2, a3, a4
         FROM biisi WHERE id IN (${paikat})`
      ).bind(...idt).all();

      /* Lyhyet nimet: vastaus lähtee jokaiselle pelaajalle, joten turha
       * tavu maksaa moninkertaisesti. n on kierrosten määrä, o osumat ja
       * a niiden jakauma pätkän pituuden mukaan. */
      const ulos = results.map((r) => ({
        id: r.id, n: r.kierroksia, o: r.osumia,
        a: [r.a0, r.a1, r.a2, r.a3, r.a4],
      }));

      const vast = vastaus(JSON.stringify(ulos), 200, origin);
      /* Viisi minuuttia riittää: luvut muuttuvat hitaasti eikä kukaan
       * huomaa jos osuusprosentti on minuutin vanha. Vary: Origin on jo
       * vastaus()-apurin asettama, joten sallitut originit eivät sekoitu. */
      vast.headers.set("cache-control", "public, max-age=300");
      ctx.waitUntil(valimuisti.put(avain, vast.clone()));
      return vast;
    }

    // ---- Kierrosten vastaanotto ----
    if (req.method === "POST" && url.pathname === "/kierros") {
      // Peli lähettää sendBeaconilla tyyppinä text/plain, jolloin selain ei
      // tee esikyselyä lainkaan. Sisältö on silti JSONia.
      const teksti = await req.text();
      if (teksti.length > 4000) return vastaus('{"virhe":"liian iso"}', 413, origin);

      let data;
      try { data = JSON.parse(teksti); } catch { return vastaus('{"virhe":"ei JSONia"}', 400, origin); }

      const erä = Array.isArray(data) ? data : [data];
      if (!erä.length || erä.length > 10) return vastaus('{"virhe":"väärä määrä"}', 400, origin);
      if (!erä.every(kelpaa)) return vastaus('{"virhe":"kelpaamaton kierros"}', 400, origin);

      /* Yksi upsert kierrosta kohti. osumia on aina a0..a4:n summa, joten
       * kierroksia - osumia kertoo montako kertaa biisi jäi tunnistamatta. */
      const lauseet = erä.map((k) => {
        const a = [0, 0, 0, 0, 0];
        if (k.osui) a[k.askel] = 1;
        return env.DB.prepare(`
          INSERT INTO biisi (id, taso, kierroksia, osumia, a0, a1, a2, a3, a4)
          VALUES (?1, ?2, 1, ?3, ?4, ?5, ?6, ?7, ?8)
          ON CONFLICT(id) DO UPDATE SET
            taso = excluded.taso,
            kierroksia = biisi.kierroksia + 1,
            osumia = biisi.osumia + excluded.osumia,
            a0 = biisi.a0 + excluded.a0,
            a1 = biisi.a1 + excluded.a1,
            a2 = biisi.a2 + excluded.a2,
            a3 = biisi.a3 + excluded.a3,
            a4 = biisi.a4 + excluded.a4
        `).bind(k.id, k.taso, k.osui ? 1 : 0, a[0], a[1], a[2], a[3], a[4]);
      });
      await env.DB.batch(lauseet);
      return vastaus('{"ok":true}', 200, origin);
    }

    /* ---- Päivän sarjan tuloksen vastaanotto ----
     *
     * Lähetetään vain kun päivän sarja on pelattu loppuun. Kesken jääneet
     * eivät kuulu vertailulukuun: "muut saivat keskimäärin 612" tarkoittaa
     * niitä jotka pelasivat saman sarjan alusta loppuun. */
    if (req.method === "POST" && url.pathname === "/paiva") {
      const teksti = await req.text();
      if (teksti.length > 200) return vastaus('{"virhe":"liian iso"}', 413, origin);
      let k;
      try { k = JSON.parse(teksti); } catch { return vastaus('{"virhe":"ei JSONia"}', 400, origin); }
      if (!paivaKelpaa(k)) return vastaus('{"virhe":"kelpaamaton tulos"}', 400, origin);

      /* Korin nimi rakennetaan vasta tarkistuksen jälkeen ja vain luvusta
       * joka on todistetusti 0..6000, joten SQL:ään ei pääse mitään
       * pelaajan syöttämää. Math.min kattaa tasan 6000:n, joka jakautuisi
       * muuten koriin 12 vasta pyöristyksen armosta. */
      const kori = "k" + Math.min(Math.floor(k.pisteet / KORI), MAKSIMI / KORI);
      /* RETURNING antaa luvut samasta kirjoituksesta, joten järjestysluku on
       * tarkka. Erillinen luku ei kelpaisi: /paiva on välimuistissa minuutin,
       * ja "olit päivän 7. pelaaja" on väite joka ei saa olla vanha.
       *
       * Palautetaan koko kooste, jolloin tulossivu ei tarvitse toista
       * pyyntöä lainkaan. Luvut ovat kasvatuksen JÄLKEISET eli sisältävät
       * pelaajan oman tuloksen; peli vähentää sen itse, jotta sana "muut"
       * pitää kirjaimellisesti paikkansa. */
      const UPSERT = `
        INSERT INTO paiva (paiva, n, summa, ${kori}) VALUES (?1, 1, ?2, 1)
        ON CONFLICT(paiva) DO UPDATE SET
          n = paiva.n + 1,
          summa = paiva.summa + excluded.summa,
          ${kori} = paiva.${kori} + 1`;
      const SARAKKEET = "n, summa, k0,k1,k2,k3,k4,k5,k6,k7,k8,k9,k10,k11,k12";

      /* Varapolku. RETURNING on SQLiten ominaisuus eikä sitä ole voitu
       * kokeilla oikeaa D1:tä vastaan, ja jos se ei toimisi, koko tuloksen
       * tallennus kaatuisi. Siksi kirjoitus ja luku erikseen jos yhdistetty
       * lause ei mene läpi.
       *
       * Erillisessä luvussa on teoriassa kilpa-ajo: toinen pelaaja voi ehtiä
       * väliin ja järjestysluku kasvaa yhdellä liikaa. Millisekunnin ikkuna
       * ja noin yksi pelaaja minuutissa tekee siitä äärimmäisen harvinaisen,
       * ja väärä väite "olit 8." kahdeksannen sijaan on vaaraton. */
      let rivi;
      try {
        rivi = await env.DB.prepare(UPSERT + `\n RETURNING ${SARAKKEET}`)
          .bind(k.paiva, k.pisteet).first();
      } catch {
        rivi = null;
      }
      if (!rivi) {
        await env.DB.prepare(UPSERT).bind(k.paiva, k.pisteet).run();
        rivi = await env.DB.prepare(
          `SELECT ${SARAKKEET} FROM paiva WHERE paiva = ?1`).bind(k.paiva).first();
      }
      if (!rivi) return vastaus('{"ok":true}', 200, origin);

      return vastaus(JSON.stringify({
        ok: true,
        sija: rivi.n,
        n: rivi.n,
        summa: rivi.summa,
        k: Array.from({ length: 13 }, (_, i) => rivi["k" + i]),
      }), 200, origin);
    }

    /* ---- Päivän koosteen luku ----
     *
     * Palauttaa raa'at luvut ja peli laskee niistä keskiarvon, mediaanin ja
     * persentiilin. Sama periaate kuin /koonti-reitillä: kun palvelin ei
     * päätä esitystapaa, sitä voi muuttaa julkaisematta Workeria.
     */
    if (req.method === "GET" && url.pathname === "/paiva") {
      const p = url.searchParams.get("p") || "";
      if (!/^\d{4}-\d{2}-\d{2}$/.test(p)) {
        return vastaus('{"virhe":"kelpaamaton päivä"}', 400, origin);
      }

      const avain = new Request(url.origin + "/paiva?p=" + p
        + "&o=" + encodeURIComponent(origin || "-"));
      const valimuisti = caches.default;
      const osuma = await valimuisti.match(avain);
      if (osuma) return osuma;

      const rivi = await env.DB.prepare(
        `SELECT n, summa, k0,k1,k2,k3,k4,k5,k6,k7,k8,k9,k10,k11,k12
         FROM paiva WHERE paiva = ?1`
      ).bind(p).first();

      const ulos = rivi
        ? { n: rivi.n, summa: rivi.summa,
            k: Array.from({ length: 13 }, (_, i) => rivi["k" + i]) }
        : { n: 0, summa: 0, k: Array(13).fill(0) };

      const vast = vastaus(JSON.stringify(ulos), 200, origin);
      /* Lyhyempi kuin biisikoosteen viisi minuuttia, koska kuluvan päivän
       * luku kasvaa koko ajan. Minuutin viive on silti tarkoituksellinen:
       * pelaajan oma tulos ei ehdi mukaan omaan vertailuunsa, mikä on juuri
       * se mitä sana "muut" lupaa. */
      vast.headers.set("cache-control", "public, max-age=60");
      ctx.waitUntil(valimuisti.put(avain, vast.clone()));
      return vast;
    }

    /* ---- Päivän artistin tuloksen vastaanotto ----
     *
     * Oma päätepiste eikä /paiva, koska tulos on eri asia: monellako
     * arvauksella artisti ratkesi, ei montako pistettä sarjasta tuli.
     * Samaan reittiin pakotettuna kahden pelin keskiarvot sekoittuisivat.
     *
     * Lähetetään vain kun päivän artisti on pelattu loppuun, ratkesi tai
     * ei. Kesken jättäneet eivät kuulu vertailulukuun. */
    /* ---- Kaverihaasteen tulos ----
     *
     * Peli lähettää pelaajan nimimerkin ja pisteet jokaisen kierroksen
     * jälkeen, ja rivi päivittyy saman pelaajan kohdalle. Näin kaverit
     * näkevät toistensa etenemisen, vaikka pelaisivat samaan aikaan.
     * Vastauksena tulee haasteen taulukko, joten erillistä hakua ei
     * tarvita. */
    if (req.method === "POST" && url.pathname === "/haaste") {
      const teksti = await req.text();
      if (teksti.length > 400) return vastaus('{"virhe":"liian iso"}', 413, origin);
      let k;
      try { k = JSON.parse(teksti); } catch { return vastaus('{"virhe":"ei JSONia"}', 400, origin); }
      if (!haasteKelpaa(k)) return vastaus('{"virhe":"kelpaamaton tulos"}', 400, origin);

      /* Yhden haasteen rivimäärä on rajattu, jottei julkista osoitetta voi
       * käyttää taulun täyttämiseen. Oma rivi saa aina päivittyä. */
      const oma = await env.DB.prepare(
        "SELECT 1 FROM haaste_tulos WHERE koodi = ?1 AND pelaaja = ?2").bind(k.koodi, k.pelaaja).first();
      if (!oma) {
        const n = await env.DB.prepare(
          "SELECT COUNT(*) AS n FROM haaste_tulos WHERE koodi = ?1").bind(k.koodi).first();
        if (n && n.n >= HAASTE_RIVEJA_MAX) return vastaus('{"virhe":"haaste täynnä"}', 409, origin);
      }
      await env.DB.prepare(`
        INSERT INTO haaste_tulos (koodi, pelaaja, nimi, pisteet, pelatut, aika)
        VALUES (?1, ?2, ?3, ?4, ?5, ?6)
        ON CONFLICT(koodi, pelaaja) DO UPDATE SET
          nimi = excluded.nimi, pisteet = excluded.pisteet,
          pelatut = excluded.pelatut, aika = excluded.aika`)
        .bind(k.koodi, k.pelaaja, puhdistaNimi(k.nimi), k.pisteet, k.pelatut, Date.now()).run();

      // Vanhat rivit pois silloin tällöin, ei joka pyynnöllä.
      if (Math.random() < 0.02) {
        ctx.waitUntil(env.DB.prepare("DELETE FROM haaste_tulos WHERE aika < ?1")
          .bind(Date.now() - HAASTE_SAILYTYS_MS).run());
      }
      return vastaus(JSON.stringify(await haasteTaulu(env, k.koodi, k.pelaaja)), 200, origin);
    }

    /* ---- Joulukalenterin sijoitus ----
     *
     * Peli lähettää pelatut luukut ja niiden pisteet, ja palvelin pitää
     * pelaajakohtaista summaa. Nimiä ei ole: pelaaja näkee vain oman
     * sijoituksensa. Jo lähetetty luukku ei muutu, eli uusinta ei paranna
     * tulosta. Vain pelin omasta osoitteesta, koska muualta tuleva pyyntö
     * olisi vain sijoituksen sotkemista. */
    if (req.method === "POST" && url.pathname === "/joulu") {
      if (!origin) return vastaus('{"virhe":"ei sallittu"}', 403, origin);
      const teksti = await req.text();
      if (teksti.length > 2000) return vastaus('{"virhe":"liian iso"}', 413, origin);
      let k;
      try { k = JSON.parse(teksti); } catch { return vastaus('{"virhe":"ei JSONia"}', 400, origin); }
      const tulokset = jouluTulokset(k);
      if (!tulokset) return vastaus('{"virhe":"kelpaamaton tulos"}', 400, origin);
      const vuosi = origin === TESTISIVU ? JOULU_TESTI : JOULU_VUOSI;

      const vanha = await env.DB.prepare(
        "SELECT summa, luukut FROM joulu_pelaaja WHERE vuosi = ?1 AND pelaaja = ?2")
        .bind(vuosi, k.pelaaja).first();
      let summa = vanha ? vanha.summa : 0;
      let luukut = vanha ? vanha.luukut : 0;
      for (const r of tulokset) {
        const bitti = 1 << (r.l - 1);
        if (luukut & bitti) continue;
        luukut |= bitti;
        summa += r.p;
      }
      if (vanha && luukut === vanha.luukut) return vastaus(JSON.stringify({ ok: true, summa }), 200, origin);

      const lauseet = [env.DB.prepare(`
        INSERT INTO joulu_pelaaja (vuosi, pelaaja, summa, luukut, aika) VALUES (?1, ?2, ?3, ?4, ?5)
        ON CONFLICT(vuosi, pelaaja) DO UPDATE SET
          summa = excluded.summa, luukut = excluded.luukut, aika = excluded.aika`)
        .bind(vuosi, k.pelaaja, summa, luukut, Date.now())];
      const uusiKori = Math.floor(summa / JOULU_KORI);
      const vanhaKori = vanha ? Math.floor(vanha.summa / JOULU_KORI) : null;
      if (vanhaKori !== uusiKori) {
        if (vanhaKori !== null) {
          lauseet.push(env.DB.prepare(
            "UPDATE joulu_kori SET n = n - 1 WHERE vuosi = ?1 AND kori = ?2 AND n > 0").bind(vuosi, vanhaKori));
        }
        lauseet.push(env.DB.prepare(`
          INSERT INTO joulu_kori (vuosi, kori, n) VALUES (?1, ?2, 1)
          ON CONFLICT(vuosi, kori) DO UPDATE SET n = joulu_kori.n + 1`).bind(vuosi, uusiKori));
      }
      await env.DB.batch(lauseet);
      return vastaus(JSON.stringify({ ok: true, summa }), 200, origin);
    }

    /* Pistejakauma: montako pelaajaa kullakin sadan pisteen välillä. Sama
     * kaikille, joten se on reunavälimuistissa minuutin ja D1:tä luetaan
     * kerran minuutissa eikä kerran pelaajaa kohti. Peli laskee oman
     * sijoituksensa tästä ja omista pisteistään. */
    if (req.method === "GET" && url.pathname === "/joulu") {
      const vuosi = origin === TESTISIVU ? JOULU_TESTI : JOULU_VUOSI;
      const avain = new Request(url.origin + "/joulu?v=" + vuosi + "&o=" + encodeURIComponent(origin || "-"));
      const valimuisti = caches.default;
      const osuma = await valimuisti.match(avain);
      if (osuma) return osuma;
      const { results } = await env.DB.prepare(
        "SELECT kori, n FROM joulu_kori WHERE vuosi = ?1 AND n > 0").bind(vuosi).all();
      const k = (results || []).map((r) => [r.kori, r.n]);
      const vast = vastaus(JSON.stringify({
        koko: JOULU_KORI, n: k.reduce((s, r) => s + r[1], 0), k,
      }), 200, origin);
      vast.headers.set("cache-control", "public, max-age=60");
      ctx.waitUntil(valimuisti.put(avain, vast.clone()));
      return vast;
    }

    /* Harvinaisin: päivän kysymykset. Vain tekstit, ei vastauksia, ja vain
     * eilisestä huomiseen, jotta tulevia kysymyksiä ei näe etukäteen. */
    if (req.method === "GET" && url.pathname === "/harvinainen/paiva") {
      const p = url.searchParams.get("p");
      if (!harvPaivaOk(p, origin)) return vastaus('{"virhe":"kelpaamaton päivä"}', 400, origin);
      const kysymykset = (await harvPaivan(env, p)).map((k) => ({ id: k.id, k: k.k }));
      const vast = vastaus(JSON.stringify({ kysymykset }), 200, origin);
      // Testisivulla pankki vaihtuu usein, joten siellä ei välimuistia.
      vast.headers.set("cache-control", origin === TESTISIVU ? "no-store" : "public, max-age=600");
      return vast;
    }

    /* Levyjahdin vapaa peli: seitsemän arvottua kysymystä. { n: [nähtyjen
     * tunnisteet] }, jotta sama kysymys ei toistu. Päivän pelin lähiviikkojen
     * kysymykset eivät ole mukana. */
    if (req.method === "POST" && url.pathname === "/harvinainen/vapaa") {
      if (!origin) return vastaus('{"virhe":"ei sallittu"}', 403, origin);
      const teksti = await req.text();
      if (teksti.length > 60000) return vastaus('{"virhe":"liian iso"}', 413, origin);
      let k;
      try { k = JSON.parse(teksti); } catch { return vastaus('{"virhe":"ei JSONia"}', 400, origin); }
      const nahdyt = new Set(k && Array.isArray(k.n) ? k.n.filter((x) => typeof x === "string") : []);
      const { kierros, alusta } = H.arvoKierros(await harvVapaat(env, H.VARAUS_PV), nahdyt);
      return vastaus(JSON.stringify({ kysymykset: kierros.map((x) => ({ id: x.id, k: x.k })), alusta }), 200, origin);
    }

    /* Harvinaisin: vastauksen tarkistus. { p, k, t, v, e }. Jos teksti
     * tunnistui vain kirjoitusvirheen tai nimen osan perusteella, palautetaan
     * ensin ehdotus eikä mitään tallenneta; pelaaja vahvistaa sen (v: 1) tai
     * hylkää, jolloin samaa ei enää ehdoteta (e: 1). Hyväksytty vastaus
     * vaikuttaa pisteisiin vasta seuraavasta päivästä alkaen, tunnistamaton teksti tallentuu ylläpitäjän
     * luettavaksi. Muiden vastauksia ei kerrota koskaan, ei edes kysymyksen
     * jälkeen: vain oma vastaus, sen osuus ja pisteet. */
    if (req.method === "POST" && url.pathname === "/harvinainen/vastaa") {
      if (!origin) return vastaus('{"virhe":"ei sallittu"}', 403, origin);
      const teksti = await req.text();
      if (teksti.length > 500) return vastaus('{"virhe":"liian iso"}', 413, origin);
      let k;
      try { k = JSON.parse(teksti); } catch { return vastaus('{"virhe":"ei JSONia"}', 400, origin); }
      const vapaa = Boolean(k) && k.p === "vapaa";
      if (!k || !(vapaa || harvPaivaOk(k.p, origin)) || typeof k.k !== "string") return vastaus('{"virhe":"kelpaamaton"}', 400, origin);
      const kysymys = (vapaa ? await harvVapaat(env, H.VARAUS_PV - 5) : await harvPaivan(env, k.p)).find((x) => x.id === k.k);
      if (!kysymys) return vastaus('{"virhe":"ei päivän kysymys"}', 400, origin);
      const avain = (origin === TESTISIVU ? "testi:" : "") + kysymys.id;
      const sana = harvinainenTeksti(k.t);
      if (!sana) return vastaus('{"virhe":"kelpaamaton"}', 400, origin);
      const norm = H.normalize(sana).replace(/^the /, "");
      const jaetut = await harvJaetut(env);
      const haePala = async (n) => {
        const tiedosto = n ? await harvTiedosto(env, H.listaTiedosto(kysymys.l, jaetut, n)) : null;
        return tiedosto && H.palanRivit(tiedosto, kysymys.l, jaetut, n);
      };
      const pala = await haePala(norm);
      const tapa = H.tunnistustapa(kysymys);
      const tutut = H.tuttujenTiedosto(kysymys.l, jaetut);
      let osuma = pala ? H.tunnista(pala, sana, kysymys.e, { ...tapa, tarkka: k.e === 1, jaettu: Boolean(tutut) }) : null;
      // Alkukirjaimet väärin ("mitallica"): haetaan listan tunnetuimmista.
      if (tutut && norm && k.e !== 1 && (!osuma || osuma.tapa !== "suora")) {
        osuma = H.tunnetumpi(osuma, await harvTiedosto(env, tutut), sana, kysymys.e, tapa);
      }
      // "lordi yhtye", "tuisku antti"
      if ((!osuma || !osuma.sopii) && k.e !== 1) {
        for (const toinen of H.toisinSanoin(sana, tapa)) {
          const p = await haePala(toinen), o = p && H.tunnista(p, toinen, kysymys.e, { ...tapa, jaettu: Boolean(tutut) });
          if (o && o.sopii && o.tapa === "suora") { osuma = o; break; }
        }
      }

      if (!osuma) {
        await env.DB.prepare(`
          INSERT INTO harv_tuntematon (kysymys, teksti, paiva, n) VALUES (?1, ?2, ?3, 1)
          ON CONFLICT(kysymys, teksti) DO UPDATE SET n = harv_tuntematon.n + 1, paiva = excluded.paiva`)
          .bind(avain, sana.toLowerCase(), vapaa ? new Date().toISOString().slice(0, 10) : k.p).run();
        // Ehdotus hylättiin ja sama teksti tuli uudestaan: pyydetään koko nimi.
        return vastaus(k.e === 1 ? '{"tila":"tarkenna"}' : '{"tila":"tuntematon"}', 200, origin);
      }
      if (osuma.tapa !== "suora" && osuma.sopii && k.v !== 1) {
        return vastaus(JSON.stringify({ tila: "ehdotus", nimi: osuma.rivi.nimi }), 200, origin);
      }
      if (!osuma.sopii) {
        return vastaus(JSON.stringify({ tila: "eisovi", nimi: osuma.rivi.nimi, syy: H.syy(osuma.rivi, kysymys.e) }), 200, origin);
      }
      // Vain aiempien päivien vastaukset: samasta vastauksesta saa koko päivän
      // samat pisteet, pelasi aamulla tai illalla.
      const tanaan = new Date().toLocaleDateString("sv-SE", { timeZone: "Europe/Helsinki" });
      const pvm = !vapaa && H.paivaKelpaa(k.p) ? k.p : tanaan;
      const m = (await env.DB.prepare(`
        SELECT vastaus, MAX(e) AS e, SUM(n) AS n FROM (
          SELECT vastaus, e, n FROM harv_vastaukset WHERE kysymys = ?1
          UNION ALL SELECT vastaus, e, n FROM harv_paiva WHERE kysymys = ?1 AND paiva < ?2
        ) GROUP BY vastaus`).bind(avain, pvm).all()).results || [];
      const h = H.harvinaisuus(kysymys, osuma.rivi.pop, osuma.rivi.id, m);
      await env.DB.prepare(`
        INSERT INTO harv_paiva (kysymys, paiva, vastaus, nimi, e, n) VALUES (?1, ?2, ?3, ?4, ?5, 1)
        ON CONFLICT(kysymys, paiva, vastaus) DO UPDATE SET n = harv_paiva.n + 1, e = excluded.e`)
        .bind(avain, pvm, osuma.rivi.id, osuma.rivi.nimi, h.e).run();
      return vastaus(JSON.stringify({
        tila: "ok", nimi: osuma.rivi.nimi, osuus: Math.round(h.osuus * 10000) / 10000, pisteet: H.pisteet(h),
      }), 200, origin);
    }

    /* Levyjahti: pelaaja ilmoittaa tulossivulla, että hylätty vastaus oli
     * oikein. { k, t }. Ilmoitus ei muuta pisteitä eikä hyväksy vastausta,
     * vaan jää ylläpitäjän luettavaksi. Vastaus on sama, oli kysymystä tai
     * ei, jotta tulevia kysymyksiä ei voi kokeilla tunnisteilla. */
    if (req.method === "POST" && url.pathname === "/harvinainen/ilmoita") {
      if (!origin) return vastaus('{"virhe":"ei sallittu"}', 403, origin);
      const teksti = await req.text();
      if (teksti.length > 500) return vastaus('{"virhe":"liian iso"}', 413, origin);
      let k;
      try { k = JSON.parse(teksti); } catch { return vastaus('{"virhe":"ei JSONia"}', 400, origin); }
      const sana = k ? harvinainenTeksti(k.t) : "";
      if (!sana || typeof k.k !== "string") return vastaus('{"virhe":"kelpaamaton"}', 400, origin);
      if ((await harvTiedosto(env, "kysymykset.json")).kysymykset.some((x) => x.id === k.k)) {
        await env.DB.prepare(`
          INSERT INTO harv_ilmoitus (kysymys, teksti, paiva, n) VALUES (?1, ?2, ?3, 1)
          ON CONFLICT(kysymys, teksti) DO UPDATE SET n = harv_ilmoitus.n + 1, paiva = excluded.paiva`)
          .bind((origin === TESTISIVU ? "testi:" : "") + k.k, sana.toLowerCase(), new Date().toISOString().slice(0, 10)).run();
      }
      return vastaus('{"tila":"ok"}', 200, origin);
    }

    /* Palaute ja biisitoiveet. { t: viesti, l: lähde, v: versio ja laite }.
     * Osoite on julkinen, joten viestin pituus ja päivän viestien määrä on
     * rajattu. IP-osoitetta ei tallenneta. */
    if (req.method === "POST" && url.pathname === "/palaute") {
      if (!origin) return vastaus('{"virhe":"ei sallittu"}', 403, origin);
      const runko = await req.text();
      if (runko.length > 9000) return vastaus('{"virhe":"liian iso"}', 413, origin);
      let k;
      try { k = JSON.parse(runko); } catch { return vastaus('{"virhe":"ei JSONia"}', 400, origin); }
      const viesti = k && typeof k.t === "string" ? k.t.trim() : "";
      if (!viesti || viesti.length > PALAUTE_PITUUS) return vastaus('{"virhe":"kelpaamaton"}', 400, origin);
      const paiva = new Date().toISOString().slice(0, 10);
      const { n } = await env.DB.prepare("SELECT COUNT(*) AS n FROM palaute WHERE paiva = ?1").bind(paiva).first();
      if (n >= PALAUTE_PAIVASSA) return vastaus('{"virhe":"liian monta viestiä"}', 429, origin);
      await env.DB.prepare("INSERT INTO palaute (paiva, lahde, laite, teksti) VALUES (?1, ?2, ?3, ?4)")
        .bind(paiva, (origin === TESTISIVU ? "testi:" : "") + (["joulu", "levyjahti"].includes(k.l) ? k.l : "valikko"),
          typeof k.v === "string" ? k.v.slice(0, 80) : "", viesti).run();
      return vastaus('{"tila":"ok"}', 200, origin);
    }

    /* Harvinaisin: päivän tulosten jakauma, jotta pelaaja näkee, miten
     * pärjäsi muihin verrattuna. Kymmenen pisteen korit, ei pelaajarivejä.
     * POST { p, pisteet } lisää oman tuloksen ja palauttaa jakauman, GET
     * pelkän jakauman. */
    if (url.pathname === "/harvinainen/tulos" && (req.method === "GET" || req.method === "POST")) {
      let p = url.searchParams.get("p");
      let pisteet = null;
      if (req.method === "POST") {
        if (!origin) return vastaus('{"virhe":"ei sallittu"}', 403, origin);
        const teksti = await req.text();
        if (teksti.length > 200) return vastaus('{"virhe":"liian iso"}', 413, origin);
        let k;
        try { k = JSON.parse(teksti); } catch { return vastaus('{"virhe":"ei JSONia"}', 400, origin); }
        p = k && k.p;
        pisteet = k && k.pisteet;
        if (!Number.isInteger(pisteet) || pisteet < 0 || pisteet > H.PAIVASSA * 100) {
          return vastaus('{"virhe":"kelpaamaton"}', 400, origin);
        }
      }
      if (!harvPaivaOk(p, origin)) return vastaus('{"virhe":"kelpaamaton päivä"}', 400, origin);
      const avain = (origin === TESTISIVU ? "testi:" : "") + p;
      if (pisteet !== null) {
        await env.DB.prepare(`
          INSERT INTO harv_tulos (paiva, kori, n) VALUES (?1, ?2, 1)
          ON CONFLICT(paiva, kori) DO UPDATE SET n = harv_tulos.n + 1`).bind(avain, H.kori(pisteet)).run();
      }
      const { results } = await env.DB.prepare(
        "SELECT kori, n FROM harv_tulos WHERE paiva = ?1 ORDER BY kori").bind(avain).all();
      const k = (results || []).map((r) => [r.kori, r.n]);
      return vastaus(JSON.stringify({ k, n: k.reduce((a, r) => a + r[1], 0) }), 200, origin);
    }

    if (req.method === "GET" && url.pathname === "/haaste") {
      const koodi = url.searchParams.get("k") || "";
      const pelaaja = url.searchParams.get("p") || "";
      if (!/^[0-9a-z]{1,8}-[0-9a-z]{1,2}-[0-9a-z]{1,4}(-[0-9]{1,2}(-[0-9a-z]{1,2})?)?$/.test(koodi)) {
        return vastaus('{"virhe":"kelpaamaton koodi"}', 400, origin);
      }
      return vastaus(JSON.stringify(await haasteTaulu(env, koodi, pelaaja)), 200, origin);
    }

    if (req.method === "POST" && url.pathname === "/artisti") {
      const teksti = await req.text();
      if (teksti.length > 200) return vastaus('{"virhe":"liian iso"}', 413, origin);
      let k;
      try { k = JSON.parse(teksti); } catch { return vastaus('{"virhe":"ei JSONia"}', 400, origin); }
      if (!artistiKelpaa(k)) return vastaus('{"virhe":"kelpaamaton tulos"}', 400, origin);

      /* Sarakkeen nimi rakennetaan vasta tarkistuksen jälkeen ja vain
       * luvusta joka on todistetusti 0..ARVAUKSIA_MAX, joten SQL:ään ei
       * pääse mitään
       * pelaajan syöttämää. */
      const sarake = k.arvauksia === 0 ? "epa" : "g" + k.arvauksia;
      const SARAKKEET = "n, g1,g2,g3,g4,g5,g6,g7, epa";
      const UPSERT = `
        INSERT INTO paiva_artisti (paiva, n, ${sarake}) VALUES (?1, 1, 1)
        ON CONFLICT(paiva) DO UPDATE SET
          n = paiva_artisti.n + 1,
          ${sarake} = paiva_artisti.${sarake} + 1`;

      /* Sama varapolku kuin /paiva-reitillä: jos RETURNING ei toimi, ei
       * koko tallennus saa kaatua. */
      let rivi;
      try {
        rivi = await env.DB.prepare(UPSERT + `\n RETURNING ${SARAKKEET}`)
          .bind(k.paiva).first();
      } catch {
        rivi = null;
      }
      if (!rivi) {
        await env.DB.prepare(UPSERT).bind(k.paiva).run();
        rivi = await env.DB.prepare(
          `SELECT ${SARAKKEET} FROM paiva_artisti WHERE paiva = ?1`).bind(k.paiva).first();
      }
      if (!rivi) return vastaus('{"ok":true}', 200, origin);

      return vastaus(JSON.stringify({
        ok: true,
        sija: rivi.n,
        n: rivi.n,
        g: Array.from({ length: ARVAUKSIA_MAX }, (_, i) => rivi["g" + (i + 1)]),
        epa: rivi.epa,
      }), 200, origin);
    }

    /* ---- Päivän artistin koosteen luku ----
     *
     * Palauttaa raa'at luvut ja peli laskee niistä keskiarvon ja
     * ratkaisuprosentin. Sama periaate kuin /paiva-reitillä: kun palvelin
     * ei päätä esitystapaa, sitä voi muuttaa julkaisematta Workeria. */
    if (req.method === "GET" && url.pathname === "/artisti") {
      const p = url.searchParams.get("p") || "";
      if (!/^\d{4}-\d{2}-\d{2}$/.test(p)) {
        return vastaus('{"virhe":"kelpaamaton päivä"}', 400, origin);
      }

      const avain = new Request(url.origin + "/artisti?p=" + p
        + "&o=" + encodeURIComponent(origin || "-"));
      const valimuisti = caches.default;
      const osuma = await valimuisti.match(avain);
      if (osuma) return osuma;

      const rivi = await env.DB.prepare(
        `SELECT n, g1,g2,g3,g4,g5,g6,g7, epa FROM paiva_artisti WHERE paiva = ?1`
      ).bind(p).first();

      const ulos = rivi
        ? { n: rivi.n, g: Array.from({ length: ARVAUKSIA_MAX }, (_, i) => rivi["g" + (i + 1)]),
            epa: rivi.epa }
        : { n: 0, g: Array(ARVAUKSIA_MAX).fill(0), epa: 0 };

      const vast = vastaus(JSON.stringify(ulos), 200, origin);
      // Minuutti, samasta syystä kuin /paiva: kuluvan päivän luku kasvaa
      // koko ajan, eikä pelaajan oma tulos saa ehtiä omaan vertailuunsa.
      vast.headers.set("cache-control", "public, max-age=60");
      ctx.waitUntil(valimuisti.put(avain, vast.clone()));
      return vast;
    }

    // ---- Arvioiden vastaanotto ----
    if (req.method === "POST" && url.pathname === "/arvio") {
      const teksti = await req.text();
      if (teksti.length > 1000) return vastaus('{"virhe":"liian iso"}', 413, origin);
      let k;
      try { k = JSON.parse(teksti); } catch { return vastaus('{"virhe":"ei JSONia"}', 400, origin); }
      if (!arvioKelpaa(k)) return vastaus('{"virhe":"kelpaamaton arvio"}', 400, origin);

      /* Sarake valitaan arvion mukaan. Nimi rakennetaan vasta tarkistuksen
       * jälkeen ja vain sallituista arvoista, joten SQL:ään ei pääse mitään
       * pelaajan syöttämää. */
      const sarake = "arvio" + k.arvio;
      await env.DB.prepare(`
        INSERT INTO biisi (id, taso, ${sarake}) VALUES (?1, ?2, 1)
        ON CONFLICT(id) DO UPDATE SET
          taso = excluded.taso,
          ${sarake} = biisi.${sarake} + 1
      `).bind(k.id, k.taso).run();
      return vastaus('{"ok":true}', 200, origin);
    }

    // ---- Koosteen luku ----
    if (req.method === "GET" && url.pathname === "/tilastot") {
      if (!env.AVAIN || url.searchParams.get("avain") !== env.AVAIN) {
        return vastaus('{"virhe":"väärä avain"}', 403, null);
      }
      const { results } = await env.DB.prepare(
        "SELECT id, taso, kierroksia, osumia, a0, a1, a2, a3, a4, " +
        "arvio1, arvio2, arvio3, arvio4, arvio5 FROM biisi ORDER BY kierroksia DESC"
      ).all();

      if (url.searchParams.get("muoto") === "json") {
        return vastaus(JSON.stringify(results), 200, null);
      }
      const sarakkeet = ["id", "taso", "kierroksia", "osumia", "a0", "a1", "a2", "a3", "a4",
        "arvio1", "arvio2", "arvio3", "arvio4", "arvio5"];
      const rivit = [sarakkeet.join(",")];
      for (const r of results) rivit.push(sarakkeet.map((c) => r[c]).join(","));
      return vastaus(rivit.join("\n"), 200, null, "text/csv");
    }

    return vastaus('{"virhe":"ei löydy"}', 404, origin);
  },

  /* Kerran vuorokaudessa (wrangler.toml, [triggers]). Joulukalenterin
   * pelaajarivit poistetaan, kun kalenteri on ollut kiinni kaksi kuukautta,
   * kuten tietosuojaselosteessa luvataan. */
  async scheduled(event, env) {
    // Harvinaisimman tunnistamattomat vastaukset pois kuukauden jälkeen.
    const raja = new Date(Date.now() - HARV_SAILYTYS_PV * 86400000).toISOString().slice(0, 10);
    // Vanhat päivät yhteismääriin. Vanhin päivä, jota voi vielä pelata, on
    // kahden päivän takaa, joten siirto ei muuta kenenkään pisteitä.
    const siirto = new Date(Date.now() - 2 * 86400000).toISOString().slice(0, 10);
    await env.DB.batch([
      env.DB.prepare(`
        INSERT INTO harv_vastaukset (kysymys, vastaus, nimi, e, n)
        SELECT kysymys, vastaus, MAX(nimi), MAX(e), SUM(n) FROM harv_paiva WHERE paiva < ?1 GROUP BY kysymys, vastaus
        ON CONFLICT(kysymys, vastaus) DO UPDATE SET n = harv_vastaukset.n + excluded.n, e = excluded.e`).bind(siirto),
      env.DB.prepare("DELETE FROM harv_paiva WHERE paiva < ?1").bind(siirto),
      env.DB.prepare("DELETE FROM harv_tuntematon WHERE paiva < ?1").bind(raja),
      env.DB.prepare("DELETE FROM harv_ilmoitus WHERE paiva < ?1")
        .bind(new Date(Date.now() - 90 * 86400000).toISOString().slice(0, 10)),
      env.DB.prepare("DELETE FROM harv_tulos WHERE substr(paiva, -10) < ?1").bind(raja),
      env.DB.prepare("DELETE FROM palaute WHERE paiva < ?1")
        .bind(new Date(Date.now() - 365 * 86400000).toISOString().slice(0, 10)),
    ]);
    if (Date.now() < JOULU_POISTO) return;
    await env.DB.batch([
      env.DB.prepare("DELETE FROM joulu_pelaaja WHERE vuosi IN (?1, ?2)").bind(JOULU_VUOSI, JOULU_TESTI),
      env.DB.prepare("DELETE FROM joulu_kori WHERE vuosi IN (?1, ?2)").bind(JOULU_VUOSI, JOULU_TESTI),
    ]);
  },
};
