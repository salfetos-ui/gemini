"""Boy and Mom: stylised, fully 3D, posed from a parameter dictionary."""
from lib import *
from mathutils.bvhtree import BVHTree

def g(d,c,s): c=nz(c); return np.exp(-((d-c)**2).sum(-1)/(2*s*s))

class Face:
    def __init__(s,N,S,skin,iris,brow,lash,female=False):
        s.S=S; s.fem=female; s.d=sphere_dirs(96,64)
        base=np.array(srgb(skin))[:3]; blush=np.array(srgb('#f0796f'))[:3]; d=s.d
        k=.5*(g(d,(.55,-.75,-.30),.17)+g(d,(-.55,-.75,-.30),.17))+.22*g(d,(0,-1,-.17),.08)
        s.mskin=mat(N+'skin',rough=.48,vcol=True,Subsurface_Weight=.0,Subsurface_Radius=(.03,.012,.008),Subsurface_Scale=.6,Sheen_Weight=.15)
        col=base*(1-k[:,None])+blush*k[:,None]
        s.head=mesh(N+'head',s.shape(0,0),[q[::-1] for q in gridfaces(64,96,cap=False)],s.mskin,col=col)
        s.mskin2=mat(N+'skin2',skin,.48,Subsurface_Weight=.0,Subsurface_Radius=(.03,.012,.008),Subsurface_Scale=.6,Sheen_Weight=.15)
        s.ears=[]
        for x in(-1,1):
            e=sphere(N+'ear',s.mskin2,1,24,16,lambda d:np.c_[d[:,0]*.016,d[:,1]*.026-.010*np.exp(-(d[:,1]**2+d[:,2]**2)*6)*0,d[:,2]*.036]*S)
            s.ears.append((e,m4(rot(x*.35,0,x*.12),V(x*.158,.012,-.012)*S)))
        # eyes: a glossy lens laid on the skin; the lids are the edge of the lens, so nothing can ever poke out
        s.ex,s.ez,s.ew,s.hu,s.hlw,s.ir=(.0625,-.016,.0405,.0465,.0415,.0372) if not female else (.0615,-.012,.0405,.0400,.0330,.0318)
        em=mat(N+'eye',rough=.10,Coat_Weight=1.0,Coat_Roughness=.03); nt=em.node_tree; P=pr(em); L=nt.links
        def nd(t,**k):
            n=nt.nodes.new(t); [setattr(n,q,v) for q,v in k.items()]; return n
        def ma(op,a,b=0,c=0,clamp=False):
            n=nd('ShaderNodeMath',operation=op,use_clamp=clamp)
            for i,x in enumerate((a,b,c)):
                if hasattr(x,'is_output'): L.new(x,n.inputs[i])
                else: n.inputs[i].default_value=x
            return n.outputs[0]
        at=nd('ShaderNodeAttribute',attribute_name='iris'); uv=at.outputs['Vector']; sx_=nd('ShaderNodeSeparateXYZ'); L.new(uv,sx_.inputs[0]); U,W_,Sh=sx_.outputs
        def dist(cx,cz): return ma('SQRT',ma('ADD',ma('POWER',ma('SUBTRACT',U,cx),2),ma('POWER',ma('SUBTRACT',W_,cz),2)))
        r0=dist(0,0); cr=nd('ShaderNodeValToRGB'); e=cr.color_ramp.elements; ic=np.array(srgb(iris))[:3]
        stops=[(0,(.004,.003,.004)),(.215,(.004,.003,.004)),(.245,ic*.40),(.40,ic*1.45),(.455,ic*.75),(.485,ic*.10),(.505,(.80,.79,.82)),(1,(.86,.84,.86))]
        while len(e)<len(stops): e.new(.5)
        for el,(p,c) in zip(e,stops): el.position=p; el.color=(*np.clip(c,0,1),1)
        L.new(ma('MULTIPLY',r0,.5),cr.inputs[0])
        no=nd('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=1; an=nd('ShaderNodeCombineXYZ'); L.new(ma('MULTIPLY',ma('ARCTAN2',W_,U),5.5),an.inputs[0]); L.new(ma('MULTIPLY',r0,1.2),an.inputs[1]); L.new(an.outputs[0],no.inputs['Vector'])
        streak=ma('MULTIPLY_ADD',no.outputs[0],.9,.55); inside=ma('LESS_THAN',r0,.97); k=ma('ADD',ma('MULTIPLY',streak,inside),ma('SUBTRACT',1,inside))
        k=ma('MULTIPLY',k,Sh)                              # soft shadow of the upper lid
        mx=nd('ShaderNodeVectorMath',operation='SCALE'); L.new(cr.outputs[0],mx.inputs[0]); L.new(k,mx.inputs['Scale'])
        h1=ma('SUBTRACT',1,ma('MULTIPLY',ma('SUBTRACT',dist(.30,.40),.205),22),clamp=True); h2=ma('MULTIPLY',ma('SUBTRACT',1,ma('MULTIPLY',ma('SUBTRACT',dist(-.36,-.40),.095),22),clamp=True),.75); hs=ma('MAXIMUM',h1,h2,clamp=True)
        mc=nd('ShaderNodeMix',data_type='RGBA'); L.new(hs,mc.inputs[0]); L.new(mx.outputs[0],mc.inputs[6]); mc.inputs[7].default_value=(1,1,1,1); L.new(mc.outputs[2],P.inputs['Base Color']); L.new(mc.outputs[2],P.inputs['Emission Color'])
        low=ma('MULTIPLY',ma('MULTIPLY',inside,ma('MULTIPLY_ADD',W_,-.55,.12,clamp=True)),.9)   # light pooling in the lower iris
        L.new(ma('MAXIMUM',ma('MULTIPLY',hs,1.7),ma('ADD',low,.10)),P.inputs['Emission Strength'])
        s.eyem=em; lm=mat(N+'lash',lash,.6); cm=mat(N+'crease',tuple(np.r_[base*V(.72,.52,.46),1]),.6); s.nu,s.nv=34,14
        s.eyes=[(mesh(N+'eye%d'%i,np.zeros((s.nu*s.nv,3)),gridfaces(s.nu,s.nv,closed=False),em),mesh(N+'lash',np.zeros((34*8,3)),gridfaces(34,8),lm),mesh(N+'crease',np.zeros((34*6,3)),gridfaces(34,6),cm),mesh(N+'lowl',np.zeros((34*6,3)),gridfaces(34,6),cm)) for i in range(2)]
        for e in s.eyes: e[0].data.attributes.new('iris','FLOAT_VECTOR','POINT')
        s.spk=[mesh(N+'spk',np.zeros((3*8*6,3)),[tuple(np.array(q)+j*48) for j in range(3) for q in gridfaces(8,6)],lm) for _ in(0,1)] if female else []
        bm=mat(N+'brow',brow,.7); s.brows=[mesh(N+'brow',np.zeros((14*10,3)),gridfaces(14,10),bm) for _ in(0,1)]
        # mouth -----------------------------------------------------------
        s.mn,s.mm=30,72; s.mouthm=mat(N+'mouth',rough=.35,vcol=True)
        v=np.zeros((s.mn*s.mm,3)); s.mouth=mesh(N+'mouth',v,gridfaces(s.mn,s.mm,cap=False),s.mouthm)
        s.lip=mesh(N+'lip',np.zeros((49*8,3)),gridfaces(49,8,cap=False),mat(N+'lipm','#c4565c' if female else '#c96a5e',.4))
        s.parts=[s.head,s.mouth,s.lip]+[e for e,_ in s.ears]+[x for e in s.eyes for x in e]+s.brows+s.spk
    def shape(s,jaw,smile):
        d=s.d; x,y,z=d.T; f=s.fem
        X=x*.163; Y=y*.158; Z=z*.172
        low=ss(.10,-1.0,z); X=X*(1-(.235 if f else .150)*low); Y=Y*(1-.10*low); Z=np.where(z<0,Z*(1-(.0 if f else .045)*low),Z)
        P=np.c_[X,Y,Z]
        for sx in(-1,1):
            P+=d*(.012 if f else .020)*(1+.55*smile)*g(d,(sx*.55,-.76,-.40+.10*smile),.23)[:,None]   # cheeks
            P+=V(0,-1,0)*.0055*g(d,(sx*.40,-.90,-.05),.17)[:,None]                                     # eye mound
            P-=V(0,-1,0)*.0070*g(d,(sx*.17,-.97,.03),.10)[:,None]                                      # sides of the bridge
        P+=V(0,-1,.16)*((.024 if f else .027)*g(d,(0,-1,-.215),.074)+.005*g(d,(0,-1,-.05),.09))[:,None]
        for sx in(-1,1): P+=V(sx*.35,-1,.0)*.006*g(d,(sx*.085,-1,-.245),.045)[:,None]                  # nostril wings
        P+=V(0,-.8,-.35)*((.011 if f else .009)*g(d,(0,-.74,-.76),.17))[:,None]
        P[:,2]-=jaw*.026*ss(-.32,-.75,z)*ss(.5,-.2,y)
        return P*s.S
    def update(s,H,p):
        """H 4x4 head matrix. p: open,wide,smile,blink,brow,browang,gaze(world) squint"""
        S=s.S; o=p.get('open',0); sm=p.get('smile',.4); wd=p.get('wide',0); bl=p.get('blink',0); br=p.get('brow',0); ba=p.get('browang',0)
        hv=s.shape(o,max(sm,0)); setv(s.head,hv); setm(s.head,H)
        for e,M in s.ears: setm(e,H@M)
        bvh=BVHTree.FromPolygons([Vector(v) for v in hv[::1]],[tuple(q.vertices) for q in s.head.data.polygons]) 
        def surf(x,z,off):
            out=np.empty((len(x),3))
            for i,(a,b) in enumerate(zip(x,z)):
                h=bvh.ray_cast(Vector((a,-1*S,b)),Vector((0,1,0)))
                out[i]=(a,(h[0].y if h[0] else -.1*S)-off,b)
            return out
        Hi=np.linalg.inv(H); gz=p.get('gaze'); th=np.linspace(0,np.pi,s.nu); u=-np.cos(th); v=np.linspace(0,1,s.nv); G=[]
        if gz is not None:
            for sx in(-1,1):
                q=(Hi@np.r_[gz,1])[:3]-V(sx*s.ex,-.14,s.ez)*S; G.append((math.atan2(q[0],max(-q[1],.02)),math.atan2(q[2],math.hypot(q[0],q[1]))))
            m=(G[0][0]+G[1][0])/2; dv=np.clip((G[0][0]-G[1][0])/2,0,.10); G=[(m+dv,(G[0][1]+G[1][1])/2),(m-dv,(G[0][1]+G[1][1])/2)]
        else: G=[(p.get('gx',0)+.05,p.get('gz',0)),(p.get('gx',0)-.05,p.get('gz',0))]
        for i,(ball,lash,crease,lowl) in enumerate(s.eyes):
            sx=(-1,1)[i]; yaw,pit=G[i]; nx=float(np.tanh(yaw*1.25)); nz_=float(np.tanh(pit*1.35)); out=(u*sx+1)/2      # 0 at the nose, 1 at the temple
            pf=np.sin(th)**(.80 if not s.fem else .92); tilt=((.0045 if s.fem else .0015)*(out-.5)*2)
            cl=float(np.clip(bl,0,1)); up=.90+.12*max(br,0)+p.get('lid',0)+.10*max(nz_,0)+.34*min(nz_,0)-.35*p.get('sleepy',0); sq=np.clip(.05+.34*max(sm-.45,0)+1.0*p.get('squint',0)-.18*min(nz_,0)*0,0,.6)
            z0=-.30*s.hlw*pf; hi=lerp(s.hu*pf*up,z0,cl); lo=lerp(-s.hlw*pf*(1-sq)*(1+.10*max(-nz_,0)),z0,cl); lo=np.minimum(lo,hi)
            X=np.repeat((sx*s.ex+u*s.ew)[:,None],s.nv,1); Zl=lo[:,None]+(hi-lo)[:,None]*v[None]; Z=s.ez+tilt[:,None]+Zl
            cxi=sx*s.ex+nx*s.ew*.50; czi=s.ez+.002+nz_*(s.hu*.42 if nz_>0 else s.hlw*.46)
            bul=(.0062*np.sqrt(np.clip(1-u**2,0,1))[:,None]*np.sqrt(np.clip(1-((Zl+.001)/(s.hu*1.05))**2,0,1)))*(1-.8*cl)
            q=surf(X.ravel()*S,Z.ravel()*S,.0009*S); q[:,1]-=bul.ravel()*S; setv(ball,q); setm(ball,H); ball.hide_render=cl>.97
            sh=.52+.48*ss(.0,.30,(hi[:,None]-Zl)/s.hu); ir=np.stack([(X-cxi)/s.ir/(1-.10*abs(nx)),(Z-czi)/s.ir,sh],-1); ball.data.attributes['iris'].data.foreach_set('vector',ir.astype(np.float32).ravel()); ball.data.update()
            t_=np.linspace(0,1,s.nu); env=np.sin(np.pi*np.clip(t_,.03,.97))**.55; o2=out*1.0
            def line(zz,off,rad,xx=None):
                w=surf((sx*s.ex+u*s.ew*1.01 if xx is None else xx)*S,(s.ez+tilt+zz)*S,off*S); return tubev(w,np.maximum(rad*S,1e-5),8 if off>.001 else 6,ref=(0,-1,0))
            bz_=.0045*np.sqrt(np.clip(1-u**2,0,1))*(1-.8*cl)
            wing=(.0075 if s.fem else .0022)*ss(.72,1.0,out); w=surf((sx*s.ex+u*s.ew*1.01+sx*wing*1.2)*S,(s.ez+tilt+hi+wing*(.9 if cl<.5 else -.1))*S,.0014*S); w[:,1]-=bz_*S
            setv(lash,tubev(w,(.0031 if s.fem else .0027)*S*env*(.55+.75*o2),8)); setm(lash,H)
            if s.fem:
                sp=[]
                for k_,(oo,Lk) in enumerate(((.80,.013),(.90,.016),(.985,.017))):
                    j=int(np.argmin(np.abs(out-oo))); b0=w[j]; dr=nz(V(sx*(.55+.35*k_/2),-.35,(.75-.25*k_)*(1-1.5*cl))); tt=np.linspace(0,1,8)[:,None]; sp.append(tubev(b0+dr*Lk*S*tt+V(0,0,.004*S)*tt**2*(1-1.6*cl),.0017*S*(1-tt[:,0]*.92),6))
                setv(s.spk[i],np.concatenate(sp)); setm(s.spk[i],H)
            cz_=np.maximum(s.hu*pf*1.06+.0075,hi+.003); setv(crease,line(cz_,.0002,.0010*env*(1 if s.fem else .8),sx*s.ex+u*s.ew*.92)); setm(crease,H)
            w=surf((sx*s.ex+u*s.ew)*S,(s.ez+tilt+lo)*S,.0006*S); w[:,1]-=bz_*S*.6; setv(lowl,tubev(w,.0011*S*env*(.5+.5*o2),6)); setm(lowl,H); lowl.hide_render=cl>.9
            # brows
            ub=np.linspace(-1,1,14); bx=sx*(.064+ub*(.034 if not s.fem else .036))*S; bz=((.057 if not s.fem else .055)+.011*br+.009*(1-ub*ub)-(.012*ba)*ub-.005*ub)*S
            bp=surf(bx,bz,.003*S); setv(s.brows[i],tubev(bp,np.c_[.0072*S*np.sin(np.linspace(.35,2.95,14))**.7,.0045*S*np.ones(14)]*(.62 if s.fem else 1),10,ref=(0,0,1))[:,:]); setm(s.brows[i],H)
        # mouth
        W=(.036+.013*sm+.010*wd)*S*(1-.12*o); up=.004+.004*o; dn=.0015+.040*o; cur=.016*sm; cz=-.088-.004*o
        th=np.linspace(0,2*np.pi,s.mm,endpoint=False); cc,sn=np.cos(th),np.sin(th)
        prof=np.where(sn>0,up*np.abs(sn)**.9,-dn*np.abs(sn)**.75)
        ox=cc*W; oz=(cz+prof)*S+cur*S*(cc*cc-.35)
        rr=np.linspace(0,1,s.mn)[:,None]; mz=(cz-.35*cur)*S; X=(rr*ox).ravel(); Z=(mz-0*rr+rr*(oz-mz)).ravel()
        # for smiles the midline follows curve
        Z=((cz*S+cur*S*(((X/W)**2)-.35)).reshape(s.mn,-1)+rr*prof*S).ravel()
        mv=surf(X,Z,.0012*S); setv(s.mouth,mv); setm(s.mouth,H)
        rel=(Z-(cz*S+cur*S*((X/W)**2-.35)))/S  # metres relative to midline
        C=np.tile(V(.10,.012,.018),(len(X),1)); 
        tt=(rel>up-.012*ss(.1,.5,o)-.0005)&(np.abs(X)<W*.80)&(o>.12); C[tt]=(.86,.84,.80)
        tg=((X/(W*.62))**2+((rel+dn)/(dn*.55+1e-6))**2)<1; C[tg&(o>.1)]=(.72,.16,.18); 
        if o<.06: C[:]=(.30,.05,.05)
        setcol(s.mouth,C)
        i=(np.arange(49)*s.mm//48)%s.mm; ring=surf(ox[i],oz[i],.0012*S); lw=(.0027 if s.fem else .0014)*S*(.55+.45*np.abs(sn[i]))
        setv(s.lip,tubev(ring,lw,8)); setm(s.lip,H)

def curls(S,rng,n=440,per=96,k=16,hairline=None):
    out=[]; i=0
    while i<n:
        d=nz(rng.normal(size=3)); 
        if d[2]<.0 and d[1]<.25: continue
        if d[1]<-.40 and d[2]<.53: continue
        if d[2]<-.45 : continue
        i+=1; N=nz(d*V(1,1,1)); root=d*V(.160,.156,.170)*S
        side=nz(np.cross(N,nz(rng.normal(size=3)))); L=rng.uniform(.06,.095)*S; tu=rng.uniform(1.1,1.7); ra=rng.uniform(.014,.021)*S; ph=rng.uniform(0,6.28); hand=rng.choice([-1,1])
        t=np.linspace(0,1,k); fwd=V(0,-.95,-.25) if d[2]>.45 and d[1]<.2 else V(0,0,0)
        ax=nz(N*.75+side*.55+fwd+V(0,0,-.25)); e1=nz(np.cross(ax,(0.1,.2,1))); e2=np.cross(ax,e1)
        for _ in range(per):
            j=rng.normal(size=3)*.0050*S; q=ph+rng.normal()*.24; rr=ra*(1+rng.normal()*.16); a=q+hand*tu*2*np.pi*t
            env=ss(0,.25,t)*(1-.35*t)
            P=root+j+N*(L*.45*np.sin(t*1.6))[:,None]+ax*(L*.75*t)[:,None]+(np.cos(a)[:,None]*e1+np.sin(a)[:,None]*e2)*(rr*env)[:,None]
            r=np.linalg.norm(P/(V(.160,.156,.170)*S),axis=1); P*=np.maximum(1,1.015/np.maximum(r,1e-6))[:,None]
            out.append(P)
    return np.array(out)

def hairmat(N,c1,c2):
    m=mat(N,c1,.42,Specular_IOR_Level=.6,Sheen_Weight=.2); nt=m.node_tree; hi=nt.nodes.new('ShaderNodeHairInfo'); r=nt.nodes.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].color=srgb(c1); r.color_ramp.elements[1].color=srgb(c2)
    ad=nt.nodes.new('ShaderNodeMath'); ad.operation='MULTIPLY_ADD'; ad.inputs[1].default_value=.55; ad2=nt.nodes.new('ShaderNodeMath'); ad2.operation='MULTIPLY'; ad2.inputs[1].default_value=.45
    nt.links.new(hi.outputs['Random'],ad2.inputs[0]); nt.links.new(hi.outputs['Intercept'],ad.inputs[0]); nt.links.new(ad2.outputs[0],ad.inputs[2]); nt.links.new(ad.outputs[0],r.inputs[0]); nt.links.new(r.outputs[0],pr(m).inputs['Base Color']); return m

HP={'relax':(.34,.42,.50,.60,.25,.35),'open':(.06,.05,.08,.16,.95,.0),'flat':(.10,.08,.10,.16,.35,.25),'stroke':(.36,.34,.36,.42,.55,.15),'cup':(.55,.55,.58,.62,.15,.45),'point':(.04,1.45,1.55,1.6,.1,.95),'fist':(1.5,1.5,1.5,1.5,0,1.0),'heart':(.20,.18,.22,.30,.45,.20),'hold':(.75,.78,.82,.88,.2,.6)}
class Hand:
    """hangs along -Z, palm faces inward (x=-sx), thumb forward(-Y); pose = 4 finger curls, spread, thumb"""
    def __init__(s,N,material,sx,S):
        s.sx=sx; s.S=S; r=1.0
        s.base=[V(0,y,z) for y,z in((-.0195,-.0440),(-.0065,-.0470),(.0065,-.0455),(.0185,-.0410))]; s.sp=[-.17,-.055,.06,.19]; s.len=[(.0165,.0125,.0105),(.0185,.0140,.0110),(.0172,.0130,.0108),(.0138,.0105,.0095)]; s.rad=[.0074,.0077,.0074,.0066]
        c=[((0,0,.014),(0,0,-.006),.0150,.0158),((0,-.0110,-.018),(0,-.0135,-.040),.0118,.0098),((0,.0,-.018),(0,.0,-.042),.0125,.0100),((0,.0095,-.016),(0,.0130,-.037),.0118,.0092),((-sx*.003,-.0120,-.010),(-sx*.004,-.0190,-.022),.0112,.0098)]
        s.ch=[]
        for b,q,l,rr in zip(s.base,s.sp,s.len,s.rad):
            d=V(0,math.sin(q),-math.cos(q)); P=[b]; [P.append(P[-1]+d*x) for x in l]; s.ch.append(P)
            c+=[(tuple(P[0]+V(0,0,.010)),tuple(P[1]),rr*1.10,rr*1.03),(tuple(P[1]),tuple(P[2]),rr*1.03,rr*.96),(tuple(P[2]),tuple(P[3]),rr*.96,rr*.80)]
        d=nz(V(-sx*.12,-.74,-.66)); P=[V(-sx*.003,-.0165,-.0165)]; [P.append(P[-1]+d*x) for x in(.0155,.0140,.0115)]; s.ch.append(P); s.td=d
        c+=[(tuple(P[0]),tuple(P[1]),.0100,.0088),(tuple(P[1]),tuple(P[2]),.0088,.0084),(tuple(P[2]),tuple(P[3]),.0084,.0068)]
        s.o=blob(N,[(V(*a)*S,V(*b)*S,q*S,w*S) for a,b,q,w in c],material,voxel=.0021*S,smooth=4)
        n=len(s.o.data.vertices); v=np.zeros(n*3); s.o.data.vertices.foreach_get('co',v); s.v=v.reshape(-1,3)/S
        D=[]; T=[]
        for P in s.ch:
            a,b=P[0],P[-1]; L=np.linalg.norm(b-a); dr=(b-a)/L; t=(s.v-a)@dr; q=np.clip(t,-.004,L); D.append(np.linalg.norm(s.v-a-q[:,None]*dr,axis=1)); T.append(t)
        D=np.array(D); w=np.exp(-(D-D.min(0))/.0011); w/=w.sum(0); s.W=[]
        for i,P in enumerate(s.ch):
            t=T[i]; l=np.r_[0,np.cumsum([np.linalg.norm(P[k+1]-P[k]) for k in range(3)])]; f0=ss(-.007,.005,t) if i<4 else ss(-.006,.006,t); f1=ss(l[1]-.0045,l[1]+.0045,t); f2=ss(l[2]-.004,l[2]+.004,t); s.W.append((w[i],f0,f1,f2))
        s.o.data.update()
    def pose(s,c):
        S,sx=s.S,s.sx; out=np.zeros_like(s.v); R3=lambda ax,an: np.array(Matrix.Rotation(an,3,Vector(tuple(ax))))
        for i,P in enumerate(s.ch):
            w,f0,f1,f2=s.W[i]
            if i<4:
                cu=c[i]; ax=(0,1,0); a0=R3(ax,sx*cu*.95)@R3((1,0,0),-(1-c[4])*s.sp[i]*.85); a1=R3(ax,sx*cu*1.05); a2=R3(ax,sx*cu*.75)
            else:
                ax=nz(np.cross(s.td,(-sx,0,.0))); k=c[5]; a0=R3(ax,.75*k)@R3((-sx,0,0),0); a1=R3(ax,.55*k); a2=R3(ax,.55*k)
            x=s.v; x2=P[2]+(x-P[2])@a2.T; y=x+(x2-x)*f2[:,None]; y1=P[1]+(y-P[1])@a1.T; y=y+(y1-y)*f1[:,None]; y0=P[0]+(y-P[0])@a0.T; y=y+(y0-y)*f0[:,None]
            out+=w[:,None]*y
        setv(s.o,out*S)
def handpose(d,breath=0):
    p=d.get('pose'); a=np.array(HP['relax'])
    if p is None: q=float(np.clip(d.get('open',0),0,1)); a=lerp(a,np.array(HP['open']),q)
    elif isinstance(p,str): a=np.array(HP[p])
    else: a=lerp(np.array(HP[p[0]]),np.array(HP[p[1]]),float(np.clip(p[2],0,1)))
    return a+V(.03,.045,.05,.06,.03,.02)*breath

class Person:
    def __init__(s,N): s.N=N; s.parts=[]
    def visible(s,v):
        for o in s.parts: o.hide_render=not v; o.hide_viewport=not v
    def bodyframe(s,p):
        R0=rot(p.get('yaw',0)); root=np.array(p['pos'],float); hips=root+V(0,0,s.hip+p.get('dz',0)); return R0,root,hips
    def _limb(s,o,pts,rad,n=22,m=20,**k):
        P=smoothpath(pts,n); setv(o,tubev(P,np.interp(np.linspace(0,1,n),np.linspace(0,1,len(rad)),rad),m,**k)); setm(o,np.eye(4))
    def update(s,p):
        """p: pos,yaw,dz, lean(fwd),side,twist, head(yaw,pitch,roll), hl,hr (hand targets), fl,fr (feet: pos & pitch), face{}"""
        R0,root,hips=s.bodyframe(p); lean,side,tw=p.get('lean',0),p.get('side',0),p.get('twist',0)
        br=p.get('breath',0)
        n=26; u=np.linspace(0,1,n); T=s.torso
        ang=lean*u; ang2=side*u; dl=T/(n-1); P=np.zeros((n,3))
        for i in range(1,n): P[i]=P[i-1]+dl*nz(V(math.sin(ang2[i]),-math.sin(ang[i]),math.cos(ang[i])))
        s.spine=P
        rx=np.interp(u,s.tu,s.trx)*(1+.02*br*np.sin(u*np.pi)); ry=np.interp(u,s.tu,s.try_)*(1+.05*br*np.sin(u*np.pi))
        th=np.linspace(0,2*np.pi,36,endpoint=False); vs=[]
        for i in range(n):
            R=rot(tw*u[i])@rot(0,-ang[i],0)@np.array(Matrix.Rotation(ang2[i],3,'Y')); sq=np.sign
            c,q=np.cos(th),np.sin(th); vs.append(P[i]+(R@np.stack([c*rx[i],q*ry[i],0*c])).T)
        M=m4(R0,hips); s.M=M; setv(s.body,np.concatenate(vs)); setm(s.body,M)
        Rch=rot(tw)@rot(0,-lean,0)@np.array(Matrix.Rotation(side,3,'Y')); s.Rch=Rch; ch=P[int(n*.86)]
        s.chest=(M@np.r_[P[int(n*.7)]+Rch@V(0,-ry[int(n*.7)],0),1])[:3]
        # head
        hy,hp,hr=p.get('head',(0,0,0)); nb=P[-1]; hd=nb+Rch@V(0,-.012*s.S,s.neck)
        Rh=rot(hy,hp,hr); hc=nb+Rch@V(0,-.006,s.neck*.45)+Rh@V(0,-.012,s.neck*.55+.125*s.fS)
        s._limb(s.neckm,[(M@np.r_[q,1])[:3] for q in (P[-3],lerp(nb,hc,.35),hc+Rh@V(0,.015,-.08*s.fS))],[s.nr*1.25,s.nr,s.nr],8,18)
        H=M@m4(Rh,hc); s.H=H; s.headpos=H[:3,3]; s.face.update(H,p.get('face',{}))
        for o in s.hairs: setm(o,H)
        # arms
        s.handpos=[]
        for i,(sx,key) in enumerate(((-1,'hr'),(1,'hl'))):   # facing -Y: +X is character's left
            sh=ch+Rch@V(sx*s.shw,0,0); tg=p.get(key)
            if tg is None: tg=dict(p=V(sx*(s.shw+.045*s.S),-.02,ch[2]-s.arm*1.82*.5*2+.0))
            t=np.array(tg['p'],float)
            if tg.get('world'): t=(np.linalg.inv(M)@np.r_[t,1])[:3]
            j,e=ik(sh,t,s.arm,s.arm,tg.get('hint',V(sx*.6,.8,-.3)))
            fd=nz(e-j); 
            pts=[ch+Rch@V(sx*s.shw*.45,0,.01*s.S),sh,lerp(sh,j,.5),j,lerp(j,e,.5),e]
            W=[(M@np.r_[q,1])[:3] for q in pts]; cut=s.sleeve
            Pw=smoothpath(W,30); L=np.linspace(0,1,30); k=int(cut*30)
            setv(s.sl[i],s.sleeveV(Pw[:k],i)); setm(s.sl[i],np.eye(4))
            # hand frame: -Z along forearm, with optional rotation
            z=-nz(lerp(fd,nz(np.array(tg.get('dir',fd),float)),tg.get('dw',1.0 if 'dir' in tg else 0)))
            pn=np.array(tg.get('palm',V(-sx,0,0)),float); pn=pn-z*pn.dot(z); pn=nz(pn); xax=-sx*pn; yax=np.cross(z,xax)
            Rhnd=np.stack([xax,yax,z],1); Mh=M@m4(Rhnd,e+z*.004); 
            zw=(M[:3,:3]@z); ew=(M@np.r_[e,1])[:3]; Q=smoothpath(np.vstack([Pw[k-3:-3:2],ew+(M[:3,:3]@(-fd))*.018*s.hs,ew-zw*.004*s.hs]),18); q_=np.linspace(0,1,18)
            rr=np.interp(q_,[0,.25,.7,1],[s.ar*1.16,s.ar*1.18,.0172*s.hs,.0150*s.hs]) if cut<.7 else np.interp(q_,[0,1],[.0172*s.hs,.0150*s.hs]); setv(s.fa[i],tubev(Q,np.c_[rr*.94,rr*1.04],16,ref=(M[:3,:3]@pn))); setm(s.fa[i],np.eye(4))
            h=s.hands[i]; h.pose(handpose(tg,br)); setm(h.o,Mh); s.handpos.append((Mh@V(0,0,-.05*s.hs,1))[:3])
        # legs
        for i,(sx,key) in enumerate(((-1,'fr'),(1,'fl'))):
            f=p.get(key) or dict(p=V(sx*s.hipw,0,0)); fp=np.array(f['p'],float)+V(0,0,s.ank); fp[2]-=0
            t=(np.linalg.inv(M)@np.r_[(fp if f.get('world') else (m4(R0,root)@np.r_[fp,1])[:3]),1])[:3]
            hpj=V(sx*s.hipw,0,-.01*s.S); j,e=ik(hpj,t,s.leg,s.leg,V(sx*.10,-1,.1))
            W=[(M@np.r_[q,1])[:3] for q in (hpj+V(0,0,.05*s.S),hpj,lerp(hpj,j,.5),j,lerp(j,e,.5),e)]
            s._limb(s.lg[i],W,s.lr,26,22)
            setm(s.shoes[i],m4(R0,(M@np.r_[e,1])[:3])@m4(rot(f.get('yaw',0),f.get('pitch',0)),(0,0,0)))
        s.extra(p,M,P,rx,ry,Rch)
    def sleeveV(s,P,i):
        n=len(P); r=np.interp(np.linspace(0,1,n),[0,.08,.25,.6,.9,.97,1],np.array([.9,1.2,1.33,1.18,1.25,1.22,1.0])*s.sr); return tubev(P,r,22)
    def extra(s,*a): pass

def shoe(N,S,c1,c2,sx):
    d=sphere_dirs(40,26)
    def f(d):
        P=d*V(.036,.066,.036); P[:,1]-=.024; P[:,2]=np.maximum(P[:,2],-.018); t=ss(-.02,-.09,P[:,1]); P[:,2]-=t*np.maximum(P[:,2]+.018,0)*.30; P[:,0]*=1+.12*t; return P*S
    o=sphere(N+'shoe',mat(N+'sh',c1,.5),1,40,26,f)
    def f2(d):
        P=d*V(.040,.071,.012); P[:,1]-=.024; P[:,2]=np.clip(P[:,2],-.009,.009)-.022; t=ss(-.02,-.09,P[:,1]); P[:,0]*=1+.12*t; return P*S
    q=sphere(N+'sole',mat(N+'so',c2,.6),1,40,14,f2)
    o.data.materials.append(q.data.materials[0])
    import bmesh
    bm=bmesh.new(); bm.from_mesh(o.data); n=len(bm.faces); bm.from_mesh(q.data); bm.faces.ensure_lookup_table()
    for k in range(n,len(bm.faces)): bm.faces[k].material_index=1
    bm.to_mesh(o.data); bm.free(); bpy.data.objects.remove(q); return o

class Boy(Person):
    def __init__(s):
        super().__init__('Boy'); S=s.S=1.0; s.fS=1.0; s.hip=.40; s.torso=.285; s.neck=.030; s.nr=.036; s.shw=.092; s.arm=.135; s.ar=.0225; s.sr=.034; s.sleeve=.86; s.hs=1.05
        s.hipw=.052; s.leg=.172; s.ank=.036; s.lr=[.060,.062,.056,.046,.044,.045]
        s.tu=[0,.06,.2,.5,.75,.9,.97,1]; s.trx=[.080,.112,.116,.112,.108,.088,.056,.040]; s.try_=[.070,.092,.096,.090,.080,.066,.046,.038]
        skin='#f6c4a2'
        s.face=Face('B',1.0,skin,'#7a4a22','#4a2a17','#2a160d')
        knit=mat('Bknit','#f4ead9',.85,bump=('wave',(0,0,170),.25),Sheen_Weight=.5); s.body=mesh('Bbody',np.zeros((26*36,3)),gridfaces(26,36),knit)
        s.body.data.materials.append(mat('Bst1','#8fcabb',.85,bump=('wave',(0,0,170),.25),Sheen_Weight=.5)); s.body.data.materials.append(mat('Bst2','#f2a98f',.85,bump=('wave',(0,0,170),.25),Sheen_Weight=.5))
        for q in s.body.data.polygons:
            r_=q.index//36
            if q.index<25*36: q.material_index=1 if r_ in(8,9) else 2 if r_ in(11,) else 0
        jean=mat('Bjean','#5b86b0',.8,bump=('noise',260,.3),Sheen_Weight=.3)
        s.neckm=mesh('Bneck',np.zeros((8*18,3)),gridfaces(8,18),s.face.mskin2)
        s.sl=[mesh('Bsl',np.zeros((25*22,3)),gridfaces(25,22),knit) for _ in(0,1)]; s.fa=[mesh('Bfa',np.zeros((18*16,3)),gridfaces(18,16),s.face.mskin2) for _ in(0,1)]
        s.hands=[Hand('Bh',s.face.mskin2,sx,s.hs) for sx in(-1,1)]
        s.lg=[mesh('Blg',np.zeros((26*22,3)),gridfaces(26,22),jean) for _ in(0,1)]
        s.shoes=[shoe('B',1.0,'#fdfdfb','#f3b85a',sx) for sx in(-1,1)]
        rng=np.random.default_rng(4); hm=hairmat('Bhair','#4e2a14','#a5642e')
        s.cur0=curls(1.0,rng).astype(np.float32); s.flat=True; s.hairs=[hair('Bhair',s.cur0,hm,.00082,.00025)]
        def cap(d):
            r=1.0+.035*ss(.30,.55,d[:,2]+.42*np.maximum(d[:,1],-.35)) -.06*ss(.25,.05,d[:,2]+.5*np.maximum(d[:,1],-.4)); return d*V(.163,.158,.172)*(r-.25*ss(-.30,-.55,d[:,2])-.2*ss(.0,-.25,d[:,2])*ss(.3,-.1,d[:,1]))[:,None]
        s.hairs.append(sphere('Bcap',mat('Bcapm','#4a2814',.8),1,64,40,cap))
        s.col=mesh('Bcol',np.zeros((40*12,3)),gridfaces(40,12,cap=False)+[((39*12+j),(39*12+(j+1)%12),(j+1)%12,j) for j in range(12)],knit)
        s.heart=None
        s.parts=[s.body,s.neckm,s.col]+s.sl+s.fa+[h.o for h in s.hands]+s.lg+s.shoes+s.hairs+s.face.parts
    def extra(s,p,M,P,rx,ry,Rch):
        t=np.linspace(0,2*np.pi,40,endpoint=False); c=P[-1]+Rch@V(0,0,-.004)
        ring=c+(Rch@np.stack([np.cos(t)*.050,np.sin(t)*.046-.003,-.007*np.sin(-t)])).T; setv(s.col,tubev(ring,np.full(40,.0125),12,ref=(0,0,1))); setm(s.col,M)

    def press(s,c=None,n=None,r=.075,depth=.006):
        """the curls give way under a hand: c,n = contact point and outward normal in world space"""
        a=s.hairs[0].data
        if c is None:
            if not s.flat: a.attributes['position'].data.foreach_set('vector',s.cur0.ravel()); a.update_tag(); s.flat=True
            return
        Hi=np.linalg.inv(s.H); c=(Hi@np.r_[c,1])[:3]; n=Hi[:3,:3]@n; P=s.cur0; d=P-c.astype(np.float32); h=d@n.astype(np.float32); w=np.exp(-np.maximum((d*d).sum(-1)-h*h,0)/(r*r))*(h>-.09); Q=P-(np.maximum(h+depth,0)*w)[...,None]*n.astype(np.float32); a.attributes['position'].data.foreach_set('vector',Q.astype(np.float32).ravel()); a.update_tag(); s.flat=False

class Mom(Person):
    def __init__(s):
        super().__init__('Mom'); S=s.S=1.35; s.fS=.94; s.hip=.80; s.torso=.44; s.neck=.075; s.nr=.034; s.shw=.122; s.arm=.225; s.ar=.026; s.sr=.036; s.sleeve=.50; s.hs=1.3
        s.hipw=.068; s.leg=.372; s.ank=.036*1.25; s.lr=[.088,.090,.074,.066,.072,.078]
        s.tu=[0,.05,.18,.42,.68,.86,.95,1]; s.trx=[.09,.135,.142,.106,.126,.122,.066,.040]; s.try_=[.075,.108,.110,.082,.104,.080,.050,.038]
        skin='#f7c9a9'; s.face=Face('M',.94,skin,'#4d7a5a','#5a3320','#2a160d',True)
        knit=mat('Mknit','#d9a0ab',.85,bump=('wave',(0,0,150),.2),Sheen_Weight=.6); s.body=mesh('Mbody',np.zeros((26*36,3)),gridfaces(26,36),knit)
        tr=mat('Mtr','#93a5d8',.8,Sheen_Weight=.3)
        s.body.data.materials.append(tr); [setattr(q,'material_index',1) for q in s.body.data.polygons if q.index<9*36]
        s.neckm=mesh('Mneck',np.zeros((8*18,3)),gridfaces(8,18),s.face.mskin2)
        k=int(.5*30); s.sl=[mesh('Msl',np.zeros((k*22,3)),gridfaces(k,22),knit) for _ in(0,1)]; s.fa=[mesh('Mfa',np.zeros((18*16,3)),gridfaces(18,16),s.face.mskin2) for _ in(0,1)]
        s.hands=[Hand('Mh',s.face.mskin2,sx,s.hs) for sx in(-1,1)]
        s.lg=[mesh('Mlg',np.zeros((26*22,3)),gridfaces(26,22),tr) for _ in(0,1)]; s.shoes=[shoe('M',1.25,'#fbf7f2','#ffffff',sx) for sx in(-1,1)]
        # hair: smooth strands swept to a bun
        rng=np.random.default_rng(7); hm=hairmat('Mhair','#5a2f1a','#b9713c'); E=V(.163,.158,.172)*.94; st=[]; bun=V(0,.115,.165)*.94
        while len(st)<7600:
            d=nz(rng.normal(size=3))
            if d[1]<-.30 and d[2]<.50-.35*abs(d[0]): continue
            if d[2]<-.66 or (d[2]<-.05 and d[1]<.12+.25*max(-.05-d[2],0)): continue
            r=d*E; t=np.linspace(0,1,14)[:,None]; q=r*(1-t)+(bun+rng.normal(size=3)*.012)*t; part=(1 if d[0]>-.03 else -1)
            q[:,0]+=part*.020*np.sin(t[:,0]*np.pi)*max(0,d[2]); nr=np.linalg.norm(q/E,axis=1); tgt=1.035+.055*np.sin(t[:,0]*np.pi)*(1+.3*math.sin(9*math.atan2(d[0],d[2])))
            q=q*np.where(t[:,0]<.93,np.maximum(tgt/np.maximum(nr,1e-6),1),1)[:,None]; q[0]=r; st.append(q)
        for _ in range(3000):  # bun: swirls
            a=rng.uniform(0,6.28); ph=rng.uniform(-1.2,1.2); t=np.linspace(0,1.7,14); R=.052+.006*math.sin(ph*9); 
            w=ph+.35*np.sin(t*2+a); q=np.c_[np.cos(a+t*1.6)*np.cos(w),np.sin(a+t*1.6)*np.cos(w),np.sin(w)]*R*(1+.02*rng.normal()); st.append(q@rot(0,.5,0).T+bun+V(0,.012,.016))
        for sx in(-1,1):       # loose face framing locks
            for L,x0,y0 in((.17,.128,-.082),(.12,.146,-.05)):
                for _ in range(130):
                    j=rng.normal(size=3)*.0042; t=np.linspace(0,1,14); st.append(np.c_[sx*(x0+.016*np.sin(t*3.0)-.012*t),y0-.022*np.sin(t*2.6),.085-L*t+.0*t]*.98+j*(1-.95*t**2)[:,None]+np.c_[sx*.022*np.maximum(t-.55,0)**1.5*2.5,0*t,0*t])
        s.hairs=[hair('Mhair',st,hm,.0013,.0007)]
        def cap(d):
            q=d[:,2]+.55*np.maximum(d[:,1],-.45); return d*E*(1+.025*ss(.36,.50,q)-.08*ss(.36,.15,q)-.25*ss(-.62,-.80,d[:,2])-.2*ss(.0,-.25,d[:,2])*ss(.3,-.1,d[:,1]))[:,None]
        s.hairs.append(sphere('Mcap',mat('Mcapm','#55301c',.8),1,64,40,cap)); b=sphere('Mbun',s.hairs[-1].data.materials[0],.047); b.data.transform(Matrix.Translation(bun+V(0,.012,.016))); s.hairs.append(b)
        er=mat('Mear','#ffe9b8',.15,Metallic=1.0); s.ear=[sphere('Mearr',er,.0075) for _ in(0,1)]
        s.apm=mat('Mapr','#fbf6ea',.85,bump=('noise',220,.2),Sheen_Weight=.3); s.apn,s.apm_=22,22
        s.ap=mesh('Mapron',np.zeros((44*22,3)),gridfaces(44,22,closed=False),s.apm); s.ap.data.materials.append(mat('Mtrim','#e79aa6',.8,Sheen_Weight=.4)); s.ap.data.materials.append(mat('Mpock','#f3e6d6',.85,bump=('noise',220,.2)))
        for q in s.ap.data.polygons:
            r_,c_=q.index//21,q.index%21
            if q.index<43*21: q.material_index=1 if r_ in(0,41) or (r_==22 and 5<=c_<=15) else 2 if 23<=r_<=29 and 5<=c_<=15 else 0
        sd=s.ap.modifiers.new('s','SOLIDIFY'); sd.thickness=.004
        s.belt=mesh('Mbelt',np.zeros((40*8,3)),gridfaces(40,8,cap=False)+[((39*8+j),(39*8+(j+1)%8),(j+1)%8,j) for j in range(8)],s.apm)
        s.strap=[mesh('Mstrap',np.zeros((16*8,3)),gridfaces(16,8),s.apm) for _ in(0,1)]
        s.parts=[s.body,s.neckm,s.ap,s.belt]+s.strap+s.ear+s.sl+s.fa+[h.o for h in s.hands]+s.lg+s.shoes+s.hairs+s.face.parts
    def sleeveV(s,P,i): 
        n=len(P); return tubev(P,np.interp(np.linspace(0,1,n),[0,.12,.35,.7,.97,1],np.array([.75,1.05,1.17,1.16,1.20,1.10])*s.sr),22)
    def extra(s,p,M,P,rx,ry,Rch):
        n=len(P); w=int(n*.40); sway=p.get('sway',0); lean=p.get('lean',0); V_=[]
        # bib (top -> waist)
        for k in range(44):
            t=k/43
            if t<.36: a=t/.36; i=lerp(n*.80,n*.40,a); hw=lerp(.52,1.12,a**1.3)
            else: a=(t-.36)/.64; i=n*.40*(1-min(a*2.0,1)); hw=1.12+.12*min(a*2,1)
            i0=int(i); fr=i-i0; c=lerp(P[i0],P[min(i0+1,n-1)],fr); RX=lerp(rx[i0],rx[min(i0+1,n-1)],fr); RY=lerp(ry[i0],ry[min(i0+1,n-1)],fr); dz=0; ex=.007; ox=0; oy=0
            if t>=.36:
                RX=max(RX,.128+.028*a); RY=max(RY,.102+.012*a); q=max(a-.5,0); dz=-.62*q; ex+=.012*a+.030*a*q; ox=sway*q*.16; oy=-.05*abs(sway)*q-.38*min(max(-p.get('dz',0)-.02,0),.42)*a
            th=np.linspace(-hw,hw,22); fold=(.006*np.sin(th*7+1)*max(t-.36,0)*2)
            pt=np.c_[np.sin(th)*(RX+ex+fold)+ox,-np.cos(th)*(RY+ex+fold)+oy,np.full(22,dz)]
            R=rot(p.get('twist',0)*(i/n))@rot(0,-lean*i/n,0); V_.append(c+(R@pt.T).T)
        setv(s.ap,np.concatenate(V_)); setm(s.ap,M)
        th=np.linspace(0,2*np.pi,40,endpoint=False); i=int(n*.40); R=rot(p.get('twist',0)*.4)@rot(0,-lean*.4,0)
        setv(s.belt,tubev(P[i]+(R@np.stack([np.cos(th)*(rx[i]+.008),np.sin(th)*(ry[i]+.008),0*th])).T,np.c_[np.full(40,.016),np.full(40,.005)][:,::-1],8,ref=(0,0,1))); setm(s.belt,M)
        for k,sx in enumerate((-1,1)):
            i=int(n*.80); a=P[i]+Rch@V(sx*np.sin(.5)*rx[i],-np.cos(.5)*(ry[i]+.010),0); b=P[-3]+Rch@V(sx*.066,-.012,.018); c=P[-3]+Rch@V(sx*.040,.055,.004)
            setv(s.strap[k],tubev(smoothpath([a,lerp(a,b,.5)+Rch@V(0,-.018,.012),b,c],16),np.c_[np.full(16,.010),np.full(16,.004)],8,ref=(0,-1,0))); setm(s.strap[k],M)
        for k,sx in enumerate((-1,1)): setm(s.ear[k],s.H@m4(np.eye(3),V(sx*.160,-.002,-.052)*.94))
