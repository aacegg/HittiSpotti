"""Yhdistää x7-karjet- ja x4-vanhemmat-rivit lisälistaan (tiedosto argumenttina): 14 kärkinimeä, sitten vuorotellen."""
import sys
def rows(p): return [l.split(': ',1) for l in open(p).read().split('\n') if ': ' in l and l.startswith('nimet-')]
x={}
for p in ['kerays/x7-karjet-jarjestys.txt','kerays/x4-vanhemmat-jarjestys.txt']:
    for q,t in rows(p): x.setdefault(q,[]).extend(t.split('; '))
P='kerays/y5-biisinimet-rivit.txt'; out=[]
for q,t in rows(sys.argv[1]):
    a=x.get(q,[]); b=t.split('; '); r=a[:14]; a=a[14:]
    while a or b:
        r+=a[:1]; a=a[1:]; r+=b[:1]; b=b[1:]
    seen=set(); r=[n for n in r if not (n.lower() in seen or seen.add(n.lower()))]
    out.append(q+': '+'; '.join(r))
qs={o.split(': ')[0] for o in out}
R=[r for r in open(P).read().rstrip('\n').split('\n') if r.split(': ')[0] not in qs]
open(P,'w').write('\n'.join(R+out)+'\n')
