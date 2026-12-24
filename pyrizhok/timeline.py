import json,film,os
H=film.H;json.dump(dict(T0=film.T0,T1=film.T1,D=film.D,CUT=film.CUT,END=film.END,DUR=film.DUR),open(H+'/out/timeline.json','w'))
def f(t):return '%02d:%02d:%02d,%03d'%(t//3600,t//60%60,t%60,round(t%1*1000)%1000)
n=[film.T0[l['id']] for l in film.L]+[1e9]
open(H+'/subtitles_uk.srt','w').write('\n'.join(f"{i+1}\n{f(film.T0[l['id']]-.1)} --> {f(min(max(film.T1[l['id']]+.55,film.T0[l['id']]+1.8),n[i+1]-.2))}\n{l['text']}\n" for i,l in enumerate(film.L)))
