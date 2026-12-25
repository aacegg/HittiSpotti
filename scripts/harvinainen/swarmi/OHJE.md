# Levyjahti: ohje datanhakijoille

Levyjahti on suomalainen musiikkipeli: "Nimeä suomalainen yhtye", pelaaja kirjoittaa
vastauksen 25 sekunnissa, ja harvinaisemmasta oikeasta vastauksesta saa enemmän pisteitä.
Pelaajat ovat TAVALLISIA suomalaisia, nuoria ja vanhoja, eivät musiikkiasiantuntijoita.
Repo: /home/user/SongSpot-Suomi. Lue ensin scripts/harvinainen/KERAYS.md (lähteet ja säännöt).

## Mitkä asiat ratkaisevat
1. OIKEA VASTAUS, JOTA PELI EI HYVÄKSY, on pelin pahin virhe. Keksi, mitä tavallinen ihminen
   kirjoittaisi (puhekieli, lyhenne, taivutus, suomennos, englanti, kirjoitusasut) ja kokeile.
2. SUOSIOJÄRJESTYS ratkaisee pisteet. Pisteet tulevat vastauksen SIJASTA kysymyksen listalla:
   sija 1 = 10 p, noin sija 50 = 50 p, noin 1000 = 95 p. Tuttu vastaus ei saa olla kaukana
   hännillä eikä tuntematon kärjessä. Järjestys = kuinka moni SUOMALAINEN keksisi vastauksen.
3. Ei vääriä vastauksia. Älä keksi faktoja: epävarma jätetään pois tai tarkistetaan lähteestä.

## Työkalu (lukee pelin kopiota, turvallinen)
    N=/home/user/SongSpot-Suomi/scripts/harvinainen/swarmi/peli.mjs
    node $N kysymykset [regex]          id | kysymys | lista ja ehto | vastausten määrä
    node $N karki <kysymys-id> [n]      n tunnetuinta sijajärjestyksessä [suosio]
    node $N kokeile <kysymys-id> "a;b"  kelpaako, miksi tulkitaan, pisteet
    node $N etsi <lista> "a;b"          onko nimi tai alias listalla, suosio ja tagit

## Tulos: scripts/harvinainen/data/korjaukset/<SINUN-TIEDOSTOSI>.json
    {"lisaa":   {"lista": [{"n": "Nimi", "sijalle": 25, "a": ["toinen asu"], "t": ["tagi"]}]},
     "alias":   {"lista": {"Nykyinen nimi täsmälleen": ["puhekielinen asu", "lyhenne"]}},
     "suosio":  {"lista": {"Nykyinen nimi täsmälleen": 123.4}},
     "pois":    {"lista": ["Väärä vastaus"]},
     "tagi_pois": {"lista": {"Nimi": ["tagi"]}},
     "teksti":  {"kysymys-id": "Parempi kysymysteksti"},
     "kysymys_pois": ["kysymys-id"]}
Vain tarvitsemasi avaimet. Avaimena on LISTAN nimi (esim. "suomalaiset"), ei kysymyksen id.
- "sijalle": uusi vastaus saa saman suosion kuin nykyinen vastaus sillä sijalla KOKO listalla.
- "suosio": aseta luku niiden vastausten väliin, joiden väliin nimi kuuluu (katso karki/etsi).
- "t": katso samanlaisten vastausten tagit etsi-komennolla ja anna samat. Ilman oikeita tageja
  vastaus ei kelpaa tagiehtoiseen kysymykseen. Jos vastaus on listalla mutta siltä puuttuu tagi,
  anna se "lisaa"-kohdassa samalla nimellä: tagit ja aliakset täydentyvät.
- Peli korjaa itse kirjoitusvirheet, kesken jääneet ja yhteen kirjoitetut vastaukset sekä
  osanimet ("hard rock halle", "mitallica", "mikko"). Niitä varten EI tarvita aliaksia.
- Kärkijärjestystä (noin 40 tunnetuinta) ei tehdä "suosio"-luvuilla vaan tiedostoon
  scripts/harvinainen/kerays/<SINUN-TIEDOSTOSI>-jarjestys.txt, rivi per kysymys:
      kysymys-id: tunnetuin; toinen; kolmas; ...
  Pääsessio ajaa ne lopuksi. Näytettyjä lukuja [..] ei saa kopioida "suosio"-kenttään.
Jos teet skriptin, tallenna se scripts/harvinainen/kerays/<sama-nimi>.py. Tarkista JSON lopuksi
(json.load) ja se, että jokainen "alias"/"suosio"/"pois"-nimi löytyy listalta täsmälleen.

## Kiellot
- OMA HAKEMISTO: aputiedostot vain hakemistoon scripts/harvinainen/valimuisti/<SINUN-NIMESI>/, ei scratchpadiin
  eikä /tmp-juureen (muiden agenttien tiedostot ovat ylikirjoittuneet).
- Biisin nimestä näkyviin kysymyksiin ("nimessä on ...", alkukirjain, kaksi sanaa) uusi biisi menee
  automaattisesti (biisisaannot.py), kun se on yhdellä yleisellä listalla (perinne-biisit-fi, perinne-biisit-ulk, hitit-biisit).
- Älä aja tee_peli.py:tä, älä tee git-komentoja, älä muuta muita kuin omia tiedostojasi.
- Älä käytä artistit.json:ia äläkä katso, mitkä kysymykset tulevat minäkin päivänä.
- Älä lähetä vastauksia pelin palvelimelle (workers.dev). Käytä vain työkalua.
- Lähteissä: vain julkiset rajapinnat KERAYS.md:n mukaan. fi.wikipedia ja iTunes estävät (429/403).
  Deezer (api.deezer.com) toimii ilman avainta. Käytä sitä vain, jos tehtävässäsi luvataan.
  User-Agent on aina "music-quiz-data/1.0". Ei henkilö- eikä projektitietoja pyyntöihin.
- Ei mielipidekysymyksiä eikä "asia, joka liittyy ..." -kysymyksiä. Ei asiantuntijakysymyksiä.
- Älä käynnistä omia aliagentteja. Kone on jaettu (4 ydintä): ei raskaita rinnakkaisajoja.
- KÄYTTÖRAJA VOI KATKAISTA TYÖN MILLOIN VAIN: tallenna tulostiedosto jo 10 minuutin kohdalla ja
  sen jälkeen noin joka viides työkalukutsu, aina ehjänä JSONina. Aloita tärkeimmistä kysymyksistä.
- Säästä käyttöä: tulosta vain tarvittava (cut, head), kokeile kymmeniä vastauksia yhdellä kutsulla.

## Lopuksi
Vastaa lyhyesti suomeksi: montako lisäystä/korjausta, 5 parasta esimerkkiä virheestä jonka
korjasit, ja mitä jäi epävarmaksi. Ei muuta.
