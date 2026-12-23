-- Harvinaisin-pelin vastausmäärät. Aja kerran olemassa olevaan kantaan
-- (julkaisu tekee sen automaattisesti, ks. .github/workflows/palvelin.yml).
-- Kaikki lauseet ovat toistettavia.
--
-- harv_vastaukset: montako kertaa kysymykseen on annettu mikäkin hyväksytty
-- vastaus, kaikkien päivien yhteismäärä. Kun sama kysymys tulee uudestaan,
-- harvinaisuus lasketaan kaikista aiemmista vastauksista. Pelaajista ei
-- tallenneta mitään: ei tunnistetta, ei aikaa, ei mitään mikä yhdistäisi
-- vastauksia toisiinsa.
--
--   kysymys  kysymyksen tunniste (palvelin/harvinainen/kysymykset.json),
--            testisivulla "testi:"-alkuinen, jotta kokeilut eivät sekoitu
--   vastaus  vastauksen tunniste
--   nimi     vastauksen nimi yleisimpien listaan
--   e        vastauksen ennuste (osuus) ennen oikeita vastauksia
--   n        montako kertaa vastaus on annettu
--
-- harv_tuntematon: vastaukset, joita peli ei tunnistanut, sellaisinaan.
-- Niistä ylläpitäjä näkee, mitä listoilta puuttuu. Rivit poistetaan 30
-- päivän jälkeen (scheduled palvelin/index.js:ssä).
CREATE TABLE IF NOT EXISTS harv_vastaukset (
  kysymys  TEXT NOT NULL,
  vastaus  TEXT NOT NULL,
  nimi     TEXT NOT NULL,
  e        REAL NOT NULL,
  n        INTEGER NOT NULL,
  PRIMARY KEY (kysymys, vastaus)
);
CREATE TABLE IF NOT EXISTS harv_tuntematon (
  kysymys  TEXT NOT NULL,
  teksti   TEXT NOT NULL,
  paiva    TEXT NOT NULL,
  n        INTEGER NOT NULL,
  PRIMARY KEY (kysymys, teksti)
);
-- harv_paiva: viime päivien hyväksytyt vastaukset päivittäin. Pisteisiin
-- lasketaan vain pelattavaa päivää aiemmat, jotta samasta vastauksesta saa
-- koko päivän samat pisteet. Yöajo siirtää vanhat tauluun harv_vastaukset.
CREATE TABLE IF NOT EXISTS harv_paiva (
  kysymys  TEXT NOT NULL,
  paiva    TEXT NOT NULL,
  vastaus  TEXT NOT NULL,
  nimi     TEXT NOT NULL,
  e        REAL NOT NULL,
  n        INTEGER NOT NULL,
  PRIMARY KEY (kysymys, paiva, vastaus)
);
-- harv_ilmoitus: hylätyt vastaukset, jotka pelaaja ilmoitti tulossivulla
-- oikeiksi. n = montako ilmoitusta. Ei pelaajatietoja. Rivit poistetaan 90
-- päivän jälkeen viimeisestä ilmoituksesta.
CREATE TABLE IF NOT EXISTS harv_ilmoitus (
  kysymys  TEXT NOT NULL,
  teksti   TEXT NOT NULL,
  paiva    TEXT NOT NULL,
  n        INTEGER NOT NULL,
  PRIMARY KEY (kysymys, teksti)
);
-- harv_tulos: päivän kokonaispisteiden jakauma kymmenen pisteen koreissa,
-- jotta pelaaja näkee, miten pärjäsi muihin verrattuna. Ei pelaajarivejä.
-- Rivit poistetaan 30 päivän jälkeen.
CREATE TABLE IF NOT EXISTS harv_tulos (
  paiva  TEXT NOT NULL,
  kori   INTEGER NOT NULL,
  n      INTEGER NOT NULL,
  PRIMARY KEY (paiva, kori)
);
-- Aiempien kokeiluversioiden taulut, ei enää käytössä.
DROP TABLE IF EXISTS harvinainen;
DROP TABLE IF EXISTS harv_maara;
