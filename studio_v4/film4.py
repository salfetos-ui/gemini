"""The film with the new cast.
  python3 film4.py bake  outdir i,j,..            simulate shots (motion dynamics + cloth) into the cache
  python3 film4.py render outdir WxH spp p/N [t0 t1] | list:t,t   render baked frames
"""
import sys,os,time,json,pickle; H4=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H4,os.path.join(H4,'..','studio_3d')]
from cloth import *
from actor import handpose as hp_
from film import *
handpose=hp_
FPS=24; Q_=20000.
class Speech:
    """mouth shapes from the letters of the line (Ukrainian spelling is phonetic) laid over the loudness of the voice"""
    V=dict(а=(1.,.35,0),я=(.95,.45,0),о=(.70,0,.85),у=(.35,0,1.),ю=(.35,0,1.),е=(.70,.75,0),є=(.7,.8,0),и=(.45,.75,0),і=(.30,1.,0),ї=(.3,1.,0),м=(-1,0,0),б=(-1,0,0),п=(-1,0,0),в=(.10,.1,.35),ф=(.08,.2,0),ш=(.22,0,.6),ж=(.22,0,.6),ч=(.22,0,.5),щ=(.22,0,.6),р=(.35,.3,0),л=(.40,.3,0))
    def __init__(s,lips):
        s.L=lips; meta={m['id']:m['text'].lower() for m in json.load(open(AUD+'/lines_meta.json'))['lines']}; s.d={}
        for k,(t0,e,z) in lips.d.items():
            T=[c for c in meta[k] if c.isalpha() or c in ' ,.!?…']; w=np.array([1.7 if c in 'аеєиіїоуюя' else .9 if c.isalpha() else .35 if c==' ' else .0 for c in T]); c=np.cumsum(w)/w.sum(); en=np.cumsum(np.clip(e-.08,0,.55)); en/=en[-1]; i=np.searchsorted(c,en).clip(0,len(T)-1); v=np.array([s.V.get(q,(.28,.35,0) if q.isalpha() else (0,.2,0)) for q in T])[i]
            v[:,0]=np.where(v[:,0]<0,0,v[:,0]*np.clip(e*2.2,0,1)); s.d[k]=(t0,gf(v[:,0],2.6),gf(v[:,1],3.5),gf(v[:,2],3.5),gf(e,9))
    def __call__(s,role,t):
        for k,(t0,o,w,r,e) in s.d.items():
            if role in k.split('_')[1] and t0<=t<t0+len(o)/100: i=min(int((t-t0)*100+3),len(o)-1); return dict(open=o[i],wide=w[i],rnd=r[i],amp=e[i])
def blink(t,seed,rate=4.2):
    b=0
    for k in range(int(t/rate)-1,int(t/rate)+2):
        c=(k+.5+.40*math.sin(k*12.9+seed*7.1))*rate; d=t-c; b=max(b,float(ss(-.09,-.02,d)*ss(.17,.03,d)))
    return b
Film.B.__globals__['blink']=blink
class Live:
    """gives weight to the staging: springs with lag and overshoot, weight shifts, speech accents, swinging hair"""
    KEYS=dict(head=(3.0,.62),lean=(2.4,.70),side=(2.2,.7),twist=(2.6,.62),dz=(3.6,.62),hiproll=(2.2,.8),sway=(2.,.9))
    def __init__(s,film,who,seed): s.f=film; s.who=who; s.seed=seed; s.prev=None; s.new=None; s.frame=None; s.baked=None
    def spring(s,k,x,f,z,dt):
        x=np.asarray(x,float)
        if s.prev is None or k not in s.prev or s.prev[k][0].shape!=x.shape: s.new[k]=(x,0*x,x); return x
        y,v,x0=s.prev[k]; n=4; h=dt/n; w=2*np.pi*f; vx=(x-x0)/dt
        for i in range(n): a=(i+1)/n; tx=x0+(x-x0)*a; v=v+h*(w*w*(tx-y)-2*z*w*(v-.55*vx)); y=y+h*v
        s.new[k]=(y,v,x); return y
    def __call__(s,A,p):
        t=s.f.t
        if s.baked is not None: return s.baked
        s.new={} if s.new is None or s.stamp!=t else s.new; s.stamp=t; p=dict(p); f=dict(p.get('face',{})); n=lambda a,b: math.sin(t*a+b+s.seed)+.6*math.sin(t*a*1.73+b*2.1+s.seed); S=A.S; dt=1/FPS
        sp=s.f.speech(s.who,t)
        if sp:
            f['open']=max(sp['open']*1.35,0); f['wide']=sp['wide']; f['rnd']=sp['rnd']*.9; ac=sp['amp']; f['brow']=f.get('brow',.2)+.35*ac; h=np.array(p.get('head',(0,0,0)),float); p['head']=tuple(h+V(.05*n(2.3,1)*ac,-.07*ac+.03,.045*n(1.9,3)*ac))
        else: f['rnd']=0
        moving='fr' in p and p.get('_walk',0)
        # idle life: the pelvis drifts over one leg, shoulders answer
        sh=n(.55,.4)*.5; p['sway']=.010*S*sh; p['hiproll']=.030*sh; p['side']=p.get('side',0)-.040*sh; p['twist']=p.get('twist',0)+.025*n(.7,2.); p['lean']=p.get('lean',0)+.012*n(.9,1.2); h=np.array(p.get('head',(0,0,0)),float); p['head']=tuple(h+V(.035*n(.62,5),.022*n(.8,2),.028*sh+.012*n(1.1,4)))
        fr,fl=p.get('fr'),p.get('fl')
        if fr is not None and fl is not None and p.get('dz',0)>-.2: d=float(np.array(fr['p'],float)[2]-np.array(fl['p'],float)[2])/(.05*S); d=max(-1,min(1,d)); p['hiproll']+=-.075*d; p['sway']+=.012*S*d; p['side']=p.get('side',0)+.055*d
        for k,o in(('hr',-1),('hl',1)):
            g=p.get(k)
            if g is None: g=dict(p=V(o*(A.shw+.045*S),-.02,A.torso*A.shz-A.arm*1.82))
            g=dict(g); q=np.array(g['p'],float)
            if not g.get('world'): q=s.spring(k,q+V(.004*n(1.3,o),.005*n(1.1,o*2),.004*n(1.6,o*3))*S,3.4,.58,dt)
            g['p']=q
            for m in('dir','palm'):
                if m in g and not g.get('world'): g[m]=s.spring(k+m,g[m],3.0,.6,dt)
            g['pose']=tuple(s.spring(k+'f',handpose(g),3.2,.75,dt)); p[k]=g
        for k,fq in(('smile',2.6),('brow',4.2),('browang',3.5),('squint',3.5)): f[k]=float(s.spring('f'+k,f.get(k,.5 if k=='smile' else 0),fq,.8,dt))
        gz=f.get('gaze')
        if gz is not None and hasattr(A,'headpos'):   # the head goes where the eyes cannot
            d=np.array(gz,float)-A.headpos; L=np.linalg.norm(d); h=np.array(p.get('head',(0,0,0)),float); ny=(yawto(d)-p.get('yaw',0)-p.get('twist',0)+math.pi)%(2*math.pi)-math.pi; np_=math.atan2(d[2]-.02*S,math.hypot(d[0],d[1])); soft=lambda e,m:math.copysign(max(abs(e)-m,0),e); h[1]+=np.clip(soft(np_-h[1]-.03,.09)*.85,-.45,.45)*(L>.15); h[0]+=np.clip(soft(ny-h[0],.30)*.8,-.7,.7)*(abs(ny)<1.7)*(L>.15); p['head']=tuple(h)
        for k,(fq,z) in s.KEYS.items():
            x=s.spring(k,p.get(k,0) if k!='head' else p.get('head',(0,0,0)),fq,z,dt); p[k]=tuple(x) if k=='head' else float(x)
        if gz is not None: f['gaze']=tuple(s.spring('gaze',gz,7.,1.,dt))
        f['asym']=.10*n(.4,2); p['face']=f; p['t']=t; return p
    def commit(s,A):
        """hair wind from the acceleration of the head"""
        if s.baked is not None: A.wind=s.wind; return
        for k_,c_ in(('hr','R'),('hl','L')): A.p[k_]['pole']=A.pole_new[c_]
        A.pole_prev=dict(A.pole_new)
        S=A.S; tip=(A.H@V(0,.0,.10*S,1))[:3]; Ri=np.linalg.inv(A.H[:3,:3])
        if s.prev is None or 'tip' not in s.prev: w=np.zeros(3); v=np.zeros(3)
        else:
            y,v=s.prev['tip']; dt=1/FPS; w0=2*np.pi*(2.7 if s.who=='boy' else 4.); n=4
            for i in range(n): a=(i+1)/n; tx=s.prev['tp']+(tip-s.prev['tp'])*a; v=v+dt/n*(w0*w0*(tx-y)-2*.30*w0*(v-(tip-s.prev['tp'])/dt*.6)); y=y+dt/n*v
            w=y-tip; w=w*min(1,.024/(np.linalg.norm(w)+1e-9))
        s.new['tip']=(tip+w,v); s.new['tp']=tip; A.wind=Ri@w*.75; s.wind=A.wind; s.prev=s.new; s.new=None
def build_cast(f):
    f.boy=Boy4(); f.mom=Mom4(); f.speech=Speech(f.lips); f.t=0
    for a,k,n in((f.boy,'boy',1.),(f.mom,'mom',4.)): a.solve(dict(pos=(0,0,0))); a.live=Live(f,k,n); a.shown=False
def graceful_dove():
    """the same bird, slimmer, with smooth white down and deep sky-blue eyes"""
    import inspect,creatures; src=inspect.getsource(creatures.Dove)
    for a,b in (("rr=np.array([.012,.040,.066,.077,.064,.045,.0425,.041,.004])","rr=np.array([.012,.034,.055,.063,.052,.0365,  .0375,.0375,.032,.019,.003])"),("hcw+Rh@V(0,-.018,.031)]]","hcw+Rh@V(0,-.010,.0225),hcw+Rh@V(0,-.0145,.0335),hcw+Rh@V(0,-.0165,.0395)]]"),("np.linspace(0,1,9),rr","np.linspace(0,1,11),rr"),("s.eyes.append((","s.eyes.append(("),("s.er=.0142","s.er=.0116"),(".0192",".0158"),
        ("st=[(0,'#02060f'),(.34,'#030a18'),(.40,'#1f6fc4'),(.60,'#6fc6ff'),(.80,'#c9f1ff'),(.90,'#3a86cf'),(1,'#1a3a66')]","st=[(0,'#01030a'),(.47,'#020817'),(.53,'#0e4a9c'),(.66,'#2f8fe0'),(.80,'#7ccbff'),(.90,'#2a6db8'),(1,'#0c2144')]"),
        ("P.inputs['Emission Strength'].default_value=.55","P.inputs['Emission Strength'].default_value=.34"),("s.dr=rng.normal(size=(s.dn,3))*.22","s.dr=rng.normal(size=(s.dn,3))*.10"),("s.dm=mat('Ddown','#ffffff',.6,emit=.09","s.dm=mat('Ddown','#ffffff',.6,emit=.20"),("[.018,.017,.012,.0085,.0080]","[.017,.015,.011,.0070,.0062]"),
        ("(t*.34*(1-.5*t))","(t*.22*(1-.55*t))"),(".00065,.0002",".0008,.00025"),("*.0290+V","*.0312+V"),("*.0296+V","*.0326+V"),("-.032-.029*t","-.0275-.028*t"),("-.030-.026*t","-.0255-.025*t"),("(sx*.052,-.040,.165)","(sx*.043,-.040,.160)"),("s.mf=mat('Df','#ffffff',.38,emit=.10","s.mf=mat('Df','#ffffff',.38,emit=.16")):
        assert a in src,a; src=src.replace(a,b)
    ns=dict(vars(creatures)); exec(src,ns); return ns['Dove']
class Film4(Film):
    def __init__(s,W,H,spp):
        import film; film.Dove=graceful_dove(); keep=(film.Boy,film.Mom)
        class No:  # the old cast stays at home
            def __init__(s): s.face=Dummy()
            def visible(s,v): pass
        globals()['Dove']=film.Dove; Film.__init__.__globals__['Dove']=film.Dove; Film.__init__.__globals__.update(Boy=No,Mom=No); film.Boy=film.Mom=No; super().__init__(W,H,spp); film.Boy,film.Mom=keep; build_cast(s); y=s.sc.cycles; y.transparent_max_bounces=64; s.sc.cycles_curves.shape=os.environ.get('HAIR','THICK'); s.sc.cycles_curves.subdivisions=2; [setattr(m.cycles,'emission_sampling','NONE') for m in bpy.data.materials]
        for a in(s.boy,s.mom): a.visible=(lambda a:(lambda v:setattr(a,'shown',v)))(a)
        L=[]
        for n,col,sz in(('kk',(1,.80,.60),1.),('rr',(1,.84,.66),.7)): l=bpy.data.lights.new(n,'AREA'); l.color=col; l.size=sz; o=link(bpy.data.objects.new(n,l)); o.visible_camera=False; o.visible_glossy=False; L.append(o)
        s.pl=L
    def pose(s,t):
        super().pose(t); i=max(k for k,c in enumerate(CUTS[:-1]) if c<=t+1e-6); on=(s.boy.shown or s.mom.shown) and i not in(0,3,8,len(CUTS)-2)
        for o in s.pl: o.hide_render=not on
        if on:
            c=s.cam; R=np.array(c.matrix_basis.to_3x3()) if False else np.array(c.rotation_euler.to_matrix()); d=float(np.clip(c.data.dof.focus_distance,.5,2.6)); F=np.array(c.location)-R[:,2]*c.data.dof.focus_distance; k=np.clip(d*.75,.55,1.5)
            for o,v,e in zip(s.pl,(R[:,0]*-.75+V(0,0,.55)+R[:,2]*.95,R[:,0]*.75+V(0,0,.75)-R[:,2]*.95),s.PW): q=F+v*k; o.location=q; o.rotation_euler=(Vector(tuple(F))-Vector(tuple(q))).to_track_quat('-Z','Y').to_euler(); o.data.energy=e*k*k; o.data.size=.8*k
    PW=(8.,10.)
    def show(s,a,v):
        for o in a.parts: o.hide_render=not v; o.hide_viewport=not v
    def posed(s,k,first=False,bake=None):
        """frame k: stage twice so that looks exchanged between characters settle, then commit"""
        t=s.t=k/FPS+1e-7; act=(s.boy,s.mom)
        if bake is None:
            d=s.load(k)
            for a,n in zip(act,('boy','mom')):
                q=d.get(n)
                if q: a.live.baked=q['p']; a.live.wind=q['wind']
        elif first: 
            for a in act: a.live.prev=None; a.pole_prev={}; a.pole_new={}
        s.pose(t); s.pose(t); out={}
        for a,n in zip(act,('boy','mom')):
            if bake is None: s.show(a,a.shown)
            if not a.shown: continue
            if bake is None: s.commit(a,d[n]); continue
            a.live.commit(a); vf,_=a.facev(a.p.get('face',{})); a.vf=vf; a.vl=a.skin(vf)
            if first or a.cloth.P[0].x is None: a.cloth.advance(0,True); [a.cloth.advance(1/FPS) for _ in range(6)]
            else: a.cloth.advance(1/FPS)
            c=a.M[:3,3]; out[n]=dict(p=a.p,wind=a.wind,c=c,x=[None if p.x is None else np.clip((p.x-c)*Q_,-32767,32767).astype(np.int16) for p in a.cloth.P])
        return out
    def commit(s,a,q): a.cloth.cache=[None if x is None else x/Q_+q['c'] for x in q['x']]; a.live.commit(a); a.commit(); a.dress_up()
    def load(s,k):
        fn=f'{s.cache}/{k:05d}.pkl'; return pickle.load(open(fn,'rb')) if os.path.exists(fn) else {}
    def render(s,k,fn): t1=time.time(); s.posed(k); t2=time.time();  s.sc.render.filepath=fn; bpy.ops.render.render(write_still=True); return t2-t1,time.time()-t2
def s4(s,t,u):   # mom turns, sees him, opens her arms wide and comes
    s.pie(t,False); pos,f,sw,bob=walk(t,26.0,29.3,(1.30,1.12,0),(-.10,.22,0),.19,.05,'s',.068); k=E3(25.3,26.3,t); y=lerp(math.pi,yawto((-1,-.42)),k); op=E3(26.0,27.0,t); cl=E3(28.4,29.4,t); w1=.03*math.sin(t*3.4)*op*(1-cl)
    L0=dict(p=V(.19,-.10+.08*sw,.03)); R0=dict(p=V(-.19,-.10-.08*sw,.03)); L1=dict(p=(.40-.12*cl,-.17-.08*cl,.215+w1),pose='open',dir=(.72,-.55,.30),palm=(-.15,-.62,.80)); R1=dict(p=(-.40+.12*cl,-.17-.08*cl,.200-w1),pose='open',dir=(-.72,-.55,.25),palm=(.15,-.62,.80))
    s.M(t,pos+V(0,0,.010*bob),y,dz=-.020,fr=f[0],fl=f[1],lean=.04+.06*cl,twist=.10*sw,head=(0,-.08*k,.10*op*(1-cl)+.05*math.sin(t*1.8)),face=dict(smile=1.0,brow=.65,gaze=(-.95,-.05,.8)),hl=hmix(L0,L1,op),hr=hmix(R0,R1,op))
    s.B(t,(-.95,-.05,0),yawto((1,.3)),face=dict(smile=.9,gaze=tuple(s.mom.headpos)),hl=CH['l'],hr=CH['r']); s.move(u,((-.75,-1.50,1.10),(1.05,.95,1.12),34),((-1.05,-1.35,1.12),(.02,.30,1.16),35),fst=3.5,focus=s.mom.headpos)
Film4.s4=s4
import inspect,textwrap,re as _re
def patch(name,*subs):
    """small corrections of the old staging"""
    src=textwrap.dedent(inspect.getsource(getattr(Film,name)))
    for a,b in subs:
        assert a in src,(name,a); src=src.replace(a,b)
    ns=dict(globals()); exec(src,ns); setattr(Film4,name,ns[name])
patch('s16',("dict(p=(-.292,.020,.345),dir=(-.86,.30,.42),palm=(0,-.4,-1),pose='point')","dict(p=(-.335,-.010,.275),dir=(-.95,.28,.16),palm=(.1,-.25,-1),pose='point')"),("y2=yawto((.80,-.42))","y2=lerp(yawto((.80,-.42)),yawto((.22,-1)),pt)"))
patch('stroke',('.200*','.186*'),('.218*','.197*'))
def shot_range(i): return math.ceil(CUTS[i]*FPS-1e-6),math.ceil(CUTS[i+1]*FPS-1e-6)
if __name__=='__main__':
    mode,out=sys.argv[1:3]; os.makedirs(out,exist_ok=True)
    if mode=='bake':
        f=Film4(64,36,1)
        for i in map(int,sys.argv[3].split(',')):
            a,b=shot_range(i); t0=time.time(); step=1
            if len(sys.argv)>4: b=min(b,a+int(sys.argv[4]))
            for k in range(a,b): pickle.dump(f.posed(k,k==a,True),open(f'{out}/{k:05d}.pkl','wb'),4)
            print('shot',i,b-a,'frames',round(time.time()-t0,1),'s',flush=True)
    else:
        W,H=map(int,sys.argv[3].split('x')); f=Film4(W,H,int(sys.argv[4])); f.cache=sys.argv[5]; w=sys.argv[6]
        if w.startswith('list:'):
            for t in w[5:].split(','): k=int(round(float(t)*FPS)); print(t,[round(q,1) for q in f.render(k,f'{out}/t{float(t):07.2f}.png')],flush=True)
        else:
            part,n=map(int,w.split('/')); T=[float(x) for x in sys.argv[7:9]] or [0,TOTAL]
            for k in range(int(T[0]*FPS),int(T[1]*FPS)):
                fn=f'{out}/f{k:05d}.png'; lk_=fn+'.lock'
                if os.path.exists(fn): continue
                try: os.close(os.open(lk_,os.O_CREAT|os.O_EXCL))
                except FileExistsError: continue
                f.render(k,f'{out}/tmp{part}.png'); os.replace(f'{out}/tmp{part}.png',fn); os.remove(lk_)
