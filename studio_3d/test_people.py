import sys,os; sys.path.insert(0,os.path.dirname(__file__))
from lib import *; from people import *; import time
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
sc.world=bpy.data.worlds.new('w'); sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.75,.8,1,1); sc.world.node_tree.nodes['Background'].inputs[1].default_value=.6
who=sys.argv[1]; P=Boy() if who=='boy' else Mom()
P.update(dict(pos=(0,0,0),yaw=.0,face=dict(open=0,smile=.7,blink=0),head=(0,0,0)))
mesh('floor',[(-5,-5,0),(5,-5,0),(5,5,0),(-5,5,0)],[(0,1,2,3)],mat('fl','#d8c8b8',.7))
def area(loc,tgt,size,e,c):
    l=bpy.data.lights.new('a','AREA'); l.size=size; l.energy=e; l.color=c; o=link(bpy.data.objects.new('a',l)); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
h=P.headpos[2]
area((1.5,-2,h+1),(0,0,h),1,60,(1,.85,.7)); area((-1.5,1.5,h+1),(0,0,h),1,60,(.7,.8,1))
cam=link(bpy.data.objects.new('c',bpy.data.cameras.new('c'))); sc.camera=cam
def look(p,t,f): cam.location=p; cam.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler(); cam.data.lens=f
sc.render.engine='CYCLES'; c=sc.cycles; c.samples=24; c.use_denoising=True; c.max_bounces=3; sc.render.resolution_x=640; sc.render.resolution_y=640; sc.view_settings.view_transform='AgX'
S=sys.argv[2]
def shot(n):
    t=time.time(); sc.render.filepath=f'{S}/{who}_{n}.png'; bpy.ops.render.render(write_still=True); print(n,time.time()-t)
look((.25,-1.1,h+.03),(0,0,h),50); shot('a')
P.update(dict(pos=(0,0,0),yaw=.6,face=dict(open=.7,smile=.6,brow=.6,gx=.3),head=(.0,.1,.05),lean=.1,hl=dict(p=(.25,-.25,P.torso*.8),open=1,palm=(0,0,1)))) 
shot('b')
look((.4,-2.3*h/.8,h*.7),(0,0,h*.55),50); shot('c')
