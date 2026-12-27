"""The film with the new cast.
  python3 film4.py bake  outdir i,j,..            simulate shots (motion dynamics + cloth) into the cache
  python3 film4.py render outdir WxH spp p/N [t0 t1] | list:t,t   render baked frames
"""
import sys,os,time,json,pickle; H4=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H4,os.path.join(H4,'..','studio_3d')]
from cloth import *
import people, film as F0
from film import *
FPS=24; Q_=20000.
class Speech:
    """mouth shapes from the letters of the line (Ukrainian spelling is phonetic) laid over the loudness of the voice"""
    V=dict(а=(1.,.35,0),я=(.95,.45,0),о=(.70,0,.85),у=(.35,0,1.),ю=(.35,0,1.),е=(.70,.75,0),є=(.7,.8,0),и=(.45,.75,0),і=(.30,1.,0),ї=(.3,1.,0),м=(-1,0,0),б=(-1,0,0),п=(-1,0,0),в=(.10,.1,.35),ф=(.08,.2,0),ш=(.22,0,.6),ж=(.22,0,.6),ч=(.22,0,.5),щ=(.22,0,.6),р=(.35,.3,0),л=(.40,.3,0))
    def __init__(s,lips):
        s.L=lips; meta={m['id']:m['text'].lower() for m in json.load(open(AUD+'/lines_meta.json'))['lines']}; s.d={}
        for k,(t0,e,z) in lips.d.items():
            T=[c for c in meta[k] if c.isalpha() or c in ' ,.!?…']; w=np.array([1.7 if c in 'аеєиіїоуюя' else .9 if c.isalpha() else .35 if c==' ' else .0 for c in T]); c=np.cumsum(w)/w.sum(); en=np.cumsum(np.clip(e-.08,0,.55)); en/=en[-1]; i=np.searchsorted(c,en).clip(0,len(T)-1); v=np.array([s.V.get(q,(.28,.35,0) if q.isalpha() else (0,.2,0)) for q in T])[i]
            v[:,0]=np.where(v[:,0]<0,0,v[:,0]*np.clip(e*1.5,0,1)); s.d[k]=(t0,gf(v[:,0],2.6),gf(v[:,1],3.5),gf(v[:,2],3.5),gf(e,9))
    def __call__(s,role,t):
        for k,(t0,o,w,r,e) in s.d.items():
            if role in k.split('_')[1] and t0<=t<t0+len(o)/100: i=min(int((t-t0)*100+3),len(o)-1); return dict(open=o[i],wide=w[i],rnd=r[i],amp=e[i])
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
            f['open']=max(sp['open']*1.15,0); f['wide']=sp['wide']; f['rnd']=sp['rnd']*.9; ac=sp['amp']; f['brow']=f.get('brow',.2)+.35*ac; h=np.array(p.get('head',(0,0,0)),float); p['head']=tuple(h+V(.05*n(2.3,1)*ac,-.07*ac+.03,.045*n(1.9,3)*ac))
        else: f['rnd']=0
        moving='fr' in p and p.get('_walk',0)
        # idle life: the pelvis drifts over one leg, shoulders answer
        sh=n(.55,.4)*.5; p['sway']=.010*S*sh; p['hiproll']=.030*sh; p['side']=p.get('side',0)-.040*sh; p['twist']=p.get('twist',0)+.025*n(.7,2.); p['lean']=p.get('lean',0)+.012*n(.9,1.2); h=np.array(p.get('head',(0,0,0)),float); p['head']=tuple(h+V(.035*n(.62,5),.022*n(.8,2),.028*sh+.012*n(1.1,4)))
        fr,fl=p.get('fr'),p.get('fl')
        if fr is not None and fl is not None and p.get('dz',0)>-.2: d=float(np.array(fr['p'],float)[2]-np.array(fl['p'],float)[2])/(.05*S); d=max(-1,min(1,d)); p['hiproll']+=-.075*d; p['sway']+=.012*S*d; p['side']=p.get('side',0)+.055*d
        for k,(fq,z) in s.KEYS.items():
            x=s.spring(k,p.get(k,0) if k!='head' else p.get('head',(0,0,0)),fq,z,dt); p[k]=tuple(x) if k=='head' else float(x)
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
        if gz is not None: f['gaze']=tuple(s.spring('gaze',gz,7.,1.,dt))
        f['asym']=.10*n(.4,2); p['face']=f; p['t']=t; return p
    def commit(s,A):
        """hair wind from the acceleration of the head"""
        if s.baked is not None: A.wind=s.wind; return
        S=A.S; tip=(A.H@V(0,.0,.10*S,1))[:3]; Ri=np.linalg.inv(A.H[:3,:3])
        if s.prev is None or 'tip' not in s.prev: w=np.zeros(3); v=np.zeros(3)
        else:
            y,v=s.prev['tip']; dt=1/FPS; w0=2*np.pi*(2.7 if s.who=='boy' else 4.); n=4
            for i in range(n): a=(i+1)/n; tx=s.prev['tp']+(tip-s.prev['tp'])*a; v=v+dt/n*(w0*w0*(tx-y)-2*.30*w0*(v-(tip-s.prev['tp'])/dt*.6)); y=y+dt/n*v
            w=y-tip; w=w*min(1,.045/(np.linalg.norm(w)+1e-9))
        s.new['tip']=(tip+w,v); s.new['tp']=tip; A.wind=Ri@w*.75; s.wind=A.wind; s.prev=s.new; s.new=None
def build_cast(f):
    f.boy=Boy4(); f.mom=Mom4(); f.speech=Speech(f.lips); f.t=0
    for a,k,n in((f.boy,'boy',1.),(f.mom,'mom',4.)): a.live=Live(f,k,n); a.shown=False
class Film4(Film):
    def __init__(s,W,H,spp):
        import film; keep=(film.Boy,film.Mom)
        class No:  # the old cast stays at home
            def __init__(s): s.face=Dummy()
            def visible(s,v): pass
        film.Boy=film.Mom=No; super().__init__(W,H,spp); film.Boy,film.Mom=keep; build_cast(s); y=s.sc.cycles; [setattr(m.cycles,'emission_sampling','NONE') for m in bpy.data.materials]
        for a in(s.boy,s.mom): a.visible=(lambda a:(lambda v:setattr(a,'shown',v)))(a)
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
            for a in act: a.live.prev=None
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
    def render(s,k,fn): t1=time.time(); s.posed(k); t2=time.time(); s.sc.render.filepath=fn; bpy.ops.render.render(write_still=True); return t2-t1,time.time()-t2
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
