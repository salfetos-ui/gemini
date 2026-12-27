"""Characters built on the CC0 MakeHuman base mesh: anatomy, eyelids, teeth, tongue, skeleton and facial action units.
Data: mpfb2/src/mpfb/data (assets CC0). Nothing of the GPL add-on code is used."""
import numpy as np, json, gzip, os
D=os.environ.get('MPFB_DATA','/home/user/makehumancommunity/mpfb2/src/mpfb/data')+'/'
S_=.1
def V(*a): return np.array(a,float)
def ss(a,b,x): x=np.clip((x-a)/(b-a),0,1); return x*x*(3-2*x)
def yz(p): p=np.asarray(p,float); return np.stack([p[...,0],-p[...,2],p[...,1]],-1)*S_   # MakeHuman (dm, Y up) -> Blender (m, Z up)
_c={}
def base():
    if 'b' in _c: return _c['b']
    v=[];vt=[];F=[];FT=[];G=[];g=''
    for l in open(D+'3dobjs/base.obj'):
        if l.startswith('v '): v.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('vt '): vt.append([float(x) for x in l.split()[1:3]])
        elif l.startswith('g '): g=l.split()[1]
        elif l.startswith('f '):
            q=[x.split('/') for x in l.split()[1:]]; F.append([int(x[0])-1 for x in q]); FT.append([int(x[1])-1 for x in q]); G.append(g)
    _c['b']=(yz(v),np.array(vt),F,FT,np.array(G)); return _c['b']
def target(n):
    if n not in _c:
        i=[];d=[]
        for l in gzip.open(D+'targets/'+n+'.target.gz','rt'):
            if l.strip() and l[0]!='#': a=l.split(); i.append(int(a[0])); d.append([float(x) for x in a[1:4]])
        _c[n]=(np.array(i,int),yz(d) if d else np.zeros((0,3)))
    return _c[n]
def groups():
    if 'g' not in _c: _c['g']={k:np.concatenate([np.arange(a,b+1) for a,b in v]) for k,v in json.load(open(D+'mesh_metadata/basemesh_vertex_groups.json')).items()}
    return _c['g']
RIG=json.load(open(D+'rigs/standard/rig.default.json')); RIG=RIG.get('bones',RIG)
WT=json.load(open(D+'rigs/standard/weights.default.json'))['weights']
def kids(r): 
    o=[r]
    for b in o: o+= [k for k,x in RIG.items() if x['parent']==b]
    return o
def bw(bones,n=19158):
    w=np.zeros(n)
    for b in bones:
        a=np.array(WT.get(b,[])).reshape(-1,2); w[a[:,0].astype(int)]+=a[:,1]
    return w
class Human:
    """T: {target: weight}; '*' in a name means both sides (l-/r-)"""
    def __init__(s,T):
        s.v=base()[0].copy()
        for k,w in T.items():
            for n in ([k.replace('*',c) for c in 'lr'] if '*' in k else [k]):
                i,d=target(n); s.v[i]+=d*w
        s.G=groups()
    def joint(s,b,e='head'):
        q=RIG[b][e]; st=q['strategy']
        if st=='CUBE': return s.v[s.G[q['cube_name']]].mean(0)
        if st=='VERTEX': return s.v[q['vertex_index']].copy()
        return s.v[q['vertex_indices']].mean(0)
    def eyec(s,c): return s.v[s.G[f'helper-{c}-eye']].mean(0)
    def warp(s,c,r,k,off=(0,0,0),p=1.0,sel=None):
        """smooth local scale k (scalar or xyz) about c inside radius r (scalar/xyz), plus offset"""
        d=(s.v-c); w=1-ss(p*.0,1,np.sqrt(((d/np.asarray(r,float))**2).sum(1)))
        if sel is not None: w=w*sel
        s.v+=w[:,None]*(d*(np.asarray(k,float)-1)+np.asarray(off,float))
    def headw(s):
        w=bw(kids('head')); nb=s.joint('head'); hb=s.joint('neck02')
        zz=ss(hb[2]-.01,nb[2]+.03,s.v[:,2]); w=np.where(np.arange(len(s.v))<13380,w,0)
        for k,i in s.G.items():
            if k.startswith('joint'):
                c=s.v[i].mean(0); w[i]=1. if (c[2]>nb[2]-.005 and abs(c[0])<.12) else 0
            elif any(q in k for q in('eye','teeth','tongue','hair')): w[i]=1.
        return w
    def bighead(s,k,off=(0,0,0)):
        c=s.joint('head')+V(0,.01,-.005); w=s.headw(); w=np.clip(w,0,1); s.v+=w[:,None]*((s.v-c)*(np.asarray(k,float)-1)+np.asarray(off,float))
    def bigeyes(s,k,r=2.6,off=(0,0,0),n=16):
        """fold-free: many tiny warps instead of one large one"""
        kk=np.asarray(k,float)**(1/n); e0={c:s.eyeball(c) for c in 'lr'}; idx=[s.G[f'helper-{c}-eye'] for c in 'lr']
        for j in range(n):
            for c,o in(('l',1),('r',-1)):
                e,R=e0[c]; e=e+np.asarray(off,float)*V(o,1,1)*(j/n); R=R*kk**j; d=s.v-e; q=np.sqrt(((d/(R*1.0))**2).sum(1)); w=1-ss(1.10,r,q); s.v=s.v+w[:,None]*(d*(kk-1)+np.asarray(off,float)*V(o,1,1)/n)
    def flow(s,c,R,k,r=2.2,off=(0,0,0),n=10,ins=.9,sel=1.):
        """fold-free local scale k (full inside ellipsoid R*ins, gone at R*r)"""
        c=np.asarray(c,float); R=np.asarray(R,float); k=np.asarray(k,float)**(1/n); o=np.asarray(off,float)/n
        for j in range(n):
            d=s.v-(c+o*j); q=np.sqrt(((d/(R*k**j))**2).sum(1)); w=(1-ss(ins,r,q))*sel; s.v=s.v+w[:,None]*(d*(k-1)+o)
    def lipc(s): return s.v[LIPS()].mean(0)
    def smooth(s,mask,it=10,lam=.5):
        """laplacian relaxation of the skin where mask>0 (one linear operator, so action units stay consistent)"""
        if 'L' not in _c:
            import collections
            F=[f for f,g in zip(base()[2],base()[4]) if g=='body']; a=collections.defaultdict(set)
            for f in F:
                for i in range(len(f)): a[f[i]].add(f[i-1]); a[f[i-1]].add(f[i])
            ii=np.concatenate([[k]*len(x) for k,x in a.items()]); jj=np.concatenate([list(x) for x in a.values()]); n=np.bincount(ii,minlength=13380).astype(float); _c['L']=(ii.astype(int),jj.astype(int),np.maximum(n,1))
        ii,jj,n=_c['L']; m=(mask[:13380]*lam)[:,None]; x=s.v[:13380]
        for _ in range(it):
            q=np.stack([np.bincount(ii,x[jj,c],13380) for c in range(3)],1)/n[:,None]; x=x+(q-x)*m
        s.v[:13380]=x
    def eyeball(s,c):
        p=s.v[s.G[f'helper-{c}-eye']]; a,b=p.min(0),p.max(0); return (a+b)/2,(b-a)/2*1.05
    def eyedist(s):
        d=np.full(len(s.v),9.)
        for c in 'lr': e,r=s.eyeball(c); d=np.minimum(d,np.sqrt((((s.v-e)/r)**2).sum(1)))
        return d
    def lids(s,gap=.035):
        """keep lids and socket rim just outside the eyeball"""
        for c in 'lr':
            e,r=s.eyeball(c); q=(s.v[:13380]-e)/r; l=np.sqrt((q**2).sum(1)); m=(l<1+gap)&(q[:,1]<.25)&(l>.3); s.v[:13380][m]=(e+q*((1+gap)/np.maximum(l,1e-6))[:,None]*r)[m]

def LIPS():
    if 'lips' not in _c:
        u=json.load(gzip.open(D+'uv_layers/lips_solid.json.gz')); F=base()[2]; _c['lips']=np.array(sorted({j for k in u for j in F[int(k)]}))
    return _c['lips']
