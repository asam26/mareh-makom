"""job.py N FILE_LIST : times every word of Rabbi Be'eri's chapter recordings. N is the worker, the first column of the list. Results: out/<file>.json"""
import sys,json,re,os,subprocess,urllib.request,urllib.parse,time,numpy as np
from rapidfuzz.fuzz import ratio
from faster_whisper import WhisperModel
H=os.environ.get('HEAR_DIR','.')+'/';SP=1.6 # listening at 1.6 times the speed takes less time; the word times came out within about 0.05 s of normal speed
for x in('t','out'):os.makedirs(H+x,exist_ok=True)
NM={'01':'Genesis','02':'Exodus','03':'Leviticus','04':'Numbers','05':'Deuteronomy','06':'Joshua','07':'Judges','08':'I Samuel','09':'II Samuel','10':'I Kings','11':'II Kings','12':'Isaiah','18':'Obadiah','19':'Jonah','21':'Nahum','22':'Habakkuk','23':'Zephaniah','24':'Haggai','25':'Zechariah','26':'Malachi','27':'Psalms','28':'Proverbs','29':'Job','30':'Song of Songs','31':'Ruth','32':'Lamentations','33':'Ecclesiastes','34':'Esther','35':'Daniel','36':'Ezra'}
b=lambda s:re.sub('[^א-ת]','',s)
nm=lambda s:b(s).translate(str.maketrans('ךםןףץ','כמנפצ')).replace('ו','').replace('י','') or b(s)
def words(v):
    """a verse as the site splits it: at spaces and after a maqaf; a word written but not read (no vowels, before a bracket) is left untimed"""
    v=re.sub(r'<[^>]+>|\{.\}|׃|׀','',v).replace('־','־ ').split()
    v=[w for w in v if b(w)];return [(w,not(re.search('[\u05b0-\u05bb\u05c7]',w) is None and len(b(w))>1 and '[' not in w and any('[' in x for x in v))) for w in v]
def text(bk):
    f=H+'t/'+bk.replace(' ','_')+'.json'
    if not os.path.exists(f):
        n=json.load(urllib.request.urlopen('https://www.sefaria.org/api/v2/raw/index/'+urllib.parse.quote(bk),timeout=30))['schema']['lengths'][0]
        d=json.load(urllib.request.urlopen('https://www.sefaria.org/api/v3/texts/'+urllib.parse.quote(f'{bk} 1-{n}')+'?version='+urllib.parse.quote('hebrew|Tanach with Nikkud'),timeout=60))
        open(f+str(os.getpid()),'w').write(json.dumps(d['versions'][0]['text'],ensure_ascii=False));os.replace(f+str(os.getpid()),f)
    x=json.load(open(f));return x if isinstance(x[0],list) else [x]
def align(T,W):
    n,k=len(T),len(W);g=.35;S=np.zeros((n+1,k+1),np.float32);B=np.zeros((n+1,k+1),np.int8);S[1:,0]=-g*np.arange(1,n+1);S[0,1:]=-.12*np.arange(1,k+1);B[0,1:]=3;B[1:,0]=2;c={}
    for i in range(1,n+1):
        lo,hi=max(1,int(i*k/n)-130),min(k,int(i*k/n)+130);S[i,1:lo]=-1e6 if lo>1 else 0
        if hi<k:S[i,hi+1:]=-1e6
        a=T[i-1]
        for j in range(lo,hi+1):
            q=c.get((a,W[j-1]))
            if q is None:q=c[(a,W[j-1])]=ratio(a,W[j-1])/100
            x,y,z=S[i-1,j-1]+2*q-.8,S[i-1,j]-g,S[i,j-1]-.12
            S[i,j],B[i,j]=(x,1) if x>=y and x>=z else (y,2) if y>=z else (z,3)
    i,j,A=n,k,{}
    while i>0 or j>0:
        o=B[i,j]
        if o==1:
            i-=1;j-=1
            if ratio(T[i],W[j])>=45:A[i]=j
        elif o==2:i-=1
        else:j-=1
    return A
def run(m,item,name):
    o=H+'out/'+name[:-4]+'.json'
    if os.path.exists(o):return
    t=time.time();mc=re.search(r'_(\d{3})(?:__([abc]))?z?\.mp3$',name);bk=NM[name[:2]];ch=int(mc.group(1));p=f'/tmp/hj_{os.getpid()}.mp3'
    r=subprocess.run(['curl','-s','-f','-m','300','--retry','3','-o',p,f'https://archive.org/cors/{item}/{urllib.parse.quote(name)}'])
    if r.returncode:print('DL',name,r.returncode,flush=True);return
    raw=subprocess.run(['ffmpeg','-v','quiet','-i',p,'-af',f'atempo={SP}','-ar','16000','-ac','1','-f','s16le','-'],capture_output=True).stdout
    a=np.frombuffer(raw,np.int16).astype('float32')/32768;d=len(a)/16000*SP
    W=[(w.word,w.start*SP,w.end*SP) for s in m.transcribe(a,language='he',word_timestamps=True,beam_size=1,condition_on_previous_text=False)[0] for w in s.words if b(w.word)]
    V=text(bk)[ch-1];T=[(vi+1,wi,w) for vi,v in enumerate(V) for wi,(w,r) in enumerate(words(v)) if r]
    A=align([nm(x[2]) for x in T],[nm(w[0]) for w in W]);R={}
    for i,(v,wi,w) in enumerate(T):R.setdefault(v,{})[wi]=[round(float(x),2) for x in W[A[i]][1:]] if i in A else None
    json.dump({'item':item,'file':name,'book':bk,'ch':ch,'dur':round(d,2),'n':[len(words(v)) for v in V],'v':R,'match':round(len(A)/len(T),3),'asr':[[w,round(float(x),2),round(float(y),2)] for w,x,y in W]},open(o,'w'),ensure_ascii=False)
    print(name,bk,ch,round(d),'s audio',round(time.time()-t),'s, matched',round(len(A)/len(T),3),flush=True)
if __name__=='__main__':
    L=[l.rstrip('\n').split('\t') for l in open(sys.argv[2])];L=[x[1:] for x in L if x[0]==sys.argv[1]]
    m=WhisperModel(os.environ['HEAR_MODEL'],device='cpu',compute_type='int8',cpu_threads=os.cpu_count())
    for it,nme in L:
        try:run(m,it,nme)
        except Exception as e:print('ERR',nme,repr(e)[:200],flush=True)
