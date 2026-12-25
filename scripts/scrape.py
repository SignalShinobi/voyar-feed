"""Збирає дані товарів з voyar.com.ua у data/products.json згідно з data/selection.txt.
selection.txt: по рядку — посилання на товар, або `cat:Назва категорії` (усі товари категорії),
або `-посилання` (виключити). Рядки з # — коментарі."""
import re,json,html,os,sys,urllib.request
from concurrent.futures import ThreadPoolExecutor
ROOT=os.path.join(os.path.dirname(__file__),'..'); UA={'User-Agent':'Mozilla/5.0 (voyar-feed)'}
COOKIE=''
def get(u):
    global COOKIE
    for _ in range(2):
        req=urllib.request.Request(u,headers={**UA,'Cookie':COOKIE})
        t=urllib.request.urlopen(req,timeout=40).read().decode('utf-8','replace')
        m=re.search(r'defaultHash = "([a-f0-9]+)"',t)
        if m and len(t)<3000: COOKIE='challenge_passed='+m.group(1); continue
        return t
    return t
def parse(u):
    try:
        h=get(u)
        name=json.loads('"'+re.search(r'"name":\s*"((?:[^"\\]|\\.)*)"',h).group(1)+'"')
        img=re.search(r'og:image" content="([^"]+)',h).group(1)
        dm=re.search(r'og:description" content="([^"]*)',h) or re.search(r'name="description" content="([^"]*)',h)
        prices=[int(float(x)) for x in re.findall(r'"price":\s*([\d.]+)',h)]
        sku=re.search(r'"sku":\s*"([^"]+)"',h) or re.search(r'"mpn":\s*"([^"]+)"',h)
        brand=re.search(r'"brand":\s*\{[^}]*"name":\s*"([^"]+)"',h)
        b=h[h.find('BreadcrumbList'):][:3000]; names=re.findall(r'"name":\s*"([^"]+)"',b); i=names.index('Головна')
        return dict(url=u,name=html.unescape(name),img=img,desc=html.unescape(dm.group(1)) if dm else '',price=prices[0],
            old=max(prices) if max(prices)>prices[0] else None,sku=sku.group(1) if sku else u.rstrip('/').split('/')[-1][:50],
            brand=brand.group(1) if brand else 'VOYAR',cat=names[i+1] if len(names)>i+1 else '',instock='InStock' in h)
    except Exception as e: print('skip',u,e); return None
rules=[l.strip() for l in open(os.path.join(ROOT,'data','selection.txt'),encoding='utf-8') if l.strip() and not l.startswith('#')]
cats={r[4:].strip().lower() for r in rules if r.startswith('cat:')}
excl={r[1:].strip() for r in rules if r.startswith('-')}
urls=[r for r in rules if r.startswith('http')]
if cats:
    sm=get('https://voyar.com.ua/sitemap.xml'); allu=[]
    for s in re.findall(r'<loc>([^<]*catalog-sitemap[^<]*)</loc>',sm): allu+=re.findall(r'<loc>([^<]+)</loc>',get(s))
    cand=[u for u in allu if u not in urls]
else: cand=[]
get('https://voyar.com.ua/')
with ThreadPoolExecutor(8) as ex: res=list(ex.map(parse,urls+cand))
out=[]; seen=set()
for r,u in zip(res,urls+cand):
    if not r or u in excl or u in seen: continue
    if u in urls or r['cat'].lower() in cats: out.append(r); seen.add(u)
P=os.path.join(ROOT,'data','products.json')
prev=len(json.load(open(P,encoding='utf-8'))) if os.path.exists(P) else 0
if prev and len(out)<prev*0.7:
    sys.exit(f'Зібрано лише {len(out)} з {prev} товарів: схоже, сайт заблокував запити. Фід не змінюю.')
json.dump(out,open(P,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print(len(out),'products')
