"""Harvinaisimman keruu: paikat, kielet ja "sana biisin nimessä" -kysymykset.

    python3 scripts/harvinainen/kerays/paikat.py

Vastaus on tavallinen sana (kaupunki, eläin, väri...). Sana otetaan listalle vain,
jos jonkin repon biisilistan (tai artistinimen) nimestä löytyy se. Sanakirjat ovat
käsin laadittuja suosiojärjestyksessä (yleisimmin keksitty ensin).
Muut lähteet: en.wikipedia (Euroviisut: kielet, isäntäkaupungit, finaalit 2021-2026),
Wikidata (maiden nimet, Suomen kunnat), data/kerays/maat.json (artistien maat).
"""
import json, os, re, sys, glob, collections, unicodedata

HAK = os.path.dirname(os.path.abspath(__file__))
YLA = os.path.dirname(HAK)
JUURI = os.path.dirname(os.path.dirname(YLA))
DATA = os.path.join(YLA, "data", "kerays")
ULOS = os.path.join(DATA, "paikat.json")
sys.path.insert(0, YLA)
sys.path.insert(0, HAK)
import wd  # noqa: E402


def nrm(s):
    s = str(s).lower().replace("\u2019", "'")
    return " ".join(re.sub(r"[^\w']+", " ", s, flags=re.U).split())


# ---------------------------------------------------------------- biisien ja artistien nimet
biisit, artistit = {}, {}


def lisaa(d, nimi, p):
    nimi = re.sub(r"\s*[\(\[][^)\]]*(remaster|feat|live|version|mix|edit|remix|karaoke)[^)\]]*[\)\]]", "", nimi, flags=re.I)
    k = nrm(nimi)
    if k and (k not in d or d[k][1] < p):
        d[k] = (nimi, p)


for x in json.load(open(os.path.join(JUURI, "katalogi.json"))):
    lisaa(biisit, x["title"], {1: 100, 2: 60, 3: 40}.get(x.get("tier"), 20))
    lisaa(artistit, x["artist"], {1: 100, 2: 60, 3: 40}.get(x.get("tier"), 20))
for f in sorted(glob.glob(os.path.join(DATA, "*.json"))):
    nimi = os.path.basename(f)[:-5]
    if nimi == "paikat":
        continue
    for lid, rivit in json.load(open(f))["listat"].items():
        if "albumi" in lid or not rivit:
            continue
        onbiisi = re.search(r"biisi|kappale|laulu|^bm-|nimet", lid) and not re.search(r"lauluntekija|laulaja", lid)
        onart = re.search(r"artisti|esittaj", lid)
        if not (onbiisi or onart):
            continue
        katto = max(r["s"] for r in rivit) or 1
        for r in rivit:
            lisaa(biisit if onbiisi else artistit, r["n"], 30 * (max(r["s"], 0) / katto) ** 0.5)
vuodet = json.load(open(os.path.join(YLA, "data", "biisivuodet.json")))
for osa in vuodet.values():
    if isinstance(osa, dict):
        for a, bs in osa.items():
            lisaa(artistit, a, 1)
            for b in bs:
                lisaa(biisit, b, 1)

# ---------------------------------------------------------------- sanahaku
PAATE = (r"(?:n|a|ä|t|ta|tä|na|nä|ssa|ssä|sta|stä|an|än|en|in|on|ön|un|yn|seen|lla|llä|lta|ltä|lle|ksi|tta|ttä|"
         r"i|ni|ne|ja|jä|ia|iä|ita|itä|ien|jen|in|den|tten|issa|issä|ista|istä|illa|illä|ille|iin)?"
         r"(?:ni|si|nsa|nsä|mme|nne)?(?:kin|kaan|kään|ko|kö|han|hän|pa|pä|s)?")

sanasto_b = collections.defaultdict(set)
for k in biisit:
    for w in k.split():
        sanasto_b[w].add(k)
sanasto_a = collections.defaultdict(set)
for k in artistit:
    for w in k.split():
        sanasto_a[w].add(k)
cache = {}


def osumat(muodot, sanasto, joukko):
    """muodot: lista (regex koko sanalle tai monisanainen fraasi)."""
    out = set()
    for m in muodot:
        if " " in m:
            eka = m.split()[0]
            rx = re.compile(r"(?<![\w'])" + m + r"(?:'s|n|ssa|ssä|in)?(?![\w'])")
            for w, ks in sanasto.items():
                if w == eka:
                    out |= {k for k in ks if rx.search(k)}
        else:
            if m not in cache:
                cache[m] = re.compile(m)
            rx = cache[m]
            alku = re.match(r"[\w-]*", m.replace("(?:", "")).group(0) if not m.startswith("(") else ""
            for w, ks in sanasto.items():
                if rx.fullmatch(w):
                    out |= ks
    return out


NIMIPAATE = r"(?:n|lle)?"  # etunimet: ei sijapäätteitä, jotka tekevät toisen nimen (Mari + a)


def muodot(fi, en, paate=PAATE):
    m = []
    for v in fi:
        m.append(v if " " in v else "(?:" + v + ")" + paate)
    for v in en:
        m.append(v if " " in v else "(?:" + v + r")(?:'s|')?")
    return m


def musicbrainz(sana, muot):
    """Löytyykö MusicBrainzista kappale, jonka nimessä sana on."""
    import urllib.parse
    u = "https://musicbrainz.org/ws/2/recording?fmt=json&limit=100&query=" + urllib.parse.quote('recording:"%s"' % sana)
    try:
        r = wd.hae(u, otsakkeet={"User-Agent": "musiikkivisa-keruu/1.0"}, odota=1.2)
    except SystemExit:
        return []
    rx = [re.compile(r"(?<![\w'])(?:" + m + r")(?![\w'])") for m in muot]
    return [x["title"] for x in r.get("recordings", []) if any(y.search(nrm(x["title"])) for y in rx)]


def rivita(sanat, karki=40, artistitkin=False, nayta=False, paate=PAATE, mb=False):
    """sanat: [(nimi, aliakset, fi-vartalot, en-sanat)] suosiojärjestyksessä."""
    loytyi = []
    for i, (n, al, fi, en) in enumerate(sanat):
        m = muodot(fi, en, paate)
        o = osumat(m, sanasto_b, biisit)
        oa = osumat(m, sanasto_a, artistit) if artistitkin else set()
        if not o and not oa:
            t = musicbrainz(n, m) if mb else []
            if t:
                loytyi.append((i, n, al, 0, t[0]))
            continue
        esim = max([biisit[k] for k in o] or [artistit[k] for k in oa], key=lambda x: x[1])[0]
        loytyi.append((i, n, al, len(o) + len(oa), esim))
    paa = loytyi[:karki]
    hanta = sorted(loytyi[karki:], key=lambda x: (-x[3], x[0]))
    if nayta:
        print("; ".join(f"{x[1]}={x[4]}({x[3]})" for x in paa + hanta))
        print("  EI LÖYTYNYT:", ", ".join(s[0] for i, s in enumerate(sanat) if i not in {x[0] for x in loytyi}))
    return jarjestys([(x[1], x[2]) for x in paa + hanta])


def jarjestys(nimet):
    out, nahty = [], {}
    for n, al in nimet:
        if nrm(n) in nahty:
            continue
        rivi = {"n": n, "s": round(3000 / (len(out) + 3), 3)}
        a = [x for x in dict.fromkeys(al) if x and nrm(x) != nrm(n)]
        if a:
            rivi["a"] = a
        nahty[nrm(n)] = 1
        out.append(rivi)
    # aliakset eivät saa osua toisen rivin nimeen
    for r in out:
        if "a" in r:
            r["a"] = [x for x in r["a"] if nrm(x) not in nahty or nrm(x) == nrm(r["n"])]
    return out


# ---------------------------------------------------------------- sanakirjat
# Rivi: Nimi|aliakset|suomen sananmuodot|englannin/vieraat sananmuodot (pilkulla)
def P(teksti):
    out = []
    for r in teksti.strip().splitlines():
        r = r.strip()
        if not r or r.startswith("#"):
            continue
        n, al, fi, en = (r.split("|") + ["", "", ""])[:4]
        lista = lambda s: [x.strip() for x in s.split(",") if x.strip()]
        out.append((n, lista(al), lista(fi), lista(en)))
    return out


def kaupunki_rivit():
    return P("""
Helsinki|Hesa,Stadi|helsinki,helsingi,hesa,stadi|helsinki
New York|Nyk,NYC,New York City|new york,nyk|new york,nyc
Pariisi|Paris|pariisi|paris
Lontoo|London|lonto,lontoo,lontoon|london
Rooma|Rome,Roma|rooma|rome,roma
Los Angeles|LA,L.A.|los angeles|los angeles,l a
Tokio|Tokyo|tokio|tokyo
Berliini|Berlin|berliini,berliin|berlin
Amsterdam||amsterdam|amsterdam
Turku|Åbo|turku,turu|turku,åbo
Tampere|Manse,Tammerfors|tampere,manse|tampere
Barcelona||barcelona|barcelona
Venetsia|Venice,Venezia|venetsi|venice,venezia
Moskova|Moscow,Moskva|mosko,moskova|moscow,moskau,moskva
Tukholma|Stockholm|tukholm,tukholma|stockholm
San Francisco|Frisco|san francisco|san francisco,frisco
Las Vegas|Vegas|vegas|vegas
Chicago||chicago|chicago
Memphis||memphis|memphis
Nashville||nashville|nashville
Havanna|Havana|havann|havana
Kalkutta|Calcutta|kalkutta|calcutta
Bangkok||bangkok|bangkok
Casablanca||casablanca|casablanca
Monte Carlo||monte carlo|monte carlo
Miami||miami|miami
Hollywood||hollywood|hollywood
Liverpool||liverpool|liverpool
Manchester||manchester|manchester
Dublin||dublin|dublin
Glasgow||glasgow|glasgow
Edinburgh||edinburgh|edinburgh
Brighton||brighton|brighton
Birmingham||birmingham|birmingham
Sheffield||sheffield|sheffield
Belfast||belfast|belfast
Wien|Vienna|wien,wieni|vienna,wien
Praha|Prague|praha|prague,praha
Budapest||budapest|budapest
Varsova|Warsaw|varsova|warsaw
Lissabon|Lisbon,Lisboa|lissabon|lisbon,lisboa
Madrid||madrid|madrid
Sevilla|Seville|sevilla|seville,sevilla
Valencia||valencia|valencia
Granada||granada|granada
Malaga||malaga|malaga
Ibiza||ibiza|ibiza
Napoli|Naples|napoli|naples,napoli
Milano|Milan|milano|milan,milano
Firenze|Florence|firenze|florence,firenze
Verona||verona|verona
Torino|Turin|torino|turin,torino
Sorrento||sorrento|sorrento
Capri||capri|capri
Monaco||monaco|monaco
Nizza|Nice|nizza|nizza
Marseille||marseille|marseille
Cannes||cannes|cannes
Saint-Tropez|St. Tropez||saint tropez,st tropez
Bryssel|Brussels|bryssel|brussels
Antwerpen|Antwerp|antwerpen|antwerp
Rotterdam||rotterdam|rotterdam
Hampuri|Hamburg|hampuri|hamburg
München|Munich|münchen|munich,münchen
Köln|Cologne|köln|cologne,köln
Düsseldorf||düsseldorf|düsseldorf
Frankfurt||frankfurt|frankfurt
Zürich|Zurich|zürich|zurich,zürich
Geneve|Geneva|geneve|geneva
Oslo||oslo|oslo
Bergen||bergen|bergen
Kööpenhamina|Copenhagen,København,Köpis|kööpenhamin,köpis|copenhagen
Göteborg|Gothenburg|göteborg,göteporg|gothenburg,göteborg
Malmö||malmö|malmö,malmo
Reykjavik||reykjavik|reykjavik
Tallinna|Tallinn|tallinna,tallinn|tallinn
Riika|Riga|riika,riia|riga
Vilna|Vilnius|vilna|vilnius
Pietari|Leningrad,Saint Petersburg,St. Petersburg|pietari,pietarin,leningrad|petersburg,leningrad
Kiova|Kyiv,Kiev|kiova|kiev,kyiv
Ateena|Athens|ateena|athens
Istanbul|Konstantinopoli,Constantinople|istanbul,konstantinopol|istanbul,constantinople
Jerusalem|Jerusalem|jerusalem,jerusalemi|jerusalem
Betlehem|Bethlehem|betlehem|bethlehem
Babylon|Babylonia|babylon,baabel|babylon
Kairo|Cairo|kairo|cairo
Marrakesh||marrakes,marrakech|marrakesh,marrakech
Kingston||kingston|kingston
Mexico City|México|mexico city|mexico city
Acapulco||acapulco|acapulco
Tijuana||tijuana|tijuana
Rio de Janeiro|Rio|rio|rio
Buenos Aires||buenos aires|buenos aires
Santiago||santiago|santiago
Bogota|Bogotá|bogota|bogota,bogotá
Caracas||caracas|caracas
Lima||lima|lima
Montreal||montreal|montreal
Toronto||toronto|toronto
Vancouver||vancouver|vancouver
Boston||boston|boston
Philadelphia|Philly|philadelphia|philadelphia,philly
Washington||washington|washington
Detroit||detroit|detroit
Houston||houston|houston
Dallas||dallas|dallas
Austin||austin|austin
San Antonio||san antonio|san antonio
El Paso||el paso|el paso
Amarillo||amarillo|amarillo
Tulsa||tulsa|tulsa
Phoenix||phoenix|phoenix
Wichita||wichita|wichita
Galveston||galveston|galveston
Atlanta||atlanta|atlanta
New Orleans||new orleans|new orleans
Jackson||jackson|jackson
Mobile||mobile|mobile
Kansas City||kansas city|kansas city
St. Louis|Saint Louis||st louis,saint louis
Cincinnati||cincinnati|cincinnati
Cleveland||cleveland|cleveland
Pittsburgh||pittsburgh|pittsburgh
Baltimore||baltimore|baltimore
Seattle||seattle|seattle
Portland||portland|portland
Denver||denver|denver
Oklahoma City||oklahoma city|oklahoma city
Reno||reno|reno
San Jose||san jose|san jose
San Diego||san diego|san diego
San Bernardino||san bernardino|san bernardino
Santa Monica||santa monica|santa monica
Santa Fe||santa fe|santa fe
Malibu||malibu|malibu
Beverly Hills||beverly hills|beverly hills
Compton||compton|compton
Brooklyn||brooklyn|brooklyn
Manhattan||manhattan|manhattan
Harlem||harlem|harlem
Honolulu||honolulu|honolulu
Sydney||sydney|sydney
Melbourne||melbourne|melbourne
Shanghai||shanghai|shanghai
Peking|Beijing|peking|beijing,peking
Hongkong|Hong Kong|hongkong|hong kong
Singapore||singapore|singapore
Manila||manila|manila
Katmandu|Kathmandu|katmandu|katmandu,kathmandu
Bombay|Mumbai|bombay|bombay,mumbai
Delhi||delhi|delhi
Bagdad|Baghdad|bagdad|baghdad,bagdad
Teheran|Tehran|teheran|tehran,teheran
Beirut||beirut|beirut
Damaskos|Damascus|damasko|damascus
Timbuktu||timbuktu|timbuktu
Johannesburg||johannesburg|johannesburg
Soweto||soweto|soweto
Dakar||dakar|dakar
Lagos||lagos|lagos
Tanger|Tangier|tanger|tangier,tanger
Alexandria||aleksandria,alexandria|alexandria
Atlantis||atlantis|atlantis
Hiroshima||hiroshima|hiroshima
Nagasaki||nagasaki|nagasaki
Sarajevo||sarajevo|sarajevo
Belgrad|Belgrade|belgrad|belgrade
Bukarest|Bucharest|bukarest|bucharest
Sofia|||
Luxor||luxor|luxor
Mandalay||mandalay|mandalay
Samarkand||samarkand|samarkand
Vladivostok||vladivostok|vladivostok
Murmansk||murmansk|murmansk
Viipuri|Vyborg|viipuri,viipurin|vyborg
Sortavala||sortavala|sortavala
Petroskoi||petroskoi|
Narva||narva|narva
Visby||visby|visby
Uppsala||uppsala|uppsala
Umeå|Uumaja|uumaja|umeå
Haaparanta|Haparanda|haaparanna,haaparanta|haparanda
Kiiruna|Kiruna|kiiruna|kiruna
Luleå|Luulaja|luulaja|luleå
Ystad||ystad|ystad
Leeds||leeds|leeds
Bristol||bristol|bristol
Cambridge||cambridge|cambridge
Oxford||oxford|oxford
Nottingham||nottingham|nottingham
Newcastle||newcastle|newcastle
Coventry||coventry|coventry
Kingston upon Thames||kingston upon thames|kingston upon thames
Winchester||winchester|winchester
Scarborough||scarborough|scarborough
Blackpool||blackpool|blackpool
Waterloo||waterloo|waterloo
Woodstock||woodstock|woodstock
Waterford||waterford|waterford
Galway||galway|galway
Tipperary||tipperary|tipperary
Katowice||katowice|katowice
Gdansk|Danzig|gdansk,danzig|gdansk,danzig
Leipzig||leipzig|leipzig
Dresden||dresden|dresden
Heidelberg||heidelberg|heidelberg
Bremen||bremen|bremen
Salzburg||salzburg|salzburg
Innsbruck||innsbruck|innsbruck
Pompeii|Pompeji|pompeij|pompeii
Palermo||palermo|palermo
Genova|Genoa|genova|genoa,genova
Bologna||bologna|bologna
San Remo|Sanremo|san remo,sanremo|san remo,sanremo
Portofino||portofino|portofino
Rimini||rimini|rimini
Mallorca|||
Avignon||avignon|avignon
Lyon||lyon|lyon
Bordeaux||bordeaux|bordeaux
Calais||calais|calais
Porto||porto|porto
Coimbra||coimbra|coimbra
Kingston Town||kingston town|kingston town
Montego Bay||montego bay|montego bay
Guantanamo||guantanamo|guantanamera,guantanamo
Durban||durban|durban
Perth||perth|perth
Adelaide||adelaide|adelaide
Christchurch||christchurch|christchurch
""")


def kaupungit():
    out = [r for r in kaupunki_rivit() if r[2] or r[3]]
    nahty = {r[0] for r in out}
    kylat = {"Kallio", "Töölö", "Punavuori", "Kruununhaka", "Sörnäinen", "Vallila", "Pasila", "Malmi", "Kontula", "Itäkeskus",
             "Hakaniemi", "Kaivopuisto", "Suomenlinna", "Hervanta", "Pispala", "Pyynikki", "Tikkurila", "Myyrmäki", "Leppävaara",
             "Tapiola", "Otaniemi", "Munkkiniemi", "Lauttasaari", "Vuosaari", "Herttoniemi", "Käpylä", "Kumpula", "Arabia",
             "Korso", "Hakunila", "Jakomäki", "Puistola", "Pihlajamäki", "Pitäjänmäki", "Espa", "Vuokatti", "Ivalo"}
    return out + [r for r in suomipaikat() if r[0] not in nahty and r[0] not in kylat]


# suomalaiset paikkakunnat: käsin tärkeimmät + Wikidatan kunnat ja yleisimmät kylät/kaupunginosat
SUOMI = """
Helsinki|Hesa,Stadi|helsinki,helsingi,hesa,stadi
Turku|Åbo|turku,turu
Tampere|Manse|tampere,manse,tamperelain
Rovaniemi|Roi|rovaniem
Oulu||oulu,oulun
Kuopio||kuopio
Pori||pori,porin,porilais
Vaasa||vaasa,vaasan
Lahti||lahti,lahde
Jyväskylä||jyväskyl
Joensuu||joensuu
Seinäjoki||seinäjo
Rauma||rauma,rauman
Kotka||kotka,kotkan
Kemi||kemi,kemin
Kemijärvi||kemijärv
Hämeenlinna||hämeenlinn
Savonlinna||savonlinn
Mikkeli||mikkel
Kajaani||kajaan
Kokkola||kokkola
Porvoo||porvoo,porvoon
Vantaa||vanta,vantaa
Espoo||espoo,espoon
Kauniainen||kauniais,kauniaine
Imatra||imatra
Lappeenranta||lappeenran
Kouvola||kouvol
Iisalmi||iisalm
Salo||salo,salon
Tornio||tornio
Sodankylä||sodankyl
Kittilä||kittil
Inari||inari,inarin
Ivalo||ivalo
Utsjoki||utsjo
Muonio||muonio
Enontekiö||enonteki
Kuusamo||kuusamo
Sotkamo||sotkamo
Vuokatti||vuokati,vuokatti
Kallio||kallio,kallion
Töölö||töölö,töölön
Punavuori||punavuor
Kruununhaka||kruununha
Sörnäinen||sörnäis,sörkk,sörkka
Vallila||vallila
Pasila||pasila
Malmi||malmi,malmin
Kontula||kontula
Itäkeskus|Itis|itäkeskuk,itis,itiksen
Hakaniemi||hakaniem
Kaivopuisto||kaivopuisto,kaivari
Suomenlinna|Viapori|suomenlinn,viapori
Hervanta||hervan,hervanta
Pispala||pispala
Pyynikki||pyyniki,pyynikki
Tikkurila||tikkuril
Myyrmäki||myyrmä
Leppävaara||leppävaara
Tapiola||tapiola
Otaniemi||otaniem
Munkkiniemi||munkkiniem
Lauttasaari||lauttasaar,lautsi
Vuosaari||vuosaar
Herttoniemi||herttoniem,hertsi
Käpylä||käpyl
Kumpula||kumpul
Arabia||arabianranta
Korso||korso,korson
Hakunila||hakunil
Jakomäki||jakomä
Puistola||puistola
Pihlajamäki||pihlajamä
Pitäjänmäki||pitskun
Espa|Esplanadi|espa,espan,esplanadi
"""


YLEISSANAT = {"Ii", "Simo", "Pello", "Aura", "Perho", "Sievi", "Lieto", "Rusko", "Multia", "Soini", "Kolari", "Isojoki", "Eura", "Vaala", "Sund", "Loppi", "Veteli", "Luoto", "Geta", "Lemi"}


def suomipaikat():
    rivit = P(SUOMI.replace("\n", "\n", 1))
    nahty = {r[0] for r in rivit}
    import biisinimet as b
    for x in b.nimiot("SELECT ?x ?fi WHERE { ?x wdt:P31 wd:Q856076 . %s }" % b.NIMIOT):
        n = x[0]
        if n in nahty or " " in n or n in YLEISSANAT:
            continue
        nahty.add(n)
        l = n.lower()
        vartalot = [l]
        for loppu, uusi in (("niemi", "niem"), ("järvi", "järv"), ("joki", "jo"), ("lahti", "lahde"), ("koski", "kos"),
                            ("mäki", "mäe"), ("saari", "saare"), ("ranta", "rann"), ("linna", "linn")):
            if l.endswith(loppu):
                vartalot.append(l[:-len(loppu)] + uusi)
        rivit.append((n, [], vartalot, []))
    return rivit


MAAT = """
Suomi|Finland|suomi,suome,suomen|finland,finnish
Italia|Italy|italia,italian|italy,italia
Ruotsi|Sweden|ruotsi,ruotsin|sweden,sverige
Yhdysvallat|USA,Amerikka,America,United States|amerikka,amerika,amerikan,ameriikka,ameriika,yhdysvallat|america,american,usa,u s a
Ranska|France|ranska,ranskan|france
Espanja|Spain,España|espanja,espanjan|spain,españa,espana
Englanti|England|englanti,englannin,englanni|england
Venäjä|Russia|venäjä,venäjän|russia,russian
Saksa|Germany|saksa,saksan|germany,deutschland
Japani|Japan|japani,japanin|japan
Kiina|China|kiina,kiinan|china
Afrikka|Africa|afrikka,afrikan,afrika|africa
Meksiko|Mexico,México|meksiko|mexico,méxico
Jamaika|Jamaica|jamaika|jamaica
Kuuba|Cuba|kuuba,kuuban|cuba
Kreikka|Greece|kreikka,kreikan|greece
Brasilia|Brazil,Brasil|brasilia,brasilian|brazil,brasil
Intia|India|intia,intian|india
Egypti|Egypt|egypti,egyptin|egypt
Norja|Norway|norja,norjan|norway,norge
Tanska|Denmark|tanska,tanskan|denmark,danmark
Viro|Estonia,Eesti|viro,viron,eesti|estonia
Irlanti|Ireland|irlanti,irlannin,irlanni|ireland
Skotlanti|Scotland|skotlanti,skotlanni|scotland
Kanada|Canada|kanada|canada
Australia|Australia|australia|australia
Israel||israel,israelin|israel
Argentiina|Argentina|argentiina|argentina
Puola|Poland|puola,puolan|poland
Islanti|Iceland|islanti,islannin,islanni|iceland
Sveitsi|Switzerland|sveitsi|switzerland
Itävalta|Austria|itävalta,itävallan|austria
Portugali|Portugal|portugali|portugal
Hollanti|Alankomaat,Holland,Netherlands|hollanti,hollannin,alankomaat|holland,netherlands
Belgia|Belgium|belgia|belgium
Turkki|Turkey|turkki,turkin|turkey
Vietnam||vietnam|vietnam
Thaimaa|Siam,Thailand|thaimaa,siam|thailand,siam
Korea||korea,korean|korea
Kolumbia|Colombia|kolumbia|colombia
Chile||chile|chile
Peru||peru|peru
Venezuela||venezuela|venezuela
Puerto Rico||puerto rico|puerto rico
Haiti||haiti|haiti
Tahiti||tahiti|tahiti
Iran|Persia|iran,persia|iran,persia
Irak|Iraq|irak|iraq
Afganistan|Afghanistan|afganistan|afghanistan
Libanon|Lebanon|libanon|lebanon
Syyria|Syria|syyria|syria
Palestiina|Palestine|palestiina|palestine
Marokko|Morocco|marokko,marokon|morocco
Algeria||algeria|algeria
Tunisia||tunisia|tunisia
Kenia|Kenya|kenia|kenya
Etiopia|Ethiopia|etiopia|ethiopia
Nigeria||nigeria|nigeria
Ghana||ghana|ghana
Sudan||sudan|sudan
Kongo|Congo|kongo|congo
Angola||angola|angola
Zimbabwe||zimbabwe|zimbabwe
Mosambik|Mozambique|mosambik|mozambique
Madagaskar|Madagascar|madagaskar|madagascar
Ukraina|Ukraine|ukraina|ukraine
Unkari|Hungary|unkari|hungary
Romania||romania|romania
Bulgaria||bulgaria|bulgaria
Jugoslavia|Yugoslavia|jugoslavia|yugoslavia
Kroatia|Croatia|kroatia|croatia
Serbia||serbia|serbia
Albania||albania|albania
Armenia||armenia|armenia
Georgia|||georgia
Latvia||latvia|latvia
Liettua|Lithuania|liettua,liettuan|lithuania
Luxemburg|Luxembourg|luxemburg|luxembourg
Monaco||monaco|monaco
Malta||malta|malta
Kypros|Cyprus|kypros,kyproksen|cyprus
Wales||wales|wales
Britannia|Iso-Britannia,Britain,UK|britanni|britain,british
Neuvostoliitto|Soviet Union,USSR|neuvostoliit|ussr
Nepal||nepal|nepal
Tiibet|Tibet|tiibet|tibet
Filippiinit|Philippines|filippiin|philippines
Indonesia||indonesia|indonesia
Mongolia||mongolia|mongolia
Jordania|Jordan|jordania|
Panama||panama|panama
Ecuador||ecuador|ecuador
Bolivia||bolivia|bolivia
Uruguay||uruguay|uruguay
Guatemala||guatemala|guatemala
Honduras||honduras|honduras
Nicaragua||nicaragua|nicaragua
El Salvador||el salvador|el salvador
Barbados||barbados|barbados
Bahama|Bahamas|bahama|bahamas
Trinidad||trinidad|trinidad
Senegal||senegal|senegal
Mali||mali|mali
Liberia||liberia|liberia
Somalia||somalia|somalia
Uganda||uganda|uganda
Ruanda|Rwanda|ruanda|rwanda
Namibia||namibia|namibia
Sambia|Zambia|sambia|zambia
Kamerun|Cameroon|kamerun|cameroon
Pakistan||pakistan|pakistan
Bangladesh||bangladesh|bangladesh
Jemen|Yemen|jemen|yemen
Kazakstan|Kazakhstan|kazakstan|kazakhstan
Uusi-Seelanti|New Zealand|uusi seelanti|new zealand
Etelä-Afrikka|South Africa|etelä afrikka,etelä afrikan|south africa
"""


def maat():
    return P(MAAT)


def naiset():
    return P("""
Maria|||maria
Jolene|||jolene
Anna|||anna
Annie|||annie,anni
Billie Jean||billie jean|billie jean
Sandra|||sandra
Roxanne|||roxanne
Angie|||angie
Michelle|||michelle
Lucy|||lucy
Mary|||mary
Laila|Layla||layla,laila
Delilah|||delilah
Rosanna|||rosanna
Gloria|||gloria
Diana|||diana
Valerie|||valerie
Caroline|Carolina||caroline,carolina
Susan|Susanna,Susie||susan,susanna,susanne,susie,suzie,suzanne,suzy
Barbara|Barbra||barbara,barbra
Carrie|||carrie
Sara|Sarah||sara,sarah
Eloise|||eloise
Elizabeth|Elisabet||elizabeth,elisabeth,elisabet,liz,lizzie
Ruby|||ruby
Lola|||lola
Nikita|||nikita
Laura|||laura
Julia|||julia
Juliet|||juliet
Jenny|Jennifer||jenny,jennifer
Jessica|Jessie||jessica,jessie,jesse
Linda|||linda
Lisa|||lisa,lise
Liisa||liisa,liisan|
Marleena||marleena,marleen|marlene,marleen
Kaisa||kaisa,kaisan|
Anne|||anne
Sofia|Sophie,Sofie||sofia,sophia,sophie,sofie
Emma|||emma
Emilia|Emily||emilia,emily,emilie
Elina||elina,elinan|
Helena|Helen||helena,helen
Leena||leena,leenan|
Marja|Marjaana||marja,marjaana
Tiina||tiina,tiinan|tina
Päivi||päivi|
Minna||minna,minnan|
Johanna|Joanna,Joanne||johanna,joanna,joanne,joann
Jane|||jane,janie
Jean|||jean,jeanie
Joan|||joan
Mandy|||mandy
Cecilia|Cecelia||cecilia,cecelia
Mona Lisa||mona lisa|mona lisa
Stella|||stella
Victoria|||victoria
Virginia|||virginia
Natalie|Natalia,Natasha||natalie,natalia,natasha,nathalie
Nancy|||nancy
Peggy|||peggy,peggie
Sally|||sally
Molly|||molly
Polly|||polly
Daisy|||daisy
Rosie|Rose,Rosa,Rosita||rosie,rosa,rosita,rosalita,rosalie
Rita|||rita
Denise|||denise
Donna|||donna
Dolores|||dolores
Ginger|||ginger
Grace|||grace
Heather|||heather
Holly|||holly
Kate|Katie,Katy||kate,katie,katy
Katrina|Katharina,Catherine,Katariina|katariina,katri|katrina,catherine,katherine,kathleen,kathy,cathy
Kristiina|Christine,Christina,Kristina|kristiina,kirsti,kirsi|christine,christina,kristina,kristine,chris
Kim|||kim
Lady Jane||lady jane|lady jane
Lorelei|||lorelei
Lucille|||lucille
Louise|Lulu||louise,lulu
Lana|||lana
Lydia|||lydia
Madeline|Madeleine||madeline,madeleine,madelaine
Maggie|Margaret||maggie,margaret,margie
Marianne|Mary Jane||marianne,marie,mary jane
Martha|||martha
Melissa|||melissa
Monica|Monika||monica,monika
Nina|||nina,niina
Niina||niina,niinan|
Olivia|||olivia
Pamela|Pam||pamela,pam
Patricia|||patricia,patty,patti
Paula|||paula
Rachel|||rachel
Rebecca|Rebekka|rebekka|rebecca,becky
Renee|||renee,renée
Rhiannon|||rhiannon
Ronda|Rhonda||rhonda
Sabrina|||sabrina
Samantha|||samantha
Sharon|||sharon,sherry
Sheila|||sheila,sheena
Shirley|||shirley
Stacy|||stacy,stacey
Suvi||suvi,suvin|
Satu||satu,satun|
Sanna||sanna,sannan|
Sari||sari,sarin|
Tarja||tarja|
Heidi||heidi,heidin|heidi
Hanna|Hannah|hanna,hannan|hannah,hanna
Mari||mari,marin|
Mirja||mirja,mirjam|miriam
Merja||merja|
Kirsi||kirsi|
Pirjo||pirjo,pirkko,pirjon|
Raija||raija|
Ritva||ritva|
Eeva|Eve,Eva|eeva,eevan|eve,eva,evie
Aino||aino,ainon|
Aurora||aurora,auroora|aurora
Helmi||helmi|
Iida||iida|ida
Jonna||jonna|
Jenni||jenni,jenny|
Veera|Vera|veera|vera
Venla||venla|
Kerttu||kerttu|
Vanessa|||vanessa
Veronica|Veronika||veronica,veronika
Wendy|||wendy
Yvonne|||yvonne
Zoe|||zoe,zoey
Alice|Alisa|alisa,alissa|alice,alison,allison,alicia
Amanda|||amanda
Amelie|Amelia||amelie,amélie,amelia
Amy|||amy
Angela|||angela,angel a
Annabel|||annabel,annabelle
April|||april
Audrey|||audrey
Beth|||beth,betty,bette,betsy
Bonnie|||bonnie
Brandy|||brandy
Candy|||candy
Cindy|Cynthia||cindy,cynthia
Claire|Clara||claire,clara,klara
Clementine|||clementine
Dana|||dana
Dani|Daniela||daniela,dani
Debora|Debbie||deborah,debora,debbie
Delia|||delia
Dinah|||dinah
Dolly|||dolly
Dorothy|||dorothy
Edith|||edith
Eileen|||eileen,aileen
Elaine|||elaine
Eleanor|||eleanor
Elsa|||elsa
Erika|||erika,erica
Esmeralda|||esmeralda
Felicia|||felicia
Fanny|||fanny
Frida|||frida
Gina|||gina
Grazia|||gracie
Hazel|||hazel
Irene|||irene,irena
Iris|||iris
Isabella|Isabel,Isobel||isabella,isabel,isobel,isabelle
Ivy|||ivy
Jackie|||jackie
Janet|Janis||janet,janis,janice
Josephine|Josie||josephine,josie,josefiina
Judy|Judith||judy,judith
June|||june
Karen|Carin,Karin||karen,karin
Kelly|||kelly
Kiki|||kiki
Lara|||lara
Leila||leila|leila
Lena|||lena
Leslie|||leslie,lesley
Lilli|Lily,Lilli|lilli,lili|lily,lili,lilly
Lorraine|||lorraine
Magdalena|Magdalene||magdalena,magdalene
Mathilda|Matilda||mathilda,matilda,mathilde
Maxine|||maxine
May|||maybellene,mae
Mercedes|||
Mia|||mia
Mildred|||mildred
Minnie|||minnie
Misty|||misty
Nadia|||nadia,nadja
Nicole|Nikki||nicole,nikki,niki
Norma|||norma
Ophelia|||ophelia
Penelope|Penny||penelope,penny
Peaches|||
Ramona|||ramona
Raquel|||raquel
Roberta|||roberta,bobbie
Rosemary|||rosemary
Roxy|||roxy
Ruth|||ruth
Sadie|||sadie
Selma|||selma
Scarlett|||scarlett
Sylvia|||sylvia,silvia
Tammy|||tammy
Teresa|Theresa|teresa|teresa,theresa,tereza
Trudy|||trudy
Ursula|||ursula
Wanda|||wanda
Winnie|||winnie
Yolanda|||yolanda
Ariana|||ariana
Bella|||bella
Cleo|Cleopatra||cleo,cleopatra
Carmen||carmen|carmen
Elvira|||elvira
Esther|||esther
Fatima|||fatima
Gypsy|||
Ingrid|||ingrid
Kyllikki||kyllikki,kyllik|
Siiri||siiri|
Sirpa||sirpa|
Taina||taina,tainan|
Jaana||jaana|
Riitta||riitta,ritu|
Irma||irma,irman|irma
Impi||impi|
""")


def miehet():
    return P("""
John|Johnny||john,johnny,johnnie
Ben|Benny||ben,benny,benji
Jude|||jude
Daniel|Danny||daniel,danny
David|Dave||david,dave,davy,davey
Michael|Mikael,Mike|mikael,mikko,mika,miika,mikon|michael,mike,mickey,micky
Jack|||jack
Billy|Bill,Billie||billy,bill,willy,willie,will i am
Bobby|Bob||bobby,bob
Jimmy|Jim,James||jimmy,jim,jimmie,james,jamie
Joe|Joey,Joseph|joosef,jooseppi|joe,joey,joseph
George|Georg,Yrjö||george,georgie,georgy
Frank|Frankie||frank,frankie,franky
Charlie|Charles||charlie,charles,charley
Tom|Tommy,Thomas|tommi,tomi,tuomas,tuomo|tom,tommy,thomas
Peter|Pete,Petteri|petteri,petri,pekka,pekan|peter,pete
Paul|Pauli,Paavo|paavo,pauli|paul
Sam|Sammy,Samuel|sami,samu,samuli|sam,sammy,samson
Harry|Henry,Henrik|harri,heikki,heikin|harry,henry,hank
Kalle|Carl,Karl|kalle,kallen|carl,karl
Matti||matti,matin,matille|matthew,matt,matty
Jussi|Juha|jussi,juha,juho,juhani,juhana,juhan|
Ville|Willy|ville,villen,viljami,vili|william
Antti|Andrew,Andy|antti,antin,antero|andy,andrew
Janne|Jani|janne,jani,jannen|
Pertti|Pera|pertti,pera,perttu|
Teemu||teemu|
Timo||timo,timon|
Erkki|Eric,Erik|erkki,eki,erkin,eero,eerik,erik|eric,erik
Pentti||pentti,pena|
Reijo|Reiska|reijo,reiska|
Seppo||seppo,sepon|
Kari||kari,karin|
Jorma||jorma|
Markku|Mark,Marko|markku,marko,markus|mark,marc,marcus
Simo|Simon||simon,simo
Jake|Jacob,Jaakko|jaakko,jaakob|jake,jacob
Alex|Alexander,Aleksi|aleksi,aleksanteri,aleks,santeri|alex,alexander,sasha
Arthur|Artturi|arttu,artturi|arthur
Oliver|Olli|olli,olavi|oliver,ollie
Leo|Leevi|leevi,leo|leo,levi
Antonio|Anthony,Tony|toni,tony|antonio,anthony,tony
Fernando||fernando|fernando
Elvis||elvis|elvis
Romeo||romeo|romeo
Victor|Viktor|viktor,vihtori,vihtor|victor,vincent
Vincent|||vincent
Adam|Aatami|aatami,aatu|adam
Abraham|||abraham
Aaron|||aaron
Alan|Allan|allan|alan,allan
Albert|||albert
Alfie|Alfred||alfie,alfred
Angus|||angus
Arnold|||arnold,arnie
Barry|||barry
Bart|||bart
Bernie|Bernard||bernie,bernard
Brian|Bryan||brian,bryan
Bruce|||bruce
Buddy|||
Caesar|Julius||caesar,julius,cesar
Calvin|||calvin
Chris|Christopher|risto,kristian,kristoffer|christopher,christian
Colin|||colin
Conrad|||conrad
Craig|||craig
Dan|||dan
Darren|||darren
Dean|||dean
Dennis|||dennis,denis
Dick|||dick
Don|Donald||donald
Doug|Douglas||doug,douglas
Duke|||
Dylan|||dylan
Earl|||earl
Eddie|Ed,Edward,Edvard||eddie,eddy,ed,edward
Elijah|||elijah
Ernie|Ernest|erno|ernie,ernest
Felix|||felix
Freddie|Fred,Frederick,Fredi|fredi|freddie,freddy,fred,frederick
Gabriel|||gabriel
Gary|||gary
Gerry|Gerald||gerry,jerry
Gilbert|||gilbert
Gordon|||gordon
Greg|Gregory||greg,gregory
Gus|||gus
Hans|||hans
Harold|||harold
Hector|||hector
Herbie|Herbert||herbie,herbert
Howard|||howard
Hugo|Hugh||hugo,hugh
Ian|||ian
Isaac|||isaac
Ivan|Iivana,Iivari|iivana,iivari,iivo|ivan
Jason|||jason
Jeff|Jeffrey||jeff,jeffrey,geoffrey
Jeremy|||jeremy,jeremiah
Jesse|||jesse
Jimbo|||
Jonathan|Joonatan|joonatan,joni,joonas|jonathan,jonas,jon,jonny
Jose|José,Josè||jose,josé
Juan|||juan
Julian|||julian
Keith|||keith
Kenneth|Kenny||kenny,kenneth
Kevin|||kevin
Kurt|||kurt
Larry|Lawrence|lauri,lasse|larry,lawrence
Lee|||lee
Lenny|Leonard||lenny,leonard
Lester|||lester
Louie|Louis,Luigi||louie,louis,luigi,lewis
Lucas|Luke,Luukas|luukas|luke,lucas
Luther|||luther
Manuel|||manuel
Mario|||mario
Martin|Martti|martti,martin|martin,marty
Max|||max
Maurice|||maurice
Mitch|||
Morris|||morris
Moses|Mooses|mooses|moses
Nathan|||nathan,nat
Neil|||neil
Nicholas|Nick,Niklas|niilo,niko|nick,nicholas,nicky
Noah|Nooa|nooa|noah
Norman|||norman
Oscar|Oskari,Oskar|oskari,osku|oscar,oskar
Otto||otto,oton|otto
Pablo|||pablo
Pat|Patrick||patrick,patrik,pat
Pedro|||pedro
Phil|Philip||phil,philip
Ralph|||ralph
Ray|Raymond|raimo,reino|raymond
Reuben|Ruben||reuben,ruben
Richard|Richie,Rick,Ricky,Riku|riku,riki,rikhard|richard,richie,rick,ricky
Robert|Robbie,Rob,Roberto|roope,roobert|robert,robbie,rob,roberto,robin
Rodney|||rodney
Roger|||roger
Ronnie|Ronald||ronnie,ronald,ron
Roy|||roy
Rudolf|Rudi,Rudolph|petteri punakuono|rudolph,rudy,rudi,rudolf
Rufus|||rufus
Sebastian|||sebastian
Sid|Sidney||sid,sidney
Stan|Stanley||stan,stanley
Steve|Steven,Stephen||steve,steven,stephen,stevie
Stuart|||stu,stuart
Ted|Teddy,Theo|teppo|ted,teddy,theodore,theo
Terry|||terry
Tim|Timothy||tim,timmy,timothy
Toby|||toby
Tyrone|||tyrone
Valentino|Valentine||valentino
Vladimir|||vladimir
Walter|Wally||walter,wally,walt
Wayne|||wayne
Carlos|||carlos
Diego|||diego
Miguel|||miguel
Amadeus|||amadeus
Figaro|||figaro
Aleksanteri|||
Aimo||aimo|
Arvo||arvo|
Esko||esko,eskon|
Hannu||hannu,hannes|hannes
Ilkka||ilkka,ilkan|
Ismo||ismo|
Jari||jari,jarin,jarkko|
Jukka||jukka,jukan|
Kimmo||kimmo|
Lauri||lauri,laurin,lasse|
Niilo||niilo|
Pasi||pasi,pasin|
Sakari||sakari,sakke|
Toivo||toivo,topi|
Urho||urho,urkki|
Vesa||vesa,vesku|
""")


def elaimet():
    return P("""
Koira|Dog|koira,hauva,hurtta,piski,rakki,koiranpentu|dog,dogs,puppy,hound,doggy
Kissa|Cat|kissa,kissan,kisu,misse,katti,kolli|cat,cats,kitty,kitten
Leijona|Lion|leijona,jalopeura|lion,lions
Tiikeri|Tiger|tiikeri|tiger,tigers
Hevonen|Horse|hevonen,hevose,hevos,heppa,ratsu,ori,konkari,polle,varsa|horse,horses,pony,stallion,mustang
Susi|Wolf|susi,suden,sude,hukka|wolf,wolves,werewolf
Karhu|Bear|karhu,nalle,otso,kontio|bear,bears
Lintu|Bird|lintu,linnu,lintune|bird,birds,birdie
Lammas|Sheep|lammas,lampaa,karitsa|sheep,lamb
Lehmä|Cow|lehmä,mullikka|cow,cows
Sika|Pig|sika,sian,possu|pig,pigs,piggy,swine
Käärme|Snake|käärme,kyy|snake,snakes,serpent,cobra,python,viper
Kala|Fish|kala,kalan|fish
Perhonen|Butterfly|perhonen,perhose,perhos|butterfly,butterflies
Kotka|Eagle|kotka,kotkan|eagle,eagles
Joutsen|Swan|joutsen|swan,swans
Kettu|Fox|kettu,ketun,repo|fox,foxy
Jänis|Rabbit,Pupu|jänis,jänöjussi,jäniks,pupu,puput,kani|rabbit,bunny,hare
Hiiri|Mouse|hiiri,hiire,hiirenloukku|mouse,mice
Apina|Monkey|apina,apinan|monkey,monkeys,ape,apes,chimp
Sammakko|Frog|sammakko,sammako|frog,frogs,toad
Norsu|Elephant|norsu,elefantti,elefanti|elephant,elephants
Krokotiili|Crocodile,Alligator|krokotiili,kroko|crocodile,alligator
Delfiini|Dolphin|delfiini|dolphin,dolphins
Valas|Whale|valas,valaan|whale,whales
Hai|Shark|haikala|shark,sharks
Kyyhky|Dove,Kyyhkynen|kyyhky,kyyhkyne,kyyhkys|dove,doves,pigeon,pigeons
Varis|Crow|varis,variks|crow,crows
Korppi|Raven|korppi,korpin,korpi0|raven
Pöllö|Owl|pöllö|owl,owls
Haukka|Hawk|haukka,haukan|hawk,hawks,falcon
Pääsky|Swallow|pääsky,pääskyne,pääskys|swallow,swallows
Satakieli|Nightingale|satakiel|nightingale
Käki|Cuckoo|käki,käke,käen|cuckoo
Kiuru|Lark|kiuru,leivonen,leivo|skylark,lark
Peippo||peippo,peipo|
Varpunen|Sparrow|varpunen,varpus,varpuse|sparrow,sparrows
Tikka|Woodpecker|tikka,tikan|woodpecker,woody woodpecker
Lokki|Seagull|lokki,lokin|seagull,seagulls
Kurki|Crane|kurki,kurje|
Hanhi|Goose|hanhi,hanhe|goose,geese
Ankka|Duck|ankka,ankan|duck,ducks,ducky
Kana|Chicken|kana,kanan,tipu|chicken,chick,hen
Kukko|Rooster|kukko,kukon|rooster,cockerel
Pingviini|Penguin|pingviini|penguin
Papukaija|Parrot|papukaija|parrot
Flamingo||flamingo|flamingo
Riikinkukko|Peacock|riikinkuk|peacock
Kondori|Condor|kondori|condor
Albatrossi|Albatross|albatross|albatross
Hirvi|Moose|hirvi,hirve|moose,elk
Poro|Reindeer|poro,poron|reindeer,caribou
Peura|Deer|peura,kauris|deer,stag,bambi
Gaselli|Gazelle|gaselli|gazelle
Kamelo|Kameli,Camel|kameli|camel,camels
Seepra|Zebra|seepra|zebra
Kirahvi|Giraffe|kirahvi|giraffe
Virtahepo|Hippo|virtahep|hippo,hippopotamus
Sarvikuono|Rhino|sarvikuono|rhino
Pantteri|Panther|pantteri|panther,panthers,leopard
Leopardi|Leopard|leopardi|leopard,leopards
Puuma|Puma,Cougar|puuma|puma,cougar
Gepardi|Cheetah|gepardi|cheetah
Ilves|Lynx|ilves,ilvek|lynx
Ahma|Wolverine|ahma|wolverine
Orava|Squirrel|orava,kurre|squirrel
Siili|Hedgehog|siili|hedgehog
Majava|Beaver|majava|beaver
Saukko|Otter|saukko,sauko|otter
Hylje|Seal|hylje,hylkee,norppa|seal,seals
Mursu|Walrus|mursu|walrus
Rotta|Rat|rotta,rotan,rotat|rat,rats
Lepakko|Bat|lepakko,lepako|bat,bats
Lisko|Lizard|lisko|lizard,gecko,iguana
Kilpikonna|Turtle|kilpikonn,konna|turtle,tortoise
Lohikäärme|Dragon|lohikäärme|dragon,dragons
Yksisarvinen|Unicorn|yksisarvi|unicorn
Dinosaurus|Dinosaur|dinosaur,dino|dinosaur,t rex
Aasi|Donkey|aasi,aasin|donkey,mule
Pukki|Goat,Vuohi|pukki,pukin,vuohi,vuohen,kili|goat,goats
Härkä|Bull,Ox|härkä,härän,sonni|bull,bulls,ox,buffalo
Mehiläinen|Bee|mehiläi|bee,bees,honeybee
Kärpänen|Fly|kärpä,kärpän|
Hämähäkki|Spider|hämähäk|spider,spiders
Muurahainen|Ant|muurahai|ant,ants
Hyttynen|Mosquito|hyttys,hyttyne,itikka|mosquito
Kimalainen|Bumblebee|kimalai|bumblebee
Ampiainen|Wasp|ampiai|wasp,hornet,yellowjacket
Sirkka|Cricket|sirkka,sirka|cricket,grasshopper
Toukka|Caterpillar|toukka|caterpillar,worm,worms
Skorpioni|Scorpion|skorpioni|scorpion,scorpions
Koppakuoriainen|Beetle|koppakuoria|beetle,beetles
Leppäkerttu|Ladybug|leppäkert|ladybug,ladybird
Sudenkorento|Dragonfly|sudenkorent|dragonfly
Rapu|Crab|rapu,ravun|crab,lobster
Mustekala|Octopus|mustekala|octopus
Hauki|Pike|hauki,hauen|
Lohi|Salmon|lohi,lohen|salmon
Ahven|Perch|ahven|
Silakka|Herring|silakka,silli,sillin|
Muikku|Vendace|muikku,muiku|
Pirana|Piranha|piraija|piranha
Gorilla||gorilla|gorilla,gorillaz,king kong
Koala||koala|koala
Panda||panda|panda,pandas
Kenguru|Kangaroo|kenguru|kangaroo
Laama|Llama|laama|llama
Pelikaani|Pelican|pelikaani|pelican
Kolibri|Hummingbird|kolibri|hummingbird
Fenix|Phoenix|feeniks|phoenix
""")


def varit():
    return P("""
Sininen|Blue,Sini|sininen,sinise,sinis,sini,siniset,sinist|blue,blues
Punainen|Red,Puna|punainen,punaise,punais,puna,punatukka,punahilkka|red
Musta|Black|musta,mustan,mustat,mustaa|black
Valkoinen|White,Valkea|valkoinen,valkoise,valkois,valkea,valko|white,blanc
Keltainen|Yellow,Kelta|keltainen,keltaise,keltais,kelta|yellow
Vihreä|Green,Vihree|vihreä,vihree,viher|green
Pinkki|Pink,Vaaleanpunainen|pinkki,pinkin,vaaleanpunai|pink
Kultainen|Gold,Kulta,Kullanvärinen|kultainen,kultaise,kultais,kulta|gold,golden
Hopea|Silver,Hopeinen|hopea,hopeinen,hopeise,hopeis|silver
Harmaa|Grey,Gray|harmaa,harmaan,harmaat|grey,gray
Ruskea|Brown|ruskea,ruskee,ruskei|brown
Oranssi|Orange|oranssi,oranssin|orange
Violetti|Purple,Lila,Liila,Purppura|violet,violetti,liila,lila,purppur|purple,violet,lilac
Turkoosi|Turquoise|turkoosi,turkoos|turquoise
Beige|Beesi|beige,beesi|beige
Scarlet|Helakanpunainen,Tulipunainen|tulipunai,helakanpunai|scarlet
Purppura|Purple|purppur|
Indigo||indigo|indigo
Magenta||magenta|magenta
Syaani|Cyan||cyan
Lime|||lime
Azur|Azzurro,Taivaansininen|taivaansini|azul,azzurro,azure
Bordeaux||bordeaux|maroon
Khaki|||khaki
Sateenkaari|Rainbow,Kirjava|sateenkaar,kirjava|rainbow
Kupari|Copper|kupari,kuparin|copper
Pronssi|Bronze|pronssi|bronze
Koralli|Coral,Korallinpunainen|koralli|coral
Smaragdi|Emerald,Smaragdinvihreä|smaragdi|emerald
Safiiri|Sapphire,Safiirinsininen|safiiri|sapphire
Rubiini|Ruby,Rubiininpunainen|rubiini|ruby
Laventeli|Lavender|laventeli|lavender
Meripihka|Amber|meripihka|amber
Kerma|Cream,Kermanvalkoinen|kerma|cream
Norsunluu|Ivory,Norsunluunvalkoinen|norsunluu|ivory
Neon|Neonvärinen|neon|neon
Fuksia|Fuchsia|fuksia|fuchsia
Viininpunainen|Burgundy|viininpunai|burgundy
Karmiininpunainen|Crimson,Karmiini|karmiini|crimson
""")


def ruoat():
    return P("""
Sokeri|Sugar|sokeri,sokerin|sugar
Kahvi|Coffee|kahvi,kahvia,kahvin,kahvila|coffee,café,cafe
Viini|Wine|viini,viinin,viiniä,punaviini,valkoviini|wine,vino
Viina|Booze,Kossu,Pontikka|viina,viinaa,viinan,pontikk,kossu,votka,vodka|booze,liquor,vodka
Olut|Kalja,Bisse,Beer|olut,oluen,olutta,kalja,bisse,kaljaa|beer,beers
Maito|Milk|maito,maidon,maitoa|milk
Mansikka|Strawberry|mansik|strawberry,strawberries
Banaani|Banana|banaani,banaanin|banana,bananas
Omena|Apple|omena,omenan,omenapuu|apple,apples
Sitruuna|Lemon|sitruuna,sitruunapuu|lemon,lemonade,limon
Appelsiini|Orange|appelsiini|oranges
Kirsikka|Cherry|kirsik|cherry,cherries
Persikka|Peach|persik|peach,peaches
Mango||mango|mango
Ananas|Pineapple|ananas|pineapple
Meloni|Melon,Vesimeloni|meloni|melon,watermelon
Kookos|Coconut|kookos|coconut,coconuts
Vadelma|Raspberry|vadelm|raspberry,raspberries
Mustikka|Blueberry|mustik|blueberry,blueberries
Puolukka|Lingonberry|puoluk|
Hilla|Lakka,Cloudberry|hilla,lakka|
Marja|Berry|marja,marjat,marjoja|berry,berries,blackberry
Päärynä|Pear|päärynä|pear
Viinirypäle|Grape,Rypäle|rypäle,viinirypäl|grape,grapes,grapevine
Persimoni|||
Suklaa|Chocolate|suklaa,suklaata|chocolate
Jäätelö|Ice cream,Jätski|jäätelö,jäätskibaari,jätski|ice cream,icecream
Karkki|Candy,Nami,Karamelli|karkki,karkit,karkin,karamell|candy,candies,lollipop,sweets,bonbon
Hunaja|Honey|hunaja|honey
Kakku|Cake|kakku,kakun,täytekakku|cake,cakes,cupcake
Piirakka|Pie|piirak|pie
Keksi|Cookie|keksit,keksejä|cookie,cookies,biscuit
Pulla|Bun|pulla,pullaa|
Leipä|Bread|leipä,leivän,leipää,leipi,ruisleip,näkkileip|bread
Voi|Butter|voileip|butter,buttercup,peanut butter
Juusto|Cheese|juusto|cheese
Makkara|Sausage|makkara,nakki,nakit,lenkki0|sausage,hot dog
Liha|Meat|liha,lihaa,lihapull|meat,meatball,beef
Kana|Chicken|kananmun|chicken
Muna|Egg,Kananmuna|muna,munat,munia,munakas|egg,eggs
Kala|Fish|kalakeit,silakka,silli|fish and chips,fish
Peruna|Potato,Pottu,Peruna|peruna,perunat,perunoita,pottu,potut|potato,potatoes
Porkkana|Carrot|porkkan|carrot
Tomaatti|Tomato|tomaatti,tomaatin|tomato,tomatoes
Sipuli|Onion|sipuli|onion,onions
Kurkku|Cucumber|kurkku,kurkun|cucumber,pickle
Kaali|Cabbage|kaali|cabbage
Pizza|Pitsa|pizza,pitsa|pizza
Hampurilainen|Burger,Hamburger|hampurilai,burgeri|hamburger,burger,cheeseburger
Spagetti|Spaghetti,Pasta,Makarooni|spagetti,makaron,makaroni,pasta|spaghetti,macaroni,pasta,lasagne
Keitto|Soup|keitto,keiton,soppa,sopan|soup
Puuro|Porridge|puuro|porridge
Suola|Salt|suola,suolaa|salt
Pippuri|Pepper|pippuri|pepper,peppers
Popcorn|Popkorn|popcorn,popkorn|popcorn
Tee|Tea|teetä,teehet|tea
Kaakao|Cocoa|kaakao|cocoa
Mehu|Juice|mehu,mehua|juice
Limonadi|Limsa,Soda,Cola|limu,limsa,limonadi,limpparia,kokis,cola|soda,cola,coca cola,lemonade
Samppanja|Champagne,Skumppa|samppanja,shampanja,skumppa|champagne
Viski|Whisky,Whiskey|viski,whiskey|whiskey,whisky,bourbon
Rommi|Rum|rommi,rommia|rum
Tequila|Tekila|tequila,tekila|tequila
Gin|Gini|gini,ginii|gin
Konjakki|Cognac|konjak|cognac,brandy
Siideri|Cider|siideri|cider
Lonkero|Long drink|lonkero|
Sahti||sahti|
Booli|Punch|booli|
Drinkki|Cocktail,Margarita,Martini|drinkki,cocktail|cocktail,margarita,martini,mojito,daiquiri,sangria
Vesi|Water|vesi,vettä,kivennäisvesi|water
Kaurapuuro|||
Salmiakki||salmiak|
Lakritsi|Liquorice|lakrits|licorice,liquorice
Tikkari|Lollipop|tikkari|lollipop
Purkka|Bubblegum|purkka,purukumi|bubblegum,bubble gum,chewing gum
Riisi|Rice|riisi,riisiä|rice
Sinappi|Mustard|sinappi,sinapin|mustard
Kerma|Cream|kerma,kermaa|cream
Vanilja|Vanilla|vanilja|vanilla
Kaneli|Cinnamon|kaneli|cinnamon
Salsa|||salsa
Sushi||sushi|sushi
Marmeladi|Jam,Hillo|hillo,marmeladi|jam,jelly,marmalade
Sieni|Mushroom|sieni,sieniä|mushroom,mushrooms
Lanttu|||
Nauris||nauris,nauriit|
Herne|Pea|herne,hernekeitto|peas
Pähkinä|Nut,Peanut|pähkin|peanut,peanuts,nuts
Paahtoleipä|Toast|paahtoleip|toast
Puding|Vanukas|vanukas|pudding
""")


def ammatit():
    return P("""
Kuningas|King|kuningas,kuninkaa,kunkku|king,kings
Kuningatar|Queen|kuningatar,kuningattare|queen,queens
Prinsessa|Princess|prinsessa|princess
Prinssi|Prince|prinssi|prince
Merimies|Sailor,Merenkulkija|merimies,merimiehe,jungmanni|sailor,sailors,seaman
Kapteeni|Captain|kapteeni,kippari|captain,skipper
Poliisi|Police,Cop|poliisi,kyttä,konstaapeli|police,policeman,cop,cops,officer
Lääkäri|Doctor,Tohtori|lääkäri,tohtori|doctor,doc,dr
Opettaja|Teacher|opettaja,opet,ope,maisteri|teacher,schoolteacher
Sotilas|Soldier|sotilas,sotilaa,sotamies,sotamiehe,soturi|soldier,soldiers,warrior
Kuljettaja|Driver,Kuski|kuljettaja,kuski,ajuri|driver,chauffeur,trucker
Postimies|Postman|postimies,postimiehe,postinkantaja|postman,mailman
Palomies|Fireman|palomies,palomiehe|fireman,firefighter
Lentäjä|Pilot|lentäjä,pilotti|pilot,aviator
Astronautti|Astronaut|astronaut,kosmonaut|astronaut,spaceman,cosmonaut,rocket man
Kalastaja|Fisherman|kalastaja,kalamies|fisherman,fishermen
Paimen|Shepherd,Cowboy|paimen,lehmipoika,cowboy|shepherd,cowboy,cowboys,cowgirl
Tanssija|Dancer,Tanssijatar|tanssija,tanssijatar,ballerina|dancer,dancers,ballerina
Laulaja|Singer|laulaja,laulajatar|singer
Soittaja|Muusikko,Musician|soittaja,pelimanni,muusikko,soittoniekka|musician,piano man,fiddler
Rumpali|Drummer|rumpali|drummer
Kitaristi|Guitarist|kitaristi|guitarist,guitar man
Taiteilija|Artist|taiteilija|artist
Maalari|Painter|maalari|painter
Runoilija|Poet|runoilija,runoniekka|poet
Kirjailija|Writer|kirjailija,kirjuri|writer,paperback writer,author
Näyttelijä|Actor|näyttelijä|actor,actress
Pelle|Clown,Klovni|pelle,klovni|clown,clowns,joker
Kokki|Chef,Cook|kokki,kokin|chef,cook
Leipuri|Baker|leipuri|baker
Suutari|Shoemaker|suutari|shoemaker,cobbler
Räätäli|Tailor|räätäli|tailor
Seppä|Blacksmith|seppä,sepän,seppo0|blacksmith
Puuseppä|Carpenter|puuseppä,nikkari|carpenter
Mylläri|Miller|mylläri|miller
Maanviljelijä|Farmer,Maajussi|talonpoika,isäntä,maajussi,viljelijä|farmer
Renki||renki,rengin|
Piika|Maid|piika,piian|maid
Tukkijätkä|Lumberjack,Jätkä,Uittomies|tukkijät,tukkilai,uittomies|lumberjack
Kaivosmies|Miner|kaivosmies,kaivosmiehe|miner
Nuohooja|Chimney sweeper|nuohooja,nuohooj|chimney
Sairaanhoitaja|Nurse,Hoitaja|hoitaja,sairaanhoitaja,sisar hento|nurse
Pappi|Priest|pappi,papin,pastori,rovasti|priest,preacher,pastor,reverend,vicar,father mckenzie
Munkki|Monk|munkki,munkin|monk
Nunna|Nun|nunna|nun
Tuomari|Judge|tuomari|judge
Asianajaja|Lawyer,Juristi|asianajaja,juristi|lawyer,lawyers,attorney
Pankkiiri|Banker|pankkiiri,pankinjohtaja|banker
Kauppias|Merchant,Myyjä|kauppias,kauppiaa,myyjä|salesman,merchant,shopkeeper
Tarjoilija|Waitress,Waiter|tarjoilija,tarjoilijatar|waitress,waiter
Baarimikko|Bartender|baarimikko|bartender,barman,barkeeper
Portsari|Doorman,Vahtimestari|portsari,vahtimestari,portieeri|doorman,bouncer
Parturi|Barber,Kampaaja|parturi,kampaaja|barber,hairdresser
Siivooja|Cleaner|siivooja|janitor,cleaner
Talonmies|Caretaker|talonmies,talonmiehe|
Puutarhuri|Gardener|puutarhuri|gardener
Metsästäjä|Hunter|metsästäjä|hunter,hunters
Etsivä|Detective,Salapoliisi|etsivä,salapoliisi|detective,private eye
Vakooja|Spy,Agentti|vakooja,agentti|spy,agent,secret agent
Sheriffi|Sheriff|sheriffi|sheriff,deputy,marshal
Rosvo|Outlaw,Varas,Bandit|rosvo,varas,varkaa,bandiitti|thief,bandit,outlaw,burglar,robber
Merirosvo|Pirate|merirosvo|pirate,pirates
Pyöveli|Executioner|pyöveli|executioner,hangman
Ritari|Knight|ritari|knight,knights
Vartija|Guard|vartija,vahti|guard,guardian
Noita|Witch|noita,noidan|witch
Velho|Wizard,Taikuri|velho,taikuri|wizard,magician
Orja|Slave|orja,orjan|slave
Keisari|Emperor|keisari|emperor,kaiser,tsar,czar
Keisarinna|Empress|keisarinna|empress
Kreivi|Count,Earl|kreivi,kreivin|count,earl
Kreivitär|Countess|kreivitär,kreivittär|countess
Herttua|Duke|herttua|duke,duchess
Lordi|Lord|lordi|lord
Ruhtinas|Prince|ruhtinas,ruhtinaa|
Paroni|Baron|paroni|baron
Presidentti|President|presidentti|president
Ministeri|Minister|ministeri|minister
Diktaattori|Dictator|diktaattori|dictator
Kenraali|General|kenraali|general
Luutnantti|Lieutenant|luutnantti|lieutenant
Kersantti|Sergeant|kersantti,kersantin|sergeant,sgt
Korpraali|Corporal|korpraali|corporal
Majuri|Major|majuri|major
Eversti|Colonel|eversti|colonel
Urheilija|Athlete|urheilija|athlete
Nyrkkeilijä|Boxer|nyrkkeilijä|boxer
Jääkiekkoilija|||
Insinööri|Engineer|insinööri|engineer
Professori|Professor|professori|professor
Sihteeri|Secretary|sihteeri|secretary
Stuertti|Lentoemäntä,Stewardess|lentoemäntä,stuertti|stewardess,hostess
Konduktööri|Conductor|konduktööri|conductor
Huora|Hooker,Stripper|huora|stripper,hooker
Gigolo||gigolo|gigolo
Matkamies|Kulkuri,Drifter|kulkuri,matkamies,maantiekiitäjä|drifter,hobo,wanderer
DJ|Deejay|dj,deejii|dj,deejay
""")


def automerkit():
    return P("""
Mersu|Mercedes,Mercedes-Benz|mersu,mersun,mersulla|mercedes,benz,mercedes benz
Cadillac|Caddy|cadillac,kadillak,kadilakki|cadillac,cadillacs,caddy
Ferrari||ferrari|ferrari,ferraris
Lada||lada,ladan,ladalla|lada
Volkswagen|Volkkari,Kupla|volkkari,volkswagen,kuplavolkkari|volkswagen
Volvo||volvo,volvon|volvo
Porsche|Porche|porsche,porsse|porsche
BMW|Bemari|bmw,bemari|bmw,beemer,bimmer
Toyota||toyota,toyotan|toyota
Ford|Fordi|ford,fordi,fordin|ford,t bird,thunderbird
Chevrolet|Chevy,Chevi|chevrolet,chevy,chevi,sevi|chevrolet,chevy,chevelle
Corvette||corvette|corvette
Mustang||mustang|mustang
Jaguar|Jagu|jaguar,jagu|jaguar
Datsun||datsun,datsu|datsun
Opel|Opeli|opel,opeli|opel
Saab|Saabi|saab,saabi|saab
Audi||audi|audi
Fiat||fiat,fiiat|fiat
Skoda|Škoda|skoda,škoda|skoda
Nissan||nissan|nissan
Honda||honda|honda
Mazda||mazda|mazda
Mitsubishi||mitsubishi|mitsubishi
Subaru||subaru|subaru
Renault||renault|renault
Peugeot||peugeot|peugeot
Citroen|Citroën|citroen,citroën|citroen,citroën
Kia||kia|
Hyundai||hyundai|hyundai
Tesla||tesla|tesla
Lamborghini|Lambo|lamborghini,lambo|lamborghini,lambo
Bugatti||bugatti|bugatti
Maserati||maserati|maserati
Bentley||bentley|bentley
Rolls-Royce|Rolls Royce|rolls royce|rolls royce
Buick||buick|buick
Pontiac||pontiac|pontiac,gto
Plymouth||plymouth|plymouth
Dodge||dodge|dodge
Chrysler||chrysler|chrysler
Jeep|Jeeppi|jeeppi,jiippi|jeep
Lincoln||lincoln|lincoln
Wartburg||wartburg|wartburg
Moskvitsh|Moskvich|moskvits,moskvitsh|moskvich
Volga||volga|volga
Trabant|Trabantti|trabant|trabant
Sisu||sisu auto|
Scania|Skania|scania,skania|scania
Land Rover|Range Rover|land rover|land rover,range rover
Mini|Mini Cooper||mini cooper
Alfa Romeo||alfa romeo|alfa romeo
Lexus||lexus|lexus
Hummer||hummer|hummer
Lotus||lotus auto|
Triumph|||
Studebaker|||studebaker
DeLorean|||delorean
""")


NUMEROT_FI = ["nolla", "yksi", "kaksi", "kolme", "neljä", "viisi", "kuusi", "seitsemän", "kahdeksan", "yhdeksän", "kymmenen",
              "yksitoista", "kaksitoista", "kolmetoista", "neljätoista", "viisitoista", "kuusitoista", "seitsemäntoista",
              "kahdeksantoista", "yhdeksäntoista", "kaksikymmentä"]
NUMEROT_EN = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
              "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty"]
MUUT_LUVUT = {30: ("kolmekymmentä", "thirty"), 40: ("neljäkymmentä", "forty"), 50: ("viisikymmentä", "fifty"),
              60: ("kuusikymmentä", "sixty"), 70: ("seitsemänkymmentä", "seventy"), 80: ("kahdeksankymmentä", "eighty"),
              90: ("yhdeksänkymmentä", "ninety"), 100: ("sata", "hundred"), 1000: ("tuhat", "thousand"),
              1000000: ("miljoona", "million"), 1000000000: ("miljardi", "billion")}
VARTALOT = {1: "yksi,yhden,yhtä,ykkö", 2: "kaksi,kahden,kahta,kakkos", 3: "kolme,kolmen,kolmos", 4: "neljä,neljän,neljäs0",
            5: "viisi,viiden,viittä,vitonen", 6: "kuusi0,kuuden", 7: "seitsemä,seiska", 8: "kahdeksa,kasi", 9: "yhdeksä,ysi",
            10: "kymmenen,kymppi", 100: "sata,sadan,sataa", 1000: "tuhat,tuhan,tuhansi", 1000000: "miljoon,miljoona"}
KARKI = [1, 7, 3, 2, 100, 99, 5, 4, 9, 1000, 10, 22, 17, 18, 16, 24, 6, 8, 12, 1000000, 13, 21, 50, 1999, 2000, 0, 11, 15, 19, 20]


def numerot(biisit):
    luvut = collections.Counter(int(w) for k in biisit for w in k.split() if w.isdecimal() and len(w) <= 10)
    tiedot = {}
    for i in list(range(21)) + list(MUUT_LUVUT) + list(luvut):
        fi = NUMEROT_FI[i] if i <= 20 else MUUT_LUVUT.get(i, ("", ""))[0]
        en = NUMEROT_EN[i] if i <= 20 else MUUT_LUVUT.get(i, ("", ""))[1]
        fiv = VARTALOT.get(i, fi).split(",") if (fi or i in VARTALOT) else []
        tiedot[i] = (str(i), [x for x in (fi, en) if x], fiv, [str(i)] + ([en] if en else []))
    jarj = KARKI + sorted((i for i in tiedot if i not in KARKI), key=lambda i: (-luvut[i], i))
    return [tiedot[i] for i in jarj if i in tiedot]


def kehonosat():
    return P("""
Sydän|Heart|sydän,sydäme,sydämi,sydämm|heart,hearts,heartbeat,heartache0
Silmä|Silmät,Eye,Eyes|silmä,silmi|eye,eyes
Käsi|Kädet,Hand|käsi,käden,kättä,kädet,kädessä,käsiä,kätönen|hand,hands
Huuli|Huulet,Lips|huuli,huule,huulet,huulil|lips,lip
Pää|Head|pää,pään,päätä,päässä,päähän|head
Jalka|Jalat,Leg,Foot|jalka,jalan,jalat,jalko,jaloi|leg,legs,foot,feet
Suu|Mouth|suu,suun,suuta,suulle|mouth
Hius|Hiukset,Hair,Tukka|hius,hiukse,hiuksi,tukka,tukan,kutri|hair
Selkä|Back|selkä,selän,selkään|backbone
Iho|Skin|iho,ihon,ihoa|skin
Sormi|Sormet,Finger|sormi,sorme,sormet,peukalo|finger,fingers,fingertips,thumb
Polvi|Knee|polvi,polve,polvil|knee,knees
Kaula|Neck|kaula,niska,niskan|neck
Poski|Cheek|poski,poske|cheek,cheeks
Nenä|Nose|nenä,nenän|nose
Korva|Ear|korva,korvan,korvat|ear,ears
Kieli|Tongue|kielellä0|tongue
Hammas|Teeth,Tooth|hammas,hampaa,hampai|tooth,teeth
Kasvot|Face,Naama|kasvot,kasvo,naama,naaman|face,faces
Rinta|Chest,Breast|rinta,rinna,rinnoi,povi,poven|chest,breast,breasts,bosom
Peppu|Perse,Pylly,Butt|perse,pylly,peppu,persee,takapuol,kankku|butt,booty,ass,bum,bottom0
Vatsa|Maha,Belly,Stomach|vatsa,maha,masu|belly,stomach
Lantio|Hips|lantio|hips,hip
Olkapää|Shoulder,Hartia|olkapä,olkapää,hartia|shoulder,shoulders
Kyynärpää|Elbow|kyynärpä|elbow,elbows
Varvas|Toe|varvas,varpaa,varpai|toe,toes
Kantapää|Heel|kantapä|heel,heels
Nilkka|Ankle|nilkka,nilka|ankle,ankles
Reisi|Thigh|reisi,reiden,reidet|thigh,thighs
Käsivarsi|Arm|käsivar|arm,arms
Nyrkki|Fist|nyrkki,nyrkin,nyrkit|fist,fists
Kämmen|Palm|kämmen,kämmene|palm
Kynsi|Nail|kynsi,kynnet,kynne|fingernail,fingernails,claw,claws
Napa|Navel|napa,navan|navel
Aivot|Aivo,Brain|aivot,aivo|brain,brains
Luu|Bone|luu,luut,luusto,luuranko|bone,bones,skeleton
Veri|Blood|veri,veren,verta,veressä|blood
Vartalo|Keho,Body|vartalo,keho,kehon,kroppa|body,bodies
Keuhkot|Lung|keuhko|lungs,lung
Suoni|Vein|suoni,suonet,suonissa|vein,veins
Kulmakarva|Eyebrow|kulmakarv,kulmakarva|eyebrow,eyebrows
Ripset|Ripsi,Eyelash|ripset,ripsi|eyelashes,eyelash
Parta|Beard|parta,parran,parrat|beard
Viikset|Moustache,Viiksi|viikset,viiksi|moustache,mustache
Leuka|Chin,Jaw|leuka,leuan|chin,jaw,jaws
Otsa|Forehead|otsa,otsan|forehead
Kurkku|Throat|kurkussa,kurkkuun|throat
Ääni|||
""")


def festaripaikat():
    r = [("Turku", ["Åbo"]), ("Seinäjoki", []), ("Pori", []), ("Joensuu", []), ("Helsinki", ["Hesa", "Stadi"]), ("Oulu", []),
         ("Tampere", ["Manse"]), ("Jyväskylä", []), ("Vaasa", []), ("Kuopio", []), ("Kaustinen", []), ("Savonlinna", []),
         ("Lahti", []), ("Rauma", []), ("Hämeenlinna", []), ("Rovaniemi", []), ("Kemi", []), ("Sodankylä", []),
         ("Kuhmo", []), ("Pietarsaari", ["Jakobstad"]), ("Kokkola", []), ("Kotka", []), ("Lappeenranta", []),
         ("Kouvola", []), ("Mikkeli", []), ("Espoo", []), ("Vantaa", []), ("Porvoo", []), ("Naantali", []), ("Nummijärvi", []),
         ("Kauhajoki", []), ("Alajärvi", []), ("Ylivieska", []), ("Kalajoki", []), ("Raahe", []), ("Iisalmi", []),
         ("Kajaani", []), ("Kuusamo", []), ("Hanko", ["Hangö"]), ("Raasepori", ["Raseborg", "Tammisaari", "Karjaa"]),
         ("Maarianhamina", ["Mariehamn"]), ("Forssa", []), ("Salo", []), ("Uusikaupunki", []), ("Loimaa", []), ("Somero", []),
         ("Sastamala", []), ("Nokia", []), ("Valkeakoski", []), ("Hyvinkää", []), ("Järvenpää", []), ("Kerava", []),
         ("Tuusula", []), ("Lohja", []), ("Nurmijärvi", []), ("Riihimäki", []), ("Heinola", []), ("Asikkala", ["Vääksy"]),
         ("Kangasniemi", []), ("Pieksämäki", []), ("Varkaus", []), ("Nurmes", []), ("Lieksa", []), ("Ilomantsi", []),
         ("Kitee", []), ("Imatra", []), ("Hamina", []), ("Loviisa", []), ("Ähtäri", []), ("Laukaa", []), ("Äänekoski", []),
         ("Keuruu", []), ("Saarijärvi", []), ("Viitasaari", []), ("Lapua", []), ("Kurikka", []), ("Teuva", []),
         ("Kristiinankaupunki", ["Kristinestad"]), ("Närpiö", ["Närpes"]), ("Korsholm", ["Mustasaari"]),
         ("Haapavesi", []), ("Kannus", []), ("Haukipudas", []), ("Ii", []), ("Tornio", []), ("Muonio", []), ("Kittilä", ["Levi"]),
         ("Inari", []), ("Kolari", ["Ylläs"]), ("Kemiönsaari", ["Kimito"]), ("Parainen", ["Pargas"]), ("Kaarina", []),
         ("Raisio", []), ("Ulvila", []), ("Kankaanpää", []), ("Ikaalinen", []), ("Ylöjärvi", []), ("Kangasala", []),
         ("Hollola", []), ("Sysmä", []), ("Puumala", []), ("Sulkava", []), ("Outokumpu", []), ("Sotkamo", ["Vuokatti"]),
         ("Suomussalmi", []), ("Pudasjärvi", []), ("Oulainen", []), ("Nivala", []), ("Haapajärvi", []), ("Orivesi", []),
         ("Virrat", []), ("Mänttä-Vilppula", ["Mänttä"]), ("Jämsä", ["Himos"]), ("Sipoo", []), ("Kirkkonummi", []),
         ("Vihti", ["Nummela"]), ("Karkkila", []), ("Mäntsälä", []), ("Orimattila", [])]
    return r


def viisukaupungit():
    s = """Helsinki;Tukholma:Stockholm;Kööpenhamina:Copenhagen;Malmö;Göteborg:Gothenburg;Oslo;Tallinna:Tallinn;Liverpool;Lissabon:Lisbon;
Torino:Turin;Rotterdam;Tel Aviv;Kiova:Kyiv,Kiev;Ateena:Athens;Moskova:Moscow;Belgrad:Belgrade;Baku;Wien:Vienna;Basel;
Lontoo:London;Dublin;Jerusalem;Riika:Riga;Istanbul;Düsseldorf;Rooma:Rome,Roma;Zagreb;Luxemburg:Luxembourg;Pariisi:Paris;
Amsterdam;Haag:The Hague,Den Haag;Brighton;Birmingham;Harrogate;Edinburgh;Millstreet;Bergen;München:Munich;Frankfurt;
Bryssel:Brussels;Madrid;Napoli:Naples;Hilversum;Cannes;Lugano;Lausanne"""
    out = []
    for x in s.replace("\n", "").split(";"):
        n, _, a = x.partition(":")
        out.append((n, a.split(",") if a else []))
    return out


def viisufinalistit():
    s = """Suomi:Finland;Ruotsi:Sweden;Ukraina:Ukraine;Italia:Italy;Norja:Norway;Sveitsi:Switzerland;Israel;Iso-Britannia:UK,Britannia,Englanti,United Kingdom;
Ranska:France;Saksa:Germany;Espanja:Spain;Itävalta:Austria;Kroatia:Croatia;Viro:Estonia;Liettua:Lithuania;Islanti:Iceland;Kreikka:Greece;
Kypros:Cyprus;Portugali:Portugal;Alankomaat:Hollanti,Netherlands,Holland;Belgia:Belgium;Puola:Poland;Armenia;Australia;Serbia;Moldova;Tanska:Denmark;
Bulgaria;Malta;Albania;Latvia;Luxemburg:Luxembourg;Slovenia;Tšekki:Czechia,Czech Republic,Tsekki;Irlanti:Ireland;Azerbaidžan:Azerbaijan,Azerbaidzan;Georgia;
Romania;San Marino;Venäjä:Russia"""
    out = []
    for x in s.replace("\n", "").split(";"):
        n, _, a = x.partition(":")
        out.append((n, a.split(",") if a else []))
    return out


KIELET = {  # en.wikipedian nimi -> (suomeksi, muut muodot); järjestys = keksittävyys
    "English": ("englanti", []), "Finnish": ("suomi", []), "Swedish": ("ruotsi", []), "French": ("ranska", []),
    "Italian": ("italia", []), "Spanish": ("espanja", []), "German": ("saksa", []), "Ukrainian": ("ukraina", []),
    "Norwegian": ("norja", []), "Estonian": ("viro", ["eesti"]), "Portuguese": ("portugali", []), "Hebrew": ("heprea", []),
    "Danish": ("tanska", []), "Icelandic": ("islanti", []), "Greek": ("kreikka", []), "Russian": ("venäjä", []),
    "Croatian": ("kroatia", []), "Serbian": ("serbia", []), "Dutch": ("hollanti", ["flaami", "Flemish"]), "Polish": ("puola", []),
    "Turkish": ("turkki", []), "Latvian": ("latvia", []), "Lithuanian": ("liettua", []), "Albanian": ("albania", []),
    "Armenian": ("armenia", []), "Arabic": ("arabia", []), "Romanian": ("romania", ["moldova"]), "Slovene": ("sloveeni", ["slovenia"]),
    "Latin": ("latina", []), "Japanese": ("japani", []), "Sámi": ("saame", ["pohjoissaame", "Sami", "Northern Sami"]),
    "Georgian": ("georgia", []), "Azerbaijani": ("azeri", ["azerbaidžani", "azerbaidžan"]), "Maltese": ("malta", []),
    "Irish": ("iiri", ["irlanti", "gaeli"]), "Hungarian": ("unkari", []), "Czech": ("tšekki", ["tsekki"]), "Slovak": ("slovakki", ["slovakia"]),
    "Bulgarian": ("bulgaria", []), "Macedonian": ("makedonia", []), "Bosnian": ("bosnia", []), "Montenegrin": ("montenegro", []),
    "Serbo-Croatian": ("serbokroatia", []), "Belarusian": ("valkovenäjä", ["valko-venäjä"]), "Catalan": ("katalaani", ["katalonia"]),
    "Luxembourgish": ("luxemburg", []), "Swahili": ("swahili", []), "Sanskrit": ("sanskrit", []), "Romani": ("romani", ["romanikieli"]),
    "Breton": ("bretoni", []), "Corsican": ("korsika", []), "Neapolitan": ("napoli", ["napolin murre"]), "Romansh": ("retoromaani", ["romanssi"]),
    "Udmurt": ("udmurtti", []), "Võro": ("võro", []), "Karelian": ("karjala", ["karjalan murre"]), "Crimean Tatar": ("krimintataari", ["tataari"]),
    "Abkhaz": ("abhaasi", []), "Aramaic": ("aramea", []), "Hawaiian": ("havaiji", []), "Tahitian": ("tahiti", []),
    "French Creole": ("kreoli", ["ranskankreoli", "creole"]), "Sranan Tongo": ("sranan", []), "Proto-Slavic": ("kantaslaavi", []),
    "Yankunytjatjara": ("yankunytjatjara", []), "Samogitian": ("samogiitti", []), "Ancient Greek": ("muinaiskreikka", []),
    "Northern Sámi": ("saame", []),
}
TEKOKIELI = ("keksitty kieli", ["siansaksa", "mielikuvituskieli", "tekokieli", "imaginary"])


def viisukielet():
    out = []
    for en, (fi, m) in KIELET.items():
        if en in ("Ancient Greek", "Northern Sámi", "Japanese"):
            continue
        out.append((fi, [en, fi + "n kieli"] + m))
    out.append(TEKOKIELI)
    return out


def hittikielet():
    jarj = ["englanti", "suomi", "espanja", "ruotsi", "korea", "ranska", "saksa", "italia", "japani", "portugali", "venäjä", "viro",
            "latina", "ukraina", "norja", "kiina", "arabia", "heprea", "tanska", "islanti", "zulu", "swahili", "romania", "hindi"]
    kaikki = {fi: [en] + m for en, (fi, m) in KIELET.items() if en not in ("Ancient Greek", "Northern Sámi", "Proto-Slavic")}
    kaikki.update({"korea": ["Korean"], "kiina": ["Chinese", "mandariini", "mandarin", "kantoninkiina"], "zulu": ["isiZulu"],
                   "hindi": ["Hindi"], "punjabi": ["Punjabi"], "tamili": ["Tamil"], "bengali": ["Bengali"], "urdu": ["Urdu"],
                   "persia": ["Persian", "farsi"], "thai": ["Thai"], "vietnam": ["Vietnamese"], "indonesia": ["Indonesian"],
                   "tagalog": ["Tagalog", "filipino"], "lingala": ["Lingala"], "wolof": ["Wolof"], "yoruba": ["Yoruba"],
                   "xhosa": ["Xhosa"], "amhara": ["Amharic"], "afrikaans": ["Afrikaans"], "kurdi": ["Kurdish"],
                   "jiddiš": ["Yiddish", "jiddish"], "galicia": ["Galician"], "baski": ["Basque"], "kymri": ["Welsh", "wales"],
                   "mongoli": ["Mongolian"], "nepali": ["Nepali"], "esperanto": ["Esperanto"], "jamaikan patois": ["patois", "patwa"],
                   "meänkieli": [], "murre": ["savon murre", "savo"]})
    kaikki.pop("murre")
    nimet = jarj + [x for x in kaikki if x not in jarj]
    return [(n, kaikki[n]) for n in nimet]


def artistimaat():
    d = json.load(open(os.path.join(os.path.dirname(HAK), "data", "kerays", "maat.json")))["listat"]["maat-artistit"]
    c = collections.Counter(t for r in d for t in r.get("t", []) if re.fullmatch(r"Q\d+", t))
    r = wd.sparql("SELECT ?x ?fi ?en WHERE { VALUES ?x { %s } OPTIONAL{?x rdfs:label ?fi FILTER(LANG(?fi)='fi')} "
                  "OPTIONAL{?x rdfs:label ?en FILTER(LANG(?en)='en')} }" % " ".join("wd:" + q for q in c))
    pois = {"Q495", "Q84", "Q1055", "Q216", "Q1757", "Q13360", "Q9679", "Q338988", "Q844930", "Q3817714", "Q11196", "Q42406",
            "Q6581823", "Q17765809", "Q53174509", "Q99281400", "Q120039352", "Q29520"}
    nimet = {"Q145": ("Iso-Britannia", ["Britannia", "UK", "United Kingdom", "Yhdistynyt kuningaskunta", "Great Britain"]),
             "Q30": ("Yhdysvallat", ["USA", "Amerikka", "United States", "America", "Jenkit"]),
             "Q884": ("Etelä-Korea", ["Korea", "South Korea"]), "Q423": ("Pohjois-Korea", ["North Korea"]),
             "Q148": ("Kiina", ["China"]), "Q55": ("Alankomaat", ["Hollanti", "Netherlands", "Holland"]),
             "Q27": ("Irlanti", ["Ireland"]), "Q974": ("Kongon demokraattinen tasavalta", ["Kongo", "DR Congo", "Congo"]),
             "Q971": ("Kongon tasavalta", ["Congo-Brazzaville"]), "Q1008": ("Norsunluurannikko", ["Ivory Coast", "Côte d'Ivoire"]),
             "Q23681": None, "Q34754": None}
    nykyiset = {}
    for x in r:
        q = x["x"].split("/")[-1]
        if q in pois or (q in nimet and nimet[q] is None) or not x.get("fi"):
            continue
        n, al = nimet.get(q) or (x["fi"], [x.get("en")])
        nykyiset[n] = (c[q], al)
    nykyiset["Englanti"] = (10 ** 6, ["England"])
    nykyiset["Skotlanti"] = (500, ["Scotland"])
    nykyiset.setdefault("Wales", (200, []))
    nykyiset.setdefault("Pohjois-Irlanti", (100, ["Northern Ireland"]))
    karki = ["Yhdysvallat", "Iso-Britannia", "Suomi", "Ruotsi", "Englanti", "Kanada", "Saksa", "Italia", "Ranska", "Norja", "Australia",
             "Espanja", "Irlanti", "Jamaika", "Etelä-Korea", "Japani", "Venäjä", "Tanska", "Viro", "Islanti", "Alankomaat", "Brasilia",
             "Kolumbia", "Kuuba", "Meksiko", "Puerto Rico", "Barbados", "Belgia", "Argentiina", "Puola", "Itävalta", "Kreikka",
             "Nigeria", "Etelä-Afrikka", "Ukraina", "Skotlanti", "Sveitsi", "Uusi-Seelanti", "Israel", "Kiina", "Intia", "Turkki"]
    loput = sorted((n for n in nykyiset if n not in karki), key=lambda n: -nykyiset[n][0])
    return [(n, nykyiset[n][1]) for n in karki + loput if n in nykyiset]


# ---------------------------------------------------------------- listat
NAYTA = "-v" in sys.argv
listat, kysymykset = {}, []


def kys(id_, teksti, rivit, p="lajit", vajaa=False):
    listat[id_] = rivit
    q = {"id": id_, "k": teksti, "l": id_, "p": p}
    if vajaa:
        q["vajaa"] = True
    kysymykset.append(q)
    print(id_, len(rivit), [r["n"] for r in rivit[:15]])
    json.dump({"aihe": "paikat", "lahteet": [
        "repon biisilistat (data/kerays/*.json, katalogi.json, data/biisivuodet.json)",
        "Wikidata SPARQL (maat, Suomen kunnat)",
        "en.wikipedia: List of languages / host cities / Eurovision Song Contest 2021-2026"],
        "listat": listat, "kysymykset": kysymykset}, open(ULOS, "w"), ensure_ascii=False, indent=0)


def sanakys(id_, teksti, sanat, **kw):
    kys(id_, teksti, rivita(sanat, nayta=NAYTA, **kw))


sanakys("paikat-biisi-kaupunki", "Nimeä kaupunki, joka mainitaan jonkin biisin nimessä", kaupungit(), mb=True)
sanakys("paikat-biisi-suomipaikka", "Nimeä suomalainen paikkakunta tai kaupunginosa, joka mainitaan jonkin biisin nimessä", suomipaikat(), mb=True)
sanakys("paikat-biisi-maa", "Nimeä maa, joka mainitaan jonkin biisin nimessä", maat(), mb=True)
sanakys("paikat-nainen", "Nimeä naisen etunimi, joka on jonkin biisin nimessä", naiset(), paate=NIMIPAATE)
sanakys("paikat-mies", "Nimeä miehen etunimi, joka on jonkin biisin nimessä", miehet(), paate=NIMIPAATE)
sanakys("paikat-elain", "Nimeä eläin, joka on jonkin biisin tai artistin nimessä", elaimet(), artistitkin=True)
sanakys("paikat-vari", "Nimeä väri, joka on jonkin biisin nimessä", varit(), karki=25)
sanakys("paikat-ruoka", "Nimeä ruoka tai juoma, joka on jonkin biisin nimessä", ruoat())
sanakys("paikat-ammatti", "Nimeä ammatti tai arvonimi, joka on jonkin biisin nimessä", ammatit())
sanakys("paikat-automerkki", "Nimeä automerkki, joka on jonkin biisin nimessä", automerkit(), karki=20, mb=True)
sanakys("paikat-numero", "Nimeä luku, joka on jonkin biisin nimessä", numerot(biisit))
sanakys("paikat-keho", "Nimeä kehonosa, joka on jonkin biisin nimessä", kehonosat())

kys("paikat-festaripaikka", "Nimeä suomalainen paikkakunta, jossa järjestetään musiikkifestivaali",
    jarjestys(festaripaikat()), p="tapahtumat")
kys("paikat-viisukaupunki", "Nimeä kaupunki, jossa on järjestetty Euroviisut", jarjestys(viisukaupungit()), p="tapahtumat")
kys("paikat-viisufinaali", "Nimeä maa, joka on ollut Euroviisujen finaalissa 2020-luvulla", jarjestys(viisufinalistit()), p="tapahtumat")
kys("paikat-viisukieli", "Nimeä kieli, jolla on laulettu Euroviisuissa", jarjestys(viisukielet()), p="tapahtumat")
kys("paikat-hittikieli", "Nimeä kieli, jolla on tehty hittibiisi", jarjestys(hittikielet()), p="lajit")
kys("paikat-artistimaa", "Nimeä maa, josta tulee tunnettu artisti tai yhtye", jarjestys(artistimaat()), p="lajit")
