"""Matches Cairo Geniza pages to the passage of the Bible, Mishnah or Talmud they hold or quote.

  python3 links.py SOURCES OUT          after build.py has made OUT/sefaria, OUT/geniza and OUT/midrash

Every run of three words on a page is looked up in all of Sefaria (spelling differences set aside). The best stretch of
25 passages in one book wins; an early book is preferred over a later one that repeats it. Only wins by the Bible,
Mishnah or Talmud are kept; a page that fits a later book better gets no link, which also keeps out contract wording.
  kind 2  the page holds the passage: a fifth of its words match, five in a row
  kind 1  the page quotes it: six words in a row
Writes OUT/geniza/l/N.bin and OUT/midrash/l/N.bin, one for each 8,192 pages, gzipped JSON:
  {page: [kind, words before, words long, passage, words before, words long, passages on, ...]}
"""
import collections,glob,gzip,json,os,re,sys,time,zlib
from multiprocessing import Pool
import numpy as np
from numba import njit
SRC,OUT=sys.argv[1:3];IX=OUT+'/sefaria/';M=json.load(open(IX+'meta.json'));T=np.array(M['texts']);BK=M['books']
F=np.array([b['first'] for b in BK]+[M['passages']]);BLOCK=8192;LEAST=20
WORD=re.compile(r'[א-ת](?:[\u05b0-\u05bd\u05bf\u05c1\u05c2\u05c7"\'״׳]*[א-ת])*');NOT=re.compile('[^א-ת]')
FIN=str.maketrans('ךםןףץ','כמנפצ')
def sk(w):
    """spelling differences that don't matter: final letters, vav and yod inside a word, the ways the Name is written"""
    w=w.translate(FIN)
    if len(w)>2:w=w[0]+w[1:-1].replace('ו','').replace('י','')+w[-1]
    return {'ייי':'יהוה','יי':'יהוה','ה':'יהוה'}.get(w,w)
class H(dict):
    def __missing__(s,w):v=s[w]=zlib.crc32(sk(w).encode())*0x9E3779B97F4A7C15&0xFFFFFFFFFFFFFFFF;return v
h=H();h['']=0
K=[np.uint64(x) for x in(1,0xC2B2AE3D27D4EB4F,0x165667B19E3779F9)]
def grams(a):
    if len(a)<3:return np.zeros(0,np.uint64)
    r=a[:-2]*K[0]+a[1:-1]*K[1]+a[2:]*K[2]
    return r^(r>>np.uint64(31))
def toks(t):
    """the same words as sources.tokens, without the note of what editors filled in"""
    r=[]
    for x in t.split():
        if x[0]=='/':continue
        if '…' in x or '◦' in x:r.append('');continue
        w=NOT.sub('',x)
        if w:r.append(w)
    return r

# ---- which books count ----
def shelves():
    C={}
    def walk(n,p):
        for x in n:
            if 'contents' in x:walk(x['contents'],p+(x.get('category',''),))
            elif 'title' in x:C[x['title']]=p
    walk(json.load(open(SRC+'/index.json')),());return C
C=shelves()
def aim(t):
    c=C.get(t,())+('','','')
    return c[0]=='Tanakh' and c[1] in('Torah','Prophets','Writings') or c[0]=='Mishnah' and c[1].startswith('Seder') or c[0]=='Talmud' and c[1] in('Bavli','Yerushalmi') and (c[2]=='Minor Tractates' or c[2].startswith('Seder'))
ALT=np.array([bool(b.get('alt')) for b in BK]);AIM=np.array([aim(b['t']) for b in BK]);BIB=np.array([a and b['k']=='Tanakh' for a,b in zip(AIM,BK)])
EARLY=np.array([a or C.get(b['t'],('',''))[0]=='Tosefta' or C.get(b['t'],('',''))[1:2]==('Targum',) for a,b in zip(AIM,BK)])
YR=np.array([b['y'] if b.get('y') is not None else 3000 for b in BK]);RANK=np.empty(len(BK),np.int64);RANK[np.lexsort((np.arange(len(BK)),YR,~EARLY))]=np.arange(len(BK))
BOOK=np.repeat(np.arange(len(BK)),np.diff(F)).astype(np.int32)   # passage -> book

def shelf(k):
    """grams and passage numbers of one Sefaria file; runs over a passage break count"""
    A=[];L=[]
    for p,t,*_ in json.loads(gzip.open(IX+f't/{k}.bin').read()):w=[h[NOT.sub('',x)] for x in WORD.findall(t)];A+=w;L.append(len(w))
    if len(h)>1_500_000:h.clear();h['']=0
    g=grams(np.array(A,np.uint64));d=np.repeat(np.arange(len(L)),L)[:len(g)]+T[k];return g,d
def aimed(k):
    g,d=shelf(k);return np.unique(g[AIM[BOOK[d]]]) if len(g) else g
def within(g,S):
    q=np.minimum(np.searchsorted(S,g),len(S)-1);return q,S[q]==g
def read(a):
    """one file of pages -> [(page, words, grams)] for pages where five words in a row are found in the books that count"""
    s,k,first=a;out=[]
    for i,(p,t,*_) in enumerate(json.loads(gzip.open(f'{OUT}/{s}/t/{k}.bin').read())):
        w=toks(t);n=sum(map(bool,w))
        if n<LEAST:continue
        a=np.fromiter((h[x] for x in w),np.uint64,len(w));g=grams(a);z=a==0;g[z[:-2]|z[1:-1]|z[2:]]=0
        q,o=within(g,CG);o&=g!=0
        if (o[:-2]&o[1:-1]&o[2:]).any():out.append((first+i,n,g))
    if len(h)>1_500_000:h.clear();h['']=0
    return s,out
def places(k):
    """where the pages' grams stand in Sefaria. Words of the Bible count for the Bible, not for the many books that quote it"""
    g,d=shelf(k)
    if not len(g):return None
    q,o=within(g,SG);o&=~ALT[BOOK[d]];q,d=q[o],d[o]
    u=np.unique(q.astype(np.int64)<<32|d);q=(u>>32).astype(np.int32);d=(u&0xFFFFFFFF).astype(np.int32)
    o=~INB[q]|BIB[BOOK[d]];return q[o],d[o],*np.unique(q,return_counts=True)

@njit(cache=True)
def best(st,G,D,W,BOOK,RANK,AIM):
    """st: number of each gram on the page, -1 for none -> kind-deciding numbers and the hits of the winning stretch"""
    n=0
    for g in st:
        if g>=0:n+=G[g+1]-G[g]
    d=np.empty(n,np.int64);i=np.empty(n,np.int64);k=0
    for x in range(len(st)):
        g=st[x]
        if g>=0:
            for p in range(G[g],G[g+1]):d[k]=D[p];i[k]=x;k+=1
    o=np.argsort(d*4096+np.minimum(i,4095));d=d[o];i=i[o];b=BOOK[d]
    cnt=np.zeros(len(st),np.int32);sc=0.;s=0;tb=[-1];ts=[0.];ta=[0];te=[0]
    for e in range(n):
        x=i[e];cnt[x]+=1
        if cnt[x]==1:sc+=W[st[x]]
        while b[s]!=b[e] or d[e]-d[s]>25:
            y=i[s];cnt[y]-=1
            if cnt[y]==0:sc-=W[st[y]]
            s+=1
        if tb[-1]!=b[e]:tb.append(b[e]);ts.append(sc);ta.append(s);te.append(e)
        elif sc>ts[-1]+1e-9:ts[-1]=sc;ta[-1]=s;te[-1]=e
    m=max(ts);w=-1
    for j in range(1,len(tb)):
        if ts[j]>=.8*m and (w<0 or RANK[tb[j]]<RANK[tb[w]]):w=j
    if w<0 or not AIM[tb[w]]:return 0.,d[:0],i[:0]
    return ts[w],d[ta[w]:te[w]+1],i[ta[w]:te[w]+1]
def segments(d,i):
    """which words of the page stand in which passage: longest matching runs first, then short ones that keep the order"""
    cut=np.flatnonzero((np.diff(d)!=0)|(np.diff(i)!=1))+1;a=np.r_[0,cut];z=np.r_[cut,len(d)]
    R=sorted(((int(y-x)+2,int(i[x]),int(d[x])) for x,y in zip(a,z)),reverse=True);long=R[0][0];used=set();S=[]
    for l,s,p in R:
        w=[x for x in range(s,s+l) if x not in used]
        if len(w)<3 or w[-1]-w[0]!=len(w)-1:continue
        if l<5:
            left=max((x for x in S if x[0]<w[0]),default=None);right=min((x for x in S if x[0]>w[0]),default=None)
            if (left and not 0<=p-left[2]<=3) or (right and not 0<=right[2]-p<=3):continue
        used.update(w);S.append([w[0],len(w),p])
    S.sort();N=[]
    for x in S:
        if N:
            y=N[-1];gap=x[0]-y[0]-y[1]
            if 0<=x[2]-y[2]<=1 and gap<=8:
                if x[2]==y[2]:y[1]=x[0]+x[1]-y[0];continue
                y[1]+=gap
        N.append(x)
    return long,N
def judge(a):
    s,rows=a;out=[]
    for page,n,g in rows:
        q,o=within(g,SG);st=np.where(o&(g!=0)&(COUNT[q]>0),q,-1)
        if not (st>=0).any():continue
        sc,d,i=best(st,GO,GD,WT,BOOK,RANK,AIM)
        if not len(d):continue
        run,S=segments(d,i);cov=len(np.unique(np.r_[i,i+1,i+2]))/n
        kind=2 if cov>=.2 and sc>=4 and run>=5 else 1 if run>=6 and sc>=2 else 0
        if kind and S:out.append((page,kind,S,round(cov,2),run,round(sc,1)))
    return s,out

if __name__=='__main__':
    t0=time.time();say=lambda *a:print(f'{time.time()-t0:.0f}s',*a,flush=True)
    with Pool() as p:CG=np.unique(np.concatenate(list(p.imap_unordered(aimed,sorted({int(k) for b in np.flatnonzero(AIM&~ALT) for k in range(np.searchsorted(T,F[b],'right')-1,np.searchsorted(T,F[b+1]-1,'right'))}),chunksize=8))))
    CG=CG[CG!=0];say(len(CG),'word runs in the books that count')
    J=[(s,k,f) for s in('geniza','midrash') if os.path.exists(f'{OUT}/{s}/meta.json') for k,f in enumerate(json.load(open(f'{OUT}/{s}/meta.json'))['texts'])]
    if len(sys.argv)>3:J=J[::int(sys.argv[3])]   # a quick trial on part of the pages
    with Pool() as p:P=[r for r in p.imap_unordered(read,J,chunksize=8) if r[1]]
    say(sum(len(r[1]) for r in P),'pages to look at')
    SG=np.unique(np.concatenate([g for _,r in P for _,_,g in r]));SG=SG[SG!=0]
    with Pool() as p:B=np.concatenate(list(p.imap_unordered(aimed,sorted({int(k) for b in np.flatnonzero(BIB&~ALT) for k in range(np.searchsorted(T,F[b],'right')-1,np.searchsorted(T,F[b+1]-1,'right'))}))))
    # aimed() also returns Mishnah or Talmud runs from a file that holds both; there is at most one such file
    INB=within(SG,np.unique(B))[1];COUNT=np.zeros(len(SG),np.int64);Q=[];D=[]
    with Pool() as p:
        for r in p.imap_unordered(places,range(len(T)),chunksize=16):
            if r:Q.append(r[0]);D.append(r[1]);COUNT[r[2]]+=r[3]
    Q=np.concatenate(Q);D=np.concatenate(D);o=np.lexsort((D,Q));GD=D[o].astype(np.int64);GO=np.r_[0,np.cumsum(np.bincount(Q,minlength=len(SG)))];WT=np.where(COUNT>3,1/np.sqrt(np.maximum(COUNT,1)),1.);del Q,D,o
    say(len(SG),'word runs looked up,',len(GD),'places')
    best(np.array([0,-1]),GO,GD,WT,BOOK,RANK,AIM)
    L=collections.defaultdict(dict);info={}
    jobs=[(s,r[i:i+100]) for s,r in P for i in range(0,len(r),100)]
    with Pool() as p:
        for s,r in p.imap_unordered(judge,jobs):
            for page,kind,S,*z in r:L[s][page]=(kind,S,z)
    for s,X in L.items():
        d=f'{OUT}/{s}/l';os.makedirs(d,exist_ok=True)
        for f in glob.glob(d+'/*'):os.remove(f)
        mp=json.load(open(f'{OUT}/{s}/meta.json'));size=0
        for b in range(0,mp['passages'],BLOCK):
            o={}
            for n in range(b,min(b+BLOCK,mp['passages'])):
                if n in X:
                    kind,S,_=X[n];r=[kind];w=p=0
                    for a,l,q in S:r+=[a-w,l,q-p];w=a+l;p=q
                    o[n-b]=r
            z=gzip.compress(json.dumps(o,separators=(',',':')).encode(),9);size+=len(z);open(f'{d}/{b//BLOCK}.bin','wb').write(z)
        mp['links']=BLOCK;mp['linked']=[sum(x[0]==k for x in X.values()) for k in(2,1)];json.dump(mp,open(f'{OUT}/{s}/meta.json','w'),ensure_ascii=False,separators=(',',':'))
        say(s,'holds, quotes:',mp['linked'],f'{size/1e6:.1f} MB')
    json.dump({s:{n:[k,S,*z] for n,(k,S,z) in X.items()} for s,X in L.items()},open(OUT+'/links.json','w'))
