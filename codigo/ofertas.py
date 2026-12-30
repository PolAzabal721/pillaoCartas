import json,re,csv,gzip,io,sys,statistics as st
sys.path.insert(0,'.'); import cruza
from cruza import M,ok,n
b='./datos/salida/'
EXTRA=re.compile(r"\b(intercambio|tausch|izquierd\w*|derech\w*|laterales|primeros|enlaces|elektronika|danad\w*|no discos|lee dvd|lote de consolas|lee descripcion|contacta antes|leggi|leer descripcion|orden|links|rechts|gauche|droit|zestaw|piantado|agrietad\w*|craquel\w*|fisurad\w*|sin bateria|para piezas|piezas|esim japon|jailbreak|face id no|sin face id|firmware|rightside|leftside|only|falta tornillo|adaptador|solo mando|funda|tarjeta de memoria|carcasa|shell|boitier|juego para|cartucho|modchip|memory card|problemas?|defectos?|fuera de servicio|difetto|difettos[ao]|mercancia|\d consolas|todas para|ring|solo cuerpo|sin comprobar|no probad[ao]|untested|para restaurar|perfecto except\w*|anillo|ring fit|tactil|tal cual|autografiada|como repuesto|error del sistema|solo modulo|parte trasera|modelo us|us model|schwach|no lee|marcas de uso evidente\w*|autentic\w+ solo)\b")
D=json.load(open('./datos/cruce.json'))
EST={2000:'Reacondicionado',2010:'Reacondicionado',2020:'Reacondicionado',2030:'Reacondicionado',2500:'Reacondicionado',3000:'Usado'}
def limpia(t):
    t=limpia0(t); t=re.sub(r'\s*\(?\b20\d{6}\)?$|\s*\(\d{1,2}\)$|[^\w\s,.;:()+\-/&%"\'™ªº€|*·–—¿?¡!]','',t).strip(' -|')
    t=re.sub(r'^(.{12,40}?) \1',r'\1',t); t=re.sub('^OTRAS CONSOLAS ','',t)
    if sum(c.isupper() for c in t)>.6*sum(c.isalpha() for c in t): t=' '.join(w if re.search(r'\d',w) or w in('PS5','PS4','OLED','LCD','ASUS','ROG','SE','GPS','PC','RAM','LTE','SSD','PRO') and w!='PRO' else w.capitalize() for w in t.split()).replace('Iphone','iPhone')
    return t
def limpia0(t): return re.sub(r'\s+',' ',re.sub(r'\[P?O?\d+\]|[☆★#✅⭐️🔥]+','',t)).strip()
def tc(r):
    t=r['product_name']; notas=[]
    if re.search('TARA',t): notas.append('Tara '+{'estetica':'estética','display':'en pantalla','faceid':'en Face ID'}.get(re.search(r'TARA (\w+)',t).group(1).lower(),'ver ficha'))
    m=re.search(r'\((Sin [^)]+)\)',t,re.I)
    if m: notas.append(re.sub(r'(?i)joy-?cons?','Joy-Con',m.group(1)[0].lower()+m.group(1)[1:]).replace('Mando','mando') if notas else re.sub(r'(?i)joy-?cons?','Joy-Con',m.group(1)).replace('Mando','mando'))
    nm=re.sub(r'TARA \w+:\s*|Reacondicionado:\s*|\(Sin [^)]+\)','',t).strip()
    return dict(t=nm,p=float(r['search_price']),e=float(r['delivery_cost'] or 0),s='TodoConsolas',c='ES',q='Reacondicionado' if r['condition']=='refurbished' else 'Usado',n=notas,u=r['aw_deep_link'],f=r['merchant_image_url'])
out={}
for id,nom,cat,mar,q,a,bb in M:
    L=[];vis=set()
    for x in D[id]['ebay']:
        s=n(x['t'])
        if EXTRA.search(s) or re.search(r'\[P?O?\d{4,}\]',x['t']) or re.match(r' (mando|caja|official|grip|soporte|juego|cable|lote|bateria|pantalla|manette|controller|adaptador)',s) or re.search(r's2\d ?fe\b|\bhori\b|sin anc|joycard|rumble pak|\bboton\b|muchas|arana|golpe',s) or (id=='ps1' and (not re.search('consol|scph|psone|ps one',s) or re.search('final fantasy|soccer|nightmare|oddworld|ntsc|juego| pal ita',s))) or (id.startswith('galaxy-s') and len(set(re.findall(r'\bs(2[1-6])\b',s)))>1) : continue
        if x['e'] is None: continue
        k=re.sub(r'\d+ $','',n(limpia(x['t'])))
        o=dict(t=limpia(x['t']),p=x['p'],e=float(x['e']),s='eBay',c=x['c'],q=EST.get(x['q'],'Usado'),n=[],u=x['u'],f=x.get('f'),k=k)
        if re.search(r' (sin mando|sans manette|sin accesorios|sin controlador|ohne controller|without controller|sin joy con|sin joycon)',s): o['n']=['Sin mando' if cat=='consolas' and 'joy' not in s else 'Sin Joy-Con' if 'joy' in s else 'Sin accesorios']
        L.append(o)
    L.sort(key=lambda o:o['p']+o['e'])
    if len(L)>5:
        med=st.median(o['p']+o['e'] for o in L); L=[o for o in L if o['p']+o['e']>med*.5]
    LL=[]
    for o in L:
        if o['k'] in vis: continue
        vis.add(o['k']); o.pop('k'); LL.append(o)
    T=[];v2=set()
    for r in sorted(D[id]['tc'],key=lambda r:float(r['search_price'])):
        o=tc(r); k=(o['t'],tuple(o['n']),o['p'])
        if k in v2: continue
        v2.add(k); T.append(o)
    tot=sorted(round(o['p']+o['e'],2) for o in LL+T if not o['n'])
    if len(tot)>=6: q1,md,q3=st.quantiles(tot,n=4)
    else: q1=md=q3=None
    T1=[t for t in T if not t['n']][:7]+[t for t in T if t['n']][:3]
    ex=[x for x in LL[14:] if x['c']=='ES'][:max(0,5-sum(1 for x in LL[:14] if x['c']=='ES'))]; ex+=[x for x in LL[14:] if x['q'][0]=='R' and x not in ex][:max(0,3-sum(1 for x in LL[:14] if x['q'][0]=='R'))]
    show=sorted(LL[:14]+ex+T1,key=lambda o:o['p']+o['e'])
    out[id]=dict(nom=nom,cat=cat,mar=mar,num=len(LL)+len(T),q1=q1,md=md,q3=q3,tot=tot,of=show)
    print(f"{id:22}{len(LL):4}+{len(T):2} {tot[0] if tot else 0:7} q1 {q1 or 0:6.0f} md {md or 0:6.0f} q3 {q3 or 0:6.0f} | {show[0]['t'][:60] if show else ''}")
json.dump(out,open('./datos/ofertas.json','w'),ensure_ascii=False)
# fotos candidatas del modelo
r=list(csv.DictReader(io.TextIOWrapper(gzip.open(b+'todoconsolas.csv.gz'),encoding='utf8',newline='')))
cand={}
BIEN={'consolas':{'Consola'}}
for m in M:
    T=[x for x in r if x['merchant_image_url'] and (x['merchant_category']=='Consola' if m[2]=='consolas' else x['merchant_category'] in('Móvil','Auricular','Smartwatch/Smartband')) and ok(m[0],x['product_name'])]
    u=[]; 
    for x in T:
        if x['merchant_image_url'] not in u: u.append(x['merchant_image_url'])
    e=[o['f'] for o in out[m[0]]['of'] if o['s']=='eBay' and o['f']]
    cand[m[0]]=u[:5]+e[:6]
json.dump(cand,open('./fotos-modelo.json','w'))
json.dump(sorted({o['f'] for v in out.values() for o in v['of'] if o['f']}),open('./fotos-ofertas.json','w'))
print(sum(map(len,cand.values())), len({o['f'] for v in out.values() for o in v['of']}))
