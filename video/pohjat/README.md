# Videopohjat

HittiSpotin TikTok-videoiden lähteet. Kansio ei mene julkaisuun
(`_config.yml`). Kaikki videot ovat 1080 x 1920, 30 fps.

Jokainen pohja on HTML-sivu, jossa on funktio `render(t)` ja vakio
`KESTO`. `tee.js` avaa sivun Playwrightilla, piirtää sen kuva kerrallaan
ja koostaa kuvat ffmpegillä. Ääni tehdään erikseen Pythonilla (numpy ja
scipy) ja yhdistetään lopuksi.

Turva-alue: TikTokin painikkeet ja tekstit peittävät yläreunan (y < 280),
alareunan (y > 1600) ja oikean reunan (x > 880, y 900-1680). Tärkeä
sisältö pidetään niiden sisäpuolella.

## Mainosvideot (`mainokset/`)

| Tiedosto | Video |
|---|---|
| `a.html` | hittispotti-01-paivan-biisit |
| `b.html` | hittispotti-02-kaverihaaste |
| `c.html` | hittispotti-03-artistispotti |
| `d.html` | hittispotti-07-kysy-ideoita |

`kuvat/` on pelin kuvakaappauksia, joita videot näyttävät puhelimen
ruudulla. `aanet.py` syntetisoi musiikin ja tehosteet (`a.wav` ...).

    cd video/pohjat/mainokset
    python3 aanet.py                      # a.wav, b.wav, c.wav, d.wav
    node tee.js a.html a-kuva.mp4
    ffmpeg -i a-kuva.mp4 -i a.wav -c:v copy -af loudnorm=I=-14:TP=-1.5:LRA=11 \
      -ar 48000 -c:a aac -b:a 192k -shortest a-valmis.mp4

## Arvausvideot (`arvaus/`)

hittispotti-04-testi-1, -05-testi-2 ja -06-testi-3. Kolme biisiä per
video (Helppo, Keskitaso, Vaikea), jokainen jo pelatulta päivältä, jotta
tulevia päivän biisejä ei paljastu. Pätkät 0,1, 0,5 ja 2 s, kukin
kahdesti, sitten lähtölaskenta ja vastaus kansikuvan kanssa.

`biisit.json` on yhdeksän biisin lista, `pohja.html` videopohja ja
`aanet.py` ääniraita (esikuuntelupätkät ja lähtölaskenta).

    cd video/pohjat/arvaus
    python3 valmistele.py                 # testi-N.html, aani/, kannet/
    python3 aanet.py                      # testi-1.wav ... testi-3.wav
    node tee.js testi-2.html testi-2-kuva.mp4
    ffmpeg -i testi-2-kuva.mp4 -i testi-2.wav -c:v copy -af loudnorm=I=-14:TP=-1.5:LRA=11 \
      -ar 48000 -c:a aac -b:a 192k -shortest hittispotti-05-testi-2.mp4

## Automaattiset videot (`automaatti/`)

`paivittainen.html` on päivittäisen TikTok-arvausvideon pohja
(`python3 video/generoi.py paiva`, kuvaus `video/paivittainen.py`:ssä ja
taidossa `.claude/skills/hittispotti-video/SKILL.md`). Se ajetaan joka ilta
klo 20 jälkeen Suomen aikaa (useita ajastuksia) seuraavan päivän julkaisuja varten (`.github/workflows/video.yml`).

`ilta.html` on iltavideon pohja (`python3 video/generoi.py ilta`, kuvaus
`video/ilta.py`:ssä). Tyyppi vaihtuu päivittäin; se ajetaan samassa yöajossa.

`teaser.html` on päivän teaserin pohja (`python3 video/generoi.py teaser`).
