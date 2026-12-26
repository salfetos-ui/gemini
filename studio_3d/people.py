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
        # eyes ------------------------------------------------------------
        s.er=(.053 if not female else .049)*S; s.epos=[V(x*(.064),-.1115,-.004)*S for x in(-1,1)]; s.esc=V(.92,.62,1.14 if not female else 1.04)
        em=mat(N+'eye',rough=.08,Coat_Weight=1.0); nt=em.node_tree; P=pr(em)
        tc=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'],sp.inputs[0])
        cx=nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(sp.outputs[0],cx.inputs[0]); nt.links.new(sp.outputs[2],cx.inputs[1])
        ln=nt.nodes.new('ShaderNodeVectorMath'); ln.operation='LENGTH'; nt.links.new(cx.outputs[0],ln.inputs[0])
        dv=nt.nodes.new('ShaderNodeMath'); dv.operation='DIVIDE'; dv.inputs[1].default_value=s.er; nt.links.new(ln.outputs['Value'],dv.inputs[0])
        cr=nt.nodes.new('ShaderNodeValToRGB'); e=cr.color_ramp.elements
        ic=np.array(srgb(iris))[:3]; stops=[(0,(.004,.003,.004)),(.29,(.004,.003,.004)),(.33,ic*.45),(.52,ic*1.5),(.60,ic*.8),(.655,ic*.12),(.69,(.80,.80,.83)),(1,(.82,.80,.82))]
        while len(e)<len(stops): e.new(.5)
        for el,(p,c) in zip(e,stops): el.position=p; el.color=(*np.clip(c,0,1),1)
        nt.links.new(dv.outputs[0],cr.inputs[0]); nt.links.new(cr.outputs[0],P.inputs['Base Color'])
        # inner light in lower iris
        ga=nt.nodes.new('ShaderNodeMapRange'); ga.inputs[1].default_value=.25*s.er; ga.inputs[2].default_value=-.5*s.er; ga.inputs[3].default_value=.0; ga.inputs[4].default_value=.55
        nt.links.new(sp.outputs[2],ga.inputs[0]); nt.links.new(cr.outputs[0],P.inputs['Emission Color']); 
        fr=nt.nodes.new('ShaderNodeMath'); fr.operation='LESS_THAN'; fr.inputs[1].default_value=.66; nt.links.new(dv.outputs[0],fr.inputs[0])
        mu=nt.nodes.new('ShaderNodeMath'); mu.operation='MULTIPLY'; nt.links.new(fr.outputs[0],mu.inputs[0]); nt.links.new(ga.outputs[0],mu.inputs[1]); nt.links.new(mu.outputs[0],P.inputs['Emission Strength'])
        s.eyem=em; hl=glow(N+'hl','#ffffff',2.2); lm=mat(N+'lash',lash,.6); lidm=mat(N+'lid',skin,.5,Subsurface_Weight=.0,Subsurface_Scale=.01)
        s.eyes=[]; 
        for i in range(2):
            b=sphere(N+'ball',em,s.er,48,32); b.parent=link(bpy.data.objects.new('eyeE',None))
            h1=sphere(N+'h1',hl,s.er*.17,16,10); h2=sphere(N+'h2',hl,s.er*.08,12,8)
            # lids: spherical shells, pole on X axis
            n,m=26,20
            up=mesh(N+'lidU',np.zeros((n*m,3)),gridfaces(n,m,closed=False),lidm); lo=mesh(N+'lidL',np.zeros((n*m,3)),gridfaces(n,m,closed=False),lidm)
            la=mesh(N+'lash',np.zeros((26*8,3)),gridfaces(26,8),lm)
            s.eyes.append((b,h1,h2,up,lo,la))
        bm=mat(N+'brow',brow,.7); s.brows=[mesh(N+'brow',np.zeros((14*10,3)),gridfaces(14,10),bm) for _ in(0,1)]
        # mouth -----------------------------------------------------------
        s.mn,s.mm=30,72; s.mouthm=mat(N+'mouth',rough=.35,vcol=True)
        v=np.zeros((s.mn*s.mm,3)); s.mouth=mesh(N+'mouth',v,gridfaces(s.mn,s.mm,cap=False),s.mouthm)
        s.lip=mesh(N+'lip',np.zeros((49*8,3)),gridfaces(49,8,cap=False),mat(N+'lipm','#c4565c' if female else '#c96a5e',.4))
        s.parts=[s.head,s.mouth,s.lip]+[e for e,_ in s.ears]+[x for e in s.eyes for x in e]+s.brows
    def shape(s,jaw,smile):
        d=s.d; x,y,z=d.T; f=s.fem
        X=x*.163; Y=y*.158; Z=z*.172
        low=ss(.05,-.95,z); X=X*(1-(.27 if f else .24)*low); Y=Y*(1-.10*low)
        P=np.c_[X,Y,Z]
        for sx in(-1,1):
            P+=d*(.012 if f else .019)*(1+.5*smile)*g(d,(sx*.52,-.78,-.36+.08*smile),.24)[:,None]
            P-=d*.017*g(d,(sx*.46,-.88,.0),.21)[:,None]
        P+=V(0,-1,.18)*((.026 if f else .029)*g(d,(0,-1,-.20),.080)+.006*g(d,(0,-1,.02),.09))[:,None]
        P+=V(0,-.7,-.5)*(.014*g(d,(0,-.74,-.78),.2))[:,None]
        P[:,2]-=jaw*.026*ss(-.32,-.75,z)*ss(.5,-.2,y)
        return P*s.S
    def lidshell(s,a0,a1,r,n=26,m=20,arch=0):
        """angles measured from forward(-Y) upward, shell between a0..a1"""
        t=np.linspace(.02,np.pi-.02,n)[:,None]; w=np.sin(t)
        A0=a0*(.35+.65*w)-arch*(1-w) if np.isscalar(a0) else a0
        a=A0+(a1-A0)*np.linspace(0,1,m)[None,:]
        x=-np.cos(t)*np.ones_like(a); return np.stack([x*r,-w*np.cos(a)*r,w*np.sin(a)*r],-1).reshape(-1,3)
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
        Hi=np.linalg.inv(H); gz=p.get('gaze'); ref=None
        for i,(b,h1,h2,up,lo,la) in enumerate(s.eyes):
            c=s.epos[i]; sx=(-1,1)[i]
            if gz is not None:
                q=(Hi@np.r_[gz,1])[:3]-(s.epos[0]+s.epos[1])/2; q=q*V(1,1,1); yaw=math.atan2(q[0],-q[1]); pit=math.atan2(q[2],math.hypot(q[0],q[1]))
                yaw=np.clip(yaw,-.55,.55); pit=np.clip(pit,-.42,.38)
            else: yaw=p.get('gx',0); pit=p.get('gz',0)
            E=H@m4(rot(sx*.30),c)@m4(np.eye(3),(0,0,0),s.esc)
            setm(b.parent,E); b.matrix_basis=Matrix(m4(rot(yaw-sx*.25,pit),(0,0,0)).tolist())
            for h,(ax,az) in((h1,(.27,.34)),(h2,(-.24,-.26))):
                dd=nz(V(ax+math.sin(yaw-sx*.25)*.75,-1,az+math.sin(pit)*.75)); setm(h,E@m4(np.eye(3),dd*s.er*(.93 if h is h1 else .97),(1,)*3 if bl<.45 else (1e-4,)*3))
            cl=np.clip(bl,0,1); sq=.22*max(sm-.5,0)+p.get('squint',0)
            aU=lerp(.80-.35*p.get('sleepy',0)+.10*max(br,0)+p.get('lid',0),-.16,cl); aL=lerp(-.86,-.22,cl)+sq
            aL=min(aL,aU-.05); aU=np.array(aU); setv(up,s.lidshell(float(aU),2.0,s.er*1.045)); setv(lo,s.lidshell(float(aL),-2.0,s.er*1.04))
            setm(up,E); setm(lo,E)
            t=np.linspace(.10,np.pi-.10,26); w=np.sin(t); a=float(aU)*(.35+.65*w); r=s.er*1.065
            path=np.c_[-np.cos(t)*r,-w*np.cos(a)*r,w*np.sin(a)*r]
            out=(t if sx<0 else np.pi-t); wing=ss(1.0,.1,out)*(.18 if s.fem else .07)*s.er
            path[:,2]+=wing*.6; path[:,0]+=sx*wing
            setv(la,tubev(path,s.er*(.075 if s.fem else .05)*(np.sin(np.linspace(.25,2.9,26)))**.6,8)); setm(la,E)
            # brows
            u=np.linspace(-1,1,14); bx=sx*(.063+u*.034)*S; bz=(.078+.020*br+.010*(1-u*u)-(.012*ba)*u-.004*u)*S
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
        i=(np.arange(49)*s.mm//48)%s.mm; ring=surf(ox[i],oz[i],.0012*S); lw=(.0030 if s.fem else .0020)*S*(.55+.45*np.abs(sn[i]))
        setv(s.lip,tubev(ring,lw,8)); setm(s.lip,H)

def curls(S,rng,n=430,per=64,k=16,hairline=None):
    out=[]; i=0
    while i<n:
        d=nz(rng.normal(size=3)); 
        if d[2]<.0 and d[1]<.25: continue
        if d[1]<-.40 and d[2]<.47: continue
        if d[2]<-.45 : continue
        i+=1; N=nz(d*V(1,1,1)); root=d*V(.160,.156,.170)*S
        side=nz(np.cross(N,nz(rng.normal(size=3)))); L=rng.uniform(.06,.095)*S; tu=rng.uniform(1.1,1.7); ra=rng.uniform(.014,.021)*S; ph=rng.uniform(0,6.28); hand=rng.choice([-1,1])
        t=np.linspace(0,1,k); fwd=V(0,-.95,-.25) if d[2]>.45 and d[1]<.2 else V(0,0,0)
        ax=nz(N*.75+side*.55+fwd+V(0,0,-.25)); e1=nz(np.cross(ax,(0.1,.2,1))); e2=np.cross(ax,e1)
        for _ in range(per):
            j=rng.normal(size=3)*.0045*S; q=ph+rng.normal()*.18; rr=ra*(1+rng.normal()*.10); a=q+hand*tu*2*np.pi*t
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

def hand(N,material,sx,S,curl=.35):
    """hand hangs along -Z, palm faces inward (x=-sx), thumb forward(-Y)"""
    c=[((0,0,.012),(0,0,-.022),.0172,.020),((0,-.010,-.028),(0,.010,-.028),.017,.017)]
    for i,(y,l) in enumerate([(-.0175,.030),(-.006,.035),(.006,.033),(.0165,.026)]):
        b=V(0,y,-.040); k=curl*(1+.12*i); m=b+V(-sx*math.sin(k*.6),y*.18,-math.cos(k*.6))*l*.6; e=m+V(-sx*math.sin(k*1.6),y*.12,-math.cos(k*1.6))*l*.6
        c+= [(b,m,.0088,.0082),(m,e,.0082,.0068)]
    c+= [((0,-.012,-.014),(-sx*.006,-.031,-.030),.0100,.0088),((-sx*.006,-.031,-.030),(-sx*.010,-.035,-.045),.0088,.0070)]
    return blob(N,[(V(*a)*S,V(*b)*S,r*S,q*S) for a,b,r,q in c],material,voxel=.0032*S,smooth=5)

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
            Q=smoothpath(Pw[k-3:],40); cl=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]; q_=np.linspace(0,cl[-1]-.0095*s.hs,14); Q=np.stack([np.interp(q_,cl,Q[:,c]) for c in range(3)],1); setv(s.fa[i],tubev(Q,np.linspace(s.ar*1.08,.0162*s.hs,14),16)); setm(s.fa[i],np.eye(4))
            # hand frame: -Z along forearm, with optional rotation
            z=-nz(lerp(fd,nz(np.array(tg.get('dir',fd),float)),tg.get('dw',1.0 if 'dir' in tg else 0)))
            pn=np.array(tg.get('palm',V(-sx,0,0)),float); pn=pn-z*pn.dot(z); pn=nz(pn); xax=-sx*pn; yax=np.cross(z,xax)
            Rhnd=np.stack([xax,yax,z],1); Mh=M@m4(Rhnd,e+z*.004); 
            op=tg.get('open',0)>.5
            a,b=s.hands[i]; a.hide_render=op; b.hide_render=not op; setm(a,Mh); setm(b,Mh); s.handpos.append((Mh@V(0,0,-.05*s.hs,1))[:3])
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
        jean=mat('Bjean','#5b86b0',.8,bump=('noise',260,.3),Sheen_Weight=.3)
        s.neckm=mesh('Bneck',np.zeros((8*18,3)),gridfaces(8,18),s.face.mskin2)
        s.sl=[mesh('Bsl',np.zeros((25*22,3)),gridfaces(25,22),knit) for _ in(0,1)]; s.fa=[mesh('Bfa',np.zeros((14*16,3)),gridfaces(14,16),s.face.mskin2) for _ in(0,1)]
        s.hands=[(hand('Bh',s.face.mskin2,sx,s.hs),hand('BhO',s.face.mskin2,sx,s.hs,.06)) for sx in(-1,1)]
        s.lg=[mesh('Blg',np.zeros((26*22,3)),gridfaces(26,22),jean) for _ in(0,1)]
        s.shoes=[shoe('B',1.0,'#fdfdfb','#f3b85a',sx) for sx in(-1,1)]
        rng=np.random.default_rng(4); hm=hairmat('Bhair','#4e2a14','#a5642e')
        s.hairs=[hair('Bhair',curls(1.0,rng),hm,.0010,.0004)]
        def cap(d):
            r=1.0+.035*ss(.30,.55,d[:,2]+.42*np.maximum(d[:,1],-.35)) -.06*ss(.25,.05,d[:,2]+.5*np.maximum(d[:,1],-.4)); return d*V(.163,.158,.172)*(r-.25*ss(-.30,-.55,d[:,2])-.2*ss(.0,-.25,d[:,2])*ss(.3,-.1,d[:,1]))[:,None]
        s.hairs.append(sphere('Bcap',mat('Bcapm','#4a2814',.8),1,64,40,cap))
        s.col=mesh('Bcol',np.zeros((40*12,3)),gridfaces(40,12,cap=False)+[((39*12+j),(39*12+(j+1)%12),(j+1)%12,j) for j in range(12)],knit)
        s.heart=None
        s.parts=[s.body,s.neckm,s.col]+s.sl+s.fa+[x for h in s.hands for x in h]+s.lg+s.shoes+s.hairs+s.face.parts
    def extra(s,p,M,P,rx,ry,Rch):
        t=np.linspace(0,2*np.pi,40,endpoint=False); c=P[-1]+Rch@V(0,0,-.004)
        ring=c+(Rch@np.stack([np.cos(t)*.050,np.sin(t)*.046-.003,-.007*np.sin(-t)])).T; setv(s.col,tubev(ring,np.full(40,.0125),12,ref=(0,0,1))); setm(s.col,M)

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
        k=int(.5*30); s.sl=[mesh('Msl',np.zeros((k*22,3)),gridfaces(k,22),knit) for _ in(0,1)]; s.fa=[mesh('Mfa',np.zeros((14*16,3)),gridfaces(14,16),s.face.mskin2) for _ in(0,1)]
        s.hands=[(hand('Mh',s.face.mskin2,sx,s.hs),hand('MhO',s.face.mskin2,sx,s.hs,.06)) for sx in(-1,1)]
        s.lg=[mesh('Mlg',np.zeros((26*22,3)),gridfaces(26,22),tr) for _ in(0,1)]; s.shoes=[shoe('M',1.25,'#fbf7f2','#ffffff',sx) for sx in(-1,1)]
        # hair: smooth strands swept to a bun
        rng=np.random.default_rng(7); hm=hairmat('Mhair','#5a2f1a','#b9713c'); E=V(.163,.158,.172)*.94; st=[]; bun=V(0,.115,.165)*.94
        while len(st)<5200:
            d=nz(rng.normal(size=3))
            if d[1]<-.30 and d[2]<.50-.35*abs(d[0]): continue
            if d[2]<-.30 or (d[2]<-.05 and d[1]<.12): continue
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
            q=d[:,2]+.55*np.maximum(d[:,1],-.45); return d*E*(1+.025*ss(.36,.50,q)-.08*ss(.36,.15,q)-.25*ss(-.30,-.55,d[:,2])-.2*ss(.0,-.25,d[:,2])*ss(.3,-.1,d[:,1]))[:,None]
        s.hairs.append(sphere('Mcap',mat('Mcapm','#55301c',.8),1,64,40,cap)); b=sphere('Mbun',s.hairs[-1].data.materials[0],.047); b.data.transform(Matrix.Translation(bun+V(0,.012,.016))); s.hairs.append(b)
        er=mat('Mear','#ffe9b8',.15,Metallic=1.0); s.ear=[sphere('Mearr',er,.0075) for _ in(0,1)]
        s.apm=mat('Mapr','#fbf6ea',.85,bump=('noise',220,.2),Sheen_Weight=.3); s.apn,s.apm_=22,22
        s.ap=mesh('Mapron',np.zeros((44*22,3)),gridfaces(44,22,closed=False),s.apm); sd=s.ap.modifiers.new('s','SOLIDIFY'); sd.thickness=.004
        s.belt=mesh('Mbelt',np.zeros((40*8,3)),gridfaces(40,8,cap=False)+[((39*8+j),(39*8+(j+1)%8),(j+1)%8,j) for j in range(8)],s.apm)
        s.strap=[mesh('Mstrap',np.zeros((16*8,3)),gridfaces(16,8),s.apm) for _ in(0,1)]
        s.parts=[s.body,s.neckm,s.ap,s.belt]+s.strap+s.ear+s.sl+s.fa+[x for h in s.hands for x in h]+s.lg+s.shoes+s.hairs+s.face.parts
    def sleeveV(s,P,i): 
        n=len(P); return tubev(P,np.interp(np.linspace(0,1,n),[0,.12,.35,.7,1],np.array([.7,1.15,1.42,1.35,1.3])*s.sr),22)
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
