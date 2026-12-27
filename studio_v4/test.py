import sys,time; t0=time.time(); sys.path.insert(0,'/home/user/gemini/studio_v4'); from cloth import *; import clay
S=clay.S
def stage(w,h,spp):
    sc,c=clay.scene(w,h,spp); fl=clay.mat('fl',(.55,.42,.30),.6); bpy.ops.mesh.primitive_plane_add(size=12); bpy.context.object.data.materials.append(fl); return sc,c
P=dict(boy=dict(pos=(0,0,0),yaw=.25,head=(-.15,.05,.06),hr=dict(p=(-.155,-.05,-.005)),hl=dict(p=(.150,-.050,-.005)),face=dict(smile=.7,brow=.3,gaze=(.2,-2,.85))),
 mom=dict(pos=(0,0,0),yaw=.25,head=(-.15,-.05,.06),hl=dict(p=(.26,-.22,.20),dir=(.5,-.7,.2),palm=(-.2,-.3,1),pose='open'),hr=dict(p=(-.17,-.05,.03)),face=dict(smile=.75,brow=.3,gaze=(.2,-2.4,1.3))))
if __name__=='__main__':
    who=sys.argv[1]; views=sys.argv[2].split(','); sc,c=stage(500,620,20); A=(Boy4 if who=='boy' else Mom4)(); print('built',time.time()-t0); p=P[who]; A.update(p); print('posed',time.time()-t0); h=A.headpos; H=1.0 if who=='boy' else 1.6; print('ank',A.ank,'head',h)
    for n in views:
        if n=='full': clay.look(c,(-.5*H,-3.2*H,.75*H),(0,0,.50*H),70)
        if n=='back': clay.look(c,(1.2*H,2.8*H,.85*H),(0,0,.50*H),70)
        if n=='face': clay.look(c,tuple(h+V(-.28,-1.25,.02)),tuple(h+V(0,0,-.01)),85)
        if n=='bust': clay.look(c,tuple(h+V(-.3,-1.6,-.0)),tuple(h+V(0,0,-.12)),60)
        if n=='front': clay.look(c,tuple(h+V(.25,-1.1,.05)),tuple(h+V(0,0,.02)),85)
        if n=='left': clay.look(c,tuple(h+V(1.1,-.35,.05)),tuple(h+V(0,0,.02)),85)
        if n=='right': clay.look(c,tuple(h+V(-1.1,-.15,.05)),tuple(h+V(0,0,.02)),85)
        if n=='nape': clay.look(c,tuple(h+V(.35,1.1,.15)),tuple(h+V(0,0,.02)),85)
        sc.render.filepath=f'{S}gz/t_{who}_{n}.png'; bpy.ops.render.render(write_still=True); print(n,time.time()-t0)
