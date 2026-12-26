import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *; from creatures import *; import time
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; S=sys.argv[2]
sc.world=bpy.data.worlds.new('w'); b=sc.world.node_tree.nodes['Background']; b.inputs[0].default_value=(.35,.45,.8,1); b.inputs[1].default_value=.5
def area(loc,tgt,size,e,c):
    l=bpy.data.lights.new('a','AREA'); l.size=size; l.energy=e; l.color=c; o=link(bpy.data.objects.new('a',l)); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
cam=link(bpy.data.objects.new('c',bpy.data.cameras.new('c'))); sc.camera=cam
def look(p,t,f): cam.location=p; cam.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler(); cam.data.lens=f
sc.render.engine='CYCLES'; c=sc.cycles; c.samples=12; c.use_denoising=True; c.max_bounces=3; sc.render.resolution_x=sc.render.resolution_y=560; sc.view_settings.view_transform='AgX'
def shot(n): t=time.time(); sc.render.filepath=f'{S}/{sys.argv[1]}_{n}.png'; bpy.ops.render.render(write_still=True); print(n,time.time()-t)
if sys.argv[1]=='dove':
    area((1,-1,1),(0,0,.2),.6,14,(1,.88,.75)); area((-1,1,1),(0,0,.2),.6,14,(.7,.8,1)); D=Dove()
    mesh('floor',[(-5,-5,0),(5,-5,0),(5,5,0),(-5,5,0)],[(0,1,2,3)],mat('fl','#d8c8b8',.7))
    D.update(dict(pos=(0,0,0),yaw=.0)); look((.9,-.25,.28),(0,.05,.15),50); shot('a')
    D.update(dict(pos=(0,0,0),yaw=.3,spread=1,flap=.5,show=1,fan=1,beak=.8,head=(-.2,.1,.1))); look((.2,-1.4,.35),(0,.03,.22),45); shot('b')
    D.update(dict(pos=(0,0,0),yaw=.5,blink=.0,fan=.5)); look((.0,-.42,.28),(.02,-.07,.24),50); shot('c')
    D.update(dict(pos=(0,0,0),yaw=.9,spread=1,flap=.5,fan=.8,pitch=.4)); look((.2,-1.4,.55),(0,.03,.22),45); shot('d')
else:
    area((1.2,-1.6,1),(0,0,0),.8,45,(1,.85,.7)); area((-1.2,1,1),(0,0,.2),.8,60,(.6,.7,1)); B=Bear(); B.update(dict()); look((0,-2.4,.15),(0,0,0),50); shot('a')
