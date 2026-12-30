"""Plurals and other forms of each Hebrew word, for the "with other forms" search.

  python3 forms.py OUT          after build.py; writes OUT/forms/N.bin, gzipped JSON {word: [other forms, commonest first]}

Two sources, both strict about unrelated words:
  1. The Bible and the Mishnah, where every word is already tied to its dictionary word (data/bible-words, data/renderings). A spelling
     counts for a dictionary word only if it mostly belongs to it, so חסד never brings חסיד.
  2. Regular noun endings (plural, construct, my / his / their ...), kept only if the result is really written somewhere
     in the texts and is not known from source 1 as a form of some other word.
"""
import collections,glob,gzip,json,os,re,struct,sys,zlib
OUT=sys.argv[1];HERE=os.path.dirname(os.path.abspath(__file__));DATA=HERE+'/../../data/';N=128;MOST=40
PRE=['ה','ו','ב','ל','מ','ש','כ','וה','וב','ול','ומ','וש','וכ','שה','שב','של','כש','מה','ומה','ושה','וכש','שמ','ד','וד','דה']
FIN=dict(zip('ךםןףץ','כמנפצ'));LAST={v:k for k,v in FIN.items()}
load=lambda p:json.load(open(p,encoding='utf8'))
def bare(s):return re.sub('[^א-ת]','',s)
end=lambda w:w[:-1]+LAST.get(w[-1],w[-1]);mid=lambda w:w[:-1]+FIN.get(w[-1],w[-1])

def vocabulary():
    """every written word and in how many passages it stands"""
    V=collections.Counter()
    for f in glob.glob(OUT+'/*/i/*.bin'):
        s=f.split('/')[-3]
        if s in('midrash','dicta','english','englishnc'):continue   # read by computer: its misreadings are not words
        b=gzip.open(f).read();n=struct.unpack('<I',b[:4])[0]
        for w,x in json.loads(b[4:4+n]).items():
            if 'א'<=w[0]<='ת':V[w]+=x[2]
    return V
def endings(w):
    """the regular forms of a noun, from its bare form"""
    if len(w)<3:return []
    m=mid(w);R=[]
    many=['ים','ין','י','יו','יה','יך','ינו','יכם','יהם','יהן'];one=['ו','י','ך','נו','כם','הם']
    if w[-1]=='ה':
        s=w[:-1];R=[s+'ת'+x for x in ['',*one,'ה','ם','ן']]+[s+'ות'+x for x in ['','י','יו','יה','יך','ינו','יכם','יהם','יהן']]
    elif w.endswith('ות'):R=[w[:-1]+'יות',*[w[:-1]+'יות'+x for x in('יו','יהם','ינו')],*[w+x for x in one],w+'ה',w+'ם']
    elif w[-1]=='ת':R=[w+x for x in one]+[w+'ות',w[:-1]+'ות',w[:-1]+'ותיו',w[:-1]+'ותיהם']
    else:R=[m+x for x in many+one]+[m+'ות',m+'ותיו',m+'ותיהם']
    return [end(x) for x in R if x!=w]

def fuller(w):
    """the same word in the fuller spelling: כונה, כוונה; תקון, תיקון"""
    r=[w[:i]+w[i]+w[i:] for i in range(1,len(w)-1) if w[i] in 'וי' and w[i-1]!=w[i]!=w[i+1]]
    if len(w)==4 and w[2]=='ו' and w[1] not in 'וי':r.append(w[0]+'י'+w[1:])
    return r

if __name__=='__main__':
    V=vocabulary();print(len(V),'written words')
    # source 1: the Bible word by word; the Mishnah for words the Bible doesn't have
    def lexicon(d):
        of=collections.defaultdict(dict);have=collections.defaultdict(dict)
        for f in glob.glob(DATA+d+'/f/*.json'):
            for s,x in load(f).items():
                s=end(s)
                for a,b,n in x:of[s][a,b]=of[s].get((a,b),0)+n;have[a,b][s]=have[a,b].get(s,0)+n
        W={(int(os.path.basename(f)[:-5]),i):w for f in glob.glob(DATA+d+'/w/*.json') for i,w in enumerate(load(f))}
        share=lambda s,l:of[s].get(l,0)/sum(of[s].values())
        known={l:[s for s in S if share(s,l)>=.5] for l,S in have.items()}
        head={l:end(bare(w['h'])) for l,w in W.items() if bare(w['h'])};verb={l for l,w in W.items() if w.get('p')=='verb'}
        def mine(w):
            """the dictionary words that w mostly belongs to; a noun goes before a verb spelled the same (ילד, a child)"""
            L={l:share(w,l) for l in of.get(w,())};noun=[l for l,n in L.items() if l not in verb and n>=.15]
            return {l for l,n in L.items() if n>=(.15 if l in noun else .3) and not(noun and l in verb)}
        return of,known,head,verb,mine
    A=lexicon('bible-words');M=lexicon('renderings');of={**M[0],**A[0]}
    owner=lambda w:(A if w in A[0] else M)
    def other(x,w,L,lex):
        """x is known as some other word: no word list ties it to w, or it is a common word with a letter in front (לכן)"""
        lists=[y for y in(A,M) if x in y[0]]
        def tie(y):
            a=L if y is lex else y[4](w);b=y[4](x)
            if a&b:return True
            # or two entries for one word, as when the Mishnah's list has it only in the plural
            H={lex[2].get(l) for l in L}-{None};K={y[2].get(l) for l in b if l not in y[3]}-{None}
            return bool(H&K) or any(k in endings(h) or h in endings(k) for h in H for k in K)
        if lists and not any(tie(y) for y in lists):return True
        if x in M[0] and w in M[0] and not tie(M):return True
        n=sum(lex[0][x].get(l,0) for l in L) if x in lex[0] else 0
        return any(x.startswith(p) and x[len(p):] in A[0] and sum(A[0][x[len(p):]].values())>5*max(n,5) and not L&A[4](x[len(p):]) for p in PRE if len(x)-len(p)>1)
    def regular(w,L,lex):
        """endings that are really written, unless the result is known as another word"""
        return [x for x in endings(w) if V[x]>=3 and not other(x,w,L,lex)]
    R={}
    for w in of:
        lex=owner(w);L=lex[4](w);G=set();base=set()
        for l in L:
            G.update(x for x in lex[1][l] if not other(x,w,L,lex))
            if l not in lex[3]:base.update({lex[2].get(l,w)}|({w} if w==lex[2].get(l) or len(L)==1 and w[-1:] not in 'םןיוךה' else set()))
        for b in base:G.update(regular(b,L,lex))
        R[w]=G-{w}
    # source 2 for words the Bible and Mishnah don't have
    back=collections.defaultdict(list)
    for w,n in V.items():
        if w in of or n<20 or len(w)<3 or any(w.startswith(p) and len(w)-len(p)>=3 and V[w[len(p):]]>=n for p in PRE):continue
        G=regular(w,set(),A)
        if G:
            R[w]=set(G)
            for x in G:back[x].append(w)
    for x,B in back.items():
        b=max(B,key=lambda b:V[b])
        if x not in of and V[b]>=V[x]:R[x]=(R[b]|{b}|R.get(x,set()))-{x}
    # a word typed in the plural brings what the singular brings
    for b in list(R):
        for x in endings(b):
            if x in R[b] and V[b]*20>=V[x]:R[x]=(R.get(x,set())|R[b]|{b})-{x}
    # spellings of one word share their forms
    for w in list(R):
        for x in fuller(w):
            if x in R and V[x]>=20 and V[w]>=20 and not other(x,w,owner(w)[4](w),owner(w)):
                G=R[w]|R[x]|{w,x};R[w]=G-{w};R[x]=G-{x}
    os.makedirs(OUT+'/forms',exist_ok=True);F=[{} for _ in range(N)];n=0
    for w,G in R.items():
        # the search adds the usual letters in front by itself
        G={x for x in G if not any(x.startswith(p) and (x[len(p):] in G or x[len(p):]==w) for p in PRE)}
        G=sorted((x for x in G if V[x]),key=lambda x:-V[x])[:MOST]
        if G:F[zlib.crc32(w.encode())%N][w]=G;n+=1
    size=0
    for i,x in enumerate(F):z=gzip.compress(json.dumps(x,ensure_ascii=False,separators=(',',':')).encode(),9);size+=len(z);open(f'{OUT}/forms/{i}.bin','wb').write(z)
    print(n,'words have other forms,',round(size/1e6,1),'MB')
