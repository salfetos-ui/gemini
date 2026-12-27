"""Clothes: garments cut from the body suit of the base mesh, simulated with position based dynamics (numba)."""
from actor import *
import numba as nb
@nb.njit(cache=True,fastmath=True)
def sim(x,v,b0,b1,n1,t0,t1,att,tet,eps,E,L,comp,caps0,caps1,crad,dt,sub,it,damp,grav):
    h=dt/sub; N=len(x); p=x.copy()
    for s in range(sub):
        a=(s+1)/sub
        for i in range(N):
            for k in range(3): p[i,k]=x[i,k]; v[i,k]*=damp
            v[i,2]-=grav*h
            for k in range(3): x[i,k]+=v[i,k]*h
        for _ in range(it):
            for e in range(len(E)):
                i,j=E[e,0],E[e,1]; dx=x[j,0]-x[i,0]; dy=x[j,1]-x[i,1]; dz=x[j,2]-x[i,2]; l=math.sqrt(dx*dx+dy*dy+dz*dz)+1e-9; wi=1-att[i]; wj=1-att[j]; w=wi+wj
                if w<1e-6: continue
                c=(l-L[e])/l*comp[e]
                if comp[e]<.2 and l>L[e]: continue
                x[i,0]+=dx*c*wi/w; x[i,1]+=dy*c*wi/w; x[i,2]+=dz*c*wi/w; x[j,0]-=dx*c*wj/w; x[j,1]-=dy*c*wj/w; x[j,2]-=dz*c*wj/w
            for i in range(N):
                d=0.; q=0.; tx=[0.,0.,0.]
                for k in range(3):
                    b=b0[i,k]+(b1[i,k]-b0[i,k])*a; d+=(x[i,k]-b)*n1[i,k]
                if d<eps[i] and d>-.12:
                    for k in range(3): x[i,k]+=(eps[i]-d)*n1[i,k]
                for k in range(3):
                    tx[k]=t0[i,k]+(t1[i,k]-t0[i,k])*a; q+=(x[i,k]-tx[k])**2
                q=math.sqrt(q)
                if x[i,2]<.006 and att[i]==0: x[i,2]=.006; x[i,0]=p[i,0]; x[i,1]=p[i,1]
                if att[i]>0:
                    for k in range(3): x[i,k]+=(tx[k]-x[i,k])*att[i]
                elif q>tet[i]:
                    f=(q-tet[i])/q*.6
                    for k in range(3): x[i,k]+=(tx[k]-x[i,k])*f
                if len(crad)>0 and tet[i]>.05:
                    for c in range(len(crad)):
                        ax=0.; bb=0.; A=[0.,0.,0.]; D=[0.,0.,0.]
                        for k in range(3):
                            A[k]=caps0[c,0,k]+(caps1[c,0,k]-caps0[c,0,k])*a; B=caps0[c,1,k]+(caps1[c,1,k]-caps0[c,1,k])*a; D[k]=B-A[k]; ax+=D[k]*(x[i,k]-A[k]); bb+=D[k]*D[k]
                        u=min(1.,max(0.,ax/bb)); r=0.; W=[0.,0.,0.]
                        for k in range(3): W[k]=x[i,k]-A[k]-D[k]*u; r+=W[k]*W[k]
                        r=math.sqrt(r)+1e-9; R=crad[c,0]+(crad[c,1]-crad[c,0])*u
                        if r<R:
                            for k in range(3): x[i,k]+=W[k]/r*(R-r)
        for i in range(N):
            for k in range(3): v[i,k]=(x[i,k]-p[i,k])/h
    return x,v
def topo(F):
    E=set(); 
    for f in F:
        for a,b in zip(f,f[1:]+f[:1]): E.add((min(a,b),max(a,b)))
    D=[(f[0],f[2]) for f in F if len(f)==4]+[(f[1],f[3]) for f in F if len(f)==4]
    nb_={}
    for a,b in E: nb_.setdefault(a,set()).add(b); nb_.setdefault(b,set()).add(a)
    B=set()
    for a,s in nb_.items():
        s=list(s)
        for i in range(len(s)):
            for j in range(i+1,len(s)):
                if s[j] not in nb_[s[i]] and len(nb_[s[i]]&nb_[s[j]])==1: B.add((min(s[i],s[j]),max(s[i],s[j])))
    return list(E),D,list(B)
def loops(F):
    c={}
    for f in F:
        for a,b in zip(f,f[1:]+f[:1]): c[(a,b)]=1
    nx={b:a for a,b in c if (b,a) not in c}; out=[]
    while nx:
        s=next(iter(nx)); l=[s]; x=nx.pop(s)
        while x!=s and x in nx: l.append(x); x=nx.pop(x)
        if len(l)>7: out.append(l)
    return out
def normals(v,F4):
    a,b,c,d=(v[F4[:,k]] for k in range(4)); n=np.cross(c-a,d-b); o=np.zeros_like(v)
    for k in range(4): 
        for q in range(3): o[:,q]+=np.bincount(F4[:,k],n[:,q],len(v))
    return nz(o)
def fabric(name,col,kind,ro=.9,sheen=.4):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; L=nt.links.new; p=nt.nodes['Principled BSDF']; M=lambda op,*a: lk._m(nt,op,*a); at=nt.nodes.new('ShaderNodeAttribute'); at.attribute_name='uvw'; sx=nt.nodes.new('ShaderNodeSeparateXYZ'); L(at.outputs[1],sx.inputs[0]); u,v=sx.outputs[0],sx.outputs[1]
    no=nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=60; no.inputs['Detail'].default_value=4; L(at.outputs[1],no.inputs[0])
    if kind=='knit': h=M('ADD',M('MULTIPLY',M('ABSOLUTE',M('SINE',M('MULTIPLY',u,520.))),M('ABSOLUTE',M('SINE',M('MULTIPLY',v,430.)))),M('MULTIPLY',no.outputs[0],.5)); st,di=.55,.0022
    elif kind=='jean': h=M('ADD',M('MULTIPLY',M('SINE',M('ADD',M('MULTIPLY',u,2300.),M('MULTIPLY',v,2300.))),.35),no.outputs[0]); st,di=.25,.0012
    else: h=M('ADD',M('MULTIPLY',M('MULTIPLY',M('SINE',M('MULTIPLY',u,2600.)),M('SINE',M('MULTIPLY',v,2600.))),.5),no.outputs[0]); st,di=.18,.0010
    b=nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value=st; b.inputs['Distance'].default_value=di; L(h,b.inputs['Height']); L(b.outputs[0],p.inputs['Normal'])
    mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.inputs[6].default_value=(*[c*.78 for c in col],1); mx.inputs[7].default_value=(*[min(1,c*1.10) for c in col],1)
    n2=nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=9 if kind=='jean' else 240; L(at.outputs[1],n2.inputs[0]); r=nt.nodes.new('ShaderNodeMapRange'); r.inputs[1].default_value=.3; r.inputs[2].default_value=.7; L(n2.outputs[0],r.inputs[0]); L(r.outputs[0],mx.inputs[0]); L(mx.outputs[2],p.inputs['Base Color'])
    p.inputs['Roughness'].default_value=ro; p.inputs['Sheen Weight'].default_value=sheen; p.inputs['Sheen Roughness'].default_value=.45; p.inputs['Specular IOR Level'].default_value=.25; return m
from lib import tubev,gridfaces
class Piece:
    def __init__(s,A,name,faces,m,off,att,tet,ease=1.03,gravity=1.,thick=.0025,rib=None,ribm=None,sub=1,legs=False,hem=None):
        """faces: quads of the base mesh; one midpoint subdivision gives the cloth its resolution"""
        s.A=A; s.name=name; u=sorted({i for f in faces for i in f}); mp={a:b for b,a in enumerate(u)}; s.u=np.array(u); F=[[mp[i] for i in f] for f in faces]; n=len(u); rows=[[(i,1.)] for i in range(n)]
        for _ in range(sub):
            em={}; F2=[]; 
            def mid(a,b):
                k=(min(a,b),max(a,b))
                if k not in em: em[k]=len(rows); rows.append([(i,w/2) for i,w in rows[a]]+[(i,w/2) for i,w in rows[b]])
                return em[k]
            for f in F:
                c=len(rows); rows.append([(i,w/len(f)) for a in f for i,w in rows[a]]); e=[mid(f[i],f[(i+1)%len(f)]) for i in range(len(f))]
                for i in range(len(f)): F2.append([f[i],e[i],c,e[i-1]])
            F=F2
        s.F=F; s.add=np.zeros((len(rows),3)); s.lo=[]
        W0=np.zeros((len(rows),n)) if hem else None
        if hem:   # straight hem: the lowest boundary is levelled and carried down by a few rows
            z0,dz,nr,fl=hem
            for k,r in enumerate(rows):
                for i,w in r: W0[k,i]+=w
            Q=W0@A.v0[s.u]; ls=[l for l in loops(F) if np.abs(Q[l][:,0].mean())<.03*A.S]; l=min(ls,key=lambda l:Q[l][:,2].mean()); c0=Q[l].mean(0); prev=l
            nbr=[set() for _ in rows]
            for f in F:
                for a_,b_ in zip(f,f[1:]+f[:1]): nbr[a_].add(b_); nbr[b_].add(a_)
            X=Q.copy(); X[l,2]=z0; fr=[k for k in range(len(rows)) if k not in set(l) and Q[k,2]<z0+.075*A.S and abs(Q[k,0])<.13*A.S]
            for _ in range(150):
                Y=X.copy()
                for k in fr: Y[k]=np.mean(X[list(nbr[k])],0)
                X=Y
            X[:,:2]=Q[:,:2]+(X[:,:2]-Q[:,:2])*.5; X[l,:2]=Q[l,:2]; add=[X[k]-Q[k] for k in range(len(rows))]
            for j in range(1,nr+1):
                cur=[]
                for i in l: rows.append(rows[i]); o=nz((Q[i]-c0)*V(1,1,0)); add.append(add[i]+V(0,0,-dz*j)+o*fl*j); cur.append(len(rows)-1)
                for a in range(len(l)): b=(a+1)%len(l); F.append([prev[a],prev[b],cur[b],cur[a]])
                prev=cur
            s.add=np.array(add)
        s.F4=np.array(F); from scipy.sparse import csr_matrix
        s.W=csr_matrix((np.array([w for r in rows for _,w in r]),(np.array([k for k,r in enumerate(rows) for _ in r]),np.array([i for r in rows for i,_ in r]))),shape=(len(rows),n)); s.lo=[l for l in loops(F)]; s.setup(A,s.level(s.W@A.v0[s.u]+s.add),m,off,att,tet,ease,gravity,thick,rib,ribm,legs)
    def setup(s,A,base_,m,off,att,tet,ease,gravity,thick,rib,ribm,legs):
        N=len(base_); s.b0=base_; n=normals(base_,s.F4); s.off=np.broadcast_to(off(base_) if callable(off) else off,N).astype(float); s.att=np.clip(np.broadcast_to(att(base_) if callable(att) else att,N),0,1).astype(float); s.tet=np.broadcast_to(tet(base_) if callable(tet) else tet,N).astype(float); s.eps=np.minimum(s.off*.35,.004*A.S)+.0012; s.eps=np.where((s.name=='sweater')&(base_[:,2]<.085)&(np.abs(base_[:,0])<.14),.0125,s.eps); s.grav=9.8*gravity; s.legs=legs
        r=base_+n*s.off[:,None]; E,D,B=topo(s.F); s.E=np.array(E+D+B,np.int64); s.L=np.linalg.norm(r[s.E[:,0]]-r[s.E[:,1]],axis=1)*ease; s.comp=np.r_[np.full(len(E),1.),np.full(len(D),.45),np.full(len(B),.10 if A.who=='boy' else .07)]
        s.o=lk.mesh(A.who+s.name,r,s.F,m,0); q=s.o.modifiers.new('s','SUBSURF'); q.levels=q.render_levels=1
        if thick: q=s.o.modifiers.new('t','SOLIDIFY'); q.thickness=thick; q.offset=-1
        lk.attr(s.o.data,'uvw',s.uvw(A,r),'FLOAT_VECTOR'); s.objs=[s.o]; s.ribs=[]
        if rib:
            for l in loops(s.F):
                c=r[l].mean(0); w=rib(c) if callable(rib) else rib
                if not w: continue
                o=lk.mesh(A.who+s.name+'rib',np.zeros((len(l)*10,3)),[[i*10+j,i*10+(j+1)%10,((i+1)%len(l))*10+(j+1)%10,((i+1)%len(l))*10+j] for i in range(len(l)) for j in range(10)],ribm or m,1); a=np.repeat(np.arange(len(l)),10); lk.attr(o.data,'uvw',np.stack([a*.004,np.tile(np.arange(10),len(l))*.004,0*a],1),'FLOAT_VECTOR'); s.ribs.append((o,l,w)); s.objs.append(o)
        A.parts+=s.objs; s.x=None; s.nr=n
    def level(s,b):
        for l in s.lo:
            q=b[l]
            for _ in range(14): q=q*.5+(np.roll(q,1,0)+np.roll(q,-1,0))*.25
            b[l]=q
        return b
    def uvw(s,A,r):
        ang=np.arctan2(r[:,0],-r[:,1]); u=ang*np.ptp(r[:,0])*.25; v=r[:,2].copy()
        for c,o in(('L',1),('R',-1)):
            a=A.J['upperarm01.'+c]; d=nz(A.J['wrist.'+c]-a); q=r-a; t=q@d; m=(r[:,0]*o>a[0]*o+.01*A.S)&(r[:,2]>.05); e1=nz(np.cross(d,V(0,1,0))); e2=np.cross(d,e1); an=np.arctan2(q@e1,q@e2); u[m]=(an*.04*A.S)[m]; v[m]=t[m]
            if s.name=='jeans': a=A.J['upperleg01.'+c]; q=r-a; m=(r[:,0]*o>0)&(r[:,2]<-.03); u[m]=(np.arctan2(q[:,0],-q[:,1])*.06*A.S)[m]
        return np.stack([u,v,0*u],1)
    def targets(s):
        A=s.A; M=A.M; b=s.level(s.W@A.vl[s.u]+s.add); return s.world(b)
    def world(s,b):
        M=s.A.M; b=b@M[:3,:3].T+M[:3,3]; n=normals(b,s.F4); return b,n,b+n*s.off[:,None]
    def step(s,dt,reset=False,settle=0):
        b,n,t=s.targets(); C=s.A.caps() if s.legs else np.zeros((0,2,3)); R=s.A.capr if s.legs else np.zeros((0,2))
        if s.x is None or reset: s.x=t.copy(); s.v=np.zeros_like(t); s.pb,s.pt,s.pc=b,t,C
        for _ in range(settle): s.x,s.v=sim(s.x,s.v*.6,b,b,n,t,t,s.att,s.tet,s.eps,s.E,s.L,s.comp,C,C,R,1/24,6,6,.96,s.grav)
        if dt>0: s.x,s.v=sim(s.x,s.v,s.pb,b,n,s.pt,t,s.att,s.tet,s.eps,s.E,s.L,s.comp,s.pc,C,R,dt,8,6,.985,s.grav)
        s.pb,s.pt,s.pc=b,t,C
    def show(s,x=None):
        x=s.x if x is None else x; s.shown=x; Mi=np.linalg.inv(s.A.M); y=x@Mi[:3,:3].T+Mi[:3,3]; setv(s.o,y); setm(s.o,s.A.M)
        for o,l,w in s.ribs:
            P=y[l]; T=nz(np.roll(P,-1,0)-np.roll(P,1,0)); c=P.mean(0); ax=nz(np.cross(P-c,np.roll(P,-1,0)-c).sum(0)); rad=nz(P-c-((P-c)@ax)[:,None]*ax); th=np.linspace(0,2*np.pi,10,endpoint=False); wr,wh=(w if isinstance(w,tuple) else (w,w)); setv(o,(P[:,None]+rad[:,None]*(np.cos(th)*wr)[None,:,None]+ax*(np.sin(th)*wh)[None,:,None]).reshape(-1,3)); setm(o,s.A.M)
class Wardrobe:
    def __init__(s,P): s.P=P; s.objs=[]; s.sim=True; s.cache=None
    def update(s,A):
        if s.cache is not None: [p.show(x) for p,x in zip(s.P,s.cache)]; return
        for p in s.P: p.step(0,reset=True,settle=14); p.show()
    def advance(s,dt,first=False):
        for p in s.P: p.step(dt,reset=first,settle=20 if first else 0)
def armt(A,v,c):
    a=A.J['upperarm01.'+c]; e=A.J['wrist.'+c]; d=e-a; return ((v-a)@d)/(d@d)
def legt(A,v,c):
    a=A.J['upperleg01.'+c]; e=A.J['foot.'+c]; d=e-a; return ((v-a)@d)/(d@d)
class Boy4(Actor):
    CUT=(.70,.80)
    def __init__(s): super().__init__('boy'); s.dress()
    def cover(s,f,sleeve,leg):
        v=s.v0[f].mean(0); aw=s.armw[f].mean(); lw=s.legw[f].mean(); c='L' if v[0]>0 else 'R'
        if aw>.5: return armt(s,v,c)<sleeve
        if lw>.5 or v[2]<-.06*s.S: return legt(s,v,c)<leg
        return v[2]<s.neckz(v)
    def neckz(s,v): return s.torso*.96-.26*max(0,-v[1]-.01)
    def weights(s):
        n=len(s.v0); s.armw=(bw([b+'.'+c for b in('upperarm01','upperarm02','lowerarm01','lowerarm02','wrist') for c in 'LR']+[k for k in WT if 'finger' in k or 'metacarp' in k],n)/s.ws[:,0]); s.legw=bw([k for k in WT if 'leg' in k or 'foot' in k or 'toe' in k],n)/s.ws[:,0]
    def skinfaces(s,F):
        s.weights(); a,b=s.CUT; return [f for f in F if not s.cover(f,a-.09,b-.05) or s.v0[f][:,2].min()>s.neckz(s.v0[f].mean(0))-.022*s.S]
    def tights(s): return [f for f,g in zip(base()[2],base()[4]) if g=='helper-tights']
    def dress(s):
        a,b=s.CUT; T=s.tights(); up=[f for f in T if s.v0[f].mean(0)[2]>.022 and s.armw[f].mean()<=.5 and s.cover(f,a,0)]+[f for f in T if s.armw[f].mean()>.5 and s.cover(f,a,0)]
        low=[f for f in T if s.v0[f].mean(0)[2]<.012 and s.armw[f].mean()<.3 and (s.cover(f,0,b) or s.v0[f].mean(0)[2]>-.06)]
        knit=fabric('Bknit',(.86,.745,.575),'knit',.95,.5); jean=fabric('Bjean',(.125,.215,.345),'jean',.85,.25); cuffm=fabric('Bcuff',(.36,.46,.58),'jean',.85,.25)
        s.sw=Piece(s,'sweater',up,knit,lambda v:.0115-.0065*ss(s.torso*.80,s.torso*.93,v[:,2])*(np.abs(v[:,0])<.09)+.010*ss(.14,.05,v[:,2])*(np.abs(v[:,0])<.15)+.004*ss(.10,.2,np.abs(v[:,0])),lambda v: ss(s.torso*.85,s.torso*.92,v[:,2])*(np.abs(v[:,0])<.075),.030,1.05,1.,.004,hem=(.012,.011,5,.0022),rib=lambda c:(.0075,.013) if c[2]>s.torso*.8 else (.0062,.011) if abs(c[0])>.1 else (.0065,.013))
        s.je=Piece(s,'jeans',low,jean,lambda v:.0065+.010*ss(-.10,-.28,v[:,2]),lambda v: ss(-.02,.0,v[:,2]),.018,1.04,1.,.003,rib=lambda c:(.0085,.017) if c[2]<-.1 else 0,ribm=cuffm)
        s.cloth=Wardrobe([s.je,s.sw])
class Mom4(Boy4):
    CUT=(.36,.0)
    def __init__(s): Actor.__init__(s,'mom'); s.dress()
    def neckz(s,v): return s.torso*.93-.55*max(0,-v[1]-.02)
    def skinfaces(s,F):
        s.weights(); a,b=s.CUT; return [f for f in F if (s.v0[f].mean(0)[2]<-.12 and s.armw[f].mean()<.3 and legt(s,s.v0[f].mean(0),'L' if s.v0[f].mean(0)[0]>0 else 'R')<.985 and legt(s,s.v0[f].mean(0),'L' if s.v0[f].mean(0)[0]>0 else 'R')>.53) or (s.v0[f].mean(0)[2]>-.12 and s.legw[f].mean()<.5 and (not s.cover(f,a-.09,0) or s.v0[f][:,2].min()>s.neckz(s.v0[f].mean(0))-.022*s.S))]
    def dress(s):
        a,b=s.CUT; T=s.tights(); up=[f for f in T if s.v0[f].mean(0)[2]>.035 and s.armw[f].mean()<=.5 and s.cover(f,a,0)]+[f for f in T if s.armw[f].mean()>.5 and s.cover(f,a,0)]
        tee=fabric('Mtee',(.50,.205,.225),'tee',.9,.45); sk=fabric('Mskirt',(.52,.365,.215),'tee',.9,.35); lin=fabric('Mlin',(.80,.735,.62),'tee',.9,.3); s.trunk=[f for f in T if s.armw[f].mean()<.25]; s.BV=BVHTree.FromPolygons(s.v0.tolist(),s.trunk); tu=np.array(sorted({i for f in s.trunk for i in f})); s.tu=tu[s.armw[tu]<.2]
        s.te=Piece(s,'tee',up,tee,lambda v:.0085+.004*ss(.27,.16,v[:,2])-.0085*ss(.17,.10,v[:,2])+.006*ss(.13,.19,np.abs(v[:,0])),lambda v: np.maximum(ss(s.torso*.83,s.torso*.9,v[:,2])*(np.abs(v[:,0])<.095),ss(.145,.095,v[:,2])),.030,1.05,1.,.0025,rib=lambda c:(.0030,.0065) if c[2]>s.torso*.75 and abs(c[0])<.08 else (.0028,.0055) if abs(c[0])>.1 else 0)
        s.sk=Skirt(s,sk); s.ap=Apron(s,lin); s.cloth=Wardrobe([s.te,s.sk,s.ap]); s.shoes=[Shoe(s,sx) for sx in(-1,1)]; s.capr=np.array([(.094,.070),(.066,.050)]*2+[(.105,.105)])
    def caps(s):
        o=[]; w=lambda p:(s.M@np.r_[p,1])[:3]
        for c in 'RL': h,k,f=(s.X_[b+c] for b in('upperleg01.','lowerleg01.','foot.')); o+=[(w(h),w(k)),(w(k),w(f))]
        o+=[(w(s.X_['upperleg01.R']*V(.5,1,1)+V(0,.012,-.01)),w(s.X_['upperleg01.L']*V(.5,1,1)+V(0,.012,-.01)))]; return np.array(o)
    def update(s,p):
        super().update(p)
    def dress_up(s):
        for q,c in zip(s.shoes,'RL'): q.put(s.M@m4(s.G_['foot.'+c],s.X_['foot.'+c]))
class Shoe:
    """white canvas sneaker built round the foot of the base mesh"""
    def __init__(s,A,sx):
        c='L' if sx>0 else 'R'; f=[k for k in WT if ('foot' in k or 'toe' in k) and k.endswith('.'+c)]; v=A.v0[:13380]; w=bw(f,len(A.v0))[:13380]/A.ws[:13380,0]; p=v[w>.6]-A.J['foot.'+c]; z0=p[:,2].min(); th=np.linspace(0,2*np.pi,48,endpoint=False); y0,y1=p[:,1].min()-.010,p[:,1].max()+.008; mid=(y0+y1)/2; ha=(y1-y0)/2
        # axis of the foot
        q=p[p[:,2]<z0+.03]; ys=np.linspace(y0+.02,y1-.02,8); cx=[]; hw=[]
        for y in ys: k=np.abs(q[:,1]-y)<.018; cx.append(q[k][:,0].mean() if k.any() else 0); hw.append(np.ptp(q[k][:,0])/2 if k.any() else .03)
        cx=np.poly1d(np.polyfit(ys,cx,2)); hw=np.poly1d(np.polyfit(ys,hw,3)); R=[]
        def ring(z,g,top=0): 
            y=mid+ha*g*np.cos(th)*np.sign(1); e=np.sqrt(np.clip(1-np.abs(np.cos(th))**2.6,0,1)); return np.stack([cx(y)+np.sign(np.sin(th))*e*(np.clip(hw(y),.028,.05)+.007)*g,y,np.full(48,z)],1)
        sole=[ring(z0-.004,.97),ring(z0-.004,1.03),ring(z0+.018,1.04),ring(z0+.020,1.0)]; H_=p[(p[:,1]>y0)][:,2]; up=[]
        for k,u in enumerate(np.linspace(0,1,9)):
            r=ring(0,1-.10*u**2); yy=(r[:,1]-y0)/(y1-y0); h=lerp(.018,np.interp(yy,[0,.12,.3,.52,.62,1],[.030,.040,.052,.082,.090,.088]),u); r[:,2]=z0+h; k_=ss(.45,1,u)
            # close over the instep
            r[:,0]=lerp(r[:,0],cx(r[:,1])+(r[:,0]-cx(r[:,1]))*np.interp(yy,[0,.45,.6,1],[.12,.55,.86,.80]),k_*1.0); r[:,1]=np.where(yy<.5,r[:,1]+.030*k_*(1-yy*2)*1.2,r[:,1]-.004*k_); up.append(r)
        wm=lk.mat('Msneak',(.86,.84,.80),.55,.3); sm=lk.mat('Msole',(.92,.91,.89),.5,.3); lm=lk.mat('Mlace',(.93,.92,.90),.8,.2)
        s.o=[lk.mesh('Msole',np.concatenate(sole),gridfaces(4,48),sm,1),lk.mesh('Mupper',np.concatenate(up),[[i*48+j,i*48+(j+1)%48,(i+1)*48+(j+1)%48,(i+1)*48+j] for i in range(8) for j in range(48)],wm,1)]; q=s.o[1].modifiers.new('t','SOLIDIFY'); q.thickness=.003; q.offset=-1
        top=np.concatenate(up); L=[]
        for yy in(.20,.27,.34,.41): y=y0+(y1-y0)*(yy+.10); z=z0+np.interp(yy+.05,[0,.12,.3,.52,.62],[.032,.043,.058,.086,.094]); L.append(tubev(np.stack([cx(y)+np.linspace(-.020,.020,9),np.full(9,y)+np.linspace(-.004,.004,9),z+.002-14*np.linspace(-.020,.020,9)**2],1),np.full(9,.0026),6))
        n=len(L[0]); s.o.append(lk.mesh('Mlaces',np.concatenate(L),[[a+k*n for a in f] for k in range(4) for f in gridfaces(9,6)],lm,1)); A.parts+=s.o
    def put(s,M): [setm(o,M) for o in s.o]
class Bound:
    """rides on the skin of the trunk"""
    def bind(s,A,P,k=8):
        from scipy.spatial import cKDTree
        d,i=cKDTree(A.v0[A.tu]).query(P,k); w=1/(d+.006)**2; return P,A.tu[i],w/w.sum(1,keepdims=True)
    def carry(s,B):
        A=s.A; P,i,w=B; c0=(A.v0[i]*w[...,None]).sum(1); c1=(A.vl[i]*w[...,None]).sum(1); k=np.clip(P[:,2]/A.torso,0,1)[:,None]; d=P-c0; return c1+d@A.G_['root'].T*(1-k)+d@A.G_['spine01'].T*k
class Skirt(Piece,Bound):
    def __init__(s,A,m,nu=112,nv=34,hem=-.475):
        s.A=A; s.name='skirt'; T=A.torso; zt=T*.215; s.zt=zt; z=np.r_[zt,zt-.012,np.linspace(zt-.03,hem,nv-2)]; th=np.linspace(0,2*np.pi,nu,endpoint=False); D=np.stack([np.sin(th),-np.cos(th),0*th],1); P=np.zeros((nv,nu,3)); s.nu,s.nv=nu,nv
        hipr=np.array([(lambda h:np.linalg.norm(np.array(h[0])[:2]) if h[0] else .11)(A.BV.ray_cast(Vector(V(0,0,-.02)+d*.6),Vector(-d))) for d in D])
        for i,zz in enumerate(z):
            u=(zt-zz)/(zt-hem); r=np.array([(lambda h:np.linalg.norm(np.array(h[0])[:2]) if h[0] else 0)(A.BV.ray_cast(Vector(V(0,0,max(zz,-.03))+d*.6),Vector(-d))) for d in D]); r=np.convolve(np.r_[r[-6:],r,r[:6]],np.ones(7)/7,'same')[6:-6]; fl=np.maximum(r+.014,lerp(np.sqrt(np.maximum(r,.05)*hipr)*.96,hipr+.10,u)); fl=fl*(1-.0*u); g=(.0022+.021*u)*(np.sin(th*15+1.2*np.sin(th*2))+.35*np.sin(th*23+1)); P[i]=D*(fl+g*(i>1))[:,None]+V(0,0,zz)
        s.F=[[i*nu+j,(i+1)*nu+j,(i+1)*nu+(j+1)%nu,i*nu+(j+1)%nu] for i in range(nv-1) for j in range(nu)]; s.F4=np.array(s.F); Q=P.reshape(-1,3); s.add=0; s.lo=[]; s.B=s.bind(A,Q*V(1,1,0)*np.where(Q[:,2]<-.03,.62,1)[:,None]+np.maximum(Q[:,2:],-.03)*V(0,0,1)); s.Q=Q
        att=np.zeros((nv,nu)); att[:2]=1; att[2]=.3; s.setup(A,Q,m,0.,att.ravel(),np.interp(Q[:,2],[hem,-.08,zt],[2.,.5,.05]),1.0,1.,.0025,lambda c:0,None,True); s.eps[:]=np.where(Q[:,2]>.0,-.003,-9); s.comp[len(s.F)*2:]*=.8
        s.wb=lk.mesh('Mband',np.zeros((nu*8,3)),[[i*8+k,i*8+(k+1)%8,((i+1)%nu)*8+(k+1)%8,((i+1)%nu)*8+k] for i in range(nu) for k in range(8)],m,1); lk.attr(s.wb.data,'uvw',np.zeros((nu*8,3)),'FLOAT_VECTOR'); A.parts.append(s.wb)
    def uvw(s,A,r): a=np.arctan2(r[:,0],-r[:,1]); return np.stack([a*.16,r[:,2],0*a],1)
    def targets(s): return s.world(s.carry((s.Q,)+s.B[1:]))
    def step(s,dt,reset=False,settle=0):
        if not reset: return super().step(dt,False,settle)
        # dress her standing, then let her sink into the pose, so the cloth wraps the legs from outside
        A=s.A; b,n,t=s.targets(); C=A.caps(); up=max(0,A.hip-A.M[2,3]); R=A.M[:3,:3]; w=lambda p:(A.M@np.r_[p,1])[:3]; C0=C.copy()
        for i,c_ in enumerate('RL'): h=A.X_['upperleg01.'+c_]; k=h+V(0,0,-A.leg); C0[2*i]=(w(h),w(k)); C0[2*i+1]=(w(k),w(k+V(0,0,-A.leg)))
        z=V(0,0,up); s.x=t+z; s.v=np.zeros_like(t); N=30 if up>.05 else 8; pc,pb,pt=C0+z,b+z,t+z
        for j in range(1,N+1):
            u=ss(0,1,j/N); cc=lerp(C0,C,u)+z*(1-u); zz=z*(1-u); s.x,s.v=sim(s.x,s.v*.9,pb,b+zz,n,pt,t+zz,s.att,s.tet,s.eps,s.E,s.L,s.comp,pc,cc,A.capr,1/24,8,6,.97,s.grav); pc,pb,pt=cc,b+zz,t+zz
        s.pb,s.pt,s.pc=b,t,C; super().step(0,False,14)
    def show(s,x=None):
        super().show(x); y=s.local(x)[:s.nu]; c=y.mean(0); ro=nz(y-c); ph=np.linspace(0,2*np.pi,8,endpoint=False); up=s.A.G_['spine05'][:,2]; setv(s.wb,(y[:,None]+ro[:,None]*(np.cos(ph)*.0032)[None,:,None]+up*(np.sin(ph)*.013-.004)[None,:,None]).reshape(-1,3)); setm(s.wb,s.A.M)
    def local(s,x=None): x=s.x if x is None else x; Mi=np.linalg.inv(s.A.M); return x@Mi[:3,:3].T+Mi[:3,3]
class Apron(Bound):
    """linen apron: skirt part is sewn over the skirt and shares its folds, the bib lies on the T-shirt"""
    def __init__(s,A,m):
        s.A=A; sk=A.sk; nu=sk.nu; k=30; s.J=np.arange(-k,k+1)%nu; s.rows=list(range(0,24)); nj=len(s.J); T=A.torso; s.idx=np.array([[i*nu+j for j in s.J] for i in s.rows]); n=len(s.rows); G=lambda n,m_:[[i*m_+j,(i+1)*m_+j,(i+1)*m_+j+1,i*m_+j+1] for i in range(n-1) for j in range(m_-1)]
        s.low=lk.mesh('Mapron',np.zeros((n*nj,3)),G(n,nj),m,1); uv=sk.Q[s.idx.ravel()]; lk.attr(s.low.data,'uvw',np.stack([uv[:,0],uv[:,2],0*uv[:,0]],1),'FLOAT_VECTOR'); s.off=(.0045+.004*np.linspace(0,1,n))[:,None]*np.ones(nj)
        nb_=25; z=np.linspace(T*.735,sk.zt-.004,22); P=np.zeros((22,nb_,3))
        for i,zz in enumerate(z):
            wd=np.interp(zz,[sk.zt,sk.zt+.05,T*.735],[.92,.74,.60])
            for j,u in enumerate(np.linspace(-1,1,nb_)): a=u*wd; d=V(math.sin(a),-math.cos(a),0); h=A.BV.ray_cast(Vector(V(0,0,zz)+d*.6),Vector(-d)); P[i,j]=np.array(h[0])+d*lerp(.0075,.013-.006*abs(u)**4,ss(sk.zt+.005,sk.zt+.07,zz))
        for _ in range(10): P[1:-1,1:-1]=(P[1:-1,1:-1]*2+P[:-2,1:-1]+P[2:,1:-1]+P[1:-1,:-2]+P[1:-1,2:])/6
        s.bib=lk.mesh('Mbib',P.reshape(-1,3),G(22,nb_),m,1); s.Bb=s.bind(A,P.reshape(-1,3)); lk.attr(s.bib.data,'uvw',np.stack([P[...,0].ravel(),P[...,2].ravel(),0*P[...,0].ravel()],1),'FLOAT_VECTOR'); s.bibn=(22,nb_)
        for o in(s.low,s.bib): q=o.modifiers.new('s','SUBSURF'); q.levels=q.render_levels=1; q=o.modifiers.new('t','SOLIDIFY'); q.thickness=.0022; q.offset=1
        s.str_=[]; N=26; SB=BVHTree.FromPolygons(A.v0.tolist(),[f for f,g in zip(base()[2],base()[4]) if g=='body' and A.v0[f][:,2].max()<T*1.04 and A.armw[f].mean()<.6])
        for sx in(-1,1):
            c0=P[0,0 if sx<0 else -1]; x0=abs(c0[0]); pts=[]
            for u in np.linspace(0,1,N):
                a=math.pi*lerp(.0,.86,u); x=sx*lerp(x0-.008,.052,ss(0,.55,u)); o_=V(x,0,T*.735); d=nz(V(0,-math.cos(a),math.sin(a))); h=SB.ray_cast(Vector(o_+d*.5),Vector(-d)); pts.append(np.array(h[0])+d*.0035)
            pts=np.array(pts); pts[0]=c0+V(-sx*.008,-.001,-.012)
            for _ in range(6): pts[1:-1]=(pts[:-2]+2*pts[1:-1]+pts[2:])/4
            o=lk.mesh('Mstrap',np.zeros((N*8,3)),gridfaces(N,8),m,1); s.str_.append((o,s.bind(A,pts)))
        a=np.linspace(0,2*np.pi,64,endpoint=False); s.band=lk.mesh('Mapband',np.zeros((nu*8,3)),[[i*8+k,i*8+(k+1)%8,((i+1)%nu)*8+(k+1)%8,((i+1)%nu)*8+k] for i in range(nu) for k in range(8)],m,1)
        s.pk=[lk.mesh('Mpocket',np.zeros((9*9,3)),G(9,9),m,1) for _ in(0,1)]
        for o in s.pk: q=o.modifiers.new('s','SUBSURF'); q.levels=q.render_levels=1; q=o.modifiers.new('t','SOLIDIFY'); q.thickness=.003; q.offset=1
        for o in[s.band]+[o for o,_ in s.str_]+s.pk: lk.attr(o.data,'uvw',np.random.default_rng(0).random((len(o.data.vertices),3))*0+np.arange(len(o.data.vertices))[:,None]*.0007,'FLOAT_VECTOR')
        s.objs=[s.low,s.bib,s.band]+s.pk+[o for o,_ in s.str_]; A.parts+=s.objs; s.x=None
    def step(s,*a,**k): pass
    def show(s,x=None):
        A=s.A; sk=A.sk; y=sk.local(getattr(sk,'shown',None)); n=normals(y,sk.F4); n=n*np.sign((n[:sk.nu]*nz((y[:sk.nu]-y[:sk.nu].mean(0)))).sum()); g=y[s.idx]; nn=n[s.idx]; P=g+nn*s.off[...,None]
        for _ in range(3): P[2:-1,1:-1]=np.maximum(0,1)*(P[2:-1,1:-1]*2+P[2:-1,:-2]+P[2:-1,2:])/4
        d=((P-g)*nn).sum(-1); P+=nn*np.maximum(.0045-d,0)[...,None]; setv(s.low,P.reshape(-1,3)); q=s.carry(s.Bb); te=A.te; ty=sk.local(te.shown); tn=normals(ty,te.F4); kp=np.where((te.W@A.armw[te.u] if te.W.shape[0]==len(ty) else np.zeros(len(ty)))<.22)[0]; ty,tn=ty[kp],tn[kp]
        from scipy.spatial import cKDTree
        d_,i_=cKDTree(ty).query(q,5); push=np.max(((ty[i_]-q[:,None])*tn[i_]).sum(-1)+.0085*(d_<.05),1); push=np.maximum(push,0).reshape(s.bibn)
        for _ in range(4): b_=push.copy(); b_[1:-1]=(push[:-2]+push[2:]+2*push[1:-1])/4; b_[:,1:-1]=(b_[:,:-2]+b_[:,2:]+2*b_[:,1:-1])/4; push=np.maximum(push,b_)
        push=push*ss(21,17.5,np.arange(22))[:,None]+.002
        sd=((q[:,None]-ty[i_])*tn[i_]).sum(-1).mean(1); ue=np.abs(np.tile(np.linspace(-1,1,s.bibn[1]),22))**1.6; pl=(np.maximum(sd-.007,0)*ue).reshape(s.bibn); pl[1:-1]=(pl[:-2]+2*pl[1:-1]+pl[2:])/4
        q=q+nz(tn[i_].mean(1))*(push-pl).reshape(-1)[:,None]
        # its lower edge is tucked under the waist band
        nu_=sk.nu; r_=y[:nu_]; ro_=nz(r_-r_.mean(0)); J_=(np.linspace(-1,1,s.bibn[1])*.92/(2*np.pi)*nu_)%nu_; j0=J_.astype(int); fj=(J_-j0)[:,None]; rg_=(r_+ro_*.0062)[j0]*(1-fj)+(r_+ro_*.0062)[(j0+1)%nu_]*fj; q=q.reshape(22,-1,3); wq=ss(14.5,20,np.arange(22))[:,None,None]; upv=A.G_['spine05'][:,2]; q=q*(1-wq)+wq*(rg_[None]+upv*((20.-np.arange(22))*.0095)[:,None,None]); q=q.reshape(-1,3); 
        # the side edges lie down on the shirt, and the shirt gives way under the linen
        U_=np.abs(np.tile(np.linspace(-1,1,s.bibn[1]),22)); rowf=np.repeat(1-ss(14.5,19,np.arange(22)),s.bibn[1]); d_,i_=cKDTree(ty).query(q,3); near_=(ty[i_]+tn[i_]*.0050).mean(1); we=(ss(.62,1.,U_)*rowf*.92*(d_[:,0]<.07))[:,None]; q=q*(1-we)+near_*we
        Q2=q.reshape(22,-1,3); 
        for _ in range(3): Q2[1:-1,1:-1]=(2*Q2[1:-1,1:-1]+Q2[1:-1,:-2]+Q2[1:-1,2:])/4
        for _ in range(14): Q2[1:17,[0,1,2,-3,-2,-1]]=(2*Q2[1:17,[0,1,2,-3,-2,-1]]+Q2[0:16,[0,1,2,-3,-2,-1]]+Q2[2:18,[0,1,2,-3,-2,-1]])/4
        for _ in range(3): Q2[1:-1,1:-1]=(2*Q2[1:-1,1:-1]+Q2[1:-1,:-2]+Q2[1:-1,2:])/4
        q=Q2.reshape(-1,3); setv(s.bib,q); yy=sk.local(te.shown).copy(); aw=te.W@A.armw[te.u] if te.W.shape[0]==len(yy) else np.r_[te.W@A.armw[te.u],np.zeros(len(yy)-te.W.shape[0])]
        if not hasattr(s,'lap'):
            from scipy.sparse import csr_matrix,diags
            e_=np.array([(a_,b_) for f in te.F for a_,b_ in zip(f,f[1:]+f[:1])]); e_=np.r_[e_,e_[:,::-1]]; G_=csr_matrix((np.ones(len(e_)),(e_[:,0],e_[:,1])),shape=(len(yy),)*2); s.lap=diags(1/np.maximum(np.asarray(G_.sum(1)).ravel(),1))@G_
        bd=np.concatenate([l for l,_ in [(np.array(r_[1]),0) for r_ in te.ribs]]+[np.array(l) for l in loops(te.F)]) if not hasattr(s,'bd') else s.bd; s.bd=bd; k_=(ss(.05,.2,aw)*ss(.97,.8,aw)*ss(.015,.050,cKDTree(yy[bd]).query(yy)[0]))[:,None]*.5
        for _ in range(5): yy=yy+k_*(s.lap@yy-yy)
        gf_=[[i*s.bibn[1]+j,(i+1)*s.bibn[1]+j,(i+1)*s.bibn[1]+j+1,i*s.bibn[1]+j+1] for i in range(21) for j in range(s.bibn[1]-1)]; bn=normals(q,np.array(gf_)); d_,i_=cKDTree(q).query(yy); out_=nz((yy-yy.mean(0))*V(1,1,0)); bn=bn*np.sign((bn*nz((q-yy.mean(0))*V(1,1,0))).sum()); v_=yy-q[i_]; s_=(v_*bn[i_]).sum(1); lat=np.linalg.norm(v_-s_[:,None]*bn[i_],axis=1); mv=(aw<.45)&(s_>-.0035)&(s_<.035)&(lat<np.where((i_%s.bibn[1]==0)|(i_%s.bibn[1]==s.bibn[1]-1)|(i_<s.bibn[1]),.0085,.03)); yy=yy-np.where(mv,s_+.0035,0)[:,None]*bn[i_]; setv(te.o,yy)
        T_=cKDTree(ty)
        for o,B in s.str_:
            g_=s.carry(B); d_,i_=T_.query(g_,4); m_=nz(tn[i_].mean(1)); u_=np.maximum(((ty[i_]-g_[:,None])*tn[i_]).sum(-1).max(1)+.0045,0)*(d_.min(1)<.022)
            for _ in range(3): u_=np.maximum(u_,np.convolve(np.r_[u_[0],u_,u_[-1]],[.25,.5,.25],'valid'))
            g_=g_+m_*u_[:,None]; g_[0]=s.carry(B)[0]*0+q[0 if g_[0,0]<0 else s.bibn[1]-1]*.0+g_[0]
            setv(o,tubev(g_,np.c_[np.full(26,.0105),np.full(26,.0020)],8,ref=(1,0,0)))
        r=y[:sk.nu]; c=r.mean(0); ro=nz(r-c); ph=np.linspace(0,2*np.pi,8,endpoint=False); up=A.G_['spine05'][:,2]; setv(s.band,(r[:,None]+ro[:,None]*(.0075+np.cos(ph)*.0035)[None,:,None]+up*(np.sin(ph)*.0185-.002)[None,:,None]).reshape(-1,3))
        nj=len(s.J); 
        for o,j0 in zip(s.pk,(nj//2-21,nj//2+5)):
            i=np.linspace(9.0,15.5,9); j=np.linspace(j0,j0+16,9); i0=i.astype(int); j1=j.astype(int); fi=(i-i0)[:,None,None]; fj=(j-j1)[None,:,None]; W=lambda a,b:P[np.ix_(i0+a,j1+b)]; w=W(0,0)*(1-fi)*(1-fj)+W(1,0)*fi*(1-fj)+W(0,1)*(1-fi)*fj+W(1,1)*fi*fj; m_=nn[np.ix_(i0,j1)]; setv(o,(w+m_*.0032).reshape(-1,3))
        for o in s.objs: setm(o,A.M)
