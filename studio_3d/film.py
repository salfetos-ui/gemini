"""Direction: every shot as a function of time. usage: film.py out_dir WxH samples fps [t0 t1 | list:t,t,..] [part nparts]"""
import sys,os,time,json; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from lib import *; from people import *; from creatures import *; from world import *
AUD=os.path.join(HERE,'..','assets','audio')
# line -> start time on the film's timeline
LINES={'01_narrator_title':5.0,'02_boy_smell':14.2,'03_narrator_ran_in':17.1,'04_mom_come_in':26.2,'05_narrator_mom_ran':27.75,'06_mom_pie_ready':29.7,'07_narrator_saw_bird':33.7,'08_narrator_sky_eyes':40.0,'09_boy_who':50.3,'10_narrator_asked':51.5,'11_dove_messenger':54.7,'12_boy_pie_q1':64.4,'13_narrator_surprised':65.6,'14_boy_how_pie':67.4,'15_narrator_dove_nod':69.4,'16_boy_ask_mom':73.5,'17_narrator_mom_smile':82.0,'18_mom_soul':86.7,'19_narrator_understood':94.8}
TOTAL=138.0
CUTS=[0,9.6,17.0,20.8,25.2,29.5,33.2,36.0,39.6,44.4,49.7,54.1,57.4,64.0,69.0,73.0,75.8,81.7,86.4,94.2,100.6,104.8,107.8,110.8,113.4,121.6,130.0,138.0]
FAST=[(12.6,17.0),(36.0,39.6),(57.4,60.0),(75.8,78.0)]   # rendered at full 24 fps
class Lips:
    def __init__(s):
        import wave; s.d={}
        for k,t0 in LINES.items():
            w=wave.open(f'{AUD}/lines_dry/{k}.wav'); sr=w.getframerate(); x=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(float).reshape(-1,w.getnchannels()).mean(1); h=sr//100; n=len(x)//h; fr=x[:n*h].reshape(n,h); e=np.sqrt((fr**2).mean(1)); e=gf(e,2.2); e=e/(np.percentile(e,95)+1); zc=gf((np.diff(np.sign(fr),axis=1)!=0).mean(1),3); s.d[k]=(t0,np.clip(e,0,1.1),zc)
    def __call__(s,role,t):
        for k,(t0,e,z) in s.d.items():
            if role in k.split('_')[1] and t0<=t<t0+len(e)/100:
                i=min(int((t-t0)*100),len(e)-1); return float(np.clip((e[i]-.10)*1.05,0,1)),float(np.clip((z[i]-.05)*6,0,1))
        return 0.,0.
def yawto(d): return math.atan2(d[0],-d[1])
def E3(a,b,t): return float(ss(a,b,t))
def blink(t,seed,rate=3.1):
    b=0
    for k in range(int(t/rate)-1,int(t/rate)+2):
        c=(k+.5+.35*math.sin(k*12.9+seed*7.1))*rate; b=max(b,1-abs(t-c)/.10)
        if int(k+seed)%4==0: b=max(b,1-abs(t-c-.32)/.10)
    return max(0,min(1,b*1.5))
def walk(t,t0,t1,p0,p1,stride=.20,lift=.05,ease=True,hipw=.052):
    """returns pos, feet (local), swing, bob.  Every footfall stays exactly where it landed."""
    p0,p1=np.array(p0,float),np.array(p1,float); L=np.linalg.norm(p1-p0); u=np.clip((t-t0)/(t1-t0),0,1); q=u*u*(3-2*u) if ease=='s' else 1-(1-u)**1.8
    n=max(2,round(L/(stride*1.65))); st=L/n; ph=min(q*n,n-1e-6); k=int(ph); fr=ph-k; land=lambda j: 0.0 if j<0 else L if j>=n-2 else (j+1.5)*st; f=[]; ys=[]
    for foot in(0,1):
        if k%2==foot:                      # this foot swings
            a,b=land(k-2),land(k); e=ss(.04,.96,fr); y=lerp(a,b,e); d=min(1,(b-a)/st) if b>a else 0; f.append((y,math.sin(math.pi*fr)*lift*d,(-.75*(1-ss(.0,.55,fr))+.22*ss(.55,.9,fr)*(1-ss(.93,1,fr)))*d))
        else:                              # planted; the heel peels off at the end
            y=land(k-1); d=min(1,abs(land(k+1)-y)/st); f.append((y,.020*float(ss(.55,1,fr))*d,-.75*float(ss(.5,1,fr))*d))
        ys.append(-(f[-1][0]-q*L))
    out=[dict(p=V(sx*hipw,yy,l),pitch=pt) for (_,l,pt),yy,sx in zip(f,ys,(-1,1))]; on=0 if u<=0 or u>=1 else 1
    return p0+(p1-p0)*q,out,(ys[1]-ys[0])/(2*st)*on,math.sin(math.pi*fr)*on
CH=dict(r=dict(p=(-.050,-.165,.150),dir=(.62,-.10,.75),palm=(.25,1,0),pose='heart'),l=dict(p=(.052,-.158,.125),dir=(-.62,-.10,.75),palm=(-.25,1,0),pose='heart'))   # both hands on the heart
HANG=dict(r=dict(p=(-.150,-.050,-.005)),l=dict(p=(.150,-.050,-.005)))
def hmix(a,b,k):
    """blend two hand targets"""
    o=dict(p=lerp(np.array(a['p'],float),np.array(b['p'],float),k)); da,db=a.get('dir'),b.get('dir'); o['pose']=(a.get('pose','relax'),b.get('pose','relax'),k)
    if db is not None: o['dir']=np.array(db,float); o['dw']=k if da is None else 1; o['dir']=lerp(np.array(da,float),np.array(db,float),k) if da is not None else o['dir']
    elif da is not None: o['dir']=np.array(da,float); o['dw']=1-k
    if 'palm' in a or 'palm' in b: o['palm']=lerp(np.array(a.get('palm',b.get('palm')),float),np.array(b.get('palm',a.get('palm')),float),k)
    if b.get('world'): o['world']=1
    return o
SILL=V(-.85,1.98,.60); TB=V(1.25,-.02,.60)
class Film:
    def __init__(s,W=1280,H=720,spp=12):
        bpy.ops.wm.read_factory_settings(use_empty=True); s.sc=sc=bpy.context.scene; s.w=World(); s.boy=Boy(); s.mom=Mom(); s.dove=Dove(1.12); s.bear=Bear(); s.lips=Lips()
        c=link(bpy.data.objects.new('cam',bpy.data.cameras.new('cam'))); sc.camera=c; s.cam=c; c.data.dof.use_dof=True; c.data.clip_start=.02
        def area(loc,tgt,size,e,col):
            l=bpy.data.lights.new('b','AREA'); l.size=size; l.energy=e; l.color=col; o=link(bpy.data.objects.new('b',l)); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
        s.bl=[area((1.3,-1.8,1.1),(0,0,0),1.0,34,(1,.80,.62)),area((-1.3,1.0,1.1),(0,0,.2),.8,60,(.62,.66,1)),area((0,-.62,-.30),(0,-.3,.15),.35,6,(1,.78,.42))]
        r=sc.render; r.engine='CYCLES'; r.resolution_x=W; r.resolution_y=H; r.use_persistent_data=True; r.image_settings.file_format='PNG'; r.image_settings.compression=15
        y=sc.cycles; y.samples=spp; y.use_adaptive_sampling=False; y.use_denoising=True; y.denoiser='OPENIMAGEDENOISE'; y.denoising_input_passes='RGB_ALBEDO_NORMAL'; y.denoising_prefilter='FAST'; y.denoising_quality='FAST'; y.max_bounces=2; y.diffuse_bounces=1; y.glossy_bounces=1; y.transmission_bounces=2; y.transparent_max_bounces=16; y.caustics_reflective=False; y.caustics_refractive=False; y.sample_clamp_indirect=2.5; y.sample_clamp_direct=12; y.use_light_tree=False; [setattr(m.cycles,'emission_sampling','NONE') for m in bpy.data.materials]
        sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - High Contrast'; sc.view_settings.exposure=.30
    def look(s,p,t,f=40,fst=4.0,focus=None,roll=0):
        p,t=np.array(p,float),np.array(t,float); c=s.cam; c.location=p; q=(Vector(t)-Vector(p)).to_track_quat('-Z','Y'); c.rotation_euler=q.to_euler(); c.data.lens=f; c.data.dof.aperture_fstop=fst; c.data.dof.focus_distance=float(np.linalg.norm((np.array(focus) if focus is not None else t)-p))
    def move(s,u,a,b,**k):
        u=u*u*(3-2*u); A=[lerp(np.array(x,float),np.array(y,float),u) for x,y in zip(a,b)]; s.look(A[0],A[1],float(A[2]),**k)
    def aim(s,p,t): l=s.w.dl; l.location=p; l.rotation_euler=(Vector(tuple(t))-Vector(tuple(p))).to_track_quat('-Z','Y').to_euler()
    # ---- acting helpers
    def B(s,t,pos,yaw,**p):
        o,w=s.lips('boy',t); f=dict(open=o,wide=w*.6,smile=.55,blink=blink(t,1),brow=.15); f.update(p.pop('face',{})); f['open']=max(f['open'],o); d=dict(pos=pos,yaw=yaw,breath=math.sin(t*2.1),face=f); d.update(p); h=np.array(d.get('head',(0,0,0)),float); d['head']=tuple(h+V(.02*math.sin(t*.9),.015*math.sin(t*1.3)+.05*o,.02*math.sin(t*.7))); s.boy.visible(True); s.boy.update(d)
    def M(s,t,pos,yaw,**p):
        o,w=s.lips('mom',t); f=dict(open=o*.85,wide=w*.6,smile=.65,blink=blink(t,2,3.6),brow=.1); f.update(p.pop('face',{})); d=dict(pos=pos,yaw=yaw,breath=math.sin(t*1.7),face=f); d.update(p); h=np.array(d.get('head',(0,0,0)),float); d['head']=tuple(h+V(.02*math.sin(t*.8),.012*math.sin(t*1.1)+.04*o,.02*math.sin(t*.6))); s.mom.visible(True); s.mom.update(d)
    def D(s,t,**p):
        o,_=s.lips('dove',t); d=dict(pos=SILL,yaw=0,breath=math.sin(t*2.6),beak=o*.9,blink=blink(t,3,3.8),fan=.15); d.update(p); h=np.array(d.get('head',(0,0,0)),float); d['head']=tuple(h+V(.05*math.sin(t*.8),.03*math.sin(t*1.1),.05*math.sin(t*.6))); s.dove.update(d); s.dove.visible(True)
    def pie(s,t,table=True,steam=1):
        p=TB+V(TBX[0]-TB[0],TBX[1]-TB[1],.004) if table else s.w.ovpos; s.w.pieE.location=p; s.w.steam(t,p,steam if table else .3); return np.array(p,float)
    def pose(s,t):
        w=s.w; w.off(); set_sky(0); set_dissolve(0); s.boy.visible(False); s.mom.visible(False); s.dove.visible(False); s.bear.visible(False); [setattr(l,'hide_render',True) for l in s.bl]
        i=max(k for k,c in enumerate(CUTS[:-1]) if c<=t+1e-6); a,b=CUTS[i],CUTS[i+1]; u=(t-a)/(b-a)
        w.sun.data.energy=5.5; w.key.data.energy=46; w.fill.data.energy=22; w.dl.data.energy=3.0; s.aim((-.55,1.05,1.35),(-.85,1.98,.80)); w.bg.inputs[1].default_value=.8; s.boy.face.eyem.node_tree
        if i in(0,len(CUTS)-2): return s.bearshot(t,u,i)
        w.visible(True); w.hideprops(); s.boy.press(); w.petals(t); w.update_curtains(t); w.update_motes(t,(-.4,.9,1.1),(4.5,2.6,2.2),.6); getattr(s,'s%d'%i)(t,u)
    def bearshot(s,t,u,i):
        w=s.w; w.visible(False); set_sky(1); B=s.bear; w.bg.inputs[1].default_value=1.0; [setattr(l,'hide_render',False) for l in s.bl]
        if i==0: op=E3(1.0,2.8,t); hd=(.06*math.sin(t*.7),-.30+.30*E3(2.6,4.2,t)-.12*E3(7,8.4,t),.05*math.sin(t*.8)); bl=max(blink(t,4,3.4),0); leaf=E3(6.4,7.7,t); L=op*(1+4*E3(8.2,9.6,t)); op=.52+.48*op
        else:
            q=t-CUTS[i]; op=1; hd=(.05*math.sin(t*.7),-.22+.24*E3(2.0,3.4,q),.10*E3(3.6,4.3,q)); bl=max(blink(t,4,3.4)*(q<3.2),E3(4.1,4.35,q)*(1-E3(4.9,5.2,q))); leaf=0; L=op
        B.visible(True); B.update(dict(pos=(0,0,.012*math.sin(t*1.5)),head=hd,blink=bl,open=op,leaf=leaf,gaze=(0,-.15*(1-E3(3,4,t)) if i==0 else 0)))
        s.bl[2].data.energy=1.6+7.5*L; w.update_motes(t*2.2,(0,-.55,.15),(1.3,.7,1.5),.35+.6*op,.0050,clear=(0,.1,.05,.34))
        if i==0: s.move(E3(0,9.6,t)*.6+.4*E3(7.6,9.6,t),((0.10,-3.1,.16),(0.02,0,.07),40),((0,-1.80,.42),(0,-.36,-.20),38),fst=5.6,focus=(0,-.33,0))
        else: s.move(u,((0,-2.75,.14),(0,0,.12),40),((0.05,-3.15,.17),(0,0,.14),40),fst=5.6,focus=(0,-.33,0))
    # ---- shots
    def s1(s,t,u):   # wide; mom stirs at the stove, the boy runs in
        w=s.w; s.pie(t,False); P0,P1=(-3.7,-.35,0),(-.95,-.05,0); pos,f,sw,bob=walk(t,12.7,15.6,P0,P1,.17,.075); run=(1 if 12.7<t<15.6 else 0); k=E3(15.0,15.9,t); r=run*(1-k)
        a=t*3.6; top=V(1.50+.030*math.cos(a),1.70+.02*math.sin(a),1.20); s.w.hold_spoon(top+V(0,-.02,.03),V(1.50+.045*math.cos(a),1.85+.040*math.sin(a),.945))
        s.M(t,(1.34,1.30,0),math.pi-.04+.04*math.sin(t*.7),lean=.10,twist=.05*math.sin(a),hr=dict(p=top+V(.02,-.035,-.035),world=1,pose='fist',dir=(-.2,1,.3),palm=(-1,0,0)),hl=dict(p=(1.08,1.58,.955),world=1,pose='flat',dir=(-.2,1,-.1),palm=(0,0,-1)),head=(.06*math.sin(t*.8),-.22,.03))
        if t>12.6: s.B(t,pos+V(0,0,.022*bob),yawto((1,.12))*(1-.25*k),dz=-.030-.012*r,lean=.24*r+.02,twist=.16*sw*r,fr=f[0],fl=f[1],hl=hmix(dict(p=(.15,-.12*sw-.06,.12),pose='cup'),CH['l'],k*.0),hr=dict(p=(-.15,.12*sw-.06,.12),pose='cup'),head=(-.1*k,.10+.05*k,0),face=dict(smile=.9,brow=.6,open=.25*run,gaze=(1.3,1.2,1.0)))
        s.move(E3(9.6,13.4,t)*.65+.35*E3(12.5,16.5,t),((.35,-3.9,1.75),(.1,1.2,1.05),24),((-.35,-2.65,.98),(-.35,.6,.86),28),fst=8,focus=(-.8,0,.8))
    def s2(s,t,u):   # sniffing the aroma
        pos=V(-.95,-.05,0); s.pie(t,False); in_=E3(17.6,18.8,t); H=(pos+V(.10,-.03,.80)); bl=E3(18.2,18.8,t)*(1-E3(19.9,20.3,t)); g_=E3(17.1,18.0,t)
        s.B(t,pos,1.35,lean=.12*in_,head=(-.35,.18*in_+.02,.08*math.sin(t*1.4)),dz=.012*in_,face=dict(smile=.75+.25*in_,brow=.4,blink=max(bl,blink(t,1)),squint=.12),hl=hmix(dict(p=(.14,-.08,.06)),CH['l'],g_),hr=hmix(dict(p=(-.14,-.08,.06)),CH['r'],g_))
        h=s.boy.headpos; n=(s.boy.H@V(.01,-.27,-.095,1))[:3]; s.w.aroma(t,(.9,1.2,.75),n,E3(17,17.8,t),E3(17,18.2,t)*1.3)
        s.M(t,(1.36,1.22,0),3.1,lean=.1); s.move(u,((-.05,-1.10,.93),(-.88,.0,.76),45),((-.18,-.86,.88),(-.88,.0,.78),46),fst=3.2,focus=(-.85,-.1,.82))
    def s3(s,t,u):   # the pie in the oven
        p=s.pie(t,False); s.w.ovl.data.energy=6+1.2*math.sin(t*3); s.w.aroma(t,p+V(0,-.25,.12),p+V(-.7,-.8,.5),.6*E3(21,22,t)); s.move(u,(p+V(-.16,-1.10,.40),p+V(0,0,.06),42),(p+V(.04,-.60,.27),p+V(0,0,.045),46),fst=3.5,focus=p+V(0,-.06,.05)); s.w.ovl.hide_render=False
    def s4(s,t,u):   # mom turns, sees him, opens her arms and comes
        s.pie(t,False); pos,f,sw,bob=walk(t,26.0,29.3,(1.30,1.12,0),(-.10,.22,0),.19,.05,'s',.068); k=E3(25.3,26.3,t); y=lerp(math.pi,yawto((-1,-.35)),k); op=E3(26.1,27.1,t); cl=E3(28.2,29.3,t); w1=.04*math.sin(t*5)*op*(1-cl)
        L0=dict(p=V(.19,-.12+.06*sw,.03)); L1=dict(p=(.235,-.330,.190+w1),pose='open',dir=(.30,-.90,.30),palm=(-.45,-.15,.9)); R0=dict(p=V(-.19,-.12-.06*sw,.03)); R1=dict(p=(-.225,-.310,.150-w1),pose='open',dir=(-.25,-.92,.25),palm=(.40,-.15,.9))
        s.M(t,pos+V(0,0,.010*bob),y,dz=-.020,fr=f[0],fl=f[1],sway=.25*sw,lean=.05+.05*cl,twist=.08*sw,head=(0,-.12*k,.10*op*(1-cl)+.05*math.sin(t*1.8)),face=dict(smile=.95,brow=.55,gaze=(-.95,-.05,.8)),hl=hmix(L0,L1,op),hr=hmix(R0,R1,op*.85))
        s.B(t,(-.95,-.05,0),yawto((1,.3)),face=dict(smile=.9,gaze=tuple(s.mom.headpos)),hl=CH['l'],hr=CH['r']); s.move(u,((-.75,-1.50,1.10),(1.05,.95,1.12),34),((-1.05,-1.35,1.12),(.02,.30,1.16),35),fst=3.5,focus=s.mom.headpos)
    def s5(s,t,u):   # mom bends to the boy, a hand on his shoulder
        s.pie(t,False); k=E3(29.4,30.6,t); mp=V(-.40,.13,0); by=yawto((1,.02)); j=abs(math.sin((t-31.2)*7))*E3(31.2,31.4,t)*(1-E3(32.3,32.6,t))
        J=E3(31.0,31.4,t)*(1-E3(32.4,32.9,t)); s.B(t,(-.95,-.05,.035*j),by,head=(-.10,.14,.06*math.sin(t*2)),dz=-.02*J*(1-j),lean=.03,face=dict(smile=1.0,brow=.6,open=.35*E3(31.2,31.5,t)*(1-E3(32.4,32.9,t)),gaze=tuple(s.mom.headpos)),hl=hmix(CH['l'],dict(p=(.150,-.130,.235),pose='fist',dir=(-.1,-.35,1),palm=(-1,0,0)),J),hr=hmix(CH['r'],dict(p=(-.150,-.130,.235),pose='fist',dir=(.1,-.35,1),palm=(1,0,0)),J))
        tr=E3(29.8,30.8,t); F_=(-1,-.12); mp=V(-.40,.02,0); ml=lambda v:s.mom_local_at(None,v,F_); aL,aR=s.upperarm(-1),s.upperarm(1)   # her left hand meets his right arm
        s.M(t,mp,yawto(F_),dz=-.32*k,lean=.20*k,head=(.10,-.03*k,.08*math.sin(t*1.5)),fr=dict(p=(-.07,.16*k,.02*k),pitch=-.5*k),fl=dict(p=(.07,-.12,0)),face=dict(smile=.95,brow=.45,gaze=tuple(s.boy.headpos)),hl=dict(p=lerp(mp+V(-.20,-.20,.62),aL,tr),world=1,pose=('relax','stroke',tr),dir=ml(V(-1,.10,.10)),palm=ml(V(.1,1,-.1))),hr=dict(p=lerp(mp+V(-.20,.20,.62),aR,tr),world=1,pose=('relax','stroke',tr),dir=ml(V(-1,-.10,.10)),palm=ml(V(.1,-1,-.1))))
        s.move(u,((-.52,-2.25,1.10),(-.62,.1,1.00),36),((-.62,-1.62,.95),(-.68,.1,.84),39),fst=4,focus=(-.65,.0,.9))
    def s6(s,t,u):   # to the window
        s.aim((-.2,1.80,1.55),(-.9,.45,.75)); s.w.dl.data.energy=6; s.w.sun.data.energy=3.2
        s.pie(t,False); pos,f,sw,bob=walk(t,33.2,35.9,(-.95,-.05,0),(-.88,.92,0),.11,.045,'s'); 
        s.B(t,pos+V(0,0,.012*bob),lerp(1.9,math.pi-.05,E3(33.2,34.0,t)),dz=-.008,fr=f[0],fl=f[1],twist=.08*sw,hl=hmix(dict(p=(.15,-.07*sw-.04,.03)),CH['l'],E3(34.9,35.6,t)*.9),hr=dict(p=(-.15,.07*sw-.04,.03)),head=(0,.10,0),face=dict(smile=.6,brow=.4+.7*E3(35,35.5,t),open=.18*E3(35,35.5,t),gaze=(-.85,2.2,1.05+.5*E3(34.7,35.2,t)))); s.move(u,((-.30,1.75,1.02),(-.92,.2,.74),36),((-.42,1.90,1.00),(-.88,.9,.80),36),fst=4,focus=pos+V(0,0,.8))
    def s7(s,t,u):   # dove arrives
        s.pie(t,False); q=np.clip((t-36.0)/2.0,0,1); e=1-(1-q)**2; land=E3(37.7,38.5,t); path=smoothpath([(-2.2,6.5,2.6),(-1.5,4.0,1.9),(-.95,2.7,1.15),SILL+V(0,.03,.10),SILL],60); pos=path[min(59,int(e*59))]*(1-(e*59)%1)+path[min(59,int(e*59)+1)]*((e*59)%1); fr=lerp(2.6,4.2,E3(36.8,37.7,t)); ph=2*np.pi*(t-36)*3.6; sp=1-E3(37.9,38.8,t)
        s.D(t,pos=pos,yaw=lerp(-.35,.0,q),pitch=lerp(.05,.75,E3(36.7,37.6,t))*(1-land),spread=sp,flap=(.35+.65*math.sin(ph)),flapv=math.cos(ph),fan=.35+.65*E3(36.8,37.5,t)*(1-land*.8),feet=E3(37.2,37.8,t),show=.45*E3(36.8,37.6,t)*sp,head=(0,-.1*(1-land),0)); set_sky(.62); s.w.dl.data.energy=5
        s.B(t,(-1.22,.70,0),2.62,head=(.0,.10,.05),face=dict(smile=.7,brow=1.0,gaze=tuple(s.dove.headpos),open=.22*E3(36.6,37,t)*(1-land)),hl=CH['l'],hr=dict(p=(-.15,-.08,.03)))
        s.move(u,((-.10,-.10,1.05),(-.92,1.95,1.14),32),((-.42,.72,.98),(-.88,1.95,.83),36),fst=5,focus=SILL+V(0,0,.2))
    def s8(s,t,u):   # eyes like the sky
        s.pie(t,False); s.D(t,yaw=-.95,head=(.05+.05*math.sin(t*.9),.03,-.12*E3(41.3,42.4,t)),puff=.3,blink=max(blink(t,3,3.8),0)); h=s.dove.headpos; s.w.sun.data.energy=3.0; s.w.update_motes(t,h+V(0,.2,0),(.8,.8,.6),.7,.0020)
        s.move(u,(h+V(.06,-.66,.02),h+V(-.02,.0,-.045),50),(h+V(.035,-.30,.02),h+V(-.004,0,.0),50),fst=5.6,focus=h+V(0,-.03,0))
    def s9(s,t,u):   # the space becomes quiet
        s.pie(t,False); q=E3(44.8,48,t); set_sky(.75*q); s.D(t,yaw=.12,puff=.3); s.w.update_motes(t,(-.85,1.3,1.0),(2.2,1.6,1.6),1.0,.0045)
        s.B(t,(-.88,.98,0),math.pi-.12,head=(0,.03,.07*q),face=dict(smile=.55+.3*q,brow=.45,gaze=tuple(s.dove.headpos),blink=max(blink(t,1),0)),hl=HANG['l'],hr=hmix(HANG['r'],CH['r'],q)); s.w.heart(0,s.boy.chest,.35*q,.10)
        s.move(u,((1.05,.55,.98),(-.75,1.5,.84),42),((.60,.62,.94),(-.78,1.5,.84),42),fst=4,focus=(-.85,1.3,.85))
    def facecam(s,u,a=(-.42,.72),b=(-.36,.60),z=.02,f=48,fst=3.2):
        h=s.boy.headpos; s.move(u,(h+V(a[0],a[1],z+.02),h+V(0,0,-.035),f),(h+V(b[0],b[1],z),h+V(0,0,-.02),f),fst=fst,focus=h+V(0,.12,0))
    def boybig(s,t,**k):  # boy at the window seen from outside, kitchen behind him
        s.B(t,(-.88,.98,0),math.pi-.05,**k)
    def s10(s,t,u):  # Who are you?
        s.w.sun.data.energy=3.4; s.pie(t,False); s.boybig(t,head=(.05,.04,.10*E3(50.2,50.6,t)),lean=.10*E3(50.1,50.6,t),face=dict(smile=.5,brow=.8*E3(50.1,50.5,t)+.2,gaze=tuple(SILL+V(-.1,0,.32))),hr=CH['r'],hl=CH['l']); s.facecam(u,(-.44,.80),(-.38,.68),0,46)
    def s11(s,t,u):  # I am a messenger
        s.pie(t,False); k=E3(54.3,56,t); set_sky(.75*k); s.D(t,yaw=-.60,puff=.4+.3*k,head=(.05,.05*math.sin(t*2.2),.05),pitch=.10*k,spread=.10*k); h=s.dove.headpos; s.w.flower_at(SILL+V(0,.30,.26),rot(0,0,t*.12),.13*k+.02,.9*k); s.w.heart(1,s.dove.heart+V(0,.02,0),.25*k,.07); s.move(u,(h+V(.30,-1.25,.02),h+V(0,0,-.07),50),(h+V(.18,-1.02,.0),h+V(0,0,-.06),50),fst=4,focus=h)
    def s12(s,t,u):  # wings of light
        s.pie(t,False); k=E3(57.6,59.0,t); z=.10*k+.02*math.sin(t*1.8)*k; fl=.42+.16*math.sin(t*2.4); s.D(t,pos=SILL+V(0,-.02,z),yaw=-.25,puff=.6,spread=k,show=k,flap=fl,flapv=.4*math.cos(t*2.4),fan=.15+.85*k,pitch=.22*k,feet=1-.6*k,head=(0,.03*math.sin(t*2.2),0)); g_=.9+1.3*k*(1+.12*math.sin(t*3)); s.w.flower_at(SILL+V(0,.34,.32+z),rot(0,0,t*.12),.15+.055*k,g_); s.w.heart(1,s.dove.heart+V(0,.02,0),.3+.5*k,.09)
        s.w.update_motes(t*1.8,SILL+V(0,-.25,.35),(2.0,1.0,1.4),1.0,.0055); set_sky(.75+.2*k); s.w.dl.data.energy=3.5+3*k; s.w.sun.data.energy=5.5+1.2*k
        s.B(t,(-1.32,.92,0),2.75,head=(0,.12,0),face=dict(smile=.95,brow=.8,open=.30*k,gaze=tuple(s.dove.headpos)),hl=dict(p=(.12,-.14,.12)),hr=dict(p=(-.14,-.08,.06)))
        s.move(u,((-.35,-.35,1.02),(-.88,1.95,.94),36),((-.62,-.10,.96),(-.89,1.95,.98),36),fst=5.6,focus=SILL+V(0,0,.25))
    def s13(s,t,u):  # Pie? How come?
        s.w.sun.data.energy=3.4; s.pie(t,False); a=E3(64.2,64.5,t); q=E3(67.1,67.6,t); s.boybig(t,head=(.05+.12*E3(65.6,66,t)*(1-q),.02-.04*a,.16*a-.36*q),lean=.05+.08*q,face=dict(smile=.35-.15*a*(1-q),brow=1.2*a,browang=.4*q,gaze=tuple(SILL+V(-.1,0,.32))),hr=hmix(HANG['r'],dict(p=(-.165,-.165,.215),pose='open',dir=(-.45,-.45,.75),palm=(.0,-.5,1)),q),hl=hmix(HANG['l'],dict(p=(.165,-.165,.215),pose='open',dir=(.45,-.45,.75),palm=(.0,-.5,1)),q)); s.facecam(u,(-.44,.98),(-.38,.88),-.02,42)
    def s14(s,t,u):  # the dove only nods
        s.pie(t,False); n=sum(math.exp(-((t-c)/.20)**2) for c in(70.0,70.9,71.8)); s.D(t,yaw=-.55,puff=.35,head=(.05,-.42*n,.06),pitch=-.05*n); s.boybig(t,head=(0,.05,.05)); h=s.dove.headpos; s.w.heart(1,s.dove.heart+V(0,.02,0),.18,.07); s.move(u,(V(-.42,.62,.98),SILL+V(-.02,0,.19),46),(V(-.44,.74,.97),SILL+V(-.02,0,.20),46),fst=3.5,focus=h)
    def s15(s,t,u):  # Hmm, pie...
        s.w.sun.data.energy=3.4; s.pie(t); k=E3(73.1,73.6,t); q=E3(74.9,75.6,t); h0=s.BPH=V(-.88,.98,.80)
        s.boybig(t,head=(.42*q-.2*(1-q)*k,.12*k*(1-q),.14*k*(1-q)),face=dict(smile=.40+.4*q,brow=.3+.7*q,browang=-.5*k*(1-q),gaze=tuple(lerp(h0+V(.35,1.0,.55),h0+V(-.55,.80,.10),q))),hr=hmix(HANG['r'],dict(p=(-.010,-.165,.215),dir=(.12,-.25,1),palm=(.35,1,.1),pose='point'),k*(1-q)),hl=hmix(HANG['l'],dict(p=(-.035,-.150,.095),dir=(-1,-.1,.15),palm=(0,1,.2),pose='cup'),k*(1-q))); s.facecam(u,(-.40,.90),(-.36,.82),-.02,44)
    MP=V(.29,.32,0); BP=V(-.12,.18,0)
    def s16(s,t,u):  # runs to mom, points at the dove
        s.pie(t); pos,f,sw,bob=walk(t,75.8,77.3,(-.85,.95,0),s.BP,.14,.07); r=1-E3(76.9,77.5,t); s.D(t,yaw=.35,head=(.2,0,.1)); pt=E3(77.8,78.3,t)*(1-E3(80.4,81.0,t)); y1=yawto(s.BP-V(-.85,.95,0)); y2=yawto((.80,-.42)); tug=E3(80.6,81.2,t)
        s.M(t,s.MP,lerp(yawto((.5,-1)),yawto((-.85,-.42)),E3(75.9,76.7,t)),lean=.14*E3(76.5,77.5,t),head=(lerp(0,-.04,pt),-.26*E3(76.3,77,t)+.06*pt,.05),face=dict(smile=.75,brow=.5+.4*pt,gaze=tuple(lerp(pos+V(0,0,.82),SILL+V(0,0,.3),pt*.18))),hl=hmix(dict(p=(.17,-.14,.03)),dict(p=(.07,-.215,.20),dir=(-.8,-.2,.45),palm=(-.2,1,0),pose='heart'),E3(77.8,78.5,t)),hr=dict(p=(-.19,-.03,-.02)))
        A=dict(p=V(-.15,.10*sw*r-.05,.05)); P_=dict(p=(-.292,.020,.345),dir=(-.86,.30,.42),palm=(0,-.4,-1),pose='point')
        s.B(t,pos+V(0,0,.018*bob),lerp(y1,y2,1-r),dz=-.02,lean=.16*r,twist=.14*sw*r-.18*pt,fr=f[0],fl=f[1],head=(-.10*(1-r)-.10*pt*(1-E3(78.9,79.4,t)),.22*(1-r),.08*E3(79.4,79.9,t)),face=dict(smile=.55,brow=.7,gaze=tuple(lerp(s.mom.headpos,SILL+V(0,0,.25),pt*(1-E3(78.9,79.4,t))))),hr=hmix(A,P_,pt),hl=hmix(dict(p=V(.15,-.10*sw*r-.05,.05)),CH['l'],pt))
        s.move(u,((-.08,-2.25,1.12),(.05,.5,.86),34),((.06,-1.90,1.08),(.12,.4,.92),35),fst=5.6,focus=(.1,.3,.9))
    def stroke(s,t,k):
        """palm glides over the crown: contact point, normal, tangent (all world)"""
        h=s.boy.H[:3,3]; e=nz((s.BP-s.MP)*V(1,1,0)); a=.10+.42*math.sin((t-83.2)*1.9)*E3(83.2,84.0,t); n=nz(e*math.sin(a)+V(0,0,1)*math.cos(a)); tan=nz(e*math.cos(a)-V(0,0,1)*math.sin(a)); return h+e*.200*math.sin(a)+V(0,0,.218*math.cos(a)),n,tan
    def s17(s,t,u):  # mom smiles, strokes his head
        s.pie(t); s.D(t,yaw=.35,head=(.2,0,.05)); k=E3(82.3,83.3,t); s.B(t,s.BP,yawto((.86,-.28)),head=(-.06,.20-.14*k,.07*k*math.sin(t*1.9)),face=dict(smile=.6+.35*k,brow=.4,squint=.10*k,blink=max(blink(t,1),k*(E3(83.9,84.4,t)*(1-E3(85.6,86.1,t)))),gaze=tuple(s.MP+V(-.1,-.1,1.25))),hl=CH['l'],hr=HANG['r'])
        F_=(-.86,-.30); c,n,tn=s.stroke(t,k); wr=c+n*.030-tn*.052; st0=s.MP+V(-.06,-.27,.90); mid=lerp(st0,wr,.55)+V(.03,-.02,.24); w_=(1-k)**2*st0+2*k*(1-k)*mid+k*k*wr; ct=E3(.82,1,k)
        s.M(t,s.MP,yawto(F_),lean=.24*k,dz=-.05*k,head=(.08,-.22,.08),fr=dict(p=(-.07,-.05*k,0)),face=dict(smile=.9,brow=.45,gaze=tuple(s.boy.headpos)),hl=dict(p=w_,world=1,pose=('relax','stroke',k),dir=lerp(V(-.5,-.3,-.6),s.mom_local(tn,F_),E3(.25,.95,k)),palm=lerp(V(-1,0,0),s.mom_local(-n,F_),E3(.25,.95,k))),hr=dict(p=(-.165,-.02,-.03)))
        if ct>.01: s.boy.press(c+n*.016,n,.095,.002*ct)
        s.move(u,((.02,-2.00,1.16),(.08,.3,1.05),36),((.06,-1.74,1.12),(.08,.3,1.05),37),fst=4,focus=(.0,.15,1))
    def mom_local(s,v,to): return np.linalg.inv(rot(yawto(to)))@np.asarray(v,float)
    KM=V(.38,.38,0)
    def kneel(s,t,at=None,face_to=None,**k):
        at=s.KM if at is None else at; d=dict(dz=-.40,lean=.10,fr=dict(p=(-.08,-.22,0)),fl=dict(p=(.08,.26,.03),pitch=-1.0)); d.update(k); s.M(t,at,yawto(s.BP-at if face_to is None else face_to),**d)
    def upperarm(s,sx):
        """outside of the boy's upper arm, where a loving hand would hold him"""
        return (s.boy.M@np.r_[V(sx*.155,-.040,.215),1])[:3]
    def on_shoulder(s,sx=1):
        """mom's hand resting on the boy's shoulder"""
        q=(s.boy.M@np.r_[V(sx*.100,.012,.287),1])[:3]; return q
    def s18(s,t,u):  # he is your pie, your childhood, your Soul
        s.pie(t); s.D(t,yaw=.35,head=(.2,0,.05)); q=E3(89.6,90.8,t); KB=V(.36,.32,0)
        s.B(t,s.BP,yawto((.62,-.62)),head=(.30,.10,.06),face=dict(smile=.6+.3*q,brow=.45+.3*q,gaze=tuple(KB+V(-.06,-.10,1.0))),hr=HANG['r'],hl=HANG['l'])
        ch=s.boy.chest; F_=(-.80,-.52); ua=s.upperarm(1); wr=lerp(ua,ch+V(.085,-.030,.005),q)
        s.kneel(t,at=KB,face_to=F_,head=(.02,-.10,.06+.05*math.sin(t*1.1)),face=dict(smile=.85,brow=.45+.3*q,lid=.05,gaze=tuple(s.boy.headpos+V(0,0,.02))),hr=dict(p=(-.16,-.20,.05)),hl=dict(p=wr,world=1,pose=('stroke','heart',q),dir=s.mom_local(lerp(V(-.75,.62,-.05),V(-1,.10,.12),q),F_),palm=s.mom_local(lerp(V(-.6,-.75,0),V(-.15,1,0),q),F_)))
        s.w.heart(0,ch,.75*E3(90.4,92.2,t),.10); s.move(u,((.22,-1.62,1.00),(.13,.25,.84),42),((.17,-1.22,.98),(.12,.22,.85),42),fst=4.5,focus=(.12,.15,.9))
    def s19(s,t,u):  # he looked at the dove and understood
        s.pie(t); q=E3(94.6,95.8,t); K9=V(.30,.62,0); s.w.sun.data.energy=4.0; s.D(t,yaw=.42,head=(.1,-.04,.08)); y=lerp(yawto((.9,.1)),yawto((-.62,1.4)),q*.80); s.B(t,s.BP,y,head=(.28*q,.02,.04),face=dict(smile=.5+.25*E3(97,99,t),brow=.3+.4*q,gaze=tuple(lerp(K9+V(0,0,1),s.dove.headpos,q))),hl=HANG['l'],hr=hmix(HANG['r'],CH['r'],E3(97.6,98.8,t))); s.w.heart(0,s.boy.chest,.25+.2*q,.09)
        sh=s.on_shoulder(-1); s.kneel(t,at=K9,head=(-.10*q,-.02,.06),face=dict(smile=.85,brow=.4,gaze=tuple(lerp(s.boy.headpos,s.dove.headpos,E3(96.5,97.4,t)))),hr=dict(p=sh+V(.045,.045,.032),world=1,pose='stroke',dir=s.mom_local_at(K9,V(-.7,-.7,-.15)),palm=s.mom_local_at(K9,V(0,0,-1))),hl=dict(p=(.16,-.20,.05)))
        s.move(u,((-1.70,1.02,1.00),(.05,.34,.88),38),((-1.42,.92,.96),(.04,.34,.87),38),fst=4.5,focus=s.boy.headpos)
    def mom_local_at(s,at,v,to=None): return np.linalg.inv(rot(yawto(s.BP-at if to is None else to)))@np.asarray(v,float)
    # ---- realisation (no words)
    def trio(s,t,glow_=(0,0,0,0),smile=.7,**k):
        p=s.pie(t); s.D(t,yaw=.40,head=(.1,-.05,.05),puff=.4,**k); s.B(t,s.BP,yawto((-.72,1.0)),head=(.12,.02,.03),face=dict(smile=smile,brow=.45,gaze=tuple(s.dove.headpos)),hl=HANG['l'],hr=CH['r'])
        s.hug(t,head=(-.2,.02,.06),face=dict(smile=.85,brow=.3,gaze=tuple(s.dove.headpos)))
        s.H4=[s.boy.chest,s.dove.heart+V(0,.02,0),p+V(0,0,.07),s.mom.chest+V(-.01,-.02,.02)]
        for i,g_ in enumerate(glow_): s.w.heart(i,s.H4[i],g_*(1+.10*math.sin(t*2.6)),(.13,.10,.15,.13)[i])
    def hug(s,t,**k):
        sh=s.on_shoulder(-1); k.setdefault('hr',dict(p=(-.16,-.18,.05))); s.kneel(t,hl=dict(p=sh+V(.05,.0,.034),world=1,pose='stroke',dir=s.mom_local_at(s.KM,V(-1,-.15,-.15)),palm=s.mom_local_at(s.KM,V(0,0,-1))),**k)
    def s20(s,t,u):
        k=E3(101,103.4,t); s.trio(t,(.4+.8*k,0,0,0)); q=E3(101.4,102.5,t); r=E3(103.3,104.3,t); h0=s.BP+V(0,0,.80); a=q*(1-r); s.B(t,s.BP,yawto((-.95,-.35)),head=(0,lerp(.02,-.30,a)+.10*r,.05),face=dict(smile=.85+.2*k,brow=.5+.3*q,gaze=tuple(lerp(h0+V(-1.2,-.5,.12),h0+V(-.60,-.22,-.42),a)),open=.12*a),hr=hmix(HANG['r'],CH['r'],q),hl=hmix(HANG['l'],CH['l'],q)); s.hug(t,head=(-.1,.0,.06),face=dict(smile=.85,brow=.4,gaze=tuple(s.boy.headpos))); s.w.heart(0,s.boy.chest,.4+.8*k,.12)
        h=h0; s.move(u,(h+V(-1.05,-.46,.04),h+V(0,0,-.10),43),(h+V(-.88,-.40,.03),h+V(0,0,-.09),44),fst=4,focus=s.boy.headpos)
    def s21(s,t,u): s.trio(t,(1,E3(105,106.6,t)*1.1,0,0)); s.w.update_motes(t,SILL+V(0,0,.3),(1.2,1,1),1,.0030); h=s.dove.heart; s.move(u,(h+V(-.38,-.98,.12),h+V(0,0,.03),50),(h+V(-.30,-.78,.11),h+V(0,0,.035),50),fst=4,focus=h)
    def s22(s,t,u): s.trio(t,(1,1,E3(108,109.4,t)*1.1,0)); p=s.H4[2]; s.w.update_motes(t,p,(.8,.8,.8),1,.0025); s.move(u,(p+V(-.42,-.62,.36),p+V(0,0,.0),44),(p+V(-.28,-.52,.31),p+V(0,0,.01),45),fst=4,focus=p)
    def s23(s,t,u):
        s.trio(t,(1,1,1,E3(111,112.2,t)*1.0)); s.kneel(t,face_to=(-.72,-.62),head=(.0,-.04+.03*math.sin(t),.08),face=dict(smile=.9,brow=.5,gaze=tuple(s.boy.headpos+V(0,-.1,.0))),hl=dict(p=(.045,-.205,.285),dir=(-.75,-.12,.55),palm=(-.2,1,0),pose='heart'),hr=dict(p=(-.15,-.19,.06))); s.w.heart(3,s.mom.chest+V(-.01,-.02,.01),E3(111,112.2,t),.12); h=s.mom.headpos
        s.move(u,(h+V(-.40,-1.16,-.02),h+V(-.05,0,-.12),40),(h+V(-.36,-.98,-.02),h+V(-.05,0,-.11),41),fst=4,focus=h)
    def s24(s,t,u):  # everything is one light
        w=s.w; k=E3(114.6,118.6,t); set_dissolve(1.06*k); set_sky(k); w.sun.data.energy=lerp(5.5,2.5,k); w.key.data.energy=lerp(46,66,k); w.fill.data.energy=lerp(20,34,k); c=V(.02,.95,1.05); hv=V(.0,.78,1.38)
        p=s.pie(t); q=E3(113.6,116.6,t); up=E3(113.4,114.0,t); pos=(1-q)**2*SILL+2*q*(1-q)*(SILL+V(.1,-.2,.9))+q*q*(hv+V(0,0,.03*math.sin(t*1.7))); ph=2*np.pi*(t-113.4)*lerp(3.0,.45,q); fl=lerp(.35+.65*math.sin(ph),.42+.16*math.sin(t*2.2),q)
        s.D(t,pos=pos,yaw=lerp(.4,-.10,q),pitch=.25*up,spread=up,flap=fl,flapv=math.cos(ph)*(1-q),show=.35*up+.65*q,fan=.3+.7*q,feet=1-up*.8,puff=.5,head=(0,-.12*q,0))
        s.B(t,s.BP,yawto((-.35,-1)),head=(.08*math.sin(t*.5),.16*k+.05,.03),face=dict(smile=.95,brow=.7,open=.12*k,gaze=tuple(V(-.6,-2.2,1.35))),hr=hmix(CH['r'],dict(p=(-.255,-.100,.205),pose='open',dir=(-.8,-.35,.45),palm=(.1,-.6,1)),E3(115.5,117.5,t)),hl=hmix(HANG['l'],dict(p=(.245,-.110,.195),pose='open',dir=(.8,-.35,.45),palm=(-.1,-.6,1)),E3(115.5,117.5,t)))
        s.M(t,V(.40,.42,0),yawto((-.55,-1)),dz=-.40,lean=.06,fr=dict(p=(-.08,-.22,0)),fl=dict(p=(.08,.26,.03),pitch=-1.0),head=(0,.10*k,.06),face=dict(smile=.9,brow=.5,gaze=tuple(V(-.4,-2.2,1.4))),hr=dict(p=(-.15,-.24,.13),pose='open',dir=(.1,-.8,.35),palm=(.1,-.4,1)),hl=dict(p=(.18,-.24,.13),pose='open',dir=(-.1,-.8,.35),palm=(-.1,-.4,1)))
        H=[s.boy.chest,s.dove.heart,p+V(0,0,.07),s.mom.chest]; [w.heart(i,H[i]+V(0,-.01,0),1.1*(1+.10*math.sin(t*2.6)),(.13,.075,.17,.14)[i]) for i in range(4)]; s.aim((.1,-.35,1.75),(0,.78,1.45)); w.dl.data.energy=3+6*q
        w.threads(t,H,E3(114.4,117.0,t)); f=E3(115.6,119,t); w.flower_at(hv+V(0,.45,.20),rot(0,0,t*.10),.34*f+.01,1.0*f); w.update_motes(t*1.4,(0,.4,1.1),(4.2,3.2,2.4),1,.0070)
        a=lerp(-.20,.10,u); r=lerp(2.5,3.5,E3(0,1,u)); s.look((.12+math.sin(a)*r,.4-math.cos(a)*r,1.02+.10*u),(.14,.4,lerp(.95,1.10,E3(0,.6,u))),30,8,focus=(0,.2,1))
    def s25(s,t,u):  # stillness
        k=1-E3(121.6,124.6,t); set_dissolve(1.06*k); set_sky(k); s.pie(t); g_=lerp(.9,.55,u); s.D(t,yaw=.3); bl=E3(125.4,126.0,t)*(1-E3(127.0,127.6,t)); 
        s.B(t,s.BP,yawto((-.9,.15)),head=(0,.05,.05),face=dict(smile=lerp(.6,.95,E3(123,126.5,t)),brow=.4,blink=bl,squint=.06,gaze=tuple(V(-2.2,.42,1.02))),hr=CH['r'],hl=CH['l']); s.w.heart(0,s.boy.chest,g_,.11); s.w.update_motes(t,s.boy.headpos+V(.75,0,0),(1.0,1.9,1.4),1,.0030)
        h=s.boy.headpos; s.move(u,(h+V(-1.12,-.10,.02),h+V(0,0,-.10),45),(h+V(-.84,-.08,.02),h+V(0,0,-.055),45),fst=3.2,focus=h+V(-.12,0,0))
    def render(s,t,fn):   # posed twice, so that looks exchanged between characters settle
        t1=time.time(); s.pose(t); s.pose(t); s.sc.render.filepath=fn; bpy.ops.render.render(write_still=True); return time.time()-t1
def frames(): return list(range(int(TOTAL*24)))      # every frame is truly rendered
if __name__=='__main__':
    out,wh,spp=sys.argv[1:4]; W,H=map(int,wh.split('x')); os.makedirs(out,exist_ok=True)
    if sys.argv[4].startswith('list:'):
        f=Film(W,H,int(spp))
        for t in sys.argv[4][5:].split(','): print(t,round(f.render(float(t),f'{out}/t{float(t):07.2f}.png'),1),flush=True)
    else:
        part,n=map(int,sys.argv[4].split('/')); fr=frames(); f=Film(W,H,int(spp))
        for k in fr:
            fn=f'{out}/f{k:05d}.png'; lk=fn+'.lock'
            if os.path.exists(fn): continue
            try: os.close(os.open(lk,os.O_CREAT|os.O_EXCL))
            except FileExistsError: continue
            f.render(k/24,f'{out}/tmp{part}.png'); os.replace(f'{out}/tmp{part}.png',fn); os.remove(lk)
