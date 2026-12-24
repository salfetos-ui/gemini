"""render.py [workers] -> out/video.mp4 (24 fps); frames are independent, so each worker takes one stretch"""
import sys,subprocess,multiprocessing as mp,film,os
FPS=24;N=int(film.DUR*FPS);W=int(sys.argv[1]) if len(sys.argv)>1 else 4;O=film.H+'/out'
def job(a):
    i,f0,f1=a;p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1920x1080','-r',str(FPS),'-i','-','-c:v','libx264','-preset','fast','-crf','14','-pix_fmt','yuv420p','-threads','1',f'{O}/p{i:02d}.mp4'],stdin=subprocess.PIPE)
    for k in range(f0,f1):p.stdin.write(film.frame(k/FPS).tobytes())
    p.stdin.close();assert p.wait()==0;print('part',i,'done',flush=True)
if __name__=='__main__':
    n=16;c=[N*i//n for i in range(n+1)]
    with mp.Pool(W) as P:P.map(job,[(i,c[i],c[i+1]) for i in range(n)],1)
    open(O+'/l.txt','w').write(''.join(f"file 'p{i:02d}.mp4'\n" for i in range(n)));subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',O+'/l.txt','-c','copy',O+'/video.mp4'],check=True);[os.remove(f'{O}/p{i:02d}.mp4') for i in range(n)];print('OK',N)
