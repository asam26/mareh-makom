"""Finds which Dicta volumes are the same book as one on Sefaria, by their text: python3 find_copies.py SOURCES
Writes dicta-copies.json rows of [share found in the best book, share found anywhere, volume number, book family, 0].
A volume is a copy when at least half of its sampled four-word runs are in one book family."""
import collections,json,os,re,sys,zipfile,zlib
from multiprocessing import Pool
import numpy as np
S=sys.argv[1];HERE=os.path.dirname(os.path.abspath(__file__));W=re.compile(r'[א-ת][א-ת\u0591-\u05c7"\'״׳]*');N=re.compile('[^א-ת]')
class C(dict):
    def __missing__(s,w):v=s[w]=zlib.crc32(N.sub('',w).encode());return v
c=C();K=[np.uint64(x) for x in(0x9E3779B97F4A7C15,0xC2B2AE3D27D4EB4F,0x165667B19E3779F9,0x27D4EB2F165667C5)]
def flat(t):
    if isinstance(t,str):yield t
    else:
        for a in(t.values() if isinstance(t,dict) else t):yield from flat(a)
def runs(j):
    kind,i=j
    if len(c)>2_000_000:c.clear()
    if kind=='s':t=' '.join(flat(json.load(open(f'{S}/ov/{i}.json'))['text']))
    else:
        z=zipfile.ZipFile(f'{S}/all/{i}.zip');t=' '.join(z.read(n).decode('utf8','replace') for n in sorted(z.namelist()) if n.endswith('.txt'))
    a=np.fromiter((c[w] for w in W.findall(re.sub('<[^>]+>',' ',t))),np.uint64)
    if len(a)<4:return j,a[:0]
    h=a[:-3]*K[0]+a[1:-2]*K[1]+a[2:-1]*K[2]+a[3:]*K[3];h^=h>>np.uint64(29);h*=K[1];h^=h>>np.uint64(32)
    return j,np.unique(h[h%np.uint64(48)==0])
if __name__=='__main__':
    fam={i:t.split(' on ')[0].split(', ')[0] for i,t,v,l in json.load(open(f'{S}/open.json'))};names=sorted(set(fam.values()));num={f:k for k,f in enumerate(names)}
    with Pool(4) as p:R=dict(p.imap_unordered(runs,[('s',i) for i in fam]+[('d',i) for i in range(len(json.load(open(f'{S}/db.json'))))],chunksize=8))
    H=np.concatenate([R['s',i] for i in fam]);F=np.concatenate([np.full(len(R['s',i]),num[fam[i]]) for i in fam]);o=np.argsort(H,kind='stable');H,F=H[o],F[o];out=[]
    for (k,i),h in sorted(R.items()):
        if k!='d' or len(h)<20:continue
        l=np.searchsorted(H,h,'left');r=np.searchsorted(H,h,'right');G=collections.Counter(f for a,b in zip(l,r) if b>a for f in set(F[a:min(b,a+30)].tolist()))
        f,n=G.most_common(1)[0] if G else (0,0);out.append([round(n/len(h),4),round(float((r>l).mean()),4),i,names[f] if n else '',0])
    out.sort(key=lambda x:-x[0]);json.dump(out,open(HERE+'/dicta-copies.json','w'),ensure_ascii=False);print(sum(x[0]>=.5 for x in out),'of',len(out),'volumes are copies')
