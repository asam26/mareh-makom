"""Builds the combined search as plain files, so it can be hosted with no server.

  python3 build.py SOURCES OUT demo|full                          several sources in one set of files
  python3 build.py SOURCES OUT sefaria|scrolls|geniza|midrash|benyehuda|inscriptions|english|englishnc|dicta
                                                                     one source on its own (see sources.py)

SOURCES holds what fetch.py downloaded. OUT gets:
  meta.json  books (first passage number, source, title, dates...) and file boundaries
  i/N.bin    word positions, grouped by each word's last three letters, gzipped
  w/N.bin    the same for one very common word
  t/N.bin    passages as [place, text], gzipped
  c/N.bin    Sefaria: [code, reference] of each Bible, Mishnah and Talmud passage, 4,096 to a file (0 for other books). Dicta: {passage: code of the
             Sefaria passage it repeats}, 8,192 to a file. The code is Sefaria's own, so another page can match these to Sefaria's search results
             Princeton Geniza: c/0.bin is each document's place in the site's own list, data/geniza/p
  d/N.bin    for each 65,536 passages: length, and which passage it is a copy of
A source on its own can carry more numbers for each passage in d/N.bin (meta.json "cols"): conn, how many later works
link to it; x, the Sefaria passage it is a copy of; y, its year.
engine.js reads these files. Copies are marked, never removed.
"""
import collections,gzip,html,json,os,re,sys,time,zipfile,zlib
from multiprocessing import Pool
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import sources

SRC,OUT,SIZE=sys.argv[1],sys.argv[2],sys.argv[3]
FULL=SIZE in('full','sefaria')
ONE=SIZE not in('full','demo')
FILES={'full':6000,'sefaria':5000,'midrash':3000,'scrolls':256,'geniza':512,'benyehuda':1024,'inscriptions':64,'englishnc':500,'english':900,'dicta':3000}.get(SIZE,1024)  # word files
TEXT_RAW={'full':400_000,'sefaria':400_000,'midrash':500_000,'benyehuda':450_000,'english':400_000,'englishnc':400_000,'dicta':400_000}.get(SIZE,110_000)  # characters in each text file; all sources together stay under 20,000 files
TOKENS=SIZE in('scrolls','geniza','midrash','inscriptions')   # texts with editors' marks, see sources.py
ENGLISH=SIZE in('english','englishnc')   # the page and engine.js split these the same way: sources.LATIN
COLS={'sefaria':['conn'],'scrolls':['x'],'geniza':['y'],'inscriptions':['y'],'english':['x'],'englishnc':['x'],'dicta':['x']}.get(SIZE,[])
PARTS=48                            # working partitions, not part of the output
BIG=300_000                         # a word whose positions take more bytes gets its own file
DIED_BY=time.gmtime().tm_year-71     # Ben-Yehuda authors: 70 full years since their death
TMP=OUT+'.tmp'
WORD=re.compile(r'[א-ת](?:[\u05b0-\u05bd\u05bf\u05c1\u05c2\u05c7"\'״׳]*[א-ת])*')
LETTERS=re.compile('[^א-ת]')
STRIP=re.compile('[\u0591-\u05af\u05bd\u05c0\u05c3-\u05c6\u200b-\u200f\u2060\ufeff\u21a9\ufe0e\ufe0f]')
KIND={'Halakha and Minhaggim':'Halakhah','Talmud and Commentaries':'Talmud','Tanakh and Commentaries':'Tanakh','Chassidut':'Chasidut','Kabbala':'Kabbalah','Derashot (Homilies)':'Homilies'}
GENRE={'article':'Articles','reference':'Reference works','prose':'Prose','poetry':'Poetry','letters':'Letters','memoir':'Memoirs','drama':'Drama','fables':'Fables','lexicon':'Lexicons'}
load=lambda p:json.load(open(os.path.join(SRC,p),encoding='utf8'))
HERE=os.path.dirname(os.path.abspath(__file__));near=lambda p:json.load(open(os.path.join(HERE,p),encoding='utf8'))

def clean(s):
    s=re.sub(r'<i[^>]*class="footnote"[^>]*>.*?</i>|<sup[^>]*>.*?</sup>|<img[^>]*>',' ',s,flags=re.S)
    s=html.unescape(re.sub('<[^>]+>','',re.sub('<br ?/?>|</p>',' ',s)))
    return re.sub(r'\s+',' ',STRIP.sub('',s.replace('\u05be',' ').replace('\u05c0',' '))).strip()
class Bare(dict):
    def __missing__(s,w):
        v=s[w]=LETTERS.sub('',w);return v
bare=Bare()
def words(t):
    if ENGLISH:return [sources.plain(w) for w in sources.LATIN.findall(t)]
    return [bare[w] for w in WORD.findall(t)]
def bucket(w):return zlib.crc32(w[-3:].encode())%FILES

# ---- reading each source: every reader returns [(place, text), ...] ----
def flatten(t,path=()):
    if isinstance(t,str):
        if t.strip():yield path,t
    elif isinstance(t,list):
        for i,a in enumerate(t):yield from flatten(a,path+(i,))
    elif isinstance(t,dict):
        for k,a in t.items():yield from flatten(a,path+(k,))
def read_sefaria(b):
    d=load(f"ov/{b['file']}.json");out=[]
    daf=d.get('sectionNames',[''])[0]=='Daf' or b['cats'][:2] in(['Talmud','Bavli'],) or 'on' in b['title'] and 'Bavli' in b['cats'][:2]
    for p,s in flatten(d['text']):
        names=[k for k in p if isinstance(k,str) and k and k!='default'];n=[k for k in p if isinstance(k,int)]
        nums=[str(k+1) for k in n]
        if daf and n:nums[0]=str(n[0]//2+1)+'ab'[n[0]%2]
        out.append((''.join(', '+k for k in names)+(' '+':'.join(nums) if nums else ''),clean(s)))
    return out
def group(lines,least,place=''):
    out=[];buf=''
    for l in lines:
        buf+=' '+l.strip()
        if len(buf.split())>=least:out.append((place,clean(buf)));buf=''
    if buf.strip():out.append((place,clean(buf)))
    return out
def read_dicta(b):
    out=[]
    with zipfile.ZipFile(os.path.join(SRC,f"all/{b['file']}.zip")) as z:
        for n in sorted(z.namelist()):
            if n.endswith('.txt'):
                pre=b['key']+'-';p=os.path.basename(n)[:-4]
                out+=group(z.read(n).decode('utf8','replace').split('\n'),12,p[len(pre):] if p.startswith(pre) else '/'+p)
    return out
def read_by(b):
    import pyarrow.parquet as pq
    global _by
    if '_by' not in globals() or _by[0]!=b['file']:_by=(b['file'],pq.read_table(os.path.join(SRC,f"by/{b['file']}"),columns=['text']).column('text'))
    return group(_by[1][b['row']].as_py().split('\n'),40)
def read_inscriptions(b):
    return [(x['where'],x['text'],'',x['y'],[x['id'],x['info']]) for x in sources.inscriptions(SRC)]
READ={'S':read_sefaria,'D':read_dicta,'B':read_by,'E':read_sefaria}
def read(b):
    r=[]
    if TOKENS:
        for x in {'Q':sources.read_scroll,'P':sources.read_geniza,'M':sources.read_midrash,'I':read_inscriptions}[b['s']](b):
            w,l=sources.tokens(x[1],SIZE=='inscriptions')
            if any(w):r.append((x[0],x[1],w,l,x))
        return r
    if b['s']=='I':
        for x in read_inscriptions(b):
            w=words(x[1])
            if w:r.append((x[0],x[1],w,[],x))
        return r
    for p,t in READ[b['s']](b):
        w=words(t)
        if len(w)<2 and b['s']!='S' or not w:continue
        if len(w)<30000:r.append((p,t,w))
        else:
            q=t.split(' ')
            for i in range(0,len(q),20000):x=' '.join(q[i:i+20000]);r.append((p,x,words(x)))
    return r

# ---- the list of books ----
def modern(i):
    """an edition that is a translation (such as the Bible in today's Hebrew), so its words are not the passage's own"""
    h=open(os.path.join(SRC,f'ov/{i}.json'),encoding='utf8').read(3000);return bool(re.search(r'"isSource": ?false',h))
def ben_yehuda(fs):
    """works by authors dead at least 70 full years; living, later or unknown authors stay out"""
    import pyarrow.parquet as pq
    B=[]
    dates={v[0]:v[1] for v in near('ben-yehuda-author-dates.json').values()}
    for f in fs:
        for r,m in enumerate(pq.read_table(os.path.join(SRC,'by',f),columns=['metadata']).column('metadata').to_pylist()):
            m=json.loads(m) if isinstance(m,str) else m
            if m['translators'] or m['original_language']:continue
            ls=[dates.get(x.strip(),'') for x in (m['authors'] or '').split(';')]
            if not all(re.search(r'-\d{4}$',x) and int(x[-4:])<=DIED_BY for x in ls):continue   # living, later or unknown authors stay out
            l=ls[0];z=re.match(r'(\d{4})-(\d{4})',l)
            B.append(dict(s='B',t=m['title'],a=m['authors'],k=GENRE.get((m.get('genre') or '').split('.')[-1],'Other'),y=(int(z[1])+20+int(z[2]))//2 if z else None,d=l,key=m['pby_id'],file=f,row=r))
    return B
def books():
    if SIZE=='scrolls':return sources.scroll_books()
    if SIZE=='geniza':return sources.geniza_books()
    if SIZE=='midrash':return sources.midrash_books(SRC)
    if SIZE=='inscriptions':return [dict(s='I',t='Inscriptions of Israel/Palestine',k='Inscriptions')]
    if SIZE=='dicta':
        dup={i:g for a,q,i,g,t in near('dicta-copies.json') if a>=.5};D=load('db.json')
        return [dict(s='D',t=x['displayName'],e=x['displayNameEnglish'],a=x['authorEnglish'],k=KIND.get(x['categoryEnglish'],x['categoryEnglish']),p=x['printYear'],key=x['fileName'],file=i,dup=dup.get(i)) for i in sources.dicta(D) for x in [D[i]]]
    if ENGLISH:
        cat=near('../../data/catalog.json')['books'];info=load('b.json')['books'];E=[]
        for i,t,v,lic in load('english.json'):
            if (lic in('CC-BY-NC','CC-BY-NC-SA'))==(SIZE=='englishnc') and not re.search(r'\[(?!en)[a-z]{2}\]$',v):   # a few are in other languages
                c=info[i]['categories'];y=(cat.get(t) or [[]])[0];E.append(dict(s='E',t=t,title=t,cats=c,k=c[0],y=y[0] if y else None,file=i,ed=v,l=lic))
        return sorted(E,key=lambda b:(b['t'],-os.path.getsize(os.path.join(SRC,f"ov/{b['file']}.json"))))
    if SIZE=='benyehuda':return ben_yehuda([f'p{n:02}' for n in range(1,11)])
    B=[];cat=near('../../data/catalog.json')['books'];ed=collections.defaultdict(list);info=load('b.json')['books']
    for i,t,v,lic in load('open.json'):
        p=os.path.join(SRC,f'ov/{i}.json')
        if os.path.exists(p):ed[t].append((os.path.getsize(p),i,v,lic))
    for t in ed:ed[t]=[e for e in ed[t] if not modern(e[1])] or ed[t]
    dup={i:g for a,q,i,g,t in near('dicta-copies.json') if a>=.5};D=load('db.json')
    vols=range(len(D)) if FULL else near('demo-volumes.json')
    fam={dup[i] for i in vols if i in dup}
    base=lambda t:t.split(' on ')[0].split(', ')[0]
    def want(t,c):
        return FULL or c[0] in('Tanakh','Mishnah') and len(c)==2 and c[1] in('Torah','Prophets','Writings') or c[0]=='Mishnah' and len(c)==2 and c[1].startswith('Seder') or c[:2] in(['Talmud','Bavli'],['Halakhah','Mishneh Torah'],['Halakhah','Shulchan Arukh']) and ' on ' not in t or base(t) in fam
    order=['Tanakh','Mishnah','Tosefta','Talmud','Midrash','Halakhah','Kabbalah','Liturgy','Jewish Thought','Chasidut','Musar','Responsa']
    ts=sorted(ed,key=lambda t:((lambda c:order.index(c) if c in order else 99)(info[ed[t][0][1]]['categories'][0]),(cat.get(t) or [[]])[0][:1] or [9999],t))
    for t in ts:
        c=info[ed[t][0][1]]['categories']
        if not want(t,c):continue
        y=(cat.get(t) or [[]])[0];vs=sorted(ed[t],reverse=True)
        for k,(size,i,v,lic) in enumerate(vs[:4]):
            B.append(dict(s='S',t=t,title=t,cats=c,k=c[0],y=y[0] if y else None,file=i,ed=v,l=lic,alt=k,fam=base(t)))
    if ONE:return B
    for i in vols:
        x=D[i];B.append(dict(s='D',t=x['displayName'],e=x['displayNameEnglish'],a=x['authorEnglish'],k=KIND.get(x['categoryEnglish'],x['categoryEnglish']),y=None,p=x['printYear'],key=x['fileName'],file=i,dup=dup.get(i)))
    fs=sorted(f for f in os.listdir(os.path.join(SRC,'by')) if f.startswith('p'))
    return B+ben_yehuda(fs if FULL else ['p05'])

# ---- step 1: read, number and pack passages; write word records ----
def pack(j):
    """one batch of consecutive books"""
    n,bs=j;recs=[[] for _ in range(PARTS)];names={};D=[];counts=[];lens=[];base=0;nw=0;extra=[]
    for b in bs:
        ps=read(b);counts.append(len(ps));nw+=sum(1 for p in ps for x in p[2] if x)
        for p,t,w,*z in ps:
            D.append((p,t,*((z[1][4:5] or [x for x in z[1][2:3] if x]) if z else [])));lens.append(min(255,len(w)))
            for x in w:
                if x not in names:names[x]=len(names)
            if COLS:extra.append(z[1][2] if SIZE=='scrolls' else z[1][3] if SIZE in('geniza','inscriptions') else b['title']+p if ENGLISH else 0 if SIZE=='dicta' else p)
        ids=np.fromiter((names[x] for p in ps for x in p[2]),np.uint32);L=np.fromiter((len(p[2]) for p in ps),np.int64,len(ps))
        doc=np.repeat(np.arange(len(ps),dtype=np.uint32)+base,L);st=np.repeat(np.cumsum(L)-L,L);pos=(np.arange(len(ids))-st).astype(np.uint16)
        if SIZE=='scrolls':pos=pos*2+np.fromiter((l for p in ps for l in p[3]),np.uint16)   # the last bit marks a word filled in by editors
        if TOKENS and '' in names:o=ids!=names[''];ids,doc,pos=ids[o],doc[o],pos[o]   # a hole keeps its place but is no word
        recs[0].append((ids,doc,pos));base+=len(ps)
    if len(bare)>1_500_000:bare.clear()
    texts=[];first=[];cur=[];size=0
    for i,(p,t,*z) in enumerate(D):
        if not cur:first.append(i)
        cur.append([p,t,*z]);size+=len(t)
        if size>=TEXT_RAW:texts.append(cur);cur=[];size=0
    if cur:texts.append(cur)
    for i,x in enumerate(texts):open(f'{TMP}/t{n}_{i}','wb').write(gzip.compress(json.dumps(x,ensure_ascii=False,separators=(',',':')).encode(),7))
    if recs[0]:
        ids,doc,pos=(np.concatenate(x) for x in zip(*recs[0]))
        wl=list(names);bk=np.fromiter((bucket(w) for w in wl),np.uint32,len(wl))
        part=(bk%PARTS)[ids];o=np.argsort(part,kind='stable');cut=np.searchsorted(part[o],np.arange(PARTS+1))
        for q in range(PARTS):
            s=o[cut[q]:cut[q+1]];np.savez(f'{TMP}/r{n}_{q}.npz',i=ids[s],d=doc[s],p=pos[s])
        json.dump(wl,open(f'{TMP}/n{n}','w'))
    np.save(f'{TMP}/l{n}.npy',np.array(lens,np.uint8))
    if COLS:json.dump(extra,open(f'{TMP}/x{n}','w'))
    return n,counts,first,base,nw

def varint(v):
    v=v.astype(np.uint32);n=1+(v>127).astype(np.int64)+(v>16383)+(v>2097151)+(v>268435455);end=np.cumsum(n);out=np.zeros(end[-1] if len(end) else 0,np.uint8);st=end-n
    for k in range(5):
        m=n>k;out[st[m]+k]=((v[m]>>(7*k))&127)|np.where(n[m]>k+1,128,0)
    return out,st,end
# ---- step 2: turn the records of one partition into word files ----
def index(a):
    q,batches,starts=a;vocab={};I=[];Do=[];P=[]
    for n in batches:
        f=f'{TMP}/r{n}_{q}.npz'
        if not os.path.exists(f):continue
        z=np.load(f);wl=json.load(open(f'{TMP}/n{n}'));u,inv=np.unique(z['i'],return_inverse=True)
        g=np.fromiter((vocab.setdefault(wl[x],len(vocab)) for x in u),np.uint32,len(u))
        I.append(g[inv]);Do.append(z['d']+np.uint32(starts[n]));P.append(z['p']);os.remove(f)
    if not I:return []
    I=np.concatenate(I);Do=np.concatenate(Do);P=np.concatenate(P)
    o=np.argsort(I,kind='stable');I,Do,P=I[o],Do[o],P[o]   # already in passage order within a word
    neww=np.r_[True,I[1:]!=I[:-1]];newd=neww|np.r_[True,Do[1:]!=Do[:-1]];ds=np.flatnonzero(newd);tf=np.diff(np.r_[ds,len(I)])
    dd=Do[ds].astype(np.int64);dd=np.where(neww[ds],dd,dd-np.r_[0,dd[:-1]])
    pd=P.astype(np.int64);pd=np.where(newd,pd,pd-np.r_[0,pd[:-1]])
    k=np.arange(len(I))+2*np.cumsum(newd);vals=np.empty(len(I)+2*len(ds),np.int64);vals[k]=pd;vals[k[ds]-2]=dd;vals[k[ds]-1]=tf
    by,st,en=varint(vals);ws=np.flatnonzero(neww);a0=st[k[ws]-2];a1=np.r_[a0[1:],len(by)]
    nd=np.add.reduceat(newd.astype(np.int64),ws);wn=np.empty(len(vocab),object);
    for w,i in vocab.items():wn[i]=w
    F=collections.defaultdict(list)
    for j,i in enumerate(I[ws]):F[bucket(wn[i])].append(j)
    big=0
    for f,js in F.items():
        head={};body=[];off=0
        for j in js:
            w=wn[I[ws[j]]];x=by[a0[j]:a1[j]].tobytes()
            if len(x)>BIG:
                name=f'{f}-{big}';big+=1;open(f'{OUT}/w/{name}.bin','wb').write(gzip.compress(x,6));head[w]=[name,len(x),int(nd[j])]
            else:head[w]=[off,len(x),int(nd[j])];body.append(x);off+=len(x)
        h=json.dumps(head,ensure_ascii=False,separators=(',',':')).encode()
        open(f'{OUT}/i/{f}.bin','wb').write(gzip.compress(len(h).to_bytes(4,'little')+h+b''.join(body),6))
    return len(vocab)

# ---- step 3: mark copies ----
def shingles(t):
    a=[zlib.crc32(w.encode()) for w in words(t)]
    return [hash((a[i],a[i+1],a[i+2],a[i+3])) for i in range(len(a)-3)]
def built(x):
    """passages of a Sefaria book as they stand in the finished Sefaria index"""
    T=x['texts']
    for k in range(np.searchsorted(T,x['first'],'right')-1,np.searchsorted(T,x['end'],'left')):
        for i,r in enumerate(json.loads(gzip.open(f'{OUT}/../sefaria/t/{k}.bin').read())):
            if x['first']<=T[k]+i<x['end']:yield int(T[k])+i,r[1]
def copies(a):
    """passages of one volume (or one extra edition) that repeat a Sefaria passage"""
    b,targets=a;out=[]
    if b['s']=='S':
        m={p:targets[0]['first']+i for i,(p,*_) in enumerate(read(targets[0]))}
        return [(b['first']+i,m[p]) for i,(p,*_) in enumerate(read(b)) if p in m]
    H={}
    for x in targets:
        for n,t in built(x) if 'texts' in x else ((x['first']+i,y[1]) for i,y in enumerate(read(x))):
            for h in shingles(t):H.setdefault(h,n)
    for i,(p,t,w) in enumerate(read(b)):
        h=shingles(t);v=collections.Counter(H[x] for x in h if x in H)
        if h and sum(v.values())>=len(h)/2:out.append((b['first']+i,v.most_common(1)[0][0]))
    return out

TO=''
def save(p,x):
    os.makedirs(os.path.dirname(f'{OUT}/{p}'),exist_ok=True);open(f'{OUT}/{p}','wb').write(gzip.compress(json.dumps(x,ensure_ascii=False,separators=(',',':')).encode(),7))
def dicta_books():
    """the Sefaria books that some Dicta volume repeats"""
    global _db
    if '_db' not in globals():_db={g for a,q,i,g,t in near('dicta-copies.json') if a>=.5}
    return _db
def columns(B,J,n,cp):
    """the extra numbers for each passage, 32 bits each"""
    global TO
    if not COLS:return []
    X=[x for i in range(len(J)) for x in json.load(open(f'{TMP}/x{i}'))];c=np.zeros(n,np.uint32)
    if COLS==['y']:c[:]=np.array(X,np.int64).astype(np.uint32)   # years before 1 CE wrap round; engine.js reads them back
    if SIZE=='geniza':I=sources.geniza_ids();assert len(I)==n;save('c/0.bin',I)
    elif SIZE=='sefaria':
        import sefaria_codes
        W=sources.works();code=sefaria_codes.reader(SRC);used=0
        for b,e in zip(B,B[1:]+[dict(first=n)]):
            if b['alt']:continue
            for i in range(b['first'],e['first']):
                v=W.get(code(b['t']+X[i]),0);c[i]=v;used+=v>0
        print(used,'of',len(W),'counted passages found')
        core=[None]*n;codes={}
        for b,e in zip(B,B[1:]+[dict(first=n)]):
            top=b['k'] in('Tanakh','Mishnah','Talmud') and ' on ' not in b['t']
            for i in range(b['first'],e['first']):
                if top:core[i]=[code(b['t']+X[i]) or '',b['t']+X[i]]
        for k in range(0,n,4096):
            if any(core[k:k+4096]):save(f'c/{k//4096}.bin',[x or 0 for x in core[k:k+4096]])
        # for Dicta's copies; stays out of the site
        json.dump({i:code(b['t']+X[i]) for b,e in zip(B,B[1:]+[dict(first=n)]) if not b['alt'] and b['fam'] in dicta_books() for i in range(b['first'],e['first'])},open(OUT+'/../codes.json','w'))
        # the numbers other sources point to; these stay out of the site
        json.dump({b['t']+X[i]:i for b,e in zip(B,B[1:]+[dict(first=n)]) if not b['alt'] for i in range(b['first'],e['first'])},open(OUT+'/../places.json','w'))
        json.dump({b['t']:b['first'] for b in B if not b['alt']},open(OUT+'/books.json','w'),ensure_ascii=False,separators=(',',':'))
        json.dump({b['t']:{X[i][1:]:i for i in range(b['first'],e['first'])} for b,e in zip(B,B[1:]) if not b['alt'] and b['cats'][0]=='Tanakh' and len(b['cats'])==2},open(OUT+'/../tanakh.json','w'))
    elif SIZE=='dicta':
        C=json.load(open(OUT+'/../codes.json'));D={}
        for i,v in cp.items():
            c[i]=v+1
            if C.get(str(v)):D.setdefault(i>>13,{})[i&8191]=C[str(v)]
        for k in range((n>>13)+1):save(f'c/{k}.bin',D.get(k,{}))
        print(sum(map(len,D.values())),'of',len(cp),'repeated passages have a Sefaria code')
        TO='sefaria'
    elif ENGLISH:   # translations of Sefaria passages; build Sefaria first
        T=json.load(open(OUT+'/../places.json'))
        for i,p in enumerate(X):c[i]=T.get(p,-1)+1
        print(int((c>0).sum()),'of',n,'passages have their Hebrew in the index');TO='sefaria'
    elif SIZE=='scrolls':   # copies of Bible verses; build Sefaria first
        T=json.load(open(OUT+'/../tanakh.json'));miss=collections.Counter()
        for i,r in enumerate(X):
            if not r:continue
            t,_,p=r.rpartition(' ');v=T.get(t,{}).get(p)
            if v is None:miss[r]+=1
            else:c[i]=v+1
        print('verses not found',miss.most_common(9));TO='sefaria'
    return [c]

if __name__=='__main__':
    t0=time.time();say=lambda *a:print(f'{time.time()-t0:.0f}s',*a,flush=True)
    for d in(TMP,OUT,OUT+'/i',OUT+'/w',OUT+'/t',OUT+'/d'):os.makedirs(d,exist_ok=True)
    B=books();say(len(B),'books');J=[];cur=[];w=0
    for b in B:
        w+=os.path.getsize(os.path.join(SRC,f"ov/{b['file']}.json")) if b['s'] in 'SE' else 900_000 if b['s']=='D' else 90_000 if b['s']=='B' else 12_000_000 if b['s']=='M' else 200_000
        cur.append(b)
        if w>12_000_000:J.append((len(J),cur));cur=[];w=0
    if cur:J.append((len(J),cur))
    R={};nw=0
    with Pool(3 if SIZE=='midrash' else 4,maxtasksperchild=2 if SIZE=='midrash' else 12) as p:   # unread words fill the memory
        for r in p.imap_unordered(pack,J):
            R[r[0]]=r;nw+=r[4]
            if len(R)%20==0:say('read',len(R),'of',len(J))
    starts=[];tf=[];n=0;nt=0;lens=[]
    for i,(j,bs) in enumerate(J):
        starts.append(n);f=n
        for b,c in zip(bs,R[i][1]):b['first']=f;f+=c
        for k,x in enumerate(R[i][2]):tf.append(n+x);os.rename(f'{TMP}/t{i}_{k}',f'{OUT}/t/{nt}.bin');nt+=1
        n+=R[i][3];lens.append(np.load(f'{TMP}/l{i}.npy'))
    say(f'{nw/1e6:.1f}M words, {n} passages')
    with Pool(2 if SIZE=='midrash' else 3,maxtasksperchild=1) as p:v=sum(p.imap_unordered(index,[(q,range(len(J)),starts) for q in range(PARTS)]))
    say('distinct words',v)
    first={};fam=collections.defaultdict(list)
    for b in B:
        if b['s']=='S':
            if b['alt']==0:first[b['t']]=b;fam[b['fam']].append(b)
    W=[(b,[first[b['t']]]) for b in B if b['s']=='S' and b['alt']]+[(b,fam[b['dup']]) for b in B if b.get('dup') and fam.get(b['dup'])]
    if SIZE=='dicta':   # volumes that repeat a Sefaria book: passage by passage, against the finished Sefaria index
        M=json.load(open(OUT+'/../sefaria/meta.json'));T=np.array(M['texts'])
        for x,e in zip(M['books'],[b['first'] for b in M['books'][1:]]+[M['passages']]):
            if not x.get('alt') and e>x['first']:fam[x['t'].split(' on ')[0].split(', ')[0]].append(dict(first=x['first'],end=e,texts=T))
        W=[(b,fam[b['dup']]) for b in B if b['dup'] and fam.get(b['dup'])];print(len(W),'volumes repeat a Sefaria book')
    cp={}
    with Pool(4,maxtasksperchild=20) as p:
        for r in p.imap_unordered(copies,W):cp.update(r)
    lens=np.concatenate(lens);say('copies',len(cp));twin=cp
    if SIZE=='dicta':cp={}   # these point into Sefaria's index, not into this one
    keys=np.array(sorted(cp),np.uint32);vals=np.array([cp[k] for k in keys.tolist()],np.uint32)
    more=columns(B,J,n,twin)
    for k in range(0,n,65536):
        a,e=np.searchsorted(keys,[k,k+65536]);m=min(65536,n-k)
        open(f'{OUT}/d/{k>>16}.bin','wb').write(gzip.compress(np.uint32(m).tobytes()+(np.uint32(e-a).tobytes() if COLS else b'')+lens[k:k+m].tobytes()+b'\0'*(-m%4)+(keys[a:e]-k).astype(np.uint32).tobytes()+vals[a:e].tobytes()+b''.join(c[k:k+m].tobytes() for c in more),7))
    keep=('s','t','e','a','k','y','p','d','key','ed','l','alt','first')
    json.dump({**({'cols':COLS} if COLS else {}),**({'tokens':2 if SIZE=='inscriptions' else 1} if TOKENS else {}),**({'latin':1} if ENGLISH else {}),**({'scan':1} if SIZE=='dicta' else {}),**({'filled':1} if SIZE=='scrolls' else {}),**({'to':TO} if TO else {}),'words':nw,'passages':n,'files':FILES,'empty':[k for k in range(FILES) if not os.path.exists(f'{OUT}/i/{k}.bin')],'texts':tf,'books':[{k:b[k] for k in keep if b.get(k) not in(None,'',0) or k=='first'} for b in B]},open(OUT+'/meta.json','w'),ensure_ascii=False,separators=(',',':'))
    import shutil;shutil.rmtree(TMP)
    say('done');print({d:(len(os.listdir(f'{OUT}/{d}')),round(sum(os.path.getsize(f'{OUT}/{d}/{x}') for x in os.listdir(f'{OUT}/{d}'))/1e6,1)) for d in 'iwtd'},'meta',os.path.getsize(OUT+'/meta.json')/1e6,'MB')
