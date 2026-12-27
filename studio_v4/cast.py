from human import *
M='macrodetails/'; EX='expression/units/caucasian/'
def boy(x={}):
    H=Human({M+'caucasian-male-child':.45,M+'caucasian-male-baby':.55,M+'universal-male-child-averagemuscle-averageweight':.75,M+'universal-male-baby-averagemuscle-averageweight':.25,
      'nose/nose-scale-horiz-decr':.25,'nose/nose-point-up':.7,'nose/nose-scale-vert-decr':.3,'nose/nose-scale-depth-decr':.1,'nose/nose-volume-incr':.35,'head/head-round':.9,'cheek/*-cheek-volume-incr':.8,'mouth/mouth-angles-up':.55,'mouth/mouth-scale-horiz-decr':.35,'mouth/mouth-laugh-lines-out':.6,'mouth/mouth-scale-vert-decr':.6,'mouth/mouth-lowerlip-volume-decr':.5,'mouth/mouth-upperlip-volume-decr':.5,'eyes/*-eye-bag-decr':1,'ears/*-ear-scale-decr':.2,'ears/*-ear-wing-incr':.3,'chin/chin-prominent-incr':.2,**x})
    return style(H,eye=(1.70,1.30,2.05),er=2.35,eoff=(.0012,-.001,.0045),big=(1.36,1.34,1.36),jaw=.99,cheek=1.06,lip=(.74,.9,.62),nose=(1.12,1.12,1.10))
def mom(x={}):
    H=Human({M+'caucasian-female-young':1,M+'universal-female-young-averagemuscle-averageweight':.6,M+'universal-female-young-averagemuscle-minweight':.4,M+'proportions/female-young-averagemuscle-averageweight-idealproportions':.7,
      'nose/nose-scale-horiz-decr':.6,'nose/nose-point-up':.6,'nose/nose-scale-vert-decr':.4,'nose/nose-scale-depth-decr':.4,'nose/nose-hump-decr':.8,'head/head-oval':.6,'head/head-age-decr':.8,'chin/chin-width-decr':.6,'cheek/*-cheek-volume-incr':.35,'mouth/mouth-angles-up':.6,'mouth/mouth-scale-vert-decr':.4,'mouth/mouth-lowerlip-volume-decr':.3,'mouth/mouth-upperlip-volume-decr':.5,'eyes/*-eye-bag-decr':1,'neck/neck-scale-horiz-decr':.5,**x})
    return style(H,eye=(1.56,1.25,1.90),er=2.3,eoff=(.0006,-.001,.0035),big=(1.22,1.20,1.22),jaw=.92,cheek=1.0,lip=(.80,.92,.68),nose=(.95,.95,.95))
def style(H,eye,er,eoff,big,jaw,cheek,lip=(.80,.9,.62),nose=(1.,1.,1.)):
    H.bigeyes(eye,er,eoff); d=H.eyedist(); hw=H.headw()
    n=H.joint('head'); y=H.v[:,1]; face=hw*ss(-.03,-.07,y); q=H.v[LIPS()]; ml=q.mean(0); hs=np.ptp(q,0)/2
    H.flow(ml+V(0,.004,0),hs*V(1,2.2,1.05),lip,2.1); q=H.v[LIPS()]; ml=q.mean(0); hs=np.ptp(q,0)/2
    e=(H.eyec('l')+H.eyec('r'))/2; f=H.v[:13380]; tip=f[(np.abs(f[:,0])<.004)&(f[:,2]<e[2]-.008)&(f[:,2]>ml[2]+hs[2]*1.3)]; tip=tip[tip[:,1].argmin()]
    H.flow(tip+V(0,.008,0),V(.016,.016,.013),nose,2.2); y=H.v[:,1]
    dm=np.sqrt((((H.v-ml)/(hs*V(1,2.5,1)))**2).sum(1)); no=np.sqrt((((H.v-tip-V(0,.004,-.002))/V(.018,.03,.015))**2).sum(1)); ear=ss(.055,.066,np.abs(H.v[:,0]))
    H.smooth(face*ss(1.22,1.7,d)*ss(1.05,1.6,dm)*ss(.9,1.4,no)*(1-ear),40,.5)
    z=H.v[:,2]; chin=n[2]-.03; k=1-ss(chin,e[2]-.01,z); H.v[:,0]*=1+(jaw-1)*k*hw; bulge=np.exp(-((z-(e[2]*.40+ml[2]*.60))/.016)**2)*hw*ss(-.05,-.09,y); H.v[:,0]*=1+(cheek-1)*bulge
    H.bighead(big); H.lids(); return H
CAST=dict(boy=boy,mom=mom)
LOOK=dict(boy=dict(skin=(.90,.555,.385),lip=(.60,.20,.16),blush=(.84,.31,.22),freck=1,iris=(.13,.050,.014),rim=(.022,.008,.004),glow=(.50,.20,.045),hair=(.088,.031,.010),brow=(.030,.011,.005)),
 mom=dict(skin=(.90,.555,.40),lip=(.60,.16,.15),blush=(.82,.28,.22),freck=0,iris=(.085,.14,.055),rim=(.012,.022,.010),glow=(.34,.42,.13),hair=(.078,.028,.010),brow=(.035,.013,.006)))
