"""Builds the 4x textures (assets/*.png) from the prepared cutouts in $WORK."""
import cv2,numpy as np,os
W=os.environ['WORK'];O=os.path.join(os.path.dirname(os.path.abspath(__file__)),'assets')
up=cv2.imread(W+'/up4.png').astype(np.float32); bg=cv2.imread(W+'/bg4.png').astype(np.float32); S=(2304,3072)
p0=cv2.resize(cv2.imread(W+'/p0.png'),S,interpolation=cv2.INTER_CUBIC).astype(np.float32)
yy,xx=np.mgrid[0:3072,0:2304].astype(np.float32); X=xx/4;Y=yy/4
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
icon=1-ss(26,32,np.hypot(X-534,Y-727)); up=up*(1-icon[...,None])+p0*icon[...,None]
# room: true pixels wherever the room was visible
k=cv2.resize(np.load(W+'/bgk.npy').astype(np.float32),S); k=cv2.GaussianBlur(cv2.dilate(k,np.ones((25,25))),(0,0),8)[...,None]
room=up*(1-k)+bg*k
# take the baked bright spot out of the window where the dove's glow was
feet=ss(318,326,Y)*(1-ss(343,349,Y))*ss(38,46,X)*(1-ss(92,99,X))
roomd=room*(1-feet[...,None])+up*feet[...,None]
def edge(im): # crop the screenshot's border line
    return cv2.resize(im[12:3060,8:2296],S,interpolation=cv2.INTER_CUBIC) if False else im
cv2.imwrite(O+'/room.jpg',room,[1,95]);cv2.imwrite(O+'/roomd.jpg',roomd,[1,95])
def tex(n):
    m=cv2.imread(f'{W}/mt_{n}.png',-1); m=cv2.resize(m,S,interpolation=cv2.INTER_CUBIC).astype(np.float32); a=np.clip(m[...,3:]/255,0,1)
    c=np.where(a>.97,up,m[...,:3]); w=np.clip((a-.9)/.1,0,1); c=up*w+m[...,:3]*(1-w); return c,a[...,0]
def save(n,c,a): cv2.imwrite(f'{O}/{n}.png',np.dstack([c*a[...,None],a*255]).clip(0,255).astype(np.uint8),[cv2.IMWRITE_PNG_COMPRESSION,1])
def lid(c,ex,ey,rx,ry,skin,p,lash=(38,52,84),tilt=0.,arc=.45):
    """close an eye by p (0..1): skin comes down, the lash line rides its edge"""
    u=(X-ex)/rx; v=(Y-ey-tilt*(X-ex))/ry; e=u*u*.8+v*v; ins=1-ss(.95,1.35,e)
    line=-1.05+p*1.5+arc*(1-u*u)*p; cov=ins*(1-ss(line-.06,line+.06,v)); sh=1-.10*np.exp(-((v-line)/.35)**2)
    c=c*(1-cov[...,None])+np.array(skin,np.float32)*sh[...,None]*cov[...,None]
    l=np.exp(-((v-line)/.13)**2)*(1-ss(.8,1.08,np.abs(u))); return c*(1-.85*l[...,None])+np.array(lash,np.float32)*.85*l[...,None]
c,a=tex('boy'); sk1=(110,163,227); sk2=(100,151,213)
# second hand: his own open hand, mirrored onto the sleeve the pie used to hide
hx0,hx1,hy0,hy1=44,130,350,425; sh=c[hy0*4:hy1*4,hx0*4:hx1*4][:,::-1]; sa=a[hy0*4:hy1*4,hx0*4:hx1*4][:,::-1]
fade=np.clip(np.arange(sa.shape[1])/28,0,1)[None]; sa=sa*fade
c2=c.copy();a2=a.copy(); a2*=1-ss(311,316,X)*(Y>300)*(Y<420); ox,oy=(292)*4,(326)*4; r=np.s_[oy:oy+sh.shape[0],ox:ox+sh.shape[1]]
c2[r]=c2[r]*(1-sa[...,None])+sh*sa[...,None]; a2[r]=a2[r]*(1-sa)+sa
for n,(cc,aa) in dict(boy=(c,a),boyh=(c2,a2)).items():
    save(n+'0',cc,aa)
    for i,p in ((1,.55),(2,1.)): save(n+str(i),lid(lid(cc,263.8,300.6,6.6,6.2,sk1,p),286.6,299.2,4.6,6,sk2,p),aa)
c,a=tex('dove'); sk=up[868:876,350:362].mean((0,1)); save('dove0',c,a)
for i,p in ((1,.55),(2,1.)): save('dove'+str(i),lid(c,92.2,222.8,5.6,5.6,sk,p,(120,105,105)),a)
c,a=tex('mom'); save('mom',c,a)
pie=1/(1+np.exp(-cv2.resize(np.load(W+'/mk_pie.npy'),S)*1.5)); ell=1-ss(.97,1.03,np.hypot((X-394)/80.5,(Y-387)/43)); 
A=a*ell*pie; mx=np.clip(2*394*4-xx,0,2303); fc=cv2.remap(c,mx,yy,1); fa=cv2.remap(A,mx,yy,1); w=ss(418,436,X)*ss(372,392,Y); save('pie',c*(1-w[...,None])+fc*w[...,None],A*(1-w)+fa*w)
mit=1/(1+np.exp(-cv2.resize(np.load(W+'/mk_mitt.npy'),S)*1.5)); arm=ss(524,540,X+(Y-300)*.12)*(1-ss(560,576,X))*ss(262,302,Y+(X-540)*.1)*(1-ss(384,392,Y+(X-545)*.45)); save('mitt',c,a*np.maximum(mit,arm))
f=np.maximum(np.load(W+'/mk_vase.npy'),np.load(W+'/mk_table.npy')); f=1/(1+np.exp(-cv2.resize(f,S,interpolation=cv2.INTER_CUBIC)*1.6)); f[:,:]=np.maximum(f,(1-ss(98,112,X))*ss(655,680,Y)); save('fore',up,f)
