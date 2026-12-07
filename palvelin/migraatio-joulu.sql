-- Joulukalenterin sijoitus. Aja kerran olemassa olevaan kantaan (julkaisu
-- tekee sen automaattisesti, ks. .github/workflows/palvelin.yml).
--
-- joulu_pelaaja: yksi rivi pelaajaa kohti.
--   vuosi    kalenterin vuosi. Testisivun tulokset ovat omana vuotenaan
--            (9026), jotta ne eivät sekoitu oikeaan sijoitukseen.
--   pelaaja  satunnainen tunniste, jonka peli arpoo laitteelle. Ei yhdistä
--            mihinkään muuhun eikä sitä palauteta kenellekään.
--   summa    luukkujen pisteet yhteensä
--   luukut   lähetetyt luukut bitteinä, jottei samaa luukkua lasketa kahdesti
--   aika     viimeisin päivitys
--
-- joulu_kori: montako pelaajaa on kullakin sadan pisteen välillä. Sijoitus
-- lasketaan tästä jakaumasta, joten sitä varten ei tarvitse lukea kaikkia
-- pelaajarivejä.
--
-- Rivit poistetaan maaliskuussa, kun kalenteri on ollut kiinni kaksi
-- kuukautta (ks. scheduled palvelin/index.js:ssä).
CREATE TABLE IF NOT EXISTS joulu_pelaaja (
  vuosi    INTEGER NOT NULL,
  pelaaja  TEXT NOT NULL,
  summa    INTEGER NOT NULL,
  luukut   INTEGER NOT NULL,
  aika     INTEGER NOT NULL,
  PRIMARY KEY (vuosi, pelaaja)
);
CREATE TABLE IF NOT EXISTS joulu_kori (
  vuosi  INTEGER NOT NULL,
  kori   INTEGER NOT NULL,
  n      INTEGER NOT NULL,
  PRIMARY KEY (vuosi, kori)
);
