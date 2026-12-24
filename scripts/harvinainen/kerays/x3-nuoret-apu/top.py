import json,urllib.parse,re
from concurrent.futures import ThreadPoolExecutor
exec(open('dz.py').read().split("def h(l)")[0])
FI="JVG;Gettomasa;Ibe;Behm;Sexmane;Turisti;Isac Elliot;Mirella;Bess;KUUMAA;Costi;Averagekidluke;Cledos;William;pehmoaino;Lauri Haav;Etta;Abreu;Robin Packalen;Cheek;Elastinen;Mikael Gabriel;Pyhimys;Teflon Brothers;Gasellit;Kasmir;Sanni;Antti Tuisku;Evelina;Ellinoora;Vesta;Käärijä;Portion Boys;Erika Vikman;Blind Channel;Benjamin;emma & matilda;Lukas Leon;View;Yeboyah;Nikke Ankara;Haloo Helsinki!;Arttu Wiskari;Kube;Brädi;Uniikki;VilleGalle;Mouhous;Goldielocks;F3M;Viivi;Olga;Windows95man;BEE;Melo;Ege Zulu;Hassan Maikal;Sini Sabotage;Adi L Hasla;Pete Parkkonen;Aksel Kankaanranta;Alma;Ida Paul;Reino Nordin;Tippa;Petri Nygård;Paperi T;Jore & Zpoppa;Jambo;Pajafella;Spekti;Stig;Jannika B;Sara Siipola;Lyyti;Vilma Alina;Maustetytöt;Olavi Uusivirta;Kaija Koo;Jenni Vartiainen;Chisu;Vesala;Jesse Kaikuranta;Suvi Teräsniska;MKDMSK;Ahti;Isaac Sene;Tuuttimörkö;Ruger Hauer;Aste;Musta Barbaari;Linda Lampenius"
UL="Drake;Kendrick Lamar;Travis Scott;Post Malone;Juice WRLD;XXXTENTACION;Lil Nas X;Eminem;Kanye West;Nicki Minaj;Cardi B;Megan Thee Stallion;Doja Cat;Lil Baby;Lil Uzi Vert;Lil Peep;Lil Pump;Lil Wayne;Lil Tecca;Playboi Carti;Future;21 Savage;Central Cee;Dave;Tyler, The Creator;A$AP Rocky;J. Cole;Mac Miller;Jack Harlow;Ice Spice;6ix9ine;Pop Smoke;Roddy Ricch;DaBaby;Yeat;Ken Carson;Metro Boomin;Pitbull;Flo Rida;Macklemore;Wiz Khalifa;NF;mgk;Doechii;Kid Cudi;Fetty Wap;Tyga;Trippie Redd;The Weeknd;Taylor Swift;Olivia Rodrigo;Billie Eilish;Dua Lipa;Sabrina Carpenter;Chappell Roan;Ariana Grande;Harry Styles;One Direction;Justin Bieber;Ed Sheeran;Shawn Mendes;Selena Gomez;Miley Cyrus;Katy Perry;Lady Gaga;Rihanna;Beyoncé;SZA;Tate McRae;Charli xcx;Benson Boone;Teddy Swims;Alex Warren;Noah Kahan;Hozier;Gracie Abrams;Lola Young;Raye;Olivia Dean;Sombr;Addison Rae;Conan Gray;Lewis Capaldi;Sam Smith;Adele;Bruno Mars;Charlie Puth;Maroon 5;OneRepublic;Imagine Dragons;Coldplay;Twenty One Pilots;Glass Animals;Måneskin;The Kid LAROI;Troye Sivan;Halsey;Lorde;Lana Del Rey;Bebe Rexha;Rita Ora;Ava Max;Zara Larsson;Anne-Marie;Jason Derulo;Jessie J;Camila Cabello;Fifth Harmony;Little Mix;Khalid;Tones And I;Bad Bunny;Karol G;Shakira;J Balvin;Rosalía;BTS;BLACKPINK;Jung Kook;ROSÉ;JENNIE;LISA;Stray Kids;TWICE;aespa;NewJeans;LE SSERAFIM;ENHYPEN;SEVENTEEN;ITZY;KATSEYE;PSY;EXO;(G)I-DLE;Red Velvet;HUNTR/X;Saja Boys;Jimin;V;Avicii;Kygo;Alan Walker;Martin Garrix;Calvin Harris;David Guetta;Swedish House Mafia;Marshmello;The Chainsmokers;Tiësto;Skrillex;Diplo;Major Lazer;DJ Snake;Zedd;deadmau5;Fred again..;Fisher;Joel Corry;Robin Schulz;Alesso;Axwell /\\ Ingrosso;Galantis;Clean Bandit;Jonas Blue;Purple Disco Machine;Basshunter;Tame Impala;Arctic Monkeys;The Neighbourhood;Cigarettes After Sex;Girl in Red;Djo;Tom Odell;Loreen;Laufey;d4vd;Artemas;PinkPantheress;Tyla;Rema;Burna Boy;Jax Jones;Meduza;Disturbed;Falling In Reverse;Bring Me The Horizon;Zach Bryan;Morgan Wallen;Shaboozey;Luke Combs;Lizzo;Meghan Trainor;Sia;Ellie Goulding;Kesha;LMFAO;Carly Rae Jepsen;Gotye;Passenger;James Arthur;George Ezra;Lukas Graham;MØ;Kaleo;Of Monsters and Men;Vance Joy;Mark Ronson;Pharrell Williams;Robin Thicke;Stormzy;Skepta;Aitch;C. Tangana;Einár;Hov1;Victor Leksell;Miss Li;Benjamin Ingrosso;KAJ;Rebecca Black"
def art(n):
    s=g("search/artist?limit=5&q="+urllib.parse.quote(n)).get("data",[])
    s=[a for a in s if a["name"].lower()==n.lower()] or []
    if not s: return n,None
    a=max(s,key=lambda a:a["nb_fan"])
    t=g(f"artist/{a['id']}/top?limit=60").get("data",[])
    return n,[(x["title"],x["title_short"],x["rank"],x["id"],[c["name"] for c in x.get("contributors",[])],x["artist"]["name"]) for x in t]
if __name__=="__main__":
    out={}
    for s,k in((FI,"fi"),(UL,"ulk")):
        with ThreadPoolExecutor(5) as p:
            for n,t in p.map(art,s.split(";")):
                if t is None: print("ei artistia",n)
                else: out[k+"|"+n]=t
    json.dump(out,open("top.json","w"),ensure_ascii=False)
    print(len(out),sum(map(len,out.values())))
