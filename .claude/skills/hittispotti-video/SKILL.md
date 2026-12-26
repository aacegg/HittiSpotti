---
name: hittispotti-video
description: HittiSpotin päivittäinen TikTok-arvausvideo (video/generoi.py paiva) ja muut videopohjat. Käytä kun käyttäjä haluaa tehdä, muokata, korjata tai tarkistaa HittiSpotin videoita, vaihtaa kertojan ääntä, repliikkejä, musiikkia, tehosteita, asettelua tai yöajoa (.github/workflows/video.yml).
---

# HittiSpotin videot

Lue ja noudata video/TYYLI.md ennen videotyötä.

## Mitä on olemassa

| Tiedosto | Tehtävä |
|---|---|
| `video/generoi.py` | Komentorivi: `paiva` (aamuvideo), `ilta` (iltavideo) ja `teaser` |
| `video/ilta.py` | Iltavideo: tyyppikierto, katalogipooli ilman pelin tulevia biisejä, pikakierros ja kumpi on vanhempi |
| `video/pohjat/automaatti/ilta.html` | Iltavideon pohja (sama ulkoasu kuin aamussa) |
| `video/paivittainen.py` | Päivittäisen videon logiikka: biisit, tilastokoukku, käsikirjoitus, aikajana, miksaus |
| `video/puhe.py` | Kertoja: ElevenLabs with-timestamps, välimuisti, hiljainen arvio ilman avainta |
| `video/renderoi.js` | Playwright piirtää pohjan kuva kerrallaan; tarkistaa turva-alueen ja keskityksen |
| `video/pohjat/automaatti/paivittainen.html` | Päivittäisen videon pohja (ulkoasu ja animaatiot) |
| `video/tee_tehosteet.py`, `video/aanet/` | ElevenLabs-tehosteet (jännite, paljastus, suhahdus), repossa valmiina |
| `video/pohjat/mainokset/aanet.py` | Syntetisoitu taustamusiikki (`kappale`) |
| `.github/workflows/video.yml` | Ajo klo 20 jälkeen Suomen aikaa (useita ajastuksia, myöhästynytkin tekee) seuraavan päivän videoille, mp4 artefaktiksi ja R2:een |
| `video/kuvateksti.py` | Kuvatekstit: 9 avausta + 8 kommenttipyyntöä per tyyppi, kierto julkaisupäivän mukaan (ei toistoa viikossa), päivän data ilman nimiä (`<video>.kuvateksti.json`) |
| `video/julkaise.py` | Videot Cloudflare R2:een (vidIQ hakee), salainen `j/<R2_JSON_AVAIN>/julkaisut.json`, yli 14 pv vanhat pois |

## Video lyhyesti

- 1080 x 1920, 30 fps. **Tavoite 20–25 s, enintään 30 s** (`KESTO_MAX`, ajo kaatuu jos ylittyy); Levyjahti-videoilla oma 45 s raja (`levyjahti.KESTO_MAX`). Ensimmäisen viikon tilastoissa katsojat lähtivät 12–18 s kohdalla, joten loppu ja kommenttikehote jäivät 30–44 s videoissa näkemättä. Ei lyhennettyjä varapolkuja, eikä puhetta koskaan pätkien aikana.
- **Koukku ensimmäiseen sekuntiin**: ei otsikkoruutua. Video alkaa joko kysymyksellä (ensimmäinen ruutu näkyy heti, kertoja kysyy) tai haasteella (iso luku ruudulla ja ääneen, pätkä heti perään). Otsikko tai tyyppi vain pienenä ylärivillä.
- Kommenttikehote aina lopussa, mutta lyhyenä (1–2 s, `LOPPU`).
- Kolme biisiä **eiliseltä** päivältä `scripts/arkisto.mjs`:n `menneet()`-funktiosta. Kuluvaa päivää ei koskaan käytetä.
- Koukku: oikea luku tilastopalvelimen julkisesta `/koonti`-koosteesta (osuus, joka tunnisti biisin 0,1 sekunnista; vähintään `TILASTO_MIN` = 30 kierrosta). Tilastobiisi soi viimeisenä. Ilman dataa koukku on geneerinen. **Lukuja ei koskaan keksitä.**
- Rakenne: haaste ("Vain X % tunnisti viimeisen!" isona ruudulla ja ääneen) → 3 × [0,1 s, 0,5 s, 2 s, 3-2-1, paljastus kansikuvalla] → tulostaulu (n. 2 s). Biisien väliin ei puhetta; numero ja taso ovat ylärivillä. Noin 25 s.
- Ensimmäinen pätkä soi viimeistään 2,5 s kohdalla (`ENSIMMAINEN_MAX`), tai 3,0 s jos koukun lukulause ei muuten mahdu.
- Kertoja Christoffer Weiss (`3OArekHEkHv5XvmZirVD`), malli `eleven_v3`. Puhuu koko videon, **ei koskaan pätkien päällä**: pätkät soivat aina yksin (tarkistus kaataa ajon).
- Vastaus luetaan lyhyesti: "<biisi>!" (artisti ja vuosi ruudulla). Repliikit arvotaan päivän siemenellä (sama päivä = sama video; `--siemen` vaihtaa).
- Osuudet samassa muodossa ruudulla ja puheessa (`paivittainen.osuus`): alle 1 % "Alle 1/100" / "alle yksi sadasta", 1–9 % "Vain 3/100" / "vain kolme sadasta", 10 % ja yli "Vain 18 %". Kuvatekstissä puheen muoto.
- Viikon vaikein vain päättyneiltä päiviltä pvm−7 … pvm−2 (`vaikein_paivat`): ei koskaan julkaisupäivän, ajopäivän eikä tulevien päivien biisiä. Testi `python3 testit/ilta-spoilerit.py`.
- Puheessa numerot sanoina (`puheeksi()`), "sekunnin kymmenyksestä"; ruudulla "0,1 sekunnista".
- Tekstitys sana kerrallaan kaistalla y 1385–1525, ei koukussa, paljastuksessa eikä tulostaulussa.
- Taustamusiikki −10 dB (`--musiikki hiljaa`, oletus), vaimenee puheen alle ja vaikenee pätkien ajaksi. Tehosteet 6 dB puhetta hiljempänä (`TEHOSTE_DB`), eivät koskaan pätkien aikana.

## Iltavideo

`python3 video/generoi.py ilta [--pvm VVVV-KK-PP] [--tyyppi kumpi]`, tulos
`output/hittispotti-ilta-<pvm>-<tyyppi>.mp4`. Tyyppi viikkorytmin mukaan (`tyyppi_paivalle`):
ma pikakierros, ti kumpi, ke artisti, to unohdettu, pe vaikein; la ja su vain parhaiten
toimivista (`VKL_TYYPIT`: pikakierros, kumpi, artisti, 26.12.2026 alkaen) niin, ettei sama tyyppi
ole koskaan kahtena päivänä peräkkäin (`tarkista_kierto` ajetaan joka kerta). Unohdettu ja
vaikein ovat siis kerran viikossa. Levyjahdin viikonloppuina toinen päivä on kumpi tai artisti.
Tehty: **pikakierros** (4 biisiä, tasot 1,2,2,3, 2,2 s pätkä, 1,2 s
arvausaika, kertoja sanoo biisin nimen, neljäs jätetään katsojalle ja pätkän jälkeen "Mikä biisi?
Kerro kommenteissa!"; alussa ensimmäisen biisin ruutu ja "Montako tunnistat?" tekstitettynä) ja **kumpi** (2 paria, 2,8 s
pätkät, 1,2 s arvausaika ilman puhetta, paljastus "Ykkönen!"/"Kakkonen!" ja vuodet ruudulla; otsikko ja
ensimmäinen pari näkyvät heti; vuosiero aikakauden mukaan: viimeiset 10 vuotta 1-4, 2000-luku 2-7, vanhemmat
3-12; kortit allekkain, vasemmalla kansi, oikealla iso vuosi, nimi ja artisti; vain vanhemman
vuosi värillä).
Vuosi on aina katalogin `year` kuten pelissä, ei iTunesin päivämäärä. `video/kokoelmat.py`
jättää kumpi-videosta pois biisit, joiden levy on kokoelma ja levyn vuosi sama kuin katalogin
vuosi (epäilyttävä vuosi); `python3 video/kokoelmat.py --lista` listaa ne ylläpitäjälle. Lisäksi **artisti** (3 saman artistin biisiä tasoilta 1-3, vaikein ensin, 3,2 s pätkät, välissä vain kerran "Tiedätkö jo?", sama
artisti ei 60 päivään, ArtistiSpotin artistit eilisestä +90 päivään pois `video/artistispotti.mjs`:llä,
jonka tulostetta ei koskaan näytetä), **unohdettu** ("Unohdettu hitti #N" `ILTA_ALKU`sta laskien; ylläpitäjä kertoo julkaisun
alkupäivän, siihen asti `None` ja numero aina 1, biisi vaihtuu silti,
taso 2-3, viimeistään 2012, merkkivuosi jos ikä on 10, 15, 20 ...) ja **vaikein** (viikon
pelipäivien biisi tasoilta 1-3, jonka 2 sekunnissa tai nopeammin tunnistaneiden osuus
(a0+a1+a2)/kierrokset on pienin; alussa ilman johdantoa "Vain X % tunnisti tämän!" isona ja ääneen, alla "kahdesta sekunnista. Tunnistatko sinä?", pätkä heti perään, noin 15–20 s; unohdetussa alussa "Muistatko tämän hitin?";
tilastot 10 tunnistetta kerrallaan).
Poikkeuspäivät (`POIKKEUKSET` ilta.py:ssä) ohittavat viikkorytmin: 24.12.2026 on
**joulupikakierros** torstain unohdetun tilalla (unohdettu siirtyy seuraavaan kertaan samalla
numerolla ja biisillä). Rakenne ja ajoitus kuin pikakierroksessa, biisit joulukalenterin
`joulu.json`:sta tunnisteina tiedostossa `video/joulupikakierros.json` (ehdokkaat paikoittain,
pelin tulevat ja eilinen ohitetaan), taso kalenterin oma, vuotta ei näytetä. Jos joulukalenteri on
auki (rajat app.js:stä), lopputaulussa ja kuvatekstissä maininta siitä. Nimiä ei tulosteta. Jouluinen ilme
(vihreä tausta, lumi, joulun väriset pylväät, tähti) ja oma syntetisoitu jouluinstrumentaali
(`aanet.joulukappale`); ruudulla näytettävän nimen voi korjata `kirjoitusasu`-avaimella.

**Levyjahti** (`video/levyjahti.py`, asetukset `video/levyjahti.json`) on oikeaa pelikuvaa:
`video/levyjahti-peli.mjs` nauhoittaa pelin (`harvinainen.html`) Playwrightilla puhelimen näkymässä
(360 x 540 @3x) kuva kerrallaan virtuaalikellolla, ja palvelinkutsut ajetaan `palvelin/index.js`:llä
muistissa olevaa kantaa vasten (ei tuotannon tilastoihin). Pelin fontti näytetään Androidin tapaan
Robotona (`video/fontit/`). Päälle vain tekstikerros `pohjat/automaatti/levyjahti-peli.js`
(ylätunniste, tekstitys, tilastot, loppukehote; turva-alue ja 40 px tarkistetaan, rike kaataa ajon).
Teaserit 4.-6.1.2027 (osat 1-3, ei osoitetta /levyjahti), julkaisuvideo 7.1. (julkaisut.json
`julkaisuaika` 19:00) ja 16.1. alkaen haaste joka viikonloppu, vuorotellen la/su. Haaste lukee
vastausmäärät D1:stä (CLOUDFLARE_API_TOKEN, CLOUDFLARE_ACCOUNT_ID, CLOUDFLARE_D1_ID), vain päättyneiltä
päiviltä (mieluiten >= 7 pv), ei tulevien 90 päivän kysymyksiä; yleisin ja osuus vastanneista,
harvinaisena tunnetuin Keräilykappale, joka tunnistuu kirjoitettuna suoraan (ei estolistalla, ei
sopimaton). Teaserit ja julkaisu käyttävät videon omia esimerkkikysymyksiä, jotka eivät ole pankissa.
Jos dataa ei ole, päivälle tehdään toinen tyyppi (`korvaava_tyyppi`). Vastauksia ei tulosteta lokiin.
Koevideo testisivun datalla: `--levyjahti-testi [--levyjahti-data tiedosto]` (ylätunniste "Testidata").

**Ääntäminen:** `video/aantaminen.json` vaihtaa nimet foneettiseen asuun vain puhesynteesille
(esim. Chisu -> Khisu); ruudulla ja tekstityksissä alkuperäinen. Vanhat puheet, joissa avain on
alkuperäisessä asussa, poistuvat välimuistista automaattisesti (`puhe.siivoa_valimuisti`).

Biisit katalogista (`katalogi.json`, ei täytebiisejä), pois pelin päivät tänään + 90 päivää
pelin omalla arvonnalla (`laskin`) ja eilinen päivä (aamuvideo). Vain 30 s esikuuntelujen
pätkiä. Kertoja, miksaus, tehosteet, 30 s raja ja tarkistukset samat kuin aamussa.

## Asettelu (pohja)

Yksi sarake x 200–880, keskikohta tasan x = 540. Sama pystyrytmi joka ruudussa:
ylätunniste y 355–425, pääelementti y 455–1355, kaista y 1385–1525. Animaatiot vain pystysuunnassa.
`renderoi.js` mittaa joka 1,5 s keskityksen (540 ± 5 px) ja tallentaa kaappaukset kansioon
`output/kaappaukset/<pvm>/` (iltavideo `output/kaappaukset/ilta-<pvm>-<tyyppi>/`); rike kaataa ajon.
Vierekkäiset kokonaisuudet (iltavideon parit, ruudukko) merkitään `.ryhma`-luokalla, jolloin
niiden keskitys mitataan laatikkona. Turva-alue tarkistetaan 1/3 s välein.

## Komennot

    # oikea video (vaatii ELEVENLABS_API_KEY:n)
    python3 video/generoi.py paiva
    python3 video/generoi.py paiva --pvm 2026-12-18 --siemen 2
    # vertailuversiot
    python3 video/generoi.py paiva --musiikki molemmat     # ilman musiikkia + -10 dB
    python3 video/generoi.py paiva --tehosteet molemmat    # tehosteilla + ilman
    # nopea kokeilu ilman ElevenLabsia (puheen ajat arvioidaan, ei ääntä)
    python3 video/generoi.py paiva --ei-puhetta

Tulos `output/hittispotti-paiva-<pvm>.mp4` (output/ on gitignoroitu). Välimuisti
`output/.valimuisti/` (puheet, esikuuntelut, kannet): samaa lausetta ei tilata kahdesti.

Pilviympäristössä: avain annetaan proxylle (verkkosalaisuus hostille api.elevenlabs.io,
otsake `xi-api-key`), ja komento ajetaan muodossa `ELEVENLABS_API_KEY=proxy-injected python3 ...`.
Tarvittavat hostit: audio-ssl.itunes.apple.com, itunes.apple.com, is1-ssl.mzstatic.com,
hittispotti-tilastot.hittispotti.workers.dev, api.elevenlabs.io.

## Muokkaaminen

- **Repliikit**: `kasikirjoitus()` paivittainen.py:ssä. Avauslauseen pitää toimia yksinään ja kestää n. 1,5 s.
- **Ajoitus ja välit**: `aikajana()`, vakiot `VALI`, `PATKAT`, `LOPPU`, `KESTO_MAX`, `ENSIMMAINEN_MAX`.
- **Ääni**: `ELEVENLABS_VOICE_ID` / `ELEVENLABS_MODEL` tai `OLETUSAANI` / `OLETUSMALLI` puhe.py:ssä. Kirjaston ääniin tarvitaan maksullinen ElevenLabs-taso (ammattikloonit Creator).
- **Tehosteet**: kehotteet `video/tee_tehosteet.py`; `--uudet` tekee kaikki uudestaan. Ei klikkaus- eikä kilahdusääniä.
- **Ulkoasu**: `paivittainen.html`. Pidä sarake, pystyrytmi ja turva-alue; aja video ja katso kaappaukset (`output/kaappaukset/<pvm>/`) ennen kuin näytät käyttäjälle.

## Tarkista aina ennen kuin näytät videon

1. Ajo meni läpi ilman `KESKITYS ... RIKE`- tai `TURVA-ALUE`-rivejä.
2. Katso kaappaukset itse (esim. ruudukoksi: `ffmpeg -pattern_type glob -i 'k-*.png' -vf "scale=270:-1,tile=8x3" ruudukko.png`).
3. Kesto ≤ 30 s (tavoite 20–25 s; Levyjahti ≤ 45 s) ja ensimmäinen pätkä ≤ 2,5 s, tai ≤ 3,0 s jos koukun lukulause ei muuten mahdu (tulostuu ajossa).
4. Lokiin ei tulostu biisien eikä artistien nimiä.

## Yöajo

`.github/workflows/video.yml` ajastetaan viidesti (17.07, 18.07, 18.37, 19.07 ja 19.37 UTC). Ajastettu
ajo tekee videot, kun se käynnistyy klo 20 jälkeen Suomen aikaa (myös myöhästyneenä yöllä tai aamulla
ennen klo 12) ja julkaisut.json:ssa ei vielä ole julkaisupäivää; klo 12-20 käynnistynyt ja jo tehty
lopettavat heti. GitHubin ajastus myöhästyy tunteja (22.12.2026 ei tullut lainkaan, 23.-24.12. vasta
klo 23.45-01.45); vidIQ julkaisee klo 22.01) ja tekee SEURAAVAN päivän videot: aamuvideon kuluvan pelipäivän biiseistä (`--pvm` tänään, tilastot ajohetkeen asti) ja julkaisupäivän iltavideon (`ilta --pvm` huominen; spoilerisuojat lasketaan siitä, ja kuluvan päivän biisit on suljettu). Ylläpitäjä hyväksyy julkaisut illalla. Mp4 ja kaappaukset tallentuvat artefaktiksi 30 päiväksi. Lopuksi `video/julkaise.py --julkaisupaiva` lataa videot R2:een satunnaisilla nimillä ja kirjoittaa salaiseen osoitteeseen `j/<R2_JSON_AVAIN>/julkaisut.json`:n (julkaisupaiva = huominen, osoitteet, tyyppi, kuvateksti). Osoite on salainen, koska aamuvideossa ovat käynnissä olevan pelipäivän vastaukset: videoiden eikä JSONin osoitteita tulosteta lokiin. Salaisuudet R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_BUCKET, R2_JULKINEN_URL ja R2_JSON_AVAIN; ilman niitä julkaisu ohitetaan. Käsiajo (Run workflow)
ottaa valinnaisen julkaisupäivän ja siemenen. Salaisuus `ELEVENLABS_API_KEY` repon asetuksissa;
ilman sitä ajo kaatuu (`--vaadi-puhe`) eikä tee hiljaista videota.

`video/`, `output/` ja `.claude/` eivät kuulu sivuston julkaisuun: `_config.yml` ja pisteellä
alkavien poisto pudottavat ne, ja `julkaise.yml`:n vahti kaataa julkaisun, jos ne livahtavat mukaan.
