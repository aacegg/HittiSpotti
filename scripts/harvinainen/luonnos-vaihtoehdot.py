import random
def kauppa(v):
    random.seed(7); o=[]; a=o.append
    a('<svg viewBox="0 0 390 380" preserveAspectRatio="xMidYMid slice" style="display:block;width:100%;height:100%">')
    a('<defs><filter id="rae%s" x="0" y="0" width="100%%" height="100%%"><feTurbulence type="fractalNoise" baseFrequency="1.1" numOctaves="2" seed="4"/><feColorMatrix type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1.6 -0.8"/></filter></defs>' % v["id"])
    a(f'<rect width="390" height="380" fill="{v["seina"]}"/>')
    for x in range(0,390,14): a(f'<rect x="{x}" y="0" width="6" height="300" fill="{v["raita"]}"/>')
    a(f'<rect x="0" y="0" width="390" height="18" fill="{v["katto"]}"/>')
    a(f'<rect x="16" y="40" width="112" height="128" fill="{v["kehys"]}"/><rect x="23" y="47" width="98" height="114" fill="{v["taivas1"]}"/><rect x="23" y="120" width="98" height="41" fill="{v["taivas2"]}"/>')
    a(f'<rect x="70" y="47" width="4" height="114" fill="{v["kehys"]}"/><rect x="23" y="102" width="98" height="4" fill="{v["kehys"]}"/><rect x="10" y="166" width="124" height="7" fill="{v["puu"]}"/>')
    a(f'<rect x="94" y="146" width="16" height="20" fill="{v["j1"]}"/><circle cx="102" cy="140" r="9" fill="#3c7a4a"/><circle cx="95" cy="134" r="6" fill="#4f9159"/><circle cx="109" cy="133" r="6" fill="#4f9159"/>')
    a(f'<rect x="140" y="44" width="58" height="76" fill="{v["kehys2"]}"/><rect x="143" y="47" width="52" height="70" fill="{v["j1"]}"/><circle cx="169" cy="76" r="17" fill="#18120e"/><circle cx="169" cy="76" r="5" fill="{v["j2"]}"/><rect x="150" y="101" width="38" height="5" fill="{v["j4"]}"/>')
    a(f'<rect x="146" y="130" width="48" height="56" fill="{v["kehys2"]}"/><rect x="149" y="133" width="42" height="50" fill="{v["j2"]}"/><rect x="155" y="140" width="30" height="5" fill="#18120e"/><rect x="158" y="151" width="24" height="24" fill="{v["j3"]}"/>')
    # lamppu ja valokeila
    a(f'<rect x="174" y="18" width="2" height="190" fill="#18120e" opacity="0"/>')
    a(f'<rect x="292" y="18" width="2" height="6" fill="#18120e"/>')
    X0,X1,Y0,H=214,376,28,52
    a(f'<rect x="{X0-6}" y="{Y0-6}" width="{X1-X0+12}" height="{H*5+12}" fill="{v["hyllykehys"]}"/><rect x="{X0}" y="{Y0}" width="{X1-X0}" height="{H*5}" fill="{v["hyllytausta"]}"/>')
    tum=[1,.88,.74,.6,.46]
    def him(h,k): r,g,b=int(h[1:3],16),int(h[3:5],16),int(h[5:7],16); return "#%02x%02x%02x"%(int(r*k),int(g*k),int(b*k))
    for t in range(5):
        yp=Y0+(t+1)*H; x=X0+3
        while x<X1-4:
            w=random.choice([6,7,7,8,9]); h=random.randint(36,44)
            if x+w>X1-3: break
            a(f'<rect x="{x}" y="{yp-6-h}" width="{w}" height="{h}" fill="{him(random.choice(v["selat"]),tum[t])}"/>'); x+=w+1
        a(f'<rect x="{X0-6}" y="{yp-6}" width="{X1-X0+12}" height="7" fill="{v["puu"]}"/>')
    if v.get("valo"):
        a(f'<polygon points="250,22 340,22 390,300 200,300" fill="{v["valo"]}" opacity=".16"/>')
        a(f'<polygon points="30,0 130,0 150,300 10,300" fill="{v["valo"]}" opacity=".08"/>')
    a(f'<rect x="0" y="300" width="390" height="80" fill="{v["lattia"]}"/>')
    for y in range(300,380,12): a(f'<rect x="0" y="{y}" width="390" height="1.5" fill="{v["lattiaraita"]}"/>')
    a(f'<rect x="12" y="236" width="124" height="80" fill="{v["tiski"]}"/><rect x="8" y="230" width="132" height="8" fill="{v["tiskikansi"]}"/>')
    a(f'<rect x="40" y="206" width="52" height="24" fill="{v["j3"]}"/><rect x="46" y="211" width="24" height="9" fill="#bfe0dc"/><rect x="74" y="211" width="12" height="4" fill="{v["j1"]}"/><rect x="36" y="228" width="60" height="4" fill="#18120e"/>')
    for i,c in enumerate([v["j3"],v["j2"],v["j1"],v["j4"]]):
        a(f'<rect x="{150+i*7}" y="{292+i*3}" width="{58-i*4}" height="{50-i*3}" fill="#18120e"/><rect x="{152+i*7}" y="{294+i*3}" width="{54-i*4}" height="{46-i*3}" fill="{c}"/>')
    a(f'<circle cx="190" cy="324" r="10" fill="#18120e"/><circle cx="190" cy="324" r="3" fill="{v["j1"]}"/><rect x="140" y="330" width="96" height="40" fill="{v["laari"]}"/><rect x="140" y="330" width="96" height="5" fill="{v["laarikansi"]}"/>')
    a(f'<rect width="390" height="380" filter="url(#rae{v["id"]})" opacity=".5"/></svg>')
    return "".join(o)

def hylly(v, taso=2):
    random.seed(3); o=[]; tasot=["Radiohitti","Soittolistalla","B-puoli","Levyhyllyn pohjalta","Keräilykappale"]
    tum=[1,.88,.74,.6,.46]
    def him(h,k): r,g,b=int(h[1:3],16),int(h[3:5],16),int(h[5:7],16); return "#%02x%02x%02x"%(int(r*k),int(g*k),int(b*k))
    for i,t in enumerate(tasot):
        sel="".join(f'<b style="width:{random.choice([6,7,8,9])}px;height:{random.randint(88,98)}%;background:{him(random.choice(v["selat"]),tum[i])}"></b>' for _ in range(60))
        o.append(f'<div class="taso"><div class="selat">{sel}</div><span class="tn" style="{"color:"+v["tc"]+";font-weight:700" if i==taso else ""}">{t}</span></div>')
    o.append(f'<div class="kansi" style="left:120px;top:{taso*62+62-12-104}px"><i class="vin" style="--tc:{v["tc"]}"></i><div class="pap"><span>Sinun vastauksesi</span><b>Abba</b></div><div class="tarra" style="background:{v["tc"]}">+59</div></div>')
    return f'<div class="hylly" style="background:{v["hyllytausta"]}">{"".join(o)}</div>'

A=dict(id="a", nimi="1. HittiSpotin oma ilme", seina="#241c16", raita="#2a211a", katto="#0a0908", kehys="#3a2c20", taivas1="#2d3e66", taivas2="#c96f3f", puu="#5a3a22", kehys2="#0a0908",
  j1="#ff5f6d", j2="#f5b32e", j3="#5ecf9a", j4="#f2ebdf", hyllykehys="#2e1d12", hyllytausta="#1a120c", selat=["#ff5f6d","#f5b32e","#5ecf9a","#bcd14a","#ff8a4c","#3a3532","#f2ebdf"],
  valo="#f5b32e", lattia="#2a1c12", lattiaraita="#22170f", tiski="#3a2618", tiskikansi="#0a0908", laari="#4a301c", laarikansi="#5a3a22",
  bg="#0a0908", teksti="#f2ebdf", himmea="#8a8073", nappi="#f5b32e", nappiteksti="#17120a", kentta="#14120f", raja="#2a2521", tc="#ff8a4c", palat=["#5ecf9a","#f5b32e"])
B=dict(id="b", nimi="2. Oikean levykaupan värit", seina="#1f4a3a", raita="#1c4334", katto="#132c22", kehys="#c9a24a", taivas1="#cfe3e8", taivas2="#e9eef0", puu="#6a3f22", kehys2="#c9a24a",
  j1="#d6402e", j2="#f2c230", j3="#2b5fa8", j4="#f4efe6", hyllykehys="#4a2a16", hyllytausta="#2a170c", selat=["#d6402e","#f2c230","#2b5fa8","#e86a9a","#f4efe6","#1b1b1b","#3f8f5a"],
  valo=None, lattia="#5a3620", lattiaraita="#4c2d1a", tiski="#6a3f22", tiskikansi="#c9a24a", laari="#7a4a28", laarikansi="#c9a24a",
  bg="#12291f", teksti="#f4efe6", himmea="#9fb7aa", nappi="#c9a24a", nappiteksti="#1a1208", kentta="#0d1f17", raja="#2f5a47", tc="#e86a9a", palat=["#3f8f5a","#f2c230"])

def puhelin(v, vaihe):
    palat="".join(f'<i style="background:{c}"></i>' for c in v["palat"]) + '<i></i>'*5
    if vaihe=="kysymys":
        runko=f'''<p class="nro">Kysymys 2/7</p><p class="kys">Nimeä ulkomainen yhtye</p>
        <div class="nakyma">{kauppa(v)}</div>
        <div class="rivi"><div class="kello" style="border-color:{v["nappi"]}">18</div><div class="kentta" style="background:{v["kentta"]};border-color:{v["raja"]}">Ab|</div><div class="nappi" style="background:{v["nappi"]};color:{v["nappiteksti"]}">Vastaa</div></div>'''
    else:
        runko=f'''<p class="nro">Kysymys 2/7</p><p class="kys pieni">Nimeä ulkomainen yhtye</p>{hylly(v)}
        <p class="tasonimi" style="color:{v["tc"]}">B-puoli</p><p class="kuv">Harvempi muistaa tämän.</p>
        <div class="seur" style="background:{v["nappi"]};color:{v["nappiteksti"]}">Seuraava kysymys</div>'''
    return f'''<div class="puhelin" style="background:{v["bg"]};color:{v["teksti"]};--himmea:{v["himmea"]};--pala:{v["raja"]}">
      <div class="yla"><span class="tak">←</span><div class="palat">{palat}</div><b>71 p</b></div>{runko}</div>'''

html=f'''<!doctype html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family: "B"; font-weight: 400 800; src: url("file:///home/user/SongSpot-Suomi/fonts/bricolage-latin.woff2"); }}
body {{ margin:0; padding:20px; background:#3a3a3a; font-family:system-ui,sans-serif; }}
.ryhma {{ display:inline-block; vertical-align:top; margin-right:36px; }} .ryhma h2 {{ color:#eee; font:700 18px system-ui; margin:0 0 10px; }}
.pari {{ display:flex; gap:16px; }}
.puhelin {{ position:relative; width:390px; height:844px; overflow:hidden; border-radius:28px; }}
.yla {{ display:flex; align-items:center; gap:12px; padding:20px 16px 0; }} .tak {{ font-size:22px; color:var(--himmea); }}
.yla b {{ font-family:B; font-size:19px; }}
.palat {{ flex:1; display:grid; grid-template-columns:repeat(7,1fr); gap:5px; }} .palat i {{ height:7px; border-radius:3px; background:var(--pala); }}
.nro {{ margin:24px 16px 4px; color:var(--himmea); font-size:15px; }}
.kys {{ margin:0 16px 18px; font-family:B; font-weight:800; font-size:34px; line-height:1.05; }} .kys.pieni {{ font-size:24px; color:var(--himmea); margin-bottom:12px; }}
.nakyma {{ height:420px; }}
.rivi {{ display:grid; grid-template-columns:50px 1fr auto; gap:8px; align-items:center; margin:18px 16px 0; }}
.kello {{ width:50px; height:50px; border-radius:50%; border:4px solid; display:grid; place-items:center; font-family:B; font-weight:800; font-size:18px; box-sizing:border-box; }}
.kentta {{ padding:14px; border:2px solid; border-radius:12px; font-size:18px; }}
.nappi {{ padding:15px 16px; border-radius:12px; font-weight:800; font-size:17px; }}
.hylly {{ position:relative; height:310px; }}
.taso {{ position:relative; height:62px; }}
.taso::after {{ content:""; position:absolute; left:0; right:0; bottom:0; height:12px; background:linear-gradient(#7a4f2d,#5a3a20); }}
.selat {{ position:absolute; left:0; right:0; bottom:12px; height:84%; padding:0 10px; display:flex; align-items:flex-end; gap:2px; overflow:hidden; }}
.selat b {{ flex:0 0 auto; border-radius:1px; }}
.tn {{ position:absolute; left:12px; bottom:0; line-height:12px; font-size:10.5px; color:#f2ebdf; z-index:1; }}
.kansi {{ position:absolute; width:108px; height:108px; transform:rotate(-2deg); filter:drop-shadow(0 10px 12px rgb(0 0 0 / .55)); }}
.vin {{ position:absolute; left:34%; top:4%; width:92%; height:92%; border-radius:50%; background:repeating-radial-gradient(circle,#141211 0 1.5px,#201d1b 1.5px 3px); }}
.vin::after {{ content:""; position:absolute; inset:34%; border-radius:50%; background:var(--tc); }}
.pap {{ position:absolute; inset:0; background:#f2ebdf; color:#17120a; padding:9px; border-radius:3px; display:flex; flex-direction:column; justify-content:space-between; }}
.pap span {{ font-size:10px; color:#6b6155; }} .pap b {{ font-family:B; font-size:20px; }}
.tarra {{ position:absolute; right:-14px; bottom:-14px; width:54px; height:54px; border-radius:50%; color:#17120a; display:grid; place-items:center; font-family:B; font-weight:800; font-size:20px; transform:rotate(-8deg); box-shadow:0 3px 8px rgb(0 0 0 / .45); }}
.taso + .taso {{ }}
p.tasonimi {{ margin:22px 16px 0; font-family:B; font-weight:800; font-size:30px; height:auto; }}
.kuv {{ margin:4px 16px 0; color:var(--himmea); font-size:17px; }}
.seur {{ position:absolute; left:16px; right:16px; bottom:28px; padding:16px; border-radius:12px; text-align:center; font-weight:800; font-size:17px; }}
</style></head><body>
<div class="ryhma"><h2>{A["nimi"]}</h2><div class="pari">{puhelin(A,"kysymys")}{puhelin(A,"paljastus")}</div></div>
<div class="ryhma"><h2>{B["nimi"]}</h2><div class="pari">{puhelin(B,"kysymys")}{puhelin(B,"paljastus")}</div></div>
</body></html>'''
open("vaihtoehdot.html","w").write(html)
