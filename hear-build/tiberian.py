import json,subprocess,numpy as np,sys
src=open('hear-build/job.py').read().split("def run")[0];exec(src)
m=WhisperModel('model',device='cpu',compute_type='int8',cpu_threads=4)
f,bk,ch,vs=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
raw=subprocess.run(['ffmpeg','-v','quiet','-i',f,'-ar','16000','-ac','1','-f','s16le','-'],capture_output=True).stdout;a=np.frombuffer(raw,np.int16).astype('float32')/32768
W=[(w.word,w.start,w.end) for s in m.transcribe(a,language='he',word_timestamps=True,beam_size=1,condition_on_previous_text=False)[0] for w in s.words if b(w.word)]
V=text(bk)[ch-1][:vs];T=[(vi+1,wi,w) for vi,v in enumerate(V) for wi,(w,r) in enumerate(words(v)) if r];A=align([nm(x[2]) for x in T],[nm(w[0]) for w in W]);R={}
for i,(v,wi,w) in enumerate(T):R.setdefault(v,{})[wi]=[round(float(x),2) for x in W[A[i]][1:]] if i in A else None
print(f,round(len(A)/len(T),3),' '.join(w[0] for w in W)[:300]);json.dump({'v':R,'match':len(A)/len(T),'n':[len(words(v)) for v in V],'dur':len(a)/16000},open(f[:-4]+'.json','w'))
