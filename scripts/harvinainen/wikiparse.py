import re, json, urllib.parse, wd
def linkit(teksti):
    """[[A|B]] ja {{ill|A|fi|C|lt=B}} -> [(en-otsikko tai None, fi-otsikko tai None, näyttönimi)]"""
    out = []
    for m in re.finditer(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]|\{\{(?:ill|interlanguage link)\|([^|}]+)\|fi(?:\|([^|}=]+))?(?:\|lt=([^}]+))?\}\}", teksti, re.I):
        if m.group(1):
            out.append((m.group(1).strip(), None, (m.group(2) or m.group(1)).strip()))
        else:
            en = m.group(3).strip(); fi = (m.group(4) or "").strip() or None
            nimi = (m.group(5) or re.sub(r" \(.*\)", "", en)).strip()
            out.append((en, fi, nimi))
    return out
def en_fi(otsikot):
    """en-wikin otsikot -> fi-wikin otsikot Wikidatan kautta."""
    tulos = {}
    ots = list(otsikot)
    for i in range(0, len(ots), 60):
        osa = ots[i:i+60]
        vals = " ".join("<https://en.wikipedia.org/wiki/%s>" % urllib.parse.quote(o.replace(" ", "_"), safe="(),'!-.") for o in osa)
        r = wd.sparql("""SELECT ?en ?fi WHERE { VALUES ?en {%s} ?en schema:about ?x. ?fi schema:about ?x; schema:isPartOf <https://fi.wikipedia.org/>. }""" % vals)
        for x in r:
            e = urllib.parse.unquote(x["en"].rsplit("/wiki/",1)[1]).replace("_"," ")
            tulos[e] = urllib.parse.unquote(x["fi"].rsplit("/wiki/",1)[1]).replace("_"," ")
    return tulos
