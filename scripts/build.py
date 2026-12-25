"""Будує docs/feed.xml і docs/img/*.jpg з data/products.json.
Запуск: python scripts/build.py https://<user>.github.io/voyar-feed"""
import json,sys,os,subprocess,hashlib
from xml.sax.saxutils import escape
sys.path.insert(0,os.path.dirname(__file__)); import render
ROOT=os.path.join(os.path.dirname(__file__),'..'); OUT=os.path.join(ROOT,'docs'); CACHE=os.path.join(ROOT,'.cache')
base=sys.argv[1].rstrip('/')
os.makedirs(OUT+'/img',exist_ok=True); os.makedirs(CACHE,exist_ok=True)
items=json.load(open(os.path.join(ROOT,'data','products.json'))); rows=[]
MAN=os.path.join(ROOT,'data','rendered.json'); man=json.load(open(MAN)) if os.path.exists(MAN) else {}
VER=hashlib.md5(open(render.__file__,'rb').read()).hexdigest()[:8]
keep={hashlib.md5(i['url'].encode()).hexdigest()[:12]+'.jpg' for i in items}
for f in os.listdir(OUT+'/img'):
    if f not in keep: os.remove(os.path.join(OUT,'img',f))
for it in items:
    slug=hashlib.md5(it['url'].encode()).hexdigest()[:12]; raw=os.path.join(CACHE,slug)
    key=hashlib.md5(json.dumps([VER,it['name'],it['price'],it.get('old'),it['cat'],it['img']],ensure_ascii=False).encode()).hexdigest()
    dst=f'{OUT}/img/{slug}.jpg'
    if man.get(slug)!=key or not os.path.exists(dst):
        if not os.path.exists(raw): subprocess.run(['curl','-s','-m','30','-L','-o',raw,it['img']])
        try: render.card(it,raw,dst,'O','name_leftbanks'); man[slug]=key
        except Exception as e: print('skip',it['url'],e); continue
    price=it['old'] or it['price']
    sale=f"\n   <g:sale_price>{it['price']}.00 UAH</g:sale_price>" if it.get('old') else ''
    rows.append(f"""  <item>
   <g:id>{escape(it['sku'])}</g:id>
   <g:title>{escape(it['name'].strip())}</g:title>
   <g:description>{escape(it['desc'] or it['name'])}</g:description>
   <g:link>{escape(it['url'])}</g:link>
   <g:image_link>{base}/img/{slug}.jpg</g:image_link>
   <g:additional_image_link>{escape(it['img'])}</g:additional_image_link>
   <g:brand>{escape(it['brand'])}</g:brand>
   <g:condition>new</g:condition>
   <g:availability>{'in stock' if it['instock'] else 'out of stock'}</g:availability>
   <g:price>{price}.00 UAH</g:price>{sale}
   <g:product_type>{escape(it['cat'])}</g:product_type>
  </item>""")
xml='<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:g="http://base.google.com/ns/1.0">\n <channel>\n  <title>VOYAR</title>\n  <link>https://voyar.com.ua/</link>\n  <description>Брендований фід VOYAR для Meta</description>\n'+'\n'.join(rows)+'\n </channel>\n</rss>\n'
json.dump({k:v for k,v in man.items() if k+'.jpg' in keep},open(MAN,'w'),indent=0)
open(f'{OUT}/feed-fb.xml','w').write(xml); open(f'{OUT}/.nojekyll','w').close(); print(len(rows),'items')
