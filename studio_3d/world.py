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
TULLE=[]
def set_dissolve(x):
    for d in DIS: d.outputs[0].default_value=float(x)
    for y in TULLE: y.inputs[0].default_value=.68*(1-min(1,float(x)))
def orbmat(name,color,strength,power=2.5,veil=0):
    """soft ball of light, additive, fades at the rim"""
    m=glow(name,color,strength,additive=True); nt=m.node_tree; lw=N(nt,'ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5
    e=nt.nodes['E']; s=N(nt,'ShaderNodeValue'); s.name='S'; s.outputs[0].default_value=strength
    q=math_(nt,'MULTIPLY',s.outputs[0],math_(nt,'POWER',math_(nt,'SUBTRACT',1,lw.outputs['Facing']),power))
    if veil:
        g_=N(nt,'ShaderNodeNewGeometry'); mp=N(nt,'ShaderNodeMapping'); mp.name='DR'; no=N(nt,'ShaderNodeTexNoise'); no.inputs['Scale'].default_value=veil; no.inputs['Detail'].default_value=2; nt.links.new(g_.outputs['Position'],mp.inputs[0]); nt.links.new(mp.outputs[0],no.inputs['Vector']); q=math_(nt,'MULTIPLY',q,math_(nt,'MULTIPLY_ADD',no.outputs[0],3.2,-1.05,clamp=True))
    nt.links.new(q,e.inputs[1]); return m

TBX=(1.15,-.07)      # where the pie stands on the table
class World:
    def __init__(s):
        sc=bpy.context.scene; w=bpy.data.worlds.new('W'); sc.world=w; nt=w.node_tree; bg=next(n for n in nt.nodes if n.type=='BACKGROUND'); s.bg=bg
        tc=N(nt,'ShaderNodeTexCoord'); nt.links.new(sky(nt,tc.outputs['Generated']),bg.inputs[0]); bg.inputs[1].default_value=1.0; w.cycles.sampling_method='MANUAL'; w.cycles.sample_map_resolution=256
        s.room=[]; s.build(); s.meltrest(); s.fx()
    def meltrest(s):
        """everything but the island (table with the pie, rug) dissolves together with the walls"""
        cp={}; bpy.context.view_layer.update()
        for o in s.room:
            if o.type!='MESH' or not len(o.data.vertices) or o in s.pieparts: continue
            n=len(o.data.vertices); co=np.empty(n*3); o.data.vertices.foreach_get('co',co); c=np.array(o.matrix_world)@np.r_[co.reshape(-1,3).mean(0),1]
            if o.name.startswith('rug') or (math.hypot(c[0]-1.25,c[1])<.55 and c[2]<1.3 and not o.name.startswith(('cs','cl','cbk'))): continue
            for i,m in enumerate(o.data.materials):
                if m is None or not m.use_nodes or any(x.type=='MIX_SHADER' for x in m.node_tree.nodes): continue
                if m.name not in cp:
                    c_=m.copy(); c_.name=m.name+'~'; cp[m.name]=dissolving(c_)
                o.data.materials[i]=cp[m.name]
    def add(s,*o): s.room+=o; return o[0]
    def visible(s,v):
        for o in s.room: o.hide_render=not v
        for l in s.lights: l.hide_render=not v
    def build(s):
        A=s.add; wall=dissolving(mat('wall','#f1e0da',.85)); trim=dissolving(mat('trim','#fffaf5',.5)); 
        fl=mat('floor','#e2bf97',.38,Coat_Weight=.25); nt=fl.node_tree; br=N(nt,'ShaderNodeTexBrick'); br.offset=.37; tc=N(nt,'ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'],br.inputs[0])
        for k,v in dict(Color1=srgb('#ecd0ad'),Color2=srgb('#dcb78c'),Mortar=srgb('#b98f66')).items(): br.inputs[k].default_value=v
        for k,v in {'Scale':1,'Mortar Size':.003,'Brick Width':1.5,'Row Height':.16}.items(): br.inputs[k].default_value=v
        nt.links.new(br.outputs[0],pr(fl).inputs['Base Color']); dissolving(fl)
        cab=dissolving(mat('cab','#fbf1ea',.35,Coat_Weight=.3)); sage=dissolving(mat('sage','#9fcdbd',.4,Coat_Weight=.3)); gold=mat('gold','#e8c27a',.22,Metallic=1.0); s.gold=gold; s.hgold=hgold=dissolving(mat('hgold','#e8c27a',.22,Metallic=1.0))
        marble=mat('marble','#fdfafa',.15,Coat_Weight=.5); nt=marble.node_tree; tc=N(nt,'ShaderNodeTexCoord'); no=N(nt,'ShaderNodeTexNoise'); no.inputs['Scale'].default_value=2.2; no.inputs['Detail'].default_value=8; no.inputs['Distortion'].default_value=1.8; nt.links.new(tc.outputs['Object'],no.inputs['Vector']); nt.links.new(ramp(nt,no.outputs[0],[(.44,'#fdf9f8'),(.495,'#d9c6d8'),(.51,'#e9cf9f'),(.55,'#fdf9f8')]),pr(marble).inputs['Base Color'])
        def quad(n,p,m): return A(mesh(n,p,[(0,1,2,3)],m,smooth=False))
        quad('floor',[(-4,-4.4,0),(4,-4.4,0),(4,2.2,0),(-4,2.2,0)],fl)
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
        for i in range(3): A(box('sdr',(.66,.012,.40),(cx+(i-1)*.70,y-.335,.28),sage,.006)); A(tube('sh',np.array([(cx+(i-1)*.70-.09,y-.36,.40),(cx+(i-1)*.70+.09,y-.36,.40)]),[.007,.007],hgold,8))
        quad('left',[(-4,-4.4,0),(-4,2.2,0),(-4,2.2,H),(-4,-4.4,H)],wall); quad('right',[(3.3,2.2,0),(3.3,-4.4,0),(3.3,-4.4,H),(3.3,2.2,H)],wall); quad('ceil',[(-4,-1.2,H),(-4,2.2,H),(4,2.2,H),(4,-1.2,H)],trim)
        # counter run on the right of back wall
        cy=y-.32
        A(box('ctr',(2.95,.66,.045),(1.80,cy,.90),marble,.010)); 
        for i,(cx_,w_) in enumerate(((.68,.62),(2.05,.66),(2.76,.66))):
            A(box('cb',(w_,.60,.84),(cx_,cy,.45),cab,.006))
            for z,h in((.68,.30),(.28,.44)): A(box('dr',(w_-.03,.014,h),(cx_,cy-.305,z),cab,.006)); A(tube('hd',np.array([(cx_-.12,cy-.335,z+h/2-.06),(cx_+.12,cy-.335,z+h/2-.06)]),[.007,.007],hgold,8))
        # oven : an open box with a glass front and warm light
        ox=1.36; dark=dissolving(mat('ov','#3b3140',.4,Coat_Weight=.4)); inn=dissolving(mat('ovin','#5b3a2a',.6,emit=.25,emit_color='#ff9a4a'))
        for nme,sz,lc in(('t',(.66,.6,.16),(ox,cy,.79)),('b',(.66,.6,.12),(ox,cy,.08)),('l',(.06,.6,.6),(ox-.30,cy,.43)),('r',(.06,.6,.6),(ox+.30,cy,.43))): A(box('ov'+nme,sz,lc,dark,.004))
        A(box('ovbk',(.6,.02,.6),(ox,cy+.28,.43),inn,0)); A(box('ovfl',(.54,.56,.01),(ox,cy,.145),inn,0)); A(tube('ovh',np.array([(ox-.24,cy-.35,.735),(ox+.24,cy-.35,.735)]),[.011,.011],hgold,10))
        gl=bpy.data.materials.new('glass'); nt=gl.node_tree; p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); o=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'); t=N(nt,'ShaderNodeBsdfTransparent'); t.inputs[0].default_value=(1,.93,.88,1); g_=N(nt,'ShaderNodeBsdfGlossy'); g_.inputs['Roughness'].default_value=.05; mx=N(nt,'ShaderNodeMixShader'); mx.inputs[0].default_value=.08; nt.links.new(t.outputs[0],mx.inputs[1]); nt.links.new(g_.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],o.inputs[0]); s.glass=gl
        quad('ovg',[(ox-.27,cy-.30,.15),(ox+.27,cy-.30,.15),(ox+.27,cy-.30,.70),(ox-.27,cy-.30,.70)],gl)
        s.ovpos=V(ox,cy-.02,.27)
        for i in range(7): A(tube('rack',np.array([(ox-.27,cy-.24+i*.08,.262),(ox+.27,cy-.24+i*.08,.262)]),[.004,.004],gold,6))
        l=bpy.data.lights.new('ovl','AREA'); l.size=.4; l.energy=5; l.color=(1,.62,.3); s.ovl=link(bpy.data.objects.new('ovl',l)); s.ovl.location=(ox,cy-.05,.69)
        # upper shelves + LED + hood
        led=dissolving(mat('led','#fff0d8',.5,emit=3.0)); 
        for z in(1.50,1.92): A(box('shf',(2.5,.24,.035),(2.0,y-.12,z),trim,.006)); A(box('led',(2.4,.012,.008),(2.0,y-.22,z-.022),led,0))
        cer=[mat('c%d'%i,c,.3,Coat_Weight=.5) for i,c in enumerate(('#f6c9c4','#cfe3f7','#fff7ea','#d9cdf0','#bfe0d0'))]
        def pot(x,y_,z,k,m,leaf=True,h=1.0):
            A(lathe('pot',[(0,0),(.045*k,0),(.052*k,.01*k),(.068*k,.10*k),(.070*k,.11*k),(.060*k,.11*k),(.055*k,.095*k),(0,.095*k)],m,28,(x,y_,z)))
            if leaf: s.leaves(x,y_,z+.10*k,k,h)
        s.leafm=[mat('lf%d'%i,c,.45,emit=.10,emit_color='#bfffd0',Coat_Weight=.3) for i,c in enumerate(('#7fc99a','#a7dba0','#5fb594'))]
        s.lv={0:([],[]),1:([],[]),2:([],[])}
        pot(1.0,y-.12,1.52,1.0,cer[0]); pot(2.9,y-.12,1.94,1.2,cer[1]); pot(1.9,y-.12,1.94,.9,cer[3]); pot(-1.72,y-.16,z0,1.35,cer[2]); pot(2.85,cy+.1,.923,1.2,cer[4]); pot(-3.4,1.6,0,3.0,cer[2],h=1.6)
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
        s.dress(wall,trim,sage,cab,cer)
        s.curtains(); s.pie(); s.garden(); s.flushleaves()
        def area(loc,tgt,size,e,c):
            l=bpy.data.lights.new('a','AREA'); l.size=size; l.energy=e; l.color=c; o=link(bpy.data.objects.new('a',l)); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_glossy=False; return o
        su=bpy.data.lights.new('sun','SUN'); su.energy=5.5; su.angle=.05; su.color=(1,.80,.58); so=link(bpy.data.objects.new('sun',su)); so.rotation_euler=(Vector((.2,.6,0))-Vector((-2.6,5.2,3.0))).to_track_quat('-Z','Y').to_euler()
        s.sun=so; s.key=area((-1.8,-3.0,2.3),(0,.6,.9),2.2,48,(1,.82,.70)); s.fill=area((2.4,-2.6,2.0),(0,.6,.9),2.2,20,(.88,.84,1)); s.dl=area((-.55,1.05,1.35),(-.85,1.98,.80),.5,5,(1,.90,.80)); s.back=area((-.3,-1.9,2.55),(-.3,-4.3,1.1),2.4,30,(1,.86,.76)); s.lamp=area((-1.0,-3.75,1.35),(-1.0,-4.3,.9),.3,2.5,(1,.72,.42)); s.lights=[s.ovl,so,s.key,s.fill,s.dl,s.back,s.lamp]
    def dress(s,wall,trim,sage,cab,cer):
        """everything that makes it a lived-in home, on all four walls"""
        A=s.add; H=2.75; F=-4.3; D=dissolving; gold=s.gold; R=np.random.default_rng(11); ghost=[]
        wood=D(mat('wood','#c99a6b',.5,bump=('wave',(3,60,3),.12))); dwood=D(mat('dwood','#a87650',.5)); cream=D(mat('cream','#fbf0ea',.6)); rose=mat('rose','#eeb1b4',.8,Sheen_Weight=.6); mint=D(mat('mintw','#bfe0d3',.7)); mus=mat('must','#efc06a',.8,Sheen_Weight=.5); lil=mat('lil','#c9b7ea',.8,Sheen_Weight=.5); white=mat('whi','#fffaf6',.35,Coat_Weight=.5); ink=mat('ink','#4b4460',.5)
        warm=glow('bulb','#ffd9a0',7.0); shade=mat('shade','#ffe9cf',.8,emit=1.1,emit_color='#ffd6a0')
        def G(o): ghost.append(o); return A(o)          # seen by the camera, never steals light from the stage
        def rbox(n,sz,loc,m,b=.012,yaw=0): o=box(n,sz,loc,m,b); o.rotation_euler=(0,0,yaw); return o
        # front wall and the rest of the ceiling
        G(mesh('front',[(-4,F,0),(4,F,0),(4,F,H),(-4,F,H)],[(0,1,2,3)],wall,smooth=False)); G(mesh('ceil2',[(-4,F,H),(4,F,H),(4,-1.2,H),(-4,-1.2,H)],[(0,1,2,3)],trim,smooth=False))
        # panelling: baseboard, dado rail, battens
        dado=D(mat('dado','#fbf3ee',.6)); h=.92
        def panel(p0,p1,n_):
            p0,p1=V(*p0),V(*p1); L=np.linalg.norm(p1-p0); d=(p1-p0)/L; yaw=math.atan2(d[1],d[0]); c=(p0+p1)/2; n_=V(*n_)
            for sz,z,off in(((L,.012,h),h/2,.006),((L,.030,.045),h,.015),((L,.024,.12),.06,.012),((L,.05,.07),H-.035,.025)): G(rbox('pn',sz,tuple(c[:2]+n_*off)+(z,),dado if z<1.2 else trim,.005,yaw))
            for k in range(1,int(L/.46)): q=p0+d*k*.46; G(rbox('bt',(.035,.022,h-.12),tuple(q[:2]+n_*.011)+(h/2+.04,),dado,.004,yaw))
        panel((-4,F),(4,F),(0,1)); panel((-4,.42),(-4,2.2),(1,0)); panel((-4,F),(-4,-1.12),(1,0)); panel((3.3,F),(3.3,.75),(-1,0)); panel((-4,2.2),(-2.22,2.2),(0,-1))
        # doorway the boy runs in from
        th=np.linspace(np.pi,0,17); arch=[(-.35+.52*math.cos(t),1.55+.52*math.sin(t)) for t in th]; pts=[(-.87,0)]+arch+[(.17,0)]; hall=D(mat('hall','#ffe6cc',.9,emit=.55,emit_color='#ffd9b0'))
        G(mesh('hall',[(-3.985,a,b) for a,b in pts],[tuple(range(len(pts)))],hall,smooth=False)); G(tube('arch',np.array([(-3.98,a,b) for a,b in pts]),np.full(len(pts),.045),trim,10,ref=(1,0,0)))
        # pictures: a child's drawings and a family of hearts
        def frame(c,w,hh,axis,kind,fm=trim):
            c=V(*c); ax=V(0,1,0) if axis=='x' else V(1,0,0); n_=V(1,0,0) if axis=='x' and c[0]<0 else V(-1,0,0) if axis=='x' else V(0,1,0) if c[1]<0 else V(0,-1,0)
            sz=(.03,w,hh) if axis=='x' else (w,.03,hh); G(box('fr',sz,tuple(c),fm,.008)); sz=(.034,w-.07,hh-.07) if axis=='x' else (w-.07,.034,hh-.07); G(box('pp',sz,tuple(c),cream,.002))
            P=lambda u,v_: c+ax*u*w+V(0,0,v_*hh)+n_*.020
            def disc(u,v_,r,m): t=np.linspace(0,2*np.pi,28,endpoint=False); q=P(u,v_); G(mesh('dc',[q]+[q+ax*r*math.cos(a)+V(0,0,r*math.sin(a)) for a in t],[(0,i+1,(i+1)%28+1) for i in range(28)],m,smooth=False))
            def line(f_,r,m): G(tube('ln',np.array([P(*q) for q in f_]),np.full(len(f_),r),m,6))
            if kind=='sun': disc(0,.05,.09*w/.5,mus); [line([(.24*math.cos(a),.05+.24*math.sin(a)*w/hh),(.32*math.cos(a),.05+.32*math.sin(a)*w/hh)],.005,mus) for a in np.arange(10)*np.pi/5]; line([(u,-.30+.03*math.sin(u*20)) for u in np.linspace(-.38,.38,20)],.006,sage)
            if kind=='heart': t=np.linspace(0,2*np.pi,40); line([(.018*16*np.sin(a)**3,(.018*(13*np.cos(a)-5*np.cos(2*a)-2*np.cos(3*a)-np.cos(4*a)))*w/hh) for a in t],.008,rose)
            if kind=='bow':
                for r,m in((.36,rose),(.29,mus),(.22,sage),(.15,lil)): line([(r*math.cos(a),-.18+r*math.sin(a)*w/hh) for a in np.linspace(0,np.pi,24)],.011*w/.5,m)
            if kind=='bird': line([(-.32,.0),(-.18,.14),(0,.0),(.18,.14),(.32,.0)],.007,ink); line([(-.2,-.2),(-.1,-.12),(0,-.2),(.1,-.12),(.2,-.2)],.005,ink)
            if kind=='leaf': line([(0,-.38),(.02,0),(0,.36)],.005,sage); [line([(0,v_),(sx*.2,v_+.12)],.010,sage) for v_ in(-.25,-.08,.09) for sx in(-1,1)]
        frame((-3.97,.82,1.62),.44,.56,'x','sun'); frame((-3.97,1.34,1.80),.36,.36,'x','heart',s.gold); frame((-3.97,1.36,1.36),.36,.40,'x','bird'); frame((-3.97,1.82,1.60),.34,.52,'x','leaf')
        # books
        cols=[mat('bk%d'%i,c,.7) for i,c in enumerate(('#e9a3a1','#f0c987','#a9d4c4','#b7a9e0','#f7e6d2','#8fb6dc','#dba0c4'))]
        def books(x0,x1,y,z,ax='x',hmax=.24):
            x=x0
            while x<x1-.03:
                w=R.uniform(.022,.045); hh=R.uniform(.62,1)*hmax; m=cols[R.integers(7)]; o=rbox('bk',(w*.92,.15,hh) if ax=='x' else (.15,w*.92,hh),(x+w/2,y,z+hh/2) if ax=='x' else (y,x+w/2,z+hh/2),m,.003); G(o); x+=w
                if R.random()<.10: x+=.06
        def shelfunit(cx,w,y,dep,hh,n_,axis='x'):
            M=lambda a,b,z: (a,b,z) if axis=='x' else (b,a,z); S_=lambda a,b,z: (a,b,z) if axis=='x' else (b,a,z)
            for sx in(-1,1): G(box('su',S_(.035,dep,hh),M(cx+sx*(w/2-.017),y,hh/2),wood,.006))
            G(box('sub',S_(w,.02,hh),M(cx,y-(dep/2-.01),hh/2),dado,0))
            for k in range(n_+1):
                z=.05+k*(hh-.07)/n_; G(box('sh_',S_(w-.03,dep,.03),M(cx,y,z),wood,.005))
            return [.065+k*(hh-.07)/n_ for k in range(n_)],(hh-.07)/n_
        # front wall: bookcase, sideboard, arched window, armchair corner
        zs,dh=shelfunit(1.95,1.30,F+.17,.32,2.05,5)
        for i,z in enumerate(zs):
            if i in(0,2,3): books(1.36,1.36+[.95,0,.62,.85,0][i],F+.19,z,'x',dh*.78)
            if i==1:
                for x,m in((1.55,rose),(1.95,mint),(2.35,lil)): G(box('bsk',(.32,.26,.24),(x,F+.18,z+.13),m,.03))
        def plant(x,y,z,k,m,h=1.0): G(lathe('pot',[(0,0),(.045*k,0),(.052*k,.01*k),(.068*k,.10*k),(.070*k,.11*k),(.060*k,.11*k),(.055*k,.095*k),(0,.095*k)],m,28,(x,y,z))); s.leaves(x,y,z+.10*k,k,h)
        plant(2.30,F+.20,zs[2],1.0,cer[0]); plant(2.45,F+.20,zs[3],.9,cer[3]); plant(1.95,F+.19,zs[4],1.2,cer[2]); [G(lathe('jar2',[(0,0),(.05,0),(.055,.01),(.055,.12),(.04,.15),(.042,.17),(0,.17)],cer[i],28,(1.5+.13*i,F+.2,zs[4]))) for i in range(2)]
        G(box('sbd',(1.75,.40,.62),(-.35,F+.22,.47),sage,.012)); G(box('sbt',(1.82,.44,.035),(-.35,F+.22,.80),wood,.008)); [G(lathe('sl',[(0,0),(.014,0),(.02,.16),(0,.16)],dwood,14,(-.35+x,F+.22+y,0))) for x in(-.8,.8) for y in(-.14,.14)]
        for i in range(3): G(box('sbdr',(.55,.014,.54),(-.35+(i-1)*.57,F+.425,.47),sage,.008)); k_=sphere('kn',gold,.016,14,10); k_.location=(-.35+(i-1)*.57+.19,F+.445,.52); G(k_)
        # lamp, vase of tulips, radio, photo on the sideboard
        G(lathe('lb',[(0,0),(.07,0),(.075,.01),(.03,.05),(.05,.14),(.045,.22),(.012,.26),(.012,.34),(0,.34)],cer[1],30,(-1.0,F+.22,.818))); G(lathe('ls',[(.10,.30),(.155,.30),(.105,.50),(.10,.50)],shade,36,(-1.0,F+.22,.818)))
        def bouquet(x,y,z,k,ms,vm):
            G(lathe('vs',[(0,0),(.040*k,0),(.052*k,.03*k),(.050*k,.10*k),(.030*k,.15*k),(.036*k,.18*k),(.030*k,.18*k),(0,.15*k)],vm,30,(x,y,z)))
            for i in range(9):
                a=i*2.4; r=.035*k*(i%3+.6); top=V(x+math.cos(a)*r*1.7,y+math.sin(a)*r*1.4,z+(.33-.035*(i%3))*k); G(tube('stem',smoothpath([(x,y,z+.14*k),lerp(V(x,y,z+.14*k),top,.6)+V(0,0,.01),top],8),np.full(8,.0032*k),s.leafm[2],6))
                b_=sphere('bud',ms[i%len(ms)],1,16,12,lambda d:np.c_[d[:,0]*.024,d[:,1]*.024,d[:,2]*.032+.010*np.maximum(d[:,2],0)*np.cos(3*np.arctan2(d[:,1],d[:,0]))]*k); b_.location=tuple(top); G(b_)
        bouquet(.18,F+.22,.818,1.35,[rose,mus,lil],white); G(box('rad',(.26,.12,.16),(-.42,F+.22,.90),mint,.03)); G(lathe('dial',[(0,0),(.04,0),(.04,.01),(0,.01)],gold,24,(-.34,F+.29,.90))); s.room[-1].rotation_euler=(-math.pi/2,0,0)
        # round mirror-sun above it, drawings beside
        o=G(lathe('mir',[(0,0),(.27,0),(.27,.012),(0,.012)],mat('mirror','#f3eef8',.12,Metallic=.55),64,(-.35,F+.02,1.62))); o.rotation_euler=(-math.pi/2,0,0); t=np.linspace(0,2*np.pi,90); G(tube('mrr',np.c_[-.35+.285*np.cos(t),np.full(90,F+.03),1.62+.285*np.sin(t)],np.full(90,.022),gold,10,ref=(0,1,0)))
        for i in range(24): a=i*np.pi/12; r1=.44 if i%2 else .38; G(tube('ray',np.array([(-.35+.31*math.cos(a),F+.02,1.62+.31*math.sin(a)),(-.35+r1*math.cos(a),F+.02,1.62+r1*math.sin(a))]),[.007,.004],gold,6))
        frame((.52,F+.02,1.78),.42,.42,'y','heart',gold); frame((.56,F+.02,1.30),.50,.38,'y','bow'); frame((-1.28,F+.02,1.56),.40,.54,'y','leaf')
        # second window with evening light
        x0,x1=-3.25,-1.95; cx=(x0+x1)/2; rr=(x1-x0)/2; a2=[(x0,.95)]+[(cx+rr*math.cos(t),1.60+rr*.9*math.sin(t)) for t in np.linspace(np.pi,0,25)]+[(x1,.95)]
        sk=bpy.data.materials.new('skyw'); nt=sk.node_tree; nt.nodes.clear(); o_=N(nt,'ShaderNodeOutputMaterial'); e_=N(nt,'ShaderNodeEmission'); ge=N(nt,'ShaderNodeNewGeometry'); sp=N(nt,'ShaderNodeSeparateXYZ'); mr=N(nt,'ShaderNodeMapRange'); mr.inputs[1].default_value=.9; mr.inputs[2].default_value=2.2; nt.links.new(ge.outputs['Position'],sp.inputs[0]); nt.links.new(sp.outputs[2],mr.inputs[0]); nt.links.new(ramp(nt,mr.outputs[0],[(0,'#cfe9c6'),(.16,'#d8eecb'),(.20,'#ffe3cf'),(.55,'#ffc9d6'),(1,'#cdb8ee')]),e_.inputs[0]); e_.inputs[1].default_value=1.0; nt.links.new(e_.outputs[0],o_.inputs[0])
        G(mesh('win2',[(a,F+.012,b) for a,b in a2],[tuple(range(len(a2)))],D(sk),smooth=False)); G(tube('w2f',np.array([(a,F+.02,b) for a,b in a2+[a2[0]]]),np.full(len(a2)+1,.035),trim,10,ref=(0,1,0))); G(tube('w2m',np.array([(cx,F+.02,.95),(cx,F+.02,2.18)]),[.016,.016],trim,8)); G(tube('w2h',np.array([(x0,F+.02,1.55),(x1,F+.02,1.55)]),[.016,.016],trim,8)); G(box('w2s',(1.5,.16,.04),(cx,F+.08,.94),trim,.008)); plant(cx-.35,F+.09,.96,1.1,cer[0]); plant(cx+.38,F+.09,.96,.9,cer[4])
        # armchair with cushion, floor lamp, big plant
        def chairbox(x,y,yaw,m):
            for sz,loc in(((.78,.70,.22),(0,0,.30)),((.78,.20,.55),(0,-.32,.58)),((.17,.70,.36),(-.38,0,.42)),((.17,.70,.36),(.38,0,.42)),((.56,.50,.13),(0,.05,.45))):
                c_,s_=math.cos(yaw),math.sin(yaw); G(rbox('arm',sz,(x+loc[0]*c_-loc[1]*s_,y+loc[0]*s_+loc[1]*c_,loc[2]),m,.065,yaw))
            for a,b in((-.3,-.25),(.3,-.25),(-.3,.25),(.3,.25)): G(lathe('af',[(0,0),(.015,0),(.022,.2),(0,.2)],dwood,12,(x+a*math.cos(yaw)-b*math.sin(yaw),y+a*math.sin(yaw)+b*math.cos(yaw),0)))
            q=sphere('cus',mus,1,30,20,lambda d:np.sign(d)*np.abs(d)**.65*V(.19,.075,.17)); q.location=(x+.08*math.sin(yaw),y-.08*math.cos(yaw),.63); q.rotation_euler=(-.25,.15,yaw); G(q)
        chairbox(-2.9,-3.35,-.45,rose); G(lathe('fl',[(0,0),(.15,0),(.15,.015),(.014,.03),(.012,1.45),(0,1.45)],gold,26,(-3.55,-2.55,0))); G(lathe('fls',[(.12,1.36),(.21,1.36),(.14,1.64),(.12,1.64)],shade,36,(-3.55,-2.55,0))); plant(-1.55,F+.35,0,3.0,cer[2],1.5)
        # left wall bookcase, toy basket
        zs,dh=shelfunit(-1.95,1.25,-3.83,-.32,1.55,4,'y')
        for i,z in enumerate(zs):
            if i in(1,2): books(-2.52,-2.52+(.75 if i==1 else 1.05),-3.82,z,'y',dh*.76)
        [G(box('bsk',(.25,.33,.24),(-3.82,y,zs[0]+.13),m,.03)) for y,m in((-2.3,lil),(-1.92,mus),(-1.55,mint))]; plant(-3.82,-1.60,zs[1],.9,cer[1]); plant(-3.82,-2.2,1.55,1.4,cer[3],1.2); G(lathe('jar3',[(0,0),(.05,0),(.055,.01),(.055,.12),(.04,.15),(.042,.17),(0,.17)],cer[0],28,(-3.82,-1.75,1.55)))
        # fridge with drawings
        fg=D(mat('fridge','#cfe8df',.25,Coat_Weight=.6)); A(box('fr1',(.66,.74,1.12),(2.95,1.14,.60),fg,.05,5)); A(box('fr2',(.66,.74,.56),(2.95,1.14,1.45),fg,.05,5)); [A(tube('frh',np.array([(2.59,.86,a),(2.59,.86,b)]),[.013,.013],s.hgold,10)) for a,b in((.80,1.08),(1.25,1.50))]
        for y,z,k,wd in((1.18,1.50,'heart',.24),(1.05,.86,'sun',.26),(1.33,.80,'bird',.20)): frame((2.612,y,z),wd,wd*1.15,'x',k,cream)
        plant(2.95,1.14,1.73,1.6,cer[2],1.0)
        # right wall pictures
        frame((3.27,-.35,1.62),.60,.76,'x','bow'); frame((3.27,-1.05,1.75),.42,.42,'x','heart',gold); frame((3.27,-1.05,1.25),.42,.42,'x','leaf')
        # splashback tiles, counter life
        tl=D(mat('tile','#f4dfe6',.18,Coat_Weight=.6)); nt=tl.node_tree; br=N(nt,'ShaderNodeTexBrick'); tc=N(nt,'ShaderNodeTexCoord'); mp=N(nt,'ShaderNodeMapping'); mp.inputs['Rotation'].default_value=(math.pi/2,0,0); nt.links.new(tc.outputs['Object'],mp.inputs[0]); nt.links.new(mp.outputs[0],br.inputs[0])
        for k,v_ in dict(Color1=srgb('#f7e3ea'),Color2=srgb('#e9dcf3'),Mortar=srgb('#fffaf5')).items(): br.inputs[k].default_value=v_
        for k,v_ in {'Scale':1,'Mortar Size':.004,'Brick Width':.16,'Row Height':.075}.items(): br.inputs[k].default_value=v_
        nt.links.new(br.outputs[0],pr(tl).inputs['Base Color']); A(box('tiles',(2.95,.012,.56),(1.82,2.19,1.20),tl,0))
        ct=.923; cy=1.88; A(box('hob',(.52,.44,.008),(1.36,cy,ct+.003),mat('hob','#3b3140',.08,Coat_Weight=1),.004))
        kt=mat('kettle','#f3b9b3',.22,Coat_Weight=.8); A(lathe('ket',[(0,0),(.085,0),(.095,.01),(.090,.09),(.055,.135),(.02,.142),(.016,.16),(0,.165)],kt,36,(1.27,cy+.04,ct+.008))); A(tube('kh',np.array([(1.27+.075*math.cos(a),cy+.04,ct+.125+.085*math.sin(a)) for a in np.linspace(.15,np.pi-.15,16)]),np.full(16,.008),gold,8)); A(tube('ks',smoothpath([(1.19,cy+.04,ct+.05),(1.14,cy+.04,ct+.09),(1.115,cy+.04,ct+.135)],8),np.linspace(.020,.011,8),kt,12))
        A(lathe('pan',[(0,0),(.08,0),(.09,.01),(.092,.075),(.086,.075),(.08,.015),(0,.012)],cer[1],32,(1.50,cy-.03,ct+.008)))
        bd=box('board',(.24,.02,.34),(.72,2.13,ct+.17),wood,.03); bd.rotation_euler=(-.16,0,0); A(bd); bd=box('board2',(.18,.018,.26),(.88,2.10,ct+.13),dwood,.03); bd.rotation_euler=(-.18,0,0); A(bd)
        A(lathe('ut',[(0,0),(.045,0),(.05,.01),(.052,.12),(.046,.12),(.044,.02),(0,.02)],cer[3],28,(.48,2.03,ct)))
        for i,(a,b) in enumerate(((-.02,.0),(.018,.012),(.0,-.02),(.025,-.012))): A(tube('sp',np.array([(.48+a*.5,2.03+b*.5,ct+.03),(.48+a*2.2,2.03+b*2,ct+.25+.015*i)]),[.005,.005],wood,8)); q=sphere('spn',wood,1,14,10,lambda d:d*V(.018,.008,.026)); q.location=(.48+a*2.3,2.03+b*2.1,ct+.27+.015*i); A(q)
        loaf=mat('loaf','#d9954f',.6,bump=('noise',40,.4)); q=sphere('loaf',loaf,1,30,18,lambda d:np.c_[d[:,0]*.12,d[:,1]*.055,np.maximum(d[:,2],-.4)*.06+.02*0]); q.location=(.76,1.86,ct+.040); A(q); A(box('bdl',(.32,.17,.016),(.76,1.86,ct+.008),wood,.006)); [A(tube('ct',np.array([(.70+i*.045,1.86-.035,ct+.088),(.715+i*.045,1.86+.035,ct+.088)]),[.004,.004],cream,6)) for i in range(4)]
        # stand mixer
        mx=mat('mix','#9fd0c4',.22,Coat_Weight=.8); A(box('m1',(.16,.26,.035),(2.05,cy+.03,ct+.018),mx,.015)); A(box('m2',(.075,.085,.24),(2.05,cy+.12,ct+.14),mx,.03)); q=sphere('m3',mx,1,30,20,lambda d:d*V(.060,.145,.055)); q.location=(2.05,cy+.02,ct+.275); A(q); A(lathe('m4',[(0,0),(.04,0),(.075,.05),(.085,.11),(.080,.11),(.07,.05),(0,.01)],mat('steel','#f0ecf2',.15,Metallic=1),32,(2.05,cy-.035,ct+.036)))
        fb=[mat('f%d'%i,c,.35,Coat_Weight=.4) for i,c in enumerate(('#f2a24a','#e4574f','#f4cf5a','#a9c957'))]; A(lathe('fb',[(0,0),(.06,0),(.07,.01),(.125,.07),(.12,.072),(.065,.02),(0,.018)],cer[2],36,(2.42,cy,ct)))
        for i in range(7): a=i*2.1; r_=.055 if i<5 else .015; q=sphere('fr',fb[i%4],.036,20,14); q.location=(2.42+r_*math.cos(a),cy+r_*math.sin(a),ct+.065+(.045 if i>=5 else 0)); A(q)
        # table: cloth, flowers, plates, milk
        T=s.T; t=np.linspace(0,2*np.pi,8,endpoint=False); cl=mat('cloth','#f7c8c4',.9,Sheen_Weight=.4,bump=('wave',(150,150,0),.3)); A(lathe('mat_',[(0,.0),(.235,.0),(.238,.003),(0,.004)],cl,60,(TBX[0],TBX[1],.600))); bouquet(T[0]+.02,T[1]+.36,.600,1.05,[rose,mus,white,lil],cer[1])
        for i in range(3): A(lathe('pl',[(0,0),(.055,0),(.095,.012),(.093,.015),(.05,.005),(0,.005)],[white,cer[0],white][i],36,(T[0]+.30,T[1]-.20,.600+.009*i)))
        A(lathe('milk',[(0,0),(.028,0),(.034,.10),(.031,.10),(.029,.085),(0,.085)],white,24,(T[0]+.12,T[1]-.38,.600)))
        # chairs
        cw=mat('cwood','#c99a6b',.5)
        def chair(x,y,yaw,m):
            c_,s_=math.cos(yaw),math.sin(yaw); W=lambda a,b,z:(x+a*c_-b*s_,y+a*s_+b*c_,z); A(rbox('cs',(.38,.38,.035),W(0,0,.40),cw,.015,yaw)); q=sphere('cc',m,1,30,18,lambda d:np.sign(d)*np.abs(d)**.6*V(.18,.18,.030)); q.location=W(0,0,.435); q.rotation_euler=(0,0,yaw); A(q)
            for a in(-.15,.15):
                A(tube('cl',np.array([W(a,.15,.39),W(a*1.15,.18,0)]),[.017,.012],cw,10)); A(tube('cl',np.array([W(a*1.15,-.19,0),W(a,-.16,.40),W(a*.98,-.21,.80)]),[.012,.018,.014],cw,10))
            for z in(.60,.74): A(tube('cbk',smoothpath([W(-.15,-.19,z),W(0,-.225,z),W(.15,-.19,z)],10),np.c_[np.full(10,.030),np.full(10,.010)][:,::-1],10,ref=(0,0,1)) if 0 else tube('cbk',smoothpath([W(-.15,-.19,z),W(0,-.225,z),W(.15,-.19,z)],10),np.full(10,.017),cw,10))
        chair(1.98,-.10,math.pi/2+.1,rose); chair(1.78,-.72,.62,mint)
        # fairy lights round the window and along the front wall
        bulbs=[]; wire=mat('wr','#9aa58c',.7)
        def garland(P,n_):
            P=np.array(P); G(tube('gw',P,np.full(len(P),.0025),wire,5)); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; q=np.linspace(0,d[-1],n_); bulbs.extend(np.stack([np.interp(q,d,P[:,k]) for k in range(3)],1)-V(0,0,.014))
        garland([(-.90+1.13*math.cos(a),2.13,1.56+.93*math.sin(a)) for a in np.linspace(np.pi,0,60)],30)
        garland([(x,F+.05,2.50-.13*abs(math.sin((x+4)*np.pi/1.6))) for x in np.linspace(-3.9,3.2,120)],58); garland([(-3.95,y,2.50-.12*abs(math.sin((y+4)*np.pi/1.5))) for y in np.linspace(-4.2,2.1,110)],50)
        d=sphere_dirs(10,7); f0=[q[::-1] for q in gridfaces(7,10,cap=False)]; G(mesh('bulbs',np.concatenate([b+d*.013*V(1,1,1.3) for b in bulbs]),[tuple(np.array(q)+i*len(d)) for i in range(len(bulbs)) for q in f0],warm))
        for o in ghost: o.visible_diffuse=False; o.visible_shadow=False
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
        m=bpy.data.materials.new('tulle'); nt=m.node_tree; o=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'); nt.nodes.remove(next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')); a=N(nt,'ShaderNodeBsdfTranslucent'); a.inputs[0].default_value=srgb('#fff6fb'); d=N(nt,'ShaderNodeBsdfDiffuse'); d.inputs[0].default_value=srgb('#fff6fb'); t=N(nt,'ShaderNodeBsdfTransparent'); x=N(nt,'ShaderNodeMixShader'); x.inputs[0].default_value=.5; y=N(nt,'ShaderNodeMixShader'); y.inputs[0].default_value=.68; y.name='TU'; TULLE.append(y)
        nt.links.new(a.outputs[0],x.inputs[1]); nt.links.new(d.outputs[0],x.inputs[2]); nt.links.new(t.outputs[0],y.inputs[1]); nt.links.new(x.outputs[0],y.inputs[2]); nt.links.new(y.outputs[0],o.inputs[0])
        s.cur=[s.add(mesh('cur',np.zeros((30*70,3)),gridfaces(30,70,closed=False),m)) for _ in(0,1)]; s.add(tube('rod',np.array([(-2.35,2.08,2.52),(.55,2.08,2.52)]),[.012,.012],s.hgold,10)); s.update_curtains(0)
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
        s.arm=orbmat('aroma','#ffa8b8',.9,1.6,9); s.rib=[mesh('rib',np.zeros((60*14,3)),gridfaces(60,14),s.arm) for _ in range(5)]
        # steam
        s.stm=orbmat('steam','#fff2ea',.35,2.4,11); s.stv=[mesh('stm',np.zeros((30*14,3)),gridfaces(30,14),s.stm) for _ in range(7)]
        # hearts: boy, dove, pie, mom
        s.hm=[orbmat('heart%d'%i,c,0,3.0) for i,c in enumerate(('#ffc766','#ffc766','#ffc766','#ffc766'))]; s.hc=[orbmat('hc%d'%i,'#ffe9bd',0,2.6) for i in range(4)]
        s.hearts=[(sphere('hrt',s.hm[i],1,32,20),sphere('hrc',s.hc[i],1,24,16)) for i in range(4)]
        # flower of life
        s.flm=glow('flower','#ffdf9a',2.2,additive=True); t=np.linspace(0,2*np.pi,72); C=[(0,0)]+[(math.cos(a),math.sin(a)) for a in np.arange(6)*np.pi/3]+[(2*math.cos(a),2*math.sin(a)) for a in np.arange(6)*np.pi/3]+[(3**.5*math.cos(a),3**.5*math.sin(a)) for a in np.arange(6)*np.pi/3+np.pi/6]
        vs,fs,n=[],[],0; s.flc=[]
        for (a,b),r,w in [(c,1,.012) for c in C]+[((0,0),3,.018),((0,0),3.12,.010)]:
            v=tubev(np.c_[a+r*np.cos(t),0*t,b+r*np.sin(t)],w,6,ref=(0,1,0)); vs.append(v); fs+=[tuple(np.array(q)+n) for q in gridfaces(72,6,cap=False)]; n+=len(v)
        s.flower=mesh('flower',np.concatenate(vs),fs,s.flm)
        # threads
        s.thm=glow('thread','#ffe2a0',3.0,additive=True); s.nth=18; s.th=[mesh('thr',np.zeros((50*6,3)),gridfaces(50,6),s.thm) for _ in range(s.nth)]
        s.nsp=230; s.spr=rng.random((s.nsp,6)); s.spd=sphere_dirs(8,6); f_=gridfaces(6,8,cap=False); s.spk=mesh('spk',np.zeros((s.nsp*len(s.spd),3)),[tuple(np.array(q)+i*len(s.spd)) for i in range(s.nsp) for q in f_],glow('spkm','#ffc9a0',2.2))
        s.npt=90; s.petal=mesh('petal',np.zeros((s.npt*4,3)),[tuple(range(i*4,i*4+4)) for i in range(s.npt)],dissolving(mat('petal','#ffb9d2',.7,emit=.35,emit_color='#ffb9d2')),smooth=False); s.pr_=rng.random((s.npt,9)); s.room.append(s.petal)
        s.spoon=[tube('spo',np.array([(0,0,0),(0,0,.30)]),[.006,.007],mat('spw','#c99a6b',.5),10),sphere('spb',mat('spw2','#c99a6b',.5),1,16,12,lambda d:d*V(.022,.010,.030))]; s.room+=s.spoon
        s.off()
    def petals(s,t):
        r=s.pr_; z=2.6-((r[:,2]*3.2+t*(.16+.16*r[:,3]))%3.2); x=-3.4+5.6*r[:,0]+.30*np.sin(t*(.5+r[:,4])+r[:,5]*6)+.10*t*0; y=2.6+3.6*r[:,1]**1.4+.2*np.cos(t*.6+r[:,6]*6); a=t*(.8+1.6*r[:,7])+r[:,8]*6; b=t*(.6+r[:,3])+r[:,2]*6; k=.018+.012*r[:,5]
        e1=np.c_[np.cos(a),np.sin(a)*np.cos(b),np.sin(a)*np.sin(b)]; e2=np.c_[-np.sin(a),np.cos(a)*np.cos(b),np.cos(a)*np.sin(b)]; c=np.c_[x,y,z]; setv(s.petal,np.stack([c-e1*k[:,None],c-e2*(k*.6)[:,None],c+e1*k[:,None],c+e2*(k*.6)[:,None]],1).reshape(-1,3))
    def hold_spoon(s,top,tip):
        top,tip=np.array(top,float),np.array(tip,float); z=nz(top-tip); x=nz(np.cross((0,1,0),z)); y=np.cross(z,x); R=np.stack([x,y,z],1); setm(s.spoon[0],m4(R,tip)); setm(s.spoon[1],m4(R,tip)); [setattr(o,'hide_render',False) for o in s.spoon]
    def hideprops(s):
        s.spk.hide_render=True
        for o in s.spoon: o.hide_render=True
    def off(s):
        for o in [s.motes,s.flower]+s.rib+s.stv+s.th+[x for h in s.hearts for x in h]: o.hide_render=True
    def update_motes(s,t,c,ext,amt=1.0,size=.0045,clear=None):
        r=s.mr; n=s.nm; P=np.c_[(r[:,0]+.012*t*(r[:,3]-.5)+.02*np.sin(t*.5+r[:,4]*6))%1,(r[:,1]+.02*np.sin(t*.4+r[:,5]*6))%1,(r[:,2]+.018*t*(.4+r[:,6]))%1]-.5
        sz=size*(.4+r[:,7])*(.55+.45*np.sin(t*1.6+r[:,3]*20))*(np.arange(n)<amt*n)*np.sin((P[:,2]+.5)*np.pi)
        if clear is not None: W_=np.array(c)+P*np.array(ext); sz=sz*(1-(W_[:,1]<clear[1])*np.clip(1.6-np.hypot(W_[:,0]-clear[0],W_[:,2]-clear[2])/clear[3],0,1))      # keep faces free of sparks
        setv(s.motes,((np.array(c)+P*np.array(ext))[:,None]+s.oct[None]*sz[:,None,None]).reshape(-1,3)); s.motes.hide_render=False
    def aroma(s,t,a,b,amt,prog=1.0):
        a,b=np.array(a,float),np.array(b,float); u=np.linspace(0,1,60)
        for i,o in enumerate(s.rib):
            e=np.sin(np.pi*np.clip(u*.92+.04,0,1))**.6; bb=b+V(.015*(i-2),.01*(i%2),.020*(i-2)); m=lerp(a,b,.5)+V(0,-.12,-.16+.10*i); p=(1-u)[:,None]**2*a+2*(u*(1-u))[:,None]*m+(u**2)[:,None]*bb; ph=i*2.1-t*2.0+u*10
            p+=np.c_[.03*np.sin(ph),.05*np.cos(ph*.8),.045*np.sin(ph+i)]*e[:,None]; w=(.012+.003*i)*e*np.clip(ss(1.0,.78,u),.0,1)*ss(prog,prog-.25,u)*(1+.45*np.sin(u*11-t*3+i*2)); setv(o,tubev(p,np.maximum(w,1e-5),14)); o.hide_render=amt<.02
        s.arm.node_tree.nodes['S'].outputs[0].default_value=.16*amt; s.arm.node_tree.nodes['DR'].inputs['Location'].default_value=(t*.22,0,-t*.10)
        # the scent itself: a swirling stream of warm sparks that is breathed in
        n=s.nsp; r=s.spr; q=(r[:,0]+t*(.16+.05*r[:,1]))%1; m=lerp(a,b,.5)+V(0,-.10,.10); c=((1-q)**2)[:,None]*a+(2*q*(1-q))[:,None]*m+(q*q)[:,None]*b; R_=(.17*np.sin(np.pi*np.clip(q*.9+.06,0,1))**.8*(1-.55*q)+.006)*(.35+.65*r[:,2]); ph=r[:,3]*6.283+q*9+t*.5
        ax=nz(b-a); e1=nz(np.cross(ax,(0,0,1))); e2=np.cross(ax,e1); c=c+(R_*np.cos(ph))[:,None]*e1+(R_*np.sin(ph))[:,None]*e2; k=(.0024+.0042*r[:,4]**3)*np.clip(q/.1,0,1)*np.clip((1-q)/.12,0,1)*(.75+.25*np.sin(t*5+r[:,5]*6))*(q<prog*1.05)
        setv(s.spk,(c[:,None]+s.spd[None]*k[:,None,None]).reshape(-1,3)); s.spk.hide_render=amt<.02
    def steam(s,t,base,amt=1.0):
        for i,o in enumerate(s.stv):
            u=np.linspace(0,1,30); ph=i*2.4; rr=.075*math.sqrt((i+.5)/7); p=np.c_[base[0]+rr*math.cos(ph)+(.035*np.sin(u*6-t*1.3+ph)+.02*np.sin(u*11-t*1.9+ph*2))*u,base[1]+rr*math.sin(ph)+.03*np.cos(u*5-t*1.1+ph)*u,base[2]+.065+(.20+.05*(i%3))*u]; setv(o,tubev(p,np.maximum(.036*np.sin(np.pi*u)**.9*(.6+1.1*u)*(1+.3*np.sin(u*9-t*2+ph)),1e-5),14)); o.hide_render=False
        s.stm.node_tree.nodes['S'].outputs[0].default_value=.075*amt; s.stm.node_tree.nodes['DR'].inputs['Location'].default_value=(0,0,-t*.11)
    def heart(s,i,p,k,r=.10):
        a,b=s.hearts[i]; on=k>.01
        for o,q in((a,r*(.5+.5*k)),(b,r*.42*(.6+.4*k))): o.hide_render=not on; setm(o,m4(np.eye(3)*q,p))
        s.hm[i].node_tree.nodes['S'].outputs[0].default_value=.62*k; s.hc[i].node_tree.nodes['S'].outputs[0].default_value=1.15*k
    def flower_at(s,p,R,size,strength):
        setm(s.flower,m4(np.asarray(R)*size,p)); s.flower.hide_render=strength<.01; s.flm.node_tree.nodes['E'].inputs[1].default_value=strength
    def threads(s,t,pts,k,center=None):
        prs=[(a,b) for i,a in enumerate(pts) for b in pts[i+1:]]
        for i,o in enumerate(s.th):
            a,b=prs[i%len(prs)]; a,b=np.array(a),np.array(b); u=np.linspace(0,1,50)*min(1,k*1.2); L=np.linalg.norm(b-a); ph=i*1.3; e=np.sin(np.pi*np.linspace(0,1,50)*min(1,k*1.2)); p=a+(b-a)*u[:,None]+np.c_[.05*np.sin(u*6+t*.8+ph),.05*np.cos(u*5+t*.7+ph),.10*np.sin(ph)+.06*np.sin(u*7+t*.9+ph)]*e[:,None]*L
            setv(o,tubev(p,.0022+.0022*np.maximum(np.sin(u*20-t*4+ph),0)**6,6)); o.hide_render=k<.02
        s.thm.node_tree.nodes['E'].inputs[1].default_value=2.2*min(1,k*2)
