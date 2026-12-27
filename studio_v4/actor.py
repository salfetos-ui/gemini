"""Actor: anatomical character with skeleton, face action units, hair and simulated clothes.
Same interface as studio_3d.people.Person (update / visible / H / M / headpos / chest / press), so the staging of the film drives it."""
import sys,os; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HERE,os.path.join(HERE,'..','studio_3d')]
import bpy,math,numpy as np,hashlib,pickle
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
import human as hm; from human import base,groups,RIG,WT,target,LIPS,kids,bw
from cast import CAST,LOOK,EX
import look as lk, head as hd
from lib import V,nz,ss,lerp,rot,m4,setv,setm,ik,link,srgb
R3=lambda ax,an: np.array(Matrix.Rotation(float(an),3,Vector(tuple(np.asarray(ax,float)))))
def align(a,b):
    a,b=nz(a),nz(b); return np.array(Vector(tuple(a)).rotation_difference(Vector(tuple(b))).to_matrix())
AU={'open':{EX+'mouth-open':1},'smile':{EX+'mouth-corner-puller':1},'wide':{EX+'mouth-retraction':1},'round':{EX+'mouth-protusion':1},'part':{EX+'mouth-part-later':1},'sad':{EX+'mouth-depression':1},
 'cl':{EX+'eye-left-closure':1},'cr':{EX+'eye-right-closure':1},'sl':{EX+'eye-left-slit':1,EX+'eye-right-slit':1},'op':{EX+'eye-left-opened-up':1,EX+'eye-right-opened-up':1},
 'bu':{EX+'eyebrows-left-up':1,EX+'eyebrows-right-up':1},'bi':{EX+'eyebrows-left-inner-up':1,EX+'eyebrows-right-inner-up':1},'bd':{EX+'eyebrows-left-down':1,EX+'eyebrows-right-down':1},'ck':{'cheek/l-cheek-trans-up':1,'cheek/r-cheek-trans-up':1},'nz':{EX+'nose-left-dilatation':1,EX+'nose-right-dilatation':1}}
SPEC=dict(boy=dict(S=1.0,hip=.40,torso=.285,neck=.030,cz=.125,shw=.092,shz=.86,arm=.135,hipw=.052,leg=.172,headh=.292,down=.022,hand=1.18,foot=1.10,girth=1.0),
          mom=dict(S=1.35,hip=.80,torso=.44,neck=.075,cz=.1175,shw=.122,shz=.86,arm=.225,hipw=.068,leg=.372,headh=.272,down=.016,hand=.98,foot=.95,girth=.92))
ORDER=[]
def order():
    if not ORDER:
        q=['root']
        for b in q: ORDER.append(b); q+=[k for k,x in RIG.items() if x['parent']==b]
    return ORDER
def fit(H,sp):
    """scale limbs, torso and head to the staging proportions; returns rest vertices (hips at the origin) and rest joints"""
    v0=H.v; J={b:H.joint(b) for b in RIG}; T={b:H.joint(b,'tail') for b in RIG}; hip=(J['upperleg01.L']+J['upperleg01.R'])/2; hip[1]=J['spine05'][1]
    nb=J['neck01']; k=sp['torso']/(nb[2]-hip[2]); G={}; P={}; I=np.eye(3)*k*sp['girth']; I[2,2]=k
    def put(b,M,p): G[b]=M; P[b]=np.asarray(p,float)
    def sub(b):
        for c in order():
            if RIG[c]['parent']==b: yield c
    hw=H.headw(); f=v0[:13380][hw[:13380]>.97]; ks=sp['headh']/(v0[:13380,2].max()-v0[:13380][(hw[:13380]>.9)][:,2].min())
    stretch=lambda d,l,g: np.eye(3)*g+np.outer(nz(d),nz(d))*(l-g)
    for b in order():
        p=RIG[b]['parent']
        if not p: put(b,I,(J[b]-hip)*V(k,k,k)); continue
        pos=P[p]+G[p]@(J[b]-J[p]); M=G[p]; o=-1 if b.endswith('.R') else 1
        if b.startswith('spine') or b.startswith('neck') and b!='neck01': pass
        if b=='neck01': pos=V(0,pos[1],sp['torso'])
        if b.startswith('upperarm01'): pos=V(o*sp['shw'],pos[1],sp['torso']*sp['shz']); e=J['lowerarm01'+b[-2:]]-J[b]; M=stretch(e,sp['arm']/np.linalg.norm(e),k*sp['girth'])
        if b.startswith('lowerarm01'): pos=P['upperarm01'+b[-2:]]+G['upperarm01'+b[-2:]]@(J[b]-J['upperarm01'+b[-2:]]); e=J['wrist'+b[-2:]]-J[b]; M=stretch(e,sp['arm']/np.linalg.norm(e),k*sp['girth'])
        if b.startswith('wrist'): M=np.eye(3)*k*sp['hand']
        if b.startswith('upperleg01'): pos=V(o*sp['hipw'],pos[1],-.01*sp['S']); e=J['lowerleg01'+b[-2:]]-J[b]; M=stretch(e,sp['leg']/np.linalg.norm(e),k*sp['girth'])
        if b.startswith('lowerleg01'): e=J['foot'+b[-2:]]-J[b]; M=stretch(e,sp['leg']/np.linalg.norm(e),k*sp['girth'])
        if b.startswith('foot'): M=np.eye(3)*k*sp['foot']
        if b=='head': M=np.eye(3)*ks
        put(b,M,pos)
    # skull centre sits where the staging expects the head
    c=V(0,(f[:,1].max()+f[:,1].min())/2,(v0[:13380,2].max()+f[:,2].min())/2); want=V(0,-.012,sp['torso']+sp['neck']+sp['cz']-sp['down']); shift=want-(P['head']+G['head']@(c-J['head'])); shift[1]*=.6
    for b in kids('head'): P[b]=P[b]+shift
    for i,b in enumerate(('neck02','neck03')): P[b]=P[b]+shift*(.35,.75)[i]
    n=len(v0); out=np.zeros((n,3)); ws=np.zeros(n)
    for b in order():
        a=np.array(WT.get(b,[])).reshape(-1,2)
        if len(a): i=a[:,0].astype(int); out[i]+=a[:,1:2]*((v0[i]-J[b])@G[b].T+P[b]); ws[i]+=a[:,1]
    out/=np.maximum(ws,1e-9)[:,None]; TT={b:P[b]+G[b]@(T[b]-J[b]) for b in P}
    return out,P,TT,want,ks
def rest(who):
    """cached: rest vertices, joints, action-unit deltas"""
    src=''.join(open(os.path.join(HERE,f)).read() for f in('human.py','cast.py'))+str(AU)+str(SPEC[who])+open(__file__).read().split('def rest(')[0]; fn=f'{os.environ.get("CACHE","/tmp")}/{who}_{hashlib.md5(src.encode()).hexdigest()[:10]}.pkl'
    if os.path.exists(fn): return pickle.load(open(fn,'rb'))
    H=CAST[who](); v,P,T,hc,ks=fit(H,SPEC[who]); D={}
    for k,x in AU.items(): D[k]=(CAST[who](x).v-H.v)*ks
    eb={c:H.eyeball(c) for c in 'lr'}; hw=H.headw(); r=dict(v=v,P=P,T=T,hc=hc,D={k:d.astype(np.float32)*(hw[:,None]>.02) for k,d in D.items()},raw=H.v,ks=ks,hw=hw); pickle.dump(r,open(fn+str(os.getpid()),'wb')); os.replace(fn+str(os.getpid()),fn); return r
class Dummy: pass
class Actor:
    def __init__(s,who):
        s.who=who; sp=s.sp=SPEC[who]; [setattr(s,k,x) for k,x in sp.items()]; s.fS=1; s.r=r=rest(who); s.v0=r['v']; s.J=r['P']; s.T=r['T']; s.hc=r['hc']; K=LOOK[who]; F=base()[2]; G=base()[4]; s.G=groups()
        s.ank=-(s.v0[:13380,2].min()-s.J['foot.L'][2]); s.Rh_={}; n=len(s.v0)
        s.bi={b:(np.array(WT[b])[:,0].astype(int),np.array(WT[b])[:,1:2]) for b in order() if WT.get(b)}; ws=np.zeros(n)
        for i,w in s.bi.values(): ws[i]+=w[:,0]
        s.ws=np.maximum(ws,1e-9)[:,None]; s.hd=set(kids('head'))
        # ---- head-space geometry helper (rest pose, origin = skull centre)
        H=s.HH=Dummy(); hv=s.v0; H.v=hv; H.G=s.G; H.eyeball=lambda c: hm.Human.eyeball(H,c); H.eyec=lambda c: H.v[H.G[f'helper-{c}-eye']].mean(0); H.headw=lambda: r['hw']; B=s.B=BVHTree.FromPolygons(hv[:13380].tolist(),[f for f,g in zip(F,G) if g=='body'])
        s.parts=[]
        def obj(name,faces,m,sub=1):
            u=np.array(sorted({i for f in faces for i in f})); mp=np.full(n,-1); mp[u]=np.arange(len(u)); me=bpy.data.meshes.new(who+name); me.from_pydata(hv[u].tolist(),[],[[int(mp[i]) for i in f] for f in faces]); me.shade_smooth(); me.materials.append(m); o=link(bpy.data.objects.new(who+name,me)); o['u']=0; s.parts.append(o)
            if sub: q=o.modifiers.new('s','SUBSURF'); q.levels=q.render_levels=sub
            return o,u
        skin=lk.skinmat(K['skin'],K['lip'],K['blush'],K['freck'],K['hair']); keep=s.skinfaces([f for f,g in zip(F,G) if g=='body'])
        s.body,s.bu=obj('body',keep,skin,1)
        dark=lk.mat('teeth'+who,(.88,.84,.78),.18,.2); tg=lk.mat('tongue'+who,(.55,.17,.17),.35,.3); s.teeth=[obj('teeth',[f for f,g in zip(F,G) if 'teeth' in g],dark,1),obj('tongue',[f for f,g in zip(F,G) if 'tongue' in g],tg,1)]
        er=H.eyeball('l')[1]; s.eyem=[lk.eyemat(K['iris'],K['rim'],K['glow'],asp=(1,er[1]/er[0],er[2]/er[0])) for _ in 'lr']; s.balls=[lk.ball(H,c,m,48) for c,m in zip('lr',s.eyem)]; s.parts+=s.balls
        for q in s.balls: v=s.get(q)-s.hc; setv(q,v)
        a=H.eyec('l')[2]*0+1; sc=r['ks']  # sizes below were tuned on the unscaled head
        s.lash=hd.lashes(H,lk.hairmat((.012,.006,.004)),L=(.0044 if who=='boy' else .0100)*sc); s.brow=hd.brows(H,B,lk.hairmat(K['brow']),h=er[2]*1.18,th=(.0060 if who=='boy' else .0040)*sc); s.hair=(hd.curls if who=='boy' else hd.updo)(H,B,lk.hairmat(K['hair']),sc=sc)
        s.hairs=[s.hair,s.lash,s.brow]; s.parts+=s.hairs; s.cP=[]
        for o in s.hairs:
            p=np.zeros(len(o.data.points)*3,np.float32); o.data.attributes['position'].data.foreach_get('vector',p); s.cP.append(p.reshape(-1,3)-s.hc.astype(np.float32)); s.setc(o,s.cP[-1])
        s.k=[len(o.data.curves[0].points) for o in s.hairs]
        # roots of brow hairs follow the skin; lashes follow the lash cards of the base mesh
        from scipy.spatial import cKDTree
        rb=s.cP[2].reshape(-1,s.k[2],3)[:,0]+s.hc; d,i=cKDTree(hv[:13380]).query(rb,6); w=1/(d+1e-4)**2; s.bb=(i,w/w.sum(1,keepdims=True)); m_=len(rb)//2; s.brfit=np.zeros((m_*2,m_*2))
        for q_ in(slice(0,m_),slice(m_,2*m_)): x_=rb[q_,0]; x_=(x_-x_.mean())/np.ptp(x_); A_=np.stack([1+0*x_,x_,x_**2],1); s.brfit[q_,q_]=A_@np.linalg.pinv(A_)
        
        rl=s.cP[1].reshape(-1,s.k[1],3)[:,0]+s.hc; I_=[];W_=[]; k_=0; s.lup=np.zeros(len(rl),bool)
        for c in 'lr':
            for up,m_ in((1,130),(0,50)):
                g=s.G[f'helper-{c}-eyelashes-{2 if up else 1}']; e,q=H.eyeball(c); l=np.linalg.norm((hv[g]-e)/q,axis=1); g=g[l<np.quantile(l,.38)]; d,i=cKDTree(hv[g]).query(rl[k_:k_+m_],4); w=1/(d+4e-4)**2; I_.append(g[i]); W_.append(w/w.sum(1,keepdims=True)); s.lup[k_:k_+m_]=up; k_+=m_
        s.lb=(np.concatenate(I_),np.concatenate(W_))
        P0=s.cP[0].reshape(-1,s.k[0],3)[:,0]+s.hc; s.cP0=P0[H_top(s,P0)]; s.paint(); s.hand0(); s.cloth=None; s.flat=True; s.press_=None; s.wind=np.zeros(3); s.face=Dummy(); s.face.eyem=s.eyem[0]
    def get(s,o): p=np.zeros(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',p); return p.reshape(-1,3)
    def setc(s,o,p): o.data.attributes['position'].data.foreach_set('vector',np.asarray(p,np.float32).ravel()); o.data.update_tag()
    def skinfaces(s,F): return F
    def paint(s):
        H=s.HH; p=s.v0[s.bu]; k=s.r['ks']; e=(H.eyec('l')+H.eyec('r'))/2; q=s.v0[LIPS()]; ml=q.mean(0); hh=e[2]-ml[2]; hd_=s.r['hw'][s.bu]>.5; fy=p[hd_][:,1].min(); blob=lambda c,r: np.exp(-(((p-c)/np.array(r)/k)**2).sum(1)); bl=0; fr=0; ex=H.eyec('l')[0]
        for o in(1,-1):
            ck=V(o*ex*1.22,fy+.03*k,e[2]-hh*.60); bl=bl+.50*blob(ck,(.031,.05,.023)); fr=fr+.8*blob(ck+V(-o*.012*k,0,.006*k),(.026,.05,.012)); ec=V(o*np.abs(p[hd_][:,0]).max()*.98,.0,e[2]-.01*k); bl=bl+.45*blob(ec,(.012,.03,.03))
        for c_ in 'lr': e_,r_=H.eyeball(c_); l_=np.sqrt((((p-e_)/r_)**2).sum(1)); bl=bl+.16*ss(1.35,1.02,l_)*hd_
        no=V(0,fy,e[2]-hh*.50); bl=bl+.45*blob(no,(.014,.018,.011)); fr=fr+.7*blob(no,(.02,.03,.012))
        for t in [f'finger{i}-3.{c}' for i in range(1,6) for c in 'LR']+[f'toe{i}-{2 if i==1 else 3}.{c}' for i in range(1,6) for c in 'LR']+[f'lowerarm01.{c}' for c in 'LR']: r_=.010*s.S if 'low' not in t else .02*s.S; bl=bl+.45*np.exp(-(((p-s.T[t] if 'low' not in t else p-s.J[t])/r_)**2).sum(1))
        rt=s.cP0; from scipy.spatial import cKDTree; d,_=cKDTree(rt).query(p); sc_=ss(.012*k,.004*k,d)*hd_
        me=s.body.data; lk.attr(me,'scalp',np.clip(sc_*(.8 if s.who=='boy' else 1.25),0,.96)); lk.attr(me,'blush',np.clip(bl,0,.85)); lk.attr(me,'freck',np.clip(fr,0,1)); lk.attr(me,'lip',ss(.45,1,hd.lipw()[s.bu])*(.58 if s.who=='boy' else .78))
    def hand0(s):
        s.hr={}
        for c,o in(('L',1),('R',-1)):
            w=s.J['wrist.'+c]; d=nz(s.J['finger3-1.'+c]-w); q=s.J['finger2-1.'+c]-s.J['finger5-1.'+c]; pn=nz(np.cross(d,q)*o); pn=nz(pn-d*(pn@d)); s.hr[c]=(d,pn,s.frame(d,pn,o))
    def frame(s,d,pn,o): z=-nz(d); x=-o*pn; return np.stack([x,np.cross(z,x),z],1)
    def visible(s,v):
        for o in s.parts+(s.cloth.objs if s.cloth else []): o.hide_render=not v; o.hide_viewport=not v
    # ------------------------------------------------------------------ pose
    def solve(s,p):
        """skeleton: returns rotation and position per bone in the local frame M"""
        J=s.J; R0=rot(p.get('yaw',0)); root=np.array(p['pos'],float); M=m4(R0@np.array(Matrix.Rotation(p.get('hiproll',0),3,'Y')),root+R0@V(p.get('sway',0),0,0)+V(0,0,s.hip+p.get('dz',0))); s.M=M; Mi=np.linalg.inv(M); lean,side,tw=p.get('lean',0),p.get('side',0),p.get('twist',0); br=p.get('breath',0)
        G={'root':np.eye(3)}; X={'root':J['root'].copy()}; O={}; PO={}
        sp_=['spine05','spine04','spine03','spine02','spine01']; bend=lambda u: rot(tw*u)@rot(0,-lean*u,0)@np.array(Matrix.Rotation(side*u,3,'Y'))
        for i,b in enumerate(sp_): O[b]=bend((i+1)/5)
        Rch=O['spine01']; s.Rch=Rch; hy,hp,hr=p.get('head',(0,0,0)); Rh=rot(hy,hp,hr)
        def fk(b):
            pr_=RIG[b]['parent']; X[b]=PO.get(b,X[pr_]+G[pr_]@(J[b]-J[pr_]) if pr_ else J[b]); G[b]=O.get(b,G[pr_] if pr_ else np.eye(3))
        for b in sp_: fk(b)
        nb=X['spine01']+Rch@(J['neck01']-J['spine01']); hj=nb+Rch@V(0,0,0); qs=[np.array(Matrix(Rch.tolist()).to_quaternion().slerp(Matrix(Rh.tolist()).to_quaternion(),k).to_matrix()) for k in(.25,.5,.75)]
        O['neck01'],O['neck02'],O['neck03']=qs; O['head']=Rh
        s.hands_=[]; self_=s
        # arms
        for sx,c,key in((-1,'R','hr'),(1,'L','hl')):
            tg=p.get(key) or dict(p=V(sx*(s.shw+.045*s.S),-.02,s.torso*s.shz-s.arm*1.82)); t=np.array(tg['p'],float)
            if tg.get('world'): t=(Mi@np.r_[t,1])[:3]
            sh0=X['spine01']+Rch@(J['upperarm01.'+c]-J['spine01']); rch=np.linalg.norm(t-sh0)/(2*s.arm); up=ss(-.2,.9,(Rch.T@nz(t-sh0))[2]); fw=(Rch.T@nz(t-sh0))[1]; lift=.38*up+.05+.12*ss(.9,1.15,rch)
            cl=J['clavicle.'+c]; Rc=Rch@R3((0,-1,0),sx*lift*.55)@R3((0,0,1),sx*fw*.22*ss(.55,1.,rch)); O['clavicle.'+c]=Rc; O['shoulder01.'+c]=Rc; clx=X['spine01']+Rch@(cl-J['spine01']); sh=clx+Rc@(J['upperarm01.'+c]-cl)
            h_=tg.get('pole',tg.get('hint',V(sx*.6,.8,-.3))); j,e=ik(sh,t,s.arm,s.arm,h_); pol=lambda: (lambda x,v: nz(v-x*(v@x)))(nz(e-sh),j-sh)
            if 'pole' not in tg and c in s.pole_prev: j,e=ik(sh,t,s.arm,s.arm,s.pole_prev[c]*.70+pol()*.30)
            s.pole_new[c]=pol(); du=J['lowerarm01.'+c]-J['upperarm01.'+c]; dl=J['wrist.'+c]-J['lowerarm01.'+c]; Gu=align(Rc@du,j-sh)@Rc; Gl=align(Gu@dl,e-j)@Gu; fd=nz(e-j)
            d=nz(lerp(fd,nz(np.array(tg.get('dir',fd),float)),tg.get('dw',1.0 if 'dir' in tg else 0))); pn=np.array(tg.get('palm',V(-sx,0,0)),float); pn=pn-d*(pn@d); pn=nz(pn); Gh=s.frame(d,pn,sx)@s.hr[c][2].T
            q=np.array((Gl.T@Gh)); ax=nz(Gl.T@fd); rq=Matrix(q.tolist()).to_quaternion(); v=np.array(rq.to_matrix())@ax; tws=np.array(rq.to_matrix()); tq=2*math.atan2(np.dot(np.array(rq[1:]),ax),rq.w); tq=(tq+math.pi)%(2*math.pi)-math.pi
            O['upperarm01.'+c]=Gu; O['upperarm02.'+c]=Gu; O['lowerarm01.'+c]=Gl@R3(ax,tq*.30); O['lowerarm02.'+c]=Gl@R3(ax,tq*.72); O['wrist.'+c]=Gh; PO['upperarm01.'+c]=sh; PO['lowerarm01.'+c]=j; PO['lowerarm02.'+c]=j+Gl@(J['lowerarm02.'+c]-J['lowerarm01.'+c]); PO['wrist.'+c]=e
            s.fingers(O,c,sx,Gh,handpose(tg,br)); s.hands_.append((j,e))
        for sx,c,key in((-1,'R','fr'),(1,'L','fl')):
            f=p.get(key) or dict(p=V(sx*s.hipw,0,0)); fp=np.array(f['p'],float)+V(0,0,s.ank); t=(Mi@np.r_[(fp if f.get('world') else (m4(R0,root)@np.r_[fp,1])[:3]),1])[:3]; hj=J['upperleg01.'+c]; j,e=ik(hj,t,s.leg,s.leg,f.get('hint',V(sx*.10,-1,.1)))
            Gu=align(J['lowerleg01.'+c]-J['upperleg01.'+c],j-hj); Gl=align(Gu@(J['foot.'+c]-J['lowerleg01.'+c]),e-j)@Gu; Gf=rot(f.get('yaw',0),f.get('pitch',0)); O['upperleg01.'+c]=O['upperleg02.'+c]=Gu; O['lowerleg01.'+c]=O['lowerleg02.'+c]=Gl; O['foot.'+c]=Gf; PO['upperleg01.'+c]=hj; PO['lowerleg01.'+c]=j; PO['foot.'+c]=e
            for i in range(1,6): O[f'toe{i}-1.{c}']=rot(f.get('yaw',0),max(f.get('pitch',0),-.12))
        for b in order():
            if b!='root' and b not in sp_: fk(b)
        # the staging frame of the head: skull centre
        hc=nb+Rch@V(0,-.006,s.neck*.45)+Rh@V(0,-.012,s.neck*.55+s.cz-s.down); X['head']=hc+Rh@(J['head']-s.hc)
        for b in order():
            if b in s.hd and b!='head': fk(b)
        base_=(X['spine01']+Rch@(J['neck01']-J['spine01'])); top=X['head']
        for b,k in(('neck02',.33),('neck03',.66)): a=J['neck01']; fr=(J[b][2]-a[2])/(J['head'][2]-a[2]); X[b]=lerp(X[b],lerp(base_,top,fr),.8)
        s.H=M@m4(Rh,hc); s.headpos=s.H[:3,3]; s.G_,s.X_=G,X
        y=s.v0[:13380][np.abs(s.v0[:13380,2]-s.torso*.72)<.02]; s.chest=(M@np.r_[X['spine02']+Rch@(V(0,y[:,1].min()-.012*s.S,s.torso*.70)-J['spine02']),1])[:3]
        return M
    def fingers(s,O,c,sx,Gh,h):
        d,pn,_=s.hr[c]; mid=s.J['finger3-1.'+c]
        for i,n in enumerate((2,3,4,5)):
            b=[f'finger{n}-{k}.{c}' for k in(1,2,3)]; fd=nz(s.J[b[1]]-s.J[b[0]]); ax=nz(np.cross(fd,pn)); cu=max(-.15,h[i]-.24); sp=(1-h[4]*1.25)*.6; out=nz(s.J[b[0]]-mid) if n!=3 else 0*pn; sd=np.sign(np.cross(fd,out if n!=3 else pn)@pn) if n!=3 else 0; amt={2:.14,3:0,4:.12,5:.26}[n]
            G=Gh@R3(ax,cu*.95)@R3(pn,-sd*amt*sp); O[b[0]]=G; O[b[1]]=O[b[0]]@R3(ax,cu*1.05); O[b[2]]=O[b[1]]@R3(ax,cu*.75)
        b=[f'finger1-{k}.{c}' for k in(1,2,3)]; fd=nz(s.J[b[2]]-s.J[b[0]]); k=h[5]; to=nz(mid-s.J[b[0]]+pn*.02*s.S); ax=nz(np.cross(fd,to)); a2=nz(np.cross(fd,pn)); O[b[0]]=Gh@R3(ax,.30*k)@R3(a2,.38*k); O[b[1]]=O[b[0]]@R3(ax,.42*k); O[b[2]]=O[b[1]]@R3(ax,.50*k)
    def skin(s,v,idx=None):
        """linear blend of rest vertices v (all 19158) into the local frame"""
        o=np.zeros_like(v)
        for b,(i,w) in s.bi.items(): o[i]+=w*((v[i]-s.J[b])@s.G_[b].T+s.X_[b])
        return o/s.ws
    def facev(s,f):
        o=float(np.clip(f.get('open',0),0,1.1)); sm=f.get('smile',.5); wd=f.get('wide',0); bl=float(np.clip(f.get('blink',0),0,1)); br=f.get('brow',.2); ba=f.get('browang',0); sq=f.get('squint',0); lid=f.get('lid',0)
        low=0 
        W=dict(open=.50*o*(1-.25*max(sm,0)),smile=1.08*max(sm,0)*(1-.25*o),wide=.42*wd*o,round=.75*o*(1-wd)*ss(.95,.25,sm)*(f.get('rnd') is None)+.5*f.get('rnd',0),part=.55*o*max(sm,0)+.10*ss(.85,1.,sm)*(1-o),ck=.35*ss(.45,1,sm),bu=.95*max(br,0),bi=.9*max(ba,0),bd=.9*max(-ba,0)+.7*max(-br,0),nz=.2*max(sm,0),op=(.25 if s.who=='mom' else .1)*(1-bl)+.35*max(lid,0)+.30*ss(.7,1.2,br)*(1-bl),sl=0)
        # eyes: smile lifts the lower lid a little; blink closes with the lid sliding over the ball
        q=float(np.clip(.10*ss(.5,1,sm)+.8*sq+f.get('sleepy',0)*.6,0,.6)); gp=f.get('_gp',0); W['op']+=1.6*max(gp,0)*(1-bl); W['cl']=W['cr']=max(bl*1.02,q*.55,.75*max(-gp-.05,0))
        d=np.zeros((len(s.v0),3),np.float32)
        for k,w in W.items():
            if abs(w)>1e-3: d+=s.r['D'][k]*np.float32(w)
        v=s.v0+d; c=W['cl']
        if c>.02 or 1:   # keep the lids sliding on the eyeball instead of cutting through it
            for e_ in 'lr':
                e,r=s.HH.eyeball(e_); q_=(v[:13380]-e)/r; l=np.sqrt((q_**2).sum(1)); m=(l<1.035)&(q_[:,1]<.25)&(l>.3); v[:13380][m]=(e+q_*(1.035/np.maximum(l,1e-6))[:,None]*r)[m]
        return v,d
    def update(s,p):
        if s.live: s.p=s.live(s,p); s.solve(s.p); return
        s.p=p; s.solve(p); s.commit(); s.dress_up()
    live=None; pole_prev={}; pole_new={}
    def dress_up(s): pass
    def gazelid(s,f):
        gz=f.get('gaze'); e=(s.HH.eyec('l')+s.HH.eyec('r'))/2-s.hc; q=(np.linalg.inv(s.H)@np.r_[gz,1])[:3]-e if gz is not None else V(0,-1,f.get('gz',0)); f['_gp']=float(np.clip(math.atan2(q[2],math.hypot(q[0],q[1])),-.30,.15))
    def commit(s):
        M=s.M; p=s.p; f=dict(p.get('face',{})); s.gazelid(f); v,d=s.facev(f); s.vf=v
        s.vl=s.skin(v); br=p.get('breath',0); y=s.v0[:,2]; s.vl[:13380]+=0
        setv(s.body,s.vl[s.bu]); setm(s.body,M); 
        for o,u in s.teeth: setv(o,s.vl[u]); setm(o,M)
        for q in s.balls: setm(q,s.H)
        gz=f.get('gaze'); Hi=np.linalg.inv(s.H); G=[]
        for c in 'lr':
            e=s.HH.eyec(c)-s.hc
            if gz is not None: q=(Hi@np.r_[gz,1])[:3]-e; G.append([math.atan2(q[0],max(-q[1],.05)),math.atan2(q[2],math.hypot(q[0],q[1]))])
            else: G.append([f.get('gx',0),f.get('gz',0)])
        m=(G[0][0]+G[1][0])/2; dv=np.clip((G[0][0]-G[1][0])/2,-.12,.02); up=(G[0][1]+G[1][1])/2; t=p.get('t',0); m+=.018*math.sin(int(t*1.7)*12.9); up+=.012*math.sin(int(t*1.7)*7.7)
        for i,mt in enumerate(s.eyem):
            a=np.clip(m+(dv if i==0 else -dv),-.46,.46); b=np.clip(up,-.30,.15); n=mt.node_tree.nodes['gaze']; n.inputs[0].default_value=math.tan(a)*1.05; n.inputs[1].default_value=-1; n.inputs[2].default_value=math.tan(b)*1.05
        setm(s.brow,s.H); setm(s.lash,s.H); setm(s.hair,s.H)
        i,w=s.bb; off=(d[i]*w[...,None]).sum(1); off=s.brfit@off; P=s.cP[2].reshape(-1,s.k[2],3)+off[:,None]; s.setc(s.brow,P)
        i,w=s.lb; dl=v[i]-s.v0[i]; off=(dl*w[...,None]).sum(1); P=s.cP[1].reshape(-1,s.k[1],3); r=P[:,:1]; bl=max(f.get('blink',0),0); L=P-r; upm=(L[:,-1:,2:]>0); r=r+off[:,None]; off=off*0
        for e_ in 'lr':
            e,rr=s.HH.eyeball(e_); q_=(r+s.hc-e)/rr; l_=np.linalg.norm(q_,axis=-1,keepdims=True); r=np.where(l_<1.6,np.where(l_<1.075,e+q_*1.075/np.maximum(l_,1e-6)*rr-s.hc,r),r)
        b_=min(bl,1); L=np.where(s.lup[:,None,None],L*np.array([1,1,1-1.7*b_])*(1-.15*b_),L*(1-.75*b_)); s.setc(s.lash,(r+L+off[:,None]).astype(np.float32))
        s.hairpose()
        if s.cloth: s.cloth.update(s)
    def hairpose(s):
        """whole head of hair swings with the head (wind = local acceleration), and gives way under a palm"""
        P=s.cP[0]; k=s.k[0]
        if not hasattr(s,'ht'): r=np.linalg.norm(P*V(1,1,1).astype(np.float32),axis=1); s.ht=np.tile(np.linspace(0,1,k,dtype=np.float32)**1.6,len(P)//k)[:,None]*(1 if s.who=='boy' else .0)
        w=np.asarray(s.wind,np.float32); Q=P
        if np.abs(w).max()>1e-5: Q=P+s.ht*w
        if s.press_ is not None:
            c,n,r,dp=s.press_; Hi=np.linalg.inv(s.H); c=(Hi@np.r_[c,1])[:3].astype(np.float32); n=(Hi[:3,:3]@n).astype(np.float32); d=Q-c; h=d@n; w=np.exp(-np.maximum((d*d).sum(-1)-h*h,0)/(r*r))*(h>-.09); Q=Q-(np.maximum(h+dp,0)*w)[...,None]*n
        s.setc(s.hair,Q)
    def press(s,c=None,n=None,r=.075,depth=.006):
        s.press_=None if c is None else (c,n,r,depth)
        if c is not None and not s.live: s.hairpose()
def H_top(s,P):
    d=np.array([s.B.find_nearest(Vector(q))[3] or 9 for q in P[::3]]); m=np.zeros(len(P),bool); m[::3]=d<.004*s.S; return m
def H_eyed(H,p):
    d=np.full(len(p),9.)
    for c in 'lr': e,r=H.eyeball(c); d=np.minimum(d,np.sqrt((((p-e)/r)**2).sum(1)))
    return d
import people
def handpose(d,breath=0):
    q=d.get('pose'); return np.array(q)+V(.03,.045,.05,.06,.03,.02)*breath if q is not None and len(q)==6 and not isinstance(q[0],str) else people.handpose(d,breath)
