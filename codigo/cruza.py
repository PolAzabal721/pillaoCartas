import json,re,gzip,csv,io,statistics as st,unicodedata
b='./datos/salida/'
src=open('./modelos.mjs').read()
M=[json.loads(x) for x in re.findall(r'\["[^\]]+\]',src)]
M=[m for m in M if len(m)==7]
def n(s):
    s=unicodedata.normalize('NFD',s.lower()); s=''.join(c for c in s if unicodedata.category(c)!='Mn')
    s=re.sub(r'(\d+)\s*(gb|tb|mm)\b',r'\1\2',s); return ' '+re.sub(r'[^a-z0-9+]+',' ',s)+' '
# (debe cumplir todas, no debe cumplir ninguna)
R={
"ps5-slim-disco":([r"ps5|playstation 5|play station 5",r"slim"],[r"vita|ps4|ps3|ps2|playstation [1234]|digital|digitale|numerique|\bpro\b|portal"]),
"ps5-disco":([r"ps5|playstation 5|play station 5"],[r"slim|vita|ps4|ps3|ps2|ps1|ps one|playstation [1234]|digital|digitale|numerique|\bpro\b|portal"]),
"ps5-digital":([r"ps5|playstation 5",r"digital|digitale|numerique"],[r"\bpro\b|portal"]),
"ps5-pro":([r"(ps5|playstation 5|play station 5) (\w+ )?pro\b"],[r"slim"]),
"ps4-pro":([r"ps4|playstation 4",r"\bpro\b"],[r"slim"]),
"ps4-slim":([r"ps4|playstation 4",r"slim"],[r"\bpro\b"]),
"switch-2":([r"switch 2"],[r"switch 2 (mandos|joy|jeux|juegos)|lite|oled"]),
"switch-oled":([r"switch",r"oled"],[r"lite|switch 2|non oled|no oled"]),
"switch":([r"switch"],[r"lite|oled|switch 2"]),
"switch-lite":([r"switch",r"lite"],[r"oled|switch 2"]),
"3ds-xl":([r"new (nintendo )?3ds xl|new 3ds xl|new nintendo 3ds xl"],[r"2ds"]),
"xbox-series-x":([r"series x\b"],[r"series s\b"]),"xbox-series-s":([r"series s\b"],[r"series x\b|1tb"]),
"xbox-one-s":([r"xbox one s\b"],[r"one x|series|all digital"]),
"steam-deck-oled":([r"steam deck",r"oled",r"512gb"],[]),"steam-deck-lcd":([r"steam deck"],[r"oled"]),
"rog-ally":([r"rog ally"],[r"ally x|xbox"]),"ps-vita":([r"\bvita\b"],[r"vita tv"]),
}
def iph(a,g,no="pro|plus|max|mini|\\be\\b|air"): return ([rf"iphone {a}\b",g],[no])
R.update({"iphone-13-128":iph("13","128gb"),"iphone-14-128":iph("14","128gb"),"iphone-15-128":iph("15","128gb"),"iphone-15-pro-256":iph("15 pro","256gb","max|plus"),"iphone-16-128":iph("16","128gb"),"iphone-16-pro-256":iph("16 pro","256gb","max|plus"),"iphone-17-256":iph("17","256gb"),"iphone-17-pro-256":iph("17 pro","256gb","max|plus"),"iphone-12-64":iph("12","64gb")})
def gal(a,g,no="ultra|plus|\\+|\\bfe\\b|edge"): return ([rf"\b{a}\b",g],[no])
R.update({"galaxy-s23-128":gal("s23","128gb"),"galaxy-s24-256":gal("s24","256gb"),"galaxy-s25-256":gal("s25","256gb"),"galaxy-s24-ultra-256":gal("s24 ultra","256gb","plus|edge"),"galaxy-s25-ultra-256":gal("s25 ultra","256gb","plus|edge"),"galaxy-s26-ultra-256":gal("s26 ultra","256gb","plus|edge"),
"pixel-8-128":([r"pixel 8\b","128gb"],[r"\bpro\b|8a"]),"pixel-9-128":([r"pixel 9\b","128gb"],[r"\bpro\b|9a|fold"]),"pixel-9-pro-256":([r"pixel 9 pro\b","256gb"],[r"\bxl\b|fold"]),
"airpods-pro-2":([r"airpods pro",r"\b2\b|2nd|2a|segunda|usb c|2 gen|2 generacion"],[r"pro 3|\b1a|\b3\b"]),"airpods-4":([r"airpods 4",r"\banc\b|cancelacion|noise|rumore"],[r"\bpro\b"]),"airpods-max":([r"airpods max"],[r"max 2"]),
"sony-xm4":([r"wh ?1000 ?xm4"],[]),"sony-xm5":([r"wh ?1000 ?xm5"],[]),"bose-qc-ultra":([r"(quietcomfort|qc) ultra"],[r"earbud|auriculares intra|in ear|2 gen|2a|2 ?nd|segunda"]),"buds-3-pro":([r"buds ?3 pro"],[r"oppo"]),
"watch-se-2-44":([r"watch",r"\bse\b",r"44mm",r"\b2\b|2nd|2a|2022|segunda|a2723|a2724"],[r"a2352|\bse 3|se ?1\b|1a gen"]),"watch-9-45":([r"watch",r"series 9|serie 9|watch 9|s9",r"45mm"],[r"ultra"]),"watch-10-46":([r"watch",r"series 10|serie 10|watch 10|s10",r"46mm"],[r"ultra"]),"watch-ultra-2":([r"watch ultra 2"],[r"galaxy"]),
"galaxy-watch-7-44":([r"watch ?7\b",r"44mm"],[r"ultra"]),"galaxy-watch-ultra":([r"watch ultra\b",r"galaxy|samsung"],[r"apple"]),"garmin-fenix-7":([r"fenix 7\b"],[r"7s|7x|\bpro\b"])})

R.update({
"ps4-fat":([r"ps4|playstation 4"],[r"slim|\bpro\b|ps5|ps3"]),"ps3":([r"ps3|playstation 3"],[r"ps4|ps5|ps2\b"]),"ps2":([r"ps2|playstation 2"],[r"ps3|ps4|vita|psp"]),"ps1":([r"ps1|psone|ps one|playstation 1|playstation one|scph (1|5|7|9|10)\d*"],[r"ps[2345]|playstation [2345]|classic"]),
"psp":([r"\bpsp\b"],[r"vita|ps3|ps4"]),"ps-portal":([r"portal"],[r"\bpsp\b"]),
"xbox-one-x":([r"xbox one x\b"],[r"series|one s\b"]),"xbox-one":([r"xbox one\b"],[r"one [sx]\b|series|360"]),"xbox-360":([r"xbox ?360|x ?360"],[r"xbox one|series"]),"xbox-clasica":([r"xbox",r"classic|clasica|original|2001|primera"],[r"360|\bone\b|series"]),
"wii-u":([r"wii ?u\b"],[]),"wii":([r"\bwii\b"],[r"wii ?u\b|switch"]),"gamecube":([r"game ?cube"],[r"wii|switch|game boy|gameboy"]),"n64":([r"\bn ?64\b|nintendo ?64"],[r"switch"]),
"new-2ds-xl":([r"2ds xl"],[r"3ds"]),"3ds":([r"\b3ds\b"],[r"\bnew\b|2ds|\bxl\b"]),"ds-lite":([r"ds lite"],[r"dsi|3ds"]),"gba-sp":([r"(game ?boy )?advance sp|gba sp"],[]),"gbc":([r"game ?boy colou?r|\bgbc\b"],[r"advance|pocket"]),"legion-go":([r"legion go"],[r"legion go s\b|legion go 2"])})
MAL=re.compile(r"\b(funda|carcasa|case|cover|custodia|housse|coque|solo caja|caja vacia|empty|scatola vuota|boite vide|ovp nur|protector|cable|cargador|charger|correa|strap|band only|pantalla para|display para|repuesto|repuestos|piezas|parts|spare|ricambi|defekt|defectuos[ao]|averiad[ao]|no funciona|not working|para reparar|for repair|bloquead[ao]|icloud|placa|motherboard|carcasas|skin|vinilo|pegatina|joy con solo|dock|base de carga|solo base|only|left|right|izquierdo|derecho|sin pantalla|broken|roto|rota|rotto|hs|lot|lote de \d|juego para|kaputt|bastler|ersatz|guasto|guasta|carte mere|estuche|estuche de carga|charging case|almohadillas|ear pads|earpads|mando para|volante|disco duro|juegos para|unidad de disco|lector de disco|leer|replica|clon|compatible|dummy|maqueta|expositor|para ps5|para ps4|hulle|nur|sans console|sin consola|repair|reparar|donante|usa version)\b")
TOPE={'ps5-slim-disco':1100,'ps5-disco':1100,'ps5-digital':1100,'ps5-pro':1600,'xbox-series-x':1100,'xbox-series-s':800,'steam-deck-oled':1100,'steam-deck-lcd':900,'rog-ally':1100,'switch-2':800,'switch-oled':500,'switch-lite':300,'ps4-pro':500,'ps-vita':500,'3ds-xl':700,'xbox-one-s':300}
def ok(id,t):
    s=n(t); si,no=R[id]
    return all(re.search(p,s) for p in si) and not any(re.search(p,s) for p in no) and not MAL.search(s)
if __name__=='__main__':
    e=json.load(open('./datos/ebay1.json')); e.update(json.load(open(b+'ebay5.json'))); e2=json.load(open(b+'ebay2.json'))
    for k,v in e2.items():
        if k in R: e[k]['l']+=v['l']
        elif k.startswith('ps5'): e['ps5-pro']['l']+=v['l']
    for k,v in json.load(open(b+'ebay3.json')).items():
        if k in R: e[k]['l']=v['l']+e[k]['l']
        else: e['ps5-pro']['l']=v['l']+e['ps5-pro']['l']
    # las PS5 se reparten entre los cuatro modelos
    ps=[x for k in('ps5-slim-disco','ps5-disco','ps5-digital','ps5-pro') for x in e[k]['l']]
    for k in('ps5-slim-disco','ps5-disco','ps5-digital','ps5-pro'): e[k]['l']=ps
    tc=list(csv.DictReader(io.TextIOWrapper(gzip.open(b+'todoconsolas.csv.gz'),encoding='utf8',newline='')))
    out={}
    for m in M:
        id,nom,cat,mar,_,a,bb=m; bb=TOPE.get(id,bb); vis=set(); L=[]
        for x in e[id]['l']:
            if x['i'] in vis or not ok(id,x['t']) or not a<=x['p']<=bb: continue
            vis.add(x['i']); L.append(x)
        T=[r for r in tc if r['condition']!='new' and (r.get('in_stock') in('1','yes','true')) and r['merchant_category']!='Videojuego' and (cat!='consolas' or r['merchant_category']=='Consola') and ok(id,r['product_name']) and a*.6<=float(r['search_price'] or 0)<=bb*1.4]
        P=sorted(x['p']+float(x['e'] or 0) for x in L)
        out[id]={'ebay':L,'tc':T}
        q=st.quantiles(P,n=4) if len(P)>3 else [0,0,0]
        print(f"{id:22} eBay {len(L):3} min {P[0] if P else 0:7.0f} med {st.median(P) if P else 0:6.0f} [{q[0]:.0f}-{q[2]:.0f}] | TC {len(T)}: "+' ; '.join(f"{r['search_price']} {r['product_name'][:60]}" for r in sorted(T,key=lambda r:float(r['search_price']))[:4]))
    json.dump(out,open('./datos/cruce.json','w'))
