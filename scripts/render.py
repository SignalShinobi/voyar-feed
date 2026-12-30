# Генератор брендованих карток VOYAR 1080x1080
import json,random,math
from PIL import Image,ImageDraw,ImageFont,ImageOps,ImageFilter
import json,random,math
from PIL import Image,ImageDraw,ImageFont,ImageOps,ImageFilter
import os
A=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','assets')
OSW=os.path.join(A,'Oswald.ttf'); IF=A+'/'
BANKS_MIN_PRICE=int(os.environ.get('BANKS_MIN_PRICE','1000'))  # нижче цієї ціни наліпки банків не показуємо
BANKS=os.environ.get('BANKS','abank,mono').split(',')  # наліпки банків (є ще pumb, otp)
def osw(s,w='Bold'):
    f=ImageFont.truetype(OSW,s); f.set_variation_by_name(w); return f
def inter(s,n='Inter-Bold.otf'): return ImageFont.truetype(IF+n,s)
OL=(75,83,32); GOLD=(200,162,74); RED=(214,40,40); W=(255,255,255); INK=(25,25,20)
S=1080; PX=700  # panel start
def money(n): return f"{n:,}".replace(',',' ')+' грн'
def photo(path,size):
    im=Image.open(path).convert('RGBA'); bg=Image.new('RGBA',im.size,W); bg.alpha_composite(im)
    return ImageOps.contain(bg.convert('RGB'),size,Image.LANCZOS)
def fit(d,t,fontf,maxw,start):
    s=start
    while s>10:
        f=fontf(s)
        if d.textlength(t,font=f)<=maxw: return f
        s-=2
def gradient(w,h,c1,c2):
    g=Image.new('RGB',(w,h)); d=ImageDraw.Draw(g)
    for y in range(h):
        t=y/h; d.line([(0,y),(w,y)],fill=tuple(int(c1[i]+(c2[i]-c1[i])*t) for i in range(3)))
    return g
def camo(w,h,base):
    im=gradient(w,h,base[0],base[1]).convert('RGBA'); random.seed(3)
    lay=Image.new('RGBA',(w,h)); d=ImageDraw.Draw(lay)
    cols=[(40,45,18,90),(110,115,60,70),(25,28,12,90)]
    for _ in range(60):
        x,y=random.randint(-50,w),random.randint(-50,h); r=random.randint(25,70)
        pts=[(x+math.cos(a)*r*random.uniform(.5,1.3),y+math.sin(a)*r*random.uniform(.5,1.3)) for a in [i*math.pi/5 for i in range(10)]]
        d.polygon(pts,fill=random.choice(cols))
    lay=lay.filter(ImageFilter.GaussianBlur(4)); im.alpha_composite(lay); return im
def snow(w,h,base):
    im=gradient(w,h,base[0],base[1]).convert('RGBA'); random.seed(5)
    lay=Image.new('RGBA',(w,h)); d=ImageDraw.Draw(lay)
    for _ in range(140):
        x,y=random.randint(0,w),random.randint(0,h); r=random.choice([2,2,3,4,6])
        d.ellipse([x-r,y-r,x+r,y+r],fill=(255,255,255,random.randint(60,200)))
    for _ in range(7):  # flakes
        x,y=random.randint(20,w-20),random.randint(0,h); r=random.randint(18,40)
        for a in range(6):
            ang=a*math.pi/3; d.line([(x,y),(x+math.cos(ang)*r,y+math.sin(ang)*r)],fill=(255,255,255,110),width=3)
    glow=Image.new('RGBA',(w,h)); g=ImageDraw.Draw(glow)
    for _ in range(10):
        x,y=random.randint(0,w),random.randint(0,h); r=random.randint(8,16)
        g.ellipse([x-r,y-r,x+r,y+r],fill=(255,210,120,200))
    glow=glow.filter(ImageFilter.GaussianBlur(10))
    im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1))); im.alpha_composite(glow); return im

def bank_icon(name,r):
    s=2*r; c=Image.new('RGBA',(s,s),(0,0,0,0)); d=ImageDraw.Draw(c)
    lg=Image.open(os.path.join(A,'banks',name+'.png')).convert('RGBA')
    if name=='abank':
        lg=lg.resize((s,s),Image.LANCZOS); m=Image.new('L',(s,s),0); ImageDraw.Draw(m).ellipse([0,0,s-1,s-1],fill=255)
        c.paste(lg,(0,0),Image.composite(lg.getchannel('A'),m,m)); return c
    d.ellipse([0,0,s-1,s-1],fill=W)
    k={'pumb':.78,'mono':.62,'otp':.66}[name]; lg=ImageOps.contain(lg,(int(s*k),int(s*k)),Image.LANCZOS)
    c.alpha_composite(lg,((s-lg.width)//2,(s-lg.height)//2)); return c
def banks_row(im,x,y,r=34,gap=12):
    for i,n in enumerate(BANKS):
        cx=x+i*(2*r+gap)
        sh=Image.new('RGBA',im.size); ImageDraw.Draw(sh).ellipse([cx,y+5,cx+2*r,y+2*r+5],fill=(0,0,0,70))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6))); im.alpha_composite(bank_icon(n,r),(cx,y))
    d=ImageDraw.Draw(im); tx=x+len(BANKS)*(2*r+gap)+8
    d.text((tx,y+r-20),'Оплата частинами',font=inter(27,'Inter-ExtraBold.otf'),fill=INK,anchor='lm')
    d.text((tx,y+r+20),'до 6 платежів',font=inter(26,'Inter-SemiBold.otf'),fill=(90,90,80),anchor='lm')

def flake(d,x,y,r,col,w):
    for a in range(6):
        ang=a*math.pi/3+math.pi/6; ex,ey=x+math.cos(ang)*r,y+math.sin(ang)*r
        d.line([(x,y),(ex,ey)],fill=col,width=w)
        for t in (0.45,0.7):
            bx,by=x+math.cos(ang)*r*t,y+math.sin(ang)*r*t
            for s in (-1,1):
                a2=ang+s*math.pi/4; L=r*0.28*(1.2-t)
                d.line([(bx,by),(bx+math.cos(a2)*L*1.6,by+math.sin(a2)*L*1.6)],fill=col,width=max(1,w-1))
def winter(w,h,c1,c2,warm,seed):
    random.seed(seed); im=gradient(w,h,c1,c2).convert('RGBA')
    # light sweep
    sw=Image.new('RGBA',(w,h)); ImageDraw.Draw(sw).ellipse([-w*0.6,h*0.25,w*1.4,h*0.75],fill=(255,255,255,35))
    im.alpha_composite(sw.filter(ImageFilter.GaussianBlur(80)))
    bok=Image.new('RGBA',(w,h)); d=ImageDraw.Draw(bok)
    for _ in range(26):
        x,y=random.randint(-20,w+20),random.randint(0,h); r=random.randint(10,38)
        d.ellipse([x-r,y-r,x+r,y+r],fill=warm+(random.randint(60,150),))
    im.alpha_composite(bok.filter(ImageFilter.GaussianBlur(9)))
    fl=Image.new('RGBA',(w,h)); d=ImageDraw.Draw(fl)
    for x,y,r in [(40,40,46),(330,390,34),(30,700,40),(320,930,52),(60,1010,24)]:
        flake(d,x,y,r,(255,255,255,150),4)
    for _ in range(120):
        x,y=random.randint(0,w),random.randint(0,h); r=random.choice([1.5,2,2,3,4])
        d.ellipse([x-r,y-r,x+r,y+r],fill=(255,255,255,random.randint(90,220)))
    im.alpha_composite(fl.filter(ImageFilter.GaussianBlur(0.6)))
    sp=Image.new('RGBA',(w,h)); d=ImageDraw.Draw(sp)
    for _ in range(9):
        x,y=random.randint(10,w-10),random.randint(0,h); L=random.randint(8,16)
        d.line([(x-L,y),(x+L,y)],fill=(255,235,170,230),width=2); d.line([(x,y-L),(x,y+L)],fill=(255,235,170,230),width=2)
        d.ellipse([x-3,y-3,x+3,y+3],fill=(255,250,220,255))
    im.alpha_composite(sp); return im
def shield_icon(size,gold=True):
    s=Image.open(os.path.join(A,"shield.png")).convert('RGBA'); return s.resize((size,int(size*s.height/s.width)),Image.LANCZOS)
def wrap(d,t,font,maxw,maxl):
    words=t.split(); lines=[]; cur=''
    for w in words:
        n=(cur+' '+w).strip()
        if d.textlength(n,font=font)<=maxw: cur=n
        else: lines.append(cur); cur=w
    lines.append(cur); lines=[l for l in lines if l]
    if len(lines)>maxl: lines=lines[:maxl]; lines[-1]=lines[-1].rstrip(',.;:-—|')+'…'
    return lines
def clean_name(n):
    import re
    n=re.sub(r'\s*[|\\]\s*',' ',n); return re.sub(r'\s+',' ',n).strip()
def card(it,src,out,bg,layout='banks_left'):
    im=Image.new('RGBA',(S,S),W)
    ph=S-230 if layout=='banks_left' else (S-300 if layout=='name_panelbanks' else S-380)
    p=photo(src,(PX-70,ph)); im.paste(p,(35+(PX-70-p.width)//2,30+(ph-p.height)//2))
    W2=S-PX; cx=PX+W2//2
    panel=winter(W2,S,(28,52,96),(12,24,52),(255,190,90),7) if bg=='N' else winter(W2,S,(70,82,36),(24,30,12),(255,200,110),11)
    im.paste(panel,(PX,0)); d=ImageDraw.Draw(im)
    lg=Image.open(os.path.join(A,"logo_dark.png")).convert('RGBA'); r=(W2-60)/lg.width; lg=lg.resize((W2-60,int(lg.height*r)),Image.LANCZOS)
    im.alpha_composite(lg,(PX+30,70)); d=ImageDraw.Draw(im)
    cat=it['cat'].upper(); f=fit(d,cat,lambda s:osw(s,'SemiBold'),W2-90,40); tw=d.textlength(cat,font=f)
    chip=(235,120,40) if bg=='N' else GOLD
    d.rounded_rectangle([cx-tw/2-24,220,cx+tw/2+24,286],14,fill=chip); d.text((cx,253),cat,font=f,fill=W if bg=='N' else INK,anchor='mm')
    # center icon + small slogan
    gl=Image.new('RGBA',im.size); ImageDraw.Draw(gl).ellipse([cx-120,330,cx+120,570],fill=(255,210,130,110))
    im.alpha_composite(gl.filter(ImageFilter.GaussianBlur(35)))
    ic=shield_icon(150); im.alpha_composite(ic,(cx-75,365)); d=ImageDraw.Draw(im)
    for i,l in enumerate(['СПОРЯДЖЕННЯ,','ЩО НЕ ПІДВЕДЕ']):
        d.text((cx,580+i*34),l,font=osw(28,'Medium'),fill=(255,255,255,230),anchor='mm')
    price,old=it['price'],it.get('old'); y=760
    if old and old>price:
        t=money(old); f=osw(44,'Medium'); d.text((PX+28,y-24),t,font=f,fill=(225,230,240),anchor='ls')
        b=d.textbbox((PX+28,y-24),t,font=f,anchor='ls'); d.line([(b[0]-4,(b[1]+b[3])//2+2),(b[2]+4,(b[1]+b[3])//2+2)],fill=RED,width=6)
    d.rectangle([PX,y,S,y+120],fill=RED)
    f=fit(d,money(price),lambda s:osw(s,'Bold'),W2-40,92); d.text((cx,y+60),money(price),font=f,fill=W,anchor='mm')
    if old and old>price:
        st=Image.new('RGBA',(150,150)); sd=ImageDraw.Draw(st)
        sd.ellipse([4,4,146,146],fill=(255,205,60),outline=W,width=5)
        sd.text((75,68),f"−{round((old-price)*100/old)}%",font=osw(50,'Bold'),fill=INK,anchor='mm')
        sd.text((75,108),'ЗНИЖКА',font=inter(17,'Inter-ExtraBold.otf'),fill=INK,anchor='mm')
        st=st.rotate(12,resample=Image.BICUBIC)
        sh=Image.new('RGBA',im.size); ImageDraw.Draw(sh).ellipse([S-150,y-110,S-10,y+30],fill=(0,0,0,90)); im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
        im.alpha_composite(st,(S-162,y-128))
    d=ImageDraw.Draw(im)
    if layout!='banks_left':
        nf=inter(36,'Inter-ExtraBold.otf'); lines=wrap(d,clean_name(it['name']),nf,PX-80,3)
        y0=S-40-len(lines)*46
        for i,l in enumerate(lines): d.text((40,y0+i*46),l,font=nf,fill=INK)
    if price>=BANKS_MIN_PRICE:
        if layout=='banks_left': banks_row(im,40,S-130)
        elif layout=='name_leftbanks': banks_row(im,40,S-40-3*46-96)
        else:
            r=30; gap=12; tot=len(BANKS)*2*r+(len(BANKS)-1)*gap; x0=cx-tot//2
            for i,n in enumerate(BANKS):
                xx=x0+i*(2*r+gap); im.alpha_composite(bank_icon(n,r),(xx,905))
            d=ImageDraw.Draw(im)
            d.text((cx,1000),'Оплата частинами',font=inter(27,'Inter-ExtraBold.otf'),fill=W,anchor='mm')
            d.text((cx,1036),'до 6 платежів',font=inter(25,'Inter-SemiBold.otf'),fill=(235,225,190),anchor='mm')
    im.convert('RGB').save(out,quality=90)
