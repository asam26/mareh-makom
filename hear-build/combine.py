"""combine.py REPO : turns the job's results (hear-build/times, hear-build/bytes) and the Ashkenazi and Tiberian times into data/hear/.
c = chanted and r = read by Rabbi Be'eri; a = PocketTorah; t, m = Alex Foreman, read and with a Sephardi melody. One file per voice and book (the book's number in data/bible-words/meta.json).
c, r: {i: archive.org item, c: {chapter: [file, {verse: [first byte, last byte, stop, [gap, length, ...]]}]}}   a, t, m: {k: kilobits a second, c: {chapter: {verse: [file, start, stop, [gap, length, ...]]}}}
Times are hundredths of a second. gap = from the end of the word before to the start of this one, counted from the first byte (c, r) or the start (a, t, m); -1, 0 = this word wasn't found."""
import sys,json,glob,re,os,collections
R=sys.argv[1];os.chdir(R);M=json.load(open('data/bible-words/meta.json'))['b'];BI={x[0]:i for i,x in enumerate(M)};T=[]
for i in range(len(glob.glob('data/bible-words/t/*.json'))):T+=json.load(open(f'data/bible-words/t/{i}.json'))
N=[];q=0
for x in M:
    N.append([])
    for c in x[5]:N[-1].append([len(re.split('[ ־]',t)) for t in T[q:q+c]]);q+=c
TB=[sum(sum(y[5]) for y in M[:i]) for i in range(len(M))]
cs=lambda x:int(round(x*100))
HE=lambda s:re.sub('[^א-ת]','',s)
def fill(j,bk,ch):
    '''words the match missed: the Name is said Adonai (or Elohim), and a word heard differently is taken when the number of unused heard words between two known ones fits'''
    if len(j['n'])!=len(N[bk][ch-1]) or 'asr' not in j:return
    q=sum(M[bk][5][:ch-1])+TB[bk];F=[(str(vi+1),str(i),HE(w)) for vi,n in enumerate(j['n']) for i,w in enumerate(re.split('[ ־]',T[q+vi]))]
    G=[j['v'].get(v,{}).get(i) for v,i,_ in F];U={round(g[0],2) for g in G if g};A=[a for a in j['asr']];i=0
    while i<len(F):
        if G[i]:i+=1;continue
        e=i
        while e<len(F) and not G[e]:e+=1
        lo=G[i-1][0] if i else -1;hi=G[e][0] if e<len(F) else 1e9;X=[a for a in A if lo<a[1]<hi and round(a[1],2) not in U]
        if len(X)==e-i<=3:P=list(zip(range(i,e),X))
        else:
            P=[];Y=X[:]
            for k in range(i,e):
                if F[k][2].endswith('יהוה'):
                    z=next((n for n,a in enumerate(Y) if HE(a[0]).replace('ו','')[-4:] in('אדני','להים','יהה','הה','יהוה') or 'אדונ' in a[0]),None)
                    if z is not None:P.append((k,Y[z]));Y=Y[z+1:]
        for k,a in P:
            v,w,_=F[k];j['v'].setdefault(v,{})[w]=[a[1],a[2]];S['filled in']+=1
        S['still missing']+=e-i-len(P);i=e
def gap(j,bk,ch):
    """one missing word between two known ones: it has the time between them, when that is long enough to say it"""
    if len(j['n'])!=len(N[bk][ch-1]):return
    F=[(str(vi+1),str(i)) for vi,n in enumerate(j['n']) for i in range(n)];G=[j['v'].get(v,{}).get(i) for v,i in F]
    for i in range(1,len(G)-1):
        if G[i] is None and G[i-1] and G[i+1] and .3<=G[i+1][0]-G[i-1][1]<=2.5:j['v'].setdefault(F[i][0],{})[F[i][1]]=[G[i-1][1],G[i+1][0]];S['from the gap']+=1
def enc(W,t0):
    """[start, end] of each word, or None -> gaps and lengths; keeps words in order"""
    o=[];p=t0
    for w in W:
        if not w or w[1]-w[0]<.03 or w[0]<p-.35:o+=[-1,0];continue
        s=max(w[0],p);e=max(w[1],s+.05);a=cs(s-t0)-cs(p-t0);o+=[max(0,a),max(3,cs(e-t0)-cs(s-t0))];p=t0+(cs(p-t0)+max(0,a)+max(3,cs(e-t0)-cs(s-t0)))/100
    return o
OUT='data/hear';os.makedirs(OUT,exist_ok=True)
for f in glob.glob(OUT+'/*.json'):os.remove(f)
D=collections.defaultdict(dict);S=collections.Counter();best={}
BY={}
for f in glob.glob('hear-build/bytes/*.json'):BY.update(json.load(open(f)))
for f in glob.glob('hear-build/times/*.json'):
    j=json.load(open(f));k=('c' if j['file'][2]=='T' else 'r',BI[j['book']],j['ch'])
    if k not in best or best[k]['match']<j['match']:best[k]=j
for (v,bk,ch),j in sorted(best.items(),key=lambda x:x[0]):
    if j['match']<.6 or j['file'] not in BY:S[v+' chapter dropped']+=1;print('drop',j['file'],j['match'],j['file'] in BY);continue
    B=BY[j['file']];pos=[B['b'][0]]
    for x in B['b'][1:]:pos.append(pos[-1]+x)
    fill(j,bk,ch);gap(j,bk,ch);V={};Wd=[]
    for vi,n in enumerate(j['n'],1):
        t=j['v'].get(str(vi),{});Wd.append([t.get(str(i)) for i in range(n)])
    for vi,W in enumerate(Wd,1):
        ok=[w for w in W if w];S[v+' verses']+=1
        if vi>len(N[bk][ch-1]) or len(W)!=N[bk][ch-1][vi-1] or len(ok)<.7*len(W) or not W[-1] and len(W)<4:S[v+' left out']+=1;continue
        pr=[w for w in (Wd[vi-2] if vi>1 else []) if w];nx=[w for w in (Wd[vi] if vi<len(Wd) else []) if w]
        s=W[0][0]-.15 if W[0] else (pr[-1][1] if pr else ok[0][0]-2);s=max(s,pr[-1][1]-.1 if pr else 0,0)
        e=ok[-1][1]+(.6 if W[-1] else 1.5)
        if nx:e=min(e,max(ok[-1][1],nx[0][0]-.05))
        e=min(e,j['dur'])
        if e-s>max(25,3.2*len(W)) or e<=s:S[v+' too long']+=1;continue
        a=max(0,int(s/B['r'])-(1 if s>B['r'] else 0));z=min(len(pos)-1,int(e/B['r'])+2);t0=a*B['r']
        V[vi]=[pos[a],pos[z]-1,cs(e-t0),enc(W,t0),cs(s-t0)]
    if V:
        d=D[(v,bk)];d.setdefault('i',j['item']);d.setdefault('c',{})[ch]=[j['file'],V]
        if d['i']!=j['item']:d['c'][ch].append(j['item'])
P=json.load(open('hear-build/pockettorah.json'))
for bn,C in P.items():
    bk=BI[bn]
    for ch,V in C.items():
        for vi,(f,W,s,e) in V.items():
            n=N[bk][int(ch)-1][int(vi)-1];S['a verses']+=1
            if W and len(W)!=n:W=None
            if not W:S['a without word times']+=1
            w=[[x,(W[i+1] if i+1<len(W) else e)] for i,x in enumerate(W)] if W else [None]*n
            D[('a',bk)].setdefault('k',32);D[('a',bk)].setdefault('c',{}).setdefault(int(ch),{})[int(vi)]=[f,cs(s),cs(e-s),enc(w,s) if W else []]
for v,f,bn,ch in(('t','g','Genesis',1),('m','gm','Genesis',1),('t','p','Psalms',1),('m','pm','Psalms',1)):
    j=json.load(open(f'hear-build/tiberian/{f}.json'));bk=BI[bn];Wd=[[j['v'].get(str(vi),{}).get(str(i)) for i in range(n)] for vi,n in enumerate(j['n'],1)]
    for vi,W in enumerate(Wd,1):
        ok=[w for w in W if w];S[v+' verses']+=1
        if len(W)!=N[bk][ch-1][vi-1] or len(ok)<.6*len(W):S[v+' left out']+=1;print(v,bn,vi,len(ok),len(W));continue
        pr=[w for w in (Wd[vi-2] if vi>1 else []) if w];nx=[w for w in (Wd[vi] if vi<len(Wd) else []) if w]
        s=max(0,W[0][0]-.15 if W[0] else (pr[-1][1] if pr else ok[0][0]-1.2));e=min(j['dur'],ok[-1][1]+.7,nx[0][0]-.05 if nx else 1e9)
        D[(v,bk)].setdefault('k',64);D[(v,bk)].setdefault('c',{}).setdefault(ch,{})[vi]=[f'{ {"t":"read","m":"melody"}[v]}-{bn.lower()}.mp3',cs(s),cs(e-s),enc(W,s)]
A={}
for (v,bk),d in D.items():
    json.dump(d,open(f'{OUT}/{v}{bk}.json','w'),separators=(',',':'),ensure_ascii=False);A.setdefault(v,{})[bk]=sorted(d['c'])
# which verses each voice has, for choosing: chapter -> 1 when it has them all, or the verses it lacks
H={}
for v,B in A.items():
    for bk,C in B.items():
        for ch in C:
            c=D[(v,bk)]['c'][ch];c=c[1] if v in'cr' else c;n=len(N[bk][ch-1]);H.setdefault(v,{}).setdefault(bk,{})[ch]=[x for x in range(1,n+1) if x not in c]
json.dump(H,open(OUT+'/meta.json','w'),separators=(',',':'))
for k in sorted(S):print(k,S[k])
print({v:len(B) for v,B in A.items()},sum(os.path.getsize(f) for f in glob.glob(OUT+'/*.json'))//1024,'KB')
