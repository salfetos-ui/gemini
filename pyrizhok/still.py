import sys,film,cv2,time
for x in sys.argv[2:]:
    t=eval(x,dict(film.__dict__));a=time.time();cv2.imwrite(f'{sys.argv[1]}/{t:07.2f}.jpg',cv2.resize(film.frame(t),(960,540),interpolation=3));print(x,round(t,2),round(time.time()-a,2),flush=True)
