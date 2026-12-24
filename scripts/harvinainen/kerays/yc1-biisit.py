#!/usr/bin/env python3
"""Biisikysymysten hylätyt oikeat vastaukset -> data/korjaukset/yc1-biisit.json.

LISAA: "lista": "sija nimi|alias|alias; ..."   ALIAS: "lista": "nimi=alias|alias; ..."
Järjestys on erikseen yc1-biisit-jarjestys.txt:ssä. Jo listalla olevat ohitetaan."""
import json, sys
from pathlib import Path
T = Path(__file__).resolve().parent
sys.path.insert(0, str(T.parent))
from nimet import nrm  # noqa: E402

LISAA = {
 "ulkom-tyttobandibiisi": "90 One Fine Day; 95 Finally Found; 95 In for a Penny, In for a Pound|in for a penny; 45 Dancing in the Street; 90 He Loves U Not; 90 Blame It on the Weatherman|blame it on the weather man",
 "ulkom-poikabandibiisi": "95 Caught in the Middle; 60 Take On Me; 95 Like a Rose; 95 Around the World; 90 Let's Dance; 95 Maria; 80 We Will Rock You; 95 I Do (Cherish You)|I Do; 95 Liquid Dreams; 85 Summer Girls",
 "ulkom-grammy": "20 Stayin' Alive|staying alive; 25 I Will Survive; 8 Thriller; 40 Money for Nothing; 60 Because You Loved Me; 30 Gangsta's Paradise|gangstas paradise; 60 I'll Be Missing You; 50 Men in Black; 90 Elevation; 50 Lady Marmalade; 60 Survivor; 90 Ms. Jackson; 80 Hot in Herre; 70 Let's Get It Started; 80 Boom Boom Pow; 120 In My Place; 50 We Found Love; 110 Fuck You|Forget You; 70 Hey, Soul Sister; 90 Formation; 80 Padam Padam; 20 Golden; 25 Abracadabra; 40 Jolene; 40 Hurt; 90 Jackson; 45 Man! I Feel Like a Woman!; 60 Proud Mary; 90 Colors of the Wind; 60 Hey Ya!; 55 Gold Digger; 60 Stronger; 60 Sex on Fire; 50 Kiss; 70 Eleanor Rigby; 30 Eye of the Tiger; 40 Bring Me to Life; 60 Boulevard of Broken Dreams; 60 Addicted to Love; 70 Caribbean Queen (No More Love on the Run)|Caribbean Queen; 50 How Deep Is Your Love; 60 U Can't Touch This|cant touch this; 70 My Name Is; 50 The Real Slim Shady|slim shady; 90 Not Afraid; 90 99 Problems; 90 Work It; 90 Baby Got Back; 90 Gettin' Jiggy wit It; 90 Forgot About Dre; 90 Lean on Me; 60 Can't Stop the Feeling!; 70 Bad Blood; 80 No Time to Die; 90 I'll Never Love Again; 70 Don't Let Me Down; 90 Crawling; 95 B.Y.O.B.; 90 Don't Stand So Close to Me; 90 American Woman; 90 Fly Away; 90 Galvanize; 95 Electricity; 90 Suit & Tie; 90 Holy Grail; 95 Otis; 80 Lollipop; 95 Good Life; 80 What Goes Around... Comes Around; 80 Fast Car; 95 Janie's Got a Gun; 90 Livin' on the Edge; 95 Come into My World",
 "ulkom-soulbiisi": "150 Giving Him Something He Can Feel",
 "ulkom-reggaebiisi": "60 Double Barrel; 70 Now That We Found Love|now that we've found love; 60 Girlie Girlie; 90 Sweet and Dandy; 70 Tomorrow People; 90 Ring the Alarm; 60 Master Blaster (Jammin')|Master Blaster",
 "ulkom-kantribiisi": "40 Blanket on the Ground; 50 Cotton Fields|In Them Old Cottonfields Back Home; 70 Chicken Fried; 80 Big Bad John; 60 Sweet Dreams|sweet dreams of you; 95 Dixieland Delight; 90 Save a Horse (Ride a Cowboy)|save a horse; 20 Hurt|johnny cash hurt",
 "ulkom-hardrockbiisi": "150 Turn Up the Radio; 120 Calling Dr. Love|doctor love|dr love",
 "ulkom-metallibiisi": "150 March of Mephisto; 130 The Pursuit of Vikings|pursuit of vikings; 130 Black Metal; 150 A Fine Day to Die; 140 De Mysteriis Dom Sathanas; 110 Turbo Lover; 120 To Hell and Back",
 "ulkom-rapbiisi": "120 Hip Hop Hooray|hip hop hurray; 130 Teach Me How to Dougie|my dougie; 100 Ghetto Supastar (That Is What You Are)|ghetto superstar|Ghetto Supastar",
 "ulkom-tanssibiisi": "100 Wellerman; 110 Deep Down; 130 Eat Your Man; 80 From Paris to Berlin; 120 Exceeder; 130 Tokyo by Night; 90 Listen to Your Heart; 60 Everybody's Free (To Feel Good)|everybodys free; 100 Epic; 80 Castles in the Sky; 70 Calabria; 110 Five Hours; 90 Cola; 45 The Power|i've got the power|i got the power; 90 My Heart Goes Boom (La Di Da Da)|my heart goes boom; 90 Push the Feeling On|push the feeling; 130 Ayla; 110 Café del Mar; 110 Mwaki; 130 Big Fun; 120 Good Life; 120 Turn On the Lights again..|turn on the lights again|turn on the lights",
 "ulkom-diskobiisi": "90 Every 1's a Winner; 90 Let's All Chant; 90 The Best Disco in Town; 110 It's a Disco Night (Rock Don't Stop)|it's a disco night; 100 Easy Lady; 110 In the Bush; 40 I'm So Excited; 75 Boogie Oogie Oogie; 40 I Was Made for Lovin' You|i was made for loving you; 85 Love's Theme; 80 Supernature; 60 Que Sera Mi Vida|que sera mi vida if you should go; 60 Dolce Vita; 70 Happy Children; 60 Boys (Summertime Love)|boys boys boys|boys summertime love; 60 You're a Woman; 60 Sing It Back; 50 Lady (Hear Me Tonight)|lady hear me tonight; 60 About Damn Time; 45 Let's Dance",
 "ulkom-popbiisi": "80 Y.M.C.A.; 110 Too Sweet; 130 Sailor Song; 85 Video Killed the Radio Star",
 "ulkom-rockbiisi": "300 Semi-Charmed Life; 250 Wooly Bully; 350 Hang On Sloopy; 180 Rock and Roll Music|rock n roll music",
 "ulkom-espanjankielinen": "70 Gitana; 90 Zumba; 90 El tiburón; 80 Un año de amor; 95 Contigo aprendí; 95 Yo no sé mañana; 85 Dale Don Dale; 70 Rompe; 80 Héroe; 65 Te felicito; 30 Y viva España|eviva espana|viva espana|que viva espana|e viva espana; 95 Mujer contra mujer; 60 El humahuaqueño|carnavalito; 95 El toro y la luna; 60 La colegiala|colegiala; 90 Tacones rojos; 80 Dura; 95 La bebé|la bebe; 95 Bebe dame; 80 Vaina loca",
 "ulkom-saksa-biisi": "30 Axel F|crazy frog; 95 Skandal im Sperrbezirk; 95 Sternenhimmel; 95 Goldener Reiter; 95 Bochum; 95 Nur ein Wort; 110 Tanz der Moleküle; 100 Fred vom Jupiter; 80 Fiesta Mexicana; 95 Barbaras Rhabarberbar; 90 Roller; 70 Layla",
 "ulkom-kanada-biisi": "110 Working for the Weekend; 80 Seasons in the Sun",
 "ulkom-brittibiisi": "200 Agadoo",
 "laulut-elo-biisit": "45 Thunderstruck; 150 Goodbye Horses",
 "perinne-biisit-ulk": "30 Dance with Somebody #ruotsi; 60 Stad i ljus #ruotsi; 60 Take Me to Your Heaven #ruotsi; 70 Öppna landskap #ruotsi; 70 Flickorna i Småland #ruotsi",
 "teema-eurodance-biisi": "50 My Oh My; 70 The Riddle; 60 Lick It; 70 Maximum Overdrive; 90 Give It Up; 80 Rhythm of Love; 60 Kiss (When the Sun Don't Shine)|when the sun don't shine; 60 Too Much of Heaven; 60 Mortal Kombat|Techno Syndrome (Mortal Kombat); 90 In the Mix",
}
ALIAS = {
 "ulkom-tyttobandibiisi": "Stop=stop right now; 2 Become 1=two become one|2 becomes 1; Please Mr. Postman=mr postman; Independent Women, Pt. 1=independent women part 1",
 "ulkom-poikabandibiisi": "Everybody=backstreets back|everybody backstreets back; Back for Good=back 4 good; I Want It That Way=want it that way",
 "ulkom-grammy": "Nel blu, dipinto di blu (Volare)=volare; Flashdance... What a Feeling=what a feeling|flashdance; everything i wanted=everything i ever wanted",
 "ulkom-soulbiisi": "Halo=beyonce halo; Respect=r e s p e c t; (Sittin' On) The Dock of the Bay=dock of the bay",
 "ulkom-reggaebiisi": "Sweat (A La La La La Long)=alalalala long|a la la la la long|girl i want to make you sweat|i want to make you sweat; It Wasn't Me=wasn't me; Angel=shaggy angel; Red Red Wine=red wine",
 "ulkom-kantribiisi": "9 to 5=nine to five; Take Me Home, Country Roads=kantri roads|country road; Hurt=johnny cash hurt",
 "ulkom-hardrockbiisi": "I Wanna Be Somebody=wasp i wanna be somebody; Crazy Crazy Nights=kiss crazy nights; Jump=van halen jump; Smoke on the Water=smoke on water; Thunderstruck=thunder struck",
 "ulkom-metallibiisi": "The Sound of Silence=disturbed sound of silence; Bodies=let the bodies hit the floor; Enter Sandman=enter the sandman; One=metallica one; Fear of the Dark=fear of dark; The Number of the Beast=666|six six six; Sonne=rammstein sonne; Du hast=du hast mich",
 "ulkom-rapbiisi": "Stan=eminem stan; In da Club=in the club; The Real Slim Shady=slim shady; Fe!n=travis scott fein|fein; Anxiety=doechii anxiety; Candy Shop=50 cent candy shop",
 "ulkom-tanssibiisi": "Kernkraft 400=zombie nation; Alone=marshmello alone; 9 PM (Till I Come)=till i come; Gonna Make You Sweat (Everybody Dance Now)=everybody dance now|gonna make you sweat; Levels=avicii levels; Get Lucky=daft punk get lucky",
 "ulkom-diskobiisi": "Gimme! Gimme! Gimme! (A Man After Midnight)=abba gimme gimme|gimme gimme; It's Raining Men=raining men; Disco Inferno=burn baby burn; Shake Your Body=shake your body down to the ground; Da Ya Think I'm Sexy?=do ya think i'm sexy|do you think i'm sexy; Can't Get Enough of Your Love=cant get enough of your love babe",
 "ulkom-popbiisi": "Never Gonna Give You Up=rick roll|rickroll|rick rolled|never going to give you up; Hello=hello from the other side|adele hello; ...Baby One More Time=hit me baby one more time",
 "ulkom-rockbiisi": "Smells Like Teen Spirit=teen spirit; I Love Rock 'n' Roll=i love rocknroll|i love rock and roll; Born in the U.S.A.=born in usa; Numb=ive become so numb; What's Up?=4 non blondes; Another Brick in the Wall=the wall|we dont need no education",
 "ulkom-espanjankielinen": "La camisa negra=camisa negra; DtMF=debi tirar mas fotos",
 "ulkom-saksa-biisi": "99 Luftballons=neunundneunzig luftballons|99 ilmapalloa|99 punaista ilmapalloa; Dschinghis Khan=tshingis khan|tsingis khan|dzingis khan; Tage wie diese=an tagen wie diesen; Around the World (La La La La La)=around the world",
 "ulkom-kanada-biisi": "Sorry=justin bieber sorry; Sk8er Boi=skater boy|skater boi; My Heart Will Go On=titanic|titanicin tunnari; Baby=justin bieber baby",
 "ulkom-brittibiisi": "Never Gonna Give You Up=rick roll|rickroll|rick rolled; Hello=adele hello|hello from the other side; Tubthumping=i get knocked down; Back in the U.S.S.R.=back in ussr|back in the ussr; Another Brick in the Wall=we dont need no education",
 "hitit-biisit": "Vuonna '85=vuosi 85; Never Gonna Give You Up=rick roll|rickroll|rick rolled; Mambo No. 5=mambo number five|mambo no five; My Heart Will Go On=titanic biisi|titanicin biisi; Mikan faijan BMW=bmw|mikan faijan bemari; Born in the U.S.A.=born in usa; Moottoritie on kuuma=moottoritie; Smells Like Teen Spirit=teen spirit; Timantit on ikuisia=timantit ovat ikuisia; Hello=hello from the other side; Blue (Da Ba Dee)=im blue da ba dee",
 "perinne-biisit-fi": "Vuonna '85=vuosi 85; Mikan faijan BMW=bmw|mikan faijan bemari; Moottoritie on kuuma=moottoritie; Timantit on ikuisia=timantit ovat ikuisia",
 "laulut-elo-biisit": "Eye of the Tiger=eye of tiger; My Heart Will Go On=titanic biisi|titanicin biisi; Let It Go=frozen biisi",
 "perinne-biisit-ulk": "Sign=ace of base the sign|the sign; The Look=roxette the look; It Must Have Been Love=it must been love",
 "ulkom-usa-biisi": "Born in the U.S.A.=born in usa; Stronger (What Doesn't Kill You)=what doesnt kill you|stronger what doesnt kill you; Flowers=miley cyrus flowers",
 "teema-eurodance-biisi": "The Power=i got the power|i've got the power; Lollipop=candyman|lollipop candyman; Gonna Make You Sweat=everybody dance now|gonna make you sweat everybody dance now; Shut up=shut up and sleep with me; Short Dick Man=short short man; Saturday Night=dadada saturday night; We Like to Party=vengabus|the vengabus is coming; Axel F=crazy frog",
}
POIS = {"ulkom-espanjankielinen": ["Te Felecito"], "ulkom-kanada-biisi": ["Seasons in the Sun / Put the Bone In"],
        "ulkom-kantribiisi": ["Sweet Dreams (Are Made Of This)"]}

J, huom = {"lisaa": {}, "alias": {}, "pois": POIS}, []
D = T.parent / "valimuisti/peli2"
for lid in dict.fromkeys([*LISAA, *ALIAS]):
    rivit = [r for f in (sorted((D / lid).glob("*.json")) or [D / f"{lid}.json"]) for r in json.loads(f.read_text())]
    avain = {r[0]: r[2] for r in rivit}
    nimi = {nrm(r[2]): r[2] for r in rivit}
    ilman = {n for x in POIS.get(lid, []) for n in [x]}
    pop = {r[2]: r[3] for r in rivit}
    for x in LISAA.get(lid, "").split(";"):
        if not x.strip(): continue
        sija, x = x.strip().split(" ", 1)
        x, _, tagi = x.partition(" #")
        n, *a = x.split("|")
        k = nrm(n)
        if k in nimi and nimi[k] not in ilman:
            for y in a:
                if nrm(y) not in avain: J["alias"].setdefault(lid, {}).setdefault(nimi[k], []).append(y)
            continue
        for y in (k, *map(nrm, a)):
            if y in avain and avain[y] not in ilman: huom.append(f"{lid}: {n}: asu {y!r} on jo: {avain[y]}")
        a = [y for y in a if nrm(y) != k and avain.get(nrm(y)) in (None, *ilman)]
        J["lisaa"].setdefault(lid, []).append({"n": n, "sijalle": int(sija), **({"a": a} if a else {}), **({"t": [tagi]} if tagi else {})})
        nimi[k] = n
    for x in ALIAS.get(lid, "").split(";"):
        if not x.strip(): continue
        n, a = x.strip().split("=")
        k = nrm(n)
        if k not in nimi and k in avain: k = nrm(avain[k])
        if k not in nimi: huom.append(f"{lid}: EI LISTALLA {n}"); continue
        for y in a.split("|"):
            v = avain.get(nrm(y))
            if v == nimi[k] or nrm(y) == k: continue
            if v: huom.append(f"{lid}: alias {y!r} on jo: {v}"); continue
            J["alias"].setdefault(lid, {}).setdefault(nimi[k], []).append(y)
# hitit-biisit: yksi yhteinen järjestys kaikille vuosikymmen-, listaykkös- ja duettokysymyksille
J["suosio"] = json.loads((T / "yc1-hitit-suosio.json").read_text())
(T.parent / "data/korjaukset/yc1-biisit.json").write_text(json.dumps(J, ensure_ascii=False, indent=1))
print("\n".join(huom)); print({a: sum(len(x) for x in b.values()) for a, b in J.items()})
