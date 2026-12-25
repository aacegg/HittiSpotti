# Yön swarmi: suunnitelma

Käyttäjä pyysi: swarmaa hänen nukkuessaan käyttörajaan asti ja uudestaan rajan nollauduttua.
Aja korkeintaan 3 agenttia kerrallaan ja käynnistä seuraava, kun edellinen valmistuu.
Alussa: `rm -rf scripts/harvinainen/valimuisti/peli; cp -r palvelin/harvinainen scripts/harvinainen/valimuisti/peli`.
Jokaiselle: "Lue scripts/harvinainen/swarmi/OHJE.md", oma tiedosto data/korjaukset/<nimi>.json (nimet s1-..., s2-...:
aakkosissa r:n jälkeen ja ennen z-oma.jsonia), yksi rajattu aihe.

Aiheet tärkeysjärjestyksessä (merkitse tehdyksi):
- [x] s1-elokuvat-tv: musiikkielokuvat, tanssielokuvat, elokuvat artisteista, musikaalit (suomenkieliset nimet), tv-musiikkiohjelmat
- [x] s2-suomivuodet: suomalaisten biisien vuosikymmenet ja puuttuvat suomalaiset hitit (katalogi.json, MusicBrainz; vihjeet swarmi/r7-biisit-fi.txt, tarkistettava)
- [x] s3-r8-kysymykset: uusien r8-kysymysten vastaukset: puhekieli, puuttuvat, järjestys, väärät
- [x] s4-laulut: laulut-*, teema-*, tilanne-*, kisat-vainelamaa: 40 vastausta kysymystä kohti, järjestys
- [x] s5-albumit: loput albumit ja vuodet MusicBrainzista, suomalaiset soundtrackit
- [x] s6-tarkistus: r6:n festivaalit ja keikkapaikat lähteistä (Härmärock, Valtteri, Elojazz, Bar Ruma, Brummi, Leipätehdas), levy-yhtiöt, oopperat, säveltäjät
- [x] s7-tavallinen-pelaaja: pelaa 200 satunnaista kysymystä kuin 15-, 35- ja 70-vuotias, 15 vastausta kuhunkin, korjaa hylätyt
- [x] s8-uusia: 40 uutta helppoa kysymystä (data/kerays/s8-uudet.json, id:t s8-, lisää s8- HELPOT- ja SANAKYSYMYS-ehtoihin)

Aamun kierros (kopio valimuisti/peli2, otettu 4. rakennuksesta):
- [x] t1-biisinimet: nimet-*, r8-biisi-*, s8-biisi-*: tutut suomalaiset ja ulkomaiset biisit, joilta puuttuu tagi
- [x] t2-tyylibiisit: ulkom-*, hitit-ulko-*, hitit-suomi-*: 60 tutuinta biisiä kysymystä kohti, puuttuvat ja järjestys
- [x] u1-nimet: nimeen perustuvat kysymykset täydennetty pelin omista listoista (aja, kun isot listat kasvavat)
- [x] t3-ihmiset: ihmiset-*, yhtye-*, maat-*, suomart-*, tyylien artistit: kuolleet, iät, kansalaisuudet, puuttuvat tutut nimet

t3:sta jääneet suomart-, artnimi- ja tyylien artistit tehtiin t4-artistit.py:llä. Kun t3-ihmiset.py ajetaan, aja sen jälkeen t3-maat.py.

Jokaisen kierroksen jälkeen: tee_peli.py, testit, swarmi/vertaa.mjs, commit, push ja palvelimen julkaisu
TESTISIVULLE. Ei koskaan mainiin. Aamulla lyhyt yhteenveto.

## Koepelin poistoehdotukset (käyttäjä hyväksyi 24.12., poistettu; kisat-masked-hahmo jätettiin)
- Kotiseutu: suomart-kuopio, suomart-lahtelainen, suomart-jyvaskyla, suomart-savo, suomi-koti-oulu, suomi-koti-turku
- Yhtyeen perustamisvuosikymmen: maat-brittiyhtye-1960..1990, maat-yhdysvaltalainen-yhtye-1960..1990
- Kirjaimet ja nimet: suomi-alku-u, suomi-alku-y, artnimi-samat-alkukirjaimet, uudet-etunimi-antti, uudet-etunimi-jari-jani, uudet-etunimi-anna-anne, uudet-artisti-titteli
- Muut: suomart-suomenruotsalainen, levyt-vari, kisat-masked-hahmo

## Tunnin swarmi 24.12. (porukkapelin jälkeen)
- v1-tuotanto (biisit artisteittain), v2-artistibiisit (aliakset, "Nimeä X:n biisi" -karsinta), v3-sanat1, v4-sanat2 (sanakysymykset),
  v5-suomiartistit (6 000 pientä suomalaista), v6-uudet (32 uutta kysymystä, 23 löyhää jätettiin pois z-omassa)
- järjestys: t4-artistit.py w1-jarjestys v2-jarjestys.txt v3-jarjestys.txt v4-jarjestys.txt v5-jarjestys.txt
- Kesken: Yön, Juicen, Leevien, Baddingin, Kotiteollisuuden, Fintelligensin ja Pyhimyksen tuotannot (Deezer näytti vain osan)

## 20 minuutin swarmi 24.12. klo 12.20-12.40 UTC
- x1-suomituotanto (MusicBrainz, 24 artistia), x2-tarkistus (väärät, kaksoiskappaleet, rumat nimet), x3-nuoret, x4-vanhemmat,
  x5-sanat, x6-uudet (25 kysymystä), x7-karjet; järjestys: t4-artistit.py y1-jarjestys x3-… x4-… x5-… x7-… x8-oma-jarjestys.txt
- Kesken: x1:stä puuttuvat Kirka, Paula Koivuniemi, Frederik, Loiri, Pikku G, Chisu, PMMP, Erin, Apulanta (`x1-suomituotanto.py hae` jatkaa)
- Ei käyty läpi: r8-sana ja arki vastauksilla kokeillen, s8-/r8-biisi-kärjet, alkukirjainkysymysten järjestys

## Swarmi 24.12. klo 12.50-13.17 UTC
- y2-suomituotanto (34 artistia), y3-kirjaimet, y4-sanat, y5-biisinimet, y6-vuosikymmenet; y7-katalogi palauttaa HittiSpotin biisien vuosikymmenet
- järjestys: t4-artistit.py y9-jarjestys y2-… y4-… y6-… y5-… y3-kirjaimet-jarjestys.txt (tukee nyt myös alkukirjainkysymyksiä)
- Älä aja y3-kirjaimet.py:tä uudelleen, kun valimuisti/peli2 on päivitetty

## Swarmi 24.12. klo 16.13-16.50 UTC
- ya1-artistit, ya2-biisit, ya3-uudet (37/55 kysymystä käyttöön, loput z-omassa pois), ya4-karjet; järjestys yb-jarjestys: ya4, ya1, ya2
- poistoehdotukset kerays/ya4-poistoehdotukset.txt: käyttäjä poisti 11 vaikeaa ja 18 albumikysymystä, muut jäävät
- Kesken: soul-, reggae-, kantri-, tanssi- ja diskobiisit vastauksilla kokeillen

## Swarmi 24.12. klo 17.25-17.52 UTC
- yc1-biisit (hitit-biisit yhteinen järjestys JSONin suosio-kentässä), yc2-kierrokset, yc3-uudet, yc4-faktat (Wikidata)
- järjestys yd-jarjestys: yc3, yc2-muut (ilman hitit-rivejä), yc1. Älä lisää hitit-rivejä järjestystiedostoihin: ne sekoittavat yhteisen järjestyksen
- tee_peli.py yhdistää saman biisin kirjoitusasut (in'/ing, wanna/want to)

## Swarmi 24.12. klo 21.12-22.10 UTC
- yf1-suomirock ja yf2-iskelmarap (30 000 suomalaista biisiä), yf3-ulkomaiset (32 000; aja yf3-rajaus.py, jos JSON tehdään uudelleen),
  biisisaannot.py (automaattinen: uusi biisi yhdelle yleiselle listalle riittää), yf5-tulkinnat (kysymysten muut tulkinnat)
- käyttäjän päätettävät rajatapaukset: kerays/yf5-huomiot.txt osa E
- kesken: MusicBrainz-täydennys (yf2-iskelmarap.py mb + kokoa; yf1 noin 100-150 artistia)

## Yö 25.12. (käyttäjä: swarmaa rajaan asti, jatka 4.11, tee loppuun, yhteenveto aamuksi)
Kierros 1 (02.57 alkaen): yh1-puuttuvat (MusicBrainz: suomalaisten vanhat levyt), yh2-kierrokset (kysymykset, joita yc2 ei pelannut),
  yh3-pisteet (tutut vastaukset alle 40 p), yh4-siivous (väärät osumat ja rumat nimet biisinimilistoilla)
Kierros 2 (04.13 alkaen): yh5-uudet (noin 40 helppoa kysymystä), yh6-artistit (artistilistojen aukot: puuttuvat nimet ja tagit),
  yh7-loppupeluu (uusi rakennus läpi eri-ikäisten vastauksilla), sitten kokoaminen
Kokoaminen: t4-artistit.py yi-jarjestys <yh*-jarjestys.txt, yh3 viimeisenä>, tee_peli.py, kärkivertailu, testit, commit, push, palvelimen ajo
Tiedostonimet yh*, jotta ne tulevat yg:n jälkeen ja ennen z-omaa. Ei hitit-rivejä järjestystiedostoihin paitsi yh3 (tarkistaa yhteisvaikutuksen).
Tehty 25.12. klo 10.40: yh1-yh6 koottu (yi-jarjestys: yh2-muut, yh3, yh4), yj-vuosikymmenet korjaa tuttujen biisien vuosikymmenet,
  nimien siistiminen yh4-nimet.py ja kirjoitusasujen yhdistys ilman välejä tee_peli.py:ssä, yh5:n kysymyksistä 38/46 käytössä

## Comeback-kysymykset 25.12. (käyttäjän idea)
- kerays/yk-comeback.py: yhtye-comeback ja yhtye-comeback-suomi (yhteinen lista comeback-artistit), säännöt tiedoston alussa
- lopettaneet-kysymys on nyt "ei ole enää toiminnassa" (käyttäjän idea): ratkaisee, onko yhtye nyt toiminnassa, ei comeback
- uuden kysymyksen tunnuksen pitää alkaa tee_peli.py:n HELPOT-listan alkuosalla, muuten kysymys putoaa pois ilman varoitusta

## Swarmi 25.12. iltapäivä (käyttäjä: SWARMAA)
- yl1-toiminnassa (comeback ja toiminnassa olevat), yl2-tapahtumat (Emmat, Vain elämää, iät ym. lähteistä), yl3-artistipisteet, yl4-biisipisteet,
  yl5 ja yl6 (pelaajina, kysymykset A ja B), yl7-uudet (uusia kysymyksiä), yl8-vaarat (väärät vastaukset, jotka peli hyväksyy)
- järjestys: t4-artistit.py ym-jarjestys <yl*-jarjestys.txt, yl3 ja yl4 viimeisinä>, sitten tee_peli.py
- koottu 25.12. klo 15.55: ym-jarjestys <yl5, yl4, yl3>, 14 uutta kysymystä (yl7-karsinta jätti 6 pois), yl9-oma käsin.
  t4-artistit.py tukee nyt e.s-kysymyksiä ("nimessä on sana metal"); aja se aina EDELLISEN rakennuksen päällä (git checkout palvelin/harvinainen), ei epäonnistuneen
