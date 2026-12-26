"""White dove with articulated feathered wings, and the story-telling bear."""
import os
from lib import *
from people import hairmat,g
from scipy.ndimage import gaussian_filter1d as gf

def feather(L,W,n=9):
    """flat feather along +X, width along Y, slight curve; returns verts"""
    t=np.linspace(0,1,n); w=W*np.sqrt(np.clip(np.sin(np.pi*(t*.86+.10)),0,1))*np.where(t>.97,.35,1); v=[]
    for k in np.linspace(-1,1,5): v.append(np.c_[t*L,k*w,.10*W*(1-k*k)-.05*L*t*t])
    return np.stack(v,1).reshape(-1,3)
FF=gridfaces(9,5,closed=False)
def feathers_obj(name,n,m): 
    return mesh(name,np.zeros((n*45,3)),[tuple(np.array(q)+i*45) for i in range(n) for q in FF],m)

def Rh0(sx): return nz(V(sx*math.cos(.40),-math.sin(.40),.20))

class Dove:
    """length ~0.36, faces -Y, origin at feet"""
    def __init__(s,scale=1.0):
        s.k=scale
        s.m=mat('Dw','#fbfaff',.42,emit=.09,emit_color='#fff1e4',Sheen_Weight=.6,Coat_Weight=.25,Thin_Film_Thickness=420,Thin_Film_IOR=1.35,Subsurface_Weight=.15,Subsurface_Scale=.02)
        s.mf=mat('Df','#ffffff',.38,emit=.10,emit_color='#fff3ea',Sheen_Weight=.5,Thin_Film_Thickness=480,Thin_Film_IOR=1.4)
        s.beakm=mat('Dbk','#f2a99a',.35); s.footm=mat('Dft','#ee8f86',.45)
        s.body=mesh('Dbody',np.zeros((40*40,3)),gridfaces(40,40),s.m)
        s.bu=mesh('DbkU',np.zeros((12*12,3)),gridfaces(12,12),s.beakm); s.bl=mesh('DbkL',np.zeros((12*12,3)),gridfaces(12,12),s.beakm)
        # eyes: transparent sky blue
        em=mat('Deye',rough=.04,Coat_Weight=1.0); nt=em.node_tree; P=pr(em); s.er=.0142
        tc=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'],sp.inputs[0])
        cx=nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(sp.outputs[1],cx.inputs[0]); nt.links.new(sp.outputs[2],cx.inputs[1])
        ln=nt.nodes.new('ShaderNodeVectorMath'); ln.operation='LENGTH'; nt.links.new(cx.outputs[0],ln.inputs[0]); dv=nt.nodes.new('ShaderNodeMath'); dv.operation='DIVIDE'; dv.inputs[1].default_value=s.er; nt.links.new(ln.outputs['Value'],dv.inputs[0])
        cr=nt.nodes.new('ShaderNodeValToRGB'); e=cr.color_ramp.elements; st=[(0,'#02060f'),(.34,'#030a18'),(.40,'#1f6fc4'),(.60,'#6fc6ff'),(.80,'#c9f1ff'),(.90,'#3a86cf'),(1,'#1a3a66')]
        while len(e)<len(st): e.new(.5)
        for el,(p,c) in zip(e,st): el.position=p; el.color=srgb(c)
        nt.links.new(dv.outputs[0],cr.inputs[0]); nt.links.new(cr.outputs[0],P.inputs['Base Color']); nt.links.new(cr.outputs[0],P.inputs['Emission Color']); P.inputs['Emission Strength'].default_value=.55; s.eyem=em
        hl=glow('Dhl','#ffffff',2.5); s.lidm=mat('Dlid','#fdf3f3',.5); s.eyes=[]
        for i in(0,1):
            s.eyes.append((sphere('Deb',em,s.er,32,20),sphere('Dh',hl,s.er*.17,12,8),sphere('Dh2',hl,s.er*.09,10,6),mesh('DlU',np.zeros((22*14,3)),gridfaces(22,14,closed=False),s.lidm),mesh('Dring',np.zeros((37*8,3)),gridfaces(37,8,cap=False),mat('Dr','#f3e9f2',.5))))
        # tail fan
        s.nt=17; s.tail=feathers_obj('Dtail',s.nt,s.mf)
        # wings: 10 primaries, 9 secondaries, coverts rows
        s.rows=[('P',11),('S',10),('C1',17),('C2',15),('C3',12)]
        s.nw=sum(n for _,n in s.rows); s.wings=[feathers_obj('Dwing',s.nw,s.mf) for _ in(0,1)]; s.arms=[mesh('Darm',np.zeros((14*14,3)),gridfaces(14,14),s.m) for _ in(0,1)]
        # down: short body plumage strands
        rng=np.random.default_rng(1); s.dn=34000; s.di=rng.uniform(1.2,38.7,s.dn); s.dj=rng.uniform(0,40,s.dn); s.dl=rng.uniform(.6,1.25,s.dn); s.dr=rng.normal(size=(s.dn,3))*.22
        s.dm=mat('Ddown','#ffffff',.6,emit=.09,emit_color='#fff1e4',Sheen_Weight=.4); s.down=hair('Ddownh',np.random.rand(s.dn,4,3),s.dm,.00065,.0002)
        s.feet=[]
        for sx in(-1,1):
            c=[((0,0,.055),(0,0,.006),.0042,.0036)]+[((0,0,.005),(math.sin(a)*.034,-math.cos(a)*.034,.004),.0040,.0028) for a in(-.55,0,.55)]+[((0,0,.005),(0,.022,.004),.0038,.0026)]
            s.feet.append(blob('Dfoot',c,s.footm,voxel=.0014,smooth=3))
        s.parts=[s.body,s.down,s.bu,s.bl,s.tail]+s.wings+s.arms+s.feet+[x for e in s.eyes for x in e]
    def downup(s,bv,M):
        G=bv.reshape(40,40,3); i=s.di.astype(int); fi=(s.di-i)[:,None]; j=s.dj.astype(int); fj=(s.dj-j)[:,None]; j2=(j+1)%40
        a,b,c,d=G[i,j],G[i,j2],G[i+1,j],G[i+1,j2]; P=(a*(1-fj)+b*fj)*(1-fi)+(c*(1-fj)+d*fj)*fi
        back=nz(a-c); N=nz(np.cross(b-a+1e-7,c-a)); ctr=G[i].mean(1); N*=np.sign((N*(P-ctr)).sum(1))[:,None]
        L=(np.interp(s.di,[0,14,24,30,39],[.018,.017,.012,.0085,.0080])*s.dl)[:,None]
        t=np.array([0,.33,.66,1.0]); S=P[:,None]+L[:,None]*(N[:,None]*(t*.34*(1-.5*t))[None,:,None]+(back+s.dr)[:,None]*(t**1.3*.85)[None,:,None])
        S=np.where((np.linalg.norm(S-s.ec[0],axis=2).min(1)<.0192)[:,None,None]|(np.linalg.norm(S-s.ec[1],axis=2).min(1)<.0192)[:,None,None],P[:,None]*0+ctr[:,None],S); s.down.data.attributes['position'].data.foreach_set('vector',S.astype(np.float32).ravel()); s.down.data.update_tag(); setm(s.down,M)
    def visible(s,v):
        for o in s.parts: o.hide_render=not v; o.hide_viewport=not v
    def update(s,p):
        """pos,yaw,pitch(body, +nose up), head(yaw,pitch,roll), spread 0..1 (wings), flap(-1..1), fan 0..1, beak 0..1, blink, feet(1 stand/0 tucked), breath, puff"""
        k=s.k; M=m4(rot(p.get('yaw',0),0,p.get('roll',0)),p['pos'],(k,)*3); hy,hp,hr=p.get('head',(0,0,0)); br=p.get('breath',0); pit=p.get('pitch',0)
        B=rot(0,pit+.0); pivot=V(0,0,.11)
        def bt(q): return (B@(np.asarray(q)-pivot).T).T+pivot
        # body axis: tail base -> belly -> chest -> neck -> head
        hc=V(0,-.092,.262)+V(0,.0,.006)*br; Rh=rot(hy,hp,hr)
        ax=bt([(0,.150,.078),(0,.100,.092),(0,.04,.103),(0,-.030,.125),(0,-.068,.165),(0,-.080,.205)]); hcw=bt([hc])[0]
        A=np.vstack([ax,[hcw+Rh@V(0,.012,-.014),hcw+Rh@V(0,-.004,.008),hcw+Rh@V(0,-.018,.031)]])
        rr=np.array([.012,.040,.066,.077,.064,.045,.0425,.041,.004]); rr[2:5]*=1+.03*br+.10*p.get('puff',0)
        n=40; P=smoothpath(A,n); P[1:-4]=gf(P,2.2,axis=0,mode='nearest')[1:-4]; u=np.linspace(0,1,n); R=np.maximum(np.interp(u,np.linspace(0,1,9),rr),0)
        R=gf(R,1.5,mode='nearest'); 
        # head part explicit: ellipsoid
        bv=tubev(P,np.c_[R*1.0,R],40,ref=(0,0,1)); setv(s.body,bv); setm(s.body,M); s.ec=[hcw+Rh@(Rh0(sx)*.0290+V(0,-.001,.004)) for sx in(-1,1)]; s.downup(bv,M); H=m4(Rh,hcw); s.H=M@H; s.headpos=s.H[:3,3]
        s.heart=(M@np.r_[bt([(0,-.085,.135)])[0],1])[:3]
        # beak
        o=p.get('beak',0); t=np.linspace(0,1,12)
        U=np.c_[0*t,-.032-.029*t,-.0025+.004*np.sin(t*2.2)-.007*t**2.2]; setv(s.bu,tubev(U,np.c_[.0095*(1-t)**.62+.0006,.0072*(1-t)**.62+.0006],12,ref=(0,0,1))); setm(s.bu,M@H@m4(rot(0,.10*o),(0,0,0)))
        tl=t*.90; zu=-.0025+.004*np.sin(tl*2.2)-.007*tl**2.2; ru=.0072*(1-tl)**.62+.0006; L=np.c_[0*t,-.030-.026*t,zu-ru*.78-.0006]; setv(s.bl,tubev(L,np.c_[.0080*(1-t)**.6+.0005,.0040*(1-t)**.6+.0005],12,ref=(0,0,1))); setm(s.bl,M@H@m4(rot(0,-.42*o),(0,0,-.001*o)))
        # eyes
        bl=p.get('blink',0)
        for i,sx in enumerate((-1,1)):
            c=Rh0(sx)*.0296+V(0,.0002,.0032); eb,h1,h2,lu,rg=s.eyes[i]; E=M@H@m4(rot(-sx*.42,0,0)@np.array(Matrix.Rotation(-sx*.16,3,'Y')),c)
            Q=m4(np.eye(3),(0,0,0),(.62,1,1)); setm(eb,E@Q)
            for h,(a,b) in((h1,(-.36,.36)),(h2,(.30,-.25))): dd=nz(V(sx,a,b)); setm(h,E@Q@m4(np.eye(3),dd*s.er*.96,(1,)*3 if bl<.45 else (1e-4,)*3))
            th=np.linspace(.03,np.pi-.03,22)[:,None]; w=np.sin(th); a0=lerp(1.18,-.75,bl)*(.4+.6*w); a=a0+(2.2-a0)*np.linspace(0,1,14)[None]; r=s.er*1.06
            vv=np.stack([sx*w*np.cos(a)*r*.66,-np.cos(th)*np.ones_like(a)*r,w*np.sin(a)*r],-1).reshape(-1,3); setv(lu,vv); setm(lu,E)
            tt=np.linspace(0,2*np.pi,37); setv(rg,tubev(np.c_[np.full(37,sx*.0022),np.cos(tt)*s.er*1.0,np.sin(tt)*s.er*.97],.0011,8,ref=(1,0,0))); setm(rg,E)
        # tail
        fan=p.get('fan',.15); vs=[]; tb=bt([(0,.128,.086)])[0]
        for i in range(s.nt):
            a=(i-(s.nt-1)/2)/((s.nt-1)/2); ang=a*lerp(.13,1.15,fan); F=feather((.150+.03*p.get('show',0))*(1-.10*a*a)*lerp(1,1.12,fan),.0165); el=lerp(-.10,.42,fan)+1.5*p.get('show',0)*fan
            X=B@nz(V(math.sin(ang),math.cos(ang),el*math.cos(ang)-.0*abs(a))); Z=nz(B@V(0,-el,1)-X*(B@V(0,-el,1)).dot(X)); Y=np.cross(Z,X); vs.append(tb+V(a*.012,0,.004+.0012*(8-abs(i-8)))+F@np.stack([X,Y,Z]))
        setv(s.tail,np.concatenate(vs)); setm(s.tail,M)
        # wings
        sp=p.get('spread',0); fl=p.get('flap',0)
        for w,sx in enumerate((-1,1)):
            sh=bt([(sx*.052,-.040,.165)])[0]
            # skeleton in spread pose: x outwards, raised by flap
            up=lerp(.0,1,sp)*fl; e1=.30+up*.9; e2=.30+up*1.05-.22*max(-fl,0); 
            Sp=[V(0,0,0)]; Sp.append(Sp[0]+.075*nz(V(sx*math.cos(e1),.18,math.sin(e1)))); Sp.append(Sp[1]+.095*nz(V(sx*math.cos(e2),-.20,math.sin(e2)))); Sp.append(Sp[2]+.055*nz(V(sx*math.cos(e2+.08),.10,math.sin(e2+.08))))
            Fo=[V(0,0,0),V(sx*.016,.050,-.026),V(sx*.022,-.010,-.022),V(sx*.022,.034,-.032)]
            ske=[sh+ (B@lerp(Fo[i],Sp[i],sp)) for i in range(4)]
            setv(s.arms[w],tubev(smoothpath(ske,14),np.c_[np.linspace(.016,.005,14),np.linspace(.013,.004,14)],14)); setm(s.arms[w],M); vs=[]
            def put(root,dS,dF,nS,nF,L,W):
                d=nz(lerp(np.array(dF,float),np.array(dS,float),sp)); nn=lerp(np.array(nF,float),np.array(nS,float),sp); nn=nz(nn-d*nn.dot(d)); F=feather(L,W); X=B@d; Z=B@nn; Y=np.cross(Z,X); vs.append(root+F@np.stack([X,Y,Z]))
            show=p.get('show',0); outd=V(sx*math.cos(e2),0,math.sin(e2)); C=lerp(V(0,1,0),V(0,.30,-1),show); C=nz(C-outd*C.dot(outd)); nS=nz(np.cross(C,outd))*(-sx); nS=nS if show>.0 or nS[2]>0 else -nS; nF=V(sx*.95,.0,.35); 
            lag=-.35*p.get('flapv',0)*sp
            for i in range(11):   # primaries
                t=i/10; r=lerp(ske[2],ske[3],t); a=lerp(1.25,.10,t**.85); dd=outd*math.cos(a)+C*math.sin(a)+nS*lag*(.4+.6*t); put(r+B@(nF*(.002+.0011*i)*(1-sp)+nS*.0008*i*sp),dd,(sx*(.02-.03*t),1,-.20+.05*t),nS,nF,lerp(.150,.185,math.sin(t*2.4)),.0145)
            for i in range(10):   # secondaries
                t=i/9; r=lerp(ske[1],ske[2],t); a=lerp(1.62,1.28,t); dd=outd*math.cos(a)+C*math.sin(a)+nS*lag*.3; put(r+B@(nF*(.012+.001*i)*(1-sp)),dd,(sx*.03,1,-.20+.10*t),nS,nF,lerp(.115,.140,t),.0165)
            for (row,cnt),(L,W,off,lift) in zip(s.rows[2:],((.085,.0150,.008,.0050),(.056,.0135,.004,.0085),(.036,.0120,-.002,.0115))):
                for i in range(cnt):
                    t=i/(cnt-1); q=t*2.6+.15; j=min(int(q),2); r=lerp(ske[j],ske[j+1],q-j); nn=nS; a=lerp(1.6,.75 if q>2 else 1.35,t); dd=outd*math.cos(a)+C*math.sin(a)
                    rf=sh+B@V(sx*(.020+.010*math.sin(t*3)),-.028+.10*t*(1-.2*(row=='C3')),.006-.014*(t-.3)**2*4-.012*(row=='C1')+.012*(row=='C3'))
                    put(lerp(rf+B@nF*(lift*1.2+.004),r+B@(nn*lift+C*off),sp),dd,(sx*.02,1,-.26),nn,nF,L,W)
            v=np.concatenate(vs); setv(s.wings[w],v); setm(s.wings[w],M)
        f=p.get('feet',1)
        for i,sx in enumerate((-1,1)): setm(s.feet[i],M@m4(rot(sx*.15,(1-f)*-1.3),V(sx*.030,lerp(.045,.0,f),lerp(.045,0,f))))

class Bear:
    """Bust of a wise bear with a starry wizard hat, reading a glowing book."""
    def __init__(s):
        fm=hairmat('Bear','#6b3a1c','#c98848'); base=mat('Bearb','#6a3b1e',.9); mz=hairmat('BearMz','#b98352','#f0cf9e'); rng=np.random.default_rng(2)
        def shape(d):
            P=d*V(.30,.27,.27); 
            for sx in(-1,1): P+=d*(.035*g(d,(sx*.7,-.55,-.35),.3))[:,None]
            return P+V(0,-1,-.12)*(.135*g(d,(0,-1,-.28),.26))[:,None]
        s.head=sphere('Bh',base,1,72,48,shape); s.parts=[s.head]; H=[s.head]
        def fur(fn,n,L,m,keep,comb):
            d=nz(rng.normal(size=(n*2,3))); d=d[keep(d)][:n]; P=fn(d); e=1e-3; t1=nz(np.cross(d,(0,0,1.0))); t2=np.cross(d,t1); N=nz(np.cross(fn(nz(d+e*t1))-P,fn(nz(d+e*t2))-P)); N*=np.sign((N*d).sum(1))[:,None]
            C=comb(d); C=C-N*(C*N).sum(1)[:,None]; t=np.linspace(0,1,6)[None,:,None]; l=L*(.7+.6*rng.random((n if len(d)>=n else len(d),1,1))); j=rng.normal(size=(len(d),1,3))*.25
            return P[:,None]+l*(N[:,None]*t*.55+(C[:,None]+j)*t**1.5*.75)
        mzf=lambda d:(np.exp(-((d-nz((0,-1,-.30)))**2).sum(1)/(2*.20**2))>.35)
        comb=lambda d:np.c_[d[:,0]*1.2,.8+0*d[:,0],-.25+d[:,2]*.3]
        eyek=lambda d:(np.abs(np.abs(d[:,0])-.36)**2+(d[:,2]-.12)**2>.026)|(d[:,1]>0)
        H.append(hair('Bf',fur(shape,64000,.040,fm,lambda d:~mzf(d)&eyek(d),comb),fm,.00092,.0003)); H.append(hair('Bmz',fur(shape,20000,.021,mz,lambda d:mzf(d),comb),mz,.0008,.0003))
        for sx in(-1,1):
            ef=lambda d,sx=sx:d*V(.095,.05,.095)+V(sx*.215,.02,.205); H.append(sphere('Be',base,1,32,20,ef)); H.append(hair('Bef',fur(ef,10000,.026,fm,lambda d:np.ones(len(d),bool),lambda d:d*.6),fm,.0009,.0003))
        nm=mat('Bn','#20130f',.22,Coat_Weight=.8); nose=sphere('Bnose',nm,1,32,20,lambda d:np.c_[d[:,0]*.052*(1+.25*d[:,2]),d[:,1]*.030-.415,d[:,2]*.034-.075]); H.append(nose)
        em=mat('Bey','#2a1208',.05,Coat_Weight=1.0,emit=.16,emit_color='#a8591f'); hl=glow('Bhl','#fff4dd',3); s.ey=[]
        for sx in(-1,1):
            c=V(sx*.108,-.250,.036); s.ey.append((sx,c,sphere('Beb',em,.047,36,24),sphere('Bh1',hl,.0115,14,10),sphere('Bh2',hl,.0055,10,6),mesh('Blid',np.zeros((22*14,3)),gridfaces(22,14,closed=False),mat('Bl','#7a4826',.8))))
        s.mouth=tube('Bmo',smoothpath([(-.062,-.355,-.148),(-.030,-.385,-.168),(0,-.398,-.156),(.030,-.385,-.168),(.062,-.355,-.148)],24),np.full(24,.0042),mat('Bmm','#2a1510',.5),8); H.append(s.mouth)
        s.Hs=H
        # hat
        hm=mat('Hat','#1c2f86',.65,Sheen_Weight=.7,Sheen_Tint='#8fa6ff',bump=('noise',60,.25)); P=smoothpath([(0,.0,.16),(0,0,.24),(.01,.01,.40),(.05,.03,.56),(.15,.02,.66),(.25,-.03,.64)],40); u=np.linspace(0,1,40); s.hatP=P
        rad=np.interp(u,[0,.15,.4,.7,1],[.255,.235,.155,.075,.022])*(1+.03*np.sin(u*40)); s.hat=tube('Hat',P,rad,hm,48); brim=lathe('Brim',[(.20,.20),(.28,.185),(.36,.165),(.42,.155),(.43,.150),(.42,.145),(.36,.152),(.28,.172),(.20,.185)],hm,64)
        v=np.array([x.co for x in brim.data.vertices]); a=np.arctan2(v[:,1],v[:,0]); v[:,2]+=.028*np.sin(a*3+.6)*ss(.24,.42,np.hypot(v[:,0],v[:,1])); setv(brim,v)
        band=lathe('Band',[(.262,.165),(.270,.17),(.268,.215),(.250,.225)],mat('Bandm','#e9c46a',.3,Metallic=.8),64); gold=mat('Gold','#ffd98a',.25,emit=1.3,emit_color='#ffc65c',Metallic=.6)
        pom=hair('Pom',(lambda d:V(.275,-.035,.625)+d[:,None]*np.linspace(0,.052,4)[None,:,None]*(1+.15*rng.normal(size=(len(d),1,1))))(nz(rng.normal(size=(3500,3)))),hairmat('Pomm','#d9cfe8','#ffffff'),.0014,.0007)
        s.Hat=[s.hat,brim,band,pom]
        def star(r,ang,z,uu,moon=False):
            i=int(uu*39); T=nz(P[min(i+1,39)]-P[max(i-1,0)]); q=nz(V(math.sin(ang),-math.cos(ang),0)-T*T.dot(V(math.sin(ang),-math.cos(ang),0))); up_=T; rt=np.cross(up_,q); c=P[i]+q*(rad[i]+.004)
            if moon: 
                t1=np.linspace(-2.2,2.2,20); o=np.c_[-np.cos(t1)*-1*r*-1,np.sin(t1)*r]; t2=t1[::-1]; inn=np.c_[-np.cos(t2)*r*.72*1+.38*r,np.sin(t2)*r*.80]; pts=np.r_[o,inn[1:-1]]
            else: 
                a=np.arange(10)*np.pi/5+np.pi/2; rr=np.where(np.arange(10)%2==0,r,r*.42); pts=np.c_[np.cos(a)*rr,np.sin(a)*rr]
            pv=c+pts[:,:1]*rt+pts[:,1:]*up_-q*(pts[:,:1]**2/(2*rad[i]))
            m_=mesh('St',np.r_[pv,pv-q*.004],[tuple(range(len(pv)))]+[(k,(k+1)%len(pv),len(pv)+(k+1)%len(pv),len(pv)+k) for k in range(len(pv))],gold,smooth=False); s.Hat.append(m_)
        star(.062,.12,0,.36,True)
        for a,uu,r in((-.85,.24,.030),(.95,.27,.034),(-.45,.50,.022),(.72,.52,.024),(-.1,.64,.018),(-1.3,.42,.020),(.35,.20,.018),(-.30,.21,.016)): star(r,a,0,uu)
        # body
        bf=lambda d:d*V(.40,.30,.42)+V(0,.08,-.60); s.parts+= [sphere('Bbd',base,1,48,30,bf)]; s.bodyfur=hair('Bbf',fur(bf,52000,.055,fm,lambda d:(d[:,2]>-.6)&(d[:,1]<.4),lambda d:np.c_[d[:,0]*.3,0*d[:,0],-1+0*d[:,0]]),fm,.0011,.0004)
        cloak=mat('Clk','#23379a',.7,Sheen_Weight=.6,Sheen_Tint='#9fb2ff'); th=np.linspace(-1.95,1.95,60); vs=[]
        for k in np.linspace(0,1,24):
            r=lerp(.27,.56,k**.8); vs.append(np.c_[np.sin(th+np.pi)*r*(1+.05*np.sin(th*9)*k),-np.cos(th+np.pi)*r*.82*(1+.05*np.sin(th*9)*k)+.06,np.full(60,-.33-.75*k)])
        ck=mesh('Cloak',np.concatenate(vs),gridfaces(24,60,closed=False),cloak); sd=ck.modifiers.new('s','SOLIDIFY'); sd.thickness=.012
        # arms + paws + book
        s.arm=[]; s.pf=[]
        for sx in(-1,1):
            c=[((sx*.33,.0,-.42),(sx*.36,-.22,-.60),.105,.10),((sx*.36,-.22,-.60),(sx*.20,-.42,-.56),.10,.080),((sx*.20,-.42,-.56),(sx*.15,-.46,-.52),.080,.070)]; o=blob('Bar',c,base,voxel=.012,smooth=5); s.parts.append(o)
            me=o.data; n=len(me.vertices); co=np.empty(n*3); me.vertices.foreach_get('co',co); no=np.empty(n*3); me.vertices.foreach_get('normal',no); co=co.reshape(-1,3); no=no.reshape(-1,3); ii=rng.integers(0,n,24000); t=np.linspace(0,1,6)[None,:,None]
            j=rng.normal(size=(24000,1,3))*.006; st=co[ii][:,None]+j+.045*(no[ii][:,None]*t*.6+(V(-sx*.4,-.5,-.6)+rng.normal(size=(24000,1,3))*.25)*t**1.5*.6); s.parts.append(hair('Baf',st,fm,.0011,.0003))
        s.parts+=[s.bodyfur,ck]+H+s.Hat+[x for e in s.ey for x in e[2:]]
        s.bookm=mat('Bkc','#7a2f3a',.45,Coat_Weight=.3); s.page=mat('Bkp','#fff3d6',.8,emit=.35,emit_color='#ffd98f'); s.book=[]
        nt=s.page.node_tree; tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Location'].default_value=(.5,.5,0); mp.inputs['Scale'].default_value=(1/.45,1/.30,1); tx=nt.nodes.new('ShaderNodeTexImage'); tx.image=bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),'assets/spread.png')); tx.extension='EXTEND'
        nt.links.new(tc.outputs['Object'],mp.inputs[0]); nt.links.new(mp.outputs[0],tx.inputs[0]); [nt.links.new(tx.outputs[0],pr(s.page).inputs[k]) for k in('Base Color','Emission Color')]
        for sx in(-1,1):
            s.book.append((sx,box('Bkc',(.24,.32,.014),(0,0,0),s.bookm,.005),mesh('Bkp',np.zeros((16*2*2,3)),gridfaces(4,16,closed=False),s.page)))
        s.paw=[]
        for sx in(-1,1):
            cp=[((sx*.075,.0,-.02),(sx*.030,.0,.012),.050,.046)]+[((sx*.030,y,.014),(sx*-.022,y*1.25,.016),.021,.018) for y in(-.040,-.013,.014,.041)]
            pw=blob('Bpaw',cp,base,voxel=.006,smooth=4); me=pw.data; n=len(me.vertices); co=np.empty(n*3); me.vertices.foreach_get('co',co); no=np.empty(n*3); me.vertices.foreach_get('normal',no); co=co.reshape(-1,3); no=no.reshape(-1,3); ii=rng.integers(0,n,9000); t=np.linspace(0,1,5)[None,:,None]
            st=co[ii][:,None]+rng.normal(size=(9000,1,3))*.002+.016*(no[ii][:,None]*t*.6+(V(-sx*.8,0,.1)+rng.normal(size=(9000,1,3))*.22)*t**1.4*.6); fh=hair('Bpf',st,fm,.0009,.0003); s.paw.append((sx,pw,fh)); s.parts+=[pw,fh]
        s.leaf=mesh('Leaf',np.zeros((32,3)),gridfaces(2,16,closed=False),s.page); s.parts+=[x for b in s.book for x in b[1:]]+[s.leaf]
        star2=[]
    def visible(s,v):
        for o in s.parts: o.hide_render=not v; o.hide_viewport=not v
    def update(s,p):
        """pos,yaw,head(yaw,pitch,roll),blink,open(book 0..1),leaf(0..1 page turn)"""
        M=m4(rot(p.get('yaw',0)),p.get('pos',(0,0,0))); 
        for o in s.parts: setm(o,M)
        Hm=M@m4(np.eye(3),(0,.05,-.2))@m4(rot(*p.get('head',(0,0,0))),(0,0,0))@m4(np.eye(3),(0,-.05,.2)); s.H=Hm
        for o in s.Hs+s.Hat: setm(o,Hm)
        bl=p.get('blink',0); gy,gp=p.get('gaze',(0,0))
        for sx,c,b,h1,h2,l in s.ey:
            E=Hm@m4(rot(sx*.30),c); setm(b,E)
            for h,a in((h1,V(.30,-1,.38)),(h2,V(-.25,-1,-.25))): setm(h,E@m4(np.eye(3),nz(a+V(gy,0,gp))*.0455,(1,)*3 if bl<.45 else (1e-4,)*3))
            th=np.linspace(.03,np.pi-.03,22)[:,None]; w=np.sin(th); a0=lerp(1.12,-.65,bl)*(.55+.45*w); a=a0+(2.3-a0)*np.linspace(0,1,14)[None]; r=.0495; setv(l,np.stack([-np.cos(th)*np.ones_like(a)*r,-w*np.cos(a)*r,w*np.sin(a)*r],-1).reshape(-1,3)); setm(l,E)
        op=p.get('open',1); an=lerp(1.45,.14,op); BM=M@m4(rot(0,-.62),V(0,-.50,-.42)); s.bookM=BM
        for sx,c,pg in s.book:
            setm(c,BM@m4(np.array(Matrix.Rotation(-sx*an,3,'Y')),(0,0,0))@m4(np.eye(3),V(sx*.122,0,-.007)))
            x=np.linspace(0,.225,16); z=.020*np.sin(np.clip(x/.225*np.pi*.9+.15,0,np.pi))**.6; rows=[(-.15,0),(-.15,1),(.15,1),(.15,0)]
            setv(pg,np.concatenate([np.c_[sx*x,np.full(16,y),z*q+.001] for y,q in rows])); setm(pg,BM@m4(np.array(Matrix.Rotation(-sx*an,3,'Y')),(0,0,0)))
        for sx,pw,fh in s.paw:
            Q=BM@m4(np.array(Matrix.Rotation(-sx*an,3,'Y')),(0,0,0))@m4(np.eye(3),V(sx*.235,-.075,.006)); setm(pw,Q); setm(fh,Q)
        lf=p.get('leaf',0); x=np.linspace(0,1,16); ang=lerp(.14,math.pi-.14,lf)+.5*math.sin(lf*math.pi)*(x-.3)*-1; dx=np.cumsum(np.cos(ang))*.222/16; dz=np.cumsum(np.sin(ang))*.222/16+.016
        setv(s.leaf,np.concatenate([np.c_[dx,np.full(16,y),dz] for y in(-.148,.148)])); setm(s.leaf,BM); s.leaf.hide_render=not(0.02<lf<.98) or not p.get('vis',True)
