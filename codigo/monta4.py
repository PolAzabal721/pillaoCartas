import base64
b='./'; F=lambda p:base64.b64encode(open(b+p,'rb').read()).decode(); X='npm/x-fontsource-variable-'
L=[('Bricolage Grotesque','700 800','let/89ae7db39135.woff2',''),('Figtree','400 700','let/eebd10fa1eb9.woff2','')]
l=''.join(f'@font-face{{font-family:"{n}";font-weight:{w};{s}font-display:swap;src:url(data:font/woff2;base64,{F(p)}) format("woff2")}}' for n,w,p,s in L)
h=open(b+'mezcla.html').read().replace('/*LETRAS*/',l).replace('/*COMUN*/',open(b+'comun.css').read()).replace('/*JS*/',open(b+'comun-m.js').read()).replace('/*DATOS*/',open(b+'datos/final3.json').read().replace('</','<\\/'))
open(b+'Pillao Tecno mezcla.html','w').write(h); print(len(h)/1e6,'MB')
