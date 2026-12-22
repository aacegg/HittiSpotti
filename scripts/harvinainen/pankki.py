"""Kokoaa Harvinaisin-pelin kysymykset: harvinainen.json projektin juureen.

    python3 scripts/harvinainen/pankki.py

Lähtötiedot ovat hakemistossa data/ (haettu kerran, ks. alla). Skripti
kirjoittaa sinne myös tarkistuslistat (tarkistus.md, liite-vastaukset.md),
joista näkee kysymykset, vastausmäärät ja ennustetut yleisimmät vastaukset.

LÄHTEET (data/)
  henkilot.json        euroviisuedustajat ja Vain elämää -artistit,
                       en.wikipedian sivujen taulukoista (wikiparse.py)
  sitelinkit.json      säveltäjät ja kielisoittimet Wikidatasta,
                       suosiona Wikipedia-kieliversioiden määrä
  itunes-biisit.json   artistien biisit iTunesin hakujärjestyksessä
                       (itunes.py), järjestys = suosio
  albumibiisit.json    artistien kaikki albumibiisit (albumit.py), jotta
                       harvinaisetkin oikeat vastaukset tunnistetaan
  henkilot-proxy.json  henkilöiden suosio: Wikidata-linkit ja HittiSpotin
                       tunnistustilastot
  katselut-h.json      fi.wikipedian katselukerrat (katselut_hidas.py);
                       käytetään vasta kun kaikilla henkilöillä on luku

ENNUSTE
Jokaiselle vastaukselle lasketaan suosiosta ennuste (osuus pelaajista,
jotka vastaisivat niin). Eksponentti valitaan kysymyskohtaisesti niin,
että yleisin vastaus saa viidenneksen. Peli sekoittaa ennusteen oikeisiin
vastausmääriin (harvinainen.js), joten ennusteen virheet korjautuvat.

Kysymyksen tai vastauksen tunniste ei saa muuttua, kun se on kerran
julkaistu: palvelimen vastausmäärät ovat niiden alla. Vastauksen tunniste
lasketaan nimestä, joten nimen kirjoitusasua ei pidä vaihtaa.
"""
import json, os, re, sys, unicodedata
from pathlib import Path
HAK = Path(__file__).resolve().parent
JUURI = HAK.parent.parent
sys.path.insert(0, str(HAK))
os.chdir(HAK / "data")
import koonti

KARKI = 0.2    # ennustetun yleisimmän vastauksen osuus
kat = json.load(open(JUURI / "katalogi.json"))
J = lambda f: json.load(open(f)) if os.path.exists(f) else {}
katselut_h = J("katselut-h.json")
katselut_s = J("katselut-s.json")
sitelinkit = J("sitelinkit.json")
henk = J("henkilot.json")
itunes = J("itunes-biisit.json")
albumit = J("albumibiisit.json")


def nrm(s):
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def puhdas(t):
    return re.sub(r"\s*[\(\[](feat|ft)[^)\]]*[\)\]]|\s*\[[^\]]*\]", "", t, flags=re.I).strip()


def aliakset(nimi, lisa=()):
    a = {nrm(nimi)}
    ilman = re.sub(r"\s*[\(\[][^)\]]*[\)\]]", "", nimi).strip()
    a.add(nrm(ilman))
    a.add(nrm(re.split(r"\s+-\s+", ilman)[0]))
    for x in lisa:
        a.add(nrm(x))
    return sorted(x for x in a if x)


PANKKI = []


def lisaa(kid, teksti, vastaukset, lahde, huom=""):
    """vastaukset: [(näyttönimi, suosio, [lisäaliakset], merkintä)]"""
    yht = {}
    for n, p, al, m in vastaukset:
        k = nrm(n)
        if k in yht:
            yht[k]["p"] = max(yht[k]["p"], p)
            yht[k]["a"] = sorted(set(yht[k]["a"]) | set(aliakset(n, al)))
            continue
        yht[k] = {"n": n, "p": max(p, 1e-6), "a": aliakset(n, al), "m": m}
    v = list(yht.values())
    # Alfa niin, että ennustettu yleisin vastaus saa KARKI-osuuden:
    # oikeissa "nimeä jokin"-kyselyissä suosituin vastaus kerää tyypillisesti
    # viidenneksen. Oikeat vastaukset korvaavat ennusteen pelin edetessä.
    ala, yla = 0.05, 4.0
    for _ in range(50):
        a = (ala + yla) / 2
        s = sum(x["p"] ** a for x in v)
        if max(x["p"] ** a for x in v) / s > KARKI: yla = a
        else: ala = a
    s = sum(x["p"] ** a for x in v)
    for x in v:
        x["o"] = x["p"] ** a / s
    v.sort(key=lambda x: -x["o"])
    PANKKI.append({"id": kid, "kysymys": teksti, "vastaukset": v, "lahde": lahde, "huom": huom})


# ---------------- Henkilöt: euroviisut ja Vain elämää ----------------
EV_ALIAS = {"Kari": ("Kari Kuivalainen", ["Kari"]), "Kaija": ("Kaija Kärkinen", ["Kaija"]),
            "Pave": ("Pave Maijanen", ["Pave"]), "Laura": ("Laura Voutilainen", ["Laura"]),
            "Jarkko and Laura": ("Jarkko ja Laura", ["Jarkko and Laura"]),
            "Fredi and the Friends": ("Fredi", ["Fredi and the Friends", "Fredi ja ystävät"]),
            "Carita": ("Carita Holmström", ["Carita"]), "Aksel": ("Aksel Kankaanranta", ["Aksel"]),
            "Pernilla": ("Pernilla Karlsson", ["Pernilla"]), "Paradise Oskar": ("Paradise Oskar", ["Axel Ehnström"]),
            "Windows95man": ("Windows95man", ["Windows 95 man", "Teemu Keisteri"]),
            "Pertti Kurikan Nimipäivät": ("Pertti Kurikan Nimipäivät", ["PKN"]),
            "Waldo's People": ("Waldo's People", ["Waldos People", "Waldo"]),
            "Kojo": ("Kojo", ["Jukka Kojo"]), "Ann-Christine": ("Ann-Christine", ["Ann-Christine Nyström", "Ann Christine"])}
VE_ALIAS = {"Vesala": None, "Robin": None, "Waldo": None,  # kaksoiskappaleita
            "Cheek": ("Cheek", ["Jare Tiihonen"]), "Erin": ("Erin", ["Erin Anttila"]),
            "Neumann": ("Neumann", ["Pertti Neumann"]), "Sanni": ("Sanni", ["Sanni Kurkisuo"]),
            "Irina": ("Irina", ["Irina Saari"]), "Petra": ("Petra", ["Tiktak Petra"]),
            "Sani": ("Sani", ["Aikakone Sani"]), "Danny": ("Danny", ["Ilkka Lipsanen"]),
            "Kasmir": ("Kasmir", ["Kasmir Hagelberg"]), "Robin Packalen": ("Robin Packalen", ["Robin"]),
            "Paula Vesala": ("Paula Vesala", ["Vesala"]), "Mr. Lordi": ("Mr. Lordi", ["Lordi", "Tomi Putaansuu"]),
            "Hector": ("Hector", ["Heikki Harma"]), "Stig": ("Stig", ["Pasi Siitonen"]),
            "Ellinoora": ("Ellinoora", ["Ellinoora Leikas"])}


proxy = J("henkilot-proxy.json")
KAIKKI_KATSELUT = all(k in katselut_h for k in proxy)


def katselu(lk, nimi):
    """Katselut, jos ne on haettu kaikille; muuten Wikidata-linkit + HittiSpotin tunnettuus."""
    if KAIKKI_KATSELUT:
        return max(katselut_h[f"{lk}|{nimi}"]["n"], 100)
    x = proxy.get(f"{lk}|{nimi}", {"sl": 0, "kat": 0})
    return (x["kat"] + x["sl"] / 4 + 0.5) ** 2


ev = []
for nimi, v in henk.get("ev", {}).items():
    if nimi == "Helsinki":
        continue
    nayt, al = EV_ALIAS.get(nimi, (nimi, []))
    ev.append((nayt, katselu("ev", nimi), al, ", ".join(map(str, v["v"]))))
lisaa("euroviisut", "Nimeä Suomen euroviisuedustaja (1961–2026)", ev,
      "en.wikipedia: Finland in the Eurovision Song Contest; suosio fi.wikipedian katselut 12 kk",
      "Mukana myös duettojen molemmat nimet (Kim Floor 1972, Sebastian Rejman 2019, Henri Piispanen 2024, "
      "Linda Lampenius ja Pete Parkkonen 2026). Markku Aron kanssa 1971 laulaneet Koiviston sisaret puuttuvat.")

ve = []
for nimi, fi in henk.get("ve", {}).items():
    if nimi in VE_ALIAS and VE_ALIAS[nimi] is None:
        continue
    nayt, al = VE_ALIAS.get(nimi) or (nimi, [])
    ve.append((nayt, katselu("ve", nimi), al, ""))
lisaa("vainelamaa", "Nimeä artisti, joka on ollut mukana Vain elämää -ohjelmassa", ve,
      "en.wikipedia: Vain elämää (kaudet 1–17); suosio fi.wikipedian katselut 12 kk",
      "Kausi 17 on käynnissä, lista sen mukaan mitä Wikipediassa on.")

# ---------------- Säveltäjät ennen 1900 ----------------
sav = [(n, katselut_s.get("sav|" + n, {}).get("n") or v["sl"] * 50, [n.split()[-1]], v["s"])
       for n, v in sitelinkit.get("sav", {}).items() if int(v["s"]) < 1900 and n not in ("Aino Sibelius", "Christian Sibelius")]
sav += [("Fredrik Pacius", 1500, ["Pacius"], "lisätty käsin"), ("Bernhard Henrik Crusell", 600, ["Crusell"], "lisätty käsin")]
lisaa("saveltajat", "Nimeä suomalainen säveltäjä, joka on syntynyt ennen vuotta 1900", sav,
      "Wikidata: Suomen kansalainen, ammatti säveltäjä, syntynyt ennen 1900",
      "Sukunimi kelpaa vastaukseksi. Jos sama sukunimi on usealla (Sibelius, Merikanto, Hannikainen, Krohn), pelkkä sukunimi tulkitaan tunnetuimmaksi. Aino ja Christian Sibelius poistettu, vaikka Wikidata merkitsee heidät säveltäjiksi.")

# ---------------- Kielisoittimet ----------------
POIS_SOITIN = re.compile(r"fender|gibson|jackson|rickenbacker|martin d|westone|stradivarius|escopetarra|moodswinger|"
                         r"infinite guitar|superstrat|^jousisoitin$|thomo|kellositra|gottan|khalam|saung|komuz", re.I)
soit = [(n, katselut_s.get("soitin|" + n, {}).get("n") or v["sl"] * 50, [], "")
        for n, v in sitelinkit.get("soitin", {}).items() if not POIS_SOITIN.search(n)]
for n, al in (("piano", ["flyygeli", "pianino"]), ("balalaikka", []), ("jouhikko", ["jouhikantele"]), ("bouzouki", []),
              ("sähköbasso", ["basso"])):
    soit.append((n, katselut_s.get("soitin|" + n, {}).get("n") or 3000, al, "lisätty käsin"))
lisaa("kielisoittimet", "Nimeä kielisoitin", soit,
      "Wikidata: kielisoittimet, joilla on suomenkielinen artikkeli; kitaramallit poistettu",
      "Piano on lisätty käsin (kielet lyödään vasaroilla, voi herättää kiistaa).")

# ---------------- Festivaalit ----------------
POIS_FEST = re.compile(r"\d{4}|radioakti|kilpailu|kuninkuus", re.I)
fest = [(n, katselut_s.get("festari|" + n, {}).get("n") or v["sl"] * 50, [], "")
        for n, v in sitelinkit.get("festari", {}).items() if not POIS_FEST.search(n)]
for n, al in (("Flow Festival", ["Flow"]), ("Tangomarkkinat", ["Seinäjoen Tangomarkkinat"]),
              ("Himos Festival", ["Himos"]), ("John Smith Rock Festival", ["John Smith"])):
    fest.append((n, 1000, al, "lisätty käsin"))
lisaa("festarit", "Nimeä suomalainen musiikkifestivaali", fest,
      "Wikidata: Suomessa järjestettävät musiikkifestivaalit; muutama iso lisätty käsin",
      "Wikidatasta puuttui isoja festareita (esim. Flow). Lista kannattaa käydä läpi.")

# ---------------- Katalogin biisit: sana nimessä ----------------
tilastot = koonti.hae([s["id"] for s in kat])


def biisipop(s):
    return koonti.tunnettuus(tilastot.get(s["id"]), s.get("tier")) ** 4


def katalogi(kid, teksti, kaava, pois=(), huom=""):
    k = re.compile(kaava, re.I)
    v = []
    for s in kat:
        t = puhdas(s["title"])
        if k.search(t) and not any(p.lower() in s["title"].lower() for p in pois):
            v.append((t, biisipop(s), [], s["artist"]))
    lisaa(kid, teksti, v, "HittiSpotin katalogi; suosio pelaajien tunnistusnopeudesta",
          huom or "Tunnistaa vain HittiSpotin katalogin biisit (2627 kpl).")


katalogi("elain", "Nimeä biisi, jonka nimessä on eläin",
         r"(?<![\wäöå])(kärpä|varpu|sorsa|lokki|kyyhky|poni|mustang|bulldog|pingviin|karhu|kettu|susi|suden|sudet|jänis|pupu|"
         r"kissa|koira|hevo|lintu|linnu|joutsen|perho|leijon|tiiker|apina|elefant|norsu|hauki|ilves|käärme|kobra|rotta|sammak|"
         r"sika|possu|hiir|orava|siili|kotka|haukka|korppi|pöllö|kameli|lehmä|lammas|lampaa|kukko|ankka|dinosaur|hämähäk|"
         r"muurahai|mehiläi|hirvi|poro|delfiin|valas|leopard|pantter|pääsky|bird|butterfl|eagle|shark|swan|tiger|lion|wolf|"
         r"horse|snake|monkey|bee$|fox|bear)",
         pois=["tiputtelen", "Haukipudas", "Birdy", "Angry Birds"])
katalogi("numero", "Nimeä biisi, jonka nimessä on numeroilla kirjoitettu luku", r"\d",
         pois=["Finlandia Op", "MTV3", "m0ti0n", "somet1mes", "EZ4ENCE", "Laulu Rakkaudelle Kausi"])
katalogi("vuodenaika", "Nimeä biisi, jonka nimessä on vuodenaika (missä muodossa tahansa)",
         r"kesä|kevät|keväi|kevään|keväällä|syksy|talv|summer|winter|spring|autumn", pois=[])
katalogi("vari", "Nimeä biisi, jonka nimessä on väri",
         r"(?<![\wäöå])(puna|punai|sini|tummansini|valko|valkea|valkeaa|musta |mustat|mustan|musta$|keltai|vihreä|vihre|harmaa|ruskea|"
         r"oranssi|pinkki|violetti|liila|red|blue |black|white |green |purple|yellow|grey|gray)|tummansininen",
         pois=["Siniristi", "Greenback", "Sä teit musta", "Blues", "WHITEBOY"])
katalogi("paikka", "Nimeä biisi, jonka nimessä on paikannimi (kaupunki, maa, alue)",
         r"helsin|pariisi|moskova|monaco|(?<![\wäöå])rio(?![\wäöå])|rooma|shanghai|tallinna|chicago|copacabana|hollywood|texas|"
         r"kuusamo|kotka|(?<![\wäöå])oulu|tampere|lappeenran|mäntsälä|huittinen|haapavesi|kirkkonummi|kontula|kallio|alabama|"
         r"las palmas|st\. pauli|tokyo|san francisco|karjala|lapin|lappiin|espanja|afrikka|kalajoen|malmi",
         pois=[])
katalogi("yo", "Nimeä biisi, jonka nimessä on sana yö (missä muodossa tahansa)",
         r"yö|(?<![\wäöå])öi", pois=["työ", "syö", "lyö", "pyö", "vyö", "Hyökyaalto"])

# ---------------- Artistin biisit ----------------
ARTISTIT = {"Eppu Normaali": "Eppu Normaalin", "Juice Leskinen": "Juice Leskisen", "Irwin Goodman": "Irwin Goodmanin",
            "Popeda": "Popedan", "Dingo": "Dingon", "Kaija Koo": "Kaija Koon", "Cheek": "Cheekin", "JVG": "JVG:n",
            "Haloo Helsinki!": "Haloo Helsingin", "PMMP": "PMMP:n", "Katri Helena": "Katri Helenan",
            "Kari Tapio": "Kari Tapion", "Nightwish": "Nightwishin", "HIM": "HIMin", "Anssi Kela": "Anssi Kelan",
            "Yö": "Yön", "Hassisen Kone": "Hassisen Koneen", "Leevi and the Leavings": "Leevi and the Leavingsin",
            "J. Karjalainen": "J. Karjalaisen", "Lordi": "Lordin", "The Rasmus": "The Rasmuksen",
            "Antti Tuisku": "Antti Tuiskun", "ABBA": "ABBAn", "The Beatles": "The Beatlesin", "Queen": "Queenin"}
for a, gen in ARTISTIT.items():
    haku = itunes.get(a, [])
    kaikki = albumit.get(a, [])
    v = [(t, 1 / (i + 2), [], "") for i, t in enumerate(haku)]
    roska = re.compile(r" / |\+|intro|outro|medley|potpuri|encore|spiikki|haastattelu|puhe\b|interview|commentary|skit", re.I)
    v += [(t, 1 / 300, [], "vain albumilla") for t in kaikki if not roska.search(t)]
    v = [x for x in v if not roska.search(x[0])]
    if not v:
        continue
    lisaa("artisti-" + nrm(a).replace(" ", "-"), f"Nimeä {gen} biisi", v,
          "iTunes Suomi: haun järjestys (suosio) ja kaikki albumit",
          "" if kaikki else "Albumien läpikäynti kesken, lista vajaa.")

json.dump(PANKKI, open("pankki.json", "w"), ensure_ascii=False, indent=1)

# ---------------- Pelin tiedosto ----------------
POIS = {"elain", "numero", "vuodenaika", "vari", "paikka", "yo", "festarit"}   # vastauslista voi jäädä vajaaksi


def tunniste(nimi):
    h = 2166136261
    for c in nrm(nimi).encode():
        h = ((h ^ c) * 16777619) & 0xFFFFFFFF
    n, out = h, ""
    while n:
        n, r = divmod(n, 36)
        out = "0123456789abcdefghijklmnopqrstuvwxyz"[r] + out
    return out or "0"


peli = []
for q in PANKKI:
    if q["id"] in POIS:
        continue
    idt, nahty, rivit = set(), {}, []
    for x in q["vastaukset"]:          # suosituin ensin: yhteinen alias menee sille
        t = tunniste(x["n"])
        assert t not in idt, (q["id"], x["n"])
        idt.add(t)
        al = [a for a in x["a"] if a not in nahty]
        for a in al:
            nahty[a] = t
        rivit.append([t, x["n"], round(x["o"], 5), "|".join(al)])
    peli.append({"id": q["id"], "k": q["kysymys"], "v": rivit})
ULOS = os.environ.get("HARV_ULOS", "vanha-peli.json")   # vanha yhden tiedoston muoto, ei enää pelissä
json.dump({"kysymykset": peli}, open(ULOS, "w"), ensure_ascii=False, separators=(",", ":"))
print(ULOS, len(peli), "kysymystä", os.path.getsize(ULOS) // 1024, "kt")

# ---------------- Tarkistuslista ----------------
def pros(o):
    return f"{o*100:.1f}".replace(".", ",") + " %"

L = ["# Harvinaisin: kysymyspankki tarkistettavaksi", "",
     "Jokaisesta kysymyksestä: vastausten määrä, ennustetut yleisimmät vastaukset (arvio siitä, kuinka moni pelaaja "
     "vastaisi niin) ja esimerkkejä harvinaisista. Ennuste korvautuu oikeilla vastauksilla sitä mukaa kuin niitä tulee.", "",
     "Tarkista: puuttuuko jokin ilmeinen vastaus, onko listalla väärä vastaus, onko kysymys tylsä.", ""]
A = ["# Liite: kaikki hyväksytyt vastaukset", ""]
L_art = ["## Artistien biisit", "",
         "Samanlaiset kysymykset jokaiselle artistille. Suosio iTunesin haun järjestyksestä, joten joulubiisit ovat nyt "
         "kärjessä (esim. Haloo Helsinki!). Hyväksytyt vastaukset ovat artistin kaikki iTunesista löytyvät biisit.", ""]
for i, q in enumerate(PANKKI, 1):
    v = q["vastaukset"]
    if q["id"].startswith("artisti"):
        L_art += [f"{i}. {q['kysymys']}: {len(v)} biisiä. Yleisimmät: " + ", ".join(f"{x['n']} {pros(x['o'])}" for x in v[:5])
                  + ". Harvinaisia: " + ", ".join(x["n"] for x in v[len(v)//2::max(1, len(v)//8)][:4]) + "."
                  + (" " + q["huom"] if q["huom"] else ""), ""]
        A += [f"## {i}. {q['kysymys']}", "", ", ".join(x["n"] for x in v) + ".", ""]
        continue
    L += [f"## {i}. {q['kysymys']}", "", f"{len(v)} vastausta. Lähde: {q['lahde']}.", ""]
    if q["huom"]:
        L += [q["huom"], ""]
    L.append("Yleisimmät: " + ", ".join(f"{x['n']} {pros(x['o'])}" + (f" ({x['m']})" if x["m"] and q["id"] in ("euroviisut",) else "")
                                    for x in v[:8]) + ".")
    harv = v[len(v) // 2::max(1, len(v) // 12)][:6]
    L += ["", "Harvinaisia: " + ", ".join(x["n"] + (f" ({x['m']})" if x["m"] and not q["id"].startswith("artisti") else "") for x in harv) + ".", ""]
    kasin = [x["n"] for x in v if x["m"] == "lisätty käsin"]
    if kasin:
        L += ["Lisätty käsin: " + ", ".join(kasin) + ".", ""]
    A += [f"## {i}. {q['kysymys']}", "", ", ".join(x["n"] + (f" ({x['m']})" if x["m"] and not q["id"].startswith("artisti") else "") for x in v) + ".", ""]
open("tarkistus.md", "w").write("\n".join(L + L_art))
open("liite-vastaukset.md", "w").write("\n".join(A))
print(len(PANKKI), "kysymystä")
for q in PANKKI:
    print(f"{q['id']:28} {len(q['vastaukset']):4}  " + ", ".join(f"{x['n']} {x['o']*100:.0f}%" for x in q["vastaukset"][:5]))
