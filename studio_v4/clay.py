import sys,os; sys.path.insert(0,'/home/user/gemini/studio_v4'); import bpy,numpy as np; from human import *
from cast import CAST,LOOK,EX
S='/tmp/claude-0/s/355318394878/scratchpad/'
def scene(w,h,spp):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; r=sc.render; r.engine='CYCLES'; sc.cycles.samples=spp; sc.cycles.use_denoising=True; r.resolution_x,r.resolution_y=w,h; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.view_transform='AgX'
    wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True; b=wd.node_tree.nodes['Background']; b.inputs[0].default_value=(.95,.80,.66,1); b.inputs[1].default_value=.30
    l=bpy.data.lights.new('k','AREA'); l.energy=38; l.color=(1,.93,.84); l.size=1.5; o=bpy.data.objects.new('k',l); sc.collection.objects.link(o); o.location=(1.2,-2,2.2); 
    from mathutils import Vector
    o.rotation_euler=(Vector((0,0,1))-o.location).to_track_quat('-Z','Y').to_euler()
    for q,e_,z_,cc in((( -1.6,1.2,2.0),60,.8,(1,.80,.55)),((-1.4,-1.6,1.0),9,1.6,(.8,.88,1))):  # rim_, fill
        l=bpy.data.lights.new('r','AREA'); l.energy=e_; l.size=z_; l.color=cc; o=bpy.data.objects.new('r',l); sc.collection.objects.link(o); o.location=q; o.rotation_euler=(Vector((0,0,.4))-o.location).to_track_quat('-Z','Y').to_euler()
    cd=bpy.data.cameras.new('c'); c=bpy.data.objects.new('c',cd); sc.collection.objects.link(c); sc.camera=c
    return sc,c
def look(c,p,t,f): from mathutils import Vector; c.location=p; c.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler(); c.data.lens=f
def mat(n,col,ro=.5,sssw=0):
    m=bpy.data.materials.new(n); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value=(*col,1); p.inputs['Roughness'].default_value=ro; p.inputs['Subsurface Weight'].default_value=sssw; p.inputs['Subsurface Scale'].default_value=.02; return m
def mesh(n,v,F,m,sub=1):
    u=sorted({i for f in F for i in f}); mp={a:b for b,a in enumerate(u)}; me=bpy.data.meshes.new(n); me.from_pydata(v[u].tolist(),[],[[mp[i] for i in f] for f in F]); me.shade_smooth(); o=bpy.data.objects.new(n,me); bpy.context.scene.collection.objects.link(o); me.materials.append(m)
    if sub: s=o.modifiers.new('s','SUBSURF'); s.levels=s.render_levels=sub
    return o
