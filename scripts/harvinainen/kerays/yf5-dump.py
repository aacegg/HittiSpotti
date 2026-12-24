import json,glob,os,re,pickle
D='valimuisti/peli2/'
Q=json.load(open(D+'kysymykset.json'))
L={}
def rivit(l):
    fs=[D+l+'/'+f for f in os.listdir(D+l) if f!='tutut.json'] if l in Q['jaetut'] else [D+l+'.json']
    m={}
    for f in fs:
        for r in json.load(open(f)):
            x=m.setdefault(r[1],[r[2],r[3],set(str(r[4] if len(r)>4 and r[4] else '').split()),set()])
            x[3].add(r[0])
    return list(m.values())
for l in {k['l'] for k in Q['kysymykset']}: L[l]=rivit(l)
pickle.dump((Q['kysymykset'],L),open('valimuisti/yf5/L.pkl','wb'))
print(len(L),sum(map(len,L.values())))
