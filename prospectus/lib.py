R='..'
P=R+'/public/photos/';H=R+'/public/hero/';RN=R+'/public/renders/';PL=R+'/public/plans/'
CSS='''
@font-face{font-family:"Archivo";src:url("../src/app/fonts/archivo-latin-standard-normal.woff2");font-weight:100 900}
@font-face{font-family:"Inter";src:url("../src/app/fonts/inter-latin-wght-normal.woff2");font-weight:100 900}
@font-face{font-family:"Newsreader";src:url("../src/app/fonts/newsreader-latin-wght-normal.woff2");font-weight:200 800}
@font-face{font-family:"Newsreader";src:url("../src/app/fonts/newsreader-latin-wght-italic.woff2");font-weight:200 800;font-style:italic}
@page{size:210mm 297mm;margin:0}
:root{--dk:DK;--bg:BG;--gold:#c99a3f;--gold2:#f1d58e;--goldd:#7d5a1a;--ink:#1a1f2e;--mute:#566074}
*{box-sizing:border-box;margin:0;padding:0}html{-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{font-family:Inter,sans-serif;color:var(--ink);font-size:10.6pt;line-height:1.6}
.pg{width:210mm;height:297mm;position:relative;overflow:hidden;page-break-after:always;background:var(--bg);padding:16mm 16mm 19mm}
.col{display:flex;flex-direction:column;height:100%;gap:5mm}
.dark{background:var(--dk);color:#e8e6df}
h1,h2,h3,h4{font-family:Archivo;font-weight:700;line-height:1.12}
.eb{font-family:Archivo;font-weight:600;letter-spacing:.28em;text-transform:uppercase;font-size:7.5pt;color:var(--goldd)}.dark .eb,.full .eb{color:var(--gold2)}
h2{font-size:27pt;margin-top:2mm}.rule{height:2px;width:24mm;background:linear-gradient(90deg,#8b6522,#f1d58e);margin-top:4mm}
.lead{font-family:Newsreader;font-style:italic;font-size:14pt;line-height:1.4}
p{margin:0}.t p+p{margin-top:3mm}
img{display:block;object-fit:cover;width:100%}.grow{flex:1;min-height:0;height:0}
.foot{position:absolute;left:16mm;right:16mm;bottom:7mm;display:flex;justify-content:space-between;font-family:Archivo;font-size:6.8pt;letter-spacing:.18em;text-transform:uppercase;color:var(--mute);border-top:1px solid rgba(125,90,26,.35);padding-top:2mm;background:var(--bg)}
.dark .foot,.full .foot{color:#c9cfdf;background:transparent;border-color:rgba(241,213,142,.4)}
.smp{position:absolute;top:5mm;right:9mm;font-size:6.3pt;letter-spacing:.14em;text-transform:uppercase;color:#a33;font-family:Archivo;z-index:5}.full .smp{color:#f5c0c0}
.g2{display:grid;grid-template-columns:1fr 1fr;gap:5mm}.g3{display:grid;grid-template-columns:repeat(3,1fr);gap:4mm}.g4{display:grid;grid-template-columns:repeat(4,1fr);gap:3mm}
.stat{background:var(--dk);color:#fff;padding:5mm 3mm;border-top:3px solid var(--gold)}.stat b{display:block;font-family:Archivo;font-size:20pt;color:var(--gold2)}.stat span{font-size:6.8pt;letter-spacing:.07em;text-transform:uppercase;color:#c9cfdf}
.card{background:#fff;border:1px solid rgba(125,90,26,.25);padding:4mm;display:flex;flex-direction:column}.card h4{font-size:11pt;margin-bottom:1.5mm}.card p{font-size:9.4pt;color:var(--mute)}
.card img{height:42mm;margin:-4mm -4mm 3mm;width:calc(100% + 8mm)}
ul.l{list-style:none}ul.l li{position:relative;padding-left:6mm;margin-bottom:2.4mm}ul.l li:before{content:"";position:absolute;left:0;top:2.3mm;width:2mm;height:2mm;background:var(--gold);transform:rotate(45deg)}
table{width:100%;border-collapse:collapse;font-size:10pt}th{background:var(--dk);color:var(--gold2);text-align:left;padding:2.6mm 3mm;font-family:Archivo;font-size:7.5pt;letter-spacing:.1em;text-transform:uppercase}td{padding:2.6mm 3mm;border-bottom:1px solid rgba(125,90,26,.25)}tr:nth-child(even) td{background:rgba(125,90,26,.06)}
.q{border-left:3px solid var(--gold);padding:2mm 0 2mm 5mm;font-family:Newsreader;font-style:italic;font-size:15pt}
.tl{border-left:2px solid var(--gold);margin-left:3mm;padding-left:7mm}.tl div{position:relative;margin-bottom:6mm}.tl div:before{content:"";position:absolute;left:-9.2mm;top:1.3mm;width:3mm;height:3mm;background:var(--gold);border-radius:50%}.tl b{font-family:Archivo}
.band{background:var(--dk);color:#fff;padding:6mm 7mm}.band h3{color:var(--gold2);font-size:13pt;margin-bottom:2mm}
.toc li{display:flex;justify-content:space-between;border-bottom:1px dotted rgba(125,90,26,.5);padding:2.4mm 0;font-size:11.5pt;list-style:none}.toc li b{font-family:Archivo;color:var(--goldd)}
.full{padding:0;color:#fff}.full>img{position:absolute;inset:0;height:100%}.full .sh{position:absolute;inset:0;background:linear-gradient(180deg,rgba(10,18,40,.9),rgba(10,18,40,.25) 40%,rgba(10,18,40,.92))}
.full .in{position:relative;height:100%;padding:22mm 18mm 22mm;display:flex;flex-direction:column;justify-content:space-between}
.full h1{font-size:40pt;color:#fff}.full h1 span{color:var(--gold2)}.full .sub{font-family:Newsreader;font-style:italic;font-size:16pt;color:#f3ecd6;margin-top:4mm}
.num{font-family:Archivo;font-weight:800;font-size:90pt;color:var(--gold2);line-height:1;opacity:.9}
.side{padding:0;display:grid;grid-template-columns:1fr 78mm}.side .l{padding:16mm 10mm 19mm 16mm}.side .r img{height:100%}
.swatch{display:flex;gap:3mm}.swatch div{flex:1;padding:4mm;color:#fff;font-size:8.5pt}
.bar{height:5mm;background:rgba(125,90,26,.15);margin:1.2mm 0 3mm}.bar i{display:block;height:100%;background:linear-gradient(90deg,#8b6522,#f1d58e)}
'''
class Doc:
    def __init__(s,title,dk,bg,label):
        s.t=title;s.dk=dk;s.bg=bg;s.label=label;s.pages=[]
    def n(s): return len(s.pages)+1
    def add(s,html,cls='',foot=True):
        n=s.n()
        f=f'<div class="foot"><span>{s.label}</span><span>{n:02d}</span></div>' if foot else ''
        s.pages.append(f'<section class="pg {cls}"><div class="smp">Sample content · dummy design</div>{html}{f}</section>')
    def save(s,fn):
        css=CSS.replace('DK',s.dk).replace('BG',s.bg)
        open(fn,'w').write(f'<!doctype html><html><head><meta charset="utf-8"><title>{s.t}</title><style>{css}</style></head><body>{"".join(s.pages)}</body></html>')
def hd(eb,t,lead=None): return f'<div><div class="eb">{eb}</div><h2>{t}</h2><div class="rule"></div></div>'+(f'<p class="lead">{lead}</p>' if lead else '')
def im(src,pos='50% 50%',grow=True,h=None):
    st=f'object-position:{pos};'+(f'height:{h}mm;' if h else '')
    return f'<img class="{"grow" if grow else ""}" src="{src}" style="{st}"/>'
def txt(*ps): return '<div class="t">'+''.join(f'<p>{p}</p>' for p in ps)+'</div>'
def ul(items): return '<ul class="l">'+''.join(f'<li>{i}</li>' for i in items)+'</ul>'
def cols(a,b): return f'<div class="g2"><div>{a}</div><div>{b}</div></div>'
def stats(a): return f'<div class="g{len(a)}">'+''.join(f'<div class="stat"><b>{x}</b><span>{y}</span></div>' for x,y in a)+'</div>'
def table(h,rows): return '<table><tr>'+''.join(f'<th>{x}</th>' for x in h)+'</tr>'+''.join('<tr>'+''.join(f'<td>{c}</td>' for c in r)+'</tr>' for r in rows)+'</table>'
def tl(items): return '<div class="tl">'+''.join(f'<div><b>{a}</b><br>{b}</div>' for a,b in items)+'</div>'
def card(img,t,p,pos='50% 50%'): return f'<div class="card"><img src="{img}" style="object-position:{pos}"/><h4>{t}</h4><p>{p}</p></div>'
def cards(l): return f'<div class="g{len(l)}">'+''.join(card(*c) for c in l)+'</div>'
def toc(rows): return '<ul class="toc">'+''.join(f'<li><span>{a}</span><b>{b}</b></li>' for a,b in rows)+'</ul>'
def col(*h): return '<div class="col">'+''.join(h)+'</div>'
def band(t,b): return f'<div class="band"><h3>{t}</h3>{b}</div>'
def bars(rows): return ''.join(f'<div><b style="font-size:9.5pt">{a}</b> <span style="float:right;color:var(--mute)">{v}%</span><div class="bar"><i style="width:{v}%"></i></div></div>' for a,v in rows)
def divider(doc,num,title,sub,img,pos='50% 50%'):
    doc.add(f'<img src="{img}" style="object-position:{pos}"/><div class="sh"></div><div class="in"><div class="eb">Chapter {num:02d}</div><div><div class="num">{num:02d}</div><h1>{title}</h1><div class="sub">{sub}</div></div><div></div></div>','full')
def cover(doc,logo,eb,t1,t2,sub,foot,img,pos='50% 50%',logow=60):
    doc.add(f'<img src="{img}" style="object-position:{pos}"/><div class="sh"></div><div class="in"><div><img src="{logo}" style="width:{logow}mm;height:auto"/></div><div><div class="eb">{eb}</div><h1>{t1} <span>{t2}</span></h1><div class="sub">{sub}</div></div><div style="font-family:Archivo;font-size:8pt;letter-spacing:.18em;text-transform:uppercase;color:#f1d58e;border-top:1px solid rgba(241,213,142,.4);padding-top:4mm">{foot}</div></div>','full',False)
def back(doc,img,eb,t,lines,pos='50% 50%'):
    doc.add(f'<img src="{img}" style="object-position:{pos}"/><div class="sh"></div><div class="in"><div class="eb">{eb}</div><div><h1 style="font-size:34pt">{t}</h1><div class="rule"></div><div style="font-size:13pt;line-height:1.8;margin-top:6mm">{"<br>".join(lines)}</div></div><div></div></div>','full')
def side(doc,eb,t,body,img,pos='50% 50%',lead=None):
    doc.add(f'<div class="l"><div class="col">{hd(eb,t,lead)}{body}</div></div><div class="r"><img src="{img}" style="object-position:{pos}"/></div>','side')
U='img/'
def rs(n): return f'Rs {n:,}'
def credits(doc,rows):
    return table(['Photo','Photographer (Unsplash)'],rows)
