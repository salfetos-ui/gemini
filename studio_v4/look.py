"""materials, eyes, lashes, brows and curls"""
import bpy,numpy as np; from human import *; from clay import mat,mesh
def N(nt,t,**k):
    n=nt.nodes.new(t)
    for a,b in k.items(): setattr(n,a,b)
    return n
def attr(me,n,x,t='FLOAT'):
    a=me.attributes.new(n,t,'POINT'); a.data.foreach_set('value' if t=='FLOAT' else ('color' if 'COLOR' in t else 'vector'),np.asarray(x,np.float32).ravel()); return a
def skinmat(col,lip,blush,freck=0,hair=(0,0,0)):
    m=bpy.data.materials.new('skin'); m.use_nodes=True; nt=m.node_tree; L=nt.links.new; p=nt.nodes['Principled BSDF']
    A=lambda n:N(nt,'ShaderNodeAttribute',attribute_name=n)
    def mix(a,b,f,bl='MIX'):
        x=N(nt,'ShaderNodeMix',data_type='RGBA',blend_type=bl); 
        for i,v in((6,a),(7,b)):
            if isinstance(v,tuple): x.inputs[i].default_value=(*v,1)
            else: L(v,x.inputs[i])
        L(f,x.inputs[0]) if not isinstance(f,float) else setattr(x.inputs[0],'default_value',f); return x.outputs[2]
    tc=N(nt,'ShaderNodeTexCoord'); n1=N(nt,'ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=26; n1.inputs['Detail'].default_value=3; L(tc.outputs['Object'],n1.inputs[0])
    r=N(nt,'ShaderNodeMapRange'); r.inputs[1].default_value=.35; r.inputs[2].default_value=.75; r.inputs[4].default_value=.35; L(n1.outputs[0],r.inputs[0])
    c=mix(col,tuple(np.array(col)*V(1.02,.80,.74)),r.outputs[0]); c=mix(c,blush,A('blush').outputs[2])
    if freck:
        vo=N(nt,'ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value=210; L(tc.outputs['Object'],vo.inputs[0]); q=N(nt,'ShaderNodeMapRange'); q.inputs[1].default_value=.16; q.inputs[2].default_value=.30; q.inputs[3].default_value=1; q.inputs[4].default_value=0; L(vo.outputs[0],q.inputs[0])
        g=N(nt,'ShaderNodeMath',operation='MULTIPLY'); L(q.outputs[0],g.inputs[0]); L(A('freck').outputs[2],g.inputs[1]); g2=N(nt,'ShaderNodeMath',operation='MULTIPLY'); L(g.outputs[0],g2.inputs[0]); sp=N(nt,'ShaderNodeSeparateColor'); L(vo.outputs['Color'],sp.inputs[0]); L(sp.outputs[0],g2.inputs[1]); c=mix(c,(.36,.13,.06),g2.outputs[0])
    c=mix(c,tuple(np.array(hair)*2.2),A('scalp').outputs[2]); c=mix(c,lip,A('lip').outputs[2]); L(c,p.inputs['Base Color'])
    ws=N(nt,'ShaderNodeMapRange'); ws.inputs[3].default_value=.42; ws.inputs[4].default_value=.0; ws.inputs[2].default_value=.5; L(A('scalp').outputs[2],ws.inputs[0]); L(ws.outputs[0],p.inputs['Subsurface Weight']); p.inputs['Subsurface Radius'].default_value=(1,.32,.18); p.inputs['Subsurface Scale'].default_value=.012
    ro=N(nt,'ShaderNodeMapRange'); ro.inputs[3].default_value=.52; ro.inputs[4].default_value=.33; L(A('lip').outputs[2],ro.inputs[0]); L(ro.outputs[0],p.inputs['Roughness'])
    n2=N(nt,'ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=900; L(tc.outputs['Object'],n2.inputs[0]); bu=N(nt,'ShaderNodeBump'); bu.inputs['Strength'].default_value=.10; bu.inputs['Distance'].default_value=.0006; L(n2.outputs[0],bu.inputs['Height']); L(bu.outputs[0],p.inputs['Normal'])
    p.inputs['Sheen Weight'].default_value=.12; p.inputs['Sheen Roughness'].default_value=.4; return m
def eyemat(iris,rim,glow,size=.61,pupil=.42,asp=(1,1,1.2)):
    """iris painted by angle to the gaze direction ('gaze' value node), so the ball may stay an ellipsoid"""
    m=bpy.data.materials.new('eye'); m.use_nodes=True; nt=m.node_tree; L=nt.links.new; p=nt.nodes['Principled BSDF']; 
    P=N(nt,'ShaderNodeAttribute',attribute_name='q'); g=N(nt,'ShaderNodeCombineXYZ',name='gaze',label='gaze'); g.inputs[1].default_value=-1
    M=lambda op,*a,**k:_m(nt,op,*a)
    nz=N(nt,'ShaderNodeVectorMath',operation='NORMALIZE'); L(P.outputs[1],nz.inputs[0]); gz=N(nt,'ShaderNodeVectorMath',operation='NORMALIZE'); L(g.outputs[0],gz.inputs[0])
    
    sub=N(nt,'ShaderNodeVectorMath',operation='SUBTRACT'); L(nz.outputs[0],sub.inputs[0]); L(gz.outputs[0],sub.inputs[1]); sc_=N(nt,'ShaderNodeVectorMath',operation='MULTIPLY'); L(sub.outputs[0],sc_.inputs[0]); sc_.inputs[1].default_value=asp; d=N(nt,'ShaderNodeVectorMath',operation='LENGTH'); L(sc_.outputs[0],d.inputs[0]); r=M('DIVIDE',d.outputs[1],size); sx=N(nt,'ShaderNodeSeparateXYZ'); L(sc_.outputs[0],sx.inputs[0]); an=M('ARCTAN2',sx.outputs[2],sx.outputs[0])
    cb=N(nt,'ShaderNodeCombineXYZ'); L(M('MULTIPLY',an,5.),cb.inputs[0]); L(M('MULTIPLY',r,.9),cb.inputs[1]); no=N(nt,'ShaderNodeTexNoise'); no.inputs['Scale'].default_value=2.4; no.inputs['Detail'].default_value=4; L(cb.outputs[0],no.inputs[0])
    cr=N(nt,'ShaderNodeValToRGB'); e=cr.color_ramp.elements; e[0].position=0; e[0].color=(.004,.003,.003,1); e[1].position=1; e[1].color=(.93,.91,.89,1)
    for pos,c in((pupil-.02,(.004,.003,.003)),(pupil+.05,tuple(np.array(iris)*.55)),(.62,iris),(.84,tuple(np.array(iris)*.7+np.array(rim)*.3)),(.93,rim),(.985,tuple(np.array(rim)*1.3))): x=e.new(pos); x.color=(*c,1)
    e[len(e)-1].position=1.06 if False else 1.0
    rr=M('ADD',r,M('MULTIPLY',M('SUBTRACT',no.outputs[0],.5),M('MULTIPLY',M('SUBTRACT',1.,r),.22))); rr2=M('MULTIPLY',rr,.985); L(rr2,cr.inputs[0])
    # light pools in the lower half of the iris
    low=N(nt,'ShaderNodeMapRange'); low.inputs[1].default_value=.05*size; low.inputs[2].default_value=-.8*size; L(sx.outputs[2],low.inputs[0]); ins=N(nt,'ShaderNodeMapRange'); ins.inputs[1].default_value=.92; ins.inputs[2].default_value=.70; L(r,ins.inputs[0]); inn=N(nt,'ShaderNodeMapRange'); inn.inputs[1].default_value=pupil; inn.inputs[2].default_value=pupil+.2; L(r,inn.inputs[0])
    f=M('MULTIPLY',M('MULTIPLY',low.outputs[0],ins.outputs[0]),M('MULTIPLY',inn.outputs[0],M('ADD',no.outputs[0],.35)))
    x=N(nt,'ShaderNodeMix',data_type='RGBA'); L(M('MINIMUM',f,1.),x.inputs[0]); L(cr.outputs[0],x.inputs[6]); x.inputs[7].default_value=(*glow,1); L(x.outputs[2],p.inputs['Base Color'])
    ha=N(nt,'ShaderNodeAttribute',attribute_name='shade'); mu=N(nt,'ShaderNodeMix',data_type='RGBA',blend_type='MULTIPLY'); mu.inputs[0].default_value=1; L(x.outputs[2],mu.inputs[6]); L(ha.outputs[0],mu.inputs[7]); L(mu.outputs[2],p.inputs['Base Color'])
    # painted catch-lights keep the look alive in any light
    ca=None
    for cx,cz,cr_,ce in((.30,.36,.21,1.),(-.34,-.40,.10,.45)):
        dx=M('SUBTRACT',sx.outputs[0],cx*size); dz=M('SUBTRACT',sx.outputs[2],cz*size); dd=M('SQRT',M('ADD',M('MULTIPLY',dx,dx),M('MULTIPLY',dz,dz))); q=N(nt,'ShaderNodeMapRange'); q.inputs[1].default_value=cr_*size; q.inputs[2].default_value=cr_*size*.72; q.inputs[4].default_value=ce; L(dd,q.inputs[0]); ca=q.outputs[0] if ca is None else M('ADD',ca,q.outputs[0])
    p.inputs['Roughness'].default_value=.25; p.inputs['Coat Weight'].default_value=1; p.inputs['Coat Roughness'].default_value=.02; p.inputs['Subsurface Weight'].default_value=.0
    em=N(nt,'ShaderNodeMath',operation='MULTIPLY'); L(M('MINIMUM',f,1.),em.inputs[0]); em.inputs[1].default_value=.18; L(M('ADD',em.outputs[0],M('MULTIPLY',ca,.9)),p.inputs['Emission Strength']); ec=N(nt,'ShaderNodeMix',data_type='RGBA'); L(M('MINIMUM',ca,1.),ec.inputs[0]); ec.inputs[6].default_value=(*glow,1); ec.inputs[7].default_value=(1,.97,.92,1); L(ec.outputs[2],p.inputs['Emission Color']); return m
def _m(nt,op,*a):
    n=nt.nodes.new('ShaderNodeMath'); n.operation=op
    for i,x in enumerate(a): nt.links.new(x,n.inputs[i]) if hasattr(x,'node') else setattr(n.inputs[i],'default_value',float(x))
    return n.outputs[0]
def hairmat(col,ro=.32,var=.25):
    m=bpy.data.materials.new('hair'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); L=nt.links.new; h=N(nt,'ShaderNodeBsdfHairPrincipled',parametrization='COLOR'); o=N(nt,'ShaderNodeOutputMaterial'); L(h.outputs[0],o.inputs[0])
    i=N(nt,'ShaderNodeHairInfo'); q=N(nt,'ShaderNodeValToRGB'); q.color_ramp.elements[0].color=(*[c*.55 for c in col],1); q.color_ramp.elements[1].color=(*[min(1,c*1.55) for c in col],1); L(i.outputs['Random'],q.inputs[0]); L(q.outputs[0],h.inputs['Color'])
    h.inputs['Roughness'].default_value=ro; h.inputs['Radial Roughness'].default_value=.45; h.inputs['Coat'].default_value=.1; h.inputs['Random Roughness'].default_value=.15; return m
def curves(n,P,R,m):
    """P: (strands,points,3), R: (strands,points) radius"""
    k,q,_=P.shape; c=bpy.data.hair_curves.new(n); c.add_curves([q]*k); c.attributes['position'].data.foreach_set('vector',P.astype(np.float32).ravel()); a=c.attributes.get('radius') or c.attributes.new('radius','FLOAT','POINT'); a.data.foreach_set('value',np.asarray(R,np.float32).ravel()); o=bpy.data.objects.new(n,c); bpy.context.scene.collection.objects.link(o); c.materials.append(m); return o
def ball(H,c,m,seg=64):
    e,r=H.eyeball(c); th=np.linspace(0,np.pi,seg//2+1); ph=np.linspace(0,2*np.pi,seg,endpoint=False); T,Q=np.meshgrid(th,ph,indexing='ij'); q=np.stack([np.sin(T)*np.cos(Q),np.sin(T)*np.sin(Q),np.cos(T)],-1).reshape(-1,3); F=[[i*seg+j,(i+1)*seg+j,(i+1)*seg+(j+1)%seg,i*seg+(j+1)%seg] for i in range(seg//2) for j in range(seg)]
    me=bpy.data.meshes.new('ball'); me.from_pydata((e+q*r).tolist(),[],F); me.shade_smooth(); attr(me,'q',q,'FLOAT_VECTOR'); up=q[:,2]; sh=1-.42*ss(.30,.62,up)*(q[:,1]<0)-.12*ss(.3,.7,np.abs(q[:,0])); attr(me,'shade',np.stack([sh,sh*.985+.01,sh*.98+.02,np.ones_like(sh)],1),'FLOAT_COLOR'); me.materials.append(m); o=bpy.data.objects.new('ball',me); bpy.context.scene.collection.objects.link(o); return o
