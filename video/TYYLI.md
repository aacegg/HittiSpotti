# HittiSpotin videoiden tyylisäännöt

Nämä koskevat kaikkia HittiSpotin videoita: mainoksia, arvausvideoita ja
automaattisia päivän videoita (`video/generoi.py`, `video/pohjat/`).
Säännöt tulevat ylläpitäjän palautteesta ja TikTokista mitatusta.

## Ulkoasu: ei tekoälyn tunnusmerkkejä

Videoiden ei pidä näyttää tekoälyllä tehdyiltä. Yksittäinen kohta ei vielä
ratkaise, mutta kolme tai neljä yhdessä paljastaa tekotavan heti.

1. **Ei korostettua sanaa otsikossa.** Otsikko on yhtä väriä, eikä siinä
   ole yhtä sanaa eri värillä tai kursiivilla (`<em>`-korostus).
   Väriä saa käyttää sisällössä, jolla on merkitys, esimerkiksi
   vaikeustason värinä tason nimen ja napin kohdalla.
2. **Ei pieniä harvennettuja versaaleja** otsikoiden yläpuolella, ei
   pillerimäisiä merkkejä, ei sykkiviä pisteitä eikä monospace-koristeita.
3. **Ei värillistä raitaa laatikon reunassa**, ellei raita tarkoita jotain
   (esimerkiksi valittu tai varoitus).
4. **Ei keskipistettä " · "** näkyvässä tekstissä eikä ajatusviivaa (—).
5. **Ei yhden korostusvärin hehkua tummalla pohjalla.** HittiSpotin väreinä
   käytetään viittä tasoväriä yhdessä, ei yhtä neonväriä.
6. **Fontti on Bricolage Grotesque** repon `fonts/`-kansiosta. Ei Interiä.

## Värit

| | |
|---|---|
| Tausta | `#0a0908` |
| Nostettu pinta | `#14120f` |
| Teksti | `#f2ebdf` |
| Toissijainen teksti | `#a99f91` |
| Helppo | `#5ecf9a` |
| Keskitaso | `#bcd14a` |
| Vaikea | `#f5b32e` |
| Mestari | `#ff8a4c` |
| Mahdoton | `#ff5f6d` |

## TikTokin turva-alue

Video on 1080 x 1920. TikTokin painikkeet ja tekstit peittävät nämä
alueet, joten niihin ei laiteta mitään tärkeää:

- yläreuna: y < 280 (välilehdet)
- alareuna: y > 1600 (kuvaus ja tilinimi)
- oikea reuna: x > 880, kun y on 900–1680 (tykkäys-, kommentti- ja jakonapit)

Pidä tekstit myös vähintään 100 px vasemmasta reunasta, koska puhelin rajaa
kuvaa sivuilta hieman.

## Ääni

- **Ei klikkaus- eikä kilahdusääniä.** Pelaajat pitivät niitä ärsyttävinä.
  Hiljainen lähtölaskenta käy.
- Pätkät alkavat samasta kohdasta kuin pelissä: alun hiljaisuus ohitetaan
  samalla kynnyksellä kuin `app.js`:n `findAudioStart`.
- Eri vuosikymmenten biisit tasataan samaan voimakkuuteen.

## Tekstit ja tempo

- Suomea, puhekieltä ja selkeitä lauseita. Ei englanninkielisiä fraaseja.
- Tekstin pitää ehtiä lukea: mieluummin hitaampi kuin liian nopea.
  Mainosvideoita hidastettiin 30 %, koska tekstejä ei ehtinyt lukea.

## Spoilerit

- **Älä tulosta päivän biisien tai artistien nimiä** lokiin tai
  tiedostonimiin. Ajojen lokit voivat olla julkisia.
- Videoissa, joissa vastaus näytetään, käytetään vain **menneitä päiviä**
  (`arkisto.json`). Tänään pelattavat ja tulevat päivät eivät näy
  vastauksina missään.
- ArtistiSpotin artisteja ei näytetä videoissa eilisestä 90 päivän
  päähän (pelin oma arvonta, `video/artistispotti.mjs`), eikä niitä
  tulosteta koskaan lokiin tai tiedostonimiin.

## Biisivalinta arvausvideoihin

Biisien pitää olla laajasti tunnettuja. Valitse Helppo-, Keskitaso- ja
Vaikea-tasoilta biisit, jotka pelaajat ovat tunnistaneet parhaiten, ja
sekoita vuosikymmeniä, jotta video puhuttelee eri-ikäisiä.
