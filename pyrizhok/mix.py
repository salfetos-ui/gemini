"""voice + music + sound -> stems/*.wav and out/mix.wav, all timed from film.py's timeline."""
import sys,os,json,numpy as np,soundfile as sf
from scipy.signal import butter,sosfilt,resample_poly,fftconvolve
H=os.path.dirname(os.path.abspath(__file__));LIB=os.environ.get('LIB','/root/lemo-opuscar');sys.path.insert(0,LIB+'/core/audio')
import sampler as S
TL=json.load(open(H+'/out/timeline.json'));T0,T1,D,CUT,END,DUR=(TL[k] for k in('T0','T1','D','CUT','END','DUR'))
SR=48000;N=int(DUR*SR);R=np.random.default_rng(4)
def filt(x,k,f):return sosfilt(butter(2,f,k,fs=SR,output='sos'),x,axis=0)
# ---------- music ----------
BAR=4*60/66;q=BAR/8
CH=dict(D=(50,57,62,66,69,74),A=(49,57,61,64,69,73),Bm=(47,54,59,62,66,71),G=(43,55,59,62,67,71),Em=(52,55,59,64,67,71),Fs=(54,57,61,66,69,73),Gm7=(55,59,62,66,71,74),As=(45,57,62,64,69,74))
# (start, chords, texture)
sec=[(0,'D A Bm G'.split(),'book'),(T0['01']-.2,'D G D A'.split(),'run'),(CUT['s2'],'G D Em As'.split(),'warm'),(CUT['s3'],'Bm G D A'.split(),'still'),(CUT['sky'],'D Gm7 D Gm7'.split(),'sky'),(CUT['s4'],'G A Bm G'.split(),'spark'),(CUT['s4b'],'Em As'.split(),'ask'),(CUT['s4c'],'D G'.split(),'nod'),(CUT['s5'],'Bm G Em As'.split(),'still'),(CUT['s5b'],'G D Em Bm G As'.split(),'love'),(CUT['s6'],'Bm G'.split(),'rise'),(END,'D G A D'.split(),'home')]
TH=[74,78,81,None,79,78,76,None,78,74,71,None,69,None,None,None];ev=[]
def E(t,i,p,d,v,pan=0.):
    if 0<=t<DUR-.3:ev.append((t,i,p,d,v*(1+R.uniform(-.06,.06)),pan))
for k,(a,ch,tx) in enumerate(sec):
    b=sec[k+1][0] if k+1<len(sec) else DUR-1;nb=max(1,round((b-a)/BAR));bar=(b-a)/nb;e=bar/8
    if tx=='sky':b0=a+.9
    for j in range(nb):
        c=CH[ch[j%len(ch)]];t=a+j*bar;last=j==nb-1
        if tx in('book','love','home','warm','spark'):
            for i,n in enumerate((0,2,3,4,5,4,3,2)):E(t+i*e+R.uniform(0,.012),'harp',c[n],e*5,.34 if tx!='home' else .42,-.25+.1*n)
        if tx in('book','home','love'):
            for i in range(8):
                m=TH[(j%2)*8+i]
                if m:E(t+i*e,'glockenspiel' if tx!='love' else 'flute',m+(12 if tx!='love' else 0),e*(3 if tx!='love' else 1.9),.20 if tx!='love' else .26,.2)
        if tx=='run':
            for i,n in enumerate((0,3,2,4,1,3,5,3)):E(t+i*e,'kalimba',min(73,c[n]+(12 if c[n]<53 else 0)),e*3,.42,.15*(-1)**i)
            for i in(0,2,4,6):E(t+i*e,'cellos_pizz',c[0]if i%4==0 else c[1],e*2,.34,-.2)
            if j%2==1:
                for i,m in enumerate((81,83,86)):E(t+(5+i)*e,'flute',m,e*1.2,.20,.3)
        if tx in('still','ask'):
            for i,n in((0,1),(2,3),(4,4),(6,5)):E(t+i*e,'harp',c[n],bar*.8,.30,-.1)
            if tx=='ask':
                for i in(1,5):E(t+i*e,'violins_pizz',c[4],e*2,.26,.25)
        if tx=='nod':
            for i,n in((0,2),(4,4)):E(t+i*e,'harp',c[n],bar*.6,.28)
        if tx=='sky':
            t2=t+.9 if j==0 else t
            for n,p in((3,-.4),(4,.4),(5,0)):E(t2+.12*n,'glass',c[n]+12 if c[n]+12<89 else c[n],bar*1.15,.30,p)
            for i in range(6):E(t2+i*e*1.25,'harp',c[i]+12,bar*.8,.30,-.5+.2*i)
            E(t2,'violins',c[4]+12,bar*1.1,.22,.3);E(t2,'violas',c[2],bar*1.1,.24,-.3);E(t2,'cellos',c[0],bar*1.1,.26,0)
        if tx in('warm','love','home','rise','spark'):
            v={'warm':.24,'love':.30,'home':.34,'rise':.22+.06*j,'spark':.17}[tx]
            for n,i,p in((0,'cellos',.0),(2,'violas',-.3),(4,'violins',.3)):E(t,i,c[n],bar*1.08,v,p)
        if tx=='spark':
            for i,m in enumerate((86,90,93,90,95,93,90,86)):
                if (i+j)%3!=1:E(t+i*e,'glockenspiel',m,e*3,.15,.35*(-1)**i)
        if tx=='rise':
            for i in range(8):E(t+i*e,'harp',c[i%6]+(12 if i>3 else 0),e*5,.24+.02*i,.1)
i0=T0['17']+D['17']+.55
for i,m in enumerate((62,66,69,74,78,81,86,90)):E(END-.72+i*.09,'harp',m,3,.34,-.4+.1*i)   # gliss into the ending
for i,m in enumerate((69,71,74,76,78,81,83,86)):E(CUT['sky']+.55+i*.07,'harp',m,3,.32,-.4+.1*i)
print(len(ev),'notes');mus=S.render(ev,dur=DUR,master=False);mus=np.asarray(mus,float)
if mus.shape[0]==2 and mus.ndim==2 and mus.shape[1]!=2:mus=mus.T
sr=getattr(S,'SR',44100)
if sr!=SR:mus=resample_poly(mus,SR,sr,axis=0)
mus=np.pad(mus,((0,max(0,N-len(mus))),(0,0)))[:N]
def ir(rt,seed):
    r=np.random.default_rng(seed);n=int(rt*SR);x=r.standard_normal((n,2))*np.exp(-6.9*np.arange(n)/n)[:,None];return filt(x,'low',5200)/np.sqrt((x**2).sum()/2)
def rev(x,rt,w,seed=1):
    h=ir(rt,seed);return x+w*np.stack([fftconvolve(x[:,c],h[:,c])[:len(x)] for c in(0,1)],1)
mus=filt(rev(mus,2.6,.40),'high',45)
# ---------- voice ----------
vo=np.zeros(N);dv=np.zeros(N);T0['00']=1.7
for l in [dict(id='00')]+json.load(open(H+'/lines.json')):
    a,s=sf.read(f'{H}/voice/{l["id"]}.wav');a=a if a.ndim==1 else a.mean(1);a=resample_poly(a,SR,s);a=filt(a,'high',85);g=np.sqrt((a[np.abs(a)>.02]**2).mean());a=a/g*.1
    env=np.sqrt(np.maximum(sosfilt(butter(1,12,'low',fs=SR,output='sos'),a*a),1e-9));a=a*np.minimum(1,(.13/env))**.45;f=int(.012*SR);a[:f]*=np.linspace(0,1,f);a[-f:]*=np.linspace(1,0,f);i=int(T0[l['id']]*SR);vo[i:i+len(a)]+=a[:N-i]
    if l['id'] in('10','11'):dv[i:i+len(a)]+=a[:N-i]
vs=rev(np.stack([vo,vo],1),.7,.10,5);dv=np.stack([dv,dv],1);vs+=rev(dv,3.2,.34,8)-dv   # the dove speaks from a wide, quiet space
# ---------- sounds ----------
fx=np.zeros((N,2))
def put(x,t,g=1.,p=0.):
    i=int(t*SR)
    if i<0 or i>=N:return
    x=x[:N-i];fx[i:i+len(x),0]+=x*g*np.cos((p+1)*np.pi/4);fx[i:i+len(x),1]+=x*g*np.sin((p+1)*np.pi/4)
def T(d):return np.arange(int(d*SR))/SR
def nz(d,lo,hi):x=R.standard_normal(int(d*SR));return filt(filt(x,'high',lo),'low',hi)
def bird():
    o=np.zeros(int(.9*SR));t=0
    for _ in range(R.integers(2,6)):
        d=R.uniform(.05,.13);x=T(d);f=R.uniform(2600,4300);y=np.sin(2*np.pi*(f*x+R.uniform(-5000,6000)*x*x+60/40*np.sin(2*np.pi*40*x)/6))*np.sin(np.pi*x/d)**2;i=int(t*SR);o[i:i+len(y)]+=y[:len(o)-i];t+=d+R.uniform(.03,.08)
        if t>.75:break
    return o
t=1.
while t<DUR-3:
    if not CUT['sky']<t<CUT['s4']:put(bird(),t,R.uniform(.006,.014),R.uniform(-.9,-.2))
    t+=R.uniform(1.4,4)
air=nz(DUR,120,900)*.004;put(air,0,1)                                                   # room
def page():x=T(.7);return nz(.7,900,6500)*np.sin(np.pi*x/.7)**1.5*(1+.6*np.sin(2*np.pi*17*x))
put(page(),.25,.030,.3);put(page(),END+1.2,.026,.2)
a=T0['01']+D['01']*.35;e=T0['02']+.9;t=a
while t<e-.2:                                                                         # bare feet on boards
    x=T(.16);put(np.sin(2*np.pi*(95*x-120*x*x))*np.exp(-x*38)+.35*nz(.16,300,1800)*np.exp(-x*60),t,.075,np.interp(t,[a,e],[-.8,-.1]));t+=1/3.8
for s,d,g in((CUT['s2'],CUT['s3']-CUT['s2'],.016),(CUT['s5'],CUT['s6']-CUT['s5'],.007),(T0['01'],3,.006)):x=T(d);put(nz(d,2500,9000)*np.sin(np.pi*x/d)**.6*(1+.4*np.sin(2*np.pi*.7*x)),s,g,.3) # steam
def flut(n,r=11):
    o=np.zeros(int((n/r+.2)*SR))
    for i in range(n):x=T(.075);y=nz(.075,250,2400)*np.sin(np.pi*x/.075)**2;k=int(i/r*SR);o[k:k+len(y)]+=y*(1-.5*i/n)
    return o
put(flut(7),CUT['sky']+.7,.05,-.4);put(flut(5,4),CUT['sky']+3,.03,-.4);put(flut(6,6),CUT['s6']+1.6,.035,-.5)
def coo(f=430):
    d=.62;x=T(d);v=f*(1+.10*np.sin(np.pi*x/d)-.05*x/d);ph=2*np.pi*np.cumsum(v)/SR;return (np.sin(ph)+.22*np.sin(2*ph))*np.sin(np.pi*x/d)**1.2*(.72+.28*np.sin(2*np.pi*24*x))
for t,f in((T0['05']+2.2,430),(T0['10']-1.0,440),(T0['13']+D['13']*.42+.35,425),(T0['13']+D['13']*.42+1.2,445),(T0['17']-.55,430)):put(coo(f),t,.034,-.45)
def chime(f):x=T(1.4);return (np.sin(2*np.pi*f*x)+.4*np.sin(2*np.pi*f*2.76*x)*np.exp(-x*6))*np.exp(-x*4.2)
P5=[1174.7,1318.5,1480,1760,1975.5,2349.3,2637,2960]
for s,d,r,g in((T0['02']+1.2,3.5,3,.006),(T0['10'],CUT['s4b']-T0['10'],6,.010),(T0['16']+D['16']*.5,2.6,7,.008),(CUT['s6']+.8,END-CUT['s6'],6,.009),(END,4,4,.006),(.6,2.5,4,.006)):
    for t in np.sort(R.uniform(s,s+d,int(d*r))):put(chime(R.choice(P5)),t,g*R.uniform(.5,1),R.uniform(-.6,.6))
for i in range(4):x=T(.55);put(nz(.55,700,3200)*np.sin(np.pi*x/.55)**2,CUT['s5b']+1.3+i*1.5,.016,-.2)   # mitt on hair
fx=rev(fx,1.4,.25,9)
# ---------- balance ----------
rms=lambda x:np.sqrt((x**2).mean());act=np.abs(vo)>.01
mus*=.034/rms(mus);env=np.convolve(act[::480].astype(float),np.ones(60)/60,'same');env=np.interp(np.arange(N),np.arange(len(env))*480,np.clip(env*1.8,0,1));duck=1-.40*env
def dip(a,b,g):   # near-silences: before the sky, before the last line
    tt=np.arange(N)/SR;return 1-(1-g)*np.clip((tt-a)/.6,0,1)*np.clip((b-tt)/.25,0,1)
m2=mus*(duck*dip(CUT['sky']-1.4,CUT['sky']+.6,.12)*dip(END-1.7,END-.75,.25))[:,None]*1.55
fo=np.clip((DUR-np.arange(N)/SR)/2.2,0,1)[:,None];m2*=fo;fx*=fo
mix=vs+m2+fx*1.0;pk=np.abs(mix).max();print('peak',pk,'voice',rms(vo[act]),'music',rms(m2),'fx',rms(fx));g=.89/max(pk,.89)
os.makedirs(H+'/stems',exist_ok=True)
for n,x in(('voice',vs),('music',m2),('sounds',fx)):sf.write(f'{H}/stems/{n}.wav',x*g,SR,subtype='PCM_16')
sf.write(H+'/out/mix.wav',mix*g,SR,subtype='PCM_24');open(H+'/out/credits_instruments.txt','w').write('\n'.join(S.credits(sorted({x[1] for x in ev}))) if not isinstance(S.credits(['harp']),str) else S.credits(sorted({x[1] for x in ev})))
