#!/usr/bin/env python3
"""Valmiit videot Cloudflare R2:een julkiseen osoitteeseen (vidIQ hakee ne sieltä).

    python3 video/julkaise.py --julkaisupaiva 2026-12-22
    python3 video/julkaise.py --julkaisupaiva 2026-12-22 --kuiva   ei latausta, tulostaa JSONin

Yöajo tekee klo 21.30 seuraavan päivän videot (.github/workflows/video.yml):
aamuvideo kuluvan pelipäivän biiseistä ja seuraavan päivän iltavideo.
Ylläpitäjä hyväksyy ne illalla, ja vidIQ julkaisee ne julkaisupäivänä.

Mitä tekee:
1. Tarkistaa, että output/:n aamuvideo on julkaisupäivää edeltävältä päivältä ja
   iltavideo julkaisupäivältä.
2. Lataa ne bucketin kansioon videot/. Nimessä on päivä, tyyppi ja pitkä
   satunnainen osa (32 tavua, 43 merkkiä), joten osoitetta ei voi arvata.
3. Kirjoittaa salaiseen, pysyvään osoitteeseen j/<R2_JSON_AVAIN>/julkaisut.json
   videoiden osoitteet, tyypin ja ehdotetun kuvatekstin. Osoite on salainen,
   koska aamuvideossa ovat vielä käynnissä olevan pelipäivän vastaukset.
4. Poistaa vanhan julkisen tanaan.json:n ja yli 14 päivää vanhat videot.

Ympäristömuuttujat (GitHubin secretit):
    R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_BUCKET,
    R2_JULKINEN_URL   bucketin julkinen osoite, esim. https://video.hittispotti.fi
    R2_JSON_AVAIN     pitkä satunnainen merkkijono JSONin polkuun

Loki voi olla julkinen, joten videoiden eikä JSONin osoitteita tulosteta.
Biisien tai artistien nimiä ei käsitellä lainkaan (video/TYYLI.md).
"""
import argparse
import hashlib
import json
import os
import re
import secrets
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

JUURI = Path(__file__).resolve().parent.parent
ULOS = JUURI / "output"
KANSIO = "videot/"
VANHA_TANAAN = "tanaan.json"     # ennen 21.12.2026 julkinen; poistetaan
JSON_NIMI = "julkaisut.json"
SAILYTYS_PAIVIA = 14

AAMU = re.compile(r"^hittispotti-paiva-(\d{4}-\d{2}-\d{2})\.mp4$")
ILTA = re.compile(r"^hittispotti-ilta-(\d{4}-\d{2}-\d{2})-(pikakierros|kumpi|artisti|unohdettu|vaikein)\.mp4$")

# Lyhyt kysymys tyypin mukaan; ei lukuja eikä vastauksia (video/TYYLI.md).
KYSYMYKSET = {
    "aamu": ["Tunnistatko eilisen biisit?", "Montako eilisen biiseistä tunnistat?"],
    "pikakierros": ["Montako tunnistat kuudesta?", "Ehditkö tunnistaa kaikki kuusi?"],
    "kumpi": ["Kumpi biisi on vanhempi?", "Tiedätkö, kumpi julkaistiin ensin?"],
    "artisti": ["Tunnistatko artistin?", "Kenen biisejä nämä ovat?"],
    "unohdettu": ["Muistatko tämän hitin?", "Muistatko vielä tämän?"],
    "vaikein": ["Tunnistatko viikon vaikeimman?", "Pystytkö parempaan kuin muut?"],
}
PERUSTAGIT = ["#hittispotti", "#suomimusiikki", "#musavisa", "#tunnistabiisi"]
TYYPPITAGI = {
    "aamu": "#päivänbiisit", "pikakierros": "#pikakierros", "kumpi": "#kumpionvanhempi",
    "artisti": "#arvaaartisti", "unohdettu": "#unohdettuhitti", "vaikein": "#viikonvaikein",
}


def kuvateksti(tyyppi, pvm):
    """Kysymys + "Pelaa: hittispotti.fi" + 5 hashtagia. Variantti päivän mukaan, ei satunnainen."""
    vaihtoehdot = KYSYMYKSET[tyyppi]
    i = int(hashlib.sha1(f"{pvm}-{tyyppi}".encode()).hexdigest(), 16) % len(vaihtoehdot)
    return f"{vaihtoehdot[i]} Pelaa: hittispotti.fi\n\n" + " ".join(PERUSTAGIT + [TYYPPITAGI[tyyppi]])


def loyda_videot(kansio):
    """[(aika, tyyppi, sisällön päivä, polku)] aamu ensin. Vain tämän ajon perusnimet."""
    out = []
    for p in sorted(kansio.glob("hittispotti-*.mp4")):
        if m := AAMU.match(p.name):
            out.append(("aamu", "aamu", m.group(1), p))
        elif m := ILTA.match(p.name):
            out.append(("ilta", m.group(2), m.group(1), p))
    for aika in ("aamu", "ilta"):
        if sum(1 for v in out if v[0] == aika) > 1:
            raise SystemExit(f"output/:ssa on useampi {aika}video; julkaisu vain yhdelle päivälle kerrallaan.")
    return sorted(out, key=lambda v: v[0])


def asiakas():
    import boto3
    from botocore.config import Config
    return boto3.client(
        "s3",
        endpoint_url=f"https://{os.environ['R2_ACCOUNT_ID']}.r2.cloudflarestorage.com",
        aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"],
        region_name="auto",
        config=Config(retries={"max_attempts": 5, "mode": "standard"}),
    )


def siivoa(s3, bucket, nyt):
    raja = nyt - timedelta(days=SAILYTYS_PAIVIA)
    vanhat = []
    for sivu in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix=KANSIO):
        vanhat += [o["Key"] for o in sivu.get("Contents", []) if o["LastModified"] < raja]
    for i in range(0, len(vanhat), 1000):
        s3.delete_objects(Bucket=bucket, Delete={"Objects": [{"Key": k} for k in vanhat[i:i + 1000]]})
    return len(vanhat)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--julkaisupaiva", required=True, help="päivä, jona vidIQ julkaisee videot (VVVV-KK-PP)")
    ap.add_argument("--kuiva", action="store_true", help="ei latausta: tulostaa JSONin esimerkkiosoitteilla")
    ap.add_argument("--kansio", default=str(ULOS), help="mistä videot haetaan (oletus output/)")
    args = ap.parse_args()

    videot = loyda_videot(Path(args.kansio))
    julk = date.fromisoformat(args.julkaisupaiva)
    odotettu = {"aamu": (julk - timedelta(days=1)).isoformat(), "ilta": julk.isoformat()}
    for aika, tyyppi, pvm, _ in videot:
        if pvm != odotettu[aika]:
            raise SystemExit(f"{aika}video on päivältä {pvm}, julkaisupäivälle {julk} odotettiin {odotettu[aika]}.")
    nyt = datetime.now(timezone.utc)
    if args.kuiva:
        perus, s3, bucket = os.environ.get("R2_JULKINEN_URL", "https://video.hittispotti.fi"), None, None
    else:
        puuttuu = [m for m in ("R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_BUCKET",
                               "R2_JULKINEN_URL", "R2_JSON_AVAIN") if not os.environ.get(m)]
        if puuttuu:
            print(f"::warning::R2-julkaisu ohitettu, secretit puuttuvat: {', '.join(puuttuu)}")
            return 0
        perus, s3, bucket = os.environ["R2_JULKINEN_URL"], asiakas(), os.environ["R2_BUCKET"]
    perus = perus.rstrip("/")

    tiedot = []
    for aika, tyyppi, pvm, polku in videot:
        avain = f"{KANSIO}{pvm}-{tyyppi}-{secrets.token_urlsafe(32)}.mp4"
        if s3:
            s3.upload_file(str(polku), bucket, avain, ExtraArgs={
                "ContentType": "video/mp4", "CacheControl": "public, max-age=86400"})
        tiedot.append({"aika": aika, "tyyppi": tyyppi, "pvm": pvm, "url": f"{perus}/{avain}",
                       "kuvateksti": kuvateksti(tyyppi, pvm), "koko_mt": round(polku.stat().st_size / 1e6, 1)})
        if s3:
            print(f"Ladattu {aika}video ({tyyppi}, {tiedot[-1]['koko_mt']} Mt).")

    julkaisut = {
        "julkaisupaiva": julk.isoformat(),
        "paivitetty": nyt.isoformat(timespec="seconds"),
        "videot": tiedot,
    }
    sisalto = json.dumps(julkaisut, ensure_ascii=False, indent=2) + "\n"
    if not s3:
        print(sisalto)
        return 0
    # Kirjoitetaan aina, myös tyhjänä: vanha JSON ei saa jäädä näyttämään edellisiä.
    avain = os.environ["R2_JSON_AVAIN"].strip()
    if len(avain) < 32 or not re.fullmatch(r"[A-Za-z0-9_-]+", avain):
        raise SystemExit("R2_JSON_AVAIN: vähintään 32 merkkiä, vain A-Z a-z 0-9 _ -.")
    s3.put_object(Bucket=bucket, Key=f"j/{avain}/{JSON_NIMI}", Body=sisalto.encode("utf-8"),
                  ContentType="application/json; charset=utf-8", CacheControl="no-store")
    print(f"{JSON_NIMI} päivitetty salaiseen osoitteeseen ({len(tiedot)} videota, julkaisupäivä {julk}).")
    s3.delete_object(Bucket=bucket, Key=VANHA_TANAAN)
    print(f"Poistettu {siivoa(s3, bucket, nyt)} yli {SAILYTYS_PAIVIA} päivää vanhaa videota.")
    if not tiedot:
        print("::warning::Yhtään videota ei löytynyt; julkaisut.json on tyhjä.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
