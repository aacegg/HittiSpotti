-- Harvinaisin-pelin vastausmäärät. Aja kerran olemassa olevaan kantaan
-- (julkaisu tekee sen automaattisesti, ks. .github/workflows/palvelin.yml).
-- Kaikki lauseet ovat toistettavia.
--
-- harv_maara: montako kertaa kysymykseen on annettu mikäkin hyväksytty
-- vastaus, kaikkien päivien yhteismäärä. Kun sama kysymys tulee uudestaan,
-- harvinaisuus lasketaan kaikista aiemmista vastauksista. Pelaajista ei
-- tallenneta mitään: ei tunnistetta, ei aikaa, ei mitään mikä yhdistäisi
-- vastauksia toisiinsa.
--
--   kysymys  kysymyksen tunniste harvinainen.json:sta, testisivulla
--            "testi:"-alkuinen, jotta kokeilut eivät sekoitu oikeisiin
--   vastaus  vastauksen tunniste harvinainen.json:sta
--   n        montako kertaa vastaus on annettu
--
-- harv_tuntematon: vastaukset, joita peli ei tunnistanut, sellaisinaan.
-- Niistä ylläpitäjä näkee, mitä listoilta puuttuu. Rivit poistetaan 30
-- päivän jälkeen (scheduled palvelin/index.js:ssä).
CREATE TABLE IF NOT EXISTS harv_maara (
  kysymys  TEXT NOT NULL,
  vastaus  TEXT NOT NULL,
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
-- Kokeiluversion päiväkohtainen taulu, ei enää käytössä.
DROP TABLE IF EXISTS harvinainen;
