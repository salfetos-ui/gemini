"""Original score + mix. A slow, luminous piece: pads, harp, celesta, soft choir, bowed strings; the finale opens into light and then silence."""
import numpy as np, wave, subprocess, os, sys
from scipy.signal import fftconvolve, butter, sosfilt
HERE=os.path.dirname(os.path.abspath(__file__)); A=os.path.join(HERE,'..','assets'); SR=48000
src=open(os.path.join(HERE,'film.py')).read(); ns={}; [exec(l,ns) for l in src.splitlines() if l.startswith(('LINES=','TOTAL='))]; LINES,TOTAL=ns['LINES'],ns['TOTAL']
N=int(TOTAL*SR); rng=np.random.default_rng(5); mus=np.zeros((N,2)); wet=np.zeros((N,2)); f=lambda m:440*2**((m-69)/12)
def put(b,x,t,g=1,pan=0):
    i=int(t*SR); n=min(len(x),N-i)
    if n>0 and i>=0: b[i:i+n,0]+=x[:n]*g*np.cos((pan+1)*np.pi/4); b[i:i+n,1]+=x[:n]*g*np.sin((pan+1)*np.pi/4)
def T(d): return np.arange(int(d*SR))/SR
def harp(m,d=3.2): t=T(d); w=f(m); return sum(np.sin(2*np.pi*w*k*t*(1+.0002*k*k))*np.exp(-t*(1.1+.75*k))/k**1.25 for k in range(1,9))*np.minimum(t/.003,1)
def cel(m,d=3.5): t=T(d); w=f(m); return (np.sin(2*np.pi*w*t)*np.exp(-t*1.5)+.32*np.sin(2*np.pi*w*3.0*t)*np.exp(-t*4)+.12*np.sin(2*np.pi*w*5.4*t)*np.exp(-t*9))*np.minimum(t/.002,1)
def env(n,a,r): t=np.arange(n)/SR; d=n/SR; return np.clip(t/a,0,1)**1.3*np.clip((d-t)/r,0,1)**1.3
def pad(m,d,br=5):
    t=T(d); w=f(m); x=np.zeros(len(t))
    for dt in(-.0022,0,.0019): 
        p=rng.uniform(0,6.28); x+=sum(np.sin(2*np.pi*w*(1+dt)*k*t+p*k)/k**1.9 for k in range(1,br))
    return x/3*env(len(t),min(2,d*.4),min(2.5,d*.45))
def strings(m,d):
    t=T(d); w=f(m); vib=.004*np.sin(2*np.pi*5.1*t+rng.uniform(0,6))*np.clip(t/1.2,0,1); ph=2*np.pi*np.cumsum(w*(1+vib))/SR; return sum(np.sin(ph*k+k)/k**1.45*(1 if k*w<5200 else 0) for k in range(1,11))*env(len(t),.5,min(1.2,d*.4))
def choir(m,d):
    t=T(d); w=f(m); x=np.zeros(len(t))
    for v in range(4):
        ph=2*np.pi*np.cumsum(w*(1+.0035*np.sin(2*np.pi*(4.4+.3*v)*t+v)+rng.normal()*.0016))/SR
        for k in range(1,14):
            F=k*w; a=np.exp(-((F-620)/170)**2)+.55*np.exp(-((F-1080)/220)**2)+.16*np.exp(-((F-2700)/400)**2)+.10/k; x+=a*np.sin(ph*k+v*k)
    return x/4*env(len(t),min(1.8,d*.4),min(2.2,d*.45))
C={'D':(50,57,62,66,69),'Dadd9':(50,57,64,66,69),'G':(43,55,59,62,69),'Gm7':(43,55,62,66,71),'Bm':(47,54,62,66,69),'A':(45,57,61,64,69),'Asus':(45,57,62,64,69),'Em':(40,55,59,62,67),'F#m':(42,57,61,64,69),'E':(40,56,59,64,71),'Bb':(46,58,62,65,69),'C':(48,55,60,64,67)}
# (start, chord, mood) ; moods: c cosmos, p playful, w warm, m mystic, g glory, s still
S=[(0,'Dadd9','c'),(3.2,'G','c'),(6.4,'Asus','c'),(9.6,'D','p'),(11.4,'G','p'),(13.2,'Bm','p'),(15,'A','p'),(17,'G','w'),(20.8,'D','w'),(23,'Asus','w'),(25.2,'D','p'),(27,'G','p'),(29,'Em','p'),(31,'A','p'),(33.2,'Bm','w'),(36,'C','m'),(37.8,'D','m'),(39.6,'Gm7','m'),(42.4,'Dadd9','m'),(45,'Bm','m'),(47.4,'Gm7','m'),(49.8,'Em','m'),(52,'Asus','m'),(54.1,'Dadd9','m'),(57.4,'G','g'),(59.4,'A','g'),(61.4,'D','g'),(64,'Em','m'),(66.6,'C','p'),(69,'G','w'),(71,'D','w'),(73,'Em','p'),(75.4,'A','p'),(77.6,'Bm','p'),(79.6,'Asus','w'),(81.7,'G','w'),(84,'D','w'),(86.4,'Bm','w'),(88.6,'G','w'),(90.8,'Dadd9','w'),(94.2,'Em','m'),(97.4,'Asus','m'),(100.6,'Dadd9','m'),(104.8,'G','m'),(107.8,'Bm','m'),(110.8,'A','m'),(113.4,'G','g'),(115.4,'A','g'),(117.4,'Bm','g'),(119.4,'D','g'),(121.6,'Gm7','s'),(125.6,'Dadd9','s'),(130,'G','c'),(132.6,'A','c'),(135,'D','c')]
for i,(t0,c,m) in enumerate(S):
    d=(S[i+1][0] if i+1<len(S) else TOTAL)-t0; ch=C[c]; pg=dict(c=.055,p=.030,w=.045,m=.060,g=.060,s=.050)[m]
    for j,n in enumerate(ch): put(wet,pad(n,d+1.8),t0-.05 if t0 else 0,pg*(1.2 if j==0 else 1),(-.6,.6,-.3,.3,0)[j])
    up=[n+12 for n in ch[1:]]
    if m=='p':
        b=.30; k=0; t=t0
        while t<t0+d-.05: put(mus,harp(up[(0,2,1,3,2,3)[k%6]],2),t,.085,.35*np.sin(k)); k+=1; t+=b
        for q in(0,.9): 
            if q<d: put(mus,harp(ch[0],2),t0+q,.10,-.2)
    elif m in 'wc':
        sq=[0,1,2,3,2,1]; t=t0; k=0
        while t<t0+d-.1: put(mus,harp(up[sq[k%6]]),t,.075,.4*np.sin(k*1.3)); k+=1; t+=.52
        if m=='c': [put(wet,cel(up[(3,1,2)[q%3]]+12),t0+.3+q*.9,.035,rng.uniform(-.7,.7)) for q in range(int(d/.9))]
    elif m=='m':
        for q in range(max(1,int(d/1.25))): put(wet,cel(up[rng.integers(4)]+12),t0+.4+q*1.25+rng.uniform(-.1,.1),.040,rng.uniform(-.8,.8))
        [put(wet,choir(n+12,d+1.6),t0,.030,p) for n,p in((ch[2],-.4),(ch[3],.4))]
    elif m=='g':
        for q in range(int(d/.22)): put(wet,harp(up[(0,1,2,3,3,2,1,2)[q%8]]+(12 if q%8 in(3,4) else 0)),t0+q*.22,.060,.6*np.sin(q*.7))
        [put(wet,choir(n+12,d+1.6),t0,.060,p) for n,p in((ch[1],-.5),(ch[2],.5),(ch[3],-.2),(ch[4],.2))]; [put(wet,strings(n+12,d+.9),t0,.034,p) for n,p in((ch[2],-.6),(ch[4],.6),(ch[0]+12,0))]
    elif m=='s': [put(wet,cel(up[k]+12),t0+.6+q*1.6,.036,p) for q,(k,p) in enumerate(((3,-.3),(1,.4)))]
# theme (heard in warmth, blooms in the finale)
TH=[(0,78,1.6),(1.7,76,.8),(2.6,74,1.6),(4.3,71,.8),(5.2,74,2.4)]
for t0,g_,fn in((4.0,.05,cel),(17.4,.028,strings),(82,.034,strings),(88.8,.034,strings),(101.2,.05,cel),(113.6,.070,strings),(130.2,.05,cel)):
    for a,n,d in TH: put(wet,fn(n,d+1.4) if fn is strings else fn(n),t0+a,g_,.1)
for i in range(18): put(wet,cel(74+[0,2,4,7,9][i%5]+12*(i//5)),57.5+i*.055,.03,np.sin(i))     # wings open
for i in range(24): put(wet,cel(62+[0,2,4,7,9][i%5]+12*(i//5)),114.8+i*.075,.026,np.sin(i))
for t0,n in((101.4,74),(105.2,78),(108.2,81),(111.2,86)): put(wet,cel(n,4),t0,.10); put(wet,choir(n-12,3.6),t0,.05)    # hearts light up
t=T(4.2); ir=np.stack([rng.normal(size=len(t))*np.exp(-t*1.55)*np.minimum(t/.02,1) for _ in(0,1)],1); ir=sosfilt(butter(2,[180,5200],'band',fs=SR,output='sos'),ir,axis=0); ir/=np.sqrt((ir**2).sum(0))
mix=mus+wet; rv=np.stack([fftconvolve(mus[:,c]*.35+wet[:,c]*.75,ir[:,c])[:N] for c in(0,1)],1); music=mix*.8+rv*.85
# dialogue, sfx
def load(p):
    r=subprocess.run(['ffmpeg','-v','error','-i',p,'-f','f32le','-ac','2','-ar',str(SR),'-'],capture_output=True,check=True).stdout; return np.frombuffer(r,np.float32).reshape(-1,2).astype(float)
voc=np.zeros((N,2)); fx=np.zeros((N,2)); G=dict(narrator=1.0,boy=1.0,mom=1.0,dove=1.0)
for k,t0 in LINES.items():
    x=load(f'{A}/audio/lines/{k}.wav'); act=np.abs(x).max(1)>.02; rms=np.sqrt((x[act]**2).mean()); i=int(t0*SR); n=min(len(x),N-i); voc[i:i+n]+=x[:n]*.11/rms
room=np.stack([fftconvolve(voc[:,c],ir[:int(1.0*SR),c])[:N] for c in(0,1)],1); voc=voc+room*.055
def sfx(n,t0,g,a=0,b=None,fi=.05,fo=.4):
    x=load(f'{A}/sfx/{n}.mp3')[int(a*SR):None if b is None else int(b*SR)].copy(); m=len(x); e=np.minimum(np.arange(m)/(fi*SR),1)*np.minimum((m-np.arange(m))/(fo*SR),1); x*=e[:,None]*g/(np.abs(x).max()+1e-6); i=int(t0*SR); n=min(m,N-i); fx[i:i+n]+=x[:n]
sfx('sfx_magic_chime',1.0,.10)
for q in range(9,33,4): sfx('sfx_kitchen_warm',q+.6,.045,fi=1,fo=1)
sfx('sfx_dove_wings',36.0,.22,0,2.6); sfx('sfx_magic_chime',38.2,.06); sfx('sfx_dove_wings',57.5,.12,0,1.6); sfx('sfx_magic_chime',57.8,.09); sfx('sfx_dove_wings',113.4,.12,0,2.8); sfx('sfx_magic_chime',117,.07); sfx('sfx_magic_chime',133,.06)
# ---- foley made for this film: every sound sits on the frame where the action happens
def band(x,a,b): return sosfilt(butter(2,[a,b],'band',fs=SR,output='sos'),x)
def nz_(d): return rng.normal(size=int(d*SR))
fol=np.zeros((N,2))
def footfalls(t0,t1,p0,p1,stride,ease,hipw=.052):
    """the same step grid as walk() in film.py: times at which a foot touches the floor, with its place on the way"""
    L=float(np.linalg.norm(np.array(p1,float)-np.array(p0,float))); n=max(2,round(L/(stride*1.65))); u=np.linspace(0,1,4001); q=u*u*(3-2*u) if ease=='s' else 1-(1-u)**1.8
    return [(t0+(t1-t0)*float(np.interp((k+.96)/n,q,u)),p0[0]+(p1[0]-p0[0])*(k+1)/n) for k in range(n)]
def step(t0,g,pan,hard):
    t=T(.22); th=np.sin(2*np.pi*(95 if hard else 78)*t*(1-.25*t/.22))*np.exp(-t*38); tap=band(nz_(.22),500 if hard else 260,2600 if hard else 1300)*np.exp(-t*(70 if hard else 48))
    put(fol,(th*.8+tap*.9)*rng.uniform(.8,1.1),t0,g,pan)
for a,g,hard in(((12.7,15.6,(-3.7,-.35,0),(-.95,-.05,0),.17,True),.11,False),((26.0,29.3,(1.30,1.12,0),(-.10,.22,0),.19,'s'),.075,True),((33.2,35.9,(-.95,-.05,0),(-.88,.92,0),.11,'s'),.055,False),((75.8,77.3,(-.85,.95,0),(-.12,.18,0),.14,True),.10,False)):
    for t0,x in footfalls(*a): step(t0,g*(1 if x>-3 else .6),np.clip(x/3,-.8,.8),hard)
def rustle(t0,d,g,a=700,b=5200,pan=0):          # cloth, hair, paper: breathing noise
    t=T(d); e=np.sin(np.pi*np.clip(t/d,0,1))**1.4*(.55+.45*np.interp(t,np.linspace(0,d,max(4,int(d*14))),rng.random(max(4,int(d*14))))); put(fol,band(nz_(d),a,b)[:len(t)]*e,t0,g,pan)
rustle(1.0,1.7,.045,900,6500); rustle(6.45,.75,.075,1500,9000); put(fol,band(nz_(.06),900,5000)*np.exp(-T(.06)*60),7.5,.08)     # book opens, page turns and lands
rustle(29.8,1.1,.05,400,2600); rustle(31.0,.7,.03,500,3000); rustle(76.9,.6,.03,500,3000); rustle(86.6,1.0,.035,400,2600)            # mom kneels, hugs
for q in range(3): rustle(83.35+q*1.66*.5*1.0,.75,.032,1800,7000,.1)                                                                    # palm over the curls
rustle(18.15,.95,.028,900,4200,-.2)                                                                                                    # he breathes the scent in
for q in np.arange(9.9,16.9,.1745*5): put(fol,(np.sin(2*np.pi*1420*T(.35))*np.exp(-T(.35)*22)+.5*np.sin(2*np.pi*2310*T(.35))*np.exp(-T(.35)*34)),q+rng.uniform(-.05,.05),.0085,.45); rustle(q,.7,.010,250,1500,.45)   # spoon in the pot
def coo(t0,g,pan=-.3):
    for a,d,f0 in((0,.20,430),(.27,.62,505),(1.0,.34,455)):
        t=T(d); w=f0*(1+.07*np.sin(np.pi*t/d))*(1+.018*np.sin(2*np.pi*27*t)); ph=2*np.pi*np.cumsum(w)/SR; put(fol,(np.sin(ph)+.16*np.sin(2*ph))*np.sin(np.pi*t/d)**.8,t0+a,g,pan)
coo(38.35,.030); coo(48.0,.022); coo(72.0,.024); coo(105.4,.022,0)
# air of the place: garden birds through the window, a soft room
def bird(t0,g,pan):
    f0=rng.uniform(2600,4300)
    for k in range(rng.integers(2,6)):
        d=rng.uniform(.05,.12); t=T(d); w=f0*(1+rng.uniform(-.16,.22)*t/d+.03*k); put(fol,np.sin(2*np.pi*np.cumsum(w)/SR)*np.sin(np.pi*t/d)**2,t0+k*rng.uniform(.10,.16),g*rng.uniform(.5,1),pan)
t_=10.2
while t_<128:
    if not(57<t_<64 or 93.2<t_<95 or 114<t_<123): bird(t_,.0085,rng.uniform(-.8,.1))
    t_+=rng.uniform(1.1,3.4)
air=band(nz_(TOTAL)[:N],120,900)*np.interp(np.arange(N)/SR,[0,9.6,10.6,113.5,117,121.6,124,129.5,131],[.0,0,1,1,0,0,1,1,0]); fol+=np.stack([air,np.roll(air,4000)],1)*.0022
fv=np.stack([fftconvolve(fol[:,c],ir[:int(.7*SR),c])[:N] for c in(0,1)],1); fx+=fol+fv*.10
e=np.abs(voc).max(1); w=int(.05*SR); e=np.convolve(e,np.ones(w)/w,'same')[::480]; act=np.convolve((e>.012).astype(float),np.hanning(61)/np.hanning(61).sum(),'same'); act=np.interp(np.arange(N)/480,np.arange(len(act)),np.minimum(act*1.5,1)); duck=1-.62*act
music*=.115/np.sqrt((music[int(113*SR):int(121*SR)]**2).mean()); lvl=np.interp(np.arange(N)/SR,[0,1.5,48.4,49.6,50.4,52.5,92.6,93.8,94.7,96.5,99.4,100.3,101.0,102.6,113,120,122.4,124.5,128.6,130.4,135.5,TOTAL],[0,1,1,.16,.16,1,1,.10,.10,.9,.9,.12,.12,1,1,1,.55,.30,.30,.9,.9,0]); out=voc+fx+music*(duck*lvl)[:,None]
o=sys.argv[1]; x=out/np.abs(out).max()*.89; w_=wave.open(o+'.raw.wav','wb'); w_.setnchannels(2); w_.setsampwidth(2); w_.setframerate(SR); w_.writeframes((x*32767).astype('<i2').tobytes()); w_.close()
subprocess.run(['ffmpeg','-v','error','-y','-i',o+'.raw.wav','-af','loudnorm=I=-14:TP=-1.5:LRA=13','-ar','48000',o],check=True); os.remove(o+'.raw.wav')
for n,b in(('voice',voc),('music',music*(duck*lvl)[:,None])):
    print(n,[round(20*np.log10(np.sqrt((b[int(q*SR):int((q+6)*SR)]**2).mean())+1e-9)) for q in range(0,132,6)])
