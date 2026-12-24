"""t1-biisinimet: biisin nimi -kysymysten korjaukset (nimet-*, r8-biisi-*, s8-biisi-*).

    python3 scripts/harvinainen/kerays/t1-biisinimet.py

Lukee kokeiltavat vastaukset (t1-biisinimet.txt, 2 ja 3), etsii ne pelin kopiosta
(valimuisti/peli2) ja kirjoittaa data/korjaukset/t1-biisinimet.json:n. Rivien nimistä osa on
hakuarvauksia, joten uutena lisätään vain nimi, joka on jo jollain muulla pelin biisilistalla
tai löytyi Deezeristä täsmälleen samannimisenä (t1-biisinimet-deezer.json), ja jossa kysytty
sana todella on (SANAT). Suosio annetaan keruun raakaluvuilla, ei pelin kopion luvuilla:
kopiossa suosio on muutettu sijaksi (3000/(sija+1)).
"""
import glob, json, os, re, sys
from collections import defaultdict
from pathlib import Path
HAK = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HAK), str(HAK / "kerays")]
from nimet import nrm
OMA = "t1-biisinimet"
P = HAK / "valimuisti" / "peli2"
the = lambda s: re.sub(r"^the ", "", s)

# ---------------- Mitä nimessä pitää olla (normalisoidusta nimestä, ei ääkkösiä) ----------------
W = lambda s: rf"(?<![a-z0-9])(?:{s})(?![a-z0-9])"
SANAT = {
 "nimet-rakkaus": r"rakka[us]", "nimet-love": W("love"), "nimet-night": r"night",
 "nimet-yo": r"(?<![a-z])yo(?!ung|u |u$|ur|ga)|(kesa|aamu|joulu|juhla|tahti|kuutamo|juhannus|vappu|lauantai)yo",
 "nimet-sydan": r"sydan|sydam", "nimet-heart": r"heart", "nimet-kesa": r"kesa(?!nto)", "nimet-summer": r"summer",
 "nimet-tanssi": r"tanssi|danc", "nimet-aurinko": r"aurin|" + W("sun|suns|sunny|sunshine|sunrise|sunset|sunlight|sunglasses|sunflower|sunflowers"),
 "nimet-kuu": W(r"kuu|kuun|kuuta|kuussa|kuuhun|kuulle|kuusta|kuut|taysikuu|taysikuun|uusikuu") + r"|kuutam|kuuhullu|kuunsade|kuumatka|kuulaulu|moon",
 "nimet-tahti": r"tahti|tahte|tahde|" + r"(?<![a-z])star(?!t|e|k|v|l[^i]|dust? zz)|star(s|man|boy|light)?(?![a-z])",
 "nimet-taivas": r"taiva|heaven|(?<![a-z])sk(y|ies)", "nimet-sade": r"(?<![a-z])sad(e|et|etta|epaiva|etanssi)(?![a-z])|(vesi|kesa|lumi|syys|purppura)sade|satee|sateen|sataa|rain(?!e|a)|(?<![a-z])sadepaiva",
 "nimet-meri": r"(?<![a-z])mer(i|en|ta|elle|ella|esta|essa|ten|et|ille)(?![a-z])|(?<![a-z])meri(mie|poi|tuul|taht|pihka)|meren|(ita|vali|jaa|musta)mer[ie]|" + W("sea|seas") + r"|ocean",
 "nimet-tuli": r"liek|" + r"(?<![a-z])(fire|burn)", "nimet-tytto": r"tytto|tyton|tytot|tytar(?=x)|tytol|tytos|tytt|girl", "nimet-poika": r"poika|poja|poik[ai]|boy",
 "nimet-baby": W("baby|babys"), "nimet-maailma": r"maailma|world", "nimet-elama": r"elama|" + W("life"),
 "nimet-koti": W(r"kot(i|iin|ona|oa|ini|ia|isi|it|eihin|iini|iinsa)|kodi(n|t)|kotoa|kotoani") + r"|koti(matka|maa|in|polku|katu|ranna|ikava|kontu|seutu|satama)|" + r"(?<![a-z])home(?!r)",
 "nimet-dream": r"unelm|haave|dream", "nimet-rock": r"(?<![a-z])rock(?!et|ab.*zz)", "nimet-helsinki": r"helsin[kg]",
 "nimet-musta": r"(?<![a-z])mus(ta|tat|tan|taa|tia|tien|talla|tassa|tavalko)|" + r"(?<![a-z])black", "nimet-valkoinen": r"valkoi|valkea|valkei|valko|(?<![a-z])white",
 "nimet-sininen": r"sini(nen|se|si|sta|ni|valko|sil)|sinist|" + W("blue|blues eyes|bluer") + r"|bluejean|blueb", "nimet-punainen": r"puna|" + W("red|redder"),
 "nimet-aika": r"(?<![a-z])(aika(?!isin|a? ?z)|aja(n|t|ssa|sta)(?![a-z])|aikaa|aikoj|aikan)|(kesa|joulun|uusi|loma|nuoruus)aika|(?<![a-z])time|(summer|christmas)time",
 "nimet-onni": r"onni|onnea|onnel|onnen|onnek|onnes|happ(y|ier|iness)", "nimet-yksin": r"(?<![a-z])yksin|(?<![a-z])(alone|lonely|lonesome)",
 "nimet-peli": r"(?<![a-z])pel(i|it|in|ia|ata|aa|aaja|imies|imiehen)(?![a-z])|peli(?![a-z])|leik(ki|in|it|kia|itaan|kiva|kis|kit)|" + W("game|games|lovegame|endgame"),
 "nimet-tuuli": r"(?<![a-z])tuul(i|e)|tuuli(?![a-z])|tuulten|" + W("wind|winds|windy"), "nimet-lumi": r"lumi|lume[nts]|" + W("lunta") + r"|(?<![a-z])snow",
 "nimet-joulu": r"joulu|christmas|xmas", "nimet-ala": W("ala|dont"), "nimet-enkeli": r"enkel|" + W("angels?|angel ?s?"), "nimet-jumala": r"jumal|jees|jesus|" + W("gods?"),
 "nimet-hullu": r"hullu|craz(y|ie)", "nimet-sina": W(r"sina|sa|sinun|sun|sinua|sua|sinulle|sulle|sinut|sut|sinuun|suhun|sinusta|susta|sinussa|sussa|sinulla|sulla|sinulta|sulta|suo"),
 "nimet-mina": W(r"mina|ma|minun|mun|minua|mua|minulle|mulle|minut|mut|minuun|muhun|minusta|musta|minussa|mussa|minulla|mulla|minulta"),
 "nimet-you": W("you|u|youre|youll|youve|youd"), "nimet-me": W("me"),
 "nimet-kysymys": W(r"mita|miksi|miks|mika|kuka|ketka|missa|mista|mihin|minne|milloin|koska|miten|kuinka|montako|ken|kenen|miltae|milta|mitka|kumpi|what|whats|why|who|whos|whom|whose|where|wheres|when|how|which|quando|mites|kelle|kenelle|do you|are you|should i|will you|can you|oletko|kuuletko|saanko|kuuleeko|itketko|muistatko|haluatko|tahdotko|onko"),
 "nimet-juhla": r"juhl|bilee|bile(et|b)|" + W("party|partytime|parties|partys"),
 "nimet-suudelma": r"suudel|suutel|suukk|pusu|" + W("kiss|kisses|kissed|kissing"), "nimet-itku": r"itk[ue]|itkin|itke|kyynel|" + W("cry|crying|cryin|cries|cried") + r"|teardrop|" + W("tears"),
 "nimet-hyvasti": r"hyvasti|heippa|nakemiin|goodbye|" + W("bye|farewell|adios|arrivederci|ciao|sayonara|auf wiedersehen|hasta la vista|so long|moi moi|hei hei"),
 "nimet-tervehdys": W(r"hei|moi|moikka|moro|terve|haloo|huomenta|hyvaa paivaa|hyvaa iltaa|morjens|hello|hey|hi|good morning|buenos dias|bonjour|aloha|hola|ciao|tervehdys"),
 "nimet-silmat": r"silm(a|i(?!t))|" + r"(?<![a-z])eye(s|d)?(?![a-z])", "nimet-puhelin": r"puhel(in|im|u)|soit(a|an|tak|tel)(?![a-z]*humppa)|kannyk|luuri|" + W("phone|telephone|call|calling|callin|calls|called|hotline|telefon|operator|payphone|iphone"),
 "nimet-raha": r"raha|markka|(?<![a-z])euro(?!vi|pe|op)|dollar|fyrkka|massi|" + W("money|moneytalks|cash|penny|pennies|bills|dime|kruunu|penni|miljonaari") + r"|miljonaari",
 "nimet-tie": W(r"tie|tien|tiet|teiden|teilla|tiella|tielle|tieta|katu|kadun|kadut|kaduilla|kadulla|kaduille|matka|matkan|matkalla|matkaa|matkaan|road|roads|street|streets|highway|avenue|boulevard|trip|route 66|journey|bon voyage") + r"|(moottori|mokki|maan|koti|val|kyla|rauta)ti(e|en|ella)|(kesa|taht|unikko|kavely|rakkauden)i?katu|kotimatka|matka(mies|laulu|n)|maantie",
 "nimet-vuodenaika": r"talv|syksy|syys(?!t ?z|kuu)|keva|" + W("winter|wintertime|autumn|spring|springtime|winters"),
 "nimet-kuukausi": r"(tammi|helmi|maalis|huhti|touko|kesa|heina|elo|syys|loka|marras|joulu)kuu|" + W("january|february|march|april|may|june|july|august|september|october|november|december"),
 "nimet-perhe": W(r"aiti|aidin|aidille|aideista|aiteni|isa|isan|isalle|isin|isi|isaa|veli|veljet|veljeni|veljen|sisko|siskot|siskon|sisar|mummo|mummon|mummoni|mummola|vaari|vaarin|ukki|isoaiti|isoisa|isoisan|serkku|serkkutytto|vaimo|vaimoni|anoppi|perhe|poikani|mama|mamas|mamma|mother|mothers|mom|mommy|momma|papa|papas|father|fathers|dad|daddy|daddys|sister|sisters|brother|brothers|cousin|uncle|aunt|grandma|grandpa|son|daughter|family") + r"|sisarta",
 "r8-biisi-nainen-mies": r"nai(nen|sen|set|sia|sten|sta)(?![a-z])|mies|miehe|miest|miehi|" + W("woman|women|man|men|womans|mans"),
 "r8-biisi-aamu-ilta": r"aamu|" + W(r"ilta|illan|illalla|iltana|iltaa|iltaisin|illassa|illat|illoin|iltojen") + r"|(kesa|talvi|syys|lauantai|perjantai|sunnuntai|koti|joulu)(ilta|illan)|(?<![a-z])ilta|huomenta zz|(?<![a-z])mornin|evening",
 "r8-biisi-aina": W("aina") + r"|ikui|" + W("always|forever|eternal|eternity|4ever|eternally"),
 "r8-biisi-tanaan": r"tanaan|huomen(na|i|n)|huomi(n|s)|eilen|eili[ns]|" + W("tonight|tonights|today|tomorrow|tomorrows|yesterday|yesterdays"),
 "r8-biisi-kaunis": r"kauni|kaune|kauno|beaut", "r8-biisi-helvetti": r"helvet|" + r"(?<![a-z])piru(?!et)|saatan|" + W("hell|hells|devil|devils|satan|hellraiser|hellfire"),
 "r8-biisi-laulu-song": r"laulu|lauluj|musii|" + r"(?<![a-z])(song|music)|lovesong|swansong",
 "r8-biisi-ystava": r"ystav|kaver|friend", "r8-biisi-kulta": r"(?<![a-z])(kult[ai]|kullan)|hope(a|i)(?!s)|timant|(?<![a-z])(gold|silver|diamond)|kulta(?![a-z])",
 "r8-biisi-vesi": W(r"vesi|vetta|veden|vedet|vedessa|veteen|jarvi|jarven|jarvella|jarvelle|joki|joen|joella|joelle|jokea|jarvet") + r"|(vesi)(sade|lasi|vehm.*zz)|(kalla|kaivo|musta)vesi|(?<![a-z])joki(laiva|laak|ran)|(joutsen|kuolema|sakki|sorsa|pyha)jarv|" + r"(?<![a-z])(river|lake|water(?!loo))|water(?![a-z])",
 "r8-biisi-koko": r"(?<![a-z])(pien[ie]|iso(?!i|n?mae zz)|suur(i|e))|" + W("little|big|isot"),
 "r8-biisi-hyva-paha": r"(?<![a-z])hyv(a|i)|(?<![a-z])paha(?!nka)|" + W("good|bad|goodbye|goodbyes|baddest|goodies"),
 "r8-biisi-viimeinen": r"viimei|ensimm|" + W("last|first"), "r8-biisi-vapaa": r"vapa[au]|" + W("free|freedom|freed|freebird"),
 "r8-biisi-katu-oh": W("oh|ooh|ohh|yeah|la la|la la la|lalala|lala|o holy") + r"|la la|trala",
 "s8-biisi-paiva": r"paiva|paivi(?!t)|" + r"(?<![a-z])day|" + W("yesterday|today|someday|everyday|birthday|holiday|sunday|monday|tuesday|wednesday|thursday|friday|saturday|days|midday"),
 "s8-biisi-mitta": r"vuo(si|de|te|tta|ks)|vuosi|" + W(r"tunti|tunnin|tunnit|tuntia|tuntien|minuutti|minuutin|minuutit|minuuttia|year|years|hour|hours|minute|minutes"),
 "s8-biisi-ei": W("ei|en|no|never|eipa|enka|eika|neverland"), "s8-biisi-ranta": r"ranta|ranna|rantoj|rannoi|saar(i|e)|" + W("beach|beaches|island|islands"),
 "s8-biisi-metsa": r"metsa|metsi|vuor(i(?!sto|t)|e)|vuoristo|" + W(r"maki|maen|makea|maella|hill|hills|mountain|mountains|hilltop") + r"|maki(?![a-z])",
 "s8-biisi-valo": r"(?<![a-z])valo(?!k|a?sz)|valo(t|n|a|ssa|issa)?(?![a-z])|varjo|pime|(?<![a-z])(light(?!n)|shadow|dark)|light(s)?(?![a-z])",
 "s8-biisi-lento": r"lent(a|o|e)|lenna|lensi|siip|siive|siivi|" + W("fly|flying|flies|wing|wings|butterfly zz"), "s8-biisi-juosta": r"juoks|juost|juosta|kavel|" + W("run|runs|runnin|running|runner|runaway|walk|walks|walkin|walking|walked"),
 "s8-biisi-want": r"halua|haluu|haluis|tahdo|tahto(?!m)|" + W("want|wants|wanted|wanna|need|needs|needed"),
 "s8-biisi-tule": W(r"tule|tulla|tuu|tulen|tuun|tulee|tuut|tulet|tulkaa|tullaan|tulkoon|tullut|tulleet|tuli|tulit|tulin|tulisi|tulisit|tuletko|tuutko|tultiin|come|comes|coming|comin"),
 "s8-biisi-kaikki": r"(?<![a-z])kaik(ki|en|k|e)|" + W("all|every|everybody|everything|everyday|everywhere|everyone|everybodys"), "s8-biisi-my": W("mun|minun|my"),
 "s8-biisi-han": W("han|hanen|hanet|hanta|hanelle|hanella|hanesta|hanen|she|he|her|him|shes|hes|hers"),
}
# Vaatimus vain osalle: näissä sanaluokka on avoin (eläimet, ruoat ...), joten nimi tarkistettu käsin alla.
KASIN = {
 "nimet-naisennimi": "Hilma;Bette Davis Eyes;Stacy's Mom;Liisa ja Lauri;Lyyti;Reetta;Chiquitita!;Suzie Q;Pikku Lauri!;Rosvo-Roope!;Hannah;Iida!",
 "nimet-miehennimi": "Pikku-Matti;Timo;Olli;Kalle Ankka;Buddy Holly;Moves Like Jagger;Levon;Rauli;Juri Gagarin;Simo;Puukko-Mackie;Bennie and the Jets;Mannerheim;Kekkonen;Ukko Nooa;Jorma;Martti;Santeri;Severi Suhonen;Sulo Vilen;Jamppa;Kaapo;Uncle Albert;Hulivili Kalle;Pekka Töpöhäntä;Tatu ja Patu;Pertti;Kelly",
 "nimet-kaupunki": "Vaasa;Kemi;Rovaniemi;Joensuu;Rio;LA Woman;Tallinna;Pori;Mikkeli;Seinäjoki;Hangon keksi;Hanko;Jyväskylä;Philadelphia Freedom;Houston;Miami Beach;Leningrad;Forssa;Hämeenlinna;Pietari;Moskau;Barcelona Nights;Ich bin ein Berliner;Tie vie Tampereelle",
 "nimet-maa": "Ranska;Africa!;From Russia with Love;Viva España;Turning Japanese;Little China Girl;Venäjä;Sweden;Egypti;Kreikka;Thaimaa;Amerikka;Amerika;Anarchy in the U.K.;Kiitos Suomi;Norja;Viro;Eesti;Saksa;Intia;Itävalta;Puola;Suomen lapsi;Terve Suomi;Made in Finland;Greenland!;Suomi on hyvä maa;Oi maamme Suomi",
 "nimet-vari": "Punaiset huulet;Vihreä joki;Lilac Wine;Keltaiset ruusut;Punatukkaiselle tytölleni;A Whiter Shade of Pale;Blueberry Hill;Ebony and Ivory;Pinkit korkokengät;Valkoiset pilvet;Rakkaus on lumivalkoinen;Paint It Red;Ruskeat silmät;Ne ruskeat silmät;Punainen auto;Sinivalkoinen;Purple Haze;Purple Rain;Orange",
 "nimet-numero": "Yhdentoista virran maa;Tuhansien rakkauksien kesä;Kahdeksas ihme;Kolme kaunista;Seven Seconds;Sata;Yksi pieni elefantti marssi näin;Yks kaks kolme;Seitsemäs taivas;Seitsemän;Neljä;Viisi",
 "nimet-elain": "Villihevosia;Villihevosia yössä;Musta lammas;Buffalo Soldier;Kissanpäivät;Kissa vieköön;Karhuemon unilaulu;Karhunpoika sairastaa;Hämähäkki;Ankkalampi;Pieni ankanpoikanen;Porsaita äidin oomme kaikki;Hirvi;Koiruuksia;Possu;Bird Is the Word;Rockin' Robin;Lintu lensi;Oravanpyörä;Lintunen;Jäniksen selkä;Kärpänen;Kesä ja kärpäset;Peura;Hey Bulldog;I Am the Walrus;Octopus's Garden;When Doves Cry;Little Red Rooster;Bat Out of Hell;Yksi pieni elefantti marssi näin;Ankka;Etana;Kissankulta;Maan korvessa kulkevi karhun;Pikku Orava;Sudenmorsian;Buffalo Stance;Haukka;Leijona;Koira;Karhu;Susi;Joutsen",
 "nimet-viikonpaiva": "Keskiviikko;Harmaa maanantai;Saturday Night Fever;Perjantai-ilta;Joka lauantai;Sweet Sunday;Another Sunday;Sininen maanantai",
 "nimet-ruoka": "Viina;Viinaa;Jäätelökesä;Mansikkamäki;Lettukesti;Karkkipäivä;Sokerihumala;Espresso;Piparkakkutalo;Omenapuu;Hernekeitto;Pannukakku;Kossu;Kaljaa;Gin ja tonic;Candyman;Lonkero;Siideri;Puuro;Rusinoita pullassa;Bubblegum;Pumpkin;Leipuri Hiiva;Piparminttu;Peppermint Twist;Vodka;Blueberry Hill;Lemon Tree;Savoy Truffle;Karjalanpiirakka;Suklaasydän;Makkara;Kahvia;Kahvi;Kalja;Suklaata;Hunajaa;Samppanjaa;Viiniä;Viski;Salmiakki",
 "nimet-kulkuneuvo": "Avaimet mun kiesiin;Lemmenlaiva;Musta Mersu;Autoradio;Jumbo Jet;Rekkamies;Rekka;Yöjuna;Laivat;Laiva;Rocket Man;Polkupyörä;Bicycle Race;Mopo;Linjuriautossa;Vene;Rakettimies;Traktori;Bussi;Taksi;Metro;Lada;Volvo;Porsche;Space Truckin';Merirosvolaiva;Moottoripyörä;Kuorma-auto;Raketti;Helikopteri;Fillari;Lentokone;Ilmapallo;Banana Boat Song;Ilmalaiva Italia;Punainen auto;Leaving on a Jet Plane;Long Train Runnin';Mopolla;Skootteri;Veturi;Paloauto;Mopoauto",
 "nimet-vaate": "Pinkit korkokengät;Punaiset kengät;Kengät;Hattu;Raspberry Beret;Bikini;T-paita;Paita;Farkut;Nahkatakki;Mekko;Musta mekko;Punainen mekko;Saappaat;Kumisaappaat;Lapaset;Forever in Blue Jeans;Bluejean Bop;Hattu päässä;Sukat;Villasukat;Villapaita;Vanhat kengät;Vanhat farkut;Lippalakki;Kenkä;Pipo;Verkkarit;Fur Coat;Korkokengät;Minihame;Tossut;Tanssikengät;Huivi;Kaulaliina;Hääpuku;Housut pois;Baggy Trousers;Levikset;Isoisän hattu;Isoisän olkihattu;Bubikopf ja minihame;Sharp Dressed Man!;Itsy Bitsy Teenie Weenie Yellow Polka Dot Bikini;Coat of Many Colors;Pumped Up Kicks",
 "nimet-ammatti": "Merimies;Seppä;Taxman;Paperback Writer;I Shot the Sheriff;Poliisi;Sotilaspoika;Taivaanrannan maalari;Kulkukauppias;Buffalo Soldier;Private Dancer;Dr. Feelgood;Doctor Jones;Merimiehen kaipuu;Rekkamies;Trubaduuri;Sotilas;Please Mr. Postman;Mr. Postman;Postimies;Opettaja;Hot for Teacher;Palomies;Leipuri;Leipuri Hiiva;Lääkäri;Tohtori;Tohtori Sykerö;Sairaanhoitaja;Kapteeni;Kapteeni käskee;Space Cowboy;Wichita Lineman;Tiny Dancer;Keisari;Kreivi;Paroni;Kiviniemen paroni;Presidentti;President;Pappi;Son of a Preacher Man;Soitto soittajalle;Lentäjän poika;Lentäjä;Emäntä;Renki;Kaivosmies;Metsuri;Tukkijätkä;Kalastaja;Cowboy;Merirosvo;Pirate;Näyttelijä;Supermodel;Fireman;Räppäri;Tanssija;Laulaja;Laulava lihakauppias;Kuningaskobra;Yön kuningatar;Prinsessa;Kuningas;Kuningatar;Captain Jack;Preacher",
 "nimet-kasvi": "Orvokki;Flowers;Kukkia;Kukka;Kukkaloisto;Tulppaanit;Kielo;Kielonkukka;Koivu;Ruusutarha;Vanha tammi;Kuusi;Oi kuusipuu;Kuusipuu;Joulupuu;Joulupuu on rakennettu;Punaiset ruusut;Keltaiset ruusut;Ruusunen;Kultaruusu;Daisy;Syreeni;Syreenit;Omenapuu;Pihlaja;Pihlajan kukka;Pihlajanmarjat;Kaktus;La Vie en rose;Ramblin' Rose;Lumikukka;Lotus;Cherry Blossom;Lilies;Lilac Wine;Vuokko;Kukkakauppa;Villiruusu;Kesäkukka;Päivänkakkara;Voikukka;Mustat ruusut;Apilaniitty;Kukkameri;Palm Trees;Tree;Valkovuokot;Metsäkukkia;Puu;Miljoona ruusua;Ruusuja hopeamaljassa;Edelweiss;Mansikkamäki;Sininen kukka;Kotkan ruusu;Viinirypäleet",
 "nimet-keho": "Punaiset huulet;Käsi kädessä;Huulet;Head Over Heels;Shoulders;Ne ruskeat silmät;Hips Don't Lie;I've Got You Under My Skin;Under My Skin;Kasvot;Kädet;Kädet ylös;Hands Up;Baby Got Back;Pää ja olkapää;Jalat;Hiukset;Nenä;Peppu;Tuulee tukkaan;Luut;Iho;Iholla;Silmiisi sun;Legs;Bones;Skin;Cheek to Cheek;Eyes Without a Face;Perse;Kylmät kädet;Sydänääniä;Face;Head Like a Hole;Barefoot;Parta;Poker Face;Pää pilvissä;Heartbreak Hotel;Lips Are Movin;Pää, olkapää, peppu;Head, Shoulders, Knees and Toes;Read My Lips;Lipstick",
 "nimet-alkoholi": "Kännissä;Känni;Viina;Viinaa;Kalja;Kaljaa;Kossu;Olut;Drunk;Drunk in Love;Streams of Whiskey;Whisky;Viski;Humala;Humalassa;Rum and Coca-Cola;Jallu;Siideri;Sahti;Champagne;Punaviini;Punaviiniä;Bisse;Skumppaa;Skumppa;Booli;Gin;Mojito;Gin Tonic;Pontikka;Kiljua;Lonkero;Samppanjaa;Viiniä;Lilac Wine;Strawberry Wine;Tennessee Whiskey;Kännissä ja läpällä;Gin and Juice;Beer;Vodka;Cocktail;Kaljakellunta;Alabama Song (Whiskey Bar);Beer Barrel Polka;Vodka Polka;Whiskey Lullaby;Sokerihumala",
 "r8-biisi-rakennus": "Talo;Hotelli;Kirkko;Take Me to Church;Hiekkalinna;Tähtitorni;Kotini on linnani;Linna;Pilvilinna;Pilvilinnoja;Valkea talo;Mökki;Mummonmökki;Kahvila;Autotalli;Kerrostalo;Kellari;Baari;Baarikärpänen;Tyhjä huone;Vessa;Huone;Castle on the Hill;In My Room;Room;Haunted House;House;Lighthouse;Majakka;Vankila;Folsom Prison Blues;Kesähuvila;Valkoinen huvila;Sininen huvimaja;Piparkakkutalo;Karkkitalo;House Party;Kioski;Koulu;Tehdas;Factory;Mylly;Vanha mylly;Lato;Latotanssit;Motelli;Chelsea Hotel;Chelsea Hotel #2;White House;Kasarmi;Torni;Asema;Rautatieasema;Lentokenttä;Yökerho;Tanssilava;Tanssisali;Glass House;Brick House;Teatteri;Majatalo;Sauna;Satu meni saunaan;Keittiö;Ladonovi;Punainen tupa ja perunamaa;Punainen tupa;Vanha tupa;Hotelli Helpotus;Hotelli Hannikainen;Tower of Song;Jailhouse Rock;Our House",
 "s8-biisi-saa": "Tuulee;Pakkanen;Helle;Hellettä;Sumu;Sumua;Usva;Lumimyrsky;Tyyntä myrskyn edellä;Tornado;Rajuilma;Räntää;Raesade;Halla;Pilvi;Pilvet;Mustat pilvet;Cloud Nine;Stormy Weather;Hurrikaani;Pyörremyrsky;Lumisade;Myrskyn jälkeen;Myrsky;Ukkonen;Salama;Sade;Lunta;Lumi;Tuuli;Sateenkaari;Ensilumi;Sataa;Kun sataa;Myrskyluodon Maija;Hirmumyrsky;Greased Lightnin';Thunder Road;Raindrops Keep Fallin' on My Head;Stormbringer;Clouds;Cloud;Fog;Storm;Lightning;Thunder;Rain;Snow;Like a Hurricane;Ride the Lightning;Lightning Crashes;Stormy Monday;Sateinen;Tuulen viemää;Let It Snow;Umbrella!",
 "s8-biisi-ase": "Miekka;Puukko;Luoti;Aseet;Ase;Kivääri;Pistooli;Revolveri;Knife;Bulletproof;Bullet;Bullets;Sword;Nuoli;Arrow;Tykki;Dynamiitti;Aikapommi;Timebomb;Time Bomb;Atomic Bomb;Atomipommi;Vetypommi;Cannonball;Cannon;Rocket;Guns for Hire;Guns;Gun;Top Gun;Top Gun Anthem;Hammer!;Molotov;Molotovin cocktail;Kranaatti;Haulikko;Miekkamies;Konepistooli;Keihäs;Torpedo;Ohjus;Taistelukirves;Kirves;Tomahawk;Puukkojunkkarit;Bazooka;Kalashnikov;The Man with the Golden Gun;Jäähyväiset aseille;Bombs Over Baghdad;Bombtrack;Cupid's Arrow;Silver Bullet;Magic Bullet;Jousi ja nuoli;Aseeton",
 "s8-biisi-ilmansuunta": "Etelä;Pohjoinen;Pohjois-Karjala;Pohjantähti;Lännen lokari;Itä;Länsi;Länteen;Wild Wild West;Wild West;East of Eden;Etelän tähti;Etelätuuli;Etelään;Pohjoistuuli;Pohjoisessa;Idästä länteen;North;South;East;West;East Coast;West Coast;Southern Man;South of the Border;Matkalla etelään;Aurinko laskee länteen;West Side Story;Westside;East Side;Eastside;Northern Lights;Northern Star;North Country Girl;Girl from the North Country;Pohjanmaa;Pohjanmaalla;Itä-Suomi;Itä-Helsinki;Länsimetro;Lounais-Suomi;Kaukana lännessä;Lännenmies;Villi länsi;Pohjolan yö;Southbound;North Star;Lännen nopein;West End Girls;Go West;Etelässä",
 "s8-biisi-tunne": "Ikävä;Pelko;Viha;Vihaan;Kaipuu;Suru;Surullinen;Ilo;Iloinen;Onni;Mustasukkainen;Jealous;Jealousy;Joy;Toivo;Hope;Hate;Hurt;Pain;Anger;Angry;Vihainen;Rohkeus;Ylpeys;Pride;Shame;Häpeä;Älä pelkää;En pelkää;Kateus;Kateellinen;Tuska;Kipu;Kipua;Epätoivo;Katkera;Yksinäisyys;Kiitollinen;Kaipaus;Intohimo;Passion;Desire;Freed from Desire;Raivo;Rage;Happiness;Regret;Kaiho;Huoli;Riemu;Lonely;Yksinäinen;Merimiehen kaipuu;Kaipaan sua;Mulla on ikävä;Mun on ikävä sua;Pelkään;Fear;Sad;Sadness;Onnea;Onnellinen;Jealous Guy;Joy to the World;Don't Look Back in Anger;I Hate Everything About You;Surulliset;Ikävöin",
 "s8-biisi-taru": "Kaunotar ja hirviö;Peikko;Tuhkimo;Lumikki;Punahilkka;Lohikäärme;Puff, the Magic Dragon;Vampyyri;Dracula;Frankenstein;Prinsessa Ruusunen;Ruusunen;Merenneito;Pieni merenneito;Mermaid;Noita;Noita-akka;Witch;Witchy Woman;Keiju;Keijukainen;Haamu;Aave;Ghostbusters;Ghost;Ghost Town;Demoni;Demons;Demon;Zombie;Tonttu;Tonttujen jouluyö;Maahinen;Jättiläinen;Giant;Lepakkomies;Batdance;Supermies;Supersankari;Yksisarvinen;Unicorn;The Last Unicorn;Hirviö;Hirviöt;Robin Hood;Pinokkio;Vuorenpeikko;Muumit;Joulupukki;Prince Ali;Väinämöinen;Ihmissusi;Kummitus;Kummitusjuna;Kummitustalo;Velho;Wizard;Pinball Wizard;Godzilla;King Kong;Menninkäinen;Hiisi;Nukkumatti;Saapasjalkakissa;The Beast;The Number of the Beast;Wonder Woman;Troll;Phantom of the Opera;The Phantom of the Opera;Hämähäkkimies;Werewolves of London;Vampire;Cinderella;Batman;Superman;Spiderman;Peter Pan;Levoton Tuhkimo;Monster;Monster Mash;Vampire Heart;Lumiukko",
 "s8-biisi-soitin": "Viulu;Viulunsoittaja;Mustalaisviulu;Huilu;Haitari;Harmonikka;Säkkipilli;Rumpu;Rummut;Rumpali;Piano;Pianomies;Vanha piano;Guitar;Guitar Man;Banjo;Dueling Banjos;Violin;Trumpetti;Trumpet;Kantele;Kello!;Isoisän kello!;Little Drummer Boy!;Bongo Song;The Bongo Song;Bongo Bong;Bongo Cha Cha Cha;Saksofoni;Mr. Saxobeat;Urut;Urkuri;Ukulele;Basso;Bass;Kitarankielet;Kitarasankari;Johnny Guitar;Punainen kitara;Sinisen kitaran;Mies ja kitara;Harp;Huuliharppu;Tamburiini;Tambourine;Marimba;Syntikka;Hanuri;Accordion;Panhuilu;Cello;Mandolin;Mandolin Rain;Mandoliinimies;Horn;Torvi;Boogie Woogie Bugle Boy;Paimenhuilu;Pajupilli;Bang the Drum All Day;Minä soitan harmonikkaa;Itkevä huilu;Kitarani;Kitara;Tubular Bells",
 "s8-biisi-tanssilaji": "Tango;Tango merellä;Letkis;Letkajenkka;Humppa;Ievan polkka;Jenkka;Samba;Lambada;Rumba;Valssi;Polkka;Saarenmaan valssi;Viimeinen valssi;Kulkurin valssi;Tango Pelargonia;Vesivehmaan jenkka;Soita humppaa;Jätkän humppa;Sohvaperunan humppa;Boogie Wonderland;Boogie Nights;Mikä boogie;Blame It on the Bossa Nova;Foxtrot;Jive;Mambo Italiano;Papa Loves Mambo;Salsa;Fandango;Flamenco;Limbo;Limbo Rock;Bolero;The Hustle;Begin the Beguine;Masurkka;Tennessee Waltz;Moskovan valssi;Veeran valssi;Kotkan tango;Elokuun valssi;Kuutamotango;Kissanpolkka;Kissalan polkka;Beer Barrel Polka;Electric Boogie;Disco Samba;Valse triste;Lapin jenkka;Viimeinen tango;Viimeinen tango Pariisissa;Twist;Charleston;Swing;Sininen tango;Mustan kissan tango;Tangokuningas;Tangoserenadi;Twistin' the Night Away",
}
KASIN = {q: {the(nrm(x)) for x in v.split(";") if not x.endswith("!")} for q, v in KASIN.items()}
RE = {q: re.compile(s) for q, s in SANAT.items()}


def toisto(n):
    s = n.split()
    return len(s) > len(set(s))


MUOTO = {"r8-biisi-toisto": toisto, "r8-biisi-viisi-sanaa": lambda n: len(n.split()) >= 5,
         "r8-biisi-lyhyt": lambda n: 1 < len(n.replace(" ", "")) <= 4, "nimet-yksisana": lambda n: " " not in n}


def sana_on(q, nimi):
    n = nrm(nimi)
    if q in RE:
        return bool(RE[q].search(n))
    if q in MUOTO:
        return MUOTO[q](n)
    if q in KASIN:
        return the(n) in KASIN[q]
    m = re.match(r"r8-biisi-fi-(\w)$", q)
    return bool(m) and the(n).startswith(m[1])


# ---------------- Pelin listat ----------------
KJ = json.loads((P / "kysymykset.json").read_text())
Q = {q["id"]: q for q in KJ["kysymykset"]}
_kopio = {}


def kopio(l):
    """Listan vastaukset: normalisoitu nimi -> [nimi, suosio, tagit], ja aliakset."""
    if l not in _kopio:
        f = glob.glob(str(P / l / "*.json")) if l in KJ["jaetut"] else [str(P / f"{l}.json")]
        d, al = {}, {}
        for r in (r for x in f for r in json.load(open(x))):
            v = d.setdefault(nrm(r[2]), [r[2], r[3], set(str(r[4] or "").split())])
            if r[0] not in al or al[r[0]][1] < r[3]:
                al[r[0]] = v
        for v in d.values():
            al[the(nrm(v[0]))] = v
        _kopio[l] = d, al
    return _kopio[l]


def sopivat(q):
    e, l = q["e"], q["l"]
    v = [r for r in kopio(l)[0].values() if all(any(t in r[2] for t in g) for g in e.get("t", []))
         and (not e.get("a") or the(nrm(r[0])).startswith(e["a"]))]
    return sorted(v, key=lambda r: -r[1])


# Todisteet olemassaolosta ja tuttuudesta: muut biisilistat, HittiSpotin kappaleet ja Deezer.
SUOMI, ULKO, TUTTU, KIRJOITUS = set(), set(), {}, {}
for l in {q["l"] for q in Q.values()}:
    if not re.match(r"^(hitit-biisit|laulut-|biisit-|bm-|tutut-|perinne-(?!tangokun)|nimet2?-biisit|euroviisut-kap|tapahtumat-(emma|umk)-biisit|[rs]8-biisi-)", l):
        continue
    rs = sorted(kopio(l)[0].items(), key=lambda x: -x[1][1])
    for i, (n, r) in enumerate(rs):
        KIRJOITUS.setdefault(the(n), r[0])
        # Tuttu: artistin 8 kärkibiisiä tai ison yleislistan kärki.
        raja = 8 if re.match(r"^(biisit|bm|tutut)-", l) else {"hitit-biisit": 1500, "perinne-biisit-fi": 2500, "perinne-biisit-ulk": 1500}.get(l, 0)
        if i < raja:
            TUTTU[the(n)] = min(TUTTU.get(the(n), 9e9), i)
for s in json.load(open(HAK.parent.parent / "katalogi.json")):
    t = re.sub(r"\s*[\(\[].*?[\)\]]", "", s["title"]).strip()
    KIRJOITUS.setdefault(the(nrm(t)), t)
    if s.get("tier", 9) <= 2:
        TUTTU[the(nrm(t))] = 0
for t, (fi, suurin) in json.load(open(HAK / "kerays" / f"{OMA}-deezer.json")).items():
    # Suomenkielinen nimi suomalaisena levytyksenä, muu vähintään kohtalaisen suosittuna.
    if fi or suurin > 200000:
        KIRJOITUS.setdefault(the(nrm(t)), t)
    if suurin > 700000:
        TUTTU.setdefault(the(nrm(t)), 0)
    elif fi > 130000 or suurin > 550000:
        TUTTU.setdefault(the(nrm(t)), 9e5)      # tuttu, mutta ei kysymyksen kärkeen

# ---------------- Raakasuosiot: keruu + tätä edeltävät korjaukset ----------------
RAAKA = defaultdict(dict)
LISTAT = {Q[q]["l"] for q in Q if re.match(r"^(nimet|r8-biisi|s8-biisi)-", q)}
for f in ("biisinimet", "biisinimet2", "perinne", "r8-uudet", "s8-uudet"):
    for l, v in json.load(open(HAK / f"data/kerays/{f}.json"))["listat"].items():
        if l in LISTAT:
            for r in sorted(v, key=lambda r: -r["s"]):
                if r["s"] > 0:
                    RAAKA[l].setdefault(nrm(r["n"]), float(r["s"]))
for f in sorted((HAK / "data/korjaukset").glob("*.json")):
    if f.stem >= OMA:
        break
    k = json.loads(f.read_text())
    for l in LISTAT:
        d = RAAKA[l]
        if l in k.get("lisaa", {}):
            j = sorted(d.values(), reverse=True)
            for x in k["lisaa"][l]:
                d.setdefault(nrm(x["n"]), float(x.get("s") or j[min(x.get("sijalle", len(j) // 2), len(j) - 1)]))
        for n, s in k.get("suosio", {}).get(l, {}).items():
            if nrm(n) in d:
                d[nrm(n)] = float(s)
        for n in k.get("pois", {}).get(l, []):
            d.pop(nrm(n), None)


def raaka(q, rs, sija):
    """Raakasuosio, jolla vastaus asettuu kysymyksen sijalle."""
    v = [RAAKA[q["l"]][nrm(r[0])] for r in rs[max(0, sija - 1):sija + 4] if nrm(r[0]) in RAAKA[q["l"]]]
    return sorted(v)[len(v) // 2] if v else min(RAAKA[q["l"]].values())


# ---------------- Korjaukset ----------------
# Käsin katsotut: väärä vastaus kärjessä (sana ei ole nimessä).
KAS = json.loads((HAK / "kerays" / f"{OMA}-kasin.json").read_text())
TAGI_POIS, POIS = KAS["tagi_pois"], KAS["pois"]
OHITA, KELPAA = set(KAS["ohita"]), set(KAS["kelpaa_jo"])
lisaa, suosio, loki = defaultdict(dict), defaultdict(dict), defaultdict(list)
for osa in ("", "2", "3"):
    for rivi in (HAK / "kerays" / f"{OMA}{osa}.txt").read_text().split("\n"):
        m = re.match(r"^([a-z0-9-]+): (.*)$", rivi)
        if not m or m[1] not in Q:
            continue
        q = Q[m[1]]
        l, tagit = q["l"], [g[0] for g in q["e"].get("t", [])]
        rs = sopivat(q)
        sija = {nrm(r[0]): i + 1 for i, r in enumerate(rs)}
        nimet, al = kopio(l)
        nahty = set()
        for t in m[2].split(";"):
            t = t.strip()
            n = the(nrm(t))
            if not n or n in nahty:
                continue
            nahty.add(n)
            if f"{q['id']}: {t}" in OHITA:
                continue
            i = len(nahty) - 1
            tuttu = n in TUTTU
            # Tuttu biisi sijalle 25-110, muu olemassa oleva häntään.
            koh = min(25 + 2 * i, 110) if tuttu else 220
            if TUTTU.get(n) == 9e5:
                koh = max(koh, 90)
            koh = max(1, min(koh, int(q["n"] * (0.35 if tuttu else 0.6))))
            r = nimet.get(nrm(t)) or al.get(n)
            if r and nrm(r[0]) in sija:
                if tuttu and the(nrm(r[0])) == n and sija[nrm(r[0])] > koh * 1.4 and nrm(r[0]) in RAAKA[l]:
                    s = raaka(q, rs, koh)
                    if s > RAAKA[l][nrm(r[0])]:
                        suosio[l][r[0]] = round(max(s, suosio[l].get(r[0], 0)), 3)
                        loki["nosto"].append(f"{q['id']}: {r[0]} {sija[nrm(r[0])]}->{koh}")
                continue
            if not sana_on(q["id"], t):
                loki["ei sanaa"].append(f"{q['id']}: {t}")
                continue
            if r and the(nrm(r[0])) == n:       # listalla, tagi puuttuu
                if not tagit:
                    continue
                x = lisaa[l].setdefault(nrm(r[0]), {"n": r[0], "t": set()})
                x["t"] |= set(tagit)
                loki["tagi"].append(f"{q['id']}: {r[0]}")
                continue
            if n not in KIRJOITUS:
                loki["ei varmistunut"].append(f"{q['id']}: {t}")
                continue
            if not tuttu and f"{q['id']}: {t}" in KELPAA:      # kelpaa jo kirjoitusvirheenä tai alkuna
                continue
            nimi = KIRJOITUS[n] if the(nrm(KIRJOITUS[n])) == n else t
            x = lisaa[l].setdefault(nrm(nimi), {"n": nimi, "s": 0, "t": set()})
            x["s"] = round(max(x.get("s", 0), raaka(q, rs, koh)), 3)
            x["t"] |= set(tagit) | ({"suomalainen", "suomeksi"} if l == "perinne-biisit-fi" else set())
            loki["uusi"].append(f"{q['id']}: {nimi}{'*' if tuttu else ''}")
# Uusi tai täydentyvä nimi kaikkiin saman listan kysymyksiin, joiden sana siinä on.
for l, d in lisaa.items():
    if l not in ("nimet-biisit", "nimet2-biisit"):
        continue
    for x in d.values():
        for qid, q in Q.items():
            if q["l"] == l and q["e"].get("t") and qid not in ("nimet-sina", "nimet-mina", "nimet-me") and sana_on(qid, x["n"]):
                if not (qid == "nimet-aika" and "aikuinen" in nrm(x["n"])):
                    x["t"].add(q["e"]["t"][0][0])
for l, n, tagit, a, qid, s in KAS["varmat"]:
    if nrm(n) in kopio(l)[0]:
        continue
    x = lisaa[l].setdefault(nrm(n), {"n": n, "s": 0, "t": set()})
    x["s"], x["t"] = max(x.get("s", 0), round(raaka(Q[qid], sopivat(Q[qid]), s), 3)), x["t"] | set(tagit)
    if a:
        x["a"] = a
ulos = {"teksti": KAS["teksti"], "alias": KAS["alias"], "lisaa": {l: [{**{k: v for k, v in x.items() if k != "t"}, **({"t": sorted(x["t"])} if x["t"] else {})} for x in d.values()] for l, d in sorted(lisaa.items())},
        "suosio": {l: d for l, d in sorted(suosio.items())}, "tagi_pois": TAGI_POIS, "pois": POIS}
ulos["suosio"] = {l: {n: s for n, s in d.items() if n not in POIS.get(l, [])} for l, d in ulos["suosio"].items()}
(HAK / "data" / "korjaukset" / f"{OMA}.json").write_text(json.dumps({k: v for k, v in ulos.items() if v}, ensure_ascii=False, indent=0) + "\n")
print({k: len(v) for k, v in loki.items()}, {k: sum(len(x) for x in v.values()) for k, v in ulos.items()})
if os.environ.get("LOKI"):
    json.dump(loki, open(os.environ["LOKI"], "w"), ensure_ascii=False, indent=0)
