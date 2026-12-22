-- Harvinaisuuspelin vastausmäärät. Aja kerran olemassa olevaan kantaan
-- (julkaisu tekee sen automaattisesti, ks. .github/workflows/palvelin.yml).
--
-- Yksi rivi jokaista päivän tehtävän eri vastausta kohti: montako pelaajaa
-- antoi juuri sen vastauksen. Vastauksen harvinaisuus lasketaan tästä
-- pelaajan selaimessa. Pelaajista ei tallenneta mitään: ei tunnistetta,
-- ei aikaa, ei mitään mikä yhdistäisi vastauksia toisiinsa.
--
--   paiva    "2026-12-22", testisivulla "testi:2026-12-22", jotta
--            kokeilut eivät sekoitu oikeisiin lukuihin
--   tehtava  päivän tehtävän järjestysnumero 0-6
--   vastaus  vastauksen tunniste (biisin id, artistin tunniste ...)
--   n        montako kertaa vastaus on annettu
--
-- Rivit poistetaan 30 päivän jälkeen (scheduled palvelin/index.js:ssä).
CREATE TABLE IF NOT EXISTS harvinainen (
  paiva    TEXT NOT NULL,
  tehtava  INTEGER NOT NULL,
  vastaus  TEXT NOT NULL,
  n        INTEGER NOT NULL,
  PRIMARY KEY (paiva, tehtava, vastaus)
);
