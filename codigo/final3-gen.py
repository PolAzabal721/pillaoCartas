import json,hashlib,base64,io,re,sys,statistics as st,unicodedata
from PIL import Image,ImageChops
sys.path.insert(0,'.'); import cruza
b='./'; H=lambda u:hashlib.md5(u.encode()).hexdigest()[:12]
O=json.load(open(b+'datos/ofertas.json')); N=json.load(open(b+'datos/salida/nuevo.json')); N.update(json.load(open(b+'datos/salida/nuevo5.json'))); C=json.load(open(b+'foto-elegida2.json'))
from csv import DictReader; import gzip
TC={r['aw_deep_link']:r['merchant_deep_link'] for r in DictReader(io.TextIOWrapper(gzip.open(b+'datos/salida/todoconsolas.csv.gz'),encoding='utf8',newline=''))}
def b64(im,q): f=io.BytesIO(); im.save(f,'webp',quality=q,method=6); return base64.b64encode(f.getvalue()).decode()
def recorta(p,t):
    im=Image.open(p).convert('RGB'); g=ImageChops.difference(im,Image.new('RGB',im.size,'white')).convert('L').point(lambda v:255 if v>22 else 0); bb=g.getbbox()
    if bb: im=im.crop((max(bb[0]-6,0),max(bb[1]-6,0),min(bb[2]+6,im.width),min(bb[3]+6,im.height)))
    im.thumbnail((t,t)); return im
TOL=9
from PIL import ImageFilter,ImageDraw

TOLS={'rog-ally':48,'ps-vita':48,'airpods-max':62,'sony-xm5':62,'garmin-fenix-7':45,'steam-deck-lcd':30,'buds-3-pro':40,'galaxy-s24-ultra-256':24,'pixel-8-128':30,'sony-xm4':24,'gba-sp':24,'airpods-pro-2':3,'xbox-360':20,'galaxy-s25-ultra-256':24,'galaxy-s26-ultra-256':24}
OP={'airpods-4','rog-ally','airpods-pro-2','sony-xm4','airpods-max'}
def silueta(p,t,id):
    TOL=TOLS.get(id,9)
    im=recorta(p,t).convert('RGB')
    if id=='gba-sp': im=im.crop((0,int(im.height*.09),im.width,int(im.height*.95)))
    if id in OP: return im
    m=Image.new('RGB',(im.width+4,im.height+4),'white'); m.paste(im,(2,2))
    g=ImageChops.difference(m,Image.new('RGB',m.size,'white')).convert('L').point(lambda v:255 if v>TOL else 0).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))
    ImageDraw.floodfill(g,(0,0),128); a=g.point(lambda v:0 if v==128 else 255).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.7)); m.putalpha(a); return m
GAME={'switch-2':(479.99,'https://www.game.es/')}
no2=re.compile(r'edicion digital|digital edition|outlet|como nuevo|2 gen|2a gen|adaptador|lote|izquierd|direct|leftside|rightside|bateria|caja de carga|batterie')
sal=[]; peso=0
for id,v in O.items():
    md=v['md']; nue=None
    if md:
        L=sorted((x['p']+float(x['e'] or 0),x['c'],re.sub(r'\?.*','',x['u'])) for x in N.get(id,[]) if cruza.ok(id,x['t']) and (x['n'] or 0)>100 and x['e'] is not None and float(x['v'] or 0)>=97 and not (no2.search(cruza.n(x['t'])) and id!='ps5-digital') and md*.85<x['p']<md*2.6)
        if id not in('ps5-disco','ps-vita','ps4-pro','xbox-series-x') and L: nue=dict(p=round(L[0][0],2),c=L[0][1],u=L[0][2])
    of=[]
    for o in v['of']:
        u=TC.get(o['u'],o['u']) if o['s']=='TodoConsolas' else re.sub(r'\?.*','',o['u'])
        try: im=Image.open(f"{b}datos/salida/f/o{H(o['f'])}.webp").convert('RGB'); w,h=im.size; m=min(w,h); im=im.crop(((w-m)//2,(h-m)//2,(w+m)//2,(h+m)//2)).resize((96,96)); f=b64(im,48)
        except Exception: f=''
        peso+=len(f); of.append([o['t'][:110],round(o['p'],2),round(o['e'],2),o['s'][0],o['c'],1 if o['q'][0]=='R' else 0,o['n'],u,f])
    fm=base64.b64encode(open(f'{b}datos/salida/z/{id}.webp','rb').read()).decode(); peso+=len(fm)
    sal.append(dict(id=id,n=v['nom'],c=v['cat'],m=v['mar'],k=v['num'],q=[round(x) for x in(v['q1'],md,v['q3'])] if md else None,t=[round(x) for x in v['tot']],w=nue,o=of,f=fm,op=0))
    print(f"{id:22}{v['num']:4} q {sal[-1]['q']} nuevo {nue and (nue['p'],nue['c'])} | "+' / '.join(f"{o[1]+o[2]:.0f}{o[3]}{o[4]} {o[0][:44]}" for o in of[:3]))
json.dump(sal,open(b+'datos/final3.json','w'),ensure_ascii=False,separators=(',',':')); print('peso MB',peso/1e6, sum(v['k'] for v in sal))
