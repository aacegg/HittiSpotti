# HittiSpotti

Musiikkivisa suomalaisilla biiseillä, sekä suomen- että englanninkielisillä. Kuulet kappaleesta ensin vain **0,1 sekuntia** ja yrität tunnistaa sen. Jokainen väärä arvaus tai ohitus pidentää pätkää (0,1 s → 0,5 s → 2 s → 8 s → 15 s), mutta vie pisteitä.

Peli on puhdas selainsovellus: ei build-vaihetta, ei palvelinta, ei riippuvuuksia. Musiikkipätkät ovat Applen julkisia 30 sekunnin esikuunteluja.

## Pelimuodot

| Muoto | Kuvaus |
| --- | --- |
| **Päivän biisit** | Sama viisi biisiä kaikille pelaajille saman päivän aikana, yksi jokaiselta vaikeustasolta. Biisien välillä voi liikkua vapaasti ja palata kesken jääneeseen. Maksimi 6 000 pistettä. Tuloksen voi kopioida ja jakaa kavereille. |
| **Vapaa peli** | Loputtomasti kierroksia. Kiertää oletuksena kaikki tasot, mutta yhden tason voi lukita tasoriviltä ja purkaa lukituksen napauttamalla samaa tasoa uudelleen. |

Pisteet askeleittain: **1 200 · 975 · 750 · 525 · 300**. Jos 15 sekunnin jälkeenkään ei nappaa, kierroksesta saa nolla.

Tulokset ja tilastot tallentuvat vain omaan selaimeen (localStorage).

## Käyttöliittymä

Sivu avautuu suoraan päivän peliin. Vasemman yläkulman valikosta vaihdetaan vapaaseen peliin ja avataan tilastot ja ohjeet. Soittimen yläpuolella on tasorivi: päivän pelissä sillä siirrytään viisikon biisien välillä, vapaassa pelissä sillä vaihdetaan vaikeustasoa. Ulkoasu on tarkoituksella riisuttu: tumma tausta, yksi korostusväri ja ei liukuvärejä eikä varjoja.

## Mistä pätkä alkaa

Pätkä alkaa esikuuntelun alusta. Peli etsii puretusta äänestä ensimmäisen kohdan, jossa ääntä oikeasti kuuluu, joten mahdollinen hiljaisuus ohitetaan. Aloituskohta lasketaan kerran biisiä kohti, joten kaikki viisi askelta alkavat samasta kohdasta ja pidempi pätkä on aina sama kuin lyhyempi, vain jatkettuna.

Esikuuntelu ei kuitenkaan ole kappaleen alusta. Mittasin kahdentoista biisin iTunes-esikuuntelut: jokaisessa ääni on jo ensimmäisen 50 millisekunnin aikana muutaman desibelin päässä kappaleen mediaanitasosta, eikä yhdessäkään ole introa tai häivytystä. Apple leikkaa esikuuntelun keskeltä kappaletta, tyypillisesti kertosäkeen kohdalta, eikä rajapinnassa ole parametria aloituskohdan siirtämiseen. Spotify on poistanut esikuuntelut uusilta sovelluksilta.

**Deezer tarkistettu erikseen, ja se käyttäytyy samoin.** Tämä kappale luki ennen pelkkänä sivulauseena ("sama koskee Deezeriä") ilman mittausta, ja juuri siksi asiaa lähdettiin tutkimaan uudelleen. Nyt se on mitattu, joten sitä ei tarvitse tutkia kolmatta kertaa.

Deezerin esikuuntelu on 30 sekuntia ja kattavuus on hyvä: 70 satunnaisesta katalogin arvattavasta biisistä 80 prosenttia löytyi. Alkukohta on silti sama kuin Applella. **Deezer häivyttää jokaisen pätkän alun**, mikä saa amplitudimittauksen näyttämään intron kaltaiselta, ja tähän ansaan meni ensimmäinen kymmenen biisin mittaus. Ratkaiseva ero on se, kuinka nopeasti taso palaa: 56 biisin otoksessa 47 alkoi yli 6 dB mediaanin alapuolelta, mutta niistä 43 oli täydessä voimassa jo 300 millisekunnin kohdalla. Vain 3 biisiä 56:sta oli sekunnin kohdalla vielä hiljaa.

Mittaus ei erota introa hiljaisesta kohdasta keskellä kappaletta, joten lopputulos varmistettiin kuuntelemalla: kymmenen tunnetun suomalaisen biisin Apple- ja Deezer-pätkät vierekkäin, ja molemmat tulevat keskeltä kappaletta.

Oikea kappaleen alku vaatisi siis toisen äänilähteen, esimerkiksi YouTube-soittimen tai itse isännöidyt näytteet. Molemmissa on hintansa: YouTuben kautta lyhin luotettava pätkä on noin sekunti, mikä murtaisi pelin 0,1 sekunnin idean, ja omien näytteiden julkaisu vaatii oikeudet musiikkiin.

Pelaajat kysyvät tätä toistuvasti, joten vastaus on myös pelin UKK:ssa omana kohtanaan.

## Pelaaminen paikallisesti

Selain ei anna sivun lukea katalogitiedostoja suoraan levyltä, joten käynnistä kevyt paikallinen palvelin projektin juuressa:

```bash
python3 -m http.server 8000
```

Avaa sitten <http://localhost:8000>. Mikä tahansa muu staattinen palvelin (esim. `npx serve`) käy yhtä hyvin.

## Toisen päivän artistin pelaaminen

Päivän artistin voi pelata vain kerran, joten kehittäjä ei pääse
kokeilemaan peliä uudestaan ennen seuraavaa vuorokautta. Osoiteriviltä
voi avata jonkin muun päivän:

    ?artisti=2026-12-24     tietty päivä
    ?artisti=satunnainen    satunnainen päivä kierron sisältä

Esimerkiksi
<https://hittispotti-testi.hittispotti.workers.dev/?artisti=satunnainen>.

**Ei toimi tuotannossa.** Siellä se olisi tapa kurkata tulevat päivät
etukäteen, ja koko pelin idea on että kaikilla on sama artisti samana
päivänä. Ohitus on sallittu vain kun isäntä ei ole `hittispotti.fi`
eikä sen aliverkkotunnus, ja `testit/artistipakka.mjs` vartioi sitä.

Tulos tallentuu sen päivän avaimelle jota pelataan, joten oikean päivän
tulos säilyy koskemattomana. Tilastoihin testipäivä kyllä kirjautuu,
mutta testisivulla tilastot ovat selaimen omat eivätkä mene minnekään.

## Paikallinen kehitys ei kirjoita tilastoihin

`app.js` osoittaa tuotannon tilastopalvelimeen myös localhostissa.
Testisivulta osoite riisutaan julkaisussa, mutta paikallisella
palvelimella tiedosto on sellaisenaan, joten jokainen läpipeluu
kehityksessä kirjaisi rivin oikeisiin lukuihin. Ne luvut ovat se
aineisto josta biisien vaikeustasot johdetaan, eli kehityspelaaminen
vääristäisi peliä.

Siksi `saaLahettaa()` vaatii kolme asiaa: palvelimen osoite on
olemassa, isäntä ei ole localhost, 127.0.0.1, [::1] tai `file:`, ja
pelaaja on antanut luvan. Kaikki kuusi palvelinkutsua kulkevat sen
läpi.

`dataLupa()` pysyi erillään, koska se on pelaajan oma valinta ja näkyy
asetusruudun valintana: se ei saa näyttää pois päältä olevalta vain
siksi että kehitetään paikallisesti.

`const PALVELIN = "...";` on pidettävä yhtenä merkkijonovakiona.
Testisivun työnkulku korvaa sen tyhjällä ja vaatii osuman tasan kerran,
joten ehtolauseeksi muutettuna testisivun julkaisu kaatuisi.
`testit/palvelinsuoja.mjs` vartioi sekä muotoa että sitä ettei suoja
estä lähetystä tuotannossa: liikaa estävä suoja on yhtä paha kuin
puuttuva, ja se vika näkyisi vasta siinä että tilastot lakkaavat
karttumasta.

## Testisivu

<https://hittispotti-testi.hittispotti.workers.dev>

Kehityshaaran oma osoite. `claude/`-alkuiseen haaraan työntäminen ajaa
`.github/workflows/testisivu.yml`:n, joka julkaisee haaran erilliseen
Workeriin `hittispotti-testi`. Tuotantoon se ei voi koskea: liipaisin on
rajattu `claude/`-haaroihin, `julkaise.yml` ajetaan vain mainista, ja
Workerin nimi tarkistetaan vielä ennen julkaisua.

Testisivu on irti oikeista luvuista. Julkaistavasta kopiosta riisutaan
kävijälaskuri ja tilastopalvelimen osoite (`PALVELIN = ""`), joten
testiklikkailu ei näy GoatCounterissa eikä testipelaaminen mene siihen
pelidataan josta vaikeustasot johdetaan. Samasta syystä testisivu ei ota
yhteyttä palvelimen päätepisteisiin lainkaan, eli ArtistiSpottia voi
kokeilla siellä ennen kuin `paiva_artisti`-taulun migraatio on ajettu.
Hakukoneilta sivu on suljettu `_headers`- ja `robots.txt`-tiedostoilla.

Välimuistista ei tarvitse huolehtia: jokainen ajo saa oman
versioleimansa commitista (esim. `v=121tccc3dd1`), joten service worker
ei tarjoile edellisen ajon tiedostoja.

## Julkaisu GitHub Pagesiin

1. Avaa repon **Settings → Pages**.
2. Valitse *Build and deployment* → *Source*: **Deploy from a branch**.
3. Valitse haara **`main`** ja kansio **/ (root)**, tallenna.

Muutaman minuutin päästä peli löytyy osoitteesta `https://<käyttäjä>.github.io/<repon-nimi>/`.
Tässä projektissa osoite on **hittispotti.fi** (`CNAME`-tiedosto).

### Kolme haaraa, kolme tarkoitusta

Aiemmin Pages julkaisi suoraan kehityshaaraa, jolloin **jokainen työntö oli
julkaisu**: keskeneräinen muutos näkyi pelaajille minuutissa eikä välissä ollut
mitään. Nyt ketju on:

| Vaihe | Missä | Kuka näkee |
| --- | --- | --- |
| Kehitys | `claude/...`-kehityshaara | ei kukaan |
| Esikatselu | repo `hittispotti-testi` | vain osoitteen tietävä |
| Julkaisu | `main` | kaikki, osoitteessa hittispotti.fi |

Esikatselu rakennetaan komennolla `python3 scripts/tee_esikatselu.py --kohde
<polku>`. Se ei ole kopio vaan muunnos: `CNAME` poistetaan (kaksi sivustoa
samalla osoitteella kaataisi oikean sivun) ja tilastopalvelimen osoite
tyhjennetään (testiklikkailu vääristäisi vaikeustasojen kalibrointia).

Julkaisu on kehityshaaran yhdistäminen `main`-haaraan:

    git checkout main
    git merge claude/<kehityshaara>
    git push origin main

**Älä siis työnnä kehityshaaraa siinä uskossa että se julkaisee.** Se ei enää
julkaise, ja se on tarkoitus.

## Biisikatalogi

Kaikki biisit ovat tiedostossa [`songs.json`](songs.json). Yksi biisi näyttää tältä:

```json
{
  "artist": "Haloo Helsinki!",
  "title": "Beibi",
  "year": 2014,
  "tier": 1,
  "id": 968108641,
  "preview": "https://audio-ssl.itunes.apple.com/…/mzaf_….m4a",
  "art": "https://…/300x300bb.jpg",
  "itunes": "Haloo Helsinki! – Beibi (2014)"
}
```

- `tier` on vaikeustaso 1–5, joka näkyy pelissä nimillä **1** Helppo, **2** Keskitaso, **3** Vaikea, **4** Mestari ja **5** Mahdoton. Ykkönen on biisi, jonka kaikki tuntevat, vitonen harvinaisempi helmi. Päivän biisit -pelissä arvotaan yksi biisi jokaiselta tasolta, ja ne soitetaan järjestyksessä helpoimmasta vaikeimpaan.
- `id`, `preview`, `art` ja `itunes` tulevat iTunesista. Niitä ei tarvitse kirjoittaa käsin.

### Mitä peli oikeasti lataa

`songs.json` on ylläpidon lähdetiedosto eikä peli lue sitä. Se on suljettu pois julkaistavalta sivustolta (`_config.yml`), koska sitä ei tarvita siellä. Pelin lataamat tiedostot rakennetaan siitä:

```bash
python3 scripts/tee_aanet.py
```

| Tiedosto | Sisältö | Koko | Milloin haetaan |
| --- | --- | --- | --- |
| `katalogi.json` | artisti, nimi, vuosi, taso, tunniste | 206 kt (pakattuna 53 kt) | heti sivun avautuessa |
| `aanet/00.json` … `63.json` | esikuunteluosoite ja kansikuva, avaimena tunniste | 7 kt kukin (pakattuna 2 kt) | vasta kun tiedetään mitkä biisit ovat vuorossa |

Ennen tätä jakoa peli latasi koko `songs.json`-tiedoston, 1 047 kt eli pakattuna 249 kt, ennen kuin sivu edes aukesi. Siitä 77 % oli esikuunteluosoitteita ja kansikuvia, joita tarvitaan kerrallaan viisi biisiä. Nyt päivän sarja lataa 53 kt + enintään viisi palaa eli noin 69 kt: **73 % vähemmän.**

Palat on jaettu tunnisteen jäännöksen mukaan (`id % 64`). Jako on mielivaltainen ja juuri siksi oikea: se ei kerro biisistä mitään, joten palan sisällöstä ei voi päätellä kumpi sen biiseistä on tänään vuorossa. Täytebiisit (`peli: false`) eivät saa palaa lainkaan, koska ne eivät koskaan tule arvattavaksi.

Tämä on latausaikaa koskeva muutos, ei suojaus. `katalogi.json` kertoo yhä koko biisilistan, ja päivän arvonta lasketaan siitä selaimessa, joten kuka tahansa voi laskea saman. Repo on julkinen, joten `songs.json` on luettavissa GitHubista vaikka sivusto ei sitä tarjoakaan.

### Uusien biisien lisääminen

1. Lisää `songs.json`-tiedostoon rivi, jossa on vain `artist`, `title`, `year` ja `tier`.
2. Aja hakuskripti, joka täydentää puuttuvat esikuuntelut:

   ```bash
   python3 scripts/resolve_songs.py
   ```

   Skripti käyttää vain Pythonin vakiokirjastoa. Se ohittaa biisit, joilla on jo esikuuntelu, ja listaa lopuksi ne, joille ei löytynyt osumaa iTunesin Suomen katalogista. Lipulla `--all` kaikki haetaan uudestaan.
3. Tarkista `itunes`-kentästä, että osuma on oikea kappale (ei live- tai karaokeversio). Korjaa tarvittaessa artistin tai biisin nimeä ja aja skripti uudelleen.
4. Rakenna julkaistavat tiedostot ja kasvata `app.js`:n `KATALOGI_K`-numeroa:

   ```bash
   python3 scripts/tee_aanet.py
   ```

   Sama numero versioi sekä katalogin että palat, joten vanha versio ei jää välimuistiin. Ilman sitä osa pelaajista saisi eri päivän biisit kuin muut.

### Vapaan pelin Hitit

Vapaan pelin Hitit-valinta soittaa vuosikymmenen tunnetuimpia biisejä:
jokaisen vapaan pelin kauden nopeimmin tunnistettu neljännes pelaajien
tilastoista (vähintään 40 kierrosta). Merkintä on `songs.json`:ssa ja
katalogissa kenttänä `"h": 1`, eikä se vaikuta päivän biiseihin
(`testit/hitit.mjs`). Päivitä merkinnät, kun tilastoja on kertynyt tai
katalogi on muuttunut:

```bash
python3 scripts/tee_hitit.py      # --kuiva näyttää määrät kirjoittamatta
python3 scripts/tee_aanet.py
```

ja kasvata `KATALOGI_K`. Hitit sulkee tyylilajit pois ja päinvastoin, ja
vuosikymmenet toimivat molempien kanssa. Idea tuli pelaajalta 19.12.2026.

Jos jokin esikuuntelun URL vanhenee, peli hakee sen pelin aikana automaattisesti uudestaan `id`-kentän avulla. Sama varareitti hoitaa senkin, jos äänipalan haku epäonnistuu.

## Muutosten julkaisu

GitHub Pages käskee selainta pitämään tiedostot välimuistissa kymmenen minuuttia. Siksi `index.html` viittaa tyyleihin ja koodiin versionumerolla (`style.css?v=2`, `app.js?v=2`). **Kasvata numeroa aina kun muutat `style.css`- tai `app.js`-tiedostoa**, niin selaimet hakevat uuden version heti.

Numero on kolmessa tiedostossa: `index.html`, `sw.js` (myös `VERSIO`) ja `haaste/index.html`. Viimeinen on kaverihaasteen kutsusivu, jossa numero on esikatselukuvan osoitteessa. Sen unohtaminen ei riko peliä, mutta chatit näyttävät silloin vanhaa kutsukuvaa. Kuvat `jakokuva.jpg` ja `haastekuva.jpg` piirretään uusiksi komennolla `node scripts/tee_jakokuva.js`, ja se kannattaa ajaa aina kun katalogi muuttuu, koska jakokuvassa lukee biisimäärä.

## Arkisto ja tekstisivut

Pelin ulkopuoliset sivut ovat tavallista HTML:ää ilman JavaScriptiä:
`tietoa.html`, `ohjeet.html`, `tietosuoja.html` ja `yhteystiedot.html`,
tyylit `sivut.css`:ssä. Ne näkyvät osoitteissa ilman päätettä
(hittispotti.fi/ohjeet) ja ovat sivukartassa. Ne tehtiin AdSensen
"vähäarvoinen sisältö" -hylkäyksen takia: peli syntyy JavaScriptillä, joten
hakukone ja tarkastaja eivät nähneet sivulla juuri mitään luettavaa.

`arkisto.html` kootaan julkaisussa eikä sitä ole gitissä:

    node scripts/arkisto.mjs sivu dist

Menneiden päivien biisit ovat `arkisto.json`:ssa sellaisina kuin ne
pelattiin. Ne on kiinnitettävä, koska päivän biisit ovat pakan funktio ja
katalogin muutos vaihtaa myös menneet päivät. Kiinnityksen jälkeiset päivät
lasketaan nykyisellä koodilla, ja julkaisu kaatuu jos edellinen versio
laskisi ne eri tavalla. Tuotannon julkaisu ajetaan myös joka yö, jotta eilinen
päivä tulee arkistoon.

**Ennen jokaista julkaisua** kiinnitetään päivät tähän päivään asti
tuotannon koodilla ja tarkistetaan:

    git fetch origin main
    node scripts/arkisto.mjs kiinnita origin/main
    node scripts/arkisto.mjs karanteeni
    node testit/arkisto.mjs

Julkaisuputki (`.github/workflows/julkaise.yml`) ajaa saman testin ennen
julkaisua, ja hylkäys pysäyttää julkaisun. Testi hylkää myös, jos
kiinnitys ja karanteeni on jäänyt tekemättä, joten ne kuuluvat jokaiseen
mainiin vietävään muutokseen.

`karanteeni` kirjoittaa app.js:ään viimeisen puolen vuoden aikana pelatut
biisit (PELATUT_IDT). Ilman sitä katalogin muutos arpoo pakat uudelleen ja
jo pelattu biisi voi palata viikkojen päästä: ennen tätä niin kävi 12
kertaa 47 päivässä. Komento muuttaa app.js:ää, joten `?v=`-numero nousee.

`karanteeni` kiinnittää samalla julkaisupäivän biisit peliin
(KIINNITETTY_PAIVA ja KIINNITETYT_IDT): sinä päivänä peli ottaa biisit
arkistosta eikä laske niitä. Ne ovat samat, jotka edellinen versio laski,
joten **julkaisu ei vaihda kesken päivän pelattavia biisejä**, vaikka
katalogi tai karanteeni muuttuisi. Ennen tätä katalogimuutokset
julkaistiin klo 23.55, ja 22.12.2026 tarkistus huomasi, että pelkkä
karanteenin uusi ikkuna olisi vaihtanut kuluvan päivän biisin. Testi
(`testit/arkisto.mjs`) varmistaa, että julkaisupäivä on kiinnitetty ja
täsmää arkistoon. Kellonajalla ei ole enää väliä, paitsi että selain,
jossa on vanha versio välimuistissa, laskee seuraavan päivän vanhalla
katalogilla, kunnes sivu päivittyy.

Kuluvan päivän biisit ovat kiinnityksen jälkeen `arkisto.json`:ssa, joten
sitä ei julkaista (`_config.yml`). Sivulle tulee vain mennyt päivä, ja päivän
artisti vasta kun sitä ei voi enää pelata jälkikäteen.

## Rakenne

```
index.html                sivun rakenne ja tekstit
style.css                 ulkoasu
app.js                    pelilogiikka, ääni (Web Audio API), ehdotukset, tilastot
sw.js                     service worker: nopea avaus ja offline-varasivu
favicon.svg               kuvake
songs.json                biisikatalogin lähde, ei julkaista
katalogi.json             kevyt katalogi, tämän peli lataa   (tee_aanet.py)
aanet/NN.json             esikuuntelut ja kansikuvat paloina (tee_aanet.py)
scripts/resolve_songs.py  esikuuntelujen haku katalogiin
scripts/tee_aanet.py      katalogin jako julkaistaviin osiin
```

`katalogi.json` ja `aanet/` ovat koneen kirjoittamia. Älä muokkaa niitä käsin: seuraava `tee_aanet.py`-ajo ylikirjoittaa ne. Kaikki muutokset tehdään `songs.json`-tiedostoon.

## Levyjahti (beta, tiedostoissa harvinainen)

Krillionin kaltainen peli musiikista: seitsemän kysymystä päivässä,
25 sekuntia kysymystä kohti. Pelaaja kirjoittaa vastauksen itse, ja
pisteet tulevat siitä, kuinka harva muu keksii saman oikean vastauksen:
yleisin 10, harvinaisin 100. Sivu on `levyjahti.html` (/levyjahti).

**Beta** (25.12.2026): peli on kaikkien pelattavissa beta-merkinnällä, jotta
siitä saadaan palautetta. Tulossivun palautelaatikko tallentuu tauluun
`palaute` (lahde `levyjahti`). Betan aikana seurataan myös tauluja
`harv_ilmoitus` (pelaajan mielestä oikeat) ja `harv_tuntematon` (hylätyt).
Kun beta päättyy: `h-beta` ja `noindex` pois levyjahti.html:stä, beta-merkit
pois index.html:stä ja sivu sitemap.xml:ään. Aina kun kysymyspankki päivittyy,
aja `node scripts/harvinainen/kiinnita.mjs` ennen palvelimen julkaisua.

- **Kysymykset** ovat helppoja ja laajoja: tavallisen pelaajan pitää keksiä
  25 sekunnissa monta vastausta ("Nimeä joululaulu", "Nimeä suomalainen
  1980-luvun biisi", "Nimeä syy lähteä keikalta kesken"). Kategorioita ei
  ole. Koko pankki sekoitetaan, eikä samana päivänä tule kahta kysymystä
  samasta listasta eikä kahta alkukirjainkysymystä. "Nimeä artistin biisi"
  -kysymyksiä tulee joka päivä yhtä monta.
- **Päivät kiinnitetään** (`kiinnita.mjs`, `data/paivat.json`), jotta pankin
  päivitys ei vaihda kysymyksiä kesken päivän. Tänään ja huominen eivät
  muutu, myöhemmät päivät tehdään uusiksi.
- **Vapaa peli**: arvottuja seitsemän kysymyksen kierroksia niin monta kuin
  haluaa (`POST /harvinainen/vapaa`). Mukana eivät ole kysymykset, jotka
  tulevat päivän peliin seuraavan 30 päivän aikana. Kun kaikki on pelattu,
  kauimmin sitten nähdyt palaavat ensin. Selain muistaa nähdyt
  kysymykset ja oman ennätyksen. Vastaukset kertyvät samoihin määriin kuin
  päivän pelissä, mutta tulos ei mene päivän vertailuun.
- **Putki ja omat tilastot** ovat vain selaimessa (`historia`) ja laskevat
  vain päivän pelin. Testisivun `?p=`-päivät ja vapaa peli eivät kuulu
  niihin. Testi: `node testit/harvinainen-tilastot.mjs`.
- **Kannet** ovat yhtä sarjaa (`kansi`): viisi väriä vuorotellen, kuvio
  vastauksen nimestä. Kulta on vain Keräilykappaleella, hyllyn
  pohjalta löytynyt värivinyyli. Löydöt jäävät kaupan hyllyyn kierroksen
  ajaksi, ikkunan taivas tummuu (`syvenna`), ja seinä ja julisteet
  vaihtuvat päivän tai vapaan kierroksen mukaan (`kauppaSvg(avain)`).
- **Äänet** tehdään selaimessa (`aanet` harvinainen.js:ssä), ei tiedostoja.
  Voimakkuus on pääpelin asetus, kaiutinnappi vaientaa.
- **Ohjeteksti** on ohjeet.html:ssä (`#levyjahti`).
- **Vastaukset eivät näy selaimelle.** Kysymykset ja vastauslistat ovat
  tilastopalvelimen omina tiedostoina (`palvelin/harvinainen/`, Workerin
  `[assets]` ja `run_worker_first`), eivät sivustolla. Selain saa vain
  päivän kysymysten tekstit (ei tulevia päiviä) ja lähettää vastauksen
  tarkistettavaksi (`palvelin/harvinainen.js`). Muiden vastauksia ei
  näytetä koskaan, vain oman vastauksen osuus. Isot listat on pilkottu paloihin
  vastauksen alun mukaan, joten tarkistus lukee vain yhden tiedoston.
- **Vastauslistat** kootaan etukäteen (`scripts/harvinainen/`). Keruut ovat
  tiedostoissa `data/kerays/<aihe>.json` ja niiden tekijät kansiossa
  `kerays/` (ohje `KERAYS.md`): Wikidata, MusicBrainz, iTunes, HittiSpotin
  kappaleluettelo ja käsin kirjoitetut sanalistat. Koepelissä löytyneet
  puutteet ovat tiedostoissa `data/korjaukset/*.json` (lisättävät vastaukset,
  aliakset, poistot, suosio ja kysymystekstit). Kysymys on lista ja ehto, ja
  vastaus etsitään koko listasta, joten peli osaa sanoa "Sanni ei ala
  K-kirjaimella". Salliva on parempi kuin tiukka: oikea vastaus, jota ei
  hyväksytä, on pelin pahin virhe.
- **Harvinaisuus** on ennusteen ja pelaajien oikeiden vastausten
  sekoitus. Ennuste tulee Wikipedia-kieliversioiden määrästä kerrottuna
  sillä, kuinka paljon henkilön nimissä on Wikidatassa levytyksiä tai
  sävellyksiä (muuten Marilyn Monroe olisi yleisin naisartisti),
  suomalaisille lisäksi HittiSpotin tunnistustilastoista. Suosiosta
  käytetään vain järjestystä: ennuste lasketaan vastauksen sijasta
  kysymyksen sopivien joukossa (`sija`, `hanta`). Oikeat vastaukset
  korvaavat ennusteen vähitellen: yleisen vastauksen nopeasti, harvinaisen
  hitaasti, jottei yksi sattuma romahduta pisteitä (`harvinaisuus`).
  Määrät ovat kysymyskohtaisia kaikkien päivien yli (taulu `harv_vastaukset`).
- **Samat pisteet koko päivän**: päivän vastaukset kertyvät tauluun
  `harv_paiva`, ja pisteisiin lasketaan vain aiemmat päivät. Muuten aamulla
  pelannut saisi samasta vastauksesta enemmän kuin illalla pelannut. Yöajo
  siirtää vanhat päivät tauluun `harv_vastaukset`.
- **Pisteet** lukittuvat vastaushetkellä. Ne kertovat, kuinka moni keksii
  harvinaisemman vastauksen kuin pelaaja, joten hyllytasot jakautuvat joka
  kysymyksessä samalla tavalla: Keräilykappale on harvinaisin noin 0,5 %
  vastauksista (päivän pelissä noin kerran kuussa), Levyhyllyn pohjalta
  seuraavat 7,5 %, B-puoli 22 %, Soittolistalla 30 % ja loput Radiohitteja (`ASTEIKKO`). Aiemmin pisteet
  tulivat pelkästä osuudesta, ja isoissa kysymyksissä jo 40. tunnetuin
  vastaus (Chisu, Super Trouper) oli Keräilykappale.
  Vastaus putoaa levyhyllyyn
  sitä syvemmälle, mitä harvinaisempi se on: Radiohitti (10–24 p),
  Soittolistalla (25–44 p), B-puoli (45–64 p), Levyhyllyn pohjalta (65–80 p)
  ja Keräilykappale (aina 100 p). Keräilykappaleen ja seuraavan välissä on
  tarkoituksella vähintään 20 pisteen hyppy (käyttäjän toive 25.12.2026).
  Kysymyksen saa lukea 3 sekuntia ennen kuin kello lähtee. Lopussa näkyy,
  kuinka moni päivän pelaajista jäi pisteissä taakse (taulu `harv_tulos`,
  kymmenen pisteen korit, ei pelaajarivejä).
- **Pelkkä osa nimestä** ("mikko", "virtanen") tarkoittaa aina tunnetuinta
  sopivaa vastausta, ja peli kysyy ensin "Tarkoititko Mikko Alatalo?". Jos
  pelaaja vastaa En, samaa ei ehdoteta uudestaan. Jos aika loppuu, ehdotus
  hyväksytään (`tunnista`, `naytaEhdotus`).
  Samoin ehdotetaan kesken jäänyttä ("hard rock halle") ja väärin kirjoitettua
  vastausta (`arvaus`). Isoilla listoilla tunnetuimmat ovat myös tiedostossa
  `tutut.json`, josta löytyvät nimet, joiden alkukirjaimet menivät väärin.
- **Hylätyn vastauksen ilmoitus**: tulossivu näyttää kysymyksen hylätyt
  vastaukset ja napin "Oli oikein" (`POST /harvinainen/ilmoita`). Ilmoitus
  ei muuta pisteitä. Ne kertyvät tauluun `harv_ilmoitus` (n = montako
  ilmoitusta, testisivulla `testi:`-alkuiset) ja poistuvat 90 päivässä.
- **Kirjoitusvirheet** sallitaan (1-2 merkkiä nimen pituuden mukaan), samoin
  ääntämisen mukaan kirjoitettu nimi ("nirwana", "metalica"). Silloin peli
  kysyy ensin, tarkoittiko pelaaja tätä. Vertailumuoto on kahdessa paikassa,
  joiden pitää täsmätä: `scripts/harvinainen/nimet.py` ja
  `palvelin/harvinainen.js` (`normalize`, `aanne`, `pala`).
  Henkilöistä kelpaa pelkkä sukunimi ja nimen alku riittää, jos se sopii
  vain yhteen vastaukseen.
- **Tunnistamattomat vastaukset** tallentuvat sellaisinaan tauluun
  `harv_tuntematon` 30 päiväksi. Niistä näkee, mitä listoilta puuttuu.
  Vastauksen ja kysymyksen tunnisteita ei saa muuttaa julkaisun jälkeen,
  koska palvelimen määrät ovat niiden alla (ks. `tee_peli.py`).

Listojen päivitys: muuta keruuta tai korjaustiedostoa, aja `tee_peli.py`
(noin minuutti), julkaisun jälkeen myös `kiinnita.mjs`, sitten
`node testit/harvinainen.mjs`, `node testit/harvinainen-kattavuus.mjs` ja
`node testit/harvinainen-palvelin.mjs`. Listat menevät käyttöön palvelimen
julkaisussa (palvelin.yml).

## Ideoita jatkoon

- Useampi pelaaja samalla laitteella (vuorottelu ja pistetaulu)
- Lisää biisejä ja artistikohtaiset tai vuosikymmenkohtaiset pelit
- Osittaiset pisteet, jos artisti on oikein mutta biisi väärin
- Verkkotulostaulu päivän tuloksille
- Vapaan pelin `state.used` talteen selaimeen (nyt se nollautuu joka
  sivunlatauksella, jolloin toisto alkaa noin 20. sarjassa)

### Joulubiisit joulukalenterin jälkeen

Kirjattu 20.12.2026. Joulukalenteri 2026 kokosi joulubiisivaraston
(`joulu.json`, `scripts/joulu-ehdokkaat.json`, `scripts/joulu-valinnat.json`),
jossa on myös ulkomaisia klassikoita, joita pääkatalogissa ei ole. Varastoa
voisi käyttää vielä kolmella tavalla. Kaikki ajoittuvat syksyyn, koska
tammikuussa joulubiisejä ei pelaa kukaan.

1. **Pikkujouluhaaste (marras-joulukuu).** Kaverihaaste pelkillä
   joulubiiseillä. Pikkujouluissa porukka on koolla ja puhelimet esillä,
   joten tämä voisi levitä parhaiten kaikista. Haastelinkkiin tarvitaan
   merkintä joulusarjasta, ja sarja arvotaan joulubiiseistä samaan tapaan
   kuin luukut.
2. **Joulun vapaa peli (joulukuu).** Vapaan pelin valintoihin "Joulu",
   jolla joulubiisejä voi pelata rajattomasti kalenterin päivittäisen luukun
   lisäksi. Nyt luukun pelattuaan pelaajalla ei ole muuta joulupelattavaa.
3. **Joulukalenteri 2027.** Kalenteri samasta varastosta ja uusista
   ehdotuksista. Ei samoja luukkuja kuin 2026, mutta klassikot voivat palata.
   Muista `scripts/tee_joulu.py`:n `--kiinnita 24` ja uusi `JOULU_VUOSI`.
   Pelaajien palaute kalenterista 2026 (kirjattu 25.-26.12.2026):
   - Enemmän suomenkielisiä joululauluja ja vähemmän ulkomaisia (viisi
     toivetta). Yhden mielestä englanninkielisiä oli liikaa joinakin
     päivinä, joten jako kannattaa katsoa myös luukku kerrallaan.
   - Tutumpia ja helpompia biisejä. Moni piti kalenteria vaikeana, vaikka
     tykkäsi siitä. Osa kehui juuri monipuolisuutta, joten muutama hankala
     saa jäädä. Joululaulujen nimiä on vaikea muistaa.
   - Pätkä kohdasta, jossa lauletaan. Laulutonta kohtaa pidettiin outona
     (toinen toive 25.12.: osassa biisejä oli pelkkää instrumentaalia).
   - Kalenteria toivottiin uudestaan ensi vuonna.

### Ankkurimainos ylälaitaan

Jätetty hautumaan 22.9.2026. Idea tuli Spotle.io:sta, jossa on alapalkki
ja tulosruudun ylälaidan banneri, ja kumpikaan ei häiritse peliä.

Ankkurimainos **kelluu sisällön päällä eikä työnnä mitään**. Se ratkaisee
sen umpikujan johon tulossivun kanssa jäätiin: tilaa ei tarvitse ottaa
biisilistalta eikä pelialueelta. AdSense tukee muotoa virallisesti ja
siinä on sulkemisrasti, joten se ei ole harmaata aluetta kuten mainoksen
virkistäminen olisi.

**Alalaita ei sovi tähän peliin.** Mitattu iPhone SE:llä: arvauslomake on
519-641 px ja ruutu 667 px, eli ankkuri peittäisi juuri syöttökentän ja
napin. Spotlessa kenttä on ylhäällä, siksi alapalkki toimii heillä.
**Yläreuna sopii**, siellä on vain otsikkopalkki.

Toteutus joko AdSensen Auto adsilla (vain ankkuri päälle, muut muodot
pois, ei koodia lainkaan) tai omana kiinnitettynä paikkanaan.

Hinta: ankkuri näkyy myös kesken biisin, joten ohjeiden lause "Peli ei
näytä mainoksia silloin kun kuuntelet pätkää tai kirjoitat arvausta" pitää
kirjoittaa uusiksi. Se on eri linja kuin se mihin 21.9. päädyttiin.

Hyöty: oma mainospaikkansa paljastuksen mainoksen lisäksi, eli aito
lisänäyttö joka sivunlatausta kohden.

### Spotlen kaltainen artistipeli

Arvaa päivän suomalainen artisti, esimerkiksi kymmenellä yrityksellä.
Vihjeitä annetaan yritysten välissä: vuosikymmen, vaikeustaso, montako
biisiä artistilla on katalogissa, ehkä pätkä tunnetuimmasta.

Katalogi on jo olemassa: 1 744 arvattavaa biisiä, joissa artisti, vuosi ja
mitattu vaikeus. Valmiina on myös päivän pakan johtaminen puhtaana
funktiona (sama kaikille ilman palvelinta), tilastoworker ja service
worker. Uutta olisi lähinnä vihjelogiikka ja oma näkymä.

**Nimi "Päivän artisti" ja sama sovellus.** Ensin kirjattiin suositus
omasta osoitteesta sillä perusteella, että kaksi päivittäistä peliä
sekoittaisi päivän sarjan käsitteen. Nimi kumoaa sen: valikossa
"Päivän artisti" heti "Päivän biisien" alla on ilmiselvä pari eikä
sekaannuksen aihe.

Samassa sovelluksessa on myös etuja jotka painavat enemmän:

- 13 000 päivittäistä kävijää on jo täällä, uusi osoite alkaisi nollasta
- katalogi, service worker, tilastopalvelin ja päivän pakan johtaminen
  ovat valmiina
- yksi AdSense-sivusto, ei uutta hyväksyntää
- kaksi päivittäistä peliä pidentää käyntiä eli lisää mainosnäyttöjä

**Nimi: ArtistiSpotti.** Iso S kuten HittiSpotissa, koska se on saman
perheen peli. Työnimi oli Päivän artisti.

**Perussääntö: ArtistiSpotti on kokonaan eri peli.** Se on samalla
sivulla ja samassa sovelluksessa, mutta siinä kaikki yhteys loppuu.
Pisteet, tilastot, putki, tallennusavaimet, palvelinkooste ja jakoteksti
ovat omansa eivätkä vaikuta Päivän biiseihin millään tavalla. Myöskään
artistijoukkoa ei johdeta biisikatalogista. Tämä on kirjattu tähän
siksi, että se on jouduttu sanomaan kolmesti.

Seuraus, joka on helppo unohtaa: **artistipelissä ei ole pisteitä
lainkaan.** Tulos on se monellako arvauksella artisti ratkesi, 1-7 tai
ei lainkaan. Pisteytys olisi lainaa biisipelistä eikä toisi mitään.

**Ulkoasu.** Ruudukko on viisi saraketta seitsemän riviä, sarakeotsikot
yllä ja väriselite alla. Selite on siksi, että keltainen ei kerro
itsestään mitään: pelaaja näkee värin muttei tiedä tarkoittaako se
lähellä vai väärin. Ruutu on matala suorakaide eikä neliö, jotta koko
peli mahtuu puhelimen ruudulle kerralla.

Spotle.io tekee saman toisin: yksi arvaus kerrallaan, kuusi isoa korttia
kahdella rivillä, otsikko jokaisessa kortissa. Se on selkeä yhdelle
arvaukselle mutta vaatii vierittämistä seitsemälle, ja sarakeotsikko
seitsemästi toistettuna olisi kohinaa. Selite ja korttien pyöreys ovat
sieltä lainattuja, asettelu ei.

**Keltainen tarkoittaa osittaista osumaa, myös muissa kuin
lukukentissä.** Aluksi keltaista sai vain jäsenmäärästä (heitto enintään
yksi) ja debyyttivuodesta (enintään viisi), ja mitattuna 21 % peleistä
ei saanut yhtään keltaista ruutua: kolme saraketta viidestä oli
mustavalkoisia. Niissä on kuitenkin aitoa osittaista osumaa:

- sekayhtye on osaksi miesyhtye ja osaksi naisyhtye
- molemmilla kielillä laulava on osaksi suomeksi ja osaksi englanniksi
  laulava (ruotsi ja instrumentaali eivät kuulu tähän)
- metalli on rockin alalaji

Sääntö on: **keltainen tarkoittaa että arvattu arvo sisältyy oikeaan**,
tai lukukentässä että se on riittävän lähellä. Se on logiikkaa eikä
mielipidettä.

Genressä ei siksi ole osittaista osumaa. Rock ja metalli oli hetken
mukana sillä perusteella että metalli on rockin alalaji, mutta se ei
noudata samaa sääntöä: rock ei sisällä metallia tässä datassa, vaan ne
ovat rinnakkaisia koreja jotka erotettiin toisistaan juuri siksi että ne
ovat eri asioita. Mitattuna pari toi 0,2 keltaista peliin. Pop ja
iskelmä harkittiin ja hylättiin: iskelmäkorissa ovat Olavi Virta,
Annikki Tähti ja Reijo Taipale, eikä keltainen popin kohdalla osoittaisi
pelaajaa oikeaan vaan väärään suuntaan.

Muutoksen jälkeen keltaisia on pelissä keskimäärin 2,8 aiemman 1,7
sijaan, ja ilman yhtään keltaista jää 12 % peleistä aiemman 21 %:n
sijaan. Luvut ovat ajalta jolloin arvauksia oli kuusi; seitsemäs arvaus
nostaa niitä hieman eikä muuta johtopäätöstä. Vertailu on testattu, ks.
`testit/artistivertailu.mjs`.

**Attribuuttien mitattu teho.** Kuinka suuri osa artisteista sopii yhä
vastaukseksi sen jälkeen kun yksi satunnainen arvaus on annettu ja
katsotaan vain tätä saraketta:

| sarake | vihreä | keltainen | jäljelle jää |
|---|---|---|---|
| debyytti | 3 % | 17 % | 50 % |
| jäsenmäärä | 44 % | 10 % | 53 % |
| kotipaikka | 30 % | 10 % | 58 % |
| sukupuoli | 56 % | 13 % | 60 % |
| genre | 21 % | 0 % | 68 % |
| ~~laulukieli~~ | 74 % | 6 % | 75 % |

**Laulukieli poistettiin ja tilalle tuli kotipaikka.** Laulukieli oli
selvästi heikoin sarake, koska 211 artistia 247:stä lauloi suomeksi:
yhden arvauksen jälkeen siitä jäi jäljelle kolme neljäsosaa artisteista.
Kenttä on yhä lähdetiedostossa, joten se saadaan takaisin ilman uutta
hakukierrosta.

Kotipaikassa vihreä on sama kunta ja keltainen sama maakunta.

Suuralue (Tilastokeskuksen NUTS 2 -jako) oli välillä käytössä ja se on
mitattuna parempi: keltaisia 14 % ruuduista vastaan 9 %, ja yhden
arvauksen jälkeen jäljelle jää 58 % artisteista vastaan 67 %. Se
kuitenkin vaihdettiin pois, koska **suuralue on tilastokäsite jota ei
lue missään pelaajalle näkyvässä**. Säännön "eri kunta, sama suuralue"
ymmärtäminen vaatisi tietämään mikä Länsi-Suomi on. Maakunnan jokainen
tuntee, ja sääntö jota ei ymmärrä ei auta vaikka se rajaisi joukkoa
tehokkaammin.

Kolmas vaihtoehto oli "sama tai naapurimaakunta", joka olisi mitattuna
paras (keltaisia 29 %, jäljelle 53 %) ja sanoina ymmärrettävä. Se
hylättiin koska se vaatisi käsin kirjoitetun naapuruustaulukon, ja
sellainen on uusi paikka hiljaiselle virheelle: väärä naapuruus näkyisi
pelissä vain väärän värisenä ruutuna. Maakunta johdetaan kunnasta
samasta taulukosta joka on jo olemassa.

Kotipaikka on kunta jossa yhtye perustettiin tai johon sooloartisti
yhdistetään, ei välttämättä synnyinpaikka: Cheek syntyi Vantaalla mutta
on Lahdesta. Siksi Wikipedia ei kelpaa lähteeksi sellaisenaan, ja siksi
`scripts/tarkista_kotipaikat.py` raportoi erot eikä korjaa niitä.

**Kolmelletoista artistille ei löytynyt lähdettä.** Näiden kotipaikka on
arvio eikä Wikipediasta varmistettu, ja se on kirjattu tähän jotta
seuraava lukija ei luule koko saraketta yhtä varmaksi:

    BESS, Bizi, Bomfunk MC's, Ege Zulu, Elokuu, Fröbelin Palikat,
    Leevi and the Leavings, Nylon Beat, Skandaali, Sliki,
    Waldo's People   -> Helsinki
    Costee           -> Turku
    Olli Halonen     -> Kuopio

Yksitoista niistä on Helsinki, mikä on uskottava arvaus Helsingin
skenen tekijöille mutta silti arvaus. Jos joku niistä osoittautuu
vääräksi, korjaus on yksi rivi `scripts/kotipaikat-lista.txt`:ään ja
`kayta_lista.py`-ajo.

Keltaisia on nyt keskimäärin 3,3 arvausta kohti laskettuna, ja ilman
yhtään keltaista jää 7 % peleistä. Lähtötilanne oli 1,7 ja 21 %.

**Säännöt ovat pelin omassa näkymässä.** Otsikon oikeassa reunassa on
kysymysmerkkipallo, joka avaa ruudun jossa lukee mitä arvataan, montako
arvausta on ja mitä värit tarkoittavat. Sivun Ohjeet-osioon ei tullut
mitään: se on yhdeksän tuhatta merkkiä biisipeliä, ja ArtistiSpotti on
pelimuoto HittiSpotin sisällä, joten sen säännöt kuuluvat sinne missä
peli on.

Ruutu aukeaa itsestään ensimmäisellä käynnillä. Pelkkä kysymysmerkki
jäisi huomaamatta, ja ruudukko ilman selitystä on viisi saraketta
värejä ilman kertojaa siitä mitä ne tarkoittavat. Sen jälkeen se aukeaa
vain napista, ja tieto nähdystä on avaimessa `artisti:ohje-nahty`, joka
ei katoa tilastojen nollauksessa.

**Uutta-merkki valikossa.** Uudet pelimuodot ovat valikossa
samannäköisinä riveinä kuin vanhat, eikä mikään kertonut että ne ovat
uusia. Merkki on tasojen punaoranssi eikä pelin oma keltainen:
keltainen on valinnan ja soivan biisin väri, ja siinä värissä merkki
lukisi "tämä on valittuna".

Merkki näkyy päivämäärään asti kaikille. Ensin se katosi kokeilun
jälkeen, mutta rivi saa erottua muutaman päivän julkaisun jälkeen myös
kokeilleelle: juuri silloin pelimuodosta puhutaan ja juuri silloin
kaveri kysyy mikä se on. Päivä (`UUSI_ASTI` app.js:ssä) tarkistetaan
julkaisun yhteydessä.

**Kaverihaaste: sama sarja linkin takana.** Pelaaja valitsee kierrosten
määrän (1-5, yksi kierros on viisi biisiä) ja halutessaan vuosikymmenet.
Peli arpoo siemenluvun ja kokoaa koodin, joka menee osoiteriville:
`hittispotti.fi/?haaste=3ecvu-2-c`. Kaveri avaa linkin ja saa
täsmälleen samat biisit samassa järjestyksessä.

Pyyntö tuli pelaajalta: "Olis ihan mahtavaa, jos sivuille sais lisättyä
sellasen, et voi kisailla kavereiden kans samat biisit. Päivän biisit
toki sopii tähän, mut joskus vois hakata ennemmänki kerralla."

**Ei palvelinta eikä tunnuksia: linkki ON pelin tila.** Arvonta oli jo
valmiiksi deterministinen, joten kaverin selain laskee saman sarjan
omin voimin. Tulokset vertaillaan siellä missä kaveritkin ovat, eli
samassa keskustelussa johon linkki lähetettiin, kuten Wordlen
ruudukot. Tämä oli myös ainoa muoto joka ei vaadi tilejä, odottelua
eikä tietosuojatekstejä.

Koodi on kolme base36-lukua väliviivoilla: siemen, kierrosten määrä ja
vuosikymmenten bittimaski. Epäkelpo koodi tunnistetaan ilman
palvelinta ja putoaa päivän peliin, koska linkki kulkee chatissa ja voi
katketa matkalla.

Eteneminen tallennetaan koodin alle: viisi kierrosta on 25 biisiä eikä
sitä pelata yhdeltä istumalta. Tallennus tarkistaa biisien tunnisteet
palauttaessaan, ja jos katalogi on vaihtunut niin että sarja on eri,
kesken jäänyt kierros hylätään mieluummin kuin jatketaan väärillä
biiseillä.

Tuloskuvassa näkyvät pelkät neliöt kuten päivän pelissä, ei kansia
kuten vapaassa pelissä. Syy on sama: haasteen biisit ovat kaikille
samat, joten nimet paljastava kuva pilaisi sarjan siltä jolle sen
lähettää.

**Jaettavaa on vasta kun haaste on pelattu.** Yksi kierros ei ole
tulos vaan välivaihe, ja kaveria vastaan merkitsee koko haasteen
summa, joten Jaa tulos -nappi on piilossa siihen asti. Kuvassa on rivi
kierrosta kohti: viisi ruutua kertoo monta viidestä tunnistettiin ja
perässä on kierroksen pisteet. Biisikohtaiset rivit olisivat kolmella
kierroksella viisitoista riviä, eikä kukaan lue niitä chatista.

Haasteen tulokset eivät mene päivän eivätkä vapaan pelin tilastoihin.
Se on oma pelimuotonsa, ja sen tulos on se mitä kaverille näytetään.

Viimeisen kierroksen jälkeen nappi tekee uuden haasteen samoilla
asetuksilla mutta uudella siemenluvulla, eli uusilla biiseillä. Näin
haastetta voi pelata peräkkäin niin kauan kuin jaksaa käymättä
valikossa. Pituuden katto on viisi kierrosta yhtä linkkiä kohti, koska
linkki on myös kutsu: kaverin pitää tietää mihin hän lähtee, ja 25
biisiä on jo pitkä istunto.

Linkki ei vanhene eikä sitä tarvitse siivota mistään: mitään ei
tallenneta palvelimelle, koska palvelinta ei ole. Vuoden vanha linkki
avaa yhä haasteen. Selaimen tallennustilaan jää kesken jääneen
haasteen eteneminen, ja siitä pidetään viisi tuoreinta; pelattu haaste
poistetaan heti, koska jatkettavaa ei enää ole.

Yksi rajoitus on tiedossa: jos katalogiin lisätään biisejä kesken
haasteen, sekoitus muuttuu ja vanha linkki antaa eri sarjan. Haaste on
tarkoitettu saman päivän kisailuun, joten sillä ei ole väliä.

**Idea, ei päätetty: unlimited omana sivunaan.** ArtistiSpotti voisi
joskus saada rajattoman version omaan osoitteeseensa. Päivän peli
pysyisi silloin täällä pelimuotona ja unlimited olisi erillinen.

**Arvauksia on seitsemän, ja simulaatio oli siitä eri mieltä.**
`testit/vaikeus.mjs` pelaa jokaisen päivän läpi kahdella
pelaajamallilla, jotka lukevat vertailun app.js:stä:

| pelaaja | ratkesi kuudella | keskimäärin |
|---|---|---|
| täydellinen (minimoi pahimman jäännösjoukon) | 100 % | 2,9 |
| satunnainen (arvaa jonkin vihjeisiin sopivan) | 99,4 % | 3,3 |

Näiden perusteella kuusi arvausta oli reilusti riittävä. Oikeat pelit
kertoivat muuta: noin 40 % ratkesi. Ero ei ole mittausvirhe vaan
mittarin rajoitus, ja se on hyvä muistaa ennen kuin näitä lukuja käyttää
uudestaan johonkin päätökseen. Malli mittaa **kuinka paljon tietoa
vihjeissä on**, ja tietoa on yllin kyllin. Ihmisen pullonkaula on
**muistaa se nimi johon tieto osoittaa**: jäljellä on kolme 1990-luvulla
debytoinutta tamperelaista rap-artistia, ja pelaaja keksii niistä
kaksi. Malli ei koskaan ole siinä tilanteessa, koska se tietää kaikkien
255 artistin tiedot ulkoa.

Siksi arvausten määrä nostettiin seitsemään vaikka simulaatio sanoi
kuuden riittävän. Seitsemäs arvaus ei anna lisää tietoa, se antaa yhden
nimen lisää: juuri sen mitä ihmiseltä loppuu kesken. Vastaavasti
simulaation luku on nyt 99,9 % eikä 99,4 %, mikä kertoo muutoksesta
tasan sen verran kuin malli siitä pystyy kertomaan, eli ei juuri
mitään. Yksi päivän peli päivässä tarkoittaa myös ettei pelaaja voi
harjoitella itseään paremmaksi kovin nopeasti.

Luvut ovat paremmat kuin aiemmin tähän kirjatut (100 % / 3,7 ja 84 % /
4,6), ja ero on mittausvirhe eikä pelin muutos. Palautteen avain
rakennettiin merkkijonosta `tila[0]`, ja "osui" ja "ohi" alkavat
molemmat o:lla: vihreä ja harmaa menivät samaksi palautteeksi kaikissa
muissa kuin lukukentissä, joissa nuoli piti ne erillään. Malli pelasi
siis vähemmällä tiedolla kuin pelaaja oikeasti saa. Korjattu taulukolla
`{ osui: "V", lahella: "K", ohi: "-" }`.

Sama virhe kosketti kotipaikkavertailua: suuralueen vaihto maakuntaan
ei maksanut kuutta prosenttiyksikköä, vaan mittari vain kadotti osan
tiedosta. Ymmärrettävyyden perustelu pätee yhä, hinta oli pienempi.

Täydellinen pelaaja ei tarvitse kertaakaan yli viittä arvausta, eli
yhtään mahdotonta päivää ei ole: jos artistia ei löydä, syy on muistissa
eikä vihjeissä.

**Viisi edellistä päivää ovat pelattavissa.** Ruudukon yllä on
kuuden pallon rivi: viisi edellistä päivää ja tämä päivä. Pelattu päivä
näyttää artistin kuvan vihreällä (ratkesi) tai punaisella (ei ratkennut)
reunalla, pelaamaton kysymysmerkin. Idea on Spotlen Rewindistä, mutta rivi
on samassa näkymässä eikä omana pelimuotonaan, jotta lisäpelit näkyvät heti
oman pelin jälkeen.

Kolme sääntöä, ja jokaisella on syy:

- **Tulevia päiviä ei ole.** Lista lasketaan tästä päivästä taaksepäin, ja
  avaus hylkää kaiken listan ulkopuolisen. Tuleva päivä olisi tapa nähdä
  huomisen artisti.
- **Tilastot ja putki tulevat vain tämän päivän pelistä.** Muuten putken
  voisi paikata jälkikäteen, ja voittoprosentti mittaisi sitä montako vanhaa
  päivää on jaksanut pelata.
- **Menneen päivän tulosta ei lähetetä palvelimelle.** Palvelin hylkää yli
  kahden vuorokauden takaiset päivät joka tapauksessa, ja myöhään pelaavat
  vääristäisivät päivän lukuja. Vertailurivi näytetään silti, mutta silloin
  omaa tulosta ei vähennetä luvuista, koska se ei ole niissä.

**Rivin ensimmäinen ruutu on arvattu artisti.** Kuva ja nimi, nimi
pisteisiin katkaistuna jos se ei mahdu. Malli on Spotle, jossa sama
ruutu on rivin alussa: kuvasta tunnistaa artistin silloinkin kun
nimestä näkyy "Sir Elwo...". Ruutu korvasi nimirivin ruudukon
yläpuolella, joten pystysuuntaa säästyi yhden rivin verran jokaiselta
arvaukselta.

Ruutu on myös vertailtava sarake: vihreä on oikea artisti, harmaa ei
ole. Tämä on se sarake joka estää kaiken vihreän väärällä arvauksella:

| | erottamattomia artisteja | kaikki vihreää mutta väärin |
|---|---|---|
| ilman nimiruutua | 25 | 18 paria |
| nimiruudun kanssa | 0 | 0 |

Aiemmin tässä luki 56 ja 14; myös ne oli mitattu edellä kuvatulla
rikkinäisellä avaimella. Oikea luku ilman nimiruutua on 25 artistia,
eli täsmälleen ne joilla on kaksoisolento.

**Keltainen samasta alkukirjaimesta poistettiin ja palautettiin.**
Ensin se tuntui tekevän pelistä liian helpon, ja kone tuki sitä:
täydellinen pelaaja ratkaisi 2,9 arvauksella sen kanssa ja 3,0 ilman.

Sitten peliä pelattiin. Kaksikymmentä peliä, voittoprosentti 40.
Koneen ja ihmisen ero on juuri tässä: malli tietää kaikkien 246
artistin debyyttivuodet ja kotipaikat, joten sille jäljellä on vain
päättely, ja päättelyssä alkukirjain on marginaalinen. Ihmiselle
vaikea osa on keksiä nimi, ja siinä alkukirjain kaventaa joukon
246:sta noin kahdeksaan (25 kirjainta, mediaani 8 artistia
kirjaimelle). Se on pelin ainoa vihje muistille, ja siksi se on
takaisin.

Tästä jäi opetus mittaamisesta: `testit/vaikeus.mjs` mittaa
informaatiota, ei vaikeutta. Se kertoo onko peli ratkaistavissa, ei
onko se ihmiselle ratkaistava.

Sarake vei tilaa viideltä muulta. Nimiruutu on 56 px, artistinäkymän
oma pehmuste 6 px ulomman 16:n lisäksi ja otsikot 9 px, jolloin muille
jää 50 px ruutua kohti eli yhtä paljon kuin ennen tätä saraketta. Alle
360 pikselin ruuduilla nimiruutu kapenee 48:aan ja kirjasin 10:een,
koska muuten "Helsinki" katkeaa kahdelle riville. Pitkille kunnille ja
"Metallille" kirjoitettiin tavutusvihjeet, jotta ne katkeavat
tavurajalta eivätkä mistä sattuu.

**25 artistilla on kaksoisolento, ja se on sallittua.** Täsmälleen
samat viisi muuta tietoa on 12 ryhmällä, esimerkiksi Elastinen ja
Pyhimys, Chisu ja ABREU sekä Cledos, ibe ja Bizi. Päivän artistilla on
siis kymmenen prosentin todennäköisyydellä joku jonka arvaaminen antaa
viisi vihreää.

Se ei ole umpikuja eikä enää edes näytä vialta: nimiruutu jää harmaaksi
tai keltaiseksi, joten rivi ei ole kauttaaltaan vihreä ja pelaaja näkee
kenet hän arvasi. Viisi vihreää kertoo että vastauksella on juuri nuo
viisi tietoa, mikä kahden hengen ryhmässä ratkaisee pelin kokonaan.

Kokeiltiin kahta muuta korjausta ja molemmat peruttiin. Aakkosnuoli
nimen perässä olisi ollut ylimääräinen, ja kaksoisolennollisten
rajaaminen pois päivän artistista olisi poistanut 25 artistia
vastauksista turhaan.

Ohjeen sarakevälilehdellä asia sanotaan ääneen, jotta pelaaja osaa
lukea viisi vihreää oikein eikä vikana.

**Debyyttivuosi rajataan katalogilla.** Vuosi johdetaan
MusicBrainzin julkaisuvuosista, ja se osuu osalla artisteista vuosia
liian myöhään, koska MusicBrainz tuntee heistä vain tuoreimmat
julkaisut. Korelonista siellä oli kaksi vuoden 2026 julkaisua, vaikka
katalogissa on häneltä biisi vuodelta 2023.

Jos artistilta on katalogissa biisi vuodelta X, hän oli julkaissut
viimeistään X:ssä, joten katalogin varhaisin vuosi on debyytin yläraja
(`debyyttivuosi()` scripts/hae_artistit.py:ssä). Alaspäin se ei korjaa:
katalogi alkaa monella vuosikymmeniä uran jälkeen. Sääntö korjasi 22
artistin vuoden, pahimpana Reijo Taipale 1991 -> 1962.

**Kuudella artistilla sääntö oli pakko ohittaa**, koska katalogin oma
vuosi on väärä: Erin, Chisu, Antti Tuisku, Happoradio, Jari Sillanpää
ja PMMP. Näiden varhaisin biisi on levyltä jolle Apple antaa
päivämäärän 2001-07-23, ja se päivä on merkitty vuodeksi 2001 vaikka
levy on 2011 (Erin: Hunningolla, Chisu: Alkovi, Antti Tuisku: Kaunis
kaaos). Jari Sillanpään 1991 on mahdoton, koska ura alkoi 1995. Näille
kuudelle jäi MusicBrainzin vuosi ja ne on merkitty käsin korjatuiksi.

Sama Applen päivämäärä osuu **15 katalogin biisiin**, eli biisipelin
julkaisuvuosi on niiden kohdalla todennäköisesti väärä.
`scripts/vuodet_musicbrainz.py` on tehty juuri tätä varten, mutta näitä
15:tä ei ole vielä ajettu sen läpi.

**Robin eikä Robin Packalen.** Artistilistalla lukee se nimi jolla
artisti tunnetaan, samalla logiikalla kuin ABREU eikä Anna Abreu.
Haku löytää hänet molemmilla nimillä, koska "Robin Packalen" on
hakualiaksena. Nimi ei vaikuta päivän kiertoon: arvonta järjestää
listan MusicBrainz-tunnisteen mukaan, ja se ei muuttunut. Biisipelin
katalogissa esiintyy yhä molemmat kirjoitusasut, eikä tämä koskenut
sitä: ArtistiSpotti on eri peli.

**Yksi ja kaksi jäsentä sanoina.** Ruudussa lukee "Soolo" ja "Duo"
eikä 1 ja 2, koska niin artisteista puhutaan: ne ovat nimiä
kokoonpanolle eivätkä lukumääriä. Kolmesta ylöspäin sanaa ei ole,
joten siitä eteenpäin luku on luku. Vain näyttömuoto: vertailu, nuoli
ja "lähellä" laskevat luvulla, joten Soolo ja Duo ovat keltaisia
keskenään.

**Artistin kuva paljastuksessa.** Kun päivä on ratkennut, ruudulle
aukeaa paljastusruutu jossa on artistin kuva, nimi ja tulos.
Se sulkeutuu rastista, taustaklikkauksesta tai Escapesta, ja alta
paljastuu pelin oma loppulohko, joten mitään ei hukkaudu. Ruutu aukeaa
itsestään vain siinä hetkessä kun päivä ratkeaa: jo pelatun päivän
avaaminen uudestaan ei räpsäytä vastausta ruudulle ennen kuin pelaaja
on ehtinyt katsoa omaa ruudukkoaan. Sama kuva on myös tulosnäkymässä,
josta sen löytää ruudun sulkemisen jälkeen.

Kuva itse. Se on **levynkansi eikä valokuva**: iTunesin
hakurajapinta ei palauta artistikuvia lainkaan, ja Wikipedian kuvista
iso osa on suomalaisilla artisteilla epävapaita eli niitä ei saa
käyttää muualla. Kansi on sama lähde ja sama käyttötapa kuin
biisipelin kansikuvat, joten tästä ei synny uutta kysymystä
mihinkään. Käytännössä kansi on usein kuva artistista itsestään, koska
suomalainen pop ja rap käyttää kansissa artistikuvaa.

Hakutulos kelpaa vain jos `artistName` täsmää normalisoituna. Ilman
sitä "Ahti" saisi kuvan keneltä tahansa jonka levyn nimessä sana
esiintyy, ja väärä kuva olisi hiljainen vika: se näyttää oikealta
kunnes joku tuntee artistin. 246 artistista 245 sai kuvan. Ilman jäi
Jean Sibelius, koska klassisen musiikin levyt on kreditoitu esittäjille
eikä säveltäjälle, eikä sellaista pidä väkisin etsiä.

Osoitteesta tallennetaan vain keskiosa: kaikki 245 alkavat ja päättyvät
samalla tavalla, ja kokonaisina ne kasvattivat `artistit.json`:in
32 kilotavusta 64:ään. Karsittuna se on 51 kt. Peli kokoaa osoitteen
takaisin, ks. `ARTISTI_KUVA_ETU` app.js:ssä ja `KUVA_ETU`
`scripts/tee_artistidata.py`:ssä.

**Paljastusanimaatio.** Uusin rivi kääntyy auki ruutu kerrallaan
vasemmalta oikealle, ja väri tulee näkyviin käännön mukana. Ruudussa on
jo lopullinen värinsä, joten mitään ei vaihdeta kesken animaation.
Vastaus odottaa animaation ohi: muuten "Päivän artisti oli X" lukisi
ruudulla ennen kuin pelaaja on ehtinyt katsoa sitä riviä josta se olisi
pitänyt päätellä. Vain uusin rivi animoituu, koska kesken jääneen pelin
avaaminen piirtää samat rivit eikä niitä saa paljastaa uudestaan kuin
ne olisi juuri arvattu. `prefers-reduced-motion` ottaa liikkeen pois.

**Päätetyt asiat 22.9.2026:**

- Artistijoukko: ne joilla on katalogissa vähintään kolme biisiä, eli
  **206 artistia**. Kierto 7 kuukautta. (Lista on sittemmin käsin
  kuratoitu ja kasvanut 255 artistiin, eli kierto on 8,4 kuukautta.)
- **Kuusi arvausta**, ei Spotlen kymmentä.
- Attribuutit: **genre, kokoonpano (soolo/duo/yhtye), sukupuoli,
  debyyttivuosi, laulukieli**. Maa pudotettiin, koska kaikki ovat
  suomalaisia eikä sarake erottelisi mitään.
- **Aktiivisin vuosikymmen pudotettiin, tilalle laulukieli.** Sille ei
  ole luotettavaa lähdettä. MusicBrainzin julkaisumäärät vääristyvät
  uusintajulkaisuista niin pahasti että Olavi Virran aktiivisin
  vuosikymmen olisi 1990-luku, vaikka hän kuoli 1972; Annikki Tähdestä
  tulisi 2010-luvun artisti. Wikipedian `aktiivisena`-kenttä antaa vain
  ura-välin, josta vuosikymmenen saa vain uudella oletuksella (Tähden
  väli 1952-2008 antaisi keskikohtana 1980-luvun). Katalogin vuodet
  eivät kelpaa: ne kertovat mitä biisejä arvauspelissä sattuu olemaan,
  ja artistipeli on oma pelinsä.
- **Laulukieli: suomi / englanti / molemmat / instrumentaali.** Lähde on
  Wikipedian `laulukieli`-kenttä. Neljäs arvo tarvitaan Darudelle, joka
  ei laula mitään. HUOM: tyhjä kenttä EI tarkoita suomea. Darudella se
  on tyhjä koska hän ei laula, Kotiteollisuudella koska kukaan ei ole
  täyttänyt sitä, eikä näitä voi erottaa automaattisesti. Puuttuvat
  merkitään käsin arviointisivulla, arviolta 40-60 artistia.
- **Genre on yksi per artisti eikä osittaista osumaa ole**, eli vihreä
  tai punainen. Spotlessa artistilla on useita genrejä ja yhteinen genre
  antaa keltaisen. Seuraus: väärä arvaus kertoo genrestä vähemmän, joten
  muut attribuutit kantavat enemmän. Testattu kun peli oli pystyssä,
  ks. arvausten määrä alempana.

**Datan tila:** ks. `scripts/hae_artistit.py` ja `.artistit.json`.
206/206 löytyy MusicBrainzista, debyyttivuosi 201:lle, tyyppi 205:lle
(135 henkilöä, 70 yhtyettä). Genre kolmesta lähteestä: Wikipedian
johdantolause 107, tietolaatikko 73, MusicBrainz 14, ilman 12.
Tarkistus `scripts/tee_artistiarviointi.py` -> artistit.html.

**Genren päättely, kolme sääntöä jotka syntyivät mittaamalla:**

1. *Johdantolause ennen tietolaatikkoa.* Laatikko luettelee kaiken mihin
   artisti on koskenut ja enemmistöäänestys palkitsee sen genren jolla on
   eniten alalajeja: Melon seitsemästä tyylilajista neljä on rockin
   alalajeja, joten laatikko teki räppäristä rockartistin. Lause kertoo
   mikä artisti on ("iskelmällinen yhtye", "nu metal -yhtye").
2. *Täsmällinen termi ennen sateenvarjotermiä.* Pop, rock, dance ja
   suomirock eivät erottele mitään, eurodance ja nu metal erottelevat.
   Siksi lause voittaa laatikon vain jos sen tulos nojaa täsmälliseen
   sanaan. Movetronin lause sanoo "tanssi- ja muuta popmusiikkia", mutta
   laatikossa lukee eurodance, joka on oikeampi.
3. *Lauseessa ratkaisee kielioppi.* Yleissana kelpaa todisteeksi vain
   kiinni artistisanassa: "on popyhtye" ja "on poplaulaja" kertovat mikä
   artisti on, "tekee popmusiikkia" ei. Ilman tätä Ultra Bra muuttui
   Rockiksi vaikka artikkeli sanoo suoraan "suomalainen popyhtye".

Lisäksi yhdyssanan pääsana ratkaisee genren (pop-rock on rockia,
rap-pop on poppia), ja kilpailun nimi ei ole genre (Erika Vikman on
"vuoden 2016 tangokuningatar", mikä ei tee hänestä iskelmäartistia).

**Avoin kohta:** sukupuoli on tyhjä kaikilla 70 yhtyeellä, eli
kolmasosalla artisteista yksi attribuutti puuttuu. Pitää täyttää
MusicBrainzin jäsensuhteista muotoon miesyhtye / naisyhtye /
sekayhtye.

Mitä pitää ratkaista ennen kuin koodia kirjoitetaan:

- ~~Tallennusavaimet erilleen.~~ **tehty.** Avaimet ovat `app.js`:n
  `AVAIN`-taulussa peleittäin. Biisipelin avaimet pysyivät ennallaan,
  koska ne ovat jo pelaajien selaimissa; artistipeli sai etuliitteen
  `artisti:`. Tilastojen nollaus ja keskeneräisten siivous käyvät
  molemmat pelit läpi `PELIT`-listan kautta.
- ~~Vertailu muihin pelaajiin.~~ **tehty.** Tulosnäkymässä lukee miten
  muut pärjäsivät samalla artistilla: "Muut arvasivat keskimäärin 3,6
  arvauksella." Yksi luku eikä kolmea, koska tulosnäkymässä on jo omat
  tilastot ja arvausjakauma. Alle kymmenen muun otoksella näytetään
  vain järjestysluku, koska keskiarvo viidestä ei kerro mitään. Palvelin palauttaa raa'at luvut
  ja peli laskee esityksen, joten esitystapaa voi muuttaa julkaisematta
  Workeria. Pelaajan oma tulos vähennetään vertailujoukosta: hän ei
  vertaa itseään itseensä. Laskenta on testattu,
  ks. `testit/artistivertailu.mjs`.
- ~~Palvelimen `/paiva`~~ **tehty.** Artistipelillä on oma taulu
  `paiva_artisti` ja omat päätepisteet `POST /artisti` ja
  `GET /artisti?p=`. Oma taulu eikä sarake `paiva`-tauluun, koska
  avaimen muuttaminen vaatisi SQLitessä koko taulun uudelleenluonnin
  tuotantokannassa, ja koska datan muoto on eri: biisipelissä 0-6000
  pistettä 13 korissa, artistipelissä monellako arvauksella ratkesi
  eli 1-6 tai ei lainkaan. **Vaatii migraation:**
  `npx wrangler d1 execute hittispotti --remote --file=palvelin/migraatio-artisti.sql`
- ~~Tilastonäkymä ja jakoteksti.~~ **tehty.** Oma näkymä
  `#view-artisti-tulos` ja omat tilastot avaimessa `artisti:stats`:
  pelatut, voitot, putki, pisin putki ja jakauma kuudessa korissa.
  Pisteitä ei ole missään, koska artistipelissä ei ole pisteitä.
  Jakoteksti on Wordlen muotoa (🟩 osui, 🟨 numero lähellä, ⬛ ohi) ja
  se kootaan samasta `artistiVertaa()`:sta kuin ruudukko, ei DOM:ista
  luetuista väreistä. Arvattujen artistien nimet ja sarakeotsikot
  jäävät pois: jaettu tulos ei saa paljastaa vastaanottajalle mitä
  ruudut tarkoittavat ennen kuin hän on itse pelannut.
- `state`-olio on nyt yhden pelin muotoinen (rounds, at, score). Kannattaa
  miettiä kumpi on halvempi: erillinen tila artistipelille vai yhteinen.
