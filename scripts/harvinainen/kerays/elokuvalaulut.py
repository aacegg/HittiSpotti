"""Harvinaisimman keruu: elokuvista ja musikaaleista tutut laulut.

    python3 scripts/harvinainen/kerays/elokuvalaulut.py

Lähteet: en.wikipedian elokuva-, soundtrack- ja musikaaliartikkelit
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


def soundtrackin_kappaleet(elokuva):
    perus = re.sub(r"\s*\([^)]*film\)$", "", elokuva)
    ulos, nahty = [], set()
    sivut = [perus + " (soundtrack)", elokuva]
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


def main():
    listat, kysymykset = {}, []

    def tallenna():
        json.dump({"aihe": "elokuvalaulut",
                   "lahteet": ["Wikidata SPARQL (sitelinks, suomenkieliset nimet)",
                               "en.wikipedia: elokuva- ja soundtrack-artikkelit (%d sivua)" % len(LAHTEET),
                               "en.wikipedia: Academy Award for Best Original Song"],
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
    musikaali = keraa(lista(MUSIKAALIT), musikaalin_kappaleet)
    lisaa("laulut-elo-musikaali", musikaali, KARKI["musikaali"], "musikaali",
          "laulut-elo-musikaali", "Nimeä musikaalin laulu")
    elo = keraa(lista(MUSIKAALIELOKUVAT) + lista(MUUT), soundtrackin_kappaleet)
    os_ = keraa(["Oscar"], lambda _: oscarit())
    for lahde in (os_, disney):
        for k, r in lahde.items():
            e = elo.setdefault(k, {"n": r["n"], "linkit": set(), "lahde": set()})
            e["linkit"] |= r["linkit"]
            e["lahde"] |= r["lahde"]
    lisaa("laulut-elo-biisit", elo, KARKI["elokuva"], "elokuva",
          "laulut-elo-biisi", "Nimeä biisi, joka on tuttu elokuvasta")


main()
