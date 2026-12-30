import os,json,numpy as np
from PIL import Image,ImageFilter,ImageDraw,ImageChops
b='./datos/salida/'; os.makedirs(b+'z',exist_ok=True); C=list(json.load(open('./foto-elegida2.json')))
def fuera(g):  # g: 255 objeto, 0 fondo -> rellena huecos interiores
    m=Image.new('L',(g.width+4,g.height+4),0); m.paste(g,(2,2)); ImageDraw.floodfill(m,(0,0),128); return m.point(lambda v:0 if v==128 else 255).crop((2,2,g.width+2,g.height+2))
FL={'ps5-slim-disco':7,'ps5-digital':5,'ps5-pro':5,'ps5-disco':9,'xbox-series-s':4,'switch-2':12,'iphone-16-pro-256':10,'iphone-17-pro-256':10,'galaxy-s24-256':8,'pixel-9-128':10,'pixel-8-128':14,'iphone-13-128':8,'iphone-14-128':8,'galaxy-s26-ultra-256':12,'ps4-fat':14,'wii':14,'3ds':14,'3ds-xl':12,'ds-lite':14,'watch-9-45':12,'watch-10-46':6,'watch-se-2-44':12,'watch-ultra-2':12,'xbox-360':14}
for k in C:
    if k in('rog-ally','airpods-4'):
        import cv2,hashlib; H=hashlib.md5(json.load(open('./foto-elegida2.json'))[k].encode()).hexdigest()[:12]
        c=cv2.imread(b+f'f/m{H}.webp'); hh,w=c.shape[:2]
        if k=='airpods-4': c=cv2.resize(c,None,fx=1.3,fy=1.3,interpolation=cv2.INTER_CUBIC); g=cv2.cvtColor(c,cv2.COLOR_BGR2GRAY); g=cv2.GaussianBlur(g,(5,5),0); m=np.where(g>112,255,0).astype('uint8')
        else:
            c=cv2.imread(b+'h/rog-ally.webp'); hh,w=c.shape[:2]; m=np.zeros((hh,w),'uint8')
            P=[(124,267),(141,251),(166,245),(229,246),(239,252),(500,253),(763,251),(773,246),(834,247),(857,255),(874,271),(891,301),(904,351),(913,420),(919,480),(920,530),(915,555),(904,576),(887,583),(850,581),(780,575),(500,574),(235,576),(165,587),(125,590),(101,583),(85,561),(77,530),(77,480),(83,430),(93,370),(106,310)]
            cv2.fillPoly(m,[np.array(P)],255); m=np.where(cv2.GaussianBlur(m,(15,15),0)>127,255,0).astype('uint8')
        m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((13,13),'uint8')); n,l,q,_=cv2.connectedComponentsWithStats(m); m=np.where(np.isin(l,[i for i in range(1,n) if q[i][4]>m.size*.02]),255,0).astype('uint8')
        a=fuera(Image.fromarray(m)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(1)); im=Image.fromarray(cv2.cvtColor(c,cv2.COLOR_BGR2RGB)).convert('RGBA'); im.putalpha(a)
    elif k in FL:
        im=Image.open(b+f'h/{k}.webp').convert('RGB'); g=ImageChops.difference(im,Image.new('RGB',im.size,'white')); r,gg,bb=g.split(); g=ImageChops.lighter(ImageChops.lighter(r,gg),bb).filter(ImageFilter.MedianFilter(3)).point(lambda v:255 if v>FL[k] else 0)
        g=fuera(g.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))); g=g.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(3))
        # solo piezas grandes
        a=np.array(g); from collections import deque
        import itertools
        try:
            from scipy import ndimage as nd; l,n=nd.label(a>0); s=nd.sum(a>0,l,range(1,n+1)); q=[i+1 for i,v in enumerate(s) if v>a.size*.004]; a=np.where(np.isin(l,q),255,0).astype('uint8')
        except ImportError: pass
        im=im.convert('RGBA'); im.putalpha(Image.fromarray(a).filter(ImageFilter.GaussianBlur(.9)))
    else:
        im=Image.open(b+f'g/{k}.webp').convert('RGBA'); a=im.getchannel('A')
        if k not in('airpods-max','sony-xm4','sony-xm5','bose-qc-ultra','galaxy-watch-7-44','galaxy-watch-ultra','ps1','airpods-4'): a=ImageChops.lighter(a,fuera(a.point(lambda v:255 if v>120 else 0)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.8)))
        if k in('rog-ally','airpods-4'): a=fuera(a.point(lambda v:255 if v>14 else 0)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(.9))
        im.putalpha(a)
    bb=im.getchannel('A').point(lambda v:255 if v>60 else 0).getbbox(); im=im.crop(bb)
    if k=='xbox-series-s': im=im.crop((0,0,int(im.width*.605),im.height))
    if k=='xbox-series-x': im=im.crop((int(im.width*.215),0,im.width,im.height))
    im.thumbnail((560,560),Image.LANCZOS); im.save(b+f'z/{k}.webp',quality=82,method=6)
im=Image.new('RGB',(12*160,6*160),'#c21a2a')
for i,k in enumerate(C):
    a=Image.open(b+f'z/{k}.webp').convert('RGBA'); a.thumbnail((150,150)); im.paste(a,(i%12*160+5,i//12*160+5),a)
im.save('./ho/z.png')
