"""The luminous modern kitchen, the sky beyond it, the pie and the light effects."""
from lib import *
rng=np.random.default_rng(11)
SKY=[]   # value nodes: 0 = pastel dawn, 1 = living cosmos
def N(nt,t,**k):
    n=nt.nodes.new(t)
    for a,b in k.items(): setattr(n,a,b)
    return n
def math_(nt,op,a,b=0,c=0,clamp=False):
    n=N(nt,'ShaderNodeMath',operation=op,use_clamp=clamp)
    for i,x in enumerate((a,b,c)):
        if hasattr(x,'is_output'): nt.links.new(x,n.inputs[i])
        else: n.inputs[i].default_value=x
    return n.outputs[0]
def ramp(nt,fac,stops):
    r=N(nt,'ShaderNodeValToRGB'); e=r.color_ramp.elements
    while len(e)<len(stops): e.new(.5)
    for el,(p,c) in zip(e,stops): el.position=p; el.color=srgb(c)
    nt.links.new(fac,r.inputs[0]); return r.outputs[0]
def mixc(nt,f,a,b,mode='MIX'):
    n=N(nt,'ShaderNodeMix',data_type='RGBA',blend_type=mode)
    for s,x in((n.inputs[0],f),(n.inputs[6],a),(n.inputs[7],b)):
        if hasattr(x,'is_output'): nt.links.new(x,s)
        else: s.default_value=x if not isinstance(x,str) else srgb(x)
    return n.outputs[2]
def sky(nt,vec):
    v=N(nt,'ShaderNodeValue'); SKY.append(v); L=nt.links
    sp=N(nt,'ShaderNodeSeparateXYZ'); L.new(vec,sp.inputs[0]); z=math_(nt,'MULTIPLY_ADD',sp.outputs[2],.5,.5)
    def noise(sc,det,off=0,dist=0):
        m=N(nt,'ShaderNodeMapping'); m.inputs[1].default_value=(off,)*3; L.new(vec,m.inputs[0]); n=N(nt,'ShaderNodeTexNoise'); n.inputs['Scale'].default_value=sc; n.inputs['Detail'].default_value=det; n.inputs['Distortion'].default_value=dist; L.new(m.outputs[0],n.inputs['Vector']); return n.outputs[0]
    n1=noise(2.2,4,3,.6)
    day=ramp(nt,z,[(.40,'#ffd29a'),(.50,'#ffbfae'),(.57,'#f59fd6'),(.68,'#8fa9fa'),(.85,'#58c4ee'),(1,'#8a7ff0')])
    day=mixc(nt,ramp(nt,n1,[(.48,'#000000'),(.66,'#b0b0b0')]),day,'#fff6ee')
    n2=noise(1.6,5,9,1.2); n3=noise(2.6,4,20,.8)
    cos=ramp(nt,n2,[(.25,'#0d0b33'),(.42,'#2a1d6e'),(.52,'#6b3fae'),(.60,'#d06fc0'),(.68,'#ffc58f'),(.78,'#fff0cf')])
    cos=mixc(nt,math_(nt,'MULTIPLY',n3,.55),cos,'#2f7fd0','SCREEN'); cos=mixc(nt,.45,cos,'#0a0a2c','MULTIPLY')
    vo=N(nt,'ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value=42; L.new(vec,vo.inputs['Vector'])
    wn=N(nt,'ShaderNodeSeparateColor'); L.new(vo.outputs['Color'],wn.inputs[0]); rad=math_(nt,'MULTIPLY_ADD',math_(nt,'POWER',wn.outputs[0],5),.13,.028)
    st=math_(nt,'MULTIPLY',math_(nt,'SUBTRACT',1,math_(nt,'DIVIDE',vo.outputs['Distance'],rad),clamp=True),4.5)
    cc=N(nt,'ShaderNodeCombineColor'); [L.new(st,cc.inputs[i]) for i in range(3)]
    cos=mixc(nt,1.0,cos,cc.outputs[0],'ADD'); return mixc(nt,v.outputs[0],day,cos)
def set_sky(x):
    for v in SKY: v.outputs[0].default_value=float(x)
DIS=[]
def dissolving(m,strength=1.0):
    """surface can dissolve into the cosmos: control 0..1"""
    nt=m.node_tree; L=nt.links; o=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'); bs=o.inputs[0].links[0].from_socket
    g_=N(nt,'ShaderNodeNewGeometry'); vm=N(nt,'ShaderNodeVectorMath',operation='SCALE'); vm.inputs['Scale'].default_value=-1; L.new(g_.outputs['Incoming'],vm.inputs[0])
    n0=len(SKY); c=sky(nt,vm.outputs[0]); v=SKY.pop(); v.outputs[0].default_value=1
    d=N(nt,'ShaderNodeValue'); d.outputs[0].default_value=0; DIS.append(d)
    ns=N(nt,'ShaderNodeTexNoise'); ns.inputs['Scale'].default_value=.6; ns.inputs['Detail'].default_value=0; L.new(g_.outputs['Position'],ns.inputs['Vector'])
    # broad, soft veil of light: the surface turns translucent as a whole, slightly earlier here than there
    nn=math_(nt,'MULTIPLY_ADD',ns.outputs[0],1.6,-.3,clamp=True); f=math_(nt,'SUBTRACT',math_(nt,'MULTIPLY',d.outputs[0],1.6),math_(nt,'MULTIPLY',nn,.6),clamp=True)
    edge=math_(nt,'MULTIPLY',math_(nt,'MULTIPLY',f,math_(nt,'SUBTRACT',1,f)),1.2)
    em=N(nt,'ShaderNodeEmission'); L.new(mixc(nt,math_(nt,'MULTIPLY',edge,.6,clamp=True),c,'#ffd48a'),em.inputs[0]); em.inputs[1].default_value=1.0; mx=N(nt,'ShaderNodeMixShader'); L.new(f,mx.inputs[0]); L.new(bs,mx.inputs[1]); L.new(em.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],o.inputs[0]); return m
def set_dissolve(x):
    for d in DIS: d.outputs[0].default_value=float(x)
def orbmat(name,color,strength,power=2.5):
    """soft ball of light, additive, fades at the rim"""
    m=glow(name,color,strength,additive=True); nt=m.node_tree; lw=N(nt,'ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5
    e=nt.nodes['E']; s=N(nt,'ShaderNodeValue'); s.name='S'; s.outputs[0].default_value=strength
    nt.links.new(math_(nt,'MULTIPLY',s.outputs[0],math_(nt,'POWER',math_(nt,'SUBTRACT',1,lw.outputs['Facing']),power)),e.inputs[1]); return m

class World:
    def __init__(s):
        sc=bpy.context.scene; w=bpy.data.worlds.new('W'); sc.world=w; nt=w.node_tree; bg=next(n for n in nt.nodes if n.type=='BACKGROUND'); s.bg=bg
        tc=N(nt,'ShaderNodeTexCoord'); nt.links.new(sky(nt,tc.outputs['Generated']),bg.inputs[0]); bg.inputs[1].default_value=1.0; w.cycles.sampling_method='MANUAL'; w.cycles.sample_map_resolution=256
        s.room=[]; s.build(); s.fx()
    def add(s,*o): s.room+=o; return o[0]
    def visible(s,v):
        for o in s.room: o.hide_render=not v
        for l in s.lights: l.hide_render=not v
    def build(s):
        A=s.add; wall=dissolving(mat('wall','#e9d3e4',.85)); trim=dissolving(mat('trim','#fffaf5',.5)); 
        fl=mat('floor','#e2bf97',.38,Coat_Weight=.25); nt=fl.node_tree; br=N(nt,'ShaderNodeTexBrick'); br.offset=.37; tc=N(nt,'ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'],br.inputs[0])
        for k,v in dict(Color1=srgb('#ecd0ad'),Color2=srgb('#dcb78c'),Mortar=srgb('#b98f66')).items(): br.inputs[k].default_value=v
        for k,v in {'Scale':1,'Mortar Size':.003,'Brick Width':1.5,'Row Height':.16}.items(): br.inputs[k].default_value=v
        nt.links.new(br.outputs[0],pr(fl).inputs['Base Color']); dissolving(fl)
        cab=dissolving(mat('cab','#fbf1ea',.35,Coat_Weight=.3)); sage=dissolving(mat('sage','#9fcdbd',.4,Coat_Weight=.3)); gold=mat('gold','#e8c27a',.22,Metallic=1.0); s.gold=gold
        marble=mat('marble','#fdfafa',.15,Coat_Weight=.5); nt=marble.node_tree; tc=N(nt,'ShaderNodeTexCoord'); no=N(nt,'ShaderNodeTexNoise'); no.inputs['Scale'].default_value=2.2; no.inputs['Detail'].default_value=8; no.inputs['Distortion'].default_value=1.8; nt.links.new(tc.outputs['Object'],no.inputs['Vector']); nt.links.new(ramp(nt,no.outputs[0],[(.44,'#fdf9f8'),(.495,'#d9c6d8'),(.51,'#e9cf9f'),(.55,'#fdf9f8')]),pr(marble).inputs['Base Color'])
        def quad(n,p,m): return A(mesh(n,p,[(0,1,2,3)],m,smooth=False))
        quad('floor',[(-4,-4,0),(4,-4,0),(4,2.2,0),(-4,2.2,0)],fl)
        # back wall with a wide arched window  x:-1.95..0.15, z:.60..2.35
        x0,x1,z0,zs,H=-1.95,.15,.60,1.55,2.75; cx=(x0+x1)/2; r=(x1-x0)/2; y=2.2
        th=np.linspace(np.pi,0,33); arch=[(cx+r*math.cos(t),zs+r*.80*math.sin(t)) for t in th]
        v=[];f=[]
        for a,b in arch: v+= [(a,y,b),(a,y,H)]
        for i in range(32): f.append((2*i,2*i+2,2*i+3,2*i+1))
        k=len(v); v+=[(-4,y,0),(x0,y,0),(x0,y,H),(-4,y,H),(x1,y,0),(4,y,0),(4,y,H),(x1,y,H),(x0,y,z0),(x1,y,z0)]; f+=[(k,k+1,k+2,k+3),(k+4,k+5,k+6,k+7),(k+1,k+4,k+9,k+8)]
        A(mesh('back',v,f,wall,smooth=False))
        out=[(x0,z0)]+arch+[(x1,z0)]; fr=np.array([(a,y+.02,b) for a,b in out]); dq=np.r_[0,np.cumsum(np.linalg.norm(np.diff(fr,axis=0),axis=1))]; fr=np.stack([np.interp(np.linspace(0,dq[-1],160),dq,fr[:,k_]) for k_ in range(3)],1); A(tube('frame',fr,np.full(160,.035),trim,10,ref=(0,1,0)))
        A(box('sill',(2.2,.46,.05),(cx,y-.12,z0-.025),marble,.012)); A(box('seat',(2.14,.34,z0-.06),(cx,y-.16,(z0-.06)/2),sage,.01))
        for i in range(3): A(box('sdr',(.66,.012,.40),(cx+(i-1)*.70,y-.335,.28),sage,.006)); A(tube('sh',np.array([(cx+(i-1)*.70-.09,y-.36,.40),(cx+(i-1)*.70+.09,y-.36,.40)]),[.007,.007],gold,8))
        quad('left',[(-4,-4,0),(-4,2.2,0),(-4,2.2,H),(-4,-4,H)],wall); quad('right',[(3.3,2.2,0),(3.3,-4,0),(3.3,-4,H),(3.3,2.2,H)],wall); quad('ceil',[(-4,-1.2,H),(-4,2.2,H),(4,2.2,H),(4,-1.2,H)],trim)
        # counter run on the right of back wall
        cy=y-.32
        A(box('ctr',(2.95,.66,.045),(1.80,cy,.90),marble,.010)); 
        for i,(cx_,w_) in enumerate(((.68,.62),(2.05,.66),(2.76,.66))):
            A(box('cb',(w_,.60,.84),(cx_,cy,.45),cab,.006))
            for z,h in((.68,.30),(.28,.44)): A(box('dr',(w_-.03,.014,h),(cx_,cy-.305,z),cab,.006)); A(tube('hd',np.array([(cx_-.12,cy-.335,z+h/2-.06),(cx_+.12,cy-.335,z+h/2-.06)]),[.007,.007],gold,8))
        # oven : an open box with a glass front and warm light
        ox=1.36; dark=mat('ov','#3b3140',.4,Coat_Weight=.4); inn=mat('ovin','#5b3a2a',.6,emit=.25,emit_color='#ff9a4a')
        for nme,sz,lc in(('t',(.66,.6,.16),(ox,cy,.79)),('b',(.66,.6,.12),(ox,cy,.08)),('l',(.06,.6,.6),(ox-.30,cy,.43)),('r',(.06,.6,.6),(ox+.30,cy,.43))): A(box('ov'+nme,sz,lc,dark,.004))
        A(box('ovbk',(.6,.02,.6),(ox,cy+.28,.43),inn,0)); A(box('ovfl',(.54,.56,.01),(ox,cy,.145),inn,0)); A(tube('ovh',np.array([(ox-.24,cy-.35,.735),(ox+.24,cy-.35,.735)]),[.011,.011],gold,10))
        gl=bpy.data.materials.new('glass'); nt=gl.node_tree; p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); o=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'); t=N(nt,'ShaderNodeBsdfTransparent'); t.inputs[0].default_value=(1,.93,.88,1); g_=N(nt,'ShaderNodeBsdfGlossy'); g_.inputs['Roughness'].default_value=.05; mx=N(nt,'ShaderNodeMixShader'); mx.inputs[0].default_value=.08; nt.links.new(t.outputs[0],mx.inputs[1]); nt.links.new(g_.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],o.inputs[0]); s.glass=gl
        quad('ovg',[(ox-.27,cy-.30,.15),(ox+.27,cy-.30,.15),(ox+.27,cy-.30,.70),(ox-.27,cy-.30,.70)],gl)
        s.ovpos=V(ox,cy-.02,.27)
        for i in range(7): A(tube('rack',np.array([(ox-.27,cy-.24+i*.08,.262),(ox+.27,cy-.24+i*.08,.262)]),[.004,.004],gold,6))
        l=bpy.data.lights.new('ovl','AREA'); l.size=.4; l.energy=5; l.color=(1,.62,.3); s.ovl=link(bpy.data.objects.new('ovl',l)); s.ovl.location=(ox,cy-.05,.69)
        # upper shelves + LED + hood
        led=glow('led','#fff0d8',3.0); 
        for z in(1.50,1.92): A(box('shf',(2.5,.24,.035),(2.0,y-.12,z),trim,.006)); A(box('led',(2.4,.012,.008),(2.0,y-.22,z-.022),led,0))
        cer=[mat('c%d'%i,c,.3,Coat_Weight=.5) for i,c in enumerate(('#f6c9c4','#cfe3f7','#fff7ea','#d9cdf0','#bfe0d0'))]
        def pot(x,y_,z,k,m,leaf=True,h=1.0):
            A(lathe('pot',[(0,0),(.045*k,0),(.052*k,.01*k),(.068*k,.10*k),(.070*k,.11*k),(.060*k,.11*k),(.055*k,.095*k),(0,.095*k)],m,28,(x,y_,z)))
            if leaf: s.leaves(x,y_,z+.10*k,k,h)
        s.leafm=[mat('lf%d'%i,c,.45,emit=.10,emit_color='#bfffd0',Coat_Weight=.3) for i,c in enumerate(('#7fc99a','#a7dba0','#5fb594'))]
        s.lv={0:([],[]),1:([],[]),2:([],[])}
        pot(1.0,y-.12,1.52,1.0,cer[0]); pot(2.9,y-.12,1.94,1.2,cer[1]); pot(1.9,y-.12,1.94,.9,cer[3]); pot(-1.72,y-.16,z0,1.35,cer[2]); pot(-.03,y-.16,z0,1.5,cer[0],h=1.25); pot(2.85,cy+.1,.923,1.2,cer[4]); pot(-3.4,1.6,0,3.0,cer[2],h=1.6)
        for i,x in enumerate((1.35,1.5,1.66,2.25,2.42,2.6)): A(lathe('cup',[(0,0),(.03,0),(.045,.02),(.05,.08+.03*(i%2)),(.046,.08+.03*(i%2)),(.04,.02),(0,.015)],cer[i%5],28,(x,y-.13,1.52)))
        for i,x in enumerate((.95,1.12,2.35)): A(lathe('jar',[(0,0),(.05,0),(.055,.01),(.055,.12),(.04,.15),(.042,.17),(0,.17)],cer[(i+2)%5],28,(x,y-.12,1.94)))
        # smart ceiling globes
        gb=glow('globe','#ffeccc',2.2)
        for x,yy,z in((.75,.0,2.0),(1.25,.1,1.82),(1.75,-.05,2.08)): A(tube('wire',np.array([(x,yy,z),(x,yy,2.75)]),[.004,.004],gold,6)); o=A(sphere('glb',gb,.085,28,18)); o.location=(x,yy,z)
        # round table
        s.T=V(1.25,.0,.60); A(lathe('tab',[(0,-.03),(.50,-.03),(.52,-.015),(.52,0),(.505,.008),(0,.008)],marble,64,tuple(s.T-V(0,0,.008)))); A(lathe('leg',[(0,0),(.26,0),(.26,.015),(.06,.05),(.045,.3),(.09,.565),(0,.565)],gold,40,(1.25,0,0)))
        A(lathe('bowl',[(0,0),(.05,0),(.06,.01),(.10,.055),(.096,.056),(.055,.018),(0,.016)],cer[1],36,tuple(s.T+V(.27,.20,0)))); s.berrym=mat('berry','#d81e4e',.25,Coat_Weight=.6,Subsurface_Weight=.2,Subsurface_Scale=.01,emit=.10,emit_color='#ff3a6a'); s.berries([s.T+V(.27,.20,.045+.018*(i>9))+V(*(rng.uniform(-1,1,2)*(.055 if i<10 else .03)),0) for i in range(16)],A)
        # stool / rug / picture
        A(lathe('rug',[(0,0),(1.05,0),(1.06,.006),(1.04,.012),(0,.012)],mat('rug','#f6e3ea',.95,Sheen_Weight=.6,bump=('noise',150,.4)),72,(-.75,.30,.0)))
        A(lathe('rug2',[(.72,.0125),(.80,.0135),(.80,.0136),(.72,.0126)],mat('rugl','#ecc98f',.8),72,(-.75,.30,.0)))
        fr_=A(box('pic',(.02,.7,.9),(-3.97,.6,1.5),trim,.01)); 
        s.curtains(); s.pie(); s.garden(); s.flushleaves()
        def area(loc,tgt,size,e,c):
            l=bpy.data.lights.new('a','AREA'); l.size=size; l.energy=e; l.color=c; o=link(bpy.data.objects.new('a',l)); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_glossy=False; return o
        su=bpy.data.lights.new('sun','SUN'); su.energy=5.5; su.angle=.05; su.color=(1,.80,.58); so=link(bpy.data.objects.new('sun',su)); so.rotation_euler=(Vector((.2,.6,0))-Vector((-2.6,5.2,3.0))).to_track_quat('-Z','Y').to_euler()
        s.sun=so; s.key=area((-1.8,-3.0,2.3),(0,.6,.9),2.2,48,(1,.82,.70)); s.fill=area((2.4,-2.6,2.0),(0,.6,.9),2.2,20,(.70,.72,1)); s.dl=area((-.55,1.05,1.35),(-.85,1.98,.80),.5,5,(1,.90,.80)); s.lights=[s.ovl,so,s.key,s.fill,s.dl]
    def leaves(s,x,y,z,k,h=1.0,n=26):
        for i in range(n):
            a=rng.uniform(0,6.28); el=rng.uniform(.3,1.35); L=rng.uniform(.10,.19)*k*h; w=L*.20; t=np.linspace(0,1,7); d=V(math.cos(a),math.sin(a)); r=L*t*math.cos(el)*1.1; zz=L*(t*math.sin(el)*1.3-t**2.4*.55*math.cos(el)); sd=V(-d[1],d[0])
            ww=w*np.sin(np.pi*t**.8)**.9+.001; c=np.c_[x+d[0]*r,y+d[1]*r,z+zz]; g_=rng.integers(3); vs,fs=s.lv[int(g_)]; o=sum(map(len,vs)); 
            v=np.stack([c+np.r_[sd,0]*-ww[:,None]+[0,0,.12*w],c,c+np.r_[sd,0]*ww[:,None]+[0,0,.12*w]],1).reshape(-1,3); vs.append(v); fs+=[tuple(np.array(q)+o) for q in gridfaces(7,3,closed=False)]
    def flushleaves(s):
        for g_,(vs,fs) in s.lv.items(): s.add(mesh('leaves',np.concatenate(vs),fs,s.leafm[g_]))
    def berries(s,P,A,k=1.0):
        d=sphere_dirs(14,9); dd=nz(rng.normal(size=(1,3))); pts=[]; 
        gold_=np.pi*(3-5**.5); q=np.array([(math.cos(i*gold_)*math.sqrt(1-z*z),math.sin(i*gold_)*math.sqrt(1-z*z),z) for i,z in enumerate(np.linspace(-.95,.95,26))]); vs,fs=[],[]; f0=[u[::-1] for u in gridfaces(9,14,cap=False)]; d2=sphere_dirs(8,6); f2=[u[::-1] for u in gridfaces(6,8,cap=False)]; n=0
        for p in P:
            R=rot(rng.uniform(0,6),rng.uniform(-.5,.5),rng.uniform(-.5,.5))
            for c in q: vs.append(np.array(p)+(R@((c*V(.012,.012,.014)+d2*.0056)*k).T).T); fs+=[tuple(np.array(u)+n) for u in f2]; n+=len(d2)
        return A(mesh('berries',np.concatenate(vs),fs,s.berrym))
    def pie(s):
        """pie built at origin, parented to an empty so it can move oven -> table"""
        E=link(bpy.data.objects.new('pieE',None)); s.pieE=E; ob=[]
        def P(o): o.parent=E; ob.append(o); return o
        crust=mat('crust','#e0a052',.55,bump=('noise',70,.35),Coat_Weight=.35,emit=.03,emit_color='#ffb050',Subsurface_Weight=.2,Subsurface_Scale=.01); jam=mat('jam','#c4123f',.12,Coat_Weight=1.0,emit=.18,emit_color='#ff2f62',bump=('noise',45,.6)); dish=mat('dish','#e9f2ff',.2,Coat_Weight=.6)
        P(lathe('dish',[(0,0),(.115,0),(.125,.006),(.160,.045),(.172,.048),(.172,.043),(.162,.040),(.12,-.002),(0,-.002)],dish,64)); P(lathe('jam',[(0,.046),(.08,.048),(.140,.042),(.150,.03)],jam,64))
        t=np.linspace(0,2*np.pi,240,endpoint=False); rp=np.c_[np.cos(t)*.152,np.sin(t)*.152,.050+.004*np.sin(t*36)]; P(mesh('rim',tubev(rp,.0165*(1+.16*np.sin(t*36)),14,ref=(0,0,1)),gridfaces(240,14,cap=False)+[((239*14+j),(239*14+(j+1)%14),(j+1)%14,j) for j in range(14)],crust))
        for ax in(0,1):
            for i in range(-2,3):
                c=i*.052; h=math.sqrt(.152**2-c*c); u=np.linspace(-h,h,40); z=.056+.0055*np.cos(u/.052*np.pi+ (i+ax)*np.pi)-.010*(np.abs(u)/h)**6; q=np.c_[u,np.full(40,c),z] if ax==0 else np.c_[np.full(40,c),u,z]; P(mesh('lat',tubev(q,np.c_[np.full(40,.0135),np.full(40,.0045)],12,ref=(0,0,1)),gridfaces(40,12),crust))
        pts=[(math.cos(a)*r_,math.sin(a)*r_,.066) for a,r_ in((.3,.02),(2.4,.022),(4.4,.021),(1.2,.047),(3.3,.05),(5.2,.046))]; P(s.berries(pts,lambda o:o,1.15)); lf=mat('mint','#6fcf8f',.4,emit=.08,emit_color='#9fffb0')
        for a in(.8,2.9,5.0):
            t=np.linspace(0,1,7); d=V(math.cos(a),math.sin(a),0); sd=V(-d[1],d[0],0); c=np.outer(t*.05,d)+V(0,0,.075)+np.outer(.012*np.sin(t*3),V(0,0,1)); w=.013*np.sin(np.pi*t**.8)[:,None]+.0005; P(mesh('mint',np.stack([c-sd*w,c-V(0,0,.002),c+sd*w],1).reshape(-1,3),gridfaces(7,3,closed=False),lf))
        s.pieparts=ob; s.room+=ob
    def curtains(s):
        m=bpy.data.materials.new('tulle'); nt=m.node_tree; o=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'); nt.nodes.remove(next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')); a=N(nt,'ShaderNodeBsdfTranslucent'); a.inputs[0].default_value=srgb('#fff6fb'); d=N(nt,'ShaderNodeBsdfDiffuse'); d.inputs[0].default_value=srgb('#fff6fb'); t=N(nt,'ShaderNodeBsdfTransparent'); x=N(nt,'ShaderNodeMixShader'); x.inputs[0].default_value=.5; y=N(nt,'ShaderNodeMixShader'); y.inputs[0].default_value=.68
        nt.links.new(a.outputs[0],x.inputs[1]); nt.links.new(d.outputs[0],x.inputs[2]); nt.links.new(t.outputs[0],y.inputs[1]); nt.links.new(x.outputs[0],y.inputs[2]); nt.links.new(y.outputs[0],o.inputs[0])
        s.cur=[s.add(mesh('cur',np.zeros((30*70,3)),gridfaces(30,70,closed=False),m)) for _ in(0,1)]; s.add(tube('rod',np.array([(-2.35,2.08,2.52),(.55,2.08,2.52)]),[.012,.012],s.gold,10)); s.update_curtains(0)
    def update_curtains(s,t):
        for o,sx,xc in zip(s.cur,(-1,1),(-2.12,.32)):
            u=np.linspace(0,1,70); vs=[]
            for k in np.linspace(0,1,30):
                w=lerp(.20,.155,ss(0,.55,k))+.10*ss(.55,1,k); sway=(.05*math.sin(t*.9+k*2.2)+.03*math.sin(t*1.7+k*4+1))*k; x=xc-sx*sway+(u-.5)*2*w; y=2.08+.030*np.sin(u*46+k*.8)+.012*np.sin(u*17+t*.8)-.10*abs(sway)*3*k; vs.append(np.c_[x,y,np.full(70,2.50-k*2.44)])
            setv(o,np.concatenate(vs))
    def garden(s):
        lawn=dissolving(mat('lawn','#8fd08a',.9,emit=.15,emit_color='#d8f5c8')); u=np.linspace(-1,1,40); v=[(a*14,2.6+(b+1)*9,-.35+.8*math.sin(a*5+b*3)*.3+(b+1)*.35) for b in u for a in u]; s.add(mesh('lawn',v,gridfaces(40,40,closed=False),lawn))
        cols=[dissolving(mat('bl%d'%i,c,.8,emit=.30,emit_color=c)) for i,c in enumerate(('#ff9cc4','#ffc2d8','#c3a2ff','#ffd48f'))]; bark=dissolving(mat('bark','#8a6a72',.9)); d=sphere_dirs(8,6); f0=[q[::-1] for q in gridfaces(6,8,cap=False)]
        for j,(x,y,k) in enumerate(((-3.4,6.5,1.2),(-.2,9.5,1.4),(1.8,6.2,1.05),(-6,10,1.7),(-1.9,13,1.6),(3.9,11,1.6))):
            s.add(tube('trunk',smoothpath([(x,y,-.4),(x+.1*k,y,.5*k),(x-.05*k,y,1.3*k)],10),np.linspace(.12,.05,10)*k,bark,10)); vs,fs=[],[]; n=0
            for i in range(420):
                q=nz(rng.normal(size=3))*rng.uniform(.55,1)**.5; c=V(x,y,1.75*k)+q*V(1.05,1.0,.72)*k; vs.append(c+d*rng.uniform(.07,.15)*k); fs+=[tuple(np.array(z)+n) for z in f0]; n+=len(d)
            s.add(mesh('crown',np.concatenate(vs),fs,cols[j%4]))
        fl_=[dissolving(mat('fw%d'%i,c,.8,emit=.5,emit_color=c)) for i,c in enumerate(('#ff8fc0','#fff2a8','#b79bff','#ffffff'))]
        for j,m in enumerate(fl_):
            vs,fs,n=[],[],0
            for i in range(230):
                a=rng.uniform(-.45,.45); b=rng.uniform(-1,.1)**1; x,y=a*14,2.6+(b+1)*9; z=-.35+.8*math.sin(a*5+b*3)*.3+(b+1)*.35+.06; vs.append(V(x,y,z)+d*rng.uniform(.02,.045)*(1+.12*(y-2.6))); fs+=[tuple(np.array(q)+n) for q in f0]; n+=len(d)
            s.add(mesh('flw',np.concatenate(vs),fs,m))
    # ---- light effects ----
    def fx(s):
        # motes
        s.nm=170; o=np.array([(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)],float); f=[(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)]; s.oct=o
        s.motes=mesh('motes',np.zeros((s.nm*6,3)),[tuple(np.array(q)+i*6) for i in range(s.nm) for q in f],glow('mote','#ffe9b8',5),smooth=False); s.mr=rng.random((s.nm,8))
        # aroma ribbons
        s.arm=orbmat('aroma','#ff9fc0',.9,1.2); s.rib=[mesh('rib',np.zeros((60*10,3)),gridfaces(60,10),s.arm) for _ in range(3)]
        # steam
        s.stm=orbmat('steam','#fff2ea',.35,1.4); s.stv=[mesh('stm',np.zeros((30*10,3)),gridfaces(30,10),s.stm) for _ in range(4)]
        # hearts: boy, dove, pie, mom
        s.hm=[orbmat('heart%d'%i,c,0,3.0) for i,c in enumerate(('#ffc766','#ffc766','#ffc766','#ffc766'))]; s.hc=[orbmat('hc%d'%i,'#fff3d2',0,1.5) for i in range(4)]
        s.hearts=[(sphere('hrt',s.hm[i],1,32,20),sphere('hrc',s.hc[i],1,24,16)) for i in range(4)]
        # flower of life
        s.flm=glow('flower','#ffdf9a',2.2,additive=True); t=np.linspace(0,2*np.pi,72); C=[(0,0)]+[(math.cos(a),math.sin(a)) for a in np.arange(6)*np.pi/3]+[(2*math.cos(a),2*math.sin(a)) for a in np.arange(6)*np.pi/3]+[(3**.5*math.cos(a),3**.5*math.sin(a)) for a in np.arange(6)*np.pi/3+np.pi/6]
        vs,fs,n=[],[],0; s.flc=[]
        for (a,b),r,w in [(c,1,.012) for c in C]+[((0,0),3,.018),((0,0),3.12,.010)]:
            v=tubev(np.c_[a+r*np.cos(t),0*t,b+r*np.sin(t)],w,6,ref=(0,1,0)); vs.append(v); fs+=[tuple(np.array(q)+n) for q in gridfaces(72,6,cap=False)]; n+=len(v)
        s.flower=mesh('flower',np.concatenate(vs),fs,s.flm)
        # threads
        s.thm=glow('thread','#ffe2a0',3.0,additive=True); s.nth=18; s.th=[mesh('thr',np.zeros((50*6,3)),gridfaces(50,6),s.thm) for _ in range(s.nth)]
        s.off()
    def off(s):
        for o in [s.motes,s.flower]+s.rib+s.stv+s.th+[x for h in s.hearts for x in h]: o.hide_render=True
    def update_motes(s,t,c,ext,amt=1.0,size=.0045):
        r=s.mr; n=s.nm; P=np.c_[(r[:,0]+.012*t*(r[:,3]-.5)+.02*np.sin(t*.5+r[:,4]*6))%1,(r[:,1]+.02*np.sin(t*.4+r[:,5]*6))%1,(r[:,2]+.018*t*(.4+r[:,6]))%1]-.5
        sz=size*(.4+r[:,7])*(.55+.45*np.sin(t*1.6+r[:,3]*20))*(np.arange(n)<amt*n)*np.sin((P[:,2]+.5)*np.pi)
        setv(s.motes,((np.array(c)+P*np.array(ext))[:,None]+s.oct[None]*sz[:,None,None]).reshape(-1,3)); s.motes.hide_render=False
    def aroma(s,t,a,b,amt,prog=1.0):
        a,b=np.array(a,float),np.array(b,float); u=np.linspace(0,1,60)
        for i,o in enumerate(s.rib):
            e=np.sin(np.pi*u)**.7; m=lerp(a,b,.5)+V(0,-.15,.35); p=(1-u)[:,None]**2*a+2*(u*(1-u))[:,None]*m+(u**2)[:,None]*b; ph=i*2.1-t*2.2+u*9
            p+=np.c_[.02*np.sin(ph),.05*np.cos(ph),.055*np.sin(ph+i)]*e[:,None]; w=.017*e*ss(prog,prog-.25,u)*(1+.4*np.sin(u*14-t*5+i)); setv(o,tubev(p,np.maximum(w,1e-5),10)); o.hide_render=amt<.02
        s.arm.node_tree.nodes['S'].outputs[0].default_value=.9*amt
    def steam(s,t,base,amt=1.0):
        for i,o in enumerate(s.stv):
            u=np.linspace(0,1,30); ph=i*1.7; p=np.c_[base[0]+.05*math.cos(ph*2)+.03*np.sin(u*7-t*1.8+ph)*u,base[1]+.05*math.sin(ph*2)+.02*np.cos(u*6-t*1.5+ph)*u,base[2]+.07+.30*u]; setv(o,tubev(p,np.maximum(.013*np.sin(np.pi*u)*(1+.6*u),1e-5),10)); o.hide_render=False
        s.stm.node_tree.nodes['S'].outputs[0].default_value=.30*amt
    def heart(s,i,p,k,r=.10):
        a,b=s.hearts[i]; on=k>.01
        for o,q in((a,r*(.5+.5*k)),(b,r*.30*(.6+.4*k))): o.hide_render=not on; setm(o,m4(np.eye(3)*q,p))
        s.hm[i].node_tree.nodes['S'].outputs[0].default_value=1.0*k; s.hc[i].node_tree.nodes['S'].outputs[0].default_value=3*k
    def flower_at(s,p,R,size,strength):
        setm(s.flower,m4(np.asarray(R)*size,p)); s.flower.hide_render=strength<.01; s.flm.node_tree.nodes['E'].inputs[1].default_value=strength
    def threads(s,t,pts,k,center=None):
        prs=[(a,b) for i,a in enumerate(pts) for b in pts[i+1:]]
        for i,o in enumerate(s.th):
            a,b=prs[i%len(prs)]; a,b=np.array(a),np.array(b); u=np.linspace(0,1,50)*min(1,k*1.2); L=np.linalg.norm(b-a); ph=i*1.3; e=np.sin(np.pi*np.linspace(0,1,50)*min(1,k*1.2)); p=a+(b-a)*u[:,None]+np.c_[.05*np.sin(u*6+t*.8+ph),.05*np.cos(u*5+t*.7+ph),.10*np.sin(ph)+.06*np.sin(u*7+t*.9+ph)]*e[:,None]*L
            setv(o,tubev(p,.0022+.0022*np.maximum(np.sin(u*20-t*4+ph),0)**6,6)); o.hide_render=k<.02
        s.thm.node_tree.nodes['E'].inputs[1].default_value=2.2*min(1,k*2)
