"""Пирожок: the picture as a pure function of time. frame(t) -> 1080x1920 BGR."""
import cv2,numpy as np,json,os
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(1)
H=os.path.dirname(os.path.abspath(__file__));A=H+'/assets/'
VW,VH=1920,1080
def cl(x,a=0.,b=1.):return min(b,max(a,x))
def ss(x,a=0.,b=1.):
    t=cl((x-a)/(b-a));return t*t*(3-2*t)
def io(x,a,b):
    t=cl((x-a)/(b-a));return .5-.5*np.cos(np.pi*t)
def lp(a,b,t):return a+(b-a)*t
def nss(x,a,b):
    t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
sin=np.sin
# ---------- timeline from the voice ----------
D=json.load(open(H+'/voice/dur.json'));L=json.load(open(H+'/lines.json'))
GAP={'01':5.2,'02':1.0,'03':.7,'04':1.2,'05':1.3,'06':.8,'07':.9,'08':2.2,'09':2.6,'10':1.0,'11':.7,'12':1.0,'13':.9,'14':1.0,'15':1.1,'16':.9,'17':2.0}
T0={};T1={};_t=0
for l in L:
    _t+=GAP[l['id']];T0[l['id']]=_t;_t+=D[l['id']];T1[l['id']]=_t
CUT=dict(s2=T0['04']-.7,s3=T0['05']-.8,sky=T0['08']-1.3,s4=T0['09']-1.5,s4b=T0['12']-.5,s4c=T0['13']-.45,s5=T0['14']-.5,s5b=T0['15']-.6,s6=T0['17']-1.3)
END=T1['17']+1.6;DUR=round(END+8.0,2)
TK=json.load(open(H+'/voice/talk.json'))
def talk(t,role):
    """how open the mouth is (0..1) while this character speaks, else None"""
    for i,a in T0.items():
        if a<=t<T1[i]:
            for g in TK[i]['seg']:
                if g['role']==role and g['t0']<=t-a<g['t1']:
                    e=TK[i]['env'];x=(t-a)*60;k=int(x);return lp(e[min(k,len(e)-1)],e[min(k+1,len(e)-1)],x-k)*ss(t-a,g['t0'],g['t0']+.08)*(1-ss(t-a,g['t1']-.1,g['t1']))
    return None
# ---------- textures ----------
_T={}
def tex(n):
    if n not in _T:
        im=cv2.imread(A+n,-1);_T[n]=[im,cv2.resize(im,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA),cv2.resize(im,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA)]
    return _T[n]
class View:
    def __init__(s,cx,cy,w):s.cx,s.cy,s.w=cx,cy,w;s.k=VW/w
    def grid(s,q=8):
        n,m=VW//q+2,VH//q+2
        u=(np.arange(n)-.5)*q;v=(np.arange(m)-.5)*q
        X,Y=np.meshgrid(u.astype(np.float32),v.astype(np.float32));return s.cx+(X-VW/2)/s.k,s.cy+(Y-VH/2)/s.k
    def px(s,x,y):return (x-s.cx)*s.k+VW/2,(y-s.cy)*s.k+VH/2
def upm(m,q=8):return cv2.resize(m,None,fx=q,fy=q,interpolation=cv2.INTER_LINEAR)[q:q+VH,q:q+VW]
def warp(x,y,W):
    for w in W:
        g=np.exp(-(((x-w['c'][0])/w['r'][0])**2+((y-w['c'][1])/w['r'][1])**2)**w.get('p',1))
        dx=np.zeros_like(x);dy=np.zeros_like(x)
        if 'a' in w:
            px,py=w['v'];ca,sa=np.cos(-w['a']),np.sin(-w['a']);rx,ry=x-px,y-py
            dx+=ca*rx-sa*ry-rx;dy+=sa*rx+ca*ry-ry
        if 's' in w:dx+=(x-w['c'][0])*(1/w['s'][0]-1);dy+=(y-w['c'][1])*(1/w['s'][1]-1)
        if 'd' in w:dx-=w['d'][0];dy-=w['d'][1]
        x=x+g*dx;y=y+g*dy
    return x,y
def layer(out,V,n,W=(),pos=(0,0),an=(0,0),s=1.,f=1,r=0.,al=1.,tint=None,clip=None,add=None):
    """n: texture in src px*4. pos: where local anchor `an` lands in the scene."""
    X,Y=V.grid();x,y=X-pos[0],Y-pos[1]
    if r:c,q=np.cos(-r),np.sin(-r);x,y=c*x-q*y,q*x+c*y
    x=x/(s*f)+an[0];y=y/s+an[1]
    if W:x,y=warp(x,y,W)
    mp=tex(n);k=V.k*s;i=0 if k>2.6 else 1 if k>1.3 else 2;z=4/2**i
    mx,my=(upm(x.astype(np.float32))*z-.5).astype(np.float32),(upm(y.astype(np.float32))*z-.5).astype(np.float32);op=mp[i].shape[2]==3
    im=cv2.remap(mp[i],mx,my,cv2.INTER_CUBIC if k>4.5 else cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT if op else cv2.BORDER_CONSTANT,borderValue=(0,0,0,0)).astype(np.float32)
    if op:
        if tint is not None:im*=np.array(tint,np.float32)
        if clip is None:return im
        return out*(1-clip)+im*clip
    a=im[...,3:]*(al/255);c=im[...,:3]*al
    if tint is not None:c=c*np.array(tint,np.float32)
    if add is not None:c=c+a*np.array(add,np.float32)
    if clip is not None:a=a*clip;c=c*clip
    out*=1-a;out+=c;return out
# ---------- light, steam, sparkles ----------
rng=np.random.default_rng(7)
def fbm(h,w,sc,seed,oc=4):
    r=np.random.default_rng(seed);o=np.zeros((h,w),np.float32);a=1;t=0
    for i in range(oc):
        n=r.random((int(sc*2**i)+3,int(sc*2**i*w/h)+3)).astype(np.float32);o+=a*cv2.resize(n,(w,h),interpolation=cv2.INTER_CUBIC);t+=a;a*=.5
    return o/t
def tile(n,seed,sc=6,oc=5,bl=0):
    q=np.random.default_rng(seed);o=np.zeros((n,n),np.float32);a=1;t=0
    for i in range(oc):
        k=sc*2**i;g=np.tile(q.random((k,k)).astype(np.float32),(3,3));o+=a*cv2.resize(g,(3*n,3*n),interpolation=cv2.INTER_CUBIC)[n:2*n,n:2*n];t+=a;a*=.5
    o=np.pad(o/t,8,'wrap');return (cv2.GaussianBlur(o,(0,0),bl) if bl else o)[8:-8,8:-8].copy()
NS=tile(512,14,5,3,2.2);NS2=tile(512,15,5,3,2.2);NZ=tile(512,3);NZ2=tile(512,9)
PAPER=1+(fbm(VH,VW,90,5,3)-.5)*.055;PAPER=PAPER[...,None]
_u,_v=np.meshgrid(np.linspace(-1,1,VW),np.linspace(-1,1,VH));VIG=(1-.20*nss(np.hypot(_u*.85,_v*.8),.55,1.35))[...,None].astype(np.float32)
def nz(N,x,y):return cv2.remap(N,(x%512).astype(np.float32),(y%512).astype(np.float32),1,borderMode=cv2.BORDER_WRAP)
GOLD=np.array((120,205,255),np.float32);WARM=np.array((165,222,255),np.float32)
def scr(o,l):o+=l*(1-np.clip(o,0,255)/300);return o
def glow(o,V,x,y,r,col,a):
    X,Y=V.grid(16);g=np.exp(-((X-x)**2+(Y-y)**2)/(r*r)).astype(np.float32);return scr(o,upm(g,16)[...,None]*np.array(col,np.float32)*a)
def steam(o,V,x,y,h,t,a=.6,w=26,col=(228,238,250)):
    X,Y=V.grid();v=(y-Y)/h;m=nss(v,-.05,.18)*(1-nss(v,.45,1.05));cx=x+10*np.sin(v*4.2-t*.9)*v+4*sin(t*.5)
    b=np.exp(-((X-cx)/(w*(.6+.9*np.clip(v,0,2))))**2);n=nz(NZ,(X*2.2+18*np.sin(Y*.05+t*.6)),Y*1.5+t*46);k=m*b*nss(n,.42,.72)*a
    k=upm(k.astype(np.float32))[...,None];o*=1-k*.75;o+=np.array(col,np.float32)*k*.75;return o
def rays(o,V,t,a=.3):
    X,Y=V.grid(16);u=(X-60)*.62-(Y-60)*.78;d=(X-60)*.78+(Y-60)*.62
    b=nz(NZ2,u*2.1+t*3,np.full_like(u,40)+t*2);k=nss(b,.45,.7)*np.exp(-(u/150)**2)*nss(d,-40,60)*(1-nss(d,330,560))*a*(1+.12*sin(t*.8))
    return scr(o,upm(k.astype(np.float32),16)[...,None]*WARM)
def _star(n=65):
    y,x=np.mgrid[-1:1:n*1j,-1:1:n*1j];r=np.hypot(x,y);g=np.exp(-(r/.16)**2)+.35*np.exp(-(r/.42)**2)+.75*np.exp(-np.abs(x)*26-(y/.45)**2*2)+.75*np.exp(-np.abs(y)*26-(x/.45)**2*2);return (g*nss(1-r,0,.35)).astype(np.float32)
STAR=_star()
def spk(o,px,py,s,a,col=GOLD):
    n=int(max(7,s*1.9));n+=1-n%2
    if a<.01:return
    x0,y0=int(px)-n//2,int(py)-n//2;a0,b0=max(0,x0),max(0,y0);a1,b1=min(VW,x0+n),min(VH,y0+n)
    if a1<=a0 or b1<=b0:return
    p=cv2.resize(STAR,(n,n),interpolation=cv2.INTER_AREA)[b0-y0:b1-y0,a0-x0:a1-x0,None]*a
    h=np.clip(p*1.5,0,1)*.80;w=np.clip(p*1.5-.55,0,1);c=np.array((58,172,252),np.float32) if col is GOLD else np.array((130,215,255),np.float32) if col is WARM else np.array((140,105,245),np.float32)
    r=o[b0:b1,a0:a1];r=r*(1-h)+c*h;o[b0:b1,a0:a1]=r*(1-w)+np.array((225,248,255),np.float32)*w
_m=np.random.default_rng(21).random((160,7))
def motes(o,V,t,n=46,a=.5):
    for q in _m[:n]:
        x=(q[0]*1.2+t*.006*(q[2]-.3)+.012*sin(t*.5+q[3]*9))%1.1*VW-VW*.05;y=(q[1]-t*.012*(.4+q[4]))%1*VH
        spk(o,x,y,8+q[5]*20,a*(.35+.65*sin(t*(.6+q[6])+q[3]*20)**2)*(.4+.6*q[4]))
def swirl(o,V,t,t0,t1,p0,p1,n=70,arc=30,sz=1.7,col=GOLD,heart=False):
    """sparkles flowing from p0 to p1"""
    r=_m
    for i in range(n):
        q=r[i%160];ph=((t-t0)*(.22+.12*q[0])+q[1])%1;born=t-ph/(.22+.12*q[0]);
        if born<t0-.05 or born>t1:continue
        e=ph*ph*(3-2*ph);x=lp(p0[0],p1[0],e)+(q[2]-.5)*26*sin(ph*np.pi)+5*sin(t*2+q[3]*9);y=lp(p0[1],p1[1],e)-arc*sin(ph*np.pi)*(.4+q[4])+(q[5]-.5)*18
        X,Y=V.px(x,y);spk(o,X,Y,(14+34*q[6])*sz,sin(ph*np.pi)**.7*(.6+.4*sin(t*7+q[3]*30)),col)
def radiance(o,V,x,y,t,a,r=150):
    X,Y=V.grid();an=np.arctan2(Y-y,X-x);d=np.hypot(X-x,Y-y)
    k=(.5+.5*np.sin(an*9+t*.35))*(.5+.5*np.sin(an*14-t*.5+1))*np.exp(-(d/r)**2)*nss(d,12,45)*.75+np.exp(-(d/(r*.42))**2)*.55
    return scr(o,upm(k.astype(np.float32))[...,None]*np.array((150,222,255),np.float32)*a)
# ---------- actors ----------
def bl(t,ts,d=.26):
    m=0
    for b in ts:
        x=(t-b)/d
        if 0<=x<=1:m=max(m,2 if .3<x<.7 else 1)
    return m
def blinks(seed,per=3.4):return [i*per+1.3*np.random.default_rng(seed*100+i).random()+.6 for i in range(60)]
BB=blinks(1);BD=blinks(2,4.1)
def boy(o,V,t,run=0.,hand=False,eye=None,mouth=1.,head=0.,arm=1.,hx=0,brow=0.,**k):
    ph=t*2*np.pi*1.9;br=sin(t*1.9);v=talk(t,'boy')
    if v is not None:mouth=.30+.80*v
    W=[dict(c=(250,255),r=(75,62),p=2,v=(243,342),a=head+.016*sin(t*1.1)+.02*run*sin(ph)),
       dict(c=(235,240),r=(60,26),d=(1.1*sin(t*1.5)+2.2*run*sin(ph-1),.5*sin(t*2.1)-1.5*run*sin(ph*2))),
       dict(c=(75,385),r=(62,40),p=2,v=(150,372),a=(.05*sin(t*1.7)+.13*run*sin(ph))*arm),
       dict(c=(205,440),r=(75,75),p=2,s=(1+.006*br,1+.008*br)),
       dict(c=(170,482),r=(34,16),d=(2.0*sin(t*2.3)+3*run*sin(ph-.8),0))]
    if hand:W.append(dict(c=(345,372),r=(48,40),p=2,v=(292,375),a=(.06*sin(t*1.9+1))*arm))
    if run:W+=[dict(c=(275,630),r=(58,95),p=2,v=(262,520),a=.17*run*sin(ph)),dict(c=(145,565),r=(62,60),p=2,v=(200,520),a=-.20*run*sin(ph+.5))]
    if mouth!=1:W.append(dict(c=(275,322),r=(15,11),p=2,s=(lp(.86,1,mouth),lp(.42,1,mouth))))
    if brow:W.append(dict(c=(270,284),r=(34,9),p=1,d=(0,-2.4*brow)))
    e=bl(t,BB) if eye is None else eye;return layer(o,V,('boyh' if hand else 'boy')+f'{e}.png',W,**k)
def dove(o,V,t,nod=0.,look=0.,eye=None,**k):
    b=sin(t*2.4)
    W=[dict(c=(95,220),r=(34,36),p=2,v=(82,262),a=nod*.24+look*.10+.02*sin(t*.9)),dict(c=(95,228),r=(32,32),p=2,d=(1.6*nod,3.2*nod)),
       dict(c=(66,290),r=(46,36),p=2,s=(1+.010*b,1+.014*b))]
    v=talk(t,'dove')
    if v:W+=[dict(c=(112,235),r=(9,4.5),p=2,d=(-.3*v,1.5*v)),dict(c=(95,225),r=(32,34),p=2,d=(0,-.8*v))]
    e=bl(t,BD,.3) if eye is None else eye;return layer(o,V,f'dove{e}.png',W,**k)
def mom(o,V,t,head=0.,**k):
    W=[dict(c=(425,160),r=(80,66),p=2,v=(478,205),a=head+.014*sin(t*.9)),dict(c=(500,300),r=(90,100),p=2,s=(1+.005*sin(t*1.6),1+.007*sin(t*1.6))),
       dict(c=(500,610),r=(80,70),d=(1.6*sin(t*.8),0))]
    v=talk(t,'mom')
    if v:W.append(dict(c=(409,212),r=(11,7.5),p=2,s=(1-.05*v,1+.38*v)))
    return layer(o,V,'mom.png',W,**k)
def room(o,V,t,d=False,**k):
    W=[dict(c=(168,110),r=(34,120),d=(3.4*sin(t*.7),0)),dict(c=(20,90),r=(30,120),d=(2.6*sin(t*.63+1),0)),dict(c=(148,235),r=(32,28),d=(1.4*sin(t*1.1),0)),dict(c=(297,75),r=(26,50),d=(1.5*sin(t*.9+2),0)),dict(c=(35,440),r=(48,40),d=(1.5*sin(t*.8+.5),0))]
    return layer(o,V,'roomd.jpg' if d else 'room.jpg',W,**k)
FW=lambda t:[dict(c=(35,440),r=(48,40),d=(1.5*sin(t*.8+.5),0))]
def fore(o,V,t,**k):return layer(o,V,'fore.png',FW(t),**k)
def C(cx,cy,w):  # keep the camera inside the painting
    h=w*VH/VW;return View(cl(cx,w/2+3,573-w/2) if w<568 else 288,cl(cy,h/2+4,764-h/2),min(w,569))
# ---------- book ----------
def book_tex():
    p=A+'book.jpg'
    if os.path.exists(p):return
    k=2.4;x0,y0,x1,y1=-1060,-150,1010,950;w,h=int((x1-x0)*k),int((y1-y0)*k)
    yy,xx=np.mgrid[0:h,0:w].astype(np.float32);X=xx/k+x0;Y=yy/k+y0
    r=cv2.imread(A+'room.jpg');wood=cv2.resize(r[2050:2560,800:1300],(w,h),interpolation=cv2.INTER_CUBIC);wood=cv2.GaussianBlur(wood,(0,0),40).astype(np.float32)
    g=cv2.resize(fbm(h//4,240,5,31,5),(w,h),interpolation=cv2.INTER_CUBIC);gr=np.sin((Y*.10+g*22))*.5+.5
    o=wood*np.array((.62,.66,.72))*(.80+.16*gr+.16*g)[...,None]
    L0,R0,T_,B_=-742,622,-52,822;sp=-60
    curve=5*np.sin(np.clip((X-sp)/(R0-sp),0,1)*np.pi)+5*np.sin(np.clip((sp-X)/(sp-L0),0,1)*np.pi)
    d=np.maximum(np.maximum(L0-X,X-R0),np.maximum(T_-Y-curve,Y+curve-B_))
    o*=(1-.55*np.exp(-np.maximum(np.maximum(np.maximum(L0-X,X-R0),np.maximum(T_-Y+14,Y-B_-14)),0)/22))[...,None]
    cov=nss(14-d,0,1.2);o=o*(1-cov[...,None])+np.array((52,78,128),np.float32)*cov[...,None]*(.85+.2*g[...,None])
    for i in range(3):
        c=nss(6-2*i-d,0,.8)[...,None];o=o*(1-c)+np.array((178,208,226),np.float32)*(.9+.04*i)*c
    pg=nss(-d,0,.8)[...,None];f=fbm(h//2,w//2,60,12,4);f=cv2.resize(f,(w,h))
    sh=1-.42*np.exp(-np.abs(X-sp)/17)-.10*np.exp(-np.abs(X-sp)/90);page=np.array((214,234,246),np.float32)*((.965+.06*f)*sh)[...,None];o=o*(1-pg)+page*pg
    im=Image.fromarray(o.clip(0,255).astype(np.uint8)[...,::-1]);dr=ImageDraw.Draw(im)
    cx=(-402-x0)*k
    def tx(y,s,sz,font,col,wg=500):
        F=ImageFont.truetype(H+'/fonts/'+font,int(sz*k))
        if 'Corm' in font:F.set_variation_by_axes([wg])
        dr.text((cx,(y-y0)*k),s,font=F,fill=col,anchor='mm')
    tx(150,'Книга Ведмедів',52,'Cormorant.ttf',(112,78,52),600);tx(200,'казки для дітей',30,'Cormorant.ttf',(140,104,74))
    tx(345,'Казка 1',34,'Cormorant.ttf',(150,108,70));tx(432,'Пирожок',118,'Marck.ttf',(150,42,58))
    im=np.array(im)[...,::-1].copy().astype(np.float32)
    # a small pie from the painting under the title
    t=cv2.imread(A+'pie.png',-1)[1330:1740,1240:1912].astype(np.float32);ps=.62;t=cv2.resize(t,None,fx=ps,fy=ps,interpolation=cv2.INTER_AREA);py,px=int((590-y0)*k-t.shape[0]/2),int(cx-t.shape[1]/2)
    im[py:py+t.shape[0],px:px+t.shape[1]]*=1-t[...,3:]/255;im[py:py+t.shape[0],px:px+t.shape[1]]+=t[...,:3]
    cv2.imwrite(p,im.clip(0,255).astype(np.uint8),[1,94])
BK=(-1060,-150)
def pmask(V,rev=1.):
    X,Y=V.grid();n=nz(NZ,X*3,Y*3)-.5;e=np.minimum(np.minimum(X-4,572-X),np.minimum(Y-5,763-Y))+n*16
    m=nss(e,1,6)
    if rev<1:d=np.hypot(X-110,(Y-200)*.8)/640+(nz(NZ2,X*1.1,Y*1.1)-.5)*.75;m=m*nss(rev*1.75-d,0,.12)
    return upm(m.astype(np.float32))[...,None]
def bookview(t,w,cx,cy,inner,rev=1.):
    V=View(cx,cy,w);b=layer(None,V,'book.jpg',pos=BK,s=4/2.4)
    o=inner(V);o=o*PAPER;m=pmask(V,rev);return b*(1-m)+o*m
# ---------- scenes ----------
def S1(t,V):
    o=room(None,V,t);o=rays(o,V,t);a=T0['01']+D['01']*.35;e=T0['02']+.9
    p=cl((t-a)/(e-a+.0));p1=1-(1-p)**1.7;run=ss(t,a-.1,a+.2)*(1-ss(t,e-.7,e+.1));x=lp(-300,0,p1);bob=-7*abs(sin(t*2*np.pi*1.9))*run
    if p>0:
        X,Y=V.grid(16);sh=np.exp(-((X-(262+x))/62)**2-((Y-692)/9)**2);o*=1-upm(sh.astype(np.float32),16)[...,None]*.42*np.array((1,.9,.75),np.float32)
        joy=ss(t,T0['03']+.5,T0['03']+1.0)*(1-ss(t,T1['03']-.1,T1['03']+.3));ey=None if joy<.15 else (1 if joy<.6 else 2)
        o=boy(o,V,t,run=run,head=-.05*ss(t,T0['02']+1.6,T0['02']+2.6)-.05*joy,eye=ey,mouth=lp(1,.55,joy),pos=(x,bob))
    o=fore(o,V,t)
    # the smell of raspberry jam: a pink-gold ribbon to his nose
    q0=T0['02']+1.2
    if t>q0:swirl(o,V,t,q0,T1['03']-.5,(420,250),(292,312),90,26,.9,np.array((150,120,255),np.float32));swirl(o,V,t,q0,T1['03']-.5,(430,262),(292,310),50,20,.8)
    o=steam(o,V,392,330,150,t,.35,20);return o
def s1(t):
    f=lambda V:S1(t,V);z=io(t,2.3,T0['01']+.3)
    if z<1:
        w=np.exp(lp(np.log(1590),np.log(566),z));cx=lp(-60,288,1-(1-z)**1.6*1 if z<1 else 1);cy=lp(384,372,z)
        return bookview(t,w,cx,cy,f,rev=.18+.95*ss(t,.4,3.6))
    m=io(t,T0['02']+.7,T0['03']+.9);return f(C(lp(288,262,m),lp(372,318,m),lp(566,215,m)))*PAPER
def s2(t):
    a=CUT['s2'];m=io(t,a+.6,a+4.2);V=C(lp(396,445,m),lp(405,205,m),lp(290,300,m)-10*ss(t,a+4,a+8))
    o=room(None,V,t+20);o=rays(o,V,t,.25);sw=3*sin(t*.7);nod=.045*sin((t-a)*2.0)*ss(t,T0['04'],T0['04']+.5)*(1-ss(t,T1['04']-1,T1['04']))
    o=mom(o,V,t,head=nod,pos=(sw,1.2*sin(t*1.4)));o=glow(o,V,392,380,80,(120,190,255),.22+.05*sin(t*2));o=steam(o,V,392+sw,372,190,t,.85,30);o=steam(o,V,370+sw,378,130,t+7,.5,18)
    motes(o,V,t,34,.55);return o*PAPER
BX,BS=432,1.0
def duo(o,V,t,**k):  # the boy turned to the window
    return boy(o,V,t,hand=True,pos=(BX,6),an=(125,0),f=-1,**k)
def halo(o,V,t,a):o=glow(o,V,78,262,72,(190,232,255),.55*a);return o
def s3(t):
    a=CUT['s3'];m=io(t,T0['06']-.9,T0['06']+1.0);z=io(t,T1['06']+.2,T1['07']-.7);e=ss(t,T1['07']-.8,CUT['sky']+.7)**1.6
    w=lp(lp(500,215,m),92,z);w=np.exp(lp(np.log(w),np.log(11),e));V=C(lp(lp(252,108,m),92.6,z),lp(lp(322,262,m),226,z),w)
    if e>0:V=View(lp(V.cx,92.2,ss(e,0,.5)),lp(V.cy,222.8,ss(e,0,.5)),w)
    o=room(None,V,t+5,True);o=rays(o,V,t);o=halo(o,V,t,1)
    lk=-.6*ss(t,T0['05']+1.6,T0['05']+2.4);o=dove(o,V,t,look=lk*(1-z),eye=0 if z>.3 else None)
    if m<1:
        st=1-ss(t,a,a+1.5);o=duo(o,V,t,run=.0,mouth=lp(1,.62,ss(t,T0['05']+2,T1['05'])),brow=ss(t,T0['05']+2,T1['05']),arm=1)
    if z>.25 and w<140: o=eye(o,V,t,ss(z,.25,.7))
    motes(o,V,t,40,.5*(1-e));return o*PAPER
def skyc(X,Y,t,sc=1.):
    """painted sky colour; X,Y in units of a 1600 px wide sheet"""
    n=nz(NS,X*.24*sc+t*3,Y*.42*sc)*.62+nz(NS2,X*.55*sc+t*5+90,Y*.95*sc+40)*.38;c=nss(n,.44,.62);v=np.clip(Y/900,0,1)
    b=np.array((236,186,120),np.float32)*(1-v[...,None])+np.array((232,216,196),np.float32)*v[...,None];w=np.array((236,244,253),np.float32)*(1-.25*v[...,None])+np.array((186,214,252),np.float32)*.25*v[...,None]
    e=np.exp(-((n-.5)/.022)**2)*.05;return b*(1-c[...,None])+w*c[...,None]-e[...,None]*np.array((60,90,120),np.float32)
def eye(o,V,t,a):
    """the dove's eye repainted at full resolution: an iris the colour of the sky"""
    X,Y=V.grid(4);u=(X-92.2)/4.75;v=(Y-222.8)/4.6;r=np.hypot(u,v);n=nz(NZ,np.arctan2(v,u)*60+200,r*30);m=1-nss(r,.93,1.03)
    sky=skyc((u+1)*520+100,(v+1)*430,t);ir=sky*(.80+.35*n[...,None])*np.array((1.04,.94,.82),np.float32);rim=nss(r,.72,1.0)[...,None];ir=ir*(1-rim*.62)+np.array((110,60,24),np.float32)*rim*.62
    pr=.40+.015*sin(t*2);p=1-nss(r,pr-.05,pr+.07);k=ss(V.w,14,40);ir=ir*(1-p[...,None]*(.35+.55*k))+np.array((72,38,22),np.float32)*p[...,None]*(.35+.55*k)
    for hx,hy,hr,ha in ((-.3,-.36,.17,1.),(.34,.30,.09,.6)):g=np.exp(-(((u-hx)**2+(v-hy)**2)/hr**2)**2)*ha;ir=ir*(1-g[...,None])+252*g[...,None]
    m=upm(m.astype(np.float32),4)[...,None]*a;return o*(1-m)+upm(ir.astype(np.float32),4)*m
def sky(t):
    a=CUT['sky'];q=t-a;g=8;x,y=np.meshgrid(np.arange(-g/2,VW+g*1.5,g,dtype=np.float32),np.arange(-g/2,VH+g*1.5,g,dtype=np.float32));z=1+.05*q
    o=upm(skyc((x-960)*.83/z+800+q*6,(y-540)*.83/z+450-q*5,t).astype(np.float32),g).copy();V=View(288,384,lp(1080,960,ss(t,a,a+7)))
    fl=8*sin(t*.9);o=radiance(o,V,330,300,t,.75,420)
    o=boy(o,V,t,hand=True,eye=2 if q>1.6 else (1 if q>1.45 else 0),mouth=.62,head=-.07,pos=(420,418+fl),an=(230,440),r=.05*sin(t*.7)-.06,s=.86,arm=1.6)
    o=glow(o,V,150,285-fl,95,(200,236,255),.55);o=flydove(o,V,t,(150,290-fl),.95)
    X=np.linspace(0,1,VH)[:,None,None];fo=nss(nz(NZ,x*.30+t*9,y*.5+260)*.7+(y/VH)*.55,.62,.98);k=upm(fo.astype(np.float32),g)[...,None]*.9;o=o*(1-k)+np.array((232,240,252),np.float32)*k
    motes(o,V,t,60,.75);return o*PAPER
def wing(o,V,t,p,s,a,f=1,ph=0.,n=9):
    """a wing of light: feather strokes fanned from the shoulder"""
    X,Y=V.grid(4);x=(X-p[0])/s*f;y=(Y-p[1])/s;K=np.zeros_like(X);b=.34*sin(t*3.0+ph)
    for i in range(n):
        an=-2.55+i*.17+b*(1-i/n*.6);ln=88-i*5.2;c_,s_=np.cos(an),np.sin(an);u=(x*c_+y*s_)/ln;v=(-x*s_+y*c_)-9*u*u;w=8.5*np.sin(np.clip(u,0,1)**.8*np.pi)**.7+.01
        K=np.maximum(K,(1-nss(np.abs(v)/w,.55,1.05))*(u>0)*(u<1)*(.62+.38*nss(v/w,-1,1)))
    k=upm(K.astype(np.float32),4)[...,None]*a;return o*(1-k)+np.array((236,248,255),np.float32)*k
def flydove(o,V,t,p,s):
    o=wing(o,V,t,(p[0]-6*s,p[1]-4*s),s*1.05,.62,1,.5);o=dove(o,V,t,look=-.4,pos=p,an=(62,285),s=s,r=-.10);return wing(o,V,t,(p[0]+4*s,p[1]-2*s),s*1.15,.93,1)
def s4(t):
    a=CUT['s4'];m=io(t,T0['10']-.3,T1['10']);V=C(lp(238,222,m),lp(312,290,m),lp(452,400,m));o=room(None,V,t+9,True);o=rays(o,V,t,.35)
    j=ss(t,T0['10'],T0['10']+1.5);o=halo(o,V,t,1+.7*j);o=radiance(o,V,82,250,t,.55*j,150)
    nod=.35*max(0,sin((t-T0['10'])*3.0))*ss(t,T0['10'],T0['10']+.4)*(1-ss(t,T1['11']-.4,T1['11']));o=dove(o,V,t,nod=nod,look=-.5)
    hop=-5*abs(sin((t-T0['10'])*4.2))*ss(t,T0['10']+1.2,T0['10']+1.8)*(1-ss(t,T1['10']+.4,T1['10']+1));o=duo(o,V,t,mouth=lp(.6,1,j),head=-.03*j,arm=1+j) if hop==0 else boy(o,V,t,hand=True,pos=(BX,6+hop),an=(125,0),f=-1,mouth=lp(.6,1,j),head=-.03*j,arm=1+j)
    if j>0:swirl(o,V,t,T0['10'],T1['11']+.4,(100,235),(262,290),120,46,1.1);swirl(o,V,t,T0['10']+1.2,T1['11']+.4,(262,300),(100,250),60,-30,.9,WARM)
    p=ss(t,T0['11']+D['11']*.45,T0['11']+D['11']*.45+1.0)
    if p>0:
        y=226+3*sin(t*1.6);o=radiance(o,V,192,y,t,.8*p,90);o=layer(o,V,'pie.png',pos=(192,y),an=(394,388),s=.52*(.6+.4*p),al=p,add=(6,16,26))
        for i in range(16):
            an=i/16*6.283+t*.6;X,Y=V.px(192+58*np.cos(an),y+30*np.sin(an));spk(o,X,Y,34+14*sin(t*3+i),p*(.6+.4*sin(t*4+i*2)))
    motes(o,V,t,50,.6);return o*PAPER
def s4b(t):
    a=CUT['s4b'];V=C(292,lp(312,306,ss(t,a,a+4)),lp(206,186,ss(t,a,a+4)));o=room(None,V,t+9,True);o=rays(o,V,t,.35);q=ss(t,T0['12']-.05,T0['12']+.35)
    tilt=.075*ss(t,T0['12']+1.7,T0['12']+2.4);o=duo(o,V,t,mouth=lp(.75,.12,ss(t,T0['12']+D['12']*.35,T0['12']+D['12']*.6)),brow=1.5*q,head=-.03*q-tilt,eye=1 if a+1.62<t<a+1.7 or a+1.78<t<a+1.86 else 2 if a+1.7<=t<=a+1.78 else 0);motes(o,V,t,40,.6);return o*PAPER
def s4c(t):
    a=CUT['s4c'];V=C(100,lp(262,256,ss(t,a,a+4)),lp(214,198,ss(t,a,a+4)));o=room(None,V,t+9,True);o=rays(o,V,t);o=halo(o,V,t,1.2);q=t-T0['13']-D['13']*.42
    nod=0 if q<0 else (.5-.5*np.cos(q*2*np.pi/.82))*(1-ss(q,2.3,2.5))*1.25;o=dove(o,V,t,nod=nod,look=-.2);motes(o,V,t,46,.6);return o*PAPER
def s5(t):
    a=CUT['s5'];V=C(lp(350,338,ss(t,a,a+6)),lp(262,250,ss(t,a,a+6)),lp(452,404,ss(t,a,a+6)));o=room(None,V,t+13);o=rays(o,V,t,.3)
    call=ss(t,T0['14']+1.2,T0['14']+1.8);o=boy(o,V,t,mouth=.35+.65*(call*(.6+.4*abs(sin(t*6.5))) if t<T1['14'] else .35),head=-.045*call,pos=(-4,0),arm=.4);o=mom(o,V,t,head=-.03*call);o=steam(o,V,392,372,180,t,.6,26);motes(o,V,t,40,.55);return o*PAPER
def s5b(t):
    a=CUT['s5b'];e=CUT['s6'];m=ss(t,T0['16']-.6,T0['16']+2.6);V=C(lp(384,378,m),lp(238,238,m),lp(366,346,m)-14*ss(t,a+4,e));o=room(None,V,t+13);o=rays(o,V,t,.4)
    o=mom(o,V,t,head=-.05-.03*sin((t-a)*1.1),pos=(10,-6));st=ss(t,a+.5,a+1.5);w=sin((t-a-1.4)*2.1)*st
    jy=2 if t>T0['15']+1.7 and t<T0['16']+.9 else None;o=boy(o,V,t,eye=jy,mouth=.45,head=-.05+.018*w,pos=(48,-16),arm=.2)
    o=layer(o,V,'mitt.png',pos=(lp(436,410,st)-7*w,lp(222,252,st)+2*w*w),an=(550,336),r=lp(1.45,.98,st)+.05*w,s=.98)
    k=ss(t,T0['16']+.3,T0['16']+1.2)
    if k>0:
        o=glow(o,V,330,250,150,(130,205,255),.22*k);tt=T0['16'];d=D['16']
        for i in range(60):  # a heart of light opens for "твоя Душа"
            h=ss(t,tt+d*.55,tt+d*.85);an=i/60*6.283;hx=16*np.sin(an)**3;hy=-(13*np.cos(an)-5*np.cos(2*an)-2*np.cos(3*an)-np.cos(4*an));X,Y=V.px(262+hx*1.7*(.6+.4*h),176+hy*1.7*(.6+.4*h));spk(o,X,Y,40+12*sin(t*3+i),h*(.65+.35*sin(t*4+i*1.7)))
    motes(o,V,t,60,.6);return o*PAPER
def S6in(t,V,g):
    o=room(None,V,t+9,True,tint=np.array((1,1,1))-g*np.array((.42,.30,.20)));o=rays(o,V,t,.3);o=glow(o,V,80,255,105,(120,200,255),.45+.1*g);o=radiance(o,V,80,255,t,.4+.55*g,250)
    w=ss(g,.35,1)
    if w>0:o=wing(o,V,t*.5,(58,272),.95,.6*w,1,.4)
    o=dove(o,V,t,look=-.5,add=(8,14,18));
    if w>0:o=wing(o,V,t*.5,(70,275),1.05,.78*w)
    return o
def s6(t):
    a=CUT['s6'];m=io(t,T0['17']+1.2,T1['17']+.6);V=C(lp(236,212,m),lp(292,282,m),lp(478,424,m));g=ss(t,a+.4,a+3.0);o=S6in(t,V,g)
    k=ss(t,T0['17']+D['17']*.55,T1['17']);o=duo(o,V,t,mouth=lp(.35,.6,k),head=-.02,arm=1,add=(4*g,10*g,16*g));swirl(o,V,t,a+.8,END,(90,245),(270,300),110,40,1.1);motes(o,V,t,70,.8);return o*PAPER
def s7(t):
    def f(V):
        g=.75;o=room(None,V,t+9,True);o=rays(o,V,t,.4);o=glow(o,V,80,255,110,(180,230,255),.6);o=radiance(o,V,80,255,t,.55,170);o=dove(o,V,t,look=-.2);o=boy(o,V,t,arm=.7);o=mom(o,V,t);o=fore(o,V,t);o=steam(o,V,392,372,180,t,.7,26);return o
    q=t-END;z=io(q,.7,4.4);w=np.exp(lp(np.log(560),np.log(1590),z));o=bookview(t,w,lp(288,-60,z**1.6),lp(330,384,z),f);V=View(lp(288,-60,z**1.6),lp(330,384,z),w)
    for i in range(70):
        r=_m[i];an=r[0]*6.283;p=(q*.10+r[1])%1;X,Y=V.px(80+np.cos(an)*(20+520*p),255+np.sin(an)*(20+380*p)-60*p);spk(o,X,Y,16+34*r[2],sin(p*np.pi)*ss(q,0,1.5)*(.55+.45*sin(t*4+r[3]*20)))
    return o
SEQ=[(0,s1,0),(CUT['s2'],s2,.9),(CUT['s3'],s3,.9),(CUT['sky'],sky,1.1),(CUT['s4'],s4,1.5),(CUT['s4b'],s4b,.45),(CUT['s4c'],s4c,.45),(CUT['s5'],s5,.8),(CUT['s5b'],s5b,.9),(CUT['s6'],s6,1.3),(END,s7,1.4)]
def subs(o,t):
    for l in L:
        i=l['id'];a,b=T0[i]-.12,max(T1[i]+.55,T0[i]+1.8);n=[x for x in T0.values() if x>T0[i]];b=min(b,(min(n)-.2) if n else 1e9)
        if a<=t<b:
            k=ss(t,a,a+.3)*(1-ss(t,b-.25,b));im=subimg(l['text']);h,w=im.shape[:2];y=VH-16-h;x=(VW-w)//2;r=o[y:y+h,x:x+w];al=im[...,3:4]*k;ha=im[...,4:]*k;r*=1-ha*.80;r+=np.array((222,240,250),np.float32)*ha*.80;r*=1-al;r+=im[...,:3]*al
    return o
_S={}
def subimg(s):
    if s in _S:return _S[s]
    F=ImageFont.truetype(H+'/fonts/Cormorant.ttf',56);F.set_variation_by_axes([700]);ws=s.split(' ');best=[s]
    if F.getlength(s)>1180:
        best=min(([' '.join(ws[:i]),' '.join(ws[i:])] for i in range(1,len(ws))),key=lambda p:max(map(F.getlength,p)))
    w=int(max(map(F.getlength,best)))+160;h=66*len(best)+76;m=Image.new('L',(w,h));d=ImageDraw.Draw(m)
    for i,q in enumerate(best):d.text((w/2,38+33+66*i),q,font=F,fill=255,anchor='mm')
    m=np.array(m).astype(np.float32)/255;ha=np.clip(cv2.GaussianBlur(cv2.dilate(m,np.ones((13,13))),(0,0),11)*1.25,0,1);_S[s]=np.dstack([np.full((h,w,3),(26,40,66),np.float32),m,ha]).astype(np.float32);return _S[s]
def frame(t,sub=False):
    i=max(j for j,s in enumerate(SEQ) if t>=s[0]);a,f,d=SEQ[i];o=f(t)
    if d and t<a+d:  # watercolour bloom from one picture into the next
        p=(t-a)/d;b=SEQ[i-1][1](t);X=_u[::8,::8].astype(np.float32);Y=_v[::8,::8].astype(np.float32);n=cv2.resize(NZ[:270,:480],(240,135));r=np.hypot(X,Y*.7)*.42+n*.9;lo,hi=float(r.min()),float(r.max());th=lp(lo-.16,hi+.02,io(p,0,1));m=1-nss(r,th,th+.14);e=np.exp(-((r-th-.07)/.06)**2)
        m=cv2.resize(m,(VW,VH),interpolation=cv2.INTER_CUBIC)[...,None];e=cv2.resize(e,(VW,VH))[...,None]*.38;o=b*(1-m)+o*m;o=o*(1-e)+np.array((205,236,255),np.float32)*e
    o=o*(VIG if i not in (0,10) else VIG*.5+.5)
    if t<.8:o=o*ss(t,-.25,.8)
    if t>DUR-1.3:o=o*(1-ss(t,DUR-1.3,DUR-.1))
    if sub:o=subs(o,t)
    return np.clip(o,0,255).astype(np.uint8)
