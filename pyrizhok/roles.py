"""Role voices (ElevenLabs recordings from ../assets/audio/lines_dry) -> voice/<id>.wav, dur.json, talk.json"""
import json,os,numpy as np,soundfile as sf
H=os.path.dirname(os.path.abspath(__file__));A=H+'/../assets/audio/lines_dry/';SR=48000
def rd(n):
    a,s=sf.read(A+n+'.wav');assert s==SR;return a.mean(1)
def env(a,w=480):
    n=len(a)//w;return np.sqrt((a[:n*w].reshape(n,w)**2).mean(1))
def trim(a):
    i=np.where(env(a)>.006)[0];return a[max(0,i[0]*480-960):min(len(a),i[-1]*480+4800)]
def lvl(a):
    r=np.sqrt((a[np.abs(a)>.02]**2).mean());return a*.1/r
def split(a,frac):
    """cut in the longest pause near the expected place"""
    e=env(a)<.012;best=(0,0);i=0
    while i<len(e):
        if e[i]:
            j=i
            while j<len(e) and e[j]:j+=1
            m=(i+j)/2/len(e)
            if abs(m-frac)<.17 and j-i>best[0]:best=(j-i,(i+j)//2)
            i=j
        i+=1
    print('  pause %.2fs at %.2fs'%(best[0]/100,best[1]/100));k=best[1]*480;assert best[0]>8;return a[:k],a[k:]
O={}
def add(i,*p):
    out=[];who=[]
    for x in p:
        if isinstance(x,float):out.append(np.zeros(int(x*SR)));who.append('')
        else:out.append(lvl(trim(x[1])));who.append(x[0])
    O[i]=(np.concatenate(out),[(w,len(x)) for w,x in zip(who,out)])
n,b,m,d='narrator','boy','mom','dove'
add('00',(n,rd('01_narrator_title')));add('01',(b,rd('02_boy_smell')))
x,y=split(rd('03_narrator_ran_in'),.6);add('02',(n,x));add('03',(n,y))
add('04',(m,rd('04_mom_come_in')),.12,(n,rd('05_narrator_mom_ran')),.14,(m,rd('06_mom_pie_ready')))
x,y=split(rd('07_narrator_saw_bird'),.68);add('05',(n,x));add('06',(n,y))
x,y=split(rd('08_narrator_sky_eyes'),.48);add('07',(n,x));add('08',(n,y))
add('09',(b,rd('09_boy_who')),.14,(n,rd('10_narrator_asked')))
x,y=split(rd('11_dove_messenger'),.56);add('10',(d,x));add('11',(d,y))
add('12',(b,rd('12_boy_pie_q1')),.12,(n,rd('13_narrator_surprised')),.18,(b,rd('14_boy_how_pie')))
add('13',(n,rd('15_narrator_dove_nod')));add('14',(b,rd('16_boy_ask_mom')));add('15',(n,rd('17_narrator_mom_smile')));add('16',(m,rd('18_mom_soul')));add('17',(n,rd('19_narrator_understood')))
D={};T={}
for i,(a,w) in O.items():
    sf.write(f'{H}/voice/{i}.wav',a,SR);D[i]=round(len(a)/SR,3);e=env(a,800);e=np.convolve(e,[.25,.5,.25],'same');e=np.clip(e/.13,0,1)   # 60 values a second
    k=0;T[i]=[]
    for r,l in w:
        if r in(b,m,d):T[i].append(dict(role=r,t0=k/SR,t1=(k+l)/SR))
        k+=l
    T[i]=dict(seg=T[i],env=[round(float(v),2) for v in e])
json.dump(D,open(H+'/voice/dur.json','w'));json.dump(T,open(H+'/voice/talk.json','w'));print(D,round(sum(D.values()),1))
