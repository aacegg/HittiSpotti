# (nimi, sija, tagit, aliakset): sama lisäys suomalaisten artistien listoille ja artnimi-listalle
SUO = [
    ("Ruudolf & Karri Koira", 150, ["duo", "yhtye"], ["Ruudolf ja Karri Koira"]),
    ("Pasa ja Atte", 200, ["duo", "yhtye"], ["Pasa & Atte"]),
    ("Samuli Edelmann & Sani", 250, ["duo", "yhtye"], ["Samuli Edelmann ja Sani"]),
    ("Lauri Tähkä & Elonkerjuu", 60, ["yhtye"], ["Lauri Tähkä ja Elonkerjuu"]),
    ("Lasse Hoikka & Souvarit", 150, ["yhtye"], ["Lasse Hoikka ja Souvarit"]),
    ("Topi Sorsakoski & Agents", 120, ["yhtye"], ["Topi Sorsakoski ja Agents"]),
    ("Remu & Hurriganes", 200, ["yhtye"], ["Remu ja Hurriganes"]),
    ("Huutajat", 500, ["yhtye"], ["Oulun Huutajat"]),
    ("Ti-Ti Nalle", 150, [], ["Titi-nalle", "Titinalle", "Titi nalle", "Ti Ti Nalle"]),
    ("Paradise Oskar", 180, ["mies"], []),
    ("Isokynä Lindholm", 300, ["mies"], []),
    ("Tuksu", 300, ["nainen"], []),
    ("Radion sinfoniaorkesteri", 450, ["yhtye"], ["RSO", "Radion sinfoniaorkesteri RSO"]),
    ("Sibelius", 60, ["mies"], []),
]
for n, s, t, a in SUO:
    L("suomalaiset", n, s, t, a)
    L("suomi-artistit", n, s, t, a)
    L("artnimi-artistit", n, s * 12, [*[x for x in t if x != "duo"], "suomi"], a)
for n, s, t, a in [
    ("Mozart", 150, ["mies", "n-yksinimi"], []), ("Beethoven", 170, ["mies", "n-yksinimi"], []), ("Bach", 300, ["mies", "n-yksinimi"], []),
    ("Vivaldi", 400, ["mies", "n-yksinimi"], ["Antonio Vivaldi"]), ("Chopin", 400, ["mies", "n-yksinimi"], []),
    ("Of Mice & Men", 2500, ["yhtye"], ["Of Mice and Men"]), ("Davy", 1500, ["mies", "suomi"], []),
]:
    L("artnimi-artistit", n, s, t, a)
L("s8-artisti-loppuu-i", "Vivaldi", 60); L("s8-artisti-loppuu-n", "Beethoven", 40); L("s8-artisti-loppuu-n", "Chopin", 80)
L("s8-artisti-loppuu-i", "Pietarin Spektaakkeli", 90); L("s8-artisti-loppuu-a", "Ruudolf & Karri Koira", 250, a=["Ruudolf ja Karri Koira"])
# Tunnetut biisit, sija kysymyksen kärjen tuntumaan (tarkka järjestys jarjestys-tiedostossa)
for n, s in [("The Final Countdown", 40), ("The Winner Takes It All", 60), ("The Real Slim Shady", 120), ("The Unforgiven", 120), ("The Nights", 150),
             ("The Number of the Beast", 150), ("The Rhythm of the Night", 160), ("The Boys Are Back in Town", 250), ("The Gambler", 260),
             ("The Climb", 260), ("The Fox (What Does the Fox Say?)", 200), ("The Name of the Game", 300), ("Hakuna Matata", 60), ("The Way You Make Me Feel", 300),
             ("The Edge of Glory", 300), ("The Next Episode", 350), ("Lambada", 150), ("The Bare Necessities", 400), ("Heigh-Ho", 400), ("The Great Pretender", 400)]:
    L("uudet-kirjain-ulk", n, s)
for n, s in [("Pienet sammakot", 200), ("Pienen pieni veturi", 230), ("Peppi Pitkätossu", 260), ("Hämähäkki", 300), ("Pää, olkapää, peppu, polvet, varpaat", 260),
             ("Popsi popsi porkkanaa", 350), ("Karhunpoika sairastaa", 350), ("Piiri pieni pyörii", 330), ("Satu meni saunaan", 350), ("Kalliolle, kukkulalle", 260),
             ("Kukkuu kukkuu", 400), ("Tula tullalla", 450), ("Kännissä taas", 400), ("Kalja", 500), ("Lippulaulu", 450), ("Körö körö kirkkoon", 450),
             ("Aakkoslaulu", 450), ("Harakka huttua keittää", 500), ("Savolaisten laulu", 500), ("Mörkö se lähti piiriin", 550), ("Honkain keskellä", 600),
             ("Lasikaupunki", 600), ("Mansikka on punainen marja", 600), ("Kuusi pientä ankkaa", 600), ("Pelkkää viihdettä", 600),
             ("Tonavan kaunoiset", 800), ("Pieni ryyppy", 800)]:
    L("uudet-kirjain-fi", n, s)
for n, s in [("Vodkaa, komisario Palmu", 100), ("Veteraanin iltahuuto", 150), ("Juomaripoikien laulu", 150), ("Olet maamme armahin Suomenmaa", 300),
             ("Vaarilla on saari", 400), ("Ostakaa makkaraa", 400), ("Viina, terva ja sauna", 500), ("Orvokkeja", 700)]:
    L("perinne-biisit-fi", n, s)
for l in ("suomalaiset", "suomi-artistit", "artnimi-artistit"):
    alias.setdefault(l, {})["Helsinki Philharmonic Orchestra"] = ["Helsingin kaupunginorkesteri", "HKO"]
# Tyylit ja soittimet
for n, s, a in [("sottiisi", 150, ["schottis", "sottiisit"]), ("bugi", 200, ["buugi", "bugg"]), ("beguine", 500, []), ("psalmi", 350, ["psalmit"]), ("shanty", 400, ["shantyt", "sea shanty"])]:
    L("lajit-tyylit", n, s, [], a)
for n, a in [("bilemusiikki", ["bilemusa"]), ("fiftarirock", ["fifties rock", "fifties"]), ("suomalainen tango", ["suomitango"]), ("schlager", ["saksalainen schlager"])]:
    alias.setdefault("lajit-tyylit", {})[n] = a
for n, s, a, t in [("blokkihuilu", 90, [], ["puhallin"]), ("bugle", 250, [], ["puhallin"]), ("tiibetiläinen äänimalja", 200, ["tiibetiläinen kulho", "tiibettiläinen äänimalja"], ["lyomä"]),
                ("kaksirivinen haitari", 90, ["kaksirivinen", "kaksirivinen harmonikka", "2-rivinen haitari"], ["kosketin", "puhallin"]), ("kotiurut", 150, [], ["kosketin"])]:
    L("soittimet", n, s, t, a)
alias["soittimet"] = {"tamburiini": ["tamppari", "tamburiinit"], "kongat": ["konga", "kongarummut", "kongarumpu"]}
L("kisat-k-sana", "kesäfestari", 100, a=["kesäfestarit", "kesäfestivaali"])
for n, s in [("The Best", 120), ("The House of the Rising Sun", 200), ("Hit Me Baby One More Time", 200)]:
    L("uudet-kirjain-ulk", n, s)
# Tunnettuja ulkomaisia ja lisänimiä, jotka puuttuivat artnimi-listalta (tai olivat vain väärän alkukirjaimen aliaksina)
M, N, Y = ["mies"], ["nainen"], ["yhtye"]
for n, t, a in [
    ("NSYNC", Y, ["N Sync", "'N Sync"]), ("P. Diddy", M, ["P Diddy"]), ("Puff Daddy", M, []), ("Diddy", M, []), ("Slim Shady", M, []),
    ("Fever Ray", N, []), ("Caribou", M, []), ("Funkadelic", Y, []), ("GIMS", M, []), ("Thirty Seconds to Mars", Y, []),
    ("Aitch", M, []), ("Bicep", Y, []), ("Flying Lotus", M, []), ("Felix da Housecat", M, []), ("Friendly Fires", Y, []), ("Fatlip", M, []),
    ("Grandson", M, []), ("Heather Nova", N, []), ("Iron & Wine", M, ["Iron and Wine"]), ("India.Arie", N, ["India Arie"]), ("I Prevail", Y, []), ("Illenium", M, []),
    ("Issues", Y, []), ("Iration", Y, []), ("Imperial Triumphant", Y, []), ("JME", M, []), ("Jungle", Y, []), ("K-Ci & JoJo", Y, ["K-Ci and JoJo"]), ("Kid Ink", M, []),
    ("Karma to Burn", Y, []), ("Londonbeat", Y, []), ("Lonestar", Y, []), ("Lola Marsh", Y, []), ("Lil Dicky", M, []), ("Leo Rojas", M, []), ("Leony", N, []), ("Lee Ann Womack", N, []),
    ("Marky Mark", M, []), ("Marky Mark and the Funky Bunch", Y, []), ("Nathaniel Rateliff", M, []), ("New Radicals", Y, []), ("Noah and the Whale", Y, []),
    ("No Use for a Name", Y, []), ("Noisettes", Y, []), ("Nickel Creek", Y, []), ("Night Lovell", M, []), ("Nina Nesbitt", N, []), ("Nico Santos", M, []),
    ("Nothing More", Y, []), ("NxWorries", Y, []), ("The O'Jays", Y, ["O'Jays", "OJays"]), ("Of Montreal", Y, []), ("Oh Wonder", Y, []), ("Old Dominion", Y, []),
    ("Ozark Mountain Daredevils", Y, []), ("Oh Sees", Y, ["Thee Oh Sees"]), ("O.A.R.", Y, []), ("Omar Souleyman", M, []),
    ("Paul Kalkbrenner", M, []), ("Peggy Gou", N, []), ("Perfume Genius", M, []), ("Phantogram", Y, []), ("Pavlov's Dog", Y, []), ("Pascal Letoublon", M, []),
    ("Saint Motel", Y, []), ("Shaun Ryder", M, []), ("Trevor Daniel", M, []), ("Vicious Rumors", Y, []), ("Vulfpeck", Y, []), ("Vargas & Lagola", Y, ["Vargas and Lagola", "Vargas Lagola"]),
    ("Walker Hayes", M, []), ("Warpaint", Y, []), ("Ween", Y, []), ("We Came as Romans", Y, []), ("Wild Beasts", Y, []), ("Woodkid", M, []),
    ("Wolves in the Throne Room", Y, []), ("Wilbert Harrison", M, []), ("Wee Papa Girl Rappers", Y, []), ("Wendy James", N, []), ("Wretch 32", M, []),
    ("The Wallflowers", Y, []), ("Wolfgang Petry", M, []), ("Eliza Rose", N, []),
]:
    yksi = ["n-yksinimi"] if t is not Y and " " not in n else []
    L("artnimi-artistit", n, 700 if n in ("NSYNC", "P. Diddy", "Slim Shady", "Puff Daddy") else 3500, t + yksi, a)
for l, s in (("suomalaiset", 150), ("suomi-artistit", 150), ("artnimi-artistit", 1500)):
    L(l, "Lännen-Jukka", s, ["mies"] + (["suomi"] if l[0] == "a" else []), ["Lännen Jukka"])
    L(l, "Severi Suhonen", s * 3, ["mies"] + (["suomi"] if l[0] == "a" else []))
# Tunnetut The-biisit ylemmäs kuin lähdelistan mukaan
for i, n in enumerate("The Phantom of the Opera;The Joker;The Reason;The Rose;The Bad Touch;The Business;The End;The Riddle;The Boxer;The Entertainer;The Black Parade;The Girl from Ipanema;The First Cut Is the Deepest;The Star-Spangled Banner;The Chain;The Wild Rover;The One;The Greatest;The River;The Way I Are;The Wall;The Cure;The Visitors;The Day Before You Came;The Christmas Song;The Imperial March;The Invisible Man;The Voice;The Call".split(";")):
    L("uudet-kirjain-ulk", n, 500 + 40 * i)
L("uudet-kirjain-ulk", "Let the Sunshine In", 1500, a=["Aquarius/Let the Sunshine In"])
L("uudet-kirjain-ulk", "Tiny Bubbles", 9000)
# Suomalaisia artisteja, jotka löytyivät kokeilemalla
for n, s, t, a in [("Teemu Keisteri", 150, ["mies"], []), ("MC Nikke T", 200, ["mies"], ["M.C. Nikke T", "Nikke T"]), ("DJ Slow", 400, ["mies"], []),
                   ("Pohjolan Pidot", 900, ["yhtye"], []), ("Lahden kaupunginorkesteri", 900, ["yhtye"], []), ("Turun filharmoninen orkesteri", 900, ["yhtye"], []),
                   ("Tampereen kaupunginorkesteri", 900, ["yhtye"], ["Tampere Filharmonia"]), ("Tapiola Sinfonietta", 900, ["yhtye"], [])]:
    L("suomalaiset", n, s, t, a)
    L("suomi-artistit", n, s, t, a)
    if n != "Teemu Keisteri":
        L("artnimi-artistit", n, s * 12, t + ["suomi"], a)
for l in ("suomalaiset", "suomi-artistit"):
    alias.setdefault(l, {})["Pertti Kurikan Nimipäivät"] = ["PKN"]
L("uudet-kirjain-ulk", "Allein Allein", 3000)
L("uudet-kirjain-fi", "Koskenkorva", 1500)
for n, s in [("Vaasan valssi", 1500), ("Vesivehmaa", 1500), ("Oi kuusipuu", 400)]:
    L("perinne-biisit-fi", n, s)
