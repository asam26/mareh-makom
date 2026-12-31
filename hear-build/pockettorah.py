"""Ashkenazi chanting (PocketTorah): verse times as Sefaria lists them, word times from PocketTorah's own label files -> pt.json {book:{ch:{v:[file,[start of each word],end]}}}"""
import json,urllib.request,os,re,collections,concurrent.futures as cf
exec(open('job.py').read().split("def align")[0].replace("from faster_whisper import WhisperModel",""))
lab={re.sub('[^a-z0-9]','',f[:-4].lower()):[float(x) for x in open('pt/data/torah/labels/'+f).read().replace('\n','').strip(',').split(',') if x.strip()] for f in os.listdir('pt/data/torah/labels')}
def rel(a):
    p=f't/rel_{a[0]}_{a[1]}.json'
    if not os.path.exists(p):
        d=json.load(urllib.request.urlopen(f'https://www.sefaria.org/api/related/{a[0]}.{a[1]}',timeout=60))['media'];json.dump(d,open(p,'w'))
    return a,json.load(open(p))
J=[(b_,c+1) for b_ in ['Genesis','Exodus','Leviticus','Numbers','Deuteronomy'] for c in range(len(text(b_)))]
S=collections.Counter();O={};bad=[]
with cf.ThreadPoolExecutor(6) as ex:
    for (bk,ch),M in ex.map(rel,J):
        for x in M:
            if x['source']!='PocketTorah':S['other '+x['source']]+=1;continue
            m=re.match(r'^[A-Za-z]+ (\d+):(\d+)$',x['anchorRef'])
            if not m or int(m[1])!=ch:S['range']+=1;continue
            v=int(m[2]);f=x['media_url'].split('/')[-1];L=lab.get(re.sub('[^a-z0-9]','',f[:-4].lower()));s,e=float(x['start_time']),float(x['end_time'])
            if O.get(bk,{}).get(ch,{}).get(v):S['dup']+=1;continue
            W=[w for w,r in words(text(bk)[ch-1][v-1])];g=[]
            for w in W:
                if g and g[-1][-1].endswith('־'):g[-1].append(w)
                else:g.append([w])
            T=None
            if L:
                I=[t for t in L if s-.005<=t<e-.005]
                if len(I)==len(g):
                    S['ok group']+=1;T=[]
                    for i,q in enumerate(g):
                        z=I[i+1] if i+1<len(I) else e;n=sum(len(b(w)) for w in q);a=I[i];k=0
                        for w in q:T.append(round(a+(z-a)*k/n,2));k+=len(b(w))
                elif len(I)==len(W):S['ok word']+=1;T=I
                else:S['count off']+=1;bad.append((bk,ch,v,len(I),len(g),len(W)))
            else:S['no label '+f]+=1
            O.setdefault(bk,{}).setdefault(ch,{})[v]=[f,T,round(s,2),round(e,2)]
print(S,sum(len(c) for b_ in O.values() for c in b_.values()),'verses of',sum(len(c) for b_ in O for c in text(b_)));print(bad[:12])
json.dump(O,open('pt.json','w'))
