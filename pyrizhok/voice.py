"""Narration: edge-tts uk-UA-PolinaNeural, one file per line, silence trimmed -> voice/*.wav + dur.json"""
import asyncio,edge_tts,json,os,subprocess,numpy as np,soundfile as sf
H=os.path.dirname(os.path.abspath(__file__));L=json.load(open(H+'/lines.json'));V='uk-UA-PolinaNeural'
R={'01':('+0%','+12Hz'),'08':('-20%','-2Hz'),'09':('-10%','+4Hz'),'14':('-8%','+6Hz'),'16':('-20%','-3Hz'),'17':('-18%','-2Hz')}
import edge_tts.communicate as ec
if os.environ.get('SSL_CERT_FILE'):ec.SSL_CTX.load_verify_locations(os.environ['SSL_CERT_FILE'])
async def one(l):
    r,p=R.get(l['id'],('-13%','+0Hz'));t=l['text'].replace('— ','').replace('…','...') if l['id'] not in('12',) else 'Пиріг? Здивувався хлопчик. Як пиріг?'
    for k in range(4):
        try:
            await edge_tts.Communicate(t,V,rate=r,pitch=p,proxy=os.environ.get('HTTPS_PROXY')).save(f'{H}/voice/{l["id"]}.mp3');return
        except Exception as e:
            err=e;await asyncio.sleep(3)
    raise err
async def main():
    s=asyncio.Semaphore(4)
    async def g(l):
        async with s:await one(l)
    await asyncio.gather(*map(g,L))
asyncio.run(main());D={}
for l in L:
    f=f'{H}/voice/{l["id"]}';subprocess.run(['ffmpeg','-v','error','-y','-i',f+'.mp3','-ar','48000','-ac','1',f+'.wav'],check=True);os.remove(f+'.mp3')
    a,sr=sf.read(f+'.wav');i=np.where(np.abs(a)>.012)[0];a=a[max(0,i[0]-1200):i[-1]+3600];sf.write(f+'.wav',a,sr);D[l['id']]=round(len(a)/sr,3)
json.dump(D,open(H+'/voice/dur.json','w'));print(D,sum(D.values()))
