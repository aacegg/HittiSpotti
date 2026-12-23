"""Nimien vertailumuoto. Täsmälleen sama kuin palvelin/harvinainen.js:n normalize()."""
import functools, re, unicodedata


@functools.lru_cache(maxsize=None)
def nrm(s):
    s = unicodedata.normalize("NFD", str(s).lower())
    s = "".join(c for c in s if not "\u0300" <= c <= "\u036f")
    s = re.sub(r"['’‘`´ʼ]n['’‘`´ʼ]", " n ", s)            # rock'n'roll
    s = re.sub(r"['’‘`´ʼ]", "", s).replace("&", " ja ")     # don't = dont
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    # Pisteelliset lyhenteet yhteen: y.m.c.a. = ymca, r.e.m. = rem.
    s = re.sub(r"(?<![a-z0-9])[a-z](?: [a-z])+(?![a-z0-9])", lambda m: m[0].replace(" ", ""), s)
    return " ".join("ja" if x in ("and", "n") else x for x in s.split(" "))


def slug(s):
    """Listojen tunnisteissa käytetty muoto (biisit-guns-n-roses)."""
    s = unicodedata.normalize("NFD", str(s).lower().replace("&", " ja "))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s).strip().replace(" ", "-")
