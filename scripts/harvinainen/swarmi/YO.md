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
- [ ] s4-laulut: laulut-*, teema-*, tilanne-*, kisat-vainelamaa: 40 vastausta kysymystä kohti, järjestys
- [ ] s5-albumit: loput albumit ja vuodet MusicBrainzista, suomalaiset soundtrackit
- [ ] s6-tarkistus: r6:n festivaalit ja keikkapaikat lähteistä (Härmärock, Valtteri, Elojazz, Bar Ruma, Brummi, Leipätehdas), levy-yhtiöt, oopperat, säveltäjät
- [ ] s7-tavallinen-pelaaja: pelaa 200 satunnaista kysymystä kuin 15-, 35- ja 70-vuotias, 15 vastausta kuhunkin, korjaa hylätyt
- [ ] s8-uusia: 40 uutta helppoa kysymystä (data/kerays/s8-uudet.json, id:t s8-, lisää s8- HELPOT- ja SANAKYSYMYS-ehtoihin)

Jokaisen kierroksen jälkeen: tee_peli.py, testit, swarmi/vertaa.mjs, commit, push ja palvelimen julkaisu
TESTISIVULLE. Ei koskaan mainiin. Aamulla lyhyt yhteenveto.
