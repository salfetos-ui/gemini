"""python3 test_people.py boy|mom outdir : turnaround + expressions + hands"""
import sys,os; sys.path.insert(0,os.path.dirname(__file__))
from lib import *; from people import *; import time
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
sc.world=bpy.data.worlds.new('w'); bg=sc.world.node_tree.nodes['Background']; bg.inputs[0].default_value=(.85,.8,.95,1); bg.inputs[1].default_value=.55
who,S=sys.argv[1:3]; want=sys.argv[3].split(',') if len(sys.argv)>3 else None; P=Boy() if who=='boy' else Mom()
mesh('floor',[(-5,-5,0),(5,-5,0),(5,5,0),(-5,5,0)],[(0,1,2,3)],mat('fl','#d8c8d8',.7))
def area(loc,tgt,size,e,c):
    l=bpy.data.lights.new('a','AREA'); l.size=size; l.energy=e; l.color=c; o=link(bpy.data.objects.new('a',l)); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
P.update(dict(pos=(0,0,0))); h=P.headpos[2]
area((1.5,-2,h+1),(0,0,h),1,55,(1,.85,.7)); area((-1.5,1.5,h+1),(0,0,h),1,60,(.7,.8,1))
cam=link(bpy.data.objects.new('c',bpy.data.cameras.new('c'))); sc.camera=cam
def look(p,t,f): cam.location=p; cam.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler(); cam.data.lens=f
sc.render.engine='CYCLES'; c=sc.cycles; c.samples=10; c.use_denoising=True; c.max_bounces=2; sc.render.resolution_x=480; sc.render.resolution_y=480; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - High Contrast'; sc.view_settings.exposure=.2; sc.render.use_persistent_data=True
H=V(0,0,h); base=dict(pos=(0,0,0)); T=P.torso
def shot(n,cam_,f,**k):
    if want and n not in want: return
    d=dict(base); d.update(k); P.update(d); look(cam_[0],cam_[1],f); sc.render.filepath=f'{S}/{who}_{n}.png'; bpy.ops.render.render(write_still=True)
fc=((.15,-1.1,h+.02),H+V(0,0,-.02))
shot('1front',fc,50,face=dict(smile=.6,gaze=(.15,-1.1,h+.02)))
shot('2q',((.75,-.85,h+.02),H),50,face=dict(smile=.7,open=.6,gaze=(.75,-.85,h)))
shot('3prof',((1.1,-.12,h),H),50,face=dict(smile=.6,gaze=(0,-2,h)))
shot('4down',fc,50,face=dict(smile=.6,brow=.4,gaze=(0,-.5,h-.35)),head=(0,-.15,0))
shot('5up',fc,50,face=dict(smile=.3,brow=.8,gaze=(-.8,-1.0,h+.5)))
shot('6blink',fc,50,face=dict(smile=.8,blink=.55))
shot('7closed',fc,50,face=dict(smile=.9,blink=1))
shot('8body',((.5,-2.6*h/.8,h*.75),(0,0,h*.55)),50,face=dict(smile=.7,gaze=(.5,-2.5,h)),hl=dict(p=(.25*T/.285,-.16,T*.9),open=1,palm=(-.3,-.5,.8)))
k=1.6 if who=='mom' else 1; tg=V(.02,-.27*k,T*.75)
for n,po in(('h1relax','relax'),('h2open','open'),('h3point','point'),('h4stroke','stroke'),('h5cup','cup')):
    P.update(dict(pos=(0,0,0))); w=V(0,-.27*k,P.hip+T*.75); shot(n,(w+V(.30*k,-.42*k,.16*k),w+V(0,-.02,.0)),70,hl=dict(p=tg,pose=po,dir=(-.35,-1,.15),palm=(-.7,0,.5) if n!='h4stroke' else (0,0,-1)))
