"""frames -> flow-aligned steadying -> 1080p, bloom, grade, dissolves, titles -> mp4.  post.py frames_dir mix.wav titles_dir out.mp4 [t0 t1]"""
import cv2,numpy as np,subprocess,sys,os,math
from multiprocessing import Pool
HERE=os.path.dirname(os.path.abspath(__file__)); ns={}; [exec(l,ns) for l in open(HERE+'/film.py').read().splitlines() if l.startswith(('CUTS=','TOTAL='))]; CUTS,TOTAL=ns['CUTS'],ns['TOTAL']; CF=[math.ceil(c*24-1e-6) for c in CUTS]
SOFT={24:.5,17:.4,100.6:.8,104.8:.7,107.8:.7,110.8:.7,113.4:.8,121.6:1.2,130.0:1.4,54.1:.4,94.2:.4}
D,WAV,TD,OUT=sys.argv[1:5]; ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(min(1,max(0,(x-a)/(b-a))))
cv2.setNumThreads(1)
def rd(k): return cv2.imread(f'{D}/f{k:05d}.png')
def shot(k): return max(i for i,c in enumerate(CF[:-1]) if c<=k)
XY=None
def raw(k):
    """frame k, steadied: neighbours of the same shot are aligned by optical flow and averaged where they agree (calms render grain, never blurs motion)"""
    global XY
    x=rd(k)
    if x is None: raise SystemExit(f'frame {k} is missing')
    h,w=x.shape[:2]
    if XY is None: XY=np.meshgrid(np.arange(w,dtype=np.float32),np.arange(h,dtype=np.float32))
    X,Y=XY; g=cv2.cvtColor(x,cv2.COLOR_BGR2GRAY); xf=x.astype(np.float32); acc=xf.copy(); W=np.ones((h,w,1),np.float32)
    dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
    for n in(k-1,k+1):
        if n<0 or n>=CF[-1] or shot(n)!=shot(k): continue
        b=rd(n)
        if b is None: continue
        f=dis.calc(g,cv2.cvtColor(b,cv2.COLOR_BGR2GRAY),None); bw=cv2.remap(b,X+f[...,0],Y+f[...,1],cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        d=np.abs(bw-xf).max(2); d=np.maximum(cv2.GaussianBlur(d,(0,0),1.5),d*.6); q=np.exp(-(d/7.0)**2)[...,None]*.9; acc+=bw*q; W+=q
    return acc/W
TI=[cv2.imread(f'{TD}/title_{n}.png',cv2.IMREAD_UNCHANGED).astype(np.float32)/255 for n in 'ab']
yy,xx=np.mgrid[0:1080,0:1920]; VIG=(1-.20*np.clip(((xx-960)/1150)**2+((yy-540)/760)**2-.25,0,1)).astype(np.float32)[...,None]
def final(k):
    t=k/24; x=raw(k)
    for c,d in SOFT.items():
        if c in CUTS and c<=t<c+d: p=raw(math.ceil(c*24-1e-6)-1); a=ss(0,d,t-c); x=x*a+p*(1-a)
    x=cv2.resize(x,(1920,1080),interpolation=cv2.INTER_LANCZOS4)/255; x=np.clip(x+(x-cv2.GaussianBlur(x,(0,0),1.6))*.45,0,1)
    s=cv2.resize(x,(480,270),interpolation=cv2.INTER_AREA); l=s.max(2,keepdims=True); br=s*np.clip((l-.82)/.18,0,1)**1.6; bl=.20*cv2.GaussianBlur(br,(0,0),5)+.17*cv2.GaussianBlur(br,(0,0),18); bl=cv2.resize(bl,(1920,1080),interpolation=cv2.INTER_LINEAR)*np.array([.82,.95,1.06],np.float32)
    x=1-(1-x)*(1-np.clip(bl,0,1)); L=(x*np.array([.114,.587,.299],np.float32)).sum(2,keepdims=True); x=L+(x-L)*1.16; x=np.clip(x,0,1)**1.10*.985; x=x*.70+(x*x*(3-2*x))*.30; x=x*VIG
    def title(i,a):
        nonlocal x
        if a>0: q=TI[i]; al=q[...,3:]*a; x=x*(1-al)+q[...,:3]*al
    title(0,ss(2.6,3.8,t)*(1-ss(7.0,7.9,t))); title(1,ss(4.6,5.8,t)*(1-ss(7.0,7.9,t))); title(0,ss(132,133.4,t)); title(1,ss(132.6,134.0,t))
    fl=ss(8.7,9.6,t)*(t<9.6)+(1-ss(9.6,10.6,t))*(t>=9.6); x=x+(np.array([.86,.95,1.0],np.float32)-x)*fl
    x=x*ss(0,1.2,t)*(1-ss(136.4,137.9,t)); x=x+(np.random.default_rng(k).random((1080,1920,1),dtype=np.float32)-.5)*.008
    return (np.clip(x,0,1)*255+.5).astype(np.uint8).tobytes()
if __name__=='__main__':
    a,b=(float(sys.argv[5]),float(sys.argv[6])) if len(sys.argv)>6 else (0,TOTAL); K=range(int(a*24),int(b*24))
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1920x1080','-r','24','-i','-','-ss',str(a),'-t',str(b-a),'-i',WAV,'-c:v','libx264','-crf','20','-preset','slow','-maxrate','5000k','-bufsize','10M','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','256k','-movflags','+faststart','-shortest',OUT],stdin=subprocess.PIPE)
    with Pool(4) as P:
        for fr in P.imap(final,K,chunksize=2): p.stdin.write(fr)
    p.stdin.close(); p.wait()
