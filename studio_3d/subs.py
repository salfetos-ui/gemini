"""timeline + spoken lines -> .srt   subs.py out.srt"""
import json,os,sys
H=os.path.dirname(os.path.abspath(__file__)); ns={}; [exec(l,ns) for l in open(H+'/film.py').read().splitlines() if l.startswith('LINES=')]
L=[]; f=lambda t:'%02d:%02d:%02d,%03d'%(t//3600,t%3600//60,t%60,round(t%1*1000)%1000)
for m in json.load(open(H+'/../assets/audio/lines_meta.json'))['lines']:
    if m['id'] not in ns['LINES']: continue
    t0=ns['LINES'][m['id']]; d=m['duration_sec']; T=m['text'].strip(); W=T.split(); P=[]; c=''
    for w in W:
        c=(c+' '+w).strip()
        if len(c)>62 or (len(c)>34 and w[-1] in '.!?…;,'): P.append(c); c=''
    if c: P=P[:-1]+[P[-1]+' '+c] if P and len(c)<16 else P+[c]
    n=sum(map(len,P)); t=t0
    for q in P: e=t+d*len(q)/n; L.append([t,e,q]); t=e
    L[-1][1]=max(L[-1][1]+.4,t0+1.8)
for i in range(len(L)-1): L[i][1]=min(L[i][1],L[i+1][0]-.04)
def two(q):
    if len(q)<=42: return q
    k=min((abs(i-len(q)/2),i) for i,ch in enumerate(q) if ch==' ')[1]; return q[:k]+chr(10)+q[k+1:]
open(sys.argv[1],'w').write(''.join(f'{i+1}\n{f(a)} --> {f(b)}\n{two(q)}\n\n' for i,(a,b,q) in enumerate(L)))
