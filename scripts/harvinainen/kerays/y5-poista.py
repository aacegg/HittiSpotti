"""y5-poista.py "nimi@kysymyksen alku" ...: poistaa nimen y5-biisinimet-rivit.txt:n järjestysriveiltä."""
import re,sys
from pathlib import Path
R=Path(__file__).with_name('y5-biisinimet-rivit.txt'); L=R.read_text().split('\n')
for x in sys.argv[1:]:
    n,_,q=x.partition('@'); k=0
    for i,r in enumerate(L):
        if r.startswith(q) and '! ' not in r[:40]:
            h,_,t=r.partition(': '); a=t.split('; '); b=[y for y in a if y.lstrip('+').split('|')[0].lower()!=n.lower()]
            k+=len(a)-len(b); L[i]=h+': '+'; '.join(b) if t else r
    if not k: print('ei ollut',x)
R.write_text('\n'.join(L))
