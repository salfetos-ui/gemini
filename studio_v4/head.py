import sys; sys.path.insert(0,'/home/user/gemini/studio_v4'); from clay import *; from look import *; import json,gzip
from mathutils.bvhtree import BVHTree
from mathutils import Vector
def lipw():
    u=json.load(gzip.open(D+'uv_layers/lips_solid.json.gz')); w=np.zeros(19158); c=np.zeros(19158); F=base()[2]
    ids={int(k) for k in u}
    for i,f in enumerate(F[:13378]):
        for j in f: c[j]+=1; w[j]+=i in ids
    return w/np.maximum(c,1)
def bvh(H):
    F=[f for f,g in zip(base()[2],base()[4]) if g=='body']; return BVHTree.FromPolygons(H.v[:13380].tolist(),F)
def near(B,p): q,n,_,_=B.find_nearest(Vector(p)); return np.array(q),np.array(n)
def lidline(H,c,up):
    e,r=H.eyeball(c); i=H.G[f'helper-{c}-eyelashes-{2 if up else 1}']; q=(H.v[i]-e)/r; l=np.sqrt((q**2).sum(1)); k=np.where(l<np.quantile(l,.38))[0]; k=k[np.argsort(q[k,0])]; return H.v[i][k],e,r
def lashes(H,m,L=.011,boost=1.):
    P=[];R=[]; rg=np.random.default_rng(1)
    for c in 'lr':
        o=1 if c=='l' else -1
        for up in(1,0):
            p,e,r=lidline(H,c,up); x=(p[:,0]-e[0])*o; k=np.argsort(x); p=p[k]; x=x[k]; n=130 if up else 50
            for u in np.linspace(.04,.99,n):
                xx=lerp_(x.min(),x.max(),u); a=V(*[np.interp(xx,x,p[:,j]) for j in range(3)]); q=(a-e)/r; a=e+q/np.linalg.norm(q)*1.045*r
                ln=L*boost*((.45+.75*u) if up else .38*(.4+u*.8))*rg.uniform(.85,1.1); d=nz(V(o*(-.25+1.15*u),-1.0,.35 if up else -.55)); up_=V(o*.25*u,0,1.0 if up else -.35); t=np.linspace(0,1,7)[:,None]; P.append(a+d*ln*t+up_*ln*.75*t**2); R.append(np.linspace(1,.12,7)*(.00030 if up else .00014))
    return curves('lash',np.array(P),np.array(R),m)
def lerp_(a,b,u): return a+(b-a)*u
def nz(v): v=np.asarray(v,float); return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
def brows(H,B,m,h=.026,w=(.55,1.12),th=.0052,arch=.006,n=1100):
    P=[];R=[]; rg=np.random.default_rng(3)
    for c in 'lr':
        o=1 if c=='l' else -1; e,r=H.eyeball(c)
        for i in range(n):
            u=rg.random(); x=e[0]+o*r[0]*lerp_(-w[0]*1.35,w[1],u); s=th*(1-.60*u)*(.55+.45*ss(0,.12,u)); z=e[2]+h+arch*np.sin(np.pi*u*.9)-.007*u**3+np.clip(rg.normal(),-1.8,1.8)*s*.42; y0=e[1]-r[1]*1.6
            hh_=B.ray_cast(Vector((x,-1.,z)),Vector((0,1,0))); q=np.array(hh_[0]); nr=nz(np.array(hh_[1])); nr=nr if nr[1]<0 else -nr; d=nz(V(o,0,.50*(1-u)**2-.50*u)); d=nz(d-nr*(d@nr)); L=.0095*rg.uniform(.7,1.15)*(1-.25*u); t=np.linspace(0,1,6)[:,None]
            pts=q+nr*.0004+d*L*t+nr*.0016*np.sin(np.pi*t*.8)+V(o,0,-.5)*L*.25*t**2; P.append(pts); R.append(np.linspace(1,.2,6)*.00016)
    return curves('brow',np.array(P),np.array(R),m)
def math_sin(u): return np.sin(np.pi*min(1,u*1.15)*.9)
def frames(T):
    a=np.cross(T,V(0,0,1)); a=nz(np.where(np.linalg.norm(a,axis=-1,keepdims=True)<1e-3,V(1,0,0),a)); return a,np.cross(T,a)
def scalp(H,B,n,line,seed=0):
    """points on the skull above a hairline function line(angle)->height fraction"""
    rg=np.random.default_rng(seed); hv=H.v[:13380][H.headw()[:13380]>.95]; e=(H.eyec('l')+H.eyec('r'))/2; top=hv[:,2].max(); bk=hv[:,1].max(); c=V(0,(e[1]+bk)/2+.01,e[2]+(top-e[2])*.25); P=[];Nn=[];A=[]
    for d in nz(rg.normal(size=(6000,3))):
        h_=B.ray_cast(Vector(c+d*.6),Vector(-d))
        if h_[0] is None: continue
        q=np.array(h_[0]); a=np.degrees(np.arctan2(abs(q[0]-c[0]),-(q[1]-c[1]))); f=(q[2]-e[2])/(top-e[2])
        if f>line(a): P.append(q); Nn.append(np.array(h_[1])); A.append(a)
    P=np.array(P); Nn=np.array(Nn); A=np.array(A); k=[0]; d=((P-P[0])**2).sum(1)   # farthest-point sampling
    for _ in range(min(n,len(P))-1): j=int(d.argmax()); k.append(j); d=np.minimum(d,((P-P[j])**2).sum(1))
    return P[k],Nn[k],A[k],c,e,top
def curls(H,B,m,n=340,k=80,L=.082,seed=2,sc=1.):
    """tousled curls: every lock is a springy guide, strands gather round it and part at the tips"""
    line=lambda a: np.interp(a,[0,30,55,75,95,120,180],[.53,.52,.42,.18,-.02,-.45,-.68])
    P,Nn,A,c,e,top=scalp(H,B,n,line,seed); rg=np.random.default_rng(seed); L=L*sc; q=22; t=np.linspace(0,1,q); S_=[];R=[]
    for p,nr,a in zip(P,Nn,A):
        fr=np.clip(1-a/60,0,1); out=nz(nr*V(1,1,.75)+V(0,0,.35)+rg.normal(size=3)*.22); fall=nz(V(np.sign(p[0]-c[0]+.0001*rg.normal())*.35*(1-fr)+rg.normal()*.45,-.70*fr+.25*(1-fr),-.85-.35*fr)); l=L*rg.uniform(.75,1.25)*(1+.15*fr)
        T=out[None]*(1-t[:,None])**1.3+fall[None]*(t[:,None]**1.1)*1.05; G=p+np.cumsum(T,0)*l/q; TT=nz(np.gradient(G,axis=0)); X,Y=frames(TT)
        w=rg.uniform(1.1,1.9)*2*np.pi*rg.choice([-1,1]); ph=rg.uniform(0,6.28); am=.0125*sc*rg.uniform(.7,1.3)*ss(.05,.55,t)
        G=G+(X*np.cos(w*t+ph)[:,None]+Y*np.sin(w*t+ph)[:,None])*am[:,None]
        for j in range(q):  # stay above the skull
            z,nn=near(B,G[j]); dd=(G[j]-z)@nn; mn=(.004+.012*t[j])*sc
            if dd<mn: G[j]+=nn*(mn-dd)
        cw=.0125*sc*rg.uniform(.8,1.2); o=rg.normal(size=(k,2)); o=o/np.linalg.norm(o,axis=1,keepdims=True)*np.sqrt(rg.random((k,1))); pr=(.75+.55*np.sin(np.pi*np.minimum(1,t*1.1)))*(1-.72*t**2.2); tw=rg.uniform(-2,2)*t
        ca,sa=np.cos(tw),np.sin(tw); ln=1-rg.random(k)**3*.28
        for (x,y),z in zip(o,ln):
            u=t*z; g=np.stack([np.interp(u,t,G[:,i]) for i in range(3)],1); xx=np.stack([np.interp(u,t,X[:,i]) for i in range(3)],1); yy=np.stack([np.interp(u,t,Y[:,i]) for i in range(3)],1)
            S_.append(g+(xx*(x*ca-y*sa)[:,None]+yy*(x*sa+y*ca)[:,None])*(cw*pr)[:,None]+rg.normal(size=3)*.0012*sc*t[:,None]**2); R.append(.00016*sc*(1-.75*t**3))
    return curves('curls',np.array(S_),np.array(R),m)
def updo(H,B,m,n=21000,seed=4,sc=1.):
    """side parting, soft wings over the temples, a loose bun high at the back, wisps round the face"""
    line=lambda a: np.interp(a,[0,30,55,75,95,120,180],[.60,.55,.38,.02,-.26,-.56,-.60])
    P,Nn,A,c,e,top=scalp(H,B,640,line,seed); rg=np.random.default_rng(seed); hv=H.v[:13380][H.headw()[:13380]>.95]; bk=hv[:,1].max(); br=.043*sc; bun=V(.004,bk-.030*sc,top+.010*sc); q=30; t=np.linspace(0,1,q); S_=[];R=[]; per=n//len(P); xp=.022*sc
    for p,nr,a in zip(P,Nn,A):
        s0=p[0]-xp; side=np.sign(s0) or 1; f=ss(105,45,a); kn=bun-V(0,.0,br*.55)+rg.normal(size=3)*br*.22
        # front hair leaves the parting sideways, dips over the temple and only then sweeps back
        w=f*lerp_(.55,1.,ss(0,.05*sc,abs(s0))); c1=p+V(side*.050,-.004,-.004-.016*rg.random())*sc*w; c2=V(side*.088*sc,c[1]+.012*sc,c[2]+.030*sc)*w+(p*.5+kn*.5)*(1-w); tt=t[:,None]; G0=(1-tt)**3*p+3*(1-tt)**2*tt*c1+3*(1-tt)*tt**2*c2+tt**3*kn; G=np.zeros((q,3)); lift=(.0065+.0075*f*rg.uniform(.5,1.2)+.003*rg.random())*sc
        for j,u in enumerate(t):
            z,nn=near(B,G0[j]+nr*.02*sc*(1-u)); G[j]=(z+nn*(.0008*sc+lift*ss(0,.28,u))) if u<.84 else G0[j]
            if u>=.84:
                dd=(G[j]-z)@nn
                if dd<lift: G[j]+=nn*(lift-dd)
        for _ in range(5): G[1:-1]=(G[:-2]+2*G[1:-1]+G[2:])/4
        TT=nz(np.gradient(G,axis=0)); X,Y=frames(TT); cw=.0085*sc; wv=rg.uniform(4,8); wp=rg.uniform(0,6)
        for _ in range(per):
            x,y=rg.normal(size=2)*.55; a0=rg.random()**3*.10; ts=a0+(1-a0)*t; gg=np.stack([np.interp(ts,t,G[:,i_]) for i_ in range(3)],1); S_.append(gg+(X*x+Y*y*.42)*(cw*(1-.45*t))[:,None]+X*(.0022*sc*np.sin(ts*wv+wp+.4*x))[:,None]); R.append(np.full(q,.00015*sc)*(1-.5*t**6))
    for i in range(15000):  # bun: fat coils wound round a ball, a few ends escape
        u0=rg.uniform(0,2*np.pi); co=rg.integers(0,6); s=np.linspace(0,rg.uniform(1.4,2.6),q); th=u0+s; ax=nz(V(np.sin(co*1.05)*.95,-.30+.45*np.cos(co*1.9),.9)); a1=nz(np.cross(ax,V(1,.3,.1))); a2=np.cross(ax,a1); r1=br*(.78+.14*np.sin(co*2.1)); off=ax*br*(.50*np.cos(co*1.7)); al=rg.uniform(0,2*np.pi); rr=np.sqrt(rg.random())*  .0125*sc; tu=(rr*np.cos(al),rr*np.sin(al)); fly=(rg.random()<.05)*rg.uniform(.004,.016)*sc
        S_.append(bun+off+a1*(np.cos(th)*(r1+tu[0]))[:,None]+a2*(np.sin(th)*(r1+tu[0]))[:,None]+ax*(tu[1]+.004*sc*np.sin(th*3+co))[:,None]+nz(np.cos(th[-1])*a1+np.sin(th[-1])*a2)*(fly*t**3)[:,None]); R.append(np.full(q,.00015*sc)*(1-.6*np.linspace(-1,1,q)**8))
    # wisps start deep inside the wings, run with them and only peel off at the temples, in front of the ears
    ear=e[2]-.004*sc; W=[(-1,.040,.80,.078,.030,.085,1.),(-1,.052,.70,.083,.040,.060,.7),(1,.052,.78,.078,.030,.080,1.),(1,.060,.68,.083,.040,.055,.7)]
    for side,x0,h0,xt,yb,fall,k_ in W:
        p,nr=near(B,V(side*x0*sc,e[1]+.020*sc,e[2]+(top-e[2])*h0)); T0=V(side*xt*sc,e[1]+yb*sc,e[2]+.022*sc); G0=[]
        for u in np.linspace(0,1,18): G0.append((1-u)**2*p+2*u*(1-u)*(p*.4+T0*.6+V(side*.016,-.010,.016)*sc)+u*u*T0)
        s=np.linspace(0,1,24)[1:]; d0=nz(G0[-1]-G0[-2]); G0+=[T0+d0*.012*sc*np.sin(min(1,u*2)*np.pi/2)+V(side*.010*np.sin(u*4.4),-.009*np.sin(u*3.4),0)*sc-V(0,0,fall*sc*u) for u in s]; G=np.array(G0); m_=len(G); tw=np.linspace(0,1,m_)
        for j in range(m_):
            z,nn=near(B,G[j]); dd=(G[j]-z)@nn; mn=(.0095*ss(0,.12,tw[j])*(1-.45*ss(.40,.75,tw[j]))+.0008)*sc
            if dd<mn or j<18: G[j]+=nn*(mn-dd)
        for _ in range(8): G[1:-1]=(G[:-2]+2*G[1:-1]+G[2:])/4
        X,Y=frames(nz(np.gradient(G,axis=0)))
        for _ in range(int(150*k_)):
            x,y=rg.normal(size=2)*.5; ln=1-.42*rg.random()**1.6; ts=np.linspace(.02,ln,q); I=lambda A_:np.stack([np.interp(ts,tw,A_[:,i_]) for i_ in range(3)],1); wd=(.0075*(1-ss(.10,.55,ts))+.0021)*(1-.35*ts); S_.append(I(G)+(I(X)*x+I(Y)*y*.5)*(wd*sc)[:,None]+rg.normal(size=3)*.0035*sc*(ts**4)[:,None]); R.append(.00014*sc*(1-.8*t**4))
    for i in rg.choice(np.where((np.abs(P[:,0]-xp)<.016*sc)&(A<100))[0],2600):
        p=P[i]+V(rg.normal()*.006,rg.normal()*.006,0)*sc; side=1 if p[0]>xp else -1; z,nn=near(B,p); d=nz(V(side,.55,-.15)+rg.normal(size=3)*.12); G=np.array([(lambda r_:r_[0]+r_[1]*(.0006+.0085*ss(0,.35,u))*sc)(near(B,z+d*.045*sc*u+nn*.01*sc)) for u in t[::5]]); S_.append(np.stack([np.interp(t,t[::5]/t[::5][-1],G[:,i_]) for i_ in range(3)],1)); R.append(.00013*sc*(1-.8*t**3))
    # fine baby hair softens the hairline
    f_=np.where(A<80)[0]; hl=[i for i in f_ if (P[i][2]-e[2])/(top-e[2])<line(A[i])+.13]
    for i in rg.choice(hl,1500):
        p,nr=P[i]+0,Nn[i]; side=np.sign(p[0]-xp) or 1; z,nn=near(B,p+V(rg.normal()*.007,-.002,-rg.random()*.007)*sc); d=nz(V(side*.8,.35,.10)+rg.normal(size=3)*.22); d=nz(d-nn*(d@nn)); l=rg.uniform(.012,.026)*sc; S_.append(z+d*l*tt+nn*(.0004+.0035*np.sin(np.pi*tt*.7))*sc); R.append(.00009*sc*(1-.8*t**2))
    return curves('updo',np.array(S_),np.array(R),m)
def build(who,x={}):
    H=CAST[who](x); K=LOOK[who]; F=base()[2]; G=base()[4]; g=H.G; B=bvh(H)
    e=(H.eyec('l')+H.eyec('r'))/2; ml=(H.v[g['helper-upper-teeth']].mean(0)+H.v[g['helper-lower-teeth']].mean(0))/2; hh=e[2]-ml[2]; nk=H.joint('neck02')[2]
    body=mesh('skin',H.v,[f for f,k in zip(F,G) if k=='body' and all(H.v[i,2]>nk-.02 and abs(H.v[i,0])<.13 for i in f)],None or skinmat(K['skin'],K['lip'],K['blush'],K['freck']),2)
    used=sorted({i for f,k in zip(F,G) if k=='body' and all(H.v[i,2]>nk-.02 and abs(H.v[i,0])<.13 for i in f) for i in f}); p=H.v[used]
    def blob(c,r): return np.exp(-(((p-c)/r)**2).sum(1))
    fy=p[:,1].min(); bl=0; fr=0
    for o in(1,-1):
        ck=V(o*H.eyec('l')[0]*1.22,fy+.03,e[2]-hh*.60); bl=bl+.75*blob(ck,V(.030,.05,.019)); fr=fr+.8*blob(ck+V(-o*.012,0,.006),V(.026,.05,.012)); ec=V(o*np.ptp(p[:,0])/2*.98,.0,e[2]-.01); bl=bl+.55*blob(ec,V(.012,.03,.03))
    no=V(0,fy,e[2]-hh*.50); bl=bl+.55*blob(no,V(.014,.018,.011)); fr=fr+.7*blob(no,V(.02,.03,.012))
    attr(body.data,'blush',np.clip(bl,0,.9)); attr(body.data,'freck',np.clip(fr,0,1)); attr(body.data,'lip',ss(.45,1,lipw()[used])*.62)
    _,er=H.eyeball('l'); em=eyemat(K['iris'],K['rim'],K['glow'],asp=(1,er[1]/er[0],er[2]/er[0])); print('eye r',er)
    for c in 'lr': ball(H,c,em)
    mesh('teeth',H.v,[f for f,k in zip(F,G) if 'teeth' in k],mat('teeth',(.9,.86,.8),.2,.2)); mesh('tongue',H.v,[f for f,k in zip(F,G) if 'tongue' in k],mat('tongue',(.6,.2,.2),.35,.3))
    lashes(H,hairmat((.012,.006,.004)),L=.0065 if who=='boy' else .0105)
    brows(H,B,hairmat(K['brow']),h=(H.eyeball('l')[1][2]*1.18),th=.0060 if who=='boy' else .0040)
    (curls if who=='boy' else updo)(H,B,hairmat(K['hair']))
    return H,B,em
if __name__=='__main__':
    who=sys.argv[1]; x=eval(sys.argv[2]) if len(sys.argv)>2 else {}; tag=sys.argv[3] if len(sys.argv)>3 else ''
    sc,c=scene(560,560,32); H,B,em=build(who,x); h=(H.eyec('l')+H.eyec('r'))/2; s=np.ptp(H.v[:13380][H.headw()[:13380]>.9][:,2]); em.node_tree.nodes['gaze'].inputs[0].default_value=0
    for n,p in(('f',V(0,-5*s,0)),('q',V(-2.9*s,-4.0*s,.3*s))):
        look(c,h+p*.8+V(0,0,-.0*s),h+V(0,.0,.02*s),105); sc.render.filepath=f'{S}gz/head_{who}{tag}_{n}.png'; bpy.ops.render.render(write_still=True)
