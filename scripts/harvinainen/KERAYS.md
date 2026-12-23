# Harvinaisimman datankeruu

Harvinaisin on Krillionin kaltainen musiikkipeli: "Nimeä brittiläinen yhtye",
pelaaja kirjoittaa vastauksen, ja pisteet tulevat siitä, kuinka harva muu
keksii saman oikean vastauksen. Peli tarvitsee tuhansia kysymyksiä ja
jokaiseen kattavan listan hyväksyttyjä vastauksia.

Jokainen keruu tuottaa yhden tiedoston `scripts/harvinainen/data/kerays/<aihe>.json`
ja sen tekevän skriptin `scripts/harvinainen/kerays/<aihe>.py`.
`tee_peli.py` yhdistää ne peliin. Tarkista tiedosto aina:

    python3 scripts/harvinainen/tarkista_kerays.py scripts/harvinainen/data/kerays/<aihe>.json

## Tiedostomuoto

```json
{
  "aihe": "maat",
  "lahteet": ["Wikidata SPARQL", "en.wikipedia: List of ..."],
  "listat": {
    "maat-artistit": [
      {"n": "ABBA", "a": ["Abba"], "s": 154, "t": ["yhtye", "Q34", "g-pop", "v-1970"]}
    ]
  },
  "kysymykset": [
    {"id": "ruotsalainen-yhtye", "k": "Nimeä ruotsalainen yhtye", "l": "maat-artistit",
     "p": "maailma", "e": {"t": [["yhtye"], ["Q34"]]}}
  ]
}
```

- **Listan tunniste** `[a-z0-9-]`, alkaa aiheella (`maat-artistit`, `biisit-eppu-normaali`).
- **Rivi**: `n` nimi sellaisena kuin se näytetään pelaajalle (suomeksi, jos
  vakiintunut suomenkielinen nimi on; muuten alkuperäinen). `a` muut
  kirjoitusasut, joilla pelaaja voi vastata (englanninkielinen nimi, lyhenne,
  ilman artikkelia, oikea nimi taiteilijanimen rinnalla, yleinen suomennos).
  Pelkkää kirjainkoon tai tarkkeiden eroa ei tarvitse lisätä. `s` suosio:
  positiivinen luku, suurempi = useampi suomalainen pelaaja keksisi tämän.
  Vain listan sisäinen järjestys merkitsee. `t` tagit ehtoja varten:
  `[A-Za-z0-9_-]`, esim. `yhtye`, `nainen`, `mies`, maan Wikidata-id `Q34`,
  tyyli `g-metal`, vuosikymmen `v-1980`.
- **Kysymys**: `id` `[a-z0-9-]`, enintään 40 merkkiä, uniikki kaikissa
  keruissa (aloita aiheella, jos törmäys on mahdollinen). `k` suomeksi,
  muotoa "Nimeä ...". `l` lista. `p` paikka (alla). `e` ehto: `t` tagiryhmät
  (jokaisesta ryhmästä jokin tagi), `a` nimen alkukirjain pienellä
  (the-sana ohitetaan), `s` sana, joka nimessä pitää olla. Ehto voi puuttua.
- **Jokaiseen kysymykseen vähintään 30 sopivaa vastausta**, mieluummin
  satoja tai tuhansia. Pieni lista tekee pelistä tylsän: kaikki keksivät samat.
- **Paikka** `p`, yksi näistä. Päivän seitsemän kysymystä otetaan yksi
  kustakin paikasta:
  - `suomi`: suomalainen musiikki (artistit, yhtyeet, ohjelmat, festarit)
  - `maailma`: ulkomaiset artistit ja yhtyeet
  - `biisit`: tietyn artistin biisit tai albumit
  - `lajit`: soittimet, musiikkityylit, tanssit, musiikkitermit
  - `klassinen`: säveltäjät, teokset, oopperat, kapellimestarit
  - `tapahtumat`: euroviisut, kilpailut, festivaalit, palkinnot, levy-yhtiöt,
    elokuvamusiikki, musikaalit
  - `kirjain`: alkukirjainkysymykset ("Nimeä ulkomainen yhtye, jonka nimi
    alkaa B-kirjaimella")

## Kattavuus on tärkeintä

Pelaaja keksii oikean vastauksen, jota listalla ei ole, ja saa "Ei löydy".
Se on pelin pahin virhe. Siksi:

- Kysy vain sellaista, jonka vastausjoukon saa lähes täydeksi.
- Älä tee ehtoa tiedosta, joka on lähteessä vajaa. Esim. Wikidatan
  tyylitieto (P136) puuttuu monelta artistilta: tyylikysymyksen lista on
  silloin "kaikki, joilla tyyli on merkitty", ja se tarkoittaa, että moni
  oikea vastaus puuttuu. Merkitse tällaiset kysymykset kenttään
  `"vajaa": true`, niin ne voidaan arvioida erikseen.
- Lisää aliakset huolella: "Beatles" = The Beatles, "Mozart" = Wolfgang
  Amadeus Mozart, "hiphop" = rap.
- Poista roska: kohteet, jotka eivät ole sitä mitä kysytään (mikrofoni ei
  ole soitin, Marilyn Monroe ei ole tunnettu muusikkona).

## Suosio on toiseksi tärkein

Pisteet lasketaan aluksi suosion avulla, kunnes pelaajien omia vastauksia on
kertynyt. Suosion pitää siis vastata sitä, mitä suomalainen pelaaja keksii,
ei maailmanlaajuista tunnettuutta. Hyviä mittareita: Wikipedia-
kieliversioiden määrä (sitelinks), iTunesin hakujärjestys Suomen
kaupassa, Wikidatan levytys- tai teosmäärä (P175, P86). Korjaa käsin
selvät virheet kärkipäässä.

## Lähteet ja säännöt

- **Wikidata SPARQL** (`query.wikidata.org`) toimii. Raskas kysely
  aikakatkeaa 60 sekunnissa: pilko (esim. ammatti tai maa kerrallaan).
  `GROUP BY` yhdessä `VALUES`-lauseen kanssa palauttaa tyhjää, laske itse.
  Kaikilla kohteilla ei ole suomenkielistä nimeä: käytä suomenkielisen
  artikkelin otsikkoa tai englanninkielistä nimeä.
- **en.wikipedia** raakateksti toimii:
  `https://en.wikipedia.org/w/index.php?title=<Sivu>&action=raw`.
- **fi.wikipedia** ja Wikidatan `wbsearchentities` palauttavat 429: älä käytä.
- **iTunes Search API** (`itunes.apple.com/search`, `lookup`), `country=fi`.
  Tulokset ovat suosiojärjestyksessä. Enintään noin 20 pyyntöä minuutissa.
- **MusicBrainz** (`musicbrainz.org/ws/2`), enintään 1 pyyntö sekunnissa,
  kuvaava User-Agent.
- User-Agent: `HittiSpotti/1.0 (https://hittispotti.fi; musiikkivisa)`.
- Välimuisti: `scripts/harvinainen/wd.py` (`hae`, `sparql`) tallentaa
  vastaukset hakemistoon `scripts/harvinainen/valimuisti/`, joten uusinta-ajo
  ei hae uudestaan.
- Älä käytä tiedostoa `artistit.json` (ArtistiSpotin data, ei saa vaikuttaa
  muuhun). `katalogi.json` (HittiSpotin biisit) saa käyttää.
- Älä tee git-committeja äläkä muokkaa muita kuin omia tiedostojasi.
- Älä keksi faktoja: data tulee lähteistä. Käsin saa korjata suosiota ja
  lisätä ilmeisiä kirjoitusasuja.

## Ei mielipidekysymyksiä

Kysymykseen pitää olla vastaus, jonka voi tarkistaa. "Nimeä yhteislaulu,
jonka kaikki osaavat", "Nimeä bilebiisi" tai "Nimeä syy lähteä keikalta"
ovat makuasioita: pelaaja ei voi tietää, mikä kelpaa. "Nimeä tuutulaulu",
"Nimeä virsi" ja "Nimeä kitaran osa" ovat hyviä.

Sama koskee epämääräisiä "Nimeä asia, joka liittyy ..." -kysymyksiä: niissä
melkein mikä vain käy. Kysy mieluummin jotain rajattua ("asia, joka on
äänitysstudiossa").

## Artistin biisit vain kaikkien tuntemilta

"Nimeä X:n biisi" on mahdoton, jos ei tiedä, kuka X on. Kysytään vain
artisteilta, jotka sekä nuoret että vanhat tuntevat. Lähinnä vanhemmille
tutut (Roxette, Smokie, Tapani Kansa, CMX) poistettiin joulukuussa 2026
(`korjaukset/z-oma.json`, `kysymys_pois`). Heidän biisinsä kelpaavat
edelleen muihin kysymyksiin.
