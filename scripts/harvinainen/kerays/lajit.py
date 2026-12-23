"""Harvinaisimman keruu: musiikkityylit, tanssit, soittimet, äänityypit ja termit.

    python3 scripts/harvinainen/kerays/lajit.py

Tulos: scripts/harvinainen/data/kerays/lajit.json (ks. KERAYS.md).
Välitiedostot ja haetut wikisivut: valimuisti/lajit/.

MUSIIKKITYYLIT (lista lajit-tyylit)
  Ehdokkaat: en.wikipedian tyyliluetteloiden kohteet ja Wikidatan
  musiikkityylit (P31/P279* Q188451), joilla on suomenkielinen artikkeli tai
  vähintään 8 kieliversiota. Pois: sävellysmuodot ja termit (EXCL), yhtyeet,
  henkilöt, maiden musiikit ja maittaiset hiphop-skenet. Suosio: kärki käsin,
  muut kieliversioiden määrä (enintään 64 tai alle 200).
"""
import collections, json, os, re, sys, time, urllib.parse, urllib.request
from pathlib import Path

HAK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HAK))
import wd
from tarkista_kerays import nrm

TYO = HAK / "valimuisti" / "lajit"
ULOS = HAK / "data" / "kerays" / "lajit.json"

SIVUT = {
    "List_of_music_genres_and_styles": "List_of_music_genres_and_styles", "List_of_rock_genres": "List_of_rock_genres",
    "List_of_electronic_music_genres": "List_of_electronic_music_genres", "Heavy_metal_genres": "Heavy_metal_genres",
    "List_of_jazz_genres": "List_of_jazz_genres", "hiphop": "List_of_hip-hop_genres", "punk": "Punk_rock_subgenres",
    "dances": "List_of_dances", "List_of_ethnic_regional_and_folk_dances_by_origin": "List_of_ethnic,_regional,_and_folk_dances_by_origin",
    "List_of_DanceSport_dances": "List_of_DanceSport_dances", "Partner_dance": "Partner_dance", "Ballroom_dance": "Ballroom_dance",
    "Music_of_Latin_America": "Music_of_Latin_America", "Latin_music": "Latin_music",
    "List_of_classical_music_genres": "List_of_classical_music_genres", "List_of_folk_music_traditions": "List_of_folk_music_traditions",
    "List_of_woodwind_instruments": "List_of_woodwind_instruments", "Brass_instrument": "Brass_instrument",
    "List_of_percussion_instruments": "List_of_percussion_instruments", "Folk_instrument": "Folk_instrument", "Orchestra": "Orchestra",
    "Tempo": "Tempo", "List_of_national_instruments_(music)": "List_of_national_instruments_(music)",
    "List_of_Italian_musical_terms_used_in_English": "List_of_Italian_musical_terms_used_in_English",
}


def hae_sivut():
    TYO.mkdir(parents=True, exist_ok=True)
    for nimi, otsikko in SIVUT.items():
        p = TYO / f"lajit_wp_{nimi}.txt"
        if p.exists():
            continue
        u = f"https://en.wikipedia.org/w/index.php?title={urllib.parse.quote(otsikko)}&action=raw"
        for yritys in range(5):
            try:
                with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": wd.UA}), timeout=60) as r:
                    p.write_text(r.read().decode())
                break
            except Exception:
                time.sleep(30)
        else:
            raise SystemExit("sivun haku epäonnistui: " + otsikko)
        time.sleep(5)


# ---------------------------------------------------------------- apurit
def q_(u):
    return u.rsplit('/', 1)[1]


def raw(n): return (TYO / ("lajit_wp_%s.txt" % n)).read_text()
def bullets(n, stop=None):
    """(osio, linkin kohde, näyttönimi, syvyys, vanhemmat) luettelorivien ensimmäisistä linkeistä"""
    t=re.sub(r"<!--.*?-->","",raw(n),flags=re.S); t=re.sub(r"<ref[^>]*/>|<ref.*?</ref>","",t,flags=re.S)
    out=[]; sec=[]; stack=[]
    for line in t.split("\n"):
        h=re.match(r"^(=+)\s*(.*?)\s*=+\s*$",line)
        if h:
            lv=len(h.group(1)); sec=sec[:max(lv-2,0)]+[h.group(2)]; stack=[]
            if stop and re.search(stop,h.group(2)): break
            continue
        m=re.match(r"^\s*([*#]+)\s*(.*)",line)
        if not m: continue
        d=len(m.group(1)); l=re.search(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]",m.group(2))
        if not l: continue
        tg=l.group(1).split("#")[0].strip() if not l.group(1).startswith("#") else ""
        if tg.startswith(("File:","Category:",":")): continue
        nm=(l.group(2) or l.group(1)).strip().replace("'","’")
        stack=stack[:d-1]
        out.append(("/".join(sec),tg[:1].upper()+tg[1:],l.group(2) or l.group(1),d,list(stack), "#" in l.group(1)))
        stack.append(l.group(2) or l.group(1))
    return out


def details(ids, fname):
    ids=sorted(set(ids)); D={q:{"al":[],"p31":[],"p279":[]} for q in ids}
    for i in range(0,len(ids),300):
        v="VALUES ?x {%s}"%" ".join("wd:"+q for q in ids[i:i+300])
        for r in wd.sparql("""SELECT ?x ?fi ?en ?s ?art WHERE { %s ?x wikibase:sitelinks ?s.
 OPTIONAL{?x rdfs:label ?fi FILTER(lang(?fi)="fi")} OPTIONAL{?x rdfs:label ?en FILTER(lang(?en)="en")}
 OPTIONAL{?a schema:about ?x; schema:isPartOf <https://fi.wikipedia.org/>; schema:name ?art} }"""%v):
            d=D[q_(r["x"])]
            for k in ("fi","en","art"):
                if r.get(k): d[k]=r[k]
            d["s"]=int(r["s"])
        time.sleep(0.5)
        for r in wd.sparql("""SELECT ?x ?al ?l WHERE { %s ?x skos:altLabel ?al FILTER(lang(?al) IN ("fi","en")) BIND(lang(?al) AS ?l) }"""%v):
            D[q_(r["x"])]["al"].append([r["l"],r["al"]])
        time.sleep(0.5)
        for r in wd.sparql("SELECT ?x ?p ?y WHERE { %s VALUES ?p { wdt:P31 wdt:P279 } ?x ?p ?y }"%v):
            D[q_(r["x"])]["p31" if r["p"].endswith("P31") else "p279"].append(q_(r["y"]))
        time.sleep(0.5)
    json.dump(D,open(fname,"w")); print(fname,len(D))
    return D


# ---------------------------------------------------------------- käsin tehdyt valinnat
EXCL = """
sinfonia;Adhaan;Mantra;kehtolaulu;gaseeli;internet-ilmiö;Nō-teatteri;sonaatti;kantaatti;pianisti;oratorio;a cappella;Fuuga;laulaja-lauluntekijä;gamelan;polyfonia;alkusoitto;Beatbox;serenadi;Bel canto;motetti;Opera buffa;konsertto;Nokturno;burleski;kaksitoistasäveljärjestelmä;ruba'i;atonaalisuus;rāga;jodlaus;Concerto grosso;preludi;etydi;messu;Twist;British Invasion;Barkaroli;Dityrambi;soitinmusiikki;Virtuoosi;sinfoninen runo;Antifoni;rumpali;Toccata;laulumusiikki;Sarabande;lied;Zarzuela;Opera seria;Divertimento;Ars nova;ohjelmamusiikki;muuntelu;Fanfaari;loru;romanssi;intermezzo;improvisaatio (sävellykset);Monodia;minnelaulu;morin huur;pavane;koraali;gigue;Revyy;fantasia (sävellykset);Passacaglia;passio;Bourrée;Nashid;ars antiqua;organum;arioso;fandango (sävellykset);Rock Against Communism;Grand opéra;tunnusmusiikki;psalm;Ricercar;gaillarde;Kapriisi;Impromptu;työlaulu;Absoluuttinen musiikki;joulumusiikki;bagatelli;Opéra comique;multi-instrumentalisti;kosketinsoittaja;kitaristi;basisti;crossover;Canterburyn koulukunta;Incidental music;jingle;Tin Pan Alley;Kontakki;monodrama;stotra;anthem;Ranskalais-flaamilainen koulukunta;Yakshagana;äänitaide;Galantti tyyli;diskantti;Rondeau;jazzstandardi;battle;music hall;Kagura;Frottola;canticle;tropari;fauxbourdon;sotilasmusiikki;juomalaulu;Paiaani;Kecak;Ashiqs of Azerbaijan;Conductus;Funeral march;Balladiooppera;Sinfonia concertante;vokaliisi (harjoitteet);call and response;Ballata;Kuningashymni;taustamusiikki;Duma (runous);Selichot;zajal;piyyut;lhamo;responsorio;Tragédie lyrique;Balettiooppera;Canzona;Villanella;Quodlibet;Siciliana;Humoreski;Da capo aria;Aubade;Cabaletta;black metalin toinen aalto;blueskaava;Esperanto music;sega;pantomiimi;binaural beats;Tintinnabuli;canzonetta;seguidilla;epinikion;prehistoric music;jukebox musical;verismo;montea;orkesterimusiikki;Cantiga;Semi-opera;Ranskalainen alkusoitto;cantilena;jalkapallon kannatuslaulu;Italian opera;Estampie;Parody mass;pianokvintetto;pastissiooppera;kuorosinfonia;kamariooppera;Ranskalainen oopperamusiikki;Rock in Opposition;One-man band;äänirunous;elevator music;yukar;maksiisi;Länsimainen musiikki;Kassaatio;Threnody;karjankutsu;hymni;novelty;jōruri;bertsolaritza;maallinen musiikki;plainsong;Torah reading;Common practice period;pastoraali;parodiamusiikki;Sisustusmusiikki;voimaballadi;Dramma giocoso;käyttömusiikki;New German School;Vedic chant;ukrainalainen oppera;balladit (soitinmusiikki);Carol;air;Dumka;Furiant;Karakterikappale;kupletti;häämarssi;comédie-ballet;Schuhplattler;postludi;Venetian polychoral style;empfindsamkeit;Fescennine Verses;keening;perpetuum mobile;stasimon;comic opera;Progressive music;Lowercase;Ensalada;Intermedio;tombeau;taidelaulu;tuna;Irish rebel song;clausula;LGBT music;kruunajaishymni;sinfonietta;Passamezzo;Urkusinfonia;acclamatio;murder ballad;ikos;melologue;votive mass;women's music;German opera;zemirot;Zapateado;Neue Musik;tuotantomusiikki;musiikkikomedia;Korean revolutionary opera;show tune;eclecticism in music;Danger music;Madrigaalidraama;Perpetual canon;Part song;Glee;Arabesque;Requiem;baletti;Toimintabaletti;teatterimusiikki;Abendmusik;arietta;air de cour;field holler;caccia;vocalese;bandish;street cry;21st-century classical music;Palm Desert Scene;High modernism;Gymel;Trecento Madrigal;Crab canon;Italian overture;Mélodie;Coon song;Posse;Voluntary;Tambourin;berceuse;Canción;Glosa;Madrigale spirituale;Cyclic mass;Concert aria;Prolation canon;Lutheran chorale;Chorale cantata;Double variation;tornimusiikki;jouluaiheinen laulu;Weird SoundCloud;Time Lord rock;Mozambique;Criolla;Jewish;Shinto;Sikh;Hindu;Neopagan;Rastafarian;Zoroastrian;Taoist;Buddhist;Motorik;Chromatic fantasia;Table canon;Oboe quartet;Moment form;musiikkiteatteri;Chorale concerto;Chorale monody;Chorale motet;Cibell;karvalakkiooppera;kunniamarssi;Traditional blues verses;Music criolla;Drug use in music;Bedroom production;Washington, D.C.;FM synthesis;Sequencer music;Ballroom;Geisslerlied;Fantasia;Sequence;Lament;Sonata;Echo;Étude;Program symphony;Theme and variations;Contradanse;Subgenres of alternative metal;Derivatives of black metal;Derivatives of Christian metal;Derivatives of death metal;Derivatives of doom metal;Derivatives of folk metal;Derivatives of grindcore;Subgenres of metalcore;Derivatives of progressive metal;Derivatives of thrash metal;Independent music;Percussion;traditional music;Disco edits;Stomp;Independent music;Música popular;Adult album alternative;Beautiful music;New musick;urbaani nykymusiikki;Christian punk rock;Lauda;tappa;mubarak;Wagnerian rock;Sapphic pop;Internet rap;Cyclic mass;Regional Mexican;Cringe pop;Muwaššaḥ;Novelty piano
"""

# vanha nimi -> uusi nimi (yhdistetään)
REN = {"popmusiikki":"pop","metallimusiikki":"metalli","heavy metal":"metalli","länsimainen taidemusiikki":"klassinen musiikki",
 "iskelmämusiikki":"iskelmä","räppäys":"rap","punk rock":"punk","elektroninen tanssimusiikki":"EDM","kuubalainen rumba":"kuubalainen rumba",
 "nykyaikainen R&B":"R&B","kansallissosialistinen black metal":"NSBM","Afro pop":"afropop","vaihtoehtorock":"vaihtoehtorock",
 "Kristillinen musiikki":"kristillinen musiikki","dreampop":"dream pop","Grime":"grime","Trap":"trap","2 Tone":"2 Tone",
 "nu-gaze":"shoegaze","shoegazing":"shoegaze","noise":"noise","Folkpunk":"folk punk","voimapop":"power pop","purukumipop":"bubblegum pop",
 "beatmusiikki":"beat","elektroninen rock":"elektroninen rock","indiemusiikki":"indie","rautalankamusiikki":"rautalanka",
 "pelimannimusiikki":"pelimannimusiikki","Surf pop":"surf pop","Nazi punk":"natsipunk"}
# suosio: suomalaisen pelaajan mieleen tulevuus
S = """rock 1000;pop 980;metalli 960;rap 950;jazz 900;iskelmä 880;punk 860;klassinen musiikki 850;blues 800;tekno 780;hip hop 0;
country 760;reggae 750;disko 700;humppa 690;soul 650;tango 640;house 620;funk 600;hard rock 590;kansanmusiikki 580;death metal 560;
black metal 550;heavy metal 0;ooppera 540;trance 530;grunge 520;gospel 500;rock and roll 490;punk 860;K-pop 470;dubstep 460;
suomirock 450;suomirap 440;suomipop 430;indie 420;R&B 410;power metal 400;folk metal 390;thrash metal 380;elektroninen musiikki 370;
drum and bass 360;ska 350;emo 340;trap 330;swing 320;salsa 310;samba 300;valssi 290;jenkka 280;polkka 270;nu metal 260;
indie rock 255;pop punk 250;hardcore punk 245;progressiivinen rock 240;hardstyle 235;eurodance 230;synthpop 225;ambient 220;
progressiivinen metalli 215;flamenco 210;reggaeton 205;rhythm and blues 200;bluegrass 195;J-pop 190;dance 0;lastenmusiikki 185;
hevi 0;rockabilly 180;sinfoninen metalli 178;melodinen death metal 175;hardbass 170;psykedeelinen rock 165;pop rock 160;
glam rock 155;metalcore 150;goottimetalli 145;doom metal 140;rautalanka 135;bebop 132;bossa nova 130;eurobeat 120;italodisko 118;
garage rock 115;psytrance 112;post-punk 110;kantri 0;folk rock 108;soft rock 106;uusi aalto 104;gangsta rap 102;marssimusiikki 100;
joululaulu 40;musikaali 95;grindcore 92;deathcore 90;stoner rock 88;britpop 0;brittipop 86;industrial metal 85;post-rock 80;
drill 78;phonk 76;lo-fi 74;synthwave 72;EDM 130;glam metal 70;viikinkimetalli 68;speed metal 66;alternative metal 60;
vaihtoehtorock 100;manserock 90;suomalainen tango 60;schlager 65;tanssimusiikki 60;cha-cha-cha 70;merengue 70;bachata 75;
cumbia 55;dancehall 70;afrobeat 60;trip hop 62;breakbeat 55;jungle 50;big beat 40;chiptune 45;acid jazz 45;fuusiojazz 50;
free jazz 55;cool jazz 50;Dixieland 55;ragtime 60;boogie woogie 55;doo-wop 45;motown 0;krautrock 30;shoegaze 50;noise 35"""
SUOSIO = {a.rsplit(" ",1)[0].strip(): int(a.rsplit(" ",1)[1]) for a in S.replace("\n","").split(";") if a.strip()}
ALIAS = {"rock":["rokki","rockmusiikki"],"pop":["popmusiikki","poppi"],"metalli":["metal","hevi","heavy","heavy metal","heavymetalli","metallimusiikki","hevimetalli"],
 "rap":["hiphop","hip hop","hip-hop","räppi","räp","rapmusiikki","hip hop -musiikki","hiphopmusiikki"],"punk":["punk rock","punkrock","punkki","punkmusiikki"],
 "klassinen musiikki":["klassinen","taidemusiikki","länsimainen taidemusiikki"],"iskelmä":["iskelmämusiikki","iskelmät"],"jazz":["jatsi","jazzmusiikki"],
 "blues":["bluesmusiikki"],"tekno":["techno","teknomusiikki"],"country":["kantri","countrymusiikki","country and western","country & western"],
 "disko":["disco","diskomusiikki"],"kansanmusiikki":["folk","folkmusiikki"],"rock and roll":["rock'n'roll","rock n roll","rocknroll","rokkenrolli"],
 "drum and bass":["dnb","drum n bass","drum'n'bass","drum & bass","d&b"],"R&B":["rnb","r'n'b","contemporary r&b"],"rhythm and blues":["rhythm & blues","rythm and blues"],
 "K-pop":["kpop","korealainen pop"],"J-pop":["jpop"],"elektroninen musiikki":["elektroninen","elektro","konemusiikki","elektroninen musa"],
 "EDM":["electronic dance music","elektroninen tanssimusiikki"],"dubstep":["dub step"],"indie":["indiemusiikki"],"emo":["emorock"],
 "progressiivinen rock":["progerock","proge","progressive rock","prog rock"],"progressiivinen metalli":["progemetalli","prog metal","progressive metal"],
 "sinfoninen metalli":["symphonic metal","sinfoniametalli"],"goottimetalli":["gothic metal","goottimetal"],"melodinen death metal":["melodeath","melodic death metal"],
 "viikinkimetalli":["viking metal"],"brittipop":["britpop","brit pop"],"lo-fi":["lofi"],"italodisko":["italo disco","italodisco"],"shoegaze":["shoegazing"],
 "bebop":["bop","be-bop"],"fuusiojazz":["jazz fusion","fusion","fuusio"],"jazz rock":["jazzrock","jazz-rock"],"uusi aalto":["new wave"],"vaihtoehtorock":["alternative rock","alt rock"],
 "rautalanka":["rautalankamusiikki","rautalankarock"],"lastenmusiikki":["lastenlaulut","lastenlaulu"],"suomirap":["suomiräp","suomihiphop","suomalainen rap","suomi rap","suomiräppi"],
 "suomirock":["suomi rock","suomalainen rock"],"suomipop":["suomi pop","suomalainen pop"],"chill-out":["chill","chillout"],"hardcore":["hc"],"gospel":["gospelmusiikki"],
 "joiku":["joikaaminen"],"pop punk":["poppunk"],"humppa":["humppamusiikki"],"reggae":["rege"],"ska":["skamusiikki"],"swing":["svengi"]}
LISAA = {"indie":["rock","pop"],"suomirock":[],"suomirap":["hiphop"],"suomipop":["pop"],"polkka":["folk"],"schlager":["pop"],"foksi":[],"pelimannimusiikki":["folk"],
 "kuoromusiikki":["klassinen"],"hip house":["elektro","hiphop"],"bigband-jazz":["jazz"],"stoner metal":["metal","rock"],"post-hardcore":["rock","punk"]}
ALIAS["foksi"]=["foxtrot","fox","hidas foksi"]; ALIAS["polkka"]=["polka"]; ALIAS["bigband-jazz"]=["big band","bigband"]; ALIAS["schlager"]=["slaager"]
ROCK = ["punk","grunge","rock and roll","rockabilly","psychobilly","brittipop","uusi aalto","emo","screamo","shoegaze","madchester","britti-invaasio","hardcore punk","post-punk","rautalanka","suomirock","manserock","jytä","protopunk","oi!","riot grrrl","deathrock","neue deutsche härte"]
METAL = ["metalli","metalcore","deathcore","grindcore","djent","goregrind","deathgrind","pornogrind","blackgaze","DSBM","death ’n’ roll","mathcore","Neue Deutsche Härte","sotametalli","oopperametalli","unblack metal","NSBM","death-doom","stoner metal"]
JAZZ_EI = ["skiffle","boogie woogie","quiet storm","shibuya-kei","british dance band","livetronica","marabi","ragtime","jump blues","electro swing"]

EI_ROCK = ["rocksteady","synthpop","trip hop","Big beat","electroclash","R&B"]
EI_ELEKTRO = ["R&B","rhythm and blues","post-rock","industrial metal","shoegaze","space rock","uusi aalto","New Romantic","kokeellinen musiikki","neo soul","alternative R&B","City pop","New jack swing","vaihtoehtoinen hip hop","Krautrock","Neue Deutsche Härte","elektroninen rock","Sophisti-pop","Dancerock","Electronicore","mumble rap","Cloud rap","emo rap","Neue Deutsche Welle","Disco polo","Afrobeats","Freestyle","Nintendocore","industrial rock","dancepunk"]
EI_LATIN = ["reggae","ska","flamenco","Dub","dancehall","ska punk","rocksteady","Raggamuffin","Roots reggae","2 Tone","mento","socamusiikki","calypso","Andalusi classical","Spanish jazz","Spanish rock","Flamenco rock","Flamenco jazz","New Mexico music","New Mexico","Chutney","Chutney soca","Chutney parang","Pichakaree","Baithak Gana","Vigilante rap","Reggae fusion","Reggae rock","Lovers rock","Ragga jungle","Cuplé","Fandangos","Toná","new flamenco","Habanera_"]
EI_TYYLI = ["jazzkitara","jazzlyriikka","laulu","instrumental","traditional","Regional","Mele","drone_"]

REN.update({"Boogie-Woogie":"boogie woogie","Bebop":"bebop","Samba":"samba","Masurkka":"masurkka"})
EI_HIPHOP = ["hardcore punk","neo soul","New jack swing"]
EI_PUNK = ["goottimetalli","goottirock","neofolk"]
EI_TYYLI += ["goottimetalli_","virsi","merimieslaulu","joululaulu","madrigaali","Madrigal","Afroamerikkalainen musiikki","Eratikore","Reductionism","Soundscape"]

ALIAS_POIS = {"taide","art","art music_","formal","formal music","legitimate","legitimate music","serious","serious music","cultivated","cultivated music","canonic","canonic music","western art","jas","jaz","jass","kansan","western folk","traditional","roots of hip-hop","mcing","spitting","flowing","rhyming","emceeing","taide music","kansan music"}


# ---------------------------------------------------------------- vaiheet

def v_genret():
    """Wikidatan musiikkityylit."""
    def q(k):
        r=wd.sparql(k); time.sleep(1.5); return r
    g=q("""SELECT ?x ?fi ?en ?s ?art WHERE { ?x wdt:P31/wdt:P279* wd:Q188451; wikibase:sitelinks ?s.
     OPTIONAL{?x rdfs:label ?fi FILTER(lang(?fi)="fi")} OPTIONAL{?x rdfs:label ?en FILTER(lang(?en)="en")}
     OPTIONAL{?a schema:about ?x; schema:isPartOf <https://fi.wikipedia.org/>; schema:name ?art} }""")
    print(len(g))
    al=q("""SELECT ?x ?al WHERE { ?x wdt:P31/wdt:P279* wd:Q188451; skos:altLabel ?al FILTER(lang(?al) IN ("fi","en")) }""")
    print(len(al))
    rel=q("""SELECT ?x ?p ?y WHERE { ?x wdt:P31/wdt:P279* wd:Q188451. VALUES ?p { wdt:P279 wdt:P31 } ?x ?p ?y }""")
    print(len(rel))
    ew=q("""SELECT ?x ?en WHERE { ?x wdt:P31/wdt:P279* wd:Q188451. ?a schema:about ?x; schema:isPartOf <https://en.wikipedia.org/>; schema:name ?en }""")
    print(len(ew))
    json.dump({"g":g,"al":al,"rel":rel,"ew":ew},open("lajit_wd.json","w"))



def v_otsikot():
    """Wikisivujen linkit -> Wikidata-kohteet."""
    titles=set()
    for n in ['List_of_music_genres_and_styles','List_of_rock_genres','List_of_electronic_music_genres','Heavy_metal_genres','List_of_jazz_genres','hiphop','punk','dances','List_of_ethnic_regional_and_folk_dances_by_origin','List_of_DanceSport_dances','Partner_dance','Ballroom_dance','Music_of_Latin_America','Latin_music','List_of_classical_music_genres','List_of_folk_music_traditions',
              'List_of_woodwind_instruments','Brass_instrument','List_of_percussion_instruments','Folk_instrument','Orchestra','Tempo']:
        t=re.sub(r"<!--.*?-->","",raw(n),flags=re.S)
        for m in re.finditer(r"\[\[([^\]|\[{}<>\n]+)(?:\||\]\])",t):
            x=m.group(1).split("#")[0].strip()
            if x and ":" not in x: titles.add(x[:1].upper()+x[1:])
    print(len(titles))
    titles=sorted(titles); res={}
    for i in range(0,len(titles),200):
        v=" ".join("<https://en.wikipedia.org/wiki/%s>"%urllib.parse.quote(o.replace(" ","_"),safe="(),'!-.:;@$*") for o in titles[i:i+200])
        for x in wd.sparql("SELECT ?a ?x WHERE { VALUES ?a {%s} ?a schema:about ?x }"%v):
            t=urllib.parse.unquote(x["a"].rsplit("/wiki/",1)[1]).replace("_"," ")
            res[t]={"q":x["x"].rsplit("/",1)[1],"to":t}
        time.sleep(0.5)
    json.dump(res,open("lajit_titles.json","w")); print("resolved",len(res))
    json.dump([t for t in titles if t not in res],open("lajit_unres.json","w"))


def v_tiedot():
    """Kohteiden nimet ja luokat."""
    T=json.load(open("lajit_titles.json")); W=json.load(open("lajit_wd.json"))
    genre={q_(r["x"]) for r in W["g"] if int(r["s"])>=8 or r.get("art")}
    D=details({v["q"] for v in T.values()}|genre,"lajit_det.json")



def v_ehdokkaat():
    """Tyyliehdokkaat ja niiden alalajitagit."""
    def q_(u): return u.rsplit('/',1)[1]
    T=json.load(open("lajit_titles.json")); D=json.load(open("lajit_det.json")); W=json.load(open("lajit_wd.json"))
    ew={r["en"]:q_(r["x"]) for r in W["ew"]}
    for r in W["ew"]:
        x=r["en"]
        if x not in T: T[x]={"q":q_(r["x"])}
    def clean(x): return re.sub(r"\s*\(.*?\)\s*$","",x).strip()

    C={}  # avain -> ehdokas
    def add(key,q,disp,tags):
        c=C.setdefault(key,{"q":q,"disp":set(),"tags":set()})
        c["tags"]|=tags
        if disp: c["disp"].add(disp)
    def tagit(page,sec,parents,name):
        t=set(); p=" ".join(parents).lower()+" "; s=sec.lower(); n=name.lower()
        if page=="rock" or s.startswith("popular/rock"): t.add("rock")
        if page=="punk" and not sec.startswith("Derived"): t|={"rock","punk"}
        if page=="el" or "electronic" in s: t.add("elektro")
        if page=="jazz" or "/jazz" in s: t.add("jazz")
        if (page=="hiphop" and not sec.startswith("Derived")) or "hip-hop" in s or "hip hop" in s: t.add("hiphop")
        if "latin" in s: t.add("latin")
        if "/pop" in s: t.add("pop")
        if "/blues" in s: t.add("blues")
        if "/country" in s: t.add("country")
        if "folk" in s: t.add("folk")
        if "classical" in s or page=="cl": t.add("klassinen")
        if "metal" in p: t|={"metal","rock"}
        if "punk" in p: t|={"punk"}
        return t
    # pääluettelo ja alasivut
    pages={"List_of_music_genres_and_styles":"main","List_of_rock_genres":"rock","List_of_electronic_music_genres":"el","hiphop":"hiphop","punk":"punk","List_of_classical_music_genres":"cl"}
    for f,p in pages.items():
        for sec,tg,disp,d,par,anch in bullets(f):
            if sec.startswith(("See also","Bibliography")) or "See also" in sec: continue
            disp=clean(disp)
            q=T.get(tg,{}).get("q") if tg and not anch else None
            add(q or "n:"+disp.lower(), q, disp, tagit(p,sec,par,disp)); C[q or "n:"+disp.lower()].setdefault("src",set()).add((p,sec.split("/")[0]))
    # jazz-taulukko ja metallisivu: kaikki linkit ja otsikot
    for f,p,tg_ in [("List_of_jazz_genres","jazz",{"jazz"}),("Heavy_metal_genres","metal",{"metal","rock"})]:
        t=re.sub(r"<!--.*?-->","",raw(f),flags=re.S); t=re.sub(r"<ref[^>]*/>|<ref.*?</ref>","",t,flags=re.S)
        if p=="jazz": found=re.findall(r"^[|!]\s*'*\[\[([^\]|]+)(?:\|([^\]]+))?\]\]",t,re.M)
        else: found=re.findall(r"\{\{(?:[Mm]ain|[Ss]ee also|[Ff]urther)\|([^}|]+)()",t)+re.findall(r"^===?=?\s*\[\[([^\]|]+)(?:\|([^\]]+))?\]\]",t,re.M)
        for a,b in found:
            a=a.split("#")[0]
            if not a or ":" in a: continue
            q=T.get(a[:1].upper()+a[1:],{}).get("q")
            if q: add(q,q,clean(b or a),tg_); C[q].setdefault("src",set()).add((p,""))
        if p=="metal":
            for h in re.findall(r"^===+\s*([^=\[{]+?)\s*===+",t,re.M):
                if re.search(r"metal|core|grind|doom|djent|gaze",h,re.I): add("n:"+h.lower(),None,h,tg_); C["n:"+h.lower()].setdefault("src",set()).add((p,""))
    # Wikidatan tyylit
    for r in W["g"]:
        q=q_(r["x"])
        if (int(r["s"])>=8 or r.get("art")) and q in D: add(q,q,None,set()); C[q].setdefault("src",set()).add(("wd",""))

    GEN={"Q188451"}
    # luokat, jotka ovat itse musiikkityylejä
    for q,d in D.items():
        if "Q188451" in d["p31"]: GEN.add(q)
    # P279-ketjut tagien päättelyyn
    def anc(q,n=4):
        out=set(); fr=[q]
        for i in range(n):
            nx=[]
            for x in fr:
                for y in D.get(x,{}).get("p279",[])+ (D.get(x,{}).get("p31",[]) if i==0 else []):
                    if y not in out: out.add(y); nx.append(y)
            fr=nx
        return out
    ROOT={"Q11399":"rock","Q38848":"metal","Q9778":"elektro","Q851213":"elektro","Q8341":"jazz","Q11401":"hiphop","Q37073":"pop","Q9759":"blues","Q18345375":"latin","Q727781":"latin","Q3071":"punk","Q83440":"country"}
    BAD={"Q215380","Q5","Q862597","Q75054287","Q107487333","Q105543609","Q207628","Q482994","Q7366","Q134556","Q223393","Q6256","Q3624078","Q1549591","Q5741069","Q105756498","Q56816954","Q41710","Q35127","Q589183","Q98645843","Q41298","Q11032","Q18127","Q163740","Q34379","Q110295396","Q1254773","Q11639","Q107357104","Q19659292","Q11862829"}
    out=[]
    for k,c in C.items():
        q=c["q"]; d=D.get(q,{}) if q else {}
        par=set(d.get("p31",[]))|set(d.get("p279",[]))
        listed=any(s[0]!="wd" for s in c["src"])
        regional=all(s==("main","Regional") or s[0]=="wd" for s in c["src"])
        isg=bool(par&GEN)
        if par&BAD and "Q188451" not in par: continue
        if q and (regional or not listed) and not isg: continue
        for a in anc(q) if q else []:
            if a in ROOT: c["tags"].add(ROOT[a])
        if "metal" in c["tags"]: c["tags"].add("rock")
        nimet=[d.get("fi"),d.get("art"),d.get("en")]+sorted(c["disp"])
        nimet=[x for x in nimet if x]
        if not nimet: continue
        if any(re.match(r"(?i)^(music (of|in|from)|list of)\b",x) for x in [d.get("en") or nimet[-1]]): continue
        out.append({"k":k,"q":q,"fi":d.get("fi") or d.get("art"),"art":d.get("art"),"en":d.get("en"),"disp":sorted(c["disp"]),
                    "al":d.get("al",[]),"s":d.get("s",0),"t":sorted(c["tags"]),"g":isg,"par":sorted(par)})
    json.dump(out,open("lajit_cand.json","w"))
    print(len(out), collections.Counter(t for o in out for t in o["t"]))


def v_karsinta():
    """Muodot, termit ja maaskenet pois."""
    o=json.load(open("lajit_cand.json"))
    ex={x.strip().lower() for x in EXCL.replace("\n",";").split(";") if x.strip()}
    KEEPHIP={"suomalainen rap"}
    out=[];n=0
    for r in o:
        names=[x for x in [r["fi"],r["en"],*r["disp"]] if x]
        main=r["fi"] or (r["disp"][0] if r["disp"] else r["en"])
        if main.lower() in ex or (r["en"] or "").lower() in ex: n+=1; continue
        if re.search(r"(?i)hip[- ]?hop",main) and re.match(r"^[A-ZÅÄÖ]",main) and re.match(r"(?i)(arabic|asian|european|middle|new zealand|new jersey|new york|philadelphia|detroit|omaha|minneapolis|northwest|port|cape|south|bosnian|sri|american|midwest|brasília|saudi|asian american|[\w-]+(an|ese|ish|ch|i|ic|ek|k)) hip",main) and main not in ("Chicano hip-hop","Latin hip-hop","Jewish hip-hop","Celtic hip-hop","Classic hip-hop","Instrumental hip-hop"): n+=1; continue
        if re.search(r"(?i)^(ruotsalainen hiphop|kanadalainen hip hop|afrikkalainen hip hop|hip-hop galsen|gh hip-hop)$",main) and not main.startswith("Afrik"): n+=1; continue
        if re.search(r"(?i)folk music$|traditional music$|classical music$",main) and not re.match(r"(?i)(andalus|persian|indian|hindustani|western|ottoman)",main) and not r["fi"]: n+=1; continue
        out.append(r)
    print(n,len(out))
    json.dump(out,open("lajit_c2.json","w"))


def v_nimet():
    """Näyttönimet ja aliakset."""
    o=json.load(open("lajit_c2.json"))
    def nimi(r):
        n=r["fi"]
        if n and n==r["en"] and r["disp"]: pass
        if not n: n=(r["disp"][0] if r["disp"] else r["en"])
        if not r["fi"] and r["en"] and (len(n)<len(r["en"])-6 and nrm(n) not in nrm(r["en"])): n=r["en"]
        n=re.sub(r"\s*\((?!R).*?\)\s*$","",n)
        n=re.sub(r"(?i)\s+music$","",n) if n[:1].islower() and not re.match(r"(?i)^(sacred|light|space|western|new mexico|beach|bass|rave|world|independent|nerd|women|doujin|dōjin|sheet)\b",n) else n
        return n.strip()
    rows={}
    for r in o:
        n=nimi(r)
        if not nrm(n): continue
        al=set(x for x in [r["en"],r["art"],*r["disp"],*[a for l,a in r["al"]]] if x)
        k=nrm(n)
        e=rows.setdefault(k,{"n":n,"a":set(),"s":0,"t":set()})
        e["a"]|=al; e["s"]=max(e["s"],r["s"] or 4); e["t"]|=set(r["t"])
    json.dump([{**e,"a":sorted(e["a"]),"t":sorted(e["t"])} for e in rows.values()],open("lajit_rows.json","w"))
    print(len(rows))


def v_suosio():
    """Suomenkieliset nimet, suosio ja tagit."""
    rows={nrm(r["n"]):{"n":r["n"],"a":set(r["a"]),"s":r["s"],"t":set(r["t"])} for r in json.load(open("lajit_rows.json"))}
    def merge(old,new):
        k,nk=nrm(old),nrm(new)
        if k not in rows: return
        e=rows.pop(k); 
        if nk not in rows: rows[nk]={"n":new,"a":set(),"s":0,"t":set()}
        t=rows[nk]; t["n"]=new; t["a"]|=e["a"]|{e["n"]}; t["s"]=max(t["s"],e["s"]); t["t"]|=e["t"]
    for o,n in REN.items(): merge(o,n)
    merge("hip hop","rap"); merge("hip-hop","rap"); merge("hip hop music","rap"); merge("disco","disko"); merge("new wave","uusi aalto")
    for n,t in LISAA.items():
        rows.setdefault(nrm(n),{"n":n,"a":set(),"s":30,"t":set(t)})
    for n,al in ALIAS.items():
        e=rows.get(nrm(n))
        if not e: print("alias ilman riviä",n); continue
        for a in al:
            if nrm(a)!=nrm(n) and nrm(a) in rows: merge(rows[nrm(a)]["n"],n); e=rows[nrm(n)]
            e["a"].add(a)
    for n,s in SUOSIO.items():
        if not s: continue
        e=rows.get(nrm(n))
        if e: e["s"]=s*1.0
        else: print("suosio ilman riviä",n)
    out=[]
    names=set(rows)
    ovl={k for k,v in SUOSIO.items() if v}
    for k,e in rows.items():
        n=e["n"]
        if n not in ovl and e["s"]<200: e["s"]=min(e["s"],64)  # käsin järjestämättömät kärjen alle
        for x in list(e["a"]):
            m=re.sub(r"(?i)(\s+music|[- ]?musiikki)$","",x)
            if m!=x and len(m)>2: e["a"].add(m)
        for x in [n,*list(e["a"])]:
            w=x.split()
            if len(w)==2 and len(x)<22 and w[1].lower() in ("metal","rock","pop","core","metalli","punk","house","jazz","hop","trance","step","wave"): e["a"].add("".join(w))
            if re.search(r"(?i) metal$",x): e["a"].add(x+"li")
            if re.search(r"(?i) metalli$",x): e["a"].add(x[:-2])
        al=[];seen={k}
        for a in sorted(e["a"]):
            ka=nrm(a)
            if a.lower() in ALIAS_POIS or not ka or ka in seen or (ka in names) or len(a)>45: continue
            seen.add(ka); al.append(a)
        t=set(e["t"]); ln=n.lower()
        if re.search(r"rock",ln) or n in ROCK or ln in ROCK: t.add("rock")
        if re.search(r"metal",ln) or n in METAL: t|={"metal","rock"}
        if re.search(r"jazz|bop",ln): t.add("jazz")
        if ln in JAZZ_EI: t.discard("jazz")
        if re.search(r"house|techno|tekno|trance|dubstep|electro|step\b",ln): t.add("elektro")
        if n in ("rock","pop","rap","metalli","jazz"): t-={n}
        if n in ("rock","pop","jazz","blues","country","klassinen musiikki","iskelmä","rap","tekno","reggae","soul","kansanmusiikki","elektroninen musiikki","disko","funk","gospel","humppa","tango"): t={x for x in t if x=="folk"}
        if n=="punk": t={"rock"}
        if n=="metalli": t={"rock"}
        if n in ("metalli",): t=set()
        if n in EI_TYYLI: continue
        if n in EI_ROCK: t-={"rock","metal"}
        if n in EI_ELEKTRO: t.discard("elektro")
        if n in EI_HIPHOP: t.discard("hiphop")
        if n in EI_PUNK: t.discard("punk")
        if n in EI_LATIN: t.discard("latin")
        if n in ("tango","humppa"): pass
        if n=="tango": t.add("latin")
        row={"n":n,"s":round(e["s"] or 4,1)}
        if al: row["a"]=al
        if t: row["t"]=sorted(t)
        out.append(row)
    out.sort(key=lambda r:-r["s"])
    json.dump(out,open("lajit_tyylit.json","w"),ensure_ascii=False)
    print(len(out))


def v_tanssihaku():
    """Tanssikohteet."""
    def ids(k): 
        r=wd.sparql(k); time.sleep(1); return {q_(x["x"]) for x in r}
    dn=ids("SELECT ?x WHERE { { ?x wdt:P31/wdt:P279* wd:Q11639 } UNION { ?x wdt:P279+ wd:Q11639 } UNION { ?x wdt:P31/wdt:P279* wd:Q107357104 } ?x wikibase:sitelinks ?s FILTER(?s>=2) }")
    print("dance",len(dn))
    json.dump(sorted(dn),open("lajit_dance_ids.json","w"))


def v_soitinhaku():
    """Tanssien tiedot ja soittimet."""
    def ids(k): 
        r=wd.sparql(k); time.sleep(1); return {q_(x["x"]) for x in r}
    dn=set(json.load(open("lajit_dance_ids.json")))
    T=json.load(open("lajit_titles.json"))
    def pageq(n):
        t=re.sub(r"<!--.*?-->","",raw(n),flags=re.S)
        return t
    listed={}
    for f in ["dances","List_of_ethnic_regional_and_folk_dances_by_origin"]:
        for sec,tg,disp,d,par,anch in bullets(f):
            if re.search("See also|Reference|External",sec): continue
            q=T.get(tg,{}).get("q")
            if q and not anch: listed[q]=disp
    t=raw("List_of_DanceSport_dances")
    ds=set()
    for m in re.finditer(r"\[\[([^\]|#]+)",t):
        q=T.get(m.group(1).strip()[:1].upper()+m.group(1).strip()[1:],{}).get("q")
        if q: ds.add(q)
    details(dn|set(listed)|ds,"lajit_det_dance.json")
    json.dump(listed,open("lajit_listed_dance.json","w"))
    I={}
    for key,q in [("vaski","Q180744"),("puu","Q181247"),("elektroninen","Q1327500"),("sahko","Q105738"),("kansan","Q13135638")]:
        I[key]=sorted(ids("SELECT DISTINCT ?x WHERE { { ?x wdt:P279+ wd:%s } UNION { ?x wdt:P31/wdt:P279* wd:%s } ?x wikibase:sitelinks ?s FILTER(?s>=1) }"%(q,q)))
        print(key,len(I[key]))
    I["voice"]=sorted(ids("SELECT DISTINCT ?x WHERE { { ?x wdt:P31/wdt:P279* wd:Q1063547 } UNION { ?x wdt:P279+ wd:Q1063547 } }"))
    I["tempo"]=sorted(ids("SELECT DISTINCT ?x WHERE { ?x wdt:P31/wdt:P279* wd:Q189962 }"))
    print(len(I["voice"]),len(I["tempo"]))
    details(set().union(*I.values()),"lajit_det_inst.json")
    json.dump(I,open("lajit_inst_ids.json","w"))


def v_kansansoittimet():
    """Kansallissoittimet."""
    def tit(n):
        t=re.sub(r"<!--.*?-->|<ref[^>]*/>|<ref.*?</ref>","",raw(n),flags=re.S)
        return t
    t=tit("List_of_national_instruments_(music)")
    titles=set()
    for block in t.split("\n|-"):
        for m in re.finditer(r"\[\[([^\]|#\[{}]+)(?:\||\]\])",block):
            x=m.group(1).strip()
            if x and ":" not in x: titles.add(x[:1].upper()+x[1:])
    titles=sorted(titles); res={}
    for i in range(0,len(titles),200):
        v=" ".join("<https://en.wikipedia.org/wiki/%s>"%urllib.parse.quote(o.replace(" ","_"),safe="(),'!-.:;@$*") for o in titles[i:i+200])
        for x in wd.sparql("SELECT ?a ?x WHERE { VALUES ?a {%s} ?a schema:about ?x }"%v):
            res[urllib.parse.unquote(x["a"].rsplit("/wiki/",1)[1]).replace("_"," ")]=q_(x["x"])
        time.sleep(1)
    # vain soittimet
    v=" ".join("wd:"+q for q in res.values())
    soit={q_(r["x"]) for r in wd.sparql("SELECT DISTINCT ?x WHERE { VALUES ?x {%s} { ?x wdt:P279+ wd:Q34379 } UNION { ?x wdt:P31/wdt:P279* wd:Q34379 } UNION { ?x wdt:P31/wdt:P279* wd:Q110295396 } }"%v)}
    json.dump(sorted(soit),open("lajit_nat_ids.json","w")); D=details(soit,"lajit_det_nat.json")



def v_tanssiluokat():
    """Tanssiluokkien nimet."""
    D=json.load(open("lajit_det_dance.json"))
    c=collections.Counter(x for d in D.values() for x in set(d["p31"]+d["p279"]))
    ids=[q for q,n in c.most_common(300)]
    lab={}
    for r in wd.sparql('SELECT ?x ?l WHERE { VALUES ?x {%s} ?x rdfs:label ?l FILTER(lang(?l)="en") }'%" ".join("wd:"+q for q in ids)): lab[r["x"].rsplit('/',1)[1]]=r["l"]
    json.dump(lab,open("lajit_dlab.json","w"))



def v_tanssit():
    """Tanssirivit."""
    D=json.load(open("lajit_det_dance.json")); lab=json.load(open("lajit_dlab.json")); listed=json.load(open("lajit_listed_dance.json")); T=json.load(open("lajit_titles.json"))
    dcls={q for q,l in lab.items() if re.search(r"(?i)dance|plyaska|\boro\b|horo|khorovod|\bhora\b|\bkolo\b|\bpas\b|swing|tango|salsa|flamenco|waltz|polka|\bpalo\b|jota|fandango|cumbia|lambada|merengue|samba|theyyam|quadrille|bon odori|nihon|odori|zapateo|diablada|polska|theyyam",l) and not re.search(r"(?i)music|troupe|competition|production|sports|theat",l)}
    EI={x.strip().lower() for x in """toinen maailmansota;olympialaiset;Massachusetts Institute of Technology;Fred Astaire;PDF;koreografia;taitoluistelu;Gangnam Style;cowboy;striptease;tempo;cheerleading;Klezmer;tanssiurheilu;Kalinka;kilpatanssi;tankotanssi;jäätanssi;Juhannussalko;Hännystakki;kansantanssi;juhla-asu;tanssiteatteri;naamioteatteri;Nō-teatteri;Ilmakitara;Y.M.C.A.;La Bamba;Danza de los Voladores;sylitanssi;Balettiooppera;Trikkaus;World DanceSport Federation;stage diving;headbanging;table dance;bargirl;tanssiteatteri;Arthur Murray;World Dance Council;Royal Ballet of Cambodia;Blackpool Dance Festival;Haitian carnival;pole sports;Wall of Death;list of national dances;Sogdian Whirl dance;National Football League Cheerleading;Party of the People;Time Warp;Pop Goes the Weasel;Ka Mate;Kapa o Pango;eurytmia;moshaus;pogoaminen;dance move;Intialainen tanssi;Indian classical dance;Chinese dance;African dance;Iranian dance;Korean dance;Balinese dance;Turkish folk dance;Japanese traditional dance;Armenian dance;Georgian folk dance;Indonesian dance;concert dance;solo dance;group dance;sacred dance;dance improvisation;variation;Entrée de ballet;Kabir Panth;divertissementti;Cirebon mask dance;traditional dances of Himachal Pradesh;Sri Lankan dance;Sufi whirling;Cambodian dance;Breton dance;Polish folk dance;Thai dance;Australian dance;Bulgarian folk dance;Dagbon music and dance;erotic dance;postmodern dance;Romantic ballet;Kabuki;matsuri;capoeira regional;Capoeira Angola;Nguni stick fighting;Gumboot_;Semah, Alevi-Bektaşi ritual;muziki wa dansi;Nritya""".split(";")}
    rows={}
    for q,d in D.items():
        par=set(d["p31"]+d["p279"])
        if "Q5" in par or "Q43229" in par or "Q482994" in par or "Q134556" in par or "Q11424" in par or "Q13406463" in par: continue
        if not (par&dcls or (q in listed)): continue
        if not (par&dcls) and par&{"Q188451","Q862597","Q105543609"} and q not in listed: continue
        n=d.get("fi") or d.get("art") or listed.get(q) or d.get("en")
        if not n: continue
        n=re.sub(r"\s*\([^)]*\)\s*$","",n).strip()
        if n.lower() in EI or (d.get("en") or "").lower() in EI: continue
        al={x for x in [d.get("en"),d.get("art"),listed.get(q),*[a for l,a in d["al"]]] if x}
        k=nrm(n)
        if not k: continue
        e=rows.setdefault(k,{"n":n,"a":set(),"s":0,"q":[]})
        e["a"]|=al; e["s"]=max(e["s"],d.get("s",1)); e["q"].append(q)
    json.dump([{**e,"a":sorted(e["a"])} for e in rows.values()],open("lajit_drows.json","w"))



def v_listat():
    """Kaikki listat."""
    L=lambda f:json.load(open(f))
    OUT={}
    def rivi(n,s,al=(),t=()):
        if re.match(r"^(Oboe|Säkkipilli|Flyygelitorvi|Samba|Vuvuzela|Olifantti|Lyyra|Fujara|Nenähuilu|Pursimiespilli|Höyryvihellin|Sistrum|Busuki|Vesiurut)\b", n): n=n[0].lower()+n[1:]
        seen={nrm(n)};a=[]
        for x in al:
            if x and nrm(x) and nrm(x) not in seen and len(x)<46: seen.add(nrm(x));a.append(x)
        r={"n":n,"s":round(float(max(s,1)),1)}
        if a:r["a"]=a
        if t:r["t"]=sorted(t)
        return r
    def yhdista(rows):
        m={}
        for r in rows:
            k=nrm(r["n"])
            if k in m:
                o=m[k];o["s"]=max(o["s"],r["s"]);o["a"]=sorted(set(o.get("a",[]))|set(r.get("a",[])));o["t"]=sorted(set(o.get("t",[]))|set(r.get("t",[])))
            else:m[k]=r
        nimet=set(m)
        out=[]
        for r in m.values():
            r["a"]=[a for a in r.get("a",[]) if nrm(a) not in nimet]
            for k in("a","t"):
                if not r.get(k): r.pop(k,None)
            out.append(r)
        return sorted(out,key=lambda r:-r["s"])
    def pari(s): return {a.rsplit(" ",1)[0].strip():int(a.rsplit(" ",1)[1]) for a in s.replace("\n","").split(";") if a.strip()}

    # ---------------- tanssit
    drows=L("lajit_drows.json"); Dd=L("lajit_det_dance.json"); T=L("lajit_titles.json"); lab=L("lajit_dlab.json")
    TS=pari("""tango 1000;valssi 990;humppa 950;jenkka 920;polkka 910;salsa 880;cha-cha 830;samba 820;foksi 800;rumba 790;jive 700;hidas valssi 600;wienervalssi 590;
    breakdance 780;baletti 770;disko 600;masurkka 560;letkajenkka 700;paso doble 520;quickstep 500;bachata 560;flamenco 650;bugg 420;fusku 430;rock ’n’ roll 620;
    twist 640;charleston 560;lambada 540;macarena 520;capoeira 300;steppi 480;twerkkaus 400;itämainen tanssi 450;can-can 440;mambo 430;merengue 380;kizomba 250;
    lindy hop 330;boogie woogie 310;hiphop-tanssi 450;katrilli 420;menuetti 370;poloneesi 380;moonwalk 200;haka 200;sirtaki 220;hopak 150;jitterbug 200;swing 500;zumba 300;
    breikki 0;dab 150;floss 120;shuffle 130;zouk 120;argentiinalainen tango 300;suomalainen tango 250;lattaritanssi 0;nykytanssi 350;jazztanssi 330;street dance 300""")
    ALI={"cha-cha":["cha-cha-cha","cha cha","chacha","tsatsa"],"foksi":["foxtrot","fox","hidas foksi","slow fox","fox trot"],"wienervalssi":["wieniläisvalssi","viennese waltz"],
     "hidas valssi":["english waltz","englannin valssi","slow waltz","International standard waltz"],"letkajenkka":["letkis"],"rock ’n’ roll":["rock'n'roll","rock n roll","rokki","rock and roll"],
     "itämainen tanssi":["napatanssi","vatsatanssi"],"steppi":["step","steppaus","step-tanssi"],"breakdance":["breikki","breikkaus","break dance","breaking"],"twerkkaus":["twerk","twerking"],
     "disko":["diskotanssi","disco"],"masurkka":["masurka","mazurka"],"polkka":["polka"],"valssi":["waltz","valssit"],"quickstep":["quick step"],"baletti":["ballet","balettitanssi"],
     "can-can":["cancan","kankaani"],"hiphop-tanssi":["hiphop","hip hop","hip hop -tanssi"],"poloneesi":["polonaise"],"fusku":["fuskaus"],"bugg":["bugi"]}
    BYN={nrm(r["n"]):r for r in drows}
    def mrg(old,new):
        a,b=nrm(old),nrm(new)
        if a in BYN and a!=b:
            e=BYN.pop(a); t=BYN.setdefault(b,{"n":new,"a":[],"s":0,"q":[]}); t["a"]+=e["a"]+[e["n"]];t["s"]=max(t["s"],e["s"]);t["q"]+=e["q"]
    for o,n in [("foxtrot","foksi"),("slow fox","foksi"),("waltz","valssi"),("International standard waltz","hidas valssi"),("Dab","dab"),("Waltz","valssi")]: mrg(o,n)
    for n in ["tango","valssi","humppa","jenkka","polkka","salsa","cha-cha","samba","foksi","rumba","jive","hidas valssi","wienervalssi","letkajenkka","bugg","fusku","macarena","zumba","floss","shuffle","swing","rock ’n’ roll","suomalainen tango","disko","hiphop-tanssi","lambada","bachata","paso doble","quickstep","argentiinalainen tango","masurkka","breakdance","steppi","dab"]:
        BYN.setdefault(nrm(n),{"n":n,"a":[],"s":20,"q":[]})
    for n,a in ALI.items():
        e=BYN.get(nrm(n))
        if not e: continue
        for x in a:
            mrg(x,n); BYN[nrm(n)]["a"].append(x)
    for n,s in TS.items():
        e=BYN.get(nrm(n))
        if e and s: e["s"]=s
    # paritanssit
    pq=set()
    for f in ["List_of_DanceSport_dances","Partner_dance","Ballroom_dance"]:
        for m in re.finditer(r"\[\[([^\]|#]+)",re.sub(r"<!--.*?-->","",raw(f),flags=re.S)):
            t=m.group(1).strip(); q=T.get(t[:1].upper()+t[1:],{}).get("q")
            if q: pq.add(q)
    PARI=["tango","valssi","humppa","jenkka","polkka","salsa","cha-cha","samba","foksi","rumba","jive","hidas valssi","wienervalssi","bugg","fusku","paso doble","quickstep","bachata",
     "rock ’n’ roll","boogie woogie","lindy hop","swing","west coast swing","east coast swing","balboa","jitterbug","charleston","mambo","merengue","lambada","kizomba","zouk","forró",
     "masurkka","argentiinalainen tango","suomalainen tango","milonga","bolero","beguine","hustle","disco fox","Salsa Rueda","Cuban salsa","collegiate shag","country-western two-step",
     "twist","one-step","Black Bottom","Shimmy","Lambeth Walk","Varsovienne","Pas d'Espagne","Carolina shag","nightclub two-step","semba","cumbia","danzón","Brasilialainen zouk","menuetti",
     "gavotti","krakowiak","csárdás","ländler","Hambo","Schuhplattler","Java","musette","xote","Canyengue","Modern Jive","Discoswing","collegiate shag","maxixe","peabody","konpa","Kompa"]
    PEI={"Pas de deux","Slow dance","Historiallinen tanssi","Shag_","ballroom dance","seuratanssi","paritanssi","kilpatanssi","latinalaistanssi","tanssiurheilu","swing-tanssi","latin dance","social dance","ketjutanssi","baletti","disko","breakdance","katrilli","kotiljonki","rock'n'swing-tanssi","novelty dance","line dance","square dance","square-tanssi","step dance","steppi","Formation dance","dance move"}
    for n in ["disco fox","west coast swing","maxixe","peabody","nightclub two-step","Carolina shag"]:
        BYN.setdefault(nrm(n),{"n":n,"a":[],"s":20,"q":[]})
    pn={nrm(x) for x in PARI}; pei={nrm(x) for x in PEI}
    folkc={q for q,l in lab.items() if re.search(r"(?i)folk dance|greek dance|oro\b|horo|khorovod|circle dance|national dance|dance by|indian dance|indonesian dance|javanese|balinese|war dance|sword dance",l)}
    reg=set()
    for sec,tg,disp,d,par,anch in bullets("List_of_ethnic_regional_and_folk_dances_by_origin"):
        q=T.get(tg,{}).get("q")
        if q: reg.add(q)
    rows=[]
    for k,e in BYN.items():
        t=set()
        if k not in pei and (k in pn or set(e["q"])&pq): t.add("pari")
        par=set()
        for q in e["q"]: par|=set(Dd.get(q,{}).get("p31",[])+Dd.get(q,{}).get("p279",[]))
        if k not in {nrm(x) for x in ["breakdance","disko","steppi","lindy hop","charleston","moonwalk","rock'n'swing-tanssi","twist","hiphop-tanssi"]} and (par&folkc or set(e["q"])&reg or k in {nrm(x) for x in ["jenkka","polkka","katrilli","masurkka","valssi","humppa","hambo","poloneesi"]}): t.add("kansan")
        al=list(e["a"])
        for x in [e["n"],*e["a"]]:
            m=re.sub(r"(?i)\s+(dance|folk dance)$","",x)
            if m!=x: al.append(m)
        rows.append(rivi(e["n"],e["s"] if nrm(e["n"]) in {nrm(x) for x in TS} else min(e["s"],99),al,t))
    OUT["lajit-tanssit"]=yhdista(rows)

    # ---------------- soittimet
    I=L("lajit_inst_ids.json"); Di=L("lajit_det_inst.json"); Dn=L("lajit_det_nat.json")
    def inst(q,D=Di):
        d=D[q]; n=d.get("fi") or d.get("art") or d.get("en")
        if not n or re.match(r"^Q\d+$",n): return None
        n=re.sub(r"\s*\([^)]*\)\s*$","",n)
        return rivi(n,d.get("s",1),[d.get("en"),d.get("art"),*[a for l,a in d["al"]]])
    def lista(ids,ei=(),D=Di):
        ei={x.strip().lower() for x in ei}
        out=[]
        for q in ids:
            r=inst(q,D)
            if r and r["n"].lower() not in ei and (D[q].get("en") or "").lower() not in ei: out.append(r)
        return out
    def saada(rows,pisteet,lisat=()):
        m={nrm(r["n"]):r for r in rows}
        for n,al in lisat:
            if nrm(n) in m: m[nrm(n)]["a"]=m[nrm(n)].get("a",[])+al
            else:
                r=rivi(n,8,al); m[nrm(n)]=r; rows.append(r)
        for n,s in pisteet.items():
            if nrm(n) in m: m[nrm(n)]["s"]=s
            else: print("soitinpiste ilman riviä",n)
        return yhdista(rows)
    vaski=lista(I["vaski"],"Seven trumpets;Panchajanya;Dakshinavarti Shankh;Horn of Gondor;Olifant so-called \"horn of Roland\";olifant of the Chartreuse de Portes;Olifant of Borradaile;vaccine;Brudevælten lurit;Lur of Garlstedt;electromagnetically operated horn".split(";"))
    OUT["lajit-vaski"]=saada(vaski,pari("trumpetti 1000;pasuuna 900;tuuba 850;käyrätorvi 800;kornetti 300;Flyygelitorvi 320;baritonitorvi 280;sousafoni 250;eufonium 240;alttotorvi 220;tenoritorvi 150;Vuvuzela 260;didgeridoo 180"),
      [("kornetti",["cornet"]),("trumpetti",["trumpet"]),("pasuuna",["vetopasuuna","trombone"]),("käyrätorvi",["french horn","horn","metsätorvi"]),("tuuba",["tuba"]),("baritonitorvi",["baritoni","baritone horn"]),("alttotorvi",["alto horn","althorn"]),("tenoritorvi",["tenor horn"]),("Flyygelitorvi",["flugelhorn","flyygeli torvi"])])
    puu=lista(I["puu"],"urut;posetiivi;Vesiurut;theatre organ;portatiivi;Tipu's Tiger;Divje Baben huilu;Höyryvihellin;koirapilli".split(";"))
    OUT["lajit-puupuhallin"]=saada(puu,pari("huilu 1000;klarinetti 950;saksofoni 900;oboe 850;fagotti 800;nokkahuilu 700;piccolo 500;englannintorvi 450;säkkipilli 420;bassoklarinetti 350;okariina 220;panhuilu 300;alttosaksofoni 330;tenorisaksofoni 320;baritonisaksofoni 250;kontrafagotti 300;poikkihuilu 340;pilli 200"),
      [("saksofoni",["sax","saxofoni"]),("piccolo",["pikkolo","piccolohuilu","pikkolohuilu"]),("huilu",["flute"])])
    kansan=set(I["kansan"]); nat=L("lajit_nat_ids.json")
    rows=lista(kansan,"folk instruments of Punjab;Ukrainian folk musical instrument;Folk musical instruments of Konkan;Slavic musical instrument;Kyrgyz folk musical instrument;Russian folk musical instrument;toy rattle;beater".split(";"))
    rows+=lista(nat,"kielisoitin;lyömäsoitin;puupuhallin;näppäilyidiofonit;rumpu".split(";"),Dn)
    OUT["lajit-kansansoitin"]=saada(yhdista(rows),pari("kantele 1000;harmonikka 900;jouhikko 500;balalaikka 700;säkkipilli 650;didgeridoo 600;banjo 550;mandoliini 450;huuliharppu 420;munniharppu 380;ukulele 350;viulu 500;huilu 300;kitara 320"),
      [("jouhikko",["jouhikannel","jouhilyyra"]),("harmonikka",["hanuri","haitari"]),("huuliharppu",["harppu (huuli)","mondharmonika"]),("munniharppu",["juutalaisharppu","jew's harp"]),("säkkipilli",["bagpipe","bagpipes"]),("liru",[]),("virsikantele",[]),("nyckelharpa",["avainviulu"]),("kaustisen urkuharmooni",[])][:-1])
    # sinfoniaorkesteri (Wikipedian Orchestra-artikkelin kokoonpano)
    ORK="""viulu:1000:violin,viuli
    sello:950:cello
    alttoviulu:880:viola
    kontrabasso:870:basso,bassoviulu
    huilu:900:flute,poikkihuilu
    klarinetti:860
    oboe:850
    fagotti:800:bassoon
    trumpetti:840
    käyrätorvi:830:french horn,horn,torvi
    pasuuna:820:trombone
    tuuba:750:tuba
    harppu:700
    patarummut:780:patarumpu,timpani
    piano:500:flyygeli
    urut:250
    celesta:350:selesta
    piccolo:500:pikkolo,piccolohuilu,pikkolohuilu
    englannintorvi:450
    bassoklarinetti:350
    kontrafagotti:340
    alttohuilu:120
    es-klarinetti:90
    bassopasuuna:150
    saksofoni:200
    kornetti:120
    wagnertuuba:40
    eufonium:80
    triangeli:600:triangle
    lautaset:550:symbaalit,lautanen,cymbal
    bassorumpu:520:isorumpu
    pikkurumpu:500:virveli,virvelirumpu
    tamburiini:300
    ksylofoni:280
    kellopeli:260:glockenspiel
    putkikellot:220:putkikello
    marimba:180
    vibrafoni:160
    tamtam:130:tam-tam
    gongi:150:gong
    kastanjetit:140:kastanjetti
    puulaatikko:60:wood block
    ruoska:40:piiska
    cembalo:100:harpsichord
    mandoliini:30
    kitara:40
    sähkökitara:20
    theremin:15
    Ondes Martenot:10
    tuulikone:25
    alasin:15
    räikkä:20
    marakassit:60
    lehmänkello:25
    crotales:12:antiikkilautaset
    bassohuilu:30
    sopraanosaksofoni:25
    alttosaksofoni:60
    tenorisaksofoni:50
    flyygelitorvi:25
    ofikleidi:8
    cimbasso:10
    kontrabassopasuuna:8"""
    rows=[]
    for line in ORK.split("\n"):
        p=line.strip().split(":"); rows.append(rivi(p[0],int(p[1]),p[2].split(",") if len(p)>2 else []))
    OUT["lajit-orkesteri"]=yhdista(rows)
    # sähköiset soittimet: Wikidatan elektroniset ja sähkösoittimet, joista vain soittimet
    SAH="""syntetisaattori:1000:synth,synthesizer,syna,syntikka
    sähkökitara:990
    sähköbassokitara:900:sähköbasso,basso
    sähköurut:700
    sähköpiano:720
    digitaalipiano:600
    sähkörummut:650
    theremin:550
    Hammond-urut:500:hammond
    rumpukone:450
    sampleri:380:sampler
    mellotron:300
    keytar:320
    vokooderi:250:vocoder
    sähköviulu:420
    kosketinsoitin:100
    Ondes Martenot:100
    Rhodes:150:rhodes-piano,fender rhodes
    Wurlitzer Electric Piano:60:wurlitzer
    Klavinetti:80:clavinet
    stylofoni:80:stylophone
    laserharppu:120
    Otamatone:70
    Trautonium:40
    Telharmonium:20
    Synclavier:25
    Fairlight CMI:30:fairlight
    Novachord:8
    clavioline:10
    Suzuki Omnichord:30:omnichord
    Continuum:10
    EWI:20:sähköinen puhallinsoitin
    Tenori-on:15
    SynthAxe:8
    Moog-syntetisaattori:200:moog
    Minimoog:80
    Roland TR-808:100:tr-808,808
    Roland TR-909:40:tr-909,909
    Roland TB-303:40:tb-303,303
    Yamaha DX7:40:dx7
    Akai MPC:40:mpc
    Korg M1:15
    Korg MS-20:15:ms-20
    ARP 2600:10
    Yamaha CS-80:10:cs-80
    Sequential Circuits Prophet-5:15:prophet-5,prophet
    Polymoog:5
    Roland Juno-106:12:juno-106,juno
    Roland Jupiter-8:12:jupiter-8
    Roland D-50:8
    Linn LM-1:5
    LinnDrum:8
    EMS VCS 3:6
    Casio VL-1:8
    Gibson Les Paul:150:les paul
    Fender Stratocaster:200:stratocaster,strato
    Fender Telecaster:100:telecaster,tele
    Gibson SG:40
    Gibson Flying V:50:flying v
    Fender Jazzmaster:25:jazzmaster
    Fender Mustang:20
    Gibson Explorer:15
    Gibson ES-335:20:es-335
    analoginen syntetisaattori:40
    modular synthesizer:30:modulaarisyntetisaattori
    kitarasyntetisaattori:10
    sähköakustinen kitara:120
    Puoliakustinen sähkökitara:30
    Warr-kitara:6
    ARP Odyssey:5
    Roland SH-101:6
    PPG Wave:5
    Nord Electro:6
    Korg Kronos:5"""
    rows=[]
    for line in SAH.split("\n"):
        p=line.strip().split(":"); rows.append(rivi(p[0],int(p[1]),p[2].split(",") if len(p)>2 else []))
    OUT["lajit-sahkosoitin"]=yhdista(rows)
    # äänityypit
    VA={"sopraano":["soprano"],"mezzosopraano":["mezzo-soprano","mezzo"],"altto":["alto","kontra-altto","contralto","kontraltto"],"tenori":["tenor"],"baritoni":["baritone"],"basso":["bass"],"kontratenori":["countertenor","kontratenor"],"bassobaritoni":["bass-baritone","basso-baritoni"],"koloratuurisopraano":["koloratuuri"],"kastraattilaulaja":["kastraatti","castrato"],"sopranista":["male soprano","miessopraano"],"poikasopraano":["boy soprano"],"diskantti":["treble"],"Subretti":["soubrette"],"basso profondo":["basso profundo"],"kurkkulaulu":[],"falsettone":[]}
    VEI="kurkkulaulu;Q1471878;Friend of;ice cream;boh;crean;zill;top;bottoms-up;ladies' meeting;indifference position;heavy voice;quintus;shouter;character role;chest voice;Kontra-altto;mieslauluääni;naisääni;boy alto;poika-altto;falsettone".split(";")
    rows=[r for r in lista([q for q in I["voice"]],VEI) if not r["n"].startswith("Q")]
    EXTRA=[("altto",["alto","contralto","kontra-altto"]),("falsetti",["falsetto"]),("lyyrinen sopraano",["lyric soprano"]),("dramaattinen sopraano",["dramatic soprano"]),("lyyrinen tenori",["lyric tenor"]),("sankaritenori",["Heldentenor","heldentenori","dramaattinen tenori","dramatic tenor"])]
    m={}
    for r in rows:
        for old,new in [("lyric soprano","lyyrinen sopraano"),("dramatic soprano","dramaattinen sopraano"),("kontra-altto","altto"),("Heldentenor","sankaritenori"),("dramatic tenor","sankaritenori")]:
            if nrm(r["n"])==nrm(old): r["a"]=r.get("a",[])+[r["n"]]; r["n"]=new
    rows=yhdista(rows)
    pist=pari("sopraano 1000;tenori 980;basso 960;altto 940;baritoni 900;mezzosopraano 700;kontratenori 350;bassobaritoni 250;koloratuurisopraano 300;kastraattilaulaja 200;falsetti 220;poikasopraano 120;diskantti 150")
    for r in rows: r["s"]=min(r["s"],60)
    idx={nrm(r["n"]):r for r in rows}
    for n,al in list(VA.items())+EXTRA:
        r=idx.get(nrm(n))
        if not r:
            if n in ("kurkkulaulu","falsettone"): continue
            r=rivi(n,15); rows.append(r); idx[nrm(n)]=r
        r["a"]=r.get("a",[])+al
    for n,s in pist.items():
        if nrm(n) in idx: idx[nrm(n)]["s"]=s
    OUT["lajit-aanityypit"]=yhdista(rows)
    # tempomerkinnät (en.wikipedia: Tempo)
    t=re.sub(r"<!--.*?-->|<ref[^>]*/>|<ref.*?</ref>|\{\{[^{}]*\}\}","",raw("Tempo"),flags=re.S)
    def termit(alku,loppu):
        s=t[t.index(alku):t.index(loppu)]
        out=[]
        for line in s.split("\n"):
            if not line.startswith("*"): continue
            head=re.split(r"\s[–—-]\s",line)[0]
            ts=[re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]+)\]\]",r"\1",x).strip(" .'") for x in re.findall(r"'{2}(.+?)'{2}",head)]
            for part in [x for x in ts if x]:
                out.append([v.strip(" .'") for v in re.split(r" and | / ",part) if v.strip(" .'")])
        return out
    tl=termit("Basic tempo markings","Variation through a piece")+termit("Terms for change in tempo","Tempo–rhythm interaction")
    TP=pari("Allegro 1000;Adagio 950;Andante 900;Presto 850;Moderato 800;Largo 750;Vivace 700;Allegretto 500;Lento 450;Prestissimo 350;Accelerando 400;Ritardando 380;Grave 250;Larghetto 200;Andantino 250;A tempo 200;Rubato 180;Largo 750")
    rows=[]; 
    for g in tl:
        for x in g:
            x=x.rstrip(".")
            if x in ("Rall","Tempo di","Tempo di...") or not nrm(x) or len(x)>30: continue
            x={"L’istesso":"L’istesso tempo","doppio più mosso":"Doppio più mosso"}.get(x,x)
            rows.append(rivi(x[:1].upper()+x[1:],TP.get(x,TP.get(x[:1].upper()+x[1:],20))))
    OUT["lajit-tempot"]=yhdista(rows)
    # italialaiset musiikkitermit
    t=re.sub(r"<!--.*?-->|<ref[^>]*/>|<ref.*?</ref>","",raw("List_of_Italian_musical_terms_used_in_English"),flags=re.S)
    rows=[dict(r) for r in OUT["lajit-tempot"]]
    FR={"Au mouvement","Lent","Moins","Modéré","Vif","Très","Vite","Rapide","Kräftig","Langsam","Lebhaft","Mäßig","Rasch","Schnell","Bewegt","Ad libitum"}
    rows=[r for r in rows if r["n"] not in FR]
    for m_ in re.finditer(r"^\|\s*'{3}(.+?)'{3}",t,re.M):
        x=re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]+)\]\]",r"\1",m_.group(1)).strip(" '[]")
        if x and len(x)<35: rows.append(rivi(x[:1].upper()+x[1:],20))
    IT=pari("Forte 1000;Piano 980;Allegro 960;Adagio 900;Crescendo 920;Andante 800;Soprano 500;Solo 750;Aria 600;Opera 650;Presto 700;Fortissimo 600;Pianissimo 580;Diminuendo 550;Staccato 700;Legato 650;Moderato 500;Largo 450;Vivace 400;Libretto 350;Tempo 800;A cappella 600;Finale 400;Sonata 450;Cantata 250;Concerto 350;Duetto 300;Crescendo 920;Fermata 300;Pizzicato 350;Vibrato 420;Maestro 450;Virtuoso 300;Coda 420;Alto 300;Tenore 250;Basso 300;Mezzo 200;Falsetto 250;Glissando 200;Arpeggio 300;Dolce 250;Cadenza 180;Intermezzo 180;Prima donna 300;Bel canto 200;Da capo 300;Accelerando 250;Ritardando 230")
    idx={nrm(r["n"]):r for r in rows}
    for r in rows: r["s"]=min(r["s"],90)
    for n,s in IT.items():
        if nrm(n) in idx: idx[nrm(n)]["s"]=s
        else: r=rivi(n,s); rows.append(r); idx[nrm(n)]=r
    OUT["lajit-termit"]=yhdista(rows)
    OUT["lajit-tyylit"]=L("lajit_tyylit.json")
    json.dump(OUT,open("lajit_listat.json","w"),ensure_ascii=False)


# ---------------------------------------------------------------- kysymykset
# (id, teksti, lista, tagi, vajaa)
KYSYMYKSET = [
    ("lajit-musiikkityyli", "Nimeä musiikkityyli", "lajit-tyylit", None, False),
    ("lajit-rock", "Nimeä rockin alalaji", "lajit-tyylit", "rock", False),
    ("lajit-metalli", "Nimeä metallin alalaji", "lajit-tyylit", "metal", False),
    ("lajit-elektro", "Nimeä elektronisen musiikin tyyli", "lajit-tyylit", "elektro", False),
    ("lajit-jazz", "Nimeä jazzin tyyli", "lajit-tyylit", "jazz", False),
    ("lajit-latin", "Nimeä latinalaisamerikkalainen musiikkityyli", "lajit-tyylit", "latin", False),
    ("lajit-hiphop", "Nimeä hiphopin alalaji", "lajit-tyylit", "hiphop", False),
    ("lajit-punk", "Nimeä punkin alalaji", "lajit-tyylit", "punk", False),
    ("lajit-blues", "Nimeä bluesin tyyli", "lajit-tyylit", "blues", False),
    ("lajit-country", "Nimeä kantrimusiikin tyyli", "lajit-tyylit", "country", False),
    ("lajit-tanssi", "Nimeä tanssi", "lajit-tanssit", None, False),
    ("lajit-paritanssi", "Nimeä paritanssi", "lajit-tanssit", "pari", False),
    ("lajit-kansantanssi", "Nimeä kansantanssi", "lajit-tanssit", "kansan", False),
    ("lajit-vaskisoitin", "Nimeä vaskisoitin", "lajit-vaski", None, False),
    ("lajit-puupuhallin", "Nimeä puupuhallinsoitin", "lajit-puupuhallin", None, False),
    ("lajit-kansansoitin", "Nimeä kansansoitin", "lajit-kansansoitin", None, True),
    ("lajit-orkesterisoitin", "Nimeä sinfoniaorkesterin soitin", "lajit-orkesteri", None, False),
    ("lajit-sahkosoitin", "Nimeä sähköinen soitin", "lajit-sahkosoitin", None, True),
    ("lajit-aanityyppi", "Nimeä lauluäänen tyyppi", "lajit-aanityypit", None, False),
    ("lajit-tempo", "Nimeä musiikin tempomerkintä", "lajit-tempot", None, False),
    ("lajit-italia", "Nimeä italialainen musiikkitermi", "lajit-termit", None, False),
]


def kirjoita():
    listat = json.loads((TYO / "lajit_listat.json").read_text())
    kysymykset = []
    for kid, k, lista, tagi, vajaa in KYSYMYKSET:
        q = {"id": kid, "k": k, "l": lista, "p": "lajit"}
        if tagi:
            q["e"] = {"t": [[tagi]]}
        if vajaa:
            q["vajaa"] = True
        kysymykset.append(q)
    lahteet = ["Wikidata SPARQL (sitelinks, P31/P279, nimet ja aliakset)"]
    lahteet += ["en.wikipedia: " + s.replace("_", " ") for s in SIVUT.values()]
    ULOS.write_text(json.dumps({"aihe": "lajit", "lahteet": lahteet, "listat": listat, "kysymykset": kysymykset},
                               ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    hae_sivut()
    os.chdir(TYO)
    for vaihe in (v_genret, v_otsikot, v_tiedot, v_ehdokkaat, v_karsinta, v_nimet, v_suosio,
                  v_tanssihaku, v_soitinhaku, v_kansansoittimet, v_tanssiluokat, v_tanssit, v_listat):
        print("vaihe", vaihe.__name__, flush=True)
        vaihe()
    kirjoita()
