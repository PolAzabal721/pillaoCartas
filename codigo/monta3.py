import base64
b='./'; F=lambda p:base64.b64encode(open(b+p,'rb').read()).decode(); X='npm/x-fontsource-variable-'
L=[('Bricolage Grotesque','700 800','let/89ae7db39135.woff2',''),('Figtree','400 700','let/eebd10fa1eb9.woff2',''),('Unbounded','200 900',X+'unbounded/package/files/unbounded-latin-wght-normal.woff2',''),('Rubik','300 900',X+'rubik/package/files/rubik-latin-wght-normal.woff2',''),('Archivo','100 900',X+'archivo/package/files/archivo-latin-standard-normal.woff2','font-stretch:62% 125%;')]
l=''.join(f'@font-face{{font-family:"{n}";font-weight:{w};{s}font-display:swap;src:url(data:font/woff2;base64,{F(p)}) format("woff2")}}' for n,w,p,s in L)
h=open(b+'tres.html').read().replace('/*LETRAS*/',l).replace('/*COMUN*/',open(b+'comun.css').read()).replace('/*JS*/',open(b+'comun.js').read()).replace('/*DATOS*/',open(b+'datos/final2.json').read().replace('</','<\\/'))
open(b+'Pillao Tecno tres disenos.html','w').write(h); print(len(h)/1e6,'MB')
