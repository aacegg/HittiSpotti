"""Harvinaisimman keruu: elokuvista ja musikaaleista tutut laulut.

    python3 scripts/harvinainen/kerays/elokuvalaulut.py

Lähteet: MusicBrainz (soundtrack-julkaisujen raidat, suomenkieliset
Disney-levyt), en.wikipedian James Bond music -artikkeli sekä elokuva-,
soundtrack- ja musikaaliartikkelit
(kappaleluettelot), Academy Award for Best Original Song -luettelo,
Wikidata (sitelinks, suomenkieliset nimet).
Suosio: Wikidatan sitelinks + käsin annettu kärki suomalaisen pelaajan mukaan.
Tulos: scripts/harvinainen/data/kerays/elokuvalaulut.json
"""
import json, os, re, sys, time, hashlib, unicodedata, html, urllib.parse, urllib.request, urllib.error

HAK = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HAK))
import wd  # noqa: E402

ULOS = os.path.join(os.path.dirname(HAK), "data", "kerays", "elokuvalaulut.json")
LAHTEET = set()


def raaka(sivu, syv=0):
    u = "https://en.wikipedia.org/w/index.php?" + urllib.parse.urlencode({"title": sivu, "action": "raw"})
    p = os.path.join(wd.VM, hashlib.sha1(u.encode()).hexdigest() + ".json")
    if os.path.exists(p):
        t = json.load(open(p))["t"]
    else:
        t = None
        for yritys in range(4):
            try:
                req = urllib.request.Request(u, headers={"User-Agent": wd.UA})
                with urllib.request.urlopen(req, timeout=40) as r:
                    t = r.read().decode("utf-8")
                break
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    t = ""
                    break
                time.sleep(4 * (yritys + 1))
            except Exception:
                time.sleep(4 * (yritys + 1))
        if t is None:
            print("haku epäonnistui", sivu)
            return None
        json.dump({"t": t}, open(p, "w"))
        time.sleep(0.5)
    m = re.match(r"\s*#REDIRECT\s*\[\[([^\]|#]+)", t or "", re.I)
    if m and syv < 3:
        return raaka(m.group(1).strip(), syv + 1)
    if not t:
        return None
    LAHTEET.add("en.wikipedia: " + sivu)
    return t


def avain(x):
    x = unicodedata.normalize("NFD", str(x).lower().replace("&", " and ").replace("’", "").replace("'", ""))
    x = "".join(c for c in x if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", x).strip()


def puhdas(x):
    x = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>|<!--.*?-->", "", x, flags=re.S)
    x = re.sub(r"\{\{(?:nowrap|no wrap)\|([^{}]*)\}\}", r"\1", x, flags=re.I)
    x = re.sub(r"\{\{[^{}]*\}\}", "", x)
    x = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", x)
    x = re.sub(r"<[^>]+>|''+", "", x)
    return html.unescape(x).replace("\xa0", " ").strip()


ROSKA = re.compile(r"(?i)\b(suite|score|overture|entr'?acte|bows|exit music|opening titles?|end titles?|end credits|"
                   r"main titles?|finale|prologue|epilogue|interlude|underscore|dialogue|medley|reprise|"
                   r"scene change|playoff|instrumental|bonus track|megamix|untitled)\b")


def nimi_ja_linkki(raakanimi):
    """Kappaleen nimikenttä -> (nimi, wikilinkin kohde tai None)."""
    m = re.search(r"\[\[([^\]|#]+)(?:\|[^\]]*)?\]\]", raakanimi)
    linkki = m.group(1).strip() if m else None
    n = puhdas(raakanimi).strip(' "“”*†‡')
    n = re.split(r'["“”]', n)[0].strip() or n
    n = re.sub(r"\s*[\(\[](?:from|reprise|feat|remaster|film|movie|single|radio|album|version|end|bonus|with|"
               r"instrumental|demo|soundtrack|live|pt\.|part|\d)[^\)\]]*[\)\]]", "", n, flags=re.I)
    n = re.sub(r"\s+[-–—]\s+.*$", "", n)
    n = re.sub(r"\s*[\(\[]reprise.*$", "", n, flags=re.I)
    n = n.strip(' "“”*.,:;')
    if not n or n.count("(") != n.count(")") or re.search(r"(?i)inspirado|\(quotes", n) or len(n) > 70 or len(n) < 2 or ROSKA.search(n) or "|" in n or "=" in n or "{" in n or "[" in n:
        return None, None
    if re.match(r"(?i)^(act [ivx\d]+|disc \d|side \w+|title|song|no\.?|the company|ensemble)$", n):
        return None, None
    return n, linkki


def kappaleluettelot(t):
    """{{Track listing}} -mallit ja wikitaulukoiden lainausmerkkinimet."""
    t = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>|<!--.*?-->", "", t, flags=re.S)
    # Pelkät taustamusiikkiluettelot (score) pois.
    osat = re.split(r"(?m)^(?=={2,5}[^=]|\{\{\s*[Tt]rack ?list)", t)
    t = "".join(o for o in osat if not re.search(r"(?i)^=+[^=\n]*score|headline\s*=[^\n]*score", o[:400]))
    ulos = []
    for m in re.finditer(r"(?m)^\s*\|\s*title\d+\s*=\s*(.+?)\s*(?=$|\|\s*[a-z_]+\d+\s*=)", t):
        ulos.append(m.group(1))
    return ulos


def osiot(t, otsikot):
    """Otsikkoa vastaavien osioiden sisältö alaosioineen."""
    ulos, taso = [], 0
    for rivi in t.split("\n"):
        m = re.match(r"^(={2,5})\s*(.*?)\s*\1\s*$", rivi)
        if m:
            s = len(m.group(1))
            if taso and s <= taso:
                taso = 0
            if not taso and re.search(otsikot, m.group(2), re.I):
                taso = s
            continue
        if taso:
            ulos.append(rivi)
    return "\n".join(ulos)


def lainatut(teksti):
    """Luettelo- ja taulukkorivien "lainausmerkeissä" olevat nimet."""
    teksti = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>|<!--.*?-->", "", teksti, flags=re.S)
    ulos = []
    for rivi in teksti.split("\n"):
        r = rivi.strip()
        if not r or not (r[0] in "*#|!:;" or r.startswith('"')):
            continue
        r = re.sub(r'\b[a-z-]+\s*=\s*"[^"]*"', "", r)  # taulukon tyylimääreet
        for m in re.finditer(r'["“]((?:\[\[[^\]]*\]\]|[^"“”\[\]]|\[\[)+?)["”]', r):
            ulos.append(m.group(1))
    return ulos


# Elokuvat (sivun nimi en.wikipediassa; soundtrack-sivu kokeillaan ensin).
DISNEY = """Snow White and the Seven Dwarfs (1937 film)|Pinocchio (1940 film)|Dumbo|Bambi|Cinderella (1950 film)|
Alice in Wonderland (1951 film)|Peter Pan (1953 film)|Lady and the Tramp|Sleeping Beauty (1959 film)|
One Hundred and One Dalmatians|The Sword in the Stone (1963 film)|Mary Poppins|The Jungle Book (1967 film)|
The Aristocats|Robin Hood (1973 film)|The Many Adventures of Winnie the Pooh|Bedknobs and Broomsticks|
The Rescuers|The Fox and the Hound|Oliver & Company|The Little Mermaid (1989 film)|Beauty and the Beast (1991 film)|
Aladdin (1992 Disney film)|The Lion King|Pocahontas (1995 film)|The Hunchback of Notre Dame (1996 film)|
Hercules (1997 film)|Mulan (1998 film)|Tarzan (1999 film)|The Tigger Movie|The Emperor's New Groove|Lilo & Stitch|
Brother Bear|Home on the Range (2004 film)|Chicken Little (2005 film)|Meet the Robinsons|Enchanted (film)|
The Princess and the Frog|Tangled|Winnie the Pooh (2011 film)|Frozen (2013 film)|Frozen II|Moana (2016 film)|
Moana 2|Encanto|Wish (film)|Raya and the Last Dragon|Zootopia|Zootopia 2|Big Hero 6 (film)|Wreck-It Ralph|
Ralph Breaks the Internet|Bolt (2008 film)|The Nightmare Before Christmas|James and the Giant Peach (film)|
Toy Story|Toy Story 2|Toy Story 3|Toy Story 4|Monsters, Inc.|Cars (film)|Ratatouille (film)|WALL-E|Up (2009 film)|
Brave (2012 film)|Coco (2017 film)|Turning Red|Luca (2021 film)|Elemental (2023 film)|Aladdin (2019 film)|
Beauty and the Beast (2017 film)|The Lion King (2019 film)|Mufasa: The Lion King|The Little Mermaid (2023 film)|
Mary Poppins Returns|Snow White (2025 film)|A Goofy Movie|Pete's Dragon (1977 film)|The Return of Jafar|
The Lion King II: Simba's Pride|The Little Mermaid II: Return to the Sea|Mulan (2020 film)"""

MUSIKAALIELOKUVAT = """The Wizard of Oz|Singin' in the Rain|West Side Story (1961 film)|The Sound of Music (film)|
My Fair Lady (film)|Grease (film)|Grease 2|The Rocky Horror Picture Show|Saturday Night Fever|Fame (1980 film)|
Flashdance|Footloose (1984 film)|Dirty Dancing|Purple Rain (film)|The Blues Brothers (film)|Moulin Rouge!|
High School Musical|High School Musical 2|High School Musical 3: Senior Year|Camp Rock|Camp Rock 2: The Final Jam|
Hannah Montana: The Movie|Mamma Mia! (film)|Mamma Mia! Here We Go Again|The Greatest Showman|La La Land|
A Star Is Born (2018 film)|A Star Is Born (1976 film)|Bohemian Rhapsody (film)|Rocketman (film)|Pitch Perfect|
Pitch Perfect 2|Pitch Perfect 3|Sing (2016 American film)|Sing 2|Trolls (film)|Trolls World Tour|Trolls Band Together|
Shrek|Shrek 2|Shrek the Third|Shrek Forever After|Anastasia (1997 film)|The Prince of Egypt|The Road to El Dorado|
Spirit: Stallion of the Cimarron|Anyone Can Whistle|KPop Demon Hunters|Wicked (2024 film)|Wicked: For Good|
Barbie (film)|Descendants (2015 film)|Descendants 2|Descendants 3|Teen Beach Movie|Lemonade Mouth|Zombies (2018 film)|
The Lizzie McGuire Movie|Hairspray (2007 film)|Dreamgirls (film)|Chicago (2002 film)|8 Mile (film)|Burlesque (2010 American film)|
Coyote Ugly (film)|Walk the Line|Yellow Submarine (film)|A Hard Day's Night (film)|Help! (film)|Xanadu (film)|
The Muppet Movie|Willy Wonka & the Chocolate Factory|Wonka (film)|Charlie and the Chocolate Factory (film)|
Over the Rainbow|The Polar Express (film)|Chitty Chitty Bang Bang|Labyrinth (1986 film)|The Commitments (film)|
School of Rock|Begin Again (film)|Once (film)|Sister Act|Sister Act 2: Back in the Habit"""

MUUT = """Ghostbusters: Original Soundtrack Album|Men in Black: The Album|Armageddon: The Album|Godzilla: The Album|
Kill Bill Vol. 1 Original Soundtrack|Kill Bill Vol. 2 Original Soundtrack|Bridget Jones's Diary (soundtrack)|Barbie the Album|
Fight Club|Flashdance (soundtrack)|Footloose (1984 soundtrack)|Grease: The Original Soundtrack from the Motion Picture|
Saturday Night Fever (soundtrack)|Dirty Dancing (soundtrack)|Top Gun (soundtrack)|Rocky|Rocky III|Rocky IV|Ghostbusters|Titanic (1997 film)|The Bodyguard|Pulp Fiction|Reservoir Dogs|
Kill Bill: Volume 1|Kill Bill: Volume 2|Django Unchained|Guardians of the Galaxy (film)|Guardians of the Galaxy Vol. 2|
Guardians of the Galaxy Vol. 3|Top Gun|Top Gun: Maverick|Pretty Woman|Trainspotting (film)|Forrest Gump|
The Breakfast Club|Back to the Future|The Twilight Saga: New Moon|Twilight (2008 film)|The Twilight Saga: Eclipse|
The Twilight Saga: Breaking Dawn – Part 1|The Twilight Saga: Breaking Dawn – Part 2|Fifty Shades of Grey (film)|
Fifty Shades Darker|Fifty Shades Freed (film)|The Hunger Games (film)|The Hunger Games: Catching Fire|
Suicide Squad (2016 film)|Black Panther (film)|Spider-Man: Into the Spider-Verse|Furious 7|The Fast and the Furious (2001 film)|
The Fate of the Furious|F9|Fast X|Armageddon (1998 film)|City of Angels|Notting Hill (film)|Bridget Jones's Diary (film)|
Love Actually|Four Weddings and a Funeral|Romeo + Juliet|Cruel Intentions|10 Things I Hate About You|Clueless|
Space Jam|Space Jam: A New Legacy|Men in Black (1997 film)|Wild Wild West|Godzilla (1998 film)|Dangerous Minds|
Batman Forever|Robin Hood: Prince of Thieves|The Lion King|Ghost (1990 film)|Stand by Me (film)|The Big Chill (film)|
American Graffiti|Easy Rider|The Graduate|Shaft (1971 film)|Super Fly (film)|Good Morning, Vietnam|Apocalypse Now|
Platoon (film)|Full Metal Jacket|Goodfellas|The Big Lebowski|Fight Club|Donnie Darko|Garden State (film)|
Juno (film)|(500) Days of Summer|Drive (2011 film)|Baby Driver|The Great Gatsby (2013 film)|The Fault in Our Stars (film)|
The Boat That Rocked|Almost Famous|Wayne's World (film)|Ferris Bueller's Day Off|Pretty in Pink|St. Elmo's Fire (film)|
Beverly Hills Cop|Cocktail (1988 film)|The NeverEnding Story (film)|An Officer and a Gentleman|Urban Cowboy|
9 to 5 (film)|The Woman in Red (1984 film)|White Nights (1985 film)|Mannequin (1987 film)|La Bamba (film)|
Dazed and Confused (film)|Sleepless in Seattle|When Harry Met Sally...|My Best Friend's Wedding|Casablanca (film)|
Breakfast at Tiffany's (film)|Butch Cassidy and the Sundance Kid|The Way We Were|Arthur (1981 film)|Skyfall|
American Pie (film)|Shrek 2|Despicable Me 2|Despicable Me|Minions (film)|The Lego Movie|Madagascar (2005 film)|
Happy Feet|Rio (2011 film)|Rio 2|Ice Age: Continental Drift|How to Train Your Dragon 2|Kung Fu Panda|
The Lord of the Rings: The Return of the King|The Lord of the Rings: The Fellowship of the Ring|
The Hobbit: An Unexpected Journey|Harry Potter and the Goblet of Fire (film)|Kingsman: The Secret Service|
Deadpool (film)|Deadpool 2|Deadpool & Wolverine|Thor: Ragnarok|Captain Marvel (film)|Joker (2019 film)|
Saltburn (film)|Promising Young Woman|Yesterday (2019 film)|Blinded by the Light (2019 film)|Elvis (2022 film)|
The Social Network|Ted (film)|The Hangover|Step Up (film)|Step Up 2: The Streets|Save the Last Dance|Bring It On (film)|
Charlie's Angels (2000 film)|Lara Croft: Tomb Raider|Spider-Man (2002 film)|Daredevil (film)|Transformers (film)"""

MUSIKAALIT = """Cats (musical)|Les Misérables (musical)|The Phantom of the Opera (1986 musical)|Grease (musical)|
The Sound of Music|Mamma Mia! (musical)|Annie (musical)|Chicago (musical)|Wicked (musical)|Hamilton (musical)|
West Side Story|My Fair Lady|Evita (musical)|Jesus Christ Superstar|Joseph and the Amazing Technicolor Dreamcoat|
Hair (musical)|Cabaret (musical)|Fiddler on the Roof|The Lion King (musical)|Mary Poppins (musical)|
Oliver!|Miss Saigon|Rent (musical)|The Rocky Horror Show|Little Shop of Horrors (musical)|Hairspray (musical)|
Billy Elliot the Musical|We Will Rock You (musical)|The Book of Mormon (musical)|Dear Evan Hansen|Six (musical)|
Aladdin (2011 musical)|Beauty and the Beast (musical)|Frozen (musical)|Matilda the Musical|Sunset Boulevard (musical)|
Starlight Express|Chess (musical)|Kristina från Duvemåla|Man of La Mancha|Hello, Dolly! (musical)|Guys and Dolls|
South Pacific (musical)|The King and I|Oklahoma!|Carousel (musical)|Funny Girl (musical)|Gypsy (musical)|
Sweeney Todd: The Demon Barber of Fleet Street|Into the Woods|Company (musical)|A Chorus Line|Anything Goes|
Kiss Me, Kate|The Producers (musical)|Avenue Q|Spamalot|Legally Blonde (musical)|Shrek The Musical|
Mean Girls (musical)|Heathers: The Musical|Hadestown|Come from Away|Waitress (musical)|Kinky Boots (musical)|
Spring Awakening (musical)|Next to Normal|In the Heights|The Greatest Showman|Moulin Rouge! (musical)|
& Juliet|MJ the Musical|Tina (musical)|Jersey Boys|Rock of Ages (musical)|Dreamgirls|The Wiz|Footloose (musical)|
Fame (musical)|Flashdance the Musical|Dirty Dancing (musical)|Sister Act (musical)|Love Never Dies (musical)|
School of Rock (musical)|Anastasia (musical)|Newsies (musical)|Tarzan (musical)|The Little Mermaid (musical)|
Elisabeth (musical)|Tanz der Vampire|Ghost the Musical|The Addams Family (musical)|Bat Out of Hell: The Musical|
Peter Pan (1954 musical)|Camelot (musical)|Brigadoon|The Music Man|Damn Yankees|The Pajama Game|La Cage aux Folles (musical)|
42nd Street (musical)|Me and My Girl|Mame (musical)|Sweet Charity|Promises, Promises (musical)|Godspell|
Beetlejuice (musical)|Epic: The Musical|The Outsiders (musical)|Back to the Future: The Musical"""

VALIOSIOT = r"(musical numbers|^songs|song list|list of songs|^numbers|track listing|soundtrack|^music$|musical program)"


def lista(s):
    return [x.strip() for x in s.replace("\n", "").split("|") if x.strip()]


# Soundtrack-artikkelit, joiden nimeä ei voi päätellä elokuvan nimestä.
LISASIVUT = {"The Lion King": ["The Lion King (1994 soundtrack)"]}


def soundtrackin_kappaleet(elokuva):
    perus = re.sub(r"\s*\([^)]*film\)$", "", elokuva)
    ulos, nahty = [], set()
    sivut = [perus + " (soundtrack)", elokuva] + LISASIVUT.get(elokuva, [])
    if elokuva != perus:
        sivut.insert(1, elokuva.replace(" film)", " soundtrack)"))
    for s in sivut:
        t = raaka(s)
        if not t or t in nahty:
            continue
        nahty.add(t)
        osa = t if "soundtrack" in s else osiot(t, VALIOSIOT)
        ulos += kappaleluettelot(t) + lainatut(osiot(t, VALIOSIOT))
    return ulos


def keraa(sivut, haku):
    rivit = {}
    for s in sivut:
        maara = 0
        for raakanimi in haku(s):
            n, linkki = nimi_ja_linkki(raakanimi)
            if not n:
                continue
            k = avain(n)
            if not k:
                continue
            r = rivit.setdefault(k, {"n": n, "linkit": set(), "lahde": set()})
            if linkki:
                r["linkit"].add(linkki)
            r["lahde"].add(re.sub(r"\s*\([^)]*\)$", "", s))
            maara += 1
        if not maara:
            print("  ei kappaleita:", s)
    return rivit


def oscarit():
    """Parhaan alkuperäislaulun Oscar-ehdokkaat."""
    t = raaka("Academy Award for Best Original Song")
    return [x for x in lainatut(t)] if t else []


def musikaalin_kappaleet(s):
    t = raaka(s)
    if not t:
        return []
    ulos = kappaleluettelot(osiot(t, VALIOSIOT)) + lainatut(osiot(t, r"(musical numbers|^songs|song list|list of songs|^numbers|^musical program)"))
    if len(ulos) < 5:
        ulos += lainatut(osiot(t, VALIOSIOT + r"|^score"))
    return ulos


# ---------------------------------------------------------------- Wikidata

SONG = "wd:Q7366 wd:Q134556 wd:Q105543609 wd:Q2188189 wd:Q207628 wd:Q55850593 wd:Q55850643 wd:Q7302866 wd:Q108352648"


def wd_tiedot(rivit):
    ots = set()
    for r in rivit:
        for l in r["linkit"]:
            ots.add(l[0].upper() + l[1:])
        ots.update({r["n"], r["n"] + " (song)"})
    ots = sorted(o for o in ots if o and not re.search(r"[\[\]{}<>\n]", o))
    tulos = {}
    for i in range(0, len(ots), 150):
        vals = " ".join('"%s"@en' % o.replace("\\", "\\\\").replace('"', '\\"') for o in ots[i:i + 150])
        for x in wd.sparql("""SELECT DISTINCT ?t ?x ?s ?fi WHERE { VALUES ?t { %s } ?a schema:name ?t;
              schema:isPartOf <https://en.wikipedia.org/>; schema:about ?x. ?x wdt:P31 ?l. VALUES ?l { %s }
              ?x wikibase:sitelinks ?s. OPTIONAL { ?x rdfs:label ?fi FILTER(LANG(?fi)="fi") } }""" % (vals, SONG)):
            tulos[x["t"]] = (int(x["s"]), x.get("fi"))
        time.sleep(1.2)
    return tulos


# ---------------------------------------------------------------- käsityö

# Suomalaiset nimet ja muut kirjoitusasut (avain = englanninkielinen nimi).
ALIAKSET = {
    "Let It Go": ["Taakse jää"], "Hakuna Matata": [], "Under the Sea": ["Meren alla"],
    "A Whole New World": ["Aivan uusi maailma"], "Do You Want to Build a Snowman?": ["Rakennetaanko lumiukko", "Tehdäänkö lumiukko"],
    "Supercalifragilisticexpialidocious": ["Superkalifragilistikekspialidoosis", "Supercalifragilistic"],
    "Into the Unknown": ["Tuntemattomaan"], "The Bare Necessities": ["Bare Necessities"],
    "(I've Had) The Time of My Life": ["Time of My Life", "The Time of My Life", "I've Had the Time of My Life"],
    "Eye of the Tiger": [], "My Heart Will Go On": ["Titanic"], "Ghostbusters": [],
    "I Will Always Love You": [], "You're the One That I Want": ["You're the One"],
    "Don't You (Forget About Me)": ["Don't You Forget About Me"], "Up Where We Belong": [],
    "(Everything I Do) I Do It for You": ["Everything I Do", "Everything I Do I Do It for You"],
    "(You've Got a) Friend in Me": [], "You've Got a Friend in Me": ["Friend in Me"],
    "What a Feeling": ["Flashdance", "Flashdance What a Feeling"], "Flashdance... What a Feeling": ["What a Feeling", "Flashdance"],
    "Stayin' Alive": ["Staying Alive"], "Que Sera, Sera": ["Que Sera Sera"],
}
# Suomalaisen pelaajan kärki: tärkein ensin.
KARKI = {
    "disney": """Let It Go|Hakuna Matata|Under the Sea|Circle of Life|Can You Feel the Love Tonight|A Whole New World|
The Bare Necessities|Beauty and the Beast|Supercalifragilisticexpialidocious|I Just Can't Wait to Be King|
How Far I'll Go|You're Welcome|You've Got a Friend in Me|Do You Want to Build a Snowman?|Colors of the Wind|
We Don't Talk About Bruno|Part of Your World|Into the Unknown|When You Wish Upon a Star|Friend Like Me|
Reflection|You'll Be in My Heart|Heigh-Ho|I See the Light|I Wan'na Be Like You|Kiss the Girl|
For the First Time in Forever|Love Is an Open Door|A Spoonful of Sugar|Everybody Wants to Be a Cat|Go the Distance|
I'll Make a Man Out of You|Be Our Guest|Be Prepared|Arabian Nights|Shiny|Surface Pressure|Remember Me""",
    "elokuva": """My Heart Will Go On|Eye of the Tiger|(I've Had) The Time of My Life|Let It Go|Ghostbusters|
I Will Always Love You|Stayin' Alive|Grease|You're the One That I Want|Summer Nights|Mamma Mia|Dancing Queen|
Skyfall|Shallow|Danger Zone|Lose Yourself|Gangsta's Paradise|Unchained Melody|Oh, Pretty Woman|
Don't You (Forget About Me)|The Power of Love|Footloose|Flashdance... What a Feeling|Purple Rain|Take My Breath Away|
Men in Black|See You Again|I Don't Want to Miss a Thing|Hakuna Matata|Happy|Hooked on a Feeling|Gonna Fly Now|
All Star|What Was I Made For?|Golden|This Is Me|Kiss from a Rose|Over the Rainbow|Singin' in the Rain|
Mrs. Robinson|Born to Be Wild|Girl, You'll Be a Woman Soon|Misirlou|She's Like the Wind|Hungry Eyes|
Night Fever|Fame|Holding Out for a Hero|Iris|Sunflower|Love Me like You Do""",
    "musikaali": """Memory|Mamma Mia|Dancing Queen|The Phantom of the Opera|I Dreamed a Dream|Do-Re-Mi|
You're the One That I Want|Summer Nights|Tomorrow|The Winner Takes It All|Defying Gravity|Don't Cry for Me Argentina|
My Favorite Things|The Sound of Music|Edelweiss|All That Jazz|Greased Lightnin'|The Music of the Night|
One Day More|America|I Feel Pretty|Tonight|Maria|If I Were a Rich Man|Cabaret|Money, Money|My Shot|
I Could Have Danced All Night|Anthem|One Night in Bangkok|I Know Him So Well|Aquarius|Let the Sunshine In|
Superstar|I Don't Know How to Love Him|Any Dream Will Do|The Time Warp|Do You Hear the People Sing?|On My Own|
Popular|Circle of Life|Hakuna Matata""",
}


def tee_rivit(rivit, tiedot, karki, tagi):
    jarj = [avain(x) for x in lista(karki)]
    aliakset = {avain(k): (k, v) for k, v in ALIAKSET.items()}
    ulos = []
    for k, r in rivit.items():
        osumat = [tiedot[l[0].upper() + l[1:]] for l in r["linkit"] if l[0].upper() + l[1:] in tiedot]
        if not osumat:
            osumat = [tiedot[o] for o in (r["n"] + " (song)", r["n"]) if o in tiedot][:1]
        sl = max((o[0] for o in osumat), default=0)
        s = 1 + sl * 3 + 2 * len(r["lahde"])
        if k in jarj:
            s = 1000 - jarj.index(k) * 8
        al = set()
        for _, fi in osumat:
            if fi:
                al.add(re.sub(r"\s*\([^)]*\)$", "", fi))
        if k in aliakset:
            al.update(aliakset[k][1])
        n = r["n"]
        ilman = re.sub(r"\s*\([^)]*\)\s*", " ", n).strip()
        if ilman != n and len(ilman) > 3:
            al.add(ilman)
        if "(" in n:
            al.add(n.replace("(", "").replace(")", ""))
        al = sorted(a for a in al if a and avain(a) != k)
        rivi = {"n": n, "s": round(s, 1), "t": [tagi]}
        if al:
            rivi["a"] = al
        ulos.append(rivi)
    return sorted(ulos, key=lambda x: -x["s"])


# ---------------------------------------------------------------- MusicBrainz

VAIN_VALIMUISTI = bool(os.environ.get("VAIN_VALIMUISTI"))


def mb(polku, **q):
    q["fmt"] = "json"
    u = "https://musicbrainz.org/ws/2/" + polku + "?" + urllib.parse.urlencode(q)
    p = os.path.join(wd.VM, hashlib.sha1(u.encode()).hexdigest() + ".json")
    if os.path.exists(p):
        return json.load(open(p))
    if VAIN_VALIMUISTI:
        return None
    for i in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": wd.UA}), timeout=40) as r:
                d = json.load(r)
            json.dump(d, open(p, "w"))
            time.sleep(1.1)
            return d
        except Exception:
            time.sleep(2 + 2 * i)
    return None


# Lisää elokuvia (ja muutama sarja), joiden laulusoundtrack haetaan MusicBrainzista.
LISAELOKUVAT = """Pulp Fiction|Trainspotting|Dirty Dancing|Forrest Gump|Top Gun|Grease|Footloose|Flashdance|Pretty Woman|The Bodyguard|Reservoir Dogs|Kill Bill|Django Unchained|Guardians of the Galaxy|Baby Driver|Suicide Squad|Shrek|Barbie|Bridget Jones|Love Actually|Notting Hill|Romeo + Juliet|The Big Lebowski|Forrest Gump|Goodfellas|The Boat That Rocked|Almost Famous|Garden State|Juno|Twilight|Fifty Shades of Grey|The Hunger Games|Black Panther|8 Mile|Purple Rain|Saturday Night Fever|Trolls|Sing|Despicable Me|Space Jam|Armageddon|City of Angels|Batman Forever|Godzilla|Wild Wild West|Men in Black|Dangerous Minds|The Crow|Judgment Night|Spawn|The Matrix|Mission: Impossible 2|American Pie|Coyote Ugly|Charlie's Angels|Lost Highway|Natural Born Killers|Singles|Reality Bites|Empire Records|Clueless|Cruel Intentions|The Wedding Singer|Boogie Nights|Jackie Brown|Death Proof|Inglourious Basterds|Once Upon a Time in Hollywood|Stranger Things|Peaky Blinders|The O.C.|Grey's Anatomy|Miami Vice|Friends|Sopranos|Euphoria|Glee|Nashville|Stand by Me|Back to the Future|The Breakfast Club|Pretty in Pink|Cocktail|Beverly Hills Cop|Top Gun: Maverick|Rocky IV|Over the Top|The Lost Boys|Good Morning, Vietnam|Apocalypse Now|Platoon|Full Metal Jacket|American Graffiti|The Big Chill|Easy Rider|The Graduate|Watchmen|Atomic Blonde|Cruella|Birds of Prey|Peacemaker|The Great Gatsby|Moulin Rouge|Eurovision Song Contest: The Story of Fire Saga|A Star Is Born|La La Land|The Greatest Showman|Mamma Mia|Across the Universe|High Fidelity|500 Days of Summer|Scott Pilgrim vs. the World|Drive|Deadpool|Captain Marvel|Thor: Love and Thunder|The Suicide Squad|Minions: The Rise of Gru|The Super Mario Bros. Movie|F1|Tron|Dirty Harry|Ghost|Mermaids|Sister Act|The Commitments|Blues Brothers|Hair|Tommy|Quadrophenia|Fame|Xanadu|Hearts of Fire|Days of Thunder|Young Guns II|Robin Hood: Prince of Thieves|The Three Musketeers|Last Action Hero|Sleepless in Seattle|You've Got Mail|My Best Friend's Wedding|Four Weddings and a Funeral|What Women Want|Mean Girls|13 Going on 30|Legally Blonde|Freaky Friday|The Devil Wears Prada|Sex and the City|The Holiday|Eat Pray Love|Magic Mike|Step Up|Pitch Perfect|Hangover|Project X|21 Jump Street|Spring Breakers|The Fast and the Furious|Tokyo Drift|Furious 7|Transformers|xXx|Gone in 60 Seconds|Vanilla Sky|I Am Sam|Elizabethtown|O Brother, Where Art Thou?|Walk the Line|Crazy Heart|Coyote|Fight Club|Snatch|Lock, Stock and Two Smoking Barrels|Human Traffic|Human Traffic|The Beach|Velvet Goldmine|Pleasantville|Austin Powers: The Spy Who Shagged Me|Austin Powers|Dumb and Dumber|The Mask|Ace Ventura|Wayne's World|Bill & Ted|Teenage Mutant Ninja Turtles|Ghostbusters II|Dick Tracy|Mo' Better Blues|Boomerang|Waiting to Exhale|Set It Off|Above the Rim|Juice|Friday|The Nutty Professor|Rush Hour|Shaft|Super Fly|Car Wash|Thank God It's Friday|FM|Urban Cowboy|Staying Alive|Nine to Five|An Officer and a Gentleman|The Woman in Red|White Nights|Mannequin|La Bamba|Innerspace|The Karate Kid|Karate Kid Part II|Teachers|Streets of Fire|Weird Science|Less Than Zero|Some Kind of Wonderful|Sixteen Candles|Risky Business|American Gigolo|Times Square|The Warriors"""


def elokuvanimet():
    ulos = []
    for x in lista(MUSIKAALIELOKUVAT) + lista(MUUT) + lista(LISAELOKUVAT):
        t = re.sub(r"\s*\([^)]*\)$", "", x)
        t = re.sub(r"(?i)( original soundtrack( album)?|: the album|: the original.*| the album)$", "", t).strip()
        if t not in ulos:
            ulos.append(t)
    return ulos


def mb_soundtrackit():
    """Elokuva -> raidat. Vain "Various Artists" -kokoelmat (laulut, ei taustamusiikki)."""
    ulos = {}
    for f in elokuvanimet():
        d = mb("release", query='release:"%s" AND secondarytype:soundtrack AND status:official' % f.replace('"', ''), limit=60)
        if not d:
            continue
        c = [r for r in d["releases"] if r["artist-credit"][0]["name"] == "Various Artists"
             and avain(r["title"]).startswith(avain(f)) and 6 <= r.get("track-count", 0) <= 70]
        if not c:
            continue
        c.sort(key=lambda r: (avain(r["title"]) != avain(f), -min(r["track-count"], 45)))
        e = mb("release/" + c[0]["id"], inc="recordings+artist-credits")
        if e:
            ulos[f] = [t["title"] for m in e["media"] for t in m.get("tracks", [])]
    return ulos


# Suomenkieliset Disney-levyt MusicBrainzissa.
SUOMILEVYT = """e3531386-3ed0-4eb6-b712-4e9eb7f73598 68b063f7-f708-4f88-b5ad-e670c538ce27
99c77513-5789-4598-b476-3cc77773079c 5f36f27b-6984-4d00-9732-7ac8308d72a5 8e7a06a4-bef4-4455-9872-73688cc2d741
1bec0e9c-3979-4401-bd71-f1d61180da52 d01fd688-a5f3-4726-b824-c9feaf0dd4f1 a5e96ace-1614-4856-8e09-0722efd96cf8""".split()

# Suomenkielinen raita -> alkuperäisen laulun nimi (levyjen raitajärjestyksestä).
SUOMI_DISNEY = """Elämän tie=Circle of Life|Elämän tie/Nants’ Ingonyama=Circle of Life|
Kunhan kruunun saan kuninkaan=I Just Can't Wait to Be King|Vallan saan=Be Prepared|
Tunnetko tään rakkauden=Can You Feel the Love Tonight|Viidakossa nukkuu Jellona=The Lion Sleeps Tonight|
Aamuraportti=The Morning Report|Arabian yöt=Arabian Nights|Askelta edellä=One Jump Ahead|
Ei kaveria parempaa=Friend Like Me|Prinssi Ali=Prince Ali|Se on kuin yö=A Whole New World|
Hiljaa=Speechless|Perhe Madrigal=The Family Madrigal|Mä yksin ootan ihmettä=Waiting on a Miracle|
Paine=Surface Pressure|Me ei mainita Brunoo=We Don't Talk About Bruno|Näin uutta mä teen=What Else Can I Do?|
Jokainen=All of You|Kaksi maailmaa=Two Worlds|Sä oot sielussain=You'll Be in My Heart|Aikamies=Son of Man|
Leirin hajoitus=Trashin' the Camp|Sano pois=Strangers Like Me|Hän on kulkuri=He's a Tramp|
Ain laulaen työtäs tee=Whistle While You Work|Hei hei Mikki-Hiiri=Mickey Mouse March|Nallemme Puh=Winnie the Pooh|
Silloin vain sä vislaat=Give a Little Whistle|Olla huoleton=The Bare Necessities|Chim chim sheree=Chim Chim Cher-ee|
Ken nyt sutta pelkäisi=Who's Afraid of the Big Bad Wolf|Kissalaulu=The Siamese Cat Song|
Thomas O’Malley katti=Thomas O'Malley Cat|Pennillä linnunsiemeniä=Feed the Birds|
Sade huhtikuinen=Little April Shower|Balladi Robin Hoodista=Oo-De-Lally|Taakse jää=Let It Go|
Meren alla=Under the Sea|Uusi maailma=A Whole New World|Rakennetaanko lumiukko=Do You Want to Build a Snowman?"""

# Näillä levyillä jokainen suomenkielinen raita on laulu (muilla mukana myös taustamusiikkia).
VAIN_LAULUJA = {"68b063f7-f708-4f88-b5ad-e670c538ce27": 7, "a5e96ace-1614-4856-8e09-0722efd96cf8": 40}


def suomenkieliset(rivit_lista):
    """Lisää suomenkieliset nimet aliaksiksi; laululevyn muut nimet omiksi riveiksi."""
    rivi = {avain(r["n"]): r for r in rivit_lista}
    parit = dict(p.split("=") for p in lista(SUOMI_DISNEY))
    ehdokkaat = [(a, b) for a, b in parit.items()]
    for rid in SUOMILEVYT:
        d = mb("release/" + rid, inc="recordings+artist-credits+recording-level-rels+work-rels")
        if not d:
            continue
        for m in d["media"]:
            for i, t in enumerate(m.get("tracks", [])):
                n = re.sub(r"\s*\((2019|[Rr]epr?iisi[^)]*|reprise|finaali|Finale|end title|full|instrumental|\d)\)", "", t["title"]).strip()
                teos = [x["work"]["title"] for x in t["recording"].get("relations", []) if "work" in x]
                if teos and avain(teos[0]) in rivi and avain(n) != avain(teos[0]):
                    ehdokkaat.append((n, teos[0]))
                elif rid in VAIN_LAULUJA and i < VAIN_LAULUJA[rid] and n not in parit and avain(n) not in rivi:
                    r = {"n": n, "s": 1.5, "t": ["disney"]}
                    rivi[avain(n)] = r
                    rivit_lista.append(r)
    osui = 0
    for fi, en in ehdokkaat:
        r = rivi.get(avain(en))
        if not r:
            r = rivi.get(avain(fi))
            if not r:
                r = {"n": fi, "s": 3, "t": ["disney"]}
                rivi[avain(fi)] = r
                rivit_lista.append(r)
            continue
        if avain(fi) != avain(r["n"]) and fi not in r.get("a", []):
            r.setdefault("a", []).append(fi)
            osui += 1
        # Sama laulu ei saa jäädä lisäksi omaksi rivikseen.
        o = rivi.get(avain(fi))
        if o and o is not r and o in rivit_lista:
            rivit_lista.remove(o)
            rivi[avain(fi)] = r
    print("suomenkielisiä aliaksia", osui)
    rivit_lista.sort(key=lambda x: -x["s"])
    return rivit_lista


# Kirjoitusasut ja tunnetut laulut, jotka artikkelin luettelosta jäävät poimimatta.
KORJAUKSET = {"Oh, Pretty Woman": ["Pretty Woman"], "Born Slippy Nuxx": ["Born Slippy"],
              "Chim Chim Cher-ee": ["Chim Chim Cheree"], "Beauty and the Beast": ["Kaunotar ja hirviö"],
              "Ev'rybody Wants to Be a Cat": ["Everybody Wants to Be a Cat"], "Time Warp": ["The Time Warp"],
              "The Time Warp": ["Time Warp"], "Circle of Life": ["Circle of Life/Nants' Ingonyama"]}


def korjaa(rivit, lisarivit=()):
    """Yhdistää vain the-sanalla tai korjausluettelolla eroavat rivit."""
    nimet = {avain(r["n"]) for r in rivit}
    for n, al, tagi in lisarivit:
        if avain(n) not in nimet:
            rivit.append({"n": n, "a": al, "s": 40 if tagi == "musikaali" else 20, "t": [tagi]})
    yhd = {}
    kanoninen = {avain(a): avain(k) for k, v in KORJAUKSET.items() for a in v if k != "The Time Warp"}
    ulos = []
    for r in sorted(rivit, key=lambda x: -x["s"]):
        k = avain(r["n"])
        k = re.sub(r"^the ", "", kanoninen.get(k, k))
        al = KORJAUKSET.get(r["n"], [])
        if k in yhd:
            yhd[k]["a"] = yhd[k].get("a", []) + [r["n"]] + r.get("a", [])
        else:
            yhd[k] = r
            ulos.append(r)
        if al:
            yhd[k]["a"] = yhd[k].get("a", []) + al
    for r in ulos:
        if "a" in r:
            r["a"] = sorted({a for a in r["a"] if avain(a) != avain(r["n"])})
            if not r["a"]:
                del r["a"]
    return ulos


# ---------------------------------------------------------------- James Bond

# Artikkelin osioista mainitut laulut (tunnuskappaleet ensin, suosiojärjestys käsin).
BOND = """Skyfall|Goldfinger|GoldenEye|Live and Let Die|Die Another Day|A View to a Kill|No Time to Die|
Nobody Does It Better|Writing's on the Wall|You Only Live Twice|Diamonds Are Forever|Tomorrow Never Dies|
You Know My Name|The World Is Not Enough|James Bond Theme|From Russia with Love|For Your Eyes Only|Licence to Kill|
Thunderball|The Living Daylights|Another Way to Die|We Have All the Time in the World|All Time High|Moonraker|
The Man with the Golden Gun|On Her Majesty's Secret Service|The Look of Love|Never Say Never Again|Casino Royale|
Surrender|Under the Mango Tree|If You Asked Me To|The Experience of Love|London Calling|Mr. Kiss Kiss Bang Bang|
California Girls|Jump Up!|Jamaican Rock|Three Blind Mice|Kingston Calypso|Do You Know How Christmas Trees Are Grown?|
Make It Last All Night|Where Has Everybody Gone?|If There Was a Man|Wedding Party|Dirty Love|Only Myself to Blame|
Sweetest Coma Again|Une Chanson d'Amour|Dream on James, You're Winning|Spectre|Man of War|The Juvenile|
Tomorrow Never Lies|Run James Run|Stand By Your Man|Boom Boom"""
BOND_ALIAKSET = {"Nobody Does It Better": ["The Spy Who Loved Me"], "All Time High": ["Octopussy"],
                 "You Know My Name": ["Casino Royale"], "Another Way to Die": ["Quantum of Solace"],
                 "Writing's on the Wall": ["Writings on the Wall", "Spectre"], "Licence to Kill": ["License to Kill"],
                 "GoldenEye": ["Golden Eye"], "We Have All the Time in the World": ["All the Time in the World"],
                 "A View to a Kill": ["View to a Kill"], "James Bond Theme": ["James Bond tunnari", "007 Theme"]}


def bond_rivit():
    t = raaka("James Bond music") or ""
    teksti = avain(puhdas(t[:t.find("==Video games==")]))
    ulos = []
    for i, n in enumerate(lista(BOND)):
        if avain(n) not in teksti:
            print("Bond: ei artikkelissa", n)
            continue
        r = {"n": n, "s": round(3000 / (i + 2), 1), "t": ["bond"]}
        # "You Know My Name" -lisänimet eivät saa törmätä toisiin lauluihin.
        al = [a for a in BOND_ALIAKSET.get(n, []) if avain(a) not in {avain(x) for x in lista(BOND)}]
        if al:
            r["a"] = al
        ulos.append(r)
    return ulos


# Elokuvabiisien kärki edellisen lisäksi (suomalainen pelaaja, tärkein ensin).
# Tunnetut elokuvabiisit, jotka luetteloista puuttuvat: (laulu, en.wikipedian artikkeli, joka mainitsee sen).
MAINITUT = [("Where Is My Mind?", "Fight Club"), ("Bad Boys", "Bad Boys (1995 film)"),
            ("Sweet Dreams", "X-Men: Apocalypse")]

KARKI_LISA = """Goldfinger|Live and Let Die|Don't Stop Me Now|Bohemian Rhapsody|Kiss Me|Iris|Stand by Me|
Twist and Shout|Johnny B. Goode|Bad Boys|Twisted Nerve|Son of a Preacher Man|You Never Can Tell|Old Time Rock and Roll|
Everybody Needs Somebody to Love|I'm a Believer|Accidentally in Love|Can't Stop the Feeling!|Don't Stop Believin'|
Come and Get Your Love|Immigrant Song|Sweet Dreams|Kung Fu Fighting|Where Is My Mind?|Born Slippy|Lust for Life|
Bellbottoms|Raindrops Keep Fallin' on My Head|Moon River|As Time Goes By|What a Wonderful World|
Love Is All Around|Nothing's Gonna Stop Us Now|Call Me|Maniac|Xanadu|Hopelessly Devoted to You|A Star Is Born|
Always Remember Us This Way|City of Stars|Never Enough|Rewrite the Stars|Just Sing|Breaking Free|Cups|Everything Is Awesome|
Uptown Funk|Heroes|Kiss from a Rose|Crazy for You|Young and Beautiful|Toxic|Decode|A Thousand Years|
Love Me like You Do|Earned It|Sunflower|Men in Black|Wild Wild West|I Believe I Can Fly|Space Jam"""


def pisteyta_elokuva(rivit, tiedot):
    """Kärki 3000/(sija+2); muut sen alle sitelinks-, katalogi- ja lähdemäärän mukaan."""
    karki = []
    for x in lista(KARKI["elokuva"]) + lista(KARKI_LISA):
        if avain(x) in rivit and avain(x) not in karki:
            karki.append(avain(x))
    kat = {}
    for b in json.load(open(os.path.join(HAK, "..", "..", "..", "katalogi.json"))):
        k = avain(b["title"])
        kat[k] = min(kat.get(k, 9), b.get("tier", 3))
    lista_ = tee_rivit(rivit, tiedot, KARKI["elokuva"], "elokuva")
    pohja = 3000 / (len(karki) + 2)
    for r in lista_:
        k = avain(r["n"])
        if k in karki:
            r["s"] = round(3000 / (karki.index(k) + 2), 1)
        else:
            sl = min((r["s"] - 1) / 3, 80) / 80 if r["s"] < 500 else .5
            x = .45 * sl + {1: .4, 2: .25, 3: .12}.get(kat.get(k), 0) + .01 * min(len(rivit[k]["lahde"]), 8)
            r["s"] = round(max(x, .005) * pohja, 2)
    return sorted(lista_, key=lambda x: -x["s"])


def main():
    listat, kysymykset = {}, []

    def tallenna():
        json.dump({"aihe": "elokuvalaulut",
                   "lahteet": ["Wikidata SPARQL (sitelinks, suomenkieliset nimet)",
                               "en.wikipedia: elokuva- ja soundtrack-artikkelit (%d sivua)" % len(LAHTEET),
                               "en.wikipedia: Academy Award for Best Original Song", "en.wikipedia: James Bond music",
                               "MusicBrainz: soundtrack-julkaisut ja suomenkieliset Disney-levyt"],
                   "listat": listat, "kysymykset": kysymykset},
                  open(ULOS, "w"), ensure_ascii=False, indent=1)

    def lisaa(lid, rivit, karki, tagi, kid, teksti):
        tiedot = wd_tiedot(list(rivit.values()))
        listat[lid] = tee_rivit(rivit, tiedot, karki, tagi)
        kysymykset.append({"id": kid, "k": teksti, "l": lid, "p": "tapahtumat", "vajaa": True})
        tallenna()
        puuttuu = [x for x in lista(karki) if avain(x) not in rivit]
        print(lid, len(listat[lid]), "kärjestä puuttuu:", puuttuu)

    disney = keraa(lista(DISNEY), soundtrackin_kappaleet)
    lisaa("laulut-elo-disney", disney, KARKI["disney"], "disney",
          "laulut-elo-disney", "Nimeä laulu Disney- tai Pixar-elokuvasta")
    listat["laulut-elo-disney"] = korjaa(suomenkieliset(listat["laulut-elo-disney"]))
    tallenna()
    musikaali = keraa(lista(MUSIKAALIT), musikaalin_kappaleet)
    lisaa("laulut-elo-musikaali", musikaali, KARKI["musikaali"], "musikaali",
          "laulut-elo-musikaali", "Nimeä musikaalin laulu")
    listat["laulut-elo-musikaali"] = korjaa(listat["laulut-elo-musikaali"],
                                            [("Let the Sunshine In", ["Let the Sunshine", "The Flesh Failures"], "musikaali")])

    listat["laulut-elo-bond"] = bond_rivit()
    kysymykset.append({"id": "laulut-elo-bond", "k": "Nimeä James Bond -elokuvassa kuultu laulu",
                       "l": "laulut-elo-bond", "p": "tapahtumat"})
    tallenna()

    elo = keraa(lista(MUSIKAALIELOKUVAT) + lista(MUUT) +
                [f for f in lista(LISAELOKUVAT) if f not in lista(MUUT)], soundtrackin_kappaleet)
    os_ = keraa(["Oscar"], lambda _: oscarit())
    levyt = mb_soundtrackit()
    print("MusicBrainz-soundtrackeja", len(levyt))
    mbr = keraa(list(levyt), lambda f: levyt[f])
    bond = keraa(["Bond"], lambda _: [r["n"] for r in listat["laulut-elo-bond"]])
    for lahde in (os_, disney, mbr, bond):
        for k, r in lahde.items():
            e = elo.setdefault(k, {"n": r["n"], "linkit": set(), "lahde": set()})
            e["linkit"] |= r["linkit"]
            e["lahde"] |= r["lahde"]
    for n, sivu in MAINITUT:
        if avain(n) in avain(puhdas(raaka(sivu) or "")):
            elo.setdefault(avain(n), {"n": n, "linkit": set(), "lahde": {sivu}})
        else:
            print("ei mainintaa:", n, sivu)
    tiedot = wd_tiedot(list(elo.values()))
    listat["laulut-elo-biisit"] = korjaa(suomenkieliset(pisteyta_elokuva(elo, tiedot)))
    kysymykset.append({"id": "laulut-elo-biisi", "k": "Nimeä biisi, joka on tuttu elokuvasta",
                       "l": "laulut-elo-biisit", "p": "tapahtumat", "vajaa": True})
    tallenna()
    print("elo", len(listat["laulut-elo-biisit"]), "bond", len(listat["laulut-elo-bond"]))
    print("kärjestä puuttuu:", [x for x in lista(KARKI["elokuva"]) + lista(KARKI_LISA) if avain(x) not in elo])


main()
