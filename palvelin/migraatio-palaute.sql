-- palaute: pelaajien vapaamuotoiset viestit (Palaute ja biisitoiveet).
-- Ei tunnisteita eikä IP-osoitteita. Viestissä voi olla sähköpostiosoite,
-- jos pelaaja kirjoitti sen itse saadakseen vastauksen. lahde kertoo, mistä
-- lomake avattiin ("valikko" tai "joulu", testisivulta alussa "testi:").
-- Rivit poistetaan vuoden jälkeen. Toistettavissa.
CREATE TABLE IF NOT EXISTS palaute (
  id      INTEGER PRIMARY KEY AUTOINCREMENT,
  paiva   TEXT NOT NULL,
  lahde   TEXT NOT NULL,
  laite   TEXT NOT NULL,
  teksti  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS palaute_paiva ON palaute (paiva);
