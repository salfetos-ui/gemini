"""Procedural 3D toolkit: meshes that are re-posed every frame with numpy."""
import bpy, math, numpy as np
from mathutils import Matrix, Vector, Euler
V = lambda *a: np.array(a, float)
def nz(v): v=np.asarray(v,float); return v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9)
def ss(a,b,x): t=np.clip((np.asarray(x,float)-a)/(b-a),0,1); return t*t*(3-2*t)
def lerp(a,b,t): return a+(b-a)*t
def srgb(h):
    h=h.lstrip('#'); c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(((x+.055)/1.055)**2.4 if x>.04045 else x/12.92 for x in c)+(1,)
def rot(yaw=0,pitch=0,roll=0):
    """yaw about Z, pitch about X (positive = look up), roll about Y; radians"""
    return np.array((Matrix.Rotation(yaw,3,'Z')@Matrix.Rotation(-pitch,3,'X')@Matrix.Rotation(roll,3,'Y')))
def m4(R,t,s=(1,1,1)):
    M=np.eye(4); M[:3,:3]=np.asarray(R)@np.diag(np.broadcast_to(s,3)); M[:3,3]=t; return M

# ---------- materials ----------
def mat(name,color='#ffffff',rough=.6,emit=0,emit_color=None,vcol=False,bump=None,**kw):
    m=bpy.data.materials.new(name); nt=m.node_tree
    p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    col=srgb(color) if isinstance(color,str) else color
    p.inputs['Base Color'].default_value=col; p.inputs['Roughness'].default_value=rough
    if emit: p.inputs['Emission Color'].default_value=srgb(emit_color) if emit_color else col; p.inputs['Emission Strength'].default_value=emit
    for k,v in kw.items():
        k=k.replace('_',' ').title().replace('Ior','IOR')
        p.inputs[k].default_value=srgb(v) if isinstance(v,str) else v
    if vcol:
        a=nt.nodes.new('ShaderNodeAttribute'); a.attribute_name='Col'; nt.links.new(a.outputs['Color'],p.inputs['Base Color'])
    if bump:
        kind,scale,strength=bump
        tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); 
        mp.inputs['Scale'].default_value=scale if hasattr(scale,'__len__') else (scale,)*3
        t=nt.nodes.new({'noise':'ShaderNodeTexNoise','wave':'ShaderNodeTexWave','voronoi':'ShaderNodeTexVoronoi'}[kind])
        t.inputs['Scale'].default_value=1
        b=nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value=strength; b.inputs['Distance'].default_value=.01
        nt.links.new(tc.outputs['Object'],mp.inputs[0]); nt.links.new(mp.outputs[0],t.inputs['Vector']); nt.links.new(t.outputs[0],b.inputs['Height']); nt.links.new(b.outputs[0],p.inputs['Normal'])
    m['p']=p.name
    return m
def pr(m): return m.node_tree.nodes[m['p']]
def glow(name,color,strength,alpha=None,additive=False):
    """emission; additive=True -> adds light over what is behind"""
    m=bpy.data.materials.new(name); nt=m.node_tree; nt.nodes.clear()
    o=nt.nodes.new('ShaderNodeOutputMaterial'); e=nt.nodes.new('ShaderNodeEmission'); e.name='E'
    e.inputs[0].default_value=srgb(color) if isinstance(color,str) else color; e.inputs[1].default_value=strength
    if additive:
        t=nt.nodes.new('ShaderNodeBsdfTransparent'); a=nt.nodes.new('ShaderNodeAddShader')
        nt.links.new(e.outputs[0],a.inputs[0]); nt.links.new(t.outputs[0],a.inputs[1]); nt.links.new(a.outputs[0],o.inputs[0])
    else: nt.links.new(e.outputs[0],o.inputs[0])
    return m

# ---------- mesh objects ----------
def link(o,col=None): (col or bpy.context.scene.collection).objects.link(o); return o
def mesh(name,v,f,material=None,smooth=True,col=None):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in v],[],[tuple(map(int,q)) for q in f]); 
    if smooth: me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool))
    o=bpy.data.objects.new(name,me)
    if material: me.materials.append(material)
    if col is not None: setcol(o,col)
    me.update(); return link(o)
def setcol(o,c):
    me=o.data; a=me.attributes.get('Col') or me.attributes.new('Col','FLOAT_COLOR','POINT')
    c=np.asarray(c,float); 
    if c.shape[1]==3: c=np.c_[c,np.ones(len(c))]
    a.data.foreach_set('color',c.ravel().astype(np.float32))
def setv(o,v): o.data.vertices.foreach_set('co',np.asarray(v,np.float32).ravel()); o.data.update()
def setm(o,M): o.matrix_world=Matrix(np.asarray(M).tolist())
def gridfaces(n,m,closed=True,cap=True):
    """n rings of m verts"""
    f=[]
    for i in range(n-1):
        for j in range(m if closed else m-1):
            k=(j+1)%m; f.append((i*m+j,i*m+k,(i+1)*m+k,(i+1)*m+j))
    if cap and closed: f.append(tuple(range(m))[::-1]); f.append(tuple(range((n-1)*m,n*m)))
    return f
def smoothpath(P,n):
    """Catmull-Rom resample"""
    P=np.asarray(P,float); Q=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]); out=[]
    for u in np.linspace(0,len(P)-1-1e-6,n):
        i=int(u); t=u-i; a,b,c,d=Q[i:i+4]
        out.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.array(out)
def tubev(P,R,m=20,ref=(0,-1,0),flat=1.0):
    """swept rings; R (n,) or (n,2)"""
    P=np.asarray(P,float); n=len(P); R=np.asarray(R,float); R=np.full(n,R) if R.ndim==0 else R; R=np.c_[R,R*flat] if R.ndim==1 else R
    T=nz(np.gradient(P,axis=0)); u=np.asarray(ref,float); out=[]
    th=np.linspace(0,2*np.pi,m,endpoint=False)
    for i in range(n):
        u=u-T[i]*u.dot(T[i])
        if np.linalg.norm(u)<1e-4: u=np.cross(T[i],(1,0,0))
        u=u/np.linalg.norm(u); w=np.cross(T[i],u)
        out.append(P[i]+np.outer(np.cos(th),w)*R[i,0]-np.outer(np.sin(th),u)*R[i,1])
    return np.concatenate(out)
def tube(name,P,R,material,m=20,**k):
    return mesh(name,tubev(P,R,m,**k),gridfaces(len(P),m),material)
def sphere_dirs(nu=64,nv=40):
    th=np.linspace(0,np.pi,nv); ph=np.linspace(0,2*np.pi,nu,endpoint=False)
    return np.array([(np.sin(t)*np.cos(p),np.sin(t)*np.sin(p),np.cos(t)) for t in th for p in ph])
def sphere(name,material,r=1,nu=48,nv=28,fn=None):
    d=sphere_dirs(nu,nv); v=d*r if fn is None else fn(d)
    return mesh(name,v,[q[::-1] for q in gridfaces(nv,nu,cap=False)],material)
def lathe(name,prof,material,m=48,loc=(0,0,0)):
    th=np.linspace(0,2*np.pi,m,endpoint=False); v=[(r*math.cos(t),r*math.sin(t),z) for r,z in prof for t in th]
    o=mesh(name,v,gridfaces(len(prof),m),material); o.location=loc; return o
def box(name,size,loc,material,bevel=.008,seg=3):
    x,y,z=[s/2 for s in size]
    v=[(a*x,b*y,c*z) for a in(-1,1) for b in(-1,1) for c in(-1,1)]
    f=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    o=mesh(name,v,f,material,smooth=bevel>0); o.location=loc
    if bevel:
        b=o.modifiers.new('b','BEVEL'); b.width=bevel; b.segments=seg; b.harden_normals=True
    return o
def blob(name,caps,material,voxel=.004,smooth=6):
    """smooth union of capsules [(p0,p1,r0,r1)...]"""
    vs,fs,k=[],[],0; d=sphere_dirs(14,9); fc=[q[::-1] for q in gridfaces(9,14,cap=False)]
    for p0,p1,r0,r1 in caps:
        p0,p1=np.array(p0,float),np.array(p1,float); n=max(2,int(np.linalg.norm(p1-p0)/(min(r0,r1)*.35))+1)
        for t in np.linspace(0,1,n):
            vs.append(d*(r0+(r1-r0)*t)+p0+(p1-p0)*t); fs+= [tuple(np.array(q)+k) for q in fc]; k+=len(d)
    o=mesh(name,np.concatenate(vs),fs,material)
    r=o.modifiers.new('r','REMESH'); r.mode='VOXEL'; r.voxel_size=voxel; r.use_smooth_shade=True
    s=o.modifiers.new('s','SMOOTH'); s.iterations=smooth; s.factor=.5
    dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    import bmesh; bm=bmesh.new(); bm.from_mesh(me)
    if bm.calc_volume(signed=True)<0: bmesh.ops.reverse_faces(bm,faces=bm.faces); bm.to_mesh(me)
    bm.free(); o.modifiers.clear(); o.data=me
    if material and not me.materials: me.materials.append(material)
    return o
def hair(name,strands,material,r0=.0011,r1=.0003):
    """strands: (n,k,3)"""
    S=np.asarray(strands,np.float32); n,k=S.shape[:2]; cu=bpy.data.hair_curves.new(name); cu.add_curves([k]*n)
    cu.attributes['position'].data.foreach_set('vector',S.ravel())
    a=cu.attributes.get('radius') or cu.attributes.new('radius','FLOAT','POINT')
    a.data.foreach_set('value',np.tile(np.linspace(r0,r1,k),n).astype(np.float32))
    cu.materials.append(material); return link(bpy.data.objects.new(name,cu))
def ik(a,b,l1,l2,hint):
    """two bone ik -> joint, end"""
    a,b,h=map(lambda x:np.asarray(x,float),(a,b,hint)); d=b-a; L=np.linalg.norm(d); M=(l1+l2)*.998
    if L>M: b=a+d/L*M; d=b-a; L=M
    L=max(L,abs(l1-l2)+.01); x=d/np.linalg.norm(d); c=(l1*l1-l2*l2+L*L)/(2*L); hh=math.sqrt(max(l1*l1-c*c,0))
    p=h-x*h.dot(x); p=p/(np.linalg.norm(p)+1e-9); return a+x*c+p*hh,b
