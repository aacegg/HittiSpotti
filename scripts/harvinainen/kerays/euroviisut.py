"""Harvinaisimman keruu: euroviisut ja laulukilpailut.

    python3 scripts/harvinainen/kerays/euroviisut.py

Lähteet (en.wikipedia raakateksti, Wikidata):
  - List of Eurovision Song Contest entries (1956–2003) ja (2004–present)
  - Uuden Musiikin Kilpailu 2012–2026, Finland in the Eurovision Song Contest <vuosi>
  - Melodifestivalen <vuosi>
  - List of Junior Eurovision Song Contest entries
  - List of Eurovision Song Contest host cities
Suosio: Wikidatan sitelinks (esittäjä ja kappale), sijoitus, tuoreus,
Suomi-painotus ja muutama käsikorjaus.
Tulos: scripts/harvinainen/data/kerays/euroviisut.json
"""
import json, os, re, sys, urllib.parse
from collections import defaultdict

HAKEMISTO = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HAKEMISTO))
import wd  # noqa: E402

ULOS = os.path.join(os.path.dirname(HAKEMISTO), "data", "kerays", "euroviisut.json")
LAHTEET = set()


# ---------------------------------------------------------------- haku

def raaka(sivu, _syv=0):
    """en.wikipedian sivun wikiteksti (index.php?action=raw), välimuistissa. None jos sivua ei ole."""
    import hashlib, time, urllib.request, urllib.error
    u = "https://en.wikipedia.org/w/index.php?" + urllib.parse.urlencode({"title": sivu, "action": "raw"})
    p = os.path.join(wd.VM, hashlib.sha1(u.encode()).hexdigest() + ".json")
    if os.path.exists(p):
        t = json.load(open(p))["t"]
    else:
        t = None
        for yritys in range(5):
            try:
                req = urllib.request.Request(u, headers={"User-Agent": wd.UA})
                with urllib.request.urlopen(req, timeout=60) as r:
                    t = r.read().decode("utf-8")
                break
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    t = ""
                    break
                time.sleep(5 * (yritys + 1))
            except Exception:
                time.sleep(5 * (yritys + 1))
        if t is None:
            print("haku epäonnistui", sivu)
            return None
        json.dump({"t": t}, open(p, "w"))
        time.sleep(0.7)
    m = re.match(r"\s*#REDIRECT\s*\[\[([^\]|#]+)", t or "", re.I)
    if m and _syv < 3:
        return raaka(m.group(1).strip(), _syv + 1)
    if not t:
        return None
    LAHTEET.add("en.wikipedia: " + sivu)
    return t


def qidt(otsikot):
    """en-wikin otsikot -> Wikidata-id (artikkelin nimen perusteella; uudelleenohjaukset jäävät ilman)."""
    tulos = {}
    ots = sorted({o[0].upper() + o[1:] for o in otsikot if o})
    for i in range(0, len(ots), 200):
        osa = ots[i:i + 200]
        vals = " ".join('"%s"@en' % o.replace("\\", "\\\\").replace('"', '\\"') for o in osa)
        r = wd.sparql("""SELECT ?t ?x WHERE { VALUES ?t { %s } ?a schema:name ?t;
              schema:isPartOf <https://en.wikipedia.org/>; schema:about ?x. }""" % vals)
        for x in r:
            tulos[x["t"]] = x["x"].rsplit("/", 1)[1]
    return {o: tulos[o[0].upper() + o[1:]] for o in otsikot if o and (o[0].upper() + o[1:]) in tulos}


def wd_tiedot(qt):
    """Q-id -> {"s": sitelinks, "fi": fi-wikin otsikko tai None, "fil": fi-label}."""
    tulos = {}
    qt = sorted(set(qt))
    for i in range(0, len(qt), 150):
        osa = qt[i:i + 150]
        r = wd.sparql("""SELECT ?x ?s ?fi ?fil WHERE { VALUES ?x { %s } ?x wikibase:sitelinks ?s.
          OPTIONAL { ?a schema:about ?x; schema:isPartOf <https://fi.wikipedia.org/>; schema:name ?fi. }
          OPTIONAL { ?x rdfs:label ?fil. FILTER(LANG(?fil)="fi") } }""" % " ".join("wd:" + q for q in osa))
        for x in r:
            q = x["x"].rsplit("/", 1)[1]
            tulos[q] = {"s": int(x["s"]), "fi": x.get("fi"), "fil": x.get("fil")}
    LAHTEET.add("Wikidata SPARQL (sitelinks)")
    return tulos


# ---------------------------------------------------------------- wikiteksti

def poista_viitteet(s):
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    s = re.sub(r"<ref[^>/]*/>", "", s)
    s = re.sub(r"<ref[^>]*>.*?</ref>", "", s, flags=re.S)
    return s


def _malline(m):
    osat = m.group(1).split("|")
    nimi = osat[0].strip().lower()
    arg = [o for o in osat[1:] if "=" not in o or o.strip().startswith("[[")]
    nimetyt = dict(o.split("=", 1) for o in osat[1:] if "=" in o and not o.strip().startswith("[["))
    if nimi in ("lang", "lang-x"):
        return arg[1] if len(arg) > 1 else ""
    if nimi.startswith("lang-") or nimi in ("transl", "transliteration"):
        return arg[-1] if arg else ""
    if nimi in ("nowrap", "small", "big", "nobold", "noitalic", "smaller", "nobr", "resize", "center"):
        return arg[-1] if arg else ""
    if nimi in ("ill", "interlanguage link", "illm", "interlanguage link multi"):
        return "\x01" + (nimetyt.get("lt") or (arg[0] if arg else "")) + "\x02" + (arg[0] if arg else "")
    if nimi in ("hlist", "flatlist", "plainlist", "ubl", "unbulleted list"):
        return ", ".join(a.strip() for a in arg)
    if nimi in ("abbr", "tooltip"):
        return arg[0] if arg else ""
    if nimi in ("n/a", "na"):
        return ("N/A " + arg[0]) if arg else "N/A"
    if nimi in ("feat.", "feat", "ft."):
        return " feat. "
    if nimi in ("snd", "spaced ndash", "ndash"):
        return " – "
    if nimi in ("esc", "esccnty", "flagicon"):
        return "\x03" + (arg[0] if arg else "") + "\x03"
    if nimi in ("escyr",):
        return arg[0] if arg else ""
    if nimi in ("sortname",):
        return " ".join(arg[:2])
    if nimi in ("sort",):
        return arg[-1] if arg else ""
    return ""


def mallineet(s):
    s = re.sub(r"\[\[[^\[\]]*\]\]", lambda m: m.group().replace("|", "\x04"), s)
    for _ in range(10):
        uusi = re.sub(r"\{\{([^{}]*)\}\}", _malline, s)
        if uusi == s:
            break
        s = uusi
    return s.replace("\x04", "|")


def jaa_ylataso(s, erotin):
    """Jakaa merkkijonon erottimen kohdalta vain mallineiden ja linkkien ulkopuolella."""
    out, syv, alku, i = [], 0, 0, 0
    while i < len(s):
        if s.startswith("{{", i) or s.startswith("[[", i):
            syv += 1; i += 2; continue
        if s.startswith("}}", i) or s.startswith("]]", i):
            syv = max(0, syv - 1); i += 2; continue
        if syv == 0 and any(s.startswith(e, i) for e in erotin):
            out.append(s[alku:i]); i += 2; alku = i; continue
        i += 1
    out.append(s[alku:])
    return out


def linkit(s):
    """Solun linkkien kohteet ja näyttönimet: [(kohde, nimi)]."""
    s = mallineet(poista_viitteet(s))
    out = []
    for m in re.finditer(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]|\x01([^\x02]*)\x02([^\x01\x02\[\]|,]*)", s):
        if m.group(1) is not None:
            kohde = m.group(1).strip().replace("_", " ")
            if ":" in kohde and kohde.split(":")[0].lower() in ("file", "image", "category"):
                continue
            out.append((kohde, (m.group(2) or m.group(1)).strip().replace("_", " ")))
        else:
            out.append((m.group(4).strip(), m.group(3).strip()))
    return out


def teksti(s):
    s = mallineet(poista_viitteet(s))
    s = re.sub(r"\x01([^\x02]*)\x02[^\x01\x02\[\]|,]*", r"\1", s)
    s = re.sub(r"\[\[(?:[^\]|]+\|)?([^\]]+)\]\]", r"\1", s)
    s = re.sub(r"\[https?://\S+\s*([^\]]*)\]", r"\1", s)
    s = re.sub(r"<br\s*/?>", ", ", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = s.replace("'''", "").replace("''", "").replace("&nbsp;", " ").replace("&amp;", "&")
    return re.sub(r"\s+", " ", s).strip()


def solut(rivi):
    """Taulukon rivin solut (raakana) listana."""
    out = []
    for r in rivi.split("\n"):
        if not r or r[0] not in "|!" or r.startswith("|}") or r.startswith("|+"):
            continue
        r = r[1:]
        osat = jaa_ylataso(r, ("||", "!!"))
        for o in osat:
            out.append(o)
    # attribuutit pois: 'bgcolor="gold" | 1' -> '1'
    puhd = []
    for o in out:
        m = re.match(r'^\s*((?:[a-z-]+\s*=\s*("[^"]*"|\S+)\s*)+)\|(?!\|)(.*)$', o, re.S)
        if m and "[[" not in m.group(1) and "{{" not in m.group(1):
            attr, o = m.group(1), m.group(3)
        else:
            attr = ""
        puhd.append((o.strip(), attr))
    return puhd


def _span(attr, nimi):
    m = re.search(nimi + r'\s*=\s*"?(\d+)', attr or "")
    return int(m.group(1)) if m else 1


def taulukot(s):
    """Wikitaulukot: [(otsikko, sarakkeet, [rivit solulistoina], alkukohta)].
    Otsakerivit yhdistetään (colspan), datarivien rowspan kopioidaan alas."""
    out = []
    for m in re.finditer(r"\n\{\|(.*?)\n\|\}", s, re.S):
        runko = m.group(1)
        otsikko = ""
        mo = re.search(r"\n\|\+(.*)", runko)
        if mo:
            otsikko = mo.group(1)
        rivit = re.split(r"\n\|-[^\n]*", runko)
        otsakkeet, data = [], []
        odottaa = {}  # sarake -> (solu, jäljellä)
        for r in rivit:
            rr = [x for x in r.split("\n") if x.strip() and x[0] in "|!" and not x.startswith("|+")]
            if not rr:
                continue
            c = solut(r)
            if not c:
                continue
            if not data and all(x.startswith("!") for x in rr) and not re.search(r'scope\s*=\s*"?row', r):
                otsakkeet.append(c)
                continue
            # rowspan
            rivi_, i, jono = [], 0, list(c)
            while jono or i in odottaa:
                if i in odottaa:
                    solu, n = odottaa[i]
                    rivi_.append(solu)
                    if n <= 1:
                        del odottaa[i]
                    else:
                        odottaa[i] = (solu, n - 1)
                else:
                    solu = jono.pop(0)
                    rs = _span(solu[1], "rowspan")
                    for _ in range(_span(solu[1], "colspan")):
                        rivi_.append(solu)
                        if rs > 1:
                            odottaa[len(rivi_) - 1] = (solu, rs - 1)
                i = len(rivi_)
            data.append(rivi_)
        sarakkeet = []
        if otsakkeet:
            ylin = otsakkeet[0]
            alemmat = [x for rivi_ in otsakkeet[1:] for x in rivi_]
            for solu in ylin:
                cs = _span(solu[1], "colspan")
                if cs > 1 and alemmat:
                    for _ in range(cs):
                        sarakkeet.append(teksti(alemmat.pop(0)[0]) if alemmat else teksti(solu[0]))
                else:
                    sarakkeet.extend([teksti(solu[0])] * cs)
        out.append((otsikko, sarakkeet, data, m.start()))
    return out


def sarake(sarakkeet, *nimet):
    for i, s in enumerate(sarakkeet):
        for n in nimet:
            if s.lower().startswith(n.lower()):
                return i
    return None


# ---------------------------------------------------------------- Euroviisut

def maa_solusta(raaka_solu):
    m = re.search(r"\{\{\s*(?:Esc|Esccnty)\s*\|([^|}]+)", raaka_solu, re.I)
    return m.group(1).strip() if m else None


def sijoitus(solu):
    t = teksti(solu)
    if "DNQ" in t or "N/A" in t or not t:
        return None
    m = re.search(r"\d+", t)
    return int(m.group()) if m else None


def kappaleen_nimi(raaka_solu):
    """'"{{lang|..|[[X|Y]]}}" {{small|(...)}}' -> (nimi, linkin kohde, lisänimet)."""
    s = poista_viitteet(raaka_solu)
    lk = linkit(s)
    t = teksti(s)
    m = re.match(r'^\s*"(.+?)"\s*(.*)$', t)
    nimi, loput = (m.group(1), m.group(2)) if m else (t, "")
    lisat = []
    for x in re.findall(r"\(([^()]*)\)", loput):
        x = x.strip().strip('"')
        if x and not re.search(r"[\u0370-\u03ff\u0400-\u04ff\u0530-\u058f\u0590-\u05ff\u10a0-\u10ff]", x):
            lisat.append(x)
    kohde = lk[0][0] if lk else None
    return nimi.strip(), kohde, lisat


def esittajat(raaka_solu):
    lk = linkit(raaka_solu)
    return teksti(raaka_solu), lk


def euroviisut():
    rivit = []
    for sivu in ("List of Eurovision Song Contest entries (1956–2003)",
                 "List of Eurovision Song Contest entries (2004–present)"):
        s = raaka(sivu)
        loppu = len(s)
        for merkki in ("== Withdrawn and disqualified entries ==",):
            if merkki in s:
                loppu = s.index(merkki)
        v2020 = s.find("=== Eurovision Song Contest 2020 ===")
        for otsikko, sar, data, kohta in taulukot(s):
            mv = re.search(r"Eurovision Song Contest (\d{4})", otsikko)
            karsinta = "Kvalifikacija" in otsikko or "Qualifying" in otsikko
            if mv:
                vuosi = int(mv.group(1))
            elif "Kvalifikacija" in otsikko:
                vuosi = 1993
            else:
                continue
            if kohta > loppu and not (v2020 >= 0 and kohta > v2020 and vuosi == 2020):
                continue
            iM, iA, iS, iL, iP = (sarake(sar, "Country"), sarake(sar, "Artist"), sarake(sar, "Song"),
                                  sarake(sar, "Language"), sarake(sar, "Placing", "Place"))
            if None in (iM, iA, iS):
                print("ohitetaan taulukko", otsikko[:60], sar)
                continue
            for c in data:
                if len(c) < len(sar):
                    continue
                maa = maa_solusta(c[iM][0])
                if not maa:
                    continue
                esit, esl = esittajat(c[iA][0])
                kpl, kplk, lisat = kappaleen_nimi(c[iS][0])
                sij = sijoitus(c[iP][0]) if iP is not None else None
                if iP is not None and c[iP][1] and "gold" in c[iP][1]:
                    sij = 1
                rivit.append({"vuosi": vuosi, "maa": maa, "esittaja": esit, "esl": esl, "kpl": kpl, "kplk": kplk,
                              "kpl_lisat": lisat, "kieli": teksti(c[iL][0]) if iL is not None else "",
                              "sij": sij, "dnq": iP is not None and "DNQ" in teksti(c[iP][0]),
                              "karsinta": karsinta, "peruttu": vuosi == 2020})
    return rivit


# ---------------------------------------------------------------- apurit

def nrm(s):
    import unicodedata
    s = unicodedata.normalize("NFD", str(s).lower().replace("&", " ja "))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def ilman_tark(t):
    """'Nemo (singer)' -> 'Nemo'."""
    return re.sub(r"\s*\([^)]*\)$", "", t or "").strip()


def ja_muodot(nimi):
    out = [nimi]
    if " and " in nimi:
        out.append(nimi.replace(" and ", " ja "))
        out.append(nimi.replace(" and ", " & "))
    if " ja " in nimi:
        out.append(nimi.replace(" ja ", " and "))
    if " feat. " in nimi:
        out.append(nimi.split(" feat. ")[0])
        out.append(nimi.replace(" feat. ", " & "))
    return out


def rivi(n, aliakset, s, tagit):
    n = n.strip()
    nahty, a = {nrm(n)}, []
    for x in aliakset:
        x = (x or "").strip()
        if x and nrm(x) and nrm(x) not in nahty:
            nahty.add(nrm(x))
            a.append(x)
    r = {"n": n}
    if a:
        r["a"] = a
    r["s"] = round(max(s, 0.01), 2)
    r["t"] = sorted(set(tagit))
    return r


def tallenna(listat, kysymykset):
    d = {"aihe": "euroviisut", "lahteet": sorted(LAHTEET), "listat": listat, "kysymykset": kysymykset}
    os.makedirs(os.path.dirname(ULOS), exist_ok=True)
    tmp = ULOS + ".tmp"
    json.dump(d, open(tmp, "w"), ensure_ascii=False, indent=1)
    os.replace(tmp, ULOS)
    print(f"tallennettu {ULOS}: {len(listat)} listaa, {len(kysymykset)} kysymystä")
if __name__ == "__main__" and "--testi" in sys.argv:
    r = euroviisut()
    print(len(r))
    from collections import Counter
    print(Counter(x["vuosi"] for x in r))
    for x in r[:3] + [y for y in r if y["maa"] == "Finland"][-8:] + [y for y in r if y["sij"] == 1][-5:]:
        print(x)


# Maat: Esc-mallineen nimi -> (suomeksi, Wikidata-id, genetiivi, muut nimet).
# Id:t ja suomenkieliset nimet Wikidatasta (haettu SPARQLilla), genetiivit ja
# arkikieliset muodot käsin.
MAAT = {
    "Germany": ("Saksa", "Q183", "Saksan", ["Germany", "Länsi-Saksa", "Deutschland"]),
    "France": ("Ranska", "Q142", "Ranskan", ["France"]),
    "Belgium": ("Belgia", "Q31", "Belgian", ["Belgium"]),
    "United Kingdom": ("Iso-Britannia", "Q145", "Ison-Britannian",
                       ["Yhdistynyt kuningaskunta", "United Kingdom", "UK", "Britannia", "Englanti", "Great Britain"]),
    "Switzerland": ("Sveitsi", "Q39", "Sveitsin", ["Switzerland"]),
    "Netherlands": ("Alankomaat", "Q55", "Alankomaiden", ["Hollanti", "Netherlands", "The Netherlands", "Holland"]),
    "Sweden": ("Ruotsi", "Q34", "Ruotsin", ["Sweden", "Sverige"]),
    "Norway": ("Norja", "Q20", "Norjan", ["Norway", "Norge"]),
    "Spain": ("Espanja", "Q29", "Espanjan", ["Spain", "España"]),
    "Finland": ("Suomi", "Q33", "Suomen", ["Finland"]),
    "Austria": ("Itävalta", "Q40", "Itävallan", ["Austria", "Österreich"]),
    "Ireland": ("Irlanti", "Q27", "Irlannin", ["Ireland", "Irlannin tasavalta"]),
    "Portugal": ("Portugali", "Q45", "Portugalin", ["Portugal"]),
    "Denmark": ("Tanska", "Q35", "Tanskan", ["Denmark", "Danmark"]),
    "Italy": ("Italia", "Q38", "Italian", ["Italy"]),
    "Israel": ("Israel", "Q801", "Israelin", []),
    "Greece": ("Kreikka", "Q41", "Kreikan", ["Greece"]),
    "Cyprus": ("Kypros", "Q229", "Kyproksen", ["Cyprus", "Kyproksen tasavalta"]),
    "Luxembourg": ("Luxemburg", "Q32", "Luxemburgin", ["Luxembourg"]),
    "Malta": ("Malta", "Q233", "Maltan", []),
    "Iceland": ("Islanti", "Q189", "Islannin", ["Iceland", "Ísland"]),
    "Turkey": ("Turkki", "Q43", "Turkin", ["Turkey", "Türkiye"]),
    "Croatia": ("Kroatia", "Q224", "Kroatian", ["Croatia", "Hrvatska"]),
    "Estonia": ("Viro", "Q191", "Viron", ["Estonia", "Eesti"]),
    "Slovenia": ("Slovenia", "Q215", "Slovenian", []),
    "Poland": ("Puola", "Q36", "Puolan", ["Poland", "Polska"]),
    "Yugoslavia": ("Jugoslavia", "Q36704", "Jugoslavian", ["Yugoslavia"]),
    "Lithuania": ("Liettua", "Q37", "Liettuan", ["Lithuania"]),
    "Latvia": ("Latvia", "Q211", "Latvian", []),
    "Monaco": ("Monaco", "Q235", "Monacon", []),
    "Romania": ("Romania", "Q218", "Romanian", []),
    "Russia": ("Venäjä", "Q159", "Venäjän", ["Russia"]),
    "Albania": ("Albania", "Q222", "Albanian", []),
    "Ukraine": ("Ukraina", "Q212", "Ukrainan", ["Ukraine"]),
    "Moldova": ("Moldova", "Q217", "Moldovan", ["Moldavia"]),
    "Bosnia and Herzegovina": ("Bosnia ja Hertsegovina", "Q225", "Bosnia ja Hertsegovinan",
                               ["Bosnia and Herzegovina", "Bosnia", "Bosnia-Hertsegovina"]),
    "Macedonia": ("Pohjois-Makedonia", "Q221", "Pohjois-Makedonian", ["North Macedonia", "Makedonia", "Macedonia"]),
    "North Macedonia": ("Pohjois-Makedonia", "Q221", "Pohjois-Makedonian", ["North Macedonia", "Makedonia", "Macedonia"]),
    "Armenia": ("Armenia", "Q399", "Armenian", []),
    "Georgia": ("Georgia", "Q230", "Georgian", ["Gruusia"]),
    "Serbia": ("Serbia", "Q403", "Serbian", []),
    "Azerbaijan": ("Azerbaidžan", "Q227", "Azerbaidžanin", ["Azerbaijan", "Azerbaidzan", "Azerbaidshan"]),
    "Hungary": ("Unkari", "Q28", "Unkarin", ["Hungary"]),
    "Belarus": ("Valko-Venäjä", "Q184", "Valko-Venäjän", ["Belarus", "Valkovenäjä"]),
    "San Marino": ("San Marino", "Q238", "San Marinon", []),
    "Bulgaria": ("Bulgaria", "Q219", "Bulgarian", []),
    "Montenegro": ("Montenegro", "Q236", "Montenegron", []),
    "Czech Republic": ("Tšekki", "Q213", "Tšekin", ["Czech Republic", "Czechia", "Tsekki", "Tšekin tasavalta"]),
    "Czechia": ("Tšekki", "Q213", "Tšekin", ["Czech Republic", "Czechia", "Tsekki", "Tšekin tasavalta"]),
    "Australia": ("Australia", "Q408", "Australian", []),
    "Slovakia": ("Slovakia", "Q214", "Slovakian", []),
    "Andorra": ("Andorra", "Q228", "Andorran", []),
    "Serbia and Montenegro": ("Serbia ja Montenegro", "Q37024", "Serbia ja Montenegron", ["Serbia and Montenegro"]),
    "Morocco": ("Marokko", "Q1028", "Marokon", ["Morocco"]),
}

KIELET = {  # lähteen kieli -> (tagi, suomeksi kysymykseen)
    "Finnish": ("k-fi", "suomenkielinen"), "Swedish": ("k-sv", "ruotsinkielinen"),
    "French": ("k-fr", "ranskankielinen"), "German": ("k-de", "saksankielinen"),
    "Italian": ("k-it", "italiankielinen"), "Spanish": ("k-es", "espanjankielinen"),
    "Dutch": ("k-nl", "hollanninkielinen"), "Portuguese": ("k-pt", "portugalinkielinen"),
    "Greek": ("k-el", "kreikankielinen"), "Norwegian": ("k-no", "norjankielinen"),
    "Danish": ("k-da", "tanskankielinen"), "Hebrew": ("k-he", "hepreankielinen"),
    "Turkish": ("k-tr", "turkinkielinen"), "English": ("k-en", "englanninkielinen"),
}

# Suomessa erityisen tunnetut (käsikorjaus suosioon): esittäjän linkin kohde tai näyttönimi
TUNNETUT_ESITTAJAT = {
    "Lordi": 6, "Käärijä": 6, "Loreen": 5, "ABBA": 6, "Måneskin": 5, "Alexander Rybak": 3,
    "Conchita Wurst": 3, "Måns Zelmerlöw": 3, "Céline Dion": 3, "Johnny Logan (singer)": 3,
    "Carola Häggkvist": 3, "Netta": 2.5, "Duncan Laurence": 2.5, "Kalush Orchestra": 2,
    "Nemo (singer)": 2, "Verka Serduchka": 2.5, "Ruslana": 2, "Lena Meyer-Landrut": 2,
    "Dana International": 2, "Marija Šerifović": 2, "Baby Lasagna": 2.5, "Joost Klein": 2,
    "Go A": 2, "Go_A": 2, "Daði Freyr": 2, "Cornelia Jakobs": 2, "Mahmood": 1.5,
    "Olivia Newton-John": 1.5, "Cliff Richard": 1.5, "Bonnie Tyler": 1.5, "t.A.T.u.": 1.5,
    "Engelbert Humperdinck": 1.3, "Brotherhood of Man": 1.5, "Bucks Fizz": 1.5, "Nicole (German singer)": 1.5,
    "Teach-In": 1.3, "Sertab Erener": 1.5, "Helena Paparizou": 1.5, "Dima Bilan": 1.5, "Eric Saade": 1.5,
    "Danny Saucedo": 1.3, "Sanna Nielsen": 1.3, "Frans (singer)": 1.3, "Benjamin Ingrosso": 1.3,
    "John Lundvik": 1.3, "The Rasmus": 3, "Blind Channel": 2.5, "Erika Vikman": 3, "Windows95man": 2.5,
    "Teemu Keisteri": 2.5, "Krista Siegfrids": 1.5, "Saara Aalto": 2, "Paula Koivuniemi": 1.5,
    "Kirka": 2, "Katri Helena": 2, "Vesa-Matti Loiri": 2, "Marion Rung": 2, "Darude": 2,
    "Pete Parkkonen": 2.5, "Linda Lampenius": 2.5, "JJ (singer)": 1.5, "Dara (Bulgarian singer)": 1.5,
    "KEiiNO": 1.5, "Keiino": 1.5, "Little Big (band)": 1.3, "Tommy Körberg": 1.2,
    "Sandie Shaw": 1.3, "Lulu (singer)": 1.3, "France Gall": 1.3, "Gigliola Cinquetti": 1.3,
    "Domenico Modugno": 1.5, "Julio Iglesias": 1.5, "Nana Mouskouri": 1.3, "Vicky Leandros": 1.3,
    "Dschinghis Khan": 1.5, "Katrina and the Waves": 1.5, "Secret Garden (duo)": 1.3,
}
TUNNETUT_KAPPALEET = {  # kappaleen nimi (nrm) -> kerroin
    "waterloo": 4, "euphoria": 4, "tattoo": 3, "hard rock hallelujah": 4, "cha cha cha": 4,
    "zitti e buoni": 3, "arcade": 2.5, "fairytale": 2.5, "heroes": 2, "toy": 2, "rise like a phoenix": 2,
    "think about things": 2, "nel blu dipinto di blu": 2, "volare": 2, "dancing lasha tumbai": 2,
    "rim tim tagi dim": 2, "europapa": 2, "the code": 1.5, "stefania": 1.5, "shum": 1.5,
    "satellite": 1.5, "hold me now": 1.5, "ein bisschen frieden": 1.5, "dschinghis khan": 1.5,
    "save your kisses for me": 1.5, "making your mind up": 1.5, "love shine a light": 1.5,
    "ne partez pas sans moi": 1.5, "puppet on a string": 1.5, "diva": 1.3, "molitva": 1.3,
    "wild dances": 1.3, "running scared": 1.3, "only teardrops": 1.3, "hallelujah": 1.3,
    "what s another year": 1.3, "spirit in the sky": 1.5, "wasted love": 1.5, "bangaranga": 1.3,
    "jezebel": 2, "dark side": 2, "ich komme": 3, "no rules": 2, "liekinheitin": 3, "look away": 1.5,
    "aina mun pitaa": 2, "monsters": 1.5, "sing it away": 1.5, "fly on the wings of love": 1.3,
    "insieme 1992": 1.3, "rock me": 1.3, "j ai cherche": 1.3, "soldi": 1.5, "fuego": 1.5,
    "kuula": 1.5, "tipi tii": 1.5, "nuku pommiin": 1.5, "la det swinge": 1.3, "diggi loo diggi ley": 1.5,
}


def kerroin_sij(r):
    s = r["sij"]
    if s == 1:
        return 3.0
    if s and s <= 3:
        return 1.8
    if s and s <= 5:
        return 1.4
    if s and s <= 10:
        return 1.15
    if r["dnq"] or r["karsinta"]:
        return 0.8
    return 1.0


def kerroin_aika(v):
    if v >= 2020:
        return 1.6
    if v >= 2010:
        return 1.35
    if v >= 2000:
        return 1.15
    if v >= 1970:
        return 1.0
    return 0.85


def kerroin_maa(maa):
    return {"Finland": 4.0, "Sweden": 1.6, "Norway": 1.3, "Estonia": 1.3, "Denmark": 1.2,
            "Iceland": 1.2}.get(maa, 1.0)


def rakenna_euroviisut(listat, kysymykset):
    E = euroviisut()
    # Wikidata: esittäjien ja kappaleiden sitelinks
    otsikot = set()
    for r in E:
        otsikot.update(k for k, _ in r["esl"])
        if r["kplk"]:
            otsikot.add(r["kplk"])
    Q = qidt(otsikot)
    T = wd_tiedot(Q.values())
    print(f"euroviisut: {len(E)} kilpailukappaletta, {len(Q)}/{len(otsikot)} linkkiä Wikidatassa")

    def wdt(otsikko):
        return T.get(Q.get(otsikko), {"s": 0, "fi": None, "fil": None})

    # --- kappaleet
    kpl = {}
    for r in E:
        mt = MAAT[r["maa"]]
        sl = wdt(r["kplk"])["s"] if r["kplk"] else 0
        asl = max([wdt(k)["s"] for k, _ in r["esl"]] or [0])
        s = (sl + 0.4 * asl + 2) * kerroin_sij(r) * kerroin_aika(r["vuosi"]) * kerroin_maa(r["maa"])
        s *= TUNNETUT_KAPPALEET.get(nrm(r["kpl"]), 1.0)
        tagit = [mt[1], "v-%d" % (r["vuosi"] // 10 * 10), "y-%d" % r["vuosi"]]
        if r["sij"] == 1:
            tagit.append("voittaja")
        if r["sij"] and r["sij"] <= 3:
            tagit.append("top3")
        if r["sij"] and r["sij"] <= 5:
            tagit.append("top5")
        if r["sij"] and r["sij"] <= 10:
            tagit.append("top10")
        if r["karsinta"]:
            tagit.append("karsiutui-esikarsinnassa")
        if r["peruttu"]:
            tagit.append("peruttu-2020")
        for kieli in re.split(r",\s*|\s+and\s+", r["kieli"]):
            if kieli.strip() in KIELET:
                tagit.append(KIELET[kieli.strip()][0])
        al = [ilman_tark(r["kpl"]), r["kpl"].replace("!", "")] + r["kpl_lisat"]
        if r["kplk"]:
            al.append(ilman_tark(r["kplk"]))
            w = wdt(r["kplk"])
            al += [ilman_tark(w["fi"]), w["fil"]]
        m = re.match(r"^(.*?)\s*\((.*)\)\s*$", r["kpl"])
        if m:
            al.append(m.group(1))
        avain = nrm(r["kpl"])
        if avain in kpl:
            v = kpl[avain]
            v["s"] = max(v["s"], s) + 0.2 * min(v["s"], s)
            v["t"] += tagit
            v["a"] += al
        else:
            kpl[avain] = {"n": r["kpl"], "a": al, "s": s, "t": tagit}
    listat["euroviisut-kappaleet"] = sorted((rivi(v["n"], v["a"], v["s"], v["t"]) for v in kpl.values()),
                                           key=lambda x: -x["s"])

    # --- esittäjät
    esi = {}
    for r in E:
        mt = MAAT[r["maa"]]
        if len(r["esl"]) == 1:
            avain = "L:" + r["esl"][0][0]
        else:
            avain = "N:" + nrm(r["esittaja"])
        asl = max([wdt(k)["s"] for k, _ in r["esl"]] or [0])
        sl = wdt(r["kplk"])["s"] if r["kplk"] else 0
        s = (asl + 0.4 * sl + 2) * kerroin_sij(r) * kerroin_aika(r["vuosi"]) * kerroin_maa(r["maa"])
        s *= max([TUNNETUT_ESITTAJAT.get(k, 1.0) for k, _ in r["esl"]] + [TUNNETUT_ESITTAJAT.get(r["esittaja"], 1.0)])
        tagit = [mt[1], "v-%d" % (r["vuosi"] // 10 * 10)]
        if r["sij"] == 1:
            tagit.append("voittaja")
        if r["sij"] and r["sij"] <= 3:
            tagit.append("top3")
        if r["sij"] and r["sij"] <= 10:
            tagit.append("top10")
        nimi = r["esittaja"]
        if r["maa"] == "Finland":
            nimi = nimi.replace(" and ", " ja ")
        al = ja_muodot(r["esittaja"])
        for k, nayt in r["esl"]:
            al += [nayt, ilman_tark(k)]
            w = wdt(k)
            al += [ilman_tark(w["fi"]), w["fil"]]
        if avain in esi:
            v = esi[avain]
            v["s"] = max(v["s"], s) + 0.3 * min(v["s"], s)
            v["t"] += tagit
            v["a"] += al + [v["n"]]
            if r["vuosi"] >= v["v"]:
                v["n"], v["v"] = nimi, r["vuosi"]
        else:
            esi[avain] = {"n": nimi, "a": al, "s": s, "t": tagit, "v": r["vuosi"]}
    # yhdistä rivit, joilla sama näyttönimi (esim. linkitön ja linkillinen)
    yhd = {}
    for v in esi.values():
        k = nrm(v["n"])
        if k in yhd:
            yhd[k]["s"] = max(yhd[k]["s"], v["s"]) + 0.3 * min(yhd[k]["s"], v["s"])
            yhd[k]["t"] += v["t"]
            yhd[k]["a"] += v["a"]
        else:
            yhd[k] = v
    listat["euroviisut-esittajat"] = sorted((rivi(v["n"], v["a"], v["s"], v["t"]) for v in yhd.values()),
                                           key=lambda x: -x["s"])

    # --- maat
    osall = defaultdict(set)
    for r in E:
        if not r["karsinta"] and not r["peruttu"]:
            osall[MAAT[r["maa"]][1]].add(r["vuosi"])
    voitot = defaultdict(int)
    for r in E:
        if r["sij"] == 1:
            voitot[MAAT[r["maa"]][1]] += 1
    tutut = {"Q33": 5, "Q34": 4, "Q20": 2.5, "Q191": 2.5, "Q35": 2, "Q189": 2, "Q183": 2, "Q145": 2,
             "Q38": 2, "Q212": 2, "Q142": 1.5, "Q27": 1.5, "Q801": 1.3, "Q408": 1.3, "Q159": 1.3}
    maat = {}
    for en, (fi, q, gen, al) in MAAT.items():
        if q not in osall:
            continue
        s = (len(osall[q]) + 5 * voitot[q] + 5) * tutut.get(q, 1.0)
        if q in maat:
            maat[q]["a"] += [en] + al
        else:
            maat[q] = {"n": fi, "a": [en] + al, "s": s, "t": [q] + (["voittajamaa"] if voitot[q] else [])}
    listat["euroviisut-maat"] = sorted((rivi(v["n"], v["a"], v["s"], v["t"]) for v in maat.values()),
                                      key=lambda x: -x["s"])

    # --- kysymykset
    K = kysymykset
    K.append({"id": "euroviisut-voittaja", "k": "Nimeä Euroviisujen voittaja (esittäjä)",
              "l": "euroviisut-esittajat", "p": "tapahtumat", "e": {"t": [["voittaja"]]}})
    K.append({"id": "euroviisut-voittajakappale", "k": "Nimeä euroviisujen voittajakappale",
              "l": "euroviisut-kappaleet", "p": "tapahtumat", "e": {"t": [["voittaja"]]}})
    K.append({"id": "euroviisut-maa", "k": "Nimeä maa, joka on osallistunut Euroviisuihin",
              "l": "euroviisut-maat", "p": "tapahtumat"})
    K.append({"id": "euroviisut-kappale", "k": "Nimeä euroviisukappale",
              "l": "euroviisut-kappaleet", "p": "tapahtumat"})
    K.append({"id": "euroviisut-esittaja", "k": "Nimeä euroviisuesiintyjä",
              "l": "euroviisut-esittajat", "p": "tapahtumat"})
    K.append({"id": "euroviisut-top3-kappale", "k": "Nimeä kappale, joka sijoittui Euroviisuissa kolmen parhaan joukkoon",
              "l": "euroviisut-kappaleet", "p": "tapahtumat", "e": {"t": [["top3"]]}})
    K.append({"id": "euroviisut-top3-esittaja", "k": "Nimeä esittäjä, joka on sijoittunut Euroviisuissa kolmen parhaan joukkoon",
              "l": "euroviisut-esittajat", "p": "tapahtumat", "e": {"t": [["top3"]]}})
    for vk in range(1950, 2030, 10):
        K.append({"id": f"euroviisut-kappale-{vk}", "k": f"Nimeä {vk}-luvun euroviisukappale",
                  "l": "euroviisut-kappaleet", "p": "tapahtumat", "e": {"t": [[f"v-{vk}"]]}})
    for vk in range(1950, 2030, 10):
        K.append({"id": f"euroviisut-esittaja-{vk}", "k": f"Nimeä {vk}-luvulla Euroviisuissa esiintynyt artisti",
                  "l": "euroviisut-esittajat", "p": "tapahtumat", "e": {"t": [[f"v-{vk}"]]}})
    for en, (tagi, fi) in KIELET.items():
        if tagi == "k-en":
            continue
        K.append({"id": f"euroviisut-kieli-{tagi[2:]}", "k": f"Nimeä {fi} euroviisukappale",
                  "l": "euroviisut-kappaleet", "p": "tapahtumat", "e": {"t": [[tagi]]}})
    tehty = set()
    for en, (fi, q, gen, al) in MAAT.items():
        if q in tehty or len(osall.get(q, ())) < 30:
            continue
        tehty.add(q)
        slug = nrm(en).replace(" ", "-")
        K.append({"id": f"euroviisut-edustaja-{slug}", "k": f"Nimeä {gen} euroviisuedustaja",
                  "l": "euroviisut-esittajat", "p": "tapahtumat", "e": {"t": [[q]]}})
        K.append({"id": f"euroviisut-kappale-{slug}", "k": f"Nimeä {gen} euroviisukappale",
                  "l": "euroviisut-kappaleet", "p": "tapahtumat", "e": {"t": [[q]]}})
    return E


def main():
    listat, kysymykset = {}, []
    rakenna_euroviisut(listat, kysymykset)
    tallenna(listat, kysymykset)


if __name__ == "__main__":
    main()
